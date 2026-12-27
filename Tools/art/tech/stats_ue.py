"""Editor Python with GPU: instruction counts of the masters.   Tools/ue.sh pygpu Tools/art/tech/stats_ue.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_lib import *
for p in sorted(EAL.list_assets(MAT, recursive=False)) + [f"{MAT}/MI/{n}" for n in ("Asphalt_Worn", "Stucco_Pink", "Trim_White", "Glass_Window")]:
    m = unreal.load_asset(p.split(".")[0])
    if isinstance(m, (unreal.Material, unreal.MaterialInstanceConstant)):
        try: s = MEL.get_statistics(m); log("STAT", m.get_name(), "pixel", s.num_pixel_shader_instructions, "vertex", s.num_vertex_shader_instructions, "samplers", s.num_samplers, "texture samples", s.num_pixel_texture_samples)
        except Exception as e: log("STAT", m.get_name(), e)
