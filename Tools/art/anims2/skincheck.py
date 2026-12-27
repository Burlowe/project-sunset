"""Skin of finished clips against the floor (and jerks): skincheck.py [Name ...]   lowest skin point per clip, where and when; negative = below the floor"""
from hands import *; from pops import read; from view import body, skin; import glob
b = body(); pick = np.arange(0, len(b["v"]), 6); SUB = dict(b, v=b["v"][pick], wi=b["wi"][pick], w=b["w"][pick])
for p in sorted(glob.glob(KIM + "clips/A_*.anim.gz")):
    h, P, Q = read(p); n = h["name"][2:]
    if sys.argv[1:] and n not in sys.argv[1:]: continue
    gp, gq = fk(P, Q); L = []
    for f in range(0, len(P), 2): v = skin(SUB, gp[f], gq[f]); k = v[:, 2].argmin(); L.append((float(v[k, 2]), NAMES[SUB["wi"][k, 0]], f))
    lo = min(L); hi = max(L); bad = sum(x[0] < -2 for x in L); print(f"{n:16s} lowest {lo[0]:.1f} ({lo[1]} {lo[2] / 30:.2f}s), frames below -2 cm: {bad * 2}/{len(P)}, highest gap {hi[0]:.1f} ({hi[2] / 30:.2f}s)")
