"""Draws the notices, menus and posters of the marina and beach buildings into one picture: SourceArt/ComfyUI/signs/hm_atlas.png; places in Tools/art/homes/atlas.json. Run: $PY Tools/art/homes/atlas.py"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")); FD = UE_ROOT + "/Engine/Content/Slate/Fonts/Roboto-"; S = 2048
A = Image.new("RGB", (S, S), (235, 230, 218)); PL = {}; rg = random.Random(4)
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)); F = lambda n, s: ImageFont.truetype(FD + n + ".ttf", int(s))


class P:
    def __init__(s, name, x, y, w, h, bg): s.x, s.y, s.w, s.h = x, y, w, h; s.im = Image.new("RGB", (w * 2, h * 2), hx(bg)); s.d = ImageDraw.Draw(s.im); PL[name] = [x / S, 1 - (y + h) / S, (x + w) / S, 1 - y / S]
    def t(s, txt, x, y, h, c="222222", f="Bold", a="la", mw=None):
        fo = F(f, h * 2)
        while mw and s.d.textlength(txt, fo) > mw * 2: h *= .96; fo = F(f, h * 2)
        s.d.text((x * 2, y * 2), txt, hx(c), fo, a)
    def r(s, x0, y0, x1, y1, c=None, rad=0, line=None, lw=0): s.d.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], rad * 2, hx(c) if c else None, hx(line) if line else None, lw * 2)
    def p(s, pts, c): s.d.polygon([(a * 2, b * 2) for a, b in pts], hx(c))
    def c(s, x, y, r, c, line=None, lw=0): s.d.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], hx(c) if c else None, hx(line) if line else None, lw * 2)
    def l(s, pts, c, w): s.d.line([(a * 2, b * 2) for a, b in pts], hx(c), int(w * 2), joint="curve")
    def grad(s, y0, y1, stops):
        n = int((y1 - y0) * 2); t = np.linspace(0, 1, n); col = np.stack([np.interp(t, [a for a, _ in stops], [hx(q)[i] for _, q in stops]) for i in range(3)], 1); s.im.paste(Image.fromarray(np.repeat(col[:, None], s.w * 2, 1).astype(np.uint8)), (0, int(y0 * 2))); s.d = ImageDraw.Draw(s.im)
    def done(s, wear=.05):
        im = s.im.resize((s.w, s.h), Image.LANCZOS); a = np.asarray(im, float); n = np.random.default_rng(s.x + s.y).random((s.h // 24 + 2, s.w // 24 + 2)); n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((s.w, s.h), Image.BICUBIC), float) / 255; a = a * (1 - wear * n[..., None]) + 235 * wear * .5 * n[..., None]; A.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (s.x, s.y))


# tide table 512 x 720
q = P("tides", 0, 0, 512, 720, "f4f1e6"); q.r(0, 0, 512, 110, "1f4a78"); q.t("TIDE TABLE", 256, 34, 48, "ffffff", "Black", "ma"); q.t("Santa Vela Channel  ·  this week", 256, 122, 22, "1f4a78", "Medium", "ma")
for i, (d, a, b, c, e) in enumerate((("MON", "02:14", "08:31", "14:52", "20:47"), ("TUE", "03:02", "09:20", "15:41", "21:33"), ("WED", "03:49", "10:07", "16:28", "22:19"), ("THU", "04:37", "10:55", "17:16", "23:06"), ("FRI", "05:26", "11:44", "18:05", "23:54"), ("SAT", "06:17", "12:35", "18:57", "--:--"), ("SUN", "00:45", "07:11", "13:29", "19:52"))):
    y = 196 + i * 56; q.r(18, y, 494, y + 50, "e3ecf2" if i % 2 == 0 else "f4f1e6"); q.t(d, 34, y + 10, 26, "1f4a78", "Black"); [q.t(v, 150 + j * 90, y + 12, 24, "333333", "Medium") for j, v in enumerate((a, b, c, e))]
[q.t(v, 150 + j * 90, 164, 20, "a8453a", "Bold") for j, v in enumerate(("HIGH", "LOW", "HIGH", "LOW"))]; q.l([(20 + x * 4, 640 + 28 * math.sin(x / 9)) for x in range(118)], "2f6ea8", 4); q.t("Times are a guide. Watch the water, not the clock.", 256, 684, 17, "555555", "Italic", "ma"); q.done()
# marina rules and plan 768 x 560
q = P("plan", 520, 0, 768, 560, "e9f1f4"); q.r(0, 0, 768, 84, "1f4a78"); q.t("VELA MARINA", 28, 16, 46, "ffffff", "Black"); q.t("SLIPS 1 – 64", 740, 26, 32, "ffd36e", "Bold", "ra"); q.r(0, 84, 768, 170, "d8c79d"); q.t("Bayline Road promenade", 384, 112, 24, "6a5a34", "Medium", "ma")
for i in range(6):
    x = 70 + i * 122; q.r(x, 170, x + 14, 520, "b08a5a"); [q.r(x - 38, 220 + j * 50, x + 52, 225 + j * 50, "b08a5a") for j in range(6)]
    for j in range(6):
        for s in (-1, 1):
            if rg.random() < .66: cx = x + 7 + s * 26; cy = 208 + j * 50; q.p([(cx - 17, cy - 7), (cx + 8, cy - 7), (cx + 19, cy), (cx + 8, cy + 7), (cx - 17, cy + 7)], rg.choice(["ffffff", "ffffff", "2f6ea8", "c2453c", "f0c34a"]))
    q.t("ABCDEF"[i], x + 7, 520, 28, "1f4a78", "Black", "ma")
q.r(286, 150, 454, 196, "ffffff", 4, "1f4a78", 3); q.t("OFFICE", 382, 159, 26, "1f4a78", "Black", "ma"); q.c(308, 173, 8, "d2342c"); q.done()
# kiosk menu 512 x 760
q = P("menu", 0, 728, 512, 760, "20353a"); q.t("LA ONDA", 256, 22, 74, "ffcf4d", "BlackItalic", "ma"); q.t("fruta  ·  raspados  ·  tostadas", 256, 106, 25, "ffffff", "Italic", "ma"); q.l([(40, 146), (472, 146)], "ef7d63", 4)
for i, (a, b, c) in enumerate((("Coco frio", "4.0", "8fe0c2"), ("Mango + chili", "3.5", "ffcf4d"), ("Raspado, 9 flavours", "3.0", "ff9db4"), ("Batido de guayaba", "4.5", "ff9db4"), ("Tostada Cubana", "5.0", "ffcf4d"), ("Fish taco", "4.5", "8fe0c2"), ("Cafecito", "1.5", "e9d3b0"), ("Sunscreen", "8.0", "ffffff"), ("Ice, bag", "3.0", "bfe6ff"))): y = 164 + i * 56; q.t(a, 38, y, 34, c, "Bold", mw=330); q.t("$" + b, 474, y, 34, "ffffff", "Black", "ra")
q.t("Smile, you are at the beach.", 256, 690, 24, "9fc4c0", "Italic", "ma"); q.done()
# beach board 512 x 680
q = P("beach", 520, 568, 512, 680, "fff7e6"); q.r(0, 0, 512, 96, "e8633f"); q.t("BEACH CONDITIONS", 256, 24, 42, "ffffff", "Black", "ma", 480)
for i, (c, a, b) in enumerate((("2fa45e", "GREEN", "Low hazard, calm sea"), ("f2c22e", "YELLOW", "Medium hazard, some surf"), ("d2342c", "RED", "High hazard, strong currents"), ("7a4fb0", "PURPLE", "Stinging sea life"))): y = 122 + i * 92; q.l([(46, y), (46, y + 74)], "5a4632", 5); q.p([(48, y), (126, y + 8), (116, y + 25), (126, y + 44), (48, y + 40)], c); q.t(a, 150, y + 2, 34, "333333", "Black"); q.t(b, 150, y + 42, 22, "555555", "Medium", mw=340)
q.r(20, 502, 492, 656, "bfe3ea", 12); q.t("TODAY", 40, 514, 24, "1f4a78", "Black"); q.t("Water 27°   Air 31°", 40, 548, 34, "1f4a78", "Bold"); q.t("UV 9  ·  Wind SW 11 kn  ·  Lifeguard 9 – 18", 40, 600, 21, "1f4a78", "Medium", mw=440); q.done()
# posters 420 x 600
q = P("sail", 1040, 568, 420, 600, "f6b26b"); q.grad(0, 380, ((0, "3a3f86"), (.45, "e0637a"), (1, "ffd08a"))); q.c(280, 350, 62, "fff0b8"); q.r(0, 380, 420, 600, "214a78"); [q.l([(rg.uniform(180, 300), 388 + i * 9), (rg.uniform(300, 390), 388 + i * 9)], "ffd9a0", 3) for i in range(8)]; q.p([(150, 90), (150, 384), (40, 384)], "ffffff"); q.p([(160, 130), (160, 384), (250, 384)], "ffe9d0"); q.p([(34, 396), (262, 396), (232, 436), (62, 436)], "f3efe4"); q.l([(155, 80), (155, 396)], "5a4632", 5); q.t("SUNSET SAILS", 210, 470, 50, "ffffff", "Black", "ma", 390); q.t("daily 17:30  ·  Vela Marina, dock C", 210, 540, 21, "ffd9a0", "Medium", "ma", 390); q.done()
q = P("light", 1470, 568, 420, 600, "7fc9d0"); q.grad(0, 430, ((0, "2a7f97"), (1, "ffe2ae"))); q.p([(210, 118), (900, 10), (900, 190)], "fff4c9"); q.p([(170, 160), (250, 160), (276, 470), (144, 470)], "ffffff"); [q.p([(170 - 26 * a, 160 + 310 * a), (250 + 26 * a, 160 + 310 * a), (250 + 26 * b, 160 + 310 * b), (170 - 26 * b, 160 + 310 * b)], "c4342f") for a, b in ((.12, .3), (.48, .66), (.84, 1))]; q.r(160, 146, 260, 162, "33363b"); q.r(182, 100, 238, 146, "ffe9a0"); q.p([(172, 100), (248, 100), (210, 66)], "c4342f"); q.r(0, 466, 420, 600, "e3cf9a"); q.t("VELA LIGHT", 210, 486, 54, "c4342f", "Black", "ma", 390); q.t("since 1927  ·  the best view in town", 210, 556, 21, "6a5a34", "Medium", "ma", 390); q.done()
# chart 700 x 500
q = P("chart", 1296, 0, 740, 556, "dfeaf0"); q.p([(0, 0), (300, 0), (260, 120), (300, 260), (240, 380), (280, 556), (0, 556)], "f1e2b0")
for k in range(1, 6): q.l([(270 + k * 46 + 34 * math.sin(y / 60 + k * .4), y) for y in range(0, 560, 8)], "8fb4cc" if k % 2 else "6f9cba", 2)
for _ in range(90): x, y = rg.uniform(320, 720), rg.uniform(10, 540); q.t(str(int((x - 290) / 26 + rg.uniform(0, 3))), x, y, 14, "4a6b80", "Regular")
[q.l([(0, y), (740, y)], "a9bcc8", 1) for y in range(60, 556, 120)]; [q.l([(x, 0), (x, 556)], "a9bcc8", 1) for x in range(80, 740, 130)]; q.c(620, 440, 62, None, "b0463c", 3); q.l([(620, 372), (620, 508)], "b0463c", 2); q.l([(552, 440), (688, 440)], "b0463c", 2); q.t("SANTA VELA INLET", 40, 40, 30, "7a6326", "Black"); q.t("soundings in feet", 40, 78, 18, "7a6326", "Italic"); q.done()
# fuel and price board 512 x 300, notices 512 x 300, wc 512 x 256
q = P("fuel", 1040, 1176, 512, 300, "1f4a78"); q.t("FUEL DOCK", 256, 16, 46, "ffffff", "Black", "ma"); [q.t(a, 36, 88 + i * 62, 38, "ffd36e", "Bold") or q.t(b, 476, 88 + i * 62, 42, "ffffff", "Black", "ra") for i, (a, b) in enumerate((("Marine 90", "4.89"), ("Diesel", "4.45"), ("Ice + bait", "3.00")))]; q.done()
q = P("notes", 520, 1256, 512, 400, "b98d5c")
for x, y, w, hh, c, t, u in ((20, 18, 150, 180, "fdf6c8", "LOST CAT", "answers to Captain"), (186, 30, 160, 130, "ffffff", "CREW WANTED", "must like fish"), (362, 16, 132, 190, "cfe8f2", "FOR SALE", "Dinghy, dry-ish"), (24, 218, 170, 160, "ffffff", "YOGA", "sunrise, pier end"), (210, 182, 134, 196, "ffd9d0", "REGATTA", "Sat 10:00"), (360, 226, 134, 150, "e4f3d6", "SLIP 22", "to let, ask Ines")):
    q.r(x, y, x + w, y + hh, c); q.t(t, x + w / 2, y + 16, 23, "333333", "Black", "ma", w - 14); q.t(u, x + w / 2, y + 48, 15, "555555", "Medium", "ma", w - 12); [q.l([(x + 14, y + 78 + i * 15), (x + w - 14 - rg.uniform(0, 40), y + 78 + i * 15)], "8a8a86", 2) for i in range(int((hh - 92) / 15))]; q.c(x + w / 2, y + 7, 5, "c2343a")
q.done()
q = P("wc_w", 1560, 1176, 230, 300, "f7f3e8"); q.c(115, 60, 30, "e8637f"); q.p([(115, 96), (168, 206), (62, 206)], "e8637f"); q.r(88, 200, 108, 272, "e8637f", 6); q.r(122, 200, 142, 272, "e8637f", 6); q.done()
q = P("wc_m", 1800, 1176, 230, 300, "f7f3e8"); q.c(115, 60, 30, "2f8a96"); q.r(76, 98, 154, 196, "2f8a96", 12); q.r(84, 180, 110, 272, "2f8a96", 6); q.r(120, 180, 146, 272, "2f8a96", 6); q.done()
q = P("rules", 1040, 1484, 512, 540, "ffffff"); q.r(0, 0, 512, 80, "2f8a96"); q.t("BEACH SHOWERS", 256, 18, 40, "ffffff", "Black", "ma", 480)
for i, t in enumerate(("Rinse off the sand, not the soap", "Two minutes, please: water is dear", "Keep the drain clear", "No dogs under the shower", "Open 7 – 20")): q.c(36, 128 + i * 74, 9, "e8637f"); q.t(t, 62, 112 + i * 74, 28, "333333", "Medium", mw=430)
q.done()
q = P("plaque", 1560, 1484, 470, 300, "7a5a2c"); q.r(10, 10, 460, 290, None, 10, "e3c37a", 5); q.t("VELA LIGHT", 235, 34, 52, "f4dfa6", "Black", "ma"); q.t("Lit first on 3 May 1927", 235, 112, 27, "f4dfa6", "Medium", "ma"); q.t("27 metres  ·  seen for 18 miles", 235, 156, 25, "f4dfa6", "Medium", "ma", 420); q.t("keepers: A. Moreno, J. Reyes, I. Sol", 235, 214, 22, "e3c37a", "Italic", "ma", 420); q.done()
os.makedirs(R + "/SourceArt/ComfyUI/signs", exist_ok=True); A.save(R + "/SourceArt/ComfyUI/signs/hm_atlas.png"); json.dump(PL, open(R + "/Tools/art/homes/atlas.json", "w"), indent=1)
os.makedirs(R + "/Tools/art/signs", exist_ok=True); json.dump({"hm_atlas": dict(text="notices, menus and posters of marina and beach in one picture", w=2.0, h=2.0, style="finished picture, do not redraw", lit=False, drawn=True)}, open(R + "/Tools/art/signs/homes.json", "w"), indent=1); print("ok", len(PL))
