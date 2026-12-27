"""All clips made from Kimodo motions. usage: $PY Tools/art/anims2/build.py <Name> ... | all      writes SourceArt/Animations/kimodo/clips/A_<Name>.anim.gz and a comparison sheet (_raw/cmp).
The chosen samples are kept in SourceArt/Animations/kimodo/picked, so this works without the model."""
from hands import *
from pops import read
B = {}                                                                     # name -> function


def clip(f): B[f.__name__] = f; return f


def src(set_, job, i, post=True):
    """a generated sample; the first use copies it into picked/ (small, in git)"""
    p = f"{KIM}picked/{set_}_{job}_{i}{'' if post else 'r'}.npz"
    if not os.path.exists(p): m = Mo.load(job, i, post, set_); os.makedirs(KIM + "picked", exist_ok=True); L = loc30(m.Q); L = np.where(L[..., 3:4] < 0, -L, L); np.savez_compressed(p, l=np.round(L[..., :3], 5).astype(np.float32), h=np.round(m.P[:, 0], 3).astype(np.float32), c=(m.C > .5), text=str(json.loads(str(np.load(f"{RAW}gen/{set_}/{job}.npz")["meta"]))["text"]))
    z = np.load(p); v = z["l"].astype(float); L = np.concatenate([v, np.sqrt(np.maximum(0, 1 - (v**2).sum(-1, keepdims=True)))], -1); P, Q = fk30(L, z["h"].astype(float)); return Mo(P, Q, z["c"].astype(float), f"{set_}/{job}/{i}{'' if post else '/raw'} \"{z['text']}\"")


def face(m, yaw=None, at=None):
    """average direction to the front, average hips over the root (or a given point)"""
    y = float(np.median(m.heading())) if yaw is None else yaw; c = m.P[:, 0, :2].mean(0) if at is None else at; return m.turn(-y, c).shift(A(0, 2, 0))


def strikes(m, side="l"):
    """frames in which a foot comes down"""
    o = 0 if side == "l" else 2; c = clean(np.maximum(m.C[:, o], m.C[:, o + 1])); return [i for i in range(1, len(c)) if c[i] and not c[i - 1]]


def cycles_of(m, n, v, wv=5.):
    """best run of n double steps from a left strike to a left strike: (error, first frame, last frame, strikes)"""
    x, d, _ = feat(m, v); L = strikes(m); best = (1e9,)
    for k in range(len(L) - n):
        for da in (0, 1, -1):
            for db in (0, 1, -1, 2, -2):
                a, b = L[k] + da, L[k + n] + db
                if a < 3 or b > m.T - 4: continue
                e = float(np.sqrt(((x[b] - x[a])**2).mean() * 3) + wv * np.sqrt(((d[b] - d[a])**2).mean() * 3)); even = np.ptp(np.diff([a] + L[k + 1:k + n] + [b])) if n > 1 else 0
                if e + .25 * even < best[0]: best = (e + .25 * even, a, b, [a] + L[k + 1:k + n] + [b])
    return best


def walk(name, job, i, v, cycles=2, set_="a", post=True, desc="", win=None, **k):
    """loop on the spot: whole double steps, starts when the left foot comes down (as Epic's and our first clips do; the game code counts on it and on a length below 3 s); v = ground speed in cm/s"""
    m = src(set_, job, i, post); m = m if win is None else m.cut(*win); m = m.run_contacts(fast=90. if v > 700 else 150.) if v > 400 else m; y = np.degrees(np.arctan2(m.P[-1, 0, 0] - m.P[0, 0, 0], m.P[-1, 0, 1] - m.P[0, 0, 1])); m = m.turn(-y, m.P[0, 0, :2]); real = (m.P[-1, 0, 1] - m.P[0, 0, 1]) / (m.T - 1) * 30; w = k.pop("wv", 5.); e, a, b, L = cycles_of(m, cycles, real, w)
    real = (m.P[b, 0, 1] - m.P[a, 0, 1]) / (b - a) * 30; way = real * (b - a) / 30.; n = max(2, round(way / v * 30)); o = make_loop(m, a, b, real, W=k.pop("W", 14)); warp = PchipInterpolator(np.linspace(0, n, cycles + 1), np.array(L, float) - a)(np.arange(n + 1.)) if cycles > 1 else np.linspace(0, b - a, n + 1); o = o.speed(warp); o.Q[-1], o.P[-1], o.C[-1] = o.Q[0], o.P[0], o.C[0]             # left strikes evenly spaced
    tile = k.pop("tile", 1)
    if tile > 1: o = Mo(np.concatenate([o.P[:-1]] * tile + [o.P[:1]]), np.concatenate([o.Q[:-1]] * tile + [o.Q[:1]]), np.concatenate([o.C[:-1]] * tile + [o.C[:1]]), o.src); n, way, cycles = n * tile, way * tile, cycles * tile        # the same step again
    up = k.pop("up", 0); k.update(chest=upright(n + 1, up)) if up else None; vv = way / n * 30; o = o.shift(A(-o.P[:, 0, 0].mean(), 2 - o.P[:, 0, 1].mean(), 0)); c = solve(o, name, loop=True, v=vv, marks=True, desc=desc, **k); c.loop_err = e; R_ = [t for q, t in c.markers if q == "R"]; T = c.dur / cycles; r = float(np.median([(t % T) for t in R_])) if R_ else T / 2; c.markers = sorted([["L", round(j * T, 4)] for j in range(cycles)] + [["R", round(j * T + r, 4)] for j in range(cycles)], key=lambda q: q[1]); return c


def stand(name, job, i, lo, hi, set_="a", post=True, desc="", win=None, at=None, yaw=None, keep=False, wv=5., look=None, amount=1., breath=0., secs=3.6, frames=None, flip=False, nod=0., up=0., **k):
    """standing or sitting loop; at: place of the mean hips"""
    m = src(set_, job, i, post); m = m if win is None else m.cut(*win); m = m.mirror() if flip else m; e, a, b = find_loop(m, lo, hi, wv=wv); o = make_loop(m, a, b, W=min(20, (b - a) // 3)); o = o if keep else face(o, yaw); o = o.shift(A(*at, 0)) if at is not None else o; o = o.stretch(frames + 1) if frames else o
    if look: k["headq"] = borrow_head(o, look, amount)
    if breath: k["chest"] = breathe(o, breath, secs)
    if up: f1, f2 = k.get("chest"), upright(o.T, up); k["chest"] = (lambda n: qm(f2(n), f1(n))) if f1 else f2
    if nod: k["headq"] = qm(euler(nod, 0., 0.), np.broadcast_to(k.get("headq", A(0, 0, 0, 1)), (o.T, 4)))
    c = solve(o, name, loop=True, desc=desc, **k); c.loop_err = e; return c


def borrow_head(o, look, amount=1.):
    """head movement (relative to the chest) of another sample, for poses that are too still: look = (set, job, sample, from, to)"""
    m = src(*look[:3], look[5] if len(look) > 5 else True).cut(look[3], look[4]); m = make_loop(m, 0, m.T - 1, W=26).stretch(o.T); D = qm(qc(m.Q[:, 3]), m.Q[:, 6]); d0 = qexp(qlog(D).mean(0)); rel = qexp(qlog(qm(D, qc(np.broadcast_to(d0, D.shape)))) * amount); return qm(qm(o.Q[:, 3], rel), qc(o.Q[:, 3]))


def breathe(o, deg=1., secs=3.6):
    """breathing for still poses: extra pitch of chest and neck"""
    n = max(1, round(o.T / 30 / secs)); w = 2 * np.pi * n * np.arange(o.T) / (o.T - 1); b = np.sin(w) + .25 * np.sin(2 * w - .6); k = dict(spine_03=-.4, spine_04=-.8, spine_05=-1., neck_01=-.6, neck_02=-.35, head=0.); return lambda name: qm(qm(o.Q[:, 3], euler(deg * k[name] * b, 0 * b, 0 * b)), qc(o.Q[:, 3]))


def beat(m, lo=10., hi=24.):
    """tempo of a dance from the ups and downs of hips and head: (strength 0..1, frames per beat, frame of the first beat = hips low)"""
    z = m.P[:, 0, 2] + .5 * m.P[:, 6, 2]; z = z - gaussian_filter1d(z, 12); t = np.arange(m.T); z = z / (z.std() + 1e-9); best = (0, 15., 0.)
    for p in np.arange(lo, hi, .1): c = (z * np.exp(-2j * np.pi * t / p)).mean() * np.sqrt(2); best = max(best, (abs(c), p, (np.angle(-c) / (-2 * np.pi) * p) % p))
    return best


def dance(name, job, i, win, beats=(8, 12, 16), set_="a", post=True, desc="", per=15, **k):
    """dance loop with a beat (hips low) every half second from the first frame"""
    m = src(set_, job, i, post).cut(*win); q, p, t0 = beat(m); x, d, _ = feat(m); best = (1e9,)
    for n in beats:
        L = n * p
        for j in range(int((m.T - L - 4) / p) + 1):
            for s_ in np.arange(-2, 3):
                a = int(round(t0 + j * p + s_)); b = int(round(a + L))
                for b_ in (b - 1, b, b + 1):
                    if a < 1 or b_ > m.T - 2: continue
                    e = float(np.sqrt(((x[b_] - x[a])**2).mean() * 3) + 4 * np.sqrt(((d[b_] - d[a])**2).mean() * 3)) + .5 * abs(s_) - .15 * n; best = min(best, (e, a, b_, n))
    e, a, b, n = best; o = make_loop(m, a, b, W=min(20, (b - a) // 4)); o = face(o).stretch(n * per + 1); c = solve(o, name, loop=True, desc=desc, **k); c.loop_err = e; c.tempo = (round(float(q), 2), round(float(p), 1), n, a, b); return c


def upright(T, deg):
    """takes a stoop out of the spine: turns chest, neck and head back by deg"""
    k = dict(spine_03=.35, spine_04=.75, spine_05=1., neck_01=1., neck_02=1., head=1.); return lambda name: np.broadcast_to(euler(-deg * k[name], 0., 0.), (T, 4))


def once(name, job, i, a, b, set_="a", post=True, desc="", frames=None, yaw=None, aim=None, move=False, flip=False, **k):
    """one-shot. aim: "l" or "r" = the place where this hand is farthest from the hips is straight ahead (punches start from a stance that is turned sideways); move: the way of the hips becomes root motion"""
    m = src(set_, job, i, post); m = m.mirror() if flip else m; b = m.T - 1 if b is None else b; m = m.cut(a, b + 1); m = m if frames is None else m.stretch(frames + 1); y = float(m.heading()[:3].mean()) if yaw is None else yaw
    if aim: d = m.P[:, SX[SIDE[aim] + "Hand"], :2] - m.P[:, 0, :2]; f = int(np.linalg.norm(d, axis=1).argmax()); y = float(np.degrees(np.arctan2(d[f, 0], d[f, 1]))); k["notes"] = dict(strike=f)
    n = k.pop("notes", {}); o = m.turn(-y, m.P[0, 0, :2]).shift(A(0, 2, 0)); root = None
    if move: h = gaussian_filter1d(o.P[:, 0, :2], 4, axis=0, mode="nearest"); h = h - h[0]; root = np.concatenate([h, np.zeros((o.T, 2))], 1)
    c = solve(o, name, desc=desc, root=root, root_motion=move, **k); c.info = dict(n, travel=round(float(o.P[-1, 0, 1] - o.P[0, 0, 1]), 1)); return c


def old(name): return read(OUT + f"clips/A_{name}.anim.gz")


def fitted(name, set_, job, i, off, hold=(), shift=(0, 0), frames=None, desc=None, back=None, soft=1.1, **k):
    """a motion generated around key poses of the first clip: same length, same root path, same curves; hold: [(side, from, to, blend)] = times in which the hand stays where the first clip had it"""
    h, P0, Q0 = old(name); L = len(P0); g0, q0 = fk(P0, Q0); m = src(set_, job, i, False).shift(A(*shift, 0)); m = m.cut(off, off + L) if frames is None else m.cut(*frames).stretch(L); m = m.smooth(soft) if soft else m; t = np.arange(L) / 30.
    def fix(s, W_, HQ, el, I):
        for s1, a, b, r in hold:
            if s1 == s: w = sstep((t - a + r) / r) * (1 - sstep((t - b) / r)); W_ = W_ + (g0[:, HA[s]] - W_) * w[:, None]; HQ = slerp(HQ, q0[:, HA[s]], w)
        return W_, HQ, el
    q = Q0[:, 0]; yaw = -np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); root = np.concatenate([P0[:, 0], yaw[:, None]], 1); k.setdefault("wristmax", 96.); c = solve(m, name, dz=1.5, root=root, root_motion=h["root_motion"], handfix=fix, desc=desc or h["desc"], **k); c.start = h["start"]; c.curves = h["curves"]; c.src = m.src; c.old = (g0, q0)
    if back is not None:                                                 # weight per frame of the first clip's pose (e.g. to end exactly in Sit_Drive)
        w = back(t); c.Q[:, 1:] = slerp(c.Q[:, 1:], Q0[:, 1:], np.repeat(w[:, None], NB - 1, 1)); c.P[:, 1:] += (P0[:, 1:] - c.P[:, 1:]) * w[:, None, None]
    return c


from clips2 import *                                                       # the list of clips

if __name__ == "__main__":
    import time; import compare as cmp_
    n = sys.argv[1:]; n = list(B) if n == ["all"] else n; os.makedirs(RAW + "rep", exist_ok=True)
    for x in n:
        t = time.time(); c = B[x](); r = report(c); save(c); r["loop_err"] = round(getattr(c, "loop_err", 0), 2); r["speed"] = c.speed; r["tempo"] = getattr(c, "tempo", None); r["info"] = getattr(c, "info", None); r["frames"] = c.N - 1; r["src"] = c.src; json.dump(r, open(f"{RAW}rep/{x}.json", "w")); print(x, {k: v for k, v in r.items() if k not in ("src",)}, f"{time.time() - t:.1f} s", flush=True); o = re.sub(r"_(0[2-9]|1\d)$", "", x); cmp_.compare(o if o in cmp_.REG else x, x)
