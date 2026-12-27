import bpy, sys, numpy as np
for p in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p, use_anim=False, automatic_bone_orientation=False)
    print("=====", p)
    for o in bpy.data.objects:
        print(o.type, o.name, "scale", tuple(round(x, 4) for x in o.scale), "rot", tuple(round(x, 3) for x in o.rotation_euler), "parent", o.parent and o.parent.name)
        if o.type == "MESH":
            m = o.data; uv = np.zeros(len(m.loops) * 2); m.uv_layers and m.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); co = np.array([o.matrix_world @ v.co for v in m.vertices])
            mi = np.zeros(len(m.polygons), int); m.polygons.foreach_get("material_index", mi); print("   v", len(m.vertices), "f", len(m.polygons), "groups", len(o.vertex_groups), "bbox", co.min(0).round(3), co.max(0).round(3), "uvs", len(m.uv_layers))
            ls = np.zeros(len(m.polygons), int); m.polygons.foreach_get("loop_start", ls); lt = np.zeros(len(m.polygons), int); m.polygons.foreach_get("loop_total", lt)
            for i, s in enumerate(m.materials):
                f = np.where(mi == i)[0]
                if len(f): l = np.concatenate([np.arange(ls[k], ls[k] + lt[k]) for k in f]); print("     ", i, s and s.name, len(f), "uv", uv[l].min(0).round(3), uv[l].max(0).round(3))
        if o.type == "ARMATURE":
            print("   bones", len(o.data.bones), [b.name for b in o.data.bones][:110])
