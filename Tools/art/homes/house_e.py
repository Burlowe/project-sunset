"""House E: the player's home. Spanish revival: two-storey bay with a big arched window and wooden balcony, arcaded loggia with a shed tile roof, garage with plank doors, tiled front court behind a low wall, outside stair at the side, bougainvillea."""
from common import *

ST, TR = "StuccoOld_Cream", "Wood_Dark"


def grille(h, w, hh, out=.16, z0=-.06, belly=True, mat="Metal_Dark", gap=.13):
    """Wrought iron window cage in opening coordinates."""
    n = max(3, round(w / gap)); q = out + (.10 if belly else 0); z1 = hh + .05
    for z in (z0, z1): h.box((w + .16, .022, .03), (w / 2, -out, z), mat); [h.box((.022, out, .022), (x, -out / 2, z), mat) for x in (-.07, w + .07)]
    h.box((w + .14, .018, .022), (w / 2, -out, hh * .52), mat); h.box((w + .14, .018, .022), (w / 2, -out, hh * .45), mat)
    for i in range(n + 1):
        x = -.07 + (w + .14) * i / n; h.tube([(x, -out, z0), (x, -q, z0 + .10), (x, -q, z0 + .28), (x, -out, z0 + .48), (x, -out, z1)] if belly else [(x, -out, z0), (x, -out, z1)], .0075, mat, 5)
        if i < n: c = x + (w + .14) / n / 2; h.tube([(c + .042 * math.cos(a), -out, hh * .485 + .034 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]], .005, mat, 4, closed=True)


def iron_rail(h, L, H=.95, mat="Metal_Dark", gap=.115):
    """Iron balcony railing with scrolls along x of a wall frame at y = 0."""
    h.box((L, .045, .022), (L / 2, 0, H), mat, bevel=.004); h.box((L, .02, .02), (L / 2, 0, .08), mat); h.box((L, .02, .02), (L / 2, 0, H - .14), mat); n = max(1, round(L / gap))
    for i in range(n + 1):
        x = L * i / n; h.box((.013, .013, H - .08), (x, 0, H / 2 + .04), mat, faces="XxYy")
        if i < n: h.tube([(x + L / n / 2 + .04 * math.cos(a), 0, H - .07 + .04 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]], .005, mat, 4, closed=True)
        if i % 2 == 0 and i < n: h.lathe([(0, -.05), (.018, -.02), (.018, .02), (0, .05)], (x, 0, H * .5), mat, 6)


def tile_strip(h, a, b, z, height, out=.012, mat="Tiles_Luna"):
    with h.on(a, b, z): L = math.hypot(b[0] - a[0], b[1] - a[1]); h.quad((0, -out, 0), (L, -out, 0), (L, -out, height), (0, -out, height), mat); h.quad((0, -out, height), (L, -out, height), (L, 0, height), (0, 0, height), mat)


def arch_win(h, rise, cols=3, frame="Wood_Dark", glass="Glass_Window", rows=3, grill=None):
    """Arched wooden window; use as then= of Home.arch."""
    def f(w, hh, t):
        y = min(t * .55, .16); c = w / 2; rr = (c * c + rise * rise) / (2 * rise); top = lambda x: hh - rr + math.sqrt(max(0, rr * rr - (x - c)**2)); fw = .07
        A = [(x, top(x)) for x in np.linspace(0, w, 17)] if rise < c * .98 else [(c - c * math.cos(q), hh - rise + rise * math.sin(q)) for q in np.linspace(0, math.pi, 17)]
        h.poly([(w, y, 0), (w, y, A[-1][1])] + [(x, y, z) for x, z in A[::-1][1:]] + [(0, y, 0)] if False else [(0, y, 0), (w, y, 0)] + [(x, y, z) for x, z in A[::-1]], glass)
        P = [(0, 0)] + A + [(w, 0)]
        for (x0, z0), (x1, z1) in zip(P, P[1:]):
            d = math.hypot(x1 - x0, z1 - z0)
            if d < 1e-4: continue
            nx, nz = (z1 - z0) / d * fw, -(x1 - x0) / d * fw; h.add([(x0, y - .035, z0), (x1, y - .035, z1), (x1 + nx, y - .035, z1 + nz), (x0 + nx, y - .035, z0 + nz), (x0 + nx, y, z0 + nz), (x1 + nx, y, z1 + nz)], [(1, 0, 3, 2), (2, 3, 4, 5)], frame)
        h.box((w, .06, fw), (c, y - .01, fw / 2), frame); h.box((w, .06, .06), (c, y - .01, hh - rise), frame)
        for i in range(1, cols): x = w * i / cols; q = top(x) if rise < c * .98 else hh - rise + math.sqrt(max(0, c * c - (x - c)**2)); h.box((.05 if cols < 4 else .035, .05, q), (x, y - .01, q / 2), frame)
        for i in range(1, rows): h.box((w, .04, .025), (c, y - .008, (hh - rise) * i / rows), frame)
        h.box((w + .2, .22, .06), (c, -.02, -.03), "Clay_A", bevel=.012)
        if grill: grill()
    return f


def house_e():
    h = Home("house_e"); h.alias.update(Trim_White=ST, Trim_Aluminium="Metal_Dark", Metal_White="Metal_Grey"); F = .15; U = 3.15; Z = 5.95; tn = .32
    S = dict(frame=TR, smat="Clay_A"); r_ = h.r
    M = [(4.5, -7.45), (4.5, -3.55), (2.4, -3.55), (2.4, 1.7), (-5.9, 1.7), (-5.9, -7.45)]            # two-storey part
    iron = lambda cols=2, **k: (lambda w, q, t: (h.sash(cols, 2, units=1 if w < 1.4 else 2, **S)(w, q, t), grille(h, w, q)))
    pl = lambda w=.42: dict(shutters="Paint_Teal", skind="boards", sw=w)
    lo = {0: [(.75, 3.15, .55, 2.85, h.arch(1.2, ST, then=arch_win(h, 1.2, 4, TR, rows=3)))], 1: [],
          2: [(2.05, 3.25, F, 2.65, h.arch(.6, ST, then=h.plank_door(TR, "Metal_Dark", rise=.6), trim="Clay_B", tw=.09, tout=.02)), (.45, 1.35, .95, 2.2, iron()), (3.95, 4.85, .95, 2.2, iron())],
          3: [(5.6, 6.9, .95, 2.2, iron())],
          4: [(.5, 1.4, F, 2.25, h.flush(TR, TR, glass=.7)), (2.3, 3.9, 1.05, 2.2, iron()), (5.4, 7.8, F, 2.5, h.arch(.35, ST, seg=10, then=lambda w, q, t: h.slider_french(TR, case=False)(w, q - .35, t) or h.quad((0, .14, q - .37), (w, .14, q - .37), (w, .14, q), (0, .14, q), "Glass_Window")))],
          5: [(1.2, 2.2, .95, 2.2, iron()), (4.6, 5.2, 1.4, 2.2, h.sash(1, 2, units=1, **S)), (7.3, 8.9, .95, 2.2, iron())]}
    hi = {0: [(1.25, 2.65, .02, 2.25, h.arch(.7, ST, then=lambda w, q, t: (h.slider_french(TR, case=False)(w, q - .7, t), arch_win(h, .7, 2, TR, rows=1)(w, q, t) if False else half_moon(h, w, q, .7, t)), trim="Clay_B", tw=.08, tout=.02))],
          2: [(.6, 1.5, .85, 2.15, h.sash(2, 2, units=1, **pl(.36), **S)), (2.2, 3.1, .85, 2.15, h.arch(.45, ST, then=arch_win(h, .45, 2, TR, rows=2))), (3.8, 4.7, .85, 2.15, h.sash(2, 2, units=1, **pl(.36), **S))],
          3: [(1.4, 2.5, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S)), (5.0, 6.1, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S))],
          4: [(1.2, 2.3, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S)), (4.3, 4.9, 1.3, 2.15, h.sash(1, 2, units=1, **S)), (6.6, 7.7, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S))],
          5: [(1.6, 2.7, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S)), (4.6, 5.2, 1.3, 2.15, h.sash(1, 2, units=1, ac=True, **S)), (7.4, 8.5, .85, 2.15, h.sash(2, 2, units=1, **pl(), **S))]}
    h.shell(M, 0, U, ST, lo, .28); h.shell(M, U, Z + .02, ST, hi, .28); h.band(M, 0, .22, "Clay_B", .025); h.band(M, U - .06, .07, ST, .03)
    # roofs: hip with the front bay, loggia shed, garage gable
    CL = ("Clay_A", "Clay_B"); h.roofs([dict(x0=-6.45, x1=2.95, y0=-8.0, y1=2.25, z=Z, tan=tn), dict(x0=-2.5, x1=5.0, y0=-8.0, y1=-3.0, z=Z, tan=tn, axis="x", ends="hg")], "barrel", CL, soffit=ST, fascia=TR, fh=.12, gutters="b", gmat="Metal_Dark")
    for i, (a, b) in enumerate(zip(M, M[1:] + M[:1])):                          # rafter tails under the eaves
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        with h.on(a, b, Z - .10): [h.box((.09, .44, .11), (.25 + (L - .5) * k / max(1, round(L / .62)), -.22, -.06), TR, bevel=.012) for k in range(max(1, round(L / .62)) + 1)]
    h.gable(M[0], M[1], Z, 2.45 * tn, ST)
    with h.on(M[0], M[1], 0):
        for dx, dz in ((-.17, 0), (.17, 0), (0, .2)): h.cyl(.085, .10, (1.95 + dx, -.03, Z + .24 + dz), "Clay_B", 12, axis="y"); h.cyl(.062, .102, (1.95 + dx, -.032, Z + .24 + dz), "Metal_Dark", 12, axis="y")
    # loggia with three arches
    A = (4.6, -3.53); B = (4.6, 2.0); X = 4.6; L = B[1] - A[1]; w = 1.42; g = (L - 3 * w) / 4; ar = [(g + i * (w + g), g + i * (w + g) + w, .0 if i != 7 else .55, 2.62, h.arch(w / 2, ST, trim="Clay_B", tw=.09, tout=.018)) for i in range(3)]
    h.wall(A, B, 0, 3.0, .34, ST, ar); h.wall((X, 2.0), (2.4, 2.0), 0, 3.0, .3, ST, [(.55, 1.75, 0, 2.55, h.arch(.6, ST))]); h.band([A, B], 2.88, .10, "Clay_B", .03, closed=False)
    h.roof(2.3, 5.05, -3.50, 2.28, 0, 0) if False else h.roofs([dict(x0=2.4, x1=5.0, y0=-3.55, y1=2.25, z=3.02, tan=.30, shed="f")], "barrel", CL, soffit=TR, fascia=TR, fh=.10, flat=False)
    h.gable_shed = None; h.add([(2.4, 2.0, 2.95), (4.6, 2.0, 2.95), (4.6, 2.0, 3.10), (2.4, 2.0, 3.78)], [(1, 0, 3, 2)], ST)
    for i in range(9): y = -3.3 + i * .66; h.beam((2.4, y, 3.02 + 2.6 * .30 - .14), (4.95, y, 3.02 + .05 * .3 - .14), .09, .13, TR)
    h.prism([(5.0, -3.55), (5.0, 2.05), (2.4, 2.05), (2.4, -3.55)], 0, F, "Tiles_Luna", bevel=.01); h.box((.35, 5.6, .06), (5.1, -.75, .03), "Clay_B", bevel=.01) if False else None
    for y in (-2.2, .6): h.lathe([(0, -.22), (.05, -.21), (.10, -.12), (.105, .08), (.07, .16)], (3.6, y, 2.52), "Lamp_Warm", 8); h.lathe([(.115, .08), (.12, .10), (.03, .22), (0, .24)], (3.6, y, 2.52), "Metal_Dark", 8); [h.tube([(3.6 + .108 * math.cos(q), y + .108 * math.sin(q), 2.40), (3.6 + .11 * math.cos(q), y + .11 * math.sin(q), 2.62)], .006, "Metal_Dark", 4) for q in np.linspace(0, 6.283, 9)[:-1]]; h.tube([(3.6, y, 2.74), (3.6, y, 3.36)], .008, "Metal_Dark", 4)
    h.light("point", (3.6, -.8, 2.35), 650, "ffc07a", 7)
    with h.on(M[2], M[3], 0): h.lantern(1.75, 1.95, 1.05); h.lantern(3.58, 1.95, 1.05); h.box((.42, .02, .30), (1.72, -.012, 1.42), "Tiles_Luna", bevel=.004); h.number("29", 1.72, 1.36, .15); h.box((.30, .10, .22), (3.62, -.05, 1.35), "Metal_Dark", bevel=.02); h.box((.95, .6, .016), (2.65, -.5, F + .008), "Wood_Dark")
    h.bench(2.82, .85 + .35, 0, 1.0, TR, z=F); h.pot(2.85, -3.1, .24, .42, "Clay_A", "palm", F); h.pot(4.25, 1.65, .2, .36, "Clay_A", "agave", F); h.pot(2.8, .35 - .35, .15, .26, "Clay_A", "bush", F, .8)
    # wooden balcony on the bay
    with h.on(M[0], M[1], U):
        a, b, d = .55, 3.35, 1.05
        for u in np.linspace(a + .1, b - .1, 5): h.box((.13, d + .1, .16), (u, -d / 2 - .05, -.14), TR, bevel=.02); h.beam((u, -.02, -.62), (u, -d * .62, -.20), .10, .10, TR) if u in (a + .1, b - .1) else None
        for i in range(8): h.plank((a, -.07 - i * .137, .0), (b, -.07 - i * .137, .0), .13, .045, TR)
        for u in (a + .06, b - .06): h.box((.10, .10, 2.22), (u, -d + .05, 1.11), TR, bevel=.012); h.box((.12, d, .11), (u, -d / 2, 2.27), TR, bevel=.01)
        h.box((b - a + .2, .12, .13), ((a + b) / 2, -d + .05, 2.34), TR, bevel=.01)
        with h.at((a + .11, -d + .05, .02)): iron_rail(h, b - a - .22)
        for u, s in ((a + .06, 1), (b - .06, -1)):
            with h.at((u, (0 if s > 0 else -d + .1), .02), -90 if s > 0 else 90): iron_rail(h, d - .1)
        V = [(a - .18, -d - .2, 2.42), (b + .18, -d - .2, 2.42), (b + .18, 0, 2.42 + .36), (a - .18, 0, 2.42 + .36)]; h.cover(V, "barrel", CL); h.poly([(p[0], p[1], p[2] - .02) for p in V][::-1], TR)
        h.pot(a + .35, -.55, .15, .26, "Clay_A", "bush", .0, .9); h.pot(b - .35, -.55, .15, .26, "Clay_A", "snake", .0, .9); h.lantern(b - .62, 1.75, .8, real=300)
        for u in (a + .5, b - .9): h.flowerbox(u + .2, -d - .0, .62, TR, z=.62) if False else None
    # garage
    G = [(4.4, 3.35), (4.4, 7.55), (-5.2, 7.55), (-5.2, 1.7), (-.6, 1.7), (-.6, 3.35)]; G = [(4.4, 2.05), (4.4, 7.6), (-5.0, 7.6), (-5.0, 1.7)]
    h.shell(G, 0, 2.95, ST, {0: [(2.2, 5.1, .04, 2.42, h.arch(.42, ST, seg=12, trim="Clay_B", tw=.09, tout=.02, then=h.garage(TR, 1, 4, False, TR, 0, planks=True) if False else lambda w, q, t: garage_planks(h, w, q, t)))], 1: [(2.2, 3.1, 1.2, 2.1, iron()), (6.2, 7.1, 1.2, 2.1, iron())], 2: [(1.0, 1.9, .05, 2.1, h.flush(TR, TR))]}, .24, skip=(3,)); h.band(G[:4], 0, .22, "Clay_B", .025, closed=False)
    h.roofs([dict(x0=-5.55, x1=4.95, y0=1.72, y1=8.1, z=3.0, tan=.34, axis="x", ends="gg", go=.57)], "barrel", CL, soffit=ST, fascia=TR, fh=.12, gutters="l", gmat="Metal_Dark"); h.gable((4.4, 2.2), (4.4, 7.62), 2.94, 2.71 * .34 + .02, ST); h.gable((-5.0, 7.62), (-5.0, 2.2), 2.94, 2.71 * .34 + .02, ST)
    with h.on((4.4, 2.05), (4.4, 7.6), 0):
        h.lantern(1.72, 2.0, 1.1, real=420); h.lantern(5.32, 2.0, .9) if False else None; q = 2.86; [h.box((.09, .5, .11), (.5 + k * .62, -.2, 2.86), TR, bevel=.012) for k in range(0)]
        for i in range(3):
            for j in range(3 - i): h.cyl(.075, .10, (q - .17 + j * .17 + i * .085, -.03, 3.18 + i * .15), "Clay_B", 12, axis="y"); h.cyl(.055, .102, (q - .17 + j * .17 + i * .085, -.032, 3.18 + i * .15), "Metal_Dark", 12, axis="y")
        h.box((3.2, .9, .04), (3.65, -.5, .02), "Concrete_Smooth", bevel=.01); h.pot(1.15, -.5, .24, .42, "Clay_A", "agave")
    # chimney with a small tiled roof
    h.box((.95, .75, 2.1), (-2.0, -7.55, 6.55), ST, bevel=.02); h.box((1.07, .87, .10), (-2.0, -7.55, 7.42), "Clay_B", bevel=.015); [h.box((.10, .10, .3), (-2.0 + a * .38, -7.55 + b * .28, 7.62), ST) for a in (-1, 1) for b in (-1, 1)]; h.box((.7, .5, .3), (-2.0, -7.55, 7.60), "Metal_Dark"); h.roof(-2.7, -1.3, -8.15, -6.95, 7.78, .5, "x", "hh", mats=CL, soffit=TR, fascia=TR, fh=.06)
    # stair on the left of the house up to the upper door, above the garage roof line at the back
    with h.on(M[4], M[5], 0):                                              # back: terrace with pergola
        h.box((6.4, 1.05, .15), (5.4, -.52, .075), "Tiles_Luna", bevel=.01)
        for u in (3.95, 9.0): h.box((.14, .14, 2.72), (u, -1.12, 1.36), TR, bevel=.015); h.beam((u, -.0, 2.80), (u, -1.4, 2.80), .12, .16, TR)
        h.box((5.5, .12, .16), (6.45, -1.12, 2.80), TR, bevel=.012); [h.box((.07, 1.5, .10), (3.95 + i * .505, -.72, 2.93), TR, bevel=.01) for i in range(11)]
        h.climber([(9.05, -1.2, 0), (9.0, -1.2, 1.4), (8.9, -1.15, 2.7), (8.0, -.9, 3.02), (6.6, -.7, 3.02), (5.4, -.6, 3.02)], 1500, .085, .34, share=.4); h.lantern(5.0, 2.0, .9, real=380); h.meter(1.95, 1.45, 2.9, "Metal_Grey"); h.bin(.05 + .5, -.75, -90, "Metal_Dark") if False else None
        h.pot(8.4, -.3, .2, .36, "Clay_A", "bush", .15)
    h.prop("bbq", (-6.55, -5.6, .15), 180); h.chair(-6.5, -2.6, 180, TR, .15); h.chair(-6.5, -3.7, 170, TR, .15); h.bin(-5.45, 6.9, 180, "Metal_Dark"); h.bin(-5.45, 6.15, 180, "Paint_Teal")
    with h.on(M[5], M[0], 0): h.hose(3.6, .75, "Paint_Teal"); h.spout(.12, Z - .02, .45, mat="Metal_Dark"); h.box((1.0, .95, .08), (6.1, -.0 - .56, .04), "Concrete_Smooth"); h.prop("ac_unit", (6.1, -.60, .08), -90); h.tube([(5.8, -.2, .3), (5.8, -.05, .45), (5.8, -.05, 2.9)], .028, "Metal_Dark", 8); h.climber([(9.6, -.08, 0), (9.75, -.1, 1.3), (9.6, -.1, 2.6), (9.85, -.12, 3.6), (9.4, -.12, 4.6)], 900, .08, .33, share=.5)
    # bougainvillea over the loggia corner and up the bay
    h.climber([(5.05, -3.3, 0), (4.98, -3.34, 1.2), (5.0, -3.3, 2.4), (5.05, -3.0, 3.05), (5.0, -2.2, 3.2), (4.95, -1.2, 3.25), (4.9, -.3, 3.2)], 1900, .085, .36, share=.5)
    # front court: low wall with coping and tiles, gateway with an arch, path, pots, bench
    x = 7.35; gy0, gy1 = -1.55, .05
    for a, b in (((x, -7.55), (x, gy0 - .40)), ((x, gy1 + .40), (x, 2.35))):
        L = b[1] - a[1]; h.box((.24, L, .92), (x - .12, (a[1] + b[1]) / 2, .46), ST); h.box((.36, L, .07), (x - .12, (a[1] + b[1]) / 2, .955), "Clay_B", bevel=.02); tile_strip(h, (x, a[1]), (x, b[1]), .62, .20)
        n = int(L / 1.6); [h.box((.38, .38, 1.12), (x - .12, a[1] + L * i / max(1, n), .56), ST, bevel=.01) or h.lathe([(.12, 1.12), (.15, 1.16), (.10, 1.20), (.13, 1.28), (.10, 1.36), (0, 1.40)], (x - .12, a[1] + L * i / max(1, n), 0), "Clay_A", 12) for i in range(0, max(1, n) + 1, max(1, n)) if not (abs(a[1] + L * i / max(1, n) - gy0) < .5 or abs(a[1] + L * i / max(1, n) - gy1) < .5)]
    h.wall((x + .03, gy0 - .42), (x + .03, gy1 + .42), 0, 2.85, .34, ST, [(.42, .42 + gy1 - gy0, 0, 2.42, h.arch((gy1 - gy0) / 2, ST, trim="Clay_B", tw=.09, tout=.02))]); h.roof(x - .52, x + .24, gy0 - .60, gy1 + .60, 2.90, .55, "y", "gg", go=.20, mats=CL, soffit=TR, fascia=TR, fh=.05); h.gable((x + .03, gy1 + .42), (x - .31, gy1 + .42), 2.84, .1, ST) if False else None
    with h.on((x + .03, gy0 - .42), (x + .03, gy1 + .42), 0): h.lantern(.21, 1.9, .85); h.lantern(2.23, 1.9, .85)
    for i in range(3): h.box((.24, 1.0, .9), (0, 0, 0), ST) if False else None
    h.box((3.15, .22, .92), (5.75, -7.48, .46), ST); h.box((3.15, .34, .07), (5.75, -7.48, .955), "Clay_B", bevel=.02)
    h.prism([(7.1, gy0 + .1), (7.1, gy1 - .1), (5.0, gy1 - .1), (5.0, gy0 + .1)], 0, .06, "Tiles_Luna", bevel=.01)
    h.pavers(5.02, 7.1, -7.36, gy0 + .1, .035, .34, CL, base="Concrete_Smooth", skip=lambda a, b: math.hypot(a - 5.95, b + 5.5) < .5); h.pavers(5.02, 7.1, gy1 - .1, 2.3, .035, .34, CL, base="Concrete_Smooth")
    # wall fountain in the court under the big window: small tiled basin
    h.lathe([(.62, 0), (.66, .34), (.72, .38), (.72, .44), (.58, .44), (.56, .30), (0, .28)], (5.95, -5.5, 0), "Clay_B", 8); h.lathe([(.12, .28), (.08, .7), (.12, .82), (.34, .92), (.36, .97), (.10, .93), (.06, 1.15), (.10, 1.2), (0, 1.32)], (5.95, -5.5, 0), ST, 16); h.lathe([(0, .385), (.575, .385)][::-1], (5.95, -5.5, 0), "Water_Pool", 8)
    for px, py, rr, kd in ((5.45, -3.95, .26, "agave"), (6.75, -6.95, .28, "palm"), (6.7, -2.15, .22, "bush"), (6.75, .62, .24, "agave"), (6.6, 1.75, .28, "palm"), (5.35, -6.95, .2, "bush")): h.pot(px, py, rr, rr * 1.7, "Clay_A", kd)
    for sx, sy, r, q, fl in ((-6.45, .9, .42, .7, ()), (-3.4, 7.98, .42, .7, ()), (.6, -7.85, .4, .7, ()), (-5.4, -7.85, .45, .85, ("Flower_Magenta",)), (6.55, -4.0, .40, .55, ("Flower_Magenta",))): h.shrub(sx, sy, r, q, flowers=fl)
    Hm = lambda x, y: Z + tn * min(x + 6.45, 2.95 - x, y + 8.0, 2.25 - y)
    for px, py in ((-4.4, -4.0), (-3.6, -.2)): h.pipevent(px, py, Hm(px, py), .45, .05, "Metal_Dark")
    h.dish(-5.4, -6.6, Hm(-5.4, -6.6) + .3, 200, mat="Metal_Grey"); h.pipevent(-2.0, 5.6, 3.0 + .34 * 2.4, .45, .05, "Metal_Dark")
    h.point("door", 2.95, -.90, F, 0); h.point("gate", 7.9, -.75, 0, 0); h.point("car_in", 4.9, 5.70, .04, 0); h.point("back", -6.6, -.0 + .75, .15, 180); h.point("seat_1", 3.05, 1.2, F, 0); h.point("save", 3.5, -.9, F, 180)
    V = [("front", (17.5, -5.5, 2.3), (0, -.5, 2.9), 26), ("left", (13, 12, 6.5), (0, 0, 2.2), 28), ("close", (9.6, -2.4, 1.7), (2.5, -.2, 2.0), 20), ("back", (-15, -10, 8.5), (0, 0, 2.2), 28), ("court", (6.6, -1.0, 1.7), (4.0, -5.0, 2.4), 17), ("log", (6.4, .9, 1.65), (2.4, -1.6, 1.7), 18)]
    h.finish(views=V, person=[(8.2, .6), (5.9, -2.4)])


def half_moon(h, w, q, rise, t, frame="Wood_Dark"):
    """Fan light above a door."""
    y = min(t * .55, .11); c = w / 2; A = [(c - c * math.cos(a), q - rise + rise * math.sin(a)) for a in np.linspace(0, math.pi, 13)]; h.poly([(x, y, z) for x, z in A[::-1]], "Glass_Window")
    for a in (math.pi / 4, math.pi / 2, 3 * math.pi / 4): h.beam((c, y - .01, q - rise), (c - c * math.cos(a), y - .01, q - rise + rise * math.sin(a)), .02, .04, frame, up=(0, 1, 0))
    h.tube([(c - (c - .03) * math.cos(a), y - .01, q - rise + (rise - .03) * math.sin(a)) for a in np.linspace(0, math.pi, 13)], .03, frame, 6)


def garage_planks(h, w, q, t, mat="Wood_Dark"):
    """Pair of plank garage leaves with iron straps."""
    y = min(t * .6, .16); n = 16
    for i in range(n): a = w * i / n; h.box((w / n - .008, .04, q), (a + w / n / 2, y, q / 2), mat, bevel=.004)
    h.box((.03, .05, q), (w / 2, y - .02, q / 2), mat)
    for k in (0, 1):
        for z in (.35, 1.2, 1.95): h.box((w * .40, .014, .07), (w * (.02 + .20) if k == 0 else w * (.98 - .20), y - .027, z), "Metal_Dark"); [h.box((.03, .02, .03), ((.06 + j * .11) * w if k == 0 else w * (.94 - j * .11), y - .035, z), "Metal_Dark", bevel=.008) for j in range(4)]
        x = w / 2 + (.10 if k else -.10); h.tube([(x + .07 * math.sin(a), y - .05, 1.02 - .07 * math.cos(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .010, "Metal_Dark", 5, closed=True); h.box((.07, .015, .07), (x, y - .03, 1.10), "Metal_Dark", bevel=.005)
    h.box((w, .03, .05), (w / 2, y - .01, .03), "Metal_Dark")
