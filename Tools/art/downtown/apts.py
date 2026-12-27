"""Apartments of team downtown: apt_modern_a, apt_modern_b, apt_courtyard.   blender ... --python apts.py -- [ids] [--views=front,street] [--nopic]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dt import *


# ---------------------------------------------------------------- goods behind shop windows (facade frame: room x -d..0, y 0..w)
def fit_laundry(k, w, d, h):
    n = int((w - .3) / .74)
    for i in range(n):
        y = .15 + .37 + i * .74; k.box((.72, .7, .98), (-d + .4, y, .5), "@lgrey", bevel=.015); k.pic("washer", .68, .94, (-d + .765, y, .5)); k.box((.72, .7, .98), (-d + .4, y, 1.52), "@white", bevel=.015); k.pic("washer", .68, .94, (-d + .765, y, 1.52))
    k.box((.9, w * .4, .05), (-d + 1.9, w * .38, .88), "@white", bevel=.01); [k.box((.05, .05, .86), (-d + 1.9 + a * .38, w * .38 + b * w * .17, .43), "@steel") for a in (-1, 1) for b in (-1, 1)]
    for i, c in enumerate(("@white", "@rose", "@sky", "@yellow", "@mint")): k.box((.3, .28, .06 + .02 * (i % 3)), (-d + 1.8 + .22 * (i % 2), w * .26 + i * .33, .95), c, bevel=.02)
    for i in range(3): k.chair((-.75, w * .55 + i * .55, .01), 180, "plastic", "@orange")
    [k.lathe([(.2, 0), (.27, .35), (.28, .36), (.25, .36), (.19, .03), (0, .03)], (-1.0, .5 + i * .62, .01), c, 14) for i, c in enumerate(("@turq", "@yellow"))]; k.pic("poster2", .6, .9, (-d + 1.2, .02, 2.2), 90); k.pic("hours", .3, .45, (-.02, w - .4, 1.6))


def fit_bakery(k, w, d, h):
    k.pic("bread", min(w - .4, 3.4), 1.7, (-d + .03, w * .5, 1.75)); y0, y1 = w * .12, w * .88; k.box((.65, y1 - y0, .95), (-d + 1.3, (y0 + y1) / 2, .48), "@wood", bevel=.02); k.box((.72, y1 - y0 + .08, .04), (-d + 1.3, (y0 + y1) / 2, .97), "@ivory", bevel=.01)
    k.quad((-d + 1.6, y0, .97), (-d + 1.6, y1, .97), (-d + 1.45, y1, 1.36), (-d + 1.45, y0, 1.36), k.P["clear"]); k.box((.36, y1 - y0, .03), (-d + 1.28, (y0 + y1) / 2, 1.36), "@steel")
    for i in range(int((y1 - y0) / .17)): k.lathe([(0, 0), (.06, .01), (.075, .04), (.05, .075), (0, .085)], (-d + 1.35 + .1 * (i % 2), y0 + .1 + i * .17, 1.0), ("@tan", "@terra", "@wood", "@pink", "@dbrown")[i % 5], 8)
    [(k.tube([(-1.7, w * (i + .5) / 3, h), (-1.7, w * (i + .5) / 3, 2.4)], .008, "@black", 4), k.lathe([(.17, 2.2), (.13, 2.34), (.03, 2.4)], (-1.7, w * (i + .5) / 3, 0), "@terra", 14), k.cyl(.12, .02, (-1.7, w * (i + .5) / 3, 2.215), "Lamp_Inside", 12)) for i in range(3)]
    k.box((.34, w - .5, .04), (-.42, w / 2, 1.0), "@wood", bevel=.01); [(k.cyl(.16, .05, (-.85, .5 + i * .8, .72), "@dwood", 12), k.cyl(.02, .72, (-.85, .5 + i * .8, 0), "@black", 6), k.cyl(.17, .02, (-.85, .5 + i * .8, .01), "@black", 12)) for i in range(int((w - .6) / .8))]
    k.pic("menu", .7, 1.05, (-d + 1.4, .02, 2.0), 90); k.plant("fern", (-.42, w - .5, 1.02), .35, (.09, .14, "@terra")); [k.cyl(.05, .06, (-.42, .6 + i * .9, 1.02), "@white", 8) for i in range(int(w / .9) - 1)]


def fit_barber(k, w, d, h):
    n = max(2, int(w / 1.7))
    for i in range(n):
        y = w * (i + .5) / n; k.quad((-d + .06, y - .5, 1.0), (-d + .06, y + .5, 1.0), (-d + .06, y + .5, 2.2), (-d + .06, y - .5, 2.2), "@glassb"); k.box((.04, 1.1, 1.3), (-d + .03, y, 1.6), "@gold"); k.box((.4, 1.2, .06), (-d + .22, y, .92), "@ivory", bevel=.01); [k.cyl(.03, .16 + .05 * (j % 3), (-d + .2, y - .4 + j * .13, .95), ("@red", "@navy", "@white", "@gold", "@teal")[j % 5], 8) for j in range(6)]
        with k.at((-d + 1.5, y, 0), 180): k.cyl(.3, .05, (0, 0, .01), "@chrome", 16); k.cyl(.07, .45, (0, 0, .05), "@chrome", 10); k.box((.56, .56, .14), (0, 0, .55), "@red", bevel=.04); k.box((.14, .54, .62), (-.27, 0, .92), "@red", bevel=.05); k.box((.1, .28, .18), (-.3, 0, 1.33), "@red", bevel=.04); [k.box((.42, .07, .06), (0, q * .32, .8), "@chrome", bevel=.015) for q in (-1, 1)]; k.box((.3, .4, .04), (.42, 0, .2), "@chrome")
    k.box((.6, 1.6, .42), (-.75, w * .3, .22), "@dbrown", bevel=.06); k.pic("poster1", .55, .82, (-d + 1.3, .02, 1.9), 90); k.pic("art1", .7, .7, (-1.6, w - .02, 1.9), -90, "@black"); k.plant("snake", (-.5, w - .4, .01), .8, (.17, .3, "@white"))


def fit_lobby(k, w, d, h, art="mural", desk=True, lift=True, sofa="@teal"):
    y = w * .5
    if desk: k.box((.6, min(2.6, w * .4), 1.05), (-d + 1.1, y, .53), "@dwood", bevel=.03); k.box((.75, min(2.8, w * .43), .05), (-d + 1.1, y, 1.08), "@ivory", bevel=.012); k.box((.03, .5, .32), (-d + 1.0, y + .4, 1.3), "@black", bevel=.01)
    if art: W = min(3.4, w * .5); k.pic(art, W, W * (.34 if art == "mural" else 1), (-d + .04, y, 2.1), 0, "@black")
    if lift: k.pic("elevator", 1.3, 2.2, (-d + .03, w * .12 + .3, 1.1)); k.box((.02, .1, .2), (-d + .03, w * .12 + 1.1, 1.1), "@chrome")
    k.chair((-1.1, w * .78, .01), 200, "sofa", sofa) if w > 4 else k.bench((-1, w * .75, .01), 180, 1.2); k.table((-.75, w * .78 - 1.3 if w > 5 else w * .4, .01), .3, .45); k.plant("palm", (-.6, w - .5, .01), 1.5, (.24, .4, "@white")); k.pic("mail", 1.6, .8, (-d + 1.2, w - .02, 1.4), -90)


def loggia(k, mat, wood, depth, rail="glass", railmat="Metal_Dark", items=None, ac=True, win="slide", gl="Glass_Store"):
    """Deep balcony cut into the volume: opening function for facade(rev=depth)."""
    def f(k, w, h, t):
        with k.at((0, depth, 0)):
            dw = min(2.4, w * .5); left = k.rng.random() < .5; a = .35 if left else w - .35 - dw; b = (a + dw + .5, w - .35) if left else (.35, a - .5); ops = [(a, a + dw, .02, 2.3, k.win("Metal_Dark", n=2, sill=False, y=.1, slide=True))]
            if b[1] - b[0] > .7: ops.append((*b, .9, 2.3, k.win("Metal_Dark", y=.1)))
            k.facade((0, 0), (w, 0), 0, h, mat, ops, .16); k.quad((0, -depth + .02, h - .015), (0, 0, h - .015), (w, 0, h - .015), (w, -depth + .02, h - .015), wood)
            with k.out():
                k.lamp_wall(a - .2 if left else a + dw + .2, 2.0, "cyl"); k.balcony(w, depth - .12, rail=None, items=items, ac=ac and k.rng.random() < .55); u = k.rng.random(); [k.towel((depth - .07, 0), (depth - .07, w), 1.07, .15 + .7 * u, .6)] if u < .4 else None
        z = 1.05
        if rail == "glass": k.box((w, .05, .04), (w / 2, .07, z), railmat); k.box((w, .07, .1), (w / 2, .07, .05), railmat); n = max(1, round(w / 1.4)); [k.quad((w * i / n + .012, .07, .1), (w * (i + 1) / n - .012, .07, .1), (w * (i + 1) / n - .012, .07, z - .02), (w * i / n + .012, .07, z - .02), gl) for i in range(n)]; [k.box((.035, .04, z), (w * i / n, .07, z / 2), railmat) for i in range(1, n)]
        elif rail == "bars": [k.box((w, .04, .04), (w / 2, .07, q), railmat) for q in (.1, z)]; m = int(w / .12); [k.box((.016, .016, z - .1), (w * (i + .5) / m, .07, z / 2 + .05), railmat, faces="xXyY") for i in range(m)]
        elif rail == "solid": k.box((w, .16, .78), (w / 2, .09, .39), mat); k.box((w, .05, .05), (w / 2, .09, 1.05), railmat); [k.box((.04, .04, .28), (w * q, .09, .91), railmat) for q in (.02, .25, .5, .75, .98)]
        elif rail == "slats": n = int(w / .1); [k.box((.05, .035, 1.0), (w * (i + .5) / n, .06, .52), wood, faces="xXyYZ") for i in range(n)]; k.box((w, .07, .05), (w / 2, .06, 1.05), railmat)
    return f


# ================================================================ APARTMENTS A: cream frame with loggias, timber screens, laundry + bakery
def apt_modern_a():
    k = DT("apt_modern_a"); g = k.rng; k.P.update(frame="Metal_Dark", metal="Metal_Dark"); C, T, W, S, D = "Stucco_Cream", "Stucco_Terracotta", "Wood_Teak", "Concrete_Smooth", "Metal_Dark"
    Z = [4.0 + 3.1 * i for i in range(6)]; R = Z[5]                            # floors 1..5 and the roof 19.5
    # ---- left volume: a cream picture frame, 3 bays of loggias, y -14..1.4, front at x = 9
    X0, X1 = -9, 9; ya, yb = -14, 1.6; ops = []; bw = (yb - ya - .4 * 4) / 3
    for f in range(5):
        for b in range(3): u = .4 + b * (bw + .4); ops.append((u, u + bw, Z[f] - Z[0] + .32, Z[f] - Z[0] + 3.0, loggia(k, T if (f + b) % 3 == 1 else C, W, 1.9, "glass" if (f + b) % 2 else "slats")))
    k.facade((X1, ya), (X1, yb), Z[0], R, C, ops, 1.9); top = R + .9
    k.box((.5, yb - ya + .16, .1), (X1 - .2, (ya + yb) / 2, Z[0] - .05), S, bevel=.02)
    for a, b, c in (((.45, yb - ya + .3, .42), (ya + yb) / 2, Z[0] + .1), ((.45, yb - ya + .3, .42), (ya + yb) / 2, R + .74), ((.45, .42, R - Z[0] + 1.06), ya + .06, (R + Z[0]) / 2 + .42), ((.45, .42, R - Z[0] + 1.06), yb - .06, (R + Z[0]) / 2 + .42)): k.box(a, (X1 + .2, b, c), C, bevel=.03)
    # ---- right volume: terracotta, set back, with timber slat screens; y 3.4..14
    XR = 7.6; yc = 3.6; ops = []
    for f in range(4):
        z = Z[f] - Z[0]
        for b, (u0, u1) in enumerate(((.55, 3.1), (4.0, 6.4), (7.3, 9.85))): ops.append((u0, u1, z + .35, z + 2.85, k.win(n=2, y=.24, slide=True) if (f * 2 + b) % 4 else k.win(n=3, y=.24, transom=.5)))
    k.facade((XR, yc), (XR, 14), Z[0], Z[4], T, ops, .34, S)
    with k.face((XR, yc), (XR, 14), Z[0]):
        for f in range(4):
            for b, c in enumerate((1.825, 5.2, 8.575)):
                z = f * 3.1; sh = [-1.32, 1.32, 0, -.9, 1.32][(f * 3 + b * 2) % 5]; k.box((.06, 3.1, .07), (.12, c, z + 2.98), D); k.box((.06, 3.1, .05), (.12, c, z + .2), D)
                if (f + b) % 4 != 3:                                              # sliding screen
                    y0 = c + sh * .62; n = 14; [k.box((.05, .055, 2.7), (.14, y0 - .75 + 1.5 * (i + .5) / n, z + 1.59), W, faces="XxyY") for i in range(n)]; [k.box((.03, 1.52, .07), (.105, y0, z + q), D) for q in (.35, 1.6, 2.85)]
                if f and b != 1: k.box((.95, 2.7, .09), (.47, c, z + .06), S, bevel=.015); k.railing([(.03, c - 1.33, z + .1), (.92, c - 1.33, z + .1), (.92, c + 1.33, z + .1), (.03, c + 1.33, z + .1)], 1.0, D, "bars", .13, r=.018); k.plant(g.choice(("flower", "fern", "palm")), (.6, c + g.choice((-1, 1)), z + .1), g.uniform(.5, .8), (.17, .3, g.choice(POTS))); g.random() < .6 and k.towel((.92, c - 1.3), (.92, c + 1.3), z + 1.1, .35, .55)
    # ---- stair slot between the volumes, glazed, lit landings
    XS = 6.6; k.facade((XS, yb), (XS, yc), 0, R + 1.6, C, [(.3, yc - yb - .3, z + .25, z + 2.9, k.win(n=1, y=.12, transom=.8, sill=False)) for z in [q for q in Z[:5]]], .2)
    for z in Z[:5]: k.box((.05, .5, .06), (XS + .05, (yb + yc) / 2, z + .1), "Lamp_Warm")
    k.facade((X1, yb), (XS, yb), Z[0], top, C); k.facade((XS, yc), (XR, yc), Z[0], Z[4] + 1, T); k.box((XS + 7.0, 2.4, .25), ((XS - 7) / 2 + .1, (yb + yc) / 2, R + 1.7), S, bevel=.03); k.block(-7, XS, yb, yc, R, R + 1.6, C)
    # ---- top floor of the right part: set-back glass room with a pergola terrace
    XT = 3.6; k.facade((XT, yc), (XT, 14), Z[4], R, C, [(.6, 3.6, .05, 2.5, k.win(n=3, y=.12, sill=False, slide=True)), (4.4, 5.6, .9, 2.4, k.win(y=.12)), (6.4, 9.6, .05, 2.5, k.win(n=3, y=.12, sill=False, slide=True))], .2)
    k.prism([(XT - .02, yc), (XR, yc), (XR, 14), (XT - .02, 14)], Z[4] - .1, Z[4] + .02, "Wood_Teak"); k.parapet([(XT, yc - .01), (XR, yc - .01), (XR, 14), (XT, 14)], Z[4], .55, T, .2, S); k.railing([(XR - .1, yc + .1, Z[4] + .62), (XR - .1, 13.9, Z[4] + .62), (XT + .2, 13.9, Z[4] + .62)], .5, D, "horizontal")
    [k.box((.12, .12, 2.55), (XR - .45, y, Z[4] + 1.27), W, bevel=.008) for y in (yc + .5, 8.8, 13.5)]; k.box((.1, 10.2, .2), (XR - .45, 8.8, Z[4] + 2.6), W); [k.box((XR - XT + .3, .06, .16), ((XR + XT) / 2 - .1, yc + .4 + i * .42, Z[4] + 2.76), W, faces="zZXyY") for i in range(24)]
    with k.at((XT, yc, Z[4] + .02)):
        k.chair((2.0, 2.0, 0), -20, "sofa", "@teal"); k.chair((2.6, 4.2, 0), 160, "lounge", "@cream"); k.table((2.9, 3.0, 0), .4, .42); k.table((2.0, 7.4, 0), .55, .74); [k.chair((2.0 + .9 * cos(a), 7.4 + .9 * sin(a), 0), math.degrees(a) + 180) for a in (0, 1.57, 3.14, 4.71)]; k.planter(2.4, .5, .5, (3.55, 1.6, 0), "@white", ("bush", "fern", "flower"), size=.7); k.planter(3.4, .5, .5, (3.55, 8.2, 0), "@white", ("palm", "fern", "flower", "bush"), size=.9); k.plant("tree", (.7, 9.6, 0), 2.1, (.33, .5, "@dgrey"))
        [k.tube([(.1, y, 2.5), (1.9, y + .6, 2.25), (3.4, y + 1.2, 2.5)], .006, "@black", 3) for y in (.6, 4.6, 8.2)]; [k.cyl(.035, .07, (.1 + 3.3 * t, y + 1.2 * t, 2.5 - .27 * (1 - (2 * t - 1)**2) - .08), "Lamp_Warm", 6) for y in (.6, 4.6, 8.2) for t in np.linspace(.08, .92, 7)]
    # ---- sides
    def side(L, y_, floors, mat, flip):
        o = []
        for f in range(floors):
            z = Z[f] - Z[0]
            for i, (u, w, a, h) in enumerate(((1.4, 1.6, .9, 1.45), (4.4, .7, 1.4, .9), (6.4, 1.6, .9, 1.45), (9.6, 1.6, .9, 1.45), (12.2, .7, 1.4, .9), (14.4, 1.7, .9, 1.45))):
                u = L - u - w if flip else u
                if u + w < L - .3: o.append((u, u + w, z + a, z + a + h, k.jalousie("@white") if w < 1 else k.win("Metal_Dark", n=2, slide=True) if (i + f) % 3 else k.shutter(W)))
        return o
    k.facade((X0, ya), (X1, ya), 0, R, C, [(u0, u1, v0 + Z[0], v1 + Z[0], fn) for u0, u1, v0, v1, fn in side(18, 0, 5, C, False)] + [(5.2, 6.2, 0, 2.2, k.door("@grey")), (7.4, 9.0, 1.2, 2.4, k.louvers("@lgrey")), (2, 4.0, 1.3, 2.4, k.win(n=2, bars=5))], .24)
    o = side(XR - X0, 0, 4, T, True); k.facade((XR, 14), (X0, 14), 0, Z[4], T, [(u0, u1, v0 + Z[0], v1 + Z[0], fn) for u0, u1, v0, v1, fn in o] + [(1.2, 3.4, .45, 3.0, k.win(n=2, y=.12)), (12.2, 13.2, 0, 2.2, k.door("@grey"))], .24); k.facade((XT, 14), (X0, 14), Z[4], R, C, [(1.6, 3.2, .9, 2.35, k.win(n=2)), (6.0, 6.8, 1.4, 2.3, k.jalousie("@white")), (9, 10.6, .9, 2.35, k.win(n=2))], .24)
    for (a, b, L, ys, fl) in (((X0, ya), (X1, ya), 18, (3.6, 8.7, 11.9), 5), ((XR, 14), (X0, 14), XR + 9, (5.2, 9.6), 4)):
        with k.face(a, b):
            for f in range(fl):
                for i, y in enumerate(ys):
                    if (f * 2 + i) % 3 != 1: k.ac((0, y, Z[f] + .35), pipe=.5)
                    k.vent(y + .1, Z[f] + 2.75, .3, .18, "@white")
            for y in (.25, L - .5): k.pipe(y, 0, R - .3 if fl == 5 or y > 5 else Z[4] - .2, "@cream" if fl == 5 else "@terra", .05)
            k.conduit([(.04, 5.0, 3.1), (.04, 5.0, Z[4] + 2)], .018); [k.conduit([(.04, 5.0, z + 2.6), (.04, 9.2, z + 2.6)], .012) for z in Z[:4]]; k.lamp_wall(5.7 if fl == 5 else 12.7, 2.6, "bulk"); k.box((.05, L, .5), (.02, L / 2, .25), S)
    with k.face((X0, ya), (X1, ya)): k.ladder(.9, 3, R + .85, "@steel"); k.meters(10.4, 1.5, 6, 2); k.fusebox(12.6); k.camera(4.8, 3.2, 40); k.pic("deliver", .5, .25, (.01, 4.8, 1.6)); k.prop("dumpster", (1.0, 14.9, 0), 0)
    # ---- back: gallery balconies, laundry, garage gate
    ops = [(u, u + 1.0, Z[f] + .06, Z[f] + 2.2, k.door(("Metal_Dark",)[0], "@white", "panel")) for f in range(5) for u in (3.2, 11.0, 17.0, 24.6) if not (f == 4 and u < 0)]; ops += [(u, u + 1.4, Z[f] + .95, Z[f] + 2.2, k.jalousie("@white") if (f + int(u)) % 2 else k.win("Metal_Dark", n=2)) for f in range(5) for u in (1.2, 5.2, 8.8, 12.9, 18.9, 22.4)]
    ops += [(4.0, 8.6, 0, 2.7, k.roller("Metal_Dark")), (11, 12.1, 0, 2.2, k.door("@grey")), (14, 16.4, .9, 2.4, k.win(n=3, bars=6)), (19.4, 21.6, .3, 2.6, k.louvers("@lgrey")), (24, 25, 0, 2.2, k.door("@grey"))]
    k.facade((X0, 14), (X0, ya), 0, R, C, ops, .22)
    with k.face((X0, 14), (X0, ya)):
        for f in range(5):
            z = Z[f]; k.box((1.25, 27.4, .16), (.62, 14, z - .03), S, bevel=.02); [k.box((1.1, .14, .22), (.55, y, z - .2), S) for y in (1, 7.5, 14, 20.5, 27)]; k.railing([(.03, .4, z + .05), (1.18, .4, z + .05), (1.18, 27.6, z + .05), (.03, 27.6, z + .05)], 1.02, D, "bars", .15, r=.018)
            for y in (2.6, 10.2, 16.2, 23.9): k.lamp_wall(y, z + 2.25, "bulk"); k.box((.4, .7, .012), (.4, y + 1.1, z + .06), g.choice(("@brick", "@dgreen", "@dgrey", "@tan")))
            for y in g.sample([2, 4.8, 7.2, 9.6, 13.7, 15.7, 18.8, 21, 23.2, 26.2], 5):
                q = g.random()
                if q < .3: k.plant(g.choice(("palm", "snake", "fern", "flower", "cactus")), (.62, y, z + .05), g.uniform(.45, .75), (.16, .28, g.choice(POTS)))
                elif q < .5: k.chair((.55, y, z + .05), g.uniform(-30, 30))
                elif q < .62: k.bike((.9, y, z + .05), 90)
                elif q < .85: k.towel((1.18, .4), (1.18, 27.6), z + 1.07, y / 28, .6)
                else: k.ac((0, y, z + .1), bracket=False)
        k.washline((.9, 8.6), (.9, 10.9), Z[1] + 1.8, 4); k.washline((.9, 18.5), (.9, 21), Z[3] + 1.8, 5); [k.pipe(y, 0, R, "@cream", .055, .08) for y in (.2, 13.8, 27.8)]; k.box((.05, 28, .5), (.02, 14, .25), S); k.lamp_wall(6.3, 3.1, "goose"); k.lamp_wall(11.5, 2.6, "bulk"); k.fusebox(17.6); k.bin(.5, 13.1, "@dgreen", 0); k.bin(.5, 22.4, "@blue"); k.bin(.5, 23.1, "@dgreen", 6); k.pic("private", .6, .3, (.01, 9.2, 1.7)); k.camera(9.4, 3.3, -30); [k.bollard(.7, y) for y in (3.6, 9.0)]
    # ---- ground floor front, set back under the volumes, columns
    XG = 7.5; zs = Z[0] - .004
    k.facade((XG, ya + .02), (XG, yb), 0, Z[0], S, [(.35, 6.9, .02, 3.1, k.shopfront(fit_laundry, 5.2, D, .45, "@navy", wall="@mint", floor="@lgrey")), (7.6, 14.9, .02, 3.1, k.shopfront(fit_bakery, .4, D, .45, "@terra2", wall="@peach", floor="@terra"))], .2)
    k.quad((XG, ya, zs), (XG, yb, zs), (X1, yb, zs), (X1, ya, zs), W); k.facade((X1, ya), (X1, ya + .01), 0, Z[0], S)
    k.facade((XG, yb), (XS, yb), 0, Z[0], S); k.facade((XS, yc), (7.0, yc), 0, Z[0], S); k.facade((XS, yc), (XT, yc), Z[4], R, C)
    k.facade((X1, ya + .22), (XG, ya + .22), 0, Z[0], S); k.quad((X1, ya, 0), (X1, ya + .22, 0), (X1, ya + .22, Z[0]), (X1, ya, Z[0]), C)
    for y in (-13.7, -8.6, -3.5, 1.3): k.cyl(.23, Z[0] - .05, (X1 - .4, y, 0), S, 22, caps=False); k.cyl(.27, .12, (X1 - .4, y, 0), D, 22); k.cyl(.27, .08, (X1 - .4, y, Z[0] - .14), D, 22)
    with k.face((XG, ya), (XG, yb)):
        k.sign("Sign_DT_Laundry", 5.2, .7, (.12, 3.6, 3.5)); k.sign("Sign_DT_Bakery", 4.2, .7, (.12, 11.2, 3.5)); [k.cyl(.07, .03, (.75, y, 3.92), "Lamp_Warm", 12) for y in (1, 3, 5, 7.2, 9.2, 11.2, 13.4, 15)]; k.pic("open", .5, .25, (-.05, 4.6, 1.5)); k.prop("patio_set", (2.7, 9.6, 0), 10); k.prop("patio_set", (2.7, 13.2, 0), -20); k.box((.05, .62, .92), (1.1, 8.45, .52), "@dwood", yaw=12); k.pic("menu", .56, .84, (1.13, 8.456, .54), 12)
        k.planter(1.5, .42, .45, (1.1, 5.0, 0), "@dgrey", ("snake", "fern"), step=.32, size=.55); k.lamp_wall(7.2, 2.3, "box"); k.lamp_wall(.12, 2.3, "box"); k.plant("tree", (1.15, 14.9, 0), 2.0, (.3, .5, "@terra")); k.awning(6.6, .01, .01, (0, 0, -5), "Wood_Teak") if 0 else None
        k.box((.35, .55, .8), (.2, 7.24, .4), "@red", bevel=.02); k.pic("news", .34, .5, (.38, 7.24, .55))
    k.awning(7.4, 1.35, .45, (XG + .05, -2.75, 3.12), "Wood_Teak") if 0 else None
    # lobby and right part of the ground floor
    k.facade((XS, yb), (XS, yc), 0, Z[0], C, [(.25, yc - yb - .25, .01, 2.7, k.door("Metal_Dark", None, "glass", transom=.45))], .2)
    XQ = 7.0; k.facade((XQ, yc), (XQ, 14), 0, Z[0], S, [(.5, 5.6, .02, 3.1, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, "mural", sofa="@coral"), None, D, .3, "@dgrey", wall="@ivory", floor="@sand")), (6.6, 10.0, 0, 2.7, k.roller("Wood_Teak"))], .22)
    k.quad((XQ, yc, zs), (XQ, 14, zs), (XR, 14, zs), (XR, yc, zs), W); k.facade((XQ, 14), (XR, 14), 0, 0.01, S); k.facade((XR, yc), (XQ, yc), 0, Z[0], S) if 0 else None
    k.facade((XQ, 14 - .2), (XR, 14 - .2), 0, Z[0], S); k.quad((XR, 13.8, 0), (XR, 14, 0), (XR, 14, Z[0]), (XR, 13.8, Z[0]), T)
    k.box((2.1, yc - yb + 1.6, .16), (XS + 1.05 + .9, (yb + yc) / 2 + .2, 3.0), D, bevel=.02); k.box((1.9, yc - yb + 1.4, .02), (XS + 1.95, (yb + yc) / 2 + .2, 2.915), W); [k.cyl(.08, .02, (XS + 2 + a, (yb + yc) / 2 + b, 2.895), "Lamp_Warm", 14) for a in (-.6, .6) for b in (-.6, .9)]
    k.text("1420", .42, (XS + 3.06, (yb + yc) / 2 + .2, 3.12), "@white", depth=.05)
    with k.face((XQ, yc), (XQ, 14)): k.pic("intercom", .22, .42, (.012, .22, 1.45)); k.lamp_wall(6.1, 2.4, "box"); k.lamp_wall(10.2, 2.4, "box"); k.planter(4.6, .5, .5, (.55, 3.0, 0), S, ("fern", "agave", "bush", "snake"), size=.6, step=.42); k.pic("private", .5, .25, (.012, 6.1, 1.6)); [k.bollard(.5, y, D, .7, .06) for y in (6.35, 10.25)]
    k.mat_(XS + .9, (yb + yc) / 2, 1.4, .8, "@char")
    # ---- roofs
    G = "Roof_Gravel"; k.quad((X0, ya, R), (X1, ya, R), (X1, yb, R), (X0, yb, R), G); k.quad((X0, yb, R), (XT, yb, R), (XT, 14, R), (X0, 14, R), G); k.parapet([(X0, ya), (X1, ya), (X1, yb), (XT, yb), (XT, 14), (X0, 14)], R, .85, C, .25, S)
    k.rooftop(-7.5, 7, -12.5, 0, R, 3, "@lgrey"); k.tank((-6.6, 11.5, R), .9, 1.5, "@white"); k.solar(-1.2, 9.0, R, 2, 6); k.mast((-7.9, -12.8, R), 5, .045); k.stairhead((-4.6, 5.6, R), 2.4, 3, 2.4, C, 0, S); [k.dish((-8.2, y, R + .4), g.uniform(150, 210), .36) for y in (-9, -5.5, 8.2)]
    k.point("door", XS + 1.2, (yb + yc) / 2, 0); k.point("shop_laundry", XG + 1.2, ya + 5.75, 0); k.point("shop_bakery", XG + 1.2, ya + 8.55, 0); k.point("garage", XQ + 2.5, yc + 8.3, 0)
    k.light("rect", (XS + 2, (yb + yc) / 2, 2.85), 900, "ffd9a0", 7, size=(1.4, 1.4)); k.light("rect", (X1 - .6, -10.4, 3.85), 1000, "e8f0ff", 9, size=(4, .4)); k.light("rect", (X1 - .6, -2.8, 3.85), 1000, "ffcf90", 9, size=(4, .4)); k.light("point", (XT + 2, 9, Z[4] + 2.2), 500, "ffcf90", 8)
    k.person(XS + 1.6, 3.0); k.person(10.2, -7.5)
    k.done([("front", (38, -20, 13), (0, 0, 9.3), 34), ("street", (21, 14, 1.7), (6, -4, 5.4), 24), ("back", (-36, 22, 15), (0, 0, 8.6), 34), ("close", (15.5, -9.5, 1.7), (6, -2.5, 2.6), 24), ("roof", (20, 26, 30), (0, 3, 17), 34), ("night", (24, 13, 2.4), (6, -2, 6.5), 24, 1)])


# ================================================================ APARTMENTS B: shifted white cubes, coloured recesses, open coral stair, barber, carport
def recess(k, color, floors, fh, depth, slab="Stucco_White", rail="glass", W="Metal_Dark"):
    """Coloured recess over several floors with a balcony in each."""
    def f(k, w, h, t):
        for q in range(floors):
            z = q * fh
            with k.at((0, depth, z)):
                H = min(fh, h - z); dw = min(2.6, w * .55); a = .3 if q % 2 else w - .3 - dw; b = (a + dw + .4, w - .3) if q % 2 else (.3, a - .4); ops = [(a, a + dw, .05, 2.4, k.win(W, n=2, sill=False, y=.1, slide=True))] + ([(*b, .9, 2.4, k.win(W, y=.1))] if b[1] - b[0] > .7 else [])
                k.facade((0, 0), (w, 0), 0, H, color, ops, .15)
                with k.out(): k.balcony(w, depth - .12, ac=k.rng.random() < .3); k.lamp_wall(a - .16 if q % 2 == 0 else a + dw + .16, 2.05, "cyl"); [k.towel((depth - .08, 0), (depth - .08, w), 1.04, .2 + .6 * k.rng.random(), .6)] if k.rng.random() < .35 else None
            if q: k.box((w, depth, .18), (w / 2, depth / 2, z - .07), slab, bevel=.015)
            y = .08; r = rail if isinstance(rail, str) else rail[q]
            if r == "glass": k.box((w, .05, .04), (w / 2, y, z + 1.04), W); k.box((w, .06, .08), (w / 2, y, z + .06), W); n = max(1, round(w / 1.5)); [k.quad((w * i / n + .012, y, z + .1), (w * (i + 1) / n - .012, y, z + .1), (w * (i + 1) / n - .012, y, z + 1.02), (w * i / n + .012, y, z + 1.02), "Glass_Store") for i in range(n)]
            else: [k.box((w, .04, .045), (w / 2, y, z + v), W) for v in (.12, 1.04)]; m = int(w / .12); [k.box((.016, .016, .9), (w * (i + .5) / m, y, z + .58), W, faces="xXyY") for i in range(m)]
    return f


def apt_modern_b():
    k = DT("apt_modern_b"); g = k.rng; D, W, S = "Metal_Dark", "Stucco_White", "Concrete_Smooth"; k.P.update(frame=D, metal="@lgrey"); CO, YE, TE = "Stucco_Coral", "Stucco_Butter", "Stucco_Teal"
    Z = [3.6 + 3.2 * i for i in range(5)]; R = Z[4]; sq = lambda c=None, **q: k.win(D, n=1, sill=False, y=.24, **q)
    def lid(x0, x1, y0, y1, z, m=W): k.quad((x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), m)
    # A floors 1-2
    ax, by = 8.2, .5; k.facade((ax, -12), (ax, by), Z[0], Z[2], W, [(1.0, 6.4, .35, 6.05, recess(k, CO, 2, 3.2, 1.7, W, ("glass", "bars"))), (7.6, 9.0, .9, 2.3, sq()), (9.9, 11.6, .9, 2.3, sq()), (7.6, 11.6, 4.1, 5.5, k.win(D, n=3, y=.24, sill=False))], 1.7 if 0 else .3, CO) if 0 else None
    def front(x, y0, y1, z0, z1, rec, punch, colr):
        """Front wall whose big recess (depth 1.7) and small windows need different reveals: split at the recess edge."""
        u0, u1 = rec[0], rec[1]; k.facade((x, y0), (x, y0 + u1 + .5), z0, z1, W, [(u0, u1, rec[2], rec[3], rec[4])], 1.7, colr); k.facade((x, y0 + u1 + .5), (x, y1), z0, z1, W, [(a - u1 - .5, b - u1 - .5, c, d, f) for a, b, c, d, f in punch], .3, colr)
    front(ax, -12, by, Z[0], Z[2], (.7, 6.2, .3, 6.0, recess(k, CO, 2, 3.2, 1.7, W, ("glass", "bars"))), [(7.5, 9.0, .9, 2.4, sq()), (9.9, 11.4, .3, 2.6, sq()), (7.5, 11.4, 4.3, 5.7, k.win(D, n=3, y=.24, sill=False))], CO)
    # B floors 3-4, pushed 1.3 m forward and to the right
    bx = 9.5; front(bx, -10.4, by, Z[2], Z[4] + .7, (.6, 5.4, .3, 6.0, recess(k, TE, 2, 3.2, 1.7, W, ("bars", "glass"))), [(6.5, 7.6, .9, 2.0, sq()), (8.4, 10.1, .3, 2.6, sq()), (6.5, 8.2, 3.6, 5.8, sq()), (8.9, 10.1, 4.4, 5.6, sq())], TE); lid(ax, bx, -10.4, by, Z[2])
    # C floor 1, D floors 2-3, E floor 4 on the other side of the stair
    c0, cx, dx, ex, dy = 3.9, 9.2, 7.2, 4.4, 10.4
    front(cx, c0, 12, Z[0], Z[1] + .55, (.6, 5.0, .3, 2.95, recess(k, YE, 1, 3.2, 1.7, W, "glass")), [(6.1, 7.4, .9, 2.4, sq())], YE)
    front(dx, c0, dy, Z[1], Z[3] + .55, (1.9, 5.5, 3.5, 6.0, recess(k, CO, 1, 3.2, 1.7, W, "bars")), [], CO) if 0 else k.facade((dx, c0), (dx, dy), Z[1], Z[3] + .55, W, [(.6, 3.4, .1, 2.6, k.win(D, n=2, sill=False, y=.2, slide=True)), (4.2, 5.9, .9, 2.4, sq()), (.6, 1.9, 4.2, 5.6, sq()), (2.7, 5.9, 3.5, 5.8, k.win(D, n=3, y=.24, sill=False))], .32, CO)
    k.facade((ex, c0), (ex, dy), Z[3], R + .7, W, [(.6, 5.9, .1, 2.6, k.win(D, n=4, sill=False, y=.2, slide=True))], .3, TE)
    # terraces on C and D
    def terrace(x0, x1, y0, y1, z, h=.55): k.quad((x0, y0, z + .02), (x1, y0, z + .02), (x1, y1, z + .02), (x0, y1, z + .02), S); [k.box(sz, p, W) for sz, p in (((.2, y1 - y0, h), (x1 - .1, (y0 + y1) / 2, z + h / 2)),)]; k.railing([(x1 - .1, y0 + .1, z + h), (x1 - .1, y1 - .1, z + h)], .5, D, "horizontal", r=.018)
    terrace(dx, cx, c0, 12, Z[1]); k.box((18.2 - .9, .2, .55), (.1, 11.9, Z[1] + .27), W); k.quad((-9, dy, Z[1] + .02), (dx, dy, Z[1] + .02), (dx, 12, Z[1] + .02), (-9, 12, Z[1] + .02), S); k.railing([(cx - .1, 11.9, Z[1] + .55), (-8.9, 11.9, Z[1] + .55)], .5, D, "horizontal", r=.018)
    with k.at((dx, c0, Z[1] + .02)): k.balcony(7, 1.7, items="table"); k.planter(2.2, .45, .45, (.35, 6.2, 0), "@dgrey", ("fern", "flower", "agave"), size=.6); k.plant("tree", (-3.2, 7.4, 0), 2.0, (.32, .5, "@terra")); k.chair((-6, 7.5, 0), 180, "sun", "@yellow"); k.chair((-9, 7.5, 0), 170, "lounge", "@aqua")
    terrace(ex, dx, c0, dy, Z[3]); k.box((2.7, .2, .55), (ex + 1.4, dy - .1, Z[3] + .27), W); k.box((3.0, 6.7, .16), (ex + 1.4, (c0 + dy) / 2, R + .1), W, bevel=.03); [k.cyl(.05, R - Z[3], (ex + 2.55, y, Z[3]), D, 10) for y in (c0 + .5, dy - .5)]; [k.cyl(.06, .02, (ex + 1.4, c0 + 1 + i * 1.5, R), "Lamp_Warm", 12) for i in range(4)]
    with k.at((ex, c0, Z[3] + .02)): k.chair((1.1, 1.4, 0), 0, "sofa", "@coral"); k.table((2.0, 1.4, 0), .3, .42); k.plant("palm", (2.2, 5.8, 0), 1.3, (.26, .42, "@white")); k.chair((1.3, 3.9, 0), -40, "lounge", "@cream"); k.trail((2.72, .3, .5), (2.72, 6.1, .5), .9, 14)
    lid(-9, cx, c0, 12, Z[0]); lid(-9, ax, -12, by, Z[0])
    for x, y0, y1, zz in ((ax, -12, by, (Z[1] + .02,)), (bx, -10.4, by, (Z[3] + .02,)), (dx, c0, dy, (Z[2] + .02,))): [k.box((.03, y1 - y0, .035), (x + .004, (y0 + y1) / 2, z), "@grey") for z in zz if 0]
    for x, y, z in ((ax, -1.6, Z[2] - .3), (bx, -5.0, R + .2), (cx, 9.9, Z[1] + .2), (dx, 9.3, Z[3] + .15)): k.box((.34, .16, .12), (x + .12, y, z), D, bevel=.01)            # roof spouts
    # small terrace on A
    k.quad((-9, -12, Z[2] + .02), (ax, -12, Z[2] + .02), (ax, -10.4, Z[2] + .02), (-9, -10.4, Z[2] + .02), S); k.box((17.2, .2, .55), (-.4, -11.9, Z[2] + .27), W); k.box((.2, 1.6, .55), (ax - .1, -11.2, Z[2] + .27), W); k.railing([(-8.9, -11.9, Z[2] + .55), (ax - .1, -11.9, Z[2] + .55), (ax - .1, -10.5, Z[2] + .55)], .5, D, "horizontal", r=.018); [k.plant(q, (x, -11.4, Z[2]), 1.0, (.2, .34, g.choice(POTS))) for q, x in (("palm", 7.4), ("flower", 5.8), ("cactus", 1.6), ("banana", -3))]; k.washline((-1, -11.2), (-4, -11.2), Z[2] + 1.8, 5)
    # ---- the open stair
    ys0, ys1, xb = by, c0, 2.4; ym = (ys0 + ys1) / 2; k.facade((xb, ys0), (xb, ys1), 0, R + 1.0, YE, [(1.2, 2.2, z + .9 - 1.6, z + 2.1 - 1.6, k.win(D, n=1, y=.1)) for z in Z[:4]], .2)
    top = R + 1.0; k.facade((xb, ys1), (xb, ys0), R, R + 1.0, W); k.facade((bx, by), (xb, by), Z[2], R + .7, W); k.facade((ax, by), (xb, by), 0, Z[2], W, [(ax - 8.0, ax - 7.0, z + .06 - 0, z + 2.2, k.door(TE.replace("Stucco_Teal", "@teal"), D, "panel")) for z in Z[:2]], .12); k.facade((xb, c0), (cx, c0), 0, Z[1] + .55, W, [(4.6, 5.6, 0.02, 2.25, k.door("@coral", D, "panel")), (4.6, 5.6, Z[0] + .06, Z[0] + 2.2, k.door("@coral", D, "panel"))], .12); k.facade((xb, c0), (dx, c0), Z[1], Z[3] + .55, W, [(4.6 - .9, 4.6 + .1, z + .06, z + 2.2, k.door("@coral", D, "panel")) for z in (0, 3.2)], .12); k.facade((xb, c0), (ex, c0), Z[3], R + .7, W)
    k.box((bx - xb - 1.2, ys1 - ys0 + .8, .2), ((bx + xb) / 2 - .4, ym, top + .1), W, bevel=.03); k.quad((xb, ys0, .012), (ax, ys0, .012), (ax, ys1, .012), (xb, ys1, .012), S)
    fw = 1.45; yA, yB = ys0 + .1 + fw / 2, ys1 - .1 - fw / 2; C = "@coral"
    for i in range(4):
        z = 0 if i == 0 else Z[i - 1]; H = (Z[i] - z) / 2; n = 11 if i == 0 else 10; r = H / n; run = .27; x0 = 6.75; xm = x0 - run * n
        k.flight((x0, yA, z), 180, fw, r, run, n, S, C, (-1,)); k.box((xm - xb, ys1 - ys0 - .04, .14), ((xm + xb) / 2, ym, z + H - .07), S, bevel=.015); k.flight((xm, yB, z + H), 0, fw, r, run, n, S, C, (1,)) if 0 else k.flight((xm, yB, z + H), 0, fw, r, run, n, S, C, (-1,))
        xe = min(8.15, ax); k.box((xe - x0, ys1 - ys0 - .04, .16), ((xe + x0) / 2, ym, Z[i] - .08), S, bevel=.015); k.railing([(xe - .06, ys0 + .06, Z[i]), (xe - .06, ys1 - .06, Z[i])], 1.05, C, "bars", .12, r=.02); k.railing([(x0, ys0 + .06, Z[i]), (x0, yA + fw / 2, Z[i])], 1.05, C, "bars", .12, r=.018) if i == 3 else None; k.box((.5, .12, .06), (7.4, ym, Z[i] - .19), "Lamp_Warm"); k.pic("level%d" % (i + 1), .42, .42, (xb + .02, ys0 + .55, Z[i] + 1.4))
    g_ = g.choice; k.plant("palm", (7.8, ys1 - .4, Z[1]), .9, (.18, .3, "@terra")); k.bike((7.6, ym - .1, Z[2]), 90); k.plant("flower", (7.8, ys0 + .4, Z[0]), .6, (.17, .3, "@white"))
    # ---- ground floor: barber left, carport right
    xg = 6.9; k.facade((xg, -12), (xg, by), 0, Z[0], S, [(.5, 7.4, .02, 3.0, k.shopfront(fit_barber, 5.4, D, .5, "Stucco_Teal", wall="@cream", floor="@lgrey")), (8.6, 11.6, .02, 3.0, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, None, False, True, "@coral"), 1.8, D, .5, S, wall="@lemon", floor="@terra"))], .2)
    k.facade((-9, -12), (ax, -12), 0, Z[0], W, [(2, 3, 0, 2.2, k.door("@grey")), (5, 6.6, 1.0, 2.2, k.win(D, n=2, bars=5)), (9, 9.8, 1.4, 2.2, k.jalousie("@white"))], .22) if 0 else k.facade((-9, -12), (xg, -12), 0, Z[0], S, [(2, 3, 0, 2.2, k.door("@grey")), (5, 6.6, 1.0, 2.2, k.win(D, n=2, bars=5)), (9, 9.8, 1.4, 2.2, k.jalousie("@white"))], .22)
    with k.face((xg, -12), (xg, by)):
        k.sign("Sign_DT_Barber", 4.4, .5, (.1, 3.9, 3.3)); k.text("38", .5, (.02, 8.12, 2.0), D, depth=.04); k.lamp_wall(7.72, 2.45, "box"); k.pic("intercom", .22, .42, (.012, 8.25, 1.4)); k.mat_(.7, 11, 1.2, .8)
        with k.at((.25, .25, 1.5)):                                              # barber pole
            k.cyl(.09, .1, (0, 0, -.05), "@chrome", 14); k.cyl(.09, .1, (0, 0, .85), "@chrome", 14); k.lathe([(.09, .95), (.07, 1.02), (0, 1.06)], (0, 0, 0), "@chrome", 14); k.cyl(.065, .8, (0, 0, .05), "@white", 14, caps=False); [k.tube([(.067 * cos(a + t * 7), .067 * sin(a + t * 7), .06 + .78 * t) for t in np.linspace(0, 1, 18)], .012, c, 4) for a, c in ((0, "@red"), (2.1, "@blue"), (4.2, "@red"))]; k.box((.2, .05, .05), (-.12, 0, .9), D); k.box((.2, .05, .05), (-.12, 0, 0), D)
        k.bench((.55, 2.2, 0), 0, 1.6); k.plant("snake", (.7, 1.0, 0), .8, (.2, .36, "@teal")); k.pic("poster5", .5, .75, (.012, 8.12, .9) if 0 else (-.04, 6.9, 1.7)); [k.cyl(.07, .02, (.65, y, 3.58), "Lamp_Warm", 12) for y in (1, 3, 5, 7, 9, 11.4)]
    for y in (-11.7, -5.2): k.cyl(.17, Z[0], (ax - .35, y, 0), W, 18, caps=False); k.cyl(.2, .1, (ax - .35, y, 0), D, 18)
    xc = 2.4; k.facade((xc, c0), (xc, 12), 0, Z[0], S, [(1.0, 2.0, 0, 2.2, k.door("@grey")), (2.8, 4.4, 1.4, 2.4, k.louvers("@lgrey")), (5.2, 7.4, 0, 2.3, k.roller("@coral"))], .15); k.quad((xc, c0, .012), (cx, c0, .012), (cx, 12, .012), (xc, 12, .012), S)
    k.facade((cx, c0 + .24), (xc, c0 + .24), 0, Z[0], W); k.quad((cx, c0, 0), (cx, c0 + .24, 0), (cx, c0 + .24, Z[0]), (cx, c0, Z[0]), W); k.facade((xg, by - .2), (ax, by - .2), 0, Z[0], W); k.quad((ax, by - .2, 0), (ax, by, 0), (ax, by, Z[0]), (ax, by - .2, Z[0]), W)
    for y in (6.55, 9.25): k.box((4.8, .1, .006), (6.4, y, .018), "@white"); 
    for y in (5.2, 7.9, 10.6): k.box((.16, 1.7, .11), (3.5, y, .07), "@yellow", bevel=.03)
    for x, y in ((8.8, 4.2), (8.8, 11.7), (4.6, 11.7)): k.cyl(.17, Z[0], (x, y, 0), W, 18, caps=False); k.cyl(.19, 1.0, (x, y, .15), "@yellow", 18, caps=False); k.cyl(.192, .2, (x, y, .5), "@black", 18, caps=False)
    [k.box((.14, 1.3, .05), (x, y, Z[0] - .03), "Lamp_Warm") for x in (3.6, 7.2) for y in (5.5, 9.8)]; k.tube([(xc + .3, 4.1, 3.4), (cx - .4, 4.1, 3.4)], .045, "@red", 7); k.tube([(xc + .3, 11.4, 3.35), (cx - .4, 11.4, 3.35)], .06, "@lgrey", 7)
    with k.face((xc, c0), (xc, 12)): k.fusebox(.5); k.pic("noparking", .4, .6, (.012, 2.4, 1.6)); k.bike((.35, 3.6, 0), 90); k.bike((.7, 3.7, 0), 95); k.bin(.45, 7.75, "@blue"); k.pic("level1", .3, .3, (.012, 6.3, 2.7)); k.ac((0, 4.7, 2.6))
    k.facade((xc, 12), (-9, 12), 0, Z[0], S, [(1.4, 2.4, 0, 2.2, k.door("@grey")), (5, 6.2, 1.4, 2.2, k.win(D, bars=4))], .2)
    # ---- sides and back of the cubes
    def punched(L, z0, n, col, seed):
        r = random.Random(seed); o = []; u = .8
        while u < L - 2.2:
            w = r.choice((.8, 1.5, 2.2)); 
            for f in range(n): h = r.choice((1.3, 1.5)); q = r.uniform(-.15, .5); o.append((u + max(0, q), u + max(0, q) + w, f * 3.2 + (.95 if w > 1 else 1.4), f * 3.2 + 2.35, k.jalousie("@white") if w < 1 else k.win(D, n=2 if w > 1.6 else 1, sill=False, y=.2, slide=True)))
            u += w + r.uniform(1.5, 2.4)
        return o
    k.facade((-9, -12), (ax, -12), Z[0], Z[2], W, punched(17.2, 0, 2, CO, 3), .26, CO); k.facade((-9, -10.4), (bx, -10.4), Z[2], R + .7, W, [(3.0, 5.4, .1, 2.4, k.win(D, n=2, sill=False, y=.2, slide=True))] + [q for q in punched(18.5, 0, 2, TE, 5) if q[2] > 3 or q[0] > 6], .26, TE); k.facade((cx, 12), (-9, 12), Z[0], Z[1] + .02, W, punched(18.2, 0, 1, YE, 8), .26, YE); k.facade((dx, dy), (-9, dy), Z[1], Z[3], W, [(1.2, 3.6, .1, 2.4, k.win(D, n=2, sill=False, y=.2, slide=True))] + [q for q in punched(16.2, 0, 2, CO, 11) if q[2] > 3 or q[0] > 4.4], .26, CO); k.facade((dx, dy), (ex, dy), Z[3], Z[3] + .55, W); k.facade((ex, dy), (-9, dy), Z[3], R + .7, W, punched(13.4, 0, 1, TE, 2), .26, TE)
    back = [(.9, 6.0, .3, 5.9, recess(k, YE, 2, 3.2, 1.6, W, ("bars", "glass")))]
    k.facade((-9, 12), (-9, 5.0), Z[0], Z[1], W, punched(7, 0, 1, CO, 6), .26, YE); k.facade((-9, 5.0), (-9, -2.4), Z[0], Z[2], W, back, 1.6, YE); k.facade((-9, -2.4), (-9, -12), Z[0], Z[2], W, punched(9.6, 0, 2, CO, 9), .26, CO)
    k.facade((-9, dy), (-9, 3.4), Z[1], Z[3], W, punched(7, 0, 2, CO, 12), .26, CO) if 0 else k.facade((-9, dy), (-9, 5.0), Z[1], Z[2], W, punched(5.4, 0, 1, CO, 12), .26, CO); k.facade((-9, dy), (-9, 1.0), Z[2], R + .7, W, punched(9.4, 0, 2, TE, 4), .26, CO); k.facade((-9, 1.0), (-9, -5.6), Z[2], R + .7, W, [(.6, 6.0, .3, 5.9, recess(k, CO, 2, 3.2, 1.6, W, ("glass", "bars")))], 1.6, CO); k.facade((-9, -5.6), (-9, -10.4), Z[2], R + .7, W, punched(4.8, 0, 2, TE, 1), .26, TE)
    k.facade((-9, 12), (-9, -12), 0, Z[0], S, [(1.5, 6.5, 0, 2.6, k.roller("@lgrey")), (8, 9, 0, 2.2, k.door("@grey")), (10.5, 12.5, 1.2, 2.3, k.win(D, n=2, bars=5)), (14, 15.8, .3, 2.6, k.louvers("@lgrey")), (17, 18, 0, 2.2, k.door("@coral")), (19.5, 21.8, 1.2, 2.3, k.win(D, n=3, bars=5))], .22)
    with k.face((-9, 12), (-9, -12)):
        k.meters(13.2, 1.5, 3, 2) ; k.fusebox(9.8); [k.ac((0, y, z)) for y, z in ((3.2, Z[0] + .3), (15.6, Z[0] + .3), (15.6, Z[1] + .3), (20.4, Z[0] + .3), (3.0, Z[2] + .3), (8.6, Z[3] + .3), (19.6, Z[3] + .2), (20.4, 2.6))]; [k.pipe(y, 0, z, "@white", .05) for y, z in ((.3, Z[1]), (14.7, Z[2]), (23.7, Z[2]))]; [k.pipe(y, Z[a], R, "@white", .05, foot=False) for y, a in ((2.0, 1), (21.9, 2))]; k.lamp_wall(8.5, 2.6, "bulk"); k.lamp_wall(17.5, 2.6, "bulk"); k.lamp_wall(4, 3.0, "goose"); k.bin(.45, 18.8); k.bin(.45, 19.6, "@blue", 5); [k.vent(y, z, .3, .2) for y, z in ((16.4, 3.3), (6.9, 3.2), (12.9, 2.9))]; k.pic("deliver", .5, .25, (.012, 9.5, 2.2)); k.prop("dumpster", (1.1, 22.6, 0), 0); [k.bollard(.6, y) for y in (1.2, 6.8)]; k.conduit([(.04, 9.8, 2.7), (.04, 9.8, 3.3), (.04, 14.3, 3.3), (.04, 14.3, 9.6)], .02); k.camera(7.3, 3.2, 30)
    with k.face((-9, -12), (ax, -12)): [k.ac((0, y, z)) for y, z in ((3.9, Z[0] + .3), (8.0, Z[1] + .25), (12.6, Z[0] + .3))]; k.pipe(16.8, 0, Z[2], "@white"); k.meters(12.5, 1.4, 4, 2) ; k.lamp_wall(2.5, 2.6, "bulk"); k.ladder(1.2, Z[2], R + .7, "@steel", 9) if 0 else None
    with k.face((cx, 12), (-9, 12)): k.ac((0, 9.8, Z[0] + .3)); k.pipe(17.6, 0, Z[1], "@white")
    # ---- roofs
    G = "Roof_Gravel"
    for x0, x1, y0, y1, z, p in ((-9, bx, -10.4, by, R, .7), (-9, ex, c0, dy, R, .7)): k.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), G); q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; k.parapet(q, z, p + .01, W, .22, W, .03, .05)
    k.quad((-9, by, R), (xb, by, R), (xb, c0, R), (-9, c0, R), G); k.facade((-9, c0), (-9, by), Z[2], R + .3, W) if 0 else None
    k.rooftop(-8, 7.5, -9.6, -.4, R, 2, "@lgrey"); k.solar(-6.5, 7.2, R, 3, 5); k.tank((2.8, 8.9, R), .75, 1.3, "@white"); k.stairhead((-5.5, 2.2, R), 2.4, 3, 2.3, W); k.dish((-8.2, 9.6, R + .5), 170); k.mast((8.6, -.4, R), 4, .035, dishes=0)
    k.point("door", xg + 1.0, -12 + 11, 0); k.point("shop_barber", xg + 1.3, -12 + 6.45, 0); k.point("stairs", 7.6, yA, 0, 180); k.point("car_1", 5.6, 5.2, 0); k.point("car_2", 5.6, 7.9, 0); k.point("car_3", 5.6, 10.6, 0)
    k.light("rect", (7.4, ym, Z[0] - .25), 700, "ffcf90", 7, size=(.5, .5)); k.light("rect", (7.4, ym, Z[2] - .25), 700, "ffcf90", 8, size=(.5, .5)); k.light("rect", (5.2, 7.9, 3.5), 900, "ffe0b0", 9, size=(3, 3)); k.light("rect", (7.7, -8, 3.5), 900, "ffd9a0", 8, size=(.4, 5))
    k.person(8.2, -.6); k.person(10.4, 6)
    k.done([("front", (36, -14, 11), (0, 0, 7.6), 34), ("street", (20, 11, 1.7), (6, -1.5, 5.2), 24), ("back", (-32, 20, 13), (0, 0, 7), 34), ("close", (14, -9.5, 1.7), (6, -1.5, 3), 24), ("roof", (20, 24, 27), (0, 1, 13), 34), ("night", (20, 12, 2.4), (6, -1.5, 5.6), 24, 1)])


# ================================================================ LAS BRISAS: motel-like U with galleries, plunge pool, screen blocks, neon sign
def apt_courtyard():
    k = DT("apt_courtyard"); g = k.rng; A, C, D, S = "StuccoOld_Aqua", "StuccoOld_Cream", "@coral", "Concrete_Slab"; k.P.update(frame="@white", metal="@lgrey", dark="@dgrey", clear="Glass_Store", inside="Lamp_Warm"); W = "@white"
    fh = 3.1; Z = [0, fh, 2 * fh]; R = 3 * fh; yi = 8.6; xb = -4.6; X0, X1, Y = -13, 13, 16; ga = 1.55      # inner faces of the wings, gallery width
    # ---- unit front: door, window with AC below, lamp, number, things on the floor
    def units(L, f, first, gal=True):
        """Openings of one floor of an inner wall, 4.1 m per unit."""
        n = int(L / 4.0); w = L / n; o = []
        for i in range(n): u = i * w; o += [(u + .45, u + 1.4, .0 if f == 0 else .02, 2.15, k.door(D if (i + f) % 3 else "@teal", W, "panel")), (u + 1.9, u + 3.45, .95, 2.2, k.jalousie(W, 2) if (i + f) % 2 else k.win(W, n=2, slide=True))]
        return n, w, o
    num = [0]
    def inner(a, b, wallmat):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); ops = []
        for f in range(3): n, w, o = units(L, f, 0); ops += [(u0, u1, v0 + Z[f], v1 + Z[f], fn) for u0, u1, v0, v1, fn in o]
        k.facade(a, b, 0, R, wallmat, ops, .16)
        with k.face(a, b):
            for f in range(3):
                for i in range(n):
                    u, z = i * w, Z[f] + (.0 if f == 0 else .02); num[0] += 1; k.text(str((f + 1) * 100 + num[0] % 100), .17, (.012, u + 1.62, z + 1.75), "@dgrey", depth=.02, res=1); k.lamp_wall(u + 1.62, z + 2.12, "bulk"); k.box((.7, .8, .013), (.45, u + .92, z + .012), g.choice(("@brick", "@dgreen", "@dgrey", "@tan", "@navy")))
                    if g.random() < .75: k.ac((0, u + 2.68, z + .28), w=.72, h=.5, d=.26)
                    q = g.random(); y = u + 3.72
                    if q < .3: k.plant(g.choice(("palm", "snake", "fern", "flower", "cactus", "banana")), (.28, y, z), g.uniform(.45, .8), (.16, .28, g.choice(POTS)))
                    elif q < .5: k.chair((.4, u + 2.7 if q < .4 else y - .1, z), g.uniform(-25, 25))
                    elif q < .6: k.bike((.32, u + 2.8, z), 90)
                    elif q < .7: k.box((.35, .5, .4), (.25, y - .1, z + .2), g.choice(("@teal", "@tan", "@sky")), bevel=.03)
    X1i = X1 - .3
    inner((xb, -yi), (xb, yi), C); inner((X1i, -yi), (xb, -yi), A) if 0 else None
    k_ = inner; k_((xb + .0, yi), (X1i, yi), A) if 0 else None
    inner((X1i, yi), (xb, yi), A) if 0 else None
    # wings: right wing looks to +y, left wing looks to -y
    inner((X1i, -yi), (xb, -yi), A); inner((xb, yi), (X1i, yi), A)
    # ---- galleries: slabs with rounded edge, posts, railings with a screen panel here and there
    gx = xb + ga; gy = yi - ga
    for f in (1, 2, 3):
        z = Z[f] if f < 3 else R + .12; ex = 0 if f < 3 else .35; t = .2 if f < 3 else .22
        k.slab([(X1i + ex, yi), (X1i + ex, gy - ex), (gx + ex, gy - ex), (gx + ex, -gy + ex), (X1i + ex, -gy + ex), (X1i + ex, -yi), (xb, -yi), (xb, yi)], z + .0, t, S if f < 3 else W, W, .03)
        if f < 3:
            P = [(X1i - .06, yi, z), (X1i - .06, gy + .06, z), (gx - .06 + .0, gy + .06, z)] ; path = [(X1i - .08, yi - .02, z), (X1i - .08, gy + .08, z), (gx - .08, gy + .08, z), (gx - .08, -gy - .08, z), (X1i - .08, -gy - .08, z), (X1i - .08, -yi + .02, z)]; path_ = path
            # opening for the stair on the back run: y -3.0..-1.4
            sy0, sy1 = -5.95, (-3.12 if f == 1 else -4.55); seg = [path[:3] + [(gx - .08, sy1, z)], [(gx - .08, sy0, z)] + path[3:]]
            for q in seg: k.grail(q, 1.02, W, None, 0, bars=.13); k.sweep([(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], [(p[0], p[1], p[2] + .1) for p in q], W)
    posts = [(x, s_ * (gy + .08)) for s_ in (-1, 1) for x in (X1i - .1, 8.4, 4.1, -.2)] + [(gx - .08, y) for y in (-gy - .08, -3.0, 3.0, gy + .08)]
    for x, y in posts: k.cyl(.065, R + .1, (x, y, 0), W, 12, caps=False); [k.box((.18, .18, .05), (x, y, z), W, bevel=.01) for z in (.03,)]; [k.tube([(x, y, z - .75), (x + (.35 if abs(y) > 6 else 0), y + (0 if abs(y) > 6 else .35), z - .22)], .02, W, 6) for z in (Z[1], Z[2], R + .1)]
    # stair in the yard, two flights along the back gallery
    n = 9; r = fh / (2 * n); run = .28; w = 1.3; xs = gx + .02
    x1 = xs + run * n; yA, yB = -5.25, -3.82; h2 = fh / 2; rb = lambda pts, z: k.railing([(x, y, z) for x, y in pts], 1.0, "@teal", "bars", .12, r=.02)
    k.flight((x1 + 1.2 + run * n, yA, 0), 180, w, r, run, n, S, "@teal", (-1, 1)); k.box((1.2, w + .1, .14), (x1 + .6, yA, h2 - .07), S, bevel=.015); k.flight((x1, yA, h2), 180, w, r, run, n, S, "@teal", (-1, 1)); [rb([(x1, yA + b * .67), (x1 + 1.2, yA + b * .67)], h2) for b in (-1, 1)]; [k.box((.09, .09, h2), (x1 + q, yA + b * .62, h2 / 2), "@teal") for q in (.1, 1.1) for b in (-1, 1)]      # yard to the first gallery, straight
    z = Z[1]; k.flight((xs, yB, z), 0, w, r, run, n, S, "@teal", (-1, 1)); ym = (yA + yB) / 2; W2 = yB - yA + w + .1; k.box((1.25, W2, .14), (x1 + .6, ym, z + h2 - .07), S, bevel=.015); k.flight((x1, yA, z + h2), 180, w, r, run, n, S, "@teal", (-1, 1)); rb([(x1, yA - .67), (x1 + 1.2, yA - .67), (x1 + 1.2, yB + .67), (x1, yB + .67)], z + h2); [k.box((.1, .1, z + h2 - .1), (x1 + 1.12, y, (z + h2 - .1) / 2), "@teal") for y in (yA - .74, yB + .6)]      # first to second gallery, with a turn
    # ---- outer walls: wings, back, roofs
    def outer(a, b, L, mat, flip=False):
        ops = []; m = int(L / 4.1); w = L / m
        for f in range(3):
            for i in range(m): u = i * w; ops += [(u + .7, u + 2.1, Z[f] + .95, Z[f] + 2.2, k.jalousie(W, 2) if (i + f) % 3 == 0 else k.win(W, n=2, slide=True)), (u + 2.9, u + 3.5, Z[f] + 1.45, Z[f] + 2.2, k.jalousie(W, 1))]
        k.facade(a, b, 0, R, mat, ops, .2)
        with k.face(a, b):
            for f in range(3):
                for i in range(m):
                    if (i * 2 + f) % 3: k.ac((0, i * w + 1.4, Z[f] + .3), w=.74, h=.5, pipe=.5 if f else 0)
                k.box((.07, L, .1), (.02, L / 2, Z[f] + fh - .1), W) if f < 2 else None
            [k.pipe(y, 0, R, "@cream", .05) for y in (.25, L / 2, L - .25)]; [k.conduit([(.035, i * w + 2.5, 2.6), (.035, i * w + 2.5, R - .5)], .012) for i in range(0, m, 2)]; [k.vent(i * w + 3.2, Z[f] + 2.55, .24, .16, W) for i in range(m) for f in range(3)]; k.box((.05, L, .35), (.02, L / 2, .17), "@terra2")
            return w
    outer((X0, -Y), (X1, -Y), 26, A); outer((X1, Y), (X0, Y), 26, A); outer((X0, Y), (X0, -Y), 32, C)
    with k.face((X0, Y), (X0, -Y)): k.meters(8.2 + 3.1, 1.5, 6, 2) if 0 else None; k.fusebox(12.0 - .1, 1.3); k.lamp_wall(16.0, 3.2, "goose"); k.lamp_wall(4.2, 3.2, "goose"); k.lamp_wall(28, 3.2, "goose"); k.bin(.5, 20.0); k.bin(.5, 20.7, "blue"); k.bin(.5, 21.4); k.prop("dumpster", (1.1, 24.4, 0)); k.pic("noparking", .4, .6, (.012, 15.4, 1.7)); k.bike((.35, 7.9, 0), 90)
    with k.face((X0, -Y), (X1, -Y)): k.meters(12.35, 1.5, 3, 2); k.lamp_wall(8.2, 2.75, "bulk"); k.lamp_wall(20.6, 2.75, "bulk")
    G = "Roof_Gravel"; zr = R + .12
    for x0, x1, y0, y1 in ((X0, X1, -Y, -yi), (X0, X1, yi, Y), (X0, xb, -yi, yi)): k.quad((x0, y0, zr), (x1, y0, zr), (x1, y1, zr), (x0, y1, zr), G)
    for sz, p in (((26, .22, .85), (0, -Y + .11, R + .42)), ((26, .22, .85), (0, Y - .11, R + .42)), ((.22, 32, .85), (X0 + .11, 0, R + .42)), ((17.8, .2, .4), (4.1, -yi - .1, zr + .2)), ((17.8, .2, .4), (4.1, yi + .1, zr + .2)), ((.2, 17.4, .4), (xb - .1, 0, zr + .2))): k.box(sz, p, C); k.box((sz[0] + .1, sz[1] + .1, .07), (p[0], p[1], p[2] + sz[2] / 2 + .03), W, bevel=.015)
    for s_ in (-1, 1): k.box((.2, Y - yi, .72), (X1 - .11, s_ * (Y + yi) / 2, zr + .36), C); k.box((.32, Y - yi + .1, .07), (X1 - .1, s_ * (Y + yi) / 2, R + .87), W, bevel=.015)
    k.rooftop(-11.5, -6, -6, 6, zr, 2, "@lgrey"); [k.hvac((x, s_ * 12.3, zr), g.choice((0, 90)), "@lgrey", False) for s_ in (-1, 1) for x in (-7, 0, 7)]; k.tank((-9, 12.4, zr), 1.0, 1.6, "@lgrey"); [k.dish((x, s_ * 14.8, zr), g.uniform(-80, 80), .36) for s_, x in ((1, 3), (-1, -4), (-1, 9), (1, -5.5))]; k.mast((-11.8, -14.8, zr), 4, .04, dishes=0); k.solar(3, 12.2, zr, 2, 5)
    # ---- street ends of the wings
    with k.at((0, 0, 0)):
        # right wing (-y): the office with a folded roof; left wing (+y): blank wall with sunburst and the neon name
        k.facade((X1, -Y), (X1, -yi), 0, R + .84, C, [(.7, 4.9, .02, 2.75, k.shopfront(fit_office, 2.85, "@white", .45, "@terra2", .45, 3.2, .95, wall="@mint", floor="@terra2")), (1.2, 6.2, Z[1] + .5, R - .5, None)], .22)
        with k.face((X1, -Y), (X1, -yi)):
            k.box((.05, 5.0, R - 1.0 - Z[1]), (-.2, 3.7, (Z[1] + R) / 2), "@teal"); k.breeze(1.2, 6.2, Z[1] + .5, R - .5, W, -.06, m=.5, kind=1); [k.box((.16, 5.3, .12), (.02, 3.7, z), W, bevel=.02) for z in (Z[1] + .45, R - .45)]; [k.box((.16, .12, R - 1.0 - Z[1]), (.02, y, (Z[1] + R) / 2), W, bevel=.02) for y in (1.14, 6.26)]
            V = []; m = 5                                                        # folded plate canopy
            for i in range(2 * m + 1): y = .3 + 5.4 * i / (2 * m); z = 3.0 + (.42 if i % 2 else 0); V += [(0, y, z), (1.45, y, z + .12)]
            F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(2 * m)]; k.add(V, F, W); k.add([(x, y, z - .09) for x, y, z in V], [f[::-1] for f in F], D); [k.add([(1.45, V[2 * i + 1][1], V[2 * i + 1][2]), (1.45, V[2 * i + 3][1], V[2 * i + 3][2]), (1.45, V[2 * i + 3][1], V[2 * i + 3][2] - .09), (1.45, V[2 * i + 1][1], V[2 * i + 1][2] - .09)], [(3, 2, 1, 0)], W) for i in range(2 * m)]; [k.cyl(.035, 3.05, (1.3, y, 0), W, 8) for y in (.5, 5.5)]
            k.text("OFFICE", .34, (.03, 6.2, 2.2), "@teal", depth=.04) if 0 else k.sign("Sign_DT_Vacancy", 2.0, .7, (.09, 6.25, 2.2 + .35)) if 0 else None; k.lamp_wall(6.6, 2.4, "bulk"); k.pic("private", .5, .25, (.012, 6.3, 1.6)) if 0 else k.pic("mail", 1.1, .55, (.012, 6.35, 1.4)); k.pic("rent", .6, .4, (-.09, 1.3, 1.5))
        k.facade((X1, yi), (X1, Y), 0, R + .84, C)
        with k.face((X1, yi), (X1, Y)):
            c = (3.7, 6.5)
            for i in range(17): a = pi * i / 16; l = (2.6 if i % 2 else 2.0); k.box((.05, .09, l), (.03, c[0] + cos(a) * (l / 2 + .9), c[1] + sin(a) * (l / 2 + .9)), "@yellow" if i % 2 else D, bevel=.01) if 0 else k.sweep([(-.05, -.03), (.05, -.03), (.02, .03), (-.02, .03)], [(.03, c[0] + cos(a) * .95, c[1] + sin(a) * .95), (.03, c[0] + cos(a) * (.95 + l), c[1] + sin(a) * (.95 + l))], "@yellow" if i % 2 else D, up=(1, 0, 0))
            k.lathe_x([(0, .12), (.5, .1), (.78, .03), (.78, 0)], (0, c[0], c[1]), "@amber", 32); k.box((.12, 6.4, .1), (.05, 3.7, 6.35), W, bevel=.02); k.neon_text("Las Brisas", 1.45, (.0, 3.7, 4.95), "Neon_Pink", 0, "Italic", .024, .1); k.tube([(.1, .7, 4.55), (.1, 2.4, 4.42), (.1, 5.0, 4.62), (.1, 6.7, 4.46)], .02, "Neon_Cyan", 6); k.text("APARTMENTS", .42, (.02, 3.7, 3.75), "@teal", depth=.05, space=1.25)
            k.planter(5.6, .8, .55, (.6, 3.7, 0), "@terra2", ("agave", "flower", "fern"), size=.8, step=.8); k.lamp_wall(.45, 2.4, "bulk")
    k.facade((X1i, yi), (X1, yi), 0, R + .84, C); k.facade((X1, -yi), (X1i, -yi), 0, R + .84, C)
    # screen block returns at the front ends of the galleries
    for s_ in (-1, 1):
        with k.at((X1i, 0, 0)): y0, y1 = sorted((s_ * yi, s_ * (gy + .16))); [k.breeze(y0, y1, z0 + .05, z0 + fh - .25, W, 0, .1, .33) for z0 in ()]
    # ---- pole sign at the street
    with k.at((12.3, 6.9, 0)):
        k.box((.5, .7, .5), (0, 0, .25), "@terra2", bevel=.03); [k.box((.12, .12, 8.6), (0, q * .2, 4.3), W, bevel=.01) for q in (-1, 1)]; k.prism([(-.12, -.75), (.12, -.75), (.12, .75), (-.12, .75)], 7.3, 8.9, "@teal", bevel=.03, bottom=True); k.sign("Sign_DT_Vacancy", 2.0, .7, (0, 0, 5.0), 0, .24, "@dgrey", True)
        with k.at((0, 0, 6.5)): k.lathe_x([(0, .16), (.55, .13), (.62, 0), (.55, -.13), (0, -.16)], (0, 0, 0), D, 28); [k.tube([(q * .15, .44 * cos(a), .44 * sin(a)) for a in np.linspace(0, 2 * pi, 25)[:-1]], .02, "Neon_Pink", 5, True) for q in (-1, 1)]
        for q in (-1, 1): k.tube([(q * .15, -.45, 7.6), (q * .15, .0, 8.6), (q * .15, .45, 7.6)], .022, "Neon_Cyan", 6); k.tube([(q * .15, -.25, 7.6), (q * .15, .0, 8.15), (q * .15, .25, 7.6)], .018, "Neon_Pink", 6)
        A_ = [(0, -.5, 5.75), (0, .9, 5.75), (0, 1.15, 5.45)]; [k.cyl(.035, .06, (q * .14, -.95 + .19 * i, 5.44), "Lamp_Warm", 6) for q in (-1, 1) for i in range(11)]
    # ---- yard: paving, raised plunge pool, loungers, palms, lights, low wall to the street
    k.quad((gx, -gy, .012), (X1, -gy, .012), (X1, gy, .012), (gx, gy, .012), "@sand") if 0 else k.quad((xb, -yi, .012), (X1, -yi, .012), (X1, yi, .012), (xb, yi, .012), S)
    px0, px1, py0, py1 = 2.6, 8.8, .4, 4.6; O = rounded_rect(px0, px1, py0, py1, 1.6, 8); k.prism(O, 0, .48, "Tile_Pool", top=False, smooth=False); I = inset(O, .32); m = len(O); k.add([(*p, .48) for p in inset(O, -.06)] + [(*p, .54) for p in inset(O, -.04)] + [(*p, .54) for p in I] + [(*p, .30) for p in I], [(r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i) for r in range(3) for i in range(m)], W); k.add([(*p, .30) for p in I] + [(*p, .1) for p in I], [((i + 1) % m, i, m + i, m + (i + 1) % m)[::-1] for i in range(m)], "Tile_Pool"); k.add([(*p, .1) for p in I], [tuple(range(m))], "Tile_Pool"); k.add([(*p, .41) for p in I], [tuple(range(m))], "Water_Pool")
    for s_ in (-1, 1): k.tube([(px0 - .25, 2.5 + s_ * .28, 0), (px0 - .25, 2.5 + s_ * .28, 1.15), (px0 + .1, 2.5 + s_ * .28, 1.25), (px0 + .55, 2.5 + s_ * .28, .85), (px0 + .55, 2.5 + s_ * .28, .3)], .022, "@chrome", 8)
    k.box((.35, .7, .22), (px0 - .28, 2.5, .11), W, bevel=.02)
    for y, c in ((-1.0, "@aqua"), (-1.0, "@white"), (-1.0, "@coral")): pass
    [k.prop("pool_chair", (x, -.75, 0), 90) for x in (3.6, 5.4, 7.2)]; k.prop("umbrella_coral", (4.5, -1.7, 0)); k.prop("patio_set", (.3, 3.6, 0), 20); k.prop("umbrella_teal", (.3, 3.6, 0)) if 0 else None
    k.prism(rounded_rect(9.8, 12.4, 1.0, 5.2, .8, 6), 0, .42, "@terra2", top="@soil", bevel=.02); k.prop("palm_fan_l", (11.0, 3.2, .35), 40, .85); [k.prop(q, (x, y, .38), a, s_) for q, x, y, a, s_ in (("agave", 10.6, 4.5, 10, .55), ("flowers_pink", 11.6, 1.9, 0, 1.1), ("flowers_lantana", 10.5, 1.7, 90, 1.1), ("flowers_yellow", 11.7, 4.4, 50, 1.1))]
    k.prism(rounded_rect(-1.6, .8, -2.6, .2, .7, 6), 0, .42, "@terra2", top="@soil", bevel=.02); k.prop("palm_cluster", (-.4, -1.2, .35), 0, .9); k.prop("flowers_pink", (.2, -2.1, .38), 0, 1.0)
    for y0, y1 in ((-6.6, -3.0), (6.0 - .2, 6.9)):                               # street wall, the way in is open in the middle
        k.box((.22, y1 - y0, .95), (12.7, (y0 + y1) / 2, .47), C, bevel=.02); k.box((.34, y1 - y0 + .1, .08), (12.7, (y0 + y1) / 2, .98), W, bevel=.02)
    k.prop("bush_bougainvillea", (11.9, -5.2, 0), 0, .62); k.prop("vending_soda", (xb + .5, 6.6 - .1, 0), 0); k.prop("vending_snack", (xb + .5, 5.3, 0), 0) if 0 else None; k.box((.8, 1.1, 1.75), (xb + .45, 7.6, .88), "@lgrey", bevel=.03); k.pic("nolit", .3, .22, (xb + .86, 7.6, 1.2)); k.text("ICE", .34, (xb + .86, 7.6, 1.4), "@blue", depth=.02); k.prop("bbq", (9.8, -1.2, 0), 30) if 0 else None; k.prop("picnic_table", (9.8, -2.2, 0), 15); k.prop("garden_hose", (X1i - 1.0, -yi, 0), 90) if 0 else None
    for (x0, y0, x1, y1) in ((gx, gy, X1i, -gy), (gx, -gy, X1i, gy), (3.5, gy, 3.5, -gy)):  # light strings across the yard
        P = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 5.9 - 1.0 * (1 - (2 * t - 1)**2)) for t in np.linspace(0, 1, 15)]; k.tube(P, .009, "@black", 4); [k.cyl(.045, .09, (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q - .11), "Lamp_Warm", 7) for a, b in zip(P, P[1:]) for q in (.25, .75)]
    [k.box((.7, .1, .05), (x, s_ * (yi - .75), z - .22), "Lamp_Warm") for z in (Z[1], Z[2], R + .05) for x in (1.8, 7.6) for s_ in (-1, 1)]; [k.box((.1, .7, .05), (xb + .75, y, z - .22), "Lamp_Warm") for z in (Z[1], Z[2], R + .05) for y in (-1.5, 4.4)]
    k.washline((5.0, gy + .5), (7.6, gy + .5), Z[1] + 1.85, 5); k.washline((xb + .8, .3), (xb + .8, 2.6), Z[2] + 1.8, 4); [k.towel(a, b, Z[f] + 1.05, u, .6) for a, b, f, u in (((X1i, gy + .08), (gx, gy + .08), 1, .2), ((X1i, gy + .08), (gx, gy + .08), 2, .55), ((gx - .08, gy), (gx - .08, -gy), 1, .3), ((gx, -gy - .08), (X1i, -gy - .08), 1, .45), ((gx, -gy - .08), (X1i, -gy - .08), 2, .75))]
    k.point("door", X1 + 1.2, -Y + 3.4, 0); k.point("yard", 10, -.4, 0, 180); k.point("stairs", xs + 6.8, -5.25, 0, 180); k.point("pool_1", 3.6, -.75, 0, 90); k.point("pool_2", 5.4, -.75, 0, 90); k.point("room_101", xb + 1.0, -yi + 1.0, 0)
    k.light("point", (5.7, 2.5, 1.2), 500, "7fe8ff", 6); k.light("point", (4, 0, 5.0), 1100, "ffcf90", 12); k.light("rect", (X1 + .8, -13.2, 2.9), 700, "ffdcaa", 7, size=(1, 3)); k.light("point", (X1 + 1.0, 12.3, 4.6), 700, "ff8fc0", 8); k.light("rect", (xb + .8, 1, Z[1] - .25), 600, "ffcf90", 8, size=(.3, 6))
    k.person(11.5, -.6); k.person(gx - .8, 3.4, Z[1])
    k.done([("front", (33, -16, 13), (0, 0, 4), 36), ("street", (22, 7.5, 1.7), (2, -1.5, 4.6), 22), ("back", (-30, 21, 10), (0, 0, 4.4), 36), ("yard", (12.2, -.8, 1.7), (-3, 1.6, 3.2), 20), ("gallery", (xb + .7, 7.6, Z[1] + 1.7), (xb + 1.4, -6, Z[1] + .6), 22), ("roof", (24, 22, 24), (0, 0, 5), 34), ("night", (23, 6, 2.2), (2, 0, 4.8), 22, 1), ("office", (18, -9, 1.7), (12, -13, 2.4), 26)])


def fit_office(k, w, d, h):
    k.box((.6, w * .62, 1.05), (-d + 1.3, w * .4, .53), "@wood", bevel=.03); k.box((.72, w * .66, .05), (-d + 1.3, w * .4, 1.08), "@ivory", bevel=.01); k.box((.04, 1.1, .8), (-d + .04, w * .35, 1.8), "@dwood"); [k.box((.02, .05, .1), (-d + .07, w * .35 - .45 + .13 * (i % 8), 2.08 - .2 * (i // 8)), "@gold") for i in range(24)]; k.pic("poster3", .55, .82, (-d + .03, w * .75, 1.8)); k.pic("tv", .7, .4, (-d + 1.1, .03, 2.0), 90, "@black")
    k.chair((-1.0, w * .8, .01), 200, "lounge", "@coral"); k.plant("snake", (-.4, .35, .01), .9, (.18, .32, "@teal")); k.cyl(.05, .3, (-d + 1.3, w * .2, 1.1), "@gold", 10); k.lathe([(.17, 1.38), (.1, 1.62), (.1, 1.63)], (-d + 1.3, w * .2, 0), "Lamp_Warm", 14); k.pic("open", .5, .25, (-.02, w * .3, 1.5)); [k.box((.02, w * .4, .035), (-.06, w * .22, 2.0 + i * .06), "@white", yaw=0) for i in range(4)]


TABLE = dict(apt_modern_a=apt_modern_a, apt_modern_b=apt_modern_b, apt_courtyard=apt_courtyard)
if __name__ == "__main__": main(TABLE)
