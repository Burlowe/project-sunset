"""Builds buildings of the services team.  blender ... --python build.py -- <id> [<id> ...] [nopreview] [views=front,street]
One file per building: b_<id>.py with build(k) and VIEWS."""
import sys, os, importlib, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svc
ids = [a for a in sys.argv[sys.argv.index("--") + 1:] if "=" not in a and a not in ("nopreview", "check")]
if ids == ["all"]: ids = sorted(f[2:-3] for f in os.listdir(os.path.dirname(os.path.abspath(__file__))) if f.startswith("b_"))
bad = 0
for i in ids:
    try: m = importlib.import_module("b_" + i); k = svc.S(i, seed=sum(map(ord, i))); m.build(k); k.shots(m.VIEWS)
    except Exception: traceback.print_exc(); bad += 1
sys.exit(3 if bad else 0)
