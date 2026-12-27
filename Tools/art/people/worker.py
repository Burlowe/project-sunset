"""One ComfyUI turn (at most ~9 minutes): makes whatever is still missing for the cast: clothing pictures, back pictures, 3D clothing. Run through heavy.py; run it again until it says "nothing left"."""
import json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); H = R + "/Tools/art/people/"; T0 = time.time(); LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 460; pic = R + "/SourceArt/ComfyUI/people/"; ex = os.path.exists
sys.path[:0] = [H, R + "/Tools/art"]; subprocess.run([sys.executable, H + "make_jobs.py"]); C = [i for i in json.load(open(H + "cast.json", encoding="utf-8")) if i[0] != "_" and i != "Teo_Street"]; import comfy
PRIO = ["Teo_Beach", "Police_F", "Benny", "Sorel", "Thug_B", "Town_06", "Town_01", "Town_08", "Town_10", "Town_07", "Town_05", "Town_13", "Town_12", "Town_16", "Town_04", "Town_11"]; C.sort(key=lambda i: PRIO.index(i) if i in PRIO else 99)
left = lambda: LIMIT - (time.time() - T0)
F = [i for i in C if not ex(pic + i + ".png")]; n = 0
for kind, script, cost in (("front", "dress.py", 26), ("back", "dress.py", 32), ("3d", "people3d.py", 50)):
    todo = {"front": F, "back": [i + "_back" for i in C if ex(pic + i + ".png") and not ex(pic + i + "_back.png")], "3d": [i for i in C if ex(pic + i + ".png") and not ex(f"{R}/SourceArt/Characters/_raw/cloth/{i}_crop.json")]}[kind]; k = int(max(0, left() - 40) // cost)
    if not todo: continue
    n += len(todo)
    if k < 1: break
    a = [sys.executable, H + script] + ([R + f"/Tools/art/jobs/people{'_back' if kind == 'back' else ''}.json"] if kind != "3d" else []) + [",".join(todo[:k])]
    try: subprocess.run(a, timeout=max(30, left()))
    except subprocess.TimeoutExpired: print("time is up in", kind); comfy.free(); break
print("nothing left" if not n else f"{n} were missing at the start", f"{time.time() - T0:.0f} s", flush=True)
