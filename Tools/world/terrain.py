"""Beach, dunes, sea floor and the rocky ends of the island as one bent grid.   $PY Tools/world/terrain.py   -> SourceArt/Models/ground/shore.glb, shore.json"""
import json, sys
from plan import *
from glb import Glb

span = lambda *a: np.array([v for lo, hi, st in a for v in np.linspace(lo, hi, max(1, round((hi - lo) / st)) + 1)[:-1]] + [a[-1][1]])
XE = span((-800, -400, 32), (-400, -372, 6), (-372, OUT[0], 2.0), (OUT[0], OUT[1], 1.9), (OUT[1], 372, 2.0), (372, 400, 6), (400, 800, 32)); YE = span((-930, -400, 36), (-400, -345, 7), (-345, PROM0, 1.6), (PROM0, WALL, 2.6), (WALL, 300, 3), (300, 330, 6), (330, 800, 36))
RX, RY = np.meshgrid(XE, YE, indexing="ij"); WX, WY = RX + 7 * np.sin(np.pi * (RY + 180) / 442), RY - 17 * np.cos(np.pi * np.clip(RX, -540, 540) / 540) * (1 - .65 * np.clip((RY + 270) / 560, 0, 1)); Z, wild, rock, rip, tr = land(WX, WY)
hole = lambda i, j: (RX[i, j] >= OUT[0] - .01) & (RX[i, j] <= OUT[1] + .01) & (RY[i, j] >= PROM0 - .01) & (RY[i, j] <= WALL + .01)
e = .5; f = lambda x, y: land(x, y)[0]; gx, gy = (f(WX + e, WY) - f(WX - e, WY)) / (2 * e), (f(WX, WY + e) - f(WX, WY - e)) / (2 * e); N = np.stack([-gx, -gy, np.ones_like(gx)], 2); N /= np.linalg.norm(N, axis=2)[:, :, None]
n, m = RX.shape; I = np.arange(n * m).reshape(n, m); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); cut = hole(i, j) & hole(i + 1, j + 1); i, j = i[~cut], j[~cut]
a, b, c, d = I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]; flip = np.abs(Z.ravel()[a] - Z.ravel()[c]) > np.abs(Z.ravel()[b] - Z.ravel()[d]); T = np.concatenate([np.where(flip[:, None], np.stack([a, d, b], 1), np.stack([a, c, b], 1)), np.where(flip[:, None], np.stack([b, d, c], 1), np.stack([a, d, c], 1))])
P = np.stack([WX, WY, Z], 2).reshape(-1, 3); N = N.reshape(-1, 3); K = np.stack([wild, rock, rip, tr], 2).reshape(-1, 4); UV = P[:, [1, 0]]; C = P[T].mean(1); g = K[T].mean(1); surf = np.where((g[:, 0] > .45) & (g[:, 0] > g[:, 1]), "grass", np.where(g[:, 1] > .5, "concrete", "sand")); cell = np.stack([np.floor(C[:, 0] / 128), np.floor(C[:, 1] / 128)], 1).astype(int); far = (np.abs(C[:, 0]) > 420) | (C[:, 1] < -420) | (C[:, 1] > 340); G = Glb(); info = []
print("height range", Z.min().round(2), Z.max().round(2), "at the promenade edge", np.abs(Z[(np.abs(RY - PROM0) < .01) & (np.abs(RX) < 250)]).max().round(3))
for key in [("far",)] + sorted({tuple(q) for q in cell[~far]}):
    base = far if key[0] == "far" else (~far) & (cell == key).all(1)
    for sf in (["sand"] if key[0] == "far" else sorted(set(surf[base]))):
        q = base if key[0] == "far" else base & (surf == sf)
        if not q.any(): continue
        u, inv = np.unique(T[q], return_inverse=True); name = "SM_S_far_sand" if key[0] == "far" else f"SM_S_{key[0] + 9:02d}_{key[1] + 9:02d}_{sf}"; G.mesh(name, [dict(mat="Shore", P=P[u], N=N[u], uv=UV[u], uv1=UV[u] * 0, col=K[u], T=inv.reshape(-1, 3))]); info.append(dict(name=name, surface=sf, tris=int(q.sum()), materials=["Shore"]))
G.save(ROOT + "/SourceArt/Models/ground/shore.glb"); json.dump(dict(meshes=info), open(ROOT + "/SourceArt/Models/ground/shore.json", "w"), indent=0); print(len(T), "triangles", len(info), "meshes")
if "--debug" in sys.argv:
    import cv2
    H, Wd = 760, 1000; yy, xx = np.meshgrid(np.linspace(-345, -180, 1100), np.linspace(380, -380, 1300)); z, w, r, p, t = land(xx, yy); col = np.stack([z * 40 + 110, w * 200 + 40, r * 200 + 40], 2); lit = np.clip(.5 + 2.2 * (np.gradient(z, axis=1)), 0, 1); cv2.imwrite(sys.argv[-1], np.clip(np.stack([lit * 255 * (1 - .5 * w), lit * 255, lit * 255 * (1 - .4 * r)], 2), 0, 255).astype(np.uint8))
