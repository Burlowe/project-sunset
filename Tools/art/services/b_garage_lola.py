"""Lola's Garage: old bow roof garage, arched street gable with a neon sign, three roller doors, office with a shop window on the left."""
from svc import *
W, D = 12, 9; X = 8.45; Y = 11.55; ZE = 4.7; RISE = 2.45; R_ = (Y * Y + RISE * RISE) / (2 * RISE); BAYS = (-2.2, 3.3, 8.8); OY = -5.1; WALL = "StuccoOld_Cream"; BASE = "Stucco_Teal"
arc = lambda y, up=0: ZE + up + math.sqrt(max(0, R_ * R_ - y * y)) - (R_ - RISE)


def truss(k, x):
    ys = np.linspace(-Y + .3, Y - .3, 15); top = [(x, y, arc(y) - .42) for y in ys]; k.tube([(x, -Y + .3, ZE - .42), (x, Y - .3, ZE - .42)], .055, "Metal_Dark", 6); k.tube(top, .06, "Metal_Dark", 6)
    for i, (a, b) in enumerate(zip(ys, ys[1:])): k.tube([(x, a, ZE - .42 if i % 2 else arc(a) - .42), (x, b, arc(b) - .42 if i % 2 else ZE - .42)], .028, "Metal_Dark", 5)
    [k.tube([(x, y, ZE - .42), (x, y, arc(y) - .42)], .022, "Metal_Dark", 5) for y in ys[2:-2:2]]


def lift(k, x, y, z=1.72):
    for s in (-1, 1):
        k.box((.5, .5, .03), (x, y + s * 1.62, .035), "Metal_Dark"); k.box((.3, .2, 3.5), (x, y + s * 1.68, 1.77), "Metal_Blue", bevel=.02); k.box((.16, .06, 3.3), (x, y + s * 1.575, 1.75), "@black"); k.box((.34, .3, .5), (x, y + s * 1.55, z - .1), "Metal_Yellow", bevel=.02); k.pic("n_danger", .16, .2, (x + .152, y + s * 1.68, 1.5))
        for q in (-1, 1): a = Vector((x + q * .1, y + s * 1.45, z - .16)); b = Vector((x + q * 1.05, y + s * .72, z - .16)); k.sweep([(-.05, -.045), (.05, -.045), (.05, .045), (-.05, .045)], [a, b], "Metal_Yellow"); k.cyl(.07, .1, (b.x, b.y, z - .13), "Rubber", 12)
    k.box((.16, 3.5, .12), (x, y, 3.56), "Metal_Blue"); k.box((.2, .26, .4), (x + .1, y + 1.92, 1.4), "Metal_Grey", bevel=.02); k.box((.02, .1, .12), (x + .21, y + 1.92, 1.45), "@red")


def build(k):
    k.dim = 0.42
    k.keep("Wood_Teak", Plaster_Warm="Plaster_White", Concrete_White="Concrete_Slab", Neon_Orange="Neon_Pink")
    # ---- shell
    front = [(BAYS[i] - 2.0 + Y, BAYS[i] + 2.0 + Y, 0, 3.6, k.o("roller", mat="Metal_Teal", open=.95)) for i in range(3)] + [(1.05, 3.75, .75, 2.75, k.o("win", frame="Trim_Red", glass="Glass_Store", cols=2)), (4.25, 5.35, 0, 2.75, k.o("frame", frame="Trim_Red", transom=2.25))]
    k.wall((X, -Y), (X, Y), 0, ZE, .3, WALL, front, inner="Plaster_White")
    ys = np.linspace(Y, -Y, 41); k.slab([(-Y, ZE), (Y, ZE)] + [(y, arc(y, .22)) for y in ys[1:-1]], X - .3, X, WALL, "Plaster_White", False)
    top = [(X - .15, Y + .02, ZE + .0)] + [(X - .15, y, arc(y, .22)) for y in ys] + [(X - .15, -Y - .02, ZE + .0)]; k.sweep([(-.22, -.03), (.22, -.03), (.22, .05), (.17, .1), (-.17, .1), (-.22, .05)], top[1:-1], "Trim_Red", up=(1, 0, 0) if False else (0, 0, 1))
    for s in (-1, 1): k.box((.62, .74, ZE + .55), (X - .13, s * (Y - .15), (ZE + .55) / 2), WALL, bevel=.02); k.box((.74, .86, .14), (X - .13, s * (Y - .15), ZE + .6), "Trim_Red", bevel=.03); k.box((.5, .6, .16), (X - .13, s * (Y - .15), ZE + .74), WALL, bevel=.04)
    k.sweep([(0, 0), (.09, .03), (.09, .13), (0, .16)], [(X, -Y, ZE - .5), (X, Y, ZE - .5)], "Trim_Red")
    for y in (-5.35, .55, 6.05): k.box((.16, .62, ZE - .5), (X + .07, y, (ZE - .5) / 2), WALL, bevel=.02); k.box((.22, .74, .2), (X + .08, y, ZE - .62), "Trim_Red", bevel=.03)
    gaps = [(a - .01, b + .01) for a, b, c, *_ in front if c == 0]; k.plinth((X, -Y), (X, Y), .72, .05, BASE, gaps + [(5.9, 6.52), (11.8, 12.4), (17.3, 17.9)])
    for y in (-5.35, .55, 6.05): k.box((.22, .7, .72), (X + .08, y, .36), BASE, bevel=.015)
    sidew = [(1.6 + i * 3.7, 3.6 + i * 3.7, 1.7, 3.6, k.o("sash", cols=4, rows=4, tilt=i % 2)) for i in range(4)]; k.wall((X, Y), (-X, Y), 0, ZE, .3, WALL, sidew, inner="Plaster_White")
    k.wall((-X, Y), (-X, -Y), 0, ZE, .3, WALL, [(2.0, 4.0, 1.9, 3.7, k.o("sash", cols=4, rows=4)), (7.2, 9.2, 1.9, 3.7, k.o("sash", cols=4, rows=4, tilt=0)), (13.2, 14.2, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_staff")), (18.4, 19.4, 1.9, 2.7, k.o("louvre"))], inner="Plaster_White")
    k.slab([(-Y, ZE), (Y, ZE)] + [(y, arc(y)) for y in ys[1:-1]], -X, -X + .3, "Plaster_White", WALL, False)
    k.wall((-X, -Y), (X, -Y), 0, ZE, .3, WALL, [(1.5, 3.3, 1.7, 3.4, k.o("sash", cols=4, rows=3, tilt=0)), (5.2, 7.0, 1.7, 3.4, k.o("sash", cols=4, rows=3)), (12.2, 14.4, 1.0, 2.5, k.o("hung", blind=.35, ac=True, frame="Trim_Red"))], inner="Plaster_White")
    k.plinth((X, Y), (-X, Y), .72, .05, BASE); k.plinth((-X, Y), (-X, -Y), .72, .05, BASE, [(13.15, 14.25)]); k.plinth((-X, -Y), (X, -Y), .72, .05, BASE); k.box((.7, 23.1, .3), (X + .1, 0, -.13), "Concrete_Slab"); k.box((17.2, 23.4, .25), (0, 0, -.11), "Concrete_Slab")
    # ---- bow roof with corrugation, daylight strips and gutters
    yy = np.linspace(-Y - .35, Y + .35, 145); z = lambda y: (arc(min(Y, abs(y))) - max(0, abs(y) - Y) * .5) - .04; sky = ((-6.6, -5.2), (-.9, .5), (4.6, 6.0)); xs = [-X - .15] + [q for s in sky for q in s] + [X - .32]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        lit = i % 2 == 1
        if lit:
            for p, q in ((-Y - .35, -8.1), (-2.6, 2.6), (8.1, Y + .35)): Q = [v for v in yy if p - .01 <= v <= q + .01] if abs(p) > 3 or True else []; k.add([(x, v, z(v)) for v in Q for x in (a, b)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(Q) - 1)], "Metal_Corrugated", smooth=True)
            for p, q in ((-8.1, -2.6), (2.6, 8.1)): Q = [v for v in yy if p - .12 <= v <= q + .12]; k.add([(x, v, z(v) + .05) for v in Q for x in (a, b)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(Q) - 1)], "Glass_Window", smooth=True); [k.box((b - a, .03, .05), ((a + b) / 2, v, z(v) + .05), "Metal_White") for v in Q[::4]]
        else: k.add([(x, v, z(v)) for v in yy for x in (a, b)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(yy) - 1)], "Metal_Corrugated", smooth=True)
    for y in yy[::6]: k.box((.02, .02, .02), (0, y, 0), "Metal_Corrugated") if False else None
    for x in np.arange(-X, X - .5, 1.05):                                                    # standing ribs every metre
        if not any(a - .1 < x < b + .1 for a, b in sky): k.sweep([(-.03, 0), (.03, 0), (.02, .05), (-.02, .05)], [(x, v, z(v)) for v in yy[::6]], "Metal_Corrugated", caps=False)
    k.add([(x, v, z(v) - .06) for v in np.linspace(-Y + .02, Y - .02, 37) for x in (-X + .02, X - .02)], [(2 * j + 1, 2 * j, 2 * j + 2, 2 * j + 3) for j in range(36)], "Wood_Teak", smooth=True)
    k.sweep([(-.1, -.1), (.08, -.1), (.08, .035), (-.1, .035)], [(-X - .1, v, z(v)) for v in yy[::6]], "Metal_White"); [k.box((2 * X - .3, .4, .02), (-.2, s * (Y + .18), ZE - .1), "Metal_White") for s in (-1, 1)]
    for s in (-1, 1): k.sweep([(-.09, 0), (.09, 0), (.09, .12), (.07, .12), (.07, .02), (-.07, .02), (-.07, .12), (-.09, .12)], [(-X - .1, s * (Y + .42), ZE - .36), (X - .5, s * (Y + .42), ZE - .36)], "Metal_White")
    k.downpipe(-X + .4, Y, 0, ZE - .5, 90); k.downpipe(X - .9, Y, 0, ZE - .5, 90); k.downpipe(-X + .4, -Y, 0, ZE - .5, -90); k.downpipe(X - .9, -Y, 0, ZE - .5, -90)
    for x, y, kd in ((-3.3, .0, "turbine"), (2.6, 0, "turbine"), (6.8, 0.2, "turbine"), (-7.4, -6, "stack"), (-7.2, 6.5, "hood"), (3.1, -8.6, "goose")): k.vent((x, y, z(y) - .05), kd, 1.25)
    k.antenna((5.6, -7.2, z(7.2) - .05), 2.6)
    # ---- sign
    k.box((.1, 11.2, 1.5), (X + .06, .4, 5.42), "Metal_Dark", bevel=.03); k.tube([(X + .14, .4 + a, 5.42 + b) for a, b in rounded_rect(-5.42, 5.42, -.62, .62, .3, 5)], .017, "Neon_Cyan", 6, True)
    k.letters("Lola's", 1.15, (X + .11, -2.65, 5.47), 0, "@coral", "@crimson", .07, "script", neon="Neon_Pink", tube=.02, width=3.9); k.letters("GARAGE", .74, (X + .11, 2.65, 5.42), 0, "@ivory", "@red", .09, "wide", neon="Neon_Orange", tube=.015, width=4.9)
    k.letters("SINCE 1961", .24, (X + .02, 0.4, 6.62), 0, "@crimson", "@crimson", .03, "wide"); k.letters("REPAIR   TYRES   PAINT", .2, (X + .02, 3.3, 3.93), 0, "@red", "@red", .02, "wide"); k.letters("OFFICE", .24, (X + .02, -8.95, 3.42), 0, "@red", "@red", .02, "wide")
    for i, y in enumerate(BAYS): k.goose((X, y, 4.55), 0, .7, "Metal_Dark", light=900 if i != 1 else 0); k.letters(str(i + 1), .42, (X + .17, y - 2.72 if i else 3.3 - 2.75, 2.7) if i else (X + .17, -5.35, 2.7), 0, "@red", "@red", .015, "poster")
    k.light("rect", (X + .6, .4, 5.4), 1500, "ff7a9a", 9, 80, (.6, 0, -.8), (10, .3))
    # ---- front dressing
    k.awning(5.0, 1.15, .5, (X + .02, -8.95, 3.0), "Awning_Red"); k.pic("n_open", .5, .22, (X - .02, -10.1, 1.0)); k.pic("n_hours", .28, .35, (X + .012, -7.62, 1.75), thick=.01, edge="@white"); k.flat("mat", 1.0, .6, (X + .45, -6.75, .031))
    k.prop("vending_soda", (X + .5, -10.9, .02), 0); k.prop("tyre_stack", (X + .55, -4.9 + .1, .02), 20) if False else None
    for i in range(4): k.tyre((X + .28 + .08 * i, .55, .34), .33, .2, "y", None, 90) if False else None
    for y, n in ((6.05, 3), (-5.35, 2)): [k.tyre((X + .52, y + (i % 2) * .03, .12 + i * .21), .33, .2) for i in range(n)]
    k.plant((X + .42, -7.55, .02), 1.0, "@coral"); [k.bollard(X + .38, b + s * 2.25, .8) for b in (3.3,) for s in (-1, 1)]
    k.cctv((X + .02, 11.2, 4.0), -25); k.box((.02, .5, .02), (X + .02, 0, 0), "@dark") if False else None
    # ---- sides and back
    k.meters((-X, 8.6, 1.1), 180, 3, 3.0); k.gasmeter((-X, -9.9, .02), 180); k.prop("dumpster", (-X - .95 + .3, 1.0, 0), 180) if False else None
    k.ac_split((-X, -7.2, 2.5), 180); k.vent((-X - .0, 5.2, 2.6), "pipe") if False else None; k.duct([(-X - .22, 5.4, 1.4), (-X - .22, 5.4, 5.9)], .36, .34); k.box((.4, .5, .5), (-X - .2, 5.4, 1.2), "Metal_Grey", bevel=.02)
    for i, (y, n) in enumerate(((-3.4, 4), (-4.15, 2))): [k.tyre((-X - .42, y + .02 * (j % 2), .11 + j * .21), .33, .2) for j in range(n)]
    for y in (10.6, 11.15): k.cyl(.28, .88, (-X - .4, y, .0), "Metal_Blue" if False else "Metal_Teal", 16); [k.lathe([(.28, z_), (.295, z_ + .015), (.28, z_ + .03)], (-X - .4, y, 0), "Metal_Teal", 16) for z_ in (.3, .58)]
    k.pallet((-X - .6, 6.6, 0), 90, "boxes", .8); k.cable((-X - .05, 8.6, 4.15), (-X - .05, -7.0, 3.4), .25); k.ladder(-4.6, Y, .3, ZE - .3, 90, False); k.bulkhead((3.4, Y, 3.95), 90); k.bulkhead((-3.8, -Y, 3.85), -90); k.bin((-2.0, -Y - .42, 0), -90, "forest"); k.bin((-2.75, -Y - .42, 0), -86, "blue")
    [k.tyre((x, Y + .22, .33), .33, .2, "y", "Trim_Aluminium" if i == 1 else None, 0) for i, x in enumerate((5.9, 5.2, 4.55))]; k.box((3.0, .5, .06), (-1.2, Y + .28, 1.2), "Wood_Deck"); [k.box((.06, .06, 1.2), (x, Y + .46, .6), "Metal_Dark") for x in (-2.6, .2)]; [k.carton((x, Y + .27, 1.23), (.34, .4, .3), 4, c) for x, c in ((-2.2, "kraft"), (-1.7, "tan"), (-.3, "kraft"))]
    k.quad((-X - .012, 2.0, 2.55), (-X - .012, -2.6 - .6, 2.55), (-X - .012, -3.2, 4.35), (-X - .012, 2.0, 4.35), "@crimson") if False else None
    k.box((.02, 5.6, 2.0), (-X - .004, -.6 - .2, 5.35 - .1), "@amber"); k.box((.022, 5.3, 1.75), (-X - .006, -.8, 5.25), "@crimson"); k.letters("VELOX", .95, (-X - .018, -.8, 5.45), 180, "@butter", None, .004, "italic", width=4.2); k.letters("motor oil", .36, (-X - .018, -.8, 4.72), 180, "@butter", None, .004, "script")
    for y in (-7.9, 1.0, 7.9): k.box((.14, .5, ZE + .1), (-X - .05, y, (ZE + .1) / 2), WALL, bevel=.02)
    for x in (-4.9 - .2, -1.2, 2.5, 6.2): k.box((.4, .14, ZE - .1), (x + .15, Y + .05, (ZE - .1) / 2), WALL, bevel=.02); k.box((.4, .14, ZE - .1), (x + .15, -Y - .05, (ZE - .1) / 2), WALL, bevel=.02)
    [k.plant((-X - .12 - k.rng.random() * .1, y, -.12), .4 * k.rng.uniform(.7, 1.3), "@brown", "palm", .05, 9) for y in (-10.6, -9.0, -5.6, 1.6, 8.3 + 1.6)]
    inside(k); clutter(k)


def inside(k):
    k.interior(-8.1, 8.2, -5.0, 11.2, 7, name="bays"); k.interior(2.7, 8.2, -11.2, -5.1, 3.05, name="office"); k.interior(-8.1, 2.6, -11.2, -5.1, 3.05, name="store")
    k.floor(-X + .3, X + .1, -Y + .3, Y - .3, "Floor_Epoxy")
    for x in (-6.0, -2.4, 1.6, 5.4): truss(k, x)
    for b in BAYS: [k.box((8.6, .09, .004), (3.6, b + s * 2.0, .025), "@hazard") for s in (-1, 1)]; k.box((.09, 4.0, .004), (-.7, b, .025), "@hazard"); k.box((.22, 3.9, .006), (X - .15, b, .022), "Metal_Dark"); [k.box((.2, .02, .008), (X - .15, b - 1.9 + i * .1, .024), "@black") for i in range(39)]
    lift(k, 2.6, BAYS[0]); k.point("car_lift", 2.6, BAYS[0], 1.72, 180); k.point("car_in", 3.4, BAYS[1], .02, 180); k.point("car_outside", X + 5.5, BAYS[1], 0, 180)
    # back wall: bench, tools, shelves, tyres on a high rack
    bx = -X + .3; k.bench((bx, 3.6, 0), 0, 5.2); k.pegboard((bx, 5.0, 1.52), 0, 2.2, .95); k.pegboard((bx, 2.2, 1.52), 0, 1.7, .95)
    k.tube([(bx + .35, 1.2, 2.55), (bx + .35, 6.0, 2.55)], .02, "Metal_Dark", 5); k.tube_light(1.6, (bx + .5, 4.9, 2.55), 0, 0, light=0); k.tube_light(1.6, (bx + .5, 2.3, 2.55), 0, 0); k.light("rect", (bx + .6, 3.6, 2.45), 1600, "ffe2b8", 6, 80, (.1, 0, -1), (.3, 4), night=False)
    for z in (3.95,): [k.box((.05, .05, .05), (bx + .1, y, z), "Metal_Dark") for y in (1, 7)]; [k.tube([(bx + x, .9, z), (bx + x, 7.4, z)], .025, "Metal_Yellow", 6) for x in (.18, .5)]; [k.tyre((bx + .34, 1.2 + i * .27, z + .29), .33, .2, "y", None, 90) for i in range(23)]; [k.tube([(bx, y, z - .3), (bx + .5, y, z)], .02, "Metal_Yellow", 5) for y in (1.2, 4.2, 7.2)]
    k.gondola((bx, 8.0, 0), 0, 1.9, (["z_auto_1", "z_auto_2", "z_auto_3", "z_auto_5", "lab_4", "can_3"], []), 4, 1.9, .42, False, "Metal_Blue", strip=False)
    for z, w_ in ((.62, 1), (0, 1)):                                                         # tyre machine and balancer
        pass
    k.box((.7, .6, .75), (-7.0, 10.4, .39), "Metal_Red", bevel=.03); k.cyl(.33, .07, (-7.0, 10.4, .8), "Trim_Aluminium", 20); k.box((.14, .14, 1.9), (-7.45, 10.4, .97), "Metal_Red", bevel=.02); k.box((.7, .1, .1), (-7.1, 10.4, 1.85), "Metal_Red", bevel=.02); k.cyl(.035, .7, (-6.8, 10.4, 1.2), "Trim_Chrome", 10); k.tyre((-7.0, 10.4, .98), .33, .21, "z", "Trim_Aluminium")
    k.prop("tool_chest", (-3.2, 6.35, .02), 0); k.prop("engine_stand", (.6, 9.6, .02), 200); k.prop("tool_chest", (-4.0, -2.4, .02), 30); k.prop("oil_drum", (6.9, 11.0 - .15, .02), 0); k.prop("oil_drum", (6.2, 11.0 - .15, .02), 40)
    # engine crane, gearbox on a trolley, wheels on the floor, compressor, gas bottles
    with k.at((3.2, 9.6, .02), 160): [k.box((1.5, .08, .08), (0, s * .42, .09), "Metal_Red") for s in (-1, 1)]; k.box((.1, .9, .1), (-.7, 0, .1), "Metal_Red"); k.box((.12, .12, 1.6), (-.62, 0, .9), "Metal_Red"); k.sweep([(-.05, -.06), (.05, -.06), (.05, .06), (-.05, .06)], [(-.7, 0, 1.68), (.9, 0, 2.05)], "Metal_Red"); k.tube([(-.55, 0, .75), (.1, 0, 1.84)], .04, "Trim_Chrome", 8); k.tube([(.86, 0, 2.0), (.86, 0, 1.25)], .012, "Metal_Dark", 5); k.box((.55, .45, .4), (.86, 0, 1.03), "Trim_Aluminium", bevel=.06); k.cyl(.16, .5, (.86, 0, .9), "Metal_Dark", 14, axis="x"); [k.cyl(.035, .12, (.72 + i * .1, .24, 1.1), "@dark", 8, axis="y") for i in range(4)]; [k.cyl(.05, .05, (x, s * .42, .045), "@black", 10, axis="y") for x in (-.7, .7) for s in (-1, 1)]
    [k.tyre((5.2 + i * .03, 10.55 - (i % 2) * .02, .14 + i * .22), .33, .21, "z", "Trim_Aluminium") for i in range(3)]; k.tyre((4.3, 11.02, .34), .33, .21, "y", "Trim_Aluminium"); k.tyre((-.6, 8.0, .13), .33, .21, "z", "Trim_Aluminium")
    with k.at((-7.55, -.1, 0)): k.cyl(.27, 1.1, (0, 0, .5), "Metal_Red", 18, axis="y"); [k.lathe([(0, -.1), (.2, -.06), (.27, 0)], (0, 0, 0), "Metal_Red", 12) for _ in ()]; k.box((.3, .4, .3), (0, -.15, .92), "Metal_Dark", bevel=.03); k.cyl(.16, .06, (0, .22, .92), "@dark", 14, axis="y"); [k.box((.3, .05, .24), (0, s * .4, .12), "Metal_Dark") for s in (-1, 1)]; k.tube([(.1, .3, .8), (.1, .5, 1.6), (-.55, .55, 1.7), (-.55, .55, 3.2)], .015, "@blue", 5)
    for y, c in ((-1.45, "Metal_Green"), (-1.75, "Metal_Yellow")): k.lathe([(.115, 0), (.115, 1.15), (.09, 1.27), (.035, 1.33), (.035, 1.4)], (-7.85, y, .02), c, 14); k.cyl(.03, .06, (-7.85, y, 1.42), "Trim_Brass", 8)
    k.tube([(-7.98, -1.95, .95), (-7.72, -1.95, .95), (-7.72, -1.25, .95), (-7.98, -1.25, .95)], .008, "Trim_Chrome", 4)
    # hose reels, exhaust hose, tube lamps, heaters
    for b in BAYS[:2]: k.cyl(.24, .18, (1.6, b + .9, 3.95), "Metal_Yellow", 18, axis="y"); k.cyl(.1, .2, (1.6, b + .9, 3.95), "@black", 14, axis="y"); k.tube([(1.6, b + .9, 4.25), (1.6, b + .9, 3.95)], .02, "Metal_Dark", 5); k.tube([(1.83, b + .9, 3.95), (1.86, b + .9, 2.4)], .012, "@black", 5); k.cyl(.02, .12, (1.86, b + .9, 2.3), "Trim_Brass", 6)
    k.tube([(-1.8, .55, 4.1), (-1.8, .55, 3.0), (-1.6, .65, 2.2), (-1.7, .5, 1.5), (-1.5, .55, 1.2)], .06, "@amber", 8); k.spiral([(-X + .5, .55, 4.05), (-1.8, .55, 4.05)], .16)
    for i, b in enumerate(BAYS): [k.tube_light(2.4, (x, b, 3.95), 90, .35, light=2600 if x > 0 else 1500, color="fff0d8", radius=9) for x in (-3.8, 3.4)]
    # posters
    ih = Y - .3; k.poster("po_tyre", (bx + .01, -.3 + .25, 1.75), 0, .55); k.poster("po_oil", (3.55, ih - .01, 1.0 + .95), -90, .7) if False else None; k.poster("po_car", (bx + .01, 9.6 + .4, 2.2), 0, .8, "@dark"); k.clock((bx, -.95, 2.9), 0, .24, "Metal_Dark", "Neon_Cyan"); k.pic("calendar", .42, .33, (bx + .012, .75, 1.5)); k.poster("po_surf", (bx + .01, -4.05, 1.75), 0, .5); k.extinguisher((OY + 1, ih, 1.0), -90); k.pic("plate", .5, .25, (bx + .012, 7.0, 2.9)); k.pic("n_nosmoke", .3, .3, (bx + .012, -1.6, 2.1))
    k.box((.5, 1.1, .12), (-1.5, ih - .3, .06), "Metal_Dark") if False else None
    # ---- parts store behind the office, WC
    T = "Plaster_Warm"; ox = 2.6; k.iwall((-X + .3, OY), (-2.3, OY), 0, 3.06, T); k.iwall((-.9, OY), (ox + 1.0, OY), 0, 3.06, T); k.iwall((ox + 2.0, OY), (X - .3, OY), 0, 3.06, T, [(.5, 3.0, .95, 2.3, k.o("win", frame="Trim_White", glass="Glass_Store", cols=2, sill=False))]); k.box((2.4, .12, .5), (ox - 1.0 - .0, OY + .06, 2.7), T) if False else None
    k.box((1.4, .12, .8), (-1.6, OY + .06, 2.66), T); k.box((1.0, .12, .8), (ox + 1.5, OY + .06, 2.66), T); k.iwall((ox, -Y + .3), (ox, OY), 0, 3.06, T, inner="Plaster_Warm"); k.box((X * 2 - .6, -Y + .3 - OY if False else 6.27, .16), (0, (-Y + .3 + OY + .12) / 2, 3.14), "Wood_Teak"); k.quad((-X + .3, OY, 3.055), (X - .3, OY, 3.055), (X - .3, -Y + .3, 3.055), (-X + .3, -Y + .3, 3.055), "Plaster_White")
    k.railing([(-X + .4, OY + .02, 3.22), (X - .4, OY + .02, 3.22)], .95, "Metal_Yellow", "horizontal")
    for x, y, l in ((-6.6, -7.0, "boxes"), (-3.0, -7.4, "boxes"), (.6, -6.6, "wrapped")): k.pallet((x, y, 3.22), 0, l, .75)
    [k.tyre((5.0 + (i // 4) * .75, -6.3, 3.34 + (i % 4) * .21), .33, .2) for i in range(12)]; k.letters("PARTS", .22, (-1.6, OY + .13, 2.6), 90, "@red", "@red", .015, "wide")
    for y in (-10.9, -8.9): k.gondola((-3.4, y, 0), 90 if False else 90, 6.2, (["z_auto_1", "z_auto_2", "z_auto_3", "z_auto_4", "z_auto_5", "can_3"], ["z_auto_4", "z_auto_1", "can_3", "z_auto_2"]), 5, 2.1, .4, True, "Metal_Blue", strip=False)
    k.tube_light(2.4, (-3.4, -7.4, 3.04), 90, light=1400); [k.carton((-7.6 + (i % 2) * .5, -6.2 - (i // 2) * .55, .02), (.42, .46, .38), i * 4 - 6) for i in range(5)]
    # ---- office
    fz = .024; k.floor(ox + .12, X - .3, -Y + .3, OY, "Tile_Checker", fz); cx = 5.0
    k.box((.6, 2.5, 1.0), (cx, -9.1, .52), "Wood_Teak", bevel=.015); k.box((.76, 2.7, .05), (cx, -9.1, 1.05), "Trim_Red", bevel=.015); k.box((.02, 2.3, .07), (cx + .31, -9.1, .12), "@dark"); [k.box((.012, .03, .8), (cx + .306, -9.1 - 1.25 + i * .5, .55), "@brown") for i in range(6)]
    k.monitor((cx - .05, -9.75, 1.075), 180, "s_desk"); k.box((.14, .4, .02), (cx - .3, -9.75, 1.085), "@dark"); k.box((.22, .16, .06), (cx + .12, -8.5, 1.1), "@offwhite", bevel=.01); k.can("lab_2", .035, .13, (cx + .18, -8.15, 1.075), 60, neck=(.08, "red")); k.pic("mag_2", .2, .27, (cx + .2, -9.2, 1.08), 0, pitch=-90) if False else k.flat("mag_2", .2, .27, (cx + .2, -9.2, 1.08), 12)
    k.office_chair((cx - .95, -9.3, fz), 15, "@crimson"); k.point("clerk", cx - .8, -8.6, .02, 0); k.point("counter", cx + .85, -8.6, .02, 180); k.point("customer", cx + .85, -8.6, .02, 180); k.point("door", X + .6, -6.75, 0, 0); k.point("lola", -5.6, .9, .02, -10); k.point("seat_1", 7.7, -10.6, .45, 90)
    wx = ox + .13; k.gondola((wx, -10.4, 1.35), 0, 1.5, (["z_auto_1", "z_auto_3", "z_auto_5"], []), 3, 1.2, .26, False, "Wood_Teak", strip=False); k.pic("corkboard", 1.1, .77, (wx, -8.2, 1.75)); k.poster("po_car", (wx, -6.9, 1.7), 0, .75, "@dark"); k.pic("calendar", .4, .31, (wx, -5.75, 1.6))
    k.box((.5, .7, 1.25), (ox + .4, -7.3 - .2, .65), "Metal_Grey", bevel=.012); [k.box((.01, .62, .01), (ox + .655, -7.5, .35 + i * .3), "@dark") for i in range(4)]; [k.box((.02, .14, .02), (ox + .66, -7.5, .24 + i * .3), "Trim_Chrome") for i in range(4)]; k.plant((ox + .4, -7.5, 1.28), .55, "@teal", "leafy", .1, 12); k.box((.36, .3, .38), (ox + .35, -5.7, 1.1), "@black", bevel=.02); k.box((.5, .7, .88), (ox + .4, -5.75, .46), "Wood_Teak", bevel=.01); k.cyl(.06, .13, (ox + .42, -5.7, 1.0 - .08), "@choco", 12); [k.cyl(.035, .09, (ox + .5, -6.0 + i * .08, .9), "@" + c, 10) for i, c in enumerate(("coral", "white", "teal"))]
    with k.at((7.55, -10.75, 0), 90): k.box((.72, 1.5, .25), (0, 0, .27), "Leather_Brown", bevel=.05); k.box((.22, 1.5, .5), (-.32, 0, .55), "Leather_Brown", bevel=.07); [k.box((.72, .16, .42), (0, s * .72, .34), "Leather_Brown", bevel=.05) for s in (-1, 1)]; [k.box((.05, .05, .15), (x, y, .07), "@black") for x in (-.3, .3) for y in (-.65, .65)]
    k.box((.45, .8, .04), (7.4, -9.35, .4), "Wood_Teak", bevel=.01); [k.box((.03, .03, .38), (7.4 + x, -9.35 + y, .2), "@black") for x in (-.18, .18) for y in (-.36, .36)]; [k.flat(f"mag_{i + 3}", .2, .27, (7.4 + i * .03, -9.55 + i * .24, .423 + i * .002), 20 * i - 15) for i in range(3)]; k.pic("n_open_neon", .7, .33, (X - .36, -9.2, 2.35), 0, True); k.tube([(X - .37, -9.5, 2.5), (X - .37, -9.5, 2.75)], .004, "@black", 4)
    k.pendant((cx, -9.7, 3.05), .75, .2, "Metal_Teal"); k.pendant((cx, -8.4, 3.05), .75, .2, "Metal_Teal"); k.light("point", (cx + .3, -9.05, 1.95), 1100, "ffcf92", 6, night=False); k.panel_light(1.2, .3, (7.2, -7.2, 3.05), light=700, color="ffe2b8", radius=5); k.box((.06, .9, .04), (X - .33, -8.9, .72), "Trim_White"); k.pic("n_office", .5, .1, (ox + 1.5, OY + .125, 2.5), 90) if False else None


def clutter(k):
    """Right wall, painted lower walls, body parts, jacks, pennants: the working mess."""
    ih = Y - .3; bx = -X + .3
    k.box((16.2, .02, 1.25), (.0, ih - .008, .64), "@teal"); k.box((16.2, .024, .07), (.0, ih - .008, 1.29), "@red"); k.box((.02, 16.2, 1.25), (bx + .008, 3.1, .64), "@teal"); k.box((.024, 16.2, .07), (bx + .008, 3.1, 1.29), "@red"); [k.box((.02, 1.4, 1.25), (X - .31, y, .64), "@teal") for y in (.55, 6.05)]
    # the wall of the store and the office, seen from the bays
    oy = OY + .128; [(k.box((b - a, .02, 1.25), ((a + b) / 2, oy, .64), "@teal"), k.box((b - a, .024, .07), ((a + b) / 2, oy, 1.29), "@red")) for a, b in ((-X + .3, -2.32), (-.88, 3.55), (4.62, 5.08))]
    k.pic("z_board", 1.35, .9, (.55, oy + .02, 2.05), 90, thick=.02, edge="@wood"); k.poster("po_rental", (1.95, oy + .014, 2.05), 90, .62, "@dark"); k.poster("po_wanted", (2.8, oy + .014, 2.05), 90, .5); k.extinguisher((-.45, oy, .95), 90); k.pic("n_danger", .3, .36, (-.45, oy + .012, 2.35), 90); k.poster("po_movie", (-3.4, oy + .014, 2.05), 90, .62, "@dark"); k.pic("plate", .5, .25, (-4.6, oy + .014, 1.75), 90); k.pic("plate", .5, .25, (-4.6, oy + .014, 2.1), 90); k.poster("po_car", (-5.8, oy + .014, 2.0), 90, .75, "@dark"); k.letters("OFFICE", .17, (4.1, oy, 2.66), 90, "@red", "@red", .015, "wide")
    k.tube([(-7.9, oy + .06, 1.6), (-7.9, oy + .06, 2.95)], .03, "Metal_Grey", 7); k.box((.42, .14, .6), (-7.35, oy + .07, 1.75), "Metal_Grey", bevel=.012); k.box((.3, .1, .4), (-6.85, oy + .05, 1.75), "Metal_Grey", bevel=.01); k.tube([(-7.35, oy + .06, 2.05), (-7.35, oy + .06, 2.9)], .02, "Metal_Grey", 6)
    # steel shelf with parts, drill press, parts washer along the right wall
    with k.at((-2.4, ih - .02, .02), -90):
        [k.box((.05, .05, 2.0), (x, y, 1.0), "Metal_Blue") for x in (.03, .5) for y in (-1.6, 0, 1.6)]; [k.box((.55, 3.3, .03), (.27, 0, z), "Metal_Grey") for z in (.25, .85, 1.45, 1.98)]
        for z in (.27, .87, 1.47):
            y = -1.5
            while y < 1.4: w = k.rng.uniform(.22, .46); t = k.rng.random(); (k.carton((.27, y + w / 2, z), (.36, w * .9, k.rng.uniform(.2, .42)), 0, k.rng.choice(["kraft", "tan", "bread"])) if t < .4 else k.box((.36, w * .9, .2), (.3, y + w / 2, z + .1), "@" + k.rng.choice(["blue", "red", "yellow", "dark"]), bevel=.012) if t < .7 else k.cyl(.1, .16, (.28, y + w / 2, z), "Trim_Chrome", 14) if t < .85 else k.tyre((.28, y + w / 2, z + .1), .17, .1, "z", "Trim_Chrome")); y += w + .05
        [k.tyre((.3, -1.1 + i * .75, 2.13), .33, .2) for i in range(4)]
    k.box((.45, .4, .06), (-.1, ih - .32, .05), "Metal_Dark"); k.cyl(.045, 1.7, (-.1, ih - .2, .05), "Trim_Chrome", 12); k.box((.3, .5, .34), (-.1, ih - .36, 1.55), "Metal_Green", bevel=.05); k.cyl(.03, .3, (-.1, ih - .5, 1.12), "Trim_Chrome", 8); k.cyl(.16, .03, (-.1, ih - .42, .92), "Metal_Dark", 16); [k.tube([(-.25, ih - .4, 1.5), (-.4, ih - .4 + .2 * cos(a), 1.5 + .2 * sin(a))], .01, "Trim_Chrome", 5) for a in (.4, 2.5, 4.6)]
    k.box((.9, .55, .3), (1.6, ih - .32, .8), "@crimson", bevel=.02); [k.box((.05, .05, .66), (1.6 + a * .4, ih - .32 + b * .22, .33), "@dark") for a in (-1, 1) for b in (-1, 1)]; k.box((.88, .03, .55), (1.6, ih - .08, 1.2), "@crimson"); k.tube([(1.6, ih - .3, .95), (1.6, ih - .3, 1.3), (1.75, ih - .35, 1.32), (1.78, ih - .36, 1.2)], .012, "Trim_Chrome", 6)
    # hood, doors and bumper leaning on the wall, exhausts and fan belts hanging
    with k.at((3.2, ih - .06, .03), -90, 14): k.slab([(-.68, 0), (.68, 0), (.62, .9), (.5, 1.12), (-.5, 1.12), (-.62, .9)], 0, .035, "@aqua", "@soot", "@aqua"); k.box((.02, .5, .75), (.04, 0, .55), "@aqua", bevel=.008)
    for i, (x, c) in enumerate(((7.35 - 3.0 + .25, "coral"), (7.75 - 3.0 + .4, "butter"))):
        with k.at((x, ih - .08 - i * .02, .03), -90, 10): k.slab([(-.5, .05), (.5, .0), (.52, .62), (.34, 1.12), (-.38, 1.12), (-.5, .66)], 0, .06, "@" + c, "@soot", "@" + c); k.slab([(-.4, .68), (.42, .66), (.3, 1.04), (-.34, 1.04)], .061, .064, "@water", False, False); k.box((.02, .14, .03), (.075, .32, .56), "Trim_Chrome")
    for i in range(4): y0 = 1.62 + i * .09; k.tube([(3.9 + i * .28, ih - .1, 3.9 - 1.45), (3.9 + i * .28, ih - .1, 1.5 + i * .06)], .025, "Trim_Chrome", 7) if False else None
    for i, x in enumerate((-3.95, -3.8, -3.6)): k.tube([(bx + .06, x - .45 + .13 * cos(a), 1.75 + (.2 + i * .02) * sin(a)) for a in np.linspace(0, 6.28, 17)[:-1]], .012, "@black", 5, True)
    # floor jack, stands, creeper, drain pan, hoses on the floor
    with k.at((4.7, -4.35 + .1, .03), 24): k.box((.62, .26, .1), (0, 0, .1), "@red", bevel=.02); [k.cyl(.045, .05, (x, y, .045), "@dark", 10, axis="y") for x in (-.25, .27) for y in (-.13, .13)]; k.tube([(-.25, 0, .15), (-.95, 0, .85)], .017, "Trim_Chrome", 7); k.cyl(.06, .04, (.25, 0, .16), "@dark", 12)
    for x, y in ((.75, -3.9), (.75, -.5), (4.45, -.55)): [k.tube([(x + a * .12, y + b * .12, .02), (x, y, .3)], .014, "@amber", 5) for a in (-1, 1) for b in (-1, 1)]; k.cyl(.022, .14, (x, y, .28), "Trim_Chrome", 8); k.box((.09, .04, .03), (x, y, .43), "Trim_Chrome")
    k.box((1.05, .42, .04), (1.7, -4.55 + .15, .08), "@dark", bevel=.012); k.box((.22, .3, .05), (1.28, -4.4, .125), "@red", bevel=.02); [k.cyl(.03, .03, (1.7 + a * .45, -4.4 + b * .17, .035), "@black", 8, axis="y") for a in (-1, 1) for b in (-1, 1)]; k.lathe([(.25, 0), (.25, .08), (.24, .08), (.2, .012), (0, .01)], (2.6, -2.2, .024), "@black", 18)
    k.tube([(-.4 + .012 * i * cos(i * .55), 6.9 + .012 * i * sin(i * .55), .04) for i in range(18, 52)], .013, "@red", 5)
    # pennants under the trusses, work radio, coffee, stool, fire bucket
    for x, y0, y1, zz in ((-2.2, -4.6, 11.0, 4.35), (1.8, 11.0, -4.6, 4.35)):
        n = 26; q = [(x, y0 + (y1 - y0) * i / n, zz - 1.4 * (i / n) * (1 - i / n)) for i in range(n + 1)]; k.tube(q, .005, "@black", 3)
        for i in range(n): a, b = q[i], q[i + 1]; k.add([a, b, (x, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - .26)], [(0, 1, 2), (2, 1, 0)], "@" + ("coral", "yellow", "aqua", "ivory")[i % 4])
    k.stool((-6.5, 3.2, .024), .62, "@crimson", .19); k.box((.16, .36, .2), (bx + .25, 5.7, 1.0), "@crimson", bevel=.03); k.cyl(.06, .01, (bx + .335, 5.62, 1.0), "@dark", 14, axis="x"); k.tube([(bx + .25, 5.85, 1.1), (bx + .25, 6.0, 1.45)], .004, "Trim_Chrome", 4)
    k.poster("po_oil", (-3.4, ih - .015, 2.75), -90, .8, "@dark"); k.poster("po_music", (.3, ih - .015, 2.45), -90, .62, "@dark"); k.poster("po_tyre", (6.95 + .35, ih - .015, 2.3), -90, .8, "@dark"); k.letters("no credit, no crying", .2, (bx + .02, 9.2, 4.35), 0, "@red", "@red", .01, "script")


_, D_, H_ = 24, 18, 7.5
VIEWS = std_views(24, 18, 7.5) + [("in_deep", (-6.6, -3.2, 2.3), (3, 7.5, 1.3), 19, "inside"), ("in_wall", (3.5, 8.2, 1.8), (-2.2, -5, 1.6), 20, "inside"), ("in_back", (6.4, 5.4, 1.8), (-7, 3.5, 1.7), 20, "inside"), ("in_office", (8.0, -5.5, 1.9), (3.6, -10, 1.1), 18, "inside"), ("gate", (13.5, -4.2, 1.7), (0, 2.5, 2.2), 24)]
