"""Helper textures of the materials (noise, paint, flakes, pool water, decals) -> SourceArt/Textures/_fx/*.png.   $PY Tools/art/tech/fx_tex.py [names]"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from scipy import fft as sf
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); OUT = ROOT + "/SourceArt/Textures/_fx"; os.makedirs(OUT, exist_ok=True)
unit = lambda a: (a - a.min()) / (np.ptp(a) + 1e-9)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def eq(a): r = np.empty(a.size, np.float32); r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size); return r.reshape(a.shape)
def fbm(n, beta, lo=1, hi=None, seed=0, sx=1.0, sy=1.0):
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(n)[:, None] * n * sy, np.fft.rfftfreq(n)[None] * n * sx; k = np.sqrt(fx * fx + fy * fy); amp = np.where((k >= lo) & (k <= (hi or n / 2)), np.maximum(k, 1e-6)**(-beta / 2), 0)
    return unit(sf.irfft2(sf.rfft2(r.standard_normal((n, n)), workers=-1) * amp, s=(n, n), workers=-1)).astype(np.float32)
def worley(n, c, seed=0, k=1, jitter=1.0):
    r = np.random.default_rng(seed); g = np.stack(np.meshgrid(np.arange(c), np.arange(c), indexing="ij"), -1).reshape(-1, 2) + .5 + (r.random((c * c, 2)) - .5) * jitter; q = np.stack(np.meshgrid((np.arange(n) + .5) / n * c, (np.arange(n) + .5) / n * c, indexing="ij"), -1).reshape(-1, 2); d, i = cKDTree(g % c, boxsize=c).query(q, k=k, workers=-1); return d.reshape(n, n, -1).squeeze(), i.reshape(n, n, -1).squeeze()
def save(name, *ch, srgb=False):
    a = np.clip(np.stack([np.broadcast_to(c, ch[0].shape) for c in ch], -1), 0, 1); a = (a * 255 + .5).astype(np.uint8)
    if a.shape[-1] == 4: a[..., 3] = np.maximum(a[..., 3], 1)
    Image.fromarray(a.squeeze()).save(f"{OUT}/{name}.png"); print("FX", name, a.shape, flush=True)
def nrm(h, k):
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; s = k / (np.sqrt((gx**2 + gy**2).mean()) + 1e-9); v = np.stack([-gx * s, -gy * s, np.ones_like(gx)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True); return v * .5 + .5


def noise(): save("T_Noise", eq(fbm(1024, 3.0, 2, 26, 1)), eq(fbm(1024, 2.0, 8, 400, 2, 1, 14)), eq(fbm(1024, 2.2, 4, 160, 3)), eq(fbm(1024, 1.4, 24, 400, 4)))


def generic():
    """Paint, plastic and chrome without a picture: nearly nothing at first sight, but light finds wiping marks, dust and small scratches."""
    n = 1024; r = np.random.default_rng(5); sc = Image.new("L", (n * 2, n * 2), 0); d = ImageDraw.Draw(sc)
    for i in range(420):
        x, y, a, l = r.random() * n * 2, r.random() * n * 2, r.random() * 6.28, r.exponential(90) + 14; w = r.integers(40, 200)
        for ox in (-2 * n, 0, 2 * n):
            for oy in (-2 * n, 0, 2 * n): d.line([(x + ox, y + oy), (x + ox + l * math.cos(a), y + oy + l * math.sin(a))], fill=int(w), width=1)
    sc = np.asarray(sc.resize((n, n), Image.LANCZOS), np.float32) / 255; b, f, dust = eq(fbm(n, 2.6, 2, 40, 6)), fbm(n, 1.2, 40, 500, 7), (r.random((n, n)) > .9985).astype(np.float32); dust = cv2.GaussianBlur(dust, (0, 0), .8) * 3
    c = .965 - .05 * smooth(.6, 1, b) - .05 * np.clip(dust, 0, 1) + .02 * (f - .5); save("generic_D", c, c * .995, c * .985, .5 + .3 * (f - .5)); N = nrm(fbm(n, 2.4, 10, 160, 8) - .012 * sc, .010); save("generic_N", N[..., 0], N[..., 1], N[..., 2])
    save("generic_ORM", np.ones((n, n)), .30 + .32 * eq(fbm(n, 2.2, 2, 60, 9)) + .5 * sc + .35 * np.clip(dust, 0, 1) + .12 * f, np.ones((n, n)))


def flakes():
    n, c = 512, 150; d, i = worley(n, c, 11); r = np.random.default_rng(12); a, s = r.random(c * c) * 6.283, r.random(c * c)**.5; save("T_Flakes", (np.cos(a) * s)[i] * .5 + .5, (np.sin(a) * s)[i] * .5 + .5, r.random(c * c)[i], np.clip(1.3 - d * 1.2, 0, 1))


def pool():
    n = 1024; h = sum(w * np.sin(2 * np.pi * (np.arange(n)[None] * kx + np.arange(n)[:, None] * ky) / n + p) for w, kx, ky, p in [(1.0 / (abs(a) + abs(b)), a, b, ph) for a, b, ph in np.random.default_rng(3).integers(-9, 10, (40, 3)) if abs(a) + abs(b) > 1]) + 4 * (fbm(n, 2.8, 6, 60, 13) - .5); N = nrm(h.astype(np.float32), .22)
    wx, wy = fbm(n, 3, 2, 12, 14) - .5, fbm(n, 3, 2, 12, 15) - .5; g = np.arange(n); X, Y = np.meshgrid(g, g, indexing="ij"); net = np.zeros((n, n))
    for c, s, w in ((7, 21, 1), (11, 22, .8), (19, 23, .4)): d, _ = worley(n, c, s, 2); e = 1 - np.clip((d[..., 1] - d[..., 0]) / .55, 0, 1); net = np.maximum(net, w * e[(X + (wx * 170).astype(int)) % n, (Y + (wy * 170).astype(int)) % n]**5)
    save("T_Pool", N[..., 0], N[..., 1], cv2.GaussianBlur(net.astype(np.float32), (0, 0), 1.2), eq(fbm(n, 2, 3, 80, 16)))


def rooms():
    """The pictures of rooms.py as two atlases, 4 x 4 cells."""
    for t in ("day", "night"):
        A = Image.new("RGB", (4096, 4096))
        for i in range(16): A.paste(Image.open(f"{OUT}/rooms/{i:02d}_{t}.png").convert("RGB").resize((1024, 1024), Image.LANCZOS), (i % 4 * 1024, i // 4 * 1024))
        A.save(f"{OUT}/T_Rooms_{t}.png"); print("FX rooms", t, flush=True)


if __name__ == "__main__":
    F = dict(rooms=rooms, noise=noise, generic=generic, flakes=flakes, pool=pool)
    try:
        from decals import DECALS; F.update(DECALS)
    except ImportError: pass
    for k, f in F.items():
        if len(sys.argv) < 2 or k in sys.argv[1:] or ("decals" in sys.argv and k[:2] == "D_"): f()
