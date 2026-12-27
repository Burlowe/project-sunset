"""Blender: cuts our test car (SourceArt/Models/_proto/otomobil.glb) into the parts of ARCHITECTURE.md, each with its own pivot.
   blender -b --factory-startup --python Tools/vehicle/split_proto.py -- <project root>
Writes SourceArt/Models/_proto/proto_parts.glb and Content/Data/vehicle_parts/_Proto.json (metres, X forward, Y right, Z up)."""
import bpy, bmesh, json, math, os, sys
from mathutils import Matrix, Vector
ROOT = sys.argv[sys.argv.index("--") + 1]; D = ROOT + "/SourceArt/Models/_proto/"
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D + "otomobil.glb")
body = bpy.data.objects["SM_Otomobil_Govde"]; wheel = next(o for o in bpy.data.objects if o.name.startswith("Tekerlek_OnSol"))
mats = [m.name for m in body.data.materials]; MI = {n: i for i, n in enumerate(mats)}
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world); bm.faces.ensure_lookup_table()
out = []


def islands(b):
    seen, res = set(), []
    for f in b.faces:
        if f in seen: continue
        st, isl = [f], []; seen.add(f)
        while st:
            x = st.pop(); isl.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        res.append(isl)
    return res


def box_of(fs):
    v = [w.co for f in fs for w in f.verts]; return Vector([min(c[i] for c in v) for i in range(3)]), Vector([max(c[i] for c in v) for i in range(3)])


part = bm.faces.layers.int.new("part"); NAMES = ["Body", "Glass", "Interior", "SteeringWheel", "Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Trunk"]; P = {n: i for i, n in enumerate(NAMES)}
# shut lines: cut the painted shell along straight planes so that the doors have clean edges
shell = max(islands(bm), key=lambda s: sum(f.calc_area() for f in s if f.material_index == MI["M_Boya_Kirmizi"]))
for co, no in (((.715, 0, 0), (1, 0, 0)), ((-.300, 0, 0), (1, 0, 0)), ((-.830, 0, 0), (1, 0, 0)), ((0, 0, .285), (0, 0, 1)), ((0, 0, .882), (0, 0, 1)), ((.985, 0, 0), (1, 0, 0)), ((1.835, 0, 0), (1, 0, 0)), ((-1.66, 0, 0), (1, 0, 0)), ((-1.97, 0, 0), (1, 0, 0)), ((0, .60, 0), (0, 1, 0)), ((0, -.60, 0), (0, 1, 0))):
    fs = [f for f in bm.faces if f.is_valid and f.material_index == MI["M_Boya_Kirmizi"]]
    bmesh.ops.bisect_plane(bm, geom=list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs, plane_co=co, plane_no=no, dist=1e-5)
bm.normal_update()
for isl in islands(bm):
    a, b = box_of(isl); c = (a + b) / 2; m = {mats[f.material_index] for f in isl}; big = (b - a).length > 1.6
    if (c - Vector((.38, .34, .945))).length < .12 and "M_Boya_Kirmizi" not in m:
        for f in isl: f[part] = P["SteeringWheel"]
        continue
    if a.x > -.96 and b.x < .80 and max(abs(a.y), abs(b.y)) < .66 and a.z > .40 and b.z < 1.33 and "M_Boya_Kirmizi" not in m and "M_Cam" not in m:
        for f in isl: f[part] = P["Interior"]
        continue
    if not big and .50 < c.x < .68 and abs(c.y) > .74 and .90 < c.z < 1.08:      # mirrors go with the front doors
        for f in isl: f[part] = P["Door_FL" if c.y > 0 else "Door_FR"]
        continue
    for f in isl:
        q = f.calc_center_median(); mm = mats[f.material_index]
        if mm == "M_Cam": f[part] = P["Glass"]; continue
        if .285 < q.z < .882 and abs(q.y) > .60 and -.83 < q.x < .715 and abs(f.normal.z) < .85 and c.z > .27:
            f[part] = P[("Door_F" if q.x > -.30 else "Door_R") + ("L" if q.y > 0 else "R")]
        elif mm == "M_Boya_Kirmizi" and .985 < q.x < 1.835 and abs(q.y) < .60 and f.normal.z > .55 and q.z > .55: f[part] = P["Hood"]
        elif mm == "M_Boya_Kirmizi" and -1.97 < q.x < -1.66 and abs(q.y) < .60 and f.normal.z > .55 and q.z > .55: f[part] = P["Trunk"]
PIV = {"Body": (0, 0, 0), "Glass": (0, 0, 0), "Interior": (0, 0, 0), "SteeringWheel": (.38, .34, .945), "Door_FL": (.70, .84, .60), "Door_FR": (.70, -.84, .60), "Door_RL": (-.30, .86, .60), "Door_RR": (-.30, -.86, .60), "Hood": (.99, 0, .84), "Trunk": (-1.665, 0, .90)}


def emit(name, me, pivot, spin=None):
    me.transform(Matrix.Translation(-Vector(pivot)))
    if spin: me.transform(spin)
    o = bpy.data.objects.new("SM_Proto_" + name, me); me.name = o.name; bpy.context.scene.collection.objects.link(o); out.append(o); return o


swr = Matrix.Rotation(math.radians(-66), 4, "Y")
for n in NAMES:
    b2 = bm.copy(); lay = b2.faces.layers.int["part"]; bmesh.ops.delete(b2, geom=[f for f in b2.faces if f[lay] != P[n]], context="FACES")
    if n.startswith("Door") or n in ("Hood", "Trunk"):       # give the skins a thickness and a dark inner side
        skin = [f for f in b2.faces if mats[f.material_index] == "M_Boya_Kirmizi" and f.calc_area() > 0]
        big = max(islands(b2), key=lambda s: sum(f.calc_area() for f in s)); skin = [f for f in big if mats[f.material_index] == "M_Boya_Kirmizi"]
        inn = Vector((0, -1 if "L" in n[-1:] else 1, 0)) if n.startswith("Door") else Vector((0, 0, -1)); t = .055 if n.startswith("Door") else .02
        dup = bmesh.ops.duplicate(b2, geom=skin + list({e for f in skin for e in f.edges}) + list({v for f in skin for v in f.verts}))
        vm = {}; nf = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]; nv = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
        for v in nv: v.co += inn * t
        for f in nf: f.material_index = MI["M_Plastik_Siyah"]
        bmesh.ops.reverse_faces(b2, faces=nf)
        rim = [(e, dup["edge_map"][e]) for e in {e for f in skin for e in f.edges} if len(e.link_faces) == 1 and e in dup["edge_map"]]
        for e, g in rim:
            try: f = b2.faces.new((e.verts[0], e.verts[1], dup["vert_map"][e.verts[1]], dup["vert_map"][e.verts[0]])); f.material_index = MI["M_Plastik_Siyah"]
            except ValueError: pass
    if n == "Body":                                         # engine bay and boot floor, seen when a lid is open or gone
        for c, s in (((1.36, 0, .52), (.80, 1.16, .30)), ((-1.70, 0, .50), (.55, 1.16, .30)), ((-.05, 0, .34), (1.5, 1.45, .08))):
            r = bmesh.ops.create_cube(b2, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)))
            for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = MI["M_Plastik_Siyah"]
    me = bpy.data.meshes.new(n); b2.to_mesh(me); b2.free(); [me.materials.append(m) for m in body.data.materials]
    # a slim mesh: only the material slots that are used
    used = sorted({p.material_index for p in me.polygons}); keep = [me.materials[i] for i in used]; idx = [used.index(p.material_index) for p in me.polygons]; me.materials.clear(); [me.materials.append(m) for m in keep]
    for p, i in zip(me.polygons, idx): p.material_index = i
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(32))
    emit(n, me, PIV[n], swr.inverted() if n == "SteeringWheel" else None); print(n, len(me.polygons))
w = wheel.data.copy(); emit("Wheel", w, (0, 0, 0))


def mat(n, rgb, em=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .25; return m


def boxes(name, items):
    b = bmesh.new(); ms = []
    for c, s, m in items:
        r = bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1))); fs = {f for v in r["verts"] for f in v.link_faces}
        if m not in ms: ms.append(m)
        for f in fs: f.material_index = ms.index(m)
        bmesh.ops.bevel(b, geom=list({e for f in fs for e in f.edges}), offset=.012, segments=3, affect="EDGES", profile=.6)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); [me.materials.append(m) for m in ms]; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40)); emit(name, me, (0, 0, 0))


blk = bpy.data.materials["M_Plastik_Siyah"]; red, blu, wht, yel = mat("M_SirenRed", (.6, .01, .01)), mat("M_SirenBlue", (.01, .05, .7)), mat("M_SirenWhite", (.8, .8, .8)), mat("M_TaxiSign", (.95, .6, .05))
boxes("LightBar", [((0, 0, .02), (.30, 1.14, .035), blk), ((0, .40, .075), (.25, .30, .08), red), ((0, .16, .075), (.25, .15, .08), red), ((0, 0, .075), (.22, .13, .075), wht), ((0, -.16, .075), (.25, .15, .08), blu), ((0, -.40, .075), (.25, .30, .08), blu)])
boxes("TaxiSign", [((0, 0, .015), (.20, .44, .03), blk), ((0, 0, .085), (.13, .40, .12), yel)])
for o in list(bpy.data.objects):
    if o not in out: bpy.data.objects.remove(o)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=D + "proto_parts.glb", export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
R = lambda v: [round(v[0], 3), round(-v[1], 3), round(v[2], 3)]      # Blender Y points left, the game's Y right
J = {"_doc": "Metres; origin on the ground in the middle of the car, X forward, Y right, Z up. Each part's mesh origin is its pivot. rot = [roll, pitch, yaw] degrees. Every key except parts.Wheel_* is optional. The wheel mesh shows its outer side to -Y (left wheels as they are, right wheels are turned by the code).",
     "size": [4.36, 1.80, 1.44], "wheel_radius": .335, "wheel_width": .225,
     "parts": {**{f"Wheel_{a}{b}": [x, y, .335] for a, x in (("F", 1.30), ("R", -1.30)) for b, y in (("L", -.785), ("R", .785))},
               **{n: R(PIV[n]) for n in NAMES if n.startswith("Door") or n in ("Hood", "Trunk")}, "SteeringWheel": {"pos": R(PIV["SteeringWheel"]), "rot": [0, 66, 0]}},
     "seats": [[-.06, -.34, .66], [-.06, .34, .66], [-.70, -.34, .68], [-.70, .34, .68]], "stand": [[.10, -1.45, 0], [.10, 1.45, 0], [-.75, -1.45, 0], [-.75, 1.45, 0]],
     "lights": {"head": [[2.02, -.62, .60], [2.02, .62, .60]], "tail": [[-2.12, -.60, .77], [-2.12, .60, .77]], "bar": [-.10, 0, 1.425], "exhaust": [[-2.12, .50, .335]]}}
os.makedirs(ROOT + "/Content/Data/vehicle_parts", exist_ok=True); json.dump(J, open(ROOT + "/Content/Data/vehicle_parts/_Proto.json", "w", encoding="utf-8"), indent=1); print("PROTO hazir")
