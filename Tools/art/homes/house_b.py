"""House B: 1920s bungalow. Raised on brick piers with lattice, two nested front gables, deep screened porch on tapered posts, clapboards, brick chimney outside, separate little garage at the end of a two-strip drive."""
from common import *


def house_b():
    h = Home("house_b"); W, T, D, B = "Paint_Mint", "Trim_White", "Paint_Coral", "Brick_Red"; h.alias.update(Flower_Magenta=D, Wood_Dark=T, Metal_White=T); F = .54; Z = 3.30
    P = [(3.3, -7.0), (3.3, 3.2), (-6.4, 3.2), (-6.4, -7.0)]; S = dict(case=T, proud=.04)
    op = {0: [(.75, 2.65, .75, 2.12, h.sash(3, 2, units=2, grid="top", **S)), (4.55, 5.60, 0, 2.12, h.door6(D, T, lites=9)), (6.9, 8.8, .75, 2.12, h.sash(3, 2, units=2, grid="top", **S))],
          1: [(1.0, 2.0, .85, 2.12, h.sash(3, 2, units=1, grid="top", **S)), (4.0, 5.9, .85, 2.12, h.sash(3, 2, units=2, grid="top", **S)), (7.8, 8.5, 1.3, 2.12, h.sash(2, 2, units=1, grid="top", **S))],
          2: [(1.0, 2.8, 1.0, 2.12, h.sash(3, 2, units=2, grid="top", **S)), (4.0, 4.95, 0, 2.12, h.flush(D, T, glass=.7)), (6.0, 6.7, 1.3, 2.12, h.sash(2, 2, units=1, grid="top", **S)), (7.9, 9.3, .8, 2.12, h.sash(3, 2, units=1, grid="top", ac=True, **S))],
          3: [(1.1, 2.5, .8, 2.12, h.sash(3, 2, units=1, grid="top", **S)), (4.4, 5.4, .85, 2.12, h.sash(3, 2, units=1, grid="top", box=T, **S)), (7.9, 8.9, .85, 2.12, h.sash(3, 2, units=1, grid="top", **S))]}
    h.shell(P, F, Z + .15, W, op, .18)
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])): h.siding(a, b, F + .02, Z + .15, W, [(o[0], o[1], o[2] - .02, o[3] - .02) for o in op[i]], .15)
    # crawl space: dark core, brick piers, lattice
    h.prism([(3.1, -6.8), (3.1, 3.0), (-6.2, 3.0), (-6.2, -6.8)], 0, F, "Metal_Dark", top=False); h.band(P, F - .08, .12, T, .05)
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = round(L / 2.4)
        with h.on(a, b, 0):
            for k in range(n + 1): h.box((.36, .3, F - .06), (min(L - .18, max(.18, L * k / n)), .13, (F - .06) / 2), B)
            if i:
                for k in range(n): h.lattice(L * k / n + .19, L * (k + 1) / n - .19, .03, F - .07, T, .13, y=.06, frame=.05)
    # roofs
    g = ("Granule_A", "Granule_B"); tn = .42
    h.roofs([dict(x0=-7.1, x1=4.0, y0=-7.65, y1=3.85, z=Z, tan=tn, axis="x", ends="gg", go=.72), dict(x0=2.0, x1=7.25, y0=-6.7, y1=2.9, z=3.02, tan=tn, axis="x", ends="gg")], "shingle", g, flat=False, rafters=.62, soffit=T)
    rise = 5.1 * tn; h.gable((3.3, -7.0), (3.3, 3.2), Z + .14, rise + .1, W, siding=.15); h.gable((-6.4, 3.2), (-6.4, -7.0), Z + .14, rise + .1, W, siding=.15)
    with h.on((-6.4, 3.2), (-6.4, -7.0), 0): h.vent(5.1, 4.6, .6, .45); [h.knee(u, Z + .1 + (5.1 - abs(5.1 - u)) * tn, .55) for u in (.3, 2.7, 7.5, 9.9)]
    # screened porch: floor, half walls, tapered posts on brick, screens
    X = 6.55; y0, y1 = -6.25, 2.45; C = (y0 + y1) / 2
    h.prism([(X, y0), (X, y1), (3.3, y1), (3.3, y0)], F - .10, F - .035, T, top=False); [h.plank((3.32, y0 + (i + .5) * .145, F), (X + .05, y0 + (i + .5) * .145, F), .139, .035, "Concrete_Smooth") for i in range(60)]
    h.prism([(X - .15, y0 + .15), (X - .15, y1 - .15), (3.3, y1 - .15), (3.3, y0 + .15)], 0, F - .1, "Metal_Dark", top=False)
    dy = -1.9; PY = [y0 + .2, -3.55, -.25, y1 - .2]
    Q = [((3.3, y0), (X, y0)), ((X, y0), (X, y1)), ((X, y1), (3.3, y1))]
    for a, b in Q:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        with h.on(a, b, 0):
            h.box((L + .1, .24, .30), (L / 2, .10, 3.02 - .20), T, bevel=.01); h.box((L, .05, .12), (L / 2, -.02, F - .05), T)
            for p, q in ([(.1, L - .3)] if L < 4 else [(.35, PY[1] - .2 - y0), (PY[2] + .2 - y0, L - .35)]): h.lattice(p, q, .03, F - .1, T, .13, y=.02, frame=.05)
        for y in PY: h.post(X - .10, y, 0, 2.72, T, "tapered", .13, B, F + .72)
    for x in (4.55,):
        for y in (y0 + .12, y1 - .12): h.box((.12, .12, 2.2), (x, y, F + 1.1), T)

    def screen(a, b, z0, z1, n, cross=.55):                              # frames with insect screen in a wall frame
        for i in range(n):
            u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            for u in (u0 + .025, u1 - .025): h.box((.05, .045, z1 - z0), (u, 0, (z0 + z1) / 2), T)
            for z in (z0 + .025, z1 - .025, z0 + (z1 - z0) * cross): h.box((u1 - u0 - .1, .045, .05), ((u0 + u1) / 2, 0, z), T)
            h.mesh((u0 + .05, 0), (u1 - .05, 0), z0 + .05, z1 - .05)
    for (a, b), parts in zip(Q, ([(.05, 1.2, 1), (1.32, 2.95, 1)], [(PY[0] + .19 - y0, PY[1] - .19 - y0, 2), (PY[2] + .19 - y0, PY[3] - .19 - y0, 2)], [(.3, 1.93, 1), (2.05, 3.2, 1)])):
        with h.on(a, b, 0):
            for p, q, n in parts:
                h.box((q - p, .12, .74), ((p + q) / 2, .08, F + .37), W); m = 5
                for k in range(m): h.quad((p, -.002, F + k * .148), (q, -.002, F + k * .148), (q, .016, F + (k + 1) * .148), (p, .016, F + (k + 1) * .148), W); h.quad((p, .016, F + k * .148), (q, .016, F + k * .148), (q, -.002, F + k * .148), (p, -.002, F + k * .148), W)
                h.box((q - p, .20, .045), ((p + q) / 2, .07, F + .76), T, bevel=.008)
                with h.at((0, .08, 0)): screen(p, q, F + .78, 2.7, n)
    with h.on(Q[1][0], Q[1][1], 0):                                      # screen door with side panels
        u = dy - y0
        with h.at((0, .08, 0)):
            a, b = PY[1] + .17 - y0, PY[2] - .17 - y0; screen(a, u - .52, F, 2.7, 1); screen(u + .52, b, F, 2.7, 1); h.box((1.04, .05, .08), (u, 0, 2.66), T); h.box((.9, .002, .3), (u, 0, 2.45), T)
            for x in (u - .45, u + .45): h.box((.09, .035, 2.08), (x, -.02, F + 1.04), D)
            for z, q in ((.13, .26), (.98, .10), (2.03, .10)): h.box((.82, .035, q), (u, -.02, F + z), D)
            h.beam((u - .4, -.02, F + .3), (u + .4, -.02, F + .9), .02, .035, D, up=(0, 1, 0)); h.beam((u + .4, -.02, F + .3), (u - .4, -.02, F + .9), .02, .035, D, up=(0, 1, 0)); h.tube([(u + .42, -.04, F + 1.0), (u + .42, -.09, F + 1.02), (u + .42, -.09, F + 1.14), (u + .42, -.04, F + 1.16)], .009, "Metal_Dark", 6)
            h.mesh((u - .4, -.02), (u + .4, -.02), F + .26, F + 2.0); h.tube([(u - .5, -.03, F + 1.7), (u - .1, -.06, F + 1.72)], .008, "Metal_Grey", 5)
        h.number("38", u + 1.0, 2.79, .13); h.lantern(u - 1.35, 2.12, .9, y0=-.14, real=420) if False else None
    # porch gable: shingles, little window, knees
    h.gable((X - .02, y0 - .05), (X - .02, y1 + .05), 2.98, 4.45 * tn + .02, W, siding=.15)
    with h.on((X - .02, y0 - .05), (X - .02, y1 + .05), 0):
        L = y1 - y0 + .1; h.box((L, .09, .16), (L / 2, -.03, 3.04), T, bevel=.012)
        with h.at((L / 2 - .5, -.03, 3.55), 0): h.box((1.0, .05, .5), (.5, 0, .25), T); h.vent(.5, .25, .8, .36, T)
        for u in (.25, 2.2, L - 2.2, L - .25): h.knee(u, 3.05 + (L / 2 - abs(L / 2 - u)) * tn - .02, .6)
    # inside the porch: lamp, chairs, table, rug, plants; things that show through the screen
    h.quad((3.35, y1, 2.70), (X, y1, 2.70), (X, y0, 2.70), (3.35, y0, 2.70), T)
    h.lathe([(0, 2.42), (.10, 2.44), (.15, 2.50), (.12, 2.57), (.05, 2.60)], (5.0, dy, 0), "Lamp_Warm", 14); h.tube([(5.0, dy, 2.58), (5.0, dy, 2.72)], .012, "Metal_Dark", 6); h.light("point", (5.0, dy, 2.3), 620, "ffc98a", 7)
    h.chair(4.5, -4.3, 8, T, F); h.chair(4.45, -5.35, -6, T, F); h.chair(4.5, 1.4, -12, T, F); h.cyl(.24, .45, (4.75, .55, F), "Metal_Dark", 14); h.pot(3.75, -3.15, .2, .34, B, "bush", F); h.pot(3.7, -.75, .2, .36, B, "snake", F); h.box((1.6, 1.0, .012), (4.9, dy, F + .006), D)
    for y in (-4.9, 1.1): h.lathe([(0, 2.1), (.12, 2.13), (.16, 2.22), (0, 2.21)], (5.9, y, 0), "Metal_Dark", 12); h.leaves([(5.9, y, 2.28)], 130, .07, .22, flowers=(D,), gravity=.8); h.tube([(5.9, y, 2.3), (5.9, y, 2.72)], .004, "Metal_Dark", 4)
    # front steps between brick cheeks, path, planters
    for i in range(3): h.box((.30, 1.5, .18 * (3 - i) - .0), (X + .24 + i * .30, dy, .09 * (3 - i)), "Concrete_Smooth", bevel=.012)
    for s in (-1, 1): h.box((1.0, .32, .50), (X + .58, dy + s * .92, .25), B); h.box((1.08, .40, .06), (X + .58, dy + s * .92, .53), "Concrete_Smooth", bevel=.012); h.pot(X + .75, dy + s * .92, .17, .26, "Concrete_Smooth", "bush", .56, .85, flowers=(D,))
    # chimney outside on the right-hand wall
    with h.on((-6.4, -7.0), (3.3, -7.0), 0):
        h.box((1.5, .5, 2.3), (6.6, -.25, 1.15), B); h.add([(5.85, -.5, 2.3), (7.35, -.5, 2.3), (7.02, -.5, 2.8), (6.18, -.5, 2.8), (5.85, 0, 2.3), (7.35, 0, 2.3), (7.02, 0, 2.8), (6.18, 0, 2.8)], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7)], B); h.box((.84, .5, 3.35), (6.6, -.25, 4.45), B); h.box((.98, .64, .10), (6.6, -.25, 5.98), B); h.box((1.06, .72, .08), (6.6, -.25, 6.10), "Concrete_Smooth", bevel=.02); h.cyl(.12, .28, (6.6, -.25, 6.12), B, 12, r2=.10)
        h.hose(3.4, .95, "Metal_Dark"); h.box((1.0, .95, .08), (.9, -.75, .04), "Concrete_Smooth"); h.prop("ac_unit", (.9, -.75, .08), -90); h.tube([(1.2, -.3, .3), (1.2, -.04, .4), (1.2, -.04, 3.0)], .028, T, 8)
    # left side: meter, spouts are open rafters here, pipes
    with h.on((3.3, 3.2), (-6.4, 3.2), 0): h.meter(3.1, 1.75, 3.35, mast=.0); h.tube([(6.9, -.05, .1), (6.9, -.05, 3.1)], .035, T, 8); h.dryer(9.2, 1.0); h.vent(6.4, 2.6, .3, .2)
    # back stoop
    with h.on((-6.4, 3.2), (-6.4, -7.0), 0):
        h.box((1.7, 1.0, .06), (4.5, -.5, F - .03), "Concrete_Smooth", bevel=.01); h.box((1.6, .95, F - .06), (4.5, -.5, (F - .06) / 2), B)
        h.lantern(5.35, F + 1.95, kind="globe", real=350); h.tank(7.05, -.28, .18, 1.0, T); h.tank(7.48, -.28, .18, 1.0, T); h.tube([(7.05, -.28, 1.1), (7.05, -.05, 1.3), (7.05, -.03, 1.5), (7.48, -.05, 1.3), (7.48, -.28, 1.1)], .012, "Metal_Dark", 6)
        h.awning(1.9, .9, .35, (4.5, -.02, 3.1), W, -90, .14, T, .08); h.bin(1.2, -.42, -90, "Metal_Dark")
    h.stairs(1.3, .18, .28, 2, (-7.86, -1.3, 0), "Concrete_Smooth", 0)
    # garage with two-strip drive
    G = [(-1.2, 3.95), (-1.2, 7.35), (-6.6, 7.35), (-6.6, 3.95)]; go = {0: [(.35, 3.05, .04, 2.2, h.garage(T, 4, 3, True, T, .10))], 1: [(2.0, 2.9, 1.1, 1.9, h.sash(3, 2, units=1, grid="top", **S))]}
    h.shell(G, 0, 2.5, W, go, .16); [h.siding(a, b, .1, 2.5, W, [(o[0], o[1], o[2] - .1, o[3] - .1) for o in go.get(i, ())], .15) for i, (a, b) in enumerate(zip(G, G[1:] + G[:1]))]
    h.roof(-6.95, -.80, 3.72, 7.62, 2.46, .5, "x", "gg", cover="shingle", mats=g, flat=False, soffit=T, rafters=.2); h.gable(G[0], G[1], 2.49, 1.7 * .5 + .08, W, siding=.15); h.gable(G[2], G[3], 2.49, 1.7 * .5 + .08, W, siding=.15)
    with h.on(G[0], G[1], 0): h.lantern(1.7, 2.62, 1.1, kind="barn", real=450); h.box((1.0, .04, .7), (1.7, -.30, 3.12), T, bevel=.01) if False else None
    for s in (-1, 1): h.box((8.7, .55, .035), (3.1, 5.3 + s * .78, .0175), "Concrete_Smooth")
    h.box((.8, 3.3, .035), (-.85, 5.65, .0175), "Concrete_Smooth")
    # roof bits
    Hm = lambda x, y: Z + tn * min(y + 7.65, 3.85 - y)
    for x, y in ((-4.8, -4.2), (-3.0, .9)): h.pipevent(x, y, Hm(x, y), .4, .045)
    h.turbine(-2.2, -2.7, Hm(-2.2, -2.7)); h.dish(-5.6, .6, Hm(-5.6, .6) + .28, 200); h.yagi(-6.0, -1.9, Hm(-6, -1.9) - .1, 1.5, 30)
    for x, y, r, q, fl in ((7.0, -4.6, .48, .72, (D,)), (7.0, -5.7, .42, .6, ()), (7.0, .6, .5, .75, (D,)), (7.0, 1.7, .42, .62, ()), (5.4, -6.75, .4, .7, ()), (4.2, -6.8, .42, .62, (D,)), (-6.9, -5.6, .45, .8, ()), (-3.2, -7.35, .38, .6, ()), (6.9, 2.9, .34, .5, ())): h.shrub(x, y, r, q, flowers=fl)
    h.point("door", X + 1.2, dy, .0, 0); h.point("car_in", 2.8, 5.3, .03, 0); h.point("seat_1", 4.6, -4.3, F, 0); h.point("back", -7.9, -1.3, 0, 180)
    h.finish(person=[(8.0, -.3)])
