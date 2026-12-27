"""Sitting and the car. All car clips are written in the space of the driver's seat: origin on the ground under the hip point, +Y = driving direction, +X = left (the driver's door at x = 75)."""
from __main__ import clip, REG
from gait import *
from clips_stand import openp, HANG_
SEAT = [((-26, -22, 18), (26, 24, 36.5), (.25, .25, .28)), ((-24, -44, 36), (24, -27, 92), (.25, .25, .28)), ((-60, -30, 14), (68, 100, 18), (.2, .2, .2))]
WC, WR, TILT = A(0, 38, 81), 18.5, 25.                                          # steering wheel: centre, radius, tilt of the column
WU, WN = A(0, np.sin(np.radians(TILT)), np.cos(np.radians(TILT))), A(0, -np.cos(np.radians(TILT)), np.sin(np.radians(TILT)))   # up in the wheel's plane, towards the driver


def rim(s, ang, el=None):
    """Hand on the rim, ang from the top, + = to the left."""
    a = np.radians(ang); r = A(np.sin(a), 0, 0) + np.cos(a) * WU; tup = -(A(np.cos(a), 0, 0) - np.sin(a) * WU) * SG[s]; return G(s, WC + r * WR - WN * -1.5, None, tup, el or (SG[s] * .55, -.25, -.8))


WHEEL = [((1.5, *(WC + WR * (np.sin(a) * A(1, 0, 0) + np.cos(a) * WU))), tuple(WC + WR * (np.sin(a + .42) * A(1, 0, 0) + np.cos(a + .42) * WU)), (.12, .12, .13)) for a in np.arange(0, 6.28, .42)]
DR = dict(prot=(-22, 0, 0), spine=(9, 0, 0), look=(3, 0, 0), cl=(1, 4))
FL, FR = F(12, 66, z=18, yaw=6, pitch=-22), F(-9, 67, z=18, yaw=-5, pitch=-30)


def drive(name, turn=0, desc=""):
    c = Clip(name, 4, loop=True, desc=desc); g = np.sign(turn); c.k(0, **{**{k: v for k, v in DR.items() if k != "cl"}, "prot": (-22, 2.5 * g, 0), "spine": (9 + 4 * abs(g), 4 * g, 7 * g), "look": (3, 2 * g, 14 * g), "cl_l": (2, 4 + 9 * (g < 0)), "cl_r": (2, 4 + 9 * (g > 0))}, fl=FL, fr=FR, fi=("grip", "relax", .15)); c.k(0, pelvis=hipat(0, 0, 45, (-22, 0, 0)))
    c.k(0, hl=rim("l", 68 + turn), hr=rim("r", -68 + turn)); c.k(1.9, hl=rim("l", 70 + turn), hr=rim("r", -67 + turn)); c.k(2.6, fr=F(-9, 67, z=18, yaw=-5, pitch=-33)); return c.alive(.55, breath=4, seed=30, head=.8, hands=.0)


@clip(views=((60, 8), (-25, 14)), props=SEAT + WHEEL, height=150, size=(230, 250))
def Sit_Drive(): return drive("Sit_Drive", 0, "driver, hands at ten and two")
@clip(views=((60, 8), (-25, 14)), props=SEAT + WHEEL, height=150, size=(230, 250))
def Steer_L(): return drive("Steer_L", 62, "same as Sit_Drive with the wheel turned 62 degrees to the left; blend by weight, same time")
@clip(views=((60, 8), (-25, 14)), props=SEAT + WHEEL, height=150, size=(230, 250))
def Steer_R(): return drive("Steer_R", -62, "same as Sit_Drive with the wheel turned 62 degrees to the right; blend by weight, same time")


def lap(s, y=27, x=13, z=17): g = SG[s]; return W((g * x, y, z), f=(-g * .28, .9, -.15), p=(-g * .12, .0, -1), el=(g * .75, -.55, -.3), s="p")


@clip(views=((60, 8), (-25, 14)), props=SEAT, height=150, size=(230, 250))
def Sit_Passenger():
    c = Clip("Sit_Passenger", 8, loop=True, desc="passenger, hands on the thighs, looks out of the window"); h = lambda s, y=27: W((SG[s] * 15, y, 57.5), f=(-SG[s] * .3, .95, .1), p=(-SG[s] * .15, .1, -1), el=(SG[s] * .7, -.6, -.3)); c.k(0, prot=(-25, 0, 0), pelvis=hipat(0, 0, 45, (-25, 0, 0)), spine=(9, 0, 0), look=(4, 0, 0), cl=(0, 3), fl=F(13, 60, z=18, yaw=10, pitch=-4), fr=F(-13, 63, z=18, yaw=-14, pitch=-6), hl=h("l"), hr=h("r", 24), fi=("relax", "flat", .3))
    c.k(1.2, look=(4, 0, 2)); c.k(2.0, look=(2, 2, -46), spine=(9, 0, -6)); c.k(3.6, look=(3, 2, -52), spine=(9, 0, -7)); c.k(4.6, look=(4, 0, 0), spine=(9, 0, 0)); c.k(5.6, look=(5, -2, 24)); c.k(6.6, look=(4, -1, 20)); c.k(7.5, look=(4, 0, 0)); return c.alive(.7, breath=4, seed=31, head=.8, hands=.1)


BENCH = [((-70, -20, 40), (70, 24, 45), (.5, .36, .24)), ((-70, -28, 52), (70, -23, 88), (.5, .36, .24))]
@clip(views=((60, 6), (-30, 10)), props=BENCH, height=160, size=(230, 260))
def Sit_Bench():
    """Seat 45 cm high, back rest 23 cm behind the root, front edge 24 cm in front of it."""
    c = Clip("Sit_Bench", 8, loop=True, desc="sits on a bench (seat 45 cm), left arm on the back rest"); pr = (-14, 0, 0); c.k(0, prot=pr, pelvis=hipat(0, -2, 54, pr), spine=(5, 0, 3), look=(4, 0, 0), cl_l=(3, -6), cl_r=(0, 2), fl=F(14, 52, yaw=10), fr=F(-13, 40, yaw=-14), hl=W((67, -23, 91.5), f=(.95, .05, -.22), p=(-.1, -.1, -1), el=(.1, -.75, -.5)), hr=W((-14, 27, 65), f=(.3, .95, -.05), p=(.12, 0, -1), el=(-.7, -.6, -.3)), fil="relax", fir=("relax", "flat", .3))
    c.k(1.6, look=(3, 1, 34)); c.k(2.8, look=(4, 1, 38)); c.k(2.4, spine=(5, 1, 8)); c.k(4.2, look=(5, 0, -18), spine=(6, -1, -3)); c.k(5.4, look=(6, -1, -26)); c.k(6.8, look=(9, 0, 2), spine=(6, 0, 2)); return c.alive(.9, breath=4, seed=32, head=.9, hands=.1)


LOUNGE = [((-32, -28, 26), (32, 122, 32), (.8, .78, .72))] + [((-32, -28 - i * 7, 32 + i * 7.5), (32, -20 - i * 7, 38 + i * 7.5), (.8, .78, .72)) for i in range(9)]
@clip(views=((60, 10), (-40, 16)), props=LOUNGE, height=170, size=(260, 240), center=(0, 20, 55))
def Sit_Lounger():
    """Lying surface 32 cm high, back rest at 45 degrees starting 22 cm behind the root."""
    c = Clip("Sit_Lounger", 10, loop=True, desc="sunbathing on a lounger (surface 32 cm, back rest 45 degrees), one hand behind the head"); pr = (-43, 0, 0); c.k(0, prot=pr, pelvis=hipat(0, 0, 42, pr), spine=(3, 0, 0), look=(-26, 0, -4), cl_l=(1, 0), cl_r=(9, 0), fl=F(11, 88, z=31, yaw=9, pitch=-74), fr=F(-14, 44, z=32, yaw=-6), hr=W((-6, -9, 5), f=(.8, .05, .35), p=(.1, .95, .3), el=(-.85, .2, .5), s="h"), hl=W((6, 13, 15), f=(-.8, .15, -.25), p=(-.1, -1, .1), el=(.8, -.4, -.3), s="p"), fi=("relax", "flat", .3))
    c.k(3, look=(-25, 2, 14), fr=F(-14, 44, z=32, yaw=-6)); c.k(5, look=(-24, 2, 18)); c.k(7.5, look=(-27, 0, -8)); c.K["kr"] = [(0, A(-.10, .75, .65)), (4, A(.10, .75, .65)), (8, A(-.2, .75, .65))]; return c.alive(1.2, breath=5, seed=33, head=.6, hands=0)


# ---------------------------------------------------------------- getting in and out of the car
HINGE = A(74, 66); R_H = 88.                                                  # door hinge and distance of the outer handle from it
ST = (118, -50)                                                              # place of the person outside, looking at the car


def door(c, keys):
    """door angle in degrees as a curve"""
    v = PchipInterpolator(*zip(*keys))(np.clip(c.t, keys[0][0], keys[-1][0])); c.curves["DoorAngle"] = v; c.door = v; return v


def at_door(ang, r, z, off=0.): a = np.radians(ang); return A(HINGE[0] + r * np.sin(a) + off * np.cos(a), HINGE[1] - r * np.cos(a) + off * np.sin(a), z)


def doorprops(name):
    def f(i):
        a = np.radians(DOORS[name][i]); d = A(np.sin(a), -np.cos(a), 0); h = A(*HINGE, 0); P = [h + A(0, 0, 38), h + d * 104 + A(0, 0, 38), h + d * 104 + A(0, 0, 92), h + A(0, 0, 92)]; c = (.55, .12, .10)
        return SEAT + WHEEL + [((3, *P[k]), P[(k + 1) % 4], c) for k in range(4)] + [((2, *(h + d * 40 + A(0, 0, 132) - A(18, 0, 0) * np.cos(a))), h + d * 104 + A(0, 0, 92), c), ((3, 73, 66, 30), (73, -45, 30), c), ((3, 56, 40, 134), (56, -45, 134), c), ((3, 73, 66, 92), (56, 40, 134), c)]
    return f


DOORS = {}


@clip(views=((40, 14), (150, 14)), props=doorprops("Car_Enter_L"), height=215, size=(300, 300), center=(55, 0, 88), pick=np.array([0, 10, 18, 27, 35, 42, 48, 54, 62, 78]))
def Car_Enter_L():
    c = Clip("Car_Enter_L", 2.6, root=True, desc="opens the left door, gets in, closes it; ends in Sit_Drive"); c.rebase = True; sx, sy = ST; d = door(c, [(.30, 0), (.52, 22), (.86, 60), (1.56, 60), (1.80, 41), (2.08, 4), (2.16, 0)]); DOORS["Car_Enter_L"] = d; th = lambda t: float(np.interp(t, c.t, d))
    # root: first at the door, then at the seat
    c.k(0, root=(sx, sy, 0, -90)); c.k(.5, root=(sx, sy + 2, 0, -86)); c.k(1.02, root=(104, -10, 0, -22)); c.k(1.3, root=(84, -5, 0, -6)); c.k(1.78, root=(8, 0, 0, 0)); c.k(1.95, root=(0, 0, 0, 0)); c.k(2.6, root=(0, 0, 0, 0))
    # body (offsets of the pelvis are absolute here)
    P = lambda x, y, z: (x, y - 2.3, z - 95.9)
    c.k(0, pelvis=P(sx, sy, 94), prot=(2, 0, -90), spine=(1, 0, 0), head=(6, 0, 4)); c.k(.30, pelvis=P(sx - 7, sy + 4, 91), prot=(5, 0, -88), spine=(8, 3, 5), head=(10, 0, 8)); c.k(.62, pelvis=P(sx - 1, sy + 1, 91), prot=(-1, 0, -80), spine=(3, 2, 12), head=(8, 0, 6)); c.k(.98, pelvis=P(106, -14, 90), prot=(6, 0, -34), spine=(14, 2, 8), head=(12, 0, -8))
    c.k(1.24, pelvis=P(91, -11, 80), prot=(24, -5, -14), spine=(42, -4, -2), head=(-14, 0, -6)); c.k(1.44, pelvis=P(58, -8, 67), prot=(20, -10, 2), spine=(44, -6, 2), head=(-18, 4, -4)); c.k(1.64, pelvis=P(23, -3, 53), prot=(-2, -4, 10), spine=(33, 7, 8), head=(-8, 2, 4)); c.k(1.80, pelvis=P(9, -2, 47), prot=(-13, 3, 8), spine=(22, 18, 14), head=(0, -10, 8)); hp = hipat(0, 0, 45, (-22, 0, 0)); c.k(1.98, pelvis=(hp[0] + 2, hp[1], hp[2] - .8), prot=(-18, 3, 3), spine=(14, 11, 6), head=(6, -6, 8)); c.k(2.26, pelvis=hp, prot=(-21, 1, 0), spine=(10, 2, 0), head=(12, 0, 2)); c.k(2.6, pelvis=hp, prot=DR["prot"], spine=DR["spine"], head=(16, 0, 0))
    # feet
    c.k(0, fl=F(sx + 1, sy + 12, yaw=-84), fr=F(sx + 2, sy - 12, yaw=-98)); c.step("fr", .50, .88, F(92, -24, yaw=-38), h=9, toe=4); c.step("fl", .82, 1.12, F(104, 2, yaw=-12), h=8, toe=4); c.k(1.02, fr=F(92, -24, yaw=-38)); c.k(1.10, fr=F(90, -20, z=3, yaw=-32, pitch=38)); c.k(1.26, fr=F(66, 14, z=43, yaw=-16, pitch=14)); c.k(1.42, fr=F(20, 46, z=37, yaw=-6, pitch=-6)); c.k(1.58, fr=F(-9, 64, z=19, yaw=-5, pitch=-20)); c.k(1.7, fr=FR); c.k(2.6, fr=FR)
    c.k(1.38, fl=F(104, 2, yaw=-12)); c.k(1.50, fl=F(102, 5, z=3, yaw=-8, pitch=36)); c.k(1.66, fl=F(82, 24, z=40, yaw=6, pitch=20)); c.k(1.80, fl=F(50, 42, z=42, yaw=10, pitch=0)); c.k(1.96, fl=F(16, 63, z=22, yaw=8, pitch=-12)); c.k(2.08, fl=FL); c.k(2.6, fl=FL)
    # hands: the left one opens the door, holds its frame while sitting down and pulls it shut
    hd = lambda t, r=R_H, z=91, off=6: at_door(th(t), r, z, off)
    c.k(0, hl=HANG_, hr=HANG_, fil="relax", fir="relax"); c.k(.10, hl=Ang(20, 10, 10, 45, 10, 0), fil="flat")
    for t in (.28, .34, .40, .46, .52, .57): a = np.radians(th(t)); c.k(t, hl=G("l", hd(t), None, (-np.sin(a), np.cos(a), 0), (.45, -.2, -.85)))
    c.k(.30, fil="hold"); c.k(.57, fil="hold"); c.k(.78, hl=Ang(38, 30, 0, 50, 10, 0), fil="relax")
    top = lambda t, r=62, z=95: G("l", at_door(th(t), r, z), None, (0, -.6, .8), (.5, -.3, -.8)); c.k(1.06, hl=top(1.06), fil="hold")
    for t in (1.14, 1.22, 1.3, 1.38, 1.44): c.k(t, hl=top(t))
    pull = lambda t: G("l", at_door(th(t), 50 + 8 * (t > 1.9), 76, -7), None, (0, .55, .85), (.5, -.55, -.6))
    for t in (1.78, 1.84, 1.90, 1.96, 2.03, 2.09, 2.16): c.k(t, hl=pull(t))
    c.k(1.6, fil="relax"); c.k(1.78, fil="grip"); c.k(2.17, fil="grip"); c.k(2.30, fil="relax"); c.k(2.48, hl=rim("l", 68), fil=("grip", "relax", .15)); c.k(2.6, hl=rim("l", 68), fil=("grip", "relax", .15))
    c.k(.55, hr=HANG_); c.k(.95, hr=Ang(16, 16, 10, 40, 10, 0)); c.k(1.24, hr=W((56, 28, 98), f=(-.75, .6, -.1), p=(0, .3, -.95), el=(-.4, -.5, -.8))); c.k(1.52, hr=rim("r", -40)); c.k(1.75, hr=rim("r", -52), fir=("grip", "relax", .15)); c.k(1.35, fir="relax"); c.k(2.1, hr=rim("r", -60)); c.k(2.4, hr=rim("r", -68)); c.k(2.6, hr=rim("r", -68), fir=("grip", "relax", .15)); c.k(0, cl_l=(0, 0), cl_r=(0, 0)); c.k(.34, cl_l=(3, 12)); c.k(.9, cl_l=(3, 0), cl_r=(0, 0)); c.k(1.8, cl_l=(2, 10)); c.k(2.6, cl_l=(1, 4), cl_r=(1, 4)); return c


@clip(views=((40, 14), (150, 14)), props=doorprops("Car_Exit_L"), height=215, size=(300, 300), center=(55, 0, 88), pick=np.array([0, 9, 16, 23, 30, 37, 44, 52, 60, 72]))
def Car_Exit_L():
    c = Clip("Car_Exit_L", 2.4, root=True, desc="from Sit_Drive: opens the left door, gets out, pushes it shut; ends standing beside the car, looking at it"); c.rebase = True; sx, sy = ST; d = door(c, [(.26, 0), (.46, 26), (.74, 60), (1.62, 60), (1.80, 40), (2.02, 3), (2.08, 0)]); DOORS["Car_Exit_L"] = d; th = lambda t: float(np.interp(t, c.t, d))
    c.k(0, root=(0, 0, 0, 0)); c.k(.42, root=(0, 0, 0, 0)); c.k(.62, root=(8, 0, 0, 6)); c.k(1.12, root=(84, -6, 0, 24)); c.k(1.36, root=(102, -16, 0, 4)); c.k(1.78, root=(sx, sy + 4, 0, -58)); c.k(2.0, root=(sx, sy, 0, -80)); c.k(2.4, root=(sx, sy, 0, -90))
    P = lambda x, y, z: (x, y - 2.3, z - 95.9); hp = hipat(0, 0, 45, (-22, 0, 0))
    c.k(0, pelvis=hp, prot=DR["prot"], spine=DR["spine"], head=(16, 0, 0)); c.k(.24, pelvis=hp, prot=(-20, 2, 2), spine=(12, 6, 8), head=(10, -2, 16)); c.k(.52, pelvis=(hp[0] + 3, hp[1], hp[2] + .5), prot=(-14, 4, 14), spine=(18, 10, 10), head=(4, 0, 12)); c.k(.78, pelvis=P(26, -4, 52), prot=(-2, 6, 36), spine=(34, 6, 6), head=(-2, 0, 4)); c.k(1.0, pelvis=P(58, -8, 68), prot=(18, 4, 42), spine=(36, 2, 2), head=(-10, 0, 0)); c.k(1.22, pelvis=P(88, -12, 86), prot=(12, 2, 34), spine=(20, 0, -4), head=(-4, 0, -4)); c.k(1.46, pelvis=P(106, -26, 91), prot=(3, 2, -6), spine=(4, 0, -10), head=(8, 0, -16))
    c.k(1.74, pelvis=P(sx - 1, sy + 6, 91), prot=(4, 0, -58), spine=(6, 0, 4), head=(10, 0, 10)); c.k(1.98, pelvis=P(sx - 6, sy + 3, 91), prot=(7, 0, -78), spine=(8, 0, 10), head=(10, 0, 4)); c.k(2.4, pelvis=P(sx, sy, 94), prot=(2, 0, -90), spine=(1, 0, 0), head=(6, 0, 4))
    c.k(0, fl=FL, fr=FR); c.k(.42, fl=FL); c.k(.56, fl=F(28, 58, z=36, yaw=16, pitch=4)); c.k(.68, fl=F(66, 38, z=42, yaw=28, pitch=6)); c.k(.80, fl=F(92, 20, z=20, yaw=30, pitch=-6)); c.k(.90, fl=F(98, 12, yaw=28)); c.k(1.36, fl=F(98, 12, yaw=28)); c.step("fl", 1.36, 1.72, F(sx + 1, sy + 14, yaw=-62), h=8, toe=6); c.k(2.4, fl=F(sx + 1, sy + 14, yaw=-62))
    c.k(.78, fr=FR); c.k(.92, fr=F(4, 52, z=30, yaw=8, pitch=18)); c.k(1.06, fr=F(44, 22, z=43, yaw=20, pitch=20)); c.k(1.20, fr=F(80, -10, z=36, yaw=10, pitch=16)); c.k(1.36, fr=F(100, -40, yaw=-20, pitch=0)); c.k(1.68, fr=F(100, -40, yaw=-20)); c.step("fr", 1.68, 1.96, F(sx + 2, sy - 11, yaw=-98), h=6, toe=6); c.k(2.4, fr=F(sx + 2, sy - 11, yaw=-98))
    c.k(0, hl=rim("l", 68), hr=rim("r", -68), fi=("grip", "relax", .15)); c.k(.08, hl=rim("l", 68)); inn = lambda t, r=54: G("l", at_door(th(t), r, 77, -7), None, (0, .55, .85), (.5, -.55, -.6))
    for t in (.24, .30, .36, .42, .47): c.k(t, hl=inn(t))
    fr_ = lambda t: G("l", at_door(th(t), 58, 95), None, (0, -.6, .8), (.5, -.3, -.8)); c.k(.24, fil="hold"); c.k(.70, hl=Ang(50, 44, 0, 45, 5, 0), fil="relax"); c.k(.92, hl=fr_(.92)); c.k(1.08, hl=fr_(1.08), fil="hold"); c.k(1.34, hl=Ang(10, 20, 0, 35, 10, 0), fil="relax")
    for t in (1.58, 1.64, 1.70, 1.76): c.k(t, hl=G("l", at_door(th(t), 100, 94), None, (0, -.3, .95), (.6, -.1, -.8)))
    for t in (1.88, 1.94, 2.00, 2.08): a = np.radians(th(t)); c.k(t, hl=W(at_door(th(t), 84, 117, 4), f=(-.5, .1, .85), p=(-np.cos(a), -np.sin(a), -.45), el=(.45, .1, -.9)))
    c.k(1.56, fil="hold"); c.k(1.76, fil="hold");c.k(1.88, fil="flat"); c.k(2.08, fil="flat"); c.k(2.36, hl=HANG_, fil="relax"); c.k(2.4, hl=HANG_)
    c.k(.5, hr=rim("r", -60)); c.k(.72, hr=rim("r", -30), fir=("grip", "relax", .15)); c.k(.88, hr=W((10, 14, 56), f=(-.3, .9, -.2), p=(0, 0, -1), el=(-.4, -.7, -.3)), fir="flat"); c.k(1.04, hr=Ang(24, 14, 10, 50, 10, 0), fir="relax"); c.k(1.5, hr=Ang(4, 14, 10, 28, 8, 0)); c.k(2.0, hr=Ang(8, 12, 12, 26, 8, 0)); c.k(2.4, hr=HANG_); c.k(0, cl=(1, 4)); c.k(.5, cl_l=(3, 10)); c.k(1.3, cl=(0, 0)); c.k(1.84, cl_l=(3, 10)); c.k(2.4, cl=(0, 0)); return c
