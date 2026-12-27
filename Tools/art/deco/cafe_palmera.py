"""Café Palmera, 14 x 14 m, one floor, on the corner of the strip and Calle Luna: a small rounded pavilion, open on the two street sides (folded-back windows over a counter), striped awnings, a palm in neon on the roof, tables under parasols."""
from lib import *

A, W, T, FL, WD = "Stucco_Peach", "Plaster_White", "Trim_White", "Tile_Checker", "Wood_Teak"


def folded(n=3, frame="Trim_White"):
    """Bar opening: the glass leaves are folded away to both sides, a wooden counter runs through."""
    def draw(k, S):
        w, h = S.w, S.h; f = .06; S.bar(0, w, h - f, h, .05, .15, frame); S.bar(0, f, 0, h, .05, .15, frame); S.bar(w - f, w, 0, h, .05, .15, frame); S.bar(-.04, w + .04, -.02, .045, -.28, .34, WD)
        for s in (0, 1):
            for i in range(n): u = f + .03 + .055 * i; u = w - u if s else u; [S.bar(u - .018, u + .018, .06, h - f, y, y + .05, frame) for y in (-.32, .2)]; [S.bar(u - .018, u + .018, z, z + .05, -.32, .25, frame) for z in (.06, h - f - .06)]
    return draw


def build(k):
    k.swap = {"Trim_Brass": "Trim_Chrome", "Stucco_White": "Plaster_White", "Fabric_White": T, "Trim_Chrome": "Trim_Chrome", "Neon_Orange": "Neon_Pink"}
    F, H = .03, 3.55; r = 2.2
    # room 9.4 x 9.2 m in the back left; the round corner looks at the crossing
    B = Path(rnd([(-6.6, -3.4), (2.8, -3.4, r), (2.8, 6.4), (-6.6, 6.4)], step=6), True); u = B.u
    ops = [(u(-5.0, -3.4), u(-3.7, -3.4), F, 2.6, None), (u(-3.1, -3.4), u(.2, -3.4), 1.05, 2.75, folded()), (u(2.8, -.7), u(2.8, 2.1), 1.05, 2.75, folded()), (u(2.8, 2.9), u(2.8, 4.7), F, 2.75, None), (u(2.8, 5.0), u(2.8, 6.1), 1.05, 2.75, win(1, 3, y=.14, glass="Glass_Store")), (u(.95, -3.4), u(2.8, -1.5), .95, 2.75, shop(4, 0, T))]
    c = u(-6.6, 4.4); ops += [(c - .5, c + .5, F, 2.2, door(1, T, "Metal_Grey", y=.1, style="service", pull=None)), (c + 1.6, c + 2.7, 1.5, 2.5, win(2, 3, y=.1, glass="Glass_Store")), (c + 4.2, c + 5.3, 1.5, 2.5, win(2, 3, y=.1, glass="Glass_Store")), (c + 6.3, c + 7.2, 1.9, 2.6, grille())]; c = u(-3.6, 6.4); ops += [(c - 2.2, c - 1.0, 2.35, 3.1, win(2, 1, y=.1, glass="Glass_Store")), (c - 5.0, c - 3.8, 2.35, 3.1, win(2, 1, y=.1, glass="Glass_Store"))]
    wall(k, B, 0, H, A, ops, .25, inner=W, reveal=T); parapet(k, B, H, 4.55, A, T, .22, .08, .11, "Roof_Gravel", H + .12); k.add([(*B.at(s, .02), H) for s in B.s[:-1]], [tuple(range(len(B.s) - 1))[::-1]], W)
    for a, b in ((0, u(-5.05, -3.4)), (u(-3.65, -3.4), u(2.8, 2.85)), (u(2.8, 4.75), u(-6.6, 4.95)), (u(-6.6, 3.85), B.L)): band(k, B, 0, .95, .045, "Trim_Aqua", a, b); band(k, B, .95, .06, .07, T, a, b)
    stripes(k, B, 3.75, 3, .2, .08, .05, T); band(k, B, 3.4, .16, .12, T); k.tube([(*p, 3.64) for p in B.sub(u(-6.2, -3.4), u(2.8, 6.2), -.07)], .02, "Neon_Cyan", 6)
    # raised corner drum with the name and the palm
    D = Path(arc(.6, -1.2, 2.5, -112, 22, 6)); DD = D.sub(0, D.L) + D.sub(0, D.L, .2)[::-1]; k.prism(DD, 4.5, 5.35, W, bottom=True, smooth=True); band(k, D, 5.33, .09, .06, T, inn=.2); k.tube([(*p, 5.24) for p in D.sub(.05, D.L - .05, -.05)], .018, "Neon_Pink", 6)
    with k.at((2.35, -2.95, 0), -45): letters(k, "Palmera", 1.0, (.18, 0, 4.5), 0, "tube", "Neon_Pink", T, "script", r=.026, stand=.03); [k.tube([(.16, y, 3.7), (.16, y, 5.6)], .014, T, 6) for y in (-1.3, 0, 1.3)]; k.tube([(.16, -1.75, 4.62), (.16, 1.75, 4.62)], .014, T, 6); drawing(k, "palm", 2.1, (-.9, 0, 5.35), 0, "Neon_Green", "Neon_Pink", .026, .06, back=T); [k.tube([(-.95, y, 4.4), (-.95, y, 7.2)], .02, T, 6) for y in (-.12, .28)]; k.tube([(-.95, .1, 6.6), (-2.6, .1, 4.4)], .02, T, 6)
    # awnings: straight ones over the openings, following the two streets
    for y0, y1 in ((-1.0, 2.45), (2.55, 6.3)): k.awning(y1 - y0, 1.7, .62, (2.86, (y0 + y1) / 2, 3.32), "Awning_Pink")
    k.awning(3.9, 1.7, .62, (-1.45, -3.46, 3.32), "Awning_Pink", -90); k.awning(1.7, 1.3, .5, (-4.35, -3.46, 3.2), "Awning_Pink", -90)
    n = 10                                                                                   # round awning piece over the corner
    V = [p for i in range(n + 1) for a in [-90 + 90 * i / n] for p in ((.6 + 2.26 * cos(a), -1.2 + 2.26 * sin(a), 3.32), (.6 + 3.96 * cos(a), -1.2 + 3.96 * sin(a), 2.7), (.6 + 3.96 * cos(a), -1.2 + 3.96 * sin(a), 2.45))]; W2 = lambda i: 4.6 * i / n
    thin(k, V, [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(n) for j in (0, 1)], "Awning_Pink", .007, [[(W2(i), j), (W2(i), j + 1), (W2(i + 1), j + 1), (W2(i + 1), j)] for i in range(n) for j in (0, 1)])
    # paved terrace, flush with the ground, with a low planted edge
    slab(k, rnd([(-6.8, -6.85), (6.85, -6.85, 3.0), (6.85, 6.85), (-6.8, 6.85)]), 0, .025, "Terrazzo_Pink", .01)
    k.add([(*B.at(s, .24), F) for s in B.s[:-1]], [tuple(range(len(B.s) - 1))], FL)
    # ---- inside: L-shaped bar, coffee machine, shelves, pastry case, menu boards
    k.box((3.0, .62, 1.02), (-1.5, .35, F + .51), "Trim_Aqua", bevel=.02); k.box((3.2, .8, .05), (-1.5, .33, F + 1.045), WD, bevel=.012); [k.box((.03, .02, .8), (-2.9 + .2 * i, .03, F + .5), T) for i in range(15)]
    k.box((.55, 5.6, .9), (-6.05, .8, F + .45), T, bevel=.015); k.box((.6, 5.7, .04), (-6.05, .8, F + .92), WD, bevel=.01); [k.box((.3, 4.6, .035), (-6.2, .4, z), WD) for z in (1.6, 2.05)]; bottles(k, (-6.2, -1.6), (-6.2, .4), 1.62, 9, ("Trim_Aqua", T, WD), 1); [k.lathe([(0, 0), (.035, 0), (.045, .09), (.04, .09), (.03, .01), (0, .01)], (-6.2 + .06 * (i % 2), .7 + .11 * i, 1.62), T, 10) for i in range(18)]; [k.box((.16, .13, .2), (-6.2, -1.5 + .24 * i, 2.17), (T, WD, "Trim_Aqua")[i % 3], bevel=.01) for i in range(16)]
    k.quad((-6.33, -1.9, 2.4), (-6.33, 2.6, 2.4), (-6.33, 2.6, 3.4), (-6.33, -1.9, 3.4), "Metal_Dark"); [sheet(k, (-6.3, -1.3 + 1.1 * i, 2.9), 0, .95, .84, 0, "Metal_Dark", T, WD, i + 3) for i in range(4)]
    with k.at((-6.0, 1.3, F + .94)):                                                              # coffee machine
        k.box((.5, .95, .4), (0, 0, .28), "Trim_Chrome", bevel=.04); k.box((.52, .97, .08), (0, 0, .04), "Metal_Dark", bevel=.01); k.box((.4, .8, .1), (-.02, 0, .53), "Trim_Chrome", bevel=.02); [k.cyl(.035, .07, (.27, y, .2), "Trim_Chrome", 12) or k.tube([(.27, y, .23), (.42, y, .2)], .012, "Metal_Dark", 6) for y in (-.25, .05, .32)]; [k.lathe([(0, 0), (.03, 0), (.04, .07), (.035, .07), (0, .01)], (-.05, -.3 + .1 * i, .58), T, 10) for i in range(7)]
    with k.at((-2.4, .35, F + 1.07)):                                                             # pastry case
        k.box((1.1, .5, .05), (0, 0, .025), "Trim_Chrome", bevel=.01); [k.box((1.06, .44, .015), (0, .02, z), "Trim_Chrome") for z in (.22,)]; k.quad((-.53, -.24, .05), (.53, -.24, .05), (.53, -.18, .42), (-.53, -.18, .42), "Glass_Store"); k.box((1.1, .46, .02), (0, .03, .43), "Trim_Chrome"); [k.lathe([(0, 0), (.045, 0), (.055, .03), (.03, .06), (0, .065)], (-.45 + .13 * i, .0 + .1 * j - .05, z), (WD, "Stucco_Peach", T)[(i + j) % 3], 9) for i in range(8) for j in (0, 1) for z in (.055, .235)]
    k.box((.32, .3, .26), (-.55, .4, F + 1.2), "Metal_Dark", bevel=.02, yaw=0); k.box((.02, .24, .18), (-.55, .24, F + 1.4), "Metal_Dark", yaw=90); k.point("counter", -1.4, -.35, F, 90); k.point("staff", -1.4, 1.2, F, -90)
    [pendant(k, x, .3, H, .7, .17, "Trim_Brass", "Lamp_Warm", "bell") for x in (-2.7, -1.5, -.3)]; [pendant(k, x, y, H, .5, .2, "Trim_Brass", "Lamp_Warm") for x, y in ((.9, 3.8), (-3.6, 4.2), (.9, -1.4))]
    # long bench under framed prints, three small tables, a drinks fridge by the back door
    k.box((5.6, .5, .42), (-1.9, 5.85, F + .21), WD, bevel=.02); k.box((5.6, .46, .1), (-1.9, 5.84, F + .47), "Trim_Aqua", bevel=.035); k.box((5.6, .1, .5), (-1.9, 6.08, F + .85), "Trim_Aqua", bevel=.04); [k.box((.03, .02, .9), (-4.6 + .18 * i, 6.12, 1.6), T) for i in range(31)]; k.box((5.7, .05, .06), (-1.9, 6.1, 2.06), WD, bevel=.01)
    for i, x in enumerate((-4.0, -1.9, .2)): table(k, x, 5.05, F, .33, T, "Metal_Dark", seed=i + 3); chair(k, x, 4.4, F, 90, WD, "Trim_Aqua", "bent"); k.point(f"inside_{i + 1}", x, 5.75, F + .5, -90)
    for i, x in enumerate((-2.6, -1.9, -1.2)): k.box((.55, .04, .7), (x, 6.12, 2.6), WD, bevel=.008); k.quad((x - .23, 6.095, 2.29), (x + .23, 6.095, 2.29), (x + .23, 6.095, 2.91), (x - .23, 6.095, 2.91), (A, "Trim_Aqua", "Awning_Pink")[i])
    drawing(k, "cup", .55, (-1.9, 6.095, 2.34), -90, T, T, .012, .02); drawing(k, "palm", .5, (-2.6, 6.095, 2.35), -90, T, T, .01, .02); drawing(k, "wave", .42, (-1.2, 6.095, 2.42), -90, T, T, .01, .02); k.prop("fridge_shop", (-6.0, 5.5, F), -90)
    [k.box((.6, .4, .3), (-6.75 + .0, -1.2 + .5 * i, .17 + .31 * (i % 2)), WD, bevel=.012, yaw=90) for i in range(0)]
    n = 0; [stool(k, 2.0 + 1.3, y, F - .005, "Trim_Aqua", "Trim_Chrome") for y in (-.3, .7, 1.7)]; [stool(k, x, -3.95, F - .005, "Trim_Aqua", "Trim_Chrome") for x in (-2.6, -1.5, -.4)]
    for i, y in enumerate((-.3, .7, 1.7)): k.point(f"seat_{i + 1}", 3.3, y, .8, 180)
    for i, x in enumerate((-2.6, -1.5, -.4)): k.point(f"seat_{i + 4}", x, -3.95, .8, 90)
    # ---- terrace: tables with parasols, planters, menu, string lights
    n = 6
    for i, (x, y) in enumerate(((5.3, -3.6), (5.4, .6), (5.4, 5.3), (1.4, -5.55), (-2.4, -5.5))):
        table(k, x, y, .025, .4, T, "Metal_Dark", seed=i + 20); i != 5 and parasol(k, x, y, .0, 1.35, 2.8, "Awning_Pink" if i == 2 else T, T, 8, 22.5) if i in (0, 2, 4) else None
        for a in ((30, 150, 270) if i % 2 == 0 else (0, 180)): n += 1; Q = (x + .82 * cos(a), y + .82 * sin(a)); chair(k, *Q, .025, a + 180, T, "Trim_Aqua", "shell"); k.point(f"seat_{n}", *Q, .5, a + 180)
    for a, b in (((6.6, -2.2), (6.6, .1)), ((6.6, 1.3), (6.6, 3.2)), ((3.6, -6.6), (.4, -6.6)), ((-.9, -6.6), (-3.6, -6.6))): planter(k, a, b, .38, .5, A, T, "mix", int(abs(a[0] + a[1])), .02, "Deco_LeafPink")
    ps = [(6.55, 3.6), (6.55, -3.9), (3.9, -6.55), (-4.1, -6.55)]; [k.cyl(.045, 3.0, (*p, .02), T, 10) or k.cyl(.11, .05, (*p, .02), T, 14) for p in ps]; tops = [(*p, 2.98) for p in ps]; [festoon(k, a, b, .3, .42) for a, b in zip(tops, tops[1:])]; festoon(k, (2.95, 6.2, 3.45), tops[0], .25); festoon(k, (2.7, -2.2, 3.5), tops[1], .3); festoon(k, (1.6, -3.3, 3.5), tops[2], .3); festoon(k, (-6.3, -3.5, 3.4), tops[3], .25)
    menuboard(k, 3.35, 2.55, .025, 10, "Metal_Dark"); mat_(k, 3.6, 3.8, .025, 0, 1.5, .8); number(k, "200", .2, (2.83, 2.5, 2.35), 0, "Metal_Dark"); [sconce(k, 2.82, y, 2.35, 0, "Trim_Brass", s=.8) for y in (4.86,)]; k.point("door", 3.5, 3.8, .025, 0); k.point("terrace", 5.0, 2.4, .025, 0)
    # ---- back and roof
    k.prop("vine_bougainvillea", (-6.62, 2.0, 0), 180, .9); k.prop("bike_aqua", (-6.0, -4.3, .03), 90); k.prop("chalk_sign", (6.1, 4.2, .03), -20)
    ac(k, -3.8, 3.8, H + .12); ac(k, -3.8, 2.4, H + .12); mushroom(k, -1.4, 4.4, H + .12); vent(k, -5.6, 5.2, H + .12); vent(k, -5.4, -.6, H + .12, .9, .17); duct(k, [(-5.4, .5, H + .5), (-3.8, .5, H + .5), (-3.8, 1.8, H + .5)], .4, .32, feet=.2); dish(k, -6.0, -2.4, H + .12, 190, .35); downpipe(k, B, u(-6.6, 6.1), .05, 3.5); meters(k, B, u(-6.6, -2.6), 1.0, 1, 3.4); bulkhead(k, -6.6, 5.2, 2.5, 180); sconce(k, -3.3 - .1, -3.42, 2.3, -90, "Trim_Chrome", s=.8); sconce(k, -5.35, -3.42, 2.3, -90, "Trim_Chrome", s=.8); k.prop("trash_bin", (-6.5, -6.2, .02), 0)
    k.light("point", (-1.5, -.6, 2.9), 1100, "ffcf90", 7, night=False); k.light("point", (4.4, 1.0, 2.5), 700, "ffd9a0", 6); k.light("point", (-1.0, -4.8, 2.5), 700, "ffd9a0", 6); k.light("point", (4.3, -4.2, 5.2), 600, "ff4fa3", 7)


PICS = dict(shots=("corner", "street", "calle", "inside", "back"), night=("corner", "inside"), extra=dict(corner=((14.5, -13, 1.7), (.6, -.8, 2.6), 27), street=((10.5, 7.0, 1.65), (2, -.5, 1.9), 24), calle=((-4, -14, 1.7), (-.5, 0, 2.2), 24), inside=((2.2, 3.8, 1.65), (-5, -.6, 1.5), 18), back=((-17, 12, 9), (0, 0, 1.5), 32)))
