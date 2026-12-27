"""Pictures of the services buildings inside the running game (stage_ue.py is a copy of the technical artist's).
  python Tools/art/services/stage.py <id>[:view,view] ... [hours=golden,night]      cameras: VIEWS of b_<id>.py; "in*" views use the exposure we ask for in rooms (EV 7.5 by day, 2.2 at night). -> Saved/services/shots/<id>_<view>_<hour>.png"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import ast, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))).replace("\\", "/"); OUT = ROOT + "/Saved/services/shots"; os.makedirs(OUT, exist_ok=True)
hours = next((a[6:].split(",") for a in sys.argv if a.startswith("hours=")), ["golden"]); S = []
sys.path.insert(0, HERE); sv = lambda w, d, h, m=1.0: (lambda R: [("front", (d / 2 + R * .85 * m, -R * .62 * m, max(3.0, h * .75)), (0, 0, h * .42), 32), ("street", (d / 2 + 8, w * .33, 1.7), (d / 2 - 2, -w * .06, h * .36), 22), ("back", (-d / 2 - R * .75 * m, R * .6 * m, h * .95), (0, 0, h * .4), 32), ("dusk", (d / 2 + R * .62 * m, R * .42 * m, 2.4), (0, 0, h * .42), 26)])(max(w, d))
for a in [q for q in sys.argv[1:] if "=" not in q and q not in ("nobuild", "buildonly")]:
    i, _, only = a.partition(":"); src = open(f"{HERE}/b_{i}.py", encoding="utf-8").read(); V = eval(src[src.index("\nVIEWS = ") + 9:].strip(), dict(std_views=sv)); d = json.load(open(f"{ROOT}/SourceArt/Models/buildings/{i}.json")); p = f"/Game/Sunset/Buildings/SM_{i}"; T = "/Game/Sunset/TechTest/SM_T_"
    O = [dict(mesh=T + "Big", p=[x * 60, y * 60, -.01], yaw=0, mat="Asphalt_Worn", s=[1, 1, 1], text=None) for x in (-1, 0, 1) for y in (-1, 0, 1)] + [dict(mesh=p + s, p=[0, 0, 0], yaw=0, mat=None, s=[1, 1, 1], text=None) for s in ("", "__glass")] + [dict(light=l, y=0) for l in d["lights"]]
    for n, c, t, lens, *m in V:
        if only and n not in only.split(","): continue
        inside = n.startswith("in"); fov = math.degrees(2 * math.atan(18 / lens))
        for h in hours: S.append(dict(scene=i, objs=O, file=f"{i}_{n}_{h}", hour=("in_" if inside else "") + h, p=[c[0], -c[1], c[2]], t=[t[0], -t[1], t[2]], fov=min(100, fov)))
json.dump(dict(shots=S, out=OUT, warm=max(25, 5 * len({s["scene"] for s in S})), settle=5, w=1600, h=900), open(ROOT + "/Saved/services/stage.json", "w"))
f = HERE.replace("\\", "/") + "/stage_ue.py"; E = UE_ROOT + "/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; H_ = [sys.executable, ROOT + "/Tools/heavy.py", "--name", "services_stage", "--wait", "5000", "--timeout"]; END = ["-nosound", "-unattended", "-nosplash", "-nop4", "-NoCrashDialog"]


def show(log): [print(l.strip()[:260]) for l in open(log, encoding="utf-8", errors="replace") if any(k in l for k in ("TECH", "LogPython: Error", "Fatal"))]


log = ROOT + "/Saved/Logs/services_stage_build.log"
if "nobuild" not in sys.argv: subprocess.run(H_ + ["400", "--lane", "light", "--", E, ROOT + "/ProjectSunset.uproject", "-run=pythonscript", f"-script={f} build", "-nullrhi", f"-abslog={log}"] + END, stdout=subprocess.DEVNULL); show(log)
if "buildonly" in sys.argv: sys.exit()
log = ROOT + "/Saved/Logs/services_stage.log"          # the plain game mode: ours lets the player fall out of the empty level and fades to black
r = subprocess.run(H_ + ["480", "--", E, ROOT + "/ProjectSunset.uproject", "/Game/Sunset/TechTest/StageServices?game=/Script/Engine.GameModeBase", "-game", "-RenderOffScreen", "-ResX=1600", "-ResY=900", "-windowed", f"-ExecCmds=py {f}", f"-abslog={log}"] + END, stdout=subprocess.DEVNULL); show(log); sys.exit(r.returncode)
