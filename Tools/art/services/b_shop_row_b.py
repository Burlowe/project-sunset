"""Fifties strip mall: folded zigzag canopy on slanted steel legs along three wide shop fronts between stone piers: laundry with bubbles, pizza place with a slice sign, phone shop with a cloud."""
from svc import *
X, XB, Y = 4.7, -6.6, 14.8; H = 4.4; NF = 10; FW = 2 * Y / NF; UN = ((-14.5, -5.2), (-4.8, 4.8), (5.2, 14.5)); XR = -.6


def build(k):
    k.keep(Concrete_White="Stucco_White", Plaster_White="Stucco_White", Neon_White="Lamp_Inside", Lamp_Warm="Lamp_Inside", Glass_Clear="Glass_Store", Marble_White="@ivory", Neon_Red="Neon_Pink", Metal_Brushed="Trim_Chrome", Brick_Red="Brick_Red")
    k.box((13.6, 29.8, .3), (0, 0, -.135), "Concrete_Slab"); k.floor(X, 6.8, -Y, Y, "Tiles_Luna", .022)
    # ---- fronts
    fr = lambda c, n, **q: k.o("win", glass="Glass_Store", frame=c, cols=n, sill=False, **q); ops = [(.9, 5.6, .35, 3.0, fr("@white", 3)), (6.0, 7.9, 0, 3.0, k.o("door", panels=2, frame="@white", leaf="@blue")), (8.15, 9.35, .35, 3.0, fr("@white", 1)),
        (10.5, 13.6, .75, 3.0, fr("@forest", 2)), (13.95, 15.9, 0, 3.0, k.o("door", panels=2, frame="@forest", leaf="@crimson")), (16.2, 19.3, .75, 3.0, fr("@forest", 2)), (20.6, 23.6, .1, 3.1, fr("@black", 2)), (23.8, 25.8, 0, 3.1, k.o("door", panels=2, frame="@black", leaf="@silver")), (26.0, 29.0, .1, 3.1, fr("@black", 2))]
    k.wall((X, -Y), (X, Y), 0, H, .3, "Stucco_White", ops); pl = lambda a, b, h, m, g=(): k.plinth((X, a), (X, b), h, .05, m, g); pl(-14.4, -5.3, .35, "Tile_Teal", [(5.55, 7.55)]); pl(-4.7, 4.7, .75, "Brick_Red", [(3.8, 5.85)])
    for y in (-14.75, -5.0, 5.0, 14.75): k.box((.62, .52 if abs(y) < 10 else .5, H + .1), (X + .12, y * (1 if abs(y) < 10 else .985), H / 2), "Stone_Honey", bevel=.03); [k.box((.02, .5, .015), (X + .435, y * (1 if abs(y) < 10 else .985), z), "@brown") for z in np.arange(.4, H, .45)]
    # ---- zigzag canopy
    x0, x1 = X - .1, 7.95; lo, hi, t = 3.32, 4.15, .09; P = []
    for i in range(NF): a = -Y + FW * i; P += [(a, lo), (a + FW / 2, hi)]
    P.append((Y, lo)); n = len(P); rise = .25; V = [(x, y, z + dz + (rise if x > X + 1 else 0)) for x in (x0, x1) for dz in (0, t) for y, z in P]
    k.add(V, [(i, i + 1, 2 * n + i + 1, 2 * n + i) for i in range(n - 1)] + [(n + i, 3 * n + i, 3 * n + i + 1, n + i + 1) for i in range(n - 1)], "Stucco_White"); k.add(V, [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)], "@coral"); k.tube([(x1 + .015, y, z + rise + t / 2) for y, z in P], .02, "Neon_Pink", 5); k.quad((x0, -Y, lo), (x1, -Y, lo + rise), (x1, -Y, lo + rise + t), (x0, -Y, lo + t), "@coral"); k.quad((x1, Y, lo + rise), (x0, Y, lo), (x0, Y, lo + t), (x1, Y, lo + rise + t), "@coral")
    for i in range(NF + 1):
        y = max(-Y + .12, min(Y - .12, -Y + FW * i)); k.tube([(7.35, y, .02), (7.72, y, lo + rise - .02)], .05, "@teal", 9); k.cyl(.12, .04, (7.35, y, .02), "@soot", 12)
        if i < NF: k.lathe([(0, -.1), (.075, -.07), (.09, 0), (.06, .07), (0, .09)], (6.4, -Y + FW * (i + .5), hi - .1), "Lamp_Inside", 12); k.tube([(6.4, -Y + FW * (i + .5), hi), (6.4, -Y + FW * (i + .5), hi + .2)], .008, "@soot", 4)
    # ---- parapet with three signs
    k.wall((X - .35, -Y), (X - .35, Y), H, 5.6, .25, "Stucco_White"); k.coping([(X - .62, -Y), (X - .33, -Y), (X - .33, Y), (X - .62, Y)], 5.6, .13, "@coral", .04, .09)
    sx = X - .3
    k.box((.16, 7.6, 1.25), (sx + .08, -9.85, 5.75), "@blue", bevel=.06); k.letters("BUBBLES", .72, (sx + .17, -9.3, 5.88), 0, "Lamp_Inside", "@navy", .09, "wide", width=5.2); k.letters("coin laundry  open late", .2, (sx + .17, -9.3, 5.33), 0, "@ivory", None, .01, "bold")
    for y, z, r in ((-13.0, 5.9, .5), (-12.35, 6.5, .3), (-13.5, 6.65, .2), (-12.9, 7.0, .14), (-6.6, 6.55, .22), (-6.2, 6.95, .13)): k.cyl(r, .1, (sx + .16, y, z), "@aqua" if r > .25 else "@sky", 26, axis="x"); k.tube([(sx + .23, y + r * .92 * cos(a), z + r * .92 * sin(a)) for a in np.linspace(0, 2 * pi, 22, endpoint=False)], .016, "Neon_Cyan", 5, True); k.tube([(sx + .225, y + r * .6 * cos(a), z + r * .6 * sin(a)) for a in np.linspace(1.9, 2.8, 5)], .02, "@white", 5)
    # pizza: big slice, script name
    k.slab([(-4.45, 7.15), (-1.95, 7.35), (-3.0, 4.75)], sx, sx + .2, "@yellow", "@amber", "@amber"); k.tube([(sx + .12, -4.5, 7.18), (sx + .12, -3.2, 7.42), (sx + .12, -1.9, 7.38)], .17, "@crust", 10); [k.cyl(.2, .05, (sx + .21, y, z), "@crimson", 18, axis="x") for y, z in ((-3.6, 6.75), (-2.7, 6.65), (-3.15, 6.0), (-3.0, 5.4))]; k.tube([(sx + .24, y, z) for y, z in ((-4.4, 7.05), (-2.05, 7.24), (-3.0, 4.85))], .02, "Neon_Orange", 5, True); [k.cyl(.05, .03, (sx + .21, y, z), "@green", 8, axis="x") for y, z in ((-3.95, 6.95), (-2.35, 7.0), (-3.35, 6.35), (-2.75, 6.1))]
    k.box((.14, 5.9, 1.2), (sx + .07, 1.55, 5.75), "@forest", bevel=.05); k.letters("Nonna", .85, (sx + .15, -.1, 5.8), 0, "@ivory", "@crimson", .07, "script", neon="Neon_Orange", tube=.015, width=2.3); k.letters("PIZZA", .62, (sx + .15, 2.85, 5.76), 0, "Lamp_Inside", "@crimson", .09, "poster", spacing=1.1)
    # phones: cloud
    C_ = []; [C_.extend([(y + r * cos(a), z + r * sin(a)) for a in np.linspace(math.radians(a0), math.radians(a1), 10)]) for y, z, r, a0, a1 in ((8.0, 5.65, .5, 270, 60), (7.25, 6.1, .6, 30, 150), (6.4, 5.75, .55, 110, 200), (6.1, 5.5, .35, 170, 270))] if False else None
    CL = [(5.6, 5.2)] + [(8.35 + .5 * cos(a), 5.7 + .5 * sin(a)) for a in np.linspace(-pi / 2, pi / 3, 9)] + [(7.45 + .72 * cos(a), 6.05 + .72 * sin(a)) for a in np.linspace(pi * .16, pi * .86, 9)] + [(6.45 + .5 * cos(a), 6.0 + .5 * sin(a)) for a in np.linspace(pi * .35, pi, 8)] + [(5.75 + .42 * cos(a), 5.62 + .42 * sin(a)) for a in np.linspace(pi * .6, pi * 1.5, 8)]; k.slab(CL, sx, sx + .16, "@white", "@light", "@light"); k.tube([(sx + .19, a, b) for a, b in inset(CL, .06)], .017, "Neon_Cyan", 5, True)
    k.letters("NUBE", 1.0, (sx + .02, 11.2, 6.1), 0, "Lamp_Inside", "@purple", .14, "heavy", spacing=1.08, width=4.3, back=True); k.letters("mobile", .5, (sx + .17, 7.0, 5.75), 0, "@purple", None, .02, "heavy"); k.box((.1, 5.0, .06), (sx + .06, 11.2, 5.5), "@purple")
    # ---- walls round the back
    side = lambda s: [(2.0, 3.4, 1.5, 2.6, k.o("hung", bars="Metal_White")), (6.6, 8.0, 1.5, 2.6, k.o("hung", bars="Metal_White", ac=s > 0))]
    k.wall((X, Y), (XB, Y), 0, H + .5, .28, "Brick_White", side(1)); k.wall((XB, Y), (XB, -Y), 0, H + .5, .28, "Brick_White", [(2.0, 3.0, 0, 2.15, k.o("steel", mat="Metal_Blue", sign="n_staff")), (4.6, 6.0, 1.5, 2.6, k.o("hung", bars="Metal_White")), (11.2, 12.2, 0, 2.15, k.o("steel", mat="Metal_Red", vent=True)), (13.6, 15.4, 1.4, 2.4, k.o("louvre")), (17.6, 18.6, 0, 2.15, k.o("steel", mat="Metal_Green", win=True)), (22.0, 23.0, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_staff")), (25.0, 26.4, 1.5, 2.6, k.o("hung", bars="Metal_White", ac=True))]); k.wall((XB, -Y), (X, -Y), 0, H + .5, .28, "Brick_White", side(-1)); [k.plinth(a, b, .4, .04, "Concrete_Slab", g) for a, b, g in (((X, Y), (XB, Y), []), ((XB, Y), (XB, -Y), [(1.95, 3.05), (11.15, 12.25), (17.55, 18.65), (21.95, 23.05)]), ((XB, -Y), (X, -Y), []))]
    [k.box((X - XB - .3, .04, .3), ((X + XB) / 2 - .1, s * (Y + .015), 3.9), "@coral") for s in (-1, 1)]; k.box((.04, 2 * Y, .3), (XB - .015, 0, 3.9), "@coral"); k.poster("po_surf", (1.2, Y + .012, 2.0), 90, 1.1, "@white"); k.poster("po_pizza", (2.6 - .2, -Y - .012, 2.0), -90, 1.1, "@white")
    z = H; k.flat_roof([(XB, -Y), (X - .3, -Y), (X - .3, Y), (XB, Y)], z, .5, .26, "Brick_White", cap="@coral"); [k.rtu((-3.4, y, z), a, (2.1, 1.5, 1.15)) for y, a in ((-10.6, 0), (9.8, 0))]; [k.vent((x, y, z), t, s) for x, y, t, s in ((-3.0, .4, "hood", 1.4), (-1.0, -2.4, "stack", 1.2), (-5.4, -13, "goose", 1), (1.6, 12.6, "mushroom", 1.1), (1.8, -6.4, "turbine", 1.2), (-5.4, 3.6, "pipe", 1), (.6, 5.8, "pipe", 1))]; k.hatch((-5.2, -4.4, z)); k.dish((-5.8, 13.6, z), 200, .4); k.duct([(-3.0, .4, z + .5), (-3.0, .4 + 1.6, z + .5), (-5.9, 2.0, z + .5), (-5.9, 2.0, z - .4)], .45, .4) if False else k.duct([(XB - .24, .9 - .6, 2.6), (XB - .24, .3, 6.2)], .46, .4); k.box((.42, .5, .5), (XB - .22, .3, 2.4), "Metal_Grey"); [k.tube([(-1.6, y, z + .25), (-1.6, y + 4.5, z + .25)], .05, "@light", 6) for y in (-9,)]
    for y, w, t, c, f in ((-9.75, 4.6, "BUBBLES", "blue", "wide"), (-1.27, 2.4, "Nonna PIZZA", "forest", "bold"), (9.7 - 3.2, 3.0, "NUBE mobile", "purple", "heavy")): k.box((.05, w, .66), (XB - .02, y, 3.33), "@" + c, bevel=.012); k.letters(t, .34, (XB - .047, y, 3.33), 180, "@ivory", None, .008, f, width=w - .5)
    pass
    k.meters((XB, 9.9 - .4, 1.0), 180, 3, 2.6); k.gasmeter((XB, -4.2 + 6.2, 0), 180); [k.downpipe(XB, y, 0, z, 180) for y in (14.4, -.7 - 2.0, -14.4)]; k.bin((XB - .5, 5.1, 0), 180, "forest"); k.bin((XB - .5, 5.8, 0), 183, "grey"); k.bin((XB - .5, -9.6, 0), 178, "blue"); [k.ac_split((XB, y, 2.7), 180) for y in (3.4, -5.6, -13.4)]; [k.crate((XB - .4, -4.45 - (i // 3) * .7, (i % 3) * .31), 90, (.45, .6, .3), "@" + c) for i, c in enumerate(("red", "red", "green", "blue"))]; [k.lathe([(.16, 0), (.17, .3), (.12, .36), (.12, .4), (0, .4)], (XB - .35, 4.0 + i * .4 - .2, 0), "@steel", 14) for i in range(2)]; k.ladder(XB, 13.65, .3, z + .2, 180, False); k.cable((XB - .05, 9.5, 3.6), (XB - .05, -13.2, 3.6), .2); k.prop("dumpster", (XB - .75, -6.9, 0), 180)
    # ---- in front
    k.prop("vending_soda", (X + .52, -5.75, .022)); k.prop("newspaper_box", (X + .55, 5.55, .022)); k.prop("bench_deco", (X + .6, -11.9, .022)); k.plant((X + .55, 14.2 - .1, .022), 1.2, "@purple", "palm", .2); k.plant((X + .5, -.2 - 1.05, .022), 1.0, "@crimson", "leafy", .17); k.plant((X + .5, 1.45, .022), 1.0, "@crimson", "leafy", .17); k.pic("chalk", .55, .37, (X + 1.2, 2.3, .62), 12, False, -14, "chalk", .03, "@brown"); [k.flat("mat", 1.7, .9, (X + .65, y, .026)) for y in (-7.85, .12, 10.0)]
    for y in (3.2,): k.lathe([(.38, .7), (.38, .73), (0, .73)], (X + 1.0, y, .022), "@ivory", 22); k.lathe([(.22, 0), (.04, .04), (.03, .7)], (X + 1.0, y, .022), "@soot", 14); [k.chair((X + 1.0, y + s * .62, .022), -90 * s, "@crimson", "@soot") for s in (-1, 1)]
    [k.pic(p, w, h, (X - .13, y, z), 0, lit) for p, w, h, y, z, lit in (("n_open_neon", .8, .38, -13.0 + .4, 2.6, True), ("n_hours", .28, .35, -6.7, 1.6, False), ("n_open_neon", .8, .38, 3.2, 2.6, True), ("n_hours", .28, .35, -1.6, 1.5, False), ("n_sale", .9, .55, 6.9, 2.5, False))]
    [k.light("spot", (6.4, y, 3.9), 1100, "ffdcae", 7, 66) for y in (-9.6, 0, 9.6)]
    laundry(k); pizza(k); phones(k)


def laundry(k):
    y0, y1 = UN[0]; x0, x1 = XR, X - .28; k.room(x0, x1, y0, y1, 3.25, "@white", "Tile_Checker"); k.box((.02, y1 - y0, .5), (x0 + .012, (y0 + y1) / 2, 2.95), "@blue"); k.letters("WASH  DRY  FOLD  SMILE", .24, (x0 + .03, (y0 + y1) / 2, 2.95), 0, "@ivory", None, .01, "wide")
    n = 11
    for i in range(n): y = y0 + .75 + i * .74; k.washer((x0 + .8, y, .03), 0); k.washer((x0 + .8, y, 1.1), 0, .7, .95, .72, "@silver", True)
    k.box((.76, n * .74 + .04, .05), (x0 + .42, y0 + .75 + (n - 1) * .37, 1.07), "@blue"); k.box((.8, 3.6, .06), (x0 + 2.7, y0 + 3.0, .86), "@ivory", bevel=.01); [k.box((.06, .06, .84), (x0 + 2.7 + a * .34, y0 + 3.0 + b * 1.7, .42), "Trim_Chrome") for a in (-1, 1) for b in (-1, 1)]; [k.folded((x0 + 2.65, y0 + 1.7 + i * .5, .89), ["@aqua", "@pink", "@white", "@butter", "#cl_stripe_1"], 3 + i % 4) for i in range(5)]
    [k.chair((x1 - .55, y0 + 1.2 + i * .56, .024), 180, "@" + ("coral", "yellow", "aqua", "coral")[i], "Trim_Chrome") for i in range(4)]
    for x, y, a in ((x0 + 1.9, y0 + 5.9, 20), (x0 + 2.8, y0 + 7.9, -30)):
        with k.at((x, y, .024), a): k.crate((0, 0, .32), 0, (.5, .75, .4), "@sky", None); [k.tube([(p * .22, q * .34, .33), (p * .22, q * .34, .06)], .012, "Trim_Chrome", 5) for p in (-1, 1) for q in (-1, 1)]; [k.cyl(.035, .03, (p * .22, q * .34, .035), "@black", 8, axis="y") for p in (-1, 1) for q in (-1, 1)]; [k.box((.24, .3, .1), (k.rng.uniform(-.1, .1), k.rng.uniform(-.2, .2), .42 + i * .07), "@" + c, bevel=.04, yaw=i * 40) for i, c in enumerate(("coral", "white", "navy"))]
    k.pic("menu_wash", 1.3, .87, (x0 + 2.4, y1 - .02, 1.95), -90, True); k.box((.5, .55, 1.6), (x0 + 1.3 - .0, y1 - .32, .82), "@blue", bevel=.03); k.pic("s_queue", .3, .2, (x0 + 1.56, y1 - .32, 1.3), 0, True); [k.tube_light(3.2, (x0 + 1.9 + (i % 2) * 1.6, y0 + 2.4 + (i // 2) * 4.4, 3.23), 0) for i in range(4)]; k.light("rect", (x0 + 2.7, (y0 + y1) / 2, 3.1), 2600, "eaf4ff", 7, 80, (0, 0, -1), (2.5, 7), night=False); k.point("door", X + 1.1, -7.85, 0, 0); k.point("door_1", X + 1.1, -7.85, 0, 0)


def pizza(k):
    y0, y1 = UN[1]; x0, x1 = XR - 1.4, X - .28; k.room(x0, x1, y0, y1, 3.25, "@cream", "Tile_Checker", back="Tile_White"); cx = 1.3; k.box((.65, 6.6, 1.0), (cx, -1.2, .52), "Brick_Red"); k.box((.8, 6.8, .06), (cx + .02, -1.2, 1.05), "@ivory", bevel=.012); k.box((.03, 6.6, .08), (cx + .34, -1.2, .1), "@soot"); k.add([(cx + .36, -4.4, 1.08), (cx + .36, -.6, 1.08), (cx + .2, -.6, 1.5), (cx + .2, -4.4, 1.5)], [(0, 1, 2, 3)], "Glass_Store"); k.box((.4, 3.8, .025), (cx, -2.5, 1.51), "Trim_Chrome")
    [(k.cyl(.26, .02, (cx - .02, -4.0 + i * .6, 1.09), "@silver", 20), k.flat("pizza", .46, .46, (cx - .02, -4.0 + i * .6, 1.115), i * 40)) for i in range(6)]; k.monitor((cx, .6, 1.08), 180, "s_till", .34); [k.box((.42, .42, .05), (cx - .05, 1.5, 1.11 + i * .052), "@kraft", yaw=k.rng.uniform(-4, 4)) for i in range(9)]; k.flat("pizzabox", .42, .42, (cx - .05, 1.5, 1.11 + 8.55 * .052), 3)
    ox, oy = x0 + 1.0, -2.6; k.box((1.7, 2.6, .95), (ox, oy, .5), "Brick_Red"); k.lathe([(1.22, .95), (1.2, 1.3), (1.05, 1.7), (.75, 2.0), (.35, 2.15), (0, 2.18)], (ox - .05, oy, 0), "@ivory", 26); k.box((.5, 1.0, .75), (ox + .95, oy, 1.3), "Brick_Red", bevel=.02); k.slab([(oy + .38 * cos(a), 1.05 + .42 * sin(a)) for a in np.linspace(0, pi, 14)], ox + 1.195, ox + 1.21, "@black", False, False); k.slab([(oy + .3 * cos(a), 1.06 + .16 * sin(a)) for a in np.linspace(0, pi, 10)], ox + 1.212, ox + 1.22, "Neon_Orange", False, False); k.cyl(.16, 1.2, (ox - .1, oy, 2.1), "Trim_Chrome", 14); k.light("point", (ox + 1.5, oy, 1.3), 260, "ff8a3a", 3, night=False, flicker=.4)
    for i, m in enumerate(("menu_pizza", "menu_pizza2")): k.pic(m, 1.5, 1.0, (x0 + 2.2, -.9 + i * 1.65 + .3, 2.55), 0, True, 10, None, .05, "@soot")
    [k.box((.36, 1.8, .035), (x0 + .2, 2.6, z), "@wood") for z in (1.2, 1.7, 2.2)]
    for z in (1.22, 1.72, 2.22):
        with k.at((x0 + .38, 2.6, z)): k.shelf_goods(1.75, .32, .42, ["can_5", "lab_4", "lab_3", "pack_7", "pack_1", "can_8"])
    for y in (2.6, 4.1 - .15): pass
    for x, y in ((3.2, -3.9), (3.2, 3.6), (1.6, 3.7 + .1)): k.box((.75, .75, .03), (x, y, .75), "#cl_check"); k.box((.8, .8, .16), (x, y, .69), "#cl_check") if False else [k.box((.012, .76, .2), (x + s * .38, y, .66), "#cl_check") for s in (-1, 1)]; [k.box((.76, .012, .2), (x, y + s * .38, .66), "#cl_check") for s in (-1, 1)]; k.lathe([(.25, 0), (.05, .05), (.035, .74)], (x, y, .024), "@soot", 12); [k.chair((x, y + s * .66, .024), -90 * s, "@forest", "@brown") for s in (-1, 1) if abs(y + s * .66) < 4.5]; k.can("lab_5", .035, .16, (x, y, .766), 0, neck=(.1, "red")); k.pendant((x, y, 3.24), 1.2, .17, "@crimson"); k.plate_food((x + .15, y - .2, .766), "eggs")
    k.box((.35, 2.4, .04), (x1 - .25, -3.4 + .5, 1.02), "@wood") if False else None; k.poster("po_pizza", (3.4, y1 - .015, 1.9), -90, .8, "@forest"); k.poster("po_music", (2.3, y0 + .015, 1.9), 90, .7, "@forest"); k.light("point", (2.6, .4, 2.5), 1500, "ffcf90", 7, night=False); k.point("door_2", X + 1.1, .12, 0, 0)
    [k.lathe([(.07, -.0), (.075, -.12), (.05, -.2), (.012, -.24)], (cx + .1, -4.2 + i * .5, 3.2), "@brick", 8) for i in range(5)] if False else None


def phones(k):
    y0, y1 = UN[2]; x0, x1 = XR, X - .28; k.room(x0, x1, y0, y1, 3.3, "@white", "@light", "@soot", back="@purple"); L = y1 - y0
    for i in range(3):
        y = y0 + 1.6 + i * 3.05; k.box((.9, 1.9, .06), (x0 + 3.0, y, .92), "@wood" if False else "@bread", bevel=.01); [k.box((.75, .06, .88), (x0 + 3.0, y + s * .85, .46), "@white") for s in (-1, 1)]
        for j in range(5):
            with k.at((x0 + 3.05, y - .7 + j * .35, .95)): k.box((.1, .06, .1), (-.02, 0, .05), "@white"); 
            with k.at((x0 + 3.09, y - .7 + j * .35, 1.09), 0, -18): k.box((.012, .085, .17), (0, 0, 0), "@black", bevel=.004); k.pic(f"phone_{j % 4 + 1}", .076, .155, (.0068, 0, 0), 0, True)
    for z in (.9, 1.45, 2.0): k.box((.3, L - .6, .03), (x0 + .16, (y0 + y1) / 2, z), "@white"); k.box((.02, L - .6, .02), (x0 + .3, (y0 + y1) / 2, z - .02), "Lamp_Inside")
    for z in (.915, 1.465, 2.015): [k.pbox(k.rng.choice(["phonebox_1", "phonebox_2", "phonebox_3"]), (.06, .11, .2), (x0 + .2, y0 + .55 + i * .165, z + .1), "white") for i in range(50) if k.rng.random() < .82 and y0 + .55 + i * .165 < y1 - .4]
    for i, y in enumerate((y0 + 1.6, y0 + 4.65, y0 + 7.7)):
        with k.at((x0 + .06, y, 2.72)): k.box((.05, 1.5, .8), (0, 0, 0), "@black"); k.pic(("s_tv", "phone_2", "s_city")[i], 1.42, .74, (.03, 0, 0), 0, True)
    k.box((.7, 2.2, 1.0), (x0 + 1.4, y1 - 1.6, .52), "@white", bevel=.02); k.box((.02, 2.2, .1), (x0 + 1.76, y1 - 1.6, .5), "Neon_Cyan"); k.monitor((x0 + 1.3, y1 - 1.2, 1.03), 180, "s_desk", .45); k.poster("po_phone", (x0 + 2.6, y1 - .015, 1.8), -90, 1.1, "@white"); k.poster("po_phone", (x0 + 2.6, y0 + .015, 1.8), 90, 1.1, "@white")
    for y in np.linspace(y0 + 1.2, y1 - 1.2, 4): k.box((3.6, .05, .03), (x0 + 2.4, y, 3.24), "Lamp_Inside")
    k.light("rect", (x0 + 2.6, (y0 + y1) / 2, 3.15), 2600, "f4f0ff", 7, 80, (0, 0, -1), (2.5, 7), night=False); k.point("door_3", X + 1.1, 10.0, 0, 0); k.plant((x1 - .5, y0 + .5, .024), 1.2, "@purple", "leafy", .16)


VIEWS = std_views(30, 14, 7, .85) + [("laundry", (11, -7.0, 1.7), (1.5, -10, 1.9), 22), ("pizza", (10.5, 2.8, 1.7), (1.5, -.8, 2.0), 22), ("phones", (10.5, 11.4, 1.7), (1.5, 9.2, 2.0), 22), ("night", (17, 6, 2.0), (3, -2.0, 3.2), 24, "night")]
