"""Villa A: white modern villa of interlocking boxes with a roof terrace. Villa B: Mediterranean villa with tower and arcade."""
from common import *


def villa_a():
    h = Home("villa_a"); W, K, D, G, C = "Stucco_White", "Stucco_Charcoal", "Metal_Dark", "Glass_Window", "Concrete_Smooth"; h.alias.update(Trim_White=W, Flower_Magenta="Leaf_Light", Wood_Dark="Timber_Teak", Wood_Teak="Timber_Teak", Metal_White=W); F, U, Z = .30, 3.65, 7.15

    def glaze(cols, y=.10, fw=.05, rows=1, top=0.0):                        # slim dark frames, deep glass
        def f(w, q, t):
            h._win(w, q, t, D, G, cols, rows, False, fw, y)
        return f
    # ground floor: living room set back under the big upper box, coral coloured shadow gap below
    lo = [(4.4, -10.2), (4.4, 2.6), (-6.4, 2.6), (-6.4, -10.2)]
    h.shell(lo, F, U - .35, W, {0: [(.5, 7.6, .02, 2.95, glaze(5)), (8.6, 12.3, .9, 2.95, glaze(3))], 2: [(.6, 5.8, .02, 2.75, h.slider(4, D)), (7.0, 12.2, .02, 2.75, h.slider(4, D))], 3: [(1.0, 2.4, 1.6, 2.7, glaze(1)), (4.0, 7.2, .9, 2.7, glaze(2))]}, .25)
    h.prism([(6.9, -10.6), (6.9, 5.8), (-8.9, 5.8), (-8.9, -10.6)], 0, F, C, bevel=.02)                       # plinth terrace
    h.box((15.6, .02, .05), (-1.0, -10.62, F - .1), "Lamp_Warm") if False else None
    # upper floor: thick white frame, deep loggia at the front, teak screen
    X0, X1, Y0, Y1 = -7.0, 6.9, -10.8, 2.5
    h.box((X1 - X0, Y1 - Y0, .35), ((X0 + X1) / 2, (Y0 + Y1) / 2, U - .175), W, bevel=.015); h.box((X1 - X0, Y1 - Y0, .42), ((X0 + X1) / 2, (Y0 + Y1) / 2, Z + .10), W, bevel=.015)
    for y in (Y0 + .16, Y1 - .16): h.box((X1 - 4.9, .32, Z - U), ((X1 + 4.9) / 2, y, (Z + U) / 2), W)
    up = [(4.9, Y0), (4.9, Y1), (X0 + .9, Y1), (X0 + .9, Y0)]
    h.shell(up, U, Z - .08, W, {0: [(.32, 4.9, .02, 3.2, glaze(3)), (5.0, 9.2, .02, 3.2, h.slider(3, D)), (9.3, 13.0, .02, 3.2, glaze(3))], 1: [(3.5, 5.0, 1.0, 2.9, glaze(1))], 2: [(.9, 5.4, .02, 2.9, h.slider(3, D)), (6.2, 7.2, 1.3, 2.9, glaze(1)), (8.2, 12.6, .02, 2.9, h.slider(3, D))], 3: [(1.2, 2.2, .6, 3.0, glaze(1)), (4.6, 8.4, 1.9, 3.0, glaze(3))]}, .25)
    for y in (Y0 + .16, Y1 - .16): h.box((.95, .32, Z - U), (X0 + .48, y, (Z + U) / 2), W)
    n = 30; [h.box((.09, .05, Z - U), (6.72, Y0 + .42 + i * .125, (Z + U) / 2), "Wood_Teak", faces="XxYy") for i in range(n)]                     # vertical slats, right third
    for z in (U + .08, Z - .10): h.box((.05, n * .125, .06), (6.66, Y0 + .36 + n * .0625, z), D)
    h.railing([(6.78, Y0 + .4 + n * .125, U), (6.78, Y1 - .34, U)], 1.0, D, "glass"); h.railing([(X0 + .08, Y1 - .34, U), (X0 + .08, Y0 + .34, U)], 1.0, D, "glass")
    h.box((.10, 12.4, .02), (6.1, (Y0 + Y1) / 2, Z - .112), "Lamp_Warm"); h.box((.10, 12.4, .02), (5.7, (Y0 + Y1) / 2, U - .358), "Lamp_Warm")
    h.pot(5.6, 1.6, .28, .55, C, "palm", U, 1.2); h.box((.8, 1.7, .32), (5.75, -2.9, U + .16), W, bevel=.03); h.box((.76, 1.64, .12), (5.75, -2.9, U + .38), "Fabric_White", bevel=.04); h.box((.2, 1.64, .45), (5.42, -2.9, U + .56), "Fabric_White", bevel=.05)
    # stair tower between the boxes, tall slot window, pivot door under a slab
    T = [(3.0, 2.5), (3.0, 5.7), (-3.6, 5.7), (-3.6, 2.5)]
    h.shell(T, F, 8.0, K, {0: [(.35, 1.85, .02, 2.75, pivot(h, "Wood_Teak")), (1.95, 2.55, .02, 2.75, glaze(1)), (1.15, 2.25, 3.55, 7.1, glaze(1, rows=4))], 1: [(1.0, 2.0, U - F, U - F + 2.2, h.slider(1, D))], 2: [(.9, 2.3, .8, 6.9, glaze(1, rows=5))]}, .25)
    h.prism(T, 7.75, 7.78, "Roof_Gravel"); h.band(T, 7.96, .07, D, .03); h.sweep([(-.28, 0), (.05, 0), (.05, .05), (-.28, .05)], [(*p, 8.0) for p in T], D, True); h.box((2.5, 3.4, .16), (4.2, 4.05, 3.24), W, bevel=.015); h.box((1.7, .06, .02), (4.2, 3.3, 3.15), "Lamp_Warm"); h.box((1.7, .06, .02), (4.2, 4.8, 3.15), "Lamp_Warm")
    with h.on(T[0], T[1], F): h.text("AURORA", .20, (2.35 - .05, -.02, 3.02 - .28), D, .03, -90) if False else None
    h.text("AURORA", .26, (3.03, 4.1, 3.62 - .0), "Lamp_Warm", .035) if False else None
    for i in range(3): h.box((.52, 2.5, .10), (7.18 + i * .56 - .02, 4.0, F - .05 - i * .10), C, bevel=.012) if i else None
    h.box((.55, 2.5, .10), (7.1, 4.0, .20), C, bevel=.012); h.box((.55, 2.5, .10), (7.62, 4.0, .10), C, bevel=.012); h.box((1.3, .9, .018), (3.9, 3.6, F + .009), D)
    h.light("point", (4.4, 4.05, 2.7), 700, "ffcf98", 7); h.light("point", (5.8, -4.0, 3.0), 700, "ffcf98", 8); h.light("point", (6.0, -4.0, Z - .5), 600, "ffcf98", 8)
    # stone garden wall with the name, letter slot; basin with water in front of the living room
    h.box((.32, 4.4, 1.35), (8.6, -.35 - 1.6, .675), W, bevel=.012); h.box((.36, 4.5, .05), (8.6, -1.95, 1.37), D); h.text("VILLA AURORA", .22, (8.765, -1.95, .80), D, .03); h.text("12", .30, (8.765, -.35, .36), D, .03) if False else None; h.box((.02, .36, .06), (8.765, -.25, 1.12), D); h.box((.04, 3.9, .03), (8.79, -1.95, 1.27), "Lamp_Warm")
    h.box((2.0, 6.6, .42), (8.0, -7.0, .10), C, bevel=.02) if False else None
    bx0, bx1, by0, by1 = 7.0, 8.75, -10.4, -4.4
    for q in (((bx0 + bx1) / 2, by0, bx1 - bx0 + .2, .2), ((bx0 + bx1) / 2, by1, bx1 - bx0 + .2, .2), (bx0, (by0 + by1) / 2, .2, by1 - by0), (bx1, (by0 + by1) / 2, .2, by1 - by0)): h.box((q[2], q[3], .40), (q[0], q[1], .2), C, bevel=.015)
    h.quad((bx0, by0, .12), (bx1, by0, .12), (bx1, by1, .12), (bx0, by1, .12), D); h.quad((bx0, by0, .33), (bx1, by0, .33), (bx1, by1, .33), (bx0, by1, .33), "Water_Pool")
    for y in (-9.4, -7.4, -5.4): h.lathe([(.22, .10), (.42, .52), (.45, .58), (.40, .58), (.20, .2), (0, .2)], (7.9, y, 0), W, 24); h.leaves([(7.9, y, .72), (7.8, y + .1, .66), (8.0, y - .1, .68)], 200, .10, .28, long=2.6); [h.frond((7.9, y, .5), q * 1.9, h.r.uniform(.6, .85), .8, 1.3, 9) for q in range(6)]
    # garage with terrace on its roof
    g = [(6.6, 6.2), (6.6, 10.7), (-6.6, 10.7), (-6.6, 5.7), (3.0, 5.7), (3.0, 6.2)]; g = [(6.6, 5.7), (6.6, 10.7), (-6.6, 10.7), (-6.6, 5.7)]
    h.shell(g, 0, U - .30, W, {0: [(1.45, 4.75, .04, 2.75, slat_garage(h, "Wood_Teak"))], 1: [(2.0, 5.2, 2.2, 2.8, glaze(3)), (8.6, 10.6, 1.0, 2.8, glaze(2))], 2: [(.8, 4.2, .06, 2.75, h.slider(3, D))]}, .25, skip=(3,)); h.wall((3.0, 5.7), (6.6, 5.7), 0, U - .3, .2, W)
    h.box((13.7, 5.3, .32), (0, 8.25, U - .16), W, bevel=.015); h.pavers(-6.6, 6.6, 5.75, 10.65, U + .035, .8, (C,), base=D)
    with h.on(g[0], g[1], 0): h.box((.10, .05, 2.5), (.45, -.03, 1.75), "Lamp_Warm") if False else None; [h.box((.09, .16, .30), (u, -.08, 2.0), D, bevel=.01) or h.box((.05, .02, .24), (u, -.165, 2.0), "Lamp_Warm") for u in (1.2, 4.88)]; h.text("12", .34, (.62, -.01, 1.75), D, .03, -90)
    R_ = [(-6.75, 5.8, U + .03), (-6.75, 10.8, U + .03), (6.75, 10.8, U + .03), (6.75, 5.75, U + .03), (3.1, 5.75, U + .03)]; R_ = R_[1:]; h.railing(R_, 1.02, D, "glass")
    h.box((.5, 4.4, .45), (6.3, 8.3, U + .22), C, bevel=.015); [h.leaves([(6.45, 6.4 + i * .42, U + .55), (6.75, 6.4 + i * .42, U + .35)], 90, .085, .26, gravity=.5) for i in range(10)]
    # terrace: pergola, outdoor sofa, fire table, bar, loungers
    for x in (-1.2, -5.9):
        for y in (6.1, 10.35): h.box((.12, .12, 2.5), (x, y, U + 1.28), D)
        h.box((.12, 4.4, .16), (x, 8.22, U + 2.58), D)
    for i in range(20): h.box((4.9, .05, .14), (-3.55, 6.12 + i * .222, U + 2.72), "Wood_Teak", faces="XxYyZz")
    for c, s in (((-5.3, 8.3), (.85, 3.2)), ((-3.9, 10.0), (2.6, .8))): h.box((*s, .22), (*c, U + .18), "Wood_Teak", bevel=.015); h.box((s[0] - .06, s[1] - .06, .18), (*c, U + .38), "Fabric_White", bevel=.05)
    h.box((.18, 3.1, .42), (-5.64, 8.3, U + .62), "Fabric_White", bevel=.06); h.box((2.5, .18, .42), (-3.9, 10.3, U + .62), "Fabric_White", bevel=.06); h.box((1.2, 1.2, .36), (-3.6, 8.2, U + .2), C, bevel=.03); h.box((.7, .16, .02), (-3.6, 8.2, U + .39), D); h.lathe([(.05, 0), (.07, .06), (.02, .22), (0, .26)], (-3.6, 8.2, U + .39), "Lamp_Warm", 8)
    h.box((.6, 2.4, 1.08), (1.4, 9.4, U + .57), "Wood_Teak", bevel=.01); h.box((.8, 2.6, .05), (1.4, 9.4, U + 1.13), C, bevel=.01); [h.cyl(.17, .05, (2.25, 8.6 + i * .8, U + .75), "Wood_Teak", 14) or h.cyl(.025, .72, (2.25, 8.6 + i * .8, U + .04), D, 8) or h.cyl(.18, .02, (2.25, 8.6 + i * .8, U + .035), D, 14) for i in range(3)]
    h.prop("sunlounger", (4.4, 7.2, U + .04), 0); h.prop("sunlounger", (4.4, 8.6, U + .04), 0); h.bulbs([(-1.2, 6.1, U + 2.45), (-1.2, 10.35, U + 2.45)], .2, .4); h.light("point", (-3.6, 8.2, U + 2.2), 500, "ffc98a", 7)
    # back: floating stair up to the terrace, pool terrace steps, furniture, planter
    n, r_, s = 19, (U - F) / 19, .275; y0 = 6.3 - n * s
    for i in range(n): h.box((1.1, .31, .07), (-7.75, y0 + (i + .5) * s, F + (i + 1) * r_ - .035), C, bevel=.01)
    h.beam((-7.75, y0 + .1, F + .02), (-7.75, 6.3, U - .12), .16, .22, D); h.box((1.75, 1.3, .16), (-7.42, 6.95, U - .045), C, bevel=.01); h.railing([(-8.22, y0 + .2, F + .2), (-8.22, 6.35, U + .04), (-8.22, 7.55, U + .04), (-6.7, 7.55, U + .04)], 1.0, D, "glass"); h.railing([(-6.75, 7.6, U + .04), (-6.75, 10.8, U + .04)], 1.02, D, "glass"); h.box((.14, .14, U - .1), (-8.1, 7.4, (U - .1) / 2), D)
    for i in range(1): h.box((.45, 14.0, .15), (-9.1, -3.0, .075), C, bevel=.012)
    for y in (-8.6, -6.9): h.prop("sunlounger", (-7.9, y, F), 180)
    h.box((1.0, 2.2, .06), (-7.7, -2.4, F + .72), "Wood_Teak", bevel=.01); [h.box((.07, .07, .70), (-7.7 + a * .42, -2.4 + b * .98, F + .35), D) for a in (-1, 1) for b in (-1, 1)]
    for a in (-1, 1):
        for b in (-.65, 0, .65): x = -7.7 + a * .78; h.box((.46, .46, .05), (x, -2.4 + b, F + .44), "Fabric_White", bevel=.015); h.box((.05, .46, .46), (x + a * .22, -2.4 + b, F + .68), "Fabric_White", bevel=.015); [h.box((.03, .03, .42), (x + p * .2, -2.4 + b + q * .2, F + .21), D) for p in (-1, 1) for q in (-1, 1)]
    with h.on(lo[2], lo[3], F): h.lantern(6.4, 2.0, kind="globe", real=420) if False else [h.box((.09, .14, .3), (u, -.07, 1.95), D, bevel=.01) or h.box((.05, .02, .24), (u, -.145, 1.95), "Lamp_Warm") for u in (6.4, 12.5)]
    with h.on(lo[3], lo[0], 0): h.box((2.2, 1.0, .08), (1.6, -.0 - .55, .34), C) if False else None; h.meter(9.6, 1.5, 3.2); h.vent(8.6, 2.9, .5, .25, "Metal_Grey")
    # roofs: gravel, parapets, solar panels, units, hatch, ducts, skylight
    h.quad((X0 + .1, Y0 + .1, Z + .32), (X1 - .1, Y0 + .1, Z + .32), (X1 - .1, Y1 - .1, Z + .32), (X0 + .1, Y1 - .1, Z + .32), "Roof_Gravel"); h.band([(X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0)], Z + .28, .20, W, .02)
    [h.box((X1 - X0, .16, .2), ((X0 + X1) / 2, y, Z + .38), W, bevel=.01) for y in (Y0 + .08, Y1 - .08)]; [h.box((.16, Y1 - Y0, .2), (x, (Y0 + Y1) / 2, Z + .38), W, bevel=.01) for x in (X0 + .08, X1 - .08)]
    for i in range(6):
        with h.at((-3.2 + (i % 2) * 2.0, -8.6 + (i // 2) * 1.35, Z + .55), 0, 0, 14): h.box((1.75, 1.05, .04), (0, 0, 0), D); [h.box((.012, 1.0, .006), (-.8 + q * .2, 0, .022), "Metal_Grey") for q in range(9)]; [h.box((.05, .05, .3), (a * .7, .4, -.15), "Metal_Grey") for a in (-1, 1)]
    h.prop("ac_unit", (3.4, .9, Z + .33), 0); h.prop("ac_unit", (3.4, -.4, Z + .33), 0); h.tube([(2.9, .9, Z + .6), (1.2, .9, Z + .6), (1.2, .9, Z + .3)], .10, "Metal_Grey", 10); h.box((1.0, 1.0, .35), (-5.4, .6, Z + .5), W, bevel=.02); h.box((1.1, 1.1, .05), (-5.4, .6, Z + .69), "Metal_Grey", bevel=.01)
    h.box((2.2, 1.2, .3), (2.6, -6.4, Z + .45), D); h.quad((1.55, -6.95, Z + .61), (3.65, -6.95, Z + .61), (3.65, -5.85, Z + .61), (1.55, -5.85, Z + .61), D); h.pipevent(-1.0, -1.0, Z + .3, .5, .06, "Metal_Grey"); h.dish(-6.0, -9.6, Z + .62, 180, mat="Metal_Grey")
    # garden
    h.hedge(7.1, 7.75, 9.95 + .6, 10.9, 0, .8, 10) if False else None
    for x, y, r, q in ((7.4, 2.0, .42, .65), (7.45, 1.15, .36, .5), (7.25, 5.75, .36, .55), (-6.9, 10.95, .45, .8), (-3.0, 11.0, .42, .7)): h.shrub(x, y, r, q)
    for x, y in ((1.5, -11.1), (-1.6, -11.1), (-4.7, -11.1)): h.shrub(x, y, .45, .9)
    h.bin(-6.95, 9.7, 180, D); h.point("door", 3.7, 3.6, F, 0); h.point("car_in", 7.2, 8.8, .04, 0); h.point("terrace", 3.0, 7.6, U + .04, 0); h.point("back", -8.3, -4.6, F, 180); h.point("seat_1", -5.2, 8.6, U + .5, 0); h.point("stairs", -7.75, y0 - .4, F, 90)
    V = [("front", (24, -9, 2.4), (0, -.8, 3.4), 27), ("left", (19, 17, 9), (0, 0, 2.6), 27), ("close", (11.8, 1.5, 1.7), (2, 3.6, 2.6), 20), ("back", (-19, -14, 9), (0, 0, 2.6), 27), ("terr", (6.0, 6.1, U + 1.7), (-5, 9.0, U + .9), 18), ("pool", (-13, 3.4, 1.7), (-4, -1, 2.6), 20)]
    h.finish(views=V, person=[(8.2, 5.2), (5.2, 9.6, U + .04), (-8.4, -.6, F)])


def pivot(h, mat):
    def f(w, q, t):
        y = .14; h.box((w, .1, .06), (w / 2, y, q - .03), "Metal_Dark"); [h.box((.05, .1, q), (x, y, q / 2), "Metal_Dark") for x in (.025, w - .025)]; n = 9
        for i in range(n): h.box((w - .12, .05, (q - .1) / n - .008), (w / 2, y + .01, .02 + (q - .1) * (i + .5) / n), mat, bevel=.004)
        h.box((.05, .05, 1.7), (w - .26, y - .075, 1.25), "Metal_Dark", bevel=.008); [h.box((.03, .06, .03), (w - .26, y - .04, z), "Metal_Dark") for z in (.6, 1.9)]; h.box((.07, .02, .16), (w - .12, y - .02, 1.08), "Metal_Dark", bevel=.004)
    return f


def slat_garage(h, mat):
    def f(w, q, t):
        y = .16; h.box((w, .03, q), (w / 2, y + .03, q / 2), "Metal_Dark", faces="y"); n = int(q / .13)
        for i in range(n): h.box((w - .06, .035, q / n - .016), (w / 2, y, q * (i + .5) / n), mat, bevel=.004)
        for x in (.02, w - .02): h.box((.04, .1, q), (x, y - .01, q / 2), "Metal_Dark")
    return f


def villa_b():
    from house_e import arch_win, grille, iron_rail
    h = Home("villa_b"); h.tile_n = 6; W, S, TR, GR, CL = "Stucco_Butter", "Stone_Cream", "Wood_Dark", "Paint_Shutter", ("Clay_A", "Clay_B"); h.alias.update(Trim_White=S, Metal_Grey="Metal_Dark", Trim_Aluminium="Metal_Dark", Concrete_Smooth=S, Metal_White=S, Clay_C="Clay_B"); F, U, Z = .32, 3.75, 6.75; tn = .32

    def stonewin(cols=2, rows=3, sh=True, grill_=False, ped=False):         # window in a moulded stone frame
        s = h.sash(cols, 2, units=1, frame=TR, case=S, cw=.13, proud=.045, shutters=GR if sh else None, sw=.42)
        def f(w, q, t):
            s(w, q, t); grill_ and grille(h, w, q)
            if ped: h.add([(-.25, -.14, q + .20), (w + .25, -.14, q + .20), (w / 2, -.14, q + .55), (-.25, 0, q + .20), (w + .25, 0, q + .20), (w / 2, 0, q + .55)], [(0, 1, 2), (1, 4, 5, 2), (3, 0, 2, 5), (0, 3, 4, 1)], S)
        return f
    arched = lambda rise, cols=2, rows=3: h.arch(rise, W, then=arch_win(h, rise, cols, TR, rows=rows), trim=S, tw=.14, tout=.045, key=True)

    def french(rise):
        def g(w, q, t):
            from house_e import half_moon
            h.slider_french(TR, case=False)(w, q - rise, t); half_moon(h, w, q, rise, t)
        return h.arch(rise, W, then=g, trim=S, tw=.14, tout=.045, key=True)
    # main block
    M = [(0, -6.2), (0, 5.0), (-9.0, 5.0), (-9.0, -6.2)]
    h.shell(M, F, U, W, {0: [(1.2, 2.6, .5, 2.7, arched(.7)), (4.7, 6.5, .02, 2.95, h.arch(.9, W, then=h.plank_door(TR, "Metal_Dark", rise=.9, double=True), trim=S, tw=.2, tout=.07, key=True)), (8.6, 10.0, .5, 2.7, arched(.7))], 1: [(5.6, 6.8, .8, 2.4, stonewin())], 2: [(1.0, 1.95, .02, 2.2, h.flush(GR, TR, glass=.7)), (3.2, 5.0, .02, 2.8, french(.9)), (5.8, 7.6, .02, 2.8, french(.9)), (9.0, 10.2, .8, 2.4, stonewin())], 3: [(1.0, 2.2, .8, 2.4, stonewin(grill_=True)), (4.2, 5.4, .8, 2.4, stonewin(grill_=True))]}, .3)
    h.shell(M, U, Z, W, {0: [(.8, 2.0, .7, 2.3, stonewin(ped=True)), (3.1, 4.3, .02, 2.45, french(.6)), (5.0, 6.2, .02, 2.45, french(.6)), (6.9, 8.1, .02, 2.45, french(.6)), (9.2, 10.4, .7, 2.3, stonewin(ped=True))], 1: [(1.2, 2.3, .7, 2.3, stonewin()), (4.2, 4.9, 1.2, 2.3, stonewin(1, 2, False)), (6.6, 7.7, .7, 2.3, stonewin())], 2: [(1.0, 2.1, .7, 2.3, stonewin()), (4.6, 6.4, .02, 2.55, french(.9)), (8.9, 10.0, .7, 2.3, stonewin())], 3: [(1.0, 2.2, .7, 2.3, stonewin()), (4.4, 5.3, .9, 2.3, stonewin(2, 2, False))]}, .3)
    h.band(M, 0, F, S, .04); h.band(M, U - .10, .18, S, .06); h.band(M, Z - .20, .22, S, .09)
    h.roofs([dict(x0=-9.6, x1=.62, y0=-6.8, y1=5.6, z=Z + .12, tan=tn)], "barrel", CL, soffit=S, fascia=S, fh=.14, gutters="b", gmat="Metal_Dark")
    for i, (a, b) in enumerate(zip(M, M[1:] + M[:1])):                        # corbels under the eaves
        L = math.hypot(b[0] - a[0], b[1] - a[1]); m = round(L / .7)
        with h.on(a, b, Z - .02): [h.box((.13, .46, .13), (.2 + (L - .4) * k / m, -.24, -.02), S, bevel=.03) for k in range(m + 1)]
    # arcade: five arches on round columns, balustraded terrace above
    X = 3.6; y0, y1 = -5.2, 4.9; n = 5; g = (y1 - y0) / n; sp = 2.25
    h.prism([(X + .35, y0 - .1), (X + .35, y1 + .35), (0, y1 + .35), (0, y0 - .1)], 0, F, S, bevel=.02); h.pavers(.02, X + .1, y0, y1 + .1, F + .004, .42, ("Tiles_Luna",), base=S, t=.004)
    h.wall((X, y0), (X, y1), F + sp, U - .04, .36, W, [(i * g + .16, (i + 1) * g - .16, 0, (g - .32) / 2, h.arch((g - .32) / 2, W, trim=S, tw=.13, tout=.04, key=True)) for i in range(n)])
    h.wall((X, y1 + .0), (0, y1 + .0), F + sp, U - .04, .36, W, [(.42, 3.3, 0, .98, h.arch(.98, W, trim=S, tw=.13, tout=.04))]); [h.quad((X - .36, max(y0, y0 + i * g - .16), F + sp), (X - .36, min(y1, y0 + i * g + .16), F + sp), (X, min(y1, y0 + i * g + .16), F + sp), (X, max(y0, y0 + i * g - .16), F + sp), S) for i in range(n + 1)]
    for i in range(n + 1):
        y = y0 + i * g; y = min(y1 - .17, max(y0 + .17, y)); h.post(X - .18, y, F, F + sp, S, "round", .27); h.lathe([(.15, 0), (.20, .10), (.16, .13)], (X - .18, y, F + sp - .22), S, 16)
    h.post(.2, y1 - .18, F, F + sp, S, "round", .27)
    h.box((X + .10, y1 - y0 + .25, .24), (X / 2 + .05, (y0 + y1) / 2 + .1, U - .12), S, bevel=.02); h.band([(X + .02, y0), (X + .02, y1 + .12), (0, y1 + .12)], U - .32, .14, S, .07, closed=False); h.pavers(.02, X - .1, y0 + .1, y1, U + .02, .42, CL, base=S)
    h.stone_rail([(X - .10, y0 + .1), (X - .10, y0 + g), (X - .10, y0 + 2 * g), (X - .10, y0 + 3 * g), (X - .10, y0 + 4 * g), (X - .10, y1 - .05), (.1, y1 - .05)], U + .01, .92, S, balls=False)
    for i in range(1, 5): h.lathe([(.16, 0), (.20, .12), (.28, .22), (.30, .28), (.24, .28), (0, .24)], (X - .10, y0 + i * g, U + 1.08), S, 14) if i in (1, 4) else None
    for i in (1, 4): h.leaves([(X - .10, y0 + i * g, U + 1.45)], 150, .08, .26, flowers=("Flower_Magenta",), share=.3)
    for i in (0, 2, 4): y = y0 + (i + .5) * g; h.lathe([(0, -.26), (.06, -.25), (.13, -.12), (.13, .08), (.08, .16)], (1.9, y, 2.95), "Lamp_Warm", 8); h.lathe([(.14, .08), (.15, .10), (.03, .24), (0, .26)], (1.9, y, 2.95), "Metal_Dark", 8); h.tube([(1.9, y, 3.2), (1.9, y, U - .24)], .008, "Metal_Dark", 4)
    h.light("point", (1.9, -.15, 2.7), 800, "ffc07a", 8); h.quad((0, y1, U - .245), (X, y1, U - .245), (X, y0, U - .245), (0, y0, U - .245), S)
    with h.on(M[0], M[1], F): h.lantern(4.1, 2.0, 1.2); h.lantern(7.1, 2.0, 1.2); h.box((1.6, .9, .018), (5.6, -.55, .012), "Wood_Dark"); h.box((.46, .02, .32), (7.12, -.012, 1.35), S, bevel=.006); h.number("84", 7.12, 1.27, .17)
    h.bench(.55, -3.6 + .4, 0, 1.5, TR, z=F) if False else None; h.pot(.55, -.0 - .25 - 1.35, .3, .52, "Clay_A", "palm", F, 1.1); h.pot(.55, 1.3, .3, .52, "Clay_A", "palm", F, 1.1)
    for i, d in ((0, .42), (1, .0)): h.box((.42, 3.6, F / 2 * (1 if i == 0 else 2) - .0), (X + .35 + .21 + (.40 if i == 0 else 0), -.15, F / 4 * (1 if i == 0 else 2)), S, bevel=.015)
    # tower with belvedere
    T = [(3.4, -9.7), (3.4, -5.1), (-1.2, -5.1), (-1.2, -9.7)]; tz = 8.15
    h.shell(T, 0, U + .02, W, {0: [(1.2, 3.4, .7, 3.05, arched(1.1, 4, 3))], 3: [(1.6, 3.0, .9, 2.75, arched(.7))], 2: [(1.2, 1.9, 1.2, 2.5, stonewin(1, 2, False))]}, .32)
    h.shell(T, U + .02, tz, W, {0: [(1.55, 3.05, .02, 2.75, french(.75))], 1: [(.6, 1.5, 1.0, 2.5, stonewin(1, 3, False))], 2: [(1.8, 2.8, .8, 2.5, stonewin())], 3: [(1.7, 2.9, .7, 2.5, stonewin())]}, .32)
    h.band(T, 0, F, S, .05); h.band(T, U - .10, .18, S, .07); h.band(T, 6.72, .16, S, .06); h.band(T, tz - .12, .16, S, .10)
    q = 4.6; bw = .82; bg = (q - .7 - 3 * bw) / 2
    for a, b in zip(T, T[1:] + T[:1]):                                            # open belvedere on each side: three arches on small columns
        ops = [(.35 + i * (bw + bg), .35 + i * (bw + bg) + bw, .62, 1.62, h.arch(bw / 2, W, trim=S, tw=.07, tout=.03)) for i in range(3)]; h.wall(a, b, tz, tz + 1.95, .3, W, ops)
        with h.on(a, b, tz): h.box((q, .38, .07), (q / 2, .11, .60), S, bevel=.012)
    h.quad((-1, -9.5, tz + .05), (3.2, -9.5, tz + .05), (3.2, -5.3, tz + .05), (-1, -5.3, tz + .05), "Clay_B"); h.lathe([(0, 1.2), (.09, 1.22), (.17, 1.36), (.17, 1.58), (.10, 1.7)], (1.1, -7.4, tz), "Lamp_Warm", 10); h.tube([(1.1, -7.4, tz + 1.68), (1.1, -7.4, tz + 1.95)], .012, "Metal_Dark", 5); h.light("point", (1.1, -7.4, tz + 1.2), 600, "ffc07a", 7)
    h.band(T, tz + 1.90, .14, S, .10); h.roof(-1.72, 3.92, -10.22, -4.58, tz + 2.10, .42, "x", "hh", mats=CL, soffit=S, fascia=S, fh=.10); pz = tz + 2.10 + 2.82 * .42; h.tube([(1.1, -7.4, pz), (1.1, -7.4, pz + .9)], .02, "Metal_Dark", 6); h.lathe([(0, 0), (.09, .08), (0, .18)], (1.1, -7.4, pz + .2), "Metal_Dark", 10)
    with h.at((1.1, -7.4, pz + .72), 25): h.box((.6, .012, .02), (0, 0, 0), "Metal_Dark"); h.twoside([(.30, 0, -.07), (.46, 0, 0), (.30, 0, .07)], [(0, 1, 2)], "Metal_Dark", .006); h.twoside([(-.45, 0, -.10), (-.25, 0, -.02), (-.25, 0, .02), (-.45, 0, .10)], [(0, 1, 2, 3)], "Metal_Dark", .006)
    with h.on(T[0], T[1], U + .02):                                               # stone balcony on the tower
        h.box((2.6, .95, .16), (2.3, -.46, -.06), S, bevel=.03); [h.box((.18, .6, .28), (u, -.3, -.28), S, bevel=.05) for u in (1.3, 3.3)]
        with h.at((1.08, -.86, .02)): iron_rail(h, 2.44)
        for u, s in ((1.08, 1), (3.52, -1)):
            with h.at((u, 0 if s > 0 else -.86, .02), -90 if s > 0 else 90): iron_rail(h, .86)
        h.pot(1.35, -.6, .14, .24, "Clay_A", "bush", .02, .9); h.pot(3.25, -.6, .14, .24, "Clay_A", "bush", .02, .9)
    h.climber([(3.5, -5.35, 0), (3.52, -5.4, 1.6), (3.5, -5.3, 3.0), (3.75, -4.8, 3.65), (3.72, -3.6, 3.9), (3.72, -2.6, 3.85)], 1450, .085, .36, share=.5)
    # garage wing with a hipped roof and a small gate to the garden
    G = [(4.2, 5.55), (4.2, 9.75), (-6.2, 9.75), (-6.2, 5.0)]; G[0] = (4.2, 5.4)
    h.shell(G, 0, 3.05, W, {0: [(.75, 3.95, .04, 2.6, h.arch(.5, W, seg=12, trim=S, tw=.16, tout=.05, key=True, then=lambda w, q_, t: planks2(h, w, q_, t, GR)))], 1: [(2.0, 3.0, 1.1, 2.3, stonewin(2, 2, False, True)), (6.6, 7.6, 1.1, 2.3, stonewin(2, 2, False, True))], 2: [(1.2, 2.1, .05, 2.15, h.flush(GR, TR))]}, .28, skip=(3,)); h.wall((0, 5.4), (4.2, 5.4), 0, 3.05, .25, W); h.band([G[0], G[1], G[2], G[3]], 0, F, S, .04, closed=False); h.band([G[0], G[1], G[2], G[3]], 2.90, .16, S, .06, closed=False)
    h.roofs([dict(x0=-6.75, x1=4.75, y0=4.95 + .1, y1=10.3, z=3.14, tan=.36, axis="x")], "barrel", CL, soffit=S, fascia=S, fh=.10, gutters="l", gmat="Metal_Dark")
    with h.on(G[0], G[1], 0): h.lantern(.36, 2.05, 1.05, real=420); h.lantern(4.2, 2.05, 1.0) if False else None
    # front garden: round fountain, ring path, clipped hedges, cypresses, low balustrade at the street
    cx, cy = 7.2, -.15
    h.lathe([(1.18, 0), (1.18, .40), (1.28, .44), (1.28, .52), (1.02, .52), (1.0, .2), (0, .2)], (cx, cy, 0), S, 32); h.lathe([(0, .40), (1.01, .40)][::-1], (cx, cy, 0), "Water_Pool", 32); h.lathe([(.24, .2), (.14, .5), (.12, .9), (.2, .98), (.55, 1.12), (.58, 1.18), (.5, 1.18), (.12, 1.08), (.09, 1.45), (.14, 1.52), (.30, 1.60), (.31, 1.65), (.08, 1.62), (.05, 1.8), (0, 1.86)], (cx, cy, 0), S, 24)
    m = 28; A = [2 * math.pi * i / m for i in range(m)]
    for i in range(m):
        a, b = A[i] + .02, A[i] + 2 * math.pi / m - .02
        for r0, r1 in ((1.3, 1.78), (1.80, 2.28)): h.prism([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)), (cx + r1 * math.cos(b), cy + r1 * math.sin(b)), (cx + r0 * math.cos(b), cy + r0 * math.sin(b))], 0, .035, "Clay_B" if (i + (r0 > 1.5)) % 2 else "Clay_A")
    h.stone_rail([(9.6, -9.6), (9.6, -6.4), (9.6, -3.2)], 0, .85, S, balls=True, pw=.38); h.stone_rail([(9.6, 2.9), (9.6, 5.5)], 0, .85, S, balls=True, pw=.38)
    h.hedge(6.2, 6.75, -9.4, -3.6, 0, .55, 1500, size=.06); h.hedge(6.2, 6.75, 3.2, 5.6, 0, .55, 650, size=.06)
    for x, y, q in ((4.4, 5.05, 3.7), (4.45, -4.75, 3.2), (4.5, -9.6, 4.2)): h.cypress(x, y, .42, q, n=1000)
    for y in (-8.3, -6.6): h.pot(8.4, y, .3, .5, "Clay_A", "agave", 0, 1.2)
    # back: terrace with steps, pergola, balcony, wall lamps, meter, units
    h.box((1.0, 9.8, F), (-9.45, -.4, F / 2), S, bevel=.015); h.box((.4, 9.8, F / 2), (-10.1, -.4, F / 4), S, bevel=.015)
    with h.on(M[2], M[3], 0):
        h.lantern(5.4, F + 2.0, 1.0, real=450); h.lantern(8.3, F + 2.0, 1.0); h.box((3.0, 1.0, .16), (5.5, -.49, U - .06), S, bevel=.03); [h.box((.18, .6, .3), (u, -.3, U - .28), S, bevel=.05) for u in (4.3, 5.5, 6.7)]
        with h.at((4.08, -.90, U + .02)): iron_rail(h, 2.84)
        for u, s in ((4.08, 1), (6.92, -1)):
            with h.at((u, 0 if s > 0 else -.9, U + .02), -90 if s > 0 else 90): iron_rail(h, .9)
        h.pot(2.6, -.45, .24, .42, "Clay_A", "agave", F); h.pot(8.45, -.45, .26, .44, "Clay_A", "palm", F); h.climber([(10.7, -.1, .3), (10.75, -.12, 2.0), (10.6, -.12, 3.6), (10.9, -.12, 5.0)], 700, .085, .32, share=.45); h.meter(.55, 1.6, 3.4) if False else None
    with h.on(M[3], M[0], 0): h.meter(2.9, 1.6, 3.4, "Metal_Dark"); h.spout(.12, Z + .0, .55, mat="Metal_Dark"); h.box((2.2, 1.0, .08), (6.4, -.62, .04), S); h.prop("ac_unit", (5.9, -.65, .08), -90); h.prop("ac_unit", (6.95, -.65, .08), -90)
    h.chair(-9.4, -1.0 + .3, 180, TR, F) if False else None; h.bin(-6.65, 8.9, 180, GR); h.bin(-6.65, 8.15, 180, "Metal_Dark")
    Hm = lambda x, y: Z + .12 + tn * min(x + 9.6, .62 - x, y + 6.8, 5.6 - y)
    h.box((.9, .8, 1.7), (-6.6, 2.6, Hm(-6.6, 2.6) + .6), W, bevel=.02); h.box((1.02, .92, .1), (-6.6, 2.6, Hm(-6.6, 2.6) + 1.35), S, bevel=.02); h.roof(-7.2, -6.0, 2.05, 3.15, Hm(-6.6, 2.6) + 1.72, .5, "x", "hh", mats=CL, soffit=S, fascia=S, fh=.05); [h.box((.12, .12, .34), (-6.6 + a * .34, 2.6 + b * .29, Hm(-6.6, 2.6) + 1.55), W) for a in (-1, 1) for b in (-1, 1)]
    h.pipevent(-7.6, -2.0, Hm(-7.6, -2), .5, .055, "Metal_Dark"); h.pipevent(-3.0, 3.3, Hm(-3, 3.3), .5, .055, "Metal_Dark"); h.dish(-8.7, 4.2, Hm(-8.7, 4.2) + .3, 190)
    for x, y, r, q_, fl in ((.2, -10.0, .4, .7, ()), (-3.4, -6.75, .42, .7, ()), (-8.5, -6.7, .45, .8, ()), (8.6, 4.2, .5, .7, ("Flower_Magenta",)), (8.5, -4.6, .5, .7, ("Flower_Magenta",))): h.shrub(x, y, r, q_, flowers=fl)
    h.point("door", .55, -.6, F, 0); h.point("car_in", 4.8, 7.8, .04, 0); h.point("terrace", 1.9, -.2, U + .02, 0); h.point("back", -9.6, -.0, F, 180); h.point("tower", 1.8, -7.4, tz + .05, 0)
    V = [("front", (24, -6, 2.4), (0, -1.2, 4.0), 26), ("left", (19, 15, 9), (0, 0, 2.8), 27), ("close", (10.5, 1.8, 1.7), (1, -2.4, 2.9), 19), ("back", (-19, -13, 9), (0, 0, 2.8), 27), ("arc", (3.0, 3.9, 1.95), (.4, -3.5, 2.0), 17), ("low", (12.5, -9.5, 1.7), (1, -5.5, 5), 20)]
    h.finish(views=V, person=[(5.0, 1.6), (9.0, 1.3)], max_tris=205000)


def planks2(h, w, q, t, mat):
    from house_e import garage_planks
    garage_planks(h, w, q, t, mat)
