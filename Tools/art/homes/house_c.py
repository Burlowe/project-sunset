"""House C: two-storey frame house in the Florida cracker manner. Double veranda with sawn balusters and turned posts, steep little cross gable, standing seam roof, garage wing with a sun deck on top, outside stair to the upper floor at the back."""
from common import *


def house_c():
    h = Home("house_c"); W, T, B, Y = "Paint_Blue", "Trim_White", "Paint_DeepBlue", "Paint_Butter"; h.alias.update(Flower_Magenta=Y, Wood_Dark=T, Metal_Grey="Tin_Grey", Trim_Grey="Tin_Grey", Trim_Chrome="Tin_Grey", Trim_Aluminium="Tin_Grey")
    F, U, Z = .40, 3.18, 5.80; P = [(3.0, -7.6), (3.0, 3.5), (-5.2, 3.5), (-5.2, -7.6)]; S = dict(case=T, proud=.04); SH = dict(shutters=B, sw=.42, **S)
    H1, H2 = U - F, Z + .1 - U
    lo = {0: [(.75, 1.85, .45, 2.35, h.sash(2, 3, units=1, **SH)), (3.1, 4.2, .45, 2.35, h.sash(2, 3, units=1, **S)), (5.05, 6.65, 0, 2.45, h.door6(Y, T, side=.28, transom=.28, lites=0, metal="Metal_Dark")), (7.75, 8.85, .45, 2.35, h.sash(2, 3, units=1, **S)), (9.55, 10.65, .45, 2.35, h.sash(2, 3, units=1, **S))],
          2: [(1.0, 1.95, 0, 2.2, h.flush(T, T, glass=.8, screen=False)), (2.9, 4.4, 1.05, 2.3, h.sash(2, 2, units=2, **S)), (8.6, 9.7, .85, 2.3, h.sash(2, 2, units=1, **S))],
          3: [(1.2, 2.3, .8, 2.35, h.sash(2, 2, units=1, **SH)), (3.75, 4.6, 1.3, 2.35, h.sash(2, 2, units=1, **S)), (6.0, 7.1, .8, 2.35, h.sash(2, 2, units=1, **SH))]}
    hi = {0: [(.75, 1.85, .4, 2.2, h.sash(2, 3, units=1, **SH)), (3.1, 4.2, .4, 2.2, h.sash(2, 3, units=1, **S)), (5.1, 6.6, .02, 2.2, h.slider_french(T)), (7.75, 8.85, .4, 2.2, h.sash(2, 3, units=1, **S)), (9.55, 10.65, .4, 2.2, h.sash(2, 3, units=1, **S))],
          1: [(1.5, 2.45, .02, 2.15, h.flush(T, T, glass=1.2)), (4.4, 5.5, .7, 2.2, h.sash(2, 2, units=1, **SH))],
          2: [(1.0, 2.1, .7, 2.2, h.sash(2, 2, units=1, **S)), (4.2, 4.95, 1.2, 2.2, h.sash(2, 2, units=1, **S)), (8.4, 9.35, .02, 2.15, h.flush(Y, T, glass=.8))],
          3: [(1.2, 2.3, .7, 2.2, h.sash(2, 2, units=1, **SH)), (3.75, 4.6, 1.2, 2.2, h.sash(2, 2, units=1, **S)), (6.0, 7.1, .7, 2.2, h.sash(2, 2, units=1, **SH))]}
    h.shell(P, F, U, W, lo, .18); h.shell(P, U, Z + .1, W, hi, .18)
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        k = lambda o: [(q[0], q[1], q[2] - .02, q[3] - .02) for q in o.get(i, ())]
        h.siding(a, b, F + .02, U - .12, W, k(lo), .165); h.siding(a, b, U + .02, Z + .1, W, k(hi), .165)
    h.band(P, U - .14, .2, T, .045); h.band(P, 0, F + .02, "Brick_Red", .02)
    # veranda on two floors
    X, y0, y1 = 5.75, -7.6, 3.5; PY = [y0 + .1, -5.55, -3.55, -.75, 1.35, y1 - .1]; dy = P[0][1] + 5.85
    for z, tk in ((F, .2), (U, .24)):
        h.box((X - 3.0, y1 - y0, tk - .036), ((X + 3) / 2, (y0 + y1) / 2, z - .036 - (tk - .036) / 2), T); n = round((y1 - y0) / .135)
        for i in range(n): y = y0 + (y1 - y0) * (i + .5) / n; h.plank((3.0, y, z), (X + .05, y, z), (y1 - y0) / n - .006, .036, "Plank_Grey")
    h.box((.05, y1 - y0, F - .1), (X - .03, (y0 + y1) / 2, (F - .1) / 2), "Brick_Red"); [h.box((X - 3, .05, F - .1), ((X + 3) / 2, y, (F - .1) / 2), "Brick_Red") for y in (y0 + .03, y1 - .03)]
    for y in PY:
        h.post(X - .1, y, F, U - .24, T, "turned", .13); h.post(X - .1, y, U, Z - .16, T, "turned", .12)
    for z in (U - .24, Z - .14): h.box((.12, y1 - y0, .16), (X - .1, (y0 + y1) / 2, z - .06), T); [h.box((X - 3.1, .12, .16), ((X + 2.9) / 2, y, z - .06), T) for y in (y0 + .1, y1 - .1)]

    def bracket(u, z, s, d):                                             # sawn spandrel bracket in a wall frame
        A = [(0, 0), (d * .62, 0), (d * .55, -.07), (d * .36, -.10), (d * .22, -.20), (d * .17, -.34), (d * .07, -.42), (0, -.44)]; P_ = [(u + s * a, b) for a, b in A]; P_ = P_ if s < 0 else P_[::-1]
        h.poly([(a, -.016, z + b) for a, b in P_], T); h.poly([(a, .016, z + b) for a, b in P_[::-1]], T); h.add([(a, -.016, z + b) for a, b in P_] + [(a, .016, z + b) for a, b in P_], [((i + 1) % 8, i, 8 + i, 8 + (i + 1) % 8) for i in range(8)], T)
    with h.on((X - .1, y0), (X - .1, y1), 0):
        for z in (U - .38, Z - .28):
            for i, y in enumerate(PY): u = y - y0; [bracket(u + s * .065, z, s, .72) for s in ((1,) if i == 0 else (-1,) if i == 5 else (1, -1))]
    h.balusters([(X - .1, a) for a in PY[:3]], F, .84, T, "flat", .135, posts=False); h.balusters([(X - .1, a) for a in PY[3:]], F, .84, T, "flat", .135, posts=False); h.balusters([(X - .1, a) for a in PY], U, .95, T, "flat", .135, posts=False)
    for y, d in ((PY[0], 1), (PY[5], -1)): h.balusters([(3.05, y), (X - .1, y)][::d], F, .84, T, "flat", .135, posts=False); h.balusters([(3.05, y), (X - .1, y)][::d], U, .95, T, "flat", .135, posts=False)
    h.quad((3, y1, U - .245), (X, y1, U - .245), (X, y0, U - .245), (3, y0, U - .245), T)
    h.flight(6.62, dy, 0, 180, 2, F / 3, .30, 2.4, "Plank_Grey", T, rails=()); [h.box((.12, .12, 1.15), (6.55, dy + s * 1.28, .575), T, bevel=.01) for s in (-1, 1)]; [h.box((.17, .17, .05), (6.55, dy + s * 1.28, 1.17), T, bevel=.012) for s in (-1, 1)]
    [h.beam((6.55, dy + s * 1.28, 1.05), (X - .1, dy + s * 1.4, F + .8), .07, .06, T) for s in (-1, 1)]
    # roof
    tn = .36; h.roofs([dict(x0=-5.75, x1=6.2, y0=-8.15, y1=4.05, z=Z, tan=tn), dict(x0=0, x1=6.62, y0=-3.95, y1=-.35, z=Z, tan=.80, axis="x", ends="hg", go=.77)], "seam", ("Tin_Grey",), gutters="b", soffit=T)
    g0, g1 = (X + .12, -3.70), (X + .12, -.60); h.gable(g0, g1, Z - .02, 1.55 * .80, T)
    with h.on(g0, g1, Z - .02):                                          # fish scales and sunburst in the gable
        for r in range(8):
            z = .10 + r * .13; w = (3.1 / 2) * (1 - z / 1.24) - .06; n = int(w * 2 / .15)
            for i in range(n): x = 1.55 - n * .075 + (i + .5) * .15; q = [(x - .07, -.012, z + .15), (x - .07, -.03, z + .03), (x - .035, -.034, z - .02), (x + .035, -.034, z - .02), (x + .07, -.03, z + .03), (x + .07, -.012, z + .15)]; h.poly(q, Y)
        h.box((3.1, .06, .1), (1.55, -.03, .04), T, bevel=.01); h.cyl(.20, .07, (1.55, -.05, .52), T, 20, axis="y"); h.cyl(.15, .075, (1.55, -.052, .52), "Glass_Window", 20, axis="y"); [h.box((.3, .02, .02), (1.55, -.09, .52), T), h.box((.02, .02, .3), (1.55, -.09, .52), T)]
    h.tube([(6.60, -2.15, Z + 1.40), (6.60, -2.15, Z + 1.82)], .025, T, 8); h.lathe([(0, 0), (.055, .05), (0, .12)], (6.60, -2.15, Z + 1.78), T, 10)
    # veranda things: ceiling fans, lamps, swing, chairs, plants
    for z, y in ((U - .245, -5.0), (Z - .14, dy), (U - .245, 1.6)):
        h.tube([(4.4, y, z), (4.4, y, z - .22)], .02, T, 6); h.cyl(.09, .10, (4.4, y, z - .32), T, 14); h.lathe([(0, -.46), (.07, -.43), (.10, -.36), (.08, -.32)], (4.4, y, z), "Lamp_Warm", 12)
        for a in range(5):
            with h.at((4.4, y, z - .27), a * 72 + 10, 0, 8): h.box((.5, .13, .012), (.36, 0, 0), T)
    h.light("point", (4.5, -5.0, 2.3), 480, "ffc98a", 7); h.light("point", (4.5, dy, 4.95), 420, "ffc98a", 7)
    with h.on(P[0], P[1], 0): h.lantern(4.72, F + 1.95, 1.05, real=520); h.lantern(6.98, F + 1.95, 1.05); h.number("7", 5.85, F + 2.62, .15) if False else h.number("71", 7.0, F + 1.45, .14); h.box((.32, .1, .24), (4.7, -.05, F + 1.2), "Metal_Dark", bevel=.03)
    with h.at((4.35, -5.75, 0), 90 - 90):                                # porch swing
        for s in (-1, 1): h.tube([(.18, s * .62, F + .46), (0, s * .62, F + 1.3), (0, s * .62, U - .25)], .007, "Metal_Dark", 4); h.tube([(-.22, s * .62, F + .75), (0, s * .62, F + 1.3)], .007, "Metal_Dark", 4); h.box((.5, .05, .04), (-.02, s * .62, F + .68), T)
        for i in range(5): h.box((.085, 1.3, .02), (.2 - i * .1, 0, F + .44), T); [h.box((.02, .07, .5), (-.25, -.55 + j * .183, F + .72), T) for j in range(7)] if i == 0 else None
        h.box((.03, 1.32, .06), (-.25, 0, F + .98), T); h.box((.44, .36, .1), (.0, -.35, F + .50), B, bevel=.04)
    h.chair(4.2, 1.0, 5, T, F); h.chair(4.2, 2.3, -10, T, F); h.pot(3.45, -.95, .22, .4, B, "palm", F); h.pot(3.45, -2.75, .22, .4, B, "bush", F); h.chair(4.3, 1.4, 0, T, U); h.pot(3.5, 2.95, .2, .36, B, "bush", U); h.box((.9, .6, .016), (3.55, dy, F + .01), "Metal_Dark")
    h.box((.03, 1.5, .9), (X - .06, -4.55, U + .45), Y) if False else [h.box((.02, .62, .95), (X - .035, -4.95 + s, U + .52), (Y, B)[i], bevel=.008) for i, s in enumerate((0, .66))]          # towels over the rail
    # garage wing with sun deck
    G = [(2.6, 3.5), (2.6, 7.75), (-4.6, 7.75), (-4.6, 3.5)]; go = {0: [(.85, 3.75, .04, 2.25, h.garage(T, 4, 4, True, T, .11))], 1: [(1.4, 2.5, 1.1, 2.0, h.sash(2, 2, units=1, **S)), (4.6, 5.7, 1.1, 2.0, h.sash(2, 2, units=1, **S))], 2: [(.9, 1.8, .04, 2.1, h.flush(T, T, vent=True))]}
    h.shell(G, 0, U - .28, W, go, .18, skip=(3,)); [h.siding(a, b, .12, U - .28, W, [(o[0], o[1], o[2] - .12, o[3] - .12) for o in go.get(i, ())], .165) for i, (a, b) in enumerate(list(zip(G, G[1:]))[:3])]
    h.box((7.7, 4.6, .24), (-1.0, 5.72, U - .16), T, bevel=.012); n = 33; [h.plank((2.85, 3.52 + (i + .5) * 4.45 / n, U), (-4.85, 3.52 + (i + .5) * 4.45 / n, U), 4.45 / n - .006, .036, "Plank_Grey") for i in range(n)]
    h.balusters([(2.75, 3.62), (2.75, 7.9), (-4.75, 7.9), (-4.75, 3.62)], U, .95, T, "flat", .135)
    with h.on(G[0], G[1], 0): h.lantern(2.3, 2.62, 1.1, "Metal_Dark", kind="barn", real=450); h.box((4.0, .5, .035), (2.3, -.3, .0175), "Concrete_Smooth"); h.pot(.38, -.32, .2, .36, B, "agave"); h.spout(4.1, U - .06, .14)
    # pergola and loungers on the deck
    for x in (-1.6, -4.55):
        for y in (4.0, 7.65): h.box((.11, .11, 2.35), (x, y, U + 1.17), T, bevel=.008)
        h.box((.06, 4.3, .16), (x, 5.8, U + 2.4), T)
    for i in range(12): h.box((3.6, .045, .11), (-3.07, 3.95 + i * .335, U + 2.53), T, bevel=.006)
    h.prop("sunlounger", (.4, 5.2, U), 0); h.prop("sunlounger", (.4, 6.5, U), 0); h.pot(2.3, 7.45, .2, .36, B, "agave", U); h.bulbs([(-1.6, 4.0, U + 2.3), (-1.6, 7.65, U + 2.3), (-4.5, 7.65, U + 2.3), (-4.5, 4.0, U + 2.3)], .18, .42)
    # back: stair to the upper door, landing, stoop, gas, bins, meters
    LX = -6.35; h.box((1.05, 1.5, .1), (-5.75, -5.4, U - .09), T); [h.plank((-5.23, -6.1 + i * .14, U), (-6.28, -6.1 + i * .14, U), .134, .036, "Plank_Grey") for i in range(11)]
    n = 16; run = .255; h.flight(-5.80, -4.65 + n * run, 0, -90, n, U / n, run, .95, "Plank_Grey", T, rails=(-1,), closed=False); h.balusters([(-6.24, -4.68), (-6.24, -6.12), (-5.25, -6.12)], U, .95, T, "square", .12); [h.box((.11, .11, U - .1), (-6.2, y, (U - .1) / 2), T) for y in (-6.08, -4.72)]
    with h.on(P[2], P[3], 0):
        h.box((1.3, .95, F - .02), (1.48, -.48, (F - .02) / 2), "Concrete_Smooth", bevel=.015); h.box((1.3, .3, F / 2), (1.48, -1.08, F / 4), "Concrete_Smooth", bevel=.015); h.lantern(2.3, F + 1.95, kind="globe", real=350); h.lantern(9.75, U + 1.85, kind="globe"); h.spout(.12, Z - .1, .45); h.spout(10.95, Z - .1, .45); h.meter(5.35, 1.6, 3.0); h.dryer(5.0, .7) if False else None
        h.box((1.0, .95, .08), (10.35, -.62, .04), "Concrete_Smooth"); h.prop("ac_unit", (10.35, -.62, .08), -90); h.tube([(10.0, -.2, .3), (10.0, -.05, .45), (10.0, -.05, 5.6)], .03, T, 8)
    with h.on(P[3], P[0], 0): h.hose(5.3, .85, B); h.vent(4.2, 5.4, .4, .2) if False else None; h.tube([(3.1, -.05, .1), (3.1, -.05, 5.7)], .045, T, 8); h.dryer(3.5, 1.0)
    for i, m in enumerate(("Metal_Dark", B)): h.bin(-5.1, 5.0 + i * .75, 180, m)
    Hm = lambda x, y: Z + tn * min(x + 5.75, 6.2 - x, y + 8.15, 4.05 - y)
    for x, y in ((-2.5, -5.2), (-3.4, 1.0)): h.pipevent(x, y, Hm(x, y), .5, .05, "Metal_Dark")
    h.turbine(-1.3, -3.6, Hm(-1.3, -3.6), mat="Tin_Grey"); h.box((.7, .85, 2.0), (-1.6, .1, 7.45), "Brick_Red"); h.box((.84, .99, .12), (-1.6, .1, 8.42), "Brick_Red"); h.box((.9, 1.05, .06), (-1.6, .1, 8.51), "Concrete_Smooth", bevel=.015); [h.cyl(.10, .2, (-1.6, .1 + s * .2, 8.52), "Metal_Dark", 10) for s in (-1, 1)]
    for x, y, r, q, fl in ((6.25, -6.9, .48, .8, (Y,)), (6.25, -5.8, .42, .6, ()), (6.2, -4.9, .45, .7, (Y,)), (6.2, .9, .45, .72, ()), (6.2, 1.9, .42, .62, (Y,)), (6.2, 2.95, .45, .8, ()), (1.4, -7.95, .45, .8, ()), (-.4, -7.95, .4, .62, (Y,)), (-4.3, -7.95, .48, .95, ()), (-6.0, .2, .4, .6, ())): h.shrub(x, y, r, q, flowers=fl)
    h.point("door", 4.0, dy, F, 0); h.point("car_in", 2.9, 5.8, .03, 0); h.point("seat_1", 4.45, -5.75, F, 0); h.point("back", -6.2, 2.0, 0, 180); h.point("deck", .5, 5.6, U, 0); h.point("stairs", -5.8, -.4, 0, -90)
    h.finish(person=[(7.0, dy + .9), (3.6, 2.2, U)])
