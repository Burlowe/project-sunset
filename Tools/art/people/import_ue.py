"""Unreal editor Python: textures, materials, skinned meshes with LODs and Content/Data/people.json.   Tools/ue.sh py Tools/art/people/import_ue.py [id,id..|all] [-masters]
Meshes: /Game/Sunset/Characters/<Id>/SKM_<Id> on /Game/Characters/Mannequins/Meshes/SK_Mannequin, physics asset PA_Mannequin."""
import json, os, sys, time, traceback, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); SRC = ROOT + "/SourceArt/Characters/"; CAST = json.load(open(ROOT + "/Tools/art/people/cast.json", encoding="utf-8"))
EL, ML, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools(); D = "/Game/Sunset/Characters"; MD = D + "/Shared"; P = unreal.MaterialProperty
log = lambda *a: unreal.log("PEOPLE " + " ".join(map(str, a)))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([D, "/Game/Characters/Mannequins"], True)


def save(a):
    """Another running game may have the file open for a moment: try again for two minutes."""
    for k in range(1 if os.environ.get("PEOPLE_ONCE") else 12):
        if EL.save_loaded_asset(a, False): return True
        if not os.environ.get("PEOPLE_ONCE"): time.sleep(10)
    log("ERROR not saved (file in use):", a.get_path_name()); return False


def cast(i): c = CAST[i]; return {**CAST[c["like"]], **c} if "like" in c else c


def hexlin(h, k=1.0): c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; c = [(x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4) * k for x in c]; return unreal.LinearColor(*c, 1)


class Mat:
    def __init__(s, name, **kw):
        p = f"{MD}/{name}"
        if EL.does_asset_exist(p): s.m = unreal.load_asset(p); ML.delete_all_material_expressions(s.m)
        else: s.m = AT.create_asset(name, MD, unreal.Material, unreal.MaterialFactoryNew())
        for k, v in kw.items(): s.m.set_editor_property(k, v)
        s.y = 0

    def n(s, cls, x=-600, **kw):
        s.y += 130; e = ML.create_material_expression(s.m, getattr(unreal, "MaterialExpression" + cls), x, s.y - 700)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e

    def tex(s, name, kind, default):
        t = {"c": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "n": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "m": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[kind]; return s.n("TextureSampleParameter2D", -900, parameter_name=name, sampler_type=t, texture=unreal.load_asset(default))

    def num(s, name, v): return s.n("ScalarParameter", -900, parameter_name=name, default_value=v)
    def vec(s, name, v): return s.n("VectorParameter", -900, parameter_name=name, default_value=unreal.LinearColor(*v, 1))
    def code(s, src, ins, out=1):
        e = s.n("Custom", -400, code=src, output_type={1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3}[out]); L = []
        for k in ins: q = unreal.CustomInput(); q.set_editor_property("input_name", k); L.append(q)
        e.set_editor_property("inputs", L)
        for k, (a, o) in ins.items(): ML.connect_material_expressions(a, o, e, k)
        return e
    def out(s, e, prop, o=""): assert ML.connect_material_property(e, o, prop), (s.m.get_name(), prop)
    def done(s):
        ML.layout_material_expressions(s.m)
        try: ML.recompile_material(s.m)
        except RuntimeError as e: log("compiled later:", s.m.get_name())                  # run without a renderer: the next start with one compiles it
        save(s.m)


W_, N_, G_ = "/Engine/EngineResources/WhiteSquareTexture", "/Engine/EngineMaterials/DefaultNormal", "/Engine/EngineResources/WhiteSquareTexture"


def masters():
    m = Mat("M_Person_Cloth", two_sided=True, used_with_skeletal_mesh=True); c, n, o = m.tex("Color", "c", W_), m.tex("Normal", "n", N_), m.tex("ORM", "m", W_); wet = m.num("Wet", 0); tint = m.vec("Tint", (1, 1, 1)); fuzz = m.num("Fuzz", .35)
    uv = m.n("TextureCoordinate", -900); fr = m.n("Fresnel", -900, exponent=4.0, base_reflect_fraction=0.0)
    m.out(m.code("float3 b = C * T; b = lerp(b, b * b * 1.1 + b * .28, W * .8); float l = dot(b, float3(.3, .6, .1)); return b + F * Z * (1 - W) * (b * .55 + l * .12) * step(M, .4);", dict(C=(c, "RGB"), T=(tint, ""), W=(wet, ""), F=(fr, ""), Z=(fuzz, ""), M=(o, "B")), 3), P.MP_BASE_COLOR)
    m.out(m.code("float2 h = frac(sin(dot(floor(U * 2600), float2(12.98, 78.23))) * float2(43758.5, 22578.1)); float r = M > .5 ? clamp(R, .2, .9) : lerp(L, .97, saturate((R - .18) / .72)) + (h.x - .5) * .05; return lerp(r, .22, W * .75);", dict(R=(o, "G"), U=(uv, ""), W=(wet, ""), M=(o, "B"), L=(m.num("RoughMin", .56), ""))), P.MP_ROUGHNESS)
    m.out(m.code("return smoothstep(.35, .8, M);", dict(M=(o, "B"))), P.MP_METALLIC); m.out(o, P.MP_AMBIENT_OCCLUSION, "R"); m.out(n, P.MP_NORMAL, "RGB"); m.out(m.num("Specular", .42), P.MP_SPECULAR); m.done()

    sp = MD + "/SSP_Skin"
    if not EL.does_asset_exist(sp): AT.create_asset("SSP_Skin", MD, unreal.SubsurfaceProfile, unreal.SubsurfaceProfileFactory())
    ss = unreal.load_asset(sp); q = ss.get_editor_property("settings")
    for k, v in (("mean_free_path_color", unreal.LinearColor(1.0, .42, .27, 1)), ("mean_free_path_distance", .55), ("world_unit_scale", .1), ("enable_burley", True), ("roughness0", .8), ("roughness1", 1.25), ("lobe_mix", .82)):
        try: q.set_editor_property(k, v)
        except Exception as e: log("ssp", k, e)
    ss.set_editor_property("settings", q); save(ss)
    m = Mat("M_Person_Skin", used_with_skeletal_mesh=True, shading_model=unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE, subsurface_profile=ss); c, n, o = m.tex("Color", "c", W_), m.tex("Normal", "n", N_), m.tex("ORM", "m", W_); wet = m.num("Wet", 0); uv = m.n("TextureCoordinate", -900); ns = m.num("NormalStrength", 1.0)
    m.out(m.code("return lerp(C, C * .82, W);", dict(C=(c, "RGB"), W=(wet, "")), 3), P.MP_BASE_COLOR); m.out(m.code("return S > .1 ? lerp(clamp(R + .02, .28, .8), .26, W) : R;", dict(R=(o, "G"), S=(o, "B"), W=(wet, ""))), P.MP_ROUGHNESS); m.out(m.code("return S > .1 ? .42 : .75;", dict(S=(o, "B"))), P.MP_SPECULAR)
    m.out(m.code("float3 n = N; n.xy *= K * (S > .1 ? 1 : 0); return normalize(n);", dict(N=(n, "RGB"), K=(ns, ""), S=(o, "B")), 3), P.MP_NORMAL); m.out(m.code("return S > .1 ? .60 : .15;", dict(S=(o, "B"))), P.MP_OPACITY); m.out(o, P.MP_AMBIENT_OCCLUSION, "R"); m.done()

    m = Mat("M_Person_Hair", two_sided=True, used_with_skeletal_mesh=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.333); a = m.tex("Atlas", "m", W_); r, t = m.vec("RootColor", (.02, .012, .008)), m.vec("TipColor", (.05, .03, .02))
    c = m.code("float3 b = lerp(R, T, saturate(A.g * 1.15)); return b * lerp(.6, 1.35, A.b) * (1 - .55 * W) * (A.r < .03 ? .10 : lerp(.75, 1.08, A.r));", dict(A=(a, "RGB"), R=(r, ""), T=(t, ""), W=(m.num("Wet", 0), "")), 3); m.out(c, P.MP_BASE_COLOR); m.out(m.code("return C * .45;", dict(C=(c, "")), 3), P.MP_SUBSURFACE_COLOR); m.out(m.code("return lerp(.42, .6, S);", dict(S=(a, "B"))), P.MP_ROUGHNESS); m.out(m.num("Specular", .30), P.MP_SPECULAR)
    cut = m.num("Cut", .30); dith = m.n("MaterialFunctionCall", -700, material_function=unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA")); al = m.code("return saturate((A - C) / max(fwidth(A), .12) * .9 + .5);", dict(A=(a, "A"), C=(cut, ""))); ML.connect_material_expressions(al, "", dith, "Alpha Threshold"); m.out(dith, P.MP_OPACITY_MASK, "Result")
    m.out(m.code("float3 n = float3((S - .5) * .5, 0, 1); return normalize(n);", dict(S=(a, "B")), 3), P.MP_NORMAL); m.done(); log("masters")


def fresh(asset, *src):
    """Is the saved asset newer than its source files? (-all imports everything again)"""
    f = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + asset.replace("/Game/", "", 1) + ".uasset"; return "-all" not in sys.argv and os.path.exists(f) and all(os.path.getmtime(f) > os.path.getmtime(s) for s in src)


def texture(i, n):
    f = f"{SRC}Textures/{i}_{n}.png"; T_ = f"{D}/{i}/T_{i}_{n}"
    if fresh(T_, f): return unreal.load_asset(T_)
    T = unreal.AssetImportTask(); T.filename = f; T.destination_path = f"{D}/{i}"; T.destination_name = f"T_{i}_{n}"; T.automated = True; T.replace_existing = True; T.save = False; AT.import_asset_tasks([T]); t = unreal.load_asset(f"{D}/{i}/T_{i}_{n}")
    col = n.endswith("_C"); t.set_editor_property("srgb", col); t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if n.endswith("_N") else unreal.TextureCompressionSettings.TC_BC7 if n in ("Skin_C",) else unreal.TextureCompressionSettings.TC_DEFAULT if col else unreal.TextureCompressionSettings.TC_MASKS if n != "Hair_A" else unreal.TextureCompressionSettings.TC_MASKS)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if n.endswith("_N") else unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    if n.endswith("Cloth_N"): t.set_editor_property("flip_green_channel", True)                    # glTF normal maps are OpenGL style
    if n == "Hair_A": t.set_editor_property("do_scale_mips_for_alpha_coverage", True); t.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, .30))
    save(t); return t


def inst(i, kind, tex, vec=(), num=()):
    n = f"MI_{i}_{kind}"; p = f"{D}/{i}/{n}"; m = unreal.load_asset(p) if EL.does_asset_exist(p) else AT.create_asset(n, f"{D}/{i}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); m.set_editor_property("parent", unreal.load_asset(f"{MD}/M_Person_{kind}"))
    for k, t in tex.items(): ML.set_material_instance_texture_parameter_value(m, k, t)
    for k, v in dict(vec).items(): ML.set_material_instance_vector_parameter_value(m, k, v)
    for k, v in dict(num).items(): ML.set_material_instance_scalar_parameter_value(m, k, v)
    ML.update_material_instance(m); save(m); return m


def person(i):
    c = cast(i); Tx = {n: texture(i, n) for n in ("Cloth_C", "Cloth_N", "Cloth_ORM", "Skin_C", "Skin_N", "Skin_ORM", "Hair_A")}; M = {"Cloth": inst(i, "Cloth", dict(Color=Tx["Cloth_C"], Normal=Tx["Cloth_N"], ORM=Tx["Cloth_ORM"]), num=dict(RoughMin=c.get("rough", .56))), "Skin": inst(i, "Skin", dict(Color=Tx["Skin_C"], Normal=Tx["Skin_N"], ORM=Tx["Skin_ORM"])),
        "Hair": inst(i, "Hair", dict(Atlas=Tx["Hair_A"]), dict(RootColor=hexlin(c["hc"], .45), TipColor=hexlin(c.get("ht", c["hc"]), .95)))}
    p = f"{D}/{i}/SKM_{i}"
    if fresh(p, *[f"{SRC}FBX/{i}_LOD{L}.fbx" for L in range(4)]): log("OK", i, "mesh is up to date, materials set"); return unreal.load_asset(p)
    sk = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin"); u = unreal.FbxImportUI(); u.set_editor_property("import_mesh", True); u.set_editor_property("import_as_skeletal", True); u.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH); u.set_editor_property("skeleton", sk)
    for k, v in (("import_materials", False), ("import_textures", False), ("import_animations", False), ("create_physics_asset", False), ("physics_asset", unreal.load_asset("/Game/Characters/Mannequins/Rigs/PA_Mannequin")), ("automated_import_should_detect_type", False)): u.set_editor_property(k, v)
    q = u.get_editor_property("skeletal_mesh_import_data")
    for k, v in (("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("use_t0_as_ref_pose", False), ("import_morph_targets", False), ("update_skeleton_reference_pose", False), ("preserve_smoothing_groups", True), ("threshold_position", .00001), ("threshold_uv", .00001)): q.set_editor_property(k, v)
    T = unreal.AssetImportTask(); T.filename = f"{SRC}FBX/{i}_LOD0.fbx"; T.destination_path = f"{D}/{i}"; T.destination_name = f"SKM_{i}"; T.automated = True; T.replace_existing = True; T.save = False; T.options = u; T.factory = unreal.FbxFactory(); AT.import_asset_tasks([T]); me = unreal.load_asset(p)
    if not me: log("ERROR no mesh", i); return None
    S = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for L in (1, 2, 3): r = S.import_lod(me, L, f"{SRC}FBX/{i}_LOD{L}.fbx"); r != L and log("ERROR LOD", i, L, r)
    ms = list(me.get_editor_property("materials")); new = []
    for s in ms: n = str(s.get_editor_property("material_slot_name")).split("_")[0].split(".")[0]; s.set_editor_property("material_interface", M.get(n, M["Cloth"])); new.append(s)
    me.set_editor_property("materials", new); S.assign_physics_asset(me, unreal.load_asset("/Game/Characters/Mannequins/Rigs/PA_Mannequin"))
    for L, z in enumerate((1.0, .42, .16, .055) if c["tier"] != "crowd" else (1.0, .62, .22, .07)):
        try: S.set_lod_properties(me, L, {"ScreenSize": f"(Default={z:.6f})"})
        except Exception as e: log("ERROR LOD size", i, L, e, list(S.get_lod_properties(me, L).items())[:12])
    save(me)
    b = me.get_bounds(); h = S.get_reference_pose_bone_transform(me, "head", True).translation; r0 = S.get_reference_pose_bone_transform(me, "root", True)
    log("OK", i, "lods", S.get_lod_count(me), "sizes", [round(x.screen_size, 3) for x in S.list_lo_ds(me)] if hasattr(S, "list_lo_ds") else "", "verts", [S.get_num_verts(me, L) for L in range(S.get_lod_count(me))], "sections", S.get_num_sections(me, 0), "slots", [str(s.get_editor_property("material_slot_name")) for s in me.get_editor_property("materials")], "head", round(h.x, 1), round(h.y, 1), round(h.z, 1), "root", r0.rotation.rotator(), r0.scale3d, "skeleton", me.get_editor_property("skeleton").get_name(), "bounds", round(b.box_extent.z * 2)); return me


def table():
    out = {}
    for i in CAST:
        if i[0] == "_" or not EL.does_asset_exist(f"{D}/{i}/SKM_{i}"): continue
        c = cast(i); out[i] = {"mesh": f"{D}/{i}/SKM_{i}", "tags": c["tags"], "scale": 1.0, "name": c.get("name", "")}
    here = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())).replace("\\", "/").rstrip("/"); to = ROOT + "/Content/Data/people.json" if here.lower() == (ROOT + "/Content").lower() else SRC + "_raw/people_staged.json"          # staging project: swap.py puts it in place
    os.makedirs(os.path.dirname(to), exist_ok=True); json.dump(out, open(to, "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False); log("people.json", len(out))


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "-masters" in sys.argv or not EL.does_asset_exist(MD + "/M_Person_Hair"): masters()
    for i in ((A[0].split(",") if A and A[0] != "all" else [k for k in CAST if k[0] != "_"]) if "-nomesh" not in sys.argv else []):
        if not os.path.exists(f"{SRC}FBX/{i}_LOD3.fbx"): continue
        try: person(i)
        except Exception as e: log("ERROR", i, type(e).__name__, str(e)[:300].replace("\n", " "), traceback.format_exc()[-500:].replace("\n", " | "))
    table()
