"""Hotel Flamenca, 30 x 24 m, 4 floors, the landmark of the strip: a great round corner with ribbon windows and cream eyebrows, a stepped tower with a tall blade sign, a balconied wing, a deep porch with a balustraded terrace on top."""
from lib import *

P1, C1, T, FL = "Stucco_Flamingo", "Stucco_Cream", "Trim_White", "Terrazzo_Pink"


def build(k):
    k.swap = {"Trim_Chrome": "Trim_Brass", "Deco_GlassBlock": "Glass_Window", "Deco_LeafPink": P1, "Neon_White": "Lamp_Warm"}
    F = [.3, 4.7, 8.05, 11.4]; RF = 14.75; ops = []
    # ---- upper body: round corner (radius 7) on the right-hand side
    B = Path(rnd([(-10.4, -14.4), (8.6, -14.4, 7.0), (8.6, 14.4), (-10.4, 14.4)], step=5), True); u = B.u; ca, cb = u(-.6, -14.4), u(8.6, -5.0)
    for n, z in enumerate(F[1:]):
        ops.append((ca, cb, z + .9, z + 2.4, win(15, 3, y=.18)))
        for y in (3.0, 6.4, 9.8, 13.0): c = u(8.6, y); ops.append((c - (.95 if y < 12 else .62), c + (.95 if y < 12 else .62), z + (.05 if y in (6.4, 9.8) else .9), z + 2.4, win(2, 4 if y in (6.4, 9.8) else 3, y=.17, sill=0 if y in (6.4, 9.8) else .09)))
        for i, x in enumerate((-2.6, -5.0, -7.4)): c = u(x, -14.4); ops.append((c - .7, c + .7, z + .9, z + 2.4, win(2, 3, ac=(i + n) % 4 == 2)))
        for i, x in enumerate((6.4, 3.0, -.4, -3.8, -7.4)): c = u(x, 14.4); ops.append((c - .65, c + .65, z + .9, z + 2.4, win(2, 3) if i < 2 else jalousie()))
        for i, y in enumerate((-12.0, -8.4, -4.8, 4.8, 8.4, 12.0)): c = u(-10.4, y); ops.append((c - .65, c + .65, z + 1.0, z + 2.4, win(2, 2, ac=(i * 2 + n) % 5 == 1) if i % 2 else jalousie()))
        c = u(-10.4, 0); ops += [(c - .45, c + 1.1, z + .7, z + 2.6, blocks()), (c - 2.7, c - 1.75, z + .02, z + 2.15, door(1, T, "Metal_Grey", y=.1, style="service", pull=None))]
    wall(k, B, 4.35, RF, P1, ops, .32); parapet(k, B, RF, 15.85, P1, C1, .26, .09, .12, "Roof_Gravel", RF + .02)
    for n, z in enumerate(F[1:]):
        brow(k, B, ca - .5, cb + .35, z + 2.52, .95, .16, C1, "Neon_Cyan" if n != 1 else None, .45); band(k, B, z + .62, .16, .08, C1, ca - .35, cb + .25); band(k, B, z + 2.42, .1, .05, C1, ca - .3, cb + .2)
        for x in (-2.6, -5.0, -7.4): brow(k, B, u(x, -14.4) - .85, u(x, -14.4) + .85, z + 2.52, .45, .1, C1)
        for x in (6.4, 3.0): brow(k, B, u(x, 14.4) - .85, u(x, 14.4) + .85, z + 2.52, .45, .1, C1)
        for y in (3.0, 13.0): c = u(8.6, y); w = 1.15 if y < 12 else .85; brow(k, B, c - w, c + w, z + 2.52, .55, .11, C1); [band(k, B, z + .3 + .16 * j, .07, .05, C1, c - w + .15, c + w - .15) for j in range(3)]
        # rounded balconies of the wing with deco ironwork
        Q = rnd([(8.5, 4.95), (9.95, 4.95, .7), (9.95, 11.25, .7), (8.5, 11.25)])
        if n: slab(k, Q, z - .18, z + .02, C1, .035); E = Path(rnd([(8.6, 5.05), (9.85, 5.05, .62), (9.85, 11.15, .62), (8.6, 11.15)], False)); deco_rail(k, [(8.62, 5.07, z), (9.2, 5.07, z)], 1.0, T, 1.2, "step"); deco_rail(k, [(9.86, 5.7, z), (9.86, 10.5, z)], 1.0, T, 1.2, "fan"); deco_rail(k, [(9.2, 11.13, z), (8.62, 11.13, z)], 1.0, T, 1.2, "step"); [k.tube([(*p, z + h) for p in E.sub(*r)], t, T, 6) for r in ((.55, 1.55), (E.L - 1.55, E.L - .55)) for h, t in ((.98, .024), (.52, .01), (.1, .012))]
        slab(k, rnd([(8.5, 4.75), (10.15, 4.75, .8), (10.15, 11.45, .8), (8.5, 11.45)]), z + 2.55, z + 2.69, C1, .035) if n == 2 else None
        if n: chair(k, 9.2, 6.6, z + .02, 20, T, None, "bent"); chair(k, 9.2, 9.6, z + .02, -10, T, None, "bent"); table(k, 9.25, 8.1, z + .02, .28, T, T, h=.6); [pot(k, 9.0, y, z + .02, .17, .32, C1, "agave", .7) for y in (5.45, 10.8)]
    stripes(k, B, 14.55, 4, .2, .085, .055, C1, ca - 1.2, u(8.6, -4.9)); stripes(k, B, 14.55, 4, .2, .085, .055, C1, u(8.6, 2.0), u(8.6, 14.3))
    # ---- raised crown over the round corner with the roof lettering
    K = Path(arc(1.6, -7.4, 6.35, -100, 12, 5) + [(1.4, -3.4), (-3.0, -3.4), (-3.0, -13.6), (.4, -13.65)], True); wall(k, K, RF, 16.55, C1); parapet(k, K, 16.5, 16.95, C1, T, .22, .08, .1, "Roof_Gravel", 16.55); k.tube([(*p, 16.72) for p in arc(1.6, -7.4, 6.42, -96, 8, 5)], .022, "Neon_Pink", 6)
    # ---- stepped tower between corner and wing
    ty = -1.5; steps = ((9.75, 3.25, 17.4), (9.35, 4.1, 16.7), (8.95, 4.95, 16.0)); prev = None
    for x, w, h in steps: k.prism(rounded_rect(4.6, x, ty - w / 2, ty + w / 2, .22, 4, "ad"), 4.4, h, P1 if w < 4 else C1 if w < 4.5 else P1, bevel=.05); k.prism(rounded_rect(4.5, x + .09, ty - w / 2 - .09, ty + w / 2 + .09, .25, 4, "ad"), h - .02, h + .13, C1 if w != 4.1 else T, bevel=.03, bottom=True)
    for s in (-1, 1): [k.prism(rounded_rect(9.7, 10.0 - .07 * i, ty + s * (.98 + .28 * i) - .1, ty + s * (.98 + .28 * i) + .1, .09, 4, "ad"), 4.45, 17.0 - .55 * i, C1, bevel=.03) for i in range(3)]; k.tube([(9.79, ty + s * 1.69, 5.2), (9.79, ty + s * 1.69, 17.2), (9.79, ty + s * 1.2, 17.2)], .022, "Neon_Pink", 6)
    k.prism(rounded_rect(5.4, 9.2, ty - .95, ty + .95, .2, 4, "ad"), 17.4, 18.5, C1, bevel=.04, bottom=True); k.prism(rounded_rect(6.0, 8.6, ty - .55, ty + .55, .2, 4, "ad"), 18.5, 19.3, P1, bevel=.05); k.lathe([(.32, 0), (.3, .1), (.12, .16), (.1, .3), (.26, .42), (.33, .62), (.26, .82), (0, .92)], (7.3, ty, 19.3), "Lamp_Warm", 18); flag(k, 7.3, ty, 20.1, 4.2, (T, P1), (1.7, 1.0), 200)
    # blade sign on the tower: two faces and a round top
    bw, bx0, bx1, z0, z1 = .34, 10.05, 11.55, 5.6, 16.9; S = [(bx0, z0), (bx1 - .25, z0), (bx1, z0 + .3), (bx1, z1 - .75)] + [(bx1 - .75 + .75 * cos(t), z1 - .75 + .75 * sin(t)) for t in range(15, 91, 15)] + [(bx0, z1)]
    k.add([(x, ty + s * bw / 2, z) for s in (-1, 1) for x, z in S], [tuple(range(len(S))), tuple(range(len(S), 2 * len(S)))[::-1]], T); n = len(S); k.add([(x, ty + s * bw / 2, z) for s in (-1, 1) for x, z in S], [(n + i, n + (i + 1) % n, (i + 1) % n, i)[::1] for i in range(n)], P1, smooth=True)
    for s in (-1, 1):
        k.tube([(x - .07 * (x > bx0 + .1), ty + s * (bw / 2 + .035), z + (.07 if z < z0 + .1 else -.07 if z > z1 - .1 else 0)) for x, z in S], .02, "Neon_Pink", 6)
        for i, c in enumerate("FLAMENCA"): letters(k, c, .95, (bx0 + .76, ty + s * bw / 2, 14.2 - 1.16 * i), 90 * s, "channel", "Neon_White", mat=P1, depth=.07, sw=.17, r=.022)
        drawing(k, "flamingo", 1.25, (bx0 + .78, ty + s * bw / 2, 15.42), 90 * s, "Neon_Pink", "Neon_White", .02, .05, back=T)
    [k.box((.5, .1, .1), (9.95, ty, z), T, bevel=.02) for z in (6.4, 9.6, 12.8, 16.0)]
    # ---- ground floor
    G = Path(rnd([(-10.4, -14.2), (7.0, -14.2, 6.0), (7.0, 14.2), (-10.4, 14.2)], step=5), True); g = G.u; ops = [(g(-1.8, -14.2), g(1.4, -14.2), F[0], 3.35, shop(2, .4, T, basemat=P1, transom=.6)), (g(2.0, -14.2), g(7.0, -8.6), F[0], 3.35, shop(6, .4, T, basemat=P1, transom=.6)), (g(7.0, -7.9), g(7.0, -4.3), F[0], 3.35, shop(2, .4, T, basemat=P1, transom=.6))]
    ops += [(g(7.0, -3.4), g(7.0, .4), F[0], 3.5, door(2, T, "Trim_Brass", y=.2, transom=.8, side=.75, pull="Trim_Brass")), (g(7.0, 1.7), g(7.0, 5.3), F[0], 3.35, shop(2, .4, T, basemat=P1, transom=.6)), (g(7.0, 6.1), g(7.0, 9.7), F[0], 3.35, shop(2, .4, T, basemat=P1, transom=.6)), (g(7.0, 10.5), g(7.0, 13.5), F[0], 3.35, shop(2, .4, T, basemat=P1, transom=.6))]
    for x in (-4.4, -7.2): c = g(x, -14.2); ops.append((c - .8, c + .8, 1.2, 3.0, win(2, 3)))
    for i, x in enumerate((4.6, 1.6, -4.6)): c = g(x, 14.2); ops.append((c - .7, c + .7, 1.2, 2.9, win(2, 3)))
    c = g(-1.6, 14.2); ops += [(c - .55, c + .55, .05, 2.25, door(1, T, "Metal_Grey", y=.08, style="service", pull=None))]; c = g(-8.0, 14.2); ops += [(c - .8, c + .8, 2.2, 3.1, grille())]
    c = g(-10.4, 9.6); ops += [(c - 1.5, c + 1.5, .05, 3.0, shutter())]; c = g(-10.4, 5.4); ops += [(c - .95, c + .95, .05, 2.25, door(2, T, "Metal_Grey", y=.08, style="service", pull=None))]; c = g(-10.4, .6); ops += [(c - .7, c + .7, 1.4, 2.7, jalousie())]; c = g(-10.4, -3.4); ops += [(c - .7, c + .7, 1.4, 2.7, jalousie())]; c = g(-10.4, -10.4); ops += [(c - .7, c + .7, .4, 2.4, grille()), (c + 2.0, c + 3.0, .05, 2.2, door(1, T, "Metal_Grey", y=.08, style="service", pull=None))]
    wall(k, G, 0, 4.4, C1, ops, .3, inner=C1); under(k, B, 4.35, C1); band(k, G, 4.12, .3, .1, T, 0, g(-3, -14.2)); band(k, G, 4.12, .3, .1, T, g(4, 14.2), G.L); [band(k, G, 0, .5, .05, P1, a, b) for a, b in ((0, g(-2.0, -14.2)), (g(2, 14.2), g(-.9, 14.2)), (g(-2.3, 14.2), g(-10.4, 11.2)), (g(-10.4, 8.0), g(-10.4, 6.4)), (g(-10.4, 4.4), g(-10.4, -7.0)), (g(-10.4, -8.5), G.L))]
    # porch: two terrazzo steps, round columns, cheek walls, terrace deck with a stone balustrade over it
    OUT = [(-2.2, -14.95), (11.6, -14.95, 8.2), (11.6, 14.6, .6), (6.8, 14.6), (6.8, -5)]; slab(k, rnd([(-2.2, -14.0), (-2.2, -14.95), (11.6, -14.95, 8.6), (11.6, 14.5, .5), (6.6, 14.5), (6.6, -7.0), (2, -14.0)], step=5), 0, F[0], FL, .03); slab(k, rnd([(11.4, -3.9), (11.97, -3.9, .2), (11.97, .9, .2), (11.4, .9)]), 0, .15, FL, .025)
    DK = rnd([(-2.4, -14.1), (-2.4, -14.95), (11.75, -14.95, 8.4), (11.75, 14.75, 1.0), (7.0, 14.75), (7.0, -6), (2.0, -14.1)], step=4); slab(k, DK, 3.95, 4.62, C1, .06, under=C1, top=FL); E = Path(rnd([(-2.4, -14.95), (11.75, -14.95, 8.4), (11.75, 14.75, 1.0), (7.0, 14.75)], False, 4)); band(k, E, 4.14, .3, .03, P1); [k.tube([(*p, z) for p in E.sub(.02, E.L, -.035)], .022, "Neon_Cyan", 6) for z in (4.06, 4.52)]
    bulbs(k, [(*p, 3.95) for p in E.sub(.4, E.L - .4, .2)], .3, .034, "Lamp_Warm", None, (0, 0, -1)); a0, a1 = 3.0, E.u(11.75, -8.2)
    for r in ((.3, a0), (a0, a0 + 2.6), (a0 + 2.6, a0 + 5.2), (a0 + 5.2, a0 + 7.8), (a0 + 7.8, a0 + 10.4), (a0 + 10.4, a0 + 13)): p, q = E.at(r[0], .28), E.at(r[1], .28); balustrade(k, [(*p, 4.62), (*q, 4.62)], .92, C1)
    q = E.at(a0 + 13, .28); Y = [q.y, -5.2, -1.5 - 2.1]; balustrade(k, [(11.47, y, 4.62) for y in Y if y >= q.y], .92, C1); balustrade(k, [(11.47, y, 4.62) for y in (.6, 4.0, 7.4, 10.8, 14.4)], .92, C1); balustrade(k, [(11.3, 14.47, 4.62), (8.9, 14.47, 4.62)], .92, C1)
    letters(k, "Flamenca", 1.35, (11.7, 7.6, 5.66), kind="tube", neon="Neon_Pink", style="script", r=.028, stand=.0, mat=T); [k.tube([(11.66, 7.6 + s, 5.5), (11.66, 7.6 + s, 6.9)], .014, T, 6) for s in (-2.4, -.8, .8, 2.4)]; [k.tube([(11.66, 5.2, z), (11.66, 10.0, z)], .014, T, 6) for z in (5.75, 6.3)]
    cs = [E.at(a, .75) for a in (1.2, 4.6, 8.0, 11.4, 14.8, 18.2)] + [Vector((11.0, y)) for y in (-3.95, .95, 5.0, 9.4, 13.9)]
    for i, p in enumerate(cs): column(k, p.x, p.y, F[0], 3.95, .2, C1, 2, P1)
    # porch life: planters between columns, tables, parasol-free lounge chairs, menu
    n = 0
    for i, (a, b) in enumerate(((1, 2), (2, 3), (3, 4), (4, 5))): p, q = cs[a], cs[b]; d = (q - p).normalized(); planter(k, tuple(p + d * .42), tuple(q - d * .42), .4, .52, P1, T, "mix", i, F[0], "Deco_LeafPink")
    for i, (a, b) in enumerate(((5, 5.45), (9.85, 13.4))): planter(k, (11.0, a if i else 1.4), (11.0, b if i else 4.55), .4, .52, P1, T, "mix", 5 + i, F[0], "Deco_LeafPink")
    planter(k, (11.0, 5.45), (11.0, 8.95), .4, .52, P1, T, "mix", 9, F[0], "Deco_LeafPink")
    for x, y in ((8.9, 2.9), (8.9, 5.9), (8.9, 8.9), (8.9, 11.9), (8.7, -6.4), (7.6, -9.6), (4.6, -12.3)):
        table(k, x, y, F[0], .4, T, "Metal_Dark", seed=int(abs(y) * 5)); r0 = 0 if y > 0 else 40
        for a in (r0 + 90, r0 + 270) if int(abs(y)) % 2 else (r0 + 45, r0 + 165, r0 + 285): n += 1; X, Y_ = x + .8 * cos(a), y + .8 * sin(a); chair(k, X, Y_, F[0], a + 180, T, P1); k.point(f"seat_{n}", X, Y_, F[0] + .47, a + 180)
    menuboard(k, 10.4, 1.5, F[0], 10); mat_(k, 7.9, -1.5, F[0], 0, 2.4, 1.2); [pot(k, 7.6, y, F[0], .3, .65, P1, "palm", 1.15) for y in (-4.05, 1.1)]; [sconce(k, 7.02, y, 2.5, 0, "Trim_Brass", s=1.15) for y in (-3.85, .95)]; [sconce(k, 7.02, y, 2.5, 0, "Trim_Brass") for y in (5.7, 10.1, 13.85)]; [pendant(k, 9.0, y, 3.95, .35, .19, "Trim_Brass", "Lamp_Warm") for y in (-1.5, 3.4, 7.6, 11.8)]
    number(k, "300", .28, (7.02, -1.5, 3.62), 0, "Trim_Brass"); k.point("door", 7.6, -1.5, F[0], 0); k.point("terrace", 9.8, 7.4, F[0], 0); k.point("valet", 12.0, -3.2, 0, 0)
    with k.at((11.35, -4.85, F[0]), 0): k.box((.5, .55, 1.05), (0, 0, .53), "Wood_Dark", bevel=.02); k.box((.58, .62, .05), (0, 0, 1.08), "Trim_Brass", bevel=.01)
    # lobby and restaurant behind the glass
    room(k, 1.4, 6.72, -5.2, 13.9, F[0], 3.8, FL, C1, C1, "X"); k.box((5.1, .1, 3.8 - F[0]), (4.05, .88, (3.8 + F[0]) / 2), P1)
    k.box((.7, 3.4, 1.1), (2.9, -2.2, F[0] + .55), "Wood_Dark", bevel=.03); k.box((.85, 3.6, .06), (2.9, -2.2, F[0] + 1.13), T, bevel=.015); [k.box((.02, .5, .8), (3.26, -3.4 + .6 * i, F[0] + .52), "Trim_Brass") for i in range(5)]; k.box((.06, 2.6, 1.2), (1.45, -2.2, 2.1), "Wood_Dark"); [k.box((.05, .16, .2), (1.5, -3.25 + .3 * i, 1.72 + .3 * j), "Trim_Brass") for i in range(8) for j in range(4)]; drawing(k, "flamingo", .95, (1.46, -4.5, 1.7), 0, P1, T, .03, back=T); [pendant(k, x, -1.6, 3.8, .3, .42, "Trim_Brass", "Lamp_Warm", "tier") for x in (4.9,)]; [lampstand(k, 3.0, y, 1.45, .55, "Trim_Brass", "Lamp_Warm", .13) for y in (-3.6, -.9)]
    for y0 in (3.3, 7.4, 11.6): sofa(k, 2.3, y0, F[0], 0, 2.4, P1, "Trim_Brass"); table(k, 3.6, y0, F[0], .42, "Wood_Dark", "Trim_Brass"); [chair(k, 4.7, y0 + s * .6, F[0], 180, "Trim_Brass", C1, "club") for s in (-1, 1)]; pendant(k, 3.6, y0, 3.8, .5, .3, "Trim_Brass", "Lamp_Warm", "tier")
    # the round corner is a bar: curved counter, bottles, stools
    I = Path(arc(1.0, -8.2, 2.6, -85, 40, 9)); k.quad((-2, -13.9, F[0]), (6.8, -13.9, F[0]), (6.8, -5.2, F[0]), (-2, -5.2, F[0]), FL); k.quad((-2, -5.2, 3.8), (6.8, -5.2, 3.8), (6.8, -13.9, 3.8), (-2, -13.9, 3.8), C1); bar(k, I, 0, I.L, F[0], F[0] + 1.06, 0, .45, "Wood_Dark"); bar(k, I, -.0, I.L, F[0] + 1.06, F[0] + 1.12, -.12, .5, T); [bar(k, I, .0, I.L, F[0] + z, F[0] + z + .05, -.02, .0, "Trim_Brass") for z in (.25, .5, .75)]
    k.box((.1, 8.7, 3.6), (-2.05, -9.55, 2.05), P1); k.box((8.7, .1, 3.6), (2.35, -5.27, 2.05), C1)
    J = Path(arc(1.0, -8.2, 1.2, -90, 60, 9)); wall(k, J, F[0], 3.8, P1); [bar(k, J, 0, J.L, z, z + .04, -.26, 0, "Wood_Dark") for z in (1.5, 1.95, 2.4)]
    for z in (1.54, 1.99, 2.44):
        for i in range(12): p = J.at(J.L * (i + .5) / 12, -.13); bottles(k, (p.x, p.y - .1), (p.x, p.y + .1), z, 1, (T, "Wood_Dark", "Trim_Brass", P1), int(z * 100) + i)
    for i in range(7): p = I.at(I.L * (i + .5) / 7, -.5); stool(k, p.x, p.y, F[0], P1, "Trim_Brass")
    [pendant(k, *I.at(I.L * t, -.05), 3.8, .7, .18, "Trim_Brass", "Lamp_Warm") for t in (.12, .37, .63, .88)]
    # ---- back and roof
    k.prop("vine_bougainvillea", (-4.0, 14.42, 0), 90); k.prop("vine_bougainvillea", (-10.42, -5.4, 0), 180, 1.1); k.prop("bin_wheelie_green", (-11.2, 11.2, 0), 180); k.prop("bin_wheelie_green", (-11.2, 10.3, 0), 172)
    downpipe(k, B, u(-10.4, 13.9), .1, 14.6, C1); downpipe(k, B, u(-10.4, -13.9), .1, 14.6, C1); downpipe(k, B, u(-9.8, 14.4), .1, 14.6, C1); meters(k, G, g(-10.4, -12.4), 1.0, 3, 4.3); [bulkhead(k, *G.at(g(*q)), 2.6, G.yaw(g(*q))) for q in ((-10.4, 5.4), (-10.4, 9.6), (-10.4, -7.9), (-1.6, 14.2))]
    duct(k, [(-10.78, -10.4, 1.4), (-10.78, -10.4, 16.0), (-9.6, -10.4, 16.0)], .55, .42); [k.box((.3, .62, .035), (-10.6, -10.4, z), "Metal_Dark") for z in (4, 7.4, 10.8, 14)]; fire_escape(k, -10.42, 2.4, F[1:], 180, 3.5, 1.05); ladder(k, -10.6, -6.6, 11.6, 15.9, 180, "Metal_Dark", True, .9); hang(k, (-10.45, 13, 4.2), (-10.45, 6.6, 4.1), .15); hang(k, (-10.45, 6.6, 4.1), (-10.45, -7, 4.2), .25); [ac(k, -11.35, y, 0, 180, .95) for y in (-.6, -1.8, -3.0)]; k.prop("dumpster", (-11.3, 12.6, 0), 180)
    [k.box((.4, .6, .28), (-11.0, 7.4, .14 + .29 * i), "Wood_Dark", bevel=.01, yaw=6 * i) for i in range(4)]; k.box((1.3, 2.3, .14), (-11.05, 5.4, .07), FL, bevel=.02)
    stairhouse(k, -5.5, 3.2, RF, 3.4, 4.0, 2.7, 180, C1, T); tank(k, -6.0, -8.6, RF, 1.0, 1.8, 1.3); [ac(k, x, y, RF, yy) for x, y, yy in ((-1.5, 6.5, 0), (-1.5, 7.9, 0), (-1.5, 9.3, 0), (.6, 6.5, 90))]; duct(k, [(-1.5, 10.2, RF + .5), (-1.5, 12.6, RF + .5), (-6.5, 12.6, RF + .5)], .55, .4, feet=.3); [mushroom(k, x, y, RF) for x, y in ((4.4, 4.6), (4.4, 8.4), (4.4, 12.0))]; [vent(k, x, y, RF) for x, y in ((-8.4, 9.0), (-8.8, -2.0), (2.2, 2.0))]; dish(k, -8.9, 7.2, RF, 190); dish(k, -8.9, 5.9, RF, 200, .35); antenna(k, -9.4, -5.2, RF, 3.4, 15)
    k.light("point", (9.2, 4.6, 3.4), 1000, "ffd9a0", 8); k.light("point", (9.2, 10.4, 3.4), 1000, "ffd9a0", 8); k.light("spot", (9.0, -1.5, 3.8), 1200, "ffe2b0", 7, 65); k.light("point", (7.2, -10.2, 3.4), 1000, "ffd9a0", 8); k.light("point", (4.2, -1.8, 3.2), 1300, "ffcf90", 8, night=False); k.light("point", (12.4, -1.5, 11.5), 900, "ff4fa3", 9)


PICS = dict(max_tris=175000, shots=("front", "corner", "left", "street", "back", "door"), night=("corner", "street"), extra=dict(corner=((30, -25, 1.8), (4, -4, 7.6), 27)))
