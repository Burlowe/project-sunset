"""Blender: everything of the town that is built for one place: promenade wall, pier with pavilion, marina docks, boats, water faces, boulders, far shore, bridge.
blender --background --factory-startup --python Tools/world/built.py -- [ids]      -> SourceArt/Models/ground/<id>.glb/.json, previews in SourceArt/Models/_preview.
Pieces that follow the bent plan are modelled in raw grid metres (x north, -y east for Blender) and bent just before the export."""
import math, os, random, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")]
import numpy as np
from mathutils import Vector
from kit import Kit, rounded_rect
import plan
from plan import warp, land, C, STEPS_X, PROM0, OUT, WALL, PLATFORMS, SEA
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; JOBS = {}; job = lambda f: JOBS.setdefault(f.__name__, f) and f
FAST = "NOPREVIEW" in os.environ; sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians


def new(id): return Kit(id, team="world", folder="built", footprint=False)


def bend(k):
    for i, v in enumerate(k.v): a, b = warp(v.x, -v.y); k.v[i] = Vector((a, -b, v.z))
    for n, p in list(k.points.items()): a, b = warp(p[0], -p[1]); k.points[n] = [round(a, 3), round(-b, 3), p[2], p[3]]


def done(k, views=None, bent=False, tris=900000):
    if bent: bend(k)
    vs = views; wp = lambda p: (lambda a: (a[0], -a[1], p[2]))(warp(p[0], p[1]))
    if views and bent: vs = [(n, wp(p), wp(t), l) for n, p, t, l in views]
    r = k.finish(preview=not FAST, views=vs, max_tris=tris); return r


sand_z = lambda x, y: float(land(*[np.array([c]) for c in warp(x, y)])[0][0])


@job
def prom_wall():
    """Low deco wall between promenade and beach: seat height, coping, pillars, openings with a step and a wooden path over the dune."""
    k = new("prom_wall"); y = PROM0 + .21; pr = [(-.17, 0), (.17, 0), (.17, .43), (-.17, .43)]; cp = [(-.24, .43), (.24, .43), (.245, .455), (.235, .50), (.20, .525), (-.20, .525), (-.235, .50), (-.245, .455)]
    gaps = sorted([(x - 1.9, x + 1.9) for x in STEPS_X if x != -5.0] + [(-5 - 5.6, -5 + 5.6)]); x = OUT[0] + .3; runs = []
    for a, b in gaps: runs.append((x, a)); x = b
    runs.append((x, OUT[1] - .3))

    def pillar(x, big=False):
        w = .62 if big else .50; h = 1.05 if big else .78; k.box((w, w, h + .5), (x, -y, h / 2 - .25 + .15), "Stucco_White", bevel=.03); k.box((w + .12, w + .12, .09), (x, -y, h + .15 + .045), "Concrete_White", bevel=.025); k.box((w + .025, w + .025, .10), (x, -y, h * .72 + .15), "Trim_Coral", bevel=.012); k.box((w + .06, w + .06, .16), (x, -y, .22), "Concrete_White", bevel=.02)
        if big: k.lathe([(.0, 0), (.20, 0), (.21, .03), (.13, .06), (.10, .10), (.20, .20), (.235, .31), (.20, .42), (.10, .50), (0, .53)], (x, -y, h + .24), "Concrete_White", 20)
    for a, b in runs:
        n = max(1, round((b - a) / 3.0)); P = [(a + (b - a) * i / n, -y, .15) for i in range(n + 1)]; k.sweep(pr, P, "Stucco_White"); k.sweep(cp, P, "Concrete_White", smooth=False); m = max(1, round((b - a) / 13.5)); k.sweep([(-.178, .0), (.178, .0), (.178, .10), (-.178, .10)], P, "Concrete_White", caps=False)
        for i in range(m + 1): t = a + (b - a) * i / m; pillar(min(max(t, a + .28), b - .28), i in (0, m))
        for i in range(n * 2):                                   # shell relief: three little ribs in every field
            t = a + (b - a) * (i + .5) / (n * 2); [k.box((.05, .02, .20), (t + d, -y + s * .175, .36), "Trim_Coral", bevel=.008) for d in (-.12, 0, .12) for s in (1, -1)]
    for x in STEPS_X:
        if x == -5.0: continue
        k.box((3.7, .40, .5), (x, -(PROM0 - .20), -.17), "Concrete_White", bevel=.02); rg = random.Random(int(x)); t = PROM0 - .46; pts = []
        while t > PROM0 - 17:                                    # boards laid on the sand, following the dune
            xx = x + .9 * sin((PROM0 - t) / 6) ; z = max(sand_z(xx, t), sand_z(xx - .8, t), sand_z(xx + .8, t)); s0 = sand_z(xx, t + .3) - sand_z(xx, t - .3); k_ = math.degrees(math.atan2(s0, .6))
            with k.at((xx, -t, z + .035), rg.uniform(-1.5, 1.5), 0, k_): k.box((1.75 + rg.uniform(-.04, .04), .128, .032), (0, 0, 0), "Wood_Deck", bevel=.005)
            t -= .148
        for s in (-1, 1): k.tube([(x + s * .62 + .9 * sin(q / 6), -(PROM0 - .46 - q), sand_z(x + s * .62, PROM0 - .46 - q) + .012) for q in np.arange(0, 16.6, .8)], .03, "Wood_Dark", 6)
    done(k, [("a", (-150, PROM0 + 5, 1.7), (-170, PROM0 - 3, .3), 30), ("b", (-120, PROM0 - 15, 2.0), (-126, PROM0, .5), 30)], bent=True)


def piles(k, x, y, z1, r=.17, z0=-4.6, mat="Wood_Dark"): k.lathe([(r * 1.05, z0), (r, z1 - .05), (r * .9, z1)], (x, -y, 0), mat, 12); k.lathe([(r * 1.12, -1.25), (r * 1.16, -.9), (r * 1.10, -.35), (r * 1.02, -.2)], (x, -y, 0), "Rock_Coral", 12)


@job
def pier():
    """Wooden fishing pier with a deco pavilion at its head. Deck at 1.2 m."""
    k = new("pier"); X, HW, Y0, Y1, YR, Z = -5.0, 4.5, PROM0 - .02, -330.0, -211.0, 1.2; rg = random.Random(3); zd = lambda y: .155 + (Z - .155) * min(1, max(0, (Y0 - y) / (Y0 - YR)))
    HX, HY0, HY1 = 11.5, -306.0, -335.0                          # the head
    def boards(x0, x1, y0, y1, step=.150):
        y = y0
        while y > y1 + .01:
            z = zd(y); cut = [x0] + ([x0 + (x1 - x0) * rg.choice([.33, .5, .66])] if x1 - x0 > 5 else []) + [x1]
            for a, b in zip(cut, cut[1:]): k.box((b - a - .006, step - .010, .045), ((a + b) / 2 + rg.uniform(-.01, .01), -(y - step / 2), z - .0225 + rg.uniform(-.002, .002)), "Wood_Deck", bevel=.004)
            y -= step
    boards(X - HW, X + HW, Y0, HY0); boards(X - HX, X + HX, HY0, HY1)
    for s in (-1, 1): k.sweep([(-.06, -.32), (.06, -.32), (.06, -.05), (-.06, -.05)], [(X + s * (HW - .10), -y, zd(y)) for y in (Y0, YR, HY0)], "Wood_Dark"); k.sweep([(-.06, -.32), (.06, -.32), (.06, -.05), (-.06, -.05)], [(X + s * 1.6, -y, zd(y)) for y in (Y0, YR, HY1)], "Wood_Dark"); k.sweep([(-.07, -.34), (.07, -.34), (.07, .02), (-.07, .02)], [(X + s * HX, -HY0, Z), (X + s * HX, -HY1, Z)], "Wood_Dark")
    k.box((2 * HX, .14, .36), (X, -HY1, Z - .16), "Wood_Dark"); [k.box((HX - HW, .14, .36), (X + s * (HX + HW) / 2, -HY0, Z - .16), "Wood_Dark") for s in (-1, 1)]
    y = -214.0
    while y > HY0 + 1:                                           # trestles
        [piles(k, X + s * 3.9, y, Z - .30) for s in (-1, 1)]; k.box((8.6, .22, .24), (X, -y, Z - .44), "Wood_Dark", bevel=.015)
        if y < -224:
            for a, b in (((-3.9, -1.9), (3.9, .7)), ((3.9, -1.9), (-3.9, .7))): k.tube([(X + a[0], -y + .2, a[1]), (X + b[0], -y + .2, b[1])], .06, "Wood_Dark", 6)
        y -= 6.0
    for x in np.linspace(-HX + .6, HX - .6, 6):
        for y in np.linspace(HY0 - .8, HY1 + .8, 6): piles(k, X + float(x), float(y), Z - .30, .19)
    for y in np.linspace(HY0 - .8, HY1 + .8, 6): k.box((2 * HX - .3, .24, .26), (X, -float(y), Z - .45), "Wood_Dark")

    def rail(P, first=True):
        P = [Vector(p) for p in P]
        for a, b in zip(P, P[1:]):
            d = b - a; L = d.length; n = max(1, round(L / 2.0)); yaw = math.degrees(math.atan2(d.y, d.x)); pitch = -math.degrees(math.asin(d.z / L))
            for i in range(n + 1): p = a + d * i / n; k.box((.10, .10, 1.10), (p.x, p.y, p.z + .52), "Wood_White", bevel=.012, yaw=yaw); k.box((.13, .13, .03), (p.x, p.y, p.z + 1.085), "Wood_White", bevel=.01, yaw=yaw)
            m = (a + b) / 2
            for z, w, h in ((1.03, .15, .045), (.72, .035, .10), (.42, .035, .10), (.14, .035, .10)):
                with k.at((m.x, m.y, m.z + z), yaw, pitch): k.box((L, w, h), (0, 0, 0), "Wood_White", bevel=.008)
    for s in (-1, 1): rail([(X + s * (HW - .07), -y, zd(y)) for y in (Y0 - .6, YR)] + [(X + s * (HW - .07), -HY0, Z), (X + s * (HX - .07), -HY0, Z), (X + s * (HX - .07), -HY1 - .07, Z)] + ([(X, -HY1 - .07, Z)]))
    # entrance: two pylons and a sign beam over the pier
    for s in (-1, 1):
        with k.at((X + s * 5.05, -(PROM0 + .25), .15)): k.box((.8, .8, 4.6), (0, 0, 2.0), "Stucco_White", bevel=.05); [k.box((.86, .86, .16), (0, 0, z), "Trim_Coral", bevel=.03) for z in (.55, 3.5, 3.8, 4.1)]; k.box((1.0, 1.0, .14), (0, 0, 4.36), "Concrete_White", bevel=.04); k.lathe([(.0, 0), (.22, 0), (.24, .05), (.16, .10), (.33, .30), (.36, .48), (.28, .68), (0, .80)], (0, 0, 4.42), "Lamp_Warm", 20); [k.tube([(d, -.42, .8), (d, -.42, 3.3)], .016, "Neon_Pink" if d else "Neon_Cyan", 6) for d in (-.14, 0, .14)]
    k.box((9.5, .30, .85), (X, -(PROM0 + .25), 3.95), "Stucco_Aqua", bevel=.03); k.box((9.5, .40, .10), (X, -(PROM0 + .25), 4.42), "Trim_White", bevel=.02); k.box((9.5, .40, .10), (X, -(PROM0 + .25), 3.48), "Trim_White", bevel=.02)
    for s in (1, -1): k.sign("Sign_Pier", 6.4, .62, (X, -(PROM0 + .25) + s * -.17, 3.95), yaw=-90 * s, depth=0)
    k.tube([(X - 4.3, -(PROM0 + .42), 3.60), (X + 4.3, -(PROM0 + .42), 3.60)], .018, "Neon_Pink", 6)
    # pavilion: eight columns, two roofs, a lantern, open on all sides so that the end of the pier stays free
    cx, cy = X, -321.0
    with k.at((cx, -cy, Z)):
        ring = lambda r, n=8, o=22.5: [(r * cos(rad(o + 360 * i / n)), r * sin(rad(o + 360 * i / n))) for i in range(n)]; k.prism(ring(7.3), 0, .012, "Wood_Teak")
        for x, y in ring(6.4): k.lathe([(.25, 0), (.25, .10), (.17, .16), (.155, .3), (.14, 3.0), (.15, 3.1), (.22, 3.16), (.24, 3.25)], (x, y, 0), "Trim_White", 20); k.lathe([(.158, 1.0), (.162, 1.03), (.158, 1.2)], (x, y, 0), "Trim_Coral", 20)
        R = [Vector((*p, 3.38)) for p in ring(6.4)]
        for i in range(8):
            a, b = R[i], R[(i + 1) % 8]; d = b - a; m = (a + b) / 2; yw = math.degrees(math.atan2(d.y, d.x)); k.box((d.length + .1, .24, .34), m, "Trim_White", bevel=.02, yaw=yw)
            for t in (.12, .88): p = a + d * t; q = a + d * (.5 if False else t + (.12 if t < .5 else -.12)); k.tube([(p.x * 1, p.y * 1, 2.7), (q.x, q.y, 3.22)], .035, "Trim_White", 6)
            if i % 2: k.box((d.length - 1.6, .46, .06), (m.x * .955, m.y * .955, .46), "Wood_Teak", bevel=.012, yaw=yw); [k.box((.07, .40, .43), (m.x * .955 + d.x * t, m.y * .955 + d.y * t, .215), "Trim_White", bevel=.01, yaw=yw) for t in (-.3, 0, .3)]
        def roof(r0, z0, r1, z1, over=.0):
            A, B = ring(r0), ring(r1); n = 7
            for i in range(8):
                a0, a1, b0, b1 = Vector((*A[i], z0)), Vector((*A[(i + 1) % 8], z0)), Vector((*B[i], z1)), Vector((*B[(i + 1) % 8], z1)); g = lambda s, t: (a0.lerp(a1, s)).lerp(b0.lerp(b1, s), t) - Vector((0, 0, .22 * sin(pi * t)))
                P = [[g(s, t / n) for s in (0, 1)] for t in range(n + 1)]; k.add([p for r in P for p in r], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n)], "Roof_Terracotta"); k.add([p - Vector((0, 0, .07)) for r in P for p in r], [(2 * j + 2, 2 * j + 3, 2 * j + 1, 2 * j) for j in range(n)], "Wood_White"); k.tube([g(0, t / n) + Vector((0, 0, .03)) for t in range(n + 1)], .06, "Roof_Terracotta", 8)
                e = a1 - a0; m = (a0 + a1) / 2; k.box((e.length + .06, .05, .20), (m.x, m.y, m.z - .06), "Trim_Aqua", bevel=.012, yaw=math.degrees(math.atan2(e.y, e.x)))
        roof(7.7, 3.52, 2.9, 5.15); [k.box((.12, .12, .75), (x, y, 5.45), "Trim_White", bevel=.01) for x, y in ring(2.6)]; roof(3.4, 5.85, .35, 7.35); k.lathe([(.40, 7.25), (.42, 7.4), (.30, 7.55), (.12, 7.75), (.05, 8.0), (.045, 9.8), (0, 9.85)], (0, 0, 0), "Trim_White", 16)
        for i in range(8): a, b = R[i], R[(i + 1) % 8]; [k.lathe([(0, 0), (.03, .02), (.035, .05), (.02, .085), (0, .09)], (*(a.lerp(b, (j + .5) / 9) * 1.035).to_2d(), 3.10 - .10 * sin(pi * (j + .5) / 9)), "Lamp_Warm", 8) for j in range(9)]
        k.lathe([(0, 0), (.30, 0), (.34, .06), (.24, .30), (.05, .42), (.02, .9), (0, .9)], (0, 0, 3.6), "Lamp_Warm", 16); k.light("point", (0, 0, 3.3), lumens=2600, radius=14); [k.light("point", (x, y, 2.9), lumens=700, radius=7) for x, y in ring(6.0, 4, 0)]
    for i, y in enumerate(np.arange(-222, -304, -13.5)): s = 1 if i % 2 else -1; k.prop("lamp_park", (X + s * (HW - .45), -float(y), Z)); k.prop("bench_wood", (X - s * (HW - .55), -float(y) + 3, Z), 0 if s > 0 else 180)
    [k.prop("lamp_park", (X + sx * (HX - .6), -yy, Z)) for sx in (-1, 1) for yy in (HY0 - .8, HY1 + .8)]
    done(k, [("a", (22, -203, 2.6), (-5, -215, 2.2), 30), ("b", (-26, -292, 1.6), (-5, -321, 4), 30), ("c", (-5, -285, 2.9), (-5, -321, 4), 28), ("d", (-24, PROM0 + 8, 1.7), (-5, PROM0, 3), 26)], bent=True)


BERTHS = []                                                      # raw (x, y, yaw, length)
DOCKS = [(-226, 34), (-192, 40), (-158, 34), (-118, 40), (-20, 36), (84, 40), (118, 34), (152, 40), (186, 34), (220, 34)]


@job
def docks():
    """Floating docks in front of the quay: main walkway with fingers, piles, cleats and power posts."""
    k = new("docks"); T = -.12; rg = random.Random(5)

    def float_(x0, x1, y0, y1, along):
        L = (y1 - y0) if along else (x1 - x0); n = max(1, round(L / .150))
        for i in range(n):
            t = (i + .5) / n
            if along: k.box((x1 - x0 - .04, L / n - .010, .035), ((x0 + x1) / 2, -(y0 + L * t), T - .017), "Wood_Deck", bevel=.004)
            else: k.box((L / n - .010, y1 - y0 - .04, .035), (x0 + L * t, -(y0 + y1) / 2, T - .017), "Wood_Deck", bevel=.004)
        for a, b, c, d in ((x0, x1, y0, y0), (x0, x1, y1, y1), (x0, x0, y0, y1), (x1, x1, y0, y1)): h = a == b; k.box((.07 if h else b - a, d - c if h else .07, .16), ((a + b) / 2, -(c + d) / 2, T - .06), "Trim_Aluminium", bevel=.012)
        m = max(1, round(L / 2.4))
        for i in range(m): t = (i + .5) / m; k.box(((x1 - x0) * .86, L / m * .8, .52), ((x0 + x1) / 2, -(y0 + L * t), T - .42), "Plastic_Black", bevel=.05) if along else k.box((L / m * .8, (y1 - y0) * .8, .52), (x0 + L * t, -(y0 + y1) / 2, T - .42), "Plastic_Black", bevel=.05)

    def cleat(x, y, yaw=0):
        with k.at((x, -y, T), yaw): k.box((.10, .05, .05), (0, 0, .025), "Metal_Grey", bevel=.01); k.tube([(-.13, 0, .075), (-.05, 0, .06), (.05, 0, .06), (.13, 0, .075)], .014, "Metal_Grey", 6)

    def pile(x, y): k.lathe([(.16, -5.0), (.15, 1.75)], (x, -y, 0), "Wood_Dark", 14); k.lathe([(.17, 1.72), (.175, 1.76), (.10, 1.95), (0, 2.02)], (x, -y, 0), "Plastic_White", 14); k.lathe([(.158, -1.1), (.178, -.95), (.172, -.4), (.155, -.25)], (x, -y, 0), "Rock_Coral", 12); k.box((.44, .44, .05), (x, -y, T - .02), "Trim_Aluminium", bevel=.01)
    for i, (x, L) in enumerate(DOCKS):
        y0, y1 = WALL + 3.6, WALL + L; float_(x - 1.2, x + 1.2, y0, y1, True)
        with k.at((x, -(WALL - .35), .16), -90, math.degrees(math.atan2(.27, 4.2))): k.box((4.3, 1.15, .05), (2.1, 0, 0), "Trim_Aluminium", bevel=.01); [k.tube([(0, s * .56, 1.0), (4.2, s * .56, 1.0)], .022, "Trim_Aluminium", 8) for s in (-1, 1)]; [k.tube([(t, s * .56, 0), (t, s * .56, 1.0)], .018, "Trim_Aluminium", 6) for s in (-1, 1) for t in (.02, 1.05, 2.1, 3.15, 4.2)]; [k.tube([(0, s * .56, .5), (4.2, s * .56, .5)], .012, "Trim_Aluminium", 6) for s in (-1, 1)]
        for s in (-1, 1):
            y = y0 + 4.5; j = 0
            while y < y1 - 1:
                far = 9.5 if (i + j) % 3 else 11.0; float_(*sorted((x + s * 1.24, x + s * (1.24 + far))), y - .5, y + .5, False); pile(x + s * (1.24 + far + .05), y); [cleat(x + s * (1.24 + d), y + e, 0) for d in (2.0, far - 1.6) for e in (-.38, .38)]; k.prop("bollard_lamp", (x + s * .95, -(y - .9), T))
                for d in (-1, 1): BERTHS.append((x + s * (1.24 + far / 2 + .2), y + d * 2.55, 0 if s > 0 else 180, far))
                y += 10.2; j += 1
            pile(x + s * 1.45, y1 - .4)
        pile(x, y1 + .25)
        if i % 2 == 0: k.lathe([(.36, 0), (.40, .06), (.36, .12), (.28, .12), (.24, .06), (.28, 0)], (x + .75, -(y1 - .6), T), "Plastic_Orange", 20) if False else None
    for x in np.arange(OUT[0] + 8, OUT[1] - 4, 7.5):             # quay: mooring posts, tyres and ladders
        x = float(x)
        if any(a - 1.5 < x < b + 1.5 for a, b, _, _ in PLATFORMS) or any(abs(x - d) < 2.2 for d, _ in DOCKS): continue
        k.lathe([(.19, 0), (.20, .03), (.12, .07), (.105, .26), (.17, .33), (.18, .39), (.13, .44), (0, .455)], (x, -(WALL - .42), .15), "Metal_Dark", 18)
        with k.at((x + 2.4, -(WALL + .12), -.42), 0, 0, 90): k.lathe([(.22, -.09), (.33, -.10), (.37, -.05), (.37, .05), (.33, .10), (.22, .09), (.20, .0), (.22, -.09)], (0, 0, 0), "Rubber", 22)
        k.tube([(x + 2.4, -(WALL + .02), .13), (x + 2.4, -(WALL + .10), -.10)], .012, "Metal_Rust", 6)
        if int(x) % 3 == 0: [k.tube([(x - 2.2 + d, -(WALL + .10), .75), (x - 2.2 + d, -(WALL + .10), -2.4)], .022, "Metal_Grey", 8) for d in (-.22, .22)]; [k.tube([(x - 2.42, -(WALL + .10), z), (x - 1.98, -(WALL + .10), z)], .016, "Metal_Grey", 6) for z in np.arange(-2.2, .2, .3)]
    # platforms on piles in front of the marina office and the boat shed, and the slipway
    for a, b, _, y1 in PLATFORMS:
        [piles(k, float(x), float(y), -.05, .16) for x in np.arange(a + .4, b, 4.2) for y in np.arange(WALL + 3, y1, 4.4)]
        P = [(a + .08, -(WALL + .3), .15), (a + .08, -(y1 - .08), .15), (b - .08, -(y1 - .08), .15), (b - .08, -(WALL + .3), .15)]
        for p, q in zip(P, P[1:]):
            p, q = Vector(p), Vector(q); d = q - p; n = round(d.length / 1.8)
            if (a, p.y) and a < -60 and abs(d.y) < .01: seg = [(p, p + d * .30), (p + d * .70, q)]
            else: seg = [(p, q)]
            for u, v in seg:
                e = v - u; n = max(1, round(e.length / 1.8)); yw = math.degrees(math.atan2(e.y, e.x)); [k.box((.09, .09, 1.05), (*(u + e * i / n).to_2d(), .67), "Wood_White", bevel=.012, yaw=yw) for i in range(n + 1)]; [k.box((e.length, w, h), (*((u + v) / 2).to_2d(), .15 + z), "Wood_White", bevel=.008, yaw=yw) for z, w, h in ((1.03, .13, .045), (.7, .03, .09), (.4, .03, .09), (.14, .03, .09))]
    a, b, _, y1 = PLATFORMS[1]; m = (a + b) / 2; k.add([(m - 6.2, -y1 + .02, .15), (m + 6.2, -y1 + .02, .15), (m + 6.2, -(y1 + 15), -2.2), (m - 6.2, -(y1 + 15), -2.2)], [(0, 3, 2, 1)], "Concrete_Slab"); [k.box((.35, 15.2, .3), (m + s * 6.3, -(y1 + 7.5), -1.02), "Concrete_Wall") if False else None for s in (-1, 1)]
    import json; json.dump([(*warp(x, y), plan.turn(x, y, yaw), L) for x, y, yaw, L in BERTHS], open(plan.ROOT + "/SourceArt/Models/ground/berths.json", "w"))
    done(k, [("a", (-140, WALL - 6, 2.4), (-110, WALL + 24, -.3), 28), ("b", (-60, WALL - 6, 2.2), (-90, WALL + 6, .4), 28)], bent=True)


@job
def waters():
    """Water faces of the pools and the pond."""
    k = new("waters")
    for p in plan.pools: x0, x1, y0, y1 = plan.pool_rect(p); k.add([(x, -y, .045) for x, y in rounded_rect(x0 + .33, x1 - .33, y0 + .33, y1 - .33, .3, 5)], [tuple(range(24))[::-1]], "Water_Pool")
    n = 56; pts = []
    for i in range(n): a = 2 * pi * i / n; r = (1 + .10 * sin(2 * a + .6) + .07 * sin(3 * a + 2)) * .985; pts.append((plan.POND[0] + 9 * r * sin(a), -(plan.POND[1] + 17 * r * cos(a)), -.13))
    k.add(pts, [tuple(range(n))], "Water_Pond"); k.box((.01, .01, .01), (plan.POND[0], -plan.POND[1], -1.5), "Concrete_Slab"); done(k, [("a", (140, -40, 14), (150, -6, 0), 30)], bent=True)


def loft(k, secs, mat, smooth=True, cap=True):
    m = len(secs[0]); k.add([p for s in secs for p in s], [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(secs) - 1) for j in range(m - 1)], mat, smooth=smooth)
    if cap: k.add(list(secs[0]), [tuple(range(m))], mat)


def hull(k, L, B, D, F, mat, boot="Hull_Red", n=26, sheer=.25, stem=.16, deck="Hull_White", flare=.12, transom=.86):
    """Boat hull, bow to +X, waterline z = 0. L length, B beam, D draught of the body, F freeboard. Returns the deck edge function."""
    def edge(t): return B / 2 * (transom + (1 - transom) * min(1, t * 2.2)) * (1 - max(0, (t - .42) / .58) ** 2.3), F + sheer * (max(0, t - .3) / .7) ** 2
    prof = [(0, -1), (.42, -.90), (.72, -.62), (.88, -.28), (.94, 0), (.965, .10)]; secs = {1: [], -1: []}
    for i in range(n + 1):
        t = i / n; b, f = edge(t); x = -L / 2 + L * t; dk = D * (1 - max(0, (t - .45) / .55) ** 2.6 * .93)
        for s in (1, -1): secs[s].append([(x + stem * L * (max(0, t - .5) * 2) ** 2 * (max(z, -1) + 1) * .5 * (1 if z <= .1 else 1), s * b * y * (1 - .0 * z), dk * z if z < 0 else z * f) for y, z in prof] + [(x + stem * L * (max(0, t - .5) * 2) ** 2 * (.5 + .5 * q), s * b * (.955 + flare * q * min(1, t * 1.5) - (.0)), f * q) for q in (.35, .7, 1.0)])
    for s in (1, -1):
        A = secs[s]; o = (lambda q: q) if s > 0 else (lambda q: [r[::-1] for r in q]); loft(k, o([r[:6] for r in A]), boot, cap=False); loft(k, o([r[5:] for r in A]), mat, cap=False)
    a, b = secs[1][0], secs[-1][0]; k.add(a + b[::-1], [tuple(range(len(a) * 2))[::-1]], mat); return edge, secs


def deck_edge(secs): return [s[-1] for s in secs[1]], [s[-1] for s in secs[-1]]


def cap_deck(k, secs, z=0.0, mat="Hull_White", inset=.0, i0=0, i1=None):
    A, B = deck_edge(secs); i1 = i1 or len(A) - 1; V = []
    for i in range(i0, i1 + 1): V += [(A[i][0], A[i][1] - inset * (1 if A[i][1] > 0 else 0), A[i][2] + z), (B[i][0], B[i][1] + inset, B[i][2] + z)]
    k.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(i1 - i0)], mat)


def rubrail(k, secs, mat="Trim_White", r=.035): A, B = deck_edge(secs); k.tube([A[i] for i in range(len(A))], r, mat, 8); k.tube([B[i] for i in range(len(B))], r, mat, 8)


@job
def boat_sail():
    """Sailing yacht, 10 m, sails furled."""
    for name, col, cov in (("boat_sail_a", "Hull_White", "Fabric_Blue"), ("boat_sail_b", "Hull_Navy", "Fabric_White")):
        k = new(name); e, S = hull(k, 10.0, 3.2, .45, .95, col, transom=.72, stem=.10); cap_deck(k, S, 0, "Wood_Teak"); rubrail(k, S); w = .5
        def cabin(x0, x1, w0, w1, h, z): V = [(x0, -w0, z), (x1, -w1, z), (x1, w1, z), (x0, w0, z), (x0 + .1, -w0 * .86, z + h), (x1 - .55, -w1 * .8, z + h * .9), (x1 - .55, w1 * .8, z + h * .9), (x0 + .1, w0 * .86, z + h)]; k.add(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "Hull_White")
        cabin(-1.4, 3.1, 1.05, .55, .48, 1.0); [k.quad((x, s * (1.0 - .10 * (x + 1.0) - .02) + s * .012, 1.17), (x + .75, s * (1.0 - .10 * (x + 1.75) - .02) + s * .012, 1.17), (x + .72, s * (.93 - .10 * (x + 1.75)) + s * .012, 1.37), (x + .03, s * (.93 - .10 * (x + 1.0)) + s * .012, 1.37), "Glass_Tower_Blue") if s < 0 else k.quad((x + .75, 1.0 - .10 * (x + 1.75) - .008, 1.17), (x, 1.0 - .10 * (x + 1.0) - .008, 1.17), (x + .03, .942 - .10 * (x + 1.0), 1.37), (x + .72, .942 - .10 * (x + 1.75), 1.37), "Glass_Tower_Blue") for x in (-.9, .2, 1.3) for s in (-1, 1)]
        k.box((2.5, 1.3, .06), (-3.1, 0, .96), "Wood_Teak", bevel=.01); [k.box((2.6, .42, .40), (-3.1, s * 1.05, 1.15), "Hull_White", bevel=.06) for s in (-1, 1)]; k.lathe([(.38, 0), (.40, .02), (.38, .04)], (0, 0, 0), "Trim_Chrome", 24) if False else None
        with k.at((-3.7, 0, 1.75), 0, 90): k.tube([(.42 * cos(a), .42 * sin(a), 0) for a in np.linspace(0, 2 * pi, 25)[:-1]], .016, "Trim_Chrome", 6, True); [k.tube([(0, 0, 0), (.42 * cos(a), .42 * sin(a), 0)], .008, "Trim_Chrome", 5) for a in np.arange(0, 6.28, pi / 3)]
        k.tube([(-3.7, 0, 1.0), (-3.7, 0, 1.75)], .05, "Hull_White", 8); k.lathe([(.085, 1.0), (.08, 11), (.05, 13.6), (0, 13.65)], (.55, 0, 0), "Trim_Aluminium", 12); k.tube([(.45, 0, 2.35), (-3.6, 0, 2.45)], .06, "Trim_Aluminium", 8); k.lathe([(.04, 0), (.17, .3), (.19, 1.8), (.15, 3.6), (.05, 4.0)], (0, 0, 0), cov, 12) if False else None
        with k.at((.35, 0, 2.55), 180, 1): k.sweep([(.16 * cos(a), .20 * sin(a)) for a in np.linspace(0, 2 * pi, 11)[:-1]], [(0, 0, 0), (1.2, 0, .02), (2.6, 0, 0), (3.85, 0, -.04)], cov, smooth=True)
        [k.tube([(.55, s * .55, 7.6), (.55, 0, 7.6)], .02, "Trim_Aluminium", 6) for s in (-1, 1)]; [k.tube(p, .006, "Trim_Chrome", 4) for p in (((.55, 0, 13.5), (5.3, 0, 1.25)), ((.55, 0, 13.5), (-4.9, 0, 1.0)), ((.55, .55, 7.6), (.5, 1.5, 1.0)), ((.55, -.55, 7.6), (.5, -1.5, 1.0)), ((.55, .55, 7.6), (.55, 0, 13.4)), ((.55, -.55, 7.6), (.55, 0, 13.4)))]; k.tube([(5.15, 0, 1.55), (.75, 0, 12.7)], .055, cov, 8)
        A, B = deck_edge(S)
        for E in (A, B): pts = [Vector(E[i]) * 1 for i in range(1, len(E) - 1, 3)]; [k.tube([p, p + Vector((0, 0, .6))], .011, "Trim_Chrome", 5) for p in pts]; k.tube([p + Vector((0, 0, .6)) for p in pts], .005, "Trim_Chrome", 4); k.tube([p + Vector((0, 0, .32)) for p in pts], .005, "Trim_Chrome", 4); [k.lathe([(.02, 0), (.10, .06), (.11, .4), (.09, .5), (.02, .56)], (E[i][0], E[i][1] * 1.03, .32), "Plastic_White", 10) for i in (7, 13, 18)]
        done(k, [("a", (9, -8, 3.6), (0, 0, 2.2), 30)])


@job
def boat_motor():
    """Motor cruiser with a flybridge, 11 m."""
    k = new("boat_cruiser"); e, S = hull(k, 11.0, 3.7, .5, 1.25, "Hull_White", "Hull_Navy", sheer=.45, stem=.13, flare=.16); cap_deck(k, S, -.02, "Hull_White"); rubrail(k, S, "Trim_Chrome", .03)
    def house(z0, z1, x0, x1, X0, X1, w0, w1, W0, W1, mat): V = [(x0, -w0, z0), (x1, -w1, z0), (x1, w1, z0), (x0, w0, z0), (X0, -W0, z1), (X1, -W1, z1), (X1, W1, z1), (X0, W0, z1)]; k.add(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    house(1.2, 1.75, -2.6, 3.4, -2.6, 2.9, 1.45, .75, 1.42, .72, "Hull_White"); house(1.75, 2.45, -2.55, 2.85, -2.5, 1.5, 1.40, .70, 1.28, .95, "Glass_Tower_Blue"); house(2.45, 2.60, -3.4, 1.9, -3.4, 1.8, 1.45, 1.05, 1.45, 1.05, "Hull_White"); house(2.60, 3.15, -2.4, .9, -2.3, .7, 1.30, 1.0, 1.28, .95, "Hull_White"); house(3.15, 3.55, .62, .85, .25, .45, .92, .92, .85, .85, "Glass_Tower_Blue")
    [k.box((.10, .05, .70), (x, s * w, 2.1), "Hull_White", bevel=.01) for x, w in ((-2.4, 1.36), (-.9, 1.27), (.6, 1.10)) for s in (-1, 1)]; k.box((1.0, 1.9, .42), (-1.4, 0, 2.85), "Leather_Brown", bevel=.08); k.box((.5, .55, .75), (.25, .4, 3.0), "Hull_White", bevel=.06)
    for s in (-1, 1): k.tube([(-3.0, s * 1.2, 2.6), (-2.6, s * 1.15, 4.3), (.2, s * .95, 4.4)], .035, "Trim_White", 8); k.tube([(-2.9, s * 1.35, 1.3), (-3.3, s * 1.35, 2.5)], .03, "Trim_White", 8)
    k.box((3.4, 2.4, .05), (-1.4, 0, 4.42), "Fabric_Blue", bevel=.02); k.tube([(-1.5, 0, 4.4), (-1.6, 0, 5.4)], .02, "Trim_White", 6); k.lathe([(0, 0), (.24, .02), (.26, .12), (.18, .2), (0, .22)], (-1.4, .3, 4.45), "Plastic_White", 16); k.box((1.9, 2.9, .05), (-4.3, 0, .98), "Wood_Teak", bevel=.01); k.box((.8, 3.0, .08), (-5.75, 0, .32), "Wood_Teak", bevel=.02); k.box((.5, 2.4, .45), (-5.0, 0, 1.2), "Leather_Brown", bevel=.08)
    A, B = deck_edge(S); m = len(A)
    for E in (A, B): pts = [Vector((E[i][0], E[i][1] * .95, E[i][2])) for i in range(m // 2 - 2, m - 1, 2)]; [k.tube([p, p + Vector((0, 0, .62))], .014, "Trim_Chrome", 6) for p in pts]; k.tube([p + Vector((0, 0, .62)) for p in pts], .018, "Trim_Chrome", 8); [k.lathe([(.02, 0), (.11, .06), (.12, .42), (.10, .54), (.02, .6)], (E[i][0], E[i][1] * 1.05, .45), "Plastic_White", 10) for i in (4, 10, 15)]
    [k.quad((x, s * w, .72), (x + .8, s * (w - .01), .74), (x + .72, s * (w + .02), .92), (x + .06, s * (w + .02), .90), "Glass_Tower_Blue") if s < 0 else k.quad((x + .8, w - .01, .74), (x, w, .72), (x + .06, w + .02, .90), (x + .72, w + .02, .92), "Glass_Tower_Blue") for s in (-1, 1) for x, w in ((-1.0, 1.93), (.3, 1.90))]
    done(k, [("a", (10, -8, 3.6), (0, 0, 1.4), 32)])


@job
def boat_console():
    """Open fishing boat with centre console and two outboards, 7 m."""
    for name, col, top in (("boat_console_a", "Hull_White", "Fabric_Teal"), ("boat_console_b", "Trim_Aqua", "Fabric_White"), ("boat_console_c", "Trim_Yellow", "Fabric_Dark")):
        k = new(name); e, S = hull(k, 7.0, 2.45, .36, .80, col, "Hull_White", sheer=.35, stem=.14, flare=.16); A, B = deck_edge(S); n = len(A)
        q = [(a[0], a[1] * .84, a[2]) for a in A], [(b[0], b[1] * .84, b[2]) for b in B]; f = [(a[0] * .985, a[1] * .82, .28) for a in A], [(b[0] * .985, b[1] * .82, .28) for b in B]; m = n - 3
        for (E, I, F_, s) in ((A, q[0], f[0], 1), (B, q[1], f[1], -1)):
            for i in range(m): a, b = (E, I) if s > 0 else (I, E); k.add([a[i], a[i + 1], b[i + 1], b[i]], [(0, 1, 2, 3)[::-1]], "Hull_White"); a, b = (I, F_) if s > 0 else (F_, I); k.add([a[i], a[i + 1], b[i + 1], b[i]], [(0, 1, 2, 3)[::-1]], "Hull_White")
        k.add([p for i in range(m + 1) for p in (f[0][i], f[1][i])], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(m)], "Wood_Teak"); k.add([A[m], A[m + 1], A[n - 1], B[m + 1], B[m], q[1][m], q[0][m]], [(0, 6, 5, 4, 3, 2, 1)[::-1]], "Hull_White"); k.add([q[0][m], q[1][m], f[1][m], f[0][m]], [(0, 1, 2, 3)[::-1]], "Hull_White"); rubrail(k, S, "Rubber", .03)
        k.box((.75, .75, 1.0), (.1, 0, .78), "Hull_White", bevel=.07); k.quad((.42, -.34, 1.28), (.42, .34, 1.28), (.12, .30, 1.72), (.12, -.30, 1.72), "Glass_Tower_Blue"); k.quad((.12, -.30, 1.72), (.12, .30, 1.72), (.415, .34, 1.28), (.415, -.34, 1.28), "Glass_Tower_Blue"); k.box((.5, .95, .55), (-1.0, 0, .55), "Hull_White", bevel=.05); k.box((.5, .95, .12), (-1.0, 0, .88), "Leather_Brown", bevel=.04); k.box((.8, .8, .35), (1.4, 0, .45), "Hull_White", bevel=.05)
        for sx, sy in ((.45, .5), (.45, -.5), (-.95, .5), (-.95, -.5)): k.tube([(sx, sy, .28), (sx * .9, sy, 2.25)], .025, "Trim_Aluminium", 8)
        k.box((2.1, 1.35, .05), (-.25, 0, 2.28), top, bevel=.02); [k.tube([(-.9, y, 2.3), (-1.4, y * 1.1, 3.6)], .010, "Trim_Black", 5) for y in (-.5, -.2, .2, .5)]
        for y in (-.42, .42): k.box((.42, .34, .62), (-3.72, y, 1.05), "Trim_Black", bevel=.09); k.box((.20, .16, .9), (-3.72, y, .40), "Trim_Black", bevel=.04); k.box((.5, .05, .2), (-3.78, y, -.12), "Trim_Black", bevel=.02)
        done(k, [("a", (6.5, -5.5, 3.0), (0, 0, .8), 32)])


@job
def small():
    """Litter, fallen leaves, a string of lights."""
    g = np.random.default_rng(9)
    def leafs(id, n, rx, ry, L, W_, mats, curl=.35, z=.002):
        k = new(id)
        for i in range(n):
            r = math.sqrt(g.random()); a = g.random() * 6.28; l, w = L * g.uniform(.7, 1.2), W_ * g.uniform(.7, 1.2); c = curl * g.uniform(-.2, 1)
            with k.at((rx * r * cos(a), ry * r * sin(a), z + g.uniform(0, .006)), g.uniform(0, 360), g.uniform(-9, 9), g.uniform(-14, 14)): k.add([(-l / 2, 0, c * l * .5), (-l * .2, -w / 2, c * l * .18), (l * .2, -w * .42, c * l * .16), (l / 2, 0, c * l * .45), (l * .2, w * .42, c * l * .16), (-l * .2, w / 2, c * l * .18), (0, 0, 0)], [(6, 0, 1), (6, 1, 2), (6, 2, 3), (6, 3, 4), (6, 4, 5), (6, 5, 0)], mats[int(g.integers(len(mats)))])
        done(k, [("a", (1.6, -1.6, 1.2), (0, 0, 0), 35)])
    leafs("leaves_ficus", 42, 1.3, 1.1, .085, .045, ["Leaf_Dry", "Leaf_Brown", "Leaf_Green", "Leaf_Dry"]); leafs("leaves_petals", 90, 1.4, 1.2, .05, .034, ["Leaf_Red", "Leaf_Orange", "Leaf_Red"]); leafs("leaves_palm", 16, 1.2, 1.0, .34, .022, ["Leaf_Dry", "Leaf_Brown"], .12); leafs("leaves_gutter", 60, 1.5, .13, .07, .036, ["Leaf_Dry", "Leaf_Brown", "Leaf_Brown", "Leaf_Green"])
    def cup(k, x, y, yaw, mat, band):
        with k.at((x, y, .036), yaw, 90): k.cyl(.027, .10, (0, 0, -.05), mat, 14, r2=.037); k.cyl(.0385, .008, (0, 0, .048), "Plastic_White", 14); k.cyl(.0345, .03, (0, 0, -.004), band, 14, r2=.0362, caps=False)
    def can(k, x, y, yaw, mat):
        with k.at((x, y, .032), yaw, 90): k.lathe([(0, -.060), (.024, -.060), (.032, -.052), (.032, .048), (.026, .060), (0, .058)], (0, 0, 0), mat, 14)
    def paper(k, x, y, yaw, w, h, mat):
        n = 6; Z = g.uniform(.0, .035, (n + 1, n + 1)); Z[1:-1, 1:-1] += .006; V = [(-w / 2 + w * i / n, -h / 2 + h * j / n, Z[i, j] + .002) for i in range(n + 1) for j in range(n + 1)]; F = [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)]
        with k.at((x, y, 0), yaw): k.add(V, F + [f[::-1] for f in F], mat)
    k = new("litter_a"); cup(k, 0, 0, 30, "Plastic_White", "Plastic_Red"); paper(k, .35, .12, 20, .20, .28, "Paper"); k.box((.012, .09, .002), (-.2, .15, .002), "Paper", yaw=40); done(k, [("a", (.9, -.9, .7), (.1, 0, 0), 40)])
    k = new("litter_b"); can(k, 0, 0, 70, "Plastic_Blue"); paper(k, -.3, .2, 65, .13, .13, "Paper"); paper(k, .42, -.10, 10, .21, .15, "Plastic_Yellow"); done(k, [("a", (.9, -.9, .7), (.1, 0, 0), 40)])
    k = new("litter_c"); paper(k, 0, 0, 0, .29, .38, "Paper"); paper(k, .26, .22, 34, .29, .38, "Paper"); can(k, -.32, .1, 10, "Plastic_Orange"); done(k, [("a", (.9, -.9, .7), (.1, 0, 0), 40)])
    k = new("festoon"); S = [(0, -6.6 + 13.2 * i / 40, -.75 * (1 - ((i / 20) - 1) ** 2)) for i in range(41)]; S = [(y, x, z + .75) for x, y, z in S]; k.tube(S, .008, "Plastic_Black", 5); [(k.tube([p, (p[0], p[1], p[2] - .06)], .012, "Plastic_Black", 6), k.lathe([(0, -.155), (.028, -.14), (.036, -.105), (.022, -.065), (0, -.06)], p, "Lamp_Warm", 10)) for p in S[1:-1:2]]; done(k, [("a", (6, -8, 1), (0, 0, .4), 30)])


# ================================================================ far view
@job
def far_shore():
    """Mainland in the east with a skyline of its own, keys in the north and south, islets in the bay. World metres, far away: big shapes, no detail."""
    k = new("far_shore"); rg = random.Random(12)

    for cx, cy, rx, ry, h, yaw, _ in plan.ISLES:                  # beach and green ground; the trees are instances of the real trees (dress_blocks.py)
        n = 160 if rx > 1000 else 72; c, s = cos(rad(yaw)), sin(rad(yaw)); q = lambda a, b: (cx + a * c - b * s, -(cy + a * s + b * c)); out = [plan.isle_r(cx, cy, rx, ry, 2 * pi * i / n) for i in range(n)]; L = [(1, 1, -3), (.985, .975, .15), (.95, .91, h * .6), (.86, .80, h), (.5, .5, h * 1.6)]; V = [(*q(x * f, y * g), z) for f, g, z in L for x, y in out]
        for j in range(4): k.add(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for i in range(n)], "Ground_Sand" if j < 2 else "Ground_Wild", smooth=True)
        k.add(V[4 * n:], [tuple(range(n))[::-1]], "Ground_Wild")
    done(k, [("a", (0, -330, 60), (100, 1200, 0), 28)], tris=400000)


def tower(k, x, y, w, d, h, glass, frame, crown=0, base=True):
    with k.at((x, -y, 1)):
        k.box((d, w, h), (0, 0, h / 2), glass); n = max(3, round(h / 24)); [k.box((d + .8, w + .8, 1.0), (0, 0, h * i / n), frame) for i in range(n + 1)]; [k.box((.9, .9, h), (sx * d / 2, sy * w / 2, h / 2), frame) for sx in (-1, 1) for sy in (-1, 1)]
        if crown == 1: k.box((d * .6, w * .6, h * .10), (0, 0, h * 1.05), glass); k.box((1, 1, h * .16), (0, 0, h * 1.16), "Trim_White")
        elif crown == 2: k.box((d * .75, w * .75, 6), (0, 0, h + 3), frame); k.box((d * .5, w * .5, 5), (0, 0, h + 8), "Lamp_Warm")
        elif crown == 3: k.add([(-d / 2, -w / 2, h), (d / 2, -w / 2, h), (d / 2, w / 2, h), (-d / 2, w / 2, h), (-d / 2, -w / 2, h * 1.18), (-d / 2, w / 2, h * 1.18)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)], glass)
        elif crown == 4: k.box((d * .3, w * .3, 4), (0, 0, h + 2), frame); k.box((.8, .8, 22), (0, 0, h + 12), "Neon_Red" if False else "Trim_White"); k.box((1.6, 1.6, 1.6), (0, 0, h + 23.5), "Neon_Red")


@job
def far_city():
    """Skyline of the mainland, 2.2 to 3 km away, and hotel towers on the neighbour keys."""
    k = new("far_city"); rg = random.Random(31); G = ["Glass_Tower_Blue", "Glass_Tower_Silver", "Glass_Tower_Green", "Glass_Tower_Bronze", "Glass_Tower_Blue"]; F = ["Concrete_White", "Trim_White", "Stucco_Sand", "Stucco_Grey", "Stucco_White"]
    for c, n, hm, sp in ((640, 34, 235, 330), (-420, 20, 150, 240), (1650, 14, 120, 260), (-1500, 16, 130, 300)):    # downtown, second centre, two outer groups
        for i in range(n): x = rg.gauss(c, sp); y = rg.uniform(2330, 2950); h = max(35, hm * math.exp(-((x - c) / (sp * 1.25)) ** 2) * rg.uniform(.45, 1.12)); w = rg.uniform(24, 44); tower(k, x, y, w, rg.uniform(22, 40), h, rg.choice(G), rg.choice(F), rg.choice([0, 0, 1, 2, 3, 4]))
    for i in range(150): x = rg.uniform(-2300, 2700); y = rg.uniform(2270, 2500); h = rg.choice([9, 12, 16, 22, 30]); k.box((rg.uniform(18, 45), rg.uniform(22, 70), h), (x, -y, h / 2 + 1), rg.choice(["Stucco_White", "Stucco_Cream", "Stucco_Peach", "Stucco_Aqua", "Glass_Tower_Silver", "Glass_Tower_Bronze", "Glass_Tower_Blue"]))
    for cx in (1080, -1120):
        for i in range(11): y = -250 + i * 62 + rg.uniform(-14, 14); h = rg.uniform(28, 78); tower(k, cx + rg.uniform(-60, 60) - math.copysign(90, cx), y, rg.uniform(24, 42), rg.uniform(16, 22), h, rg.choice(G), rg.choice(["Stucco_White", "Stucco_Cream", "Stucco_Pink", "Stucco_White"]), rg.choice([0, 0, 1, 2]))
    done(k, [("a", (200, -300, 12), (400, 2500, 60), 40)], tris=400000)


@job
def far_bridge():
    """Long low bridge from the northern key across the bay to the mainland; lamps along it glow at night."""
    k = new("far_bridge"); P0, P1 = (930, 500), (560, 2330); L = math.dist(P0, P1); n = round(L / 36); d = ((P1[0] - P0[0]) / L, (P1[1] - P0[1]) / L); z = lambda t: 7.5 + 13 * math.exp(-((t - .52) / .10) ** 2); at = lambda t, o=0, h=0: (P0[0] + d[0] * L * t - d[1] * o, -(P0[1] + d[1] * L * t + d[0] * o), z(t) + h)
    N = 90; path = [at(i / N) for i in range(N + 1)]; k.sweep([(-7, -1.6), (7, -1.6), (8.2, -.2), (8.2, .9), (7.9, .9), (7.9, 0), (-7.9, 0), (-7.9, .9), (-8.2, .9), (-8.2, -.2)], path, "Concrete_White")
    for i in range(n + 1): t = i / n; [k.box((2.0, 2.4, z(t) + 6), (*at(t, o)[:2], (z(t) - 1.6) / 2 - 3), "Concrete_Wall", yaw=-math.degrees(math.atan2(d[1], d[0]))) for o in (-4.6, 4.6)]; k.box((2.2, 13, 1.3), (*at(t)[:2], z(t) - 2.1), "Concrete_Wall", yaw=-math.degrees(math.atan2(d[1], d[0])))
    for i in range(2 * n + 1): t = i / (2 * n); s = 1 if i % 2 else -1; a = at(t, s * 7.6); k.box((.22, .22, 9), (a[0], a[1], a[2] + 4.5), "Metal_Grey"); b = at(t, s * 5.8, 9); k.box((.9, .9, .35), b, "Lamp_Warm")
    done(k, [("a", (300, 300, 14), (760, 1300, 10), 40)], tris=100000)


@job
def far_boats():
    """Small sails and ships on the horizon."""
    k = new("far_boats"); rg = random.Random(4)
    for x, y, h, yaw in ((-420, -760, 13, 20), (260, -930, 14, -30), (60, -1500, 16, 10), (900, -1250, 15, 60), (-900, -1400, 15, -50), (420, 900, 12, 40), (-250, 760, 11, 100), (80, 1300, 12, 70)):
        with k.at((x, -y, -.6), yaw): e, S = hull(k, h * .8, h * .24, .4, .9, "Hull_White", n=10); cap_deck(k, S); k.tube([(.4, 0, .8), (.4, 0, h)], .08, "Trim_White", 6); k.add([(.3, 0, 1.6), (-h * .33, h * .05, 1.7), (.3, 0, h * .97)], [(0, 1, 2), (2, 1, 0)], "Far_Sail"); k.add([(.5, 0, h * .82), (h * .37, 0, 1.3), (.2, h * .06, 1.6)], [(0, 1, 2), (2, 1, 0)], "Far_Sail")
    with k.at((-1500, 5200, -.6), 80):                           # a cargo ship far out
        e, S = hull(k, 190, 28, 4, 12, "Hull_Navy", n=20, sheer=4); cap_deck(k, S, 0, "Metal_Red"); k.box((16, 24, 26), (-74, 0, 25), "Hull_White"); k.box((4, 6, 14), (-82, 0, 42), "Trim_Coral")
        for i in range(9):
            for j in range(3): h = rg.choice([5, 8, 10]); k.box((12, 8, h), (-52 + i * 14, -8.5 + j * 8.5, 12.5 + h / 2), rg.choice(["Metal_Red", "Metal_Blue", "Metal_Teal", "Metal_Yellow", "Metal_Grey", "Metal_Green"]))
    done(k, [("a", (-400, -40, 5), (-300, -760, 5), 60)], tris=100000)


# ---------------------------------------------------------------- advertising: the picture is chosen per place (build_level.py swaps the slot that starts with Sign_Ad or Poster)
def ad_panel(k, z0, x=.0, lamps="top", W=8.0, H=4.0):
    m = "Metal_Dark"; zc = z0 + H / 2; k.box((.14, W + .20, H + .20), (x + .07, 0, zc), "Metal_Grey", bevel=.015); k.quad((x + .147, -W / 2, z0), (x + .147, W / 2, z0), (x + .147, W / 2, z0 + H), (x + .147, -W / 2, z0 + H), "Sign_Ad_Velapop", True)
    for z in (z0 - .05, z0 + H + .05): k.box((.20, W + .24, .10), (x + .10, 0, z), m, bevel=.012)
    for y in (-W / 2 - .05, W / 2 + .05): k.box((.20, .10, H + .02), (x + .10, y, zc), m, bevel=.012)
    for y in (-3.0, -1.0, 1.0, 3.0):
        s = 1 if lamps == "top" else -1; b = z0 + H + .08 if s > 0 else z0 - .08; k.tube([(x + .12, y, b), (x + .55, y, b + s * .22), (x + 1.10, y, b + s * .20), (x + 1.22, y, b + s * .06)], .018, m, 8)
        with k.at((x + 1.20, y, b + s * .02), 0, 38 * s): k.box((.24, .52, .10), (0, 0, .05 * s), m, bevel=.02); k.box((.17, .44, .012), (0, 0, -.008 * s), "Lamp_Cool")
        k.light("spot", (x + 1.12, y, b - s * .08), 1500, "fff0d8", 8, 95, dir=(-.52, 0, -s * .85), size=(.5, .1))


@job
def ad_wall():
    """Board of 8 x 4 m on a wall: the back is at x = 0, the lower edge of the picture at z = 0."""
    k = new("ad_wall"); ad_panel(k, 0, .10); [k.box((.12, .10, 4.3), (.06, y, 2.0), "Metal_Dark") for y in (-3.4, -1.15, 1.15, 3.4)]; done(k, [("a", (9, -6, 1.5), (0, 0, 2), 35)])


@job
def ad_roof():
    """Board of 8 x 4 m on a steel frame that stands on a flat roof. Its front looks to +x, the frame reaches 2.6 m to the back."""
    k = new("ad_roof"); z0 = 1.25; m = "Metal_Dark"; ad_panel(k, z0, .06, "bottom")
    for y in (-3.6, -1.2, 1.2, 3.6):
        k.box((.12, .12, z0 + 4.1), (0, y, (z0 + 4.1) / 2), m, bevel=.01); k.box((.10, .10, 1.0), (-2.4, y, .5), m) if False else None; k.tube([(-2.4, y, .06), (-.04, y, z0 + 3.5)], .045, m, 8); k.tube([(-1.25, y, .06), (-.04, y, z0 + 1.7)], .035, m, 8); k.box((2.7, .14, .08), (-1.2, y, .05), m, bevel=.01); [k.box((.34, .34, .05), (x, y, .025), "Concrete_Wall") for x in (0, -2.4)]
    for z in (z0 + .2, z0 + 1.9, z0 + 3.6): k.box((.08, 7.7, .10), (-.03, 0, z), m)
    for i in range(3): y0 = -3.6 + 2.4 * i; k.tube([(-.06, y0, z0 + .2), (-.06, y0 + 2.4, z0 + 1.9)], .022, m, 6); k.tube([(-.06, y0 + 2.4, z0 + 1.9), (-.06, y0, z0 + 3.6)], .022, m, 6)
    k.box((.60, 7.9, .03), (.46, 0, z0 - .32), "Metal_Grey"); [k.tube([(.0, y, z0 - .34), (.78, y, z0 - .34)], .025, m, 6) for y in (-3.6, -1.2, 1.2, 3.6)]; done(k, [("a", (11, -7, 1.5), (0, 0, 2.6), 35), ("b", (-9, 6, 3), (0, 0, 2.6), 35)])


@job
def poster_case():
    """Show case for a poster of 1 x 1.5 m on a wall, with a strip of light. Back at x = 0, lower edge of the picture at z = 0."""
    k = new("poster_case"); m = "Trim_Brass"; k.box((.05, 1.10, 1.60), (.025, 0, .75), "Trim_Black", bevel=.006); k.quad((.056, -.5, 0), (.056, .5, 0), (.056, .5, 1.5), (.056, -.5, 1.5), "Poster_Film", True)
    for z in (-.035, 1.535): k.box((.085, 1.18, .07), (.0425, 0, z), m, bevel=.012)
    for y in (-.545, .545): k.box((.085, .07, 1.5), (.0425, y, .75), m, bevel=.012)
    k.box((.13, 1.0, .05), (.10, 0, 1.60), m, bevel=.012); k.box((.05, .92, .010), (.125, 0, 1.572), "Lamp_Warm"); k.light("spot", (.17, 0, 1.55), 260, "ffe0b0", 3.2, 75, dir=(-.35, 0, -.94), size=(.8, .05)); done(k, [("a", (2.6, -1.5, .9), (0, 0, .75), 40)])


@job
def table_lamp():
    """Small storm lantern for terrace tables; its light belongs to the map (dress_night.py). Stands on z = 0."""
    k = new("table_lamp"); k.lathe([(0, 0), (.062, 0), (.066, .008), (.060, .020), (.050, .026), (0, .028)], (0, 0, 0), "Trim_Brass", 20); k.lathe([(0, .030), (.030, .030), (.032, .085), (.020, .095), (0, .098)], (0, 0, 0), "Lamp_Warm", 14); [k.tube([(.052 * cos(a), .052 * sin(a), .02), (.052 * cos(a), .052 * sin(a), .155)], .0035, "Trim_Brass", 5) for a in (.4, 1.97, 3.54, 5.11)]
    k.lathe([(.058, .152), (.060, .160), (.030, .188), (.010, .196), (0, .197)], (0, 0, 0), "Trim_Brass", 20); k.tube([(.02 * cos(a), 0, .205 + .02 * sin(a)) for a in np.linspace(0, 6.28, 10)], .003, "Trim_Brass", 5); done(k, [("a", (.6, -.35, .3), (0, 0, .1), 40)])


@job
def uplight():
    """Small round floodlight on the ground that shines into a crown (light: dress_night.py). It leans to +x."""
    k = new("uplight"); m = "Metal_Dark"; k.cyl(.075, .03, (0, 0, .015), m, 16); k.cyl(.018, .10, (0, 0, .07), m, 8); 
    with k.at((0, 0, .17), 0, 12): k.lathe([(0, -.07), (.045, -.07), (.062, -.04), (.068, .055), (.072, .06), (.072, .075), (.058, .075), (.056, .060)], (0, 0, 0), m, 18); k.lathe([(0, .058), (.056, .058), (.056, .062), (0, .062)], (0, 0, 0), "Lamp_Warm", 18)
    done(k, [("a", (.7, -.4, .4), (0, 0, .12), 40)])


for n in (ARGS or list(JOBS)):
    JOBS[n]()
