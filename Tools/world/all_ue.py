"""Editor Python: several steps in one Unreal start, because every start waits for its turn in the queue.
bash Tools/world/py.sh Tools/world/all_ue.py <step> ...      steps: textures[=word,word] masters=<M_..> instances models=<id>,<id> stems ground level check=editor      e.g. textures instances models=ad_wall,ad_roof ground level"""
import os, runpy, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); import unreal
FILES = dict(textures="../art/tech/textures_ue.py", instances="../art/tech/instances_ue.py", models="../art/tech/import_models.py", stems="stem_collision.py", ground="ground_ue.py", level="build_level.py", masters="../art/tech/masters_ue.py", check="check_game.py")
steps = sys.argv[1:]; q = os.path.normpath(HERE + "/../../Saved/world_steps.txt")
if os.path.exists(q): steps = open(q).read().split(); os.remove(q); unreal.log(f"WORLD steps from the file: {steps}")      # changes the work of a job that already waits in the queue
for a in steps:
    n, _, w = a.partition("="); t = time.time(); f = os.path.normpath(os.path.join(HERE, FILES[n])).replace("\\", "/"); sys.argv = [f] + [x for x in w.split(",") if x]; sys.path[:0] = [os.path.dirname(f)]
    try: runpy.run_path(f, run_name="__main__"); unreal.log(f"WORLD step {a}: ok, {time.time() - t:.0f} s")
    except (Exception, SystemExit) as e:
        unreal.log_error(f"WORLD step {a} failed: {type(e).__name__} {e}"); [unreal.log_error("WORLD " + q) for q in traceback.format_exc().splitlines()[-6:]]
        if n in ("ground", "level"): break
