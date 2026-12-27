import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import bpy, sys, math, numpy as np
from mathutils import Matrix
R = SUNSET_ROOT + "/SourceArt/Characters/_raw/"
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p, use_anim=False, automatic_bone_orientation=False)
    a = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; W = a.matrix_world; out = {}
    for b in a.data.bones: out[b.name] = (np.array(W @ b.matrix_local), b.parent.name if b.parent else None)
    print(p.split("/")[-1], "arm", a.name, np.array(W).round(3).tolist(), len(out), [o.name + ":" + str(len(o.data.polygons)) for o in bpy.data.objects if o.type == "MESH"]); return out
A = load(R + "ref/SKM_Manny_Simple.fbx"); Q = load(R + "ref/SKM_Quinn_Simple.fbx"); B = load(R + "mh/Bruce_Body.fbx")
print("manny bones", list(A)); print("missing in MH", [b for b in A if b not in B])
def loc(S, b):
    M, p = S[b]; return np.linalg.inv(S[p][0]) @ M if p else M
def ang(X, Y):
    r = X[:3, :3] / np.cbrt(np.linalg.det(X[:3, :3])) ; s = Y[:3, :3] / np.cbrt(np.linalg.det(Y[:3, :3])); return math.degrees(math.acos(max(-1, min(1, (np.trace(r.T @ s) - 1) / 2))))
print(f"{'bone':22s} {'locrot diff':>8s} {'world diff':>8s} quinn {'len manny':>9s} {'quinn':>8s} {'mh':>8s}  pos manny / mh")
for b in A:
    if b in B: 
        s = np.cbrt(np.linalg.det(A[b][0][:3, :3])); la, lb, lq = loc(A, b), loc(B, b), loc(Q, b); print(f"{b:22s} {ang(la, lb):8.1f} {ang(A[b][0], B[b][0]):8.1f} {ang(la, lq):6.1f} {np.linalg.norm(la[:3, 3]):9.2f} {np.linalg.norm(lq[:3, 3]):8.2f} {np.linalg.norm(lb[:3, 3]):8.2f}  {A[b][0][:3, 3].round(3)} {B[b][0][:3, 3].round(3)}")
