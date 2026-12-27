"""Editor Python helpers of the world builder: small material graphs from HLSL, textures, GLB import."""
import os, unreal
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); ROOT = os.path.dirname(os.path.dirname(HERE)); D = "/Game/Sunset/Ground"
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools(); MP = unreal.MaterialProperty
OT = {i: getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3, 4)}
have = lambda p: EAL.does_asset_exist(p)
log = lambda *a: unreal.log("WORLD " + " ".join(str(x) for x in a))


def asset(path, cls, factory):
    if have(path): return unreal.load_asset(path), False
    d, n = path.rsplit("/", 1); return AT.create_asset(n, d, cls, factory), True


class Graph:
    """g = Graph("/Game/.../M_X"); g.out(MP.MP_BASE_COLOR, g.hlsl("return A;", 3, A=g.vec("Tint", (1, 1, 1)))); g.done()"""
    def __init__(s, path, **props):
        s.path, s.n, s.cache = path, 0, {}; s.a, new = asset(path, unreal.Material, unreal.MaterialFactoryNew())
        if not new: MEL.delete_all_material_expressions(s.a)
        for k, v in dict(dict(used_with_nanite=True, used_with_instanced_static_meshes=True), **props).items(): s.a.set_editor_property(k, v)

    def node(s, cls, **props):
        s.n += 1; e = MEL.create_material_expression(s.a, getattr(unreal, "MaterialExpression" + cls), -300 - 260 * (s.n % 5), 160 * (s.n // 5))
        for k, v in props.items(): e.set_editor_property(k, v)
        return e

    def link(s, src, dst, pin=""):
        e, o = src if isinstance(src, tuple) else (src, ""); assert MEL.connect_material_expressions(e, o, dst, pin), f"{s.path}: {e.get_class().get_name()}.{o} -> {dst.get_class().get_name()}.{pin}"

    def make(s, cls, _in=None, **props): e = s.node(cls, **props); [s.link(v, e, k) for k, v in (_in or {}).items()]; return e
    def num(s, name, v): return s.node("ScalarParameter", parameter_name=name, default_value=float(v))
    def vec(s, name, v): return s.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, *([1] if len(v) == 3 else [])))

    def tex(s, name, path, kind="COLOR"):
        return s.node("TextureObjectParameter", parameter_name=name, texture=unreal.load_asset(path), sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind))

    def code(s, name):
        """HLSL of the world engineer (sea, rain), from the main folder or, before it is merged, from his branch."""
        return next(open(p, encoding="utf-8").read() for p in (f"{ROOT}/Tools/worldfx/{name}.hlsl", f"{ROOT}/.wt/world/Tools/worldfx/{name}.hlsl") if os.path.exists(p))

    def world(s): return s.cache.setdefault("wp", None) or s.cache.update(wp=s.hlsl("return P / 100;", 3, P=s.make("TruncateLWC", {"": s.node("WorldPosition")}))) or s.cache["wp"]
    def uv(s, i=0): return s.node("TextureCoordinate", coordinate_index=i)

    def mpc(s, name, default=0.0):
        """A value of the world engineer's parameter collection (weather), or a constant while it does not exist."""
        p = "/Game/Sunset/World/MPC_World"
        if have(p):
            c = unreal.load_asset(p); names = {str(q.get_editor_property("parameter_name")) for k in ("scalar_parameters", "vector_parameters") for q in c.get_editor_property(k)}
            if name in names: return s.node("CollectionParameter", collection=c, parameter_name=name)
        return s.node("Constant", r=float(default))

    def hlsl(s, body, out=3, extra=None, pre="", **inputs):
        e = s.node("Custom", code=body, output_type=OT[out], description="world", preamble=pre) if pre else s.node("Custom", code=body, output_type=OT[out], description="world")
        def st(cls, **kw): o = cls(); [o.set_editor_property(k, v) for k, v in kw.items()]; return o
        e.set_editor_property("inputs", [st(unreal.CustomInput, input_name=k) for k in (inputs or ("Unused",))])
        if extra: e.set_editor_property("additional_outputs", [st(unreal.CustomOutput, output_name=k, output_type=OT[v]) for k, v in extra.items()])
        for k, v in inputs.items(): s.link(s.node("Constant", r=float(v)) if isinstance(v, (int, float)) else v, e, k)
        return e

    def out(s, prop, src): e, o = src if isinstance(src, tuple) else (src, ""); assert MEL.connect_material_property(e, o, prop), (s.path, prop)

    def done(s):
        try: err = MEL.recompile_material(s.a)
        except RuntimeError: err = []                              # no renderer in this run: the shaders are compiled at the first start with one
        [unreal.log_error(f"WORLD {s.path}: {x}") for x in (err or [])]; EAL.save_loaded_asset(s.a, False); log(s.path, "ok"); return s.a


def texture(png, path, kind="color", size=None):
    """kind: color, normal, mask."""
    d, n = path.rsplit("/", 1); t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name = png, d, n; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); a = unreal.load_asset(path); C = unreal.TextureCompressionSettings
    a.set_editor_property("srgb", kind == "color"); a.set_editor_property("compression_settings", dict(color=C.TC_BC7, normal=C.TC_NORMALMAP, mask=C.TC_BC7)[kind])
    if kind == "normal": a.set_editor_property("flip_green_channel", False)
    EAL.save_loaded_asset(a, False); return a


def instance(path, parent, scalars={}, vectors={}, textures={}):
    m, _ = asset(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.clear_all_material_instance_parameters(m); MEL.set_material_instance_parent(m, parent)
    for k, v in scalars.items(): MEL.set_material_instance_scalar_parameter_value(m, k, float(v))
    for k, v in vectors.items(): MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, *([1] if len(v) == 3 else [])))
    for k, v in textures.items(): MEL.set_material_instance_texture_parameter_value(m, k, v if not isinstance(v, str) else unreal.load_asset(v))
    MEL.update_material_instance(m); EAL.save_loaded_asset(m, False); return m


def lin(h, k=1.0):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c)


def import_glb(file, dest):
    """Imports every mesh of a GLB into dest and returns {name: static mesh}."""
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); out = {}
    for p in EAL.list_assets(dest + "/" + os.path.basename(file)[:-4], recursive=True) or EAL.list_assets(dest, recursive=True):
        d = EAL.find_asset_data(p)
        if str(d.asset_class_path.asset_name) == "StaticMesh": a = d.get_asset(); out[a.get_name()] = a
    return out


def setup_mesh(m, mats, nanite=True, collide=True, error=0.0):
    """mats: material slot name -> material."""
    s = m.get_editor_property("static_materials"); new = []
    for q in s: n = str(q.get_editor_property("imported_material_slot_name")); n = n if n in mats else str(q.get_editor_property("material_slot_name")); q.set_editor_property("material_interface", mats.get(n)) if n in mats else unreal.log_warning(f"WORLD {m.get_name()}: no material {n}"); new.append(q)
    m.set_editor_property("static_materials", new); n = m.get_editor_property("nanite_settings"); n.set_editor_property("enabled", nanite); n.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES); n.set_editor_property("fallback_percent_triangles", 1.0); m.set_editor_property("nanite_settings", n)      # collision uses the fallback: it must be the full mesh
    b = m.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if collide else unreal.CollisionTraceFlag.CTF_USE_DEFAULT); EAL.save_loaded_asset(m, False)
