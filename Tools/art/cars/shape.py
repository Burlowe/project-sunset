"""Quick look at a body skin: python heavy ... --python shape.py -- <car> [views] [zebra|paint]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carkit import *; import studio, importlib
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); car = importlib.import_module(a[0]); t = time.time(); b = car.body(); sk = b.skin(int(a[3]) if len(a) > 3 else 2, fit=getattr(car, "FIT", .0), sculpt=getattr(car, "sculpt", None)); print("skin", len(sk.F), "faces", sk.V.min(0).round(3), sk.V.max(0).round(3), round(time.time() - t, 2), "s")
ob = to_object(sk.geo("Car_Paint"), "skin"); studio.setup("studio", samples=16)
for mode in (a[2] if len(a) > 2 else "zebra").split(","):
    if mode == "zebra": ob.data.materials[0] = studio.zebra()
    elif mode == "cage":
        me = bpy.data.meshes.new("c"); me.from_pydata([tuple(v) for v in b.V], [], [tuple(f) for f in b.F]); o2 = bpy.data.objects.new("c", me); bpy.context.scene.collection.objects.link(o2); m = o2.modifiers.new("w", "WIREFRAME"); m.thickness = .008; mm = bpy.data.materials.new("w"); mm.diffuse_color = (0, 1, 0, 1); me.materials.append(mm); ob.data.materials[0] = material("Car_Paint")
    else: ob.data.materials[0] = material("Car_Paint")
    for v in (a[1] if len(a) > 1 else "side,f34,r34,top").split(","): studio.shot(f"_shape_{a[0]}_{mode}_{v}", **studio.VIEWS[v])
