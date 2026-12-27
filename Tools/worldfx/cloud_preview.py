"""Numpy preview of M_Clouds (shapes and light only), to tune the density function without Unreal.  $PY Tools/worldfx/cloud_preview.py out.png [sun elevation]"""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
A = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "World"); load = lambda n: np.asarray(Image.open(f"{A}/{n}.png"), np.float32) / 255
WE = load("T_CloudWeather"); at = load("T_CloudNoise"); VO = np.stack([at[(i // 16) * 128:(i // 16 + 1) * 128, (i % 16) * 128:(i % 16 + 1) * 128] for i in range(128)])      # z, y, x
sat = lambda x: np.clip(x, 0, 1); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(sat((x - a) / (b - a)))
tex2 = lambda c, u, v: map_coordinates(WE[..., c], [(v % 1) * 1024, (u % 1) * 1024], order=1, mode="grid-wrap"); tex3 = lambda c, x, y, z: map_coordinates(VO[..., c], [(z % 1) * 128, (y % 1) * 128, (x % 1) * 128], order=1, mode="grid-wrap")
BOT, HGT = 1350., 5200.; OFF = np.array([5200., 9100.])


def density(P, W, detail=True):
    """The same steps as in materials_ue.py. P metres, x north y east z up."""
    h = (P[2] - BOT) / HGT; q = [(P[0] + OFF[0]) / 4333.33, (P[1] + OFF[1]) / 4333.33, P[2] / 4333.33]; n = tex3(0, q[1], q[0], q[2]); far = np.hypot(P[0], P[1])
    wr = (tex3(3, q[1] * .5, q[0] * .5, q[2] * .5) - .5) * .05; u, v = (P[1] + OFF[1]) / 26000 + wr, (P[0] + OFF[0]) / 26000 - wr; r, g = tex2(0, u, v), tex2(1, u, v); inside = (h > 0) & (h < 1)
    m = sat((r - (1 - W["cover"])) / .42); m = m * (2 - m); hh = h / (.08 + .34 * W["type"]); cum = sat(m * 1.3 - (np.maximum(hh, 0) ** 1.5 * .8 + .28)) * ss(0, .02, h)
    a = sat((g - (1 - W["alto"])) / .34) * ss(.60, .635, h) * ss(.74, .66, h) * .55; b = np.maximum(cum, a); d = sat((b - (1 - n) * .55) / .45 * 1.2)
    if detail: k = 3.0; e = tex3(1, q[1] * k, q[0] * k, q[2] * k); er = e + (1 - 2 * e) * sat(h * 6 - .1) * .55; d = sat(d - er * .30 * (1 - d * .8) * np.exp(-far / 30000))
    return d * W["dens"] * (.030 + .055 * sat(h * 2.2)) * np.where(cum > a, 1, .32) * inside


def render(W, sun_el, w=420, hh=236, steps=110, pitch=12, density=density, az=-6):
    y, x = np.mgrid[0:hh, 0:w]; f = 1 / np.tan(np.radians(75) / 2); X = (x + .5) / w * 2 - 1; Y = (1 - (y + .5) / hh * 2) * hh / w; p = np.radians(pitch)
    d = np.stack([X, -f * np.cos(p) + Y * np.sin(p) * 1, f * np.sin(p) + Y * np.cos(p)]).reshape(3, -1); d /= np.linalg.norm(d, axis=0); el = np.radians(sun_el); S = np.array([np.sin(np.radians(az)) * np.cos(el), -np.cos(np.radians(az)) * np.cos(el), np.sin(el)]); S /= np.linalg.norm(S)
    warm = np.exp(-max(0, sun_el) / 9); sunc = np.array([1, .95 - .50 * warm, .88 - .70 * warm]) * 3.0; mu = sat((d * S[:, None]).sum(0)); z = sat(d[2])
    zen, hor = np.array([.10, .22, .50]) * (1 - .45 * warm), np.array([.55, .66, .78]) * (1 - warm) + np.array([.95, .48, .22]) * warm; sky = zen[:, None] + (hor - zen)[:, None] * np.exp(-z * 5) + sunc[:, None] * (mu ** 60 * .4 + mu ** 8 * .10)
    up = d[2] > .015; t0, t1 = np.where(up, BOT / np.maximum(d[2], .015), 0), np.where(up, np.minimum((BOT + HGT) / np.maximum(d[2], .015), 60000), 0); T = np.ones(d.shape[1]); L = np.zeros_like(d); dt = (t1 - t0) / steps; j = np.random.default_rng(1).random(d.shape[1])
    g = lambda c, k: (1 - k * k) / (1 + k * k - 2 * k * c) ** 1.5 / 12.57; cs = (d * S[:, None]).sum(0); ph = .58 * g(cs, .62) + .42 * g(cs, -.18); ph2 = .58 * g(cs, .31) + .42 * g(cs, -.09); dist = np.zeros(d.shape[1])
    for i in range(steps):
        on = np.nonzero((T > .02) & (t1 > t0) & (t0 + (i + j) * dt < t1))[0]
        if not len(on): continue
        P = d[:, on] * (t0 + (i + j) * dt)[on]; P[2] += 0; e = density(P, W); k = np.nonzero(e > 1e-5)[0]
        if not len(k): continue
        I = on[k]; Q = P[:, k]; od = np.zeros(len(k))
        for s in (60, 200, 500, 1100, 2200): od += density(Q + S[:, None] * s, W, s < 400) * s * .9
        lit = np.exp(-od) * ph[I] * 6 + .62 * np.exp(-od * .32) * ph2[I] * 6; amb = (zen * 1.1 + hor * .35)[:, None] * (.45 + .55 * sat((Q[2] - BOT) / 1200)); st = e[k] * dt[I]; a = 1 - np.exp(-st); L[:, I] += T[I] * a * (sunc[:, None] * lit * .75 + amb); dist[I] += T[I] * a * (t0 + i * dt)[I]; T[I] *= 1 - a
    A = 1 - T; far = np.where(A > .01, 1 - np.exp(-dist / np.maximum(A, .01) / 38000), 0); c = L * (1 - far) + sky * far * A + sky * T; c = 1 - np.exp(-c * 1.15); return (np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(3, hh, w).transpose(1, 2, 0)


WX = dict(clear=dict(cover=.30, type=.32, alto=.30, dens=.8), partly=dict(cover=.42, type=.50, alto=.44, dens=1), overcast=dict(cover=.95, type=.36, alto=.90, dens=1), storm=dict(cover=1.05, type=1, alto=.95, dens=1.8))
if __name__ == "__main__":
    rows = [[render(WX[k], e) for k in ("clear", "partly", "overcast")] for e in (40, 5)] + [[render(WX[k], 8, az=80) for k in ("clear", "partly", "overcast")]]; Image.fromarray(np.vstack([np.hstack(r) for r in rows])).save(sys.argv[1])
