"""Unreal editor Python with rendering: pictures of the finished people as Unreal shows them.   uerun.sh pygpu shoot_ue.py [-import id,id|all] [-masters] [-sheet name=id,id,..;name2=..] [-anim id,id] [-face id,id]
-sheet: line-ups (front and back, idle), -anim: eight poses of running, walking, sitting, punching and so on, -face: portraits. Pictures: SourceArt/Characters/_preview/."""
import json, os, sys, time, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); OUT = ROOT + "/SourceArt/Characters/_preview"; os.makedirs(OUT, exist_ok=True); arg = {}; k = None
for a in sys.argv[1:]:
    if a.startswith("-"): k = a[1:]; arg[k] = ""
    else: arg[k] = a
late = ROOT + "/SourceArt/Characters/_raw/shoot.json"                # wishes that came after the job was queued (used once)
if os.path.exists(late): arg.update(json.load(open(late))); os.remove(late)
os.environ["PEOPLE_ONCE"] = "1"                                         # photos never wait for files that a running game holds
if "import" in arg or "masters" in arg:
    sys.argv = ["import_ue.py"] + ([arg["import"]] if arg.get("import") else ["-nomesh"]) + (["-masters"] if "masters" in arg else []); exec(compile(open(ROOT + "/Tools/art/people/import_ue.py", encoding="utf-8").read(), "import_ue.py", "exec"), {"__file__": ROOT + "/Tools/art/people/import_ue.py", "__name__": "__main__"})
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V, Ro = unreal.Vector, unreal.Rotator; RL = unreal.RenderingLibrary; D = "/Game/Sunset/Characters"; EA = "/Game/Characters/Mannequins/Anims"; log = lambda *a: unreal.log("PEOPLE " + " ".join(map(str, a)))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([D, "/Game/Characters/Mannequins"], True)
les.new_level(f"/Temp/PeopleShoot_{int(time.time())}"); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); run = lambda c: unreal.SystemLibrary.execute_console_command(w, c)
for c in ("r.SkeletalMeshLODBias -10", "r.Streaming.FramesForFullUpdate 1", "r.Streaming.FullyLoadUsedTextures 1", "r.TextureStreaming 0", "r.HairStrands.Enable 0"): run(c)
sp = lambda c, p, r=None: eas.spawn_actor_from_class(c, p, r or Ro(0, 0, 0))
sun = sp(unreal.DirectionalLight, V(0, 0, 900), Ro(roll=0, pitch=-30, yaw=38)); L = sun.light_component; L.set_editor_property("intensity", 7.0); L.set_editor_property("use_temperature", True); L.set_editor_property("temperature", 4700.0); L.set_editor_property("light_source_angle", 1.2); L.set_editor_property("atmosphere_sun_light", True)
rim = sp(unreal.DirectionalLight, V(0, 0, 900), Ro(roll=0, pitch=-22, yaw=-140)).light_component; rim.set_editor_property("intensity", 2.2); rim.set_editor_property("cast_shadows", False); rim.set_editor_property("atmosphere_sun_light", False); rim.set_editor_property("light_color", unreal.Color(r=255, g=214, b=170))
for y_, p_, k_, c_ in ((38, -75, 1.1, (190, 215, 255)), (-60, -12, .65, (200, 220, 255)), (120, -12, .65, (200, 220, 255)), (20, 35, .45, (255, 226, 190))):          # stands in for the light of the sky and the sand, which a scene capture in a commandlet does not get
    q_ = sp(unreal.DirectionalLight, V(0, 0, 900), Ro(roll=0, pitch=p_, yaw=y_)).light_component; q_.set_editor_property("intensity", k_); q_.set_editor_property("cast_shadows", False); q_.set_editor_property("atmosphere_sun_light", False); q_.set_editor_property("specular_scale", .25); q_.set_editor_property("light_color", unreal.Color(r=c_[0], g=c_[1], b=c_[2]))
sp(unreal.SkyAtmosphere, V(0, 0, 0)); sk = sp(unreal.SkyLight, V(0, 0, 300)).light_component; sk.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); sk.set_editor_property("cubemap", unreal.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap")); sk.set_editor_property("intensity", 1.1); sk.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); sk.recapture_sky()
g = sp(unreal.StaticMeshActor, V(0, 0, 0)); g.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane")); g.set_actor_scale3d(V(200, 200, 1))
for p in ("/Game/Sunset/Materials/MI_Sidewalk", "/Game/Sunset/Materials/M_Sidewalk", "/Engine/EngineMaterials/WorldGridMaterial"):
    if unreal.EditorAssetLibrary.does_asset_exist(p): g.static_mesh_component.set_material(0, unreal.load_asset(p)); break
cp_, EVS = None, [float(x) for x in str(arg.get("ev", "-0.9,0.2,1.3")).split(",")]                # manual exposure, several steps for every picture
cap = sp(unreal.SceneCapture2D, V(0, 0, 0)); cc = cap.capture_component2d; cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR); cc.set_editor_property("capture_every_frame", False); cc.set_editor_property("always_persist_rendering_state", True)
try:
    F_ = []
    for n_, on in (("TemporalAA", True), ("AntiAliasing", True), ("MotionBlur", False), ("EyeAdaptation", True), ("Bloom", False), ("LensFlares", False), ("SubsurfaceScattering", True)): q = unreal.EngineShowFlagsSetting(); q.set_editor_property("show_flag_name", n_); q.set_editor_property("enabled", on); F_.append(q)
    cc.set_editor_property("show_flag_settings", F_)
except Exception as e: log("ERROR flags", e)


def expose(ev):
    s = cc.get_editor_property("post_process_settings")
    for a, b in (("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("override_auto_exposure_bias", True), ("auto_exposure_bias", ev), ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False)): s.set_editor_property(a, b)
    cc.set_editor_property("post_process_settings", s); cc.set_editor_property("post_process_blend_weight", 1.0)


RT = {}; cast_ = []; first = [True]


def safe(f):
    def g(*a, **k):
        try: return f(*a, **k)
        except Exception as e: log('ERROR', f.__name__, a[:2], type(e).__name__, str(e)[:300])
    return g


def clear(): [eas.destroy_actor(a) for a in cast_]; cast_.clear()


@safe
def put(i, anim, t, x, yaw):
    me = unreal.load_asset(f"{D}/{i}/SKM_{i}")
    if not me: log("missing", i); return None
    a = sp(unreal.SkeletalMeshActor, V(0, x, 0), Ro(roll=0, pitch=0, yaw=yaw)); m = a.skeletal_mesh_component; m.set_skeletal_mesh_asset(me); m.set_forced_lod(int(arg.get("lod", 0)) + 1); q = unreal.load_asset(anim)
    if q: m.override_animation_data(q, False, False, q.get_play_length() * t, 1.0)
    cast_.append(a); return m


@safe
def shot(name, pos, at, fov, W, H):
    if (W, H) not in RT: RT[W, H] = RL.create_render_target2d(w, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cc.set_editor_property("texture_target", RT[W, H]); cc.set_editor_property("fov_angle", fov); cap.set_actor_location_and_rotation(pos, unreal.MathLibrary.find_look_at_rotation(pos, at), False, False); unreal.AutomationLibrary.finish_loading_before_screenshot()
    for k_, ev in enumerate(EVS):
        expose(ev)
        for _ in range(48 if first[0] else 24 if k_ == 0 else 8): cc.capture_scene()
        first[0] = False; RL.export_render_target(w, RT[W, H], OUT, f"{name}_e{k_}.png")
    log("shot", name)


@safe
def buffers(name, W, H):
    """Base colour and world normal of the last picture, to check textures and normals."""
    for n_, src in (("base", unreal.SceneCaptureSource.SCS_BASE_COLOR),):
        cc.set_editor_property("capture_source", src); [cc.capture_scene() for _ in range(2)]; RL.export_render_target(w, RT[W, H], OUT, f"{name}_{n_}.png")
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)


IDLE = (f"{D}/Anims/A_Idle_Look", f"{EA}/Unarmed/MM_Idle"); idle = lambda n: IDLE[0] if unreal.EditorAssetLibrary.does_asset_exist(IDLE[0]) and n % 2 else IDLE[1]
for part in filter(None, arg.get("sheet", "").split(";")):
    name, ids = part.split("="); ids = ids.split(","); n = len(ids); gap = 88; W = min(2600, 330 * n + 200)
    for side, yaw in (("front", 90), ("back", -90)):
        clear(); [put(i, idle(k), (k * .37) % 1, (k - (n - 1) / 2) * gap * (1 if yaw > 0 else -1), yaw + ((k * 37) % 21 - 10)) for k, i in enumerate(ids)]; d = 620 + 0 * n; hw = (n * gap + 60) / 2; shot(f"{name}_{side}", V(-900, 0, 125), V(0, 0, 93), 2 * unreal.MathLibrary.deg_atan(hw / 900), W, int(W * 210 / (hw * 2)))
A = [(f"{EA}/Unarmed/Jog/MF_Unarmed_Jog_Fwd", .1), (f"{EA}/Unarmed/Jog/MF_Unarmed_Jog_Fwd", .6), (f"{D}/Anims/A_Sprint_Fwd", .3), (f"{EA}/Unarmed/Walk/MF_Unarmed_Walk_Fwd", .25), (f"{EA}/Unarmed/Attack/MM_Attack_01", .35), (f"{EA}/Unarmed/Attack/MM_Attack_03", .4), (f"{D}/Anims/A_Sit_Drive", .1), (f"{D}/Anims/A_Sit_Bench", .3), (f"{D}/Anims/A_Crouch_Idle", .2), (f"{D}/Anims/A_HandsUp", .3)]
for i in filter(None, arg.get("anim", "").split(",")):
    for tag, yaw in (("a", 40), ("b", -140)):
        clear(); n = len(A); [put(i, a, t, (k - (n - 1) / 2) * 135, yaw) for k, (a, t) in enumerate(A)]; hw = n * 135 / 2; shot(f"anim_{i}_{tag}", V(-1500, 0, 150), V(0, 0, 90), 2 * unreal.MathLibrary.deg_atan(hw / 1500), 2600, int(2600 * 215 / (hw * 2)))
for i in filter(None, arg.get("face", "").split(",")):
    clear(); m = put(i, IDLE[1], .2, 0, 90)
    if not m: continue
    for tag, y in (("a", 90), ("b", 48), ("c", -70)):
        cast_[0].set_actor_rotation(Ro(roll=0, pitch=0, yaw=y), False); h = m.get_socket_location("head"); shot(f"face_{i}_{tag}", V(-105, 0, h.z + 8), V(0, 0, h.z + 3 if tag != "c" else h.z - 2), 26, 900, 1000)
        if tag == "b" and i == "Teo": buffers(f"face_{i}_{tag}", 900, 1000)
    hb = f"{D}/Materials/M_Person_HairB"                                 # the other hair material, for comparison
    if unreal.EditorAssetLibrary.does_asset_exist(hb) and "hairb" in arg:
        mi = m.get_material(2)
        if mi:
            d = m.create_dynamic_material_instance(2, unreal.load_asset(hb)); ML_ = unreal.MaterialEditingLibrary; d.set_texture_parameter_value("Atlas", ML_.get_material_instance_texture_parameter_value(mi, "Atlas"))
            for n_ in ("RootColor", "TipColor"): d.set_vector_parameter_value(n_, ML_.get_material_instance_vector_parameter_value(mi, n_))
            cast_[0].set_actor_rotation(Ro(roll=0, pitch=0, yaw=48), False); h = m.get_socket_location("head"); shot(f"face_{i}_hairB", V(-105, 0, h.z + 8), V(0, 0, h.z + 3), 26, 900, 1000)
log("FINISHED")
