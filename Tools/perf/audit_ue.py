"""Editor Python: what the map and the game's assets consist of -> Saved/perf/audit.json.  JOB=ue_py Tools/ue.sh py Tools/perf/audit_ue.py ; python Tools/perf/audit.py prints it."""
import json, os, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
assert les.load_level("/Game/Maps/SantaVela"); meshes, mats, comps = {}, {}, []


def mat(m):
    if not m: return None
    p = m.get_path_name().split(".")[0]
    if p not in mats:
        b = m.get_base_material(); o = {}
        for k in ("blend_mode", "two_sided", "dithered_lod_transition", "shading_model"):
            try: o[k] = str(b.get_editor_property(k)).split(".")[-1].split(":")[0]
            except Exception: pass
        try: o["wpo"] = MEL.get_material_property_input_node(b, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET) is not None
        except Exception: o["wpo"] = "?"
        try: o["pdo"] = MEL.get_material_property_input_node(b, unreal.MaterialProperty.MP_PIXEL_DEPTH_OFFSET) is not None
        except Exception: pass
        o["base"] = b.get_name(); mats[p] = o
    return p


def mesh(m):
    p = m.get_path_name().split(".")[0]
    if p not in meshes:
        n = m.get_editor_property("nanite_settings"); lods = m.get_num_lods(); b = m.get_bounds().box_extent
        meshes[p] = dict(nanite=bool(n.get_editor_property("enabled")), tris=[m.get_num_triangles(i) for i in range(lods)], mats=[mat(s.get_editor_property("material_interface")) for s in m.get_editor_property("static_materials")], size=[round(b.x * 2), round(b.y * 2), round(b.z * 2)], keep=str(n.get_editor_property("keep_percent_triangles")), sections=m.get_num_sections(0))
        try: meshes[p]["foliage"] = bool(n.get_editor_property("preserve_area"))
        except Exception: pass
    return p


other = {}
for a in eas.get_all_level_actors():
    cs = a.get_components_by_class(unreal.StaticMeshComponent)
    if not cs: k = a.get_class().get_name(); other[k] = other.get(k, 0) + 1
    for c in cs:
        m = c.static_mesh
        if not m: continue
        inst = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1; g = lambda k: c.get_editor_property(k)
        comps.append(dict(actor=str(a.get_actor_label()), folder=str(a.get_folder_path()), mesh=mesh(m), n=inst, ism=isinstance(c, unreal.InstancedStaticMeshComponent), shadow=bool(g("cast_shadow")), visible=bool(g("visible")), cull=[int(g("instance_start_cull_distance")), int(g("instance_end_cull_distance"))] if isinstance(c, unreal.InstancedStaticMeshComponent) else [0, int(g("ld_max_draw_distance"))],
                          wpo_off=int(g("world_position_offset_disable_distance")), dfl=bool(g("affect_distance_field_lighting")), mob=str(c.mobility).split(".")[-1][:9], over=[mat(x) for x in g("override_materials")]))
tex = {}; skel = {}; cars = {}
for p in EAL.list_assets("/Game", recursive=True):
    d = EAL.find_asset_data(p); c = str(d.asset_class_path.asset_name); q = p.split(".")[0]
    if c == "Texture2D":
        t = d.get_asset(); tex[q] = [t.blueprint_get_size_x(), t.blueprint_get_size_y(), str(t.get_editor_property("compression_settings")).split(".")[-1].split(":")[0], bool(t.get_editor_property("never_stream")), str(t.get_editor_property("lod_group")).split(".")[-1].split(":")[0], bool(t.get_editor_property("virtual_texture_streaming"))]
    elif c == "SkeletalMesh" and "/Sunset/" in q:
        s = d.get_asset(); es = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); n = es.get_lod_count(s); o = dict(lods=n, verts=[es.get_num_verts(s, i) for i in range(n)], mats=[mat(x.get_editor_property("material_interface")) for x in s.get_editor_property("materials")])
        try: o["screen"] = [round(x.get_editor_property("screen_size").get_editor_property("default"), 3) for x in s.get_editor_property("lod_info")]
        except Exception as e: o["screen"] = str(e)[:80]
        try: o["nanite"] = bool(s.get_editor_property("nanite_settings").get_editor_property("enabled"))
        except Exception: pass
        skel[q] = o
    elif c == "StaticMesh" and "/Vehicles/" in q: m = d.get_asset(); mesh(m); cars[q] = 1
json.dump(dict(meshes=meshes, mats=mats, comps=comps, other=other, tex=tex, skel=skel, cars=list(cars)), open(ROOT + "/Saved/perf/audit.json", "w")); unreal.log(f"PERF audit: {len(comps)} components, {len(meshes)} meshes, {len(tex)} textures, {len(skel)} people")
