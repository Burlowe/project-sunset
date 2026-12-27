"""Garden, park, beach and roof objects. Run through heavy.py, see pkit.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from street import *
import veg
_V = dict(REG)                                                                             # ids of the other files: not built from here, but used in the planter


def slat(k, a, b, w, t, mat, up=(0, 0, 1), bevel=.004):
    """Board from a to b, w wide, t thick; up = direction of its flat side."""
    a, b, U = Vector(a), Vector(b), Vector(up); X = (b - a).normalized(); Y = U.cross(X).normalized(); Zv = X.cross(Y); M = Matrix((X, Y, Zv)).transposed().to_4x4(); M.translation = (a + b) / 2; k.stack.append(k.stack[-1] @ M); k.box(((b - a).length, w, t), (0, 0, 0), mat, bevel=bevel); k.stack.pop()


# ------------------------------------------------------------------ garden
@prop("letter_box", "box", "letter box with a round top on a wooden post, red flag, door to +X", brk=True, n=40)
def _(k):
    k.box((.10, .10, 1.10), (-.05, 0, .55), "Pr_WoodWhite", bevel=.01); k.box((.50, .15, .03), (0, 0, 1.115), "Pr_WoodWhite", bevel=.006); slat(k, (-.05, 0, .78), (.17, 0, 1.09), .07, .045, "Pr_WoodWhite", (0, 1, 0)); m = "Metal_White"; o = [(-.085, 0), (.085, 0), (.085, .13)] + [(.085 * C(a), .13 + .085 * S_(a)) for a in range(15, 180, 15)] + [(-.085, .13)]; k.plate([(y, z + 1.132) for y, z in o], -.25, .25, m); k.plate([(y * 1.06, z * 1.03 + 1.128) for y, z in o], .25, .262, m); k.plate([(y * 1.06, z * 1.03 + 1.128) for y, z in o], -.262, -.25, m)
    k.box((.02, .035, .018), (.272, 0, 1.318), "Trim_Chrome", bevel=.004); k.cyl(.012, .010, (.10, -.09, 1.25), "Trim_Chrome", 10, axis="y"); k.box((.014, .006, .17), (.10, -.096, 1.32), "Trim_Red"); k.box((.075, .006, .05), (.069, -.096, 1.385), "Trim_Red")


def wheelie(k, col):
    with k.at((0, 0, 0)):
        P = lambda w, d, z, r=.05, x0=0: [(x0 + sx * (d / 2 - r) + r * C(a0 + 90 * i / 4), sy * (w / 2 - r) + r * S_(a0 + 90 * i / 4), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(5)]
        L = [P(.44, .40, .045, x0=.02), P(.45, .42, .06, x0=.02), P(.56, .56, .96, x0=0), P(.60, .62, .965), P(.60, .62, 1.00), P(.56, .58, 1.00)]; n = len(L[0]); V = [p for l in L for p in l]; k.add(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(L) - 1) for i in range(n)], col, smooth=True); k.add(L[0], [tuple(range(n))[::-1]], col)
        for y in (-.14, 0, .14): k.box((.012, .025, .62), (.258 - .0 + .012, y, .55), col, bevel=.004) if False else slat(k, (.232, y, .14), (.278, y, .86), .025, .012, col, (1, 0, 0))
        T = [P(.61, .66, 1.005, x0=.01), P(.62, .67, 1.02, x0=.01), P(.60, .65, 1.055, x0=.01), P(.44, .46, 1.095, .06), P(.40, .42, 1.10, .06)]; V = [p for l in T for p in l]; k.add(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(T) - 1) for i in range(n)], col, smooth=True); k.add(T[-1], [tuple(range(n))], col); k.add(T[0], [tuple(range(n))[::-1]], col)
        k.pipe([(-.33, -.24, .99), (-.36, -.22, 1.02), (-.36, .22, 1.02), (-.33, .24, .99)], .014, col, 8); [k.box((.10, .04, .07), (-.32, s * .24, .975), col, bevel=.01) for s in (1, -1)]; k.pipe([(-.22, -.27, .10), (-.22, .27, .10)], .012, "Metal_Dark", 8)
        for s in (1, -1): k.lathe([(0, 0), (.095, 0), (.10, .008), (.10, .042), (.095, .05), (0, .05)], (0, 0, 0), "Rubber", 24) if False else [k.cyl(.10, .048, (-.22, s * .262, .10), "Rubber", 26, axis="y"), k.cyl(.055, .054, (-.22, s * .262, .10), "Plastic_Grey", 18, axis="y")]


prop("bin_wheelie_green", "box", "wheelie bin, green", brk=True, n=50)(lambda k: wheelie(k, "Pr_BinGreen"))
prop("bin_wheelie_blue", "box", "wheelie bin, blue", brk=True, n=35)(lambda k: wheelie(k, "Pr_BinBlue"))


@prop("garden_hose", "none", "garden hose on a wall reel (wall = plane x = 0), end lies on the ground", n=30)
def _(k):
    m = "Metal_Dark"; h = "Pr_HoseGreen"; k.box((.012, .24, .26), (.006, 0, .85), m, bevel=.004); k.pipe([(.01, 0, .85), (.24, 0, .85)], .02, m, 10); [k.torus((x, 0, .85), .19, .008, m, 28, 6, "x") for x in (.05, .235)]; [k.pipe([(x, 0, .85), (x, .19 * C(a), .85 + .19 * S_(a))], .006, m, 6) for x in (.05, .235) for a in range(0, 360, 60)]
    for ly in range(2): N = 7 * 26; k.pipe([(.068 + .15 * ((i / N) if ly == 0 else 1 - i / N), (.118 + ly * .024) * C(360 * i / 26), .85 + (.118 + ly * .024) * S_(360 * i / 26)) for i in range(N)], .0115, h, 7)
    k.pipe(bez((.14, .142, .85), (.15, .16, .4), (.16, .12, .012), (.35, .25, .012), 14) + bez((.35, .25, .012), (.65, .45, .012), (.75, -.25, .012), (.45, -.30, .012), 16)[1:] + bez((.45, -.30, .012), (.10, -.36, .012), (.35, -.62, .012), (.80, -.50, .012), 16)[1:], .0115, h, 8); k.lathe([(.013, 0), (.017, .01), (.017, .05), (.011, .06), (.009, .11), (.014, .12), (0, .12)], (0, 0, 0), "Trim_Brass", 12) if False else k.pipe([(.80, -.50, .014), (.93, -.468, .016)], [.017, .010], "Trim_Brass", 10)
    k.pipe([(.0, -.30, .62), (.07, -.30, .62), (.085, -.30, .60), (.085, -.30, .56)], .011, "Trim_Brass", 10); k.cyl(.022, .012, (.045, -.30, .632), "Trim_Red", 12); k.pipe([(.045, -.30, .62), (.045, -.30, .64)], .006, "Trim_Brass", 6)


@prop("pool_ladder", "none", "pool ladder: origin on the pool edge, water to +X, three steps below", n=16)
def _(k):
    c = "Trim_Chrome"
    for s in (1, -1): y = s * .25; k.pipe([(-.42, y, 0), (-.42, y, .58)] + [(-.42 + .22 * (1 - C(a)), y, .58 + .20 * S_(a)) for a in range(18, 91, 18)] + [(-.10, y, .775), (.02, y, .72), (.09, y, .60), (.11, y, .40), (.11, y, -1.15), (.06, y, -1.22), (.0, y, -1.23)], .0215, c, 14); k.lathe([(.05, 0), (.048, .012), (.024, .03)], (-.42, y, 0), c, 18)
    for z in (-.30, -.60, -.90): k.box((.09, .47, .03), (.125, 0, z), c, bevel=.01); [k.box((.075, .012, .004), (.125, y, z + .016), "Plastic_Grey") for y in [-.18 + i * .045 for i in range(9)]]


@prop("pool_chair", "box", "sun lounger with a white frame and thick cushion, back raised, head at -X, 2.0 m", brk=False, n=90)
def _(k):
    m = "Metal_White"; h = .32; k.pipe([(-.38, .31, h), (1.0, .31, h), (1.0, -.31, h), (-.38, -.31, h)], .017, m, 10); b = lambda t, y, o=0: (-.38 - .68 * t * C(48) - o * S_(48), y, h + .68 * t * S_(48) - o * C(48) * -1)
    k.pipe([b(0, .31), b(1, .31), b(1, -.31), b(0, -.31)], .017, m, 10)
    for x in (-.62, .72):
        for s in (1, -1): k.pipe([(x, s * .31, h), (x - .02, s * .33, .0)], .016, m, 10); k.cyl(.02, .015, (x - .02, s * .33, 0), "Plastic_Black", 10)
        k.pipe([(x, .31, .14), (x, -.31, .14)], .011, m, 8)
    k.pipe([(-.38, .31, h), (-.86, .31, h)], .014, m, 8); k.pipe([(-.38, -.31, h), (-.86, -.31, h)], .014, m, 8); [k.pipe([(-.80, s * .29, h), b(.72, s * .29)], .010, m, 8) for s in (1, -1)]
    for i in range(9): x = -.32 + i * .155; k.box((.07, .60, .008), (x, 0, h + .012), "Fabric_White")
    F = "Fabric_White"
    for i in range(3): k.box((.445, .58, .095), (-.145 + i * .455, 0, h + .072), F, bevel=.04); k.box((.40, .588, .012), (-.145 + i * .455, 0, h + .072), "Fabric_Teal", bevel=.004)
    with k.at((-.385, 0, h + .02), 0, 48 - 180 + 0):
        pass
    with k.at((-.38, 0, h + .015), 180, -48): k.box((.70, .58, .095), (.36, 0, .062), F, bevel=.04); k.box((.65, .588, .012), (.36, 0, .062), "Fabric_Teal", bevel=.004); k.box((.17, .46, .10), (.60, 0, .14), "Fabric_Teal", bevel=.045)


def canopy(k, R, z, rise, n, mat, val=.16, sag=.05, rib="Pr_Teak"):
    """Umbrella roof with n fields, hanging fringe and wooden ribs below."""
    m = 7; q = 8; N = n * q; V, Fc, U = [], [], []
    def pt(r, i): a = 360 * i / N; f = (i % q) / q; e = math.sin(f * PI); R_ = r * R * (1 - .035 * e * r); return (R_ * C(a), R_ * S_(a), z + rise * (1 - r)**1.12 * (1 - .10 * r) - sag * e * r * .7)
    for j in range(m + 1): V += [pt(max(.012, j / m), i) for i in range(N)]
    F = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(m) for i in range(N)]; uv = lambda j, i: (2 * PI * R * i / N, j / m * R); UV = [[uv(j, i), uv(j + 1, i), uv(j + 1, i + 1), uv(j, i + 1)] for j in range(m) for i in range(N)]; k.add(V, F, mat, UV, True); k.add([(x, y, w - .004) for x, y, w in V], [f[::-1] for f in F], mat, [u[::-1] for u in UV], True); E = V[-N:]; S = 3
    def drop(i): f = (i % q) / q; return val * (.72 + .28 * abs(math.sin(f * PI * 2)))
    W = [(x * (1.0 + .004), y * 1.004, w) for x, y, w in E] + [(E[i][0] * 1.006, E[i][1] * 1.006, E[i][2] - drop(i)) for i in range(N)]; G = [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)]; UW = [[(2 * PI * R * i / N, .2), (2 * PI * R * i / N, 0), (2 * PI * R * (i + 1) / N, 0), (2 * PI * R * (i + 1) / N, .2)] for i in range(N)]; k.add(W, G, mat, UW, True); k.add([(x * .997, y * .997, w) for x, y, w in W], [g[::-1] for g in G], mat, [u[::-1] for u in UW], True)
    for i in range(n): a = 360 * i / n; e = pt(1, i * q); k.pipe([(0.03 * C(a), .03 * S_(a), z + rise - .05), ((e[0]) * .55, e[1] * .55, pt(.55, i * q)[2] - .02), (e[0] * .985, e[1] * .985, e[2] - .012)], .009, rib, 6); k.pipe([(.04 * C(a), .04 * S_(a), z - .10), (e[0] * .55, e[1] * .55, pt(.55, i * q)[2] - .025)], .007, rib, 6)


def cafe_umbrella(k, mat):
    k.cyl(.024, 2.55, (0, 0, .05), "Pr_Teak", 16); canopy(k, 1.40, 2.10, .50, 8, mat, .15); k.lathe([(.04, 0), (.045, .02), (.045, .07), (.03, .09)], (0, 0, 1.96), "Trim_Brass", 16); k.lathe([(.05, 0), (.03, .03), (.035, .06), (.018, .10), (0, .13)], (0, 0, 2.585), "Pr_Teak", 14); k.lathe([(0, 0), (.27, 0), (.275, .02), (.27, .055), (.22, .075), (.06, .085), (.045, .10), (.045, .32), (.038, .33), (.026, .33)], (0, 0, 0), "Concrete_White", 32); k.pipe([(.045, 0, .24), (.085, 0, .24)], .008, "Trim_Brass", 8); k.pipe([(.085, -.03, .24), (.085, .03, .24)], .008, "Trim_Brass", 8)


for _c, _m in dict(white="Fabric_White", teal="Fabric_Teal", coral="Fabric_Coral").items(): prop("umbrella_" + _c, "box", f"cafe umbrella 2.8 m, {_c}, wooden pole, stone foot", n=60 if _c == "white" else 24)((lambda m: lambda k: cafe_umbrella(k, m))(_m))


def chair(k, m="Metal_White", seat="Fabric_Teal"):
    """Garden chair, front to +X."""
    r = .011
    for s in (1, -1): k.pipe([(.24, s * .23, 0), (.225, s * .225, .44), (.20, s * .235, .64), (.10, s * .25, .665), (-.20, s * .235, .655)], r, m, 8); k.pipe([(-.27, s * .22, 0), (-.215, s * .215, .43), (-.24, s * .215, .62), (-.315, s * .20, .88)], r, m, 8); k.cyl(.013, .012, (.24, s * .23, 0), "Plastic_Black", 8); k.cyl(.013, .012, (-.27, s * .22, 0), "Plastic_Black", 8)
    k.pipe([(-.315, .20, .88), (-.335, .10, .925), (-.335, -.10, .925), (-.315, -.20, .88)], r, m, 8); k.pipe([(.225, .225, .43), (.225, -.225, .43), (-.215, -.215, .43), (-.215, .215, .43)], r, m, 8, closed=True)
    for i in range(7): y = -.15 + i * .05; k.pipe([(-.222, y, .44), (-.243, y, .62), (-.315 - .02 * C(y * 300), y, .885 + .035 * C(y * 400))], .006, m, 6)
    for i in range(8): x = -.18 + i * .055; k.pipe([(x, -.215, .435), (x, .215, .435)], .006, m, 6)
    if seat: k.box((.42, .42, .055), (.005, 0, .468), seat, bevel=.024)


def table(k, r=.50, m="Metal_White", h=.73):
    k.lathe([(0, h - .02), (r - .02, h - .02), (r, h - .01), (r, h + .006), (r - .012, h + .014), (0, h + .014)], (0, 0, 0), m, 40); k.lathe([(.045, .10), (.03, .14), (.028, .55), (.05, .66), (.16, h - .02)], (0, 0, 0), m, 20)
    for i in range(4):
        with k.at(yaw=45 + 90 * i): k.pipe(bez((.03, 0, .16), (.10, 0, .16), (.20, 0, .08), (.36, 0, .012), 8), [.018] * 6 + [.015, .014, .013], m, 8); k.cyl(.02, .012, (.36, 0, 0), "Plastic_Black", 10)


@prop("patio_set", "mesh", "round table with four chairs, 2.2 m", brk=True, n=40)
def _(k):
    table(k)
    for i, a in enumerate((4, 88, 183, 275)):
        with k.at((.80 * C(a), .80 * S_(a), 0), a + 180 + (-6, 8, 3, -9)[i]): chair(k)
    k.lathe([(0, .745), (.035, .745), (.045, .75), (.06, .79), (.062, .85), (.05, .88), (.045, .90)], (.08, -.05, 0), "Trim_Coral", 18)
@prop("patio_chair", "box", "single white garden chair, front to +X", brk=True, n=60)
def _(k): chair(k)
@prop("patio_table", "box", "small round metal table, 80 cm", brk=True, n=30)
def _(k): table(k, .40)


# ------------------------------------------------------------------ park
@prop("playground", "mesh", "playground: tower with roof, slide, climbing wall, bridge, second tower, swings; 9.4 x 6.3 m", n=2)
def _(k):
    P, T, Y, W = "Pr_PlasticPink", "Pr_PlasticTeal", "Plastic_Yellow", "Pr_Teak"; st = "Metal_Teal"
    def tower(x, y, h, roof, col):
        for sx in (1, -1):
            for sy in (1, -1): H = h + (1.95 if roof else 1.05); k.cyl(.055, H, (x + sx * .65, y + sy * .65, 0), st, 16); k.ball((x + sx * .65, y + sy * .65, H), .062, Y, 14, 6, 0, 1)
        k.box((1.30, 1.30, .06), (x, y, h - .03), W, bevel=.008); [k.box((1.3, .10, .10), (x, y + s * .6, h - .11), st) for s in (1, -1)]
        if roof:
            z = h + 1.75; e = .92; a = [(x + sx * e, y + sy * e, z) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; t = (x, y, z + .72)
            for i in range(4): p, q = Vector(a[i]), Vector(a[(i + 1) % 4]); tt = Vector(t); k.add([p, q, tt], [(0, 1, 2)], col); k.add([v - Vector((0, 0, .03)) for v in (p, q, tt)], [(2, 1, 0)], col); k.pipe([p, q], .03, col, 8); k.pipe([p, tt], .028, Y, 8)
            k.ball(t, .09, Y, 16, 10)
    def panel(x, y, yaw, h, col, kind=0):
        with k.at((x, y, h), yaw):
            o = rrect(1.16, .72, .10, .46, 5); k.plate(o, -.018, .018, col); 
            if kind: [k.cyl(.13, .045, (0, s * .28, .48), Y if col != Y else T, 24, axis="x") for s in (1, -1)]; k.cyl(.07, .05, (0, 0, .30), P if col != P else T, 20, axis="x")
            [k.cyl(.02, .06, (0, s * .60, z), st, 8, axis="y") for s in (1, -1) for z in (.2, .72)]
    tower(-2.2, 0, 1.5, True, P); tower(.6, 0, 1.2, True, T); panel(-2.2, .65, 90, 1.5, T, 1); panel(-2.85, 0, 180, 1.5, Y, 1); panel(.6, .65, 90, 1.2, P, 1)
    n = 9                                                                                                                                                    # arched bridge
    for i in range(n): t = (i + .5) / n; x = -1.55 + 1.5 * t; k.box((.150, 1.10, .035), (x, 0, 1.5 - .3 * t + .10 * math.sin(t * PI) - .02), W, bevel=.006)
    for s in (1, -1): [k.pipe([(-1.55 + 1.5 * t, s * .60, 1.5 - .3 * t + .10 * math.sin(t * PI) + h) for t in [i / 8 for i in range(9)]], .02, st, 8) for h in (.05, .80)]; [k.pipe([(-1.55 + 1.5 * t, s * .60, 1.5 - .3 * t + .10 * math.sin(t * PI) + .05), (-1.55 + 1.5 * t, s * .60, 1.5 - .3 * t + .10 * math.sin(t * PI) + .80)], .010, st, 6) for t in [i / 9 for i in range(1, 9)]]
    pth = bez((1.22, 0, 1.22), (1.9, 0, 1.18), (2.6, 0, .28), (3.65, 0, .30), 20); w = .27; prof = [(-w - .03, .20), (-w - .03, .235), (-w + .01, .235), (-w + .03, .05), (-w + .09, .0), (w - .09, 0), (w - .03, .05), (w - .01, .235), (w + .03, .235), (w + .03, .20), (w + .0, -.02), (w - .08, -.045), (-w + .08, -.045), (-w, -.02)]; k.sweep(prof[::-1] if False else prof, pth, Y, smooth=True)                                      # slide
    [k.cyl(.035, .30 if x > 3 else .60, (x, 0, 0), st, 12) for x in (2.35, 3.45)]
    with k.at((-2.2, -.68, 0), -90):                                                                                                                        # climbing wall, leaning
        with k.at((0, 0, 0), 0, -20): k.box((.05, 1.15, 1.66), (.56, 0, .80), Y, bevel=.02); g = np.random.default_rng(9); [k.ball((.60, y + g.normal() * .05, z), (.045, .055, .035), (P, T, "Plastic_Blue", "Plastic_Red")[(i + j) % 4], 12, 8) for i, z in enumerate(np.linspace(.2, 1.45, 6)) for j, y in enumerate((-.38, -.05, .32))]
    for i in range(5): k.box((.24, 1.0, .05), (.6, -.78 - .24 * (4 - i) * 0 - .22 * i, 1.2 - .22 * (i + 1)), W, yaw=90, bevel=.008)
    for s in (1, -1): slat(k, (.6 + s * .52, -.66, 1.14), (.6 + s * .52, -1.86, .06), .16, .04, st, (1, 0, 0)); k.pipe([(.6 + s * .55, -.66, 1.95), (.6 + s * .55, -1.75, .95), (.6 + s * .55, -1.80, .10)], .02, Y, 8)
    y0 = 3.1                                                                                                                                                  # swings
    for x in (-3.3, 1.0): [k.pipe([(x, y0, 2.35), (x + (.0), y0 + s * .95, 0)], .045, st, 14) for s in (1, -1)]; k.pipe([(x, y0 - .52, 1.05), (x, y0 + .52, 1.05)], .025, st, 10); k.ball((x, y0, 2.36), .085, Y, 14, 10)
    k.pipe([(-3.3, y0, 2.36), (1.0, y0, 2.36)], .05, P, 16)
    for x, sw in ((-2.45, .10), (-1.15, -.06), (.15, .0)):
        a = math.asin(sw) if sw else 0; q = Vector((0, math.sin(a), -math.cos(a))) * 1.82; k.box((.44, .20, .035), Vector((x, y0, 2.36)) + q, "Rubber", bevel=.014)
        for s in (1, -1): p0 = Vector((x + s * .20, y0, 2.31)); p1 = Vector((x + s * .20, y0, 2.36)) + q; k.pipe([p0, p1], .0065, "Trim_Chrome", 6); k.torus(p0, .022, .006, "Trim_Chrome", 12, 5, "x")


@prop("basketball_hoop", "box", "basketball hoop, rim 3.05 m, board looks to +X; origin at the pole", n=4)
def _(k):
    m = "Metal_Dark"; k.box((.42, .42, .03), (0, 0, .015), m, bevel=.005); bolts(k, .24, .03, 4, s=.02); k.pipe([(0, 0, .02), (0, 0, 2.75), (.10, 0, 3.05), (.42, 0, 3.22), (1.10, 0, 3.24)], .075, m, 18); k.pipe([(.04, 0, 2.3), (1.10, 0, 3.02)], .035, m, 10); X = 1.20; [k.box((.06, .06, .50), (X - .06, s * .28, 3.24), m) for s in (1, -1)]; k.box((.06, .62, .06), (X - .06, 0, 3.24), m); k.box((.06, .62, .06), (X - .06, 0, 3.04), m); k.box((.045, 1.80, 1.05), (X, 0, 3.42), "Trim_White", bevel=.008)
    f = X + .0245
    for w, h, z, t, c in ((1.72, .97, 3.42, .05, "Trim_Red"), (.61, .46, 3.31, .05, "Trim_Red")): [k.quad((f, -w / 2, z + s * h / 2 - t / 2), (f, w / 2, z + s * h / 2 - t / 2), (f, w / 2, z + s * h / 2 + t / 2), (f, -w / 2, z + s * h / 2 + t / 2), c) for s in (1, -1)]; [k.quad((f, s * w / 2 - t / 2, z - h / 2), (f, s * w / 2 + t / 2, z - h / 2), (f, s * w / 2 + t / 2, z + h / 2), (f, s * w / 2 - t / 2, z + h / 2), c) for s in (1, -1)]
    c = (X + .15 + .23, 0, 3.05); k.torus(c, .234, .009, "Plastic_Orange", 40, 8); k.box((.16, .20, .012), (X + .09, 0, 3.045), "Plastic_Orange", bevel=.003); k.box((.012, .20, .14), (X + .03, 0, 3.0), "Plastic_Orange", bevel=.003); [k.pipe([(X + .03, s * .09, 2.95), (X + .24, s * .18, 3.045)], .007, "Plastic_Orange", 6) for s in (1, -1)]
    n = 12; Rz = lambda z: .226 - .10 * (1 - (1 - (3.05 - z) / .42)**2); lv = [3.045 - .42 * j / 6 for j in range(7)]                                                         # net
    for j in range(6):
        for i in range(n):
            for s in (1, -1): a0, a1 = 360 / n * (i + .5 * (j % 2)), 360 / n * (i + .5 * (j % 2) + .5 * s); k.pipe([(c[0] + Rz(lv[j]) * C(a0), Rz(lv[j]) * S_(a0), lv[j]), (c[0] + Rz(lv[j + 1]) * C(a1), Rz(lv[j + 1]) * S_(a1), lv[j + 1])], .0032, "Trim_White", 4, caps=False)


@prop("picnic_table", "box", "wooden picnic table with two benches, 1.9 m along Y", brk=True, n=18)
def _(k):
    w = "Pr_Teak"; L = 1.9; [k.box((.140, L, .040), (-.30 + i * .15, 0, .745), w, bevel=.006) for i in range(5)]; [k.box((.135, L, .040), (s * (.66 + e * .145), 0, .445), w, bevel=.006) for s in (1, -1) for e in (0, 1)]
    for y in (-.62, .62):
        for s in (1, -1): slat(k, (s * .28, y, .72), (s * .72, y, .0), .09, .045, w, (0, 1, 0)); 
        k.box((1.66, .045, .09), (0, y + .045, .38), w, bevel=.005); k.box((.70, .045, .09), (0, y + .045, .68), w, bevel=.005); slat(k, (0, y * .95, .68), (0, y * .18, .40), .07, .04, w, (1, 0, 0)); [k.cyl(.010, .008, (x, y + .072, z), "Trim_Aluminium", 8, axis="y") for x, z in ((.30, .68), (-.30, .68), (.49, .38), (-.49, .38))]


@prop("bandstand", "mesh", "bandstand for the park, 9 m, eight columns, steps to +X, strings of lights", n=1)
def _(k):
    n = 8; R = 4.35; a = lambda i: 22.5 + 45 * i; O = lambda r, z: [(r * C(a(i)), r * S_(a(i)), z) for i in range(n)]; O2 = lambda r: [(r * C(a(i)), r * S_(a(i))) for i in range(n)]; W, S1 = "Pr_WoodWhite", "Trim_White"; z0 = .85
    k.prism(O2(4.42), 0, .14, "Concrete_White", bevel=.03); k.prism(O2(4.32), .14, .72, "Brick_White"); k.prism(O2(4.50), .72, z0, "Concrete_White", bevel=.03); k.prism(O2(4.30), z0, z0 + .012, "Wood_Deck")
    for i in range(n):
        p, q = Vector((*O2(4.33)[i], .43)), Vector((*O2(4.33)[(i + 1) % n], .43)); d = q - p; yaw = math.degrees(math.atan2(d.y, d.x)); [k.box((.42, .04, .36), p + d * (j + .5) / 5 + Vector((0, 0, 0)), S1, yaw=yaw, bevel=.012) for j in range(5)] if i != 7 else None
    for i in range(5): k.box((.34 * (5 - i), 2.6, z0 / 5), (4.12 + .34 * (5 - i) / 2 - .02, 0, z0 / 5 * (i + .5)), "Concrete_White", bevel=.012)
    for s in (1, -1): k.box((1.75, .22, .50), (4.95, s * 1.42, .25), "Concrete_White", bevel=.02); k.box((.34, .34, 1.05), (5.75, s * 1.42, .52), "Concrete_White", bevel=.02); k.ball((5.75, s * 1.42, 1.19), .15, "Concrete_White", 20, 12); k.pipe([(4.05, s * 1.42, 1.78), (5.70, s * 1.42, 1.02)], .03, "Trim_Brass", 12)
    H = z0 + 3.05; Rc = 4.0
    for i in range(n):
        x, y = Rc * C(a(i)), Rc * S_(a(i))
        with k.at((x, y, 0), a(i)): k.box((.34, .34, .10), (0, 0, z0 + .05), S1, bevel=.015); k.lathe([(.15, z0 + .10), (.155, z0 + .14), (.12, z0 + .18), (.115, z0 + 1.0), (.13, z0 + 1.02), (.13, z0 + 1.06), (.105, z0 + 1.09), (.085, H - .30), (.10, H - .28), (.10, H - .24), (.085, H - .22), (.12, H - .12), (.16, H - .08), (.16, H)], (0, 0, 0), S1, 24)
        p, q = Vector((x, y, 0)), Vector((Rc * C(a(i + 1)), Rc * S_(a(i + 1)), 0)); d = q - p; L = d.length; yaw = math.degrees(math.atan2(d.y, d.x))
        with k.at(p, yaw):
            k.box((L, .20, .30), (L / 2, 0, H + .15), S1, bevel=.012); k.box((L, .26, .05), (L / 2, 0, H + .325), S1, bevel=.012)
            for s in (0, 1):                                                                                                                                 # fretwork brackets
                X = lambda t: t if s == 0 else L - t; k.pipe([(X(.10), 0, H - .75), (X(.16), 0, H - .45), (X(.38), 0, H - .16), (X(.75), 0, H - .04)], .022, S1, 8); [k.torus((X(xx), 0, zz), rr, .012, S1, 20, 6, "y") for xx, zz, rr in ((.20, H - .16, .10), (.42, H - .085, .05), (.13, H - .36, .055))]
            for j in range(int(L / .14)): xx = .15 + j * .14; k.box((.10, .018, .09), (xx, -.10 if True else 0, H - .03), S1, bevel=.005)
            if i != 7:
                k.box((L - .2, .09, .06), (L / 2, 0, z0 + .96), S1, bevel=.015); k.box((L - .2, .06, .05), (L / 2, 0, z0 + .16), S1, bevel=.01); nb = int((L - .3) / .155)
                for j in range(nb): k.lathe([(.022, .18), (.022, .24), (.036, .29), (.045, .38), (.030, .50), (.018, .58), (.026, .62), (.018, .66), (.030, .76), (.022, .86), (.022, .94)], (.2 + (L - .4) * (j + .5) / nb, 0, z0), S1, 10)
            sg = [(L * t, -.02, H - .10 - .30 * 4 * t * (1 - t)) for t in [u / 16 for u in range(17)]]; k.pipe(sg, .006, "Plastic_Black", 5); [(k.cyl(.012, .03, (x_, y_, z_ - .035), "Plastic_Black", 8), k.ball((x_, y_, z_ - .062), .026, "Lamp_Warm", 10, 8)) for x_, y_, z_ in sg[1:-1]]
    prof = [(4.95, H + .28), (4.98, H + .33), (4.92, H + .40), (4.30, H + .62), (3.30, H + 1.12), (2.30, H + 1.78), (1.55, H + 2.30), (1.20, H + 2.52)]
    for (r0, za), (r1, zb) in zip(prof, prof[1:]): A, B = O(r0, za), O(r1, zb); k.add(A + B, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "Metal_Teal" if zb > H + .41 else S1)
    k.add(O(4.94, H + .285) + O(1.2, H + .55), [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], "Wood_White"); k.add(O(1.2, H + .55), [tuple(range(n))[::-1]], "Wood_White"); [k.pipe([(r * C(a(i)), r * S_(a(i)), z + .02) for r, z in prof[2:]], .035, S1, 8) for i in range(n)]
    [k.pipe([Vector(p) * 1.0 for p in (O(4.97, H + .33)[i], O(4.97, H + .33)[(i + 1) % n])], .04, S1, 8) for i in range(n)]; zc = H + 2.50; k.prism(O2(1.22), zc, zc + .12, S1, bevel=.03)                                               # cupola
    for i in range(n): k.box((.09, .09, .62), (.98 * C(a(i)), .98 * S_(a(i)), zc + .42), S1, yaw=a(i), bevel=.01); p, q = Vector(O(.96, zc + .42)[i]), Vector(O(.96, zc + .42)[(i + 1) % n]); d = q - p; [slat(k, p + Vector((0, 0, h)), q + Vector((0, 0, h)), .07, .012, S1, (C(a(i) + 22.5), S_(a(i) + 22.5), .8)) for h in (-.22, -.10, .02, .14, .26)]
    pc = [(1.36, zc + .72), (1.38, zc + .78), (1.12, zc + .92), (.72, zc + 1.22), (.40, zc + 1.62), (.16, zc + 1.92), (.05, zc + 2.05)]
    for (r0, za), (r1, zb) in zip(pc, pc[1:]): A, B = O(r0, za), O(r1, zb); k.add(A + B, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "Metal_Teal")
    k.add(O(1.36, zc + .72), [tuple(range(n))[::-1]], S1); k.lathe([(.05, zc + 2.0), (.09, zc + 2.06), (.04, zc + 2.12), (.11, zc + 2.22), (.04, zc + 2.33), (.02, zc + 2.6), (0, zc + 2.85)], (0, 0, 0), "Trim_Brass", 20); k.lathe([(.02, H + .50), (.20, H + .46), (.22, H + .40), (.12, H + .30), (0, H + .28)][::-1], (0, 0, 0), "Lamp_Warm", 24)
    k.light("point", (0, 0, H + .1), lumens=3600, color="ffcf94", radius=11); k.point("stage", 0, 0, z0, 0); k.point("door", 6.4, 0, 0, 180)


# ------------------------------------------------------------------ rocks and beach
def rock(k, r, seed, flat=.7, det=5, amp=.32, mat="Rock_Coral", sink=.30):
    """Weathered limestone: noise-shaped ball with flat broken faces."""
    from mathutils import noise as N; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=det, radius=1); g = np.random.default_rng(seed); o = Vector(g.uniform(-50, 50, 3).tolist()); cuts = [(Vector(v).normalized(), d) for v, d in zip(g.normal(size=(9, 3)).tolist(), g.uniform(.62, .92, 9))]; S = Vector((r * g.uniform(.95, 1.25), r * g.uniform(.75, 1.0), r * flat))
    for v in bm.verts:
        p = v.co.normalized(); d = 1 + amp * N.fractal(p * 1.1 + o, 1.0, 2.0, 4) 
        for n, c in cuts: q = p.dot(n) * d; d = d - max(0, q - c) * .80 / max(.3, p.dot(n)) if q > c else d
        h = N.voronoi(p * 4.2 + o)[0]; d += .045 * N.fractal(p * 6 + o, 1.0, 2.0, 3) - .05 * max(0, .32 - h[0]) * 2 - .012 * max(0, .5 - N.voronoi(p * 13 + o)[0][0]) * 2; v.co = Vector((p.x * d * S.x, p.y * d * S.y, p.z * d * S.z))
    z = min(v.co.z for v in bm.verts); H = max(v.co.z for v in bm.verts) - z; bm.verts.index_update(); k.add([v.co - Vector((0, 0, z + H * sink)) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, smooth=True); bm.free()


for _i, (_r, _s, _f, _d, _n) in enumerate(((.32, 3, .72, 4, 160), (.62, 8, .62, 5, 110), (1.05, 21, .70, 5, 70), (1.55, 34, .55, 5, 40), (1.25, 61, .85, 5, 30))): prop(f"rock_{_i + 1}", "hull", f"weathered limestone rock, about {2 * _r:.1f} m", n=_n)((lambda r, s, f, d: lambda k: rock(k, r, s, f, d))(_r, _s, _f, _d))


def drift(k, L, r, seed, br):
    g = np.random.default_rng(seed); n = 26; t = np.linspace(0, 1, n); y = np.cumsum(g.normal(size=n)) * .012 * L; y -= np.linspace(y[0], y[-1], n); P = [(L * (a - .5), b + .10 * L * math.sin(a * 3), r * .75 + .05 * L * abs(a - .45)**1.5 + .012 * math.sin(a * 20)) for a, b in zip(t, y)]
    def limb(P, R, seg=14):
        k.pipe(P, R, "Pr_Driftwood", seg)
    limb(P, [r * (.55 + .5 * math.sin(PI * min(1, .25 + a * .8))) * (1 + .07 * g.normal()) * (1 if a < .96 else .6) for a in t])
    for i in range(br): q = int(g.uniform(.2, .85) * n); p = Vector(P[q]); a = g.uniform(-70, 70) + (180 if i % 2 else 0); l = L * g.uniform(.12, .32); e = g.uniform(15, 50); d = Vector((C(a) * C(e) * .4, S_(a) * C(e) if i % 2 == 0 else S_(a + 40) * C(e), S_(e))).normalized(); limb([p + d * l * u + Vector((0, 0, .05 * l * math.sin(u * 5))) for u in np.linspace(0, 1, 7)], [r * .5 * (1 - .75 * u) for u in np.linspace(0, 1, 7)], 9)
prop("driftwood_1", "hull", "bleached driftwood trunk, 2.6 m", n=30)(lambda k: drift(k, 2.6, .13, 4, 5))
prop("driftwood_2", "none", "driftwood branch, 1.3 m", n=50)(lambda k: drift(k, 1.3, .045, 9, 4))


@prop("shells", "none", "handful of shells and a starfish on 80 cm", n=130)
def _(k):
    g = np.random.default_rng(6); cols = ("Pr_Shell", "Pr_ShellPink", "Trim_Cream")
    def scallop(s, m):
        nr, na = 7, 34; V, F = [], []
        for i in range(nr):
            for j in range(na + 1): t = i / (nr - 1); a = -72 + 144 * j / na; rib = 1 + .045 * math.cos(j / na * 2 * PI * 11) * t; R = s * t * rib * (1 - .10 * abs(a / 72)**3); V.append((R * C(a), R * S_(a), s * .30 * (1 - (2 * t - .85)**2 * .75) * (C(a * .9)) * rib))
        for i in range(nr - 1): F += [(i * (na + 1) + j, (i + 1) * (na + 1) + j, (i + 1) * (na + 1) + j + 1, i * (na + 1) + j + 1) for j in range(na)]
        k.add(V, F, m, smooth=True); k.add(V, [f[::-1] for f in F], m, smooth=True); k.box((s * .22, s * .55, s * .07), (s * .03, 0, s * .05), m, bevel=s * .02)
    def spiral(s, m): n = 70; k.pipe([(s * 2.1 * t - s, s * .55 * (1 - t)**1.1 * C(t * 1900), s * .55 * (1 - t)**1.1 * S_(t * 1900) + s * .55) for t in [i / n for i in range(n)]], [s * .36 * (1 - i / n)**1.05 + .0004 for i in range(n)], m, 9)
    for i in range(15):
        a, r = i * 137.5, .40 * math.sqrt((i + .5) / 15); 
        with k.at((r * C(a), r * S_(a), 0), g.uniform(0, 360), g.uniform(-14, 14), g.uniform(-14, 14)): (scallop if i % 3 else spiral)(float(g.uniform(.022, .042)) * (1 if i % 3 else .75), cols[i % 3])
    with k.at((.16, -.20, .004), 25):
        for i in range(5): k.pipe([(0, 0, .010), (.05 * C(72 * i), .05 * S_(72 * i), .012), (.095 * C(72 * i + 6), .095 * S_(72 * i + 6), .005)], [.024, .015, .004], "Trim_Coral", 9, squash=.55)
        k.ball((0, 0, .010), (.026, .026, .013), "Trim_Coral", 14, 8)


@prop("sandcastle", "none", "sandcastle with four towers, shells and a paper flag, 1.1 m", brk=True, n=14)
def _(k):
    m = "Pr_SandWet"; g = np.random.default_rng(3); jr = lambda a: a * (1 + .02 * g.normal()); k.lathe([(.66, -.02), (.60, .02), (.52, .055), (.44, .075), (0, .08)], (0, 0, 0), m, 40)
    def tw(x, y, r, h, z=.06):
        k.lathe([(jr(r * 1.18), z), (jr(r * 1.05), z + h * .3), (jr(r * .98), z + h * .7), (r * .93, z + h * .86), (r * 1.10, z + h * .90), (r * 1.10, z + h), (r * .78, z + h), (r * .76, z + h * .93), (0, z + h * .92)], (x, y, 0), m, 28); [k.box((r * .34, r * .34, r * .32), (x + r * .95 * C(a), y + r * .95 * S_(a), z + h + r * .13), m, yaw=a, bevel=.006) for a in range(0, 360, 45)]
    for sx in (1, -1):
        for sy in (1, -1): tw(sx * .27, sy * .27, .085, .26)
    tw(0, 0, .13, .42)
    for i in range(4):
        with k.at(yaw=90 * i): k.box((.06, .44, .16), (.27, 0, .14), m, bevel=.012, taper=.9); [k.box((.05, .04, .035), (.27, -.16 + j * .08, .235), m, bevel=.005) for j in range(5)]
    k.box((.012, .09, .11), (.306, 0, .125), "Pr_TeakDark", bevel=.004); [k.ball((.29 + .0 * g.random(), y, .19), (.010, .016, .013), "Pr_Shell", 10, 6) for y in (-.13, .13)]; k.pipe([(0, 0, .45), (0, 0, .72)], .004, "Pr_Teak", 6); k.cloth(lambda u, v: (.004 + .012 * math.sin(u * 6), .13 * u, .61 + .10 * v + (.5 - v) * .10 * u), 8, 3, "Trim_Red"); [k.ball((.55 * C(a), .55 * S_(a), .05), (.02, .02, .012), "Pr_Shell", 10, 6) for a in range(10, 350, 38)]
    with k.at((.62, .42, 0), 30): k.lathe([(.075, 0), (.10, .17), (.106, .172), (.106, .18), (.096, .18), (.072, .008), (0, .008)], (0, 0, 0), "Plastic_Red", 26); k.torus((0, 0, .175), .10, .004, "Plastic_Yellow", 20, 6, "x", (0, 180)); k.pipe([(.20, .02, .012), (.36, .05, .012)], .010, "Plastic_Yellow", 8); k.box((.09, .075, .008), (.41, .06, .012), "Plastic_Yellow", yaw=17, bevel=.003)


@prop("seaweed_line", "none", "line of washed-up seaweed, 4 m along Y", n=90)
def _(k):
    g = np.random.default_rng(12); n = 1500; q = g.uniform(-2, 2, n); w = .16 * (1 - (abs(q) / 2)**4) * (1 + .5 * np.sin(q * 3.1)); x = .14 * np.sin(q * 1.7) + g.normal(size=n) * w; z = np.abs(g.normal(size=n)) * .030 * np.exp(-(((x - .14 * np.sin(q * 1.7)) / .14)**2)) + .003; a = g.uniform(0, 6.3, n); D = np.stack([np.cos(a), np.sin(a), g.uniform(-.1, .30, n)], 1); c = g.choice([14, 15, 8, 9, 15], n); u0, u1 = veg.pc(c)
    veg.strips(k, np.stack([x, q, z], 1), D, np.tile([0, 0, 1.], (n, 1)), g.uniform(.07, .24, n), g.uniform(.006, .017, n), "Foliage_Blade", u0, u1, [(0, .5), (.3, 1), (.65, .8), (1, .2)], grav=.35, mid=False, fold=0, R0=0, R1=.02, G=g.random(n), B0=.30, B1=.62, twist=g.normal(size=n) * 1.2); m = 420; q = g.uniform(-1.9, 1.9, m); veg.ball(k, np.stack([.14 * np.sin(q * 1.7) + g.normal(size=m) * .09, q, g.uniform(.008, .04, m)], 1), .0055, "Foliage_Blade", (veg.pc(9)[0], .3, veg.pc(9)[1], .8), 6, 4, 0, 0, .7)


def towel(k, sign):
    f = lambda u, v: ((v - .5) * 1.9, (u - .5) * .98 + .02 * math.sin(v * 7), .012 + .010 * math.sin(u * 9 + v * 5) * math.sin(v * 13) + .02 * math.exp(-((v - .30 - .1 * u) / .03)**2) + .05 * max(0, u - .90) * 3 * math.exp(-((v - .85) / .1)**2)); k.cloth(f, 24, 44, sign, thick=.006)
    for e in (0, 1): [k.pipe([Vector(f(u, e)), Vector(f(u, e)) + Vector(((.035 if e else -.035), .003 * math.sin(u * 99), -.008))], .0016, "Fabric_White", 4) for u in [i / 40 for i in range(41)]]
prop("towel_striped", "none", "beach towel, coral and aqua stripes, 1.9 m along X", n=70)(lambda k: towel(k, "Sign_PrTowelA"))
prop("towel_sunset", "none", "beach towel with a sunset picture, 1.9 m along X", n=60)(lambda k: towel(k, "Sign_PrTowelB"))


@prop("beach_ball", "hull", "beach ball, 42 cm, origin on the ground", n=30, brk=False)
def _(k):
    r = .21; C6 = ("Trim_White", "Plastic_Red", "Trim_White", "Plastic_Blue", "Trim_White", "Plastic_Yellow")
    with k.at((0, 0, r), 20, 28, 12):
        [k.lathe([(r * C(b), r * S_(b)) for b in range(-84, 85, 7)], (0, 0, 0), C6[i], 8, (60 * i, 60 * i + 60)) for i in range(6)]; [k.lathe([(0, r * 1.0), (r * .115, r * .996)][::-1] if s > 0 else [(0, -r), (r * .115, -r * .996)], (0, 0, 0), "Trim_White", 20) for s in (1, -1)]; k.cyl(.010, .006, (.05, .02, r * .975), "Trim_White", 10)


# ------------------------------------------------------------------ street, cafe, roofs
@prop("bench_wood", "box", "bench with wooden slats and cast iron ends, 1.8 m along Y, looks to +X; points seat_1, seat_2", n=60)
def _(k):
    m = "Metal_Dark"; L = 1.8
    for y in (-L / 2 + .06, 0, L / 2 - .06):
        k.pipe(bez((.26, y, 0), (.20, y, .12), (.30, y, .30), (.235, y, .405), 8), .019, m, 8); k.pipe(bez((-.30, y, 0), (-.20, y, .14), (-.26, y, .28), (-.20, y, .39), 8) + [(-.27, y, .62), (-.335, y, .84)], .019, m, 8); k.pipe([(.24, y, .405), (.0, y, .378), (-.20, y, .39)], .019, m, 8); k.pipe(bez((-.24, y, .15), (-.05, y, .30), (.05, y, .30), (.23, y, .15), 8), .013, m, 8); [k.box((.07, .05, .014), (x, y, .007), m, bevel=.004) for x in (.265, -.305)]
        if y: k.pipe(bez((.225, y, .40), (.33, y, .52), (.30, y, .66), (.18, y, .625), 8) + [(-.0, y, .61), (-.27, y, .635)], .017, m, 8); k.torus((.215, y, .575), .035, .009, m, 16, 6, "y")
    for i in range(6): x = .225 - i * .078; k.box((.066, L, .028), (x, 0, .420 - .028 * math.sin(i / 5 * PI)), "Pr_Teak", bevel=.007)
    for i in range(5): z = .50 + i * .082; q = (-.208 - (z - .42) * .305) ; slat(k, (q + .022, -L / 2, z), (q + .022, L / 2, z), .068, .026, "Pr_Teak", (1, 0, .30), .007)
    k.point("seat_1", .02, -.42, .43, 0); k.point("seat_2", .02, .42, .43, 0)


@prop("planter_long", "box", "long concrete planter 2.2 x 0.6 m along Y, planted with agave, muhly grass and periwinkle", n=70)
def _(k):
    L, D, H = 2.2, .60, .52; c = "Concrete_White"; k.box((D - .10, L - .10, .06), (0, 0, .03), "Concrete_Smooth"); t = .06
    for s in (1, -1): k.box((t, L, H - .06), (s * (D / 2 - t / 2), 0, .06 + (H - .06) / 2), c, bevel=.010); k.box((D - 2 * t + .004, t, H - .06), (0, s * (L / 2 - t / 2), .06 + (H - .06) / 2), c, bevel=.010)
    for z in (.20, .27, .34): k.box((D + .012, L + .012, .018), (0, 0, z), "Trim_Coral" if z == .27 else c, bevel=.004)
    k.box((D - .11, L - .11, .02), (0, 0, H - .07), "Ground_Soil"); g = np.random.default_rng(2)
    with k.at((0, 0, H - .07), 20, scale=.52): _V["agave"]["f"](k)
    for y in (-.62, .62):
        with k.at((.0, y, H - .07), 40 * y, scale=.62): _V["grass_muhly"]["f"](k)
    for i, y in enumerate((-.94, -.32, .32, .94)):
        with k.at((.03 * (-1)**i, y, H - .08), 70 * i, scale=.62): _V["flowers_pink"]["f"](k)


@prop("roof_turbine", "box", "roof fan, spinning ball type, 0.9 m", n=60)
def _(k):
    m = "Trim_Aluminium"; k.box((.60, .60, .05), (0, 0, .025), "Metal_Grey", bevel=.01); k.lathe([(.20, .05), (.19, .30), (.205, .31), (.205, .34)], (0, 0, 0), "Metal_Grey", 28); n = 20
    for i in range(n): a = 360 * i / n; V = []; [V.extend([(r * C(a + tw), r * S_(a + tw), z), (r * .82 * C(a + tw + 20), r * .82 * S_(a + tw + 20), z)]) for r, z, tw in [(.20 + .085 * math.sin(PI * t), .35 + .40 * t, 14 * t) for t in [j / 7 for j in range(8)]]]; F = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(7)]; k.add(V, F + [f[::-1] for f in F], m, smooth=True)
    k.lathe([(.205, .74), (.205, .76), (.12, .80), (.03, .82), (.03, .85), (0, .86)], (0, 0, 0), m, 28)


@prop("roof_unit", "box", "large roof air conditioner 2.4 x 1.5 m with a duct", n=45)
def _(k):
    m = "Pr_CreamPaint"; [k.box((.12, 1.5, .18), (x, 0, .09), "Metal_Rust") for x in (-.95, .95)]; k.box((2.4, 1.5, 1.15), (0, 0, .755), m, bevel=.025); k.box((2.46, 1.56, .05), (0, 0, 1.35), m, bevel=.012)
    for x in (.35, .92) : pass
    for y in (-.36, .36): k.lathe([(.33, 1.37), (.34, 1.38), (.34, 1.46), (.32, 1.47), (.31, 1.38)], (.70, y, 0), "Metal_Dark", 32); k.quad((.40, y - .3, 1.379), (1.0, y - .3, 1.379), (1.0, y + .3, 1.379), (.40, y + .3, 1.379), "Plastic_Black"); [k.torus((.70, y, 1.465), r, .004, "Metal_Dark", 28, 5) for r in (.08, .15, .22, .29)]; [k.pipe([(.70, y, 1.465), (.70 + .32 * C(a), y + .32 * S_(a), 1.465)], .004, "Metal_Dark", 5) for a in range(0, 360, 45)]; [k.box((.24, .10, .012), (.70 + .16 * C(a), y + .16 * S_(a), 1.42), "Metal_Grey", yaw=a) for a in range(20, 380, 90)]
    k.quad((1.206, -.62, .35), (1.206, .62, .35), (1.206, .62, 1.15), (1.206, -.62, 1.15), "Metal_Dark"); [slat(k, (1.215, -.62, .37 + i * .053), (1.215, .62, .37 + i * .053), .05, .006, m, (1, 0, .9), .001) for i in range(15)]
    for s in (1, -1): [k.box((.62, .012, .92), (x, s * .753, .76), m, bevel=.004) for x in (-.82, -.12)]; [k.box((.03, .03, .10), (x, s * .765, .80), "Metal_Dark", bevel=.006) for x in (-.57, .13)]
    for i in range(9): k.box((.42, .008, .02), (.75, .754, .45 + i * .075), "Metal_Dark")
    k.box((.70, .62, .55), (-1.50, 0, .85), "Metal_Corrugated"); k.box((.60, .62, .85), (-1.55, 0, .30), "Metal_Corrugated"); [k.box((.04, .68, .61), (x, 0, .85), "Metal_Grey") for x in (-1.22, -1.5)]; k.pipe([(-.4, .78, .30), (-.4, 1.0, .28), (-.4, 1.05, .20), (-.4, 1.05, .0)], .022, "Metal_Rust", 8); k.box((.10, .32, .45), (-1.0, -.80, .75), "Metal_Grey", bevel=.01); k.box((.004, .10, .10), (1.21, .45, 1.22), "Plastic_Yellow")


@prop("roof_duct", "box", "run of roof ducts with a bend and a hood, 3.4 x 1.8 m", n=40)
def _(k):
    m = "Metal_Corrugated"; f = "Metal_Grey"; k.box((2.6, .50, .45), (-.35, 0, .52), m); k.box((.52, 1.25, .45), (1.21, .37, .52), m); k.box((.52, .50, .45), (1.21, 0, .52), m); [k.box((.035, .57, .52), (x, 0, .52), f, bevel=.004) for x in (-1.63, -.85, -.05, .92)]; k.box((.59, .035, .52), (1.21, .55, .52), f, bevel=.004); k.box((.59, .035, .52), (1.21, .98, .52), f, bevel=.004)
    [[k.box((.05, .05, .32), (x, s * .20, .16), f), k.box((.16, .16, .03), (x, s * .20, .015), "Concrete_Wall")] for x in (-1.3, -.3, .7) for s in (1, -1)]; k.lathe([(.20, .74), (.20, 1.15), (.21, 1.16), (.21, 1.19), (.20, 1.20)], (-1.0, 0, 0), m, 24); [k.pipe([(-1.0 + .19 * C(a), .19 * S_(a), 1.18), (-1.0 + .19 * C(a), .19 * S_(a), 1.32)], .008, f, 5) for a in (45, 135, 225, 315)]; k.lathe([(.32, 1.30), (.325, 1.31), (.16, 1.42), (0, 1.45)], (-1.0, 0, 0), f, 24); k.lathe([(0, 1.30), (.32, 1.30)][::-1], (-1.0, 0, 0), f, 24)
    with k.at((-1.95, 0, .52), 0, 40): k.box((.60, .52, .03), (.02, 0, .24), f)
    k.quad((-1.652, .22, .32), (-1.652, -.22, .32), (-1.652, -.22, .72), (-1.652, .22, .72), "Plastic_Black")


@prop("roof_hatch", "box", "roof hatch with a ladder rail, 1.2 m", n=30)
def _(k): k.box((1.0, 1.2, .38), (0, 0, .19), "Metal_Grey", bevel=.012); k.box((1.10, 1.30, .07), (0, 0, .415), "Metal_Grey", bevel=.02); k.box((.08, .16, .05), (.56, 0, .36), "Metal_Dark", bevel=.01); [k.cyl(.025, .06, (-.56, y, .40), "Metal_Dark", 10, axis="y") for y in (-.4, .4)]; [k.pipe([(-.45, s * .72, 0), (-.45, s * .72, 1.0), (.45, s * .72, 1.0), (.45, s * .72, 0)], .02, "Trim_Yellow", 10) for s in (1, -1)]; k.pipe([(-.45, -.72, 1.0), (-.45, .72, 1.0)], .02, "Trim_Yellow", 10)


@prop("roof_pipes", "none", "roof pipes and vents on blocks, 2.8 m along X", n=60)
def _(k):
    for i, (y, r, m) in enumerate(((-.16, .045, "Metal_Rust"), (0, .032, "Metal_Grey"), (.13, .055, "Metal_White"))): k.pipe([(-1.4, y, .16 + r), (.6 + .22 * i, y, .16 + r), (.75 + .22 * i, y, .16 + r), (.80 + .22 * i, y, .12), (.80 + .22 * i, y, -.02)], r, m, 14); [k.lathe([(r * 1.3, 0), (r * 1.3, .05)], (0, 0, 0), m, 14) if False else k.cyl(r * 1.28, .05, (x, y, .16 + r), m, 14, axis="x") for x in (-.7, .1)]
    [k.box((.14, .56, .14), (x, 0, .07), "Pr_TeakDark", bevel=.012) for x in (-1.15, -.2, .55)]; [k.lathe([(.055, 0), (.055, h), (.075, h + .005), (.075, h + .05), (.055, h + .055), (.055, h + .09), (.04, h + .09), (.04, h), (0, h)], (x, y, 0), "Metal_Grey", 16) for x, y, h in ((-1.1, .55, .55), (-.55, .62, .38))]; [k.lathe([(.13, 0), (.10, .03), (.056, .06)], (x, y, 0), "Metal_Dark", 16) for x, y in ((-1.1, .55), (-.55, .62))]


@prop("roof_antenna", "none", "old roof antenna on a tripod, 3.4 m", brk=True, n=45)
def _(k):
    m = "Trim_Aluminium"; k.pipe([(0, 0, .02), (0, 0, 3.4)], .018, m, 10); [k.pipe([(0, 0, 1.1), (.50 * C(a), .50 * S_(a), 0)], .012, m, 8) for a in (30, 150, 270)]; k.pipe([(-.75, 0, 3.25), (.95, 0, 3.25)], .010, m, 8); [k.pipe([(x, -l, 3.25), (x, l, 3.25)], .005, m, 6) for x, l in ((-.7, .52), (-.5, .48), (-.3, .43), (-.1, .38), (.1, .34), (.3, .30), (.5, .27), (.7, .24), (.9, .21))]; k.pipe([(0, -.42, 2.75), (0, .42, 2.75)], .008, m, 6); [k.pipe([(-.18, y, 2.6), (.18, y, 2.6)], .004, m, 6) for y in (-.36, -.18, .18, .36)]; k.pipe(bez((0, .03, 3.2), (.05, .06, 2.4), (-.02, .06, 1.2), (.04, .03, .02), 12), .004, "Plastic_Black", 5)


@prop("sat_dish", "none", "satellite dish 80 cm, looks to +X and up; origin on the roof or balcony floor", n=90)
def _(k):
    m = "Metal_White"; k.box((.24, .24, .012), (-.18, 0, .006), "Metal_Grey"); k.pipe([(-.18, 0, 0), (-.18, 0, .62)], .022, "Metal_Grey", 12); k.box((.09, .09, .14), (-.13, 0, .62), "Metal_Grey", bevel=.01)
    with k.at((-.08, 0, .66), 0, 58): k.lathe([(0, 0), (.10, .008), (.20, .033), (.30, .075), (.40, .134), (.405, .142), (.395, .140), (.30, .082), (.20, .040), (.10, .015), (0, .007)], (0, 0, 0), m, 40); k.pipe([(-.0, -.0, .0), (.02, 0, -.05)], .05, "Metal_Grey", 10); [k.pipe([(.38 * C(a), .38 * S_(a), .13), (0, 0, .46)], .007, "Metal_Grey", 8) for a in (0, 120, 240)]; k.cyl(.035, .11, (0, 0, .41), "Plastic_Grey", 16); k.cyl(.045, .025, (0, 0, .39), "Plastic_White", 16)
    k.pipe(bez((.1, 0, .9), (-.1, .05, .5), (-.25, .04, .3), (-.2, .05, .01), 10), .004, "Plastic_Black", 5)


@prop("laundry_line", "none", "washing line 4.2 m along Y with shirts, sheet and towels", brk=True, n=16)
def _(k):
    L, H = 4.2, 1.95; g = np.random.default_rng(8)
    for s in (1, -1): k.pipe([(0, s * L / 2, 0), (0, s * L / 2, H + .05)], .028, "Metal_White", 12); k.pipe([(-.42, s * L / 2, H), (.42, s * L / 2, H)], .020, "Metal_White", 10); k.pipe([(-.35, s * L / 2, H), (0, s * L / 2, H - .35), (.35, s * L / 2, H)], .010, "Metal_White", 8)
    zl = lambda y: H - .10 * (1 - (y / (L / 2))**2); [k.pipe([(x, y, zl(y)) for y in np.linspace(-L / 2, L / 2, 15)], .0035, "Trim_White", 5) for x in (-.36, 0, .36)]
    def sheet_(x, y0, w, h, mat, ph): k.cloth(lambda u, v: (x + .05 * math.sin(u * 9 + ph) * (1 - v) + .10 * (1 - v)**2 * math.sin(ph + 1), y0 + w * u, zl(y0 + w * u) - h * (1 - v) + .015 * math.sin(u * 14 + ph) * (1 - v) - .012 * math.sin(PI * ((u * 3) % 1))), 26, 14, mat, uv="m", size=(w, h)); [k.box((.016, .010, .07), (x, y0 + w * u, zl(y0 + w * u)), "Pr_Teak", bevel=.002) for u in (.03, .34, .66, .97)]
    sheet_(-.36, -1.7, 1.75, 1.45, "Fabric_White", .3); sheet_(-.36, .35, 1.0, 1.05, "Awning_Yellow", 1.3); sheet_(.36, -1.8, .62, 1.0, "Fabric_Coral", 2.2); sheet_(.36, -.95, .62, .95, "Fabric_Teal", .8)
    def shirt(x, y, mat, ph):                                                                                                                                       # hangs from its hem
        o = [(a, .66 - b) for a, b in ((-.26, 0), (.26, 0), (.25, .34), (.45, .24), (.50, .38), (.28, .60), (.10, .66), (.05, .62), (-.05, .62), (-.10, .66), (-.28, .60), (-.50, .38), (-.45, .24), (-.25, .34))][::-1]; n = len(o); w = lambda p, e: (x + e + .03 * math.sin(p[0] * 9 + ph + p[1] * 3) * p[1] * 1.5, y + p[0] * (1 - .12 * p[1]), zl(y) - p[1] * 1.08)
        c = (0, .32); V = [w(p, .018) for p in o] + [w(c, .045)] + [w(p, .0) for p in o] + [w(c, -.03)]; k.add(V, [(i, n, (i + 1) % n) for i in range(n)] + [(n + 1 + (i + 1) % n, 2 * n + 1, n + 1 + i) for i in range(n)] + [(i, (i + 1) % n, n + 1 + (i + 1) % n, n + 1 + i) for i in range(n)], mat, smooth=True); [k.box((.016, .010, .07), (x + .01, y + q, zl(y)), "Pr_Teak", bevel=.002) for q in (-.16, .16)]
    shirt(.36, .25, "Fabric_White", .5); shirt(.36, 1.35, "Fabric_Blue", 2.0); shirt(0, 1.0, "Awning_Pink", 1.1); shirt(0, -.2, "Fabric_Coral", 3.0); shirt(0, -1.35, "Fabric_White", 4.0)


@prop("chalk_sign", "box", "folding chalkboard of the cafe, 1.05 m, two sides (+X and -X)", brk=True, n=18)
def _(k):
    for s in (0, 180):
        with k.at((0, 0, 0), s):
            with k.at((.24, 0, 0), 0, -13): k.box((.022, .62, .92), (0, 0, .58), "Pr_TeakDark"); [k.box((.034, .055, 1.06), (0, e * .30, .53), "Pr_Teak", bevel=.006) for e in (1, -1)]; [k.box((.034, .56, .055), (0, 0, z), "Pr_Teak", bevel=.006) for z in (.125, 1.03)]; k.quad((.0125, -.275, .15), (.0125, .275, .15), (.0125, .275, 1.0), (.0125, -.275, 1.0), "Sign_PrChalk", True)
    [k.pipe([(-.13, e * .30, .45), (0, e * .30, .43), (.13, e * .30, .45)], .003, "Trim_Brass", 5) for e in (1, -1)]; [k.cyl(.012, .05, (0, e * .30, 1.035), "Trim_Brass", 10, axis="y") for e in (1, -1)]


@prop("rope_posts", "none", "wooden posts with a hanging rope, 2.5 m along Y (one post at -Y, next piece brings the other): beach paths, pier", brk=False, n=260)
def _(k):
    L = 2.5; g = np.random.default_rng(1); y0 = -L / 2; k.pipe([(0, y0, -.1), (.004, y0, .5), (0, y0, 1.0)], [.066, .062, .060], "Pr_Driftwood", 14); k.lathe([(.060, .985), (.050, 1.02), (.025, 1.035), (0, 1.038)], (0, y0, 0), "Pr_Driftwood", 14)
    for z, sg in ((.88, .17), (.46, .15)):
        c = [Vector((0, y0 + L * t, z - sg * 4 * t * (1 - t))) for t in np.linspace(0, 1, 60)]
        for s in range(3): k.pipe([p + Vector((.0085 * C(i * 42 + 120 * s), 0, .0085 * S_(i * 42 + 120 * s))) for i, p in enumerate(c)], .0095, "Pr_Rope", 6, caps=False)
        [k.torus((0, y0, z + q), .068, .010, "Pr_Rope", 20, 6) for q in (-.012, .008, .028)]


for _i in list(REG):
    if _i in _V: del REG[_i]


if __name__ == "__main__": main()
