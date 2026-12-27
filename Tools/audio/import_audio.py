"""Import SourceArt/Audio/_raw/*.wav to /Game/Sunset/Audio with the right loop flag and codec.
usage: Tools/ue.sh py Tools/audio/import_audio.py [text]      only files whose name contains the text; "new": files that are newer than their asset
Loops stay PCM: Bink left a faint tick at the loop point of quiet beds. Music and long single sounds are Bink, short ones ADPCM."""
import json, os, sys
import unreal

root = os.path.normpath(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))); raw = os.path.join(root, 'SourceArt', 'Audio', '_raw'); table = json.load(open(os.path.join(root, 'Content', 'Data', 'sounds.json'), encoding='utf8')); want = sys.argv[1] if len(sys.argv) > 1 else ''
rows = {f: (s, i) for s in table['sounds'] for i, f in enumerate(s['files'])}; T = unreal.SoundAssetCompressionType; tasks = []
for f in sorted(rows):
    p = os.path.join(raw, f + '.wav')
    a = os.path.join(root, 'Content', 'Sunset', 'Audio', f + '.uasset')
    if not os.path.exists(p) or (os.path.exists(a) and os.path.getmtime(a) > os.path.getmtime(p) if want == 'new' else want not in f): continue
    t = unreal.AssetImportTask(); t.filename = p; t.destination_path = '/Game/Sunset/Audio'; t.destination_name = f; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = False; t.factory = unreal.SoundFactory(); tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks); done = bad = 0
for t in tasks:
    f = t.destination_name; s, i = rows[f]; w = unreal.load_asset('/Game/Sunset/Audio/' + f)
    if not isinstance(w, unreal.SoundWave): unreal.log_error('not imported: ' + f); bad += 1; continue
    codec = T.PCM if s['loop'] and s['bus'] != 'music' else T.BINK_AUDIO if s['seconds'][i] > 13 else T.ADPCM
    w.set_editor_property('looping', s['loop']); w.set_editor_property('sound_asset_compression_type', codec); w.set_editor_property('compression_quality', 80); w.set_editor_property('loading_behavior', unreal.SoundWaveLoadingBehavior.RETAIN_ON_LOAD if not s['loop'] and s['seconds'][i] < 4 else unreal.SoundWaveLoadingBehavior.PRIME_ON_LOAD)
    if s['loop']: w.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
    unreal.EditorAssetLibrary.save_loaded_asset(w, False); done += 1
unreal.log(f'[audio] {done} sounds imported, {bad} failed')
if want in ('', 'new') and os.path.exists(os.path.join(root, 'Content', 'Data', 'voices.json')):       # the spoken lines in the same turn
    p = os.path.join(root, 'Tools', 'audio', 'import_voices.py'); exec(compile(open(p, encoding='utf8').read(), p, 'exec'))
