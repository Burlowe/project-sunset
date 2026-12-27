"""Exports hair cards (static meshes per LOD), their atlases and the baked beard / brow maps from the MetaHuman grooms.  mh.sh py groom_list.py Hair_S_Casual[:lods],Beard_S_Stubble,..."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import unreal, os, sys
OUT = SUNSET_ROOT + "/SourceArt/Characters/_raw/groom"; os.makedirs(OUT, exist_ok=True); AR = unreal.AssetRegistryHelpers.get_asset_registry(); AR.scan_paths_synchronous(["/MetaHumanCharacter/Optional/Grooms/GroomAssets", "/MetaHumanCharacter/Textures", "/MetaHumanCharacter/Lookdev_UHM/Hair", "/MetaHumanCharacter/Lookdev_UHM/Eye/Textures"], True)
for g in sys.argv[1].split(","):
    kind = "Beards" if g.split("_")[0] in ("Beard", "Goatee") else {"Hair": "Hair", "Mustache": "Mustaches", "Eyebrows": "Eyebrows", "Eyelashes": "Eyelashes"}[g.split("_")[0]]
    for d in AR.get_assets_by_path(f"/MetaHumanCharacter/Optional/Grooms/GroomAssets/{kind}/{g}", True):
        n, c = str(d.asset_name), str(d.asset_class_path.asset_name)
        if c not in ("StaticMesh", "Texture2D"): unreal.log(f"PEOPLE skip {n} {c}"); continue
        x = d.get_asset(); T = unreal.AssetExportTask(); T.object = x; T.automated = True; T.prompt = False; T.replace_identical = True
        if c == "StaticMesh": T.filename = f"{OUT}/{n}.fbx"; T.exporter = unreal.StaticMeshExporterFBX(); o = unreal.FbxExportOption(); o.level_of_detail = False; o.collision = False; T.options = o; e = f"tris {x.get_num_triangles(0)}"
        else: T.filename = f"{OUT}/{n}.tga"; T.exporter = unreal.TextureExporterTGA(); e = f"{x.blueprint_get_size_x()} srgb {x.get_editor_property('srgb')}"
        ok = os.path.exists(T.filename) or unreal.Exporter.run_asset_export_task(T); unreal.log(f"PEOPLE {n} {c} {e} {ok}")
for p in ("/MetaHumanCharacter/Optional/Grooms/GroomMesh/MH_Groom_Head", "/MetaHumanCharacter/Optional/Grooms/GroomMesh/SKM_Groom_Head_Legacy01", "/MetaHumanCharacter/Optional/Grooms/GroomMesh/SKM_Groom_Head_Legacy02"):
    f = f"{OUT}/{p.split('/')[-1]}.fbx"
    if not os.path.exists(f):
        T = unreal.AssetExportTask(); T.object = unreal.load_asset(p); T.filename = f; T.automated = True; T.prompt = False; o = unreal.FbxExportOption(); o.level_of_detail = False; o.collision = False; o.export_morph_targets = False; T.options = o; T.exporter = unreal.SkeletalMeshExporterFBX(); unreal.log(f"PEOPLE {f} {unreal.Exporter.run_asset_export_task(T)}")
for p in AR.get_assets_by_path("/MetaHumanCharacter/Textures/Eyelashes", True):
    T = unreal.AssetExportTask(); T.object = p.get_asset(); T.filename = f"{OUT}/{p.asset_name}.tga"; T.automated = True; T.prompt = False; T.exporter = unreal.TextureExporterTGA(); unreal.log(f"PEOPLE {p.asset_name} {unreal.Exporter.run_asset_export_task(T)}")
