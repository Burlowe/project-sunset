"""Two pictures beside each other with a zoomed part, for before/after checks.  python Tools/perf/compare.py A.png B.png out.jpg [x y w h of the zoom, 0..1]"""
import sys
from PIL import Image, ImageChops, ImageStat
a, b = (Image.open(p).convert("RGB") for p in sys.argv[1:3]); b = b if b.size == a.size else b.resize(a.size); W, H = a.size
z = [float(v) for v in sys.argv[4:8]] or [.35, .35, .3, .3]; box = (int(z[0] * W), int(z[1] * H), int((z[0] + z[2]) * W), int((z[1] + z[3]) * H)); w = 1000; h = w * H // W
o = Image.new("RGB", (2 * w, h + w * (box[3] - box[1]) // (box[2] - box[0])))
for i, p in enumerate((a, b)): o.paste(p.resize((w, h), Image.LANCZOS), (i * w, 0)); c = p.crop(box); o.paste(c.resize((w, w * c.height // c.width), Image.LANCZOS), (i * w, h))
o.save(sys.argv[3], quality=92); d = ImageStat.Stat(ImageChops.difference(a, b)); print("mean difference per channel", [round(v, 2) for v in d.mean], "brightness", [round(sum(ImageStat.Stat(p).mean) / 3, 1) for p in (a, b)])
