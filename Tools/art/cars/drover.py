"""Cragmor Drover: crew cab pickup with an open bed."""
from carkit import *
from coach import *
import interior as I, rims
from common import *

J, H, M, NA, D = 7, 5, 6, 3, 0
WB = (1.72, -1.58); WR = .398
PAINTS = dict(drover={"Car_Paint": "2c4a6e"})


def sculpt(V): return flare(V, [(WB[0], WR), (WB[1], WR)], .47, .020, .13, .75, .25)


def body():
    center = [(2.46, .360), (2.58, .372), (2.635, .44), (2.662, .55), (2.665, .70), (2.655, .85), (2.625, 1.00), (2.53, 1.115),
              (2.24, 1.165), (1.95, 1.188), (1.66, 1.203), (1.42, 1.213), (1.24, 1.220),
              (.98, 1.400), (.71, 1.580), (.44, 1.735),
              (.20, 1.812), (-.08, 1.840), (-.36, 1.846), (-.62, 1.838), (-.86, 1.815), (-1.04, 1.765),
              (-1.125, 1.62), (-1.150, 1.42), (-1.160, 1.24),
              (-1.165, 1.11), (-1.165, 1.01), (-1.165, .80), (-1.165, .62), (-1.165, .47), (-1.165, .385), (-1.15, .36)]
    X = [2.615, 2.47, 2.16, 1.72, 1.34, 1.06, .70, .32, -.08, -.50, -.98, -1.150]; W = [.70, .885, .945, .955, .950, .945, .942, .942, .942, .942, .935, .80]
    ins = {0: kn(c0=.18, c2=.11, c10=.11, c11=.14), 1: kn(c0=.06, c2=.028, c10=.028, c11=.03), 2: kn(c0=.02, c2=.012, c11=.01), 3: kn(c0=0, c3=0, c11=0), 4: kn(c0=0, c3=.010, c7=.016, c11=0), 5: kn(c0=.0, c3=0, c11=0), 6: kn(c0=.018, c3=.016, c11=.010)}
    zx = lambda *v: pchip([2.65, 1.72, .3, -.5, -1.15], v)
    Z = {0: zx(.36, .36, .36, .36, .36), 1: zx(.372, .378, .385, .385, .385), 2: zx(.44, .46, .47, .47, .47), 3: zx(.55, .60, .615, .62, .62), 4: zx(.70, .77, .79, .80, .80), 5: zx(.85, .97, 1.005, 1.01, 1.01), 6: zx(1.00, 1.055, 1.09, 1.10, 1.10)}
    top = [(2.50, .71, 1.105), (2.34, .835, 1.135), (2.06, .875, 1.155), (1.70, .888, 1.168), (1.36, .890, 1.175), (1.06, .890, 1.180), (.70, .893, 1.185), (.32, .896, 1.188), (-.08, .896, 1.191), (-.50, .894, 1.195), (-.96, .885, 1.200), (-1.135, .77, 1.200)]
    pa = [(.80, .838, 1.375), (.53, .778, 1.565)]; rail = [(.26, .712, 1.708), (.04, .700, 1.748), (-.20, .697, 1.762), (-.44, .697, 1.760), (-.66, .697, 1.749), (-.88, .692, 1.725), (-1.03, .63, 1.685)]; pc = [(-1.125, .745, 1.36), (-1.095, .71, 1.53)]
    b = body_from(J, H, M, NA, D, center, X, W, ins, Z, top, pa, rail, pc, {}, .010, crown=3.0, n0=(1, .15), n1=(-1, .10))
    b.set_crease(b.row(5, 0, 11), .5); b.set_crease(b.row(1, 0, 11), .5); b.set_crease(b.row(J, 0, H), .55); b.set_crease(b.row(J, H, 11), .3); b.set_crease(b.trow(J), .55); b.set_crease(b.row(3, 0, 11), .2); b.set_crease(b.eline(J + H, J + H + 2 * NA + M), .25); return b


BX0, BX1, BZ = -1.215, -2.72, .72


def bed():
    """Outer sheet of the load bed: both sides and the rounded rear posts, top rail turned in. Built as a strip like the car side."""
    X = A([BX0, BX0 - .03, -1.60, -2.05, -2.45, -2.64, BX1]); W = A([.935, .936, .945, .944, .936, .895, .745]); T = unit(np.gradient(np.stack([X, W], 1), axis=0)); N = np.stack([-T[:, 1], T[:, 0]], 1); N[N[:, 1] < 0] *= -1; N[0] = (0, 1); N[1] = (0, 1); N[-1] = unit(A([-1, .10])); rows = [(.11, .36), (.028, .385), (.012, .47), (0, .62), (.010, .80), (0, 1.015), (.020, 1.11), (.030, 1.178), (.045, 1.196), (.105, 1.196), (.118, 1.180), (.118, 1.10)]; V, F = [], []; n = len(X)
    for i, z in rows:
        for c in range(n): p = (X[c] - N[c][0] * i, W[c] - N[c][1] * i); V.append((p[0], p[1], z))
    F = [(j * n + c, j * n + c + 1, (j + 1) * n + c + 1, (j + 1) * n + c) for j in range(len(rows) - 1) for c in range(n - 1)]; cr = {}
    for j, w in ((1, .5), (3, .2), (5, .5), (7, .5), (9, .5)): cr.update({(j * n + c, j * n + c + 1): w for c in range(n - 1)})
    k = adapt(V, F, cr, 4, (.8, .0007), sculpt); m = k.normals(); i = int(np.argmax(k.centers()[:, 1]))
    if m[i][1] < 0: k = k.flipped()
    R = Skin(k.V * A([1, -1, 1]), [f[::-1] for f in k.F], k.N * A([1, -1, 1])); q = len(k.V); return Skin(np.vstack([k.V, R.V]), k.F + [tuple(i + q for i in f) for f in R.F], np.vstack([k.N, R.N]))


B_TOP, B_LOW = (-.175, 1.728), (-.160, .430)


def build(id="drover"):
    c = Car(id, body(), sculpt, tol=(1.0, .0008), extra=[bed()]); FL, RLV = yawed(34), yawed(146); tup = lambda q: [tuple(p) for p in q]
    for x in WB: arch(c, x, WR, .462, liner_y=.50 if x > 0 else .58, sq=2.35, lip=.007, low=.375)
    for x in WB:
        f = lambda a, r: ((abs(math.cos(a))**2.35 + abs(math.sin(a))**2.35)**(-1 / 2.35) * r); P2 = A([(x + f(a, .480) * math.cos(a), WR + f(a, .480) * math.sin(a)) for a in np.linspace(rad(-3), rad(183), 60)]); P2 = P2[P2[:, 1] > .40]; P, N = c.on(P2, LEFT); c.add("Body", border(P, N, [(-.024, .004, -90), (-.024, -.004, -90), (-.018, -.012, -40), (.0, -.020, -8), (.020, -.022, 30), (.026, -.016, 80), (.024, .02, 100)], "Car_Plastic", open_path=True))
    # ---- bonnet with a raised middle
    f = [(2.485, 0), (2.475, .35), (2.42, .620)]; r = [(1.300, 0), (1.290, .40), (1.235, .72)]; hood = symloop(f, [f[-1], (2.10, .715), (1.60, .738), r[-1]], r, (.06, .02)); t, done = lid(c, hood, TOP, "Hood", (1.27, 0, 1.22)); bul = loop([[(1.42, .345), (2.38, .30)], [(2.38, .30), (2.36, .52)], [(2.36, .52), (1.42, .60)], [(1.42, .60), (1.42, .345)]], .05); t.cut(bul, TOP); g = t.rim(on_poly(bul, TOP), [(0, 0, 0), (.006, .002, 25), (.018, .010, 25), (.024, .012, 0)], "Car_Paint"); g += c.patch(offset(bul, -.0235), TOP, -.012).geo("Car_Paint"); c.add("Hood", g); done()
    # ---- doors
    dt = [(.985, 1.200), (.800, 1.335), (.550, 1.508), (.330, 1.632), (.215, 1.684), (.030, 1.717), B_TOP]; dl = [(.900, 1.225), (.785, 1.306), (.535, 1.480), (.300, 1.612)]
    df = loop([[(1.120, .430), (1.140, .80), (1.115, 1.08)], [(1.115, 1.08), dt[0]], dt[:4], [dt[3], dt[4], dt[5], B_TOP], [B_TOP, (-.168, 1.20), B_LOW], [B_LOW, (1.120, .430)]], [.03, .05, 0, 0, .012, .012])
    dr = loop([[B_TOP, (-.45, 1.730), (-.70, 1.716), (-.875, 1.688)], [(-.875, 1.688), (-.945, 1.64), (-1.005, 1.22)], [(-1.005, 1.22), (-1.015, .90), (-.985, .430)], [(-.985, .430), B_LOW], [B_LOW, (-.168, 1.20), B_TOP]], [.012, .05, 0, .04, .012])
    dlo = loop([dl, [dl[-1], (.180, 1.662), (.0, 1.688)], [(.0, 1.688), (-.45, 1.700), (-.70, 1.686), (-.835, 1.662)], [(-.835, 1.662), (-.895, 1.60), (-.945, 1.235)], [(-.945, 1.235), dl[0]]], [.03, 0, 0, .04, .04]); g = offset(dlo, -.012); wf = soften(clip_half(clip_half(g, (.735, 1), (-1, -.10)), (-.112, 1), (1, 0)), .02); wr = soften(clip_half(g, (-.228, 1), (-1, 0)), .025)
    door(c, df, dlo, [wf], "Door_FL", (1.10, .88, .85), belt=(1.16, 1.22), beside=dr, depth=.09); door(c, dr, dlo, [wr], "Door_RL", (-.18, .88, .85), belt=(1.16, 1.22), depth=.09)
    for part, x in (("Door_FL", -.030), ("Door_RL", -.845)): handle(c, part, x, 1.085, .17)
    side_mirror(c, "Door_FL", (.815, 1.120, 1.300), size=(.13, .22, .24), base=(.80, 1.215), mat="Car_Paint", low="Car_Plastic")
    # ---- glass
    wind = symloop([(1.185, 0), (1.175, .30), (1.13, .56), (1.075, .770)], [(1.075, .770), (.80, .738), (.55, .690), (.360, .635)], [(.500, 0), (.490, .25), (.450, .47), (.360, .635)], (.05, .05)); pane(c, wind, TOP, inner=clip_half(offset(wind, -.028), (1.125, 0), (-1, 0))); scuttle(c, [(1.325, 0), (1.315, .40), (1.250, .735)], [(1.20, 0), (1.19, .30), (1.145, .56), (1.095, .745)]); wipers(c, TOP, [((1.235, .56), (1.150, .56), (1.165, -.07)), ((1.250, -.06), (1.160, -.12), (1.100, -.70))])
    bw = symloop([(0, 1.255), (.62, 1.255)], [(.62, 1.255), (.56, 1.655)], [(0, 1.672), (.56, 1.655)], .05, axis=0); pane(c, bw, REAR, frit=.03)
    # ---- face
    gr = symloop([(0, .735), (.500, .740)], [(.500, .740), (.555, .985)], [(0, 1.005), (.555, .985)], .035, axis=0); c.grille(gr, FRONT, .06, "Car_Chrome", .030, .012); c.slats(gr, FRONT, [[(-.6, z), (.6, z)] for z in (.790, .945)], [(-.026, -.008), (.026, -.004), (.026, .008), (-.026, .012)], "Car_Trim", .016); c.mesh_grille(gr, FRONT, .036, .0028, .032, ratio=.8); c.slats(gr, FRONT, [[(-.6, .868), (.6, .868)]], [(-.034, -.002), (.034, -.002), (.034, .012), (-.034, .014)], "Car_Trim", .010); c.addw("Body", c.text("CRAGMOR", .060, None, None, "Car_Chrome", .006, P=tuple(c.on([(0, .868)], FRONT)[0][0] + A([.006, 0, 0])), N=(1, 0, .06), space=1.55, bold=.0015))
    lp = tup(c.mix(FL, [("f", .600, .800), ("f", .80, .805), ("s", 2.36, .820), ("s", 2.30, .985), ("s", 2.40, 1.000), ("f", .80, .985), ("f", .615, .965)])); lamp = loop([lp[:3], [lp[2], lp[3]], lp[3:7], [lp[6], lp[0]]], [.022, .022, .022, .022]); L = c.lamp(lamp, FL, .09, squeeze=.88)
    for (y, z), r_ in (((.675, .872), .036), ((.785, .880), .034)): q = c.mix(FL, [("f", y, z)])[0]; p = L.projector(q[0], q[1], r_, .050, axis=(1, .08, -.02)); c.data["head_lights"].append([*A(p).round(3)])
    ga = tup(c.mix(FL, [("f", .625, .950), ("f", .80, .970), ("s", 2.40, .984), ("s", 2.325, .970), ("s", 2.365, .845)])); L.guide(resample(A(ga), .02), "Car_LightHead", .011, .008, .012); ga = tup(c.mix(FL, [("f", .625, .816), ("f", .80, .820), ("s", 2.42, .830)])); L.guide(resample(crom(ga, 6), .02), "Car_LightTurnL", .009, .008, .012); c.data["turn_lights"].append([2.45, .84, .82, "left"])
    X = resample(crom((lambda P: P + [(x, -y, z) for x, y, z in P[-2::-1]])([(2.215, .960, .545), (2.40, .925, .545), (2.56, .800, .545), (2.665, .56, .545), (2.695, 0, .545)]), 8), .06)[::-1]; sc = [.84 + .16 * min(1, (1.0 - abs(p[1])) / .12) for p in X]; c.addw("Body", sweep(X, [(-.10, -.085), (.025, -.085), (.045, -.055), (.050, .050), (.030, .085), (-.10, .090)], "Car_Chrome", up=(0, 0, 1), angle=30, scale=sc)); c.addw("Body", sweep(X[2:-2] + A([0, 0, -.115]), [(-.08, -.060), (.005, -.045), (.022, .030), (-.08, .030)], "Car_Plastic", up=(0, 0, 1), angle=30))
    M_ = I.basis((2.757, 0, .548), (1, 0, 0)); c.addw("Body", I.panel2(I.rbox2(.321, .168, .014), M_ @ Matrix.Translation((0, 0, -.001)), "Car_Plastic", .012, .002), I.panel2(I.rbox2(.305, .152, .010), M_ @ Matrix.Translation((0, 0, .0006)), "Car_Plate", .001, .0005, uv=(.5, 0, 1, .25))); c.data["plate"] = [[2.745, 0, .548, "front"]]
    q = A([2.694, .640, .548]); M_ = I.basis(q, (1, .30, 0)); c.add("Body", I.panel2(I.rbox2(.17, .085, .02), M_ @ Matrix.Translation((0, 0, .008)), "Car_Trim", .05, .004), lathe([(0, .012), (.022, .010), (.030, .002)], "Car_LightHead", 24, "z").moved(M=M_ @ Matrix.Translation((0, 0, .009))), lathe([(.030, .001), (.034, .008), (.038, .001)], "Car_Chrome", 24, "z").moved(M=M_ @ Matrix.Translation((0, 0, .008))))
    # ---- load bed: floor, inner walls, front wall, tail gate, lamps, step bumper
    bx = lambda y: BX0 - .01; g = Geo(); ribs = []; 
    for i in range(23): x = BX0 - .04 - i * (abs(BX1 - BX0) - .10) / 22; ribs.append((x, .72 + (.012 if i % 2 else 0)))
    P = A([[(x + s * .012, y, z) for y in np.linspace(0, .80, 3)] for x, z in ribs for s in (1, -1)]); fl = grid(P, "Car_Plastic", 30); f = fl.F[0]; V = fl.V[0]; fl = fl if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] > 0 else grid(P, "Car_Plastic", 30, flip=True); c.add("Body", fl)
    xs = np.linspace(BX0 - .005, BX1 + .06, 12); wall = A([[(x, .812, z) for z in (.72, .74, .95, 1.17)] for x in xs]); wl = grid(wall, "Car_Plastic", 30); f = wl.F[0]; V = wl.V[0]; wl = wl if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[1] < 0 else grid(wall, "Car_Plastic", 30, flip=True); c.add("Body", wl); c.add("Body", box((.92, .30, .26), (WB[1], .72, .83), "Car_Plastic", .05, 3))
    c.addw("Body", box((.030, 1.66, .47), (BX0 - .012, 0, .955), "Car_Paint", .006, 1)); c.add("Body", box((.030, .125, .80), (BX0 - .004, .868, .79), "Car_Paint", .004, 1)); c.addw("Body", box((.05, 1.70, .035), (BX0 - .012, 0, 1.190), "Car_Plastic", .010, 2)); c.add("Body", tube([(BX0 - .06, .868, 1.206), (BX1 + .12, .868, 1.206)], .012, "Car_Plastic", 8)); X2 = A([(x, .872, 1.199) for x in np.linspace(BX0 - .02, BX1 + .14, 5)]); c.add("Body", sweep(X2, [(-.048, -.004), (.048, -.004), (.044, .008), (-.044, .008)], "Car_Plastic", up=(0, 0, 1)))
    c.addw("Body", tube(crom([(BX0 - .10, -.80, 1.20), (BX0 - .11, -.77, 1.55), (BX0 - .115, -.66, 1.72), (BX0 - .115, 0, 1.745), (BX0 - .115, .66, 1.72), (BX0 - .11, .77, 1.55), (BX0 - .10, .80, 1.20)], 6), .030, "Car_Trim", 12)); c.add("Body", tube([(BX0 - .112, .74, 1.60), (BX0 - .55, .800, 1.21)], .024, "Car_Trim", 10)); c.addw("Body", tube([(BX0 - .108, -.775, 1.40), (BX0 - .108, .775, 1.40)], .018, "Car_Trim", 10)); [c.addw("Body", lathe([(0, .055), (.030, .050), (.055, .030), (.062, .0), (.055, -.030), (0, -.045)], "Car_Trim", 24, "x").moved((BX0 - .085, y, 1.795)), lathe([(0, .058), (.045, .042)], "Car_LightHead", 20, "x").moved((BX0 - .083, y, 1.795))) for y in (-.45, -.15, .15, .45)]
    gate = symloop([(0, .700), (.735, .700)], [(.735, .700), (.735, 1.185)], [(0, 1.190), (.735, 1.185)], .018, axis=0); GP = lambda P, z=0: Skin(np.c_[np.full(len(P), BX1 - .012 - z), P], [tuple(range(len(P)))[::-1]], np.tile(A([-1., 0, 0]), (len(P), 1))); hold = Skin(np.zeros((0, 3)), [], np.zeros((0, 3)))
    sheet = I.panel2(gate, I.basis((BX1 - .016, 0, 0), (-1, 0, 0)), "Car_Paint", .055, .005); c.addw("Trunk", sheet, box((.004, 1.40, .44), (BX1 + .042, 0, .945), "Car_Plastic", 0)); emb = symloop([(0, .845), (.60, .845)], [(.60, .845), (.60, 1.055)], [(0, 1.055), (.60, 1.055)], .03, axis=0); c.addw("Trunk", I.panel2(emb, I.basis((BX1 - .022, 0, 0), (-1, 0, 0)), "Car_Paint", .010, .005)); c.addw("Trunk", c.text("DROVER", .125, None, None, "Car_Trim", .006, P=(BX1 - .0225, 0, .950), N=(-1, 0, 0), space=1.55, bold=.003)); c.addw("Trunk", box((.030, .20, .050), (BX1 - .018, 0, 1.125), "Car_Trim", .008, 2)); c.addw("Trunk", box((.06, 1.47, .020), (BX1 + .010, 0, 1.196), "Car_Plastic", .008, 2)); c.pivot["Trunk"] = (BX1 + .02, 0, .705)
    tl = tup(c.mix(RLV, [("r", .770, .780), ("r", .86, .780), ("s", -2.585, .780), ("s", -2.585, 1.150), ("r", .86, 1.150), ("r", .770, 1.150)])); tl = poly([tl[0], tl[2], tl[3], tl[5]], .018); L = c.lamp(tl, RLV, .05, lens="Car_LensRed", squeeze=.95); o = offset(tl, -.012); lo_, hi_ = o.min(0), o.max(0)
    for (a, b_), m_ in (((.02, .18), "Car_LightReverse"), ((.22, .40), "Car_LightTurnL"), ((.45, .97), "Car_LightBrake")): z0, z1 = lo_[1] + (hi_[1] - lo_[1]) * a, lo_[1] + (hi_[1] - lo_[1]) * b_; L.plate(poly([(lo_[0] + .024, z0), (hi_[0] - .024, z0), (hi_[0] - .024, z1), (lo_[0] + .024, z1)], .008), m_, .022)
    L.guide(resample(offset(tl, -.014), .025, True), "Car_LightTail", .010, .008, .010, closed=True); c.data["tail_lights"].append([-2.69, .82, 1.04]); c.data["turn_lights"].append([-2.69, .84, .89, "left"]); c.data["reverse_lights"].append([-2.69, .82, .80])
    X = resample(crom((lambda P: P + [(x, -y, z) for x, y, z in P[-2::-1]])([(-2.40, .955, .565), (-2.60, .925, .565), (-2.745, .800, .565), (-2.795, .55, .565), (-2.80, 0, .565)]), 8), .06); c.addw("Body", sweep(X, [(-.09, -.080), (.025, -.080), (.045, -.050), (.048, .045), (.030, .070), (-.09, .075)], "Car_Chrome", up=(0, 0, 1), angle=30, scale=[.84 + .16 * min(1, (1.0 - abs(p[1])) / .12) for p in X])); c.addw("Body", box((.09, 1.0, .012), (-2.790, 0, .640), "Car_Rubber", .003, 1)); M_ = I.basis((-2.858, 0, .568), (-1, 0, 0)); c.addw("Body", I.panel2(I.rbox2(.321, .168, .014), M_ @ Matrix.Translation((0, 0, -.001)), "Car_Plastic", .012, .002), I.panel2(I.rbox2(.305, .152, .010), M_ @ Matrix.Translation((0, 0, .0006)), "Car_Plate", .001, .0005, uv=(.5, 0, 1, .25))); c.data["plate"].append([-2.85, 0, .568, "rear"]); c.addw("Body", box((.16, .08, .07), (-2.78, 0, .44), "Car_Plastic", .008, 1))
    # ---- sills, steps, mouldings
    sill = loop([[(1.225, .355), (-1.045, .355)], [(-1.045, .355), (-1.045, .412)], [(-1.045, .412), (1.225, .412)], [(1.225, .412), (1.225, .355)]], .004); c.sk.cut(sill, LEFT, facing=-.3); c.add("Body", c.patch(offset(sill, .004), LEFT, .003, facing=-.3).geo("Car_Plastic")); c.add("Body", tube(crom([(1.10, .90, .345), (.96, 1.000, .340), (.0, 1.010, .340), (-.84, 1.000, .340), (-.98, .90, .345)], 6), .036, "Car_Chrome", 12)); [c.add("Body", box((.36, .075, .010), (x, 1.004, .378), "Car_Rubber", .003, 1)) for x in (.48, -.56)]; [c.add("Body", tube([(x, .60, .38), (x, .98, .340)], .02, "Car_Plastic", 8)) for x in (.95, 0, -.80)]
    for part, a, b_ in (("Door_FL", 1.05, -.12), ("Door_RL", -.215, -.955)): P, N = c.on([(x, .705) for x in np.linspace(a, b_, 12)], LEFT); c.add(part, border(P, N, [(-.022, .002, -90), (-.020, -.007, -60), (0, -.010, 0), (.020, -.007, 60), (.022, .002, 90)], "Car_Plastic", open_path=True))
    ff = poly([(-1.33 + .0, .93), (-1.33 - .15, .93), (-1.48, 1.07), (-1.33, 1.07)], .02) if False else None
    # ---- inside
    c.skirt = (.500, 2.10, -9); k = c.sk.centers()[:, 0] > BX0 + .012; bedskin = c.sk.take(~k); c.sk = c.sk.take(k); c.add("Body", bedskin.geo("Car_Paint"), bedskin.where(lambda q: q[:, 2] < 1.15).offset(-.02).flipped().geo("Car_Plastic")); inner_shell(c, belt=1.20, low_x=(-1.3, 1.25)); kick(c, 1.12, .42, 1.12, .125, .12, .18); X = resample(crom([(-.175, .665, 1.722), (-.168, .800, 1.20), (-.160, .825, .80), (-.160, .82, .44)], 8), .07); c.add("Body", sweep(X, I.rbox2(.10, .045, .010, 2), "Car_Trim", up=(0, 1, 0))); g = lambda *q: c.addw("Interior", *q); h = lambda *q: c.add("Interior", *q)
    g(I.dash(x=.850, z=1.095, width=1.62, yd=.40, back=1.19, zb=1.195, drop=.34)); g(I.column((.640, .40, 1.110), 27)); g(I.console(.88, -.12, .80, .44, .24)); g(I.floorpan(1.28, -1.06, .85, .425, .10, (.98, 1.26, .92), (-.30, .05))); g(I.pedals(1.00, .40, .55)); h(I.seat("road", 20, .54, height=.62, base=.22).moved((.14, .40, .705))); g(I.bench(1.36, 14, height=.56).moved((-.70, 0, .735)))
    h(I.belt([(-.20, .720, 1.42), (-.12, .64, 1.33), (-.02, .54, 1.12), (.10, .28, .83)])); g(I.mirror_inside((.56, 0, 1.600))); h(I.visor(.17, .35, 1.715, -8)); g(box((.03, 1.52, .72), (-1.075, 0, .84), "Car_Interior", 0)); bay(c, 2.46, 1.34, 1.36, .64, 1.10, "CRAGMOR V6")
    I.door_card(c, "Door_FL", 1.00, -.11, 1.195, .46, .09); I.door_card(c, "Door_RL", -.23, -.94, 1.195, .46, .09, speaker=False, handle_x=-.34)
    underbody(c, 2.40, -2.62, .84, z=.352, zr=.42, wb=WB, exhaust=((-.66, .42),), r=.036, notch=.50, well=.50, tip="Car_Chrome", tip_out=-.02); [c.add("Body", box((5.0, .08, .13), (-.10, .46, .42), "Car_Plastic", .01, 1)) for _ in (0,)]
    wheels = [(WB[0], .820, WR, 1), (WB[0], -.820, WR, 1), (WB[1], .820, WR, 0), (WB[1], -.820, WR, 0)]; w, cal = rims.drover(); steer = ((.640, .40, 1.110), 27); seats = [(.14, .40, .705), (.14, -.40, .705), (-.70, .40, .735), (-.70, -.40, .735)]; parts = c.finish(); parts["SteeringWheel"] = I.steering_wheel(.190).moved(M=I.wheel_matrix((0, 0, 0), 0))
    return c, parts, w, cal, wheels, seats, steer, dict(W=.265, R=WR, extra=dict(belt=1.19, hood_cam=dict(p=[.90, 0, 1.46]), driver_cam=dict(p=[.06, -.40, 1.41]), trunk=dict(rot="pitch", open_deg=90, note="tail gate folds down, hinge at its lower edge")))


VIEWS = dict(f34=dict(p=(6.5, 4.3, 1.75), t=(.1, .1, .85), lens=47), r34=dict(p=(-6.5, 4.3, 2.0), t=(-.2, .1, .85), lens=47), side=dict(p=(0, 30, .95), t=(0, 0, .95), ortho=6.1), front=dict(p=(30, 0, .95), t=(0, 0, .95), ortho=3.6), rear=dict(p=(-30, 0, .95), t=(0, 0, .95), ortho=3.6), inside=dict(p=(-.36, .02, 1.42), t=(.9, .06, 1.12), lens=17), seatv=dict(p=(.55, -.05, 1.48), t=(-.7, .10, .95), lens=16), lampf=dict(p=(4.1, 2.0, 1.15), t=(2.5, .50, .82), lens=58), lampr=dict(p=(-4.4, 2.1, 1.6), t=(-2.4, .30, .95), lens=48), mid=dict(p=(.4, 3.9, 1.5), t=(.1, .7, 1.05), lens=48), hi=dict(p=(-4.6, 3.8, 3.6), t=(-.6, 0, .8), lens=42), doors=dict(p=(2.9, 4.9, 1.9), t=(.1, .4, .9), lens=42, open=[("Door_FL", "Z", -62), ("Door_RL", "Z", -58), ("Door_FR", "Z", 62), ("Hood", "Y", -48), ("Trunk", "Y", -90)]))
