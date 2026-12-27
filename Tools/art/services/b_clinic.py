"""Santa Vela Hospital: white streamlined block with ribbon windows round a big curved corner and teal bands, glass entrance hall, tall fin with a lit cross, ambulance porch on the right, helipad on a steel deck."""
from svc import *
W, D = 17, 12; WH, TL, FR = "Stucco_White", "Tile_Teal", "@white"; XM = 5.6; RC = 4.6; YL, YR, XB = -16.6, 8.6, -11.6; F = 4.3; H = 13.0
arc = lambda cx, cy, r, a0, a1, n=12: [(cx + r * cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
PATH = [(XB, YL)] + arc(XM - RC, YL + RC, RC, -90, 0) + [(XM, YR)]; UP = lambda P, z: [(x, y, z) for x, y in P]


def cross(k, loc, yaw, s=1.0, mat="Neon_Cyan", d=.16):
    with k.at(loc, yaw, scale=s): a, b = .28, .85; P = [(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)]; k.slab(P, 0, d, mat, False, FR); k.tube([(d + .03, y * 1.14, z * 1.14) for y, z in P], .022, "Lamp_Inside", 5, True)


def build(k):
    k.dim = 0.25
    k.keep(Concrete_White=WH, Plaster_White=WH, Neon_White="Lamp_Inside", Lamp_Warm="Lamp_Inside", Metal_Brushed="Trim_Chrome", Terrazzo_White="Floor_Polished", Glass_Clear="Glass_Store")
    k.box((23.6, 33.6, .3), (0, 0, -.135), "Concrete_Slab"); k.floor(XM, 11.9, -13.5, YR, "Paving_Deco", .022)
    OUT = PATH + [(XB, YR)]
    # ---- main block: layers round the curved corner
    BANDS = [(0, 1.0, TL, 0), (1.0, 2.9, None, .16), (2.9, F + 1.0, WH, 0)] + [(F * i + q0, F * i + q1, m, d) for i in (1, 2) for q0, q1, m, d in ((1.0, 2.75, None, .16), (2.75, 5.3 if i == 1 else H - 8.6 + .6, WH, 0))]
    for z0, z1, m, d in BANDS:
        P = [(x, y) for x, y in PATH]
        if z0 < 3.0: P = [q for q in PATH]                                                     # the entrance hall covers the ground floor on the right half
        if m: k.sweep([(-.3, 0), (0, 0), (0, z1 - z0), (-.3, z1 - z0)], UP(P, z0), m)
        else:
            Q = [(x - .16 * cos(math.radians(a)), y - .16 * sin(math.radians(a)), a) for x, y, a in along(P, 1.45, True)]; k.add([(x, y, z) for x, y in inset(P + [(XB, YR)], .16)[:len(P)] for z in (z0, z1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(P) - 1)], "Glass_Office")
            for i, (x, y, a) in enumerate(Q): k.box((.1, .06, z1 - z0), (x + .02 * cos(math.radians(a)), y + .02 * sin(math.radians(a)), (z0 + z1) / 2), FR, yaw=a); i % 3 == 1 and k.box((.09, .9, .5 * (1 + (i % 5) / 3)), (x + .0 * cos(math.radians(a)) - .05 * cos(math.radians(a)), y - .05 * sin(math.radians(a)), z1 - .3), "@offwhite", yaw=a) if False else None
            k.sweep([(-.2, 0), (-.1, 0), (-.1, .06), (-.2, .06)], UP(P, z0 + (z1 - z0) * .68), FR); k.sweep([(-.3, -.02), (.06, -.02), (.06, .05), (-.3, .05)], UP(P, z0), "Trim_Chrome")
    for z in (2.98, F + 2.84, 2 * F + 2.84): k.sweep([(0, 0), (.85, .06), (.85, .13), (0, .16)], UP(PATH, z), WH); k.sweep([(.84, -.0), (.88, -.0), (.88, .13), (.84, .13)], UP(PATH, z + .04), "@teal")
    for z in (F + .1, 2 * F + .1): k.sweep([(0, 0), (.035, 0), (.035, .28), (0, .28)], UP(PATH, z), TL)
    k.sweep([(0, 0), (.1, .05), (.16, .2), (.16, .34), (0, .38)], UP(PATH, H - .4), WH); k.flat_roof(OUT, H - .5, .5, .3, WH, cap=WH)
    win = lambda n, u0, st, z, **q: [(u0 + i * st, u0 + i * st + 1.9, z, z + 1.6, k.o("hung" if i % 4 else "win", frame=FR, **(q if i % 4 else {}))) for i in range(n)]
    k.wall((XM, YR), (XB, YR), 0, H, .3, WH, [(3.0 + 3.1 * i, 5.0 + 3.1 * i, z, z + 1.65, k.o("win", frame=FR, glass="Glass_Office", cols=2)) for i in range(4) for z in (F + 1.1, 2 * F + 1.1)])
    k.wall((XB, YR), (XB, YL), 0, H, .3, WH, win(7, 1.4, 3.4, F + 1.1, blind=.35) + win(7, 1.4, 3.4, 2 * F + 1.1, blind=.5) + [(1.2, 4.0, 0, 3.0, k.o("roller", mat="Metal_White", open=0)), (5.4, 6.5, 0, 2.2, k.o("steel", mat="Metal_Teal", sign="n_staff")), (8.6, 10.6, 1.4, 2.8, k.o("hung", blind=.4)), (12.0, 14.0, 1.4, 2.8, k.o("hung", blind=.6)), (16.0, 17.1, 0, 2.2, k.o("steel", mat="Metal_Teal", win=True)), (20.0, 23.0, 1.0, 3.0, k.o("louvre"))]); [k.box((.04, YR - YL, .28), (XB - .015, (YL + YR) / 2, z), TL) for z in (F + .24, 2 * F + .24)]
    k.plinth((XB, YR), (XB, YL), 1.0, .03, TL, [(1.15, 4.05), (5.35, 6.55), (15.95, 17.15)])
    # ---- entrance hall: curved glass front, thin canopy on columns
    ex = 9.6; E = [(XM - .3, -6.4)] + arc(ex - 1.8, -6.4 + 1.8, 1.8, -90, 0, 8) + [(ex, -1.6)]; E2 = [(ex, 1.0)] + arc(ex - 1.8, 5.4 - 1.8, 1.8, 0, 90, 8) + [(XM - .3, 5.4)]
    for P in (E, E2):
        k.sweep([(-.12, 0), (.06, 0), (.06, .3), (-.12, .3)], UP(P, 0), TL); k.add([(x, y, z) for x, y in P for z in (.3, 3.6)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(P) - 1)], "Glass_Store"); [k.box((.12, .055, 3.3), (x, y, 1.95), FR, yaw=a) for x, y, a in along(P, 1.15, True)]; [k.sweep([(-.05, 0), (.05, 0), (.05, .06), (-.05, .06)], UP(P, z), FR) for z in (.3, 2.6, 3.54)]
    CP = [(XM - .3, -7.6)] + arc(11.9 - 3, -7.6 + 3, 3, -90, 0, 10) + arc(11.9 - 3, 6.6 - 3, 3, 0, 90, 10) + [(XM - .3, 6.6)]; k.prism(CP, 3.62, 3.98, WH, bottom=True, bevel=.06); k.sweep([(0, 0), (.03, 0), (.03, .14), (0, .14)], UP(CP, 3.7), "@teal"); [k.lathe([(.2, .02), (.17, .1), (.13, .16), (.11, 3.2), (.2, 3.62)], (10.9, y, 0), WH, 20) for y in (-4.4, 3.4)]; k.tube([(x + .02 * cos(math.radians(a)), y + .02 * sin(math.radians(a)), 3.66) for x, y, a in along(CP, .6, True)], .018, "Neon_Cyan", 5)
    k.wall((ex, -1.6), (ex, 1.0), 0, 3.6, .12, FR, [(.02, 2.58, 0, 3.58, k.o("door", panels=2, frame=FR, leaf="Trim_Chrome"))]); k.letters("SANTA VELA HOSPITAL", .62, (11.62, -.5, 4.42), 0, "Neon_White", "@teal", .12, "din", width=9.5, back=True); [k.box((.05, .05, .2), (11.6, y, 4.05), "@teal") for y in np.linspace(-4.8, 3.8, 9)]; k.flat("mat", 2.6, 1.4, (10.6, -.3, .03)); [k.quad((x - .3, y + .3, 3.612), (x + .3, y + .3, 3.612), (x + .3, y - .3, 3.612), (x - .3, y - .3, 3.612), "Lamp_Inside") for x in (10.7,) for y in (-5.4, -2.8, -.4, 2.2, 4.6)]
    hall(k, ex)
    # ---- fin with the cross between entrance and ambulance porch
    k.box((3.4, .7, 16.8), (6.6, 7.2 + .55, 8.4), TL if False else "Tile_White", bevel=.03); k.box((3.5, .8, .12), (6.6, 7.75, 16.86), WH, bevel=.02); [k.box((.06, .74, 16.8), (8.32, 7.75, 8.4), "@teal")]; k.tube([(8.38, 7.42, .5), (8.38, 7.42, 16.7)], .02, "Neon_Cyan", 5); k.tube([(8.38, 8.08, .5), (8.38, 8.08, 16.7)], .02, "Neon_Cyan", 5)
    for s in (-1, 1): cross(k, (6.6, 7.75 + s * .36, 14.9), s * 90, 1.35); [k.letters(c, .72, (6.6, 7.75 + s * .355, 12.2 - i * 1.0), s * 90, "@teal", "@teal", .05, "din") for i, c in enumerate("CLINICA")] if s > 0 else None
    cross(k, (XM + .02, -10.4, H - .92), 0, .62)
    # ---- emergency wing and ambulance porch
    WX = 2.0; k.wall((WX, YR), (WX, 16.6), 0, 5.0, .3, WH, [(.7, 2.2, 1.0, 3.0, k.o("win", glass="Glass_Office", frame=FR)), (3.0, 6.0, 0, 3.0, k.o("door", panels=2, frame=FR, leaf="Trim_Chrome", glass="Glass_Office")), (6.6, 7.6, 1.0, 3.0, k.o("win", glass="Glass_Office", frame=FR, cols=1))]); k.wall((WX, 16.6), (XB, 16.6), 0, 5.0, .3, WH, [(1.6 + i * 3.0, 3.6 + i * 3.0, 1.5, 3.0, k.o("win", frame=FR, glass="Glass_Office", cols=2)) for i in range(4)]); k.wall((XB, 16.6), (XB, YR), 0, 5.0, .3, WH, [(1.2, 2.3, 0, 2.2, k.o("steel", mat="Metal_Teal")), (3.6, 5.4, 1.5, 3.0, k.o("hung", bars="Metal_White"))])
    k.flat_roof([(XB, YR), (WX, YR), (WX, 16.6), (XB, 16.6)], 4.5, .5, .3, WH, cap=WH); k.plinth((WX, YR), (WX, 16.6), 1.0, .03, TL, [(2.95, 6.05)]); k.plinth((WX, 16.6), (XB, 16.6), 1.0, .03, TL); k.plinth((XB, 16.6), (XB, YR), 1.0, .03, TL, [(1.15, 2.35)])
    k.box((9.6, 7.6, .4), (WX + 4.95, 12.75, 4.15), WH, bevel=.1); k.box((9.7, 7.7, .16), (WX + 4.95, 12.75, 4.12), "@crimson", bevel=.03); [k.lathe([(.26, .02), (.22, .1), (.17, .18), (.17, 3.6), (.28, 3.95)], (x, y, 0), WH, 20) for x in (11.0,) for y in (9.7, 15.9)]; k.letters("EMERGENCY", .7, (11.72, 12.75, 4.85), 0, "Neon_Red", FR, .12, "wide", width=6.2, back=True); k.box((.12, 6.6, .06), (11.78, 12.75, 4.42), FR)
    k.floor(WX, 11.85, YR + .6, 16.6, "Concrete_Slab", .021); [k.box((9.0, .14, .008), (WX + 5.2, y, .024), "@crimson") for y in (10.6, 15.0)]; [k.box((.5, .09, .004), (3.4 + i * .8, 10.6 + 2.2, .024), "@lane", yaw=45) for i in range(0)]; k.letters("AMBULANCE", .8, (6.2, 12.8, .021), 0, "@lane", None, .003, "din", pitch=-90); [k.quad((x - .6, y + .3, 3.945), (x + .6, y + .3, 3.945), (x + .6, y - .3, 3.945), (x - .6, y - .3, 3.945), "Lamp_Inside") for x in (4.4, 8.6) for y in (11.0, 14.5)]; [k.bollard(2.7, y, .9, "@crimson") for y in (11.0, 15.2)]; k.light("point", (6.5, 12.75, 3.4), 1600, "fff0dc", 9); k.point("ambulance", 6.6, 12.8, .02, 0); k.pic("n_nosmoke", .35, .35, (WX + .02, 11.2, 1.9))
    with k.at((WX + .7, 9.6, .021), 90): k.box((1.9, .6, .08), (0, 0, .72), "@white", bevel=.02); k.box((.6, .56, .1), (-.6, 0, .82), "@sky", bevel=.03); [k.tube([(x, -.28, .68), (-x, .28 * 0 - .28, .12)], .014, "Trim_Chrome", 5) for x in (-.7, .7)]; [k.tube([(x, .28, .68), (-x, .28, .12)], .014, "Trim_Chrome", 5) for x in (-.7, .7)]; [k.cyl(.07, .04, (x, y, .07), "@black", 10, axis="y") for x in (-.7, .7) for y in (-.28, .28)]; [k.tube([(-.4, s * .32, .76), (-.4, s * .32, .98), (.5, s * .32, .98), (.5, s * .32, .76)], .012, "Trim_Chrome", 5) for s in (-1, 1)]
    k.light("point", (11.0, -.4, 3.2), 1300, "ffe9cc", 9); k.light("rect", (7.4, -.4, 3.4), 2200, "fff0dc", 8, 80, (0, 0, -1), (2, 8), night=False)
    # ---- planting and street furniture
    for a, b in ((-15.4, -8.4),): k.box((.9, b - a, .5), (8.2 - .8, (a + b) / 2 + 1.6, .25), WH, bevel=.03) if False else None
    PL = [(x + 1.0 * cos(math.radians(a)), y + 1.0 * sin(math.radians(a)), a) for x, y, a in along(PATH[1:-1] + [(XM, -8.2)], 1.0, True)]; k.sweep([(.45, 0), (1.45, 0), (1.45, .45), (.45, .45)], UP([(-8, YL)] + PATH[1:-1] + [(XM, -8.2)], 0), WH); k.sweep([(.55, 0), (1.35, 0), (1.35, .02), (.55, .02)], UP([(-8, YL)] + PATH[1:-1] + [(XM, -8.2)], .44), "@choco"); [k.plant((x, y, .3), k.rng.uniform(.7, 1.1), "@brown", "leafy" if i % 3 else "palm", .12, 11) for i, (x, y, a) in enumerate(PL)]
    k.prop("bench_deco", (10.6, -8.9, .022), 0); k.prop("bench_deco", (10.6, 5.2 + .1, .022), 0) if False else None; k.prop("trash_bin", (10.3, -7.4, .022)); [k.lathe([(.14, 0), (.14, .75), (.1, .82), (0, .84)], (11.7, y, 0), WH, 14) for y in (-6.2, -5.0, 4.2, 5.4)]
    back(k); roof(k)


def hall(k, ex):
    """Reception behind the glass (seen from outside, the door is closed)."""
    x0 = XM - .28; k.quad((x0, 5.3, 3.6), (ex, 5.3, 3.6), (ex, -6.3, 3.6), (x0, -6.3, 3.6), WH); k.floor(x0, ex, -6.3, 5.3, "Terrazzo_White", .024)
    k.quad((x0 + .02, -6.35, 0), (x0 + .02, 5.35, 0), (x0 + .02, 5.35, 3.6), (x0 + .02, -6.35, 3.6), WH); k.box((.04, 11.6, .5), (x0 + .04, -.5, 3.2), "@teal"); k.letters("RECEPTION", .26, (x0 + .07, -.4, 3.2), 0, "@ivory", None, .01, "din")
    A = np.linspace(-60, 60, 13); ring = lambda r, z: [(4.9 + r * cos(math.radians(a)), -.4 + r * sin(math.radians(a)), z) for a in A]; k.sweep([(-.3, 0), (0, 0), (0, 1.0), (-.3, 1.0)], ring(2.2, .02), "@white"); k.sweep([(-.6, 0), (.05, 0), (.05, .05), (-.6, .05)], ring(2.2, 1.02), "@teal"); k.sweep([(0, 0), (.02, 0), (.02, .06), (0, .06)], ring(2.2, .5), "Neon_Cyan"); k.monitor((6.7, -1.2, 1.07), 200, "s_xray", .45); k.monitor((6.7, .4, 1.07), 165, "s_desk", .45); [k.poster(p, (x0 + .05, y, 1.8), 0, .7, "@teal") for p, y in (("po_health", -4.2), ("po_map", 3.6))]; k.pic("s_queue", .9, .56, (x0 + .06, 2.4, 2.5), 0, True)
    for y, a in ((-4.9, 90), (4.2, -90)): k.wait_row((7.4, y, .024), a, 4, "@aqua")
    [k.plant((8.6, y, .024), 1.5, "@white", "palm", .22, 18) for y in (-3.4, 2.7)]
    for y in (-4.6, -1.8, 1.0, 3.8): k.quad((7.0, y + .3, 3.59), (8.2, y + .3, 3.59), (8.2, y - .3, 3.59), (7.0, y - .3, 3.59), "Lamp_Inside")
    k.point("door", ex + 1.6, -.3, 0, 0)


def back(k):
    # steel fire stairs, oxygen tank, generator, waste
    y0 = -14.9; x = XB - .85
    for i in range(3):
        z0, z1 = i * F * .985, (i + 1) * F * .985; k.box((1.3, 1.3, .06), (x, y0 + (5.2 if i % 2 == 0 else 0), z1), "Metal_Grey"); n = 20; s = 1 if i % 2 == 0 else -1; a, b = (y0 + .6, y0 + 4.6) if s > 0 else (y0 + 4.6, y0 + .6)
        [k.box((1.1, abs(b - a) / n + .02, .03), (x, a + (b - a) * (j + .5) / n, z0 + (z1 - z0) * (j + 1) / n - .02), "Metal_Grey") for j in range(n)]; [k.sweep([(-.02, -.1), (.02, -.1), (.02, .1), (-.02, .1)], [(x + q, a, z0 + .06), (x + q, b, z1)], "Metal_Dark") for q in (-.56, .56)]; k.tube([(x - .56, a, z0 + 1.0), (x - .56, b, z1 + .95)], .02, "Metal_Dark", 6); [k.tube([(x - .56, a + (b - a) * t, z0 + (z1 - z0) * t), (x - .56, a + (b - a) * t, z0 + (z1 - z0) * t + .98)], .014, "Metal_Dark", 5) for t in np.linspace(0, 1, 6)]
        yy = y0 + (5.2 if i % 2 == 0 else 0); k.tube([(x - .62, yy - .6, z1 + .95), (x - .62, yy + .6, z1 + .95)], .02, "Metal_Dark", 6); [k.box((.06, .06, z1), (x - .6, yy + q, z1 / 2), "Metal_Dark") for q in (-.6, .6)]
    ty = -2.6; [k.box((.12, .12, .8), (XB - .75 + a * .5, ty + b * .5, .4), "Metal_Grey") for a in (-1, 1) for b in (-1, 1)]; k.lathe([(0, .7), (.45, .78), (.66, 1.0), (.68, 1.2), (.68, 4.2), (.66, 4.4), (.45, 4.62), (0, 4.7)], (XB - .75, ty, 0), "@white", 28); k.letters("OXYGEN", .26, (XB - 1.42, ty, 2.7), 180, "@blue", None, .01, "wide"); k.tube([(XB - .75, ty + .7, 1.2), (XB - .75, ty + 1.0, 1.2), (XB - .75, ty + 1.0, 3.6), (XB, ty + 1.0, 3.6)], .035, "@light", 7)
    k.box((1.2, 2.6, 1.6), (XB - .75, 1.3 - .3, .95), "Metal_Green", bevel=.03); [k.box((.02, .9, .03), (XB - 1.36, 1.0, .5 + i * .1), "@dark") for i in range(9)]; k.cyl(.07, 1.0, (XB - .5, 1.9, 1.7), "Metal_Dark", 10); k.meters((XB, 3.5 + .6, 1.1), 180, 2, 3.2); [k.downpipe(XB, y, 0, H - .5, 180) for y in (8.2, -8.6)]; k.bin((XB - .5, 10.6, 0), 180, "crimson"); k.bin((XB - .5, 11.4, 0), 182, "yellow"); k.bin((XB - .5, 15.9, 0), 178, "blue"); [k.ac_split((XB, y, z), 180) for y, z in ((-9.6 + 1.7, 3.6), (4.9, 8.0), (-1.9, 8.1), (12.9, 3.4))]; k.cctv((XB, 2.6, 4.0), 180)


def roof(k):
    z = H - .5; k.box((6.0, 6.4, 2.2), (-7.6, 3.6, z + 1.1), WH); k.box((6.3, 6.7, .16), (-7.6, 3.6, z + 2.26), WH, bevel=.03); k.wall((-4.59, 1.6), (-4.59, 5.4), z, z + 2.15, 0, WH, [(1.2, 2.3, .02, 2.1, "hole")]) if False else k.box((.05, 1.0, 2.0), (-4.58, 3.4, z + 1.0), "Metal_Teal"); k.rtu((-8.6, 3.6, z + 2.34), 0, (2.8, 1.8, 1.3)); k.tank((-9.6, -2.4, z), .8, 1.4, .6, "Metal_White"); k.dish((-10, 7.4, z), 160, .6)
    [k.vent((x, y, z), t, 1.2) for x, y, t in ((-10, -5, "hood"), (-10, -7, "stack"), (3.8, 2.6, "mushroom"), (2.4, 6.4, "goose"), (-3, 7.2, "mushroom"))]; k.rtu((-7.2, -13.8, z), 0, (3.0, 1.8, 1.4)); k.skylight((1.8, 5.4, 4.6), 1, 2) if False else None; k.rtu((-6, 12.6, 4.5), 0, (2.6, 1.7, 1.3)); k.vent((-1, 14.6, 4.5), "mushroom"); k.hatch((-9.4, 14.6, 4.5))
    # helipad: octagonal deck on a steel frame
    cx, cy, r, zd = -2.2, -6.2, 6.6, H + 1.35; O = [(cx + r * cos(math.radians(22.5 + i * 45)), cy + r * sin(math.radians(22.5 + i * 45))) for i in range(8)]; k.prism(O, zd - .28, zd, "@steel", "Concrete_Slab", bottom=True)
    [k.box((.16, .16, zd - z - .28), (cx + a * 3.8, cy + b * 3.8, (zd + z - .28) / 2), "Metal_Dark") for a in (-1, 0, 1) for b in (-1, 0, 1)]; [k.box((10.5, .14, .24), (cx, cy + q * 3.8, zd - .4), "Metal_Dark") for q in (-1, 0, 1)]
    I_ = lambda q, w: k.sweep([(-w / 2, 0), (w / 2, 0), (w / 2, .004), (-w / 2, .004)], [(cx + q * cos(a), cy + q * sin(a), zd + .002) for a in np.linspace(0, 2 * pi, 49)[:-1]], "@yellow" if q > 5 else "@white", closed=True); I_(5.4, .22); I_(3.9, .3)
    [k.box((3.4, .55, .006), (cx, cy + s * 1.15, zd + .003), "@white") for s in (-1, 1)]; k.box((.55, 2.3, .006), (cx, cy, zd + .003), "@white")
    N = [(cx + (r + .02) * cos(math.radians(22.5 + i * 45)), cy + (r + .02) * sin(math.radians(22.5 + i * 45))) for i in range(8)]; M_ = [(cx + (r + 1.1) * cos(math.radians(22.5 + i * 45)), cy + (r + 1.1) * sin(math.radians(22.5 + i * 45))) for i in range(8)]
    for i in range(8):                                                       # safety net frames and edge lamps
        j = (i + 1) % 8; a, b, c, d = Vector((*N[i], zd - .06)), Vector((*N[j], zd - .06)), Vector((*M_[j], zd + .12)), Vector((*M_[i], zd + .12)); k.tube([a, d, c, b], .025, "@yellow", 5); [k.tube([a.lerp(b, t), d.lerp(c, t)], .01, "@steel", 4) for t in np.linspace(0, 1, 12)[1:-1]]; [k.tube([a.lerp(d, t), b.lerp(c, t)], .008, "@steel", 4) for t in (.25, .5, .75)]; [k.cyl(.07, .06, tuple(a.lerp(b, t) + Vector((0, 0, .06))), "Neon_Cyan", 8) for t in (.0, .5)]
    k.tube([(cx + 5.8, cy - 5.4, z), (cx + 5.8, cy - 5.4, zd + 3.2)], .04, "@white", 7); sk = [(0, .0), (.35, -.05), (.7, -.12), (1.05, -.2)]; [k.lathe([(.18 - i * .035, 0), (.145 - i * .035, .32)], (0, 0, 0), "@orange" if i % 2 == 0 else "@white", 12) for i in ()]
    with k.at((cx + 5.8, cy - 5.4, zd + 3.05), 130, 82): [k.lathe([(.2 - i * .03, .05 + i * .32), (.17 - i * .03, .05 + (i + 1) * .32)], (0, 0, 0), "@orange" if i % 2 == 0 else "@white", 14) for i in range(4)]; [k.lathe([(.192 - i * .03, .05 + i * .32), (.162 - i * .03, .05 + (i + 1) * .32)][::-1], (0, 0, 0), "@orange" if i % 2 == 0 else "@white", 14) for i in range(4)]
    k.stairs(1.0, .19, .27, 9, (-5.6 + .4, -.35 + .2, z), "Metal_Grey", -90) if False else k.ladder(cx, cy + 6.1, z, zd, 90, False)


VIEWS = std_views(34, 24, 14, .9) + [("top", (24, -26, 27), (-1, -2, 9), 34), ("gate", (20, 9.5, 1.7), (6, 1, 4.0), 22, "dusk"), ("porch", (17, 18.5, 1.7), (3, 10.5, 3.2), 24)]
