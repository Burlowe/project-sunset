# Part of dress.py: small lights that belong to the map itself (build_level.py turns NIGHT into components with the tag NightLight, which the lamp system of the game reads).
NIGHT = {}; NR = random.Random(31)
def glow(kind, color, lumens, radius, cone, x, y, z, pitch=-90, yaw=0, always=False):
    """x, y world metres. cone: half angle, 180 = all around."""
    NIGHT.setdefault(f"{kind}|{color}|{lumens}|{radius}|{cone}|{int(always)}", []).append([round(x, 2), round(y, 2), round(z, 2), pitch, round(yaw, 1)])


# ---------------------------------------------------------------- terraces: a lantern on every table of cafes, bars and hotels; every second one is a real light
tables = []
for n_, h_ in (("s_cafe_table", .745), ("cafe_table", .797), ("patio_set", .745)):
    for t in PROPS.get(n_, dict(at=[]))["at"]:
        x, y = unwarp(t[0], t[1])
        if y < -70 or y > 262 or (x > -2 and x < 122 and y < 165): tables.append((t[0], t[1], t[2] + h_ * t[6]))
used_ = []
for x, y, z in tables:
    put("table_lamp", x, y, NR.uniform(0, 360), z=z, check=False, world=True, solid=False)
    if all(math.hypot(x - a, y - b) > 3.4 for a, b in used_): glow("Wall", "ffb35c", 170, 5.2, 180, x, y, z + .34); used_.append((x, y))

# ---------------------------------------------------------------- floodlights at the palms: warm on the boulevards, pink and cyan in the neon district
def uplit(x, y, z, color="ffd19a", lumens=1400, off=1.25, side=0.0, radius=17):
    a = math.radians(side); px, py = x + off * math.cos(a), y + off * math.sin(a); put("uplight", px, py, side + 180, z=z, check=False, world=True, solid=False); glow("Wall", color, lumens, radius, 30, px, py, z + .22, 77, side + 180)


k_ = 0
for t in street_trees:
    if t["road"] != "median": continue
    k_ += 1; x, y = t["raw"]
    if k_ % 2 and y > -170: continue                             # on Sunset Drive every palm, elsewhere every second one
    a, b = warp(x, y); neon = -2 < x < 122 and y < -62; uplit(a, b, float(ground_z(x, y)[0]), ("ff4fa6", "38c6ff")[k_ // 2 % 2] if neon else "ffd19a", 1900 if neon else 1500, side=NR.choice((0, 180)))
for x, y in [t["raw"] for t in street_trees if t["road"] == "promenade"][1::4]: a, b = warp(x, y); uplit(a, b, float(ground_z(x, y)[0]), "ffd19a", 900, side=0, radius=13)
for kind, (x0, x1, y0, y1) in beds:                                # trees in the beds of the plazas
    if kind == "plaza" and (x1 - x0) > 3 and (y1 - y0) > 3: a, b = warp((x0 + x1) / 2, (y0 + y1) / 2); uplit(a, b, float(ground_z((x0 + x1) / 2, (y0 + y1) / 2)[0]), "ffd8a6", 800, .8, NR.choice((0, 90, 180, 270)), 9)
a, b = warp(*FOUNTAIN); [glow("Wall", "bfe6ff", 520, 6, 180, a + 1.9 * math.cos(q), b + 1.9 * math.sin(q), .62) for q in (.6, 2.7, 4.8)]
for i in range(4): q = math.pi / 4 + math.pi / 2 * i; a, b = warp(HUB[0] + 7.0 * math.cos(q), HUB[1] + 7.0 * math.sin(q)); uplit(a, b, .15, "ffd19a", 1100, .7, 90 * i, 13)
# ---------------------------------------------------------------- light that falls out of windows and from signs onto the pavement
def spill(mesh, color, lumens, radius, at_, z=3.4, out=1.6, pitch=-62, cone=62, always=False):
    """Soft floods along the front of every building of this kind: at_ = places along the front, metres from its middle."""
    for b in W["buildings"]:
        if b["mesh"] != mesh: continue
        c, s = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"])); d = b["dims"][1] / 2 + out
        for t in at_: glow("Wall", color if isinstance(color, str) else color[at_.index(t) % len(color)], lumens, radius, cone, b["p"][0] + d * c - t * s, b["p"][1] + d * s + t * c, b["p"][2] + z, pitch, b["yaw"], always)


spill("club_neon", ("ff4fae", "5b7bff"), 1500, 11, (-9, 0, 9), 4.2, .7); spill("bar_row", ("ff7a4a", "ffc27a", "ff5fa0"), 800, 9, (-9.3, 0, 9.3)); spill("shop_row_a", "ffd9a6", 700, 8, (-12, 0, 12)); spill("shop_row_b", "ffe2b8", 700, 8, (-10, 0, 10)); spill("clothes_store", "ffe6c4", 900, 9, (-4, 4)); spill("market_super", "fff0d8", 1300, 12, (-13, 0, 13), 4.4, 2.2)
spill("gas_station", "f4f6ff", 2600, 14, (-3.6, 3.6), 5.0, -6.5, -90, 72); spill("garage_lola", "ffd9a0", 1500, 12, (-3, 5), 4.6, .8); spill("dealer_halcyon", "fff2dc", 1400, 12, (-12, 0, 12), 4.6, 1.0); spill("tower_vela", "dfe9ff", 1500, 13, (-9, 9), 4.8, .6); spill("tower_halcyon", "fff0da", 1500, 13, (-10, 0, 10), 4.8, .6); spill("tower_atrium", "ffe2b0", 1500, 13, (-9, 9), 4.8, .6)
print("NIGHT", {k: len(v) for k, v in NIGHT.items()}, "tables", len(tables))
# how many lamps are near one another: the game makes real lights of the nearest 150 within 170 m
ALL_ = np.array([l["p"][:2] for l in LIGHTS] + [q[:2] for v in NIGHT.values() for q in v] + [l["p"][:2] for l in C["street_lights"]]); print("lamps within 170 m:", {n: int((np.hypot(ALL_[:, 0] - x, ALL_[:, 1] - y) < 170).sum()) for n, x, y in (("coast", -60, -190), ("neon", 45, -186), ("plaza", 51, -52), ("luna", -127, -140), ("homes", -200, 160))}, {n: round(float(np.sort(np.hypot(ALL_[:, 0] - x, ALL_[:, 1] - y))[149])) for n, x, y in (("coast", -60, -190), ("neon", 45, -186), ("plaza", 51, -52), ("luna", -127, -140))})
