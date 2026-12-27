"""jerk (98th percentile, cm per frame^3) of hands, feet, head, hips, old against new: jerks.py [Name ...]"""
from hands import *; from pops import read; import glob
def J(p): h, P, Q = read(p); gp, _ = fk(P, Q); x = gp[:, [HA["l"], HA["r"], FO["l"], FO["r"], NK[2], 1]]; x = np.concatenate([x[-4:-1], x, x[1:4]]) if h["loop"] else x; return np.percentile(np.linalg.norm(np.diff(x, 3, axis=0), axis=-1), 98, axis=0).round(1)
for p in sorted(glob.glob(KIM + "clips/A_*.gz")):
    n = os.path.basename(p)[2:-8]
    if sys.argv[1:] and n not in sys.argv[1:]: continue
    o = OUT + f"clips/A_{n}.anim.gz"; print(f"{n:16s} new {J(p)}" + (f"   old {J(o)}" if os.path.exists(o) else ""))
