"""The town in numbers for the world builder (no Blender, no Unreal in here). Everything is worked out on the straight grid of Tools/city/layout.py ("raw" metres,
x north, y east) and bent with warp() at the very end, so ground, kerbs, markings and props always fit together."""
import json, math, os, random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
W = json.load(open(ROOT + "/SourceArt/City/world.json", encoding="utf-8")); C = json.load(open(ROOT + "/Content/Data/city.json", encoding="utf-8")); B = json.load(open(ROOT + "/Tools/city/buildings.json", encoding="utf-8"))
AV, ST = W["avenues"], W["streets"]; LANE, PARK = 3.4, 2.3; NO_ROAD = {tuple(k) for k in W["no_road"]}
BLK = {b["id"]: b for b in W["blocks"]}                          # id "as": avenue index, street index
PROM0, PROM1, WALL = W["promenade"]["y0"], W["promenade"]["y1"], W["marina"]["wall"]; MAR0 = W["marina"]["y0"]
WALK_N = WALK_S = 3.2                                            # pavement on the outer side of Northshore and Lighthouse St


def warp(x, y):
    f = 1 - 0.65 * min(1, max(0, (y + 270) / 560)); return x + 7 * math.sin(math.pi * (y + 180) / 442), y - 17 * math.cos(math.pi * x / 540) * f


def unwarp(a, b):
    x, y = a, b
    for _ in range(12): p, q = warp(x, y); x += a - p; y += b - q
    return x, y


def turn(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); a, b = warp(x - c, y - s), warp(x + c, y + s); return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def unturn(x, y, yaw):
    """Raw yaw of something that looks along yaw in the bent town, standing at raw (x, y)."""
    a, b = warp(x, y); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); p, q = unwarp(a - c, b - s), unwarp(a + c, b + s); return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


SEA_Y = lambda x: -268 + 5 * math.sin(x / 47) + 3 * math.sin(x / 19)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))


def sd_rrect(x, y, x0, x1, y0, y1, r):
    """Signed distance to a rounded rectangle, positive INSIDE."""
    dx, dy = abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return -(math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r)


# ---------------------------------------------------------------- islands: everything with a kerb around it
R0 = 3.4                                                          # corner radius at the kerb
islands = []                                                      # dicts: rect, r (corner radius), id
for b in W["blocks"]:
    x0, x1, y0, y1 = b["rect"]
    if b["id"] == "01": continue
    if b["id"] == "00": x1 = BLK["01"]["rect"][1]                 # Calle Luna joins both blocks
    islands.append(dict(id=b["id"], rect=(x0, x1, y0, y1), r=R0, kind="block"))
EDGE = 420.0
ROADS = dict(x0=ST[0]["x"] - ST[0]["hw"], x1=ST[-1]["x"] + ST[-1]["hw"], y0=AV[0]["y"] - AV[0]["hw"], y1=AV[-1]["y"] + AV[-1]["hw"])
OUT_R = 9.0                                                       # outer bend of the four corner junctions


def d_outer(x, y):
    """Distance inside the outline of the road network (negative outside: promenade, marina, north and south strips)."""
    return sd_rrect(x, y, ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"], OUT_R)


medians = []
for r in W["roads"]:
    if not r["med"]: continue
    av = r["kind"] == "av"; A = next(q for q in (AV if av else ST) if q["id"] == r["id"]); a0, a1 = r["n0"], r["n1"]
    lo, hi = (ST[a0 // 5]["x"], ST[a1 // 5]["x"]) if av else (AV[a0 % 5]["y"], AV[a1 % 5]["y"]); lo, hi = lo + r["cut0"] + 5.2, hi - r["cut1"] - 5.2; h = r["med"] / 2 - .28; c = A["y"] if av else A["x"]
    medians.append(dict(id=r["id"], kind="median", av=av, rect=(lo, hi, c - h, c + h) if av else (c - h, c + h, lo, hi), r=h - .02))
islands += medians
lots = [a for a in W["areas"] if a["kind"] == "lot"]; drives = [a for a in W["areas"] if a["kind"] == "driveway"]; pools = [a for a in W["areas"] if a["kind"] == "pool"]; pond = next(a for a in W["areas"] if a["kind"] == "pond")
LUNA = next(a for a in W["areas"] if a["kind"] == "pedstreet")["rect"]
houses = [b for b in W["buildings"] if b["mesh"].startswith(("house", "villa"))]


def points(mesh, _c={}):
    """Named points of a building model (its sidecar file), Blender axes: x front, y left."""
    if mesh not in _c: f = f"{ROOT}/SourceArt/Models/buildings/{mesh}.json"; _c[mesh] = json.load(open(f, encoding="utf-8")).get("points", {}) if os.path.exists(f) else {}
    return _c[mesh]


for _b in W["buildings"]: _b["mirror"] = False                    # every house has its garage on the left, and the driveways of the plan follow that: nothing is mirrored any more


def spot(b, name, default=(0, 0)):
    """Raw place of a named point of a building that stands in the plan."""
    p = points(b["mesh"]).get(name) or default; x, y, yaw = b["raw"]; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); r = p[1] if b["mirror"] else -p[1]; return x + p[0] * c - r * s, y + p[0] * s + r * c


def foot(b, m=0.0):
    """Raw footprint rectangle of a building (its yaw is a multiple of 90 on the grid)."""
    x, y, yaw = b["raw"]; w, d, _ = b["dims"]; c = abs(math.cos(math.radians(yaw))) > .5; hx, hy = ((d / 2, w / 2) if c else (w / 2, d / 2)); return (x - hx - m, x + hx + m, y - hy - m, y + hy + m)


# ================================================================ block interiors: areas (material, rect) and planting beds (kind, rect), block by block
areas, beds, paths, trees_free = [], [], [], []                  # areas: (material, (x0, x1, y0, y1), priority); trees_free: (species group, x, y)
I = {k: b["rect_in"] for k, b in BLK.items()}


def area(mat, x0, x1, y0, y1, pr=0.0): areas.append((mat, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)), pr))
def bed(kind, x0, x1, y0, y1): beds.append((kind, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1))))
def tree(kind, *pts): trees_free.extend((kind, x, y) for x, y in pts)


def passage(x0, x1, y0, y1, kind="tropic", path=1.8, mat="Coral"):
    """Garden passage between two buildings, running in y: a path in the middle and a planted bed on both sides."""
    area(mat, x0, x1, y0, y1, .2); w = (x1 - x0 - path) / 2 - .12
    if w > .7: bed(kind, x0 + .12, x0 + .12 + w, y0 + .5, y1 - .5); bed(kind, x1 - .12 - w, x1 - .12, y0 + .5, y1 - .5)


def front_beds(blk, b, y0, y1, kind="flowers", door=2.2, trim=.4):
    """Low planters between the pavement and a terrace, open in front of the door."""
    f = foot(b); c = spot(b, "door")[0]
    for a, e in ((f[0] + trim, c - door), (c + door, f[1] - trim)):
        if e - a > 1.6: bed(kind, a, e, y0, y1)


def of(blk, mesh, i=0): return [b for b in W["buildings"] if b["block"] == blk and b["mesh"] == mesh][i]


# ---- 00, 01: the hotels of Sunset Drive; every hotel has its own terrace floor
for blk, floors in (("00", dict(deco_tropic="Terrazzo", deco_seabreeze="Coral", deco_marlin="Deco", cafe_palmera="Luna")), ("01", dict(deco_coralline="Coral", deco_miramar="Deco", deco_flamenca="Terrazzo"))):
    x0, x1, y0, y1 = I[blk]; area("Slab", x0, x1, y0, -161.35)
    for m, fl in floors.items():
        b = of(blk, m); f = foot(b); area(fl, f[0] - .5, f[1] + .5, y0, f[2] + .3, .1)
        if m != "cafe_palmera": front_beds(blk, b, y0 + .05, y0 + .85)
passage(-217.0, -211.0, -161.0, -138.0); passage(-189.0, -183.0, -161.0, -138.0); passage(-163.0, -157.0, -161.0, -140.0)
bed("palms", -240.4, -235.5, -164.8, -141); area("Lawn", -240.95, -233, -141, -72, .1); area("Coral", -143, -137.05, -165.85, -128, .2); bed("tropic", -142.6, -138.2, -146.5, -129.5)
bed("hedge", -226.5, -146.5, -99.7, -98.5); area("Lawn", -194.6, -181.4, -97.9, -72.2, .1); area("Coral", -189.0, -187.2, -99.9, -71.45, .3); tree("shade", (-191.6, -91), (-184.4, -80)); area("Coral", -150.6, -137.05, -97.9, -71.45, .1); bed("flowers", -147.5, -141.5, -92, -83); tree("flower", (-144.5, -87.5))
passage(-89.4, -84.9, -161.0, -139.5); passage(-58.1, -53.7, -161.0, -139.5); area("Coral", -118.95, -113.8, -165.85, -100, .2); bed("tropic", -118.4, -114.2, -160.5, -141)
bed("palms", -23.0, -19.0, -160.5, -134); area("Lawn", -36.8, -33.2, -128, -101, .1); bed("hedge", -36.6, -35.4, -127.5, -100.5); bed("hedge", -54.2, -37.2, -99.6, -98.4); bed("hedge", -90.2, -54.8, -99.6, -98.4); area("Lawn", -118.6, -113.2, -99.5, -72.3, .1)
tree("shade", (-116, -92), (-116, -80)); area("Coral", -54.3, -48.5, -86, -71.45, .2); bed("flowers", -53.0, -49.6, -84, -75)
# ---- 02: the neon district: dark, polished, with a pocket plaza between club and bars
x0, x1, y0, y1 = I["02"]; area("Slab", x0, x1, y0, -162.85); area("Terrazzo", 13.5, 39.3, y0, -162.6, .1); area("PlazaDark", 43.6, 71.6, y0, -162.6, .1); area("Coral", 75.8, 105.8, y0, -162.6, .1)
area("PlazaDark", 38.4, 44.6, -162.85, -134, .2); bed("tropic", 42.6, 44.4, -160, -137); area("PlazaDark", 70.6, 76.8, -165.85, -122.5, .2); bed("palms", 72.4, 75.0, -158, -140); bed("palms", 105.4, 110.5, -160, -128)
bed("hedge", 28.5, 103.5, -99.6, -98.4); area("Lawn", 8.4, 23, -92.8, -72.2, .1); tree("shade", (15.5, -86), (15.5, -77)); area("Coral", 51.4, 65.8, -97.9, -71.45, .1); bed("flowers", 55, 62, -93, -84); tree("flower", (58.5, -88.5)); area("Lawn", 96.4, 110.7, -98, -72.0, .1); tree("shade", (103.5, -90), (103.5, -79))
bed("tropic", 23.6, 27.4, -131, -123)
# ---- 03: condos on a lawn with a pool deck
x0, x1, y0, y1 = I["03"]; area("Deco", 150.5, 160.1, y0, -156.8, .2); area("Deco", 207.8, 217.4, y0, -156.8, .2); POOLDECK = (173.2, 193.4, -156.5, -134.5); area("DeckY", *POOLDECK, .2)
for a, e in ((130, 148.5), (162, 205.5), (219.5, 240)): bed("palms", a, e, -165.2, -161.4)
bed("hedge", 173.4, 193.2, -157.9, -156.8); bed("tropic", 171.2, 172.9, -156, -135); bed("hedge", 137.0, 138.4, -126, -102); bed("hedge", 140.5, 235.5, -119.8, -118.5); bed("hedge", 140.5, 193, -101.4, -100.2); area("Slab", 140.3, 172, -136.8, -133.4, .1); area("Slab", 194, 231, -136.8, -133.4, .1)
area("Coral", 173.6, 192.4, -99.5, -71.45, .1); bed("flowers", 179, 187, -94, -84); tree("shade", (175.6, -80), (190.4, -80), (131.8, -148), (131.8, -112), (238, -150), (226, -84), (236.5, -88), (145, -84), (134, -86), (134, -76)); tree("palm", (165.5, -131), (205, -131), (150, -131), (221, -131))
# ---- 10: homes around a courtyard, garden character
x0, x1, y0, y1 = I["10"]; area("Slab", -186.2, -149.2, -52.55, -50.6, .1); bed("hedge", -231.5, -146.5, -17.8, -16.5); bed("hedge", -231.5, -146.5, 14.4, 15.6); area("Yard", -198, -184.3, -52.55, -16.2, .1); bed("flowers", -195, -187.5, -47, -38); tree("shade", (-191, -30), (-191, -22)); tree("flower", (-191.2, -42.5))
area("Slab", -151.5, -146.6, 15.8, 39.45, .05); area("Slab", -190, -176.2, 15.8, 39.45, .05); bed("flowers", -186.5, -180, 27, 34); tree("shade", (-183, 20), (-142, -40), (-142, -20), (-142, 24), (-233, -44), (-237, -28), (-235, 24), (-237, 33)); tree("palm", (-142.5, -49), (-142.5, 36), (-237, -49), (-237, 10), (-237, -13))
for a, e, u, v in ((-226, -199, -52.4, -51.0), (-183.4, -170.5, -52.4, -51.0), (-165, -152.2, -52.4, -51.0)): bed("flowers", a, e, u + .1, v + .35)
# ---- 11: small shops and flats on Coralline
x0, x1, y0, y1 = I["11"]; area("Coral", -60.4, -57.4, y0, -37, .1); area("Coral", -85.7, -82.6, y0, -37, .1); bed("hedge", -111.5, -38.5, -25.7, -24.4); bed("hedge", -111.5, -106, 6.4, 7.6); area("Lawn", -118.8, -106, 13, 39.3, .1); tree("shade", (-112.2, 20), (-112.2, 32)); area("Lawn", -72.6, -60.3, 13, 39.3, .1); area("Coral", -67.4, -65.6, 6.2, 39.45, .3); tree("shade", (-70.2, 24), (-62.8, 24)); area("Lawn", -31, -18.6, 8, 39.3, .1); tree("shade", (-24.6, 13.5))
bed("hedge", -72.6, -38.5, 6.4, 7.6); area("Lawn", -118.8, -116.4, -52.4, -26, .1); area("Lawn", -37, -33.4, -24, 6, .1); bed("tropic", -36.8, -35.2, -23, 5.5)
# ---- 12: downtown plaza between the towers, 21: civic square. Big light stone with dark bands
for b, sx, sy in (("12", 9.4, 11.5), ("21", 9.4, 11.5)):
    x0, x1, y0, y1 = I[b]; n, m = round((x1 - x0) / sx), round((y1 - y0) / sy)
    for i in range(1, n): x = x0 + (x1 - x0) * i / n; area("PlazaDark", x - .22, x + .22, y0, y1, -.2)
    for i in range(1, m): y = y0 + (y1 - y0) * i / m; area("PlazaDark", x0, x1, y - .22, y + .22, -.2)
FOUNTAIN = (56.0, -12.0)
for x, y0_, y1_ in ((17.5, -50.5, -44), (17.5, -36, -27)): bed("flowers", x - 1.3, x + 1.3, y0_, y1_)
for r in ((49.5, 58.5, -46, -40), (49.5, 58.5, -33, -27), (12.5, 18.5, 8, 30), (52.5, 68.5, 14, 17.4), (52.5, 68.5, 24.5, 28), (97.5, 107.5, -44, -38), (97.5, 107.5, -31, -25)): bed("plaza", *r)
for r in ((99.5, 107.5, 4, 8.5), (99.5, 107.5, 19, 23.5)): bed("palms", *r)
for r in ((24, 30, -20.5, -16), (36, 42, -20.5, -16), (80, 86, -17.5, -13), (92, 98, -17.5, -13)): bed("plaza", *r)
for r in ((-44.5, -37, 64, 76), (-32, -24.5, 64, 76), (-44.5, -37, 128, 140), (-32, -24.5, 128, 140), (-98.5, -92, 64, 72), (-112, -105.5, 64, 72), (-98.5, -92, 128, 140), (-112, -105.5, 128, 140), (-47, -41, 146, 152), (-35.5, -29.5, 146, 152), (-25.5, -20.5, 146, 152)): bed("plaza", *r)
for r in ((-86, -72, 62.0, 64.2), (-65, -51, 62.0, 64.2)): bed("flowers", *r)
bed("hedge", -58, -46, 98.9, 99.9); bed("hedge", -58.5, -47, 122.2, 122.9); area("Lawn", -46.5, -22, 82, 122, .1); tree("shade", (-40.5, 88), (-28.5, 88), (-40.5, 102), (-28.5, 102), (-40.5, 116), (-28.5, 116)); area("PlazaDark", -35.6, -33.4, 60.6, 155.9, .3)
# ---- 20: industry
area("Lawn", -240.9, -233.4, 60.7, 111, .1); area("Lawn", -240.9, -233.4, 117, 155.8, .1); tree("palm", (-237, 66), (-237, 84), (-237, 138), (-237, 150)); area("Lawn", -149.8, -146, 88.5, 131, .1); bed("weeds", -149.6, -138.2, 88.8, 131); area("Asphalt", -202, -182.6, 61, 100, .1); area("Lawn", -201.8, -198.5, 61, 99, .2); area("Lawn", -185.5, -182.6, 88, 99.5, .2)
area("Lawn", -195.6, -182.4, 131.9, 155.7, .1); tree("shade", (-189, 138), (-189, 149)); area("Lawn", -150.8, -146, 132, 155.8, .1)
# ---- 22, 23: car park deck, flats, supermarket
area("Lawn", 60, 69.6, 62, 82.4, .1); tree("shade", (64.8, 66), (64.8, 77)); area("Lawn", 100.4, 110.7, 60.8, 114.8, .1); tree("palm", (105.5, 66), (105.5, 76), (105.5, 86), (105.5, 100)); area("Lawn", 60.4, 96, 97, 114.8, .1); tree("shade", (70, 105), (80, 105), (90, 105)); area("Lawn", 96.4, 110.7, 123.2, 155.7, .1); tree("shade", (103.5, 130), (103.5, 145)); area("Lawn", 60.2, 67.6, 123.2, 155.7, .1); tree("flower", (64, 132), (64, 146))
area("Lawn", 68.2, 95.8, 123.2, 136.6, .1); tree("shade", (75, 130), (88, 130)); bed("hedge", 14.5, 59.5, 132.4, 133.6); area("Lawn", 8.4, 13.5, 100, 155.8, .1); area("Lawn", 8.4, 18.6, 62, 99, .1); tree("palm", (13, 66), (13, 76), (13, 86), (11, 104), (11, 118), (11, 132), (11, 146)); bed("flowers", 71, 82.6, 60.9, 62.2); bed("flowers", 87.4, 99, 60.9, 62.2)
area("Lawn", 129.2, 164, 60.7, 88, .1); area("Lawn", 206, 240.8, 60.7, 91.4, .1); tree("palm", (134, 65), (142, 65), (150, 65), (158, 65), (212, 65), (220, 65), (228, 65), (236, 65)); tree("shade", (146, 78), (223, 78)); area("Plaza", 164.2, 205.8, 60.55, 66.6, .1); bed("flowers", 160, 164, 61.5, 66); bed("flowers", 206.2, 210, 61.5, 66)
area("Lawn", 129.2, 163.6, 121.6, 155.8, .1); area("Lawn", 206.4, 240.8, 121.6, 155.8, .1); tree("shade", (137, 130), (137, 146), (150, 138), (216, 130), (230, 138), (219, 148)); bed("hedge", 138.5, 163.5, 120.4, 121.4); bed("hedge", 206.5, 235.5, 120.4, 121.4)


# ---- 30 .. 33: homes. Every house has a parcel to the middle of the block, a garden path, a terrace behind it and its driveway
GARDEN_MID = 214.6
parcels = []
for blk in ("30", "31", "32", "33"):
    x0, x1, y0, y1 = I[blk]
    for side in (0, 1):
        hs = sorted((b for b in houses if b["block"] == blk and (b["raw"][2] > 0) == bool(side)), key=lambda b: b["raw"][0])
        for i, b in enumerate(hs):
            f = foot(b); lo = x0 if i == 0 else (foot(hs[i - 1])[1] + f[0]) / 2; hi = x1 if i == len(hs) - 1 else (f[1] + foot(hs[i + 1])[0]) / 2; s = 1 if side else -1; k = W["buildings"].index(b); cx = b["raw"][0]; dx = min(max(spot(b, "door")[0], f[0] + (1.6 if s > 0 else 4.4)), f[1] - (4.4 if s > 0 else 1.6))
            front, back, edge = (f[3], f[2], y1) if side else (f[2], f[3], y0); parcels.append(dict(b=k, dx=dx, rect=(lo, hi, min(edge, GARDEN_MID), max(edge, GARDEN_MID)), side=s, front=front, back=back, edge=edge, blk=blk, first=i == 0, last=i == len(hs) - 1))
            area(["Slab", "Coral", "Plaza"][k % 3], dx - .75, dx + .75, front, edge, .3); area(["Slab", "DeckX", "Coral", "Plaza"][k % 4], f[0] + 1.2, f[1] - 1.2, back, back - s * (3.4 if b["mesh"].startswith("house") else 4.2), .2)
            q = 1.15; ox = cx + s * (b["dims"][0] / 2 - 2.2)                       # beds under the front windows, left and right of the path, not in the driveway
            for a, e in ((f[0] + .3 if s > 0 else ox + 1.9, min(dx, cx) - 1.0), (max(dx, cx) + 1.0, ox - 1.9 if s > 0 else f[1] - .3)):
                if e - a > 1.5: bed(["flowers", "tropic", "hedge"][k % 3], a, e, front + s * .15, front + s * (.15 + q))
for p in pools:                                                        # terraces around the villa pools
    if p["name"] == "villa": x0, x1, y0, y1 = p["rect"]; area("Plaza", x0 - 1.6, x1 + 1.6, y0 - 1.5, y1 + 1.5, .25)


# ================================================================ car parks: sunk to street level, exits, bays, islands
LOT_Z = .02
lot_of = {}                                                      # block id -> lot
for l in lots:
    c = ((l["rect"][0] + l["rect"][1]) / 2, (l["rect"][2] + l["rect"][3]) / 2); l["blk"] = next(k for k, b in BLK.items() if b["rect"][0] < c[0] < b["rect"][1] and b["rect"][2] < c[1] < b["rect"][3]); lot_of[l["blk"]] = l
cuts, corridors = [], []                                         # cuts: lowered kerbs


def cut(kind, u_axis, uc, hw, fl, n0, sg, D, ztop, **k): cuts.append(dict(kind=kind, ax=u_axis, uc=uc, hw=hw, fl=fl, n0=n0, sg=sg, D=D, ztop=ztop, **k))


def corridor(blk, side, c, hw, to):
    """Street-level lane from a car park to the street. side: the block edge it leaves through; c: its middle; to: where it meets the car park."""
    x0, x1, y0, y1 = BLK[blk]["rect"]; wl = {"S": I[blk][0] - x0, "N": x1 - I[blk][1], "W": I[blk][2] - y0, "E": y1 - I[blk][3]}[side]
    r = {"S": (x0 - 1.2, to, c - hw, c + hw), "N": (to, x1 + 1.2, c - hw, c + hw), "W": (c - hw, c + hw, y0 - 1.2, to), "E": (c - hw, c + hw, to, y1 + 1.2)}[side]; corridors.append(dict(rect=r, side=side, blk=blk, c=c, hw=hw))
    ax, n0, sg = {"S": ("y", x0, 1), "N": ("y", x1, -1), "W": ("x", y0, 1), "E": ("x", y1, -1)}[side]; cut("lot", ax, c, hw, 1.3, n0, sg, wl, LOT_Z)


corridor("00", "S", -114.0, 3.0, -231.9); corridor("01", "E", -93.65, 2.75, -100.1); corridor("02", "N", -111.0, 3.0, 103.9); corridor("03", "N", -107.6, 3.0, 235.9); corridor("10", "S", -1.0, 3.0, -231.9); corridor("11", "S", -9.0, 3.0, -111.9)
corridor("20", "S", 114.0, 3.4, -231.9); corridor("21", "S", 111.0, 3.0, -111.9); corridor("22", "N", 119.0, 3.0, 59.9); corridor("23", "S", 106.0, 3.0, 138.1); corridor("23", "N", 106.0, 3.0, 235.9)
DRIVES = [("20", "W", -218.3, 3.1, 61.6), ("20", "W", -211.6, 2.6, 61.6), ("20", "W", -176.0, 3.6, 61.6), ("20", "W", -156.0, 3.6, 61.6), ("21", "E", -82.0, 2.4, 147.4), ("21", "E", -55.6, 2.4, 147.4), ("22", "W", 29.5, 3.3, 62.6), ("22", "W", 48.7, 3.3, 62.6), ("23", "W", 185.0, 2.8, 66.6)]
for _b in W["buildings"]:                                        # garages and loading docks in the fronts
    for _m, _n, _hw in (("apt_modern_a", "garage", 2.5), ("condo_palm", "garage", 2.7), ("apt_modern_b", "car_2", 4.2), ("warehouse", "dock_2", 5.7), ("warehouse", "gate", 2.3)):
        if _b["mesh"] == _m and _n in points(_m): f = foot(_b); w = _b["raw"][2] < 0; DRIVES.append((_b["block"], "W" if w else "E", spot(_b, _n)[0], _hw, f[2] + .2 if w else f[3] - .2))
drive_areas = []                                                 # (rect, priority) concrete drives from the kerb to a building
for blk, side, c, hw, to in DRIVES:
    x0, x1, y0, y1 = BLK[blk]["rect"]; n0, sg = (y0, 1) if side == "W" else (y1, -1); wl = I[blk][2] - y0 if side == "W" else y1 - I[blk][3]; cut("drive", "x", c, hw, .9, n0, sg, wl, .15, blk=blk); drive_areas.append((c - hw, c + hw, min(n0, to), max(n0, to)))
area("Yard", -227.5, -202.5, 60.55, 61.6, .1); area("Yard", -181.5, -150.5, 60.55, 88, .15); area("Asphalt", -84.4, -52.6, 147.8, 154.2, .3); area("Yard", -227, -150.9, 153.8, 155.95, .15)
for d in drives:
    x0, x1, y0, y1 = d["rect"]; e = y0 < 200; k0 = BLK["30"]["rect"][2] if e else BLK["30"]["rect"][3]; cut("drive", "x", (x0 + x1) / 2, 1.75, .7, k0, 1 if e else -1, 3.0, .15); drive_areas.append((x0 - .15, x1 + .15, max(y0, k0) if e else y0, y1 if e else min(y1, k0)))

def cut_beds():
    """Takes the drives out of planting beds that lie in their way."""
    out = []
    for kind, (x0, x1, y0, y1) in beds:
        parts = [(x0, x1)]
        for a, b, c, d in drive_areas:
            if c < y1 and d > y0: parts = [q for u, v in parts for q in ((u, min(v, a - .35)), (max(u, b + .35), v)) if q[1] - q[0] > .9] if any(a < v and b > u for u, v in parts) else parts
        out += [(kind, (u, v, y0, y1)) for u, v in parts]
    beds[:] = out


cut_beds()
lot_islands = []                                                 # kerbed green islands inside the car parks: (rect, r)
bays = [dict(raw=unwarp(*p["p"][:2]), **p) for p in C["parking"]]
for b in bays: b["raw_yaw"] = round(unturn(*b["raw"], b["yaw"]) / 90) * 90
for l in lots:
    x0, x1, y0, y1 = l["rect"]; w = y1 - y0; m = (y0 + y1) / 2; l["aisle"] = m if w > 16 else y0 + 5.4 + (w - 5.4) / 2
    if w > 25: h = min(1.6, (w - 10.8 - 13.4) / 2); lot_islands.append(((x0 + 9.5, x1 - 9.5, m - h, m + h), h - .02))
    n = int((x1 - x0 - 1) / 2.7); g = (x1 - x0 - n * 2.7) / 2
    for y in ([(y0, y0 + 5.0)] + ([(y1 - 5.0, y1)] if w > 16 else [])):
        for a, e in ((x0 - .3, x0 + g - .12), (x1 - g + .12, x1 + .3)):
            if e - a > .8: lot_islands.append(((a, e, y[0] - .3, y[1]) if y[0] == y0 else (a, e, y[0], y[1] + .3), .35))
blocked_bays = [i for i, b in enumerate(bays) if any(r["rect"][0] - (3 if r["side"] in "SN" else .9) < b["raw"][0] < r["rect"][1] + (3 if r["side"] in "SN" else .9) and r["rect"][2] - (3 if r["side"] in "WE" else .9) < b["raw"][1] < r["rect"][3] + (3 if r["side"] in "WE" else .9) for r in corridors)
                or (b["kind"] == "street" and any(abs(b["raw"][0 if c["ax"] == "x" else 1] - c["uc"]) < c["hw"] + 2.6 and abs(b["raw"][1 if c["ax"] == "x" else 0] - c["n0"]) < 2.4 for c in cuts))]
for r, rad in lot_islands: islands.append(dict(id="lot", kind="lot", rect=r, r=rad))

# ================================================================ crossings (real ones, straight across the road) and their lowered kerbs
crossings = []                                                   # dict(ax: axis walked along, c: middle on the other axis, a0, a1: from kerb to kerb, hw, node, lights)
CW = 1.6                                                         # half width of a crossing
for s, S in enumerate(ST):
    for a, A in enumerate(AV):
        n = s * 5 + a; li = C["nodes"][n]["lights"]
        for side, t in ((1, s), (-1, s - 1)):                    # across the avenue, north and south of the junction
            if not (0 <= t < 4): continue
            w = S["walk"]; crossings.append(dict(ax="y", c=S["x"] + side * (S["hw"] + max(w / 2, CW + .1)), a0=A["y"] - A["hw"], a1=A["y"] + A["hw"], hw=CW, node=n, lights=li, road=A["id"]))
        for side, t in ((1, a), (-1, a - 1)):                    # across the street, east and west
            if not (0 <= t < 4) or ("st", s, t) in NO_ROAD or (s in (0, 4) and a in (0, 4)): continue
            w = A["walk"]; crossings.append(dict(ax="x", c=A["y"] + side * (A["hw"] + max(w / 2, CW + .1)), a0=S["x"] - S["hw"], a1=S["x"] + S["hw"], hw=CW, node=n, lights=li, road=S["id"]))
for c in crossings:
    for n0, sg in ((c["a0"], -1), (c["a1"], 1)): cut("ramp", "x" if c["ax"] == "y" else "y", c["c"], c["hw"] - .1, 1.1, n0, sg, 1.5, .15)
cut("ramp", "y", AV[0]["y"], 0, 0, -9999, 1, 1, .15); cuts.pop()

# ================================================================ surface heights
CROWN = ((0, .35, .75), (-.045, -.03, 0.0))           # gutter, a short fall towards it, then level: a long flat fall away from the evening sun shades itself in the shadow map
KERB = ((0, .03, .055), (0, .84, 1.0)); RINGS = (0, .03, .055, .18)
import numpy as np


def srr(X, Y, r, rad):
    x0, x1, y0, y1 = r; dx, dy = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + rad, np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + rad; return -(np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - rad)


def s_road(X, Y):
    s = srr(X, Y, (ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"]), OUT_R)
    for i in islands:
        if i["kind"] == "block": s = np.minimum(s, -srr(X, Y, i["rect"], i["r"]))
    return s


def s_low(X, Y):
    """Positive on street level (roads, car parks, their exits), negative on everything that is a kerb higher."""
    s = s_road(X, Y)
    for l in lots: s = np.maximum(s, srr(X, Y, l["rect"], .5))
    for c in corridors: s = np.maximum(s, srr(X, Y, c["rect"], .05))
    for i in islands:
        if i["kind"] != "block": s = np.minimum(s, -srr(X, Y, i["rect"], i["r"]))
    return s


def smooth_np(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


POOL_D = 1.45
POND = (147.5, -6.0)                                             # middle; the outline is a wobbly ellipse


def s_pond(X, Y):
    a = np.arctan2(X - POND[0], Y - POND[1]); r = 1 + .10 * np.sin(2 * a + .6) + .07 * np.sin(3 * a + 2) ; d = np.hypot((X - POND[0]) / 9.0, (Y - POND[1]) / 17.0) / r; return (1 - d) * 10.5


def pool_rect(p):
    x0, x1, y0, y1 = p["rect"]
    if p["name"] == "condo": return (177.6, 189.6, -151.5, -139.5)
    return (x0, x1, y0, y1)


def height(X, Y, detail=True):
    """Height of the town floor at raw points (numpy arrays). detail False: without kerbs, for shading normals."""
    X, Y = np.asarray(X, float), np.asarray(Y, float); r, s = s_road(X, Y), s_low(X, Y); zr = np.interp(r, CROWN[0], CROWN[1])
    zl = np.where(r >= 0, zr, np.minimum(LOT_Z, -.045 + .045 * -r)); zp = np.full(X.shape, .15); sr = -r
    for c in cuts:
        U, N = (X, Y) if c["ax"] == "x" else (Y, X); u = np.abs(U - c["uc"]); near = (u < c["hw"] + c["fl"]) & (np.abs(N - c["n0"]) < 9) & ((N - c["n0"]) * c["sg"] > -.5)
        if not near.any(): continue
        m = np.clip((c["hw"] + c["fl"] - u[near]) / c["fl"], 0, 1); S_ = np.maximum(0, (N[near] - c["n0"]) * c["sg"]) if c["kind"] != "ramp" else np.maximum(0, sr[near]); D = c["D"]
        if c["kind"] == "ramp": t = np.interp(S_, [0, .055, D], [-.030, -.030, .15])
        elif c["kind"] == "drive": t = np.interp(S_, [0, .055, .9, D], [-.026, -.026, .06, .15])
        else: t = np.interp(S_, [0, 1.45], [-.03, c["ztop"]]); m = m * np.clip((D + 1.2 - S_) / 1.2, 0, 1)
        zp[near] = np.minimum(zp[near], .15 + (t - .15) * m)
    if not detail: return np.where(s >= 0, zl, zp)
    z = np.where(s >= 0, zl, zl + (zp - zl) * np.interp(-s, *KERB))
    for k, q in beds: d = srr(X, Y, q, .12); z = z + np.interp(d, [0, .012, .024, .10, .115], [0, .075, .085, .085, .05])
    for p in pools: d = srr(X, Y, pool_rect(p), .6); z = z + np.interp(d, [0, .012, .34, .37], [0, .012, .012, -POOL_D])
    d = s_pond(X, Y); z = z - 1.15 * smooth_np(0, 3.2, d) + .06 * smooth_np(-1.2, -.3, d) * smooth_np(.6, .1, d); return z


# the same for few points, fast: only features of the neighbourhood are looked at (dressing asks ten thousand times)
_near = {}


def around(x, y):
    k = (int(x // 12), int(y // 12))
    if k not in _near:
        cx, cy = k[0] * 12 + 6, k[1] * 12 + 6; t = lambda r, m=20: r[0] - m < cx < r[1] + m and r[2] - m < cy < r[3] + m; cr = lambda c: (c["uc"] - c["hw"], c["uc"] + c["hw"], c["n0"] - 6, c["n0"] + 6) if c["ax"] == "x" else (c["n0"] - 6, c["n0"] + 6, c["uc"] - c["hw"], c["uc"] + c["hw"])
        _near[k] = dict(isl=[i for i in islands if t(i["rect"])], lots=[l for l in lots if t(l["rect"])], cor=[c for c in corridors if t(c["rect"])], cuts=[c for c in cuts if t(cr(c))], beds=[q for _, q in beds if t(q)], pools=[p for p in pools if t(p["rect"])])
    return _near[k]


def lows(x, y):
    """(s_road, s_low) at one point."""
    n = around(x, y); r = sd_rrect(x, y, ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"], OUT_R)
    for i in n["isl"]:
        if i["kind"] == "block": r = min(r, -sd_rrect(x, y, *i["rect"], i["r"]))
    s = r
    for l in n["lots"]: s = max(s, sd_rrect(x, y, *l["rect"], .5))
    for c in n["cor"]: s = max(s, sd_rrect(x, y, *c["rect"], .05))
    for i in n["isl"]:
        if i["kind"] != "block": s = min(s, -sd_rrect(x, y, *i["rect"], i["r"]))
    return r, s


def _ip(x, X, Y):
    if x <= X[0]: return Y[0]
    for a, b, c, d in zip(X, X[1:], Y, Y[1:]):
        if x <= b: return c + (d - c) * (x - a) / (b - a)
    return Y[-1]


def height1(x, y):
    n = around(x, y); r, s = lows(x, y); zl = _ip(r, *CROWN) if r >= 0 else min(LOT_Z, -.045 + .045 * -r)
    if s >= 0: z = zl
    else:
        zp = .15
        for c in n["cuts"]:
            u, N = (x, y) if c["ax"] == "x" else (y, x); u = abs(u - c["uc"]); q = (N - c["n0"]) * c["sg"]
            if u > c["hw"] + c["fl"] or abs(q) > 9 or q < -.5: continue
            m = min(1, max(0, (c["hw"] + c["fl"] - u) / c["fl"])); S_ = max(0, q) if c["kind"] != "ramp" else max(0, -r); D = c["D"]
            if c["kind"] == "ramp": t = _ip(S_, (0, .055, D), (-.03, -.03, .15))
            elif c["kind"] == "drive": t = _ip(S_, (0, .055, .9, D), (-.026, -.026, .06, .15))
            else: t = _ip(S_, (0, 1.45), (-.03, c["ztop"])); m *= min(1, max(0, (D + 1.2 - S_) / 1.2))
            zp = min(zp, .15 + (t - .15) * m)
        z = zl + (zp - zl) * _ip(-s, *KERB)
    for q in n["beds"]: z += _ip(sd_rrect(x, y, *q, .12), (0, .012, .024, .10, .115), (0, .075, .085, .085, .05))
    for p in n["pools"]: z += _ip(sd_rrect(x, y, *pool_rect(p), .6), (0, .012, .34, .37), (0, .012, .012, -POOL_D))
    if abs(x - POND[0]) < 14 and abs(y - POND[1]) < 24: z += float(height(np.array([x]), np.array([y]))[0]) - z
    return z


# ================================================================ trees along the streets (the pits are part of the ground)
lamps = [dict(raw=unwarp(*l["p"][:2]), **l) for l in C["street_lights"]]; seats = [dict(raw=unwarp(*l["p"][:2]), **l) for l in C["seats"]]; heads = [dict(raw=unwarp(*l["p"][:2]), **l) for l in C["signals"]]; pois = [dict(raw=unwarp(*l["p"][:2]), **l) for l in C["pois"]]
links = []                                                       # road pieces between two junctions in raw metres
for r in W["roads"]:
    av = r["kind"] == "av"; A = next(q for q in (AV if av else ST) if q["id"] == r["id"]); a0, a1 = r["n0"], r["n1"]
    lo, hi = (ST[a0 // 5]["x"], ST[a1 // 5]["x"]) if av else (AV[a0 % 5]["y"], AV[a1 % 5]["y"]); links.append(dict(id=r["id"], av=av, c=A["y"] if av else A["x"], lo=lo, hi=hi, e0=lo + r["cut0"], e1=hi - r["cut1"], hw=r["hw"], med=r["med"], n=r["n"], park=r["park"], walk=r["walk"], n0=a0, n1=a1))
at = lambda k, t, o: (t, k["c"] + o) if k["av"] else (k["c"] + o, t)   # point on a link: t along it, o to the side (+: north / east)
street_trees = []                                                # dict(kind, raw, pit)


def kerb_free(k, side, t, m=.6, o=None):
    """Is there room for something on the pavement edge of a link at t (no lamp, signal, lowered kerb or doorway)?"""
    n0 = k["c"] + side * k["hw"]; u, v = (0, 1) if k["av"] else (1, 0)
    if any(c["ax"] == ("x" if k["av"] else "y") and abs(c["n0"] - n0) < .1 and abs(t - c["uc"]) < c["hw"] + c["fl"] + m for c in cuts): return False
    if any(abs(l["raw"][v] - n0) < 3 and abs(l["raw"][u] - t) < 1.3 + m for l in lamps + heads): return False
    return not any(abs(l["raw"][v] - n0) < 7 and abs(l["raw"][u] - t) < 1.4 + m for l in pois)


RULE = dict(sunset=("royal", 13.5, "grate"), coralline=("shade", 15, "grate"), flamboyan=("flower", 17, "soil"), palmetto=("sabal", 12.5, "verge"), bayline=("sabal", 14, "verge"), lighthouse=("sabal", 14, "verge"), luna=("flower", 13, "grate"), solstice=("shade", 14, "grate"), marlin=("royal", 14, "soil"), northshore=("sabal", 13, "verge"))
for k in links:
    kind, step, pit = RULE[k["id"]]; s = min(k["walk"] / 2 - 1.12, .95); k["tree_s"] = s
    for side in (1, -1):
        if (k["id"], side) in (("sunset", -1), ("bayline", 1)): continue
        t = k["e0"] + 10.5
        while t < k["e1"] - 9.5:
            q = next((t + d for d in (0, .8, -.8, 1.6, -1.6, 2.4, -2.4, 3.2, -3.2) if kerb_free(k, side, t + d, 1.0) and k["e0"] + 8 < t + d < k["e1"] - 8), None)
            if q is not None: street_trees.append(dict(kind=kind, raw=at(k, q, side * (k["hw"] + s)), pit=pit, road=k["id"]))
            t += step
PROM_PALM = PROM1 - 1.15
x = -247.0
while x < 250:
    k = min((k for k in links if k["id"] == "sunset"), key=lambda k: abs(x - (k["lo"] + k["hi"]) / 2)); q = next((x + d for d in (0, .7, -.7, 1.4, -1.4, 2.1, -2.1, 2.8, -2.8) if kerb_free(k, -1, x + d, .9) and abs(x + d + 5) > 7), None)
    if q is not None: street_trees.append(dict(kind="coconut", raw=(q, PROM_PALM), pit="grate", road="promenade"))
    x += 9.4
for x in np.arange(-248, 250, 11.0): street_trees.append(dict(kind="coconut", raw=(float(x) + .9, 274.6), pit="grate", road="marina"))
for m in medians:
    a, b = (m["rect"][0], m["rect"][1]) if m["av"] else (m["rect"][2], m["rect"][3]); c = (m["rect"][2] + m["rect"][3]) / 2 if m["av"] else (m["rect"][0] + m["rect"][1]) / 2; n = round((b - a - 7) / 8.6)
    for i in range(n + 1): t = a + 3.5 + (b - a - 7) * i / n; street_trees.append(dict(kind="royal", raw=(t, c) if m["av"] else (c, t), pit="", road="median"))

# ================================================================ outline of the paved town and the walks around the park
PLATFORMS = [(25.0, 55.0, WALL - 1, 291.5), (-86.0, -54.0, WALL - 1, 292.5)]            # quay in front of the marina office and the boat shed
OUT = (ROADS["x0"] - WALK_S, ROADS["x1"] + WALK_N, PROM0, WALL)
outline = [(OUT[0], PROM0), (OUT[1], PROM0), (OUT[1], WALL)]
for x0, x1, _, y1 in sorted(PLATFORMS, reverse=True): outline += [(x1, WALL), (x1, y1), (x0, y1), (x0, WALL)]
outline += [(OUT[0], WALL)]
PX0, PX1, PY0, PY1 = I["13"]; HUB = ((PX0 + PX1) / 2, (PY0 + PY1) / 2)
park_nodes = [unwarp(*n[:2]) for n in C["walk_nodes"]]; park_edges = [(park_nodes[e["a"]], park_nodes[e["b"]]) for e in C["walk_edges"] if e["kind"] == "park"]


# ================================================================ beach, sea floor, rocky ends of the island. World metres (already bent). Same numbers as Tools/worldfx/shore.py of the world engineer: his waves break on this shape
SEA = -.6


def shore_s(x, y):
    """Distance to the waterline, positive over water."""
    u = x + 4.1; c = np.cos(np.pi * np.clip(u, -400, 400) / 540); a = np.maximum(-268 + 5 * np.sin(u / 47) + 3 * np.sin(u / 19) - 17 * c - y, y - (279 - 6.2 * c)); n = np.abs(x) - 352 - 6 * np.sin(y / 41); return np.where((a > 0) & (n > 0), np.hypot(a, n), np.maximum(a, n))


def shore_z(x, y):
    s = shore_s(x, y); q = np.minimum(1, np.maximum(0, -s) / 24); land = SEA - SEA * (1 - (1 - q) ** 1.6) + .03 * np.sin(x / 9 + .6 * np.sin(y / 5)) * smooth_np(0, 5, -s) * smooth_np(44, 26, -s)
    sea = SEA - np.where(s < 380, .04 * s + .00011 * s * s, 31.1) - .16 * smooth_np(8, 20, s) + .16 * smooth_np(24, 40, s) - .05 * np.sin(s / 2.6) * smooth_np(3, 10, s) * smooth_np(60, 30, s); return np.where((y > 262) & (np.abs(x) < 345), SEA - 3.2 - 2.5 * smooth_np(20, 200, s), np.where(s <= 0, land, sea))


def wnoise(X, Y, size, seed=0):
    """Smooth value noise, 0..1."""
    x, y = np.asarray(X) / size + seed * 7.13, np.asarray(Y) / size + seed * 3.71; i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); h = lambda a, b: (np.sin(a * 127.1 + b * 311.7 + seed) * 43758.5453) % 1.0
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


BEACH_PADS = [b for b in W["buildings"] if b["block"] == "beach"]
TRAIL = [warp(*p) for p in ((-256.5, -182), (-264, -192), (-274, -203), (-284, -211), (-291, -214))]      # path to the lighthouse
STEPS_X = [-226.0, -176.0, -124.0, -76.0, -5.0, 47.0, 92.0, 146.0, 188.0, 228.0]                          # openings of the promenade wall, raw x


def seg_dist(X, Y, P):
    d = np.full(np.shape(X), 1e9)
    for (ax, ay), (bx, by) in zip(P, P[1:]): L = (bx - ax) ** 2 + (by - ay) ** 2; t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / L, 0, 1); d = np.minimum(d, np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay)))
    return d


def land(X, Y):
    """World points -> height, wild grass 0..1, rock 0..1, sand ripples 0..1, trail 0..1."""
    X, Y = np.asarray(X, float), np.asarray(Y, float); s = shore_s(X, Y); z = shore_z(X, Y); prom = -200.15 - 17 * np.cos(np.pi * X / 540) * .92; d = prom - Y                     # metres west of the promenade edge
    west = smooth_np(-3, 1, d); ends = smooth_np(255, 285, np.abs(X)); n1, n2, n3 = wnoise(X, Y, 23, 1), wnoise(X, Y, 7.5, 2), wnoise(X, Y, 2.6, 3)
    ridge = np.exp(-((d - 11 - 5 * (n1 - .5)) / 5.2) ** 2) * smooth_np(.5, 4.5, d); high = .50 + 1.0 * smooth_np(120, 230, np.abs(X + 5)) + .5 * ends; amp = high * (.35 + .9 * n1) * (.65 + .5 * n2)
    gaps = np.ones(X.shape)
    for x in STEPS_X: gx, gy = warp(x, -210); gaps = np.minimum(gaps, smooth_np(1.8, 6.5, np.abs(X - gx + 3 * np.sin(Y / 11.0))))
    pad = np.zeros(X.shape)
    for b in BEACH_PADS:
        r = math.hypot(b["dims"][0], b["dims"][1]) / 2; q = np.hypot(X - b["p"][0], Y - b["p"][1]); pad = np.maximum(pad, smooth_np(r + 4.5, r + 1.2, q)); gaps = np.minimum(gaps, smooth_np(r + 1.5, r + 6.5, q))
        if b["dims"][0] > 5.5 and b["mesh"] != "lighthouse": gaps = np.minimum(gaps, np.where((d > 0) & (np.abs(X - b["p"][0]) < 9), smooth_np(3.5, 9, np.abs(X - b["p"][0])), 1))
    dune = ridge * amp * gaps * west * smooth_np(3, 16, -s); bump = ((n2 - .5) * .10 + (n3 - .5) * .035) * smooth_np(5, 14, -s) * west * (1 - .75 * smooth_np(18, 24, d) * smooth_np(66, 58, d) * smooth_np(245, 225, np.abs(X))) * smooth_np(0, 2, d)
    berm = .10 * np.exp(-((s + 17) / 5.0) ** 2) * west * (s < 0); zb = z + dune + bump + berm
    # the two ends of the island: low hills with sea grass, a rim of rock
    e = np.abs(X) - 259.3; hill = .06 + smooth_np(0, 13, e) * (.25 + 1.9 * n1 * (.6 + .5 * n2)) + (n3 - .5) * .12 * smooth_np(1, 5, e); inland = smooth_np(3, 20, -s); rim = .9 * np.exp(-((s + 9) / 5.5) ** 2) * (.4 + 1.1 * n2) + (n3 - .5) * .55 * np.exp(-((s + 5) / 7) ** 2)
    ze = np.where(s < 0, SEA + (hill - SEA) * inland + rim * smooth_np(0, 3, -s), np.maximum(SEA - .28 * s, -3.6) + (n3 - .5) * .5 * smooth_np(12, 0, s)); far = smooth_np(14, 45, s); ze = ze * (1 - far) + z * far
    k = np.where(np.abs(X) > 259.2, smooth_np(258.6, 262, np.abs(X)) * smooth_np(20, -4, d - 26 * smooth_np(262, 300, np.abs(X)) ), 0); k = np.where((s > 0) & (np.abs(X) < 340), 0, k); z = zb * (1 - k) + ze * k
    t = seg_dist(X, Y, TRAIL); tr = smooth_np(2.4, 1.0, t) * (s < 0); z = z * (1 - tr) + (.10 + .02 * n3) * tr; z = z * (1 - pad) + .13 * pad
    wild = np.clip(west * smooth_np(.22, .75, dune) * (.55 + .8 * n2) + k * smooth_np(-2, -14, s) * smooth_np(.1, 1.2, e) * (.8 + .5 * n2), 0, 1) * (1 - tr) * (1 - pad); rock = np.clip(k * np.maximum(np.exp(-((s + 3) / 8.0) ** 2) * 1.6, 0) * (.4 + .9 * n2), 0, 1) * (1 - tr)
    rip = west * smooth_np(10, 22, -s) * smooth_np(.15, .5, n1) * (1 - pad); return z, wild, rock, rip, tr


# ================================================================ islands around the town, world metres: (north, east, half length, half width, height, yaw, trees)
ISLES = [(150, 640, 46, 22, 1.6, 0, 150), (-60, 820, 70, 26, 1.6, 12, 210), (-330, 560, 38, 20, 1.6, -20, 110), (420, 700, 60, 24, 1.6, 30, 170), (330, 470, 20, 12, 1.4, 0, 34), (1080, 120, 230, 420, 1.8, 0, 900), (-1120, 60, 240, 440, 1.8, 0, 900), (200, 2750, 2600, 520, 1.8, 0, 1500)]


def isle_r(cx, cy, rx, ry, a):
    """Outline of an island at angle a, before its own turn."""
    return rx * math.cos(a) * (1 + .13 * math.sin(3 * a + cx) + .06 * math.sin(7 * a)), ry * math.sin(a) * (1 + .13 * math.sin(2 * a + cy))
