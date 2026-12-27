"""Blender: a quick picture of one place of the dressed town, for when the Unreal queue is long. Real models, simple materials.   ... --python Tools/world/preview_area.py -- <view of views.py> [radius] [out.png]"""
import json, math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")]
import bpy
from mathutils import Euler, Matrix, Vector
import views, plan
from kit import Kit
A = sys.argv[sys.argv.index("--") + 1:]; v = views.VIEWS[A[0]]; RAD = float(A[1]) if len(A) > 1 else 55; ROOT = plan.ROOT; OUT = A[2] if len(A) > 2 else f"{ROOT}/Saved/world_shots/blender_{A[0]}.png"
k = Kit("_pv", footprint=False); L = json.load(open(ROOT + "/SourceArt/Models/ground/level.json", encoding="utf-8")); S = bpy.context.scene; lib = {}; yaw = math.radians(v["yaw"]); C = Vector((v["p"][0] + math.cos(yaw) * RAD * .7, -(v["p"][1] + math.sin(yaw) * RAD * .7), 0))
GC = dict(Asphalt="3a3a3d", AsphaltLot="454548", Patch="2a2a2c", White="efeee8", Yellow="e0a92e", Bike="a8543e", Kerb="cfc9bd", Gutter="9a958c", Slab="b7ab98", Coral="b9654c", Deco="e4d8c2", Luna="d3a48c", Plaza="c2b292", PlazaDark="6d645b", Yard="96928a", Drive="a49e95", Lawn="5c7a2f", Soil="4a3323", Edging="d9d4c8", Terrazzo="e6bdb4", DeckX="9b7c5c", DeckY="9b7c5c", PoolTile="4bb5c8", Coping="efece4", Tactile="e0a92e", Shore="dcc8a4", QuayWall="8a857c", Gravel="b5ab98")


def load(path, own=True):
    if path in lib: return lib[path]
    have = set(bpy.data.objects); mats = set(bpy.data.materials)
    if not os.path.exists(path): lib[path] = []; return []
    bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in have and o.type == "MESH"]
    for o in new:
        for c in list(o.data.color_attributes): o.data.color_attributes.remove(c)
        for i, m in enumerate(o.data.materials):
            n = m.name.split(".")[0]
            if n in GC and not own: q = bpy.data.materials.get("G_" + n) or bpy.data.materials.new("G_" + n); q.use_nodes = True; b = next(x for x in q.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); from kit import srgb; b.inputs[0].default_value = (*srgb(GC[n]), 1); b.inputs["Roughness"].default_value = .8; o.data.materials[i] = q
            elif n in k.M: o.data.materials[i] = k._mat(n) if m.name in mats or True else m
        o.hide_render = True; o.hide_viewport = True
    lib[path] = [(o.data, o.matrix_world.copy()) for o in new]; [bpy.data.objects.remove(o) for o in new]; return lib[path]


def place(path, M, own=True, pic=""):
    for me, W in load(path, own):
        if pic:                                                   # another picture on a board
            q = bpy.data.meshes.get(me.name + pic) or me.copy(); q.name = me.name + pic; me = q
            for i, m in enumerate(me.materials):
                if m and m.name.startswith(("Sign_", "Poster_")): me.materials[i] = k._mat(pic)
        o = bpy.data.objects.new("i", me); o.matrix_world = M @ W; S.collection.objects.link(o)


def mat(p, y, s=(1, 1, 1), pitch=0, roll=0): return Matrix.Translation((p[0], -p[1], p[2])) @ Euler((math.radians(-roll), math.radians(-pitch), math.radians(-y)), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))


place(ROOT + "/SourceArt/Models/ground/town.glb", Matrix.Identity(4), False); place(ROOT + "/SourceArt/Models/ground/shore.glb", Matrix.Identity(4), False); [place(f"{ROOT}/SourceArt/Models/built/{b['mesh']}.glb", Matrix.Identity(4)) for b in L["built"] if b["mesh"] in ("prom_wall", "pier", "docks")]; n = 0
for b in L["buildings"]:
    if (Vector((b["p"][0], -b["p"][1], 0)) - C).length < RAD + 25: place(f"{ROOT}/SourceArt/Models/buildings/{b['mesh']}.glb", mat(b["p"], b["yaw"], (1, -1 if b.get("mirror") else 1, 1)))
for name, d in L["props"].items():
    if name.startswith("grass_lawn"): continue
    base, _, pic = name.partition("@"); f = next((f"{ROOT}/SourceArt/Models/{q}/{base}.glb" for q in ("props", "built") if os.path.exists(f"{ROOT}/SourceArt/Models/{q}/{base}.glb")), None)
    for t in d["at"]:
        if f and (Vector((t[0], -t[1], 0)) - C).length < (RAD if not name.startswith("flowers") else RAD * .6): place(f, mat(t[:3], t[4], t[6:9], t[3], t[5]), pic=pic); n += 1
ROWS = {}
[ROWS.update({a: b for a, b in json.load(open(f"{ROOT}/Tools/art/materials/{f}", encoding="utf-8")).items() if a.startswith("Decal_")}) for f in os.listdir(ROOT + "/Tools/art/materials") if f.endswith(".json")]
for nm, x, y, z, pitch, yw, wd, hg, dp in L["decals"]:                # decals as thin sheets in front of the wall or above the ground
    if (Vector((x, -y, 0)) - C).length > RAD or f"Decal_{nm}" not in ROWS: continue
    q = bpy.data.materials.get("D_" + nm)
    if not q:
        q = bpy.data.materials.new("D_" + nm); q.use_nodes = True; b = next(e for e in q.node_tree.nodes if e.type == "BSDF_PRINCIPLED"); im = q.node_tree.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(f"{ROOT}/SourceArt/Textures/_fx/{ROWS['Decal_' + nm]['tex']}.png"); q.node_tree.links.new(im.outputs[0], b.inputs[0]); q.node_tree.links.new(im.outputs[1], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = .8
    a = math.radians(yw); look = Vector((math.cos(a), -math.sin(a), 0)); right = Vector((-math.sin(a), -math.cos(a), 0)); P0 = Vector((x, -y, z))
    if pitch > -45: up, off = Vector((0, 0, 1)), -look * .03
    else: up, right, off = look, right, Vector((0, 0, .03))
    m_ = bpy.data.meshes.new("d"); m_.from_pydata([P0 + off + right * (u * wd / 2) + up * (v * hg / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); uv = m_.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; m_.materials.append(q); S.collection.objects.link(bpy.data.objects.new("d", m_))
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (.40, .55, .85, 1); bg.inputs[1].default_value = .8; su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.energy = 4; su.data.color = (1, .82, .62); su.rotation_euler = Euler((math.radians(68), 0, math.radians(20))); S.collection.objects.link(su)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.angle = math.radians(v["fov"]); cam.data.clip_end = 3000; cam.location = (v["p"][0], -v["p"][1], v["p"][2]); y, p = math.radians(v["yaw"]), math.radians(v["pitch"]); cam.rotation_euler = Vector((math.cos(y) * math.cos(p), -math.sin(y) * math.cos(p), math.sin(p))).to_track_quat("-Z", "Y").to_euler()
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = 1500, 844; S.eevee.taa_render_samples = 16; S.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("PREVIEW", n, "props", len(lib), "models ->", OUT, flush=True)
