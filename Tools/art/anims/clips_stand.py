"""Standing people: talk, phone, look, lean, dance, gestures, work."""
from __main__ import clip, REG
from gait import *
V2 = ((35, 6), (-60, 8))                                                       # from the front left and from the right


def stance(c, t, side=1, a=1., back=0., **k):
    """Weight on one leg (side 1 = left): that hip is high, the other knee is loose."""
    c.k(t, pelvis=(4.2 * side * a, back, -.9), prot=(2, -3.6 * side * a, 3 * side * a), spine=(1.5, 4.6 * side * a, -2 * side * a), **k); return c


def feet(c, w=12.5, dl=3, dr=-3, yl=10, yr=-12): c.k(0, fl=F(w, dl, yaw=yl), fr=F(-w, dr, yaw=yr)); return c


HANG_ = Ang(4, 9, 12, 18, 8, 6)
def openp(s, x=24, y=34, z=-22, up=.9): g = SG[s]; return W((g * x, y, z), f=(g * .05, .92, .3), p=(-g * .5, -.15, up), el=(g * .5, -.6, -.7), s="c")
def belly(s, x=5, y=22, z=-36): g = SG[s]; return W((g * x, y, z), f=(-g * .85, .5, .08), p=(-g * .3, -.8, -.45), el=(g * .75, -.5, -.6), s="c")
def hip(s): g = SG[s]; return W((g * 18.5, 2, 8), f=(-g * .45, .72, -.55), p=(-g * .75, -.5, -.1), el=(g * .85, -.55, 0), s="p")


@clip(views=((90, 6), (15, 8)))
def Crouch_Idle():
    c = Clip("Crouch_Idle", 4, loop=True, desc="low waiting pose, fits Crouch_Walk"); c.k(0, fl=F(12, 17, yaw=8), fr=F(-13, -21, yaw=-16, pitch=34), hl=Ang(26, 15, 26, 70, 18, 4), hr=Ang(16, 17, 22, 74, 18, 4), fi=("relax", "fist", .3))
    c.k(0, pelvis=(1, -4, -28), prot=(15, 0, -5), spine=(16, 0, 4), look=(3, 0, 0)); c.k(2, pelvis=(-1.5, -3, -29.5), prot=(16, 1, -6), spine=(17, -1, 8), look=(4, 0, 9)); return c.alive(1.1, breath=2, seed=4, head=1.6)


@clip(views=V2)
def HandsUp():
    c = feet(Clip("HandsUp", 3, loop=True, desc="surrender, palms to the front"), 15); u = lambda s, dz=0: W((SG[s] * 40, 14, 27 + dz), f=(SG[s] * .12, .05, 1), p=(-SG[s] * .1, 1, 0), el=(SG[s] * .75, -.1, -.8), s="c")
    stance(c, 0, 1, .4, hl=u("l"), hr=u("r", 1), cl=(7, 0), head=(4, 0, 0), fi=("spread", "relax", .35)); stance(c, 1.5, -1, .3, hl=u("l", 2), hr=u("r", -1), head=(6, 2, -8)); return c.alive(1, breath=1.5, seed=12, head=1.3, hands=1.6)


@clip(views=((60, 6), (-20, 8)))
def Cower():
    c = Clip("Cower", 3, loop=True, desc="ducked, hands over the head, trembling"); h = lambda s: W((SG[s] * 7.5, -4, 15), f=(-SG[s] * .45, -.75, .35), p=(-SG[s] * .55, .1, -.85), el=(SG[s] * .55, .75, -.25), s="h")
    c.k(0, fl=F(12, 14, yaw=10), fr=F(-13, -14, yaw=-14, pitch=40), pelvis=(0, -10, -47), prot=(26, 0, 0), spine=(44, 0, 0), head=(22, 0, 0), hl=h("l"), hr=h("r"), cl=(9, 8), fi=("relax", "soft", .5)); c.k(1.5, pelvis=(1, -11, -49), spine=(47, 2, 4), head=(25, 3, 6))
    c.alive(1.2, breath=1, seed=21, head=1); n = noise(c.t, c.dur, 5, (6.3, 8.3, 9.6)); c.plus("spine", n * .55); c.plus("hl", n * .35); c.plus("hr", -n * .35); return c


@clip(views=V2)
def Talk_01():
    c = feet(Clip("Talk_01", 6, loop=True, desc="talks with the right hand, both hands at the end", lag={"head": -.06}), 12, 6, -4)
    stance(c, 0, 1, .9, hl=HANG_, hr=belly("r", 9, 25, -32), head=(3, 0, 6), fil="relax", fir="soft"); c.k(.5, hr=openp("r", 25, 36, -20), head=(-2, 2, 10), fir=("flat", "relax", .5)); c.k(.9, hr=openp("r", 27, 38, -26), head=(6, 0, 8)); c.k(1.3, hr=openp("r", 22, 38, -17)); c.k(1.7, hr=openp("r", 25, 37, -24), head=(5, -3, 4))
    stance(c, 2.4, -.6, .8, hr=W((-14, 32, -14), f=(.25, .5, .85), p=(.75, .35, -.2), el=(-.6, -.5, -.6), s="c"), head=(0, -4, -2), fir=("hold", "point", .4)); c.k(2.75, hr=W((-13, 38, -20), f=(.2, .75, .6), p=(.75, .35, -.4), el=(-.6, -.5, -.6), s="c"), head=(5, -3, 0)); c.k(3.1, hr=W((-14, 32, -13), f=(.25, .5, .85), p=(.75, .35, -.2), el=(-.6, -.5, -.6), s="c"), head=(1, -2, 0), hl=HANG_)
    stance(c, 3.8, -1, .9, hl=openp("l", 23, 33, -24), hr=openp("r", 23, 33, -24), head=(-3, 3, 4), cl=(4, 0), fi=("flat", "relax", .55)); c.k(4.2, hl=openp("l", 30, 33, -21), hr=openp("r", 29, 34, -22), head=(-4, 5, 7), cl=(7, 0)); c.k(4.7, hl=openp("l", 27, 33, -25), hr=openp("r", 26, 33, -26), head=(4, 2, 5), cl=(1, 0)); c.k(5.4, hl=HANG_, hr=belly("r", 9, 25, -33), fir="soft", fil="relax", head=(4, 0, 4), cl=(0, 0)); return c.alive(.9, breath=3, seed=2)


@clip(views=V2)
def Talk_02():
    c = feet(Clip("Talk_02", 7, loop=True, desc="hand on the hip, listens and nods, points, shrugs"), 13, -3, 5, 14, -8); lh = hip("l")
    stance(c, 0, -1, 1, hl=lh, hr=HANG_, head=(4, 3, -8), fil=("relax", "flat", .5), fir="relax"); c.k(.6, head=(9, 3, -8)); c.k(.95, head=(2, 3, -7)); c.k(1.3, head=(8, 2, -7)); c.k(1.75, head=(2, 0, -6), hr=HANG_)
    c.k(2.3, hr=W((-24, 42, -8), f=(-.25, .9, .35), p=(.8, .1, -.5), el=(-.5, -.5, -.8), s="c"), fir="point", head=(-1, -2, -12)); c.k(2.6, hr=W((-25, 50, -4), f=(-.3, .95, .1), p=(.75, .1, -.6), el=(-.5, -.5, -.8), s="c"), head=(3, -2, -14)); c.k(2.95, hr=W((-24, 45, -6), f=(-.25, .9, .3), p=(.8, .1, -.5), el=(-.5, -.5, -.8), s="c")); c.k(3.3, hr=W((-25, 50, -4), f=(-.3, .95, .1), p=(.75, .1, -.6), el=(-.5, -.5, -.8), s="c"), head=(2, 0, -10)); stance(c, 3.2, -1, .8)
    stance(c, 4.2, .6, 1, hr=openp("r", 28, 30, -26), head=(-2, 6, 2), cl_r=(9, 0), cl_l=(7, 0), fir=("flat", "relax", .5)); c.k(4.7, hr=openp("r", 31, 28, -24), head=(-1, 8, 4), cl_r=(11, 0), cl_l=(9, 0)); c.k(5.4, hr=HANG_, head=(4, 0, 0), cl_r=(0, 0), cl_l=(0, 0), fir="relax"); stance(c, 6, -.4, 1, head=(6, 1, -5)); c.k(0, cl_r=(0, 0), cl_l=(0, 0)); return c.alive(.9, breath=3.5, seed=3)


PH = dict(f=(.55, .35, .72), p=(.42, -.88, .3), el=(-.45, -.35, -.9))
@clip(views=V2)
def Phone_Idle():
    """phone in the right hand, thumb scrolls"""
    c = feet(Clip("Phone_Idle", 8, loop=True, desc="reads a phone in the right hand, looks up once"), 12, -4, 6); r = lambda x=0, z=0: W((-9 + x, 31, -15 + z), s="c", **PH)
    stance(c, 0, 1, 1, hr=r(), hl=Ang(2, 10, 14, 22, 8, 5), head=(27, 0, -5), fir="phone", fil="relax"); c.k(3.6, head=(28, 1, -6), hr=r(1, 1)); stance(c, 3.4, 1, .9); c.k(4.3, head=(3, 0, 24), hr=r(0, -4)); c.k(5.2, head=(2, 0, 28), hr=r(0, -4)); stance(c, 5.6, -1, .9, head=(24, 0, -4)); c.k(6.2, head=(28, 0, -5), hr=r(0, 0)); stance(c, 7.2, -1, 1)
    c.alive(.8, breath=4, seed=7, head=.5, hands=.5)
    def thumb(s):
        w = np.maximum(0, np.sin(2 * np.pi * s.t / .8)) * ((s.t < 3.4) | (s.t > 6.4)) * (np.sin(2 * np.pi * s.t / 3.2) > -.4); Zz = np.broadcast_to(A(0, 0, 1), (s.N, 3)); s.Q[:, IX["thumb_02_r"]] = qm(s.Q[:, IX["thumb_02_r"]], qaa(Zz, -20 * w)); s.Q[:, IX["thumb_01_r"]] = qm(s.Q[:, IX["thumb_01_r"]], qaa(Zz, -9 * w))
    c.post.append(thumb); return c


@clip(views=V2)
def Film_Phone():
    c = feet(Clip("Film_Phone", 6, loop=True, desc="films with the phone held flat in both hands"), 14, 5, -5); h = lambda s, x=0, z=0: W((SG[s] * 8.5 + x, 43, 20 + z), f=(-SG[s] * .30, .45, .85), p=(-SG[s] * .85, -.2, -.2), el=(SG[s] * .62, -.1, -.9), s="c")
    stance(c, 0, .8, .8, hl=h("l"), hr=h("r"), head=(-2, 0, 0), fi="hold", cl=(3, 8)); c.k(1.5, hl=h("l", 3, 2), hr=h("r", 3, 1)); c.k(0, prot=(2, -2, 8)); 
    c.K["prot"] = []; c.K["spine"] = []; c.k(0, prot=(2, -2.5, 6), spine=(0, 3, 6)); c.k(2, prot=(1, -1, 10), spine=(-3, 1, 14)); c.k(4, prot=(3, 2.5, -4), spine=(2, -3, -12)); c.k(4, pelvis=(-4, 0, -.9)); c.k(5, prot=(2, 0, 0), spine=(1, 0, -4)); return c.alive(.7, breath=3, seed=8, head=.5, hands=.7)


@clip(views=V2)
def Idle_Look():
    c = feet(Clip("Idle_Look", 8, loop=True, desc="waits, looks left and right, shifts the weight"), 13, 4, -3); L_ = HANG_
    stance(c, 0, 1, 1, look=(2, 0, 0), hl=L_, hr=L_); stance(c, 1.2, 1, 1, look=(3, 0, 4)); c.k(1.8, look=(0, 2, 48)); c.k(2.9, look=(2, 2, 56)); c.k(3.0, spine=(1, 5, 10)); stance(c, 3.9, -.2, 1, look=(5, 0, 6)); c.k(4.6, look=(1, -2, -40)); stance(c, 5, -1, 1, spine2=None) if False else c.k(4.9, pelvis=(-4, 0, -.9), prot=(2, 3.6, -5), spine=(1, -5, -10)); c.k(5.9, look=(-3, -3, -52)); stance(c, 6.7, -1, .9, look=(4, 0, -4)); c.k(7.3, look=(3, 0, 0))
    c.k(3.0, hr=Ang(4, 9, 12, 18, 8, 6)); c.k(4.3, hr=Ang(9, 11, 18, 30, 14, 4)); c.k(6, hr=L_); return c.alive(1, breath=4, seed=9, head=.8)


@clip(views=((60, 6), (-20, 8)), props=[((-60, -40, 0), (60, -33.5, 200), (.52, .40, .36))])
def Lean_Wall():
    """The wall is the plane 33.5 cm behind the root."""
    c = Clip("Lean_Wall", 8, loop=True, desc="back on a wall 33.5 cm behind the root, one foot on the wall, arms crossed"); hr = W((15, 14, -21), f=(.88, -.1, .35), p=(-.1, -.95, .1), el=(-.75, .35, -.6), s="c"); hl = W((-15, 19.5, -17), f=(-.9, -.18, .3), p=(.15, -.97, .1), el=(.75, .35, -.6), s="c")
    c.k(0, fl=F(9, 12, yaw=8), fr=F(-10, -22, z=33, yaw=-6, pitch=62, toe=60), pelvis=(2, -21.5, -7), prot=(-9, -2, 0), spine=(-1, 3, 0), hl=hl, hr=hr, look=(6, 0, 0), cl=(1, 7), fil=("relax", "soft", .5), fir="relax"); c.k(2.4, look=(4, 2, 30)); c.k(3.8, look=(5, 2, 34)); c.k(5.2, look=(8, 0, -12), pelvis=(1, -21.5, -7.6)); c.k(6.8, look=(9, 0, -10)); return c.alive(.8, breath=4, seed=10, head=1, hands=.25)


# ---------------------------------------------------------------- gestures (one shot unless said)
@clip(views=V2)
def Point():
    c = feet(Clip("Point", 2, desc="points straight ahead with the right arm and lowers it again"), 13, 6, -5); pt = lambda y, z: W((-17, y, z), f=(.02, 1, .03), p=(.55, 0, -.85), el=(-.6, -.2, -.8), s="c")
    stance(c, 0, 1, .4, hl=HANG_, hr=HANG_, look=(2, 0, 0), fir="relax", fil="relax", cl_r=(0, 0)); c.k(.18, hr=Ang(-6, 14, 12, 45, 10, 5), spine=(2, 2, -7)); c.k(.5, hr=pt(69, 6), fir="point", spine=(5, 0, 13), pelvis=(2, 5, -3), prot=(4, -1, 6), cl_r=(5, 11), look=(1, 0, 2)); c.k(.68, hr=pt(65, 3), spine=(4, 0, 10), look=(3, 0, 2)); c.k(1.0, hr=pt(67, 5)); c.k(1.25, hr=pt(66, 4), spine=(4, 0, 10), pelvis=(2, 4.5, -3), prot=(4, -1, 5), cl_r=(4, 9), fir="point", look=(2, 0, 2)); stance(c, 1.95, 1, .4, hr=HANG_, fir="relax", cl_r=(0, 0), look=(2, 0, 0)); return c.alive(.6, seed=13)


@clip(views=V2)
def Wave():
    c = feet(Clip("Wave", 2.6, desc="friendly wave with the right hand"), 12); w = lambda r: W((-31 - 7 * r, 17, 23 - 1.5 * abs(r)), f=(-.42 * r, .1, .95), p=(.12, .97, -.1), el=(-.7, .1, -.7), s="c"); stance(c, 0, 1, .7, hl=HANG_, hr=HANG_, head=(2, 0, 0), fi="relax", cl_r=(0, 0)); c.k(.42, hr=w(-.3), fir=("flat", "spread", .4), head=(-2, 5, -4), cl_r=(8, 0), spine=(0, 6, -4))
    for i, t in enumerate((.62, .84, 1.06, 1.28, 1.5, 1.72)): c.k(t, hr=w((1, -.8, 1, -.75, .8, -.4)[i]))
    c.k(1.7, head=(1, 4, -3), cl_r=(7, 0), spine=(0, 6, -4), fir=("flat", "spread", .4)); stance(c, 2.5, 1, .7, hr=HANG_, head=(2, 0, 0), fir="relax", cl_r=(0, 0)); return c.alive(.6, seed=14)


@clip(views=V2)
def Cheer():
    """loop: two jumps of joy with the arms up, 120 beats per minute"""
    c = Clip("Cheer", 2, loop=True, desc="arms up, bounces"); up = lambda s, dz=0, dx=0: W((SG[s] * (23 + dx), 6, 53 + dz), f=(SG[s] * .10, .1, 1), p=(-SG[s] * .85, .4, 0), el=(SG[s] * .8, .15, -.3), s="c"); lo = lambda s: W((SG[s] * 27, 20, 14), f=(-SG[s] * .05, .15, 1), p=(-SG[s] * .8, .5, 0), el=(SG[s] * .7, -.1, -.7), s="c")
    for b in range(4):
        t = b * .5; big = b % 2 == 0; j = 9 if big else 3
        c.k(t, pelvis=(3 * (-1)**b, -4, -13 if big else -8), prot=(6, 0, 0), spine=(8, 2 * (-1)**b, 6 * (-1)**b), hl=lo("l"), hr=lo("r"), cl=(5, 2), look=(-4, 0, 0), fl=F(14, 3, yaw=10), fr=F(-14, -3, yaw=-10)); c.k(t + .11, fl=F(14, 3, yaw=10, pitch=18), fr=F(-14, -3, yaw=-10, pitch=18), pelvis=(1.5 * (-1)**b, 0, -1), prot=(0, 0, 0)); c.k(t + .25, pelvis=(0, 1, j + 1), prot=(-2, 0, 0), spine=(-7, 0, 0), hl=up("l", 5 if big else 0), hr=up("r", 5 if big else 0), cl=(15, 0), look=(-14, 0, 0), fl=F(14, 1, z=j - 2 if big else 0, yaw=10, pitch=36), fr=F(-14, -5, z=j - 2 if big else 0, yaw=-10, pitch=40)); c.k(t + .38, fl=F(14, 3, yaw=10, pitch=20), fr=F(-14, -3, yaw=-10, pitch=20), pelvis=(-1 * (-1)**b, 0, -2))
    c.k(0, fi="fist"); return c.alive(.5, breath=2, seed=15)


@clip(views=((150, 8), (-60, 8)))
def Cuff():
    c = feet(Clip("Cuff", 4, loop=True, desc="arrested, wrists cuffed behind the back"), 11); b = lambda s: W((SG[s] * 3.5, -21.5, -45 + (1.5 if s == "l" else -1.5)), f=(-SG[s] * .25, -.15, -.95), p=(SG[s] * .15, -.98, .1), el=(SG[s] * .9, -.45, 0), s="c", at="wrist"); stance(c, 0, 1, .5, hl=b("l"), hr=b("r"), head=(18, 0, 4), cl=(-1, -10), fi="relax"); stance(c, 2, -1, .5, head=(20, 0, -8)); c.k(3, head=(13, 0, -4)); return c.alive(.9, breath=2, seed=16, hands=.2)


# ---------------------------------------------------------------- work and beach
STICK = {}
def of_clip(name, col=(.75, .6, .35)):
    return lambda i: [((0, *STICK[name][i][0]), STICK[name][i][1], col)]


@clip(views=((40, 6), (-50, 8)), props=of_clip("Sweep"))
def Sweep():
    c = Clip("Sweep", 2.4, loop=True, desc="sweeps with a broom, brush on the ground at the front right; left hand on top"); feet(c, 15, 12, -10, 6, -18); T_, B0, B1 = A(13, 30, 121), A(-58, 44, 3), A(-6, 74, 3)      # top hand, brush at the start and at the end of a stroke
    ks = [(0, 0, 0), (.95, 1, 0), (1.15, 1.05, 6), (1.45, .7, 11), (1.95, .02, 7), (2.15, -.03, 1)]
    t_, u_, h_ = (np.array(x, float) for x in zip(*ks)); u = spl(t_, u_[:, None], c.t, c.dur); h = spl(t_, h_[:, None], c.t, c.dur); b = B0 + (B1 - B0) * u + A(0, 0, 1) * h; top = T_ + np.concatenate([-9 + 11 * u, -5 + 7 * u, 0 * u], 1); d = norm(b - top); lo_ = top + d * 46; STICK["Sweep"] = list(zip(top - d * 14, b))
    for i in range(c.N - 1): c.k(c.t[i], hl=G("l", top[i], p=None, th=-d[i], el=(.85, -.35, -.35)), hr=G("r", lo_[i], p=None, th=-d[i], el=(-.75, -.5, -.3)))
    c.k(0, pelvis=(-5, 0, -7), prot=(8, 2, -14), spine=(20, -3, -10), look=(30, 0, -26), fi=("grip", "fist", .6)); c.k(1.05, pelvis=(3, 8, -6), prot=(9, -1, 2), spine=(24, 2, 14), look=(31, 0, -8)); c.k(1.95, pelvis=(-4, 1, -7), prot=(8, 2, -12), spine=(20, -3, -9), look=(30, 0, -24)); c.alive(.5, breath=2.4, seed=17, hands=0); return c


@clip(views=((50, 6), (-60, 8)), props=of_clip("Fish", (.3, .3, .32)))
def Fish():
    c = feet(Clip("Fish", 8, loop=True, desc="holds a rod in front of the belly: right hand on the grip, left hand just above it; one strike"), 15, 8, -7, 8, -18)
    ks = [(0, 34, 20, 104), (1.8, 36, 20, 104), (2.9, 34, 20, 104), (3.12, 60, 17, 109), (3.5, 48, 18, 106), (4.2, 34, 20, 104), (6, 35, 20, 104)]; v = spl([k[0] for k in ks], [k[1:] for k in ks], c.t, c.dur); e = np.radians(v[:, 0]); q = np.stack([.12 + 0 * e, np.cos(e), np.sin(e)], 1); q = norm(q); a = np.stack([-6 + 0 * e, v[:, 1], v[:, 2]], 1); b = a + q * 17; STICK["Fish"] = list(zip(a - q * 28, a + q * 170))
    for i in range(c.N - 1): c.k(c.t[i], hr=G("r", a[i], p=None, th=q[i], el=(-.8, -.6, -.4)), hl=G("l", b[i], p=None, th=q[i], el=(.75, -.35, -.6)))
    stance(c, 0, 1, .8, look=(9, 0, 0), fi=("grip", "fist", .6)); c.k(2.4, look=(12, 0, 14)); c.k(2.9, spine=(4, 4, 0)); c.k(3.15, spine=(-5, 3, -4), pelvis=(1, -4, -3)); stance(c, 4.1, -.6, .8, look=(10, 0, 0)); c.k(5.6, look=(4, 2, -34)); c.k(6.4, look=(5, 2, -30)); stance(c, 6.6, -1, .8); c.k(7.3, look=(9, 0, 0)); return c.alive(.8, breath=4, seed=18, hands=.1)


# ---------------------------------------------------------------- dance, 120 beats per minute
@clip(views=((20, 8), (110, 8)), pick=np.array([0, 8, 15, 23, 60, 68, 75, 90]))
def Dance_01():
    c = Clip("Dance_01", 4, loop=True, desc="step and touch, then arms up; 120 bpm, 8 beats"); c.k(0, fl=F(-5, 5, yaw=4, pitch=30), fr=F(-25, -2, yaw=-12), fi=("relax", "fist", .5))
    for r in range(2):
        o = r * 2.; c.step("fl", o + .02, o + .44, F(25, -2, yaw=12), h=7, heel=30, toe=8).step("fr", o + .5, o + .92, F(5, 5, yaw=-4, pitch=30), h=6, heel=34, toe=30); c.step("fr", o + 1.02, o + 1.44, F(-25, -2, yaw=-12), h=7, heel=30, toe=8).step("fl", o + 1.5, o + 1.92, F(-5, 5, yaw=4, pitch=30), h=6, heel=34, toe=30)
    for i in range(16):
        t = i * .25; on = i % 2 == 0; b = i // 2; m = (-1, 1, 1, -1)[(b + (0 if on else 1)) % 4] if False else None; x = 13 * -np.cos(np.pi * (t - .06)) ; s = -np.cos(np.pi * (t - .06)); c.k(t, pelvis=(x, -2, -10 if on else -5), prot=(5, -5 * s if on else -2 * s, 9 * np.sin(np.pi * t)), spine=(3 if on else -4, 7 * s, -14 * np.sin(np.pi * t)), head=(6 if on else -2, -5 * s, 6 * np.sin(np.pi * t)), cl=(1 if on else 7, 0))
        if t < 2: a = np.sin(np.pi * t); c.k(t, hl=Ang(22 + 26 * a, 20 + 6 * (not on), 22, 88 + 10 * (not on), 14, 0), hr=Ang(22 - 26 * a, 20 + 6 * (not on), 22, 88 + 10 * (not on), 14, 0))
        else:
            p = lambda q, z: W((SG[q] * (25 + 3 * s * SG[q]), 12, z), f=(-SG[q] * .15, .1, 1), p=(-SG[q] * .6, .75, 0), el=(SG[q] * .85, .1, -.4), s="c")
            if .2 < t - 2 < 1.7: c.k(t, hl=p("l", 40 if on else 29), hr=p("r", 40 if on else 29))
    return c.alive(.3, breath=2, seed=19, head=.6)


@clip(views=((20, 8), (110, 8)), pick=np.array([0, 8, 15, 23, 38, 60, 75, 98]))
def Dance_02():
    c = Clip("Dance_02", 4, loop=True, desc="hips and arms, feet stay; 120 bpm, 8 beats", smooth=True); c.splay = 14
    for i in range(8):                                                       # hips change side on every beat
        t = i * .5; s = 1 if i % 2 == 0 else -1; big = 1.15 if i % 4 < 2 else .9
        c.k(t, pelvis=(8.5 * s * big, -1, -8), prot=(5, -9 * s * big, -8 * s), spine=(1, 12 * s * big, 13 * s), head=(3, -5 * s, -4 * s)); c.k(t + .25, pelvis=(0, 5 * s, -12), prot=(8, 0, 0), spine=(-3, 0, 0), head=(-1, 0, 0)); c.k(t, fl=F(17, 3, yaw=14, pitch=2 if s > 0 else 26), fr=F(-17, -3, yaw=-14, pitch=26 if s > 0 else 2))
    up = lambda q, x, y, z, fx=0: W((SG[q] * x, y, z), f=(SG[q] * fx, .15, .95), p=(-SG[q] * .35, .85, .1), el=(SG[q] * .9, .15, -.2), s="c"); lo = lambda q, x, y, z: W((SG[q] * x, y, z), f=(-SG[q] * .5, .75, .1), p=(-SG[q] * .2, -.3, -.9), el=(SG[q] * .8, -.5, -.3), s="c")
    c.k(0, hl=up("l", 26, 14, 34, .3), hr=lo("r", 27, 30, -24)); c.k(.5, hl=up("l", 14, 14, 42, -.3), hr=lo("r", 36, 24, -30)); c.k(1, hl=up("l", 28, 12, 36, .35), hr=lo("r", 24, 30, -20)); c.k(1.5, hl=up("l", 24, 20, 18, 0), hr=up("r", 26, 20, 6, 0)); c.k(2, hr=up("r", 26, 14, 34, .3), hl=lo("l", 27, 30, -24)); c.k(2.5, hr=up("r", 14, 14, 42, -.3), hl=lo("l", 36, 24, -30)); c.k(3, hr=up("r", 28, 12, 36, .35), hl=lo("l", 24, 30, -20)); c.k(3.5, hr=up("r", 24, 20, 18, 0), hl=up("l", 26, 20, 6, 0)); c.k(0, fi=("relax", "flat", .5)); return c.alive(.3, breath=2, seed=20, head=.8)
