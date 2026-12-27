"""Pictures of the deco buildings in the running game, with the technical artist's stage_ue.py but an own scene file and test map (so nobody else's stage is touched).
  python Tools/art/deco/stage.py [id:view:hour ...]      hours: day golden dusk night wet wetnight      -> Saved/deco/shots/<id>_<view>_<hour>.png      default: SHOTS below"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); ROOT = HERE.rsplit("/Tools/", 1)[0]; OUT = ROOT + "/Saved/deco/shots"; os.makedirs(OUT, exist_ok=True); T = "/Game/Sunset/TechTest/SM_T_"
SHOTS = """deco_flamenca:corner:golden deco_flamenca:corner:night deco_flamenca:street:golden deco_flamenca:door:golden deco_coralline:axis:golden deco_coralline:axis:night deco_marlin:left:golden deco_marlin:street:night deco_seabreeze:front:golden deco_seabreeze:left:night
deco_tropic:front:golden deco_tropic:left:night deco_miramar:axis:golden deco_miramar:axis:night cafe_palmera:corner:golden cafe_palmera:corner:dusk bar_row:front:golden bar_row:front:night bar_row:back:golden theater_sol:left:golden theater_sol:street:night club_neon:left:night club_neon:entry:night club_neon:hall:night club_neon:lounge:night""".split()
CAM = dict(club_neon=dict(hall=((6.9, -4.6, 1.65), (-8, -2.2, 2.0), 17), lounge=((4.8, -5.6, 1.65), (-5.6, -11.2, 1.0), 20), entry=((15.0, -6.0, 1.65), (6, -4.9, 1.9), 22)), cafe_palmera=dict(corner=((14.5, -13, 1.7), (.6, -.8, 2.6), 27)), deco_flamenca=dict(corner=((30, -25, 1.8), (4, -4, 7.6), 27)),
           theater_sol=dict(street=((17.5, 8.4, 1.65), (9.4, -1.6, 4.0), 20)), bar_row=dict(back=((-19, -17, 9), (-3, -1, 3), 28)), deco_coralline=dict(axis=((36, 5.5, 2.2), (0, 0, 7.4), 34)), deco_miramar=dict(axis=((40, 8, 2.2), (0, 0, 10), 32)))
S = []
for a in [q for q in sys.argv[1:] if ":" in q] or SHOTS:
    i, v, h = a.split(":"); d = json.load(open(f"{ROOT}/SourceArt/Models/buildings/{i}.json")); lo, hi = d["min"], d["max"]; c = [(p + q) / 2 for p, q in zip(lo, hi)]; H, W, X = hi[2], hi[1] - lo[1], hi[0]; f = W * 1.02 + 4; dp = d["points"]["door"]
    std = dict(front=((X + f * .92, -W * .42, 2.6), (c[0] + 2, .3, H * .44), 30), left=((X + f * .75, W * .62, 1.8), (c[0] + 2, -1, H * .42), 27), street=((X + 5.6, W * .46, 1.65), (X - 2.2, -W * .16, H * .23), 22), back=((lo[0] - f * .62, W * .72, H * .95 + 4), (c[0], 0, H * .42), 28), door=((dp[0] + 5.2, dp[1] - 2.2, 1.65 + dp[2]), (dp[0] - 1, dp[1] + .2, 1.9), 24)); std.update(CAM.get(i, {})); p, t, lens = std[v]
    M = lambda m, x=0, y=0, z=0, yaw=0, mat=None, s=1: dict(mesh=m, p=[x, y, z], yaw=yaw, mat=mat, s=[s, s, s], text=None)
    O = [M(T + "Big", x * 60, y * 60, -.01, mat="Concrete_Slab") for x in (-1, 0, 1) for y in (-1, 0, 1)] + [M(f"/Game/Sunset/Buildings/SM_{i}{s}") for s in ("", "__glass")] + [M(f"/Game/Sunset/Props/SM_{q['mesh']}", q["p"][0], -q["p"][1], q["p"][2], -q["yaw"], s=q["scale"]) for q in d["props"]] + [dict(light=l, y=0) for l in d["lights"]]
    S.append(dict(scene=i, objs=O, file=f"{i}_{v}_{h}", hour=h, p=[p[0], -p[1], p[2]], t=[t[0], -t[1], t[2]], fov=math.degrees(2 * math.atan(18 / lens))))
json.dump(dict(shots=S, out=OUT, warm=max(30, 7 * len({s["scene"] for s in S})), settle=6, w=1600, h=1000), open(ROOT + "/Saved/deco/stage.json", "w"))
ue = open(ROOT + "/Tools/art/tech/stage_ue.py", encoding="utf-8").read().replace("/Saved/tech/stage.json", "/Saved/deco/stage.json").replace("TechTest/Stage.Stage", "TechTest/StageDeco.StageDeco").replace('"/Game/Sunset/TechTest/Stage"', '"/Game/Sunset/TechTest/StageDeco"'); F = HERE + "/_stage_ue.py"; open(F, "w", encoding="utf-8").write(ue)
E = UE_ROOT + "/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; U = ROOT + "/ProjectSunset.uproject"; q = [sys.executable, ROOT + "/Tools/heavy.py", "--name", "deco_stage", "--wait", "5000", "--timeout", "900"]


def show(log): [print(l.strip()[:260]) for l in open(log, encoding="utf-8", errors="replace") if any(k in l for k in ("TECH", "LogPython: Error", "Fatal"))]


try:
    L = ROOT + "/Saved/Logs/deco_stage_build.log"; r = subprocess.run(q + ["--lane", "light", "--", E, U, "-run=pythonscript", f"-script={F} build", "-nullrhi", "-nosound", "-unattended", "-nop4", "-NoCrashDialog", f"-abslog={L}"], stdout=subprocess.DEVNULL); show(L)
    if r.returncode: sys.exit(r.returncode)
    L = ROOT + "/Saved/Logs/deco_stage.log"; r = subprocess.run(q + ["--", E, U, "/Game/Sunset/TechTest/StageDeco", "-game", "-RenderOffScreen", "-nosound", "-ResX=1600", "-ResY=1000", "-windowed", f"-ExecCmds=py {F}", "-unattended", "-nosplash", "-NoCrashDialog", f"-abslog={L}"], stdout=subprocess.DEVNULL); show(L)
finally: os.remove(F)
sys.exit(r.returncode)
