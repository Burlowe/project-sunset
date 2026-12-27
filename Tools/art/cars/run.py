"""run.py -- <car,car> [views|none] [engine EEVEE|CYCLES] [env studio|street] [samples] : builds cars, exports them, takes pictures."""
import sys, os, traceback; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, time, carkit, studio
from carkit import *
from common import save, show
V = dict(studio.VIEWS); a = sys.argv[sys.argv.index("--") + 1:]; views = (a[1] if len(a) > 1 else "f34,r34,side,front,rear").split(","); eng = a[2] if len(a) > 2 else "EEVEE"; env = a[3] if len(a) > 3 else "studio"; smp = int(a[4]) if len(a) > 4 else (24 if eng == "EEVEE" else 96); bad = 0
MODULE = dict(police="meridian", taxi="meridian")
for id in a[0].split(","):
    try:
        t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); m = importlib.import_module(MODULE.get(id, id)); carkit.PAINT.clear(); carkit.PAINT.update({"Car_Paint": "7a1420", "Car_Paint2": "101114"}); carkit.PAINT.update(getattr(m, "PAINTS", {}).get(id, {})); r = m.build(id); c, parts, w, cal, wheels, seats, steer, k = r
        obs, js = save(c, parts, w, cal, wheels, k["W"], k["R"], seats, steer, k["extra"], export=os.environ.get("NOEXPORT") is None); show(c, obs, wheels, steer); print(id, "built in", round(time.time() - t, 1), "s", flush=True)
        if views[0] == "none": continue
        studio.setup(env, eng, samples=smp, size=(1600, 900) if eng == "EEVEE" else (1920, 1080)); ZB = os.environ.get("ZEBRA")
        if ZB:
            z = studio.zebra(); [o.data.materials.__setitem__(i, z) for o in obs.values() for i, x in enumerate(o.data.materials) if x.name in ("Car_Paint", "Car_Paint2", "Car_Livery")]
        VV = dict(V); VV.update(getattr(m, "VIEWS", {}))
        for v in views:
            hide = VV[v].get("hide", ())
            for n, ob in obs.items(): ob.hide_render = n in hide
            if "floor" in bpy.data.objects: bpy.data.objects["floor"].hide_render = "floor" in hide
            if "open" in VV[v]:
                for n, ax, ang in [q for q in VV[v]["open"] if q[0] in obs]: obs[n].rotation_euler = [rad(ang) if i == "XYZ".index(ax) else 0 for i in range(3)]
            studio.shot(f"{id}_{v}" + ("" if eng == "EEVEE" else "_final") + ("" if env == "studio" else "_" + env) + ("_zebra" if ZB else ""), **{q: x for q, x in VV[v].items() if q not in ("hide", "open")})
            if "open" in VV[v]:
                for n, ax, ang in [q for q in VV[v]["open"] if q[0] in obs]: obs[n].rotation_euler = (0, 0, 0)
    except Exception: traceback.print_exc(); bad = 1
sys.stdout.flush()
if bad: raise SystemExit(3)
