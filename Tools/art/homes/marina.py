"""Marina: office with a look-out cabin on a sun deck, and the big open boat shed with a boat in work."""
from common import *
from boats import Hull, cleat, outboard, loft


def marina_office():
    h = Home("marina_office"); W, B, T, R_ = "Paint_White", "Paint_DeepBlue", "Trim_White", "Metal_Blue"; h.alias.update(Trim_White=W, Wood_Dark="Timber_Teak", Metal_White=W, Trim_Yellow="Metal_Yellow", Rope="Plank_Brown", Metal_Grey="Metal_Dark", Pile_Wood="Plank_Brown", Wood_Teak="Timber_Teak", Lamp_Inside="Lamp_Warm"); F, U = .16, 3.55; S = dict(case=B, proud=.04, frame=W)
    # quay deck of planks under everything, steps to the front, dark core below
    n = 70; [h.plank((-4.95, -6.95 + (i + .5) * 13.9 / n, F), (4.95, -6.95 + (i + .5) * 13.9 / n, F), 13.9 / n - .008, .04, h.r.choice(("Plank_Grey", "Plank_Grey", "Plank_Brown"))) for i in range(n)]; h.box((9.86, 13.86, .10), (0, 0, F - .09), "Plank_Brown"); h.box((.40, 9.0, .08), (5.10, -.4, .04), "Plank_Grey", bevel=.012)
    M = [(2.5, -4.3), (2.5, 6.6), (-4.5, 6.6), (-4.5, -4.3)]; H = U - .30 - F
    ops = {0: [(.6, 1.55, .02, 2.35, h.door6(B, W, lites=9, case=.0, metal="Metal_Dark")), (2.25, 4.85, .62, 2.45, display(h, W, B)), (6.0, 7.9, .98, 2.40, hatch(h, B, W)), (8.8, 10.1, .8, 2.35, h.sash(2, 2, units=1, **S))],
           1: [(1.0, 2.4, .8, 2.35, h.sash(2, 2, units=1, shutters=B, **S)), (4.3, 5.7, .8, 2.35, h.sash(2, 2, units=1, shutters=B, **S))],
           2: [(1.2, 3.2, .8, 2.35, h.sash(2, 2, units=2, **S)), (4.6, 7.0, .02, 2.40, h.slider(3, W)), (8.4, 9.6, .8, 2.35, h.sash(2, 2, units=1, **S))],
           3: [(1.1, 1.9, 1.3, 2.2, h.sash(2, 2, units=1, **S)), (4.4, 5.3, .02, 2.2, h.flush(B, W, glass=.7))]}
    h.shell(M, F, U - .30, W, ops, .18)
    for i, (a, b) in enumerate(zip(M, M[1:] + M[:1])): h.siding(a, b, F + .02, U - .30, W, [(o[0], o[1], o[2] - .02, o[3] - .02) for o in ops[i]], .17, corner=B)
    h.band(M, F, .22, B, .035)
    # porch along the front with a blue metal roof on posts with braces
    PY = [-4.25, -1.55, 1.15, 3.85, 6.55]; X = 4.75
    for y in PY: h.post(X, y, F, 2.86, W, "square", .14); [h.beam((X, y, 2.35), (X, y + s * .5, 2.84), .08, .08, B) for s in (1, -1) if -4.3 < y + s * .5 < 6.6]
    h.box((.14, 10.95, .18), (X, 1.15, 2.92), W, bevel=.01); h.roofs([dict(x0=2.45, x1=5.15, y0=-4.65, y1=6.95, z=2.95, tan=.17, shed="f")], "seam", (R_,), fascia=W, soffit=W, flat=False, gutters="f", fh=.14)
    # roof terrace with rails, look-out cabin with windows all round, blue hipped roof, radar and flags
    h.box((7.25, 11.25, .28), (-1.0, 1.15, U - .17), W, bevel=.02); m = 78; [h.plank((-4.6, -4.4 + (i + .5) * 11.1 / m, U), (2.6, -4.4 + (i + .5) * 11.1 / m, U), 11.1 / m - .007, .035, "Plank_Grey") for i in range(m)]
    E = [(2.5, 6.6), (2.5, -4.3), (-3.05, -4.3)]; h.balusters([(2.5, 6.6), (2.5, 3.9), (2.5, 1.15), (2.5, -1.6), (2.5, -4.3)], U, .95, W, "square", .13); h.balusters([(2.5, 6.6), (-1.0, 6.6), (-4.5, 6.6)], U, .95, W, "square", .13, posts=True); h.balusters([(-4.5, 6.6), (-4.5, 2.9), (-4.5, -.8), (-4.5, -4.3)], U, .95, W, "square", .13); h.balusters([(2.5, -4.3), (-.2, -4.3), (-2.9, -4.3)], U, .95, W, "square", .13)
    C = [(1.0, -1.3), (1.0, 3.5), (-3.2, 3.5), (-3.2, -1.3)]; cz = 2.45
    win = lambda n: h.sash(2, 1, units=n, grid="none", sill=True, **S); co = {0: [(.35, 4.45, .95, 2.15, win(4))], 1: [(.35, 3.85, .95, 2.15, win(3))], 2: [(.35, 4.45, .95, 2.15, win(4))], 3: [(.35, 2.55, .95, 2.15, win(2)), (3.0, 3.85, .02, 2.15, h.flush(B, W, glass=1.0))]}
    h.shell(C, U, U + cz, W, co, .16); [h.siding(a, b, U + .02, U + cz, W, [(o[0], o[1], o[2] - .02, o[3] - .02) for o in co[i]], .17, corner=B) for i, (a, b) in enumerate(zip(C, C[1:] + C[:1]))]; h.band(C, U + .02, .16, B, .035)
    zr = h.roof(-3.95, 1.75, -2.05, 4.25, U + cz + .06, .42, "y", "hh", cover="seam", mats=(R_,), fascia=W, soffit=W, rafters=0); cx, cy = -1.1, 1.1
    h.box((.8, .8, .5), (cx, cy, zr + .05), W); h.box((.88, .88, .06), (cx, cy, zr + .30), B); [h.box((.82, .5, .03), (cx, cy, zr - .05 + i * .08), W) for i in range(4)]; h.cover([(cx + .6, cy - .6, zr + .32), (cx + .6, cy + .6, zr + .32), (cx, cy, zr + .72)], "seam", (R_,)); [h.poly([(cx + a * .6, cy + b * .6, zr + .32), (cx + c * .6, cy + d * .6, zr + .32), (cx, cy, zr + .74)], R_) for a, b, c, d in ((1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1), (-1, -1, 1, -1))]
    h.quad((cx - .6, cy + .6, zr + .315), (cx + .6, cy + .6, zr + .315), (cx + .6, cy - .6, zr + .315), (cx - .6, cy - .6, zr + .315), W); h.tube([(cx, cy, zr + .7), (cx, cy, zr + 1.6)], .02, "Metal_Dark", 6); [h.box((.5, .015, .015), (cx, cy, zr + 1.18), "Metal_Dark", yaw=q) for q in (0, 90)]
    with h.at((cx, cy, zr + 1.45), 35): h.twoside([(-.42, 0, 0), (-.30, 0, -.07), (.10, 0, -.08), (.36, 0, 0), (.46, 0, .10), (.46, 0, -.10), (.36, 0, 0), (.10, 0, .09), (-.30, 0, .07)][:4] + [(.10, 0, .09), (-.30, 0, .07)], [(0, 1, 2, 3, 4, 5)], "Metal_Dark", .01); h.twoside([(.30, 0, 0), (.50, 0, -.12), (.50, 0, .12)], [(0, 1, 2)], "Metal_Dark", .01)
    # mast with yard and signal flags
    mx, my = 1.75, 5.7; h.lathe([(.06, U), (.055, U + 2.5), (.035, U + 5.6), (0, U + 5.62)], (mx, my, 0), W, 12); h.tube([(mx, my - 1.1, U + 4.1), (mx, my + 1.1, U + 4.1)], .025, W, 8); h.box((.22, .22, .3), (mx, my, U + .15), B, bevel=.02); [h.tube([(mx, my + s * 1.05, U + 4.1), (mx, my + s * .35, U + .4)], .006, "Rope", 4) for s in (-1, 1)]; h.tube([(mx, my, U + 5.5), (cx + 2.0, 3.6, U + cz + .2)], .006, "Rope", 4)
    cols = ("Metal_Yellow", B, "Paint_Red", W)
    for i in range(6): t = i / 6; p = Vector((mx, my - 1.05, U + 4.05)).lerp(Vector((mx, my - .40, U + 1.0)), t); a, b = cols[i % 4], cols[(i * 3 + 1) % 4]; h.twoside([(p.x, p.y, p.z), (p.x + .30, p.y - .06, p.z - .03), (p.x + .30, p.y - .05, p.z - .20), (p.x, p.y + .02, p.z - .20)], [(0, 1, 2, 3)], a, .003); h.twoside([(p.x + .001, p.y + .011, p.z - .20), (p.x + .30, p.y - .05, p.z - .20), (p.x + .29, p.y - .04, p.z - .38), (p.x, p.y + .04, p.z - .38)], [(0, 1, 2, 3)], b, .003)
    h.twoside([(mx, my, U + 5.5), (mx + .5, my + .06, U + 5.46), (mx + .95, my - .05, U + 5.40), (mx + .95, my - .03, U + 4.85), (mx + .5, my + .08, U + 4.92), (mx, my + .01, U + 4.95)], [(0, 1, 4, 5), (1, 2, 3, 4)], B, .004)
    # sign: big letters on the edge of the terrace, smaller board on the side
    h.box((.10, 6.6, .80), (2.62, 1.15, U + .52), B, bevel=.03); h.text("VELA MARINA", .42, (2.68, 1.15, U + .34), W, .05); h.box((.12, 6.7, .05), (2.63, 1.15, U + .94), W, bevel=.012); [h.tube([(2.6, y, U + .95), (3.0, y, U + 1.12), (3.12, y, U + 1.02)], .012, "Metal_Dark", 6) or h.lathe([(.08, -.05), (.03, .03), (0, .04)], (3.12, y, U + 1.0), "Metal_Dark", 12) or h.lathe([(0, -.06), (.04, -.04), (.03, 0)], (3.12, y, U + 1.0), "Lamp_Warm", 10) for y in (-1.2, .37, 1.94, 3.5)]
    h.light("spot", (3.6, 1.15, U + 1.5), 420, "ffd9a0", 5, 100, dir=(-.8, 0, -.7))
    # stair on the right side to the terrace
    n = 18; run = .265; h.flight(1.95, -5.0, F, 180, n, (U - F) / n, run, 1.05, "Plank_Grey", W, closed=False); xl = 1.95 - n * run; h.box((1.6, 1.5, .10), (xl - .62, -4.95, U - .09), W); [h.plank((xl - .05 - i * .14, -5.65, U), (xl - .05 - i * .14, -4.28, U), .132, .035, "Plank_Grey") for i in range(11)]; h.balusters([(xl, -5.62), (xl - 1.5, -5.62), (xl - 1.5, -4.3)], U, .95, W, "square", .13); [h.box((.12, .12, U - .1 - F), (x, y, (U - .1 + F) / 2), W) for x, y in ((xl - 1.42, -5.55), (xl - .05, -5.55))]
    # front wall fittings: lamps, notice board, life rings, oars, scale, ice chest, fuel board
    with h.on(M[0], M[1], 0):
        h.lantern(1.85, F + 2.15, 1.0, kind="barn", real=520); h.lantern(8.35, F + 2.15, 1.0, kind="barn", real=520); h.ring(5.35, 0, 0) if False else None
        with h.at((5.42, -.09, F + 1.55), -90): h.ring(0, 0, 0, 0, .32, ("Paint_Red", W))
        h.poster("plan", 1.0, (10.52 - .0, -.03, F + 1.62), -90, B, h=.75) if False else None; h.box((.8, .03, .02), (.0, 0, 0), W) if False else None
        for s in (-1, 1): h.tube([(1.0 + .0 + s * .55, -.06, F + 2.78), (1.0 - s * .55, -.06, F + 2.42)], .018, "Wood_Teak", 6) if False else None
        h.number("1", 1.08, F + 2.52, .15); h.box((.85, .55, .016), (1.08, -.5, F + .008), "Metal_Dark")
    h.poster("tides", .62, (2.545, -4.02 + .02, F + 1.55), 0, B) if False else None
    with h.at((3.2, 6.35, F), 0):                                          # ice chest and bench at the left end
        h.box((.85, .62, .95), (-.35, .0, .50), W, bevel=.03); h.box((.88, .64, .10), (-.35, 0, 1.0), B, bevel=.03); h.text("ICE", .26, (.08, 0, .45), B, .012); h.poster("fuel", .80, (-.62, -.0, 1.55), 0, W) if False else None
    h.poster("fuel", .95, (2.55, 5.95 + .15, F + 1.75), 0, B) if False else None
    h.bench(2.85, -1.65 + .0, 0, 1.2, "Wood_Teak", z=F) if False else None
    with h.on(M[1], M[2], 0): h.poster("plan", 1.35, (3.38, -.05, F + 1.5), -90, B); h.poster("tides", .70, (6.35, -.05, F + 1.45), -90, B); h.bench(3.35, -.45, -90, 1.6, "Wood_Teak", z=F); h.lantern(3.35, F + 2.45, .9, kind="barn", real=420)
    # fish scale on the quay corner, crates, traps, barrels, ropes, oars
    with h.at((3.9, -5.9, F), 0): [h.box((.12, .12, 2.3), (0, s * .8, 1.15), "Pile_Wood", bevel=.01) for s in (-1, 1)]; h.box((.14, 2.0, .14), (0, 0, 2.33), "Pile_Wood", bevel=.01); h.cyl(.19, .07, (0, 0, 1.95), W, 20, axis="x"); h.cyl(.165, .075, (0, 0, 1.95), "Metal_Yellow", 20, axis="x"); h.box((.012, .012, .13), (.045, .02, 2.0), "Metal_Dark"); h.tube([(0, 0, 2.27), (0, 0, 2.14)], .012, "Metal_Dark", 5); h.tube([(0, 0, 1.76), (0, 0, 1.5), (0, .05, 1.43), (0, 0, 1.38), (0, -.05, 1.44)], .010, "Metal_Dark", 5); h.box((.08, 1.3, .34), (0, 0, 2.62), B, bevel=.02); h.text("WEIGH-IN", .17, (.045, 0, 2.54), W, .02)
    h.prop("crab_traps", (3.9, -4.1 - .4, F), 20); h.crate(2.95, -5.0 + .3, 12, z=F); h.crate(3.0, -5.05 + .3, -8, (.46, .34, .26), z=F + .29); h.crate(3.55, 3.05 + 2.2, 15, z=F) if False else None; h.prop("oil_drum", (-4.65, -4.75, F), 0)
    for x, y in ((3.3, -6.3), (-1.4, -4.75)): h.tube([(x + (.13 + q * .0045) * math.cos(q), y + (.13 + q * .0045) * math.sin(q), F + .02 + .012 * (q // 6.283)) for q in np.linspace(0, 37, 92)], .015, "Rope", 5)
    with h.on(M[3], M[0], 0): [h.tube([(5.75 + i * .16, -.08, F + .10), (5.75 + i * .16, -.05, F + 2.2)], .02, "Wood_Teak", 6) or h.box((.13, .025, .55), (5.75 + i * .16, -.075, F + .36), "Wood_Teak", bevel=.01) for i in range(3)]; h.box((.6, .05, .04), (5.9, -.03, F + 1.7), B); h.meter(3.0, 1.55, 3.1); h.hose(2.35, 1.0, B)
    # back: terrace to the water with table, life ring post, AC, cleats
    with h.on(M[2], M[3], 0): h.lantern(4.05, F + 2.15, 1.0, kind="barn", real=420); h.prop("ac_unit", (10.35, -.0 - .2, F), -90) if False else None; h.box((.34, .1, .5), (7.7, -.05, F + 1.4), W, bevel=.012)
    for y in (-6.7, 6.7): cleat(h, -4.6, y, F, 90, "Metal_Dark", 1.4); cleat(h, 1.5, y, F, 0, "Metal_Dark", 1.4)
    for x, y in ((-4.75, 6.75), (4.75, 6.75 + .0), (-4.75, -6.75)): h.lathe([(.14, 0), (.13, 1.05), (.10, 1.09), (0, 1.10)], (x, y, 0), "Pile_Wood", 14); h.tube([(x + .15 * math.cos(q), y + .15 * math.sin(q), .85) for q in np.linspace(0, 6.283, 13)[:-1]], .02, "Rope", 5, closed=True); h.tube([(x + .15 * math.cos(q), y + .15 * math.sin(q), .89) for q in np.linspace(0, 6.283, 13)[:-1]], .02, "Rope", 5, closed=True)
    h.chair(-3.6, 5.6, 180, W, U); h.chair(-3.6, 4.5, 172, B, U); h.pot(2.05, -3.85, .22, .38, B, "agave", U); h.pot(4.3, 6.1 - .55, .24, .42, B, "agave", F) if False else None; h.pot(2.95, -.0 - 4.0, .2, .36, B, "bush", F, mats=("Leaf_Green",), flowers=()) if False else None
    h.bulbs([(X - .05, y, 2.80) for y in PY], .22, .5); h.box((1.0, .7, .02), (-3.6, .0, 0), W) if False else None
    h.point("door", 3.0, -3.22, F, 0); h.point("counter", 3.35, 2.65, F, 180); h.point("terrace", 1.8, 2.8, U, 0); h.point("back", -4.8, 1.0, F, 180); h.point("seat_1", 1.2 - .0, 7.0 - .2, F, 90) if False else None; h.point("stairs", 2.4, -5.0, F, 180)
    V = [("front", (17, -7, 2.6), (0, .3, 3.0), 28), ("left", (12.5, 12, 6), (0, 0, 2.6), 28), ("close", (7.6, -1.6, 1.8), (2.0, 1.6, 1.8), 19), ("back", (-13.5, -9.5, 6), (0, 0, 2.6), 28), ("shop", (4.6, .2, 1.85), (2.0, -.3 - .2, 1.4), 20), ("deck", (1.6, -3.6, U + 1.75), (-1.2, 2.6, U + 1.2), 18)]
    h.finish(views=V, person=[(4.1, 1.0, F), (1.7, -2.7, U)])


def display(h, W, B, d=.75):
    """Shop window with a shallow lit box behind clear glass, full of boat things."""
    def f(w, q, t):
        y = .10; h.box((w, .10, .06), (w / 2, y, .03), W); h.box((w, .10, .06), (w / 2, y, q - .03), W); [h.box((.06, .10, q), (x, y, q / 2), W) for x in (.03, w - .03)]; [h.box((.04, .07, q), (w * i / 3, y, q / 2), W) for i in (1, 2)]; h.quad((.06, y, .06), (w - .06, y, .06), (w - .06, y, q - .06), (.06, y, q - .06), "Glass_Store")
        h.quad((0, d + t, 0), (w, d + t, 0), (w, d + t, q), (0, d + t, q), B); h.quad((0, t - .02, 0), (w, t - .02, 0), (w, d + t, 0), (0, d + t, 0), "Wood_Teak"); h.quad((0, d + t, q), (w, d + t, q), (w, t - .02, q), (0, t - .02, q), W); h.quad((0, t - .02, 0), (0, d + t, 0), (0, d + t, q), (0, t - .02, q), W); h.quad((w, d + t, 0), (w, t - .02, 0), (w, t - .02, q), (w, d + t, q), W); h.box((w - .3, .05, .03), (w / 2, t + .12, q - .02), "Lamp_Inside")
        for z in (.72, 1.20): h.box((w - .1, .26, .025), (w / 2, d + t - .14, z), W)
        for i, c in enumerate(("Paint_Red", "Metal_Yellow", "Paint_Red", "Metal_Yellow")): x = .35 + i * .30; h.box((.22, .10, .34), (x, d + t - .15, .91), c, bevel=.03); h.box((.05, .11, .30), (x, d + t - .155, .92), W)      # life vests
        for i in range(3): x = 1.62 + i * .32; [h.tube([(x + .10 * math.cos(a), d + t - .16 - k * .022, .85 + .10 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .012, "Rope", 5, closed=True) for k in range(4)]                  # rope coils
        for i in range(5): h.cyl(.045, .16 + .05 * (i % 2), (.30 + i * .17, d + t - .14, 1.213), (B, W, "Paint_Red", "Metal_Yellow", W)[i], 12)
        with h.at((1.75, d + t - .30, .10)): h.lathe([(0, 0), (.10, .01), (.10, .03), (.06, .05), (.07, .22), (.05, .26), (0, .30)], (0, 0, 0), "Metal_Yellow", 14)
        h.box((.50, .30, .22), (.45, t + .28, .11), B, bevel=.03); h.box((.52, .32, .05), (.45, t + .28, .24), W, bevel=.02); h.cyl(.16, .02, (2.2, t + .30, .02), "Metal_Dark", 18); h.cyl(.02, .5, (2.2, t + .3, .03), "Metal_Dark", 8); h.lathe([(.16, 0), (.10, .10), (.02, .13)], (2.2, t + .3, .50), "Metal_Yellow", 16)
        P = [(1.05, .06), (1.45, .06), (1.62, .20), (.92, .20)]; h.poly([(x, t + .25, z) for x, z in P], W); h.poly([(x, t + .27, z) for x, z in P[::-1]], W); h.tube([(1.27, t + .26, .2), (1.27, t + .26, .68)], .008, "Wood_Teak", 5); h.twoside([(1.25, t + .26, .66), (1.25, t + .26, .24), (.95, t + .26, .24)], [(0, 1, 2)], W, .004); h.twoside([(1.29, t + .26, .60), (1.60, t + .26, .24), (1.29, t + .26, .24)], [(0, 1, 2)], "Paint_Red", .004)
        for x in (-.05, w + .05): h.box((.10, .09, q), (x, 0, q / 2), B)
        h.box((w + .24, .10, .13), (w / 2, 0, q + .065), B); h.box((w + .30, .24, .05), (w / 2, -.05, -.025), B, bevel=.01)
    return f


def hatch(h, B, W, d=1.0):
    """Service hatch: flap propped up as a roof, counter board, lit shelves behind."""
    def f(w, q, t):
        h.quad((0, d + t, 0), (w, d + t, 0), (w, d + t, q), (0, d + t, q), W); h.quad((0, 0, -.02), (w, 0, -.02), (w, d + t, -.02), (0, d + t, -.02), "Wood_Teak"); h.quad((0, d + t, q), (w, d + t, q), (w, t - .02, q), (0, t - .02, q), W); h.quad((0, t - .02, 0), (0, d + t, 0), (0, d + t, q), (0, t - .02, q), W); h.quad((w, d + t, 0), (w, t - .02, 0), (w, t - .02, q), (w, d + t, q), W)
        h.box((w + .30, .52, .05), (w / 2, -.16, .0), "Wood_Teak", bevel=.012); [h.beam((x, -.02, -.34), (x, -.36, -.03), .05, .05, B) for x in (.1, w - .1)]; a = 24
        with h.at((0, -.03, q + .04), 0, 0, a): h.box((w + .1, .04, .02), (w / 2, 0, 0), B); h.box((w + .06, 1.15, .035), (w / 2, -.57, 0), B, bevel=.008); [h.box((.10, 1.1, .02), (x, -.57, -.028), W) for x in (.12, w / 2, w - .12)]
        [h.tube([(x, -.02, q * .55), (x, -1.02, q + .04 - 1.02 * math.tan(math.radians(a)) * -.0 - .47)], .012, "Metal_Dark", 6) for x in (.06, w - .06)] if False else [h.tube([(x, 0, q * .62), (x, -.95, q - .40)], .012, "Metal_Dark", 6) for x in (.05, w - .05)]
        for z in (.45, .85, 1.22): h.box((w, .24, .025), (w / 2, d + t - .12, z), "Wood_Teak")
        for i in range(9): z = (.46, .86)[i % 2]; h.cyl(.045, .20, (.18 + i * .19, d + t - .13, z), (B, "Paint_Red", "Metal_Yellow", W)[i % 4], 10)
        h.box((.36, .26, .20), (w * .75, .28, .12), "Metal_Dark", bevel=.02); h.box((.26, .02, .14), (w * .75, .26, .33), "Metal_Dark"); h.cyl(.055, .14, (.32, .15, .025), W, 12); h.box((.30, .2, .015), (.75, -.12, .033), W); h.box((w - .3, .05, .03), (w / 2, .5, q - .02), "Lamp_Inside"); h.poster("chart", .72, (.62, d + t - .245, .98), -90) if False else None
        for x in (-.05, w + .05): h.box((.10, .07, q), (x, 0, q / 2), B)
    return f


def boat_shed():
    h = Home("boat_shed"); PL, TIN, RU, G, D = "Board_White", "Tin_Grey", "Tin_Rust", "Glass_Window", "Metal_Dark"; h.alias.update(Trim_White=PL, Metal_White=PL, Wood_Dark="Pile_Wood", Trim_Chrome=D, Metal_Grey=TIN, Concrete_Smooth="Floor_Epoxy", Fabric_White=PL, Lamp_Warm="Lamp_Inside", Plank_Grey="Pile_Wood", Plank_Brown="Pile_Wood", Rope="Timber_Teak", Wood_Teak="Timber_Teak", Wood_White=PL); R1 = "Paint_Red"
    X0, X1, N, S_ = -6.8, 6.6, 5.6, 9.8; ez, tn = 5.05, .44; rz = ez + 6.05 * tn; az = 3.35                 # nave half width N, aisles out to S_
    h.box((13.9, 19.8, .05), (-.05, 0, .0), "Floor_Epoxy")
    # walls: weathered white boards with battens outside, studs inside
    front = [(X1, -S_), (X1, -N), (X1, N), (X1, S_)]
    win = h.sash(3, 2, units=1, frame=PL, case=PL, proud=.05); wall = lambda a, b, z1, op=(), z0=0: (h.wall(a, b, z0, z1, .10, PL, op, inner="Boards_Brown"), h.siding(a, b, z0, z1, PL, op, .42, corner=None, batten=True))
    ht = lambda y: 2.72 + (S_ + .35 - abs(y)) * .30 - .07
    def ends(a, b, op):                                                       # end wall of an aisle with a sloping top
        wall(a, b, 2.62, op); L = abs(b[1] - a[1])
        with h.on(a, b, 0):
            z0, z1 = ht(a[1]), ht(b[1]); h.poly([(0, 0, 2.62), (L, 0, 2.62), (L, 0, z1), (0, 0, z0)], PL); h.poly([(L, .10, 2.62), (0, .10, 2.62), (0, .10, z0), (L, .10, z1)], "Boards_Brown"); m = round(L / .42)
            for i in range(m + 1): u = L * i / m; z = z0 + (z1 - z0) * i / m; h.box((.045, .022, z - 2.62), (u, -.011, (z + 2.62) / 2), PL, faces="XxyZ")
    ends((X1, -S_), (X1, -N), [(.9, 3.3, .9, 2.3, h.sash(3, 2, units=2, frame=PL, case=PL, proud=.05))]); ends((X1, N), (X1, S_), [(1.3, 2.9, .9, 2.3, h.sash(3, 2, units=1, frame=PL, case=PL, proud=.05))])
    h.wall((X1, -N), (X1, N), 4.75, ez + .02, .12, PL, inner="Boards_Brown"); h.gable((X1 + .0, -N), (X1, N), ez, N * tn + .16, PL); h.poly([(X1 - .1, N, ez), (X1 - .1, -N, ez), (X1 - .1, 0, ez + N * tn + .16)], "Boards_Brown"); h.poly([(X0 + .1, -N, ez), (X0 + .1, N, ez), (X0 + .1, 0, ez + N * tn + .16)], "Boards_Brown")
    with h.on((X1, -N), (X1, N), ez): [h.box((.045, .022, max(.05, (N - abs(N - (i + .5) * .42)) * tn + .10)), ((i + .5) * .42, -.011, max(.05, (N - abs(N - (i + .5) * .42)) * tn + .10) / 2), PL, faces="XxyZ") for i in range(26)]
    ends((X0, S_), (X0, N), [(1.4, 2.8, 1.1, 2.3, win)]); wall((X0, N), (X0, -N), ez, [(1.1, 2.15, .02, 2.3, "hole"), (3.6, 5.2, 1.2, 2.5, win), (6.4, 8.0, 1.2, 2.5, win)]); ends((X0, -N), (X0, -S_), [(1.4, 2.8, 1.1, 2.3, win)]); h.gable((X0, N), (X0, -N), ez, N * tn + .16, PL)
    for s in (1, -1):
        a, b = ((X1, S_), (X0, S_)) if s > 0 else ((X0, -S_), (X1, -S_)); wall(a, b, 2.62, [(1.6 + i * 3.6, 3.2 + i * 3.6, 1.1, 2.2, win) for i in range(3)] + ([(12.2, 13.1, .02, 2.15, h.flush(R1, PL))] if s > 0 else []))
        c, e = ((X1, N), (X0, N)) if s > 0 else ((X0, -N), (X1, -N)); h.wall(c, e, 3.95, ez + .05, .08, TIN, [(1.0 + i * 2.5, 2.9 + i * 2.5, .25, .85, lambda w, q, t: h._win(w, q, t, PL, G, 3, 1, False)) for i in range(5)], inner="Boards_Brown")      # clerestory
    # roofs: corrugated tin with rusty sheets, vents along the ridge, skylight sheets
    h.roofs([dict(x0=X0 - .35, x1=X1 + .75, y0=-6.05, y1=6.05, z=ez, tan=tn, axis="x", ends="gg")], "corr", (TIN, TIN, RU), fascia=PL, soffit="Boards_Brown", flat=False, fh=.16)
    h.roofs([dict(x0=X0 - .3, x1=X1 + .06, y0=N, y1=S_ + .35, z=2.72, tan=.30, shed="l")], "corr", (TIN, RU, TIN), fascia=PL, soffit="Boards_Brown", flat=False, fh=.14); h.roofs([dict(x0=X0 - .3, x1=X1 + .06, y0=-S_ - .35, y1=-N, z=2.72, tan=.30, shed="r")], "corr", (TIN, TIN, RU), fascia=PL, soffit="Boards_Brown", flat=False, fh=.14)
    for x in (-3.8, 0, 3.8): h.turbine(x, 0, rz + .02, 1.5, TIN)
    # trusses and posts
    for x in (-6.55, -3.3, -.05, 3.2, 6.35):
        for s in (1, -1): h.box((.22, .22, ez), (x, s * (N - .10), ez / 2), "Pile_Wood", bevel=.012); h.beam((x, s * (N + .1), ez - .02), (x, 0, rz - .28), .14, .24, "Pile_Wood"); h.beam((x, s * 2.8, ez + .02), (x, s * 2.8, ez + (6.05 - 2.8) * tn - .15), .12, .14, "Pile_Wood", up=(1, 0, 0)); h.beam((x, s * 2.75, ez + .05), (x, .05, rz - .5), .10, .14, "Pile_Wood"); h.beam((x, s * (N - .15), 3.9), (x, s * (N - 1.3), ez - .05), .12, .14, "Pile_Wood"); h.beam((x, s * (S_ - .1), 2.72), (x, s * N, 2.72 + (S_ + .25 - N) * .30 - .12), .10, .18, "Pile_Wood"); h.box((.12, .12, 2.6), (x, s * (S_ - .18), 1.3), "Pile_Wood")
        h.beam((x, -N, ez - .10), (x, N, ez - .10), .16, .24, "Pile_Wood"); h.box((.12, .14, rz - ez), (x, 0, (rz + ez) / 2 - .2), "Pile_Wood")
    for s in (1, -1):
        for k in range(1, 5): h.beam((X0, s * (6.0 - k * 1.2), ez + k * 1.2 * tn - .10), (X1, s * (6.0 - k * 1.2), ez + k * 1.2 * tn - .10), .07, .12, "Plank_Brown")
    # big doors pushed aside on their rail, sign, lamps
    h.box((.10, 19.2, .12), (X1 + .12, 0, 4.72), D); h.box((.30, 19.4, .04), (X1 + .16, 0, 4.82), TIN); [h.box((.16, .16, 4.72), (X1 + .10, s * 9.62, 2.36), "Pile_Wood", bevel=.012) or h.beam((X1 + .02, s * 9.62, 3.6), (X1 - 1.1, s * 9.62, 2.75), .10, .12, "Pile_Wood") for s in (-1, 1)]
    for s in (1, -1):
        with h.on((X1 + .22, s * 7.65 - 1.95), (X1 + .22, s * 7.65 + 1.95), .10):
            [h.box((.29, .05, 4.45), (.15 + i * .30, .0, 2.23), R1, bevel=.006) for i in range(13)]; [h.box((3.9, .04, .20), (1.95, -.045, z), PL, bevel=.006) for z in (.25, 2.25, 4.25)]; h.beam((.1, -.045, .35), (3.8, -.045, 2.15), .16, .035, PL, up=(0, 1, 0)); h.beam((.1, -.045, 4.15), (3.8, -.045, 2.35), .16, .035, PL, up=(0, 1, 0)); [h.cyl(.10, .04, (x, -.02, 4.60), D, 14, axis="y") for x in (.6, 3.3)]
    h.box((.12, 8.6, .95), (X1 + .20, 0, 5.62), R1, bevel=.03); h.box((.14, 8.75, .06), (X1 + .20, 0, 6.12), PL, bevel=.01); h.box((.14, 8.75, .06), (X1 + .20, 0, 5.12), PL, bevel=.01); h.text("TIDEWATER BOATWORKS", .40, (X1 + .265, 0, 5.52), PL, .05); h.text("repairs · paint · haul-out", .17, (X1 + .265, 0, 5.24), "Metal_Yellow", .02)
    with h.on((X1 + .12, -N), (X1 + .12, N), 0): [h.lantern(u, 6.62 - abs(u - N) * .10, 1.3, kind="barn", y0=.0) for u in (2.6, 5.6, 8.6)]
    h.light("point", (X1 + .9, 0, 5.9), 700, "ffcf98", 8)
    # slip rails through the hall
    for y in (-1.1, 1.1): h.box((14.6, .10, .06), (.6, y, .045), RU); h.box((14.6, .045, .05), (.6, y, .09), RU)
    [h.box((.18, 2.9, .035), (-6.2 + i * 1.3, 0, .035), "Pile_Wood") for i in range(11)]
    # the boat in work: planked hull, half painted, on a cradle with wheels and stands
    with h.at((-.6, 0, 1.12)):
        b = lambda t: .74 + .26 * math.sin(math.pi * min(1, t / .5) / 2) if t < .5 else max(0., 1 - ((t - .5) / .5)**2.4); zs = lambda t: 1.35 + .75 * abs(t - .35)**1.8 * 1.6; zk = lambda t: -.30 + .22 * (1 - t)**3 + .35 * t**6
        H = Hull(h, 8.4, 2.7, b, zs, zk, "round", .13, -.05, n=40); H.build(R1, "Wood_White", "Paint_DeepBlue", "Wood_Teak", .45, .10, .20, 5, 9, transom="Wood_Teak"); H.rubrail("Wood_Teak", .04, -.02); H.deck("Wood_Teak", 0, H.x2t(-3.6)); H.deck("Wood_Teak", H.x2t(-3.6), H.x2t(.2), lambda t: H.edge(t).y - .30, m=2); f = H.deck("Wood_Teak", H.x2t(.2), 1)
        T = np.linspace(H.x2t(-3.6), H.x2t(.2), 9)
        for g in (1, -1): V = [q for t in T for q in ((H.edge(t).x, g * (H.edge(t).y - .32), .55), (H.edge(t).x, g * (H.edge(t).y - .30), H.f(t, H.edge(t).y - .3)))]; h.add(V, [((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if g > 0 else (2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i)) for i in range(8)], "Plank_Brown")
        h.add([q for t in T for q in ((H.edge(t).x, -(H.edge(t).y - .32), .55), (H.edge(t).x, H.edge(t).y - .32, .55))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(8)], "Plank_Brown"); w0 = H.edge(T[-1]).y - .3; h.quad((.2, -w0, .55), (.2, -w0, 1.42), (.2, w0, 1.42), (.2, w0, .55), "Plank_Brown"); w1 = H.edge(T[0]).y - .3; h.quad((-3.6, w1, .55), (-3.6, w1, 1.45), (-3.6, -w1, 1.45), (-3.6, -w1, .55), "Plank_Brown")
        zc = 1.42; h.box((1.75, 1.55, .85), (.95, 0, zc + .40), PL, bevel=.02); [h.quad(*( [(1.835, -.6 + i * .42, zc + .42), (1.835, -.22 + i * .42, zc + .42), (1.835, -.22 + i * .42, zc + .74), (1.835, -.6 + i * .42, zc + .74)]), G) for i in range(3)]; [h.poly([(x + (.02 if g > 0 else .38) - .0, g * .782, zc + .42), (x + (.38 if g > 0 else .02), g * .782, zc + .42)][::-1] + [(x + (.02 if g > 0 else .38), g * .782, zc + .74), (x + (.38 if g > 0 else .02), g * .782, zc + .74)] if False else ([(x + .40, g * .782, zc + .42), (x, g * .782, zc + .42), (x, g * .782, zc + .74), (x + .40, g * .782, zc + .74)] if g > 0 else [(x, g * .782, zc + .42), (x + .40, g * .782, zc + .42), (x + .40, g * .782, zc + .74), (x, g * .782, zc + .74)]), G) for x in (.25, .85) for g in (1, -1)]; h.box((1.95, 1.72, .06), (.95, 0, zc + .86), "Wood_Teak", bevel=.02)
        for g in (1, -1): [h.box((.55, .012, .05), (-2.6 + i * .8, g * (H.half(-2.6 + i * .8, .95) + .004), .95), "Plank_Brown", yaw=-g * 3) for i in range(0)]
    for x in (-3.6, -.6, 2.2):                                                    # cradle
        h.box((.22, 2.9, .22), (x, 0, .33), RU); [h.cyl(.16, .10, (x, y, .22), D, 16, axis="y") for y in (-1.1, 1.1)]
        for s in (1, -1): yy = 1.42 if x < 2 else 1.05; h.box((.14, .14, 1.25), (x, s * yy, .95), RU); h.box((.36, .08, .30), (x, s * (yy - .12), 1.55), R1, bevel=.02); h.beam((x, s * yy, .45), (x, s * .35, .95), .10, .10, RU, up=(1, 0, 0))
    h.box((6.6, .16, .16), (-.6, 0, .52), RU); [h.box((.3, .3, .28), (x, 0, .72), "Pile_Wood") for x in (-3.4, -1.5, .6, 2.4)]
    # scaffold plank on trestles, ladder, paint, workbench with tools, timber rack, hoist
    for x in (-2.7, 1.0):
        for s in (1, -1): h.beam((x + s * .30, 2.15, .02), (x + s * .05, 2.15, 1.08), .06, .06, "Wood_Teak", up=(0, 1, 0)); h.beam((x + s * .30, 2.85, .02), (x + s * .05, 2.85, 1.08), .06, .06, "Wood_Teak", up=(0, 1, 0))
        h.box((.14, 1.0, .07), (x, 2.5, 1.10), "Wood_Teak")
    [h.plank((-3.4, 2.25 + i * .27, 1.18), (1.7, 2.25 + i * .27, 1.18), .25, .04, "Plank_Brown") for i in range(3)]
    for i, (x, c) in enumerate(((-2.2, R1), (-1.95, "Paint_DeepBlue"), (-1.0, PL))): h.cyl(.09, .20, (x, 2.5, 1.18), TIN, 14); h.cyl(.082, .006, (x, 2.5, 1.38), c, 14); h.tube([(x - .09, 2.5, 1.36), (x, 2.5, 1.48), (x + .09, 2.5, 1.36)], .004, D, 4)
    A, B_ = Vector((2.7, 1.62, 0)), Vector((2.15, 1.12, 2.75)); d_ = (B_ - A)
    for s in (-1, 1): o = Vector((d_.y, -d_.x, 0)).normalized() * .2 * s; h.beam(A + o, B_ + o, .07, .035, "Wood_Teak")
    for i in range(1, 10): p = A + d_ * (i / 10); o = Vector((d_.y, -d_.x, 0)).normalized() * .2; h.tube([p - o, p + o], .016, "Wood_Teak", 6)
    with h.at((-5.7, -4.6, 0), 0) if False else h.at((-3.0, -8.9, 0), 90):               # workbench along the right aisle wall
        h.box((.75, 5.0, .08), (0, 0, .90), "Wood_Teak", bevel=.01); [h.box((.09, .09, .86), (a * .30, b, .43), "Pile_Wood") for a in (-1, 1) for b in (-2.4, 0, 2.4)]; h.box((.6, 4.8, .04), (0, 0, .25), "Plank_Brown"); h.box((.03, 4.6, .95), (-.52, 0, 1.60), "Plank_Brown")
        for i in range(12): y = -2.1 + i * .37; L = (.32, .24, .42, .28)[i % 4]; h.box((.02, .028, L), (-.49, y, 1.62), "Wood_Teak" if i % 3 else R1); h.box((.03, .11 if i % 2 else .05, .10), (-.49, y, 1.62 + L / 2), TIN, bevel=.008)
        h.box((.22, .16, .16), (.22, 1.9, 1.02), "Paint_DeepBlue", bevel=.02); h.box((.10, .22, .12), (.34, 1.9, 1.06), "Paint_DeepBlue", bevel=.015); h.crate(.0, -1.2, 80, (.45, .3, .2), "Wood_Teak", .94); [h.cyl(.07, .16, (-.15 + (i % 2) * .16, .3 + i * .17, .94), (R1, PL, "Metal_Yellow", TIN)[i % 4], 12) for i in range(5)]; h.crate(.05, .9, 90, (.5, .4, .3), "Wood_Teak", .27)
        h.box((.12, 2.4, .06), (.0, 0, 2.62), D); h.box((.08, 2.3, .03), (.0, 0, 2.58), "Lamp_Inside")
    h.light("point", (-3.0, -8.5, 2.35), 650, "ffe6c4", 7)
    for z in (.55, 1.15, 1.75):                                                     # timber rack along the left aisle
        for x in (-4.6, -1.6, 1.4): h.beam((x, 8.0, z), (x, 9.55, z + .04), .08, .10, "Pile_Wood")
        for i in range(7): h.box((6.4 - .5 * (i % 3), .16, .045), (-1.6 + .2 * (i % 2), 8.15 + i * .19, z + .08 + (i % 2) * .0), ("Wood_Teak", "Plank_Brown", "Plank_Grey")[i % 3], bevel=.005); (i < 4) and h.box((6.0, .16, .045), (-1.5, 8.25 + i * .2, z + .135), "Wood_Teak")
    for x in (-4.6, -1.6, 1.4): h.box((.12, .12, 2.3), (x, 7.95, 1.15), "Pile_Wood")
    h.prop("kayak", (4.4, 8.4, .03), 0); h.prop("boat_engine", (4.3, -6.4, .03), 30); h.prop("tool_chest", (-5.9, -6.3, .03), 0); h.prop("oil_drum", (5.6, -7.0, .03), 0); h.prop("oil_drum", (5.75, 6.5, .03), 0); h.prop("tyre_stack", (5.7, 7.4, .03), 0); h.prop("crab_traps", (6.0, -8.6, .03), 10)
    h.tube([(-2.4, 0, ez - .24), (-2.4, 0, ez - .5)], .02, D, 6); h.box((.26, .22, .30), (-2.4, 0, ez - .62), "Metal_Yellow", bevel=.03); [h.tube([(-2.4, .06 * s, ez - .76), (-2.4, .06 * s, 3.55)], .012, D, 5) for s in (-1, 1)]; h.tube([(-2.4, 0, 3.55), (-2.4, 0, 3.40), (-2.4, .06, 3.33), (-2.4, 0, 3.27), (-2.4, -.05, 3.32)], .018, D, 6)
    for x in (-4.9, 1.6):                                                          # hanging lamps
        for y in ((-2.6, 2.6)): h.tube([(x, y, ez - .1), (x, y, 4.35)], .008, D, 4); h.lathe([(.30, 4.02), (.28, 4.06), (.12, 4.22), (.05, 4.34), (0, 4.36)], (x, y, 0), D, 18); h.lathe([(0, 4.24), (.10, 4.20), (.27, 4.06)], (x, y, 0), D, 18); h.lathe([(0, 4.02), (.06, 4.05), (.07, 4.12), (.04, 4.18)], (x, y, 0), "Lamp_Inside", 12); h.light("spot", (x, y, 4.0), 1500, "ffe0b4", 9, 110)
    h.twoside([(-6.6, -4.6, 4.3), (-6.6, -3.2, 4.4), (-6.55, -3.3, 1.6), (-6.5, -4.4, 1.4)], [(0, 3, 2, 1)], "Fabric_White", .01); h.tube([(-6.6, -4.8, 4.36), (-6.6, -3.0, 4.44)], .03, "Wood_Teak", 6); h.rope([(-6.62, 1.0, 2.95), (-6.62, 2.2, 2.75)], .02)
    [h.tube([(-6.6 + .03 * i, 2.75 + .22 * math.cos(q), 2.05 + .30 * math.sin(q)) for q in np.linspace(0, 6.283, 17)[:-1]], .018, "Rope", 6, closed=True) for i in range(4)]
    # outside: back door frame, lamp, bins, pipes, gas, propped oars, notice board, meter
    with h.on((X0, N), (X0, -N), 0):
        [h.box((.12, .08, 2.42), (x, -.02, 1.2), R1) for x in (1.04, 2.21)]; h.box((1.4, .10, .14), (1.62, -.02, 2.42), R1); h.lantern(1.62, 2.80, 1.1, kind="barn", real=520); h.poster("notes", 1.15, (2.95, -.05, 1.55), -90, R1); h.meter(9.5, 1.45, 3.6, TIN); h.text("OFFICE + YARD", .16, (1.62, -.09, 2.56 + .0), PL, .02, -90) if False else None; h.bench(6.5 - .3, -.45, -90, 1.7, "Wood_Teak")
        for x in (10.6, 11.0): h.tank(x, -.25, .17, 1.0, TIN)
    with h.on((X0, S_), (X0, N), 0): h.spout(.1, 2.62, .32, mat=TIN); h.box((1.1, .5, .7), (3.4, -.35, .35), "Pile_Wood", bevel=.02)
    h.point("door", X0 - .5, 3.98, .03, 180); h.point("front", X1 + 1.2, 0, .03, 0); h.point("work", -3.0, -8.0, .03, -90); h.point("boat", -.6, 0, 1.7, 0); h.point("ladder", 3.0, 1.9, .03, -140)
    V = [("front", (19, -8, 2.0), (0, 0, 3.4), 26), ("left", (15, 15, 9), (0, 0, 2.6), 28), ("in", (6.0, 3.9, 1.8), (-3.5, -1.5, 2.2), 16), ("back", (-17, -10, 7), (0, 0, 3), 28), ("bench", (.8, -5.6, 1.8), (-5.0, -8.9, 1.3), 18), ("in2", (-5.6, 4.2, 1.9), (3, -1, 2.4), 16)]
    h.finish(views=V, person=[(7.6, 2.2), (-4.6, 3.9, .03)])
