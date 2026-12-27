"""Miramar Grand, 26 x 22 m, 5 floors, white and sky blue: the grand old lady. A ziggurat that steps back on three sides, two stacks of rounded balconies, tall blue spandrels, a stone arcade, roof letters on a steel frame and a lit crown."""
from lib import *

W, S_, T, FL, GD = "Stucco_White", "Stucco_SkyBlue", "Trim_White", "Marble_White", "Trim_Brass"


def wave(k, x, y, z, w, h, mat, face=0):
    """Small relief of three rolling waves in a frame."""
    with k.at((x, y, z), face):
        k.box((.05, w, h), (0, 0, h / 2), mat, bevel=.012)
        for j in range(3): k.tube([(.045, -w * .42 + w * .84 * i / 12, h * (.24 + .25 * j) + h * .07 * math.sin(i * 1.05 + j)) for i in range(13)], .022, T if mat != T else S_, 5)


def build(k):
    k.swap = {"Trim_Chrome": GD, "Neon_White": "Lamp_Warm"}
    F = [.45, 5.0, 8.2, 11.4, 14.6]; X = 7.6; ops = []
    # three stepped volumes: floors 2-3 full width, floor 4 narrower, floor 5 narrower still, then the crown
    V1 = Path([(-9.6, -12.6), (X, -12.6), (X, 12.6), (-9.6, 12.6)], True); V2 = Path([(-9.6, -10.0), (X - .6, -10.0), (X - .6, 10.0), (-9.6, 10.0)], True); V3 = Path([(-8.4, -7.2), (X - 1.3, -7.2), (X - 1.3, 7.2), (-8.4, 7.2)], True)
    def windows(P, zs, x, w, side, ys, back=True):
        o = []
        for z in zs:
            for y in ys:
                for s in (-1, 1): c = P.u(x, s * y); o.append((c - .72, c + .72, z + .85, z + 2.4, win(2, 3, y=.17)))
            for s in (-1, 1):
                for i, q in enumerate(side): c = P.u(q, s * w); o.append((c - .65, c + .65, z + .85, z + 2.4, win(2, 3, ac=(i + int(z)) % 5 == 2) if i % 2 == 0 else jalousie()))
            if back: o += [(P.u(P.p[0].x, y) - .65, P.u(P.p[0].x, y) + .65, z + .95, z + 2.35, (jalousie() if i % 2 else win(2, 2, ac=(i + int(z)) % 4 == 0))) for i, y in enumerate(back)]
        return o
    fr = lambda P, x, zs: [(P.u(x, s * 4.6) - 1.45, P.u(x, s * 4.6) + 1.45, z + .04, z + 2.45, win(4, 4, y=.17, sill=0)) for z in zs for s in (-1, 1)]
    mid = lambda P, x, z0, z1: [(P.u(x, 0) - 1.15, P.u(x, 0) + 1.15, z0, z1, win(3, 9, y=.2, thin=.035))]
    wall(k, V1, 4.55, 11.25, W, windows(V1, F[1:3], X, 12.6, (4.6, 1.2, -2.2, -6.0), (7.9, 10.9), (-10.6, -6.8, -2.6, 2.6, 6.8, 10.6)) + fr(V1, X, F[1:3]) + mid(V1, X, 5.5, 10.8), .32); parapet(k, V1, 11.25, 12.05, W, T, .25, .09, .12, "Roof_Gravel", 11.27)
    wall(k, V2, 11.25, 14.45, W, windows(V2, F[3:4], X - .6, 10.0, (3.8, .6, -2.8, -6.4), (8.2,), (-8.0, -4.2, 4.2, 8.0)) + fr(V2, X - .6, F[3:4]) + mid(V2, X - .6, 11.9, 14.0), .3); parapet(k, V2, 14.45, 15.15, W, T, .25, .08, .11, "Roof_Gravel", 14.47)
    wall(k, V3, 14.45, 17.75, W, windows(V3, F[4:5], X - 1.3, 7.2, (3.0, -.4, -3.8), (), (-4.8, 0, 4.8)) + fr(V3, X - 1.3, F[4:5]) + mid(V3, X - 1.3, 15.1, 17.2), .3); parapet(k, V3, 17.75, 18.5, W, T, .25, .08, .11, "Roof_Gravel", 17.77)
    for P, z, x, hw in ((V1, 11.05, X, 12.6), (V2, 14.25, X - .6, 10.0), (V3, 17.55, X - 1.3, 7.2)): stripes(k, P, z + .05, 3, .21, .09, .055, S_, P.u(0, -hw), P.u(x, -6.2)); stripes(k, P, z + .05, 3, .21, .09, .055, S_, P.u(x, 6.2), P.u(0, hw)); [k.tube([(*p, z + 1.05 - (.1 if P is not V1 else 0)) for p in P.sub(a_, b_, -.12)], .02, "Neon_Blue" if P is not V2 else "Neon_Cyan", 6) for a_, b_ in ((P.u(-2, -hw), P.u(x, -2.7)), (P.u(x, 2.7), P.u(-2, hw)))]
    # window dress: brows, blue spandrels with wave reliefs, side brows
    for P, zs, x, hw, ys in ((V1, F[1:3], X, 12.6, (7.9, 10.9)), (V2, F[3:4], X - .6, 10.0, (8.2,)), (V3, F[4:5], X - 1.3, 7.2, ())):
        for z in zs:
            for s in (-1, 1):
                for y in ys: c = P.u(x, s * y); brow(k, P, c - .95, c + .95, z + 2.52, .5, .11, r=.2); wave(k, x + .02, s * y, z + .12, 1.44, .55, S_); [k.box((.07, .12, 2.4), (x + .02, s * y + d, z + 1.3), T, bevel=.02) for d in (-.86, .86)]
                for q in ((4.6, 1.2, -2.2, -6.0) if P is V1 else (3.8, .6, -2.8, -6.4) if P is V2 else (3.0, -.4, -3.8)): c = P.u(q, s * hw); brow(k, P, c - .8, c + .8, z + 2.48, .4, .09)
    # balconies: rounded trays with cast shell fronts, two stacks
    for z, x in ((F[1], X), (F[2], X), (F[3], X - .6), (F[4], X - 1.3)):
        for s in (-1, 1):
            c = s * 4.6; Q = rnd([(x - .1, c - 1.85), (x + 1.35, c - 1.85, 1.0), (x + 1.35, c + 1.85, 1.0), (x - .1, c + 1.85)]); slab(k, Q, z - .2, z + .02, T, .045); slab(k, rnd([(x - .1, c - 1.6), (x + 1.05, c - 1.6, .8), (x + 1.05, c + 1.6, .8), (x - .1, c + 1.6)]), z - .42, z - .18, S_, .06); E = Path(rnd([(x + .02, c - 1.78), (x + 1.28, c - 1.78, .95), (x + 1.28, c + 1.78, .95), (x + .02, c + 1.78)], False, 11)); wall(k, E, z + .02, z + .36, W, (), .09); band(k, E, z + .34, .06, .04, T, inn=.12); m = 20
            for i in range(m + 1): p = E.at(E.L * i / m, .045); k.box((.02, .02, .56), (p.x, p.y, z + .66), T, yaw=E.yaw(min(E.L - .01, E.L * i / m)))
            k.tube([(*p, z + .97) for p in E.sub(0, E.L, .045)], .03, T, 8); k.tube([(*p, z + .82) for p in E.sub(0, E.L, .045)], .011, T, 6); k.tube([(*p, z - .09) for p in E.sub(0, E.L, -.1)], .018, "Neon_Cyan", 6) if z in (F[1], F[3]) else None
            chair(k, x + .65, c - .8, z + .02, 15, T, None, "bent"); chair(k, x + .65, c + .8, z + .02, -15, T, None, "bent"); k.box((.36, .36, .4), (x + .6, c, z + .22), T, bevel=.02)
            slab(k, rnd([(x - .1, c - 1.75), (x + .9, c - 1.75, .6), (x + .9, c + 1.75, .6), (x - .1, c + 1.75)]), z + 2.58, z + 2.7, T, .03) if z != F[1] else None
    # ---- centre: a tall blue shaft with ribs that runs through all steps and ends in the crown
    for s in (-1, 1):
        k.prism(rounded_rect(5.2, X + .75, s * 2.0 - .62, s * 2.0 + .62, .12, 3, "ad"), 4.6, 18.9, S_, bevel=.04); [k.prism(rounded_rect(X, X + .98 - .07 * i, s * (1.62 + .34 * i) - .1, s * (1.62 + .34 * i) + .1, .09, 4, "ad"), 4.7, 19.4 - .5 * i, T, bevel=.03) for i in range(3)]; k.tube([(X + .8, s * 1.42, 5.2), (X + .8, s * 1.42, 18.6)], .022, "Neon_Blue", 6)
    k.prism([(5.4, -1.45), (X + .15, -1.45), (X + .15, 1.45), (5.4, 1.45)], 4.6, 5.35, S_); [k.box((X - 5.0 + d, 2.7, z1 - z0), ((X + 5.0 + d) / 2 - .0, 0, (z0 + z1) / 2), W) for z0, z1, d in ((10.85, 11.85, .1), (14.05, 15.05, .1), (17.25, 18.9, .1))]
    for z in (10.95, 14.1, 17.35): wave(k, X + .14, 0, z, 2.3, .85, S_)
    k.quad((X + .02, -1.4, 11.85), (X + .02, 1.4, 11.85), (X + .02, 1.4, 14.05), (X + .02, -1.4, 14.05), "Glass_Window"); k.quad((X + .02, -1.4, 15.05), (X + .02, 1.4, 15.05), (X + .02, 1.4, 17.25), (X + .02, -1.4, 17.25), "Glass_Window")
    for z0, z1 in ((11.85, 14.05), (15.05, 17.25)): [k.box((.08, .05, z1 - z0), (X + .05, y, (z0 + z1) / 2), T) for y in (-1.38, -.46, .46, 1.38)]; [k.box((.06, 2.76, .035), (X + .05, 0, z0 + (z1 - z0) * i / 4), T) for i in range(5)]
    for i, (w, x, h) in enumerate(((3.3, 7.4, 19.2), (2.6, 7.0, 19.9), (1.9, 6.5, 20.6))): k.prism([(x - 2 * w * .62 - 1.2, -w), (x, -w), (x, w), (x - 2 * w * .62 - 1.2, w)], 17.7 if not i else 19.1 + .7 * (i - 1), h, (W, S_, W)[i], bevel=.05, bottom=True); slab(k, [(x - 2 * w * .62 - 1.32, -w - .1), (x + .1, -w - .1), (x + .1, w + .1), (x - 2 * w * .62 - 1.32, w + .1)], h - .02, h + .1, T, .03)
    cx = 4.7; k.cyl(1.05, .25, (cx, 0, 20.7), T, 32); [k.cyl(.07, 1.3, (cx + .85 * cos(a), .85 * sin(a), 20.95), T, 10) for a in range(0, 360, 45)]; k.cyl(.55, 1.2, (cx, 0, 20.95), "Lamp_Warm", 24); k.lathe([(0, 0), (1.1, 0), (1.1, .1), (.85, .22), (.6, .5), (.25, .68), (.12, .72), (.08, 1.0), (.03, 1.9), (0, 1.95)], (cx, 0, 22.25), S_, 32); k.tube([(cx + 1.12 * cos(a), 1.12 * sin(a), 22.3) for a in range(0, 360, 12)], .02, "Neon_Blue", 6, True)
    for s in (-1, 1): flag(k, X - .9, s * 9.3, 14.9, 3.6, (T, S_), (1.3, .8), 205)
    # ---- ground floor behind a stone arcade
    G = Path([(-9.6, -12.4), (6.4, -12.4), (6.4, 12.4), (-9.6, 12.4)], True); g = G.u; ops = [(g(6.4, -1.7), g(6.4, 1.7), F[0], 3.9, door(2, T, GD, y=.2, transom=1.1, side=.6, pull=GD))]
    for s in (-1, 1):
        for y in (4.4, 7.5, 10.6): c = g(6.4, s * y); ops.append((c - 1.15, c + 1.15, F[0], 3.75, shop(2, .4, T, basemat=S_, transom=.8)))
        for i, x in enumerate((3.6, .4, -2.8)): c = g(x, s * 12.4); ops.append((c - .7, c + .7, 1.4, 3.3, win(2, 4)))
        c = g(-6.6, s * 12.4); ops.append((c - .55, c + .55, .05, 2.25, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)) if s > 0 else (c - .9, c + .9, 2.3, 3.3, grille()))
    c = g(-9.6, 8.6); ops += [(c - 1.5, c + 1.5, .05, 3.1, shutter())]; c = g(-9.6, 4.0); ops += [(c - .95, c + .95, .05, 2.25, door(2, T, "Metal_Grey", y=.08, style="service", pull=None)), (c + 2.6, c + 4.0, 1.8, 2.9, jalousie()), (c + 6.0, c + 7.4, 1.8, 2.9, jalousie()), (c + 12.2, c + 13.6, .4, 2.4, grille())]
    wall(k, G, 0, 4.65, W, ops, .3, inner=W); under(k, V1, 4.55, W); [band(k, G, 0, .6, .05, S_, a, b) for a, b in ((0, g(6.4, -12.4)), (g(6.4, 12.4), g(-5.95, 12.4)), (g(-7.25, 12.4), g(-9.6, 10.2)), (g(-9.6, 7.0), g(-9.6, 5.05)), (g(-9.6, 2.95), G.L))]; band(k, G, 4.35, .3, .08, T, 0, g(6, -12.4)); band(k, G, 4.35, .3, .08, T, g(6, 12.4), G.L)
    slab(k, [(6.2, -12.7), (10.4, -12.7), (10.4, 12.7), (6.2, 12.7)], 0, F[0], FL, .03); [slab(k, [(10.2, -2.6 - .3 * i), (10.42 + .3 * (i + 1), -2.6 - .3 * i), (10.42 + .3 * (i + 1), 2.6 + .3 * i), (10.2, 2.6 + .3 * i)], 0, F[0] - .15 - .15 * i, FL, .025) for i in range(2)]
    # arcade: square piers, three-centred arches cut from a front wall, coffered ceiling
    AR = Path([(10.35, -12.7), (10.35, 12.7)]); a = AR.u; k.quad((6.3, 12.7, 4.05), (10.2, 12.7, 4.05), (10.2, -12.7, 4.05), (6.3, -12.7, 4.05), W)
    cs = [0, 4.4, 7.5, 10.6]; hw = {0: 1.75, 4.4: 1.2, 7.5: 1.2, 10.6: 1.2}
    def archwall(path, spans, z0, z1, zs, rise, mat, t=.42):
        """Wall with flat-arched openings: spans = [(u0, u1)], springing at zs."""
        U = [0] + [v for s in spans for v in s] + [path.L]
        for i in range(0, len(U), 2):
            if U[i + 1] - U[i] > .01: bar(k, path, U[i], U[i + 1], z0, z1, 0, t, mat)
        for p, q in spans:
            n = 14; c = (p + q) / 2; h = (q - p) / 2; pts = [(c - h * math.cos(pi * i / n), zs + rise * math.sin(pi * i / n) ** .8) for i in range(n + 1)]
            for (u0, w0), (u1, w1) in zip(pts, pts[1:]):
                for y, rev in ((0, 0), (t, 1)): A, B_ = path.at(u0, y), path.at(u1, y); V = [(*A, w0), (*B_, w1), (*B_, z1), (*A, z1)]; k.add(V, [(3, 2, 1, 0) if rev else (0, 1, 2, 3)], mat)
                A, B_, C_, D = path.at(u0), path.at(u1), path.at(u1, t), path.at(u0, t); k.add([(*A, w0), (*B_, w1), (*C_, w1), (*D, w0)], [(3, 2, 1, 0)], mat, smooth=True)
            k.tube([(*path.at(u_, -.03), w_ + .1) for u_, w_ in pts], .045, S_, 6); A, B_ = path.at(c - .16, -.09), path.at(c + .16, .1); bar(k, path, c - .15, c + .15, zs + rise - .06, zs + rise + .38, -.1, .1, T)
    sp = sorted([(a(10.35, s * y) - hw[y], a(10.35, s * y) + hw[y]) for y in cs for s in ((-1, 1) if y else (1,))]); archwall(AR, sp, F[0], 4.7, 2.9, .75, W)
    for s in (-1, 1): archwall(Path([(6.6, -12.7), (10.35, -12.7)]) if s < 0 else Path([(10.35, 12.7), (6.6, 12.7)]), [(.7, 3.0)], F[0], 4.7, 2.9, .75, W)
    for i in range(len(sp) + 1):
        lo = sp[i - 1][1] if i else 0; hi = sp[i][0] if i < len(sp) else AR.L; c = (lo + hi) / 2
        if hi - lo > .2: bar(k, AR, lo - .05, hi + .05, F[0], F[0] + .45, -.06, .46, S_); bar(k, AR, lo - .05, hi + .05, 2.72, 2.84, -.05, .46, T); bar(k, AR, lo - .02, hi + .02, 2.6, 2.66, -.03, .44, T); q = AR.at(c, -.02); sconce(k, q.x, q.y, 2.05, 0, GD, s=1.0) if hi - lo < 1.3 else None
    CO = Path([(6.4, -12.85), (10.5, -12.85), (10.5, 12.85), (6.4, 12.85)]); band(k, CO, 4.62, .2, .08, T); band(k, CO, 4.8, .1, .16, T); [k.tube([(*p, 4.86) for p in CO.sub(.02, CO.L - .02, -.2)], .02, "Neon_Blue", 6)]; k.quad((6.3, -12.85, 4.9), (10.6, -12.85, 4.9), (10.6, 12.85, 4.9), (6.3, 12.85, 4.9), FL)
    for s in (-1, 1): balustrade(k, [(10.3, s * 2.9, 4.9), (10.3, s * 6.1, 4.9), (10.3, s * 9.4, 4.9), (10.3, s * 12.6, 4.9)], .9, T); balustrade(k, [(10.2, s * 12.6, 4.9), (7.8, s * 12.6, 4.9)], .9, T)
    # entrance canopy: steel and glass with the hotel name on its edge
    CP = rnd([(10.2, -2.9), (11.9, -2.9, .9), (11.9, 2.9, .9), (10.2, 2.9)]); slab(k, CP, 4.05, 4.5, S_, .04, under=T, top=T); E = Path(rnd([(10.3, -2.9), (11.9, -2.9, .9), (11.9, 2.9, .9), (10.3, 2.9)], False)); band(k, E, 4.0, .08, .04, T); band(k, E, 4.46, .08, .04, T); bulbs(k, [(*p, 4.0) for p in E.sub(.1, E.L - .1, .14)], .22, .032, "Lamp_Warm", None, (0, 0, -1)); [k.tube([(11.5, s * 2.3, 4.5), (10.4, s * 2.3, 5.9)], .025, T, 6) for s in (-1, 1)]
    letters(k, "MIRAMAR GRAND", .3, (11.94, 0, 4.13), 0, "solid", mat=T, sw=.05, depth=.03, gap=.24); k.tube([(10.6, -2.7, 4.56), (11.78, -2.7, 4.56)], .015, "Neon_Blue", 5)
    letters(k, "MIRAMAR", 1.05, (10.28, 0, 6.0), 0, "channel", "Neon_White", mat=S_, depth=.13, sw=.18, r=.026, gap=.2); k.tube([(10.24, -3.4, 5.92), (10.24, 3.4, 5.92)], .03, T, 6); [k.tube([(10.24, y, 4.9), (10.24, y, 7.0), (8.4, y, 5.0)], .02, T, 6) for y in (-3.2, -1.1, 1.1, 3.2)]
    # porch life
    n = 0
    for s in (-1, 1):
        for i, y in enumerate((4.4, 7.5, 10.6)):
            table(k, 8.2, s * y, F[0], .4, FL, GD, seed=i + 2)
            for a in (90, 270) if i != 1 else (20, 140, 260): n += 1; Q = (8.2 + .82 * cos(a), s * y + .82 * sin(a)); chair(k, *Q, F[0], a + 180, GD, S_, "bent"); k.point(f"seat_{n}", *Q, F[0] + .47, a + 180)
            pendant(k, 8.3, s * y, 4.05, .55, .2, GD, "Lamp_Warm"); planter(k, (10.1, s * y - .8), (10.1, s * y + .8), .34, .46, S_, T, "mix", i + 3 + s, F[0])
        pot(k, 7.0, s * 2.35, F[0], .34, .75, S_, "palm", 1.3); pot(k, 11.15, s * 3.25, 0, .34, .7, S_, "agave", 1.35); [sconce(k, 6.42, s * y, 2.7, 0, GD) for y in (2.75, 5.95, 9.05)]
    mat_(k, 7.5, 0, F[0], 0, 2.8, 1.3); k.box((2.3, 2.0, .012), (9.3, 0, F[0] + .006), S_); number(k, "260", .28, (6.42, -2.45, 3.3), 0, GD); menuboard(k, 9.4, 2.35, F[0], 0); pendant(k, 8.6, 0, 4.05, .3, .45, GD, "Lamp_Warm", "tier"); k.point("door", 7.0, 0, F[0], 0); k.point("terrace", 9.2, 6.0, F[0], 0); k.point("valet", 11.6, -3.9, 0, 0)
    # lobby
    room(k, .4, 6.12, -12.1, 12.1, F[0], 4.2, FL, W, W, "X"); [k.box((4.9, .1, 4.2 - F[0]), (3.6, y, (4.2 + F[0]) / 2), S_) for y in (-5.7, 5.7)]
    k.box((.8, 3.6, 1.12), (1.8, 0, F[0] + .56), FL, bevel=.04); [k.box((.02, .06, .9), (2.21, -1.6 + .4 * i, F[0] + .5), GD) for i in range(9)]; k.box((.9, 3.8, .05), (1.8, 0, F[0] + 1.14), GD, bevel=.015); k.box((.1, 4.2, 2.2), (.46, 0, 2.5), S_, bevel=.03); [k.tube([(.54, -1.8 + 3.6 * i / 16, 2.0 + .45 * j + .13 * math.sin(i * .8 + j)) for i in range(17)], .035, GD, 6) for j in range(4)]; [lampstand(k, 1.8, y, F[0] + 1.16, .5, GD, "Lamp_Warm", .14) for y in (-1.5, 1.5)]; pendant(k, 4.2, 0, 4.2, .4, .62, GD, "Lamp_Warm", "tier")
    for s in (-1, 1):
        k.cyl(.24, 3.75, (3.4, s * 3.2, F[0]), S_, 24, caps=False); sofa(k, 1.3, s * 4.6, F[0], 0, 2.2, S_, GD); table(k, 2.6, s * 4.6, F[0], .42, FL, GD); [chair(k, 3.8, s * 4.6 + d, F[0], 180, GD, W, "club") for d in (-.6, .6)]
        for y in (7.6, 10.4): table(k, 4.0, s * y, F[0], .45, T, GD, seed=int(y) + s); [chair(k, 4.0 + .8 * cos(a), s * y + .8 * sin(a), F[0], a + 180, GD, S_, "bent") for a in (45, 135, 225, 315)]; pendant(k, 4.0, s * y, 4.2, .9, .3, GD, "Lamp_Warm", "tier")
        k.box((.5, 4.4, 1.0), (1.0, s * 9.0, F[0] + .5), "Wood_Dark", bevel=.02); [k.box((.26, 4.2, .035), (.6, s * 9.0, z), "Wood_Dark") for z in (1.9, 2.3, 2.7)]; [bottles(k, (.62, s * 9.0 - 1.9), (.62, s * 9.0 + 1.9), z + .02, 14, (T, GD, S_, "Wood_Dark"), int(z * 10) + s) for z in (1.9, 2.3, 2.7)]
    # ---- back, sides, roof
    k.prop("bin_wheelie_green", (-10.3, 6.4, 0), 180); k.prop("bin_wheelie_green", (-10.3, 5.6, 0), 175)
    [downpipe(k, V1, V1.u(*p), .1, 11.0) for p in ((-9.6, 12.2), (-9.6, -12.2), (-9.1, 12.6), (-9.1, -12.6))]; meters(k, G, g(-9.6, -11.4), 1.0, 2, 4.4); [bulkhead(k, *G.at(g(*q)), 2.65, G.yaw(g(*q))) for q in ((-9.6, 4.0), (-9.6, 8.6), (-6.6, 12.4))]; duct(k, [(-9.95, -8.9, 1.4), (-9.95, -8.9, 15.8), (-8.8, -8.9, 15.8)], .5, .4); [k.box((.3, .56, .035), (-9.8, -8.9, z), "Metal_Dark") for z in (4.0, 7.2, 10.4, 13.4)]
    ladder(k, -9.8, 0, 3.8, 15.2, 180, "Metal_Dark", True, .9); [ac(k, -10.35, y, 0, 180, .95) for y in (.6, -.6, -5.8)]; k.prop("dumpster", (-10.3, 11.3, 0), 180); hang(k, (-9.65, 12, 4.2), (-9.65, -10.6, 4.2), .3)
    [ac(k, -4.6, s * 11.2, 11.27, 90 * s) for s in (-1, 1)]; [ac(k, x, -11.3, 11.27) for x in (-1.6, -2.9)]; [mushroom(k, 2.6, s * 11.3, 11.27) for s in (-1, 1)]; [vent(k, x, y, 11.27) for x, y in ((4.6, 11.4), (-7.4, -11.4))]; [ac(k, x, 8.6, 14.47) for x in (-2.4, -3.7)]; duct(k, [(-4.8, 8.6, 15.0), (-7.4, 8.6, 15.0), (-7.4, 7.4, 15.0)], .5, .38, feet=.3); pot(k, 5.6, 8.8, 14.47, .34, .7, S_, "palm", 1.2); pot(k, 5.6, -8.8, 14.47, .34, .7, S_, "palm", 1.2); [chair(k, 4.8, s * 8.6, 14.47, 0, T, S_, "club") for s in (-1, 1)]
    stairhouse(k, -4.8, 3.6, 17.77, 2.8, 3.2, 2.4, 180, W, T); tank(k, -5.0, -4.0, 17.77, 1.0, 1.7, .9); [ac(k, -1.4, y, 17.77) for y in (-5.4, 5.4)]; antenna(k, -7.4, 0, 17.77, 3.2, 10); dish(k, -7.4, 6.0, 17.77, 190)
    k.light("point", (8.4, 7.4, 3.5), 1100, "ffd9a0", 9); k.light("point", (8.4, -7.4, 3.5), 1100, "ffd9a0", 9); k.light("spot", (8.6, 0, 4.0), 1300, "ffe2b0", 8, 65); k.light("point", (3.8, 0, 3.4), 1500, "ffcf90", 10, night=False); k.light("point", (9.2, 0, 13.4), 900, "5f86ff", 10); k.light("point", (4.7, 0, 21.6), 700, "ffd9a0", 8)


PICS = dict(max_tris=165000, shots=("front", "left", "street", "back", "door", "axis"), night=("axis", "street"), extra=dict(axis=((40, 8, 2.2), (0, 0, 10), 32)))
