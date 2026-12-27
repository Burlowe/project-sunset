"""Prints the profiles of the WorldCost test: mean GPU ms per pass and CPU ms.  python Tools/worldfx/cost.py [pattern]"""
import csv, glob, os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = {}
for f in sorted(glob.glob(f"{R}/Saved/Profiling/CSV/world_*{sys.argv[1] if len(sys.argv) > 1 else ''}*.csv")):
    rows = [r for r in csv.reader(open(f, encoding="utf-8", errors="replace")) if len(r) > 5]; H = rows[0]; D = rows[1:]; n = os.path.basename(f)[6:-4]
    for i, h in enumerate(H):
        v = []
        for r in D[5:-3]:
            try: v.append(float(r[i]))
            except (ValueError, IndexError): pass
        if v and (h.startswith(("GPU", "SunsetWorld")) or h in ("FrameTime", "GameThreadTime", "RenderThreadTime", "RHIThreadTime")): T.setdefault(h, {})[n] = sum(v) / len(v)
cols = sorted({k for v in T.values() for k in v}); print(f"{'':44}" + "".join(f"{c[:14]:>15}" for c in cols))
for h, v in sorted(T.items(), key=lambda q: -max(q[1].values())):
    if max(v.values()) >= (.001 if h.startswith("SunsetW") else .03): print(f"{h[:44]:44}" + "".join(f"{v.get(c, 0):15.2f}" for c in cols))
