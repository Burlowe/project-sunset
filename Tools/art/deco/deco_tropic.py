"""Tropic Star, 18 x 20 m, 3 floors, mint and lilac: the angular one. Zigzag bays, a tall faceted pylon in the middle with a neon star, chevron reliefs, an entrance in a pointed portal, star terrazzo."""
from lib import *

A, L, T, FL = "Stucco_Mint", "Stucco_Lilac", "Trim_White", "Terrazzo_White"


def zig(k, path, z, h, step, out, mat, a=None, b=None):
    """Frieze of little pyramids."""
    a, b = 0 if a is None else a, path.L if b is None else b; n = max(1, round((b - a) / step)); e = (b - a) / n
    for i in range(n):
        p, q, m = path.at(a + e * i), path.at(a + e * (i + 1)), path.at(a + e * (i + .5), -out); k.add([(*p, z), (*q, z), (*q, z + h), (*p, z + h), (*m, z + h / 2)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mat)


def build(k):
    k.swap = {"Deco_GlassBlock": "Glass_Window", "Trim_Chrome": "Metal_Grey"}
    F = [.15, 4.15, 7.2]; RF = 10.25; X = 6.6; V = 8.0
    # ---- body with two pointed bays left and right of the pylon
    C = [(-8.8, -8.8), (X, -8.8), (X, -7.7), (V + .35, -5.3), (X, -2.9), (X, 2.9), (V + .35, 5.3), (X, 7.7), (X, 8.8), (-8.8, 8.8)]; B = Path(C, True); u = B.u; ops = []; n = 0
    for z in F[1:]:
        for s in (-1, 1):
            for y0, y1, x0, x1 in ((7.7, 5.3, X, V + .35), (5.3, 2.9, V + .35, X)):
                a, b = sorted((u(x0, s * y0), u(x1, s * y1))); ops.append((a + .34, b - .34, z + .85, z + 2.35, win(2, 3, y=.16)))
            for i, x in enumerate((4.2, .9, -2.4, -5.8)): c = u(x, s * 8.8); ops.append((c - .6, c + .6, z + .85, z + 2.25, jalousie() if i in (1, 3) else win(2, 3, ac=(i == 2 and s < 0 and z == F[1]))))
        for i, y in enumerate((-6.8, -3.4, 3.4, 6.8)): c = u(-8.8, y); ops.append((c - .65, c + .65, z + .9, z + 2.25, win(2, 2, ac=(i == 1)) if i % 2 else jalousie()))
        c = u(-8.8, 0); ops.append((c - .45, c + .45, z + .7, z + 2.4, blocks()))
    wall(k, B, 3.75, RF, A, ops, .3); parapet(k, B, RF, 11.0, A, T, .24, .07, .1, "Roof_Gravel", RF + .02)
    for j, z in enumerate(F[1:]):
        for s in (-1, 1):                                                          # pointed eyebrows and spandrels with chevrons
            Q = [(X - .1, s * 8.3), (X + .42, s * 8.3), (V + 1.0, s * 5.3), (X + .42, s * 2.62), (X - .1, s * 2.62)]; slab(k, Q, z + 2.45, z + 2.57, T, .025); k.tube([(X + .45, s * 8.3, z + 2.51), (V + 1.04, s * 5.3, z + 2.51), (X + .45, s * 2.62, z + 2.51)], .02, "Neon_Purple" if j else "Neon_Cyan", 6); a, b = sorted((u(X, s * 7.7), u(X, s * 2.9))); band(k, B, z + .68, .1, .06, T, a, b); zig(k, B, z + .1, .46, .55, .09, L, a + .1, (a + b) / 2 - .06); zig(k, B, z + .1, .46, .55, .09, L, (a + b) / 2 + .06, b - .1)
            for x in (4.2, .9, -2.4, -5.8): c = u(x, s * 8.8); brow(k, B, c - .75, c + .75, z + 2.35, .4, .09, r=.02)
            k.box((.14, .2, 3.0), (V + .36, s * 5.3, z + 1.6), T, bevel=.04)
    zig(k, B, 10.3, .5, .55, .09, L, u(X, -8.8), u(X, 8.8)); band(k, B, 10.2, .07, .05, T, u(2, -8.8), u(2, 8.8)); band(k, B, 10.82, .07, .05, T, u(2, -8.8), u(2, 8.8)); [zig(k, B, 10.3, .5, .55, .09, L, a, b) for a, b in ((u(2.2, -8.8), u(X, -8.8) - .03), (u(X, 8.8) + .03, u(2.2, 8.8)))]
    for s in (-1, 1): k.prism([(X - 1.0, s * 7.2), (V + .45, s * 5.3), (X - 1.0, s * 3.4)], 10.95, 11.7, A, bevel=.03); k.prism([(X - 1.0, s * 6.7), (V + .1, s * 5.3), (X - 1.0, s * 3.9)], 11.7, 12.2, L, bevel=.03); k.prism([(X - 1.0, s * 6.2), (V - .25, s * 5.3), (X - 1.0, s * 4.4)], 12.2, 12.55, T, bevel=.03)
    # ---- pylon: three faceted layers that climb to a point
    for w, x0, h, m, d in ((2.5, 7.5, 12.6, A, .55), (1.75, 7.9, 14.4, L, .55), (1.05, 8.35, 16.0, T, .45)):
        P = [(3.6, -w), (x0 - .1, -w), (x0 + d, 0), (x0 - .1, w), (3.6, w)]; k.prism(P, 3.9, h, m, bevel=.03); k.add([(p[0], p[1], h) for p in P] + [(4.6, 0, h + .95)], [(i, (i + 1) % 5, 5) for i in range(5)], m); k.prism(inset(P, -.07), h - .22, h - .08, T if m != T else L, bevel=.02, bottom=True)
    for s in (-1, 1): [k.prism([(7.0, s * (1.95 + .19 * i) - .06), (7.95 - .06 * i, s * (1.95 + .19 * i) - .06), (8.05 - .06 * i, s * (1.95 + .19 * i)), (7.95 - .06 * i, s * (1.95 + .19 * i) + .06), (7.0, s * (1.95 + .19 * i) + .06)], 4.1, 13.0 - .5 * i, T, bevel=.02) for i in range(3)]; k.tube([(8.34, s * 1.06, 5.2), (8.34, s * 1.06, 15.6)], .02, "Neon_Purple", 6); k.tube([(7.9, s * 1.78, 5.2), (7.9, s * 1.78, 14.1)], .02, "Neon_Cyan", 6)
    for i, z in enumerate((10.95, 11.35, 11.75, 12.15)): k.sweep([(-.04, 0), (.05, 0), (.05, .16), (-.04, .16)], [(8.3 + .02, -1.0, z), (8.86, 0, z + .32), (8.3 + .02, 1.0, z)], L, up=(0, 0, 1))
    k.box((.3, 1.5, 6.6), (8.75, 0, 7.55), L, bevel=.05); k.box((.32, 1.36, 6.46), (8.77, 0, 7.55), T, bevel=.04); [letters(k, c, .56, (8.94, -.32, 10.1 - .74 * i), 0, "channel", "Neon_Purple", mat=L, depth=.07, sw=.11, r=.018) for i, c in enumerate("TROPIC")]; [letters(k, c, .56, (8.94, .32, 8.62 - .74 * i), 0, "channel", "Neon_Cyan", mat=A, depth=.07, sw=.11, r=.018) for i, c in enumerate("STAR")]
    # the star: a solid faceted star with neon lines on both sides, on a short mast in front of the peak
    sz = 17.35
    for sg in (-1, 1):
        S = star(0, 0, 1.25); k.add([(7.6 + sg * .06, p, sz + q) for p, q in S] + [(7.6 + sg * .3, 0, sz)], [((i, (i + 1) % 10, 10) if sg > 0 else ((i + 1) % 10, i, 10)) for i in range(10)], T); S = star(0, 0, 1.42); k.tube([(7.6 + sg * .1, p, sz + q) for p, q in S], .026, "Neon_Pink", 6, True); S = star(0, 0, .78); k.tube([(7.6 + sg * .3, p, sz + q) for p, q in S], .02, "Neon_Cyan", 6, True)
        for i in range(5): t = 90 + 72 * i; k.tube([(7.6 + sg * .1, 1.6 * cos(t), sz + 1.6 * sin(t)), (7.6 + sg * .1, 2.05 * cos(t), sz + 2.05 * sin(t))], .022, "Neon_Pink", 6) if i not in (2, 3) else None
    S = star(0, 0, 1.25); k.add([(7.6 + sg * .06, p, sz + q) for sg in (-1, 1) for p, q in S], [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)][::1], T); k.tube([(7.6, 0, 15.8), (7.6, 0, sz - .3)], .07, T, 10); [k.tube([(7.6, s * .5, sz - .3), (6.6, s * .7, 15.7)], .025, T, 6) for s in (-1, 1)]
    # ---- ground floor
    G = Path([(-8.8, -8.6), (5.4, -8.6), (5.4, 8.6), (-8.8, 8.6)], True); g = G.u; ops = [(g(5.4, -1.35), g(5.4, 1.35), F[0], 3.3, door(2, T, "Wood_Dark", y=.2, transom=.65, side=.32, pull="Trim_Chrome"))]
    for s in (-1, 1):
        a, b = sorted((g(5.4, s * 2.3), g(5.4, s * 5.1))); ops.append((a, b, F[0], 3.15, shop(3, .4, T, basemat=L, transom=.5))); a, b = sorted((g(5.4, s * 5.5), g(5.4, s * 8.3))); ops.append((a, b, F[0], 3.15, shop(3, .4, T, basemat=L, transom=.5)))
        for i, x in enumerate((3.0, -.6)): c = g(x, s * 8.6); ops.append((c - .65, c + .65, 1.2, 2.7, win(2, 3)))
        c = g(-5.2, s * 8.6); ops.append((c - .5, c + .5, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)) if s < 0 else (c - .7, c + .7, 1.9, 2.8, grille()))
    c = g(-8.8, 5.4); ops += [(c - 1.25, c + 1.25, .05, 2.8, shutter())]; c = g(-8.8, 1.8); ops += [(c - .5, c + .5, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)), (c + 2.0, c + 3.3, 1.6, 2.6, jalousie()), (c + 4.6, c + 5.9, 1.6, 2.6, jalousie()), (c + 7.4, c + 8.4, .4, 2.0, grille())]
    wall(k, G, 0, 3.8, L, ops, .3, inner=T); under(k, B, 3.75, L); [band(k, G, 0, .42, .045, A, a, b) for a, b in ((0, g(-5.8, -8.6)), (g(-4.6, -8.6), g(5.4, -8.6)), (g(5.4, 8.6), g(-8.8, 6.8)), (g(-8.8, 4.0), g(-8.8, 2.4)), (g(-8.8, 1.2), G.L))]
    slab(k, [(5.2, -8.75), (9.1, -8.75), (9.1, -3.1), (9.75, 0), (9.1, 3.1), (9.1, 8.75), (5.2, 8.75)], 0, F[0], FL, .025)
    DK = [(5.2, -8.8), (8.9, -8.8), (9.45, -5.6), (8.9, -2.7), (9.95, 0), (8.9, 2.7), (9.45, 5.6), (8.9, 8.8), (5.2, 8.8)]; slab(k, DK, 3.4, 3.95, T, .05, under=T, top=FL); E = Path(DK[:-1]); zig(k, E, 3.52, .3, .42, .06, A, E.u(8.9, -8.8) + .04, E.L - .04); [k.tube([(*p, z) for p in E.sub(.02, E.L - .02, -.04)], .02, "Neon_Pink" if z < 3.6 else "Neon_Cyan", 6) for z in (3.46, 3.88)]; bulbs(k, [(*p, 3.4) for p in E.sub(.3, E.L - .1, .22)], .32, .032, "Lamp_Warm", None, (0, 0, -1))
    R2 = [(5.8, -8.6, 3.95), (8.72, -8.6, 3.95), (9.22, -5.6, 3.95), (8.72, -2.75, 3.95)]; deco_rail(k, R2, .9, T, 1.0, "step"); deco_rail(k, [(x, -y, z) for x, y, z in R2][::-1], .9, T, 1.0, "step")
    for s in (-1, 1):
        for y in (2.5, 5.5, 8.3): k.prism([(8.32, s * y - .2), (8.52, s * y - .2), (8.74, s * y), (8.52, s * y + .2), (8.32, s * y + .2), (8.1, s * y)], F[0], 3.4, A); k.prism([(8.26, s * y - .26), (8.58, s * y - .26), (8.84, s * y), (8.58, s * y + .26), (8.26, s * y + .26), (8.0, s * y)], F[0], F[0] + .28, L, bevel=.03); k.prism([(8.24, s * y - .3), (8.6, s * y - .3), (8.88, s * y), (8.6, s * y + .3), (8.24, s * y + .3), (7.96, s * y)], 3.2, 3.42, T, bevel=.03, bottom=True); k.prism([(8.29, s * y - .24), (8.55, s * y - .24), (8.79, s * y), (8.55, s * y + .24), (8.29, s * y + .24), (8.05, s * y)], 3.02, 3.12, T, bevel=.02, bottom=True)
        planter(k, (8.42, s * 2.95 if s > 0 else -5.05), (8.42, 5.05 if s > 0 else -2.95), .36, .5, A, T, "mix", 2 + s, F[0]); planter(k, (8.42, 5.95 if s > 0 else -7.9), (8.42, 7.9 if s > 0 else -5.95), .36, .5, A, T, "mix", 5 + s, F[0])
        for i, y in enumerate((4.0, 6.9)):
            table(k, 6.95, s * y, F[0], .36, L, "Metal_Dark", seed=i + 9, square=True)
            for j, a in enumerate((90, 270)): n += 1; Q = (6.95 + .74 * cos(a), s * y + .74 * sin(a)); chair(k, *Q, F[0], a + 180, T, L, "bent"); k.point(f"seat_{n}", *Q, F[0] + .47, a + 180)
            pendant(k, 6.95, s * y, 3.4, .25, .17, "Trim_Chrome", "Lamp_Warm")
        with k.at((5.46, s * 1.82, 0)): k.prism([(0, -.3), (.32, 0), (0, .3)], F[0], 3.3, A); k.tube([(.35, 0, .6), (.35, 0, 3.1)], .02, "Neon_Purple", 6)
        k.lathe([(.2, 0), (.24, .05), (.3, .55), (.33, .58), (.33, .62), (.27, .62), (.25, .55)], (9.0, s * 1.75, F[0]), L, 6); k.cyl(.26, .01, (9.0, s * 1.75, F[0] + .55), "Metal_Dark", 6); agave(k, 9.0, s * 1.75, F[0] + .55, .62)
    # star in the floor and the pointed step, chevron crown over the door
    S = star(8.3, 0, 1.05, None, 5, 0); k.add([(*p, F[0] + .004) for p in S], [tuple(range(10))], L); S = star(8.3, 0, .5, None, 5, 0); k.add([(*p, F[0] + .008) for p in S], [tuple(range(10))], "Trim_Chrome");
    mat_(k, 6.3, 0, F[0], 0, 2.0, 1.0); menuboard(k, 7.7, 2.0, F[0], -8); k.point("door", 5.95, 0, F[0], 0); k.point("terrace", 7.6, 5.4, F[0], 0); number(k, "202", .26, (5.4 - .2 + .035, 0, 2.86), 0, "Wood_Dark")
    # inside: small lobby with star wall and a cafe bar
    room(k, .6, 5.12, -8.3, 8.3, F[0], 3.35, FL, T, T, "X"); k.quad((.65, -8.3, F[0]), (.65, 8.3, F[0]), (.65, 8.3, 3.35), (.65, -8.3, 3.35), A); k.box((.6, 2.6, 1.08), (2.0, 0, F[0] + .54), "Wood_Dark"); k.box((.72, 2.8, .06), (2.0, 0, F[0] + 1.1), L, bevel=.015)
    for R0 in (.8, .5): S = star(0, 0, R0); k.tube([(.72, p, 2.2 + q) for p, q in S], .025, "Trim_Chrome" if R0 > .6 else L, 6, True)
    pendant(k, 3.6, 0, 3.35, .25, .4, "Trim_Chrome", "Lamp_Warm", "tier"); k.box((.55, 4.6, 1.08), (2.0, 5.4, F[0] + .54), "Wood_Dark"); k.box((.68, 4.8, .06), (2.0, 5.4, F[0] + 1.1), T, bevel=.015); [stool(k, 2.75, 3.6 + .9 * i, F[0], L, "Trim_Chrome") for i in range(5)]; [k.box((.24, 4.2, .035), (.8, 5.4, z), "Wood_Dark") for z in (1.5, 1.9, 2.3)]; [bottles(k, (.82, 3.5), (.82, 7.3), z, 15, (T, L, "Wood_Dark", "Lamp_Warm"), i) for i, z in enumerate((1.52, 1.92, 2.32))]; [pendant(k, 2.2, y, 3.35, .6, .15, "Trim_Chrome", "Lamp_Warm", "bell") for y in (3.9, 5.4, 6.9)]
    sofa(k, 1.4, -5.6, F[0], 0, 2.4, L, "Trim_Chrome"); [chair(k, 3.9, y, F[0], 180, "Trim_Chrome", A, "club") for y in (-6.3, -4.9)]; table(k, 2.7, -5.6, F[0], .42, T, "Trim_Chrome"); lampstand(k, 1.3, -7.4, F[0], 1.6, "Trim_Chrome", "Lamp_Warm"); pot(k, 4.4, -7.7, F[0], .24, .45, L, "palm", 1.0)
    # ---- back, sides, roof
    k.prop("vine_bougainvillea", (-2.4, 8.62, 0), 90, 1.1); k.prop("bin_wheelie_green", (-9.4, 3.6, 0), 180)
    for z in F[1:]:                                                                          # service balconies with laundry
        for s in (-1, 1): y = s * 3.4; slab(k, [(-8.7, y - 1.05), (-9.7, y - 1.05), (-9.85, y), (-9.7, y + 1.05), (-8.7, y + 1.05)], z + .55, z + .7, T, .025); k.railing([(-8.82, y + 1.0, z + .7), (-9.64, y + 1.0, z + .7), (-9.8, y, z + .7), (-9.64, y - 1.0, z + .7), (-8.82, y - 1.0, z + .7)], .8, "Metal_Dark"); washing(k, (-9.72, y + .95, z + 1.55), (-9.72, y - .95, z + 1.55), (T, L, A), 0, int(z + s)) if s * z < 6 else pot(k, -9.3, y + .6, z + .7, .16, .3, L, "bush", .9)
    [downpipe(k, B, u(*p), .1, 10.0) for p in ((-8.8, 8.4), (-8.8, -8.4), (-8.3, 8.8), (-8.3, -8.8))]; meters(k, G, g(-7.2, -8.6), 1.0, 2, 3.7); [bulkhead(k, *G.at(g(*q)), 2.5, G.yaw(g(*q))) for q in ((-8.8, 1.8), (-8.8, 5.4), (-5.2, -8.6))]; duct(k, [(-9.1, -6.1, 1.2), (-9.1, -6.1, 11.3), (-7.8, -6.1, 11.3)], .45, .36); [k.box((.26, .52, .035), (-8.96, -6.1, z), "Metal_Dark") for z in (3.4, 6.4, 9.4)]
    [ac(k, -9.42, y, 0, 180, .85) for y in (-.6, -1.7)]; k.prop("dumpster", (-9.3, 7.7, 0), 90); hang(k, (-8.85, 8.2, 3.6), (-8.85, -4.8, 3.6), .22); stairhouse(k, -4.2, 0, RF, 3.0, 3.6, 2.5, 180, A, T); [ac(k, -.6, y, RF) for y in (4.6, 5.9, -4.6)]; duct(k, [(-.6, -5.5, RF + .5), (-.6, -7.2, RF + .5), (-4.6, -7.2, RF + .5)], .45, .36, feet=.3); mushroom(k, 2.8, 6.4, RF); mushroom(k, 2.8, -6.4, RF); [vent(k, x, y, RF) for x, y in ((-6.6, 5.4), (-7.0, -3.4), (1.4, 7.6))]; antenna(k, -7.4, 7.4, RF, 3.2, 30); dish(k, -7.6, 3.2, RF, 185)
    for s in (-1, 1): [k.tube([(7.2, s * 1.2, 15.6), (4.4, s * 2.2, RF)], .02, T, 5)]
    k.light("point", (7.2, 5.4, 3.0), 900, "ffd9a0", 7); k.light("point", (7.2, -5.4, 3.0), 900, "ffd9a0", 7); k.light("spot", (7.3, 0, 3.25), 900, "ffe2b0", 7, 65); k.light("point", (3.4, 2.4, 2.7), 1200, "ffcf90", 8, night=False); k.light("point", (9.4, 0, 14.6), 900, "c04dff", 9)


PICS = dict(shots=("front", "left", "street", "back", "door"), night=("left", "street"))
