"""sheet.py out.png cols width img... : puts previews on one sheet"""
import sys
from PIL import Image
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [Image.open(p).convert("RGB") for p in sys.argv[4:]]; I = [i.resize((w, i.height * w // i.width), Image.LANCZOS) for i in I]; rows = [I[k:k + c] for k in range(0, len(I), c)]; H = [max(i.height for i in r) for r in rows]
S = Image.new("RGB", (w * c, sum(H))); y = 0
for r, h in zip(rows, H): [S.paste(i, (k * w, y)) for k, i in enumerate(r)]; y += h
S.save(o)
