"""Editor Python: writes the speed flags of flags.json into the map and the meshes. Run it again after every Tools/world/build_level.py, which makes the map new.
Tools/perf/audit.sh apply_ue.py          (light lane, about 40 s; the map must not be open elsewhere)
Tools/perf/audit.sh apply_ue.py dry      only prints what would change"""
import fnmatch, json, os, sys, time, unreal
HERE = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(HERE + "/flags.json", encoding="utf-8")); DRY = "dry" in sys.argv
les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem); assert les.load_level("/Game/Maps/SantaVela"); n = {}
for a in eas.get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m = c.static_mesh
        if not m: continue
        for rule in F["level"]:
            if not fnmatch.fnmatchcase(m.get_name(), rule["mesh"]): continue
            for k, v in rule["set"].items():
                if c.get_editor_property(k) != v: n[rule["mesh"] + " " + k] = n.get(rule["mesh"] + " " + k, 0) + 1; DRY or c.set_editor_property(k, v)
for k, v in n.items(): unreal.log(f"PERF {k}: {v} components")
if n and not DRY:
    for i in range(12):
        if les.save_current_level(): unreal.log("PERF map saved"); break
        time.sleep(5)
    else: unreal.log_error("PERF the map could not be saved")
else: unreal.log("PERF nothing to change" if not n else "PERF dry run")
