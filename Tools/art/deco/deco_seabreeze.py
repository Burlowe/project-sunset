"""Seabreeze, 22 x 24 m, 4 floors, butter yellow: pure streamline. Both front corners are quarter rounds, ribbon windows run around them, a recessed middle with stacked balconies, a thin fin with the name on one side, a glass ground floor behind round columns, a sun roof with a pergola."""
from lib import *

A, W, T, FL = "Stucco_Butter", "Stucco_White", "Trim_White", "Terrazzo_White"


def build(k):
    k.swap = {"Deco_GlassBlock": "Glass_Window", "Neon_White": "Lamp_Warm"}
    F = [.15, 4.35, 7.5, 10.65]; RF = 13.8; X = 9.4; Y = 10.6; r = 4.6; ops = []
    B = Path(rnd([(-10.4, -Y), (X, -Y, r), (X, -2.3), (X - 1.5, -2.3), (X - 1.5, 2.3), (X, 2.3), (X, Y, r), (-10.4, Y)], step=6), True); u = B.u
    for n, z in enumerate(F[1:]):
        for s in (-1, 1):
            a, b = (u(2.6, -Y), u(X, -2.75)) if s < 0 else (u(X, 2.75), u(2.6, Y)); ops.append((a, b, z + .85, z + 2.3, win(12, 2, y=.18, thin=.03)))
            for i, x in enumerate((.6, -2.6, -5.8, -8.8)): c = u(x, s * Y); ops.append((c - .6, c + .6, z + .85, z + 2.3, jalousie() if i in (1, 3) else win(2, 2, ac=(i + n + s) % 4 == 0)))
        c = u(X - 1.5, 0); ops.append((c - 1.75, c + 1.75, z + .04, z + 2.45, win(4, 3, y=.16, sill=0)))
        for i, y in enumerate((-8.4, -4.6, 4.6, 8.4)): c = u(-10.4, y); ops.append((c - .7, c + .7, z + .95, z + 2.3, win(2, 2, ac=(i + n) % 4 == 1)))
        c = u(-10.4, 0); ops.append((c - .5, c + .5, z + .9, z + 2.5, blocks()))
    wall(k, B, 3.95, RF, A, ops, .32); parapet(k, B, RF, 14.75, A, T, .25, .08, .11, "Roof_Gravel", RF + .02)
    BOW = lambda d: [(X - 2.0 + (3.08 - d) * cos(a), (3.08 - d) * sin(a)) for a in np.linspace(-47.4, 47.4, 15)]                          # curved front of the balconies
    for n, z in enumerate(F[1:]):
        for s in (-1, 1):
            a, b = (u(2.0, -Y), u(X, -2.3) - .02) if s < 0 else (u(X, 2.3) + .02, u(2.0, Y)); slab(k, brow_poly(B, a, b, .7, .02, .32), z + 2.42, z + 2.55, T, .03); s and band(k, B, z + .64, .13, .07, T, a, b); n == 2 and edge(k, B, a, b, z + 2.485, .73, "Neon_Yellow", .32); n == 0 and edge(k, B, a, b, z + 2.485, .73, "Neon_Cyan", .32)
            stripes(k, B, z + .1, 2, .2, .08, .045, T, a + .1, b - .1) if n else None
            for x in (.6, -2.6, -5.8, -8.8): c = u(x, s * Y); brow(k, B, c - .75, c + .75, z + 2.4, .38, .09)
        # rounded balconies in the recess
        Q = [(X - 1.6, -2.28)] + BOW(0) + [(X - 1.6, 2.28)]; slab(k, Q, z - .2, z + .02, T, .04); E = Path(BOW(.07)); wall(k, E, z + .02, z + .42, A, (), .1); pipe_rail(k, [(*p, z + .42) for p in E.sub(0, E.L, .05)], .62, T, 2); n < 2 and k.tube([(*p, z - .09) for p in E.sub(0, E.L, -.13)], .02, "Neon_Cyan", 6)
        chair(k, X - .3, -1.0, z + .02, 15, T, None, "bent"); chair(k, X - .3, 1.0, z + .02, -15, T, None, "bent"); pot(k, X - .9, 1.9, z + .02, .17, .32, W, "agave", .8)
    slab(k, [(X - 1.6, -2.28)] + BOW(0) + [(X - 1.6, 2.28)], 13.35, 13.55, T, .04)
    stripes(k, B, 13.85, 3, .22, .09, .055, T, u(0, -Y), u(X, -2.3) - .05); stripes(k, B, 13.85, 3, .22, .09, .055, T, u(X, 2.3) + .05, u(0, Y))
    # ---- the fin with the name, left of the middle for a passer-by
    fy = -2.62; k.prism(rounded_rect(X - 1.2, X + 1.72, fy - .16, fy + .16, .15, 6, "ad"), 4.5, 17.3, T, bevel=.05, bottom=True); k.prism(rounded_rect(X - 1.6, X + 1.1, fy - .3, fy + .3, .12, 5, "ad"), 4.5, 16.2, W, bevel=.05, bottom=True); [k.box((3.1, .7, .07), (X + .1, fy, 15.3 + .16 * i), T, bevel=.025) for i in range(3)]
    for s in (-1, 1):
        k.tube([(X + 1.66, fy + s * .19, 4.8), (X + 1.66, fy + s * .19, 17.1), (X - 1.0, fy + s * .19, 17.1)], .02, "Neon_Cyan", 6)
    # letters stand in front of the fin on their own round-ended board
    bx = X + .55; [k.prism([(bx + p * 1.0, fy + s * .30 + q * .06) for p, q in ((-.52, 0), (.52, 0), (.52, s), (-.52, s))], 5.4, 14.9, A, bevel=.02, bottom=True) for s in (-1, 1)]
    for s in (-1, 1): [letters(k, c, .78, (bx, fy + s * .36, 13.95 - 1.0 * i), 90 * s, "channel", "Neon_White", mat=T, depth=.06, sw=.14, r=.02) for i, c in enumerate("SEABREEZE")]; k.tube([(bx - .46, fy + s * .39, 5.5), (bx + .46, fy + s * .39, 5.5), (bx + .46, fy + s * .39, 14.82), (bx - .46, fy + s * .39, 14.82)], .016, "Neon_Yellow", 6, True)
    flag(k, X - .6, fy, 17.3, 3.6, (T, A), (1.4, .85), 210)
    # ---- ground floor: glass round the corners, round columns in front
    gx, gy = 7.4, 8.9; G = Path(rnd([(-10.4, -10.3), (-3.4, -10.3), (-3.4, -gy), (gx, -gy, 3.6), (gx, gy, 3.6), (-3.4, gy), (-3.4, 10.3), (-10.4, 10.3)], step=6), True); g = G.u; ops = [(g(gx, -1.55), g(gx, 1.55), F[0], 3.3, door(2, T, "Trim_Chrome", y=.2, transom=.6, side=.45))]
    for s in (-1, 1):
        ops += [(g(gx, 2.1), g(2.4, gy), F[0], 3.2, shop(8, .3, T, basemat=A, transom=.5)), (g(1.9, gy), g(-2.8, gy), F[0], 3.2, shop(3, .3, T, basemat=A, transom=.5))] if s > 0 else [(g(2.4, -gy), g(gx, -2.1), F[0], 3.2, shop(8, .3, T, basemat=A, transom=.5)), (g(-2.8, -gy), g(1.9, -gy), F[0], 3.2, shop(3, .3, T, basemat=A, transom=.5))]
        c = g(-6.2, s * 10.3); ops.append((c - .7, c + .7, 1.2, 2.7, win(2, 2))); c = g(-9.0, s * 10.3); ops.append((c - .5, c + .5, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)) if s < 0 else (c - .6, c + .6, 1.7, 2.7, grille()))
    c = g(-10.4, 6.4); ops += [(c - 1.4, c + 1.4, .05, 2.9, shutter()), (c + 3.4, c + 4.4, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)), (c + 6.4, c + 7.8, 1.6, 2.6, jalousie()), (c + 10.0, c + 11.4, 1.6, 2.6, jalousie()), (c + 13.4, c + 14.6, .4, 2.2, grille())]
    wall(k, G, 0, 4.0, W, ops, .28, inner=W); under(k, B, 3.95, W); [band(k, G, 0, .45, .045, A, a, b) for a, b in ((0, g(-9.55, -10.3)), (g(-8.45, -10.3), g(-3.4, -10.3)), (g(-3.4, 10.3), g(-10.4, 7.8)), (g(-10.4, 5.0), g(-10.4, 3.1)), (g(-10.4, 1.9), G.L))]
    slab(k, rnd([(-3.3, -10.6), (11.2, -10.6, 5.2), (11.2, 10.6, 5.2), (-3.3, 10.6)], step=5), 0, F[0], FL, .025); DK = rnd([(-3.5, -10.75), (11.4, -10.75, 5.6), (11.4, 10.75, 5.6), (-3.5, 10.75)], step=5); slab(k, DK, 3.6, 4.2, T, .06, under=W, top=FL); E = Path(rnd([(-3.5, -10.75), (11.4, -10.75, 5.6), (11.4, 10.75, 5.6), (-3.5, 10.75)], False, 5))
    band(k, E, 3.82, .16, .04, A); [k.tube([(*p, z) for p in E.sub(.02, E.L - .02, -.035)], .02, "Neon_Cyan", 6) for z in (3.7, 4.09)]; pipe_rail(k, [(*p, 4.2) for p in E.sub(.1, E.L - .1, .3)], .95, T, 3)
    P = Path(rnd([(-2.4, -9.9), (10.4, -9.9, 4.7), (10.4, 9.9, 4.7), (-2.4, 9.9)], False, 5)); n = 0; H = P.L / 2
    for d in (-15.4, -11.6, -7.8, -5.0, -2.05, 2.05, 5.0, 7.8, 11.6, 15.4): p = P.at(H + d); k.lathe([(.27, 0), (.27, .08), (.2, .12), (.19, .4), (.19, 2.9), (.22, 2.95), (.22, 3.0), (.3, 3.2), (.42, 3.4), (.5, 3.45)], (p.x, p.y, F[0]), W, 30); k.cyl(.205, .5, (p.x, p.y, F[0] + .1), A, 30, caps=False); [k.lathe([(.19, 0), (.215, .02), (.19, .04)], (p.x, p.y, F[0] + z), T, 24) for z in (2.55, 2.65, 2.75)]
    bulbs(k, [(*p, 3.6) for p in E.sub(.4, E.L - .4, .25)], .36, .033, "Lamp_Warm", None, (0, 0, -1))
    for i, (d, m) in enumerate(((3.5, 1), (6.4, 1), (9.7, 1), (13.5, 1), (-3.5, 1), (-6.4, 1), (-9.7, 1), (-13.5, 1))):
        q = P.at(H + d, .75); ya = P.yaw(H + d); table(k, q.x, q.y, F[0], .39, T, "Metal_Dark", seed=i)
        for a in (ya + 90, ya - 90): n += 1; X1, Y1 = q.x + .78 * cos(a), q.y + .78 * sin(a); chair(k, X1, Y1, F[0], a + 180, T, A, "shell"); k.point(f"seat_{n}", X1, Y1, F[0] + .47, a + 180)
    for a, b in ((2.5, 4.6), (5.4, 7.4), (8.3, 11.2), (12.1, 15.0)):
        for s in (-1, 1): m = (a + b) / 2 * s; p, q = P.at(H + s * a if s > 0 else H + s * b, .0), P.at(H + s * b if s > 0 else H + s * a, .0); planter(k, tuple(p), tuple(q), .36, .5, A, T, "mix", int(a), F[0])
    mat_(k, 8.4, 0, F[0], 0, 2.4, 1.1); [pot(k, 7.9, s * 1.95, F[0], .28, .62, A, "palm", 1.1) for s in (-1, 1)]; number(k, "208", .26, (7.4 - .2 + .035, 0, 2.9), 0, "Wood_Dark"); menuboard(k, 9.5, 1.75, F[0], 0, "Metal_Dark"); [sconce(k, 7.42, s * 1.83, 2.4, 0, "Trim_Chrome", s=.9) for s in (-1, 1)]; k.point("door", 7.95, 0, F[0], 0); k.point("terrace", 9.2, 5.0, F[0], 0)
    letters(k, "Seabreeze", 1.05, (11.32, 5.1, 4.42), 0, "tube", "Neon_Yellow", T, "script", r=.026, stand=0); [k.tube([(11.29, 5.1 + s, 4.2), (11.29, 5.1 + s, 5.3)], .013, T, 6) for s in (-1.9, 0, 1.9)]; [k.tube([(11.29, 3.1, z), (11.29, 7.1, z)], .013, T, 6) for z in (4.5, 4.95)]
    # inside: lounge with a round bar on one side, lobby desk on the other
    k.quad((-3.2, -gy + .2, F[0]), (gx - .2, -gy + .2, F[0]), (gx - .2, gy - .2, F[0]), (-3.2, gy - .2, F[0]), FL); k.quad((-3.2, gy - .2, 3.55), (gx - .2, gy - .2, 3.55), (gx - .2, -gy + .2, 3.55), (-3.2, -gy + .2, 3.55), W); k.quad((-3.2, -gy, F[0]), (-3.2, gy, F[0]), (-3.2, gy, 3.6), (-3.2, -gy, 3.6), A)
    k.lathe([(1.5, 0), (1.5, 1.05), (1.62, 1.06), (1.62, 1.11), (1.1, 1.11), (1.1, 0)], (2.2, 5.2, F[0]), "Wood_Dark", 40); k.lathe([(1.64, 1.06), (1.65, 1.09), (1.64, 1.12), (1.05, 1.12)], (2.2, 5.2, F[0]), T, 40); k.cyl(.55, 3.4, (2.2, 5.2, F[0]), W, 26)
    for z in (1.3, 1.75, 2.2): k.lathe([(.56, 0), (.8, 0), (.8, .04), (.56, .04)], (2.2, 5.2, F[0] + z), "Wood_Dark", 30); [bottles(k, (2.2 + .68 * cos(a), 5.2 + .68 * sin(a)), (2.2 + .68 * cos(a + 1), 5.2 + .68 * sin(a + 1)), F[0] + z + .04, 1, (T, "Wood_Dark", A, "Lamp_Warm"), a) for a in range(0, 360, 24)]
    [stool(k, 2.2 + 2.0 * cos(a), 5.2 + 2.0 * sin(a), F[0], A, "Trim_Chrome") for a in range(-120, 121, 30)]; [pendant(k, 2.2 + 1.35 * cos(a), 5.2 + 1.35 * sin(a), 3.55, .55, .15, "Trim_Chrome", "Lamp_Warm") for a in range(-90, 91, 45)]
    k.box((.7, 3.2, 1.08), (.4, -.4, F[0] + .54), "Wood_Dark", bevel=.04); k.box((.84, 3.4, .06), (.4, -.4, F[0] + 1.1), T, bevel=.015); [k.box((.02, 3.0, .05), (.77, -.4, F[0] + .3 + .2 * i), "Trim_Chrome") for i in range(3)]; [k.tube([(-3.14, -.4 + 1.1 * cos(a), 2.3 + 1.1 * sin(a)), (-3.14, -.4 + .55 * cos(a), 2.3 + .55 * sin(a))], .03, T, 6) for a in range(0, 360, 20)]; k.cyl(.45, .06, (-3.14, -.4, 2.3), T, 30, axis="x")
    pendant(k, 4.2, 0, 3.55, .3, .5, "Trim_Chrome", "Lamp_Warm", "tier"); sofa(k, 1.5, -6.8, F[0], 0, 2.4, "Wood_Dark", "Trim_Chrome"); [chair(k, 4.0, y, F[0], 180 + 20 * (y + 6.4), "Trim_Chrome", A, "club") for y in (-7.4, -5.6)]; table(k, 2.8, -6.6, F[0], .45, T, "Trim_Chrome"); lampstand(k, 1.6, -5.2, F[0], 1.65, "Trim_Chrome", "Lamp_Warm"); pot(k, 5.9, -4.0, F[0], .26, .5, W, "palm", 1.0); pendant(k, 3.0, -6.6, 3.55, .4, .35, "Trim_Chrome", "Lamp_Warm", "tier")
    # ---- roof: pergola terrace at the front, plant at the back
    for y in (3.2, 6.0, 8.8): [k.box((.14, .14, 2.4), (x, y, RF + 1.2), T, bevel=.02) for x in (4.2, 7.6)]; k.box((4.6, .1, .22), (5.9, y, RF + 2.5), T, bevel=.02)
    [k.box((.06, 6.6, .16), (3.9 + .5 * i, 6.0, RF + 2.68), T, bevel=.015) for i in range(9)]; slab(k, [(3.2, 2.6), (8.6, 2.6), (8.6, 8.2), (7.4, 9.4), (3.2, 9.4)], RF + .02, RF + .1, FL, .02); [chair(k, 6.2, y, RF + .1, 0, T, A, "club") for y in (4.0, 5.4, 6.8)]; pot(k, 4.0, 9.0, RF + .1, .3, .6, A, "palm", 1.1)
    stairhouse(k, -3.6, 0, RF, 3.4, 4.0, 2.7, 0, A, T); [ac(k, -6.6, y, RF) for y in (-7.2, -5.8, -4.4)]; ac(k, -4.8, -7.2, RF, 90); duct(k, [(-6.6, -3.5, RF + .5), (-6.6, 1.2, RF + .5), (-9.0, 1.2, RF + .5)], .5, .38, feet=.3); [mushroom(k, 2.0, y, RF) for y in (-7.0, -3.6)]; [vent(k, x, y, RF) for x, y in ((-8.8, 5.6), (-2.2, 7.8), (4.8, -7.0))]; tank(k, -7.4, 7.6, RF, .9, 1.6, 1.1); dish(k, -9.4, -8.8, RF, 185); antenna(k, -9.4, 3.6, RF, 3.2, 25)
    # ---- back and sides
    k.prop("vine_bougainvillea", (-4.6, -10.32, 0), -90); k.prop("bin_wheelie_green", (-11.2, 4.4, 0), 180); k.prop("bin_wheelie_green", (-11.2, 3.5, 0), 186)
    ST = Path(arc(-10.05, 0, 1.85, 88, 272, 7.5)); sm = ST.L / 2; wall(k, ST, 0, 15.3, W, [(sm - .55, sm + .55, 1.2, 13.4, blocks("Deco_GlassBlock", .22)), (sm + 1.0, sm + 1.75, .05, 2.15, door(1, T, "Metal_Grey", y=.1, style="service", pull=None))], .25)                # round stair tower
    [bar(k, ST, 0, ST.L, z, z + .1, -.05, 0, A) for z in (3.9, 7.1, 10.3, 13.7, 13.95, 14.2)]; slab(k, arc(-10.05, 0, 2.02, 86, 274, 7.5), 15.25, 15.45, T, .04); [bar(k, ST, sm - .7, sm - .55, 1.1, 13.5, -.07, .0, T), bar(k, ST, sm + .55, sm + .7, 1.1, 13.5, -.07, .0, T)]
    [downpipe(k, B, u(*p), .1, 13.6) for p in ((-10.4, 10.2), (-10.4, -10.2), (-9.95, 10.6), (-9.95, -10.6))]; meters(k, G, g(-10.4, -9.4) , 1.0, 2, 3.9); [bulkhead(k, *G.at(g(*q)), 2.55, G.yaw(g(*q))) for q in ((-10.4, 6.4), (-10.4, 2.5), (-9.0, -10.3))]; ladder(k, -10.6, -2.9, 3.4, 14.8, 180, "Metal_Dark", True, .9)
    duct(k, [(-10.75, -7.6, 1.3), (-10.75, -7.6, 15.0), (-9.6, -7.6, 15.0)], .5, .4); [k.box((.3, .56, .035), (-10.58, -7.6, z), "Metal_Dark") for z in (3.4, 6.6, 9.8, 12.8)]; [ac(k, -11.3, y, 0, 180, .9) for y in (-3.6, -4.8)]; hang(k, (-10.45, 9.8, 3.8), (-10.45, 2.0, 3.8), .15); k.prop("dumpster", (-11.2, 9.0, 0), 180)
    k.light("point", (9.2, 5.6, 3.1), 1000, "ffd9a0", 8); k.light("point", (9.2, -5.6, 3.1), 1000, "ffd9a0", 8); k.light("spot", (8.9, 0, 3.5), 1000, "ffe2b0", 7, 65); k.light("point", (3.6, 2.6, 2.8), 1400, "ffcf90", 9, night=False); k.light("point", (11.6, -2.9, 10.0), 700, "7ff0ff", 8)


PICS = dict(shots=("front", "left", "street", "back", "door"), night=("left", "street"))
