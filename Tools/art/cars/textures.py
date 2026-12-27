"""Pictures of the cars: instruments, licence plates, police and taxi livery. Drawn at four times the size, then scaled down."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); OUT = os.path.join(ROOT, "SourceArt", "Textures", "cars"); os.makedirs(OUT, exist_ok=True); W = "C:/Windows/Fonts/"
F = lambda n, s: ImageFont.truetype(W + n, int(s))
BAHN, BOLD, IMP, NARROW = "bahnschrift.ttf", "arialbd.ttf", "impact.ttf", "ARIALNB.TTF" if os.path.exists(W + "ARIALNB.TTF") else "arialbd.ttf"


def text(d, xy, t, f, fill, anchor="mm", space=0):
    if not space: d.text(xy, t, font=f, fill=fill, anchor=anchor); return
    w = sum(d.textlength(c, font=f) + space for c in t) - space; x = xy[0] - (w / 2 if anchor[0] == "m" else 0 if anchor[0] == "l" else w)
    for c in t: d.text((x, xy[1]), c, font=f, fill=fill, anchor="l" + anchor[1]); x += d.textlength(c, font=f) + space


def glow(im, r, k=1.0):
    b = im.filter(ImageFilter.GaussianBlur(r)); return Image.composite(im, im, im.convert("L")) if False else __import__("PIL.ImageChops", fromlist=["x"]).add(im, b.point(lambda v: int(v * k)))


def dash():
    """1024 x 1024: top half instrument cluster (2.6 : 1), bottom half centre screen (1.85 : 1)."""
    S = 2; im = Image.new("RGB", (1024 * S, 1024 * S), (4, 5, 7)); d = ImageDraw.Draw(im); w, h = 1024 * S, 512 * S; amber, white, blue = (255, 176, 84), (232, 238, 244), (90, 190, 255); kx = 2.6 / 2.0          # the picture is squeezed 1.3 times in x
    def dial(cx, cy, r, n, labels, val, red=None, unit="", sub=""):
        def pt(a, q): return (cx + math.cos(a) * q / kx, cy + math.sin(a) * q)
        for i in range(181): a = math.radians(135 + 270 * i / 180); on = i / 180 <= val; c = (30, 40, 52) if not on else (90, 170, 230); c = (150, 30, 24) if red and i / 180 > red else c; d.line([pt(a, r * .93), pt(a, r * 1.0)], fill=c, width=int(5 * S))
        for i in range(n * 5 + 1): a = math.radians(135 + 270 * i / (n * 5)); big = i % 5 == 0; d.line([pt(a, r * (.80 if big else .86)), pt(a, r * .90)], fill=white if not (red and i / (n * 5) > red) else (255, 70, 50), width=int((4 if big else 2) * S))
        for i, t in enumerate(labels): a = math.radians(135 + 270 * i / (len(labels) - 1)); f = F(BAHN, 30 * S); x, y = pt(a, r * .65); tw = Image.new("L", (100 * S, 50 * S)); ImageDraw.Draw(tw).text((50 * S, 25 * S), t, font=f, fill=255, anchor="mm"); tw = tw.resize((int(100 * S / kx), 50 * S)); im.paste((215, 222, 230), (int(x - tw.width / 2), int(y - 25 * S)), tw)
        a = math.radians(135 + 270 * val); n1 = a + math.pi / 2; d.polygon([pt(a, r * .88), (cx + math.cos(n1) * 6 * S, cy + math.sin(n1) * 6 * S), pt(a + math.pi, r * .14), (cx - math.cos(n1) * 6 * S, cy - math.sin(n1) * 6 * S)], fill=(255, 92, 40)); d.ellipse([cx - 26 * S / kx, cy - 26 * S, cx + 26 * S / kx, cy + 26 * S], fill=(20, 22, 26), outline=(120, 126, 134), width=2 * S); text(d, (cx, cy + r * .46), unit, F(BAHN, 24 * S), (150, 160, 170)); text(d, (cx, cy + r * .68), sub, F(BAHN, 34 * S), amber)
    dial(236 * S, 268 * S, 222 * S, 8, [str(i * 20) for i in range(0, 13, 1)][::2] + ["260"] if False else [str(i) for i in range(0, 261, 40)] if False else ["0", "40", "80", "120", "160", "200", "240"], .16, None, "km/h", "24 817")
    dial(788 * S, 268 * S, 222 * S, 8, [str(i) for i in range(9)], .11, .80, "x1000 rpm", "D")
    x0, x1 = 440 * S, 584 * S; d.rounded_rectangle([x0, 90 * S, x1, 440 * S], 14 * S, fill=(9, 13, 19), outline=(40, 52, 66), width=2 * S); text(d, (512 * S, 130 * S), "19:42", F(BAHN, 34 * S), white); text(d, (512 * S, 172 * S), "28°C", F(BAHN, 26 * S), blue)
    d.polygon([(512 * S, 210 * S), (545 * S, 262 * S), (522 * S, 262 * S), (522 * S, 300 * S), (502 * S, 300 * S), (502 * S, 262 * S), (479 * S, 262 * S)], fill=blue); text(d, (512 * S, 326 * S), "Sunset Dr", F(BAHN, 22 * S), (190, 200, 210)); text(d, (512 * S, 354 * S), "350 m", F(BAHN, 24 * S), white)
    for i in range(8): d.rectangle([(462 + i * 13) * S, 392 * S, (471 + i * 13) * S, 412 * S], fill=(110, 200, 120) if i < 6 else (36, 44, 52))
    for i, (c, x) in enumerate(((( 60, 220, 120), 452), ((255, 180, 40), 484), ((90, 150, 255), 540), ((255, 70, 50), 572))): d.ellipse([(x - 7) * S, 463 * S, (x + 7) * S, 477 * S], fill=c)
    # centre screen: map, music, climate
    y0 = 512 * S; d.rectangle([0, y0, w, 2 * h], fill=(12, 16, 24)); m = (30 * S, y0 + 70 * S, 660 * S, y0 + 482 * S); d.rounded_rectangle(m, 16 * S, fill=(24, 33, 45)); rng = [(80, 150, 330, 26), (80, 250, 520, 18), (80, 330, 420, 14)]
    mp = Image.new("RGB", (630 * S, 412 * S), (22, 31, 43)); q = ImageDraw.Draw(mp); q.polygon([(0, 0), (150 * S, 0), (120 * S, 200 * S), (165 * S, 412 * S), (0, 412 * S)], fill=(20, 62, 92)); q.polygon([(150 * S, 0), (182 * S, 0), (152 * S, 200 * S), (197 * S, 412 * S), (165 * S, 412 * S), (120 * S, 200 * S)], fill=(98, 88, 62))
    for x in range(235, 640, 92): q.line([(x * S, 0), ((x - 18) * S, 412 * S)], fill=(62, 78, 98), width=(12 if x % 184 == 51 else 7) * S)
    for y in range(40, 420, 74): q.line([(190 * S, y * S), (640 * S, (y - 14) * S)], fill=(62, 78, 98), width=7 * S)
    q.rounded_rectangle([420 * S, 150 * S, 500 * S, 212 * S], 6 * S, fill=(34, 74, 56)); q.line([(218 * S, 412 * S), (226 * S, 250 * S), (408 * S, 246 * S), (400 * S, 60 * S), (560 * S, 54 * S)], fill=(66, 170, 255), width=11 * S, joint="curve"); q.polygon([(225 * S, 232 * S), (243 * S, 276 * S), (226 * S, 266 * S), (209 * S, 276 * S)], fill=(255, 255, 255)); q.ellipse([548 * S, 42 * S, 572 * S, 66 * S], fill=(255, 98, 72))
    im.paste(mp, (m[0], m[1])); d.text((52 * S, y0 + 86 * S), "Sunset Drive", font=F(BAHN, 30 * S), fill=white); text(d, (30 * S, y0 + 36 * S), "HALCYON LINK", F(BAHN, 28 * S), (150, 162, 176), "lm"); text(d, (994 * S, y0 + 36 * S), "19:42   28°C", F(BAHN, 28 * S), white, "rm")
    c = (690 * S, y0 + 70 * S, 994 * S, y0 + 340 * S); d.rounded_rectangle(c, 16 * S, fill=(26, 30, 42)); 
    for i in range(130): t = i / 130; d.rectangle([714 * S, y0 + (92 + i) * S, 844 * S, y0 + (93 + i) * S], fill=(int(250 - 120 * t), int(120 - 60 * t), int(90 + 80 * t)))
    d.ellipse([754 * S, y0 + 128 * S, 804 * S, y0 + 178 * S], fill=(255, 226, 150)); d.text((860 * S, y0 + 100 * S), "Radyo", font=F(BAHN, 26 * S), fill=(150, 162, 176)); d.text((860 * S, y0 + 134 * S), "SOL 98.4", font=F(BAHN, 32 * S), fill=white); d.text((714 * S, y0 + 240 * S), "Tide & Neon", font=F(BAHN, 28 * S), fill=white); d.rectangle([714 * S, y0 + 290 * S, 970 * S, y0 + 296 * S], fill=(60, 70, 86)); d.rectangle([714 * S, y0 + 290 * S, 812 * S, y0 + 296 * S], fill=amber)
    d.rounded_rectangle([690 * S, y0 + 356 * S, 994 * S, y0 + 482 * S], 16 * S, fill=(26, 30, 42)); text(d, (770 * S, y0 + 419 * S), "21°", F(BAHN, 60 * S), blue); text(d, (914 * S, y0 + 419 * S), "21°", F(BAHN, 60 * S), blue)
    glow(im, 5 * S, .35).resize((1024, 1024), Image.LANCZOS).save(OUT + "/car_dash.png")


def plates():
    """1024 x 1024, 2 columns, 4 rows, one plate per car: SV 591 .. SV 598. A cell shows 305 x 152 mm."""
    S = 2; cw, ch = 512 * S, 256 * S; im = Image.new("RGB", (cw * 2, ch * 4))
    for k in range(8):
        c = Image.new("RGB", (cw, ch), (244, 243, 236)); d = ImageDraw.Draw(c); pol, tax = k == 3, k == 4
        for y in range(ch): t = y / ch; q = (int(255 - 6 * t), int(222 + 20 * t), int(196 + 40 * t)) if not pol else (240, 243, 248); q = (252, 222, 96) if tax else q; d.line([(0, y), (cw, y)], fill=q)
        if not pol and not tax:
            d.ellipse([cw * .5 - 74 * S, ch * .50 - 74 * S, cw * .5 + 74 * S, ch * .5 + 74 * S], fill=(255, 196, 140)); d.rectangle([0, ch * .70, cw, ch], fill=(160, 214, 214)); [d.rectangle([0, ch * (.70 + .055 * i), cw, ch * (.712 + .055 * i)], fill=(244, 236, 220)) for i in range(5)]
        d.rounded_rectangle([5 * S, 5 * S, cw - 6 * S, ch - 6 * S], 20 * S, outline=(24, 58, 92), width=5 * S); text(d, (cw / 2, 34 * S), "SANTA VELA", F(BAHN, 34 * S), (190, 44, 66) if not pol else (24, 58, 120), space=6 * S); text(d, (cw / 2, ch - 28 * S), "WHERE THE SUN SETS" if not (pol or tax) else ("POLICE" if pol else "TAXI"), F(BAHN, 20 * S), (24, 58, 92), space=4 * S)
        f = F(BAHN, 142 * S); f.set_variation_by_axes([700, 75]) if hasattr(f, "set_variation_by_axes") else None
        for o, col in ((3 * S, (150, 160, 170)), (0, (18, 44, 86))): text(d, (cw / 2 + o, ch * .52 + o), f"SV {591 + k}", f, col, space=5 * S)
        for x in (.14, .86): d.ellipse([cw * x - 9 * S, 24 * S, cw * x + 9 * S, 42 * S], fill=(120, 126, 130))
        im.paste(c, ((k % 2) * cw, (k // 2) * ch))
    im.resize((1024, 1024), Image.LANCZOS).save(OUT + "/car_plate.png")


def livery():
    """2048 x 2048. Rows from the top: police left, police right (the doors, 2.0 x 0.66 m: 2048 x 512), taxi left, taxi right."""
    S = 2; w, h, H4 = 2048 * S, 676 * S, 512 * S; im = Image.new("RGB", (w, H4 * 4)); navy, gold, white = (16, 34, 78), (214, 170, 70), (238, 240, 240)
    def star(d, cx, cy, r, col, n=7, k=.55, rot=-90): d.polygon([(cx + math.cos(math.radians(rot + 180 * i / n)) * r * (1 if i % 2 == 0 else k), cy + math.sin(math.radians(rot + 180 * i / n)) * r * (1 if i % 2 == 0 else k)) for i in range(2 * n)], fill=col)
    for side in (0, 1):
        c = Image.new("RGB", (w, h), white); d = ImageDraw.Draw(c); fl = (lambda x: x) if side == 0 else (lambda x: w - x)          # the front of the car is on the left (row 0) or on the right (row 1)
        d.polygon([(fl(0), h * .82), (fl(w), h * .70), (fl(w), h * .78), (fl(0), h * .90)], fill=navy); d.polygon([(fl(0), h * .92), (fl(w), h * .80), (fl(w), h * .817), (fl(0), h * .937)], fill=gold)
        cx, cy, r = fl(w * .235), h * .50, h * .165; star(d, cx, cy, r * 1.12, gold); star(d, cx, cy, r * .98, navy); d.ellipse([cx - r * .56, cy - r * .56, cx + r * .56, cy + r * .56], fill=gold); d.ellipse([cx - r * .50, cy - r * .50, cx + r * .50, cy + r * .50], fill=(30, 110, 140)); d.pieslice([cx - r * .30, cy - r * .22, cx + r * .30, cy + r * .38], 180, 360, fill=(255, 176, 70)); d.rectangle([cx - r * .46, cy + r * .08, cx + r * .46, cy + r * .13], fill=(240, 236, 220)); d.rectangle([cx - r * .40, cy + r * .2, cx + r * .40, cy + r * .24], fill=(240, 236, 220))
        tx = w * .655 if side == 0 else w * .345; f = F(BAHN, 80 * S); text(d, (tx, h * .365), "SANTA VELA", f, navy, space=15 * S); f = F(IMP, 170 * S); text(d, (tx, h * .545), "POLICE", f, navy, space=26 * S); text(d, (fl(w * .955), h * .60), "12", F(BAHN, 70 * S), navy)
        im.paste(c.resize((w, H4), Image.LANCZOS), (0, H4 * side))
        c = Image.new("RGB", (w, h), (247, 186, 20)); d = ImageDraw.Draw(c); n = 48; b = h * .0615
        for i in range(n):
            for j in range(2):
                if (i + j) % 2 == 0: d.rectangle([w * i / n, h * .70 + b * j, w * (i + 1) / n, h * .70 + b * (j + 1)], fill=(18, 18, 20))
        d.rectangle([0, h * .70 - 7 * S, w, h * .70 - 3 * S], fill=(18, 18, 20)); d.rectangle([0, h * .70 + 2 * b + 3 * S, w, h * .70 + 2 * b + 7 * S], fill=(18, 18, 20)); text(d, (w * .5, h * .47), "FLAMINGO CAB", F(BAHN, 120 * S), (18, 18, 20), space=14 * S); text(d, (fl(w * .845), h * .47), "547", F(IMP, 110 * S), (18, 18, 20)); text(d, (fl(w * .10), h * .42), "TAKSI", F(BAHN, 54 * S), (18, 18, 20), space=5 * S); text(d, (fl(w * .10), h * .52), "555-0142", F(BAHN, 40 * S), (18, 18, 20))
        im.paste(c.resize((w, H4), Image.LANCZOS), (0, H4 * (2 + side)))
    im.resize((2048, 2048), Image.LANCZOS).save(OUT + "/car_livery.png")


dash(); plates(); livery(); print("ok")
