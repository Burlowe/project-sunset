"""Builds models of team homes: blender -b --factory-startup --python Tools/art/homes/build.py -- id id ...  (no id: all). Env: VIEWS=front,close NIGHT=1 NOPREVIEW=1."""
import faulthandler, importlib, os, sys, traceback
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
WHERE = {}
for f in sorted(os.listdir(D)):
    if f.endswith(".py") and f not in ("build.py", "common.py"):
        for l in open(os.path.join(D, f), encoding="utf-8"):
            if l.startswith("def ") and l.rstrip().endswith("():"): WHERE[l[4:].split("(")[0]] = f[:-3]
ids = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; bad = 0
for i in ids or list(WHERE):
    faulthandler.dump_traceback_later(int(os.environ.get('DEADLINE', '120')), exit=True, file=sys.stdout)
    try: getattr(importlib.import_module(WHERE[i]), i)()
    except Exception: traceback.print_exc(); bad = 1
sys.exit(3 if bad else 0)
