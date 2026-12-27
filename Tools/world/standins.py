"""Blender: street and beach objects that the town needs before (or in case) the AI made ones arrive. Same sizes and names as in PROPS.md with s_ in front; dress.py takes them only while the real one is missing.
Also the pieces that nobody else makes: gate and market stalls of Calle Luna, wheel stops, pallets.   bash Tools/world/built.sh works for these ids too."""
exec(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "built.py"), encoding="utf-8").read().split("for n in (ARGS or list(JOBS)):")[0])
JOBS.clear(); V3 = Vector; ring_ = lambda r, n, a0=0: [(r * cos(rad(a0 + 360 * i / n)), r * sin(rad(a0 + 360 * i / n))) for i in range(n)]
CAM = [("a", (3.2, -2.6, 1.9), (0, 0, .7), 45)]


def thing(id, views=None, col="box"):
    def deco(f):
        def run(): k = new("s_" + id if not id.startswith("_") else id[1:]); f(k); r = done(k, views or CAM); p = f"{plan.ROOT}/SourceArt/Models/built/{k.id}.json"; import json; j = json.load(open(p)); j["collision"] = col; json.dump(j, open(p, "w"), indent=1)
        JOBS[id.lstrip("_")] = run; return f
    return deco


def tyre(k, z, r=.31, w=.2, mat="Rubber"): k.lathe([(r * .58, z), (r * .86, z - .0), (r * .97, z + .03), (r, z + w * .3), (r, z + w * .7), (r * .97, z + w - .03), (r * .86, z + w), (r * .58, z + w), (r * .55, z + w * .5), (r * .58, z)], (0, 0, 0), mat, 26)


@thing("hydrant", col="hull")
def _(k):
    Y, R = "Trim_Yellow", "Trim_Red"; k.lathe([(0, 0), (.17, 0), (.17, .035), (.13, .045), (.125, .07), (.112, .10), (.11, .47), (.128, .49), (.13, .53), (.118, .55)], (0, 0, 0), Y, 28); k.lathe([(.118, .55), (.135, .555), (.137, .585), (.118, .60), (.112, .64), (.092, .69), (.055, .725), (.03, .735), (.03, .78), (0, .785)], (0, 0, 0), R, 28)
    for a, r, l in ((0, .068, .19), (90, .046, .17), (270, .046, .17)):
        with k.at((0, 0, .41), a, 90): k.lathe([(r * .9, .08), (r * .9, l - .055), (r * 1.18, l - .05), (r * 1.18, l - .01), (r, l), (r * .45, l + .01), (r * .42, l + .035), (0, l + .036)], (0, 0, 0), R if a else Y, 20)
    [k.lathe([(0, 0), (.014, 0), (.014, .02), (0, .022)], (.148 * cos(a), .148 * sin(a), .034), "Metal_Dark", 6) for a in np.arange(0, 6.28, pi / 4)]; k.tube([(.02, .16, .40), (.10, .14, .28), (.15, .06, .33), (.19, 0, .36)], .007, "Metal_Grey", 5)


@thing("trash_bin", col="box")
def _(k):
    k.lathe([(0, .0), (.24, 0), (.245, .05), (.23, .07)], (0, 0, 0), "Metal_Dark", 28); k.lathe([(.195, .06), (.20, .80)], (0, 0, 0), "Metal_Dark", 24)
    for i in range(22): a = 2 * pi * i / 22; k.box((.014, .042, .74), (.235 * cos(a), .235 * sin(a), .44), "Metal_Green", bevel=.004, yaw=math.degrees(a))
    [k.lathe([(.243, z), (.250, z + .004), (.250, z + .036), (.243, z + .04)], (0, 0, 0), "Metal_Green", 28) for z in (.10, .74)]; k.lathe([(.255, .80), (.262, .82), (.262, .86), (.24, .885)], (0, 0, 0), "Metal_Green", 28); [k.box((.025, .025, .14), (.215 * cos(a), .215 * sin(a), .93), "Metal_Green") for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]; k.lathe([(.26, .985), (.262, 1.0), (.23, 1.05), (.14, 1.085), (0, 1.10)], (0, 0, 0), "Metal_Green", 28); k.lathe([(0, 1.095), (.02, 1.10), (.022, 1.12), (0, 1.13)], (0, 0, 0), "Trim_Brass", 10)


@thing("trash_beach", col="hull")
def _(k): k.lathe([(0, 0), (.285, 0), (.29, .02), (.283, .04), (.283, .27), (.293, .285), (.283, .30), (.283, .56), (.293, .575), (.283, .59), (.283, .83), (.292, .85), (.283, .86)], (0, 0, 0), "Metal_Blue", 30); k.lathe([(.30, .855), (.302, .90), (.27, .925), (0, .955)], (0, 0, 0), "Metal_Yellow", 30); k.box((.10, .22, .02), (.24, 0, .925), "Plastic_Black", bevel=.006); k.lathe([(0, .012), (.42, .0)][::-1], (0, 0, 0), "Ground_Sand", 20)


@thing("newspaper_box", col="box")
def _(k):
    k.box((.34, .34, .035), (0, 0, .018), "Metal_Dark", bevel=.008); k.box((.10, .10, .38), (0, 0, .22), "Metal_Dark", bevel=.01); k.box((.42, .50, .66), (0, 0, .73), "Metal_Red", bevel=.025); k.box((.44, .52, .05), (-.005, 0, 1.075), "Metal_Red", bevel=.02); k.box((.02, .40, .36), (.212, 0, .82), "Trim_Black", bevel=.006); k.quad((.224, -.18, .66), (.224, .18, .66), (.224, .18, .98), (.224, -.18, .98), "Paper"); [k.box((.004, .30, h), (.226, 0, z), "Trim_Black") for z, h in ((.94, .035), (.885, .012), (.86, .012))]; k.box((.004, .16, .13), (.226, -.07, .76), "Plastic_Grey"); k.box((.03, .24, .025), (.23, 0, .615), "Trim_Chrome", bevel=.006); k.box((.012, .40, .09), (.212, 0, .50), "Trim_White", bevel=.003)


@thing("parking_meter", col="box")
def _(k):
    k.box((.30, .30, .02), (0, 0, .01), "Metal_Dark", bevel=.005); k.box((.17, .26, 1.30), (0, 0, .67), "Metal_Grey", bevel=.03); k.box((.20, .29, .34), (.005, 0, 1.38), "Metal_Blue", bevel=.03); k.box((.01, .17, .11), (.107, 0, 1.46), "Screen_Blue"); [k.box((.012, .028, .02), (.107, y, z), "Plastic_Grey", bevel=.004) for y in (-.06, -.02, .02, .06) for z in (1.36, 1.33)]; k.box((.012, .09, .012), (.107, .03, 1.29), "Trim_Black"); k.box((.012, .10, .05), (.09, 0, 1.05), "Trim_Black", bevel=.004); k.box((.006, .18, .20), (.088, 0, .82), "Trim_White"); k.box((.007, .10, .13), (.0885, 0, .83), "Plastic_Blue")
    with k.at((0, 0, 1.62), 0, -14): k.box((.24, .30, .018), (0, 0, 0), "Glass_Tower_Blue", bevel=.003); k.box((.25, .31, .012), (0, 0, -.012), "Metal_Grey", bevel=.003)
    k.box((.03, .03, .08), (0, 0, 1.58), "Metal_Grey")


@thing("mailbox", col="box")
def _(k):
    n = 12; P = [(-.24, .24), (.24, .24)] + [(.24 * cos(a), 1.02 + .24 * sin(a)) for a in np.linspace(0, pi, n)]; V = [(x, s * .25, z) for s in (-1, 1) for x, z in P]; m = len(P); k.add(V, [tuple(range(m)), tuple(range(m, 2 * m))[::-1]], "Metal_Teal"); k.add(V, [((i + 1) % m, i, m + i, m + (i + 1) % m) for i in range(m)], "Metal_Teal", smooth=True); [k.box((.05, .05, .26), (x * .2, y * .21, .13), "Metal_Dark", bevel=.008) for x in (-1, 1) for y in (-1, 1)]; k.box((.02, .36, .10), (.235, 0, 1.05), "Metal_Dark", bevel=.006); k.box((.03, .30, .02), (.262, 0, 1.0), "Trim_Chrome", bevel=.005); k.box((.006, .30, .22), (.243, 0, .72), "Trim_White", bevel=.002); [k.box((.007, .22, .014), (.2435, 0, z), "Trim_Navy") for z in (.79, .75, .71, .67)]; [k.box((.50, .012, .03), (0, s * .252, z), "Metal_Teal", bevel=.004) for s in (-1, 1) for z in (.30, .98)]


def vending(k, body, wave, goods):
    k.box((.78, .92, 1.80), (0, 0, .925), body, bevel=.025); [k.box((.06, .06, .05), (x, y, .025), "Metal_Dark") for x in (-.3, .3) for y in (-.38, .38)]; k.box((.03, .60, 1.26), (.392, -.12, 1.08), "Trim_Black", bevel=.01); g = random.Random(len(body))
    for r in range(5):
        z = .55 + r * .235; k.box((.012, .54, .012), (.412, -.12, z), "Trim_Chrome")
        for i in range(7):
            y = -.36 + i * .08
            if goods == "can": k.lathe([(0, 0), (.026, 0), (.03, .01), (.03, .105), (.024, .118), (0, .118)], (.424, y, z + .006), g.choice(["Plastic_Red", "Plastic_Blue", "Plastic_Yellow", "Plastic_Orange", "Trim_Aqua", "Trim_Pink", "Trim_Green"]), 10)
            else: k.box((.03, .066, g.uniform(.10, .15)), (.42, y, z + .075), g.choice(["Plastic_Red", "Plastic_Blue", "Plastic_Yellow", "Plastic_Orange", "Trim_Green", "Trim_Coral"]), bevel=.008)
    k.quad((.452, -.42, .47), (.452, .18, .47), (.452, .18, 1.69), (.452, -.42, 1.69), "Glass_Store"); [k.box((.07, a, b), (.42, y, z), body, bevel=.008) for a, b, y, z in ((.64, .05, -.12, .45), (.64, .05, -.12, 1.71), (.05, 1.3, -.44, 1.08), (.05, 1.3, .20, 1.08))]
    k.box((.02, .20, .92), (.395, .335, 1.20), "Metal_Grey", bevel=.008); k.box((.008, .13, .08), (.407, .335, 1.52), "Screen_Blue"); [k.box((.012, .03, .022), (.408, .295 + .04 * (i % 3), 1.40 - .032 * (i // 3)), "Plastic_White", bevel=.004) for i in range(12)]; k.box((.01, .09, .02), (.408, .335, 1.20), "Trim_Black"); k.box((.012, .07, .10), (.408, .335, 1.08), "Trim_Black", bevel=.004); k.box((.02, .56, .16), (.395, -.12, .29), "Trim_Black", bevel=.01); k.box((.012, .50, .11), (.408, -.12, .285), "Plastic_Grey", bevel=.004)
    [k.box((.006, .90, .05), (.393, 0, z), m) for z, m in ((1.78, wave[0]), (.14, wave[1]))]; [k.box((.70, .006, .28), (0, s * .462, z), m) for s in (-1, 1) for z, m in ((.6, wave[0]), (.95, wave[1]), (1.3, wave[0]))]


@thing("vending_soda")
def _(k): vending(k, "Trim_Aqua", ("Trim_Coral", "Trim_White"), "can")
@thing("vending_snack")
def _(k): vending(k, "Trim_Navy", ("Trim_Yellow", "Trim_White"), "bag")


@thing("dumpster", [("a", (4.5, -3.6, 2.4), (0, 0, .7), 42)])
def _(k):
    G = "Metal_Green"; V = [(-.52, -.95, .16), (.52, -.95, .16), (.52, .95, .16), (-.52, .95, .16), (-.60, -.97, 1.22), (.66, -.97, 1.02), (.66, .97, 1.02), (-.60, .97, 1.22)]; k.add(V, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], G)
    [k.box((.05, .05, .86), (.60 + .02, y, .60), G, bevel=.01) for y in (-.6, -.2, .2, .6)]; [k.box((.07, 1.98, .07), p, G, bevel=.012) for p in ((.66, 0, 1.0), (-.60, 0, 1.20))]; [k.sweep([(-.035, -.035), (.035, -.035), (.035, .035), (-.035, .035)], [(-.60, s * .98, 1.20), (.66, s * .98, 1.0)], G) for s in (-1, 1)]; [k.box((.34, .06, .09), (-.02, s * 1.01, .74), G, bevel=.012) for s in (-1, 1)]
    for s in (-1, 1):
        with k.at((.03, s * .485, 1.155), 0, 9.0): k.box((1.36, .93, .035), (0, 0, 0), "Plastic_Black", bevel=.012); [k.box((1.1, .05, .02), (0, y, .024), "Plastic_Black", bevel=.006) for y in (-.28, 0, .28)]
    for x in (-.4, .42):
        for y in (-.8, .8): k.box((.05, .10, .08), (x, y, .14), "Metal_Dark"); k.cyl(.075, .05, (x, y, .075), "Rubber", 16, axis="y")
    k.box((.004, .42, .30), (.605, .3, .60), "Trim_White") if False else None


@thing("beach_umbrella", col="hull")
def _(k):
    n = 8; R, Z0, Z1 = 1.12, 1.92, 2.28; P = ring_(R, n, 22.5)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; m = "Fabric_Coral" if i % 2 else "Fabric_White"; g = lambda s, t: V3(((a[0] * (1 - s) + b[0] * s) * t, (a[1] * (1 - s) + b[1] * s) * t, Z1 - (Z1 - Z0) * t ** 1.6 - .035 * sin(pi * s) * t)); T = 6; Q = [[g(s / 3, t / T) for s in range(4)] for t in range(T + 1)]; F = [(4 * t + s, 4 * t + 4 + s, 4 * t + 5 + s, 4 * t + 1 + s) for t in range(T) for s in range(3)]; V = [p for r in Q for p in r]; k.add(V, F, m, smooth=True); k.add([p - V3((0, 0, .006)) for p in V], [f[::-1] for f in F], m, smooth=True); e = Q[T]; k.add([*e, *(p - V3((0, 0, .11 + .03 * sin(pi * j / 3))) for j, p in enumerate(e))], [(j, j + 4, j + 5, j + 1) for j in range(3)], m); k.add([*e, *(p - V3((0, 0, .11 + .03 * sin(pi * j / 3))) for j, p in enumerate(e))], [(j + 1, j + 5, j + 4, j) for j in range(3)], m); k.tube([(0, 0, Z1 - .06), (a[0] * .98, a[1] * .98, Z0 - .01)], .007, "Trim_Aluminium", 5)
    k.lathe([(.022, 0), (.022, 2.30), (.035, 2.31), (.03, 2.36), (0, 2.38)], (0, 0, 0), "Wood_Teak", 12); k.lathe([(.34, -.02), (.24, .06), (.10, .13), (.03, .155)], (0, 0, 0), "Ground_Sand", 18)


@thing("sunlounger", [("a", (2.6, -2.2, 1.5), (0, 0, .3), 42)])
def _(k):
    W_ = "Wood_Teak"; [k.box((1.95, .06, .07), (0, s * .33, .27), W_, bevel=.01) for s in (-1, 1)]; [k.box((.06, .06, .27), (x, s * .33, .135), W_, bevel=.01) for x in (-.85, .80) for s in (-1, 1)]; [k.box((.075, .62, .02), (-.02 + i * .095, 0, .315), W_, bevel=.004) for i in range(11)]
    with k.at((-.10, 0, .315), 0, 38): [k.box((.075, .62, .02), (-.05 - i * .095, 0, 0), W_, bevel=.004) for i in range(9)]; k.box((.84, .60, .075), (-.44, 0, .05), "Fabric_White", bevel=.03); k.box((.24, .42, .09), (-.74, 0, .12), "Fabric_Teal", bevel=.04)
    k.box((1.05, .60, .075), (.42, 0, .37), "Fabric_White", bevel=.03)
    with k.at((.72, 0, .45), 90, 0, 90): k.lathe([(0, -.22), (.06, -.22), (.062, .22), (0, .22)], (0, 0, 0), "Awning_Blue", 14)


@thing("cooler")
def _(k): k.box((.34, .56, .30), (0, 0, .16), "Plastic_Blue", bevel=.03); k.box((.37, .59, .07), (0, 0, .345), "Plastic_White", bevel=.025); [k.box((.03, .05, .09), (0, s * .29, .30), "Plastic_White", bevel=.008) for s in (-1, 1)]; k.tube([(0, -.31, .32), (0, -.31, .45), (0, -.24, .485), (0, .24, .485), (0, .31, .45), (0, .31, .32)], .012, "Plastic_White", 8); k.box((.02, .10, .05), (.178, 0, .325), "Plastic_White", bevel=.006)


@thing("cafe_table", [("a", (2.2, -1.9, 1.5), (0, 0, .45), 42)], "mesh")
def _(k):
    k.lathe([(0, 0), (.22, 0), (.22, .02), (.05, .04), (.028, .08), (.028, .69), (.10, .705), (.10, .712)], (0, 0, 0), "Metal_Dark", 20); k.lathe([(0, .712), (.34, .712), (.35, .725), (.345, .74), (0, .742)], (0, 0, 0), "Marble_White", 32); k.lathe([(.028, .742), (.038, .80), (.036, .80), (.026, .75), (0, .75)], (.1, .08, 0), "Plastic_White", 14); k.lathe([(0, .742), (.065, .745), (.07, .752)], (.1, .08, 0), "Plastic_White", 16); k.lathe([(0, .742), (.03, .742), (.035, .80), (.02, .82), (.02, .84), (0, .84)], (-.08, -.12, 0), "Trim_Coral", 12)
    for s in (-1, 1):
        with k.at((0, s * .60, 0), -90 * s):
            [k.tube([(x * .19, y * .19, 0), (x * .165, y * .165, .44)], .014, "Wood_Dark", 6) for x in (-1, 1) for y in (-1, 1)]; k.lathe([(0, .43), (.20, .43), (.215, .445), (.205, .465), (0, .47)], (0, 0, 0), "Wood_Yellow", 22)
            for i in range(9): a = rad(120 + 120 * i / 8); k.tube([(.20 * cos(a), .20 * sin(a), .45), (.245 * cos(a), .235 * sin(a), .84)], .009, "Wood_Dark", 5)
            k.tube([(.248 * cos(rad(a)), .238 * sin(rad(a)), .85) for a in range(112, 251, 12)], .016, "Wood_Dark", 8); k.tube([(.226 * cos(rad(a)), .218 * sin(rad(a)), .64) for a in range(112, 251, 12)], .010, "Wood_Dark", 6)


@thing("planter_big", [("a", (3.2, -2.6, 2.0), (0, 0, .7), 42)], "hull")
def _(k):
    w = .46; k.prism([(-w, -w), (w, -w), (w, w), (-w, w)], 0, .06, "Concrete_White"); V = [(-.42, -.42, .06), (.42, -.42, .06), (.42, .42, .06), (-.42, .42, .06), (-w, -w, .62), (w, -w, .62), (w, w, .62), (-w, w, .62)]; k.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "Concrete_White"); [k.box((2 * w + .06, .09, .07), (0, s * (w - .02), .645), "Concrete_White", bevel=.015) for s in (-1, 1)]; [k.box((.09, 2 * w - .09, .07), (s * (w - .02), 0, .645), "Concrete_White", bevel=.015) for s in (-1, 1)]; k.quad((-w + .05, -w + .05, .615), (w - .05, -w + .05, .615), (w - .05, w - .05, .615), (-w + .05, w - .05, .615), "Ground_Soil")
    k.prop("palm_cluster_s", (0, 0, .58), 20, .72); [k.prop("flowers_pink", (x * .26, y * .26, .6), 40 * x + 90 * y, .62) for x in (-1, 1) for y in (-1, 1)]


@thing("planter_agave", col="hull")
def _(k): k.lathe([(0, 0), (.20, 0), (.22, .03), (.29, .40), (.33, .42), (.335, .49), (.30, .50), (.285, .46), (0, .45)], (0, 0, 0), "Stucco_Terracotta", 28); k.lathe([(0, .462), (.285, .455)][::-1], (0, 0, 0), "Ground_Soil", 20); k.prop("agave", (0, 0, .44), 30, .55)


@thing("fountain", [("a", (6, -5, 3.0), (0, 0, 1.0), 42)], "mesh")
def _(k):
    C_ = "Concrete_White"; k.lathe([(1.95, 0), (1.95, .05), (1.80, .07), (1.78, .40), (1.86, .43), (1.90, .50), (1.86, .56), (1.66, .56), (1.62, .50), (1.60, .12), (0, .12)], (0, 0, 0), C_, 48); k.lathe([(.55, .12), (.40, .20), (.28, .34), (.22, .60), (.24, .95), (.34, 1.05), (.80, 1.16), (.95, 1.26), (.96, 1.32), (.90, 1.32), (.70, 1.24), (.18, 1.22), (.15, 1.40), (.16, 1.66), (.24, 1.74), (.50, 1.82), (.58, 1.90), (.58, 1.94), (.52, 1.94), (.10, 1.88), (.08, 2.02), (.13, 2.12), (.10, 2.24), (.04, 2.32), (0, 2.34)], (0, 0, 0), C_, 40)
    for i in range(16): a = 2 * pi * i / 16; k.box((.05, .10, .26), (1.795 * cos(a), 1.795 * sin(a), .24), "Trim_Coral" if i % 2 else "Trim_Aqua", bevel=.012, yaw=math.degrees(a))
    for r, z in ((1.61, .47), (.88, 1.295), (.50, 1.925)): k.add([(r * cos(2 * pi * i / 40), r * sin(2 * pi * i / 40), z) for i in range(40)], [tuple(range(40))], "Water_Pool")
    for i in range(10): a = 2 * pi * i / 10; k.tube([(.93 * cos(a), .93 * sin(a), 1.30), (1.02 * cos(a), 1.02 * sin(a), 1.22), (1.10 * cos(a), 1.10 * sin(a), .95), (1.15 * cos(a), 1.15 * sin(a), .48)], .010, "Glass_Frosted", 5)


@thing("oil_drum", col="hull")
def _(k): k.lathe([(0, .012), (.28, .012), (.285, 0), (.292, .0), (.292, .02), (.286, .03), (.286, .27), (.295, .285), (.286, .30), (.286, .57), (.295, .585), (.286, .60), (.286, .86), (.293, .87), (.293, .89), (.284, .89), (.28, .872), (0, .872)], (0, 0, 0), "Metal_Blue", 30); [k.lathe([(0, 0), (r, 0), (r, .018), (0, .02)], (x, 0, .872), "Metal_Grey", 12) for x, r in ((.19, .035), (-.19, .018))]; k.lathe([(.2875, .36), (.2875, .50)], (0, 0, 0), "Trim_White", 30)


@thing("cone", [("a", (1.8, -1.4, 1.1), (0, 0, .3), 45)], "hull")
def _(k): k.box((.38, .38, .035), (0, 0, .018), "Rubber", bevel=.01); k.lathe([(.145, .035), (.135, .06), (.108, .22)], (0, 0, 0), "Plastic_Orange", 24); k.lathe([(.108, .22), (.088, .34)], (0, 0, 0), "Plastic_White", 24); k.lathe([(.088, .34), (.072, .44)], (0, 0, 0), "Plastic_Orange", 24); k.lathe([(.072, .44), (.056, .54)], (0, 0, 0), "Plastic_White", 24); k.lathe([(.056, .54), (.030, .70), (.022, .715), (0, .715)], (0, 0, 0), "Plastic_Orange", 24)


@thing("barrier")
def _(k):
    for i in range(5): k.box((.10, .30, .16), (0, -.60 + .30 * i, .88), "Plastic_Orange" if i % 2 else "Plastic_White", bevel=.012)
    k.box((.16, 1.50, .52), (0, 0, .54), "Plastic_Orange", bevel=.04); k.box((.46, 1.44, .28), (0, 0, .14), "Plastic_Orange", bevel=.05); [k.box((.47, .16, .10), (0, y, .05), "Plastic_Orange") for y in ()]; [k.box((.17, .30, .10), (0, y, .60), "Plastic_White", bevel=.01) for y in (-.42, .42)]


@thing("tyre_stack", col="hull")
def _(k):
    for i, (dx, dy) in enumerate(((0, 0), (.02, -.015), (-.02, .01), (.03, .03))):
        with k.at((dx, dy, 0), 30 * i): tyre(k, .208 * i, .32, .20)


@thing("crab_traps")
def _(k):
    for n, (z, w) in enumerate(((0, 0), (.44, 9), (.88, -7))):
        with k.at((0, 0, z), w):
            for x in (-.32, .32): [k.box((.04, .04, .40), (x, y, .21), "Wood_Deck", bevel=.004) for y in (-.42, .42)]
            for zz in (.02, .41): [k.box((.72, .035, .022), (0, y, zz), "Wood_Deck", bevel=.003) for y in np.linspace(-.42, .42, 8)]; [k.box((.035, .92, .03), (x, 0, zz), "Wood_Deck", bevel=.003) for x in (-.34, .34)]
            [k.tube([(x, -.44, .04 + .06 * i), (x, .44, .04 + .06 * i)], .004, "Metal_Green", 4) for x in (-.335, .335) for i in range(7)]; [k.tube([(-.34, s * .43, .04 + .06 * i), (.34, s * .43, .04 + .06 * i)], .004, "Metal_Green", 4) for s in (-1, 1) for i in range(7)]; [k.tube([(x, y, .03), (x, y, .41)], .004, "Metal_Green", 4) for y in np.linspace(-.42, .42, 11) for x in (-.336, .336)]
    k.lathe([(0, 1.33), (.10, 1.35), (.125, 1.45), (.10, 1.56), (0, 1.58)], (.1, .2, 0), "Plastic_White", 16); k.lathe([(.126, 1.43), (.126, 1.48)], (.1, .2, 0), "Plastic_Red", 16); k.tube([(.1, .2, 1.36), (.3, .3, 1.33), (.39, .2, 1.1), (.40, -.1, .6), (.44, -.2, .02), (.6, -.1, .015), (.55, .2, .015), (.4, .1, .02)], .010, "Fabric_White", 6)


@thing("kayak", [("a", (3.4, -2.6, 1.6), (0, 0, .3), 42)])
def _(k):
    S_ = [];
    for i in range(23): t = i / 22 * 2 - 1; w = .36 * (1 - abs(t) ** 2.4) + .012; h = .17 * (1 - .45 * abs(t) ** 2); z = .34 + .13 * abs(t) ** 3; S_.append([(t * 1.65, w * cos(a), z + h * sin(a) * (1 if sin(a) > 0 else 1.15)) for a in np.linspace(0, 2 * pi, 17)])
    loft(k, [s[::-1] for s in S_], "Plastic_Orange"); k.lathe([(.22, 0), (.25, .02), (.24, .05), (.20, .04), (.19, -.06), (0, -.07)], (-.12, 0, .49), "Plastic_Black", 20); [k.box((.10, .62, .30), (x, 0, .15), "Wood_Deck", bevel=.012) for x in (-.8, .8)]; k.tube([(-1.0, .20, .53), (1.0, .10, .53)], .014, "Trim_Black", 6); [k.box((.40, .16, .012), (x * 1.18, .15 - x * .055, .53), "Plastic_Yellow", bevel=.005) for x in (-1, 1)]


@thing("surfboards", [("a", (4, -3, 2.0), (0, 0, 1.1), 42)])
def _(k):
    for i, (m, s) in enumerate((("Trim_Coral", 1), ("Trim_Aqua", .94), ("Trim_Yellow", 1.04), ("Trim_Pink", .9))):
        y = -.78 + i * .52; L = 2.25 * s; S_ = []
        for j in range(25): t = j / 24; w = .255 * (sin(pi * min(1, t * .94 + .06) ** .72)) ** .62 + .004; r = .03 * (1 - abs(2 * t - 1) ** 3) + .004; S_.append([(-.05 - .28 * t + r * sin(a) + .10 * t ** 4, y + w * cos(a), .12 + L * t) for a in np.linspace(0, 2 * pi, 13)])
        loft(k, S_, m); k.add([(p[0] + .036 - .0, p[1] * 1, p[2]) for s_ in S_[3:22] for p in (s_[3],)][:0] or [(0, 0, 0), (0, 0, 0), (0, 0, 0)], [], m); [k.box((.012, .035, L * .82), (-.05 - .28 * .5 + .035, y + d, .12 + L * .47), "Trim_White", bevel=.004) if False else None for d in ()]
    for z, x in ((.42, .02), (1.45, -.12)): k.box((.07, 2.2, .07), (x + .0 - .16, 0, z), "Wood_White", bevel=.012); [k.box((.34, .035, .05), (x, -1.04 + i * .52, z), "Wood_White", bevel=.01) for i in range(5)]
    [k.box((.08, .08, 1.7), (-.20, s * 1.10, .85), "Wood_White", bevel=.012) for s in (-1, 1)]; [k.box((.9, .08, .07), (0, s * 1.10, .035), "Wood_White", bevel=.012) for s in (-1, 1)]


def cart(k, body, trim, roof, top): 
    k.box((.72, 1.25, .62), (0, 0, .72), body, bevel=.04); k.box((.80, 1.36, .04), (0, 0, 1.05), "Metal_Brushed", bevel=.01); [k.box((.73, .02, .05), (0, s * .632, z), trim) for s in (-1, 1) for z in (.48, .95)]; [k.box((.02, 1.26, .05), (s * .366, 0, z), trim) for s in (-1, 1) for z in (.48, .95)]
    for s in (-1, 1):
        with k.at((0, s * .70, .36), 0, 0, 90): k.tube([(.34 * cos(a), .34 * sin(a), 0) for a in np.linspace(0, 2 * pi, 33)[:-1]], .020, "Rubber", 8, True); k.tube([(.315 * cos(a), .315 * sin(a), 0) for a in np.linspace(0, 2 * pi, 33)[:-1]], .010, "Trim_Chrome", 6, True); [k.tube([(0, 0, 0), (.31 * cos(a), .31 * sin(a), 0)], .004, "Trim_Chrome", 4) for a in np.arange(0, 6.28, pi / 9)]; k.lathe([(0, -.04), (.035, -.04), (.035, .04), (0, .04)], (0, 0, 0), "Trim_Chrome", 12)
    k.tube([(-.36, -.35, .92), (-.72, -.35, .98), (-.72, .35, .98), (-.36, .35, .92)], .018, "Trim_Chrome", 8); [k.box((.05, .05, .42), (.30, s * .4, .21), "Metal_Dark", bevel=.008) for s in (-1, 1)]; top(k)
    k.lathe([(.02, 1.05), (.02, 2.22)], (-.12, 0, 0), "Trim_White", 10); n = 8; P = ring_(1.0, n, 22.5)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; m = roof[i % 2]; A, B_, T = V3((a[0], a[1], 1.98)), V3((b[0], b[1], 1.98)), V3((0, 0, 2.28)); M1, M2 = A.lerp(T, .5) + V3((0, 0, .05)), B_.lerp(T, .5) + V3((0, 0, .05))
        with k.at((-.12, 0, 0)): k.add([A, B_, M2, M1, T], [(0, 1, 2, 3), (3, 2, 4)], m, smooth=True); k.add([A, B_, M2, M1, T], [(3, 2, 1, 0), (4, 2, 3)], m, smooth=True); d = V3((0, 0, -.13)); k.add([A, B_, B_ + d, A + d], [(3, 2, 1, 0), (0, 1, 2, 3)], m)


@thing("hotdog_cart", [("a", (4.0, -3.2, 2.0), (0, 0, 1.1), 42)])
def _(k):
    def top(k): k.box((.34, .5, .16), (.10, -.30, 1.15), "Metal_Brushed", bevel=.02); [k.box((.26, .035, .035), (.10, -.48 + .06 * i, 1.245), "Stucco_Terracotta", bevel=.015) for i in range(7)]; [k.lathe([(0, 0), (.03, 0), (.03, .13), (.012, .16), (.006, .20), (0, .2)], (.22, .12 + .08 * i, 1.07), m, 12) for i, m in enumerate(("Plastic_Red", "Plastic_Yellow", "Plastic_White"))]; k.box((.3, .3, .22), (-.05, .42, 1.18), "Glass_Store"); k.box((.32, .32, .02), (-.05, .42, 1.30), "Metal_Brushed", bevel=.005)
    cart(k, "Metal_Red", "Trim_Yellow", ("Fabric_Red", "Trim_Yellow"), top); [k.box((.006, .8, .2), (.366, 0, .72), "Trim_White")]


@thing("icecream_cart", [("a", (4.0, -3.2, 2.0), (0, 0, 1.1), 42)])
def _(k):
    def top(k): [k.lathe([(0, 0), (.10, 0), (.105, .02), (.09, .05), (.02, .075), (.018, .10), (0, .11)], (.12, y, 1.07), "Metal_Brushed", 18) for y in (-.42, -.14, .14, .42)]; [k.lathe([(0, 0), (.028, .10), (0, .10)], (-.15, .3 + .05 * i, 1.07), "Stucco_Sand", 10) for i in range(4)]
    cart(k, "Stucco_Mint", "Trim_Pink", ("Fabric_White", "Trim_Pink"), top); [k.box((.006, .8, .2), (.366, 0, .72), "Trim_Pink")]


@thing("bbq", col="hull")
def _(k): k.lathe([(0, .58), (.12, .585), (.24, .66), (.285, .78), (.287, .80)], (0, 0, 0), "Trim_Black", 28); k.lathe([(.290, .805), (.285, .84), (.235, .95), (.12, 1.01), (0, 1.025)], (0, 0, 0), "Trim_Black", 28); k.tube([(0, -.06, 1.02), (0, -.06, 1.07), (0, .06, 1.07), (0, .06, 1.02)], .010, "Wood_Teak", 8); [k.tube([(.14 * cos(a), .14 * sin(a), .62), (.27 * cos(a), .27 * sin(a), 0)], .012, "Trim_Aluminium", 8) for a in (.4, 2.5, 4.6)]; k.lathe([(0, .30), (.17, .31), (.175, .32), (0, .325)], (0, 0, 0), "Trim_Aluminium", 20)


@thing("parcel", [("a", (1.8, -1.5, 1.1), (0, 0, .25), 45)])
def _(k):
    for (x, y, z), s, a in (((0, 0, .15), (.42, .56, .30), 4), ((.03, -.04, .41), (.34, .40, .22), -9), ((.42, .30, .11), (.30, .30, .22), 24)):
        with k.at((x, y, z), a): k.box(s, (0, 0, 0), "Cardboard", bevel=.006); k.box((s[0] + .004, .05, s[2] + .004), (0, 0, 0), "Tape"); k.box((.12, .09, .002), (s[0] * .2, s[1] * .28, s[2] / 2 + .002), "Paper")


@thing("bus_shelter", [("a", (6, -5, 2.4), (0, 0, 1.2), 40)], "mesh")
def _(k):
    W_ = "Trim_White"; [k.lathe([(.05, 0), (.05, .03), (.035, .05), (.035, 2.34)], (x, y, 0), W_, 14) for x in (-.55, ) for y in (-1.7, -.57, .57, 1.7)]; [k.lathe([(.05, 0), (.05, .03), (.035, .05), (.035, 2.30)], (.45, y, 0), W_, 14) for y in (-1.7, 1.7)]
    n = 14; P = [(-.85 + 1.75 * i / n, 2.36 + .16 * sin(pi * (i / n) ** .8)) for i in range(n + 1)]; O = P + [(x, z - .05) for x, z in P[::-1]]; m = len(O); V = [(x, s * 1.95, z) for s in (-1, 1) for x, z in O]; k.add(V, [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], W_, smooth=True); k.add(V, [tuple(range(m)), tuple(range(m, 2 * m))[::-1]], W_); k.box((.03, 3.9, .10), (.90, 0, 2.35), "Trim_Aqua", bevel=.01); k.box((.03, 3.9, .10), (-.86, 0, 2.35), "Trim_Aqua", bevel=.01)
    for a, b in ((-1.7, -.57), (-.57, .57), (.57, 1.7)): k.quad((-.55, a + .05, .25), (-.55, b - .05, .25), (-.55, b - .05, 2.15), (-.55, a + .05, 2.15), "Glass_Store"); [k.box((.04, b - a - .06, .045), (-.55, (a + b) / 2, z), W_, bevel=.006) for z in (.24, 2.16)]
    k.quad((-.5, 1.70, .25), (.40, 1.70, .25), (.40, 1.70, 2.15), (-.5, 1.70, 2.15), "Glass_Store"); k.box((1.0, .16, 1.9), (-.06, -1.72, 1.2), "Trim_Aluminium", bevel=.02); [k.sign("Sign_BusAd", .84, 1.68, (-.06, -1.72 + s * .086, 1.2), yaw=90 * s, depth=0) for s in (1, -1)]
    [k.box((.10, 2.0, .035), (-.40 + .115 * i, .25, .46), "Wood_Teak", bevel=.008) for i in range(4)]; [k.box((.42, .05, .44), (-.24, y, .22), "Metal_Dark", bevel=.008) for y in (-.6, .25, 1.1)]; k.box((.12, 2.2, .03), (.1, 0, 2.33), "Lamp_Warm"); k.light("rect", (.1, 0, 2.28), lumens=900, radius=5, size=(2, .1), color="fff1da")


@thing("atm")
def _(k): k.box((.72, .86, 1.86), (0, 0, .93), "Trim_Navy", bevel=.05); k.box((.05, .74, .30), (.35, 0, 1.68), "Trim_Brass", bevel=.012); k.box((.02, .50, .32), (.362, 0, 1.33), "Trim_Black", bevel=.008); k.box((.008, .40, .24), (.375, 0, 1.33), "Screen_Blue"); k.box((.26, .56, .05), (.42, 0, 1.06), "Trim_Aluminium", bevel=.012); [k.box((.028, .032, .012), (.40 + .04 * (i // 3), -.06 + .045 * (i % 3), 1.09), "Plastic_White", bevel=.003) for i in range(12)]; k.box((.012, .12, .02), (.366, .28, 1.24), "Neon_Green"); k.box((.012, .24, .03), (.366, 0, .93), "Trim_Black"); k.box((.012, .60, .5), (.362, 0, .5), "Trim_Aqua", bevel=.004)


@thing("flamingo", [("a", (5, -4, 2.2), (0, 0, 1.2), 42)], "hull")
def _(k):
    P_ = "Trim_Pink"; k.lathe([(0, 0), (.62, 0), (.64, .05), (.60, .16), (.52, .18), (0, .18)], (0, 0, 0), "Concrete_White", 36); [k.tube([(x, y, .18), (x + .02, y, .72), (x - .08, y * .8, 1.10)], .030, "Trim_Coral", 10) for x, y in ((.02, .10), (.10, -.10))]; [k.lathe([(0, .68), (.048, .72), (0, .76)], (x + .02, y, 0), "Trim_Coral", 12) for x, y in ((.02, .10), (.10, -.10))]
    S_ = [];
    for i in range(15): t = i / 14; r = .30 * sin(pi * min(1, t * .9 + .07)) ** .8; S_.append([(-.62 + 1.05 * t, r * .82 * cos(a), 1.32 - .10 * t + .22 * (t - .5) ** 2 + r * sin(a)) for a in np.linspace(0, 2 * pi, 17)])
    loft(k, [s[::-1] for s in S_], P_); C_ = [(.34, 0, 1.36), (.52, 0, 1.46), (.60, 0, 1.64), (.52, 0, 1.84), (.40, 0, 2.00), (.40, 0, 2.18), (.52, 0, 2.29), (.66, 0, 2.25)]; Q = [tuple(V3(C_[i]).lerp(V3(C_[i + 1]), f)) for i in range(7) for f in (0, .5)] + [C_[-1]]
    for i in range(3): Q = [Q[0]] + [tuple((V3(Q[j - 1]) + V3(Q[j]) * 2 + V3(Q[j + 1])) / 4) for j in range(1, len(Q) - 1)] + [Q[-1]]
    k.tube(Q, .075, P_, 14); k.lathe([(0, -.11), (.07, -.09), (.105, 0), (.08, .09), (0, .12)], (.64, 0, 2.26), P_, 18); k.tube([(.70, 0, 2.26), (.80, 0, 2.20), (.84, 0, 2.10)], .045, "Trim_White", 10); k.tube([(.83, 0, 2.12), (.835, 0, 2.05), (.82, 0, 2.0)], .036, "Trim_Black", 10); [k.lathe([(0, -.012), (.014, 0), (0, .012)], (.67, s * .098, 2.29), "Trim_Black", 8) for s in (-1, 1)]


@thing("bench_deco", [("a", (3.2, -2.6, 1.6), (0, 0, .45), 42)])
def _(k):
    for s in (-1, 1): O = rounded_rect(-.30, .30, 0, .62, .16, 8, "ab") if False else [(-.30, 0), (.30, 0), (.30, .42), (.22, .50), (.05, .52), (-.12, .62), (-.20, .84), (-.30, .86)]; V = [(x, s * .92 + d, z) for d in (-.07, .07) for x, z in O]; m = len(O); k.add(V, [tuple(range(m)), tuple(range(m, 2 * m))[::-1]] + [((i + 1) % m, i, m + i, m + (i + 1) % m) for i in range(m)], "Concrete_White"); [k.box((.62, .012, .03), (0, s * .92 + s * .074, z), "Trim_Aqua") for z in (.12, .18, .24)]
    [k.box((.085, 1.78, .035), (.21 - i * .10, 0, .445), "Wood_Pink", bevel=.010) for i in range(5)]
    with k.at((-.215, 0, .62), 0, -14): [k.box((.032, 1.78, .085), (0, 0, -.06 + i * .10), "Wood_Pink", bevel=.010) for i in range(3)]


@thing("statue_marlin", [("a", (6, -5, 2.6), (0, 0, 1.8), 42)], "hull")
def _(k):
    k.box((1.3, 1.3, .22), (0, 0, .11), "Concrete_White", bevel=.03); k.box((1.0, 1.0, .85), (0, 0, .62), "Marble_White", bevel=.03); k.box((1.12, 1.12, .10), (0, 0, 1.08), "Concrete_White", bevel=.03); k.box((.012, .6, .26), (.506, 0, .66), "Trim_Brass", bevel=.003); B_ = "Trim_Brass"; k.lathe([(.42, 1.13), (.30, 1.20), (.16, 1.36), (.10, 1.60)], (-.1, 0, 0), B_, 20); S_ = []; c = lambda t: V3((-.62 + 1.35 * t, 0, 1.75 + 1.45 * t - .75 * t * t + .22 * sin(pi * t)))
    for i in range(23): t = i / 22; r = (.26 * sin(pi * min(1, (1 - t) * .93 + .05) ** 1.5) ** .9 + .012) * (1 if t < .92 else (1 - t) / .08 * .6 + .4); p = c(t); d = (c(min(1, t + .02)) - c(max(0, t - .02))).normalized(); u = V3((-d.z, 0, d.x)); S_.append([tuple(p + u * (r * 1.15 * sin(a)) + V3((0, r * .62 * cos(a), 0))) for a in np.linspace(0, 2 * pi, 17)])
    loft(k, [s[::-1] for s in S_], B_); p = c(1); d = (c(1) - c(.96)).normalized(); k.tube([tuple(p - d * .1), tuple(p + d * .35), tuple(p + d * .85)], .022, B_, 8)
    def fin(P): V = [V3(p) for p in P]; k.add([v + V3((0, .012, 0)) for v in V] + [v - V3((0, .012, 0)) for v in V], [tuple(range(len(V))), tuple(range(len(V), 2 * len(V)))[::-1]] + [((i + 1) % len(V), i, len(V) + i, len(V) + (i + 1) % len(V)) for i in range(len(V))], B_)
    q = lambda t, h: tuple(c(t) + V3((-(c(min(1, t + .02)) - c(max(0, t - .02))).normalized().z, 0, (c(min(1, t + .02)) - c(max(0, t - .02))).normalized().x)) * h); fin([q(.80, .2), q(.70, .62), q(.62, .50), q(.52, .36), q(.36, .27), q(.30, .15), q(.55, .16)]); fin([q(.03, 0), q(-.0, .15), (-1.02, 0, 2.25), (-.80, 0, 1.86), (-1.12, 0, 1.36), q(.0, -.12)]); fin([q(.42, -.2), q(.30, -.45), q(.27, -.2)])


@thing("ac_unit")
def _(k): k.box((.34, .92, .66), (0, 0, .39), "Metal_White", bevel=.02); k.lathe([(.27, 0), (.29, .02), (.26, .03)], (0, 0, 0), "Metal_White", 24) if False else None; k.box((.02, .60, .58), (.165, -.12, .39), "Plastic_Black", bevel=.004)
# ---- things of our own
@thing("_wheel_stop", [("a", (2.2, -1.6, 1.0), (0, 0, .05), 45)], "none")
def _(k): V = [(-.09, -.85, 0), (.09, -.85, 0), (.09, .85, 0), (-.09, .85, 0), (-.05, -.80, .105), (.05, -.80, .105), (.05, .80, .105), (-.05, .80, .105)]; k.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "Concrete_Wall"); [k.box((.006, .24, .05), (.074, y, .055), "Trim_Yellow") for y in (-.55, 0, .55)]


@thing("_pallets", [("a", (2.6, -2.2, 1.5), (0, 0, .25), 45)])
def _(k):
    for i, a in enumerate((0, 4, -6)):
        with k.at((0, 0, .145 * i), a): [k.box((.10, 1.0, .02), (-.55 + .22 * j, 0, .134), "Wood_Deck", bevel=.003) for j in range(6)]; [k.box((1.2, .09, .08), (0, y, .07), "Wood_Deck", bevel=.004) for y in (-.45, 0, .45)]; [k.box((.10, 1.0, .02), (x, 0, .012), "Wood_Deck", bevel=.003) for x in (-.55, 0, .55)]


@thing("_luna_gate", [("a", (13, -8, 2.0), (0, 0, 2.8), 30), ("b", (5, -3, 1.7), (0, 1, 4.2), 30)], "mesh")
def _(k):
    """Gate over the pedestrian street: two tiled columns, an iron arch with the name and a crescent moon."""
    H = 4.3
    for s in (-1, 1):
        with k.at((0, s * 5.2, 0)):
            k.box((1.05, 1.05, .35), (0, 0, .175), "Concrete_White", bevel=.03); k.box((.80, .80, H - .3), (0, 0, .3 + (H - .3) / 2), "Stucco_Cream", bevel=.03); k.box((.84, .84, .9), (0, 0, .85), "Tiles_Luna", bevel=.02); [k.box((.90, .90, .08), (0, 0, z), "Trim_Coral", bevel=.02) for z in (.38, 1.33, 3.65)]; k.box((1.02, 1.02, .14), (0, 0, H + .07), "Concrete_White", bevel=.03); k.lathe([(.0, 0), (.20, 0), (.22, .05), (.14, .10), (.26, .26), (.29, .42), (.22, .60), (0, .70)], (0, 0, H + .14), "Lamp_Warm", 22)
            for x in (-1, 1): k.box((.02, .30, .95), (x * .412, 0, 2.5), "Tiles_Luna", bevel=.004); k.box((.12, .16, .26), (x * .48, 0, 3.2), "Metal_Dark", bevel=.02); k.box((.09, .12, .18), (x * .50, 0, 3.17), "Lamp_Warm", bevel=.01)
    arc = lambda r, n=28: [(0, -4.75 + 9.5 * i / n, H - .45 + r * sin(pi * i / n)) for i in range(n + 1)]
    for x in (-.14, .14):
        for r in (1.15, 1.95): k.tube([(x, y, z) for _, y, z in arc(r)], .034, "Metal_Dark", 8)
        A, B_ = arc(1.15), arc(1.95); [k.tube([(x, *A[i][1:]), (x, *B_[i][1:])], .014, "Metal_Dark", 6) for i in range(2, 27, 2)]
        for i in range(3, 26, 4): c_ = (V3(A[i]) + V3(B_[i])) / 2; h = (V3(B_[i]) - V3(A[i])).length * .32; k.tube([(x, c_.y + h * cos(a) * (1 - a / 9), c_.z + h * sin(a) * (1 - a / 9)) for a in np.linspace(0, 7.2, 22)], .010, "Metal_Dark", 5)
    k.box((.40, 5.4, .86), (0, 0, H + 1.12), "Trim_Navy", bevel=.05); [k.sign("Sign_Luna", 5.1, .74, (s * .204, 0, H + 1.12), yaw=0 if s > 0 else 180, depth=0) for s in (1, -1)]; O = [(-2.72, .43), (2.72, .43), (2.72, -.43), (-2.72, -.43)]
    for s in (1, -1): k.tube([(s * .222, y, H + 1.12 + z) for y, z in O], .016, "Neon_Orange", 6, True)
    M_ = [(.62 * cos(a), .62 * sin(a)) for a in np.linspace(rad(-128), rad(128), 26)]; N_ = [(-.20 + .50 * cos(a), .50 * sin(a)) for a in np.linspace(rad(110), rad(-110), 22)]; O = M_ + N_
    with k.at((0, 0, H + 2.28), 0, 0, 0):
        P_ = [(-p[0], p[1]) for p in O]; k.add([(d, y, z) for d in (-.06, .06) for y, z in P_], [tuple(range(len(P_))), tuple(range(len(P_), 2 * len(P_)))[::-1]] + [((i + 1) % len(P_), i, len(P_) + i, len(P_) + (i + 1) % len(P_)) for i in range(len(P_))], "Trim_Yellow"); [k.tube([(s * .075, y, z) for y, z in P_], .014, "Neon_Yellow", 6, True) for s in (1, -1)]; k.tube([(0, 0, -.62), (0, 0, -.92)], .03, "Metal_Dark", 8)
    k.light("point", (0, 0, 3.6), lumens=1500, radius=9, color="ffc68a"); [k.light("point", (x * 1.0, s * 5.2, 3.0), lumens=500, radius=6) for x in (-1, 1) for s in (-1, 1)]


def stall(k, aw, goods, seed):
    g = random.Random(seed); [k.box((.07, .07, h), (x, s * 1.22, h / 2), "Wood_White", bevel=.01) for x, h in ((-.80, 2.45), (.80, 2.15)) for s in (-1, 1)]; k.box((.92, 2.5, .05), (.28, 0, .84), "Wood_Teak", bevel=.01); k.box((.05, 2.44, .78), (.70, 0, .42), "Wood_White", bevel=.01); [k.box((.052, .10, .70), (.705, y, .42), "Trim_Coral" if i % 2 else "Trim_Aqua", bevel=.01) for i, y in enumerate(np.linspace(-1.1, 1.1, 12))]; k.box((.6, 2.4, .04), (-.55, 0, .55), "Wood_Teak", bevel=.008)
    with k.at((-.95, 0, 2.52)): k.awning(2.75, 2.1, .52, (0, 0, 0), aw, drop=.20)
    k.tube([(.95, -1.3 + 2.6 * i / 16, 2.02 - .10 * sin(pi * (i % 8) / 8)) for i in range(17)], .006, "Plastic_Black", 4); [k.lathe([(0, 0), (.025, -.02), (.03, -.05), (.012, -.08), (0, -.08)][::-1], (.95, -1.3 + 2.6 * i / 16, 2.0 - .10 * sin(pi * (i % 8) / 8)), "Lamp_Warm", 8) for i in range(0, 17, 2)]
    if goods == "fruit":
        for r in range(2):
            for i in range(5):
                y = -.98 + i * .49; x = .08 + r * .40; m, rr = g.choice((("Fruit_Orange", .042), ("Fruit_Lime", .034), ("Fruit_Mango", .05), ("Fruit_Apple", .04), ("Fruit_Banana", .045)))
                with k.at((x, y, .87), 0, -14 if r else -8): 
                    [k.box((.40 if a else .012, .012 if a else .46, .11), (.0 if a else s * .19, s * .225 if a else 0, .055), "Wood_Deck", bevel=.003) for a in (0, 1) for s in (-1, 1)]; k.box((.38, .45, .012), (0, 0, .01), "Wood_Deck")
                    for a in range(int(.34 / (2 * rr))):
                        for b in range(int(.42 / (2 * rr))): k.lathe([(0, -rr), (rr * .7, -rr * .7), (rr, 0), (rr * .7, rr * .7), (0, rr)], (-.17 + rr + a * 2 * rr + g.uniform(-.004, .004), -.21 + rr + b * 2 * rr, .06 + rr + g.uniform(0, .02)), m, 8)
        [k.lathe([(0, 0), (.09, .01), (.16, .10), (.17, .11), (0, .10)], (-.5, -.8 + .55 * i, .57), "Wood_Teak", 14) for i in range(4)]
    elif goods == "craft":
        for i in range(9): c = g.choice(("Fabric_Coral", "Fabric_Teal", "Fabric_Blue", "Awning_Yellow", "Awning_Pink", "Fabric_White")); y = -1.05 + i * .26; k.box((.03, .22, g.uniform(.7, 1.0)), (-.80, y, 1.75), c, bevel=.012)
        for i in range(6): y = -.95 + i * .38; k.lathe([(0, .10), (.075, .095), (.09, .02), (.19, .004), (.19, 0), (0, 0)][::-1], (.12 + .28 * (i % 2), y, .87), "Straw", 18); k.lathe([(.0915, .02), (.088, .045)], (.12 + .28 * (i % 2), y, .87), g.choice(("Trim_Coral", "Trim_Navy", "Trim_Aqua")), 18)
        for i in range(7): k.lathe([(0, 0), (.05, 0), (.07, .06), (.05, .14), (.03, .17), (.04, .19), (.034, .19), (0, .16)], (.55, -1.05 + .35 * i, .865), g.choice(("Stucco_Terracotta", "Trim_Aqua", "Trim_Coral", "Stucco_Sand")), 14)
    else:
        for i in range(8): x, y = .10 + .36 * (i % 2), -1.0 + .28 * i; k.lathe([(0, 0), (.07, 0), (.10, .20), (.085, .20), (0, .17)], (x, y, .865), "Metal_Grey", 14); k.prop(g.choice(("flowers_pink", "flowers_yellow", "flowers_lantana")), (x, y, 1.02), 40 * i, .42)
        for i in range(4): x, y = 1.05, -.95 + .62 * i; k.lathe([(0, 0), (.13, 0), (.17, .30), (.15, .30), (0, .26)], (x, y, 0), "Stucco_Terracotta", 16); k.prop(g.choice(("flowers_pink", "bush_hibiscus", "flowers_yellow", "agave")), (x, y, .24), 70 * i, .5 if i % 2 else .42)
    k.light("point", (.2, 0, 2.0), lumens=500, radius=5, color="ffcf90")


SV = [("a", (4.2, -3.2, 2.1), (0, 0, 1.1), 40)]
@thing("_stall_fruit", SV, "mesh")
def _(k): stall(k, "Awning_Green", "fruit", 3)
@thing("_stall_craft", SV, "mesh")
def _(k): stall(k, "Awning_Red", "craft", 5)
@thing("_stall_flowers", SV, "mesh")
def _(k): stall(k, "Awning_Pink", "flowers", 7)


for n in (ARGS or list(JOBS)): JOBS[n]()
