"""Beach landmarks: lighthouse, kiosk, two lifeguard towers, shower pavilion."""
from common import *


def lighthouse():
    h = Home("lighthouse"); W, R1, D, S, K = "StuccoOld_White", "StuccoOld_Red", "Metal_Dark", "Rock_Coral", "Stone_Cream"; h.alias.update(Trim_White=K, Metal_White=K, Wood_Dark="Paint_Red", Trim_Grey=D, Metal_Grey=D, Clay_B="Paint_Red", Concrete_Smooth=S); Z0, Z1 = .75, 20.6; r0, r1 = 3.05, 1.92
    rad = lambda z: r0 + (r1 - r0) * ((z - Z0) / (Z1 - Z0)); A = lambda r, a, z=0: (r * math.cos(a), r * math.sin(a), z)
    # stepped base of coral stone: single blocks on an octagon
    def oct_(r): return [(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + i * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
    h.prism(oct_(4.42), 0, .22, S, bevel=.03); h.prism(oct_(3.95), .22, .60, "Concrete_Smooth", bevel=.02)
    for a, b in zip(oct_(4.0), oct_(4.0)[1:] + oct_(4.0)[:1]):
        L = math.dist(a, b)
        with h.on(a, b, .22): n = 6; [h.box((L / n - .02, .10, .36), (L * (i + .5) / n, .02, .18), S, bevel=.025) for i in range(n)]; h.box((L + .1, .24, .08), (L / 2, .08, .42), "Concrete_Smooth", bevel=.02)
    # tower: smooth tapering shaft in five bands with real openings hinted by deep window boxes
    zs = [Z0, 4.7, 8.7, 12.7, 16.7, Z1]
    for i, (a, b) in enumerate(zip(zs, zs[1:])): h.lathe([(rad(z), z) for z in np.linspace(a, b, 5)], (0, 0, 0), R1 if i % 2 == 1 else W, 56)
    h.lathe([(rad(Z0) + .22, .48), (rad(Z0) + .22, Z0 + .10), (rad(Z0) + .10, Z0 + .25), (rad(Z0) - .02, Z0 + .28)], (0, 0, 0), S, 56)
    for z in zs[1:-1]: h.lathe([(rad(z) - .02, z - .05), (rad(z) + .045, z - .035), (rad(z) + .045, z + .035), (rad(z) - .02, z + .05)], (0, 0, 0), K, 56)
    def window(z, a, w=.62, q=1.15, hood=True):
        r = rad(z + q / 2) - .06
        with h.at((*A(r, a)[:2], z), math.degrees(a) + 90, 0, 0):                     # wall frame: -y looks out
            h.box((w + .30, .26, .10), (w / 2 - w / 2, -.06, -.05), K, bevel=.02); [h.box((.13, .20, q), (s * (w / 2 + .065), -.04, q / 2), K, bevel=.012) for s in (-1, 1)]; h.box((w + .36, .24, .16), (0, -.05, q + .08), K, bevel=.02)
            if hood: h.add([(-w / 2 - .20, -.17, q + .16), (w / 2 + .20, -.17, q + .16), (0, -.17, q + .42), (-w / 2 - .20, .12, q + .16), (w / 2 + .20, .12, q + .16), (0, .12, q + .42)], [(0, 1, 2), (1, 4, 5, 2), (3, 0, 2, 5)], K)
            with h.at((-w / 2, -.09, 0)): h.pane(0, w, 0, q, .02, 2, 3, D, "Glass_Window", .05, .05)
    for z, a in ((3.55, 90), (6.0, 200), (9.0, 20), (12.0, 250), (14.8, 100), (17.6, 0)): window(z, math.radians(a))
    # entrance porch: small gabled stone house in front of the door
    P = [(3.95, -1.05), (3.95, 1.05), (2.4, 1.05), (2.4, -1.05)]; h.shell(P, .22, 3.05, W, {0: [(.50, 1.60, .38, 2.62, h.arch(.45, W, then=h.plank_door("Paint_Red", D, rise=.45), trim=K, tw=.14, tout=.04, key=True))], 1: [(.55, 1.05, 1.3, 2.1, h.sash(1, 2, units=1, frame=D, case=K, cw=.08))], 3: [(.55, 1.05, 1.3, 2.1, h.sash(1, 2, units=1, frame=D, case=K, cw=.08))]}, .22, skip=(2,))
    h.roofs([dict(x0=2.0, x1=4.25, y0=-1.35, y1=1.35, z=3.02, tan=.75, axis="x", ends="gg")], "flat", ("Clay_B", "Paint_Red"), fascia=K, soffit=K, flat=False, fh=.10); h.gable((3.95, -1.05), (3.95, 1.05), 3.03, 1.05 * .75 + .16, W); h.band(P, .22, .42, S, .05)
    with h.on(P[0], P[1], 0): h.lantern(.26, 2.35, 1.0, real=520); h.lantern(1.84, 2.35, 1.0); h.text("1927", .20, (1.05, -.02, 3.32), D, .02, -90)
    for i in range(3): h.box((.36, 2.0 - i * .0, .20), (4.18 + i * .0 + .0, 0, .10), S) if False else None
    h.box((.42, 2.1, .30), (4.18, 0, .15 + .08), "Concrete_Smooth", bevel=.02); h.box((.42, 2.5, .13), (4.60, 0, .065), "Concrete_Smooth", bevel=.02)
    h.poster("plaque", .62, (3.965, 0, 1.6), 0) if False else None
    # gallery: corbels, floor, iron rail; service room, lantern with lens, dome
    for i in range(20): a = 2 * math.pi * i / 20; h.box((.62, .16, .16), (*A(r1 + .28, a)[:2], Z1 + .02), K, bevel=.03, yaw=math.degrees(a)); h.box((.34, .16, .22), (*A(r1 + .12, a)[:2], Z1 - .16), K, bevel=.03, yaw=math.degrees(a))
    h.lathe([(r1 - .1, Z1 + .08), (r1 + .78, Z1 + .08), (r1 + .84, Z1 + .12), (r1 + .84, Z1 + .24), (r1 + .78, Z1 + .28), (0, Z1 + .28)], (0, 0, 0), K, 56); G = Z1 + .28; rr = r1 + .70; ring = lambda r, z, m=56: [A(r, 2 * math.pi * i / m, z) for i in range(m)]
    for z, r in ((G + 1.08, .030), (G + .72, .014), (G + .40, .014), (G + .10, .018)): h.tube(ring(rr, z), r, D, 6, closed=True)
    for i in range(20): a = 2 * math.pi * i / 20; h.tube([A(rr, a, G), A(rr, a, G + 1.08)], .022, D, 6); h.lathe([(0, 0), (.035, .02), (.04, .05), (0, .09)], A(rr, a, G + 1.09), D, 8)
    for i in range(100): a = 2 * math.pi * i / 100; (i % 5) and h.tube([A(rr, a, G + .10), A(rr, a, G + 1.08)], .008, D, 4)
    h.lathe([(1.42, G), (1.42, G + 1.22), (1.52, G + 1.26), (1.52, G + 1.36), (1.38, G + 1.40)], (0, 0, 0), R1, 32); a = math.radians(-60)
    with h.at((*A(1.40, a)[:2], G), math.degrees(a) + 90): h.box((.62, .08, 1.14), (0, -.02, .57), K, bevel=.01); h.box((.54, .05, 1.06), (0, -.05, .55), D, bevel=.01); h.box((.04, .04, .10), (.2, -.09, .6), K)
    g0, g1, m = G + 1.38, G + 3.35, 12; h.prism([A(1.36, 2 * math.pi * i / m)[:2] for i in range(m)], g0 - .06, g0, D)
    for i in range(m):
        a, b = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m; h.beam(A(1.30, a, g0), A(1.30, a, g1), .06, .06, D, up=(math.cos(a), math.sin(a), 0)); p, q = A(1.29, a), A(1.29, b); h.quad((*p[:2], g0), (*q[:2], g0), (*q[:2], g1), (*p[:2], g1), "Glass_Clear"); z = (g0 + g1) / 2; h.beam((*p[:2], z - .33), (*q[:2], z - .33), .03, .035, D); h.beam((*p[:2], z + .33), (*q[:2], z + .33), .03, .035, D)
    for z, q in ((g0 + .02, .05), (g1, .06)): h.tube(ring(1.30, z, 24), q, D, 6, closed=True)
    zc = (g0 + g1) / 2; h.lathe([(.30, g0), (.30, zc - .62), (.42, zc - .58), (.42, zc - .54), (0, zc - .54)], (0, 0, 0), D, 24); prof = [(.30, -.50)] + [q for i in range(9) for q in ((.36 + .17 * math.cos((i - 4) * .30), -.47 + i * .105), (.31 + .16 * math.cos((i - 4) * .30), -.47 + i * .105 + .05))] + [(.28, .50)]
    h.lathe([(r, zc + z) for r, z in prof], (0, 0, 0), "Glass_Frosted", 28); h.lathe([(0, zc - .30), (.10, zc - .26), (.15, zc), (.10, zc + .26), (0, zc + .30)], (0, 0, 0), "Lamp_Beacon", 16); [h.beam(A(.56, a, zc - .54), A(.56, a, zc + .54), .03, .03, "Brass_Old", up=(math.cos(a), math.sin(a), 0)) for a in np.linspace(0, 6.283, 9)[:-1]]; h.lathe([(.58, zc + .50), (.58, zc + .56), (.20, zc + .72), (0, zc + .74)], (0, 0, 0), "Brass_Old", 24)
    h.lathe([(1.62, g1 + .02), (1.66, g1 + .06), (1.60, g1 + .14), (1.45, g1 + .30), (1.10, g1 + .78), (.62, g1 + 1.14), (.26, g1 + 1.30), (.24, g1 + 1.42), (.30, g1 + 1.46), (.32, g1 + 1.62), (.20, g1 + 1.78), (.06, g1 + 1.86), (.02, g1 + 2.0)], (0, 0, 0), "Paint_Red", 24, ); h.lathe([(0, g1 + .01), (1.62, g1 + .02)], (0, 0, 0), D, 24)
    for i in range(12): a = 2 * math.pi * i / 12; h.tube([A(1.61, a, g1 + .15), A(1.46, a, g1 + .31), A(1.11, a, g1 + .79), A(.63, a, g1 + 1.15), A(.27, a, g1 + 1.31)], .020, "Paint_Red", 5)
    h.tube([(0, 0, g1 + 1.9), (0, 0, g1 + 2.55)], .018, D, 5); h.tube([A(1.7, 2.2, G + 1.0), A(1.66, 2.2, g1 + .1), A(.3, 2.2, g1 + 1.5)], .008, D, 4); q = [A(rad(z) + .05, 2.2, z) for z in np.linspace(.6, Z1 - .3, 10)]; h.tube(q, .014, D, 4)
    # ladder rungs on the back from the gallery, terrace with chain posts, bench, plaque stone, flower tubs
    ch = [A(4.18, math.radians(a), .22) for a in (38, 68, 98, 128, 158, 188, 218, 248, 278, 308, 322)]
    for p in ch: h.lathe([(.10, .22), (.09, .72), (.12, .76), (.10, .86), (0, .90)], (p[0], p[1], 0), K, 12)
    for a, b in zip(ch, ch[1:]): h.cable((a[0], a[1], .78), (b[0], b[1], .78), .16, .016, D, 9)
    with h.at((4.15, 2.15, .13), 20): h.add([(.18, -.45, 0), (.18, .45, 0), (-.05, .45, .78), (-.05, -.45, .78), (-.28, -.45, 0), (-.28, .45, 0)], [(0, 1, 2, 3), (4, 0, 3), (1, 5, 2), (5, 4, 3, 2)], S); h.poster("plaque", .72, (.085, 0, .42), 0) if False else None
    with h.at((4.15, 2.15, .13), 20):
        with h.frame((.068, 0, .40), (.959, 0, .283)): h.poster("plaque", .74, (.012, 0, 0), 0, D)
    for y in (-1.45, 1.45): h.pot(4.0, y, .24, .42, "Clay_B", "agave", .22)
    h.bench(-2.55 - .95, 1.2, 160, 1.4, "Paint_Red", z=.60) if False else None
    h.point("door", 4.35, 0, .38, 0); h.point("beam", 0, 0, zc, 0); h.point("gallery", rr - .4, 0, G, 0); h.point("view", 4.3, -2.6, .22, -30); h.light("point", (0, 0, zc), 1800, "ffe2a8", 14)
    V = [("front", (23, -14, 1.8), (0, 0, 12.5), 20), ("base", (9.5, -4.5, 1.8), (0, 0, 2.6), 24), ("top", (9, -7, 25.5), (0, 0, 23.5), 32), ("back", (-20, 16, 16), (0, 0, 12.5), 24)]
    h.finish(views=V, person=[(5.3, .9), (rr - .35, -.4, G)])


def beach_kiosk():
    h = Home("beach_kiosk"); A_, B, C, Y, T = "Paint_Pink", "Paint_Mint", "Paint_Coral", "Paint_Butter", "Trim_White"; h.alias.update(Metal_White=T, Wood_Dark="Timber_Teak", Wood_Teak="Timber_Teak", Metal_Grey=T, Trim_Chrome=T, Trim_Aluminium=T, Metal_Yellow=Y); F = .14; X0, X1, Y0, Y1, Z = -1.75, .75, -2.25, 2.25, 2.75; CH, HH = 1.05, 2.42
    # deck, frame posts, boards in changing colours, open front and right side with counters
    n = 24; [h.plank((-1.95, -2.85 + (i + .5) * 5.7 / n, F), (1.9, -2.85 + (i + .5) * 5.7 / n, F), 5.7 / n - .008, .04, "Plank_Grey") for i in range(n)]; h.box((3.8, 5.65, .08), (0, 0, F - .085), "Wood_Teak")
    for x in (X0, X1):
        for y in (Y0, Y1): h.box((.13, .13, Z), (x, y, F + Z / 2), T, bevel=.012)
    h.box((.13, .13, Z), (X1, .55, F + Z / 2), T, bevel=.012)

    def boards(a, b, z0, z1, cols, w=.14, back=True):
        L = math.dist(a, b); n = max(1, round(L / w))
        with h.on(a, b, F):
            for i in range(n): h.box((L / n - .006, .035, z1 - z0), (L * (i + .5) / n, 0, (z0 + z1) / 2), cols[i % len(cols)], bevel=.005)
            h.quad((L, .02, z0), (0, .02, z0), (0, .02, z1), (L, .02, z1), T); h.quad((0, .012, z0), (L, .012, z0), (L, .012, z1), (0, .012, z1), T)
    cols = (A_, A_, Y, Y, B, B)
    boards((X1, Y0), (X1, Y1), .0, CH, cols); boards((X1, Y1), (X0, Y1), 0, Z, cols); boards((X0, Y0), (X1, Y0), .0, CH, cols); boards((X0, Y1), (X0, .35), 0, Z, cols); boards((X0, -.65), (X0, Y0), 0, Z, cols); boards((X0, .35), (X0, -.65), 2.12, Z, cols); boards((X1, Y0), (X1, Y1), HH, Z, (C,)); boards((X0, Y0), (X1, Y0), HH, Z, (C,))
    h.quad((X0, Y0, F + .012), (X1, Y0, F + .012), (X1, Y1, F + .012), (X0, Y1, F + .012), "Wood_Teak"); h.quad((X0, Y1, F + Z - .02), (X1, Y1, F + Z - .02), (X1, Y0, F + Z - .02), (X0, Y0, F + Z - .02), T)
    h.box((.62, 4.75, .055), (X1 + .16, 0, F + CH + .03), "Wood_Teak", bevel=.012); h.box((2.5, .55, .055), (-.55, Y0 - .10, F + CH + .03), "Wood_Teak", bevel=.012); [h.beam((X1 + .02, y, F + CH - .34), (X1 + .40, y, F + CH - .01), .05, .05, T) for y in (-2.0, -.8, .55, 2.0)]
    # raised shutters as shades, with struts and painted sun rays
    for (a, b) in (((X1 + .03, Y0 + .08), (X1 + .03, .48)), ((X1 + .03, .62), (X1 + .03, Y1 - .08)), ((X0 + .10, Y0 - .03), (X1 - .08, Y0 - .03))):
        L = math.dist(a, b)
        with h.on(a, b, F + HH):
            with h.at((0, 0, 0), 0, 0, 14):
                m = round(L / .14); [h.box((L / m - .005, 1.12, .03), (L * (i + .5) / m, -.58, 0), cols[i % 6], bevel=.004) for i in range(m)]; [h.box((L, .08, .03), (L / 2, y, -.03), T) for y in (-.12, -1.05)]
            for u in (.06, L - .06): h.tube([(u, -.02, -.62), (u, -1.0, -.25)], .012, "Metal_Dark", 6)
    # roof: curved sign board in front, blue striped canvas like boards, giant orange with a straw
    h.roofs([dict(x0=X0 - .35, x1=X1 + .45, y0=Y0 - .4, y1=Y1 + .4, z=F + Z + .04, tan=.26, axis="y", ends="gg")], "seam", ("Metal_Teal",), fascia=T, soffit=T, flat=False, fh=.12, seam=.32)
    for a, b in (((X1, Y1), (X0, Y1)), ((X0, Y0), (X1, Y0))): h.gable(a, b, F + Z, 1.25 * .26 + .06, Y)
    N = 16; P = [(-1.9 + 3.8 * i / N, .58 + .30 * math.sin(math.pi * i / N)) for i in range(N + 1)]; x = X1 + .38; V = [(x, -1.9, 0), (x, 1.9, 0)] + [(x, y, z) for y, z in P[::-1]]; zz = F + Z + .02
    for o, m, sg in ((.03, C, 1), (-.03, C, -1)): Q = [(p[0] + o, p[1], p[2] + zz) for p in V]; h.poly(Q if sg > 0 else Q[::-1], m)
    h.sweep([(-.045, -.03), (.045, -.03), (.045, .03), (-.045, .03)], [(x, y, z + zz) for y, z in [(-1.9, 0)] + P + [(1.9, 0)]], T); h.box((.09, 3.86, .06), (x, 0, zz), T); h.text("LA ONDA", .44, (x + .035, 0, zz + .20), T, .05); h.text("fruta · raspados", .11, (x + .035, 0, zz + .06), Y, .02)
    h.bulbs([(x + .06, y, z + zz + .07) for y, z in P[::4]], .0, .18, r=.026); [h.beam((x - .02, y, zz + .45), (X1 - .45, y, zz + .28), .04, .04, T) for y in (-1.2, 1.2)]
    ox, oy, oz, r = -.55, -1.25, F + Z + 1.06, .62; h.lathe([(r * math.sin(a), oz - r * math.cos(a) * .96) for a in np.linspace(0, math.pi, 17)], (ox, oy, 0), "Fruit_Orange", 32); h.lathe([(.05, oz + r * .9), (.10, oz + r * .96), (.03, oz + r * 1.02), (.025, oz + r * 1.12), (0, oz + r * 1.13)], (ox, oy, 0), "Leaf_Green", 10); h.twoside([(ox, oy, oz + r * 1.06), (ox + .20, oy + .16, oz + r * 1.22), (ox + .52, oy + .22, oz + r * 1.12), (ox + .24, oy - .04, oz + r * 1.10)], [(0, 3, 2, 1)], "Leaf_Green", .01)
    sd = [Vector((ox + .20, oy - .22, oz + .42)), Vector((ox + .42, oy - .55, oz + 1.10)), Vector((ox + .85, oy - .72, oz + 1.28))]
    for a, b in zip(sd, sd[1:]):
        k = max(2, round((b - a).length / .13)); [h.tube([a + (b - a) * (i / k), a + (b - a) * ((i + 1) / k)], .055, T if i % 2 else C, 12) for i in range(k)]
    # inside: back shelves with bottles and fruit, fridge, sink, menu, blender, sacks; lamps
    for z in (1.25, 1.62, 1.99): h.box((.26, 2.3, .03), (X0 + .17, Y1 - 1.2, F + z), T)
    g = h.r
    for z in (1.265, 1.635):
        for i in range(12): m = g.choice((C, Y, B, "Leaf_Green", "Fruit_Orange", A_)); y = Y1 - .18 - i * .185; h.lathe([(.042, 0), (.042, .17), (.018, .22), (.018, .27), (0, .27)], (X0 + .17, y, F + z), m, 10)
    for i in range(16): y = Y1 - .2 - (i % 8) * .27; h.lathe([(.075 * math.sin(a), .075 - .075 * math.cos(a)) for a in np.linspace(0, math.pi, 7)], (X0 + .12 + .1 * (i // 8), y, F + 2.005), ("Fruit_Orange", Y, "Leaf_Green")[i % 3], 10)
    h.box((.55, .62, 1.7), (X0 + .34, -1.0 - .25, F + .86), T, bevel=.03); h.box((.02, .50, 1.35), (X0 + .625, -1.25, F + .98), "Metal_Dark", bevel=.005); [h.box((.015, .42, .20), (X0 + .64, -1.25, F + .50 + i * .30), (C, Y, B, A_)[i]) for i in range(4)]; h.poster("menu", .74, (X0 + .06, -1.0 - .0 + 1.05 - .0, 0), 0) if False else None
    for y, m in ((1.7, "Fruit_Orange"), (1.25, Y), (.88, "Leaf_Green")):                                           # fruit crates on the counter
        h.crate(X1 + .16, y, 90, (.36, .28, .14), "Wood_Teak", F + CH + .06); [h.lathe([(.062 * math.sin(a), .062 - .062 * math.cos(a)) for a in np.linspace(0, math.pi, 7)], (X1 + .16 + (i // 4 - 1) * .09, y - .13 + (i % 4) * .088, F + CH + .12 + .02 * (i % 2)), m, 9) for i in range(12)]
    h.lathe([(.075, 0), (.08, .13), (.05, .16), (.065, .38), (.07, .40), (0, .41)], (X1 - .10, -.35, F + CH + .058), "Metal_Dark", 14); h.box((.22, .26, .24), (X1 - .02, .28, F + CH + .18), "Metal_Dark", bevel=.02); h.box((.02, .20, .12), (X1 - .14, .28, F + CH + .37), "Metal_Dark"); [h.lathe([(.035, 0), (.045, .12), (0, .12)], (X1 + .28, -.6 - i * .13, F + CH + .058), (C, Y, B)[i], 12) or h.tube([(X1 + .28, -.6 - i * .13, F + CH + .17), (X1 + .31, -.57 - i * .13, F + CH + .30)], .005, T, 4) for i in range(3)]
    h.box((.05, 3.9, .035), (X1 - .25, 0, F + Z - .06), "Lamp_Inside"); h.light("point", (-.45, 0, F + 2.3), 620, "ffe0b0", 6); h.light("point", (X1 + .75, 0, F + 2.55), 320, "ffc98a", 5)
    # menu boards on the front posts, stools, hanging coconuts, surfboard at the side, speaker, bunting, bin
    h.poster("menu", .62, (X1 + .05, 2.25 - .0 - .0, 0), 0) if False else None
    with h.at((1.72, 2.55, F), 12): h.beam((.12, -.36, 0), (-.02, -.36, 1.28), .04, .04, "Wood_Teak", up=(0, 1, 0)); h.beam((.12, .36, 0), (-.02, .36, 1.28), .04, .04, "Wood_Teak", up=(0, 1, 0)); [h.beam((-.36, y, 0), (-.03, y, 1.24), .035, .035, "Wood_Teak", up=(0, 1, 0)) for y in (-.33, .33)]
    with h.at((1.72, 2.55, F), 12):
        with h.frame((.075, 0, .76), (.994, 0, .11)): h.poster("menu", .70, (.02, 0, 0), 0, "Wood_Teak")
    for i, y in enumerate((-1.85, -1.1, -.35)): h.cyl(.17, .05, (1.50, y, F + .74), (C, Y, B)[i], 18); h.lathe([(.17, .0), (.16, .02), (.03, .04), (.025, .74)], (1.50, y, F), "Metal_Dark", 14); h.tube([(1.50 + .13 * math.cos(q), y + .13 * math.sin(q), F + .28) for q in np.linspace(0, 6.283, 13)[:-1]], .010, "Metal_Dark", 5, closed=True)
    def board(c, yaw, L, m, m2):
        with h.at(c, yaw, 0, 0): S = [(-.0, .02)] + [(.27 * math.sin(math.pi * (i / 14)**.8)**.75, L * i / 14) for i in range(1, 14)] + [(0, L)]; O = S + [(-a, z) for a, z in S[1:-1][::-1]]; fr = [(.035, a, z) for a, z in O]; bk = [(-.035, a, z) for a, z in O]; h.poly(fr, m); h.poly(bk[::-1], m); k = len(O); h.add(fr + bk, [(k + i, k + (i + 1) % k, (i + 1) % k, i) for i in range(k)], T, smooth=True); h.quad((.037, -.03, .1), (.037, .03, .1), (.037, .03, L - .1), (.037, -.03, L - .1), m2); h.quad((.0365, -.26, L * .42), (.0365, .26, L * .42), (.0365, .24, L * .56), (.0365, -.24, L * .56), m2)
    with h.at((-1.15, Y1 + .36, F), 90, -7): board((.05, 0, 0), 0, 2.25, Y, C)
    with h.at((-.45, Y1 + .33, F), 90, -7): board((.05, 0, 0), 0, 2.0, "Metal_Teal", T)
    with h.on((X1, Y1), (X0, Y1), F): h.lantern(.35, 2.25, .9, "Metal_Dark", kind="globe", y0=-.02)
    for a, b in (((X1 + .43, Y1 + .35, F + Z), (X1 + .43, Y0 - .35, F + Z)),):
        n = 18
        for i in range(n): y0_, y1_ = a[1] + (b[1] - a[1]) * i / n, a[1] + (b[1] - a[1]) * (i + .86) / n; h.twoside([(a[0], y1_, a[2] - .02), (a[0], y0_, a[2] - .02), (a[0], (y0_ + y1_) / 2, a[2] - .24)], [(0, 1, 2)], (C, Y, "Metal_Teal", A_, B)[i % 5], .004)
    with h.on((X0, Y1), (X0, Y0), F):
        h.tank(3.7, -.24, .17, .9, T); h.tank(4.1, -.24, .17, .9, T); h.vent(3.6, 2.35, .5, .28, T); h.crate(.55, -.32, 5, (.5, .36, .3), "Wood_Teak"); h.crate(.55, -.32, -8, (.5, .36, .3), "Wood_Teak", .31); [h.box((.11, .04, 2.1), (1.96 + i * .115, .05, 1.06), C, bevel=.004) for i in range(8)]; h.box((.8, .03, .08), (2.4, .02, .4), T); h.box((.8, .03, .08), (2.4, .02, 1.7), T); h.box((.04, .06, .14), (2.7, .0, 1.05), "Metal_Dark")
    h.prop("cooler", (-.95, Y0 - .45, F), -90); h.prop("trash_beach", (1.55, -2.75, 0), 0)
    h.point("door", 1.45, .2, F, 180); h.point("counter", 1.35, -.2, F, 180); h.point("seller", .1, -.1, F, 0); h.point("back", X0 - .5, -.15, 0, 180)
    V = [("front", (7.6, -4.2, 1.9), (0, 0, 2.0), 25), ("left", (5.4, 6.2, 3.4), (0, 0, 1.6), 27), ("close", (3.3, -.4, 1.7), (-.8, .1, 1.7), 20), ("back", (-6.6, -4.6, 3.6), (0, 0, 1.6), 27)]
    h.finish(views=V, person=[(2.3, 1.2), (.0, -.5, F)])


def lifeguard_a():
    h = Home("lifeguard_a"); A_, Y, T, C = "Paint_Pink", "Paint_Butter", "Trim_White", "Paint_Coral"; h.alias.update(Metal_White=T, Wood_Dark="Pile_Wood", Metal_Grey=T, Trim_Chrome=T, Trim_Aluminium=T); F = 1.55
    # stilts with braces, deck, ramp down at the back
    for x in (-1.0, 1.0, 2.35):
        for y in (-1.6, 1.6): h.lathe([(.12, -.6), (.115, F - .30), (.0, F - .30)], (x, y, 0), "Pile_Wood", 12); h.box((.36, .36, .06), (x, y, .02), "Concrete_Smooth", bevel=.02)
    for y in (-1.6, 1.6): h.beam((-1.0, y, .25), (1.0, y, F - .4), .05, .14, "Pile_Wood", up=(0, 1, 0)); h.beam((-1.0, y, F - .4), (1.0, y, .25), .05, .14, "Pile_Wood", up=(0, 1, 0)); h.box((3.9, .10, .22), (.72, y, F - .19), "Pile_Wood")
    for x in (-1.0, 1.0, 2.35): h.box((.12, 3.7, .20), (x + .11, 0, F - .38), "Pile_Wood"); 
    n = 28; [h.plank((-1.22 + (i + .5) * 3.95 / n, -1.9, F), (-1.22 + (i + .5) * 3.95 / n, 1.9, F), 3.95 / n - .008, .04, "Plank_Grey") for i in range(n)]
    L = math.hypot(2.55, F); yaw = 180
    with h.at((-1.24, 0, F), 180):
        a = math.degrees(math.atan2(F, 2.55))
        with h.at((0, 0, 0), 0, a): m = 19; [h.plank((L * (i + .5) / m, -.62, 0), (L * (i + .5) / m, .62, 0), L / m - .008, .04, "Plank_Grey") for i in range(m)]; [h.box((.05, 1.1, .03), (.28 + i * .36, 0, .012), "Plank_Grey") for i in range(8)]; [h.box((L, .08, .18), (L / 2, s * .56, -.13), "Pile_Wood") for s in (-1, 1)]
        for s in (-1, 1): h.beam((.0, s * .66, .92), (2.55, s * .66, .92 - F), .08, .05, T); h.beam((.0, s * .66, .48), (2.55, s * .66, .48 - F), .035, .10, A_ if s > 0 else Y); [h.beam((x, s * .66, -F * x / 2.55 - .15), (x, s * .66, -F * x / 2.55 + .92), .07, .07, T, up=(1, 0, 0)) for x in (.05, 1.3, 2.5)]
    # railing round the deck with sunburst boards at the front corners
    for a, b in (((2.68, -1.85), (2.68, 1.85)), ((2.68, 1.85), (-1.18, 1.85)), ((-1.18, 1.85), (-1.18, .70)), ((-1.18, -.70), (-1.18, -1.85)), ((-1.18, -1.85), (2.68, -1.85))):
        D_ = math.dist(a, b); k = max(1, round(D_ / 1.25))
        with h.on(a, b, F): h.box((D_ + .08, .10, .05), (D_ / 2, 0, .98), T, bevel=.01); [h.box((D_, .03, .11), (D_ / 2, 0, z), (Y, A_)[j % 2], bevel=.005) for j, z in enumerate((.25, .48, .71))]; [h.box((.08, .08, 1.0), (D_ * i / k, 0, .5), T, bevel=.008) for i in range(k + 1)]
    # hut: walls lean outwards, wide window flap open to the sea, deco fins, round corner boards
    hx0, hx1, w, H, le = -.95, 1.15, 1.32, 2.15, .16
    def wall(a, b, a2, b2, cols, ops=(), z1=H):                                                # leaning board wall with openings (u0, u1, z0, z1) as shares of the width
        A0, B0, A1, B1 = (Vector(q) for q in (a, b, a2, b2)); D_ = (B0 - A0).length; n = max(2, round(D_ / .135)); N_ = (B0 - A0).cross(A1 - A0).normalized()
        for i in range(n):
            s0, s1 = i / n + .002, (i + 1) / n - .002; sm = (s0 + s1) / 2; seg = [(0, 1)]
            for u0, u1, v0, v1 in ops:
                if u0 < sm < u1: seg = [q for p in seg for q in ((p[0], min(p[1], v0)), (max(p[0], v1), p[1])) if q[1] - q[0] > .01]
            for v0, v1 in seg:
                pt = lambda s, v: (A0.lerp(B0, s)).lerp(A1.lerp(B1, s), v); Q = [pt(s0, v0), pt(s1, v0), pt(s1, v1), pt(s0, v1)]; I = [q - N_ * .035 for q in Q]; m = cols[i % len(cols)]; h.add(Q + I, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], m)
        for u0, u1, v0, v1 in ops:
            pt = lambda s, v: tuple((A0.lerp(B0, s)).lerp(A1.lerp(B1, s), v)); up = tuple(N_)
            for p, q in ((pt(u0, v0), pt(u1, v0)), (pt(u0, v1), pt(u1, v1)), (pt(u0, v0), pt(u0, v1)), (pt(u1, v0), pt(u1, v1))): h.beam(p, q, .075, .075, T, up=up)
        return N_
    z0, z1 = F, F + H; l = le; c1 = (A_, A_, A_, Y, Y, Y); fr = wall((hx1, -w, z0), (hx1, w, z0), (hx1 + l, -w - l, z1), (hx1 + l, w + l, z1), c1, [(.10, .90, .42, .90)]); wall((hx1, w, z0), (hx0, w, z0), (hx1 + l, w + l, z1), (hx0 - .0, w + l, z1), c1, [(.22, .72, .45, .88)]); wall((hx0, w, z0), (hx0, -w, z0), (hx0, w + l, z1), (hx0, -w - l, z1), c1, [(.34, .66, .0, .93)]); wall((hx0, -w, z0), (hx1, -w, z0), (hx0, -w - l, z1), (hx1 + l, -w - l, z1), c1, [(.28, .78, .45, .88)])
    h.quad((hx0, -w, F + .01), (hx1, -w, F + .01), (hx1, w, F + .01), (hx0, w, F + .01), "Plank_Grey"); [h.beam((x, s * w, z0), (x + (l if x > 0 else 0), s * (w + l), z1), .12, .12, T) for x in (hx0, hx1) for s in (-1, 1)]
    # flaps over the windows
    for a, b in (((hx1 + l * .95, -w - .02), (hx1 + l * .95, w + .02)), ((hx1 - .30, w + l * .95), (hx0 + .55, w + l * .95)), ((hx0 + .55, -w - l * .95), (hx1 - .28, -w - l * .95))):
        D_ = math.dist(a, b)
        with h.on(a, b, F + H * .92):
            with h.at((0, 0, 0), 0, 0, 10): [h.box((.13, .92, .03), (D_ * (i + .5) / max(1, round(D_ / .135)), -.48, 0), c1[i % 6], bevel=.004) for i in range(max(1, round(D_ / .135)))]; [h.box((D_, .06, .03), (D_ / 2, y, -.03), T) for y in (-.1, -.86)]
            [h.tube([(u, -.03, -.78), (u, -.80, -.16)], .011, T, 6) for u in (.08, D_ - .08)]
    # roof: rounded flat canopy in two steps with a fin and flag, sign letters
    for z, o, m, t in ((z1 + .02, .50, T, .12), (z1 + .14, .34, Y, .10), (z1 + .24, .16, A_, .10)): P = rounded_rect(hx0 - o, hx1 + l + o, -w - l - o, w + l + o, .55, 8); h.prism(P, z, z + t, m, bevel=.025, bottom=True)
    h.box((.10, 1.95, .34), (hx1 + l + .34, 0, z1 + .30), C, bevel=.03); h.text("LIFEGUARD", .22, (hx1 + l + .395, 0, z1 + .20), T, .03); P = [(-.70, 0), (.55, 0), (.55, .22), (.30, .60), (-.05, .92), (-.70, 1.02)]; zz = z1 + .34
    for s in (-1, 1): q = [(x, s * .045, z + zz) for x, z in P]; h.poly(q[::-1] if s > 0 else q, C)
    h.sweep([(-.05, -.02), (.05, -.02), (.05, .02), (-.05, .02)], [(x, 0, z + zz) for x, z in P[1:]], T); [h.box((1.0 - i * .16, .11, .035), (-.18 - i * .07, 0, zz + .18 + i * .17), T) for i in range(5)]
    h.tube([(-.72, 0, zz), (-.72, 0, zz + 2.05)], .022, T, 8); h.lathe([(0, 0), (.04, .02), (.04, .06), (0, .08)], (-.72, 0, zz + 2.04), Y, 10); h.twoside([(-.72, 0, zz + 1.98), (-.40, .06, zz + 1.95), (-.02, -.04, zz + 1.90), (-.02, -.05, zz + 1.46), (-.40, .07, zz + 1.50), (-.72, .01, zz + 1.52)], [(0, 1, 4, 5), (1, 2, 3, 4)], "Metal_Yellow", .004)
    # inside and around: chair, shelf, radio, ring, rescue can, board, steps, binoculars, lamp, number
    h.box((.30, 2.3, .04), (hx1 - .10, 0, F + .86), T, bevel=.01); h.box((.22, .14, .10), (hx1 - .12, .5, F + .93), "Metal_Dark", bevel=.015); [h.cyl(.03, .15, (hx1 - .10, -.4 + s * .04, F + .92), "Metal_Dark", 10, axis="x") for s in (-1, 1)]; h.box((.42, .42, .05), (.15, 0, F + .62), Y, bevel=.02); [h.box((.05, .05, .6), (.15 + a * .17, b * .17, F + .3), T) for a in (-1, 1) for b in (-1, 1)]; h.box((.05, .42, .5), (-.05, 0, F + .95), Y, bevel=.02)
    h.lathe([(0, 2.02), (.06, 2.03), (.08, 2.08), (0, 2.12)], (0, 0, F), "Lamp_Warm", 12); h.light("point", (.2, 0, F + 1.85), 320, "ffcf98", 5); h.light("point", (hx1 + l + .7, 0, z1 - .1), 260, "ffcf98", 4)
    with h.at((2.74, .85, F + .50), 0): h.ring(.03, 0, 0, 0, .30, ("Paint_Red", T))
    with h.at((2.75, -.95, F + .50), 0): h.tube([(.03, -.30, 0), (.03, .30, 0)], .085, "Paint_Red", 12); [h.cyl(.092, .05, (.03, y, 0), T, 12, axis="y") for y in (-.18, .18)]
    h.poster("beach", .82, (-1.24, -1.28, F + .62), 180, T, h=.80) if False else h.poster("beach", .72, (2.735, 0 - .05, F + .52), 0, T, h=.90) if False else None
    with h.on((-1.24, -.72), (-1.24, -1.85), F): h.poster("beach", .84, (.57, -.05, .50), -90, T)
    h.text("1", .55, (hx0 - .06, .92, F + 1.25), T, .03, 180) if False else None
    h.point("door", -1.05, 0, F, 180); h.point("chair", .15, 0, F + .65, 0); h.point("deck", 2.1, 0, F, 0); h.point("ramp", -4.1, 0, 0, 0)
    V = [("front", (8.4, -5.6, 1.7), (0, 0, 2.5), 27), ("left", (6.0, 7.2, 4.6), (0, 0, 2.3), 28), ("back", (-8.6, -4.6, 2.6), (0, 0, 2.2), 28), ("close", (4.6, -1.9, 2.6), (0, .2, 2.7), 20)]
    h.finish(views=V, person=[(2.05, .9, F), (4.2, -2.4)])


def lifeguard_b():
    h = Home("lifeguard_b"); B, W, T, Y = "Paint_Blue", "Paint_White", "Trim_White", "Metal_Yellow"; h.alias.update(Metal_White=T, Wood_Dark="Pile_Wood", Metal_Grey=T, Trim_Chrome=T, Trim_Aluminium=T); F, R_, r, H = 1.50, 2.25, 1.48, 2.25; A = lambda q, a, z=0: (q * math.cos(a), q * math.sin(a), z)
    for i in range(8): a = math.pi / 8 + i * math.pi / 4; p = A(1.88, a); h.lathe([(.12, -.6), (.11, F - .2), (0, F - .2)], (p[0], p[1], 0), "Pile_Wood", 12); q = A(1.88, a + math.pi / 4); (i % 2 == 0) and (h.beam((p[0], p[1], .2), (q[0], q[1], F - .35), .05, .13, "Pile_Wood"), h.beam((p[0], p[1], F - .35), (q[0], q[1], .2), .05, .13, "Pile_Wood"))
    m = 48; h.lathe([(R_ - .12, F - .26), (R_ + .02, F - .24), (R_ + .02, F + .012), (R_ - .05, F + .016), (R_ - .05, F - .05)], (0, 0, 0), T, m); h.lathe([(0, F - .22), (R_ - .1, F - .24)], (0, 0, 0), "Pile_Wood", m)
    n = 32
    for i in range(n): y = -R_ + (i + .5) * 2 * R_ / n; xx = math.sqrt(max(.001, (R_ - .04)**2 - y * y)); h.plank((-xx, y, F), (xx, y, F), 2 * R_ / n - .008, .04, "Plank_Grey")
    # round hut of upright boards in blue and white stripes, wide opening to the sea, door at the back
    N = 36; hole = lambda a: (.92, 1.98) if abs(math.degrees(a)) < 62 else (0, 2.05) if abs(abs(math.degrees(a)) - 180) < 21 else (1.0, 1.9) if 80 < abs(math.degrees(a)) < 121 else None
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N + .004, 2 * math.pi * (i + 1) / N - .004; am = (a0 + a1) / 2; am = am - 2 * math.pi if am > math.pi else am; g = hole(am); mt = B if (i // 2) % 2 else W
        for v0, v1 in ([(0, H)] if not g else [(0, g[0]), (g[1], H)]):
            if v1 - v0 > .02: Q = [A(r, a0, F + v0), A(r, a1, F + v0), A(r, a1, F + v1), A(r, a0, F + v1)]; I = [A(r - .04, a0, F + v0), A(r - .04, a1, F + v0), A(r - .04, a1, F + v1), A(r - .04, a0, F + v1)]; h.add(Q + I, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], mt)
    arc = lambda q, a, b, z, k=12: [A(q, math.radians(a + (b - a) * i / k), F + z) for i in range(k + 1)]
    for a, b, z in ((-62, 62, .92), (-62, 62, 1.98), (80, 120, 1.0), (80, 120, 1.9), (-120, -80, 1.0), (-120, -80, 1.9)): h.rail([(p[0], p[1], p[2] - .04) for p in arc(r + .0, a, b, z)], .14, .07, T)
    for a, z0, z1 in ((-62, .92, 1.98), (62, .92, 1.98), (80, 1, 1.9), (120, 1, 1.9), (-80, 1, 1.9), (-120, 1, 1.9), (159, 0, 2.05), (201, 0, 2.05)): p = A(r, math.radians(a)); h.box((.12, .07, z1 - z0), (p[0], p[1], F + (z0 + z1) / 2), T, yaw=a)
    h.sweep([(-.30, -.02), (.10, -.02), (.10, .02), (-.30, .02)], arc(r, -60, 60, .97, 16), T); h.rail(arc(r, 160, 200, 2.05, 5), .13, .08, T); h.band([], 0, 0, T) if False else None; h.tube([A(r + .01, 2 * math.pi * i / m, F + .06) for i in range(m)], .05, T, 6, closed=True); h.tube([A(r + .01, 2 * math.pi * i / m, F + H - .02) for i in range(m)], .05, T, 6, closed=True)
    # round shade ring over the opening and conical striped roof with a ball and flag
    seg = 24
    for i in range(seg):
        a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg; mt = B if i % 2 else W; zz = F + H; h.poly([A(2.28, a, zz - .10), A(2.28, b, zz - .10), A(.16, b, zz + 1.02), A(.16, a, zz + 1.02)], mt); h.poly([A(2.28, b, zz - .13), A(2.28, a, zz - .13), A(.16, a, zz + .98), A(.16, b, zz + .98)], T)
        am = (a + b) / 2; V = [A(2.285, b, zz - .09), A(2.285, a, zz - .09)] + [A(2.285, a + (b - a) * q / 8, zz - .19 - .10 * math.sin(math.pi * q / 8)) for q in range(9)]; h.twoside(V, [tuple(range(11))], mt, .006); h.beam(A(2.2, a, zz - .10), A(1.40, a, zz + .30), .05, .07, T) if i % 2 else None
    h.tube([A(2.28, 2 * math.pi * i / m, F + H - .10) for i in range(m)], .035, T, 6, closed=True); z = F + H + 1.0; h.lathe([(0, z - .04), (.17, z - .04)], (0, 0, 0), T, 18); h.lathe([(.18, z), (.20, z + .05), (.10, z + .10), (.17, z + .22), (.19, z + .32), (.14, z + .43), (.03, z + .50), (.025, z + 1.6), (0, z + 1.62)], (0, 0, 0), T, 18); h.twoside([(0, 0, z + 1.56), (.32, .05, z + 1.53), (.70, -.05, z + 1.48), (.70, -.06, z + 1.08), (.32, .06, z + 1.12), (0, .01, z + 1.14)], [(0, 1, 4, 5), (1, 2, 3, 4)], "Paint_Red", .004)
    # railing round the deck, stairs at the back, sign, gear
    for z, q in ((.98, .035), (.52, .02), (.12, .02)): h.tube(arc(R_ - .10, -160, 160, z, 44), q, T, 6)
    for i in range(33): a = math.radians(-160 + i * 10); big = i % 4 == 0; h.tube([A(R_ - .10, a, F), A(R_ - .10, a, F + (1.02 if big else .98))], .035 if big else .012, T, 6)
    n = 8; h.flight(-R_ - n * .235 + .08, 0, 0, 0, n, F / n, .235, 1.05, "Plank_Grey", T, closed=False)
    P = arc(2.30, -31, 31, H + .10, 16); h.sweep([(-.02, -.19), (.03, -.19), (.03, .19), (-.02, .19)], P, "Paint_Red"); h.sweep([(-.03, -.02), (.045, -.02), (.045, .02), (-.03, .02)], [(p[0], p[1], p[2] + .20) for p in P], T); h.sweep([(-.03, -.02), (.045, -.02), (.045, .02), (-.03, .02)], [(p[0], p[1], p[2] - .20) for p in P], T); word = "LIFEGUARD"; ws = dict(L=.78, I=.42, F=.8, E=.86, G=1.12, U=1.05, A=1.08, R=.98, D=1.08); tot = sum(ws[c] for c in word); at_ = 0
    for c in word: a = -26 + 52 * (at_ + ws[c] / 2) / tot; at_ += ws[c]; p = A(2.33, math.radians(a), F + H - .005); h.text(c, .22, p, T, .025, a)
    h.ring(*A(r + .07, math.radians(71), F + 1.45), 71, .30, ("Paint_Red", T)); h.ring(*A(r + .07, math.radians(-71), F + 1.45), -71, .30, ("Paint_Red", T))
    with h.at(A(R_ - .06, math.radians(35), F + .55), 35): h.tube([(.05, -.30, 0), (.05, .30, 0)], .085, "Paint_Red", 12); [h.cyl(.092, .05, (.05, y, 0), T, 12, axis="y") for y in (-.18, .18)]
    h.box((.42, .42, .05), (.1, 0, F + .66), Y, bevel=.02); [h.box((.05, .05, .64), (.1 + a * .17, b * .17, F + .32), T) for a in (-1, 1) for b in (-1, 1)]; h.box((.05, .42, .5), (-.10, 0, F + 1.0), Y, bevel=.02); h.box((.24, .15, .10), (1.18, .4, F + 1.05), "Metal_Dark", bevel=.015)
    with h.at((1.2, -.45, F)): h.tube([(0, 0, .95), (0, 0, 1.25)], .014, "Metal_Dark", 6); h.cyl(.045, .42, (.02, 0, 1.28), "Metal_Dark", 12, axis="x")
    with h.on((-1.45, 1.95), (-2.05, 1.05), F): h.poster("beach", .70, (.52, .06, .54), -90, T) if False else None
    with h.at((-3.1, 1.25, 0), 180): [h.lathe([(.05, -.4), (.05, 1.75), (0, 1.76)], (0, s * .5, 0), "Pile_Wood", 10) for s in (-1, 1)]; h.poster("beach", .92, (.06, 0, 1.12), 0, T)
    h.lathe([(0, 2.06), (.06, 2.07), (.09, 2.12), (0, 2.18)], (0, 0, F), "Lamp_Warm", 12); h.light("point", (0, 0, F + 1.9), 340, "ffcf98", 5); h.light("point", (1.9, 0, F + H - .25), 260, "ffcf98", 4)
    h.point("door", -1.75, 0, F, 180); h.point("chair", .1, 0, F + .69, 0); h.point("deck", 1.95, 0, F, 0); h.point("ramp", -4.7, 0, 0, 0)
    V = [("front", (8.4, -5.6, 1.7), (0, 0, 2.6), 27), ("left", (5.4, 7.6, 4.8), (0, 0, 2.3), 28), ("back", (-9.0, -4.2, 2.6), (0, 0, 2.2), 28), ("close", (4.4, -1.4, 2.7), (0, .1, 2.8), 20)]
    h.finish(views=V, person=[(1.95, .7, F), (4.0, -2.4)])


def beach_toilets():
    h = Home("beach_toilets"); W, AQ, T, TL, D = "Stucco_Flamingo", "Stucco_Aqua", "Stucco_White", "Tile_Pool", "Metal_Dark"; h.alias.update(Trim_White=T, Metal_White=T, Metal_Grey="Metal_Brushed", Trim_Chrome="Metal_Brushed", Trim_Aluminium="Metal_Brushed", Wood_Dark=D, Lamp_Warm="Lamp_Cool"); F, Z = .10, 3.05
    h.prism(rounded_rect(-2.45, 2.75, -4.45, 4.45, .5, 8), 0, F, "Terrazzo_White", bevel=.015)
    # body with rounded ends: walls as a bent outline, three bands, eyebrow roof
    h.stack.append(Matrix.Translation((-.45, 0, 0))); X, Y, r = 1.55, 3.55, 1.0; P = rounded_rect(-X, X, -Y, Y, r, 12)
    doors = [(-2.35, -1.45), (1.45, 2.35)]
    def ringwall(P, z0, z1, m, out=0.0):
        n = len(P); h.add([(p[0], p[1], z0) for p in P] + [(p[0], p[1], z1) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n) if not (abs(P[i][0] - X) < 1e-4 and abs(P[(i + 1) % n][0] - X) < 1e-4)], m, smooth=True)
    ringwall(P, F, Z, W); h.wall((X, -Y + r), (X, Y - r), F, Z, .25, W, [(Y - r + a, Y - r + b, .0, 2.25, "hole") for a, b in doors]); h.wall((X - .0, Y - r), (X, Y - r), 0, 0, 0, W) if False else None
    # inside of the two rooms: small tiled entrance halls that end at a wall
    for (a, b), s, icon in zip(doors, (-1, 1), ("wc_w", "wc_m")):
        c = (a + b) / 2; y0, y1 = c - .95, c + .95; x0, x1 = .05, X - .25; z = 2.98; h.quad((x0, y0, F), (x0, y1, F), (x0, y1, z), (x0, y0, z), TL); h.quad((x1, y0, F), (x0, y0, F), (x0, y0, z), (x1, y0, z), TL) if False else h.quad((x0, y0, F), (x0, y0, z), (x1, y0, z), (x1, y0, F), TL); h.quad((x1, y1, F), (x1, y1, z), (x0, y1, z), (x0, y1, F), TL); h.quad((x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z), T); h.quad((x0, y0, F + .003), (x1, y0, F + .003), (x1, y1, F + .003), (x0, y1, F + .003), "Terrazzo_White")
        h.quad((x1, b, F), (x1, y1, F), (x1, y1, z), (x1, b, z), T)[0] if False else None; [h.add([(x1, p, F), (x1, q, F), (x1, q, z), (x1, p, z)], [(3, 2, 1, 0)], T) for p, q in ((y0, a), (b, y1))]
        h.box((.55, 1.5, .12), (x0 + .28, c, F + .85), T, bevel=.03); [h.lathe([(0, .87), (.17, .89), (.20, .93), (.21, .925)], (x0 + .30, c + q, F), "Metal_Brushed", 18) or h.tube([(x0 + .08, c + q, F + .92), (x0 + .08, c + q, F + 1.08), (x0 + .22, c + q, F + 1.08), (x0 + .22, c + q, F + 1.03)], .012, "Metal_Brushed", 7) for q in (-.36, .36)]; h.box((.02, 1.5, .85), (x0 + .02, c, F + 1.62), "Metal_Brushed", bevel=.008); h.box((.05, 1.2, .06), (x0 + .04, c, F + 2.15), "Lamp_Cool")
        with h.on((X, a - .16), (X, b + .16), F): L = b - a + .32; [h.box((.16, .10, 2.33), (u, -.02, 1.165), T, bevel=.02) for u in (.08, L - .08)]; h.box((L, .10, .16), (L / 2, -.02, 2.33), T, bevel=.02)
        h.poster(icon, .34, (X + .02, a - .48 if s < 0 else b + .48, F + 1.72), 0, D); h.box((.35, 1.35, .10), (X + .22, c, F + 2.62), AQ, bevel=.03); h.box((.02, 1.2, .025), (X + .40, c, F + 2.62), "Neon_Cyan"); h.light("point", (.8, c, 2.4), 420, "e8f4ff", 4)
    # centre pylon with fins, letters and neon, drinking fountain with tiles
    XP = X + .72; h.prism(rounded_rect(X - .5, XP, -.82, .82, .22, 6), F, 4.05, T, bevel=.03); [h.box((.12, .10, 3.55), (X + .46, y, F + 2.15), AQ, bevel=.02) for y in (-.52, 0, .52)] if False else [h.box((.10, .07, 3.75), (XP + .02, y, 2.10), AQ, bevel=.02) for y in (-.6, -.4, .4, .6)]
    h.tube([(XP + .04, -.70, F + .2), (XP + .04, -.70, 3.98), (XP + .04, .70, 3.98), (XP + .04, .70, F + .2)], .014, "Neon_Cyan", 6); [h.text(c, .30, (XP + .005, 0, 3.55 - i * .41), W, .05) for i, c in enumerate("PLAYA")]; h.quad((XP + .004, -.34, F + .02), (XP + .004, .34, F + .02), (XP + .004, .34, F + 1.45), (XP + .004, -.34, F + 1.45), TL)
    h.lathe([(.10, 0), (.08, .55), (.20, .74), (.24, .80), (.24, .86), (.18, .84), (0, .80)], (XP + .27, 0, F), T, 18); h.tube([(XP + .15, 0, F + .84), (XP + .15, 0, F + .98), (XP + .21, 0, F + 1.0)], .012, "Metal_Brushed", 7); h.cyl(.03, .03, (XP + .27, -.25, F + .74), "Metal_Brushed", 10, axis="y")
    # bands, eyebrow, roof edge, portholes, glass blocks, planter
    out = lambda o: [(p[0], p[1]) for p in rounded_rect(-X - o, X + o, -Y - o, Y + o, r + o, 12)]
    i0 = next(i for i in range(len(P)) if abs(P[i][0] - X) < 1e-6 and abs(P[i][1] - (Y - r)) < 1e-6); PR = P[i0:] + P[:i0]; h.band([(X, doors[1][1] + .16)] + PR + [(X, doors[0][0] - .16)], F, .28, AQ, .03, closed=False); h.band([(X, doors[0][1] + .16), (X, doors[1][0] - .16)], F, .28, AQ, .03, closed=False)
    for z, q, o, m in ((2.62, .06, .03, T), (2.76, .06, .03, T), (2.90, .06, .03, T)): h.band(P, z, q, m, o)
    h.prism(out(.55), Z - .02, Z + .12, T, bevel=.03, bottom=True); h.prism(out(.42), Z + .12, Z + .20, AQ, bevel=.02); h.prism(out(.0), Z + .20, Z + .55, W, top="Roof_Gravel"); h.band(P, Z + .50, .09, T, .05); h.tube([(p[0], p[1], Z + .05) for p in out(.56)], .016, "Neon_Pink", 6, closed=True)
    h.box((.45, .45, .32), (-.6, 2.0, Z + .74), "Metal_Brushed", bevel=.02); h.pipevent(-.7, -1.6, Z + .5, .5, .05, "Metal_Brushed"); h.pipevent(-.4, -2.4, Z + .5, .4, .05, "Metal_Brushed"); h.box((1.0, 1.0, .10), (.2, .0, Z + .60), T, bevel=.02); h.box((.86, .86, .04), (.2, 0, Z + .67), "Metal_Brushed")
    for a, b in (((-X, Y - r), (-X, -Y + r)),):
        with h.on(a, b, 0):
            L = 2 * (Y - r)
            for u in (.55, 1.35, L - 1.35, L - .55): (h.cyl(.30, .06, (u, -.02, 2.05), T, 24, axis="y"), h.cyl(.235, .07, (u, -.022, 2.05), "Glass_Window", 24, axis="y"), h.box((.47, .02, .03), (u, -.065, 2.05), T), h.box((.03, .02, .47), (u, -.065, 2.05), T))
            with h.at((L / 2 - .45, -.07, F)): h.flush(AQ, T, vent=True)(.9, 2.05, .02); h.poster("rules", .5, (3.35, -.03, 1.35), -90, D) if False else None
            h.meter(L - .25, 1.2, 2.5); h.tube([(.15, -.05, .1), (.15, -.05, 2.6)], .04, T, 8)
    # outdoor showers on both round ends: tiled wall piece, four heads, benches, drain, hooks
    for s in (-1, 1):
        y = s * (Y + .02)
        with h.on((-.62, -Y), (.62, -Y), F) if s < 0 else h.on((.62, Y), (-.62, Y), F):
            h.box((1.5, .16, 2.35), (.62, .02, 1.175), T, bevel=.04); h.quad((-.02, -.064, .02), (1.26, -.064, .02), (1.26, -.064, 2.20), (-.02, -.064, 2.20), TL)
            for u in (.28, .96): h.tube([(u, -.07, 1.05), (u, -.10, 1.05), (u, -.10, 2.10), (u, -.30, 2.16), (u, -.38, 2.08)], .014, "Metal_Brushed", 7); h.lathe([(0, -.02), (.075, -.015), (.08, .0), (.03, .04), (.015, .07)], (u, -.385, 2.03), "Metal_Brushed", 16); h.cyl(.035, .05, (u, -.10, 1.10), "Metal_Brushed", 14, axis="y")
            h.tube([(.62, -.07, .45), (.62, -.16, .48), (.62, -.20, .42)], .013, "Metal_Brushed", 7); [h.tube([(u, -.07, 1.62), (u, -.12, 1.60), (u, -.13, 1.65)], .008, "Metal_Brushed", 5) for u in (.52, .62, .72)]; h.box((.24, .24, .008), (.62, -.55, .004), D); h.lantern(.62, 2.52, .8, D, kind="globe", y0=-.03, real=260)
        h.point("shower_%d" % (1 if s < 0 else 2), 0, s * (Y + .55), F, -90 * s)
    h.poster("rules", .62, (X + .015, 2.72 - .0 - 1.0, 0), 0) if False else None; h.poster("beach", .66, (X + .02, .0 - 1.13 + .0, F + 1.45), 0, D) if False else None
    for s in (-1, 1): h.prism(rounded_rect(1.72, 2.30, s * 3.2 - .55, s * 3.2 + .55, .22, 6), F, F + .42, T, bevel=.02); h.prism(rounded_rect(1.80, 2.22, s * 3.2 - .47, s * 3.2 + .47, .16, 6), F + .425, F + .43, "Leaf_Green"); h.leaves([(2.0, s * 3.2 + q, F + .60) for q in (-.3, 0, .3)], 460, .085, .28, ("Leaf_Green", "Leaf_Green"), (), 0, long=1.6)
    h.point("door", X + .45, -1.9, F, 0); h.point("door_2", X + .45, 1.9, F, 0); h.point("fountain", XP + .8, 0, 0, 180); h.stack.pop()
    V = [("front", (9.5, -6.0, 1.8), (0, 0, 1.9), 26), ("left", (6.5, 8.0, 5.0), (0, 0, 1.5), 28), ("close", (4.4, -3.6, 1.7), (1.2, -.9, 1.8), 20), ("back", (-8.5, -6.5, 4.2), (0, 0, 1.5), 28)]
    h.finish(views=V, person=[(2.9, 1.5), (.0, -4.3)])
