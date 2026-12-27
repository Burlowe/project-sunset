"""Writes SourceArt/Animations/ANIMS.md and anims.json from the finished clips. usage: $PY Tools/art/anims/doc.py"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skel import *; from pops import read
C = {}
for p in sorted(glob.glob(OUT + "clips/*.gz")): h, P, Q = read(p); C[h["name"]] = (h, P, Q)
f2 = lambda x: f"{x + 0:.2f}".rstrip("0").rstrip(".") if abs(x) > .004 else "0"


def roots(n):
    """root per frame in the actor's terms: forward, right, up (cm), yaw (Unreal, + = clockwise from above), relative to the start"""
    h, P, Q = C[n]; q = Q[:, 0]; y = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); return np.stack([P[:, 0, 1], -P[:, 0, 0], P[:, 0, 2], y], 1)


def table(n, step=3, extra=(), more=None):
    h = C[n][0]; r = roots(n); cv = h["curves"]; head = ["time s", "forward", "right", "up", "yaw"] + list(extra) + ([more[0]] if more else []); out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]; F = list(range(0, len(r), step)); F += [len(r) - 1] if F[-1] != len(r) - 1 else []
    for f in F: out.append("| " + " | ".join([f"{f / h['fps']:.2f}"] + [f"{x + 0:.1f}".replace("-0.0", "0.0") for x in r[f]] + [f"{cv[k][f]:.2f}" for k in extra] + ([more[1](f)] if more else [])) + " |")
    return "\n".join(out)


# start times of the climb for lower edges: first moment with the hands on the edge where the feet stay above the ground
h, P, Q = C["A_Climb_High"]; gp, gq = fk(P, Q); feet = np.minimum(gp[:, [IX["foot_l"], IX["ball_l"]], 2].min(1) - 4, gp[:, [IX["foot_r"], IX["ball_r"]], 2].min(1) - 4); st = []
for H in range(110, 180, 10): f = next(f for f in range(13, len(P)) if feet[f] + H - 180 > -2); st.append((H, f / 30))
s0 = h["start"]; se = C["A_Car_Enter_L"][0]["start"]
rows = []
for n, (h, P, Q) in C.items(): rows.append(f"| {n} | {h['length']:.2f} | {h['frames']} | {'yes' if h['loop'] else 'no'} | {'yes' if h['root_motion'] else 'no'} | {f2(h['speed']) if h.get('speed') else ''} | {h['desc']} |")
md = f"""# Own animations (/Game/Sunset/Characters/Anims)

{len(C)} AnimSequences for `/Game/Characters/Mannequins/Meshes/SK_Mannequin`, all 30 frames per second, keyed on every frame. Written in code: `Tools/art/anims` (this file and `anims.json` are generated, do not edit).

Build again: `$PY Tools/art/anims/clips.py all` (poses, contact sheets in `_preview`), `Tools/ue.sh py Tools/art/anims/import_ue.py [Name ...]` (assets), `$PY Tools/art/anims/doc.py` (this file).
Look at them: `_preview/A_<Name>.png` (own renderer, left limbs blue, right limbs orange, with props), `Tools/art/anims/uerun.sh Tools/art/anims/shoot_ue.py [Name ...]` (in Unreal, `_preview/ue`). Tests: `pops.py` (jerks), `collide.py` (car roof, walls).
Epic's reference data (only once, or after a change of the skeleton): `Tools/ue.sh py Tools/art/anims/export_ref.py`, then `$PY Tools/art/anims/ref2npz.py`.

Conventions: like Epic's clips the character looks along +Y of the mesh (mesh component turned by -90 degrees in the actor), root on the ground. "Speed" is the ground speed in cm/s at which the feet of a loop do not slide:
play rate = real speed / speed. Walks and runs carry sync markers `L` and `R` (foot touches the ground), the same names as Epic's jog, so they blend in one sync group.
Twist bones, `ik_foot_*` and `ik_hand_*` are animated too. Loops: first frame = last frame.

| Asset | seconds | frames | loop | root motion | speed cm/s | what |
|---|---|---|---|---|---|---|
{chr(10).join(rows)}

## Where things have to be (cm, relative to the root on the ground; forward / left / up)

- **Sit_Drive, Steer_L, Steer_R, Sit_Passenger**: root = point on the ground under the hips; hip point 45 up; car floor 18 up; pedals about 72 forward. Steering wheel: centre 38 forward, 81 up, diameter 37, column tilted 25 degrees
  (rim leans away from the driver at the top). Steer_L / Steer_R show the wheel turned by 62 degrees; same length and breathing as Sit_Drive, so blend by weight at the same time. If a car's wheel is elsewhere, move the seat or use hand IK (`ik_hand_l/r`).
- **Sit_Bench**: seat 45 up, front edge 24 forward, back rest 23 behind and about 88 high; the left hand lies on the back rest 67 to the left. **Sit_Lounger**: lying surface 32 up, back rest 45 degrees from 22 behind; needs 122 cm in front of the root.
- **Lean_Wall**: wall plane 33.5 behind the root.
- **Swim_Idle, Swim_Fwd**: water surface 150 above the root in both, so the capsule stays at the same height when they blend. Swim_Fwd takes a breath to the right in every cycle.
- **Phone_Idle**: phone in the right hand, screen to the face. **Film_Phone**: phone held flat between both hands, 45 in front of the eyes. **Fish**: rod grip in the right hand, left hand 17 above it, rod points 34 degrees up. **Sweep**: 128 cm stick, left hand near its top, right hand 46 below.
  Props: attach to `hand_r`; palm centre = 8 along the fingers and 2 out of the palm.
- **GetUp_Front** starts face down with the head to the front, **GetUp_Back** on the back with the feet to the front; the hips are over the root all the time and both end standing at the root.
- **Dance_01, Dance_02, Cheer**: 120 beats per minute, a beat on every half second from 0.

## Vault_Low (0.4 to 1.1 m)

Made for a wall 90 high and 30 deep. Start: root {-s0[1] if False else -C['A_Vault_Low'][0]['start'][1]:.0f} cm before the front of the wall, facing it, coming from a run (about 240 cm/s at the start, 250 at the end). Take-off 0.24 s, right hand on top 0.25 to 0.53 s, right foot lands 0.82 s, 117 behind the front of the wall.
The clip has the root motion below and two curves. For another height or depth move the root to
`up = up(t) + (Height - 90) * HeightBlend(t)`, `forward = forward(t) + (Depth - 30) * DepthBlend(t)`. Nothing else changes: hand and feet then fit the edge. Blend in 0.08 s, out 0.15 s into the jog.

{table("A_Vault_Low", 2, ("HeightBlend", "DepthBlend"))}

## Climb_High (1.1 to 2.1 m)

Made for an edge 180 high. Start: root {-s0[1]:.0f} cm before the wall, facing it. Hands on the edge 0.40 to 1.24 s (21 left and right, 9 behind the edge), left foot on top 1.33 s, right foot 1.70 s, stands 40 behind the edge at the end.
Another height: `up = up(t) + (Height - 180) * HeightBlend(t)`; from 0.40 s on everything is exact for every height. For edges lower than 180 the feet would dip into the ground during the hang, so start later (blend in 0.12 s, root at the height of the formula):
{", ".join(f"{H} cm from {t:.2f} s" for H, t in st)}.

{table("A_Climb_High", 3, ("HeightBlend",))}

## Car_Enter_L and Car_Exit_L (left front door)

Both are written around the driver's seat S = point on the ground under the hip point (45 up), looking in the driving direction; door skin 75 to the left of S. In the car's axes (X forward, Y right):
start of Car_Enter_L = S + ({se[1]:.0f}, {-se[0]:.0f}), actor yaw = car yaw + 90 (looks at the car). It ends exactly at S with the car's yaw in the first frame of Sit_Drive; Car_Exit_L starts there and ends at the first place again.
The curve `DoorAngle` (degrees, 0 = shut, + = open) belongs to the hands: hinge 66 in front of S and 74 to the left, outer handle 88 behind the hinge and 91 up. Copy it to the door while the clip plays.
Enter: hand on the handle 0.28 s, right foot in the car 1.58 s, seated 1.98 s, door shut 2.16 s, both hands on the wheel 2.48 s (control can be given at 2.2 s). Exit: door opens 0.26 s, left foot on the ground 0.90 s, upright 1.46 s, door shut 2.08 s (control can be given at 1.5 s; then shut the door yourself).
If the player stands elsewhere, first walk to the start point or blend the root in 0.25 s. For the right door or left-hand passengers mirror the clip (`MirrorDataTable`).

Car_Enter_L, root relative to its start (forward = towards the car, right = towards the rear):

{table("A_Car_Enter_L", 3, ("DoorAngle",))}

Car_Exit_L, root relative to the seat (forward = driving direction, right = away from the driver's door):

{table("A_Car_Exit_L", 3, ("DoorAngle",))}

## Hit_Stumble

{table("A_Hit_Stumble", 6)}
"""
open(OUT + "ANIMS.md", "w", encoding="utf-8", newline="\n").write(md)
json.dump({n: dict(length=h["length"], fps=30, loop=h["loop"], root_motion=h["root_motion"], speed=h.get("speed"), start=h["start"], curves=h["curves"], root_forward_right_up_yaw=[[round(float(x), 2) for x in r] for r in roots(n)] if h["root_motion"] else None) for n, (h, P, Q) in C.items()}, open(OUT + "anims.json", "w"), indent=None)
print(md[:9000])
