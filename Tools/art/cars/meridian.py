"""Halcyon Meridian: the everyday sedan (also police and taxi)."""
from carkit import *

J, H, M, NA, D = 7, 5, 6, 3, 4
WB = (1.52, -1.32); WR = .335


def flare(V, wheels, r0, amp=.016, width=.15, ymin=.70, zmin=.15):
    """Lets the skin swell softly round the wheel arches."""
    V = V.copy(); s = np.sign(V[:, 1]); y = np.abs(V[:, 1]); k = sstep(ymin, ymin + .12, y)
    for x, z in wheels: d = np.hypot(V[:, 0] - x, V[:, 2] - z); V[:, 1] += s * k * amp * np.exp(-((d - r0) / width)**2) * sstep(zmin, zmin + .1, V[:, 2])
    return V


def sculpt(V): return flare(V, [(WB[0], WR), (WB[1], WR)], .39, .017)


def body():
    center = [(2.16, .165), (2.33, .18), (2.405, .255), (2.43, .37), (2.44, .49), (2.435, .60), (2.40, .695), (2.29, .775),
              (2.05, .845), (1.76, .90), (1.46, .945), (1.20, .98), (.99, 1.005),
              (.70, 1.175), (.38, 1.335), (.08, 1.43),
              (-.13, 1.458), (-.36, 1.469), (-.60, 1.468), (-.85, 1.452), (-1.11, 1.410), (-1.36, 1.335),
              (-1.57, 1.252), (-1.75, 1.172), (-1.90, 1.112),
              (-2.03, 1.082), (-2.16, 1.071), (-2.28, 1.064), (-2.39, 1.055),
              (-2.435, .985), (-2.44, .88), (-2.425, .75), (-2.44, .60), (-2.44, .44), (-2.37, .31), (-2.18, .26)]
    C = H + M + D
    X = A([2.33, 2.10, 1.85, 1.53, 1.20, .80, .38, -.03, -.44, -.85, -1.24, -1.62, -1.93, -2.17, -2.34, -2.42]); W = A([.58, .81, .900, .925, .922, .915, .914, .915, .917, .922, .929, .924, .902, .855, .76, .58])
    T = unit(np.gradient(np.stack([X, W], 1), axis=0)); Nn = np.stack([-T[:, 1], T[:, 0]], 1); Nn[Nn[:, 1] < 0] *= -1; Nn[0] = unit(A([1, .25])); Nn[-1] = unit(A([-1, .25]))
    c = np.arange(C + 1)
    inset = {0: pchip([0, 2, 13, 15], [.27, .13, .13, .25]), 1: pchip([0, 1, 3, 12, 15], [.10, .06, .035, .035, .07]), 2: pchip([0, 3, 12, 15], [.025, .018, .018, .0]), 3: pchip([0, 3, 12, 15], [.0, .000, .000, .0]), 4: pchip([0, 2, 6, 12, 15], [.0, .012, .020, .012, .005]), 5: pchip([0, 15], [0, 0]), 6: pchip([0, 2, 6, 12, 15], [.03, .022, .020, .020, .012])}
    Z = {0: pchip([2.4, 1.8, -1.8, -2.4], [.165, .165, .165, .25]), 1: pchip([2.4, 1.8, -1.8, -2.4], [.18, .19, .195, .30]), 2: pchip([2.4, 1.6, -1.6, -2.4], [.255, .27, .29, .43]), 3: pchip([2.4, 1.6, 0, -1.6, -2.4], [.37, .385, .40, .45, .59]), 4: pchip([2.4, 1.6, 0, -1.6, -2.4], [.49, .55, .59, .64, .735]), 5: pchip([2.4, 1.6, 0, -1.6, -2.4], [.61, .705, .765, .825, .865]), 6: pchip([2.4, 1.6, 0, -1.6, -2.4], [.69, .745, .805, .868, .965])}
    S = np.zeros((J + 1, C + 1, 3))
    for j in range(J): i = inset[j](c); S[j, :, 0] = X - Nn[:, 0] * i; S[j, :, 1] = W - Nn[:, 1] * i; S[j, :, 2] = Z[j](X)
    S[J] = [(2.21, .60, .755), (2.03, .725, .815), (1.76, .775, .860), (1.45, .795, .893), (1.12, .803, .918), (.78, .803, .940), (.38, .811, .951), (-.03, .815, .960), (-.44, .814, .969), (-.85, .810, .980), (-1.24, .800, .992), (-1.62, .782, 1.004), (-1.92, .757, 1.011), (-2.12, .725, 1.014), (-2.26, .68, 1.012), (-2.345, .58, 1.010)]
    pa = [(.47, .745, 1.095), (.16, .685, 1.245)]; rail = [(-.11, .625, 1.355), (-.30, .606, 1.390), (-.50, .600, 1.402), (-.70, .600, 1.398), (-.90, .605, 1.380), (-1.08, .614, 1.346), (-1.25, .634, 1.293)]; pc = [(-1.51, .742, 1.085), (-1.385, .695, 1.185)]
    ridge = {22: (-1.455, .655, 1.222), 23: (-1.62, .695, 1.150), 24: (-1.78, .722, 1.083), 25: (-1.94, .715, 1.050)}
    b = Body(J, H, M, NA, D); b.gbulge = .012; b.build(center, S, pa, rail, pc, ridge=ridge)
    b.set_crease(b.row(5, 0, C), .55); b.set_crease(b.row(3, 3, 12), .25); b.set_crease(b.row(1, 0, C), .4); b.set_crease(b.row(J, 0, H), .35); b.set_crease(b.trow(J), .35)
    return b


# ---------------------------------------------------------------------------------------------- coachwork
from coach import *
import interior as I, rims
from common import *

DLO_TOP = [(.66, .957), (.446, 1.040), (.136, 1.190), (-.135, 1.295), (-.305, 1.332), (-.50, 1.343), (-.70, 1.339), (-.893, 1.319), (-1.065, 1.288), (-1.23, 1.236), (-1.40, 1.150), (-1.515, 1.060)]
DOOR_TOP = [(.90, .905), (.68, .985), (.456, 1.066), (.148, 1.215), (-.123, 1.319), (-.302, 1.358), (-.50, 1.370), (-.70, 1.366), (-.90, 1.347), (-1.075, 1.315), (-1.24, 1.263), (-1.42, 1.177), (-1.565, 1.075)]
B_TOP, B_MID, B_LOW = (-.425, 1.366), (-.405, .95), (-.385, .258)


def outlines():
    o = {}; o["dlo"] = loop([DLO_TOP, [DLO_TOP[-1], (-1.48, 1.022)], [(-1.48, 1.022), (-.40, .980), DLO_TOP[0]]], [.02, .02, .03])
    top_f = [p for p in DOOR_TOP if p[0] > -.41] + [B_TOP]; top_r = [B_TOP] + [p for p in DOOR_TOP if p[0] < -.44]
    o["door_f"] = loop([[(.955, .250), (.972, .50), (.955, .75), DOOR_TOP[0]], top_f, [B_TOP, B_MID, B_LOW], [B_LOW, (.955, .250)]], [.03, .03, .004, .004])
    o["door_r"] = loop([top_r, [DOOR_TOP[-1], (-1.40, .985), (-1.27, .885)], [(-1.27, .885), (-1.10, .755), (-.955, .610), (-.855, .44), (-.815, .262)], [(-.815, .262), B_LOW], [B_LOW, B_MID, B_TOP]], [.004, .035, .06, .03, .004])
    g = offset(o["dlo"], -.014); o["win_f"] = soften(clip_half(clip_half(g, (.505, 1), (-1, -.12)), (-.360, 1), (1, .02)), .018); r = clip_half(g, (-.470, 1), (-1, -.02)); o["win_r"] = soften(clip_half(r, (-1.145, 1), (1, .10)), .018); o["win_q"] = soften(clip_half(r, (-1.178, 1), (-1, -.10)), .018)
    ws = [(.945, 0), (.935, .25), (.895, .50), (.845, .690)]; top = [(.135, 0), (.125, .25), (.095, .42), (.055, .535)]; m = lambda q: [(x, -y) for x, y in q[::-1]]
    o["wind"] = loop([m(ws)[:-1] + ws, [ws[-1], (.62, .672), (.36, .622), top[-1]], (m(top)[:-1] + top)[::-1], [(x, -y) for x, y in [top[-1], (.36, .622), (.62, .672), ws[-1]]]], [.05, .05, .05, .05])
    bt = [(-1.235, 0), (-1.24, .25), (-1.255, .42), (-1.285, .53)]; bb = [(-1.880, 0), (-1.872, .25), (-1.850, .45), (-1.80, .625)]
    o["back"] = loop([(m(bt)[:-1] + bt)[::-1], [(x, -y) for x, y in [bt[-1], (-1.45, .562), (-1.63, .598), bb[-1]]], m(bb)[:-1] + bb, [bb[-1], (-1.63, .598), (-1.45, .562), bt[-1]]], [.05, .05, .05, .05])
    f = [(2.262, 0), (2.250, .25), (2.205, .44), (2.10, .585)]; r = [(1.040, 0), (1.030, .25), (.985, .50), (.915, .730)]
    o["hood"] = loop([m(f)[:-1] + f, [f[-1], (1.92, .665), (1.65, .712), (1.35, .738), (1.10, .748), r[-1]], (m(r)[:-1] + r)[::-1], [(x, -y) for x, y in [r[-1], (1.10, .748), (1.35, .738), (1.65, .712), (1.92, .665), f[-1]]]], [.07, .03, .03, .07])
    return o


def build(id="meridian"):
    c = Car(id, body(), sculpt, tol=(1.0, .0008)); o = outlines(); R45 = yawed(180, 45); FL, RLV = yawed(38), yawed(142); sy = lambda q: [(-a, b) for a, b in q[::-1]]; tup = lambda q: [tuple(p) for p in q]
    for x in WB: arch(c, x, WR, .388, liner_y=.50 if x > 0 else .60, low=.205)
    # ---- bonnet, boot, doors
    h = c.panel(o["hood"], TOP); hp = on_poly(offset(o["hood"], -(GAP / 2 + RL)), TOP); g = h.geo("Car_Paint"); g += h.rim(hp, round_lip(RL, .022), "Car_Paint"); g += h.offset(-.022).flipped().geo("Car_Plastic"); c.add("Hood", g); c.pivot["Hood"] = (1.0, 0, .985)
    lid = tup(c.mix(R45, [("t", -1.985, .0), ("t", -1.98, .25), ("t", -1.965, .50), ("t", -1.945, .640)])); side = tup(c.mix(R45, [("t", -1.945, .640), ("t", -2.12, .635), ("t", -2.29, .615), ("r", .600, .940), ("r", .590, .80), ("r", .575, .640)])); low = tup(c.mix(R45, [("r", .575, .640), ("r", .30, .625), ("r", .0, .622)]))
    boot = loop([sy(lid) + lid[1:], side, low + sy(low)[1:], sy(side)], [.05, .05, .05, .05]); t = c.panel(boot, R45); bp = on_poly(offset(boot, -(GAP / 2 + RL)), R45); c.pivot["Trunk"] = (-1.96, 0, 1.06)
    lv = dict(police=0, taxi=2).get(id); lv = None if lv is None else (lv, .985, -1.225, .262, .945)
    door(c, o["door_f"], o["dlo"], [o["win_f"]], "Door_FL", (.935, .855, .60), beside=o["door_r"], livery=lv); door(c, o["door_r"], o["dlo"], [o["win_r"], o["win_q"]], "Door_RL", (-.42, .855, .60), livery=lv)
    for part, pl in (("Door_FL", "door_f"), ("Door_RL", "door_r")): q = offset(o[pl], -.006); c.add(part, c.molding(offset(o["dlo"], .003), LEFT, "Car_Chrome", .011, .005, closed=True, clip=lambda p, q=q: inside(q, p)))
    handle(c, "Door_FL", -.250, .868); handle(c, "Door_RL", -1.075, .893)
    side_mirror(c, "Door_FL", (.60, .985, 1.035), base=(.60, .985))
    # ---- fixed glass and the scuttle
    pane(c, o["wind"], TOP, inner=clip_half(offset(o["wind"], -.028), (.88, 0), (-1, 0))); pane(c, o["back"], TOP, frit=.035)
    cw = [(1.06, 0), (1.05, .25), (1.005, .50), (.925, .725)]; cf = [(.955, 0), (.945, .25), (.905, .50), (.862, .705)]; m = lambda q: [(x, -y) for x, y in q[::-1]]; cowl = loop([m(cw)[:-1] + cw, [cw[-1], cf[-1]], (m(cf)[:-1] + cf)[::-1], [m([cf[-1]])[0], m([cw[-1]])[0]]], 0); c.sk.cut(cowl, TOP); p_ = c.patch(offset(cowl, .02), TOP, -.012); c.add("Body", p_.geo("Car_Plastic"), p_.offset(-.004).flipped().geo("Car_Plastic"))
    for i in range(9): x = .985 - .004 * i; P, N = c.on(resample(A([(x + .012 - .05 * (y / .7)**2, y) for y in np.linspace(-.62, .62, 20)]), .06), TOP, -.010) if i < 3 else (None, None); P is None or c.add("Body", sweep(P + A([-.018 * i, 0, 0]), [(-.004, 0), (.004, 0), (.002, .004), (-.002, .004)], "Car_Plastic", up=N))
    wipers(c, TOP, [((.985, .50), (.895, .50), (.915, -.08)), ((.995, -.08), (.905, -.12), (.850, -.66))])
    # ---- nose
    gr = [(-.36, .468), (.36, .468)]; grille = loop([[(-.36, .468), (0, .462), (.36, .468)], [(.36, .468), (.445, .560), (.485, .655)], [(.485, .655), (0, .668), (-.485, .655)], [(-.485, .655), (-.445, .560), (-.36, .468)]], [.03, .03, .03, .03]); c.grille(grille, FRONT, .055, "Car_Chrome", .014, .007)
    c.slats(grille, FRONT, [[(-.5, z), (.5, z)] for z in (.492, .520, .548, .576, .604, .632)], [(-.010, -.004), (.010, -.002), (.010, .002), (-.010, .004)][::1], "Car_Trim", .018); c.slats(grille, FRONT, [[(-.5, z), (.5, z)] for z in (.492, .520, .548, .576, .604, .632)], [(-.0015, .0035), (.0015, .0035), (.0015, .006), (-.0015, .006)], "Car_Chrome", .018)
    mark_h = [[(-.95, -.10), (-.35, .35), (.0, .80), (.10, .30), (-.10, -.05), (-.55, -.18)], [(.95, .10), (.35, -.35), (.0, -.80), (-.10, -.30), (.10, .05), (.55, .18)]]; c.addw("Body", c.mark(mark_h, (0, .565), FRONT, .040, base="Car_Trim"))
    low_in = loop([[(-.60, .232), (0, .226), (.60, .232)], [(.60, .232), (.545, .338)], [(.545, .338), (0, .342), (-.545, .338)], [(-.545, .338), (-.60, .232)]], .022); c.grille(low_in, FRONT, .06); c.mesh_grille(low_in, FRONT, .030, .0022, .022, ratio=.62)
    fog = loop([[tuple(p)] for p in []] or [[a, b] for a, b in zip(*(lambda q: (q, q[1:] + q[:1]))(tup(c.mix(FL, [("f", .675, .238), ("f", .80, .262), ("s", 2.06, .330), ("s", 2.075, .425), ("f", .78, .435), ("f", .70, .345)]))))], .018); L = c.lamp(fog, FL, .05, lens="Car_LensClear", squeeze=.9, floor="Car_Plastic"); q = c.mix(FL, [("f", .765, .315)])[0]; L.projector(q[0], q[1], .026, .020, axis=(1, .25, 0)); L.guide(resample(A(c.mix(FL, [("f", .715, .345), ("f", .775, .418), ("s", 2.10, .410)])), .02), "Car_LightTurnL", .008, .006, .010)
    lp = tup(c.mix(FL, [("f", .530, .598), ("f", .68, .600), ("f", .80, .620), ("s", 2.02, .660), ("s", 1.875, .722), ("s", 2.00, .728), ("f", .74, .703), ("f", .64, .682), ("f", .525, .660)])); lamp = loop([lp[0:5], lp[4:9], [lp[8], lp[0]]], [.012, .010, .012]); L = c.lamp(lamp, FL, .085)
    for (y, z), r in (((.615, .642), .024), ((.715, .655), .025)): q = c.mix(FL, [("f", y, z)])[0]; p = L.projector(q[0], q[1], r, .030, axis=(1, .10, -.02)); c.data["head_lights"].append([*A(p).round(3)])
    inn = offset(lamp, -.011); idx = [i for i, p in enumerate(inn)]; ga = tup(c.mix(FL, [("f", .540, .611), ("f", .68, .613), ("f", .80, .633), ("s", 2.02, .672), ("s", 1.925, .716)])); L.guide(resample(crom(ga, 8), .02), "Car_LightHead", .009, .008, .010); ga = tup(c.mix(FL, [("s", 1.945, .716), ("s", 2.03, .712), ("f", .77, .698), ("f", .72, .690)])); L.guide(resample(crom(ga, 8), .02), "Car_LightTurnL", .008, .008, .010); c.data["turn_lights"].append([2.10, .80, .70, "left"])
    # ---- tail: lid lamps and body lamps form one band
    band = loop([[(-.560, .800), (0, .806), (.560, .800)], [(.560, .800), (.566, .895)], [(.566, .895), (0, .905), (-.566, .895)], [(-.566, .895), (-.560, .800)]], .012); L = c.lamp(band, REAR, .045, lens="Car_LensRed", host=t, part="Trunk", squeeze=.96); L.guide([(y, .822) for y in np.linspace(-.545, .545, 40)], "Car_LightTail", .010, .008, .012); L.guide([(y, .882) for y in np.linspace(-.545, .545, 40)], "Car_LightTail", .010, .008, .012)
    for y in np.linspace(.28, .54, 7): L.plate(loop([[(y - .015, .838), (y + .015, .838)], [(y + .015, .838), (y + .015, .866)], [(y + .015, .866), (y - .015, .866)], [(y - .015, .866), (y - .015, .838)]], .004), "Car_LightBrake", .016)
    tl = tup(c.mix(RLV, [("r", .612, .800), ("r", .74, .800), ("s", -2.30, .806), ("s", -2.10, .850), ("s", -1.985, .912), ("s", -2.13, .928), ("s", -2.30, .912), ("r", .70, .899), ("r", .616, .895)])); tail = loop([tl[0:5], tl[4:9], [tl[8], tl[0]]], [.010, .012, .010]); L = c.lamp(tail, RLV, .055, lens="Car_LensRed", squeeze=.92)
    for a, b in ((("r", .625, .822), ("r", .74, .822)), (("r", .625, .882), ("r", .74, .882))): z = a[2]; ga = c.mix(RLV, [a, b, ("s", -2.30, z + (.006 if z < .85 else .012)), ("s", -2.14, z + (.035 if z < .85 else .028))]); L.guide(resample(crom(ga, 8), .02), "Car_LightTail", .010, .008, .012)
    ga = c.mix(RLV, [("r", .64, .852), ("r", .73, .852)]); L.guide(resample(A(ga), .02), "Car_LightBrake", .026, .006, .016); ga = c.mix(RLV, [("s", -2.33, .858), ("s", -2.20, .880)]); L.guide(resample(A(ga), .02), "Car_LightTurnL", .022, .006, .014); c.data["tail_lights"].append([-2.40, .70, .85]); c.data["turn_lights"].append([-2.30, .80, .86, "left"])
    # lid sheet with a plate recess
    rec = loop([[(-.205, .640), (.205, .640)], [(.205, .640), (.225, .782)], [(.225, .782), (-.225, .782)], [(-.225, .782), (-.205, .640)]], .018); t.cut(rec, REAR); g = t.rim(on_poly(rec, REAR), [(0, 0, 0), (.003, .001, 45), (.004, .004, 90), (.004, .022, 90)], "Car_Paint"); g += c.patch(offset(rec, .004), REAR, -.022).geo("Car_Paint"); g += t.geo("Car_Paint"); g += t.rim(bp, round_lip(RL, .022), "Car_Paint"); g += t.offset(-.022).flipped().geo("Car_Plastic"); c.add("Trunk", g); plate(c, id, REAR, (0, .708), "Trunk", off=-.010)
    P, N = c.on([(y, .790) for y in np.linspace(-.22, .22, 9)], REAR, .002); c.addw("Trunk", sweep(P, I.rbox2(.020, .016, .005, 2), "Car_Chrome", up=N)); c.addw("Trunk", c.text(dict(police="PATROL").get(id, "MERIDIAN"), .040 if id != "police" else .034, (-.385, .742), REAR, space=1.25 if id != "police" else 1.05)); c.addw("Trunk", c.mark(mark_h, (0, .948), REAR, .034))
    dif = loop([[(-.66, .300), (0, .292), (.66, .300)], [(.66, .300), (.60, .425)], [(.60, .425), (0, .432), (-.60, .425)], [(-.60, .425), (-.66, .300)]], .03); c.sk.cut(dif, REAR); c.add("Body", c.sk.rim(on_poly(dif, REAR), round_lip(.003, .012), "Car_Paint"), c.patch(offset(dif, .008), REAR, -.010).geo("Car_Plastic"))
    for y in (.12, .24, .36): P, N = c.on([(y, .305), (y, .40)], REAR, -.012); c.add("Body", box((.07, .008, .095), tuple(P.mean(0)), "Car_Plastic", .003, 1))
    rf = loop([[(.40, .455), (.56, .455)], [(.56, .455), (.56, .478)], [(.56, .478), (.40, .478)], [(.40, .478), (.40, .455)]], .008); L = c.lamp(rf, REAR, .02, lens="Car_LensRed", squeeze=.98); L.plate(offset(rf, -.004), "Car_LightReverse", .010); c.data["reverse_lights"].append([-2.43, .48, .466])
    # ---- joints, sill, flap, plate in front
    c.groove([(1.985, .664), (1.925, .60), (1.868, .52)], LEFT); c.groove([(-1.700, .520), (-1.80, .62), (-1.95, .72), (-2.08, .800), (-2.12, .842)], LEFT); c.ring_groove(outline([(-1.70, .845, .02), (-1.55, .845, .02), (-1.55, .965, .02), (-1.70, .965, .02)]), RIGHT, sk=None) if False else None
    sill = loop([[(1.145, .205), (-.945, .205)], [(-.945, .205), (-.92, .236)], [(-.92, .236), (1.12, .232)], [(1.12, .232), (1.145, .205)]], .004); c.sk.cut(sill, LEFT, facing=-.3); c.add("Body", c.sk.rim(on_poly(sill, LEFT), round_lip(.002, .01), "Car_Paint"), c.patch(offset(sill, .004), LEFT, -.006, facing=-.3).geo("Car_Plastic"))
    plate(c, id, FRONT, (0, .392), off=.010); antenna(c, -1.12); c.addw("Body", c.text("SV", .001, (0, .4), FRONT) if False else None)
    # ---- inside
    inner_shell(c, low_x=(-1.9, 1.0)); kick(c, .95, .24, .82, front=.24); pillar(c); cabin(c); underbody(c, 2.04, -2.20, .80, wb=WB, exhaust=((-.50, .345), (.50, .345)), tips="flat", r=.030, zr=.30)
    for sx, d in ((1, 1), ): c.add("Door_FL", box((.05, .02, .09), (.915, .84, .45), "Car_Disc", .004, 1), box((.05, .02, .09), (.915, .84, .78), "Car_Disc", .004, 1))
    wheels = [(WB[0], .795, WR, 1), (WB[0], -.795, WR, 1), (WB[1], .80, WR, 0), (WB[1], -.80, WR, 0)]; w, cal = rims.ALL[id if id in rims.ALL else "meridian"](); steer = ((.385, .37, .905), 24); seats = [(-.14, .37, .485), (-.14, -.37, .485), (-.98, .36, .50), (-.98, -.36, .50)]
    if id == "police": police(c)
    if id == "taxi": taxi(c)
    parts = c.finish(); parts["SteeringWheel"] = I.steering_wheel(.185).moved(M=I.wheel_matrix((0, 0, 0), 0))
    return c, parts, w, cal, wheels, seats, steer, dict(W=.225, R=WR, extra=dict(belt=0.96, hood_cam=dict(p=[.55, 0, 1.18]), driver_cam=dict(p=[-.22, -.37, 1.17])))


def pillar(c, x=(-.425, -.405, -.385), z=(1.355, .95, .27), dy=.045):
    """The post between the doors, seat belt loop."""
    pts = [(x[0], z[0]), (x[1], z[1]), (x[2], .60), (x[2], z[2])]; P, N = c.on(pts, LEFT); P = P - N * A([[.030], [.045], [.095], [.10]]); X = resample(crom(P, 8), .06); c.add("Body", sweep(X, I.rbox2(.095, .040, .010, 2), "Car_Trim", up=(0, 1, 0))); c.add("Body", box((.05, .02, .09), tuple(P[1] + A([.02, .005, -.0])), "Car_Plastic", .006, 1))


def cabin(c):
    a = lambda *g: c.add("Interior", *g); w = lambda *g: c.addw("Interior", *g)
    w(I.dash(x=.585, z=.875, width=1.44, yd=.37, back=.95, zb=.955)); w(I.column((.385, .37, .905), 24)); w(I.console(.62, -.38, .555, .27, .19)); a(I.floorpan(1.02, -1.25, .80, .245, .13, (.72, 1.02, .72), (-.62, .05)) if False else None); w(I.floorpan(1.02, -1.30, .81, .245, .13, (.72, 1.02, .72), (-.62, .05))); w(I.pedals(.74, .36, .36))
    a(I.seat("road", 22, .52).moved((-.14, .37, .485))); w(I.bench(1.16, 25).moved((-.98, 0, .50)))
    a(I.belt([(-.43, .705, 1.10), (-.36, .60, 1.03), (-.27, .50, .86), (-.17, .26, .60)])); w(I.mirror_inside((.32, 0, 1.285))); a(I.visor(-.03, .32, 1.330, -10)); a(I.belt([(-1.24, .52, 1.10), (-1.12, .46, .95), (-1.02, .20, .62)]))
    g = Geo(); P = A([[(-1.24 - .60 * t, y, 1.035 + .015 * t + .0 * abs(y)) for y in np.linspace(-.66, .66, 5)] for t in np.linspace(0, 1, 4)]); g += grid(P, "Car_Carpet", 40); f = g.F[0]; V = g.V[0]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] < 0: g = grid(P, "Car_Carpet", 40, flip=True)
    w(g); a(box((.42, .05, .42), (-1.02, .605, .50), "Car_Interior", .01, 1)); w(box((.03, 1.42, .82), (-1.30, 0, .64), "Car_Carpet", .0, 1, (0, -16, 0)))
    w(box((.04, .30, .035), (-1.62, 0, 1.065), "Car_LightBrake", .008, 1))
    I.door_card(c, "Door_FL", .84, -.36, .955, .28); I.door_card(c, "Door_RL", -.46, -.86, .965, .28, speaker=False, handle_x=-.56)
    # boot tub and engine lid
    w(box((.92, 1.02, .02), (-1.86, 0, .42), "Car_Carpet", 0)); a(box((.92, .02, .55), (-1.86, .52, .68), "Car_Carpet", 0)); w(box((.03, 1.06, .42), (-2.32, 0, .58), "Car_Plastic", 0))
    w(I.pillow((.62, .80, .16), (1.48, 0, .72), "Car_Plastic", hold=.3, levels=2)); w(box((1.1, .90, .03), (1.52, 0, .50), "Car_Plastic", 0)); w(box((.30, .18, .20), (1.75, .46, .68), "Car_Trim", .01, 1)); w(I.pillow((.24, .22, .16), (1.72, -.46, .70), "Car_Plastic")); w(tube(crom([(1.95, -.40, .72), (1.80, -.20, .80), (1.60, -.05, .80)], 6), .035, "Car_Rubber", 10)); w(box((.02, .90, .28), (2.17, 0, .52), "Car_Plastic", 0)); w(c.text("HALCYON 2.5", .06, None, None, P=(1.48, 0, .802), N=(0, 0, 1), up=(1, 0, 0)))


PAINTS = dict(meridian={"Car_Paint": "7a1420"}, police={"Car_Paint": "0d1424"}, taxi={"Car_Paint": "f7ba14"})


def police(c):
    b = lambda *g: c.addw("Body", *g); z = float(c.on([(-.36, 0)], TOP)[0][0][2])
    # light bar
    b(I.pillow((.30, 1.16, .030), (-.36, 0, z + .050), "Car_Trim", hold=.3, levels=2)); b(I.pillow((.20, .20, .075), (-.36, 0, z + .090), "Car_Trim", hold=.34, levels=2)); c.addw("Glass", I.pillow((.27, .47, .078), (-.36, .345, z + .098), "Car_LensRed", hold=.34, levels=2)); c.addw("Glass", I.pillow((.27, .47, .078), (-.36, -.345, z + .098), "Car_LensBlue", hold=.34, levels=2))
    for s, m in ((1, "Car_Siren_R"), (-1, "Car_Siren_B")):
        for i in range(4):
            y = s * (.165 + .11 * i)
            for x, d in ((-.265, 1), (-.455, -1)): b(I.panel2(I.rbox2(.085, .040, .008), I.basis((x, y, z + .098), (d, 0, 0)), m, .012, .003)); b(I.panel2(I.rbox2(.10, .052, .010), I.basis((x - d * .004, y, z + .098), (d, 0, 0)), "Car_Chrome", .012, .002))
        b(box((.10, .02, .06), (-.36, s * .555, z + .026), "Car_Trim", .004, 1)); c.data.setdefault("siren", []).append([-.36, s * .33, round(z + .10, 3)])
        P, N = c.on([(-.36, s * .52)], TOP); b(box((.09, .05, .05), (-.36, s * .50, P[0][2] + .012), "Car_Trim", .006, 1))
    # push bar
    X = 2.475; U = lambda y: [(X - .10, y, .285), (X - .015, y, .32), (X + .025, y, .42), (X + .030, y, .60), (X - .02, y, .725)]
    for y in (.265, -.265): b(sweep(resample(crom(U(y), 6), .05), [(-.022, -.012), (.022, -.012), (.022, .012), (-.022, .012)], "Car_Plastic", up=(0, 1, 0), angle=30)); b(box((.24, .035, .05), (X - .13, y, .345), "Car_Plastic", .006, 1))
    b(tube(crom([(X - .10, -.60, .54), (X - .02, -.46, .54), (X + .035, -.26, .54), (X + .035, .26, .54), (X - .02, .46, .54), (X - .10, .60, .54)], 5), .021, "Car_Plastic", 12)); b(tube([(X - .012, -.265, .71), (X - .012, .265, .71)], .017, "Car_Plastic", 12)); b(I.pillow((.030, .50, .085), (X + .042, 0, .43), "Car_Plastic", hold=.3)); b(box((.012, .40, .035), (X + .060, 0, .43), "Car_Rubber", .003, 1))
    for y, m in ((.13, "Car_Siren_R"), (-.13, "Car_Siren_B")): b(I.panel2(I.rbox2(.14, .035, .010), I.basis((X + .050, y, .625), (1, 0, 0)), m, .02, .003)); b(I.panel2(I.rbox2(.155, .048, .012), I.basis((X + .046, y, .625), (1, 0, 0)), "Car_Trim", .03, .003))
    b(box((.02, .53, .012), (X + .025, 0, .60), "Car_Plastic", .002, 1))
    # spot lamp on the pillar, aerials
    P, N = c.on([(.60, 1.03)], LEFT); p = P[0] + N[0] * .055 + A([.03, 0, .03]); b(tube([P[0], P[0] + N[0] * .03, p], .010, "Car_Chrome", 8)); ax = I.basis(p, (1, .05, .02)); b(lathe([(.0, -.075), (.040, -.062), (.062, -.030), (.068, .012), (.064, .018), (.058, .014)], "Car_Chrome", 32, "z").moved(M=ax)); b(lathe([(0, .012), (.058, .012)], "Car_LightHead", 28, "z").moved(M=ax))
    for x, y in ((-2.05, .42), (-2.05, -.42)): q = c.on([(x, y)], TOP)[0][0]; c.addw("Trunk", lathe([(.0, .035), (.010, .032), (.018, .010), (.022, -.004)], "Car_Trim", 16, "z").moved(tuple(q))); c.addw("Trunk", tube([q, q + A([-.05, 0, .42])], [.0022, .0012], "Car_Plastic", 6))
    # inside: partition, laptop, radio
    i = lambda *g: c.addw("Interior", *g); i(tube(crom([(-.50, -.66, .55), (-.53, -.64, .95), (-.56, -.50, 1.30), (-.56, 0, 1.345), (-.56, .50, 1.30), (-.53, .64, .95), (-.50, .66, .55)], 6), .016, "Car_Plastic", 8)); i(tube([(-.53, -.64, .92), (-.53, .64, .92)], .014, "Car_Plastic", 8))
    for y in np.linspace(-.54, .54, 13): i(tube([(-.53, y, .92), (-.555, y, 1.31 - .10 * abs(y / .6)**3)], .004, "Car_Disc", 5))
    i(box((.03, 1.24, .42), (-.52, 0, .70), "Car_Plastic", .005, 1)); i(tube([(.36, -.06, .56), (.36, -.08, .78)], .014, "Car_Plastic", 8)); i(box((.22, .30, .022), (.33, -.09, .80), "Car_Plastic", .005, 1, (0, 0, 12))); M = I.basis((.455, -.105, .905), (-1, .22, .30)); i(I.panel2(I.rbox2(.30, .20, .012), M, "Car_Trim", .014, .003)); i(I.panel2(I.rbox2(.27, .165, .004), M @ Matrix.Translation((0, 0, .0008)), "Car_Dash", .001, .0004, uv=(0, 0, 1, .5)))


def taxi(c):
    z = float(c.on([(-.30, 0)], TOP)[0][0][2]); b = lambda *g: c.addw("Body", *g); b(I.pillow((.26, .60, .028), (-.30, 0, z + .022), "Car_Trim", hold=.32, levels=2)); fn = lambda u, v, w: (u * (.105 if w < 0 else .070), v * (.27 if w < 0 else .235), w * .080); b(subbox((1, 1, 1), (-.30, 0, z + .112), "Car_TaxiSign", (1, 2, 1), .30, levels=2, fn=fn))
    for d in (1, -1): n = unit(A([d, 0, .22])); b(c.text("TAXI", .135, None, None, "Car_Trim", .004, P=(-.30 + d * .0885, 0, z + .108), N=n, space=1.15, bold=.004))
    i = lambda *g: c.addw("Interior", *g); M = I.basis((.560, -.02, 1.005), (-1, .10, .20)); i(I.panel2(I.rbox2(.17, .06, .008), M, "Car_Trim", .05, .003)); i(c.text("8.40", .040, None, None, "Car_LightBrake", .001, P=tuple(A(M.translation) + unit(A([-1, .10, .20])) * .001), N=(-1, .10, .20)))
    i(I.panel2(I.rbox2(.26, .17, .01), I.basis((-.345, -.37, .96), (-1, 0, .3)), "Car_Trim", .01, .002)); i(box((.02, .16, .10), (.50, -.52, .965), "Car_Paint", .004, 1, (0, -20, 0)))
