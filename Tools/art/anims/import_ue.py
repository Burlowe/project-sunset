"""Unreal editor Python: turns SourceArt/Animations/clips/*.anim.gz into AnimSequences /Game/Sunset/Characters/Anims/A_<Name> and checks each one by reading its compressed pose back.
Run: Tools/ue.sh py Tools/art/anims/import_ue.py [Name ...]"""
import array, glob, gzip, json, math, os, sys, traceback, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); D = "/Game/Sunset/Characters/Anims"; EAL = unreal.EditorAssetLibrary; L = unreal.AnimationLibrary; APE = unreal.AnimPoseExtensions
sk = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin"); mesh = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"); quinn = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")
unreal.log(f"ANIMS markers of the Epic jog: {[str(x) for x in L.get_unique_marker_names(unreal.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd'))]}")


def one(path):
    with gzip.open(path) as f: n = int.from_bytes(f.read(4), "little"); h = json.loads(f.read(n)); a = array.array("f"); a.frombytes(f.read())
    name, F, B = h["name"], h["frames"] + 1, h["bones"]; p = f"{D}/{name}"; seq = unreal.load_asset(p) if EAL.does_asset_exist(p) else None
    if seq is None: fac = unreal.AnimSequenceFactory(); fac.set_editor_property("target_skeleton", sk); fac.set_editor_property("preview_skeletal_mesh", mesh); seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.AnimSequence, fac)
    c = seq.controller; c.open_bracket("clip", False); c.remove_all_bone_tracks(False); [c.remove_all_curves_of_type(k, False) for k in (unreal.RawCurveTrackTypes.RCT_FLOAT,)]; c.set_frame_rate(unreal.FrameRate(h["fps"], 1), False); c.set_number_of_frames(unreal.FrameNumber(F - 1), False); NB = len(B)
    for b, bone in enumerate(B):
        P, Q = [], []
        for f in range(F): o = (f * NB + b) * 7; P.append(unreal.Vector(a[o], a[o + 1], a[o + 2])); Q.append(unreal.Quat(a[o + 3], a[o + 4], a[o + 5], a[o + 6]))
        c.add_bone_curve(bone, False); c.set_bone_track_keys(bone, P, Q, [unreal.Vector(1, 1, 1)] * F, False)
    c.close_bracket(False)
    for cn, v in h.get("curves", {}).items(): L.add_curve(seq, cn, unreal.RawCurveTrackTypes.RCT_FLOAT, False); L.add_float_curve_keys(seq, cn, [i / h["fps"] for i in range(F)], [float(x) for x in v])
    L.remove_all_animation_sync_markers(seq)
    for m, t in h.get("markers", []): L.add_animation_sync_marker(seq, m, t, L.get_animation_notify_track_names(seq)[0])
    seq.set_editor_property("loop", bool(h["loop"])); seq.set_editor_property("enable_root_motion", bool(h["root_motion"])); seq.set_editor_property("root_motion_root_lock", unreal.RootMotionRootLock.REF_POSE); EAL.save_loaded_asset(seq, False)
    # read back: world position of hands, feet, head from the compressed data against our own forward kinematics
    opt = unreal.AnimPoseEvaluationOptions(); opt.set_editor_property("evaluation_type", unreal.AnimDataEvalType.COMPRESSED); opt.set_editor_property("optional_skeletal_mesh", mesh); worst = 0; f = F // 2; pose = APE.get_anim_pose_at_time(seq, f / h["fps"], opt)
    for bone in ("hand_l", "hand_r", "foot_l", "foot_r", "head"):
        t = APE.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD); par = {bn: str(PARENT[bn]) for bn in B if bn in PARENT}; chain = []; x = bone
        while x in B: chain.append(x); x = par.get(x, "")
        T = None
        for bn in reversed(chain): o = (f * NB + B.index(bn)) * 7; loc = unreal.Transform(location=[a[o], a[o + 1], a[o + 2]]); loc.rotation = unreal.Quat(a[o + 3], a[o + 4], a[o + 5], a[o + 6]); T = loc if T is None else loc.multiply(T)
        worst = max(worst, (T.translation - t.translation).length())
    unreal.log(f"ANIMS {name} {seq.get_play_length():.3f}s frames {L.get_num_frames(seq)} loop {seq.get_editor_property('loop')} rootmotion {seq.get_editor_property('enable_root_motion')} curves {list(h.get('curves', {}))} error {worst:.3f} cm")


dm = unreal.new_object(unreal.DynamicMesh); unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()); bi = dm.get_all_bones_info(); bi = next(x for x in (bi if isinstance(bi, tuple) else (bi,)) if hasattr(x, "__len__") and not isinstance(x, unreal.DynamicMesh))
NM = {b.index: str(b.name) for b in bi}; PARENT = {str(b.name): NM.get(b.parent_index, "") for b in bi}
unreal.log(f"ANIMS controller {[x for x in dir(unreal.AnimationDataController) if x[0] != '_']}")
want = [x for x in sys.argv[1:] if not x.startswith("-")]
for g in sorted(glob.glob(ROOT + "/SourceArt/Animations/clips/A_*.anim.gz")):
    if want and os.path.basename(g)[2:-8] not in want: continue
    try: one(g)
    except Exception: unreal.log_error("ANIMS failed " + g + traceback.format_exc())
unreal.log("ANIMS import done")
