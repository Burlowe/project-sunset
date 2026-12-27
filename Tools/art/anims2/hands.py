"""Hand goals for solve(handfix=...): put the hands of a generated motion on things (stick, phone, camera, hips, wall) without losing its movement."""
from retarget import *


def sm(x, loop, r): return gsm(x, r, loop)
def palm(s, pos, f, p): g = SG[s]; q = handq(np.broadcast_to(np.asarray(f, float), pos.shape), np.broadcast_to(np.asarray(p, float), pos.shape), g); return pos - norm(np.asarray(f, float)) * 8.2 - qv(q, np.broadcast_to(A(0, -g * 2.2, 0), pos.shape)), q
def palmof(s, w, q): g = SG[s]; return w + qv(q, np.broadcast_to(A(g * 8.2, -g * 2.2, 0), w.shape))
def axes(s, q): g = SG[s]; o = q.shape[:-1] + (3,); return qv(q, np.broadcast_to(A(g, 0, 0), o)), qv(q, np.broadcast_to(A(0, -g, 0), o))
def thumb(s, q): f, p = axes(s, q); return (1. if s == "l" else -1.) * np.cross(p, f) * -1.                                # along a stick held in the fist, towards the thumb


def arc(a, b):
    """shortest rotation from direction a to b"""
    a, b = norm(a), norm(b); w = 1 + (a * b).sum(-1, keepdims=True); return qn(np.concatenate([np.cross(a, b), np.maximum(w, 1e-6)], -1))


def in_space(I, sp):
    """origin and rotation of the chest (c), head (h) or pelvis (p) space of rig.W"""
    gp, gq = I["gp"], I["gq"]; N = len(gp)
    if sp == "c": return gp[:, SP[4]] + qv(I["Rc"], np.broadcast_to(CHEST0 - GREFP[SP[4]], (N, 3))), I["Rc"]
    if sp == "h": return gp[:, NK[2]], qm(gq[:, NK[2]], qc(GREFQ[NK[2]]))
    if sp == "p": return gp[:, 1], qm(gq[:, 1], qc(GREFQ[1]))
    return np.zeros((N, 3)), np.broadcast_to(A(0, 0, 0, 1), (N, 4))


def goal(keys):
    """keys: {side: dict(w=weight or array, pos, f, p, el, s=space, move=share of the generated movement that stays)}"""
    def fix(s, W_, HQ, el, I):
        k = keys.get(s)
        if k is None: return None
        N = len(W_); loop = I["c"].loop; o, q = in_space(I, k.get("s", "c")); pos = np.broadcast_to(np.asarray(k["pos"], float), (N, 3)); t = o + qv(q, pos); f, p = qv(q, np.broadcast_to(A(*k["f"]), (N, 3))), qv(q, np.broadcast_to(A(*k["p"]), (N, 3))); w0, hq = palm(s, t, f, p); mv = k.get("move", 0.)
        if mv: loc = qv(qc(q), W_ - o); w0 = w0 + qv(q, loc - loc.mean(0)) * mv
        w = np.broadcast_to(np.asarray(k.get("w", 1.), float), (N,)); e = el
        if k.get("el") is not None: qe = in_space(I, k.get("es", k.get("s", "c")))[1]; e2 = qv(qe, np.broadcast_to(A(*k["el"]), (N, 3))); e = norm(el) * (1 - w)[:, None] + norm(e2) * w[:, None]
        return W_ + (w0 - W_) * w[:, None], slerp(HQ, hq, w * k.get("rot", 1.)), e
    return fix


def stick(top, gap, r=2., keep=None, stickdir=None, off=(0, 0, 0)):
    """handboth: two hands on one stick. top: side of the upper hand; gap: cm between the palms; stickdir: None = line between the generated hands, or f(I, low palm, upper palm) -> directions (from the lower to the upper hand). keep: hand whose place stays."""
    low = "r" if top == "l" else "l"
    def both(Wd, Hd, Ed, I):
        loop = I["c"].loop; a, b = sm(palmof(low, Wd[low], Hd[low]), loop, r), sm(palmof(top, Wd[top], Hd[top]), loop, r); d = norm(b - a) if stickdir is None else norm(stickdir(I, a, b)); m = (a + b) / 2 if keep is None else (a + d * gap / 2 if keep == low else b - d * gap / 2); m = m + qv(I["Rc"], np.broadcast_to(A(*off), m.shape)); P_ = {low: m - d * gap / 2, top: m + d * gap / 2}
        for s in "lr":
            t = thumb(s, Hd[s]); g = np.sign((t * d).sum(-1).mean()) or 1.; hq = qm(arc(t, d * g), Hd[s]); f, p = axes(s, hq); Wd[s], Hd[s] = palm(s, P_[s], f, p)
        I["c"].stick = (P_[low], d)
    return both


def fists(s_, w=1.): return [(0, "fist")]


def skinpts(c, step=6, sel=None):
    """[frames, points, 3] of the skin, every step-th vertex; sel(bone name) -> bool"""
    from view import body, skin
    b = body(); pick = np.arange(0, len(b["v"]), step); pick = pick[[sel is None or sel(NAMES[i]) for i in b["wi"][pick, 0]]]; SUB = dict(b, v=b["v"][pick], wi=b["wi"][pick], w=b["w"][pick]); gp, gq = fk(c.P, c.Q); return np.stack([skin(SUB, gp[f], gq[f]) for f in range(c.N)]), [NAMES[i] for i in SUB["wi"][:, 0]]


TORSO = lambda n: n.startswith(("spine", "pelvis", "clavicle"))


def eyes(I): """point between the eyes"""; o, q = in_space(I, "h"); return o + qv(q, np.broadcast_to(A(0, 11., 8.), o.shape))


def screen(side="r", w=1., up=None):
    """turns the palm (phone screen) towards the eyes; the palm centre stays. up: also turns the fingers towards this direction (weight .7)"""
    def fix(s, W_, HQ, el, I):
        if s != side: return None
        c = palmof(s, W_, HQ); f, p = axes(s, HQ); q = qm(slerp(np.broadcast_to(A(0, 0, 0, 1), HQ.shape), arc(p, eyes(I) - c), np.full(len(HQ), w)), HQ)
        if up is not None: f, p = axes(s, q); u = np.broadcast_to(A(*up), f.shape); u = norm(u - (u * p).sum(-1, keepdims=True) * p); q = qm(slerp(np.broadcast_to(A(0, 0, 0, 1), HQ.shape), arc(f, u), np.full(len(HQ), .7 * w)), q)
        f, p = axes(s, q); W2, q2 = palm(s, c, f, p); return W2, q2, el
    return fix


def chain(*fixes):
    """several handfix functions one after the other"""
    def fix(s, W_, HQ, el, I):
        for g in fixes: r = g(s, W_, HQ, el, I); W_, HQ, el = r if r is not None else (W_, HQ, el)
        return W_, HQ, el
    return fix


EAR = dict(r=dict(pos=(-9.8, 5.5, .5), f=(-.08, -.5, .86), p=(.95, -.1, .1), el=(-.4, .25, -.95), s="h", es="c", move=.2))


def hold2(gap=15., low=6., dist=None):
    """handboth: a phone or camera held in front of the eyes with both hands: right palm where it was generated (or dist cm in front of the eyes), left palm beside it, both thumbs up, palms towards each other and to the face"""
    def both(Wd, Hd, Ed, I):
        loop = I["c"].loop; e = eyes(I); o, q = in_space(I, "h"); N = len(e); c = sm((palmof("r", Wd["r"], Hd["r"]) + palmof("l", Wd["l"], Hd["l"])) / 2, loop, 1.5); d = c - e; far = np.linalg.norm(d, axis=1, keepdims=True); d = norm(d); far = np.clip(far, 22, 46) if dist is None else far * 0 + dist; c = e + d * far - Zup * low; lat = norm(np.cross(d, Zup)); lat = lat * np.sign((lat * qv(q, np.broadcast_to(A(1, 0, 0), (N, 3)))).sum(-1, keepdims=True)); up = np.cross(lat, d); up = up * np.sign(up[:, 2:3])
        for s in "lr": g = SG[s]; f = norm(up * .72 + d * .5 - lat * g * .45); p = norm(-lat * g * .85 - d * .5); Wd[s], Hd[s] = palm(s, c + lat * g * gap / 2, f, p); Ed[s] = lat * g * .55 - Zup * .85 - d * .1
    return both


def together(gap=7., r=2.):
    """handboth: wrists bound together (gap in cm), at the middle of the generated wrists"""
    def both(Wd, Hd, Ed, I):
        loop = I["c"].loop; m = sm((Wd["l"] + Wd["r"]) / 2, loop, r); d = norm(sm(Wd["l"] - Wd["r"], loop, r)); Wd["l"], Wd["r"] = m + d * gap / 2, m - d * gap / 2
    return both


def scroll(c):
    """post: thumb of the right hand scrolls on the phone from time to time"""
    w = np.maximum(0, np.sin(2 * np.pi * c.t / c.dur * round(c.dur / .8))) * (np.sin(2 * np.pi * c.t / c.dur * 2) > -.3); Zz = np.broadcast_to(A(0, 0, 1), (c.N, 3)); c.Q[:, IX["thumb_02_r"]] = qm(c.Q[:, IX["thumb_02_r"]], qaa(Zz, -20 * w)); c.Q[:, IX["thumb_01_r"]] = qm(c.Q[:, IX["thumb_01_r"]], qaa(Zz, -9 * w))


def broom(tilt=.46, gap=46., rest=68., r=2.5):
    """handboth: broom with the left hand on top; the brush (rest cm below the right palm) stays on the ground"""
    def both(Wd, Hd, Ed, I):
        loop = I["c"].loop; a, b = sm(palmof("r", Wd["r"], Hd["r"]), loop, r), sm(palmof("l", Wd["l"], Hd["l"]), loop, r); h = (b - a) * A(1, 1, 0); h = norm(sm(h, loop, 5) + A(.5, -4, 0)); d = norm(h * tilt + Zup * .89); low = a * A(1, 1, 0) + Zup * (2.5 + rest * d[:, 2:3]); P_ = {"r": low, "l": low + d * gap}
        for s in "lr":
            t = thumb(s, Hd[s]); g = np.sign((t * d).sum(-1).mean()) or 1.; hq = qm(arc(t, d * g), Hd[s]); f, p = axes(s, hq); Wd[s], Hd[s] = palm(s, P_[s], f, p)
        I["c"].stick = (low - d * rest, P_["l"] + d * 14)
    return both
