"""Santa Vela Police: tropical brutalism. Two office floors with deep concrete fins float on round columns over a set-back glass lobby; board-marked stair tower with a star, flag terrace with steps, patrol garage at the side, radio mast."""
from svc import *
W, D = 20, 14; CW, CC, BL = "Concrete_White", "Concrete_Wall", "Glass_Tower_Blue"
XG = 8.6; XU = 11.9; XB = -13.5; Y0, Y1 = -19.4, 13.4; Z1 = 4.5; ZR = 12.6; T0, T1 = 13.4, 19.5


def star(r, n=5, q=.42, ph=90): return [(r * (1 if i % 2 == 0 else q) * cos(math.radians(ph + i * 180 / n)), r * (1 if i % 2 == 0 else q) * sin(math.radians(ph + i * 180 / n))) for i in range(2 * n)]


def emblem(k, loc, yaw, s=1.0, lit=True):
    """Shield with a star, waves and a ring."""
    with k.at(loc, yaw, scale=s):
        sh = [(-.8, .75), (-.55, .92), (0, 1.0), (.55, .92), (.8, .75), (.84, .1), (.62, -.5), (0, -1.05), (-.62, -.5), (-.84, .1)]; k.slab(sh, 0, .1, "@navy"); k.slab([(a * .88, b * .88) for a, b in sh], .1, .13, "@blue"); k.cyl(.56, .03, (.145, 0, .06), "@navy", 28, axis="x"); k.slab([(a, b + .08) for a, b in star(.5)], .16, .2, "Trim_Brass")
        k.tube([(.13, a * .94, b * .94) for a, b in sh], .025, "Trim_Brass", 6, True); [k.tube([(.14, -.4 + i * .08, -.62 - j * .13 + .025 * sin(i * 1.5)) for i in range(11) if abs(-.4 + i * .08) < .45 - j * .14], .018, "@ivory", 5) for j in range(2)]; lit and k.tube([(.05, a * 1.06, b * 1.06) for a, b in sh], .022, "Neon_Blue", 6, True)


def build(k):
    k.dim = 0.22
    k.keep("Trim_Brass", Lamp_Warm="Lamp_Inside", Concrete_Slab=CC, Neon_Cyan="Neon_Blue", Glass_Clear="Glass_Store", Marble_White="Floor_Polished", Terrazzo_White="Floor_Polished")
    k.box((27.6, 39.6, .3), (0, 0, -.135), CC); k.box((5.5, 26.5, .02), (11.2, 0, .012), "Paving_Deco") if False else k.floor(XG, 13.85, -12.5, 13.2, "Paving_Deco", .022)
    # ---- ground floor: glass lobby in the middle, concrete left and right
    gl = lambda **q: k.o("win", glass="Glass_Store", frame="@dark", sill=False, **q); LY = 8.6
    k.wall((XG, Y0), (XG, -LY), 0, Z1, .3, CC, [(1.0, 4.6, 0, 3.6, k.o("roller", mat="Metal_Blue", open=0)), (5.6, 9.2, 0, 3.6, k.o("roller", mat="Metal_Blue", open=0))])
    k.wall((XG, -LY), (XG, LY), 0, Z1, .3, CW, [(.4, 3.4, .1, 3.9, gl(cols=2, rows=1)), (3.6, 6.4, .1, 3.9, gl(cols=2)), (7.1, 10.1, 0, 3.9, k.o("frame", frame="@dark", transom=2.7)), (10.8, 13.6, .1, 3.9, gl(cols=2)), (13.8, 16.8, .1, 3.9, gl(cols=2))]); k.wall((XG, LY), (XG, T0), 0, Z1, .3, CC, [(.8, 4.0, 1.2, 3.2, k.o("win", glass="Glass_Office", frame="@dark", cols=3, sill=False))])
    side = lambda n, u0, st, w, z0, z1, **q: [(u0 + i * st, u0 + i * st + w, z0, z1, k.o("win", glass="Glass_Office", frame="@dark", sill=False, **q)) for i in range(n)]
    k.wall((XB, T1), (XB, Y0), 0, Z1, .3, CC, [(2.0, 3.1, 0, 2.2, k.o("steel", mat="Metal_Blue", win=True)), (8.0, 11.6, 0, 3.4, k.o("roller", mat="Metal_Blue", open=0)), (12.8, 16.4, 0, 3.4, k.o("roller", mat="Metal_Blue", open=0)), (17.6, 21.2, 0, 3.4, k.o("roller", mat="Metal_Blue", open=0)), (23.2, 24.3, 0, 2.2, k.o("steel", mat="Metal_Blue", sign="n_staff")), (26, 28.4, 2.0, 3.2, k.o("hung", bars="Metal_Dark", frame="@dark")), (30, 32.4, 2.0, 3.2, k.o("hung", bars="Metal_Dark", frame="@dark", ac=True)), (34.4, 37.2, 1.4, 3.2, k.o("louvre"))])
    k.wall((XB, Y0), (XG, Y0), 0, Z1, .3, CC, side(3, 9.4, 3.6, 2.4, 2.0, 3.2, cols=2) + [(2.0, 5.6, 0, 3.4, k.o("roller", mat="Metal_Blue", open=0)), (6.6, 7.7, 0, 2.2, k.o("steel", mat="Metal_Blue"))])
    for a, b, g in (((XG, Y0), (XG, -LY), [(.95, 4.65), (5.55, 9.25)]), ((XB, Y0), (XG, Y0), [(1.95, 5.65), (6.55, 7.75)])): k.plinth(a, b, .5, .05, "@soot", g)
    # ---- upper floors: glass box behind fins, floating slabs
    UP = [(XB, Y0), (XU - .9, Y0), (XU - .9, Y1), (XB, Y1)]; O = [(XB - .0, Y0 - .45), (XU, Y0 - .45), (XU, Y1), (XB, Y1)]
    k.box((XU - XB, Y1 - Y0 + .45, .5), ((XU + XB) / 2, (Y0 - .45 + Y1) / 2, Z1 + .25), CW, bevel=.04); [k.box((XU - XB + .1, Y1 - Y0 + .5, .28), ((XU + XB) / 2 + .02, (Y0 - .45 + Y1) / 2, z), CW, bevel=.03) for z in (8.55,)]; k.box((XU - XB + .3, Y1 - Y0 + .7, .8), ((XU + XB) / 2 + .05, (Y0 - .5 + Y1) / 2, ZR - .3), CW, bevel=.05)
    for a, b in ((UP[0], UP[1]), (UP[1], UP[2])): k.wall(a, b, Z1 + .5, ZR - .6, 0, "@dark"); d = Vector(b) - Vector(a) if False else None
    def curtain(a, b, z0, z1, st):
        L = math.dist(a, b); n = round(L / st)
        with k.face(a, b):
            k.quad((0, -.02, z0), (L, -.02, z0), (L, -.02, z1), (0, -.02, z1), BL); [k.box((.05, .07, z1 - z0), (i * L / n, -.03, (z0 + z1) / 2), "@dark") for i in range(n + 1)]; k.box((L, .08, .7), (L / 2, -.03, z0 + .35), "@navy"); k.box((L, .08, .05), (L / 2, -.03, z1 - .75), "@dark")
    for z0, z1 in ((Z1 + .5, 8.42), (8.7, ZR - .7)): curtain(UP[0], UP[1], z0, z1, 1.6); curtain(UP[1], UP[2], z0, z1, 1.6)
    for i, y in enumerate(np.arange(Y0 + .3, Y1 - .2, 1.6)):                                        # deep fins, slightly turned
        k.add([(XU - .95, y - .07, Z1 + .5), (XU + .0, y + .12, Z1 + .5), (XU + .0, y + .28, Z1 + .5), (XU - .95, y + .09, Z1 + .5), (XU - .95, y - .07, ZR - .7), (XU + .0, y + .12, ZR - .7), (XU + .0, y + .28, ZR - .7), (XU - .95, y + .09, ZR - .7)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], CW)
    [k.box((.16, .5, ZR - Z1 - 1.2), (x, Y0 - .2, (Z1 + ZR) / 2 - .1), CW) for x in np.arange(XB + .3, XU - .5, 1.6)]
    k.wall((XB, Y1), (XB, Y0), Z1 + .5, ZR - .6, .3, CC, [(1.4 + i * 3.1, 3.5 + i * 3.1, z, z + 1.7, k.o("win", glass="Glass_Office", frame="@dark", cols=2)) for i in range(10) for z in (.9, 4.6)])
    # columns
    for y in (-15.4, -11.6 + .2, -4.6, 4.6, 11.2): k.lathe([(.44, 0), (.42, .1), (.36, .16), (.34, Z1 - .5), (.6, Z1 - .02)], (10.9, y, 0), CW, 24)
    k.quad((XG, LY + 4.8, Z1 - .006), (XU - .05, LY + 4.8, Z1 - .006), (XU - .05, Y0, Z1 - .006), (XG, Y0, Z1 - .006), "Wood_Teak"); [k.box((.12, 1.6, .02), (10.0, y, Z1 - .02), "Lamp_Inside") for y in (-14, -9, -6, -2, 2, 6, 9.5)]
    # ---- stair tower
    TP = [(XB, T0), (XU + .5, T0), (XU + .5, T1), (XB, T1)]; ZT = 16.6; tx = XU + .5
    k.wall((tx, T0), (tx, T1), 0, ZT, .35, CC, [(1.0, 2.0, 3.6, 15.2, k.o("win", glass="Glass_Office", frame="@dark", cols=1, rows=7, sill=False))]); k.wall((tx, T1), (4.0, T1), 0, ZT, .35, CC, [(3.0, 5.2, 1.4, 3.0, k.o("win", glass="Glass_Office", frame="@dark"))]); k.wall((4.0, T1), (4.0, T0), 0, ZT, .35, CC, [(2.2, 3.3, 12.7, 14.9, k.o("steel", mat="Metal_Blue", lamp=False))]); k.wall((4.0, T0), (tx, T0), 0, ZT, .35, CC); k.wall((4.0, T1), (XB, T1), 0, ZR, .35, CC, [(2.2 + i * 3.0, 4.4 + i * 3.0, z, z + 1.7, k.o("win", glass="Glass_Office", frame="@dark", cols=2)) for i in range(5) for z in (1.4, 5.6, 9.3)]); k.wall((XB, T1), (XB, T0), Z1, ZR, .35, CC, [(1.4, 4.4, z, z + 1.7, k.o("win", glass="Glass_Office", frame="@dark", cols=3)) for z in (1.1, 4.8)])
    k.flat_roof([(4.0, T0), (tx, T0), (tx, T1), (4.0, T1)], ZT - .3, .3, .35, CC, cap=CW); k.flat_roof([(XB, T0), (4.05, T0), (4.05, T1), (XB, T1)], ZR - .55, .55, .3, CC, cap=CW); k.wall((tx, T0), (4.0, T0), Z1 + .4, ZR + .1, .05, CC) if False else None
    emblem(k, (tx + .02, 17.55, 13.6), 0, 1.55); emblem(k, (7.6, T1 + .02, 13.6), 90, 1.4); [k.letters(c, .82, (tx + .02, 17.55, 10.9 - i * 1.12), 0, "Lamp_Inside", "@navy", .14, "din") for i, c in enumerate("POLICE")]; k.tube([(tx + .04, 14.05, .4), (tx + .04, 14.05, ZT - .1)], .024, "Neon_Blue", 6); k.tube([(tx + .04, 15.75, .4), (tx + .04, 15.75, ZT - .1)], .024, "Neon_Blue", 6) if False else None
    k.box((2.4, 5.6, .35), (tx + .1, 16.45, .16), CC, bevel=.03) if False else None; k.box((.9, 5.0, .55), (tx + .55, 16.6, .27), CW, bevel=.03); [k.plant((tx + .55 + k.rng.uniform(-.15, .15), 14.4 + i * .5, .3), .8 * k.rng.uniform(.8, 1.2), "@brown", "leafy" if i % 3 else "palm", .12, 10) for i in range(10)]
    # ---- letters on the front edge
    k.letters("SANTA VELA POLICE DEPARTMENT", .6, (XU + .24, -3.0, ZR - .3), 0, "Lamp_Inside", "@navy", .08, "din", spacing=1.08, width=16.5); k.letters("PROTECT  THE  COAST", .2, (XU + .02, 0, Z1 + .25), 0, "@navy", "@navy", .025, "din", spacing=1.3); k.tube([(XU + .02, Y0 - .3, Z1 + .47), (XU + .02, Y1 - .1, Z1 + .47)], .02, "Neon_Blue", 6)
    # ---- flag terrace on the left front with steps, blast bollards, planters
    k.prism([(12.0, -19.3), (13.8, -19.3), (13.8, -13.2), (12.0, -13.2)], 0, .54, CW, "Paving_Deco", bevel=.03); k.stairs(1.6, .18, .3, 2, (13.0, -12.6, 0), CW, -90) if False else [k.box((1.8, .32 * (2 - i), .18), (12.9, -13.2 + .16 * (2 - i), .09 + i * .18), CW, bevel=.01) for i in range(2)]
    for i, (y, c) in enumerate(((-14.5, "cl_stripe_3"), (-16.2, "blue"), (-17.9, "coral"))):
        h = 9.5 if i == 1 else 8.6; k.lathe([(.16, 0), (.15, .08), (.06, .12), (.055, .4), (.032, h), (0, h)], (12.9, y, .54), "Trim_Chrome", 12); k.lathe([(0, -.07), (.06, -.03), (.07, .02), (.04, .07), (0, .08)], (12.9, y, .54 + h + .07), "Trim_Brass", 12); m = 10; F0 = [(12.9 - .03 - .19 * j * .55, y - .05 - .17 * j + .0, .1 * sin(j * 1.1) * j / m) for j in range(m + 1)]; hh = 1.15; V = []
        for j, (x, yy, w_) in enumerate(F0): q = -.018 * j * j * .35; V += [(x + w_, yy, .54 + h - .15 - hh + q), (x + w_, yy, .54 + h - .15 + q)]
        fc = [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(m)]; k.add(V, fc + [f[::-1] for f in fc], "#" + c if c.startswith("cl") else "@" + c, smooth=True); [k.tube([(12.93, y, .8), (12.93, y, .54 + h - .1)], .004, "@light", 3)]
    [k.lathe([(.17, 0), (.17, .72), (.15, .8), (0, .82)], (13.5, y, 0), CW, 18) for y in (-9.6, -7.2, -4.8, 4.8, 7.2, 9.6)]; [k.box((1.0, 3.0, .5), (12.4, s * 8.0, .25), CW, bevel=.03) for s in (-1, 1)]; [k.plant((12.4 + k.rng.uniform(-.2, .2), s * 8.0 - 1.2 + i * .4, .28), .85 * k.rng.uniform(.8, 1.2), "@brown", "leafy" if i % 3 else "palm", .12, 10) for i in range(7) for s in (-1, 1)]; k.prop("bench_deco", (9.6, 6.6, .022), 0); k.prop("bench_deco", (9.6, -6.6, .022), 0); k.prop("trash_bin", (9.5, 4.3, .022)); k.prop("newspaper_box", (9.3, -4.4, .022))
    for y in (-16.6, -12.0): k.letters("PATROL" if y < -13 else "ONLY", .3, (XG + .02, y, 3.95), 0, "@navy", "@navy", .03, "din", spacing=1.2)
    # ---- roof
    zz = ZR - .05; RP = [(XB - .1, Y0 - .5), (XU + .15, Y0 - .5), (XU + .15, Y1 + .1), (XB - .1, Y1 + .1)]; k.flat_roof(RP, zz + .02, .45, .3, CW, cap=CW, outer=True); z = zz + .02
    [k.rtu((x, y, z), a, s_) for x, y, a, s_ in ((-7, -14, 0, (3.4, 2.0, 1.6)), (-7, -8, 0, (3.4, 2.0, 1.6)), (2, -13, 90, (2.6, 1.7, 1.3)))]; k.box((5.0, 6.0, 2.4), (-6, 4.0, z + 1.2), CC); k.box((5.4, 6.4, .18), (-6, 4.0, z + 2.45), CW, bevel=.02); k.mast((-6, 5.2, z + 2.54), 8.5, .9); [k.dish((-6 + .5 * cos(a), 5.2 + .5 * sin(a), z + 2.5 + h_), math.degrees(a), .5, 80) for a, h_ in ((0, 1.5), (2.2, 2.6))]; k.antenna((-8, 2.2, z + 2.5), 3.6, "whip"); k.antenna((-4.4, 1.8, z + 2.5), 3.0, "whip"); k.dish((-3.9, 6.4, z + 2.5), 200, .9)
    [k.vent((x, y, z), t, 1.2) for x, y, t in ((5, 6, "mushroom"), (7, -6, "mushroom"), (-11, 9, "hood"), (-11.4, -17, "stack"), (6, 10, "goose"))]; k.hatch((7.6, 1.8, z)); [k.skylight((4.4, y, z), 1.6, 3.0) for y in (-6.6, -1.8)]; k.solar((8.8, -17.6, z), 5)
    k.meters((XB, -9.8 + .4, 1.1), 180, 4, 3.6); [k.downpipe(XB, y, 0, Z1, 180, "Metal_Dark") for y in (12.6, -18.9)]; [k.ac_split((XB, y, 5.3), 180) for y in (-15.9, 1.0, 7.2)]; k.ladder(XB, -2.98, .3, ZR, 180); [k.bollard(XB - .5, y, .9) for y in (12.1, 7.3, 2.5)]; k.bin((XB - .5, 17.0 - .3, 0), 180, "blue"); k.bin((XB - .5, 15.9, 0), 180, "forest"); [k.cctv(p, a) for p, a in (((XG + .02, -LY - .4, 3.7), 0), ((XB, 1.6, 4.0), 180), ((XG + .02, LY + .3, 3.7), 0))]
    k.box((1.1, 2.6, 1.7), (XB - .75, -16.6 + 0, .87), "Metal_Grey", bevel=.03) ; [k.box((.02, 1.8, .03), (XB - 1.31, -16.6, .5 + i * .1), "@dark") for i in range(9)]
    k.light("rect", (10.2, 0, 4.2), 2200, "ffe6c2", 9, 80, (0, 0, -1), (1, 14)); k.light("spot", (13.2, 17.5, 1.0), 1800, "ffdcae", 16, 28, (-.1, 0, 1)) if False else k.light("point", (tx + 1.3, 17.5, 12.6), 900, "9fc4ff", 9)
    inside(k, LY)


def inside(k, LY):
    k.interior(-1.5, 8.4, -8.2, 8.2, 4.2, ev_day=8.7, name="lobby")
    x0, x1, zc = -1.6, XG - .3, 4.2; TK = "Wood_Teak"; k.floor(x0, XG + .02, -LY + .3, LY - .3, "Terrazzo_White", .024); k.quad((x0, LY - .3, zc), (x1, LY - .3, zc), (x1, -LY + .3, zc), (x0, -LY + .3, zc), CW)
    k.wall((x0, -LY + .2), (x0, LY - .2), 0, zc, .15, "Plaster_White"); k.wall((x1, -LY + .3), (x0, -LY + .3), 0, zc, .15, "Plaster_White", [(1.2, 2.3, 0, 2.4, k.o("door", glass="Glass_Office", leaf="@dark", frame="@dark")), (3.4, 6.6, 1.0, 2.4, k.o("win", glass="Glass_Office", frame="@dark", cols=3, sill=False))])
    k.wall((x0, LY - .3), (x1, LY - .3), 0, zc, .15, "Plaster_White", [(1.4, 3.4, 0, 2.6, "hole")])
    [k.box((x1 - x0, .1, .2), ((x0 + x1) / 2, y, zc - .1), TK) for y in np.arange(-LY + .7, LY - .4, .48)]                       # wooden slats under the ceiling
    [k.box((.02, 2 * LY - .7, .12), (x0 + .165, 0, .1), "@navy")]; [k.box((x1 - x0, .02, .12), ((x0 + x1) / 2, y, .1), "@navy") for y in (-LY + .32,)]
    # inlaid star in the floor and dark border
    [k.box((x1 - x0 - .8, .18, .008), ((x0 + x1) / 2, s * 7.5, .027), "@navy") for s in (-1, 1)]; k.lathe([(1.5, 0), (1.62, 0)][::-1], (5.6, 0, .031), "Trim_Brass", 48); k.add([(5.6 + b, a, .031) for a, b in star(1.4, 5, .42, 180 + 90)] + [(5.6, 0, .031)], [((i + 1) % 10, i, 10) for i in range(10)], "@navy")
    # reception: long desk with a lit wave, brass emblem wall
    k.box((.12, 7.2, 3.6), (x0 + .22, 0, 1.85), TK); [k.box((.03, .035, 3.6), (x0 + .295, y, 1.85), "@choco") for y in np.arange(-3.5, 3.6, .24)]; emblem(k, (x0 + .32, 0, 2.95), 0, .85, True); k.letters("SANTA VELA POLICE", .26, (x0 + .32, 0, 1.78), 0, "Lamp_Inside", "Trim_Brass", .03, "din", spacing=1.2)
    dx = 1.7; k.box((.75, 6.2, 1.05), (dx, 0, .55), CW, bevel=.02); k.box((.9, 6.4, .06), (dx + .03, 0, 1.11), "@dark", bevel=.012); k.box((.02, 6.0, .5), (dx + .385, 0, .62), "@navy"); k.tube([(dx + .4, -2.95 + i * .1, .62 + .1 * sin(i * .5)) for i in range(60)], .016, "Neon_Blue", 5); k.box((.03, 6.2, .06), (dx + .39, 0, .06), "Trim_Brass"); [k.box((.75, .9, 1.05), (dx - .75 - .4, s * 2.65, .55), CW, bevel=.02) for s in (-1, 1)] if False else [k.box((1.5, .7, 1.05), (dx - .8, s * 2.75, .55), CW, bevel=.02) for s in (-1, 1)]
    for y, n_ in ((-1.6, "s_desk"), (1.6, "s_cctv"), (.55, "s_city")): k.monitor((dx - .1, y, 1.14), 180, n_, .5); k.box((.14, .4, .018), (dx - .36, y, 1.15), "@black") if y != .55 else None
    [k.office_chair((dx - 1.05, y, .024), 0, "@navy") for y in (-1.5, 1.5)]; k.plant((dx, -2.7, 1.14), .5, "@ivory", "leafy", .1, 14); k.box((.12, .5, .16), (dx + .2, 2.4, 1.22), "@navy"); k.letters("INFORMATION", .055, (dx + .265, 2.4, 1.22), 0, "@ivory", None, .002, "din"); k.box((.24, .32, .05), (dx + .1, -.6, 1.165), "@paper", yaw=8); k.lathe([(.05, 0), (.05, .02), (.035, .05), (0, .055)], (dx + .22, -.25, 1.14), "Trim_Brass", 12)
    k.point("counter", dx + 1.0, 0, .024, 180); k.point("customer", dx + 1.0, 0, .024, 180); k.point("clerk", dx - .95, -.7, .024, 0); k.point("clerk_2", dx - .95, 1.5, .024, 0); k.point("door", XG + 1.2, 0, 0, 0)
    # waiting chairs left and right, queue screen, notice boards
    n = 1
    for y, a in ((-7.7, 90), (-4.9, -90 + 180)): pass
    for x in (3.9, 6.4): k.wait_row((x, -7.55, .024), 90, 4, "@blue"); 
    for x in (4.2,): k.wait_row((x + 1.0, -5.1, .024), -90, 4, "@blue"); k.wait_row((x + 1.0, -4.45, .024), 90, 4, "@blue")
    for x, y, a in [(3.9 + (j - 1.5) * .58, -7.5, 90) for j in range(4)] + [(6.4 + (j - 1.5) * .58, -7.5, 90) for j in range(4)] + [(5.2 + (j - 1.5) * .58, -4.4, 90) for j in range(4)]: k.point(f"seat_{n}", x, y, .47, a); n += 1
    yl = -LY + .3; yr = LY - .3 - .0
    with k.at((0, yl + .005, 0), 90): k.pic("n_invest", 1.5, .3, (.0, -(x1 - 1.75) + .0 - .0, 2.75), 0, thick=.02) if False else None
    k.pic("n_invest", 1.6, .32, (x1 - 1.75, yl + .02, 2.72), 90, thick=.02); k.pic("s_queue", 1.1, .69, (x0 + .17, -5.9, 2.75), 0, True, thick=.05); k.pic("corkboard", 1.9, 1.34, (x0 + .17, -5.9, 1.45)); [k.poster(p, (x, yl + .015, 1.8), 90, .62, "@dark") for p, x in (("po_police", .55), ("po_health", -.35))]
    # right side: barred gate to the cells, info wall, machines
    gx = x0 + 2.4; k.pic("n_hold", 1.9, .38, (gx, yr - .02, 2.95), -90, thick=.02); gy = yr + .08
    [k.tube([(gx - 1.0 + (i + .5) * 2.0 / 17, gy, .02), (gx - 1.0 + (i + .5) * 2.0 / 17, gy, 2.6)], .016, "@dark", 6) for i in range(17)]; [k.box((2.0, .05, .07), (gx, gy, z), "@dark") for z in (.12, 1.2, 2.52)]; k.box((.24, .1, .3), (gx + .35, gy - .03, 1.15), "@steel", bevel=.01); [k.box((.07, .08, 2.6), (gx + q, gy, 1.31), "@dark") for q in (-1.0, -.0, 1.0)]
    # cell corridor behind the gate
    cy0, cy1 = yr + .16, T0 - .1; cx0, cx1 = -1.9, 5.4; k.floor(cx0, cx1, cy0, cy1, "@grey", .022); k.quad((cx0, cy1, 3.0), (cx1, cy1, 3.0), (cx1, cy0, 3.0), (cx0, cy0, 3.0), CW); k.quad((cx0, cy0, 0), (cx0, cy1, 0), (cx0, cy1, 3), (cx0, cy0, 3), CC); k.quad((cx1, cy1, 0), (cx1, cy0, 0), (cx1, cy0, 3), (cx1, cy1, 3), CC); k.quad((cx0, cy1, 0), (cx1, cy1, 0), (cx1, cy1, 3), (cx0, cy1, 3), CC); k.quad((cx1, cy0, 2.6), (cx0, cy0, 2.6), (cx0, cy0, 3), (cx1, cy0, 3), CC); k.quad((gx + 1.0, cy0, 0), (cx1, cy0, 0), (cx1, cy0, 3), (gx + 1.0, cy0, 3), CC) if False else None
    ym = cy0 + 2.0; [k.tube([(x, ym, .02), (x, ym, 2.95)], .014, "@dark", 5) for x in np.arange(cx0 + .1, cx1, .125)]; [k.box((cx1 - cx0, .05, .06), ((cx0 + cx1) / 2, ym, z), "@dark") for z in (.1, 1.3, 2.4)]; k.box((.14, cy1 - ym, 3), (1.75, (cy1 + ym) / 2, 1.5), CC)
    for x in (-.2, 3.6): k.box((1.9, .7, .08), (x, cy1 - .4, .5), "@steel"); k.box((1.8, .6, .1), (x, cy1 - .4, .58), "@navy", bevel=.03); k.box((.4, .5, .1), (x - .65, cy1 - .4, .68), "@offwhite", bevel=.03)
    for x in (.9, 4.9): k.lathe([(.12, 0), (.17, .3), (.2, .4), (.15, .41), (.1, .3), (0, .25)], (x, cy1 - .3, .02), "@silver", 14)
    k.box((1.2, .3, .05), (1.0, cy0 + .9, 2.97), "Lamp_Inside"); k.light("point", (1.0, cy0 + 1.0, 2.6), 700, "dfe8ff", 6, night=False)
    [k.poster("po_wanted", (3.7 + i * .72, yr - .015, 1.85 + (i % 2) * .06), -90, .5) for i in range(3)]; k.pic("s_city", 1.7, 1.06, (6.9, yr - .03, 2.0), -90, True, thick=.05); k.prop("vending_soda", (7.75, -yl - .55 if False else 7.75, .024), -90); k.box((.36, .36, 1.05), (3.0, yr - .25, .55), "@white", bevel=.03); k.lathe([(.14, 0), (.15, .04), (.15, .32), (.1, .4), (.05, .42)][::1], (3.0, yr - .25, 1.08), "@water", 16)
    k.wait_row((5.6, 4.6 + .4, .024), 90 + 180, 4, "@blue") if False else None; k.clock((x0 + .16, 5.6, 3.1), 0, .28, "@dark"); k.pic("n_records", 1.4, .28, (x0 + .17, 5.6, 2.4)); k.box((.06, 1.5, 2.2), (x0 + .18, 5.6, 1.12), "@dark"); [k.box((.02, .7, 2.1), (x0 + .22, 5.6 + s * .36, 1.08), "Trim_Chrome") for s in (-1, 1)]; k.box((.03, .1, .16), (x0 + .17, 6.55, 1.15), "Trim_Chrome")
    for y, c in ((-4.0, "cl_stripe_3"), (4.05, "blue")): k.lathe([(.18, 0), (.17, .04), (.025, .06), (.02, 2.4), (0, 2.42)], (x0 + .55, y, .024), "Trim_Brass", 14); k.add([(x0 + .55 + q * .05, y + w_, z_) for w_, q in ((0, 0), (.12, 1), (.22, -1), (.33, .6)) for z_ in ((2.35 - w_ * .5), (1.1 + w_ * .4))], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (2, 3, 1, 0), (4, 5, 3, 2), (6, 7, 5, 4)], "#" + c if c.startswith("cl") else "@" + c, smooth=True)
    for x, y in ((7.6, -3.1), (7.6, 3.1)): k.plant((x, y, .024), 1.7, "@dark", "palm", .26, 22)
    [k.lathe([(.16, 0), (.15, .02), (.02, .04), (.02, .92), (.035, .95), (0, .97)], (3.5, y, .024), "Trim_Brass", 14) for y in (-1.8, 1.8)]; [k.cable((3.5, s * 1.8, .9), (3.5, s * 3.2, .9), .12, .016, "@navy") for s in (-1, 1)]; [k.lathe([(.16, 0), (.15, .02), (.02, .04), (.02, .92), (.035, .95), (0, .97)], (3.5, s * 3.2, .024), "Trim_Brass", 14) for s in (-1, 1)]
    for x in (1.2, 5.4):
        for y in (-5.6, 0, 5.6): k.panel_light(.35, 2.6, (x, y, zc - .21), light=1500, color="ffe9cc", radius=8)
    k.light("point", (x0 + 1.4, 0, 3.2), 900, "ffd6a0", 6, night=False)


VIEWS = std_views(40, 28, 14, .85) + [("in_a", (7.7, -2.6, 1.8), (-1.6, 2.4, 1.6), 17, "inside"), ("in_b", (.6, 6.6, 1.9), (7, -7, 1.2), 17, "inside"), ("in_cells", (4.6, 4.8, 1.7), (.6, 9, 1.3), 20, "inside"), ("gate", (20, 3.5, 1.7), (8, -1.0, 4.2), 22)]
