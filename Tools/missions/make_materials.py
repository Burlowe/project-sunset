"""Makes the two marker materials of the missions: a ring on the ground and a soft column of light.
run: Tools/ue.sh pygpu Tools/missions/make_materials.py     ->  /Game/Sunset/Missions/M_MissionRing, M_MissionColumn
Parameters of both: Color (vector), Strength (scalar); the column also High, its height in cm."""
import unreal

LIB, ASSETS = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
FOLDER = "/Game/Sunset/Missions"

# uv: 0..1 on the engine plane. A thin bright rim, a faint inner rim that breathes outwards, almost nothing inside.
RING = """
float2 p = uv * 2 - 1; float r = length(p); float w = fwidth(r) * 1.5;
float rim = smoothstep(0.90 - w, 0.90 + w, r) * (1 - smoothstep(0.97 - w, 0.97 + w, r));
float t = frac(time * 0.45); float wave = (1 - smoothstep(0.0, 0.035, abs(r - lerp(0.35, 0.88, t)))) * (1 - t) * 0.55;
float inside = (1 - smoothstep(0.0, 0.92, r)) * 0.0 + smoothstep(0.25, 0.92, r) * (1 - step(0.92, r)) * 0.16;
return saturate(rim + wave + inside);
"""
# z: 0 at the ground, 1 at the top. Densest at the bottom, gone at the top; the caps of the cylinder stay invisible and the sides melt away.
COLUMN = """
float side = 1 - smoothstep(0.3, 0.7, abs(n.z)); float h = saturate(z);
float body = pow(1 - h, 2.2) * 0.40 + exp(-h * 22) * 0.35; float band = 0.85 + 0.15 * sin(h * 18 - time * 1.6);
float soft = smoothstep(0.02, 0.8, abs(facing)); return saturate(side * body * band * soft * 1.15);
"""


def custom(mat, code, inputs, x, y):
    c = LIB.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code.strip()); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    pins = []
    for name in inputs:
        i = unreal.CustomInput(); i.set_editor_property("input_name", name); pins.append(i)
    c.set_editor_property("inputs", pins); return c


def make(name, code, column):
    path = f"{FOLDER}/{name}"
    # an existing material is emptied and filled again: deleting and making it anew in one run can bring the old one back
    m = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else ASSETS.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    LIB.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True)
    m.set_editor_property("cast_ray_traced_shadows", False)
    E = lambda cls, x, y: LIB.create_material_expression(m, cls, x, y)
    J = LIB.connect_material_expressions
    color = E(unreal.MaterialExpressionVectorParameter, -900, -300); color.set_editor_property("parameter_name", "Color"); color.set_editor_property("default_value", unreal.LinearColor(1, 0.25, 0.1, 1))
    power = E(unreal.MaterialExpressionScalarParameter, -900, -100); power.set_editor_property("parameter_name", "Strength"); power.set_editor_property("default_value", 1.0)
    time = E(unreal.MaterialExpressionTime, -900, 300)
    if column:
        shape = custom(m, code, ["z", "n", "facing", "time"], -500, 100)
        # height above the ground, 0..1: measured from the middle of the column; the code sets "High" to its height in cm
        world = E(unreal.MaterialExpressionWorldPosition, -1500, 0); middle = E(unreal.MaterialExpressionObjectPositionWS, -1500, 80); off = E(unreal.MaterialExpressionSubtract, -1300, 0); J(world, "", off, "A"); J(middle, "", off, "B")
        mask = E(unreal.MaterialExpressionComponentMask, -1150, 0); [mask.set_editor_property(k, k == "b") for k in "rgba"]; J(off, "", mask, "")
        high = E(unreal.MaterialExpressionScalarParameter, -1150, 80); high.set_editor_property("parameter_name", "High"); high.set_editor_property("default_value", 1000.0)
        up = E(unreal.MaterialExpressionDivide, -1000, 0); J(mask, "", up, "A"); J(high, "", up, "B"); add = E(unreal.MaterialExpressionAdd, -850, 0); add.set_editor_property("const_b", 0.5); J(up, "", add, "A"); J(add, "", shape, "z")
        n = E(unreal.MaterialExpressionVertexNormalWS, -900, 120); J(n, "", shape, "n")
        cam = E(unreal.MaterialExpressionCameraVectorWS, -900, 200); dot = E(unreal.MaterialExpressionDotProduct, -700, 200); J(n, "", dot, "A"); J(cam, "", dot, "B"); J(dot, "", shape, "facing")
    else:
        shape = custom(m, code, ["uv", "time"], -500, 100); J(E(unreal.MaterialExpressionTextureCoordinate, -900, 100), "", shape, "uv")
    J(time, "", shape, "time")
    alpha = E(unreal.MaterialExpressionMultiply, -300, 100); J(shape, "", alpha, "A"); J(power, "", alpha, "B")
    fade = E(unreal.MaterialExpressionDepthFade, -150, 100); fade.set_editor_property("fade_distance_default", 60.0 if column else 6.0); J(alpha, "", fade, "Opacity")
    LIB.connect_material_property(fade, "", unreal.MaterialProperty.MP_OPACITY)
    glow = E(unreal.MaterialExpressionMultiply, -300, -250); glow.set_editor_property("const_b", 2.2 if column else 3.2); J(color, "", glow, "A")
    # the eye adapts between noon and midnight; the marker keeps about the same brightness on the screen
    eye = E(unreal.MaterialExpressionEyeAdaptationInverse, -150, -250); J(glow, "", eye, "LightValueInput"); LIB.connect_material_property(eye, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    LIB.recompile_material(m); unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False); unreal.log(f"made {path}, {LIB.get_num_material_expressions(m)} nodes")


make("M_MissionRing", RING, False)
make("M_MissionColumn", COLUMN, True)
