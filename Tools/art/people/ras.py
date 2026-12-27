"""Small CPU rasteriser (numba): triangle id + barycentrics per pixel. Used for previews, for picture projection (visibility) and for baking in UV space."""
import numpy as np, numba as nb, cv2, os


@nb.njit(cache=True)
def _ras(P, F, W, H, idb, bary, zb, cull):
    for f in range(len(F)):
        a, b, c = P[F[f, 0]], P[F[f, 1]], P[F[f, 2]]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9 or (cull != 0 and d * cull < 0): continue
        x0 = max(0, int(np.floor(min(a[0], b[0], c[0]) - .5))); x1 = min(W - 1, int(np.ceil(max(a[0], b[0], c[0]) - .5))); y0 = max(0, int(np.floor(min(a[1], b[1], c[1]) - .5))); y1 = min(H - 1, int(np.ceil(max(a[1], b[1], c[1]) - .5)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5; w0 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d; w1 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d; w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                if z < zb[y, x]: zb[y, x] = z; idb[y, x] = f; bary[y, x, 0] = w0; bary[y, x, 1] = w1; bary[y, x, 2] = w2


def raster(P, F, W, H, cull=0):
    """P (n,3): pixel x, pixel y (down), depth. Returns id (-1 = empty), barycentrics, depth."""
    i = np.full((H, W), -1, np.int32); b = np.zeros((H, W, 3), np.float32); z = np.full((H, W), 1e9, np.float32); _ras(np.asarray(P, np.float64), np.asarray(F, np.int64), W, H, i, b, z, cull); return i, b, z


@nb.njit(cache=True)
def _peel(P, F, UV, A, W, H, idb, bary, zb, cut):
    ah, aw = A.shape
    for f in range(len(F)):
        a, b, c = P[F[f, 0]], P[F[f, 1]], P[F[f, 2]]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        x0 = max(0, int(np.floor(min(a[0], b[0], c[0]) - .5))); x1 = min(W - 1, int(np.ceil(max(a[0], b[0], c[0]) - .5))); y0 = max(0, int(np.floor(min(a[1], b[1], c[1]) - .5))); y1 = min(H - 1, int(np.ceil(max(a[1], b[1], c[1]) - .5)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5; w0 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d; w1 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d; w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                if z >= zb[y, x]: continue
                u = w0 * UV[f, 0, 0] + w1 * UV[f, 1, 0] + w2 * UV[f, 2, 0]; v = w0 * UV[f, 0, 1] + w1 * UV[f, 1, 1] + w2 * UV[f, 2, 1]
                if A[min(ah - 1, max(0, int((1 - v % 1.0) * ah))), min(aw - 1, max(0, int(u % 1.0 * aw)))] < cut: continue
                zb[y, x] = z; idb[y, x] = f; bary[y, x, 0] = w0; bary[y, x, 1] = w1; bary[y, x, 2] = w2


def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def sample(img, uv):
    """Bilinear lookup; uv (..., 2) with v up."""
    h, w = img.shape[:2]; s = uv.shape[:-1]; m = np.stack([(uv[..., 0] % 1.0) * w - .5, (1 - uv[..., 1] % 1.0) * h - .5], -1).reshape(-1, 1, 2).astype(np.float32); out = []
    for i in range(0, len(m), 30000): out.append(cv2.remap(img, m[i:i + 30000], None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, *img.shape[2:]))
    return np.concatenate(out).reshape(*s, *img.shape[2:]) if out else np.zeros((*s, *img.shape[2:]), img.dtype)


def view(parts, yaw=0, size=900, centre=(0, 0, .92), span=2.0, pitch=0, ss=2, bg=(200, 205, 210)):
    """parts: dicts V, F, UV (m,3,2) or None, tex (BGR uint8) or colour, alpha (optional h,w 0..1), N (optional). The camera stands at yaw degrees around the figure (0 = front, looks at the face at -Y)."""
    S = size * ss; img = np.zeros((S, S, 3), np.float32); img[:] = np.float32(bg); zb = np.full((S, S), 1e9, np.float32); a, p = np.radians(yaw), np.radians(pitch); L = np.array([-.35, -.75, .6]); L /= np.linalg.norm(L)
    f = np.array([np.sin(a) * np.cos(p) * -1, np.cos(a) * np.cos(p), -np.sin(p)]); r = np.array([np.cos(a), np.sin(a), 0]); u = np.cross(r, f); L = r * -.35 + u * .6 - f * .75; L /= np.linalg.norm(L)
    for q in parts:
        V = np.asarray(q["V"], float) - np.array(centre); P = np.stack([(V @ r / span + .5) * S, (.5 - V @ u / span) * S, V @ f], 1); F = np.asarray(q["F"], np.int64); i = np.full((S, S), -1, np.int32); b = np.zeros((S, S, 3), np.float32)
        if not len(F): continue
        if q.get("alpha") is not None: _peel(P, F, np.asarray(q["UV"], np.float64), q["alpha"].astype(np.float32), S, S, i, b, zb, q.get("cut", .33))
        else: _ras(P, F, S, S, i, b, zb, 0)
        m = i >= 0; t = F[i[m]]; w = b[m]; N = q.get("N"); N = vnormals(np.asarray(q["V"], float), F) if N is None else N; n = (N[t] * w[..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); fl = (n @ f) > 0; n[fl] *= -1
        c = sample(q["tex"], (np.asarray(q["UV"])[i[m]] * w[..., None]).sum(1))[..., :3].astype(np.float32) if q.get("tex") is not None else np.tile(np.float32(q.get("colour", (170, 170, 170))), (len(t), 1))
        sh = .42 + .30 * (n[:, 2] * .5 + .5) + .75 * np.maximum(n @ L, 0); img[m] = 255 * np.clip((c / 255)**2.2 * sh[:, None], 0, 1)**(1 / 2.2)
    return cv2.resize(np.clip(img, 0, 255).astype(np.uint8), (size, size), interpolation=cv2.INTER_AREA)


def rd(p, f=cv2.IMREAD_COLOR): return cv2.imdecode(np.fromfile(p, np.uint8), f)


def wr(p, im): os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imencode(os.path.splitext(p)[1], im)[1].tofile(p)
