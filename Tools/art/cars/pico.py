"""Lumo Pico: friendly little three-door hatchback with round lamps and a white roof."""
from carkit import *
from coach import *
import interior as I, rims
from common import *

J, H, M, NA, D = 7, 5, 6, 3, 0
WB = (1.17, -1.21); WR = .288
PAINTS = dict(pico={"Car_Paint": "56b3ae", "Car_Paint2": "f3efe4"})


def sculpt(V): return flare(V, [(WB[0], WR), (WB[1], WR)], .345, .024, .115, .60, .12)


def body():
    center = [(1.60, .195), (1.73, .205), (1.795, .27), (1.825, .37), (1.83, .47), (1.815, .575), (1.775, .685), (1.675, .785),
              (1.52, .850), (1.36, .898), (1.20, .932), (1.05, .955), (.92, .972),
              (.68, 1.150), (.44, 1.312), (.20, 1.432),
              (.0, 1.482), (-.26, 1.506), (-.54, 1.510), (-.82, 1.502), (-1.10, 1.478), (-1.35, 1.430),
              (-1.51, 1.310), (-1.605, 1.150), (-1.675, 1.015),
              (-1.745, .905), (-1.79, .79), (-1.81, .67), (-1.82, .55), (-1.82, .43), (-1.79, .31), (-1.64, .255)]
    X = [1.755, 1.62, 1.42, 1.17, .95, .72, .40, .02, -.40, -.86, -1.40, -1.71]; W = [.53, .70, .785, .812, .810, .805, .803, .803, .806, .812, .790, .55]
    ins = {0: kn(c0=.18, c2=.11, c10=.11, c11=.17), 1: kn(c0=.07, c2=.035, c10=.035, c11=.05), 2: kn(c0=.02, c3=.012, c10=.012, c11=.01), 3: kn(c0=0, c3=0, c11=0), 4: kn(c0=0, c3=.004, c7=.010, c11=0), 5: kn(c0=.0, c3=0, c11=0), 6: kn(c0=.03, c3=.026, c11=.02)}
    zx = lambda *v: pchip([1.76, 1.17, 0, -1.2, -1.75], v)
    Z = {0: zx(.195, .20, .20, .20, .255), 1: zx(.205, .215, .215, .22, .31), 2: zx(.27, .29, .295, .305, .43), 3: zx(.37, .41, .42, .43, .55), 4: zx(.47, .54, .56, .58, .67), 5: zx(.575, .665, .71, .735, .79), 6: zx(.685, .775, .815, .84, .905)}
    top = [(1.62, .55, .772), (1.49, .655, .835), (1.33, .702, .880), (1.14, .716, .908), (.93, .718, .925), (.70, .718, .938), (.38, .724, .948), (.0, .728, .958), (-.42, .728, .970), (-.87, .722, .984), (-1.36, .695, 1.000), (-1.625, .53, 1.008)]
    pa = [(.485, .675, 1.105), (.27, .628, 1.262)]; rail = [(.055, .588, 1.385), (-.14, .577, 1.422), (-.39, .574, 1.438), (-.65, .574, 1.436), (-.92, .572, 1.422), (-1.18, .560, 1.394), (-1.395, .495, 1.350)]; pc = [(-1.585, .530, 1.125), (-1.520, .522, 1.245)]
    b = body_from(J, H, M, NA, D, center, X, W, ins, Z, top, pa, rail, pc, {}, .012, crown=2.4)
    b.set_crease(b.row(5, 0, 11), .28); b.set_crease(b.row(1, 0, 11), .4); b.set_crease(b.row(J, 0, H), .3); b.set_crease(b.trow(J), .2); return b


def build(id="pico"):
    c = Car(id, body(), sculpt, tol=(1.0, .0008)); FL, RLV = yawed(26), yawed(152); tup = lambda q: [tuple(p) for p in q]
    for x in WB: arch(c, x, WR, .336, liner_y=.42 if x > 0 else .50, lip=.007, low=.215)
    f = [(1.655, 0), (1.645, .22), (1.60, .40), (1.52, .515)]; r = [(.985, 0), (.978, .22), (.945, .45), (.890, .640)]; hood = symloop(f, [f[-1], (1.38, .600), (1.15, .645), r[-1]], r, (.05, .02)); t, done = lid(c, hood, TOP, "Hood", (.95, 0, .965)); done()
    wind = symloop([(.880, 0), (.872, .25), (.835, .46), (.775, .612)], [(.775, .612), (.56, .590), (.36, .556), (.150, .505)], [(.245, 0), (.238, .20), (.210, .38), (.150, .505)], (.05, .05)); pane(c, wind, TOP, inner=clip_half(offset(wind, -.026), (.83, 0), (-1, 0)))
    scuttle(c, [(1.005, 0), (.996, .22), (.962, .45), (.898, .650)], [(.890, 0), (.882, .25), (.845, .46), (.790, .600)]); wipers(c, TOP, [((.930, .42), (.852, .42), (.872, -.06)), ((.945, -.08), (.866, -.12), (.800, -.56))])
    # ---- door, side windows
    dt = [(.690, .912), (.546, 1.008), (.440, 1.091), (.335, 1.170), (.230, 1.246), (.128, 1.310), (.055, 1.345), (-.11, 1.377), (-.232, 1.388), (-.365, 1.394)]; dl = [(.595, .957), (.52, .994), (.424, 1.066), (.318, 1.146), (.212, 1.221), (.108, 1.286), (.030, 1.322), (-.11, 1.351), (-.36, 1.367), (-.634, 1.366), (-.90, 1.352), (-1.11, 1.322), (-1.285, 1.225), (-1.365, 1.055)]
    dlo = loop([dl, [dl[-1], (-1.335, 1.018)], [(-1.335, 1.018), (-.40, .982), dl[0]]], [.02, .02, .03]); rear = [(-.365, 1.394), (-.385, .97), (-.400, .62), (-.375, .235)]
    df = loop([[(.765, .235), (.790, .46), (.780, .70), dt[0]], dt, rear, [rear[-1], (.765, .235)]], [.04, .03, .004, .04]); g = offset(dlo, -.012); wf = soften(clip_half(clip_half(g, (.440, 1), (-1, -.15)), (-.330, 1), (1, .02)), .018); wq = soften(clip_half(g, (-.430, 1), (-1, -.02)), .022)
    door(c, df, dlo, [wf], "Door_FL", (.75, .75, .55)); quarter(c, dlo, [wq])
    qd = offset(df, -.006); c.add("Door_FL", c.molding(offset(dlo, .002), LEFT, "Car_Chrome", .010, .005, closed=True, clip=lambda p: inside(qd, p))); qb = offset(df, .006); c.add("Body", c.molding(offset(dlo, .002), LEFT, "Car_Chrome", .010, .005, closed=True, clip=lambda p: ~inside(qb, p)))
    handle(c, "Door_FL", -.225, .868, .16, "Car_Chrome", "Car_Chrome"); side_mirror(c, "Door_FL", (.545, .865, 1.035), size=(.11, .185, .135), base=(.55, .985), mat="Car_Paint2", low="Car_Trim")
    # ---- face
    ang = np.linspace(0, 2 * math.pi, 41)[:-1]
    def ring(view, p, r, k=1.0): a, b = c.mix(view, [p])[0]; return A([(a + r * math.cos(t), b + r * k * math.sin(t)) for t in ang]), a, b
    q, a, b_ = ring(FL, ("f", .505, .640), .098); L = c.lamp(q, FL, .080, bucket="Car_Trim", squeeze=.80); P, N = c.on(offset(q, .006), FL); c.add("Body", border(P, N, [(-.008, .004, -90), (-.007, -.004, -50), (0, -.008, 0), (.007, -.004, 50), (.008, .004, 90)], "Car_Chrome")); L.guide(offset(q, -.014), "Car_LightHead", .009, .008, .012, closed=True); p = L.projector(a, b_, .040, .045, axis=(1, .12, -.02)); c.data["head_lights"].append([*A(p).round(3)])
    for t in (35, 145, 215, 325): L.projector(a + .062 * math.cos(rad(t)), b_ + .062 * math.sin(rad(t)), .008, .035, ring="Car_Trim", seg=12, axis=(1, .12, 0))
    q, a, b_ = ring(FL, ("f", .600, .455), .034); L = c.lamp(q, FL, .035, squeeze=.9); L.plate(offset(q, -.006), "Car_LightTurnL", .012); c.data["turn_lights"].append([1.72, .62, .455, "left"]); P, N = c.on(offset(q, .004), FL); c.add("Body", border(P, N, [(-.005, .003, -90), (0, -.004, 0), (.005, .003, 90)], "Car_Chrome"))
    P, N = c.on(resample(A([(-.385, .640), (0, .640), (.385, .640)]), .04), FRONT); c.addw("Body", border(P, N, [(-.007, .002, -90), (-.006, -.006, -40), (.006, -.006, 40), (.007, .002, 90)], "Car_Chrome", open_path=True)); sun = [A([(.46 * math.cos(t), .46 * math.sin(t)) for t in ang[::2]])] + [A([(.62 * math.cos(t - .16), .62 * math.sin(t - .16)), (.95 * math.cos(t), .95 * math.sin(t)), (.62 * math.cos(t + .16), .62 * math.sin(t + .16))]) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]; c.addw("Body", c.mark(sun, (0, .640), FRONT, .040, base="Car_Trim"))
    smile = loop([[(-.470, .400), (-.30, .345), (0, .325), (.30, .345), (.470, .400)], [(.470, .400), (.445, .262)], [(.445, .262), (0, .238), (-.445, .262)], [(-.445, .262), (-.470, .400)]], [.03, .03, .03, .03]); c.grille(smile, FRONT, .06, "Car_Chrome", .010, .005); c.mesh_grille(smile, FRONT, .034, .0024, .022, ratio=.75); plate(c, id, FRONT, (0, .452), off=.010)
    # ---- hatch
    gate = symloop([(0, .545), (.42, .555)], [(.42, .555), (.500, .72), (.515, .98), (.505, 1.20), (.455, 1.365)], [(0, 1.420), (.25, 1.412), (.455, 1.365)], (.06, .06), axis=0); t, done = lid(c, gate, REAR, "Trunk", (-1.37, 0, 1.43), .03); bw = symloop([(0, 1.030), (.30, 1.030), (.440, 1.045)], [(.440, 1.045), (.432, 1.20), (.385, 1.325)], [(0, 1.360), (.25, 1.350), (.385, 1.325)], .045, axis=0); o = offset(bw, .003); t.cut(o, REAR); c.add("Trunk", t.rim(on_poly(o, REAR), [(0, 0, 0), (.0018, .0006, 45), (.0025, .003, 90), (.0025, .030, 90)], "Car_Trim")); pane(c, bw, REAR, "Trunk", .028, opening=False); done("Car_Interior")
    q, a, b_ = ring(RLV, ("r", .600, .800), .070, 1.45); L = c.lamp(q, RLV, .045, lens="Car_LensRed", squeeze=.88); P, N = c.on(offset(q, .005), RLV); c.add("Body", border(P, N, [(-.006, .003, -90), (0, -.006, 0), (.006, .003, 90)], "Car_Chrome")); L.guide(offset(q, -.013), "Car_LightTail", .010, .008, .010, closed=True); L.plate(A([(a + .036 * math.cos(t), b_ + .030 + .034 * math.sin(t)) for t in ang[::2]]), "Car_LightBrake", .018); L.plate(A([(a + .028 * math.cos(t), b_ - .036 + .022 * math.sin(t)) for t in ang[::2]]), "Car_LightTurnL", .018); c.data["tail_lights"].append([-1.72, .60, .82]); c.data["turn_lights"].append([-1.73, .60, .76, "left"])
    plate(c, id, REAR, (0, .705), "Trunk", off=.006); P, N = c.on([(y, .800) for y in np.linspace(-.18, .18, 7)], REAR, .004); c.addw("Trunk", sweep(P, I.rbox2(.022, .020, .007, 2), "Car_Chrome", up=N)); c.addw("Trunk", c.text("PICO", .050, (-.30, .910), REAR, "Car_Trim", space=1.25)); c.addw("Trunk", c.mark(sun, (0, .915), REAR, .034, base="Car_Trim")); c.addw("Trunk", c.text("LUMO", .040, (.30, .910), REAR, "Car_Trim", space=1.3))
    wx = [(-1.30, 0), (-1.31, .30), (-1.32, .47)]; X = [(-1.405, y, 1.424 - .035 * (y / .5)**2) for y in np.linspace(-.50, .50, 11)]; c.addw("Trunk", sweep(X, [(-.055, -.010), (.050, .004), (.055, .012), (.045, .016), (-.055, .010)], "Car_Paint2", up=(0, 0, 1), angle=40)); c.addw("Trunk", box((.02, .24, .014), (-1.452, 0, 1.406), "Car_LightBrake", .003, 1))
    P, N = c.on([(0, 1.055), (.03, 1.075), (-.28, 1.085)], REAR, .012); c.addw("Trunk", lathe([(0, .020), (.018, .018), (.022, 0)], "Car_Plastic", 16, "z").moved(M=I.basis(P[0] - N[0] * .012, N[0]))); c.addw("Trunk", sweep([P[0] + N[0] * .008, P[1] + N[1] * .004, P[2]], [(-.007, -.003), (.007, -.003), (.005, .005), (-.005, .005)], "Car_Plastic", up=N[0]))
    dif = symloop([(0, .268), (.50, .285)], [(.50, .285), (.47, .400)], [(0, .410), (.47, .400)], .04, axis=0); c.sk.cut(dif, REAR); c.add("Body", c.sk.rim(on_poly(dif, REAR), round_lip(.003, .012), "Car_Paint"), c.patch(offset(dif, .008), REAR, -.010).geo("Car_Plastic")); rf = poly([(.33, .330), (.42, .330), (.42, .365), (.33, .365)], .010); L = c.lamp(rf, REAR, .02, lens="Car_LensClear") if False else None; M_ = I.basis(c.on([(.375, .345)], REAR, -.002)[0][0], (-1, 0, 0)); c.add("Body", I.panel2(I.rbox2(.10, .034, .012), M_, "Car_LightReverse", .012, .003)); c.data["reverse_lights"].append([-1.82, .375, .345])
    sill = loop([[(.825, .225), (-.865, .225)], [(-.865, .225), (-.85, .262)], [(-.85, .262), (.81, .262)], [(.81, .262), (.825, .225)]], .004); c.sk.cut(sill, LEFT, facing=-.3); c.add("Body", c.patch(offset(sill, .004), LEFT, .002, facing=-.3).geo("Car_Plastic")); c.groove([(1.46, .50), (1.50, .62), (1.52, .73)], LEFT); c.groove([(-1.50, .46), (-1.58, .60), (-1.60, .68)], LEFT); antenna(c, -1.12, "Car_Paint2")
    # ---- white roof, inside
    c.two = 1.352; inner_shell(c, belt=.99, low_x=(-1.8, .95)); kick(c, .77, .23, .90, .115, .10, .20)
    X = resample(crom([(-.375, .548, 1.375), (-.385, .665, .97), (-.40, .70, .62), (-.38, .695, .25)], 8), .07); c.add("Body", sweep(X, I.rbox2(.09, .040, .010, 2), "Car_Trim", up=(0, 1, 0))); g = lambda *q: c.addw("Interior", *q); h = lambda *q: c.add("Interior", *q)
    g(I.dash(x=.505, z=.885, width=1.30, yd=.33, back=.86, zb=.955, drop=.30, band="Car_Paint")); g(I.column((.315, .33, .905), 27)); g(I.console(.54, -.30, .50, .24, .17)); g(I.floorpan(.92, -1.22, .70, .235, .10, (.62, .90, .66), (-.55, .06))); g(I.pedals(.64, .33, .35))
    h(I.seat("road", 20, .47, height=.58).moved((-.10, .33, .495))); g(I.bench(1.00, 22, height=.52, rests=2).moved((-.83, 0, .53))); h(box((.44, .10, .40), (-.95, .57, .52), "Car_Interior", .01, 1)); h(I.belt([(-.42, .60, 1.10), (-.36, .52, 1.02), (-.26, .44, .86), (-.14, .24, .60)])); g(I.mirror_inside((.235, 0, 1.33))); h(I.visor(.05, .30, 1.375, -16, .30)); g(box((.03, 1.18, .60), (-1.17, 0, .66), "Car_Carpet", 0, 1, (0, -14, 0))); g(box((.40, .90, .02), (-1.38, 0, .96), "Car_Carpet", .004, 1)); g(box((.44, .90, .02), (-1.42, 0, .50), "Car_Carpet", 0))
    I.door_card(c, "Door_FL", .66, -.34, .945, .26, .085); bay(c, 1.62, .95, 1.05, .46, .86, "LUMO 1.2", .14)
    underbody(c, 1.50, -1.50, .62, z=.185, zr=.30, wb=WB, exhaust=((-.33, .285),), r=.026, notch=.40, well=.37)
    wheels = [(WB[0], .705, WR, 1), (WB[0], -.705, WR, 1), (WB[1], .705, WR, 0), (WB[1], -.705, WR, 0)]; w, cal = rims.pico(); steer = ((.315, .33, .905), 27); seats = [(-.10, .33, .495), (-.10, -.33, .495), (-.83, .28, .53), (-.83, -.28, .53)]; parts = c.finish(); parts["SteeringWheel"] = I.steering_wheel(.180).moved(M=I.wheel_matrix((0, 0, 0), 0))
    return c, parts, w, cal, wheels, seats, steer, dict(W=.175, R=WR, extra=dict(belt=0.96, hood_cam=dict(p=[.50, 0, 1.22]), driver_cam=dict(p=[-.18, -.33, 1.20])))


VIEWS = dict(f34=dict(p=(4.6, 3.1, 1.45), t=(.1, .05, .70), lens=48), r34=dict(p=(-4.6, 3.1, 1.6), t=(-.1, .05, .72), lens=48), side=dict(p=(0, 30, .8), t=(0, 0, .8), ortho=4.4), inside=dict(p=(-.60, .02, 1.18), t=(.5, .05, .88), lens=17), lampf=dict(p=(2.9, 1.5, .95), t=(1.65, .42, .58), lens=62), lampr=dict(p=(-3.0, 1.5, 1.15), t=(-1.65, .38, .80), lens=62), mid=dict(p=(.1, 3.2, 1.3), t=(.0, .6, .82), lens=52))
