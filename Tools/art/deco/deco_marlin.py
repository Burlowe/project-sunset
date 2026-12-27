"""Marlin House, 20 x 22 m, 3 floors: a little ocean liner. Round "bow" tower with portholes and glass blocks on its right-hand side, ribbon windows round the other corner, a deck over the restaurant terrace."""
from lib import *

A, W, T = "Stucco_Aqua", "Stucco_White", "Trim_White"


def build(k):
    k.swap = {"Trim_Chrome": "Metal_Grey"}
    R = random.Random(3); F1, F2, F3, RF = .15, 4.25, 7.45, 10.7                                   # floor heights, roof
    # ---- upper body: ribbon windows wrap round the left front corner
    B = Path(rnd([(-9.6, -9.5), (8.2, -9.5), (8.2, 9.6, 2.6), (-9.6, 9.6)]), True); u = B.u; ops = []
    for z in (F2, F3):
        a, b = u(8.2, .55), u(3.6, 9.6); ops.append((a, b, z + .95, z + 2.45, win(9, 3, y=.17)))
        for x in (1.2, -1.4, -4.0, -6.6): c = u(x, 9.6); ops.append((c - .6, c + .6, z + .95, z + 2.4, win(2, 3) if x > 0 else jalousie()))
        for i, x in enumerate((-7.2, -4.2, -1.2, 1.8)): c = u(x, -9.5); ops.append((c - .65, c + .65, z + .95, z + 2.4, win(2, 3, ac=i == 1 and z == F3)))
        c = u(4.75, -9.5) - .1; ops.append((c - .55, c + .55, z + 1.1, z + 2.2, porthole(T, wallmat=A, big=.18)))
        for i, y in enumerate((-7.4, -3.6, 3.4, 7.2)): c = u(-9.6, y); ops.append((c - .65, c + .65, z + 1.0, z + 2.35, win(2, 2) if i % 3 else jalousie()))
        c = u(-9.6, 0); ops.append((c - .45, c + .45, z + 1.3, z + 2.2, porthole(T, wallmat=A)))
    wall(k, B, 3.9, RF, A, ops, .32); parapet(k, B, RF, 11.75, A, T, .25, .07, .1, "Roof_Gravel", RF + .02)
    for z in (F2, F3): brow(k, B, u(8.2, .1), u(3.1, 9.6), z + 2.58, .72, .13, T, "Neon_Cyan" if z == F2 else None); band(k, B, z + .74, .1, .05, T, u(8.2, .1), u(3.1, 9.6)); [brow(k, B, u(x, 9.6) - .75, u(x, 9.6) + .75, z + 2.5, .42, .09) for x in (1.2, -1.4, -4.0, -6.6)]; [brow(k, B, u(x, -9.5) - .8, u(x, -9.5) + .8, z + 2.5, .42, .09) for x in (-7.2, -4.2, -1.2, 1.8)]
    stripes(k, B, 10.62, 3, .19, .08, .05, T, u(8.2, -3.6), u(-9.6, 9.6) - .05)
    band(k, B, 3.72, .3, .05, T, 0, u(8, -9.5)); band(k, B, 3.72, .3, .05, T, u(3, 9.6), B.L)
    # ---- entrance bay with the leaping marlin
    k.prism(rounded_rect(7.9, 8.75, -3.35, .1, .25, 5, "ad"), 3.95, 12.35, W, bevel=.03); k.box((.98, 3.65, .1), (8.33, -1.62, 12.4), T, bevel=.025)
    for y in (-3.1, -.15): k.box((.14, .12, 8.0), (8.78, y, 8.15), A, bevel=.03)
    with k.at((8.8, -1.65, 8.25), 0, 0, -40): drawing(k, "marlin", 1.95, (0, .0, -.85), a="Neon_Cyan", b="Neon_Pink", r=.024, stand=.09)
    for i in range(3): k.tube([(8.79, -2.75, 5.35 + .2 * i)] + [(8.79, -2.75 + 2.2 * t / 14, 5.35 + .2 * i + .07 * math.sin(t * .9)) for t in range(15)], .016, "Neon_Cyan" if i < 2 else "Neon_Pink", 6)
    # ---- bow tower
    cx, cy, r = 7.55, -6.55, 3.2; C = Path(arc(cx, cy, r, -180, 180, 6), True); cu = lambda t: C.u(cx + r * cos(t), cy + r * sin(t)); ops = []
    for z in (5.35, 8.05): ops += [(cu(t) - .6, cu(t) + .6, z - .1, z + 1.1, porthole(T, wallmat=W, big=.18)) for t in (-62, 0, 62)]
    ops += [(cu(a), cu(b), .15, 3.0, shop(n, .55, T, basemat=A, transom=.5)) for a, b, n in ((-88, -50, 2), (-42, -4, 2), (4, 36, 2))]; ops += [(cu(-138), cu(-122), 5.1, 9.3, blocks())]
    for t in (-92, -46, 0, 40): p = (cx + (r + .02) * cos(t), cy + (r + .02) * sin(t)); k.box((.12, .16, 3.0), (*p, 1.75), A, bevel=.04, yaw=t)
    wall(k, C, 0, 11.9, W, ops, .3, inner=W); band(k, C, 3.55, .55, .1, T); band(k, C, 0, .4, .05, A); stripes(k, C, 7.0, 3, .19, .08, .05, A); stripes(k, C, 9.85, 3, .19, .08, .05, A)
    slab(k, arc(cx, cy, r + .55, -180, 172, 6), 11.7, 11.9, T, .04, top="Roof_Gravel"); edge(k, Path(arc(cx, cy, r + .55, -120, 120, 6)), 0.01, 14, 11.8, .03, "Neon_Pink")
    D = Path(arc(cx - .2, cy, 2.15, -180, 180, 9), True); du = lambda t: D.u(cx - .2 + 2.15 * cos(t), cy + 2.15 * sin(t)); wall(k, D, 11.9, 13.55, A, [(du(-108), du(108), 12.45, 13.2, win(9, 1, T, y=.1, sill=.05, leaf=False))], .2)   # the bridge
    slab(k, arc(cx - .2, cy, 2.62, -180, 171, 9), 13.5, 13.66, T, .04, top="Roof_Gravel"); k.cyl(.9, .28, (cx - .2, cy, 13.66), T, 28); pipe_rail(k, [(*p, 11.9) for p in arc(cx, cy, r + .4, -128, 128, 8)], .95, T, 3)
    mx = cx - .2; flag(k, mx, cy, 13.9, 4.3, ("Trim_White", A), (1.5, .8), 118); k.tube([(mx, cy - 1.0, 16.4), (mx, cy + 1.0, 16.4)], .02, T, 6); [hang(k, (mx, cy + s, 16.4), (mx - .0 + .4, cy + s * 2.0, 13.66), .05, .006) for s in (-1, 1)]; k.lathe([(0, 0), (.09, .02), (.09, .16), (0, .2)], (mx, cy, 16.8), "Lamp_Warm", 12)
    # ---- ground floor: restaurant with a terrace under the deck
    G = Path(rnd([(-9.6, -9.5), (6.9, -9.5), (6.9, 9.3, 1.6), (-9.6, 9.3)]), True); g = G.u; ops = [(g(6.9, -2.75), g(6.9, -.55), F1, 3.15, door(2, T, "Wood_Dark", y=.18, transom=.55, pull="Trim_White")), (g(6.9, .05), g(6.9, 3.35), F1, 3.1, shop(3, .4, T, basemat=A, transom=.55)), (g(6.9, 3.75), g(6.9, 7.05), F1, 3.1, shop(3, .4, T, basemat=A, transom=.55)), (g(6.9, 7.35), g(3.4, 9.3), F1, 3.1, shop(4, .4, T, basemat=A, transom=.55))]
    for x in (1.2, -1.6): c = g(x, 9.3); ops.append((c - .6, c + .6, 1.1, 2.6, win(2, 3)))
    c = g(-5.6, 9.3); ops += [(c - .5, c + .5, 0.05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None)), (c - 2.6, c - 1.4, 2.1, 2.8, grille())]
    for x in (-7.2, -4.2, -1.2): c = g(x, -9.5); ops.append((c - .65, c + .65, 1.1, 2.5, win(2, 3) if x > -5 else jalousie()))
    c = g(1.55, -9.5); ops += [(c - .5, c + .5, .05, 2.2, door(1, T, "Wood_Dark", y=.1, style="port", pull=T)), (c + 1.5, c + 2.6, 2.2, 2.9, grille())]
    c = g(-9.6, 5.6); ops += [(c - 1.3, c + 1.3, 0.05, 2.75, shutter())]; c = g(-9.6, 1.4); ops += [(c - .5, c + .5, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None))]; c = g(-9.6, -3.2); ops += [(c - .8, c + .8, 1.5, 2.5, jalousie())]; c = g(-9.6, -7.0); ops += [(c - .55, c + .55, .3, 2.0, grille())]
    wall(k, G, 0, 3.95, W, ops, .3, inner=W, reveal=W); under(k, B, 3.9, W); band(k, G, 0, .42, .045, A, g(3, 9.3), G.L); band(k, G, 0, .42, .045, A, 0, g(1.0, -9.5)); band(k, G, 0, .42, .045, A, g(2.1, -9.5), g(5.6, -9.5)); stripes(k, B, 7.0, 3, .19, .08, .05, T, 0, u(6.3, -9.5)); band(k, G, 3.3, .07, .04, A, 0, g(5.6, -9.5)); band(k, G, 3.15, .07, .04, A, 0, g(5.6, -9.5)); brow(k, G, g(.7, -9.5), g(2.4, -9.5), 2.5, .8, .1, T); slab(k, [(.8, -10.0), (2.3, -10.0), (2.3, -9.4), (.8, -9.4)], 0, .05, "Terrazzo_White", .015); duct(k, [(3.6, -9.76, 2.55), (3.6, -9.76, 12.0), (3.6, -8.9, 12.0)], .4, .32, wall="y")
    # terrace floor, one step up, and the deck above it on thin columns
    P = [(6.6, -3.45), (10.75, -3.45), (10.75, 9.75, 2.6), (3.2, 9.75), (3.2, 9.2), (6.6, 9.2)]; slab(k, rnd(P), 0, F1, "Terrazzo_White", .025); slab(k, rnd([(10.6, -2.85), (11.0, -2.85, .2), (11.0, -.35, .2), (10.6, -.35)]), 0, .08, "Terrazzo_White", .02)
    DK = [(7.0, -3.7), (10.5, -3.7, .5), (10.5, 9.95, 3.2), (3.0, 9.95), (3.0, 9.3), (7.0, 9.3)]; slab(k, rnd(DK), 3.72, 4.22, T, .05, under=W, top="Terrazzo_White"); E = Path(rnd([(7.4, -3.7), (10.5, -3.7, .5), (10.5, 9.95, 3.2), (3.0, 9.95)], False)); band(k, E, 3.9, .16, .035, A); k.tube([(*p, 3.78) for p in E.sub(0, E.L, -.03)], .02, "Neon_Cyan", 6); k.tube([(*p, 4.16) for p in E.sub(0, E.L, -.03)], .02, "Neon_Cyan", 6)
    bulbs(k, [(*p, 3.72) for p in E.sub(.4, E.L - .2, .22)], .34, .032, "Lamp_Warm", T, (0, 0, -1)); pipe_rail(k, [(*p, 4.22) for p in E.sub(.1, E.L - .1, .16)], 1.0, T, 4)
    for y in (-3.05, .0, 3.55, 7.1): column(k, 10.05, y, F1, 3.72, .1, T, 2, None, 18)
    column(k, 7.55, 9.35, F1, 3.72, .1, T, 2, None, 18)
    letters(k, "MARLIN HOUSE", .62, (10.42, 3.2, 4.4), kind="channel", neon="Neon_Pink", mat=T, depth=.11); k.tube([(10.4, -.05, 4.34), (10.4, 6.45, 4.34)], .025, T, 6); [k.tube([(10.4, y, 4.22), (10.4, y, 5.02)], .018, T, 6) for y in np.linspace(.1, 6.3, 6)]
    letters(k, "HOTEL", .42, (8.79, -1.62, 11.2), kind="channel", neon="Neon_Pink", mat=A, depth=.09)
    # inside: bar, tables, lamps
    room(k, 1.6, 6.62, -3.3, 9.0, F1, 3.7, "Terrazzo_White", W, W, "XY"); k.box((.5, 6.4, 1.05), (3.0, 4.6, F1 + .53), "Wood_Dark", bevel=.02); k.box((.62, 6.6, .06), (3.0, 4.6, F1 + 1.09), T, bevel=.015); [k.box((.02, 6.2, .1), (3.26, 4.6, F1 + .25 + .25 * i), A) for i in range(3)]
    for i, z in enumerate((1.35, 1.75, 2.15)): k.box((.28, 5.6, .035), (1.78, 4.6, F1 + z), "Wood_Dark"); bottles(k, (1.8, 2.0), (1.8, 7.2), F1 + z + .02, 20, ("Trim_White", "Wood_Dark", A, "Lamp_Warm"), i)
    [stool(k, 3.65, 2.0 + .95 * i, F1, A, T) for i in range(6)]; [pendant(k, 3.1, 2.2 + 1.6 * i, 3.7, .75, .17, T, "Lamp_Warm", "bell") for i in range(4)]; k.box((.6, 2.2, 1.1), (2.6, -1.7, F1 + .55), "Wood_Dark", bevel=.03); k.box((.7, 2.35, .05), (2.6, -1.7, F1 + 1.12), T, bevel=.01); drawing(k, "marlin", .8, (1.64, -1.7, 1.9), a=A, b=T, r=.03); [pendant(k, 5.2, y, 3.7, .6, .2, T, "Lamp_Warm") for y in (-1.6, 1.8, 4.8, 7.8)]
    [table(k, 5.5, y, F1, .36, "Wood_Dark", "Metal_Dark", seed=i) or [chair(k, 5.5, y + s * .72, F1, -90 * s, T, A) for s in (-1, 1)] for i, y in enumerate((1.7, 4.4, 7.2))]; pot(k, 6.1, -.35, F1, .24, .45, T, "palm", 1.0); pot(k, 6.1, -2.95, F1, .24, .45, T, "palm", 1.0)
    # terrace furniture, planters, menu, mat
    n = 0
    for x, y in ((8.55, 1.85), (8.55, 5.35), (8.5, 8.0)):
        table(k, x, y, F1, .4, T, "Metal_Dark", seed=int(y * 7))
        for a in (35, 145, 215, 325) if y > 5.5 or y < 2 else (0, 90, 180, 270): n += 1; X, Y = x + .78 * cos(a), y + .78 * sin(a); chair(k, X, Y, F1, a + 180, T, A); k.point(f"seat_{n}", X, Y, F1 + .47, a + 180)
    planter(k, (10.45, .35), (10.45, 3.2), .36, .5, W, T, "mix", 1, F1); planter(k, (10.45, 3.9), (10.45, 6.6), .36, .5, W, T, "mix", 3, F1); menuboard(k, 9.75, -.35, F1, 12); mat_(k, 7.7, -1.65, F1, 0, 1.9, 1.0); pot(k, 7.45, .0, F1, .27, .6, A, "agave", 1.1); pot(k, 7.45, -3.2, F1, .27, .6, A, "agave", 1.1)
    [sconce(k, 6.92, y, 2.35, 0, T) for y in (-3.05, -.25)]; [sconce(k, 6.92, y, 2.45, 0, T, s=.8) for y in (3.55, 7.2)]; number(k, "214", .26, (6.93, -1.65, 3.33), 0, "Metal_Dark"); k.point("door", 7.5, -1.65, F1, 0); k.point("terrace", 9.4, 3.5, F1, 0)
    # inside the bow: a lounge chair and a lamp behind the shop window
    k.cyl(2.9, .02, (cx, cy, .5), "Terrazzo_White", 40); k.box((.08, 5.4, 2.9), (5.86, -6.55, 1.95), A); k.cyl(2.9, .02, (cx, cy, 3.4), W, 40); chair(k, 8.7, -7.2, .5, 15, "Wood_Dark", W, "club"); chair(k, 8.7, -5.9, .5, -15, "Wood_Dark", W, "club"); lampstand(k, 7.9, -6.5, .5, 1.6, "Metal_Dark", "Lamp_Warm"); pot(k, 7.2, -8.2, .5, .22, .4, T, "palm", .9)
    # ---- sides, back, roof
    k.prop("vine_bougainvillea", (-2.7, -9.52, 0), -90, .8); k.prop("bin_wheelie_green", (-10.3, 6.9, 0), 180)
    downpipe(k, B, u(-9.2, -9.5), .1, 10.6); downpipe(k, B, u(-9.0, 9.6), .1, 10.6); downpipe(k, B, u(-9.6, 9.1), .1, 10.6); meters(k, G, g(-8.3, -9.5), 1.0, 3, 3.9); [bulkhead(k, *G.at(g(*q), 0), 2.45, G.yaw(g(*q))) for q in ((-9.6, 1.4), (-9.6, 5.6), (-5.6, 9.3), (-6, -9.5), (.75, -9.5))]
    duct(k, [(-9.95, -7.0, 1.2), (-9.95, -7.0, 11.9), (-9.0, -7.0, 11.9), (-7.4, -7.0, 11.9)], .5, .4); [k.box((.3, .56, .035), (-9.8, -7.0, z), "Metal_Dark") for z in (3.4, 6.6, 9.8)]; hang(k, (-9.65, 8.2, 3.6), (-9.65, .6, 3.55), .12); hang(k, (-9.65, 8.2, 3.55), (-9.65, .6, 3.5), .2); cable(k, [(-9.63, .6, 3.5), (-9.63, .6, 10.6), (-9.63, .4, 11.9)]); k.box((.2, .5, .7), (-9.72, 8.35, 3.5), "Metal_Grey", bevel=.02)
    ac(k, -10.3, -4.9, 0, 180, .95); ac(k, -10.3, -3.7, 0, 180, .95); [k.tube([(-10.0, y, .4), (-9.72, y, .4), (-9.72, y, 3.0)], .025, "Metal_Dark", 6) for y in (-4.6, -3.4)]; k.prop("dumpster", (-10.35, 8.1, 0), 90); k.box((.9, 1.2, .12), (-10.05, 1.4, .06), "Terrazzo_White", bevel=.02); [k.box((.5, .4, .3), (-10.2, 3.2 + .1 * i, .15 + .31 * i), "Wood_Dark", bevel=.01, yaw=8 * i) for i in range(3)]
    stairhouse(k, -4.5, 3.4, RF, 3.0, 3.6, 2.5, 180, A, T); ac(k, -1.2, -3.0, RF); ac(k, -1.2, -1.5, RF); ac(k, -3.0, -3.0, RF, 90); duct(k, [(-1.2, -4.0, RF + .5), (-1.2, -7.4, RF + .5), (-4.6, -7.4, RF + .5)], .5, .35, feet=.32); mushroom(k, 3.5, 5.6, RF); mushroom(k, 3.5, 2.6, RF); [vent(k, x, y, RF) for x, y in ((1.5, 7.6), (-7.6, 6.8), (-6.2, -1.0))]; dish(k, -7.6, 1.0, RF, 200); antenna(k, -8.2, -8.2, RF, 3.2, 20); k.box((.9, .9, .3), (5.6, -1.4, RF + .15), "Metal_Grey", bevel=.02)
    k.light("point", (9.0, 1.6, 3.35), 900, "ffd9a0", 7); k.light("point", (9.0, 6.2, 3.35), 900, "ffd9a0", 7); k.light("spot", (8.4, -1.65, 3.6), 900, "ffe2b0", 7, 60); k.light("point", (4.4, 4.2, 2.9), 1200, "ffcf90", 8, night=False); k.light("point", (9.7, -1.65, 8.3), 500, "35e6ff", 6)


PICS = dict(shots=("front", "left", "street", "back", "door", "side", "bow"), night=("left", "street"), extra=dict(bow=((17, -9, 1.65), (8, -4, 4.4), 20)))
