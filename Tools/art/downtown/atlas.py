"""Draws the clutter picture of team downtown: colour swatches (top rows) and small pictures (goods, posters, notices, meters ...), so that hundreds of
small things on balconies and behind shop windows need only ONE material ("Clutter_Downtown").
Run: . Tools/env.sh; $PY Tools/art/downtown/atlas.py   -> SourceArt/ComfyUI/textures/downtown_clutter.png + Tools/art/downtown/atlas.json"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); F = UE_ROOT + "/Engine/Content/Slate/Fonts/"
N = 4096; R = random.Random(12); im = Image.new("RGB", (N, N), "#888888"); rect = {}
font = lambda s, f="Bold": ImageFont.truetype(F + f"Roboto-{f}.ttf", int(s))

SW = dict(white="f1efe9", cream="ecdfc0", ivory="ddd3bd", grey="8d8f91", lgrey="bfc1c2", dgrey="4a4c50", black="1c1d20", char="303338", red="b8302f", brick="9c4a35", coral="ec7a62", orange="e07b2c", amber="e2a63a", yellow="ecc548", lemon="f2e08a",
          green="3f7d4f", dgreen="28533a", olive="6d7437", lime="9dbb4e", mint="a5d8bf", teal="2b8086", aqua="6cc5c8", sky="8fc3e4", blue="2f66a6", navy="22365c", purple="6a4b8f", lilac="b9a2d4", pink="ee94a8", rose="d25f7f", magenta="b83c78",
          brown="6b4a33", dbrown="3f2c20", tan="b98d5e", wood="a4744a", dwood="6f4a31", sand="d5bf95", terra="b9623f", terra2="9c5236", skin="b98566", clay="c98f6b",
          leaf1="3f6b2e", leaf2="55823a", leaf3="2f5527", leaf4="6f9845", leaf5="87a552", leaf6="4a7a55", leafy="b7b04b", leafd="24421f", soil="3b2b20", bark="6e5a45", steel="9aa0a5", rust="8a4b2a", chrome="c9ced2", glassd="26323a", glassb="5d7f91",
          paint1="4a7fb5", paint2="c94f4f", paint3="e8b84a", paint4="4f9d74", denim="46608a", khaki="a8996e", bottle="1f5a3c", wine="6d1f2e", plum="4b2a47", peach="f3b58d", turq="35a6a0", bronze="7a5a3a", gold="b98d3e", concrete="a9a7a0", tar="2a2a2b")
C = 128
for i, (n, c) in enumerate(SW.items()):
    x, y = i % 32 * C, i // 32 * C; im.paste("#" + c, (x, y, x + C, y + C)); rect[n] = [(x + C / 2) / N, 1 - (y + C / 2) / N]
cur = [0, 3 * C, 0]


def pic(name, w, h, fn):
    if cur[0] + w + 8 > N: cur[0] = 0; cur[1] += cur[2] + 8; cur[2] = 0
    p = Image.new("RGB", (w, h), "#cccccc"); d = ImageDraw.Draw(p); r = fn(p, d, w, h); p = r or p; x, y = cur[0] + 4, cur[1] + 4; assert y + h < N, name
    im.paste(p.resize((w + 8, h + 8)), (x - 4, y - 4)); im.paste(p, (x, y)); rect["i:" + name] = [x / N, 1 - (y + h) / N, (x + w) / N, 1 - y / N]; cur[0] += w + 8; cur[2] = max(cur[2], h)


def text(d, xy, s, size, fill, f="Bold", a="mm", fit=None):
    ft = font(size, f)
    while fit and ft.getlength(max(s.split("\n"), key=len)) > fit: size *= .93; ft = font(size, f)
    d.text(xy, s, font=ft, fill=fill, anchor=a, align="center")


col = lambda *k: "#" + SW[R.choice(k or list(SW)[:44])]
shade = lambda c, f: "#%02x%02x%02x" % tuple(max(0, min(255, int(int(c[1 + i:3 + i], 16) * f))) for i in (0, 2, 4))


def books(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#2a211b"); x = 4
    while x < w - 20:
        b = R.randint(14, 38); t = R.randint(int(h * .55), int(h * .93)); c = col(); d.rectangle((x, h - t, x + b, h), fill=c); d.rectangle((x, h - t, x + 3, h), fill=shade(c, 1.2)); d.rectangle((x + b - 3, h - t, x + b, h), fill=shade(c, .6))
        d.rectangle((x + 4, h - t * .8, x + b - 4, h - t * .72), fill=shade(c, 1.6)); d.rectangle((x + b * .4, h - t * .6, x + b * .55, h - t * .2), fill=shade(c, 1.5)); x += b + 1 + (R.random() < .1) * 20


def shelves(rows, bottle):
    def f(p, d, w, h):
        d.rectangle((0, 0, w, h), fill="#241d1a"); H = h / rows
        for r in range(rows):
            y = int((r + 1) * H - 14); x = 4
            while x < w - 30:
                c = col(); n = R.randint(2, 5); b = R.randint(22, 34) if bottle else R.randint(34, 70); t = R.randint(int(H * .6), int(H * .82))
                for _ in range(n):
                    if x > w - b - 4: break
                    if bottle:
                        d.rounded_rectangle((x, y - t * .68, x + b, y), 6, fill=c); d.rectangle((x + b * .33, y - t, x + b * .67, y - t * .6), fill=shade(c, .85)); d.rectangle((x + b * .3, y - t, x + b * .7, y - t * .92), fill=col()); d.rectangle((x + 2, y - t * .5, x + b - 2, y - t * .2), fill="#efe8d8"); d.rectangle((x + 3, y - t * .66, x + 6, y - 4), fill=shade(c, 1.5))
                    else:
                        d.rounded_rectangle((x, y - t, x + b, y), 5, fill=c); d.ellipse((x + b * .15, y - t * .75, x + b * .85, y - t * .3), fill=shade(c, 1.45)); d.rectangle((x + 3, y - t * .22, x + b - 3, y - t * .1), fill="#f2ecdd"); d.rectangle((x + b - 4, y - t, x + b, y), fill=shade(c, .65))
                    x += b + 3
                x += R.randint(4, 14)
            d.rectangle((0, y, w, y + 14), fill="#8a6a4a"); d.rectangle((0, y, w, y + 3), fill="#c39c70")
            for q in range(20, w, 90): d.rectangle((q, y + 3, q + 34, y + 13), fill="#f5f0df")
    return f


def bread(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#33261c")
    for r in range(3):
        y = (r + 1) * h // 3 - 16; x = 10
        while x < w - 60:
            b = R.choice((46, 60, 90, 120)); t = R.randint(34, 58); c = R.choice(("#b8752f", "#a5622a", "#c98b45", "#8c4f24", "#d9a55c")); d.ellipse((x, y - t, x + b, y + 6), fill=shade(c, .7)); d.ellipse((x + 3, y - t, x + b - 3, y - 4), fill=c); d.ellipse((x + b * .2, y - t + 4, x + b * .6, y - t * .55), fill=shade(c, 1.3))
            for q in range(int(b // 26)): d.line((x + 14 + q * 24, y - t * .8, x + 22 + q * 24, y - t * .35), fill="#f0d6a4", width=4)
            x += b + R.randint(3, 12)
        d.rectangle((0, y, w, y + 14), fill="#a57a4c"); d.rectangle((0, y, w, y + 3), fill="#d9b083")


def cloth(c, warm=.25, folds=11):
    def f(p, d, w, h):
        x = np.arange(w) / w; b = 1 - warm + warm * np.sin(x * folds * 6.283 + 1.2 * np.sin(x * 17)) * .8 + .06 * np.sin(x * 61); y = 1 - .12 * (np.arange(h) / h); g = (b[None] * y[:, None])[..., None] * np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]); return Image.fromarray(np.clip(g, 0, 255).astype("uint8"))
    return f


def blinds(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#3a3a38")
    for y in range(0, h, 20): d.rectangle((0, y, w, y + 15), fill="#dcd6c6"); d.rectangle((0, y, w, y + 4), fill="#f6f2e6"); d.rectangle((0, y + 13, w, y + 16), fill="#a39c8a")
    for x in (w * .2, w * .8): d.rectangle((x, 0, x + 5, h), fill="#c9c2ae")


def washer(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#dfe2e3"); d.rectangle((0, 0, w, h * .2), fill="#c3c8ca"); d.rectangle((w * .06, h * .05, w * .42, h * .15), fill="#23272b"); text(d, (w * .24, h * .1), "28 MIN", h * .06, "#7fe08a")
    for i in range(4): d.ellipse((w * (.52 + i * .11), h * .07, w * (.52 + i * .11) + h * .06, h * .13), fill=("#d44", "#e8b84a", "#4a9d74", "#4a7fb5")[i])
    c = (w * .5, h * .58); [d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=q) for r, q in ((h * .33, "#9aa1a5"), (h * .3, "#eef0f0"), (h * .25, "#59636b"), (h * .235, "#1d262c"))]
    for i in range(26): a, r = R.random() * 6.28, R.random() * h * .15; x, y = c[0] + math.cos(a) * r, c[1] + h * .05 + math.sin(a) * r * .8; s = R.randint(12, 40); d.ellipse((x - s, y - s * .6, x + s, y + s * .6), fill=shade(col("white", "sky", "rose", "blue", "cream", "teal"), .8))
    d.arc((c[0] - h * .2, c[1] - h * .2, c[0] + h * .2, c[1] + h * .2), 200, 260, fill="#b9d4e0", width=8); d.rectangle((0, h * .95, w, h), fill="#8c9296"); d.rectangle((0, 0, 3, h), fill="#8c9296"); d.rectangle((w - 3, 0, w, h), fill="#8c9296")


def sunset(p, d, w, h, hz=.62, palms=3, sun=(.5, .5)):
    top, mid, low = np.array([70, 40, 110]), np.array([240, 100, 120]), np.array([255, 205, 110]); y = np.linspace(0, 1, h)[:, None]; g = np.where(y < .5, top + (mid - top) * y * 2, mid + (low - mid) * np.clip((y - .5) * 3, 0, 1)); p.paste(Image.fromarray(np.repeat(g[:, None].clip(0, 255).astype("uint8"), w, 1).reshape(h, w, 3)))
    s = h * .13; d.ellipse((w * sun[0] - s, h * sun[1] - s, w * sun[0] + s, h * sun[1] + s), fill="#fff0b8"); d.rectangle((0, h * hz, w, h), fill="#24506e")
    for i in range(26): yy = h * hz + (h * (1 - hz)) * (i / 26)**1.3; b = w * (.03 + .25 * R.random() * i / 26); d.rectangle((w * sun[0] - b, yy, w * sun[0] + b, yy + 3), fill="#f6b377")
    for i in range(palms):
        x = w * (R.random() * .25 + (0 if i % 2 else .74)); t = h * (.18 + .2 * R.random()); d.line([(x + (h - q) * .04 * (1 if i % 2 else -1), q) for q in range(h, int(t), -8)], fill="#1a1424", width=max(5, w // 90))
        tx = x + (h - t) * .04 * (1 if i % 2 else -1)
        for a in range(0, 360, 36): L = h * .17; pts = [(tx + L * q * math.cos(math.radians(a)), t + L * (q * math.sin(math.radians(a)) * .5 + .55 * q * q)) for q in np.linspace(0, 1, 9)]; d.line(pts, fill="#1a1424", width=max(5, w // 100))


def poster(bg, title, sub, kind):
    def f(p, d, w, h):
        d.rectangle((0, 0, w, h), fill=bg)
        if kind == "sun": sunset(p, d, w, h)
        elif kind == "circles": [d.ellipse((x - r, y - r, x + r, y + r), fill=col("coral", "yellow", "teal", "navy", "cream", "rose")) for x, y, r in [(R.random() * w, h * .15 + R.random() * h * .5, R.randint(20, w // 4)) for _ in range(14)]]
        elif kind == "waves": [d.line([(x, h * (.25 + i * .05) + 18 * math.sin(x / 38 + i)) for x in range(0, w + 8, 8)], fill=col("teal", "aqua", "navy", "white", "coral"), width=16) for i in range(10)]
        elif kind == "sail": d.polygon([(w * .5, h * .12), (w * .5, h * .62), (w * .14, h * .62)], fill="#f3eee0"); d.polygon([(w * .54, h * .2), (w * .54, h * .62), (w * .84, h * .62)], fill="#ec7a62"); d.polygon([(w * .1, h * .65), (w * .9, h * .65), (w * .75, h * .73), (w * .24, h * .73)], fill="#22365c")
        elif kind == "stripes": [d.polygon([(w * .5, h * .4), (w * .5 + w * 2 * math.cos(a), h * .4 + w * 2 * math.sin(a)), (w * .5 + w * 2 * math.cos(a + .13), h * .4 + w * 2 * math.sin(a + .13))], fill="#ecc548") for a in np.arange(0, 6.28, .26)]
        d.rectangle((0, h * .76, w, h), fill=shade(bg, .75)); text(d, (w / 2, h * .83), title, h * .085, "#fff6e2", "Black", fit=w * .9); text(d, (w / 2, h * .925), sub, h * .042, "#fff6e2", "Medium", fit=w * .88)
    return f


def note(bg, fg, big, sub="", border=True, f_="Bold"):
    def f(p, d, w, h):
        d.rectangle((0, 0, w, h), fill=bg); border and d.rectangle((w * .03, w * .03, w * .97, h - w * .03), outline=fg, width=max(3, w // 60)); text(d, (w / 2, h * (.42 if sub else .5)), big, h * .5 / (1 + big.count("\n")), fg, f_, fit=w * .84); sub and text(d, (w / 2, h * .8), sub, h * .14, fg, "Medium", fit=w * .86)
    return f


def noparking(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#f1efe9"); d.rectangle((6, 6, w - 6, h - 6), outline="#b8302f", width=6); r = w * .26; c = (w / 2, h * .33); d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline="#b8302f", width=18); text(d, c, "P", r * 1.3, "#1c1d20"); d.line((c[0] - r * .68, c[1] - r * .68, c[0] + r * .68, c[1] + r * .68), fill="#b8302f", width=18)
    text(d, (w / 2, h * .7), "TOW-AWAY\nZONE", h * .1, "#b8302f"); text(d, (w / 2, h * .9), "PROPIEDAD PRIVADA", h * .05, "#1c1d20", fit=w * .85)


def volt(p, d, w, h): d.rectangle((0, 0, w, h), fill="#ecc548"); d.polygon([(w * .55, h * .08), (w * .3, h * .5), (w * .5, h * .5), (w * .42, h * .82), (w * .72, h * .38), (w * .52, h * .38), (w * .66, h * .08)], fill="#1c1d20"); text(d, (w / 2, h * .91), "HIGH VOLTAGE", h * .09, "#1c1d20", fit=w * .9)


def rates(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#1f4f8f"); d.rectangle((w * .04, w * .04, w * .96, h - w * .04), outline="#f1efe9", width=6); text(d, (w * .5, h * .12), "CITY PARKING", h * .07, "#ffffff", "Black", fit=w * .84); y = h * .23
    for a, b in (("30 MIN", "$2"), ("1 HOUR", "$4"), ("2 HOURS", "$7"), ("DAY MAX", "$18"), ("NIGHT 6PM-6AM", "$6"), ("MONTHLY", "ASK")): text(d, (w * .1, y), a, h * .045, "#ffffff", a="lm"); text(d, (w * .9, y), b, h * .06, "#ecc548", "Black", a="rm"); y += h * .095; d.line((w * .1, y - h * .045, w * .9, y - h * .045), fill="#5f8ac0", width=2)
    text(d, (w * .5, h * .87), "PAY AT MACHINE\nBEFORE RETURNING TO CAR", h * .032, "#ffffff", "Medium")


def mail(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#6f757a"); nx, ny = 8, 4
    for i in range(nx):
        for j in range(ny): x, y, a, b = w * i / nx, h * j / ny, w / nx, h / ny; d.rectangle((x + 4, y + 4, x + a - 4, y + b - 4), fill=shade("#c9ced2", .9 + R.random() * .15)); d.rectangle((x + 4, y + 4, x + a - 4, y + 9), fill="#eceff0"); d.rectangle((x + a * .25, y + b * .2, x + a * .75, y + b * .36), fill="#f5f0df"); text(d, (x + a / 2, y + b * .28), str(101 + i + j * 100), b * .13, "#222222"); d.ellipse((x + a * .43, y + b * .6, x + a * .57, y + b * .6 + a * .14), fill="#3a3d40")


def intercom(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#a6abad"); d.rectangle((6, 6, w - 6, h - 6), outline="#6d7274", width=4); d.ellipse((w * .4, h * .05, w * .6, h * .05 + w * .2), fill="#15181a")
    for i in range(6): d.rectangle((w * .2, h * (.19 + i * .012), w * .8, h * (.194 + i * .012)), fill="#33373a")
    for i in range(8): y = h * (.31 + i * .08); d.rectangle((w * .1, y, w * .68, y + h * .055), fill="#f4f1e6"); text(d, (w * .13, y + h * .028), R.choice(("A. RUIZ", "M. LOWE", "K. DIAZ", "J. PARK", "S. ORTEGA", "L. FINCH", "R. COSTA", "T. REYES")), h * .03, "#222222", "Medium", a="lm"); d.ellipse((w * .76, y, w * .76 + h * .05, y + h * .05), fill="#e2e5e6", outline="#5a5f62", width=3)


def meter(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#8d9296"); d.ellipse((w * .1, h * .1, w * .9, h * .9), fill="#5e6468"); d.ellipse((w * .15, h * .15, w * .85, h * .85), fill="#dfe3e2"); d.rectangle((w * .27, h * .34, w * .73, h * .5), fill="#1c2022"); text(d, (w * .5, h * .42), "0%d" % R.randint(1000, 9999), h * .13, "#e8e8e0", "Medium"); text(d, (w / 2, h * .62), "kWh", h * .09, "#333333"); d.rectangle((w * .3, h * .7, w * .7, h * .74), fill="#b8302f")


def elevator(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#a9adb0"); g = np.array(p).astype(float); x = np.arange(w); g *= (1 + .05 * np.sin(x / 3.0) + .12 * np.sin(x / w * 9))[None, :, None]; p.paste(Image.fromarray(g.clip(0, 255).astype("uint8"))); d.rectangle((w / 2 - 2, 0, w / 2 + 2, h), fill="#26282a"); d.rectangle((0, 0, w, 10), fill="#55595c"); d.rectangle((0, 0, 10, h), fill="#6a6f72"); d.rectangle((w - 10, 0, w, h), fill="#6a6f72")


def directory(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#15191e"); text(d, (w / 2, h * .07), "DIRECTORY", h * .055, "#e8c987"); L = ["22  Sky Lounge", "20  Marlow & Quint, Law", "17  Bahía Capital", "14  Costa Design Studio", "11  Orchid Dental", "9   Tideline Media", "7   Verano Travel", "5   Pelícano Insurance", "3   Coral Accounting", "2   Conference Center", "1   Lobby, Café"]
    for i, s in enumerate(L): text(d, (w * .1, h * (.17 + i * .073)), s, h * .036, "#f2ede0", "Regular", a="lm", fit=w * .82)


def listings(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#f3efe4")
    for i in range(4):
        for j in range(2):
            x, y, a, b = w * i / 4 + 8, h * j / 2 + 8, w / 4 - 16, h / 2 - 16; d.rectangle((x, y, x + a, y + b), fill="#ffffff", outline="#cfc8b6", width=2); q = Image.new("RGB", (int(a - 12), int(b * .55)), "#9cc9e6"); e = ImageDraw.Draw(q); W, H = q.size; e.rectangle((0, H * .72, W, H), fill="#7fa65a"); c = col("cream", "pink", "mint", "white", "peach", "sky"); e.rectangle((W * .2, H * .35, W * .8, H * .8), fill=c); e.rectangle((W * .16, H * .29, W * .84, H * .37), fill="#ffffff"); [e.rectangle((W * z, H * .47, W * (z + .1), H * .62), fill="#2f4a5c") for z in (.28, .45, .62)]; p.paste(q, (int(x + 6), int(y + 6)))
            text(d, (x + a / 2, y + b * .72), "$%d.%d00" % (R.randint(180, 960), R.randint(1, 9)), b * .12, "#b8302f"); text(d, (x + a / 2, y + b * .87), "%d BED  %d BATH" % (R.randint(1, 5), R.randint(1, 3)), b * .07, "#333333", "Medium")


def rug(c1, c2, c3):
    def f(p, d, w, h):
        d.rectangle((0, 0, w, h), fill="#" + SW[c1])
        for i, c in enumerate((c2, c1, c3, c2, c1)): m = w * (.04 + i * .035); d.rectangle((m, m, w - m, h - m), fill="#" + SW[c])
        for y in np.arange(.2, .85, .1): d.polygon([(w * .5, h * y - h * .045), (w * .66, h * y), (w * .5, h * y + h * .045), (w * .34, h * y)], fill="#" + SW[c3 if int(y * 10) % 2 else c2])
    return f


def towel(*c):
    def f(p, d, w, h):
        n = 9
        for i in range(n): d.rectangle((0, h * i / n, w, h * (i + 1) / n), fill="#" + SW[c[i % len(c)]])
    return f


def menu(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#1f2a26"); d.rectangle((5, 5, w - 5, h - 5), outline="#8a6a4a", width=10); text(d, (w / 2, h * .1), "CAFÉ", h * .09, "#f3ead2", "Black"); y = h * .22
    for a, b in (("Cortadito", "2.75"), ("Café con leche", "3.50"), ("Cold brew", "4.25"), ("Croissant", "3.00"), ("Pan de coco", "2.50"), ("Tostada", "4.75"), ("Mango juice", "5.00")): text(d, (w * .1, y), a, h * .047, "#f3ead2", "Medium", a="lm"); text(d, (w * .9, y), b, h * .047, "#ecc548", "Medium", a="rm"); y += h * .095
    text(d, (w / 2, h * .92), "HOY: KEY LIME PIE", h * .045, "#ec7a62")


def news(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#e9e4d6"); text(d, (w / 2, h * .08), "SANTA VELA HERALD", h * .07, "#1c1d20", "Black", fit=w * .9); q = Image.new("RGB", (int(w * .86), int(h * .4))); sunset(q, ImageDraw.Draw(q), *q.size); p.paste(q, (int(w * .07), int(h * .17)))
    for i in range(18):
        for x in (.07, .37, .67): d.rectangle((w * x, h * (.62 + i * .02), w * (x + .24 + .02 * R.random()), h * (.628 + i * .02)), fill="#77736a")


def art(k):
    def f(p, d, w, h):
        pal = (("cream", "terra", "teal", "navy", "amber"), ("white", "coral", "sky", "navy", "sand"), ("ivory", "olive", "terra", "char", "peach"))[k]; d.rectangle((0, 0, w, h), fill="#" + SW[pal[0]])
        for i in range(11): x, y, r = R.random() * w, R.random() * h, R.uniform(.1, .32) * w; c = "#" + SW[pal[1 + i % 4]]; (d.pieslice((x - r, y - r, x + r, y + r), (a := R.choice((0, 90, 180, 270))), a + 180, fill=c) if i % 3 else d.rectangle((x - r, y - r * .5, x + r, y + r * .5), fill=c))
    return f


def tv(p, d, w, h): sunset(p, d, w, h, .6, 2); d.rectangle((0, h * .82, w, h), fill="#b8302f"); text(d, (w * .5, h * .91), "CANAL 6  EN VIVO", h * .1, "#ffffff")


def fuse(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#9ba1a4"); d.rectangle((8, 8, w - 8, h - 8), outline="#6a7073", width=5); d.rectangle((w * .75, h * .45, w * .85, h * .57), fill="#33373a"); d.polygon([(w * .5, h * .12), (w * .32, h * .36), (w * .68, h * .36)], fill="#ecc548"); text(d, (w * .5, h * .29), "!", h * .14, "#1c1d20")
    for i in range(9): d.rectangle((w * .2, h * (.7 + i * .025), w * .6, h * (.71 + i * .025)), fill="#5a6063")


def clothes(p, d, w, h):
    d.rectangle((0, 0, w, h), fill="#2d2622"); d.rectangle((0, h * .06, w, h * .08), fill="#c9ced2"); x = 6
    while x < w - 40: b = R.randint(26, 54); c = col(); t = R.uniform(.55, .88) * h; d.polygon([(x + b * .5, h * .07), (x, h * .16), (x, t), (x + b, t), (x + b, h * .16)], fill=c); d.rectangle((x + b * .7, h * .16, x + b, t), fill=shade(c, .72)); d.rectangle((x, h * .16, x + 4, t), fill=shade(c, 1.25)); x += b - 4


P = lambda n, w, h, f: pic(n, w, h, f)
P("snacks", 768, 512, shelves(3, 0)); P("bottles", 768, 512, shelves(3, 1)); P("bread", 768, 512, bread); P("mural", 1536, 512, lambda p, d, w, h: sunset(p, d, w, h, .6, 6, (.36, .46)))
P("books", 768, 256, books); P("washer", 384, 512, washer); P("curtain", 512, 512, cloth("efe9da")); P("curtain2", 512, 512, cloth("d9a05e", .3, 9)); P("curtain3", 512, 512, cloth("7fa3b5", .3, 12)); P("blinds", 512, 512, blinds); P("clothes", 768, 512, clothes)
for i, a in enumerate((("#d25f7f", "NOCHE DE JAZZ", "SOLANA PARK  SATURDAY 9 PM", "circles"), ("#2b8086", "SURF SCHOOL", "EVERY MORNING  LIFEGUARD TOWER 3", "waves"), ("#e2a63a", "REGATA VELA", "MARINA  14-16 MAY", "sail"), ("#22365c", "SANTA VELA", "THE SUN STAYS A LITTLE LONGER", "sun"), ("#b8302f", "FERIA DEL MANGO", "CALLE LUNA  FREE ENTRY", "stripes"), ("#6a4b8f", "TEATRO SOL", "LATE SHOW  LA ISLA AZUL", "circles"))): P(f"poster{i + 1}", 384, 576, poster(*a))
P("menu", 384, 576, menu); P("rates", 384, 576, rates); P("directory", 384, 576, directory); P("elevator", 512, 768, elevator); P("intercom", 256, 512, intercom); P("noparking", 256, 384, noparking); P("hours", 256, 384, note("#f1efe9", "#22365c", "OPEN\n8 - 20", "SUNDAY 10 - 16")); P("news", 256, 384, news)
P("mail", 768, 384, mail); P("listings", 768, 512, listings); P("rug1", 384, 576, rug("brick", "sand", "navy")); P("rug2", 384, 576, rug("teal", "cream", "coral")); P("art1", 512, 512, art(0)); P("art2", 512, 512, art(1)); P("art3", 512, 512, art(2)); P("tv", 512, 288, tv)
P("towel1", 256, 512, towel("white", "coral", "white", "teal")); P("towel2", 256, 512, towel("yellow", "white")); P("towel3", 256, 512, towel("navy", "cream", "rose", "cream", "teal")); P("towel4", 256, 512, towel("aqua", "mint", "white")); P("meter", 256, 256, meter); P("meter2", 256, 256, meter); P("volt", 192, 256, volt); P("fuse", 256, 384, fuse)
P("open", 384, 192, note("#22365c", "#ecc548", "ABIERTO")); P("private", 384, 192, note("#f1efe9", "#b8302f", "PRIVATE", "RESIDENTS ONLY")); P("cctv", 256, 192, note("#ecc548", "#1c1d20", "CCTV", "24 HOURS")); P("deliver", 384, 192, note("#1c1d20", "#f1efe9", "DELIVERIES", "RING BELL")); P("staff", 384, 192, note("#f1efe9", "#1c1d20", "STAFF ONLY")); P("exit", 384, 192, note("#1f7a45", "#ffffff", "EXIT", "SALIDA")); P("enter", 384, 192, note("#1f4f8f", "#ffffff", "ENTRANCE", "ENTRADA")); P("height", 1024, 160, note("#ecc548", "#1c1d20", "CLEARANCE 3.2 m   10'-6\"", border=False, f_="Black")); P("pay", 384, 192, note("#1f4f8f", "#ecc548", "PAY HERE", "PAGO")); P("stair", 256, 256, note("#1f4f8f", "#ffffff", "STAIR\nA", "ESCALERA")); P("rent", 384, 256, note("#b8302f", "#ffffff", "FOR RENT", "SE ALQUILA  555-0142")); P("nolit", 256, 192, note("#f1efe9", "#1c1d20", "NO SMOKING", "GRACIAS"))
for i, c in (("1", "#b8302f"), ("2", "#e2a63a"), ("3", "#1f7a45"), ("4", "#1f4f8f")): P("level" + i, 256, 256, note(c, "#ffffff", i, border=False, f_="Black"))
g = np.random.default_rng(3).normal(0, 1, (N // 4, N // 4)); g = np.asarray(Image.fromarray((g * 20 + 128).clip(0, 255).astype("uint8")).resize((N, N), 2)).astype(float) - 128; a = np.asarray(im).astype(float); a = (a * (1 + g[..., None] * .0022)).clip(0, 255).astype("uint8")
os.makedirs(ROOT + "/SourceArt/ComfyUI/textures", exist_ok=True); Image.fromarray(a).save(ROOT + "/SourceArt/ComfyUI/textures/downtown_clutter.png", optimize=True)
json.dump(rect, open(ROOT + "/Tools/art/downtown/atlas.json", "w"), indent=0); print(len(rect), "cells, used height", cur[1] + cur[2], "of", N)
