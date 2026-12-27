"""House A: 1950s Florida ranch. Long low L with a front gable, white cement tile roof, open carport with a tool wall, planter under the picture window, covered patio at the back."""
from common import *


def house_a():
    h = Home("house_a"); W, T, G = "Stucco_Peach", "Trim_White", "Paint_Teal"; h.alias.update(Wood_Dark=G, Metal_White=T, Metal_Green=G)
    P = [(6.0, -8.1), (6.0, -3.5), (3.9, -3.5), (3.9, 3.9), (-1.6, 3.9), (-1.6, 8.1), (-5.6, 8.1), (-5.6, -8.1)]; Z = 2.95; F = .12
    sh = dict(case=T, shutters=G, sw=.46)
    op = {0: [(.85, 3.75, .78, 2.26, h.sash(2, 2, units=3, **sh))],
          2: [(.45, 1.75, .85, 2.26, h.jalousie(units=2)), (2.55, 4.25, F, 2.36, h.door6(G, T, side=.33, transom=0, lites=9)), (4.95, 6.95, .55, 2.26, h.sash(2, 2, units=2, case=T))],
          3: [(1.0, 1.92, F, 2.26, h.flush(T, T, glass=.75)), (2.9, 4.2, 1.15, 2.2, h.jalousie(units=2))],
          4: [(.5, 1.95, .04, 2.2, self_louvre_doors(h, T))],
          6: [(2.2, 3.7, 1.05, 2.2, h.sash(2, 2, units=2, case=T)), (5.4, 9.0, F, 2.3, h.slider(3)), (10.3, 10.95, 1.55, 2.2, h.jalousie(units=1)), (12.4, 14.9, .85, 2.26, h.sash(2, 2, units=2, **sh))],
          7: [(1.1, 2.5, .85, 2.26, h.sash(2, 2, units=1, **sh)), (4.6, 5.8, .95, 2.26, h.sash(2, 2, units=1, case=T, ac=True)), (8.5, 10.0, .85, 2.26, h.sash(2, 2, units=1, bahama=G, case=T))]}
    h.shell(P, 0, Z, W, op, .22); h.band(P, 0, .16, "Concrete_Smooth", .025)
    # slabs: porch, carport, patio
    h.prism([(5.5, -3.52), (5.5, 3.92), (3.88, 3.92), (3.88, -3.52)], 0, F, "Concrete_Smooth", bevel=.015); h.prism([(6.7, 3.95), (6.7, 8.2), (-1.62, 8.2), (-1.62, 3.88), (3.9, 3.88)], 0, .03, "Concrete_Smooth"); h.prism([(-5.58, -4.4), (-5.58, 4.6), (-7.0, 4.6), (-7.0, -4.4)], 0, .09, "Concrete_Smooth", bevel=.015)
    h.box((.55, 2.0, .06), (5.8, .15, .03), "Concrete_Smooth", bevel=.015)
    # roof: main hip and front gable in one
    a, b = h.roofs([dict(x0=-7.0, x1=5.55, y0=-8.6, y1=8.6, z=3.05, tan=.35), dict(x0=-2, x1=6.75, y0=-8.6, y1=-3.0, z=3.05, tan=.35, axis="x", ends="hg", go=.77)], "flat", ("CementTile_A", "CementTile_B"), gutters="fb")
    g0, g1 = (6.0, -8.1), (6.0, -3.5); h.gable(g0, g1, 2.93, 2.3 * .35 + .10, T, siding=.14)
    with h.on(g0, g1, 0):
        h.band([(-.0, 0), (4.6, 0)], 2.88, .12, T, .05, closed=False); h.vent(2.3, 3.36, .55, .36, T)
        # planter of white brick under the picture window
        for q in (dict(s=(3.6, .12, .62), c=(2.3, -.62, .31)), dict(s=(.12, .6, .62), c=(.56, -.31, .31)), dict(s=(.12, .6, .62), c=(4.04, -.31, .31))): h.box(q["s"], q["c"], "Brick_White")
        h.box((3.78, .2, .06), (2.3, -.62, .65), "Concrete_Smooth", bevel=.012); [h.box((.2, .6, .06), (x, -.3, .65), "Concrete_Smooth", bevel=.012) for x in (.56, 4.04)]; h.box((3.4, .5, .02), (2.3, -.3, .56), "Metal_Dark")
        h.leaves([(.8 + i * .37, -.32, .74) for i in range(9)], 900, .075, .26, ("Leaf_Green", "Leaf_Light"), ("Flower_Magenta",), .2, .8)
        h.box((4.6, .02, .5), (2.3, -.012, .39), "Brick_White", faces="y") if False else None
    # porch: slim posts with scrolls, bench, lamp, number, basket
    for y in (-1.9, .95, 3.75):
        for dx in (-.09, .09): h.box((.035, .035, Z - F), (5.28 + dx * 0, y + dx, (Z + F) / 2), T)
        for z in (.35, 2.65): h.box((.05, .24, .03), (5.28, y, z), T)
        for i in range(8):
            z = .40 + i * .275
            for q in (-1, 1): h.tube([(5.28, y - q * .075, z), (5.28, y - q * .03, z + .09), (5.28, y + q * .03, z + .18), (5.28, y + q * .075, z + .27)], .008, T, 5)
        h.tube([(5.28, y + .1, 2.5), (5.28, y + .28, 2.62), (5.28, y + .42, 2.86)], .012, T, 6); h.tube([(5.28, y - .1, 2.5), (5.28, y - .28, 2.62), (5.28, y - .42, 2.86)], .012, T, 6)
    with h.on(P[2], P[3], 0):
        h.lantern(2.28, 1.95, real=520); h.number("214", 4.72, 1.78, .15); h.box((.30, .10, .20), (4.72, -.05, 1.42), "Metal_Dark", bevel=.02); h.box((.26, .012, .03), (4.72, -.105, 1.47), "Metal_Grey"); h.box((.05, .02, .09), (4.40, -.012, 1.25), "Metal_Grey"); h.box((.02, .014, .02), (4.40, -.024, 1.25), "Lamp_Warm")
    h.bench(4.35, -2.3, 0, 1.3, T, z=F); h.pot(4.4, 3.4, .2, .34, "Concrete_Smooth", "agave", F); h.pot(4.45, .75 - 2.05, .17, .3, G, "bush", F)
    for y in (-.5, 2.4): h.lathe([(0, 2.0), (.10, 2.02), (.17, 2.12), (.18, 2.17), (0, 2.16)], (5.0, y, .1), "Metal_Dark", 14); h.leaves([(5.0, y, 2.32), (5.0, y, 2.2)], 160, .07, .24, ("Leaf_Green", "Leaf_Light"), ("Flower_Magenta",), .3, gravity=.8); [h.tube([(5.0 + .17 * math.cos(q), y + .17 * math.sin(q), 2.26), (5.0, y, 2.86)], .004, "Metal_Dark", 4) for q in (0, 2.1, 4.2)]
    # carport: posts, tool wall, washing machine, shelves, bins, lamp
    for x in (5.2, 1.6):
        h.box((.12, .12, Z), (x, 8.12, Z / 2), T, bevel=.01); h.box((.2, .2, .22), (x, 8.12, .11), "Concrete_Smooth", bevel=.015); h.beam((x, 8.12, 2.35), (x - .5, 8.12, 2.88), .07, .07, T); h.beam((x, 8.12, 2.35), (x + .5, 8.12, 2.88), .07, .07, T)
    h.box((7.0, .14, .2), (1.95, 8.12, 2.86), T); h.box((.14, 4.2, .2), (5.2, 6.05, 2.86), T); h.box((.12, 1.2, .07), (2.2, 6.2, 2.88), T); h.box((.09, 1.1, .04), (2.2, 6.2, 2.83), "Lamp_Warm"); h.light("point", (2.2, 6.2, 2.6), 520, "ffe2b8", 6)
    with h.on(P[4], P[5], 0):
        h.box((.68, .66, .92), (2.75, -.36, .49), T, bevel=.02); h.box((.66, .12, .16), (2.75, -.08, 1.02), T, bevel=.02); h.box((.6, .5, .012), (2.75, -.36, .955), "Metal_Grey"); h.cyl(.05, .03, (2.95, -.15, 1.05), "Metal_Dark", 10, axis="y")
        for z in (1.45, 1.85): h.box((1.55, .3, .03), (3.3, -.16, z), "Paint_Teal"); [h.beam((x, -.02, z - .2), (x, -.27, z - .02), .02, .02, "Metal_Dark") for x in (2.7, 3.9)]
        for i, (x, w_, q, m) in enumerate(((2.7, .2, .22, "Metal_Dark"), (2.98, .17, .19, "Paint_Teal"), (3.2, .2, .2, T), (3.5, .24, .3, "Brick_White"), (3.85, .2, .24, "Metal_Grey"))): h.cyl(w_ / 2, q, (x, -.16, 1.465), m, 14) if i % 2 == 0 else h.box((w_, .2, q), (x, -.16, 1.465 + q / 2), m, bevel=.012)
        for x, w_, q in ((2.85, .4, .24), (3.4, .45, .28), (3.85, .3, .2)): h.box((w_, .28, q), (x, -.16, 1.865 + q / 2), "CementTile_B", bevel=.008)
    with h.on(P[3], P[4], 0):
        h.box((.9, .03, .8), (4.9, -.015, 1.65), "CementTile_B")
        for i in range(5): h.tube([(4.6 + i * .15, -.04, 1.95), (4.6 + i * .15, -.05, 1.55 - .04 * (i % 3))], .012, "Metal_Dark", 5); h.box((.06, .02, .12), (4.6 + i * .15, -.05, 1.5 - .04 * (i % 3)), "Metal_Grey")
        h.lantern(.65, 2.05, kind="globe"); h.box((1.5, .34, .06), (1.46, -.17, .06), "Concrete_Smooth", bevel=.01); h.hose(2.45, .75, G)
    # ladder and surfboard on the post wall
    for y in (7.35, 7.75): h.box((.05, .03, 2.3), (-1.30, y, 1.17), "Metal_Grey") if False else None
    h.bin(3.0, 7.72, -90, "Metal_Dark"); h.bin(2.2, 7.72, -90, G)
    # left and right walls: meter, vents, pipes, spouts
    with h.on(P[5], P[6], 0): h.meter(1.0, 1.4, 2.9); h.vent(2.9, 2.55, .4, .22, T); h.tube([(3.6, -.05, .1), (3.6, -.05, 2.9)], .03, T, 8); h.dryer(2.2, .4, T)
    with h.on(P[7], P[0], 0): h.spout(.15, 2.97, .5); h.spout(11.35, 2.97, .5); h.hose(6.9, .7, G); h.box((1.1, 1.0, .08), (3.55, -.62, .04), "Concrete_Smooth", bevel=.01); h.prop("ac_unit", (3.55, -.62, .08), -90); h.tube([(3.2, -.2, .3), (3.2, -.05, .4), (3.2, -.05, 2.7), (3.2, .1, 2.75)], .028, T, 8); h.box((.22, .1, .3), (3.98, -.05, 1.3), "Metal_Grey"); h.cable((6.9, -.02, 2.8), (11.4, -.02, 2.78), .04)
    # patio at the back: posts, lamp, table, tank
    for y in (-4.2, -.0, 4.4): h.box((.10, .10, 2.8), (-6.78, y, 1.47), T, bevel=.01); h.box((.16, .16, .1), (-6.78, y, .13), T, bevel=.01)
    with h.on(P[6], P[7], 0): h.lantern(9.3, 2.0, kind="globe", real=420); h.spout(.25, 2.97, 1.32); h.spout(15.9, 2.97, 1.32); h.tank(1.4, -.3, .17, .9, T); h.tank(1.82, -.3, .17, .9, T); h.tube([(1.4, -.3, 1.0), (1.4, -.06, 1.15), (2.0, -.04, 1.1)], .012, "Metal_Dark", 6); h.dryer(4.6, .5); h.pot(9.9, -.4, .24, .4, "Clay_A" if False else G, "palm", .09); h.vent(11.9, 2.55, .3, .2)
    h.prop("bbq", (-6.35, -3.7, .09), 180); h.chair(-6.35, 1.9, 180, T, .09); h.chair(-6.35, 3.2, 170, T, .09)
    # roof things: vents, turbine, chimney of slump brick, dish, solar heater
    H = lambda x, y: 3.05 + .35 * min(5.55 - x, x + 7.0, 8.6 - abs(y))
    for x, y in ((-3.2, -4.6), (-4.6, 2.7), (-3.9, 6.0)): h.pipevent(x, y, H(x, y), .42, .045, "Metal_Grey")
    h.turbine(-2.6, 1.2, H(-2.6, 1.2) + .05); h.turbine(-2.6, -2.6, H(-2.6, -2.6) + .05); h.dish(-5.2, 6.9, H(-5.2, 6.9) + .28, 180 + 40)
    h.box((.72, .95, 2.5), (.4, -4.9, 4.35), "Brick_White"); h.box((.86, 1.09, .12), (.4, -4.9, 5.55), "Concrete_Smooth", bevel=.02); [h.cyl(.11, .22, (.4, -4.9 + s * .22, 5.6), "Metal_Dark", 12) for s in (-1, 1)]
    with h.frame((3.2, 3.3, H(3.2, 3.3) + .10), (0, -1, 0), up=(.35, 0, 1)):
        for i in range(2): h.box((1.1, 1.9, .07), (i * 1.18, 0, .05), "Metal_Dark", bevel=.01); h.box((1.02, 1.82, .01), (i * 1.18, 0, .09), "Glass_Window") if False else [h.box((.02, 1.8, .012), (i * 1.18 - .45 + q * .15, 0, .09), "Metal_Grey") for q in range(7)]
    for x, y, r, q, fl in ((6.35, -8.35, .42, .8, ()), (4.9, -3.35, .0, 0, ()), (1.6, -8.5, .45, .75, ("Flower_Magenta",)), (-.5, -8.5, .4, .6, ()), (-4.9, -8.5, .5, .95, ()), (-6.0, -7.4, .5, .8, ("Flower_Magenta",)), (-6.05, -5.6, .42, .6, ()), (-6.0, 5.6, .5, .85, ()), (-3.4, 8.45, .4, .7, ()), (6.45, -3.75, .38, .62, ())):
        if r: h.shrub(x, y, r, q, flowers=fl)
    h.point("door", 4.6, .15 - .25, F, 0); h.point("car_in", 3.6, 6.3, .03, 0); h.point("seat_1", 4.4, -2.3, F, 0); h.point("back", -6.1, .9, .09, 180)
    h.finish(person=[(6.6, 1.9)])


def self_louvre_doors(h, mat):
    def f(w, hh, t):
        for i in range(2):
            with h.at((i * w / 2, .1, 0)): h.louvre(w / 2, hh, mat, .035, .07)
        h.box((.03, .03, .2), (w / 2 + .06, .05, 1.0), "Metal_Dark")
        for x in (-.05, w + .05): h.box((.1, .05, hh), (x, 0, hh / 2), mat)
        h.box((w + .2, .05, .1), (w / 2, 0, hh + .05), mat)
    return f


