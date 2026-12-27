"""Draws the leaf atlases and bark of the vegetation into SourceArt/ComfyUI/textures (leaf_*.png). Run: $PY Tools/art/props/leaves.py [name ...]
Leaves are cut by their geometry, so every atlas cell is filled to its border and nothing needs an alpha channel. v = 0 is the leaf base (bottom of the picture)."""
import os, sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../SourceArt/ComfyUI/textures"); rng = np.random.default_rng(11)
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def noise(h, w, fx=1.0, fy=1.0, beta=1.6, lo=1, seed=0):
    """Tileable fractal noise, mean 0, std 1. fx / fy > 1: finer in that direction (stretched the other way)."""
    r = np.random.default_rng(seed); F = np.fft.fft2(r.normal(size=(h, w))); ky, kx = np.meshgrid(np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w, indexing="ij"); k = np.hypot(kx / fx, ky / fy)
    k[0, 0] = 1; A = k**-beta; A[k < lo] = 0; A[0, 0] = 0; n = np.fft.ifft2(F * A).real; return (n - n.mean()) / n.std()


def mix(a, b, t): t = np.clip(t, 0, 1)[..., None]; return a * (1 - t) + b * t
def save(n, a): Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(f"{OUT}/{n}.png"); print(n, a.shape)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def strip(w, h, col, mid, tip, tipb, seed, rib=.05, burn=.06, veins=.10, half=.08, spots=.0):
    """One long leaflet or blade: col = body colour, mid = midrib colour, tip = colour of the burnt tip, tipb = base colour."""
    v, u = np.meshgrid((np.arange(h) + .5) / h, (np.arange(w) + .5) / w, indexing="ij"); n1 = noise(h, w, 9, .35, 1.0, seed=seed); n2 = noise(h, w, 1, 2, 1.7, seed=seed + 1); n3 = noise(h, w, 4, 4, .7, seed=seed + 2)
    c = np.ones((h, w, 3)) * hexc(col) * (1 + veins * .55 * n1 + .07 * n2 + .025 * n3)[..., None]; c *= (1 - half * np.sign(u - .5) * np.minimum(1, np.abs(u - .5) * 14))[..., None]
    c = mix(c, hexc(tipb) * np.ones_like(c), (1 - sm(0, .16, v)) * .75); c = mix(c, c * 1.18 + .015, sm(.40, .5, np.abs(u - .5)) * .5)
    r = rib * (1.25 - .85 * v); c = mix(c, hexc(mid) * (1 + .06 * n1)[..., None], np.exp(-((u - .5) / r)**2) * (1 - .5 * v))
    e = 1 - burn * (1 + .9 * n2[:, w // 2][:, None] * 0 + .55 * n1) ; c = mix(c, hexc(tip) * (1 + .12 * n1)[..., None], sm(-.03, .02, v - e)); y = mix(c, c * np.array([1.35, 1.15, .7]), sm(-.25, 0, v - e) * .6)
    if spots: y = mix(y, hexc("7a6236") * np.ones_like(y), sm(1.5 - spots, 2.0 - spots, noise(h, w, 3, 6, .9, seed=seed + 5)) * .8)
    return y


def palm():
    W, H = 128, 1024; a = []; g = [("4d6f2b", "93a55a"), ("456a2c", "8ca455"), ("587a30", "a2b062"), ("3f6229", "85a050"), ("51742a", "9bad58"), ("63822f", "a9b466"), ("4a6e34", "8fa65f"), ("5b7a2a", "a3ad55")]
    for i, (c, m) in enumerate(g): a.append(strip(W, H, c, m, "8d6f3f", "8fa052", 20 + i * 10, burn=.03 + .02 * (i % 3), spots=.15 * (i % 2)))
    a.append(strip(W, H, "8f9438", "b8b468", "8a6838", "a7a356", 110, burn=.14, spots=.5)); a.append(strip(W, H, "a6963f", "c3b56e", "8a6236", "aa9a50", 120, burn=.22, spots=.7))     # yellowing
    a.append(strip(W, H, "9b7a4a", "b79a68", "7c5c36", "94754a", 130, burn=.1, veins=.2)); a.append(strip(W, H, "86663f", "a88a5c", "6a4c2e", "80623f", 140, burn=.1, veins=.22))        # dry
    for i, (c, b) in enumerate((("8a9c48", "a8a963"), ("76903f", "9aa35a"), ("a89a52", "8a7446"), ("7d6142", "5d452f"))):                                                               # stalks: green, green, yellow, dry
        v, u = np.meshgrid((np.arange(H) + .5) / H, (np.arange(W) + .5) / W, indexing="ij"); n = noise(H, W, 8, .4, 1.1, seed=160 + i); k = noise(H, W, 3, 3, 1.2, seed=170 + i); a.append(mix(hexc(b) * np.ones((H, W, 3)), hexc(c) * np.ones((H, W, 3)), sm(0, .3, v)) * (1 + .07 * n + .05 * k)[..., None])
    save("leaf_palm", np.concatenate(a, 1) * 1.16)


def blade():
    W, H = 128, 512; a = []
    for i, (c, m, b) in enumerate((("5f8a33", "8fae5c", "9db56a"), ("547d2e", "86a653", "93ab60"), ("6d953a", "9cb768", "a9bd76"), ("4b7430", "7c9c50", "8aa35c"), ("7a9a3f", "a8bb6c", "b3bf7c"), ("668c30", "95b05a", "a0b466"),      # lawn
                                   ("5d7a3c", "8ba164", "9aa86c"), ("6b8446", "97a970", "a2ab74"), ("7f8f4c", "a6ae78", "aeb07c"), ("56743a", "84995e", "939f68"),                                             # ornamental
                                   ("7f9360", "a8b48a", "b0b48c"), ("93a068", "b5bb90", "bab994"), ("a9a56a", "c4bf92", "bfb68c"), ("b9a872", "d0c59c", "c4b688"),                                             # beach grass
                                   ("b89d66", "cfb98a", "a88e5c"), ("a1834f", "bfa474", "917444"))): a.append(strip(W, H, c, m, "b09a5c" if i < 14 else "8d7145", b, 300 + i * 10, rib=.07, burn=.05 + .03 * (i % 3), veins=.12, half=.05))
    save("leaf_blade", np.concatenate(a, 1))


def broad_cell(S, col, vein, young, seed, n2=8, curve=.42, rib=.02, sec=.010, net=.35, edge=None, gloss=.0, patch=None, patch_t=1.2, red=None):
    v, u = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S, indexing="ij"); x = np.abs(u - .5) * 2; n1 = noise(S, S, 1, 1, 1.7, seed=seed); nf = noise(S, S, 8, 8, .8, seed=seed + 1); w = noise(S, S, 1, 1, 2.0, seed=seed + 2)
    f = (v - curve * x**1.25 * (1 - .35 * v) + .004 * w) * n2; d = np.abs(f - np.round(f)) / n2; idx = np.round(f); c = np.ones((S, S, 3)) * hexc(col) * (1 + .09 * n1 + .03 * nf)[..., None]
    c = mix(c, c * .80, np.exp(-((d - .02) / .02)**2) * .5); c = mix(c, c * 1.12, sm(.25 / n2, .5 / n2, d) * .8)                                   # blistered between the side veins
    p = np.random.default_rng(seed + 3).random((int(900 * (S / 512)**2), 2)) * S; q = np.concatenate([p + np.array([i, j]) * S for i in (-1, 0, 1) for j in (-1, 0, 1)]); D = cKDTree(q).query(np.stack([v.ravel() * S, u.ravel() * S], 1), k=2)[0]
    c = mix(c, hexc(vein) * np.ones_like(c), np.exp(-((D[:, 1] - D[:, 0]).reshape(S, S) / (1.6 * S / 512))**2) * net); c = mix(c, hexc(vein) * np.ones_like(c), np.exp(-(d / (sec * (1.1 - .7 * x)))**2) * .85 * (np.abs(idx) < 99))
    c = mix(c, hexc(red or vein) * np.ones_like(c), np.exp(-((u - .5) / (rib * (1.3 - .9 * v)))**2)); c = mix(c, hexc(young) * np.ones_like(c), sm(.75, 1.05, x * .55 + v * .5) * .35)
    if patch: c = mix(c, hexc(patch) * (1 + .1 * nf)[..., None], sm(patch_t - .4, patch_t + .4, n1 + .9 * x) * .9)
    if edge: c = mix(c, hexc(edge) * np.ones_like(c), sm(.93, .99, np.maximum(x, np.abs(v - .5) * 2)))
    return c


def agave(S):
    v, u = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S, indexing="ij"); x = np.abs(u - .5) * 2; n = noise(S, S, 7, .35, 1.1, seed=700); m = noise(S, S, 1, 1.5, 1.8, seed=701)
    c = np.ones((S, S, 3)) * hexc("5d7c70") * (1 + .035 * n + .09 * m)[..., None]; c = mix(c, hexc("93a072") * np.ones_like(c), 1 - sm(0, .22, v)); c = mix(c, hexc("a8a064") * (1 + .04 * n)[..., None], sm(.80, .88, x) * .85); c = mix(c, hexc("5e4632") * np.ones_like(c), sm(.955, .985, x)); return mix(c, hexc("4c372a") * np.ones_like(c), sm(.965, .985, v))


def pinna(S, col, seed):                                                   # a strip of tiny leaflet pairs (poinciana), dark gaps between them
    v, u = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S, indexing="ij"); x = np.abs(u - .5) * 2; f = (v - .10 * x) * 22; d = np.abs(f - np.round(f)) * 2; r = np.random.default_rng(seed).normal(size=64); t = r[np.clip(np.round(f).astype(int) + 8 + (u > .5) * 30, 0, 63)]
    c = np.ones((S, S, 3)) * hexc(col) * (1 + .10 * t + .04 * noise(S, S, 5, 5, .9, seed=seed))[..., None]; c = mix(c, c * .28, sm(.70, .98, d) * sm(.06, .2, x)); c = mix(c, c * 1.25, np.exp(-(d / .12)**2) * .6); return mix(c, hexc("9aa757") * np.ones_like(c), np.exp(-((u - .5) / .035)**2))


def broad():
    S = 512; C = lambda *a, **k: broad_cell(S, *a, **k)
    rows = [[C("3f5f26", "7f9450", "6f8a3a", 400, 13, .22, sec=.006, net=.12), C("47692a", "879c56", "7a943f", 410, 13, .22, sec=.006, net=.12), C("35551f", "74894a", "5f7c34", 420, 13, .22, sec=.006, net=.12), C("7d9a3c", "aab869", "9cb04e", 430, 13, .22, sec=.006, net=.10)],      # ficus
            [C("56743a", "a9aa6c", "7d9048", 440, 6, .5, .034, .012, .30, red="b0553f"), C("4b6b38", "a0a566", "74893f", 450, 6, .5, .034, .012, .30, red="a8603f"), C("8a8c3c", "c0a760", "a87d3a", 460, 6, .5, .034, .012, .30, patch="b06a34", red="b24a38"), C("a04a2c", "d08a58", "b8602f", 470, 6, .5, .034, .012, .3, patch="74512c", patch_t=1.0, red="c8553c")],   # sea grape
            [C("3f6a28", "7c9a4c", "6b8d3a", 480, 7, .55, sec=.009, net=.22), C("4c7730", "88a556", "7c9a44", 490, 7, .55, sec=.009, net=.22), C("557a35", "8ea55c", "7f9845", 500, 7, .45, sec=.008, net=.2), C("36562a", "9db07c", "5e7a3c", 510, 5, .75, .02, .012, .30)],               # hibiscus x2, bougainvillea, ivy
            [C("456833", "a9b98a", "7d9450", 520, 5, .75, .02, .012, .30), pinna(S, "5f8436", 530), agave(S), C("8d6b3e", "a98a5a", "75552f", 540, 8, .4, patch="6b4a2a", patch_t=1.1)]]                                                                                                     # ivy b, pinna, agave, dry leaf
    save("leaf_broad", np.concatenate([np.concatenate(r, 1) for r in rows], 0) * np.array([1.36, 1.30, 1.30]))


def petals():
    S = 256; v, u = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S, indexing="ij"); x = np.abs(u - .5) * 2; out = []

    def P(col, base, vein=None, seed=0, bt=.3, fan=9, edge=None, net=0):
        a = np.arctan2(u - .5, v + .12) * fan * 2; n = noise(S, S, 1, 1, 1.6, seed=600 + seed); nf = noise(S, S, 5, 2, 1.0, seed=640 + seed); c = np.ones((S, S, 3)) * hexc(col) * (1 + .06 * n + .04 * nf)[..., None]
        c = mix(c, hexc(edge or col) * 1.08 * np.ones_like(c), sm(.5, 1.0, v)); c = mix(c, hexc(vein or base) * np.ones_like(c), np.exp(-((a - np.round(a)) / .16)**2) * .28 * (1 - v * .6)); return mix(c, hexc(base) * np.ones_like(c), 1 - sm(bt * .4, bt * 1.3, v + .03 * n))
    L = [P("cc2a9a", "e07cc0", "8f1470", 1, .2, 5), P("de4bb0", "ec9ad0", "a82084", 2, .2, 5), P("e8794f", "eeb48a", "b84d2c", 3, .2, 5), P("dd3a1c", "f0a04a", "a81f12", 4, .22),
         P("e85a22", "f6c65a", "b8300f", 5, .35, edge="ee4a1c"), P("d8325a", "6d0f2a", "a01c40", 6, .34, 11, "e24a6e"), P("f0a24a", "a8322a", "d87a2c", 7, .30, 11, "f4b868"), P("f0c63c", "e0a020", None, 8),
         P("f6f5f0", "e6df8a", "d8d4c0", 9, .25), P("fbdc3e", "e0a81c", "e6b41e", 10, .2, 11), P("d868a6", "8c2a6c", "b84a8c", 11, .22, edge="e48aba"), P("ee7a30", "f2c040", None, 12, .5),
         P("c47a92", "a35f74", "e0a8b8", 13, .1, edge="d99aad"), P("c2a468", "a5854a", "8f713c", 14, .3), P("76853f", "5d7034", "8f5a56", 15, .4, edge="8a5a5e"), P("6b4722", "3e2814", "94683a", 16, .5)]
    save("leaf_petal", np.concatenate([np.concatenate(L[i * 4:i * 4 + 4], 1) for i in range(4)], 0))


def bark():
    H, W = 1536, 1024; v, u = np.meshgrid(np.arange(H) / H, np.arange(W) / W, indexing="ij")
    n0, n1, n2, nv, nh, nf = noise(H, W, 1, 1, 1.7, seed=801), noise(H, W, 3, 3, 1.4, seed=802), noise(H, W, 1.2, 1, 1.9, seed=803), noise(H, W, 5, .8, 1.3, seed=804), noise(H, W, .7, 9, 1.1, seed=805), noise(H, W, 14, 14, .6, seed=806)
    # ficus: pale grey, smooth, warty lines across, lichen
    c = np.ones((H, W, 3)) * hexc("948d80") * (1 + .10 * n0 + .06 * nv + .035 * nf)[..., None]; c = mix(c, hexc("6d6558") * np.ones_like(c), sm(.9, 1.9, nh) * .55); c = mix(c, hexc("b9b5a6") * np.ones_like(c), sm(.9, 1.7, n1) * .6); c = mix(c, hexc("7c8560") * np.ones_like(c), sm(1.0, 2.0, n2) * .55); save("leaf_bark_ficus", c)
    # rough brown-grey tree and shrub bark
    r = np.abs(noise(H, W, 5, 1.0, 1.25, seed=811)); c = np.ones((H, W, 3)) * hexc("81705c") * (1 + .10 * n0 + .05 * nf)[..., None]; c = mix(c, hexc("40342a") * np.ones_like(c), 1 - sm(.0, .42, r)); c = mix(c, hexc("a39a88") * np.ones_like(c), sm(1.0, 2.0, r) * .5); save("leaf_bark_tree", c)
    # royal palm: pale, nearly white-grey, faint rings, vertical hairlines, stains
    rings = np.zeros((H, W)); g = np.random.default_rng(7)
    ph = noise(H, W, 1, .01, 1.6, seed=821) * .0025
    for k in range(11): z = (k + g.uniform(-.2, .2)) / 11; d = np.abs((v + ph - z + .5) % 1 - .5); rings = np.maximum(rings, np.exp(-(d / g.uniform(.0018, .004))**2) * g.uniform(.4, 1))
    c = np.ones((H, W, 3)) * hexc("b4aea1") * (1 + .07 * n0 + .05 * nv + .03 * nf)[..., None]; c = mix(c, hexc("786f60") * np.ones_like(c), rings * .6); c = mix(c, hexc("857d6e") * np.ones_like(c), sm(1.3, 2.4, nv) * .45); c = mix(c, hexc("d2cdc0") * np.ones_like(c), sm(.8, 1.8, n1) * .5); c = mix(c, hexc("6f6b5c") * np.ones_like(c), sm(.9, 2.2, n2) * .45); save("leaf_bark_royal", c)
    # coconut palm: brown grey, crescent leaf scars with dark undersides, vertical cracks
    c = np.ones((H, W, 3)) * hexc("8c8071") * (1 + .10 * n0 + .06 * nv + .04 * nf)[..., None]; k = 14; f = (v + noise(H, W, 1.5, .02, 1.6, seed=831) * .004) * k; t = f % 1; c = mix(c, hexc("4b4035") * np.ones_like(c), np.exp(-(t / .10)**2) * .85 + np.exp(-((1 - t) / .03)**2) * .7); c = mix(c, hexc("b0a594") * np.ones_like(c), np.exp(-((t - .22) / .08)**2) * .5)
    cr = np.abs(noise(H, W, 8, 1.0, 1.2, seed=832)); c = mix(c, hexc("3f352b") * np.ones_like(c), (1 - sm(0, .16, cr)) * .7); c = mix(c, hexc("6c6a50") * np.ones_like(c), sm(1.0, 2.2, n2) * .4); save("leaf_bark_coco", c)
    # crown shaft: smooth waxy green with fine lines and paler patches
    c = np.ones((H, W, 3)) * hexc("7f9c4e") * (1 + .05 * noise(H, W, 10, .15, 1.0, seed=841) + .05 * n0 + .02 * nf)[..., None]; c = mix(c, hexc("a9b878") * np.ones_like(c), sm(.6, 1.9, noise(H, W, 2, .5, 1.7, seed=842)) * .45); c = mix(c, hexc("6a5e3c") * np.ones_like(c), sm(1.6, 2.6, noise(H, W, 3, 2, 1.2, seed=843)) * .5); save("leaf_shaft", c)
    # palm fibre: woven brown threads
    a, b = noise(H, W, 9, .8, .9, seed=851), noise(H, W, .8, 9, .9, seed=852); c = np.ones((H, W, 3)) * hexc("7d6243") * (1 + .20 * a + .16 * b + .06 * n0)[..., None]; c = mix(c, hexc("352719") * np.ones_like(c), sm(.6, 1.8, -a - b * .6) * .8); save("leaf_fibre", c)


def wood():
    """Joint-free wood grain along v, for slats, posts and boards that are real geometry."""
    S = 1024
    def grain(seed, knots=5):
        v, u = np.meshgrid(np.arange(S) / S, np.arange(S) / S, indexing="ij"); w = noise(S, S, 1.5, .35, 2.0, seed=seed) * .045; g = np.random.default_rng(seed); kn = np.zeros((S, S)); ds = np.zeros((S, S))
        for _ in range(knots): a, b, r = g.random(), g.random(), g.uniform(.008, .016); du, dv = (u - a + .5) % 1 - .5, (v - b + .5) % 1 - .5; q = du**2 + (dv * .42)**2; kn = np.maximum(kn, np.exp(-q / r**2)); ds += .03 * np.sign(du) * np.exp(-q / (r * 3.2)**2)
        rings = .5 + .5 * np.sin(2 * np.pi * (np.round(9) * (u + w + ds) + 0)); fine = noise(S, S, 14, .22, .9, seed=seed + 1); pores = noise(S, S, 22, .7, .5, seed=seed + 2); return rings, fine, pores, kn, noise(S, S, 1, .6, 1.8, seed=seed + 3), noise(S, S, 9, .30, 1.1, seed=seed + 4)
    r, f, p, k, b, cr = grain(901); c = mix(hexc("9a6a42") * np.ones((S, S, 3)), hexc("7a4e2e") * np.ones((S, S, 3)), r**3 * .75) * (1 + .085 * f + .05 * b)[..., None]; c = mix(c, hexc("4a2d1a") * np.ones_like(c), sm(1.3, 2.6, p) * .5); c = mix(c, hexc("3e2416") * np.ones_like(c), k * .8); save("leaf_wood", c)
    r, f, p, k, b, cr = grain(911, 3); c = hexc("e9e7df") * np.ones((S, S, 3)) * (1 + .014 * f + .025 * b - .02 * r**4)[..., None]; c = mix(c, hexc("a89c88") * np.ones_like(c), sm(2.35, 2.9, cr + .35 * b) * .85); c = mix(c, hexc("c9c4b4") * np.ones_like(c), sm(1.2, 2.4, b) * .35); save("leaf_wood_white", c)
    r, f, p, k, b, cr = grain(921, 6); c = hexc("b3a996") * np.ones((S, S, 3)) * (1 + .10 * f + .06 * b - .14 * r**3)[..., None]; c = mix(c, hexc("4e463b") * np.ones_like(c), sm(1.4, 2.4, cr) * .85); c = mix(c, hexc("6a5d4c") * np.ones_like(c), k * .7); save("leaf_driftwood", c)
    a, b = noise(S, S, 9, .8, .9, seed=931), noise(S, S, 2, 2, 1.6, seed=932); c = hexc("cdb68c") * np.ones((S, S, 3)) * (1 + .11 * a + .06 * b)[..., None]; c = mix(c, hexc("7d6845") * np.ones_like(c), sm(.9, 2.2, -a) * .7); save("leaf_rope", c)


def hedge():
    """Dark leafy inside of the hedges, seen only between the real leaves."""
    S = 1024; g = np.random.default_rng(951); c = np.ones((S, S, 3)) * hexc("151c0e") * (1 + .2 * noise(S, S, 2, 2, 1.5, seed=952))[..., None]; v, u = np.meshgrid(np.arange(S), np.arange(S), indexing="ij")
    for i in range(2600):
        x, y, a, l = g.uniform(0, S), g.uniform(0, S), g.uniform(0, 6.28), g.uniform(22, 38); w = l * .42; r = int(l) + 2; X, Y = np.arange(int(x) - r, int(x) + r), np.arange(int(y) - r, int(y) + r); yy, xx = np.meshgrid(Y, X, indexing="ij"); p, q = (xx - x) * np.cos(a) + (yy - y) * np.sin(a), -(xx - x) * np.sin(a) + (yy - y) * np.cos(a); m = (np.abs(q) < w * (1 - (p / l)**2)) & (np.abs(p) < l); k = (.35 + .65 * i / 2600) * g.uniform(.75, 1.15)
        col = hexc(["3d5722", "46652a", "324a1d", "587a34"][g.integers(4)]) * k * .62; sh = 1 - .25 * np.sign(q) * (np.abs(q) > 1) + .35 * (np.abs(q) <= 1.2); iy, ix = yy[m] % S, xx[m] % S; c[iy, ix] = np.clip(col[None] * sh[m][:, None], 0, 1)
    save("leaf_hedge", c)


T = dict(hedge=hedge, wood=wood, palm=palm, blade=blade, broad=broad, petals=petals, bark=bark)
for k in sys.argv[1:] or T: T[k]()
