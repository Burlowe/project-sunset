"""Pictures of the imported cars in Unreal. editor: Tools/ue.sh py Tools/art/cars/stage_cars.py build   game: see ue_shot.sh"""
import json, math, os, sys, time, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); V = unreal.Vector; EAL = unreal.EditorAssetLibrary if hasattr(unreal, "EditorAssetLibrary") else None; LV = "/Game/Sunset/Vehicles/_Stage"; IDS = ["meridian", "strix", "ridgeback", "police", "taxi", "pico", "hauler", "drover"]
CAMS = [("line", (16, 16, 2.0), (-1, 1.5, .8), 34), ("hero", (6.4, -4.4, 1.35), (0, 0, .65), 40), ("strix", (5.6, -4.0 + 5, 1.1), (0, 5, .5), 40), ("police", (-6.2, 15 - 4.8, 1.7), (0, 15, .75), 42), ("inside", (-.55, -.05, 1.18), (.7, -.10, .92), 80), ("open", (2.6, 20 - 5.2, 1.9), (-.1, 20, .75), 52), ("pick", (-6.4, 35 - 4.4, 2.1), (-.2, 35, .85), 44), ("ridge", (6.3, 10 - 4.3, 1.7), (0, 10, .95), 44)]
if "build" in sys.argv:
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem); MOV = unreal.ComponentMobility.MOVABLE
    if EAL.does_asset_exist(LV): EAL.delete_asset(LV)
    assert les.new_level(LV); sp = lambda cls, loc=(0, 0, 0), rot=(0, 0, 0): eas.spawn_actor_from_class(cls, V(*[c * 100 for c in loc]), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    s = sp(unreal.DirectionalLight, rot=(-11, 128, 0)).light_component; s.set_mobility(MOV); s.set_editor_property("atmosphere_sun_light", True); s.set_editor_property("intensity", 90000.0); sp(unreal.SkyAtmosphere); k = sp(unreal.SkyLight).light_component; k.set_mobility(MOV); k.set_editor_property("real_time_capture", True); p = sp(unreal.PostProcessVolume); p.set_editor_property("unbound", True); q = p.get_editor_property("settings")
    for a, b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=11.0, auto_exposure_max_brightness=11.0, bloom_intensity=.5).items(): q.set_editor_property("override_" + a, True); q.set_editor_property(a, b)
    p.set_editor_property("settings", q); f = sp(unreal.StaticMeshActor, (0, 0, -.5)); f.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube")); f.set_actor_scale3d(V(200, 200, 1)); 
    for i, id in enumerate(IDS):
        P = f"{ROOT}/Content/Data/vehicle_parts/{id}.json"
        if not os.path.exists(P): continue
        J = json.load(open(P)); y = i * 5.0

        def put(part, at=(0, 0, 0), rot=(0, 0, 0)):
            n = f"/Game/Sunset/Vehicles/{id}/SM_{id}_{part}"
            if EAL.does_asset_exist(n): a = sp(unreal.StaticMeshActor, (at[0], at[1] + y, at[2]), rot); a.static_mesh_component.set_static_mesh(unreal.load_asset(n)); a.static_mesh_component.set_mobility(MOV); a.set_editor_property("tags", [unreal.Name("CAR " + id)])
        [put(x) for x in ("Body", "Glass", "Interior")]; op = id in ("taxi", "drover"); [put(d["part"], d["hinge"], (0, d["open_deg"] if op and id == "taxi" else 0, 0)) for d in J["doors"]]; [put(h, p_, ((J[h.lower()]["open_deg"], 0, 0) if J[h.lower()]["rot"] == "pitch" else (0, J[h.lower()]["open_deg"], 0)) if op and (h == "Trunk" or id == "taxi") else (0, 0, 0)) for h, p_ in J["hinges"].items()]; put("SteeringWheel", J["steering_wheel"]["p"], (-J["steering_wheel"]["tilt"], 0, 0))
        for w in J["wheels"]: [put(x, w["p"], (0, 180 if w["p"][1] > 0 else 0, 0)) for x in ("Wheel", "Caliper")]
        d = J["seats"][0]["p"]
        if i in (1,):                       # a person for scale beside the sports car
            g = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
            if EAL.does_asset_exist(g): a = sp(unreal.SkeletalMeshActor, (.4, y - 2.0, 0), (0, 90, 0)); a.skeletal_mesh_component.set_skinned_asset_and_update(unreal.load_asset(g))
    for i, (n, a, b, fov) in enumerate(CAMS): A, B = V(*[c * 100 for c in a]), V(*[c * 100 for c in b]); c = eas.spawn_actor_from_class(unreal.CameraActor, A, unreal.MathLibrary.find_look_at_rotation(A, B)); c.set_editor_property("tags", [unreal.Name(f"CAM{i}")]); c.camera_component.set_editor_property("field_of_view", float(fov))
    les.save_current_level(); unreal.log("CARS stage built")
else:
    S = dict(p="wait", t=time.time(), i=0); cmd = lambda c: unreal.SystemLibrary.execute_console_command(S["w"], c); OUT = ROOT + "/SourceArt/Models/vehicles/_preview"

    def paint():
        """Clean cars in their own colours, as the vehicle code will show them."""
        for a in unreal.GameplayStatics.get_all_actors_of_class(S["w"], unreal.StaticMeshActor):
            t = next((str(x)[4:] for x in a.tags if str(x).startswith("CAR ")), None)
            if not t: continue
            J = json.load(open(f"{ROOT}/Content/Data/vehicle_parts/{t}.json")); c = a.static_mesh_component
            for i, n in enumerate(c.get_material_slot_names()):
                d = c.create_dynamic_material_instance(i)
                if not d: continue
                d.set_scalar_parameter_value("Dirt", .04 if "Rubber" in str(n) or "Rim" in str(n) else 0.0)
                if str(n) in ("Car_Paint", "Car_Paint2"): k = J["paint" if str(n) == "Car_Paint" else "paint2"] if str(n) == "Car_Paint" or "paint2" in J else None; k and (d.set_vector_parameter_value("PaintColor", unreal.LinearColor(*k, 1)), d.set_vector_parameter_value("Color2", unreal.LinearColor(*[x * .3 for x in k], 1)))
                if str(n).startswith("Car_Light"): d.set_scalar_parameter_value("Head", 1.0)

    def tick(dt):
        n = time.time()
        try:
            if S["p"] == "wait" and n - S["t"] > 4:
                S["w"] = unreal.find_object(None, LV + "._Stage"); pc = unreal.GameplayStatics.get_player_controller(S["w"], 0) if S["w"] else None
                if pc: S["pc"] = pc; S["c"] = {str(a.tags[0]): a for a in unreal.GameplayStatics.get_all_actors_of_class(S["w"], unreal.CameraActor) if len(a.tags)}; q = pc.get_controlled_pawn(); q and q.set_actor_hidden_in_game(True); [cmd(x) for x in ("DisableAllScreenMessages", "ShowHUD")]; paint(); pc.set_view_target_with_blend(S["c"]["CAM0"]); S.update(p="warm", t=n)
                elif n - S["t"] > 200: unreal.SystemLibrary.execute_console_command(None, "quit")
            elif S["p"] == "warm" and n - S["t"] > (45 if S["i"] == 0 else 6): cmd(f'HighResShot 1600x900 filename="{OUT}/ue_{CAMS[S["i"]][0]}.png"'); S.update(p="shot", t=n)
            elif S["p"] == "shot" and n - S["t"] > 2:
                S["i"] += 1
                if S["i"] >= len(CAMS): S["p"] = "end"; cmd("quit"); return
                S["pc"].set_view_target_with_blend(S["c"][f"CAM{S['i']}"]); S.update(p="warm", t=n)
        except Exception as e: unreal.log_error(f"CARS stage {e}"); S["p"] = "end"; unreal.SystemLibrary.execute_console_command(None, "quit")
    unreal.register_slate_post_tick_callback(tick)
