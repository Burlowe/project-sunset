# Part of dress.py: insides of the blocks, gardens, marina, wires, lawns, litter.
def rot(p, yaw, f, r): c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return p[0] + f * c - r * s, p[1] + f * s + r * c
def run(name, a, b, step, yaw_off=0, gaps=(), start_post=None, **k):
    """Panels from a to b (raw points on one axis); gaps: (from, to) along the line. Panels are stretched a little so that they end exactly at b."""
    L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); parts = []; t = 0.0
    for g0, g1 in sorted(gaps): 
        if g0 > t + .4: parts.append((t, min(g0, L)))
        t = max(t, g1)
    if t < L - .4: parts.append((t, L))
    for p, q in parts:
        n = max(1, round((q - p) / step)); s = (q - p) / n
        for i in range(n): m = p + s * (i + .5); put(name, a[0] + u[0] * m, a[1] + u[1] * m, math.degrees(math.atan2(u[1], u[0])) + 90 + yaw_off, sx=s / step, s=1.0, clear=.5, what=("prop",), **k)


# ================================================================ homes
for p in parcels:
    b = W["buildings"][p["b"]]; k = p["b"]; f = foot(b); s = p["side"]; x0, x1, y0, y1 = p["rect"]; cx = b["raw"][0]; w, d, _ = b["dims"]; villa = b["mesh"].startswith("villa"); front, back, edge, dx = p["front"], p["back"], p["edge"], p["dx"]; ox = cx + s * (w / 2 - 2.2); home = k == next(i for i, q in enumerate(W["buildings"]) if q["mesh"] == "house_e" and q.get("tag") == "home"); pool = next((q for q in pools if q["name"] == "villa" and x0 < (q["rect"][0] + q["rect"][1]) / 2 < x1 and abs((q["rect"][2] + q["rect"][3]) / 2 - back) < 14 and (s > 0) == ((q["rect"][2] + q["rect"][3]) / 2 > GARDEN_MID)), None)
    kind = ("fence_wall", "fence_iron")[k % 2] if villa else ("fence_picket", "fence_picket", "fence_chain", "fence_picket", "fence_wall")[k % 5]; rear = "fence_wall" if villa else ("fence_chain", "fence_picket", "fence_wall")[(int(cx) // 40) % 3]
    # sides: from the house front to the middle of the block; the shared line belongs to the southern house. Behind: one line for both rows
    yf = front - s * 2.2
    if not p["last"]: run(kind if kind != "fence_iron" else "fence_wall", (x1, yf), (x1, GARDEN_MID), 2.5)
    if p["first"]: run("hedge_straight" if k % 2 else "fence_picket", (x0 + .55, yf), (x0 + .55, GARDEN_MID), 2.0 if k % 2 else 2.5)
    if p["last"]: run("hedge_straight" if k % 2 == 0 else "fence_picket", (x1 - .55, yf), (x1 - .55, GARDEN_MID), 2.0 if k % 2 == 0 else 2.5)
    if s < 0: run(rear, (x0 + .4, GARDEN_MID), (x1 - .4, GARDEN_MID), 2.5)
    for a, e in ((x0 + (.6 if p["first"] else .1), f[0] - .15), (f[1] + .15, x1 - .1)):            # short pieces from the house to the side fence with a gate
        if e - a > 1.6: run(kind if kind not in ("fence_wall",) else "fence_picket", (a, yf), (e, yf), 2.5, gaps=((e - a - 1.25, e - a),) if e > f[1] else ()); e > f[1] and put("gate_picket", e - .62, yf, 0 if s < 0 else 180, check=False)
    # towards the street
    gaps = [(dx - 1.0 - x0, dx + 1.0 - x0), (ox - 2.2 - x0, ox + 2.2 - x0)]; line = edge - s * .35; q = k % 4
    if home: run("fence_picket", (x0 + .3, line), (x1 - .3, line), 2.5, gaps=gaps)
    elif villa: run(kind, (x0 + .3, line), (x1 - .3, line), 2.5, gaps=gaps); [put("lamp_park", dx + e, line - s * .5, 90 * s, check=True, clear=.7) for e in (-1.3, 1.3)]
    elif q in (0, 2): run("fence_picket" if q == 0 else "hedge_straight", (x0 + .3, line), (x1 - .3, line), 2.5 if q == 0 else 2.0, gaps=gaps)
    else: [put(flower(), t, line - s * .25, rng.uniform(0, 360)) for t in np.arange(x0 + .8, x1 - .8, .8) if min(abs(t - dx) - 1.0, abs(t - ox) - 2.1) > .3]
    put("letter_box", ox - s * 2.85, edge + s * 2.56, 90 * s, clear=.5); [put(n, ox + s * 2.35, front + s * (1.0 + i * .75), 90 * s, clear=.5) for i, n in enumerate(("bin_wheelie_green", "bin_wheelie_blue"))]; put("garden_hose", f[1] + .02, front - s * 3.2, 0, z=float(ground_z(f[1] + .3, front - s * 3.2)[0]), check=False)
    # trees and bushes: one tall in front, one or two behind, always different
    r = random.Random(k * 7 + 3); T = lambda *n: r.choice(n); tall = ("walk", "door")
    fx = (x0 + dx - 1.6) / 2 if s > 0 else (x1 + dx + 1.6) / 2; put(T("palm_royal_s", "palm_fan_l", "palm_coco_c", "tree_poinciana", "palm_royal_m") if edge - front > -99 else None, fx, (front + edge) / 2 + s * .6, r.uniform(0, 360), s=r.uniform(.9, 1.05), what=tall); put(T("bush_hibiscus", "palm_cluster_s", "agave", "bush_bougainvillea"), f[0] - 1.6 if s > 0 else f[1] + 1.6, front + s * 1.6, r.uniform(0, 360), s=.85, solid=False); put(T("palm_cluster", "bush_hibiscus", "agave"), min(x1 - 1.2, ox + 3.4) if s > 0 else max(x0 + 1.2, ox - 3.4), front + s * 3.6, r.uniform(0, 360), s=.8, solid=False)
    gy = lambda t: back + (GARDEN_MID - back) * t; put(T("tree_ficus_s", "tree_poinciana", "tree_ficus_s", "palm_coco_c"), x0 + (x1 - x0) * r.uniform(.12, .25), gy(.72), r.uniform(0, 360), what=tall); put(T("palm_royal_m", "palm_coco_a", "palm_fan_l", "tree_ficus_s"), x0 + (x1 - x0) * r.uniform(.78, .9), gy(r.uniform(.6, .85)), r.uniform(0, 360), what=tall)
    for i in range(7): put(T("bush_hibiscus", "bush_bougainvillea", "palm_cluster_s", "palm_cluster", "agave", "grass_muhly"), x0 + 1.4 + (x1 - x0 - 2.8) * (i + r.uniform(.2, .8)) / 7, GARDEN_MID - (GARDEN_MID - back) / abs(GARDEN_MID - back) * r.uniform(1.3, 1.8), r.uniform(0, 360), s=r.uniform(.7, 1.0), solid=False)
    for i in range(3): put(T("bush_hibiscus", "bush_bougainvillea", "palm_cluster_s"), x1 - 1.3, gy(.25 + .22 * i), r.uniform(0, 360), s=r.uniform(.65, .9), solid=False)
    # behind the house: terrace furniture, grill, line, toys
    ty = back - s * (1.75 if not villa else 2.1); put("patio_set", cx - w * .16, ty, r.uniform(0, 360)); put(T("umbrella_white", "umbrella_teal", "umbrella_coral"), cx - w * .16 + 1.55, ty - s * .5, 0) if r.random() < .6 else None; put("bbq", cx + w * .30, ty - s * .4, 90 * s); put(T("planter_agave", "planter_big"), cx + w * .40, ty + s * .6, 0); r.random() < .7 and put("patio_chair", cx + w * .12, ty - s * .5, r.uniform(0, 360))
    if not villa and r.random() < .55: put("laundry_line", x0 + 3.0, gy(.42), 0 if r.random() < .5 else 90, solid=False)
    if r.random() < .40: put("garden_set", cx - s * 2.6, front + s * 3.4, 90 * s, solid=False)
    if r.random() < .35 and not villa: put("basketball_hoop", ox + s * 2.0, front - s * .5 + s * 1.0, 90 * s, what=("door",))
    if r.random() < .30: put(T("kayak", "tyre_stack", "surfboards"), x1 - 1.1, gy(.12), 0)
    if pool:
        px0, px1, py0, py1 = pool["rect"]; m = (px0 + px1) / 2; [put("pool_chair", px0 + 1.6 + i * 1.5, (py0 if s < 0 else py1) + (-s) * -1 * 1.0 * (1 if s > 0 else -1), -90 if s > 0 else 90, what=()) for i in range(0)]; near = py1 if s > 0 else py0; far = py0 if s > 0 else py1
        for i in range(4): put("pool_chair", px0 + 1.3 + i * 1.75, far - s * 1.25, 90 * s, clear=.5)
        put(T("umbrella_white", "umbrella_coral", "umbrella_teal"), px0 + 2.2 + 1.75, far - s * 1.0, 0); put("pool_ladder", px1 - .33, (py0 + py1) / 2, 180, check=False); put("palm_cluster", px0 - 1.0, far - s * 1.4, r.uniform(0, 360), solid=False); put("palm_royal_s", px1 + 1.2, far - s * 1.2, r.uniform(0, 360), what=tall); put("beach_ball", px0 + 1.1, near + s * .8, 0)

# ================================================================ Calle Luna: tiles, trees in pots, cafe tables, lamps, bollards at both ends
x0, x1, y0, y1 = LUNA; xm = (x0 + x1) / 2; LUNA_FREE = (xm - 2.0, xm + 2.0)
for y in (y0 + .75, y1 - .75):
    for i in range(7): put("bollard", x0 + 1.0 + i * (x1 - x0 - 2.0) / 6, y, 0, clear=0, what=("poi", "walk"))
i = 0
for y in np.arange(y0 + 8, y1 - 6, 7.4):
    y = float(y)
    for s in (-1, 1):
        x = xm + s * 3.55
        if (i + (s > 0)) % 3 == 0: put(first("planter_big", "planter_long"), x, y, 90, what=("poi",)); put("tree_ficus_s", x, y + 2.2, rng.uniform(0, 360), s=.72, what=("walk",)) if i % 2 else put("palm_royal_s", x, y + 2.0, rng.uniform(0, 360), s=.9, what=("walk",))
        elif (i + (s > 0)) % 3 == 1:
            for e in (0, 2.3): put(first("cafe_table", "patio_set"), x, y + e, rng.uniform(0, 360)); put(first("patio_heater", pick("umbrella_coral", "umbrella_teal", "umbrella_white")) if rng.random() < .3 else pick("umbrella_coral", "umbrella_teal", "umbrella_white"), x + s * .1, y + 1.15, rng.uniform(0, 360))
        else: put(first("bench_deco", "bench_wood"), x + s * .3, y, 90 + 90 * s); put("trash_bin", x + s * .3, y + 1.6, 0); put("planter_agave", x + s * .3, y - 1.6, 0)
    i += 1
for i, y in enumerate(np.arange(y0 + 7, y1 - 4, 13.0)):
    s = 1 if i % 2 else -1; x = xm + s * 5.0; z = float(ground_z(x, y)[0]); put("lamp_park", x, float(y), -90 * s, z=z, check=False)
for y in (-151.5, -136.0, -104.0, -90.5):                         # shade in the middle: a tree with benches around it
    put("tree_ficus_s", xm, y, rng.uniform(0, 360), s=.95, what=("walk",)); [put(first("bench_deco", "bench_wood"), xm + a * 1.25, y + b * 1.55, 0 if a > 0 else 180 if a < 0 else 90 if b > 0 else -90, what=("prop",)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]; [put(flower(), xm + a * .55, y + b * .55, 0, s=.7) for a in (-1, 1) for b in (-1, 1)]
for y, a in ((y0 + 6.2, -90), (y1 - 4.6, 90)): put("luna_gate", xm, y, a, check=False, solid=True)
for i, (y, s) in enumerate(((-146.5, 1), (-137.5, -1), (-128.0, 1), (-119.5, -1), (-104.5, 1), (-96.0, -1), (-88.5, 1))): put(("stall_fruit", "stall_craft", "stall_flowers")[i % 3], xm + s * 4.25, y, 180 if s > 0 else 0, what=("prop", "poi"))
for y in (y0 + 8.4, y1 - 7.4): put("chalk_sign", xm + 3.8, y, 90)
for x, s in ((-144.9, 1), (-112.7, -1)):                          # walls with bougainvillea hide the car parks
    run("fence_wall", (x, -127.6), (x, -100.6), 2.5); [put("vine_bougainvillea", x + s * .16, y, 0 if s > 0 else 180, s=.55, check=False) for y in np.arange(-126, -101, 3.1)]
    [put(pick("bush_bougainvillea", "palm_cluster", "bush_hibiscus"), x + s * 1.5, y, rng.uniform(0, 360), s=rng.uniform(.8, 1.0), solid=False) for y in np.arange(-125.5, -101, 2.6)]
for i, y in enumerate(np.arange(y0 + 14, y1 - 10, 11.0)): put(first("festoon"), xm, float(y), 0, z=4.6, check=False); LIGHTS.append(dict(p=[*[round(c, 2) for c in warp(xm, float(y))], 4.3], yaw=0, pitch=-90, kind="Festoon", color="ffcf90", lumens=1900, radius=11, cone=180, length=0, flicker="None", glow=False, always_on=False))

# ================================================================ terraces of the hotels, cafe and bars
for blk in ("00", "01", "02"):
    for b in (b for b in W["buildings"] if b["block"] == blk and b["raw"][2] == -90 and b["raw"][1] < -140):
        f = foot(b); c = b["raw"][0]; yy = (I[blk][2] + f[2]) / 2 + .35; col = pick("umbrella_coral", "umbrella_teal", "umbrella_white"); d = [t for t in np.arange(f[0] + 1.6, f[1] - 1.2, 2.7) if abs(t - c) > 2.9] if b["mesh"] != "club_neon" else []      # the club has its queue there
        for i, t in enumerate(d): put(first("cafe_table", "patio_set"), float(t), yy, 90 + jig(15), what=("poi",)); i % 2 == 0 and put(col, float(t) + 1.3, yy + .2, rng.uniform(0, 360), what=("poi",))
        for e in (-2.35, 2.35): put(first("planter_agave", "planter_long"), c + e, f[2] - .7, 0, what=("door", "poi"))
        if b["mesh"] in ("club_neon", "theater_sol"): [put("bollard_lamp", c + e, f[2] - 2.6 - j * 1.3, 0, what=("poi",)) for e in (-2.0, 2.0) for j in range(1)]
        put("chalk_sign", c + 3.2, f[2] - 3.4, -90 + jig(20), clear=.9) if b["mesh"] in ("cafe_palmera", "bar_row", "deco_marlin") else None
for (x, y), yaw in (((-150, -139.8), 0), ((-86.8, -158), 90), ((74.2, -133), 90)): put("vending_soda", x, y, yaw)
put(first("flamingo", "planter_big"), -108.5, -152.5, -90); put(first("atm"), 20.5, -72.8, 90) if False else None

# ================================================================ car parks: a concrete stop at the head of every bay
for i, b in enumerate(bays):
    if b["kind"] == "lot" and i not in blocked_bays: l = next((l for l in lots if l["rect"][0] < b["raw"][0] < l["rect"][1] and l["rect"][2] < b["raw"][1] < l["rect"][3]), None); s = -1 if l and b["raw"][1] < (l["rect"][2] + l["rect"][3]) / 2 else 1; put("wheel_stop", b["raw"][0], b["raw"][1] + s * 2.05, 90 * s, check=False, solid=False)
for l in lots:                                                    # vending machines and pay stations at the edge
    x0, x1, y0, y1 = l["rect"]; put(first("parking_meter"), x0 + 1.0, y0 - .55, 90, what=("prop",)); put(first("parking_meter"), x1 - 1.0, y1 + .55, -90, what=("prop",))

# ================================================================ backyards: bins, pallets, parcels, machines behind the shops
def yard(x, y, yaw, big=True):
    """A corner with dumpster and waste, its back at the wall: yaw looks away from the wall."""
    if big: put("dumpster", x, y, yaw)
    for f, r, n, a in ((.1, 1.9, "parcel", 20), (.2, -2.0, "bin_wheelie_green", 0), (.2, -2.75, "bin_wheelie_blue", 0), (.1, 2.9, "oil_drum", 0), (-.1, 3.8, "pallets", 5)): put(first(n) if n != "pallets" else (n if n in INFO else None), *rot((x, y), yaw, f, r), yaw + jig(a + 3))
for b in W["buildings"]:
    if b["block"][0] in "012" and b["mesh"].startswith(("shop", "apt_c", "club", "theater", "diner", "market", "warehouse", "clinic", "dealer")):
        x, y, yw = b["raw"]; w, d, _ = b["dims"]; bx, by = rot((x, y), yw, -d / 2 - 3.0, rng.uniform(-.25, .25) * w); yard(bx, by, yw + 180 * (rng.random() < .5), True)

# ================================================================ plazas downtown and at the town hall
fx, fy = FOUNTAIN; put(first("fountain"), fx, fy, 0, s=1.45); [put(first("bench_deco", "bench_wood"), fx + 6.4 * math.cos(a), fy + 6.4 * math.sin(a), math.degrees(a) + 180) for a in np.arange(math.pi / 8, 6.2, math.pi / 4)]; [put("lamp_park", fx + 8.2 * math.cos(a), fy + 8.2 * math.sin(a), 0) for a in np.arange(0, 6.2, math.pi / 2)]
for x, y in ((49.0, -36.5), (59, -36.5), (71, 21), (50, 21), (97, -34.5), (108.4, -34.5), (22, 32), (22, 10)): put(first("bench_deco", "bench_wood"), x, y, rng.choice((0, 90, 180, 270)))
for x, y in ((20, -22), (46, -22), (76, -8), (76, 8), (102, 12), (30, 34), (47.3, -43.5), (60.2, -43.5), (47.3, -30), (60.2, -30), (51.5, 6), (60.5, 26), (110, -20), (18, -8)): put("lamp_park", x, y, 0)
put(first("statue_marlin"), 33, -5, 90 if first("statue_marlin").startswith("s_") else 0, s=1.25); put(first("hotdog_cart"), 46, -30.5, 0); put("news_stand", 88, -46.5, 90); put("poster_column", 72, 36.2, 0); put("poster_column", 22, -36.5, 0); [put("bike_rack", x, y, 90) for x, y in ((60.6, 33.5), (58, -49.0))]
for x, y in ((12.5, -3), (12.5, 4), (105, 30)): put("poster_column" if x > 100 else first("planter_big", "planter_long"), x, y, 0)
for x, y, a in ((-34.5, 70, 0), (-34.5, 134, 180), (-102, 68, 0), (-102, 134, 180), (-49, 92, 90), (-49, 116, -90), (-38.3, 149, 0), (-27.5, 149, 180), (-49.6, 149, 180)): put(first("bench_deco", "bench_wood"), x, y, a)
for x in np.arange(-88, -48, 5.0): put("bollard", float(x), 60.95, 0)
for x, y in ((-90.5, 64), (-46.8, 64), (-34.5, 80), (-34.5, 126), (-100, 80), (-100, 126)): put("lamp_park", x, y, 0)
put("bike_rack", -46.3, 88, 0); put("poster_column", -110.5, 82, 0)

# ================================================================ Solana Park
mx, my = HUB
for i in range(4):                                               # four flower beds of the round square
    for j in range(8): a = math.pi / 2 * i + .32 + j * .132; [put(pick("flowers_pink", "flowers_pink", "flowers_lantana") if i % 2 else pick("flowers_yellow", "flowers_lantana"), mx + r * math.cos(a), my + r * math.sin(a), rng.uniform(0, 360), s=1.1) for r in (5.3, 6.2, 7.1, 8.0, 8.8)]
    a = math.pi / 4 + math.pi / 2 * i; put("palm_royal_m", mx + 7.0 * math.cos(a), my + 7.0 * math.sin(a), rng.uniform(0, 360), what=("walk", "poi"))
put("bandstand", 218, -10, 180); put("playground", 188, 27, 90); put("playground", 196, -42, 0) if False else None
for x, y in ((205, 22), (209, 28), (214, 20), (172, 24), (176, 31), (222, 26)): put("picnic_table", x, y, rng.uniform(0, 180))
for x, y in ((204.5, 25), (178, 27)): put("bbq", x, y, 0)
for i in range(26):                                              # pond edge
    a = 2 * math.pi * i / 26; r = (1 + .10 * math.sin(2 * a + .6) + .07 * math.sin(3 * a + 2)); x, y = POND[0] + 9.0 * r * math.sin(a) * 1.05, POND[1] + 17.0 * r * math.cos(a) * 1.03; q = rng.random(); put("rock_2" if q < .28 else "rock_1" if q < .62 else "grass_muhly" if q < .8 else "palm_cluster_s", x, y, rng.uniform(0, 360), s=rng.uniform(.6, .95), solid=q < .28, check=q < .28, what=("walk",))
for t in ((POND[0] + 11.5, POND[1] - 3, -90 + 180), (POND[0] + 11.3, POND[1] + 5, 180), (POND[0] - 11.5, POND[1], 0)): put("bench_wood", *t)
PT = [(134, -47), (134, -28), (133, 4), (134, 28), (142, 34), (160, 36), (172, 12), (236, -46), (236, -20), (236, 8), (235, 33), (222, 36), (202, 36), (214, -46), (196, -49), (178, -49), (160, -49), (204, 6), (165, -46), (228, 4), (176, 38), (150, 26), (204, -30), (226, -34), (186, -34), (168, 0)]
for i, (x, y) in enumerate(PT): put(("tree_ficus", "tree_poinciana", "tree_ficus_s", "palm_royal_l", "tree_ficus", "tree_poinciana", "palm_coco_c")[i % 7] if i % 7 else "tree_ficus", x + jig(1), y + jig(1), rng.uniform(0, 360), s=rng.uniform(.9, 1.08), r=.9)
for i in range(34): x, y = rng.uniform(131, 239), rng.uniform(-50.5, 37.5); (min(x - 129, 241 - x, y + 52.5, 39.4 - y) < 7) and put(pick("bush_hibiscus", "bush_bougainvillea", "palm_cluster", "grass_muhly", "agave", "flowers_pink"), x, y, rng.uniform(0, 360), s=rng.uniform(.8, 1.05), solid=None if False else False, z=None) if not blocked(np.array([(x, y)]), (), 2.6) else None
for (a, b) in park_edges:                                        # benches and bins along the paths
    L = math.dist(a, b)
    if L < 14: continue
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); ang = math.degrees(math.atan2(u[1], u[0]))
    for t in np.arange(8, L - 5, 14.0): s = 1 if int(t / 14) % 2 else -1; q = (a[0] + u[0] * t - s * u[1] * 2.35, a[1] + u[1] * t + s * u[0] * 2.35); put("bench_wood", *q, ang - 90 * s) and put("trash_bin", q[0] + u[0] * 1.6, q[1] + u[1] * 1.6, 0)
for x, y in ((141, -40), (168, -26), (201, -23), (226, -40), (141, 27), (168, 13), (202, 10), (227, 27)): put("lamp_park", x, y, 0, clear=1.2)
x0, x1, y0, y1 = I["13"]; gate = lambda c: ((c - 3.0, c + 3.0),)
for a, b in (((x0 + 4, y0 + .3), (x1 - 4, y0 + .3)), ((x0 + 4, y1 - .3), (x1 - 4, y1 - .3)), ((x0 + .3, y0 + 4), (x0 + .3, y1 - 4)), ((x1 - .3, y0 + 4), (x1 - .3, y1 - 4))): L = math.dist(a, b); run("fence_iron", a, b, 2.5, gaps=((L / 2 - 2.5, L / 2 + 2.5),))

# ================================================================ condos: pool deck
P_ = pool_rect(next(p for p in pools if p["name"] == "condo")); [put("pool_chair", P_[0] + 1.2 + i * 1.7, P_[2] - 1.6, 90 * 1, clear=.5) for i in range(6)]; [put(pick("umbrella_white", "umbrella_teal"), P_[0] + 2.0 + i * 3.4, P_[2] - 1.7, 0) for i in range(3)]; [put("pool_chair", P_[0] + 1.2 + i * 1.7, P_[3] + 1.7, -90, clear=.5) for i in range(6)]; put("pool_ladder", P_[1] - .33, -145, 180, check=False); put("pool_ladder", P_[0] + .33, -146, 0, check=False)
for x, y in ((191.5, -154), (191.5, -137), (175, -154.8), (175, -136.5)): put(pick("palm_royal_s", "palm_cluster"), x, y, rng.uniform(0, 360), solid=False)
for a, b in (((174.0, -157.2), (193.0, -157.2)), ((173.4, -134.2), (193.2, -134.2))): run("fence_iron", a, b, 2.5, gaps=((8, 10.5),))

# ================================================================ industry, car dealer, petrol station
for x, y, yaw in ((-196, 125.5, 0),): pass
run("fence_chain", (-149.3, 100.6), (-149.3, 131.0), 2.5); run("fence_chain", (-233.0, 60.8), (-233.0, 98.8), 2.5); run("fence_chain", (-233.0, 129.4), (-233.0, 155.6), 2.5); run("fence_chain", (-138.0, 88.6), (-138.0, 131.2), 2.5)
for n, x, y, a in (("tyre_stack", -229.2, 82, 0), ("tyre_stack", -228.0, 83.1, 40), ("tyre_stack", -229.6, 84.2, 80), ("oil_drum", -226.4, 82.2, 0), ("oil_drum", -225.7, 82.4, 0), ("oil_drum", -226.1, 83.0, 0), ("barrier", -200, 80, 0), ("barrier", -200, 82.2, 0), ("cone", -204, 84, 0), ("cone", -205.6, 85.5, 0), ("cone", -203, 88, 0), ("dumpster", -212, 82.6, 90), ("vending_snack", -201.6, 64.4, 180), ("vending_soda", -201.6, 65.6, 180), ("atm", -149.8, 66, 0), ("billboard_motors", -240.0 + 3.5, 74, -75), ("billboard_fuel", -145.8, 118, 178), ("billboard_club", -145, 152, 178), ("billboard_coco", 236, 70, -60)): put(first(n), x, y, a)
for i in range(9): put(first("barrier", "cone"), -190.5 + i * 0, 134.5 + i * 2.1, 90) if False else None
for x in np.arange(168, 203, 4.2): put("bollard_lamp", float(x), 61.2, 0)
for i, x in enumerate((130.8, 239.4)): put("billboard_fuel" if i else "billboard_coco", x, 124 + 20 * i, 180 * (i == 0) + 0, check=True) if False else None

# ================================================================ marina
if os.path.exists(G + "berths.json"):
    R_ = random.Random(77)
    for i, (x, y, yaw, L) in enumerate(json.load(open(G + "berths.json"))):
        if R_.random() < .16: continue
        n = first(R_.choice(["boat_sail", "boat_sail", "boat_cruiser", "boat_speed", "boat_console_b", "boat_sail_b", "boat_speed", "boat_sail"]) if L > 10 else R_.choice(["boat_speed", "boat_speed", "boat_console_a", "boat_console_b", "boat_console_c", "boat_sail", "boat_sail_b"]), "boat_sail_a"); put(n, x, y, yaw + (180 if R_.random() < .4 else 0) + R_.uniform(-1.5, 1.5), z=SEA + .02, s=R_.uniform(.9, .98), solid=True, check=False, world=True)
for x, y in ((-192, WALL + 43.4), (-118, WALL + 43.4), (84, WALL + 43.4), (152, WALL + 43.4)): a, b = warp(x, y); put(first("boat_yacht", "boat_cruiser"), a, b, turn(x, y, 180 * (int(x) % 4 == 0)), z=SEA + .02, solid=True, check=False, world=True)      # big yachts at the heads of the docks
for x, y, a in ((57.4, 285, 80), (57.6, 289, 95), (-88.4, 287, 100)): a_, b_ = warp(x, y); put(first("boat_row", "boat_console_a"), a_, b_, a, z=SEA + .02, solid=True, check=False, world=True)
for x, y in ((-250, 340), (-60, 372), (40, 345), (260, 350), (330, 300), (-150, -395), (150, -400), (300, -360)): a, b = warp(x, y); put("buoy", a, b, x, z=SEA, solid=False, check=False, world=True)
for x in (-176, -76, 47, 146): put("beach_shower", x + 5.2, PROM0 - 2.6, 0)
for d in ("docks", "pier"):
    for p in INFO.get(d, {}).get("props", []): a, b = warp(p["p"][0], -p["p"][1]); put(p["mesh"], a, b, turn(p["p"][0], -p["p"][1], -p["yaw"]), z=p["p"][2], check=False, world=True)
    for l in INFO.get(d, {}).get("lights", []): a, b = warp(l["p"][0], -l["p"][1]); lamp(dict(l, p=(0, 0, 0)), a, b, l["p"][2], 0)
for i, x in enumerate(np.arange(-250, 252, 9.2)):                 # low lights and planters along the boards
    put("bollard_lamp", float(x), 268.0, 0, clear=.9); i % 3 == 1 and put(pick("planter_long", first("planter_agave"), first("planter_big")), float(x) + 4.4, 273.95, 90, clear=.9)
for x, L_ in ((-226, 0), (-158, 1), (-20, 2), (118, 0), (186, 1), (220, 2)):      # working corners at the heads of the docks
    for n, dx, y, a in ((("crab_traps", 2.6, 277.5, 12), ("crab_traps", 3.9, 277.3, 80), ("cooler", 1.9, 276.2, 40)), (("kayak", 4.6, 276.4, 4), ("kayak", 4.7, 277.4, -3), ("surfboards", -4.4, 277.2, -90)), (("boat_engine", 2.8, 277.2, 90), ("oil_drum", 3.7, 277.6, 0), ("pallets", 5.4, 276.8, 8), ("parcel", 5.3, 276.8, 30)))[L_]: put(first(n), x + dx, y, a, z=(.58 if n == "parcel" else None), what=("prop",) if n == "parcel" else ())
for i, x in enumerate(np.arange(-236, 244, 24.0)): put("bench_wood", float(x) + 9, 276.9, 90, clear=.9) if not any(a - 1 < x + 9 < b + 1 for a, b, _, _ in PLATFORMS) else None; put(pick("planter_long", first("planter_agave", "planter_long")), float(x) + 3.5, 274.9, 0)
for n, x, y, a in (("crab_traps", -90.5, 276.8, 20), ("crab_traps", -91.8, 275.6, 70), ("crab_traps", -50, 277, 10), ("kayak", -88, 275.4, 92), ("kayak", -88.9, 275.4, 88), ("surfboards", 57.4, 276.6, 180), ("boat_engine", -51, 284, 180), ("vending_soda", 27.4, 281, -90), ("patio_set", 51.0, 283.5, 0), ("patio_set", 51.0, 287.5, 30), ("umbrella_teal", 52.4, 285.4, 0), ("oil_drum", -83.5, 281, 0), ("oil_drum", -83.5, 281.8, 0), ("planter_big", 30, 280.6, 0), ("cooler", -57, 281, 30), ("dumpster", -48.5, 275.8, -90), ("bike_rack", 60, 275.2, 90), ("poster_column", -20, 267.4, 0), ("poster_column", 120, 267.4, 0)): put(first(n), x, y, a, what=("house",) if n in ("oil_drum",) else ())
for i in range(18): x = rng.uniform(-60, 60) + pick(-150, 150); put("crab_traps", x, 277.6, rng.uniform(0, 360)) if i < 5 else None

# ================================================================ power lines in Palmetto and Flamboyan: poles on the edge of the pavement, wires that hang
def wires(a, b, za, zb, sag, n="wire_unit"):
    A, B_w = warp(*a), warp(*b); L = math.dist(A, B_w); put(n, A[0], A[1], math.degrees(math.atan2(B_w[1] - A[1], B_w[0] - A[0])), z=za, sx=L, s=1.0, sz=sag, pitch=math.degrees(math.atan2(zb - za, L)), check=False, world=True) if False else PROPS.setdefault(n, dict(at=[], solid=False))["at"].append([round(A[0], 3), round(A[1], 3), round(za, 3), round(math.degrees(math.atan2(zb - za, L)), 3), round(math.degrees(math.atan2(B_w[1] - A[1], B_w[0] - A[0])), 3), 0, round(L, 3), 1.0, round(sag, 3)])
for rid, side in (("palmetto", 1), ("flamboyan", -1)):
    ks = sorted((k for k in links if k["id"] == rid), key=lambda k: k["lo"]); A_ = AV[3 if rid == "palmetto" else 2]; y = A_["y"] + side * (A_["hw"] + .42); xs = []
    for k in ks:
        n = max(2, round((k["e1"] - k["e0"] - 12) / 30)); 
        for i in range(n + 1):
            t = k["e0"] + 6 + (k["e1"] - k["e0"] - 12) * i / n; pole = "power_pole_trafo" if len(xs) % 4 == 2 else "power_pole"
            for d in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7):           # only where the pole really stands do wires meet
                if kerb_free(k, side, t + d, .5) and not any(abs(t + d - tr["raw"][0]) < 1.5 and abs(y - tr["raw"][1]) < 2 for tr in street_trees) and put(pole, t + d, y, 0, what=("walk",), z=float(ground_z(t + d, y)[0])): xs.append(t + d); break
    W4 = INFO.get("power_pole", {}).get("points", {})
    for i, x in enumerate(xs):
        if i:
            for w_, p in W4.items(): wires((xs[i - 1] , y - p[1]), (x, y - p[1]), p[2] + .15, p[2] + .15, .022 * (x - xs[i - 1]) + .12)
        for b in W["buildings"]:                                  # a line to the nearest houses
            if b["mesh"].startswith(("house", "shop", "garage", "ware")) and abs(b["raw"][0] - x) < 17 and abs(b["raw"][1] - y) < 26: f = foot(b); hx = min(max(x, f[0] + 1), f[1] - 1); hy = f[2] if f[2] > y else f[3]; wires((x, y), (hx, hy + (.5 if f[2] > y else -.5)), 8.2, min(b["dims"][2], 5.2) - .3, .5)

# ================================================================ wear and dirt as decals: (material, x, y, z, pitch, yaw, width, height, depth), world metres
DR = random.Random(404)
def decal(n, x, y, yaw, w, h, z=None, k=1.0, pitch=-90, depth=.35): z = float(ground_z(x, y)[0]) if z is None else z; a, b = warp(x, y); DECALS.append([n, round(a, 3), round(b, 3), round(z, 3), pitch, round(turn(x, y, yaw), 1), round(w * k, 2), round(h * k, 2), depth])
for i, b in enumerate(bays):                                      # oil under parked cars, tar on the old car parks
    if b["kind"] == "lot" and DR.random() < .16 or b["kind"] == "driveway" and DR.random() < .8 or b["kind"] == "street" and DR.random() < .08: decal("Oil", b["raw"][0] + DR.uniform(-.4, .4), b["raw"][1] + DR.uniform(-.4, .4), DR.uniform(0, 360), 1.6, 1.6, k=DR.uniform(.45, .95))
for l in lots:
    x0, x1, y0, y1 = l["rect"]
    for _ in range(int((x1 - x0) * (y1 - y0) / 230)): decal(DR.choice(("TarLines", "TarLines", "Cracks")), DR.uniform(x0 + 3, x1 - 3), DR.uniform(y0 + 3, y1 - 3), DR.choice((0, 90, 180, 270)), 5, 5, k=DR.uniform(.7, 1))
for k in links:
    old = dict(sunset=.12, solstice=.25, coralline=.6, flamboyan=.7).get(k["id"], .9); t = k["e0"] + 6
    while t < k["e1"] - 6:
        if DR.random() < old: n, w, h = DR.choice((("TarLines", 6, 6), ("Cracks", 3, 3), ("TarLines", 6, 6))); o = DR.uniform(k["med"] / 2 + 2.4, k["hw"] - 2.2) * DR.choice((1, -1)); decal(n, *at(k, t, o), DR.choice((0, 90, 180, 270)), w, h, k=DR.uniform(.7, 1.0))
        t += DR.uniform(11, 24)
    for s in (1, -1):                                             # pavements: cracks, gum, leaves
        t = k["e0"] + 8
        while t < k["e1"] - 8: n, w, h = DR.choice((("Cracks", 3, 3), ("Gum", 3, 3), ("LeavesFew", 3, 3), ("Gum", 3, 3))); decal(n, *at(k, t, s * (k["hw"] + k["walk"] * .5)), DR.uniform(0, 360), w, h, k=DR.uniform(.7, 1.0)) if k["id"] != "sunset" or s > 0 else None; t += DR.uniform(14, 30)
for q, u in marks.STOPS:
    if DR.random() < .42: decal("Skid", q[0] - u[0] * DR.uniform(3, 8), q[1] - u[1] * DR.uniform(3, 8), math.degrees(math.atan2(u[1], u[0])) + DR.uniform(-3, 3), 1.6, 9, k=DR.uniform(.7, 1.0))
for t in street_trees:
    if t["kind"] in ("shade", "flower") and DR.random() < .6 and t["road"] != "median": decal(DR.choice(("Leaves", "LeavesFew")), t["raw"][0] + DR.uniform(-1.5, 1.5), t["raw"][1] + DR.uniform(-.8, .8), DR.uniform(0, 360), 3, 3, k=DR.uniform(.8, 1.2))
for x in STEPS_X:                                                 # sand that feet and wind bring onto the promenade
    for _ in range(3): decal("Sand", x + DR.uniform(-1.6, 1.6), PROM0 + DR.uniform(1.2, 4.6), DR.uniform(60, 120), 4, 2, k=DR.uniform(.8, 1.4))
for x in np.arange(-250, 250, 9.5): decal("Sand", float(x) + DR.uniform(-2, 2), PROM0 + DR.uniform(1.0, 1.9), DR.uniform(-12, 12), 2, 4, k=DR.uniform(.8, 1.4))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dress_ads.py"), encoding="utf-8").read())                 # boards, posters, the mural, graffiti, dirt on walls

# ================================================================ trees on the islands and on the mainland shore: the real ones, far away they cost almost nothing
R_ = random.Random(55)
for cx, cy, rx, ry, h, yaw, n in ISLES:
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); big = rx > 100
    for i in range(n):
        a = R_.random() * 2 * math.pi if rx < 1000 else math.pi + R_.random() * math.pi; r = (R_.uniform(.80, .90) if R_.random() < .8 else R_.uniform(.45, .8)) if big else math.sqrt(R_.random()) * .86; x, y = isle_r(cx, cy, rx, ry, a); x, y = x * r, y * r * (1 if rx < 1000 else .97)
        t = R_.random(); m = ("tree_ficus" if t < .52 else "tree_poinciana" if t < .60 else "palm_coco_c" if t < .82 else "palm_royal_l") if big else ("tree_ficus" if t < .40 else "bush_seagrape" if t < .62 else "palm_coco_a" if t < .82 else "palm_coco_b" if t < .92 else "palm_fan_l"); k = R_.uniform(1.0, 1.6) * (1.9 if rx > 1000 else 1.15 if big else .9); put(m, cx + x * c - y * s, cy + x * s + y * c, R_.uniform(0, 360), z=h * .75, s=k, check=False, world=True)

# ================================================================ lawns: grass blades where people walk close; litter and fallen leaves
def lawns(n):
    """Random points on the lawn parts of the town floor."""
    d = np.load(G + "debug.npz", allow_pickle=True); R, T, m, N = d["R"], d["T"], d["m"], list(d["names"]); T = T[m == N.index("Lawn")]; a, b, c = R[T[:, 0]], R[T[:, 1]], R[T[:, 2]]; A = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2; g = np.random.default_rng(5); i = g.choice(len(T), n, p=A / A.sum()); u, v = g.random(n), g.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; return a[i] + (b[i] - a[i]) * u[:, None] + (c[i] - a[i]) * v[:, None], A.sum()
if os.path.exists(G + "debug.npz") and "grass_lawn_a" in INFO:
    pts, area_ = lawns(int(os.environ.get("GRASS", 90000))); Z = height(pts[:, 0], pts[:, 1]); wx, wy = pts[:, 0] + 7 * np.sin(np.pi * (pts[:, 1] + 180) / 442), pts[:, 1] - 17 * np.cos(np.pi * pts[:, 0] / 540) * (1 - .65 * np.clip((pts[:, 1] + 270) / 560, 0, 1)); inside_ = ((pts[:, 0][:, None] > FEET[None, :, 0] - .2) & (pts[:, 0][:, None] < FEET[None, :, 1] + .2) & (pts[:, 1][:, None] > FEET[None, :, 2] - .2) & (pts[:, 1][:, None] < FEET[None, :, 3] + .2)).any(1); print(f"lawn {area_:.0f} m2")
    for x, y, z, q in zip(wx, wy, Z, inside_):
        if q: continue
        r = rng.random(); n = "grass_lawn_a" if r < .80 else "grass_lawn_b" if r < .93 else "grass_lawn_c"; PROPS.setdefault(n, dict(at=[], solid=False))["at"].append([round(float(x), 2), round(float(y), 2), round(float(z) - .005, 3), 0, round(rng.uniform(0, 360)), 0, *([round(rng.uniform(.95, 1.45), 2)] * 3)])
    for m in medians:                                             # the strips between the palms are what a driver sees most: grass without gaps
        x0, x1, y0, y1 = m["rect"]; n = int((x1 - x0) * (y1 - y0) * (7.5 if m["id"] == "sunset" else 4))
        for _ in range(n):
            x, y = rng.uniform(x0 + .1, x1 - .1), rng.uniform(y0 + .1, y1 - .1); a, b = warp(x, y); PROPS["grass_lawn_a" if rng.random() < .75 else "grass_lawn_b"]["at"].append([round(a, 2), round(b, 2), round(height1(x, y) - .005, 3), 0, round(rng.uniform(0, 360)), 0, *([round(rng.uniform(.9, 1.35), 2)] * 3)])
if "litter_a" in INFO:
    for t in street_trees + [dict(kind=k, raw=(x, y), road="free") for k, x, y in trees_free]:
        if t["kind"] in ("shade", "flower", "royal", "coconut"): n = {"shade": "leaves_ficus", "flower": "leaves_petals"}.get(t["kind"], "leaves_palm"); [put(n, t["raw"][0] + jig(2.6), t["raw"][1] + jig(1.6), rng.uniform(0, 360), check=False) for _ in range(3 if t["kind"] == "flower" else 2) if rng.random() < .8] if t["road"] != "median" else None
    for k in links:
        for s in (1, -1):
            for t in np.arange(k["e0"] + 3, k["e1"] - 3, 5.5): r = rng.random(); o = k["hw"] - .22 if r < .6 else k["hw"] + rng.uniform(.3, k["walk"]); r < .62 or rng.random() < .3 and put(pick("litter_a", "litter_b", "litter_c"), *at(k, float(t) + jig(2), s * o), rng.uniform(0, 360), check=False); r < .42 and put("leaves_gutter", *at(k, float(t) + jig(2), s * (k["hw"] - .2)), 0 if k["av"] else 90, check=False)
    for b in W["buildings"]:
        if b["block"][0] in "012": x, y, yw = b["raw"]; [put(pick("litter_a", "litter_b", "litter_c"), *rot((x, y), yw, -b["dims"][1] / 2 - rng.uniform(.4, 3), jig(b["dims"][0] / 2)), rng.uniform(0, 360), check=False) for _ in range(3)]
for i, b in enumerate(W["buildings"]):                            # props and lights that the building teams placed
    j = INFO.get(b["mesh"], {}); a, y, z = b["p"]; c, s = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
    m = -1 if b["mirror"] else 1
    for l in j.get("lights", []): lamp(l, a, y, z, b["yaw"], mirror=b["mirror"], gain=GAIN.get(b["mesh"], 1.5) if l.get("night", True) and l["kind"] != "rect" or b["mesh"] in ("diner_pelican", "garage_lola", "police_hq") and l.get("night", True) else 1.0)
    for p in j.get("props", []):
        lx, ly = p["p"][0], -p["p"][1] * m; wx, wy = a + lx * c - ly * s, y + lx * s + ly * c; q = INFO.get(p["mesh"], {}).get("size", [.4, .4]); h = min(1.2, max(q[0], q[1]) / 2)
        if p["p"][2] < .6 and not p["mesh"].startswith(SOFT) and blocked(np.array([unwarp(wx + u, wy + v) for u in (-h, 0, h) for v in (-h, 0, h)]), ("door", "poi", "house", "low"), .6): SKIP[(p["mesh"], "building prop in the way")] += 1; continue
        put(p["mesh"], wx, wy, b["yaw"] - p["yaw"] * m, z=z + p["p"][2], s=p.get("scale", 1), check=False, world=True, solid=None)
