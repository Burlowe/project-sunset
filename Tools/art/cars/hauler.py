"""Cragmor Hauler: tall panel van, two seats, sliding side doors, tail gate."""
from carkit import *
from coach import *
import interior as I, rims
from common import *

J, H, M, NA, D = 7, 5, 6, 3, 0
WB = (1.86, -1.59); WR = .345
PAINTS = dict(hauler={"Car_Paint": "e9e7e0"})


def sculpt(V):
    V = V.copy(); s = np.sign(V[:, 1]); y = np.abs(V[:, 1]); x, z = V[:, 0], V[:, 2]
    # pressed panels in the load area, a swage line at belt height
    for a, b in ((.02, -1.02), (-1.22, -2.36)): k = sstep(a, a - .07, x) * sstep(b, b + .07, x) * sstep(1.36, 1.43, z) * sstep(2.10, 2.03, z) * sstep(.70, .80, y); V[:, 1] -= s * .012 * k
    return flare(V, [(WB[0], WR), (WB[1], WR)], .41, .012, .10, .80, .15)


def body():
    center = [(2.58, .240), (2.70, .255), (2.755, .33), (2.785, .45), (2.79, .61), (2.775, .77), (2.735, .94), (2.64, 1.075),
              (2.46, 1.140), (2.31, 1.185), (2.16, 1.222), (2.02, 1.252), (1.90, 1.275),
              (1.62, 1.58), (1.34, 1.89), (1.04, 2.19),
              (.66, 2.370), (.10, 2.425), (-.55, 2.445), (-1.20, 2.445), (-1.85, 2.435), (-2.47, 2.395),
              (-2.645, 2.13), (-2.690, 1.72), (-2.712, 1.32),
              (-2.725, 1.13), (-2.735, .97), (-2.742, .83), (-2.750, .70), (-2.755, .58), (-2.74, .46), (-2.60, .40)]
    X = [2.70, 2.54, 2.24, 1.86, 1.60, 1.36, .72, .02, -.72, -1.52, -2.44, -2.69]; W = [.68, .87, .965, .985, .988, .990, .992, .992, .992, .990, .975, .74]
    ins = {0: kn(c0=.20, c2=.12, c10=.12, c11=.16), 1: kn(c0=.07, c2=.035, c10=.035, c11=.04), 2: kn(c0=.02, c2=.012, c10=.012, c11=.01), 3: kn(c0=0, c11=0), 4: kn(c0=0, c11=0), 5: kn(c0=0, c11=0), 6: kn(c0=.012, c3=.010, c11=.004)}
    zx = lambda *v: pchip([2.7, 1.86, 0, -1.6, -2.7], v)
    Z = {0: zx(.24, .245, .25, .25, .40), 1: zx(.255, .26, .27, .27, .45), 2: zx(.33, .34, .35, .36, .57), 3: zx(.45, .51, .53, .54, .69), 4: zx(.61, .72, .75, .76, .83), 5: zx(.77, .94, .97, .98, .97), 6: zx(.94, 1.11, 1.13, 1.14, 1.13)}
    top = [(2.60, .69, 1.062), (2.42, .81, 1.130), (2.17, .855, 1.185), (1.91, .875, 1.222), (1.65, .895, 1.245), (1.38, .925, 1.262), (.74, .968, 1.272), (.02, .974, 1.276), (-.72, .974, 1.280), (-1.52, .972, 1.284), (-2.42, .950, 1.290), (-2.665, .745, 1.290)]
    pa = [(1.13, .893, 1.605), (.87, .862, 1.935)]; rail = [(.59, .812, 2.250), (.10, .806, 2.325), (-.50, .806, 2.345), (-1.10, .806, 2.345), (-1.70, .806, 2.335), (-2.29, .796, 2.310), (-2.535, .70, 2.255)]; pc = [(-2.655, .735, 1.62), (-2.625, .722, 1.96)]
    b = body_from(J, H, M, NA, D, center, X, W, ins, Z, top, pa, rail, pc, {}, .012, crown=3.0, n0=(1, .18), n1=(-1, .15))
    b.set_crease(b.row(5, 0, 11), .30); b.set_crease(b.row(1, 0, 11), .5); b.set_crease(b.row(J, 0, H), .45); b.set_crease(b.trow(J), .4); b.set_crease(b.eline(J + H + NA, J + H + 2 * NA + M), .25); return b


def build(id="hauler"):
    c = Car(id, body(), sculpt, tol=(1.0, .0008)); FL, RLV = yawed(36), yawed(148); tup = lambda q: [tuple(p) for p in q]
    for x in WB: arch(c, x, WR, .400, liner_y=.54 if x > 0 else .62, sq=2.25, low=.28)
    f = [(2.615, 0), (2.605, .30), (2.56, .52), (2.46, .660)]; r = [(1.965, 0), (1.955, .35), (1.90, .65), (1.80, .800)]; hood = symloop(f, [f[-1], (2.25, .735), (2.02, .770), r[-1]], r, (.05, .02)); t, done = lid(c, hood, TOP, "Hood", (1.93, 0, 1.28)); done()
    wind = symloop([(0, 1.318), (.45, 1.314), (.790, 1.300)], [(.790, 1.300), (.785, 1.62), (.762, 1.92), (.725, 2.135)], [(0, 2.205), (.45, 2.190), (.725, 2.135)], (.05, .07), axis=0); pane(c, wind, FRONT, frit=.035, inner=clip_half(offset(wind, -.035), (0, 1.385), (0, 1)))
    scuttle(c, [(1.985, 0), (1.975, .35), (1.92, .65), (1.815, .815)], [(1.855, 0), (1.845, .35), (1.80, .62), (1.70, .79)]); wipers(c, FRONT, [((.62, 1.275), (.70, 1.335), (.00, 1.350)), ((-.06, 1.275), (-.02, 1.335), (-.70, 1.350))])
    # ---- front door
    dt = [(1.313, 1.262), (1.058, 1.588), (.803, 1.918), (.668, 2.074), (.560, 2.165), (.380, 2.217), (.170, 2.248)]; df = loop([[(1.375, .330), (1.385, .80), dt[0]], dt[:4], [dt[3], dt[4], dt[5], dt[6]], [dt[6], (.170, .330)], [(.170, .330), (1.375, .330)]], [.05, .03, .0, .012, .012])
    dlo = loop([[(1.232, 1.303), (1.034, 1.570), (.780, 1.896), (.645, 2.052)], [(.645, 2.052), (.54, 2.130), (.38, 2.174)], [(.38, 2.174), (.235, 2.190)], [(.235, 2.190), (.235, 1.295)], [(.235, 1.295), (1.245, 1.305)]], [.03, .0, .0, .04, .04]); g = offset(dlo, -.012); wf = soften(clip_half(g, (.985, 1), (-1, -.05)), .022); wq = soften(clip_half(g, (1.020, 1), (1, .05)), .016)
    door(c, df, dlo, [wf, wq], "Door_FL", (1.35, .92, .85), belt=(1.24, 1.32), depth=.09); handle(c, "Door_FL", .325, 1.055, .17, "Car_Plastic", "Car_Plastic")
    side_mirror(c, "Door_FL", (1.115, 1.160, 1.475), size=(.13, .20, .34), base=(1.09, 1.335), mat="Car_Plastic", low="Car_Plastic")
    P, N = c.on([(x, .720) for x in np.linspace(1.31, .22, 12)], LEFT); mold = [(-.040, .002, -90), (-.038, -.009, -60), (0, -.013, 0), (.038, -.009, 60), (.040, .002, 90)]; c.add("Door_FL", border(P, N, mold, "Car_Plastic", open_path=True))
    for a, b_ in ((.115, -1.045), (-2.055, -2.42)): P, N = c.on([(x, .720) for x in np.linspace(a, b_, 12)], LEFT); c.add("Body", border(P, N, mold, "Car_Plastic", open_path=True))
    # ---- sliding door, rail, fuel flap
    sl = loop([[(.105, .345), (.105, 2.215)], [(.105, 2.215), (-1.09, 2.225)], [(-1.09, 2.225), (-1.10, .95), (-1.07, .345)], [(-1.07, .345), (.105, .345)]], .04); c.ring_groove(sl, LEFT); P, N = c.on([(x, 1.225) for x in np.linspace(-1.16, -2.33, 12)], LEFT); c.add("Body", border(P, N, [(-.016, .002, -90), (-.016, -.010, -70), (-.006, -.013, -20), (.006, -.013, 20), (.016, -.010, 70), (.016, .002, 90)], "Car_Trim", open_path=True)); handle(c, "Body", -.020, 1.055, .17, "Car_Plastic", "Car_Plastic")
    # ---- face
    gr = symloop([(0, .800), (.46, .806)], [(.46, .806), (.505, .925)], [(0, .940), (.505, .925)], .025, axis=0); c.grille(gr, FRONT, .055, "Car_Trim", .014, .006); c.slats(gr, FRONT, [[(-.6, z), (.6, z)] for z in (.822, .846, .870, .894, .918)], [(-.009, -.004), (.009, -.001), (.009, .003), (-.009, .005)], "Car_Plastic", .014); c.addw("Body", c.text("CRAGMOR", .062, (0, .990), FRONT, "Car_Trim", .005, space=1.45, bold=.0015))
    lp = tup(c.mix(FL, [("f", .575, .770), ("f", .76, .775), ("s", 2.50, .800), ("s", 2.33, .880), ("s", 2.29, 1.085), ("s", 2.42, 1.080), ("f", .78, 1.025), ("f", .600, .950)])); lamp = loop([lp[:4], [lp[3], lp[4]], lp[4:8], [lp[7], lp[0]]], [.02, .03, .02, .03]); L = c.lamp(lamp, FL, .11, squeeze=.86)
    for p_, r_ in ((("f", .665, .865), .040), (("f", .800, .905), .034)): q = c.mix(FL, [p_])[0]; p = L.projector(q[0], q[1], r_, .058, axis=(1, .10, -.02)); c.data["head_lights"].append([*A(p).round(3)])
    ga = tup(c.mix(FL, [("f", .600, .787), ("f", .76, .793), ("s", 2.50, .820), ("s", 2.36, .892)])); L.guide(resample(crom(ga, 8), .025), "Car_LightHead", .010, .008, .012); q = c.mix(FL, [("s", 2.385, .985)])[0]; L.projector(q[0], q[1], .024, .030, "Car_LightTurnL", axis=(1, .9, 0)); c.data["turn_lights"].append([2.42, .86, .98, "left"])
    # bumper in bare plastic with a step, lower intake, fog lamps
    bm = tup(c.mix(FRONT, [("f", 0, .300)])); z0, z1 = .285, .640; bp = A([(3.2, z0 - .2), (3.2, z1), (2.262, z1), (2.262, z0 - .2)]); m = c.sk.split(bp, LEFT, facing=-2); ce = c.sk.centers(); m = (ce[:, 2] < z1 + .001) & (ce[:, 0] > 2.262) & m; pl = c.sk.take(m); c.sk.F = [f_ for f_, i in zip(c.sk.F, m) if not i]
    lo = symloop([(0, .345), (.52, .350)], [(.52, .350), (.48, .480)], [(0, .485), (.48, .480)], .03, axis=0); pl.cut(lo, FRONT); c.add("Body", pl.geo("Car_Plastic"), pl.rim(on_poly(lo, FRONT), [(0, 0, 0), (.004, .004, 60), (.005, .05, 90)], "Car_Plastic"), c.patch(offset(lo, .01), FRONT, -.05).geo("Car_Trim")); c.slats(lo, FRONT, [[(-.6, z), (.6, z)] for z in (.375, .405, .435, .463)], [(-.007, -.003), (.007, -.001), (.007, .003), (-.007, .004)], "Car_Trim", .014)
    P, N = c.on([(y, z1) for y in np.linspace(0, .84, 12)], FRONT); c.add("Body", border(P, N, [(-.012, .002, -90), (-.010, -.010, -50), (.004, -.014, 20), (.012, -.004, 70), (.012, .004, 90)], "Car_Plastic", open_path=True)); q = poly([(.60, .400), (.735, .405), (.735, .480), (.60, .475)], .02); L = None; M_ = I.basis(c.on([(.665, .440)], FRONT, .004)[0][0], (1, .15, 0)); c.add("Body", I.panel2(I.rbox2(.15, .095, .02), M_, "Car_Trim", .02, .004), lathe([(0, .010), (.022, .009), (.032, .002)], "Car_LightHead", 24, "z").moved(M=M_), lathe([(.032, .001), (.036, .007), (.040, .001)], "Car_Chrome", 24, "z").moved(M=M_)); plate(c, id, FRONT, (0, .555), off=.012, frame="Car_Trim")
    # ---- tail gate and tail lamps
    gate = symloop([(0, .635), (.70, .640)], [(.70, .640), (.715, 1.30), (.700, 1.80), (.655, 2.200)], [(0, 2.285), (.40, 2.275), (.655, 2.200)], (.05, .09), axis=0); t, done = lid(c, gate, REAR, "Trunk", (-2.50, 0, 2.34), .035); bw = symloop([(0, 1.420), (.58, 1.420)], [(.58, 1.420), (.565, 1.80), (.535, 2.060)], [(0, 2.105), (.35, 2.100), (.535, 2.060)], .06, axis=0); o = offset(bw, .003); t.cut(o, REAR); c.add("Trunk", t.rim(on_poly(o, REAR), [(0, 0, 0), (.0018, .0006, 45), (.0025, .003, 90), (.0025, .035, 90)], "Car_Trim")); pane(c, bw, REAR, "Trunk", .035, opening=False); done("Car_Interior")
    tv = tup(c.mix(RLV, [("r", .745, 1.000), ("r", .84, 1.005), ("s", -2.52, 1.010), ("s", -2.545, 1.56), ("r", .82, 1.56), ("r", .742, 1.555)])); tl = poly([tv[0], tv[2], tv[3], tv[5]], .02); L = c.lamp(tl, RLV, .05, lens="Car_LensRed", squeeze=.94); o = offset(tl, -.012); lo_, hi_ = o.min(0), o.max(0)
    for (a, b_), m_ in (((.02, .14), "Car_LightReverse"), ((.17, .32), "Car_LightTurnL"), ((.36, .62), "Car_LightTail"), ((.66, .98), "Car_LightBrake")): z0_, z1_ = lo_[1] + (hi_[1] - lo_[1]) * a, lo_[1] + (hi_[1] - lo_[1]) * b_; L.plate(poly([(lo_[0] + .02, z0_), (hi_[0] - .02, z0_), (hi_[0] - .02, z1_), (lo_[0] + .02, z1_)], .008), m_, .018)
    c.data["tail_lights"].append([-2.68, .81, 1.33]); c.data["turn_lights"].append([-2.68, .82, 1.14, "left"]); c.data["reverse_lights"].append([-2.68, .81, 1.04]); plate(c, id, REAR, (0, 1.215), "Trunk", off=.006, frame="Car_Trim"); P, N = c.on([(y, 1.325) for y in np.linspace(-.26, .26, 9)], REAR, .006); c.addw("Trunk", sweep(P, I.rbox2(.030, .028, .008, 2), "Car_Plastic", up=N)); c.addw("Trunk", c.text("HAULER", .055, (-.44, .985), REAR, "Car_Trim", space=1.25)); c.addw("Trunk", c.text("CRAGMOR", .055, (.44, .985), REAR, "Car_Trim", space=1.25))
    P, N = c.on([(0, 1.385), (.05, 1.44), (-.36, 1.455)], REAR, .012); c.addw("Trunk", lathe([(0, .024), (.022, .021), (.027, 0)], "Car_Plastic", 16, "z").moved(M=I.basis(P[0] - N[0] * .012, N[0]))); c.addw("Trunk", sweep([P[0] + N[0] * .010, P[1] + N[1] * .006, P[2]], [(-.008, -.003), (.008, -.003), (.006, .006), (-.006, .006)], "Car_Plastic", up=N[0])); c.addw("Body", box((.02, .34, .03), (-2.565, 0, 2.352), "Car_LightBrake", .006, 1, (0, 35, 0)))
    X = [(-2.47, .945, .555), (-2.64, .905, .555), (-2.765, .76, .555), (-2.812, .48, .555), (-2.82, 0, .555)]; X = X + [(x, -y, z) for x, y, z in X[-2::-1]]; X = resample(crom(X, 8), .07); c.addw("Body", sweep(X, [(-.09, -.075), (.030, -.075), (.045, -.050), (.045, .040), (.030, .055), (-.09, .058)], "Car_Plastic", up=(0, 0, 1), angle=30)); c.addw("Body", box((.075, 1.10, .012), (-2.810, 0, .616), "Car_Rubber", .003, 1)); [c.add("Body", I.panel2(I.rbox2(.11, .04, .01), I.basis((-2.862 + .012, .62, .555), (-1, .06, 0)), "Car_LightTail", .008, .002)) for _ in (0,)]
    sill = loop([[(1.44, .270), (-1.17, .270)], [(-1.17, .270), (-1.17, .322)], [(-1.17, .322), (1.44, .322)], [(1.44, .322), (1.44, .270)]], .004); c.sk.cut(sill, LEFT, facing=-.3); c.add("Body", c.patch(offset(sill, .004), LEFT, .002, facing=-.3).geo("Car_Plastic")); antenna(c, .35, "Car_Plastic")
    # ---- roof ribs, inside
    for y in (.0, .22, .44, .62): P, N = c.on([(x, y) for x in np.linspace(.25, -2.25, 14)], TOP); g = border(P, N, [(-.022, .001, -20), (-.012, -.006, -25), (0, -.0075, 0), (.012, -.006, 25), (.022, .001, 20)], "Car_Paint", open_path=True); (c.add if y else c.addw)("Body", g)
    inner_shell(c, belt=1.30, low_x=(-2.8, 1.7)); kick(c, 1.37, .46, 1.10, .125, .12, .30); g = lambda *q: c.addw("Interior", *q); h = lambda *q: c.add("Interior", *q)
    g(I.dash(x=1.255, z=1.205, width=1.72, yd=.46, back=1.84, zb=1.262, drop=.36, bow=.40)); g(I.column((1.045, .46, 1.215), 42)); g(I.floorpan(1.95, .12, .895, .48, .0, (1.45, 1.90, .96))); g(I.pedals(1.52, .46, .60)); g(I.pillow((.34, .30, .30), (1.32, 0, .86), "Car_Interior", hold=.3)); g(tube([(1.22, .10, .98), (1.16, .10, 1.10)], .010, "Car_Chrome", 8)); g(I.pillow((.045, .045, .055), (1.15, .10, 1.12), "Car_Seat", hold=.3, levels=2))
    h(I.seat("road", 14, .52, height=.62, base=.32).moved((.58, .46, .90))); h(I.belt([(.20, .84, 1.62), (.24, .72, 1.50), (.36, .60, 1.28), (.52, .34, 1.02)])); g(I.mirror_inside((.98, 0, 2.06))) ; h(I.visor(.62, .42, 2.215, -20)); g(box((.03, 1.46, 1.72), (.16, 0, 1.34), "Car_Plastic", .0, 1)); g(box((.02, .80, .44), (.178, 0, 1.75), "Car_Trim", .01, 1))
    g(box((2.62, 1.60, .03), (-1.20, 0, .545), "Car_Plastic", 0)); [g(box((2.56, .05, .02), (-1.20, y, .568), "Car_Disc", .004, 1)) for y in (-.5, -.25, 0, .25, .5)]; [h((lambda P, N: sweep(P - N * .040, [(-.025, -.012), (.025, -.012), (.025, .012), (-.025, .012)], "Car_Plastic", up=(1, 0, 0), angle=30))(*c.on([(x, z) for z in np.linspace(.72, 2.10, 9)], LEFT))) for x in (-.55, -1.15, -1.75, -2.30)]; h(box((.86, .32, .46), (WB[1], .74, .78), "Car_Plastic", .05, 2)); g(I.pillow((.60, .50, .42), (-.45, .42, .78), "Car_Carpet", hold=.4)); g(I.pillow((.50, .46, .34), (-.46, -.44, .74), "Car_Carpet", hold=.4))
    I.door_card(c, "Door_FL", 1.26, .24, 1.265, .36, .09); bay(c, 2.52, 2.0, 1.30, .60, 1.10, "CRAGMOR D22", .14)
    underbody(c, 2.52, -2.58, .88, z=.225, zr=.40, wb=WB, exhaust=((-.62, .40),), r=.030, notch=.54, well=.44, tip="Car_Disc", tip_out=-.12)
    wheels = [(WB[0], .855, WR, 1), (WB[0], -.855, WR, 1), (WB[1], .855, WR, 0), (WB[1], -.855, WR, 0)]; w, cal = rims.hauler(); steer = ((1.045, .46, 1.215), 42); seats = [(.58, .46, .90), (.58, -.46, .90)]; parts = c.finish(); parts["SteeringWheel"] = I.steering_wheel(.205).moved(M=I.wheel_matrix((0, 0, 0), 0))
    return c, parts, w, cal, wheels, seats, steer, dict(W=.225, R=WR, extra=dict(belt=1.28, hood_cam=dict(p=[1.55, 0, 1.62]), driver_cam=dict(p=[.50, -.46, 1.64])))


VIEWS = dict(f34=dict(p=(6.9, 4.6, 1.8), t=(.1, .1, 1.12), lens=47), r34=dict(p=(-6.9, 4.6, 2.0), t=(-.1, .1, 1.12), lens=47), side=dict(p=(0, 30, 1.1), t=(0, 0, 1.1), ortho=6.1), front=dict(p=(30, 0, 1.2), t=(0, 0, 1.2), ortho=4.6), rear=dict(p=(-30, 0, 1.2), t=(0, 0, 1.2), ortho=4.6), inside=dict(p=(.22, .02, 1.72), t=(1.4, .06, 1.22), lens=17), lampf=dict(p=(4.4, 2.3, 1.3), t=(2.55, .50, .82), lens=55), lampr=dict(p=(-4.4, 2.3, 1.6), t=(-2.6, .45, 1.2), lens=50), mid=dict(p=(1.1, 4.0, 1.8), t=(.8, .8, 1.3), lens=50), doors=dict(p=(3.4, 5.4, 2.1), t=(.2, .3, 1.1), lens=40, open=[("Door_FL", "Z", -62), ("Door_FR", "Z", 62), ("Hood", "Y", -48), ("Trunk", "Y", 75)]), hi=dict(p=(5.4, 4.2, 4.4), t=(.0, 0, 1.1), lens=42))
