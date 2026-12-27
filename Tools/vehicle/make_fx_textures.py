"""Pictures for tyre smoke, dust, fire and skid marks, made from noise. $PY Tools/vehicle/make_fx_textures.py -> SourceArt/Vehicle/T_*.png"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Vehicle"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7); N = 256


def fbm(n, base=4, octaves=6, gain=.55):
    out = np.zeros((n, n)); a = 1.0
    for o in range(octaves):
        f = base * 2 ** o; g = rng.standard_normal((f, f)); y, x = np.mgrid[0:n, 0:n] * f / n
        out += a * map_coordinates(g, [y, x], order=3, mode="grid-wrap"); a *= gain
    return (out - out.min()) / (out.max() - out.min())


def puff():
    """R density, G threshold noise for the erosion, B light from above, all 0..1."""
    y, x = (np.mgrid[0:N, 0:N] + .5) / N * 2 - 1; h = np.full((N, N), -1.0); w1, w2 = fbm(N, 3, 5) - .5, fbm(N, 3, 5) - .5; xx, yy = x + w1 * .28, y + w2 * .28
    for _ in range(70):
        r = rng.uniform(.10, .30); d = rng.uniform(0, 1) ** .7 * (.62 - r * .5); t = rng.uniform(0, 2 * np.pi); cx, cy = d * np.cos(t), d * np.sin(t)
        q = r * r - (xx - cx) ** 2 - (yy - cy) ** 2; h = np.maximum(h, np.where(q > 0, np.sqrt(np.maximum(q, 0)) + .35 * np.sqrt(max(0, .5 - d * d)), -1))
    h = np.maximum(h, 0); hs = gaussian_filter(h, 2.2) + .05 * (fbm(N, 10, 4) - .5) * (h > 0); gy, gx = np.gradient(gaussian_filter(hs, 1.5)); nz = 1 / np.sqrt(1 + (gx * N / 2 * .9) ** 2 + (gy * N / 2 * .9) ** 2)
    light = np.clip(.62 + .55 * (gy * N / 2 * .9) * nz + .15 * nz, 0, 1)      # image row 0 is the top
    dens = np.clip(gaussian_filter(h, 5) * 2.2, 0, 1) * np.clip((1 - np.hypot(x, y)) * 3.2, 0, 1); dens *= .55 + .45 * fbm(N, 6, 5)
    return np.stack([dens / dens.max(), fbm(N, 5, 6), gaussian_filter(light, 1.0)], -1)


atlas = np.concatenate([np.concatenate([puff(), puff()], 1), np.concatenate([puff(), puff()], 1)], 0)
Image.fromarray((np.clip(atlas, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_Puff.png"))
# skid mark: across = x, along = y (tiles). R rubber density
x = np.linspace(0, 1, 128); edge = np.clip(np.minimum(x, 1 - x) * 9, 0, 1); ribs = .72 + .28 * (np.cos(x * np.pi * 2 * 5) > -.55); shoulders = 1 + .35 * np.exp(-((x - .12) / .07) ** 2) + .35 * np.exp(-((x - .88) / .07) ** 2)
n = fbm(256, 8, 6)[:, :128]; streak = gaussian_filter(rng.random((256, 128)), (24, .7), mode="wrap"); streak = (streak - streak.min()) / (streak.max() - streak.min())
s = edge * ribs * shoulders * (.45 + .4 * n + .45 * streak); Image.fromarray((np.clip(s / 1.35, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_Skid.png"))
print("OK", OUT)
