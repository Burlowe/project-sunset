"""The Coralline, 24 x 22 m, 3 floors: strict symmetry. A stepped centre with three tall fins, wings with windows round the square corners under continuous eyebrows, coral relief panels, two raised porches with a central stair."""
from lib import *

A, W, T, FL, GD = "Stucco_Coral", "Stucco_White", "Trim_White", "Terrazzo_Pink", "Trim_Brass"


def fan(k, x, y, z, w, h, mat, back=None, n=7):
    """Coral fan relief; a tall narrow panel gets several fans one above the other, like scales."""
    if back: k.box((.05, w, h), (x, y, z + h / 2), back, bevel=.012)
    R = min(w * .48, h * .94); m = max(1, int(h / (R * 1.02))); e = h / m
    for q in range(m):
        z0 = z + e * q + (e - R) * .5
        for i in range(n): t = 180 * (i + .5) / n; k.tube([(x + .03, y + R * .16 * cos(t), z0 + R * .16 * sin(t)), (x + .05, y + R * .55 * cos(t), z0 + R * .55 * sin(t)), (x + .035, y + R * .93 * cos(t), z0 + R * .93 * sin(t))], max(.014, R * .035), mat, 5)
        for f in (.16, .58, .97): k.tube([(x + .035, y + R * f * cos(t), z0 + R * f * sin(t)) for t in range(0, 181, 12)], max(.012, R * (.05 if f > .9 else .03)), mat, 5)
        k.tube([(x + .035, y - R, z0), (x + .035, y + R, z0)], max(.012, R * .035), mat, 5)


def build(k):
    k.swap = {"Trim_Chrome": GD}
    F = [.45, 4.45, 7.6]; RF = 10.75; X = 7.6; ops = []
    B = Path([(-9.6, -11.6), (X, -11.6), (X, 11.6), (-9.6, 11.6)], True); u = B.u
    for z in F[1:]:
        for s in (-1, 1):
            c = u(X, s * 11.6); a, b = (c - 3.0, c + 7.0) if s < 0 else (c - 7.0, c + 3.0)                              # window band round the corner
            ops.append((c - 2.5, c - .36, z + .85, z + 2.35, win(2, 3, y=.16))); ops.append((c + .36, c + 2.5, z + .85, z + 2.35, win(2, 3, y=.16))); e = -s * 5.75; q = u(X, -e); ops.append((q - 1.15, q + 1.15, z + .85, z + 2.35, win(3, 3, y=.16)))
            for i, x in enumerate((1.6, -1.6, -4.8, -8.0)): p = u(x, s * 11.6); ops.append((p - .65, p + .65, z + .85, z + 2.3, (win(2, 3, ac=(i, s, z) in ((1, -1, F[2]), (2, 1, F[1]))) if i < 3 else jalousie())))
        for i, y in enumerate((-9.6, -6.0, -2.6, 2.6, 6.0, 9.6)): p = u(-9.6, y); ops.append((p - .65, p + .65, z + .95, z + 2.3, jalousie() if i in (1, 4) else win(2, 2, ac=(i == 0 and z == F[2]))) if i not in (2, 3) else (p - .8, p + .8, z + .05, z + 2.35, win(2, 4, sill=0)))
    wall(k, B, 4.1, RF, A, ops, .32); parapet(k, B, RF, 11.6, A, T, .25, .08, .11, "Roof_Gravel", RF + .02)
    for n, z in enumerate(F[1:]):
        for s in (-1, 1):
            c = u(X, s * 11.6); a, b = (c - 2.9, u(X, -4.2)) if s < 0 else (u(X, 4.2), c + 2.9); slab(k, brow_poly(B, a, b, .8, .02, .35), z + 2.46, z + 2.6, T, .03); edge(k, B, a, b, z + 2.53, .83, "Neon_Orange" if n else "Neon_Pink", .35); band(k, B, z + .62, .12, .07, T, a + .1, b - .1); band(k, B, z + 2.36, .1, .04, T, a + .2, b - .2)
            bar(k, B, c - .3, c + .3, z + .8, z + 2.4, -.04, .0, T)
            for x in (1.6, -1.6, -4.8, -8.0): p = u(x, s * 11.6); brow(k, B, p - .8, p + .8, z + 2.42, .4, .09)
            q = 7.9 * s; [k.box((.06, .1, 1.5), (X + .02, q + d, z + 1.6), T, bevel=.02) for d in (-.42, .42)]; fan(k, X + .02, q, z + .9, .7, 1.4, W, None, 5)
    band(k, B, 4.0, .28, .07, T, 0, u(X - .2, -11.6)); band(k, B, 4.0, .28, .07, T, u(X - .2, 11.6), B.L); stripes(k, B, 10.75, 3, .2, .09, .05, T, u(1, -11.6), u(X, -3.9)); stripes(k, B, 10.75, 3, .2, .09, .05, T, u(X, 3.9), u(1, 11.6))
    # ---- stepped centre
    for w, x, h, m in ((7.6, 8.05, 12.2, W), (5.8, 8.45, 12.95, A), (4.0, 8.85, 13.7, W)): k.prism([(4.2, -w / 2), (x, -w / 2), (x, w / 2), (4.2, w / 2)], 4.1, h, m, bevel=.03); k.box((x - 4.2 + .16, w + .16, .13), ((x + 4.2) / 2, 0, h + .05), T, bevel=.035)
    for y, h in ((-1.15, 14.5), (0, 15.4), (1.15, 14.5)):                          # the three fins
        k.prism(rounded_rect(6.4, 10.25, y - .17, y + .17, .16, 6, "ad"), 4.3, h, T, bevel=.05); k.prism(rounded_rect(8.0, 10.42, y - .06, y + .06, .055, 4, "ad"), 4.3, h - .35, A, bevel=.03); [k.tube([(10.1, y + s * .2, 4.7), (10.1, y + s * .2, h - .3)] + ([(7.2, y + s * .2, h - .3)] if abs(y) < .1 else []), .02, "Neon_Pink" if abs(y) < .1 else "Neon_Orange", 6) for s in (-1, 1)]
        [k.box((.5, .52, .07), (10.0, y, h - .6 - .16 * i), T, bevel=.025) for i in range(3)]
    for s in (-1, 1):                                                              # tall stair windows and relief panels between the fins
        for z0, z1 in ((5.1, 6.9), (8.1, 9.9)): k.box((.1, .66, z1 - z0 + .16), (8.87, s * .58, (z0 + z1) / 2), T, bevel=.02); k.quad((8.93, s * .58 - .27, z0), (8.93, s * .58 + .27, z0), (8.93, s * .58 + .27, z1), (8.93, s * .58 - .27, z1), "Glass_Window"); [k.box((.05, .56, .03), (8.94, s * .58, z0 + (z1 - z0) * i / 6), T) for i in range(1, 6)]
        for z in (7.05, 10.2): fan(k, 8.87, s * .58, z, .66, .9, A, W, 5)
        fan(k, 8.47, s * 2.45, 11.0, .72, 1.5, W, None, 5); fan(k, 8.07, s * 3.35, 10.7, .72, 1.2, A, None, 5); [k.box((.07, .07, 5.6), (8.47, s * (2.45 + d), 7.6), T, bevel=.02) for d in (-.22, 0, .22)]; [sconce(k, 8.06, s * 3.35, z, 0, GD, s=1.2) for z in (6.3,)]
    # ---- ground floor, porches, stairs
    G = Path([(-9.6, -11.4), (6.4, -11.4), (6.4, 11.4), (-9.6, 11.4)], True); g = G.u; ops = [(g(6.4, -1.5), g(6.4, 1.5), F[0], 3.5, door(2, T, GD, y=.2, transom=.75, side=.45, pull=GD))]
    for s in (-1, 1):
        for y in (3.9, 7.0, 10.0): c = g(6.4, s * y); ops.append((c - 1.15, c + 1.15, F[0], 3.35, shop(2, .35, T, basemat=A, transom=.6)))
        for i, x in enumerate((3.4, -.2, -3.6)): c = g(x, s * 11.4); ops.append((c - .7, c + .7, 1.3, 2.9, win(2, 3)))
        c = g(-7.2, s * 11.4); ops.append((c - .55, c + .55, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)) if s > 0 else (c - .8, c + .8, 2.0, 2.9, grille()))
    c = g(-9.6, 7.0); ops += [(c - 1.4, c + 1.4, .05, 2.9, shutter())]; c = g(-9.6, 2.4); ops += [(c - .5, c + .5, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)), (c + 2.2, c + 3.6, 1.6, 2.6, jalousie()), (c + 5.4, c + 6.8, 1.6, 2.6, jalousie()), (c + 9.4, c + 10.6, .4, 2.0, grille())]
    wall(k, G, 0, 4.15, W, ops, .3, inner=W); under(k, B, 4.1, W); band(k, G, 0, .55, .05, A, 0, g(6.4, -11.4)); band(k, G, 0, .55, .05, A, g(6.4, 11.4), g(-6.6, 11.4)); band(k, G, 0, .55, .05, A, g(-7.9, 11.4), g(-9.6, 8.5)); band(k, G, 0, .55, .05, A, g(-9.6, 5.5), g(-9.6, 3.0)); band(k, G, 0, .55, .05, A, g(-9.6, 1.8), G.L)
    slab(k, [(6.2, -11.5), (10.8, -11.5), (10.8, 11.5), (6.2, 11.5)], 0, F[0], FL, .03); [slab(k, rnd([(10.6, -2.1 - .35 * i), (11.0 + .36 * i, -2.1 - .35 * i, .3), (11.0 + .36 * i, 2.1 + .35 * i, .3), (10.6, 2.1 + .35 * i)]), 0, F[0] - .15 - .15 * i, FL, .025) for i in range(2)]
    DK = rnd([(6.3, -11.75), (10.95, -11.75, .5), (10.95, -2.4), (11.7, -2.4, .9), (11.7, 2.4, .9), (10.95, 2.4), (10.95, 11.75, .5), (6.3, 11.75)]); slab(k, DK, 3.75, 4.3, T, .05, under=W, top=FL); E = Path(rnd([(6.3, -11.75), (10.95, -11.75, .5), (10.95, -2.4), (11.7, -2.4, .9), (11.7, 2.4, .9), (10.95, 2.4), (10.95, 11.75, .5), (6.3, 11.75)], False)); band(k, E, 3.93, .18, .035, A); [k.tube([(*p, z) for p in E.sub(.02, E.L - .02, -.035)], .02, "Neon_Pink", 6) for z in (3.84, 4.2)]
    bulbs(k, [(*p, 3.75) for p in E.sub(.3, E.L - .3, .2)], .32, .033, "Lamp_Warm", None, (0, 0, -1))
    for s in (-1, 1):
        P = [(10.75, s * 11.55, 4.3), (10.75, s * 3.0, 4.3)]; deco_rail(k, P if s < 0 else P[::-1], .95, T, 1.25, "circle"); deco_rail(k, [(8.2, s * 3.0, 4.3), (10.75, s * 3.0, 4.3)], .95, T, 1.25, "circle"); deco_rail(k, [(7.7, s * 11.55, 4.3), (10.75, s * 11.55, 4.3)], .95, T, 1.25, "circle")
        for y in (2.35, 5.4, 8.45, 11.25): k.prism(rnd([(10.15, s * y - .19, .06), (10.55, s * y - .19, .06), (10.55, s * y + .19, .06), (10.15, s * y + .19, .06)]), F[0], 3.75, W); [k.box((.5, .48, .06), (10.35, s * y, z), T, bevel=.02) for z in (3.3, 3.45, 3.6)]; k.box((.52, .5, .22), (10.35, s * y, F[0] + .11), A, bevel=.03); [k.box((.02, .05, 2.3), (10.56, s * y + d, 2.0), A) for d in (-.08, .08)]
        for a, b in ((2.6, 5.15), (5.65, 8.2), (8.7, 11.0)): balustrade(k, [(10.36, s * a, F[0]), (10.36, s * b, F[0])], .8, W)
        balustrade(k, [(7.2, s * 11.25, F[0]), (10.1, s * 11.25, F[0])], .8, W)
        for i, (x, y) in enumerate(((8.4, 4.4), (8.3, 7.3), (8.4, 10.0))):
            table(k, x, y * s, F[0], .4, T, GD, seed=i + 3)
            for j, a in enumerate((60, 180 + 60)): Q = (x + .8 * cos(a), y * s + .8 * sin(a)); chair(k, *Q, F[0], a + 180, GD, A, "bent"); k.point(f"seat_{(1 if s > 0 else 7) + 2 * i + j}", *Q, F[0] + .47, a + 180)
            pendant(k, 8.5, y * s - .4, 3.75, .3, .17, GD, "Lamp_Warm")
        pot(k, 6.95, s * 2.0, F[0], .3, .7, A, "palm", 1.15); [sconce(k, 6.42, s * y, 2.5, 0, GD) for y in (2.2, 5.45, 8.5)]; pot(k, 11.05, s * 2.95, 0, .3, .62, A, "agave", 1.25)
        with k.at((11.72, s * 1.55, 4.02)): k.box((.02, .5, .3), (0, 0, 0), GD, bevel=.005)
    letters(k, "THE CORALLINE", .62, (11.52, 0, 4.42), kind="channel", neon="Neon_Pink", mat=A, depth=.12, gap=.19, wide=.86) ; k.tube([(11.5, -3.6, 4.36), (11.5, 3.6, 4.36)], .025, T, 6); [k.tube([(11.5, y, 4.3), (11.5, y, 5.0), (10.3, y * .9, 4.35)], .016, T, 6) for y in np.linspace(-3.4, 3.4, 5)]
    mat_(k, 7.4, 0, F[0], 0, 2.4, 1.2); number(k, "240", .28, (6.4 - .2 + .035, 0, 2.98), 0, GD); menuboard(k, 9.7, 2.1, F[0], 0); k.point("door", 7.0, 0, F[0], 0); k.point("terrace", 9.4, 5.8, F[0], 0)
    # lobby
    room(k, 1.2, 6.12, -11.2, 11.2, F[0], 3.7, FL, W, W, "X"); [k.box((4.9, .1, 3.7 - F[0]), (3.6, y, (3.7 + F[0]) / 2), A) for y in (-5.7, 5.7)]
    k.box((.7, 3.0, 1.1), (2.6, 0, F[0] + .55), W, bevel=.04); [fan(k, 2.96, y, F[0] + .1, .8, .85, GD, None, 5) for y in (-.95, 0, .95)]; k.box((.86, 3.2, .06), (2.6, 0, F[0] + 1.13), GD, bevel=.015); fan(k, 1.25, 0, 1.9, 2.6, 1.5, A, None, 11); [lampstand(k, 2.6, y, F[0] + 1.16, .5, GD, "Lamp_Warm", .13) for y in (-1.2, 1.2)]; pendant(k, 4.6, 0, 3.7, .35, .5, GD, "Lamp_Warm", "tier")
    for s in (-1, 1):
        sofa(k, 1.9, s * 3.9, F[0], 0, 2.2, A, GD); table(k, 3.2, s * 3.9, F[0], .4, T, GD); lampstand(k, 1.7, s * 2.4, F[0], 1.6, GD, "Lamp_Warm")
        for y in (6.9, 9.7): table(k, 4.4, s * y, F[0], .42, T, GD, seed=int(y)); [chair(k, 4.4 + .74 * cos(a), s * y + .74 * sin(a), F[0], a + 180, GD, A, "bent") for a in (0, 90, 180, 270)]; pendant(k, 4.4, s * y, 3.7, .7, .24, GD, "Lamp_Warm", "bell")
        k.box((.04, 3.6, 1.1), (1.24, s * 8.3, 2.3), GD, bevel=.01); fan(k, 1.28, s * 8.3, 1.8, 3.0, 1.05, W, None, 11)
    # ---- back, sides, roof
    k.prop("vine_bougainvillea", (5.0, 11.62, 0), 90, 1.15); k.prop("vine_bougainvillea", (-5.4, 11.62, 0), 90); k.prop("bin_wheelie_green", (-10.2, 5.9, 0), 180)
    for z in F[1:]:                                                                          # open galleries on the yard side
        slab(k, [(-9.5, -4.7), (-10.85, -4.7), (-10.85, 4.7), (-9.5, 4.7)], z - .2, z + .02, T, .03); deco_rail(k, [(-10.78, 4.62, z + .02), (-10.78, -4.62, z + .02)], .95, T, 1.3, "circle"); [k.railing([(-9.62, s * 4.62, z + .02), (-10.78, s * 4.62, z + .02)], .95, T) for s in (-1, 1)]; [chair(k, -10.2, y, z + .02, 180, T, None, "bent") for y in (-1.0, 1.1)]; pot(k, -10.45, 3.9, z + .02, .18, .32, A, "agave", .8)
    for y in (-4.5, 0, 4.5): k.cyl(.07, 10.4, (-10.7, y, 0), T, 14); k.box((.3, .3, .12), (-10.7, y, .06), W, bevel=.02)
    slab(k, [(-9.5, -4.9), (-11.0, -4.9), (-11.0, 4.9), (-9.5, 4.9)], 10.3, 10.44, T, .03); washing(k, (-10.6, -4.4, F[2] + 1.9), (-10.6, -.2, F[2] + 1.9), (T, A), 0, 3)
    [downpipe(k, B, u(*p), .1, 10.5) for p in ((-9.6, 11.2), (-9.6, -11.2), (-9.0, 11.6), (-9.1, -11.6))]; meters(k, G, g(-9.6, -10.6), 1.0, 2, 4.0); [bulkhead(k, *G.at(g(*q)), 2.55, G.yaw(g(*q))) for q in ((-9.6, 2.4), (-9.6, 7.0), (-7.2, 11.4), (-7.2, -11.4))]
    duct(k, [(-9.95, -7.6, 1.2), (-9.95, -7.6, 11.9), (-8.6, -7.6, 11.9)], .5, .4); [k.box((.3, .56, .035), (-9.8, -7.6, z), "Metal_Dark") for z in (3.4, 6.6, 9.8)]; [ac(k, -10.2, y, 0, 180, .9) for y in (-1.4, -2.7)]; hang(k, (-9.64, 10.8, 3.9), (-9.64, .4, 3.8), .2); hang(k, (-9.64, .4, 3.8), (-9.64, -10.5, 3.9), .2); k.prop("dumpster", (-10.2, 4.7, 0), 180); [k.box((.42, .6, .28), (-10.1, 9.5, .14 + .29 * i), "Metal_Grey", bevel=.01, yaw=7 * i) for i in range(3)]
    stairhouse(k, -4.6, 0, RF, 3.4, 3.8, 2.6, 180, W, T); [ac(k, -1.0, y, RF) for y in (5.0, 6.4, -5.0, -6.4)]; duct(k, [(-1.0, 7.2, RF + .5), (-1.0, 9.6, RF + .5), (-5.6, 9.6, RF + .5)], .5, .38, feet=.3); [mushroom(k, 3.4, y, RF) for y in (-8.6, 8.6)]; [vent(k, x, y, RF) for x, y in ((-7.6, 6.4), (-7.8, -8.4), (1.6, -9.6), (2.4, 5.2))]; dish(k, -8.4, -4.6, RF, 180); antenna(k, -8.6, 4.2, RF, 3.0, -15); tank(k, -5.2, -7.0, RF, .85, 1.5, 1.0); flag(k, 5.4, 0, 13.8, 4.6, (T, A), (1.5, .9), 215)
    k.light("point", (8.6, 6.0, 3.3), 1000, "ffd9a0", 8); k.light("point", (8.6, -6.0, 3.3), 1000, "ffd9a0", 8); k.light("spot", (8.6, 0, 3.65), 1200, "ffe2b0", 7, 65); k.light("point", (4.4, 0, 3.0), 1300, "ffcf90", 8, night=False); k.light("point", (10.9, 0, 8.4), 900, "ff7a80", 9)


PICS = dict(shots=("front", "left", "street", "back", "door", "axis"), night=("axis", "street"), extra=dict(axis=((36, 5.5, 2.2), (0, 0, 7.4), 34)))
