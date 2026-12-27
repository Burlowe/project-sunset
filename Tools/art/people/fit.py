"""Fits the AI clothing over the MetaHuman body and prepares everything build.py needs.   python fit.py <id>[,<id>..] [--view]
1 register the raw clothing mesh on the body (the green skin of the mannequin shows where body = mesh)   2 cut the green away   3 hide the covered body   4 skin weights
5 textures: clothes (front and back picture projected, AI colour in between), skin (face + body + eyes + stubble, brows, hair roots), hair atlas.   Result: _raw/fit/<id>.npz + SourceArt/Characters/Textures/<id>_*.png
Space: metres, looks to -Y, left is +X, Z up."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import json, os, sys, time, numpy as np, cv2, trimesh, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ras import raster, sample, view, vnormals, rd, wr
ROOT = SUNSET_ROOT + "/SourceArt/"; RAW = ROOT + "Characters/_raw/"; CAST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cast.json"), encoding="utf-8"))
T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.1f}]", *a, flush=True)


def cast(i): c = CAST[i]; return {**CAST[c["like"]], **c} if "like" in c else c


def surf(V, F, step=.004, seed=1):
    """Even points on a surface: position, normal, face, barycentric."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); A = np.linalg.norm(n, axis=1) / 2; k = np.maximum(1, np.round(A / step**2)).astype(int); f = np.repeat(np.arange(len(F)), k); r = np.random.default_rng(seed).random((len(f), 2)); s = np.sqrt(r[:, 0])
    w = np.stack([1 - s, s * (1 - r[:, 1]), s * r[:, 1]], 1); return (V[F[f]] * w[..., None]).sum(1), (n / np.maximum(A[:, None] * 2, 1e-12))[f], f, w


def weld(V, tol=1e-5): _, i, inv = np.unique(np.round(V / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True); return V[i], inv.ravel()


def skin_faces(D, part, lod):
    k = f"{part}{lod}_"; m = [str(x) for x in D[k + "mats"]]; keep = [i for i, s in enumerate(m) if s.startswith("head_shader") or s.startswith("body_shader")]; return np.isin(D[k + "MI"], keep)


def load_body(preset): return dict(np.load(RAW + f"npz/{preset}.npz"))


def load_cloth(i):
    s = trimesh.load(RAW + f"cloth/{i}.glb", process=False); g = list(s.geometry.values())[0] if hasattr(s, "geometry") else s; M = s.graph.get(list(s.graph.nodes_geometry)[0])[0] if hasattr(s, "graph") else np.eye(4)
    V = np.asarray(g.vertices) @ M[:3, :3].T + M[:3, 3]; F = np.asarray(g.faces); UV = np.asarray(g.visual.uv)[F]; m = g.visual.material; img = lambda x: None if x is None else cv2.cvtColor(np.asarray(x.convert("RGB")), cv2.COLOR_RGB2BGR)
    W, inv = weld(V, 1e-5); F = inv[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return W, F[ok], UV[ok], img(m.baseColorTexture), img(m.normalTexture), img(m.metallicRoughnessTexture)


REF, REFV = [None], [.6]


def green_ref(i, preset):
    """The mannequin's own green in this picture (hue in degrees), measured on the face."""
    im = rd(ROOT + f"ComfyUI/people/{i}.png"); cam = json.load(open(ROOT + f"ComfyUI/people/body/{preset}.json")); R = len(im); f = R / 2 / np.tan(np.radians(cam["fov"] / 2)); y = int(R / 2 - f * (cam["hi"][2] - .17 - cam["height"]) / cam["dist"]); h = cv2.cvtColor(im[y - 25:y + 45, R // 2 - 35:R // 2 + 35].astype(np.float32) / 255, cv2.COLOR_BGR2HSV); REF[0] = float(np.median(h[..., 0])); REFV[0] = float(np.median(h[..., 2])); log(f"  mannequin hue {REF[0]:.0f}, saturation {np.median(h[..., 1]):.2f}")


def green(c):
    """How much a colour (BGR 0..255) is the green of the mannequin: 0 no .. 1 yes."""
    c = np.asarray(c, np.float32); h = cv2.cvtColor(np.clip(c, 0, 255).reshape(1, -1, 3) / 255, cv2.COLOR_BGR2HSV).reshape(c.shape); d = np.abs((h[..., 0] - (REF[0] or 128) + 180) % 360 - 180); return (np.exp(-(d / 36)**4) * np.clip((h[..., 1] - .30) / .28, 0, 1) * np.clip((h[..., 2] - min(.13, .30 * REFV[0])) / min(.12, .28 * REFV[0]), 0, 1)).astype(np.float32)


def umeyama(A, B, w):
    w = w / w.sum(); ma, mb = (A * w[:, None]).sum(0), (B * w[:, None]).sum(0); X, Y = A - ma, B - mb; U, S, Vt = np.linalg.svd((Y * w[:, None]).T @ X); d = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ d @ Vt; s = np.trace(np.diag(S) @ d) / (w * (X**2).sum(1)).sum(); return s, R, mb - s * R @ ma


def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(e, axis=0)


def laplacian(n, F, V=None):
    e = edges(F); w = np.ones(len(e)) if V is None else 1 / np.maximum(np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1), 1e-4); w = w / w.mean(); A = sp.coo_matrix((w, (e[:, 0], e[:, 1])), (n, n)); A = (A + A.T).tocsr(); return sp.diags(np.asarray(A.sum(1)).ravel()) - A, A


def register(V, F, g, P, N):
    """Raw mesh -> body space. P, N: points and normals of the body. Returns the positions after the similarity only, and after the soft fit."""
    base = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); best = None; hz = P[:, 2].max(); tree = cKDTree(P); isg = g > .6
    for q in range(4):
        a = np.pi / 2 * q; R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ base; X = V @ R.T; s = hz / (X[:, 2].max() - X[:, 2].min()); X = X * s; t = np.array([-(X[:, 0].max() + X[:, 0].min()) / 2, P[:, 1].mean() - X[:, 1].mean(), hz - X[:, 2].max()]); X = X + t
        for k in range(40):
            d, j = tree.query(X[isg]); lim = np.percentile(d, 85) if k < 25 else np.percentile(d, 70); w = (d <= lim).astype(float); s, R2, t2 = umeyama(X[isg], P[j], w); X = s * X @ R2.T + t2
        d, j = tree.query(X[isg]); e = np.mean(np.minimum(d, .05)); NX = vnormals(X, F)[isg]; dot = (NX * N[j]).sum(1).mean(); e -= .01 * dot; log(f"  yaw {q * 90}: mean {np.mean(d) * 1000:.1f} mm, normals {dot:.2f}")
        if best is None or e < best[0]: best = (e, X)
    X0 = best[1]; X = X0.copy(); n = len(V); L, _ = laplacian(n, F)
    for lam in (300, 100, 30, 10, 4, 2, 1, .5):
        NX = vnormals(X, F); d, j = tree.query(X, k=6); dn = (NX[:, None] * N[j]).sum(2); c = d + .03 * (1 - np.clip(dn, 0, 1)); q = c.argmin(1); r = np.arange(n); jj, dd, nn = j[r, q], d[r, q], dn[r, q]
        pl = ((P[jj] - X) * N[jj]).sum(1, keepdims=True) * N[jj]; tgt = X + (.35 * (P[jj] - X) + .65 * pl); w = np.where(isg & (nn > .3) & (dd < .06), 1.0, 0.0) * np.clip((g - .5) * 4, 0, 1)
        sd = ((X - P[jj]) * N[jj]).sum(1); inside = ~isg & (nn > .3) & (sd < .004) & (dd < .05); tgt[inside] = (X + N[jj] * (.005 - sd)[:, None])[inside]; w[inside] = .25
        D = X - X0; A = (lam * L + sp.diags(w + 1e-4)).tocsc(); lu = spl.splu(A); X = X0 + np.stack([lu.solve(w * (tgt - X0)[:, k]) for k in range(3)], 1)
    d, _ = tree.query(X[isg]); log(f"  soft fit: skin distance mean {d.mean() * 1000:.1f} mm, 95% {np.percentile(d, 95) * 1000:.1f} mm; moved mean {np.linalg.norm(X - X0, axis=1).mean() * 1000:.1f} mm"); return X0, X


def components(n, F): return connected_components(sp.coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)), directed=False)[1]


def area(V, F): return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def cut(V, F, UV, s, extra):
    """Keeps the part with s < 0, cutting triangles along s = 0. extra: list of per-vertex arrays that are carried along."""
    i = s[F] < 0; k = i.sum(1); keepF, keepUV = [F[k == 3]], [UV[k == 3]]; NV, NE = [], []; key = {}; n = len(V); ff, uu = [], []

    def pt(a, b):
        q = (min(a, b), max(a, b))
        if q not in key: t = s[a] / (s[a] - s[b]); key[q] = n + len(NV); NV.append(V[a] + t * (V[b] - V[a])); NE.append([x[a] + t * (x[b] - x[a]) for x in extra])
        return key[q]
    for f in np.where((k > 0) & (k < 3))[0]:
        v, u, m = F[f], UV[f], i[f]; poly, pu = [], []
        for e in range(3):
            a, b = e, (e + 1) % 3
            if m[a]: poly.append(v[a]); pu.append(u[a])
            if m[a] != m[b]: t = s[v[a]] / (s[v[a]] - s[v[b]]); poly.append(pt(v[a], v[b])); pu.append(u[a] + t * (u[b] - u[a]))
        for q in range(1, len(poly) - 1): ff.append([poly[0], poly[q], poly[q + 1]]); uu.append([pu[0], pu[q], pu[q + 1]])
    if ff: keepF.append(np.array(ff)); keepUV.append(np.array(uu)); V = np.vstack([V, NV]); extra = [np.concatenate([x, np.array([e[j] for e in NE])]) for j, x in enumerate(extra)]
    F, UV = np.concatenate(keepF), np.concatenate(keepUV); used = np.unique(F); m = np.full(len(V), -1); m[used] = np.arange(len(used)); return V[used], m[F], UV, [x[used] for x in extra]

_H = {}


def groom(g, lod, D):
    """Cards of a MetaHuman groom, moved from the head they were made on to this head (same topology, so the shift is known at every skin vertex)."""
    if not _H:
        for k in ("head", "head1", "head2"): h = np.load(RAW + f"npz/groom_{k}.npz"); _H[k] = (h["head_V"].astype(float), cKDTree(h["head_V"]))
    G = np.load(RAW + f"npz/groom_{g}.npz"); lods = sorted({int(k[1]) for k in G.files}); lod = min(lods, key=lambda x: (abs(x - lod), x)); V0 = G[f"L{lods[0]}G0_V"]
    k = ("head2" if V0[:, 2].max() > 1.70 else "head1") if g.startswith("Hair") else min(_H, key=lambda q: np.percentile(_H[q][1].query(V0)[0], 10)); A, tr = _H[k]; B = D["Face0_V"].astype(float); s, R, t = umeyama(A, B, np.ones(len(A))); d = B - (s * A @ R.T + t); VV, FF, UU = [], [], []; n = 0
    for q in range(4):
        if f"L{lod}G{q}_V" not in G.files: continue
        V = G[f"L{lod}G{q}_V"].astype(float); dd, j = tr.query(V, k=16); w = 1 / (dd**2 + 1e-5); w /= w.sum(1, keepdims=True); VV.append(s * V @ R.T + t + (d[j] * w[..., None]).sum(1)); FF.append(G[f"L{lod}G{q}_F"] + n); UU.append(G[f"L{lod}G{q}_UV"]); n += len(V)
    return np.vstack(VV), np.vstack(FF), np.concatenate(UU)


def tga(n, ch=None):
    from PIL import Image
    p = RAW + f"groom/{n}.tga"
    if not os.path.exists(p): return None
    a = np.asarray(Image.open(p)); return a if ch is None else a[..., ch]


def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], np.float32)                         # BGR


def depth_fit(X, F, g, VB, crotch):
    """Covered legs and torso have no skin to hold on to, so their depth drifts: brings the middle of the cloth, slice by slice, to the middle of the body."""
    X = X.copy(); zs = np.arange(X[:, 2].min() + .02, VB[:, 2].max() * .80, .025); lim = lambda z: .22 + max(0, (z - crotch)) * .0; rep = []
    for sd in (-1, 1):
        D = []
        for z in zs:
            leg = z < crotch; fx = lambda P: (np.abs(P[:, 2] - z) < .03) & ((P[:, 0] * sd > .0) if leg else True) & (np.abs(P[:, 0]) < (.30 if leg else .13)); a, b = X[fx(X)], VB[fx(VB)]
            if len(a) < 12 or len(b) < 12: D.append(np.nan); continue
            c_ = lambda P: (np.percentile(P[:, 1], 4) + np.percentile(P[:, 1], 96)) / 2; bare = g[fx(X)].mean(); D.append((c_(b) - c_(a)) * (1 if leg else .6) * (1 - bare))
        D = np.array(D); ok = np.isfinite(D); D = np.interp(zs, zs[ok], D[ok]); D = np.convolve(np.pad(D, 4, "edge"), np.ones(9) / 9, "valid"); rep.append(D); w = np.clip(.5 + X[:, 0] * sd / .06, 0, 1) if True else 1; arm = 1 - sst(np.abs(X[:, 0]), .20, .30) * (X[:, 2] > crotch * .8); X[:, 1] += np.interp(X[:, 2], zs, D) * w * arm * np.clip(1.15 - g, 0, 1) * (1 - sst(X[:, 2], zs[-1] - .10, zs[-1] + .02))
    log(f"  depth moved: legs {max(np.abs(r[zs < crotch]).max() for r in rep) * 1000:.0f} mm, torso {max(np.abs(r[zs >= crotch]).max() for r in rep) * 1000:.0f} mm"); return X


def seen(i, c, X, F, g, pic):
    """Where a picture sees the surface clearly, the picture decides between skin and cloth. Also returns the points whose skin is confirmed."""
    conf = np.zeros(len(X), bool); N = vnormals(X, F); h = REF[0]; REF[0] = pic
    for nm, sd in ((i, -1), (i + "_back", 1)):
        p = ROOT + f"ComfyUI/people/{nm}.png"
        if not os.path.exists(p) or (sd > 0 and c.get("own_back")): continue
        im = rd(p); C = Cam(c["preset"], len(im), sd); Q = C(X); ib, _, zb = raster(Q, F, C.R, C.R); fg = ground(im, ib >= 0, 13 if sd < 0 else 23); gr = green(im); er = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k))); big = (gr > .5).astype(np.uint8)
        if c.get("plants"): _, lb, st, _ = cv2.connectedComponentsWithStats(big); big = (st[lb, 4] > 6000).astype(np.uint8) * big; gr = np.where((gr > .15) & (cv2.dilate(big, np.ones((9, 9))) == 0), 0, gr)
        sure0, sure1 = er((fg > 0) & (gr < .15), 15 if sd < 0 else 31), er(big, 11 if sd < 0 else 31)
        x, y = np.clip(Q[:, 0].astype(int), 0, C.R - 1), np.clip(Q[:, 1].astype(int), 0, C.R - 1); vw = C.eye - X; vw /= np.linalg.norm(vw, axis=1, keepdims=True); see = ((N * vw).sum(1) > .3) & (Q[:, 2] < zb[y, x] + .012); a, b = see & (sure0[y, x] > 0), see & (sure1[y, x] > 0); conf |= b; g = np.where(a, 0, np.where(b, 1, g))
    REF[0] = h; return g, conf


def refine(P, F, UV, band):
    """Splits the triangles in band (1 -> 4) and closes their neighbours. P: list of point arrays."""
    e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); E, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); fl = np.zeros(len(E), bool); fl[inv[band].ravel()] = True; new = np.full(len(E), -1); n = len(P[0]); new[fl] = n + np.arange(fl.sum()); P = [np.concatenate([p, (p[E[fl, 0]] + p[E[fl, 1]]) / 2]) for p in P]
    M = new[inv]; k = (M >= 0).sum(1); OF, OU = [F[k == 0]], [UV[k == 0]]; mu = (UV + np.roll(UV, -1, 1)) / 2
    def add(c): OF.append(np.stack([x for x, _ in c], 1)); OU.append(np.stack([y for _, y in c], 1))
    q = k == 3; f, m, u, w = F[q], M[q], UV[q], mu[q]; V_ = lambda i: (f[:, i], u[:, i]); H_ = lambda i: (m[:, i], w[:, i])
    for t in ((V_(0), H_(0), H_(2)), (H_(0), V_(1), H_(1)), (H_(2), H_(1), V_(2)), (H_(0), H_(1), H_(2))): add(t)
    for r in range(3):
        o = [r, (r + 1) % 3, (r + 2) % 3]
        q = (k == 1) & (M[:, r] >= 0); f, m, u, w = F[q][:, o], M[q][:, o], UV[q][:, o], mu[q][:, o]; add((V_(0), H_(0), V_(2))); add((H_(0), V_(1), V_(2)))
        q = (k == 2) & (M[:, r] < 0); f, m, u, w = F[q][:, o], M[q][:, o], UV[q][:, o], mu[q][:, o]; add((V_(0), V_(1), H_(1))); add((V_(0), H_(1), H_(2))); add((H_(2), H_(1), V_(2)))
    return P, np.concatenate(OF).astype(int), np.concatenate(OU)


def vcol(n, F, UV, img): c = sample(img, UV).astype(float); col, cnt = np.zeros((n, 3)), np.zeros(n); [(np.add.at(col, F[:, k], c[:, k]), np.add.at(cnt, F[:, k], 1)) for k in range(3)]; return col / np.maximum(cnt, 1)[:, None]


def prepare(i):
    """Steps 1 and 2: registered and cut clothing."""
    c = cast(i); D = load_body(c["preset"]); fb, ff = skin_faces(D, "Body", 1), skin_faces(D, "Face", 1); VB = np.vstack([D["Body1_V"], D["Face1_V"]]).astype(float); FB = np.vstack([D["Body1_F"][fb], D["Face1_F"][ff] + len(D["Body1_V"])]); P, N, pf, pw = surf(VB, FB, .005)
    green_ref(i, c["preset"]); V, F, UV, bc, nm, mr = load_cloth(i); log(i, "raw", len(V), len(F), None if bc is None else bc.shape); col = np.zeros((len(V), 3)); cnt = np.zeros(len(V)); cc = sample(cv2.GaussianBlur(bc, (5, 5), 0), UV).astype(float)
    for k in range(3): np.add.at(col, F[:, k], cc[:, k]); np.add.at(cnt, F[:, k], 1)
    col /= np.maximum(cnt, 1)[:, None]; pic = REF[0]; q = cv2.cvtColor((col[None] / 255).astype(np.float32), cv2.COLOR_BGR2HSV)[0]; hd = V @ np.array([0, 1, 0]); q = q[(hd > hd.max() - .12 * np.ptp(hd)) & (q[:, 1] > .4) & (np.abs((q[:, 0] - pic + 180) % 360 - 180) < 45)]; REF[0] = float(np.median(q[:, 0])) if len(q) > 50 else pic; log(f"  hue on the mesh {REF[0]:.0f}")
    g = green(col); X0, X = register(V, F, g, P, N); X = depth_fit(X, F, g, VB, float(D["bones"][64][2, 3]) if False else .47 * VB[:, 2].max()); X = to_picture(X, F, UV, bc, g, i, c["preset"]); bl = cv2.GaussianBlur(bc, (0, 0), 1.2 * bc.shape[0] / 2048)
    for _ in range(2):                                                # smaller triangles where the cut will run
        g_ = green(vcol(len(X), F, UV, bl)); hot = (g_[F].min(1) < .5) & (g_[F].max(1) > .5); pt = np.zeros(len(X), bool); pt[F[hot]] = True; (X, X0), F, UV = refine([X, X0], F, UV, pt[F].any(1))
    V = X; g = green(vcol(len(X), F, UV, bl)); _, A = laplacian(len(X), F); deg = np.asarray(A.sum(1)).ravel(); g, conf = seen(i, c, X, F, g, pic); dB = cKDTree(P).query(X)[0]; g = g * (1 - np.where(X[:, 2] < X[:, 2].min() + .12, sst(dB, .03, .05), sst(dB, .012, .026))); s = g - .5; low = X[:, 2] < X[:, 2].min() + .085; closed = []
    for sd in (-1, 1):                                               # closed shoes: everything down there is shoe
        m = low & (X[:, 0] * sd > 0)
        if m.any() and c.get("whole_feet"): s[m] = -.5; log("  sandal kept with its foot")          # thin straps: the 3D foot stays and is painted like skin
        elif m.any() and g[m].mean() < .13: s[m] = -.5; closed.append(sd); log(f"  closed shoe ({g[m].mean():.2f} green)")
        elif m.any(): log(f"  open shoe or bare foot ({g[m].mean():.2f} green)")
    for _ in range(12): s = .5 * s + .5 * (A @ s) / np.maximum(deg, 1e-9)
    ar = np.zeros(len(V)); fa = area(X, F) / 3
    for k in range(3): np.add.at(ar, F[:, k], fa)
    for sign in (1, -1):                                             # small islands of the wrong kind change sides
        m = s * sign > 0; Fm = F[m[F].all(1)]; lab = components(len(V), Fm); size = np.bincount(lab, ar * m, minlength=lab.max() + 1); bad = m & (size[lab] < (.0012 if sign > 0 else .0015)); s[bad] = -sign * .3
        if sign > 0: cf = np.bincount(lab, ar * (m & conf), minlength=lab.max() + 1); cx = np.abs(np.bincount(lab, X[:, 0] * m, minlength=lab.max() + 1) / np.maximum(np.bincount(lab, m, minlength=lab.max() + 1), 1)); hand = cx[lab] > .34; tiny = size[lab] < .012; bad = m & (cf[lab] < .10 * size[lab]) & ~(hand & ~tiny) & (X[:, 2] > X[:, 2].min() + .16) & (tiny | (X[:, 2] < X[:, 2].max() - .32)); s[bad] = -.3          # hands are small in the picture: never confirmed, still skin
    dn_ = vnormals(X, F)[:, 2] < -.6; zz = X[dn_ & (X[:, 2] < X[:, 2].min() + .14), 2]; aa = ar[dn_ & (X[:, 2] < X[:, 2].min() + .14)]; o_ = np.argsort(zz); cu = np.cumsum(aa[o_]) / max(aa.sum(), 1e-9); sole = zz[o_][np.searchsorted(cu, .22)]
    if sole - X[:, 2].min() > .018: k_ = ~(X[F][:, :, 2].min(1) < sole - .010); log(f"  heels trimmed {(sole - X[:, 2].min()) * 1000:.0f} mm"); F, UV = F[k_], UV[k_]
    VC, FC, UC, (Y0,) = cut(X, F, UV, s, [X0]); e = np.sort(np.concatenate([FC[:, [0, 1]], FC[:, [1, 2]], FC[:, [2, 0]]]), 1); e, k = np.unique(e, axis=0, return_counts=True); e = e[k == 1]; B = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(VC),) * 2); B = (B + B.T).tocsr(); dg = np.asarray(B.sum(1)).ravel(); bv = dg == 2
    for q in range(36): Z = (B @ VC) / np.maximum(dg, 1)[:, None]; VC = np.where(bv[:, None], VC + (.5 if q % 2 == 0 else -.47) * (Z - VC), VC)          # calm hems: smoothing along the rim only
    for x_, z_, r_ in c.get("calm", []):
        q_ = np.hypot(VC[:, 0] - x_, VC[:, 2] - z_); w_ = ((1 - sst(q_, r_ * .5, r_)) * (VC[:, 1] < .02) * ~bv)[:, None]; _, Ac = laplacian(len(VC), FC); dc = np.maximum(np.asarray(Ac.sum(1)).ravel(), 1)[:, None]
        for q in range(60): VC = VC + .6 * w_ * ((Ac @ VC) / dc - VC)
    log("  cloth", len(VC), len(FC), "area", round(area(VC, FC).sum(), 2)); return dict(c=c, D=D, VB=VB, FB=FB, P=P, N=N, pf=pf, pw=pw, V=VC, F=FC, UV=UC, V0=Y0, bc=bc, nm=nm, mr=mr, raw=(X, F, UV), closed=closed, pic=pic, skin=np.median(rd(RAW + f"mh/{c['preset']}_body_bc.png").reshape(-1, 3), 0).astype(np.float32))


TIER = {"hero": dict(head=(1, 2, 3, 4), body=(1, 2, 2, 3), hair=(2, 3, 4, 5), cloth=(.75, .32, .12, .045), tex=4096, skin=4096), "named": dict(head=(1, 2, 3, 4), body=(1, 2, 2, 3), hair=(2, 3, 4, 5), cloth=(.62, .28, .11, .04), tex=2048, skin=4096),
        "crowd": dict(head=(2, 3, 4, 5), body=(2, 2, 3, 3), hair=(3, 4, 5, 6), cloth=(.58, .26, .11, .045), tex=2048, skin=2048)}


def sst(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def cover(V, N, Q, NQ, reach=.06):
    """For points V with normals N: distance along the normal to the cloth (points Q), inf = nothing over it. Slightly buried points count too."""
    tr = cKDTree(Q); out = np.full(len(V), np.inf)
    for t in np.arange(-.012, reach, .004):
        m = np.isinf(out)
        if not m.any(): break
        d, _ = tr.query(V[m] + N[m] * t); w = np.where(m)[0][d < .0055]; out[w] = t
    if NQ is not None:                                                 # cloth that lies deeper than the skin (the body is thicker than the trousers): hide the skin as well
        for t in np.arange(-.016, -.05, -.004):
            m = np.isinf(out)
            if not m.any(): break
            d, j = tr.query(V[m] + N[m] * t); w = np.where(m)[0][(d < .0055) & ((NQ[j] * N[m]).sum(1) > .35)]; out[w] = t
    return out


def weights(V, F, SP, SN, SW, names):
    """Skin weights of the cloth: from the nearest body point that looks the same way; the rest (loose cloth, thick seams, skirts) is filled in smoothly over the surface."""
    n = len(V); N = vnormals(V, F); tr = cKDTree(SP); d, j = tr.query(V, k=24); dn = (N[:, None] * SN[j]).sum(2); c = d + .05 * (1 - np.clip(dn, 0, 1)); q = c.argmin(1); r = np.arange(n); dd, nn, jj = d[r, q], dn[r, q], j[r, q]; ok = (dd < .045) & (nn > .55)
    k = np.exp(-(c - c.min(1, keepdims=True)) / .008); k /= k.sum(1, keepdims=True); W = (SW[j] * k[..., None]).sum(1); lab = components(n, F)
    for l in np.unique(lab[~np.isin(lab, np.unique(lab[ok]))]): ok[lab == l] = True          # loose pieces without any good point keep the nearest weights
    L, A = laplacian(n, F, V); free = ~ok; log(f"  weights: {ok.mean() * 100:.0f}% straight from the body")
    if free.any():
        use = np.where(W.max(0) > 0)[0]; M = (L[free][:, free] + sp.eye(free.sum()) * 1e-6).tocsc(); lu = spl.splu(M); B = -L[free][:, ok] @ W[ok][:, use]; X = np.stack([lu.solve(np.asarray(B)[:, e]) for e in range(len(use))], 1); W[np.ix_(free, use)] = np.maximum(X, 0)
    deg = np.asarray(A.sum(1)).ravel()[:, None]
    for _ in range(4): W = .5 * W + .5 * (A @ W) / np.maximum(deg, 1e-9)
    ix = {b: e for e, b in enumerate(names)}
    for a, b, f in (("head", "neck_01", 1), ("neck_02", "neck_01", 1), ("neck_01", "spine_05", .45)):       # collars follow the shoulders more than the neck; hats are set by the caller
        if V[:, 2].max() < 9: W[:, ix[b]] += W[:, ix[a]] * f; W[:, ix[a]] *= 1 - f
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def limit(W, k=8):
    j = np.argsort(-W, 1)[:, :k]; w = np.take_along_axis(W, j, 1); w[w < .004] = 0; w /= np.maximum(w.sum(1, keepdims=True), 1e-9); return j.astype(np.int16), w.astype(np.float32)


def texels(UV, size, w=None):
    """UV triangles -> (id, bary) image of size x size (or w x size) with row 0 at v = 1."""
    w = w or size; P = np.zeros((len(UV) * 3, 3)); q = UV.reshape(-1, 2); P[:, 0] = q[:, 0] * w; P[:, 1] = (1 - q[:, 1]) * size; i, b, _ = raster(P, np.arange(len(P)).reshape(-1, 3), w, size); return i, b


def dilate(img, mask, n=24):
    """Bleeds colours over the borders of the UV islands."""
    img = img.astype(np.float32).copy(); m = mask.astype(np.float32); k = np.ones((3, 3), np.float32)
    for _ in range(n):
        if m.min() > 0: break
        a = cv2.filter2D(img * (m[..., None] if img.ndim == 3 else m), -1, k, borderType=cv2.BORDER_REPLICATE); c = cv2.filter2D(m, -1, k, borderType=cv2.BORDER_REPLICATE); new = (m == 0) & (c > 0); img[new] = a[new] / (c[new][:, None] if img.ndim == 3 else c[new]); m[new] = 1
    if m.min() == 0: img[m == 0] = img[mask].mean(0)
    return img


def ground(im, mm, core=13):
    """Figure in a picture (1/0): GrabCut, started from the outline of the mesh that stands at the same place."""
    h = im.shape[0] // 2; I = cv2.resize(im, (h, h), interpolation=cv2.INTER_AREA); m = cv2.resize(mm.astype(np.uint8), (h, h), interpolation=cv2.INTER_NEAREST); el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)); g = np.full((h, h), cv2.GC_BGD, np.uint8); g[cv2.dilate(m, el(31)) > 0] = cv2.GC_PR_BGD; g[m > 0] = cv2.GC_PR_FGD; g[cv2.erode(m, el(core)) > 0] = cv2.GC_FGD
    L = cv2.cvtColor(I, cv2.COLOR_BGR2LAB).astype(np.float32); bg = np.median(np.concatenate([L[:, 5:90], L[:, -90:-5]], 1), 1); bg = cv2.blur(bg[:, None], (1, 61))[:, 0]; d = np.linalg.norm((L - bg[:, None]) * [.7, 1.6, 1.6], axis=2); d = cv2.blur(d, (5, 5)); g[(d < 9) & (g == cv2.GC_FGD)] = cv2.GC_PR_BGD; g[(d < 5) & (g == cv2.GC_PR_FGD)] = cv2.GC_PR_BGD
    cv2.grabCut(I, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK); r = np.isin(g, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8); op_ = ((r == 0) | (d < 8)).astype(np.uint8); _, lb_ = cv2.connectedComponents(op_, connectivity=4); r[(lb_ == lb_[2, 2]) & (op_ > 0)] = 0; r = cv2.morphologyEx(r, cv2.MORPH_OPEN, el(5)); return (cv2.resize(r * 255, im.shape[1::-1], interpolation=cv2.INTER_LINEAR) > 127).astype(np.uint8)


class Cam:
    """The camera of body_view.py: side -1 front, +1 back."""
    def __init__(s, preset, R=1536, side=-1): c = json.load(open(ROOT + f"ComfyUI/people/body/{preset}.json")); s.R, s.side, s.f, s.eye = R, side, R / 2 / np.tan(np.radians(c["fov"] / 2)), np.array([0, side * c["dist"], c["height"]])
    def __call__(s, X): Y = X - s.eye; z = -s.side * Y[:, 1]; return np.stack([s.R / 2 + s.f * (-s.side * Y[:, 0]) / z, s.R / 2 - s.f * Y[:, 2] / z, z], 1)


def match(A, B, M, step, patch, reach):
    """Shift field that moves picture A onto B (block matching, 3 channels, smooth in between). M: where A has something."""
    R = A.shape[0]; P, S_, W_ = [], [], []; h = patch // 2
    for y in range(h + reach, R - h - reach, step):
        for x in range(h + reach, R - h - reach, step):
            m = M[y - h:y + h, x - h:x + h].mean()
            if m < .12: continue
            t = A[y - h:y + h, x - h:x + h]
            if t.std() < 4: continue
            r = cv2.matchTemplate(B[y - h - reach:y + h + reach, x - h - reach:x + h + reach], t, cv2.TM_CCOEFF_NORMED); yy, xx = np.mgrid[-reach:reach + 1, -reach:reach + 1]; r = r - .00018 * (xx**2 + yy**2); k = r.argmax(); v = r.flat[k]
            if v < .45: continue
            dx, dy = xx.flat[k], yy.flat[k]; e = r[max(0, dy + reach - 6):dy + reach + 7, max(0, dx + reach - 6):dx + reach + 7]; P.append((x, y)); S_.append((dx, dy)); W_.append(max(v - .4, .02) * min(1, (v - np.percentile(r, 60)) * 4))
    P, S_, W_ = np.array(P, float), np.array(S_, float), np.array(W_); tr = cKDTree(P); d, j = tr.query(P, k=9); med = np.median(S_[j], 1); W_ = W_ * np.exp(-(np.linalg.norm(S_ - med, axis=1) / 6)**2)
    n = R // 16; gy, gx = np.mgrid[0:n, 0:n] * 16 + 8; Q = np.c_[gx.ravel(), gy.ravel()]; d, j = tr.query(Q, k=min(24, len(P))); w = W_[j] * np.exp(-(d / (step * 1.1))**2) + W_[j] * 1e-5 / (1 + d); D = (S_[j] * w[..., None]).sum(1) / w.sum(1, keepdims=True); return cv2.resize(cv2.GaussianBlur(D.reshape(n, n, 2).astype(np.float32), (0, 0), 1.6), (R, R), interpolation=cv2.INTER_CUBIC), float(np.average(np.linalg.norm(S_, axis=1), weights=W_))


def flat(im, m): o = np.full_like(im, 190); o[m > 0] = im[m > 0]; return cv2.GaussianBlur(o, (0, 0), 1.5)


def to_picture(X, F, UV, bc, g, i, preset):
    """Moves the cloth (not the skin) in the picture plane until hems, buttons and outline stand where the picture has them."""
    im = rd(ROOT + f"ComfyUI/people/{i}.png"); C = Cam(preset, len(im)); low = cv2.resize(bc, (2048, 2048), interpolation=cv2.INTER_AREA); L, A = laplacian(len(X), F); free = np.clip(1 - g * 1.6, 0, 1); deg = np.asarray(A.sum(1)).ravel()
    for _ in range(12): free = np.minimum(free, .5 * free + .5 * (A @ free) / np.maximum(deg, 1e-9)) if _ < 6 else .5 * free + .5 * (A @ free) / np.maximum(deg, 1e-9)
    fg = None
    for step, patch, reach in ((56, 150, 34), (44, 100, 20), (36, 72, 12)):
        P = C(X); ib, bb, zb = raster(P, F, C.R, C.R); mm = ib >= 0; ren = np.zeros_like(im); ren[mm] = sample(low, (UV[ib[mm]] * bb[mm][..., None]).sum(1)); fg = ground(im, mm) if fg is None else fg
        D, r = match(flat(ren, mm), flat(im, fg), mm, step, patch, reach); x, y = np.clip(P[:, 0].astype(int), 0, C.R - 1), np.clip(P[:, 1].astype(int), 0, C.R - 1); d = D[y, x] * free[:, None]; X = X + np.c_[d[:, 0] * P[:, 2] / C.f, np.zeros(len(X)), -d[:, 1] * P[:, 2] / C.f]; log(f"  to the picture: shift {r:.1f} px")
    return X


def project(S, i, size):
    """Colour of the clothing atlas: front and back pictures where they see the cloth well (first aligned to the mesh by optical flow), elsewhere the AI texture, translated into the colours of the pictures."""
    V, F, UV = S["V"], S["F"], S["UV"]; idm, b = texels(UV, size); m = idm >= 0; t = F[idm[m]]; w = b[m][..., None]; N = vnormals(V, F); n = (N[t] * w).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); ai = sample(S["bc"], (UV[idm[m]] * w).sum(1)).astype(np.float32); X = (V[t] * w).sum(1)
    cam = json.load(open(ROOT + f"ComfyUI/people/body/{S['c']['preset']}.json")); acc = np.zeros_like(ai); wa = np.zeros(len(ai), np.float32); XB, FB, UB = S["raw"]; low = cv2.resize(S["bc"], (2048, 2048), interpolation=cv2.INTER_AREA); PA = []; lab = lambda c: cv2.cvtColor((np.clip(c, 0, 255) / 255).astype(np.float32).reshape(1, -1, 3), cv2.COLOR_BGR2LAB)[0]; bgr = lambda c: np.clip(cv2.cvtColor(c.astype(np.float32).reshape(1, -1, 3), cv2.COLOR_LAB2BGR)[0] * 255, 0, 255)
    for nm, sgn in ((i, -1), (i + "_back", 1)):
        p = ROOT + f"ComfyUI/people/{nm}.png"
        if not os.path.exists(p): log("  no picture", nm); continue
        im = rd(p); R = len(im)
        for x_, y_, w_, h_ in (S["c"].get("clean", []) if sgn < 0 else []): mk = np.zeros((R, R), np.uint8); mk[y_:y_ + h_, x_:x_ + w_] = 255; im = cv2.inpaint(im, mk, 5, cv2.INPAINT_TELEA)
        f = R / 2 / np.tan(np.radians(cam["fov"] / 2)); eye = np.array([0, sgn * cam["dist"], cam["height"]])
        def cp(X): Y = X - eye; z = -sgn * Y[:, 1]; return np.stack([R / 2 + f * (-sgn * Y[:, 0]) / z, R / 2 - f * Y[:, 2] / z, z], 1)
        P = cp(XB); ib, bb, zb = raster(P, FB, R, R); mm = ib >= 0; fg = ground(im, mm, 13 if sgn < 0 else 23)
        q = cp(X); x, y = np.clip(q[:, 0].astype(int), 0, R - 1), np.clip(q[:, 1].astype(int), 0, R - 1); vis = q[:, 2] < cv2.erode(zb, np.ones((7, 7)))[y, x] + .010; vw = eye - X; vw /= np.linalg.norm(vw, axis=1, keepdims=True); fac = sst((n * vw).sum(1), .16, .48); u = q[:, :2]
        if sgn > 0:
            z3 = lambda m_, g_: cv2.GaussianBlur(np.repeat(np.where(m_ == 0, 40, np.where(g_, 235, 130)).astype(np.uint8)[..., None], 3, 2), (0, 0), 2); ren = np.zeros_like(im); ren[mm] = sample(low, (UB[ib[mm]] * bb[mm][..., None]).sum(1)); Db, r_ = match(z3(mm, green(ren) > .4), z3(fg, green(im) > .4), mm, 44, 110, 18); Db *= np.minimum(1, 14 / np.maximum(np.linalg.norm(Db, axis=2, keepdims=True), 1e-3)); u = u + Db[y, x]; log(f"  back outline shift {r_:.1f} px")
        gi_ = green(im); shade = (im[..., 1].astype(int) > 1.15 * np.maximum(im[..., 0], im[..., 2]) + 4) & (cv2.dilate((gi_ > .5).astype(np.uint8), np.ones((41, 41))) > 0)          # dark green shadow next to the mannequin is not cloth
        ok = cv2.erode(((fg > 0) & (gi_ < .25) & ~shade).astype(np.uint8), np.ones((9, 9))).astype(np.float32); ok = cv2.GaussianBlur(ok, (0, 0), 1.5)
        get = lambda I: np.concatenate([cv2.remap(I, (u[a:a + 30000, 0] - .5).astype(np.float32).reshape(-1, 1), (u[a:a + 30000, 1] - .5).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR).reshape(-1, *I.shape[2:]) for a in range(0, len(u), 30000)]).astype(np.float32)
        k = fac * vis * sst(get(ok), .75, .98); cl = get(im); Lc, La_ = lab(cl), lab(ai); leak = ((n * vw).sum(1) < .66) & (Lc[:, 0] - La_[:, 0] > 30) & (np.hypot(Lc[:, 1], Lc[:, 2]) < 14); k[leak] = 0; log(f"  bright rim of the picture kept off {leak.mean() * 100:.1f}%")          # the pictures have a light halo around the figure
        fl = X[:, 2] < V[:, 2].min() + .06; k[fl] *= 1 - sst(lab(ai[fl])[:, 0] - lab(cl[fl])[:, 0], 28, 45); PA.append((cl, k)); wa += k; S.setdefault("proj", {})[nm] = float((k > .5).mean())
    if len(PA) == 2 and min((k > .6).sum() for _, k in PA) > 3000:
        rg = np.random.default_rng(1); f_, b_ = (rg.choice(np.where(k > .6)[0], 30000) for _, k in PA); La = lab(ai); tr = cKDTree(np.c_[La[f_] / 8, X[f_][:, [0, 2]] / .12]); ex = np.median(lab(PA[0][0][f_])[tr.query(np.c_[La[b_] / 8, X[b_][:, [0, 2]] / .12], k=20, workers=6)[1]], 1); Lb = lab(PA[1][0][b_]); tr = cKDTree(np.c_[X[b_], n[b_] * .03]); nb = tr.query(np.c_[X[b_], n[b_] * .03], k=22, workers=6)[1]; off = np.linalg.norm(np.median(ex[nb], 1) - np.median(Lb[nb], 1), axis=1); w0 = np.where(PA[1][1] > 0)[0]; wrong = off[tr.query(np.c_[X[w0], n[w0] * .03], k=4, workers=6)[1]].mean(1) * (X[w0, 2] < .20)
        kk = PA[1][1].copy(); kk[w0] *= 1 - sst(wrong, 26, 40); wa = PA[0][1] + kk; PA[1] = (PA[1][0], kk); log(f"  back picture rejected on {(wrong > 33).mean() * 100:.0f}%"); keep_ = (off < 30) | (X[b_, 2] > .20); b_, ex, Lb = b_[keep_], ex[keep_], Lb[keep_]; dv = ex - Lb
        tr = cKDTree(X[b_]); dv = np.median(dv[tr.query(X[b_], k=500, workers=6)[1]], 1); dv = np.clip(dv, [-20, -6, -6], [20, 6, 6]) * .8; w_ = np.where(PA[1][1] > 0)[0]; dd, j = tr.query(X[w_], k=6, workers=6); PA[1] = (PA[1][0].copy(), PA[1][1]); PA[1][0][w_] = bgr(lab(PA[1][0][w_]) + dv[j].mean(1)); log(f"  back tone moved by {np.abs(dv).mean(0).round(1)}")
    for cl, k in PA: acc += cl * k[:, None]
    pic = acc / np.maximum(wa, 1e-6)[:, None]; g = sst(wa, .02, .55); good = g > .9
    if good.sum() > 1000:                                              # AI colour -> picture colour by example: texels near by with a similar AI colour that the pictures also show
        feat = np.c_[lab(ai) / 9, X / .06, n * .5]; sel = np.where(good)[0]; sel = sel[::max(1, len(sel) // 90000)]; tr = cKDTree(feat[sel]); todo = np.where(g < .999)[0]; st = todo if len(todo) < 1500000 else todo[::3]
        dd, j = tr.query(feat[st], k=14, workers=6, eps=.4); val = np.median(pic[sel][j], 1); dl = np.linalg.norm(feat[st][:, :3] - np.median(feat[sel][j][:, :, :3], 1), axis=1) * 9; k = (1 - sst(dl, 20, 44))[:, None]; val = val * k + ai[st] * (1 - k); taint = green(ai[st]) > .07
        if ((green(pic[sel]) > .12).mean() < .006) and taint.any(): val[taint] = np.median(pic[sel][cKDTree(np.c_[X[sel], n[sel] * .02]).query(np.c_[X[st[taint]], n[st[taint]] * .02], k=18, workers=6)[1]], 1)      # tainted by the green of the mannequin: colour of the nearest clean cloth
        new = ai.copy(); new[st] = val      # no similar colour near by: the AI colour stays
        if len(st) != len(todo): _, j = cKDTree(np.c_[X[st], n[st] * .01]).query(np.c_[X[todo], n[todo] * .01], workers=6); new[todo] = val[j]
        ai = new; sg = np.where(good)[0]; sg = sg[::max(1, len(sg) // 700000)]; dd, j = cKDTree(np.c_[X[sg], n[sg] * .008]).query(np.c_[X[todo], n[todo] * .008], workers=6, distance_upper_bound=.012); o = np.isfinite(dd); k = (1 - sst(dd[o], .003, .010))[:, None]; ai[todo[o]] = ai[todo[o]] * (1 - k) + pic[sg[j[o]]] * k
        sg2 = sg[::max(1, len(sg) // 40000)]; Lp = pic[sg2].max(1); dk = todo[ai[todo].max(1) < 60]
        far_ = todo[wa[todo] < .30]
        if len(far_): md = np.median(pic[sg2][cKDTree(X[sg2]).query(X[far_], k=40, workers=6)[1]], 1); A_, M_ = lab(ai[far_]), lab(md); Lq = lab(pic[sg2]); jq = cKDTree(X[sg2]).query(X[far_], k=60, workers=6)[1]; sd_ = np.sqrt((Lq[jq].std(1)**2 * [.25, 1, 1]).sum(1)); far_w = 1 - sst(wa[far_], .04, .30); o_ = (sst(M_[:, 0] - A_[:, 0], 18, 34) * far_w)[:, None]; ai[far_] = ai[far_] * (1 - o_) + md * .8 * o_; o_ = ((1 - sst(sd_, 6, 12)) * far_w * .9)[:, None]; ai[far_] = ai[far_] * (1 - o_) + md * o_; log(f"  plain cloth filled {o_.mean() * 100:.0f}% of the unseen part")          # dark blots where no picture looks (under the arms)
        if len(dk): loc = np.median(Lp[cKDTree(X[sg2]).query(X[dk], k=24, workers=6)[1]], 1); up = np.clip(loc * .42 / np.maximum(ai[dk].max(1), 3), 1, 12)[:, None]; col_ = np.median(pic[sg2][cKDTree(X[sg2]).query(X[dk], k=24, workers=6)[1]], 1) * .42; ai[dk] = np.where(up > 1.6, col_, ai[dk])      # insides of collars and sleeves: a darker shade of the cloth, never black
    HS = lambda c_: cv2.cvtColor((np.clip(c_, 0, 255) / 255).astype(np.float32).reshape(1, -1, 3), cv2.COLOR_BGR2HSV)[0]; nearG = lambda h, r_: np.abs((h[:, 0] - REF[0] + 180) % 360 - 180) < r_
    h = HS(pic[good]); own = (nearG(h, 45) & (h[:, 1] > .14) & (h[:, 2] > .12)).mean(); top_s = .28 if own > .006 else .9; log(f"  green of its own {own * 100:.1f}%")
    for c_ in (() if own > .03 else (ai, pic)): h = HS(c_); k = nearG(h, 45 if own <= .006 else 24) & (h[:, 1] < top_s); c_[k, 1] = np.minimum(c_[k, 1], np.maximum(c_[k, 0], c_[k, 2]))          # cloth keeps no green light from the mannequin
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, k = np.unique(e, axis=0, return_counts=True); rim = V[np.unique(e[k == 1])]; near = cKDTree(rim).query(X, workers=4)[0] < .02 if len(rim) else np.zeros(len(X), bool)
    out = ai * (1 - g[:, None]) + pic * g[:, None]; sp_ = green(out); sp2 = near & (sp_ > .04); out[sp2, 1] = np.minimum(out[sp2, 1], np.maximum(out[sp2, 0], out[sp2, 2]) * 1.02); bad = (sp_ > .5) & (near | (X[:, 2] < V[:, 2].min() + .12))          # green light at the hems is taken out, solid green becomes the nearest clean cloth
    toe = (sp_ > .22) & (X[:, 2] < V[:, 2].min() + .11) & ~np.isin(np.sign(X[:, 0]), S["closed"]); out[toe] = S["skin"]; bad &= ~toe
    if bad.any() and (~bad).any(): cl = np.where(~bad)[0]; tr = cKDTree(X[cl]); _, j = tr.query(X[bad], workers=4); out[bad] = out[cl[j]]
    for x_, z_, r_ in S["c"].get("calm", []):                          # plain cloth where the AI invented too much shading
        q_ = np.hypot(X[:, 0] - x_, X[:, 2] - z_); in_ = (q_ < r_) & (X[:, 1] < .02); ring = (q_ > r_) & (q_ < r_ * 1.5) & (X[:, 1] < .02)
        if in_.any() and ring.any(): out[in_] += (np.median(out[ring], 0) - out[in_]) * (1 - sst(q_[in_], r_ * .55, r_))[:, None]
    img = np.zeros((size, size, 3), np.float32); img[m] = out; log(f"  picture share: {({k: round(v, 2) for k, v in S.get('proj', {}).items()})}"); return np.clip(dilate(img, m, 16), 0, 255).astype(np.uint8), m


def skin_atlas(S, i, H, vis):
    """Face left, body right (u / 2), eyes in a free corner of the body half. Paints stubble, brows and hair roots. Returns colour, normal, (occlusion, roughness, scatter) and the eye rectangles."""
    c, D = S["c"], S["D"]; pre = c["preset"]; R = lambda x: np.ascontiguousarray(np.rot90(x, -1)); face, body, eye = R(rd(RAW + f"mh/{pre}_face_bc.png")).astype(np.float32), R(rd(RAW + f"mh/{pre}_body_bc.png")).astype(np.float32), rd(RAW + f"mh/{pre}_eye_bc.png").astype(np.float32); hc = hexc(c["hc"]); n = 2048
    tile = {}
    for t, im in (("Face", face), ("Body", body)):                          # Epic's grey underwear -> skin, coloured from the skin around it on the body (not in the texture, so nothing changes at the seams)
        fq = skin_faces(D, t, 1); fu = D[t + "1_UV"][fq] - ([1, 0] if t == "Body" else [0, 0]); ii, bb = texels(fu, 1024); ok = ii >= 0; Xt = np.zeros((1024, 1024, 3), np.float32); Xt[ok] = (D[t + "1_V"][D[t + "1_F"][fq][ii[ok]]] * bb[ok][..., None]).sum(1); lo = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)
        h = cv2.cvtColor((np.clip(lo, 0, 255) / 255).astype(np.float32), cv2.COLOR_BGR2HSV); g_ = cv2.morphologyEx(((h[..., 1] < .20) & (h[..., 2] > .30)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
        if t == "Face": g_[:740] = 0
        tile[t] = (im, lo, cv2.dilate(g_, np.ones((9, 9))) > 0, ok, Xt)
    if any(x[2].any() for x in tile.values()):
        cl, cx = (np.concatenate([x[q][x[3] & ~x[2] & (x[4][..., 2] < hz)] for x in tile.values()]) for q, hz in ((1, D["Body1_V"][:, 2].max() + .02), (4, D["Body1_V"][:, 2].max() + .02))); r_ = np.random.default_rng(2).permutation(len(cl))[:60000]; cl, cx = cl[r_], cx[r_]; tr = cKDTree(cx)
        for t, (im, lo, g_, ok, Xt) in tile.items():
            q = g_ & ok
            if not q.any(): continue
            dd, j = tr.query(Xt[q], k=220, workers=6); w = 1 / (dd**2 + 4e-6); fill = lo.copy(); fill[q] = (cl[j] * w[..., None]).sum(1) / w.sum(1, keepdims=True); fill = dilate(np.where((g_ & ~ok)[..., None], 0, fill), ~(g_ & ~ok), 24); m_ = cv2.GaussianBlur(cv2.dilate(g_.astype(np.uint8), np.ones((5, 5))).astype(np.float32), (0, 0), 2.0)
            up = lambda z: cv2.resize(z, (n, n), interpolation=cv2.INTER_LINEAR); im[:] = im * (1 - up(m_)[..., None]) + up(fill.astype(np.float32)) * up(m_)[..., None]
    fn, bn = R(np.load(RAW + f"mh/{pre}_face_n.npy").astype(np.float32)), R(np.load(RAW + f"mh/{pre}_body_n.npy").astype(np.float32)); rough = np.full((n, n), .50, np.float32)
    def paint(cov, k, col=hc):
        nonlocal face, rough; a = np.clip(cov * k, 0, 1)[..., None]; face = face * (1 - a) + col * a; rough = rough * (1 - a[..., 0]) + .62 * a[..., 0]
    ff = skin_faces(D, "Face", 0); V, F, UV = D["Face0_V"].astype(float), D["Face0_F"][ff], D["Face0_UV"][ff]; im, b = texels(UV, n); m = im >= 0; X = (V[F[im[m]]] * b[m][..., None]).sum(1); rng = np.random.default_rng(5); base = c.get("scalp", hc * .55)
    for g, w in H["roots"]:                                               # hair roots: skin near the start of the cards
        tr = cKDTree(w); d, _ = tr.query(X, k=min(8, len(w)), workers=4); a = np.zeros((n, n), np.float32); a[m] = (1 - sst(d[:, 0], .003, .008)) * (1 - sst(d[:, -1], .006, .013)); a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (71, 71))); a = cv2.GaussianBlur(cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))), (0, 0), 17); a = cv2.GaussianBlur(a, (0, 0), 6); st = cv2.resize(rng.random((n // 2, n // 2)).astype(np.float32), (n, n)); a = a * (.72 + .28 * st); paint(a, .95 if g.startswith("Hair") else .5, hc * (.42 if g.startswith("Hair") else .7))
    for k in ("hair", "beard", "stache", "brows"):
        g = c.get(k, "")
        if not g: continue
        g = g.replace("bake:", ""); a = tga({"Eyebrows_M_FlatThick": "Eyebrows_M_ThickFlat"}.get(g, g) + "_baked", 2)
        if a is None: continue
        a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; paint(a, {"brows": 1.25, "hair": 1.3 if "Buzz" in g or "Waves" in g or "PulledBack" in g else .9}.get(k, 1.2), hexc(c["bc"]) if k == "brows" and "bc" in c else hc * (.9 if k == "brows" else .75))
    lum = cv2.cvtColor(np.clip(face, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); lips = sst(lum[..., 1].astype(np.float32) / 255, .40, .62) * ((lum[..., 0] > 168) | (lum[..., 0] < 4))
    out = np.concatenate([face, body], 1); nr = np.concatenate([fn, bn], 1); ro = np.concatenate([rough, np.full((n, n), .56, np.float32)], 1); sc = np.ones((n, 2 * n), np.float32); ao = np.ones((n, 2 * n), np.float32)
    occ, _ = texels(np.concatenate([vis["uv"]]), n, 2 * n); free = cv2.distanceTransform((np.pad(occ < 0, 1)).astype(np.uint8), cv2.DIST_C, 5)[1:-1, 1:-1]; E = []; s = 256
    for e in range(2):                                                    # a free square for each eye
        y, x = np.unravel_index(free.argmax(), free.shape); r = min(s // 2 + 8, int(free[y, x]) - 1); r = max(r, 60); h = r - 6; E.append((x - h, y - h, 2 * h)); free[max(0, y - 2 * r):y + 2 * r, max(0, x - 2 * r):x + 2 * r] = np.minimum(free[max(0, y - 2 * r):y + 2 * r, max(0, x - 2 * r):x + 2 * r], 0)
    names = [str(x) for x in D["Face0_mats"]]; skinV = cKDTree(V[np.unique(F)])
    for e, side in enumerate(("eyeLeft", "eyeRight")):
        x, y, h = E[e]; q = np.isin(D["Face0_MI"], [k for k, z in enumerate(names) if z.startswith(side)]); ii, bb = texels(D["Face0_UV"][q], h); mm = ii >= 0; Y = np.zeros((h, h, 3)); Y[mm] = (V[D["Face0_F"][q][ii[mm]]] * bb[mm][..., None]).sum(1); d = np.zeros((h, h), np.float32); d[mm], j = skinV.query(Y[mm]); up = np.zeros((h, h), np.float32); up[mm] = sst(V[np.unique(F)][j][:, 2] - Y[mm][:, 2], -.002, .004)
        front = np.zeros((h, h), np.float32); front[mm] = sst(-(Y[mm][:, 1] - Y[mm][:, 1].min()), -.012, -.006); sh = 1 - (.45 + .3 * up) * np.exp(-(d / .0028)**2); sh = np.where(mm, sh * (.35 + .65 * front), .3); col = cv2.resize(eye, (h, h), interpolation=cv2.INTER_AREA); grey = col.mean(2, keepdims=True); rr = np.hypot(*np.meshgrid(np.linspace(-1, 1, h), np.linspace(-1, 1, h))); wh = sst(rr, .30, .36)[..., None]; col = col * (1 - wh) + (grey * .72 + col * .28) * wh * .97
        out[y:y + h, x:x + h] = col * cv2.GaussianBlur(sh.astype(np.float32), (0, 0), 1.2)[..., None]; nr[y:y + h, x:x + h] = (0, 0, 1); ro[y:y + h, x:x + h] = .07; sc[y:y + h, x:x + h] = 0
    ro[:, :n] -= .03 * lips; nn = nr / np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-6); nrm = np.clip(nn[..., ::-1] * 127.5 + 127.5, 0, 255).astype(np.uint8); orm = np.clip(np.stack([sc, ro, ao], -1) * 255, 0, 255).astype(np.uint8); return np.clip(out, 0, 255).astype(np.uint8), nrm, orm, E


SLOT = {"hair": (0, 640, 2048, 1408), "beard": (0, 0, 768, 640), "stache": (768, 0, 512, 640), "brows": (1280, 0, 256, 640), "lash": (1536, 0, 256, 640), "solid": (1792, 0, 256, 640)}            # x, y from the bottom, w, h in a 2048 atlas


def hair_atlas(c):
    """B seed, G root to tip, R depth, A cover."""
    A = np.zeros((2048, 2048, 4), np.uint8); A[..., 1] = 128
    def put(slot, cov, seed, ru, dep): x, y, w, h = SLOT[slot]; f = lambda a: cv2.resize(a, (w - 4, h - 4), interpolation=cv2.INTER_AREA); A[2048 - y - h + 2:2048 - y - 2, x + 2:x + w - 2] = np.stack([f(seed), f(ru), f(dep), f(cov)], -1)
    for k in ("hair", "beard", "stache", "brows"):
        g = c.get(k, "")
        if not g or g.startswith("bake:"): continue
        a, t = tga(g + "_CardsAtlas_Attribute"), tga(g + "_CardsAtlas_Tangent")
        if a is None: continue
        ru = t[..., 3] if t is not None and t.shape[2] > 3 else np.full(a.shape[:2], 128, np.uint8); put(k, a[..., 0], a[..., 2], ru, np.maximum(a[..., 1], 14))
    e = tga("T_Eyelashes_S_Sparse_Coverage" if "female" not in c["tags"] else "T_Eyelashes_L_SlightCurl_Coverage"); e = e if e.ndim == 2 else e[..., 0]; put("lash", e, np.full_like(e, 40), np.full_like(e, 20), np.zeros_like(e))
    r = np.random.default_rng(3).random((640, 64)).astype(np.float32); r = cv2.GaussianBlur(cv2.resize(r, (256, 640)), (0, 0), 1.0, sigmaY=30); r = np.clip((r - r.mean()) / r.std() * 50 + 128, 0, 255).astype(np.uint8); put("solid", np.full((640, 256), 255, np.uint8), r, np.full((640, 256), 110, np.uint8), r); return A


def slot_uv(uv, slot): x, y, w, h = SLOT[slot]; return np.stack([(x + 2 + np.clip(uv[..., 0], 0, 1) * (w - 4)) / 2048, (y + 2 + np.clip(uv[..., 1], 0, 1) * (h - 4)) / 2048], -1)


def covered(S, i, v, n):
    """Body points that are hidden by cloth in the pictures (the pictures stand exactly over the body)."""
    out, bare = np.zeros(len(v), bool), np.zeros(len(v), bool); h = REF[0]; REF[0] = S["pic"]
    for nm, sd, k in ((i, -1, 5), (i + "_back", 1, 13)):
        p = ROOT + f"ComfyUI/people/{nm}.png"
        if not os.path.exists(p): continue
        key = ("cov", nm)
        if key not in S:
            im = rd(p); C = Cam(S["c"]["preset"], len(im), sd); _, _, zb = raster(C(S["VB"]), S["FB"], C.R, C.R); fg = ground(im, zb < 1e8, 13); S[key] = (C, cv2.erode(((fg > 0) & (green(im) < .2) & (zb < 1e8)).astype(np.uint8), np.ones((k, k))), zb, (green(im) > .4).astype(np.uint8))
        C, m, zb, gn = S[key]; Q = C(v); x, y = np.clip(Q[:, 0].astype(int), 0, C.R - 1), np.clip(Q[:, 1].astype(int), 0, C.R - 1); vw = C.eye - v; vw /= np.linalg.norm(vw, axis=1, keepdims=True); see = Q[:, 2] < zb[y, x] + .02; out |= ((n * vw).sum(1) > .12) & see & (m[y, x] > 0); bare |= see & (gn[y, x] > 0)
    REF[0] = h; return out, bare


def stitch(D, kb, kf, sb, sf):
    """Epic's head border has twice as many points as the body border: puts it on the body border (same weights) and splits the body triangles there, so both share every border point."""
    B, Fc, Wb, Wf = D[kb + "V"].astype(float), D[kf + "V"].astype(float), D[kb + "W"], D[kf + "W"].copy(); Fb, Ub = D[kb + "F"][sb].copy(), D[kb + "UV"][sb].copy()

    def rim(V, F): W, inv = weld(V, 1e-5); f = inv[F]; e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); e, c = np.unique(e, axis=0, return_counts=True); b = e[c == 1]; first = np.zeros(len(W), int); first[inv[::-1]] = np.arange(len(V))[::-1]; return inv, b, first
    ib, eb, b0 = rim(B, Fb); jf, ef, f0 = rim(Fc, D[kf + "F"][sf]); top = B[:, 2].max(); keep = B[b0[eb]][:, :, 2].min(1) > top - .28; ew = eb[keep]; eb = b0[ew]; rf = f0[np.unique(ef)]; rf = rf[Fc[rf][:, 2] < top + .012]; a, b = B[eb[:, 0]], B[eb[:, 1]]; ab = b - a
    q = Fc[rf][:, None] - a[None]; t = np.clip((q * ab).sum(2) / np.maximum((ab**2).sum(1), 1e-12), 0, 1); d = np.linalg.norm(q - ab * t[..., None], axis=2); k = d.argmin(1); r = np.arange(len(rf)); tt = t[r, k]; ok = d[r, k] < .035; to = np.full(len(rf), -1); cor = np.unique(eb); dd, m = cKDTree(Fc[rf]).query(B[cor]); used = {}
    for c_, x, y in sorted(zip(dd, m, cor)):                                # every corner of the body border gets its own head point
        if x not in used and c_ < .035: used[x] = y; to[x] = y
    nv, nw, tri = [], [], {}; f_ = ib[Fb]
    for n, f in enumerate(f_):
        for e in range(3): tri[tuple(sorted((f[e], f[(e + 1) % 3])))] = (n, e)
    per = {}
    for x in range(len(rf)):
        if ok[x] and to[x] < 0:
            if tt[x] < .02: to[x] = eb[k[x], 0]
            elif tt[x] > .98: to[x] = eb[k[x], 1]
            else: per.setdefault(k[x], []).append((tt[x], x))
    dead, af, au = [], [], []
    for e_, L in per.items():
        n, e = tri[tuple(sorted(ew[e_]))]; f, u = Fb[n], Ub[n]; A_, B_, C_ = e, (e + 1) % 3, (e + 2) % 3; flip = ib[f[A_]] != ew[e_][0]; L.sort(reverse=bool(flip)); prev, pu = f[A_], u[A_]; dead.append(n)
        for t_, x in L: v = len(B) + len(nv); nv.append(a[e_] + ab[e_] * t_); nw.append(Wb[eb[e_, 0]] * (1 - t_) + Wb[eb[e_, 1]] * t_); to[x] = v; w = 1 - t_ if flip else t_; cu = u[A_] * (1 - w) + u[B_] * w; af.append((prev, v, f[C_])); au.append((pu, cu, u[C_])); prev, pu = v, cu
        af.append((prev, f[B_], f[C_])); au.append((pu, u[B_], u[C_]))
    if af: live = np.ones(len(Fb), bool); live[dead] = False; Fb, Ub, B, Wb = np.vstack([Fb[live], af]), np.concatenate([Ub[live], np.array(au, Ub.dtype)]), np.vstack([B, nv]), np.vstack([Wb, np.array(nw, Wb.dtype)])
    same, j = np.zeros(len(Fc), bool), np.zeros(len(Fc), int); w0 = {int(jf[v]): n for n, v in enumerate(rf) if to[n] >= 0}
    for v in range(len(Fc)):                                                # all copies of a border point (split at texture seams) move together
        n = w0.get(int(jf[v]))
        if n is not None: Fc[v] = B[to[n]]; Wf[v] = Wb[to[n]]; same[v] = True; j[v] = to[n]
    return [B, Fc], [Wb, Wf], Fb.astype(int), Ub, same, j


def finish(i, S):
    c, D = S["c"], S["D"]; T = TIER[c["tier"]]; names = [str(x) for x in np.load(RAW + "npz/SKM_Manny_Simple.npz")["names"]]; ix = {n: k for k, n in enumerate(names)}; bones = D["bones"].copy(); V, F, UV = S["V"], S["F"], S["UV"]; out = {}
    # weights of the cloth
    nb = len(D["Body1_V"]); WB = np.vstack([D["Body1_W"], D["Face1_W"]]); SW = (WB[S["FB"][S["pf"]]] * S["pw"][..., None]).sum(1); SP_, SN, SWk = S["P"], S["N"], SW; hj = bones[ix["head"]][2, 3]; W = weights(V, F, SP_, SN, SWk, names)
    hat = np.zeros(len(V), bool); up_ = V[:, 2] > hj - (.115 if "hat" in c else .02); Fu = F[up_[F].all(1)]; lab = components(len(V), Fu)
    for l in np.unique(lab[up_]):
        m = (lab == l) & up_
        if V[m][:, 2].max() > hj + (.06 if "hat" in c else .025): hat |= m
    if hat.any():
        mix = hat[F].any(1) & ~hat[F].all(1); k = ~mix if "hat" in c else ~hat[F].any(1); log(f"  head wear {hat.sum()} points, {'kept' if 'hat' in c else 'invented by the model: removed'}"); F, UV = F[k], UV[k]; S["F"], S["UV"] = F, UV
        if "hat" in c: W[hat] = 0; W[hat, ix["head"]] = 1
        else:
            hat[:] = False; lab = components(len(V), F); ar_ = np.bincount(lab[F[:, 0]], area(V, F), minlength=lab.max() + 1); lowz = np.full(lab.max() + 1, 9.); np.minimum.at(lowz, lab, V[:, 2]); k = ~((ar_ < .03) & (lowz > hj - .16))[lab[F[:, 0]]]; F, UV = F[k], UV[k]; S["F"], S["UV"] = F, UV
    cc, cm = project(S, i, T["tex"])
    if hat.any() and "hat" in c:
        up, tilt = c["hat"]; r = np.radians(tilt); p0 = np.array([0, V[hat][:, 1].mean(), V[hat][:, 2].min() + .03]); q = V[hat] - p0; V = V.copy(); V[hat] = np.stack([q[:, 0], q[:, 1] * np.cos(r) - q[:, 2] * np.sin(r), q[:, 1] * np.sin(r) + q[:, 2] * np.cos(r)], 1) + p0 + [0, 0, up]
    if hat.any() and "hat" in c and V[hat][:, 1].min() < V[~hat][:, 1].min() - .2: pass
    if c.get("trim"):
        h = V[hat]; zm = h[:, 2].min() + .62 * np.ptp(h[:, 2]); side = h[(np.abs(h[:, 0]) > .036) & (np.abs(h[:, 0]) < .066)]; cy = side[side[:, 2] > zm][:, 1].min(); bad = hat & (np.abs(V[:, 0]) < .036) & (V[:, 1] < cy - .006)
        for q in np.where(bad)[0]: m_ = np.abs(side[:, 1] - V[q, 1]) < .012; bad[q] = V[q, 2] > (side[m_, 2].max() if m_.any() else h[:, 2].min() + .02) + .006
        log("  floating badge", bad.sum()); k = ~bad[F].any(1); F, UV = F[k], UV[k]; S["F"], S["UV"] = F, UV
    log("  hat points", hat.sum()); CQ, CN, _, _ = surf(V, F, .004)
    # hidden body, per LOD
    H = {"roots": []}; H["src"] = {}; parts = []
    for k in ("hair", "beard", "stache", "brows"):
        g = c.get(k, "")
        if not g or g.startswith("bake:") or not os.path.exists(RAW + f"npz/groom_{g}.npz"): continue
        v, f, u = groom(g, 2, D); t = tga(g + "_CardsAtlas_Tangent"); r = np.ones(len(v), bool)
        if t is not None and t.shape[2] > 3: q = sample(np.ascontiguousarray(t[..., 3]), u); q = q[..., 0] if q.ndim == 3 else q; r = np.zeros(len(v), bool); r[f[q < 60]] = True
        full = k == "hair" and not any(q_ in g for q_ in ("Fringe", "Bangs", "Layered", "Messy", "Casual", "Pixie", "Bob", "Straight")); w_ = surf(v, f, .005)[0] if full else v[r]
        if k != "brows": H["roots"].append((g, w_))
    vis_uv = []; LOD = []
    for L in range(4):
        P = {}
        ks = [f"Body{T['body'][L]}_", f"Face{T['head'][L]}_"]; fs = [skin_faces(D, k[:4], k[4]) for k in ks]; vs, Wq, Fb_, Ub_, same, j = stitch(D, *ks, *fs); nb_ = len(vs[0])
        rep = np.r_[np.arange(nb_), np.where(same, j, nb_ + np.arange(len(vs[1])))]; v = np.vstack(vs); allF = rep[np.vstack([Fb_, D[ks[1] + "F"][fs[1]] + nb_])]                                  # head and body as one skin: no cracks where they meet
        n = vnormals(v, allF)[rep]; d = cover(v, n, CQ, CN, .075); cv_, bare = covered(S, i, v, n); cv_ &= v[:, 2] < hj - .06; d = np.where(cv_ & np.isinf(d), 0, d)[rep]; cov = np.isfinite(d); e = edges(allF)
        op = ~cov; eo = e[op[e].all(1)]; lb = connected_components(sp.coo_matrix((np.ones(len(eo)), (eo[:, 0], eo[:, 1])), (len(v),) * 2), directed=False)[1]; nb = np.bincount(lb, op, minlength=lb.max() + 1); cb = np.bincount(lb, op & bare, minlength=lb.max() + 1); lone = op & (cb[lb] < .10 * nb[lb]) & (v[:, 2] < hj - .08); d[lone] = 0; cov |= lone          # skin that no picture shows (armpits below a sleeve) is hidden too
        depth = np.where(cov, 9, 0).astype(float); ln = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
        for _ in range(30): np.minimum.at(depth, e[:, 0], depth[e[:, 1]] + ln); np.minimum.at(depth, e[:, 1], depth[e[:, 0]] + ln)     # way to the nearest visible skin
        depth = np.where(cov, depth, 0)[rep]; foot = np.zeros(len(v), bool)
        for sd in S["closed"]: foot |= (v[:, 2] < c.get("foot_z", .075)) & (v[:, 0] * sd > 0)
        shrink = np.clip(depth / .018, 0, 1) * np.where(cov, np.clip(.011 - np.where(cov, d, 0), 0, .014), 0); v = (v - n * shrink[:, None])[rep]; keep = (depth[allF] < .035).any(1) & ~foot[allF].any(1); nf = len(Fb_)
        for q, (part, k) in enumerate(zip(("Body", "Face"), ks)):
            sl = slice(0, nb_) if q == 0 else slice(nb_, None); kp = keep[:nf] if q == 0 else keep[nf:]; f, u = (Fb_[kp], Ub_[kp]) if q == 0 else (D[k + "F"][fs[q]][kp], D[k + "UV"][fs[q]][kp]); P[part] = (v[sl], f, u / [2, 1], n[sl], Wq[q])
            if L == 0: vis_uv.append(u / [2, 1])
        LOD.append(P)
    col, nrm, orm, E = skin_atlas(S, i, H, dict(uv=np.concatenate(vis_uv))); A = hair_atlas(c); log("  skin and hair atlas")
    tdir = ROOT + "Characters/Textures/"; ow = S["mr"]; cn = cv2.resize(S["nm"], (T["tex"], T["tex"]), interpolation=cv2.INTER_AREA) if S["nm"] is not None else None; ow = cv2.resize(ow, (T["tex"] // 2,) * 2, interpolation=cv2.INTER_AREA)
    sz = (T["skin"], T["skin"] // 2)
    if c.get("calm") and cn is not None:                               # the same plain spot gets a flat normal map
        ib_, bb_ = texels(S["UV"], cn.shape[0]); mk = ib_ >= 0; Xc = (S["V"][S["F"][ib_[mk]]] * bb_[mk][..., None]).sum(1); w_ = np.zeros(cn.shape[:2], np.float32)
        for x_, z_, r_ in c["calm"]: w_[mk] = np.maximum(w_[mk], (1 - sst(np.hypot(Xc[:, 0] - x_, Xc[:, 2] - z_), r_ * .7, r_ * 1.25)) * (Xc[:, 1] < .02))
        cn = np.clip(cn * (1 - w_[..., None]) + np.array([255, 128, 128], np.float32) * w_[..., None], 0, 255).astype(np.uint8)
    for n_, im in (("Cloth_C", cc), ("Cloth_N", cn), ("Cloth_ORM", ow), ("Skin_C", cv2.resize(col, sz, interpolation=cv2.INTER_AREA)), ("Skin_N", cv2.resize(nrm, sz, interpolation=cv2.INTER_AREA)), ("Skin_ORM", cv2.resize(orm, (2048, 1024), interpolation=cv2.INTER_AREA)), ("Hair_A", A)): wr(f"{tdir}{i}_{n_}.png", im)
    # height and scale
    z0 = V[:, 2].min() if V[:, 2].min() < .03 else min(0, D["Body1_V"][:, 2].min()); top = D["Face1_V"][:, 2].max(); k = c["h"] / (top - z0); tf = lambda v: np.stack([v[:, 0] * k, v[:, 1] * k, (v[:, 2] - z0) * k], 1); log(f"  sole at {z0 * 1000:.0f} mm, scale {k:.3f}")
    b = bones.copy(); mv = [q for q, n in enumerate(names) if n not in ("root", "ik_foot_root", "ik_hand_root", "interaction")]; b[mv, :2, 3] *= k; b[mv, 2, 3] = (b[mv, 2, 3] - z0) * k; out["names"] = np.array(names); out["parents"] = np.load(RAW + "npz/SKM_Manny_Simple.npz")["parents"]; out["bones"] = b
    CT = cKDTree(CQ); tris = []
    for L in range(4):
        P = LOD[L]; vs, fs, us, ws, ns = [], [], [], [], []; o = 0
        for part in ("Body", "Face"): v, f, u, n, w = P[part]; vs.append(v); fs.append(f + o); us.append(u); ws.append(w); ns.append(n); o += len(v)
        lod = T["head"][L]; nm = [str(x) for x in D[f"Face{lod}_mats"]]; q = [z for z, x in enumerate(nm)]; mi = D[f"Face{lod}_MI"]
        # eyes: the two sphere like groups; found by their place, because the slot names shift at the lower LODs
        eyes = []; f3 = D[f"Face{lod}_F"]; v3 = D[f"Face{lod}_V"].astype(float); u3 = D[f"Face{lod}_UV"]; ref = [D["Face0_V"][np.unique(D["Face0_F"][np.isin(D["Face0_MI"], [z for z, x in enumerate(str(y) for y in D["Face0_mats"]) if x.startswith(side)])])].mean(0) for side in ("eyeLeft", "eyeRight")]
        for z in np.unique(mi):
            g = f3[mi == z]; ce = v3[np.unique(g)].mean(0); ex = np.ptp(v3[np.unique(g)], axis=0)
            for s_, rf in enumerate(ref):
                if np.linalg.norm(ce - rf) < .006 and ex.max() < .035 and ex.min() > .01: eyes.append((s_, z))
        for s_, z in eyes: g = f3[mi == z]; x, y, h = E[s_]; u = u3[mi == z]; vs.append(v3); fs.append(g + o); us.append(np.stack([(x + u[..., 0] * h) / 4096, 1 - (y + (1 - u[..., 1]) * h) / 2048], -1)); ws.append(D[f"Face{lod}_W"]); ns.append(vnormals(v3, f3)); o += len(v3)
        def pack(tag, vs, fs, us, ws, ns=None):
            v, f, u, w = np.vstack(vs), np.vstack(fs), np.concatenate(us), np.vstack(ws); us_ = np.unique(f); m = np.full(len(v), -1); m[us_] = np.arange(len(us_)); j, wt = limit(w[us_]); out.update({f"L{L}_{tag}_V": tf(v[us_]).astype(np.float32), f"L{L}_{tag}_F": m[f].astype(np.int32), f"L{L}_{tag}_UV": u.astype(np.float32), f"L{L}_{tag}_J": j, f"L{L}_{tag}_W": wt})
            if ns is not None: out[f"L{L}_{tag}_N"] = np.vstack(ns)[us_].astype(np.float32)
            return len(f)
        a = pack("Skin", vs, fs, us, ws, ns); vs, fs, us, ws, ns = [], [], [], [], []; o = 0; ce = D["Face0_V"].astype(float); ce = np.array([0, (ce[:, 1].max() + ce[:, 1].min()) / 2 + .01, ce[:, 2].max() - .105])
        for k_ in ("hair", "beard", "stache", "brows"):
            g = c.get(k_, "")
            if not g or g.startswith("bake:") or not os.path.exists(RAW + f"npz/groom_{g}.npz") or (k_ == "brows" and (L > 0 or c["tier"] == "crowd")): continue
            hl = min(7, T["hair"][L] + (c.get("hl", 0) if k_ == "hair" else 0)) if k_ != "brows" else 2; v, f, u = groom(g, hl, D); solid = hl >= 5
            if hat.any() and k_ == "hair":                                 # under a hat only the hair outside of it stays
                n = v - ce; n /= np.linalg.norm(n, axis=1, keepdims=True); dd, _ = cKDTree(V[hat]).query(v); un = np.isfinite(cover(v, n, surf(V, F[hat[F].all(1)], .004)[0], None, .05)); f_ = ~un[f].any(1); f, u = f[f_], u[f_]
            if not len(f): continue
            n = v - ce; n[:, 2] *= .8; n /= np.linalg.norm(n, axis=1, keepdims=True); w = np.zeros((len(v), len(names)), np.float32); w[:, ix["head"]] = 1; low = sst(hj + .01 - v[:, 2], 0, .11) if k_ == "hair" else np.zeros(len(v))
            if low.max() > 0: dd, j = cKDTree(SP_).query(v, k=40); w = w * (1 - low[:, None]) + SWk[j].mean(1) * low[:, None]
            if k_ == "hair" and low.max() > 0:                             # long hair stays outside the clothes
                dd, j = CT.query(v); q_ = (v - CQ[j]); sd = (q_ * CN[j]).sum(1); push = (dd < .03) & (sd < .004) & (v[:, 2] < hj); v = v.copy(); v[push] += CN[j[push]] * (.006 - sd[push])[:, None]
            vs.append(v); fs.append(f + o); us.append(slot_uv(u % 1.0 if solid else u, "solid" if solid else k_)); ws.append(w); ns.append(n); o += len(v)
        z = [q_ for q_, x in enumerate(nm) if x.startswith("eyelashes")]; g = f3[np.isin(mi, z)] if L < 2 else f3[:0]
        if L < 2 and len(g): vs.append(v3); fs.append(g + o); us.append(slot_uv(u3[np.isin(mi, z)], "lash")); ws.append(D[f"Face{lod}_W"]); ns.append(vnormals(v3, f3)); o += len(v3)
        h_ = pack("Hair", vs, fs, us, ws, ns) if vs else 0; tris.append((a, h_))
    j, wt = limit(W); out.update(Cloth_V=tf(V).astype(np.float32), Cloth_F=F.astype(np.int32), Cloth_UV=UV.astype(np.float32), Cloth_J=j, Cloth_W=wt, ratios=np.array([{"hero": 29000, "named": 21500, "crowd": 11000}[c["tier"]] * q_ / len(F) for q_ in (1, .42, .16, .06)])); os.makedirs(RAW + "fit", exist_ok=True); np.savez(RAW + f"fit/{i}.npz", **out); log(f"  skin / hair triangles per LOD {tris}, cloth {len(F)}"); return out


def look(i, o):
    """Contact sheet of the finished parts in the bind pose."""
    t = lambda n: cv2.imdecode(np.fromfile(ROOT + f"Characters/Textures/{i}_{n}.png", np.uint8), cv2.IMREAD_UNCHANGED); A = t("Hair_A"); hc = hexc(cast(i)["hc"]); tint = np.clip(hc * (.55 + .9 * A[..., :1].astype(np.float32) / 255) * np.where(A[..., 2:3] < 8, .15, 1), 0, 255).astype(np.uint8)
    def P(L): return [dict(V=o["Cloth_V"], F=o["Cloth_F"], UV=o["Cloth_UV"], tex=t("Cloth_C")), dict(V=o[f"L{L}_Skin_V"], F=o[f"L{L}_Skin_F"], UV=o[f"L{L}_Skin_UV"], N=o[f"L{L}_Skin_N"], tex=t("Skin_C"))] + ([dict(V=o[f"L{L}_Hair_V"], F=o[f"L{L}_Hair_F"], UV=o[f"L{L}_Hair_UV"], N=o[f"L{L}_Hair_N"], tex=tint, alpha=A[..., 3].astype(np.float32) / 255, cut=.25)] if f"L{L}_Hair_V" in o else [])
    h = cast(i)["h"]; p = P(0); a = np.hstack([view(p, y, 900, (0, 0, h / 2), h * 1.12) for y in (0, -40, 180)]); b = np.hstack([view(p, 0, 675, (0, 0, h - .16), .5), view(p, -50, 675, (0, 0, h - .16), .5), view(p, 180, 675, (0, 0, h - .3), .8), view(p, -20, 675, (0, 0, h * .55), .9)]); wr(RAW + f"fit/{i}_2.png", np.vstack([a, b]))


if __name__ == "__main__":
    for i in sys.argv[1].split(","):
        S = prepare(i)
        if "--dbg" in sys.argv:
            cc, _ = project(S, i, 2048); P_ = lambda t: [view([dict(V=S["V"], F=S["F"], UV=S["UV"], tex=t)], y, 700, (0, 0, .12), .5) for y in (-60, 60, 180)]; wr(f"{RAW}fit/{i}_dbg.png", np.vstack([np.hstack(P_(S["bc"])), np.hstack(P_(cc))])); continue
        if "--raw" in sys.argv:
            parts = [dict(V=S["VB"], F=S["FB"], colour=(120, 150, 200)), dict(V=S["V"], F=S["F"], UV=S["UV"], tex=S["bc"])]; X, F, UV = S["raw"]
            a = [view([dict(V=X, F=F, UV=UV, tex=S["bc"])], y, 800) for y in (0, 180)] + [view(parts, y, 800) for y in (0, 45, 90, 180)]; wr(f"{RAW}fit/{i}_1.png", np.vstack([np.hstack(a[:3]), np.hstack(a[3:])]))
        o = finish(i, S); look(i, o); log("done", i)
