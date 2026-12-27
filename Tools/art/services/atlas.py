"""Draws the picture atlases of the "services" art team (PIL only, no GPU):
  SourceArt/ComfyUI/textures/svc_atlas.png  printed things: packs, labels, posters, notices, cloth, flat colour swatches  -> material Svc_Atlas
  SourceArt/ComfyUI/signs/svc_lit.png       lit things: menu boards, screens, fridge back lights                          -> material Svc_Lit
  SourceArt/ComfyUI/textures/svc_mural_*.png                                                                              -> Svc_Mural_*
and Tools/art/services/atlas.json with the cells {name: [u0, v0, u1, v1]} (v up).     run: $PY Tools/art/services/atlas.py"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); HERE = os.path.dirname(os.path.abspath(__file__))
G = 1.3; R = random.Random(7); F = "C:/Windows/Fonts/"
FONT = dict(black="ariblk.ttf", bold="arialbd.ttf", reg="arial.ttf", impact="impact.ttf", script="segoescb.ttf", hand="segoeprb.ttf", round="trebucbd.ttf", serif="georgiab.ttf", serifi="georgiaz.ttf", cond="framd.ttf", tech="bahnschrift.ttf", mono="consolab.ttf", heavy="seguibl.ttf", ital="trebucbi.ttf", pala="palabi.ttf")


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(h, str) else h
def mix(a, b, t): a, b = rgb(a), rgb(b); return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
def font(n, s): return ImageFont.truetype(F + FONT[n], max(6, int(s)))


class C:
    """One picture, drawn at double size."""
    def __init__(s, w, h, bg="ffffff"): s.w, s.h = (int(w * G), int(h * G)) if w < 1000 else (w, h); s.k = 2; s.im = Image.new("RGB", (s.w * 2, s.h * 2), rgb(bg)); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * s.w * 2, y * s.h * 2) for x, y in pts]
    def rect(s, x0, y0, x1, y1, c, r=0): s.d.rounded_rectangle((x0 * s.w * 2, y0 * s.h * 2, x1 * s.w * 2, y1 * s.h * 2), r * s.w * 2, fill=rgb(c)); return s
    def frame(s, x0, y0, x1, y1, c, t=.01, r=0): s.d.rounded_rectangle((x0 * s.w * 2, y0 * s.h * 2, x1 * s.w * 2, y1 * s.h * 2), r * s.w * 2, outline=rgb(c), width=max(1, int(t * s.w * 2))); return s
    def poly(s, pts, c): s.d.polygon(s.P(pts), fill=rgb(c)); return s
    def line(s, pts, c, t=.01): s.d.line(s.P(pts), fill=rgb(c), width=max(1, int(t * s.w * 2)), joint="curve"); return s
    def disc(s, x, y, r, c, ry=None):
        X, Y, a = x * s.w * 2, y * s.h * 2, r * s.w * 2; b = a if ry is None else ry * s.w * 2; s.d.ellipse((X - a, Y - b, X + a, Y + b), fill=rgb(c)); return s
    def grad(s, a, b, y0=0, y1=1):
        A, B = np.array(rgb(a), float), np.array(rgb(b), float); h0, h1 = int(y0 * s.h * 2), int(y1 * s.h * 2); t = np.linspace(0, 1, max(1, h1 - h0))[:, None, None]
        s.im.paste(Image.fromarray(np.broadcast_to((A + (B - A) * t).astype(np.uint8), (h1 - h0, s.w * 2, 3)).copy()), (0, h0)); s.d = ImageDraw.Draw(s.im); return s
    def text(s, t, x, y, h, c, f="bold", maxw=.92, anchor="mm", rot=0, stroke=0, sc="000000", sp=1.05):
        """h = letter height as part of the picture height; shrinks to maxw."""
        px = h * s.h * 2 * 1.35; ft = font(f, px); L = str(t).split("\n"); w = max(s.d.textlength(q, font=ft) for q in L)
        if w > maxw * s.w * 2: px *= maxw * s.w * 2 / w; ft = font(f, px)
        if rot:
            q = Image.new("L", (s.w * 4, s.w * 4), 0); ImageDraw.Draw(q).multiline_text((s.w * 2, s.w * 2), t, font=ft, fill=255, anchor="mm", align="center"); q = q.rotate(rot, resample=Image.BICUBIC); s.im.paste(Image.new("RGB", q.size, rgb(c)), (int(x * s.w * 2 - s.w * 2), int(y * s.h * 2 - s.w * 2)), q); return s
        yy = y * s.h * 2 - (len(L) - 1) * px * sp / 2
        for q in L: s.d.text((x * s.w * 2, yy), q, font=ft, fill=rgb(c), anchor=anchor, stroke_width=int(stroke * px), stroke_fill=rgb(sc)); yy += px * sp
        return s
    def lines(s, x0, y0, x1, n, dy, c, t=.004, seed=1):
        q = random.Random(seed)
        for i in range(n): s.line([(x0, y0 + i * dy), (x0 + (x1 - x0) * (q.uniform(.55, 1) if i % 4 == 3 else q.uniform(.86, 1)), y0 + i * dy)], c, t)
        return s
    def sun(s, x, y, r, c, bands=0, bg=None):
        s.disc(x, y, r, c)
        for i in range(bands): yy = y + r * s.w / s.h * (.1 + .8 * i / bands); s.rect(x - r, yy, x + r, yy + r * s.w / s.h * (.035 + .018 * i), bg)
        return s
    def rays(s, x, y, r, n, c, ph=0):
        for i in range(n): a = 2 * math.pi * (i + ph) / n; b = a + math.pi / n; A = s.w / s.h; s.poly([(x, y), (x + r * math.cos(a), y + r * A * math.sin(a)), (x + r * math.cos(b), y + r * A * math.sin(b))], c)
        return s
    def wave(s, y, amp, c, n=3, ph=0, y1=1.0): s.poly([(0, y1)] + [(i / 60, y + amp * math.sin(2 * math.pi * (i / 60 * n + ph))) for i in range(61)] + [(1, y1)], c); return s
    def palm(s, x, y, h, c, lean=.1, n=8):
        A = s.w / s.h; q = [(x + lean * (i / 10)**2 * h, y - h * i / 10 / 1) for i in range(11)]; s.line(q, c, .012 + h * .02); tx, ty = q[-1]
        for i in range(n):
            a = math.radians(-200 + 220 * i / (n - 1)); r = h * .55 / A if A > 1 else h * .5; r = h * .5; P1 = []; P2 = []
            for j in range(9): t = j / 8; px, py = tx + r / A * t * math.cos(a), ty + r * (t * math.sin(a) + .55 * t * t); wd = r * .13 * math.sin(math.pi * min(1, t * .9 + .1)); P1.append((px, py - wd)); P2.append((px, py + wd * .4))
            s.poly(P1 + P2[::-1], c)
        return s
    def fish(s, x, y, r, c, eye="ffffff"):
        A = s.w / s.h; s.disc(x, y, r, c, r * .45); s.poly([(x - r * .8, y), (x - r * 1.45, y - r * .5 * A), (x - r * 1.45, y + r * .5 * A)], c); s.disc(x + r * .55, y - r * .08 * A, r * .09, eye); return s
    def done(s, noise=2.0, shade=.0):
        im = s.im.resize((s.w, s.h), Image.LANCZOS)
        if noise or shade:
            a = np.asarray(im).astype(np.float32); g = np.random.default_rng(s.w * 7 + s.h).normal(0, noise, a.shape[:2])[..., None]
            if shade: a *= (1 - shade * np.abs(np.linspace(-1, 1, s.w))**3)[None, :, None]
            im = Image.fromarray(np.clip(a + g, 0, 255).astype(np.uint8))
        return im


cells = {}
def put(name, c, **k): cells[name] = c.done(**k) if isinstance(c, C) else c


# ------------------------------------------------------------------ flat colours (one per name, used instead of many tiny materials)
SW = dict(white="f1f0ec", offwhite="e4dfd2", cream="ecdcb8", ivory="f3ead6", black="17181a", soot="26272a", dark="3a3c40", grey="77797c", light="b5b7b8", silver="c9ccce", red="b8262b", crimson="8c1a22", brick="9c4a35", coral="ea7a5f", orange="e2701f", amber="e79a2a", yellow="eebf34", butter="f3dd92", lime="9dbb45", green="3f8a4a", leaf="4f7a37", forest="24513a", mint="a6d8bf", teal="1f7f83", aqua="5cbfc4", sky="8ec3e4", blue="2a64a8", navy="1f3152", purple="6a4a92", lilac="bda7d6", pink="ee9db0", hotpink="dd4f86", rose="c98a8a", skin="d8a27c", tan="c8a270", wood="a87648", brown="6b452c", choco="40281a", kraft="b98f5f", steel="8d9398", brass="b08a45", bread="cf9550", crust="a4662b", tomato="cc3a26", lemon="f2d338", orange_f="f08a1c", apple="a62a2a", apple_g="93b33f", melon="3c6b33", plum="4b2a4a", lettuce="7fae45", carrot="e6792a", cash="6f8f6d", paper="ede8da", denim="3d5675", water="bcd9de", rubber="1d1d1f", rust="7a4526", lane="e6e3d8", hazard="e8b51d")
for n, h in SW.items(): cells["c_" + n] = Image.new("RGB", (20, 20), rgb(h))

# ------------------------------------------------------------------ packs
def box(name, brand, kind, bg, bg2, ac, motif, fnt="black", w=200, h=280, sub="", tc="ffffff"):
    c = C(w, h, bg); c.grad(bg, bg2)
    if motif == "rays": c.rays(.5, .62, 1.2, 14, mix(bg, "ffffff", .22)); c.disc(.5, .64, .27, ac); c.disc(.5, .64, .21, mix(ac, "ffffff", .45))
    elif motif == "sun": c.sun(.5, .66, .3, ac, 5, mix(bg2, bg, .3)); c.wave(.88, .015, mix(bg2, "000000", .25), 2)
    elif motif == "bowl":
        c.disc(.5, .72, .36, "f7f3ea", .3); c.disc(.5, .69, .3, "fdfdf8", .15)
        for i in range(46): a, r = R.uniform(0, 6.3), math.sqrt(R.random()); c.disc(.5 + .27 * r * math.cos(a), .69 + .13 * r * math.sin(a) * w / h, R.uniform(.02, .04), mix(ac, "000000", R.uniform(0, .3)))
    elif motif == "fruit":
        for i in range(16): c.disc(R.uniform(.05, .95), R.uniform(.52, .98), R.uniform(.07, .13), mix(ac, R.choice(["ffffff", "000000"]), R.uniform(0, .25)))
    elif motif == "wave": c.wave(.55, .03, ac, 1.5); c.wave(.66, .03, mix(ac, "ffffff", .3), 1.5, .3); c.wave(.79, .03, mix(ac, "000000", .25), 1.5, .6)
    elif motif == "palm": c.disc(.5, .6, .28, mix(ac, "ffffff", .3)); c.palm(.45, .9, .42, mix(bg, "000000", .55)); c.wave(.88, .01, ac, 2)
    elif motif == "fish": c.wave(.72, .02, mix(bg2, "ffffff", .25), 2); c.fish(.54, .62, .24, ac)
    elif motif == "noodle":
        for i in range(14): y = .5 + i * .035; c.line([(j / 20, y + .012 * math.sin(j * 1.3 + i)) for j in range(21)], mix(ac, "ffffff", R.uniform(0, .35)), .02)
    elif motif == "stripe":
        for i in range(8): c.rect(i / 8, .45, i / 8 + .0625, 1, ac)
        c.disc(.5, .7, .24, "ffffff"); c.disc(.5, .7, .2, mix(ac, "000000", .2))
    elif motif == "leaf":
        for i in range(11): a = R.uniform(0, 6.3); x, y = R.uniform(.1, .9), R.uniform(.5, .95); c.poly([(x, y), (x + .13 * math.cos(a), y + .09 * math.sin(a)), (x + .24 * math.cos(a + .25), y + .17 * math.sin(a + .25)), (x + .13 * math.cos(a + .6), y + .1 * math.sin(a + .6))], mix(ac, R.choice(["ffffff", "000000"]), R.uniform(0, .3)))
    c.rect(0, .1, 1, .36, mix(bg, "000000", .12)) if fnt == "impact" else None
    c.text(brand, .5, .22, .15, tc, fnt, .88, stroke=.04 if fnt in ("script", "black") else 0, sc=mix(bg, "000000", .5)); c.text(kind.upper(), .5, .4, .05, mix(tc, ac, .15) if tc == "ffffff" else tc, "cond", .8)
    c.rect(.06, .91, .34, .965, "ffffff", .02).text(sub or "500 g", .2, .938, .032, "222222", "bold", .24); c.rect(.02, .015, .98, .045, mix(ac, bg, .3)); put(name, c)


B_ = [("cereal_1", "SOLRISA", "corn flakes", "f0a81c", "e2701f", "f7d46a", "bowl"), ("cereal_2", "Choco Loro", "cocoa puffs", "7a4a2a", "3f2415", "8a5530", "bowl", "script"), ("cereal_3", "REEF RINGS", "fruit cereal", "1f8fb0", "0f5a8a", "ef5f7f", "bowl"), ("cereal_4", "Grano", "oat & honey", "efe4c8", "d9b878", "c08a40", "bowl", "serif", 200, 280, "750 g", "6b3a1c"),
      ("pack_1", "Penne Bella", "durum pasta", "22508f", "16335f", "f2cf6a", "noodle", "serif"), ("pack_2", "Luna Crisp", "sea salt crackers", "c2343a", "8f1f28", "f3dfae", "rays", "script"), ("pack_3", "BAHIA", "long grain rice", "f3f0e6", "e2d9c0", "2f7f58", "palm", "heavy", 200, 280, "1 kg", "1f5f42"), ("pack_4", "Té Verde", "green tea", "3f7a48", "24513a", "a9cf6a", "leaf", "pala"),
      ("pack_5", "CAPTAIN REEF", "fish fingers", "1c4f8c", "0f2f5c", "f0a030", "fish", "impact"), ("pack_6", "Dulce", "coconut cookies", "ef8fa8", "d95f86", "fff0d8", "stripe", "script"), ("pack_7", "MASA", "corn flour", "f0c232", "e09a1c", "b8262b", "sun", "black"), ("pack_8", "Brisa", "washing powder", "f4f7f8", "9fd0ea", "2a7fc0", "wave", "ital", 200, 280, "3 kg", "1c4f8c"),
      ("pack_9", "ONDA", "dishwasher tabs", "0f8f8a", "0a5a66", "f2d24a", "wave", "heavy"), ("pack_10", "Mango Loco", "dried mango", "f2952a", "e0641f", "f7c948", "fruit", "script"), ("bag_1", "PLAYA CHIPS", "sea salt", "1f7fc0", "114f8a", "f2d24a", "sun", "impact"), ("bag_2", "PLAYA CHIPS", "hot chilli", "c8262a", "7f1418", "f29a2a", "rays", "impact"),
      ("bag_3", "Tostaditos", "lime", "7fae2f", "3f7a24", "f0f0b0", "leaf", "script"), ("bag_4", "PLAYA CHIPS", "cheese", "f0a81c", "d9701a", "fff0c0", "wave", "impact"), ("bag_5", "Pop! Pop!", "popcorn", "f4f0e8", "f0d9c0", "c2343a", "stripe", "hand", 200, 280, "120 g", "b8262b"), ("det_1", "ONDA", "colour gel", "2a64c0", "16337a", "f28a2a", "wave", "ital"), ("det_2", "Limpio!", "lemon cleaner", "f2d338", "e0a81c", "3f8a4a", "fruit", "script", 200, 280, "1.5 l", "1f5f3a"),
      ("det_3", "BRISA", "softener", "e58fb8", "b85f9a", "fbe3f0", "leaf", "ital"), ("carton_1", "Vaquita", "fresh milk", "f7f7f4", "cfe3ee", "2a64a8", "wave", "script", 140, 280, "1 l", "1c4f8c"), ("carton_2", "SOLRISA", "orange juice", "f7b52a", "ef8a1c", "f7a01c", "fruit", "black", 140, 280, "1 l"), ("carton_3", "Tropi", "mango guava", "ef5f6f", "d93a5f", "f7c948", "fruit", "script", 140, 280, "1 l"), ("carton_4", "Avena", "oat drink", "e2d2b0", "c9ad7c", "8a6a3a", "leaf", "serif", 140, 280, "1 l", "4a3418")]
for b in B_: box(*b)


def label(name, brand, bg, ac, motif="wave", tc="ffffff", f="black", w=230, h=120):
    c = C(w, h, bg)
    for x in (.0, .5):                                                         # twice around the can, so both sides show it
        if motif == "wave": c.wave(.72, .06, ac, 2)
        elif motif == "sun": c.disc(x + .25, .55, .16, ac)
        elif motif == "band": c.rect(0, .3, 1, .72, ac)
        elif motif == "fish": c.fish(x + .27, .7, .09, ac)
        elif motif == "dots": [c.disc(R.random(), R.random(), .02, ac) for _ in range(30)]
        c.text(brand, x + .25, .42 if motif != "band" else .51, .24, tc, f, .42)
    c.rect(0, 0, 1, .06, mix(ac, "ffffff", .3)); c.rect(0, .94, 1, 1, mix(ac, "ffffff", .3)); put(name, c)


for q in [("can_1", "MAREA", "1f9fb0", "f2f2ea"), ("can_2", "Coco", "ef7a5f", "f7d46a", "sun", "ffffff", "script"), ("can_3", "CHIRPA", "2a2a30", "39e08a", "band", "111111"), ("can_4", "LIMA", "7fbf3a", "f0f7c0"), ("can_5", "Tomate", "c2281f", "3f8a4a", "band", "ffffff", "serif"), ("can_6", "FRIJOLES", "3a2418", "d99a3a", "band"), ("can_7", "ATUN", "1c4f8c", "f2c22e", "fish"), ("can_8", "Maíz", "f2c22e", "3f8a4a", "band", "ffffff", "serif"), ("can_9", "PALM BEER", "0f5a4a", "e0b84a", "sun"), ("can_10", "Durazno", "f0a86a", "c9502a", "dots", "7a2a14", "script"),
          ("lab_1", "Agua Clara", "dff0f7", "3a8fd0", "wave", "1c4f8c", "script"), ("lab_2", "MAREA COLA", "8a1a1c", "f2e2c0", "band", "8a1a1c"), ("lab_3", "Salsa Brava", "e0641f", "f7d46a", "sun", "ffffff", "script"), ("lab_4", "ORO oil", "e0b93a", "7a5a14", "band"), ("lab_5", "Ron Vela", "f0e2c0", "8a5a2a", "band", "f7efdc", "serif"), ("lab_6", "Limón", "f4e26a", "6fa03a", "wave", "3f6a1c", "script")]: label(*q)

# shelf edge with price tags (repeats along u), 4 x 1 tags
c = C(512, 48, "d9dcdc")
for i in range(8):
    x = i / 8 + .012; sale = i in (2, 5); c.rect(x, .1, x + .085, .92, "f2d338" if sale else "fbfbf8", .003); c.text(f"{R.randint(0, 9)}.{R.choice(['49', '99', '29', '79'])}", x + .042, .42, .5, "b8262b" if sale else "1c1c1e", "black", .078); c.line([(x + .01, .78), (x + .07, .78)], "8a8a8a", .002)
put("price_strip", c)

# ------------------------------------------------------------------ posters, covers, notices (w:h = 0.7)
def poster(name, draw, w=340, h=486, bg="ffffff"): c = C(w, h, bg); draw(c); put(name, c)


def p_surf(c): c.grad("f7c26a", "ef6f5f", 0, .62); c.sun(.5, .42, .3, "fff0c0", 6, "f4a066"); c.wave(.6, .02, "1f8f9a", 2); c.wave(.7, .03, "17707f", 1.5, .3); c.wave(.82, .03, "0f4f60", 2, .5); c.palm(.16, .74, .5, "10343c", .3); c.text("VELA SURF OPEN", .5, .1, .065, "7a1f3a", "impact"); c.text("7th - 9th NOVEMBER", .5, .9, .035, "f7e2b0", "round"); c.text("North Beach  -  Free entry", .5, .95, .022, "f7e2b0", "reg")
def p_movie(c): c.grad("0f1a3a", "6a2a5a"); c.disc(.68, .3, .17, "f2e2c0"); c.wave(.62, .01, "0a1024", 1); [c.rect(.05 + i * .11, .5 - R.uniform(0, .16), .13 + i * .11, .63, "070b1a") for i in range(9)]; c.text("MIDNIGHT TIDE", .5, .74, .07, "ff7fa8", "impact"); c.text("SOME SECRETS DON'T SINK", .5, .82, .022, "d9cfe0", "cond"); c.lines(.2, .88, .8, 4, .02, "8a7fa0", .003); c.text("TEATRO SOL  -  EVERY NIGHT 9 PM", .5, .965, .02, "f2d338", "bold")
def p_music(c): c.grad("1a8a8a", "0f3f5a"); c.rays(.5, .5, 1.1, 18, "27a09a"); c.disc(.5, .48, .3, "f2a02a"); c.disc(.5, .48, .22, "17181a"); c.disc(.5, .48, .08, "ef5f7f"); c.text("Calle Luna", .5, .12, .085, "ffffff", "script"); c.text("LIVE SALSA", .5, .8, .08, "f2d338", "black"); c.text("every friday  -  Club Pulsar", .5, .9, .03, "ffffff", "round")
def p_cat(c): c.rect(0, 0, 1, 1, "f4f1e6"); c.text("MISSING", .5, .09, .09, "b8262b", "black"); c.rect(.14, .19, .86, .62, "b9b2a0"); c.disc(.5, .46, .19, "d98a3a"); c.disc(.5, .34, .13, "d98a3a"); c.poly([(.38, .31), (.4, .22), (.48, .27)], "d98a3a"); c.poly([(.62, .31), (.6, .22), (.52, .27)], "d98a3a"); c.disc(.45, .335, .02, "20301a"); c.disc(.55, .335, .02, "20301a"); c.text("\"CAPITAN\"", .5, .7, .06, "1c1c1e", "black"); c.text("orange cat, one white paw\nlikes tuna and parking meters", .5, .79, .025, "333333", "reg"); c.text("555-0142", .5, .91, .055, "1c1c1e", "bold")
def p_car(c): c.grad("f2efe6", "cfd8dc"); c.poly([(0, .62), (1, .5), (1, 1), (0, 1)], "c2343a"); c.disc(.24, .62, .1, "17181a"); c.disc(.78, .62, .1, "17181a"); c.poly([(.04, .6), (.07, .52), (.28, .49), (.42, .42), (.66, .42), (.82, .5), (.96, .53), (.97, .61)], "1f4f8a"); c.poly([(.33, .49), (.44, .435), (.55, .435), (.55, .49)], "bcd9de"); c.poly([(.57, .49), (.57, .435), (.65, .435), (.74, .49)], "bcd9de"); c.disc(.24, .62, .05, "c9ccce"); c.disc(.78, .62, .05, "c9ccce"); c.text("AURORA GT", .5, .14, .09, "1f3152", "ital"); c.text("Drive into the sunset.", .5, .24, .035, "555555", "pala"); c.text("0% FINANCE", .5, .82, .07, "ffffff", "black"); c.text("HALCYON MOTORS", .5, .92, .03, "f7d9c0", "bold")
def p_pizza(c): c.rect(0, 0, 1, 1, "f3e4c3"); c.disc(.5, .52, .4, "a4662b"); c.disc(.5, .52, .36, "f2c04a"); [c.disc(.5 + .28 * math.cos(a) * r, .52 + .28 * math.sin(a) * r * .7, .05, "b8262b") for a, r in [(i * 1.05, .9) for i in range(6)] + [(i * 2.1 + .5, .42) for i in range(3)]]; [c.disc(.5 + .3 * math.cos(i * 1.7) * .7, .52 + .2 * math.sin(i * 1.7) * .8, .018, "3f7a2a") for i in range(14)]; [c.line([(.5, .52), (.5 + .4 * math.cos(a), .52 + .28 * math.sin(a))], "c98a30", .008) for a in np.linspace(0, 6.28, 9)[:-1]]; c.text("2 FOR 1", .5, .12, .12, "b8262b", "black"); c.text("TUESDAY", .5, .9, .09, "1f5f3a", "black")
def p_hair(c): c.rect(0, 0, 1, 1, "e9e2d2"); c.text("STYLES", .5, .06, .05, "1f3152", "serif"); [(c.rect(.07 + i % 2 * .45, .12 + i // 2 * .29, .48 + i % 2 * .45, .38 + i // 2 * .29, ["9fc7c9", "e2b58a", "c9b4d0", "b5cf9a", "e6c85a", "e59a9a"][i]), c.disc(.275 + i % 2 * .45, .27 + i // 2 * .29, .1, ["d8a27c", "8a5a3a", "e6bb98", "6b452c", "d8a27c", "b07a52"][i], .125), c.disc(.275 + i % 2 * .45, .205 + i // 2 * .29, .115, ["2a1a12", "17181a", "a4662b", "17181a", "6a2a1a", "d9b878"][i], [.07, .1, .06, .05, .11, .08][i])) for i in range(6)]
def p_phone(c): c.grad("6a3fd0", "ef5fa0"); c.rect(.3, .2, .7, .74, "121216", .05); c.rect(.325, .22, .675, .72, "39d0d8", .035); c.sun(.5, .45, .1, "ffe08a"); c.wave(.0, 0, "ffffff", 1, 0, 0); c.text("UNLIMITED", .5, .09, .07, "ffffff", "black"); c.text("29.99", .5, .83, .1, "ffffff", "black"); c.text("per month, talk text data", .5, .92, .025, "ffffff", "reg")
def p_health(c): c.rect(0, 0, 1, 1, "eaf5f3"); c.rect(0, 0, 1, .16, "1f7f83"); c.text("SUN + SEA = CARE", .5, .08, .045, "ffffff", "black"); c.disc(.5, .4, .2, "f2b83a"); c.rays(.5, .4, .32, 12, "f2b83a"); c.disc(.5, .4, .17, "f7d46a"); [c.disc(.16, .68 + i * .08, .025, "1f7f83") for i in range(3)]; [c.text(t, .24, .68 + i * .08, .03, "26383a", "round", .7, "lm") for i, t in enumerate(["Drink water every hour", "Use sun cream, factor 50", "Rest in the shade at noon"])]; c.text("Santa Vela Hospital", .5, .95, .022, "1f7f83", "bold")
def p_police(c): c.rect(0, 0, 1, 1, "f2f2ee"); c.rect(0, 0, 1, .2, "1f3152"); c.text("LOOKS ODD? CALL US.", .5, .1, .07, "ffffff", "black"); c.disc(.5, .45, .24, "1f3152"); c.poly([(.5 + (.2 if i % 2 == 0 else .09) * math.cos(math.radians(-90 + i * 36)), .45 + (.2 if i % 2 == 0 else .09) * .7 * math.sin(math.radians(-90 + i * 36))) for i in range(10)], "e0b84a"); c.text("Your town. Your eyes.", .5, .73, .045, "1f3152", "round"); c.text("555-0100", .5, .84, .075, "b8262b", "black"); c.text("Santa Vela Police Department", .5, .94, .022, "444444", "reg")
def p_wanted(c): c.rect(0, 0, 1, 1, "e9dfc4"); c.text("WANTED", .5, .09, .1, "3a2a1a", "black"); c.rect(.2, .19, .8, .62, "cfc4a6"); c.disc(.5, .52, .21, "5a5a5e", .13); c.disc(.5, .37, .11, "a88a70", .14); c.disc(.5, .29, .115, "2a2422", .07); c.rect(.39, .35, .61, .385, "17181a"); c.text("CAR THEFT, SPEEDING", .5, .69, .035, "3a2a1a", "bold"); c.text("$ 5,000", .5, .79, .09, "8c1a22", "black"); c.lines(.15, .88, .85, 4, .025, "8a7a5a", .003)
def p_fashion(c): c.grad("f7d9c8", "ef9fa0"); c.disc(.55, .5, .34, "f7efe0"); c.disc(.52, .26, .07, "b07a52", .09); c.disc(.52, .215, .15, "e6c98a", .035); c.disc(.52, .195, .075, "e6c98a", .045); c.poly([(.45, .345), (.59, .345), (.66, .52), (.74, .86), (.3, .86), (.4, .52)], "1f7f83"); [c.disc(.36 + R.random() * .32, .5 + R.random() * .34, .018, "f7d46a") for _ in range(26)]; c.line([(.45, .36), (.34, .5), (.4, .6)], "b07a52", .03); c.line([(.59, .36), (.72, .47), (.8, .38)], "b07a52", .03); c.text("ola", .2, .12, .1, "8a2a4a", "script", .34); c.text("SUMMER", .5, .94, .05, "8a2a4a", "cond")
def p_tyre(c): c.rect(0, 0, 1, 1, "f0c232"); c.disc(.5, .44, .36, "17181a"); c.disc(.5, .44, .2, "b5b7b8"); c.disc(.5, .44, .06, "3a3c40"); [c.disc(.5 + .13 * math.cos(i * 1.2566), .44 + .13 * .7 * math.sin(i * 1.2566), .025, "3a3c40") for i in range(5)]; c.text("GRIPPO", .5, .81, .11, "17181a", "black"); c.text("TYRES THAT HOLD ON", .5, .92, .035, "8c1a22", "bold")
def p_oil(c): c.grad("c2281f", "7a1418"); c.poly([(.36, .3), (.64, .3), (.7, .36), (.7, .74), (.3, .74), (.3, .36)], "f2c22e"); c.rect(.42, .24, .54, .31, "17181a"); c.disc(.5, .55, .13, "c2281f"); c.poly([(.5, .43), (.57, .55), (.43, .55)], "17181a"); c.disc(.5, .57, .07, "17181a"); c.text("VELOX", .5, .12, .11, "ffffff", "ital"); c.text("motor oil", .5, .86, .05, "f7e2b0", "pala"); c.text("since 1957", .5, .94, .025, "f7e2b0", "reg")
def p_surfshop(c): c.grad("5cbfc4", "f3e4c3"); [c.poly([(x - .055, .75), (x - .07, .45), (x, .16), (x + .07, .45), (x + .055, .75), (x, .8)], h) for x, h in ((.2, "ea7a5f"), (.4, "f2d338"), (.6, "f1f0ec"), (.8, "1f7f83"))]; [c.line([(x, .2), (x, .78)], "3a3c40", .006) for x in (.2, .4, .6, .8)]; c.text("RENT A BOARD", .5, .07, .055, "1f3152", "impact"); c.text("$15 / 2 h", .5, .9, .075, "8c1a22", "hand")
def p_map(c):
    c.rect(0, 0, 1, 1, "8fc3cf"); c.rect(.06, .1, .94, .9, "e9dfc4", .04)
    for i in range(6): c.line([(.06, .18 + i * .13), (.94, .18 + i * .13)], "ffffff", .018)
    for i in range(5): c.line([(.14 + i * .18, .1), (.14 + i * .18, .9)], "ffffff", .018)
    c.rect(.34, .46, .48, .56, "8fbf7a"); c.disc(.7, .3, .02, "b8262b"); c.text("SANTA VELA", .5, .05, .04, "1f3152", "serif")


for n, f_ in dict(surf=p_surf, movie=p_movie, music=p_music, cat=p_cat, car=p_car, pizza=p_pizza, hair=p_hair, phone=p_phone, health=p_health, police=p_police, wanted=p_wanted, fashion=p_fashion, tyre=p_tyre, oil=p_oil, rental=p_surfshop, map=p_map).items(): poster("po_" + n, f_)
COV = [("mag_1", "VELA", "The beach issue", "ef7a5f", "f7d9a0"), ("mag_2", "MOTOR", "Aurora GT driven", "1f3152", "c2343a"), ("mag_3", "HOLA", "Stars on the pier", "ee9db0", "f1f0ec"), ("mag_4", "FISH!", "Big marlin", "1f7f83", "8ec3e4"), ("mag_5", "Casa", "40 patios", "a6d8bf", "f3ead6"), ("mag_6", "WAVES", "Swell guide", "2a64a8", "f2d338")]
for n, t, s_, a, b in COV: c = C(110, 150, a); c.grad(a, b, .25, 1); c.disc(.5, .66, .26, mix(a, "ffffff", .4)); c.disc(.5, .52, .13, "c99a78", .16); c.text(t, .5, .13, .15, "ffffff", "black", .9); c.text(s_, .5, .9, .055, "1c1c1e", "bold", .9); put(n, c)


def note(name, w, h, bg, lines_, border=None, r=0):
    c = C(w, h, bg)
    if border: c.frame(.02, .02 * w / h, .98, 1 - .02 * w / h, border, .02)
    for t, y, s_, col, f_ in lines_: c.text(t, .5, y, s_, col, f_, .86)
    put(name, c)


note("n_hours", 160, 200, "f1f0ec", [("OPEN", .13, .13, "1f7f83", "black"), ("Mon - Fri", .33, .06, "26272a", "bold"), ("8 am - 9 pm", .43, .07, "26272a", "reg"), ("Sat - Sun", .6, .06, "26272a", "bold"), ("9 am - 6 pm", .7, .07, "26272a", "reg"), ("Gracias!", .88, .07, "b8262b", "script")], "1f7f83")
note("n_open", 200, 90, "b8262b", [("OPEN", .38, .4, "ffffff", "black"), ("come in, we are cool inside", .8, .12, "f7d9c0", "bold")], "ffffff"); note("n_nosmoke", 120, 120, "ffffff", [("NO\nSMOKING", .5, .17, "b8262b", "black")], "b8262b"); note("n_cctv", 120, 150, "f2c22e", [("CCTV", .3, .2, "17181a", "black"), ("24 h", .6, .16, "17181a", "bold"), ("SMILE", .84, .1, "17181a", "bold")], "17181a")
note("n_staff", 180, 80, "26272a", [("STAFF ONLY", .5, .3, "ffffff", "bold")], "ffffff"); note("n_exit", 180, 70, "1c7a4a", [("EXIT", .5, .55, "ffffff", "black")]); note("n_push", 90, 40, "17181a", [("PUSH", .5, .5, "ffffff", "bold")]); note("n_cards", 160, 60, "f1f0ec", [("CASH + CARD", .32, .28, "1f3152", "bold"), ("no cheques", .74, .2, "77797c", "reg")])
note("n_danger", 150, 180, "f2c22e", [("DANGER", .16, .13, "8c1a22", "black"), ("!", .5, .4, "17181a", "black"), ("HIGH VOLTAGE", .87, .08, "17181a", "bold")], "17181a"); note("n_parking", 150, 200, "f1f0ec", [("P", .28, .32, "2a64a8", "black"), ("CUSTOMERS\nONLY", .66, .1, "26272a", "bold"), ("tow away zone", .9, .05, "b8262b", "bold")], "2a64a8"); note("n_sale", 180, 110, "b8262b", [("SALE", .34, .4, "ffffff", "black"), ("-30%", .77, .26, "f2d338", "black")]); note("n_fire", 90, 130, "b8262b", [("FIRE", .25, .16, "ffffff", "black"), ("EXTIN-\nGUISHER", .66, .11, "ffffff", "bold")])
note("n_recept", 300, 60, "1f3152", [("RECEPTION", .5, .52, "ffffff", "bold")]); note("n_hold", 300, 60, "1f3152", [("HOLDING CELLS", .5, .52, "ffffff", "bold")]); note("n_invest", 300, 60, "1f3152", [("INVESTIGATION", .5, .52, "ffffff", "bold")]); note("n_records", 300, 60, "1f3152", [("RECORDS", .5, .52, "ffffff", "bold")]); note("n_office", 300, 60, "f1f0ec", [("OFFICE", .5, .52, "26272a", "bold")]); note("n_wc", 120, 120, "2a64a8", [("WC", .5, .42, "ffffff", "black")]); note("n_fit", 300, 60, "f3ead6", [("fitting rooms", .5, .5, "8a5a2a", "pala")])
for i, (t, s_) in enumerate([("1", "Bakery  Bread  Coffee"), ("2", "Pasta  Rice  Tins"), ("3", "Snacks  Cereal  Sweets"), ("4", "Drinks  Juice  Beer"), ("5", "Home  Cleaning  Pets")]): c = C(340, 130, "1c7a5a"); c.rect(0, 0, .26, 1, "f2c22e"); c.text(t, .13, .5, .62, "1c3a2a", "black"); c.text(s_.replace("  ", "\n"), .32, .5, .2, "ffffff", "bold", .6, "lm"); put(f"aisle_{i + 1}", c)
for i, (t, p_, a, b) in enumerate([("MANGOS", "2 for 3.00", "f0a030", "ffffff"), ("FRESH BREAD", "1.49", "8a5a2a", "f7e2b0"), ("SUNDAY BBQ", "-25%", "b8262b", "f2d338"), ("COLD DRINKS", "0.99", "1f7fc0", "ffffff")]): c = C(300, 200, a); c.rays(.5, .55, 1, 16, mix(a, "ffffff", .15)); c.text(t, .5, .24, .2, b, "black"); c.text(p_, .5, .64, .34, "ffffff", "impact", stroke=.03, sc=mix(a, "000000", .6)); put(f"promo_{i + 1}", c)
c = C(240, 120, "f7e9d0"); c.grad("f7d9a0", "ef9f7f", 0, .5); c.palm(.12, .5, .4, "1f7f83"); c.palm(.9, .5, .35, "1f7f83", -.1); c.text("SV 57 LOLA", .5, .62, .4, "1f3152", "cond"); c.text("SANTA VELA", .5, .12, .1, "8c1a22", "bold"); c.text("the sunset state", .5, .92, .09, "1f3152", "pala"); put("plate", c)
c = C(300, 230, "f4efe2"); c.rect(0, 0, 1, .2, "b8262b"); c.text("DECEMBER", .5, .1, .12, "ffffff", "bold"); [c.text(str(i + 1), .1 + i % 7 * .133, .32 + i // 7 * .14, .07, "b8262b" if i % 7 == 6 else "26272a", "reg") for i in range(31)]; put("calendar", c)
c = C(300, 200, "2a4a3a"); c.frame(0, 0, 1, 1, "8a5a2a", .03); c.text("SOUP OF THE DAY", .5, .2, .12, "f1f0ec", "hand"); c.text("conch chowder  4.50", .5, .45, .1, "f2d338", "hand"); c.text("key lime pie  3.00", .5, .65, .1, "f7c0c8", "hand"); c.text("pelican friendly", .5, .85, .07, "b5d8c8", "hand"); put("chalk", c)
c = C(256, 180, "c9b48c"); [c.disc(R.random(), R.random(), .006, mix("c9b48c", "6b452c", R.random() * .5)) for _ in range(500)]
for i in range(9): x, y = .04 + i % 5 * .19, .07 + i // 5 * .45; w_ = R.uniform(.12, .16); c.rect(x, y, x + w_, y + R.uniform(.26, .36), R.choice(["f1f0ec", "f3dd92", "e9e2d2", "bcd9de"])); c.lines(x + .015, y + .06, x + w_ - .015, 6, .032, "6a6a6a", .004, i); c.disc(x + w_ / 2, y + .02, .009, "b8262b")
put("corkboard", c)
# book, record and file rows (u repeats well)
c = C(512, 128, "26272a"); x = 0
while x < 1: w_ = R.uniform(.012, .03); hh = R.uniform(.02, .2); q = R.choice(["8c1a22", "1f3152", "24513a", "e4dfd2", "c8a270", "6a4a92", "e79a2a", "1f7f83", "3a3c40", "b8262b"]); c.rect(x, hh, x + w_ - .001, 1, q); c.rect(x + w_ * .2, hh + .2, x + w_ * .8, hh + .3, mix(q, "ffffff", .5)); x += w_
put("spines", c)
c = C(300, 300, "d9c9a0"); c.disc(.5, .5, .42, "b8262b"); c.disc(.5, .5, .33, "d9c9a0"); c.text("Nonna", .5, .42, .2, "b8262b", "script", .6); c.text("PIZZA", .5, .6, .12, "1f5f3a", "black", .5); put("pizzabox", c)
c = C(256, 256, "c98a3f"); c.disc(.5, .5, .47, "b8742c"); c.disc(.5, .5, .42, "f0b840"); [c.disc(.5 + .34 * math.sqrt(R.random()) * math.cos(a), .5 + .34 * math.sqrt(R.random()) * math.sin(a), R.uniform(.02, .05), R.choice(["f7d46a", "e59a2a", "d9601f"])) for a in np.linspace(0, 40, 60)]; [c.disc(.5 + r * math.cos(a), .5 + r * math.sin(a), .055, "a82420") for a, r in [(i * .9, .3) for i in range(7)] + [(i * 2.1, .13) for i in range(3)]]; [c.disc(.5 + .33 * math.cos(i * 2.4) * (i % 5) / 5, .5 + .33 * math.sin(i * 2.4) * (i % 5) / 5, .018, "3f7a2a") for i in range(18)]; put("pizza", c)
c = C(200, 200, "d6a45c"); [c.line([(x / 6, 0), (x / 6, 1)], "b57f38", .02) for x in range(7)]; [c.line([(0, x / 6), (1, x / 6)], "b57f38", .02) for x in range(7)]; [c.disc(R.random(), R.random(), .02, "7a1f3a") for _ in range(14)]; put("pie", c)
c = C(128, 256, "101216"); c.rect(.04, .02, .96, .98, "1a1c22", .1); c.rect(.09, .05, .91, .95, "2f6fd0", .07); put("phone_dark", c)
for i, (a, b, t) in enumerate([("ffffff", "2a64c0", "Nube 7"), ("17181a", "ef5fa0", "Nube Pro"), ("a6d8bf", "1f7f83", "Coral S")]): c = C(100, 180, a); c.rect(.25, .16, .75, .66, "101216", .06); c.rect(.28, .185, .72, .635, b, .04); c.disc(.5, .4, .12, mix(b, "ffffff", .5)); c.text(t, .5, .8, .07, "17181a" if i != 1 else "ffffff", "bold"); put(f"phonebox_{i + 1}", c)

# ------------------------------------------------------------------ cloth (tileable enough for shirts, dresses, curtains, towels)
def cloth(name, bg, f_): c = C(180, 180, bg); f_(c); put(name, c)
def flower(c, x, y, r, a, b): [c.disc(x + r * .62 * math.cos(i * 1.2566), y + r * .62 * math.sin(i * 1.2566), r * .5, a) for i in range(5)]; c.disc(x, y, r * .3, b)
WR = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]                        # drawn nine times: the edges fit together
def floral(a, b, l): return lambda c: ([c.poly([(x + dx, y + dy), (x + dx + .1 * math.cos(q), y + dy + .1 * math.sin(q)), (x + dx + .2 * math.cos(q + .3), y + dy + .2 * math.sin(q + .3)), (x + dx + .1 * math.cos(q + .7), y + dy + .1 * math.sin(q + .7))], l) for x, y, q in [(R.random(), R.random(), R.uniform(0, 6)) for _ in range(20)] for dx, dy in WR], [flower(c, x + dx, y + dy, r, a, b) for x, y, r in [(R.random(), R.random(), R.uniform(.08, .13)) for _ in range(11)] for dx, dy in WR])
def stripes(cols, vert=True, n=10): return lambda c: [(c.rect(i / n, 0, (i + .5) / n, 1, cols[i % len(cols)]) if vert else c.rect(0, i / n, 1, (i + .5) / n, cols[i % len(cols)])) for i in range(n)]
for q in [("cl_floral_1", "1f7f83", floral("f7d9c8", "f2c22e", "24513a")), ("cl_floral_2", "f3ead6", floral("ea7a5f", "f2c22e", "4f7a37")), ("cl_floral_3", "1f3152", floral("ee9db0", "ffffff", "1f7f83")), ("cl_floral_4", "f2b83a", floral("ffffff", "ea7a5f", "24513a")), ("cl_stripe_1", "f1f0ec", stripes(["2a64a8"])), ("cl_stripe_2", "f1f0ec", stripes(["ea7a5f", "f2c22e"], False, 8)), ("cl_stripe_3", "f3ead6", stripes(["1f7f83"], False, 14)),
          ("cl_dots", "ee9db0", lambda c: [c.disc((i % 8 + (i // 8 % 2) * .5) / 8, i // 8 / 8 + .06, .025, "ffffff") for i in range(64)]), ("cl_palms", "a6d8bf", lambda c: [c.palm(.12 + i % 3 * .34, .42 + i // 3 * .5, .3, "1f5f4a") for i in range(6)]), ("cl_check", "f1f0ec", lambda c: [c.rect(i % 8 / 8, i // 8 / 8, i % 8 / 8 + .125, i // 8 / 8 + .125, ["b8262b", "e59a9a"][(i // 8) % 2 == 1]) for i in range(64) if (i + i // 8) % 2 == 0]),
          ("cl_denim", "3d5675", lambda c: [c.line([(i / 60, 0), (i / 60, 1)], mix("3d5675", R.choice(["ffffff", "000000"]), R.uniform(0, .16)), .008) for i in range(60)]), ("cl_linen", "e6dcc6", lambda c: [c.line([(0, i / 60), (1, i / 60)], mix("e6dcc6", R.choice(["ffffff", "8a7a5a"]), R.uniform(0, .2)), .008) for i in range(60)]), ("cl_curtain", "8c1a22", lambda c: [c.rect(i / 9, 0, (i + .5) / 9, 1, "a3252c") for i in range(9)]), ("cl_lace", "f4efe2", lambda c: [c.disc((i % 12 + .5) / 12, (i // 12 + .5) / 12, .022, "d9d2c0") for i in range(144)])]: cloth(*q)
c = C(400, 300, "3a5a8a"); c.frame(.05, .06, .95, .94, "e9dfc4", .025); c.frame(.1, .13, .9, .87, "c2343a", .015); [flower(c, .5 + .28 * math.cos(i * .785), .5 + .25 * math.sin(i * .785), .055, "e9dfc4", "c2343a") for i in range(8)]; c.disc(.5, .5, .12, "c2343a"); c.disc(.5, .5, .08, "e9dfc4"); put("rug", c)
c = C(300, 180, "26272a"); [c.line([(i / 40, 0), (i / 40, 1)], "303236", .004) for i in range(40)]; c.text("WELCOME", .5, .5, .26, "8a8c90", "black", .8); put("mat", c)

# ------------------------------------------------------------------ worn paint and wood, stretched over single parts (replaces many small materials)
def worn(name, col, w=112, streak=.045, fine=.02, chips=.0, chip="8a7a6a", seed=1):
    r = np.random.default_rng(seed + sum(map(ord, name))); n = lambda a, b: np.asarray(Image.fromarray((r.random((b, a)) * 255).astype(np.uint8)).resize((w, w), Image.BICUBIC)).astype(np.float32) / 255 - .5
    v = 1 + streak * n(22, 3) * 2 + .13 * n(5, 5) + fine * 2 * n(w, w); v *= 1 - .10 * np.clip(np.linspace(-.6, 1, w), 0, 1)[:, None]**2; a = np.array(rgb(col), np.float32)[None, None] * v[..., None]
    if chips: m = (n(30, 30) + .5 * n(60, 60) > .62 - chips)[..., None]; a = np.where(m, np.array(rgb(chip), np.float32)[None, None] * v[..., None], a)
    cells[name] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
for n_, h_, c_ in (("grey", "9a9fa3", 0), ("dark", "35383c", 0), ("white", "e6e6e2", 0), ("red", "a5302e", .04), ("blue", "355f8a", .04), ("teal", "2f8286", .04), ("green", "3a6650", .04), ("yellow", "dca82e", .06), ("cream", "e4d6b4", 0), ("galv", "a9b0b4", 0), ("rust", "7d4a2c", 0), ("coral", "e07a60", 0), ("navy", "24365a", 0), ("concrete", "bdb8ae", 0), ("leather", "7a4e34", 0), ("leather_red", "bb2f2d", 0)): worn("m_" + n_, h_, chips=c_)
def grain(name, a, b, w=160):
    r = np.random.default_rng(5); x = np.linspace(0, 1, w); y = x[:, None]; n = np.asarray(Image.fromarray((r.random((40, 5)) * 255).astype(np.uint8)).resize((w, w), Image.BICUBIC)).astype(np.float32) / 255; g = .5 + .5 * np.sin((y * 9 + n * 3.2) * 6.28); g = (g * .5 + .5 * np.asarray(Image.fromarray((r.random((w, 8)) * 255).astype(np.uint8)).resize((w, w), Image.BICUBIC)) / 255)[..., None]
    cells[name] = Image.fromarray(np.clip(np.array(rgb(a), np.float32) * (1 - g) + np.array(rgb(b), np.float32) * g, 0, 255).astype(np.uint8))
grain("m_wood", "8a5a34", "b98554"); grain("m_wood_dark", "3c2618", "5e3d28"); grain("m_wood_light", "c9a673", "e0c698")

# ------------------------------------------------------------------ later additions (names with z_)
c = C(300, 200, "24282c"); c.frame(0, 0, 1, 1, "8a5a2a", .03); c.text("TODAY", .5, .15, .13, "f2d338", "hand"); c.text("blue pickup   brakes", .5, .36, .085, "f1f0ec", "hand"); c.text("Aurora GT   clutch", .5, .52, .085, "f1f0ec", "hand"); c.text("taxi 12   everything", .5, .68, .085, "f7c0c8", "hand"); c.text("Crane?  NOT FOR SALE", .5, .86, .085, "ff6a5a", "hand"); put("z_board", c)
for b in [("z_auto_1", "VELOX", "motor oil 10W-40", "b8262b", "7a1418", "f2c22e", "wave", "ital"), ("z_auto_2", "FILTRO", "oil filter", "f1f0ec", "b5c4cc", "e2701f", "stripe", "black", 200, 280, "1 pc", "1f3152"), ("z_auto_3", "CHISPA", "spark plugs", "1f3152", "0f1a30", "f2c22e", "rays", "impact", 200, 280, "4 pcs"), ("z_auto_4", "FRENO", "brake pads", "f2b01c", "c9791a", "17181a", "stripe", "black", 200, 280, "2 pcs"), ("z_auto_5", "Brillo!", "car wax", "2f8f9a", "17606f", "f7f3ea", "sun", "script", 200, 280, "300 ml")]: box(*b)

# ------------------------------------------------------------------ pack the atlas
def pack(cells, size, out, extra):
    W, H = size; im = Image.new("RGB", (W, H), (120, 120, 120)); uv = {}; x = y = rowh = 0; g = 6
    for n, c in sorted(cells.items(), key=lambda q: (q[0][:2] == "z_", -q[1].size[1], q[0])):                       # z_ cells were added later: always at the end, so that the older ones keep their place
        w, h = c.size
        if x + w + 2 * g > W: x, y, rowh = 0, y + rowh, 0
        assert y + h + 2 * g <= H, f"atlas full at {n}"
        a = np.pad(np.asarray(c), ((g, g), (g, g), (0, 0)), mode="edge"); im.paste(Image.fromarray(a), (x, y)); uv[n] = [(x + g + 1) / W, 1 - (y + g + h - 1) / H, (x + g + w - 1) / W, 1 - (y + g + 1) / H]; x += w + 2 * g; rowh = max(rowh, h + 2 * g)
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out); print(out, size, "used", round((y + rowh) / H, 2), len(uv), "cells"); extra.update(uv); return im


ALL = dict(print={}, lit={}); T_ = ROOT + "/SourceArt/ComfyUI/textures/"; pack(cells, (4096, 4096), T_ + "svc_atlas.png", ALL["print"])

# ------------------------------------------------------------------ lit pictures
cells = {}
def menu(name, title, items, bg="1c1d22", tc="f2c22e", w=420, h=280, pic=None):
    c = C(w, h, bg); c.rect(0, 0, 1, .17, mix(bg, "ffffff", .1)); c.text(title, .5, .085, .1, tc, "black"); n = len(items); x1 = .95 if not pic else .6
    for i, (a, b) in enumerate(items): y = .26 + i * .7 / n; c.text(a, .05, y, .06, "f4f0e6" if sum(rgb(bg)) < 380 else "26383a", "round", x1 - .25, "lm"); c.text(b, x1, y, .06, tc, "bold", .16, "rm"); c.line([(.05, y + .045), (x1, y + .045)], mix(bg, "ffffff", .2), .002)
    if pic: pic(c)
    put(name, c)


def burger(c): c.disc(.79, .5, .13, "d99a4a", .1); c.rect(.66, .52, .92, .58, "4f8a3a", .02); c.rect(.665, .575, .915, .64, "5a2f1c", .02); c.rect(.66, .63, .92, .66, "f2c22e"); c.rect(.665, .66, .915, .74, "c98a3f", .03)
def shake(c): c.poly([(.7, .4), (.88, .4), (.84, .85), (.74, .85)], "f3b8c4"); c.disc(.79, .38, .1, "fdfdf8", .05); c.disc(.79, .3, .025, "c2281f"); c.line([(.82, .36), (.87, .22)], "c2281f", .012)
def slice_(c): c.poly([(.66, .35), (.94, .38), (.78, .85)], "f2c04a"); c.line([(.65, .34), (.95, .37)], "b8742c", .04); [c.disc(x, y, .025, "b8262b") for x, y in ((.75, .46), (.84, .5), (.78, .63))]
menu("menu_burger", "BURGERS", [("Classic Pelican", "6.50"), ("Bacon Bay", "7.90"), ("Blue Lagoon", "8.20"), ("Veggie Palm", "6.90"), ("Fish Sandwich", "7.40")], pic=burger); menu("menu_break", "BREAKFAST ALL DAY", [("Two eggs, toast", "4.90"), ("Pancake stack", "5.50"), ("Cuban toast", "3.20"), ("Steak + eggs", "9.80"), ("Granola bowl", "4.40"), ("Coffee, refill", "1.90")]); menu("menu_shake", "SHAKES", [("Vanilla", "4.20"), ("Strawberry", "4.20"), ("Key lime", "4.80"), ("Mango", "4.80"), ("Coconut", "4.80")], "3a1420", "ff8fb0", pic=shake)
menu("menu_pizza", "PIZZA", [("Margherita", "9"), ("Pepperoni", "11"), ("Calle Luna", "12"), ("Hot Coral", "13"), ("Four Cheese", "12")], "1f3a2a", "f2d338", pic=slice_); menu("menu_pizza2", "SLICES + DRINKS", [("Cheese slice", "2.50"), ("Pepperoni slice", "3.00"), ("Garlic knots", "4.00"), ("Marea Cola", "1.80"), ("Lemonade", "2.20"), ("Palm Beer", "4.00")], "5a1a18", "f7e2b0"); menu("menu_bakery", "CAFE + BAKERY", [("Espresso", "1.80"), ("Cafe con leche", "2.60"), ("Guava pastry", "2.20"), ("Croissant", "2.40"), ("Cuban sandwich", "6.50")], "3a2418", "f3dd92")
menu("menu_wash", "WASH + DRY", [("Small 8 kg", "3.50"), ("Big 14 kg", "5.50"), ("Dryer 10 min", "1.00"), ("Soap", "0.75"), ("Fold for me", "6.00")], "e9f5f7", "1f7fc0")
def scr(name, bg, f_, w=256, h=160): c = C(w, h, bg); f_(c); put(name, c)
def s_desk(c): c.rect(0, 0, 1, .09, "d9e2ea"); c.rect(.03, .15, .3, .92, "f7f9fb", .01); [c.rect(.05, .2 + i * .085, .28, .25 + i * .085, "bcd3ea" if i != 2 else "2a64c0", .005) for i in range(8)]; c.rect(.33, .15, .97, .92, "ffffff", .01); c.lines(.36, .22, .93, 9, .05, "8a96a4", .005); c.rect(.36, .7, .6, .86, "f2b83a", .01); c.rect(.64, .7, .9, .86, "3f9a6a", .01)
def s_till(c): [c.rect(.03 + i % 5 * .125, .06 + i // 5 * .23, .14 + i % 5 * .125, .26 + i // 5 * .23, ["f2b83a", "ea7a5f", "5cbfc4", "a6d8bf", "ee9db0", "8ec3e4", "f3dd92"][i % 7], .01) for i in range(20)]; c.rect(.68, .06, .97, .7, "ffffff", .01); c.lines(.7, .14, .95, 8, .06, "555555", .005); c.rect(.68, .76, .97, .94, "3f9a4a", .01); c.text("29.40", .825, .85, .1, "ffffff", "black", .2)
def s_diag(c): c.text("ENGINE CHECK", .5, .09, .08, "7fe0a0", "mono"); [c.line([(i / 60 * .9 + .05, y + a * math.sin(i * q)) for i in range(61)], col, .008) for y, a, q, col in ((.32, .08, .7, "39e08a"), (.55, .06, 1.1, "f2c22e"), (.75, .05, .4, "39c0f0"))]; c.text("P0301  MISFIRE CYL 1", .5, .92, .07, "ff6a5a", "mono")
def s_cctv(c): [(c.rect(.01 + i % 2 * .5, .015 + i // 2 * .5, .49 + i % 2 * .5, .485 + i // 2 * .5, ["3a4246", "343a3c", "40403c", "2f383f"][i]), c.poly([(.01 + i % 2 * .5, .485 + i // 2 * .5), (.16 + i % 2 * .5, .25 + i // 2 * .5), (.34 + i % 2 * .5, .25 + i // 2 * .5), (.49 + i % 2 * .5, .485 + i // 2 * .5)], "6a7478"), c.text(f"CAM {i + 1}", .09 + i % 2 * .5, .06 + i // 2 * .5, .05, "d9f0d9", "mono", .15)) for i in range(4)]
def s_city(c): p_map(c); c.disc(.4, .4, .03, "2a64ff"); c.disc(.62, .66, .03, "ff3340")
def s_xray(c): c.rect(0, 0, 1, 1, "0f1a22"); [c.line([(.5 - .2 * math.sin(a), .2 + i * .09), (.5, .23 + i * .09), (.5 + .2 * math.sin(a), .2 + i * .09)], "9fc7d9", .015) for i, a in enumerate(np.linspace(.6, 2.2, 7))]; c.line([(.5, .1), (.5, .9)], "cfe6f0", .03)
def s_tv(c): c.grad("ff9a5a", "7a3a8a", 0, .6); c.sun(.5, .45, .14, "ffe9a0", 4, "e07a6a"); c.wave(.6, .01, "1f5a7a", 3); c.palm(.18, .72, .5, "0a1a24"); c.rect(0, .84, 1, 1, "b8262b"); c.text("VELA NEWS  LIVE", .28, .92, .08, "ffffff", "black", .5)
def s_atmq(c): c.rect(0, 0, 1, 1, "0f3a7a"); c.text("QUEUE", .5, .22, .16, "bcd9f7", "bold"); c.text("A 047", .5, .62, .42, "ffffff", "black")
for n, bg, f_ in (("s_desk", "2f5f8f", s_desk), ("s_till", "26303a", s_till), ("s_diag", "0c1512", s_diag), ("s_cctv", "101214", s_cctv), ("s_city", "101a2a", s_city), ("s_xray", "0f1a22", s_xray), ("s_tv", "101010", s_tv), ("s_queue", "0f3a7a", s_atmq)): scr(n, bg, f_)
def wall(name, bg, f_, w=256, h=256): scr(name, bg, f_, w, h)
wall("l_white", "f4f6f4", lambda c: c.grad("ffffff", "e6eef0")); wall("l_warm", "ffe9c4", lambda c: c.grad("fff1d6", "ffd9a0")); wall("l_drinks", "dfeaf0", lambda c: c.grad("ffffff", "c4dbe6"), 64, 64)
scr("n_open_neon", "120a10", lambda c: (c.frame(.04, .08, .96, .92, "39c0ff", .02, .06), c.text("OPEN", .5, .5, .42, "ff4f5a", "round", .8)), 256, 120); scr("n_exit_lit", "0f6a3a", lambda c: (c.text("EXIT", .4, .5, .55, "ffffff", "black", .6), c.poly([(.78, .3), (.92, .5), (.78, .7)], "ffffff")), 200, 80)
for i, (a, b) in enumerate((("39d0d8", "f7f3ea"), ("6a3fd0", "ff8fc0"), ("ff8a2b", "ffe08a"), ("0f2f5c", "39e08a"))): c = C(90, 180, a); c.grad(a, b); c.text("10:47", .5, .16, .09, "ffffff", "reg"); [c.rect(.12 + j % 3 * .28, .5 + j // 3 * .16, .32 + j % 3 * .28, .6 + j // 3 * .16, mix(["ff5f5f", "f2c22e", "39c07a", "2a64ff"][j % 4], "ffffff", .15), .04) for j in range(9)]; put(f"phone_{i + 1}", c)
ALL["lit"] = {}; pack(cells, (2048, 2048), ROOT + "/SourceArt/ComfyUI/signs/svc_lit.png", ALL["lit"])
json.dump(ALL, open(HERE + "/atlas.json", "w"), indent=0)


# ------------------------------------------------------------------ painted walls
def weather(im, seed, amt=.5):
    a = np.asarray(im).astype(np.float32); r = np.random.default_rng(seed); h, w = a.shape[:2]
    def noise(sx, sy): n = r.random((max(2, h // sy), max(2, w // sx))).astype(np.float32); return np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255
    big, streak, fine = noise(220, 160), noise(10, 300), noise(5, 5); wear = np.clip((big * .55 + fine * .45 - .60) * 7, 0, 1)[..., None] * amt; base = np.array([176, 172, 164], np.float32)
    a = a * (.86 + .2 * big[..., None]) * (1 - .22 * np.clip(streak - .5, 0, 1)[..., None]); a = a * (1 - wear) + base * wear; return Image.fromarray(np.clip(a + r.normal(0, 3, a.shape), 0, 255).astype(np.uint8))


c = C(2048, 900, "f2a05a"); c.grad("5a3a7a", "f2784f", 0, .45); c.grad("f2784f", "f9cf7a", .45, .72); c.rays(.5, .66, .9, 26, "f59a62"); c.sun(.5, .62, .17, "fff0c4", 7, "f7a860")           # harbour sunset with a leaping marlin
for y, a, h_, n, ph in ((.7, .012, "1f8f96", 5, 0), (.77, .018, "17707f", 4, .3), (.85, .022, "0f5368", 5, .6), (.93, .02, "0a3a50", 4, .1)): c.wave(y, a, h_, n, ph); c.line([(i / 80, y + a * math.sin(2 * math.pi * (i / 80 * n + ph))) for i in range(81)], "bfe6e0", .0022)
A = 2048 / 900; M_ = [(-.36, -.012), (-.24, -.018), (-.17, -.03), (-.12, -.043), (-.085, -.05), (-.07, -.115), (-.04, -.135), (-.01, -.105), (.03, -.085), (.08, -.068), (.13, -.048), (.18, -.028), (.215, -.018), (.27, -.09), (.255, -.01), (.275, .075), (.215, .008), (.16, .02), (.125, .05), (.105, .028), (.03, .04), (-.05, .045), (-.055, .095), (-.09, .045), (-.14, .03), (-.19, .008), (-.24, -.002)]
def turned(P, ox, oy, a, s_): return [(ox + (x * math.cos(a) - y * math.sin(a)) * s_, oy + (x * math.sin(a) + y * math.cos(a)) * s_ * A) for x, y in P]
S_ = 1.05; c.poly(turned(M_, .56, .4, .5, S_), "12324e"); c.poly(turned([(-.2, .004), (-.14, .0), (-.05, .008), (.06, .0), (.16, -.008), (.2, -.006), (.16, .012), (.1, .025), (.03, .036), (-.05, .041), (-.09, .041), (-.14, .027)], .56, .4, .5, S_), "cfe0e4"); [c.line(turned([(x, -.055 + abs(x) * .18), (x + .012, -.005)], .56, .4, .5, S_), "3a7fae", .004) for x in np.linspace(-.06, .14, 9)]
c.disc(*turned([(-.135, -.012)], .56, .4, .5, S_)[0], .0075, "f2d338"); c.disc(*turned([(-.135, -.012)], .56, .4, .5, S_)[0], .0038, "101010")
for i in range(40): c.disc(.69 + R.gauss(0, .06), .72 - abs(R.gauss(0, .05)), R.uniform(.0015, .005), "e6f7f4")
for x, h_, l in ((.06, .62, .25), (.13, .45, .1), (.93, .66, -.22), (.86, .45, -.1)): c.palm(x, .98, h_, "14202e", l, 9)
c.text("Santa Vela", .19, .2, .17, "fff3dc", "script", .3, stroke=.03, sc="5a2a5a"); weather(c.im.resize((2048, 900), Image.LANCZOS), 3).save(T_ + "svc_mural_a.png")

c = C(1536, 900, "2f9aa0"); c.grad("8fd6d2", "2f9aa0"); [c.poly([(0, .1 + i * .16), (1, .02 + i * .16), (1, .08 + i * .16), (0, .16 + i * .16)], mix("8fd6d2", "ffffff", .35)) for i in range(2)]; c.sun(.76, .36, .19, "f7d46a"); c.disc(.76, .36, .15, "ef7a5f")                      # flamingo and flowers
A = 1536 / 900; neck = [(.36, .56), (.30, .44), (.33, .32), (.40, .26), (.40, .17), (.345, .13), (.30, .17)]; fine = []
for i in range(len(neck) - 1): p0, p1, p2, p3 = neck[max(0, i - 1)], neck[i], neck[i + 1], neck[min(len(neck) - 1, i + 2)]; fine += [tuple(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t**3) for a, b, d, e in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, 14)]
c.disc(.46, .58, .13, "ee7f9a", .085); c.poly([(.5, .5), (.66, .56), (.58, .68), (.44, .68)], "d95f86"); [c.poly([(.47 + i * .035, .54 + i * .01), (.6 + i * .02, .57 + i * .03), (.46 + i * .03, .62 + i * .015)], ["f7a6b8", "e8708f", "c94f78"][i]) for i in range(3)]
[c.disc(x, y, .021 - .006 * i / len(fine), "ee7f9a") for i, (x, y) in enumerate(fine)]; c.disc(.325, .15, .03, "ee7f9a"); c.poly([(.305, .125), (.255, .19), (.262, .27), (.30, .2)], "f7ead6"); c.poly([(.262, .21), (.262, .275), (.285, .225)], "17181a"); c.disc(.325, .14, .006, "17181a"); c.line([(.45, .66), (.46, .82), (.44, .97)], "d95f86", .009); c.line([(.5, .66), (.56, .78), (.47, .82)], "d95f86", .009)
c.wave(.9, .012, "17707f", 4)
for x, y, r, a, b in ((.08, .8, .06, "ef7a5f", "f7d46a"), (.18, .9, .05, "f7ead6", "ef7a5f"), (.86, .82, .065, "ee9db0", "f7d46a"), (.95, .68, .045, "f7d46a", "ef7a5f"), (.74, .92, .045, "f7ead6", "d95f86"), (.03, .6, .04, "ee9db0", "f7ead6")):
    for q in range(6): c.poly([(x, y), (x + r * 1.7 * math.cos(q), y + r * 1.7 * A * math.sin(q)), (x + r * 1.9 * math.cos(q + .35), y + r * 1.9 * A * math.sin(q + .35))], "1f5f4a")
    for q in range(5): X, Y = x + r * .6 * math.cos(q * 1.2566), y + r * .6 * A * math.sin(q * 1.2566); c.disc(X, Y, r * .48, a)
    c.disc(x, y, r * .3, b)
weather(c.im.resize((1536, 900), Image.LANCZOS), 5, .35).save(T_ + "svc_mural_b.png")

c = C(2048, 820, "123a5a"); c.grad("0f2f55", "1f7f8f"); A = 2048 / 820                       # octopus with cargo in its arms
for i in range(16): x = R.uniform(0, 1); c.poly([(x, 0), (x + R.uniform(.01, .05), 0), (x + R.uniform(-.05, .12), 1), (x - R.uniform(.0, .08), 1)], mix("1f6f8f", "0f2f55", R.random()))
def arm(P, r0, r1, col, suck):
    pts = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]; pts += [tuple(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t**3) for a, b, d, e in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, 26)]
    n = len(pts)
    for i, (x, y) in enumerate(pts): c.disc(x, y, r0 + (r1 - r0) * i / n + .0028, "5a1f2a")
    for i, (x, y) in enumerate(pts): c.disc(x, y, r0 + (r1 - r0) * i / n, col)
    for i in range(4, n - 2, 7): (x, y), (u, v) = pts[i], pts[i + 1]; L = math.hypot(u - x, (v - y) / A) + 1e-9; r = r0 + (r1 - r0) * i / n; nx, ny = -(v - y) / A / L, (u - x) / L; c.disc(x + nx * r * .55, y + ny * r * .55 * A, r * .3, suck); c.disc(x + nx * r * .55, y + ny * r * .55 * A, r * .14, col)
for P, a, b in (([(.44, .62), (.3, .78), (.16, .72), (.1, .5), (.17, .34), (.23, .42), (.2, .5)], .03, .008), ([(.56, .62), (.7, .8), (.84, .76), (.91, .55), (.85, .36), (.78, .42), (.81, .5)], .03, .008), ([(.46, .66), (.36, .92), (.22, .95), (.12, .88), (.05, .95)], .028, .008), ([(.54, .66), (.64, .93), (.78, .95), (.88, .87), (.96, .95)], .028, .008), ([(.44, .55), (.34, .5), (.3, .3), (.36, .16), (.4, .22)], .024, .007), ([(.56, .55), (.66, .5), (.7, .3), (.64, .14), (.6, .2)], .024, .007)): arm(P, a, b, "ef6f5a", "f7d0b0")
for x, y, w_, h_, q, t in ((.155, .5, .085, .2, "f0b030", "9"), (.8, .5, .09, .2, "5cbfc4", "SV"), (.375, .2, .06, .15, "f3e4c3", "FISH"), (.625, .18, .06, .15, "c98a4a", "RUM")): c.rect(x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2, mix(q, "000000", .45)); c.rect(x - w_ / 2 + .003, y - h_ / 2 + .007, x + w_ / 2 - .003, y + h_ / 2 - .007, q); [c.line([(x - w_ / 2 + w_ * j / 5, y - h_ / 2 + .01), (x - w_ / 2 + w_ * j / 5, y + h_ / 2 - .01)], mix(q, "000000", .2), .0016) for j in range(1, 5)]; c.text(t, x, y, h_ * .3, "1f2f45", "impact", w_ * .7)
for r, col in ((.125, "5a1f2a"), (.121, "ef6f5a")): c.disc(.5, .4, r, col, r * 1.02); c.poly([(.5 - r * .8, .5), (.5 + r * .8, .5), (.5 + r * .62, .74), (.5 - r * .62, .74)], col)
c.disc(.5, .74, .062, "5a1f2a", .036); c.disc(.5, .735, .06, "ef6f5a", .034); c.rect(.44, .6, .56, .74, "ef6f5a"); c.disc(.46, .3, .05, "f58f78", .035)
[c.disc(.5 + s * .045, .52, .03, "fbf3dc", .034) for s in (-1, 1)]; [c.disc(.5 + s * .045 + .005, .53, .014, "14202e", .02) for s in (-1, 1)]; [c.disc(.5 + s * .045 + .01, .515, .005, "ffffff") for s in (-1, 1)]; [c.line([(.5 + s * .015, .44), (.5 + s * .078, .47)], "5a1f2a", .006) for s in (1,)]
for i in range(34): x, y = R.uniform(0, 1), R.uniform(0, .95); c.disc(x, y, R.uniform(.002, .007), "8fd6d2")
weather(c.im.resize((2048, 820), Image.LANCZOS), 11, .4).save(T_ + "svc_mural_c.png")
