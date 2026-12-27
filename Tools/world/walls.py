"""Where is an empty piece of wall? Looks at every building model straight from its four sides (a depth picture, 10 cm per cell) and finds flat rectangles without windows, pipes and ledges.
Used by dress_ads.py for posters, boards, the mural, graffiti and dirt.   $PY Tools/world/walls.py [ids]  prints what it finds. Results are kept in Saved/env/walls.pkl."""
import json, os, pickle, sys
import numpy as np
from numba import njit
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/"); CACHE = ROOT + "/Saved/env/walls.pkl"; CELL = .1
SIDES = dict(front=((1, 0), (0, -1)), back=((-1, 0), (0, 1)), left=((0, 1), (1, 0)), right=((0, -1), (-1, 0)))      # outward normal, direction to the right for somebody who looks at the wall (Blender axes: x front, y left)
WALLISH = ("Stucco", "Brick", "Concrete", "Plaster", "Metal_Corr", "Corrugated", "Wall", "Render", "Paint", "Siding", "Board", "Svc_Wall", "Coral", "Trim_White")


@njit(cache=True)
def raster(P, M, w, h, D, I):
    for k in range(P.shape[0]):
        x0, y0, d0 = P[k, 0]; x1, y1, d1 = P[k, 1]; x2, y2, d2 = P[k, 2]; A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(A) < 1e-9: continue
        for j in range(max(0, int(np.ceil(min(y0, y1, y2) - .5))), min(h - 1, int(np.floor(max(y0, y1, y2) - .5))) + 1):
            for i in range(max(0, int(np.ceil(min(x0, x1, x2) - .5))), min(w - 1, int(np.floor(max(x0, x1, x2) - .5))) + 1):
                x, y = i + .5, j + .5; b = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / A; c = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / A
                if b < -1e-6 or c < -1e-6 or b + c > 1 + 1e-6: continue
                d = d0 + b * (d1 - d0) + c * (d2 - d0)
                if d > D[j, i]: D[j, i] = d; I[j, i] = M[k]


def scan(path):
    import trimesh
    s = trimesh.load(path, force="scene"); V, M, names = [], [], []
    for n in s.graph.nodes_geometry:
        T, g = s.graph[n]; m = s.geometry[g]; nm = getattr(getattr(m.visual, "material", None), "name", None) or g; names.append(nm); P = trimesh.transform_points(m.vertices, T)[m.faces]; V.append(np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)); M.append(np.full(len(P), len(names) - 1, np.int32))
    V, M = np.concatenate(V), np.concatenate(M); top = V[..., 2].max(); out = dict(names=names, sides={})
    for k, (n, t) in SIDES.items():
        u, d, z = V[..., 0] * t[0] + V[..., 1] * t[1], V[..., 0] * n[0] + V[..., 1] * n[1], V[..., 2]; u0 = u.min(); w, h = int((u.max() - u0) / CELL) + 1, int(top / CELL) + 1
        D, I = np.full((h, w), -1e9), np.full((h, w), -1, np.int32); raster(np.stack([(u - u0) / CELL, z / CELL, d], -1).astype(np.float64), M, w, h, D, I); out["sides"][k] = (float(u0), D.astype(np.float32), I)
    # roof seen from above, for boards that stand on it
    x0, y0 = V[..., 0].min(), V[..., 1].min(); w, h = int((V[..., 0].max() - x0) / .25) + 1, int((V[..., 1].max() - y0) / .25) + 1; D, I = np.full((h, w), -1e9), np.full((h, w), -1, np.int32); raster(np.stack([(V[..., 0] - x0) / .25, (V[..., 1] - y0) / .25, V[..., 2]], -1).astype(np.float64), M, w, h, D, I); out["roof"] = (float(x0), float(y0), D.astype(np.float32), I); return out


_all = None
def wall(mesh):
    global _all
    p = f"{ROOT}/SourceArt/Models/buildings/{mesh}.glb"; t = os.path.getmtime(p)
    if _all is None: _all = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else {}
    if _all.get(mesh, (0,))[0] != t: _all[mesh] = (t, scan(p)); os.makedirs(os.path.dirname(CACHE), exist_ok=True); pickle.dump(_all, open(CACHE, "wb"))
    return _all[mesh][1]


def spots(mesh, side, w, h, z0=.3, z1=99, step=.3, tol=.03, wallish=WALLISH):
    """Free flat rectangles w x h metres with the lower edge between z0 and z1 - h: list of (u, z, d, material): middle to the right, lower edge, distance from the origin along the outward normal."""
    q = wall(mesh); u0, D, I = q["sides"][side]; H, W = D.shape; ok = np.array([n.startswith(wallish) or any(x in n for x in wallish) and not n.startswith(("Glass", "Sign")) for n in q["names"]] + [False])[I]; cw, ch = int(round(w / CELL)), int(round(h / CELL)); out = []
    if cw >= W or ch >= H or not ok.any(): return out
    vals, cnt = np.unique(np.round(D[ok] / .04).astype(int), return_counts=True); used = []
    for v in vals[np.argsort(-cnt)][:14]:
        if any(abs(v - e) <= 1 for e in used): continue
        used.append(v); m = ok & (np.abs(D - v * .04) < tol + .02); S = np.pad(np.cumsum(np.cumsum(m, 0), 1), ((1, 0), (1, 0))); F = S[ch:, cw:] - S[:-ch, cw:] - S[ch:, :-cw] + S[:-ch, :-cw]
        for j in range(int(z0 / CELL), min(F.shape[0], int((z1 - h) / CELL) + 1), max(1, int(step / CELL))):
            for i in range(0, F.shape[1], max(1, int(step / CELL))):
                if F[j, i] >= cw * ch * .998: c = D[j:j + ch, i:i + cw]; out.append((u0 + (i + cw / 2) * CELL, j * CELL, float(np.percentile(c, 99)), q["names"][I[j + ch // 2, i + cw // 2]]))
    return out


if __name__ == "__main__":
    B = json.load(open(ROOT + "/Tools/city/buildings.json", encoding="utf-8")); ids = sys.argv[1:] or [k for k in B if k[0] != "_"]
    for m in ids:
        if not os.path.exists(f"{ROOT}/SourceArt/Models/buildings/{m}.glb"): continue
        r = {}
        for s in SIDES:
            big = next((f"{w}x{h}" for w, h in ((16, 8), (12, 6), (10, 5), (8, 4), (6, 3), (4, 2), (2, 1.5), (1, 1.5)) if spots(m, s, w, h)), "-"); r[s] = (big, len(spots(m, s, 1, 1.5, .5, 2.6)))
        print(m, r, flush=True)
