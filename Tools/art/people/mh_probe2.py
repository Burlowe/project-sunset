import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import unreal, os, sys, time, json
OUT = SUNSET_ROOT + "/SourceArt/Characters/_raw/mh"; name = sys.argv[1]; t = time.time(); log = lambda *a: unreal.log(f"[{time.time() - t:.0f}s] " + " ".join(map(str, a)))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/MetaHumanCharacter", "/Game"], True); unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
ch = unreal.load_asset(f"/Game/MH/{name}"); S = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); S.try_add_object_to_edit(ch)
C = ch.internal_collection; I = C.default_instance
for d in I.get_slot_selection_data():
    s = d.selection; log("slot", s.slot_name, s.selected_item.to_asset_name_string() if hasattr(s.selected_item, "to_asset_name_string") else s.selected_item)
    try:
        for p in I.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=s.selected_item)): log("    par", p.name, [str(getattr(p, g)())[:60] for g in ("get_float", "get_color", "get_bool") if hasattr(p, g)])
    except Exception as e: log("   ", e)
log(dir(ch)); 
a = S.spawn_meta_human_actor(ch); ML = unreal.MaterialEditingLibrary; D = {}
for c in a.get_components_by_class(unreal.MeshComponent):
    log("comp", c.get_name(), c.get_class().get_name())
    for i, m in enumerate(c.get_materials()):
        if not m: continue
        k = f"{c.get_name()}_{i}_{m.get_name()}"; D[k] = dict(base=m.get_base_material().get_path_name(), s={}, v={}, t={})
        b = m
        for n in ML.get_scalar_parameter_names(m): D[k]["s"][str(n)] = m.get_scalar_parameter_value(n) if hasattr(m, "get_scalar_parameter_value") else None
        for n in ML.get_vector_parameter_names(m):
            if hasattr(m, "get_vector_parameter_value"): v = m.get_vector_parameter_value(n); D[k]["v"][str(n)] = [v.r, v.g, v.b, v.a]
        for n in ML.get_texture_parameter_names(m):
            x = m.get_texture_parameter_value(n) if hasattr(m, "get_texture_parameter_value") else None
            if x: D[k]["t"][str(n)] = x.get_path_name()
json.dump(D, open(f"{OUT}/{name}_mats.json", "w"), indent=1)
f = [c for c in a.get_components_by_class(unreal.MeshComponent) if c.get_name() == "Face"][0]; m = f.get_materials()[0]
for n in ("Basecolor", "Normal", "Cavity"):
    x = m.get_texture_parameter_value(n); T = unreal.AssetExportTask(); T.object = x; T.filename = f"{OUT}/{name}_face_{n}.png"; T.automated = True; T.prompt = False; T.replace_identical = True; T.exporter = unreal.TextureExporterPNG()
    log("tex", n, unreal.Exporter.run_asset_export_task(T), list(T.errors), os.path.exists(T.filename))
