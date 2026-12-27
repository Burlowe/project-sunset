"""Everything painted on or let into the streets, as flat polygons in raw metres: (material, priority, polygon, unit). unit: None = texture in metres, or (cx, cy, half u, half v, yaw) for a 0..1 picture."""
from plan import *

rng = random.Random(7); M = []


def put(mat, pr, poly, unit=None): M.append((mat, pr, poly, unit))
def rect(mat, pr, x0, x1, y0, y1): put(mat, pr, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def local(mat, pr, o, u, pts, unit=None):
    """pts in (forward, right) metres seen along direction u from point o."""
    put(mat, pr, [(o[0] + f * u[0] - r * u[1], o[1] + f * u[1] + r * u[0]) for f, r in pts], unit)


def lrect(mat, pr, o, u, f0, f1, r0, r1): local(mat, pr, o, u, [(f0, r0), (f0, r1), (f1, r1), (f1, r0)])


STEP = 12.0
def strip(mat, k, t0, t1, o, w, pr=20):
    """Painted line along a link, cut into short pieces so that it follows the bend."""
    n = max(1, round((t1 - t0) / STEP)); [rect_at(mat, pr, k, t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n, o - w / 2, o + w / 2) for i in range(n)]


def rect_at(mat, pr, k, t0, t1, o0, o1):
    if t1 - t0 > .02: put(mat, pr, [at(k, t0, o0), at(k, t0, o1), at(k, t1, o1), at(k, t1, o0)])


Q = 5.25                                                         # the stop line begins this far before the cross street's kerb
STOPS, RAWL = [], [[unwarp(*p[:2]) for p in (l["pts"][0], l["pts"][-2], l["pts"][-1])] for l in C["lanes"]]


def arrow(o, u, turns):
    """Turn arrow painted in a lane: shaft with one head for every allowed direction, 3.6 m long."""
    W_ = "White"; sh = .085
    if "straight" in turns: lrect(W_, 21, o, u, 0, 2.6, -sh, sh); local(W_, 21, o, u, [(2.5, -.34), (2.5, .34), (3.7, 0)])
    for name, s in (("left", -1), ("right", 1)):
        if name not in turns: continue
        f = 1.25; pts = [(f - .55, s * sh * .9), (f - .55, -s * sh * .9), (f - .05, -s * sh * .9)] if False else None
        if "straight" not in turns: lrect(W_, 21, o, u, 0, f + .1, -sh, sh)
        q = [(f - .10, 0), (f + .12, 0), (f + .52, s * .45), (f + .52, s * .62), (f + .32, s * .62), (f - .10, s * .2)]; local(W_, 21, o, u, q if s > 0 else q[::-1]); q = [(f + .06, s * .60), (f + .78, s * .60), (f + .42, s * 1.32)]; local(W_, 21, o, u, q if s < 0 else q[::-1])


FONT = dict(S=[(0, 1, 0, .2), (0, 1, .4, .6), (0, 1, .8, 1), (0, .3, .6, .8), (.7, 1, .2, .4)], T=[(.36, .64, 0, .8), (0, 1, .8, 1)], O=[(0, .28, 0, 1), (.72, 1, 0, 1), (.28, .72, 0, .2), (.28, .72, .8, 1)], P=[(0, .28, 0, 1), (.28, .72, .8, 1), (.72, 1, .42, 1), (.28, .72, .42, .6)], X=[], L=[(0, .28, 0, 1), (.28, 1, 0, .2)], W=[(0, .2, 0, 1), (.8, 1, 0, 1), (.4, .6, 0, .7), (.2, .8, 0, .2)], B=[(0, .28, 0, 1), (.28, .9, 0, .2), (.28, .9, .4, .6), (.28, .9, .8, 1), (.72, 1, .1, .5), (.72, 1, .5, .9)], U=[(0, .28, 0, 1), (.72, 1, 0, 1), (.28, .72, 0, .2)])


def word(text, o, u, h=2.3, w=.52, gap=.16):
    n = len(text); r0 = -(n * w + (n - 1) * gap) / 2
    for i, c in enumerate(text):
        for a, b, d, e in FONT[c]: lrect("White", 21, o, u, d * h, e * h, r0 + i * (w + gap) + a * w, r0 + i * (w + gap) + b * w)


def disc(mat, pr, x, y, r, n=20, unit=True, yaw=0): put(mat, pr, [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)], (x, y, r, r, yaw) if unit else None)


def bike(o, u):
    """Bicycle sign: two rings and a frame."""
    def ring(f, r, R, w=.055, n=12):
        for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; local("White", 21, o, u, [(f + R * math.cos(a), r + R * math.sin(a)), (f + R * math.cos(b), r + R * math.sin(b)), (f + (R - w) * math.cos(b), r + (R - w) * math.sin(b)), (f + (R - w) * math.cos(a), r + (R - w) * math.sin(a))])
    def bar(a, b, w=.03): d = math.hypot(b[0] - a[0], b[1] - a[1]); n = (-(b[1] - a[1]) / d * w, (b[0] - a[0]) / d * w); local("White", 21, o, u, [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])])
    ring(.27, -.42, .27); ring(.27, .42, .27); bar((.27, -.42), (.75, -.16)); bar((.75, -.16), (.27, .03)); bar((.27, .03), (.27, -.42)); bar((.75, -.2), (.75, .3)); bar((.27, .03), (.75, .3)); bar((.27, .42), (.9, .27)); bar((.9, .1), (.9, .3))


# ---------------------------------------------------------------- lines on the links
for k in links:
    q0, q1 = k["e0"] + Q, k["e1"] - Q; med = k["med"] / 2
    if med:
        for s in (1, -1): strip("Yellow", k, q0 + .4, q1 - .4, s * (med - .10), .09)
    else:
        for s in (1, -1): strip("Yellow", k, q0, q1, s * .11, .10)
    if k["n"] == 2:
        for s in (1, -1):
            o = s * (med + LANE); strip("White", k, q0, q0 + 14, o, .11); strip("White", k, q1 - 14, q1, o, .11); t = q0 + 18
            while t < q1 - 20: rect_at("White", 20, k, t, t + 3.0, o - .055, o + .055); t += 9.0
    if k["park"]:
        for s in (1, -1):
            o = s * (med + LANE + .05); mine = sorted(b["raw"][0 if k["av"] else 1] for i, b in enumerate(bays) if b["kind"] == "street" and i not in blocked_bays and abs(b["raw"][1 if k["av"] else 0] - k["c"] - s * (k["hw"] - PARK / 2 - .2)) < .6 and k["e0"] < b["raw"][0 if k["av"] else 1] < k["e1"])
            ends = sorted({round(t + d, 2) for t in mine for d in (-3.2, 3.2)}); out = []
            for e in ends:
                if not out or e - out[-1] > .3: out.append(e)
            for e in out: rect_at("White", 20, k, e - .05, e + .05, min(o, o + s * 1.95), max(o, o + s * 1.95)); rect_at("White", 20, k, e - .55, e + .55, o - .05, o + .05)
# stop lines, arrows, words: from the lanes themselves
for i, l in enumerate(C["lanes"]):
    if l["junction"]: continue
    a, p, q = RAWL[i]; d = math.hypot(q[0] - p[0], q[1] - p[1]); u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    if abs(u[0]) > abs(u[1]): u = (math.copysign(1, u[0]), 0.0)
    else: u = (0.0, math.copysign(1, u[1]))
    if "signal" in l or l.get("stop"): lrect("White", 20, q, u, 8.2 - Q - .45, 8.2 - Q, -1.62, 1.62); STOPS.append((q, u))
    if l.get("stop"): word("STOP", (q[0] - 3.2 * u[0], q[1] - 3.2 * u[1]), u)
    turns = {C["lanes"][n].get("turn") for n in l["next"]}
    if l["side"] and "signal" in l:
        for back in (7.5, 27): arrow((q[0] - back * u[0], q[1] - back * u[1]), u, turns)
# ---------------------------------------------------------------- crossings: wide bars; the one at the pier and club is a painted sunset
ART = ["ArtCoral", "ArtYellow", "ArtPink", "ArtTeal", "ArtBlue"]
for c in crossings:
    art = c["node"] in (10, 5) and c["ax"] == "y"; n = int((c["a1"] - c["a0"] - 1.0) / .96); g = (c["a1"] - c["a0"] - n * .96 + .48) / 2; lo, hi = c["c"] - c["hw"], c["c"] + c["hw"]
    med = next((m for m in medians if m["av"] == (c["ax"] == "y") and abs((m["rect"][2] + m["rect"][3]) / 2 - (c["a0"] + c["a1"]) / 2 if m["av"] else (m["rect"][0] + m["rect"][1]) / 2 - (c["a0"] + c["a1"]) / 2) < 1), None)
    for i in range(n):
        a = c["a0"] + g + i * .96
        if art: P = (a - .24, a + .72) if i < n - 1 else (a - .24, a + .48); b0, b1 = P; mat = ART[i % 5]; (rect(mat, 20, lo, hi, b0, b1) if c["ax"] == "y" else rect(mat, 20, b0, b1, lo, hi))
        else: (rect("White", 20, lo, hi, a, a + .48) if c["ax"] == "y" else rect("White", 20, a, a + .48, lo, hi))
    if art:
        for e in (lo - .22, hi + .10): rect("White", 20, e, e + .12, c["a0"] + .5, c["a1"] - .5)
    for n0, sg in ((c["a0"], -1), (c["a1"], 1)):                 # warning tiles on the lowered kerb, following the corner
        us = np.linspace(c["c"] - c["hw"] + .15, c["c"] + c["hw"] - .15, 13); near = c["node"] // 5 if c["ax"] == "y" else c["node"] % 5; e0 = (ST if c["ax"] == "y" else AV)[near]; e0 = (e0["x"] if c["ax"] == "y" else e0["y"]) + math.copysign(e0["hw"] + 1.75, c["c"] - (e0["x"] if c["ax"] == "y" else e0["y"])); out_ = (n0 in (PROM1, MAR0) or c["node"] in (0, 4, 20, 24)); us = us if out_ else us[(us - e0) * (1 if c["c"] > (ST if c["ax"] == "y" else AV)[near]["x" if c["ax"] == "y" else "y"] else -1) > 0]; P = []
        for s_ in (.26, .86):
            row = []
            for t in us:
                v = n0
                for _ in range(14): e = -float(s_road(np.array([v if c["ax"] == "x" else t]), np.array([t if c["ax"] == "x" else v]))[0]) - s_; v -= sg * e
                row.append((v, t) if c["ax"] == "x" else (t, v))
            P.append(row)
        put("Tactile", 12, P[0] + P[1][::-1])
# ---------------------------------------------------------------- bike lane on the promenade
BIKE = (PROM1 - 4.55, PROM1 - 2.35); X0, X1 = OUT[0] + 1, OUT[1] - 1; n = 24
for i in range(n): a, b = X0 + (X1 - X0) * i / n, X0 + (X1 - X0) * (i + 1) / n; rect("Bike", 6, a, b, *BIKE); [rect("White", 20, a, b, y, y + .09) for y in (BIKE[0] + .06, BIKE[1] - .15)]
t = X0 + 3
while t < X1 - 4: rect("White", 20, t, t + 1.4, sum(BIKE) / 2 - .04, sum(BIKE) / 2 + .04); t += 4.2
for x in np.arange(X0 + 18, X1 - 10, 41.0): bike((x, BIKE[1] - .58), (1.0, 0.0)); bike((x + 6, BIKE[0] + .55), (-1.0, 0.0))
# ---------------------------------------------------------------- car parks
for l in lots:
    x0, x1, y0, y1 = l["rect"]; w = y1 - y0; n = int((x1 - x0 - 1) / 2.7); g = (x1 - x0 - n * 2.7) / 2; free = {i for i, b in enumerate(bays) if b["kind"] == "lot" and i not in blocked_bays}
    for y, s in ([(y0, 1)] + ([(y1, -1)] if w > 16 else [])):
        have = [any(abs(bays[j]["raw"][0] - (x0 + g + (i + .5) * 2.7)) < .5 and abs(bays[j]["raw"][1] - (y + s * 2.7)) < 1 for j in free) for i in range(n)]
        for i in range(n + 1):
            if (i < n and have[i]) or (i > 0 and have[i - 1]): x = x0 + g + i * 2.7; rect("White", 20, x - .05, x + .05, *sorted((y + s * .12, y + s * 5.1)))
        for i in range(n):
            x = x0 + g + i * 2.7
            if not have[i]:                                      # no bay here: hatched
                for j in range(5): put("White", 20, [(x + .35, y + s * (.5 + j)), (x + .35, y + s * (.62 + j)), (x + 2.35, y + s * (1.12 + j)), (x + 2.35, y + s * (1.0 + j))])
            elif i in (1, 2) and s == 1: rect("ArtBlue", 19, x + .2, x + 2.5, *sorted((y + s * .5, y + s * 4.9)))
    c = l["aisle"]; isl = [r for r, _ in lot_islands if r[2] > y0 + 5.3 and r[3] < y1 - 5.3]; rows = [(isl[0][2] - 3.35, 1), (isl[0][3] + 3.35, -1)] if isl else [(c - 1.9, 1), (c + 1.9, -1)]
    for y, s in rows:
        for x in np.arange(x0 + 14, x1 - 12, 24.0): arrow((x + (0 if s < 0 else 1.5), y), (float(-s), 0.0), {"straight"})
for r in corridors:
    x0, x1, y0, y1 = r["rect"]; u = {"S": (-1.0, 0.0), "N": (1.0, 0.0), "W": (0.0, -1.0), "E": (0.0, 1.0)}[r["side"]]; e = {"S": (x0 + 1.2 + 4.2, r["c"]), "N": (x1 - 1.2 - 4.2, r["c"]), "E": (r["c"], y1 - 1.2 - 4.6)}[r["side"]]
    lrect("White", 20, e, u, -.3, 0, .15, r["hw"] - .25); lrect("Yellow", 20, e, u, -5.5, 0, -.06, .06)
# ---------------------------------------------------------------- drains, manholes, repaired patches, covers
for k in links:
    for s in (1, -1):
        t = k["e0"] + 9 + rng.uniform(0, 6)
        while t < k["e1"] - 8:
            if kerb_free(k, s, t, .3): a = at(k, t, s * (k["hw"] - .185)); put("Drain", 16, [at(k, t - .45, s * (k["hw"] - .34)), at(k, t - .45, s * (k["hw"] - .03)), at(k, t + .45, s * (k["hw"] - .03)), at(k, t + .45, s * (k["hw"] - .34))], (*a, .45, .16, 0 if k["av"] else 90))
            t += rng.uniform(26, 36)
    t = k["e0"] + 12
    while t < k["e1"] - 10:
        o = rng.choice([1, -1]) * (k["med"] / 2 + LANE * (rng.choice([0, 1]) if k["n"] == 2 else 0) + LANE / 2 + rng.choice([0, .1, -.1])); disc("Manhole", 16, *at(k, t, o), .34, yaw=rng.uniform(0, 90)); t += rng.uniform(28, 55)
    busy = dict(sunset=.15, solstice=.35).get(k["id"], 1.0); t = k["e0"] + 8
    while t < k["e1"] - 12:                                      # patches: squares and long trenches
        L, wd = (rng.uniform(1.2, 3.4), rng.uniform(.9, 2.0)) if rng.random() < .65 else (rng.uniform(6, 15), rng.uniform(.6, .9)); o = rng.uniform(-(k["hw"] - 1.6), k["hw"] - 1.6 - wd)
        if rng.random() < busy * .75 and not (k["med"] and abs(o + wd / 2) < k["med"] / 2 + wd): n = max(1, round(L / 5)); [rect_at("Patch", 8, k, t + L * i / n, t + L * (i + 1) / n, o, o + wd) for i in range(n)]
        t += L + rng.uniform(9, 26)
    for s in (1, -1):                                            # small square covers in the pavements
        t = k["e0"] + 14 + rng.uniform(0, 10)
        while t < k["e1"] - 12:
            o = s * (k["hw"] + k["walk"] * rng.uniform(.55, .8)); x, y = at(k, t, o); rect("Cover", 16, x - .3, x + .3, y - .3, y + .3); M[-1] = (*M[-1][:3], (x, y, .3, .3, 0)); t += rng.uniform(22, 48)
for t in street_trees:
    x, y = t["raw"]
    if t["pit"] == "grate": put("Grate", 17, [(x - .55, y - .55), (x + .55, y - .55), (x + .55, y + .55), (x - .55, y + .55)], (x, y, .55, .55, 0))
    elif t["pit"] == "soil": rect("Soil", 17, x - .6, x + .6, y - .42, y + .42) if True else None
# manholes and drains must not touch painted lines: paint wins, so nothing to do
