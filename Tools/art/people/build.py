"""Fitted parts (fit.py) -> skinned FBX per LOD on the 88 bones of the UE5 mannequin.   blender -b --python build.py -- <id>[,<id>..]
Works in centimetres; bone matrices are kept exactly as Unreal has them, so mannequin animations play without retargeting. Materials: 0 cloth, 1 skin, 2 hair."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import bpy, sys, os, numpy as np
from mathutils import Matrix, Vector
R = SUNSET_ROOT + "/SourceArt/Characters/"; OUT = R + "FBX/"; os.makedirs(OUT, exist_ok=True)


def mesh(name, V, F, UV, J, W, names, mat, N=None):
    m = bpy.data.meshes.new(name); m.from_pydata(V.tolist(), [], F.tolist()); u = m.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", UV.reshape(-1)); m.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); m.validate(verbose=False)
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat); G = [o.vertex_groups.new(name=n) for n in names]
    for b in np.unique(J[W > 0]):
        q, k = np.where((J == b) & (W > 0)); w = W[q, k]
        for x in np.unique(np.round(w, 3)): s = np.abs(w - x) < 6e-4; G[b].add(q[s].tolist(), float(x), "REPLACE")
    if N is not None and len(m.vertices) == len(N): m.normals_split_custom_set_from_vertices(N.tolist())
    return o


for i in sys.argv[sys.argv.index("--") + 1].split(","):
    D = np.load(R + f"_raw/fit/{i}.npz"); names = [str(x) for x in D["names"]]; par = [str(x) for x in D["parents"]]; lods = 4
    for L in range(lods):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = .01
        a = bpy.data.armatures.new("Armature"); ao = bpy.data.objects.new("Armature", a); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; ao.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); E = {}
        for n, p, M in zip(names, par, D["bones"]):
            b = a.edit_bones.new(n); b.head = (0, 0, 0); b.tail = (0, 4, 0); X = np.array(M, float); X[:3, 3] *= 100; u, _, v = np.linalg.svd(X[:3, :3]); X[:3, :3] = u @ v; b.matrix = Matrix(X.tolist()); b.length = 4; E[n] = b
            if p: b.parent = E[p]
        bpy.ops.object.mode_set(mode="OBJECT"); mats = [bpy.data.materials.new(n) for n in ("Cloth", "Skin", "Hair")]; T = {k: D[f"L{L}_{k}_{q}"] if f"L{L}_{k}_{q}" in D.files else None for k in () for q in ()}; obs = []
        c = mesh("cloth", D["Cloth_V"] * 100, D["Cloth_F"], D["Cloth_UV"], D["Cloth_J"], D["Cloth_W"], names, mats[0]); r = float(D["ratios"][L])
        if r < 1: q = c.modifiers.new("d", "DECIMATE"); q.ratio = r; q.use_collapse_triangulate = True; bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier="d")
        obs.append(c)
        for k, mt in (("Skin", mats[1]), ("Hair", mats[2])):
            if f"L{L}_{k}_V" in D.files: obs.append(mesh(k, D[f"L{L}_{k}_V"] * 100, D[f"L{L}_{k}_F"], D[f"L{L}_{k}_UV"], D[f"L{L}_{k}_J"], D[f"L{L}_{k}_W"], names, mt, D[f"L{L}_{k}_N"]))
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]; n = [len(o.data.polygons) for o in obs]; bpy.ops.object.join(); o = obs[0]; o.name = o.data.name = f"SKM_{i}"; o.parent = ao; md = o.modifiers.new("Armature", "ARMATURE"); md.object = ao; ao.select_set(True)
        bpy.ops.export_scene.fbx(filepath=f"{OUT}{i}_LOD{L}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, primary_bone_axis="Y", secondary_bone_axis="X", mesh_smooth_type="OFF", use_tspace=False, use_armature_deform_only=False, axis_forward="-Z", axis_up="Y")
        print("OK", i, "LOD", L, "triangles", n, sum(n))
