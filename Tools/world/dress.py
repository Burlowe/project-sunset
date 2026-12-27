"""Dresses the town: decides where every building and prop stands and writes SourceArt/Models/ground/level.json (read by build_level.py) and Content/Data/night_lights.json.
$PY Tools/world/dress.py [-v] [--new]     Rules work in raw grid metres (x north, y east, yaw 0 = north, 90 = east); every solid prop is tested against lanes, crossings, doors, walking edges, places and
parking bays before it is put down, and is left out when it would block something. The report at the end lists what was left out."""
import glob, json, sys
from collections import Counter
from plan import *
import marks

G = ROOT + "/SourceArt/Models/ground/"; rng = random.Random(1987); INFO = {}
for d in ("props", "built", "buildings"):
    for f in glob.glob(f"{ROOT}/SourceArt/Models/{d}/*.json"):
        try: j = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        if isinstance(j, dict) and "size" in j: INFO[os.path.basename(f)[:-5]] = dict(j, dir=d)
# a finished prop takes the place of its stand-in s_<id> only when it is in Unreal, or with --new, when the next build imports it (all_ue.py models=props stems level)
for n in [n for n in INFO if INFO[n]["dir"] == "props" and "s_" + n in INFO and "--new" not in sys.argv and not os.path.exists(f"{ROOT}/Content/Sunset/Props/SM_{n}.uasset")]: del INFO[n]
PROPS, LIGHTS, DECALS, SKIP, WISH = {}, [], [], Counter(), Counter(); GRID = {}


def first(*names):
    """The first of these props that exists; the best one is remembered as a wish."""
    for n in names:
        if n in INFO: return n
        if "s_" + n in INFO: WISH[n] += 1; return "s_" + n
    WISH[names[0]] += 1; return None


# ---------------------------------------------------------------- heights
def ground_z(x, y):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); town = (x > OUT[0]) & (x < OUT[1]) & (y > OUT[2]) & (y < OUT[3])
    for a, b, c, d in PLATFORMS: town |= (x > a) & (x < b) & (y > c) & (y < d)
    z = np.empty(len(x)); wx, wy = x + 7 * np.sin(np.pi * (y + 180) / 442), y - 17 * np.cos(np.pi * x / 540) * (1 - .65 * np.clip((y + 270) / 560, 0, 1))
    if town.any(): z[town] = [height1(a, b) for a, b in zip(x[town], y[town])] if town.sum() < 40 else height(x[town], y[town])
    if (~town).any(): z[~town] = land(wx[~town], wy[~town])[0]
    return z


# ---------------------------------------------------------------- what must stay free
NODES = [unwarp(*n[:2]) for n in C["walk_nodes"]]; EDGES = [(NODES[e["a"]], NODES[e["b"]], e["kind"]) for e in C["walk_edges"] if e["kind"] != "crossing"]
ES = np.array([(a[0], a[1], b[0], b[1]) for a, b, k in EDGES if k != "crossing" and not (k == "boardwalk" and a[1] < 0 and abs(a[0]) > 256)])
ES = np.concatenate([ES, np.array([(*NODES[e["a"]], *NODES[e["b"]]) for e in C["walk_edges"] if e["kind"] == "crossing" and (min(NODES[e["a"]][1], NODES[e["b"]][1]) < -186 or max(NODES[e["a"]][1], NODES[e["b"]][1]) > 262)])])      # the crossings to the beach and to the marina go on over the boards
DOORS = []                                                       # raw points in front of doors, with the way out
for b in W["buildings"]:
    x, y, yaw = b["raw"]; w, d, _ = b["dims"]; pts = INFO.get(b["mesh"], {}).get("points", {}); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); any_ = False
    for n, p in pts.items():
        if n.startswith(("door", "entrance", "exit", "car", "drive", "bay", "gate")) and p[0] > d / 2 - 3: any_ = True; lx, ly = max(p[0], d / 2), p[1] if b["mirror"] else -p[1]; DOORS.append((x + lx * c - ly * s, y + lx * s + ly * c, c, s, 1.4 if n.startswith(("door", "entrance", "exit")) else 1.9))
    if not any_: DOORS.append((x + d / 2 * c, y + d / 2 * s, c, s, 1.6))
FEET = np.array([foot(b) for b in W["buildings"]]); LANES = np.array([(*unwarp(*a[:2]), *unwarp(*b[:2])) for l in C["lanes"] for a, b in zip(l["pts"], l["pts"][1:])]); FREE_BAYS = [b for i, b in enumerate(bays) if i not in blocked_bays]
BAYS = np.array([(b["raw"][0], b["raw"][1], *((2.75, 1.3) if abs(math.cos(math.radians(b["raw_yaw"]))) > .5 else (1.3, 2.75))) for b in FREE_BAYS]); POI = np.array([p["raw"] for p in pois])


def seg_d(P, S): a, b = S[:, None, :2], S[:, None, 2:]; ab = b - a; t = np.clip(((P[None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(2), 1e-9), 0, 1); return np.linalg.norm(P[None] - a - t[..., None] * ab, axis=2)


def blocked(P, what=(), clear=.9):
    """Reason why something with these outline points (n, 2) must not stand there, or None."""
    x, y = P[:, 0], P[:, 1]
    LW = [lows(a, b) for a, b in P.tolist()]
    if "road" not in what and max(a for a, _ in LW) > -.06: return "road"
    q = P.mean(0); ne_ = ES[(np.minimum(ES[:, 0], ES[:, 2]) < q[0] + 6) & (np.maximum(ES[:, 0], ES[:, 2]) > q[0] - 6) & (np.minimum(ES[:, 1], ES[:, 3]) < q[1] + 6) & (np.maximum(ES[:, 1], ES[:, 3]) > q[1] - 6)]
    if "walk" not in what and len(ne_) and seg_d(P, ne_).min() < clear: return "walk"
    if "low" not in what and max(b for _, b in LW) > -.02 and "bay" not in what: return "car park"
    if "bay" not in what and ((np.abs(x[:, None] - BAYS[None, :, 0]) < BAYS[None, :, 2]) & (np.abs(y[:, None] - BAYS[None, :, 1]) < BAYS[None, :, 3])).any(): return "bay"
    for c in around(*q)["cuts"]:
        U, N = (x, y) if c["ax"] == "x" else (y, x)
        if ((np.abs(U - c["uc"]) < c["hw"] + .15) & ((N - c["n0"]) * c["sg"] > -.3) & ((N - c["n0"]) * c["sg"] < c["D"] + (.1 if c["kind"] == "ramp" else .6))).any(): return "ramp"
    for r in drive_areas:
        if ((x > r[0]) & (x < r[1]) & (y > r[2]) & (y < r[3])).any(): return "drive"
    if "door" not in what:
        for dx, dy, c, s, h in DOORS:
            f = (x - dx) * c + (y - dy) * s; r = -(x - dx) * s + (y - dy) * c
            if ((f > -.3) & (f < 5.5) & (np.abs(r) < h)).any(): return "door"
    if "poi" not in what and np.hypot(x[:, None] - POI[None, :, 0], y[:, None] - POI[None, :, 1]).min() < 1.6: return "place"
    if "house" not in what and ((x[:, None] > FEET[None, :, 0] + .05) & (x[:, None] < FEET[None, :, 1] - .05) & (y[:, None] > FEET[None, :, 2] + .05) & (y[:, None] < FEET[None, :, 3] - .05)).any(): return "building"
    return None


TRUNK = dict(beach_umbrella=.34, patio_heater=.28, tree=.42, palm=.26, umbrella=.28, lamp=.20, sign=.10, power=.24, beach_umb=.22, billboard=1.2, bush=.6, tree_f=.45, bus_stop=.15)
FAR = dict(grass_lawn=48, flowers=130, shells=60, towel=140, litter=55, leaves=70, seaweed=120, grass_beach=220, grass_muhly=200, garden_hose=70, agave=180, table_lamp=70, uplight=60, poster_case=220)
SOFT = ("grass", "flowers", "shells", "towel", "litter", "leaves", "seaweed", "bush_hib", "bush_boug", "agave", "wheel_stop", "palm_cluster_s", "vine", "ivy", "wire", "lamp_banner", "street_plate", "garden_hose", "sat_dish", "driftwood_2", "laundry", "table_lamp", "uplight", "ad_", "poster_case")
NOSHADOW = ("grass_lawn", "shells", "litter", "leaves", "wire")
SURF = dict(wood=("bench", "picnic", "fence_picket", "power", "sandcastle", "pier", "docks", "patio"), concrete=("planter", "bollard", "fence_wall", "rock", "fountain", "statue"), grass=("tree", "palm", "bush", "hedge", "grass", "flowers", "agave"))


def put(name, x, y, yaw=0.0, z=None, s=1.0, sz=None, solid=None, check=True, what=(), pitch=0.0, roll=0.0, sx=None, r=None, clear=.9, world=False, tags=()):
    """Puts a prop at raw (x, y); returns True when it stands. world: x, y, yaw are already world values."""
    if name is None: return False
    if name not in INFO: WISH[name] += 1; name = "s_" + name
    if name not in INFO: return False
    base = name[2:] if name.startswith("s_") else name
    I_ = INFO[name]; soft = base.startswith(SOFT) or I_.get("collision") == "none"; solid = (not soft) if solid is None else solid
    if solid and check:
        t = r or next((v for k, v in TRUNK.items() if base.startswith(k)), None); hx, hy = (t, t) if t else (I_["size"][0] / 2 * s, I_["size"][1] / 2 * (sx or s)); mx, my = (0, 0) if t else ((I_["min"][0] + I_["max"][0]) / 2 * s, -(I_["min"][1] + I_["max"][1]) / 2 * s)
        nx, ny = max(2, int(2 * hx / .3) + 1), max(2, int(2 * hy / .3) + 1); c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); L = np.array([(mx + a, my + b) for a in np.linspace(-hx, hx, nx) for b in np.linspace(-hy, hy, ny)]); P = np.stack([x + L[:, 0] * c - L[:, 1] * q, y + L[:, 0] * q + L[:, 1] * c], 1); why = blocked(P, what, clear)
        R_ = math.hypot(hx, hy); cell = (int(x // 6), int(y // 6))
        if not why and "prop" not in what:
            for i in range(-1, 2):
                for j in range(-1, 2):
                    for ox, oy, ohx, ohy, oc, oq, on in GRID.get((cell[0] + i, cell[1] + j), ()):
                        dx, dy = ox - x, oy - y; a, b = P[:, 0] - ox, P[:, 1] - oy
                        if ((np.abs(a * oc + b * oq) < ohx + .06) & (np.abs(-a * oq + b * oc) < ohy + .06)).any() or (abs(dx * c + dy * q) < hx and abs(-dx * q + dy * c) < hy): why = "prop"
        if why: SKIP[(name, why)] += 1; return False
        GRID.setdefault(cell, []).append((x + mx * c - my * q, y + mx * q + my * c, hx, hy, c, q, name))
    if z is None: z = float(ground_z(x, y)[0]) if not world else 0.0
    a, b = (x, y) if world else warp(x, y); w = yaw if world else turn(x, y, yaw); PROPS.setdefault(name, dict(at=[], solid=bool(solid and I_.get("collision") != "none")))["at"].append([round(a, 3), round(b, 3), round(z, 3), round(pitch, 2), round(w, 2), round(roll, 2), round(s, 3), round(sx or s, 3), round(sz or s, 3)])
    board = base.startswith(("ad_", "billboard")); Ls = I_.get("lights", [])
    for l in [dict(Ls[0], p=[Ls[0]["p"][0], 0, Ls[0]["p"][2]], lumens=2300)] if board and Ls else Ls: lamp(l, a, b, z, w, s, gain=GAIN.get(base, 1.0))      # one light per board: the picture glows by itself, and the game has only 150 real lights at a time
    for p in I_.get("props", []):                                # props that belong to a prop
        cc, ss = math.cos(math.radians(w)), math.sin(math.radians(w)); put(p["mesh"], a + p["p"][0] * cc + p["p"][1] * ss, b + p["p"][0] * ss - p["p"][1] * cc, w - p["yaw"], z + p["p"][2], p.get("scale", 1), check=False, world=True)
    return True


# lamps outside at walls and posts were made for a brighter night than the game has: petrol stations and shop fronts are the bright islands of a street
GAIN = dict(gas_station=3.4, garage_lola=2.6, market_super=3.0, diner_pelican=2.4, police_hq=2.4, clinic=2.2, dealer_halcyon=2.0, warehouse=2.0, lamp_park=1.5, bollard_lamp=1.6, bandstand=1.6)
def lamp(l, a, b, z, w, s=1.0, kind=None, mirror=False, gain=1.0):
    """A light of a sidecar file (Blender axes) to the list of night lights."""
    c, q = math.cos(math.radians(w)), math.sin(math.radians(w)); m = -1 if mirror else 1; l = dict(l, lumens=round(l["lumens"] * gain), radius=round(l["radius"] * gain ** .25, 1)); x, y, h = l["p"][0] * s, -l["p"][1] * s * m, l["p"][2] * s; d = l.get("dir", (0, 0, -1)); d = (d[0], d[1] * m, d[2]); dx, dy = d[0] * c + d[1] * q, d[0] * q - d[1] * c; neon = l["kind"] == "rect" or l.get("flicker", 0) > 0
    LIGHTS.append(dict(p=[round(a + x * c - y * q, 2), round(b + x * q + y * c, 2), round(z + h, 2)], yaw=round(math.degrees(math.atan2(dy, dx)), 1) if math.hypot(dx, dy) > .05 else 0, pitch=round(math.degrees(math.asin(max(-1, min(1, d[2])))), 1), kind=kind or ("Neon" if neon else "Wall"), color=l.get("color", "ffd9a0"), lumens=l["lumens"], radius=l["radius"],
                       cone=180 if l["kind"] == "point" else min(80, l.get("cone", 60)), length=l.get("size", [0])[0] if l["kind"] == "rect" else 0, flicker="Neon" if l.get("flicker", 0) > .3 else "None", glow=False, always_on=not l.get("night", True)))


ALONG = lambda k, s: ((90 if s < 0 else -90) if not k["av"] else 0)
face_road = lambda k, s: (-90 * s if k["av"] else (180 if s > 0 else 0))      # yaw that looks from the side s of a link to its middle
pick = lambda *a: rng.choice(a); jig = lambda v: rng.uniform(-v, v)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dress_rules.py"), encoding="utf-8").read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dress_night.py"), encoding="utf-8").read())

# ---------------------------------------------------------------- output
groups = [m for f in ("town", "shore") if os.path.exists(G + f + ".json") for m in json.load(open(G + f + ".json"))["meshes"]]; B_ = []
BUILT = dict(prom_wall="concrete", pier="wood", docks="wood", waters="water", far_shore="", far_city="", far_bridge="", far_boats="")
for i, b in enumerate(W["buildings"]): B_.append(dict(mesh=b["mesh"], p=b["p"], yaw=b["yaw"], dims=b["dims"], i=i, mirror=b["mirror"]))
for n, d in PROPS.items():
    far = next((v for k, v in FAR.items() if n.startswith(k)), None)
    if far: d["far"] = far
    if n.startswith(NOSHADOW): d["shadow"] = False
    if n.startswith(("table_lamp", "uplight")): d["shadow"] = False
    d["surface"] = next((k for k, v in SURF.items() if n.startswith(v)), "metal")
# rooms that people can enter: the eye may open there by day (build_level.py makes a box with its own exposure range)
MORE = dict(club_neon=[dict(min=[-11, -12, 0], max=[11.5, 12, 5.6], ev_day=4.0, ev_night=1.8)], cafe_palmera=[dict(min=[-5.8, -6, 0], max=[3.4, 6, 3.4], ev_day=9.2, ev_night=2.2)], bar_row=[dict(min=[-5.5, -13.4, 0], max=[4.2, 13.4, 3.4], ev_day=8.4, ev_night=2.0)], boat_shed=[dict(min=[-8.5, -5.2, 0], max=[8, 5.2, 6], ev_day=10.4, ev_night=2.0)]); ROOMS = []
for b in W["buildings"]:
    for r in INFO.get(b["mesh"], {}).get("rooms") or MORE.get(b["mesh"], []):
        lo, hi = r["min"], r["max"]; c, q = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); x, y = (lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2; ROOMS.append(dict(p=[round(b["p"][0] + x * c - y * q, 2), round(b["p"][1] + x * q + y * c, 2), round(b["p"][2] + (lo[2] + hi[2]) / 2, 2)], half=[round((hi[i] - lo[i]) / 2 + .1, 2) for i in range(3)], yaw=b["yaw"], day=r["ev_day"], night=r["ev_night"], name=b["mesh"]))
ps = next(p for p in C["pois"] if p["id"] == "player_start"); json.dump(dict(ground=groups, built=[dict(mesh=k, surface=v) for k, v in BUILT.items() if k in INFO], buildings=B_, props=PROPS, decals=DECALS, night=NIGHT, rooms=ROOMS, start=[*ps["p"], ps["yaw"]]), open(G + "level.json", "w", encoding="utf-8"))
json.dump(LIGHTS, open(ROOT + "/Content/Data/night_lights.json", "w", encoding="utf-8"), separators=(",", ":"))
print(f"DRESS {sum(len(d['at']) for d in PROPS.values())} instances of {len(PROPS)} props, {len(LIGHTS)} lights, {len(DECALS)} decals; left out {sum(SKIP.values())}: {Counter(w for (_, w), n in SKIP.items() for _ in range(n)).most_common()}")
if WISH: print("waiting for props:", dict(WISH))
if "-v" in sys.argv: print("left out:", SKIP.most_common(60)); print({n: len(d["at"]) for n, d in PROPS.items()})
