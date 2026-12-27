"""A small evening scene of finished props (.glb files as delivered) to judge them together and for the video. run.sh beauty -> _preview/props/_beauty_*.png"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkit import *
K = PKit("_beauty"); S, cam = stage(sun=(11, 118), ground=(.30, .27, .25)); S.eevee.taa_render_samples = 48; S.render.resolution_x, S.render.resolution_y = 1600, 900
w = S.world.node_tree; r = next(n for n in w.nodes if n.type == "VALTORGB").color_ramp; r.elements[0].color = (1.0, .46, .20, 1); r.elements[1].color = (.62, .42, .50, 1); r.elements[-1].color = (.22, .30, .55, 1); su = bpy.data.objects["sun"]; su.data.color = (1, .62, .34); su.data.energy = 6; C_ = {}
road = bpy.data.materials.new("road"); road.use_nodes = True; b = road.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = (.045, .045, .05, 1); b.inputs["Roughness"].default_value = .35
def slab(x0, x1, y0, y1, z, m): me = bpy.data.meshes.new("s"); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = bpy.data.objects.new("s", me); S.collection.objects.link(o)
slab(-120, 120, -4, 4, .002, road)


def put(id, x, y, z=0.0, yaw=0, s=1.0):
    if id not in C_:
        bpy.ops.object.select_all(action="DESELECT"); bpy.ops.import_scene.gltf(filepath=f"{ROOT}/SourceArt/Models/props/{id}.glb"); L = [o for o in bpy.context.selected_objects if o.type == "MESH"]; C_[id] = []
        for o in L:
            for q in o.material_slots:
                n = q.material.name.split(".")[0]; q.material.name = "raw_" + n if not n.startswith("raw_") else n; n = n.replace("raw_", "")
                if n in K.M: q.material = K._mat(n)
            if o.data.color_attributes: o.data.color_attributes[0].name = "Col"
            if o.data.uv_layers: o.data.uv_layers[0].name = "UVMap"
            C_[id].append(o.data); bpy.data.objects.remove(o)
    for d in C_[id]: o = bpy.data.objects.new(id, d); o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(yaw)); o.scale = (s,) * 3; S.collection.objects.link(o)


g = np.random.default_rng(4); P = ("palm_coco_a", "palm_coco_c", "palm_royal_m", "palm_coco_b")
for i in range(9): x = -34 + i * 9.5; put(P[i % 3], x, 7.4 + g.normal() * .3, 0, g.uniform(0, 360), g.uniform(.92, 1.08)); put(P[(i * 2 + 1) % 4], x + 4, -7.6 + g.normal() * .3, 0, 250 + g.normal() * 25, g.uniform(.92, 1.08)); put("tree_grate", x, 7.4)
for i in range(5): put("lamp_park", -30 + i * 16, 5.6); put("lamp_road", -22 + i * 18, -5.2, 0, 90)
for i in range(6): put("hedge_straight", 6 - 2 * i - 1, 11.2, 0, 90)
for x, y, id, yaw in ((-3, 6.4, "bench_wood", -90), (2.2, 6.2, "bike_rack", 90), (-9, 9.6, "umbrella_white", 0), (-9, 9.6, "patio_set", 20), (-14, 9.2, "umbrella_coral", 0), (-14, 9.2, "patio_set", 60), (5.5, 9.8, "bush_bougainvillea", 0), (9.0, 9.4, "palm_cluster", 40), (11.5, 6.6, "planter_long", 90), (-19, 9.5, "bush_hibiscus", 0), (-22, 10, "tree_poinciana", 0), (8.3, 5.4, "hydrant" if os.path.exists(ROOT + "/SourceArt/Models/props/hydrant.glb") else "bollard", 0), (14, 5.4, "sign_beach", 0), (-6.5, 5.6, "chalk_sign", 20), (15.5, 9, "agave", 0), (13.4, 9.6, "grass_muhly", 0), (16.6, 7.6, "grass_muhly", 90), (17.5, 9.4, "bush_seagrape", 0), (12.2, -6.4, "rock_3", 0), (10.4, -7.2, "grass_beach", 0), (9.2, -6.3, "grass_beach", 50), (14.4, -7.4, "grass_beach", 120), (3, -6.4, "rope_posts", 90), (.5, -6.4, "rope_posts", 90), (-2, -6.4, "rope_posts", 90), (-4.5, -6.4, "rope_posts", 90)): put(id, x, y, 0, yaw)
person(1.0, 5.2, 200); person(-1.2, 5.6, 20)
os.makedirs(ROOT + "/SourceArt/Models/_preview/props", exist_ok=True)
for n, p, t, l in (("street", (21, 1.2, 1.7), (-10, 2.6, 4.2), 26), ("garden", (16.5, 2.2, 1.65), (3, 9.5, 1.9), 30), ("low", (13.5, -3.2, 1.2), (-12, -9.5, 5.6), 24)): aim(cam, p, t, l); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/props/_beauty_{n}.png"; bpy.ops.render.render(write_still=True)
print("DONE beauty")
