"""Texture sets from the generated colour pictures.   . Tools/env.sh; $PY Tools/art/tech/pbr.py [names] [--all] [--sheet]

SourceArt/ComfyUI/textures/<tex>.png (1536 px, tileable) -> SourceArt/Textures/<tex>_D.png  RGB colour without light gradients, A = height 0..1 (1 = high)
                                                           _N.png  DirectX normal    _ORM.png  R occlusion, G roughness 0..1 INSIDE the range that the material row gives, B bare mask (metal, chipped paint)
2048 px, seamless. SETS holds the physical character of every texture. New textures without a row get "default". Only new or changed ones are made unless --all.
_sheets/<tex>.png: every set lit by a low sun, as a plane (2 x 2 tiles) and on a sphere, to judge it. sets.json: values the Unreal materials read."""
import json, os, sys, time
import numpy as np, cv2
from scipy import fft as sf, ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/")
SRC, OUT, S = ROOT + "/SourceArt/ComfyUI/textures", ROOT + "/SourceArt/Textures", 2048

# mean: brightness of the finished colour map (linear); None = keep. Tinted textures (stucco, paint, canvas) are made nearly white, so that the tint of the row is the final colour
# sat: saturation, con: contrast, flat: how much of the light gradient goes (0..1), flat_px: its size
# bands: weight of the brightness detail in the height, sizes 1 2 4 8 16 32 px; slope: how rough the relief is (rms slope); joint: dict(kind dark|light|edge, w: px, depth, amount, axis: only straight lines)
# rough: weights of height (h: joints and pits rougher), brightness (l: + bright is rougher), noise (n); bare: function for the bare mask
# material values for Unreal: tile (metres per repeat, overrides the row where the picture asks for it), por (porosity: how dark it gets when wet), pud (puddles), macro (large variation), detail
DEF = dict(mean=None, sat=1.0, con=.85, flat=.85, flat_px=260, bands=(.5, .8, 1, .8, .5, .25), slope=.20, joint=None, rough=dict(h=-.5, l=0, n=.35), ao=1.0, bare=None, tile=None, por=.6, pud=.5, macro=.5)
# bare masks (ORM blue): im = linear colour, H = height, j = joint. Metal sheets: 1 where the metal is clean; painted things: 1 where the paint is gone
sat = lambda im: 1 - im.min(-1) / (im.max(-1) + 1e-4)
clean_metal = lambda im, H, j: 1 - smooth(.22, .45, G(sat(im), 1.5))
rusty = lambda im, H, j: (1 - smooth(.35, .6, G(sat(im), 2))) * .8
chips = lambda im, H, j: smooth(.50, .36, G(lum(im), .8) / np.median(lum(im)[::4, ::4]))
wood_chips = lambda im, H, j: smooth(.16, .34, G(sat(im), 1.5)) * smooth(.10, .25, G(lum(im), 2) / np.median(lum(im)[::4, ::4]))
SETS = dict(
    asphalt_new=dict(mean=.055, con=.8, slope=.42, bands=(.4, .9, 1, .5, .2, .1), rough=dict(h=.5, l=.2, n=.3), por=.45, pud=.8, macro=.7),
    asphalt_worn=dict(mean=.135, con=.85, slope=.36, bands=(.4, .9, 1, .7, .4, .2), rough=dict(h=-.2, l=.8, n=.3), por=.55, pud=.9, macro=.8, flat_px=160, clean=(6, 70, .16)),
    concrete_slab=dict(mean=.40, sat=.8, con=.75, slope=.18, bands=(.6, 1, .8, .4, .2, .1), por=.65, pud=.8, macro=.7),
    concrete_wall=dict(mean=.36, slope=.17, bands=(.4, .8, 1, 1, .7, .3), rough=dict(h=-.6, l=.4, n=.3), por=.6, macro=.6),
    concrete_smooth=dict(mean=.44, slope=.07, bands=(.6, 1, .8, .3, .1, 0), rough=dict(h=-.3, l=.7, n=.4), por=.5, macro=.5),
    paving_coral=dict(sat=.62, con=.95, slope=.24, mean=.40, bands=(.3, .8, 1, .8, .3, .1), tile=4.8, por=.7, pud=.7, macro=.7),
    paving_deco=dict(mean=.56, sat=.9, con=.8, slope=.05, bands=(.3, .5, .5, .2, 0, 0), rough=dict(h=-.3, l=-.2, n=.6), joint=dict(kind="dark", w=5, depth=7, axis=40), por=.3, pud=.7, macro=.4),
    tiles_luna=dict(tile=1.2, sat=.85, con=.85, slope=.05, bands=(.3, .5, .4, 0, 0, 0), rough=dict(h=-.3, l=.1, n=.7), joint=dict(kind="dark", w=4, depth=6, axis=50), por=.45, pud=.5, macro=.4),
    stucco_fine=dict(mean=.84, sat=.25, con=.7, slope=.14, bands=(.5, 1, 1, .6, .3, .15), rough=dict(h=-.5, l=.3, n=.4), por=.6, pud=.2, macro=.55),
    stucco_worn=dict(mean=.80, sat=.6, con=1.0, slope=.16, bands=(.5, 1, 1, .7, .4, .2), rough=dict(h=-.4, l=.6, n=.3), por=.65, pud=.2, macro=.8),
    brick_red=dict(tile=4.1, sat=.72, mean=.19, slope=.32, con=.9, bands=(.5, .9, 1, .5, .2, 0), joint=dict(kind="light", w=10, depth=4.5, axis=20, round=3), rough=dict(h=-.3, l=0, n=.4), por=.75, pud=.2, macro=.6),
    brick_white=dict(tile=5.0, mean=.62, sat=.8, slope=.30, bands=(.4, .8, 1, .9, .7, .3), rough=dict(h=-.6, l=-.2, n=.3), por=.5, pud=.2, macro=.6),
    wood_deck=dict(tile=4.6, sat=.75, mean=.26, slope=.30, bands=(.5, .9, 1, .9, .7, .3), por=.85, pud=.3, macro=.7),
    wood_painted=dict(bare=wood_chips, untint=True, tile=5.4, mean=.80, sat=.5, slope=.20, bands=(.4, .7, .9, 1, .8, .4), rough=dict(h=-.6, l=-.4, n=.3), por=.35, pud=.1, macro=.5),
    wood_teak=dict(tile=2.4, sat=.82, slope=.15, con=.9, bands=(.4, .8, .8, .8, .8, .4), rough=dict(h=-.6, l=0, n=.4), por=.4, pud=.2, macro=.4),
    metal_corrugated=dict(bare=clean_metal, tile=2.7, mean=.52, sat=.7, slope=.05, bands=(.3, .4, .3, 0, 0, 0), wave=1, por=0, pud=0, macro=.5, rough=dict(h=0, l=-.6, n=.6)),
    metal_brushed=dict(bare=lambda im, H, j: np.ones_like(H), mean=.58, sat=.3, con=.5, slope=.05, bands=(1, .8, .4, 0, 0, 0), rough=dict(h=-.3, l=-.4, n=.5), ao=.2, por=0, pud=.3, macro=.3),
    metal_painted=dict(bare=chips, untint=True, mean=.78, sat=.3, con=.75, slope=.035, bands=(.6, .8, .8, .5, .2, 0), rough=dict(h=-.4, l=-.6, n=.6), por=.1, pud=.3, macro=.5),
    metal_rust=dict(bare=rusty, slope=.28, sat=.85, bands=(.5, .8, 1, .9, .6, .3), rough=dict(h=-.2, l=0, n=.4), por=.4, pud=.2, macro=.5),
    roof_terracotta=dict(tile=11, sat=.72, slope=.42, bands=(.2, .4, .6, .8, 1, 1), por=.75, pud=0, macro=.6),
    roof_gravel=dict(mean=.38, slope=.50, bands=(.2, .5, .9, 1, .8, .2), por=.7, pud=.8, macro=.7),
    roof_shingle=dict(tile=8, slope=.32, bands=(.5, .8, .8, .7, .7, .4), por=.6, pud=0, macro=.7),
    sand_dry=dict(mean=.46, sat=.8, con=.8, slope=.22, bands=(.4, .7, .8, .8, .9, .9), por=1, pud=.1, macro=.8), sand_ripple=dict(mean=.46, sat=.8, con=.7, slope=.24, bands=(.2, .4, .6, .8, 1, 1), por=1, pud=.1, macro=.6),
    sand_wet=dict(mean=.20, sat=.8, slope=.10, bands=(.4, .7, .8, .6, .6, .6), rough=dict(h=.5, l=.3, n=.3), por=.6, pud=.6, macro=.6),
    grass_lawn=dict(tile=1.6, mean=.12, sat=.78, slope=.50, bands=(.6, 1, 1, .8, .4, .1), por=.6, pud=.3, macro=.9), grass_wild=dict(mean=.17, sat=.8, slope=.48, bands=(.6, 1, 1, .8, .4, .2), por=.7, pud=.3, macro=.9),
    soil=dict(mean=.07, sat=.7, slope=.45, bands=(.4, .8, 1, .9, .6, .2), por=.8, pud=.6, macro=.6), gravel=dict(mean=.36, slope=.50, bands=(.2, .5, .9, 1, .8, .2), por=.7, pud=.6, macro=.6), hedge=dict(mean=.09, slope=.55, sat=.85, bands=(.4, .7, 1, 1, .7, .3), por=.4, pud=0, macro=.6),
    rock_coral=dict(mean=.38, slope=.42, bands=(.3, .6, .8, 1, 1, .7), por=.8, pud=.5, macro=.6),
    marble_white=dict(mean=.70, con=.9, slope=.004, bands=(.5, .5, .2, 0, 0, 0), rough=dict(h=0, l=-.2, n=.8), ao=0, por=.05, pud=.5, macro=.2),
    terrazzo_pink=dict(sat=.9, slope=.012, bands=(.5, .5, .2, 0, 0, 0), rough=dict(h=0, l=-.3, n=.7), ao=0, por=.1, pud=.6, macro=.2),
    tile_white=dict(mean=.72, sat=.7, slope=.03, bands=(.1, .1, .1, .1, .1, 0), joint=dict(kind="dark", w=6, depth=9, axis=40, round=3), rough=dict(h=0, l=0, n=.5), por=.05, pud=.3, macro=.2),
    tile_checker=dict(slope=.03, sat=.3, bands=(.2, .3, .2, 0, 0, 0), flat=0, rough=dict(h=0, l=.1, n=.8), ao=.5, por=.05, pud=.4, macro=.2, joint=dict(kind="edge", w=5, depth=6)),
    carpet_club=dict(mean=.032, sat=.8, slope=.25, bands=(1, 1, .5, .1, 0, 0), rough=dict(h=0, l=0, n=.5), por=1, pud=0, macro=.3), plaster_wall=dict(mean=.84, sat=.3, con=.6, slope=.05, bands=(.5, .8, 1, .8, .4, .1), por=.4, pud=0, macro=.4),
    floor_epoxy=dict(slope=.02, sat=.7, bands=(.6, .6, .4, .1, 0, 0), flat=.5, rough=dict(h=0, l=.7, n=.5), ao=.3, por=.1, pud=.5, macro=.4),
    bark_palm=dict(slope=.28, bands=(.4, .7, 1, 1, .8, .4), por=.7, pud=0), bark_coconut=dict(slope=.40, bands=(.3, .6, .9, 1, 1, .6), por=.7, pud=0),
    pool_tiles=dict(sat=.85, slope=.05, bands=(.1, .1, .1, 0, 0, 0), joint=dict(kind="light", w=7, depth=9, axis=16, round=3), rough=dict(h=0, l=0, n=.4), por=.05, pud=.2, macro=.2, tile=2.6),
    fabric_canvas=dict(mean=.82, sat=.3, con=.7, slope=.20, bands=(.8, 1, .8, .3, .1, 0), por=.9, pud=0, macro=.3), leather_grain=dict(mean=.78, sat=.1, con=.7, slope=.13, bands=(.4, .8, 1, .6, .2, 0), rough=dict(h=-.6, l=0, n=.4), por=.2, pud=0, macro=.3),
)
# pictures that a team made itself (not in jobs/textures.json): atlases and finished maps, used as they are
AS_IS = dict(mean=None, sat=1, con=1, flat=0, bands=(.5, .8, .8, .5, .2, 0), slope=.03, ao=.3, por=.4, pud=.2, macro=.3)
TEAM = dict(leaf_bark_coco=dict(slope=.40), leaf_bark_ficus=dict(slope=.25), leaf_bark_royal=dict(slope=.18), leaf_bark_tree=dict(slope=.40), leaf_fibre=dict(slope=.45), leaf_shaft=dict(slope=.10), leaf_palm=dict(slope=.18), leaf_broad=dict(slope=.18), leaf_blade=dict(slope=.12), leaf_petal=dict(slope=.05))
DRAWN = {"tile_checker"}                                                                 # the model cannot do these patterns: the drawn version of proc_tex.py stays
HEIGHT = None                                                                             # proc_tex.py hands over the exact height of its drawn stand-ins
AI = {j["id"] for j in json.load(open(ROOT + "/Tools/art/jobs/textures.json", encoding="utf-8"))["jobs"]}


def G(a, s):
    """Wrapped gaussian blur by FFT."""
    if not hasattr(s, "__len__") and s <= 0: return a
    if a.ndim == 3: return np.stack([G(a[..., i], s) for i in range(a.shape[2])], -1)
    n, m = a.shape; fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(m)[None]; sy, sx = s if hasattr(s, "__len__") else (s, s)
    return sf.irfft2(sf.rfft2(a.astype(np.float32), workers=-1) * np.exp(-2 * np.pi**2 * ((fy * sy)**2 + (fx * sx)**2)).astype(np.float32), s=a.shape, workers=-1)


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4).astype(np.float32)
enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-8)**(1 / 2.4) - .055).astype(np.float32)
lum = lambda c: c @ np.array([.2126, .7152, .0722], np.float32)
unit = lambda a, lo=1, hi=99: np.clip((a - np.percentile(a[::4, ::4], lo)) / max(1e-6, np.percentile(a[::4, ::4], hi) - np.percentile(a[::4, ::4], lo)), 0, 1)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noise(beta=2.0, lo=2, hi=400, seed=0, shape=(S, S)):
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(S)[:, None] * S, np.fft.rfftfreq(S)[None] * S; k = np.sqrt(fx * fx + fy * fy); a = np.where((k >= lo) & (k <= hi), np.maximum(k, 1e-6)**(-beta / 2), 0)
    x = sf.irfft2(sf.rfft2(r.standard_normal((S, S)).astype(np.float32), workers=-1) * a, s=(S, S), workers=-1); return np.tile(((x - x.mean()) / x.std()).astype(np.float32), (2, 2))[:shape[0], :shape[1]]


def seam(im):
    """How much larger the step over the tile border is than a normal step between neighbours (1 = seamless)."""
    L = lum(im); d = lambda a, b: float(np.abs(a - b).mean()); return max(d(L[0], L[-1]) / d(L[1:], L[:-1]), d(L[:, 0], L[:, -1]) / d(L[:, 1:], L[:, :-1]))


def heal(im, w=96):
    """Hides a visible border: blends a strip around it with a shifted copy, along a noisy line."""
    for ax in (0, 1):
        n = im.shape[ax]; a = np.roll(im, n // 2, ax); b = np.roll(im, n // 2 + n // 3, ax); x = np.abs(np.arange(n) - n / 2); x = x[:, None] if ax == 0 else x[None]
        j = noise(2.2, 3, 120, 5 + ax, im.shape) * 14; m = smooth(w * .75, w * .35, x + j)[..., None]; im = np.roll(a * (1 - m) + b * m, -(n // 2), ax)
    return im


def lines(L, w, sign, axis):
    """Straight joints: thin dark (sign -1) or light (+1) lines that run along the picture axes (or in any direction)."""
    base = G(L, w * 2.2); d = sign * (G(L, w * .35) - base)
    if not axis: return d
    lx, ly = G(d, (w * .3, w * axis)), G(d, (w * axis, w * .3)); return np.maximum(np.maximum(lx, ly), 0)


def rows(L, axis, sign, w):
    """Joints that cross the whole picture: finds the lines in the mean profile. axis 0 = horizontal lines."""
    p = L.mean(1 - axis); p = sign * (nd.gaussian_filter1d(p, w * .3, mode="wrap") - nd.gaussian_filter1d(p, w * 3, mode="wrap")); return p


def edges(L, w):
    """Joints of a checkerboard: the borders between the dark and the light tiles."""
    b = smooth(-.1, .1, G(np.log(np.maximum(L, 1e-3)), 3) - np.log(np.maximum(L, 1e-3)).mean()); g = G(b, w * .6); gy, gx = np.gradient(g); return smooth(.25, .8, unit(np.sqrt(gx**2 + gy**2), 5, 99.7))


def height(L, c):
    x = np.log(np.maximum(L, 1e-4)); h = np.zeros_like(x); prev = x
    for w, s in zip(c["bands"], (1, 2, 4, 8, 16, 32)): g = G(x, s); h += w * (prev - g); prev = g
    return np.tanh(h / (h.std() * 2.6 + 1e-6)) * 2.6 * h.std() / (h.std() + 1e-6)          # soft limit for single bright or black grains, std about 1


def wave(L):
    p = np.log(L.mean(0) + 1e-3); f = np.abs(np.fft.rfft(p - p.mean())); f[:4] = 0; k = int(f.argmax()); return k, float(np.angle(np.fft.rfft(p)[k])), 1.0


def normal(h, slope, rms=None):
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; r = rms or float(np.sqrt((gx**2 + gy**2).mean())) + 1e-9; k = slope / r
    gx, gy = gx * k, gy * k; m = np.sqrt(gx**2 + gy**2) + 1e-6; q = np.tanh(m / 1.6) * 1.6 / m; n = np.stack([-gx * q, -gy * q, np.ones_like(gx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def make(name):
    t0 = time.time(); ai = name in AI; c = {**DEF, **(SETS.get(name, {}) if ai else {**AS_IS, **TEAM.get(name, {})})}; im = cv2.imread(f"{SRC}/{name}.png")[..., ::-1].astype(np.float32) / 255; n = im.shape[0]; notes = []; s0 = seam(im) if ai else 0
    if ai:
        p = 48 * n // 1536; im = np.pad(im, ((p, p), (p, p), (0, 0)), mode="wrap"); k = S / n; q = round(p * k); im = np.clip(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4)[q:q + S, q:q + S], 0, 1)
        im = np.clip(im + .35 * (im - G(im, 1.1)), 0, 1)                                  # gives back the sharpness that the scaling costs
        if s0 > 1.7 and HEIGHT is None and not c["joint"]:                                                                      # only when it helps: a plank gap or a joint on the border is no fault
            h_ = heal(im); s1 = seam(h_)
            if s1 < s0 * .65: im = h_; notes.append(f"border healed ({s0:.2f} -> {s1:.2f})")
    else:
        w2, h2 = (min(4096, 1 << int(np.ceil(np.log2(x)))) for x in (im.shape[1], n)); im = im if (h2, w2) == im.shape[:2] else np.clip(cv2.resize(im, (w2, h2), interpolation=cv2.INTER_CUBIC), 0, 1)
    im = lin(im); L = lum(im); L0 = L
    low = G(L, c["flat_px"]); im = im * ((L.mean() / np.maximum(low, 1e-3))**c["flat"])[..., None]
    if c.get("clean"):                                                                     # big single marks would show the tiling: filled from a shifted copy
        a, b, t = c["clean"]; x = np.log(np.maximum(lum(im), 1e-3)); d = G(x, a) - G(x, b); m = np.clip(G((d < -t).astype(np.float32), 9) * 6, 0, 1); q = min(((float((m * np.roll(m, (dy, dx), (0, 1))).mean()), dy, dx) for dy in range(200, 1900, 170) for dx in range(200, 1900, 170))); im = im * (1 - m[..., None]) + np.roll(im, q[1:], (0, 1)) * m[..., None]; notes.append(f"{m.mean() * 100:.0f} % cleaned")
    L = lum(im); mean = float(L.mean()); joint = None
    # ---- height
    if c["joint"]:
        j = c["joint"]; joint = edges(L, j["w"]) if j["kind"] == "edge" else smooth(j.get("lo", .2), j.get("hi", .6), unit(lines(np.log(np.maximum(L, 1e-3)), j["w"], 1 if j["kind"] == "light" else -1, j.get("axis", 6)), 50, 99.5))
    h = height(L, c) if HEIGHT is None else HEIGHT; hs = h if joint is None else h * (1 - joint) * j.get("top", 1.0) - G(joint, j.get("round", 2.0)) * j["depth"]
    N = normal(hs, c["slope"])
    if c.get("wave") and HEIGHT is None:                                                                      # corrugated sheet: the wave from the brightness profile of the columns
        n_, ph, amp = wave(L); x = np.arange(L.shape[1]) / L.shape[1] * 2 * np.pi * n_ + ph; hw = np.repeat((np.cos(x) * .5 + .5)[None], L.shape[0], 0).astype(np.float32); sl = np.sin(x)[None] * .75; N = N + np.stack([np.repeat(sl, L.shape[0], 0), 0 * L, 0 * L], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); hs = hw * 8 + hs * .3; notes.append(f"{n_} waves")
    H = unit(G(hs, .7), .5, 99.5)
    cav = np.clip(sum(w * np.maximum(0, G(H, s) - H) for w, s in ((1.2, 3), (1.2, 9), (.9, 28))), 0, 1); ao = np.clip(1 - cav * 1.5 * c["ao"], .25, 1)
    # ---- colour: baked-in dark of the pits comes from the occlusion now, contrast down, wanted brightness
    im = im / (1 - .45 * (1 - ao))[..., None]; L = lum(im)[..., None]; mean = float(L.mean()); im = im * ((L + 1e-4) / mean)**(c["con"] - 1); L = lum(im)[..., None]; im = np.maximum(L + (im - L) * c["sat"], 0)
    if c.get("tint"): im = im * np.array(c["tint"], np.float32)
    if c["mean"]: im = im * (c["mean"] / float(lum(im).mean()))
    if im.max() > .92: im = np.where(im > .8, .8 + .14 * np.tanh((im - .8) / .14), im)      # soft shoulder: no surface is whiter than fresh plaster
    # ---- roughness inside its range
    r = c["rough"]; Ln = unit(np.log(lum(im) + 1e-3), 2, 98) - .5; R = .5 + r.get("h", 0) * (H - .5) + r.get("l", 0) * Ln + r.get("n", 0) * .22 * (noise(2.0, 3, 90, 11, L0.shape) * .6 + noise(1.2, 60, 700, 12, L0.shape) * .4)
    if joint is not None: R = R + joint * j.get("rough", .6)
    if c.get("fr"): R = c["fr"](R, im, H)
    R = np.clip(R, 0, 1); B = np.zeros_like(R) if c["bare"] is None else np.clip(c["bare"](im, H, joint), 0, 1)
    os.makedirs(OUT + "/_sheets", exist_ok=True); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    D8 = u8(np.concatenate([enc(im), np.maximum(H, .004)[..., None]], -1)); N8 = u8(N * .5 + .5); O8 = u8(np.stack([ao, R, B], -1))
    cv2.imwrite(f"{OUT}/{name}_D.png", D8[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 4]); cv2.imwrite(f"{OUT}/{name}_N.png", N8[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 4]); cv2.imwrite(f"{OUT}/{name}_ORM.png", O8[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 4])
    sheet(name, D8, N8, O8, c); print(f"PBR {name}: {time.time() - t0:.1f} s, seam {s0:.2f} -> {seam(enc(im)):.2f}, mean {lum(im).mean():.3f}", *notes, flush=True)
    return dict(por=c["por"], pud=c["pud"], macro=c["macro"], tile=c["tile"], bare=bool(c.get("untint")), mask=bool(c["bare"]), mean=round(float(lum(im).mean()), 3), **c.get("ue", {}))


def shade(D, N, O, rng, V, Ln, sun=(3.4, 2.9, 2.2), sky=(.42, .50, .66)):
    """Small GGX renderer: sun + flat sky. N, V, Ln in the same space."""
    h = V + Ln; h /= np.linalg.norm(h, axis=-1, keepdims=True); dot = lambda a, b: np.clip((a * b).sum(-1), 0, 1); nl, nv, nh, vh = dot(N, Ln), dot(N, V) + .02, dot(N, h), dot(V, h)
    r = rng[0] + (rng[1] - rng[0]) * O[..., 1]; a = r * r; d = a**2 / (np.pi * (nh**2 * (a**2 - 1) + 1)**2 + 1e-6); g = 1 / (4 * np.maximum(nl * (nv * (1 - a / 2) + a / 2), .02)) * nl; F = .04 + .96 * (1 - vh)**5
    met = O[..., 2:3]; f0 = .04 * (1 - met) + D * met; spec = (d * g * nl)[..., None] * (f0 + (1 - f0) * ((1 - vh)**5)[..., None]); return (D * (1 - met) / np.pi * nl[..., None] + spec) * np.array(sun) * 1.6 + (D * (1 - met * .5) + .05 * (1 - r)[..., None]) * np.array(sky) * O[..., :1] * (.6 + .4 * N[..., 2:3])


def row_range(name):
    M = json.load(open(ROOT + "/Tools/art/materials.json", encoding="utf-8"))
    for v in M.values():
        if isinstance(v, dict) and v.get("tex") == name: r = v["rough"]; return r if isinstance(r, list) else [r - .05, r + .05]
    return [.6, .9]


def sheet(name, D, N, O, c, z=640):
    D, N, O = (np.asarray(a, np.float32) / 255 for a in (D[..., :3], N, O)); D = lin(D); N = N * 2 - 1; N[..., 1] *= -1; R = row_range(name); Ln = np.array([-.70, .45, .42]); Ln = Ln / np.linalg.norm(Ln); f = lambda a: cv2.resize(np.tile(a, (2, 2, 1)), (z, z), interpolation=cv2.INTER_AREA)
    A = shade(f(D), f(N), f(O), R, np.array([0, -.35, .94]), Ln); B = shade(*(np.tile(a, (2, 2, 1))[:z, :z] for a in (D, N, O)), R, np.array([0, -.35, .94]), Ln)
    y, x = np.mgrid[0:z, 0:z] / (z / 2.0) - 1; x, y = x * 1.04, -y * 1.04; r2 = x * x + y * y; zz = np.sqrt(np.clip(1 - r2, 0, 1)); n = np.stack([x, y, zz], -1); u = (np.arctan2(x, zz) / np.pi * 1.6 * S).astype(int) % S; v = (np.arccos(np.clip(y, -1, 1)) / np.pi * 1.6 * S).astype(int) % S
    t = np.stack([zz, 0 * x, -x], -1); t /= np.linalg.norm(t, axis=-1, keepdims=True) + 1e-6; b = np.cross(n, t); m = N[v % N.shape[0], u % N.shape[1]]; m = t * m[..., :1] + b * m[..., 1:2] + n * m[..., 2:]; m /= np.linalg.norm(m, axis=-1, keepdims=True); C = shade(D[v % D.shape[0], u % D.shape[1]], m, O[v % O.shape[0], u % O.shape[1]], R, np.array([0, 0, 1.0]), np.array([-.55, .55, .63])); C = np.where((r2 < 1)[..., None], C, .10)
    im = np.concatenate([A, B, C], 1); cv2.imwrite(f"{OUT}/_sheets/{name}.jpg", (np.clip(enc(im / (1 + im * .25)), 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if a[0] != "-"]; f = OUT + "/sets.json"; os.makedirs(OUT, exist_ok=True); J = json.load(open(f)) if os.path.exists(f) else {}; me = os.path.getmtime(os.path.abspath(__file__))
    for p in sorted(os.listdir(SRC)):
        n = p[:-4]; o = f"{OUT}/{n}_ORM.png"; src = os.path.getmtime(f"{SRC}/{p}")
        if not p.endswith(".png") or (A and n not in A) or n in DRAWN: continue
        if not A and "--all" not in sys.argv and os.path.exists(o) and os.path.getmtime(o) > src and n in J: continue
        try: J[n] = make(n); json.dump(dict(sorted(J.items())), open(f, "w"), indent=1)
        except Exception as e:
            import traceback; traceback.print_exc(); print("HATA", n, e)
