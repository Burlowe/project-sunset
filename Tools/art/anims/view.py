"""Small software renderer for contact sheets: skinned mannequin, ground grid with contact shadow, boxes as props. Left limbs are tinted blue, right limbs orange, so that a crossed or swapped limb is easy to see."""
import numpy as np, cv2, numba as nb
from skel import *

_cache = {}


def body(name="SKM_Manny_Simple"):
    if name not in _cache:
        m = np.load(REF + name + ".npz"); P, Q = m["local"][None, :, :3].copy(), m["local"][None, :, 3:7].copy(); gp, gq = fk(P, qn(Q)); n = [str(x) for x in m["names"]]; col = np.ones((len(m["v"]), 3), np.float32) * A(.80, .80, .82)
        side = np.array([1 if x.endswith("_l") else 2 if x.endswith("_r") else 0 for x in n])[m["wi"][:, 0]]; col[side == 1] = A(.50, .66, .88); col[side == 2] = A(.92, .66, .45)
        _cache[name] = dict(v=m["v"].astype(float), t=m["t"], wi=m["wi"], w=m["w"].astype(float), bp=gp[0], bq=gq[0], col=col, P=P[0], names=n)
    return _cache[name]


def skin(b, GP, GQ):
    """one frame"""
    d = qm(GQ, qc(b["bq"])); t = GP - qv(d, b["bp"]); out = np.zeros_like(b["v"])
    for k in range(4 if (b["w"][:, 4:].max() < .02) else 8):
        i, w = b["wi"][:, k], b["w"][:, k:k + 1]; on = w[:, 0] > 0; out[on] += w[on] * (qv(d[i[on]], b["v"][on]) + t[i[on]])
    return out


@nb.njit(cache=True, fastmath=True)
def raster(p, z, tri, shade, img, zb):
    H, W = zb.shape
    for k in range(len(tri)):
        a, b, c = tri[k]; x0, y0, x1, y1, x2, y2 = p[a, 0], p[a, 1], p[b, 0], p[b, 1], p[c, 0], p[c, 1]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        lx, hx = max(0, int(np.floor(min(x0, x1, x2)))), min(W - 1, int(np.ceil(max(x0, x1, x2)))); ly, hy = max(0, int(np.floor(min(y0, y1, y2)))), min(H - 1, int(np.ceil(max(y0, y1, y2))))
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                u = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / ar; v = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / ar; w = 1 - u - v
                if u < -1e-4 or v < -1e-4 or w < -1e-4: continue
                d = u * z[a] + v * z[b] + w * z[c]
                if d < zb[y, x]:
                    zb[y, x] = d
                    for ch in range(3): img[y, x, ch] = u * shade[a, ch] + v * shade[b, ch] + w * shade[c, ch]


def vnormals(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); out = np.zeros_like(v)
    for k in range(3): np.add.at(out, t[:, k], n)
    return norm(out)


BOX_F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])


def box(lo, hi):
    """box prop from two corners: flat shaded vertices"""
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float); v = c[BOX_F].reshape(-1, 3); return v, np.arange(36).reshape(-1, 3)


def rod(a, b, r=1.4, seg=10):
    """round stick between two points"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = norm(b - a); u = norm(np.cross(d, A(.3, .2, .9))); w = np.cross(d, u); an = np.linspace(0, 2 * np.pi, seg, endpoint=False); ring = np.cos(an)[:, None] * u + np.sin(an)[:, None] * w
    v = np.concatenate([a + ring * r, b + ring * r]); t = np.array([(i, (i + 1) % seg, seg + i) for i in range(seg)] + [((i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]); return v, t


class Cam:
    """az: 0 = seen from the front, 90 = from the character's left, 180 = from behind (degrees); el: camera height angle"""
    def __init__(s, az, el, target, height, size):
        a, e = np.radians(az), np.radians(el); s.d = -A(np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)); s.r = norm(np.cross(A(0, 0, 1), s.d)); s.u = -np.cross(s.r, s.d) if False else np.cross(s.d, s.r); s.t = np.asarray(target, float); s.w, s.h = size; s.k = s.h / height
        if s.u[2] < 0: s.u = -s.u
    def pr(s, v): q = v - s.t; return np.stack([s.w / 2 + (q @ s.r) * s.k, s.h / 2 - (q @ s.u) * s.k], -1), q @ s.d


def shot(GP, GQ, cam, props=(), mesh="SKM_Manny_Simple", floor=True):
    b = body(mesh); v = skin(b, GP, GQ); n = vnormals(v, b["t"]); W, H = cam.w, cam.h; img = np.full((H, W, 3), .20, np.float32); zb = np.full((H, W), 1e9)
    if floor:
        yy, xx = np.mgrid[0:H, 0:W]; k = cam.k                                                           # ray per pixel against z = 0
        o = cam.t + ((xx - W / 2) / k)[..., None] * cam.r + ((H / 2 - yy) / k)[..., None] * cam.u; dz = cam.d[2]
        if abs(dz) > 1e-3:
            s = -o[..., 2] / dz; g = o + s[..., None] * cam.d; line = ((np.abs((g[..., 0] + 25) % 50 - 25) < .5) | (np.abs((g[..., 1] + 25) % 50 - 25) < .5)); base = np.where(line[..., None], .38, .30) * np.ones(3)
            sh = np.zeros((H, W), np.float32); sv = v.copy(); L = A(.25, -.2, 1.); sv = sv - sv[:, 2:3] * L / L[2]; sp, _ = cam.pr(sv); cv2.fillPoly(sh, [], 1) if False else None
            m = np.zeros((H, W), np.float32); z0 = np.zeros((H, W)) + 1e9; tmp = np.zeros((H, W, 3), np.float32); raster(sp, np.zeros(len(sp)), b["t"], np.ones((len(sp), 3), np.float32), tmp, z0); m = cv2.GaussianBlur(tmp[..., 0], (0, 0), 1.6)
            img = (base * (1 - .6 * m[..., None])).astype(np.float32); zb = np.where(np.abs(s) < 1e8, s + 0., 1e9)
    key, fill = norm(A(.5, .7, 1.)), norm(A(-.8, .3, .2))
    def light(n, c): d = np.clip(n @ key, 0, 1)[:, None]; f = np.clip(n @ fill, 0, 1)[:, None]; up = (n[:, 2:3] * .5 + .5); rim = (1 - np.abs(n @ cam.d))[:, None]**3; return (c * (.62 * d + .16 * f + .30 * up) + .10 * rim).astype(np.float32)
    for lo, hi, *c in props:
        pv, pt = rod(lo[1:4], hi) if len(lo) == 4 else box(lo, hi); pn = vnormals(pv, pt); pc = A(*(c[0] if c else (.45, .42, .40))); pn = np.where((pn @ cam.d)[:, None] > 0, -pn, pn); p, z = cam.pr(pv); raster(p, z, pt, light(pn, pc), img, zb)
    n = np.where((n @ cam.d)[:, None] > 0, -n, n) if False else n; f = np.sign((n * (v - v.mean(0))).sum()); n = n * (1 if f >= 0 else -1); p, z = cam.pr(v); raster(p, z, b["t"], light(n, b["col"]), img, zb); return np.clip(img, 0, 1)


def sheet(name, P, Q, fps=30, frames=8, views=((90, 6), (20, 8)), size=(230, 330), height=215, center=None, props=(), mesh="SKM_Manny_Simple", follow=False, out=None, pick=None, last=True):
    """8 frames x 2 angles. follow: camera moves with the pelvis (else fixed on center)."""
    F = len(P); idx = pick if pick is not None else np.unique(np.linspace(0, F - 1 if last else F - 1 - (F - 1) / frames, frames).round().astype(int)); GP, GQ = fk(P[idx], Q[idx]); rows = []
    for az, el in views:
        row = []
        for j, i in enumerate(idx):
            c = A(GP[j, 1, 0], GP[j, 1, 1], height * .43) if follow else A(*((center(i) if callable(center) else center) or (0, 0, height * .43))); im = shot(GP[j], GQ[j], Cam(az, el, c, height, size), props(i) if callable(props) else props, mesh); im = (im**(1 / 1.6) * 255).astype(np.uint8)[..., ::-1].copy(); cv2.putText(im, f"{i / fps:.2f}s", (6, 16), 0, .42, (255, 255, 255), 1, cv2.LINE_AA); row.append(im)
        rows.append(np.hstack(row))
    S = np.vstack(rows); cv2.putText(S, name, (6, S.shape[0] - 8), 0, .5, (120, 255, 255), 1, cv2.LINE_AA)
    out = out or f"{OUT}_preview/{name}.png"; os.makedirs(os.path.dirname(out), exist_ok=True); cv2.imwrite(out, S); return S
