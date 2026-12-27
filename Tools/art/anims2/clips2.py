"""The list of clips made from Kimodo motions: which sample, which part, how it is finished. Used by build.py."""
from __main__ import *


# ------------------------------------------------------------------ walks and runs (speeds of replaced clips stay as they were: the crowd code knows them by number)
@clip
def Walk_Relaxed(): return walk("Walk_Relaxed", "walk_m1_0", 4, 133.12, desc="easy pedestrian walk, man")
@clip
def Walk_Relaxed_02(): return walk("Walk_Relaxed_02", "walk_m3_1", 3, 150, desc="cool walk with a little swagger, man")
@clip
def Walk_Relaxed_03(): return walk("Walk_Relaxed_03", "walk_m3_0", 5, 150, desc="confident brisk walk, man")
@clip
def Walk_Relaxed_04(): return walk("Walk_Relaxed_04", "walk_m2_0", 2, 95, desc="tired slow walk, man")
@clip
def Walk_Relaxed_05(): return walk("Walk_Relaxed_05", "walk_m2_1", 4, 95, desc="thoughtful slow walk, hands folded behind the back, looks at the ground")
@clip
def Walk_Woman(): return walk("Walk_Woman", "walk_w1_0", 5, 128, desc="light easy walk, woman")
@clip
def Walk_Woman_02(): return walk("Walk_Woman_02", "walk_w1_1", 4, 128, desc="elegant walk, woman")
@clip
def Walk_Woman_03(): return walk("Walk_Woman_03", "walk_w2_1", 2, 135, desc="cheerful walk with light steps, woman")
@clip
def Walk_Woman_04(): return walk("Walk_Woman_04", "walk_w3_1", 0, 110, desc="self-assured slow walk with swaying hips, woman")
@clip
def Jog_Relaxed(): return walk("Jog_Relaxed", "jog_0", 5, 289.09, desc="beach jogger")
@clip
def Jog_Relaxed_02(): return walk("Jog_Relaxed_02", "jog_1", 5, 289.09, desc="light jog")
@clip
def Walk_Phone(): return walk("Walk_Phone", "walk_x_0", 2, 120, desc="walks and reads a phone in the right hand", handfix=screen("r", .9, (0, .3, 1)), headq=euler(12., 0., -6.), fingers=dict(l="relax", r="phone"))
@clip
def Walk_Tourist(): return walk("Walk_Tourist", "walk_x_3", 3, 120, desc="strolls and looks around")
@clip
def Walk_Elder(): return walk("Walk_Elder", "walk_x_2", 2, 70, desc="old man, bent back, short steps")
@clip
def Walk_Drunk(): return walk("Walk_Drunk", "walk_x_1", 3, 100, desc="drunk, swaying")
@clip
def Walk_Hurry(): return walk("Walk_Hurry", "walk_x_4", 3, 165, desc="in a hurry")
@clip
def Sprint_Fwd(): return walk("Sprint_Fwd", "sprint_0_v560", 5, 787.5, cycles=1, tile=2, set_="b", up=6, fingers=("flat", "relax", .4), desc="full sprint")
@clip
def Flee_Run(): return walk("Flee_Run", "flee_1_v534", 0, 534.38, cycles=1, tile=2, set_="b", up=16, headq=euler(-10., 0., 0.), fingers=("spread", "relax", .3), desc="panic run, bent forward")
@clip
def Flee_Run_02(): return walk("Flee_Run_02", "flee_0_v534", 6, 534.38, cycles=1, tile=2, set_="b", up=8, fingers=("spread", "relax", .3), desc="panic run, one arm protects the head")


# ------------------------------------------------------------------ over walls, into cars: root path, length and curves of the first version
def overbox(start, H, D, clear=1.5, near=9., after=dict(l=0., r=0.)):
    """keeps a foot out of the wall (front at y = 0, height H, depth D): lifts it over the edge early enough"""
    def fix(s, an, Rf, c):
        o = np.array(start[:3]); need = np.zeros(len(an)); back = np.zeros(len(an))
        for p, r in ((HEELT, 0.), (BALLT[s], BALLZ), (BALLT[s] + A(0, 6.5, 0), BALLZ)):
            q = an + o + qv(Rf, np.broadcast_to(p, an.shape)); ins = sstep((q[:, 1] + near) / near) * (1 - sstep((q[:, 1] - D) / near)); need = np.maximum(need, np.where((q[:, 2] > H * .55) & (c.t >= after[s]), (H + clear + r - q[:, 2]) * ins, 0)); back = np.maximum(back, np.where((c.t < after[s]) & (q[:, 2] < H - 2), q[:, 1] + 1.5, 0))
        return an + Zup * gsm(np.maximum(need, 0), 1.6, False, 3)[:, None] - A(0, 1., 0) * gsm(np.maximum(back, 0), 1.6, False, 3)[:, None]
    return fix


@clip
def Vault_Low(): return fitted("Vault_Low", "b", "vault_k3", 6, 24, [("r", .25, .52, .08)], shift=(0, -192), soft=.7, footfix=overbox(old("Vault_Low")[0]["start"], 90, 30), fingers=[(0, "relax"), (.2, "flat"), (.5, "flat"), (.8, "relax")])


@clip
def Climb_High(): return fitted("Climb_High", "b", "climb_k6", 0, 10, [("l", .42, 1.20, .17), ("r", .42, 1.20, .17)], footfix=overbox(old("Climb_High")[0]["start"], 180, 400, after=dict(l=1.02, r=1.36)), ground=dict(l=np.where(np.arange(61) > 34, 180., 0), r=np.where(np.arange(61) > 40, 180., 0)), contacts=dict(l=[(.3, 1.25, 0, 0), (1.42, 2., 1, 1)], r=[(.3, 1.6, 0, 0), (1.8, 2., 1, 1)]), fingers=[(0, "relax"), (.3, "flat"), (.45, "hold"), (.9, "flat"), (1.2, "flat"), (1.6, "relax")])


UPW = lambda a, b: (lambda t: sstep((t - a) / (b - a)))
def sill(start, clear=38., lo=52., hi=78.):
    """lifts a foot that crosses the door sill (x = distance to the left of the seat) and keeps it above the car floor (18 cm)"""
    def fix(s, an, Rf, c):
        x = (qv(euler(0., 0., start[3]), an) + np.array(start[:3]))[:, 0]; bump = sstep((x - lo + 12) / 12) * (1 - sstep((x - hi) / 10)); ins = 18.3 * (1 - sstep((x - lo + 6) / 10)); need = np.maximum(0, np.maximum(clear * bump, ins) - (an[:, 2] - ANKZ)); return an + Zup * gsm(need, 1.6, False, 3)[:, None]
    return fix


@clip
def Car_Enter_L(): return fitted("Car_Enter_L", "b", "carin_k6", 0, 0, [("l", .30, .56, .18), ("l", 1.1, 1.40, .2), ("l", 1.8, 2.6, .2), ("r", 1.65, 2.6, .28)], back=UPW(2.05, 2.5), footfix=sill(old("Car_Enter_L")[0]["start"]), contacts=dict(r=[(1.2, 2.6, 0, 0)], l=[(1.5, 2.6, 0, 0)]), fingers=dict(l=[(0, "relax"), (.28, "hold"), (.56, "hold"), (.8, "relax"), (1.06, "hold"), (1.45, "hold"), (1.62, "relax"), (1.78, "grip"), (2.17, "grip"), (2.3, "relax"), (2.48, ("grip", "relax", .15))], r=[(0, "relax"), (1.4, "relax"), (1.75, ("grip", "relax", .15)), (2.6, ("grip", "relax", .15))]))


@clip
def Car_Exit_L(): return fitted("Car_Exit_L", "b", "carout_k8", 6, 0, [("l", 0, .47, .2), ("r", 0, .3, .2), ("l", 1.82, 2.06, .2)], back=lambda t: 1 - UPW(.1, .4)(t), footfix=sill([0, 0, 0, 0]), contacts=dict(l=[(0, .78, 0, 0)], r=[(0, 1.05, 0, 0)]), fingers=dict(l=[(0, ("grip", "relax", .15)), (.12, "relax"), (.24, "grip"), (.47, "grip"), (.7, "relax"), (1.6, "relax"), (1.8, "flat"), (2.06, "flat"), (2.4, "relax")], r=[(0, ("grip", "relax", .15)), (.3, ("grip", "relax", .15)), (.5, "relax")]))


@clip
def Hit_Stumble(): return fitted("Hit_Stumble", "b", "stumble_k0", 5, 0, fingers=[(0, "relax"), (.25, ("spread", "relax", .4)), (.8, "relax")])
@clip
def GetUp_Front(): return onfloor(lambda L: fitted("GetUp_Front", "b", "getup_front_k1", 1, 0, frames=(14, 75), lift=L, contacts=dict(l=[(0, .5, 0, 0)], r=[(0, .5, 0, 0)]), fingers=[(0, "relax"), (.4, "flat"), (1.1, "flat"), (1.5, "relax")]))
@clip
def GetUp_Back(): return onfloor(lambda L: fitted("GetUp_Back", "b", "getup_back_k1", 1, 0, frames=(14, 78), lift=L, fingers=[(0, "relax"), (.4, "flat"), (1.1, "flat"), (1.5, "relax")]))


# ------------------------------------------------------------------ leaning on a wall (plane 33.5 cm behind the root)
def wall(name, job, i, lo, hi, y=-33.5, **k):
    c = stand(name, job, i, lo, hi, "b", False, keep=True, breath=1.1, **k); v, _ = skinpts(c, sel=TORSO); d = y - float(np.median(v[..., 1].min(1))) - .4; x = float(c.P[:, 1, 0].mean()); return shiftclip(c, A(-x, d, 0))
def shiftclip(c, d):
    """moves a finished clip sideways on the ground"""
    c.P[:, 1] += d; c.finish(); return c


@clip
def Lean_Wall(): return wall("Lean_Wall", "lean_k0", 0, 150, 240, look=("a", "idle2_0", 3, 5, 265), amount=.8, frames=240, desc="back on a wall 33.5 cm behind the root, one foot on the wall, arms crossed")
@clip
def Lean_Wall_02(): return wall("Lean_Wall_02", "lean_k1", 5, 120, 200, win=(40, 235), look=("a", "idle2_0", 5, 5, 265), amount=.7, frames=230, desc="back on a wall 33.5 cm behind the root, legs crossed, arms crossed")
@clip
def Lean_Wall_03(): return wall("Lean_Wall_03", "lean_k1", 0, 120, 200, win=(40, 235), look=("a", "idle2_1", 4, 5, 265), amount=.8, frames=250, desc="back on a wall 33.5 cm behind the root, hands at the sides")


# ------------------------------------------------------------------ crouching
@clip
def Crouch_Walk(): return walk("Crouch_Walk", "crouch_walk_0", 5, 123.75, desc="low sneaking walk", up=14, headq=euler(-8., 0., 0.))


# ------------------------------------------------------------------ standing
@clip
def Idle_Look(): return stand("Idle_Look", "idle2_0", 5, 190, 240, desc="waits, looks left and right")
@clip
def Idle_Look_02(): return stand("Idle_Look_02", "idle2_0", 2, 190, 240, desc="waits, looks around with the whole upper body")
@clip
def Idle_Look_03(): return stand("Idle_Look_03", "idle3_0", 1, 120, 200, look=("a", "idle2_1", 4, 5, 265), amount=.7, breath=1., frames=240, desc="hands on the hips, looks around")
@clip
def Idle_Look_04(): return stand("Idle_Look_04", "idle4_1", 0, 150, 240, breath=.6, desc="arms crossed, waits, shifts the weight")
@clip
def Talk_01(): return stand("Talk_01", "talk1_0", 2, 170, 240, desc="talks with the right hand, then with both")
@clip
def Talk_02(): return stand("Talk_02", "talk2_1", 0, 170, 240, desc="tells something, hands in front of the belly")
@clip
def Talk_03(): return stand("Talk_03", "talk3_0", 4, 165, 240, desc="talks excitedly with both hands")
@clip
def Talk_04(): return stand("Talk_04", "talk4_1", 2, 180, 240, desc="discusses, counts on the fingers")
@clip
def Talk_05(): return stand("Talk_05", "talk3_1", 5, 180, 240, desc="tells a story with lively gestures")
@clip
def Talk_Angry(): return stand("Talk_Angry", "talk4_0", 5, 190, 240, desc="argues angrily")
@clip
def Phone_Call(): return stand("Phone_Call", "phone_call_0", 2, 160, 240, handfix=goal(EAR), fingers=dict(l="relax", r="phone"), desc="phone at the right ear, turns and looks around")
@clip
def Phone_Call_02(): return stand("Phone_Call_02", "phone_call_1", 3, 200, 240, flip=True, handfix=goal(EAR), fingers=dict(l="relax", r="phone"), desc="phone at the right ear, the left hand talks along")
@clip
def Crouch_Idle(): return stand("Crouch_Idle", "crouch_idle_1", 0, 110, 150, look=("a", "idle2_1", 4, 5, 265), amount=.45, breath=1.4, secs=2.4, frames=200, nod=-10., up=20., desc="low waiting pose, looks around, fits Crouch_Walk")
@clip
def Cower_02(): return stand("Cower_02", "cower_k0", 0, 100, 160, "b", False, breath=1.2, secs=1.2, desc="ducked, both arms over the head, trembling")
@clip
def Sit_Lounger_02(): return stand("Sit_Lounger_02", "lounger_k1", 4, 150, 240, "b", False, keep=True, feet="free", dz=1.5, look=("a", "idle2_0", 3, 5, 265), amount=.6, breath=1.6, secs=4., frames=290, fingers=dict(l="soft", r="relax"), desc="sunbathing on a lounger (surface 32 cm, back rest 45 degrees), one hand behind the head")


# ------------------------------------------------------------------ dancing, cheering: a beat every half second from the first frame (120 per minute)
W_ = (20, 294)
@clip
def Dance_01(): return dance("Dance_01", "dance1_1", 3, (110, 294), beats=(8,), desc="casual two step, 8 beats")
@clip
def Dance_02(): return dance("Dance_02", "dance2_0", 0, W_, desc="swaying hips, 8 beats")
@clip
def Dance_03(): return onfloor(lambda L: dance("Dance_03", "dance4_1", 4, (80, 294), desc="hip hop on the spot, 8 beats", lift=L), loop=True)
@clip
def Dance_04(): return onfloor(lambda L: dance("Dance_04", "dance4_0", 0, W_, desc="salsa steps, 8 beats", lift=L), loop=True)
@clip
def Dance_05(): return dance("Dance_05", "dance3_0", 0, W_, desc="club dance, bounces, arms up, 8 beats")
@clip
def Cheer_02(): return dance("Cheer_02", "cheer_0", 4, (60, 264), beats=(8,), desc="cheers with both arms up, 8 beats")
@clip
def Cheer_03(): return dance("Cheer_03", "cheer_1", 3, (90, 264), beats=(8,), desc="celebrates, fists in the air, 8 beats")


# ------------------------------------------------------------------ phone, camera, things in the hands
@clip
def Idle_Look_05(): return stand("Idle_Look_05", "idle1_0_sw", 0, 150, 220, "b", look=("a", "idle2_0", 3, 5, 265), amount=.8, breath=.8, frames=230, desc="stands with the weight on one leg and changes it, looks around")
@clip
def Phone_Idle(): return stand("Phone_Idle", "phone_look_0_sw", 0, 200, 240, "b", breath=.7, nod=8., handfix=screen("r", .95, (0, .25, 1)), fingers=dict(l="relax", r="phone"), post=scroll, desc="reads a phone in the right hand, the thumb scrolls")
@clip
def Film_Phone_02(): return stand("Film_Phone_02", "film_0", 1, 170, 240, breath=.6, handboth=hold2(16, 5, 40), fingers="hold", desc="films with a phone held in both hands in front of the eyes")
@clip
def Take_Photo(): return stand("Take_Photo", "photo_0", 2, 130, 200, desc="lifts a camera or phone with both hands, takes a picture, lowers it")
@clip
def Drink_Coffee(): return stand("Drink_Coffee", "coffee_0", 1, 200, 245, breath=.5, fingers=dict(l="relax", r="hold"), desc="cup in the right hand, drinks")
@clip
def Look_Window(): return stand("Look_Window", "window_0", 3, 190, 240, breath=.8, desc="leans forward and looks into a shop window, hand at the chin")
@clip
def Look_Window_02(): return stand("Look_Window_02", "window_0", 2, 110, 150, breath=.8, desc="leans forward and looks at something small")
@clip
def Fish_02(): return stand("Fish_02", "fish_0", 0, 130, 200, breath=.7, look=("a", "idle2_1", 4, 5, 265), amount=.35, frames=240, handboth=stick("l", 17., stickdir=lambda I, a, b: norm(b - a) * .15 + A(.05, .83, .56), off=(-2, -7, 0)), fingers=("grip", "fist", .6), desc="holds a rod in front of the belly: right hand on the grip, left hand just above it")


# ------------------------------------------------------------------ sitting: seat 45 cm high, hips over the root, back rest from 23 cm behind
SEAT = lambda n: n.startswith(("pelvis", "thigh"))
def bench(name, job, i, lo, hi, set_="a", post=True, z=45., back=-23., **k):
    c = stand(name, job, i, lo, hi, set_, post, at=(0., 0.), **k); v, bn = skinpts(c, 5); s_ = np.array([SEAT(b) for b in bn]); t_ = np.array([TORSO(b) for b in bn]); near = np.abs(v[..., 1]) < 14; lowz = np.array([v[f][s_ & near[f], 2].min() for f in range(len(v))]); d = z - .5 - float(np.median(lowz)); mb = float(np.median(v[:, t_, 1].min(1))); return stand(name, job, i, lo, hi, set_, post, at=(0., max(0., back - mb)), pelvis=A(0, 0, d), **k)
@clip
def Sit_Bench_02(): return bench("Sit_Bench_02", "bench1_0", 3, 170, 240, look=("a", "idle2_0", 3, 5, 265), amount=.8, breath=1.2, frames=240, desc="sits relaxed on a bench (seat 45 cm), hands in the lap, looks around")
@clip
def Sit_Bench_03(): return bench("Sit_Bench_03", "bench1_1", 1, 120, 200, look=("a", "idle2_1", 4, 5, 265), amount=.6, breath=1.3, frames=230, desc="sits leaning back (seat 45 cm), legs apart")
@clip
def Sit_Bench_04(): return bench("Sit_Bench_04", "bench2_1", 2, 180, 240, look=("a", "idle2_0", 5, 5, 265), amount=.6, breath=1.2, frames=250, desc="sits (seat 45 cm), hands on the thighs")


# ------------------------------------------------------------------ gestures, police, fight
@clip
def HandsUp_02(): return stand("HandsUp_02", "hands_up_1", 3, 200, 240, fingers=("spread", "relax", .35), desc="frightened surrender, ducks and leans away")
@clip
def Cower_03(): return onfloor(lambda L: stand("Cower_03", "cower_1", 3, 115, 160, breath=1.2, secs=1.4, desc="kneels, arms in front of the face, trembling", lift=L), loop=True, knees=True, it=9)
@clip
def Wave(): return once("Wave", "wave_1", 1, 0, None, fingers=dict(l="relax", r=[(0, "relax"), (.6, ("flat", "spread", .4)), (2., ("flat", "spread", .4)), (2.5, "relax")]), desc="friendly wave with the right hand")
@clip
def Wave_02(): return once("Wave_02", "wave_0", 2, 0, None, fingers=dict(l="relax", r=[(0, "relax"), (.8, ("flat", "spread", .4)), (2.2, ("flat", "spread", .4)), (2.8, "relax")]), desc="waves with the right hand")
@clip
def Point(): return once("Point", "point_1", 1, 0, None, aim="r", fingers=dict(l="relax", r=[(0, "relax"), (.35, "point"), (1.5, "point"), (1.9, "relax")]), desc="points straight ahead with the right arm and lowers it again")
@clip
def Police_Stop(): return once("Police_Stop", "police_stop_0", 0, 0, None, aim="r", fingers=dict(l="relax", r=[(0, "relax"), (.4, "flat"), (1.9, "flat"), (2.4, "relax")]), desc="right arm straight ahead, palm to the front: stop")
@clip
def Baton_Swing(): return onfloor(lambda L: once("Baton_Swing", "baton_0", 1, 6, 56, aim="r", fingers=dict(l="fist", r=("grip", "fist", .7)), desc="strikes with a baton in the right hand from above", lift=L))
@clip
def Cuffing(): return stand("Cuffing", "cuffing_0", 0, 80, 140, desc="puts handcuffs on someone in front, hands at waist height")
@clip
def Cuff(): return stand("Cuff", "cuffed_1", 4, 130, 200, breath=.8, handboth=together(7.5), desc="arrested, wrists together behind the back, looks around, shifts the weight")
@clip
def Guard_Idle(): return stand("Guard_Idle", "guard_1", 0, 100, 160, breath=1.4, secs=1.8, fingers="fist", desc="fighting stance, both fists up")
@clip
def Block(): return stand("Block", "block_0", 1, 45, 60, wv=2., breath=1., secs=1.6, fingers="fist", desc="both forearms in front of the face")
@clip
def Punch_01(): return once("Punch_01", "jab_1", 0, 6, 44, aim="l", fingers="fist", desc="quick left straight")
@clip
def Punch_02(): return once("Punch_02", "cross_1", 1, 6, 44, aim="r", fingers="fist", desc="right cross")
@clip
def Punch_03(): return onfloor(lambda L: once("Punch_03", "hook_0", 1, 6, 46, aim="l", fingers="fist", desc="left hook", lift=L))
@clip
def Punch_Heavy(): return once("Punch_Heavy", "heavy_1", 0, 4, 56, aim="r", move=True, fingers="fist", desc="steps in and throws a heavy right punch (root motion)")
@clip
def Punch_Combo(): return onfloor(lambda L: once("Punch_Combo", "combo_1", 2, 14, 84, move=True, fingers="fist", desc="combination of several punches (root motion)", lift=L))
@clip
def Hit_Front(): return once("Hit_Front", "hit_face_1", 1, 0, None, fingers="relax", desc="punch in the face, the head snaps back")
@clip
def Hit_Front_02(): return once("Hit_Front_02", "hit_face_0", 1, 0, None, fingers="fist", desc="punch in the face, from the guard")
@clip
def Hit_Body(): return once("Hit_Body", "hit_body_1", 3, 0, None, move=True, fingers="relax", desc="punch in the stomach, bends over and steps back (root motion)")
@clip
def Hit_Left(): return once("Hit_Left", "hit_side_0", 0, 0, None, desc="hit on the left side of the head")
@clip
def Hit_Right(): return once("Hit_Right", "hit_side_1", 0, 0, None, desc="hit on the right side of the head")
@clip
def Hit_Back(): return once("Hit_Back", "hit_back_1", 1, 0, None, desc="hit or pushed from behind")
