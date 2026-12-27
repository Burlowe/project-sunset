"""Writes ANIMS.md and anims.json (first version + Kimodo clips) and Content/Data/anim_sets.json. usage: $PY Tools/art/anims2/doc2.py       (runs Tools/art/anims/doc.py first)"""
import subprocess
from soma import *
from pops import read
import glob
ROOTD = os.path.abspath(HERE + "/../../..").replace("\\", "/"); subprocess.run([sys.executable, HERE + "/../anims/doc.py"], check=True, stdout=subprocess.DEVNULL)
SETS = {                                                                   # set -> clips in the order of quality; only clips that exist are written
    "walk_m": ["Walk_Relaxed", "Walk_Relaxed_02", "Walk_Relaxed_03", "Walk_Relaxed_04", "Walk_Relaxed_05"], "walk_f": ["Walk_Woman", "Walk_Woman_02", "Walk_Woman_03", "Walk_Woman_04"], "walk_tourist": ["Walk_Tourist"], "walk_phone": ["Walk_Phone"], "walk_elder": ["Walk_Elder"], "walk_drunk": ["Walk_Drunk"], "walk_hurry": ["Walk_Hurry"],
    "jog": ["Jog_Relaxed", "Jog_Relaxed_02"], "sprint": ["Sprint_Fwd"], "flee": ["Flee_Run", "Flee_Run_02"], "crouch_idle": ["Crouch_Idle"], "crouch_walk": ["Crouch_Walk"],
    "idle": ["Idle_Look", "Idle_Look_02", "Idle_Look_03", "Idle_Look_04", "Idle_Look_05"], "talk": ["Talk_01", "Talk_02", "Talk_03", "Talk_04", "Talk_05"], "talk_angry": ["Talk_Angry"], "phone_call": ["Phone_Call", "Phone_Call_02"], "phone_look": ["Phone_Idle"], "film": ["Film_Phone", "Film_Phone_02"], "photo": ["Take_Photo"],
    "bench": ["Sit_Bench", "Sit_Bench_02", "Sit_Bench_03", "Sit_Bench_04"], "lounger": ["Sit_Lounger", "Sit_Lounger_02"], "passenger": ["Sit_Passenger", "Sit_Passenger_02"], "lean": ["Lean_Wall", "Lean_Wall_02", "Lean_Wall_03"], "dance": ["Dance_01", "Dance_02", "Dance_03", "Dance_04", "Dance_05"], "cheer": ["Cheer", "Cheer_02", "Cheer_03"], "wave": ["Wave", "Wave_02"], "point": ["Point", "Point_02"],
    "cower": ["Cower", "Cower_02", "Cower_03"], "hands_up": ["HandsUp", "HandsUp_02"], "coffee": ["Drink_Coffee"], "window": ["Look_Window", "Look_Window_02"], "sweep": ["Sweep"], "fish": ["Fish", "Fish_02"],
    "punch": ["Punch_01", "Punch_02", "Punch_03"], "punch_heavy": ["Punch_Heavy"], "punch_combo": ["Punch_Combo"], "guard": ["Guard_Idle"], "block": ["Block"], "hit_front": ["Hit_Front", "Hit_Front_02"], "hit_body": ["Hit_Body"], "hit_left": ["Hit_Left"], "hit_right": ["Hit_Right"], "hit_back": ["Hit_Back"], "stumble": ["Hit_Stumble"], "getup_front": ["GetUp_Front"], "getup_back": ["GetUp_Back"],
    "police_stop": ["Police_Stop"], "police_baton": ["Baton_Swing"], "police_cuffing": ["Cuffing"], "cuffed": ["Cuff"]}
NEW = {}
for p in sorted(glob.glob(KIM + "clips/A_*.anim.gz")): h, P, Q = read(p); NEW[h["name"]] = (h, P, Q)
J = json.load(open(OUT + "anims.json"))
f2 = lambda x: f"{x:.2f}".rstrip("0").rstrip(".")
def roots(P, Q): q = Q[:, 0]; y = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); return np.stack([P[:, 0, 1], -P[:, 0, 0], P[:, 0, 2], y], 1)
def row(n, h, v): return f"| {n} | {h['length']:.2f} | {h['frames']} | {'yes' if h['loop'] else 'no'} | {'yes' if h['root_motion'] else 'no'} | {f2(h['speed']) if h.get('speed') else ''} | {v} | {h['desc']} |"
OLD = {}
for p in sorted(glob.glob(OUT + "clips/A_*.anim.gz")): h, P, Q = read(p); OLD[h["name"]] = h
rows = []
for n in sorted(set(OLD) | set(NEW)):
    rows.append(row(n, NEW[n][0], "Kimodo, old one: `" + n + "_Old`" if n in OLD else "Kimodo") if n in NEW else row(n, OLD[n], "code"))
md = open(OUT + "ANIMS.md", encoding="utf-8").read(); a = md.index("| Asset | seconds"); b = md.index("## Where things have to be")
extra = KIM + "NOTES.md"; note = open(extra, encoding="utf-8").read() if os.path.exists(extra) else ""
md = md[:a] + "| Asset | seconds | frames | loop | root motion | speed cm/s | made by | what |\n|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n" + note + "\n" + md[b:]
md = md.replace(f"{len(OLD)} AnimSequences for", f"{len(set(OLD) | set(NEW))} AnimSequences (and {len(set(OLD) & set(NEW))} old versions `_Old`) for").replace("Written in code: `Tools/art/anims` (this file", "Two sources: motions of the model Kimodo, retargeted and cleaned by `Tools/art/anims2` (column \"made by\"), and clips written in code by `Tools/art/anims` (this file").replace("## Where things have to be", "## Where things have to be (true for old and new versions)", 1)
open(OUT + "ANIMS.md", "w", encoding="utf-8", newline="\n").write(md)
for n, (h, P, Q) in NEW.items(): J[n] = dict(length=h["length"], fps=30, loop=h["loop"], root_motion=h["root_motion"], speed=h.get("speed"), start=h["start"], curves=h["curves"], source=h.get("source", ""), root_forward_right_up_yaw=[[round(float(x), 2) for x in r] for r in roots(P, Q)] if h["root_motion"] else None)
json.dump(J, open(OUT + "anims.json", "w"), indent=None)
S = {k: [x for x in ("A_" + n for n in v) if x in J] for k, v in SETS.items()}; S = {k: v for k, v in S.items() if v}; miss = sorted(set(NEW) - {x for v in S.values() for x in v} - {"A_Vault_Low", "A_Climb_High", "A_Car_Enter_L", "A_Car_Exit_L"}); print("not in a set:", miss)
used = sorted({x for v in S.values() for x in v}); lines = ["{", '\t"_about": "Animation variants for the crowd. Every name is an asset /Game/Sunset/Characters/Anims/<name>. info: loop, length in seconds, speed = ground speed in cm/s at which the feet do not slide (play rate = real speed / speed). Written by Tools/art/anims2/doc2.py",']
lines += [f'\t{json.dumps(k)}: {json.dumps(v)},' for k, v in S.items()] + ['\t"info": {'] + [f'\t\t{json.dumps(n)}: {json.dumps(dict(loop=J[n]["loop"], length=round(J[n]["length"], 3), **({"speed": round(J[n]["speed"], 2)} if J[n].get("speed") else {})))}' + ("," if n != used[-1] else "") for n in used] + ["\t}", "}"]
t = "\n".join(lines) + "\n"; json.loads(t); open(ROOTD + "/Content/Data/anim_sets.json", "w", encoding="utf-8", newline="\n").write(t); print("ok", len(NEW), "Kimodo clips,", len(S), "sets")
