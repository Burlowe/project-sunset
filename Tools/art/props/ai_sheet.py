"""Working sheets for judging the AI props (not for the video).   $PY Tools/art/props/ai_sheet.py pictures [ids]  -> Saved/ai_props/pictures_<n>.jpg      models [ids] -> Saved/ai_props/models_<n>.jpg: picture | seen from +X (front), +Y, -X, -Y | near | triangles | stand-in"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); F = ImageFont.truetype(UE_ROOT + "/Engine/Content/Slate/Fonts/Roboto-Bold.ttf", 20); O = json.load(open(R + "/Saved/ai_props/plan.json"))["order"]; kind = sys.argv[1]; ids = sys.argv[2:]
P = lambda i: f"{R}/SourceArt/ComfyUI/models/{i}.png"; V = lambda i, t: f"{R}/SourceArt/Models/_preview/ai/{i}_{t}.png"


def cell(S, f, x, y, s, t=None):
    if os.path.exists(f): im = Image.open(f).convert("RGB"); im.thumbnail((s, s), Image.LANCZOS); S.paste(im, (x, y))
    if t: ImageDraw.Draw(S).text((x + 6, y + 4), t, (255, 230, 60), F, stroke_width=2, stroke_fill=(0, 0, 0))


if kind == "pictures":
    ids = ids or [i for i in O if os.path.exists(P(i))]; n, s, per = 5, 380, 15
    for q in range(0, len(ids), per):
        L = ids[q:q + per]; S = Image.new("RGB", (n * s, -(-len(L) // n) * s)); [cell(S, P(i), k % n * s, k // n * s, s - 4, i) for k, i in enumerate(L)]; S.save(f"{R}/Saved/ai_props/pictures_{q // per}.jpg", quality=90); print(q // per, L)
else:
    ids = ids or [i for i in O if os.path.exists(V(i, "turn7"))]; s, per = 270, 5
    for q in range(0, len(ids), per):
        L = ids[q:q + per]; S = Image.new("RGB", (8 * s, len(L) * s))
        for k, i in enumerate(L):
            j = f"{R}/SourceArt/Models/props/{i}.json"; t = i
            if os.path.exists(j): d = json.load(open(j, encoding="utf-8")); t = f"{i} {d['tris']} {d['size']}"
            for c, f in enumerate([P(i), V(i, "turn0"), V(i, "turn2"), V(i, "turn4"), V(i, "turn6"), V(i, "beauty"), V(i, "wire"), f"{R}/SourceArt/Models/_preview/s_{i}_a.png"]): cell(S, f, c * s, k * s, s - 3, t if c == 0 else None)
        S.save(f"{R}/Saved/ai_props/models_{q // per}.jpg", quality=91); print(q // per, L)
