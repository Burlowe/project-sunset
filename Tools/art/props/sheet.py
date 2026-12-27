"""Contact sheet of previews. usage: $PY Tools/art/props/sheet.py <out.png> <cols> <cell px> id_view id_view* ..."""
import glob, os, sys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../SourceArt/Models/_preview/props"); out, cols, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = [f for a in sys.argv[4:] for f in sorted(glob.glob(f"{D}/{a}.png"))]
S = Image.new("RGB", (cols * c, -(-len(F) // cols) * c), (30, 30, 34)); dr = ImageDraw.Draw(S)
for i, f in enumerate(F): im = Image.open(f).convert("RGB"); im.thumbnail((c - 4, c - 4), Image.LANCZOS); x, y = i % cols * c, i // cols * c; S.paste(im, (x + 2, y + 2)); dr.text((x + 8, y + 6), os.path.basename(f)[:-4], fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
S.save(out); print(len(F), S.size)
