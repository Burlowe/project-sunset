"""Pose rig in code: keys on controls -> splines -> body, legs and arms with inverse kinematics -> local bone tracks.

    c = Clip("Wave", 2.4, base="MM_Idle")                    # base: an Epic clip name (resampled to the length), or "stand"
    c.k(0.3, pelvis=(x, y, z), prot=(pitch, roll, yaw), spine=(p, r, y), head=(p, r, y), hr=W((x, y, z), f=.., p=.., el=.., s="c"))
    c.solve(); c.save()

Units cm and degrees, component space: +Y = front, +X = the character's LEFT, +Z = up. pitch + = to the front / down, roll + = to the left, yaw + = turn to the left.
Channels:  pelvis (offset)  prot  spine  head (relative to the chest)  look (absolute, replaces head)  cl_l cl_r (up, forward)  hl hr (W target, A angles or None = arm of the base)
           twist (one number: turn around the body's own long axis)  fl fr (F target or None = foot of the base)  kl kr (knee direction)  fil fir (finger preset or mix)  root (x, y, z, yaw)."""
import gzip, json, sys
from scipy.interpolate import PchipInterpolator, CubicSpline
from skel import *
FPS = 30
L, R = "l", "r"
UP, LO, HA, CL = ({s: IX[f"{b}_{s}"] for s in "lr"} for b in ("upperarm", "lowerarm", "hand", "clavicle"))
TH, CA, FO, BA = ({s: IX[f"{b}_{s}"] for s in "lr"} for b in ("thigh", "calf", "foot", "ball"))
SP = [IX[f"spine_0{i}"] for i in range(1, 6)]; NK = [IX["neck_01"], IX["neck_02"], IX["head"]]
SW, NW = (.16, .36, .60, .84, 1.), (.32, .62, 1.)
FING = [i for i, n in enumerate(NAMES) if any(n.startswith(f) for f in ("thumb", "index", "middle", "ring", "pinky"))]
SG = {"l": 1., "r": -1.}                                             # sign of the bone axes in the arms; the legs are the other way round
ANK = {s: GREFP[FO[s]] for s in "lr"}; ANKZ = ANK["l"][2]; BALLV = {s: GREFP[BA[s]] - GREFP[FO[s]] for s in "lr"}
CHEST0 = (GREFP[UP["l"]] + GREFP[UP["r"]]) / 2


class W:
    """Hand target. pos: palm centre (or wrist with at="wrist"), f: finger direction, p: palm normal (out of the palm), el: elbow direction, s: space w(orld) c(hest) p(elvis) h(ead)."""
    def __init__(o, pos, f=None, p=None, el=None, s="w", at="palm"): o.pos, o.f, o.p, o.el, o.s, o.at = A(*pos), f, p, el, s, at


def G(side, pos, p, th, el=None, s="w", at="palm"):
    """Grip on a stick: thumb direction th along the stick; palm normal p, or None = turn the hand around the stick so that the wrist stays straight."""
    if p is None: w = W(pos, el=el, s=s, at=at); w.th = norm(A(*th)); return w
    g = 1. if side == "l" else -1.; p = norm(A(*p)); f = g * np.cross(p, norm(A(*th))); return W(pos, f=tuple(f), p=tuple(p), el=el, s=s, at=at)


class Ang:
    """Arm by angles, relative to the chest: swing forward, out to the side, inward turn of the upper arm, elbow bend, inward turn of the hand, wrist bend to the palm."""
    def __init__(s, swing=0, out=8, turn=0, elbow=15, pron=0, wrist=0): s.v = A(swing, out, turn, elbow, pron, wrist)


class F:
    """Foot target: x, y of the ankle over the flat sole, z = height of the sole, yaw (+ = to the left), pitch + = heel up (turns around the ball), - = toes up (around the heel), roll + = to the left, toe = extra toe bend (None: toes stay flat while the heel is up)."""
    def __init__(s, x, y, z=0, yaw=0, pitch=0, roll=0, toe=0): s.v = A(x, y, z, yaw, pitch, roll, toe)


def hipat(x, y, z, prot):
    """pelvis offset that brings the middle of the hip joints to a point"""
    m = (GREFP[TH["l"]] + GREFP[TH["r"]]) / 2 - GREFP[1]; return tuple(A(x, y, z) - qv(euler(*map(float, prot)), m) - GREFP[1])


def grip_dir(S, pos, th, el, g, la, lb):
    """finger direction and palm normal for a straight wrist (at most 28 degrees sideways)"""
    f = norm(pos - S); f = norm(f - th * (f @ th))
    for _ in range(6):
        p = g * np.cross(th, f); w = pos - f * 8.2 - p * 2.2; q1, q2, T = limb(S[None], w[None], la, lb, el[None], g); fo = qv(q2[0], A(g, 0, 0)); f0 = fo - th * (fo @ th); f0 = norm(f0) if np.linalg.norm(f0) > .15 else f; dev = np.degrees(np.arccos(np.clip(f0 @ fo, -1, 1))); f = norm(f0 + (fo - f0) * max(0, dev - 28) / max(dev, 1e-3))
        p = np.cross(th, f) * g
    return f, norm(p)


def mir(v): return None if v is None else A(-v[0], *v[1:])


def mirror(d):
    """Mirrored copy of a key dictionary."""
    o = {}; sw = {"hl": "hr", "hr": "hl", "fl": "fr", "fr": "fl", "kl": "kr", "kr": "kl", "cl_l": "cl_r", "cl_r": "cl_l", "fil": "fir", "fir": "fil"}
    for k, v in d.items():
        if k in ("prot", "spine", "head", "look"): v = (v[0], -v[1], -v[2])
        elif k in ("pelvis", "kl", "kr"): v = None if v is None else tuple(mir(v))
        elif isinstance(v, W): v = W(mir(v.pos), *(None if q is None else mir(q) for q in (v.f, v.p, v.el)), s=v.s, at=v.at)
        elif isinstance(v, F): w = v.v.copy(); w[[0, 3, 5]] *= -1; v = F(*w)
        o[sw.get(k, k)] = v
    return o


# ---------------------------------------------------------------- fingers
def _hand(name, frame, side="l"): P, Q, _ = load(name); return Q[frame][[IX[NAMES[i][:-1] + side] for i in FING]]
def _curl(deg, thumb=(0, 0, 0), spread=0, only=None):
    """angles for the three joints on top of the bind pose; + = closes"""
    q = REFQ[FING].copy()
    for j, i in enumerate(FING):
        n = NAMES[i]; fgr, jt = n.split("_")[0], n.split("_")[1]
        if jt == "metacarpal": continue
        k = int(jt) - 1
        if fgr == "thumb": q[j] = qm(q[j], qm(qaa(A(0, 0, 1), -thumb[k]), qaa(A(0, 1, 0), thumb[2] if k == 0 and len(thumb) > 2 and False else 0)))
        else:
            d = deg[fgr] if isinstance(deg, dict) else deg; sp = {"index": -1, "middle": -.2, "ring": .5, "pinky": 1.2}[fgr] * spread if k == 0 else 0; q[j] = qm(qm(q[j], qaa(A(0, 1, 0), sp)), qaa(A(0, 0, 1), -d[k]))
    return q


FIN = {"relax": _hand("MM_Idle", 0), "bind": REFQ[FING], "flat": _curl((-18, -12, -8), (-8, -10, -6)), "spread": _curl((-20, -12, -8), (-14, -12, -8), 9), "fist": _hand("MM_ChargedAttack", 0), "soft": _curl((6, 10, 6), (4, 6, 6)),
       "grip": _curl((38, 48, 28), (14, 22, 20)), "hold": _curl((22, 34, 22), (10, 16, 16)), "point": _curl({"index": (-16, -10, -8), "middle": (62, 78, 44), "ring": (64, 80, 44), "pinky": (62, 78, 44)}, (24, 34, 30)),
       "phone": _curl({"index": (16, 26, 16), "middle": (22, 32, 20), "ring": (26, 36, 22), "pinky": (30, 40, 26)}, (-2, 8, 6))}


def fing(v):
    """name, (a, b, weight) or array"""
    if isinstance(v, str): return FIN[v]
    if isinstance(v, tuple): return slerp(FIN[v[0]], FIN[v[1]], np.full(len(FING), v[2]))
    return v


# ---------------------------------------------------------------- splines
EASE = [True, True]                                                    # Clip.ease: soft first and last key


def spl(ts, vs, t, period=None, smooth=False):
    ts, vs = np.asarray(ts, float), np.asarray(vs, float); o = np.argsort(ts, kind="stable"); ts, vs = ts[o], vs[o]
    keep = np.r_[np.diff(ts) > 1e-6, True]; ts, vs = ts[keep], vs[keep]                       # two keys at the same time: the later one counts
    if len(ts) == 1: return np.repeat(vs[:1], len(t), 0)
    if period:
        k = ts < period - 1e-6; ts, vs = ts[k], vs[k]
        if len(ts) == 1: return np.repeat(vs[:1], len(t), 0)
        if smooth: return CubicSpline(np.r_[ts, ts[0] + period], np.concatenate([vs, vs[:1]]), bc_type="periodic")(t)
        ts = np.concatenate([ts - period, ts, ts + period]); vs = np.concatenate([vs] * 3); return PchipInterpolator(ts, vs)(t)
    lo, hi = t[0], t[-1]; t = np.clip(t, ts[0], ts[-1])
    if EASE[0] or ts[0] > lo + 1e-6: ts, vs = np.r_[ts[0] - 1, ts], np.concatenate([vs[:1], vs])          # start and stop softly
    if EASE[1] or ts[-1] < hi - 1e-6: ts, vs = np.r_[ts, ts[-1] + 1], np.concatenate([vs, vs[-1:]])
    return CubicSpline(ts, vs, bc_type="clamped")(t) if smooth else PchipInterpolator(ts, vs)(t)


def qspl(ts, qs, t, period=None, smooth=False):
    qs = np.array(qs, float); o = np.argsort(ts, kind="stable"); ts, qs = np.asarray(ts, float)[o], qs[o]
    for i in range(1, len(qs)): qs[i] = np.where((qs[i] * qs[i - 1]).sum(-1, keepdims=True) < 0, -qs[i], qs[i])
    return qn(spl(ts, qs, t, period, smooth))


def noise(t, dur, seed, freqs=(.25, .5, .9), n=3, loop=True):
    """soft random movement, about -1..1, repeats after dur"""
    r = np.random.default_rng(seed); o = np.zeros((len(t), n))
    for i, f in enumerate(freqs):
        k = max(1, round(f * dur)) if loop else f * dur; o += np.sin(2 * np.pi * (k * t[:, None] / dur + r.random(n))) * (.62**i) * r.uniform(.6, 1, n)
    return o / 1.7


def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- inverse kinematics
def limb(S, T, la, lb, pole, sg, warn=None, wgt=None):
    """Two bone chain from S to T; returns the two bone rotations and the reached end. The elbow or knee points to pole; the hinge turns only around the bones' Z axis."""
    d = T - S; D = np.linalg.norm(d, axis=-1, keepdims=True); u = d / np.maximum(D, 1e-6); mx = (la + lb); soft = .992 * mx; over = D - soft; D2 = np.where(over > 0, soft + (mx * .9995 - soft) * (1 - np.exp(-over / (mx - soft))), D); D2 = np.maximum(D2, abs(la - lb) + 2.)
    if warn is not None: x_ = (D - mx)[:, 0] * (1 if wgt is None else wgt > .6); warn.append(float(x_.max())); warn.append(int(x_.argmax()) / FPS)
    v = pole - (pole * u).sum(-1, keepdims=True) * u; v = norm(v); x = (la**2 - lb**2 + D2**2) / (2 * D2); h = np.sqrt(np.maximum(la**2 - x**2, 1e-4)); E = S + u * x + v * h; T2 = S + u * D2
    a, f = norm(E - S), norm(T2 - E); b = norm(-(v - (v * a).sum(-1, keepdims=True) * a)); Z = np.cross(a, b); q1 = m2q(sg * a, sg * b, Z); b2 = norm(np.cross(Z, f)); q2 = m2q(sg * f, sg * b2, Z); return q1, q2, T2


def handq(f, p, sg): f = norm(np.asarray(f, float)); p = np.asarray(p, float); p = norm(p - (p * f).sum(-1, keepdims=True) * f); X, Y = sg * f, -sg * p; return m2q(X, Y, np.cross(X, Y))


HANG = {}                                                             # neutral hanging arm for the angle controls (upper arm straight down, thumb to the front)
for s in "lr":
    a = A(0, 0, -1.); b = A(0, 1., 0); HANG[s] = m2q(SG[s] * a, SG[s] * b, np.cross(a, b))


def armfk(v, s):
    """v [N, 6] of Ang -> rotations in chest axes: upper arm, lower arm, hand"""
    g = SG[s]; N = len(v); X, Y, Zz = (np.broadcast_to(A(*e), (N, 3)) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    q = qm(qaa(X, v[:, 0]), qm(qaa(Y, -g * v[:, 1]), qm(qaa(Zz, g * v[:, 2]), np.broadcast_to(HANG[s], (N, 4))))); lo = qm(q, qaa(Zz, v[:, 3])); h = qm(qm(lo, REFQ[HA[s]]), qm(qaa(X, -v[:, 4] + 22), qaa(Zz, -v[:, 5]))); return q, lo, h


class Clip:
    def __init__(s, name, dur, loop=False, base="stand", root=False, t0=0., t1=None, desc="", lag=None, smooth=False, speed=None):
        s.name, s.loop, s.root, s.desc, s.lag, s.smooth, s.speed = name, loop, root, desc, lag or {}, smooth, speed; s.N = int(round(dur * FPS)) + 1; s.dur = (s.N - 1) / FPS; s.t = np.arange(s.N) / FPS
        s.K = {}; s.add = {}; s.post = []; s.warn = []; s.notes = {}; s.curves = {}
        if base == "stand":
            P, Q, _ = load("MM_Idle"); s.P, s.Q = np.repeat(REFP[None], s.N, 0), np.repeat(REFQ[None], s.N, 0)
            for i in [UP[L], LO[L], HA[L], UP[R], LO[R], HA[R]] + FING: s.Q[:, i] = Q[0, i]
            for a in "lr": s.Q[:, UP[a]] = Q[0, UP["l"]]; s.Q[:, LO[a]] = Q[0, LO["l"]]; s.Q[:, HA[a]] = Q[0, HA["l"]]
        else: s.set_base(*((load(base)[:2]) if isinstance(base, str) else base), t0, t1)

    def set_base(s, P, Q, t0=0., t1=None):
        """resamples P, Q (30 fps) from t0..t1 to the length of the clip; the root goes to zero"""
        t1 = (len(P) - 1) / FPS if t1 is None else t1; x = np.clip((t0 + (t1 - t0) * s.t / s.dur) * FPS, 0, len(P) - 1); i = np.minimum(x.astype(int), len(P) - 2); f = x - i; s.P = P[i] + (P[i + 1] - P[i]) * f[:, None, None]; s.Q = slerp(Q[i], Q[i + 1], np.repeat(f[:, None], NB, 1)); s.P[:, 0] = 0; s.Q[:, 0] = A(0, 0, 0, 1)

    def k(s, t, **d):
        for n, v in d.items():
            for m in ({"h": ("hl", "hr"), "fi": ("fil", "fir"), "cl": ("cl_l", "cl_r")}.get(n, (n,))): s.K.setdefault(m, []).append((float(t), v))
        return s

    def step(s, foot, t0, t1, to, h=9, heel=38, toe=-14):
        """One step of a planted foot from its last key to F to: heel peels off, foot swings, lands on the heel."""
        a = [v for t, v in s.K[foot] if t <= t0 + 1e-6][-1].v; b = to.v; T = t1 - t0; k = lambda f, u, z, p: s.k(t0 + T * f, **{foot: F(*(a[:2] + (b[:2] - a[:2]) * u), a[2] + (b[2] - a[2]) * sstep(np.array(u * 1.3)) + z, a[3] + (b[3] - a[3]) * u, p)})
        k(0, 0, 0, a[4]); k(.22, .04, .5, heel); k(.5, .5, h, heel * .45); k(.82, .95, h * .32, toe); s.k(t1, **{foot: to}); return s

    def ch(s, n):
        """sampled control or None"""
        if n not in s.K: return None
        ks = [(t, v) for t, v in s.K[n]]; return spl([t for t, _ in ks], [np.atleast_1d(np.asarray(v, float)) for _, v in ks], s._t(n), s.dur if s.loop else None, s.smooth)

    def _t(s, n): lag = s.lag.get(n, 0); return (s.t - lag) % s.dur if s.loop and lag else s.t - lag

    def alive(s, amp=1., breath=3.6, seed=1, head=1., hands=1.):
        """breathing and small balance movements on top of everything"""
        n = max(1, round(s.dur / breath)); w = 2 * np.pi * n * s.t / s.dur if s.loop else 2 * np.pi * s.t / breath; b = np.sin(w) + .25 * np.sin(2 * w - .6); z = lambda k: noise(s.t, s.dur, seed * 97 + k, loop=s.loop)
        s.plus("spine", np.stack([-1.1 * b, 0 * b, 0 * b], 1) * amp + z(1) * A(.7, .8, 1.0) * amp); s.plus("head", np.stack([.8 * b, 0 * b, 0 * b], 1) * amp * .6 + z(2) * A(1.6, 1.2, 2.6) * head); s.plus("pelvis", z(3) * A(.55, .45, .12) * amp - np.stack([0 * b, 0 * b, .10 * b], 1))
        for q, k in (("cl_l", 4), ("cl_r", 5)): s.plus(q, np.stack([1.5 * np.sin(w - .35), .5 * b], 1) * amp)
        s.plus("hl", z(6) * .45 * hands); s.plus("hr", z(7) * .45 * hands); s.lively = seed; return s

    def plus(s, n, arr): s.add[n] = s.add.get(n, 0) + arr; return s

    def get(s, n, zero=(0, 0, 0)):
        v = s.ch(n); v = np.broadcast_to(A(*zero), (s.N, len(zero))).copy() if v is None else v; return v + s.add.get(n, 0)

    # ------------------------------------------------------------ solve
    def solve(s):
        EASE[:] = getattr(s, "ease", (True, True)); N = s.N; P, Q = s.P.copy(), s.Q.copy(); gp0, gq0 = fk(P, Q); GQ = {}
        pel, pr, sp = s.get("pelvis"), s.get("prot"), s.get("spine"); Rp = euler(*pr.T); Rp = qm(Rp, euler(0 * pr[:, 0], 0 * pr[:, 0], s.get("twist", (0,))[:, 0])) if "twist" in s.K else Rp; GP1 = gp0[:, 1] + pel; GQ[1] = qm(Rp, gq0[:, 1])
        for w, i in zip(SW, SP): GQ[i] = qm(qm(Rp, euler(*(sp * w).T)), gq0[:, i])
        Rc = qm(Rp, euler(*sp.T))
        if "look" in s.K: lk = s.ch("look") + s.add.get("head", 0); rel = qm(qc(Rc), euler(*lk.T))
        else: rel = euler(*s.get("head").T)
        for w, i in zip(NW, NK): GQ[i] = qm(qm(Rc, slerp(np.broadcast_to(A(0, 0, 0, 1), rel.shape), rel, np.full(N, w))), gq0[:, i])
        for a in "lr":
            c = s.get("cl_" + a, (0, 0)); g = SG[a]; Y, Zz = np.broadcast_to(A(0, 1, 0), (N, 3)), np.broadcast_to(A(0, 0, 1), (N, 3)); GQ[CL[a]] = qm(qm(Rc, qm(qaa(Zz, g * c[:, 1]), qaa(Y, -g * c[:, 0]))), gq0[:, CL[a]])
        P[:, 1] = GP1; Q[:, 1] = GQ[1]
        for i in SP + NK + [CL["l"], CL["r"]]: Q[:, i] = qm(qc(GQ[PAR[i]]), GQ[i])
        gp, gq = fk(P, Q); Rh = qm(Rc, rel); head0 = GREFP[NK[2]]
        ch0 = (gp[:, UP["l"]] + gp[:, UP["r"]]) / 2; tor = gp[:, SP[4]] + qv(Rc, np.broadcast_to(CHEST0 - GREFP[SP[4]], (N, 3)))              # chest origin: between the shoulder joints, not moved by the clavicles
        SPC = {"w": (np.zeros((N, 3)), np.broadcast_to(A(0, 0, 0, 1), (N, 4))), "c": (tor, Rc), "p": (gp[:, 1], Rp), "h": (gp[:, NK[2]], Rh)}; s.spaces = SPC; s.Rc, s.Rp, s.Rh = Rc, Rp, Rh
        # legs
        for a in "lr":
            g = -SG[a]; kn = s.K.get("f" + a); la, lb = abs(REFP[CA[a]][0]), abs(REFP[FO[a]][0]); S = gp[:, TH[a]]; bt, bq, bb = gp0[:, FO[a]], gq0[:, FO[a]], gq0[:, BA[a]]
            f0, c0, t0 = gp0[:, TH[a]], gp0[:, CA[a]], gp0[:, FO[a]]; u0 = norm(t0 - f0); pb = c0 - f0; pb = pb - (pb * u0).sum(-1, keepdims=True) * u0
            if kn is None: T, FQ, BQ, yaw = bt.copy(), bq, bb, None; pole = pb
            else:
                w = np.array([v is not None for _, v in kn], float); ks = [(t, v.v) for t, v in kn if v is not None]; v = spl([t for t, _ in ks], [x for _, x in ks], s._t("f" + a), s.dur if s.loop else None, s.smooth) + s.add.get("f" + a, 0)
                T, FQ, BQ, yaw = s.foot(v, a); m = spl([t for t, _ in kn], w[:, None], s.t, s.dur if s.loop else None)
                T = bt + (T - bt) * m; FQ = slerp(bq, FQ, m[:, 0]); BQ = slerp(bb, BQ, m[:, 0]); spl_ = s.splay if hasattr(s, "splay") else 8.; Yk = euler(0 * yaw, 0 * yaw, SG[a] * spl_); lat = norm(qv(euler(0 * yaw, 0 * yaw, yaw + SG[a] * spl_ * .6), np.broadcast_to(A(1., 0, 0), (N, 3))) * .55 + qv(qm(Rp, Yk), np.broadcast_to(A(1., 0, 0), (N, 3))) * .55); pole = np.cross(lat, norm(T - S))      # knee = hinge around the hip axis, so it stays right for any direction of the leg
                pole = pole + (norm(pb) - pole) * (1 - m)
            if "k" + a in s.K: pole = s.ch("k" + a)
            w_ = []; q1, q2, T2 = limb(S, T, la, lb, pole, g, w_); s.warn.append((f"leg_{a}", w_[0], w_[1])); Q[:, TH[a]] = qm(qc(gq[:, 1]), q1); Q[:, CA[a]] = qm(qc(q1), q2); Q[:, FO[a]] = qm(qc(q2), FQ); Q[:, BA[a]] = qm(qc(FQ), BQ)
        # arms
        for a in "lr":
            g = SG[a]; ks = s.K.get("h" + a)
            if ks is None: continue
            S = gp[:, UP[a]]; la, lb = abs(REFP[LO[a]][0]), abs(REFP[HA[a]][0]); per = s.dur if s.loop else None; tt = s._t("h" + a)
            kinds = ["w" if isinstance(v, W) else "a" if isinstance(v, Ang) else "b" for _, v in ks]; T = [t for t, _ in ks]; base = (qm(gq[:, CL[a]], Q[:, UP[a]]), None, None); base = (base[0], qm(base[0], Q[:, LO[a]]), None); base = (base[0], base[1], qm(base[1], Q[:, HA[a]]))
            res, wt = [base], [spl(T, [[float(k == "b")] for k in kinds], tt, per)[:, 0]]
            if "a" in kinds:
                v = spl([t for (t, x), k in zip(ks, kinds) if k == "a"], [x.v for (t, x), k in zip(ks, kinds) if k == "a"], tt, per, s.smooth) + s.add.get("a" + a, 0); res.append(tuple(qm(Rc, q) for q in armfk(v, a))); wt.append(spl(T, [[float(k == "a")] for k in kinds], tt, per)[:, 0])
            if "w" in kinds:
                ww = [(t, x) for (t, x), k in zip(ks, kinds) if k == "w"]; sp_ = sorted({x.s for _, x in ww}); cur = None; tot = 0
                for S_ in sp_:                                          # every space gets its own spline through all keys, then they are mixed
                    po, fq, el = [], [], []
                    for t, x in ww:
                        i = int(np.clip(round((t + s.lag.get("h" + a, 0)) * FPS), 0, N - 1)); o1, q1 = SPC[x.s][0][i], SPC[x.s][1][i]; o2, q2 = SPC[S_][0][i], SPC[S_][1][i]
                        if hasattr(x, "th"):
                            e_ = norm(A(*(x.el if x.el is not None else (g * .55, -.5, -.7)))); fw, pw_ = grip_dir(S[i], o1 + qv(q1, x.pos), qv(q1, x.th), qv(q1, e_), g, la, lb); x.f, x.p = qv(qc(q1), fw), qv(qc(q1), pw_)
                        f = x.f if x.f is not None else (0, .35, -.95); p = x.p if x.p is not None else (-g * .9, .1, 0); e = x.el if x.el is not None else (g * .55, -.5, -.7); hq = handq(f, p, g); pw = x.pos if x.at == "wrist" else x.pos - norm(A(*f)) * 8.2 - qv(hq, A(0, -g * 2.2, 0))
                        w = o1 + qv(q1, pw); po.append(qv(qc(q2), w - o2)); fq.append(qm(qc(q2), qm(q1, hq))); el.append(qv(qm(qc(q2), q1), norm(A(*e))))
                    tw = [t for t, _ in ww]; po = spl(tw, po, tt, per, s.smooth) + s.add.get("h" + a, 0); fq = qspl(tw, fq, tt, per, s.smooth); el = norm(spl(tw, el, tt, per, s.smooth)); w = spl(tw, [[float(x.s == S_)] for _, x in ww], tt, per).clip(0, 1); o, q = SPC[S_]; r = (o + qv(q, po), qm(q, fq), qv(q, el))
                    if cur is None: cur, tot = r, w
                    else: tot = tot + w; m = (w / np.maximum(tot, 1e-6)); cur = (cur[0] + (r[0] - cur[0]) * m, slerp(cur[1], r[1], m[:, 0]), cur[2] + (r[2] - cur[2]) * m)
                w_ = []; ww_ = spl(T, [[float(k == "w")] for k in kinds], tt, per)[:, 0]; q1, q2, _ = limb(S, cur[0], la, lb, cur[2], g, w_, ww_); s.warn.append((f"arm_{a}", w_[0], w_[1])); res.append((q1, q2, cur[1])); wt.append(spl(T, [[float(k == "w")] for k in kinds], tt, per)[:, 0])
            tot = wt[0].clip(0, 1); lo = [qm(qc(gq[:, CL[a]]), res[0][0]), qm(qc(res[0][0]), res[0][1]), qm(qc(res[0][1]), res[0][2])]
            for r, w in zip(res[1:], wt[1:]):
                w = w.clip(0, 1); tot = tot + w; m = w / np.maximum(tot, 1e-6); n = [qm(qc(gq[:, CL[a]]), r[0]), qm(qc(r[0]), r[1]), qm(qc(r[1]), r[2])]; lo = [slerp(x, y, m) for x, y in zip(lo, n)]
            for i, q in zip((UP[a], LO[a], HA[a]), lo): Q[:, i] = q
        for a in "lr":
            if "fi" + a in s.K:
                ks = s.K["fi" + a]; side = [i for i in FING if NAMES[i].endswith("_" + a)]; sel = [j for j, i in enumerate(FING) if NAMES[i].endswith("_" + a)]; q = qspl([t for t, _ in ks], [fing(v)[sel] for _, v in ks], s._t("h" + a), s.dur if s.loop else None)
                for j, i in enumerate(side): Q[:, i] = q[:, j]
            if hasattr(s, "lively"):
                n = noise(s.t, s.dur, s.lively * 31 + (a == "l"), loop=s.loop, n=4)
                for i in [i for i in FING if NAMES[i].endswith("_" + a) and "_01" in NAMES[i]]: Q[:, i] = qm(Q[:, i], qaa(np.broadcast_to(A(0, 0, 1), (N, 3)), 2.2 * n[:, hash(NAMES[i][0]) % 4 if False else ord(NAMES[i][0]) % 4]))
        s.P, s.Q = P, Q
        for f in s.post: f(s)
        s.finish(); return s

    def foot(s, v, a):
        """F values -> ankle position, foot and toe rotation"""
        x, y, z, yaw, pit, rol, toe = v.T; N = len(v); Ry = euler(0 * yaw, 0 * yaw, yaw); up, dn = np.maximum(pit, 0), np.minimum(pit, 0); Rf = qm(Ry, qm(qaa(np.broadcast_to(A(0, 1, 0), (N, 3)), rol), qaa(np.broadcast_to(A(1, 0, 0), (N, 3)), -pit))); an = np.stack([x, y, z + ANKZ], 1)
        ball = np.broadcast_to(A(BALLV[a][0], BALLV[a][1], -ANKZ), (N, 3)); heel = np.broadcast_to(A(0, -5., -ANKZ), (N, 3)); pv = np.where(pit[:, None] >= 0, ball, heel); T = an + qv(Ry, pv) - qv(Rf, pv)
        bend = np.clip(up, 0, 62) - toe; FQ = qm(Rf, GREFQ[FO[a]]); BQ = qm(qm(Rf, qaa(np.broadcast_to(A(1, 0, 0), (N, 3)), bend)), GREFQ[BA[a]]); return T, FQ, BQ, yaw

    def finish(s):
        """twist bones, ik bones, root"""
        P, Q, N = s.P, s.Q, s.N; X = np.broadcast_to(A(1, 0, 0), (N, 3))
        for a in "lr":
            d = qm(Q[:, HA[a]], qc(REFQ[HA[a]])); d = np.where(d[:, 3:4] < 0, -d, d); tw = np.unwrap(2 * np.arctan2(d[:, 0], d[:, 3])); tw = np.degrees(tw - 2 * np.pi * np.round(np.median(tw) / 2 / np.pi)); s.notes["wrist_" + a] = tw
            for b, w in (("01", .667), ("02", .333)): i = IX[f"lowerarm_twist_{b}_{a}"]; Q[:, i] = qm(qaa(X, tw * w), REFQ[i])
            d = qm(qc(REFQ[UP[a]]), Q[:, UP[a]]); d = np.where(d[:, 3:4] < 0, -d, d); tw = np.degrees(np.unwrap(2 * np.arctan2(d[:, 0], d[:, 3]))); tw = tw - 360 * np.round(np.median(tw) / 360); s.notes["upper_" + a] = tw
            for b, w in (("01", -.6), ("02", -.3)): i = IX[f"upperarm_twist_{b}_{a}"]; Q[:, i] = qm(qaa(X, np.clip(tw, -110, 110) * w), REFQ[i])
            d = qm(qc(REFQ[TH[a]]), Q[:, TH[a]]); d = np.where(d[:, 3:4] < 0, -d, d); tw = np.degrees(np.unwrap(2 * np.arctan2(d[:, 0], d[:, 3]))); tw = tw - 360 * np.round(np.median(tw) / 360)
            for b, w in (("01", -.5), ("02", -.25)): i = IX[f"thigh_twist_{b}_{a}"]; Q[:, i] = qm(qaa(X, np.clip(tw, -90, 90) * w), REFQ[i])
        rt = s.ch("root")
        if rt is not None:
            q = euler(0 * rt[:, 3], 0 * rt[:, 3], rt[:, 3]); s.Pw, s.Qw = P.copy(), Q.copy(); P[:, 1] = qv(qc(q), P[:, 1] - rt[:, :3]); Q[:, 1] = qm(qc(q), Q[:, 1]); P[:, 0] = rt[:, :3]; Q[:, 0] = q; s.rootkeys = rt
            if getattr(s, "rebase", False): s.start = rt[0].copy(); P[:, 0] = qv(qc(q[:1]), P[:, 0] - P[:1, 0]); Q[:, 0] = qm(qc(q[:1]), Q[:, 0])
        gp, gq = fk(P, Q); r0, rq = gp[:, 0], gq[:, 0]; ir = lambda i: (qv(qc(rq), gp[:, i] - r0), qm(qc(rq), gq[:, i]))
        for a in "lr": i = IX["ik_foot_" + a]; P[:, i], Q[:, i] = ir(FO[a])
        g = IX["ik_hand_gun"]; P[:, g], Q[:, g] = ir(HA["r"]); i = IX["ik_hand_l"]; P[:, i] = qv(qc(gq[:, HA["r"]]), gp[:, HA["l"]] - gp[:, HA["r"]]); Q[:, i] = qm(qc(gq[:, HA["r"]]), gq[:, HA["l"]]); P[:, IX["ik_hand_r"]] = 0; Q[:, IX["ik_hand_r"]] = A(0, 0, 0, 1); P[:, IX["center_of_mass"]] = ir(1)[0]
        for f in range(1, N): Q[f] = np.where((Q[f] * Q[f - 1]).sum(-1, keepdims=True) < 0, -Q[f], Q[f])

    # ------------------------------------------------------------ checks and output
    def check(s):
        """prints what a rigger would complain about"""
        from view import body, skin
        P, Q = s.P, s.Q; gp, gq = fk(P, Q); out = []; b = body(); I = b["wi"][:, 0]; pick = np.arange(0, len(b["v"]), 7); sub = dict(b, v=b["v"][pick], wi=b["wi"][pick], w=b["w"][pick]); lows = []
        for f in range(0, s.N, max(1, s.N // 40)): v = skin(sub, gp[f], gq[f]); j = v[:, 2].argmin(); lows.append((v[j, 2], NAMES[I[pick[j]]], f))
        m = min(lows); hi = max(lows); out.append(f"lowest {m[0]:.1f} cm ({m[1]}, {m[2] / FPS:.2f}s), highest floor gap {hi[0]:.1f} cm ({hi[2] / FPS:.2f}s)")
        for a in "lr":
            sw = qm(Q[:, HA[a]], qc(REFQ[HA[a]])); tw = s.notes["wrist_" + a]; r = qm(qaa(np.broadcast_to(A(1, 0, 0), (s.N, 3)), -tw), sw); ang = np.linalg.norm(qlog(r), axis=1); fl = np.degrees(2 * np.arctan2(qm(Q[:, LO[a]], A(0, 0, 0, 1))[:, 2] * np.sign(Q[:, LO[a], 3] + 1e-9), np.abs(Q[:, LO[a], 3])))
            kf = np.degrees(2 * np.arctan2(Q[:, CA[a], 2] * np.sign(Q[:, CA[a], 3] + 1e-9), np.abs(Q[:, CA[a], 3]))); out.append(f"{a}: wrist twist {tw.min():.0f}..{tw.max():.0f}, wrist bend max {ang.max():.0f} @{ang.argmax() / FPS:.2f}s, elbow {fl.min():.0f}..{fl.max():.0f}, knee {kf.min():.0f}..{kf.max():.0f}, upper arm twist {s.notes['upper_' + a].min():.0f}..{s.notes['upper_' + a].max():.0f}")
        nk = qlog(qm(qc(gq[:, SP[4]]), gq[:, NK[2]])) ; nr = qlog(qm(qc(GREFQ[SP[4]]), GREFQ[NK[2]])); na = np.linalg.norm(qlog(qm(qc(qm(qc(GREFQ[SP[4]]), GREFQ[NK[2]])), qm(qc(gq[:, SP[4]]), gq[:, NK[2]]))), axis=1); out.append(f"head against chest max {na.max():.0f} deg")
        sp = np.linalg.norm(np.diff(gp, axis=0), axis=-1)[:, [HA['l'], HA['r'], FO['l'], FO['r'], NK[2]]] * FPS; ac = np.abs(np.diff(sp, axis=0)).max(0); out.append("max speed cm/s hands %d %d feet %d %d head %d" % tuple(sp.max(0)))
        dq = np.degrees(2 * np.arccos(np.abs((Q[1:] * Q[:-1]).sum(-1)).clip(0, 1))); j = np.unravel_index(dq.argmax(), dq.shape); out.append(f"largest turn per frame {dq.max():.0f} deg ({NAMES[j[1]]} @{j[0] / FPS:.2f}s)")
        if s.loop: out.append(f"loop gap {np.abs(gp[0] - gp[-1]).max():.2f} cm" if s.speed is None or True else "")
        r = [f"{n} {x:.1f} cm @{y:.2f}s" for n, x, y in s.warn if x > .5]; out.append(f"out of reach: {r}" if r else "all targets reached"); print(f"== {s.name} {s.dur:.2f}s {s.N}f"); [print("  ", o) for o in out]; return s

    def save(s):
        d = OUT + "clips/"; os.makedirs(d, exist_ok=True); hdr = dict(name="A_" + s.name, frames=s.N - 1, fps=FPS, length=s.dur, loop=s.loop, root_motion=s.root, desc=s.desc, speed=s.speed, start=[round(float(x), 3) for x in getattr(s, 'start', [])], markers=getattr(s, 'markers', []), curves={k: [round(float(x), 4) for x in v] for k, v in s.curves.items()}, bones=NAMES)
        with gzip.open(d + f"A_{s.name}.anim.gz", "wb", 6) as f: h = json.dumps(hdr).encode(); f.write(len(h).to_bytes(4, "little") + h + np.concatenate([s.P, s.Q], -1).astype("<f4").tobytes())
        return s

    def sheet(s, **k):
        """Contact sheet in the space the clip was written in (car clips: the seat's space)."""
        from view import sheet; P, Q = s.P, s.Q
        if getattr(s, "rebase", False): r = s.start; q = euler(0., 0., r[3]); P, Q = P.copy(), Q.copy(); P[:, 0] = qv(q, P[:, 0]) + r[:3]; Q[:, 0] = qm(np.broadcast_to(q, Q[:, 0].shape), Q[:, 0])
        sheet("A_" + s.name, P, Q, **k); return s
