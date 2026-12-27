"""Import the spoken lines of Content/Data/voices.json from SourceArt/Audio/_raw/voice/final to /Game/Sunset/Audio/Voice. Can be repeated: only files newer than their asset.
usage: Tools/ue.sh py Tools/audio/import_voices.py [all]"""
import json, os, sys
import unreal

root = os.path.normpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())); src = os.path.join(root, 'SourceArt', 'Audio', '_raw', 'voice', 'final'); T = json.load(open(os.path.join(root, 'Content', 'Data', 'voices.json'), encoding='utf8')); every = 'all' in sys.argv[1:]; tasks = []
for v in T['lines'].values():
    p = os.path.join(src, v['asset'] + '.wav'); a = os.path.join(root, 'Content', 'Sunset', 'Audio', 'Voice', v['asset'] + '.uasset')
    if not os.path.exists(p) or (not every and os.path.exists(a) and os.path.getmtime(a) > os.path.getmtime(p)): continue
    t = unreal.AssetImportTask(); t.filename = p; t.destination_path = '/Game/Sunset/Audio/Voice'; t.destination_name = v['asset']; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = False; t.factory = unreal.SoundFactory(); tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks); done = bad = 0
for t in tasks:
    w = unreal.load_asset('/Game/Sunset/Audio/Voice/' + t.destination_name)
    if not isinstance(w, unreal.SoundWave): unreal.log_error('not imported: ' + t.destination_name); bad += 1; continue
    w.set_editor_property('looping', False); w.set_editor_property('sound_asset_compression_type', unreal.SoundAssetCompressionType.BINK_AUDIO); w.set_editor_property('compression_quality', 85); w.set_editor_property('loading_behavior', unreal.SoundWaveLoadingBehavior.PRIME_ON_LOAD); unreal.EditorAssetLibrary.save_loaded_asset(w, False); done += 1
missing = [v['asset'] for v in T['lines'].values() if not unreal.EditorAssetLibrary.does_asset_exist('/Game/Sunset/Audio/Voice/' + v['asset'])]
unreal.log(f"[audio] {done} voices imported, {bad} failed, {len(missing)} of {len(T['lines'])} missing {missing[:5]}")
