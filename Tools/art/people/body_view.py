"""Pictures of the naked green mannequin of a preset (front, back) with a known camera, as the base for the clothing pictures.
blender -b --python body_view.py -- Name[,Name..]   -> SourceArt/ComfyUI/people/body/<Name>_front.png, _back.png and <Name>.json (camera)"""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import bpy, sys, json, math, os, numpy as np
from mathutils import Vector
ROOT = SUNSET_ROOT + "/SourceArt/"; OUT = ROOT + "ComfyUI/people/body/"; os.makedirs(OUT, exist_ok=True); RES, FOV = 1536, 32.0
for name in sys.argv[sys.argv.index("--") + 1].split(","):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; obs = []
    for part in ("Body", "Face"):
        old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{ROOT}Characters/_raw/mh/{name}_{part}.fbx", use_anim=False)
        for o in set(bpy.data.objects) - old:
            if o.type == "MESH" and o.name.split(".")[0].endswith("_LOD1"): obs.append(o)
            elif o.type == "MESH": bpy.data.objects.remove(o)
    m = bpy.data.materials.new("green"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.02, .55, .05, 1); b.inputs["Roughness"].default_value = .75; b.inputs["Specular IOR Level"].default_value = .15
    hide = bpy.data.materials.new("hide"); P = []
    for o in obs:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); names = [s.name for s in o.data.materials]; bad = [f for f in bm.faces if any(k in names[f.material_index] for k in ("saliva", "eyeshell", "eyelashes", "eyeEdge", "cartilage"))]
        bmesh.ops.delete(bm, geom=bad, context="FACES"); bm.to_mesh(o.data); bm.free()
        for i in range(len(o.data.materials)): o.data.materials[i] = m
        for p in o.data.polygons: p.use_smooth = True
        P.append(np.array([o.matrix_world @ v.co for v in o.data.vertices]))
    P = np.concatenate(P); lo, hi = P.min(0), P.max(0); H = hi[2] - lo[2]; mid = Vector((0, 0, (lo[2] + hi[2]) / 2)); d = (H * 1.10 / 2) / math.tan(math.radians(FOV / 2)) + (hi[1] - lo[1]) / 2
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.angle = math.radians(FOV)
    W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (.62, .62, .62, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .75
    for e, rot in ((2.2, (55, 0, 25)), (1.2, (60, 0, -40))):
        l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = e; l.data.angle = .6; l.rotation_euler = [math.radians(x) for x in rot]; sc.collection.objects.link(l); l["r"] = rot[2]
    sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x = sc.render.resolution_y = RES; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"
    for v, s in (("front", -1), ("back", 1)):                # the character looks to -Y in the FBX space
        cam.location = (0, s * d, mid.z); cam.rotation_euler = (math.radians(90), 0, 0 if s < 0 else math.radians(180))
        for l in [o for o in sc.objects if o.type == "LIGHT"]: l.rotation_euler[2] = math.radians(l["r"] + (0 if s < 0 else 180))
        sc.render.filepath = f"{OUT}{name}_{v}.png"; bpy.ops.render.render(write_still=True)
    json.dump(dict(fov=FOV, res=RES, dist=float(d), height=float(mid.z), lo=lo.tolist(), hi=hi.tolist()), open(f"{OUT}{name}.json", "w")); print("OK", name, "height", round(H, 3))
