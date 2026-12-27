"""Street furniture: lamps, signals, signs, billboards, poles, covers, bikes, fences. Run through heavy.py, see pkit.py. Fences and walls run along Y, their front looks to +X."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkit import *
C, S_, PI = lambda a: math.cos(math.radians(a)), lambda a: math.sin(math.radians(a)), math.pi


def bez(a, b, c, d, n=12): a, b, c, d = map(Vector, (a, b, c, d)); return [a * (1 - t)**3 + b * 3 * t * (1 - t)**2 + c * 3 * t * t * (1 - t) + d * t**3 for t in (i / n for i in range(n + 1))]
def bolts(k, r, z, n=4, mat="Trim_Aluminium", s=.014, a0=45):
    for i in range(n): a = a0 + 360 * i / n; k.cyl(s, .012, (r * C(a), r * S_(a), z), mat, 6); k.cyl(s * .45, .035, (r * C(a), r * S_(a), z), mat, 8)
def fluted(k, r0, r1, z0, z1, mat, n=16, d=.10):
    A = [2 * PI * i / (n * 4) for i in range(n * 4)]; f = [1 - d * (.5 - .5 * math.cos(a * n)) for a in A]; V = [(r * q * math.cos(a), r * q * math.sin(a), z) for r, z in ((r0, z0), (r1, z1)) for a, q in zip(A, f)]; m = len(A); k.add(V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], mat, smooth=True)


# ------------------------------------------------------------------ lamps
def road_base(k, pole, base, h, r0=.095, r1=.052):
    k.lathe([(0, 0), (.24, 0), (.24, .025), (.215, .035), (.205, .05), (.20, .11), (.165, .15), (.150, .20), (.142, .62), (.150, .66), (.160, .69), (.160, .73), (.140, .77), (.118, .84), (.104, .92), (r0, .98)], (0, 0, 0), base, 32); bolts(k, .222, .025, 4); k.box((.012, .10, .30), (.146, 0, .40), base, bevel=.004); k.cyl(.007, .01, (.153, 0, .50), "Trim_Aluminium", 6, axis="x")
    k.lathe([(r0, .98), (r0 + (r1 - r0) * .5, .98 + (h - .98) * .5), (r1, h)], (0, 0, 0), pole, 24)
    for z in (1.02, h * .52): k.lathe([(r0 * .99, z - .02), (r0 + .012, z - .012), (r0 + .012, z + .012), (r0 * .97, z + .02)], (0, 0, 0), base, 24)


def road_head(k, x, z, body, tilt=4):
    """Flat teardrop lamp head, hanging in front of x; the glass is the emissive Lamp_Warm."""
    with k.at((x, 0, z), 0, -tilt):
        N = 28; o = [(.30 + .36 * math.cos(2 * PI * i / N) * (1.0 if math.cos(2 * PI * i / N) > 0 else .95), .145 * math.sin(2 * PI * i / N) * (1 - .30 * (math.cos(2 * PI * i / N) < 0) * abs(math.cos(2 * PI * i / N)))) for i in range(N)]
        lv = [(.94, -.035), (1.0, -.015), (1.0, .012), (.93, .045), (.72, .072), (.40, .088)]; V = [((p[0] - .30) * q + .30, p[1] * q, zz) for q, zz in lv for p in o]; k.add(V, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(lv) - 1) for i in range(N)], body, smooth=True); k.add([v for v in V[-N:]], [tuple(range(N))], body); k.add(V[:N], [tuple(range(N))[::-1]], body)
        g = [((p[0] - .30) * .72 + .34, p[1] * .74) for p in o]; k.add([(*p, -.036) for p in g] + [((p[0] - .34) * .9 + .34, p[1] * .9, -.052) for p in g], [(i, n_, N + n_, N + i)[::-1] for i in range(N) for n_ in ((i + 1) % N,)], "Lamp_Warm", smooth=True); k.add([((p[0] - .34) * .9 + .34, p[1] * .9, -.052) for p in g], [tuple(range(N))[::-1]], "Lamp_Warm"); [k.box((.30, .006, .016), (.30, y, .092), body) for y in (-.05, -.025, 0, .025, .05)]
        k.cyl(.028, .03, (.16, 0, .085), "Plastic_Grey", 14); k.light("spot", (.34, 0, -.10), lumens=4200, color="ffcf94", radius=19, cone=72)


def arm(k, z, out, pole):
    k.pipe(bez((.03, 0, z - .85), (.10, 0, z - .10), (.55, 0, z + .10), (out, 0, z)), [.030] * 8 + [.027] * 5, pole, 12)
    for i in range(3): zz = z - .62 + i * .17; x1 = .115 + .10 * i + .06 * i * i; k.pipe([(0, 0, zz), (x1, 0, zz)], .009, "Trim_Brass", 8)                                     # three speed lines, the Deco touch


@prop("lamp_road_double", "box", "street lamp with two arms along +-X, 8 m (coast road median)", brk=True, n=45)
def _(k):
    road_base(k, "Pr_CreamPaint", "Metal_Teal", 7.65); k.lathe([(.052, 7.65), (.075, 7.66), (.075, 7.72), (.055, 7.74), (.055, 7.80), (.038, 7.82), (.038, 7.88), (.020, 7.90), (.012, 8.10), (0, 8.13)], (0, 0, 0), "Trim_Brass", 20)
    for y in (0, 180):
        with k.at(yaw=y): arm(k, 7.45, 1.55, "Pr_CreamPaint"); road_head(k, 1.50, 7.45, "Pr_CreamPaint")
    k.point("banner", 0, 0, 4.0)


@prop("lamp_road", "box", "street lamp with one arm to +X, 7 m", brk=True, n=140)
def _(k):
    road_base(k, "Metal_Dark", "Metal_Dark", 6.75, .088, .048); k.lathe([(.048, 6.75), (.066, 6.76), (.066, 6.81), (.045, 6.83), (.030, 6.88), (0, 6.93)], (0, 0, 0), "Metal_Dark", 20); arm(k, 6.6, 1.75, "Metal_Dark"); road_head(k, 1.70, 6.6, "Metal_Dark"); k.point("banner", 0, 0, 3.8)


@prop("lamp_banner", "none", "pair of cloth banners for the road lamps, fixed at the lamp's point 'banner' (origin: pole axis, middle)", n=30)
def _(k):
    for s in (1, -1):
        for z in (.78, -.78): k.pipe([(0, s * .05, z), (0, s * .72, z)], .011, "Trim_Brass", 8); k.ball((0, s * .73, z), .018, "Trim_Brass", 10, 6); k.cyl(.075, .05, (0, 0, z - .025), "Metal_Teal", 16)
        k.cloth(lambda u, v: (.030 * math.sin(v * 5 + s) * math.sin(u * PI), (.10 if s > 0 else -.68) + u * .58, -.77 + 1.54 * v), 8, 14, "Sign_PrBannerA" if s > 0 else "Sign_PrBannerB")


@prop("lamp_park", "box", "lantern on a fluted post, 3.9 m (promenade, park, piers)", brk=True, n=75)
def _(k):
    m = "Metal_Dark"; k.lathe([(0, 0), (.19, 0), (.19, .05), (.17, .07), (.165, .16), (.135, .20), (.125, .24), (.120, .52), (.135, .55), (.135, .59), (.105, .62), (.085, .70), (.070, .74), (.070, .78)], (0, 0, 0), m, 32); fluted(k, .056, .042, .78, 2.86, m); k.lathe([(.060, .76), (.066, .79), (.060, .82)], (0, 0, 0), m, 24); k.lathe([(.043, 2.84), (.060, 2.86), (.060, 2.89), (.040, 2.92), (.036, 2.99), (.075, 3.05), (.11, 3.08), (.115, 3.11), (.115, 3.13), (0, 3.13)], (0, 0, 0), m, 24)
    for s in (1, -1): k.pipe([(0, s * .04, 2.72), (0, s * .24, 2.72)], .009, m, 8); k.ball((0, s * .25, 2.72), .017, m, 10, 6)
    n = 6; P = lambda r, z: [(r * C(60 * i + 30), r * S_(60 * i + 30), z) for i in range(n)]; a, b = P(.115, 3.13), P(.185, 3.56); k.add([(x * .96, y * .96, z) for x, y, z in a + b], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "Lamp_Warm")
    for i in range(n): k.pipe([a[i], b[i]], .009, m, 6); k.pipe([b[i], b[(i + 1) % n]], .011, m, 6); k.pipe([a[i], a[(i + 1) % n]], .009, m, 6); q0 = [(a[i][j] + a[(i + 1) % n][j]) / 2 for j in range(3)]; q1 = [(b[i][j] + b[(i + 1) % n][j]) / 2 for j in range(3)]; k.pipe([q0, q1], .0045, m, 5)
    k.lathe([(.215, 3.555), (.222, 3.57), (.215, 3.585), (.15, 3.66), (.09, 3.71), (.065, 3.73), (.065, 3.77), (.045, 3.785), (.022, 3.81), (.030, 3.845), (.012, 3.88), (0, 3.93)], (0, 0, 0), m, 6); k.lathe([(0, 3.55), (.215, 3.555)][::-1], (0, 0, 0), m, 6); k.light("point", (0, 0, 3.32), lumens=1500, color="ffc98a", radius=10)


@prop("bollard", "box", "concrete bollard with a domed top, 0.9 m", n=170)
def _(k): k.lathe([(0, 0), (.155, 0), (.155, .07), (.140, .09), (.132, .60), (.138, .61), (.138, .64), (.128, .65), (.128, .68), (.138, .69), (.138, .72), (.130, .73), (.128, .80), (.112, .855), (.075, .892), (.030, .905), (0, .906)], (0, 0, 0), "Concrete_White", 32); k.lathe([(.1285, .652), (.1335, .655), (.1335, .675), (.1285, .678)], (0, 0, 0), "Trim_Brass", 32)


@prop("bollard_lamp", "box", "steel bollard with a ring of light, 0.95 m (gardens, marina)", brk=True, n=110)
def _(k):
    m = "Metal_Dark"; k.lathe([(0, 0), (.115, 0), (.115, .012), (.075, .016), (.075, .70)], (0, 0, 0), m, 28); bolts(k, .095, .012, 4, s=.009); k.lathe([(.058, .70), (.058, .84)], (0, 0, 0), "Lamp_Warm", 28)
    for i in range(4): z = .715 + i * .034; k.lathe([(.058, z + .006), (.080, z - .004), (.080, z), (.058, z + .012)], (0, 0, 0), m, 28)
    k.lathe([(.075, .838), (.082, .842), (.082, .87), (.070, .90), (.035, .92), (0, .925)], (0, 0, 0), m, 28); k.light("point", (0, 0, .78), lumens=260, color="ffc98a", radius=4)


# ------------------------------------------------------------------ signals
@prop("signal_pole", "box", "traffic light mast 6.4 m, octagonal; points: arm (z 5.75), head (side head), ped (pedestrian head)", brk=False, n=33)
def _(k):
    m = "Metal_Grey"; k.box((.46, .46, .05), (0, 0, .025), m, bevel=.008); bolts(k, .27, .05, 4, s=.022); k.lathe([(.17, .05), (.16, .08), (.150, .10), (.098, 6.30), (.103, 6.31), (.103, 6.35), (.06, 6.39), (0, 6.40)], (0, 0, 0), m, 8); k.box((.012, .13, .24), (.142, 0, .48), m, bevel=.004)
    with k.at((.142, 0, 1.08)): k.box((.05, .13, .30), (0, 0, 0), "Plastic_Yellow", bevel=.012); k.cyl(.030, .016, (.030, 0, -.07), "Trim_Chrome", 20, axis="x"); k.cyl(.040, .008, (.026, 0, -.07), "Plastic_Black", 20, axis="x"); k.quad((.0262, -.045, .0), (.0262, .045, .0), (.0262, .045, .12), (.0262, -.045, .12), "Signal_Walk", True)
    k.point("arm", 0, 0, 5.75); k.point("head", 0, 0, 3.35); k.point("ped", 0, 0, 2.75)


@prop("signal_arm", "none", "mast arm, 7 m along +X, origin on the pole axis; points head_1 (6.5 m), head_2 (3.3 m), plate (street name)", n=33)
def _(k):
    m = "Metal_Grey"; Z = lambda x: .30 * (1 - (1 - x / 7)**2); X = [.0, .16, .5, 1, 2, 3, 4, 5, 6, 7]; k.pipe([(x, 0, Z(x)) for x in X], [.082 - .040 * x / 7 for x in X], m, 14); k.cyl(.125, .34, (0, 0, -.17), m, 8); k.box((.05, .24, .30), (.13, 0, .02), m, bevel=.01)
    for y in (.09, -.09):
        for z in (.12, -.08): k.cyl(.014, .03, (.165, y, z), "Trim_Aluminium", 6, axis="x")
    k.ball((7.0, 0, Z(7)), .044, m, 12, 8); k.pipe([(.10, 0, .55), (2.6, 0, Z(2.6) + .05)], .012, m, 8); k.point("head_1", 6.5, 0, Z(6.5)); k.point("head_2", 3.3, 0, Z(3.3)); k.point("plate", 1.9, 0, Z(1.9) - .28)


@prop("signal_head", "none", "traffic light, front to +X; origin on the axis of the arm or pole behind it. Lens materials Signal_Red, Signal_Yellow, Signal_Green", brk=True, n=66)
def _(k):
    b, y = "Plastic_Black", "Metal_Yellow"; X0 = .13;     o = lambda w, h, r=.06: [(sy * (w / 2 - r) + r * C(a), sz * (h / 2 - r) + r * S_(a)) for sy, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in range(a0, a0 + 91, 18)]; p, q = o(.62, 1.36), o(.555, 1.295); n = len(p); k.plate(p, X0 + .094, X0 + .106, b); k.add([(X0 + .108, *v) for v in p + q], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "Pr_Reflector")
    for i, (z, mat) in enumerate(((.36, "Signal_Red"), (0, "Signal_Yellow"), (-.36, "Signal_Green"))):
        k.box((.20, .345, .345), (X0 + .03, 0, z), y, bevel=.022); k.lathe([(.148, 0), (.140, .018), (.10, .034), (.05, .042), (0, .044)], (0, 0, 0), mat, 28) if False else None
        with k.at((X0 + .125, 0, z), 0, 90): k.lathe([(.146, 0), (.128, .016), (.09, .029), (.045, .036), (0, .038)], (0, 0, 0), mat, 28); k.lathe([(.146, -.004), (.160, -.002), (.166, .012), (.158, .012), (.148, .0)], (0, 0, 0), b, 28)
        A = [a for a in range(-28, 209, 13)]; V = []
        for r, dx in ((.166, 0), (.159, 0)): V += [(X0 + .13, r * C(a), z + r * S_(a)) for a in A] + [(X0 + .13 + .10 + .17 * max(0, (S_(a) + .47) / 1.47), r * C(a), z + r * S_(a) - .012) for a in A]
        n = len(A); F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]; k.add(V, F, b, smooth=True)
    for z in (.42, -.42): k.box((.12, .05, .05), (.06, 0, z), "Metal_Grey", bevel=.006)
    k.cyl(.105, .07, (0, 0, .385), "Metal_Grey", 16); k.cyl(.105, .07, (0, 0, -.455), "Metal_Grey", 16); k.pipe([(0, 0, -.45), (0, 0, .45)], .022, "Metal_Grey", 10)


@prop("signal_ped", "none", "pedestrian signal, front to +X, origin on the pole axis; faces Signal_DontWalk (upper) and Signal_Walk (lower)", brk=True, n=60)
def _(k):
    X0 = .20; k.box((.19, .40, .78), (X0, 0, 0), "Plastic_Black", bevel=.02)
    for z, m in ((.185, "Signal_DontWalk"), (-.185, "Signal_Walk")):
        x = X0 + .098; k.quad((x, -.145, z - .145), (x, .145, z - .145), (x, .145, z + .145), (x, -.145, z + .145), m, True); [k.box((.012, .02, .33), (x + .004, s * .165, z), "Plastic_Black") for s in (1, -1)]; k.box((.012, .35, .02), (x + .004, 0, z - .165), "Plastic_Black"); k.box((.13, .37, .008), (x + .06, 0, z + .17), "Plastic_Black"); [k.prism([(x, s * .182 - .003), (x + .001, s * .182 - .003), (x + .001, s * .182 + .003), (x, s * .182 + .003)], z - .1, z + .17, "Plastic_Black") or k.add([(x + dx * q, s * .182 + e * .003, z + .17 - (.27 if dz else 0)) for e in (1, -1) for dx, dz, q in ((0, 0, 0), (1, 0, .125), (0, 1, 0))], [(0, 2, 1), (3, 4, 5), (1, 2, 5, 4)], "Plastic_Black") for s in (1, -1)]
    for z in (.26, -.26): k.box((.14, .06, .05), (.06, 0, z), "Metal_Grey", bevel=.006); k.cyl(.112, .05, (0, 0, z - .025), "Metal_Grey", 16)


# ------------------------------------------------------------------ signs
def post(k, h, r=.030, mat="Trim_Aluminium"): k.lathe([(0, 0), (.055, 0), (.055, .01), (r + .008, .03), (r, .05), (r, h - .01), (r * .8, h), (0, h + .004)], (0, 0, 0), mat, 16); k.lathe([(0, .0), (.13, .0), (.12, .014), (.05, .022)], (0, 0, 0), "Concrete_Smooth", 18)
def rrect(w, h, r=.035, z=0.0, n=5): return [(sy * (w / 2 - r) + r * C(a0 + 90 * i / n), z + sz * (h / 2 - r) + r * S_(a0 + 90 * i / n)) for sy, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(n + 1)]
def sheet(k, out, front, x=.036, back=None): k.plate(out, x, x + .004, "Trim_Aluminium", front, back); zs = [p[1] for p in out]; zc, hh = (min(zs) + max(zs)) / 2, max(zs) - min(zs); [(k.cyl(.007, .005, (x + .006, 0, zc + s * hh * .36), "Trim_Aluminium", 8, axis="x"), k.box((.030, .07, .035), (x - .016, 0, zc + s * hh * .36), "Trim_Aluminium", bevel=.004)) for s in (1, -1)]


OCT = [(.375 * C(22.5 + 45 * i) / C(22.5), 2.48 + .375 * S_(22.5 + 45 * i) / C(22.5)) for i in range(8)]
prop("sign_stop", "box", "stop sign", brk=True, n=40)(lambda k: (post(k, 2.86), sheet(k, OCT, "Sign_PrStop")))
prop("sign_speed40", "box", "speed limit 40", brk=True, n=14)(lambda k: (post(k, 2.86), sheet(k, rrect(.60, .75, .04, 2.45), "Sign_PrSpeed40")))
prop("sign_speed50", "box", "speed limit 50", brk=True, n=14)(lambda k: (post(k, 2.86), sheet(k, rrect(.60, .75, .04, 2.45), "Sign_PrSpeed50")))
prop("sign_noparking", "box", "no parking", brk=True, n=26)(lambda k: (post(k, 2.62), sheet(k, rrect(.45, .60, .03, 2.28), "Sign_PrNoparking")))
prop("sign_parking", "box", "parking 2 hours", brk=True, n=26)(lambda k: (post(k, 2.62), sheet(k, rrect(.45, .60, .03, 2.28), "Sign_PrParking")))
prop("sign_oneway_r", "box", "one way, arrow to the right of the reader", brk=True, n=10)(lambda k: (post(k, 2.62), sheet(k, rrect(.90, .30, .025, 2.42), "Sign_PrOnewayR")))
prop("sign_oneway_l", "box", "one way, arrow to the left of the reader", brk=True, n=10)(lambda k: (post(k, 2.62), sheet(k, rrect(.90, .30, .025, 2.42), "Sign_PrOnewayL")))
prop("sign_beach", "box", "beach access", brk=True, n=10)(lambda k: (post(k, 2.55), sheet(k, rrect(.60, .60, .04, 2.22), "Sign_PrBeach")))


@prop("sign_street_pole", "box", "holder for two street name plates; points plate_a (upper) and plate_b (lower): put street_plate_<street> there, turned so that its long side runs along its street", brk=True, n=50)
def _(k): post(k, 3.05, .034, "Metal_Dark"); [k.lathe([(.036, z - .13), (.050, z - .125), (.050, z - .10), (.036, z - .095)], (0, 0, 0), "Trim_Brass", 16) for z in (2.86, 2.61)]; k.ball((0, 0, 3.10), .055, "Trim_Brass", 16, 10); k.point("plate_a", 0, 0, 2.86); k.point("plate_b", 0, 0, 2.61)


for _s in "sunset coralline flamboyan palmetto bayline lighthouse luna solstice marlin northshore calleluna".split():
    prop("street_plate_" + _s, "none", f"double-sided street name plate '{_s}', 1.1 m, sticks out along +Y from the pole axis (origin)", n=8)((lambda m: lambda k: (k.plate([(y + .60, z) for y, z in rrect(1.1, .22, .03)], -.009, .009, "Metal_Dark", m, m), k.cyl(.042, .19, (0, 0, -.095), "Metal_Dark", 18), [k.pipe([(0, 0, z), (0, .10, z)], .010, "Metal_Dark", 8) for z in (-.07, .07)]))("Sign_PrSt" + _s.capitalize()))


def billboard(k, ad):
    W, H, z0 = 8.0, 4.0, 4.6; m = "Metal_Dark"; zc = z0 + H / 2; k.box((.16, W + .24, H + .24), (0, 0, zc), "Metal_Grey", bevel=.02); k.quad((.092, -W / 2, z0), (.092, W / 2, z0), (.092, W / 2, z0 + H), (.092, -W / 2, z0 + H), ad, True)
    for y, z, a, b in ((0, z0 - .06, W + .28, .10), (0, z0 + H + .06, W + .28, .10)): k.box((.24, a, b), (.01, y, z), m, bevel=.012)
    for y in (-W / 2 - .06, W / 2 + .06): k.box((.24, .10, H + .02), (.01, y, zc), m, bevel=.012)
    for y in (-2.45, 2.45):
        k.box((.80, .80, .30), (-.42, y, .15), "Concrete_Wall", bevel=.03); k.box((.50, .50, .025), (-.42, y, .312), m); [k.cyl(.02, .04, (-.42 + sx * .2, y + sy * .2, .32), "Trim_Aluminium", 6) for sx in (1, -1) for sy in (1, -1)]; k.cyl(.19, z0 + 3.55, (-.42, y, .30), m, 24, .16); k.cyl(.17, .03, (-.42, y, z0 + 3.84), m, 24)
        for z in (z0 + .25, z0 + 1.45, z0 + 2.65, z0 + 3.55): k.box((.30, .12, .12), (-.20, y, z), m)
        for s in (1, -1): k.pipe([(-.42, y, z0 - .55), (-.10, y + s * 1.2, z0 + .1)], .035, m, 8)
    for z in (z0 + .25, z0 + 1.45, z0 + 2.65, z0 + 3.55): k.box((.08, W, .10), (-.12, 0, z), m)                                                                           # back frame
    for i in range(6): y0 = -W / 2 + i * W / 6; k.pipe([(-.14, y0, z0 + .25), (-.14, y0 + W / 6, z0 + 3.55)] if i % 2 else [(-.14, y0, z0 + 3.55), (-.14, y0 + W / 6, z0 + .25)], .022, m, 6)
    zf = z0 - .42; k.box((.62, W + .1, .035), (.44, 0, zf), "Metal_Grey"); [k.box((.04, W + .1, .08), (x, 0, zf - .02), m) for x in (.13, .75)]; [k.pipe([(-.10, y, z0 - .02), (.12, y, zf)], .02, m, 6) for y in (-3.6, -2.45, 0, 2.45, 3.6)]; [k.pipe([(-.42, y, zf - .08), (.76, y, zf - .05)], .035, m, 8) for y in (-2.45, 2.45)]
    for z in (.42, .85): k.pipe([(.13, -W / 2, zf + z), (.76, -W / 2, zf + z), (.76, W / 2, zf + z), (.13, W / 2, zf + z)], .016, m, 8)
    for i in range(7): y = -W / 2 + i * W / 6; k.pipe([(.76, y, zf), (.76, y, zf + .86)], .016, m, 8)
    for y in (-3.0, -1.0, 1.0, 3.0):
        k.pipe([(.76, y, zf), (1.35, y, zf + .02), (1.62, y, zf + .16)], .018, m, 8)
        with k.at((1.66, y, zf + .22), 0, 125): k.box((.12, .42, .10), (0, 0, 0), m, bevel=.02); k.quad((.062, -.18, -.035), (.062, .18, -.035), (.062, .18, .035), (.062, -.18, .035), "Lamp_Cool")
        k.light("spot", (1.6, y, zf + .3), lumens=2600, color="fff0d8", radius=8, cone=95, dir=(-1.45, 0, 2.0))
    for i in range(14): k.pipe([(-.62, 2.27, .7 + i * .30), (-.62, 2.63, .7 + i * .30)], .011, m, 6)
    for y in (2.27, 2.63): k.pipe([(-.62, y, .55), (-.62, y, 4.8)], .015, m, 6); [k.pipe([(-.42, 2.45, z), (-.62, y, z)], .012, m, 6) for z in (1.0, 2.6, 4.2)]


for _i, _n in dict(fuel="Tidal Fuel", club="Club Pulsar", coco="Coco Fresca drink", motors="Halcyon Motors").items(): prop("billboard_" + _i, "box", f"billboard 8 x 4 m on two columns, 8.7 m high, ad: {_n}", n=3)((lambda m: lambda k: billboard(k, m))("Sign_PrBill" + _i.capitalize()))


@prop("poster_column", "box", "advertising column, 3.6 m, four posters", n=12)
def _(k):
    k.lathe([(0, 0), (.74, 0), (.74, .10), (.70, .13), (.66, .15), (.64, .42), (.66, .45), (.66, .49), (.605, .52), (.600, .54), (.600, 2.72), (.62, 2.74), (.66, 2.78), (.66, 2.83), (.72, 2.86), (.76, 2.90), (.76, 2.98), (.72, 3.01), (.60, 3.12), (.42, 3.24), (.24, 3.31), (.16, 3.33), (.16, 3.40), (.11, 3.42), (.06, 3.46), (.085, 3.52), (.05, 3.58), (0, 3.60)], (0, 0, 0), "Metal_Teal", 40); [k.lathe([(.605, z), (.617, z + .008), (.617, z + .022), (.605, z + .03)], (0, 0, 0), "Trim_Brass", 40) for z in (.60, 2.62)]
    for q, m in enumerate(("Jazz", "Regatta", "Market", "Mango")):
        a0, w, z0, z1, n = 90 * q + 45, 86, .75, 2.52 - .0, 12; h = 1.18; zc = 1.62; w = math.degrees(.80 / .604); V = [(.604 * C(a0 - w / 2 + w * i / n), .604 * S_(a0 - w / 2 + w * i / n), zc + s * .56) for s in (-1, 1) for i in range(n + 1)]; k.add(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], "Sign_PrPoster" + m, [[(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)] for i in range(n)], True)
        for s in (-1, 1): k.pipe([(.607 * C(a), .607 * S_(a), zc + s * .575) for a in [a0 - w / 2 - 1 + (w + 2) * i / n for i in range(n + 1)]], .010, "Trim_Brass", 6); k.pipe([(.607 * C(a0 + s * (w / 2 + 1)), .607 * S_(a0 + s * (w / 2 + 1)), zc + t * .575) for t in (-1, 1)], .010, "Trim_Brass", 6)


# ------------------------------------------------------------------ power
def pole(k, trafo):
    g = np.random.default_rng(5); w = "Pr_WoodPole"; H = 10.6; k.pipe([(.02 * math.sin(z * .5), .015 * math.sin(z * .8 + 1), z) for z in np.linspace(-.1, H, 12)], [.175 - .065 * i / 11 for i in range(12)], w, 18); k.cyl(.115, .015, (.02 * math.sin(H * .5), .015 * math.sin(H * .8 + 1), H), "Trim_Aluminium", 18)
    x = .13; k.box((.10, 2.5, .13), (x, 0, 9.75), w, bevel=.01); [k.box((.006, .035, .85), (x + .03, s * .42, 9.42), "Metal_Rust") for s in ()]; [k.pipe([(x + .055, s * .72, 9.72), (.12, 0, 9.05)], .014, "Metal_Grey", 6) for s in (1, -1)]; k.cyl(.016, .34, (.05, 0, 9.75), "Metal_Rust", 6, axis="x")
    ins = lambda x, y, z, s=1: (k.cyl(.012, .10 * s, (x, y, z), "Metal_Grey", 8), k.lathe([(.022, .07), (.050, .085), (.052, .105), (.030, .12), (.056, .135), (.058, .155), (.032, .17), (.045, .185), (.045, .205), (.030, .215), (.040, .235), (.028, .255), (0, .26)], (x, y, z), "Trim_Coral" if False else "Metal_White", 16))
    for i, y in enumerate((-1.12, .62, 1.12)): ins(x, y, 9.81); k.point(f"wire_{i + 1}", x, y, 10.05)
    k.cyl(.05, .09, (.17, 0, 8.05), "Metal_White", 14); k.box((.12, .04, .02), (.15, 0, 8.03), "Metal_Grey"); k.point("wire_4", .19, 0, 8.10); k.pipe([(-.172, 0, .1), (-.165, 0, 3), (-.145, 0, 8)], .008, "Trim_Aluminium", 6); k.box((.004, .055, .08), (.170, 0, 1.9), "Trim_Aluminium"); [k.cyl(.006, .012, (.166, y, z), "Metal_Rust", 6, axis="x") for y, z in ((.03, 1.4), (-.04, 1.62), (.02, 2.2), (-.02, 1.2))]
    if not trafo: return
    with k.at((-.42, 0, 8.35)):
        k.lathe([(0, -.03), (.24, -.03), (.265, 0), (.265, .78), (.275, .79), (.275, .83), (.25, .86), (.12, .90), (0, .91)], (0, 0, 0), "Metal_Grey", 28); [k.lathe([(.267, z), (.273, z + .01), (.273, z + .03), (.267, z + .04)], (0, 0, 0), "Metal_Grey", 28) for z in (.18, .55)]; [k.box((.03, .010, .50), (.275 * C(a), .275 * S_(a), .38), "Metal_Grey", yaw=a) for a in range(110, 251, 20)]
        for y in (-.12, .12): k.lathe([(.03, .86), (.055, .90), (.035, .93), (.060, .96), (.038, .99), (.055, 1.02), (.03, 1.06), (.014, 1.08), (.014, 1.13), (0, 1.13)], (-.02, y, 0), "Metal_White", 14); k.pipe(bez((-.02, y, 1.12), (.0, y * 1.4, 1.40), (.35, y * 2.5, 1.2), (.52, -1.12 if y < 0 else .62, 1.42), 10), .006, "Plastic_Black", 5)
        for z in (.15, .62): k.box((.22, .10, .08), (.27, 0, z), "Metal_Grey", bevel=.008)
        [k.pipe(bez((.10, .26 * s, .50), (.2, .42 * s, .30), (.45, .2 * s, -.1), (.58, .02 * s, -.27), 10), .009, "Plastic_Black", 6) for s in (1, -1)]; k.box((.004, .12, .09), (-.267, 0, .42), "Plastic_Yellow")
    with k.at((.24, -.45, 9.35)): k.lathe([(.02, 0), (.035, .02), (.02, .05), (.035, .08), (.02, .11), (.035, .14), (.02, .17), (.035, .20), (.02, .23)], (0, 0, 0), "Metal_White", 12); k.pipe([(.05, 0, .01), (.09, 0, .22)], .011, "Metal_Rust", 6)


prop("power_pole", "box", "wooden power pole 10.6 m, wires run along X; points wire_1..wire_4", n=30)(lambda k: pole(k, False))
prop("power_pole_trafo", "box", "the same pole with a transformer", n=12)(lambda k: pole(k, True))


@prop("wire_unit", "none", "hanging wire of length 1 along +X with sag 1: scale it (distance, 1, sag) and turn it from pole to pole", n=260, views=[("full", (.5, -2.0, .2), (.5, 0, -.4), 35)])
def _(k): n = 20; k.pipe([(i / n, 0, -4 * (i / n) * (1 - i / n)) for i in range(n + 1)], .011, "Plastic_Black", 5, caps=False)


# ------------------------------------------------------------------ in the ground
@prop("manhole", "none", "manhole cover 0.75 m, stands 1 cm out of the asphalt", n=60)
def _(k):
    m = "Pr_CastIron"; k.lathe([(.375, 0), (.372, .009), (.330, .012), (.327, .004), (.318, .004), (.315, .010), (.300, .010), (.298, .006), (0, .006)], (0, 0, 0), m, 48)
    for r, n in ((.265, 26), (.215, 21), (.165, 16), (.115, 11), (.065, 6)):
        for i in range(n): a = 360 * i / n + r * 700; k.box((.030, .036, .006), (r * C(a), r * S_(a), .0085), m, yaw=a, bevel=.0025)
    [k.cyl(.013, .002, (s * .27, 0, .0055), "Plastic_Black", 12) for s in (1, -1)]


@prop("storm_drain", "none", "kerb drain: iron grate in the gutter, 1.0 x 0.5 m, long side along Y, the kerb is at -X", n=110)
def _(k):
    m = "Pr_CastIron"; k.quad((-.24, -.49, .002), (.24, -.49, .002), (.24, .49, .002), (-.24, .49, .002), "Plastic_Black")
    for s in (1, -1): k.box((.03, 1.0, .014), (s * .235, 0, .007), m, bevel=.003); k.box((.50, .03, .014), (0, s * .485, .007), m, bevel=.003)
    for i in range(19): k.box((.44, .020, .012), (0, -.45 + i * .05, .006), m, bevel=.003)
    for x in (-.08, .08): k.box((.018, .94, .011), (x, 0, .0055), m)


@prop("kerb_ramp", "none", "kerb ramp: origin on the kerb line, falls 15 cm to +X over 1 m, 1.6 m wide with flares; yellow knob plate on the pavement side", n=90)
def _(k):
    c = "Concrete_Slab"; w, f, h, d = .80, .45, .152, 1.0; k.add([(0, -w, h), (0, w, h), (d, w, .004), (d, -w, .004)], [(0, 3, 2, 1)], c)
    for s in (1, -1): V = [(0, s * w, h), (0, s * (w + f), h), (d, s * w, .004), (0, s * (w + f), 0), (0, s * w, 0)]; k.add(V, [(0, 2, 1) if s > 0 else (0, 1, 2), (1, 2, 3) if s > 0 else (1, 3, 2)], c)
    k.box((.07, .02, .01), (.03, w, h), c); k.box((.62, 1.5, .006), (-.36, 0, .153), "Pr_Tactile", bevel=.002); [k.lathe([(.013, 0), (.012, .003), (.008, .005), (0, .005)], (-.62 + i * .058, -.70 + j * .0608, .156), "Pr_Tactile", 8) for i in range(10) for j in range(24)]


@prop("tree_grate", "none", "cast iron tree grate 1.5 x 1.5 m with a 70 cm hole", n=150)
def _(k):
    m = "Pr_CastIron"; k.quad((-.74, -.74, .001), (.74, -.74, .001), (.74, .74, .001), (-.74, .74, .001), "Ground_Soil"); [k.box((.04, 1.5, .018), (s * .73, 0, .009), m, bevel=.003) for s in (1, -1)]; [k.box((1.42, .04, .018), (0, s * .73, .009), m, bevel=.003) for s in (1, -1)]
    k.lathe([(.35, .0), (.35, .019), (.385, .019), (.385, 0)][::-1], (0, 0, 0), m, 48); k.lathe([(.60, .0), (.60, .017), (.62, .017), (.62, 0)][::-1], (0, 0, 0), m, 48)
    for i in range(72):
        a = 5 * i; e = min(.71 / max(abs(C(a)), 1e-6), .71 / max(abs(S_(a)), 1e-6)); r0, r1 = .385, e; k.box((r1 - r0, .020, .014), ((r0 + r1) / 2 * C(a), (r0 + r1) / 2 * S_(a), .007), m, yaw=a)


# ------------------------------------------------------------------ bikes
def bike(k, col, basket=True):
    """Beach cruiser, front to +X, wheels on the ground."""
    R, xr, xf, bb = .335, -.55, .55, (-.10, 0, .30); t = "Rubber"
    for x in (xr, xf):
        k.torus((x, 0, R), R - .022, .024, t, 40, 10, "y"); k.torus((x, 0, R), R - .050, .011, "Trim_Chrome", 40, 6, "y"); k.cyl(.020, .10, (x, 0, R), "Trim_Chrome", 12, axis="y")
        for i in range(28): a = 360 * i / 28; s = 1 if i % 2 else -1; k.pipe([(x + .018 * C(a + 40 * (i % 4 - 1.5)), s * .030, R + .018 * S_(a + 40 * (i % 4 - 1.5))), (x + (R - .055) * C(a), 0, R + (R - .055) * S_(a))], .0013, "Trim_Chrome", 3, caps=False)
        A = range(20, 201, 12) if x < 0 else range(35, 176, 12); V = [(x + (R + .022) * C(a), y, R + (R + .022) * S_(a) - abs(y) * .25) for a in A for y in (-.036, 0, .036)]; n = len(list(A)); k.add(V, [(i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1) for i in range(n - 1) for j in range(2)], col, smooth=True); k.add(V, [(i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j, i * 3 + j) for i in range(n - 1) for j in range(2)], col, smooth=True)
    hd0, hd1, st = (.385, 0, .62), (.345, 0, .78), (-.225, 0, .74); P = lambda a, b, r=.016, m=col: k.pipe([a, b], r, m, 10)
    P(hd0, hd1, .021); P(bb, st, .017); k.pipe(bez(hd0, (.20, 0, .42), (.0, 0, .33), bb, 8), .019, col, 10); k.pipe(bez((.352, 0, .75), (.15, 0, .60), (-.05, 0, .60), (-.205, 0, .665), 8), .016, col, 10)
    for s in (1, -1): k.pipe([(bb[0], s * .02, bb[2]), (-.25, s * .045, .31), (xr, s * .055, R)], .010, col, 8); k.pipe([(-.205, s * .015, .665), (-.32, s * .045, .56), (xr, s * .055, R)], .008, col, 8); k.pipe([(.385, 0, .615), (.40, s * .045, .59), (.43, s * .050, .50), (xf, s * .052, R)], .012, col, 8)
    P(hd1, (.325, 0, .92), .013, "Trim_Chrome"); k.pipe([(.02, .30, 1.00), (.13, .32, 1.01), (.27, .24, .99), (.33, .10, .925), (.33, -.10, .925), (.27, -.24, .99), (.13, -.32, 1.01), (.02, -.30, 1.00)], .011, "Trim_Chrome", 10); [k.pipe([(.02, s * .30, 1.00), (.12, s * .32, 1.01)], .016, "Leather_Brown", 10) for s in (1, -1)]
    P(st, (-.255, 0, .86), .012, "Trim_Chrome"); V = [(-.44, 0), (-.42, .09), (-.34, .11), (-.24, .055), (-.12, .025), (-.09, 0), (-.12, -.025), (-.24, -.055), (-.34, -.11), (-.42, -.09)]; k.prism(V, .865, .925, "Leather_Brown", bottom=True, bevel=.018)
    k.cyl(.085, .006, (bb[0], .045, bb[2]), "Trim_Chrome", 28, axis="y"); k.cyl(.022, .12, bb, "Trim_Chrome", 12, axis="y"); [(k.pipe([(bb[0], s * .062, bb[2]), (bb[0] + s * .12, s * .070, bb[2] - s * .12)], .009, "Trim_Chrome", 6), k.box((.09, .085, .022), (bb[0] + s * .12, s * .125, bb[2] - s * .12), "Plastic_Black", bevel=.005)) for s in (1, -1)]
    k.pipe([(bb[0], .048, bb[2] + .085), (xr, .048, R + .035)], .004, "Plastic_Black", 5); k.pipe([(bb[0], .048, bb[2] - .085), (xr, .048, R - .035)], .004, "Plastic_Black", 5); k.cyl(.035, .008, (xr, .048, R), "Trim_Chrome", 16, axis="y"); k.cyl(.035, .04, (.41, 0, .86), "Trim_Chrome", 16, axis="x") if not basket else None
    k.box((.012, .07, .05), (xr - R - .015, 0, .52), "Plastic_Red", bevel=.006)
    if basket:
        q = lambda z: (.115 + .03 * (z - .72) / .2, .145 + .03 * (z - .72) / .2)
        for z in (.72, .77, .82, .87, .92): a, b = q(z); k.pipe([(.52 + sx * a, sy * b, z) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))], .006 if z > .9 else .004, "Leather_Brown", 5, closed=True)
        for i in range(7):
            for sy in (1, -1): a, b = q(.72); c, d = q(.92); u = -1 + 2 * i / 6; k.pipe([(.52 + u * a, sy * b, .72), (.52 + u * c, sy * d, .92)], .0035, "Leather_Brown", 4); k.pipe([(.52 + sy * a, u * b, .72), (.52 + sy * c, u * d, .92)], .0035, "Leather_Brown", 4)
        k.box((.23, .29, .006), (.52, 0, .72), "Leather_Brown")


prop("bike_pink", "box", "beach cruiser bicycle, pink, stands upright", brk=True, n=14)(lambda k: bike(k, "Trim_Pink"))
prop("bike_aqua", "box", "beach cruiser bicycle, aqua", brk=True, n=14)(lambda k: bike(k, "Trim_Aqua", False))


@prop("bike_rack", "mesh", "rack of four hoops with three bikes, 3 m along Y", n=16)
def _(k):
    for i in range(4): y = -1.2 + i * .8; k.pipe([(-.38, y, 0), (-.38, y, .62)] + [(-.20 - .18 * C(a), y, .62 + .18 * S_(a)) for a in range(20, 90, 20)] + [(.20 + .18 * S_(a), y, .62 + .18 * C(a)) for a in range(0, 90, 20)] + [(.38, y, .60), (.38, y, 0)], .024, "Trim_Aluminium", 12); [k.cyl(.06, .01, (x, y, 0), "Trim_Aluminium", 14) for x in (-.38, .38)]
    for y, c, b, yaw, roll in ((-1.10, "Trim_Pink", True, 180, 5), (-.32, "Trim_Aqua", False, 180, 4), (1.10, "Trim_Yellow", True, 178, -5)):
        with k.at((.05, y, 0), yaw, 0, roll): bike(k, c, b)


@prop("news_stand", "mesh", "newspaper kiosk 2.4 x 1.4 m, 2.75 m high, open to +X, magazines, awning", n=6)
def _(k):
    m = "Metal_Green"; k.box((1.3, 2.4, .10), (-.05, 0, .05), "Metal_Dark", bevel=.01); k.box((.05, 2.36, 2.25), (-.66, 0, 1.22), m, bevel=.01); [k.box((1.16, .05, 2.25), (-.07, s * 1.155, 1.22), m, bevel=.01) for s in (1, -1)]; [k.box((.09, .09, 2.28), (.52, s * 1.14, 1.22), m, bevel=.012) for s in (1, -1)]
    k.box((1.62, 2.72, .07), (.02, 0, 2.40), m, bevel=.02); k.box((1.46, 2.56, .10), (.0, 0, 2.48), "Pr_CreamPaint", bevel=.03); k.box((1.2, 2.3, .10), (-.02, 0, 2.58), m, bevel=.03); k.box((.05, 2.0, .26), (.80, 0, 2.52), "Metal_Dark", bevel=.01); k.quad((.828, -.96, 2.41), (.828, .96, 2.41), (.828, .96, 2.63), (.828, -.96, 2.63), "Sign_PrNews", True); k.awning(2.5, .75, .28, (.80, 0, 2.36), "Awning_Green", drop=.12, frame="Trim_White", scallop=.10)
    k.box((.72, 2.24, .80), (.10, 0, .50), m, bevel=.012); [k.box((.012, .66, .56), (.464, y, .50), "Pr_CreamPaint", bevel=.01) for y in (-.74, 0, .74)]; k.box((.78, 2.28, .045), (.12, 0, .92), "Pr_Teak", bevel=.008)
    with k.at((.30, 0, 1.02), 0, -62):                                                                                                                                                        # sloped display on the counter
        k.box((.02, 2.2, .46), (0, 0, .0), "Pr_Teak"); k.quad((.013, -1.08, -.21), (.013, 1.08, -.21), (.013, 1.08, .21), (.013, -1.08, .21), "Sign_PrMags", True)
    for i in range(3): z = 1.30 + i * .32; k.box((.10, 2.24, .02), (-.56, 0, z), "Pr_Teak"); q = i / 4; k.add([(-.55, -1.08, z + .01), (-.55, 1.08, z + .01), (-.61, 1.08, z + .30), (-.61, -1.08, z + .30)], [(0, 1, 2, 3)], "Sign_PrMags", [[(0, q), (1, q), (1, q + .25), (0, q + .25)]])
    for s in (1, -1): V = [(-.55, s * 1.12, 1.05), (.40, s * 1.12, 1.05), (.40, s * 1.12, 1.95), (-.55, s * 1.12, 1.95)]; k.add(V, [(3, 2, 1, 0) if s < 0 else (0, 1, 2, 3)], "Sign_PrMags", [[(0, 1), (.43, 1), (.43, 0), (0, 0)]] if s < 0 else [[(.5, 0), (.93, 0), (.93, 1), (.5, 1)]])
    g = np.random.default_rng(4); [k.box((.27, .20, .05 + .03 * g.random()), (-.05 + .02 * g.random(), y, .97), "Trim_White" if i % 2 else "Trim_Cream", yaw=float(g.normal() * 5), bevel=.003) for i, y in enumerate((-.9, -.62, -.34, .55, .85))]; k.light("point", (.35, 0, 2.25), lumens=700, color="ffd9a0", radius=5); k.point("counter", 1.1, 0, 0, 180); k.point("seller", -.35, 0, .1, 0)


@prop("bus_stop_pole", "box", "bus stop pole with flag and timetable, 2.9 m; flag points to +Y", brk=True, n=14)
def _(k):
    post(k, 2.95, .036, "Metal_Blue"); k.plate([(y + .32, z) for y, z in rrect(.5, .7, .04, 2.50)], -.012, .012, "Metal_Blue", "Sign_PrBusstop", "Sign_PrBusstop"); [k.pipe([(0, 0, z), (0, .10, z)], .012, "Metal_Blue", 8) for z in (2.78, 2.22)]; k.box((.05, .34, .50), (.055, 0, 1.42), "Metal_Dark", bevel=.01); k.quad((.081, -.14, 1.21), (.081, .14, 1.21), (.081, .14, 1.63), (.081, -.14, 1.63), "Sign_PrPosterRegatta", True)


# ------------------------------------------------------------------ fences (2.5 m along Y, posts at both ends so that panels meet)
@prop("fence_chain", "box", "chain-link fence panel 2.5 x 2.0 m, real wire mesh", brk=True, n=160)
def _(k):
    L, H, m = 2.5, 2.0, "Trim_Aluminium"; [(k.cyl(.030, H + .06, (0, s * L / 2, 0), m, 14), k.lathe([(.034, 0), (.034, .03), (.018, .055), (0, .06)], (0, s * L / 2, H + .04), m, 14), k.lathe([(0, 0), (.10, 0), (.09, .02), (.03, .035)], (0, s * L / 2, 0), "Concrete_Smooth", 14)) for s in (1, -1)]; k.pipe([(0, -L / 2, H), (0, L / 2, H)], .021, m, 12); k.pipe([(0, -L / 2, .06), (0, L / 2, .06)], .004, m, 6); [k.torus((0, s * L / 2, z), .033, .005, m, 14, 5) for s in (1, -1) for z in (.35, .8, 1.25, 1.7)]
    d, r, z0, z1 = .075, .0019, .05, H - .01; h = z1 - z0; n = int((L + h) / d) + 1
    for i in range(n):
        for s in (1, -1):
            y0 = -L / 2 + i * d - h; a, b = 0.0, 1.0; lo, hi = -L / 2 + .03, L / 2 - .03; t0, t1 = max(0, (lo - y0) / h), min(1, (hi - y0) / h)                                                 # clipped diagonal
            if t1 - t0 > .01: k.pipe([(s * .002, s * (y0 + h * t0), z0 + h * t0), (s * .002, s * (y0 + h * t1), z0 + h * t1)], r, m, 3, caps=False)


@prop("fence_picket", "box", "white picket fence panel 2.5 x 1.05 m", brk=True, n=180)
def _(k):
    L, m = 2.5, "Pr_WoodWhite"; g = np.random.default_rng(2)
    for s in (1, -1): k.box((.10, .10, 1.10), (0, s * L / 2, .55), m, bevel=.008); k.box((.13, .13, .03), (0, s * L / 2, 1.11), m, bevel=.008); k.add([(sx * .05, s * L / 2 + sy * .05, 1.125) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(0, s * L / 2, 1.18)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m)
    for z in (.28, .80): k.box((.035, L - .08, .085), (-.025, 0, z), m, bevel=.005)
    n = 17
    for i in range(n):
        y = -L / 2 + .05 + (L - .10) * (i + .5) / n; h = 1.0 + .02 * g.normal() * .4; w = .075
        with k.at((.004, y, .06), 0, 0, float(g.normal() * .35)): k.plate([(w / 2, 0), (w / 2, h - .10), (w / 2 - .012, h - .075), (0, h - .02), (-w / 2 + .012, h - .075), (-w / 2, h - .10), (-w / 2, 0)], 0, .020, m)
        [k.cyl(.004, .003, (.0255, y + q, z), "Trim_Aluminium", 6, axis="x") for z in (.28, .80) for q in (-.012, .012)]


@prop("fence_wall", "box", "garden wall panel 2.5 x 1.25 m: stucco with a field of breeze blocks, one pier at -Y", n=170)
def _(k):
    L, m, t = 2.5, "Stucco_White", .16; k.box((.30, .30, 1.36), (0, -L / 2, .68), m, bevel=.012); k.box((.38, .38, .07), (0, -L / 2, 1.395), "Concrete_White", bevel=.018); k.box((t, L, .30), (0, 0, .15), m); k.box((t, L, .10), (0, 0, 1.15), m); k.box((t + .09, L, .06), (0, 0, 1.23), "Concrete_White", bevel=.015); n = 8; s = .10 * 0 + 2.2 / 8; z0 = .30; h = .80; rows = 3; q = h / rows
    k.box((t, .15, h), (0, L / 2 - .075, z0 + h / 2), m); b = "Concrete_White"; y0 = -L / 2 + .15; w = (L - .30) / n
    for i in range(n):
        for j in range(rows):
            with k.at((0, y0 + (i + .5) * w, z0 + (j + .5) * q)):
                [k.box((t * .9, .022, q), (0, e * (w / 2 - .011), 0), b) for e in (1, -1)]; [k.box((t * .9, w - .04, .022), (0, 0, e * (q / 2 - .011)), b) for e in (1, -1)]; R = min(w, q) / 2 - .020; N = 20; V = [(x, r * C(360 * a / N), r * S_(360 * a / N)) for x, r in ((t * .42, R), (t * .42, R - .024), (-t * .42, R - .024), (-t * .42, R)) for a in range(N)]
                k.add(V, [(c * N + a, c * N + (a + 1) % N, ((c + 1) % 4) * N + (a + 1) % N, ((c + 1) % 4) * N + a) for c in range(4) for a in range(N)], b, smooth=True)


def bars(k, y0, y1, h, m, gap=.125, tip=True, top=lambda y: 0):
    n = max(1, round((y1 - y0) / gap))
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n; e = h + top(y); k.box((.016, .016, e - .08), (0, y, .08 + (e - .08) / 2), m)
        if tip: k.lathe([(.008, 0), (.017, .012), (.006, .024), (.018, .045), (.010, .085), (0, .115)], (0, y, e), m, 8)
@prop("fence_iron", "box", "black iron fence panel 2.5 x 1.7 m", n=130)
def _(k):
    L, m = 2.5, "Metal_Dark"
    for s in (1, -1): k.box((.065, .065, 1.70), (0, s * L / 2, .85), m, bevel=.004); k.box((.09, .09, .025), (0, s * L / 2, 1.71), m, bevel=.004); k.ball((0, s * L / 2, 1.765), .045, m, 14, 8)
    for z in (.14, 1.28, 1.46): k.box((.035, L - .06, .022), (0, 0, z), m)
    bars(k, -L / 2, L / 2, 1.52, m); n = 20; [k.torus((0, -L / 2 + L * (i + .5) / n, 1.37), .050, .006, m, 16, 5, "x") for i in range(n)]


@prop("gate_iron", "mesh", "double drive gate 3.6 m, closed, iron with a curved top, between two stucco piers", n=14)
def _(k):
    m = "Metal_Dark"; W = 1.8
    for s in (1, -1):
        k.box((.46, .46, 2.05), (0, s * (W + .26), 1.025), "Stucco_White", bevel=.02); k.box((.58, .58, .10), (0, s * (W + .26), 2.09), "Concrete_White", bevel=.025); k.lathe([(.10, 0), (.12, .02), (.07, .05), (.13, .12), (.15, .20), (.13, .28), (.06, .34), (0, .36)], (0, s * (W + .26), 2.13), "Concrete_White", 24); top = lambda y: .42 * (1 - (abs(y) / W))**1.4 if abs(y) < W else 0; m0, m1 = (.02, W - .01) if s > 0 else (-W + .01, -.02)
        for y in (m0, m1): k.box((.045, .045, 1.55 + top(y)), (0, y, .06 + (1.55 + top(y)) / 2), m)
        [k.box((.035, W - .04, .04), (0, (m0 + m1) / 2, z), m) for z in (.12, .62, 1.30)]; k.pipe([(0, m0 + (m1 - m0) * i / 14, 1.60 + top(m0 + (m1 - m0) * i / 14)) for i in range(15)], .018, m, 8); bars(k, m0, m1, 1.60, m, .115, True, top); [k.torus((0, m0 + (m1 - m0) * (i + .5) / 6, 1.45), .10, .008, m, 20, 6, "x") for i in range(6)]; [k.box((.07, .05, .06), (0, s * (W + .02), z), m, bevel=.005) for z in (.35, 1.35)]
    k.box((.05, .16, .20), (.01, .0, 1.02), "Trim_Brass", bevel=.008); k.pipe([(.05, .05, 1.0), (.09, .05, 1.0), (.09, .13, 1.0)], .009, "Trim_Brass", 8)


@prop("gate_picket", "box", "white garden gate 1.1 m with an arch, closed", n=36)
def _(k):
    m = "Pr_WoodWhite"; W = 1.1
    for s in (1, -1): k.box((.11, .11, 1.30), (0, s * (W / 2 + .055), .65), m, bevel=.008); k.box((.15, .15, .03), (0, s * (W / 2 + .055), 1.31), m, bevel=.008); k.ball((0, s * (W / 2 + .055), 1.375), .06, m, 14, 8)
    [k.box((.035, W - .04, .09), (-.025, 0, z), m, bevel=.005) for z in (.25, .85)]
    with k.at((-.026, 0, .55), 0, 0, 29): k.box((.03, 1.05, .08), (0, 0, 0), m)
    for i in range(8): y = -W / 2 + .06 + (W - .12) * i / 7; h = .95 + .16 * math.cos(y / W * PI); w = .078; k.plate([(y + w / 2, .06), (y + w / 2, h - .02), (y, h + .035), (y - w / 2, h - .02), (y - w / 2, .06)], .0, .02, m)
    [k.box((.012, .22, .035), (.030, W / 2 - .14, z), "Metal_Dark") for z in (.25, .85)]; k.box((.03, .08, .05), (.032, -W / 2 + .05, .78), "Metal_Dark", bevel=.006)


if __name__ == "__main__": main()
