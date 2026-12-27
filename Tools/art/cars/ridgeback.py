"""Cragmor Ridgeback: boxy off-road SUV, five seats, spare wheel on the tail gate."""
from carkit import *
from coach import *
import interior as I, rims
from common import *

J, H, M, NA, D = 7, 5, 6, 3, 0
WB = (1.48, -1.37); WR = .405
PAINTS = dict(ridgeback={"Car_Paint": "4d6b57"})


def sculpt(V): return V


def body():
    center = [(2.08, .40), (2.20, .41), (2.265, .47), (2.295, .57), (2.295, .70), (2.29, .83), (2.275, .98), (2.215, 1.085),
              (1.90, 1.128), (1.60, 1.146), (1.30, 1.158), (1.04, 1.165), (.83, 1.170),
              (.65, 1.360), (.465, 1.560), (.27, 1.745),
              (.06, 1.838), (-.36, 1.866), (-.80, 1.876), (-1.24, 1.874), (-1.66, 1.862), (-2.04, 1.835),
              (-2.175, 1.70), (-2.215, 1.45), (-2.235, 1.24),
              (-2.250, 1.09), (-2.258, .96), (-2.262, .84), (-2.268, .72), (-2.27, .60), (-2.24, .49), (-2.10, .43)]
    X = [2.255, 2.12, 1.86, 1.48, 1.12, .76, .30, -.22, -.74, -1.28, -2.00, -2.20]; W = [.70, .885, .925, .930, .930, .928, .928, .928, .928, .926, .915, .72]
    ins = {0: kn(c0=.20, c2=.12, c10=.12, c11=.16), 1: kn(c0=.07, c2=.025, c10=.025, c11=.04), 2: kn(c0=.02, c2=.008, c10=.008, c11=.01), 3: kn(c0=0, c2=0, c11=0), 4: kn(c0=0, c11=0), 5: kn(c0=.0, c2=-.004, c10=-.004, c11=0), 6: kn(c0=.008, c2=.010, c10=.010, c11=0)}
    zx = lambda *v: pchip([2.3, 1.6, 0, -1.6, -2.25], v)
    Z = {0: zx(.40, .40, .40, .40, .43), 1: zx(.41, .41, .41, .42, .48), 2: zx(.47, .47, .47, .48, .60), 3: zx(.57, .60, .62, .64, .72), 4: zx(.70, .76, .79, .81, .84), 5: zx(.83, .98, 1.02, 1.04, .97), 6: zx(.98, 1.035, 1.072, 1.09, 1.095)}
    top = [(2.185, .71, 1.075), (2.04, .855, 1.095), (1.80, .885, 1.110), (1.46, .892, 1.118), (1.12, .892, 1.122), (.76, .892, 1.128), (.30, .895, 1.130), (-.22, .895, 1.133), (-.74, .895, 1.136), (-1.28, .893, 1.140), (-1.98, .880, 1.145), (-2.175, .73, 1.150)]
    pa = [(.575, .845, 1.345), (.380, .800, 1.560)]; rail = [(.165, .755, 1.755), (-.10, .750, 1.808), (-.55, .750, 1.822), (-1.00, .750, 1.822), (-1.45, .750, 1.815), (-1.88, .745, 1.795), (-2.075, .66, 1.745)]; pc = [(-2.165, .71, 1.34), (-2.140, .69, 1.55)]
    b = body_from(J, H, M, NA, D, center, X, W, ins, Z, top, pa, rail, pc, {}, .010, crown=4.0, n0=(1, .12), n1=(-1, .12))
    b.set_crease(b.row(5, 0, 11), .55); b.set_crease(b.row(1, 0, 11), .7); b.set_crease(b.row(J, 0, H), .75); b.set_crease(b.row(J, H, 11), .5); b.set_crease(b.trow(J), .75); b.set_crease(b.eline(J + H, J + H + 2 * NA + M), .55); b.set_crease(b.trow(J + H + NA + M), .3); b.set_crease(b.row(3, 0, 11), .15); return b


B_TOP, B_LOW = (-.300, 1.782), (-.290, .470)


def build(id="ridgeback"):
    c = Car(id, body(), sculpt, tol=(1.0, .0008)); FL, RLV = yawed(30), yawed(150); tup = lambda q: [tuple(p) for p in q]
    for x in WB: arch(c, x, WR, .475, liner_y=.50 if x > 0 else .60, r_top=.475, sq=2.9, lip=.004, low=.42)
    # wheel arch cladding: a black strip round the opening
    for x in WB:
        f = lambda a, r: ((abs(math.cos(a))**2.9 + abs(math.sin(a))**2.9)**(-1 / 2.9) * r); P2 = A([(x + f(a, .505) * math.cos(a), WR + f(a, .505) * math.sin(a)) for a in np.linspace(rad(-8), rad(188), 60)]); P2 = P2[P2[:, 1] > .445]; P, N = c.on(P2, LEFT); g = border(P, N, [(-.040, .004, -90), (-.040, -.004, -90), (-.036, -.010, -40), (.0, -.030, -12), (.030, -.040, 20), (.038, -.036, 70), (.034, .02, 100)][::1], "Car_Plastic", open_path=True, turn=1); c.add("Body", g)
        for a in np.linspace(rad(12), rad(168), 6): r = f(a, .505) + .012; q, n = c.on([(x + r * math.cos(a), WR + r * math.sin(a))], LEFT, .018); c.add("Body", lathe([(0, .004), (.006, .003), (.008, 0)], "Car_Trim", 10).moved(tuple(q[0])))
    # ---- bonnet
    f = [(2.170, 0), (2.168, .40), (2.150, .640)]; r = [(.905, 0), (.900, .40), (.870, .700)]; hood = symloop(f, [f[-1], (1.95, .715), (1.40, .735), r[-1]], r, (.05, .02)); t, done = lid(c, hood, TOP, "Hood", (.89, 0, 1.17))
    for s in (1,): bul = loop([[(1.02, .30), (2.02, .34)], [(2.02, .34), (2.02, .52)], [(2.02, .52), (1.02, .56)], [(1.02, .56), (1.02, .30)]], .05); t.cut(bul, TOP); g = t.rim(on_poly(bul, TOP), [(0, 0, 0), (.006, -.002, -25), (.016, -.010, -25), (.022, -.012, 0)], "Car_Paint"); g += c.patch(offset(bul, -.0215), TOP, .012).geo("Car_Paint"); c.add("Hood", g)
    done(); vent = poly([(1.12, .36), (1.38, .365), (1.38, .50), (1.12, .50)], .015); P, N = c.on([(1.25, .43)], TOP, .013)
    for i in range(6): c.add("Hood", box((.018, .13, .008), (1.15 + .035 * i, .43, float(c.on([(1.15 + .035 * i, .43)], TOP)[0][0][2]) + .014), "Car_Trim", .002, 1, (0, -20, 0)))
    for x in (1.95, 1.05): q = c.on([(x, .80)], TOP)[0][0]; c.add("Body", tube(crom([q + A([.05, 0, -.004]), q + A([.045, 0, .028]), q + A([-.045, 0, .028]), q + A([-.05, 0, -.004])], 4), .007, "Car_Plastic", 8)) if x > 1.5 else None
    # ---- doors
    dt = [(.700, 1.150), (.547, 1.325), (.352, 1.537), (.142, 1.706), (.022, 1.747), (-.122, 1.771), B_TOP]; dlo_top = [(.590, 1.185), (.525, 1.268), (.330, 1.482), (.118, 1.662)]
    dlo = loop([dlo_top[:4], [dlo_top[3], (.020, 1.712), (-.11, 1.733)], [(-.11, 1.733), (-1.93, 1.725)], [(-1.93, 1.725), (-2.00, 1.185)], [(-2.00, 1.185), (.585, 1.180)]], [.02, .0, .0, .05, .04])
    df = loop([[(.840, .470), (.850, 1.02)], [(.850, 1.02), dt[0]], dt[:4], [dt[3], dt[4], dt[5], B_TOP], [B_TOP, B_LOW], [B_LOW, (.840, .470)]], [.03, .06, .0, .0, .012, .012])
    dr = loop([[B_TOP, (-1.180, 1.787)], [(-1.180, 1.787), (-1.215, 1.12)], [(-1.215, 1.12), (-1.190, 1.045)], [(-1.190, 1.045), (-1.02, .985), (-.870, .885), (-.805, .72), (-.798, .60)], [(-.798, .60), (-.798, .470)], [(-.798, .470), B_LOW], [B_LOW, B_TOP]], [.012, .05, .0, .02, .0, .03, .012])
    g = offset(dlo, -.012); wf = soften(clip_half(clip_half(g, (.470, 1), (-1, -.05)), (-.235, 1), (1, 0)), .02); r_ = clip_half(g, (-.350, 1), (-1, 0)); wr = soften(clip_half(r_, (-1.120, 1), (1, .04)), .025); wq = soften(clip_half(g, (-1.255, 1), (-1, 0)), .035)
    door(c, df, dlo, [wf], "Door_FL", (.82, .87, .90), belt=(1.10, 1.16), beside=dr, depth=.09); door(c, dr, dlo, [wr], "Door_RL", (-.31, .87, .90), belt=(1.10, 1.16), depth=.09)
    quarter(c, dlo, [wq], .014)
    for part, x in (("Door_FL", -.170), ("Door_RL", -1.09)): handle(c, part, x, 1.045, .16, "Car_Plastic", "Car_Plastic")
    for part, z in (("Door_FL", .62), ("Door_FL", .98), ("Door_RL", .62), ("Door_RL", .98)): x = .835 if part == "Door_FL" else -.300; P, N = c.on([(x, z)], LEFT); c.add("Body" if part == "Door_FL" else part, box((.055, .014, .075), tuple(P[0] + N[0] * .005), "Car_Paint", .004, 1), tube([P[0] + A([0, .012, -.045]), P[0] + A([0, .012, .045])], .008, "Car_Paint", 10))
    side_mirror(c, "Door_FL", (.60, 1.075, 1.235), size=(.12, .20, .215), base=(.60, 1.155), mat="Car_Plastic", low="Car_Plastic")
    # ---- glass
    wind = symloop([(-.735, 1.215), (0, 1.215)][::-1] and [(0, 1.212), (.40, 1.212), (.755, 1.205)], [(.755, 1.205), (.720, 1.42), (.672, 1.690)], [(0, 1.735), (.40, 1.728), (.672, 1.690)], (.05, .06), axis=0); pane(c, wind, FRONT, inner=clip_half(offset(wind, -.03), (0, 1.262), (0, 1)))
    scuttle(c, [(.925, 0), (.920, .40), (.885, .715)], [(.800, 0), (.795, .40), (.765, .705)]); wipers(c, FRONT, [((.56, 1.18), (.62, 1.235), (.02, 1.245)), ((-.10, 1.18), (-.06, 1.235), (-.64, 1.245))])
    # ---- face: a dark band with the lamps and the letters
    face = symloop([(0, .800), (.80, .800)], [(.80, .800), (.80, .995)], [(0, .995), (.80, .995)], .045, axis=0); c.grille(face, FRONT, .045, "Car_Trim", .016, .010, back="Car_Trim"); inner = symloop([(0, .820), (.485, .820)], [(.485, .820), (.485, .975)], [(0, .975), (.485, .975)], .02, axis=0)
    c.slats(inner, FRONT, [[(-.6, z), (.6, z)] for z in (.838, .866, .930, .958)], [(-.010, -.006), (.010, -.002), (.010, .003), (-.010, .006)], "Car_Plastic", .016); c.addw("Body", c.text("CRAGMOR", .088, (0, .8985), FRONT, "Car_Chrome", .008, space=1.65, bold=.002)) ; P, N = c.on([(0, .8985)], FRONT)
    for s in (1,):
        P, N = c.on([(.640, .8975)], FRONT); p = P[0] + A([-.030, 0, 0]); M_ = I.basis(p, (1, .06, 0)); sq = I.rbox2(.250, .165, .045, 6); c.add("Body", I.panel2(offset(A(sq), .012), M_ @ Matrix.Translation((0, 0, .010)), "Car_Trim", .05, .005), I.panel2(sq, M_ @ Matrix.Translation((0, 0, .012)), "Car_Chrome", .004, .003), I.panel2(offset(A(sq), -.010), M_ @ Matrix.Translation((0, 0, .0135)), "Car_Trim", .003, .002)); q = resample(offset(A(sq), -.013), .02, True); c.add("Body", tube([tuple(M_ @ Vector((a, b, .017))) for a, b in q], .0055, "Car_LightHead", 6, closed=True)); c.add("Glass", I.panel2(offset(A(sq), .002), M_ @ Matrix.Translation((0, 0, .036)), "Car_LensClear", .02, .010))
        for dy in (.055, -.055): c.add("Body", lathe([(0, .020), (.018, .018), (.031, .010), (.036, .0)], "Car_LightHead", 28, "z").moved(M=M_ @ Matrix.Translation((dy, 0, .012))), lathe([(.036, -.002), (.038, .010), (.045, .012), (.048, .002)], "Car_Chrome", 28, "z").moved(M=M_ @ Matrix.Translation((dy, 0, .012))))
        c.data["head_lights"].append([*A(p + A([.03, 0, 0])).round(3)])
    ts = poly([(.835, .845), (.865, .845), (.865, .955), (.835, .955)], .01); tv = c.mix(FL, [("f", .822, .84), ("s", 2.150, .84), ("s", 2.150, .96), ("f", .822, .96)]); tl = poly(tv, .010); L = c.lamp(tl, FL, .035, squeeze=.95); L.plate(offset(tl, -.008), "Car_LightTurnL", .012); c.data["turn_lights"].append([2.17, .86, .90, "left"])
    # ---- front bumper: steel look, skid plate, hooks, fog lamps
    bz = lambda y, z, dx=.0: float(c.on([(y, z)], FRONT)[0][0][0]) + dx
    P = [(2.055, .930, .60), (2.180, .900, .60), (2.290, .790, .60), (2.345, .56, .60), (2.368, 0, .60)]; P = P + [(x, -y, z) for x, y, z in P[-2::-1]]; X = resample(crom(P, 8), .06)[::-1]; sec = [(-.11, -.085), (.030, -.085), (.052, -.060), (.052, .055), (.030, .080), (-.11, .085)]; c.addw("Body", sweep(X, sec, "Car_Plastic", up=(0, 0, 1), angle=30)); c.addw("Body", sweep(X + A([.0, 0, .0]), [(.050, -.012), (.056, -.010), (.056, .010), (.050, .012)], "Car_Trim", up=(0, 0, 1)))
    c.addw("Body", box((.05, .95, .17), (2.30, 0, .455), "Car_Rim", .015, 2, (0, 38, 0), taper=(1, .86))); [c.addw("Body", box((.012, .02, .10), (2.332, y, .462), "Car_Trim", .004, 1, (0, 38, 0))) for y in (-.30, -.15, 0, .15, .30)]
    for s in (1,): c.add("Body", tube(crom([(2.37, .44, .555), (2.425, .44, .565), (2.435, .44, .60), (2.425, .44, .635), (2.37, .44, .645)], 5), .011, "Car_Caliper", 10)); q = A([2.385, .635, .60]); M_ = I.basis(q, (1, .22, 0)); c.add("Body", I.panel2(I.rbox2(.13, .085, .02), M_, "Car_Trim", .04, .004), lathe([(0, .012), (.022, .010), (.030, .002)], "Car_LightHead", 24, "z").moved(M=M_ @ Matrix.Translation((0, 0, .001))), lathe([(.030, .001), (.034, .008), (.038, .001)], "Car_Chrome", 24, "z").moved(M=M_)); c.add("Glass", I.panel2(I.rbox2(.118, .073, .016), M_ @ Matrix.Translation((0, 0, .015)), "Car_LensClear", .004, .002))
    p = A([2.424, 0, .60]); M_ = I.basis(p, (1, 0, 0)); u, v = 0, .5; c.addw("Body", I.panel2(I.rbox2(.321, .168, .014), M_ @ Matrix.Translation((0, 0, -.001)), "Car_Plastic", .012, .002), I.panel2(I.rbox2(.305, .152, .010), M_ @ Matrix.Translation((0, 0, .0006)), "Car_Plate", .001, .0005, uv=(u, v - .0, u + .5, v + .25))); c.data["plate"] = [[2.425, 0, .60, "front"]]
    # ---- cladding on the sills, steps
    sill = loop([[(.985, .395), (-.875, .395)], [(-.875, .395), (-.875, .452)], [(-.875, .452), (.985, .452)], [(.985, .452), (.985, .395)]], .004); c.sk.cut(sill, LEFT, facing=-.3); c.add("Body", c.patch(offset(sill, .004), LEFT, .004, facing=-.3).geo("Car_Plastic")); X = [(.93, .90, .385), (.80, .985, .375), (.0, .995, .375), (-.72, .985, .375), (-.84, .90, .385)]; c.add("Body", tube(crom(X, 6), .034, "Car_Plastic", 12)); [c.add("Body", box((.34, .07, .012), (x, .990, .410), "Car_Rubber", .003, 1)) for x in (.33, -.42)]; [c.add("Body", tube([(x, .60, .42), (x, .97, .375)], .02, "Car_Plastic", 8)) for x in (.65, .0, -.60)]
    P, N = c.on([(x, .700) for x in np.linspace(.76, -.72, 14)], LEFT); g = border(P[P[:, 0] > -.26], N[P[:, 0] > -.26], [(-.032, .002, -90), (-.030, -.008, -60), (0, -.012, 0), (.030, -.008, 60), (.032, .002, 90)], "Car_Plastic", open_path=True); c.add("Door_FL", g); m = P[:, 0] < -.34; c.add("Door_RL", border(P[m], N[m], [(-.032, .002, -90), (-.030, -.008, -60), (0, -.012, 0), (.030, -.008, 60), (.032, .002, 90)], "Car_Plastic", open_path=True))
    # ---- tail gate with the spare wheel
    gate = symloop([(0, .735), (.66, .735)], [(.66, .735), (.665, 1.20), (.640, 1.735)], [(0, 1.765), (.40, 1.762), (.640, 1.735)], (.05, .06), axis=0); t, done = lid(c, gate, REAR, "Trunk", (-2.19, .67, 1.20), .035); bw = symloop([(0, 1.185), (.575, 1.185)], [(.575, 1.185), (.555, 1.690)], [(0, 1.708), (.35, 1.705), (.555, 1.690)], .05, axis=0); o = offset(bw, .003); t.cut(o, REAR); c.add("Trunk", t.rim(on_poly(o, REAR), [(0, 0, 0), (.0018, .0006, 45), (.0025, .003, 90), (.0025, .035, 90)], "Car_Trim")); pane(c, bw, REAR, "Trunk", .035, opening=False); done("Car_Interior")
    R = .372; sp = lathe([(0, .235), (.10, .235), (.24, .228), (.30, .215), (R - .03, .205), (R - .006, .185), (R, .150), (R, .02), (R - .02, 0), (0, 0)], "Car_Plastic", 64, "x", angle=32).moved(scale=(-1, 1, 1)); c.addw("Trunk", sp.moved((-2.300, 0, 1.04))); c.addw("Trunk", lathe([(.29, .2195), (.292, .2225), (.306, .2170), (.308, .213)], "Car_Trim", 64, "x").moved(scale=(-1, 1, 1)).moved((-2.300, 0, 1.04))); c.addw("Trunk", c.text("RIDGEBACK", .062, None, None, "Car_Chrome", .004, P=(-2.5345, 0, 1.04), N=(-1, 0, 0), space=1.15)); c.addw("Trunk", box((.10, .24, .24), (-2.27, 0, 1.04), "Car_Plastic", .01, 1))
    h = c.on([(-.58, 1.06)], REAR)[0][0]; c.addw("Trunk", box((.03, .15, .035), (h[0] - .022, -.57, 1.08), "Car_Plastic", .008, 2)); [c.addw("Trunk", tube([(c.on([(.655, z)], REAR)[0][0][0] - .010, .668, z - .05), (c.on([(.655, z)], REAR)[0][0][0] - .010, .668, z + .05)], .011, "Car_Paint", 10)) for z in (.86, 1.13)]
    tv = c.mix(RLV, [("r", .705, .85), ("r", .81, .85), ("s", -2.145, .85), ("s", -2.145, 1.095), ("r", .81, 1.095), ("r", .705, 1.095)]); q = [tuple(p) for p in tv]; tl = poly([q[0], q[2], q[3], q[5]], .018); L = c.lamp(tl, RLV, .045, lens="Car_LensRed", squeeze=.95); o = offset(tl, -.014); lo, hi = o.min(0), o.max(0); zf = lambda a, b_: lo[1] + (hi[1] - lo[1]) * np.array([a, b_])
    for (a, b_), m in (((.02, .20), "Car_LightReverse"), ((.26, .46), "Car_LightTurnL"), ((.54, .98), "Car_LightBrake")): z0, z1 = zf(a, b_); L.plate(poly([(lo[0] + .012, z0), (hi[0] - .012, z0), (hi[0] - .012, z1), (lo[0] + .012, z1)], .006), m, .018)
    L.guide(np.vstack([resample(offset(tl, -.012), .02, True)]), "Car_LightTail", .008, .008, .010, closed=True); c.data["tail_lights"].append([-2.24, .77, 1.02]); c.data["turn_lights"].append([-2.23, .79, .93, "left"]); c.data["reverse_lights"].append([-2.24, .77, .87])
    P = [(-1.940, .930, .58), (-2.12, .900, .58), (-2.255, .780, .58), (-2.312, .55, .58), (-2.33, 0, .58)]; P = P + [(x, -y, z) for x, y, z in P[-2::-1]]; X = resample(crom(P, 8), .06); c.addw("Body", sweep(X, sec, "Car_Plastic", up=(0, 0, 1), angle=30)); M_ = I.basis((-2.386, .52, .58), (-1, 0, 0)); rf = I.rbox2(.13, .035, .008); c.add("Body", I.panel2(rf, M_, "Car_LensRed" if False else "Car_LightTail", .006, .002))
    M_ = I.basis((-2.388, -.0, .585), (-1, 0, 0)); c.addw("Body", I.panel2(I.rbox2(.321, .168, .014), M_ @ Matrix.Translation((0, 0, -.001)), "Car_Trim", .012, .002), I.panel2(I.rbox2(.305, .152, .010), M_ @ Matrix.Translation((0, 0, .0006)), "Car_Plate", .001, .0005, uv=(0, .5, .5, .75))); c.data["plate"].append([-2.39, 0, .585, "rear"]); c.addw("Body", box((.16, .09, .07), (-2.33, 0, .455), "Car_Plastic", .008, 1))
    # ---- roof rack, light bar
    zr = lambda x, y: float(c.on([(x, y)], TOP)[0][0][2])
    for x in (-.02, -.55, -1.08, -1.61, -1.98): c.addw("Body", box((.035, 1.30, .022), (x, 0, 1.945), "Car_Plastic", .006, 1)); c.add("Body", box((.05, .025, .10), (x, .655, 1.895), "Car_Plastic", .005, 1))
    c.add("Body", tube([(.10, .655, 1.945), (-2.05, .655, 1.945)], .019, "Car_Plastic", 10), tube([(.10, .655, 2.00), (-2.05, .655, 2.00)], .013, "Car_Plastic", 10)); [c.addw("Body", box((1.95, .018, .012), (-1.0, y, 1.955), "Car_Plastic", .003, 1)) for y in np.linspace(-.5, .5, 6)]; c.addw("Body", tube(crom([(.10, -.655, 1.945), (.135, -.60, 1.95), (.14, 0, 1.955), (.135, .60, 1.95), (.10, .655, 1.945)], 5), .017, "Car_Plastic", 10))
    c.addw("Body", box((.07, 1.06, .062), (.205, 0, 1.975), "Car_Trim", .012, 2)); c.addw("Glass", I.panel2(I.rbox2(1.03, .046, .008), I.basis((.246, 0, 1.975), (1, 0, 0)), "Car_LensClear", .004, .002)); [c.addw("Body", lathe([(0, .004), (.012, .005), (.019, .010), (.021, .004)], "Car_Chrome", 14, "x").moved((.232, y, 1.975)), lathe([(0, .004), (.008, .003)], "Car_LightHead", 10, "x").moved((.2345, y, 1.975))) for y in np.linspace(-.48, .48, 17)]; [c.addw("Body", box((.03, .03, .08), (.18, y, 1.92), "Car_Plastic", .004, 1)) for y in (.45, -.45)]
    # ---- inside
    c.skirt = (.545, 1.96, -1.86); inner_shell(c, belt=1.16, low_x=(-2.3, .85)); kick(c, .84, .44, 1.10, .125, .12, .16); X = resample(crom([(-.300, .715, 1.78), (-.297, .80, 1.15), (-.290, .81, .80), (-.290, .80, .48)], 8), .07); c.add("Body", sweep(X, I.rbox2(.10, .045, .010, 2), "Car_Trim", up=(0, 1, 0))); g = lambda *q: c.addw("Interior", *q); h = lambda *q: c.add("Interior", *q)
    g(I.dash(x=.485, z=1.055, width=1.60, yd=.38, back=.80, zb=1.150, drop=.36)); g(I.column((.27, .38, 1.075), 30)); g(I.console(.52, -.46, .76, .46, .21)); g(I.floorpan(.90, -2.04, .835, .455, .12, (.60, .88, .92), (-.55, .06))); g(I.pedals(.62, .38, .58))
    h(I.seat("road", 18, .52, height=.62, base=.22).moved((-.20, .38, .725))); g(I.bench(1.18, 20, height=.58).moved((-1.06, 0, .76))); h(box((.44, .06, .42), (-1.10, .62, .72), "Car_Interior", .01, 1)); h(I.belt([(-.33, .74, 1.44), (-.36, .62, 1.33), (-.30, .52, 1.12), (-.24, .26, .85)])); g(I.mirror_inside((.26, 0, 1.63))); h(I.visor(-.02, .36, 1.790, -6)); g(box((.03, 1.50, .62), (-1.46, 0, .82), "Car_Carpet", 0, 1, (0, -12, 0)))
    I.door_card(c, "Door_FL", .72, -.24, 1.145, .50, .09); I.door_card(c, "Door_RL", -.36, -.78, 1.145, .50, .09, speaker=False, handle_x=-.46); bay(c, 2.12, .92, 1.36, .62, 1.05, "CRAGMOR V8")
    underbody(c, 2.05, -2.12, .82, z=.395, zr=.44, wb=WB, exhaust=((-.62, .44),), r=.034, notch=.50, well=.50, tip="Car_Disc", tip_out=.05)
    wheels = [(WB[0], .800, WR, 1), (WB[0], -.800, WR, 1), (WB[1], .800, WR, 0), (WB[1], -.800, WR, 0)]; w, cal = rims.ridgeback(); steer = ((.27, .38, 1.075), 30); seats = [(-.20, .38, .725), (-.20, -.38, .725), (-1.06, .36, .76), (-1.06, -.36, .76)]; parts = c.finish(); parts["SteeringWheel"] = I.steering_wheel(.19).moved(M=I.wheel_matrix((0, 0, 0), 0))
    return c, parts, w, cal, wheels, seats, steer, dict(W=.275, R=WR, extra=dict(belt=1.14, hood_cam=dict(p=[.55, 0, 1.42]), driver_cam=dict(p=[-.28, -.38, 1.43]), trunk=dict(rot="yaw", open_deg=100, note="tail gate swings sideways, hinge on the left")))


VIEWS = dict(f34=dict(p=(6.0, 4.0, 1.75), t=(.1, .1, .88), lens=48), r34=dict(p=(-6.0, 4.0, 1.95), t=(-.1, .1, .90), lens=48), front=dict(p=(30, 0, 1.0), t=(0, 0, 1.0), ortho=3.6), rear=dict(p=(-30, 0, 1.0), t=(0, 0, 1.0), ortho=3.6), inside=dict(p=(-.70, .02, 1.45), t=(.5, .06, 1.10), lens=17), seatv=dict(p=(.20, -.05, 1.50), t=(-1.1, .10, .95), lens=16), lampf=dict(p=(3.7, 1.9, 1.2), t=(2.2, .55, .84), lens=62), lampr=dict(p=(-3.9, 1.9, 1.35), t=(-2.2, .45, .95), lens=58), mid=dict(p=(.2, 3.8, 1.5), t=(.0, .7, 1.05), lens=50), hi=dict(p=(4.8, 3.6, 3.6), t=(.0, 0, .9), lens=42))
