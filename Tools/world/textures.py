"""Ground textures with exact joints: photo textures of the ComfyUI queue laid into real slab, brick and tile patterns, plus iron covers and lines. Seamless.
usage: $PY Tools/world/textures.py [names]     writes SourceArt/Models/ground/tex/<name>_C.png (colour), _N.png (normal, DirectX), _M.png (R height, G roughness detail, B occlusion)"""
import math, os, sys
import cv2, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/"); SRC = ROOT + "/SourceArt/ComfyUI/textures/"; OUT = ROOT + "/SourceArt/Models/ground/tex/"; os.makedirs(OUT, exist_ok=True)
S = 2048; want = sys.argv[1:]; rng = np.random.default_rng(11)


def src(name, size=S, fallback=None):
    p = SRC + name + ".png"
    if not os.path.exists(p):
        if fallback is None: raise FileNotFoundError(name)
        return fallback
    return cv2.resize(cv2.imread(p, cv2.IMREAD_COLOR)[:, :, ::-1], (size, size), interpolation=cv2.INTER_AREA if size < 1536 else cv2.INTER_CUBIC).astype(np.float32) / 255


def noise(beta=1.6, lo=1, hi=400, seed=0, n=S):
    """Periodic cloud noise, mean 0, about -1..1."""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; k = np.hypot(f[:, None], f[None, :]); a = np.where((k >= lo) & (k <= hi), np.maximum(k, 1.0) ** -beta, 0); z = np.fft.ifft2(a * np.exp(2j * np.pi * r.random((n, n)))).real; return (z / (z.std() * 2.5)).astype(np.float32)


blur = lambda a, s: cv2.GaussianBlur(np.pad(a, [(64, 64), (64, 64)] + [(0, 0)] * (a.ndim - 2), mode="wrap"), (0, 0), s)[64:-64, 64:-64]
lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
V, U = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S, indexing="ij"); V = 1 - V          # u right, v up, 0..1


def save(name, col, h, metres, rough=None, ao=None, strength=1.0):
    """h: height in metres; metres: size of the picture."""
    px = metres / S; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength; n = np.stack([-dx, -dy, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2)[:, :, None]   # rows run down: dy already is the DirectX green
    lo, hi = np.percentile(h, .5), np.percentile(h, 99.5); hn = np.clip((h - lo) / max(hi - lo, 1e-6), 0, 1); rough = np.full_like(h, .5) if rough is None else rough; ao = np.clip(1 - 9 * np.maximum(0, blur(h, 9) - h) / max(hi - lo, 2e-3) * .25, .3, 1) if ao is None else ao
    w = lambda s, a: cv2.imwrite(OUT + name + s, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1]); w("_C.png", col); w("_N.png", n * .5 + .5); w("_M.png", np.stack([hn, np.clip(rough, 0, 1), ao], 2)); print(name, "ok", col.mean((0, 1), dtype=np.float64).round(3), flush=True)


def grid(nx, ny, shift=0.0):
    """Slab pattern: id per pixel, position inside the slab, distance to the nearest joint in 0..1 of the picture. shift: running bond."""
    r = np.floor(V * ny).astype(int); uu = (U + shift * r / nx) % 1.0; c = np.floor(uu * nx).astype(int); fu, fv = uu * nx - c, V * ny - r; d = np.minimum(np.minimum(fu, 1 - fu) / nx, np.minimum(fv, 1 - fv) / ny); return (r * 131 + c * 17 + 3), fu, fv, d


def slabs(name, tex, nx, ny, metres, tint="ffffff", joint=.008, depth=.004, shift=0.0, var=.07, turn=False, jcol="6b655c", rnd=.004, detail=.0008, crack=0, gum=0, contrast=1.0, sat=1.0, hue=.0):
    t = src(tex) if isinstance(tex, str) else tex; ids, fu, fv, d = grid(nx, ny, shift); u = np.unique(ids); L = int(ids.max()) + 1; o1, o2, g, tr, w1, w2 = [np.random.default_rng(5 + i).random(L).astype(np.float32) for i in range(6)]
    x = ((fu / nx + o1[ids]) * S).astype(int) % S; y = ((fv / ny + o2[ids]) * S).astype(int) % S
    if turn: q = tr[ids] > .5; x, y = np.where(q, y, x), np.where(q, x, y)
    c = t[y, x]; m = t.mean((0, 1)); c = m + (c - m) * contrast; c = c * hexc(tint) * (1 + var * (g[ids] * 2 - 1))[:, :, None]; c = c * (1 + hue * np.stack([w1[ids] - .5, np.zeros_like(U), w2[ids] - .5], 2)); gr = lum(c)[:, :, None]; c = gr + (c - gr) * sat
    dm = d * metres; e = smooth(joint / 2, joint / 2 + rnd, dm); l = lum(t)[y, x]; h = depth * e + detail * (l - blur(lum(t), 6)[y, x]) / max(.02, l.std()) * e; edge = 1 - smooth(0, .05, dm - joint / 2)
    dirt = np.clip(.5 + .5 * noise(1.5, 1, 60, 3), 0, 1); c = c * (1 - .20 * edge * (.4 + dirt))[:, :, None] * (1 - .10 * dirt)[:, :, None]; c = c * e[:, :, None] + hexc(jcol) * (.7 + .5 * dirt)[:, :, None] * (1 - e)[:, :, None]
    r = .5 + .12 * dirt - .1 * e + .1 * noise(1.2, 8, 200, 9)
    if crack:
        for i in range(crack): p = rng.random(2) * S; a = rng.random() * 6.28; pts = [];
        for i in range(crack):
            p = rng.random(2) * S * .8 + S * .1; a = rng.random() * 6.28; pts = []
            for _ in range(40): pts.append(p.copy()); a += rng.normal(0, .35); p = p + np.array([math.cos(a), math.sin(a)]) * S * .008
            k = np.zeros((S, S), np.float32); cv2.polylines(k, [np.array(pts, np.int32)], False, 1.0, 2, cv2.LINE_AA); same = ids == ids[int(np.clip(pts[0][1], 0, S - 1)), int(np.clip(pts[0][0], 0, S - 1))]; k = cv2.GaussianBlur(k * same, (0, 0), 1.0); h = h - .003 * k; c = c * (1 - .55 * np.clip(k, 0, 1))[:, :, None]
    if gum:
        k = np.zeros((S, S), np.float32)
        for i in range(gum): cv2.ellipse(k, (int(rng.random() * S), int(rng.random() * S)), (int(rng.integers(5, 11)), int(rng.integers(5, 10))), rng.random() * 180, 0, 360, float(rng.uniform(.4, .9)), -1, cv2.LINE_AA)
        k = cv2.GaussianBlur(k, (0, 0), 1.2); c = c * (1 - .42 * k)[:, :, None]; h = h + .0008 * k
    save(name, c, h, metres, r); return ids


def asphalt():
    a = src("asphalt_new"); l = lum(a); hp = l - blur(l, 5); st = np.clip(hp / hp.std() / 3, -1, 1); base = .165 + .06 * st + .012 * noise(1.7, 1, 40, 1); chips = smooth(.55, .95, st) * (.5 + .5 * np.random.default_rng(3).random((S, S)).astype(np.float32)); c = np.stack([base * 1.0, base * 1.0, base * 1.02], 2) + chips[:, :, None] * .10
    save("asphalt_new", c, .0016 * blur(st, .8), 3.0, .55 - .2 * chips + .06 * noise(1.5, 1, 80, 2))
    b = src("asphalt_worn"); l = lum(b); dark = blur(l, 3) < blur(l, 40) - .055; m = cv2.dilate(dark.astype(np.uint8), np.ones((13, 13), np.uint8)); b8 = (np.clip(cv2.inpaint((b[::2, ::2] * 255).astype(np.uint8), m[::2, ::2], 5, cv2.INPAINT_TELEA) / 255, 0, 1)).astype(np.float32); fill = cv2.resize(b8, (S, S), interpolation=cv2.INTER_CUBIC)
    fine = np.roll(b, (700, 900), (0, 1)); fine = fine - blur(fine, 8); mm = blur(m.astype(np.float32), 4)[:, :, None]; c = b * (1 - mm) + (blur(fill, 6) + fine * (1 - np.roll(mm, (700, 900), (0, 1)))) * mm; low = blur(c, 50); c = c - low + low.mean((0, 1)) * .55 + low * .45; l = lum(c); hp = np.clip((l - blur(l, 4)) / .05, -1.2, 1.2)
    net = np.zeros((S, S), np.float32)                           # hairline cracks of our own, thin and few
    for i in range(7):
        p = rng.random(2) * S; a_ = rng.random() * 6.28; pts = []
        for _ in range(int(rng.integers(40, 130))): pts.append(p.copy()); a_ += rng.normal(0, .28); p = p + np.array([math.cos(a_), math.sin(a_)]) * 14
        for ox in (-S, 0, S):
            for oy in (-S, 0, S): cv2.polylines(net, [(np.array(pts) + [ox, oy]).astype(np.int32)], False, 1.0, int(rng.integers(2, 4)), cv2.LINE_AA)
    net = blur(net, .9); c = c * (1 - .5 * net)[:, :, None] * .82; save("asphalt_worn", c, .0018 * blur(hp, .8) - .003 * net, 4.0, .55 + .08 * noise(1.5, 1, 80, 2))


def herring():
    n = 16; i, j = np.floor(U * n).astype(int), np.floor(V * n).astype(int); d = (i - j) % 4; fu, fv = U * n - i, V * n - j; hz = d < 2
    bi = np.where(d == 1, i - 1, i); bj = np.where(d == 2, j - 1, j); x = np.where(d == 1, fu + 1, fu); y = np.where(d == 2, fv + 1, fv); L, W_ = np.where(hz, 2, 1), np.where(hz, 1, 2); dist = np.minimum(np.minimum(x, L - x), np.minimum(y, W_ - y)) * .1
    ids = ((bi % n) * 37 + (bj % n) * 101) % 997; g, w = np.random.default_rng(4).random(997).astype(np.float32), np.random.default_rng(6).random(997).astype(np.float32); t = lum(src("paving_coral")); t2 = lum(src("concrete_smooth")); X = ((x * .06 + g[ids]) * S).astype(int) % S; Y = ((y * .06 + w[ids]) * S).astype(int) % S; f = .4 + .6 * t2[Y, X] / t2.mean(); f = 1 + (f - 1) * 1.8; gr = 1.0
    pal = np.stack([hexc(k) for k in ("cf8a70", "d99a80", "c27c66", "dba58c", "c98f7c", "e0ae96", "b97462")]); c = pal[(w[ids] * 6.99).astype(int)] * (.86 + .2 * g[ids])[:, :, None] * f[:, :, None]; e = smooth(.0022, .0062, dist); dirt = np.clip(.5 + .5 * noise(1.5, 1, 60, 3), 0, 1); c = c * (1 - .22 * dirt)[:, :, None]
    sand = hexc("a8977c") * (.75 + .35 * dirt)[:, :, None]; c = c * e[:, :, None] + sand * (1 - e)[:, :, None]; tilt = (g[ids] - .5) * (x / L - .5) * .0016 + (w[ids] - .5) * (y / W_ - .5) * .0016; save("coral", c, .0042 * e + tilt * e + .0006 * (f - 1) * 8 * e + (g[ids] - .5) * .001 * e, 1.6, .62 + .1 * dirt - .1 * e)


def chips(base, cols, n, r0, r1, seed, size=S):
    r = np.random.default_rng(seed); im = np.ones((size, size, 3), np.float32) * base
    for i in range(n):
        p = r.random(2) * size; k = r.integers(5, 8); a = np.sort(r.random(k) * 6.28); q = r.uniform(r0, r1) * (size / 2048) * r.uniform(.55, 1, k); P = np.stack([p[0] + q * np.cos(a), p[1] + q * np.sin(a) * r.uniform(.6, 1)], 1); c = cols[r.integers(len(cols))] * r.uniform(.85, 1.1)
        for ox in (0, -size) if p[0] > size - 60 else (0, size) if p[0] < 60 else (0,):
            for oy in (0, -size) if p[1] > size - 60 else (0, size) if p[1] < 60 else (0,): cv2.fillConvexPoly(im, ((P + [ox, oy]) * 8).astype(np.int32), [float(v) for v in c], cv2.LINE_AA, 3)
    return im


def terrazzo():
    t = chips(hexc("ecc9c0"), [hexc(k) for k in ("f7efe8", "f3e3d8", "8f6a62", "d98a78", "6f9c98", "fbf8f2", "caa15a", "b8a9a0")], 5200, 6, 26, 8); ids, fu, fv, d = grid(2, 2); dm = d * 2.4; e = smooth(.002, .0035, dm); br = hexc("b9924e"); c = t * (1 - .07 * np.clip(noise(1.6, 1, 30, 3), -1, 1))[:, :, None]; c = c * e[:, :, None] + br * (1 - e)[:, :, None]; save("terrazzo", c, .0006 * e, 2.4, .32 + .06 * noise(1.4, 1, 60, 5))
    t = chips(hexc("f0e4d0"), [hexc(k) for k in ("fbf6ea", "e2866c", "4fa7a8", "d9c7a6", "c9b38c", "fffdf6")], 4200, 4, 17, 9); slabs("deco", t, 4, 4, 2.4, joint=.006, depth=.003, var=.045, jcol="a08e74", rnd=.003, detail=.00015, hue=.05, gum=14)


def pool():
    ids, fu, fv, d = grid(20, 20); g, w = np.random.default_rng(1).random(9999).astype(np.float32), np.random.default_rng(2).random(9999).astype(np.float32); ids = ids % 9999; pal = np.stack([hexc(k) for k in ("4fb9c9", "6ccbd4", "3aa6bd", "8edbe0", "5bc3cc", "2f94b4", "a9e6e6")]); c = pal[(g[ids] * 6.99).astype(int)] * (.92 + .16 * w[ids])[:, :, None]; e = smooth(.0015, .0035, d * 1.0); save("pool", c * e[:, :, None] + hexc("e6efec") * (1 - e)[:, :, None], .0016 * e, 1.0, .25 + .4 * (1 - e))


def luna(): t = src("tiles_luna"); l = lum(t); g = blur(l, 40); joint = smooth(.10, .30, blur(np.maximum(0, .42 - l), 1.2) * 2.2); t = lum(t)[:, :, None] + (t - lum(t)[:, :, None]) * 1.25; save("luna", t * (.98 - .10 * np.clip(noise(1.6, 1, 40, 3), -1, 1))[:, :, None], -.0014 * joint + .00015 * noise(1.0, 20, 300, 4), 1.1, .42 + .12 * noise(1.5, 1, 60, 6) + .2 * joint)


def iron():
    rust = np.clip(.5 + .5 * noise(1.5, 1, 90, 21), 0, 1); base = lambda k: (hexc("4b4a49") * (1 - k) + hexc("6d5039") * k)
    r = np.hypot(U - .5, V - .5) * 2; a = np.arctan2(V - .5, U - .5); X, Y = (U - .5) * 24, (V - .5) * 24; stud = smooth(.36, .24, np.maximum(np.abs(X % 1 - .5), np.abs(Y % 1 - .5)) + .0 * r); h = .004 * stud * smooth(.80, .77, r); h += .004 * smooth(.80, .82, r) * smooth(.95, .93, r) - .01 * smooth(.945, .955, r) * smooth(.985, .975, r); hole = smooth(.05, .035, np.hypot(np.abs(U - .5) - .33, V - .5)); h -= .012 * hole; c = base((.55 * rust)[:, :, None]) * (1 + .35 * smooth(0, .004, h))[:, :, None] * (1 - .6 * hole)[:, :, None] * (1 - .55 * smooth(.945, .955, r) * smooth(.985, .975, r))[:, :, None]; save("manhole", c, h, .7, .5 + .3 * rust)
    slot = smooth(.10, .13, np.abs((U * 14) % 1 - .5)) ; fr = np.minimum(np.minimum(U, 1 - U) * 3, np.minimum(V, 1 - V)); b = np.maximum(1 - (1 - slot) * smooth(.14, .16, fr) * smooth(.03, .05, np.abs(V - .5)), 0); save("drain", base((.5 * rust)[:, :, None]) * (.10 + .9 * b)[:, :, None], .02 * b, .9, .5 + .3 * rust)
    q = np.maximum(np.abs(U - .5), np.abs(V - .5)) * 2; r = np.hypot(U - .5, V - .5) * 2; k = (r * 9) % 1; bars = smooth(.18, .26, np.abs(k - .5)); sp = smooth(.045, .06, np.abs((a / (2 * math.pi) * 16) % 1 - .5) * r); b = np.maximum(bars, 1 - sp); b = np.where(r > .96, np.maximum(smooth(.18, .26, np.abs((np.abs(U - .5) + np.abs(V - .5)) * 14 % 1 - .5)), 0), b); b = np.maximum(b, smooth(.93, .95, q)); inner = smooth(.36, .33, r); b = b * (1 - inner) + 0; soil = hexc("4a3728") * (.7 + .5 * rust)[:, :, None]; c = base((.35 * rust)[:, :, None]) * .9; c = c * b[:, :, None] + soil * .55 * (1 - b)[:, :, None] * (1 + .8 * inner)[:, :, None]; save("grate", c, .02 * b, 1.1, .5 + .3 * rust)
    q = np.maximum(np.abs(U - .5), np.abs(V - .5)) * 2; D = ((U + V) * 14) % 1, ((U - V) * 14) % 1; bump = smooth(.30, .20, np.minimum(np.abs(D[0] - .5) + 2.2 * np.abs(D[1] - .5), np.abs(D[1] - .0) * 0 + np.abs(((U - V) * 14 + .5) % 1 - .5) * 9)); h = .003 * bump * smooth(.88, .86, q) - .008 * smooth(.90, .92, q) * smooth(.98, .96, q); c = base((.4 * rust)[:, :, None]) * 1.25 * (1 - .6 * smooth(.90, .92, q) * smooth(.98, .96, q))[:, :, None]; save("cover", c, h, .6, .45 + .3 * rust)
    ids, fu, fv, d = grid(2, 2); X, Y = (U * 12) % 1 - .5, (V * 12) % 1 - .5; dome = smooth(.32, .20, np.hypot(X, Y)); e = smooth(.002, .004, d * .6); c = hexc("d8a33c") * (.9 + .15 * dome - .25 * np.clip(rust, 0, 1) * (1 - .5 * dome))[:, :, None] * (.5 + .5 * e)[:, :, None]; save("tactile", c, .005 * dome + .002 * e, .6, .6 + .1 * rust)


def wild():
    """Dry coast grass: the photo of the wild grass, or, while it is missing, the lawn photo bleached and broken up by sand."""
    if os.path.exists(SRC + "grass_wild.png"): plain("wild", "grass_wild", 3.0, "ffffff", .012, 1.4, .5, .92, mean="857a4c"); return
    g, s_ = src("grass_lawn"), src("sand_dry"); l = lum(g)[:, :, None]; m = smooth(-.10, .22, noise(1.3, 2, 40, 71) + .55 * noise(.8, 12, 200, 72) + .25)[:, :, None]; dry = (l + (g - l) * .25) * hexc("e8cf8e") * 1.9; green = g * hexc("dcd08a") * 1.35; q = np.clip(.5 + .8 * noise(1.4, 1, 24, 73), 0, 1)[:, :, None]; c = (dry * q + green * (1 - q)) * m + s_ * (hexc("c6b28c") / s_.mean((0, 1))) * (1 - m); c = c * .92; save("wild", c, .010 * blur(np.clip((l[:, :, 0] - blur(l[:, :, 0], 20)) / .08, -2, 2), 1.2) * m[:, :, 0] + .006 * m[:, :, 0], 3.0, .92 + .05 * noise(1.3, 1, 60, 74))


def plain(name, tex, metres, tint="ffffff", amount=.0012, sig=2.0, flat=.5, rough=.75, contrast=1.0, mean=None, turn=False):
    """A photo texture with its large light and dark areas evened out and a height made from its small detail."""
    t = src(tex); t = np.ascontiguousarray(np.rot90(t)) if turn else t; avg = lambda a: a.mean((0, 1), dtype=np.float64).astype(np.float32); low = blur(t, 60); c = t - low * flat + avg(low) * flat; m = avg(c);      # float64: the short floats lost some percent of red over four million pixels
    c = (m + (c - m) * contrast) * hexc(tint); c = c if mean is None else c * (hexc(mean) / np.maximum(avg(c), .02)); l = lum(t); hp = (l - blur(l, 24)); hp = np.clip(hp / max(hp.std(), .01), -2.5, 2.5); save(name, c, amount * blur(hp, sig), metres, rough + .08 * noise(1.4, 1, 80, 7))


def deck():
    """Boards 14 cm wide running along v, from the plank photo or the plain wood."""
    t = src("wood_deck"); n = 14; ids = np.floor(U * n).astype(int); fu = U * n - ids; row = np.random.default_rng(3).random(64).astype(np.float32); vv = V + row[ids]; end = np.floor(vv).astype(int); g = np.random.default_rng(12).random(999).astype(np.float32); k = (ids * 7 + (end % 1) * 31) % 999; l = lum(t); X = (((fu - .5) * .055 + g[k]) * S).astype(int) % S; hpmask = l; c = t[((1 - vv % 1) * S).astype(int) % S, X]; d = np.minimum(fu, 1 - fu) * .143; e = smooth(.003, .008, d); de = np.minimum(vv % 1, 1 - vv % 1) * 2.0; e = e * smooth(.002, .005, de); med = np.median(l); c = np.where((lum(c) < med * .62)[:, :, None], t.mean((0, 1)) * .9, c); c = c * (.80 + .34 * g[(k * 3) % 999])[:, :, None]
    nail = np.zeros((S, S), np.float32)
    for i in range(n):
        for yy in (.02, .27, .52, .77):
            for s_ in (.22, .78): cv2.circle(nail, (int((i + s_) / n * S), int(((yy + row[i]) % 1) * S)), 4, 1.0, -1, cv2.LINE_AA)
    c = c * e[:, :, None] * (1 - .55 * nail)[:, :, None] + .05 * (1 - e)[:, :, None]; lc = lum(c); save("deck", c, .006 * e + .0010 * np.clip((lc - blur(lc, 5)) / .05, -1.5, 1.5) * e + .0008 * (np.sin(fu * math.pi)), 2.0, .72 + .1 * noise(1.3, 1, 60, 2))


def noises():
    """Four different clouds in one picture for large variation in the materials (R soft, G medium, B blotches, A fine)."""
    q = noise(1.6, 3, 40, 33); n = [np.clip(.5 + .5 * k, 0, 1) for k in (noise(1.7, 1, 60, 31), noise(1.3, 3, 160, 32), np.sign(q) * np.abs(q) ** .6, noise(.7, 6, 500, 34))]; cv2.imwrite(OUT + "noise_M.png", (np.stack([n[2], n[1], n[0], n[3]], 2) * 255 + .5).astype(np.uint8)); print("noise ok")


def steps():
    """Trails of footprints in sand, 5.2 m wide picture: bare feet and shoes, soft and half blown away."""
    h = np.zeros((S, S), np.float32); px = S / 5.2; r = np.random.default_rng(17)

    def foot(x, y, a, side, dep, bare):
        k = np.zeros((S, S), np.float32); c, s = math.cos(a), math.sin(a); el = lambda f, q, l, w, v: [cv2.ellipse(k, (int((x + (f * c - q * s) * px) % S) + ox, int((y + (f * s + q * c) * px) % S) + oy), (int(l * px), int(w * px)), math.degrees(a), 0, 360, v, -1, cv2.LINE_AA) for ox in (0, S, -S) for oy in (0, S, -S)]
        el(-.085, 0, .045, .034, 1.0); el(.0, .008 * side, .075, .026, .75); el(.065, 0, .058, .046, 1.0)
        if bare: [el(.125 + .012 * (2 - abs(i - 1)), (-.032 + .016 * i) * side, .012, .009, .8) for i in range(5)]
        x0, x1, y0, y1 = 0, S, 0, S; b = blur(k, 5); return -dep * b + dep * .42 * np.maximum(0, blur(k, 16) * 1.9 - b * 1.5)
    for t in range(13):
        x, y = r.random(2) * S; a = r.random() * 6.28; st = r.uniform(.62, .78) * px; bare = r.random() < .7; dep = r.uniform(.006, .017)
        for i in range(int(r.integers(5, 12))): a += r.normal(0, .07); sd = 1 if i % 2 else -1; h += foot(x - math.sin(a) * sd * .09 * px, y + math.cos(a) * sd * .09 * px, a + sd * .10, sd, dep, bare); x, y = (x + math.cos(a) * st) % S, (y + math.sin(a) * st) % S
    h += .006 * noise(1.1, 6, 40, 41); save("steps", np.ones((S, S, 3), np.float32) * .5, h, 5.2)


def own(name):
    """Drawn stand-ins for natural ground while the photo textures are not there yet."""
    r = np.random.default_rng(len(name) * 7); n1, n2, n3 = noise(1.6, 1, 60, 51), noise(1.0, 8, 300, 52), noise(.35, 60, 900, 53); one = lambda c: np.ones((S, S, 3), np.float32) * hexc(c)
    if name in ("sand", "ripple", "sandwet"):
        c = one(dict(sand="dcc8a2", ripple="dfccA8", sandwet="93805f")[name]) * (1 + .05 * n1 + .05 * n2 + .13 * n3)[:, :, None]; h = .0012 * n3 + .003 * n2
        if name == "ripple": w = np.sin((V * 26 + 1.6 * n1 + .5 * noise(1.4, 2, 14, 54)) * 6.283); w = np.where(w > 0, w ** .8 if False else np.abs(w) ** .8, -np.abs(w) ** 1.4); h = h + .007 * w; c = c * (1 + .06 * w)[:, :, None]
        if name == "sand": c = chips(None, [hexc("f2e8d4"), hexc("a98d68"), hexc("cbb08a"), hexc("8d7a63")], 500, 1.5, 5, 3) if False else c
        save(name, c, h, dict(sand=2.6, ripple=3.2, sandwet=3.0)[name], .9 + .05 * n2)
    elif name in ("lawn", "wild"):
        im = (one("33431c") if name == "lawn" else one("9c8a62")) * (1 + .2 * n2)[:, :, None]; h = np.zeros((S, S), np.float32); pal = [hexc(k) for k in (("5c7a2c", "6d8c36", "4d6a24", "7d9a45", "8fa352", "57742a") if name == "lawn" else ("8c9148", "a89f5e", "6f7d3a", "b5a468", "c2b077", "5f7034"))]
        for i in range(52000 if name == "lawn" else 26000):
            p = r.random(2) * S; a = r.random() * 6.28; L = r.uniform(14, 34) * (1 if name == "lawn" else 2.2); q = p + np.array([math.cos(a), math.sin(a)]) * L; c = pal[r.integers(6)] * r.uniform(.6, 1.2) * (.55 + .6 * i / 52000); z = i / 52000
            for ox in (0, S) if min(p[0], q[0]) < 0 else (0, -S) if max(p[0], q[0]) > S else (0,):
                for oy in (0, S) if min(p[1], q[1]) < 0 else (0, -S) if max(p[1], q[1]) > S else (0,): A, B = (int(p[0] + ox), int(p[1] + oy)), (int(q[0] + ox), int(q[1] + oy)); cv2.line(im, A, B, [float(v) for v in c], 2, cv2.LINE_AA); cv2.line(h, A, B, z, 2, cv2.LINE_AA)
        save(name, np.clip(im, 0, 1), .012 * blur(h, .8), 2.4 if name == "lawn" else 3.0, .75 + .1 * n2)
    elif name in ("soil", "gravel"):
        so = name == "soil"; P = r.random((2600 if so else 5200, 2)).astype(np.float32); from scipy.spatial import cKDTree; t = cKDTree(np.concatenate([P + o for o in np.array([(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)])])); q = np.stack([U[::2, ::2].ravel(), V[::2, ::2].ravel()], 1); d, i = t.query(q, 2); i = i[:, 0] % len(P); e = ((d[:, 1] - d[:, 0]) * math.sqrt(len(P))).reshape(S // 2, S // 2).astype(np.float32); i = i.reshape(S // 2, S // 2); g = r.random(len(P)).astype(np.float32); pal = np.stack([hexc(k) for k in (("4a3324", "5a3f2c", "3b281c", "6b4c35") if so else ("cfc4ae", "b9ae98", "ddd3bf", "a49a87"))]); c = pal[(g[i] * 3.99).astype(int)] * (.75 + .5 * ((g[i] * 7.3) % 1))[:, :, None]; e = cv2.resize(e, (S, S), interpolation=cv2.INTER_CUBIC); c = cv2.resize(c, (S, S), interpolation=cv2.INTER_LINEAR); k = smooth(.02, .45, e); c = c * (.35 + .65 * k)[:, :, None] * (1 + .10 * n3 + .08 * n2)[:, :, None]; save(name, c, .010 * np.sqrt(np.clip(k, 0, 1)) + .001 * n3, 2.0 if so else 1.6, .85 + .08 * n2)
    else: h = .04 * n1 + .015 * n2; save(name, one("b9ae98") * (1 + .14 * n1 + .16 * n2 + .08 * n3)[:, :, None], h, 3.5, .85 + .06 * n2)


JOBS = dict(noises=noises, steps=steps, asphalt=asphalt, coral=herring, terrazzo=terrazzo, pool=pool, luna=luna, iron=iron, deck=deck,
            slab=lambda: slabs("slab", "concrete_slab", 2, 2, 3.0, "f2ece4", joint=.008, depth=.005, var=.06, turn=True, rnd=.006, detail=.0006, crack=2, gum=26, contrast=1.1, jcol="857d70"),
            plaza=lambda: slabs("plaza", "concrete_smooth", 4, 6, 3.6, "ffeccd", joint=.006, depth=.003, shift=.5, var=.09, turn=True, rnd=.004, detail=.0003, gum=16, contrast=1.7, hue=.03, jcol="857a6a"),
            yard=lambda: slabs("yard", "concrete_wall" if False else "concrete_slab", 1, 1, 4.0, "d9d5cf", joint=.014, depth=.008, var=0, rnd=.006, detail=.0009, crack=5, gum=20, contrast=1.3, sat=.45, jcol="3f3c38"),
            kerb=lambda: slabs("kerb", "concrete_smooth", 3, 1, 3.0, "ece6da", joint=.010, depth=.005, var=.07, turn=True, rnd=.006, detail=.0009, contrast=1.9, jcol="4c4842"),
            quay=lambda: slabs("quay", "concrete_wall", 2, 2, 5.0, "d8d2c6", joint=.03, depth=.012, var=.08, shift=.5, rnd=.014, detail=.002, contrast=1.4, jcol="47423a"),
            lawn=lambda: plain("lawn", "grass_lawn", 2.4, "ffffff", .010, 1.2, .7, .92, mean="566b30"), wild=wild, soil=lambda: plain("soil", "soil", 2.0, "ffffff", .012, 1.8, .6, .9), gravel=lambda: plain("gravel", "gravel", 1.6, "ffffff", .008, 1.6, .7, .85),
            sand=lambda: plain("sand", "sand_dry", 2.6, "ffffff", .004, 2.4, .7, .92, mean="dcc8a4"), ripple=lambda: plain("ripple", "sand_ripple", 3.2, "ffffff", .012, 4.0, .7, .92, mean="dccaa8", turn=True), sandwet=lambda: plain("sandwet", "sand_wet", 3.0, "ffffff", .002, 2.5, .6, .5, mean="8f7d5e"), rock=lambda: plain("rock", "rock_coral", 3.5, "ffffff", .035, 3.0, .5, .85, mean="b5aa95"))
if __name__ == "__main__":
    for k, f in JOBS.items():
        if want and k not in want: continue
        try: f()
        except FileNotFoundError as e:
            print("waiting for", e, "->", k)
            if not os.path.exists(OUT + k + "_C.png"): own(k)
