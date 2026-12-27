"""House D: mid-century modern. Butterfly roof over clerestory glass, coral stone spine wall and chimney, breeze block screens, recessed entrance with an orange door, carport under the raised wing, terrace at the back."""
from common import *


def house_d():
    h = Home("house_d"); W, T, O, K = "Stucco_White", "Trim_White", "Paint_Coral", "Rock_Coral"; h.alias.update(Flower_Magenta=O, Wood_Dark="Wood_Teak", Metal_Green=O)
    VY = .6; Zv = 2.98; sl, sr = .155, .185                                     # valley line, height of the roof underside there, slopes left and right
    top = lambda y: Zv + (y - VY) * sl if y > VY else Zv + (VY - y) * sr
    C = 2.42                                                                    # head of the ordinary walls, clerestory above
    P = [(3.6, -8.3), (3.6, -2.2), (1.6, -2.2), (1.6, 3.4), (-5.6, 3.4), (-5.6, -8.3)]
    fr = dict(frame="Metal_Dark", glass="Glass_Window", sill=False)
    big = lambda cols: (lambda w, hh, t: h._win(w, hh, t, "Metal_Dark", "Glass_Window", cols, 1, False, .06))
    op = {0: [(2.7, 5.9, .35, C - .02, big(3))],
          2: [(.55, 1.75, .06, C - .02, flat_door(h, O)), (1.75, 2.35, .06, C - .02, big(1)), (3.0, 5.3, .06, C - .02, big(2))],
          3: [(1.3, 2.25, .06, 2.15, flat_door(h, W, False)), (4.0, 5.6, 1.25, C - .02, big(2))],
          4: [(.5, 1.45, .06, 2.15, h.flush("Metal_Grey", T, vent=True)), (2.4, 6.6, .06, C - .02, h.slider(4, "Metal_Dark")), (8.0, 11.2, .06, C - .02, h.slider(3, "Metal_Dark"))],
          5: [(1.1, 2.9, 1.5, C - .02, big(3)), (4.2, 5.2, 1.5, C - .02, big(1)), (6.9, 8.5, 1.5, C - .02, big(2))]}
    h.shell(P, 0, C, W, op, .22, top=True); h.band(P, 0, .10, "Concrete_Smooth", .02)
    h.prism([(3.62, -2.2), (3.62, 3.6), (1.58, 3.6), (1.58, -2.2)], 0, .06, "Concrete_Smooth", bevel=.01); h.prism([(6.9, 3.6), (6.9, 8.6), (-1.2, 8.6), (-1.2, 3.38), (1.6, 3.38)], 0, .03, "Concrete_Smooth"); h.prism([(-5.58, -5.6), (-5.58, 2.6), (-6.95, 2.6), (-6.95, -5.6)], 0, .06, "Concrete_Smooth", bevel=.01)
    # clerestory between the wall head and the sloping roof
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(L / 1.15)); us = sorted({L * k / n for k in range(n + 1)} | ({(VY - a[1]) / (b[1] - a[1]) * L} if abs(b[1] - a[1]) > .1 and min(a[1], b[1]) < VY < max(a[1], b[1]) else set()))
        us = [u for j, u in enumerate(us) if j == 0 or u - us[j - 1] > .15]; f = lambda u: top(a[1] + (b[1] - a[1]) * u / L) - .01
        with h.on(a, b, 0):
            h.box((L, .24, .05), (L / 2, .11, C + .02), "Metal_Dark")
            for u, v in zip(us, us[1:]):
                h.add([(u, .10, C), (v, .10, C), (v, .10, f(v)), (u, .10, f(u))], [(0, 1, 2, 3)], "Glass_Window")
            for u in us: q = min(L - .03, max(.03, u)); h.box((.055, .10, f(q) - C), (q, .10, (f(q) + C) / 2), "Metal_Dark", faces="XxyY")
    # roof: two slabs, beams, fascia, membrane, gravel, valley with a spout and a chain
    X0, X1, Y0, Y1, th = -7.0, 5.2, -9.1, 9.1, .26; Xc = 6.4                    # the raised left wing reaches further out over the carport
    for y0, y1, x1 in ((Y0, VY, X1), (VY, Y1, Xc)):
        a, b = top(y0), top(y1); V = [(X0, y0, a), (x1, y0, a), (x1, y1, b), (X0, y1, b)]; h.poly(V[::-1], "Wood_Teak"); h.poly([(p[0], p[1], p[2] + th - .05) for p in V], "Roof_Gravel")
        E = [(V[1], V[2]), (V[3], V[0])] + ([(V[0], V[1])] if y0 == Y0 else [(V[2], V[3])])
        for p, q in E: h.sweep([(-.10, 0), (.02, 0), (.02, th), (.05, th), (.05, th + .035), (-.10, th + .035)], [p, q], T)
        if y0 == VY: h.quad((X1, y0, a), (Xc, y0, a), (Xc, y0, a + th + .03), (X1, y0, a + th + .03), T)
        for i in range(7):
            x = X0 + .9 + i * (X1 - X0 - 1.6) / 6; h.beam((x, y0 + (.04 if y0 == Y0 else 0), a - .09), (x, y1 - (.04 if y1 == Y1 else 0), b - .09), .09, .18, T)
    h.box((X1 - X0 + .1, .34, .02), ((X0 + X1) / 2, VY, Zv + th - .02), "Metal_Dark"); h.box((.55, .26, .14), (X1 + .2, VY, Zv + th + .0), "Metal_Dark", bevel=.01)
    for i in range(20): z = Zv + .15 - i * .145; h.tube([(X1 + .38 + .022 * math.cos(q), VY + (.022 * math.sin(q) if i % 2 else 0), z + .06 * math.sin(q) if not i % 2 else z + .06 * math.cos(q) * 0 + .06 * math.sin(q)) for q in np.linspace(0, 6.283, 9)[:-1]], .006, "Metal_Dark", 4, closed=True)
    h.lathe([(.36, 0), (.36, .12), (.30, .13), (.28, .06), (0, .06)], (X1 + .38, VY, 0), "Concrete_Smooth", 20); h.lathe([(0, .10), (.18, .10), (.26, .07)][::-1], (X1 + .38, VY, 0), "Roof_Gravel", 14)
    # stone spine wall and chimney between the living room and the entrance
    def stone(x0, x1, y0, y1, z1, s=.30):
        g = h.r; h.box((x1 - x0 - .08, y1 - y0 - .08, z1), ((x0 + x1) / 2, (y0 + y1) / 2, z1 / 2), K)
        for face, L, at_ in (("f", y1 - y0, lambda u, d: (x1 + d, y0 + u)), ("b", y1 - y0, lambda u, d: (x0 - d, y1 - u)), ("r", x1 - x0, lambda u, d: (x0 + u, y0 - d)), ("l", x1 - x0, lambda u, d: (x1 - u, y1 + d))):
            yaw = dict(f=0, b=180, r=-90, l=90)[face]; z = 0
            while z < z1 - .02:
                hh = min(g.uniform(.12, .24), z1 - z); hh = z1 - z if z1 - z - hh < .06 else hh; u = 0
                while u < L - .01:
                    w = min(g.uniform(.25, .62), L - u); w = L - u if L - u - w < .12 else w; d = g.uniform(.0, .045); p = at_(u + w / 2, d / 2 - .05); h.box((.10 + d, w - .012, hh - .012), (*p, z + hh / 2), K, bevel=.014, yaw=yaw); u += w
                z += hh
    stone(1.4, 5.0, -2.55, -2.05, 2.86); stone(-1.6, -.2, -3.6, -2.7, 5.15); h.box((1.56, 1.06, .10), (-.9, -3.15, 5.2), "Concrete_Smooth", bevel=.015); [h.cyl(.13, .25, (-.9 + s * .3, -3.15, 5.24), "Metal_Dark", 14) for s in (-1, 1)]
    # breeze block screens: entrance court and carport side
    with h.on((3.55, .95), (3.55, 3.3), .06): h.breeze(2.35, 2.40, T, .335, .11, "ring")
    with h.at((3.55, 3.36, 0)): h.box((.16, .14, top(3.36) - .2), (0, 0, (top(3.36) - .2) / 2), T, bevel=.006)
    with h.on((4.6, 8.42), (-1.0, 8.42), .10): h.breeze(5.6, 2.15, T, .43, .12, "star")
    h.box((5.8, .30, .12), (1.8, 8.42, .06), "Concrete_Smooth", bevel=.01); h.box((5.75, .2, .06), (1.8, 8.42, 2.29), "Concrete_Smooth", bevel=.01)
    # carport: steel posts, storage wall, lamp, bikes, bins
    for x, y in ((5.6, 8.42), (5.6, 3.9), (1.9, 8.42 - .28)): z = top(y); h.cyl(.045, z - .15, (x, y, .0), "Metal_Dark", 14); h.box((.2, .2, .02), (x, y, .04), "Metal_Dark"); h.box((.18, .18, .02), (x, y, z - .19), "Metal_Dark")
    S = [(-1.2, 3.4), (-1.2, 8.3), (-5.0, 8.3), (-5.0, 3.4)]; h.shell(S, 0, C + .2, W, {0: [(.55, 2.75, .05, 2.2, bifold(h, "Wood_Teak"))], 1: [(1.2, 2.6, 1.6, 2.2, big(2))], 2: [(1.6, 2.5, .05, 2.1, h.flush("Metal_Grey", T))]}, .18, skip=(3,)); h.quad((-1.2, 3.4, C + .2), (-1.2, 8.3, C + .2), (-5, 8.3, C + .2), (-5, 3.4, C + .2), "Roof_Gravel")
    with h.on(S[0], S[1], 0):
        for i in range(24): h.box((.06, .03, C + .1 - .1), (2.95 + i * .078, -.015, (C + .1) / 2 + .04), "Wood_Teak", faces="Xxy")
        h.lantern(3.9, 1.95, kind="globe"); h.hose(4.6, .8, O)
    h.box((1.25, .10, .06), (2.6, 6.1, top(6.1) - .22), "Metal_Dark"); h.box((1.2, .07, .03), (2.6, 6.1, top(6.1) - .26), "Lamp_Warm"); h.light("point", (2.6, 6.1, top(6.1) - .5), 520, "ffe2b8", 7)
    h.bin(.2, 7.85, -90, "Metal_Dark"); h.bin(-.55, 7.85, -90, O); bicycle(h, 1.0, 3.72, 0, .03, O)
    # entrance: globe lamps, number, planter, bench, mat
    with h.on(P[2], P[3], 0):
        h.box((.12, .05, .9), (.28, -.02, 1.85), "Metal_Dark") if False else None
        for i, (u, z) in enumerate(((2.68, 1.62), (2.68, 1.95), (2.68, 2.28))): h.tube([(u, 0, z), (u, -.10, z)], .010, "Metal_Dark", 6); h.lathe([(0, -.085), (.05, -.07), (.085, 0), (.05, .07), (0, .085)], (u, -.18, z), "Lamp_Warm", 14)
    h.light("point", (2.4, .5, 2.05), 560, "ffc98a", 7)
    with h.on((5.0, -2.55), (5.0, -2.05), 0): h.box((.42, .02, .9), (.25, -.065, 1.65), "Metal_Dark"); [h.text(c, .17, (.25, -.08, 1.87 - i * .27), T, .02, -90) for i, c in enumerate("530")]
    h.box((1.0, .55, .016), (2.4, .95 - 2.0, .068), "Metal_Dark"); h.bench(2.05, 2.35, 0, 1.4, "Wood_Teak", back=False, z=.06); h.pot(3.1, -1.75, .2, .42, "Concrete_Smooth", "snake", .06)
    # long planter under the living room window
    with h.on(P[0], P[1], 0):
        stone_y = -.72
        h.box((5.4, .12, .42), (2.75, -.72, .21), K, bevel=.02); h.box((.12, .72, .42), (.08, -.36, .21), K, bevel=.02); h.box((.12, .72, .42), (5.42, -.36, .21), K, bevel=.02); h.box((5.3, .6, .02), (2.75, -.36, .36), "Roof_Gravel")
        for i in range(5): h.leaves([(.5 + i * 1.1, -.36, .55), (.65 + i * 1.1, -.4, .5)], 120, .09, .24, flowers=(O,), share=.12)
        for u in (1.0, 3.25, 5.0): [h.frond((u, -.36, .4), q * 2.4 + u, h.r.uniform(.7, 1.0), .8, 1.2, 10) for q in range(7)]
        h.box((.25, .06, .25), (.8, -.02, 1.55), "Metal_Dark") if False else None
    # sides and back: meter, AC, pipes, terrace, sun shade slats, tank
    with h.on(P[4], P[5], 0):
        for i in range(17): h.box((.045, 1.25, .10), (2.2 + i * .285, -.68, 2.62), T)
        for u in (2.1, 6.9): h.box((.06, .06, 2.55), (u, -1.28, 1.33), "Metal_Dark"); h.box((.05, 1.3, .1), (u, -.66, 2.52), "Metal_Dark")
        h.box((4.9, .05, .1), (4.5, -1.28, 2.52), "Metal_Dark"); h.lantern(7.3, 1.9, kind="globe", real=420); h.meter(1.9, 1.35, 2.4); h.box((1.0, .95, .08), (11.3, -.75, .04), "Concrete_Smooth") if False else None
        h.pot(7.55, -.4, .24, .45, "Concrete_Smooth", "palm", .06); h.pot(11.45, -.35, .2, .4, "Concrete_Smooth", "agave", .0)
    h.chair(-6.3, .3 - 2.6, 180, "Wood_Teak", .06); h.chair(-6.3, .3 - 1.4, 172, "Wood_Teak", .06); h.cyl(.22, .4, (-6.35, .3 - 3.4, .06), "Concrete_Smooth", 14)
    with h.on(P[5], P[0], 0): h.box((1.0, .95, .08), (6.1, -.1 - .55, .04), "Concrete_Smooth"); h.prop("ac_unit", (6.1, -.66, .08), -90); h.tube([(5.8, -.2, .3), (5.8, -.05, .45), (5.8, -.05, 2.4)], .028, T, 8); h.tank(3.5, -.28, .17, .95, T); h.dryer(9.0, .5); h.hose(.6, .7, O)
    for x, y in ((-4.4, -5.5), (-3.0, 3.5)): h.pipevent(x, y, top(y) + th - .06, .38, .05)
    h.box((1.0, 1.0, .5), (-2.8, -6.2, top(-6.2) + th + .2), "Metal_Grey", bevel=.03); h.box((.7, .7, .04), (-2.8, -6.2, top(-6.2) + th + .47), "Metal_Dark"); h.turbine(-5.4, 5.2, top(5.2) + th, mat="Metal_Grey"); h.dish(-6.2, 7.6, top(7.6) + th + .22, 190)
    for i in range(4):                                                         # stepping slabs to the street
        h.box((.72, 1.5, .05), (4.35 + i * .86, -.35, .025), "Concrete_Smooth", bevel=.012)
    for x, y, r, q, fl in ((5.9, -8.6, .45, .8, ()), (5.7, 1.75, .40, .6, (O,)), (5.6, 2.7, .42, .66, ()), (1.6, -8.75, .42, .7, ()), (-1.0, -8.75, .4, .6, (O,)), (-6.1, -7.9, .48, .9, ()), (-6.05, 3.3, .42, .7, ()), (-3.5, 8.65, .42, .75, ())): h.shrub(x, y, r, q, flowers=fl)
    h.point("door", 2.3, .95 - 2.0, .06, 0); h.point("car_in", 3.4, 6.2, .03, 0); h.point("seat_1", 2.1, 2.35, .06, 0); h.point("back", -6.3, -.6, .06, 180)
    h.finish(person=[(5.4, -1.2)])


def flat_door(h, mat, bars=True):
    """Flush mid-century door with three square lights."""
    def f(w, hh, t):
        y = .12; h.box((.05, .1, hh), (.025, y, hh / 2), "Metal_Dark"); h.box((.05, .1, hh), (w - .025, y, hh / 2), "Metal_Dark"); h.box((w - .1, .1, .05), (w / 2, y, hh - .025), "Metal_Dark"); h.box((w - .11, .045, hh - .07), (w / 2, y + .01, (hh - .07) / 2 + .01), mat, bevel=.004)
        if bars:
            for i in range(3): z = hh * (.80 - i * .21); h.box((.34, .02, .34), (w * .40, y - .018, z), mat, bevel=.008); h.quad((w * .40 - .13, y - .031, z - .13), (w * .40 + .13, y - .031, z - .13), (w * .40 + .13, y - .031, z + .13), (w * .40 - .13, y - .031, z + .13), "Glass_Window")
            h.tube([(w - .16, y - .02, .85), (w - .16, y - .08, .87), (w - .16, y - .08, 1.53), (w - .16, y - .02, 1.55)], .014, "Metal_Dark", 8); h.lathe([(.05, 0), (.05, .008), (0, .012)], (0, 0, 0), "Metal_Dark", 6) if False else None; h.box((.24, .012, .05), (w * .42, y - .018, .62), "Metal_Dark", bevel=.003)
        else: h.cyl(.026, .05, (w - .14, y - .04, 1.0), "Metal_Grey", 10, axis="y")
    return f


def bifold(h, mat, n=4):
    def f(w, hh, t):
        for i in range(n):
            q = w / n; h.box((q - .012, .035, hh - .02), (q * (i + .5), .08, hh / 2), mat, bevel=.004)
            for z0, z1 in ((.12, hh * .48), (hh * .52, hh - .12)): [h.add([(q * i + .07, .05, z0 + k * .07), (q * (i + 1) - .07, .05, z0 + k * .07), (q * (i + 1) - .07, .062, z0 + k * .07 + .07), (q * i + .07, .062, z0 + k * .07 + .07)], [(0, 1, 2, 3)], mat) for k in range(int((z1 - z0) / .07))]
        h.box((.025, .03, .2), (w / 2 + .05, .05, 1.0), "Metal_Dark")
    return f


def bicycle(h, x, y, yaw, z, mat):
    """Beach cruiser on its stand."""
    with h.at((x, y, z), yaw, 0, 6):
        for cx in (-.52, .54):
            h.tube([(cx + .33 * math.cos(a), 0, .34 + .33 * math.sin(a)) for a in np.linspace(0, 6.283, 25)[:-1]], .021, "Metal_Dark", 6, closed=True); h.cyl(.03, .08, (cx, 0, .34), "Metal_Grey", 8, axis="y"); [h.tube([(cx, 0, .34), (cx + .32 * math.cos(a), 0, .34 + .32 * math.sin(a))], .0035, "Metal_Grey", 3) for a in np.linspace(0, 6.283, 13)[:-1]]
            h.sweep([(-.03, 0), (.03, 0), (.03, .006), (-.03, .006)], [(cx + .375 * math.cos(a), 0, .34 + .375 * math.sin(a)) for a in np.linspace(.2, 2.6, 9)], mat, up=(0, 1, 0)) if False else h.tube([(cx + .37 * math.cos(a), 0, .34 + .37 * math.sin(a)) for a in np.linspace(.2, 2.6, 9)], .016, mat, 5)
        for q in ([(-.05, 0, .33), (-.18, 0, .80)], [(-.05, 0, .33), (.10, 0, .48), (.36, 0, .72)], [(-.15, 0, .70), (.05, 0, .82), (.36, 0, .80)], [(-.52, .05, .34), (-.05, .03, .33)], [(-.52, -.05, .34), (-.05, -.03, .33)], [(-.52, .05, .34), (-.16, .02, .70)], [(-.52, -.05, .34), (-.16, -.02, .70)], [(.54, .06, .34), (.42, .05, .66), (.33, 0, .92)], [(.54, -.06, .34), (.42, -.05, .66), (.33, 0, .92)]): h.tube(q, .016, mat, 6)
        h.tube([(-.18, 0, .8), (-.20, 0, .92)], .012, "Metal_Grey", 6); h.box((.26, .2, .07), (-.22, 0, .96), "Metal_Dark", bevel=.03); h.tube([(.02, .34, .98), (.14, .30, 1.04), (.30, .10, 1.03), (.31, 0, .98), (.30, -.10, 1.03), (.14, -.30, 1.04), (.02, -.34, .98)], .012, "Metal_Grey", 6); [h.tube([(.02, s * .34, .98), (.13, s * .305, 1.035)], .018, "Metal_Dark", 6) for s in (-1, 1)]; h.cyl(.085, .02, (-.05, -.05, .33), "Metal_Grey", 12, axis="y"); h.tube([(-.1, .03, .33), (-.16, .2, .02)], .008, "Metal_Dark", 5)
