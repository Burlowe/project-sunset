"""poke.py -- <car,...>: lists inner parts that stick out of the body skin."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib; from carkit import *
for id in sys.argv[sys.argv.index("--") + 1].split(","):
    bpy.ops.wm.read_factory_settings(use_empty=True); m = importlib.import_module(dict(police="meridian", taxi="meridian").get(id, id)); r = m.build(id); c, parts = r[0], r[1]; n = 0
    for part in ("Interior", "Body"):
        g = parts[part].flat(); V = g.V[0]; seen = {}; mat = {}
        for f, mm in zip(g.F, g.M):
            for i in f: mat[i] = mm
        for i, v in enumerate(V):
            mm = mat.get(i, "")
            if part == "Body" and mm not in ("Car_Interior", "Car_Liner", "Car_Carpet", "Car_Disc"): continue
            h = c.tree.find_nearest(Vector(v), .12)
            if h[0] is None: continue
            nr = c.full.N[list(c.full.F[h[2]])].mean(0); d = float((v - A(h[0])) @ unit(nr)); lat = np.linalg.norm(v - A(h[0]) - d * unit(nr))
            if d > .002 and lat < .01: k = (part, mm, *(np.round(v * A([1, abs(v[1]) and np.sign(v[1]), 1]), 1) + 0.0).tolist()); seen[k] = max(seen.get(k, 0), d)
        for k, d in sorted(seen.items(), key=lambda q: -q[1])[:25]: print("POKE", id, *k, f"{d * 1000:.0f} mm"); n += 1
    print("POKE", id, "places:", n, flush=True)
