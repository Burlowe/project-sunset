import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carkit import *; import studio, wheels as w, rims
bpy.ops.wm.read_factory_settings(use_empty=True); x = 0
for i, (n, f) in enumerate(rims.ALL.items()):
    g, c = f(); print(n, g.tris(), c.tris()); ob = to_object(g, n); ob.location = ((i % 4 - 1.5) * -.95, 0, .45 + .95 * (i // 4)); o2 = to_object(c, n + "c"); o2.location = ob.location
studio.setup("studio", samples=24); studio.shot("_wheels", (1.6, 5.2, 1.2), (0, 0, .92), 58, size=(2000, 1050)); studio.shot("_wheel1", (2.1, 1.1, .75), (1.425, .05, .45), 60, size=(1100, 900))
