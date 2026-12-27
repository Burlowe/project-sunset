"""Walks and runs: loops with the root on the spot. The table in ANIMS.md gives the ground speed at which the feet do not slide."""
from __main__ import clip, REG
from gait import *
ONE = lambda f0, f1, n=8: np.linspace(f0, f1, n, endpoint=False).round().astype(int)


@clip(pick=ONE(0, 32), views=((90, 6), (15, 8)))
def Walk_Relaxed(): return gait("Walk_Relaxed", 1.067, 142, cycles=2, down=2.8, lean=4.5, tilt=3.5, look=(3, 0, 0), desc="easy pedestrian walk")


@clip(pick=ONE(0, 30), views=((90, 6), (15, 8)), mesh="SKM_Quinn_Simple")
def Walk_Woman(): return gait("Walk_Woman", 1.0, 128, cycles=2, width=4.5, down=2.4, sway=3.4, plist=7.5, prot=8, chest=5, bob=1.9, lean=3, tilt=4, toe_out=3, look=(1, 0, 0), arm=(-2, 19), out=11, turn=4, elbow=(18, 14), pron=2, wrist=2, seed=8, desc="lighter walk, narrow track, more hips")


@clip(pick=ONE(0, 22), views=((90, 6), (15, 8)))
def Jog_Relaxed(): return gait("Jog_Relaxed", .7333, 212, cycles=2, width=6, style=RUN, down=6.5, bob=4.2, sway=1.6, plist=4, prot=7, chest=9, lean=8, tilt=7, look=(4, 0, 0), toe_out=5, arm=(-6, 27), out=12, turn=26, elbow=(82, 16), pron=8, wrist=0, seed=5, vary=.04, fingers=("relax", "fist", .55), desc="beach jogger")


@clip(pick=ONE(0, 16), views=((90, 6), (15, 8)))
def Sprint_Fwd(): return gait("Sprint_Fwd", .5333, 420, cycles=2, width=5, style=SPRINT, down=9, bob=4.0, sway=1.0, plist=5, prot=10, chest=13, lean=17, tilt=12, look=(6, 0, 0), toe_out=3, arm=(-4, 50), out=9, turn=20, elbow=(84, 26), pron=4, wrist=-4, seed=6, vary=.03, head=.1, clav=(3, 4), fingers=("flat", "relax", .45), desc="full sprint")


@clip(pick=[0, 3, 6, 10, 28, 34, 38, 44], views=((90, 6), (15, 8)))
def Flee_Run():
    c = gait("Flee_Run", .5333, 285, cycles=4, width=7, style=dict(RUN, duty=.33), down=9, bob=4.6, sway=2.2, plist=5, prot=9, chest=11, lean=11, tilt=8, look=(2, 0, 0), toe_out=6, arm=(24, 34), out=24, turn=18, elbow=(88, 34), pron=30, wrist=-18, seed=11, vary=.12, head=.35, clav=(9, 3), fingers=("spread", "relax", .4), desc="panic run, looks back once in the loop")
    x = c.t / c.dur; w = sstep((x - .30) / .14) * (1 - sstep((x - .62) / .16)); c.plus("head", np.stack([4 * w, 6 * w, 62 * w], 1)); c.plus("spine", np.stack([-2 * w, 4 * w, 20 * w], 1)); return c


@clip(pick=ONE(0, 32), views=((90, 6), (15, 8)))
def Crouch_Walk():
    c = gait("Crouch_Walk", 1.067, 132, cycles=2, width=10, down=25, bob=1.6, sway=3, plist=3, prot=7, chest=3, lean=30, tilt=16, look=(4, 0, 0), toe_out=9, arm=(22, 9), out=16, turn=24, elbow=(68, 8), pron=20, wrist=4, seed=9, vary=.05, heelk=.75, clav=(3, 6), fingers=("relax", "fist", .3), desc="low sneaking walk")
    return c
