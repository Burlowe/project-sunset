# Part of dress.py: advertising, posters, the mural, graffiti and dirt on walls that are really empty (walls.py looks for them). World metres.
import walls
AR = random.Random(2024); ADS = "Velapop Nubesol Aerovela Marea Lawyer Rayo Crane Burger Halcyon".split(); PAPERS = "Boxing Surf Film Pulsar Boat Heladeria".split(); TAKEN = {}
for a_ in ADS: [INFO.setdefault(f"{m}@Sign_Ad_{a_}", INFO[m]) for m in ("ad_wall", "ad_roof", "billboard_fuel") if m in INFO]
for a_ in PAPERS: "poster_case" in INFO and INFO.setdefault(f"poster_case@Poster_{a_}", INFO["poster_case"])
BL = W["buildings"]; nth = lambda mesh, j=0, blk=None: [i for i, b in enumerate(BL) if b["mesh"] == mesh and (blk is None or b["block"] == blk)][j]


def on_wall(i, side, u, d, out=0.0):
    """World x, y of a point on a wall of building i and the yaw that looks away from the wall."""
    b = BL[i]; (nx, ny), (tx, ty) = walls.SIDES[side]; lx, ly = nx * (d + out) + tx * u, -(ny * (d + out) + ty * u); c, s = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); return b["p"][0] + lx * c - ly * s, b["p"][1] + lx * s + ly * c, b["yaw"] + math.degrees(math.atan2(-ny, nx))


def open_in_front(i, side, u, d, m=2.2):
    for q in (.6, 1.4, m): p = unwarp(*on_wall(i, side, u, d, q)[:2]); x, y = p; \
        bad = ((x > FEET[:, 0]) & (x < FEET[:, 1]) & (y > FEET[:, 2]) & (y < FEET[:, 3])).copy(); bad[i] = False
    return not bad.any()


def free(i, side, w, h, z0, z1, step=.3, m=2.2):
    """Spots of walls.py that nobody uses yet and that can be seen."""
    out = []
    for u, z, d, mat in walls.spots(BL[i]["mesh"], side, w, h, z0, z1, step):
        if any(abs(u - a) < (w + ww) / 2 + .12 and abs(z + h / 2 - b) < (h + hh) / 2 + .10 and abs(d - dd) < .6 for a, b, ww, hh, dd in TAKEN.get((i, side), ())): continue
        if open_in_front(i, side, u, d, m): out.append((u, z, d, mat))
    return out


def take(i, side, s, w, h): TAKEN.setdefault((i, side), []).append((s[0], s[1] + h / 2, w, h, s[2]))


def stick(name, i, side, s, w, h, depth=.5, k=1.0):
    """A decal on the wall: s = (u, z, d, ..) of its middle and lower edge."""
    x, y, yw = on_wall(i, side, s[0], s[2]); take(i, side, s, w, h); DECALS.append([name, round(x, 3), round(y, 3), round(BL[i]["p"][2] + s[1] + h / 2, 3), 0, round(yw + 180, 1), round(w * k, 2), round(h * k, 2), depth])


def hang(name, i, side, s, w, h, z=0.0, scale=1.0):
    x, y, yw = on_wall(i, side, s[0], s[2], .005); take(i, side, s, w, h); put(name, x, y, yw, z=BL[i]["p"][2] + s[1] + z, s=scale, check=False, world=True, solid=False)


near_to = lambda L, u=None, z=None: min(L, key=lambda s: (0 if u is None else abs(s[0] - u)) + (0 if z is None else 2 * abs(s[1] - z))) if L else None; report = []
# ================================================================ the mural: one wall of the flats on Solstice Blvd
i = nth("apt_modern_a", 0, "11"); s = near_to(free(i, "left", 8, 4, .2, 9, .1), 0, .4)
if s: stick("Mural", i, "left", s, 8.0, 4.0); TAKEN[(i, "left")].append((0, 3, 40, 8, s[2]))
report.append(("mural", bool(s)))


# ================================================================ boards of 8 x 4 m: on walls, on flat roofs, on their own feet beside the road
def wall_ad(ad, mesh, j, blk, side, u, z, k=1.0):
    i = nth(mesh, j, blk); s = near_to(free(i, side, 8.4 * k, 4.4 * k, 2.4, 40), u, z); report.append((ad, bool(s))); s and hang(f"ad_wall@Sign_Ad_{ad}", i, side, s, 8.4 * k, 4.4 * k, .2 * k, k)
def roof_ad(ad, mesh, j, blk, yaw, back=1.5, along=0.0):
    """On the roof, near the edge on the side that looks to the world direction yaw (raw), where an area of 8 x 3 m is flat."""
    i = nth(mesh, j, blk); b = BL[i]; x0, y0, D, I = walls.wall(mesh)["roof"]; rel = math.radians(yaw - b["raw"][2]); f = (math.cos(rel), -math.sin(rel)); r = (-math.sin(rel), -math.cos(rel)); best = None
    H = D[D > 2]; levels = [np.median(D[np.abs(D - v) < .1]) for v in np.unique(np.round(H * 4) / 4)]; ext = max(abs(f[0]) * D.shape[1], abs(f[1]) * D.shape[0]) * .125
    for a in np.arange(ext - back, ext - 9, -.25):
        for t in sorted(np.arange(-14, 14.1, .5), key=lambda t: abs(t - along)):
            P = np.array([(a - 2.6 * p, t + q * 4.1) for p in np.linspace(0, 1, 7) for q in np.linspace(-1, 1, 13)]); X, Y = P[:, 0] * f[0] + P[:, 1] * r[0], P[:, 0] * f[1] + P[:, 1] * r[1]; ix, iy = ((X - x0) / .25).astype(int), ((Y - y0) / .25).astype(int)
            if ix.min() < 0 or iy.min() < 0 or ix.max() >= D.shape[1] or iy.max() >= D.shape[0]: continue
            z = D[iy, ix]; Q = [(a - p, t + q) for p in (0, 2.4) for q in (-3.6, -1.2, 1.2, 3.6)]; f_ = np.array([D[int((u * f[1] + v * r[1] - y0) / .25), int((u * f[0] + v * r[0] - x0) / .25)] for u, v in Q]); m = np.median(f_)
            if m > 3 and np.abs(f_ - m).max() < .10 and z.max() < m + 1.0: best = (a, t, float(m)); break      # the eight feet stand on one level, nothing under the board is higher than its lower edge
        if best: break
    report.append((ad, bool(best)))
    if not best: return
    a, t, z = best; lx, ly = a * f[0] + t * r[0], -(a * f[1] + t * r[1]); c, s = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); put(f"ad_roof@Sign_Ad_{ad}", b["p"][0] + lx * c - ly * s, b["p"][1] + lx * s + ly * c, b["yaw"] + math.degrees(rel), z=b["p"][2] + z, check=False, world=True, solid=False)


# turned towards the drivers who come along the street, as real boards are
for ad, mesh, blk, yw, look, along, back in (("Marea", "bar_row", "02", -90, -108, 9, 3), ("Aerovela", "shop_row_a", "01", 0, -42, 0, 1.5), ("Velapop", "shop_row_b", "11", 0, -42, 0, 1.5), ("Nubesol", "shop_row_a", "02", 180, 138, 0, 1.5), ("Burger", "shop_row_b", "11", -90, -132, 0, 1.5), ("Halcyon", "market_super", "23", 90, 132, 8, 2.5)):
    same = [q for q, b in enumerate(BL) if b["mesh"] == mesh and b["block"] == blk]; roof_ad(ad, mesh, same.index(next(q for q in same if BL[q]["raw"][2] == yw)), blk, look, back, along)
wall_ad("Rayo", "club_neon", 0, "02", "right", 7.5, 4.6); wall_ad("Crane", "theater_sol", 0, "02", "back", 0, 5.0); wall_ad("Lawyer", "market_super", 0, "23", "left", -9, 2.9)
for ad, x, y, yaw in (("Lawyer", -263.6, 38, -68), ("Halcyon", 263.6, -96, 70), ("Velapop", 263.6, 112, -112), ("Crane", -263.6, -104, 68)): report.append((ad + " stand", put(f"billboard_fuel@Sign_Ad_{ad}", x, y, yaw, what=("poi",))))

# ================================================================ show cases with light at the places the posters talk about
def case(p, mesh, blk, side, u, n=1):
    i = nth(mesh, 0, blk); L = free(i, side, 1.25, 1.85, .75, 3.0, .1); s = near_to(L, u, .95); report.append(("case " + p, bool(s))); s and hang(f"poster_case@Poster_{p}", i, side, s, 1.25, 1.85, .10)
for p, mesh, blk, side, u in (("Film", "theater_sol", "02", "front", 9), ("Boxing", "theater_sol", "02", "front", -9), ("Film", "theater_sol", "02", "left", 13), ("Pulsar", "club_neon", "02", "left", 12), ("Pulsar", "club_neon", "02", "left", 10), ("Pulsar", "bar_row", "02", "left", 6), ("Heladeria", "cafe_palmera", "00", "left", 6), ("Heladeria", "cafe_palmera", "00", "right", -6),
                             ("Boat", "marina_office", "marina", "back", 2), ("Surf", "deco_marlin", "00", "right", -10), ("Surf", "shop_row_a", "11", "right", -6), ("Boat", "deco_coralline", "01", "right", -11), ("Film", "deco_miramar", "01", "left", 11), ("Boat", "condo_azure", "03", "front", 8), ("Boxing", "diner_pelican", "11", "left", 6)): case(p, mesh, blk, side, u)

# ================================================================ glued posters: rows of the same few sheets, as street posters are, on walls of yards and alleys
YARDS = [(i, sd) for i, b in enumerate(BL) if b["block"][0] in "012" and b["block"][0] != "b" and b["mesh"].startswith(("shop", "theater", "club", "bar", "warehouse", "market", "diner", "garage", "apt", "parking", "clothes", "gas")) for sd in ("back", "left", "right")]
n = 0
for i, sd in AR.sample(YARDS, len(YARDS)):
    if n >= 13: break
    k = AR.choice((2, 3, 3, 4)); L = free(i, sd, 1.04 * k, 1.62, .45, 2.7)
    if not L: continue
    s = AR.choice(L); ids = AR.sample(PAPERS, 2); n += 1; u0 = s[0] - 1.04 * (k - 1) / 2; take(i, sd, s, 1.04 * k, 1.62)
    for q in range(k): x, y, yw = on_wall(i, sd, u0 + q * 1.04, s[2]); DECALS.append(["Paper" + ids[q % 2 if k != 3 else (0, 0, 1)[q]], round(x, 3), round(y, 3), round(BL[i]["p"][2] + s[1] + .80 + AR.uniform(-.03, .03), 3), 0, round(yw + 180, 1), 1.0, 1.5, .4])
report.append(("poster rows", n)); n = 0
for i, sd in AR.sample(YARDS, len(YARDS)):                          # single old sheets
    L = free(i, sd, 1.1, 1.5, .5, 2.6)
    if L and n < 12: stick("PosterTorn", i, sd, AR.choice(L), 1.0, 1.4); n += 1

# ================================================================ graffiti where nobody looks at night, then dirt: feet of walls, runs under ledges, rust
G_ = [("GraffitiVela", 3.4, 1.7), ("GraffitiOla", 2.6, 1.3), ("GraffitiFlamingo", 1.6, 1.6), ("GraffitiMarlin", 3.0, 1.5), ("GraffitiTag", 1.6, .8), ("GraffitiTag", 1.6, .8)]; n = 0
for q, (i, sd) in enumerate(AR.sample(YARDS, len(YARDS))):
    if BL[i]["mesh"].startswith(("clothes", "gas")): continue
    g, w, h = G_[q % len(G_)]; L = free(i, sd, w * .92, h * .92, .3, 2.7)
    if L and n < 24: stick(g, i, sd, near_to(L, AR.uniform(-9, 9), AR.uniform(.5, .9)), w, h, k=AR.uniform(.9, 1.0)); n += 1
report.append(("graffiti", n)); c_ = Counter()
for i, b in enumerate(BL):
    if b["block"][0] not in "012" or b["mesh"].startswith(("tower", "bank")): continue
    old = 1.0 if b["mesh"].startswith(("shop", "warehouse", "garage", "parking", "theater", "apt_c", "market")) else .55
    for sd in ("back", "left", "right"):
        L = free(i, sd, 3.6, .5, 0, .7, .2, 1.0); L = [s for s in L if s[1] < .25]
        while L:                                                  # one after another along the foot of the wall
            s = L[0]; AR.random() < .62 * old and (stick("FootDirt", i, sd, (s[0], max(0, s[1] - .05), s[2]), 4.0, AR.uniform(.7, 1.0)), c_.update(foot=1)); L = [q for q in L if abs(q[0] - s[0]) > 4.2 or abs(q[2] - s[2]) > .3]
        L = free(i, sd, 1.3, 2.4, 1.2, 14, .4, 1.0); top = {}
        for s in L: k_ = (round(s[0] / 2.6), round(s[2], 1)); top[k_] = max(top.get(k_, s), s, key=lambda q: q[1])
        for s in top.values():
            r_ = AR.random()
            if r_ < .26 * old: h = AR.uniform(2.2, 3.2); stick("WaterRun", i, sd, (s[0], s[1] + 2.4 - h, s[2]), 1.6, h); c_.update(water=1)
            elif r_ < .35 * old: stick("RustRun", i, sd, (s[0], s[1] + .3, s[2]), .8, 2.1); c_.update(rust=1)
print("ADS", report, dict(c_))
