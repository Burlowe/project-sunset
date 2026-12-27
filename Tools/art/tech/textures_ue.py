"""Editor Python: imports the finished pictures.   Tools/ue.sh py Tools/art/tech/textures_ue.py [--all] [words in the name]
SourceArt/Textures/<tex>_D|N|ORM.png -> /Game/Sunset/Textures/Sets/<tex>_*; _fx/generic_* -> Generic; _fx/T_* -> FX; SourceArt/ComfyUI/signs/*.png -> Signs/<id>;
"tex_file" of material rows -> Files/<name>. Only new or changed files (Saved/tech/textures.json) unless --all."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, ue_lib; importlib.reload(ue_lib)
from ue_lib import *
A = [a for a in sys.argv[1:] if a[0] != "-"]; every = "--all" in sys.argv; T = unreal.TextureCompressionSettings; LG = unreal.TextureGroup; MF = ROOT + "/Saved/tech/textures.json"; os.makedirs(os.path.dirname(MF), exist_ok=True); done = json.load(open(MF)) if os.path.exists(MF) else {}
S = ROOT + "/SourceArt/Textures"; J = []
for f in sorted(os.listdir(S)):
    if f.endswith(("_D.png", "_N.png", "_ORM.png")): J.append((f"{S}/{f}", "Sets", f[:-4], f[:-4].rsplit("_", 1)[1]))
for f in sorted(os.listdir(S + "/_fx")):
    if f.endswith(".png"): n = f[:-4]; J.append((f"{S}/_fx/{f}", "Generic", n, n.rsplit("_", 1)[1]) if n.startswith("generic") else (f"{S}/_fx/{f}", "Decals", n, "decal") if n.startswith("D_") else (f"{S}/_fx/{f}", "FX", n, "room" if "Rooms" in n else "lin"))
d = ROOT + "/SourceArt/ComfyUI/signs"
if os.path.isdir(d): J += [(f"{d}/{f}", "Signs", f[:-4], "sign") for f in sorted(os.listdir(d)) if f.endswith(".png")]
seen = set()
for k, r in rows().items():
    for key, kind in (("tex_file", "sign"), ("nrm_file", "N"), ("orm_file", "ORM")):
        f = r.get(key)
        if f and f not in seen and os.path.exists(f"{ROOT}/{f}"): seen.add(f); J.append((f"{ROOT}/{f}", "Files", os.path.splitext(os.path.basename(f))[0], kind))
KIND = dict(D=(True, T.TC_BC7, LG.TEXTUREGROUP_WORLD), N=(False, T.TC_NORMALMAP, LG.TEXTUREGROUP_WORLD_NORMAL_MAP), ORM=(False, T.TC_MASKS, LG.TEXTUREGROUP_WORLD), lin=(False, T.TC_BC7, LG.TEXTUREGROUP_WORLD), room=(True, T.TC_BC7, LG.TEXTUREGROUP_WORLD), sign=(True, T.TC_BC7, LG.TEXTUREGROUP_WORLD), decal=(True, T.TC_BC7, LG.TEXTUREGROUP_WORLD))
new = 0
for src, folder, name, kind in J:
    p = f"{TEX}/{folder}/{name}"; m = os.path.getmtime(src)
    if A and not any(a in name for a in A): continue
    if not every and have(p) and done.get(p) == m: continue
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.destination_name = src, f"{TEX}/{folder}", name; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); a = unreal.load_asset(p)
    if not a: unreal.log_error(f"TECH not imported: {src}"); continue
    s, c, g = KIND[kind]; a.set_editor_properties(dict(srgb=s, compression_settings=c, lod_group=g, flip_green_channel=False, virtual_texture_streaming=False, power_of_two_mode=unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO if kind == "sign" else unreal.TexturePowerOfTwoSetting.NONE))
    if kind in ("sign", "room"): a.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); a.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    ok = save(a); new += 1
    if ok: done[p] = m
    else: done.pop(p, None)
    if new % 20 == 0: json.dump(done, open(MF, "w"), indent=0); unreal.SystemLibrary.collect_garbage()
json.dump(done, open(MF, "w"), indent=0); log(f"textures: {new} imported, {len(J)} known")
