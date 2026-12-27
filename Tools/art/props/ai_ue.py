"""Editor Python: simple collision of the AI made props as boxes, from "solid" in SourceArt/Models/props/<id>.json (written by clean_ai.py). Run after import_models.py.   Tools/ue.sh py Tools/art/props/ai_ue.py [id ...]"""
import glob, json, os, sys, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); ids = [a for a in sys.argv[1:] if a[0] != "-"]; V = unreal.Vector
for f in sorted(glob.glob(ROOT + "/SourceArt/Models/props/*.json")):
    i = os.path.basename(f)[:-5]; j = json.load(open(f, encoding="utf-8")); q = f"/Game/Sunset/Props/SM_{i}"
    if "ai" not in j or (ids and i not in ids) or not unreal.EditorAssetLibrary.does_asset_exist(q): continue
    m = unreal.load_asset(q); b = m.get_editor_property("body_setup"); ok = True
    if j.get("solid"):
        g = b.get_editor_property("agg_geom"); L = []
        for cx, cy, cz, sx, sy, sz in j["solid"]:
            e = unreal.KBoxElem(); [e.set_editor_property(k, v) for k, v in dict(center=V(cx * 100, -cy * 100, cz * 100), x=sx * 100, y=sy * 100, z=sz * 100).items()]; L.append(e)
        [g.set_editor_property(k, []) for k in ("convex_elems", "sphere_elems", "sphyl_elems")]; g.set_editor_property("box_elems", L); b.set_editor_property("agg_geom", g); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT); m.modify(); ok = unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    g = m.get_editor_property("body_setup").get_editor_property("agg_geom"); B = m.get_bounding_box(); s = B.max - B.min; mats = [str(x.get_editor_property("material_interface").get_name()) if x.get_editor_property("material_interface") else "NONE" for x in m.get_editor_property("static_materials")]
    unreal.log(f"AIPROP {i}: {m.get_num_nanite_triangles()} tris, {s.x / 100:.2f} x {s.y / 100:.2f} x {s.z / 100:.2f} m, floor {B.min.z:.1f}, boxes {len(g.get_editor_property('box_elems'))}, hulls {len(g.get_editor_property('convex_elems'))}, {mats}, saved {ok}")
