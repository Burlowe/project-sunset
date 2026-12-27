"""Probe: which parts of the engine's own MetaHuman presets can be read by script? (geometry, textures, materials of one preset)"""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import unreal, sys, os, time, json
OUT = SUNSET_ROOT + "/SourceArt/Characters/_raw/mh"; os.makedirs(OUT, exist_ok=True)
name = sys.argv[1] if len(sys.argv) > 1 else "Bruce"; t = time.time(); log = lambda *a: unreal.log(f"[{time.time() - t:.0f}s] " + " ".join(map(str, a)))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/MetaHumanCharacter", "/Game"], True); log("scanned")
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
EL = unreal.EditorAssetLibrary; dst = f"/Game/MH/{name}"
if not EL.does_asset_exist(dst): EL.duplicate_asset(f"/MetaHumanCharacter/Optional/Presets/{name}", dst)
ch = unreal.load_asset(dst); log("char", ch); S = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
log("hires", ch.has_high_resolution_textures if hasattr(ch, "has_high_resolution_textures") else "?"); log([m for m in dir(S) if not m.startswith("_")])
log("edit", S.try_add_object_to_edit(ch)); log("can build", S.can_build_meta_human(ch, True)); 
a = S.spawn_meta_human_actor(ch); log("actor", a)
for c in a.get_components_by_class(unreal.MeshComponent):
    log(c.get_name(), c.get_class().get_name())
    me = c.get_skinned_asset() if hasattr(c, "get_skinned_asset") else None
    if me:
        log("  mesh", me.get_path_name(), "slots", [str(x.material_slot_name) for x in me.materials])
        T = unreal.AssetExportTask(); T.object = me; T.filename = f"{OUT}/{name}_{c.get_name()}.fbx"; T.automated = True; T.prompt = False; T.replace_identical = True
        o = unreal.FbxExportOption(); o.level_of_detail = True; o.collision = False; o.export_morph_targets = False; T.options = o; T.exporter = unreal.SkeletalMeshExporterFBX()
        log("  fbx", unreal.Exporter.run_asset_export_task(T), T.filename, list(T.errors))
    for i, m in enumerate(c.get_materials()):
        if not m: continue
        log("  mat", i, m.get_name(), m.get_class().get_name(), m.get_base_material().get_path_name())
        for tn in unreal.MaterialEditingLibrary.get_texture_parameter_names(m):
            x = m.get_texture_parameter_value(tn) if hasattr(m, "get_texture_parameter_value") else unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(m, tn)
            if x: log("     ", tn, x.get_path_name(), x.blueprint_get_size_x() if hasattr(x, "blueprint_get_size_x") else "")
EL.save_directory("/Game/MH", False, True); log("saved")
