"""The plan of Santa Vela. Writes Content/Data/city.json (used by the game) and SourceArt/City/world.json (used by the
world builder), plus a preview picture. Metres, x = north, y = east, yaw in degrees (0 looks north, 90 east).

The plan is drawn on a straight grid and then bent by warp(), so the coast road curves and no street is a dead straight
line, while every part (lanes, pavements, buildings, props) still fits together."""
import json, math, os, random, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = json.load(open(os.path.join(ROOT, "Tools/city/buildings.json"), encoding="utf-8"))
rng = random.Random(59)
LANE, PARK = 3.4, 2.3

# avenues run north-south at y, streets run east-west at x. n: lanes per direction, med: median, park: parking lanes
AV = [dict(id="sunset", name="Sunset Drive", y=-180, n=2, med=4.0, park=0, speed=50, walk=5.0),
      dict(id="coralline", name="Coralline Ave", y=-62, n=1, med=0, park=1, speed=40, walk=3.4),
      dict(id="flamboyan", name="Flamboyan Ave", y=50, n=2, med=0, park=0, speed=50, walk=3.4),
      dict(id="palmetto", name="Palmetto Ave", y=165, n=1, med=0, park=1, speed=40, walk=3.0),
      dict(id="bayline", name="Bayline Road", y=262, n=1, med=0, park=0, speed=45, walk=3.0)]
ST = [dict(id="lighthouse", name="Lighthouse St", x=-250, n=1, med=0, park=1, speed=40, walk=3.0),
      dict(id="luna", name="Luna St", x=-128, n=1, med=0, park=1, speed=40, walk=3.0),
      dict(id="solstice", name="Solstice Blvd", x=-5, n=2, med=3.6, park=0, speed=50, walk=4.2),
      dict(id="marlin", name="Marlin St", x=120, n=1, med=0, park=1, speed=40, walk=3.0),
      dict(id="northshore", name="Northshore St", x=250, n=1, med=0, park=1, speed=40, walk=3.0)]
for r in AV + ST: r["hw"] = r["med"] / 2 + r["n"] * LANE + r["park"] * PARK + 0.35
NO_ROAD = {("st", 1, 0)}                      # Calle Luna: Luna St between Sunset Drive and Coralline is for people only
LIGHTS = {(0, 2), (0, 3), (1, 2), (1, 1), (2, 1), (2, 2), (2, 3), (3, 2), (1, 3)}
SHORE, BEACH_TOP, PROM = -268.0, -206.0, 11.0  # water line, top of the beach, promenade width


def warp(x, y):
    f = 1 - 0.65 * min(1, max(0, (y + 270) / 560))
    return (x + 7 * math.sin(math.pi * (y + 180) / 442), y - 17 * math.cos(math.pi * x / 540) * f)


def P(x, y, z=0.0): a, b = warp(x, y); return [round(a, 3), round(b, 3), round(z, 3)]


def turn(x, y, yaw):
    """Yaw after the warp, for something that looked along yaw before it."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); a, b = warp(x - c, y - s), warp(x + c, y + s)
    return round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 2)


def seg(a, b, step=5.0):
    n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


# ------------------------------------------------------------------ junctions, roads, lanes
nid = lambda a, s: s * len(AV) + a
nodes = [None] * (len(AV) * len(ST)); arms = {}
for s, S in enumerate(ST):
    for a, A in enumerate(AV):
        nodes[nid(a, s)] = dict(p=P(S["x"], A["y"]), lights=(a, s) in LIGHTS, phases=2, green=14 if (a, s) != (1, 2) else 16, offset=round((a * 7 + s * 11) % 34, 1))
        arms[a, s] = {}
lanes, roads, road_of = [], [], {}


def lane(pts, **k): lanes.append(dict(pts=[P(*q) for q in pts], raw=pts, next=[], side=[], conflicts=[], **k)); return len(lanes) - 1


def add_road(kind, i, j):
    R = ST[i] if kind == "st" else AV[i]
    if (kind, i, j) in NO_ROAD: return
    if kind == "av": n0, n1 = (i, j), (i, j + 1); x0, x1, y = ST[j]["x"], ST[j + 1]["x"], R["y"]; c0, c1 = ST[j]["hw"], ST[j + 1]["hw"]; at = lambda t, o: (t, y + o); lo, hi = x0, x1; right = 1
    else: n0, n1 = (j, i), (j + 1, i); y0, y1, x = AV[j]["y"], AV[j + 1]["y"], R["x"]; c0, c1 = AV[j]["hw"], AV[j + 1]["hw"]; at = lambda t, o: (x + o, t); lo, hi = y0, y1; right = -1
    roads.append(dict(id=R["id"], name=R["name"], kind=kind, line=[P(*q) for q in seg(at(lo, 0), at(hi, 0))], hw=R["hw"], med=R["med"], n=R["n"], park=R["park"], walk=R["walk"], n0=nid(*n0), n1=nid(*n1), cut0=c0, cut1=c1))
    out0, out1, in0, in1 = [], [], [], []
    for k in range(R["n"]):
        o = R["med"] / 2 + LANE * (k + .5)
        for fwd in (1, -1):
            a, b, na, nb, ca, cb = (lo, hi, n0, n1, c0, c1) if fwd > 0 else (hi, lo, n1, n0, c1, c0)
            q = seg(at(a + fwd * (ca + 6.0), o * right * fwd), at(b - fwd * (cb + 8.2), o * right * fwd))
            lid = lane(q, speed=R["speed"], junction=False, road=R["id"], **{"from": nid(*na), "to": nid(*nb)})
            (out0 if fwd > 0 else out1).append(lid); (in1 if fwd > 0 else in0).append(lid)
    for g in (out0, out1):
        for l in g: lanes[l]["side"] = [m for m in g if m != l]
    d = {"av": ("N", "S"), "st": ("E", "W")}[kind]
    arms[n0][d[0]] = dict(out=out0, inn=in0, R=R, kind=kind); arms[n1][d[1]] = dict(out=out1, inn=in1, R=R, kind=kind)


for a in range(len(AV)):
    for s in range(len(ST) - 1): add_road("av", a, s)
for s in range(len(ST)):
    for a in range(len(AV) - 1): add_road("st", s, a)

OPP = dict(N="S", S="N", E="W", W="E"); RIGHT = dict(S="E", N="W", W="S", E="N")   # coming from the south arm, a right turn leaves by the east arm
heads = []
for (a, s), arm in arms.items():
    n = nid(a, s); own = []
    major = "av" if ST[s]["n"] <= AV[a]["n"] else "st"
    for d, I in arm.items():
        for k, l in enumerate(I["inn"]):
            if nodes[n]["lights"]: lanes[l]["signal"] = n; lanes[l]["phase"] = 0 if I["kind"] == "av" else 1
            elif len(arm) > 2 and I["kind"] != major: lanes[l]["stop"] = True
            for d2, O in arm.items():
                if d2 == d: continue
                m, no = len(I["inn"]), len(O["out"])
                if d2 == RIGHT[d]: ok, t = (k == m - 1), no - 1
                elif d2 == OPP[d]: ok, t = True, min(k, no - 1)
                else: ok, t = (k == 0), 0
                if len(arm) == 2: ok, t = True, min(k, no - 1)
                if not ok: continue
                p0, p1, q0, q1 = *(np.array(v) for v in lanes[l]["raw"][-2:]), *(np.array(v) for v in lanes[O["out"][t]]["raw"][:2])
                u, v = (p1 - p0) / np.linalg.norm(p1 - p0), (q1 - q0) / np.linalg.norm(q1 - q0); D = np.linalg.norm(q0 - p1)
                h = D * (0.36 if d2 == OPP[d] else 0.55 if d2 == RIGHT[d] else 0.50); c1, c2 = p1 + u * h, q0 - v * h
                N = 6 if d2 == OPP[d] else 12
                pts = [tuple((1 - t_)**3 * p1 + 3 * (1 - t_)**2 * t_ * c1 + 3 * (1 - t_) * t_**2 * c2 + t_**3 * q0) for t_ in (i / N for i in range(N + 1))]
                j = lane(pts, speed=lanes[l]["speed"] if d2 == OPP[d] else 18 if d2 == RIGHT[d] else 24, junction=True, road="", **{"from": n, "to": n})
                lanes[j]["turn"] = {RIGHT[d]: "right", OPP[d]: "straight"}.get(d2, "left"); lanes[j]["next"] = [O["out"][t]]; lanes[l]["next"].append(j); own.append((j, l))
        if nodes[n]["lights"]:
            vx = dict(N=1, S=-1, E=0, W=0)[d]; vy = dict(E=1, W=-1, N=0, S=0)[d]; ch = ST[s]["hw"] if vx else AV[a]["hw"]; hw = I["R"]["hw"]
            rx, ry = vy, -vx                                         # right hand of a driver coming in from that arm
            x, y = ST[s]["x"] - vx * (ch + 1.6) + rx * (hw + 1.3), AV[a]["y"] - vy * (ch + 1.6) + ry * (hw + 1.3)
            heads.append(dict(node=n, phase=0 if I["kind"] == "av" else 1, p=P(x, y), yaw=turn(x, y, math.degrees(math.atan2(vy, vx))), arm=round(I["R"]["n"] * LANE + I["R"]["park"] * PARK, 1)))
    for i, (j, l) in enumerate(own):
        A = np.array([q[:2] for q in lanes[j]["pts"]])
        for k, m in own:
            if k == j or m == l: continue
            D = np.linalg.norm(A[:, None] - np.array([q[:2] for q in lanes[k]["pts"]])[None], axis=2)
            if D.min() < 2.3: lanes[j]["conflicts"].append(k)

# ------------------------------------------------------------------ blocks: pavement ring, corners, walking network
walk_nodes, walk_edges, corner = [], [], {}


def wn(x, y, z=.15): walk_nodes.append(P(x, y, z)); return len(walk_nodes) - 1
def we(a, b, w, kind, **k): walk_edges.append(dict(a=a, b=b, w=w, kind=kind, **k))


def rounded(x0, x1, y0, y1, r):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x1 - r, y0 + r, 270), (x0 + r, y0 + r, 180), (x0 + r, y1 - r, 90)):
        arc = [(cx + r * math.cos(math.radians(a0 + 90 - i * 15)), cy + r * math.sin(math.radians(a0 + 90 - i * 15))) for i in range(7)]
        if pts: pts += seg(pts[-1], arc[0])[1:-1]
        pts += arc
    return pts + seg(pts[-1], pts[0])[1:-1]


blocks = {}
for s in range(len(ST) - 1):
    for a in range(len(AV) - 1):
        W, E, S, N = AV[a], AV[a + 1], ST[s], ST[s + 1]
        x0, x1, y0, y1 = S["x"] + S["hw"], N["x"] - N["hw"], W["y"] + W["hw"], E["y"] - E["hw"]
        blocks[a, s] = dict(outer=(x0, x1, y0, y1), inner=(x0 + S["walk"], x1 - N["walk"], y0 + W["walk"], y1 - E["walk"]), walk=(S["walk"], N["walk"], W["walk"], E["walk"]))
        w = [S["walk"] / 2, N["walk"] / 2, W["walk"] / 2, E["walk"] / 2]; X0, X1, Y0, Y1 = x0 + w[0], x1 - w[1], y0 + w[2], y1 - w[3]
        c = {"SW": wn(X0, Y0), "SE": wn(X0, Y1), "NW": wn(X1, Y0), "NE": wn(X1, Y1)}; corner[a, s] = c
        for p, q, (ax, ay), (bx, by), wd in (("SW", "SE", (X0, Y0), (X0, Y1), S["walk"]), ("NW", "NE", (X1, Y0), (X1, Y1), N["walk"]), ("SW", "NW", (X0, Y0), (X1, Y0), W["walk"]), ("SE", "NE", (X0, Y1), (X1, Y1), E["walk"])):
            last = c[p]
            for i in range(1, 4): m = wn(ax + (bx - ax) * i / 4, ay + (by - ay) * i / 4); we(last, m, wd - .8, "sidewalk"); last = m
            we(last, c[q], wd - .8, "sidewalk")
for (a, s), c in corner.items():                                       # crossings to the next block east and north
    for (b, t), pairs, st_ in (((a + 1, s), (("SE", "SW", s), ("NE", "NW", s + 1)), "av"), ((a, s + 1), (("NW", "SW", a), ("NE", "SE", a + 1)), "st")):
        if (b, t) not in corner: continue
        for p, q, k in pairs:
            j = (a + 1, k) if st_ == "av" else (k, s + 1)
            sig = nid(*j) if nodes[nid(*j)]["lights"] else -1
            ped = st_ == "st" and a == 0 and s == 0
            we(c[p], corner[b, t][q], 3.0, "sidewalk" if ped else "crossing", crossing=not ped, signal=sig, phase=1 if st_ == "av" else 0)
shore_side = []                                                          # (crossing edge, raw x of its corner, raw y of the boardwalk): made straight below
corner_x = lambda b, c: (lambda o, w: o[0] + w[0] / 2 if c[0] == "S" else o[1] - w[1] / 2)(blocks[b]["outer"], blocks[b]["walk"])
prom = []                                                                # beach promenade, west of Sunset Drive
py = AV[0]["y"] - AV[0]["hw"] - PROM / 2
for x in np.linspace(-262, 262, 22): prom.append(wn(float(x), py)); (len(prom) > 1) and we(prom[-2], prom[-1], PROM - 3, "boardwalk")
for s in range(len(ST)):
    x = ST[s]["x"]; side = "SW" if s < 4 else "NW"; blk = (0, min(s, 3)); q = min(prom, key=lambda n: abs(walk_nodes[n][0] - P(x + 8, py)[0]))
    we(corner[blk][side], q, 3.0, "crossing", crossing=True, signal=nid(0, s) if nodes[nid(0, s)]["lights"] else -1, phase=1); shore_side.append((len(walk_edges) - 1, corner_x(blk, side), py))
mar = []                                                                 # marina promenade, east of Bayline
my = AV[4]["y"] + AV[4]["hw"] + 5
for x in np.linspace(-255, 255, 18): mar.append(wn(float(x), my)); (len(mar) > 1) and we(mar[-2], mar[-1], 5, "boardwalk")
for s in range(len(ST)):
    q = min(mar, key=lambda n: abs(walk_nodes[n][0] - P(ST[s]["x"] + 8, my)[0])); we(corner[3, min(s, 3)]["SE" if s < 4 else "NE"], q, 3.0, "crossing", crossing=True, signal=-1, phase=1); shore_side.append((len(walk_edges) - 1, corner_x((3, min(s, 3)), "SE" if s < 4 else "NE"), my))
x0, x1, y0, y1 = blocks[1, 3]["inner"]; mx, my_ = (x0 + x1) / 2, (y0 + y1) / 2   # Solana Park paths
hub = [wn(mx + 11 * math.cos(t), my_ + 11 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
for i in range(8): we(hub[i], hub[(i + 1) % 8], 3, "park")
for k, h, (cx, cy) in (("NE", 1, (x1, y1)), ("SE", 3, (x0, y1)), ("SW", 5, (x0, y0)), ("NW", 7, (x1, y0))):
    m = wn((cx + mx) / 2, (cy + my_) / 2); we(corner[1, 3][k], m, 3, "park"); we(m, hub[h], 3, "park")

for e, x, y in shore_side:                                               # straight over the road: a new boardwalk node opposite the corner. New nodes and edges go to the end, so older numbers stay
    line = prom if y < 0 else mar; xs = np.linspace(-262, 262, 22) if y < 0 else np.linspace(-255, 255, 18); k = int(np.searchsorted(xs, x)) - 1; walk_edges[e]["b"] = m = wn(x, y)
    i = next(i for i, q in enumerate(walk_edges) if q["kind"] == "boardwalk" and (q["a"], q["b"]) == (line[k], line[k + 1])); walk_edges[i]["b"] = m; we(m, line[k + 1], walk_edges[i]["w"], "boardwalk")

# ------------------------------------------------------------------ buildings
placed, areas, pois, parking, seats, lamps = [], [], [], [], [], []


def put(bid, x, y, yaw, block, **k): placed.append(dict(mesh=bid, p=P(x, y, .15), yaw=turn(x, y, yaw), block=block, raw=(x, y, yaw), **k)); return placed[-1]


def row(blk, side, items, setback=.6):
    x0, x1, y0, y1 = blocks[blk]["inner"]; ids = [i for i in items if isinstance(i, str)]; fixed = sum(i for i in items if not isinstance(i, str)); along = (x1 - x0) if side in "WE" else (y1 - y0)
    free = along - sum(B[i.split(":")[0]]["w"] for i in ids) - fixed; assert free > -0.01, (blk, side, items, free)
    gap = free / (len(ids) + 1); t = (x0 if side in "WE" else y0) + gap
    for i in items:
        if not isinstance(i, str): t += i; continue
        i, _, tag = i.partition(":"); w, d = B[i]["w"], B[i]["d"]; c = t + w / 2; t += w + gap
        x, y, yaw = {"W": (c, y0 + setback + d / 2, -90), "E": (c, y1 - setback - d / 2, 90), "N": (x1 - setback - d / 2, c, 0), "S": (x0 + setback + d / 2, c, 180)}[side]
        put(i, x, y, yaw, f"{blk[0]}{blk[1]}", tag=tag)


def area(kind, x0, x1, y0, y1, **k): areas.append(dict(kind=kind, poly=[P(*q) for q in seg((x0, y0), (x1, y0)) + seg((x1, y0), (x1, y1))[1:] + seg((x1, y1), (x0, y1))[1:] + seg((x0, y1), (x0, y0))[1:-1]], rect=[x0, x1, y0, y1], **k))


def lot(x0, x1, y0, y1, axis, exits):
    """Car park: rows of 2.6 x 5.2 m bays along the axis, with aisles."""
    area("lot", x0, x1, y0, y1, axis=axis, exits=exits); a0, a1, b0, b1 = (x0, x1, y0, y1) if axis == "x" else (y0, y1, x0, x1)
    n = int((a1 - a0 - 1) / 2.7); rows_ = [(b0 + 2.7, 0)] + ([(b1 - 2.7, 1)] if b1 - b0 > 16 else [])
    for b, flip in rows_:
        for i in range(n):
            a = a0 + (a1 - a0 - n * 2.7) / 2 + (i + .5) * 2.7; x, y = (a, b) if axis == "x" else (b, a); yaw = (90 if not flip else -90) if axis == "x" else (0 if not flip else 180)
            parking.append(dict(p=P(x, y, .02), yaw=turn(x, y, yaw), kind="lot", district=""))


row((0, 0), "W", ["deco_tropic", "deco_seabreeze", "deco_marlin", "cafe_palmera"], 4.5); row((0, 0), "E", ["apt_courtyard", "shop_row_b"])
row((0, 1), "W", ["deco_coralline", "deco_miramar", "deco_flamenca"], 4.5); row((0, 1), "E", ["clothes_store", "shop_row_a", "apt_modern_b"])
row((0, 2), "W", ["theater_sol", "club_neon", "bar_row"], 3.0); row((0, 2), "E", ["apt_modern_a", "shop_row_b"])
row((0, 3), "W", ["condo_palm", 14, "condo_azure"], 9.0); row((0, 3), "E", ["apt_modern_b", "apt_modern_a"])
row((1, 0), "W", ["apt_modern_a", "apt_courtyard"], 2.0); row((1, 0), "E", ["shop_row_a", "apt_modern_b"])
row((1, 1), "W", ["shop_row_b", "diner_pelican", "shop_row_a"], 1.0); row((1, 1), "E", ["apt_courtyard", "apt_modern_a"], 1.0)
row((1, 2), "W", ["bank_sol", "tower_halcyon"], 6.0); row((1, 2), "E", ["tower_vela", 10, "tower_atrium"], 6.0)
row((2, 0), "W", ["garage_lola", 8, "gas_station"], 1.0); row((2, 0), "E", ["warehouse:a", "warehouse:b"], 2.0)
row((2, 1), "W", ["police_hq"], 10.0); row((2, 1), "E", ["clinic"], 9.0)
row((2, 2), "W", ["parking_deck", "condo_palm"], 2.0); row((2, 2), "E", ["shop_row_b", "apt_modern_a"], 1.0)
row((2, 3), "W", ["dealer_halcyon"], 6.0); row((2, 3), "E", ["market_super"], 1.0)
row((3, 0), "W", ["house_a", "house_c", "house_b", "house_d"], 6.5); row((3, 0), "E", ["house_e:home", "house_b", "house_a", "house_c"], 6.5)
row((3, 1), "W", ["house_d", "house_b", "house_e", "house_a"], 6.5); row((3, 1), "E", ["house_c", "house_d", "house_a", "house_b"], 6.5)
row((3, 2), "W", ["house_b", "house_a", "house_c", "house_e"], 6.5); row((3, 2), "E", ["villa_a", "house_d", "villa_b"], 7.5)
row((3, 3), "W", ["villa_b", "villa_a", "house_d"], 7.5); row((3, 3), "E", ["villa_a", "villa_b", "villa_a"], 7.5)
for bid, x, y, yaw, b in (("shop_row_a", -25.8, -113.5, 0, "01"), ("shop_row_a", 15.8, -111.5, 180, "02"), ("shop_row_b", -25.8, -8, 0, "11")): put(bid, x, y, yaw, b, tag="blvd")
for bid, x, y, yaw in (("marina_office", 40, 283, -90), ("boat_shed", -70, 284, 90), ("lighthouse", -292, -214, 0), ("beach_toilets", -100, -211, 90), ("beach_toilets", 170, -211, 90),
                       ("beach_kiosk", -190, -214, 90), ("beach_kiosk", -30, -214, 90), ("beach_kiosk", 105, -214, 90), ("lifeguard_a", -160, -240, -90), ("lifeguard_b", -55, -240, -90), ("lifeguard_a", 60, -240, -90), ("lifeguard_b", 200, -240, -90)):
    put(bid, x, y, yaw, "beach" if y < 0 else "marina")

I = lambda b: blocks[b]["inner"]
for b, k in {(0, 0): "paving", (0, 1): "paving", (0, 2): "paving", (0, 3): "lawn", (1, 0): "lawn", (1, 1): "paving", (1, 2): "plaza", (1, 3): "park", (2, 0): "concrete", (2, 1): "plaza", (2, 2): "paving", (2, 3): "concrete", (3, 0): "garden", (3, 1): "garden", (3, 2): "garden", (3, 3): "garden"}.items(): blocks[b]["ground"] = k
lot(-232, -146, -128, -100, "x", ["S"]); lot(-112, -37, -128, -100, "x", ["E"]); lot(28, 104, -122, -100, "x", ["N"]); lot(140, 236, -118, -102, "x", ["N"])
lot(-232, -146, -16, 14, "x", ["S"]); lot(-112, -38, -24, 6, "x", ["S"])
lot(-232, -150, 100, 128, "x", ["S"]); lot(-112, -60, 100, 122, "x", ["S"]); lot(14, 60, 106, 132, "x", ["N"]); lot(138, 236, 92, 120, "x", ["S", "N"])
area("pool", 178, 196, -152, -140, name="condo"); area("pond", mx - 30, mx - 16, my_ - 24, my_ - 8)
for p in placed:                                                          # driveways and a few pools for the houses
    if p["mesh"].startswith(("house", "villa")):
        x, y, yaw = p["raw"]; s_ = 1 if yaw > 0 else -1; d = B[p["mesh"]]["d"]; fr = 6.5 if p["mesh"].startswith("house") else 7.5
        ox = x + s_ * (B[p["mesh"]]["w"] / 2 - 2.2); e = sorted((y + s_ * (d / 2 - 1), y + s_ * (d / 2 + fr + 3.4))); area("driveway", ox - 1.6, ox + 1.6, *e, owner=len(placed))
        parking.append(dict(p=P(ox, y + s_ * (d / 2 + 3.2), .17), yaw=turn(ox, y, 90 * s_), kind="driveway", district=""))
        if p["mesh"].startswith("villa"): c = y - s_ * (d / 2 + 6); area("pool", x - 4.5, x + 4.5, c - 2.3, c + 2.3, name="villa")

for r in roads:                                                           # kerb-side parking
    if not r["park"]: continue
    L = r["line"]; st_ = r["kind"] == "st"; A = next(q for q in (ST if st_ else AV) if q["id"] == r["id"]); n0, n1 = divmod(r["n0"], 5)[::-1], divmod(r["n1"], 5)[::-1]
    lo, hi = (AV[n0[0]]["y"], AV[n1[0]]["y"]) if st_ else (ST[n0[1]]["x"], ST[n1[1]]["x"]); o = A["hw"] - PARK / 2 - .2; t = lo + r["cut0"] + 15
    while t < hi - r["cut1"] - 15:
        for sd in (1, -1):
            x, y = (A["x"] + sd * o, t) if st_ else (t, A["y"] + sd * o); yaw = (90 if sd < 0 else -90) if st_ else (0 if sd > 0 else 180)
            parking.append(dict(p=P(x, y, .0), yaw=turn(x, y, yaw), kind="street", district=""))
        t += 6.4

# ------------------------------------------------------------------ lamps, benches, places
for r in roads:
    st_ = r["kind"] == "st"; A = next(q for q in (ST if st_ else AV) if q["id"] == r["id"]); n0, n1 = divmod(r["n0"], 5)[::-1], divmod(r["n1"], 5)[::-1]
    lo, hi = (AV[n0[0]]["y"], AV[n1[0]]["y"]) if st_ else (ST[n0[1]]["x"], ST[n1[1]]["x"]); lo += r["cut0"] + 9; hi -= r["cut1"] + 9; n = max(2, round((hi - lo) / 27)); o = A["hw"] + .7
    for i in range(n + 1):
        sd = 1 if i % 2 else -1; t = lo + (hi - lo) * i / n; x, y = (A["x"] + sd * o, t) if st_ else (t, A["y"] + sd * o)
        lamps.append(dict(p=P(x, y, .15), yaw=turn(x, y, (180 if sd > 0 else 0) if st_ else (-90 if sd > 0 else 90)), kind="road", district=""))
for x in np.arange(-250, 256, 20.0): lamps.append(dict(p=P(float(x), AV[0]["y"] - AV[0]["hw"] - PROM + 1.2, .15), yaw=turn(float(x), py, 90), kind="path", district=""))
for x in np.arange(-240, 250, 24.0): lamps.append(dict(p=P(float(x), my + 5.5, .15), yaw=turn(float(x), my, -90), kind="path", district=""))
for i, t in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1]): lamps.append(dict(p=P(mx + 14 * math.cos(t + .39), my_ + 14 * math.sin(t + .39), .15), yaw=math.degrees(t) + 180, kind="path", district=""))
for x in np.arange(-244, 250, 13.0): seats.append(dict(p=P(float(x), AV[0]["y"] - AV[0]["hw"] - PROM + 2.4, .15), yaw=turn(float(x), py, -90), kind="bench", district=""))
for t in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8: seats.append(dict(p=P(mx + 13.1 * math.cos(t), my_ + 13.1 * math.sin(t), .15), yaw=round(math.degrees(t) + 180, 1), kind="bench", district=""))      # between the paths, in front of the lamps
for x in np.arange(-230, 240, 9.0): xx, yy = float(x) + rng.uniform(-2, 2), rng.uniform(-252, -226); abs(xx + 5) > 9 and seats.append(dict(p=P(xx, yy, 0), yaw=turn(xx, yy, -90 + rng.uniform(-12, 12)), kind="beach_chair", district=""))


def front(bid, tag=None, off=2.2, i=0):
    p = [q for q in placed if q["mesh"] == bid and (tag is None or q.get("tag") == tag)][i]; x, y, yaw = p["raw"]; d = B[bid]["d"] / 2 + off; return x + d * math.cos(math.radians(yaw)), y + d * math.sin(math.radians(yaw)), yaw


def poi(pid, typ, name, x, y, yaw, r=2.0, z=.15, **k): pois.append(dict(id=pid, type=typ, name=name, p=P(x, y, z), yaw=turn(x, y, yaw), r=r, **k))
def poi_at(pid, typ, name, bid, tag=None, off=2.2, **k): x, y, yaw = front(bid, tag, off); poi(pid, typ, name, x, y, yaw + 180, building=bid, **k)


x, y, yaw = front("house_e", "home", 3.0); poi("player_start", "home", "Ev", x, y, yaw, building="house_e"); poi_at("home", "home", "Ev", "house_e", "home", 1.2)
for a in (("garage", "garage", "Lola'nın Garajı", "garage_lola"), ("dealer", "dealer", "Halcyon Motors", "dealer_halcyon"), ("clothes", "clothes", "Ola Moda", "clothes_store"), ("market", "market", "Fresco Market", "market_super"), ("diner", "food", "Pelican Diner", "diner_pelican"),
          ("club", "club", "Club Pulsar", "club_neon"), ("police", "police", "Santa Vela Polisi", "police_hq"), ("hospital", "hospital", "Santa Vela Hastanesi", "clinic"), ("fuel", "fuel", "Tidal Fuel", "gas_station"), ("cafe", "food", "Café Palmera", "cafe_palmera"),
          ("hotel_flamenca", "landmark", "Hotel Flamenca", "deco_flamenca"), ("hotel_miramar", "landmark", "Miramar Grand", "deco_miramar"), ("theater", "landmark", "Teatro Sol", "theater_sol"), ("tower_vela", "landmark", "Vela Tower", "tower_vela"), ("bank", "landmark", "Banco Sol", "bank_sol"),
          ("condo_azure", "landmark", "Azure Residences", "condo_azure"), ("marina", "landmark", "Vela Marina", "marina_office"), ("lighthouse", "landmark", "Vela Feneri", "lighthouse"), ("depot", "landmark", "Depo 9", "warehouse")): poi_at(*a)
poi("park", "landmark", "Solana Parkı", mx, my_, 0, 3); poi("pier_end", "landmark", "İskele", -5, -322, -90, 3, z=1.2); poi("pier_start", "landmark", "İskele Girişi", -5, -205, -90, 3); poi("calle_luna", "landmark", "Calle Luna", -128, -115, 90, 3)
poi("beach_north", "landmark", "Kuzey Plajı", 180, -225, -90, 3, z=0); poi("beach_south", "landmark", "Güney Plajı", -200, -225, -90, 3, z=0)

DIST = [("beach", "Vela Plajı", -300, 300, -340, -197), ("deco", "Deco Sahili", -270, -2, -197, -118), ("neon", "Neon Bölgesi", -2, 122, -197, -62), ("northshore", "Kuzey Sahil", 122, 280, -197, -62), ("coralline", "Coralline", -270, -2, -118, 50),
        ("downtown", "Şehir Merkezi", -2, 122, -62, 165), ("solana", "Solana", 122, 280, -62, 165), ("industrial", "Flamboyan", -270, -128, 50, 165), ("civic", "Hükümet Meydanı", -128, -2, 50, 165), ("palmetto", "Palmetto Mahallesi", -270, 280, 165, 266), ("marina", "Vela Marina", -280, 280, 266, 330)]
districts = [dict(id=i, name=n, poly=[P(*q)[:2] for q in ((a, c), (b, c), (b, d), (a, d))]) for i, n, a, b, c, d in DIST]


def where(p):
    for d in districts:
        q = d["poly"]; ins = False
        for i in range(4):
            a, b = q[i], q[i - 1]
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: ins = not ins
        if ins: return d["id"]
    return ""


for g in (parking, seats, lamps): [s_.__setitem__("district", where(s_["p"])) for s_ in g]
# parking bays must not sit inside a building
def inside(p, m=.4):
    for b in placed:
        c, s_ = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); dx, dy = p[0] - b["p"][0], p[1] - b["p"][1]; u, v = dx * c + dy * s_, -dx * s_ + dy * c
        if abs(u) < B[b["mesh"]]["d"] / 2 + 2.6 + m and abs(v) < B[b["mesh"]]["w"] / 2 + 1.2 + m: return b["mesh"]
bad = [q for q in parking if q["kind"] == "lot" and (inside(q["p"]) or math.dist(q["p"][:2], (-78.7, 111.1)) < 1)]; parking = [q for q in parking if q not in bad]          # the second rule: a bay under the canopy of the clinic

for l in lanes: l.pop("raw")
city = dict(name="Santa Vela", bounds=[[-300, -345], [300, 320]], nodes=nodes, lanes=lanes, walk_nodes=walk_nodes, walk_edges=walk_edges, pois=pois, parking=parking, seats=seats, street_lights=lamps, signals=heads, districts=districts)
os.makedirs(os.path.join(ROOT, "Content/Data"), exist_ok=True); os.makedirs(os.path.join(ROOT, "SourceArt/City"), exist_ok=True)
save_city = lambda: json.dump(city, open(os.path.join(ROOT, "Content/Data/city.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); save_city()
bl = [dict(id=f"{a}{s}", ground=b["ground"], outer=[P(*q) for q in rounded(*b["outer"], 5.5)], inner=[P(*q) for q in rounded(*b["inner"], 2.6)], rect=b["outer"], rect_in=b["inner"]) for (a, s), b in blocks.items()]
for p in placed: p["dims"] = [B[p["mesh"]]["w"], B[p["mesh"]]["d"], B[p["mesh"]]["h"]]
x_a, x_b = ST[1]["x"] - ST[1]["hw"], ST[1]["x"] + ST[1]["hw"]
area("pedstreet", x_a, x_b, AV[0]["y"] + AV[0]["hw"], AV[1]["y"] - AV[1]["hw"], name="Calle Luna")
world = dict(roads=roads, nodes=nodes, blocks=bl, buildings=placed, areas=areas, shore=[P(float(x), SHORE + 5 * math.sin(x / 47) + 3 * math.sin(x / 19)) for x in np.arange(-330, 331, 10.0)], beach_top=[P(float(x), BEACH_TOP) for x in np.arange(-300, 301, 10.0)],
             promenade=dict(y0=AV[0]["y"] - AV[0]["hw"] - PROM, y1=AV[0]["y"] - AV[0]["hw"]), marina=dict(y0=AV[4]["y"] + AV[4]["hw"], wall=279), pier=dict(x=-5, w=9, y0=-205, y1=-330, z=1.2), avenues=AV, streets=ST, no_road=[list(k) for k in NO_ROAD])
json.dump(world, open(os.path.join(ROOT, "SourceArt/City/world.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
# no parking in front of exits, garages and driveways: the world builder's plan knows every lowered kerb. It reads the two files just written
sys.path.insert(0, os.path.join(ROOT, "Tools/world")); import plan as town
n_all = len(parking); parking[:] = [q for i, q in enumerate(parking) if i not in set(town.blocked_bays)]; save_city(); print("cikis onundeki park yerleri silindi:", n_all - len(parking))

# ------------------------------------------------------------------ checks
lane_bad = [i for i, l in enumerate(lanes) if not l["next"]]; assert not lane_bad, lane_bad
for i, l in enumerate(lanes):
    for n in l["next"]: assert math.dist(l["pts"][-1], lanes[n]["pts"][0]) < .5, (i, n)
seen, todo = {0}, [0]
while todo:
    for n in lanes[todo.pop()]["next"] :
        if n not in seen: seen.add(n); todo.append(n)
print("serit", len(lanes), "ulasilan", len(seen), "| bina", len(placed), "cesit", len({p['mesh'] for p in placed}), "| park", len(parking), "atilan", len(bad), "| yaya dugum", len(walk_nodes), "| lamba", len(lamps), "| yer", len(pois), "| isik", len(heads), "| kullanilmayan bina", sorted(set(k for k in B if k[0] != "_") - {p['mesh'] for p in placed}))
over = []
for i, a in enumerate(placed):
    for b in placed[i + 1:]:
        ra, rb = [(abs(math.cos(math.radians(q["raw"][2]))) * B[q["mesh"]]["d"] + abs(math.sin(math.radians(q["raw"][2]))) * B[q["mesh"]]["w"], abs(math.sin(math.radians(q["raw"][2]))) * B[q["mesh"]]["d"] + abs(math.cos(math.radians(q["raw"][2]))) * B[q["mesh"]]["w"]) for q in (a, b)]
        if abs(a["raw"][0] - b["raw"][0]) < (ra[0] + rb[0]) / 2 - .05 and abs(a["raw"][1] - b["raw"][1]) < (ra[1] + rb[1]) / 2 - .05: over.append((a["mesh"], b["mesh"], a["block"]))
print("cakisan bina:", over)

from PIL import Image, ImageDraw
S = 2.6; im = Image.new("RGB", (int(680 * S), int(640 * S)), (60, 120, 150)); dr = ImageDraw.Draw(im); T = lambda p: ((p[1] + 345) * S, (320 - p[0]) * S)
dr.polygon([T(p) for p in world["shore"]] + [T((325, 285)), T((-325, 285))], fill=(222, 205, 160)); dr.polygon([T(P(290, -206)), T(P(290, 279)), T(P(-290, 279)), T(P(-290, -206))], fill=(150, 170, 120))
for r in roads: dr.line([T(p) for p in r["line"]], fill=(70, 70, 76), width=int(r["hw"] * 2 * S))
for n in nodes: x, y = T(n["p"]); dr.ellipse((x - 10 * S, y - 10 * S, x + 10 * S, y + 10 * S), fill=(70, 70, 76))
G = dict(paving=(196, 186, 170), lawn=(140, 175, 110), plaza=(205, 200, 195), park=(110, 165, 95), concrete=(175, 175, 175), garden=(135, 175, 105))
for b in bl: dr.polygon([T(p) for p in b["outer"]], fill=(190, 188, 182)); dr.polygon([T(p) for p in b["inner"]], fill=G[b["ground"]])
for a in areas: dr.polygon([T(p) for p in a["poly"]], fill=dict(lot=(90, 90, 96), pool=(80, 190, 220), pond=(70, 150, 170), driveway=(170, 170, 168), pedstreet=(214, 170, 140))[a["kind"]])
for l in lanes: dr.line([T(p) for p in l["pts"]], fill=(240, 220, 90) if l["junction"] else (235, 235, 235), width=1)
COL = dict(deco=(238, 120, 150), downtown=(90, 130, 190), services=(230, 160, 60), homes=(170, 110, 80))
for b in placed:
    c, s_ = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); w, d = B[b["mesh"]]["w"] / 2, B[b["mesh"]]["d"] / 2
    q = [T((b["p"][0] + u * c - v * s_, b["p"][1] + u * s_ + v * c)) for u, v in ((d, -w), (d, w), (-d, w), (-d, -w))]; dr.polygon(q, fill=COL[B[b["mesh"]]["team"]], outline=(30, 30, 30)); dr.line(q[:2], fill=(255, 255, 255), width=3); dr.text((T(b["p"])[0] - 24, T(b["p"])[1] - 5), b["mesh"][:11], fill=(0, 0, 0))
for p in parking: x, y = T(p["p"]); dr.rectangle((x - 2, y - 2, x + 2, y + 2), fill=(40, 90, 220))
for e in walk_edges: dr.line([T(walk_nodes[e["a"]]), T(walk_nodes[e["b"]])], fill=(255, 60, 60) if e.get("crossing") else (120, 40, 140), width=1)
for p in pois: x, y = T(p["p"]); dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 40, 40)); dr.text((x + 6, y - 5), p["id"], fill=(150, 0, 0))
for h in heads: x, y = T(h["p"]); dr.rectangle((x - 3, y - 3, x + 3, y + 3), fill=(0, 200, 0) if h["phase"] == 0 else (0, 120, 0))
im.save(os.path.join(ROOT, "SourceArt/City/plan.png"))
