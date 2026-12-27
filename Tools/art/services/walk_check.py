"""Can a person walk from the street to every marked point?   $PY Tools/art/services/walk_check.py [ids]
Rasters everything between knee and head height on a 5 cm grid, grows it by the body radius and floods from outside the door. Writes a small plan picture per building to Saved/services/walk/."""
import json, os, sys
import numpy as np, trimesh
from scipy import ndimage as nd
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); C, RAD = .05, .36; OUT = ROOT + "/Saved/services/walk"; os.makedirs(OUT, exist_ok=True)
for i in sys.argv[1:] or ["garage_lola", "dealer_halcyon", "police_hq", "market_super", "clothes_store", "diner_pelican", "gas_station"]:
    s = trimesh.load(f"{ROOT}/SourceArt/Models/buildings/{i}.glb", force="scene"); P = []
    for g in s.dump(): T = g.triangles; P.append(np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1))          # glTF y up -> x, y, z
    T = np.concatenate(P); d = json.load(open(f"{ROOT}/SourceArt/Models/buildings/{i}.json")); lo, hi = T[..., 2].min(1), T[..., 2].max(1); T = T[(hi > .28) & (lo < 1.85)]
    x0, y0 = T[..., 0].min() - 2, T[..., 1].min() - 2; n, m = int((T[..., 0].max() + 2 - x0) / C), int((T[..., 1].max() + 2 - y0) / C); G = np.zeros((n, m), bool)
    e = np.maximum(np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 0], axis=1)); e = np.maximum(e, np.linalg.norm(T[:, 2] - T[:, 1], axis=1))
    for k in range(1, 12):                                                                                     # sample every triangle finely enough
        q = 2**k; sel = T[(e <= C * .8 * q) & (e > C * .8 * q / 2)] if k > 1 else T[e <= C * .8 * q]
        if not len(sel): continue
        a, b = np.meshgrid(np.arange(q + 1) / q, np.arange(q + 1) / q); w = a + b <= 1.0001; a, b = a[w], b[w]
        for c in np.array_split(sel, max(1, len(sel) * len(a) // 4000000)):
            p = c[:, None, 0] * (1 - a - b)[None, :, None] + c[:, None, 1] * a[None, :, None] + c[:, None, 2] * b[None, :, None]; p = p.reshape(-1, 3); p = p[(p[:, 2] > .28) & (p[:, 2] < 1.85)]; G[((p[:, 0] - x0) / C).astype(int), ((p[:, 1] - y0) / C).astype(int)] = True
    big = T[e > C * .8 * 2048]; r = int(RAD / C); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; B = nd.binary_dilation(G, xx * xx + yy * yy <= r * r); L, _ = nd.label(~B); q = lambda p: (int((p[0] - x0) / C), int((p[1] - y0) / C)); dr = d["points"]["door"]; out = L[2, 2]
    a = q(dr); ok = lambda p: L[max(0, p[0] - 9):p[0] + 10, max(0, p[1] - 9):p[1] + 10]; far = [k_ for k_, p in d["points"].items() if not (ok(q(p)) == out).any()]; print(f"{i}: {len(d['points'])} points, not reachable: {far or 'none'}", f"({len(big)} very long triangles not sampled)" if len(big) else "")
    im = np.full((n, m, 3), 255, np.uint8); im[B] = (200, 200, 210); im[(L != out) & ~B] = (255, 170, 170); im[G] = (40, 40, 60)
    for p in d["points"].values(): a, b = q(p); im[a - 2:a + 3, b - 2:b + 3] = (230, 90, 0)
    Image.fromarray(im[::-1]).save(f"{OUT}/{i}.png")
