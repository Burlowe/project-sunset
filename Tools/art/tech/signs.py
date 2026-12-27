"""Draws every sign wanted in Tools/art/signs/*.json -> SourceArt/ComfyUI/signs/<id>.png (RGB = picture, A = how much each part glows at night).
. Tools/env.sh; $PY Tools/art/tech/signs.py [ids] [--all] [--sheet]      new or changed rows only; rows with "drawn": true belong to their team and are left alone.
Lettering: Roboto (Apache 2.0, engine folder), our own stroke alphabets (Tools/art/deco/strokes.py: deco capitals, joined script) as neon tubes or brush strokes. Photos and paintings under it come from
MOSS Image (Tools/art/jobs/signs.json -> signs/_art), always without text; all text is drawn here. Own layouts: functions in LAYOUT; everything else is composed from the words in "style"."""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import glob, hashlib, inspect, json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); sys.path.insert(0, ROOT + "/Tools/art/deco"); import strokes
OUT = ROOT + "/SourceArt/ComfyUI/signs"; ART = OUT + "/_art"; F = UE_ROOT + "/Engine/Content/Slate/Fonts/Roboto-"; SS = 2
hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)); lerp = lambda a, b, t: a + (b - a) * t
FONT = dict(black="Black", bold="Bold", cond="BoldCondensed", medium="Medium", regular="Regular", light="Light", blackit="BlackItalic", boldit="BoldItalic", condit="BoldCondensedItalic")


# letters that the deco team did not need: same way of writing (capital height 1, x-height .46)
UP2 = dict(V=(.60, [[(-.04, .84), (.06, .97), (.16, .86), (.21, .45), (.27, .0), (.40, .36), (.54, .84), (.70, .99)]]), R=(.60, [[(.14, .93), (.11, .5), (.04, .0)], [(-.06, .74), (.08, .95), (.34, .99), (.50, .84), (.42, .62), (.17, .50), (.30, .30), (.42, .07), (.55, .0), (.66, .08)]]),
    D=(.68, [[(.20, .90), (.15, .45), (.08, .03)], [(-.06, .78), (.12, .97), (.42, .96), (.62, .70), (.58, .32), (.36, .06), (.10, .02), (-.02, .10)]]), H=(.66, [[(-.02, .86), (.10, .98), (.13, .55), (.05, .0)], [(.58, .98), (.52, .5), (.50, .10), (.58, .0), (.68, .08)], [(.02, .44), (.28, .52), (.54, .50)]]),
    M=(.76, [[(-.04, .04), (.06, .16), (.15, .97), (.30, .24), (.36, .22), (.58, .97), (.57, .30), (.63, .02), (.76, .08)]]), B=(.60, [[(.14, .93), (.11, .5), (.05, .02)], [(-.06, .76), (.08, .95), (.36, .98), (.47, .80), (.34, .56), (.18, .52), (.42, .48), (.54, .28), (.40, .05), (.12, .0), (-.02, .10)]]),
    N=(.66, [[(-.04, .04), (.06, .16), (.13, .97), (.28, .5), (.48, .02), (.55, .5), (.64, .98)]]), T=(.44, [[(-.04, .84), (.10, .96), (.36, .92), (.58, .99)], [(.32, .92), (.28, .4), (.18, .02), (.02, .06)]]), A=(.62, [[(-.06, .04), (.10, .06), (.32, .60), (.46, .98), (.46, .4), (.52, .02), (.64, .08)], [(.12, .36), (.34, .42), (.54, .38)]]))
for k, v in UP2.items(): strokes.UP.setdefault(k, v)
LOW2 = dict(y=(.48, [(.06, .44), (.08, .12), (.20, .02), (.34, .20), (.39, .45), (.34, -.10), (.22, -.34), (.10, -.28), (.20, -.10), (.46, .04)]), h=(.46, [(.05, .30), (.20, .82), (.17, 1.0), (.10, .85), (.08, .0), (.10, .20), (.26, .45), (.34, .32), (.34, .10), (.44, .01)]), v=(.46, [(.04, .40), (.10, .44), (.18, .02), (.34, .38), (.40, .42), (.50, .36)]),
    g=(.50, [(.36, .38), (.22, .46), (.06, .32), (.06, .12), (.18, .0), (.32, .14), (.39, .44), (.36, -.10), (.24, -.34), (.10, -.28), (.20, -.10), (.48, .04)]), j=(.26, [(.08, .20), (.14, .45), (.12, -.10), (.0, -.34), (-.10, -.26), (.02, -.10), (.22, .04)]), k=(.44, [(.05, .30), (.20, .82), (.17, 1.0), (.10, .85), (.08, .0), (.10, .20), (.28, .44), (.30, .30), (.14, .22), (.26, .08), (.42, .01)]),
    w=(.62, [(.04, .42), (.08, .10), (.18, .02), (.28, .20), (.30, .42), (.32, .10), (.42, .02), (.54, .30), (.56, .42), (.66, .38)]), q=(.50, [(.36, .38), (.22, .46), (.06, .32), (.06, .12), (.18, .0), (.32, .14), (.39, .44), (.36, -.10), (.34, -.34), (.42, -.10), (.50, .04)]), x=(.44, [(.04, .40), (.14, .44), (.22, .10), (.34, .0), (.44, .04)]))
for k, v in LOW2.items(): strokes.LOW.setdefault(k, v)
_script = strokes.script


def script(t, h, slant=.22):
    """strokes.script with the accents of Spanish names."""
    B = dict(zip("áíóúñ", "aioun"))
    for c in t:                                                                                             # a letter nobody drew yet: the upright deco capital or digit
        if c != " " and c != "é" and B.get(c, c) not in strokes.UP and B.get(c, c) not in strokes.LOW: w0, st = strokes.CAPS.get(c.upper(), strokes.CAPS["-"]); strokes.UP[c] = (w0 + .12, [[(x + .06, z) for x, z in l] for l in st])
    L, w = _script("".join(B.get(c, c) for c in t), h, slant); x = 0
    for c in t:                                                                                             # accent over its letter: the same way of counting as in strokes.script
        if c in strokes.UP: x += strokes.UP[c][0] + .04; continue
        if c == " ": x += .3; continue
        a = strokes.LOW[B.get(c, "e" if c == "é" else c)][0]
        if c in B:
            q = [(x + .16, .60), (x + .30, .78)] if c != "ñ" else [(x + .06, .60), (x + .16, .67), (x + .26, .61), (x + .36, .68)]
            if c == "í": L = [l for l in L if not (len(l) == 2 and abs(l[0][1] - .62 * h) < 1e-6 and abs(l[0][0] - (x + .16 + .62 * slant) * h) < .12 * h)]
            L.append([((p + r * slant) * h, r * h) for p, r in q])
        x += a
    return L, w


strokes.script = script


def round_(l, n=4):
    """Finer curves: points with a small turn get a smooth line through them, corners stay corners."""
    if len(l) < 4: return l
    t = lambda i: 0 if i in (0, len(l) - 1) else abs((math.degrees(math.atan2(l[i + 1][1] - l[i][1], l[i + 1][0] - l[i][0]) - math.atan2(l[i][1] - l[i - 1][1], l[i][0] - l[i - 1][0])) + 180) % 360 - 180); out = []
    for i in range(len(l) - 1):
        p1, p2 = l[i], l[i + 1]; c0, c1 = 1 < t(i) < 30, 1 < t(i + 1) < 30; p0 = l[i - 1] if c0 else tuple(2 * a - b for a, b in zip(p1, p2)); p3 = l[i + 2] if c1 else tuple(2 * b - a for a, b in zip(p1, p2)); out.append(p1)
        if c0 or c1: out += [tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * u**3) for j in (0, 1)) for u in np.arange(1, n) / n]
    return out + [l[-1]]


class Sign:
    """Canvas in metres, origin top left. rgb and glow are float pictures."""
    def __init__(s, w, h, bg="ffffff", glow=.9, px=None):
        s.w, s.h = w, h; s.k = (px or min(2048 / max(w, h), 1100)) * SS; s.W, s.H = round(w * s.k), round(h * s.k); s.rgb = np.ones((s.H, s.W, 3), np.float32) * np.array(hexc(bg), np.float32) / 255; s.a = np.full((s.H, s.W), glow, np.float32)
    def mask(s, f): im = Image.new("L", (s.W, s.H), 0); f(ImageDraw.Draw(im)); return np.asarray(im, np.float32) / 255
    def put(s, m, c, glow=None): m = m[..., None]; s.rgb = s.rgb * (1 - m) + m * (np.array(hexc(c), np.float32) / 255 if isinstance(c, str) else c); s.a = s.a if glow is None else s.a * (1 - m[..., 0]) + m[..., 0] * glow
    def P(s, pts): return [(x * s.k, y * s.k) for x, y in pts]
    def rect(s, x0, y0, x1, y1, c, r=0, glow=None, line=0):
        k = s.k; s.put(s.mask(lambda d: d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], r * k, fill=None if line else 255, outline=255 if line else None, width=max(1, round(line * k)) if line else 0)), c, glow)
    def poly(s, pts, c, glow=None): s.put(s.mask(lambda d: d.polygon(s.P(pts), fill=255)), c, glow)
    def ell(s, x, y, rx, ry, c, glow=None, line=0): k = s.k; s.put(s.mask(lambda d: d.ellipse([(x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k], fill=None if line else 255, outline=255 if line else None, width=max(1, round(line * k)) if line else 0)), c, glow)
    def font(s, f, h): return ImageFont.truetype(F + FONT[f] + ".ttf", max(4, round(h * s.k / .711)))        # h = height of the capitals in metres
    def width(s, t, f, h, tr=0): q = s.font(f, h); return (sum(q.getlength(c) for c in t) if tr else q.getlength(t)) / s.k + tr * h * max(0, len(t) - 1)
    def text(s, t, x, y, h, c, f="bold", an="m", tr=0, maxw=None, glow=None, shadow=None, stretch=1.0, rot=0, mask=False):
        """y: baseline. an: l m r. tr: tracking in cap heights. maxw: shrinks to fit."""
        w = s.width(t, f, h, tr)
        if maxw and w > maxw: h *= maxw / w; w = maxw
        q = s.font(f, h); x0 = (x - dict(l=0, m=w / 2, r=w)[an]) * s.k; im = Image.new("L", (s.W, s.H), 0); d = ImageDraw.Draw(im)
        if tr:
            for ch in t: d.text((x0, y * s.k), ch, 255, q, "ls"); x0 += q.getlength(ch) + tr * h * s.k
        else: d.text((x0, y * s.k), t, 255, q, "ls")
        if rot: im = im.rotate(rot, Image.BICUBIC, center=(x * s.k, (y - h / 2) * s.k))
        m = np.asarray(im, np.float32) / 255
        if mask: return m, h
        if shadow: s.put(np.roll(m, (round(shadow[1] * s.k), round(shadow[1] * s.k)), (0, 1)) * shadow[2] if len(shadow) > 2 else np.roll(m, (round(shadow[1] * s.k),) * 2, (0, 1)), shadow[0])
        s.put(m, c, glow); return h
    # ---- our own strokes
    def lines(s, kind, t, x, y, h, an="m", maxw=None, **k):
        """Polylines in metres, y down. kind caps or script; h = capital height."""
        L = strokes.caps(t, h, **k) if kind == "caps" else strokes.script(t, h, **k); L = L[0] if isinstance(L, tuple) else L; X = [p[0] for l in L for p in l]; w = max(X) - min(X); z = min(1, maxw / w) if maxw else 1; o = x - dict(l=0, m=w / 2, r=w)[an] * z - min(X) * z; return [round_([(o + a * z, y - b * z) for a, b in l]) for l in L]
    def tube(s, L, c, r=.018, on=1.0, halo=1.0):
        """Neon: glass tube with a white-hot middle, coloured glow on the panel behind it."""
        k = s.k; m = s.mask(lambda d: [(d.line(s.P(l), fill=255, width=max(2, round(2 * r * k)), joint="curve"), [d.ellipse([p[0] - r * k, p[1] - r * k, p[0] + r * k, p[1] + r * k], fill=255) for p in s.P(l)]) for l in L]); col = np.array(hexc(c), np.float32) / 255; core = cv2.erode(m, np.ones((3, 3)), iterations=max(1, round(r * k * .42))); core = cv2.GaussianBlur(core, (0, 0), max(.8, r * k * .30)); b = lambda q: cv2.GaussianBlur(m, (0, 0), max(.8, r * k * q))
        g = np.clip(b(2.2) * .9 + b(6) * 1.1 + b(16) * 1.0, 0, 1.4)[..., None] * .55 * on * halo; sh = np.roll(b(.8), (round(r * k * 1.6), round(r * k * 1.1)), (0, 1))[..., None] * .5; s.rgb = s.rgb * (1 - sh); s.rgb = 1 - (1 - s.rgb) * (1 - np.clip(g * col, 0, 1)); s.a = np.maximum(s.a, np.clip(g[..., 0] * .8, 0, .7)); t = lerp(col[None, None], np.ones(3, np.float32)[None, None], (core * .78)[..., None]); s.rgb = s.rgb * (1 - m[..., None]) + t * m[..., None]; s.a = np.maximum(s.a, m)
    def brush(s, L, c, r=.03, slant=35, flat=.45, glow=None, shadow=None):
        """The same lines painted with a flat brush: thick and thin like sign painters' script."""
        k = s.k; R = r * k; a = math.radians(slant); E = [(R * math.cos(t) * math.cos(a) - R * flat * math.sin(t) * math.sin(a), -(R * math.cos(t) * math.sin(a) + R * flat * math.sin(t) * math.cos(a))) for t in np.linspace(0, 2 * math.pi, 14)[:-1]]
        def f(d):
            for l in L:
                q = s.P(l)
                for p0, p1 in zip(q, q[1:]):
                    n = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / max(1, R * .16)))
                    for i in range(n + 1): x, y = lerp(p0[0], p1[0], i / n), lerp(p0[1], p1[1], i / n); d.polygon([(x + u, y + v) for u, v in E], fill=255)
        m = s.mask(f)
        if shadow: s.put(np.roll(m, (round(shadow[1] * k),) * 2, (0, 1)), shadow[0])
        s.put(m, c, glow)
    def stroke(s, L, c, r=.01, glow=None): k = s.k; s.put(s.mask(lambda d: [(d.line(s.P(l), fill=255, width=max(1, round(2 * r * k)), joint="curve"), [d.ellipse([p[0] - r * k, p[1] - r * k, p[0] + r * k, p[1] + r * k], fill=255) for p in s.P(l)]) for l in L]), c, glow)
    def art(s, name, x, y, h, cols, r=.012, neon=False):
        """Line drawing of the deco team, y = foot."""
        A = strokes.art(name, h); X = [p[0] for _, l in A for p in l] if isinstance(A[0], tuple) and isinstance(A[0][0], str) else [p[0] for l in A for p in l]; mid = (max(X) + min(X)) / 2
        for q in A: n, l = (q[0], q[1]) if isinstance(q[0], str) else ("a", q); l = [[(x + a - mid, y - b) for a, b in l]]; c = cols.get(n, list(cols.values())[0]) if isinstance(cols, dict) else cols; s.tube(l, c, r) if neon else s.stroke(l, c, r)
    # ---- backgrounds
    def picture(s, name, x0=0, y0=0, x1=None, y1=None, fx=.5, fy=.5, zoom=1.0, dark=0):
        im = Image.open(f"{ART}/{name}.png").convert("RGB"); X0, Y0, X1, Y1 = [round(v * s.k) for v in (x0, y0, s.w if x1 is None else x1, s.h if y1 is None else y1)]; w, h = X1 - X0, Y1 - Y0; z = max(w / im.width, h / im.height) * zoom; im = im.resize((math.ceil(im.width * z), math.ceil(im.height * z)), Image.LANCZOS); a, b = round((im.width - w) * fx), round((im.height - h) * fy); s.rgb[Y0:Y1, X0:X1] = (np.asarray(im, np.float32) / 255)[b:b + h, a:a + w] * (1 - dark)
    def shade(s, f, c="000000"):
        """f(x, y in 0..1) -> strength of a colour laid over the picture."""
        y, x = np.mgrid[0:s.H, 0:s.W].astype(np.float32); s.put(np.clip(f(x / s.W, y / s.H), 0, 1), c)
    def lightbox(s, edge="c9ccd0", rim=.018):
        """Acrylic front: tubes behind it, brighter bands, darker at the rim, thin metal edge."""
        y, x = np.mgrid[0:s.H, 0:s.W].astype(np.float32); n = max(1, round(min(s.w, s.h) / .35)); v = (y / s.H if s.w >= s.h else x / s.W); band = .93 + .07 * np.cos((v * n - .5) * 2 * np.pi); d = np.minimum(np.minimum(x, s.W - x), np.minimum(y, s.H - y)) / s.k; fall = 1 - .22 * np.exp(-d / .06); s.a = s.a * band * fall; s.rect(0, 0, s.w, s.h, edge, line=rim, glow=.02)
    def worn(s, k=1.0, seed=1):
        """Sun, dirt and small chips on painted boards."""
        r = np.random.default_rng(seed); n = lambda z: cv2.resize(r.standard_normal((max(2, s.H // z), max(2, s.W // z))).astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_CUBIC); f = n(220) * .5 + n(60) * .3 + n(14) * .2; s.rgb = s.rgb * (1 - .06 * k * np.clip(f, -1, 1.5))[..., None]; c = np.clip((n(5) * .6 + n(26) * .7 - 2.35 + .25 * (1 - k)) * 3, 0, 1) * k; s.put(cv2.GaussianBlur(c, (0, 0), 1), "8c7f6e")
    def save(s, id):
        w, h = (1 << max(6, min(11, round(math.log2(v / SS)))) for v in (s.W, s.H)); w, h = (max(w, 256), max(h, 256)); im = cv2.resize(np.concatenate([s.rgb, s.a[..., None]], -1), (w, h), interpolation=cv2.INTER_AREA); r = np.random.default_rng(3); im[..., :3] += r.standard_normal((h, w, 1)).astype(np.float32) * .006; a = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8); a[..., 3] = np.maximum(a[..., 3], 3); Image.fromarray(a).save(f"{OUT}/{id}.png"); return w, h


# ============================================================ own layouts. d = the row: text, sub, w, h
def laundry(d):
    s = Sign(d["w"], d["h"], "f6f8f8", .95); n, y = "1d3a66", "f3b72f"; s.rect(0, .655, s.w, s.h, n, glow=.5); s.ell(.42, .335, .235, .235, y); s.ell(.52, .28, .20, .20, "f6f8f8")
    for x, yy, r in ((.82, .43, .085), (.98, .22, .055), (1.05, .42, .035)): s.ell(x, yy, r, r, "8cc7e6", line=.014); s.ell(x - r * .3, yy - r * .35, r * .2, r * .2, "8cc7e6")
    s.text(d["text"], 1.32, .50, .30, n, "black", "l", .06, 3.68); s.text(d["sub"].replace("  ", "   "), s.w / 2, .757, .072, "ffffff", "bold", tr=.28); s.lightbox(); return s
def bakery(d):
    s = Sign(d["w"], d["h"], "f7ead0", .95); b, o = "7e3a1c", "e59a2f"
    for i in range(9): a = math.radians(180 * i / 8); s.stroke([[(.52 + .30 * math.cos(a), .50 - .30 * math.sin(a)), (.52 + (.40 if i % 2 else .44) * math.cos(a), .50 - (.40 if i % 2 else .44) * math.sin(a))]], o, .013)
    s.put(s.mask(lambda q: q.pieslice([(.52 - .25) * s.k, .25 * s.k, (.52 + .25) * s.k, .75 * s.k], 180, 360, fill=255)), o); s.rect(.20, .50, .84, .68, b, .09)
    for i in range(4): s.stroke([[(.31 + i * .13, .63), (.37 + i * .13, .545)]], "f7ead0", .010)
    s.brush(s.lines("script", d["text"], 2.18, .565, .44, maxw=2.2), b, .036); s.text("PANADERÍA", 3.88, .37, .085, b, "bold", tr=.16); s.stroke([[(3.5, .435), (4.26, .435)]], o, .006); s.text("CAFÉ", 3.88, .58, .085, b, "bold", tr=.3); s.lightbox("8a6a4a"); return s
def barber(d):
    s = Sign(d["w"], d["h"], "14233f", .30); c, r = "efe3c6", "b9332f"; s.rect(.045, .045, s.w - .045, s.h - .045, c, .03, line=.012); s.rect(.075, .075, s.w - .075, s.h - .075, r, .02, line=.010)
    for q in (-1, 1): a = math.radians(52); x, y = .52, .33; s.stroke([[(x - .02 * q, y), (x + q * .20, y - .20)]], c, .016); s.stroke([[(x, y), (x - q * .13, y + .15)]], c, .011); s.ell(x - q * .165, y + .205, .062, .072, c, line=.018)
    s.ell(.52, .33, .017, .017, "14233f"); s.text(d["text"], 2.55, .46, .29, c, "cond", tr=.10, maxw=3.25, shadow=(r, .014)); s.text(d["sub"].replace("  ", "  ·  "), 2.55, .625, .075, c, "medium", tr=.20, maxw=3.2); s.worn(.7); return s
def park(d):
    s = Sign(d["w"], d["h"], "0f58c4", .92); s.ell(.75, .92, .58, .58, "ffffff"); s.text("P", .77, 1.24, .64, "0f58c4", "black"); [s.text(c, .75, 2.72 + i * .92, .62, "ffffff", "black") for i, c in enumerate("PARK")]; s.poly([(.45, 5.66), (1.05, 5.66), (.75, 5.86)], "ffd23a"); s.lightbox(); return s
def vacancy(d):
    s = Sign(d["w"], d["h"], "0c2b30", .10); s.rect(.03, .03, s.w - .03, s.h - .03, "123c42", .05); s.shade(lambda x, y: .35 * y); s.rect(.075, .075, s.w - .075, s.h - .075, "2ad6d0", .06, line=.004); s.tube([rr(.075, .075, s.w - .075, s.h - .075, .07)], "35e6e0", .011); s.tube(s.lines("caps", "VACANCY", 1.3, .585, .36, gap=.26, maxw=2.15), "ff4fa3", .019); s.text(d["sub"].replace("  ", " · "), 1.3, .755, .062, "f2e6cc", "bold", tr=.16, maxw=2.1, glow=.45); return s
def cafe8(d): s = Sign(d["w"], d["h"], "101113", .10); s.stroke(s.lines("caps", d["text"], 2.02, .42, .25, gap=.42, maxw=2.7), "fff0d2", .0125, 1.0); s.art("cup", .42, .455, .30, "fff0d2", .010) if "cup" in strokes.ART else None; s.rect(0, 0, s.w, s.h, "4a4c50", line=.014, glow=.02); return s
def pier(d):
    s = Sign(d["w"], d["h"], "2f9ea3", .32); s.shade(lambda x, y: .18 * y, "0f5c63"); s.rect(.05, .05, s.w - .05, s.h - .05, "f07f68", .02, line=.012); L = s.lines("caps", d["text"], s.w / 2, .455, .30, gap=.30, maxw=4.7); s.stroke([[(x + .012, y + .012) for x, y in l] for l in L], "156067", .024); s.stroke(L, "fbf7ec", .022)
    for q in (0, 1):
        for i, r in enumerate((.17, .12, .07)): c = (.42 if q == 0 else s.w - .42, .42); s.stroke([[(c[0] + r * math.cos(a), c[1] - r * math.sin(a)) for a in np.linspace(0, math.pi, 24)]], ("fbf7ec", "f7c873", "f07f68")[i], .014)
    s.worn(.8); return s
def luna(d):
    s = Sign(d["w"], d["h"], "14264a", .55); g, w, h = "d9ac4e", s.w, s.h; s.shade(lambda x, y: .25 * np.abs(y - .5) * 2, "070d1c"); s.rect(.035, .035, w - .035, h - .035, g, .05, line=.014, glow=.6); s.rect(.065, .065, w - .065, h - .065, g, .035, line=.005, glow=.6); s.stroke(s.lines("caps", d["text"], w / 2, h * .70, h * .44, gap=.34, maxw=w - 1.7), "fbeecb", h * .032, 1.0)
    for x, q in ((.46, 1), (w - .46, -1)): s.ell(x, h / 2, h * .22, h * .22, g, .9); s.ell(x + q * h * .10, h * .45, h * .19, h * .19, "14264a", .4); [s.poly([(x + q * h * a + h * .045 * math.cos(t) * (1 if i % 2 else .42), h * b + h * .045 * math.sin(t) * (1 if i % 2 else .42)) for i, t in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1])], "fbeecb", 1.0) for a, b in ((.30, .34), (.42, .62))]
    return s
def palm_(s, x, y, H, lean, c="140a1c"):
    """Black palm: bowed trunk, eleven hanging fronds with notched edges."""
    T = [(x + lean * t * t, y - H * t) for t in np.linspace(0, 1, 14)]; [s.stroke([[a, b]], c, H * lerp(.020, .011, i / 13)) for i, (a, b) in enumerate(zip(T, T[1:]))]; cx, cy = T[-1]
    for a in np.radians([-8, 14, 38, 62, 90, 118, 142, 166, 188, 208, -28]):
        L = H * .42; U = []; D = []
        for t in np.linspace(0, 1, 17): px, py = cx + L * t * math.cos(a), cy - L * t * math.sin(a) + L * .62 * t * t; k = int(round(t * 16)); w = L * .15 * math.sin(math.pi * min(1, t * .9 + .1)) * (1 if k % 2 else .55); U.append((px, py - w * .25)); D.append((px + w * .25, py + w))
        s.poly(U + D[::-1], c)
def busad(d):
    s = Sign(d["w"], d["h"], "ff8a5c", .85); w, h = s.w, s.h; y = np.linspace(0, 1, s.H, dtype=np.float32)[:, None, None]; C = [np.array(hexc(q), np.float32) / 255 for q in ("5b2a86", "c9437f", "ff7d5a", "ffc27a")]; k = np.clip(y / .74, 0, 1) * 3; s.rgb = np.broadcast_to(sum(np.clip(1 - np.abs(k - i), 0, 1) * C[i] for i in range(4)), s.rgb.shape).copy(); s.ell(w * .5, h * .56, w * .33, w * .33, "ffedc9")
    for i in range(6): s.rect(0, h * (.60 + i * .027), w, h * (.60 + i * .027) + h * .002 * (i + 1), "ff9a68")
    s.rect(0, h * .735, w, h, "3a1b52"); [s.rect(w * (.5 - q), h * (.745 + i * .016), w * (.5 + q), h * (.749 + i * .016), "ffc27a", .002) for i, q in enumerate((.30, .22, .26, .15, .18, .09))]; palm_(s, w * .20, h * .80, h * .44, w * .10); palm_(s, w * .84, h * .80, h * .33, -w * .07); s.poly([(0, h * .80), (w * .3, h * .775), (w * .62, h * .80), (w, h * .77), (w, h), (0, h)], "140a1c")
    s.stroke(s.lines("caps", d["text"], w / 2, h * .165, w * .125, gap=.26, maxw=w * .86), "fff3da", w * .011); s.text(d["sub"].replace("  ", "  ·  "), w / 2, h * .225, w * .036, "fff3da", "bold", tr=.20, maxw=w * .8); s.text("RADIO MAREA 97.3", w / 2, h * .93, w * .040, "ffc27a", "bold", tr=.16, maxw=w * .8); return s
def rr(x0, y0, x1, y1, r, n=8): return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)) for a in np.radians(np.linspace(a0, a0 + 90, n))] + [(x1, y1 - r)]


# ---- billboards 8 x 4 m
def velapop(d):
    s = Sign(8, 4, glow=.75); s.picture("ad_velapop", fx=.5); s.shade(lambda x, y: np.clip(.50 - x, 0, 1) * .5, "1c7fae"); L = s.lines("script", "Vela Pop", 2.55, 2.05, 1.35, maxw=4.3); s.brush(L, "ffffff", .125, shadow=("d9503f", .05)); s.text("MANGO · MARACUYÁ", .72, 2.66, .20, "ffffff", "black", "l", .04, 2.75); s.rect(.70, 2.98, 3.52, 3.46, "ff6a55", .24); s.text("LA OLA EN TU BOCA", 2.11, 3.31, .185, "ffffff", "black", maxw=2.5); return s
def nubesol(d):
    s = Sign(8, 4, glow=.75); s.picture("ad_nubesol"); s.ell(1.02, 1.02, .36, .36, "ffb52b"); s.ell(1.36, 1.17, .30, .30, "ffffff"); s.ell(1.02, 1.24, .22, .22, "ffffff"); s.rect(.92, 1.16, 1.52, 1.47, "ffffff", .15); s.text("nubesol", .60, 2.35, .62, "ffffff", "black", "l"); s.text("Protección que se siente ligera.", .62, 2.82, .165, "ffffff", "medium", "l"); s.ell(1.16, 3.40, .43, .43, "ff8a1f"); s.text("SPF", 1.16, 3.27, .125, "ffffff", "bold", tr=.1); s.text("50+", 1.16, 3.60, .25, "ffffff", "black"); s.text("AGUA · SAL · SOL · TODO EL DÍA", 1.78, 3.46, .125, "ffffff", "bold", "l", .06); return s
def aerovela(d):
    s = Sign(8, 4, glow=.7); s.picture("ad_aerovela"); c = "1f4b57"; L = s.lines("caps", "AEROVELA", .55, 1.05, .56, "l", gap=.26); s.stroke(L, c, .042); s.text("CARIBE SIN ESCALAS", .57, 1.45, .17, "d1563c", "bold", "l", .22); s.text("desde", .57, 2.02, .12, c, "medium", "l"); s.text("$89", .55, 2.52, .40, c, "black", "l"); return s
def marea(d):
    s = Sign(8, 4, glow=.75); s.picture("ad_marea"); s.tube(s.lines("script", "Radio Marea", 2.45, 1.75, 1.05, maxw=4.2), "ff4fa3", .036); s.text("97.3", .62, 2.92, .62, "ffc94a", "blackit", "l"); s.text("FM", 2.72, 2.92, .30, "ffc94a", "blackit", "l"); s.text("LA NOCHE SUENA A SANTA VELA", .64, 3.42, .15, "ffffff", "bold", "l", .10, 4.2); return s
def lawyer(d):
    s = Sign(8, 4, glow=.7); s.picture("ad_lawyer", fy=.0); s.text("¿ACCIDENTE?", .45, 1.05, .56, "ffe21a", "black", "l", maxw=4.5, shadow=("0a1a66", .035)); s.text("RICO MONTARO", .45, 1.72, .33, "ffffff", "black", "l", maxw=4.0); s.text("ABOGADO  ·  ATTORNEY", .46, 2.08, .16, "ffffff", "bold", "l", .10); s.rect(.42, 2.42, 4.22, 3.36, "e01f26", .08); s.text("555-0147", 2.32, 3.09, .47, "ffffff", "black", maxw=3.4); s.text("NO WIN, NO FEE. NO HAY PERO QUE VALGA.", .46, 3.74, .115, "ffffff", "bold", "l", .03, 4.1); return s
def rayo(d):
    s = Sign(8, 4, glow=.8); s.picture("ad_rayo"); s.text("RAYO", .50, 1.72, .86, "ffe81f", "blackit", "l", -.02); s.text("AZUL", .86, 2.78, .86, "35a8ff", "blackit", "l", -.02); s.text("ENERGY DRINK", .52, 3.24, .175, "ffffff", "bold", "l", .34); s.text("DUERME MAÑANA.", .52, 3.62, .15, "9fb4c8", "medium", "l", .16); return s
def crane(d):
    s = Sign(8, 4, glow=.7); s.picture("ad_crane"); s.shade(lambda x, y: np.clip(.62 - x, 0, 1) * .85, "0b1b2c"); g = "e6cf9b"; s.stroke([[(.62, 1.02), (.62, .52), (1.02, .52)], [(.78, 1.02), (.78, .68), (1.02, .68)]], g, .022); s.stroke(s.lines("caps", "CRANE COAST", 1.24, .97, .40, "l", gap=.24, maxw=2.7), g, .021); s.text("RESIDENCES", 1.25, 1.25, .105, g, "light", "l", .56); s.text("The shoreline,", .62, 2.42, .30, "ffffff", "light", "l"); s.text("improved.", .62, 2.86, .30, "ffffff", "light", "l"); s.text("WATERFRONT LIVING FROM $1.9 M", .63, 3.52, .105, g, "medium", "l", .16, 3.3); return s
def burger(d):
    s = Sign(8, 4, glow=.75); s.picture("ad_burger", fx=.0, fy=.6, zoom=1.14); s.shade(lambda x, y: np.clip((.60 - x) * 6, 0, 1), "7d0a14"); s.brush(s.lines("script", "Pelican Diner", 2.35, 1.18, .70, maxw=3.7), "ffe9c4", .06, shadow=("5c0d10", .03)); s.text("DOBLE", .55, 2.18, .56, "ffffff", "black", "l"); s.text("PELÍCANO", .55, 2.96, .56, "ffc93a", "black", "l", maxw=3.75); s.rect(.55, 3.24, 2.05, 3.68, "ffffff", .06); s.text("$6.50", 1.30, 3.56, .24, "b3171c", "black"); s.text("CALLE LUNA  ·  24 H", 2.25, 3.54, .15, "ffffff", "bold", "l", .06); return s
def halcyon(d):
    """The real Meridian of the game (side view of the car artist), cut out, in front of a big paper sun."""
    s = Sign(8, 4, "f3a26b", .75); y = np.linspace(0, 1, s.H, dtype=np.float32)[:, None, None]; a, b, c = (np.array(hexc(q), np.float32) / 255 for q in ("ef6f63", "f8b678", "fbe3b4")); s.rgb = np.broadcast_to(np.where(y < .6, lerp(a, b, y / .6), lerp(b, c, (y - .6) / .4)), s.rgb.shape).copy(); s.ell(5.35, 2.35, 1.72, 1.72, "fdf0cf")
    for i in range(7): s.rect(3.4, 2.62 + i * .17, 7.3, 2.62 + i * .17 + .012 + .010 * i, "f6b27a")
    s.rect(0, 3.38, 8, 4, "27323f"); s.rect(0, 3.36, 8, 3.385, "fdf0cf")
    f = ROOT + "/SourceArt/Models/vehicles/_preview/meridian_side_final.png"; im = cv2.imread(f)
    if im is None: raise FileNotFoundError(2, "", f)
    h, w = im.shape[:2]; k = np.zeros((h + 2, w + 2), np.uint8); q = cv2.GaussianBlur(im, (0, 0), 1.0); [cv2.floodFill(q, k, pt, 0, (11, 11, 11), (11, 11, 11), 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE) for pt in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3), (w // 2, h - 20))]; m = (k[1:-1, 1:-1] == 0).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:, 4].argmax()).astype(np.float32); m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3))), (0, 0), 1.0); ys, xs = np.nonzero(m > .5); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    W = 5.5; z = W * s.k / (x1 - x0); car = cv2.resize(im[y0:y1 + 1, x0:x1 + 1, ::-1].astype(np.float32) / 255, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC); ma = cv2.resize(m[y0:y1 + 1, x0:x1 + 1], (car.shape[1], car.shape[0])); X, Y = round(2.25 * s.k), round(3.62 * s.k) - car.shape[0]; sh = s.mask(lambda e: e.ellipse([2.35 * s.k, 3.52 * s.k, 7.65 * s.k, 3.70 * s.k], fill=255)); s.put(cv2.GaussianBlur(sh, (0, 0), .035 * s.k) * .85, "0c1016")
    r = s.rgb[Y:Y + car.shape[0], X:X + car.shape[1]]; r[:] = r * (1 - ma[..., None]) + np.clip(car * 1.22 - .02, 0, 1) * ma[..., None]; s.stroke(s.lines("caps", "HALCYON MOTORS", .45, .72, .22, "l", gap=.34, maxw=3.3), "ffffff", .014); s.text("The new Meridian.", .44, 1.34, .42, "ffffff", "light", "l", maxw=3.15); s.text("THE LONG WAY HOME", .46, 1.66, .13, "fff0cf", "bold", "l", .26); s.text("0 %  ·  36 MONTHS  ·  TEST DRIVE TODAY", .46, 3.86, .10, "fdf0cf", "medium", "l", .10); return s


# ---- posters
def boxing(d):
    s = Sign(1, 1.5, glow=.35); s.picture("ad_boxing", fy=.35); s.rect(0, 1.02, 1, 1.5, "efe2c6"); s.text("NOCHE DE BOXEO", .5, 1.135, .088, "151515", "cond", tr=.05, maxw=.9); s.text("SANTOS", .245, 1.262, .080, "c02a24", "black", maxw=.36); s.text("VS", .5, 1.255, .040, "151515", "black"); s.text("MARLOW", .755, 1.262, .080, "24457c", "black", maxw=.36); s.rect(.06, 1.30, .94, 1.304, "151515"); s.text("SÁB 21:00  ·  TEATRO SOL  ·  10 ASALTOS", .5, 1.365, .034, "151515", "bold", tr=.04, maxw=.88); s.text("ENTRADAS DESDE $12", .5, 1.435, .034, "c02a24", "bold", tr=.1); s.rect(.02, .02, .98, 1.48, "efe2c6", line=.012); return s
def surf(d):
    s = Sign(1, 1.5, glow=.35); s.picture("ad_surf"); c = "1f4a55"; L = s.lines("caps", "SANTA VELA", .5, .185, .085, gap=.24, maxw=.80); s.stroke(L, c, .0135); s.stroke(L, "fbf1d8", .0075); s.text("SURF OPEN", .5, .325, .105, "fbf1d8", "black", tr=.02, maxw=.80, shadow=(c, .0055)); s.rect(0, 1.36, 1, 1.5, c); s.text("14 – 16 MAYO  ·  NORTH SHORE", .5, 1.445, .040, "f3e6c8", "bold", tr=.06, maxw=.88); return s
def film(d):
    s = Sign(1, 1.5, glow=.35); s.picture("ad_film", fy=.2); s.shade(lambda x, y: np.clip((y - .66) * 4, 0, 1), "0c0812"); s.text("RAY CASTELL     ISABEL MORENO", .5, 1.09, .032, "f3d9b0", "medium", tr=.14, maxw=.86); s.text("LA ÚLTIMA MAREA", .5, 1.225, .092, "ff7a5a", "cond", tr=.03, maxw=.88, shadow=("7a1238", .006)); s.text("Nobody leaves the island twice.", .5, 1.30, .028, "e8dcd0", "light"); s.text("TEATRO SOL · DESDE EL VIERNES", .5, 1.43, .030, "f3d9b0", "bold", tr=.16, maxw=.8); return s
def pulsar(d):
    s = Sign(1, 1.5, glow=.6); s.picture("ad_pulsar"); s.shade(lambda x, y: np.clip((y - .62) * 2.6, 0, .9), "050409"); s.tube(s.lines("caps", "PULSAR", .5, 1.16, .125, gap=.34, maxw=.80), "b06bff", .0075); s.text("EVERY FRIDAY", .5, 1.27, .038, "ffffff", "bold", tr=.42, maxw=.8); s.text("DJ MIRA SOL · NOVA KID · TOMÁS 808", .5, 1.345, .028, "7fe6ff", "medium", tr=.06, maxw=.84); s.text("DOORS 22:00 · NEON DISTRICT", .5, 1.43, .024, "c9b8ff", "regular", tr=.16); return s
def boat(d):
    s = Sign(1, 1.5, glow=.35); s.rgb[:] = np.array(hexc("f8ecd0"), np.float32) / 255; s.picture("ad_boat", 0, .37, 1, 1.5, fy=.35); c = "17505c"; s.rect(0, .362, 1, .370, "c8503a"); s.brush(s.lines("script", "Vela Marina", .5, .235, .15, maxw=.80), c, .013); s.text("DOLPHIN & LIGHTHOUSE TOURS", .5, .315, .034, "c8503a", "bold", tr=.12, maxw=.84); s.rect(0, 1.37, 1, 1.5, c); s.text("DAILY 10 · 13 · 17 H      ADULTS $18", .5, 1.447, .032, "f6ecd4", "bold", tr=.06, maxw=.88); return s
def helado(d):
    s = Sign(1, 1.5, glow=.45); s.picture("ad_heladeria", fy=.9); s.brush(s.lines("script", "Heladería", .5, .215, .155, maxw=.78), "e2566c", .015); s.stroke(s.lines("caps", "LUNA", .5, .355, .080, gap=.5), "e2566c", .008); s.text("MANGO · FRESA · PISTACHO", .5, .425, .032, "e2566c", "bold", tr=.12, maxw=.84); return s
def mural(d): s = Sign(8, 4, glow=.25); s.picture("ad_mural_wave"); s.rgb = s.rgb * .94 + .02; s.worn(1.2); return s
def oldfilm(art, title, sub, c1, c2, base, fy=.3):
    def f(d):
        s = Sign(d["w"], d["h"], "efe4c8", .40); w, h = s.w, s.h; m = .035; s.picture(art, m, m, w - m, h * .755, fy=fy); s.rect(m, h * .755, w - m, h - m, base); y = h * .755
        s.text(title[0], w / 2, y + .092, .058, c1, "cond", tr=.08, maxw=w - .14); len(title) > 1 and s.text(title[1], w / 2, y + .182, .070, c1, "cond", tr=.06, maxw=w - .12); s.rect(w * .3, y + .20, w * .7, y + .2035, c2); s.text(sub, w / 2, y + .245, .022, c2, "medium", tr=.14, maxw=w - .14); s.rect(0, 0, w, h, "2a211a", line=.006); return s
    return f


LAYOUT = dict(dt_laundry=laundry, dt_bakery=bakery, dt_barber=barber, dt_parking=park, dt_vacancy=vacancy, dt_cafe=cafe8, wo_pier=pier, wo_luna=luna, wo_busad=busad, ad_velapop=velapop, ad_nubesol=nubesol, ad_aerovela=aerovela, ad_marea=marea, ad_lawyer=lawyer, ad_rayo=rayo, ad_crane=crane, ad_burger=burger, ad_halcyon=halcyon,
    ad_boxing=boxing, ad_surf=surf, ad_film=film, ad_pulsar=pulsar, ad_boat=boat, ad_heladeria=helado, ad_mural_wave=mural, deco_poster_a=oldfilm("po_sol", ["LA NOCHE", "DEL SOL"], "ISABEL MORENO   ·   RAY CASTELL", "f4c04a", "efe4c8", "5a1c16"), deco_poster_b=oldfilm("po_luna", ["LUNA", "DE PLATA"], "UNA HISTORIA DE MAR Y JAZZ", "dfe6ee", "9db4c8", "101c33"), deco_poster_c=oldfilm("po_tesoro", ["EL TESORO DE", "CORALLINE"], "AVENTURA EN COLOR", "ffd23f", "e9f0dc", "0e5c62", .80))
NEED = {f.__name__: None for f in LAYOUT.values()}


def generic(d):
    """Any other row: reads colours and kind from its style text."""
    st = d.get("style", "").lower(); C = dict(white="f7f6f1", cream="f4e8cc", black="141416", navy="172a4a", blue="1f5fb4", teal="17646a", aqua="63c3c6", turquoise="2fb3b0", pink="f08aa2", coral="ef7258", red="bf2b2b", orange="ec7a28", yellow="f4c435", green="2c6e4c", mint="b9e3cd", purple="4a2c78", violet="5b3a9a", gold="d9ac4e", brown="5a3a28", grey="8b9096", wood="8a5a36", dark="14161c"); found = sorted((st.find(k), v) for k, v in C.items() if k in st); w, h = d["w"], d["h"]; vert = h > w * 1.6
    neon = "neon" in st; box = "lightbox" in st or "light box" in st; bgi = next((v for p, v in found if any(st[p:].split(" ", 2)[1:2] == [q] for q in ("background", "panel", "board", "ground"))), None); left = [v for _, v in found if v != bgi]; bg = bgi or ("11131a" if neon else "f7f6f1" if box else "172a4a"); L = lambda q: sum(a * b for a, b in zip(hexc(q), (.3, .6, .1))); fg = next((v for v in left if abs(L(v) - L(bg)) > 70), "f7f6f1" if L(bg) < 128 else "172a4a"); ac = next((v for v in left if v not in (fg, bg)), fg)
    s = Sign(w, h, bg, .1 if neon else .92 if box else .30); m = min(w, h) * .07; t, sub = d.get("text", ""), d.get("sub", ""); script = "script" in st or (t != t.upper() and "neon" in st)
    if vert:
        n = len(t.replace(" ", "")) or 1; ch = min(h * .82 / n * .72, w * .62); y = (h - n * ch / .72) / 2 + ch
        for c in t.replace(" ", ""): (s.tube(s.lines("caps", c, w / 2, y, ch), {"f08aa2": "ff4fa3", "63c3c6": "35e6ff", "2fb3b0": "35e6ff"}.get(fg, fg), ch * .05) if neon else s.text(c, w / 2, y, ch, fg, "black")); y += ch / .72
    else:
        hh = h * (.40 if sub else .52); y = h * (.58 if sub else .5 + .26)
        if neon: q = {"f08aa2": "ff4fa3", "63c3c6": "35e6ff", "2fb3b0": "35e6ff", "1f5fb4": "3f6bff", "bf2b2b": "ff3340", "2c6e4c": "3dff8f", "4a2c78": "a24dff", "f7f6f1": "fff4e0"}.get(fg, fg); s.tube(s.lines("script" if script else "caps", t, w / 2, y, hh * (1.1 if script else 1), maxw=w - 3 * m), q, hh * .045); s.tube([rr(m, m, w - m, h - m, m)], {"f08aa2": "ff4fa3", "63c3c6": "35e6ff"}.get(ac, ac), hh * .03)
        elif script: s.brush(s.lines("script", t, w / 2, y, hh * 1.15, maxw=w - 3 * m), fg, hh * .085)
        elif "deco" in st: s.stroke(s.lines("caps", t, w / 2, y, hh, gap=.28, maxw=w - 4 * m), fg, hh * .055)
        else: s.text(t, w / 2, y, hh, fg, "cond" if "condensed" in st else "black", tr=.05, maxw=w - 3 * m)
        if sub: s.text(sub, w / 2, h * .84, h * .115, ac if abs(L(ac) - L(bg)) > 60 else fg, "bold", tr=.14, maxw=w - 4 * m)
    if box: s.lightbox()
    elif not neon: s.rect(m * .6, m * .6, w - m * .6, h - m * .6, ac, m * .3, line=m * .14); s.worn(.8)
    return s


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if a[0] != "-"]; f = ROOT + "/Saved/tech/signs.json"; os.makedirs(os.path.dirname(f), exist_ok=True); done = json.load(open(f)) if os.path.exists(f) else {}; me = os.path.getmtime(os.path.abspath(__file__)); D = {}; made = []
    for p in sorted(glob.glob(ROOT + "/Tools/art/signs/*.json")):
        try: D.update({k: v for k, v in json.load(open(p, encoding="utf-8")).items() if k[0] != "_"})
        except Exception as e: print("HATA", p, e)
    for k, d in D.items():
        if d.get("drawn") or (A and k not in A): continue
        fn = LAYOUT.get(k); src = inspect.getsource(fn) + str([c.cell_contents for c in fn.__closure__ or ()]) if fn else "g"; h = hashlib.md5((json.dumps(d, sort_keys=True) + src).encode()).hexdigest()
        if not A and "--all" not in sys.argv and done.get(k) == h and os.path.exists(f"{OUT}/{k}.png"): continue
        try: z = (fn or generic)(d).save(k); done[k] = h; made.append(k); print("SIGN", k, *z, flush=True)
        except FileNotFoundError as e: print("SIGN", k, "waits for its picture", os.path.basename(str(e.filename)))
        except Exception as e: import traceback; traceback.print_exc(); print("HATA", k, type(e).__name__, e)
    json.dump(done, open(f, "w"), indent=0); print(f"signs: {len(made)} drawn, {len(D)} rows")
