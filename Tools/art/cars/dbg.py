import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carkit, coach, importlib, inspect
from carkit import *
bpy.ops.wm.read_factory_settings(use_empty=True); id = sys.argv[sys.argv.index("--") + 1]; S = {}
old = coach.Car._put
def put(s, d, part, g):
    fr = [f for f in inspect.stack()[2:7]]; w = " < ".join(f"{os.path.basename(f.filename)}:{f.function}:{f.lineno}" for f in fr if "coach" in f.filename or "common" in f.filename or id in f.filename or "meridian" in f.filename)[:110]; lo, hi = g.box(); k = (part, w); t = S.setdefault(k, [0, lo, hi]); t[0] += g.tris(); t[1] = np.minimum(t[1], lo); t[2] = np.maximum(t[2], hi)
    V = g.V[0]; N = g.N[0]; i = 0; bad = 0
    for f in g.F: n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); bad += n @ N[i:i + len(f)].mean(0) < -1e-12; i += len(f)
    t.append(bad); old(s, d, part, g)
coach.Car._put = put; m = importlib.import_module(dict(police="meridian", taxi="meridian").get(id, id)); m.build(id)
for (p, w), t in sorted(S.items(), key=lambda q: -q[1][0]): print(f"{t[0]:7d} {p:9s} y {t[1][1]:.2f}..{t[2][1]:.2f} z {t[1][2]:.2f}..{t[2][2]:.2f} flipped {sum(t[3:])}  {w}")
