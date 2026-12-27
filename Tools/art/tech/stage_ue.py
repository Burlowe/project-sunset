"""Runs inside the game: builds the scenes of stage.py and takes the pictures. With "mesh": imports the test meshes (editor)."""
import json, math, os, sys, time, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); V, GS, SYS, ML = unreal.Vector, unreal.GameplayStatics, unreal.SystemLibrary, unreal.MaterialLibrary
# hour, sun height, sun side, exposure, night, lamps, wetness, rain. The side is seen from the front (+X) of the scene
H = dict(day=(12, 48, 40, 14.8, 0, 0, 0, 0), golden=(18.4, 9, 35, 13.0, 0, 0, 0, 0), dusk=(19.7, -1.5, 30, 8.0, .45, 1, 0, 0), night=(21.5, -30, 30, 2.1, 1, 1, 0, 0), wet=(19.0, 5, 35, 12.0, .1, 1, 1, 0), wetnight=(21.5, -30, 30, 2.1, 1, 1, 1, .6), late=(2.0, -30, 30, 1.8, 1, 1, 0, 0))

# other teams run copies of this file with these three names replaced; stage.py gives every run its own id instead
JS = ROOT + "/Saved/tech/stage.json"; LV = "/Game/Sunset/TechTest/Stage"; MAP = "/Game/Sunset/TechTest/Stage.Stage"; cl = SYS.get_command_line(); ID = next((a[3:] for a in sys.argv if a.startswith("id=")), "") or (cl.split("-SunsetStage=")[1].split()[0].strip('"') if "-SunsetStage=" in cl else "")
if ID: JS, LV, MAP = f"{ROOT}/Saved/tech/stage_{ID}.json", f"/Game/Sunset/TechTest/Stage_{ID}", f"/Game/Sunset/TechTest/Stage_{ID}.Stage_{ID}"

if "mesh" in sys.argv:
    for f in json.load(open(ROOT + "/Saved/tech/stage_mesh.json")):
        s = unreal.InterchangePipelineStackOverride(); p = unreal.InterchangeGenericAssetsPipeline(); c = p.get_editor_property("common_meshes_properties"); c.set_editor_property("recompute_normals", False); c.set_editor_property("use_full_precision_u_vs", True); p.get_editor_property("material_pipeline").set_editor_property("import_materials", False); p.set_editor_property("use_source_name_for_asset", True); s.add_pipeline(p)
        t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name, t.options = f, "/Game/Sunset/TechTest", os.path.basename(f)[:-4], s; t.automated = t.replace_existing = t.save = True; unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
elif "build" in sys.argv:                                              # editor: all scenes in one level, 400 m apart
    J = json.load(open(JS)); les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem); L = LV; EAL = unreal.EditorAssetLibrary; MOV = unreal.ComponentMobility.MOVABLE
    if EAL.does_asset_exist(L): EAL.delete_asset(L)
    assert les.new_level(L); hexc = lambda h: unreal.LinearColor(*[(lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1)

    def spawn(cls, loc=(0, 0, 0), rot=(0, 0), tag=None): a = eas.spawn_actor_from_class(cls, V(*[c * 100 for c in loc]), unreal.Rotator(roll=0, pitch=rot[0], yaw=rot[1])); tag and a.set_editor_property("tags", [unreal.Name(t) for t in ([tag] if isinstance(tag, str) else tag)]); return a
    s = spawn(unreal.DirectionalLight, tag="SUN").light_component; s.set_mobility(MOV); s.set_editor_property("atmosphere_sun_light", True); s.set_editor_property("intensity", 110000.0); m = spawn(unreal.DirectionalLight, rot=(-38, 150), tag="MOON").light_component; m.set_mobility(MOV); m.set_editor_property("atmosphere_sun_light", False); m.set_editor_property("intensity", 0.0); m.set_editor_property("light_color", unreal.Color(150, 190, 255, 255)); m.set_editor_property("forward_shading_priority", 0)
    spawn(unreal.SkyAtmosphere); k = spawn(unreal.SkyLight, tag="SKY").light_component; k.set_mobility(MOV); k.set_editor_property("real_time_capture", True); f = spawn(unreal.ExponentialHeightFog); f.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", .006); p = spawn(unreal.PostProcessVolume, tag="PP"); p.set_editor_property("unbound", True)
    names = []
    for i, x in enumerate(J["shots"]):
        if x["scene"] not in names:
            names.append(x["scene"]); oy = (len(names) - 1) * 400
            for o in x["objs"]:
                if "light" in o:
                    l = o["light"]; d = l["dir"]; a = spawn(unreal.SpotLight if l["kind"] == "spot" else unreal.PointLight, (l["p"][0], oy + o["y"] - l["p"][1], l["p"][2] + .02), tag="LAMP" if l.get("night", True) else "LAMP_ON"); c = a.get_component_by_class(unreal.LocalLightComponent); c.set_mobility(MOV); c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); c.set_editor_property("intensity", float(l["lumens"])); c.set_light_color(hexc(l["color"])); c.set_editor_property("attenuation_radius", l["radius"] * 100.0); c.set_editor_property("cast_shadows", False)
                    if l["kind"] == "spot": c.set_editor_property("outer_cone_angle", float(l["cone"])); a.set_actor_rotation(unreal.MathLibrary.conv_vector_to_rotator(V(d[0], -d[1], d[2])), True)
                    continue
                if "decal" in o:                                                    # the box looks along +X: down onto the ground, or at a wall whose front looks to -Y
                    a = eas.spawn_actor_from_class(unreal.DecalActor, V(o["p"][0] * 100, (oy + o["p"][1]) * 100, o["p"][2] * 100), unreal.Rotator(roll=90 if o.get("wall") else o.get("yaw", 0), pitch=0 if o.get("wall") else -90, yaw=90 if o.get("wall") else 0)); a.decal.set_editor_property("decal_size", V(20, o["size"][1] * 50, o["size"][0] * 50)); a.set_decal_material(unreal.load_asset("/Game/Sunset/Materials/MI/" + o["decal"])) if hasattr(a, "set_decal_material") else a.decal.set_decal_material(unreal.load_asset("/Game/Sunset/Materials/MI/" + o["decal"])); continue
                m = unreal.load_asset(o["mesh"]) if EAL.does_asset_exist(o["mesh"]) else None
                if not m: ("__glass" in o["mesh"]) or unreal.log_warning("TECH no mesh " + o["mesh"]); continue
                a = spawn(unreal.StaticMeshActor, (o["p"][0], oy + o["p"][1], o["p"][2]), (o.get("pitch", 0), o["yaw"])); a.set_actor_scale3d(V(*o.get("sc", o["s"]))); c = a.static_mesh_component; c.set_static_mesh(m)
                if o["mat"]:
                    q = "/Game/Sunset/Materials/MI/" + o["mat"]
                    if EAL.does_asset_exist(q): c.set_material(0, unreal.load_asset(q))
                    else: unreal.log_warning("TECH no material " + o["mat"])
                    if o.get("par") or o.get("col"): c.set_mobility(MOV); a.set_editor_property("tags", [unreal.Name("PAR " + json.dumps(dict(par=o.get("par", {}), col=o.get("col"))))])
                if o.get("text"): t = spawn(unreal.TextRenderActor, (o["p"][0] + .62, oy + o["p"][1], .03), (55, 0)); r = t.text_render; r.set_editor_property("text", unreal.Text(o["text"])); r.set_editor_property("world_size", 11.0); r.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER); r.set_editor_property("text_render_color", unreal.Color(0, 0, 0, 255))
        oy = names.index(x["scene"]) * 400; a, b = V(x["p"][0] * 100, (x["p"][1] + oy) * 100, x["p"][2] * 100), V(x["t"][0] * 100, (x["t"][1] + oy) * 100, x["t"][2] * 100); c = eas.spawn_actor_from_class(unreal.CameraActor, a, unreal.MathLibrary.find_look_at_rotation(a, b)); c.set_editor_property("tags", [unreal.Name(f"CAM{i}")]); c.camera_component.set_editor_property("field_of_view", float(x["fov"])); c.camera_component.set_editor_property("constrain_aspect_ratio", False)
    les.save_current_level(); unreal.log(f"TECH stage built: {names}")
else:
    J = json.load(open(JS)); S = dict(i=-1, t=time.time(), phase="wait", w=None); cmd = lambda c: SYS.execute_console_command(S["w"], c)
    hexc = lambda h, k=1: unreal.LinearColor(*[k * (lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1)
    tagged = lambda cls, t: [a for a in GS.get_all_actors_of_class(S["w"], cls) if any(str(x).startswith(t) for x in a.tags)]

    def begin():
        S["w"] = unreal.find_object(None, MAP); pc = GS.get_player_controller(S["w"], 0) if S["w"] else None
        if not pc: return False
        S["pc"] = pc; S["cams"] = {str(a.tags[0]): a for a in tagged(unreal.CameraActor, "CAM")}; S["sun"] = tagged(unreal.DirectionalLight, "SUN")[0]; S["moon"] = tagged(unreal.DirectionalLight, "MOON")[0]; S["sky"] = tagged(unreal.SkyLight, "SKY")[0]; S["pp"] = tagged(unreal.PostProcessVolume, "PP")[0]; S["lamps"] = [a.get_component_by_class(unreal.LocalLightComponent) for a in GS.get_all_actors_of_class(S["w"], unreal.Light) if any(str(x) == "LAMP" for x in a.tags)]
        for a in GS.get_all_actors_of_class(S["w"], unreal.StaticMeshActor):
            for t in a.tags:
                if str(t).startswith("PAR "): x = json.loads(str(t)[4:]); d = a.static_mesh_component.create_dynamic_material_instance(0); [d.set_scalar_parameter_value(k, v) for k, v in x["par"].items()]; x["col"] and (d.set_vector_parameter_value("PaintColor", hexc(x["col"])), d.set_vector_parameter_value("Color2", hexc(x["col"], .25)))
        q = pc.get_controlled_pawn(); q and q.set_actor_hidden_in_game(True); [cmd(c) for c in ["DisableAllScreenMessages", "ShowHUD", "r.VSync 0", "t.MaxFPS 60", "r.Streaming.PoolSize 5000", "r.Streaming.FullyLoadUsedTextures 1"] + J.get("cmds", [])]; return True

    def light(h):
        hr, el, side, ev, night, lamps, wet, rain = H[h]; sun = S["sun"].light_component; S["sun"].set_actor_rotation(unreal.Rotator(roll=0, pitch=-max(el, -60), yaw=180 + side), True); sun.set_intensity(110000 if el > -4 else .001); S["moon"].light_component.set_intensity(.3 if el < -4 else 0); S["sky"].light_component.set_intensity(1.0 if el > -4 else 1.5); p = S["pp"].get_editor_property("settings")
        for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=ev, auto_exposure_max_brightness=ev, auto_exposure_bias=0.0, auto_exposure_speed_up=20.0, auto_exposure_speed_down=20.0, bloom_method=unreal.BloomMethod.BM_SOG, bloom_intensity=.5).items(): p.set_editor_property("override_" + k, True); p.set_editor_property(k, v)
        S["pp"].set_editor_property("settings", p); c = unreal.load_asset("/Game/Sunset/World/MPC_World"); [ML.set_scalar_parameter_value(S["w"], c, k, v) for k, v in dict(Hour=hr, Night=night, LampsOn=lamps, Wetness=wet, Rain=rain, WindStrength=.35).items()]; [l.set_visibility(bool(lamps)) for l in S["lamps"]]

    def place(i): light(J["shots"][i]["hour"]); S["pc"].set_view_target_with_blend(S["cams"][f"CAM{i}"])

    def tick(dt):
        n = time.time(); L = J["shots"]
        try:
            if S["phase"] == "wait":
                if n - S["t"] > 3 and begin(): S.update(phase="warm", t=n, i=0); place(0); unreal.log("TECH stage runs")
                elif n - S["t"] > 200: SYS.execute_console_command(None, "quit")
            elif S["phase"] == "warm":
                k = min(int((n - S["t"]) / J["warm"] * len(L)), len(L) - 1)
                if k != S["i"]: S["i"] = k; place(k)
                if n - S["t"] > J["warm"]: S.update(phase="go", i=0, t=n); place(0)
            elif S["phase"] == "go" and n - S["t"] > J.get("settle", 5): cmd(f'HighResShot {J["w"]}x{J["h"]} filename="{J["out"]}/{L[S["i"]]["file"]}.png"'); S.update(phase="shot", t=n)
            elif S["phase"] == "shot" and n - S["t"] > 1.5:
                unreal.log("TECH shot " + L[S["i"]]["file"]); S["i"] += 1
                if S["i"] >= len(L): S["phase"] = "end"; cmd("quit"); return
                place(S["i"]); S.update(phase="go", t=n)
        except Exception as e:
            import traceback; unreal.log_error("TECH stage: " + " | ".join(traceback.format_exc().splitlines()[-5:])); S["phase"] = "end"; SYS.execute_console_command(S["w"], "quit")
    unreal.register_slate_post_tick_callback(tick)
