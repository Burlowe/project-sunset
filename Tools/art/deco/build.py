"""Builds buildings of the deco team: blender ... --python Tools/art/deco/build.py -- <id> [...] [--nopics] [--shots=front,street_night]
Each building lives in its own file <id>.py with a function build(k) and an optional PICS dict for finish()."""
import sys, os, importlib, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Kit, finish
bad = []
for i in [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")]:
    try: m = importlib.import_module(i); k = Kit(i, team="deco"); m.build(k); finish(k, **getattr(m, "PICS", {}))
    except Exception: traceback.print_exc(); bad.append(i)
if bad: print("FAILED", bad); sys.exit(3)
