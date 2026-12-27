"""Halcyon Motors: mid century showroom under a rising wing roof on six leaning white steel frames, raked glass front, coral portal, stone slab with a tall sign fin."""
from svc import *
W, D = 18, 12; YS = (-17.2, -10.2, -3.2, 3.2, 10.2, 17.2); XB = -4.2; ZB = 5.7
rz = lambda x: 7.9 - (13.3 - x) * .142                 # top of the wing roof
gx = lambda z: 9.3 + z * .27                            # raked glass
PLATES = ((5.3, 6.9, 158), (4.5, 14.1, 205), (5.3, -6.9, 202), (4.5, -14.1, 155))


def seat(k, loc, yaw, col):
    with k.at(loc, yaw):
        k.box((.62, .68, .12), (0, 0, .38), col, bevel=.05)
        with k.at((-.3, 0, .62), 0, -14): k.box((.1, .68, .56), (0, 0, 0), col, bevel=.045)
        [k.tube([(a * .2, b * .22, .33), (a * .28, b * .28, 0)], .014, "Trim_Brass", 6) for a in (-1, 1) for b in (-1, 1)]


def build(k):
    k.dim = 0.19
    k.keep("Trim_Brass", "Wood_Teak", Trim_Chrome="Trim_Brass" if False else "Trim_Chrome", Neon_White="Lamp_Warm", Marble_White="Terrazzo_White", Roof_White="Stucco_White", Plaster_Warm="Plaster_White")
    GL, SL, BR = "Glass_Store", "Trim_White", "Trim_Brass"
    # ---- floor and forecourt
    k.box((22.6, 35.4, .3), (-.3, 0, -.135), "Concrete_Slab"); k.floor(XB, 10.6, -17.4, 17.4, "Terrazzo_White", .024); [k.box((.025, 34.8, .008), (x, 0, .026), BR) for x in (1.2, 9.0)]; [k.box((7.8, .025, .008), (5.1, y, .026), BR) for y in (-10.5, -3.0, 3.0, 10.5)]
    # ---- wing roof
    x0, x1, yy = XB - .6, 13.3, 18.9
    def deck(z0, mat, up): k.quad(*[(a, b, rz(a) + z0) for a, b in (((x0, -yy), (x1, -yy), (x1, yy), (x0, yy)) if up else ((x0, yy), (x1, yy), (x1, -yy), (x0, -yy)))], mat)
    deck(0, "Roof_White", True); deck(-.3, "Wood_Teak", False)
    k.sweep([(-.05, -.34), (.1, -.27), (.1, .05), (-.12, .05), (-.12, 0), (-.05, 0)], [(x0, -yy, rz(x0)), (x1, -yy, rz(x1)), (x1, yy, rz(x1)), (x0, yy, rz(x0))], SL, closed=True)
    k.tube([(x0, -yy - .13, rz(x0) - .1), (x1 + .13, -yy - .13, rz(x1) - .1), (x1 + .13, yy + .13, rz(x1) - .1), (x0, yy + .13, rz(x0) - .1)], .022, "Neon_Orange", 6)
    for y in np.arange(-18.2, 18.3, .9): k.box((.0, .0, .0), (0, 0, 0), SL) if False else k.sweep([(-.02, 0), (.02, 0), (.012, .045), (-.012, .045)], [(x0, y, rz(x0)), (x1 - .15, y, rz(x1 - .15))], "Roof_White", caps=False)
    for y in YS:                                                              # leaning columns and roof beams, tapered
        for s in (-1, 1):
            pass
        b, h = .13, lambda x: .22 + .5 * max(0, min(1, (x - XB) / (12.2 - XB))); xs = [XB, 2, 8, 12.45, 13.0]; V = []
        for x in xs: zt = rz(x) - .3; hh = h(x) if x < 12.6 else .1; V += [(x, y - b, zt), (x, y + b, zt), (x, y + b * .8, zt - hh), (x, y - b * .8, zt - hh)]
        k.add(V, [(4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4) for i in range(len(xs) - 1) for j in range(4)], SL)
        zt = rz(12.4) - .5; V = [(11.0, y - .1, 0), (11.34, y - .1, 0), (11.34, y + .1, 0), (11.0, y + .1, 0), (11.75, y - .15, zt), (12.62, y - .15, zt), (12.62, y + .15, zt), (11.75, y + .15, zt)]; k.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], SL); k.box((.62, .5, .05), (11.18, y, .045), "Metal_Dark"); k.lathe([(.32, 0), (.3, .09), (.2, .12)], (11.17, y, 0), "Concrete_White", 18)
    # ---- raked glass front with mullions
    P = lambda y, z, o=0: (gx(z) + o, y, z)
    def pane(y0, y1, z0, n, rows=(2.75, 5.0)):
        zt = min(rz(gx(7)) - .33, 7.0); k.quad(P(y0, z0), P(y1, z0), P(y1, zt), P(y0, zt), GL); m = np.linspace(y0, y1, n + 1)
        for y in m: k.sweep([(-.035, -.05), (.035, -.05), (.035, .07), (-.035, .07)], [P(y, z0), P(y, zt)], SL, up=(1, 0, 0))
        for z in [z0 + .03, zt - .04] + [r for r in rows if r > z0 + .3]: k.box((.13, y1 - y0, .07), ((gx(z)), (y0 + y1) / 2, z), SL)
    pane(-17.3, -2.95, .22, 9); pane(2.95, 17.3, .22, 9); pane(-2.95, 2.95, 3.85, 3)
    for a, b in ((-17.5, -2.9), (2.9, 17.5)): k.box((.42, b - a, .24), (9.42, (a + b) / 2, .11), "Stone_Honey", bevel=.02); k.box((.5, b - a, .05), (9.42, (a + b) / 2, .24), "Concrete_White", bevel=.012)
    # ---- coral portal, open
    for s in (-1, 1): k.box((3.2, .32, 3.5), (10.6, s * 2.78, 1.76), "Stucco_Coral", bevel=.02); k.box((3.0, .05, 3.2), (10.6, s * 2.6, 1.65), "Wood_Teak"); k.box((.05, .05, 3.3), (12.18, s * 2.58, 1.7), "Neon_White")
    k.box((3.5, 5.9, .36), (10.65, 0, 3.66), "Stucco_Coral", bevel=.03); k.box((2.9, 5.1, .03), (10.6, 0, 3.47), "Wood_Teak"); k.box((.05, 5.2, .05), (12.18, 0, 3.42), "Neon_White"); [k.cyl(.07, .015, (x, y, 3.44), "Lamp_Inside", 12) for x in (9.7, 11.3) for y in (-1.5, 0, 1.5)]
    k.flat("mat", 3.4, 1.6, (10.4, 0, .03)); k.letters("HALCYON", .95, (12.55, -.0, 4.45), 0, "Neon_White", "Trim_Coral", .22, "heavy", spacing=1.1, back=True); k.box((.3, 7.2, .08), (12.62, 0, 3.92), SL); k.letters("MOTORS", .3, (12.42, 0, 3.66), 0, SL, SL, .03, "din", spacing=1.6)
    # ---- right side: stone slab and sign fin; left side: glass corner and stone
    def side(y, s):
        # trapezoid of glass from the front to x = 3, stone behind it
        o = s * .0; zt = lambda x: rz(x) - .32; Q = [(3.0, y, .22), (gx(.22), y, .22), (gx(7.0), y, 7.0), (3.0, y, zt(3.0))]; k.quad(*(Q if s < 0 else Q[::-1]), GL)
        for x in (3.0, 5.2, 7.4): k.box((.09, .1, zt(x) - .1), (x, y, zt(x) / 2 + .05), SL)
        k.box((6.6, .4, .24), (6.2, y, .11), "Stone_Honey", bevel=.02); k.box((6.4, .1, .07), (6.3, y, 2.75), SL); k.box((7.2, .1, .07), (6.8, y, 5.0), SL); k.sweep([(-.035, -.05), (.035, -.05), (.035, .05), (-.035, .05)], [(gx(.2), y, .2), (gx(7), y, 7)], SL, up=(0, 1, 0))
        q = [(XB - .2, zt(XB - .2) + .1), (3.05, zt(3.05) + .1)]; a, b = ((3.05, y - s * .15 + s * .3), (XB - .2, y - s * .15 + s * .3)) if s > 0 else ((XB - .2, y - s * .15 + s * .3), (3.05, y - s * .15 + s * .3)); k.wall(a, b, 0, rz(XB) - .3, .32, "Stone_Honey", inner="Plaster_Warm")
        zz = rz(XB) - .3; T = [(XB - .2, y + s * .15, zz), (3.05, y + s * .15, zz), (3.05, y + s * .15, zt(3.05))]; U = [(x, y - s * .17, z) for x, _, z in T]; k.add(T, [(0, 1, 2) if s < 0 else (2, 1, 0)], "Stone_Honey"); k.add(U, [(2, 1, 0) if s < 0 else (0, 1, 2)], "Plaster_Warm")
        for z in np.arange(.55, 5.2, .55): k.box((7.2, .02, .018), (-.6, y + s * .152, z), "@soot")
    side(17.45, 1); side(-17.45, -1)
    fy = 18.35; k.slab([(0, 0)] * 3, 0, 0, SL) if False else None; k.add([(x, y, z) for y in (fy - .28, fy + .28) for x, z in ((5.4, 0), (8.2, 0), (7.6, 13.2), (5.4, 12.2))], [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "Stucco_Coral"); [k.tube([(8.24, fy + q, .3), (7.65, fy + q, 13.24), (5.36, fy + q, 12.24), (5.36, fy + q, 1)], .024, "Neon_Orange", 6) for q in (-.2, .2)]
    k.box((3.4, .9, .5), (6.8, fy, .22), "Stone_Honey", bevel=.03)
    for s in (-1, 1):
        for i, c in enumerate("HALCYON"): k.letters(c, .92, (6.65 - i * .012, fy + s * .28, 11.0 - i * 1.22), s * 90, "Neon_White", SL, .1, "heavy")
    # ---- rear block: offices and workshop
    Z = ZB; k.wall((-11.7, 17.4), (-11.7, -17.4), 0, Z, .3, "Stucco_White", [(1.2, 5.2, 0, 3.9, k.o("roller", mat="Metal_White", open=.0)), (6.4, 10.4, 0, 3.9, k.o("roller", mat="Metal_White", open=.0)), (12.0, 13.0, 0, 2.15, k.o("steel", sign="n_staff")), (15.0, 18.2, 1.1, 2.7, k.o("hung", blind=.4)), (20.0, 23.2, 1.1, 2.7, k.o("hung", blind=.25, ac=True)), (25.4, 28.6, 1.1, 2.7, k.o("hung")), (30.6, 32.2, 1.6, 2.6, k.o("louvre"))])
    k.wall((XB - .2, 17.4), (-11.7, 17.4), 0, Z, .3, "Stucco_White", [(1.4, 5.6, 1.4, 2.9, k.o("win", glass="Glass_Office", cols=4))]); k.wall((-11.7, -17.4), (XB - .2, -17.4), 0, Z, .3, "Stucco_White", [(1.0, 2.0, 0, 2.15, k.o("steel", mat="Metal_Teal")), (3.4, 6.4, 1.4, 2.9, k.o("win", glass="Glass_Office", cols=3))])
    k.flat_roof([(-11.7, -17.4), (XB - .1, -17.4), (XB - .1, 17.4), (-11.7, 17.4)], Z - .55, .55, .3, "Stucco_White"); k.band([(-11.7, -17.4), (XB - .2, -17.4)], .9, .08, .03, "Trim_Coral", False); k.band([(-11.7, 17.4), (-11.7, -17.4)], 4.45, .5, .025, "Stucco_Coral", False); k.letters("SERVICE", .34, (-11.73, 11.6, 4.7), 180, "@ivory", "@ivory", .03, "heavy", spacing=1.2); k.letters("PARTS", .34, (-11.73, -7.0, 4.7), 180, "@ivory", "@ivory", .03, "heavy", spacing=1.2)
    k.rtu((-7.8, 8, Z - .55), 0, (2.6, 1.7, 1.3)); k.rtu((-7.8, -6, Z - .55), 0, (2.2, 1.5, 1.2)); k.hatch((-9.6, 0, Z - .55)); k.duct([(-9.0, 8, Z - .2), (-10.2, 8, Z - .2), (-10.2, 1.8, Z - .2)], .5, .4); [k.vent((x, y, Z - .55), t) for x, y, t in ((-6, 14, "mushroom"), (-10, 13, "goose"), (-6.4, -13, "mushroom"), (-10, -13.4, "stack"), (-5.6, 2.4, "pipe"))]; k.dish((-10.6, -10.4, Z - .55), 200); [k.skylight((-7.6, y, Z - .55), 1.3, 2.4) for y in (13.4, -11.2)]
    [k.downpipe(-11.7, y, 0, Z - .5, 180) for y in (17.0, -.4, -17.0)]; k.meters((-11.7, 4.3 - .0, 1.1), 180, 2, 3.2); k.ladder(-11.7, -14.7 + .5, .3, Z, 180, True); k.ac_split((-11.7, -8.7, 3.5), 180); k.prop("dumpster", (-12.45, -16.0, 0), 180) if False else k.bin((-12.1, 5.3 - .6, 0), 180, "blue"); k.bin((-12.1, 4.0 - .15 - 1.0, 0), 184, "forest")
    [k.tyre((-12.15, 11.55 + (i % 2) * .03, .11 + i * .21), .33, .2) for i in range(4)]; [k.bollard(-12.1, y, .9) for y in (16.4, 11.95 - .9, 6.7)]; [k.bulkhead((-11.7, y, 4.25), 180) for y in (14.2, 9.0)] if False else None; k.gasmeter((-7, -17.4, 0), -90); k.ac_split((-9.6, 17.4, 3.4), 90)
    [k.plant((12.0 - .3, y, 0), 1.35, "@white", "palm", .32, 20) for y in (-3.6 - .35, 3.6 + .35)]; [k.box((.5, 5.4, .36), (12.0, y, .18), "Concrete_White", bevel=.03) for y in (-13.7, 13.7)]
    for y in np.concatenate([np.linspace(-16.0, -11.4, 9), np.linspace(11.4, 16.0, 9)]): k.plant((12.0 + k.rng.uniform(-.08, .08), y, .12), .75 * k.rng.uniform(.8, 1.2), "@brown", "leafy", .1, 9)
    inside(k)


def inside(k):
    k.interior(-4.1, 10.0, -17.2, 17.2, 7.2, ev_day=9.8, name="showroom")
    SL, BR = "Trim_White", "Trim_Brass"; ZC = lambda x: rz(x) - .31
    # back wall of the showroom: stone middle, teal sides with office windows
    k.wall((XB, -17.4), (XB, 17.4), 0, rz(XB) - .3, .15, "Plaster_Warm", [(1.4, 4.6, .5, 2.7, k.o("win", glass="Glass_Office", cols=3, sill=False, frame=SL)), (5.4, 6.5, 0, 2.4, k.o("door", glass="Glass_Office", leaf="Trim_White")), (7.2, 10.4, .5, 2.7, k.o("win", glass="Glass_Office", cols=3, sill=False, frame=SL)), (24.4, 27.6, .5, 2.7, k.o("win", glass="Glass_Office", cols=3, sill=False, frame=SL)), (28.6, 29.7, 0, 2.4, k.o("door", glass="Glass_Office", leaf="Trim_White"))])
    k.box((.25, 9.6, 4.6), (XB + .12, 0, 2.3), "Stone_Honey"); [k.box((.02, 9.6, .018), (XB + .25, 0, z), "@soot") for z in np.arange(.5, 4.6, .5)]; k.letters("HALCYON", .62, (XB + .25, 0, 3.6), 0, "Lamp_Warm", BR, .09, "heavy", spacing=1.1); k.letters("drive into the sunset", .32, (XB + .25, 0, 2.85), 0, "@ivory", "@ivory", .02, "script")
    for i, (r, c) in enumerate(((1.0, "Trim_Coral"),)): pass
    # plates with light ring, ring lamp above
    for i, (x, y, a) in enumerate(PLATES):
        r = 2.75; k.lathe([(r + .12, .024), (r + .1, .06), (r, .085)], (x, y, 0), "Trim_Chrome", 64); k.lathe([(r, .086), (r - .05, .1), (r - .1, .1)], (x, y, 0), "Lamp_Inside", 64); k.cyl(r - .1, .004, (x, y, .098), "Metal_Dark", 64); k.lathe([(r - .5, .108), (r - .55, .108)], (x, y, 0), "Trim_Chrome", 64)
        k.point(f"plate_{i + 1}", x, y, .102, a); zl = 4.75; R_ = 2.0; k.lathe([(R_ - .06, zl), (R_ - .06, zl + .1), (R_ + .06, zl + .1), (R_ + .06, zl), ][::-1], (x, y, 0), SL, 56); k.lathe([(R_ - .06, zl), (R_ + .06, zl)], (x, y, 0), "Lamp_Inside", 56); [k.tube([(x + R_ * cos(b), y + R_ * sin(b), zl + .08), (x + R_ * cos(b), y + R_ * sin(b), ZC(x + R_ * cos(b)))], .006, "@steel", 4) for b in (.5, 2.6, 4.7)]
        k.light("spot", (x + .2, y, 4.7), 4200, "fff0dc", 9, 52, night=False)
        sx = x + 3.05 if x < 5 else x - 3.2; py = y + (2.4 if y > 0 else -2.4) * (-1 if abs(y) > 10 else 1); k.box((.32, .42, .03), (1.75, py, .04), "Metal_Dark", bevel=.01); k.tube([(1.7, py, .05), (1.7, py, 1.05)], .02, BR, 8); k.pic(["po_car", "po_car", "po_car", "po_car"][i], .36, .5, (1.72, py, 1.3), 180, False, -12, "po_car", .015)
    # sales desk: curved, with two places
    A = np.linspace(-62, 62, 17); cx, R0 = -4.6, 3.9; ring = lambda r, z: [(cx + r * cos(math.radians(a)), r * sin(math.radians(a)) * 1.02, z) for a in A]
    k.sweep([(-.3, 0), (.0, 0), (.0, 1.0), (-.3, 1.0)], ring(R0, .024), "Wood_Teak"); k.sweep([(-.72, 0), (.06, 0), (.06, .05), (-.72, .05)], ring(R0, 1.02), "Marble_White"); k.sweep([(0, 0), (.02, 0), (.02, .06), (0, .06)], ring(R0 + .03, .92), "Lamp_Warm"); k.sweep([(0, 0), (.015, 0), (.015, .1), (0, .1)], ring(R0 + .01, .03), "Trim_Brass")
    for a in (-32, 30): x, y = cx + (R0 - .3) * cos(math.radians(a)), (R0 - .3) * sin(math.radians(a)); k.monitor((x, y, 1.07), 180 + a, "s_desk"); k.box((.14, .4, .018), (x - .27 * cos(math.radians(a)), y - .27 * sin(math.radians(a)), 1.08), "@dark", yaw=a); k.office_chair((x - 1.1, y * .55, .024), a, "@coral")
    x = cx + R0 - .2; k.plant((x, .0, 1.07), .5, "@coral", "leafy", .1, 14); [k.box((.02, .1, .15), (x, .5 + i * .13, 1.15), "@" + c, yaw=8) for i, c in enumerate(("teal", "coral", "white"))]; k.point("counter", -.0 + .3, .0, .024, 180); k.point("customer", .3, 0, .024, 180); k.point("clerk", -1.9, .4, .024, 0); k.point("door", 12.6, 0, 0, 0); k.point("car_out", 14.5, 0, 0, 0)
    # lounge on the left, coffee bar and parts wall on the right
    for x, y, a, c in ((-1.0, -9.2, 40, "@teal"), (-1.2, -11.6, -35, "@teal"), (-2.9, -9.1, 0 + 20, "@coral"), (-2.9, -11.4, -20, "@coral")): seat(k, (x if x > -2 else -3.2, y, .024), a if x < -2 else 180 - a, c)
    k.box((3.4, 4.2, .012), (-2.1, -10.3, .03), "#rug") if False else k.flat("rug", 4.4, 3.2, (-2.1, -10.3, .032)); k.cyl(.48, .03, (-2.1, -10.3, .42), "Marble_White", 24); k.lathe([(.26, .03), (.05, .08), (.03, .42)], (-2.1, -10.3, 0), BR, 16); [k.flat(f"mag_{i}", .2, .27, (-2.1 + q, -10.3 + w_, .455), a) for i, q, w_, a in ((2, .1, .12, 30), (1, -.12, -.14, 200))]; k.plant((-3.4, -13.2, .024), 1.7, "@white", "palm", .26, 22); k.plant((-3.4, -7.6, .024), 1.3, "@white", "leafy", .2, 18)
    k.box((.65, 3.6, 1.0), (-3.75, 9.0 - .6, .52), "Trim_Coral", bevel=.02); k.box((.8, 3.8, .05), (-3.72, 8.4, 1.05), "Marble_White", bevel=.012); k.box((.4, .5, .5), (-3.8, 7.4, 1.33), "Trim_Chrome", bevel=.03); k.box((.12, .4, .05), (-3.55, 7.4, 1.2), "@black"); [k.cyl(.035, .08, (-3.6, 8.1 + i * .1, 1.075), "@white", 10) for i in range(5)]; k.crate((-3.7, 9.5, 1.08), 0, (.3, .4, .1), "@wood", ["orange_f", "lemon"]); [k.stool((-2.9, y, .024), .78, "@ivory", .18, BR) for y in (7.2, 8.0, 8.8, 9.6)]
    k.box((.03, 3.0, 1.0), (XB + .165, 8.4, 2.35), "@offwhite"); k.pic("menu_bakery", 1.1, .73, (XB + .19, 7.6, 2.35), 0, True); k.pic("s_tv", 1.2, .75, (XB + .19, 9.0, 2.35), 0, True)
    # wheels and paint chips on the right wall
    yw = 17.45 - .17
    for i in range(4):
        with k.at((-3.0 + i * 1.15, yw - .02, 2.35), -90): k.box((.04, .9, .9), (0, 0, 0), "@soot", bevel=.01); k.tyre((.14, 0, 0), .36, .2, "y", "Trim_Chrome" if i % 2 else "Trim_Aluminium", 90)
    for i in range(12):
        with k.at((-3.35 + (i % 6) * .62, yw - .01, 1.15 + (i // 6) * .38), -90): k.box((.03, .5, .28), (0, 0, 0), "@" + ("crimson", "coral", "yellow", "teal", "aqua", "navy", "silver", "black", "forest", "purple", "ivory", "orange")[i], bevel=.012)
    k.poster("po_car", (-1.6, -yw + .02, 2.3), 90, 1.35, "@white"); k.poster("po_tyre", (.6, -yw + .02, 2.3), 90, 1.35, "@white"); k.extinguisher((2.4, yw, .95), -90); k.clock((XB + .16, 13.0 + .7, 3.3), 0, .3); [k.poster("po_surf", (XB + .16, y, 1.75), 0, .75, "@white") for y in (13.7,)]
    for y in (-12.5, -6.0, 6.0, 12.5): [k.cyl(.1, .24, (x, y, ZC(x) - .24), "@black", 12) for x in (-1.5,)]; k.cyl(.08, .01, (-1.5, y, ZC(-1.5) - .25), "Lamp_Inside", 12)
    [k.pendant((-1.3 + .0, y, ZC(-1.3)), 2.7, .2, BR, "globe", "Lamp_Inside") for y in (-3.9, -3.3, 3.3, 3.9)]; k.light("point", (-.7, 0, 2.75), 2200, "ffd7a0", 9, night=False); k.light("rect", (-1.6, -10.2, 4.6), 2200, "ffe0b4", 9, 80, (0, 0, -1), (2, 6), night=False); k.light("rect", (-1.6, 10.2, 4.6), 2200, "ffe0b4", 9, 80, (0, 0, -1), (2, 6), night=False); k.light("point", (11.4, 0, 3.0), 700, "ffd7a0", 6)
    for i, y in enumerate((-10.3, 8.4)): k.point(f"seat_{i + 1}", -3.1 if i == 0 else -2.9, -9.1 if i == 0 else 8.8, .42 if i == 0 else .8, 20 if i == 0 else 180)


VIEWS = std_views(36, 24, 8, .85) + [("in_a", (8.2, 3.0, 2.2), (-4, -7, 1.3), 18, "inside"), ("in_b", (-3.6, -4.5, 2.0), (7, 8.0, 1.6), 18, "inside"), ("gate", (20, -5.5, 1.7), (4, 2, 3.0), 26, "dusk")]
