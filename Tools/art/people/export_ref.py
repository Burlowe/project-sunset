"""Exports the mannequin meshes and a few animations as FBX: reference skeleton, pose tests and fitting data for the people pipeline."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import unreal, os
OUT = SUNSET_ROOT + "/SourceArt/Characters/_raw/ref"; M = "/Game/Characters/Mannequins"
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([M], True)
L = [(f"{M}/Meshes/SKM_Manny_Simple", "mesh"), (f"{M}/Meshes/SKM_Quinn_Simple", "mesh")] + [(f"{M}/Anims/{p}", "anim") for p in (
    "Unarmed/Jog/MF_Unarmed_Jog_Fwd", "Unarmed/MM_Idle", "Unarmed/Walk/MF_Unarmed_Walk_Fwd", "Unarmed/Attack/MM_Attack_01", "Unarmed/Attack/MM_Attack_03", "Unarmed/Jump/MM_Jump", "Death/MM_Death_Back_01")]
for p, k in L:
    a = unreal.load_asset(p); T = unreal.AssetExportTask(); T.object = a; T.filename = f"{OUT}/{p.split('/')[-1]}.fbx"; T.automated = True; T.prompt = False; T.replace_identical = True
    o = unreal.FbxExportOption(); o.level_of_detail = False; o.collision = False; o.export_preview_mesh = False; T.options = o; T.exporter = unreal.SkeletalMeshExporterFBX() if k == "mesh" else unreal.AnimSequenceExporterFBX()
    unreal.log(f"{p} {unreal.Exporter.run_asset_export_task(T)} {list(T.errors)}")
s = unreal.load_asset(f"{M}/Meshes/SK_Mannequin"); unreal.log(str([x for x in dir(s) if not x.startswith("_")]))
