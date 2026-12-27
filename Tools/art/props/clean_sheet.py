"""Before / after sheets of the AI objects for the video (Turkish text). $PY Tools/art/props/clean_sheet.py [id ...] -> Video_Materials/05_ham_vs_optimize/<id>.jpg, _hepsi.jpg; turntable sheets in _preview/ai/_turn_<n>.png"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")); PV, PR, OUT = R + "/SourceArt/Models/_preview/ai", R + "/SourceArt/Models/props", R + "/Video_Materials/05_ham_vs_optimize"; F = lambda n, s: ImageFont.truetype(f"{UE_ROOT}/Engine/Content/Slate/Fonts/Roboto-{n}.ttf", s); os.makedirs(OUT, exist_ok=True)
nf = lambda n: f"{n:,}".replace(",", "."); mb = lambda b: f"{b / 1e6:.1f} MB".replace(".", ","); ids = sys.argv[1:] or [os.path.basename(f)[:-9] for f in sorted(glob.glob(PV + "/*_raw.json"))]; done = []
for i in ids:
    if not (os.path.exists(f"{PR}/{i}.json") and os.path.exists(f"{PV}/{i}_rawwire.png")): continue
    a, b = json.load(open(f"{PV}/{i}_raw.json")), json.load(open(f"{PR}/{i}.json", encoding="utf-8")); S = Image.new("RGB", (1920, 1080), (18, 20, 28)); d = ImageDraw.Draw(S)
    for x, tag, t, c, L in ((0, ("rawbeauty", "rawwire"), "HAM  (yapay zekâ çıktısı)", (240, 150, 90), [f"{nf(a['tris'])} üçgen", f"{mb(a['bytes'])}", f"ölçü rastgele: {a['size'][2]:.2f} birim".replace(".", ",")]), (960, ("beauty", "wire"), "OYUNA HAZIR", (110, 220, 170), [f"{nf(b['tris'])} üçgen", mb(b["bytes"]), f"gerçek boy: {b['size'][2]:.2f} m, doku {max((v[1] for v in b['texture_size'].values()), default=0)} px".replace(".", ",")])):
        im = Image.open(f"{PV}/{i}_{tag[0]}.png").convert("RGB").resize((760, 760), Image.LANCZOS); S.paste(im, (x + 20, 150)); w = Image.open(f"{PV}/{i}_{tag[1]}.png").convert("RGB").resize((420, 420), Image.LANCZOS); S.paste(w, (x + 520, 480)); d.rectangle([x + 519, 479, x + 940, 900], outline=c, width=2); d.text((x + 24, 84), t, c, F("Black", 40)); [d.text((x + 24, 930 + 42 * q), s, (225, 228, 236), F("Medium", 32)) for q, s in enumerate(L)]
    d.line([(960, 90), (960, 1050)], (70, 74, 90), 2); d.text((24, 22), b["what"].capitalize() if False else i, (150, 156, 175), F("Bold", 34)); S.save(f"{OUT}/{i}.jpg", quality=92); done.append(i)
al = [f for f in sorted(glob.glob(OUT + "/*.jpg")) if os.path.exists(f"{PV}/{os.path.basename(f)[:-4]}_raw.json")]          # other teams keep pictures here too
if al: n = 4; w, h = 640, 360; S = Image.new("RGB", (n * w, -(-len(al) // n) * h), (18, 20, 28)); [S.paste(Image.open(f).resize((w, h), Image.LANCZOS), (q % n * w, q // n * h)) for q, f in enumerate(al)]; S.save(OUT + "/_hepsi.jpg", quality=90)
T = [i for i in ids if os.path.exists(f"{PV}/{i}_turn7.png")]
for q in range(0, len(T), 6):
    S = Image.new("RGB", (8 * 240, 6 * 240), (30, 30, 34)); d = ImageDraw.Draw(S)
    for y, i in enumerate(T[q:q + 6]): [S.paste(Image.open(f"{PV}/{i}_turn{k}.png").resize((238, 238), Image.LANCZOS), (k * 240, y * 240)) for k in range(8)]; d.text((6, y * 240 + 4), i, (255, 255, 255), F("Bold", 18), stroke_width=2, stroke_fill=(0, 0, 0))
    S.save(f"{PV}/_turn_{q // 6}.png")
print(len(done), "sheets", len(T), "turntables")
