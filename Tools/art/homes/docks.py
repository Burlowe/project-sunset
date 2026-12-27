"""Docks, pier parts and beach furniture (props). Docks and pier: walking surface at z = 0, piles go down."""
from common import *


def pile(h, x, y, z0, z1, r=.14, mat="Pile_Wood", cap="Metal_White", lean=0):
    h.lathe([(r * 1.04, z0), (r * 1.02, z0 + (z1 - z0) * .35), (r, z1 - .02), (r * .9, z1)], (x, y, 0), mat, 14); h.lathe([(0, z1), (r * .9, z1)][::-1], (x, y, 0), mat, 14)
    if cap: h.lathe([(r * 1.12, z1 - .10), (r * 1.12, z1), (0, z1 + r * 1.2)], (x, y, 0), cap, 14)


def cross_planks(h, x0, x1, y0, y1, z=0, w=.14, t=.045, mats=("Plank_Grey", "Plank_Grey", "Plank_Brown"), joints=(), along="y"):
    """Deck of single boards, running along y (or x), with small height differences and nail rows."""
    a0, a1, b0, b1 = (x0, x1, y0, y1) if along == "y" else (y0, y1, x0, x1); n = max(1, round((a1 - a0) / w)); s = (a1 - a0) / n; cut = [b0, *joints, b1]
    for i in range(n):
        a = a0 + (i + .5) * s; m = h.r.choice(mats)
        for p, q in zip(cut, cut[1:]):
            zz = z + h.r.uniform(-.004, .003); e0, e1 = h.r.uniform(-.012, .012) if p == b0 else .004, h.r.uniform(-.012, .012) if q == b1 else -.004; A, B = ((a, p + e0, zz), (a, q + e1, zz)) if along == "y" else ((p + e0, a, zz), (q + e1, a, zz)); h.plank(A, B, s - .010, t, m, ch=.007)


def dock_cleat(h, x, y, yaw=0): from boats import cleat; h.box((.34, .16, .02), (x, y, .01), "Metal_Dark", yaw=yaw); cleat(h, x, y, .02, yaw, "Metal_Dark", 1.35)


def power_post(h, x, y, yaw=0):
    with h.at((x, y, 0), yaw): h.box((.20, .24, .95), (0, 0, .475), "Metal_White", bevel=.03); h.box((.22, .26, .10), (0, 0, 1.0), "Metal_Blue", bevel=.03); h.box((.19, .23, .08), (0, 0, .92), "Lamp_Warm"); [h.box((.03, .08, .10), (.10, s * .055, .62), "Metal_Blue", bevel=.008) for s in (-1, 1)]; h.tube([(.10, 0, .30), (.15, 0, .30), (.15, 0, .25)], .012, "Metal_Dark", 6); h.tube([(-.13, .10 * math.cos(q), .42 + .13 * math.sin(q)) for q in np.linspace(0, 6.283, 13)[:-1]], .012, "Metal_Yellow", 5, closed=True)


def dock_segment():
    h = Home("dock_segment", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.05, .16, .19); L, W = 6.0, 2.4; cross_planks(h, -L / 2, L / 2, -W / 2, W / 2)
    for y in (-1.08, -.36, .36, 1.08): h.box((L, .09, .20), (0, y, -.15), "Pile_Wood")
    for y in (-W / 2 - .02, W / 2 + .02): h.box((L, .05, .22), (0, y, -.135), "Plank_Brown", bevel=.01); h.box((L - .3, .05, .09), (0, y + math.copysign(.045, y), -.12), "Metal_White", bevel=.02)
    for x in (-2.55, 2.55):
        for s in (-1, 1): pile(h, x, s * (W / 2 + .19), -3.6, .95 if x < 0 else 1.05); h.tube([(x + .16 * math.cos(q), s * (W / 2 + .19) + .16 * math.sin(q), -.08) for q in np.linspace(0, 6.283, 13)[:-1]], .022, "Metal_Dark", 6, closed=True); h.lathe([(.158, -.95), (.165, -.6), (.150, -.35)], (x, s * (W / 2 + .19), 0), "Metal_Dark", 14)
        h.box((.12, W + .5, .20), (x + .22, 0, -.34), "Pile_Wood"); h.beam((x + .22, -W / 2 - .15, -.45), (x + .22, W / 2 + .15, -1.7), .05, .16, "Pile_Wood", up=(1, 0, 0))
    for x, s in ((-1.3, 1), (1.3, 1), (-1.3, -1), (1.3, -1)): dock_cleat(h, x, s * 1.02)
    power_post(h, 0, 1.0, -90); h.rope([(-2.55, 1.39, .55), (-1.3, 1.02, .08)], .014, "Rope", .10); C = (1.95, -.72); h.tube([(C[0] + (.10 + q * .0045) * math.cos(q), C[1] + (.10 + q * .0045) * math.sin(q), .014 + .0006 * q) for q in np.linspace(0, 31, 76)], .012, "Rope", 5)
    h.point("cleat_l", 0, 1.1, 0, 90); h.point("cleat_r", 0, -1.1, 0, -90); h.finish(views=[("a", (6.0, -4.6, 2.4), (0, 0, -.2), 30), ("b", (-3.4, 2.7, 1.5), (.6, 0, .1), 26)], person=[(-.6, 0, 0)])


def dock_finger():
    h = Home("dock_finger", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.05, .16, .19); L, W = 8.0, 1.1; cross_planks(h, -L / 2, L / 2, -W / 2, W / 2, w=.14)
    for y in (-.45, .45): h.box((L, .09, .18), (0, y, -.14), "Pile_Wood")
    for s in (-1, 1):
        h.box((L, .05, .20), (0, s * (W / 2 + .015), -.125), "Plank_Brown", bevel=.01); h.box((L - .4, .05, .09), (0, s * (W / 2 + .06), -.11), "Metal_White", bevel=.02)
        for i in range(4): x = -L / 2 + .07 + i * .14; q = (.56 - i * .14); q > .05 and h.plank((x, s * (W / 2 + .03), 0), (x, s * (W / 2 + .03 + q), 0), .13, .045, "Plank_Grey")
        h.beam((-L / 2 + .60, s * (W / 2 + .02), -.10), (-L / 2, s * (W / 2 + .62), -.10), .05, .18, "Plank_Brown")
    for x, s, z in ((L / 2 - .25, 1, 1.1), (L / 2 - .25, -1, 1.1), (0, 1, .85)): pile(h, x, s * (W / 2 + .20), -3.6, z, .12); h.tube([(x + .14 * math.cos(q), s * (W / 2 + .20) + .14 * math.sin(q), -.07) for q in np.linspace(0, 6.283, 13)[:-1]], .02, "Metal_Dark", 6, closed=True)
    for x, s in ((-1.8, 1), (1.6, 1), (-1.8, -1), (1.6, -1)): dock_cleat(h, x, s * .42)
    h.box((.35, .8, .10), (L / 2 + .08, 0, -.05), "Metal_Dark", bevel=.04); h.rope([(1.6, -.42, .07), (1.9, -.62, -.25)], .012, "Rope", .06, 5)
    h.point("berth_l", 0, 2.0, 0, 0); h.point("berth_r", 0, -2.0, 0, 0); h.finish(views=[("a", (6.6, -3.6, 2.2), (.6, 0, -.1), 30), ("b", (-6, 2.4, 1.7), (0, 0, 0), 30)], person=[(-.6, 0, 0)])


def pier_segment():
    h = Home("pier_segment", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.05, .16, .19); L, W = 6.0, 9.0; cross_planks(h, -L / 2, L / 2, -W / 2, W / 2, w=.17, t=.05, joints=(-1.52, 1.48))
    for i in range(9): h.box((L, .10, .26), (0, -4.2 + i * 1.05, -.18), "Pile_Wood")
    for x in (-1.5, 1.5):
        for dx in (-.16, .16): h.box((.10, W + .3, .30), (x + dx, 0, -.46), "Pile_Wood", bevel=.01)
        for y in (-3.7, 0, 3.7): pile(h, x, y, -4.0, -.3, .17, cap=None); h.lathe([(.178, -1.9), (.19, -1.4), (.175, -1.0)], (x, y, 0), "Metal_Dark", 14)
        for s in (-1, 1): h.beam((x + .19 * s, -3.7, -.7 if s > 0 else -2.7), (x + .19 * s, 0, -2.7 if s > 0 else -.7), .07, .20, "Pile_Wood", up=(1, 0, 0)); h.beam((x + .19 * s, 0, -.7 if s > 0 else -2.7), (x + .19 * s, 3.7, -2.7 if s > 0 else -.7), .07, .20, "Pile_Wood", up=(1, 0, 0))
        for y in (-3.7, 0, 3.7): [h.cyl(.035, .42, (x, y, z), "Metal_Dark", 8, axis="x") for z in (-.46,)]
    for s in (-1, 1):                                                            # railing with a broad sloping top board
        y = s * (W / 2 - .12); h.box((L, .06, .16), (0, y + s * .15, -.02), "Plank_Brown", bevel=.01)
        for x in (-2.25, -.75, .75, 2.25): h.box((.12, .12, 1.12), (x, y, .52), "Plank_Brown", bevel=.012); h.beam((x, y + s * .02, .30), (x, y + s * .34, -.05), .08, .08, "Plank_Brown") if False else None; [h.cyl(.018, .02, (x, y - s * .065, z), "Metal_Dark", 6, axis="y") for z in (.35, .72, 1.0)]
        for z in (.28, .52, .76): h.plank((-L / 2, y - s * .065, z), (L / 2, y - s * .065, z), .12, .035, "Plank_Grey", up=(0, -s, 0))
        with h.at((0, y - s * .02, 1.10), 0, 0, -s * 8): h.plank((-L / 2, 0, 0), (L / 2, 0, 0), .28, .045, "Plank_Grey")
    h.ring(-.75, -W / 2 + .30 - .17, .62, 90, .30); h.box((.05, .2, .72), (-.75, -W / 2 + .20 - .13, .62), "Paint_White") if False else None
    [h.cyl(.032, .34, (x, W / 2 - .24, .78), "Metal_White", 10) for x in (-2.0, -1.8, 2.05)]
    h.finish(views=[("a", (8.5, -8.5, 2.6), (0, 0, -.6), 30), ("b", (-4.4, 2.0, 1.7), (1.5, -1.5, .4), 24), ("under", (6.5, 5.5, -1.0), (0, 0, -1.5), 26)], person=[(0, 0, 0)])


def pier_pavilion():
    h = Home("pier_pavilion", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.30, .27, .22); T, B, Q = "Paint_White", "Paint_Teal", 8; A = [math.pi / 8 + math.pi / 4 * i for i in range(8)]; R_ = 4.1; C = lambda r, a, z=0: (r * math.cos(a), r * math.sin(a), z); h.alias.update(Metal_Grey="Tin_Grey", Trim_White=T)
    for a, b in zip(A, A[1:] + [A[0] + 2 * math.pi]):                              # posts, beams, brackets, rails, benches
        p, q = C(R_, a), C(R_, b); L = math.dist(p, q); mid = (a + b) / 2; open_ = abs(math.cos(mid)) > .9
        h.box((.34, .34, .55), (*p[:2], .275), B, bevel=.02, yaw=math.degrees(a)); h.post(*p[:2], .55, 3.35, T, "round", .22)
        with h.on(p, q, 0):
            h.box((L, .20, .30), (L / 2, 0, 3.48), T, bevel=.012); h.box((L, .24, .07), (L / 2, 0, 3.66), B)
            for u, s in ((.12, 1), (L - .12, -1)): P = [(u + s * .02, 3.33), (u + s * .75, 3.33), (u + s * .62, 3.22), (u + s * .40, 3.16), (u + s * .24, 2.98), (u + s * .14, 2.72), (u + s * .02, 2.62)]; P = P if s < 0 else P[::-1]; h.poly([(x, -.025, z) for x, z in P], T); h.poly([(x, .025, z) for x, z in P[::-1]], T); h.add([(x, -.025, z) for x, z in P] + [(x, .025, z) for x, z in P], [((i + 1) % 7, i, 7 + i, 7 + (i + 1) % 7) for i in range(7)], T)
            if not open_:
                h.balusters([(.20, 0), (L - .20, 0)], .0, .90, T, "flat", .14, posts=False); h.box((L - .7, .42, .05), (L / 2, .36, .46), "Wood_Teak", bevel=.01); [h.box((.07, .36, .44), (u, .36, .22), B) for u in (.6, L / 2, L - .6)]
                h.box((L - .7, .035, .10), (L / 2, .12, .72), "Wood_Teak", bevel=.008)
    for r0, r1, z0, z1 in ((4.95, 1.65, 3.62, 5.05), (1.95, .12, 5.72, 6.62)):   # two roofs in standing seam metal, open lantern between
        for a, b in zip(A, A[1:] + [A[0] + 2 * math.pi]):
            poly = [C(r0, a, z0), C(r0, b, z0), C(r1, b, z1), C(r1, a, z1)]; h.cover(poly, "seam", ("Tin_Grey",), seam=.36); h.poly([(p[0], p[1], p[2] - .05) for p in poly][::-1], T); h.tube([C(r0, a, z0 + .03), C(r1, a, z1 + .03)], .045, "Tin_Grey", 6)
            with h.on(C(r0 - .03, a), C(r0 - .03, b), 0): L = math.dist(C(r0 - .03, a), C(r0 - .03, b)); h.box((L, .04, .20), (L / 2, .0, z0 - .06), T); [h.plate([(L * i / 9, z0 - .15), (L * (i + .5) / 9, z0 - .30), (L * (i + 1) / 9, z0 - .15)], .036, T) for i in range(9)] if r0 > 3 else None
    for a, b in zip(A, A[1:] + [A[0] + 2 * math.pi]):
        h.box((.12, .12, .8), C(1.62, a, 5.38), T, yaw=math.degrees(a))
        with h.on(C(1.60, a), C(1.60, b), 5.02): L = math.dist(C(1.6, a), C(1.6, b)); h.box((L, .06, .14), (L / 2, 0, .07), B); [h.box((L, .05, .02), (L / 2, .0, .22 + i * .09), T) for i in range(5)]
    h.lathe([(.10, 6.6), (.16, 6.72), (.22, 6.9), (.16, 7.06), (.05, 7.14), (.03, 7.9), (0, 7.95)], (0, 0, 0), "Tin_Grey", 16); h.box((.7, .02, .03), (0, 0, 7.6), "Metal_Dark", yaw=30); h.twoside([(.27, .155, 7.50), (.42, .243, 7.6), (.27, .155, 7.70)], [(0, 1, 2)], "Metal_Dark", .006)
    # lamp in the middle, strings of bulbs, sign, telescope, notice board, planters
    h.tube([(0, 0, 5.0), (0, 0, 3.6)], .02, "Metal_Dark", 6); h.lathe([(0, 3.05), (.12, 3.08), (.24, 3.24), (.24, 3.42), (.12, 3.54)], (0, 0, 0), "Lamp_Warm", 12); h.lathe([(.27, 3.42), (.28, 3.45), (.05, 3.66), (0, 3.68)], (0, 0, 0), "Metal_Dark", 12); h.light("point", (0, 0, 2.9), 1100, "ffc98a", 9)
    for a in A: h.bulbs([C(.2, a, 3.62), C(R_ - .1, a, 3.36)], .30, .42)
    for s in (1, -1):
        with h.at((s * (4.95 * math.cos(math.pi / 8) + .05), 0, 0), 0 if s > 0 else 180): h.box((.10, 2.9, .58), (0, 0, 3.80), B, bevel=.03); h.text("VELA PIER", .30, (.055, 0, 3.66), T, .035); h.light("spot", (.7, 0, 4.0), 260, "ffd9a0", 4, 70, dir=(-.6, 0, -.5)) if False else None
    with h.at((0, 3.0, 0), 90): h.cyl(.05, 1.1, (0, 0, 0), "Metal_Blue", 12); h.cyl(.17, .05, (0, 0, 0), "Metal_Blue", 16); h.box((.20, .16, .2), (0, 0, 1.18), "Metal_Blue", bevel=.04); [h.cyl(.065, .46, (.04, s * .085, 1.34), "Metal_Blue", 14, axis="x") or h.cyl(.052, .47, (.04, s * .085, 1.34), "Glass_Yacht", 14, axis="x") for s in (-1, 1)]
    with h.at((-1.9, -2.6, 0), 60): [h.box((.09, .09, 1.95), (0, s * .55, .97), B, bevel=.01) for s in (-1, 1)]; h.poster("light", .78, (.03, 0, 1.38), 0, T); h.poster("sail", .78, (-.03, 0, 1.38), 180, T)
    h.point("seat_1", 0, -3.3, .48, 90); h.point("seat_2", 2.3, -2.4, .48, 135); h.point("view", 0, 2.4, 0, 90)
    h.finish(views=[("a", (11, -7, 2.0), (0, 0, 3.3), 28), ("b", (7.5, 8, 7.5), (0, 0, 3), 30), ("in", (3.6, .7, 1.7), (-2, -.8, 2.2), 17)], person=[(4.6, 1.2)])


def buoy():
    h = Home("buoy", "props", False); h.collision = "hull"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.05, .16, .19); R1, D = "Metal_Red", "Metal_Dark"
    h.lathe([(0, -.55), (.55, -.50), (.92, -.30), (.98, -.05), (.98, .22), (.90, .34), (.30, .42), (0, .43)], (0, 0, 0), R1, 28); h.lathe([(.985, -.06), (1.03, -.03), (1.03, .09), (.985, .12)], (0, 0, 0), "Rubber", 28); h.lathe([(1.0, -.32), (.995, -.12)], (0, 0, 0), D, 28)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; b = a + math.pi / 2; p = lambda q, r, z: (r * math.cos(q), r * math.sin(q), z); h.tube([p(a, .62, .36), p(a, .22, 2.25)], .032, R1, 8); [h.tube([p(a, .62 - .4 * (z - .36) / 1.89, z), p(b, .62 - .4 * (z - .36) / 1.89, z)], .018, R1, 6) for z in (.95, 1.55)]; h.tube([p(a, .62 - .4 * .59 / 1.89, .95), p(b, .62 - .4 * 1.19 / 1.89, 1.55)], .014, R1, 5)
        with h.at(p(a + math.pi / 4, .36, 1.52), math.degrees(a) + 45, -12): h.box((.012, .50, .56), (0, 0, 0), "Metal_White"); h.box((.014, .44, .50), (.004, 0, 0), R1); h.text("7", .30, (.012, 0, -.15), "Metal_White", .008)
        h.tube([p(a + .8, .80, .36), p(a + .8, .84, .50), p(a + 1.1, .84, .50), p(a + 1.1, .80, .36)], .016, D, 5)
    h.cyl(.27, .05, (0, 0, 2.24), D, 18); h.lathe([(.12, 2.28), (.13, 2.34), (.09, 2.36)], (0, 0, 0), D, 16); h.lathe([(.095, 2.36), (.10, 2.50), (.07, 2.58), (0, 2.60)], (0, 0, 0), "Neon_Red", 16); [h.tube([(.24 * math.cos(a), .24 * math.sin(a), 2.27), (.16 * math.cos(a), .16 * math.sin(a), 2.62), (0, 0, 2.70)], .008, D, 4) for a in np.linspace(0, 6.283, 5)[:-1]]
    h.box((.35, .30, .02), (.0, .30, 2.05), "Glass_Yacht") if False else None; h.tube([(0, 0, -.5), (0, 0, -2.5)], .04, D, 6); h.light("point", (0, 0, 2.7), 120, "ff5040", 5, flicker=1.0); h.point("lamp", 0, 0, 2.5); h.finish(views=[("a", (4.2, -3.2, 1.7), (0, 0, 1.0), 32)], person=[(0, 1.9, 0)])


def boat_lift():
    h = Home("boat_lift", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.05, .16, .19); L, W = 4.2, 3.4; D, M = "Metal_Dark", "Trim_Aluminium"; h.alias = {"Trim_Black": D, "Trim_Grey": "Metal_Grey"}
    for x in (-L / 2, L / 2):
        for s in (-1, 1): pile(h, x, s * W / 2, -3.6, 2.35, .15)
    for s in (-1, 1):
        y = s * W / 2; h.box((L + .8, .14, .26), (0, y, 2.52), "Pile_Wood", bevel=.012); h.cyl(.045, L + .3, (0, y - s * .16, 2.62), "Metal_Grey", 12, axis="x"); h.box((.42, .30, .34), (L / 2 - .55, y - s * .02, 2.86), "Metal_White", bevel=.04); h.cyl(.10, .30, (L / 2 - .95, y - s * .02, 2.82), D, 14, axis="x")
        for x in (-L / 2 + .35, L / 2 - .35): h.cyl(.085, .26, (x, y - s * .16, 2.62), "Metal_Grey", 14, axis="x"); [h.tube([(x + o, y - s * .16, 2.60), (x + o, y - s * .30, .32)], .006, M, 4) for o in (-.05, .05)]; h.box((.18, .12, .16), (x, y - s * .30, .30), "Metal_Grey", bevel=.02)
    for x in (-L / 2 + .35, L / 2 - .35): h.sweep([(-.07, -.10), (.07, -.10), (.07, -.085), (.012, -.08), (.012, .08), (.07, .085), (.07, .10), (-.07, .10), (-.07, .085), (-.012, .08), (-.012, -.08), (-.07, -.085)], [(x, -W / 2 + .3, .20), (x, W / 2 - .3, .20)], M)
    for s in (-1, 1): h.box((L + .2, .16, .10), (0, s * .62, .40), "Fabric_Blue", bevel=.03); [h.beam((x, s * .62, .30), (x, s * .62, .38), .16, .10, M) for x in (-L / 2 + .35, L / 2 - .35)]; h.tube([(-L / 2 + .35, s * 1.15, .30), (-L / 2 + .35, s * 1.15, 1.7)], .035, "Metal_White", 10)
    h.box((.16, .22, .34), (L / 2 - .18, W / 2 - .02, 1.45), "Metal_Grey", bevel=.02); [h.cyl(.022, .02, (L / 2 - .09, W / 2 - .02 + o, 1.48), m, 10, axis="x") for o, m in ((-.05, "Metal_Red"), (.05, "Metal_Green"))]
    h.beam((L / 2 + .3, -W / 2, 2.52), (L / 2 + .3, W / 2, 2.52), .12, .22, "Pile_Wood"); h.point("boat", 0, 0, .72, 0); h.finish(views=[("a", (6.6, -4.8, 2.4), (0, 0, .8), 28)], person=[(3.2, 0, 0)])


def wooden_steps_beach():
    h = Home("wooden_steps_beach", "props", False); h.collision = "mesh"; h.ground = (.55, .46, .30); n, rise, run, W = 6, .16, .36, 2.0; x0 = 1.3; H = n * rise                 # goes up towards -X, top landing at z = .96
    h.flight(x0, 0, 0, 180, n, rise, run, W, "Plank_Grey", "Plank_Brown", rails=(), closed=False); xl = x0 - n * run
    for i in range(8): h.plank((xl - .07 - i * .14, -W / 2 - .05, H), (xl - .07 - i * .14, W / 2 + .05, H), .132, .04, h.r.choice(("Plank_Grey", "Plank_Brown")))
    for s in (-1, 1):
        y = s * (W / 2 + .10); P = [(x0 + .15, y, 0), (xl - .02, y, H), (xl - 1.1, y, H)]; h.box((1.15, .07, .22), (xl - .56, s * (W / 2 + .0), H - .16), "Plank_Brown")
        for x, yy, z in P: h.lathe([(.075, z - .6), (.07, z + .98), (.055, z + 1.02), (0, z + 1.03)], (x, yy, 0), "Pile_Wood", 12); h.tube([(x + .082 * math.cos(q), yy + .082 * math.sin(q), z + .86) for q in np.linspace(0, 6.283, 11)[:-1]], .018, "Rope", 5, closed=True)
        h.rope([(p[0], p[1], p[2] + .86) for p in P], .02, "Rope", .10, 10); h.rope([(p[0], p[1], p[2] + .48) for p in P], .016, "Rope", .08, 10); [h.lathe([(.07, -.5), (.065, H - .1)], (xl - .56, y * .93, 0), "Pile_Wood", 10)]
    h.box((.5, W + .3, .05), (x0 + .38, 0, .01), "Plank_Grey", bevel=.012); h.point("top", xl - 1.0, 0, H, 0); h.point("bottom", x0 + .8, 0, 0, 180); h.finish(views=[("a", (4.6, -3.4, 1.8), (0, 0, .5), 30), ("b", (-3.6, 2.6, 2.6), (.4, 0, .4), 30)], person=[(-1.4, .2, H)])


def volleyball_net():
    h = Home("volleyball_net", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.55, .46, .30); Y, T0, T1 = 4.75, 1.43, 2.43
    for s in (-1, 1):
        h.lathe([(.07, 0), (.065, 2.52), (.05, 2.56), (0, 2.57)], (0, s * Y, 0), "Pile_Wood", 14); h.lathe([(.16, .02), (.16, 1.75), (.12, 1.78), (.08, 1.78)], (0, s * Y, 0), "Fabric_Blue", 16); [h.tube([(.03, s * Y, z), (0, s * 4.35, z)], .007, "Rope", 4) for z in (T0, T1)]
        h.tube([(0, s * Y, 2.45), (0, s * (Y + 1.2), .02)], .006, "Rope", 4); h.lathe([(.03, 0), (.02, .12), (0, .13)], (0, s * (Y + 1.2), 0), "Pile_Wood", 6); h.box((.012, .05, 1.0), (0, s * 4.30, (T0 + T1) / 2), "Fabric_White")
        h.box((.02, .02, 1.6), (0, s * 4.12, 2.33), "Metal_Red") if False else [h.box((.018, .018, .2), (0, s * 4.12, 1.55 + i * .2), "Metal_Red" if i % 2 else "Metal_White", faces="xXyY") for i in range(8)]
    sag = lambda y: .04 * (1 - (y / 4.3)**2); w = .0035
    for i in range(86): y = -4.25 + i * .1; h.twoside([(0, y - w, T0 - sag(y)), (0, y + w, T0 - sag(y)), (0, y + w, T1 - sag(y)), (0, y - w, T1 - sag(y))], [(0, 1, 2, 3)], "Metal_Dark", .003)
    for j in range(1, 10):
        z = T0 + j * .1; Ys = np.linspace(-4.3, 4.3, 13); h.twoside([(0, y, z + o - sag(y)) for y in Ys for o in (-w, w)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(12)], "Metal_Dark", .003)
    for z in (T0, T1): Ys = np.linspace(-4.33, 4.33, 13); h.sweep([(-.008, -.035), (.008, -.035), (.008, .035), (-.008, .035)], [(0, y, z - sag(y)) for y in Ys], "Fabric_White")
    g = [(0, 0, .11)]; c = (1.3, -1.6, .11)                                       # ball
    for i in range(6):
        a0 = i * math.pi / 3; V = [(c[0] + .108 * math.cos(e) * math.cos(a0 + math.pi / 3 * u / 4), c[1] + .108 * math.cos(e) * math.sin(a0 + math.pi / 3 * u / 4), c[2] + .108 * math.sin(e)) for e in np.linspace(-1.57, 1.57, 9) for u in range(5)]; h.add(V, [(r * 5 + u, r * 5 + u + 1, r * 5 + u + 6, r * 5 + u + 5) for r in range(8) for u in range(4)], ("Metal_White", "Metal_Yellow", "Metal_Blue")[i % 3], smooth=True)
    h.point("side_a", 4.0, 0, 0, 180); h.point("side_b", -4.0, 0, 0, 0); h.finish(views=[("a", (6.4, -5.0, 1.8), (0, 0, 1.1), 24)], person=[(.8, .5)])


def beach_shower():
    h = Home("beach_shower", "props", False); h.collision = "mesh"; h.alias["Wood_Teak"] = "Timber_Teak"; h.ground = (.55, .46, .30); W, T = "Stucco_Aqua", "Tile_Pool"
    h.prism(rounded_rect(-1.05, 1.05, -1.05, 1.05, .4, 8), -.15, .06, "Concrete_Smooth", bevel=.02); h.prism(rounded_rect(-.85, .85, -.85, .85, .3, 8), .055, .066, T); h.cyl(.09, .012, (.45, 0, .062), "Metal_Dark", 16)
    P = rounded_rect(-.16, .16, -.26, .26, .15, 8); h.prism(P, .06, 2.30, W, bevel=.03); h.prism(rounded_rect(-.19, .19, -.29, .29, .17, 8), .06, .95, T, bevel=.01); [h.prism(rounded_rect(-.20, .20, -.30, .30, .18, 8), z, z + .035, "Trim_White", bevel=.01, bottom=True) for z in (.95, 1.85, 1.95, 2.05)]; h.lathe([(0, 2.295), (.24, 2.30), (.30, 2.36), (.30, 2.42), (.20, 2.50), (.12, 2.54), (.10, 2.64), (0, 2.68)], (0, 0, 0), "Trim_White", 20)
    for yaw, d in ((0, .16), (180, .16), (90, .26), (-90, .26)):
        with h.at((0, 0, 0), yaw): h.tube([(d, 0, 2.18), (d + .22, 0, 2.24), (d + .34, 0, 2.20), (d + .37, 0, 2.12)], .016, "Trim_Chrome", 8); h.lathe([(0, 2.04), (.07, 2.045), (.075, 2.06), (.03, 2.10), (.018, 2.13)], (d + .375, 0, 0), "Trim_Chrome", 16); h.cyl(.035, .05, (d + .03, 0, 1.12), "Trim_Chrome", 14, axis="x"); h.cyl(.028, .02, (d + .06, 0, 1.12), "Metal_Red", 14, axis="x")
    h.tube([(.19, .10, .42), (.30, .10, .44), (.33, .10, .38)], .014, "Trim_Chrome", 7); h.poster("rules", .30, (.163, 0, 1.55), 0) if False else None; h.point("shower_1", .75, 0, .06, 180); h.point("shower_2", -.75, 0, .06, 0); h.finish(views=[("a", (3.4, -2.3, 1.7), (0, 0, 1.2), 30)], person=[(.6, 1.0, .06)])
