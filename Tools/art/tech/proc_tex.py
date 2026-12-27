"""Drawn stand-ins for texture pictures that MOSS Image has not made yet: numpy patterns, 2048 px, seamless, through the same steps as pbr.py. As soon as SourceArt/ComfyUI/textures/<tex>.png
exists, pbr.py makes the real set over it.   $PY Tools/art/tech/proc_tex.py [names] [--force]"""
import json, math, os, sys
import numpy as np, cv2
from scipy.spatial import cKDTree
import pbr
from pbr import S, G, noise, unit, smooth, enc, lin, SRC, OUT
hexc = lambda h: lin(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)); Y, X = np.mgrid[0:S, 0:S].astype(np.float32); one = np.ones((S, S), np.float32)
col = lambda c: one[..., None] * hexc(c); mix = lambda a, b, m: a + (b - a) * m[..., None]; n01 = lambda *a, **k: np.clip(noise(*a, **k) * .22 + .5, 0, 1)


def cells(n, seed, jitter=1.0, k=2, sy=1.0):
    r = np.random.default_rng(seed); m = int(n * sy); g = np.stack(np.meshgrid(np.arange(m), np.arange(n), indexing="ij"), -1).reshape(-1, 2) + .5 + (r.random((m * n, 2)) - .5) * jitter; g = g / [m, n] * S; d, i = cKDTree(g % S, boxsize=S).query(np.stack([Y.ravel() + .5, X.ravel() + .5], -1), k=k, workers=-1); return d.reshape(S, S, k).astype(np.float32), i[:, 0].reshape(S, S), r.random((m * n, 4)).astype(np.float32)
def grid(n, joint, seed):
    c = S / n; fx, fy = np.abs((X + .5) % c - c / 2), np.abs((Y + .5) % c - c / 2); d = c / 2 - np.maximum(fx, fy); r = np.random.default_rng(seed).random((n, n, 4)).astype(np.float32); i = np.minimum((Y / c).astype(int), n - 1), np.minimum((X / c).astype(int), n - 1); return smooth(joint, joint + 3, d), r[i], d
def stones(n, seed, cs, jitter=1.0, dark=.35):
    """Loose stones: rounded cells in several colours."""
    d, i, r = cells(n, seed, jitter); e = d[..., 1] - d[..., 0]; w = S / n; h = np.sqrt(np.clip(e / (w * .75), 0, 1)) * (.6 + .4 * r[i][..., 1]); pal = np.stack([hexc(c) for c in cs]); c = pal[(r[i][..., 2] * len(cs)).astype(int) % len(cs)] * (.75 + .5 * r[i][..., 3:4]); return c * (dark + (1 - dark) * smooth(.05, .5, h))[..., None], h
def strokes_(n, seed, L, wd, cs, up=.0, ss=1):
    """Blades, fibres or leaves: many short tapered lines over the borders. Returns colour and height."""
    r = np.random.default_rng(seed); im = np.zeros((S, S, 3), np.float32) + hexc(cs[0]) * .25; h = np.zeros((S, S), np.float32); pal = [hexc(c) for c in cs]
    for k in range(n):
        x, y, a, l = r.random() * S, r.random() * S, (r.normal() * .7 - math.pi / 2) if up else r.random() * 6.283, r.uniform(*L); b = r.normal() * .5; c = pal[r.integers(len(pal))] * r.uniform(.55, 1.35) * (.45 + .75 * k / n); P = [(x, y)]
        for q in range(4): P.append((P[-1][0] + l / 4 * math.cos(a + b * q / 3), P[-1][1] + l / 4 * math.sin(a + b * q / 3)))
        w = r.uniform(*wd); N = [(-math.sin(a + b * q / 4), math.cos(a + b * q / 4)) for q in range(5)]; T = [math.sin(math.pi * (.15 + .85 * q / 4)) for q in range(5)]; poly = np.array([(p[0] + n_[0] * w * t, p[1] + n_[1] * w * t) for p, n_, t in zip(P, N, T)] + [(p[0] - n_[0] * w * t, p[1] - n_[1] * w * t) for p, n_, t in list(zip(P, N, T))[::-1]])
        for ox in ((0, S) if x < 60 else (0, -S) if x > S - 60 else (0,)):
            for oy in ((0, S) if y < 60 else (0, -S) if y > S - 60 else (0,)): z = np.round((poly + [ox, oy]) * 16).astype(np.int32); cv2.fillPoly(im, [z], tuple(float(v) for v in c), cv2.LINE_AA, 4); cv2.fillPoly(h, [z], float(.15 + .85 * k / n), cv2.LINE_AA, 4)
    return im, h


def metal_painted(): b = n01(2.4, 2, 40, 1); sc = np.zeros((S, S), np.float32); r = np.random.default_rng(2); [cv2.line(sc, (int(x), int(y)), (int(x + l * math.cos(a)), int(y + l * math.sin(a))), float(v), 1, cv2.LINE_AA) for x, y, a, l, v in zip(r.random(260) * S * .9 + 80, r.random(260) * S * .9 + 80, r.random(260) * 6.28, r.exponential(60, 260), r.uniform(.2, .8, 260))]; chip = smooth(.925, .95, n01(2.0, 10, 260, 3) * .85 + b * .15 + .04); c = mix(col("eeeeec") * (.93 + .09 * b)[..., None], col("8f8a84"), sc * .5); c = mix(c, col("6b5a4c"), chip); return c, .5 + .02 * noise(1.5, 20, 200, 5) - .3 * chip - .1 * sc
def metal_brushed(): a = np.random.default_rng(4).standard_normal((S, S)).astype(np.float32); a = G(a, (.6, 130)); a = a / a.std(); return col("c6c7c8") * (1 + .05 * a + .04 * (n01(2.4, 2, 12, 6) - .5))[..., None], a
def metal_rust(): a, b, f = n01(2.2, 3, 200, 7), n01(1.8, 6, 500, 8), n01(1.2, 40, 900, 9); c = mix(mix(col("6b3a20"), col("a2592b"), smooth(.35, .7, a)), col("3b2519"), smooth(.55, .8, b)); return c * (.7 + .6 * f)[..., None], a * .5 + b * .8 + f * .5
def plaster_wall(): a = noise(1.0, 60, 500, 10); return col("f1f0ec") * (1 + .03 * (n01(2.4, 2, 20, 11) - .5))[..., None], G(a, 1.5)
def fabric_canvas(): n = 256; u, v = X / S * n, Y / S * n; o = (np.floor(u) + np.floor(v)) % 2; hx, hy = np.abs(np.sin(np.pi * u)), np.abs(np.sin(np.pi * v)); h = np.where(o > 0, hx * (.6 + .4 * hy), hy * (.6 + .4 * hx)); t = .5 + .5 * np.random.default_rng(12).random((n, n))[(v % n).astype(int), (u % n).astype(int)].astype(np.float32); return col("ece8de") * (.55 + .45 * h * (.8 + .4 * (t - .5)))[..., None], h * 1.0
def leather_grain(): d, i, r = cells(170, 13, .95); e = np.clip((d[..., 1] - d[..., 0]) / 9, 0, 1); h = np.sqrt(e) + .15 * noise(2, 4, 60, 14); return col("2a2624") * (.55 + .6 * smooth(0, .6, e))[..., None], h
def tile_white(): m, r, d = grid(8, 7, 15); c = mix(col("8f908d"), col("f3f4f2") * (.95 + .08 * r[..., :1]), m); return c, smooth(6, 22, d) * 3 + .02 * noise(2, 3, 30, 16) + r[..., 1] * .1
def pool_tiles(): m, r, d = grid(20, 5, 17); pal = np.stack([hexc(c) for c in ("2aa7b8", "4fc0cb", "1f8ea6", "78d2d6", "35b3c0")]); return mix(col("e6ece9"), pal[(r[..., 0] * 5).astype(int) % 5] * (.85 + .3 * r[..., 1:2]), m), smooth(4, 14, d) * 3
def tile_checker(): m, r, d = grid(6, 3, 18); o = ((np.floor(X / S * 6) + np.floor(Y / S * 6)) % 2)[..., None]; return mix(col("5b5a57"), np.where(o > 0, hexc("e9e6de"), hexc("18181a")) * (.93 + .12 * r[..., :1]) * (1 + .05 * noise(2.2, 2, 60, 19)[..., None]), m), smooth(2, 9, d) * 2
def terrazzo_pink():
    c = col("ecc6bd") * (1 + .03 * noise(2, 4, 200, 20))[..., None]; R = np.random.default_rng(21)
    for n, s, cs in ((46, 22, ("f7f2ea", "2a2826", "f1e2d2", "b4884a", "e7a18e")), (110, 23, ("f4ede4", "3a3532", "d9b0a0", "c79a58"))): d, i, r = cells(n, s, 1.0); w = S / n; m = smooth(2, 5, (d[..., 1] - d[..., 0]) - w * (.18 + .75 * r[i][..., 0])); pal = np.stack([hexc(q) for q in cs]); c = mix(c, pal[(r[i][..., 1] * len(cs)).astype(int) % len(cs)] * (.85 + .3 * r[i][..., 2:3]), m)
    return c, one * .5 + .01 * noise(1, 50, 500, 24)
def marble_white(): w = noise(2.8, 1, 16, 25); a, b = noise(2.6, 1, 24, 26) + .5 * w, noise(2.4, 3, 60, 27); v = np.exp(-(np.abs(a) / .05)**.8) * .6 + np.exp(-(np.abs(b + .3 * w) / .035)**.8) * .22; return mix(col("f3f2ef"), col("7c8086"), np.clip(v * n01(2, 2, 20, 28) * 1.5, 0, 1)), one * .5 + .01 * noise(1, 50, 500, 29)
def roof_gravel(): return stones(120, 30, ("b9b5ac", "9b9790", "cfcac0", "85827c", "a89f92"))
def gravel(): return stones(90, 31, ("d3c6ad", "b9aa8f", "e2d8c4", "9f917a", "c9bfae"))
def rock_coral(): d, i, r = cells(60, 32); p = smooth(9, 3, d[..., 0]) * (r[i][..., 0] > .45); a = n01(2.0, 3, 400, 33); return mix(col("d8ccb4") * (.75 + .5 * a)[..., None], col("8a7c66"), G(p.astype(np.float32), 1) * .8), a * 2.2 - p * 1.2
def soil(): c, h = stones(230, 34, ("3b2a1e", "4d3827", "2a1d15", "5b4430")); q, g = strokes_(2600, 35, (24, 80), (2, 6), ("5a3f2a", "3c2a1c", "76583a")); m = smooth(.02, .1, g); return mix(c, q, m), h * .6 + g * 1.2
def sand_dry(): f = np.random.default_rng(36).random((S, S)).astype(np.float32); a = n01(2.6, 3, 40, 37); d, i, r = cells(60, 38); sh = smooth(5, 3, d[..., 0]) * (r[i][..., 0] > .8); return mix(col("dfc79d") * (.82 + .22 * f + .10 * (a - .5))[..., None], col("f2e8d6"), sh), a * 3 + .25 * G(f, .8) / G(f, .8).std() * .2 + sh * .3
def sand_ripple(): f = np.random.default_rng(39).random((S, S)).astype(np.float32); w = noise(3, 1, 6, 40); p = np.sin(2 * np.pi * (Y / S * 14) + w * 1.6 + .6 * noise(2.6, 2, 14, 41)); return col("dcc49a") * (.86 + .14 * f + .05 * p)[..., None], (1 - np.abs(p)) * 1.2 + .1 * f
def sand_wet(): f = np.random.default_rng(42).random((S, S)).astype(np.float32); a = n01(2.4, 2, 60, 43); return col("8a7456") * (.88 + .12 * f + .16 * (a - .5))[..., None], a + .05 * f
def grass_lawn(): return strokes_(60000, 44, (22, 52), (1.6, 3.2), ("4f7a2c", "3f6826", "6a9138", "7da045", "355a22"), .6)
def grass_wild(): c, h = strokes_(42000, 45, (30, 90), (1.4, 3.0), ("8a8a45", "6f7d3a", "b3a263", "a08f55", "566c2f", "c4b47a"), .3); s, g = sand_dry(); m = smooth(.0, .06, h) * smooth(.28, .42, n01(2.4, 3, 40, 46) + h * .35); return mix(s * .8, c, m), h * m * 2
def hedge(): return strokes_(16000, 47, (34, 58), (8, 14), ("2f5a24", "3e6f2b", "264a1e", "568637", "6b9a45"))
def carpet_club(): c = strokes_(9000, 48, (14, 22), (2, 4), ("3a2450", "2c1b40", "4a2d66"))[0]; w = np.sin(2 * np.pi * (X / S * 4 + .35 * np.sin(2 * np.pi * Y / S * 2))) * np.sin(2 * np.pi * (Y / S * 4 + .35 * np.sin(2 * np.pi * X / S * 2))); f = np.random.default_rng(49).random((S, S)).astype(np.float32); return mix(c * 1.6, col("7a4f9c"), smooth(.55, .62, np.abs(w)) * .55) * (.7 + .6 * f)[..., None], G(f, 1) * 3
def floor_epoxy(): a = n01(2.4, 2, 60, 50); s = smooth(.78, .9, n01(2.6, 2, 14, 51)); return mix(col("9a9c9b") * (.92 + .14 * a)[..., None], col("3c3a38"), s * .55), .5 + .02 * a
def roof_shingle(): n, k = 24, 12; row = np.floor(Y / S * n); r = np.random.default_rng(52); u = X / S * k + r.random(n)[row.astype(int) % n] * 0 + (row % 2) * .5; v = Y / S * n % 1; t = r.random((n, k)).astype(np.float32)[row.astype(int) % n, np.floor(u).astype(int) % k]; f = r.random((S, S)).astype(np.float32); gap = smooth(.02, .035, np.minimum(u % 1, 1 - u % 1)); return mix(col("2a2a2c"), col("7d7f84") * (.62 + .55 * t + .35 * f)[..., None], gap * smooth(0, .08, v) * .85 + .15), v * 2.2 * gap + .3 * f
def roof_terracotta(): n, m = 10, 7; u = X / S * n; row = np.floor(Y / S * m); v = Y / S * m % 1; r = np.random.default_rng(53).random((m, 2 * n, 2)).astype(np.float32); up = np.abs(np.cos(np.pi * u)); k = np.floor(u * 2 + .5).astype(int) % (2 * n); t = r[row.astype(int) % m, k]; h = np.where(np.cos(2 * np.pi * u) > 0, up, .45 * (1 - np.abs(np.sin(np.pi * u)))) * 3 + v * 1.2; c = mix(col("b9643f"), col("d59a72"), t[..., 0] * .7 + .3 * n01(2, 4, 200, 54)); return c * (.35 + .65 * smooth(.0, .10, v) * (.55 + .45 * up))[..., None], h
def bark_palm(): w = noise(2.6, 1, 10, 55); p = np.sin(2 * np.pi * (Y / S * 11) + w * .9); f = n01(1.6, 6, 400, 56); return col("a9a093") * (.75 + .3 * f + .06 * p)[..., None], f * 1.2 + smooth(-.9, -1, p) * -2
def bark_coconut(): w = noise(2.6, 1, 10, 57); p = (Y / S * 14 + w * .22) % 1; f = n01(1.6, 6, 400, 58); return col("8d7a66") * (.5 + .4 * f + .3 * p)[..., None], p * 2.4 + f


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if a[0] != "-"]; f = OUT + "/sets.json"; T = OUT + "/_fx/_proc"; os.makedirs(T, exist_ok=True); keep = pbr.SRC
    for n in sorted(pbr.AI):
        g = globals().get(n)
        if not callable(g) or (A and n not in A) or (os.path.exists(f"{keep}/{n}.png") and n not in pbr.DRAWN) or (os.path.exists(f"{OUT}/{n}_ORM.png") and "--force" not in sys.argv and not A): continue
        c, h = g(); h = h - G(h, 200); h = h / (h.std() + 1e-6); c = np.clip(c, 0, 1); im = enc(np.clip(c, 0, 1)); cv2.imwrite(f"{T}/{n}.png", (im[..., ::-1] * 255 + .5).astype(np.uint8)); pbr.SRC = T; q = dict(pbr.SETS.get(n, {})); q.update(joint=None, clean=None, tile=q.get("tile") if n in ("pool_tiles",) else None); pbr.SETS[n] = q; pbr.HEIGHT = h.astype(np.float32); r = pbr.make(n); pbr.HEIGHT = None; pbr.SRC = keep
        J = json.load(open(f)); J[n] = {**r, "drawn": True}; json.dump(dict(sorted(J.items())), open(f, "w"), indent=1)
