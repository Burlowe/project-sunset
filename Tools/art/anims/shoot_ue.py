"""Unreal editor Python with rendering: contact sheets of the imported clips on Manny (or Quinn) as Unreal shows them. Run: Tools/ue.sh pygpu Tools/art/anims/shoot_ue.py [-import] [Name ...]   (-import: runs import_ue.py for the same names first)     pictures: SourceArt/Animations/_preview/ue/A_<Name>_<angle>.png"""
import os, sys, time, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); OUT = ROOT + "/SourceArt/Animations/_preview/ue"; os.makedirs(OUT, exist_ok=True); D = "/Game/Sunset/Characters/Anims"
if "-import" in sys.argv: exec(compile(open(ROOT + "/Tools/art/anims/import_ue.py", encoding="utf-8").read(), ROOT + "/Tools/art/anims/import_ue.py", "exec"), {"__file__": ROOT + "/Tools/art/anims/import_ue.py", "__name__": "imp"})
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector; RL = unreal.RenderingLibrary
les.new_level(f"/Temp/AnimShoot_{int(time.time())}"); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 500), unreal.Rotator(roll=0, pitch=-42, yaw=40)); sun.light_component.set_editor_property("intensity", 5.0); fi = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 500), unreal.Rotator(roll=0, pitch=-15, yaw=-50)); fi.light_component.set_editor_property("intensity", 2.0); fi.light_component.set_editor_property("cast_shadows", False); eas.spawn_actor_from_class(unreal.SkyAtmosphere, V()); sk = eas.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 300)); sk.light_component.set_editor_property("real_time_capture", True)
fl = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(0, 0, 0)); fl.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane")); fl.set_actor_scale3d(V(80, 80, 1)); fl.static_mesh_component.set_material(0, unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial"))
N, GAP, W, H = 8, 230, 1840, 300; rt = RL.create_render_target2d(w, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB); cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, V()); cc = cap.capture_component2d; cc.set_editor_property("texture_target", rt); cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR); cc.set_editor_property("capture_every_frame", False); cc.set_editor_property("fov_angle", 22.0)
people = []
want = [x for x in sys.argv[1:] if not x.startswith("-")] or [p.split("/")[-1].split(".")[0][2:] for p in unreal.EditorAssetLibrary.list_assets(D)]
for k, n in enumerate(want):
    seq = unreal.load_asset(f"{D}/A_{n}"); mesh = unreal.load_asset("/Game/Characters/Mannequins/Meshes/" + ("SKM_Quinn_Simple" if n in ("Walk_Woman", "Dance_02") else "SKM_Manny_Simple"))
    for ang, yaw in (("side", 0.), ("front", 62.)):
        [eas.destroy_actor(a) for a in people]; people = []; L = seq.get_play_length()          # new people for every picture: a used component keeps its old clip
        for i in range(N):
            a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, V(0, i * GAP, 0), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); m = a.skeletal_mesh_component; m.set_skeletal_mesh_asset(mesh); m.override_animation_data(seq, False, False, L * i / (N if seq.get_editor_property("loop") else N - 1), 1.); people.append(a)
        c = (N - 1) * GAP / 2; d = 4800.; cap.set_actor_location_and_rotation(V(-d, c, 420), unreal.Rotator(roll=0, pitch=-3.9, yaw=0), False, False)
        for _ in range(3 if k or ang == "front" else 12): cc.capture_scene()
        RL.export_render_target(w, rt, OUT, f"A_{n}_{ang}.png")
    h = people[3].skeletal_mesh_component.get_socket_location("hand_l"); unreal.log(f"ANIMS shot {n} hand of the fourth figure {h.x:.0f} {h.y - 3 * GAP:.0f} {h.z:.0f}")
