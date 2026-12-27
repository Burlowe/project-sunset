"""python sheet.py out.jpg id_view id_view ...   puts previews side by side (two per row) for a quick look."""
import sys, os
from PIL import Image
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../SourceArt/Models/_preview"); L = [Image.open(f"{P}/_tmp/{n}.png" if n.endswith("_backs") else f"{P}/{n}.png").convert("RGB") for n in sys.argv[2:]]; w = 900; h = w * 86 // 128; S = Image.new("RGB", (2 * w, h * ((len(L) + 1) // 2)))
for i, m in enumerate(L): S.paste(m.resize((w, h), Image.LANCZOS), (i % 2 * w, i // 2 * h))
S.save(sys.argv[1], quality=90)
