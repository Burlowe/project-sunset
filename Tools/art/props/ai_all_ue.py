"""Editor Python, one session for everything (every start costs a place in the queue): imports all cleaned AI props that are new, sets their box collision, builds the picture level Stage_aip.
JOB=ai_props_ue T_MAX=1200 W_MAX=9000 Tools/ue.sh py Tools/art/props/ai_all_ue.py      then $PY Tools/art/props/ai_registry.py and ai_shoot.sh for the pictures"""
import glob, json, os, runpy, sys, traceback, unreal
H = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); R = H.rsplit("/Tools/", 1)[0]; ids, J = [], {}
for f in glob.glob(R + "/SourceArt/Models/props/*.json"):
    j = json.load(open(f, encoding="utf-8"))
    if "ai" in j and os.path.exists(f[:-5] + ".glb"): ids.append(j["id"]); J[j["id"]] = j
O = [i for i in json.load(open(R + "/Saved/ai_props/plan.json"))["all"] if i in ids]; unreal.log(f"AIPROP {len(O)} cleaned: {' '.join(O)}")


def go(path, *a):
    sys.argv = [path, *a]
    try: runpy.run_path(path, run_name="__main__")
    except SystemExit: pass
    except Exception: unreal.log_error("AIPROP " + path + "\n" + traceback.format_exc())


go(R + "/Tools/art/tech/import_models.py", *O, "--budget=800"); go(H + "/ai_ue.py", *O)
# picture level: six props in a row on the pavement in front of a wall, as a passer-by sees them
T = "/Game/Sunset/TechTest/SM_T_"; S = []; small = [i for i in O if max(J[i]["size"]) <= 2.7]; big = [i for i in O if i not in small]; rows = [small[k:k + 5] for k in range(0, len(small), 5)] + [big[k:k + 2] for k in range(0, len(big), 2)]
for n, L in enumerate(rows):
    y = 0.0; objs = []; add = lambda m, p, yaw=0, mat=None, s=1: objs.append(dict(mesh=m, p=p, yaw=yaw, mat=mat, s=[s] * 3, text=None))
    for i in L: w = J[i]["size"][1]; y += w / 2 + .25; add(f"/Game/Sunset/Props/SM_{i}", [0, y, .02], 0); y += w / 2 + .25
    add(T + "Big", [0, 0, 0], 0, "Concrete_Slab"); [add(T + "Wall", [-1.9, -4.5 + 3 * k, 0], 0, "Stucco_Butter") for k in range(int(y / 3) + 5)]; h = max(J[i]["size"][2] for i in L)
    for hour in ("day", "golden") if n % 2 == 0 else ("golden", "night"): S.append(dict(scene=f"aip{n}", objs=objs, file=f"aip_{n}_{hour}", hour=hour, p=[max(y * .92, h * 1.6) + .8, y * .30, 1.62], t=[0, y / 2, min(h * .45, 1.0)], fov=60))
json.dump(dict(shots=S, out=R + "/Saved/tech/shots", settle=4.0, warm=22, w=1600, h=900), open(R + "/Saved/tech/stage_aip.json", "w")); go(R + "/Tools/art/tech/stage_ue.py", "build", "id=aip"); unreal.log(f"AIPROP level with {len(rows)} rows, {len(S)} pictures: {rows}")
