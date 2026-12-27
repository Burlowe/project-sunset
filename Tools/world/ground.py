"""Blender (only for its exact 2D triangulation): the floor of the town as one connected surface, cut into tiles. Nothing overlaps: lines, covers and kerbs are areas of the same skin,
so nothing can flicker, and what the wheels touch is what is drawn.  blender --background --factory-startup --python Tools/world/ground.py
Writes SourceArt/Models/ground/town.glb and town.json."""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from plan import *
import marks
from glb import Glb

t0 = time.time(); OUTD = ROOT + "/SourceArt/Models/ground"; os.makedirs(OUTD, exist_ok=True); ST_ = 4.0
P2, EDG, FAC, INFO, KEY = [], [], [], [], {}


def vid(x, y):
    k = (round(x * 2000), round(y * 2000))                       # half a millimetre: closer points are the same point
    if k not in KEY: KEY[k] = len(P2); P2.append((k[0] / 2000, k[1] / 2000))
    return KEY[k]


def dense(pts, closed=True, step=ST_):
    out = []; n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]; L = math.hypot(b[0] - a[0], b[1] - a[1]); m = max(1, math.ceil(L / step - 1e-6)); out += [(a[0] + (b[0] - a[0]) * j / m, a[1] + (b[1] - a[1]) * j / m) for j in range(m)]
    return out if closed else out + [pts[-1]]


def face(mat, pr, pts, unit=None, step=ST_):
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts = pts[::-1]      # the triangulator wants counter-clockwise faces
    ids = [vid(*p) for p in dense(pts, True, step)]; ids = [v for i, v in enumerate(ids) if v != ids[i - 1]]
    if len(set(ids)) < 3 or len(set(ids)) != len(ids): return
    FAC.append(ids); INFO.append((mat, pr, unit))


def line(pts, closed=False, step=ST_): ids = [vid(*p) for p in dense(pts, closed, step)]; EDG.extend((a, b) for a, b in zip(ids, ids[1:] + (ids[:1] if closed else [])) if a != b)


def ring(r, rad, off, seg=8):
    """Outline of a rounded rectangle moved inwards by off."""
    x0, x1, y0, y1 = r; q = max(rad, .02); cs = ((x1 - q, y1 - q, 0), (x0 + q, y1 - q, 90), (x0 + q, y0 + q, 180), (x1 - q, y0 + q, 270)); R = q - off; out = []
    if R <= .001: return [(x0 + off, y0 + off), (x1 - off, y0 + off), (x1 - off, y1 - off), (x0 + off, y1 - off)]
    for cx, cy, a in cs: out += [(cx + R * math.cos(math.radians(a + 90 * i / seg)), cy + R * math.sin(math.radians(a + 90 * i / seg))) for i in range(seg + 1)]
    return out


# ------------------------------------------------------------------ outline and rings
face("Slab", 0, outline)
road = ring((ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"]), OUT_R, 0, 14); face("Asphalt", 1, road)
for o in RINGS[1:]: line(ring((ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"]), OUT_R, -o, 14), True)
for o in (.35, .75): line(ring((ROADS["x0"], ROADS["x1"], ROADS["y0"], ROADS["y1"]), OUT_R, o, 14), True)
for i in islands:
    b = i["kind"] == "block"; seg = 12 if b else 6
    face(dict(block="Slab", median="Lawn", lot="Soil")[i["kind"]], 2 if b else 8, ring(i["rect"], i["r"], 0, seg)); [line(ring(i["rect"], i["r"], o, seg), True) for o in RINGS[1:]]
    if b: [line(ring(i["rect"], i["r"], -o, seg), True) for o in (.35, .75)]
    if i["kind"] == "median":                                    # paved noses
        x0, x1, y0, y1 = i["rect"]
        for a in ((x0, x0 + 2.2), (x1 - 2.2, x1)) if i["av"] else ((y0, y0 + 2.2), (y1 - 2.2, y1)): face("Coral", 9, [(a[0], y0), (a[1], y0), (a[1], y1), (a[0], y1)] if i["av"] else [(x0, a[0]), (x1, a[0]), (x1, a[1]), (x0, a[1])])
for l in lots: r = l["rect"]; face("AsphaltLot", 5, ring(r, .5, 0, 4)); [line(ring(r, .5, -o, 4), True) for o in RINGS[1:]]
for c in corridors: face("AsphaltLot", 5, ring(c["rect"], .02, 0)); [line(ring(c["rect"], .02, -o), True) for o in RINGS[1:]]

# ------------------------------------------------------------------ pavements: a band of pavers at the kerb, the walk, the inside of the block
BASE = dict(paving="Yard", lawn="Lawn", plaza="Plaza", park="Lawn", concrete="Yard", garden="Lawn")
SIDES = {"sunset": ("Coral", "Deco"), "coralline": ("Coral", "Slab"), "solstice": ("PlazaDark", "Slab"), "flamboyan": ("PlazaDark", "Slab"), "palmetto": ("Lawn", "Slab"), "bayline": ("Lawn", "Slab"), "lighthouse": ("Lawn", "Slab"), "luna": ("Coral", "Slab"), "marlin": ("Coral", "Slab"), "northshore": ("Lawn", "Slab")}
for k in links:
    band, walk = SIDES[k["id"]]; w = 1.0 if band == "Lawn" else 1.35 if k["walk"] >= 4 else .95
    for s in (1, -1):
        if (k["id"] == "sunset" and s < 0) or (k["id"] == "bayline" and s > 0): continue
        a, b = k["e0"] + 7.2, k["e1"] - 7.2; h = k["hw"]; q = lambda o0, o1: [at(k, a, s * o0), at(k, b, s * o0), at(k, b, s * o1), at(k, a, s * o1)]
        if walk != "Slab": face(walk, 3, [at(k, k["e0"] + 5.5, s * h), at(k, k["e1"] - 5.5, s * h), at(k, k["e1"] - 5.5, s * (h + k["walk"])), at(k, k["e0"] + 5.5, s * (h + k["walk"]))])
        face(band, 4, q(h, h + w)); line([at(k, a, s * (h + w + .09)), at(k, b, s * (h + w + .09))])
for i, b in BLK.items():
    face(BASE[b["ground"]], 3.5, ring(b["rect_in"], 2.6, 0, 6))
    if BASE[b["ground"]] in ("Lawn",): line(ring(b["rect_in"], 2.6, -.10, 6), True)
x0, x1, y0, y1 = LUNA; face("Luna", 4.5, [(x0 + 1.2, y0 + 1.0), (x1 - 1.2, y0 + 1.0), (x1 - 1.2, y1 - 1.0), (x0 + 1.2, y1 - 1.0)]); face("Coral", 4.2, [(x0, y0 + .5), (x1, y0 + .5), (x1, y1 - .5), (x0, y1 - .5)]); xm = (x0 + x1) / 2; face("PlazaDark", 4.7, [(xm - .17, y0 + 1), (xm + .17, y0 + 1), (xm + .17, y1 - 1), (xm - .17, y1 - 1)])
for y in np.linspace(y0 + 12, y1 - 12, 6): face("PlazaDark", 4.6, [(x0 + 1.2, y - .2), (x1 - 1.2, y - .2), (x1 - 1.2, y + .2), (x0 + 1.2, y + .2)])
for mat, (x0, x1, y0, y1), pr in areas: face(mat, 5.5 + pr, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
for r in drive_areas: face("Drive", 7, [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])], step=1.5)
for b in W["buildings"]:                                         # a clean strip around every building
    if b["block"][0] in "0123" and BASE[BLK[b["block"]]["ground"]] == "Lawn": x0, x1, y0, y1 = foot(b, .55); face("Gravel" if b["block"][0] == "3" else "Slab", 4.8, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
for k, q in beds:
    face("Soil", 9, ring(q, .12, 0, 3)); [line(ring(q, .12, o, 3), True) for o in (.012, .024, .10, .115)]
for p in pools: q = pool_rect(p); face("PoolTile", 9, ring(q, .6, 0, 6)); [line(ring(q, .6, o, 6), True) for o in (.012, .34, .37)]
# promenade and marina
face("Deco", 3, [(OUT[0], PROM0), (OUT[1], PROM0), (OUT[1], PROM1), (OUT[0], PROM1)]); face("Coral", 3.4, [(OUT[0], PROM0), (OUT[1], PROM0), (OUT[1], PROM0 + .9), (OUT[0], PROM0 + .9)]); face("Coral", 3.4, [(OUT[0] + 9, PROM1 - 2.2), (OUT[1] - 9, PROM1 - 2.2), (OUT[1] - 9, PROM1), (OUT[0] + 9, PROM1)])
face("DeckY", 4, [(OUT[0] + 4, MAR0 + 2.6), (OUT[1] - 4, MAR0 + 2.6), (OUT[1] - 4, MAR0 + 7.4), (OUT[0] + 4, MAR0 + 7.4)]); face("Lawn", 4, [(OUT[0] + 9, MAR0 + .1), (OUT[1] - 9, MAR0 + .1), (OUT[1] - 9, MAR0 + 1.7), (OUT[0] + 9, MAR0 + 1.7)])
for r in PLATFORMS: face("DeckX", 5, [(r[0], WALL + .5), (r[1], WALL + .5), (r[1], r[3]), (r[0], r[3])])
line([(OUT[0], WALL - .5), (OUT[1], WALL - .5)])
# park: round square, paths, pond
def path_poly(a, b, w): d = math.hypot(b[0] - a[0], b[1] - a[1]); n = (-(b[1] - a[1]) / d * w / 2, (b[0] - a[0]) / d * w / 2); return [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])]
circ = lambda c, r, n=48: [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
for a, b in park_edges: face("Slab", 6.0, path_poly(a, b, 3.3)); face("Coral", 6.1, path_poly(a, b, 2.9)); [face(m, p_, circ(q, r, 20)) for q in (a, b) for m, p_, r in (("Slab", 6.0, 1.65), ("Coral", 6.1, 1.45)) if math.dist(q, HUB) > 9]
for r, m, pr in ((15.6, "Slab", 6.2), (15.3, "Deco", 6.3), (9.6, "PlazaDark", 6.4), (9.3, "Lawn", 6.5), (4.6, "PlazaDark", 6.7), (4.3, "Terrazzo", 6.8)): face(m, pr, circ(HUB, r))
for i in range(4): a = math.pi * i / 2; face("Deco", 6.6, path_poly((HUB[0] + 3 * math.cos(a), HUB[1] + 3 * math.sin(a)), (HUB[0] + 10 * math.cos(a), HUB[1] + 10 * math.sin(a)), 2.4))
for i in range(12): a = math.pi * i / 6; d = lambda r, b: (HUB[0] + r * math.cos(b), HUB[1] + r * math.sin(b)); face(["ArtCoral", "ArtYellow"][i % 2], 6.9, [d(1.1, a - .2), d(3.7, a), d(1.1, a + .2)])
face("ArtTeal", 6.95, circ(HUB, 1.0, 24))
for f in (1.10, .97, .90, .8, .66, .45):                         # rings of the pond by its own shape function
    pts = [];
    for i in range(56): a = 2 * math.pi * i / 56; r = 1 + .10 * math.sin(2 * a + .6) + .07 * math.sin(3 * a + 2); pts.append((POND[0] + 9.0 * r * f * math.sin(a), POND[1] + 17.0 * r * f * math.cos(a)))
    face({1.10: "Gravel", .97: "Bed"}.get(f), {1.10: 6.3, .97: 6.35}.get(f, 0), pts) if f > .95 else line(pts, True)
for mat, pr, poly, unit in marks.M: face(mat, pr, poly, unit)
# points that carry the shape: a grid, finer at the street corners and in the ramps
inside = lambda x, y: OUT[0] + .2 < x < OUT[1] - .2 and OUT[2] + .2 < y < OUT[3] - .2
for x in np.arange(OUT[0] + 1.6, OUT[1], 4.0):
    for y in np.arange(OUT[2] + 1.6, OUT[3], 4.0):
        if inside(x, y): vid(x + .13, y + .17)
for c in cuts:
    for i in np.arange(-c["hw"] - c["fl"], c["hw"] + c["fl"] + .01, .45 if c["kind"] == "ramp" else .5):
        for d in np.arange(-.2 if c["kind"] != "ramp" else -4.6, c["D"] + .1, .45): u, n = c["uc"] + i, c["n0"] + c["sg"] * d; x, y = (u, n) if c["ax"] == "x" else (n, u); inside(x, y) and vid(x, y)
    if c["kind"] != "ramp":
        for s in (-1, 1):
            for h in (c["hw"], c["hw"] + c["fl"]): u = c["uc"] + s * h; line([(u, c["n0"]), (u, c["n0"] + c["sg"] * (c["D"] + 1.2))] if c["ax"] == "x" else [(c["n0"], u), (c["n0"] + c["sg"] * (c["D"] + 1.2), u)], step=.5)
print(f"GROUND {len(P2)} points, {len(EDG)} edges, {len(FAC)} faces, {time.time() - t0:.1f} s", flush=True)
VO, _, FO, _, _, OF = delaunay_2d_cdt([Vector(p) for p in P2], EDG, FAC, 0, 2e-4, True); print(f"GROUND cut into {len(FO)} triangles, {len(VO)} points, {time.time() - t0:.1f} s", flush=True)

# ------------------------------------------------------------------ what every triangle is made of
R = np.array([v[:] for v in VO], float); T = np.array([f for f in FO], int); keep = np.array([bool(o) for o in OF]); PR = [p for _, p, _ in INFO]; NM = [m for m, _, _ in INFO]
best = np.array([max((q for q in o if NM[q] is not None), key=lambda q: (PR[q], q), default=-1) for o in OF]); base = np.array([any(PR[q] == 0 and NM[q] == "Slab" for q in o) for o in OF]); keep &= base & (best >= 0)
E1, E2 = R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]; A2 = E1[:, 0] * E2[:, 1] - E1[:, 1] * E2[:, 0]; keep &= np.abs(A2) > 2e-7; T, best, A2 = T[keep], best[keep], A2[keep]; T[A2 > 0] = T[A2 > 0][:, ::-1]      # clockwise in (north, east) = seen from above
mats = np.array([NM[b] for b in best], object); prio = np.array([PR[b] for b in best]); unit = [INFO[b][2] for b in best]; CX, CY = R[T].mean(1).T
sl, sr = s_low(CX, CY), s_road(CX, CY); inn = (sl < 0) & (sl > -.18); mats[inn & (prio < 12)] = "Kerb"; mats[inn & (prio == 12)] = "Tactile"; mats[(sr > 0) & (sr < .35) & (prio < 16)] = "Gutter"; mats[(sl < 0) & np.isin(mats, ("White", "Yellow"))] = "Kerb"
mats[(sl > 0) & (prio == 9) & (mats == "Coral")] = "Asphalt"            # the paved noses of the medians end at their round kerb
for k, q in beds: d = srr(CX, CY, q, .12); mats[(d > 0) & (d < .10)] = "Edging"; mats[(d >= .10)] = "Soil"
for p in pools: d = srr(CX, CY, pool_rect(p), .6); mats[(d > 0) & (d < .355)] = "Coping"; mats[d >= .355] = "PoolTile"
for b in W["blocks"]:                                            # a concrete edge between lawn and walk
    if BASE[b["ground"]] == "Lawn": d = srr(CX, CY, b["rect_in"], 2.6); mats[(d < 0) & (d > -.10) & (mats == "Slab")] = "Edging"
q = (CY > WALL - .5) & (np.abs(CX) < 400) & ~((CX > 25) & (CX < 55)) & ~((CX > -86) & (CX < -54)); mats[q] = "QuayStone"
unit = [u if m in ("Manhole", "Drain", "Grate", "Cover") else None for u, m in zip(unit, mats)]
print(f"GROUND materials {sorted(set(mats))}, {time.time() - t0:.1f} s", flush=True)

# ------------------------------------------------------------------ heights, normals, UVs, colours
warpn = lambda X, Y: (X + 7 * np.sin(np.pi * (Y + 180) / 442), Y - 17 * np.cos(np.pi * X / 540) * (1 - .65 * np.clip((Y + 270) / 560, 0, 1)))
Z = height(R[:, 0], R[:, 1]); WX, WY = warpn(R[:, 0], R[:, 1]); PW = np.stack([WX, WY, Z], 1); e = .05
S = lambda x, y: height(x, y, False); gx = (S(R[:, 0] + e, R[:, 1]) - S(R[:, 0] - e, R[:, 1])) / (2 * e); gy = (S(R[:, 0], R[:, 1] + e) - S(R[:, 0], R[:, 1] - e)) / (2 * e); gx, gy = np.clip(gx, -.15, .15), np.clip(gy, -.15, .15)
NS = np.stack([-gx, -gy, np.ones(len(R))], 1); NS /= np.linalg.norm(NS, axis=1)[:, None]
a, b, c = PW[T[:, 0]], PW[T[:, 1]], PW[T[:, 2]]; FN = -np.cross(b - a, c - a); FN[:, 2] = np.abs(FN[:, 2]); g = np.cross(b - a, c - a); g *= np.where(g[:, 2] < 0, -1, 1)[:, None]; AR = np.linalg.norm(g, axis=1); FN = g / np.maximum(AR, 1e-12)[:, None]
steep = FN[:, 2] < .985; CN = NS[T].copy()                       # corner normals: flat parts from the smooth ground, steep parts averaged over their bevel
near = np.zeros(len(R), bool); near[T[steep].ravel()] = True; inc = {}
for t in np.nonzero(near[T].any(1))[0]:
    for v in T[t]:
        if near[v]: inc.setdefault(int(v), []).append(t)
for t in np.nonzero(steep)[0]:
    for j, v in enumerate(T[t]):
        f = np.array(inc[int(v)]); f = f[FN[f] @ FN[t] > .62]; n = (FN[f] * AR[f][:, None]).sum(0); n0 = FN[f].sum(0); CN[t, j] = n0 / np.linalg.norm(n0)
UV = np.empty((len(T), 3, 2)); UV[:, :, 0] = R[T][:, :, 1]; UV[:, :, 1] = R[T][:, :, 0]
side = (steep & (FN[:, 2] < .75)) | np.isin(mats, ("Kerb", "Edging"))                 # along the kerb, and up
gsx = (s_low(CX + .01, CY) - s_low(CX - .01, CY)); gsy = (s_low(CX, CY + .01) - s_low(CX, CY - .01)); gl = np.hypot(gsx, gsy) + 1e-9; tx, ty = -gsy / gl, gsx / gl
st = steep & (FN[:, 2] < .75); h = np.hypot(FN[:, 0], FN[:, 1]) + 1e-9; tx = np.where(st, -FN[:, 1] / h, tx); ty = np.where(st, FN[:, 0] / h, ty); fl = np.where(np.abs(tx) > np.abs(ty), np.sign(tx), np.sign(ty)); tx, ty = tx * fl, ty * fl
u = R[T][:, :, 0] * tx[:, None] + R[T][:, :, 1] * ty[:, None]; ac = -(R[T][:, :, 0] * ty[:, None] - R[T][:, :, 1] * tx[:, None]); ac -= ac.mean(1)[:, None]; v_ = np.where(st[:, None], Z[T], .15 + np.abs(ac)); UV[side, :, 0] = u[side]; UV[side, :, 1] = v_[side]
for i, w in enumerate(unit):
    if w: cx, cy, hu, hv, yaw = w; dx, dy = R[T[i], 0] - cx, R[T[i], 1] - cy; ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); UV[i, :, 0] = (dx * ca + dy * sa) / hu * .5 + .5; UV[i, :, 1] = (-dx * sa + dy * ca) / hv * .5 + .5
# second UV: place across the lanes in lane widths (0 = median side), and 1 on the open road, 0 in junctions
U1 = np.zeros((len(R), 2)); C0 = np.stack([CX, CY], 1); L1 = np.zeros((len(T), 3, 2))
for k in links:
    m = (np.abs(C0[:, 1 if k["av"] else 0] - k["c"]) < k["hw"]) & (C0[:, 0 if k["av"] else 1] > k["e0"]) & (C0[:, 0 if k["av"] else 1] < k["e1"])
    if m.any(): o = R[T[m]][:, :, 1 if k["av"] else 0] - k["c"]; t = R[T[m]][:, :, 0 if k["av"] else 1]; sg = np.sign(o.mean(1))[:, None]; L1[m, :, 0] = (o * sg - k["med"] / 2) / LANE; L1[m, :, 1] = np.clip(np.minimum(t - k["e0"], k["e1"] - t) / 5, 0, 1) * np.clip((k["n"] + .12 - np.abs(o).mean(1)[:, None] / LANE + k["med"] / 2 / LANE) * 4, 0, 1)
# colours: R dirt, G second layer (sand on the promenade, worn asphalt, dry grass), B puddles, A free
rs, ls = s_road(R[:, 0], R[:, 1]), s_low(R[:, 0], R[:, 1]); K = np.zeros((len(R), 4)); K[:, 3] = 1
nz = lambda s, o=0: .5 + .5 * np.sin(R[:, 0] / s + 2.1 * np.sin(R[:, 1] / s / 1.7 + o) + o) * np.cos(R[:, 1] / s * .83 + 1.3 * np.sin(R[:, 0] / s / 2.3) + 2 * o)
K[:, 0] = np.where(rs > 0, .75 * smooth_np(.9, .1, rs), 0) + np.where((ls < 0), .35 * smooth_np(-.5, 0, ls), 0) + .25 * nz(7, 1)
for b in W["buildings"]: f = foot(b); d = -srr(R[:, 0], R[:, 1], f, .05); K[:, 0] += np.where(d > -.2, .55 * smooth_np(1.0, .05, d), 0)
for k in links: w = dict(sunset=0, solstice=.25, coralline=.55, flamboyan=.7, bayline=.6).get(k["id"], .85); d = np.abs(R[:, 1 if k["av"] else 0] - k["c"]); t = R[:, 0 if k["av"] else 1]; m = (d < k["hw"]) & (t > k["e0"] - 1) & (t < k["e1"] + 1); K[m, 1] = w
K[:, 1] = np.where(R[:, 1] < PROM1, np.maximum(K[:, 1], .95 * smooth_np(-193.5, -200.5, R[:, 1]) * (.45 + .55 * nz(9, 3))), K[:, 1])
for l in lots: x0, x1, y0, y1 = l["rect"]; m = (R[:, 0] > x0 - 1) & (R[:, 0] < x1 + 1) & (R[:, 1] > y0 - 1) & (R[:, 1] < y1 + 1); K[m, 1] = .75
K[:, 2] = np.where(rs > 0, smooth_np(1.6, .2, rs), 0); K = np.clip(K, 0, 1)

# ------------------------------------------------------------------ tiles of 128 m, one mesh per surface kind
SURF = dict(Lawn="grass", Soil="grass", Bed="sand", Gravel="sand", DeckX="wood", DeckY="wood"); SURF.update({m: "asphalt" for m in ("Asphalt", "AsphaltLot", "Patch", "White", "Yellow", "Bike", "Manhole", "Drain", "ArtCoral", "ArtYellow", "ArtPink", "ArtTeal", "ArtBlue")}); SURF.update({m: "tiles" for m in ("Deco", "Coral", "Luna", "Plaza", "PlazaDark", "Terrazzo", "PoolTile", "Coping", "Tactile", "Grate")})
surf = np.array([SURF.get(m, "concrete") for m in mats]); cell = np.stack([np.floor(PW[T][:, :, 0].mean(1) / 128), np.floor(PW[T][:, :, 1].mean(1) / 128)], 1).astype(int); G = Glb(); info = []
for cx, cy in sorted({tuple(c) for c in cell}):
    inc_ = (cell == (cx, cy)).all(1)
    for sf in sorted(set(surf[inc_])):
        m0 = inc_ & (surf == sf); parts = []; name = f"SM_G_{cx + 9:02d}_{cy + 9:02d}_{sf}"
        for mt in sorted(set(mats[m0])):
            idx = np.nonzero(m0 & (mats == mt))[0]; cor = np.concatenate([np.round(PW[T[idx]], 5), np.round(CN[idx], 3), np.round(UV[idx], 4), np.round(L1[idx], 3)], 2).reshape(-1, 10); w, first, inv = np.unique(cor, axis=0, return_index=True, return_inverse=True); vi = T[idx].reshape(-1)[first]
            parts.append(dict(mat=mt, P=w[:, :3], N=w[:, 3:6], uv=w[:, 6:8], uv1=w[:, 8:10], col=K[vi], T=inv.reshape(-1, 3)))
        G.mesh(name, parts); info.append(dict(name=name, surface=sf, tris=int(m0.sum()), materials=[p["mat"] for p in parts]))
# side walls of the town's outline: quay in the east, footing elsewhere
o = dense(outline, True, 4.0); PQ = np.array([(*warp(*p), height([p[0]], [p[1]])[0]) for p in o]); V, N_, U_, TT = [], [], [], []; run = 0
for i in range(len(o)):
    a, b = PQ[i], PQ[(i + 1) % len(o)]; L = math.hypot(b[0] - a[0], b[1] - a[1]); n = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L); east = (o[i][1] + o[(i + 1) % len(o)][1]) / 2 >= WALL - .01; dz = -5.5 if east else -1.2; s = len(V)
    V += [(a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], b[1], dz), (a[0], a[1], dz)]; N_ += [(*n, 0)] * 4; U_ += [(run, a[2]), (run + L, b[2]), (run + L, dz), (run, dz)]; run += L; TT += [(s, s + 1, s + 2), (s, s + 2, s + 3)]
V, N_, TT = np.array(V), np.array(N_), np.array(TT); q = np.cross(V[TT[:, 1]] - V[TT[:, 0]], V[TT[:, 2]] - V[TT[:, 0]]); f = (q * N_[TT[:, 0]]).sum(1) > 0; TT[f] = TT[f][:, ::-1]
G.mesh("SM_G_Quay_concrete", [dict(mat="QuayWall", P=V, N=N_, uv=np.array(U_), uv1=np.zeros((len(V), 2)), col=np.tile([.3, 0, 0, 1.], (len(V), 1)), T=TT)]); info.append(dict(name="SM_G_Quay_concrete", surface="concrete", tris=len(TT), materials=["QuayWall"]))
G.save(OUTD + "/town.glb"); json.dump(dict(meshes=info, materials=sorted(set(mats)) + ["QuayWall"], blocked_bays=[bays[i]["p"] for i in blocked_bays]), open(OUTD + "/town.json", "w"), indent=0)
print(f"GROUND done: {len(T)} triangles, {len(info)} meshes, {os.path.getsize(OUTD + '/town.glb') / 1e6:.1f} MB, {time.time() - t0:.1f} s", flush=True)
if __name__ == "__main__" and "--debug" in sys.argv:             # flat colour map for a quick look
    np.savez(OUTD + "/debug.npz", R=R, T=T, m=np.unique(mats.astype(str), return_inverse=True)[1], names=np.unique(mats.astype(str)), Z=Z)
