"""MetaHuman presets -> files for Blender, from the presets that come with the engine's MetaHuman plugin (your own licence from Epic applies): body + face FBX (all LODs, skin weights) and the composed skin, body and eye colour,
baked by photographing the preset's own materials on a flat sheet in UV space.   mh.sh pygpu mh_export.py Name[,Name...] [nofbx]"""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import unreal, os, sys, time, json
OUT = SUNSET_ROOT + "/SourceArt/Characters/_raw/mh"; os.makedirs(OUT, exist_ok=True); t = time.time(); log = lambda *a: unreal.log(f"PEOPLE [{time.time() - t:.0f}s] " + " ".join(map(str, a)))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/MetaHumanCharacter", "/Game"], True); unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
EL = unreal.EditorAssetLibrary; S = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); RL = unreal.RenderingLibrary


def sheet(u):
    a = AS.spawn_actor_from_class(unreal.DynamicMeshActor, unreal.Vector(0, 0, 5000 + 300 * u)); c = a.dynamic_mesh_component; m = c.get_dynamic_mesh()
    unreal.GeometryScript_Primitives.append_rectangle_xy(m, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 100, 100, 1, 1)
    if u: unreal.GeometryScript_UVs.translate_mesh_u_vs(m, 0, unreal.Vector2D(u, 0), unreal.GeometryScriptMeshSelection())
    return a, c


SH = [sheet(0), sheet(1)]; cam = AS.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 5200)); cc = cam.capture_component2d
cc.set_editor_property("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC); cc.set_editor_property("ortho_width", 100.0); cc.set_editor_property("capture_every_frame", False); cc.set_editor_property("capture_on_movement", False)
cc.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
RT = {}


def bake(mat, u, size, src, fname):
    k = (size, src); a, c = SH[u]; c.set_material(0, mat); hdr = src != unreal.SceneCaptureSource.SCS_BASE_COLOR
    if k not in RT: RT[k] = RL.create_render_target2d(W, size, size, unreal.TextureRenderTargetFormat.RTF_RGBA16F if hdr else unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cam.set_actor_location_and_rotation(unreal.Vector(0, 0, 5000 + 300 * u + 150), unreal.Rotator(pitch=-90, yaw=0, roll=0), False, True); cc.clear_show_only_components(); cc.show_only_component(c)
    cc.set_editor_property("capture_source", src); cc.set_editor_property("texture_target", RT[k]); unreal.AutomationLibrary.finish_loading_before_screenshot()
    for _ in range(2): cc.capture_scene()
    RL.export_render_target(W, RT[k], OUT, fname)


BC, NR = unreal.SceneCaptureSource.SCS_BASE_COLOR, unreal.SceneCaptureSource.SCS_NORMAL
for name in sys.argv[1].split(","):
    dst = f"/Game/MH/{name.replace('-', '_')}"
    if not EL.does_asset_exist(dst): EL.duplicate_asset(f"/MetaHumanCharacter/Optional/Presets/{name}", dst)
    ch = unreal.load_asset(dst); ok = S.try_add_object_to_edit(ch); a = S.spawn_meta_human_actor(ch); log(name, ok, a)
    info = {str(d.selection.slot_name): d.selection.selected_item.to_asset_name_string() for d in ch.internal_collection.default_instance.get_slot_selection_data()}; sk = ch.get_editor_property("skin_settings") if hasattr(ch, "skin_settings") else None; info["skin"] = str(sk)[:600]
    json.dump(info, open(f"{OUT}/{name}.json", "w"), indent=1)
    for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
        n = c.get_name(); me = c.get_skinned_asset()
        if n not in ("Body", "Face"): continue
        if "nofbx" not in sys.argv and not os.path.exists(f"{OUT}/{name}_{n}.fbx"):
            T = unreal.AssetExportTask(); T.object = me; T.filename = f"{OUT}/{name}_{n}.fbx"; T.automated = True; T.prompt = False; T.replace_identical = True
            o = unreal.FbxExportOption(); o.level_of_detail = True; o.collision = False; o.export_morph_targets = False; T.options = o; T.exporter = unreal.SkeletalMeshExporterFBX(); unreal.Exporter.run_asset_export_task(T)
        M = c.get_materials()
        if n == "Body": bake(M[0], 1, 2048, BC, f"{name}_body_bc.png"); bake(M[0], 1, 2048, NR, f"{name}_body_n.exr")
        else: bake(M[0], 0, 2048, BC, f"{name}_face_bc.png"); bake(M[0], 0, 2048, NR, f"{name}_face_n.exr"); bake(M[3], 0, 512, BC, f"{name}_eye_bc.png")
    log("done", name); AS.destroy_actor(a); S.remove_object_to_edit(ch); unreal.SystemLibrary.collect_garbage()
log("FINISHED")
