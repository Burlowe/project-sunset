"""Editor Python: SourceArt/Models/<folder>/<id>.glb -> /Game/Sunset/<Folder>/SM_<id> and SM_<id>__glass.
Tools/ue.sh py Tools/art/tech/import_models.py [folder or id ...] [--all] [--slots] [--budget=240]      new or changed files only, unless --all; --slots: only puts the materials on again; stops after the budget (seconds), refresh.sh repeats it
Folders: buildings, props, vehicles (vehicles/<Id>/<Id>_<Part>.glb -> /Game/Sunset/Vehicles/<Id>/SM_<Id>_<Part>) and every new one; "ground" belongs to the world builder, "vehicles" to the car artist (only when named).
Materials are never imported: a slot named X gets /Game/Sunset/Materials/MI/X. Report: Saved/tech/import_report.json (missing materials, failed files). See Docs/MATERIALS.md."""
import os as _os
PY = _os.environ.get("PY", "python")
import os, sys, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, ue_lib; importlib.reload(ue_lib)
from ue_lib import *
SKIP = ("ground", "vehicles", "_raw", "_preview", "_tmp"); PY = PY; SRC = ROOT + "/SourceArt/Models"; TMP = ROOT + "/Intermediate/TechImport"; MF = ROOT + "/Saved/tech/models.json"; VERSION = 5
A = [a for a in sys.argv[1:] if a[0] != "-"]; every = "--all" in sys.argv; done = json.load(open(MF)) if os.path.exists(MF) else {}; os.makedirs(TMP, exist_ok=True); t0 = time.time()
CF, SES = unreal.CollisionTraceFlag, unreal.get_default_object(unreal.StaticMeshEditorSubsystem)
HINT = lambda info, top: info.get("collision") or ("mesh" if top != "props" else "box")

# ---- what to do
jobs = []
for d, _, F in os.walk(SRC):
    rel = os.path.relpath(d, SRC).replace("\\", "/"); top = rel.split("/")[0]
    if rel == "." or ((top in SKIP or top[0] in "._") and top not in A): continue
    for f in sorted(F):
        if not f.endswith(".glb") or f[0] == "_": continue
        n = f[:-4]; dst = "/Game/Sunset/" + "/".join(x[:1].upper() + x[1:] for x in rel.split("/")); p = f"{d}/{f}".replace("\\", "/"); m = round(os.path.getmtime(p), 1)
        if A and n not in A and top not in A and rel not in A: continue
        k = f"{dst}/SM_{n}"
        if not every and "--slots" not in sys.argv and have(k) and done.get(k) == [m, VERSION]: continue
        side = f"{d}/{n}.json"; info = json.load(open(side, encoding="utf-8")) if os.path.exists(side) else {}; jobs.append((p, k, dst, n, m, info, top))
log(f"models: {len(jobs)} to import"); missing, failed, report = {}, [], []


def dress(mesh, slots):
    """Slots by name. The order of the sections is the order in the file."""
    a = []
    for s in mesh.get_editor_property("static_materials"):
        n = str(s.get_editor_property("material_slot_name")) or str(s.get_editor_property("imported_material_slot_name")); p = f"{MAT}/MI/{n}"
        if not have(p): missing.setdefault(n, set()).add(mesh.get_name()); p = "/Engine/EngineMaterials/WorldGridMaterial" if not have(f"{MAT}/MI/Plastic_Grey") else f"{MAT}/MI/Plastic_Grey"
        s.set_editor_property("material_interface", unreal.load_asset(p)); s.set_editor_property("material_slot_name", n); a.append(s)
    mesh.set_editor_property("static_materials", a)


def prop_material(n, dst, pics, info):
    """Own instance for a prop that brings its pictures (AI made models). Roughness and metal come straight from the picture."""
    X = {}
    for k, (srgb_, c, g) in dict(D=(True, unreal.TextureCompressionSettings.TC_BC7, unreal.TextureGroup.TEXTUREGROUP_WORLD), N=(False, unreal.TextureCompressionSettings.TC_NORMALMAP, unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP), ORM=(False, unreal.TextureCompressionSettings.TC_MASKS, unreal.TextureGroup.TEXTUREGROUP_WORLD)).items():
        if k not in pics: continue
        t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name = pics[k], dst + "/Textures", f"T_{n}_{k}"; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); x = unreal.load_asset(f"{dst}/Textures/T_{n}_{k}")
        if x: x.set_editor_properties(dict(srgb=srgb_, compression_settings=c, lod_group=g, flip_green_channel=False)); save(x); X[k] = x
    i, _ = asset(f"MI_{n}", dst + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.clear_all_material_instance_parameters(i); MEL.set_material_instance_parent(i, unreal.load_asset(MAT + "/M_Surface"))
    for k, v in dict(Tile=1, RoughMin=.04, RoughMax=1, Metal=1, Bare=0, Macro=0, Grime=info.get("grime", .15), GrimeHeight=.25, Streaks=0, Porosity=.25, Puddles=0, NormalStrength=1).items(): MEL.set_material_instance_scalar_parameter_value(i, k, float(v))
    for k, x in X.items(): MEL.set_material_instance_texture_parameter_value(i, "Tex" + k, x)
    MEL.update_material_instance(i); save(i); return i


def pipeline(info, top, glass):
    s = unreal.InterchangePipelineStackOverride(); p = unreal.InterchangeGenericAssetsPipeline(); hint = HINT(info, top) if not glass else "mesh"; own = top == "buildings"
    c, m = p.get_editor_property("common_meshes_properties"), p.get_editor_property("mesh_pipeline"); mt = p.get_editor_property("material_pipeline"); p.set_editor_property("use_source_name_for_asset", True); p.set_editor_property("reimport_strategy", unreal.ReimportStrategyFlags.APPLY_PIPELINE_PROPERTIES)
    for k, v in dict(force_all_mesh_as_type=unreal.InterchangeForceMeshType.IFMT_STATIC_MESH, recompute_normals=False, recompute_tangents=True, use_mikk_t_space=True, use_full_precision_u_vs=True, remove_degenerates=False, vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE).items(): c.set_editor_property(k, v)
    for k, v in dict(import_static_meshes=True, import_skeletal_meshes=False, build_nanite=not glass and not own, nanite_triangle_threshold=0, generate_lightmap_u_vs=False, collision=hint in ("box", "hull"), import_collision_according_to_mesh_name=True, force_collision_primitive_generation=False, max_lumen_mesh_cards=32 if top == "buildings" else 12).items():
        try: m.set_editor_property(k, v)
        except Exception as e: unreal.log_warning(f"TECH pipeline {k}: {e}")
    m.set_editor_property("fallback_collision_type", unreal.InterchangeMeshCollision.NONE)
    mt.set_editor_property("import_materials", False); mt.get_editor_property("texture_pipeline").set_editor_property("import_textures", False); p.get_editor_property("animation_pipeline").set_editor_property("import_animations", False); s.add_pipeline(p); return s, hint


if "--slots" in sys.argv:
    for p, k, dst, n, m, info, top in jobs:
        for q in (k, k + "__glass"):
            if have(q): x = unreal.load_asset(q); dress(x, None); save(x)
    jobs = []
BUDGET = float(next((a[9:] for a in sys.argv if a.startswith("--budget=")), 240)); more = 0
for c in range(0, len(jobs), 12):
    if time.time() - t0 > BUDGET: more = len(jobs) - c; break                                 # let others have the queue; run it again for the rest
    part = jobs[c:c + 12]; lst = f"{TMP}/list_{os.getpid()}.json"; json.dump([[p, f"{TMP}{dst[12:]}", f"SM_{n}", HINT(info, top), bool(info.get("wind"))] for p, k, dst, n, m, info, top in part], open(lst, "w")); r = subprocess.run([PY, HERE + "/prep_glb.py", lst], capture_output=True, text=True)
    if r.returncode: unreal.log_error("TECH prep: " + r.stderr[-600:]); break
    by = {}; [by.setdefault(o["src"], []).append(o) for o in json.load(open(lst + ".out"))]
    for p, k, dst, n, m, info, top in part:
        ok = True; new = []
        for o in by.get(p, []):
            if "error" in o: unreal.log_error(f"TECH {p}: {o['error']}"); ok = False; continue
            glass = o["asset"].endswith("__glass"); st, hint = pipeline(info, top, glass); t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name, t.options = o["file"], dst, o["asset"], st; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); q = f"{dst}/{o['asset']}"; x = unreal.load_asset(q) if have(q) else None
            if not isinstance(x, unreal.StaticMesh): unreal.log_error(f"TECH no mesh: {q} from {o['file']} -> {[str(a) for a in t.get_editor_property('imported_object_paths')]}"); ok = False; continue
            b = x.get_editor_property("body_setup"); wind = info.get("wind")
            if hint == "none": SES.remove_collisions(x)
            if b: b.set_editor_property("collision_trace_flag", CF.CTF_USE_COMPLEX_AS_SIMPLE if hint == "mesh" else CF.CTF_USE_DEFAULT)
            if not glass and (wind or n.startswith(("fence_chain", "grass_", "seaweed"))):               # crowns keep their area in the distance
                z = SES.get_nanite_settings(x); z.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA); SES.set_nanite_settings(x, z, True)
            if not glass and top == "buildings":                                                                        # the coarse copy is also the collision and the shape for Lumen: keep stairs, posts and sills
                z = SES.get_nanite_settings(x); z.set_editor_properties(dict(enabled=True, fallback_target=unreal.NaniteFallbackTarget.RELATIVE_ERROR, fallback_relative_error=.15)); SES.set_nanite_settings(x, z, True)
            if o["pics"]: mi = prop_material(n, dst, o["pics"], info); q_ = list(x.get_editor_property("static_materials")); [s.set_editor_property("material_interface", mi) for s in q_]; x.set_editor_property("static_materials", q_)
            else: dress(x, o["slots"])
            ok = save(x) and ok; bb = x.get_bounding_box(); sz = bb.max - bb.min; new.append(o["asset"]); report.append(dict(asset=q, tris=o["tris"], nanite=x.get_num_nanite_triangles(), fallback=x.get_num_triangles(0), size=[round(sz.x / 100, 2), round(sz.y / 100, 2), round(sz.z / 100, 2)], uv=x.get_num_tex_coords(0), panes=o["panes"], collision=hint, simple=SES.get_simple_collision_count(x) + SES.get_convex_collision_count(x)))
        if ok: done[k] = [m, VERSION]
        else: failed.append(p)
        for o in by.get(p, []):
            for f in [o.get("file")] + list(o.get("pics", {}).values()):
                if f and os.path.exists(f): os.remove(f)
    json.dump(done, open(MF, "w"), indent=0); unreal.SystemLibrary.collect_garbage(); log(f"{min(c + 12, len(jobs))} of {len(jobs)} files, {time.time() - t0:.0f} s")
json.dump(dict(imported=report, failed=failed, missing={k: sorted(v) for k, v in missing.items()}), open(ROOT + "/Saved/tech/import_report.json", "w"), indent=1); [log("MISSING material", k, "in", ", ".join(sorted(v)[:5])) for k, v in missing.items()]; log(f"import finished: {len(report)} meshes, {len(failed)} failed, {len(missing)} missing materials, {time.time() - t0:.0f} s" + (f", NOT YET DONE: {more}, run again" if more else ""))
