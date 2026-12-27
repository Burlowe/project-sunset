"""Numbers for all samples of a set: rank.py <set> [job prefix ...]     loop: best loop error (pose cm + speed) and where; act: how much the hands, head and hips move; step: number of foot contacts; jerk; raw slip of the source"""
from retarget import *
import glob


def one(set_, job, V):
    z = np.load(f"{RAW}gen/{set_}/{job}.npz"); K = len(z["pos"]); out = []
    for i in range(K):
        m = Mo.load(job, i, "ppos" in z, set_); v = V or 0; y = m.heading(); d = m.P[-1, 0] - m.P[0, 0]; real = d[1] / (m.T - 1) * 30
        lo, hi = (75, 200) if v else (120, 240); lo = min(lo, m.T - 12); e, a, b = find_loop(m, lo, hi, real if v else 0.) if m.T > 100 else (0, 0, 0); x = m.P[:, [SX["LeftHand"], SX["RightHand"], SX["Head"], 0]]; act = np.linalg.norm(x - x.mean(0), axis=2).mean(0); j = np.percentile(np.linalg.norm(np.diff(x, 3, axis=0), axis=2), 98, axis=0); n = [int((np.diff(clean(m.C[:, k])) > 0).sum()) for k in (1, 3)]
        out.append((e, f"  #{i} loop {e:5.1f} {a}-{b} act LH {act[0]:.0f} RH {act[1]:.0f} head {act[2]:.0f} hip {act[3]:.0f} steps {n} jerk {j.max():.1f} speed {real:.0f} side {d[0]:.0f} turn {y[-1] - y[0]:.0f} hipz {m.P[:, 0, 2].min():.0f}-{m.P[:, 0, 2].max():.0f}"))
    return out


if __name__ == "__main__":
    s = sys.argv[1]; pre = sys.argv[2:] or [""]
    for f in sorted(glob.glob(f"{RAW}gen/{s}/*.npz")):
        j = os.path.basename(f)[:-4]
        if not any(j.startswith(p) for p in pre): continue
        meta = json.loads(str(np.load(f)["meta"])); v = any(c["type"] == "root2d" for c in meta.get("cons", [])) and j.split("_")[0] in ("walk", "jog", "flee", "sprint") or j.startswith("crouch_walk"); print(j, meta["text"]); [print(t) for _, t in sorted(one(s, j, v))]
