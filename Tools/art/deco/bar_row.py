"""Bar row, 28 x 14 m, 2 floors: three narrow bars that grew side by side. El Cangrejo (blue boards, tin roof, a neon crab), La Ola (tiled front that swings inwards, glass blocks, a wave), Bar Cometa (brick, steel front, blade sign with a comet).
Flats above, each different; at the back an open gallery with stairs, laundry and meters."""
from lib import *

T, BR, WB, TT, SP, CR = "Trim_White", "Brick_Red", "Wood_Blue", "Wood_Teak", "Stucco_Pink", "Trim_Chrome"


def barroom(k, y0, y1, x0, x1, z1, wallm, floor, top, seat, face, led, seed):
    """Shallow bar behind the front: counter along the back, lit shelves, stools, lamps."""
    room(k, x0, x1, y0, y1, .02, z1, floor, wallm, wallm, "X"); m = (y0 + y1) / 2; L = y1 - y0 - 1.6; k.box((.55, L, 1.06), (x0 + 1.35, m, .55), face, bevel=.02); k.box((.7, L + .2, .06), (x0 + 1.35, m, 1.1), top, bevel=.015); k.tube([(x0 + 1.72, m - L / 2, .95), (x0 + 1.72, m + L / 2, .95)], .014, led, 5); k.box((.4, L, .9), (x0 + .24, m, .47), "Metal_Dark")
    for i, z in enumerate((1.4, 1.85, 2.3)): k.box((.26, L, .035), (x0 + .15, m, z), top); bottles(k, (x0 + .15, m - L / 2 + .1), (x0 + .15, m + L / 2 - .1), z + .02, int(L / .27), ("Trim_Aqua", "Lamp_Warm", TT, "Metal_Dark", T), seed + i)
    n = int(L / .85); [stool(k, x0 + 2.05, m - L / 2 + .5 + .85 * i, .02, seat, CR) for i in range(n)]; [pendant(k, x0 + 1.5, m - L / 2 + .8 + (L - 1.6) * i / 2, z1, .65, .17, "Metal_Dark", "Lamp_Warm", "bell") for i in range(3)]


def gaps(ops, z, end, m=.06):
    """Stretches of a wall at height z that no opening interrupts."""
    u, out = 0, []
    for a, b in sorted((o[0] - m, o[1] + m) for o in ops if o[2] - m < z < o[3] + m) + [(end, end)]:
        if a > u + .05: out.append((u, min(a, end)))
        u = max(u, b)
    return out


def build(k):
    k.swap = {"Trim_Chrome": "Metal_Grey", "Deco_LeafPink": SP, "Concrete_Wall": "StuccoOld_Cream", "Tile_Checker": "Tile_White"}
    n = 0; Yb = -5.3                                                                    # rear wall of the bars; the gallery is behind it
    # ================= 1  El Cangrejo, y -13.8 .. -4.75
    a, b = -13.8, -4.75; X = 4.6; m = (a + b) / 2; P = Path([(Yb, a), (X, a), (X, b), (Yb, b)]); u = P.u
    ops = [(u(X, m) - 3.7, u(X, m) - .85, 1.0, 2.85, None), (u(X, m) - .65, u(X, m) + .65, .02, 2.7, None), (u(X, m) + .85, u(X, m) + 3.7, 1.0, 2.85, None), (u(X, m) - 3.2, u(X, m) - 1.2, 4.35, 6.4, win(3, 2, TT, y=.12, sill=0)), (u(X, m) + 1.2, u(X, m) + 2.7, 4.95, 6.3, win(2, 2, TT, y=.12))]
    for x in (-3.4, -.4, 2.2): c = u(x, a); ops += [(c - .55, c + .55, 4.8, 6.2, jalousie(TT)), (c - .55, c + .55, 1.4, 2.6, jalousie(TT))]
    wall(k, P, 0, 7.0, WB, ops, .2, inner=WB, reveal=TT); bar(k, P, 0, P.L, 6.98, 7.02, -.03, .22, TT); [bar(k, P, p, q, z, z + .025, -.012, 0, WB) for z in np.arange(.3, 6.95, .3) for p, q in gaps(ops, z, u(X, b))]; [bar(k, P, p, q, 0, 7.0, -.05, .0, TT) for p, q in ((0, .12), (u(X, a) - .14, u(X, a) + .14), (u(X, b) - .14, P.L))]
    for z in (1.0 - .07, 2.85): [bar(k, P, p - .1, q + .1, z, z + .08, -.14, .0, TT) for p, q in ((u(X, m) - 3.7, u(X, m) - .85), (u(X, m) + .85, u(X, m) + 3.7))]
    for s in (-1, 1):                                                                    # shutters propped open like awnings, wooden bar shelf with stools
        c = m + s * 2.27; V = [(X + .06, 2.88), (X + 1.25, 3.18)]; k.add([(q[0], c + g * 1.42, q[1] - o) for g in (-1, 1) for q in V for o in (0, .05)], [(0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1), (0, 1, 3, 2), (4, 6, 7, 5)], WB); [k.sweep([(-.04, -.04), (.04, -.04), (.04, .04), (-.04, .04)], [(V[0][0], c + d, V[0][1] - .06), (V[1][0], c + d, V[1][1] - .06)], TT) for d in (-1.38, -.46, .46, 1.38)]; k.box((.06, 2.86, .14), (X + 1.26, c, 3.14), TT); [k.tube([(X + .05, c + d, 1.9), (X + 1.0, c + d, 3.08)], .02, TT, 6) for d in (-1.3, 1.3)]
        k.box((.5, 2.95, .06), (X + .2, c, 1.03), TT, bevel=.015); [stool(k, X + .75, c + d, 0, TT, "Metal_Dark") for d in (-.95, 0, .95)]
        for d in (-.95, 0, .95): n += 1; k.point(f"seat_{n}", X + .75, c + d, .77, 180)
    with k.at((X - .1, m, 0)):                                                            # swing doors, half height, opened inwards
        for s in (-1, 1): k.box((.55, .04, 1.0), (-.36, s * .6, .85), TT, bevel=.01); [k.box((.45, .05, .05), (-.36, s * .6, .5 + .12 * i), WB) for i in range(7)]
    # tin roof over the pavement on rough posts, with a rope and the crab above
    tin(k, (X + .02, 3.95), (6.85, 3.42), a + .05, b - .05)
    for y in (a + .3, m - 1.2, m + 1.2, b - .3): k.cyl(.075, 3.4, (6.6, y, 0), TT, 10, r2=.06); k.box((.3, .3, .1), (6.6, y, .05), "Metal_Dark", bevel=.02)
    k.box((.12, b - a - .1, .16), (6.6, m, 3.38), TT, bevel=.02); [hang(k, (6.62, p, 1.0), (6.62, q, 1.0), .14, .02, TT) for p, q in ((a + .3, m - 1.2), (m + 1.2, b - .3))]; festoon(k, (6.7, a + .3, 3.2), (6.7, m, 3.25), .22); festoon(k, (6.7, m, 3.25), (6.7, b - .3, 3.2), .22)
    [k.box((.09, 5.9, .24), (X + .3, m, 7.18 + .255 * i), WB if i % 2 else TT, bevel=.012, yaw=0) for i in range(5)]; [k.tube([(X + .25, m + s * 2.4, 6.6), (X + .25, m + s * 2.4, 8.35)], .04, "Metal_Dark", 6) for s in (-1, 1)]; [k.tube([(X + .22, m + s * 2.4, 8.1), (X - 1.4, m + s * 2.4, 7.1)], .025, "Metal_Dark", 6) for s in (-1, 1)]
    letters(k, "EL CANGREJO", .52, (X + .35, m, 7.33), 0, "channel", "Neon_Orange", mat=T, depth=.07, sw=.09, r=.02, gap=.2); drawing(k, "crab", 1.45, (X + .32, m, 8.05), 0, "Neon_Orange", "Neon_Pink", .028, .08, back=T); [k.tube([(X + .28, m + s * .3, 8.2), (X + .28, m + s * .3, 8.9)], .02, "Metal_Dark", 5) for s in (-1, 1)]
    # flat above: wooden balcony with a hammock and washing
    k.box((1.5, 4.0, .12), (X + .78, m - 2.1, 4.24), TT, bevel=.02); [k.box((.09, .09, 1.1), (X + 1.45, m - 2.1 + d, 4.8), TT, bevel=.01) for d in (-1.95, -.65, .65, 1.95)]; [k.box((.06, 3.95, .09), (X + 1.45, m - 2.1, z), TT, bevel=.01) for z in (4.62, 4.95, 5.32)]; [k.box((1.4, .06, .09), (X + .75, m - 2.1 + s * 1.95, z), TT, bevel=.01) for s in (-1, 1) for z in (4.62, 4.95, 5.32)]; washing(k, (X + 1.35, m - 4.0, 6.0), (X + 1.35, m - .2, 6.0), (T, SP, WB), 0, 4); [k.cyl(.035, 1.0, (X + 1.4, m - 2.1 + d, 5.2), TT, 8) for d in (-1.95, 1.95)]; pot(k, X + 1.1, m - .5, 4.3, .17, .3, SP, "bush", .8); [k.sweep([(-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)], [(X + .02, m - 2.1 + d, 3.98), (X + 1.3, m - 2.1 + d, 4.18)], TT) for d in (-1.8, 0, 1.8)]
    [k.box((.05, .34, 1.4), (X + .04, m + 1.95 + s * .98, 5.62), TT, bevel=.012) for s in (-1, 1)]
    barroom(k, a + .25, b - .25, .6, X - .2, 3.5, WB, TT, TT, "Metal_Dark", WB, "Neon_Orange", 11); [k.box((.9, .28, .07), (.75, m - 2.4 + 4.8 * s, 2.95), (T, SP)[s], bevel=.03, yaw=90) for s in (0, 1)]; k.prop("jukebox", (3.6, b - .8, .02), 200); k.point("counter_1", 2.9, m, .02, 180); k.point("door", X + .5, m, 0, 0)
    pot(k, 5.3, a + 1.0, 0, .25, .5, "Metal_Rust", "palm", .8); [k.lathe([(.27, 0), (.31, .2), (.33, .42), (.31, .66), (.27, .86), (0, .86)], (5.75, y, 0), TT, 18) or [k.lathe([(r_, z), (r_ + .012, z + .02), (r_, z + .05)], (5.75, y, 0), "Metal_Dark", 18) for z, r_ in ((.14, .3), (.64, .315))] or k.lathe([(0, .86), (.38, .86), (.39, .9), (0, .9)], (5.75, y, 0), TT, 20) for y in (a + 1.7, b - 1.2)]
    # ================= 2  La Ola, y -4.65 .. 4.65: tiles, a front that curves in towards a round-headed door
    a, b = -4.65, 4.65; X = 5.0; F2 = Path([(X, a), (X, -3.6)] + [(X - 1.5 + 1.5 * cos(t), -3.6 + 1.5 * (0 + sin(t))) for t in range(10, 91, 10)] + [(X - 1.5, -1.0), (X - 1.5, 1.0)] + [(X - 1.5 + 1.5 * cos(t), 3.6 - 1.5 * sin(t)) for t in range(90, 9, -10)] + [(X, 3.6), (X, b)]); f = F2.u; dx = X - 1.5
    ops = [(f(dx, 0) - .95, f(dx, 0) + .95, .02, 2.9, None)] + [(min(p, q), max(p, q), .85, 2.95, blocks("Deco_GlassBlock", .2, .06, T)) for p, q in ((f(X, -3.75), f(dx, -1.75)), (f(dx, 1.75), f(X, 3.75)))]
    wall(k, F2, 0, 3.55, "Tile_White", ops, .22, reveal="Trim_Aqua"); band(k, F2, 0, .85, .02, "Trim_Aqua", 0, f(dx, -1.0)); band(k, F2, 0, .85, .02, "Trim_Aqua", f(dx, 1.0), F2.L); [band(k, F2, z, .05, .035, "Trim_Aqua", 0, F2.L) for z in (3.05, 3.17, 3.29)]; slab(k, [(X, a), (X, b), (dx - .1, b), (dx - .1, a)], 3.5, 3.56, T, 0); k.quad((dx - .2, a, .022), (X + .05, a, .022), (X + .05, b, .022), (dx - .2, b, .022), "Tile_Checker")
    with k.at((dx - .12, 0, 0)): [k.box((.7, .05, 2.75), (-.36, s * .92, 1.4), "Trim_Aqua", bevel=.012) or k.cyl(.2, .07, (-.36, s * .92, 1.6), CR, 20, axis="y") for s in (-1, 1)]
    U = Path([(Yb, a), (5.3, a), (5.3, b), (Yb, b)]); v = U.u; ops = [(v(5.3, y) - .65, v(5.3, y) + .65, 4.75, 6.75, win(2, 4, T, y=.16)) for y in (-3.2, 3.2)] + [(v(5.3, 0) - 1.3, v(5.3, 0) + 1.3, 4.35, 6.75, win(3, 4, T, y=.16, sill=0))]
    wall(k, U, 3.55, 7.9, SP, ops, .28); SO = [(Yb, a), (5.3, a), (5.3, b), (Yb, b)]; k.add([(*p, 3.55) for p in SO], [(3, 2, 1, 0)], T)
    CP = rnd([(4.9, a + .1), (6.7, a + .1, .9), (6.7, b - .1, .9), (4.9, b - .1)]); slab(k, CP, 3.5, 3.95, T, .05, under=T); E = Path(rnd([(4.95, a + .1), (6.7, a + .1, .9), (6.7, b - .1, .9), (4.95, b - .1)], False)); band(k, E, 3.64, .17, .035, "Trim_Aqua"); [k.tube([(*p, z) for p in E.sub(.02, E.L - .02, -.035)], .02, "Neon_Cyan", 6) for z in (3.57, 3.88)]; bulbs(k, [(*p, 3.5) for p in E.sub(.3, E.L - .3, .2)], .3, .03, "Lamp_Warm", None, (0, 0, -1))
    letters(k, "La Ola", 1.15, (6.62, .75, 4.12), 0, "tube", "Neon_Pink", T, "script", r=.028, stand=0); [k.tube([(6.58, .75 + d, 3.95), (6.58, .75 + d, 5.1)], .013, T, 6) for d in (-1.2, 0, 1.2)]; drawing(k, "wave", 1.05, (6.6, -2.7, 4.0), 0, "Neon_Cyan", "Neon_Cyan", .026, .03, back=T); [k.tube([(6.58, -2.7 + d, 3.95), (6.58, -2.7 + d, 4.3)], .013, T, 6) for d in (-.5, .5)]
    brow(k, U, v(5.3, -4.3), v(5.3, 4.3), 6.95, .7, .13, T, "Neon_Pink"); stripes(k, U, 7.25, 3, .19, .08, .05, T, v(5.3, a) + .02, v(5.3, b) - .02); parapet(k, Path(SO, True), 7.88, 8.35, SP, T, .22, .07, .1, "Roof_Gravel", 7.92); k.prism([(4.6, -1.5), (5.42, -1.5), (5.42, 1.5), (4.6, 1.5)], 7.3, 8.95, T, bevel=.05); [k.cyl(.42 - .12 * i, .06, (5.44 + .02 * i, 0, 8.2), ("Trim_Aqua", T, SP)[i], 26, axis="x") for i in range(3)]
    deco_rail(k, [(5.62, -1.45, 4.35), (5.62, 1.45, 4.35)], .95, T, .97, "circle"); k.box((.35, 3.0, .09), (5.46, 0, 4.31), T, bevel=.02)
    for y in (-3.2, 3.2): k.box((.3, 1.4, .24), (5.5, y, 4.62), "Trim_Aqua", bevel=.02); bush(k, 5.5, y, 4.78, .2, .68, .2, 70, flower="Deco_LeafPink", seed=int(y))
    room(k, .6, dx - .22, a + .2, b - .2, .02, 3.45, "Tile_Checker", "Trim_Aqua", T, "X"); barroom(k, a + .25, b - .25, .62, dx - .22, 3.45, "Trim_Aqua", "Tile_Checker", T, SP, T, "Neon_Pink", 31); k.point("counter_2", 2.95, 0, .02, 180); k.point("door_2", 5.6, 0, 0, 0); menuboard(k, 5.5, 1.75, .02, 8, "Metal_Dark")
    for s in (-1, 1):
        y = s * 2.85; table(k, 6.1, y, 0, .33, T, "Metal_Dark", seed=int(y) + 4)
        for d in (90, 270): n += 1; Q = (6.1, y + .68 * sin(d)); chair(k, *Q, 0, d + 180, T, SP, "shell"); k.point(f"seat_{n}", *Q, .47, d + 180)
    # ================= 3  Bar Cometa, y 4.75 .. 13.8: brick and steel
    a, b = 4.75, 13.8; X = 5.2; m = (a + b) / 2; P = Path([(Yb, a), (X, a), (X, b), (Yb, b)]); u = P.u; c0 = u(X, m)
    ops = [(c0 - 3.9, c0 - 1.4, .55, 3.1, shop(3, 0, "Metal_Dark", y=.14, transom=.7)), (c0 - 1.0, c0 + .3, .02, 3.1, door(1, "Metal_Dark", "Metal_Dark", y=.2, transom=.7, pull=CR)), (c0 + .8, c0 + 3.9, .55, 3.1, shop(4, 0, "Metal_Dark", y=.14, transom=.7))]
    for y in (-3.0, 0, 3.0): c = c0 + y; ops.append((c - .8, c + .8, 4.6, 6.7, win(3, 4, "Metal_Dark", y=.14, ac=(y == 3.0))))
    for x in (-3.2, -.6, 2.4): c = u(x, b); ops += [(c - .6, c + .6, 4.7, 6.4, win(2, 3, "Metal_Dark"))]
    c = u(-2.2, b); ops += [(c - .5, c + .5, .05, 2.2, door(1, "Metal_Dark", "Metal_Grey", y=.1, style="service", pull=None)), (c + 1.2, c + 2.2, 1.9, 2.7, grille())]; wall(k, P, 0, 8.1, BR, ops, .32); parapet(k, Path([(Yb, a), (X, a), (X, b), (Yb, b)], True), 8.1, 8.7, BR, "Metal_Dark", .28, .06, .08, "Roof_Gravel", 7.92)
    for y in (-3.0, 0, 3.0): c = c0 + y; bar(k, P, c - 1.0, c + 1.0, 6.7, 6.95, -.06, .0, T); bar(k, P, c - .95, c + .95, 4.48, 4.6, -.1, .05, T)                # lintels
    for i in range(5): bar(k, P, u(X, a) + .02, u(X, b), 7.35 + .09 * i, 7.44 + .09 * i, -.02 - .025 * i, 0, BR)                                                       # corbelled brick cornice
    [bar(k, P, u(X, a) + .02 + (P.u(X, b) - P.u(X, a)) * i / 26, u(X, a) + .02 + (P.u(X, b) - P.u(X, a)) * i / 26 + .17, 7.1, 7.35, -.05, 0, BR) for i in range(26)]
    bar(k, P, u(X, a) + .05, u(X, b) - .05, 3.18, 3.86, -.16, .0, "Metal_Dark"); [bar(k, P, u(X, a) + .05, u(X, b) - .05, z, z + .06, -.2, .0, "Metal_Dark") for z in (3.16, 3.82)]; [k.box((.03, .05, .05), (X + .17, a + .4 + .55 * i, z), "Metal_Dark", bevel=.012) for i in range(16) for z in (3.3, 3.72)]; letters(k, "BAR COMETA", .36, (X + .16, m, 3.33), 0, "channel", "Neon_Cyan", mat=T, depth=.05, sw=.06, r=.015, gap=.24)
    [bar(k, P, p, q, .02, .55, -.03, .05, "Metal_Dark") for p, q in ((c0 - 3.95, c0 - 1.35), (c0 + .75, c0 + 3.95))]
    for s in (-3.9, -.35, 1.0 + .0, 3.95): k.tube([(X + .1, m + s, 3.88), (X + .55, m + s, 4.15), (X + .75, m + s, 3.98)], .016, "Metal_Dark", 6); k.lathe([(0, .13), (.12, .055), (.155, 0), (.16, 0), (.13, .06), (.03, .14), (0, .15)], (X + .76, m + s, 3.84), "Metal_Dark", 14); k.cyl(.05, .05, (X + .76, m + s, 3.83), "Lamp_Warm", 10)
    # blade sign with the comet
    by = b - 1.0; k.box((1.25, .22, 3.3), (X + .95, by, 6.0), "Metal_Dark", bevel=.05); [k.box((.35, .07, .07), (X + .18, by, z), "Metal_Dark") for z in (4.8, 7.2)]
    for s in (-1, 1):
        [letters(k, c, .72, (X + .95, by + s * .11, 6.25 - .92 * i), 90 * s, "channel", "Neon_Orange", mat=T, depth=.05, sw=.12, r=.018) for i, c in enumerate("BAR")]; yy = by + s * .16; k.tube([(X + .38, yy, 4.42), (X + 1.52, yy, 4.42), (X + 1.52, yy, 7.58), (X + .38, yy, 7.58)], .015, "Neon_Cyan", 6, True)
    for s in (-1, 1): S = star(0, 0, .42); k.tube([(X + 1.35 + p, by + s * .06, 8.1 + q) for p, q in S], .02, "Neon_Cyan", 6, True); [k.tube([(X + 1.05 - .02 * i, by + s * .06, 7.95 + .14 * i - .1), (X + .4 - .2 * abs(i - 1), by + s * .06, 7.8 + .12 * i), (X - .35 - .3 * (1 - abs(i - 1)), by + s * .06, 8.05 + .22 * i)], .018, ("Neon_Orange", "Neon_Pink", "Neon_Orange")[i], 6) for i in range(3)]
    k.tube([(X + .9, by, 7.6), (X + .9, by, 8.3)], .03, "Metal_Dark", 6); k.tube([(X + 1.35, by, 7.6), (X + 1.35, by, 7.95)], .025, "Metal_Dark", 6)
    barroom(k, a + .35, b - .35, .8, X - .32, 3.6, BR, TT, TT, "Metal_Dark", "Metal_Dark", "Neon_Cyan", 51); k.point("counter_3", 3.0, m, .02, 180); k.point("door_3", X + .5, m - .35, 0, 0); mat_(k, X + .6, m - .35, 0, 0, 1.4, .8); [k.box((.05, 1.3, .9), (.84, m + s * 2.6, 2.95), "Metal_Dark", bevel=.01) or k.box((.012, 1.2, .8), (.872, m + s * 2.6, 2.95), "Trim_Aqua") for s in ()]
    for s, d in ((-1, 0), (1, 0)):                                                         # standing tables made of cable drums
        y = m + s * 2.7; k.cyl(.36, .05, (6.0, y, 0), TT, 22); k.cyl(.2, 1.0, (6.0, y, .05), TT, 18); k.cyl(.4, .05, (6.0, y, 1.02), TT, 24); [k.lathe([(0, 0), (.03, 0), (.036, .13), (.03, .13), (.027, .02), (0, .02)], (6.0 + .16 * cos(t), y + .16 * sin(t), 1.07), T, 9) for t in (20, 160, 280)]
        for t in (90, 270): n += 1; stool(k, 6.0, y + .72 * sin(t), 0, TT, "Metal_Dark"); k.point(f"seat_{n}", 6.0, y + .72 * sin(t), .77, t + 180)
    number(k, "318", .2, (X + .015, m - 1.2, 2.62), 0, T); number(k, "316", .2, (5.02, -4.22, 2.55), 0, "Trim_Aqua"); number(k, "314", .2, (4.62, -4.98 - .1, 2.2), 0, T)
    # side wall of the cheaper kind between the volumes, back wall, roofs
    P1 = Path([(Yb, -4.75), (Yb, -13.8)]); R1 = [(-5.3, -13.8), (4.6, -13.8), (4.6, -4.7), (-5.3, -4.7)]
    tin(k, (-5.5, 6.82), (4.95, 7.3), -13.95, -4.7, wave=.2, h=.04); k.box((.05, 9.2, .2), (4.95, -9.32, 7.16), TT); k.add([(Yb, -13.8, 6.7), (4.6, -13.8, 6.99), (4.6, -13.8, 7.2), (Yb, -13.8, 6.75)], [(0, 1, 2, 3)], WB); k.add([(4.61, -13.8, 6.95), (4.61, -4.75, 6.95), (4.61, -4.75, 7.22), (4.61, -13.8, 7.22)], [(0, 1, 2, 3)], WB)
    [k.box((.06, .26, .36), (Yb, y, 6.86), WB) for y in (-13.69, -4.86)]; k.box((.12, 9.1, .3), (Yb + .07, -9.27, 6.8), "StuccoOld_Cream")
    BK = Path([(Yb, 13.8), (Yb, -13.8)]); w = BK.u; ops = []
    for i, y in enumerate((-7.4, -12.6, -2.6, 2.4, 7.0, 11.6)): c = w(Yb, y); ops += [(c - .5, c + .5, 3.75, 5.85, door(1, T, (TT, "Trim_Aqua", "Metal_Dark")[i // 2], y=.08, style="panel", pull=CR)) if i % 2 == 0 else (c - .65, c + .65, 4.6, 5.85, win(2, 2, ac=(i == 3))), (c + 1.0, c + 1.9, 4.7, 5.8, jalousie()) if i != 1 else (c - 1.95, c - 1.05, 4.7, 5.8, jalousie())]
    for i, y in enumerate((-6.4, .4, 9.4)): c = w(Yb, y); ops += [(c - .5, c + .5, .05, 2.2, door(1, "Metal_Dark", "Metal_Grey", y=.08, style="service", pull=None)), (c + 1.5, c + 2.7, 1.6, 2.4, grille() if i % 2 else jalousie())]
    wall(k, BK, 0, 6.72, "StuccoOld_Cream", ops, .25); wall(k, Path([(Yb, 4.7), (Yb, -4.7)]), 6.72, 7.9, "StuccoOld_Cream", (), .2); wall(k, Path([(Yb, 13.8), (Yb, 4.7)]), 6.72, 8.1, BR, (), .2)
    k.box((1.35, 22.7, .14), (Yb - .68, 2.25, 3.62), "Concrete_Wall", bevel=.02); k.railing([(Yb - .08, 13.5, 3.69), (Yb - 1.28, 13.5, 3.69), (Yb - 1.28, -9.05, 3.69)], 1.0, "Metal_Dark"); [k.cyl(.05, 3.55, (Yb - 1.22, y, 0), "Metal_Dark", 10) for y in (13.4, 8.9, 4.4, -.1, -4.6, -8.9)]; ns = 17
    y0, y1 = -9.1, -13.5; [k.box((1.05, .29, .045), (Yb - .7, y0 + (y1 - y0) * (i + .5) / ns, 3.62 - 3.6 * (i + 1) / ns), "Metal_Dark") for i in range(ns - 1)]                   # stairs down to the yard
    for q in (.17, 1.23): k.sweep([(-.025, -.13), (.025, -.13), (.025, .13), (-.025, .13)], [(Yb - q, y0, 3.55), (Yb - q, y1, .1)], "Metal_Dark")
    k.railing([(Yb - 1.28, y0, 3.65), (Yb - 1.28, y1, .15)], 1.0, "Metal_Dark", "horizontal")
    washing(k, (Yb - 1.2, 8.3, 5.6), (Yb - 1.2, 3.5, 5.6), (T, SP, WB, "Trim_Aqua"), 0, 9); [k.cyl(.02, 1.0, (Yb - 1.2, y, 4.65), "Metal_Dark", 6) for y in (8.35, 3.45)]; [pot(k, Yb - 1.0, y, 3.69, .15, .26, SP, "agave" if i else "bush", .7) for i, y in enumerate((12.6, .9, -4.2))]; meters(k, BK, w(Yb, -5.2), 1.0, 4, 3.5); [bulkhead(k, *BK.at(w(Yb, y)), 2.5, 180) for y in (-6.4, .4, 9.4)]; [bulkhead(k, *BK.at(w(Yb, y)), 6.1, 180) for y in (-7.4, -2.6, 7.0)]
    [downpipe(k, BK, w(Yb, y), .1, 6.6, "Metal_Grey", .05) for y in (13.5, 4.7, -4.6)]; [ac(k, Yb - .75, y, 0, 180, .8) for y in (4.0, 5.2)]; hang(k, (Yb - .05, 13.6, 6.5), (Yb - .05, -13.6, 6.3), .3); k.prop("dumpster", (Yb - .8, 7.6, 0), 180); [k.box((.4, .5, .3), (Yb - .6 + .1 * (i % 2), -3.0 + .55 * (i % 3), .15 + .31 * (i // 3)), (TT, "Trim_Aqua", WB)[i % 3], bevel=.015, yaw=5 * i) for i in range(5)]
    duct(k, [(Yb - .3, 11.9, 1.2), (Yb - .3, 11.9, 9.1), (Yb + .8, 11.9, 9.1)], .4, .34)
    k.prop("bin_wheelie_green", (Yb - .75, 6.2, 0), 180); k.prop("chalk_sign", (6.3, 5.3, 0), 15); k.prop("bike_pink", (6.2, 13.2, 0), 100)
    ac(k, -1.0, -1.6, 7.92); ac(k, -1.0, 1.6, 7.92); ac(k, -.6, 9.0, 7.92); ac(k, -2.2, 9.0, 7.92); mushroom(k, 2.0, 10.6, 7.92, .45); mushroom(k, 2.4, -2.2, 7.92); [vent(k, x, y, 7.92) for x, y in ((-3.6, 2.4), (1.2, 7.4))]; vent(k, .6, -8.0, 6.95, .8); tank(k, -3.4, 6.6, 7.92, .75, 1.3, .7); antenna(k, -4.2, -3.2, 7.92, 3.0, 20); dish(k, -4.2, 12.4, 7.92, 190); antenna(k, -3.8, 11.0, 7.92, 2.4, -30); hang(k, (-4.2, -3.2, 10.6), (-3.8, 11.0, 10.2), .5)
    k.light("point", (5.8, -9.27, 2.9), 800, "ffc890", 7); k.light("point", (5.6, 0, 3.0), 900, "ffd9e0", 7); k.light("point", (6.2, 9.27, 3.3), 800, "ffd0a0", 7); k.light("point", (2.8, -9.27, 2.8), 700, "ffb870", 6, night=False); k.light("point", (2.6, 9.27, 2.8), 700, "ffb870", 6, night=False); k.light("point", (6.8, -1, 5.0), 600, "ff6fb8", 7)


PICS = dict(shots=("front", "left", "street", "crab", "ola", "cometa", "back"), night=("front", "street"), extra=dict(crab=((11.5, -11.8, 1.65), (4, -8.6, 3.4), 22), ola=((11.0, 2.6, 1.65), (4, -.4, 2.8), 22), cometa=((11.5, 6.6, 1.65), (4.4, 9.8, 3.6), 22), back=((-19, -17, 9), (-3, -1, 3), 28)))
