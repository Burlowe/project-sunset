"""FBX exports -> compact arrays for fit.py. blender -b --python to_npz.py -- mh Name,Name | groom Hair_S_Casual,... | ref
Space: metres, character looks to -Y, its left is +X, Z up. Weights are folded into the 88 bones of the mannequin."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import bpy, sys, os, glob, re, numpy as np
R = SUNSET_ROOT + "/SourceArt/Characters/_raw/"; a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(R + "npz", exist_ok=True)


def load(p): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p, use_anim=False, automatic_bone_orientation=False); return bpy.data.objects


def mesh(o):
    m = o.data; m.calc_loop_triangles(); M = np.array(o.matrix_world); V = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; n = len(m.loop_triangles)
    F = np.zeros(n * 3, int); m.loop_triangles.foreach_get("vertices", F); L = np.zeros(n * 3, int); m.loop_triangles.foreach_get("loops", L); mi = np.zeros(n, int); m.loop_triangles.foreach_get("material_index", mi)
    uv = np.zeros(len(m.loops) * 2); m.uv_layers[0].data.foreach_get("uv", uv); return dict(V=V.astype(np.float32), F=F.reshape(-1, 3).astype(np.int32), UV=uv.reshape(-1, 2)[L].reshape(-1, 3, 2).astype(np.float32), MI=mi.astype(np.int16), mats=np.array([s.name if s else "" for s in m.materials] or [""]))


def rig(o_arm):
    W = np.array(o_arm.matrix_world); B = {}
    for b in o_arm.data.bones:
        M = W @ np.array(b.matrix_local); M[:3, :3] /= np.cbrt(np.linalg.det(M[:3, :3])); B[b.name] = (M, b.parent.name if b.parent else "")
    return B


if a[0] == "ref":
    for n in ("SKM_Manny_Simple", "SKM_Quinn_Simple"):
        O = load(R + f"ref/{n}.fbx"); arm = [o for o in O if o.type == "ARMATURE"][0]; B = rig(arm); nm = list(B); me = mesh([o for o in O if o.type == "MESH"][0])
        np.savez(R + f"npz/{n}.npz", names=np.array(["root"] + nm), parents=np.array([""] + [B[b][1] or "root" for b in nm]), mats=np.stack([np.eye(4)] + [B[b][0] for b in nm]), V=me["V"], F=me["F"]); print("OK", n, len(nm))
if a[0] == "mh":
    ref = np.load(R + "npz/SKM_Manny_Simple.npz"); names = [str(x) for x in ref["names"]]; idx = {n: i for i, n in enumerate(names)}
    for name in a[1].split(","):
        D = {}
        for part in ("Body", "Face"):
            O = load(R + f"mh/{name}_{part}.fbx"); arm = [o for o in O if o.type == "ARMATURE"][0]; B = rig(arm)
            def to(b):
                while b and b not in idx: b = B[b][1] if b in B else ""
                return idx.get(b, 0)
            if part == "Body":
                mats = []
                for n in names:
                    s = n
                    if n not in B: s = {"ik_foot_l": "foot_l", "ik_foot_r": "foot_r", "ik_hand_gun": "hand_r", "ik_hand_l": "hand_l", "ik_hand_r": "hand_r", "center_of_mass": "pelvis"}.get(n)
                    mats.append(B[s][0] if s else np.eye(4))
                D["bones"] = np.stack(mats)
            for o in O:
                if o.type != "MESH": continue
                k = f"{part}{re.search(r'_LOD(\d)', o.name).group(1)}_"
                for q, v in mesh(o).items(): D[k + q] = v
                g = {x.index: to(x.name) for x in o.vertex_groups}; W = np.zeros((len(o.data.vertices), len(names)), np.float32)
                for v in o.data.vertices:
                    for e in v.groups: W[v.index, g[e.group]] += e.weight
                D[k + "W"] = W / np.maximum(W.sum(1, keepdims=True), 1e-6)
        np.savez_compressed(R + f"npz/{name}.npz", **D); print("OK", name, [k for k in D if k.endswith("_V")])
if a[0] == "groom":
    for g in a[1].split(","):
        D = {}
        for p in sorted(glob.glob(R + f"groom/{g}_*LOD*.fbx")) if g[:4] != "head" else [R + "groom/" + {"head": "MH_Groom_Head", "head1": "SKM_Groom_Head_Legacy01", "head2": "SKM_Groom_Head_Legacy02"}[g] + ".fbx"]:
            ms = [o for o in load(p) if o.type == "MESH"]
            k = re.search(r"(Group(\d))?_?(Helmet|Mesh)?_?LOD(\d)", p); k = "head_" if g[:4] == "head" else f"L{k.group(4)}G{k.group(2) or 0}_"
            for o in ms[:1]:
                for q, v in mesh(o).items(): D[k + q] = v
        if D: np.savez_compressed(R + f"npz/groom_{g}.npz", **D)
        print("OK", g, sorted({k.split("_")[0] for k in D}))
if a[0] == "exr":                                            # baked normals: world normals of the flat sheet -> npy (x, y, z)
    for p in glob.glob(R + "mh/*_n.exr"):
        if os.path.exists(p[:-4] + ".npy"): continue
        im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"; w, h = im.size; x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); np.save(p[:-4] + ".npy", x.reshape(h, w, 4)[::-1, :, :3].astype(np.float16)); bpy.data.images.remove(im); print("OK", p)
