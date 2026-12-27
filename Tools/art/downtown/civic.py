"""Bank and car park of team downtown: bank_sol, parking_deck."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dt import *


# ================================================================ BANCO SOL: stripped classical temple of money
def bank_sol():
    k = DT("bank_sol"); g = k.rng; S, SD, GR, BZ, BD, GO = "Stone_Lime", "Stone_LimeDark", "Stone_Granite", "Metal_Bronze", "Metal_BronzeDark", "Glass_Office"; k.P.update(frame=BD, metal="@lgrey", dark=BD, glass=GO, clear="Glass_Store")
    P0, xb, xw, H = .6, -10, 5.4, 12.0; BW = 9.7                                 # podium, back, portico wall, cornice top, half width of the body
    def grille(w0=None, sill=True):
        """Tall window behind a bronze grille with a sun."""
        f0 = k.win(BD, GO, 2, False, .07, .26, transom=0)
        def f(k, w, h, t):
            f0(k, w, h, t); n = max(3, round(w / .17)); y = .08
            for i in range(1, n): k.box((.025, .025, h), (w * i / n, y, h / 2), BZ, faces="yxX")
            for z in [h * q for q in (.02, .25, .5, .75, .98)]: k.box((w, .04, .05), (w / 2, y, z), BZ, faces="yzZ")
            r = min(w * .3, .42); c = (w / 2, h * .62)
            with k.at((c[0], y - .02, c[1]), -90): k.cyl(r * .42, .05, (0, 0, 0), BZ, 20, axis="x"); [k.box((.03, .05, r * .62), (0, cos(a) * r * .72, sin(a) * r * .72), BZ) if 0 else k.tube([(0, cos(a) * r * .45, sin(a) * r * .45), (0, cos(a) * r, sin(a) * r)], .02, BZ, 5) for a in np.arange(0, 6.28, pi / 8)]
            if sill: k.box((w + .3, .3, .14), (w / 2, -.02, -.07), S, bevel=.025)
        return f
    def hood(u, w, z, kind=0):                                                 # moulding over a window, facade frame
        k.box((.32, w + .9, .16), (.14, u + w / 2, z + .34), S, bevel=.03); k.box((.2, w + .6, .22), (.1, u + w / 2, z + .15), S, bevel=.02); [k.box((.22, .2, .5), (.1, u + w / 2 + q * (w / 2 + .22), z + .02), S, bevel=.03) for q in (-1, 1)]
        if kind: k.add([(.0, u - .45, z + .42), (.0, u + w + .45, z + .42), (.0, u + w / 2, z + 1.0), (.26, u - .45, z + .42), (.26, u + w + .45, z + .42), (.26, u + w / 2, z + 1.0)], [(3, 4, 5), (4, 1, 2, 5), (0, 3, 5, 2)], S)
    # ---- body: granite plinth, ashlar ground floor, smooth upper floors with pilasters
    def side(a, b, L, wins, doors=()):
        k.facade(a, b, 0, P0 + .3, GR, [(d[0], d[1], 0, P0 + .3, None) for d in doors], .4); zc = 5.1
        k.rustic(a, b, P0 + .3, zc, .6, S, [(u, u + w, 1.2, 3.6, grille()) for u, w in wins] + [(d[0], d[1], 0, d[2], None) for d in doors], .4)
        k.facade(a, b, zc, H - 1.0, S, [(u, u + w, 1.0, 4.3, k.win(BD, GO, 2, False, .07, .24, transom=1.0)) for u, w in wins], .35)
        with k.face(a, b):
            for u, w in wins: hood(u, w, zc + 4.35, 1); k.box((.3, w + .5, .14), (.1, u + w / 2, zc + .93), S, bevel=.025); k.box((.08, w + .3, .62), (.03, u + w / 2, zc + .5), SD, bevel=.02); [k.box((.12, .12, .5), (.08, u + w * (i + .5) / 6, zc + .52), S, bevel=.03) for i in range(6)]
            k.box((.24, L + .2, .32), (.02, L / 2, zc - .04), S, bevel=.05); [k.box((.14, v - u, .2), (.02, (u + v) / 2, P0 + .3), GR, bevel=.03) for u, v in ([(-.08, L + .08)] if not doors else [(-.08, doors[0][0]), (doors[0][1], L + .08)])]
            for u in [0] + [ (wins[i][0] + wins[i][1] + wins[i + 1][0]) / 2 for i in range(len(wins) - 1)] + [L]:
                c = min(max(u, .42), L - .42); k.box((.2, .84, H - 1.0 - zc - .5), (.05, c, (H - 1.0 + zc) / 2 - .05), S, bevel=.03); k.box((.3, 1.0, .3), (.08, c, zc + .28), S, bevel=.04); k.box((.3, .98, .24), (.08, c, H - 1.35), S, bevel=.04); k.box((.36, 1.1, .16), (.1, c, H - 1.14), S, bevel=.03); [k.box((.03, .06, H - zc - 2.6), (.155, c + q, (H - 1.0 + zc) / 2), SD) for q in (-.2, 0, .2)]
    Ls = xw - xb; W3 = [(1.6, 1.7), (5.05, 1.7), (8.6, 1.7), (12.1, 1.7)]
    side((xb, -BW), (xw, -BW), Ls, W3); side((xw, BW), (xb, BW), Ls, [(Ls - u - w, w) for u, w in W3[::-1]]); Lb = 2 * BW
    side((xb, BW), (xb, -BW), Lb, [(1.2, 1.5), (5.8, 1.5), (9.1, 1.5), (12.4, 1.5), (16.2, 1.5)] if 0 else [(1.3, 1.5), (4.6, 1.5), (7.9, 1.5), (16.3, 1.5)], [(10.4, 14.8, 3.6 - .0), ])
    # truck bay and service side at the back
    with k.at((xb, BW, 0), -90):
        with k.at((10.4, 0, 0)): k.roller("@steel")(k, 4.4, 4.45, .4); k.quad((0, 0, 4.5), (4.4, 0, 4.5), (4.4, .4, 4.5), (0, .4, 4.5), S) if 0 else None
    with k.face((xb, BW), (xb, -BW)):
        [k.bollard(.7, y, "@yellow", 1.0, .11) for y in (10.0, 15.2)]; k.box((.06, 4.9, .06), (.03, 12.6, 4.55), "@yellow"); k.lamp_wall(9.8, 3.4, "bulk"); k.lamp_wall(15.4, 3.4, "bulk"); k.camera(9.9, 4.2, 25); k.camera(15.3, 4.2, -25); k.box((.3, .9, 2.2), (.12, 18.6, 1.7), BD, bevel=.02) if 0 else None; k.fusebox(6.9, 1.9); k.pic("cctv", .4, .3, (.012, 15.55, 2.6)); k.pic("volt", .3, .4, (.24, 6.9, 2.05)); k.pipe(19.0, 0, H - 1.2, BD, .06); k.pipe(.35, 0, H - 1.2, BD, .06); k.ac((0, 3.6, 5.4 - 1.6)) if 0 else None; k.box((.16, .3, .4), (.08, 9.75, 4.9 - 2.7), "@red", bevel=.02)
    k.box((.16, .5, .5), (xb - .05, -1.0, 10.2), "@red", bevel=.03)
    # ---- entablature all the way round, dentils, attic with parapet
    B = [(xb, -BW), (8.9, -BW), (8.9, BW), (xb, BW)]; prof = [(-.6, 0), (.06, 0), (.06, .3), (.1, .32), (.1, .62), (.16, .66), (.16, .72), (.02, .74), (.02, 1.5), (.1, 1.56), (.14, 1.66), (.14, 1.82), (.62, 1.86), (.66, 2.0), (.74, 2.08), (.78, 2.2), (-.6, 2.26)]
    ze = H - 1.0 - .6; k.sweep(prof, [(*p, ze) for p in B], S, True)
    for a, b in zip(B, B[1:] + B[:1]):
        with k.face(a, b, ze): L = math.hypot(b[0] - a[0], b[1] - a[1]); n = int(L / .42); [k.box((.26, .22, .17), (.27, L * (i + .5) / n, 1.75), S, faces="XxyYz") for i in range(n)]
    zt = ze + 2.24; A = [(xb + .3, -BW + .3), (8.4, -BW + .3), (8.4, BW - .3), (xb + .3, BW - .3)]; k.add([(*p, zt - .06) for p in B], [(0, 1, 2, 3)], "Roof_Gravel"); k.parapet(A, zt - .06, 1.5, S, .35, S, .1, .16); [k.box((.12, 1.9, .9), (8.44, y, zt + .72), SD, bevel=.03) for y in (-7.4, -5.0, 5.0, 7.4)]; [k.box((.1, 1.9, .9), (xb + .26, y, zt + .72), SD, bevel=.03) for y in (-7, -3.5, 0, 3.5, 7)]
    # attic block with the bronze sun
    k.box((.9, 6.4, 2.9), (8.2, 0, zt + 1.4), S, bevel=.04); k.box((1.2, 6.9, .3), (8.2, 0, zt + 2.95), S, bevel=.06); k.box((1.0, 5.2, .35), (8.2, 0, zt + 3.25), S, bevel=.06)
    with k.at((8.66, 0, zt + 1.45)): k.lathe_x([(0, .16), (.3, .15), (.5, .09), (.56, .02), (.56, 0)], (0, 0, 0), BZ, 32); [k.add([(.02, cos(a - .1) * .62, sin(a - .1) * .62), (.02, cos(a + .1) * .62, sin(a + .1) * .62), (.02, cos(a) * l, sin(a) * l), (.1, cos(a) * .66, sin(a) * .66)], [(1, 0, 3), (2, 1, 3), (0, 2, 3)], BZ) for i in range(20) for a, l in ((2 * pi * i / 20, 1.25 if i % 2 else .98),)]; k.tube([(.03, cos(a) * 1.32, sin(a) * 1.32) for a in np.linspace(0, 2 * pi, 41)[:-1]], .035, BZ, 6, True)
    # frieze letters
    k.text("BANCO SOL", 1.0, (8.93, 0, ze + .8), BZ, BD, .07, space=1.5, font="Bold"); 
    # ---- portico: podium, steps, six columns, marble floor, coffered ceiling
    k.prism([(xw, -BW), (9.0, -BW), (9.0, BW), (xw, BW)], 0, P0, GR, top="Marble_White", bevel=.02); n = 4; r_ = P0 / n
    for i in range(n - 1): k.box((.34 * (n - 1 - i), 14.6, r_), (9.0 + .34 * (n - 1 - i) / 2, 0, r_ * (i + .5)), GR, bevel=.012)
    for s_ in (-1, 1): k.box((1.9, 2.0, .95), (9.45, s_ * 8.4, .47), GR, bevel=.03); k.box((2.0, 2.1, .14), (9.45, s_ * 8.4, 1.0), S, bevel=.03); k.tube([(9.1, s_ * 2.6, P0 + .95), (10.05, s_ * 2.6, .95)], .03, BZ, 8); [k.tube([(x, s_ * 2.6, 0), (x, s_ * 2.6, z)], .025, BZ, 8) for x, z in ((9.1, P0 + .95), (10.05, .95))]
    for y in (-8.35, -5.05, -1.75, 1.75, 5.05, 8.35): k.column((8.05, y, P0), .58, ze - P0, S, 18)
    zc = ze - .02; k.quad((xw, BW, zc), (8.4, BW, zc), (8.4, -BW, zc), (xw, -BW, zc), S)
    for y in (-6.7, -3.4, 0, 3.4, 6.7): k.box((1.7, 2.3, .12), (6.75, y, zc - .06), SD, bevel=.03); k.box((1.3, 1.9, .06), (6.75, y, zc - .13), S, bevel=.02); k.tube([(6.75, y, zc), (6.75, y, 7.9)], .015, BD, 5); k.lathe([(0, 7.0), (.2, 7.05), (.3, 7.3), (.3, 7.75), (.16, 7.92), (0, 7.95)], (6.75, y, 0), "Lamp_Warm", 12); [k.tube([(6.75 + .31 * cos(a), y + .31 * sin(a), 7.25), (6.75 + .31 * cos(a), y + .31 * sin(a), 7.8)], .014, BD, 4) for a in np.arange(0, 6.2, pi / 4)]; k.lathe([(.33, 7.76), (.33, 7.82), (.12, 8.0), (.04, 8.05)], (6.75, y, 0), BD, 14)
    for s_ in (-1, 1): k.facade(*(((xw, -BW + .02), (8.4, -BW + .02)) if s_ < 0 else ((8.4, BW - .02), (xw, BW - .02))), P0, P0 + .01, S)
    # front wall behind the columns
    def bronze_door(k, w, h, t):
        H0 = 3.5; k.box((w, .3, .22), (w / 2, .2, H0 + .11), BZ, bevel=.03); [k.box((.2, .3, h), (x, .2, h / 2), BZ, bevel=.03) for x in (.1, w - .1)]; k.box((w, .3, .2), (w / 2, .2, h - .1), BZ, bevel=.03); lw = (w - .4) / 2
        for i in range(2):
            c = .2 + lw * (i + .5); k.box((lw - .015, .08, H0), (c, .28, H0 / 2), BD, bevel=.01)
            for r in range(5): [k.box((lw * .36, .05, .5), (c + q * lw * .23, .23, .42 + r * .64), BZ, bevel=.022) for q in (-1, 1)]; [k.lathe_x([(0, .05), (.05, .035), (.07, 0)], (0, 0, 0), BZ, 10) if 0 else None]
            hx = .2 + lw + (-.12 if i == 0 else .12); k.tube([(hx, .22, 1.0), (hx, .13, 1.05), (hx, .13, 1.75), (hx, .22, 1.8)], .028, "@gold", 8)
        k.quad((.2, .3, H0 + .2), (w - .2, .3, H0 + .2), (w - .2, .3, h - .2), (.2, .3, h - .2), GO); c = (w / 2, H0 + .24); [k.tube([(c[0], .24, c[1]), (c[0] + cos(a) * w * .47, .24, c[1] + sin(a) * (h - H0 - .42))], .02, BZ, 5) for a in np.linspace(.05, pi - .05, 11)]; k.cyl(.3, .06, (c[0], .24, c[1]), BZ, 20, axis="y")
    Lf = 2 * BW; k.rustic((xw, -BW), (xw, BW), P0, 6.0, .6, S, [(BW - 1.5, BW + 1.5, 0, 4.8, bronze_door), (2.0, 4.1, .6, 4.2, grille()), (5.5, 7.3, .6, 4.2, grille()), (12.1, 13.9, .6, 4.2, grille()), (15.3, 17.4, .6, 4.2, grille())], .4); k.facade((xw, -BW), (xw, BW), 6.0, zc, S, [(u, u + 1.8, .9, 3.4, k.win(BD, GO, 2, False, .07, .24, transom=.8)) for u in (2.15, 5.5, 8.8, 12.1, 15.45)], .35)
    with k.face((xw, -BW), (xw, BW), P0):
        k.box((.34, 4.1, .3), (.14, BW, 5.0), S, bevel=.05); k.box((.44, 4.5, .16), (.18, BW, 5.24), S, bevel=.04); [k.box((.26, .4, 4.8), (.1, BW + q * 1.75, 2.4), S, bevel=.03) for q in (-1, 1)]; [k.box((.28, .5, .5), (.14, BW + q * 1.75, 4.72), S, bevel=.05) for q in (-1, 1)]; k.box((.26, Lf, .24), (.0, BW, 5.45 + .0), S, bevel=.04) if 0 else None
        [k.lamp_wall(BW + q * 2.35, 2.7, "lantern", BD) for q in (-1, 1)]; k.box((.05, .62, .9), (.03, BW + 2.35, 1.35), BZ, bevel=.015); k.pic("hours", .5, .76, (.06, BW + 2.35, 1.35)); k.box((.05, .62, .5), (.03, BW - 2.35, 1.35), BZ, bevel=.015); k.text("1926", .3, (.055, BW - 2.35, 1.26), "@gold", depth=.02, font="Bold"); k.prop("atm", (.5, .95, 0), 0); k.prop("atm", (.5, Lf - .95, 0), 0); [k.box((.5, 1.5, .3), (.2, y, 2.3), BZ, bevel=.03) for y in (.95, Lf - .95)]; [k.box((.42, 1.2, .04), (.22, y, 2.14), "Lamp_Warm") for y in (.95, Lf - .95)]
        k.box((1.5, 2.8, .02), (1.2, BW, .012), "@wine")
    # lanterns on the cheeks, planters, clock, plaques, flags
    for s_ in (-1, 1):
        x, y = 9.45, s_ * 8.4; k.lathe([(.34, 1.07), (.3, 1.2), (.12, 1.3), (.09, 1.6), (.12, 2.6), (.2, 2.72), (.08, 2.8), (.24, 2.92), (0, 2.93)], (x, y, 0), BD, 20); k.lathe([(.26, 2.95), (.32, 3.2), (.32, 3.55), (.22, 3.7), (0, 3.72)], (x, y, 0), "Lamp_Warm", 8); [k.tube([(x + .27 * cos(a), y + .27 * sin(a), 2.93), (x + .34 * cos(a), y + .34 * sin(a), 3.2), (x + .34 * cos(a), y + .34 * sin(a), 3.56), (x + .2 * cos(a), y + .2 * sin(a), 3.76)], .018, BD, 5) for a in np.arange(0, 6.2, pi / 4)]; k.lathe([(0, 3.7), (.38, 3.7), (.3, 3.82), (.1, 3.95), (.05, 4.1), (0, 4.14)], (x, y, 0), BD, 16)
        with k.at((8.9, s_ * 6.7, ze + .9)): k.tube([(0, 0, 0), (2.0, 0, 1.3)], .035, BZ, 8); k.cyl(.07, .09, (2.0, 0, 1.28), "@gold", 10); c = "@blue" if s_ < 0 else "@amber"; V = [(.35 + 1.5 * i / 6 + .06 * sin(j * 2 + i), .09 * sin(i * 1.3 + j), .3 + 1.3 * .75 * i / 6 - .02 - 1.35 * j / 4) for i in range(7) for j in range(5)]; F = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(6) for j in range(4)]; k.add(V, F, c, smooth=True); k.add([(x, y - .006, z) for x, y, z in V], [f[::-1] for f in F], c, smooth=True)
    with k.at((xw - .55, -BW - .05, 4.0), -90):                                 # corner clock on the side wall, seen from the street
        k.box((.1, .5, .6), (.0, 0, .55), BD, bevel=.02); k.box((1.0, .1, .1), (.5, 0, .72), BD, bevel=.02); k.tube([(.05, 0, .35), (.4, 0, .45), (.6, 0, .7)], .025, BD, 6); k.box((.1, .1, .25), (.85, 0, .6), BD); k.cyl(.55, .26, (.85, 0, 0), BD, 32, axis="y"); [k.cyl(.47, .01, (.85, q * .134, 0), "Lamp_Warm", 32, axis="y") for q in (-1, 1)]
        for q in (-1, 1): k.box((.03, .012, .34), (.85, q * .145, .14), "@black"); k.box((.24, .012, .035), (.85 - q * .1, q * .145, 0), "@black"); [k.box((.02, .012, .07), (.85 + .4 * cos(t), q * .143, .4 * sin(t)), "@black") for t in np.arange(0, 6.2, pi / 6)]
    for y, side_ in ((-10.6, -1), (10.6, 1)):
        for x in (-6.4, -2.0, 2.4): k.planter(2.8, .7, .5, (x, y - side_ * .3, 0), S, ("agave", "fern", "bush"), 90, size=.75, step=.7)
    # ---- roof: glass lantern over the banking hall, machines
    k.block(-5.2, 3.2, -4.2, 4.2, zt - .1, zt + 1.1, S); zz = zt + 1.1
    for a, b in (((-5.2, -4.2), (3.2, -4.2)), ((3.2, -4.2), (3.2, 4.2)), ((3.2, 4.2), (-5.2, 4.2)), ((-5.2, 4.2), (-5.2, -4.2))):
        ia, ib = [(-1 + (p[0] + 1) * .18, p[1] * .18) for p in (a, b)]; m = 5
        for i in range(m): p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / m, (i + 1) / m)]; r, u = [(ia[0] + (ib[0] - ia[0]) * t, ia[1] + (ib[1] - ia[1]) * t) for t in ((i + 1) / m, i / m)]; k.quad((*p, zz), (*q, zz), (*r, zz + 2.6), (*u, zz + 2.6), GO); k.tube([(*p, zz + .02), (*u, zz + 2.62)], .045, BD, 6)
        k.box((math.hypot(b[0] - a[0], b[1] - a[1]) + .2, .2, .16), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zz), BD, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    k.box((1.8, 1.8, .3), (-1, 0, zz + 2.7), BD, bevel=.04); k.hvac((-7.6, -5, zt - .05), 90); k.hvac((-7.6, 4.6, zt - .05), 90); k.rooftop(4, 7, -8, 8, zt - .05, 0, duct=False, hatch=True, dish=False); k.mast((-8.8, 8, zt), 4, .04, dishes=1)
    k.point("door", xw + 1.4, 0, P0); k.point("truck", xb - 3.5, BW - 12.6, 0, 180); k.point("atm_1", xw + 1.7, -BW + .95, P0, 180); k.point("atm_2", xw + 1.7, BW - .95, P0, 180); k.point("guard_1", 7.0, 2.6, P0); k.point("guard_2", 7.0, -2.6, P0)
    k.light("point", (6.75, 0, 6.6), 1500, "ffcf90", 11); k.light("spot", (9.6, -5, .5), 1200, "ffcf90", 14, 32, dir=(-.25, 0, 1)); k.light("spot", (9.6, 5, .5), 1200, "ffcf90", 14, 32, dir=(-.25, 0, 1)); k.light("point", (-1, 0, zz + .8), 900, "ffe0b0", 8); k.light("spot", (xb - .6, BW - 12.6, 4.4), 700, "e8f0ff", 9, 55, dir=(-.3, 0, -1))
    k.person(7.2, .9, P0); k.person(11, -3)
    k.done([("front", (31, -17, 6), (0, 0, 6.4), 36), ("street", (21, 11, 1.7), (3, -1, 6), 22), ("back", (-28, 18, 9), (0, 0, 6), 36), ("close", (13.2, -3.6, 1.7), (5, .6, 3.4), 24), ("roof", (24, 20, 26), (0, 0, 10), 34), ("night", (24, 13, 2.4), (2, -.5, 6.6), 26, 1)])


# ================================================================ CITY PARKING: five decks, real ramps, kinetic fins, walk-up stair tower
def parking_deck():
    k = DT("parking_deck"); g = k.rng; C, FE, T, CO, MD, LC = "Concrete_Smooth", "Floor_Epoxy", "Paint_ParkTeal", "Paint_ParkCoral", "Metal_Dark", "Lamp_Cool"; k.P.update(frame=MD, metal="@lgrey", dark=MD, glass="Glass_Office", clear="Glass_Store", lamp=LC)
    Z = [.02, 3.75, 6.8, 9.85, 12.9]; X0, X1, Y0, Y1 = -17, 17, -20, 20; rx0, rx1, ry = -16.6, -10.6, 13.0; th = .25
    tx0, tx1, ty = 11.8, 18.1, 2.7                                               # stair tower
    # ---- decks
    def deck(z, i):
        m = FE if i == 0 else C; tower = [(tx0, -ty, ty)]
        pieces = [(rx1, tx0, Y0, Y1), (tx0, X1, Y0, -ty), (tx0, X1, ty, Y1), (X0, rx1, ry, Y1), (X0, rx1, Y0, -ry), (X0, rx0, -ry, ry)] + ([(rx0, rx1, -ry, ry)] if i == 0 else [])
        for a, b, c, d in pieces:
            k.quad((a, c, z), (b, c, z), (b, d, z), (a, d, z), m)
            if i: k.quad((a, d, z - th), (b, d, z - th), (b, c, z - th), (a, c, z - th), C)
        if not i: return
        for a, b in (((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0)), ((X0, Y0), (X1, Y0))): k.facade(a, b, z - th, z, C)
        for a, b in (((rx1, ry), (rx1, -ry)), ((rx0, -ry), (rx0, ry)), ((rx0, ry), (rx1, ry)), ((rx1, -ry), (rx0, -ry))): k.facade(a, b, z - th, z, C)
        # beams under the plate, across and along
        for y in (-19.6, -13.2, -5.2, 5.2, 13.2, 19.6): x_ = rx1 if abs(y) < 13 else X0 + .3; xe = tx0 - .1 if abs(y) < ty else X1 - .3; k.box((xe - x_, .42, .3), ((xe + x_) / 2, y, z - th - .15), C, faces="zxXyY")
        for x in (-10.3, 1.3, 16.6): k.box((.42, 39.4, .22), (x, 0, z - th - .11), C, faces="zxXyY") if x < 11 else [k.box((.42, 17, .22), (x, s_ * 11.4, z - th - .11), C, faces="zxXyY") for s_ in (-1, 1)]
    for i, z in enumerate(Z): deck(z, i)
    # columns
    cols = [(x, y) for y in (-13.2, -5.2, 5.2, 13.2) for x in (-10.3, 1.3, 16.6)] + [(x, y) for y in (-19.6, 19.6) for x in (-16.6, -10.3, 1.3, 8.9, 16.6)] + [(-16.75, y) for y in (-6.5, 0, 6.5)]
    for x, y in cols:
        d = (.62, .42) if x > -16.7 or abs(y) > 10 else (.3, .5); k.box((*d, Z[4] - .1), (x, y, Z[4] / 2), C, bevel=.025)
        if x > -16.7: k.box((d[0] + .03, d[1] + .03, .9), (x, y, .62), "@yellow", bevel=.02); [k.box((d[0] + .036, d[1] + .036, .14), (x, y, .4 + q * .42), "@black", bevel=.02) for q in (0, 1)]; [k.pic("level%d" % (n + 1), .34, .34, (x + q * (d[0] / 2 + .008), y, Z[n] + 1.9), 0 if q > 0 else 180) for n in range(4) for q in (-1, 1) if abs(y) < 14 and x < 10]
    # ---- ramps: one above the other on the back strip, 15 %, soft ends
    for i in range(4):
        z0, z1 = Z[i], Z[i + 1]; s_ = (z1 - z0) / (2 * ry - 3.0); P = [(-ry, z0), (-ry + 1.5, z0 + s_ * .42), (-ry + 3.0, z0 + s_ * 1.5), (ry - 3.0, z1 - s_ * 1.5), (ry - 1.5, z1 - s_ * .42), (ry, z1)]
        P[2] = (P[2][0], z0 + s_ * 1.5); 
        for (ya, za), (yb, zb) in zip(P, P[1:]): k.quad((rx0, ya, za), (rx1, ya, za), (rx1, yb, zb), (rx0, yb, zb), FE if i == 0 else C); k.quad((rx0, yb, zb - .3), (rx1, yb, zb - .3), (rx1, ya, max(.0, za - .3)), (rx0, ya, max(.0, za - .3)), C); [k.quad(*[(x, y, z) for y, z in ((ya, max(0, za - .3)), (yb, zb - .3), (yb, zb), (ya, za))][::q], C) for x, q in ((rx1, 1), (rx0, -1))]
        for x, q in ((rx1 - .1, 1), (rx0 + .1, -1)): k.sweep([(-.1, 0), (.1, 0), (.1, .16), (-.1, .16)], [(x, y, z) for y, z in P], "@yellow")
        k.sweep([(-.06, 0), (.06, 0), (.06, .9), (-.06, .9)], [(rx1 - .06, y, z) for y, z in P], C); k.tube([(rx1 - .06, y, z + 1.08) for y, z in P], .035, T, 8); [k.tube([(rx1 - .06, y, float(np.interp(y, [p[0] for p in P], [p[1] for p in P])) + .85), (rx1 - .06, y, float(np.interp(y, [p[0] for p in P], [p[1] for p in P])) + 1.08)], .025, T, 6) for y in np.arange(-12, 12.5, 3)]
        for t in np.arange(-10, 11, 4): zz = float(np.interp(t, [p[0] for p in P], [p[1] for p in P])); k.quad((rx0 + 2.9, t - 1, zz - s_ * 1 + .012), (rx0 + 3.02, t - 1, zz - s_ * 1 + .012), (rx0 + 3.02, t + 1, zz + s_ * 1 + .012), (rx0 + 2.9, t + 1, zz + s_ * 1 + .012), "@white")
        for x, a in ((rx0 + 1.5, 90), (rx0 + 4.5, -90)): zz = Z[i] + .02; k.arrow(x, -ry - 2.0, a, 2.2, z=zz)
        if i: k.box((.14, 2 * ry - .2, .9), (rx1 + .12, 0, Z[i] + .45), C) if 0 else None
    # guard wall round the hole on the upper decks
    for i in (1, 2, 3, 4): z = Z[i]; k.box((.16, 2 * ry, .85), (rx1 + .1, 0, z + .42), C, bevel=.02); k.tube([(rx1 + .1, -ry, z + 1.05), (rx1 + .1, ry, z + 1.05)], .035, T, 8)
    k.box((rx1 - rx0, .16, .85), ((rx0 + rx1) / 2, -ry + .02, Z[4] + .42), C, bevel=.02); k.tube([(rx0, -ry, Z[4] + 1.05), (rx1, -ry, Z[4] + 1.05)], .035, T, 8)
    # ---- bays: lines, wheel stops, numbers, hatched zones
    rows = [(-10.0, -5.2, -1), (.9, 5.8, -1), (11.6, 16.4, 1)]; bw = 2.6; yb = [-13 + bw * j for j in range(11)]; num = 0; pts = []
    for i, z in enumerate(Z):
        for r, (a, b, hd) in enumerate(rows):
            for j, y in enumerate(yb):
                if r == 2 and abs(y) < ty: continue
                k.quad((a, y - .05, z + .008), (b, y - .05, z + .008), (b, y + .05, z + .008), (a, y + .05, z + .008), "@white")
            for j in range(10):
                yc = yb[j] + bw / 2
                if r == 2 and abs(yc) < ty: continue
                hatch = r == 2 and 0 < yc - ty < bw
                if hatch: [k.quad((a + q, yb[j] + .1, z + .009), (a + q + .16, yb[j] + .1, z + .009), (a + q + 1.0, yb[j + 1] - .1, z + .009), (a + q + .84, yb[j + 1] - .1, z + .009), "@yellow") for q in np.arange(.1, 3.9, .55)]; continue
                ev = r == 1 and j in (0, 1) and i == 0
                if ev: k.quad((a + .1, yb[j] + .1, z + .007), (b, yb[j] + .1, z + .007), (b, yb[j + 1] - .1, z + .007), (a + .1, yb[j + 1] - .1, z + .007), "@paint4"); k.box((.2, .42, 1.5), (a + .15, yc, z + .75), "@white", bevel=.04); k.box((.02, .3, .4), (a + .26, yc, z + 1.2), "@char"); k.tube([(a + .26, yc + .1, z + 1.0), (a + .42, yc + .16, z + .6), (a + .3, yc + .2, z + .3)], .02, "@black", 5)
                x = a + .55 if hd < 0 else b - .55; k.box((.17, 1.8, .11), (x, yc, z + .06), "@yellow" if i else "@lgrey", bevel=.03)
                if i in (0, 4): num += i == 0; k.add([(p[0], p[1], 0) for p in ()], [], C) if 0 else None
                if i == 0 or (i == 4 and r != 1): pts.append((a + 2.7 if hd < 0 else b - 2.7, yc, z, 180 if hd < 0 else 0, i))
        for x, a in ((-2.2, 90), (8.7, -90)): [k.arrow(x, y, a, 2.4, z=z + .012) for y in (-7, 6)]
        [k.arrow(x, y, a, 2.4, z=z + .012) for x, y, a in ((-6, -16.6, 180), (6, -16.6, 180), (-6, 16.6, 0), (6, 16.6, 0))]
    for n, (x, y, z, a, i) in enumerate([p for p in pts if p[4] == 0]): k.point(f"bay_{n + 1}", x, y, z, a)
    for n, (x, y, z, a, i) in enumerate([p for p in pts if p[4] == 4][::2]): k.point(f"roof_bay_{n + 1}", x, y, z, a)
    # ---- parapets of the decks and the front wall of the ground floor
    for i in (1, 2, 3, 4):
        z = Z[i]; h = .95
        for (x, y0, y1) in ((X1 - .1, Y0, -ty), (X1 - .1, ty, Y1)): k.box((.2, y1 - y0, h), (x, (y0 + y1) / 2, z + h / 2 - .02), C, bevel=.02)
        for y in (Y0 + .1, Y1 - .1): k.box((X1 - X0 - .4, .2, h), (0, y, z + h / 2 - .02), C, bevel=.02)
        k.box((.2, Y1 - Y0, h), (X0 + .1, 0, z + h / 2 - .02), C, bevel=.02); k.tube([(X0 + .1, Y0, z + 1.12), (X0 + .1, Y1, z + 1.12)], .03, T, 6)
    # back: steel mesh cables so that the ramps stay visible; ground floor walls
    for y in np.arange(-19.5, 20, 1.5): k.tube([(X0 - .12, y, 1.2), (X0 - .12, y, Z[4] + .9)], .014, "@lgrey", 5)
    for z in np.arange(4.2, 13.9, 3.05): k.box((.06, 40, .08), (X0 - .12, 0, z), MD)
    k.box((.25, 40, 1.2), (X0 + .12, 0, .6), C, bevel=.03); [k.box((.06, 6.2, 1.7), (X0 + .1, y, 2.15), "@tar") for y in ()]
    for s_ in (-1, 1): a, b = ((X0, Y0), (X1, Y0)) if s_ < 0 else ((X1, Y1), (X0, Y1)); k.box((34, .25, 1.2), (0, s_ * 19.88, .6), C, bevel=.03); [k.box((.05, .05, 2.1), (x, s_ * 19.9, 2.2), MD) for x in np.arange(-16, 17, 1.0)]; k.box((33, .05, .06), (0, s_ * 19.9, 3.2), MD)
    for y0, y1 in ((-13.3, -ty), (ty, 13.3)):                                    # planted front between the gates and the tower
        k.box((.25, y1 - y0, 1.05), (X1 - .12, (y0 + y1) / 2, .52), C, bevel=.03); [k.box((.05, .05, 2.3), (X1 - .1, y, 2.2), MD) for y in np.arange(y0 + .3, y1, .9)]; k.box((.05, y1 - y0, .06), (X1 - .1, (y0 + y1) / 2, 3.3), MD); k.planter(y1 - y0 - 1.0, .8, .55, (X1 + .75, (y0 + y1) / 2, 0), C, ("agave", "fern", "bush", "flower"), size=.85, step=.9)
    # ---- kinetic fins on the front and the sides
    def fin(p, o, zz0, zz1, ph):
        yaw0 = math.atan2(o.y, o.x); V = []; n = 11
        for i in range(n + 1): t = i / n; z = zz0 + (zz1 - zz0) * t; a = yaw0 + 1.15 * sin(ph + t * 3.0); d = Vector((cos(a), sin(a))) * .23; q = Vector((-sin(a), cos(a))) * .018; V += [(p.x + e.x, p.y + e.y, z) for e in (d + q, -d + q, -d - q, d - q)]
        m = CO if sin(ph + .6) > .72 else (T if sin(ph) > -.35 else "@white"); k.add(V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n) for j in (1, 3)] + [t for i in range(n) for a in (4 * i,) for t in ((a, a + 1, a + 5), (a, a + 5, a + 4), (a + 2, a + 3, a + 6), (a + 3, a + 7, a + 6))] + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)], m)
    for y in np.arange(-19.8, 19.9, .55):
        if abs(y) > ty + .3: fin(Vector((X1 + .42, y)), Vector((1, 0)), 3.65, 14.0 + .5 * sin(y * .32), y * .36)
    for s_ in (-1, 1):
        for x in np.arange(-16.7, 17.3, .55): fin(Vector((x, s_ * 20.42)), Vector((0, s_)), 3.65, 14.0 + .5 * sin(x * .32 + 2 * s_), x * .36 + 7)
    for z in (3.95, 7.0, 10.05, 13.1): [k.box((.05, 17.4, .1), (X1 + .16, s_ * 11.4, z), MD) for s_ in (-1, 1)]; [k.box((34.3, .05, .1), (0, s_ * 20.16, z), MD) for s_ in (-1, 1)]; [k.box((.42, .04, .04), (X1 + .2, s_ * y, z), MD) for s_ in (-1, 1) for y in np.arange(3.4, 20, 2.2)]
    # ---- gates: portals, height bar, barriers with raised arms, booth, signs
    for yc, pic_, c in ((-16.45, "enter", 1), (16.45, "exit", -1)):
        for y in (yc - 3.1, yc + 3.1): k.box((.9, .5, 3.75), (X1 - .1, y, 1.87), C, bevel=.04); k.box((.95, .55, .9), (X1 - .1, y, .6), "@yellow", bevel=.03); k.box((.96, .56, .16), (X1 - .1, y, .6), "@black", bevel=.03)
        k.box((.6, 6.6, .55), (X1 + .1, yc, 3.52), T, bevel=.04); k.pic(pic_, 2.2, .5 * .92, (X1 + .41, yc, 3.52)); k.tube([(X1 + .95, yc - 2.7, 3.27), (X1 + .95, yc + 2.7, 3.27)], .055, "@yellow", 10); [k.tube([(X1 + .95, yc + q * 2.5, 3.27), (X1 + .95, yc + q * 2.5, 3.7)], .012, "@steel", 4) for q in (-1, 1)]; k.box((1.3, 6.4, .1), (X1 + .45, yc, 3.76), T, bevel=.02); k.pic("height", 3.6, .28, (X1 + 1.02, yc, 3.46), 0, MD)
        # island with ticket machine and barrier; the arm points up
        ye = yc + c * 2.55; k.box((3.6, .5, .15), (14.6, ye, .09), "@yellow", bevel=.04); k.box((.45, .36, 1.25), (15.6, ye, .78), T, bevel=.04); k.pic("pay", .3, .15, (15.6, ye - c * .19, 1.2), -90 * c); k.box((.4, .34, 1.05), (13.8, ye, .68), "@orange", bevel=.04)
        with k.at((13.8, ye - c * .2, 1.05), 0, 0, -c * 8 if 0 else 0): k.box((.05, .1, 1.95), (0, 0, .95), "@white"); [k.box((.054, .104, .3), (0, 0, .25 + q * .6), "@red") for q in range(3)]
    k.pic("rates", 1.0, 1.5, (X1 + .43, -12.6, 2.2), 0, MD); k.box((.06, .1, 2.0), (X1 + .3, -12.6, .8), MD); k.arrow(15.0, -16.5, 180, 2.6); k.arrow(15.0, 16.5, 0, 2.6)
    # ---- stair and lift tower, open to the street and to every deck
    H = 17.6; doorop = lambda f: None; k.facade((tx1, -ty), (tx1, ty), 0, H, C, [(.7, 2.5, .0, 2.9, None), (.5, 2.7, 3.9, H - 1.4, None), (3.1, 4.9, 3.9, H - 1.4, None)], .2)
    for u0, u1 in ((.5, 2.7), (3.1, 4.9)):
        with k.at((tx1, -ty + u0, 3.9), 90): k.win(MD, "Glass_Store", 2, False, .06, .1)(k, u1 - u0, H - 5.3, .2); [k.box((u1 - u0, .06, .05), ((u1 - u0) / 2, .1, z), MD) for z in np.arange(1.5, H - 5.4, 1.5)]
    side_ops = [(tx1 - 17.45, tx1 - 16.25, Z[i] - (0 if i else .02), Z[i] + 2.25, None) for i in range(5)]
    k.facade((tx1, ty), (tx0, ty), 0, H, C, side_ops, .2); k.facade((tx0, ty), (tx0, -ty), 0, H, C); k.facade((tx0, -ty), (tx1, -ty), 0, H, C)
    ix0, ix1, iy0, iy1 = tx0 + .2, tx1 - .2, -ty + .2, ty - .2                    # inside faces
    k.facade((ix0, iy0), (ix0, iy1), 0, H - .4, "@white"); k.facade((ix1, iy0), (ix0, iy0), 0, H - .4, "@white"); k.facade((ix0, iy1), (ix1, iy1), 0, H - .4, "@white", [(16.25 - ix0, 17.45 - ix0, Z[i] - (0 if i else .02), Z[i] + 2.25, None) for i in range(5)], .0) if 0 else None
    with k.at((0, 0, 0)):
        us = [(16.25, 17.45)]; k.facade((ix0, iy1), (16.25, iy1), 0, H - .4, "@white"); k.facade((17.45, iy1), (ix1, iy1), 0, H - .4, "@white"); [k.facade((16.25, iy1), (17.45, iy1), za, zb, "@white") for za, zb in zip([z + 2.25 for z in Z], Z[1:] + [H - .4])]
        k.facade((ix1, iy1), (ix1, -ty + 4.9), 0, H - .4, "@white"); k.facade((ix1, -ty + 3.1), (ix1, -ty + 2.7), 0, H - .4, "@white"); k.facade((ix1, -ty + 4.9), (ix1, -ty + 3.1), 0, 3.9, "@white"); k.facade((ix1, -ty + 2.7), (ix1, -ty + 2.5), 0, 3.9, "@white"); k.facade((ix1, -ty + 2.5), (ix1, -ty + .5), 2.9, 3.9, "@white"); k.facade((ix1, -ty + .7), (ix1, iy0), 0, 3.9, "@white")
    k.quad((ix0, iy0, .022), (ix1 + .2, iy0, .022), (ix1 + .2, iy1, .022), (ix0, iy1, .022), "@lgrey"); xs = 15.85; fw = 1.25; ya, yb2 = iy0 + fw / 2 + .02, iy0 + fw * 1.5 + .14
    for i in range(4):
        z0, z1 = Z[i], Z[i + 1]; n = round((z1 - z0) / .34); r = (z1 - z0) / (2 * n); run = min(.27, 2.75 / n); xm = xs - run * n
        k.flight((xs, ya, z0), 180, fw, r, run, n, C, T, (1,) if 0 else (-1,), True); k.box((xm - ix0, 2 * fw + .2, .18), ((xm + ix0) / 2, iy0 + fw + .1, z0 + n * r - .09), C); k.flight((xm, yb2, z0 + n * r), 0, fw, r, run, n, C, T, (-1, 1), True)
        k.box((ix1 - xs, iy1 - iy0, .2), ((ix1 + xs) / 2, 0, z1 - .1), C); k.box((xs - ix0 - 1.9 if 0 else .01, .01, .01), (xs, 0, z1 - .1), C); k.railing([(xs + .05, iy0 + .05, z1), (xs + .05, iy0 + fw + .02, z1)], 1.05, T, "horizontal") if i == 3 else None; k.box((1.1, .14, .06), (17.0, 0, z1 - .24), LC); k.pic("level%d" % min(4, i + 1), .5, .5, (ix1 - .01, iy1 - .5 if 0 else 1.6 if i else 1.7, z0 + 1.7), 180) if i else None
        k.box((.12, 1.0, .05), (ix0 + .3, iy0 + 1.3, z0 + n * r + 2.0) if 0 else (ix0 + .1, iy0 + 1.3, z0 + n * r + 1.9), LC)
    # lift: glass shaft with a cabin
    lx0, lx1, ly0, ly1 = 13.4, 15.5, .62, iy1; k.box((lx1 - lx0, ly1 - ly0, .6), ((lx0 + lx1) / 2, (ly0 + ly1) / 2, H - .7), MD); [k.box((.08, .08, H - 1), (x, y, H / 2 - .5), MD) for x in (lx0, lx1) for y in (ly0, ly1 - .04)]; k.quad((lx0, ly0, 0), (lx1, ly0, 0), (lx1, ly0, H - 1), (lx0, ly0, H - 1), "Glass_Store"); k.box((1.8, 1.6, 2.3), ((lx0 + lx1) / 2, (ly0 + ly1) / 2, Z[1] + 1.2), "@lgrey", bevel=.02); k.box((1.5, .02, 1.6), ((lx0 + lx1) / 2, ly0 + .06, Z[1] + 1.3), LC)
    for i, z in enumerate(Z): k.box((.1, ly1 - ly0, .3), (lx1 + .02, (ly0 + ly1) / 2, z + 2.45), MD); k.pic("elevator", 1.35, 2.25, (lx1 + .05, (ly0 + ly1) / 2, z + 1.14)); k.box((.03, .1, .16), (lx1 + .06, ly1 - .1, z + 1.1), "@chrome")
    k.facade((lx1, ly0), (lx1, ly1), Z[0], H - 1, MD) if 0 else None
    k.box((tx1 - tx0 + .3, 2 * ty + .3, .3), ((tx0 + tx1) / 2, 0, H + .1), T, bevel=.05); k.box((tx1 - tx0 - .4, 2 * ty - .4, .1), ((tx0 + tx1) / 2, 0, H + .28), "Roof_Gravel" if 0 else C); k.box((.9, 2.6, .14), (tx1 - .05, -ty + 1.6, 3.05), CO, bevel=.03); k.cyl(.09, .02, (tx1 + .2, -ty + 1.6, 2.97), LC, 12); k.quad((ix0, iy1, H - .42), (ix1, iy1, H - .42), (ix1, iy0, H - .42), (ix0, iy0, H - .42), "@white")
    k.pic("pay", .7, .35, (tx1 + .012, -ty + 3.4, 2.6)); k.box((.36, .7, 1.6), (tx1 + .1, -ty + 3.8, .82), T, bevel=.03); k.pic("pay", .5, .25, (tx1 + .285, -ty + 3.8, 1.35)); k.box((.02, .34, .22), (tx1 + .285, -ty + 3.8, 1.08), "@sky"); k.pic("stair", .4, .4, (tx1 + .012, -ty + .36, 1.9)); k.prop("vending_soda", (12.5, 1.6 + .2, 0), -90) if 0 else None
    # signs: tall light box on the tower, round P on top
    k.sign("Sign_DT_Parking", 1.25, 5.0, (tx1 + .14, .2 if 0 else 0.2, 8.6), 0, .22, MD) if 0 else k.sign("Sign_DT_Parking", 1.5, 6.0, (15.2, -ty - .18, 14.0 - .2), -90, .26, MD); k.sign("Sign_DT_Parking", 1.5, 6.0, (15.2, ty + .18, 14.0 - .2), 90, .26, MD)
    with k.at((tx1 - .3, 0, H + 1.9)): k.cyl(1.55, .4, (0, 0, 0), MD, 40, axis="x"); k.cyl(1.4, .42, (0, 0, 0), "@blue", 40, axis="x"); [k.tube([(q * .23, cos(a) * 1.47, sin(a) * 1.47) for a in np.linspace(0, 2 * pi, 41)[:-1]], .035, "Neon_Blue", 6, True) for q in (-1, 1)]; k.text("P", 2.3, (.21, -.02, -.84), "Lamp_Inside", "@white", .1); k.text("P", 2.3, (-.21, .02, -.84), "Lamp_Inside", "@white", .1, 180); [k.box((.2, .14, .7), (0, q * .7, -1.6), MD) for q in (-1, 1)]
    # ---- ceilings: tube lights, sprinkler and cable runs; roof: lamps, solar roofs over the middle row
    for i in range(4):
        zc = Z[i + 1] - th
        for x in (-2.2, 8.7): [k.box((.16, 1.5, .08), (x, y, zc - .09), LC) for y in (-16.6, -9.2, 0, 9.2, 16.6)]
        k.tube([(-5.0, -19.3, zc - .21), (-5.0, 19.3, zc - .21)], .045, "@red", 7) if i < 2 else None; k.tube([(6.4, -19.3, zc - .21), (6.4, 19.3, zc - .21)], .06, "@lgrey", 7) if i < 2 else None
    for y in (-13.2, 13.2): k.box((.12, .3, .7), (1.3 + .38, y, 1.3), "@red", bevel=.02)
    for s_ in (-1, 1): k.cyl(.45, .06, (-10.3, s_ * 13.6, 2.6), "@orange", 24, axis="y"); [k.cyl(.39, .02, (-10.3, s_ * 13.6 + q * .035, 2.6), "@glassb", 24, axis="y") for q in (-1, 1)]
    z = Z[4]
    for y in (-16.6, 16.6):
        for x in (-6, 7): k.cyl(.3, .6, (x, y - np.sign(y) * -2.6, z), C, 16); k.cyl(.07, 4.4, (x, y - np.sign(y) * -2.6, z + .6), MD, 10); [k.box((1.3, .3, .1), (x + q * .8, y - np.sign(y) * -2.6, z + 5.0), MD, bevel=.02) for q in (-1, 1)]; [k.box((.9, .22, .02), (x + q * .9, y - np.sign(y) * -2.6, z + 4.94), LC) for q in (-1, 1)]
    for y in (-10.4, -5.2, 0, 5.2, 10.4): k.tube([(3.35, y, z), (3.35, y, z + 2.6)], .09, "@white", 10); k.sweep([(-.06, -.1), (.06, -.1), (.06, .1), (-.06, .1)], [(.6, y, z + 2.45), (6.1, y, z + 3.15)], "@white")
    for j in range(8):
        for i in range(3): a, b = .7 + i * 1.8, .7 + (i + 1) * 1.8 - .04; f = lambda x: z + 2.56 + (x - .6) * .127; y = -11.9 + j * 2.98; k.add([(a, y, f(a)), (b, y, f(b)), (b, y + 2.9, f(b)), (a, y + 2.9, f(a))], [(0, 1, 2, 3)], "@navy"); k.add([(a, y, f(a) - .05), (b, y, f(b) - .05), (b, y + 2.9, f(b) - .05), (a, y + 2.9, f(a) - .05)], [(3, 2, 1, 0)], "@lgrey")
    k.far = True
    for zz, a, b in ((Z[1], (X1 - .25, ty + .5), (X1 - .25, 13)), (Z[1], (X1 - .25, -13), (X1 - .25, -ty - .5)), (Z[4], (X1 - .25, ty + .6), (X1 - .25, 19)), (Z[4], (X1 - .25, -19), (X1 - .25, -ty - .6))): 
        with k.face(a, b, zz + .95): L = math.hypot(b[0] - a[0], b[1] - a[1]); k.box((.36, L, .3), (0, L / 2, .1), C, bevel=.02) if 0 else None; k.trail((.2, .1, 0), (.2, L - .1, 0), 1.6, int(L * 1.8), mats=["@leaf2", "@leaf4", "@leaf1"])
    k.far = False
    k.prop("trash_bin", (17.6, 3.4, 0)); k.prop("bike_rack", (18.0 - .2, 0, 0)) if 0 else None; k.prop("dumpster", (-15.9, 18.2, 0), 90) if 0 else None; k.bin(-16, 17.5); k.bin(-16, 18.3, "blue"); k.prop("sign_noparking", (18.2, 12.9, 0)) if 0 else None
    k.point("door", tx1 + 1.2, -ty + 1.6, 0); k.point("car_in", X1 + 3.5, -16.5, 0, 180); k.point("car_out", X1 + 3.5, 16.5, 0, 0); k.point("pay", tx1 + 1.0, -ty + 3.8, 0, 180); k.point("ramp_up", -13.6, -16, 0, 90); k.point("roof", 12, 10, Z[4])
    k.light("rect", (-2.2, -9, Z[1] - .5), 1400, "dfeaff", 13, size=(.3, 8)); k.light("rect", (-2.2, 9, Z[1] - .5), 1400, "dfeaff", 13, size=(.3, 8)); k.light("rect", (8.7, -12, Z[1] - .5), 1400, "dfeaff", 13, size=(.3, 8)); k.light("rect", (8.7, 12, Z[1] - .5), 1400, "dfeaff", 13, size=(.3, 8)); k.light("point", (17.0, 0, 2.9), 600, "dfeaff", 6); k.light("rect", (-13.6, -16, Z[1] - .5), 900, "dfeaff", 11, size=(4, .3))
    k.person(19.2, -.4); k.person(4, -16.6)
    k.done([("front", (56, -34, 12), (0, 0, 6.6), 36), ("street", (31, 17, 1.7), (8, -2, 6.5), 22), ("back", (-54, 34, 14), (0, 0, 6.4), 36), ("close", (23, -8, 1.7), (14, -13, 2.6), 24), ("inside", (11, -16.5, 1.7), (-10, -2, 1.6), 20), ("ramp", (-8, -17.5, 1.7), (-14, -4, 2.4), 22), ("roof", (34, 26, 38), (0, 0, 11), 34), ("tower", (22.6, 3.6, 1.7), (15, -.8, 2.6), 22), ("night", (38, 24, 3), (4, -1, 8), 26, 1)])


TABLE = dict(bank_sol=bank_sol, parking_deck=parking_deck)
if __name__ == "__main__": main(TABLE)
