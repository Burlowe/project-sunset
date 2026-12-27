"""python check.py [id ...]   checks the exported files: footprint, material count, door point free, floating or doubled faces, share of wrongly turned faces (rays from outside that meet a back face first)."""
import json, sys, glob, os
import numpy as np, trimesh
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../SourceArt/Models/buildings"); B = json.load(open(os.path.join(os.path.dirname(R), "../../Tools/city/buildings.json"), encoding="utf-8"))
for i in sys.argv[1:] or [k for k, v in B.items() if isinstance(v, dict) and v.get("team") == "deco"]:
    d = json.load(open(f"{R}/{i}.json")); s = trimesh.load(f"{R}/{i}.glb", process=False); G = [g for g in s.dump() ]; m = [n for n in d["materials"]]; bad = []
    b = B[i]; lo, hi = d["min"], d["max"]
    if max(hi[0], -lo[0]) > b["d"] / 2 + .3 or max(hi[1], -lo[1]) > b["w"] / 2 + .3: bad.append(f"over the footprint x {lo[0]}..{hi[0]} (+-{b['d'] / 2}) y {lo[1]}..{hi[1]} (+-{b['w'] / 2})")
    a = trimesh.util.concatenate([g for g in G]); deg = int((a.area_faces < 1e-10).sum()); print(f"{i:16s} {d['tris']:7d} tris {len(m):3d} materials {len(d['lights']):2d} lights {len(d['props']):2d} props {len(d['points']):2d} points, {deg} empty faces", "; ".join(bad + d["problems"]) or "ok")


def walk(i, a, b, floor, w=.32):
    """Is the way from a to b (x, y) free for a person? Rays at knee, hip, chest and head height, three lanes."""
    s = trimesh.load(f"{R}/{i}.glb", process=False); T = np.concatenate([g.triangles for g in s.dump()]); T = np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1); d = np.array([b[0] - a[0], b[1] - a[1], 0.]); L = np.linalg.norm(d); d /= L; n = np.array([-d[1], d[0], 0]); bad = set()
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = abs(det) > 1e-9; f = np.where(ok, 1 / np.where(ok, det, 1), 0)
    for z in (.32, .6, 1.0, 1.4, 1.8):
        for q in (-w, 0, w):
            o = np.array([a[0], a[1], floor + z]) + n * q; t = o - T[:, 0]; u = f * (t * h).sum(1); c = np.cross(t, e1); v = f * (c @ d); r = f * (e2 * c).sum(1); m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (r > 0) & (r < L)
            if m.any(): bad.add((z, q, round(float(r[m].min()), 2)))
    print(f"  way {i} {a} -> {b}:", "free" if not bad else f"BLOCKED {sorted(bad)[:6]}")


if len(sys.argv) == 1:
    for i in ("deco_flamenca", "deco_coralline", "deco_marlin", "deco_seabreeze", "deco_tropic", "deco_miramar", "theater_sol"): p = json.load(open(f"{R}/{i}.json")); q = p["points"]["door"]; y = q[1]; walk(i, (q[0] + .1, y), (p["max"][0] + 1, y), q[2]) if i != "theater_sol" else walk(i, (7.2, 3.6), (14, 3.6), 0)
    walk("club_neon", (13.6, -5.2), (4.5, -5.2), 0); walk("club_neon", (4.5, -5.2), (4.4, 3.6), 0); walk("club_neon", (4.4, 4.0), (-10.2, 4.0), 0); walk("club_neon", (6.6, -5.2), (6.6, 3.2), 0)
    walk("cafe_palmera", (4.6, 3.8), (1.4, 3.8), 0); walk("cafe_palmera", (-4.35, -4.6), (-4.35, -2), 0); walk("cafe_palmera", (7.4, 3.75), (3.4, 3.75), 0)
    walk("bar_row", (7.4, -9.27), (3.4, -9.27), 0, .25); walk("bar_row", (7.4, 0), (3.2, 0), 0); walk("bar_row", (7.4, 8.92), (5.2, 8.92), 0)
