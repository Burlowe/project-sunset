"""Decal pictures (RGB + alpha), drawn with numpy and our own letters. Made by fx_tex.py as SourceArt/Textures/_fx/D_<name>.png. SIZE = metres (width, height) that each one is meant for."""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); OUT = ROOT + "/SourceArt/Textures/_fx"
SIZE = dict(tar_lines=(6, 6), tar_patch=(3, 2), cracks=(3, 3), oil=(1.6, 1.6), skid=(1.6, 9), rust_run=(.8, 2.4), water_run=(1.6, 3.2), foot_dirt=(4, 1), leaves=(3, 3), leaves_few=(3, 3), sand=(4, 2), gum=(3, 3), manhole=(.85, .85), graffiti_vela=(3.4, 1.7), graffiti_ola=(2.6, 1.3), graffiti_tag=(1.6, .8), graffiti_flamingo=(1.6, 1.6), graffiti_marlin=(3, 1.5), poster_torn=(1, 1.4))
rng = lambda s: np.random.default_rng(s); smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def nz(h, w, cell, s, oct=4): r = rng(s); return sum(cv2.resize(r.random((max(2, int(h / cell * 2**o) + 1), max(2, int(w / cell * 2**o) + 1))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * .5**o for o in range(oct)) / sum(.5**o for o in range(oct))
def save(n, rgb, a): b = np.concatenate([np.clip(rgb, 0, 1), np.clip(a, 0, 1)[..., None]], -1); b = (b * 255 + .5).astype(np.uint8); b[..., 3] = np.maximum(b[..., 3], 1); Image.fromarray(b).save(f"{OUT}/D_{n}.png"); print("DECAL", n, b.shape, flush=True)
def fill(h, w, c): return np.ones((h, w, 3), np.float32) * (hexc(c) if isinstance(c, str) else np.array(c, np.float32))
def edge(h, w, m=.06): y, x = np.mgrid[0:h, 0:w].astype(np.float32); return smooth(0, m, np.minimum(np.minimum(x / w, 1 - x / w), np.minimum(y / h, 1 - y / h)))
def lines(h, w, P, r, ss=2):
    im = Image.new("L", (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    for l, k in P: d.line([(x * ss, y * ss) for x, y in l], fill=255, width=max(1, round(r * k * ss)), joint="curve"); [d.ellipse([(x - r * k / 2) * ss, (y - r * k / 2) * ss, (x + r * k / 2) * ss, (y + r * k / 2) * ss], fill=255) for x, y in l]
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
def walk(R, x, y, a, n, step, turn): L = [(x, y)]; [(L.append((L[-1][0] + step * math.cos(a), L[-1][1] + step * math.sin(a))), (a := a + R.normal() * turn)) for _ in range(n)]; return L


def tar_lines():
    R = rng(3); P = [(walk(R, 60 + 230 * i + R.normal() * 30, 0, math.pi / 2 + R.normal() * .1, 60, 18, .22), R.uniform(.7, 1.2)) for i in range(4)] + [(walk(R, 0, R.uniform(150, 900), R.normal() * .2, 60, 18, .22), .8) for _ in range(2)]; m = lines(1024, 1024, P, 11); m = smooth(.35, .6, cv2.GaussianBlur(m, (0, 0), 2) + (nz(1024, 1024, 14, 4) - .5) * .5); save("tar_lines", fill(1024, 1024, (.030, .029, .030)) * (.8 + .5 * nz(1024, 1024, 60, 5))[..., None], m * .96 * edge(1024, 1024, .02))
def tar_patch(): h, w = 684, 1024; y, x = np.mgrid[0:h, 0:w].astype(np.float32); q = nz(h, w, 90, 6) * 26; d = np.minimum(np.minimum(x - 20, w - 20 - x), np.minimum(y - 20, h - 20 - y)) + q - 13; m = smooth(0, 5, d); c = fill(h, w, (.17, .17, .175)) * (.72 + .55 * nz(h, w, 5, 7, 3))[..., None]; rim = np.exp(-(d / 12)**2); save("tar_patch", c * (1 - .75 * rim)[..., None], m * .97)
def cracks():
    R = rng(9); P = []
    for i in range(5):
        l = walk(R, R.uniform(200, 800), R.uniform(200, 800), R.uniform(0, 6.28), 46, 11, .5); P.append((l, 1))
        for j in range(3): k = R.integers(5, 40); P.append((walk(R, *l[k], R.uniform(0, 6.28), 18, 9, .55), .6))
    m = lines(1024, 1024, P, 5); s = cv2.GaussianBlur(m, (0, 0), 7); save("cracks", fill(1024, 1024, (.05, .045, .04)), np.maximum(smooth(.3, .8, m), s * .5) * edge(1024, 1024, .1))
def oil(): n = 1024; y, x = np.mgrid[0:n, 0:n] / n - .5; r = np.hypot(x, y) + (nz(n, n, 200, 11) - .5) * .5; a = smooth(.38, .12, r) * .55 + smooth(.20, .10, r) * .35; R = rng(12); d = np.zeros((n, n), np.float32); [cv2.circle(d, (int(R.normal(512, 190)), int(R.normal(512, 190))), int(R.exponential(9) + 3), 1.0, -1, cv2.LINE_AA) for _ in range(46)]; save("oil", fill(n, n, (.035, .03, .027)), np.maximum(a * (.7 + .5 * nz(n, n, 30, 13)), cv2.GaussianBlur(d, (0, 0), 2) * .6) * edge(n, n))
def skid():
    h, w = 2048, 512; y, x = np.mgrid[0:h, 0:w].astype(np.float32); m = 0
    for q in (-1, 1): cx = w / 2 + q * 172 + 22 * np.sin(y / h * 2.2 + .4); d = np.abs(x - cx); tr = .55 + .45 * smooth(-.4, .3, np.cos((x - cx) / 34 * 2 * math.pi * 2)); m = m + smooth(36, 30, d) * tr
    save("skid", fill(h, w, (.045, .043, .043)), m * smooth(0, .25, y / h) * smooth(1, .55, y / h) * (.35 + .8 * nz(h, w, 40, 15)) * .85)
def runs(name, c1, c2, n, seed, W=512, H=1536, dens=.8):
    R = rng(seed); a = np.zeros((H, W), np.float32); y = np.arange(H) / H
    for i in range(n): x0, L, w, k = R.uniform(.06, .94) * W, R.uniform(.25, .98), R.exponential(8) + 3, R.uniform(.25, 1); xs = np.arange(W); wob = np.cumsum(R.normal(size=H)) * .10; g = np.exp(-((xs[None] - x0 - wob[:, None]) / (w * (1 + .8 * y[:, None])))**2); a = 1 - (1 - a) * (1 - g * k * (np.clip(1 - y / L, 0, 1)**.7)[:, None])
    a *= (.55 + .7 * nz(H, W, 50, seed + 1)) * smooth(0, .02, y)[:, None]; e = smooth(0, .08, np.minimum(np.arange(W), W - np.arange(W)) / W)[None]; t = nz(H, W, 60, seed + 2)[..., None]; save(name, fill(H, W, c1) * t + fill(H, W, c2) * (1 - t), a * e * dens)
def foot_dirt(): h, w = 512, 2048; y = np.arange(h)[:, None] / h; a = smooth(.15, 1.0, y + (nz(h, w, 240, 21) - .5) * .9 + (nz(h, w, 30, 22) - .5) * .35)**1.5; save("foot_dirt", fill(h, w, "4d4234") * (.8 + .4 * nz(h, w, 90, 23))[..., None], a * .75 * smooth(0, .06, np.minimum(np.arange(w), w - np.arange(w)) / w)[None])
def leaf(R, d, s, C):
    x, y, a, l, w = R.uniform(40, 984) * s, R.uniform(40, 984) * s, R.uniform(0, 6.28), R.uniform(17, 34) * s, R.uniform(.24, .42); c = C[R.integers(len(C))]; k = R.uniform(.7, 1.1); b = R.normal() * .35; P = []
    for q in (1, -1): P += [(t, q * w * math.sin(math.pi * min(1, t**.8)) * (1 - .25 * t)) for t in (np.linspace(0, 1, 9) if q == 1 else np.linspace(1, 0, 9))]
    T = lambda u, v: (x + l * (u * math.cos(a) - (v + b * u * u) * math.sin(a)), y + l * (u * math.sin(a) + (v + b * u * u) * math.cos(a))); col = tuple(int(min(255, z * 255 * k)) for z in hexc(c)); d.polygon([T(*p) for p in P], fill=col + (255,)); d.line([T(t, 0) for t in np.linspace(-.18, .95, 6)], fill=tuple(int(z * .62) for z in col) + (255,), width=max(1, int(1.4 * s)))
def leaves(n, name, seed):
    s = 2; R = rng(seed); im = Image.new("RGBA", (1024 * s, 1024 * s), (70, 55, 30, 0)); d = ImageDraw.Draw(im); [leaf(R, d, s, ["8a6a2c", "a5803a", "6f5a2a", "7c7a35", "5d6b2e", "b0522c", "94733f"]) for _ in range(n)]; a = np.asarray(im.resize((1024, 1024), Image.LANCZOS), np.float32) / 255; al = a[..., 3]; sh = np.roll(cv2.GaussianBlur(al, (0, 0), 3), (4, 3), (0, 1)) * .45; rgb = np.where(al[..., None] > .02, a[..., :3], 0.03); save(name, rgb, np.maximum(al, sh * (1 - al)))
def sand(): h, w = 1024, 2048; y, x = np.mgrid[0:h, 0:w].astype(np.float32); e = 1 - np.hypot((x / w - .5) * 2, (y / h - .5) * 2); a = smooth(.25, .75, e * .8 + (nz(h, w, 300, 31) - .5) * 1.1 + .25); g = nz(h, w, 3, 32, 2); save("sand", fill(h, w, "cdb48a") * (.82 + .3 * g)[..., None], np.clip(a * 1.2 - (1 - g) * .7 * (1 - a), 0, 1) * .95)
def gum(): R = rng(35); d = np.zeros((1024, 1024), np.float32); [cv2.ellipse(d, (int(R.uniform(30, 990)), int(R.uniform(30, 990))), (int(R.uniform(3, 8)), int(R.uniform(3, 7))), R.uniform(0, 180), 0, 360, R.uniform(.35, .8), -1, cv2.LINE_AA) for _ in range(90)]; save("gum", fill(1024, 1024, (.09, .085, .08)), cv2.GaussianBlur(d, (0, 0), .8))
def manhole():
    s = 2; n = 1024 * s; im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); c = n / 2; E = lambda r, v: d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], fill=v); E(505, 150); E(470, 60); E(455, 170)
    for i in range(-9, 10):
        for j in range(-9, 10):
            x, y = c + (i + .5 * (j % 2)) * 46 * s, c + j * 42 * s
            if math.hypot(x - c, y - c) < 425 * s: d.rounded_rectangle([x - 15 * s, y - 10 * s, x + 15 * s, y + 10 * s], 5 * s, fill=215)
    d.ellipse([c - 175 * s, c - 175 * s, c + 175 * s, c + 175 * s], fill=170); sys.path.insert(0, ROOT + "/Tools/art/deco"); import strokes
    for t, y, h in (("SANTA VELA", 30, 62), ("AGUAS", -70, 46)): L, w = strokes.caps(t, h); [d.line([(c + (x - w / 2) * s, c + (y - z) * s + 20 * s) for x, z in l], fill=235, width=9 * s, joint="curve") for l in L]
    [d.ellipse([c + q * 380 * s - 16 * s, c - 16 * s, c + q * 380 * s + 16 * s, c + 16 * s], fill=20) for q in (-1, 1)]; m = np.asarray(im.resize((1024, 1024), Image.LANCZOS), np.float32) / 255; y, x = np.mgrid[0:1024, 0:1024] - 511.5; li = m - np.roll(m, (3, 3), (0, 1)); r = np.hypot(x, y); t = nz(1024, 1024, 120, 41)[..., None]; c0 = (hexc("4a4745") * t + hexc("5e4a3a") * (1 - t)) * (.45 + .75 * m)[..., None] + li[..., None] * .35; save("manhole", c0, smooth(506, 501, r))


def spray(H, W, parts, seed, drips=6):
    """parts: [(mask, colour or (top, bottom))] laid over each other with soft spray edges, overspray and drips."""
    R = rng(seed); rgb = np.zeros((H, W, 3), np.float32) + .5; A = np.zeros((H, W), np.float32); y = (np.arange(H) / H)[:, None, None]
    for m, c in parts:
        c = c if isinstance(c, tuple) else (c, c); col = hexc(c[0]) * (1 - y) + hexc(c[1]) * y; o = cv2.GaussianBlur(m, (0, 0), 1.6); fog = cv2.GaussianBlur(m, (0, 0), 16) * .30 * (rng(seed + 1).random((H, W)) > .45); m2 = np.clip(np.maximum(o, fog * (1 - o)), 0, 1)
        for _ in range(drips): ys, xs = np.nonzero(m > .9); i = R.integers(len(ys)); L, w = int(R.exponential(60) + 25), R.uniform(2, 4.5); cv2.line(m2, (int(xs[i]), int(ys[i])), (int(xs[i]), min(H - 1, int(ys[i]) + L)), .95, int(w), cv2.LINE_AA)
        a = m2[..., None]; rgb = np.where(A[..., None] < .02, col, rgb); rgb = rgb * (1 - a) + col * a; A = 1 - (1 - A) * (1 - m2)
    return rgb * (.93 + .12 * nz(H, W, 90, seed + 2))[..., None], A * (.90 + .1 * nz(H, W, 20, seed + 3)) * edge(H, W, .02)
def word(t, H, W, r, kind="caps", wob=5, seed=1, h=.52, gap=.32):
    sys.path.insert(0, ROOT + "/Tools/art/tech"); import signs
    L, w = (signs.strokes.caps(t, 1, gap=gap) if kind == "caps" else signs.strokes.script(t, 1)); k = min(H * h, (W * .86) / w * 1); R = rng(seed); out = []; x0 = (W - w * k) / 2; y0 = H / 2 + k * .5
    for l in L: l = signs.round_(l); jx, jy = R.normal() * wob, R.normal() * wob; out.append(([(x0 + x * k + jx, y0 - y * k + jy - 14 * math.sin(x * 1.3)) for x, y in l], 1))
    return lambda q: lines(H, W, out, r * q)
def g_vela(): m = word("VELA", 1024, 2048, 150, seed=2, h=.50, gap=.50); hi = np.roll(m(.30), (-30, -26), (0, 1)) * (m(.8) > .5); save("graffiti_vela", *spray(1024, 2048, [(np.roll(m(1.34), (26, 26), (0, 1)), "17152b"), (m(1.30), "f7f3ea"), (m(1.12), "17152b"), (m(.92), ("ff5fa8", "ff9a3d")), (hi, "ffe9c9")], 5))
def g_ola(): m = word("OLA", 1024, 2048, 170, seed=4, h=.50, gap=.46); save("graffiti_ola", *spray(1024, 2048, [(m(1.28), "0f2a44"), (m(1.02), ("35d3d6", "1c6fd0")), (np.roll(m(.22), (-34, -30), (0, 1)) * (m(.85) > .5), "eafcff")], 8))
def g_tag(): m = word("Nico", 512, 1024, 15, "script", 0, 6, .62); save("graffiti_tag", *spray(512, 1024, [(m(1), "1a1a1d")], 12, 3))
def drawing(name, art, W, H, r, cols, seed):
    sys.path.insert(0, ROOT + "/Tools/art/deco"); import strokes; A = strokes.art(art, 1.0); X = [p[0] for _, l in A for p in l]; Y = [p[1] for _, l in A for p in l]; k = min(W * .84 / (max(X) - min(X)), H * .84 / (max(Y) - min(Y))); cx, cy = (max(X) + min(X)) / 2, (max(Y) + min(Y)) / 2; G = {}
    for n, l in A: G.setdefault(n, []).append(([(W / 2 + (x - cx) * k, H / 2 - (y - cy) * k) for x, y in l], 1))
    allp = [q for v in G.values() for q in v]; save(name, *spray(H, W, [(lines(H, W, allp, r * 1.9), "f6f2e8")] + [(lines(H, W, v, r), cols[n]) for n, v in G.items()], seed, 3))
def poster_torn():
    from PIL import Image as I
    p = ROOT + "/SourceArt/ComfyUI/signs/ad_boxing.png"; h, w = 1434, 1024; b = np.asarray(I.open(p).convert("RGB").resize((w, h), I.LANCZOS), np.float32) / 255 if os.path.exists(p) else fill(h, w, "e8dcc0"); y, x = np.mgrid[0:h, 0:w].astype(np.float32); n = nz(h, w, 260, 51) * .75 + nz(h, w, 26, 52) * .25; t = n - .28 * smooth(.35, 1, x / w) * smooth(.25, 1, y / h) - .10; m = smooth(.18, .20, t); core = smooth(.18, .235, t); rgb = b * (.72 + .22 * nz(h, w, 200, 53))[..., None]; rgb = rgb * core[..., None] + hexc("d9d0bf") * (1 - core)[..., None]; rgb = rgb * .86 + .06; save("poster_torn", rgb, m * edge(h, w, .008))



def picture(n, w, h):
    from PIL import Image as I
    return np.asarray(I.open(f"{ROOT}/SourceArt/ComfyUI/signs/ad_{n}.png").convert("RGB").resize((w, h), I.LANCZOS), np.float32) / 255
def paper(n, seed, torn):
    """A poster glued on a wall, 1 x 1.5 m: wrinkles and bubbles in the paper, bleached by the sun, corners torn off down to the white back of the paper."""
    h, w = 2048, 1024; b = picture(n, w, h); R = rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w, y / h; wr = nz(h, w, 150, seed + 1); f = nz(h, w, 42, seed + 2); lit = 1 + 3.4 * (np.roll(wr, (5, 5), (0, 1)) - wr) + .5 * (np.roll(f, (2, 2), (0, 1)) - f)
    fold = sum(np.exp(-((x * math.cos(q) + y * math.sin(q) - r) / 3.0)**2) for q, r in ((.03, w * .5 + R.normal() * 20), (1.57 + .02, h * R.uniform(.45, .55)))); rgb = b * np.clip(lit, .84, 1.14)[..., None]; g = rgb.mean(2, keepdims=True); rgb = (g + (rgb - g) * .82) * .84 + .075; rgb = rgb + .10 * fold[..., None]
    e = np.minimum(np.minimum(x, w - 1 - x), (np.minimum(y, h - 1 - y)) * .75) / 14 - nz(h, w, 60, seed + 3) * 1.1; m = smooth(-.3, .1, e); core = np.ones((h, w), np.float32); n1 = nz(h, w, 240, seed + 4) * .7 + nz(h, w, 30, seed + 5) * .3
    for cx, cy, r in [((0, 1)[i % 2], (0, 1)[i // 2], R.uniform(.05, .34) * torn) for i in range(4)]: d = np.hypot(u - cx, (v - cy) * 1.5) + (n1 - .5) * .42; m = m * smooth(r, r + .012, d); core = core * smooth(r + .01, r + .05, d)
    rgb = rgb * core[..., None] + hexc("ddd6c6") * (.9 + .15 * f[..., None]) * (1 - core)[..., None]; save("paper_" + n, rgb, m * .985)
def mural():
    """The painted wall: brush and roller texture, paint that flakes off in places."""
    h, w = 1024, 2048; b = picture("mural_wave", w, h); k = nz(h, w, 90, 201) * .6 + nz(h, w, 9, 202) * .4; f = smooth(.70, .73, nz(h, w, 200, 203) * .55 + nz(h, w, 14, 204) * .45); g = b.mean(2, keepdims=True); rgb = (g + (b - g) * .88) * (.86 + .20 * k)[..., None] + .02; y, x = np.mgrid[0:h, 0:w].astype(np.float32); e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + 14 * (nz(h, w, 70, 205) - .5); save("mural_wave", rgb, (1 - f) * smooth(2, 9, e) * .95)


PAPERS = dict(boxing=(301, .9), surf=(302, .5), film=(303, .35), pulsar=(304, .6), boat=(305, .7), heladeria=(306, .3))
SIZE.update({"paper_" + k: (1, 1.5) for k in PAPERS}, mural_wave=(8, 4))

DECALS = {"D_" + k: f for k, f in dict(mural_wave=mural, **{"paper_" + k: (lambda k=k, v=v: paper(k, *v)) for k, v in PAPERS.items()}, tar_lines=tar_lines, tar_patch=tar_patch, cracks=cracks, oil=oil, skid=skid, rust_run=lambda: runs("rust_run", "7a3d17", "4a2a18", 15, 61), water_run=lambda: runs("water_run", "3a342b", "2b2822", 26, 71, 768, 1536, .62), foot_dirt=foot_dirt, leaves=lambda: leaves(170, "leaves", 81), leaves_few=lambda: leaves(34, "leaves_few", 82), sand=sand, gum=gum, manhole=manhole, graffiti_vela=g_vela, graffiti_ola=g_ola, graffiti_tag=g_tag, graffiti_flamingo=lambda: drawing("graffiti_flamingo", "flamingo", 1024, 1024, 26, dict(a="ff4f93", b="1b1b2e"), 91), graffiti_marlin=lambda: drawing("graffiti_marlin", "marlin", 2048, 1024, 26, dict(a="1f79c9", b="0f2a44"), 93), poster_torn=poster_torn).items()}
