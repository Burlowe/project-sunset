"""The wheel of every car: returns (turning wheel, fixed caliper)."""
import wheels as w
from wheels import *


def meridian():
    R, W, Rr = .338, .225, .222; face = [(.0, .074), (.035, .073), (.060, .068), (.10, .072), (.15, .080), (.19, .087), (.2165, .092)]; H = []
    for i in range(5):
        a = 72 * i; H.append(window(.075, .204, 11, 21.5, .012, rot=a + 36, bow=.5)); H.append(window(.098, .204, 2.2, 6.2, .006, rot=a, bow=-.2))
    g = tyre(R, W, Rr); g += rim(Rr, W, face, H, pocket="Car_Trim"); d, c = brake(Rr, -.015); g += d; return g, c


def police():
    R, W, Rr = .338, .235, .222; face = [(.0, .050), (.05, .050), (.075, .046), (.10, .040), (.135, .052), (.17, .064), (.2165, .078)]; H = [polar([(.182 + .012 * math.cos(t), 0)], 0) for t in ()]
    for i in range(16): a = rad(22.5 * i); c0 = A([.176 * math.cos(a), .176 * math.sin(a)]); H.append(c0 + A([(.0165 * math.cos(t), .0165 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]))
    g = tyre(R, W, Rr); g += rim(Rr, W, face, H, mat="Car_Trim", pocket="Car_Trim", barrel="Car_Trim", cap=.0, nut="Car_Chrome"); g += lathe([(0, .076), (.022, .074), (.036, .066), (.041, .050)], "Car_Chrome", 32); d, c = brake(Rr, -.015, caliper="Car_Trim"); g += d; return g, c


def taxi():
    R, W, Rr = .338, .215, .216; face = [(.0, .078), (.04, .077), (.07, .073), (.12, .076), (.17, .082), (.2105, .088)]; H = []
    for i in range(9): H.append(window(.105, .190, 9, 11.5, .009, rot=40 * i, bow=.5))
    g = tyre(R, W, Rr); g += rim(Rr, W, face, H, pocket="Car_Trim", lugs=0, cap=.034); d, c = brake(Rr, -.015, caliper="Car_Plastic"); g += d; return g, c


def strix():
    R, W, Rr = .345, .285, .254; face = [(.0, .060), (.035, .060), (.06, .054), (.10, .058), (.16, .080), (.21, .104), (.2485, .120)]; H = []
    for i in range(10): H.append(window(.070, .238, 7.5, 14.3, .008, rot=36 * i, bow=1.4, twist=9))
    g = tyre(R, W, Rr, style="sport", name="SOLARA  CORSA R"); g += rim(Rr, W, face, H, mat="Car_Rim", pocket="Car_Trim", cap=.032, cap_mat="Car_Trim", r_edge=.0035, depth=.045); d, c = brake(Rr, -.02, r=.195, big=1.35); g += d; return g, c


def ridgeback():
    R, W, Rr = .405, .275, .226; face = [(.0, .080), (.05, .079), (.085, .070), (.12, .062), (.17, .064), (.2205, .076)]; H = []
    for i in range(6): H.append(window(.098, .196, 14, 19.5, .014, rot=60 * i, bow=.2))
    g = tyre(R, W, Rr, 40, "offroad", "TERRANO  A/T"); g += rim(Rr, W, face, H, mat="Car_Rim", pocket="Car_Trim", lugs=6, cap=.042, cap_mat="Car_Trim", lug_r=.070, r_edge=.005); d, c = brake(Rr, -.02); g += d; return g, c


def pico():
    R, W, Rr = .288, .175, .192; face = [(.0, .062), (.04, .061), (.07, .056), (.11, .057), (.15, .063), (.1865, .068)]; H = []
    for i in range(8): H.append(window(.082, .168, 9.5, 14.5, .013, rot=45 * i, bow=.8))
    g = tyre(R, W, Rr, 46, name="SOLARA  ECO"); g += rim(Rr, W, face, H, mat="Car_Rim", pocket="Car_Trim", lugs=4, cap=.036, lug_r=.050); d, c = brake(Rr, -.012, caliper="Car_Plastic"); g += d; return g, c


def hauler():
    R, W, Rr = .345, .225, .210; face = [(.0, .062), (.045, .062), (.075, .054), (.105, .036), (.14, .050), (.17, .060), (.2045, .074)]; H = []
    for i in range(12): a = rad(30 * i); c0 = A([.166 * math.cos(a), .166 * math.sin(a)]); H.append(c0 + A([(.0185 * math.cos(t), .0185 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]))
    g = tyre(R, W, Rr, 48, name="TERRANO  CARGO"); g += rim(Rr, W, face, H, mat="Car_Rim", pocket="Car_Rim", lugs=5, cap=.046, cap_mat="Car_Plastic", lug_r=.068); d, c = brake(Rr, -.015, caliper="Car_Plastic"); g += d; return g, c


def drover():
    R, W, Rr = .398, .265, .230; face = [(.0, .078), (.045, .077), (.075, .070), (.12, .066), (.17, .072), (.2245, .086)]; H = []
    for i in range(6): a = 60 * i; H.append(window(.086, .206, 9, 17, .010, rot=a + 30, bow=.6)); H.append(window(.125, .206, 1.6, 3.8, .005, rot=a))
    g = tyre(R, W, Rr, 42, "offroad", "TERRANO  A/T"); g += rim(Rr, W, face, H, pocket="Car_Trim", lugs=6, cap=.040, lug_r=.066); d, c = brake(Rr, -.02); g += d; return g, c


ALL = dict(meridian=meridian, police=police, taxi=taxi, strix=strix, ridgeback=ridgeback, pico=pico, hauler=hauler, drover=drover)
