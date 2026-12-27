"""Finds pops: joints whose acceleration jumps far above the rest of the clip. usage: pops.py [Name ...]"""
import glob, gzip, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skel import *


def read(p):
    with gzip.open(p) as f: n = int.from_bytes(f.read(4), "little"); h = json.loads(f.read(n)); a = np.frombuffer(f.read(), "<f4").reshape(h["frames"] + 1, len(h["bones"]), 7).astype(float)
    return h, a[..., :3], qn(a[..., 3:])


if __name__ == "__main__":
    J = [IX[b] for b in ("pelvis", "spine_05", "head", "lowerarm_l", "hand_l", "lowerarm_r", "hand_r", "calf_l", "foot_l", "calf_r", "foot_r")]
    for p in sorted(glob.glob(OUT + "clips/*.gz")):
        h, P, Q = read(p)
        if sys.argv[1:] and h["name"][2:] not in sys.argv[1:]: continue
        gp, gq = fk(P, Q); x = gp[:, J]; loop = h["loop"]; x = np.concatenate([x[-3:-1], x, x[1:3]]) if loop else x; o = 2 if loop else 0; a = np.linalg.norm(x[2:] - 2 * x[1:-1] + x[:-2], axis=-1); d = np.linalg.norm(a[1:] - a[:-1], axis=-1) if False else a
        r = np.degrees(2 * np.arccos(np.abs((gq[1:, J] * gq[:-1, J]).sum(-1)).clip(0, 1))); dr = np.abs(np.diff(r, axis=0)); out = []
        for k, j in enumerate(J):
            f = int(a[:, k].argmax()); out.append((a[f, k], NAMES[j], (f + 1 - o) / 30)); 
        out.sort(reverse=True); m = np.unravel_index(dr.argmax(), dr.shape); print(f"{h['name'][2:]:14s} accel cm/f2: " + "  ".join(f"{n} {v:.1f}@{t:.2f}" for v, n, t in out[:4]) + f"   | turn jump {dr.max():.0f} deg/f2 {NAMES[J[m[1]]]}@{(m[0] + 1) / 30:.2f}")
