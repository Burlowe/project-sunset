"""largest turn per frame of the arms and the body in every clip (degrees), to find pops: pops2.py [limit]"""
from hands import *; from pops import read; import glob
lim = float(sys.argv[1]) if len(sys.argv) > 1 else 40
for p in sorted(glob.glob(KIM + "clips/*.gz")):
    h, P, Q = read(p); q = np.concatenate([Q, Q[1:2]]) if h["loop"] else Q; d = np.degrees(2 * np.arccos(np.abs((q[1:] * q[:-1]).sum(-1)).clip(0, 1))); d[:, [i for i, n in enumerate(NAMES) if n.startswith("ik_")]] = 0; dd = np.abs(np.diff(d, axis=0)); k = np.unravel_index(dd.argmax(), dd.shape)
    if dd.max() > lim: print(h["name"], f"turn {d.max():.0f} deg/frame, change {dd.max():.0f} {NAMES[k[1]]} @ {k[0]}")
