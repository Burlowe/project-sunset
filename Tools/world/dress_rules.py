# Part of dress.py: the rules, street by street. Uses put(), LIGHTS, rng and everything of plan.py. raw metres; yaw 0 = north, 90 = east.
COCO, ROYAL = ("palm_coco_a", "palm_coco_c", "palm_coco_a", "palm_coco_b"), ("palm_royal_l", "palm_royal_m", "palm_royal_l")
flower = lambda: pick("flowers_pink", "flowers_yellow", "flowers_lantana", "flowers_pink")
TREES = dict(royal=lambda: pick(*ROYAL), coconut=lambda: pick(*COCO), shade=lambda: "tree_ficus_s", flower=lambda: "tree_poinciana", sabal=lambda: "palm_fan_l", palm=lambda: pick("palm_coco_c", "palm_royal_m", "palm_royal_l"))
FREE_TREE = ("walk", "poi")

# ================================================================ street lamps exactly where the plan has them; the light itself belongs to the lamp system of the game
for l in lamps:
    n = "lamp_road" if l["kind"] == "road" else "lamp_park"; a, b = l["p"][0], l["p"][1]; k = len(LIGHTS); z = float(ground_z(*l["raw"])[0]); put(n, a, b, l["yaw"], z=z, check=False, world=True); del LIGHTS[k:]
    GRID.setdefault((int(l["raw"][0] // 6), int(l["raw"][1] // 6)), []).append((*l["raw"], .22, .22, 1, 0, n))
    if n == "lamp_road" and l["district"] in ("deco", "neon", "downtown", "beach"): put("lamp_banner", a, b, l["yaw"], z=z + 3.8, check=False, world=True)
for h in heads: GRID.setdefault((int(h["raw"][0] // 6), int(h["raw"][1] // 6)), []).append((*h["raw"], .3, .3, 1, 0, "signal"))

# ================================================================ trees of the streets, medians and gardens
for t in street_trees:
    x, y = t["raw"]; k = t["kind"]; n = TREES[k](); med = t["road"] == "median"; yaw = rng.uniform(0, 360)
    if k == "coconut" and t["road"] == "promenade": n = pick("palm_coco_a", "palm_coco_c", "palm_coco_a"); yaw = -90 + jig(70) if rng.random() < .75 else 90 + jig(40)
    if t["road"] == "marlin": n = pick("palm_royal_m", "palm_royal_s", "palm_royal_m")
    if t["road"] == "sunset": n = pick("palm_royal_m", "palm_royal_l")
    if t["road"] == "marina": n = pick("palm_royal_m", "palm_fan_l", "palm_coco_c")
    put(n, x, y, yaw, s=rng.uniform(.92, 1.10), check=not med, r=.17, what=("walk",), z=float(ground_z(x, y)[0]) - .03)
for kind, x, y in trees_free: put(TREES[kind](), x, y, rng.uniform(0, 360), s=rng.uniform(.9, 1.12), what=("walk",), z=float(ground_z(x, y)[0]) - .02)
for m in medians:                                                # low planting between the palms: a different one on every block
    a, b = (m["rect"][0], m["rect"][1]) if m["av"] else (m["rect"][2], m["rect"][3]); c = (m["rect"][2] + m["rect"][3]) / 2 if m["av"] else (m["rect"][0] + m["rect"][1]) / 2; n = round((b - a - 7) / 8.6); style = medians.index(m) % 4
    for i in range(n): 
        t0 = a + 3.5 + (b - a - 7) * (i + .5) / n
        for j in range(5):
            t = t0 + (j - 2) * 1.05 + jig(.1); o = c + jig(.25); q = [("agave", .8), (flower(), 1.15), ("grass_muhly", .72), ("bush_hibiscus", .55)][(style + (i % 2)) % 4] if j % 2 == 0 else (flower(), 1.1); put(q[0], *((t, o) if m["av"] else (o, t)), rng.uniform(0, 360), s=q[1] * rng.uniform(.9, 1.1))
            for s in (-1, 1): put(flower(), *((t + .5, c + s * .95) if m["av"] else (c + s * .85, t + .5)), rng.uniform(0, 360), s=rng.uniform(.85, 1.15)) if (style + i) % 3 != 2 else None

# ================================================================ planting beds by kind
def hedge(x0, x1, y0, y1):
    al = (x1 - x0) >= (y1 - y0); L = max(x1 - x0, y1 - y0); w = min(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; n = max(1, round((L - 1.2) / 2.0)); s = (L - .5) / (2 * n + 2); dp = min(1.15, max(.8, (w - .15) / .95)); a0 = -(L - .5) / 2
    if n == 1 and L < 3: put("hedge_end", cx, cy, 0 if not al else 90, s=dp, sx=1.0, check=False); return
    for i in range(n): t = a0 + s + s * (2 * i + 1); put("hedge_straight", *((cx + t, cy) if al else (cx, cy + t)), 90 if al else 0, s=dp, sx=s, sz=1.0, check=False)
    # closed ends: the piece closes at its blender +Y, that is Unreal -Y
    for e in (-1, 1): t = e * ((L - .5) / 2 - s / 2); put("hedge_end", *((cx + t, cy) if al else (cx, cy + t)), (90 if e > 0 else -90) if al else (180 if e > 0 else 0), s=dp, sx=s, sz=1.0, check=False)


def scatter(x0, x1, y0, y1, d, f, m=.3):
    """Loose rows: calls f(x, y) about every d metres."""
    nx, ny = max(1, round((x1 - x0 - 2 * m) / d) + 1), max(1, round((y1 - y0 - 2 * m) / d) + 1)
    for i in range(nx):
        for j in range(ny): f((x0 + x1) / 2 if nx == 1 else x0 + m + (x1 - x0 - 2 * m) * i / (nx - 1) + jig(d * .18), (y0 + y1) / 2 if ny == 1 else y0 + m + (y1 - y0 - 2 * m) * j / (ny - 1) + jig(d * .18))


for kind, (x0, x1, y0, y1) in beds:
    w, L = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0); al = (x1 - x0) >= (y1 - y0); c = ((x0 + x1) / 2, (y0 + y1) / 2); line = lambda t, o=0: (c[0] + t, c[1] + o) if al else (c[0] + o, c[1] + t); fl = flower(); tall = ("walk", "door", "poi")
    if kind == "hedge" and L > 2.2: hedge(x0, x1, y0, y1); continue
    if kind in ("flowers", "hedge"):
        n2 = flower(); scatter(x0, x1, y0, y1, .62, lambda x, y: put(fl if rng.random() < .8 else n2, x, y, rng.uniform(0, 360), s=rng.uniform(.85, 1.15)))
        if w > 1.0 and L > 3: [put(pick("agave", "palm_cluster_s", "bush_hibiscus"), *line(t), rng.uniform(0, 360), s=min(1, w / 2.0) * rng.uniform(.75, .95)) for t in np.arange(-L / 2 + 1.3, L / 2 - 1, 3.4)]
        if w > 4: put("palm_royal_s", *c, rng.uniform(0, 360), what=tall)
    elif kind == "tropic":
        for t in np.arange(-L / 2 + .9, L / 2 - .6, 1.7 if w < 2 else 2.0):
            n = pick("palm_cluster_s", "bush_hibiscus", "palm_cluster_s", "agave", "palm_cluster" if w > 1.4 else "grass_muhly"); put(n, *line(t, jig(max(0, w / 2 - .8))), rng.uniform(0, 360), s=rng.uniform(.75, 1.0) * min(1, w / 1.5), solid=False)
        scatter(x0, x1, y0, y1, .85, lambda x, y: rng.random() < .55 and put(flower(), x, y, rng.uniform(0, 360), s=rng.uniform(.8, 1.1))); [put(pick("palm_fan_l", "palm_coco_c", "palm_royal_s"), *line(t), rng.uniform(0, 360), s=rng.uniform(.9, 1.05), what=tall) for t in np.arange(-L / 2 + 2.5, L / 2 - 2, 7.5)]
    elif kind == "palms":
        for t in np.arange(-L / 2 + 2, L / 2 - 1, 5.2): put(pick("palm_royal_m", "palm_coco_c", "palm_coco_a", "palm_royal_l"), *line(t + jig(.6), jig(max(0, w / 2 - 1.2))), rng.uniform(0, 360), s=rng.uniform(.9, 1.1), what=tall)
        scatter(x0, x1, y0, y1, 1.0, lambda x, y: put(fl if rng.random() < .55 else pick("grass_muhly", "agave", "flowers_pink", "palm_cluster_s"), x, y, rng.uniform(0, 360), s=rng.uniform(.6, .9)) if rng.random() < .8 else None)
    elif kind == "plaza":
        put("tree_ficus_s", *c, rng.uniform(0, 360), s=rng.uniform(.95, 1.1), what=tall) if w > 3 else None; scatter(x0, x1, y0, y1, .8, lambda x, y: math.hypot(x - c[0], y - c[1]) > .7 and put(fl if min(x - x0, x1 - x, y - y0, y1 - y) < 1.0 else pick("grass_muhly", "agave", "flowers_yellow"), x, y, rng.uniform(0, 360), s=rng.uniform(.65, .95)))
    elif kind == "weeds": scatter(x0, x1, y0, y1, 1.7, lambda x, y: rng.random() < .62 and put(pick("grass_beach", "grass_beach", "agave", "bush_seagrape", "flowers_yellow"), x, y, rng.uniform(0, 360), s=rng.uniform(.6, 1.0), solid=False))
for r, rad in lot_islands:                                       # islands of the car parks
    x0, x1, y0, y1 = r
    if x1 - x0 > 20:
        hedge(x0 + 1.2, x1 - 1.2, y0 + (y1 - y0) / 2 - .55, y0 + (y1 - y0) / 2 + .55); i = 0
        for t in np.arange(x0 + 4, x1 - 3, 9.0): put(pick("palm_royal_s", "palm_fan_l", "palm_royal_m"), float(t), (y0 + y1) / 2 + (-1) ** i * .95 * (1 if y1 - y0 > 2.6 else 0), rng.uniform(0, 360), check=False); i += 1
    else: put("bush_hibiscus", (x0 + x1) / 2, (y0 + y1) / 2 - 1.3, rng.uniform(0, 360), s=.6, check=False); put(flower(), (x0 + x1) / 2, (y0 + y1) / 2 + .6, 0, check=False); put(pick("palm_fan_s", "palm_cluster_s"), (x0 + x1) / 2, (y0 + y1) / 2, rng.uniform(0, 360), s=.9, check=False, solid=False)

# ================================================================ street furniture along the kerbs
def kerb_spots(k, side, step, off, start=9, m=.8):
    """Places on the pavement edge about every step metres, off metres behind the kerb, clear of lamps, crossings and drives."""
    t = k["e0"] + start + rng.uniform(0, step * .4)
    while t < k["e1"] - 8:
        q = next((t + d for d in (0, 1, -1, 2, -2, 3) if kerb_free(k, side, t + d, m)), None)
        if q: yield q, at(k, q, side * (k["hw"] + off))
        t += step * rng.uniform(.85, 1.2)


names = dict(sunset="sunset", coralline="coralline", flamboyan="flamboyan", palmetto="palmetto", bayline="bayline", lighthouse="lighthouse", luna="luna", solstice="solstice", marlin="marlin", northshore="northshore")
BUSY = ("sunset", "coralline", "solstice", "flamboyan")
for k in links:
    rid, wk = k["id"], k["walk"]; busy = rid in BUSY; edge = wk / 2 - .9; back = wk / 2 + .9     # what stands at the kerb must end before edge, what stands at the houses begins behind back
    for side in (1, -1):
        prom, mar = rid == "sunset" and side < 0, rid == "bayline" and side > 0; fr = face_road(k, side); al = 0 if k["av"] else 90; off = .42 if not prom else .45
        for t, (x, y) in kerb_spots(k, side, 62, off, 16): put("hydrant", x, y, fr, clear=.7)
        for t, (x, y) in kerb_spots(k, side, 34 if busy else 58, off + .05, 12): put("trash_bin", x, y, fr, clear=.60) if not mar else None
        if k["park"]:
            for t, (x, y) in kerb_spots(k, side, 38, off - .08, 19): put(first("parking_meter", "sign_parking"), x, y, fr, clear=.7)
            for t, (x, y) in kerb_spots(k, side, 75, off - .1, 30): put("sign_parking", x, y, (0 if side > 0 else 180) if k["av"] else (90 if side < 0 else -90), clear=.6)
        for t0, d in ((k["e0"] + 7.6, 1), (k["e1"] - 7.6, -1)):        # no parking near the corner, speed limit where a street begins
            into = (side > 0) == (d > 0) if k["av"] else (side < 0) == (d > 0); x, y = at(k, t0 + d * (6 if into else 2.2), side * (k["hw"] + .34)); yw = ((180 if d > 0 else 0) if k["av"] else (-90 if d > 0 else 90))
            put(("sign_speed50" if rid in ("sunset", "flamboyan", "solstice") else "sign_speed40") if into else "sign_noparking", x, y, yw if into else yw + 180, clear=.6)
        if busy or rid == "marlin":
            for t, (x, y) in kerb_spots(k, side, 56, off + .06, 24): put(first("newspaper_box"), x, y, fr + 180, clear=.75) and rng.random() < .5 and put("newspaper_box", *at(k, t + .62, side * (k["hw"] + off + .06)), fr + 180 + jig(6), clear=.7)
        if rid in ("coralline", "luna", "marlin") and side > 0:
            for t, (x, y) in kerb_spots(k, side, 95, off + .05, 40): put("mailbox", x, y, fr + 180, clear=.7)
        if prom:                                                 # between road and bike lane: benches looking at the traffic are pointless; bins, bikes, bollards at the crossings
            for t, (x, y) in kerb_spots(k, side, 64, 1.05, 30, 1.8): put(pick("bike_aqua", "bike_pink"), x, y, al + jig(12), what=("walk",), clear=.5); put("bike_pink", x + .9, y + jig(.1), al + jig(10), what=("walk",))
        elif busy and wk > 4:
            for t, (x, y) in kerb_spots(k, side, 44, wk - .55, 22): put(pick("bench_deco", "bench_wood") if "bench_deco" in INFO else "bench_wood", x, y, fr, clear=.9)
# stop signs at the lanes that must stop
for i, l in enumerate(C["lanes"]):
    if l.get("stop"):
        a, p, q = [unwarp(*v[:2]) for v in (l["pts"][0], l["pts"][-2], l["pts"][-1])]; d = math.dist(p, q); u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d); k = min((k for k in links if k["id"] == l["road"]), key=lambda k: abs((q[0] if k["av"] else q[1]) - (k["lo"] + k["hi"]) / 2)); o = k["hw"] - LANE / 2 - k["med"] / 2 + .40; r = (-u[1], u[0]); put("sign_stop", q[0] + u[0] * 3.2 + r[0] * o, q[1] + u[1] * 3.2 + r[1] * o, math.degrees(math.atan2(-u[1], -u[0])), clear=.5)
# street names at two corners of every junction
for s_, S in enumerate(ST):
    for a, A in enumerate(AV):
        for sx, sy in ((1, 1), (-1, -1)) if (a, s_) in ((0, 2), (1, 2), (2, 2), (1, 1), (2, 1), (2, 3), (3, 2), (1, 3), (0, 3)) else ((1, 1),) if s_ < 4 else ((-1, 1),) if a < 4 else ((-1, -1),):
            for d in ((3.9, .36), (.36, 3.9), (5.2, .36), (.36, 5.2)):
                x, y = S["x"] + sx * (S["hw"] + d[0]), A["y"] + sy * (A["hw"] + d[1])
                if put("sign_street_pole", x, y, 0, clear=.5, what=("prop",)):
                    z = float(ground_z(x, y)[0]); luna = S["id"] == "luna" and a in (0,); put("street_plate_" + A["id"], x, y, 90 if sx > 0 else -90, z=z + 2.86, check=False); put("street_plate_" + ("calleluna" if S["id"] == "luna" and a <= 1 and sy < 0 or luna else S["id"]), x, y, 180 if sy > 0 else 0, z=z + 2.61, check=False); break
# bus stops: shelter against the inner side of the pavement, pole at the kerb
for rid, idx, side, t in (("sunset", 0, 1, -196), ("sunset", 1, 1, -52), ("sunset", 2, 1, 72), ("flamboyan", 1, -1, -62), ("flamboyan", 2, 1, 66), ("solstice", 1, 1, 18), ("solstice", 2, -1, 88), ("flamboyan", 3, 1, 214), ("palmetto", 1, -1, -98), ("bayline", 2, 1, 58)):
    k = min((k for k in links if k["id"] == rid), key=lambda k: abs(t - (k["lo"] + k["hi"]) / 2)); fr = face_road(k, side)
    for d in (0, 3, -3, 6, -6, 9, -9, 12, -12):
        o = k["walk"] - .62 if not (rid == "bayline") else 1.6
        if kerb_free(k, side, t + d, 1.6) and put(first("bus_shelter", "bench_wood"), *at(k, t + d, side * (k["hw"] + o)), fr, clear=.62, what=("poi",)): put("bus_stop_pole", *at(k, t + d + 2.6, side * (k["hw"] + .34)), fr + 90, clear=.5); break
for l in seats:                                                  # benches of the plan
    if l["kind"] == "bench": put("bench_deco" if "bench_deco" in INFO and l["raw"][1] < -150 else "bench_wood", l["p"][0], l["p"][1], l["yaw"], z=float(ground_z(*l["raw"])[0]), check=False, world=True); GRID.setdefault((int(l["raw"][0] // 6), int(l["raw"][1] // 6)), []).append((*l["raw"], .4, 1.0, 1, 0, "bench"))

# ================================================================ promenade and beach
for x in STEPS_X:
    if x == -5: continue
    put("sign_beach", x + 2.6, PROM0 + 1.0, 90, clear=.5); put(first("trash_beach", "trash_bin"), x - 2.7, PROM0 - 1.2, 0); put(first("trash_beach"), x - 3.4, PROM0 - 1.25, 0)
    for i in range(6):                                           # ropes along the path through the dune
        for s in (-1, 1): y = PROM0 - 1.9 - i * 2.5; xx = x + s * 1.35 + .9 * math.sin((PROM0 - y) / 6); put("rope_posts", xx, y, math.degrees(math.atan2(-.9 / 6 * math.cos((PROM0 - y) / 6), 1)) * -1 * 0, z=float(ground_z(xx, y - 1.25)[0]) - .02, check=False, solid=False)
for i, x in enumerate(np.arange(-238, 244, 26.0)): put(pick("planter_long", first("planter_big", "planter_long") or "planter_long"), float(x) + 6.6, PROM0 + 1.05, 0, clear=.9)
for i, x in enumerate((-212, -98, 24, 128, 214)): put("poster_column", x, PROM1 - 1.15, 0, what=("walk",), clear=.6)
for x in (-150, 40, 168): put(first("icecream_cart", "hotdog_cart"), x, PROM0 + 1.4, 90, clear=.9)
for x in (-66, 100): put("news_stand", x, PROM1 - 1.4, -90, what=("walk",), clear=.6)
for i, x in enumerate(np.arange(-232, 240, 33.0)): put("bike_rack", float(x) + 4, PROM1 - 1.25, 90, what=("walk",))
used = []
for i, st in enumerate(s for s in seats if s["kind"] == "beach_chair"):
    (x, y), yaw = st["raw"], unturn(*st["raw"], st["yaw"]); z = float(ground_z(x, y)[0]); n = first("sunlounger", "pool_chair"); put(n, x, y, yaw, z=z - .015, check=False); used.append((x, y)); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); P = lambda f, r: (x + f * c - r * s, y + f * s + r * c)
    if rng.random() < .62: put(n, *P(jig(.12), 1.75), yaw + jig(5), z=float(ground_z(*P(0, 1.75))[0]) - .015, check=False)
    put(first("beach_umbrella", pick("umbrella_coral", "umbrella_teal", "umbrella_white")), *P(-.35, .88), rng.uniform(0, 360), check=False); GRID.setdefault((int(x // 6), int(y // 6)), []).append((x, y, 1.6, 1.8, 1, 0, "lounger"))
    if rng.random() < .45: put("cooler", *P(.4, -.85), yaw + jig(40), check=False)
    if rng.random() < .35: put(pick("towel_striped", "towel_sunset"), *P(1.6, 2.9), yaw + 90 + jig(25), check=False)
for i in range(46):                                              # blankets, castles, balls
    x, y = rng.uniform(-240, 240), rng.uniform(-255, -224)
    if abs(x + 5) < 10 or min(math.dist((x, y), q) for q in used) < 3.6: continue
    used.append((x, y)); a = rng.uniform(0, 360); put(pick("towel_striped", "towel_sunset"), x, y, a); rng.random() < .5 and put(pick("towel_striped", "towel_sunset"), x + 1.3 * math.sin(math.radians(a)), y - 1.3 * math.cos(math.radians(a)), a + jig(8)); r = rng.random(); put("beach_ball" if r < .3 else "cooler" if r < .62 else "shells", x + 1.6, y + 1.4, a)
    if rng.random() < .30: put("beach_umbrella", x - .3, y + .9, a)
for x, y in ((-92, -229), (128, -231)): put("volleyball_net", x, y, 90, what=("prop",)); GRID.setdefault((int(x // 6), int(y // 6)), []).append((x, y, 8, 4.5, 1, 0, "court"))
for i in range(13): put("sandcastle", rng.uniform(-235, 235), rng.uniform(-262.5, -258), rng.uniform(0, 360))
for i in range(120): x = rng.uniform(-300, 300); put("shells", x, SEA_Y(x) + rng.uniform(3.5, 9), rng.uniform(0, 360), s=rng.uniform(.7, 1.2)) if abs(x + 5) > 6 else None
x = -318.0
while x < 318:                                                   # the high tide leaves a broken line of seaweed
    if wnoise(x, 0, 31, 5) > .38: put("seaweed_line", x, SEA_Y(x) + 6.4 + 1.6 * math.sin(x / 13) + jig(.3), jig(9) + 90, s=rng.uniform(.8, 1.1))
    x += 3.7
for i in range(26): x = rng.uniform(-315, 315); put(pick("driftwood_1", "driftwood_2", "driftwood_2"), x, SEA_Y(x) + rng.uniform(6, 14), rng.uniform(0, 360)) if abs(x) > 240 or i % 3 == 0 else None
for g in range(17):                                              # groves of coconut palms between promenade and sand
    x0 = -262 + g * 32 + jig(6)
    for j in range(rng.randint(2, 4)):
        x, y = x0 + jig(6), -206 - rng.uniform(0, 13)
        if min(abs(x - s) for s in STEPS_X) < 4.5 or abs(x + 5) < 11 or any(math.hypot(x - b["raw"][0], y - b["raw"][1]) < 7.5 for b in W["buildings"] if b["block"] == "beach"): continue
        put(pick("palm_coco_b", "palm_coco_a", "palm_coco_c", "palm_coco_b"), x, y, -90 + jig(65), s=rng.uniform(.9, 1.12), z=float(ground_z(x, y)[0]) - .08)
for b in W["buildings"]:                                         # things around the kiosks
    if b["mesh"] == "beach_kiosk":
        x, y, yaw = b["raw"]
        for j, (dx, dy) in enumerate(((-4.6, 2.6), (4.8, 2.4), (-5.4, -1.2), (5.6, -1.6))): put("patio_set", x + dx, y + 3.4 + dy * .4, rng.uniform(0, 360), what=("poi",)) if j < 2 else put(first("surfboards"), x + dx, y + dy, 90, what=("poi",))
        put("chalk_sign", x + 3.2, y + 3.2, 60); put("vending_soda", x + 3.75, y + .3, 90, what=("door",))
P = np.array([(rng.uniform(-352, 352), rng.uniform(-228, -198)) for _ in range(9000)]); wx, wy = P[:, 0] + 7 * np.sin(np.pi * (P[:, 1] + 180) / 442), P[:, 1] - 17 * np.cos(np.pi * P[:, 0] / 540); LZ, LW, LR, _, LT = land(wx, wy); n = 0      # sea oats and sea grape on the dunes
for (x, y), z, w, t in zip(P, LZ, LW, LT):
    if w > .42 and t < .05 and rng.random() < .9 and n < 2600: r = rng.random(); put("grass_beach" if r < .93 else "bush_seagrape" if r < .965 else "flowers_yellow", float(x), float(y), rng.uniform(0, 360), z=float(z) - .03, s=rng.uniform(.6, 1.05), solid=False); n += 1

# ================================================================ green ends of the island in the north and south, rocks at the water
for sg in (1, -1):
    P = np.array([(sg * rng.uniform(260.5, 352), rng.uniform(-240, 282)) for _ in range(15000)]); f = 1 - .65 * np.clip((P[:, 1] + 270) / 560, 0, 1); wx, wy = P[:, 0] + 7 * np.sin(np.pi * (P[:, 1] + 180) / 442), P[:, 1] - 17 * np.cos(np.pi * P[:, 0] / 540) * f; Z, w, R_, _, T_ = land(wx, wy); s_ = shore_s(wx, wy)
    for (x, y), z, wi, ro, t, s in zip(P, Z, w, R_, T_, s_):
        x, y, z = float(x), float(y), float(z); r = rng.random()
        if s > 3 or t > .05 or (math.hypot(x + 292, y + 214) < 9): continue
        if s > -9.5: r < .60 and put(pick("rock_3", "rock_4", "rock_5", "rock_2", "rock_4"), x, y, rng.uniform(0, 360), z=z - .35, s=rng.uniform(.8, 1.5), check=False, solid=True, pitch=jig(14), roll=jig(14)); continue
        if wi > .5: r < .62 and put("grass_beach" if r < .36 else "grass_lawn_b" if r < .565 else "bush_seagrape" if r < .583 else "flowers_yellow" if r < .597 else "grass_muhly" if r < .609 else pick("palm_fan_l", "palm_fan_s", "palm_coco_a", "palm_cluster", "agave", "tree_ficus_s"), x, y, rng.uniform(0, 360), z=z - .04, s=rng.uniform(.75, 1.15) * (2.2 if .36 <= r < .565 else 1), what=("walk",), solid=None if r > .609 else False)
        elif r < .04: put("grass_lawn_b", x, y, rng.uniform(0, 360), z=z)
for x, y in ((-271, -196), (-280, -204)): put("sign_beach", x, y + 3, 90, check=False)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dress_blocks.py"), encoding="utf-8").read())
