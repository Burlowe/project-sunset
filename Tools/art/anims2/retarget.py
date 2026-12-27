"""Kimodo motion -> mannequin clip: loop seam, foot lock, limb IK, fingers, twist bones. All functions work on arrays [frames, joints, ...] in Unreal axes (cm)."""
from soma import *
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
Zup = A(0, 0, 1.)
# shoulders: SOMA's relaxed collar bones (mean of standing and walking people) stand for the collar bones of Epic's MM_Idle
_P, _Q, _ = load("MM_Idle"); _gp, _gq = fk(_P[:1], _Q[:1]); _Rc = qm(_gq[0, SP[4]], qc(GREFQ[SP[4]])); CLAV0 = {s: qm(qc(_Rc), _gq[0, CL[s]]) for s in "lr"}; CLAVS = {"l": qexp(A(-14, 9, 8.5)), "r": qexp(A(-14, -9, -8.5))}


class Mo:
    """one motion: P [T,30,3], Q [T,30,4] (global), C [T,4] contacts (left heel, left toe, right heel, right toe)"""
    def __init__(s, P, Q, C, src=""): s.P, s.Q, s.C, s.src = P, Q, C, src
    @staticmethod
    def load(job, i, post=True, set_="a"):
        z = np.load(f"{RAW}gen/{set_}/{job}.npz"); k = ("ppos", "prot") if post and "ppos" in z else ("pos", "rot"); P, Q = to_ue(z[k[0]][i].astype(float), z[k[1]][i].astype(float)); return Mo(P, Q, z["con"][i].astype(float), f"{set_}/{job}/{i}{'' if post else '/raw'}")
    @property
    def T(s): return len(s.P)
    def cut(s, a, b): return Mo(s.P[a:b].copy(), s.Q[a:b].copy(), s.C[a:b].copy(), s.src + f"[{a}:{b}]")
    def heading(s):
        """yaw of hips and chest together (degrees, + = left)"""
        f = qv(s.Q[:, 0], np.broadcast_to(A(0, 1, 0), (s.T, 3))) + qv(s.Q[:, 3], np.broadcast_to(A(0, 1, 0), (s.T, 3))); return np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 1])))
    def turn(s, yaw, about=(0, 0)):
        """turns everything by yaw (+ = left; number or one per frame) around a point and moves the point to the origin"""
        q = euler(0 * np.broadcast_to(yaw, s.T), 0, yaw); o = np.broadcast_to(np.concatenate([np.asarray(about, float), np.zeros(np.shape(about)[:-1] + (1,))], -1), (s.T, 3)); return Mo(qv(q[:, None], s.P - o[:, None]), qm(q[:, None], s.Q), s.C.copy(), s.src)
    def shift(s, d): return Mo(s.P + (np.asarray(d, float)[:, None] if np.ndim(d) == 2 else np.asarray(d, float)), s.Q.copy(), s.C.copy(), s.src)
    def speed(s, k):
        """time warp: new frame i shows old frame k[i] (float)"""
        k = np.clip(np.asarray(k, float), 0, s.T - 1); i = np.minimum(k.astype(int), s.T - 2); f = k - i; L = loc30(s.Q); L2 = slerp(L[i], L[i + 1], np.repeat(f[:, None], 30, 1)); h = s.P[i, 0] + (s.P[i + 1, 0] - s.P[i, 0]) * f[:, None]; P, Q = fk30(L2, h); return Mo(P, Q, s.C[i] * (1 - f[:, None]) + s.C[i + 1] * f[:, None], s.src + " warp")
    def stretch(s, n): return s.speed(np.linspace(0, s.T - 1, n))
    def run_contacts(s, high=2.6, fast=150.):
        """own contact labels for fast runs (the model gives none there): ball low and slow; the heel does not count"""
        C = np.zeros_like(s.C)
        for k, n in ((1, "LeftToeBase"), (3, "RightToeBase")): t = s.P[:, SX[n]]; v = np.linalg.norm(np.gradient(t[:, :2], axis=0), axis=1) * 30; C[:, k] = (t[:, 2] < np.percentile(t[:, 2], 4) + high) & (v < fast)
        return Mo(s.P, s.Q, C, s.src)
    def smooth(s, sig):
        """light gauss filter over time (motions generated between key poses shake a little)"""
        L = loc30(s.Q)
        for i in range(1, s.T): L[i] = np.where((L[i] * L[i - 1]).sum(-1, keepdims=True) < 0, -L[i], L[i])
        P, Q = fk30(qn(gaussian_filter1d(L, sig, axis=0, mode="nearest")), gaussian_filter1d(s.P[:, 0], sig, axis=0, mode="nearest")); return Mo(P, Q, s.C.copy(), s.src)
    def mirror(s):
        """left and right swapped"""
        ix = [J30.index(n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")) for n in J30]; return Mo(s.P[:, ix] * A(-1, 1, 1), s.Q[:, ix] * A(1, -1, -1, 1), s.C[:, [2, 3, 0, 1]], s.src + " mirror")


def feat(m, v=0.):
    """pose vectors for comparing frames: joints relative to the ground point under the hips, and their speeds"""
    J = [SX[n] for n in ("Hips", "Chest", "Head", "LeftForeArm", "LeftHand", "RightForeArm", "RightHand", "LeftShin", "LeftFoot", "LeftToeBase", "RightShin", "RightFoot", "RightToeBase", "LeftHandMiddleEnd", "RightHandMiddleEnd")]; x = m.P[:, J].copy(); g = np.stack([gaussian_filter1d(m.P[:, 0, 0], 6), v * np.arange(m.T) / 30. if v else gaussian_filter1d(m.P[:, 0, 1], 6), 0 * m.P[:, 0, 0]], 1) if v else np.zeros((m.T, 3)); x = x - g[:, None]; d = np.gradient(x, axis=0); return x.reshape(m.T, -1), d.reshape(m.T, -1), g


def find_loop(m, lo, hi, v=0., edge=4, wv=5., prefer=None, top=1):
    """best pair a, b (frames) with a loop length lo..hi: small difference of pose and speed"""
    x, d, _ = feat(m, v); best = []
    for a in range(edge, m.T - lo - edge):
        bs = np.arange(a + lo, min(a + hi, m.T - edge - 1) + 1)
        if not len(bs): continue
        e = np.sqrt(((x[bs] - x[a])**2).mean(1) * 3) + wv * np.sqrt(((d[bs] - d[a])**2).mean(1) * 3) + .4 * wv * np.sqrt((d[a]**2).mean() * 3) * (v == 0)
        if prefer: e = e + prefer(bs - a)
        j = int(e.argmin()); best.append((float(e[j]), a, int(bs[j])))
    best.sort(); return best[0] if top == 1 else best[:top]


def make_loop(m, a, b, v=0., W=14):
    """frames a..b as a loop with b-a+1 frames (first = last); the rest of the difference is spread over W frames on both sides of the seam. v: ground speed cm/s to the front; side drift is removed."""
    L = loc30(m.Q[a:b + 1]); h = m.P[a:b + 1, 0].copy(); n = b - a; t = np.arange(n + 1.)
    h[:, 1] -= v * t / 30.; L[0:1] = L[0:1]
    dr = h[-1] - h[0]; dr[2] = 0
    if v: h -= dr * (t / n)[:, None]                                   # slow drift of the whole path
    W = min(W, n // 2 - 1); w0 = .5 * (1 - sstep(t / W)); w1 = .5 * (1 - sstep((n - t) / W)); D = qm(L[-1], qc(L[0])); D = np.where(D[:, 3:4] < 0, -D, D); r = qlog(D)          # L[-1] = D * L[0]
    k = (w0 - w1)[:, None, None]; L = qm(qexp(np.broadcast_to(r, (n + 1, 30, 3)) * k), L); h = h + (w0 - w1)[:, None] * (h[-1] - h[0]); C = m.C[a:b + 1].copy(); C[-1] = C[0] = np.maximum(C[0], C[-1]); L[-1], h[-1] = L[0], h[0]; P, Q = fk30(L, h); return Mo(P, Q, C, m.src + f" loop {a}-{b}")


def clean(c, on=3, off=2):
    """contact label -> 0/1 without tiny islands and gaps"""
    c = (c > .5).astype(int)
    for val, n in ((0, off), (1, on)):
        i = 0
        while i < len(c):
            j = i
            while j < len(c) and c[j] == c[i]: j += 1
            if c[i] == val and j - i < n and i > 0 and j < len(c): c[i:j] = 1 - val
            i = j
    return c.astype(float)


def gsm(x, r, loop, big=0):
    """gauss filter (after a running maximum of `big` frames); loops: first frame = last frame"""
    y = x[:-1] if loop else x; m = "wrap" if loop else "nearest"; y = maximum_filter1d(y, big, axis=0, mode=m) if big else y; y = gaussian_filter1d(y.astype(float), r, axis=0, mode=m) if r else y; return np.concatenate([y, y[:1]]) if loop else y


def smooth_w(c, loop, r=3): return gsm(c, r / 2, loop)


def spans(c, loop, n):
    """contact intervals as lists of frame numbers (a loop may run over the seam: numbers beyond n)"""
    out, i = [], 0; on = c[:n] > .5
    if on.all(): return [np.arange(n)]
    s0 = int(np.argmin(on)) if loop else 0                                # start at a frame in the air
    while i < n:
        if not on[(s0 + i) % n]: i += 1; continue
        j = i
        while j < n and on[(s0 + j) % n]: j += 1
        out.append(np.arange(s0 + i, s0 + j)); i = j
    return out


def anchored(tracks, n, loop, vel=0., wd=.02, ws=14., floor=(), it=4, slope=0.):
    """correction d(t), n values: every track (values [n], contact, weight, fixed target or None) stands still inside each contact interval (on ground that moves with vel per frame); smooth and small elsewhere. One linear least squares system."""
    r2 = np.arange(n) if loop else np.arange(1, n - 1); K = [(t, S) for t in tracks for S in spans(t[1], loop, n) if len(S) > 1]; m = n + sum(t[3] is None for t, _ in K); I = lambda r, c, x, h: sp.csr_matrix((x, (r, c)), shape=(h, m))
    D2 = I(np.r_[0 * r2, 0 * r2, 0 * r2] + np.tile(np.arange(len(r2)), 3), np.r_[(r2 - 1) % n, r2, (r2 + 1) % n], np.r_[0 * r2 + 1., 0 * r2 - 2., 0 * r2 + 1.], len(r2)); r1 = np.arange(n if loop else n - 1); D1 = I(np.r_[r1, r1], np.r_[r1, (r1 + 1) % n], np.r_[0 * r1 - 1., 0 * r1 + 1.], len(r1)); base = np.r_[np.ones(n), np.zeros(m - n)]
    H = ws * D2.T @ D2 + slope * D1.T @ D1 + sp.diags(wd * base + 1e-9); g = np.zeros(m); k = n
    for (x, c, w, z0), S in K:
        f = S % n; l = len(S); y = x[f] - vel * S; r = np.arange(l)
        if z0 is None: B = I(np.r_[r, r], np.r_[f, 0 * r + k], np.r_[0 * r + 1., 0 * r - 1.], l); H = H + w * B.T @ B; g -= w * B.T @ y; k += 1
        else: B = I(r, f, 0 * r + 1., l); H = H + w * B.T @ B; g += w * B.T @ (np.broadcast_to(z0, n)[f] - y)
    d = spsolve(H.tocsc(), g)[:n]
    for _ in range(it if floor else 0):
        H2, g2 = H, g.copy()
        for x, z0 in floor: bad = np.r_[(x[:n] + d < z0 - .05) * 100., np.zeros(m - n)]; H2 = H2 + sp.diags(bad); g2[:n] += bad[:n] * (z0 + .1 - x[:n])
        d = spsolve(H2.tocsc(), g2)[:n]
    return d


def lock(an, Rf, Ch, Ct, side, v, loop, floor=True, w=200., wd=.02, ws=14., ground=0.):
    """moves the ankle path so that heel and ball stand still while they touch the ground (moving back with v for loops on the spot). Returns the new ankle path."""
    n = len(an) - (1 if loop else 0); gr = np.broadcast_to(np.asarray(ground, float), len(an))[:n]; h = an + qv(Rf, np.broadcast_to(HEELT, an.shape)); b = an + qv(Rf, np.broadcast_to(BALLT[side], an.shape)); out = an.copy()
    for ax in range(3): out[:n, ax] += anchored([(h[:n, ax], Ch, w, gr if ax == 2 else None), (b[:n, ax], Ct, w, gr + BALLZ if ax == 2 else None)], n, loop, -v / 30. if ax == 1 else 0., wd, ws, ((h[:n, 2], gr), (b[:n, 2], gr + BALLZ)) if ax == 2 and floor else ())
    if loop: out[-1] = out[0]
    return out


def flatten(Rf, w):
    """turns the sole towards the ground with weight w (keeps the direction of the foot)"""
    up = qv(Rf, np.broadcast_to(Zup, (len(Rf), 3))); ax = np.cross(up, Zup); s = np.linalg.norm(ax, axis=1); an = np.degrees(np.arctan2(s, up[:, 2])); r = np.where(s[:, None] > 1e-6, ax / np.maximum(s, 1e-9)[:, None], A(1, 0, 0)) * (an * w)[:, None]; return qm(qexp(r), Rf)


def hold_yaw(Rf, c, loop, w=200.):
    """no turning of the foot on the ground"""
    f = qv(Rf, np.broadcast_to(A(0, 1, 0), (len(Rf), 3))); y = np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 1]))); n = len(y) - (1 if loop else 0); d = anchored([(y[:n], c, w, None)], n, loop, wd=.02, ws=10.); d = np.r_[d, d[:1]] if loop else d; return qm(euler(0 * d, 0 * d, d), Rf)


def solve(m, name, loop=False, v=0., fingers="relax", root=None, desc="", feet="lock", flat=True, handfix=None, handboth=None, dz=None, pelvis=None, chest=None, headq=None, wristfix=None, marks=False, root_motion=False, toes=True, seed=0, hands_abs=(20, 45), post=None, legpole=None, ground=None, contacts=None, footfix=None, lift=None, wristmax=74.):
    """-> rig.Clip with P, Q filled. fingers: preset, (a, b, w), {l:.., r:..} or list of keys [(time, preset)]. handfix: f(side, wrist, hand rotation, info) -> (wrist, rotation). feet: lock | free (only IK, e.g. lying) ."""
    N = m.T; c = Clip(name, (N - 1) / FPS, loop=loop, desc=desc, speed=round(v, 2) if v else None); c.src = m.src; P, Q = c.P, c.Q; S30 = lambda n: SX[n]; G = m.Q
    ch, ct = {}, {}
    for s, o in (("l", 0), ("r", 2)):
        ch[s], ct[s] = clean(m.C[:, o]), clean(m.C[:, o + 1])
        if contacts and s in contacts:                                   # own contact times: [(from, to, heel, ball)]
            for t0, t1, hh, bb in contacts[s]: k = (c.t >= t0 - 1e-6) & (c.t <= t1 + 1e-6); ch[s][k], ct[s][k] = hh, bb
    if dz is None:
        z = [m.P[:, SX[SIDE[s] + "Foot"], 2][(ch[s] > 0) & (ct[s] > 0)] for s in "lr"]; z = np.concatenate(z); dz = ANKZ - float(np.median(z)) if len(z) > 5 else (.15 if "raw" not in m.src else 1.5); c.dz = dz
    X = m.P + A(0, 0, dz); GQ = {}
    # body
    R = lambda n: G[:, SX[n]]; GQ["pelvis"] = qm(R("Hips"), QT["pelvis"])
    for b, a, b2, w in SPINE: GQ[b] = qm(slerp(R(a), R(b2), np.full(N, float(w))), QT[b])
    if chest is not None:                                                # extra turns: f(bone) -> quaternion in front of the bone
        for b in ("spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"): GQ[b] = qm(chest(b), GQ[b])
    if headq is not None:
        for b, w in (("neck_01", .3), ("neck_02", .6), ("head", 1.)): GQ[b] = qm(slerp(np.broadcast_to(A(0, 0, 0, 1), (N, 4)), np.broadcast_to(headq, (N, 4)), np.full(N, w)), GQ[b])
    Rch = qm(GQ["spine_05"], qc(QT["spine_05"]))
    for s in "lr": D = qm(qc(R("Chest")), R(SIDE[s] + "Shoulder")); GQ["clavicle_" + s] = qm(Rch, qm(qm(D, qc(CLAVS[s])), CLAV0[s]))
    hj = (X[:, SX["LeftLeg"]] + X[:, SX["RightLeg"]]) / 2; mid = (GREFP[TH["l"]] + GREFP[TH["r"]]) / 2 - GREFP[1]; Rp = R("Hips"); pel = hj - qv(Rp, np.broadcast_to(mid, (N, 3))); pel = pel + pelvis if pelvis is not None else pel; pel = pel + Zup * lift["body"][:, None] if lift else pel
    # feet
    FQ, BQ, AN = {}, {}, {}
    for s in "lr":
        S = SIDE[s]; Rf = R(S + "Foot"); Rt = R(S + "ToeBase"); an = X[:, SX[S + "Foot"]] + (qv(Rf, np.broadcast_to(A(0, 0, 1.), (N, 3))) - Zup) * 1.4
        if feet == "lock":
            both, toe = smooth_w(ch[s] * ct[s], loop), smooth_w(ct[s], loop, 2)
            if flat: Rf = flatten(Rf, both)
            Rf = hold_yaw(Rf, np.maximum(ch[s], ct[s]), loop); Rt = qm(Rt, A(0, 0, 0, 1)); Rt = flatten(Rt, toe) if toes else Rt; an = footfix(s, an, Rf, c) if footfix is not None else an; an = lock(an, Rf, ch[s], ct[s], s, v, loop, ground=0. if ground is None else ground[s])
        if lift: an = an + Zup * lift["foot_" + s][:, None]
        FQ[s], BQ[s], AN[s] = qm(Rf, QT["foot_" + s]), qm(Rt, QT["ball_" + s]), an
        if getattr(m, "Rf", None): pass
    # hips low enough for both feet
    need = np.zeros(N); reach = .9915 * (abs(REFP[CA["l"]][0]) + abs(REFP[FO["l"]][0]))
    for s in "lr":
        hp = pel + qv(Rp, np.broadcast_to(GREFP[TH[s]] - GREFP[1], (N, 3))); d = AN[s] - hp; hor = d[:, 0]**2 + d[:, 1]**2; okz = np.sqrt(np.maximum(reach**2 - hor, 1.)); w = np.maximum(ch[s], ct[s]); need = np.maximum(need, np.where(w > 0, -d[:, 2] - okz, 0))
    if feet == "lock" and need.max() > 0: nd = gsm(np.clip(need, 0, 8), 2., loop, 7); pel[:, 2] -= nd; c.lowered = float(nd.max())
    # write body
    P[:, 1] = pel; Q[:, 1] = GQ["pelvis"]; order = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head", "clavicle_l", "clavicle_r"]
    for b in order: i = IX[b]; Q[:, i] = qm(qc(GQ[NAMES[PAR[i]]]), GQ[b])
    gp, gq = fk(P, Q); c.reach = {}
    for s in "lr":                                                       # legs
        S = SIDE[s]; g = -SG[s]; pole = qv(R(S + "Leg"), np.broadcast_to(A(0, 1, 0), (N, 3))); pole = pole if legpole is None else legpole(s, pole); w_ = []; q1, q2, T2 = limb(gp[:, TH[s]], AN[s], abs(REFP[CA[s]][0]), abs(REFP[FO[s]][0]), pole, g, w_); c.reach["leg_" + s] = round(w_[0], 2)
        Q[:, TH[s]] = qm(qc(gq[:, 1]), q1); Q[:, CA[s]] = qm(qc(q1), q2); Q[:, FO[s]] = qm(qc(q2), FQ[s]); Q[:, BA[s]] = qm(qc(FQ[s]), BQ[s])
    shm = (gp[:, UP["l"]] + gp[:, UP["r"]]) / 2; shs = (X[:, SX["LeftArm"]] + X[:, SX["RightArm"]]) / 2; Rc = Rch; dR = qm(Rch, qc(R("Chest")))
    WD, HD, ED = {}, {}, {}; info = dict(gp=gp, gq=gq, Rc=Rc, shm=shm, AN=AN, t=c.t, c=c, m=m, dR=dR, X=X)
    for s in "lr":                                                       # hand goals
        S = SIDE[s]; g = SG[s]; so = X[:, SX[S + "Arm"]]; w = X[:, SX[S + "Hand"]]; la, lb = abs(REFP[LO[s]][0]), abs(REFP[HA[s]][0]); wd = gp[:, UP[s]] + qv(dR, w - so) * (la + lb) / 55.8; wa = shm + qv(dR, w - shs); lat = np.abs(qv(qc(Rc), wa - shm)[:, 0]); k = 1 - sstep((lat - hands_abs[0]) / (hands_abs[1] - hands_abs[0])); W_ = wd + (wa - wd) * k[:, None]; HQ = qm(qm(dR, R(S + "Hand")), QT["hand_" + s]); el = qv(qm(dR, R(S + "Arm")), np.broadcast_to(A(0, -1, 0), (N, 3)))
        if handfix is not None: r = handfix(s, W_, HQ, el, info); W_, HQ, el = r if r is not None else (W_, HQ, el)
        if lift: W_ = W_ + Zup * lift["hand_" + s][:, None]; el = norm(el) + Zup * (lift["elbow_" + s] / 9.)[:, None]
        WD[s], HD[s], ED[s] = W_, HQ, el
    if handboth is not None: handboth(WD, HD, ED, info)
    for s in "lr":                                                       # arms
        W_, HQ, el = WD[s], HD[s], ED[s]; g = SG[s]; la, lb = abs(REFP[LO[s]][0]), abs(REFP[HA[s]][0]); w_ = []; q1, q2, _ = limb(gp[:, UP[s]], W_, la, lb, el, g, w_); HQ = wrist_limit(q2, HQ, s, wristmax, loop); c.reach["arm_" + s] = round(w_[0], 2); Q[:, UP[s]] = qm(qc(gq[:, CL[s]]), q1); Q[:, LO[s]] = qm(qc(q1), q2); Q[:, HA[s]] = qm(qc(q2), HQ)
        fv = fingers[s] if isinstance(fingers, dict) else fingers; side = [i for i in FING if NAMES[i].endswith("_" + s)]; sel = [j for j, i in enumerate(FING) if NAMES[i].endswith("_" + s)]
        if isinstance(fv, list): q = qspl([t for t, _ in fv], [fing(x)[sel] for _, x in fv], c.t, c.dur if loop else None)
        else: q = np.repeat(fing(fv)[sel][None], N, 0)
        nz = noise(c.t, c.dur, seed * 31 + (s == "l") + len(name), loop=loop, n=4)
        for j, i in enumerate(side): Q[:, i] = qm(q[:, j], qaa(np.broadcast_to(Zup, (N, 3)), 2.4 * nz[:, ord(NAMES[i][0]) % 4])) if "_01" in NAMES[i] else q[:, j]
    if post is not None: post(c)
    if root is not None: c.K["root"] = [(t, r) for t, r in zip(c.t, root)]; c.ch_root = np.asarray(root, float); c.ch = (lambda f: (lambda n: c.ch_root if n == "root" else f(n)))(c.ch)
    c.root = root_motion; c.rebase = root is not None and getattr(m, "rebase", False)
    if v and marks: c.markers = markers(ch, c.t, loop)
    c.contact = (ch, ct); c.finish(); c.v = v; c.name = name; return c


def wrist_limit(q2, HQ, s, mx, loop=False):
    """no hand bends more than a wrist can: bend up to mx degrees (soft from .65 mx on), turn -115..165 degrees against the forearm"""
    X = np.broadcast_to(A(1, 0, 0), HQ.shape[:-1] + (3,)); d = qm(qm(qc(q2), HQ), qc(REFQ[HA[s]])); d = np.where(d[:, 3:4] < 0, -d, d); tw = np.degrees(2 * np.arctan2(d[:, 0], d[:, 3])); r = qlog(qm(qaa(X, -tw), d)); a = np.linalg.norm(r, axis=1); a0 = .65 * mx; b = np.where(a > a0, a0 + (mx - a0) * (1 - np.exp(-(a - a0) / (mx - a0))), a); tw = (tw - 25 + 180) % 360 - 180 + 25; good = a < 88
    if good.any() and not good.all(): i = np.arange(len(tw)); tw = np.interp(i, i[good], tw[good]); r2 = qm(qaa(X, -tw), d); r2 = np.where(r2[:, 3:4] < 0, -r2, r2); r = np.where(good[:, None], r, qlog(r2)); a = np.linalg.norm(r, axis=1); b = np.where(a > a0, a0 + (mx - a0) * (1 - np.exp(-(a - a0) / (mx - a0))), a)       # near a right angle the turn cannot be read: take it from the frames around
    tw = np.clip(tw, -115, 165)
    if not good.all(): v = gsm(np.concatenate([tw[:, None], r * (b / np.maximum(a, 1e-6))[:, None]], 1), 1.6, loop); tw, r = v[:, 0], v[:, 1:]; a = b = np.ones(len(tw))
    return qm(q2, qm(qm(qaa(X, tw), qexp(r * (b / np.maximum(a, 1e-6))[:, None])), np.broadcast_to(REFQ[HA[s]], HQ.shape)))


def onfloor(make, loop=False, it=5, floor=0., soft=1., knees=False):
    """solves a clip again and again and lifts hands, elbows, body and feet until no skin is under the floor. make(lift) -> clip. floor: height of the surface (number, or f(points, group) -> heights)"""
    from view import body, skin
    b = body(); pick = np.arange(0, len(b["v"]), 5); SUB = dict(b, v=b["v"][pick], wi=b["wi"][pick], w=b["w"][pick]); bn = [NAMES[i] for i in SUB["wi"][:, 0]]
    def grp(n):
        s = n[-2:]; k = n[:-2] if s in ("_l", "_r") else n
        if s in ("_l", "_r") and (k == "hand" or k.split("_")[0] in ("thumb", "index", "middle", "ring", "pinky") or k == "lowerarm_twist_01"): return "hand" + s
        if s in ("_l", "_r") and k in ("lowerarm", "lowerarm_twist_02"): return "elbow" + s
        if s in ("_l", "_r") and k in ("foot", "ball"): return "foot" + s
        return "body" if not k.startswith("upperarm") and (knees or not k.startswith("calf")) else ""
    g = np.array([grp(n) for n in bn]); K = ("body", "hand_l", "hand_r", "elbow_l", "elbow_r", "foot_l", "foot_r"); c = make(None); lift = {k: np.zeros(c.N) for k in K}
    for i in range(it):
        gp, gq = fk(c.P, c.Q); low = {k: np.zeros(c.N) for k in K}
        for f in range(c.N):
            v = skin(SUB, gp[f], gq[f])
            for k in K: q = v[g == k]; low[k][f] = float((q[:, 2] - (floor(q, k) if callable(floor) else floor)).min())
        c.low = {k: round(float(low[k].min()), 1) for k in K}
        if min(c.low.values()) > -1.: break
        for k in K: lift[k] = lift[k] + gsm(np.maximum(0, -low[k] - .3), soft, loop, 3)
        c = make(lift)
    return c


def markers(ch, t, loop):
    out = []
    for s, n in (("l", "L"), ("r", "R")):
        k = ch[s][:-1] if loop else ch[s]
        for i in range(len(k)):
            if k[i] and not k[i - 1]: out.append([n, round(float(t[i]), 4)])
    return sorted(out, key=lambda x: x[1])


def world(c):
    """component space joints with the root path inside"""
    return fk(c.P, c.Q)


def report(c):
    """numbers of a finished clip: sliding of planted feet (cm over one contact), floor, wrists, jitter, loop gap"""
    gp, gq = fk(c.P, c.Q); ch, ct = c.contact; o = {}; n = c.N; slip = [0.]; ps = [0.]; low = 9.; vel = np.arange(n)[:, None] * A(0, c.v / 30., 0)
    for s in "lr":
        Rf = qm(gq[:, FO[s]], qc(QT["foot_" + s])); an = gp[:, FO[s]]; pts = {"heel": (an + qv(Rf, np.broadcast_to(HEELT, an.shape)), ch[s]), "ball": (gp[:, BA[s]], ct[s])}
        for k, (p, w) in pts.items():
            low = min(low, float(p[:, 2].min()) - (BALLZ if k == "ball" else 0)) if not getattr(c, "root", False) else 0; q = p[:, :2] + vel[:, :2]; i = 0
            while i < n:
                if w[i] < .5: i += 1; continue
                j = i
                while j < n and w[j] > .5: j += 1
                if j - i > 2: z = q[i:j]; slip.append(float(np.linalg.norm(z.max(0) - z.min(0)))); ps.append(float(np.linalg.norm(np.diff(z, axis=0), axis=1).max()))
                i = j
    x = gp[:, [HA["l"], HA["r"], FO["l"], FO["r"], NK[2], 1]]; x = np.concatenate([x[-4:-1], x, x[1:4]]) if c.loop else x; j3 = np.linalg.norm(np.diff(x, 3, axis=0), axis=-1); o["slip"] = round(max(slip), 2); o["slip_frame"] = round(max(ps), 2); o["low"] = round(low, 1); o["jerk"] = [round(float(v), 1) for v in np.percentile(j3, 98, axis=0)]
    for s in "lr":
        sw = qm(c.Q[:, HA[s]], qc(REFQ[HA[s]])); tw = c.notes["wrist_" + s]; r = qm(qaa(np.broadcast_to(A(1, 0, 0), (n, 3)), -tw), sw); o["wrist_" + s] = (int(tw.min()), int(tw.max()), int(np.linalg.norm(qlog(r), axis=1).max()))
    dq = np.degrees(2 * np.arccos(np.abs((c.Q[1:] * c.Q[:-1]).sum(-1)).clip(0, 1))); k = np.unravel_index(dq.argmax(), dq.shape); o["turn"] = f"{dq.max():.0f} {NAMES[k[1]]}@{k[0]}"; o["reach"] = c.reach; o["loop_gap"] = round(float(np.abs(gp[0] - gp[-1]).max()), 2) if c.loop else None; return o


def save(c):
    """like rig.Clip.save, but into SourceArt/Animations/kimodo/clips"""
    d = KIM + "clips/"; os.makedirs(d, exist_ok=True); hdr = dict(name="A_" + c.name, frames=c.N - 1, fps=FPS, length=c.dur, loop=c.loop, root_motion=c.root, desc=c.desc, speed=c.speed, start=[round(float(x), 3) for x in getattr(c, "start", [])], markers=getattr(c, "markers", []), curves={k: [round(float(x), 4) for x in v] for k, v in c.curves.items()}, bones=NAMES, source=getattr(c, "src", ""))
    with gzip.open(d + f"A_{c.name}.anim.gz", "wb", 6) as f: h = json.dumps(hdr).encode(); f.write(len(h).to_bytes(4, "little") + h + np.concatenate([c.P, c.Q], -1).astype("<f4").tobytes())
