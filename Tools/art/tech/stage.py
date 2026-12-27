"""Test pictures of materials and models inside the running game, with our own physical light.
  python Tools/art/tech/stage.py <scene> [scene ...]     scenes: balls walls ground street windows cars plants signs model:<id>[,<id>]    env: HOURS=day,golden,dusk,night,wet  W H WARM; windows@night+golden = own hours. heavy.py stops it after 330 s: at most about 28 pictures
Pictures: Saved/tech/shots/<scene>_<n>_<hour>.png. The meshes for it are made on the first run (/Game/Sunset/TechTest)."""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, HERE)


def ball(r=.5, n=48):
    P, N, U, I = [], [], [], []
    for i in range(n + 1):
        for j in range(2 * n + 1): t, a = math.pi * i / n, 2 * math.pi * j / (2 * n); d = (math.sin(t) * math.cos(a), math.cos(t), math.sin(t) * math.sin(a)); N.append(d); P.append([d[0] * r, d[1] * r + r, d[2] * r]); U.append([-a * r, t * r])
    for i in range(n):
        for j in range(2 * n): a = i * (2 * n + 1) + j; b = a + 2 * n + 1; I += [a, a + 1, b, a + 1, b + 1, b]
    return P, N, U, I


def quad(w, h, up=False, m=1, z0=0):
    """Panel w x h m, front to +X (glTF: +X), or lying on the ground."""
    P, N, U, I = [], [], [], []
    for i in range(m + 1):
        for j in range(m + 1): x, y = w * (j / m - .5), h * i / m; P.append([y - h / 2, 0, x] if up else [0, y + z0, -x]); N.append([0, 1, 0] if up else [1, 0, 0]); U.append([x, 1 - y])
    for i in range(m):
        for j in range(m): a = i * (m + 1) + j; I += [a, a + 1, a + m + 2, a, a + m + 2, a + m + 1]
    return P, N, U, (np.array(I).reshape(-1, 3)[:, ::-1].reshape(-1).tolist() if up else I)


def meshes():
    from prep_glb import write, panes
    T = ROOT + "/Intermediate/TechStage"; L = []
    def put(name, g, mat="Trim_Grey", pane=False):
        P, N, U, I = (np.array(x, np.float32) for x in g); I = I.astype(np.int64); A = dict(POSITION=P, NORMAL=N, TEXCOORD_0=U)
        m_ = len(I) // 6 * 3; n = np.cross(P[I[m_ + 1]] - P[I[m_]], P[I[m_ + 2]] - P[I[m_]]); I = I if n @ N[I[m_]] > 0 else I.reshape(-1, 3)[:, ::-1].reshape(-1)
        if pane: u, s, r, _ = panes(P.astype(float), N, I); A = {k: v[I] for k, v in A.items()}; A.update(TEXCOORD_1=u.reshape(-1, 2), TEXCOORD_2=s.reshape(-1, 2), TEXCOORD_3=r.reshape(-1, 2)); I = np.arange(len(I))
        write(f"{T}/{name}.glb", name, [(0, A, I)], [dict(name=mat)]); L.append(f"{T}/{name}.glb")
    put("SM_T_Ball", ball()); put("SM_T_Wall", quad(3, 3)); put("SM_T_Floor", quad(8, 8, True, 8)); put("SM_T_Big", quad(60, 60, True, 30)); put("SM_T_Pane_S", quad(1.2, 1.3, z0=.9), pane=True); put("SM_T_Pane_L", quad(6.4, 2.3), pane=True); put("SM_T_Pane_T", quad(3.0, 11.7), pane=True); q = quad(1, 1); q = (q[0], q[1], [[u + .5, v] for u, v in q[2]], q[3]); put("SM_T_Sign", q)
    P, N, U, I = quad(7.2, 60, True, 60); L1 = [(((x + 3.6) % 3.6) - 1.8, y + .01) for x, y in ((p[2], p[0]) for p in P)]; P2, N2, U2, J2, L2 = [], [], [], [], []      # a road of two lanes; every triangle has its own corners because UV1 jumps between the lanes
    for t in np.array(I).reshape(-1, 3): m = np.mean([P[k][2] for k in t]); c = -1.8 if m < 0 else 1.8; J2 += [len(P2), len(P2) + 1, len(P2) + 2]; P2 += [P[k] for k in t]; N2 += [N[k] for k in t]; U2 += [U[k] for k in t]; L2 += [(P[k][2] - c, P[k][0] + 40) for k in t]
    J2 = np.array(J2).reshape(-1, 3); p_ = np.array(P2, float); J2 = (J2 if np.cross(p_[1] - p_[0], p_[2] - p_[0])[1] > 0 else J2[:, ::-1]).reshape(-1)
    A = dict(POSITION=np.array(P2, np.float32), NORMAL=np.array(N2, np.float32), TEXCOORD_0=np.array(U2, np.float32), TEXCOORD_1=np.array(L2, np.float32)); write(f"{T}/SM_T_Road.glb", "SM_T_Road", [(0, A, np.array(J2))], [dict(name="Road_Asphalt")]); L.append(f"{T}/SM_T_Road.glb"); return L


if __name__ == "__main__":
    M = {}; ID = os.environ.get("STAGE", f"s{os.getpid()}")                                       # every run has its own level, so teams do not disturb each other
    import glob
    for p in [ROOT + "/Tools/art/materials.json"] + sorted(glob.glob(ROOT + "/Tools/art/materials/*.json")): M.update({k: v for k, v in json.load(open(p, encoding="utf-8")).items() if k[0] != "_"})
    kind = lambda *k: [n for n, v in M.items() if v.get("kind", "surface") in k]; hours = os.environ.get("HOURS", "golden").split(","); S = []; MI = "/Game/Sunset/Materials/MI/"; T = "/Game/Sunset/TechTest/SM_T_"
    for sc in [a for a in sys.argv[1:] if a[0] != "-"]:
        sc, _, own = sc.partition("@"); O, C, name = [], [], sc.replace(":", "_").replace(",", "_")[:60]; add = lambda mesh, p, yaw=0, mat=None, s=1, text=None, **k: O.append(dict(mesh=mesh, p=p, yaw=yaw, mat=mat, s=s if isinstance(s, list) else [s] * 3, text=text, **k))
        if sc.startswith("balls"):
            L = kind("surface", "stripe", "car", "car_paint", "emissive", "road") if ":" not in sc else sc.split(":")[1].split(","); n = 15; add(T + "Big", [0, 0, 0], mat="Concrete_Smooth")
            for i, m in enumerate(L): add(T + "Ball", [-(i // n) * 1.5, (i % n - (n - 1) / 2) * 1.25, 0], mat=m, text=m)
            C = [([9, y, 5.2], [-3.4, y, .3], 38) for y in (-4.6, 4.6)]
        elif sc.startswith("walls"):
            L = sc.split(":")[1].split(",") if ":" in sc else ["Stucco_Flamingo", "StuccoOld_Aqua", "Concrete_Wall", "Brick_Red", "Brick_White", "Wood_White", "Metal_Corrugated", "Tile_White", "Metal_Teal", "Metal_Rust"]; add(T + "Big", [0, 0, 0], mat="Concrete_Slab")
            for i, m in enumerate(L): add(T + "Wall", [0, (i - (len(L) - 1) / 2) * 3.05, 0], mat=m, text=m)
            C = [([6.5, (i - .5) * 7.4, 1.7], [0, (i - .5) * 7.4 * 1.02, 1.5], 62) for i in (0, 1)] + [([1.3, .2, 1.6], [0, .9, 1.4], 55)]
        elif sc.startswith("ground"):
            L = sc.split(":")[1].split(",") if ":" in sc else ["Asphalt_Worn", "Asphalt_New", "Concrete_Slab", "Paving_Coral", "Paving_Deco", "Tiles_Luna", "Ground_Sand", "Ground_Grass", "Ground_Wild", "Ground_Gravel", "Wood_Deck", "Road_Asphalt"]
            for i, m in enumerate(L): add(T + "Floor", [-(i // 4) * 8, (i % 4 - 1.5) * 8, 0], mat=m, text=m)
            C = [([10, -8, 2.2], [-6, -6, 0], 70), ([10, 8, 2.2], [-6, 6, 0], 70), ([-9, 0, 1.7], [-26, 2, 0], 70)]
        elif sc == "windows":
            add(T + "Big", [0, 0, 0], mat="Concrete_Slab")
            for i in range(9): add(T + "Pane_S", [.02, -9 + i * 1.7, (i % 3) * 0], mat="Glass_Window"); add(T + "Pane_S", [.02, -9 + i * 1.7, 3.1], mat="Glass_Window"); add(T + "Pane_S", [.02, -9 + i * 1.7, 6.2], mat="Glass_Window")
            add(T + "Pane_L", [.02, 9.4, .05], mat="Glass_Window"); add(T + "Pane_L", [.02, 9.4, 3.2], mat="Glass_Office"); add(T + "Pane_L", [.02, 9.4, 6.4], mat="Glass_Window")
            for i, m in enumerate(("Glass_Tower_Blue", "Glass_Tower_Bronze", "Glass_Tower_Green", "Glass_Tower_Silver")): add(T + "Pane_T", [.02, 14.6 + i * 3.1, 0], mat=m)
            for i in range(14): add(T + "Wall", [0, -13 + i * 3, 0], mat="Stucco_Butter"); add(T + "Wall", [0, -13 + i * 3, 3], mat="Stucco_Butter"); add(T + "Wall", [0, -13 + i * 3, 6], mat="Stucco_Butter")
            C = [([7.5, -2, 1.7], [0, -4.5, 3.2], 68), ([9, 15, 1.7], [0, 13, 4.2], 75), ([1.7, -5.0, 1.65], [0, -5.7, 1.5], 60)]
        elif sc.startswith("signs"):
            L = [x for x in (sc.split(":")[1].split(",") if ":" in sc else [n for n in kind("sign") if n.startswith("Sign_")]) if x in M]; add(T + "Big", [0, 0, 0], mat="Asphalt_Worn"); D = {}
            for p in glob.glob(ROOT + "/Tools/art/signs/*.json"): D.update(json.load(open(p, encoding="utf-8")))
            y, z = -12.0, 0.4; row = 0
            for m in L:
                d = D.get(M[m].get("tex"), dict(w=2, h=1)); w, h = d["w"], d["h"]; f = min(1, 4.2 / w, 2.2 / h); w, h = w * f, h * f
                if y + w > 12: y, z = -12.0, z + 2.5
                add(T + "Sign", [0, y + w / 2, z], mat=m, s=[1, w, h]); y += w + .3
            C = [([13, 0, 1.7], [0, 0, max(3, z / 2 + 1)], 84)]
        elif sc.startswith("model"):
            y = 0; ids = sc.split(":")[1].split(","); add(T + "Big", [0, 0, 0], mat="Concrete_Slab"); [add(T + "Big", [a * 60, b * 60, -.01], mat="Concrete_Slab") for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]; Z = 0; R = 0
            for i in ids:
                j = next((p for p in glob.glob(ROOT + f"/SourceArt/Models/*/{i}.json")), None); d = json.load(open(j)); top = os.path.basename(os.path.dirname(j)); w = d["size"][1]; y += w / 2 + (.5 if R else 0); p = f"/Game/Sunset/{top.capitalize()}/SM_{i}"; add(p, [0, y, 0.02]); add(p + "__glass", [0, y, 0.02]); y += w / 2 + .5; Z = max(Z, d["max"][2]); R = max(R, d["max"][0])
                for l in d.get("lights", []): O.append(dict(light=l, y=y - w / 2 - .5))
            c = y / 2; C = [([R + max(Z, y) * 1.15 + 2, c - y * .35, max(1.7, Z * .3)], [0, c, Z * .45], 52), ([R + max(3, min(9, Z * .7)), c + y * .3, 1.7], [R * .4, c - y * .1, min(Z * .42, 5)], 78)]
        elif sc == "misc":                                                                 # road with traffic marks, decals, pool, awnings, plants
            add(T + "Road", [0, 0, .01], mat="Road_Asphalt", yaw=0); [add(T + "Floor", [-26 + i * 8, s_ * 7.6, .06], mat=m) for i, m in enumerate(("Paving_Deco", "Concrete_Slab", "Paving_Coral", "Ground_Grass", "Paving_Deco", "Concrete_Slab", "Ground_Sand")) for s_ in (1, -1) if not (s_ == -1 and i in (3, 4))]
            [add(T + "Sign", [x, 0, .025], mat="Road_Paint_White", s=[1, 1, 1], pitch=90, sc=[1, .12, 2.4]) for x in range(-27, 28, 6)]; add(T + "Floor", [2, -7.6, -1.45], mat="Tile_Pool"); add(T + "Floor", [2, -7.6, -.08], mat="Water_Pool"); [add(T + "Wall", [6, -10.1 + i * 3, -2.9], mat="Tile_Pool", yaw=180) for i in range(2)]
            for i in range(9): add(T + "Wall", [-13 + i * 3, 11.6, 0], mat="Stucco_Butter" if i < 4 else "Brick_White", yaw=-90)
            for m, p, r, z in (("Decal_TarLines", (-8, -1.6, 0), 0, (6, 6)), ("Decal_TarPatch", (4, 1.9, 0), 0, (3, 2)), ("Decal_Oil", (9, -1.8, 0), 0, (1.6, 1.6)), ("Decal_Skid", (12, 1.7, 0), 90, (1.6, 9)), ("Decal_Manhole", (15, .9, 0), 0, (.85, .85)), ("Decal_Leaves", (16, 6.5, .06), 20, (3, 3)), ("Decal_Cracks", (-3, 6, .06), 0, (3, 3)), ("Decal_Sand", (20, -4.6, .06), 0, (4, 2)), ("Decal_Gum", (-8, 6, .06), 0, (3, 3))): O.append(dict(decal=m, p=p, yaw=r, size=z))
            for m, x, z, q in (("Decal_GraffitiVela", 1.5, 1.4, (3.4, 1.7)), ("Decal_GraffitiFlamingo", 5.2, 1.4, (1.6, 1.6)), ("Decal_GraffitiOla", 8.4, 1.3, (2.6, 1.3)), ("Decal_PosterTorn", -2.4, 1.6, (1, 1.4)), ("Decal_RustRun", -5, 1.8, (.8, 2.4)), ("Decal_WaterRun", -8, 1.4, (1.6, 3.2)), ("Decal_FootDirt", -11.5, .5, (4, 1))): O.append(dict(decal=m, p=(x, 11.6, z), wall=1, size=q))
            for i, x, y in (("palm_royal_m", 14, 9), ("umbrella_coral", 9.2, -6.4), ("palm_coco_a", 12, -8), ("bush_hibiscus", 7.4, -11), ("agave", 18, 8.6), ("grass_beach", 21, -7), ("lamp_road", 6, 4.4), ("bench_wood", 10, 9.5)): add(f"/Game/Sunset/Props/SM_{i}", [x, y, .06], yaw=-90 if y > 0 else 90)
            C = [([27, 1.2, 1.7], [0, 2.2, 1.0], 68), ([12.5, -3.6, 2.2], [2, -8, -.6], 66), ([2, 5.5, 1.6], [1.5, 11.6, 1.4], 84), ([-4, 3.0, 1.7], [-7, 11.6, 1.5], 70)]
        elif sc == "cars":
            add(T + "Big", [0, 0, 0], mat="Asphalt_Worn"); L = kind("car_paint", "car", "car_light", "car_glass"); [add(T + "Ball", [-(i // 10) * 1.5, (i % 10 - 4.5) * 1.3, 0], mat=m, text=m, par=dict(Head=1, Brake=1, Reverse=1, TurnL=1, TurnR=1, Siren=1, Dirt=(i % 10) / 9 if m == "Car_Paint" else .12)) for i, m in enumerate(L)]
            [add(T + "Ball", [1.8, (i - 3.5) * 1.3, 0], mat="Car_Paint", par=dict(Dirt=d, Damage=g), col=c) for i, (d, g, c) in enumerate(((0, 0, "7a1420"), (.5, 0, "7a1420"), (1, 0, "7a1420"), (0, .5, "7a1420"), (.2, 1, "7a1420"), (0, 0, "1d6b78"), (0, 0, "e9e4d6"), (0, 0, "16181c")))]
            C = [([6.5, 0, 2.6], [-.6, 0, .4], 60), ([4.2, -2.6, 1.1], [1.8, -2.6, .5], 45)]
        for h in (own.split("+") if own else hours):
            for i, (p, t, f) in enumerate(C): S.append(dict(scene=name, objs=O, file=f"{name}_{i}_{h}", hour=h, p=p, t=t, fov=f))
    L = meshes() if not os.path.exists(ROOT + "/Content/Sunset/TechTest/SM_T_Road.uasset") or "--mesh" in sys.argv else []; out = ROOT + "/Saved/tech/shots"; os.makedirs(out, exist_ok=True); json.dump(dict(shots=S, out=out, settle=float(os.environ.get("SETTLE", 4.5)), warm=float(os.environ.get("WARM", 25)), w=int(os.environ.get("W", 1600)), h=int(os.environ.get("H", 900))), open(ROOT + f"/Saved/tech/stage_{ID}.json", "w"))
    E = UE_ROOT + "/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    if L: json.dump(L, open(ROOT + "/Saved/tech/stage_mesh.json", "w")); subprocess.run([sys.executable, ROOT + "/Tools/heavy.py", "--name", "tech_stage", "--lane", "light", "--timeout", "300", "--", E, ROOT + "/ProjectSunset.uproject", "-run=pythonscript", f"-script={HERE}/stage_ue.py mesh", "-nullrhi", "-nosound", "-unattended", "-nop4", "-NoCrashDialog"], stdout=subprocess.DEVNULL)
    ed = lambda what: subprocess.run([sys.executable, ROOT + "/Tools/heavy.py", "--name", "tech_stage", "--lane", "light", "--wait", "5000", "--timeout", "400", "--", E, ROOT + "/ProjectSunset.uproject", "-run=pythonscript", f"-script={HERE}/stage_ue.py {what} id={ID}", "-nullrhi", "-nosound", "-unattended", "-nop4", "-NoCrashDialog", f"-abslog={ROOT}/Saved/Logs/tech_stage_{ID}_{what}.log"], stdout=subprocess.DEVNULL)
    def tidy(q):
        try: os.path.exists(q) and not os.environ.get("STAGE") and os.remove(q)
        except OSError: pass
    def show(log):
        for l in open(log, encoding="utf-8", errors="replace"):
            if any(k in l for k in ("TECH", "LogPython: Error", "Failed to compile", "error X", "Fatal", "): error", "[SM6]")) and "LogInit: Display" not in l: print(l.strip()[:400])
    ed("build"); show(ROOT + f"/Saved/Logs/tech_stage_{ID}_build.log"); log = ROOT + f"/Saved/Logs/tech_stage_{ID}.log"; dry = "--dry" in sys.argv
    r = subprocess.run([sys.executable, ROOT + "/Tools/heavy.py", "--name", "tech_stage", "--wait", "14000", "--timeout", "900"] + (["--lane", "light"] if dry else []) + ["--", E, ROOT + "/ProjectSunset.uproject", f"/Game/Sunset/TechTest/Stage_{ID}", f"-SunsetStage={ID}", "-game", "-nullrhi" if dry else "-RenderOffScreen", "-nosound", f"-ResX={os.environ.get('W', 1600)}", f"-ResY={os.environ.get('H', 900)}", "-windowed", f"-ExecCmds=py {HERE}/stage_ue.py", "-unattended", "-nosplash", "-NoCrashDialog", f"-abslog={log}"], stdout=open(ROOT + f"/Saved/Logs/techout_stage_{ID}.txt", "w"), stderr=subprocess.STDOUT)
    for q in (f"{ROOT}/Content/Sunset/TechTest/Stage_{ID}.umap", f"{ROOT}/Saved/tech/stage_{ID}.json"): tidy(q)
    show(log); sys.exit(r.returncode)
