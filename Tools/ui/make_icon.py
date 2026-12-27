"""Icon of the EXE from the logo: SourceArt/UI/T_UI_logo_mark.png -> Build/Windows/Application.ico.   $PY Tools/ui/make_icon.py [preview.png]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = 1024
top, mid, low = (np.array(c, float) for c in ((13, 19, 48), (58, 34, 84), (214, 84, 74)))              # night blue to the last light
t = np.linspace(0, 1, S)[:, None, None]; g = np.where(t < .62, top + (mid - top) * (t / .62), mid + (low - mid) * (np.clip(t - .62, 0, 1) / .38) ** 1.4); im = Image.fromarray(np.broadcast_to(g, (S, S, 3)).astype(np.uint8)).convert("RGBA")
m = Image.open(ROOT + "/SourceArt/UI/T_UI_logo_mark.png").convert("RGBA"); a = m.getchannel("A") if m.getchannel("A").getextrema()[0] < 250 else m.convert("L"); a = a.crop(a.getbbox()); k = S * .70 / max(a.size); a = a.resize((round(a.width * k), round(a.height * k)), Image.LANCZOS); at = ((S - a.width) // 2, (S - a.height) // 2)
M = Image.new("L", (S, S), 0); M.paste(a, at); im = Image.composite(Image.new("RGBA", im.size, (255, 120, 82, 255)), im, M.filter(ImageFilter.GaussianBlur(70)).point(lambda v: int(v * .45)))
c = np.zeros((S, S, 4), np.uint8); y = np.linspace(0, 1, S)[:, None]; c[..., 0] = 255; c[..., 1] = (214 - 92 * y).astype(np.uint8); c[..., 2] = (138 - 60 * y).astype(np.uint8); c[..., 3] = 255; im = Image.composite(Image.fromarray(c), im, M)
r = Image.new("L", (S, S), 0); ImageDraw.Draw(r).rounded_rectangle((0, 0, S - 1, S - 1), S * .2, fill=255); im.putalpha(r)
os.makedirs(ROOT + "/Build/Windows", exist_ok=True); im.resize((256, 256), Image.LANCZOS).save(ROOT + "/Build/Windows/Application.ico", sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
if len(sys.argv) > 1:
    p = Image.new("RGB", (640, 280), (232, 232, 232)); x = 10
    for n in (256, 128, 64, 48, 32, 16): i = im.resize((n, n), Image.LANCZOS); p.paste(i, (x, 12), i); x += n + 12
    p.save(sys.argv[1])
