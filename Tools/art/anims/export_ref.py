"""Unreal editor Python: writes the mannequin skeleton, two meshes with skin weights and Epic's reference animations to SourceArt/Animations/ref as JSON.
Run: Tools/ue.sh py Tools/art/anims/export_ref.py      then: $PY Tools/art/anims/ref2npz.py"""
import json, os, traceback, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = ROOT + "/SourceArt/Animations/ref"; os.makedirs(OUT, exist_ok=True); M = "/Game/Characters/Mannequins"
R = lambda v: [round(x, 6) for x in v]
APE = unreal.AnimPoseExtensions; LOCAL = unreal.AnimPoseSpaces.LOCAL


def tr(t): q, p, s = t.rotation, t.translation, t.scale3d; return R([p.x, p.y, p.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z])


def skeleton():
    sk = unreal.load_asset(M + "/Meshes/SK_Mannequin"); pose = APE.get_reference_pose(sk); names = [str(n) for n in APE.get_bone_names(pose)]; out = {"names": names, "ref": [tr(APE.get_bone_pose(pose, n, LOCAL)) for n in names]}
    json.dump(out, open(OUT + "/skeleton.json", "w")); unreal.log(f"ANIMS skeleton {len(names)}"); return names


def mesh(name):
    sm = unreal.load_asset(f"{M}/Meshes/{name}"); dm = unreal.new_object(unreal.DynamicMesh); lod = unreal.GeometryScriptMeshReadLOD()
    r = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(sm, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), lod); unreal.log(f"ANIMS copy {name} {r}")
    n = dm.get_num_vertex_i_ds() if hasattr(dm, "get_num_vertex_i_ds") else dm.get_num_vertex_ids(); V, W = [], []
    for i in range(n):
        p = dm.get_vertex_position(i); p = p[0] if isinstance(p, tuple) else p; V.append(R([p.x, p.y, p.z])); w = dm.get_vertex_bone_weights(i); w = next(x for x in (w if isinstance(w, tuple) else (w,)) if hasattr(x, "__len__")); W.append([[b.bone_index, round(b.weight, 4)] for b in w])
    T = []
    nt = dm.get_num_triangle_i_ds() if hasattr(dm, "get_num_triangle_i_ds") else dm.get_num_triangle_ids()
    for i in range(nt):
        t = dm.get_triangle_indices(i); t = t[0] if isinstance(t, tuple) else t; T.append([t.x, t.y, t.z])
    bi = dm.get_all_bones_info(); bi = next(x for x in (bi if isinstance(bi, tuple) else (bi,)) if hasattr(x, "__len__") and not isinstance(x, unreal.DynamicMesh))
    B = [[str(b.name), b.index, b.parent_index, tr(b.local_transform)] for b in bi]
    json.dump({"v": V, "t": T, "w": W, "bones": B}, open(f"{OUT}/{name}.json", "w")); unreal.log(f"ANIMS mesh {name} {n} verts {len(T)} tris {len(B)} bones")


def anim(path, names):
    a = unreal.load_asset(path)
    if not isinstance(a, unreal.AnimSequence): return
    L = unreal.AnimationLibrary; n = L.get_num_frames(a); d = L.get_sequence_length(a) if hasattr(L, "get_sequence_length") else a.get_play_length(); opt = unreal.AnimPoseEvaluationOptions(); opt.set_editor_property("retrieve_additive_as_full_pose", False); F = []
    for i in range(n + 1):
        p = APE.get_anim_pose_at_time(a, min(d, d * i / max(1, n)), opt); F.append([tr(APE.get_bone_pose(p, b, LOCAL)) for b in names])
    info = {"path": path, "frames": n, "length": d, "root_motion": a.get_editor_property("enable_root_motion"), "additive": str(a.get_editor_property("additive_anim_type")), "loop": a.get_editor_property("loop")}
    json.dump({"info": info, "f": F}, open(f"{OUT}/{path.split('/')[-1].split('.')[0]}.json", "w")); unreal.log(f"ANIMS {info}")


names = skeleton()
for m in ("SKM_Manny_Simple", "SKM_Quinn_Simple"):
    try: mesh(m)
    except Exception: unreal.log_error("ANIMS mesh failed " + traceback.format_exc())
for p in unreal.EditorAssetLibrary.list_assets(M + "/Anims", recursive=True):
    k = p.split("/")[-1]
    if any(s in p for s in ("Unarmed/", "Death/", "HitReact/", "Rifle_Idle_ADS.", "Pistol_Idle_ADS.", "Pistol_Equip", "Pistol_Walk_Fwd.", "Rifle_Walk_Fwd.", "Rifle_Jump_Apex")) and not any(s in k for s in ("ABP_", "BS_", "AM_")):
        try: anim(p, names)
        except Exception: unreal.log_error("ANIMS anim failed " + p + traceback.format_exc())
unreal.log("ANIMS done")
