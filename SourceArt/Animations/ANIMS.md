# Own animations (/Game/Sunset/Characters/Anims)

99 AnimSequences (and 24 old versions `_Old`) for `/Game/Characters/Mannequins/Meshes/SK_Mannequin`, all 30 frames per second, keyed on every frame. Two sources: motions of the model Kimodo, retargeted and cleaned by `Tools/art/anims2` (column "made by"), and clips written in code by `Tools/art/anims` (this file and `anims.json` are generated, do not edit).

Build again: `$PY Tools/art/anims/clips.py all` (poses, contact sheets in `_preview`), `Tools/ue.sh py Tools/art/anims/import_ue.py [Name ...]` (assets), `$PY Tools/art/anims/doc.py` (this file).
Look at them: `_preview/A_<Name>.png` (own renderer, left limbs blue, right limbs orange, with props), `Tools/art/anims/uerun.sh Tools/art/anims/shoot_ue.py [Name ...]` (in Unreal, `_preview/ue`). Tests: `pops.py` (jerks), `collide.py` (car roof, walls).
Epic's reference data (only once, or after a change of the skeleton): `Tools/ue.sh py Tools/art/anims/export_ref.py`, then `$PY Tools/art/anims/ref2npz.py`.

Conventions: like Epic's clips the character looks along +Y of the mesh (mesh component turned by -90 degrees in the actor), root on the ground. "Speed" is the ground speed in cm/s at which the feet of a loop do not slide:
play rate = real speed / speed. Walks and runs carry sync markers `L` and `R` (foot touches the ground), the same names as Epic's jog, so they blend in one sync group.
Twist bones, `ik_foot_*` and `ik_hand_*` are animated too. Loops: first frame = last frame.

| Asset | seconds | frames | loop | root motion | speed cm/s | made by | what |
|---|---|---|---|---|---|---|---|
| A_Baton_Swing | 1.67 | 50 | no | no |  | Kimodo | strikes with a baton in the right hand from above |
| A_Block | 1.50 | 45 | yes | no |  | Kimodo | both forearms in front of the face |
| A_Car_Enter_L | 2.60 | 78 | no | yes |  | Kimodo, old one: `A_Car_Enter_L_Old` | opens the left door, gets in, closes it; ends in Sit_Drive |
| A_Car_Exit_L | 2.40 | 72 | no | yes |  | Kimodo, old one: `A_Car_Exit_L_Old` | from Sit_Drive: opens the left door, gets out, pushes it shut; ends standing beside the car, looking at it |
| A_Cheer | 2.00 | 60 | yes | no |  | code | arms up, bounces |
| A_Cheer_02 | 4.00 | 120 | yes | no |  | Kimodo | cheers with both arms up, 8 beats |
| A_Cheer_03 | 4.00 | 120 | yes | no |  | Kimodo | celebrates, fists in the air, 8 beats |
| A_Climb_High | 2.00 | 60 | no | yes |  | Kimodo, old one: `A_Climb_High_Old` | jumps to an edge, pulls up, steps on top; stands 40 cm behind the edge at the end |
| A_Cower | 3.00 | 90 | yes | no |  | code | ducked, hands over the head, trembling |
| A_Cower_02 | 4.10 | 123 | yes | no |  | Kimodo | ducked, both arms over the head, trembling |
| A_Cower_03 | 3.97 | 119 | yes | no |  | Kimodo | kneels, arms in front of the face, trembling |
| A_Crouch_Idle | 6.67 | 200 | yes | no |  | Kimodo, old one: `A_Crouch_Idle_Old` | low waiting pose, looks around, fits Crouch_Walk |
| A_Crouch_Walk | 2.20 | 66 | yes | no | 124.57 | Kimodo, old one: `A_Crouch_Walk_Old` | low sneaking walk |
| A_Cuff | 5.20 | 156 | yes | no |  | Kimodo, old one: `A_Cuff_Old` | arrested, wrists together behind the back, looks around, shifts the weight |
| A_Cuffing | 3.73 | 112 | yes | no |  | Kimodo | puts handcuffs on someone in front, hands at waist height |
| A_Dance_01 | 4.00 | 120 | yes | no |  | Kimodo, old one: `A_Dance_01_Old` | casual two step, 8 beats |
| A_Dance_02 | 4.00 | 120 | yes | no |  | Kimodo, old one: `A_Dance_02_Old` | swaying hips, 8 beats |
| A_Dance_03 | 4.00 | 120 | yes | no |  | Kimodo | hip hop on the spot, 8 beats |
| A_Dance_04 | 4.00 | 120 | yes | no |  | Kimodo | salsa steps, 8 beats |
| A_Dance_05 | 4.00 | 120 | yes | no |  | Kimodo | club dance, bounces, arms up, 8 beats |
| A_Drink_Coffee | 8.10 | 243 | yes | no |  | Kimodo | cup in the right hand, drinks |
| A_Film_Phone | 6.00 | 180 | yes | no |  | code | films with the phone held flat in both hands |
| A_Film_Phone_02 | 6.13 | 184 | yes | no |  | Kimodo | films with a phone held in both hands in front of the eyes |
| A_Fish | 8.00 | 240 | yes | no |  | code | holds a rod in front of the belly: right hand on the grip, left hand just above it; one strike |
| A_Fish_02 | 8.00 | 240 | yes | no |  | Kimodo | holds a rod in front of the belly: right hand on the grip, left hand just above it |
| A_Flee_Run | 0.93 | 28 | yes | no | 525.86 | Kimodo, old one: `A_Flee_Run_Old` | panic run, bent forward |
| A_Flee_Run_02 | 0.93 | 28 | yes | no | 533.87 | Kimodo | panic run, one arm protects the head |
| A_GetUp_Back | 2.10 | 63 | no | no |  | Kimodo, old one: `A_GetUp_Back_Old` | from lying on the back (feet to the front) to standing; the root stays under the hips |
| A_GetUp_Front | 2.00 | 60 | no | no |  | Kimodo, old one: `A_GetUp_Front_Old` | from lying face down (head to the front) to standing; the root stays under the hips |
| A_Guard_Idle | 4.70 | 141 | yes | no |  | Kimodo | fighting stance, both fists up |
| A_HandsUp | 3.00 | 90 | yes | no |  | code | surrender, palms to the front |
| A_HandsUp_02 | 8.00 | 240 | yes | no |  | Kimodo | frightened surrender, ducks and leans away |
| A_Hit_Back | 1.97 | 59 | no | no |  | Kimodo | hit or pushed from behind |
| A_Hit_Body | 1.97 | 59 | no | yes |  | Kimodo | punch in the stomach, bends over and steps back (root motion) |
| A_Hit_Front | 1.63 | 49 | no | no |  | Kimodo | punch in the face, the head snaps back |
| A_Hit_Front_02 | 1.63 | 49 | no | no |  | Kimodo | punch in the face, from the guard |
| A_Hit_Left | 1.97 | 59 | no | no |  | Kimodo | hit on the left side of the head |
| A_Hit_Right | 1.97 | 59 | no | no |  | Kimodo | hit on the right side of the head |
| A_Hit_Stumble | 1.40 | 42 | no | yes |  | Kimodo, old one: `A_Hit_Stumble_Old` | hard hit from the front, stumbles two steps back (62 cm) and finds the balance again |
| A_Idle_Look | 7.20 | 216 | yes | no |  | Kimodo, old one: `A_Idle_Look_Old` | waits, looks left and right |
| A_Idle_Look_02 | 6.97 | 209 | yes | no |  | Kimodo | waits, looks around with the whole upper body |
| A_Idle_Look_03 | 8.00 | 240 | yes | no |  | Kimodo | hands on the hips, looks around |
| A_Idle_Look_04 | 5.20 | 156 | yes | no |  | Kimodo | arms crossed, waits, shifts the weight |
| A_Idle_Look_05 | 7.67 | 230 | yes | no |  | Kimodo | stands with the weight on one leg and changes it, looks around |
| A_Jog_Relaxed | 1.47 | 44 | yes | no | 290.88 | Kimodo, old one: `A_Jog_Relaxed_Old` | beach jogger |
| A_Jog_Relaxed_02 | 1.53 | 46 | yes | no | 291.44 | Kimodo | light jog |
| A_Lean_Wall | 8.00 | 240 | yes | no |  | Kimodo, old one: `A_Lean_Wall_Old` | back on a wall 33.5 cm behind the root, one foot on the wall, arms crossed |
| A_Lean_Wall_02 | 7.67 | 230 | yes | no |  | Kimodo | back on a wall 33.5 cm behind the root, legs crossed, arms crossed |
| A_Lean_Wall_03 | 8.33 | 250 | yes | no |  | Kimodo | back on a wall 33.5 cm behind the root, hands at the sides |
| A_Look_Window | 7.20 | 216 | yes | no |  | Kimodo | leans forward and looks into a shop window, hand at the chin |
| A_Look_Window_02 | 3.67 | 110 | yes | no |  | Kimodo | leans forward and looks at something small |
| A_Phone_Call | 5.53 | 166 | yes | no |  | Kimodo | phone at the right ear, turns and looks around |
| A_Phone_Call_02 | 7.40 | 222 | yes | no |  | Kimodo | phone at the right ear, the left hand talks along |
| A_Phone_Idle | 7.73 | 232 | yes | no |  | Kimodo, old one: `A_Phone_Idle_Old` | reads a phone in the right hand, the thumb scrolls |
| A_Point | 2.47 | 74 | no | no |  | Kimodo, old one: `A_Point_Old` | points straight ahead with the right arm and lowers it again |
| A_Police_Stop | 2.97 | 89 | no | no |  | Kimodo | right arm straight ahead, palm to the front: stop |
| A_Punch_01 | 1.27 | 38 | no | no |  | Kimodo | quick left straight |
| A_Punch_02 | 1.27 | 38 | no | no |  | Kimodo | right cross |
| A_Punch_03 | 1.33 | 40 | no | no |  | Kimodo | left hook |
| A_Punch_Combo | 2.33 | 70 | no | yes |  | Kimodo | combination of several punches (root motion) |
| A_Punch_Heavy | 1.73 | 52 | no | yes |  | Kimodo | steps in and throws a heavy right punch (root motion) |
| A_Sit_Bench | 8.00 | 240 | yes | no |  | code | sits on a bench (seat 45 cm), left arm on the back rest |
| A_Sit_Bench_02 | 8.00 | 240 | yes | no |  | Kimodo | sits relaxed on a bench (seat 45 cm), hands in the lap, looks around |
| A_Sit_Bench_03 | 7.67 | 230 | yes | no |  | Kimodo | sits leaning back (seat 45 cm), legs apart |
| A_Sit_Bench_04 | 8.33 | 250 | yes | no |  | Kimodo | sits (seat 45 cm), hands on the thighs |
| A_Sit_Drive | 4.00 | 120 | yes | no |  | code | driver, hands at ten and two |
| A_Sit_Lounger | 10.00 | 300 | yes | no |  | code | sunbathing on a lounger (surface 32 cm, back rest 45 degrees), one hand behind the head |
| A_Sit_Lounger_02 | 9.67 | 290 | yes | no |  | Kimodo | sunbathing on a lounger (surface 32 cm, back rest 45 degrees), one hand behind the head |
| A_Sit_Passenger | 8.00 | 240 | yes | no |  | code | passenger, hands on the thighs, looks out of the window |
| A_Sprint_Fwd | 0.87 | 26 | yes | no | 781.16 | Kimodo, old one: `A_Sprint_Fwd_Old` | full sprint |
| A_Steer_L | 4.00 | 120 | yes | no |  | code | same as Sit_Drive with the wheel turned 62 degrees to the left; blend by weight, same time |
| A_Steer_R | 4.00 | 120 | yes | no |  | code | same as Sit_Drive with the wheel turned 62 degrees to the right; blend by weight, same time |
| A_Sweep | 2.40 | 72 | yes | no |  | code | sweeps with a broom, brush on the ground at the front right; left hand on top |
| A_Swim_Fwd | 1.80 | 54 | yes | no | 130 | code | front crawl, water surface 150 cm over the root; ground speed 130 cm/s |
| A_Swim_Idle | 2.40 | 72 | yes | no |  | code | treads water, water surface 150 cm over the root (chin height) |
| A_Take_Photo | 5.30 | 159 | yes | no |  | Kimodo | lifts a camera or phone with both hands, takes a picture, lowers it |
| A_Talk_01 | 7.60 | 228 | yes | no |  | Kimodo, old one: `A_Talk_01_Old` | talks with the right hand, then with both |
| A_Talk_02 | 7.90 | 237 | yes | no |  | Kimodo, old one: `A_Talk_02_Old` | tells something, hands in front of the belly |
| A_Talk_03 | 6.23 | 187 | yes | no |  | Kimodo | talks excitedly with both hands |
| A_Talk_04 | 6.90 | 207 | yes | no |  | Kimodo | discusses, counts on the fingers |
| A_Talk_05 | 6.77 | 203 | yes | no |  | Kimodo | tells a story with lively gestures |
| A_Talk_Angry | 7.77 | 233 | yes | no |  | Kimodo | argues angrily |
| A_Vault_Low | 1.10 | 33 | no | yes |  | Kimodo, old one: `A_Vault_Low_Old` | speed vault over a wall, right hand on top, legs pass on the left; from a run into a run |
| A_Walk_Drunk | 2.33 | 70 | yes | no | 99.49 | Kimodo | drunk, swaying |
| A_Walk_Elder | 2.47 | 74 | yes | no | 69.79 | Kimodo | old man, bent back, short steps |
| A_Walk_Hurry | 1.97 | 59 | yes | no | 164.74 | Kimodo | in a hurry |
| A_Walk_Phone | 2.47 | 74 | yes | no | 119.88 | Kimodo | walks and reads a phone in the right hand |
| A_Walk_Relaxed | 2.33 | 70 | yes | no | 133.19 | Kimodo, old one: `A_Walk_Relaxed_Old` | easy pedestrian walk, man |
| A_Walk_Relaxed_02 | 2.07 | 62 | yes | no | 149.68 | Kimodo | cool walk with a little swagger, man |
| A_Walk_Relaxed_03 | 1.90 | 57 | yes | no | 150.54 | Kimodo | confident brisk walk, man |
| A_Walk_Relaxed_04 | 2.77 | 83 | yes | no | 94.87 | Kimodo | tired slow walk, man |
| A_Walk_Relaxed_05 | 2.77 | 83 | yes | no | 95.1 | Kimodo | thoughtful slow walk, hands folded behind the back, looks at the ground |
| A_Walk_Tourist | 2.07 | 62 | yes | no | 119.82 | Kimodo | strolls and looks around |
| A_Walk_Woman | 2.13 | 64 | yes | no | 128.88 | Kimodo, old one: `A_Walk_Woman_Old` | light easy walk, woman |
| A_Walk_Woman_02 | 2.30 | 69 | yes | no | 128.86 | Kimodo | elegant walk, woman |
| A_Walk_Woman_03 | 2.10 | 63 | yes | no | 134.03 | Kimodo | cheerful walk with light steps, woman |
| A_Walk_Woman_04 | 2.10 | 63 | yes | no | 109.98 | Kimodo | self-assured slow walk with swaying hips, woman |
| A_Wave | 2.97 | 89 | no | no |  | Kimodo, old one: `A_Wave_Old` | friendly wave with the right hand |
| A_Wave_02 | 2.97 | 89 | no | no |  | Kimodo | waves with the right hand |

## Kimodo clips (column "made by")

Made with NVIDIA's motion model Kimodo-SOMA-RP-v1.2 on this PC (licences: `SourceArt/Animations/kimodo/LICENSES.md`), then retargeted to the mannequin, feet locked to the ground, loops closed. Where a first version existed it is kept as `A_<Name>_Old`.
To go back to an old version: delete `SourceArt/Animations/kimodo/clips/A_<Name>.anim.gz`, take the clip out of `Tools/art/anims2/clips2.py` and run `Tools/ue.sh py Tools/art/anims/import_ue.py <Name>`.

Build again (the model is not needed, the chosen samples are in `kimodo/picked`): `$PY Tools/art/anims2/build.py all` (or names), `Tools/ue.sh py Tools/art/anims2/import_ue2.py [Name ...]`, `$PY Tools/art/anims2/doc2.py` (this file, `anims.json`, `Content/Data/anim_sets.json`). **After** `Tools/art/anims/import_ue.py` always run `import_ue2.py`, otherwise the old versions are back.
New motions: prompts in `prompts.py`, job lists in `make_jobs.py`, `bash run_kimodo.sh encode.py <set>` or `gen.py <set>` (both through the queue), look at samples with `rank.py`, `lookb.py`, then add a line to `clips2.py`.

Rules that all of them follow: same lengths, root path and curves as before for Vault_Low, Climb_High, Car_Enter_L, Car_Exit_L, GetUp_*, Hit_Stumble (the tables below stay true);
walks and runs start when the left foot comes down, have two double steps with evenly spaced `L` markers and are shorter than 3 s (the player's code measures the ground speed only for clips below 3 s); replaced walks and runs keep their old speed within 2 percent.
Dances and cheers have a beat (hips low) every 0.5 s from the first frame, like before. Punches, hits and police gestures are new names (`Punch_*`, `Hit_*`, `Guard_Idle`, `Block`, `Police_Stop`, `Baton_Swing`, `Cuffing`): the game code still plays Epic's attacks and hits until somebody asks for these.
Lean_Wall_02 and _03: wall plane 33.5 cm behind the root, like Lean_Wall. Sit_Bench_02 to _04: seat 45 cm, nothing behind the back rest plane 23 cm behind the root. Phone_Call, Walk_Phone, Phone_Idle: phone in the right hand like before (palm centre = 8 along the fingers, 2 out of the palm). Drink_Coffee: cup in the right hand. Fish_02: rod like Fish.

## Where things have to be (true for old and new versions) (cm, relative to the root on the ground; forward / left / up)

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

Made for a wall 90 high and 30 deep. Start: root 95 cm before the front of the wall, facing it, coming from a run (about 240 cm/s at the start, 250 at the end). Take-off 0.24 s, right hand on top 0.25 to 0.53 s, right foot lands 0.82 s, 117 behind the front of the wall.
The clip has the root motion below and two curves. For another height or depth move the root to
`up = up(t) + (Height - 90) * HeightBlend(t)`, `forward = forward(t) + (Depth - 30) * DepthBlend(t)`. Nothing else changes: hand and feet then fit the edge. Blend in 0.08 s, out 0.15 s into the jog.

| time s | forward | right | up | yaw | HeightBlend | DepthBlend |
|---|---|---|---|---|---|---|
| 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 | 0.00 |
| 0.07 | 16.3 | 0.0 | 0.0 | 0.0 | 0.00 | 0.00 |
| 0.13 | 32.1 | 0.0 | 0.6 | 0.0 | 0.00 | 0.00 |
| 0.20 | 47.5 | 0.0 | 16.2 | 0.0 | 0.00 | 0.00 |
| 0.27 | 62.5 | 0.0 | 38.0 | 0.0 | 0.58 | 0.00 |
| 0.33 | 76.8 | 0.0 | 63.2 | 0.0 | 1.00 | 0.03 |
| 0.40 | 91.0 | 0.0 | 82.0 | 0.0 | 1.00 | 0.23 |
| 0.47 | 105.5 | 0.0 | 88.8 | 0.0 | 1.00 | 0.53 |
| 0.53 | 120.9 | 0.0 | 88.5 | 0.0 | 1.00 | 0.82 |
| 0.60 | 137.0 | 0.0 | 80.0 | 0.0 | 1.00 | 0.99 |
| 0.67 | 152.8 | 0.0 | 59.1 | 0.0 | 0.78 | 1.00 |
| 0.73 | 168.6 | 0.0 | 30.7 | 0.0 | 0.34 | 1.00 |
| 0.80 | 184.5 | 0.0 | 10.4 | 0.0 | 0.02 | 1.00 |
| 0.87 | 200.6 | 0.0 | 0.0 | 0.0 | 0.00 | 1.00 |
| 0.93 | 217.2 | 0.0 | 0.0 | 0.0 | 0.00 | 1.00 |
| 1.00 | 234.0 | 0.0 | 0.0 | 0.0 | 0.00 | 1.00 |
| 1.07 | 251.2 | 0.0 | 0.0 | 0.0 | 0.00 | 1.00 |
| 1.10 | 260.0 | 0.0 | 0.0 | 0.0 | 0.00 | 1.00 |

## Climb_High (1.1 to 2.1 m)

Made for an edge 180 high. Start: root 48 cm before the wall, facing it. Hands on the edge 0.40 to 1.24 s (21 left and right, 9 behind the edge), left foot on top 1.33 s, right foot 1.70 s, stands 40 behind the edge at the end.
Another height: `up = up(t) + (Height - 180) * HeightBlend(t)`; from 0.40 s on everything is exact for every height. For edges lower than 180 the feet would dip into the ground during the hang, so start later (blend in 0.12 s, root at the height of the formula):
110 cm from 0.97 s, 120 cm from 0.90 s, 130 cm from 0.77 s, 140 cm from 0.70 s, 150 cm from 0.67 s, 160 cm from 0.60 s, 170 cm from 0.43 s.

| time s | forward | right | up | yaw | HeightBlend |
|---|---|---|---|---|---|
| 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.20 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.30 | 1.4 | 0.0 | 5.4 | 0.0 | 0.07 |
| 0.40 | 4.0 | 0.0 | 18.0 | 0.0 | 1.00 |
| 0.50 | 5.0 | 0.0 | 29.1 | 0.0 | 1.00 |
| 0.60 | 6.0 | 0.0 | 42.0 | 0.0 | 1.00 |
| 0.70 | 7.2 | 0.0 | 58.8 | 0.0 | 1.00 |
| 0.80 | 8.7 | 0.0 | 78.7 | 0.0 | 1.00 |
| 0.90 | 10.7 | 0.0 | 98.7 | 0.0 | 1.00 |
| 1.00 | 14.2 | 0.0 | 117.0 | 0.0 | 1.00 |
| 1.10 | 22.2 | 0.0 | 135.3 | 0.0 | 1.00 |
| 1.20 | 32.7 | 0.0 | 151.6 | 0.0 | 1.00 |
| 1.30 | 44.0 | 0.0 | 163.9 | 0.0 | 1.00 |
| 1.40 | 58.2 | 0.0 | 175.0 | 0.0 | 1.00 |
| 1.50 | 70.0 | 0.0 | 180.0 | 0.0 | 1.00 |
| 1.60 | 78.4 | 0.0 | 180.0 | 0.0 | 1.00 |
| 1.70 | 84.6 | 0.0 | 180.0 | 0.0 | 1.00 |
| 1.80 | 86.7 | 0.0 | 180.0 | 0.0 | 1.00 |
| 1.90 | 87.6 | 0.0 | 180.0 | 0.0 | 1.00 |
| 2.00 | 88.0 | 0.0 | 180.0 | 0.0 | 1.00 |

## Car_Enter_L and Car_Exit_L (left front door)

Both are written around the driver's seat S = point on the ground under the hip point (45 up), looking in the driving direction; door skin 75 to the left of S. In the car's axes (X forward, Y right):
start of Car_Enter_L = S + (-50, -118), actor yaw = car yaw + 90 (looks at the car). It ends exactly at S with the car's yaw in the first frame of Sit_Drive; Car_Exit_L starts there and ends at the first place again.
The curve `DoorAngle` (degrees, 0 = shut, + = open) belongs to the hands: hinge 66 in front of S and 74 to the left, outer handle 88 behind the hinge and 91 up. Copy it to the door while the clip plays.
Enter: hand on the handle 0.28 s, right foot in the car 1.58 s, seated 1.98 s, door shut 2.16 s, both hands on the wheel 2.48 s (control can be given at 2.2 s). Exit: door opens 0.26 s, left foot on the ground 0.90 s, upright 1.46 s, door shut 2.08 s (control can be given at 1.5 s; then shut the door yourself).
If the player stands elsewhere, first walk to the start point or blend the root in 0.25 s. For the right door or left-hand passengers mirror the clip (`MirrorDataTable`).

Car_Enter_L, root relative to its start (forward = towards the car, right = towards the rear):

| time s | forward | right | up | yaw | DoorAngle |
|---|---|---|---|---|---|
| 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.10 | 0.0 | -0.1 | 0.0 | -0.2 | 0.00 |
| 0.20 | 0.0 | -0.3 | 0.0 | -0.7 | 0.00 |
| 0.30 | 0.0 | -0.8 | 0.0 | -1.5 | 0.00 |
| 0.40 | 0.0 | -1.3 | 0.0 | -2.6 | 9.74 |
| 0.50 | 0.0 | -2.0 | 0.0 | -4.0 | 19.91 |
| 0.60 | 0.7 | -5.7 | 0.0 | -10.0 | 32.24 |
| 0.70 | 2.7 | -13.8 | 0.0 | -22.7 | 46.87 |
| 0.80 | 5.6 | -23.8 | 0.0 | -38.6 | 57.78 |
| 0.90 | 9.2 | -33.1 | 0.0 | -54.3 | 60.00 |
| 1.00 | 13.2 | -39.3 | 0.0 | -66.3 | 60.00 |
| 1.10 | 18.1 | -41.9 | 0.0 | -73.9 | 60.00 |
| 1.20 | 25.2 | -43.6 | 0.0 | -80.2 | 60.00 |
| 1.30 | 34.0 | -45.0 | 0.0 | -84.0 | 60.00 |
| 1.40 | 47.4 | -46.4 | 0.0 | -86.0 | 60.00 |
| 1.50 | 65.8 | -47.8 | 0.0 | -87.7 | 60.00 |
| 1.60 | 85.3 | -49.0 | 0.0 | -89.0 | 59.14 |
| 1.70 | 101.7 | -49.8 | 0.0 | -89.8 | 51.49 |
| 1.80 | 111.3 | -50.0 | 0.0 | -90.0 | 41.00 |
| 1.90 | 117.0 | -50.0 | 0.0 | -90.0 | 27.68 |
| 2.00 | 118.0 | -50.0 | 0.0 | -90.0 | 12.46 |
| 2.10 | 118.0 | -50.0 | 0.0 | -90.0 | 2.74 |
| 2.20 | 118.0 | -50.0 | 0.0 | -90.0 | -0.00 |
| 2.30 | 118.0 | -50.0 | 0.0 | -90.0 | -0.00 |
| 2.40 | 118.0 | -50.0 | 0.0 | -90.0 | -0.00 |
| 2.50 | 118.0 | -50.0 | 0.0 | -90.0 | -0.00 |
| 2.60 | 118.0 | -50.0 | 0.0 | -90.0 | -0.00 |

Car_Exit_L, root relative to the seat (forward = driving direction, right = away from the driver's door):

| time s | forward | right | up | yaw | DoorAngle |
|---|---|---|---|---|---|
| 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.20 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 |
| 0.30 | 0.0 | 0.0 | 0.0 | 0.0 | 5.32 |
| 0.40 | 0.0 | 0.0 | 0.0 | 0.0 | 18.37 |
| 0.50 | 0.0 | -1.7 | 0.0 | -1.5 | 31.58 |
| 0.60 | 0.0 | -6.8 | 0.0 | -5.3 | 47.40 |
| 0.70 | -0.2 | -15.5 | 0.0 | -9.1 | 58.73 |
| 0.80 | -0.9 | -30.8 | 0.0 | -13.7 | 60.00 |
| 0.90 | -2.2 | -49.3 | 0.0 | -18.4 | 60.00 |
| 1.00 | -3.7 | -67.6 | 0.0 | -22.1 | 60.00 |
| 1.10 | -5.6 | -81.9 | 0.0 | -23.9 | 60.00 |
| 1.20 | -8.4 | -91.2 | 0.0 | -20.7 | 60.00 |
| 1.30 | -12.9 | -98.5 | 0.0 | -10.6 | 60.00 |
| 1.40 | -18.4 | -104.1 | 0.0 | 0.6 | 60.00 |
| 1.50 | -26.1 | -109.4 | 0.0 | 14.9 | 60.00 |
| 1.60 | -34.9 | -114.0 | 0.0 | 31.3 | 60.00 |
| 1.70 | -42.4 | -117.1 | 0.0 | 47.3 | 54.29 |
| 1.80 | -46.5 | -118.0 | 0.0 | 60.4 | 40.00 |
| 1.90 | -48.9 | -118.0 | 0.0 | 72.1 | 21.79 |
| 2.00 | -50.0 | -118.0 | 0.0 | 80.0 | 4.80 |
| 2.10 | -50.0 | -118.0 | 0.0 | 84.0 | -0.00 |
| 2.20 | -50.0 | -118.0 | 0.0 | 87.1 | -0.00 |
| 2.30 | -50.0 | -118.0 | 0.0 | 89.2 | -0.00 |
| 2.40 | -50.0 | -118.0 | 0.0 | 90.0 | -0.00 |

## Hit_Stumble

| time s | forward | right | up | yaw |
|---|---|---|---|---|
| 0.00 | 0.0 | 0.0 | 0.0 | 0.0 |
| 0.20 | -13.3 | 0.0 | 0.0 | 0.0 |
| 0.40 | -39.5 | 0.0 | 0.0 | 0.0 |
| 0.60 | -54.6 | 0.0 | 0.0 | 0.0 |
| 0.80 | -62.0 | 0.0 | 0.0 | 0.0 |
| 1.00 | -62.0 | 0.0 | 0.0 | 0.0 |
| 1.20 | -62.0 | 0.0 | 0.0 | 0.0 |
| 1.40 | -62.0 | 0.0 | 0.0 | 0.0 |
