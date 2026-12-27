"""Editor Python: SourceArt/Models/vehicles/<id>/_SM_<id>_<Part>.glb -> /Game/Sunset/Vehicles/<id>/SM_<id>_<Part>, then checks size, pivot, materials.
Tools/ue.sh py Tools/art/cars/import_cars.py [car ...] [--all] [--check] [--new]     only new files unless --all; --check: no import, only the report (Saved/tech/cars_report.json)
--new: into /Game/Sunset/Vehicles/<id>/New, for a time when another program holds the old files; the game prefers that folder. Later: import without --new, then delete the folder New in the editor.
Nanite for parts without see-through materials; the others get three coarser copies (LOD). Body: two convex hulls (UCX_ meshes in the file). Materials by slot name from /Game/Sunset/Materials/MI."""
import glob, json, os, struct, sys, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); EAL = unreal.EditorAssetLibrary; SES = unreal.get_default_object(unreal.StaticMeshEditorSubsystem); AT = unreal.AssetToolsHelpers.get_asset_tools(); MI = "/Game/Sunset/Materials/MI"
SEE = ("Car_Glass", "Car_LensClear", "Car_LensRed", "Car_LensBlue"); A = [a for a in sys.argv[1:] if a[0] != "-"]; every, check = "--all" in sys.argv, "--check" in sys.argv; MF = ROOT + "/Saved/tech/cars_import.json"; os.makedirs(os.path.dirname(MF), exist_ok=True); done = json.load(open(MF)) if os.path.exists(MF) else {}; rep, missing, bad = {}, set(), 0


def head(p):
    with open(p, "rb") as f: f.seek(12); n, _ = struct.unpack("<II", f.read(8)); return json.loads(f.read(n))


def pipeline(nanite, ucx):
    s = unreal.InterchangePipelineStackOverride(); p = unreal.InterchangeGenericAssetsPipeline(); c, m, mt = (p.get_editor_property(k) for k in ("common_meshes_properties", "mesh_pipeline", "material_pipeline")); p.set_editor_property("use_source_name_for_asset", True)
    for o, d in ((c, dict(force_all_mesh_as_type=unreal.InterchangeForceMeshType.IFMT_STATIC_MESH, recompute_normals=False, recompute_tangents=True, use_mikk_t_space=True, use_full_precision_u_vs=True, remove_degenerates=False)), (m, dict(import_static_meshes=True, import_skeletal_meshes=False, build_nanite=nanite, nanite_triangle_threshold=0, generate_lightmap_u_vs=False, collision=ucx, import_collision_according_to_mesh_name=True, force_collision_primitive_generation=False, fallback_collision_type=unreal.InterchangeMeshCollision.NONE)), (mt, dict(import_materials=False))):
        for k, v in d.items():
            try: o.set_editor_property(k, v)
            except Exception as e: unreal.log_warning(f"CARS pipeline {k}: {e}")
    mt.get_editor_property("texture_pipeline").set_editor_property("import_textures", False); p.get_editor_property("animation_pipeline").set_editor_property("import_animations", False); s.add_pipeline(p); return s


cars = A or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(ROOT + "/SourceArt/Models/vehicles/*/_SM_*_Body.glb"))
for id in cars:
    J = json.load(open(f"{ROOT}/Content/Data/vehicle_parts/{id}.json", encoding="utf-8")); dst = f"/Game/Sunset/Vehicles/{id}" + ("/New" if "--new" in sys.argv else "")
    for f in sorted(glob.glob(f"{ROOT}/SourceArt/Models/vehicles/{id}/_SM_{id}_*.glb")):
        n = os.path.basename(f)[1:-4]; q = f"{dst}/{n}"; g = head(f); mats = [m["name"] for m in g.get("materials", [])]; nan = not any(m in SEE for m in mats); m = [round(os.path.getmtime(f), 1), 4]
        if not check and (every or done.get(q) != m or not EAL.does_asset_exist(q)):
            t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name, t.options = f, dst, n, pipeline(nan, n.endswith("_Body")); t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); x = unreal.load_asset(q) if EAL.does_asset_exist(q) else None
            if not isinstance(x, unreal.StaticMesh): unreal.log_error(f"CARS not imported: {q} -> {[str(a) for a in t.get_editor_property('imported_object_paths')]}"); bad += 1; continue
            S = []
            for s in x.get_editor_property("static_materials"):
                k = str(s.get_editor_property("imported_material_slot_name")); k = k if k.startswith("Car_") else str(s.get_editor_property("material_slot_name")); p = f"{MI}/{k}"
                if EAL.does_asset_exist(p): s.set_editor_property("material_interface", unreal.load_asset(p))
                else: missing.add(k)
                s.set_editor_property("material_slot_name", k); S.append(s)
            x.set_editor_property("static_materials", S)
            if not n.endswith("_Body"): SES.remove_collisions(x)
            z = SES.get_nanite_settings(x); z.set_editor_property("enabled", nan)
            if nan: z.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES); z.set_editor_property("fallback_percent_triangles", 1.0)          # reflections trace the coarse copy: it must lie exactly on the sheet
            SES.set_nanite_settings(x, z, True)
            if not nan:
                o = unreal.StaticMeshReductionOptions(); o.set_editor_property("auto_compute_lod_screen_size", False); L = []
                for pc, sc in ((1.0, 1.0), (.5, .22), (.2, .09), (.07, .035)): r = unreal.StaticMeshReductionSettings(); r.set_editor_property("percent_triangles", pc); r.set_editor_property("screen_size", sc); L.append(r)
                o.set_editor_property("reduction_settings", L); SES.set_lods(x, o)
            if EAL.save_loaded_asset(x, False): done[q] = m
            else: unreal.log_error(f"CARS not saved, the file is in use: {q}"); bad += 1; done.pop(q, None)
        x = unreal.load_asset(q) if EAL.does_asset_exist(q) else None
        if not x: unreal.log_error("CARS missing " + q); bad += 1; continue
        b = x.get_bounding_box(); mn, mx = [round(v / 100, 3) for v in b.min.to_tuple()], [round(v / 100, 3) for v in b.max.to_tuple()]; part = n.split("_", 2)[2]; a = next(iter(g["accessors"][0:0]), None); pos = [g["accessors"][p["attributes"]["POSITION"]] for me in g["meshes"] if not me["name"].startswith("UCX") for p in me["primitives"]]; lo = [min(p["min"][i] for p in pos) for i in range(3)]; hi = [max(p["max"][i] for p in pos) for i in range(3)]
        want = ([lo[0], lo[2], lo[1]], [hi[0], hi[2], hi[1]]); err = max(abs(u - v) for u, v in zip(mn + mx, want[0] + want[1])); slots = [str(s.get_editor_property("material_slot_name")) for s in x.get_editor_property("static_materials")]; un = [k for k, s in zip(slots, x.get_editor_property("static_materials")) if not s.get_editor_property("material_interface") or s.get_editor_property("material_interface").get_name() != k]
        rep[n] = dict(min=mn, max=mx, off=round(err, 4), tris=x.get_num_triangles(0), nanite=x.get_num_nanite_triangles() if nan else 0, lods=x.get_num_lods(), hulls=SES.get_convex_collision_count(x), simple=SES.get_simple_collision_count(x), slots=slots, without_material=un)
        if err > .004 or un or (part == "Body" and SES.get_convex_collision_count(x) < 1): bad += 1; unreal.log_warning(f"CARS check {n}: off {err:.3f} m, no material {un}, hulls {SES.get_convex_collision_count(x)}")
    d = rep.get(f"SM_{id}_Body")
    if d: unreal.log(f"CARS {id}: body {[round(b_ - a_, 2) for a_, b_ in zip(d['min'], d['max'])]} m, wanted {J['dims']['length']} x {J['dims']['width']} x {J['dims']['height']}, parts {sum(k.startswith(f'SM_{id}_') for k in rep)}, hulls {d['hulls']}")
json.dump(done, open(MF, "w"), indent=0); json.dump(rep, open(ROOT + "/Saved/tech/cars_report.json", "w"), indent=1); unreal.log(f"CARS finished: {len(rep)} meshes, problems {bad}, missing materials {sorted(missing)}")
