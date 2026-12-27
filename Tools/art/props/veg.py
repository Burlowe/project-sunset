"""Vegetation of Santa Vela, grown by code. All leaves are real geometry (folded strips cut to the outline of the leaf), textured from the leaf_* atlases, opaque: no cut-out alpha, so Nanite draws them cheaply.
Vertex colour: R wind weight (0 root .. 1 tips), G phase per frond or branch, B ambient occlusion. Run through heavy.py, see pkit.py."""
import os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkit import *
from scipy_free import KD

rad = np.radians; norm = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True)); Z = np.array([0., 0, 1]); lerp = lambda a, b, t: a + (b - a) * t
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
seed = lambda s: np.random.default_rng(zlib.crc32(s.encode()))
GA = 137.508


# ------------------------------------------------------------------ builders
def strips(k, P, D, N, L, W, mat, u0, u1, prof, grav=0.0, fold=.25, mid=True, R0=0.0, R1=1.0, G=0.0, B0=1.0, B1=1.0, curl=0.0, twist=0.0, vr=(0., 1.), bent=None, bf=.5, gp=1.3):
    """n leaves at once: P root, D direction, N upper side, L length, W greatest width. prof: rows (s along 0..1, width 0..1; 0 = pointed). grav: how much it bends down, curl: towards N (+) or away (-)."""
    n = len(P); J = len(prof); A = lambda x: np.broadcast_to(np.asarray(x, float), (n,)).copy(); L, W, G, R0, R1, B0, B1, grav, curl, twist, u0, u1 = (A(x) for x in (L, W, G, R0, R1, B0, B1, grav, curl, twist, u0, u1)); D = norm(np.asarray(D, float)); N = np.asarray(N, float); N = norm(N - (N * D).sum(1, keepdims=True) * D)
    f = lambda s: norm(D - Z * (grav * s**gp)[:, None] + N * (curl * s)[:, None]); pos = np.asarray(P, float).copy(); V, U, NN, R, B, F, prev, cnt, last = [], [], [], [], [], [], None, 0, 0.
    for j, (s, w) in enumerate(prof):
        for q in range(2):
            if s > last: ds = (s - last) / 2; pos = pos + f(last + ds * (q + .5)) * (L * ds)[:, None]
        last = s; d = f(s); sd = norm(np.cross(d, N)); up = np.cross(sd, d); a = (twist * s)[:, None]; sd, up = sd * np.cos(a) + up * np.sin(a), up * np.cos(a) - sd * np.sin(a); hw = (W * w / 2)[:, None]; v = np.full(n, vr[0] + (vr[1] - vr[0]) * s); r = R0 + (R1 - R0) * s; b = B0 + (B1 - B0) * s; uc = (u0 + u1) / 2
        rows = [(0, uc)] if w == 0 else ([(-1, u0), (0, uc), (1, u1)] if mid else [(-1, u0), (1, u1)]); cur = []
        for side, u in rows:
            V.append(pos - sd * hw * side + up * hw * fold * abs(side)); U.append(np.stack([u, v], 1)); m = up + sd * fold * side; m = norm(m); m = m if bent is None else norm(m * (1 - bf) + bent * bf); NN.append(m); R.append(r); B.append(b); cur.append(cnt); cnt += 1
        if prev:
            a_, b_ = prev, cur
            if len(a_) == 1: F += [(a_[0], b_[i + 1], b_[i]) for i in range(len(b_) - 1)]
            elif len(b_) == 1: F += [(a_[i], a_[i + 1], b_[0]) for i in range(len(a_) - 1)]
            else: F += [t for i in range(len(a_) - 1) for t in ((a_[i], a_[i + 1], b_[i + 1]), (a_[i], b_[i + 1], b_[i]))]
        prev = cur
    F = np.array(F); F = (F[None] * n + np.arange(n)[:, None, None]).reshape(-1, 3); k.mesh(np.concatenate(V), F, mat, np.concatenate(U), np.concatenate(NN), np.concatenate(R), np.tile(G, cnt), np.concatenate(B))


def frames(P):
    T = norm(np.gradient(P, axis=0)); a = np.array([1., 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 1., 0]); X = [norm(a - a.dot(T[0]) * T[0])]
    for t in T[1:]: x = X[-1] - X[-1].dot(t) * t; X.append(norm(x))
    X = np.array(X); return T, X, np.cross(T, X)


def tube(k, P, r, mat, seg=8, u=1, v=None, R=0.0, G=0.0, B=1.0, u0=0.0, cap=False, squash=1.0):
    """r: number, (m,) or (m, seg + 1). u: repeats around, v: (m,) texture coordinate along the path."""
    P = np.asarray(P, float); m = len(P); T, X, Y = frames(P); a = np.linspace(0, 2 * np.pi, seg + 1); r = np.asarray(r, float); r = np.broadcast_to(r if r.ndim == 2 else (np.broadcast_to(r, (m,))[:, None]), (m, seg + 1)); V = P[:, None] + X[:, None] * (np.cos(a) * r)[..., None] + Y[:, None] * (np.sin(a) * r * squash)[..., None]
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) if v is None else np.asarray(v, float); UV = np.stack([np.broadcast_to(u0 + a / (2 * np.pi) * u, (m, seg + 1)), np.broadcast_to(v[:, None], (m, seg + 1))], -1).reshape(-1, 2); i = np.arange(m - 1)[:, None] * (seg + 1) + np.arange(seg)[None]; i = i.ravel(); F = np.stack([i, i + 1, i + seg + 2, i + seg + 1], 1)
    dV = V[:, :, :]; du = np.roll(dV[:, :-1], -1, 1) - np.roll(dV[:, :-1], 1, 1); dv = np.gradient(dV, axis=0)[:, :-1] if m > 1 else 0; N = norm(np.cross(du, dv)); N = np.concatenate([N, N[:, :1]], 1).reshape(-1, 3); E = lambda x: np.repeat(np.broadcast_to(np.asarray(x, float), (m,)), seg + 1)
    k.mesh(V.reshape(-1, 3), F, mat, UV, N, E(R), G, E(B))
    if cap: c = len(V) - 1; k.mesh(np.concatenate([V[-1], [P[-1]]]), [(j, j + 1, seg + 1) for j in range(seg)], mat, np.concatenate([UV[-seg - 1:], [[u0 + u / 2, v[-1] + .02]]]), None, E(R)[-1], G, E(B)[-1])


def ball(k, C, r, mat, uv=(0, 0, 1, 1), seg=10, rings=7, R=0.0, G=0.0, B=1.0, axis=None):
    """Ellipsoids: C (n, 3), r (3,) or (n, 3)."""
    C = np.atleast_2d(np.asarray(C, float)); n = len(C); r = np.broadcast_to(np.asarray(r, float), (n, 3)); th = np.linspace(0, np.pi, rings + 1); ph = np.linspace(0, 2 * np.pi, seg + 1); S = np.stack([np.outer(np.sin(th), np.cos(ph)), np.outer(np.sin(th), np.sin(ph)), np.outer(-np.cos(th), np.ones_like(ph))], -1).reshape(-1, 3); U = np.stack([np.tile(uv[0] + (uv[2] - uv[0]) * ph / (2 * np.pi), rings + 1), np.repeat(uv[1] + (uv[3] - uv[1]) * th / np.pi, seg + 1)], 1)
    i = (np.arange(rings)[:, None] * (seg + 1) + np.arange(seg)).ravel(); F = np.stack([i, i + 1, i + seg + 2, i + seg + 1], 1); m = len(S); A = lambda x: np.repeat(np.broadcast_to(np.asarray(x, float), (n,)), m)
    k.mesh((C[:, None] + S[None] * r[:, None]).reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * m).reshape(-1, 4), mat, np.tile(U, (n, 1)), (S[None] / r[:, None]).reshape(-1, 3), A(R), A(G), A(B))


LEAFLET = [(0, .35), (.12, .85), (.38, 1), (.70, .72), (1, 0)]
def pc(c): c = np.asarray(c, float); return c / 16 + .003, (c + 1) / 16 - .003                         # column of the palm or blade atlas
def bc(col, row): col, row = np.asarray(col, float), np.asarray(row, float); return col / 4 + .004, (col + 1) / 4 - .004, (row / 4 + .004, (row + 1) / 4 - .004)


def frond(k, g, base, az, el, L, bend, n=80, leaf=(.85, .045), pet=.16, vee=(28, 6), drop=.6, G=None, plum=0.0, age=0.0, dry=False, r0=.08, rach=.032, lat=0.0, roll=0.0, gap=.03, cols=None, prof=LEAFLET, ang=(76, 60, 46, 30, 12), ao=(.45, 1.0), bp=1.3, tip=1.0):
    """A feather frond: a curved stalk with leaflets on both sides. el: start angle above the horizon, bend: how far it turns down until the tip."""
    M = 26; t = np.linspace(0, 1, M); e = rad(el - bend * t**bp); a = rad(az + lat * t**1.5); T = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1); S = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); U = np.cross(T, S); q = rad(roll * t)[:, None]; S, U = S * np.cos(q) + U * np.sin(q), U * np.cos(q) - S * np.sin(q)
    P = np.asarray(base, float) + np.concatenate([np.zeros((1, 3)), np.cumsum((T[1:] + T[:-1]) / 2 * (L / (M - 1)), 0)]); G = g.random() if G is None else G; rw = lambda x: r0 + (.82 - r0) * x**1.5; aw = lambda x: lerp(ao[0], ao[1], sm(0, .45, x))
    w = rach * (.12 + .88 * (1 - t)**.8) * (1 + 1.5 * np.exp(-(t / .035)**2)); c = 15 if dry else (14 if age > .8 else (13 if g.random() < .5 else 12)); u0, u1 = pc(c); th = np.array([0, 55, 125, 180, 235, 305, 360.]); X = np.cos(rad(th)); Y = np.where(np.sin(rad(th)) > 0, np.sin(rad(th)) * .35, np.sin(rad(th)) * .85); X[-1], Y[-1] = X[0], Y[0]
    V = P[:, None] + S[:, None] * (X * w[:, None])[..., None] - 0 + U[:, None] * (Y * w[:, None] * (1 - .55 * np.exp(-(t / .04)**2))[:, None])[..., None]; m = len(th); i = (np.arange(M - 1)[:, None] * m + np.arange(m - 1)).ravel(); NN = norm(S[:, None] * X[None, :, None] + U[:, None] * Y[None, :, None] * 1.2)
    k.mesh(V.reshape(-1, 3), np.stack([i, i + m, i + m + 1, i + 1], 1)[:, ::-1], "Foliage_Palm", np.stack([np.tile(lerp(u0, u1, np.linspace(0, 1, m)), M), np.repeat(t * .96 + .02, m)], 1), NN.reshape(-1, 3), np.repeat(rw(t), m), G, np.repeat(aw(t), m))
    tl = np.repeat(np.linspace(pet, .992, n), 2) + g.normal(size=2 * n) * .25 * (1 - pet) / n; sd = np.tile([1., -1], n); keep = g.random(2 * n) > gap; tl, sd = np.clip(tl[keep], 0, 1), sd[keep]; q = (tl - pet) / (1 - pet); n2 = len(tl); I = lambda A: np.stack([np.interp(tl, t, A[:, c]) for c in range(3)], 1); p, T_, S_, U_ = I(P), norm(I(T)), norm(I(S)), norm(I(U))
    l = leaf[0] * np.interp(q, [0, .12, .35, .6, .8, .93, 1], [.45, .8, 1, .94, .74, .52, .36]) * g.uniform(.9, 1.08, n2); an = rad(np.interp(q, [0, .3, .6, .85, 1], ang) + g.normal(size=n2) * (9 if dry else 4)); ve = rad(lerp(*vee, q) + plum * g.choice([-1.1, -.2, 1.0], n2) + g.normal(size=n2) * (14 if dry else 4)); sd = sd[:, None]
    D = np.cos(an)[:, None] * T_ + np.sin(an)[:, None] * (np.cos(ve)[:, None] * sd * S_ + np.sin(ve)[:, None] * U_); wd = leaf[1] * np.interp(q, [0, .15, .6, 1], [.65, 1, .95, .5]) * g.uniform(.88, 1.1, n2) * (.7 if dry else 1)
    if dry: col = g.choice([10, 11], n2)
    else: base_c = g.choice(8, 2) if cols is None else g.choice(cols, 2); col = np.where(g.random(n2) < .7, base_c[0], base_c[1]); col = np.where(g.random(n2) < .012 + .25 * max(0, age - .75) * 4 * (.3 + q), g.choice([8, 9], n2), col)
    u0, u1 = pc(col); rr = rw(tl); aa = aw(tl); strips(k, p + sd * S_ * (np.interp(tl, t, w) * .7)[:, None], D, U_ + sd * S_ * .15, l, wd, "Foliage_Palm", u0, u1, prof, grav=drop * (l / leaf[0]) * g.uniform(.7, 1.35, n2), fold=.30, R0=rr, R1=np.minimum(1, rr + .22 * tip), G=G + g.normal(size=n2) * .015, B0=aa * .72, B1=aa, twist=g.normal(size=n2) * (.8 if dry else .22)); return P


def roots(k, g, r, mat, n=90, l=.05, w=.0085, col=None):
    """Mat of short roots that runs down into the soil where a palm stands."""
    for i in range(n): a = i * GA + g.normal() * 9; o = np.array([np.cos(rad(a)), np.sin(rad(a)), 0]); s = np.array([-o[1], o[0], 0]) * g.normal() * .02; h = g.uniform(.03, .20) * g.uniform(.4, 1); q = l * g.uniform(.3, 1.2); tube(k, [o * r * .90 + Z * h, o * (r * 1.0 + .012) + Z * h * .82 + s * .3, o * (r * 1.04 + q * .5) + Z * h * .38 + s, o * (r * 1.06 + q) - Z * .03 + s * 1.5], np.array([.7, 1.05, 1.0, .85]) * w * g.uniform(.6, 1.35), mat, 5, u=.12, u0=g.random(), v=np.array([0, .05, .1, .15]) + g.random(), B=np.array([.8, .75, .65, .5]))


def trunk_path(H, lean, curve, g, m, az=0.0, wob=.02):
    """Leaning trunk that turns up: lean = degrees from upright at the ground, curve = how much of it is gone at the top."""
    t = np.linspace(0, 1, m); a = rad(lean * (1 - curve * t**.8)); d = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); P = np.concatenate([np.zeros((1, 3)), np.cumsum((d[1:] + d[:-1]) / 2 / (m - 1), 0)]); P *= H / P[-1, 2]; P[:, 1] += wob * H * np.sin(t * 5 + g.uniform(0, 6)) * t * (1 - t); c, s = np.cos(rad(az)), np.sin(rad(az)); return np.stack([P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]], 1)


def noise1(g, n, k_): x = np.linspace(0, k_, n); y = g.normal(size=k_ + 2); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return y[i] * (1 - f) + y[i + 1] * f


# ------------------------------------------------------------------ palms
def royal(k, H, L, n, r=.24, seg=26):
    g = seed(k.id); hs = 1.15 + L * .22; ht = H; m = int(ht / .115); P = trunk_path(ht, 1.2, 1, g, m, wob=.002); z = P[:, 2] / ht; prof = r * (np.interp(z, [0, .02, .06, .14, .45, .62, .9, 1], [1.62, 1.38, 1.18, 1.03, 1.10, 1.08, .86, .80])); a = np.linspace(0, 2 * np.pi, seg + 1); ring = np.where(np.arange(m) % 6 == 0, .010, 0) * sm(.02, .1, z)
    lump = 1 + .05 * np.exp(-(z / .015)**2)[:, None] * np.cos(a * 7 + 1)[None] + .012 * np.cos(a * 2 + z[:, None] * 9); tube(k, P, (prof * (1 - ring))[:, None] * lump, "Bark_Royal", seg, u=max(1, round(2 * np.pi * r)), v=P[:, 2] / 1.5, R=.07 * z**2, B=.62 + .38 * sm(0, .05, z)); top = P[-1]; roots(k, g, r * 1.55, "Bark_Royal")
    m = 20; t = np.linspace(0, 1, m); pr = r * np.interp(t, [0, .015, .05, .16, .4, .75, 1], [.80, .92, 1.0, 1.04, .90, .62, .42]); th = np.linspace(0, 2 * np.pi, 29); R_ = pr[:, None] * (1 + .035 * ((th[None] / (2 * np.pi) + t[:, None] * .35) % 1) * np.sin(np.minimum(1, t * 3) * np.pi / 2)[:, None]); R_[:, -1] = R_[:, 0]
    tube(k, top + np.stack([0 * t, 0 * t, t * hs], 1), R_, "Palm_Shaft", 28, u=2, v=t * .9, R=.07 + .03 * t, B=.75 + .25 * np.sin(t * np.pi)); c0 = top + Z * hs
    for i in range(n):
        ag = i / (n - 1); az = i * GA + g.normal() * 6; el = lerp(80, 2, ag**.85) + g.normal() * 4; frond(k, g, c0 + np.array([np.cos(rad(az)), np.sin(rad(az)), 0]) * r * .30 + Z * (.10 - ag * .42), az, el, L * lerp(.80, 1, min(1, ag * 3)) * g.uniform(.94, 1.05), lerp(48, 72, ag) + g.normal() * 7, n=int(27 * L), leaf=(.24 * L, .046), pet=.13, vee=(26, 10), plum=24, drop=lerp(.45, .85, ag), age=ag * .85, lat=g.normal() * 14, roll=g.normal() * 22, r0=.10, rach=.040)
    frond(k, g, c0 + Z * .1, 40, 88, L * .62, 6, n=40, leaf=(.34, .03), pet=.3, vee=(75, 80), ang=(16, 12, 10, 8, 6), drop=.05, r0=.1, rach=.030, cols=[2, 5])                      # the spear of the next leaf
    for j in range(2):                                                                                                                                                                 # flower stalks below the crown shaft
        az = g.uniform(0, 360)
        for q in range(16): b = az + g.normal() * 28; e = g.uniform(-20, 40); u0, u1 = pc(14); d = np.array([[np.cos(rad(b)) * np.cos(rad(e)), np.sin(rad(b)) * np.cos(rad(e)), np.sin(rad(e))]]); strips(k, (top + Z * .03 + d * r * .55), d, np.array([[0, 0, 1.]]), g.uniform(.5, .85), .022, "Foliage_Palm", u0, u1, [(0, 1), (.3, 1), (.6, .8), (.85, .5), (1, 0)], grav=1.6, R0=.1, R1=.45, G=az / 360, B0=.6)


prop("palm_royal_l", "hull", "royal palm, tall (avenues, hotels)", n=60)(lambda k: royal(k, 11.5, 4.1, 18, .27))
prop("palm_royal_m", "hull", "royal palm, medium (medians, promenade)", n=70)(lambda k: royal(k, 8.0, 3.8, 16, .25))
prop("palm_royal_s", "hull", "royal palm, young (gardens, plazas)", n=40)(lambda k: royal(k, 4.2, 3.1, 14, .20))


def coco(k, H, lean, curve, L=4.3, n=24, r=.145, dead=2, nuts=11):
    g = seed(k.id); sp = 1.5 / 14; rings = int(H * 1.03 / sp); fr = np.array([0, .07, .30, .97]); dd = np.array([-.2, 1, .45, -.1]) * .0075; s = ((np.arange(rings)[:, None] + fr).ravel()) * sp; C = trunk_path(H, lean, curve, g, 200); cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); s = s[s < cs[-1]]; P = np.stack([np.interp(s, cs, C[:, c]) for c in range(3)], 1); z = s / cs[-1]; seg = 20; a = np.linspace(0, 2 * np.pi, seg + 1)
    jit = np.repeat(g.uniform(.5, 1.5, rings), 4)[:len(s)]; ph = np.repeat(g.uniform(0, 6.3, rings), 4)[:len(s)]; rr = r * (np.interp(z, [0, .012, .04, .09, .2, .6, 1], [2.05, 1.85, 1.5, 1.2, 1.06, .98, .86]) + .03 * noise1(g, len(s), 9)) + np.tile(dd, rings)[:len(s)] * jit; ro = rr[:, None] * (1 + .022 * np.cos(a[None] * 2 + ph[:, None] * .15) + (.05 * np.cos(a * 5 + 2) + .04 * np.cos(a * 9))[None] * np.exp(-(z / .02)**2)[:, None]); ro[:, -1] = ro[:, 0]
    roots(k, g, r * 1.92, "Bark_Coco", 110, .06); tube(k, P, ro, "Bark_Coco", seg, u=1, v=s / 1.5, R=.10 * z**2, B=.6 + .4 * sm(0, .05, z)); top = C[-1]; tl = norm(C[-1] - C[-8]); t = np.linspace(0, 1, 9); tube(k, top - tl * .25 + tl * (t * .95)[:, None], r * np.interp(t, [0, .2, .45, .8, 1], [.95, 1.35, 1.45, .8, .3]), "Palm_Fibre", 14, u=2, v=t * .8, R=.1, B=.45)
    for i in range(n + dead):
        d = i >= n; ag = min(1, i / (n - 1)); az = i * GA + g.normal() * 9; out = np.array([np.cos(rad(az)), np.sin(rad(az)), 0]); el = lerp(84, -24, ag**.88) + g.normal() * 5; ln = L * lerp(.72, 1, min(1, ag * 3.5)) * g.uniform(.92, 1.06)
        if d: frond(k, g, top + out * .16 - Z * .1, az, -58 + g.normal() * 6, ln * .8, 26, n=44, leaf=(.6, .04), pet=.3, vee=(-20, -30), drop=2.4, dry=True, gap=.28, r0=.12, rach=.030, ang=(50, 40, 34, 24, 12)); continue
        frond(k, g, top + out * (.10 + .05 * ag) + tl * (.42 - .50 * ag), az, el, ln, lerp(30, 66, ag) + g.normal() * 8, n=int(22 * L), leaf=(.235 * L, .050), pet=.20, vee=(lerp(34, 6, ag), lerp(14, -10, ag)), drop=lerp(.35, 1.75, ag), age=ag, lat=g.normal() * 16, roll=g.normal() * 28, r0=.12, rach=.036, gap=.03 + .05 * ag)
    c = [top + np.array([np.cos(q) * w, np.sin(q) * w, h]) for q, w, h in ((g.uniform(0, 6.3), g.uniform(.24, .36), g.uniform(-.42, -.02)) for _ in range(nuts))]
    for p in c: b = pc(g.choice([12, 14, 13, 14])); r_ = g.uniform(.095, .118); ball(k, p, (r_, r_, r_ * 1.22), "Foliage_Palm", (b[0], .30, b[1], .85), 12, 8, .12, .3, .8); tube(k, [top + (p - top) * .2 + Z * .18, top + (p - top) * .7 + Z * .24, p + Z * r_ * 1.1], [.014, .012, .012], "Foliage_Palm", 5, u=.05, u0=pc(13)[0], v=np.array([.3, .5, .7]), R=.12, B=.6)
    for q in range(3):
        az = g.uniform(0, 360); b = az + g.normal(size=22) * 16; e = g.uniform(5, 50, 22); D = np.stack([np.cos(rad(b)) * np.cos(rad(e)), np.sin(rad(b)) * np.cos(rad(e)), np.sin(rad(e))], 1); u0, u1 = pc(14 if q else 15); strips(k, np.repeat([top + Z * .12], 22, 0) + D * .1, D, np.tile(Z, (22, 1)), g.uniform(.5, .8, 22), .016, "Foliage_Palm", u0, u1, [(0, 1), (.35, 1), (.7, .8), (1, 0)], grav=1.7, mid=False, R0=.12, R1=.4, G=az / 360, B0=.6)


prop("palm_coco_a", "hull", "coconut palm, 10 m, gentle lean (promenade, beach edge)", n=70)(lambda k: coco(k, 9.6, 13, .85))
prop("palm_coco_b", "hull", "coconut palm, 8 m, strong bow over the beach", n=45)(lambda k: coco(k, 7.4, 36, .95, L=4.1, n=22, dead=1))
prop("palm_coco_c", "hull", "coconut palm, 12 m, tall and nearly straight", n=45)(lambda k: coco(k, 12.0, 7, 1.3, L=4.4, n=25, r=.15, dead=3, nuts=8))


def fan(k, g, base, az, el, Lp, R_, bend=30, dry=False, age=0.0, nseg=38, droop=.7, r0=.1):
    M = 10; t = np.linspace(0, 1, M); e = rad(el - bend * t**1.4); T = np.stack([np.cos(e) * np.cos(rad(az)), np.cos(e) * np.sin(rad(az)), np.sin(e)], 1); P = np.asarray(base) + np.concatenate([np.zeros((1, 3)), np.cumsum((T[1:] + T[:-1]) / 2 * (Lp / (M - 1)), 0)]); G = g.random(); u0, u1 = pc(15 if dry else 12)
    tube(k, P, .017 * (1 + 1.6 * np.exp(-(t / .08)**2)) * (1 - .35 * t), "Foliage_Palm", 6, u=1 / 16 - .006, u0=u0, v=t * .9 + .05, R=r0 + .4 * t, G=G, B=.45 + .45 * t, squash=.6)
    a = lerp(-150, 150, (np.arange(nseg) + .5) / nseg) + g.normal(size=nseg) * .8; T1 = T[-1]; S = np.array([-np.sin(rad(az)), np.cos(rad(az)), 0]); U = np.cross(T1, S); roll = rad(g.normal() * 14); S, U = S * np.cos(roll) + U * np.sin(roll), U * np.cos(roll) - S * np.sin(roll); an = rad(a)[:, None]; cup = lerp(.40, .10, np.cos(an) * .5 + .5); D = np.cos(an) * T1 + np.sin(an) * S + U * cup; l = R_ * lerp(.72, 1, np.cos(an[:, 0] * .5)**.8) * g.uniform(.93, 1.05, nseg); ws = 2 * np.sin(rad(300 / nseg) / 2) * .5 * R_ * 1.12
    ctr = np.repeat(P[-1:], nseg, 0) + (np.cos(an) - .2) * T1 * .10 * R_; col = g.choice([10, 11], nseg) if dry else np.where(g.random(nseg) < .06 + age * .15, 8, g.choice(g.choice(8, 2), nseg)); u0, u1 = pc(col)
    strips(k, ctr, D, np.repeat(U[None], nseg, 0) + g.normal(size=(nseg, 3)) * .05, l, ws, "Foliage_Palm", u0, u1, [(0, .10), (.5, 1), (.66, .74), (.82, .42), (1, 0)], grav=droop * g.uniform(.6, 1.3, nseg) * (1.8 if dry else 1), fold=.55, R0=r0 + .4, R1=1, G=G + g.normal(size=nseg) * .02, B0=.62, B1=1, gp=2.6)


def sabal(k, H, n=30, r=.17, R_=1.0, boots=70, skirt=6):
    g = seed(k.id); m = int(H / .09); P = trunk_path(H, 3, 1, g, m, wob=.006); z = P[:, 2] / H; a = np.linspace(0, 2 * np.pi, 19); ro = r * (np.interp(z, [0, .03, .1, 1], [1.45, 1.2, 1.02, 1.0])[:, None] * (1 + .03 * np.cos(a * 3 + z[:, None] * 11)) + .018 * g.normal(size=(m, 1))); tube(k, P, ro, "Bark_Tree", 18, u=1, v=P[:, 2] / 1.5, R=.06 * z**2, B=.6 + .4 * sm(0, .06, z)); top = P[-1]; roots(k, g, r * 1.38, "Bark_Tree")
    for i in range(boots):                                                                                                                                                     # split old leaf bases, criss-cross
        q = i / boots; az = i * GA; zb = H * lerp(.52 if H > 4 else .35, .985, q); p = np.array([np.interp(zb, P[:, 2], P[:, 0]), np.interp(zb, P[:, 2], P[:, 1]), zb]); o = np.array([np.cos(rad(az)), np.sin(rad(az)), 0]); s = np.array([-o[1], o[0], 0]); t = np.linspace(0, 1, 5); l = g.uniform(.20, .30) * (1 - .35 * (1 - q) * (g.random() < .4)); C = p + o * (r * .92 + .085 * t**1.6)[:, None] + Z * (t * l)[:, None]
        for sd in (-1, 1): tube(k, C + s * (sd * (.012 + .030 * t))[:, None], np.interp(t, [0, .7, 1], [.040, .030, .022]), "Palm_Fibre", 6, u=.25, u0=g.random(), v=t * .25 + g.random(), R=.05, B=np.interp(t, [0, 1], [.35, .95]), squash=.55, cap=True)
    for i in range(n + skirt):
        d = i >= n; ag = min(1, i / (n - 1)); az = i * GA + g.normal() * 8; o = np.array([np.cos(rad(az)), np.sin(rad(az)), 0])
        if d: fan(k, g, top + o * r * .8 - Z * .15, az, -52 + g.normal() * 8, .75, R_ * .8, 24, True, droop=.9)
        else: fan(k, g, top + o * r * .55 + Z * (.25 - .35 * ag), az, lerp(84, -22, ag**.9) + g.normal() * 5, g.uniform(1.0, 1.3) * R_ * (1 if H > 4 else .85), R_ * g.uniform(.85, 1.02) * lerp(.7, 1, min(1, ag * 4)), lerp(14, 34, ag), age=ag, droop=lerp(.35, 1.0, ag))


prop("palm_fan_l", "hull", "cabbage fan palm, 7 m, old leaf bases on the trunk", n=45)(lambda k: sabal(k, 6.4, 32))
prop("palm_fan_s", "hull", "cabbage fan palm, young, 3.5 m", n=40)(lambda k: sabal(k, 2.2, 24, .18, .95, 40, 3))


def areca(k, stems, hmax, L, n):
    g = seed(k.id)
    for s in range(stems):
        q = s / max(1, stems - 1); az = s * GA; rd = .10 + .30 * np.sqrt(q) * (hmax / 2.4)**.3; o = np.array([np.cos(rad(az)), np.sin(rad(az)), 0]); h = hmax * lerp(1, .35, q) * g.uniform(.9, 1.08); m = int(h / .035); t = np.linspace(0, 1, m); P = o * (rd + .16 * h * t**1.5)[:, None] * 1.0 + Z * (h * t)[:, None]; rr = .024 * (1 + .12 * (np.arange(m) % 4 == 0)) * np.interp(t, [0, .06, .8, 1], [1.5, 1.05, 1, .85]); u0, u1 = pc(14 if g.random() < .5 else 12); G = g.random()
        tube(k, P, rr, "Foliage_Palm", 9, u=u1 - u0, u0=u0, v=(t * 6) % 1 * .0 + .1 + .8 * t, R=.35 * t**1.5, G=G, B=.4 + .6 * sm(0, .35, t)); c = P[-1]; d = norm(P[-1] - P[-4]); t = np.linspace(0, 1, 7); tube(k, c + d * (t * .42)[:, None], np.interp(t, [0, .1, .5, 1], [.024, .034, .028, .012]), "Palm_Shaft", 9, u=.3, v=.5 + t * .3, R=.35, G=G)
        for i in range(n): ag = i / (n - 1); a = i * GA + s * 50 + g.normal() * 10; frond(k, g, c + d * (.40 - .22 * ag), a, lerp(82, 22, ag) + g.normal() * 6, L * g.uniform(.85, 1.08) * lerp(.8, 1, min(1, ag * 3)), lerp(45, 85, ag) + g.normal() * 9, n=int(24 * L), leaf=(.27 * L + .05, .030), pet=.2, vee=(38, 16), drop=lerp(.25, .6, ag), age=ag * .9 if g.random() < .5 else 0, lat=g.normal() * 14, roll=g.normal() * 20, r0=.35, rach=.013, cols=[2, 5, 7, 0], ao=(.6, 1))


prop("palm_cluster", "hull", "clump of areca palms, 3.4 m", n=90)(lambda k: areca(k, 9, 2.1, 1.75, 7))
prop("palm_cluster_s", "none", "low clump of young areca palms for beds and planters, 1.8 m", n=120)(lambda k: areca(k, 6, .75, 1.15, 6))


# ------------------------------------------------------------------ trees and bushes
def grow(att, nodes, parent, step, infl, kill, iters=260, bias=(0, 0, 0), g=None):
    """Space colonisation: branches grow towards the free points in the crown."""
    X = [np.asarray(p, float) for p in nodes]; par = list(parent); att = np.asarray(att)
    for _ in range(iters):
        if not len(att): break
        A = np.array(X); d, j = KD(A).query(att); ok = d < infl
        if not ok.any(): infl *= 1.4; continue
        S = np.zeros_like(A); np.add.at(S, j[ok], norm(att[ok] - A[j[ok]])); act = np.unique(j[ok]); nd = norm(S[act] + np.asarray(bias) + (g.normal(size=(len(act), 3)) * .25 if g is not None else 0)); new = A[act] + nd * step; dn, _ = KD(A).query(new); good = dn > step * .5
        if not good.any(): att = att[~ok] if ok.sum() < len(att) else att[:0]; continue
        for p, a in zip(new[good], act[good]): X.append(p); par.append(int(a))
        d2, _ = KD(new[good]).query(att); att = att[d2 > kill]
    return np.array(X), np.array(par)


def skeleton(k, X, par, mat, g, tip=.007, e=2.35, rmin=.010, smooth=2, fixed=0, umax=1.0, rscale=1.0, R=lambda z, r: 0, cr=None, base_flare=None, lump=None):
    """Thickness from the number of twigs above (pipe model), then one tube per branch. Returns node radii."""
    n = len(X); ch = [[] for _ in range(n)]; [ch[p].append(i) for i, p in enumerate(par) if p >= 0]
    for _ in range(smooth):
        Y = X.copy()
        for i in range(fixed, n):
            if par[i] >= 0 and ch[i]: Y[i] = .5 * X[i] + .25 * X[par[i]] + .25 * X[ch[i]].mean(0)
        X = Y
    r = np.zeros(n)
    for i in range(n - 1, -1, -1): r[i] = (sum(r[c]**e for c in ch[i]))**(1 / e) if ch[i] else tip
    r = r * rscale; r = np.maximum(r, tip); heads = [i for i in range(n) if par[i] < 0]
    while heads:
        i = heads.pop(); path = [i] if par[i] < 0 else [par[i], i]
        while ch[path[-1]]: c = sorted(ch[path[-1]], key=lambda q: -r[q]); heads += c[1:]; path.append(c[0])
        rr = r[path].copy()
        if par[i] >= 0: rr[0] = rr[1] * 1.12
        kq = [j for j in range(len(path)) if rr[j] > rmin or j < 2]; path = [path[j] for j in kq]; rr = rr[kq]
        if len(path) < 2 or rr.max() < rmin: continue
        P = X[path]; seg = int(np.clip(6 + rr[0] * 60, 5, 20)); u = max(.25, round(2 * np.pi * rr[0] * 2) / 2); A = np.broadcast_to(rr[:, None], (len(rr), seg + 1)).copy()
        if lump and par[path[0]] < 0: seg = 40; A = lump(P, rr, np.linspace(0, 2 * np.pi, seg + 1))
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); tube(k, P, A, mat, seg, u=u if u >= 1 else 1, v=L / 1.5, R=R(P, rr), G=(path[-1] * .618) % 1, B=1.0 if cr is None else cr(P))
    return X, r


def crown_pts(g, n, c, rad3, zmin, inner=.35, bumps=9, amp=.16):
    """Free points in a lumpy ellipsoid."""
    Q = norm(g.normal(size=(bumps, 3))); D = norm(g.normal(size=(n * 3, 3))); b = np.max(D @ Q.T, 1); lim = 1 + amp * (sm(.55, .95, b) * 2 - 1); rho = (g.uniform(inner**3, 1, n * 3))**(1 / 3) * lim; P = np.asarray(c) + D * rho[:, None] * np.asarray(rad3); P = P[P[:, 2] > zmin][:n]; return P


def cloud(k, g, X, r, sel, per, L, W, cells, c, rad3, prof, clump=0, mat="Foliage_Broad", mid=False, spread=.16, droop=.35, bf=.55, R=(.45, 1.0), up=.5, curl=-.25, jit=.8, fold=.12, ao=(.28, 1.0), aor=(.45, .98), Rz=None):
    """Leaves around the twig ends. cells: list of (column, row, share) in the 4 x 4 atlas."""
    I = np.nonzero(sel)[0]; I = I[(g.random(len(I)) < 1 - clump) | (r[I] <= r.min() * 1.02)]; I = np.repeat(I, per); n = len(I); P = X[I] + g.normal(size=(n, 3)) * spread; q = (P - np.asarray(c)) / np.asarray(rad3); rho = np.linalg.norm(q, axis=1); out = norm(q / np.asarray(rad3)); D = norm(out * .7 + g.normal(size=(n, 3)) * jit - Z * droop); N = norm(out * .8 + Z * up + g.normal(size=(n, 3)) * .45); N = np.where(((N * out).sum(1) < 0)[:, None], -N, N)
    cl = np.array([x[:2] for x in cells]); pr = np.array([x[2] for x in cells], float); s = g.choice(len(cl), n, p=pr / pr.sum()); b = lerp(ao[0], ao[1], sm(aor[0], aor[1], rho)) * lerp(.72, 1, sm(-.6, .4, q[:, 2])); G = (I * .618) % 1
    for i in range(len(cl)):
        m = s == i
        if m.any(): u0, u1, vr = bc(*cl[i]); f = lambda x: x if np.ndim(x) == 0 else x[m]; strips(k, P[m], D[m], N[m], L * g.uniform(.75, 1.18, m.sum()), W * g.uniform(.82, 1.12, m.sum()), mat, u0, u1, prof, fold=fold, mid=mid, R0=R[0], R1=R[1], G=G[m], B0=b[m] * .85, B1=b[m], vr=vr, bent=norm(out[m] + Z * .25), bf=bf, curl=curl * g.uniform(.3, 1.6, m.sum()), twist=g.normal(size=m.sum()) * .3)
    return P, out, b


HEX = [(0, 0), (.30, .92), (.66, .80), (1, 0)]; LEAF = [(0, .12), (.16, .72), (.42, 1), (.72, .66), (1, 0)]; OVAL = [(0, .30), (.18, .80), (.45, 1), (.78, .78), (1, .22)]


def ficus(k, R_=4.7, H=8.8, att=5200, per=22, leaves=(.158, .084), rt=.46, pillars=34, clear=2.75, kill=.40):
    g = seed(k.id); zc = H * .62; rad3 = (R_, R_, H * .39); c = np.array([0, 0, zc]); A = crown_pts(g, att, c, rad3, clear, .30, 11, .17); st = [(0, 0, z) for z in (-.12, .04, .16, .34, .62, 1.0, 1.4, 1.8)]; par = [-1] + list(range(7)); f = R_ / 4.7
    for q in range(6):                                                                                                                     # leaders that lean out of the trunk
        a = q * 60 + g.normal() * 12; b = len(st); l = g.uniform(.9, 1.7) * f; tw = g.normal() * 25
        for j in range(1, 8): t = j / 7; aa = rad(a + tw * t); st.append((np.cos(aa) * l * t**.8, np.sin(aa) * l * t**.8, 1.7 + (clear - 1.0) * t)); par.append(7 if j == 1 else b + j - 2)
    X, par = grow(A, st, par, .24, 2.4, kill, g=g); fix = len(st); sc = [1.0]

    def lump(P, rr, a): z = P[:, 2][:, None]; f_ = np.exp(-(z + .12) / .36); w = .10 * np.cos(a * 5 + .8 + z * .5) + .07 * np.cos(a * 8 + 2 - z * .9) + .045 * np.cos(a * 13 + z * 2); return rt * np.interp(z, [0, 1.2, 2.4, 4], [1, .92, .8, .5]) * (1 + .85 * f_ + w * (.8 + 1.6 * f_)) * np.minimum(1, rr[:, None] / rr[0] * 1.6)
    X, r = skeleton(k, X, par, "Bark_Ficus", g, tip=.0075, fixed=fix, rmin=.0115, rscale=1.25, R=lambda P, rr: np.clip((P[:, 2] - 2) / 7, 0, 1)**1.5 * np.clip(.25 / (rr * 20 + .25), 0, 1) * .8, cr=lambda P: .55 + .45 * sm(0, 1.2, P[:, 2]) * (1 - .5 * sm(3, 5.5, P[:, 2])), lump=lump)
    for q in range(pillars):                                                                                                               # air roots: most run down the trunk and merge with it, some stand free, some hang
        kind = 0 if q < pillars * .62 else (1 if q < pillars * .76 else 2); a = q * rad(GA) + g.normal() * .2; m = 16; t = np.linspace(0, 1, m); w1, w2 = noise1(g, m, 5), noise1(g, m, 5)
        if kind == 0: z = lerp(-.05, g.uniform(1.6, 2.6), t); d = rt * np.interp(z, [-.05, .25, .8, 1.6, 2.6], [1.80, 1.36, 1.05, .95, .98]) + .01; rr = g.uniform(.014, .045) * np.interp(t, [0, .08, .3, 1], [1.7, 1.15, 1, .7]); aa = a + w1 * .16; amp = 0
        elif kind == 1: z = lerp(-.05, clear + .5, t); d = rt * g.uniform(1.9, 3.0) + w1 * .05 - .15 * t; rr = g.uniform(.022, .05) * np.interp(t, [0, .05, .15, .9, 1], [1.9, 1.25, 1, 1, 1.4]); aa = a + w2 * .06
        else: z = lerp(g.uniform(1.7, 2.4), clear + .6, t); d = g.uniform(.8, 2.6) * f + w1 * .06 * (1 - t); rr = .0055 * np.interp(t, [0, 1], [.7, 1.3]); aa = a + w2 * .05 * (1 - t)
        tube(k, np.stack([np.cos(aa) * d, np.sin(aa) * d, z], 1), rr, "Bark_Ficus", 7 if kind < 2 else 4, u=1, v=z / 1.5, R=0 if kind < 2 else .35 * (1 - t), G=a, B=np.interp(z, [0, .4], [.55, .85]))
    cloud(k, g, X, r, (r < .0165) & (np.arange(len(X)) > fix), per, *leaves, [(0, 0, 4), (1, 0, 4), (2, 0, 2.5), (3, 0, 1.6), (2, 2, 1)], c, rad3, HEX, clump=.42, spread=.13, ao=(.30, 1))


prop("tree_ficus", "hull", "banyan fig street tree, 9 m, air roots", n=70)(lambda k: ficus(k))
prop("tree_ficus_s", "hull", "fig tree, clipped, 6 m (streets, squares)", n=80)(lambda k: ficus(k, 2.7, 5.8, 2600, 26, (.130, .070), .19, 14, 2.3, .33))


def flowers(k, g, P, N, r, cells, npet=5, cup=25, W=.95, prof=((0, .22), (.35, .75), (.72, 1), (1, .45)), R=.8, stamen=None, curl=-.7, B=1.0, mat="Foliage_Petal", mid=True, layers=1):
    """Flowers with single petals: P (n, 3), N where they look, r radius."""
    n = len(P); N = norm(np.asarray(N, float)); A = norm(np.cross(N, g.normal(size=(n, 3)))); C = np.cross(N, A); r = np.broadcast_to(r, (n,)); cell = g.integers(0, len(cells), n); a0 = g.uniform(0, 6.3, n); G = g.random(n); B = np.broadcast_to(B, (n,))
    for i, (cx, cy) in enumerate(cells):
        m = np.nonzero(cell == i)[0]
        if not len(m): continue
        for ly in range(layers):
            q = np.repeat(m, npet); a = a0[q] + np.tile(np.arange(npet) + ly * .5, len(m)) * 2 * np.pi / npet; rd = A[q] * np.cos(a)[:, None] + C[q] * np.sin(a)[:, None]; cu = rad(cup + 22 * ly + g.normal(size=len(q)) * 6)[:, None]; u0, u1, vr = bc(cx, cy); strips(k, P[q] + rd * (r[q] * .04)[:, None], rd * np.cos(cu) + N[q] * np.sin(cu), N[q] - rd * .1, r[q] * g.uniform(.9, 1.06, len(q)), r[q] * W * (2 * np.pi / npet) / 1.15 * g.uniform(.9, 1.08, len(q)), mat, u0, u1, list(prof), fold=.12, mid=mid, R0=R, R1=min(1, R + .1), G=G[q], B0=B[q] * .85, B1=B[q], vr=vr, curl=curl)
    if stamen: q = np.arange(n); u0, u1, vr = bc(*stamen[:2]); strips(k, P, N + g.normal(size=(n, 3)) * .15, A, r * stamen[2], r * .10, mat, u0, u1, [(0, .5), (.6, .8), (.9, 1.2), (1, .3)], fold=0, R0=R, R1=1, G=G, vr=vr); strips(k, P, N, C, r * stamen[2], r * .10, mat, u0, u1, [(0, .5), (.6, .8), (.9, 1.2), (1, .3)], fold=0, R0=R, R1=1, G=G, vr=vr)


def poinciana(k):
    g = seed(k.id); R_ = 5.1; c = np.array([0, 0, 3.3]); rad3 = (R_, R_, 3.35); A = crown_pts(g, 4600, c, rad3, 3.6, .55, 11, .15); A = A[A[:, 2] > 3.5 + .12 * np.hypot(A[:, 0], A[:, 1])]; st = [(.10 * np.sin(z * 1.6), .08 * z, z) for z in (-.12, .04, .16, .34, .66, 1.1, 1.55)]; par = [-1] + list(range(6)); b0 = np.array(st[-1])
    for q in range(5):                                                                                                                     # crooked leaders that fork twice
        a = q * 72 + g.normal() * 16; l = g.uniform(1.2, 1.7); b = len(st); w = noise1(g, 9, 3) * .10; o = np.array([np.cos(rad(a)), np.sin(rad(a)), 0]); s_ = np.array([-o[1], o[0], 0])
        for j in range(1, 9): t = j / 8; st.append(b0 + o * l * t**.85 + s_ * w[j] * (1 + t) + Z * (1.75 * t**1.15 + w[j - 1] * .5)); par.append(6 if j == 1 else b + j - 2)
        e = len(st) - 3; st_e = np.array(st[e])
        for j in range(1, 6): t = j / 5; st.append(st_e + o * 1.0 * t + s_ * (.7 * t) * (1 if q % 2 else -1) + Z * .45 * t); par.append(e if j == 1 else len(st) - 2)
    X, par = grow(A, st, par, .25, 2.6, .42, g=g, bias=(0, 0, -.1)); fix = len(st); lum = lambda P, rr, a: rr[:, None] / rr[0] * .27 * (1 + 1.0 * np.exp(-(P[:, 2] + .12)[:, None] / .20) + .05 * np.cos(a * 5 + .5) + np.exp(-(P[:, 2] + .12)[:, None] / .3) * (.26 * np.cos(a * 5 + .5) + .12 * np.cos(a * 8 + 2))); X, r = skeleton(k, X, par, "Bark_Ficus", g, tip=.0075, fixed=0, rmin=.0115, rscale=1.15, R=lambda P, rr: np.clip((P[:, 2] - 2) / 5, 0, 1)**1.5 * np.clip(.25 / (rr * 20 + .25), 0, 1) * .8, cr=lambda P: .6 + .4 * sm(0, 1, P[:, 2]), lump=lum)
    sel = np.nonzero((r < .0135) & (np.arange(len(X)) > fix))[0]; I = np.repeat(sel, 2); n = len(I); P = X[I] + g.normal(size=(n, 3)) * .12; q = (P - c) / rad3; out = norm(q / rad3); h = norm(np.cross(np.tile(Z, (n, 1)), g.normal(size=(n, 3)))); D = norm(h * .9 + out * .55 + Z * .10); L = g.uniform(.40, .62, n); rho = np.linalg.norm(q, axis=1); b = lerp(.36, 1, sm(.62, .98, rho)); G = (I * .618) % 1; N = norm(out * .5 + Z); N = norm(N - (N * D).sum(1, keepdims=True) * D); S = np.cross(D, N); u0, u1, vr = bc(1, 3)
    np_ = 7; t = np.tile((np.arange(np_) + 1.0) / (np_ + .4), n); q = np.repeat(np.arange(n), np_); dr = norm(D[q] - Z * (.55 * t**1.3)[:, None]); base = P[q] + dr * (L[q] * t)[:, None]                                            # fern-like double feathered leaves: pairs of narrow strips
    for s in (1, -1): strips(k, base, dr * .45 + s * S[q] - Z * .14, N[q], L[q] * .38 * np.sin(np.pi * (.18 + .74 * t)), .052, "Foliage_Broad", u0, u1, [(0, .7), (1, .75)], fold=0, mid=False, grav=.2, R0=.55 + .25 * t, R1=.7 + .3 * t, G=G[q], B0=b[q] * .85, B1=b[q], vr=vr, bent=norm(out[q] + Z * .4), bf=.5)
    rh = np.linalg.norm((X[sel] - c) / rad3, axis=1); top = sel[(rh > .80) & (X[sel, 2] > 4.1)]; I = g.choice(top, int(len(top) * .80), replace=False); Q = np.repeat(I, 13); n = len(Q); o = norm((X[Q] - c) / np.square(rad3)); P = X[Q] + o * .17 + g.normal(size=(n, 3)) * np.array([.14, .14, .07]); flowers(k, g, P, o + Z * .5 + g.normal(size=(n, 3)) * .5, g.uniform(.050, .068, n), [(3, 0), (0, 1), (3, 0)], 5, 18, W=.72, prof=((0, .15), (.6, 1), (1, .55)), mid=False, R=.75, B=g.uniform(.8, 1, n))


prop("tree_poinciana", "hull", "flame tree (poinciana) in bloom, 6.5 m, wide umbrella crown", n=45)(poinciana)


def dome(g, n, R_, H, z0=.15, inner=.3): c = H * .42; A = crown_pts(g, n, (0, 0, c), (R_, R_, H - c), z0, inner, 8, .16); return A
def multi(k, g, A, stems, spread, mat, step=.13, infl=1.2, kill=.22, tip=.0045, rmin=.006, h0=.22):
    st, par = [], []
    for q in range(stems):
        a = q * GA + g.normal() * 12; b = len(st); o = np.array([np.cos(rad(a)), np.sin(rad(a)), 0]) * spread * g.uniform(.3, 1)
        for j in range(4): st.append(o * (.5 + .5 * j / 3 + .1) + Z * (h0 * j / 3 - .02)); par.append(-1 if j == 0 else b + j - 1)
    X, par = grow(A, st, par, step, infl, kill, g=g); zt = X[:, 2].max(); return skeleton(k, X, par, mat, g, tip=tip, rmin=rmin, fixed=len(st), R=lambda P, rr: .5 * np.clip(P[:, 2] / zt, 0, 1)**1.5, cr=lambda P: .45 + .4 * np.clip(P[:, 2] / zt, 0, 1)) + (len(st),)


def seagrape(k):
    g = seed(k.id); A = dome(g, 1000, 1.75, 2.25); X, r, f = multi(k, g, A, 8, .5, "Bark_Tree", .16, 1.4, .27, tip=.006); s = (r < .0105) & (np.arange(len(X)) > f); P, o, b = cloud(k, g, X, r, s, 4, .185, .205, [(0, 1, 5), (1, 1, 5), (2, 1, .7), (3, 1, .35)], (0, 0, .95), (1.75, 1.75, 1.35), OVAL, mid=True, spread=.10, droop=.05, up=.9, fold=.16, curl=-.3, jit=.55, bf=.35, aor=(.4, 1.0), R=(.3, .75))
    pts = P[g.choice(len(P), 14, replace=False)]; pts = pts[pts[:, 2] > .6]
    for p in pts: m = 22; t = np.linspace(0, 1, m); q = p + np.stack([g.normal(size=m) * .022, g.normal(size=m) * .022, -.24 * t], 1); u0, u1, vr = bc(2, 3); ball(k, q, .0105, "Foliage_Petal", (u0, vr[0], u1, vr[1]), 6, 4, .6, g.random(), .9)


prop("bush_seagrape", "hull", "sea grape, 2.3 m high, 3.5 m wide (dunes, beach edge)", n=110)(seagrape)


def hibiscus(k):
    g = seed(k.id); rd = (.85, .85, .90); A = dome(g, 1100, .85, 1.45, .10); X, r, f = multi(k, g, A, 9, .22, "Bark_Tree", .085, .9, .13, tip=.0035, rmin=.0045); s = (r < .0075) & (np.arange(len(X)) > f); P, o, b = cloud(k, g, X, r, s, 4, .100, .072, [(0, 2, 5), (1, 2, 5), (3, 0, .6)], (0, 0, .6), rd, LEAF, mid=True, spread=.055, droop=.2, up=.7, R=(.3, .8), curl=-.4)
    I = np.nonzero((b > .86) & (P[:, 2] > .4))[0]; I = g.choice(I, 30, replace=False); flowers(k, g, P[I] + o[I] * .07, o[I] + Z * .15 + g.normal(size=(30, 3)) * .25, g.uniform(.062, .075, 30), [(1, 1), (1, 1), (1, 1), (2, 1)], 5, 22, stamen=(3, 1, .95), curl=-.9)


prop("bush_hibiscus", "none", "hibiscus bush in bloom, 1.5 m", n=160)(hibiscus)


def bougainvillea(k):
    g = seed(k.id); rd = np.array([1.25, 1.25, 1.12]); cb = np.array([0, 0, .78]); A = dome(g, 2300, 1.25, 1.85); X, r, f = multi(k, g, A, 7, .25, "Bark_Tree", .10, 1.1, .145, tip=.004, rmin=.0055); s = (r < .0085) & (np.arange(len(X)) > f); P, o, b = cloud(k, g, X, r, s, 4, .068, .046, [(2, 2, 5), (1, 2, 3)], cb, rd, HEX, spread=.08, droop=.1, R=(.35, .85))
    for q in range(16): a = g.uniform(0, 360); p = np.array([np.cos(rad(a)), np.sin(rad(a)), 0]) * .5 + Z * g.uniform(1.1, 1.6); t = np.linspace(0, 1, 9); C = p + np.stack([np.cos(rad(a)) * t, np.sin(rad(a)) * t, .75 * t - 1.05 * t**2], 1) * g.uniform(.8, 1.15); tube(k, C, .006 * (1.1 - t * .7), "Bark_Tree", 5, u=1, R=.4 + .6 * t, G=q / 16, B=.8); X = np.concatenate([X, C[3:]]); s = np.concatenate([s, np.ones(6, bool)])                                  # long arching canes
    I = np.nonzero(s)[0]; w = np.linalg.norm((X[I] - cb) / rd, axis=1); I = I[(w > .78) & (X[I, 2] > .30)]; I = I[g.random(len(I)) < .62]; Q = np.repeat(I, 14); n = len(Q); o = norm((X[Q] - cb) / np.square(rd)); flowers(k, g, X[Q] + o * .07 + g.normal(size=(n, 3)) * .042, o + g.normal(size=(n, 3)) * .8, g.uniform(.030, .040, n), [(0, 0), (1, 0), (0, 0)], 3, 42, W=.62, prof=((0, .35), (.4, 1), (1, .15)), mid=False, R=.7, curl=.2, B=g.uniform(.72, 1, n))


prop("bush_bougainvillea", "none", "bougainvillea mound, magenta, 2 m", n=90)(bougainvillea)


def vine(k, w, h, natt, per, leaf, cells, prof, mat="Foliage_Broad", flower=False, step=.09):
    g = seed(k.id); y, z = g.uniform(-w / 2, w / 2, natt * 2), g.uniform(.03, h, natt * 2); lim = h * (.62 + .36 * np.interp(y, np.linspace(-w / 2, w / 2, 7), g.random(7))); wd = 1 - np.abs(y / (w / 2)); ok = (z < lim) & (wd > .22 * g.random(len(y)) * (1 - z / h)); A = np.stack([g.uniform(.01, .03, ok.sum()), y[ok], z[ok]], 1)[:natt]; st, par = [], []
    for q in range(6):
        y0 = lerp(-w * .34, w * .34, (q + .5) / 6) + g.normal() * .05
        for j in range(3): st.append((.015, y0, .05 * j - .02)); par.append(-1 if j == 0 else len(st) - 2)
    X, par = grow(A, st, par, step, .6, step * 1.15, g=g, bias=(0, 0, .15)); X[:, 0] = np.clip(X[:, 0], .008, .05); X, r = skeleton(k, X, par, "Bark_Tree", g, tip=.0025, rmin=.0030, fixed=18, R=lambda P, rr: 0 * rr, cr=lambda P: .6)
    I = np.repeat(np.arange(18, len(X)), per); n = len(I); P = X[I] + np.stack([g.uniform(.01, .075, n), g.normal(size=n) * .055, g.normal(size=n) * .055], 1); D = norm(np.stack([g.uniform(-.05, .35, n), g.normal(size=n) * .55, -.75 + g.normal(size=n) * .35], 1)); N = norm(np.stack([np.ones(n), g.normal(size=n) * .3, .35 + g.normal(size=n) * .25], 1)); pr = np.array([c[2] for c in cells], float); s = g.choice(len(cells), n, p=pr / pr.sum()); d = sm(.01, .07, P[:, 0] - X[I, 0])
    for i, c in enumerate(cells): m = s == i; u0, u1, vr = bc(*c[:2]); strips(k, P[m], D[m], N[m], leaf[0] * g.uniform(.6, 1.2, m.sum()), leaf[1] * g.uniform(.8, 1.1, m.sum()), mat, u0, u1, prof, fold=.14, R0=.12, R1=.35, G=(I[m] * .618) % 1, B0=.45 + .4 * d[m], B1=.55 + .45 * d[m], vr=vr, curl=-.3)
    if flower: J = I[(X[I, 2] > h * .22) & (g.random(n) < .62)]; J = np.unique(J); J = J[g.random(len(J)) < .50]; J = np.repeat(J, 13); m = len(J); flowers(k, g, X[J] + np.stack([g.uniform(.05, .16, m), g.normal(size=m) * .040, g.normal(size=m) * .040], 1), np.array([1., 0, .3]) + g.normal(size=(m, 3)) * .55, g.uniform(.030, .040, m), [(0, 0), (1, 0), (0, 0)], 3, 42, W=.62, prof=((0, .35), (.4, 1), (1, .15)), mid=False, R=.25, curl=.2, B=g.uniform(.72, 1, m))


IVY = [(0, .62), (.16, 1), (.40, .56), (.58, .62), (1, 0)]
prop("ivy_patch", "none", "ivy for walls, 2.4 x 2.6 m; the wall is the plane x = 0, leaves look to +X", n=90)(lambda k: vine(k, 2.4, 2.6, 2600, 5, (.090, .090), [(3, 2, 5), (0, 3, 3), (3, 0, .3)], IVY))
prop("vine_bougainvillea", "none", "bougainvillea climbing a wall, 3 x 3.4 m; the wall is the plane x = 0", n=60)(lambda k: vine(k, 3.0, 3.4, 2600, 5, (.070, .048), [(2, 2, 5), (1, 2, 3)], [(0, 0), (.30, .92), (.66, .80), (1, 0)], flower=True, step=.10))


# ------------------------------------------------------------------ hedges
def rbox(lo, hi, r, n, open_=""):
    """Rounded box surface as patches of (V, N, UV, quads); open_: sides without a rounded end, e.g. "yY"."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); out = []
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1)):
        a, b = [i for i in range(3) if i != ax]; g1, g2 = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij"); V = np.zeros((n * n, 3)); V[:, a] = lerp(lo[a], hi[a], g1.ravel()); V[:, b] = lerp(lo[b], hi[b], g2.ravel()); V[:, ax] = hi[ax] if s > 0 else lo[ax]; il, ih = lo + r, hi - r; il[2] = lo[2]
        if "y" in open_: il[1] = lo[1]
        if "Y" in open_: ih[1] = hi[1]
        if "x" in open_: il[0] = lo[0]
        if "X" in open_: ih[0] = hi[0]
        C = np.clip(V, il, ih); d = V - C; N = norm(d); flat = np.linalg.norm(d, axis=1) < 1e-6; N[flat] = 0; N[flat, ax] = s; V = np.where(flat[:, None], V, C + N * r); i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel(); q = np.stack([i, i + n, i + n + 1, i + 1], 1); q = q if (s > 0) == (ax != 1) else q[:, ::-1]; out.append((ax, s, V, N, V[:, [a, b]], q))
    return out


def hedge(k, lo, hi, dens=1750, open_="", skip=()):
    g = seed(k.id); lo, hi = np.array(lo, float), np.array(hi, float); W = lambda p: .020 * (np.sin(p[:, 0] * 9 + 1) * np.sin(p[:, 1] * np.pi * 3) + np.sin(p[:, 2] * 8 + p[:, 1] * np.pi * 2))[:, None]
    for ax, s, V, N, UV, q in rbox(lo, hi, .10, 15, open_):
        if (ax, s) in skip: k.mesh(V - N * .03, q, "Hedge_Core", UV, N, .02, 0, .22); continue
        k.mesh(V - N * .055 + N * W(V), q, "Hedge_Core", UV, N, .05, 0, .30 + .25 * np.clip(V[:, 2] / 1.2, 0, 1))
        a, b = [i for i in range(3) if i != ax]; area = (hi[a] - lo[a]) * (hi[b] - lo[b]); n = int(area * dens); j = g.integers(0, len(q), n); u, v = g.random((2, n))[:, :, None]; Q = q[j]; P = (V[Q[:, 0]] * (1 - u) + V[Q[:, 1]] * u) * (1 - v) + (V[Q[:, 3]] * (1 - u) + V[Q[:, 2]] * u) * v; M = norm((N[Q[:, 0]] * (1 - u) + N[Q[:, 1]] * u) * (1 - v) + (N[Q[:, 3]] * (1 - u) + N[Q[:, 2]] * u) * v); dep = g.uniform(-.055, .022, n) + (g.random(n) < .02) * g.uniform(.01, .06, n); P = P + M * (dep[:, None] + W(P))
        D = norm(M * .55 + g.normal(size=(n, 3)) * .6 + Z * .45); NN = norm(M * .9 + Z * .35 + g.normal(size=(n, 3)) * .4); NN = np.where(((NN * M).sum(1) < 0)[:, None], -NN, NN); ao = lerp(.42, 1, sm(-.055, .01, dep)) * lerp(.6, 1, sm(0, .5, P[:, 2])); c = g.choice(4, n, p=[.36, .33, .17, .14]) if ax != 2 else g.choice(4, n, p=[.28, .32, .10, .30])
        for i in range(4): m = c == i; u0, u1, vr = bc(i, 0); strips(k, P[m], D[m], NN[m], g.uniform(.040, .066, m.sum()), g.uniform(.022, .032, m.sum()), "Foliage_Broad", u0, u1, HEX, mid=False, R0=.10, R1=.35, G=g.random(m.sum()), B0=ao[m] * .85, B1=ao[m], vr=vr, bent=M[m], bf=.45, curl=-.25)


prop("hedge_straight", "box", "clipped hedge, 2 m along Y, 0.8 deep, 1.2 high; both ends open so pieces join", n=260, views=None)(lambda k: hedge(k, (-.4, -1, 0), (.4, 1, 1.2), open_="yY", skip=((1, 1), (1, -1))))
prop("hedge_end", "box", "hedge end, 1 m along Y; closed end at +Y, joins at y = -0.5", n=90)(lambda k: hedge(k, (-.4, -.5, 0), (.4, .5, 1.2), open_="y", skip=((1, -1),)))
prop("hedge_corner", "box", "hedge corner 0.8 x 0.8; hedges join at its -Y side and at its -X side", n=50)(lambda k: hedge(k, (-.4, -.4, 0), (.4, .4, 1.2), open_="yx", skip=((1, -1), (0, -1))))


# ------------------------------------------------------------------ small plants
@prop("agave", "none", "blue agave with spines, 1.7 m wide", n=140)
def _(k):
    g = seed(k.id); n = 40; u0, u1, vr = bc(2, 3); m = 11; t = np.linspace(0, 1, m); ca = np.linspace(-1, 1, 7)
    for i in range(n):
        q = i / (n - 1); az = i * GA + g.normal() * 4; el = lerp(86, 17, q**.8) + g.normal() * 4; L = lerp(.42, .92, min(1, q * 2.2)) * g.uniform(.92, 1.06); W = lerp(.07, .165, min(1, q * 1.8)); e = rad(el + 16 * t**2 * (q > .2) - 10 * t * (1 - t) * 4 * .5); o = np.array([np.cos(rad(az)), np.sin(rad(az)), 0]); s = np.array([-o[1], o[0], 0]); T = np.outer(np.cos(e), o) + np.outer(np.sin(e), Z); P = o * .045 * (1 + q) + Z * (.10 - .06 * q) + np.concatenate([np.zeros((1, 3)), np.cumsum((T[1:] + T[:-1]) / 2 * L / (m - 1), 0)]); U = np.cross(T, s[None]); w = W / 2 * np.interp(t, [0, .12, .45, .8, .95, 1], [.9, .74, 1, .5, .13, .02])
        top = P[:, None] + s * (ca * w[:, None])[..., None] + U[:, None] * (((np.abs(ca)**2) * .42 - .05) * w[:, None])[..., None]; bot = P[:, None] + s * (ca * w[:, None])[..., None] + U[:, None] * (((np.abs(ca)**2) * .42 - .05 - .36 * (1 - ca**2)) * w[:, None])[..., None]; UV = np.stack([np.tile(lerp(u0, u1, ca * .5 + .5), m), np.repeat(lerp(*vr, t), 7)], 1); j = (np.arange(m - 1)[:, None] * 7 + np.arange(6)).ravel(); F = np.stack([j, j + 1, j + 8, j + 7], 1); b = np.repeat(lerp(.35, 1, sm(0, .55, t)), 7); R = np.repeat(.12 * t**2, 7); G = g.random()
        k.mesh(top.reshape(-1, 3), F[:, ::-1], "Foliage_Broad", UV, None, R, G, b); k.mesh(bot.reshape(-1, 3), F, "Foliage_Broad", UV, None, R, G, b * .8); ti = np.linspace(.12, .93, 13)
        for sd in (0, 6): B = np.stack([np.interp(ti, t, top[:, sd, c]) for c in range(3)], 1); D = np.tile(s * (1 if sd else -1), (13, 1)) + np.stack([np.interp(ti, t, T[:, c]) for c in range(3)], 1) * .5; strips(k, B, D, np.tile(U[3], (13, 1)), .012, .007, "Foliage_Broad", u1 - .004, u1 - .001, [(0, 1), (1, 0)], fold=0, mid=False, R0=0, R1=0, vr=(vr[1] - .01, vr[1]))


def tuft(k, g, n, R_, h, w, cols, lean=(4, 42), grav=1.1, c=(0, 0, 0), prof=((0, .8), (.22, 1), (.45, .92), (.72, .62), (1, 0)), Rm=1.0, mid=False, ao=.45, pw=.7):
    a = g.uniform(0, 6.3, n); q = g.random(n)**.6; rr = q * R_; le = rad(lerp(lean[0], lean[1], q**pw) + g.normal(size=n) * 6); b = a + g.normal(size=n) * .5; P = np.asarray(c) + np.stack([np.cos(a) * rr, np.sin(a) * rr, 0 * a - .01], 1); o = np.stack([np.cos(b), np.sin(b), 0 * b], 1); D = o * np.sin(le)[:, None] + Z * np.cos(le)[:, None]; u0, u1 = pc(g.choice(cols, n)); L = h * g.uniform(.6, 1.1, n); strips(k, P, D, Z * np.sin(le)[:, None] - o * np.cos(le)[:, None] + g.normal(size=(n, 3)) * .5, L, w * g.uniform(.7, 1.2, n), "Foliage_Blade", u0, u1, list(prof), grav=grav * g.uniform(.4, 1.5, n), mid=mid, fold=.25 if mid else 0, R0=0, R1=Rm * np.clip(L / h, .5, 1), G=g.random(n), B0=ao, B1=1, bent=norm(o * .5 + Z), bf=.45); return P, D, L


@prop("grass_muhly", "none", "pink muhly grass, 1.1 m, cloud of fine flowers", n=220)
def _(k):
    g = seed(k.id); tuft(k, g, 460, .16, .78, .0075, [6, 7, 9, 8], (6, 62), 1.2); n = 165; a = g.uniform(0, 6.3, n); q = g.random(n)**.6; le = rad(6 + 44 * q); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); D = o * np.sin(le)[:, None] + Z * np.cos(le)[:, None]; L = g.uniform(.75, 1.12, n); P0 = o * (q * .10)[:, None]; u0, u1, vr = bc(0, 3); G = g.random(n); strips(k, P0, D, -o, L, .0035, "Foliage_Blade", *pc(8), [(0, 1), (.5, .8), (1, .4)], grav=.35, mid=False, fold=0, R0=0, R1=.9, G=G, B0=.5)
    m = 34; Q = np.repeat(np.arange(n), m); t = np.tile(np.linspace(.52, 1.0, m), n); d = norm(D[Q] - Z * (.35 * (t * .6)**1.3)[:, None]); p = P0[Q] + d * (L[Q] * t)[:, None]; b = norm(D[Q] * .9 + g.normal(size=(len(Q), 3)) * .75); strips(k, p, b, g.normal(size=(len(Q), 3)), g.uniform(.06, .15, len(Q)) * (1.25 - t * .6), .0058, "Foliage_Petal", u0, u1, [(0, .5), (.6, 1), (1, 0)], mid=False, fold=0, R0=.6, R1=1, G=G[Q], B0=.75, B1=1, vr=vr, grav=.3, bent=norm(o[Q] * .6 + Z), bf=.7)


@prop("grass_beach", "none", "sea oats on the dune, 1.2 m", n=700)
def _(k):
    g = seed(k.id); tuft(k, g, 210, .15, .85, .0095, [10, 11, 12, 13, 14, 10, 11], (4, 48), 1.25, mid=False); n = 7; a = g.uniform(0, 6.3, n); le = rad(g.uniform(4, 18, n)); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); D = o * np.sin(le)[:, None] + Z * np.cos(le)[:, None]; L = g.uniform(.95, 1.25, n); G = g.random(n); strips(k, o * .04, D, -o, L, .006, "Foliage_Blade", *pc(14), [(0, 1), (.4, .9), (.75, .7), (1, .3)], grav=.75, gp=3, mid=True, R0=0, R1=.95, G=G, B0=.5)
    m = 30; Q = np.repeat(np.arange(n), m); t = np.tile(np.linspace(.68, 1.0, m), n); ps = []
    for i in range(n): s = np.linspace(0, 1, 41); d = norm(D[i] - Z * (.75 * s**3)[:, None]); ps.append(np.stack([np.interp(np.linspace(.68, 1, m), s, np.concatenate([[0], np.cumsum(d[:-1, c]) * L[i] / 40]) + o[i][c] * .04) for c in range(3)], 1))
    p = np.concatenate(ps); b = norm(o[Q] * .5 + g.normal(size=(len(Q), 3)) * .8 - Z * .5); u0, u1, vr = bc(1, 3); strips(k, p + b * .012, b, g.normal(size=(len(Q), 3)), g.uniform(.028, .042, len(Q)), .013, "Foliage_Petal", u0, u1, [(0, 0), (.4, 1), (1, .15)], mid=False, fold=0, R0=.85, R1=1, G=G[Q], vr=vr, grav=.4)


def lawn(k, n, R_, h, w=.0042, cols=(0, 1, 2, 3, 4, 5, 0, 1), extra=None):
    g = seed(k.id); a = g.uniform(0, 6.3, n); q = np.sqrt(g.random(n)); P = np.stack([np.cos(a) * q * R_, np.sin(a) * q * R_, np.full(n, -.008)], 1); D = norm(g.normal(size=(n, 3)) * np.array([.42, .42, 0]) + Z); c = np.where(g.random(n) < .07, 14, g.choice(cols, n)); u0, u1 = pc(c); strips(k, P, D, g.normal(size=(n, 3)), h * g.uniform(.55, 1.15, n) * (1 - .25 * q), w * g.uniform(.8, 1.25, n), "Foliage_Blade", u0, u1, [(0, .9), (.55, .8), (1, 0)], grav=.55, mid=False, fold=0, R0=0, R1=.55, G=g.random(n), B0=.50, B1=1, bent=np.tile(Z, (n, 1)), bf=.75)
    if extra: extra(g)


prop("grass_lawn_a", "none", "lawn clump 45 cm, 7 cm high, for dense scattering near the player (scale 0.8 to 1.2, random yaw)", n=30000)(lambda k: lawn(k, 460, .23, .075))
prop("grass_lawn_b", "none", "lawn clump 45 cm, longer blades, 11 cm", n=12000)(lambda k: lawn(k, 380, .22, .115, .0046))


def _clover(k):
    def f(g): n = 26; a = g.uniform(0, 6.3, n); q = np.sqrt(g.random(n)) * .2; P = np.stack([np.cos(a) * q, np.sin(a) * q, g.uniform(.02, .045, n)], 1); flowers(k, g, P, Z + g.normal(size=(n, 3)) * .25, .013, [(3, 0)], 3, 8, W=.8, mat="Foliage_Broad", R=.3, prof=((0, .25), (.7, 1), (1, .6)), mid=False); m = 7; a = g.uniform(0, 6.3, m); q = np.sqrt(g.random(m)) * .19; P = np.stack([np.cos(a) * q, np.sin(a) * q, g.uniform(.06, .085, m)], 1); flowers(k, g, P, Z + g.normal(size=(m, 3)) * .2, .011, [(0, 2)], 10, 20, W=.9, R=.4, prof=((0, .4), (.7, 1), (1, .5)), mid=False); strips(k, P * np.array([1, 1, 0]), Z * P[:, 2:] + 1e-4, np.tile([1., 0, 0], (m, 1)), P[:, 2], .002, "Foliage_Blade", *pc(1), [(0, 1), (1, 1)], mid=False, fold=0, R1=.4)
    return f


prop("grass_lawn_c", "none", "lawn clump with clover and small white flowers, 45 cm", n=5000)(lambda k: lawn(k, 380, .22, .07, extra=_clover(k)))


def bed(k, cells, npet, size, nf, cup, leaf, lcells, centre=None, H=.26, R_=.33, nl=420, W=.9, layers=1):
    g = seed(k.id); a = g.uniform(0, 6.3, nl); q = np.sqrt(g.random(nl)); top = lambda q: H * (1 - .45 * q**2); P = np.stack([np.cos(a) * q * R_, np.sin(a) * q * R_, top(q) * g.uniform(.15, .95, nl)], 1); o = norm(np.stack([np.cos(a) * q, np.sin(a) * q, 0 * a + .6], 1)); D = norm(o * .6 + g.normal(size=(nl, 3)) * .7); b = lerp(.35, 1, sm(.2, .95, P[:, 2] / top(q))); s = g.integers(0, len(lcells), nl)
    for i, c in enumerate(lcells): m = s == i; u0, u1, vr = bc(*c); strips(k, P[m], D[m], o[m] + g.normal(size=(m.sum(), 3)) * .3, leaf[0] * g.uniform(.7, 1.15, m.sum()), leaf[1], "Foliage_Broad", u0, u1, LEAF, mid=True, fold=.18, R0=.15, R1=.45, G=g.random(m.sum()), B0=b[m] * .8, B1=b[m], vr=vr, bent=o[m], bf=.4, curl=-.4)
    a = g.uniform(0, 6.3, nf); q = np.sqrt((np.arange(nf) + .5) / nf); a = np.arange(nf) * rad(GA) + g.normal(size=nf) * .2; P = np.stack([np.cos(a) * q * R_ * .97, np.sin(a) * q * R_ * .97, top(q) + g.uniform(.0, .05, nf)], 1); o = norm(np.stack([np.cos(a) * q, np.sin(a) * q, 0 * a + 1.1], 1)) + g.normal(size=(nf, 3)) * .22; flowers(k, g, P, o, size * g.uniform(.85, 1.1, nf), cells, npet, cup, W=W, R=.5, curl=-.4, prof=((0, .30), (.5, .95), (1, .35)), layers=layers); strips(k, P * np.array([.8, .8, .2]), P * np.array([.2, .2, .8]) + 1e-4, np.tile([1., 0, 0], (nf, 1)), np.linalg.norm(P * np.array([.2, .2, .8]), axis=1), .0035, "Foliage_Blade", *pc(6), [(0, 1), (1, 1)], mid=False, fold=0, R0=.1, R1=.5, B0=.4)
    if centre: u0, u1, vr = bc(*centre[:2]); ball(k, P + norm(o) * size * .10, np.array([1, 1, .6]) * size * centre[2], "Foliage_Petal", (u0, vr[0], u1, vr[1]), 8, 4, .5, 0, 1)
    st = 40; a = g.uniform(0, 6.3, st); D = np.stack([np.cos(a) * .6, np.sin(a) * .6, 0 * a + .7], 1); strips(k, np.zeros((st, 3)), D, np.tile([1., 0, 0], (st, 1)), H * .95, .004, "Foliage_Blade", *pc(9), [(0, 1), (1, .7)], mid=False, fold=0, R1=.3, B0=.35, B1=.6)


prop("flowers_yellow", "none", "beach sunflowers, bed of 70 cm", n=260)(lambda k: bed(k, [(1, 2)], 13, .034, 26, 10, (.07, .045), [(1, 2), (0, 2), (2, 2)], centre=(3, 3, .30), W=1.25))
prop("flowers_pink", "none", "periwinkle, pink and white, bed of 70 cm", n=260)(lambda k: bed(k, [(2, 2), (2, 2), (2, 2), (0, 2)], 5, .024, 46, 8, (.055, .030), [(0, 0), (1, 0), (2, 0)], H=.24, W=.98))
prop("flowers_lantana", "none", "lantana, orange and yellow flower heads, bed of 80 cm", n=200)(lambda k: _lantana(k))


def _lantana(k):
    bed(k, [(3, 2)], 4, .004, 1, 10, (.05, .034), [(1, 2), (2, 2), (0, 2)], H=.38, R_=.38, nl=620); g = seed(k.id + "f"); m = 34; q = np.sqrt((np.arange(m) + .5) / m); a = np.arange(m) * rad(GA); C = np.stack([np.cos(a) * q * .38, np.sin(a) * q * .38, .38 * (1 - .45 * q**2) + g.uniform(0, .03, m)], 1); up = norm(np.stack([np.cos(a) * q, np.sin(a) * q, 0 * a + 1], 1)); Q = np.repeat(np.arange(m), 20); d = norm(up[Q] + g.normal(size=(len(Q), 3)) * .55); flowers(k, g, C[Q] + d * .014, d, .0062, [(3, 2), (3, 1), (3, 2), (0, 1)], 4, 5, W=.95, R=.5, prof=((0, .4), (.6, 1), (1, .5)), mid=False)


if __name__ == "__main__": main()
