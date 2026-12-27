"""Imports SourceArt/UI/T_UI_*.png to /Game/Sunset/UI. Run: Tools/ue.sh pygpu Tools/ui/import_ui.py   (materials need a renderer)"""
import glob, os, unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); DEST = "/Game/Sunset/UI"
files = sorted(glob.glob(os.path.join(ROOT, "SourceArt", "UI", "T_UI_*.png"))); tasks = []
for f in files:
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = DEST; t.destination_name = os.path.splitext(os.path.basename(f))[0]
    t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks); done = 0
for t in tasks:
    path = f"{DEST}/{t.destination_name}"; tex = unreal.load_asset(path)
    if not isinstance(tex, unreal.Texture2D): unreal.log_error("UI import failed: " + path); continue
    big = t.destination_name.startswith("T_UI_map"); square = tex.blueprint_get_size_x() == tex.blueprint_get_size_y()
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7 if big else unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI); tex.set_editor_property("srgb", True); tex.set_editor_property("never_stream", True)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_TRILINEAR); tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    if not square: tex.set_editor_property("power_of_two_mode", unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    unreal.EditorAssetLibrary.save_asset(path, False); done += 1
unreal.log(f"UI pictures imported: {done} of {len(files)}")


def material(name, build):
    """A small material made from numbers; replaced every time."""
    path = f"{DEST}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path): unreal.EditorAssetLibrary.delete_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew()); lib = unreal.MaterialEditingLibrary
    def number(v, prop, y):
        e = lib.create_material_expression(m, unreal.MaterialExpressionConstant, -300, y); e.set_editor_property("r", v); lib.connect_material_property(e, "", prop)
    def colour(c, prop, y):
        e = lib.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, y); e.set_editor_property("constant", unreal.LinearColor(*c, 1)); lib.connect_material_property(e, "", prop)
    build(m, number, colour); lib.recompile_material(m); unreal.EditorAssetLibrary.save_asset(path, False)


P = unreal.MaterialProperty
def stage(m, number, colour): colour((.02, .025, .05), P.MP_BASE_COLOR, 0); number(.42, P.MP_ROUGHNESS, 200); number(.25, P.MP_SPECULAR, 300)
def rim(m, number, colour):
    lib = unreal.MaterialEditingLibrary; m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)      # Glow: set by the code from the exposure of the hour
    g = lib.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 0); g.set_editor_property("parameter_name", "Glow"); g.set_editor_property("default_value", 6.0)
    c = lib.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 120); c.set_editor_property("constant", unreal.LinearColor(1, .2, .08, 1))
    x = lib.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 0); lib.connect_material_expressions(g, "", x, "A"); lib.connect_material_expressions(c, "", x, "B"); lib.connect_material_property(x, "", P.MP_EMISSIVE_COLOR)
material("M_UI_Stage", stage); material("M_UI_Rim", rim)
