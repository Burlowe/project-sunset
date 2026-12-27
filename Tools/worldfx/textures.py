"""Numpy: every texture of the world effects, written to SourceArt/World/*.png (imported by assets_ue.py). Run with $PY."""
import os, sys
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "World"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1959)
unit = lambda a: (a - a.min()) / (np.ptp(a) + 1e-9)
eq = lambda a: (np.argsort(np.argsort(a, axis=None)).reshape(a.shape) / (a.size - 1.0))          # flat histogram, so thresholds mean coverage
def save(name, *ch):
    a = (np.clip(np.stack(ch, -1), 0, 1) * 255 + .5).astype(np.uint8)
    if len(ch) == 4: a[..., 3] = np.maximum(a[..., 3], 1)                                         # Unreal repaints the colour of pixels with alpha 0
    Image.fromarray(a.squeeze()).save(f"{OUT}/{name}.png"); print(name, ch[0].shape, flush=True)


def fbm(n, beta, lo=1, hi=None, dims=2, seed=0, stretch=1.0):
    """Tiling noise with a power spectrum 1/f^beta between the frequencies lo and hi."""
    r = np.random.default_rng(seed); f = list(np.meshgrid(*[np.fft.fftfreq(n) * n] * dims, indexing="ij")); f[0] = f[0] * stretch
    k = np.sqrt(sum(a * a for a in f)); hi = hi or n / 2; amp = np.where((k >= lo) & (k <= hi), np.maximum(k, 1e-6) ** (-beta / 2), 0)
    return unit(np.fft.ifftn(np.fft.fftn(r.standard_normal((n,) * dims)) * amp).real)


def worley(n, cells, dims=2, seed=0, second=False):
    """Tiling distance to the nearest random point, 0 at the points; optionally the second nearest too."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); g = np.meshgrid(*[np.arange(cells)] * dims, indexing="ij"); p = np.stack([a.ravel() for a in g], -1) + r.random((cells ** dims, dims))
    q = np.stack([a.ravel() for a in np.meshgrid(*[(np.arange(n) + .5) / n * cells] * dims, indexing="ij")], -1); d, _ = cKDTree(p, boxsize=cells).query(q, k=2, workers=-1)
    return (d[:, 0].reshape((n,) * dims), d[:, 1].reshape((n,) * dims)) if second else d[:, 0].reshape((n,) * dims)


def ocean(n=256, L=32.0, frames=64, T=8.0, wind=6.5):
    """One tile of a real wind sea (Tessendorf), looping in time: slope x, slope y, height, folding foam."""
    k1 = np.fft.fftfreq(n, L / n) * 2 * np.pi; kx, ky = np.meshgrid(k1, k1, indexing="ij"); k = np.sqrt(kx * kx + ky * ky); k[0, 0] = 1
    Lw = wind ** 2 / 9.81; c = (kx * .25 + ky * .97) / k                                           # the wind blows to the shore (+y = east)
    P = np.exp(-1 / (k * Lw) ** 2) / k ** 4 * (np.abs(c) ** 1.5 * np.where(c < 0, .18, 1) + .10) * np.exp(-(k * L / n * .55) ** 2); P[0, 0] = 0
    h0 = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))) * np.sqrt(P / 2); w0 = 2 * np.pi / T; w = np.round(np.sqrt(9.81 * k) / w0) * w0
    hm = np.conj(np.roll(np.flip(h0, (0, 1)), 1, (0, 1))); S = []; foam = np.zeros((n, n))
    for f in list(range(frames - 24, frames)) + list(range(frames)):                                # the first round only fills the foam
        t = f / frames * T; h = h0 * np.exp(-1j * w * t) + hm * np.exp(1j * w * t); I = lambda a: np.fft.ifft2(a).real * n * n
        hz, sx, sy = I(h), I(1j * kx * h), I(1j * ky * h); jx, jy, jxy = I(kx * kx / k * h), I(ky * ky / k * h), I(kx * ky / k * h); S.append((f, hz, sx, sy, jx, jy, jxy))
    rms = np.sqrt(np.mean([s[2] ** 2 + s[3] ** 2 for s in S])); g = .20 / rms; out = np.zeros((frames, n, n, 4)); seen = 0
    for f, hz, sx, sy, jx, jy, jxy in S:
        J = (1 - 1.9 * g * jx) * (1 - 1.9 * g * jy) - (1.9 * g * jxy) ** 2; foam = np.maximum(foam * .90, np.clip((.42 - J) * 1.6, 0, 1)); seen += 1
        if seen > 24: out[f] = np.stack([sx * g * .8 + .5, sy * g * .8 + .5, hz * g * .8 + .5, foam], -1)     # slope = (v - .5) / .8
    print("ocean height range m", np.ptp(hz) * g, "slope rms", .20); return out


def atlas(vol, cols):
    d, n = vol.shape[0], vol.shape[1]; rows = d // cols; a = np.zeros((rows * n, cols * n) + vol.shape[3:])
    for i in range(d): r, c = divmod(i, cols); a[r * n:(r + 1) * n, c * n:(c + 1) * n] = vol[i]
    return a


want = set(sys.argv[1:]); do = lambda n: not want or n in want
if do("ocean"): a = atlas(ocean(), 8); save("T_OceanFFT", *[a[..., i] for i in range(4)])
if do("foam"):
    n = 1024; wx, wy = fbm(n, 3, 2, 12, seed=1) - .5, fbm(n, 3, 2, 12, seed=2) - .5; g = np.arange(n); X, Y = np.meshgrid(g, g, indexing="ij")
    def warp(a, s): return a[(X + (wx * s).astype(int)) % n, (Y + (wy * s).astype(int)) % n]
    def lace(c, s, seed): d1, d2 = worley(n, c, seed=seed, second=True); return warp(1 - np.clip((d2 - d1) / .34, 0, 1), s)
    web = np.maximum(lace(14, 220, 3) ** 1.6, .75 * lace(34, 120, 4) ** 1.8); web = np.maximum(web, .5 * lace(80, 60, 5) ** 2)
    save("T_SeaFoam", unit(web * (.45 + .9 * fbm(n, 2.4, 2, 60, seed=6))), unit(1 - worley(n, 110, seed=7)) ** 1.5, eq(fbm(n, 3.0, 1, 40, seed=8)), eq(fbm(n, 2.2, 3, 200, seed=9)))
if do("noise"): save("T_WorldNoise", eq(fbm(512, 3.2, 1, 10, seed=21)), eq(fbm(512, 2.6, 2, 60, seed=22)), eq(fbm(512, 2.0, 6, 250, seed=23)), rng.random((512, 512)))
if do("clouds"):
    n = 128; pl = fbm(n, 3.4, 3, 40, 3, seed=31); w = [1 - np.clip(worley(n, c, 3, seed=40 + c) / .95, 0, 1) for c in (4, 8, 16, 28)]; wf = w[0] * .55 + w[1] * .30 + w[2] * .15
    base = np.clip((pl - (wf * -1 + 1) * .55) / (1 - (1 - wf) * .55), 0, 1); v = np.stack([unit(base), unit(w[1] * .6 + w[2] * .3 + w[3] * .1), unit(w[2] * .7 + w[3] * .3), pl], -1)
    a = atlas(v, 16); save("T_CloudNoise", *[a[..., i] for i in range(4)])
if do("weather"):
    n = 1024; big = fbm(n, 2.6, 2, 7, seed=51); W = lambda c, k, sd: 1 - np.clip(worley(n, c, seed=sd) / k, 0, 1); cells, cells2 = W(13, .80, 52), W(31, .80, 53)
    cum = eq(.30 * eq(big) + .40 * cells + .24 * cells2 + .12 * fbm(n, 2, 20, 120, seed=54))
    field = eq(fbm(n, 2.6, 2, 9, seed=55)); alto = eq(field * .62 + .38 * (.6 * W(64, .85, 56) + .4 * fbm(n, 2.0, 30, 160, seed=57)) * (.35 + .65 * field))
    X, Y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); wx, wy = (fbm(n, 3.2, 1, 9, seed=58) - .5) * 120, (fbm(n, 3.2, 1, 9, seed=59) - .5) * 120; streak = fbm(n, 2.1, 2, 200, seed=60, stretch=.16)
    cir = streak[(X + wx.astype(int)) % n, (Y + wy.astype(int)) % n]; cir = eq(cir * .7 + .3 * eq(fbm(n, 2.6, 1, 6, seed=61)))
    save("T_CloudWeather", cum, alto, cir, eq(fbm(n, 2.4, 2, 30, seed=62)))
if do("moon"):
    n = 256; g = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(g, g); r2 = X * X + Y * Y; m = eq(fbm(n, 3.0, 2, 9, seed=71)); f = fbm(n, 1.8, 6, 90, seed=72); rays = worley(n, 9, seed=73)
    alb = .95 - .42 * np.clip((m - .55) * 3.4, 0, 1) + (f - .5) * .34 + .20 * np.exp(-(rays / .10) ** 2); save("T_MoonFace", np.clip(alb, 0, 1) * (1 - .25 * np.clip(r2, 0, 1)))
print("TEXTURES ok")
