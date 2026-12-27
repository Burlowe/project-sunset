"""Tidal Fuel: gull wing canopy on four leaning legs over two islands with two pumps each, small walk-in shop at the back, open car wash bay beside it, tall price sign."""
from svc import *
TEAL, WH, OR = "Stucco_Teal", "Stucco_White", "@orange"; ISL = (2.9, 9.3); PY = (-3.5, 3.5); SX0, SX1, SY0, SY1 = -12.6, -5.8, -12.4, 5.2


def pump(k, loc, yaw=0, n=1):
    """Fuel pump, looks to both sides (+X and -X)."""
    with k.at(loc, yaw):
        k.box((.62, 1.0, .12), (0, 0, .06), "@dark", bevel=.02); k.box((.52, .9, 1.15), (0, 0, .7), "@white", bevel=.05); k.box((.55, .93, .3), (0, 0, .34), "@orange", bevel=.02); k.box((.55, .93, .06), (0, 0, .53), "@teal"); k.box((.46, 1.05, .42), (0, 0, 1.6), "@teal", bevel=.1); k.box((.5, .12, 1.6), (0, .5, .9), "@light", bevel=.03); k.box((.5, .12, 1.6), (0, -.5, .9), "@light", bevel=.03)
        for s in (0, 180):
            with k.at((0, 0, 0), s):
                k.pic("s_till", .44, .27, (.265, 0, 1.12), 0, True, 0, None, .015, "@black"); k.letters("TIDAL", .13, (.236, 0, 1.62), 0, "@ivory", None, .004, "heavy_italic"); [k.box((.02, .13, .09), (.265, -.26 + i * .26, .84), "@" + c) for i, c in enumerate(("green", "yellow", "red"))]
                for q in (-1, 1): k.box((.09, .1, .3), (.29, q * .5, 1.0), "@black", bevel=.015); k.box((.12, .035, .05), (.36, q * .5, 1.13), "@" + ("green" if q > 0 else "black")); k.tube([(.38, q * .5, 1.12), (.45, q * .5, 1.05)], .012, "Trim_Chrome", 6); k.tube([(.3, q * .5, .86), (.42, q * .56, .5), (.44, q * .6, .3), (.38, q * .62, .22), (.28, q * .58, .5), (.22, q * .54, 1.3), (.2, q * .5, 1.52)], .016, "@black", 7)


def build(k):
    k.dim = 0.3
    k.keep(Neon_White="Lamp_Inside", Neon_Orange="Neon_Orange", Concrete_White=WH, Plaster_White=WH, Metal_Brushed="Trim_Chrome"); k.lean = False
    k.box((25.6, 29.6, .3), (0, 0, -.135), "Concrete_Slab"); [k.box((.03, 29.6, .008), (x, 0, .017), "@grey") for x in (-4.4, -.9, 6.1, 12.2)]; [k.box((17, .03, .008), (4.2, y, .017), "@grey") for y in (-10.5, -5.2, 0, 5.2, 10.5)]
    # ---- canopy: gull wing profile along Y, thin edges, wood coloured belly, light panels
    y0, y1 = -10.6, 10.6; top = [(-1.7, 6.55), (2.6, 5.75), (6.1, 5.55), (9.6, 5.75), (14.3, 6.85)]; bot = [(-1.7, 6.38), (2.6, 5.28), (6.1, 5.08), (9.6, 5.28), (14.3, 6.68)]; n = 5; ycut = lambda i: (0, .9, 1.2, .9, 0)[i]
    A = [(x, y0 + ycut(i), z) for i, (x, z) in enumerate(top)]; B = [(x, y1 - ycut(i), z) for i, (x, z) in enumerate(top)]; C_ = [(x, y0 + ycut(i), z) for i, (x, z) in enumerate(bot)]; D = [(x, y1 - ycut(i), z) for i, (x, z) in enumerate(bot)]
    k.add(A + B, [(i, i + 1, n + i + 1, n + i) for i in range(4)], WH); k.add(C_ + D, [(n + i, n + i + 1, i + 1, i) for i in range(4)], WH); k.add(A + C_, [(n + i, n + i + 1, i + 1, i) for i in range(4)], "@orange"); k.add(B + D, [(i, i + 1, n + i + 1, n + i) for i in range(4)], "@orange"); k.quad(A[0], B[0], D[0], C_[0], "@orange"); k.quad(C_[4], D[4], B[4], A[4], "@orange")
    k.tube([A[4], *[(a, b, c) for a, b, c in A[::-1]][1:]], .045, "@white", 6); k.tube(B, .045, "@white", 6); k.tube([A[4], B[4]], .05, "@white", 6)
    off = lambda P, dy, dz: [(x, y + dy, z + dz) for x, y, z in P]; k.tube(off(A, -.03, -.09), .02, "Neon_Orange", 6); k.tube(off(B, .03, -.09), .02, "Neon_Orange", 6); k.tube([(14.335, y0 + .05, 6.73), (14.335, y1 - .05, 6.73)], .022, "Neon_Orange", 6); k.tube([(-1.73, y0, 6.47), (-1.73, y1, 6.47)], .02, "Neon_Orange", 6)
    zb = lambda x: np.interp(x, [p[0] for p in bot], [p[1] for p in bot])
    for y in np.arange(-9, 9.1, 1.0): [k.quad((a, y + .01, zb(a) - .004), (b, y + .01, zb(b) - .004), (b, y - .01, zb(b) - .004), (a, y - .01, zb(a) - .004), "@light") for a, b in zip([-1.5, 2.6, 6.1, 9.6], [2.6, 6.1, 9.6, 14.1])]
    for x in (.4, 4.4, 7.8, 11.9):
        for y in (-7.0, -2.4, 2.4, 7.0):
            a = -math.degrees(math.atan2(zb(x + .1) - zb(x - .1), .2))
            with k.at((x, y, zb(x) - .012), 0, a): k.box((.9, 1.3, .03), (0, 0, 0), "@light"); k.quad((-.38, .58, -.017), (.38, .58, -.017), (.38, -.58, -.017), (-.38, -.58, -.017), "Lamp_Inside")
    [k.light("spot", (x, y, 5.0), 2600, "fff0d8", 11, 65) for x in (4.4, 8.2) for y in (-3.6, 3.6)]
    k.letters("TIDAL", 1.05, (12.6, -2.6, 7.35), 0, "Lamp_Inside", "@teal", .2, "heavy_italic", spacing=1.05, back=True); k.letters("FUEL", 1.05, (12.6, 2.6, 7.35), 0, "Neon_Orange", "@orange", .2, "heavy_italic", spacing=1.05, back=True); k.box((.2, 9.4, .08), (12.7, .0, 6.78), "@white"); [k.tube([(12.7, y, 6.8), (11.9, y, 6.3)], .03, "@white", 5) for y in (-4, -1.3, 1.3, 4)]
    # ---- legs and islands
    for x in ISL:
        P = rounded_rect(x - .62, x + .62, -5.9, 5.9, .6, 8); k.prism(P, .0, .17, "Concrete_Slab", bevel=.03); k.sweep([(.0, 0), (.02, 0), (.02, .1), (0, .1)], [(*p, .02) for p in P], "@hazard", closed=True)
        for s in (-1, 1):
            zt = zb(x) + .03; k.add([(x - .2, s * 4.75 - .16, .15), (x + .2, s * 4.75 - .16, .15), (x + .2, s * 4.75 + .16, .15), (x - .2, s * 4.75 + .16, .15), (x - .34, s * 5.6 - .1, zt), (x + .34, s * 5.6 - .1, zt), (x + .34, s * 5.6 + .1, zt), (x - .34, s * 5.6 + .1, zt)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], TEAL); k.box((.5, .42, .1), (x, s * 4.75, .21), "@dark"); k.bollard(x, s * 6.35, .95) if False else None
            k.tube([(x - .4, s * 5.65, .1), (x - .4, s * 5.65, .8), (x + .4, s * 5.65, .8), (x + .4, s * 5.65, .1)], .045, "@hazard", 8)
        for i, y in enumerate(PY): pump(k, (x, y, .17)); k.box((.3, .3, .5), (x, y - s * .0 + (1.15 if y < 0 else -1.15), .42), "@blue", bevel=.03); k.box((.26, .26, .02), (x, y + (1.15 if y < 0 else -1.15), .68), "@water"); k.tube([(x + .05, y + (1.15 if y < 0 else -1.15), .5), (x + .12, y + (1.2 if y < 0 else -1.2), 1.05)], .01, "@wood", 5)
        k.prop("trash_bin", (x, 0, .17)); k.letters(str(1 + ISL.index(x)), .34, (x + .0, 0, 3.0), 0, None, None) if False else None
    for i, (x, y) in enumerate((x + s * 1.9, y) for x, s in ((2.9, 1), (9.3, -1)) for y in PY): k.point(f"pump_{i + 1}", x, y, .02, 90)
    for i, (x, a) in enumerate(((6.1, 1), (-.9, 1), (12.4, -1))): [k.add([(x - .1, a * -1.2 + y, .021), (x + .1, a * -1.2 + y, .021), (x + .1, a * .1 + y, .021), (x + .3, a * .1 + y, .021), (x, a * .8 + y, .021), (x - .3, a * .1 + y, .021), (x - .1, a * .1 + y, .021)], [(0, 1, 2, 6) if a > 0 else (6, 2, 1, 0), (5, 2 + 1, 4) if a > 0 else (4, 3, 5)], "@lane") for y in (-8.6, 8.6)] if False else None
    # ---- price sign
    k.box((.7, 1.9, .5), (12.2, -13.5, .22), "Stone_Honey", bevel=.03); [k.box((.2, .16, 8.4), (12.2, -13.5 + s * .85, 4.3), WH, bevel=.03) for s in (-1, 1)]; k.box((.34, 2.7, 1.5), (12.2, -13.5, 7.9), "@teal", bevel=.12)
    for a in (0, 180):
        with k.at((12.2, -13.5, 0), a):
            k.letters("TIDAL", .55, (.17, 0, 8.12), 0, "Lamp_Inside", "@white", .05, "heavy_italic"); k.tube([(.19, -1.1 + i * .1, 7.55 + .09 * sin(i * .9)) for i in range(23)], .03, "Neon_Orange", 5)
            for i, (t, p, c) in enumerate((("REGULAR", "2.99", "green"), ("SUPER", "3.29", "yellow"), ("DIESEL", "3.45", "dark"))): z = 6.5 - i * .92; k.box((.24, 1.56, .82), (0, 0, z), "@soot", bevel=.03); k.letters(t, .17, (.125, -.0, z + .27), 0, "@" + (c if c != "dark" else "light"), None, .005, "bold", width=.9); k.letters(p, .4, (.125, 0, z - .1), 0, "Neon_Orange", None, .008, "mono")
            k.box((.2, 1.56, .5), (0, 0, 3.55), "@orange", bevel=.02); k.letters("CAR WASH", .2, (.105, 0, 3.55), 0, "@ivory", None, .005, "wide")
    [k.plant((12.2 + x, -13.5 + y, .3), .7, "@brown", "leafy", .1, 10) for x, y in ((.2, -.6), (.22, .5), (-.2, .0))]
    # ---- shop
    H = 3.9; ops = [(1.0, 5.0, .45, 2.9, k.o("win", glass="Glass_Store", cols=3, sill=False)), (5.4, 9.4, .45, 2.9, k.o("win", glass="Glass_Store", cols=3, sill=False)), (10.4, 12.4, 0, 2.9, k.o("frame", transom=2.35)), (13.0, 16.8, .45, 2.9, k.o("win", glass="Glass_Store", cols=3, sill=False))]
    k.wall((SX1, SY0), (SX1, SY1), 0, H, .28, WH, ops); k.wall((SX1, SY1), (SX0, SY1), 0, H, .28, WH, [(4.6, 5.6, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_staff"))]); k.wall((SX0, SY1), (SX0, SY0), 0, H, .28, WH, [(2.0, 3.0, 0, 2.15, k.o("steel", mat="Metal_Teal")), (5.0, 6.4, 1.7, 2.6, k.o("hung", bars="Metal_White")), (9.6, 10.6, 0, 2.1, k.o("steel", mat="Metal_White", sign="n_wc")), (13.6, 15.0, 1.7, 2.6, k.o("hung", bars="Metal_White", ac=False))]); k.wall((SX0, SY0), (SX1, SY0), 0, H, .28, WH, [(3.4, 5.6, .9, 2.5, k.o("win", glass="Glass_Store", cols=2))])
    k.plinth((SX1, SY0), (SX1, SY1), .45, .04, "Tile_Teal", [(10.38, 12.42)]); [k.plinth(a, b, .45, .04, "Tile_Teal", g) for a, b, g in (((SX1, SY1), (SX0, SY1), [(4.55, 5.65)]), ((SX0, SY1), (SX0, SY0), [(1.95, 3.05), (9.55, 10.65)]), ((SX0, SY0), (SX1, SY0), []))]
    RP = [(SX0, SY0), (SX1, SY0), (SX1, SY1), (SX0, SY1)]; k.flat_roof(RP, H - .1, .75, .28, WH, cap="@orange"); k.band([(SX0, SY0), (SX1, SY0), (SX1, SY1), (SX0, SY1)], H - .75, .55, .06, "@teal"); k.band(RP, H - .82, .07, .09, "@orange"); [k.wall(a, b, H, H + .65, .28, WH) for a, b in zip(RP, RP[1:] + RP[:1])]
    k.box((1.5, 17.0, .14), (SX1 + .75, -3.6, 3.12), WH, bevel=.03); k.box((.06, 17.1, .18), (SX1 + 1.5, -3.6, 3.12), "@orange"); [k.quad((SX1 + .3, y + .5, 3.045), (SX1 + 1.2, y + .5, 3.045), (SX1 + 1.2, y - .5, 3.045), (SX1 + .3, y - .5, 3.045), "Lamp_Inside") for y in (-10, -6, -2, 2.8)]
    k.letters("SHOP", .62, (SX1 + .02, -8.9, 4.15), 0, "Lamp_Inside", "@orange", .1, "heavy_italic"); k.letters("COFFEE  SNACKS  ICE", .3, (SX1 + .06, -.4, 4.1), 0, "@orange", "@orange", .03, "wide"); k.letters("open 24 h", .32, (SX1 + .06, -5.1, 4.12), 0, None, None, .02, "script", neon="Neon_Orange", tube=.012)
    zz = H - .1; k.rtu((-9.6, -8.6, zz), 90, (2.0, 1.4, 1.1)); k.vent((-11.4, -3.6, zz), "goose"); k.vent((-8, 2.8, zz), "mushroom"); k.vent((-7.2, -3, zz), "pipe"); k.hatch((-10.4, 1.6, zz)); k.dish((-11.8, 4.2, zz), 190, .4); k.antenna((-6.6, 4.4, zz), 3, "whip"); k.solar((-9.0, -4.2, zz), 4)
    # ---- in front of the shop and round the sides
    F = SX1 + .52; k.box((.75, 1.7, 1.45), (F, 2.2 + .2, .76), "@white", bevel=.02); k.letters("ICE", .5, (F + .38, 2.4, 1.1), 0, "@blue", None, .006, "wide"); [k.box((.02, .74, .5), (F + .38, 2.4 + s * .4, .45), "@water") for s in (-1, 1)]; k.prop("vending_soda", (F + .02, 4.3, .015)); k.prop("newspaper_box", (F, -3.45, .015)); k.prop("atm", (F, -11.9, .015)) if False else None
    k.box((.65, 1.5, 1.7), (F, -11.4, .86), "@grey", bevel=.01); [[k.lathe([(.14, 0), (.15, .05), (.15, .34), (.09, .42), (.09, .46)], (F - .05, -11.85 + i * .33 - .0, .12 + j * .55), "@white", 10) for i in range(4) if i != 4] for j in range(3)] if False else None; [k.box((.01, .012, 1.6), (F + .33, -12.1 + i * .1, .86), "@steel") for i in range(15)]; [k.lathe([(.14, 0), (.15, .05), (.15, .34), (.09, .42), (.09, .46)], (F + .2, -11.9 + i * .33, .1), "@white", 10) for i in range(4)] if False else None; k.pic("n_nosmoke", .3, .3, (F + .345, -11.4, 1.2)); k.letters("GAS", .2, (F + .34, -11.4, 1.55), 0, "@red", None, .005, "wide")
    [k.crate((F, -9.2 + i * .5, .015), 90, (.4, .48, .26), "@" + c, None) for i, c in enumerate(("teal", "teal"))]; [k.can("lab_1", .06, .24, (F - .1 + (j % 3) * .13, -9.2 + i * .5 - .1 + (j // 3) * .14, .05), 0, 8, "water", (.07, "blue")) for i in range(2) for j in range(6)]; k.flat("mat", 1.8, 1.0, (SX1 + .75, -1.0, .022)); k.plant((F, .45, .015), 1.0, "@orange", "palm", .18); k.plant((F, -2.55, .015), 1.0, "@orange", "palm", .18)
    k.meters((SX0, -3.0, 1.1), 180, 1, 2.6); k.ac_split((SX0, .0, 2.3), 180); k.downpipe(SX0, SY1 - .25, 0, zz, 180); k.downpipe(SX0, SY0 + .3, 0, zz, 180); k.bin((SX0 - .45, 4.4, 0), 180, "forest"); k.bin((SX0 - .45, 3.7, 0), 183, "blue"); [k.tyre((SX0 - .4, -11.2 + (i % 2) * .02, .11 + i * .21), .33, .2) for i in range(3)]; k.prop("dumpster", (-11.2, -13.45, 0), -90); k.cable((SX0 - .05, -3, 3.7), (SX0 - .05, 5.0, 3.6), .12); k.poster("po_surf", (-7.8, SY0 - .015, 1.6), -90, .6) if False else None
    with k.at((-3.0, -13.2, 0), 60): k.box((.4, .5, 1.45), (0, 0, .74), "@red", bevel=.04); k.pic("n_cards", .3, .12, (.205, 0, 1.0)); k.letters("AIR", .24, (.205, 0, 1.25), 0, "@ivory", None, .005, "wide"); k.tube([(.2, .1, .8), (.35, .2, .3), (.3, .5, .05), (.1, .7, .03), (-.2, .6, .03)], .014, "@black", 6); k.cyl(.17, .1, (.0, .3, .9), "@black", 14, axis="y")
    k.bollard(-2.5, -13.6, .8); k.bollard(-3.6, -12.7, .8)
    wash(k); inside(k)


def wash(k):
    """Open car wash tunnel: brushes, arches, striped gates."""
    x0, x1, y0, y1, H = -12.4, -4.6, 7.3, 12.9, 3.9; WH = "Stucco_White"; T = "Tile_White"
    k.wall((x1, y1), (x0, y1), 0, H, .3, WH, [(1.2, 3.4, 1.6, 2.8, "win"), (4.4, 6.6, 1.6, 2.8, "win")], inner=T); k.wall((x0, y0), (x1, y0), 0, H, .3, WH, inner=T); [k.wall(a, b, 3.35, H, .3, "@blue") for a, b in (((x1, y0 + .3), (x1, y1 - .3)), ((x0, y1 - .3), (x0, y0 + .3)))]; k.quad((x0, y1, 3.35), (x1, y1, 3.35), (x1, y0, 3.35), (x0, y0, 3.35), WH); k.flat_roof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], H - .08, .28, .28, WH, cap="@orange"); [k.wall(a, b, H, H + .2, .28, WH) for a, b in (((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)))]
    k.floor(x0, x1, y0 + .3, y1 - .3, "Concrete_Slab", .02); k.box((x1 - x0, .3, .01), ((x0 + x1) / 2, 10.1, .024), "@dark"); [k.box((x1 - x0 - .6, .08, .12), ((x0 + x1) / 2, 10.1 + s * 1.25, .07), "@hazard", bevel=.02) for s in (-1, 1)]
    for x in (-6.0, -8.4, -10.8): k.sweep([(-.06, -.06), (.06, -.06), (.06, .06), (-.06, .06)], [(x, y0 + .36, 0), (x, y0 + .36, 3.2), (x, y1 - .36, 3.2), (x, y1 - .36, 0)], "@blue" if x != -8.4 else "@orange", up=(1, 0, 0))
    def brush(p, h, c, axis="z", r=.42):
        with k.at(p, 0, 0, -90 if axis == "y" else 0):
            k.cyl(.07, h, (0, 0, 0), "@steel", 8); m = 26; V = []; F = []
            for i in range(m): a = 2 * pi * i / m; b = a + .16; q = r * k.rng.uniform(.88, 1.05); V += [(.07 * cos(a), .07 * sin(a), .05), (q * cos(b), q * sin(b), .05), (q * cos(b + .05), q * sin(b + .05), h - .05), (.07 * cos(a), .07 * sin(a), h - .05)]; F += [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3), (4 * i + 3, 4 * i + 2, 4 * i + 1, 4 * i)]
            k.add(V, F, "@" + c)
    for s, y in ((-1, y0 + .85), (1, y1 - .85)): brush((-8.0, y, .3), 2.5, "blue"); brush((-10.2, y, .3), 2.5, "orange")
    brush((-9.2, y0 + .75, 2.85), y1 - y0 - 1.5, "blue", "y", .4)
    k.letters("CAR WASH", .5, (x1 + .01, 10.1, 3.64), 0, "Lamp_Inside", "@orange", .07, "heavy_italic", width=4.0); k.cyl(.07, .1, (x1 + .05, 8.0, 2.5), "Neon_Orange", 12, axis="x"); k.box((.1, .5, .24), (x1 + .06, 12.65 - .0, 1.9), "@dark"); k.box((.4, .5, 1.3), (x1 + .6, 7.0, .66), "@blue", bevel=.04); k.pic("menu_wash", .4, .3, (x1 + .81, 7.0, 1.0), 0, True); [k.bollard(x1 + .5, y, .9) for y in (7.75, 12.5)]
    k.tube_light(5, (-8.5, y0 + .7, 3.3), 90, light=0); k.tube_light(5, (-8.5, y1 - .7, 3.3), 90); k.light("rect", (-8.5, 10.1, 3.2), 1500, "dcecff", 7, 80, (0, 0, -1), (5, 2), night=False); k.point("wash_in", x0 - 1, 10.1, 0, 0); k.point("wash_out", x1 + 3, 10.1, 0, 0); k.vent((-8, 10, H - .08), "turbine"); k.tank((-10.8, 11.6, H - .08), .6, 1.0, .3, "Metal_White")


def inside(k):
    k.interior(-10.9, -6.1, -12.1, 4.9, 3.0, ev_day=9.0, name="shop")
    x0, x1, y0, y1, zc = -10.9, SX1 - .28, SY0 + .28, SY1 - .28, 3.02; k.floor(x0, SX1 + .02, y0, y1, "Tile_White", .024); k.ceiling(x0, x1, y0, y1, zc, "@white", .6, "@light"); k.wall((x0, y0), (x0, y1), 0, zc, .1, "@white"); k.wall((x0 - .1, y1 + .05), (x0 - .1, y1 + .06), 0, 0.1, 0, "@white") if False else None; k.box((.02, y1 - y0, .5), (x0 + .012, (y0 + y1) / 2, 2.7), "@teal"); k.box((.022, y1 - y0, .06), (x0 + .012, (y0 + y1) / 2, 2.42), "@orange")
    k.fridge((x0 + .02, -8.2, .024), 0, 7, H=2.0); k.letters("COLD DRINKS", .24, (x0 + .03, -8.2, 2.72), 0, "@ivory", None, .02, "wide"); k.letters("HOT COFFEE", .24, (x0 + .03, -2.4, 2.72), 0, "@ivory", None, .02, "wide")
    k.gondola((-8.3, -9.2, .024), 0, 3.6, (["bag_1", "bag_2", "bag_3", "bag_4", "pack_6"], ["pack_2", "can_5", "can_6", "pack_10", "cereal_1"]), 4, 1.45, .4); k.gondola((-8.3, -5.2, .024), 0, 2.4, (["pack_6", "bag_5", "pack_10", "pack_2"], ["det_1", "det_2", "can_7", "lab_4"]), 4, 1.45, .4)
    # coffee corner
    k.box((.6, 2.7, .9), (x0 + .32, -2.4, .47), "@wood", bevel=.01); k.box((.64, 2.74, .04), (x0 + .33, -2.4, .94), "@ivory"); [(k.box((.4, .4, .55), (x0 + .28, y, 1.24), "Trim_Chrome" if i else "@black", bevel=.03), k.box((.02, .26, .12), (x0 + .485, y, 1.38), "@dark")) for i, y in enumerate((-3.3, -2.8))]; [k.cyl(.12, .4, (x0 + .3, -2.1 + i * .3, .98), "@" + c, 14) for i, c in enumerate(("hotpink", "aqua"))]; [k.lathe([(.035, 0), (.045, .13)], (x0 + .5, -1.4 + (i % 3) * .1, .97 + (i // 3) * .02), "@white", 8) for i in range(9)]; k.pic("menu_bakery", 1.3, .55, (x0 + .03, -2.4, 2.1), 0, True)
    # till by the door
    cy = 2.0; k.box((.6, 3.0, 1.0), (-8.9, cy + .1, .52), "@teal", bevel=.015); k.box((.72, 3.1, .05), (-8.87, cy + .1, 1.05), "@ivory", bevel=.012); k.box((.02, 3.0, .12), (-8.595, cy + .1, .35), "@orange"); k.monitor((-8.95, cy - .5, 1.075), 180, "s_till", .34); k.box((.3, .8, .5), (-8.75, cy + 1.1, 1.33), "Trim_Chrome"); k.quad((-8.595, cy + .72, 1.1), (-8.595, cy + 1.48, 1.1), (-8.595, cy + 1.48, 1.56), (-8.595, cy + .72, 1.56), "Glass_Store"); [k.cyl(.018, .7, (-8.78 + (i % 3) * .06, cy + 1.1, 1.18 + (i // 3) * .14), "@" + ("brick", "crust")[i % 2], 7, axis="y") for i in range(6)]; [k.pbox(k.rng.choice(["pack_6", "pack_10", "bag_3", "pack_2"]), (.08, .1, .13), (-8.6, cy - 1.2 + i * .11, 1.14), "light") for i in range(6)]
    k.box((.04, 3.0, 1.9), (x0 + .03, cy + .3, 1.3), "@brown"); [(k.box((.26, 2.9, .025), (x0 + .15, cy + .3, .9 + i * .38), "@wood"), ) for i in range(4)]
    for i in range(4):
        with k.at((x0 + .28, cy + .3, .915 + i * .38)): k.shelf_goods(2.8, .24, .32, ["lab_5", "lab_3", "can_9", "lab_4", "can_3"] if i < 2 else ["pack_4", "pack_2", "pack_9"])
    k.stool((-9.7, cy + .6, .024), .65, "@dark"); k.point("clerk", -9.65, cy + .0, .024, 0); k.point("counter", -7.95, cy + .0, .024, 180); k.point("customer", -7.95, cy, .024, 180); k.point("door", SX1 + 1.0, -1.0, 0, 0); k.point("fridge", x0 + 1.5, -8.2, .024, 180)
    k.gondola((x1 - .02, 2.9, .024), 180, 2.6, (["mag_1", "mag_2", "mag_3", "mag_4", "mag_5", "mag_6"], []), 3, 1.0, .28, False, "@offwhite", strip=False) if False else None; k.pic("n_open_neon", .8, .38, (x1 + .1, 3.2, 2.2), 0, True); [k.pic(p, .9, .6, (x1 + .13, y, 2.4)) for p, y in (("promo_4", -10.6), ("promo_2", -5.7))]; k.poster("po_oil", (-7.4, y1 - .01, 1.75), -90, .8, "@white"); k.poster("po_surf", (-8.6, y1 - .01, 1.75), -90, .6, "@white"); k.extinguisher((-6.6, y1, 1.0), -90); k.cctv((x0 + .05, y0 + .3, 2.75), 40)
    for x, y, l in ((-7.4, -9.6, 1900), (-7.4, -5.6, 1900), (-7.4, -1.6, 1700), (-7.6, 2.4, 1700)): k.panel_light(.6, 1.2, (x, y, zc), light=l, color="fff0dc", radius=6)
    [k.panel_light(.6, 1.2, (-9.7, y, zc)) for y in (-9.6, -5.6, -1.6, 2.4)]


VIEWS = std_views(30, 26, 8, .9) + [("in_a", (-6.5, 3.6, 1.8), (-10.4, -6, 1.2), 18, "inside"), ("pumps", (14.5, 4.6, 1.7), (2, -2, 1.9), 24), ("night", (22, 10, 2.0), (0, -2, 3.4), 26, "night")]
