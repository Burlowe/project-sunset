"""Teatro Sol, 24 x 30 m, 3 floors: the old cinema. A sunburst facade between fluted pylons, a big wedge marquee full of bulbs, a tall blade sign with a sun, a ticket booth in a deep open foyer, poster cases; brick sides with fire stairs, a high stage house at the back."""
from lib import *

A, C2, T, BR, GD, R_ = "Stucco_Sand", "Stucco_Terracotta", "Trim_Cream", "Brick_Red", "Trim_Brass", "Trim_Red"


def build(k):
    k.swap = {"Trim_White": T, "Trim_Chrome": GD, "Metal_Red": R_, "Fabric_Red": R_, "Trim_Black": "Metal_Dark", "Neon_Yellow": "Neon_Yellow"}
    X = 10.6; H = 12.4                                                               # facade plane (the marquee reaches further out), height of the auditorium front
    # ---- brick hall and stage house
    B = Path([(-14.4, -11.4), (9.0, -11.4), (9.0, 11.4), (-14.4, 11.4)], True); u = B.u; ops = []
    for s in (-1, 1):
        for x in (-10.6, -1.6): c = u(x, s * 11.4); ops.append((c - .95, c + .95, .05, 2.4, door(2, "Metal_Dark", "Metal_Red", y=.12, style="service", pull=None)))
        c = u(-1.6, s * 11.4); ops.append((c - .5, c + .5, 5.6, 7.7, door(1, "Metal_Dark", "Metal_Red", y=.12, style="service", pull=None)))
        for x in (4.6, 7.0): c = u(x, s * 11.4); [ops.append((c - .55, c + .55, z, z + 1.7, win(2, 4, "Metal_Dark"))) for z in (1.4, 5.2, 8.4)]
        for x in (-6.2, -13.0): c = u(x, s * 11.4); ops.append((c - .8, c + .8, 7.6, 8.5, grille()))
    c = u(-14.4, 6.4); ops += [(c - 1.7, c + 1.7, .05, 3.6, shutter("Metal_Red")), (c + 4.4, c + 5.4, .05, 2.2, door(1, "Metal_Dark", "Metal_Red", y=.12, style="service", pull=None)), (c + 8.4, c + 9.7, 1.6, 2.7, win(2, 2, "Metal_Dark")), (c + 11.4, c + 12.7, 1.6, 2.7, win(2, 2, "Metal_Dark"))]
    ops.append((u(9.0, -5.62), u(9.0, 5.62), 0, 4.2, None))
    wall(k, B, 0, 10.4, BR, ops, .35, reveal=BR); parapet(k, B, 10.4, 11.1, BR, T, .3, .06, .1, "Roof_Gravel", 10.42); band(k, B, 4.3, .2, .05, T, 0, u(8.6, -11.4)); band(k, B, 4.3, .2, .05, T, u(8.6, 11.4), B.L); band(k, B, 9.7, .16, .05, T, 0, u(8.6, -11.4)); band(k, B, 9.7, .16, .05, T, u(8.6, 11.4), B.L); band(k, B, 0, .5, .04, T, 0, u(-11.7, -11.4))
    for s in (-1, 1):                                                                # brick piers
        for x in (-12.0, -8.4, -4.0, 1.4, 5.8): c = u(x, s * 11.4); bar(k, B, c - .3, c + .3, 0, 9.7, -.16, .0, BR); bar(k, B, c - .34, c + .34, 9.5, 9.72, -.2, .0, T)
    SH = Path([(-14.4, -9.0), (-6.4, -9.0), (-6.4, 9.0), (-14.4, 9.0)], True); wall(k, SH, 10.4, 14.1, BR); parapet(k, SH, 14.1, 14.7, BR, T, .3, .06, .1, "Roof_Gravel", 14.12); band(k, SH, 13.5, .16, .05, T)
    with k.at((-6.38, 0, 12.3)): letters(k, "SOL", 1.7, (0, 0, -.75), 0, "solid", mat=T, sw=.22, depth=.05)
    # ---- facade block with the sunburst
    FB = Path([(8.2, -11.8), (X, -11.8), (X, -4.6), (X, 4.6), (X, 11.8), (8.2, 11.8)]); f = FB.u; ops = []
    for s in (-1, 1):
        for y in (6.4, 9.6):
            for z in (5.6, 8.6): c = f(X, s * y); ops.append((c - .62, c + .62, z, z + 1.95, win(2, 5, T, y=.2)))
    foy = (f(X, -5.6), f(X, 5.6)); ops.append((*foy, .0, 4.15, None))
    for s in (-1, 1): c = f(X, s * 8.75); ops.append((c - 1.9, c + 1.9, .5, 3.4, None))
    wall(k, FB, 0, H, A, ops, .4); wall(k, Path([(8.2, 11.8), (8.2, -11.8)]), 10.0, H, A, (), .02); P = Path([(8.2, -11.8), (X, -11.8), (X, 11.8), (8.2, 11.8)], True); parapet(k, P, H, 12.75, A, T, .3, .1, .14, "Roof_Gravel", H + .02); [bar(k, FB, a, b, 0, .5, -.06, 0, C2) for a, b in ((0, foy[0]), (foy[1], FB.L))]; band(k, FB, 4.5, .2, .1, T); band(k, FB, 11.5, .5, .14, C2); band(k, FB, 11.42, .08, .18, T); band(k, FB, 12.0, .1, .2, T)
    [k.box((.12, .46, H), (8.27, s * 11.59, H / 2), A) for s in (-1, 1)]
    # stepped centre with the sun
    for w, x, h, m in ((5.2, X + .35, 13.6, A), (4.5, X + .55, 14.3, T), (3.8, X + .75, 15.0, A)): k.prism([(8.0, -w), (x, -w), (x, w), (8.0, w)], 4.6, h, m, bevel=.05); slab(k, [(7.9, -w - .1), (x + .1, -w - .1), (x + .1, w + .1), (7.9, w + .1)], h - .02, h + .12, T, .03)
    x = X + .76; cz = 6.9
    k.box((.1, 6.6, .3), (x + .02, 0, cz - .15), C2, bevel=.03)
    for i in range(23):                                                              # rays: tapered wedges, gold and terracotta in turn, long and short
        t = 8 + 164 * i / 22; L = 6.9 if i % 2 == 0 else 5.4; w = .17 if i % 2 == 0 else .11; m = GD if i % 2 else C2; L = min(L, 3.45 / max(.02, abs(cos(t)))); d = Vector((0, cos(t), sin(t))); e = Vector((0, -sin(t), cos(t))); o = Vector((x, 0, cz)); a0, a1 = o + d * 1.75, o + d * L; out = Vector((.13, 0, 0)); w1 = w * L / 3
        k.add([a0 - e * .06, a0 + e * .06, a1 + e * w1, a1 - e * w1, a0 + out * .5, a1 + out], [(4, 0, 3, 5), (1, 4, 5, 2), (2, 5, 3), (0, 4, 1)][::1], m)
    n = 28; [k.add([(x + dx, r * math.cos(pi * i / n), cz + r * math.sin(pi * i / n)) for i in range(n + 1) for r, dx in pr], [(i * len(pr) + j, (i + 1) * len(pr) + j, (i + 1) * len(pr) + j + 1, i * len(pr) + j + 1) for i in range(n) for j in range(len(pr) - 1)], m, smooth=True) for pr, m in (([(1.62, 0), (1.62, .2), (1.4, .24), (1.4, .12)], GD), ([(1.4, .12), (1.0, .22), (.5, .3), (0, .33)], T))]
    for r, m in ((1.7, "Neon_Orange"), (1.32, "Neon_Yellow")): k.tube([(x + .27, r * cos(t), cz + r * sin(t)) for t in range(0, 181, 9)], .024, m, 6)
    for i in range(0, 23, 2): t = 8 + 164 * i / 22; L = min(6.4, 3.3 / max(.02, abs(cos(t)))); k.tube([(x + .16, 1.95 * cos(t), cz + 1.95 * sin(t)), (x + .2, L * cos(t), cz + L * sin(t))], .018, "Neon_Orange", 5)
    for s in (-1, 1):                                                                # fluted pylons left and right of the sun, relief masks over the windows
        for i in range(4): k.prism(rounded_rect(X, X + .5, s * (4.62 + .3 * i) - .11, s * (4.62 + .3 * i) + .11, .1, 4, "ad"), 4.7, 13.2 - .35 * i, T, bevel=.04)
        for y in (6.4, 9.6):
            brow(k, FB, f(X, s * y) - .85, f(X, s * y) + .85, 10.66, .45, .12, T, r=.15); k.box((.08, 1.2, .72), (X + .02, s * y, 8.06), C2, bevel=.02); [k.tube([(X + .07, s * y + .5 * cos(t) * q, 7.78 + .5 * sin(t) * q) for t in range(0, 181, 15)], .022, GD, 5) for q in (.5, 1)]; [k.box((.09, .1, 5.2), (X + .02, s * y + d, 8.1), T, bevel=.025) for d in (-.78, .78)]
        sconce(k, X + .02, s * 8.0, 6.6, 0, GD, s=1.7)
    # ---- blade sign with the sun on top
    by = 5.25; bx0, bx1 = X + .5, 13.35; bw = .5; z0, z1 = 6.75, 17.0
    k.box((bx1 - bx0, bw, z1 - z0), ((bx0 + bx1) / 2, by, (z0 + z1) / 2), R_, bevel=.06); k.box((bx1 - bx0 + .16, bw + .12, .14), ((bx0 + bx1) / 2, by, z0), GD, bevel=.04); k.box((bx1 - bx0 + .16, bw + .12, .14), ((bx0 + bx1) / 2, by, z1), GD, bevel=.04); [k.box((.9, .12, .12), (X + .3, by, z), "Metal_Dark") for z in (7.6, 10.2, 12.6)]; [k.tube([(bx1 - .5, by, z1 + .05), (X - 1.4, by + s, 12.8)], .02, "Metal_Dark", 5) for s in (-1.4, 1.4)]
    for s in (-1, 1):
        [letters(k, c, 1.02, ((bx0 + bx1) / 2, by + s * bw / 2, z), 90 * s, "channel", "Neon_Yellow", mat=T, depth=.09, sw=.19, r=.026) for c, z in (("T", 15.6), ("E", 14.38), ("A", 13.16), ("T", 11.94), ("R", 10.72), ("O", 9.5))]; [letters(k, "SOL", .8, ((bx0 + bx1) / 2, by + s * bw / 2, 7.55), 90 * s, "channel", "Neon_Orange", mat=GD, depth=.09, sw=.13, r=.022, gap=.16)]; k.box((1.9, .03, .06), ((bx0 + bx1) / 2, by + s * (bw / 2 + .01), 8.9), GD)
        e = .1; bulbs(k, [(bx0 + e, by + s * bw / 2, z0 + .2), (bx1 - e, by + s * bw / 2, z0 + .2), (bx1 - e, by + s * bw / 2, z1 - .2), (bx0 + e, by + s * bw / 2, z1 - .2), (bx0 + e, by + s * bw / 2, z0 + .2)], .2, .034, "Lamp_Warm", GD, (0, s, 0))
    bulbs(k, [(bx1, by, z0 + .3), (bx1, by, z1 - .3)], .2, .04, "Lamp_Warm", GD, (1, 0, 0)); sx, sz = (bx0 + bx1) / 2, z1 + 1.05
    k.cyl(.62, .34, (sx, by, sz), GD, 32, axis="y"); [k.cyl(.5, .02, (sx, by + s * .18, sz), "Neon_Yellow", 28, axis="y") for s in (-1, 1)]
    for i in range(16):
        t = 22.5 * i; L = 1.05 if i % 2 == 0 else .85; d, e = Vector((cos(t), 0, sin(t))), Vector((-sin(t), 0, cos(t))); o = Vector((sx, by, sz)); k.add([o + d * .6 - e * .1 + Vector((0, -.07, 0)), o + d * .6 + e * .1 + Vector((0, -.07, 0)), o + d * .6 + e * .1 + Vector((0, .07, 0)), o + d * .6 - e * .1 + Vector((0, .07, 0)), o + d * L], [(4, 1, 0), (4, 2, 1), (4, 3, 2), (4, 0, 3)], GD if i % 2 else R_)
    # ---- the marquee: a wedge with two reading boards, bulbs above, below and all over the ceiling
    mz0, mz1 = 4.25, 6.0; M = [(X - .2, -6.0), (13.05, -4.3), (13.45, -3.6), (13.45, 3.6), (13.05, 4.3), (X - .2, 6.0)]; k.prism(M, mz0, mz1, R_, top="Roof_Gravel", bottom=True); E = Path(M); band(k, E, mz0 - .04, .2, .09, GD); band(k, E, mz1 - .16, .2, .09, GD); [k.tube([(*p, z) for p in E.sub(.02, E.L - .02, -.13)], .022, m, 6) for z, m in ((mz0 + .06, "Neon_Orange"), (mz1 - .06, "Neon_Orange"), (mz1 + .1, "Neon_Yellow"))]
    [bulbs(k, [(*p, z) for p in E.sub(.1, E.L - .1, -.02)], .19, .04, "Lamp_Warm", GD, None or (1, 0, 0)) for z in ()]
    for i, (a, b) in enumerate(zip(E.s, E.s[1:])):
        n_ = E.n[i]; [bulbs(k, [(*E.at(a + .1, -.0), z), (*E.at(b - .1, -.0), z)], .19, .038, "Lamp_Warm", None, (n_.x, n_.y, 0)) for z in (mz0 + .27, mz1 - .27)]
    for i in (0, 2, 4):                                                              # white boards with black letters on rails
        a, b = E.s[i], E.s[i + 1]; m = (a + b) / 2; L = b - a - .5; p = E.at(m, -.01); yw = E.yaw(m)
        with k.at((p.x, p.y, 0), yw):
            k.box((.05, L, 1.02), (.03, 0, (mz0 + mz1) / 2), GD, bevel=.01); k.quad((.06, -L / 2 + .05, mz0 + .41), (.06, L / 2 - .05, mz0 + .41), (.06, L / 2 - .05, mz1 - .41), (.06, -L / 2 + .05, mz1 - .41), "Deco_Lightbox"); [k.box((.012, L - .1, .012), (.065, 0, z), "Metal_Dark") for z in (mz0 + .42, mz0 + .72, mz0 + .875, mz0 + 1.17, mz1 - .42)]
            t1, t2 = (("LA NOCHE DEL SOL", "7 PM  9 30 PM"), ("GRAN ESTRENO", "LUNA DE PLATA"), ("MATINEE SABADO", "2 PM  4 PM"))[i // 2]; h = .27
            for t_, z in ((t1, mz0 + .945), (t2, mz0 + .47)): letters(k, t_, fit(t_, h, L - .3), (.066, 0, z - .0), 0, "solid", mat="Trim_Black", sw=.045, depth=.012, gap=.26)
    for i in range(1, 6):                                                            # ceiling lines of bulbs
        t = i / 6; bulbs(k, [(X + .1 + 2.95 * t, -5.7 + 1.45 * t, mz0), (X + .1 + 2.95 * t, 5.7 - 1.45 * t, mz0)], .3, .034, "Lamp_Warm", None, (0, 0, -1))
    letters(k, "TEATRO SOL", .8, (13.1, -.75, mz1 + .2), 0, "channel", "Neon_Yellow", mat=R_, depth=.13, sw=.14, r=.024, gap=.2); k.tube([(13.05, -4.0, mz1 + .14), (13.05, 2.6, mz1 + .14)], .03, "Metal_Dark", 6); [k.tube([(13.05, y, mz1), (13.05, y, mz1 + 1.05), (12.2, y, mz1)], .02, "Metal_Dark", 6) for y in (-3.7, -1.5, .7, 2.5)]; [k.tube([(12.6, s * 3.2, mz1), (X + .7, s * 3.2, 9.4)], .028, "Metal_Dark", 6) for s in (-1, 1)]
    # ---- open foyer: terrazzo, ticket booth, brass doors, poster cases
    fx = 6.6; k.quad((fx, -5.6, .02), (X + .02, -5.6, .02), (X + .02, 5.6, .02), (fx, 5.6, .02), "Terrazzo_Pink"); k.quad((fx, 5.6, 4.15), (X, 5.6, 4.15), (X, -5.6, 4.15), (fx, -5.6, 4.15), T); k.quad((X - .3, -5.6, 0), (fx, -5.6, 0), (fx, -5.6, 4.15), (X - .3, -5.6, 4.15), C2); k.quad((fx, 5.6, 0), (X - .3, 5.6, 0), (X - .3, 5.6, 4.15), (fx, 5.6, 4.15), C2)
    k.add([(*p, .024) for p in [(8.6 + 2.0 * cos(t) * .95, 2.9 * sin(t)) for t in range(0, 360, 12)]], [tuple(range(30))], GD); k.add([(*p, .028) for p in [(8.6 + 1.85 * cos(t) * .95, 2.75 * sin(t)) for t in range(0, 360, 12)]], [tuple(range(30))], "Terrazzo_Pink")
    IW = Path([(fx, -5.6), (fx, 5.6)]); i_ = IW.u; ops = [(i_(fx, y) - 1.15, i_(fx, y) + 1.15, .02, 3.05, door(2, GD, R_, y=.12, transom=.6, pull=GD)) for y in (-3.6, 0, 3.6)]; wall(k, IW, 0, 4.15, T, ops, .25); [k.box((.1, .34, 2.9), (fx + .03, y, 1.6), GD, bevel=.03) for y in (-5.2, -1.8, 1.8, 5.2)]; [sconce(k, fx + .08, y, 2.3, 0, GD, s=1.1) for y in (-1.8, 1.8)]; k.box((.06, 10.6, .3), (fx + .03, 0, 3.4), C2, bevel=.02); letters(k, "CINEMA", .22, (fx + .06, 0, 3.29), 0, "solid", mat=GD, sw=.04, depth=.03, gap=.5)
    # lobby behind the brass doors: red walls, sweets counter, a stair with a brass rail, posters
    room(k, 1.6, fx - .27, -7.4, 7.4, .02, 4.1, "Terrazzo_Pink", C2, T, "X"); k.quad((2.0, -1.4, .03), (6.2, -1.4, .03), (6.2, 1.4, .03), (2.0, 1.4, .03), R_); k.box((.7, 3.6, 1.05), (2.9, 0, .55), "Metal_Dark", bevel=.03); k.box((.85, 3.8, .06), (2.9, 0, 1.1), GD, bevel=.015); [k.box((.02, .9, .7), (3.26, -1.35 + .9 * i, .58), "Lamp_Warm") for i in range(4)]; [k.box((.04, .03, .8), (3.28, -1.8 + .9 * i, .58), GD) for i in range(5)]
    for i in range(9): k.lathe([(0, 0), (.08, 0), (.11, .24), (.09, .25), (.12, .32), (.04, .38), (0, .38)], (2.85, -1.6 + .4 * i, 1.13), (R_, T, GD)[i % 3], 10)
    k.box((.1, 3.4, 1.1), (1.68, 0, 2.6), "Deco_Lightbox"); [k.box((.02, 3.0 - .5 * (i % 3), .05), (1.74, -.1, 2.25 + .14 * i), "Metal_Dark") for i in range(6)]; [pendant(k, 4.6, y, 4.1, .4, .42, GD, "Lamp_Warm", "tier") for y in (-3.6, 0, 3.6)]
    for s in (-1, 1): [k.box((1.6, .3, .17), (2.5, s * (4.3 + .3 * i), .1 + .17 * i), R_) for i in range(10)]; k.tube([(3.3, s * 4.2, 1.0), (3.3, s * 7.2, 2.7)], .03, GD, 8); [k.tube([(3.3, s * (4.3 + .6 * i), .1 + .34 * i), (3.3, s * (4.3 + .6 * i), 1.05 + .34 * i)], .016, GD, 6) for i in range(5)]
    with k.at((9.3, 0, .02)):                                                         # ticket booth: a chrome and glass drum
        k.lathe([(.98, 0), (.98, .12), (.92, .14), (.92, 1.0), (1.02, 1.02), (1.02, 1.1), (.9, 1.1), (.9, .9), (0, .9)], (0, 0, 0), R_, 40); [k.lathe([(.925, 0), (.95, .025), (.925, .05)], (0, 0, z), GD, 40) for z in (.3, .5, .7)]; k.lathe([(.88, 1.1), (.88, 2.35)], (0, 0, 0), "Glass_Store", 40, (-140, 140)); [k.tube([(.89 * cos(t), .89 * sin(t), 1.1), (.89 * cos(t), .89 * sin(t), 2.36)], .022, GD, 6) for t in (-140, -84, -28, 28, 84, 140)]; k.lathe([(.88, 2.35), (1.12, 2.37), (1.16, 2.5), (1.12, 2.63), (.9, 2.66), (.86, 2.9), (.5, 3.0), (0, 3.0)], (0, 0, 0), T, 40); k.lathe([(0, 2.36), (.88, 2.355)], (0, 0, 0), "Lamp_Warm", 32); k.tube([(1.18 * cos(t), 1.18 * sin(t), 2.5) for t in range(0, 360, 10)], .02, "Neon_Orange", 6, True)
        bulbs(k, [(1.0 * cos(t), 1.0 * sin(t), 2.365) for t in range(-150, 151, 15)], .22, .026, "Lamp_Warm", None, (0, 0, -1)); k.box((.3, 1.1, .04), (.6, 0, 1.12), GD, bevel=.01); k.lathe([(.05, 0), (.05, .02), (.012, .03), (.012, .2), (.03, .24), (0, .25)], (.84, .3, 1.12), GD, 12); curved(k, "ENTRADAS", .15, 0, 0, 2.68, .9, 0, R_, .028, .02, .3); k.box((.5, .5, .9), (-.35, 0, .5), "Metal_Dark", bevel=.02)
    k.point("ticket", 10.75, 0, .02, 180); k.point("door", 7.4, 0, .02, 0); k.point("queue", 11.8, -1.8, 0, 180)
    rope(k, (10.7, -1.6, .02), (8.2, -1.6, .02)); rope(k, (10.7, 1.6, .02), (8.2, 1.6, .02))
    # poster cases in the foyer sides and shop windows left and right (candy shop, box with old film posters)
    pid = 0
    def poster(loc, yaw, w=.95, h=1.4):
        nonlocal pid; m = ("Sign_deco_poster_a", "Sign_deco_poster_b", "Sign_deco_poster_c")[pid % 3]; pid += 1
        with k.at(loc, yaw): k.box((.1, w + .24, h + .24), (.05, 0, 0), GD, bevel=.02); k.box((.02, w + .1, h + .1), (.1, 0, 0), "Metal_Dark"); k.quad((.113, -w / 2, -h / 2), (.113, w / 2, -h / 2), (.113, w / 2, h / 2), (.113, -w / 2, h / 2), m, True); bulbs(k, [(.1, -w / 2, h / 2 + .09), (.1, w / 2, h / 2 + .09)], .16, .022, "Lamp_Warm", None, (1, 0, 0))
    for s in (-1, 1): [poster((x_, s * 5.6, 1.85), -90 * s) for x_ in (7.5, 9.2)]
    for s in (-1, 1):
        c = s * 8.75; k.quad((9.3, c - 1.95, .5), (X, c - 1.95, .5), (X, c + 1.95, .5), (9.3, c + 1.95, .5), T); k.quad((9.3, c - 1.95, .4), (9.3, c + 1.95, .4), (9.3, c + 1.95, 3.5), (9.3, c - 1.95, 3.5), C2); [k.quad(*((9.3, c + q * 1.94, .4), (X, c + q * 1.94, .4), (X, c + q * 1.94, 3.5), (9.3, c + q * 1.94, 3.5))[::1 if q > 0 else -1], T) for q in (-1, 1)]; k.quad((9.3, c + 1.95, 3.39), (X, c + 1.95, 3.39), (X, c - 1.95, 3.39), (9.3, c - 1.95, 3.39), T)
        S = Slot(k, FB, f(X, c) - 1.9, f(X, c) + 1.9, .5, 3.4, .4); shop(3, 0, GD, y=.16)(k, S); [poster((9.3, c + d, 1.95), 0, .85, 1.25) for d in (-1.15, 0, 1.15)]; k.box((.6, 3.4, .35), (9.75, c, .68), R_, bevel=.03); [k.lathe([(0, 0), (.09, 0), (.12, .26), (.1, .27), (.13, .34), (.05, .4), (0, .4)], (9.8 + .1 * (i % 2), c - 1.4 + .35 * i, .85), (R_, T, GD)[i % 3], 10) for i in range(9)]; k.awning(3.9, 1.1, .4, (X + .02, c, 4.1), "Awning_Red") ; k.box((.05, .7, .04), (X + .02, c, .42), GD)
    # ---- fire stairs on the visible sides, back yard, roof
    def firestair(s):
        y = s * 11.4; k.box((2.4, 1.0, .06), (-1.6, y + s * .55, 5.55), "Metal_Dark"); [k.box((.05, 1.0, .05), (-2.7 + .22 * i, y + s * .55, 5.6), "Metal_Dark") for i in range(11)]; k.railing([(-.45, y + s * .05, 5.58), (-.45, y + s * 1.05, 5.58), (-2.75, y + s * 1.05, 5.58)], 1.0, "Metal_Dark"); n = 26; x0, z0_, x1 = -2.8, 5.55, -9.0
        [k.box((.27, .85, .035), (x0 + (x1 - x0) * (i + .5) / n, y + s * .55, z0_ - (z0_ - .1) * (i + 1) / (n + 0)), "Metal_Dark") for i in range(n)]; [k.sweep([(-.02, -.1), (.02, -.1), (.02, .1), (-.02, .1)], [(x0, y + s * q, z0_ - .05), (x1, y + s * q, .1)], "Metal_Dark") for q in (.1, 1.0)]; k.railing([(x0, y + s * 1.0, z0_), (x1, y + s * 1.0, .1)], 1.0, "Metal_Dark", "horizontal"); [k.tube([(x_, y + s * 1.0, z_), (x_, y + s * 1.0, 0)], .035, "Metal_Dark", 6) for x_, z_ in ((-.5, 5.5), (-2.75, 5.5), (-5.6, 3.05))]
    firestair(1); [bulkhead(k, *B.at(u(*q)), h, B.yaw(u(*q))) for q, h in (((-10.6, -11.4), 2.75), ((-1.6, -11.4), 2.75), ((-10.6, 11.4), 2.75), ((-1.6, 11.4), 2.75), ((-1.6, 11.4), 8.1), ((-14.4, 6.4), 4.0), ((-14.4, 1.5), 2.6))]
    k.box((1.6, 1.0, .06), (-1.6, -11.95, 5.55), "Metal_Dark"); k.railing([(-.8, -11.5, 5.58), (-.8, -12.4, 5.58), (-2.4, -12.4, 5.58), (-2.4, -11.5, 5.58)], 1.0, "Metal_Dark"); ladder(k, -1.6, -12.4, .6, 5.5, -90);
    k.swap["Ghost"] = T; k.M["Ghost"] = k.M[T]; letters(k, "TEATRO SOL", 1.5, (-14.42, 0, 11.7), 180, "solid", mat="Ghost", sw=.2, depth=.012, gap=.22)                          # painted on the bricks
    with k.at((-10.2, 11.42, 0), 90): letters(k, "CINE", 1.05, (0, 0, 5.4), 0, "solid", mat="Ghost", sw=.18, depth=.012, gap=.3); letters(k, "MATINEE", .42, (0, 0, 4.75), 0, "solid", mat="Ghost", sw=.07, depth=.012)
    [downpipe(k, B, u(*p), .1, 10.2, "Metal_Grey", .06) for p in ((-13.9, -11.4), (-13.9, 11.4), (3.2, -11.4), (3.2, 11.4))]
    duct(k, [(-14.75 + .0, -9.6, 3.0), (-14.75, -9.6, 11.6), (-13.6, -9.6, 11.6)], .4, .6); meters(k, B, u(-14.4, -10.6), 1.0, 2, 4.2); hang(k, (-14.45, 10, 4.4), (-14.45, -9, 4.4), .3); [k.box((.6, .5, .4), (-14.7, 10.2 - .6 * i, .2 + .41 * (i % 2)), "Metal_Dark", bevel=.02) for i in range(3)]
    ladder(k, -6.2, -7.0, 10.42, 14.6, 0, "Metal_Dark", False, .8); [ac(k, 1.0, y, 10.42, 0, 1.25) for y in (-7.0, -4.8, 4.8, 7.0)]; duct(k, [(-.4, -7.0, 11.0), (-3.4, -7.0, 11.0), (-3.4, 7.0, 11.0), (-.4, 7.0, 11.0)], .8, .6, feet=.28); [mushroom(k, x_, y, 10.42, .5) for x_, y in ((4.4, -8.6), (4.4, 0), (4.4, 8.6))]; [vent(k, x_, y, 10.42) for x_, y in ((6.8, -5), (6.8, 5), (-5.4, 10.2))]; stairhouse(k, 5.0, 4.3, 10.42, 2.6, 2.8, 2.4, 180, BR, T); tank(k, -10.6, 4.6, 14.12, 1.0, 1.7, .8); antenna(k, -12.8, -6.6, 14.12, 3.2, 10); mushroom(k, -10.0, -3.0, 14.12, .6); flag(k, 9.2, 0, 15.1, 3.4, (T, R_), (1.4, .85), 205)
    k.light("spot", (12.4, 0, 4.1), 1800, "ffd9a0", 8, 75); k.light("point", (8.2, -3.6, 3.5), 1100, "ffcf90", 7, night=False); k.light("point", (8.2, 3.6, 3.5), 1100, "ffcf90", 7, night=False); k.light("point", (12.2, 0, 8.4), 1300, "ff9a3c", 10); k.light("point", (12.6, 7.4, 11.0), 800, "ffd23f", 9); k.light("point", (12.4, -7.4, 3.2), 700, "ffd9a0", 7)


PICS = dict(shots=("front", "left", "street", "door", "side", "back"), night=("left", "street"), extra=dict(street=((17.5, 8.4, 1.65), (9.4, -1.6, 4.0), 20), door=((14.6, -2.6, 1.65), (7, .8, 2.2), 19), side=((3, 29, 2.2), (-2, 0, 5.4), 24)))
