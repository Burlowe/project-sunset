"""Beach condos of team downtown: condo_azure, condo_palm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dt import *
from apts import fit_lobby


# ================================================================ AZURE: white spine, two bays of waving glass balconies, blade, sky pool
def condo_azure():
    k = DT("condo_azure"); k.tall = True; g = k.rng; W, A, AL, GR = "Stucco_White", "Stucco_Aqua", "Trim_Aluminium", "Glass_Railing"; k.P.update(frame=AL, metal=AL, dark=AL, clear=GR)
    G0, fh, N = 5.2, 3.12, 13; Z = [G0 + fh * i for i in range(N + 1)]; R = Z[N]; xw = 5.6; yw = 14.6   # floor levels, front wall line, half width of the front body
    def edge(i, inset_=0.0, ext=0.0):
        """Front outline of the balcony plate of floor i, from the right end (-y) to the left end."""
        out = []; amp = 2.35 + .75 * sin(i * .62 + .5); sh = .9 * sin(i * .62)
        for t in np.linspace(-1, 1, 53):
            y = t * (16.9 - inset_); q = abs(sin(pi * (y + sh * (1 - abs(t))) / 17)); d = 1.45 + ext + amp * q**1.35; c = max(0, abs(y) - 13.2) / (3.7 - inset_); d -= (4.8 + d) * (1 - math.sqrt(max(0, 1 - min(1, c)**2.4))) * .62; out.append((xw + d - inset_, y))
        return out
    # ---- spine: full width block at the back
    xs = -3.0
    def sidewin(z0, n): return [(u, u + w, z0 + f * fh + a, z0 + f * fh + 2.45, k.win(AL, n=m, sill=False, y=.18, slide=True)) for f in range(n) for u, w, a, m in ((1.2, 1.5, .9, 2), (4.2, .9, 1.4, 1))]
    top = R + 2.6; zr = R + .9
    k.facade((-10, -17), (xs, -17), 0, zr, W, sidewin(G0, N) + [(2.6, 3.7, 0, 2.3, k.door("@lgrey"))], .24, A); k.facade((xs, 17), (-10, 17), 0, zr, W, [(7 - b, 7 - a, c, d, f) for a, b, c, d, f in sidewin(G0, N)] + [(1.2, 5.6, 0, 3.0, k.roller("@lgrey"))], .24, A); k.facade((xs, -17), (xs, -yw), 0, zr, W); k.facade((xs, yw), (xs, 17), 0, zr, W); k.facade((xs, -yw), (xs, yw), R, zr, W)
    ops = []; U = [(1.3, 1.6, .9, 2), (4.2, .8, 1.45, 1), (6.3, 1.6, .9, 2), (9.2, 2.4, .1, 2), (12.6, .8, 1.45, 1)]
    for f in range(N):
        for u, w, a, n in U + [(34 - u - w, w, a, n) for u, w, a, n in U]: ops.append((u, u + w, Z[f] + a, Z[f] + 2.45, k.win(AL, n=n, sill=False, y=.18, slide=True) if a != 1.45 else k.jalousie("@white", 1)))
        ops.append((15.6, 18.4, Z[f] + .3, Z[f] + 2.9, k.win(AL, n=3, sill=False, y=.18, transom=1.2)))
    ops += [(2, 6.4, 0, 3.0, k.roller("@lgrey")), (8, 9.1, 0, 2.3, k.door("@lgrey")), (11, 14, .6, 3.2, k.louvers("@lgrey")), (16, 18, 0, 2.6, k.door("@lgrey", kind="flush")), (20, 23.5, .6, 3.2, k.louvers("@lgrey")), (26, 27, 0, 2.3, k.door("@lgrey")), (29, 32, 1.4, 2.6, k.win(AL, n=3, bars=4))]
    k.facade((-10, 17), (-10, -17), 0, zr, W, ops, .24, A)
    with k.face((-10, 17), (-10, -17)):
        for f in range(N):
            z = Z[f]; k.far = f > 2; k.box((.07, 34, .1), (.03, 17, z), W)
            for y in (10.4, 23.6): k.box((1.1, 2.9, .16), (.55, y, z + .0), W, bevel=.02); k.grail([(.03, y - 1.4, z + .08), (1.04, y - 1.4, z + .08), (1.04, y + 1.4, z + .08), (.03, y + 1.4, z + .08)], 1.0, AL, bars=.17, shoe=0); g.random() < .55 and k.ac((0, y + 1.0, z + .1), bracket=False); g.random() < .4 and k.plant(g.choice(("fern", "flower", "snake", "palm")), (.6, y - .9, z + .08), .6, (.16, .28, g.choice(POTS)), 9); g.random() < .3 and k.towel((1.04, y - 1.4), (1.04, y + 1.4), z + 1.1, .5, .6)
            for y in (3.7, 30.3): (f + int(y)) % 3 and k.ac((0, y, z + .35))
        [k.box((.12, .16, R - G0 + .4), (.06, y, (R + G0) / 2), A) for y in (15.3, 18.7)]; [k.pipe(y, 0, R, "@white", .06) for y in (.3, 8.4, 25.6, 33.7)]; k.meters(9.95, 1.5, 4, 2); k.fusebox(24.6); k.lamp_wall(4.2, 3.5, "goose"); k.lamp_wall(17, 3.0, "bulk"); k.lamp_wall(26.5, 2.8, "bulk"); k.camera(7.4, 3.4); k.pic("deliver", .5, .25, (.012, 15.4, 1.6)); [k.bollard(.7, y) for y in (1.7, 6.7)]; k.prop("dumpster", (1.1, 28, 0)); k.bin(.5, 19.2); k.bin(.5, 19.9, "@blue"); [k.vent(y, 3.9, .7, .4, "@lgrey") for y in (9, 13, 22, 27)]
    k.far = False
    # ---- front body: glass walls floor to ceiling, white piers, party walls
    units = []; c = [(xs, -yw)] + [(xw - 3 + 3 * sin(a), -yw + 3 - 3 * cos(a)) for a in np.linspace(0, pi / 2, 5)]; front = c + [(x, -y) for x, y in c[::-1]]
    for f in range(N):
        z0, z1 = Z[f], Z[f + 1]; ops = []; L = 2 * (yw - 3)
        for q in range(4): u = q * L / 4; ops += [(u + .35, u + .35 + 3.4, .08, 2.55, k.win(AL, n=3, sill=False, y=.12, slide=True)), (u + 4.35, u + 5.5, .08, 2.55, k.win(AL, n=1, sill=False, y=.12))]
        k.facade((xw, -yw + 3), (xw, yw - 3), z0, z1, W, ops, .16)
        for a, b in list(zip(front, front[1:])):
            if abs(a[0] - xw) < .01 and abs(b[0] - xw) < .01: continue
            L2 = math.hypot(b[0] - a[0], b[1] - a[1]); k.facade(a, b, z0, z1, W, [(.06, L2 - .06, .08, 2.55, k.win(AL, n=1, sill=False, y=.06, mull=.04))] if L2 < 3 else [(L2 * q + .5, L2 * q + 2.2, .08, 2.55, k.win(AL, n=2, sill=False, y=.12, slide=True)) for q in ((.05, .5) if L2 > 5 else (.1,))], .12)
    # ---- plates, railings, life on the balconies
    for f in range(N + 1):
        z = Z[f]; E = edge(f); back = [(xs, 16.9), (xs, -16.9)]; k.slab(E + back, z + .04, .40, W, bevel=.07); k.slab([(x - .5, y * .985) for x, y in E] + [(xs, 16.6), (xs, -16.6)], z - .36, .06, W, bevel=.03)
        if f < N: k.grail([(x - .09, y, z + .04) for x, y in edge(f, .07)], 1.04, AL, GR, .07); k.add([p for x, y in edge(f, .2) for p in ((x, y, z + .046), (min(x, xw - 1) if abs(y) < yw else x - .02, y, z + .046))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(52)], "@sand")
    for f in range(N):
        k.far = f > 1; z = Z[f] + .05; E = edge(f, .1); ex = lambda y: float(np.interp(y, [p[1] for p in E], [p[0] for p in E]))
        for y in (-8.4, 8.4): k.box((ex(y) - xw - .25, .1, 2.0), ((ex(y) + xw) / 2 - .12, y, z + 1.0), W, bevel=.02)
        for y0, y1 in ((-14.5, -8.6), (-8.2, -1.0), (1.0, 8.2), (8.6, 14.5)):
            d = min(ex(y0 + 1), ex(y1 - 1), ex((y0 + y1) / 2)) - xw - .1
            with k.at((xw, y0 + .3, z)): k.balcony(y1 - y0 - .6, d, items=g.choice(("lounge", "table", "sun", "sofa", "plants", "plastic", "lounge", "bbq", "bike", "wash")) if f else "plants")
            u = g.uniform(y0 + 1.2, y1 - 1.2)
            if g.random() < .4: k.towel((ex(u - .3) - .09, u - .3), (ex(u + .3) - .09, u + .3), z + 1.04, .5, .6)
            if g.random() < .5: k.lamp_wall(0, 0) if 0 else k.box((.04, .1, .3), (xw + .03, y0 + .35 + (y1 - y0) * .62, z + 2.0), "Lamp_Warm")
            k.box((.5, .5, .03), (xw + 1, (y0 + y1) / 2, Z[f + 1] - .43), "Lamp_Warm") if 0 else k.cyl(.07, .02, (xw + 1, (y0 + y1) / 2, Z[f + 1] - .44), "Lamp_Warm", 8)
    k.far = False; [k.prism(inset([(xw - .2, -.42), (9.35, -.3), (9.75, 0), (9.35, .3), (xw - .2, .42)], -.012), z - .2, z - .175, "@lgrey") for z in Z[1:]]
    # ---- the blade between the two bays and the wing on top
    zt = R + 7.6; k.prism([(xw - .2, -.42), (9.35, -.3), (9.75, 0), (9.35, .3), (xw - .2, .42)], G0 - 1.4, zt - 1.6, W, bevel=.05); [k.box((.03, .07, zt - 9), (9.76, 0, (zt + 5) / 2 - .5), "Neon_Cyan")]; k.prism([(xw - 6, -.42), (xw - .2, -.42), (xw - .2, .42), (xw - 6, .42)], R, zt - 1.6, W)
    wing = [(3.4 + 6.9 * cos(a) * (1 - .22 * abs(sin(a))), 15.8 * sin(a)) for a in np.linspace(-pi / 2, pi / 2, 33)] + [(-4.6, 12.0), (-6.4, 0), (-4.6, -12.0)]; zz = lambda x, y, h: h + 1.5 * (abs(y) / 15.8)**2 + .05 * x
    n = len(wing); I = inset(wing, .5); V = [(*p, zz(*p, zt - 1.75)) for p in I] + [(*p, zz(*p, zt - 1.45)) for p in wing] + [(*p, zz(*p, zt - 1.33)) for p in wing] + [(*p, zz(*p, zt - 1.12)) for p in inset(wing, .8)]; k.add(V, [((r + 1) * n + i, r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n) for r in range(3) for i in range(n)], W)
    for r, up in ((0, False), (3, True)):                                      # curved faces: strips across
        P = V[r * n:(r + 1) * n]; m = 16; F = [(i, i + 1, 32 - i - 1, 32 - i) for i in range(16)]; k.add(P, [f if up else f[::-1] for f in F], W, smooth=True); k.add(P, [tuple(q) if up else tuple(q[::-1]) for q in ((32, 33, 34), (32, 34, 0), (34, 35, 0))], W)
    k.tube([(p[0] * 1.0, p[1], zz(*p, zt - 1.39)) for p in inset(wing, -.02)[:33]], .035, "Neon_Cyan", 6); [k.cyl(.11, zz(x, y, zt - 1.6) - R, (x, y, R), AL, 12, caps=False) for x, y in ((7.6, -7), (7.6, 7), (4.8, -12.6), (4.8, 12.6), (-3.4, -9), (-3.4, 9))]
    # ---- sky deck with pool, bar and trees; machines on the spine
    k.quad((xs, -14.5, R + .05), (5.4, -14.5, R + .05), (5.4, 14.5, R + .05), (xs, 14.5, R + .05), "Wood_Deck"); k.grail([(x - .09, y, R + .04) for x, y in edge(N, .07)], 1.1, AL, GR, .07)
    k.block(1.2, 7.0, 2.2, 10.4, R, R + .75, "Tile_Pool"); pw = rounded_rect(1.55, 6.65, 2.55, 10.05, 1.1); outer = [(1.2, 2.2), (7.0, 2.2), (7.0, 10.4), (1.2, 10.4)]; k.prism(rounded_rect(1.2, 7.0, 2.2, 10.4, .01, 1), R + .75, R + .83, W, bevel=.02); k.prism(pw, R + .835, R + .85, "Water_Pool")
    with k.at((0, 0, R + .05)):
        for i in range(4): k.chair((-.6, 3.0 + i * 1.9, 0), 0, "sun", g.choice(("@aqua", "@white", "@coral")))
        k.block(-1.4, 1.2, -9.6, -5.2, 0, 1.1, W); k.box((2.9, 4.7, .07), (-.1, -7.4, 1.13), "@dwood", bevel=.02); [k.cyl(.17, .06, (1.75, -9 + i * .8, .74), "@coral", 12) for i in range(5)]; [k.cyl(.025, .74, (1.75, -9 + i * .8, 0), AL, 6) for i in range(5)]; [k.chair((4.6, y, 0), a, "sofa", "@teal") for y, a in ((-3.2, 180), (-10.5, 180))]; k.table((3.4, -3.2, 0), .5, .4); k.table((3.4, -10.5, 0), .5, .4); [k.planter(1.4, 1.4, .7, (x, y, 0), "@white", ("palm",), size=2.0, step=1.4) for x, y in ((6.0, -6.8), (-1.6, 12.6), (4.2, 12.4), (-1.8, -12.6), (4.6, -13))]
    k.quad((-10, -17, R + .9), (xs, -17, R + .9), (xs, 17, R + .9), (-10, 17, R + .9), "Roof_Gravel"); k.parapet([(-10, -17), (xs, -17), (xs, 17), (-10, 17)], zr, top - zr, W, .3, AL, .04, .06); k.rooftop(-9.2, -3.9, -15, 14, R + .9, 5, "@lgrey"); k.stairhead((-6.4, 0, R + .9), 4.6, 4, 3.4, W, 0); k.mast((-9, -15.6, R + .9), 9, .06); k.tank((-6.3, 15, R + .9), 1.1, 1.9, "@white")
    # ---- ground floor: tall lobby behind flared columns, disc canopy with the name
    xl = 5.0; k.facade((xl, -yw), (xl, yw), 0, G0, W, [(1.0, 9.6, .02, 4.3, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, "art2", False, False, "@navy"), None, AL, .3, A, .9, 4.5, wall="@white", floor="@sand")), (11.0, 18.2, .02, 4.3, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, "mural", True, True, "@turq"), 2.75, AL, .02, A, 1.6, 5.5, 1.7, wall="@ivory", floor="@sand")), (19.6, 28.2, .02, 4.3, k.shopfront(lambda k, w, d, h: (k.pic("books", 4.2, 1.4, (-d + .03, w / 2, 1.8)), [k.box((.5, 2.0, .06), (-1.8, 1.6 + i * 2.7, .74), "@wood") for i in range(3)], [k.chair((-1.1, 1.2 + i * .9, .01), 180, "plastic", "@navy") for i in range(8)], k.plant("banana", (-.6, .6, .01), 1.6, (.25, .4, "@white"))), None, AL, .3, A, .9, 4.5, wall="@sky", floor="@sand"))], .2)
    for sgn in (-1, 1):
        a, b = ((xs, -yw), (xl, -yw)) if sgn < 0 else ((xl, yw), (xs, yw)); k.facade(a, b, 0, G0, W, [(1.2, 6.6, .8, 3.4, k.win(AL, n=4, sill=False, y=.15))], .24, A)
        with k.face(a, b): k.planter(6.6, .7, .55, (1.0, 4, 0), W, ("palm", "agave", "fern", "flower", "bush"), size=.9); k.lamp_wall(.6, 2.6, "box"); k.lamp_wall(7.4, 2.6, "box")
    E = edge(0); ex = lambda y: float(np.interp(y, [p[1] for p in E], [p[0] for p in E]))
    for y in (-15.2, -11.6, -7.6, -4.2, 4.2, 7.6, 11.6, 15.2): x = ex(y) - (.75 if abs(y) < 15 else 1.0); k.lathe([(.36, 0), (.34, .06), (.27, .3), (.25, 2.6), (.29, 3.6), (.45, 4.3), (.85, 4.72), (1.0, 4.85)], (x, y, 0), W, 28)
    for y in np.arange(-14, 15, 2.8): k.cyl(.09, .02, (ex(y) - 1.6, y, G0 - .44), "Lamp_Warm", 12)
    cz = 3.3; k.lathe([(0, cz - .02), (2.75, cz), (3.0, cz + .1), (3.0, cz + .26), (2.9, cz + .34), (0, cz + .42)], (8.35, 0, 0), W, 48); k.lathe([(2.3, cz - .03), (2.42, cz - .03)], (8.35, 0, 0), "Lamp_Warm", 40); k.lathe([(1.2, cz - .035), (1.3, cz - .035)], (8.35, 0, 0), "Lamp_Warm", 32); [k.cyl(.07, cz, (10.3, y, 0), AL, 12, caps=False) for y in (-1.6, 1.6)]
    k.text("AZURE", 1.05, (10.55, 0, cz + .42), "Lamp_Inside", W, .12, space=1.15); k.box((.08, 5.0, .06), (10.6, 0, cz + .39), AL); k.box((1.9, 2.4, .014), (7.0, 0, .012), "@navy")
    for y in (-1, 1): k.planter(3.0, 1.0, .5, (9.2, y * 5.4, 0), W, ("agave", "fern", "flower"), size=.7, step=.6); k.plant("palm", (9.2, y * 6.4, .5), 2.2, None, 13); k.plant("palm", (9.2, y * 4.6, .5), 1.7, None, 12); k.bench((9.3, y * 9.6, 0), 0, 2.0, "@wood", "@white", False); k.lamp_wall(0, 0) if 0 else None; k.prop("planter_long", (10.2, y * 13.4, 0))
    with k.face((xl, -yw), (xl, yw)): k.text("2800 OCEAN WALK", .26, (.02, 10.3, 4.5), AL, depth=.03) if 0 else None; k.pic("intercom", .24, .48, (.012, 10.5, 1.45)); k.lamp_wall(10.3, 2.4, "box"); k.lamp_wall(18.9, 2.4, "box")
    k.box((.5, .8, 1.1), (8.2, -2.7, .55), W, bevel=.04); k.text("VALET", .2, (8.46, -2.7, .72), "@navy", depth=.02)
    k.point("door", xl + 1.2, -yw + 11 + 3.6, 0); k.point("valet", 9.2, -2.7, 0); k.point("garage", -5.4, 18.6, 0, 90); k.point("roof_bar", 2.6, -7.4, R + .06, 180)
    k.light("rect", (8.3, 0, 3.2), 1600, "ffdcaa", 10, size=(3, 3)); k.light("rect", (8.0, -9, 4.6), 1000, "ffdcaa", 10, size=(1, 6)); k.light("rect", (8.0, 9, 4.6), 1000, "ffdcaa", 10, size=(1, 6)); k.light("point", (3, -5, zt - 2.4), 1200, "ffdcaa", 14); k.light("point", (3, 7, zt - 2.4), 1200, "cfeeff", 14)
    k.person(9.4, 1.6); k.person(11, -8)
    k.done([("front", (66, -32, 14), (0, 0, 26.5), 40), ("street", (30, 17, 1.7), (6, -3, 14), 22), ("back", (-66, 36, 20), (0, 0, 25), 40), ("close", (18, -10, 1.7), (6, .5, 3.4), 24), ("mid", (26, 14, 24), (6, 0, 22), 34), ("roof", (24, 26, 64), (1, 0, 45), 34), ("night", (52, 30, 3), (2, 0, 25), 32, 1)])


# ================================================================ PALM COURT: stepped peach blocks with prow balconies, aqua tower with portholes, neon palm
def neon_palm(k, loc, h, leaf="Neon_Green", trunk="Neon_Pink"):
    with k.at(loc):
        for o in (-.09, .09): k.tube([(0, o * (1.6 - .6 * t) * h / 3 + .16 * h * sin(t * 1.5) - .1 * h, t * h * .62) for t in np.linspace(0, 1, 9)], .03, trunk, 6)
        c = (0, .16 * h * sin(1.5) - .1 * h, h * .62)
        for a, L in ((160, .42), (128, .4), (95, .34), (60, .38), (28, .42), (-4, .36), (190, .34)):
            P = []
            for t in np.linspace(0, 1, 9): P.append((0, c[1] + cos(rad(a)) * L * h * t, c[2] + sin(rad(a)) * L * h * t - .26 * h * t * t))
            k.tube(P, .028, leaf, 6); k.tube([(p[0], p[1], p[2] - .035 * h * sin(pi * i / 8)) for i, p in enumerate(P)], .02, leaf, 5)
        for q in (-.05, .06): k.lathe([(0, -.1), (.08, -.05), (.1, 0), (.08, .06), (0, .1)], (0, c[1] + q * h * .5, c[2] - .06 * h), "Neon_Pink", 8)


def condo_palm():
    k = DT("condo_palm"); k.tall = True; g = k.rng; P, W, A, F = "Stucco_Peach", "Stucco_White", "Stucco_Aqua", "Stucco_Flamingo"; GR = "Glass_Railing"; k.P.update(frame="@white", metal="@white", dark="@dgrey", clear=GR)
    G0, fh = 4.4, 3.2; Z = [G0 + fh * i for i in range(12)]; X = 6.6
    bays = [(-15, -8.6, 7, 1), (-8.6, -2.2, 9, 1), (2.2, 8.6, 10, -1), (8.6, 15, 8, -1)]
    def prow(y0, y1, s, d=0):
        """Pointed plate of one bay; s: side of the point."""
        a, b = (y0 + .12 + d, y1 - .12 - d) if s > 0 else (y1 - .12 - d, y0 + .12 + d); u = 1 if s > 0 else -1; Q = [(X, a), (X + 1.3 - d, a), (11.25 - d * 1.3, b - u * 1.5), (11.0 - d, b - u * .55), (10.1 - d, b), (X, b)]; return Q if s > 0 else Q[::-1]
    for bi, (y0, y1, n, s) in enumerate(bays):
        zt = Z[n]; ops = []
        for f in range(n):
            z = Z[f] - Z[0]; q = [(.45, 3.6, z + .1, z + 2.6, k.win("@white", n=3, sill=False, y=.12, slide=True)), (4.3, 5.9, z + .1 if f % 2 else z + .9, z + 2.6, k.win("@white", n=2, sill=False, y=.12))]; ops += q if s > 0 else [(6.4 - b, 6.4 - a, c, d, e) for a, b, c, d, e in q]
        k.facade((X, y0), (X, y1), Z[0], zt, P, ops, .2, W)
        for f in range(n + 1):
            k.far = f > 1; z = Z[f]; Q = prow(y0, y1, s); k.slab(Q, z + .05, .3, W, bevel=.05)
            if f == n: continue
            E = prow(y0, y1, s, .1); E = E if s > 0 else E[::-1]; pts = [(x, y, z + .05) for x, y in E]
            v = Vector(pts[2]) - Vector(pts[1]); m = Vector(pts[1]) + v * .52; wall = [pts[0], pts[1], tuple(m)]; k.sweep([(-.07, 0), (.07, 0), (.07, .98), (-.07, .98)] if s > 0 else [(-.07, 0), (.07, 0), (.07, .98), (-.07, .98)], wall, F if (f + bi) % 4 == 1 else W); k.sweep([(-.1, .98), (.1, .98), (.1, 1.05), (-.1, 1.05)], wall, W); k.grail([tuple(m), *pts[2:]], 1.03, "@white", GR if f % 2 else None, .06, bars=0 if f % 2 else .12)
            with k.at((X, y0 + .3 if s > 0 else y0 + .3, z + .06)): k.balcony(5.8, 1.7, items=g.choice(("lounge", "table", "plants", "plastic", "bike", "wash", "boards", "sofa", "sun", "lounge")))
            px, py = (Vector(pts[3]) + Vector(pts[2])) * .5 .xy if 0 else ((pts[3][0] + pts[2][0]) / 2 - .5, (pts[3][1] + pts[2][1]) / 2); g.random() < .7 and k.plant(g.choice(("palm", "banana", "flower", "agave", "fern")), (px, py, z + .05), g.uniform(.6, 1.0), (.2, .36, g.choice(POTS)), None if f < 3 else 9)
            if g.random() < .45: a, b = Vector(pts[1]), Vector(pts[2]); k.towel(a, b, z + 1.12, g.uniform(.15, .45), .6)
            k.cyl(.07, .02, (X + 1.1, (y0 + y1) / 2, Z[f + 1] - .26), "Lamp_Warm", 8)
        k.far = False
        # party wall fin between bays, roof terrace of the bay
        yf = y0 if s > 0 else y1; k.box((2.2, .3, zt - Z[0] + 1.3), (X + .8, yf + .1 * s, (zt + Z[0]) / 2 + .55), F, bevel=.03) if abs(yf) > 10 else None
        k.quad((-10, y0, zt), (X, y0, zt), (X, y1, zt), (-10, y1, zt), "Roof_Gravel"); nb = {0: (1, 9), 1: (0, 7), 2: (3, 8), 3: (2, 10)}[bi]
        k.box((.2, 6.4, .6), (X - .1, (y0 + y1) / 2, zt + .3), P); k.box((.32, 6.5, .08), (X - .1, (y0 + y1) / 2, zt + .64), W, bevel=.02); k.box((.2, 6.4, .9), (-9.9, (y0 + y1) / 2, zt + .45), P); k.box((.32, 6.5, .08), (-9.9, (y0 + y1) / 2, zt + .94), W, bevel=.02)
        ye = {0: -14.9, 1: -8.5, 2: 8.5, 3: 14.9}[bi]; k.box((16.6, .2, .9), (X / 2 - 5, ye, zt + .45), P); k.box((16.7, .32, .08), (X / 2 - 5, ye, zt + .94), W, bevel=.02)
        with k.at((X, y0, zt)):                                                # pergola and furniture
            c = [A, F, "@yellow", "@coral"][bi]; [k.box((.14, .14, 2.6), (x, y, 1.3), W, bevel=.01) for x in (-.5, -4.2) for y in (.7, 5.7)]; [k.box((4.4, .12, .2), (-2.35, y, 2.7), W) for y in (.7, 5.7)]; [k.box((.07, 6.0, .16), (-.35 - i * .42, 3.2, 2.88), c) for i in range(10)]
            k.chair((-1.6, 1.8, .02), 0, "sofa", g.choice(CLOTH)); k.table((-.9, 3.6, .02), .5, .72); [k.chair((-.9 + .85 * cos(a), 3.6 + .85 * sin(a), .02), math.degrees(a) + 180) for a in (.6, 2.2, 3.7, 5.3)]; k.planter(2, .5, .5, (-.6, 5.3, 0), W, ("palm", "fern", "flower"), size=.9); k.trail((-.02, .5, .6), (-.02, 5.9, .6), 1.0, 16); k.quad((-4.6, .2, .015), (-.2, .2, .015), (-.2, 6.2, .015), (-4.6, 6.2, .015), "@tan")
        k.rooftop(-9.4, -1.6 if 0 else 0.6, y0 + .8, y1 - .8, zt, 1 if bi != 2 else 2, "@lgrey", duct=False, dish=bi % 2 == 0)
        bi == 1 and k.tank((-8.2, y0 + 2, zt), .9, 1.5, "@white"); bi == 3 and k.solar(-6, 12, zt, 3, 5)
    # exposed upper side walls of the steps
    for y, z0, z1, d in ((-8.6, Z[7], Z[9], -1), (8.6, Z[8], Z[10], 1)):
        a, b = ((-10, y), (X, y)) if d < 0 else ((X, y), (-10, y)); k.facade(a, b, z0, z1, F, [(u, u + 1.5, .9 + q * fh, 2.4 + q * fh, k.win("@white", n=2)) for u in (2.4, 7.0, 12.0) for q in range(2) if q or u > 9 or 1], .2, W)
    # ---- outer sides
    def side(a, b, n, flip):
        o = [(u, u + w, Z[f] + v, Z[f] + 2.45, k.win("@white", n=2, slide=True, y=.16) if w > 1 else k.jalousie("@white")) for f in range(n) for u, w, v in ((2.0, 1.6, .9), (5.6, .8, 1.4), (8.4, 1.6, .9), (12.2, 1.6, .9))]; o = [(16.6 - q1, 16.6 - q0, *r) for q0, q1, *r in o] if flip else o; k.facade(a, b, 0, Z[n], P, o, .24, W)
        with k.face(a, b):
            for f in range(n): setattr(k, "far", f > 2); [k.ac((0, y, Z[f] + .3)) for y in ((4.6, 11.2) if not flip else (5.4, 12.0)) if g.random() < .6]; k.box((.06, 16.6, .1), (.02, 8.3, Z[f] - .02), W)
            [k.pipe(y, 0, Z[n], "@peach", .05) for y in (.3, 7.5, 16.2)]; k.breeze(1.2, 6.8, .5, 3.4, W, .05, m=.56); k.breeze(9.8, 15.4, .5, 3.4, W, .05, m=.56); k.far = False; [k.box((.02, 5.6, 2.9), (.0, y, 1.95), "@tar") for y in (4.0, 12.6)]; [k.box((.16, 5.8, .12), (.06, y, z), W) for y in (4.0, 12.6) for z in (.44, 3.46)]; k.lamp_wall(8.3, 2.7, "bulk")
    side((-10, -15), (X, -15), 7, False); side((X, 15), (-10, 15), 8, True)
    # ---- tower with portholes
    tz = 43.5; tx = 8.2; k.facade((tx, -2.2), (tx, 2.2), G0 - .4, tz, A); k.facade((tx, 2.2), (X, 2.2), G0, tz, A); k.facade((X, -2.2), (tx, -2.2), G0, tz, A); k.facade((X, 2.2), (-3, 2.2), Z[10], tz, A); k.facade((-3, -2.2), (X, -2.2), Z[9], tz, A); k.facade((-3, 2.2), (-3, -2.2), Z[9], tz, A)
    with k.face((tx, -2.2), (tx, 2.2)):
        for f in range(11): k.porthole(2.2, Z[f] + 1.6, .62, W)
        for y in (.35, 4.05): k.box((.12, .16, tz - G0 + .9), (.06, y, (tz + G0) / 2 + .2), W, bevel=.02); k.box((.03, .05, tz - G0 - 1), (.13, y, (tz + G0) / 2), "Neon_Pink")
        neon_palm(k, (.12, 2.2, tz - 4.6), 4.2)
    k.box((11.9, 5.0, .22), (2.4, 0, tz + .1), W, bevel=.05); k.box((11.2, 4.2, .3), (2.4, 0, tz + .35), F, bevel=.05); [k.box((.3, 4.9, .16), (8.4 - i * .55, 0, tz + .62 + i * .28), W, bevel=.03) for i in range(5)]; k.mast((-1.5, 0, tz + .5), 6, .05, dishes=0)
    # ---- back
    n4 = lambda y: 8 if y > 8.6 else 10 if y > 2.2 else 10 if y > -2.2 else 9 if y > -8.6 else 7
    for y1, y0, n in ((15, 8.6, 8), (8.6, 2.2, 10), (2.2, -2.2, 10), (-2.2, -8.6, 9), (-8.6, -15, 7)):
        L = y1 - y0; o = [(L / 2 - 1.2, L / 2 + 1.2, Z[f] - 1.0, Z[f] + 1.6, k.win("@white", n=2, sill=False, y=.15, transom=1.3)) for f in range(n)] if L < 5 else [(u, u + w, Z[f] + v, Z[f] + 2.45, k.win("@white", n=2, slide=True, y=.16) if w > 1 else k.jalousie("@white")) for f in range(n) for u, w, v in ((.7, 1.7, .1), (3.2, .8, 1.4), (4.5, 1.4, .9))]
        grd = {15: [(1, 5.4, 0, 2.8, k.roller("@lgrey"))], 8.6: [(.6, 1.6, 0, 2.2, k.door("@teal")), (2.6, 5.4, .6, 2.6, k.louvers("@white"))], 2.2: [], -2.2: [(.8, 3.6, 1.3, 2.4, k.win("@white", n=3, bars=4)), (4.8, 5.8, 0, 2.2, k.door("@teal"))], -8.6: [(1, 5.4, 0, 2.8, k.roller("@lgrey"))]}[y1]
        if L < 5: grd = [(.6, 1.7, 0, 2.3, k.door("@teal"))]
        k.facade((-10, y1), (-10, y0), 0, Z[n], A if L < 5 else P, o + grd, .24, W)
        with k.face((-10, y1), (-10, y0)):
            for f in range(n):
                k.far = f > 2; k.box((.05, L, .1), (.02, L / 2, Z[f] - .02), W) if L > 5 else None
                if L > 5: k.grail([(.02, .5, Z[f] + .1), (.22, .5, Z[f] + .1), (.22, 2.6, Z[f] + .1), (.02, 2.6, Z[f] + .1)], .95, "@white", None, .04, bars=.12); g.random() < .7 and k.ac((0, 3.6, Z[f] + .35), pipe=.5 if f % 2 else 0); g.random() < .3 and k.trail((.24, .6, Z[f] + .3), (.24, 2.5, Z[f] + .3), .5, 6); g.random() < .25 and k.towel((.22, .5), (.22, 2.6), Z[f] + 1.05, .5, .6)
            k.far = False; L > 5 and k.pipe(6.15, 0, Z[n], "@peach", .05)
    k.facade((-10, 2.2), (-10, -2.2), Z[10], Z[10] + 1.2, A); k.quad((-10, -2.2, Z[10]), (-3, -2.2, Z[10]), (-3, 2.2, Z[10]), (-10, 2.2, Z[10]), "Roof_Gravel"); k.facade((-10, -2.2), (-3, -2.2), Z[9], Z[10] + 1.2, A); k.facade((-3, 2.2), (-10, 2.2), Z[10], Z[10] + 1.2, A); k.box((.3, 4.7, .08), (-9.9, 0, Z[10] + 1.24), W, bevel=.02)
    [k.facade(a, b, Z[10], Z[10] + 1.2, A) for a, b in (((-9.75, -2.0), (-9.75, 2.0)), ((-3, -2.0), (-9.75, -2.0)), ((-9.75, 2.0), (-3, 2.0)))]
    with k.face((-10, 15), (-10, -15)): k.meters(8.5, 1.4, 4, 2) if 0 else k.meters(13.8, 1.5, 2, 2); k.fusebox(16.6); k.lamp_wall(3.2, 3.4, "goose"); k.lamp_wall(26.8, 3.4, "goose"); k.lamp_wall(7.5, 2.7, "bulk"); k.lamp_wall(23, 2.7, "bulk"); k.lamp_wall(14.6, 2.9, "bulk"); k.bin(.5, 18.2, "@dgreen"); k.bin(.5, 18.9, "@blue"); k.prop("dumpster", (1.1, 20.6, 0)); [k.bollard(.6, y) for y in (.7, 5.7, 24.3, 29.3)]; k.pic("noparking", .4, .6, (.012, 6.0, 1.8)); k.pic("private", .6, .3, (.012, 23.9, 2.0)); k.camera(6.0, 3.6, 20); k.bike((.45, 11.8, 0), 90)
    # ---- ground floor: arcade
    xl = 5.2; k.facade((xl, -15), (xl, 15), 0, G0, W, [(.8, 5.8, .02, 3.5, k.shopfront(lambda k, w, d, h: (k.pic("listings", 3.4, 1.9, (-.35, w / 2, 1.75)), k.box((.05, 3.6, 2.1), (-.39, w / 2, 1.75), "@white"), k.box((.7, 1.6, .74), (-2.4, w * .3, .37), "@wood", bevel=.02)), 3.8 if 0 else None, "@white", .45, A, .6, 3.5, wall="@lemon", floor="@terra")), (6.8, 12.0, .02, 3.5, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, "art1", False, False, "@rose"), None, "@white", .3, A, .6, 4.5, wall="@mint", floor="@ivory")), (13.0, 17.0, .02, 3.5, k.shopfront(lambda k, w, d, h: fit_lobby(k, w, d, h, "mural", True, False, "@coral"), 1.15, "@white", .02, A, .8, 5.5, 1.7, wall="@peach", floor="@ivory")), (18.0, 23.2, .02, 3.5, k.shopfront(lambda k, w, d, h: (k.pic("mail", 3.0, 1.5, (-d + .03, w / 2, 1.5)), k.plant("palm", (-.7, .7, .01), 1.6, (.25, .4, "@terra")), k.bench((-1.2, w * .6, .01), 180, 1.8)), None, "@white", .3, A, .6, 4.5, wall="@mint", floor="@ivory")), (24.4, 29.2, 0, 3.0, k.roller("@aqua"))], .2)
    k.quad((xl, 15, G0 - .02), (X + .02, 15, G0 - .02), (X + .02, -15, G0 - .02), (xl, -15, G0 - .02), W); k.box((.4, 30, .5), (X, 0, G0 + .05), W, bevel=.04)
    k.facade((X, -14.8), (xl, -14.8), 0, G0, W); k.facade((xl, 14.8), (X, 14.8), 0, G0, W); [k.quad((X, a, 0), (X, a + .2, 0), (X, a + .2, G0), (X, a, G0), P) for a in (-15, 14.8)]
    for y in (-14.7, -8.6, -2.9, 2.9, 8.6, 14.7):                              # leaning V columns
        [k.sweep([(-.16, -.16), (.16, -.16), (.16, .16), (-.16, .16)], [(8.4, y, 0), (9.6 if q > 0 else 7.0, y, G0 - .22)], W, up=(0, 1, 0)) for q in (-1, 1)]; k.box((.7, .5, .16), (8.4, y, .08), F, bevel=.03)
    cz = 3.35; k.prism([(xl, -2.9), (10.2, -2.0), (11.4, 0), (10.2, 2.0), (xl, 2.9)], cz, cz + .26, W, bevel=.04, bottom=True); [k.cyl(.08, .02, (x, y, cz - .015), "Lamp_Warm", 12) for x in (6.6, 8.2, 9.8) for y in (-1, 1)]
    with k.at((10.85, -1.02, cz + .28), -29.7): k.text("PALM", .72, (0, 0, 0), "Neon_Pink", W, .1)
    with k.at((10.85, 1.02, cz + .28), 29.7): k.text("COURT", .62, (0, 0, 0), "Neon_Pink", W, .1)
    for y in (-11.6, -5.8, 5.8): k.planter(3.6, .8, .5, (8.9, y, 0), W, ("agave", "fern", "flower", "bush"), size=.65, step=.5); k.plant("palm", (8.9, y, .5), 1.9, None, 13)
    k.bench((7.3, -5.8, 0), 180, 1.8, "@coral", "@white"); k.bench((7.3, 5.8, 0), 180, 1.8, "@coral", "@white"); [k.bollard(9.6, y, "@white", .8, .07) for y in (9.0, 14.4)]; k.box((2, 1.9, .014), (6.6, 0, .012), "@teal"); k.bike((7.2, -11.4, 0), 88); k.bike((7.2, -10.7, 0), 92); [k.tube([(7.0, y, 0), (7.0, y, .75), (7.5, y, .75), (7.5, y, 0)], .025, "@lgrey", 6) for y in (-11.9, -11.05, -10.3)]
    with k.face((xl, -15), (xl, 15)): k.pic("intercom", .24, .48, (.012, 12.5, 1.45)); [k.lamp_wall(y, 2.6, "box", "@white") for y in (.4, 6.3, 12.5, 17.5, 23.8, 29.6)]; k.pic("hours", .3, .45, (.012, 6.3, 1.6)); k.pic("rent", .75, .5, (-.05, 1.5, 1.2))
    k.point("door", xl + 1.2, 0, 0); k.point("garage", X + 4.2, 11.8, 0); k.point("bench_1", 7.3, -5.8, 0, 180); k.point("bench_2", 7.3, 5.8, 0, 180)
    k.light("rect", (8.2, 0, cz - .1), 1300, "ffdcaa", 9, size=(3, 2)); k.light("rect", (7.6, -9, G0 - .3), 900, "ffdcaa", 9, size=(.5, 7)); k.light("rect", (7.6, 9, G0 - .3), 900, "ffdcaa", 9, size=(.5, 7)); k.light("point", (9.6, 0, tz - 2.5), 900, "ff8fc0", 9)
    k.person(9.8, -3); k.person(7, .9)
    k.done([("front", (56, -27, 12), (0, 0, 22), 40), ("street", (27, 15, 1.7), (6, -2, 12), 22), ("back", (-56, 31, 16), (0, 0, 20.5), 40), ("close", (17, -9, 1.7), (6, .5, 3.2), 24), ("mid", (24, 14, 19), (6, 0, 19), 34), ("roof", (24, 26, 56), (0, 0, 35), 34), ("night", (44, 22, 3), (2, -1, 21), 32, 1)])


TABLE = dict(condo_azure=condo_azure, condo_palm=condo_palm)
if __name__ == "__main__": main(TABLE)
