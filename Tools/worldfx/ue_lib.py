"""Editor Python helpers: make materials from a few lines. Used by assets_ue.py and materials_ue.py."""
import os, unreal
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); ART = ROOT + "/SourceArt/World"; D = "/Game/Sunset/World"
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty; F1, F2, F3, F4 = [getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3, 4)]
OT = {1: F1, 2: F2, 3: F3, 4: F4}
code = lambda name: open(f"{HERE}/{name}.hlsl", encoding="utf-8").read()


def struct(cls, **k):
    o = cls(); [o.set_editor_property(a, b) for a, b in k.items()]; return o


def asset(name, cls, factory, sub=""):
    p = f"{D}{sub}/{name}"
    if EAL.does_asset_exist(p): return unreal.load_asset(p), False
    return AT.create_asset(name, f"{D}{sub}", cls, factory), True


class Graph:
    """g = Graph('M_X', domain=..., shading=...); a = g.param('Speed', 1); g.out(MP.MP_EMISSIVE_COLOR, g.hlsl('return A;', 3, A=a)); g.done()"""
    def __init__(s, name, function=False, sub="", **props):
        s.name, s.fn, s.n, s.cache = name, function, 0, {}
        s.a, new = asset(name, unreal.MaterialFunction if function else unreal.Material, unreal.MaterialFunctionFactoryNew() if function else unreal.MaterialFactoryNew(), sub)
        if not new: (MEL.delete_all_material_expressions_in_function if function else MEL.delete_all_material_expressions)(s.a)
        for k, v in props.items(): s.a.set_editor_property(k, v)

    def node(s, cls, **props):
        s.n += 1; x, y = -300 - 260 * (s.n % 5), 160 * (s.n // 5); c = getattr(unreal, "MaterialExpression" + cls)
        e = (MEL.create_material_expression_in_function if s.fn else MEL.create_material_expression)(s.a, c, x, y)
        for k, v in props.items(): e.set_editor_property(k, v)
        return e

    def link(s, src, dst, pin=""):
        e, o = src if isinstance(src, tuple) else (src, ""); assert MEL.connect_material_expressions(e, o, dst, pin), f"{s.name}: {e.get_class().get_name()}.{o} -> {dst.get_class().get_name()}.{pin} {MEL.get_material_expression_input_names(dst)}"

    def make(s, cls, _in=None, **props):
        e = s.node(cls, **props); [s.link(v, e, k) for k, v in (_in or {}).items()]; return e

    def const(s, v):
        if isinstance(v, (int, float)): return s.node("Constant", r=float(v))
        return s.node("Constant3Vector", constant=unreal.LinearColor(*v, 1))

    def mpc(s, name):
        if name not in s.cache: s.cache[name] = s.node("CollectionParameter", collection=unreal.load_asset(D + "/MPC_World"), parameter_name=name)
        return s.cache[name]

    def tex(s, t): return s.node("TextureObject", texture=t if not isinstance(t, str) else unreal.load_asset(t if t[0] == "/" else f"{D}/Textures/{t}"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    def param(s, name, v, **k):
        if isinstance(v, (int, float)): return s.node("ScalarParameter", parameter_name=name, default_value=float(v), **k)
        return s.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, *([1] if len(v) == 3 else [])), **k)

    def world(s, offsets=False):
        """World position in metres as plain floats; without offsets it is the position before the vertex shader moved it."""
        k = f"wp{offsets}"
        if k not in s.cache:
            w = s.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_DEFAULT if offsets else unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
            s.cache[k] = s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": w}))
        return s.cache[k]

    def camera(s):
        if "cam" not in s.cache: s.cache["cam"] = s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": s.node("CameraPositionWS")}))
        return s.cache["cam"]

    def time(s): return s.cache.setdefault("time", None) or s.cache.update(time=s.node("Time")) or s.cache["time"]

    def hlsl(s, body, out=3, extra=None, pre="", **inputs):
        """A custom node. extra = {'Name': size}: more outputs. Inputs named MPC values may be given as True."""
        e = s.node("Custom", code=body, output_type=OT[out], description=s.name, preamble=pre)
        e.set_editor_property("inputs", [struct(unreal.CustomInput, input_name=k) for k in inputs] or [struct(unreal.CustomInput, input_name="Unused")])
        if extra: e.set_editor_property("additional_outputs", [struct(unreal.CustomOutput, output_name=k, output_type=OT[v]) for k, v in extra.items()])
        for k, v in inputs.items():
            v = s.mpc(k) if v is True else s.const(v) if isinstance(v, (int, float)) else s.tex(v) if isinstance(v, str) else v; s.link(v, e, k)
        return e

    def vs(s, src): return (s.make("VertexInterpolator", {"": src}), "")

    def out(s, prop, src): e, o = src if isinstance(src, tuple) else (src, ""); assert MEL.connect_material_property(e, o, prop), (s.name, prop)

    def finput(s, name, kind, default=None, sort=0, desc=""):
        T = unreal.FunctionInputType; t = {1: T.FUNCTION_INPUT_SCALAR, 2: T.FUNCTION_INPUT_VECTOR2, 3: T.FUNCTION_INPUT_VECTOR3}[kind]; e = s.node("FunctionInput", input_name=name, input_type=t, sort_priority=sort, description=desc)
        if default is not None: e.set_editor_property("use_preview_value_as_default", True); e.set_editor_property("preview_value", unreal.Vector4f(*(list(default) + [0] * 4)[:4])) if kind > 1 else e.set_editor_property("preview_value", unreal.Vector4f(default, 0, 0, 0))
        return e

    def foutput(s, name, src, sort=0): e = s.node("FunctionOutput", output_name=name, sort_priority=sort); s.link(src, e, "")

    def done(s):
        if s.fn: MEL.update_material_function(s.a)
        else:
            try: err = MEL.recompile_material(s.a)
            except RuntimeError: err = []                          # without a renderer the game compiles it at the first start
            [unreal.log_error(f"{s.name}: {x}") for x in (err or [])]
        EAL.save_loaded_asset(s.a, False); unreal.log(f"WORLDFX {s.name} ok"); return s.a
