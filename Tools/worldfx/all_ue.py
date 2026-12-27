"""Editor Python: builds every asset under /Game/Sunset/World.  Tools/ue.sh py Tools/worldfx/all_ue.py [mpc tex mesh] [M_Name ...]   (textures.py must have run before)"""
import os, runpy, sys
H = os.path.dirname(os.path.abspath(__file__)); args = sys.argv[1:]; parts = [a for a in args if a in ("mpc", "tex", "mesh")]; mats = [a for a in args if a not in parts]
if parts or not args: sys.argv = ["assets"] + parts; runpy.run_path(H + "/assets_ue.py", run_name="__main__")
if mats or not args or "mats" in args: sys.argv = ["materials"] + [m for m in mats if m != "mats"]; runpy.run_path(H + "/materials_ue.py", run_name="__main__")
