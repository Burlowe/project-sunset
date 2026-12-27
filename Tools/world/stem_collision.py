"""Trees, palms, lamps and masts: people and cars must only meet the stem, not a hull round crown or arm.
1) $PY Tools/world/stem_collision.py            measures the GLB files -> SourceArt/Models/stem_collision.json
2) Tools/ue.sh py Tools/world/stem_collision.py  puts the boxes on the Unreal meshes (run again after an import)"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); DATA = os.path.join(ROOT, "SourceArt/Models/stem_collision.json")   # works in the commandlet: no editor subsystem is used
try: import unreal
except ImportError: unreal = None


def measure():
    import glob, re, numpy as np, trimesh
    hint = dict(re.findall(r"^\| `([a-z0-9_]+)` \|(?:[^|]*\|){3} *([a-z]+) *\|", open(ROOT + "/SourceArt/Models/PROPS.md", encoding="utf-8").read(), re.M)); out = {}
    for f in sorted(glob.glob(ROOT + "/SourceArt/Models/props/*.glb")):
        i = os.path.basename(f)[:-4]
        if i.endswith("__glass") or hint.get(i) not in ("hull", "box"): continue
        s = trimesh.load(f, force="scene"); g = s.to_geometry(); P = g.vertices
        x, y, z = P[:, 0], -P[:, 2], P[:, 1]                                    # glTF is Y up; back to Blender axes
        top = z.max()
        if top < 2.6: continue
        cuts = [trimesh.intersections.mesh_plane(g, [0, 1, 0], [0, h, 0]).reshape(-1, 3) for h in np.linspace(.25, min(2.1, top * .45), 5)]; Q = np.concatenate(cuts)
        if not len(Q): print("govde bulunamadi", i); continue
        a, b = np.percentile(Q[:, 0], [2, 98]), np.percentile(-Q[:, 2], [2, 98]); w = np.array([a[1] - a[0], b[1] - b[0]]); full = np.array([np.ptp(x), np.ptp(y)])
        if (full > np.maximum(w * 1.5, w + .5)).any(): out[i] = dict(c=[round(float(a.mean()), 3), round(float(-b.mean()), 3)], s=[round(float(max(.12, w[0])), 3), round(float(max(.12, w[1])), 3)], h=round(float(min(top, 5.0)), 2), full=[round(float(v), 2) for v in full])
    json.dump(out, open(DATA, "w"), indent=0); [print(k, "govde", v["s"], "tamami", v["full"]) for k, v in out.items()]; print(len(out), "model")


def apply(only=None):
    D = json.load(open(DATA)); n = 0
    for i, d in D.items():
        q = f"/Game/Sunset/Props/SM_{i}"
        if only and i not in only or not unreal.EditorAssetLibrary.does_asset_exist(q): continue
        m = unreal.load_asset(q); b = m.get_editor_property("body_setup"); g = b.get_editor_property("agg_geom"); e = unreal.KBoxElem()
        for k, v in dict(center=unreal.Vector(d["c"][0] * 100, d["c"][1] * 100, d["h"] * 50), x=d["s"][0] * 100, y=d["s"][1] * 100, z=d["h"] * 100).items(): e.set_editor_property(k, v)
        [g.set_editor_property(k, []) for k in ("convex_elems", "sphere_elems", "sphyl_elems")]; g.set_editor_property("box_elems", [e]); b.set_editor_property("agg_geom", g); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT); m.modify(); ok = unreal.EditorAssetLibrary.save_loaded_asset(m, False); n += ok
        r = m.get_editor_property("body_setup").get_editor_property("agg_geom"); unreal.log(f"STEM {i}: kutu {len(r.get_editor_property('box_elems'))}, kabuk {len(r.get_editor_property('convex_elems'))}, kayit {ok}")
    unreal.log(f"STEM toplam {n} / {len(D)}")


if __name__ == "__main__": apply(set(sys.argv[1:]) or None) if unreal else measure()
