"""Fresco Market: 1960s supermarket, five thin concrete vaults over the pavement, glass front with arched lunettes, mint sign wall, loading dock at the back."""
from svc import *
XF, XK, XR, Y = 11.0, -6.4, -13.6, 19.6; VC = [-14.4 + i * 7.2 for i in range(5)]; HW = 3.6; ZV, RV = 3.85, 1.95; ZT = 7.25; MINT = "Stucco_Mint"; WH = "Stucco_White"
va = lambda t, d=0: (HW + d) * cos(t), 
def vault(y, d=0, n=18):
    """Outline of a flat arch: [(y, z)] from -y to +y."""
    R = (HW * HW + RV * RV) / (2 * RV); a = math.asin(HW / R); return [(y + (R + d) * sin(t), ZV + RV - R + (R + d) * cos(t)) for t in np.linspace(-a, a, n + 1)]


def lunette(k, y):
    P = vault(y, -.28); x = XF; k.add([(x, a, b) for a, b in P] + [(x, y, P[0][1])], [tuple(range(len(P)))[::-1]], "Glass_Store"); [k.box((.09, .06, z - P[0][1]), (x, a, (z + P[0][1]) / 2), "Trim_White") for a, z in P[3:-3:3]]; k.tube([(x, a, b) for a, b in P], .05, "Trim_White", 6); k.tube([(XF + .16, a, b) for a, b in vault(y, -.36)], .02, "Neon_Cyan", 5)


def build(k):
    k.dim = 0.17
    k.keep(Trim_Aluminium="Trim_Chrome", Lamp_Warm="Lamp_Inside", Glass_Clear="Glass_Store", Concrete_Smooth="Concrete_White", Terrazzo_White="Floor_Polished", Neon_White="Lamp_Inside", Neon_Red="Neon_Orange"); k.lean = True
    k.box((26.4, 39.4, .3), (-1.6, 0, -.135), "Concrete_Slab"); k.box((3.8, 38.4, .28), (13.2, 0, -.13), "Paving_Coral")
    # ---- vaults over the pavement: thin shells on V legs, folded beam at the back
    for y in VC:
        A, B = vault(y, .1), vault(y); n = len(A); x0, x1 = XF - .1, 15.6
        k.add([(x, a, b) for P in (A, B) for x in (x0, x1) for a, b in P], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(n + i, 3 * n + i, 3 * n + i + 1, n + i + 1) for i in range(n - 1)], "Concrete_White", smooth=True)
        k.tube([(x1 + .02, a, b) for a, b in vault(y, .05)], .055, MINT, 6); k.box((3.6, .08, .05), (13.2, y, ZV + RV - .06), "Trim_White"); k.box((2.8, .06, .03), (13.2, y, ZV + RV - .1), "Lamp_Inside"); lunette(k, y)
    for y in [VC[0] - HW] + [v + HW for v in VC]:
        k.box((4.7, .34, .22), (13.25, y, ZV - .0), "Concrete_White", bevel=.03)
        for s in (-1, 1): k.sweep([(-.09, -.07), (.09, -.07), (.09, .07), (-.09, .07)], [(14.4, y, .3), (14.4 + s * .75, y, ZV - .08)], "Concrete_White", up=(0, 1, 0))
        k.lathe([(.24, 0), (.24, .3), (.18, .36), (0, .36)], (14.4, y, 0), "Concrete_White", 16)
    # ---- glass front
    ops = []; u0 = Y
    for i, y in enumerate(VC):
        if i in (1, 3): ops += [(y - 3.3 + Y, y - 1.75 + Y, .35, 3.55, k.o("win", glass="Glass_Store", cols=1, sill=False)), (y - 1.6 + Y, y + 1.6 + Y, 0, 3.55, k.o("frame", transom=2.6)), (y + 1.75 + Y, y + 3.3 + Y, .35, 3.55, k.o("win", glass="Glass_Store", cols=1, sill=False))]
        else: ops.append((y - 3.3 + Y, y + 3.3 + Y, .55, 3.55, k.o("win", glass="Glass_Store", cols=4, sill=False)))
    k.wall((XF - .15 + .15, -Y), (XF, Y), 0, ZV + .0, .3, WH, ops)
    for y0, y1 in [(-Y, VC[0] - HW)] + [(VC[4] + HW, Y)]: k.wall((XF, y0), (XF, y1), ZV, ZT, .3, WH)
    P = [(-18.0, ZT)] + sum([vault(y, 0) for y in VC], []) + [(18.0, ZT)]; k.slab(P, XF - .3, XF, MINT, WH, False)
    for y in VC:                                                              # rim between shell and lunette, both sides
        A, B = vault(y, 0), vault(y, -.3); n = len(A); [k.add([(x, a, b) for a, b in A + B], [(i, i + 1, n + i + 1, n + i) if s < 0 else (n + i, n + i + 1, i + 1, i) for i in range(n - 1)], MINT if s > 0 else WH) for x, s in ((XF, 1), (XF - .3, -1))]
    k.plinth((XF, -Y), (XF, Y), .5, .04, "Tile_Teal", [(a - .02, b + .02) for a, b, c, *_ in ops if c == 0])
    k.letters("FRESCO", 1.05, (XF + .02, -6.4, 6.62), 0, "@crimson", "@ivory", .22, "wide", neon="Neon_Orange", tube=.022, spacing=1.05); k.letters("MARKET", 1.05, (XF + .02, 6.4, 6.62), 0, "@forest", "@ivory", .22, "wide", neon="Neon_Orange", tube=.022, spacing=1.05)
    k.cyl(.95, .3, (XF + .12, 0, 7.05), "@amber", 28, axis="x"); k.cyl(.8, .03, (XF + .28, 0, 7.05), "@orange", 28, axis="x"); [k.tube([(XF + .31, 0, 7.05), (XF + .31, .74 * cos(a), 7.05 + .74 * sin(a))], .022, "@ivory", 5) for a in np.linspace(0, 6.28, 9)[:-1]]; k.tube([(XF + .31, .88 * cos(a), 7.05 + .88 * sin(a)) for a in np.linspace(0, 6.28, 29)[:-1]], .025, "Neon_Orange", 6, True); k.slab([(.05, 7.9), (.5, 8.3), (.95, 8.35), (.75, 8.0), (.3, 7.85)], XF + .08, XF + .2, "@green")
    for y in [VC[0] - HW] + [v + HW for v in VC]: k.box((.16, .2, ZT - ZV - .3), (XF + .06, y, (ZT + ZV) / 2 + .15), "Concrete_White", bevel=.02)
    k.letters("DELIVERIES", .5, (XR - .01, 9.6, 5.9), 180, "@forest", "@forest", .03, "wide"); k.box((.03, 38.8, .55), (XR - .01, 0, 5.05), MINT); k.box((.035, 38.8, .08), (XR - .01, 0, 4.74), "@teal")
    # ---- main walls
    k.wall((XF, Y), (XR, Y), 0, ZT, .3, WH, [(19.8, 20.8, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_staff")), (21.6, 23.2, 1.4, 2.6, k.o("hung", blind=.4))])
    k.wall((XR, Y), (XR, -Y), 0, ZT, .3, WH, [(3.2, 6.6, 1.1, 4.4, k.o("roller", mat="Metal_Teal", open=.0)), (8.2, 11.6, 1.1, 4.4, k.o("roller", mat="Metal_Teal", open=.12)), (13.2, 14.2, 1.1, 3.2, k.o("steel", vent=True, sign="n_staff")), (18.0, 20.6, 3.4, 4.6, k.o("hung", blind=.3)), (22.0, 24.6, 3.4, 4.6, k.o("hung", ac=True)), (28.0, 29.0, 0, 2.15, k.o("steel", mat="Metal_Red")), (31.5, 34.5, 3.6, 4.8, k.o("louvre")), (35.4, 38.0, 3.6, 4.8, k.o("louvre"))])
    k.wall((XR, -Y), (XF, -Y), 0, ZT, .3, WH, [(3.0, 5.4, 3.4, 4.5, k.o("hung", blind=.5)), (6.6, 7.6, 0, 2.15, k.o("steel", mat="Metal_Teal"))]); k.quad((9.6, Y + .012, .75), (-4.6, Y + .012, .75), (-4.6, Y + .012, 7.05), (9.6, Y + .012, 7.05), "Svc_Mural_B"); k.uv[-1] = [(0, .12), (1, .12), (1, .87), (0, .87)]; [k.box((14.3, .05, .06), (2.5, Y + .02, z), "Trim_White") for z in (.72, 7.08)]
    for a, b in (((XF, Y), (XR, Y)), ((XR, -Y), (XF, -Y))): k.plinth(a, b, .6, .04, "Tile_Teal", [(19.75, 20.85)] if a[1] > 0 else [(6.55, 7.65)])
    for z in (3.2, 3.45): k.box((24.0, .04, .1), (-1.3, -Y - .015, z), MINT)
    k.letters("FRESCO", .9, (4.5, -Y - .02, 5.2), -90, "@crimson", "@crimson", .06, "wide"); [k.poster(p, (x, -Y - .02, 1.75), -90, 1.1, "Trim_Chrome") for p, x in (("po_music", 8.6), ("po_car", 6.9), ("po_movie", 5.2))]; [k.goose((x, -Y, 3.0), -90, .5, "Metal_Dark") for x in (8.6, 6.9, 5.2)]
    RP = [(XR, -Y), (XF, -Y), (XF, Y), (XR, Y)]; k.flat_roof(RP, ZT - .75, .75, .3, WH, cap="Concrete_White")
    # ---- roof
    zz = ZT - .75; [k.rtu((x, y, zz), a, (2.8, 1.8, 1.4)) for x, y, a in ((-3, -11, 0), (-3, 0, 0), (-3, 11, 0), (5.5, 6, 0))]; [k.skylight((6.5, y, zz), 1.4, 3.0) for y in (-13.5, -8.5, -3.5)]; k.hatch((-11.0, 3, zz)); [k.vent((x, y, zz), t, 1.2) for x, y, t in ((-9.5, -14, "hood"), (-9.5, -11.8, "hood"), (-8, 15, "turbine"), (-11, 15, "turbine"), (2, -16.6, "goose"), (8.6, 13.4, "mushroom"), (-7, 6, "stack"))]; k.dish((-12, 12.5, zz), 160, .7); k.antenna((-12.6, 16.5, zz), 4.5, "whip")
    for i in range(3): k.box((1.5, 3.0, 1.1), (-9.6, 5.5 - i * 3.5 + 4.0 - 9, zz + .75), "Metal_Grey", bevel=.02); [k.cyl(.36, .06, (-9.6 , 5.5 - i * 3.5 - 5.0 + q, zz + 1.3), "@dark", 18) for q in (-.8, .8)]; [k.cyl(.3, .01, (-9.6, 5.5 - i * 3.5 - 5.0 + q, zz + 1.362), "@black", 16) for q in (-.8, .8)]
    k.solar((2.2, 12.8 - .0, zz), 5); k.tube([(-8.7, -3.0, zz + .3), (-6, -3.0, zz + .3), (-6, 14, zz + .3), (-4.3, 14, zz + .3)], .06, "@light", 7)
    # ---- loading dock
    k.box((1.75, 13.4, 1.1), (XR - .86, 10.9, .54), "Concrete_Slab"); k.box((.06, 13.4, .18), (XR - 1.72, 10.9, 1.0), "@hazard"); [k.box((.16, .3, .5), (XR - 1.76, Y - 4.9 + d, .72), "@black") for c in (0, -5) for d in (-1.4 + c, 1.4 + c)]
    k.stairs(1.0, .183, .28, 6, (XR - .9, 2.5, 0), "Concrete_Slab", 90); k.railing([(XR - 1.6, 2.6, 0.1), (XR - 1.6, 4.2, 1.1), (XR - 1.6, 5.5, 1.1)], .95, "Metal_Yellow", "horizontal"); k.box((1.9, 9.6, .12), (XR - .9, Y - 7.4, 4.75), "Metal_Grey"); [k.tube([(XR, y, 5.7), (XR - 1.7, y, 4.82)], .025, "Metal_Dark", 6) for y in (Y - 3, Y - 7.4, Y - 11.8)]; [k.tube_light(1.4, (XR - .9, Y - 4.9 + c, 4.69), 0) for c in (0, -5)]
    k.pallet((XR - .85, 13.2 - .0, 1.1), 90, "boxes", .8); k.pallet((XR - .85, 6.0, 1.1), 0, "wrapped", 1.2) if False else None; [k.crate((XR - .4, 17.2 - .0, 1.1 + i * .31), 90, (.4, .6, .3), "@" + c) for i, c in enumerate(("blue", "red", "blue", "green"))]
    k.box((1.5, 3.2, 1.6), (XR - .8, -4.6 + .5, .85), "Metal_Green", bevel=.03); [k.box((.06, .08, 1.5), (XR - 1.56, -5.5 + i * .7, .85), "Metal_Green") for i in range(5)]; k.box((1.3, 1.2, .9), (XR - .75, -1.7, .5), "Metal_Yellow", bevel=.03); k.pic("n_danger", .3, .36, (XR - 1.41, -1.7, .6), 180)
    k.meters((XR, -10.4, 1.1), 180, 3, 3.8); [k.downpipe(XR, y, 0, zz, 180) for y in (18.9, .9, -18.9)]; k.gasmeter((XR, -16.2, 0), 180); [k.ac_split((XR, y, 2.4), 180) for y in (-13.0, -14.2)]; k.ladder(XR, -7.4 + .6, .3, ZT - .2, 180); k.bin((XR - .45, -11.9, 0), 180, "blue"); k.bin((XR - .45, -12.6, 0), 177, "forest"); k.cctv((XR, 1.6, 4.9), 180)
    # ---- in front: trolleys, ice, gas bottles, plants, vending
    with k.at((13.1, 0, 0), 90): [k.tube([(-2.0, s * .42, .02), (-2.0, s * .42, .9), (2.0, s * .42, .9), (2.0, s * .42, .02)], .025, "@red", 7) for s in (-1, 1)]
    k.cart((13.1, 1.5, .012), 90, 7); k.cart((12.2, 3.9, .012), 160, 1); k.cart((9.4, 10.7, .024), 180 + 14, 1) if False else None
    k.box((.75, 1.7, 1.5), (XF + .5, -11.6 - 1.4 - .6, .78), "@white", bevel=.02); k.letters("ICE", .5, (XF + .88, -13.6, 1.1), 0, "@blue", None, .01, "wide"); [k.box((.02, .75, .55), (XF + .88, -13.6 + s * .4, .45), "@water") for s in (-1, 1)]; k.prop("vending_soda", (XF + .55, -16.2, .012)); k.prop("vending_snack", (XF + .55, -17.3, .012)); k.prop("atm", (XF + .5, 16.9, .012))
    k.gondola((XF + .12, 13.7, .3), 0, 3.4, (["lab_1", "bag_5", "det_1", "pack_3"], []), 2, .8, .6, False, "@wood", strip=False) if False else None
    for i, y in enumerate((-1.6, -2.7)): k.island((XF + 1.1, y - .2 + .0, .012), 0, 1.0, 1.0, [["orange_f", "carrot"], ["lemon"], ["apple", "crimson"], ["apple_g", "lime"]], .5) if False else None
    k.island((XF + .85, .2, .012), 0, 4.6, 1.15, [["orange_f", "carrot"], ["lemon", "amber"], ["apple", "crimson"], ["melon", "green"], ["apple_g", "lime"], ["plum"]], .55); k.pic("promo_1", 1.0, .67, (XF + .87, .2, 1.45), 0, False, 0, "promo_1", .02); [k.plant((XF + .5 + (i % 2) * .5, 11.8 + i * .42, .012), .8 * k.rng.uniform(.8, 1.2), "@brick", "leafy" if i % 3 else "palm", .15, 12) for i in range(9)]
    [k.bollard(15.2, y, .9) for y in (-9.0, -5.4, 5.4, 9.0)]; [k.flat("mat", 2.8, 1.5, (XF + .9, y, .016)) for y in (VC[1], VC[3])]; [k.pic(p, 1.5, 1.0, (XF - .1, y, 2.6)) for p, y in (("promo_3", -15.6), ("promo_4", -13.2), ("promo_2", 13.4), ("promo_1", 15.6))]; k.pic("n_hours", .5, .62, (XF + .02, VC[3] - 1.68 + .0, 1.75)) if False else k.pic("n_hours", .4, .5, (XF - .1, VC[1] + 2.4, 1.7))
    k.pic("n_open_neon", .9, .42, (XF - .12, VC[3] + 2.5, 2.7), 0, True)
    for y in VC[1::2]: k.light("point", (13.0, y, 4.6), 1500, "ffe2b4", 9)
    k.light("point", (13.0, 0, 4.6), 1200, "ffe2b4", 9)
    inside(k)


def inside(k):
    WH = "Plaster_White"; k.interior(-6.2, 10.6, -19.2, 19.2, 5.7, ev_day=9.0, name="hall")
    x0, x1, yy, zc = XK, XF - .3, Y - .3, 5.75; k.floor(x0, XF + .02, -yy, yy, "Terrazzo_White", .024); k.ceiling(x0, x1, -yy, yy, zc, WH); k.wall((x0, -yy), (x0, yy), 0, zc, .12, WH, [(16.4, 18.6, 0, 2.5, "hole")]) if False else k.iwall((x0 + .12, yy), (x0 + .12, -yy), 0, zc, WH, inner=WH) if False else k.wall((x0, -yy), (x0, yy), 0, zc, .12, WH)
    for x in (-3.0, 1.0, 5.0, 9.0): k.box((.12, 2 * yy, .3), (x, 0, zc - .15), "Trim_White")
    k.spiral([(-1.0, -yy + .4, 5.15), (-1.0, yy - .4, 5.15)], .3); [k.box((.02, 2.2, .3), (x0 + .13, y, 3.4), "@teal") for y in ()]
    for y in (-15.5, -9.5, -.9, 2.1, 5.1, 8.1, 11.1, 15.2): [k.tube_light(3.2, (x, y, 4.5), 90, zc - 4.5, light=0) for x in (-3.4, .2, 3.8, 7.6)]
    for x in (-2.6, 2.6, 7.8): [k.light("rect", (x, y, 4.35), 3600, "fff0da", 11, 80, (0, 0, -1), (6, .3), night=False) for y in (-14.5, -4.0, 5.1, 14.0)]
    # coloured band with department names
    k.box((.03, 2 * yy, .8), (x0 + .14, 0, 4.0), "@forest"); [k.letters(t, .42, (x0 + .16, y, 4.0), 0, "@ivory", None, .03, "wide") for t, y in (("FISH + MEAT", -13.3), ("DAIRY", -1.0), ("COLD DRINKS", 9.0))]; [k.box((x1 - x0, .03, .8), (2.2, s * (yy - .02), 4.0), "@crimson" if s < 0 else "@forest") for s in (-1, 1)]; k.letters("BAKERY", .42, (4.0, -yy + .04, 4.0), 90, "@ivory", None, .03, "wide"); k.letters("FROZEN", .42, (0, yy - .04, 4.0), -90, "@ivory", None, .03, "wide")
    # shelves: aisles run from the back to the tills
    G = [["cereal_1", "cereal_2", "cereal_3", "cereal_4", "pack_6"], ["bag_1", "bag_2", "bag_3", "bag_4", "bag_5"], ["pack_1", "pack_3", "pack_7", "pack_4", "can_5", "cereal_4"], ["can_5", "can_6", "can_7", "can_8", "can_10", "pack_2", "pack_5", "pack_7", "pack_4"], ["can_1", "can_2", "can_3", "can_4", "lab_2", "lab_1", "carton_2", "carton_3"], ["lab_5", "can_9", "lab_6", "bag_4", "lab_3", "bag_1", "carton_4"], ["det_1", "det_2", "det_3", "pack_8", "pack_9"], ["det_2", "pack_9", "pack_8", "det_1"], ["pack_10", "pack_6", "pack_2", "cereal_4"], ["pack_5", "pack_1", "pack_7", "lab_4"]]
    for i in range(5):
        y = -.4 + i * 3.0; k.gondola((-.1, y, .024), 90, 7.4, (G[2 * i], G[2 * i + 1]), 4, 1.75, .42, True, "@offwhite", ["promo"] if False else None)
        k.rail_sign(f"aisle_{i + 1}", (3.4, y + 1.5, 4.4 - .9), 0, 1.3, .5, .15) if i < 5 else None; k.point(f"aisle_{i + 1}", -.1, y + 1.5, .024, 90)
        with k.at((3.65, y, .024)): k.gondola((0, 0, 0), 0, .85, ([G[(2 * i + 3) % 10][0], G[(2 * i + 5) % 10][1]], []), 4, 1.5, .36, False, "@offwhite")
    # fridges: back wall and right wall, freezer chests
    k.fridge((x0 + .13, 6.2, .024), 0, 14); k.fridge((x0 + .13, -3.1, .024), 0, 6, cells=["carton_1", "carton_2", "carton_3", "carton_4", "lab_1"]); k.fridge((3.0, yy - .01, .024), -90, 10, cells=["pack_5", "pack_6", "bag_3", "carton_3", "pack_2"]); k.point("fridge", x0 + 1.7, 6.2, .024, 180)
    for x in (-3.3, .1):
        with k.at((x, 15.4, .024), 90): k.box((1.0, 3.2, .75), (0, 0, .39), "@white", bevel=.03); k.box((1.04, 3.24, .1), (0, 0, .12), "@teal"); k.box((.86, 3.0, .01), (0, 0, .6), "@water"); k.quad((-.42, -1.5, .775), (.42, -1.5, .775), (.42, 1.5, .775), (-.42, 1.5, .775), "Glass_Store"); [k.box((1.02, .04, .05), (0, y, .77), "@dark") for y in (-1.58, -.5, .5, 1.58)]; [k.flat(k.rng.choice(["pack_5", "pack_6", "pack_10", "bag_3"]), .2, .28, (-.28 + (i % 3) * .28, -1.35 + (i // 3) * .3, .68 + k.rng.random() * .03), k.rng.uniform(-14, 14)) for i in range(30)]
    # fish and meat counter with ice
    with k.at((x0 + 1.9, -13.4, .024)):
        k.box((.9, 7.4, .85), (0, 0, .44), "Tile_White"); k.box((.95, 7.45, .05), (0, 0, .88), "Trim_Chrome"); k.box((.75, 7.2, .08), (.02, 0, .93), "@white"); k.add([(.47, -3.7, .9), (.47, 3.7, .9), (.3, 3.7, 1.42), (.3, -3.7, 1.42)], [(0, 1, 2, 3)], "Glass_Store"); k.box((.45, 7.45, .03), (.1, 0, 1.43), "Trim_Chrome"); [k.box((.02, .02, .52), (.0, y, 1.16), "Trim_Chrome") for y in (-3.6, -1.2, 1.2, 3.6)]
        for i in range(22): y = -3.4 + i * .32; (k.lathe([(0, -.17), (.035, -.1), (.05, 0), (.03, .1), (.006, .14), (.04, .19)], (0, 0, 0), "@silver", 6) if False else k.add([(-.2, y - .02, .985), (.12, y - .06, .985), (.24, y, .985), (.12, y + .06, .985), (0, y, 1.04)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "@" + ("steel", "coral", "silver")[i % 3])) if i < 11 else k.box((.3, .2, .05), (0, y, .995), "@" + ("tomato", "crimson", "rose")[i % 3], bevel=.02)
    k.wall((x0 + .12, -yy), (x0 + .12, -9.4), 0, 3.3, .02, "Tile_White"); k.point("clerk_fish", x0 + .9, -13.4, .024, 0); k.pic("promo_3", .9, .6, (x0 + .15, -11.0, 2.4)); k.pic("menu_bakery", 1.5, 1.0, (4.0, -yy + .03, 2.85), 90, True)
    # bakery on the left wall
    with k.at((4.0, -yy + .35, .024), 90):
        for i in range(3): k.box((.45, 4.6, .03), (.0, 0, 1.0 + i * .42), "@wood"); [k.lathe([(0, -.09 * 1), (.05, -.07), (.06, 0), (.05, .07), (0, .09)], (.02, -2.1 + j * .28, 1.07 + i * .42), "@" + k.rng.choice(["bread", "crust", "wood"]), 7) if j % 5 else None for j in range(16)]
        k.box((.06, 4.7, 1.4), (-.25, 0, 1.4), "@brown"); k.box((.75, 5.0, .95), (1.75, 0, .48), "@wood", bevel=.01); k.box((.8, 5.1, .05), (1.75, 0, .97), "@ivory"); k.quad((2.1, -2.4, 1.0), (2.1, .6, 1.0), (1.95, .6, 1.42), (1.95, -2.4, 1.42), "Glass_Store"); k.box((.55, 3.0, .025), (1.7, -.9, 1.42), "Trim_Chrome"); [k.lathe([(.12, 0), (.13, .05), (.06, .09), (0, .1)], (1.72, -2.1 + i * .33, 1.0), "@" + ("crust", "pink", "butter", "choco")[i % 4], 10) for i in range(8)]; k.box((.4, .5, .45), (1.7, 1.8, 1.23), "Trim_Chrome", bevel=.03); [k.cyl(.035, .09, (1.6 + (i % 2) * .09, 1.2 + (i // 2) * .09, 1.0), "@white", 7) for i in range(6)]
        [k.pendant((1.75, y, 5.4), 3.0, .22, "@amber") for y in (-1.8, 0, 1.8)]
    k.light("point", (4.0, -17.0, 2.6), 900, "ffc987", 6, night=False)
    # produce hall behind the entrance
    F = [["orange_f", "carrot"], ["lemon", "yellow"], ["apple", "crimson"], ["apple_g", "lime"], ["plum", "purple"], ["tomato", "red"], ["melon", "forest"], ["carrot", "orange"], ["lettuce", "leaf"], ["butter", "lemon"]]
    for i, (x, y) in enumerate(((6.4, -12.9), (3.4, -10.9), (.2, -12.9), (.2, -8.6), (3.4, -6.6))): k.island((x, y, .024), 90 if i in (0,) else 0, 2.5, 1.25, F[i:] + F[:i], .68, "@wood")
    k.pic("promo_1", .9, .6, (3.4, -10.9, 1.55), 0, False, 0, "promo_1", .02); k.pic("promo_4", .9, .6, (.2, -8.6, 1.55), 0, False, 0, "promo_4", .02); [k.pallet((-2.4, y, .024), 0, "sacks", .5) for y in (-7.0,)]
    # tills
    for i in range(4): y = .6 + i * 2.7 + .3; k.till((7.2, y, .024), 0, i + 1); k.point(f"clerk_{i + 1}", 7.45, y + .8, .024, -90); k.point(f"customer_{i + 1}", 7.3, y - .75, .024, 90)
    k.point("counter", 7.3, .15, .024, 90); k.point("clerk", 7.45, 1.7, .024, -90); k.point("customer", 7.3, .15, .024, 90); k.point("door", XF + 1.4, VC[1], 0, 0); k.point("exit", XF + 1.4, VC[3], 0, 0)
    for y in (VC[1], VC[3]): [k.box((.5, .06, 1.35), (XF - .75, y + s * 1.75, .7), "@light", bevel=.02) for s in (-1, 1)]
    k.box((.5, .5, .55), (9.8, -4.2, .3), "@red", taper=1.1); [k.box((.42, .3, .2), (9.8, -4.2, .55 + i * .06), "@" + ("red", "crimson")[i % 2], taper=1.08) for i in range(5)]; k.pic("corkboard", 1.6, 1.1, (XF - .32, 17.4 + .4, 1.7), 180); k.gondola((XF - .32, 11.3 + .6, .024), 180, 1.8, (["mag_1", "mag_2", "mag_3", "mag_4", "mag_5", "mag_6"], []), 3, 1.3, .3, False, "@offwhite", strip=False); k.plant((9.6, -17.8, .024), 1.7, "@offwhite", "palm", .26, 20)


VIEWS = std_views(40, 30, 8, .8) + [("in_a", (9.8, -15.8, 2.4), (-2, 3, 1.4), 18, "inside"), ("in_tills", (10.0, 12.6, 2.2), (2.0, 2.0, 1.2), 18, "inside"), ("in_aisle", (3.3, 1.1, 1.7), (-6, 1.1, 1.4), 20, "inside")]
