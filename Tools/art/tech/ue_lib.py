"""Editor Python helpers of the technical artist: a small language for material graphs (idea from Tools/worldfx/ue_lib.py)."""
import json, glob, os, unreal
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); TEX, MAT, MPC = "/Game/Sunset/Textures", "/Game/Sunset/Materials", "/Game/Sunset/World/MPC_World"
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty; OT = {i: getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3, 4)}; ST = unreal.MaterialSamplerType; SM = unreal.MaterialShadingModel; BM = unreal.BlendMode
log = lambda *a: unreal.log("TECH " + " ".join(str(x) for x in a))
srgb = lambda h: tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
have = EAL.does_asset_exist


def save(a, tries=3):
    """Saves and checks it: a file that another running Unreal has open cannot be written. Returns False then, so that the next run does it again."""
    import time
    for i in range(tries):
        if EAL.save_loaded_asset(a, False): return True
        i < tries - 1 and time.sleep(4)
    log("NOT SAVED, in use by another run:", a.get_name()); FAILED.append(a.get_name()); return False


FAILED = []


def struct(cls, **k):
    x = cls(); [x.set_editor_property(a, b) for a, b in k.items()]; return x


def asset(name, folder, cls, factory):
    p = f"{folder}/{name}"; return (unreal.load_asset(p), False) if have(p) else (AT.create_asset(name, folder, cls, factory), True)


def rows():
    M = {}
    for p in [ROOT + "/Tools/art/materials.json"] + sorted(glob.glob(ROOT + "/Tools/art/materials/*.json")):
        try: M.update({k: v for k, v in json.load(open(p, encoding="utf-8")).items() if k[0] != "_"})
        except Exception as e: unreal.log_error(f"TECH {p}: {e}")
    return M


class Graph:
    def __init__(s, name, **props):
        s.name, s.n, s.cache = name, 0, {}; s.a, new = asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
        if not new: MEL.delete_all_material_expressions(s.a)
        usage = props.pop("usage", "nanite instanced_static_meshes"); [s.a.set_editor_property("used_with_" + u, True) for u in usage.split()]
        for k, v in props.items(): s.a.set_editor_property(k, v)
    def node(s, cls, **props):
        s.n += 1; e = MEL.create_material_expression(s.a, getattr(unreal, "MaterialExpression" + cls), -300 - 280 * (s.n % 6), 170 * (s.n // 6)); [e.set_editor_property(k, v) for k, v in props.items()]; return e
    def link(s, src, dst, pin=""):
        e, o = src if isinstance(src, tuple) else (src, ""); assert MEL.connect_material_expressions(e, o, dst, pin), f"{s.name}: {e.get_class().get_name()}.{o} {MEL.get_material_expression_output_names(e)} -> {dst.get_class().get_name()}.{pin} {MEL.get_material_expression_input_names(dst)}"
    def make(s, cls, _in=None, **props): e = s.node(cls, **props); [s.link(v, e, k) for k, v in (_in or {}).items()]; return e
    def const(s, v): return s.node("Constant", r=float(v)) if isinstance(v, (int, float)) else s.node("Constant3Vector", constant=unreal.LinearColor(*v, 1))
    def once(s, key, f):
        if key not in s.cache: s.cache[key] = f()
        return s.cache[key]
    def mpc(s, name): return s.once("mpc" + name, lambda: s.node("CollectionParameter", collection=unreal.load_asset(MPC), parameter_name=name))
    def par(s, name, v, group="", **k):
        def f(): return s.node("ScalarParameter", parameter_name=name, default_value=float(v), group=group, **k) if isinstance(v, (int, float)) else s.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, *([1] if len(v) == 3 else [])), group=group, **k)
        return s.once("par" + name, f)
    def tex(s, name, asset_, uv, kind="col"):
        """Texture parameter with a sample. kind col, lin or nrm."""
        t = unreal.load_asset(asset_ if asset_[0] == "/" else f"{TEX}/{asset_}"); assert t, asset_; e = s.node("TextureSampleParameter2D", parameter_name=name, texture=t, sampler_type=dict(col=ST.SAMPLERTYPE_COLOR, lin=ST.SAMPLERTYPE_LINEAR_COLOR, nrm=ST.SAMPLERTYPE_NORMAL, msk=ST.SAMPLERTYPE_MASKS)[kind], sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS); s.link(uv, e, "UVs"); return e
    def obj(s, asset_, name=None, kind="col"):
        t = unreal.load_asset(asset_ if asset_[0] == "/" else f"{TEX}/{asset_}"); k = dict(texture=t, sampler_type=dict(col=ST.SAMPLERTYPE_COLOR, lin=ST.SAMPLERTYPE_LINEAR_COLOR, nrm=ST.SAMPLERTYPE_NORMAL, msk=ST.SAMPLERTYPE_MASKS)[kind]); return s.node("TextureObjectParameter", parameter_name=name, **k) if name else s.node("TextureObject", **k)
    def switch(s, name, a, b, default=False): return s.make("StaticSwitchParameter", {"True": a, "False": b}, parameter_name=name, default_value=default)
    def uv(s, i=0): return s.once(f"uv{i}", lambda: s.node("TextureCoordinate", coordinate_index=i))
    def world(s): return s.once("wp", lambda: s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": s.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)})))
    def cam(s): return s.once("cam", lambda: s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": s.node("CameraPositionWS")})))
    def local(s): return s.once("loc", lambda: s.hlsl("return P / 100;", 3, P=s.node("LocalPosition", included_offsets=unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS, local_origin=unreal.LocalPositionOrigin.INSTANCE)))
    def objpos(s): return s.once("obj", lambda: s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": s.node("ObjectPositionWS")})))
    def vnormal(s): return s.once("vn", lambda: s.node("VertexNormalWS"))
    def time(s): return s.once("time", lambda: s.node("Time"))
    def inv_exposure(s): return s.once("invexp", lambda: s.make("EyeAdaptationInverse", {"LightValueInput": s.const((1, 1, 1)), "AlphaInput": s.const(1)}))
    def hlsl(s, body, out=3, extra=None, pre="", **inputs):
        """Custom node. extra {name: size}: more outputs, use as (node, name). True as input: value from MPC_World; numbers, tuples: constants."""
        e = s.node("Custom", code=body, output_type=OT[out], description=s.name); pre and e.set_editor_property("preamble", pre); e.set_editor_property("inputs", [struct(unreal.CustomInput, input_name=k) for k in inputs] or [struct(unreal.CustomInput, input_name="Unused")])
        if extra: e.set_editor_property("additional_outputs", [struct(unreal.CustomOutput, output_name=k, output_type=OT[v]) for k, v in extra.items()])
        for k, v in inputs.items(): s.link(s.mpc(k) if v is True else s.const(v) if isinstance(v, (int, float)) or (isinstance(v, tuple) and isinstance(v[0], (int, float))) else v, e, k)
        return e
    def out(s, **props):
        for k, src in props.items():
            e, o = src if isinstance(src, tuple) and not isinstance(src[0], (int, float)) else (s.const(src) if isinstance(src, (int, float, tuple)) else src, ""); assert MEL.connect_material_property(e, o, getattr(P, "MP_" + k)), (s.name, k)
    def done(s):
        try: err = MEL.recompile_material(s.a)
        except RuntimeError as e:
            ok = save(s.a, 8); log(s.name, "saved, not compiled" if ok else "FAILED", ": run once with pygpu to see shader errors"); return s.a
        [unreal.log_error(f"TECH {s.name}: {x}") for x in (err or [])]
        try: st = MEL.get_statistics(s.a); log(s.name, "ok" if not err else "ERRORS", "pixel", st.num_pixel_shader_instructions, "vertex", st.num_vertex_shader_instructions, "samplers", st.num_samplers)
        except Exception as e: log(s.name, "ok, no numbers", e)
        save(s.a, 8); return s.a
