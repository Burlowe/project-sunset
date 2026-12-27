"""Club Pulsar, 26 x 26 m, walk-in night club. Outside: charcoal walls, a wall-high equaliser of steel fins with neon, a telescoping portal of light frames, a round emblem with rings and rays, a rope lane.
Inside: vestibule with cash desk, 6 m high hall with a light-grid dance floor, DJ stage with a LED wall, a long bar, lounge booths, truss with moving heads and a mirror ball, toilets."""
from lib import *

CH, BK, CR, DK, FLO = "Stucco_Charcoal", "Trim_Black", "Trim_Chrome", "Plaster_Dark", "Deco_ClubFloor"
P_, C_, V_ = "Deco_LedPink", "Deco_LedCyan", "Deco_LedViolet"
Z = .02


def booth(k, x, y, yaw, mat, w=2.5):
    """U-shaped upholstered bench that opens along yaw, round table in the middle."""
    with k.at((x, y, Z), yaw):
        r = w / 2; A = [(-.1, r)] + [(-.1 - .0 + 0 - r * .55 * sin(t) * 1.25, r * cos(t)) for t in range(15, 166, 10)] + [(-.1, -r)]; A = [(.75, r)] + A + [(.75, -r)]; I = Path(A[::-1]); bar(k, I, 0, I.L, .12, .44, .0, .62, mat); bar(k, I, .02, I.L - .02, .0, .12, .06, .5, BK); bar(k, I, 0, I.L, .44, 1.08, -.0, .16, mat); n = round(I.L / .32)
        for i in range(n): u = I.L * (i + .5) / n; p, q = I.at(u, .19), I.at(u, .2); k.tube([(p.x, p.y, .5), (p.x, p.y, 1.04)], .045, mat, 6)
        k.tube([(*p, 1.09) for p in I.sub(.05, I.L - .05, .08)], .016, P_, 6); k.tube([(*p, .08) for p in I.sub(.05, I.L - .05, .5)], .012, V_, 5); k.lathe([(.26, 0), (.25, .02), (.04, .05), (.035, .66), (.1, .68)], (.25, 0, 0), CR, 18); k.lathe([(0, .68), (.44, .68), (.45, .7), (.44, .72), (0, .72)], (.25, 0, 0), BK, 28)
        for a in (20, 140, 250): k.lathe([(.03, .0), (.004, .01), (.004, .09), (.036, .13), (.04, .18), (.034, .18), (.03, .135), (0, .1)], (.25 + .25 * cos(a), .25 * sin(a), .72), CR, 10)
        k.lathe([(0, 0), (.045, 0), (.045, .09), (.04, .09), (.04, .02), (0, .02)], (.25, 0, .72), "Lamp_Warm", 12)


def head(k, x, y, z, tilt, yaw, led):
    """Moving head lamp under a truss."""
    k.box((.26, .3, .1), (x, y, z - .05), BK, bevel=.015)
    with k.at((x, y, z - .28), yaw, tilt): [k.box((.1, .03, .3), (0, s * .16, .05), BK) for s in (-1, 1)]; k.cyl(.12, .3, (0, 0, -.2), BK, 18, r2=.1); k.cyl(.105, .012, (0, 0, -.212), led, 18)


def truss(k, a, b, s=.28, mat="Metal_Grey"):
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; d.normalize(); n = d.cross(Vector((0, 0, 1))).normalized(); u = Vector((0, 0, 1)); C = [n * p * s / 2 + u * q * s / 2 for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; [k.tube([a + c, b + c], .02, mat, 6) for c in C]; m = max(2, round(L / (s * 1.6)))
    for i in range(m): p, q = a + d * (L * i / m), a + d * (L * (i + 1) / m); [k.tube([p + C[j], q + C[(j + 1) % 4]], .009, mat, 4) for j in range(4)]


def speaker(k, x, y, z, yaw, w=.7, h=1.2, d=.6, cones=((.24, .32), (.24, .84))):
    with k.at((x, y, z), yaw): k.box((d, w, h), (0, 0, h / 2), BK, bevel=.02); [k.cyl(r, .02, (d / 2 + .005, 0, zz), "Metal_Dark", 24, axis="x") or k.cyl(r * .35, .05, (d / 2 + .005, 0, zz), BK, 16, axis="x") or k.tube([(d / 2 + .02, r * cos(t), zz + r * sin(t)) for t in range(0, 360, 20)], .012, "Metal_Grey", 5, True) for r, zz in cones]


def build(k):
    k.swap = {"Trim_White": BK, "Glass_Window": BK}
    R = random.Random(8); X, H = 11.0, 10.2; ey = -5.2                                             # facade plane, roof, middle of the entrance
    B = Path(rnd([(-12.6, -12.6), (X, -12.6, 2.6), (X, 12.6), (-12.6, 12.6)], step=6), True); u = B.u; ops = []
    ops.append((u(X, ey) - 1.7, u(X, ey) + 1.7, 0, 3.3, None)); 
    c = u(-12.6, 3.2); ops += [(c - .95, c + .95, .02, 2.35, door(2, "Metal_Dark", "Metal_Grey", y=.1, style="service", pull=None)), (c - 7.6, c - 4.4, .02, 3.4, shutter()), (c + 5.0, c + 6.6, 2.4, 3.6, grille()), (c + 8.6, c + 10.2, 2.4, 3.6, grille())]
    for x in (-9.0, -4.0, 1.0): c = u(x, 12.6); ops += [(c - .65, c + .65, 7.4, 8.5, win(2, 2, "Metal_Dark"))]
    c = u(-8.4, -12.6); ops += [(c - .95, c + .95, .02, 2.35, door(2, "Metal_Dark", "Metal_Grey", y=.1, style="service", pull=None))]; c = u(-2, -12.6); ops += [(c - 1.0, c + 1.0, 7.4, 8.4, grille()), (c + 4.4, c + 6.4, 7.4, 8.4, grille())]
    ca = u(8.4, -12.6) + .5; cb = u(X, -10.0) - .5; ops.append((ca + .3, cb - .3, .9, 8.7, None))                                   # glass blocks on the round corner
    wall(k, B, 0, H, CH, ops, .35, reveal=BK); S = Slot(k, B, ca + .3, cb - .3, .9, 8.7, .35); blocks("Neon_Purple", .3, .06, BK)(k, S); [bar(k, B, ca + .3, cb - .3, z, z + .07, -.02, .12, CR) for z in (.9, 2.85, 4.8, 6.75, 8.66)]
    parapet(k, B, H, 10.9, CH, BK, .3, .08, .12, "Roof_Gravel", H + .02); band(k, B, 0, .9, .05, BK, 0, u(X, ey - 1.75)); band(k, B, 0, .9, .05, BK, u(X, ey + 1.75), u(-12.6, 12.5)); [band(k, B, z, .035, .065, CR, a, b) for z in (.62, .72, .86) for a, b in ((u(-6.8, -12.6), u(X, ey - 1.75)), (u(X, ey + 1.75), u(-6, 12.6)))]
    k.tube([(*p, 10.75) for p in B.sub(u(-3, -12.6), u(X, 12.45), -.1)], .022, "Neon_Pink", 6); band(k, B, 9.5, .12, .08, CR, u(-6, -12.6), u(X, 12.55)); band(k, B, 3.95, .1, .07, CR, u(-6, -12.6), u(X, ey - 3.0))
    # ---- portal: five frames that telescope out of the wall, each with a line of light
    for i in range(6):
        w = 1.75 + .34 * i; h = 3.3 + .32 * i; x = X - .05 + .0; d = .34 + .24 * i; t = .3
        for s in (-1, 1): k.box((d, t, h + t), (x + d / 2, ey + s * (w + t / 2), (h + t) / 2), (BK, CH)[i % 2], bevel=.02)
        k.box((d, 2 * w, t), (x + d / 2, ey, h + t / 2), (BK, CH)[i % 2], bevel=.02); m = ("Neon_Pink", "Neon_Purple", "Neon_Cyan")[i % 3]; xx = x + d + .02; k.tube([(xx, ey - w - .05, .05), (xx, ey - w - .05, h + .05), (xx, ey + w + .05, h + .05), (xx, ey + w + .05, .05)], .022, m, 6)
    k.quad((X - .1, ey - 1.7, Z + .002), (X + 2.0, ey - 1.7, Z + .002), (X + 2.0, ey + 1.7, Z + .002), (X - .1, ey + 1.7, Z + .002), "Carpet_Club")
    # ---- emblem above the door: rings, rays and a bright core
    ez = 7.3; k.cyl(2.05, .16, (X + .08, ey, ez), BK, 56, axis="x"); k.tube([(X + .16, ey + 2.05 * cos(t), ez + 2.05 * sin(t)) for t in range(0, 360, 7)], .05, CR, 8, True)
    for r, m in ((1.85, "Neon_Pink"), (1.42, "Neon_Purple"), (1.0, "Neon_Cyan"), (.62, "Neon_Pink")): k.tube([(X + .21, ey + r * cos(t), ez + r * sin(t)) for t in range(0, 360, 8)], .026, m, 6, True)
    k.cyl(.3, .3, (X + .22, ey, ez), "Neon_Cyan", 28, axis="x")
    for i in range(24): t = 15 * i; L = 3.0 if i % 6 == 0 else 2.6 if i % 2 == 0 else 2.35; L = min(L, 2.75) if sin(t) > .7 else L; k.tube([(X + .1, ey + 2.15 * cos(t), ez + 2.15 * sin(t)), (X + .1, ey + L * cos(t), ez + L * sin(t))], .022, ("Neon_Pink", "Neon_Cyan")[i % 2], 6)
    # ---- equaliser wall: 30 fins, light length follows a wave
    n = 30; y0, y1 = -.75, 12.2
    for i in range(n):
        y = y0 + (y1 - y0) * i / (n - 1); k.prism(rounded_rect(X - .02, X + .42, y - .045, y + .045, .04, 3, "ad"), 1.0, 9.35, BK if i % 2 else "Metal_Dark", bevel=.02); a = .5 + .5 * math.sin(i * .52 + .6) * math.cos(i * .21 + .3); L = .7 + 4.3 * a + .5 * R.random(); m = "Neon_Cyan" if L < 2.2 else "Neon_Purple" if L < 3.7 else "Neon_Pink"; k.tube([(X + .45, y, 1.25), (X + .45, y, 1.25 + L)], .024, m, 6); k.box((.08, .1, .14), (X + .43, y, 1.18), CR); k.box((.08, .1, .08), (X + .43, y, 1.31 + L), CR)
    k.box((.5, y1 - y0 + .3, .14), (X + .22, (y0 + y1) / 2, 1.0), BK, bevel=.03); k.box((.62, 9.3, 2.25), (X + .3, 7.4, 8.05), BK, bevel=.06); k.box((.66, 9.4, .06), (X + .3, 7.4, 6.98), CR, bevel=.02); k.box((.66, 9.4, .06), (X + .3, 7.4, 9.12), CR, bevel=.02)
    letters(k, "PULSAR", 1.42, (X + .62, 7.75, 7.3), 0, "channel", "Neon_Pink", mat=CR, depth=.16, sw=.22, r=.03, gap=.24)
    # ---- rope lane, bouncer desk, posters, wall lamps
    for i in range(5): rope(k, (12.7, -2.6 + 1.7 * i, 0), (12.7, -.9 + 1.7 * i, 0), CR, "Fabric_Red", (1, i == 4)); k.point(f"queue_{i + 1}", 12.1, -2.2 + 1.5 * i, 0, -90)
    rope(k, (12.9, ey - 2.4, 0), (11.6 + 1.3, ey - 4.2, 0), CR, "Fabric_Red")
    with k.at((12.3, ey - 4.7, 0), 0): k.box((.5, .6, 1.1), (0, 0, .55), BK, bevel=.03); k.box((.6, .7, .05), (0, 0, 1.12), CR, bevel=.01); k.tube([(.1, .2, 1.14), (.1, .2, 1.4), (.0, .05, 1.46)], .012, CR, 6); k.box((.1, .14, .04), (0, .02, 1.45), "Lamp_Warm"); k.tube([(.26, -.3, .1), (.26, .3, .1)], .015, "Neon_Purple", 6)
    k.point("guard_1", 12.4, ey - 3.6, 0, 0); k.point("guard_2", 12.6, ey + 2.6, 0, 0); k.point("door", X + .4, ey, Z, 0); k.point("inside", 7.6, ey, Z, 180)
    # ================= inside: hall 19 x 19.4 m, ceiling 6.2 m
    hx0, hx1, hy0, hy1, hz = -11.0, 7.6, -12.0, 7.4, 6.2
    k.quad((hx0, hy0, Z), (hx1, hy0, Z), (hx1, hy1, Z), (hx0, hy1, Z), FLO); k.quad((hx0, hy1, hz), (hx1, hy1, hz), (hx1, hy0, hz), (hx0, hy0, hz), DK)
    I = Path([(hx0, hy0), (hx0, hy1), (hx1, hy1), (hx1, hy0)], True)                          # runs clockwise, so its outside is the room
    q = I.u; vx = q(hx1, ey); bw = [(vx - 1.6, vx + 1.6, Z, 3.0, None), (q(hx0, 4.4) - .5, q(hx0, 4.4) + .5, Z, 2.15, door(1, BK, "Metal_Dark", y=.06, style="panel", pull=CR)), (q(hx0, 6.0) - .5, q(hx0, 6.0) + .5, Z, 2.15, door(1, BK, "Metal_Dark", y=.06, style="panel", pull=CR)), (q(-8.4, hy0) - 1.0, q(-8.4, hy0) + 1.0, Z, 2.3, door(2, "Metal_Dark", "Metal_Grey", y=.06, style="service", pull=None))]; wall(k, I, 0, hz, DK, bw, .25, reveal=BK)
    # vestibule between the street and the hall
    vy0, vy1 = -7.6, -2.8; k.quad((hx1, vy0, Z), (X, vy0, Z), (X, vy1, Z), (hx1, vy1, Z), "Carpet_Club"); k.quad((hx1, vy1, 3.35), (X, vy1, 3.35), (X, vy0, 3.35), (hx1, vy0, 3.35), DK); J = Path([(X - .34, vy0), (hx1 + .24, vy0), (hx1 + .24, vy1), (X - .34, vy1)], True); j = J.u; wall(k, J, 0, 3.35, DK, [(j(X - .34, ey) - 1.75, j(X - .34, ey) + 1.75, 0, 3.3, None), (j(hx1 + .24, ey) - 1.6, j(hx1 + .24, ey) + 1.6, 0, 3.0, None), (j(9.2, vy0) - 1.1, j(9.2, vy0) + 1.1, 1.05, 2.5, None)], .1, reveal=BK)
    k.quad((hx1, ey - 1.6, Z + .001), (hx1 + .3, ey - 1.6, Z + .001), (hx1 + .3, ey + 1.6, Z + .001), (hx1, ey + 1.6, Z + .001), "Carpet_Club"); k.box((2.5, .5, .06), (9.2, vy0 + .05, 1.05), CR, bevel=.015); room(k, 8.0, 10.4, vy0 - 1.7, vy0 - .1, 0, 3.0, FLO, "Carpet_Club", DK, "Y"); k.tube([(8.1, vy0 - 1.1, 1.9), (10.3, vy0 - 1.1, 1.9)], .02, CR, 6)
    for i in range(14): k.box((.09, .42, .85), (8.25 + .15 * i, vy0 - 1.1, 1.45), (BK, "Fabric_Red", "Metal_Dark", DK)[R.randrange(4)], bevel=.03)
    k.sign("Poster_Pulsar", 1.0, 1.5, (9.25, vy1 - .05, 1.75), -90, .05, CR); [k.tube([(9.25 + q * .6, vy1 - .09, .95), (9.25 + q * .6, vy1 - .09, 2.55)], .014, P_, 6) for q in (-1, 1)]; letters(k, "CAJA", .24, (9.2, vy0 + .02, 2.68), 90, "tube", P_, BK, r=.012, stand=.03); k.point("cash_desk", 9.2, vy0 + .8, Z, -90); k.box((.3, .3, .2), (8.6, vy0 - .15, 1.18), BK, bevel=.02)
    for s, y in ((1, vy0 + .02), (-1, vy1 - .02)): [k.tube([(x, y + s * .03, .3), (x, y + s * .03, 3.1)], .014, (V_, P_)[i % 2], 5) for i, x in enumerate((8.0, 10.55))]
    for r in range(4): k.tube([(hx1 + .35 + .75 * r, vy0 + .1, 3.3), (hx1 + .35 + .75 * r, vy1 - .1, 3.3)], .016, (P_, V_)[r % 2], 6)
    # dance floor: 9 x 9 tiles
    dx, dy, e, N = -1.4, -2.6, .98, 9
    [k.box((N * e + .3, .1, .02), (dx, dy + s * (N * e / 2 + .08), Z + .004), CR) or k.box((.1, N * e + .1, .02), (dx + s * (N * e / 2 + .08), dy, Z + .004), CR) for s in (-1, 1)]
    for a in range(N):
        for b in range(N):
            r = math.hypot(a - 4, b - 4); m = (P_, V_, C_)[int(r * .95 + .3) % 3] if (a + b) % 2 == 0 else FLO; x, y = dx + (a - 4) * e, dy + (b - 4) * e; h = e / 2 - .025; k.add([(x - h, y - h, .03), (x + h, y - h, .03), (x + h, y + h, .03), (x - h, y + h, .03)], [(0, 1, 2, 3)], m)
            k.quad((x - e / 2, y - e / 2, Z + .003), (x + e / 2, y - e / 2, Z + .003), (x + e / 2, y + e / 2, Z + .003), (x - e / 2, y + e / 2, Z + .003), BK)
    for i in range(12): a = 30 * i; r = 1.5 + 1.9 * (i % 3) / 2; k.point(f"dance_{i + 1}", dx + r * cos(a), dy + r * sin(a), .03, a + 180)
    # DJ stage with a LED wall of rings
    k.box((3.0, 7.6, .35), (hx0 + 1.5, dy, .175), BK, bevel=.02); k.tube([(hx0 + 3.02, dy - 3.75, .33), (hx0 + 3.02, dy + 3.75, .33)], .016, C_, 6); [k.box((.35, 1.0, .175), (hx0 + 3.17, dy + 4.0 * s * .78, .0875), BK, bevel=.01) for s in (-1, 1)]
    k.box((.12, 7.4, 4.1), (hx0 + .1, dy, 3.0), BK, bevel=.02)
    g = .165                                                                                    # fine pixels: a bright core, three rings and a wreath of rays
    for a in range(44):
        for b in range(24):
            y, z = dy + (a - 21.5) * g, 3.0 + (b - 11.5) * g; r = math.hypot(y - dy, z - 3.0); t = (math.degrees(math.atan2(z - 3.0, y - dy)) + 360) % 22.5; m = P_ if r < .3 else V_ if .52 < r < .76 else C_ if .98 < r < 1.2 else P_ if 1.42 < r < 1.62 else (V_ if r < 2.5 else C_) if r > 1.86 and abs(t - 11.25) < 95 * g / r / 2 + 1.5 else None
            m and k.quad((hx0 + .17, y - g * .43, z - g * .43), (hx0 + .17, y + g * .43, z - g * .43), (hx0 + .17, y + g * .43, z + g * .43), (hx0 + .17, y - g * .43, z + g * .43), m)
    for y0_, y1_ in ((hy0 + .2, dy - 5.6), (dy + 5.6, 3.6)): [k.box((.08, .16, hz - .6), (hx0 + .04, y, hz / 2 + .1), "Metal_Dark", bevel=.02) for y in np.arange(y0_ + .1, y1_, .3)]
    for i in range(16): x = -7.6 + .74 * i; k.box((.7, .12, 1.0), (x + .3, hy0 + .06, 1.5), "Fabric_Red", bevel=.045)                      # padded wall behind the booths
    for i in range(15): y = hy0 + 1.0 + .55 * i; (abs(y - ey) > 2.1) and k.box((.1, .4, 2.6), (hx1 - .05, y, 1.55), "Fabric_Red", bevel=.04); (abs(y - ey) > 2.1) and i % 2 and k.tube([(hx1 - .04, y + .275, .3), (hx1 - .04, y + .275, 5.6)], .012, V_, 5)
    for y in (.2, 2.4, 4.6): sconce(k, hx1 - .02, y, 3.4, 180, CR, P_, 1.1)
    with k.at((hx0 + 2.1, dy, .35)):                                                            # booth: faceted front with a light mesh, two decks and a mixer
        k.prism([(-.35, -1.35), (.25, -1.35), (.5, -.9), (.5, .9), (.25, 1.35), (-.35, 1.35)], 0, 1.05, BK, bevel=.03); [k.tube([(.53, -.9 + 1.8 * i / 6, .1), (.53, -.9 + 1.8 * (i + 1) / 6, .95 if i % 2 == 0 else .1), ], .014, P_, 5) for i in range(6)]; k.tube([(.28, -1.33, 1.0), (.53, -.9, 1.0), (.53, .9, 1.0), (.28, 1.33, 1.0)], .016, C_, 6); k.tube([(.28, -1.33, .06), (.53, -.9, .06), (.53, .9, .06), (.28, 1.33, .06)], .016, V_, 6)
        for s in (-1, 1): k.box((.42, .4, .07), (.05, s * .62, 1.09), "Metal_Dark", bevel=.01); k.cyl(.15, .03, (.05, s * .62, 1.12), CR, 26); k.cyl(.05, .034, (.05, s * .62, 1.12), P_, 16); speaker(k, .1, s * 1.62, .7, 180, .42, .62, .38, ((.13, .2), (.07, .47)))
        k.box((.42, .34, .09), (.05, 0, 1.1), "Metal_Dark", bevel=.01); [k.cyl(.012, .03, (-.08 + .07 * i, -.1 + .066 * jj, 1.145), CR if (i + jj) % 3 else C_, 8) for i in range(4) for jj in range(4)]; k.box((.02, .5, .3), (.33, 0, 1.3), "Metal_Dark", bevel=.01); k.box((.012, .46, .26), (.315, 0, 1.3), C_)
    k.point("dj", hx0 + 1.35, dy, .35, 0); [speaker(k, hx0 + 2.4, dy + s * 4.75, Z, 0, 1.1, 1.0, .9, ((.4, .5),)) or speaker(k, hx0 + 2.4, dy + s * 4.75, 1.02, 0, .8, 1.5, .7, ((.28, .4), (.28, 1.04))) for s in (-1, 1)]
    # truss square over the floor, moving heads, mirror ball, light tubes
    tz = 5.2; q1, q2, q3, q4 = (dx - 4.2, dy - 4.2, tz), (dx + 4.2, dy - 4.2, tz), (dx + 4.2, dy + 4.2, tz), (dx - 4.2, dy + 4.2, tz); [truss(k, a, b) for a, b in ((q1, q2), (q2, q3), (q3, q4), (q4, q1), ((dx, dy - 4.2, tz), (dx, dy + 4.2, tz)))]; [k.tube([(x, y, tz), (x, y, hz)], .012, "Metal_Grey", 4) for x in (dx - 4.2, dx, dx + 4.2) for y in (dy - 4.2, dy + 4.2)]
    for i in range(16): a = (i % 4 + .5) / 4 * 8.4 - 4.2; x, y = ((dx + a, dy - 4.2), (dx + 4.2, dy + a), (dx + a, dy + 4.2), (dx - 4.2, dy + a))[i // 4]; head(k, x, y, tz - .14, R.uniform(15, 40), math.degrees(math.atan2(dy - y, dx - x)) + 180 + R.uniform(-40, 40), (P_, C_, V_)[i % 3])
    k.tube([(dx, dy, tz), (dx, dy, tz - .55)], .012, CR, 5); br = .42; V, F = [], []                                                  # mirror ball with flat facets
    for i in range(12):
        for jj in range(24):
            t0, t1 = 180 * i / 12, 180 * (i + 1) / 12; p0, p1 = 15 * jj + .8, 15 * (jj + 1) - .8; b = len(V); V += [(dx + br * sin(t) * cos(p), dy + br * sin(t) * sin(p), tz - .95 + br * cos(t)) for t, p in ((t1 - .8, p0), (t1 - .8, p1), (t0 + .8, p1), (t0 + .8, p0))]; F.append((b, b + 1, b + 2, b + 3))
    k.add(V, F, CR); k.lathe([(br * .97 * sin(t), -br * .97 * cos(t)) for t in range(0, 181, 15)], (dx, dy, tz - .95), BK, 24)
    for i in range(7): y = hy0 + 1.6 + 2.65 * i; k.tube([(hx0 + 3.6, y, hz - .06), (hx1 - .4, y, hz - .06)], .02, (V_, P_, V_, C_)[i % 4], 6)
    # bar along the left wall: counter with a light edge, back bar with lit shelves, stools, taps
    bx0, bx1, by = -5.4, 5.6, 5.2; k.box((bx1 - bx0, .7, 1.08), ((bx0 + bx1) / 2, by, Z + .54), BK, bevel=.03); k.box((bx1 - bx0 + .2, .86, .06), ((bx0 + bx1) / 2, by - .03, Z + 1.11), CR, bevel=.015); [k.box((.42, .03, .84), (bx0 + .35 + .52 * i, by - .36, Z + .56), "Metal_Dark", bevel=.01) for i in range(21)]; k.tube([(bx0, by - .4, Z + 1.04), (bx1, by - .4, Z + 1.04)], .016, P_, 6); k.tube([(bx0, by - .42, Z + .09), (bx1, by - .42, Z + .09)], .016, V_, 6); k.tube([(bx0 + .1, by - .52, Z + .22), (bx1 - .1, by - .52, Z + .22)], .022, CR, 8)
    k.box((bx1 - bx0, .5, .95), ((bx0 + bx1) / 2, hy1 - .27, Z + .48), BK, bevel=.02); k.box((bx1 - bx0, .06, 2.4), ((bx0 + bx1) / 2, hy1 - .04, 2.4), "Metal_Dark"); [k.box((bx1 - bx0 - .3, .3, .04), ((bx0 + bx1) / 2, hy1 - .18, z), CR) or k.tube([(bx0 + .2, hy1 - .08, z + .04), (bx1 - .2, hy1 - .08, z + .04)], .014, (P_, C_, V_)[i], 5) for i, z in enumerate((1.45, 2.0, 2.55))]
    for i, z in enumerate((1.47, 2.02, 2.57)): bottles(k, (bx0 + .3, hy1 - .2), (bx1 - .3, hy1 - .2), z, 34, (CR, "Lamp_Warm", "Metal_Dark", C_, "Fabric_Red"), i + 2)
    [stool(k, bx0 + .7 + 1.06 * i, by - .95, Z, "Fabric_Red", CR) or k.point(f"seat_{i + 1}", bx0 + .7 + 1.06 * i, by - .95, Z + .76, 90) for i in range(10)]; [pendant(k, bx0 + 1.0 + 1.5 * i, by - .05, 3.9 + .0, .7, .16, CR, "Lamp_Warm", "bell") or k.tube([(bx0 + 1.0 + 1.5 * i, by - .05, 3.9), (bx0 + 1.0 + 1.5 * i, by - .05, hz)], .008, BK, 4) for i in range(7)]
    for x in (-2.0, 2.4): k.tube([(x - .3, by + .05, Z + 1.14), (x - .3, by + .05, Z + 1.5), (x + .3, by + .05, Z + 1.5), (x + .3, by + .05, Z + 1.14)], .03, CR, 8); [k.tube([(x - .2 + .2 * i, by, Z + 1.5), (x - .2 + .2 * i, by - .1, Z + 1.42)], .012, CR, 5) or k.box((.03, .03, .16), (x - .2 + .2 * i, by + .02, Z + 1.6), (P_, C_, V_)[i]) for i in range(3)]
    k.point("counter", .6, by - .95, Z, 90); k.point("barkeeper", .6, by + .75, Z, -90); k.point("barkeeper_2", -3.0, by + .75, Z, -90)
    # lounge: four booths along the right wall, two round ones at the front wall
    for i, x in enumerate((-6.0, -2.9, .2, 3.3)): booth(k, x, hy0 + 1.35 - .1, 90, "Fabric_Red"); k.point(f"lounge_{i + 1}", x, hy0 + .75, Z + .45, 90); k.box((.08, 2.0, 1.5), (x + 1.55, hy0 + 1.0, .75), "Metal_Dark", bevel=.02); k.tube([(x + 1.55, hy0 + 2.0, .05), (x + 1.55, hy0 + 2.0, 1.52), (x + 1.55, hy0 + .1, 1.52)], .012, V_, 5)
    k.quad((hx0 + 3.6, hy0 + .01, Z + .004), (hx1, hy0 + .01, Z + .004), (hx1, hy0 + 3.6, Z + .004), (hx0 + 3.6, hy0 + 3.6, Z + .004), "Carpet_Club"); [k.tube([(-7.2 + 3.1 * i, hy0 + .04, 2.0 + .55 * jj + .0), (-4.8 + 3.1 * i, hy0 + .04, 2.0 + .55 * jj)], .014, (P_, V_, C_)[(i + jj) % 3], 5) for i in range(4) for jj in range(4)]
    for y in (1.0, 3.6): table(k, hx1 - 1.0, y, Z, .34, BK, CR, False, 1.08); [k.lathe([(.03, .0), (.004, .01), (.004, .09), (.036, .13), (.04, .18), (.034, .18), (.03, .135), (0, .1)], (hx1 - 1.0 + d, y, Z + 1.08), CR, 10) for d in (-.12, .14)]
    # signs inside: toilets, exit, name over the bar
    letters(k, "WC", .34, (hx0 + .02, 5.2, 2.45), 0, "tube", C_, BK, r=.014, stand=.04); k.point("toilets", hx0 + .9, 4.4, Z, 180); letters(k, "SALIDA", .2, (-8.4, hy0 + .02, 2.5), 90, "tube", C_, BK, r=.011, stand=.03); letters(k, "SALIDA", .2, (hx1 - .02, ey, 3.15), 180, "tube", C_, BK, r=.011, stand=.03); letters(k, "PULSAR", .62, (-.0, hy1 - .02, 3.35), -90, "tube", P_, BK, r=.02, stand=.05)
    for y, m in ((4.4, 0), (6.0, 1)): k.cyl(.045, .012, (hx0 + .19 - .0, y, 1.75), CR, 14, axis="x"); k.box((.012, .1 if m else .07, .2), (hx0 + .19, y, 1.58), CR, taper=.4 if m else 1)
    # ---- roof, sides, back
    [ac(k, x, y, H + .02, 0, 1.35) for x in (-8.6, -6.4) for y in (-6.5, -4.4)]; duct(k, [(-5.2, -5.4, H + .8), (-.6, -5.4, H + .8), (-.6, 2.0, H + .8)], .9, .7, feet=.4); duct(k, [(-8.6, -3.2, H + .8), (-8.6, 3.0, H + .8)], .7, .6, feet=.4); [mushroom(k, x, y, H + .02, .55) for x, y in ((4.0, 6.0), (4.0, 9.4), (.4, 9.4))]; stairhouse(k, -4.0, 9.6, H, 3.0, 3.4, 2.5, 180, CH, BK); [vent(k, x, y, H + .02) for x, y in ((8.2, -9.4), (6.4, 1.2), (-10.6, 10.6))]; dish(k, 1.8, -10.2, H + .02, 180); antenna(k, -11.0, -10.6, H + .02, 3.4, 30)
    for s in (-1, 1):                                                                           # two sky beams on the roof
        with k.at((8.6, 5.2 + 3.4 * s, H + .02)): k.box((.5, .5, .2), (0, 0, .1), "Metal_Dark", bevel=.02); k.cyl(.3, .5, (0, 0, .35), BK, 24, r2=.36); k.cyl(.33, .02, (0, 0, .85), "Neon_Cyan", 24)
    [downpipe(k, B, u(*p), .1, 10.0, "Metal_Grey", .055) for p in ((-12.6, 12.0), (-12.2, -12.6), (4.0, 12.6), (4.6, -12.6))]; meters(k, B, u(-12.6, 5.9), 1.0, 3, 5.0); [bulkhead(k, *B.at(u(*p)), 2.75, B.yaw(u(*p))) for p in ((-12.6, 3.2), (-8.4, -12.6))]; bulkhead(k, -12.6, 9.2, 3.7, 180); duct(k, [(-12.85, -4.2, 3.0), (-12.85, -4.2, 11.4), (-11.8, -4.2, 11.4)], .45, .8); hang(k, (-12.65, 12, 5.0), (-12.65, -12, 5.0), .3); ladder(k, -12.75, -8.6, 2.6, 11.0, 180, "Metal_Dark", False, .0)
    duct(k, [(-6.2, 12.82, 3.0), (-6.2, 12.82, 6.4), (1.6, 12.82, 6.4), (1.6, 12.82, 11.2), (1.6, 12.0, 11.2)], .4, .4, wall="y"); k.box((.08, 25.0, .5), (-12.6, 0, 9.3), BK); letters(k, "PULSAR", 1.7, (-12.62, 2.4, 6.4), 180, "solid", mat="Metal_Grey", sw=.26, depth=.015, gap=.24)
    for c_, p in (("ff4fa3", (dx - 2.2, dy - 1.5, 4.6)), ("35c8ff", (dx + 2.2, dy + 1.5, 4.6)), ("9a4dff", (dx, dy, 3.0))): k.light("point", p, 4200, c_, 11, night=False)
    k.light("spot", (dx, dy, 5.0), 5200, "ff7ac0", 10, 70, night=False); k.light("point", (-2.6, by - .2, 3.0), 2400, "ffb070", 6, night=False); k.light("point", (3.0, by - .2, 3.0), 2400, "ffb070", 6, night=False); k.light("point", (-4.4, hy0 + 1.8, 2.8), 2200, "ff4fa3", 6, night=False); k.light("point", (1.8, hy0 + 1.8, 2.8), 2200, "a45cff", 6, night=False); k.light("point", (9.2, ey, 2.7), 1500, "ff5fb0", 6, night=False); k.light("point", (hx0 + 1.4, dy, 3.6), 2200, "4fd8ff", 8, night=False); k.light("point", (13.0, ey, 3.6), 1300, "ff4fa3", 8); k.light("point", (13.0, 6.0, 5.2), 1300, "8a5cff", 10)


PICS = dict(shots=("front", "hall", "back"), night=("left", "street", "hall", "bar", "lounge", "entry", "vest"), max_tris=220000, extra=dict(street=((17.2, 4.6, 1.65), (10.5, -4.0, 3.6), 20), hall=((6.9, -4.6, 1.65), (-8, -2.2, 2.0), 17), bar=((-4.6, .6, 1.65), (4.0, 7.2, 1.8), 19), lounge=((4.8, -5.6, 1.65), (-5.6, -11.2, 1.0), 20), vest=((9.8, -7.2, 1.65), (8.9, -2.8, 1.8), 20), entry=((15.0, -6.0, 1.65), (6, -4.9, 1.9), 22)))
