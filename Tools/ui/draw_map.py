"""Draws the map picture of Santa Vela in the style of the game and writes the street labels for the code.
Reads Content/Data/city.json and SourceArt/City/world.json, so run it again when the plan of the town changes.
usage: $PY Tools/ui/draw_map.py
HALF is the half side of the square world in metres; it must equal Sunset::MapHalf in Source/Sunset/UI/SunsetStyle.h."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HALF, N, SS = 440.0, 4096, 2
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); K = N * SS / (2 * HALF)
W = json.load(open(os.path.join(R, "SourceArt/City/world.json"), encoding="utf-8")); C = json.load(open(os.path.join(R, "Content/Data/city.json"), encoding="utf-8"))
T = lambda p: ((p[1] + HALF) * K, (HALF - p[0]) * K)
hexa = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

SEA, SHALLOW, SURF = "0b1330", "16305c", "6fa3c8"
SAND, SAND_WET, PROMENADE = "6d5b66", "4a4666", "7d6a72"
LAND, KERB = "1d2648", "2b355f"
GROUND = dict(paving="252f57", lawn="1f3f4c", garden="1f3b4a", park="1f4d4e", plaza="2d3866", concrete="272f52")
AREA = dict(lot="303b68", pool="4fb6d6", pond="2f86a6", driveway="33406f", pedstreet="7a5a70")
ROAD, AVENUE, MARK = "5a679c", "6c7ab2", "8793c8"
HOUSE, HOUSE_EDGE, TOWER = "3a4680", "5665a8", "4c5b9e"


def poly_mask(polys):
    m = Image.new("L", (N * SS, N * SS), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([T(q) for q in p], fill=255)
    return m


def blur(m, metres):
    """Wide blurs at a quarter of the size, to stay fast."""
    s = m.resize((N * SS // 8, N * SS // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(metres * K / 8)); return s.resize(m.size, Image.BILINEAR)


def ribbon(d, line, width, col):
    """A road as one polygon, so no seams show between its pieces."""
    p = np.array([q[:2] for q in line], float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; v = np.stack([-t[:, 1], t[:, 0]], 1) * width / 2
    d.polygon([T(q) for q in (*(p + v), *(p - v)[::-1])], fill=hexa(col))


def main():
    im = Image.new("RGB", (N * SS, N * SS), hexa(SEA)); d = ImageDraw.Draw(im); rnd = random.Random(7)
    shore = [p[:2] for p in W["shore"]]; edge = W["marina"]["wall"]
    land = poly_mask([shore + [(330, edge), (-338, edge)]]); land = blur(land, 5).point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.GaussianBlur(SS))
    # shallow water in soft steps, like the lines of a sea chart
    for metres, a in ((46, .28), (26, .42), (12, .55)):
        band = blur(land, metres).point(lambda v: 255 if v > 26 else 0).filter(ImageFilter.GaussianBlur(3 * SS)); im.paste(hexa(SHALLOW), mask=band.point(lambda v: int(v * a)))
    surf = blur(land, 2.2).point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.GaussianBlur(SS)); im.paste(hexa(SURF), mask=surf.point(lambda v: int(v * .55)))
    im.paste(hexa(SAND_WET), mask=land)
    dry = poly_mask([[(p[0], p[1] + 9) for p in shore] + [(322, edge), (-330, edge)]]); im.paste(hexa(SAND), mask=ImageChops.multiply(land, blur(dry, 2)))
    top = W["promenade"]["y0"]; im.paste(hexa(LAND), mask=ImageChops.multiply(land, poly_mask([[(318, top), (318, edge - 1), (-318, edge - 1), (-318, top)]])))
    d = ImageDraw.Draw(im)
    d.rectangle((*T((300, W["promenade"]["y0"])), *T((-300, W["promenade"]["y1"]))), fill=hexa(PROMENADE))
    pier = W["pier"]; a, b = T((pier["x"] + pier["w"] / 2, pier["y1"])), T((pier["x"] - pier["w"] / 2, pier["y0"])); d.rectangle((a[0] - 9 * K, a[1] - 5 * K, a[0] + 6 * K, b[1] + 5 * K), fill=hexa(PROMENADE)); d.rectangle((*a, *b), fill=hexa(PROMENADE))
    for i in range(0, int(pier["y0"] - pier["y1"]), 4): x = a[0] + i * K; d.line((x, a[1], x, b[1]), fill=hexa(SAND), width=SS)

    # blocks and roads
    for r in W["roads"]: ribbon(d, r["line"], (r["hw"] + r["walk"]) * 2, KERB)
    for blk in W["blocks"]: d.polygon([T(p) for p in blk["outer"]], fill=hexa(KERB)); d.polygon([T(p) for p in blk["inner"]], fill=hexa(GROUND[blk["ground"]]))
    for q in sorted(W["areas"], key=lambda q: q["kind"] == "driveway"): d.polygon([T(p) for p in q["poly"]], fill=hexa(AREA[q["kind"]]))
    for col in (ROAD, AVENUE):
        for r in W["roads"]:
            if (r["n"] > 1) != (col == AVENUE): continue
            ribbon(d, r["line"], r["hw"] * 2, col)
        for n in W["nodes"]:
            hw = max(r["hw"] for r in W["roads"] if n["p"][:2] in (r["line"][0][:2], r["line"][-1][:2])); x, y = T(n["p"]); s = hw * K
            if (hw > 7) == (col == AVENUE): d.ellipse((x - s, y - s, x + s, y + s), fill=hexa(col))
    for r in W["roads"]:
        if r["med"]: ribbon(d, r["line"][3:-3], r["med"], GROUND["lawn"])
        elif r["n"] > 1: ribbon(d, r["line"][2:-2], .5, MARK)

    # trees in the greens
    greens = [b["inner"] for b in W["blocks"] if b["ground"] in ("park", "lawn", "garden")]; busy = poly_mask([q["poly"] for q in W["areas"]]); dot = Image.new("L", im.size, 0); dd = ImageDraw.Draw(dot); field = poly_mask(greens)
    for b in W["blocks"]:
        if b["ground"] not in ("park", "lawn", "garden"): continue
        xs, ys = [p[0] for p in b["inner"]], [p[1] for p in b["inner"]]
        for _ in range(230 if b["ground"] == "park" else 46):
            p = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))); x, y = T(p)
            if field.getpixel((int(x), int(y))) and not busy.getpixel((int(x), int(y))): s = rnd.uniform(1.5, 3.4) * K; dd.ellipse((x - s, y - s, x + s, y + s), fill=rnd.choice((70, 110, 150)))
    im.paste(hexa("3f8f7a"), mask=dot); d = ImageDraw.Draw(im)
    for e in C["walk_edges"]:
        if e["kind"] == "park": d.line([T(C["walk_nodes"][e["a"]]), T(C["walk_nodes"][e["b"]])], fill=hexa("6f7f97"), width=int(2.2 * K))

    # buildings with a soft shadow to the east: the light comes from the sunset
    rects = []
    for b in W["buildings"]:
        w, dp, h = b["dims"]; a = math.radians(b["yaw"]); c, s = math.cos(a), math.sin(a); w, dp = w / 2, dp / 2
        rects.append((h, [(b["p"][0] + u * c - v * s, b["p"][1] + u * s + v * c) for u, v in ((dp, -w), (dp, w), (-dp, w), (-dp, -w))]))
    sh = Image.new("L", im.size, 0); sd = ImageDraw.Draw(sh)
    for h, q in rects:
        o = min(16, 2 + h * .22)
        for t in np.linspace(0, 1, 12): sd.polygon([T((p[0] - o * .25 * t, p[1] + o * t)) for p in q], fill=120)
    im.paste(hexa("0a1028"), mask=sh.filter(ImageFilter.GaussianBlur(1.2 * K))); d = ImageDraw.Draw(im)
    for h, q in rects: t = min(1, h / 60); col = tuple(int(a + (b - a) * t) for a, b in zip(hexa(HOUSE), hexa(TOWER))); d.polygon([T(p) for p in q], fill=col); d.line([T(p) for p in q + q[:2]], fill=hexa(HOUSE_EDGE), width=int(.55 * K), joint="curve")

    im = im.resize((N, N), Image.LANCZOS)
    y, x = np.mgrid[0:N, 0:N]; m = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y)) / N * 2 * HALF; k = np.clip(m / 60, 0, 1)[..., None]; k = k * k * (3 - 2 * k)
    im = Image.fromarray((np.array(im) * k + np.array(hexa(SEA)) * (1 - k)).astype("uint8")); out = os.path.join(R, "SourceArt/UI"); os.makedirs(out + "/_tmp", exist_ok=True)
    im.save(out + "/T_UI_map_vela.png"); im.resize((1100, 1100), Image.LANCZOS).save(out + "/_tmp/map_small.png"); im.crop((1300, 1500, 2300, 2300)).save(out + "/_tmp/map_part.png")

    # street names: one label in the middle of every second block
    seen, rows = {}, []
    for r in W["roads"]:
        i = seen.get(r["id"], 0); seen[r["id"]] = i + 1
        if i % 2 == (0 if r["kind"] == "av" else 1): continue
        a, b = r["line"][len(r["line"]) // 2 - 1], r["line"][len(r["line"]) // 2 + 1]; ang = math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1])); ang = ang - 180 if ang > 45 else ang + 180 if ang <= -135 else ang
        rows.append(f'\t{{ TEXT("{r["name"]}"), {(a[0] + b[0]) / 2:.0f}.f, {(a[1] + b[1]) / 2:.0f}.f, {ang:.1f}f }},')
    names = {r["id"]: r["name"] for r in W["roads"]}
    with open(os.path.join(R, "Source/Sunset/UI/SunsetMapLabels.inl"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// Written by Tools/ui/draw_map.py from the plan of the town. Do not edit.\n// name, north m, east m, angle on the map in degrees\n" + "static const FSunsetStreetLabel GStreetLabels[] = {\n" + "\n".join(rows) + "\n};\nstatic const TPair<const TCHAR*, const TCHAR*> GStreetNames[] = {\n" + "\n".join(f'\t{{ TEXT("{k}"), TEXT("{v}") }},' for k, v in names.items()) + "\n};\n")
    print("map", N, "px,", len(rows), "labels")


if __name__ == "__main__": main()
