"""Pelican Diner: stainless steel dining car with round ends in front of a white kitchen house, red enamel bands, neon lines and a big pelican sign on the roof."""
from svc import *
X0, X1, Y1, RC = .6, 6.55, 10.7, 2.1; ZS, ZH, ZR = 1.0, 2.72, 3.95; ST = "Metal_Brushed"; CH = "Trim_Chrome"; RD = "Trim_Red"; DW = 1.15
arc = lambda cx, cy, r, a0, a1, n=9: [(cx + r * cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
LEFT = [(X0, -Y1)] + arc(X1 - RC, -Y1 + RC, RC, -90, 0) + [(X1, -DW)]; RIGHT = [(X1, DW)] + arc(X1 - RC, Y1 - RC, RC, 0, 90) + [(X0, Y1)]; FULL = LEFT[:-1] + RIGHT[1:]


def lift3(P, z): return [(x, y, z) for x, y in P]


def pelican(k, x, y, z, s):
    """Sign figure: standing pelican, looks to the left (-Y)."""
    T = lambda P: [(y + a * s, z + b * s) for a, b in P]; cat = lambda P, n=5: [tuple(.5 * (2 * q1 + (q2 - q0) * t + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t * t + (3 * q1 - q0 - 3 * q2 + q3) * t**3) for q0, q1, q2, q3 in zip(P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)])) for i in range(len(P)) for t in np.arange(n) / n]
    body = cat([(.62, .62), (.38, .40), (.05, .36), (-.16, .50), (-.2, .74), (-.08, .92), (-.02, 1.12), (-.1, 1.28), (-.28, 1.40), (-.26, 1.58), (-.08, 1.68), (.1, 1.60), (.17, 1.36), (.18, 1.12), (.32, .96), (.6, .84), (.86, .66)]); wing = cat([(.78, .66), (.46, .52), (.14, .52), (.02, .7), (.14, .88), (.36, .86)]); bill = cat([(-.2, 1.56), (-.5, 1.36), (-.92, 1.0), (-1.0, .92), (-.92, .9), (-.66, .96), (-.4, 1.06), (-.2, 1.22), (-.14, 1.42)], 4)
    k.slab(T(body), x - .1, x + .06, "@white"); k.slab(T(wing), x + .05, x + .1, "@light"); k.slab(T(bill), x - .1, x + .08, "@amber")
    for P, m, o in ((body, "Neon_White", .1), (wing, "Neon_Cyan", .13), (bill, "Neon_Orange", .11)): k.tube([(x + o, a, b) for a, b in T(P)], .022, m, 5, True)
    k.cyl(.05 * s, .03, (x + .07, y - .1 * s, z + 1.53 * s), "@black", 14, axis="x"); k.tube([(x + .12, y - .1 * s + .07 * s * cos(a), z + 1.53 * s + .07 * s * sin(a)) for a in np.linspace(0, 6.28, 13)[:-1]], .014, "Neon_Yellow", 5, True)
    for q in (.1, .3): k.tube([(x, y + q * s, z + .42 * s), (x, y + (q + .03) * s, z + .2 * s), (x, y + q * s, z)], .035 * s, "@amber", 6); k.tube([(x, y + (q - .16) * s, z + .02), (x, y + (q + .06) * s, z + .02)], .03 * s, "@amber", 6)


def build(k):
    k.dim = 0.3
    k.keep("Metal_Brushed", Neon_Yellow="Neon_White", Neon_Orange="Neon_Red", Lamp_Warm="Lamp_Inside", Marble_White="@ivory", Brick_White="Concrete_Slab", Concrete_Wall="Concrete_Slab", Concrete_White="Concrete_Slab", Plaster_White="@ivory", Roof_White="StuccoOld_White", Glass_Clear="Glass_Store")
    GL = "Glass_Store"
    k.box((13.7, 21.9, .3), (0, 0, -.135), "Concrete_Slab")
    # ---- dining car: layers swept along the round front
    for P in (LEFT, RIGHT):
        k.sweep([(-.18, 0), (0, 0), (0, ZS), (-.18, ZS)], lift3(P, 0), ST); k.sweep([(-.24, 0), (.07, 0), (.07, .05), (-.24, .05)], lift3(P, ZS), CH); k.sweep([(-.02, 0), (.05, 0), (.05, .16), (-.02, .16)], lift3(P, 0), "Concrete_Wall")
        for z in (.5, .74): k.sweep([(-.01, 0), (.035, .02), (.035, .1), (-.01, .12)], lift3(P, z), RD, smooth=False)
        for z in (.46, .64, .70, .88): k.sweep([(0, 0), (.03, .012), (0, .024)], lift3(P, z), CH)
        for x, y, a in along(P, .13): k.box((.018, .055, .26), (x, y, .31), ST, yaw=a)
        A = along(P, 1.18, True); G = [p for p in P]
        k.add([(x, y, z) for x, y in G for z in (ZS + .05, ZH)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(G) - 1)], GL)
        for x, y, a in A: k.box((.1, .06, ZH - ZS), (x, y, (ZS + ZH) / 2), CH, yaw=a, bevel=.012)
        k.sweep([(-.05, 0), (.04, 0), (.04, .05), (-.05, .05)], lift3(P, ZH - .5), CH); [k.box((.004, .9, .4), (x - .03 * cos(math.radians(a)), y - .03 * sin(math.radians(a)), ZH - .25), "@ivory", yaw=a) for x, y, a in along(P, 1.18) if k.rng.random() < .0]
    F = lift3(FULL, 0); up = lambda z: [(x, y, z) for x, y, _ in F]
    k.sweep([(-.2, 0), (.03, 0), (.03, .16), (-.2, .16)], up(ZH), CH); k.sweep([(-.2, 0), (.0, 0), (.0, .8), (-.2, .8)], up(ZH + .16), RD)
    for z in (.2, .29, .82): k.sweep([(0, 0), (.035, .015), (0, .03)], up(ZH + z), CH)
    k.sweep([(-.2, 0), (.05, 0), (.22, .06), (.3, .14), (.3, .2), (.22, .28), (0, .3), (-.2, .3)], up(ZR - .27), CH, smooth=True)
    for z, m in ((ZH + .245, "Neon_Pink"), (ZR - .33, "Neon_Cyan")): k.tube([(x + .05 * cos(math.radians(a)), y + .05 * sin(math.radians(a)), z) for x, y, a in along(FULL, .4, True)], .017, m, 5)
    ring = lambda d, z: [(*p, z) for p in inset(FULL, d)]; R = [ring(d, ZR + z) for d, z in ((.0, .03), (.5, .2), (1.3, .36), (2.2, .42))]; n = len(FULL); k.add(sum(R, []), [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(3) for i in range(n - 1)] + [tuple(range(3 * n, 4 * n))], "Metal_White", smooth=True)
    [k.sweep([(-.012, 0), (.012, 0), (.012, .03), (-.012, .03)], [(*inset(FULL, d)[i], ZR + z) for d, z in ((.0, .03), (.5, .2), (1.3, .36))], ST, caps=False) for i in range(1, n - 1, 2)]
    # ---- entrance: small steel porch, open
    for s in (-1, 1): k.box((1.3, .16, 2.75), (X1 + .25, s * (DW + .02), 1.4), ST, bevel=.05); [k.box((1.32, .19, .05), (X1 + .25, s * (DW + .02), z), RD) for z in (.52, .66, .8)]; k.box((.06, .06, 2.5), (X1 + .91, s * DW, 1.35), "Neon_Red")
    k.box((1.5, 2.65, .26), (X1 + .28, 0, 2.86), CH, bevel=.08); k.box((1.3, 2.2, .03), (X1 + .25, 0, 2.72), "@ivory"); k.cyl(.2, .02, (X1 + .25, 0, 2.69), "Lamp_Inside", 18); k.box((.14, 2.3, .62), (X1 + .86, 0, 3.25), RD, bevel=.04); k.letters("OPEN 24 H", .3, (X1 + .93, 0, 3.26), 0, "Neon_White", CH, .04, "wide", width=1.9)
    k.flat("mat", 1.6, 1.0, (X1 + .3, 0, .034)); k.letters("PELICAN  DINER", .42, (X1 + .0, -5.9, 3.3), 0, "Lamp_Inside", CH, .07, "wide", width=5.8, neon=None); k.letters("BURGERS  SHAKES  PIE", .42, (X1 + .0, 5.9, 3.3), 0, "Lamp_Inside", CH, .07, "wide", width=5.8)
    for s in (-1, 1): k.sconce((X1 + .9, s * (DW + .02), 1.95), 0, CH, h=.36) if False else None
    # ---- roof sign
    zf = ZR + .38; xs = 3.6
    for y in (-4.6, -2.2, 0.2, 2.6, 5.0): k.tube([(xs - .1, y, zf), (xs - .1, y, zf + 3.6 if abs(y) < 4 else zf + 2.0)], .045, "Metal_Dark", 6); k.tube([(xs - .1, y, zf + 1.6), (xs - 1.7, y, zf)], .03, "Metal_Dark", 5)
    for z in (.45, 2.0): k.tube([(xs - .1, -4.9, zf + z), (xs - .1, 5.4, zf + z)], .04, "Metal_Dark", 6)
    k.letters("PELICAN", 1.25, (xs, .75, zf + 2.75), 0, RD, "@ivory", .2, "wide", neon="Neon_Red", tube=.022, width=7.4, back=True); k.box((.16, 4.7, 1.12), (xs + .02, 1.6, zf + 1.18), "Trim_Aqua", bevel=.05); k.letters("DINER", .74, (xs + .1, 1.6, zf + 1.18), 0, "@ivory", "@navy", .07, "wide", neon="Neon_White", tube=.016, width=4.0)
    k.tube([(xs + .12, 1.6 + a, zf + 1.18 + b) for a, b in rounded_rect(-2.27, 2.27, -.48, .48, .1, 3)], .014, "Neon_Cyan", 5, True); pelican(k, xs + .1, -3.6, zf + .3, 2.05)
    P_ = [(xs + .1, 4.15, zf + 1.95), (xs + .1, 5.6, zf + 1.35), (xs + .1, 5.0, zf + .95), (xs + .1, 4.15, zf + .7)]; A_ = [(5.75, 1.2), (4.2, 1.95), (4.2, 1.5)]  # arrow with bulbs pointing to the door
    k.slab([(5.3, zf + 1.9), (5.75, zf + 1.9), (5.75, zf + .55), (6.05, zf + .55), (5.52, zf - .05), (5.0, zf + .55), (5.3, zf + .55)], xs, xs + .16, "@amber"); [k.cyl(.045, .05, (xs + .18, y, zf + z), "Lamp_Warm", 8, axis="x") for y, z in [(5.52, q) for q in np.linspace(.1, 1.75, 8)] + [(5.25, .42), (5.8, .42)]]; k.tube([(xs, 5.52, zf + .9), (xs, 4.9, zf + .9)], .04, "Metal_Dark", 6)
    k.light("rect", (xs + 1.3, .8, zf + 2.4), 2200, "ff8f7a", 10, 80, (.5, 0, -.8), (8, .5))
    # ---- kitchen house behind
    xb = -6.75; zk = 4.55; W_ = "StuccoOld_White"; k.wall((X0, 10.2), (xb, 10.2), 0, zk, .25, W_, [(2.2, 3.6, 1.2, 2.3, k.o("hung", blind=.5, bars="Metal_White")), (4.6, 6.2, 2.6, 3.4, k.o("louvre"))]); k.wall((xb, 10.2), (xb, -10.2), 0, zk, .25, W_, [(1.4, 2.5, 0, 2.15, k.o("steel", mat="Metal_Red", win=True, sign="n_staff")), (4.0, 5.6, 1.2, 2.3, k.o("hung", ac=True, frame="Trim_White")), (9.8, 10.8, 0, 2.15, k.o("steel", mat="Metal_White", vent=True)), (13.2, 14.6, 1.6, 2.4, k.o("hung", bars="Metal_White")), (16.4, 17.8, 1.6, 2.4, k.o("hung", bars="Metal_White"))]); k.wall((xb, -10.2), (X0, -10.2), 0, zk, .25, W_, [(3.4, 4.5, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_wc")), (5.4, 6.4, 1.5, 2.3, k.o("hung", frame="Trim_White", blind=.9))])
    KP = [(xb, -10.2), (X0 + .1, -10.2), (X0 + .1, 10.2), (xb, 10.2)]; k.flat_roof(KP, zk - .35, .35, .25, W_, cap="Trim_Red"); k.wall((X0 + .1, -10.2), (X0 + .1, 10.2), 3.6, zk, .25, W_); [k.band([(X0, 10.2), (xb, 10.2), (xb, -10.2), (X0, -10.2)], z, .1, .025, RD, False) for z in (3.75, 3.95)]; k.plinth((X0, 10.2), (xb, 10.2), .5, .04, "Concrete_Wall"); k.plinth((xb, 10.2), (xb, -10.2), .5, .04, "Concrete_Wall", [(1.35, 2.55), (9.75, 10.85)]); k.plinth((xb, -10.2), (X0, -10.2), .5, .04, "Concrete_Wall", [(3.35, 4.55)])
    zz = zk - .35; k.rtu((-3.8, 5.6, zz), 90, (2.2, 1.5, 1.2)); k.vent((-2.0, -1.2, zz), "hood", 1.5); k.vent((-2.0, 1.2, zz), "hood", 1.3); k.duct([(xb - .24, -2.6 + .4, 2.9), (xb - .24, -2.2, 5.6)], .5, .42, "Metal_Brushed"); k.box((.46, .54, .5), (xb - .22, -2.2, 2.7), ST, bevel=.02); k.vent((-4.8, -6.4, zz), "stack"); k.vent((-5.6, 1.8, zz), "goose"); k.vent((-1.4, -7.2, zz), "pipe"); k.hatch((-5.0, -4.0, zz)); k.tank((-4.6, -8.3, zz), .65, 1.1, .5, "Metal_White"); k.dish((-6.1, 9.4, zz + .2), 200, .4)
    k.meters((xb, 5.4, 1.1), 180, 1, 3.4); k.gasmeter((xb, .9 + .0, 0), 180); k.downpipe(xb, 9.9, 0, zz, 180); k.downpipe(xb, -9.9, 0, zz, 180); k.ac_split((xb, -4.9 + .4, 2.8), 180); k.bin((xb - .42, 6.3 + .6, 0), 180, "forest"); k.bin((xb - .42, 3.4, 0), 176, "grey"); [k.crate((xb - .35, 2.5, .02 + i * .31), 90 + i * 3, (.4, .6, .3), "@" + c) for i, c in enumerate(("blue", "red", "blue"))]; k.pallet((xb - .62, -5.9, 0), 90, "sacks", .5); k.ladder(xb, -8.8, .3, zk - .1, 180, False); [k.lathe([(.16, 0), (.17, .3), (.12, .36), (.12, .4), (0, .4)], (xb - .3, y, 0), "@steel", 14) for y in (-3.4, -3.8)]
    k.cable((xb - .05, 5.4, 4.3), (xb - .05, -4.4, 4.0), .15); k.pic("n_parking", .45, .6, (-3.2, 10.215, 1.9), 90, thick=.01); k.poster("po_music", (-1.0, -10.215, 1.7), -90, .55); k.poster("po_surf", (-.2, -10.215, 1.72), -90, .55); k.prop("dumpster", (-5.4, 11.0, 0), 90)
    # ---- in front
    k.prop("newspaper_box", (X1 + .95, -2.0, 0), 0); k.prop("newspaper_box", (X1 + .95, -2.6, 0), 0)
    for a, b in ((-8.0, -3.6), (3.6, 8.0)): k.box((.42, b - a, .42), (X1 + .35, (a + b) / 2, .21), "Brick_White", bevel=.02); k.box((.34, b - a - .1, .02), (X1 + .35, (a + b) / 2, .425), "@choco"); [k.plant((X1 + .35 + k.rng.uniform(-.06, .06), y, .3), .55 * k.rng.uniform(.8, 1.25), "@brown", "leafy" if i % 3 else "palm", .08, 9) for i, y in enumerate(np.linspace(a + .25, b - .25, 10))]
    inside(k)


def inside(k):
    k.interior(.8, 6.4, -10.4, 10.4, 3.1, ev_day=9.0, name="diner")
    PW = "Plaster_Warm"; zc = 3.12
    # floor in the shape of the car, ceiling with a cove
    I = inset(FULL + [], .16); k.add([(*p, .024) for p in I], [tuple(range(len(I)))], "Tile_Checker"); k.add([(*p, zc) for p in I], [tuple(range(len(I)))[::-1]], "@ivory"); k.sweep([(-.75, .1), (-.02, -.42), (-.02, -.3), (-.6, .12)], [(x, y, zc) for x, y in FULL], "@ivory", smooth=True); [k.sweep([(-q - .02, -.02), (-q + .02, -.02), (-q + .02, .0), (-q - .02, .0)], [(x, y, zc - .0) for x, y in FULL], CH) for q in (.9, 1.05)]; k.tube([(x - .75 * cos(math.radians(a)), y - .75 * sin(math.radians(a)), zc - .035) for x, y, a in along(FULL, .5, True)], .014, "Neon_Pink", 5)
    # inside of the front wall below the windows
    for P in (LEFT, RIGHT): k.sweep([(-.2, 0), (-.18, 0), (-.18, ZS), (-.2, ZS)], lift3(P, 0), "Tile_Red")
    # back wall with the hatch
    k.wall((X0 + .02, 10.5), (X0 + .02, -10.5), 0, 3.3, .14, "Tile_White", [(8.5, 12.5, 1.12, 1.98, "hole"), (18.0, 18.95, 0, 2.1, k.o("steel", mat="Trim_Red", frame=CH, lamp=False, sign="n_wc"))]) if False else k.wall((X0 + .16, -10.5), (X0 + .16, 10.5), 0, 3.3, .14, "Tile_White", [(8.4, 12.6, 1.12, 1.98, "hole"), (13.4, 14.3, 0, 2.15, "hole"), (1.6, 2.5, 0, 2.1, k.o("steel", mat="Trim_Red", frame=CH, lamp=False, sign="n_wc"))])
    xw = X0 + .165; [k.box((.03, 21, .05), (xw, 0, z), CH) for z in (1.0, 2.2)]; k.box((.02, 21, .16), (xw, 0, 2.3), RD); k.box((.5, 4.4, .05), (X0 + .2, 0, 1.12), ST); k.box((.5, 4.4, .04), (X0 + .2, 0, 1.96), ST)
    for y in (-1.5, -.5, .5, 1.5): k.pendant((X0 + .28, y, 1.95), .22, .1, CH, "cone")
    [k.plate_food((X0 + .28, y, 1.147), f) for y, f in ((-1.7, "burger"), (-1.3, "eggs"), (-.2, "burger"), (.9, "eggs"))]; [k.box((.002, .1, .14), (X0 + .44, y, 1.87), "@paper") for y in (-.9, -.75, .3, 1.2)]
    # kitchen that can be seen through the hatch
    kx = -2.9; k.floor(kx, X0 + .02, -4, 4, "Tile_White", .022); k.quad((kx, -4, 0), (kx, 4, 0), (kx, 4, 3), (kx, -4, 3), "Tile_White"); k.quad((X0, -4, 0), (kx, -4, 0), (kx, -4, 3), (X0, -4, 3), "Tile_White") if False else k.quad((kx, -4, 3), (X0, -4, 3), (X0, -4, 0), (kx, -4, 0), "Tile_White"); k.quad((X0, 4, 3), (kx, 4, 3), (kx, 4, 0), (X0, 4, 0), "Tile_White"); k.ceiling(kx, X0, -4, 4, 3.0, "Plaster_White")
    k.box((.85, 5.0, .9), (kx + .45, 0, .47), ST, bevel=.015); [k.box((.02, .7, .5), (kx + .885, y, .5), "@soot") for y in (-1.8, -.6, .6, 1.8)]; [k.tube([(kx + .92, y - .3, .82), (kx + .92, y + .3, .82)], .012, CH, 5) for y in (-1.8, -.6, .6, 1.8)]; k.add([(kx, -2.6, 2.0), (kx + 1.1, -2.6, 2.0), (kx + 1.1, 2.6, 2.0), (kx, 2.6, 2.0), (kx, -2.6, 2.9), (kx + .5, -2.6, 2.9), (kx + .5, 2.6, 2.9), (kx, 2.6, 2.9)], [(1, 2, 6, 5), (0, 1, 5, 4), (2, 3, 7, 6), (3, 2, 1, 0)], ST)
    [k.cyl(.14, .16, (kx + .45, y, .925), "@silver" if i % 2 else "@soot", 14) for i, y in enumerate((-2.0, -1.4, .2, 1.1))]; k.box((.5, .9, .04), (kx + .45, -.6, .94), "@soot"); [k.cyl(.055, .02, (kx + .35 + (i % 2) * .2, -.9 + i * .15, .96), "@choco", 10) for i in range(5)]; [k.tube([(kx + 1.0, -2.0 + i * .28, 2.05), (kx + 1.0, -2.0 + i * .28, 1.62)], .008, CH, 4) for i in range(9)]; [k.lathe([(0, -.05), (.05, -.04), (.06, 0), (0, 0)], (kx + 1.0, -2.0 + i * .28, 1.62), CH, 8) for i in range(9)]; k.gondola((X0 - .6, 3.95, 0), -90, 1.0, (["can_5", "can_6", "lab_4", "pack_3"], []), 4, 1.8, .35, False, ST, strip=False) if False else None; k.panel_light(1.2, .6, (kx + 1.7, 0, 3.0), light=2600, color="fff0d6", radius=7); k.point("cook", kx + 1.5, .3, .02, 0)
    # back bar
    bx = X0 + .17; k.box((.55, 4.0, .9), (bx + .28, -4.4, .47), ST, bevel=.01); k.box((.55, 2.2, .9), (bx + .28, 1.3 - .0, .47), ST, bevel=.01); k.box((.6, 6.0 + .4, .04), (bx + .3, -3.3, .94), ST); k.box((.6, 4.6, .04), (bx + .3, .1, .94), ST) if False else k.box((.6, 2.3, .04), (bx + .3, 1.3, .94), ST); k.box((.55, 2.2, .9), (bx + .28, -1.2, .47), ST, bevel=.01)
    [k.box((.012, .62, .32), (bx + .565, y, z), "@light") for y in np.arange(-6.0, 2.4, .72) for z in (.3, .68)]
    for y in (-5.6, -5.0): k.box((.36, .42, .62), (bx + .25, y, 1.27), CH, bevel=.03); k.box((.04, .3, .1), (bx + .44, y, 1.48), "@black"); k.lathe([(.05, 0), (.08, .03), (.08, .1), (.05, .15), (.055, .17)], (bx + .36, y, .98), "@choco", 12); k.box((.02, .06, .03), (bx + .45, y + .1, 1.36), "@red")
    k.box((.42, 1.1, .02), (bx + .24, -3.7, .97), CH); [(k.box((.4, 1.05, .012), (bx + .24, -3.7, 1.1 + i * .24), "@light"), [k.lathe([(.12, 0), (.14, .03), (.1, .055), (0, .07)], (bx + .24, -4.05 + j * .35, 1.11 + i * .24 if i else .985), "@" + ("crust", "butter", "melon")[(i + j) % 3], 14) for j in range(3)]) for i in range(2)]; [k.box((.02, .02, .74), (bx + .24 + a * .2, -3.7 + b * .54, 1.34), CH) for a in (-1, 1) for b in (-1, 1)]; k.box((.44, 1.12, .03), (bx + .24, -3.7, 1.71), RD); k.quad((bx + .45, -4.24, .99), (bx + .45, -3.16, .99), (bx + .45, -3.16, 1.7), (bx + .45, -4.24, 1.7), "Glass_Clear")
    for i in range(3): k.box((.14, .16, .42), (bx + .2, .65 + i * .22, 1.17), "@mint", bevel=.03); k.cyl(.045, .15, (bx + .3, .65 + i * .22, .98), CH, 10)
    [k.lathe([(.025, 0), (.032, .1), (.036, .12), (.03, .12), (0, .02)], (bx + .15 + (i // 6) * .1, 1.5 + (i % 6) * .09, .96), "@water", 8) for i in range(12)]
    for i, m in enumerate(("menu_break", "menu_burger", "menu_shake")): k.pic(m, 1.62, .66, (X0 + .3, -1.75 + i * 1.75, 2.72), 0, True, 14, None, .05, CH)
    k.clock((X0 + .17, 5.6 - .1, 2.72), 0, .26, CH, "Neon_Red"); k.pic("chalk", .8, .54, (X0 + .18, 4.95 - .1, 1.6)); k.poster("po_surf", (X0 + .175, 6.6, 1.65), 0, .55, "@dark"); k.poster("po_car", (X0 + .175, 7.5, 1.65), 0, .55, "@dark"); k.poster("po_movie", (X0 + .175, 8.4, 1.65), 0, .55, "@dark"); k.pic("n_wc", .22, .22, (X0 + .18, -7.6, 1.7)); k.letters("eat pie", .34, (X0 + .19, -5.3, 2.72), 0, None, None, 0, "script", neon="Neon_Pink", tube=.012)
    # counter with stools
    cx = 2.75; k.box((.5, 9.4, .98), (cx, -.6, .515), "@crimson"); [k.box((.03, .09, .7), (cx + .262, y, .55), CH) for y in np.linspace(-5.2, 4.0, 47)]; [k.box((.04, 9.4, .05), (cx + .265, -.6, z), CH) for z in (.16, .93)]; k.box((.72, 9.6, .05), (cx + .08, -.6, 1.03), "Marble_White"); k.box((.75, 9.63, .035), (cx + .08, -.6, 1.03), CH); k.tube([(cx + .48, -5.2, .2), (cx + .48, 4.0, .2)], .022, CH, 8); [k.tube([(cx + .25, y, .2), (cx + .48, y, .2)], .014, CH, 5) for y in np.linspace(-5, 3.8, 6)]
    for i in range(9): y = -4.9 + i * 1.05; k.stool((cx + .78, y, .024), .76); k.point(f"seat_{i + 1}", cx + .78, y, .8, 180)
    for i, y in enumerate(np.linspace(-4.6, 3.4, 6)): k.can("can_5", .03, .16, (cx - .1, y, 1.055), 30, neck=(.05, "red")); k.can("can_8", .03, .15, (cx - .1, y + .08, 1.055), 30, neck=(.05, "yellow")); k.box((.1, .07, .1), (cx - .1, y + .2, 1.105), CH); k.box((.09, .06, .09), (cx - .1, y + .2, 1.12), "@white")
    [k.plate_food((cx + .18, y, 1.056), f) for y, f in ((-4.9, "burger"), (-3.8, "coffee"), (-.7, "eggs"), (-.45, "coffee"), (2.4, "pie"))]; k.lathe([(.02, 0), (.11, .01), (.02, .03), (.02, .09), (.14, .1), (.14, .11), (0, .11)], (cx + .05, 1.35, 1.055), CH, 18); [k.lathe([(.05, 0), (.055, .03), (.03, .05), (0, .055)], (cx + .05 + .07 * cos(a), 1.35 + .07 * sin(a), 1.165), "@bread", 9) for a in (0, 2.1, 4.2)]; k.lathe([(.14, .11), (.14, .2), (.1, .27), (.02, .3), (0, .3)], (cx + .05, 1.35, 1.055), "Glass_Clear", 18)
    k.box((.4, .42, .22), (cx, 3.6, 1.17), "Trim_Aqua", bevel=.03); k.pic("s_till", .3, .19, (cx - .21, 3.6, 1.36), 180, True, -15, None, .02, "@dark"); k.point("counter", cx + .95, 3.55, .02, 180); k.point("customer", cx + .95, 3.55, .02, 180); k.point("clerk", cx - .75, 3.2, .02, 0); k.point("waiter", cx - .75, -2.0, .02, 0); k.point("door", X1 + 1.1, 0, 0, 0)
    # booths by the windows
    n = 9
    for s in (-1, 1):
        for i in range(4):
            y = s * (1.72 + .3 + i * 1.78); x = 5.72; yy = y + s * .85; k.booth((x, y, .024), 90 * s, both=i > 0); k.diner_table((x, yy, .024), 90, .66 * 1.0, 1.12) if False else None
            with k.at((x, yy, .024)): k.box((1.15, .68, .035), (0, 0, .745), "@ivory"); k.box((1.17, .7, .026), (0, 0, .742), CH); k.lathe([(.24, 0), (.22, .025), (.05, .06), (.035, .1), (.035, .73)], (0, 0, 0), CH, 14); k.can("can_5", .03, .16, (.48, -.05, .762), 200, neck=(.05, "red")); k.can("can_8", .03, .15, (.48, .04, .762), 200, neck=(.05, "yellow")); k.box((.07, .1, .1), (.49, .15, .81), CH); (i + (s > 0)) % 2 and [k.plate_food((-.2 + q * .1, q * .19, .763), f) for q, f in ((-1, "burger"), (1, "eggs"))]; k.flat("menu_burger", .24, .16, (-.35, .05 * s, .765), 0, True) if (i % 2) else None
            k.pendant((x, yy, zc), .95, .17, RD); n += 1; k.point(f"seat_{n}", x - .1, y + s * .3, .47, 90 * s); n += 1; k.point(f"seat_{n}", x - .1, y + s * 1.46, .47, -90 * s)
        k.booth((5.72, s * (1.72 + .3 + 4 * 1.78), .024), -90 * s)
    k.prop("jukebox", (1.6, 9.7, .024), -45 if False else -90); k.prop("arcade", (1.5, -9.75, .024), 90); k.plant((4.6, 9.75, .024), 1.5, "@red", "palm", .22, 20); k.plant((4.6, -9.75, .024), 1.5, "@red", "palm", .22, 20)
    for y in (-6, -3, 0, 3, 6): k.lathe([(.26, 0), (.26, -.05), (.2, -.09), (0, -.1)][::-1], (4.3, y, zc), "Lamp_Inside", 20); k.lathe([(.27, -.035), (.29, -.03), (.29, 0)], (4.3, y, zc), CH, 20)
    for y in (-7.2, -2.4, 2.4, 7.2): k.light("point", (4.3, y, 2.6), 1050, "ffd6a0", 7, night=False)
    k.light("rect", (1.9, -1.0, 2.9), 1500, "ffdcae", 6, 80, (.1, 0, -1), (.4, 8), night=False); k.light("point", (X1 + .9, 0, 2.5), 500, "ffd6a0", 5)


VIEWS = std_views(22, 14, 7) + [("in_a", (5.0, -8.6, 1.75), (2.4, 4, 1.35), 18, "inside"), ("in_b", (4.4, 3.6, 1.7), (1.0, -2.0, 1.5), 20, "inside"), ("night", (18, -10, 2.0), (3, 0, 3.6), 26, "night")]
