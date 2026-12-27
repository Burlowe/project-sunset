"""Blender: a grey city from SourceArt/City/world.json, so gameplay can be tested before the real buildings exist."""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
ROOT = sys.argv[sys.argv.index("--") + 1]; W = json.load(open(ROOT + "/SourceArt/City/world.json", encoding="utf-8")); OUT = ROOT + "/SourceArt/City/greybox.glb"
bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}


def mat(n, c):
    if n not in mats: m = bpy.data.materials.new(n); m.use_nodes = True; next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs[0].default_value = (*c, 1); mats[n] = m
    return mats[n]


def obj(name, v, f, m): me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.validate(); o = bpy.data.objects.new(name, me); me.materials.append(m); bpy.context.scene.collection.objects.link(o); return o


V = lambda p, z=0: (p[0], -p[1], z)                       # game (north, east) to Blender (x, -y)
obj("GB_Ground", [(-340, 345, 0), (340, 345, 0), (340, -345, 0), (-340, -345, 0)], [(3, 2, 1, 0)], mat("GB_Ground", (.09, .09, .1)))
sl = []
for b in W["blocks"]:
    p = b["outer"]; n = len(p); sl.append(obj("s", [V(q, .15) for q in p] + [V(q, 0) for q in p], [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mat("GB_Slab", (.45, .45, .43))))
for a in W["areas"]:
    if a["kind"] == "pedstreet": p = a["poly"]; n = len(p); sl.append(obj("s", [V(q, .15) for q in p] + [V(q, 0) for q in p], [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mats["GB_Slab"]))
bx = []
C = dict(deco=(.75, .35, .42), downtown=(.3, .42, .62), services=(.72, .48, .18), homes=(.5, .32, .22)); T = json.load(open(ROOT + "/Tools/city/buildings.json", encoding="utf-8"))
for b in W["buildings"]:
    w, d, h = b["dims"]; t = math.radians(-b["yaw"]); M = Matrix.Translation(V(b["p"], b["p"][2])) @ Matrix.Rotation(t, 4, "Z"); c = [M @ Vector((sx * d / 2, sy * w / 2, z)) for z in (0, h) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    bx.append(obj("b", c, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], mat("GB_" + T[b["mesh"]]["team"], C[T[b["mesh"]]["team"]])))
import bmesh
def join(os_, name):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
join(sl, "GB_Slabs"); join(bx, "GB_Buildings")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True); print("GREYBOX", os.path.getsize(OUT))
