"""Unreal editor Python: imports the Kimodo clips (SourceArt/Animations/kimodo/clips) as /Game/Sunset/Characters/Anims/A_<Name>. Where a first version exists, it is kept as A_<Name>_Old (built again from SourceArt/Animations/clips).
Run: Tools/ue.sh py Tools/art/anims2/import_ue2.py [Name ...] [-noold]"""
import glob, os, sys, traceback, unreal
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); F0 = HERE + "/../anims/import_ue.py"; src = open(F0, encoding="utf-8").read(); RENAME = {}
src = src.replace('name, F, B = h["name"]', 'name, F, B = RENAME.get(path, h["name"])'); assert "RENAME" in src; src = src[:src.index("want = [")]
G = {"__file__": os.path.abspath(F0), "__name__": "imp", "RENAME": RENAME}; exec(compile(src, F0, "exec"), G); one = G["one"]; EAL = unreal.EditorAssetLibrary; D = "/Game/Sunset/Characters/Anims"
A = HERE + "/../../../SourceArt/Animations/"; want = [x for x in sys.argv[1:] if not x.startswith("-")]; bad = 0
for p in sorted(glob.glob(A + "kimodo/clips/A_*.anim.gz")):
    p = p.replace("\\", "/"); n = os.path.basename(p)[2:-8]; old = A + f"clips/A_{n}.anim.gz"
    if want and n not in want: continue
    try:
        if os.path.exists(old) and "-noold" not in sys.argv and not EAL.does_asset_exist(f"{D}/A_{n}_Old"): RENAME[old] = f"A_{n}_Old"; one(old)
        one(p); f = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + f"Sunset/Characters/Anims/A_{n}.uasset"; import time; fresh = os.path.exists(f) and time.time() - os.path.getmtime(f) < 120; bad += not fresh; unreal.log(f"ANIMS file {n} {'written' if fresh else 'NOT WRITTEN (in use?)'}")
    except Exception: bad += 1; unreal.log_error("ANIMS failed " + p + traceback.format_exc())
for n in ("A_Walk_Old",):                                               # wrong name of a first try (sounds like an old version): now A_Walk_Elder
    if EAL.does_asset_exist(f"{D}/{n}"): unreal.log(f"ANIMS removed {n} {EAL.delete_asset(D + '/' + n)}")
unreal.log(f"ANIMS import2 done, problems {bad}")
