"""Writes the job lists for gen.py: make_jobs.py <set>     (sets: a = first round, everything from text and simple root constraints)"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); RAW = HERE + "/../../../SourceArt/Animations/kimodo/_raw"; os.makedirs(RAW + "/jobs", exist_ok=True)
J, Z = [], {}


def job(id, emb, frames, n=6, cons=(), **k): J.append(dict(id=id, emb=emb, frames=frames, n=n, cons=list(cons), seed=k.pop("seed", len(J) + 1), **k))


def path(id, frames, v, dense=True, start=0):
    """straight path to the front at v m/s"""
    f = np.arange(start, frames) if dense else np.array([0, frames - 1]); Z[id + ".f"] = f; Z[id + ".root"] = np.stack([0 * f, v * f / 30.], 1); Z[id + ".head"] = np.tile([1., 0.], (len(f), 1)); return dict(type="root2d", key=id)


def stay(id, frames, end=(0, 0)): Z[id + ".f"] = np.array([0, frames - 1]); Z[id + ".root"] = np.array([[0, 0], end], float); Z[id + ".head"] = np.tile([1., 0.], (2, 1)); return dict(type="root2d", key=id)


_C = {}


def keys(id, clip, pairs, shift=(0, 0), kind="fullbody", joints=None):
    """key poses from one of our first clips: pairs = [(frame of the new motion, frame of the clip)], shift = place of the clip's start (left, front) in cm"""
    from oldkeys import clip30, to_soma
    if clip not in _C: _C[clip] = clip30(clip)
    _, X, G, _, _ = _C[clip]; f = [b for _, b in pairs]; pos, rot = to_soma(X[f] + np.array([shift[0], shift[1], 0.]), G[f]); k = f"{id}|{len([z for z in Z if z.endswith('.f') and z.startswith(id + '|')])}"; Z[k + ".f"] = np.array([a for a, _ in pairs]); Z[k + ".pos"] = pos; Z[k + ".rot"] = rot; Z[k + ".root"] = pos[:, 0][:, [0, 2]]; return dict(type=kind, key=k, **({"joints": joints} if joints else {}))


def set_b():
    """second round: motions that have to fit walls, cars, seats: key poses taken from the first version of the clips"""
    pre, v = 24, 240.; V = lambda id, i, fr, **k: job(id, f"vault/{i}", 80, 10, [keys(id, "Vault_Low", [(pre + f, f) for f in fr], (0, v * pre / 30))], post=False, **k)
    V("vault_k3", 0, (9, 13, 25)); V("vault_k2", 0, (12, 25)); V("vault_k1", 0, (13,)); V("vault_k5", 0, (0, 9, 14, 25, 33)); V("vault_k3b", 1, (9, 13, 25)); V("vault_loose", 0, (9, 25), cfg=[2.5, 1.2])
    for id, i, fr in (("climb_k4", 0, (0, 12, 37, 60)), ("climb_k6", 0, (0, 12, 24, 37, 50, 60)), ("climb_k3", 1, (12, 37, 60)), ("climb_k5", 1, (0, 13, 30, 42, 60))): job(id, f"climb/{i}", 81, 10, [keys(id, "Climb_High", [(10 + f, f) for f in fr])], post=False)
    for id, i, fr in (("carin_k6", 0, (0, 9, 30, 47, 60, 78)), ("carin_k5", 0, (0, 9, 47, 66, 78)), ("carin_k4", 1, (0, 9, 60, 78)), ("carin_k8", 1, (0, 9, 20, 30, 40, 47, 60, 78))): job(id, f"car_in/{i}", 79, 10, [keys(id, "Car_Enter_L", [(f, f) for f in fr])], post=False)
    for id, i, fr in (("carout_k6", 0, (0, 9, 20, 27, 44, 72)), ("carout_k4", 0, (0, 27, 44, 72)), ("carout_k5", 1, (0, 9, 27, 50, 72)), ("carout_k8", 1, (0, 9, 18, 27, 36, 44, 58, 72))): job(id, f"car_out/{i}", 73, 10, [keys(id, "Car_Exit_L", [(f, f) for f in fr])], post=False)
    for i in (0, 1): job(f"stumble_k{i}", f"stumble/{i}", 60, 10, [keys(f"stumble_k{i}", "Hit_Stumble", [(0, 0), (42, 42), (59, 42)])], post=False)
    for n, c, L, fr in (("getup_front", "GetUp_Front", 61, 75), ("getup_back", "GetUp_Back", 64, 78)):
        for i in (0, 1): job(f"{n}_k{i}", f"{n}/{i}", fr, 10, [keys(f"{n}_k{i}", c, [(0, 0), (fr - 1, L - 1)])], post=False); job(f"{n}_s{i}", f"{n}/{i}", fr, 10, [keys(f"{n}_s{i}", c, [(0, 0)])], post=False)
    for i in (0, 1, 2): job(f"lounger_k{i}", f"lounger/{i}", 271, 6, [keys(f"lounger_k{i}", "Sit_Lounger", [(0, 0), (270, 0)])], post=False); job(f"lean_k{i}", f"lean/{i}", 271, 6, [keys(f"lean_k{i}", "Lean_Wall", [(0, 0), (270, 0)])], post=False)
    job("lounger_m", "lounger/1", 271, 6, [keys("lounger_m", "Sit_Lounger", [(0, 0), (90, 90), (180, 180), (270, 0)])], post=False)
    for i in (0, 1): job(f"bench1_k{i}", f"bench1/{i}", 271, 6, [keys(f"bench1_k{i}", "Sit_Bench", [(0, 0), (270, 0)])], post=False)
    for i in (0, 1): job(f"crouch_idle_k{i}", f"crouch_idle/{i}", 241, 6, [keys(f"crouch_idle_k{i}", "Crouch_Idle", [(0, 0), (240, 0)])], post=False); job(f"cower_k{i}", f"cower/{i}", 181, 6, [keys(f"cower_k{i}", "Cower", [(0, 0), (180, 0)])], post=False); job(f"cuffed_k{i}", f"cuffed/{i}", 241, 6, [keys(f"cuffed_k{i}", "Cuff", [(0, 0), (120, 60), (240, 0)])], post=False)
    for n, c, e, L in (("fish_k", "Fish", "fish", 240), ("sweep_k", "Sweep", "sweep", 144)):
        for i in (0, 1): job(f"{n}{i}", f"{e}/{i}", L + 1, 6, [keys(f"{n}{i}", c, [(0, 0), (L, 0)])], post=False)
    runs(); sways()
    for i in (0, 1): job(f"passenger_k{i}", f"passenger/{i}", 241, 6, [keys(f"passenger_k{i}", "Sit_Passenger", [(0, 0), (240, 0)])], post=False)


def runs():
    """fast runs only work for about 3 seconds: longer paths leave the space the motion capture was made in"""
    for f, i, fr, v in (("flee", 0, 84, 5.344), ("flee", 1, 84, 5.344), ("flee", 0, 90, 4.5), ("flee", 1, 90, 4.5), ("sprint", 0, 60, 7.5), ("sprint", 1, 60, 7.5), ("sprint", 0, 66, 6.5), ("sprint", 1, 66, 6.5), ("sprint", 0, 75, 5.6)): id = f"{f}_{i}_v{int(v * 100)}"; job(id, f"{f}/{i}", fr, 8, [path(id, fr, v)])


def sways():
    """weight shifts: the hips have to be over the left foot, then over the right foot (way points of the root)"""
    for f, i in (("idle1", 0), ("idle2", 1), ("idle3", 1), ("idle4", 1), ("phone_look", 0), ("phone_call", 0)):
        id = f"{f}_{i}_sw"; k = [0, 70, 90, 165, 190, 269]; Z[id + ".f"] = np.array(k); Z[id + ".root"] = np.array([[.045, 0], [.05, 0], [.05, .005], [-.055, 0], [-.055, -.005], [.045, 0]]); Z[id + ".head"] = np.tile([1., 0.], (len(k), 1)); Z[id + ".root"] = Z[id + ".root"] - Z[id + ".root"][:1]; job(id, f"{f}/{i}", 270, 5, [dict(type="root2d", key=id)], steps=50)


def save(name): json.dump(J, open(f"{RAW}/jobs/{name}.json", "w"), indent=0); np.savez_compressed(f"{RAW}/jobs/{name}.npz", **Z); print(name, len(J), "jobs", sum(j["n"] for j in J), "samples")


def set_t():
    """the two test clips"""
    job("walk_m1_0", "walk_m1/0", 300, 4, [path("walk_m1_0", 300, 1.3312)]); job("talk1_0", "talk1/0", 270, 4, [stay("talk1_0", 270)])


def set_a():
    from prompts import P
    W = dict(walk_m1=1.3312, walk_m2=.95, walk_m3=1.5, walk_w1=1.28, walk_w2=1.35, walk_w3=1.1, jog=2.891, flee=5.344, crouch_walk=1.2375)
    walk = lambda f, i, v, n=6, fr=300: job(f"{f}_{i}", f"{f}/{i}", fr, n, [path(f"{f}_{i}", fr, v)])
    stand = lambda f, i, fr=270, n=5: job(f"{f}_{i}", f"{f}/{i}", fr, n, [stay(f"{f}_{i}", fr)], steps=50)
    free = lambda f, i, fr, n=6: job(f"{f}_{i}", f"{f}/{i}", fr, n, steps=50)
    for f, v in W.items():
        for i in range(len(P[f])):
            walk(f, i, v, fr=240 if v > 2 else 300)
    walk("sprint", 0, 7.875, 6, 150); walk("sprint", 1, 6.6, 6, 150); free("sprint", 0, 120, 4); J[-1]["id"] = "sprint_free"
    for i, v in enumerate((1.2, 1.0, .7, 1.2, 1.65)): walk("walk_x", i, v, 4)
    for f in ("crouch_idle", "idle1", "idle2", "idle3", "idle4", "talk1", "talk2", "talk3", "talk4", "phone_call", "phone_look", "film", "photo", "lean", "dance1", "dance2", "dance3", "dance4", "cheer", "cower", "hands_up", "bench1", "bench2", "lounger", "sweep", "fish", "coffee", "window", "cuffed", "guard", "passenger"):
        for i in range(len(P[f])):
            stand(f, i, 300 if f.startswith("dance") else 270)
    for f, fr in dict(wave=90, point=75, stumble=75, combo=90, jab=50, cross=50, hook=50, heavy=60, block=75, hit_face=50, hit_body=60, hit_side=60, hit_back=60, getup_front=90, getup_back=90, vault=90, climb=100, car_in=120, car_out=110, police_stop=90, baton=60, cuffing=150).items():
        for i in range(len(P[f])): free(f, i, fr)


if __name__ == "__main__": globals()["set_" + sys.argv[1]](); save(sys.argv[1])
