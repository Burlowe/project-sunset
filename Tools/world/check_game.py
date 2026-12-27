"""Runs inside the game: drives and walks through the finished map with boxes and reports everything solid that stands in the way.   bash Tools/world/check.sh
Lanes (a car every 2 m), walking edges, places, parking bays, seats, doors; also how far the ground is from the height in city.json. Result: Saved/world_check.json"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
from uelib import ROOT, log
from collections import Counter
C = json.load(open(ROOT + "/Content/Data/city.json", encoding="utf-8")); W = None
SYS, V, R = unreal.SystemLibrary, unreal.Vector, lambda y: unreal.Rotator(roll=0, pitch=0, yaw=y); VIS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1; NO = unreal.DrawDebugTrace.NONE; out = {}; t0 = time.time()


def ground(x, y, top=3.0):
    h = SYS.line_trace_single(W, V(x * 100, y * 100, top * 100), V(x * 100, y * 100, -800), VIS, True, [], NO, True)
    if not h: return None, None
    q = h.to_tuple(); c = q[10]; return q[4].z / 100, c


def name(h):
    q = h.to_tuple(); c = q[10]; a = q[9]; m = c.get_editor_property("static_mesh").get_name() if isinstance(c, unreal.StaticMeshComponent) and c.get_editor_property("static_mesh") else str(c and c.get_name()); return m


def box(x, y, z, yaw, hx, hy, hz):
    """First solid thing inside a box standing on z (a short sweep upwards)."""
    h = SYS.box_trace_single(W, V(x * 100, y * 100, (z + hz) * 100), V(x * 100, y * 100, (z + hz) * 100 + 1), V(hx * 100, hy * 100, hz * 100), R(yaw), VIS, True, [], NO, True); return name(h) if h else None


def run(kind, items):
    bad = {}; steps = []
    for i, x, y, z, yaw, hx, hy, hz, lift in items:
        g, _ = ground(x, y, z + 1.2); g = z if g is None or abs(g - z) > 1.0 else g; n = box(x, y, g + lift, yaw, hx, hy, hz)
        if n: bad.setdefault(n, []).append([i, round(x, 1), round(y, 1)])
    out[kind] = {k: v[:40] for k, v in bad.items()}; log(kind, "checked", len(items), "blocked", sum(len(v) for v in bad.values()), {k: len(v) for k, v in sorted(bad.items(), key=lambda q: -len(q[1]))[:14]})


def along(p, step):
    for a, b in zip(p, p[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L / step)); yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n): t = k / n; yield a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, yaw


def main():
    global W
    run("lanes", [(i, x, y, z, yw, 1.0, 1.0, .65, .22) for i, l in enumerate(C["lanes"]) for x, y, z, yw in along(l["pts"], 2.0)])
    N = C["walk_nodes"]; run("walk", [(i, x, y, z, yw, .3, .3, .8, .22) for i, e in enumerate(C["walk_edges"]) for x, y, z, yw in along([N[e["a"]], N[e["b"]]], 1.0)])
    run("places", [(p["id"], *p["p"], p["yaw"], .35, .35, .8, .22) for p in C["pois"]]); run("parking", [(i, *p["p"], p["yaw"], 2.1, .85, .6, .25) for i, p in enumerate(C["parking"])])
    # steps in the road surface under a wheel, and the height of the plan
    st, dz = [], Counter()
    for i, l in enumerate(C["lanes"]):
        last = None
        for x, y, z, yw in along(l["pts"], .5):
            g, c = ground(x, y, 1.0)
            if g is None: st.append([i, round(x, 1), round(y, 1), "hole"]); continue
            if last is not None and abs(g - last) > .02: st.append([i, round(x, 1), round(y, 1), round(g - last, 3)])
            last = g; dz[round(g - z, 2)] += 1
    out["steps"] = st[:60]; out["lane_height"] = dict(dz); log("road steps above 2 cm:", len(st), st[:6], "height against the plan", min(dz, default=None), "..", max(dz, default=None))
    sf = Counter()
    for i, l in enumerate(C["lanes"][::7]): g, c = ground(*l["pts"][len(l["pts"]) // 2][:2], 1.0); sf[str([str(t) for t in c.get_editor_property("component_tags")]) if c else "none"] += 1
    log("surface tags on lanes", dict(sf)); json.dump(out, open(ROOT + "/Saved/world_check.json", "w"), indent=0); log(f"check done, {time.time() - t0:.0f} s")


T = dict(t=time.time(), done=False)
def tick(dt):
    global W
    if T["done"]: time.time() - T["t"] > 15 and os._exit(0); return
    if time.time() - T["t"] < 6: return
    W = unreal.find_object(None, "/Game/Maps/SantaVela.SantaVela")
    try: main()
    except Exception as e: import traceback; unreal.log_error("WORLD check: " + traceback.format_exc())
    T.update(done=True, t=time.time()); SYS.execute_console_command(W, "quit")


if "editor" in sys.argv:                                        # a step of all_ue.py, right after the map was built: the same questions to the map in the editor
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); g_ = ground(*C["lanes"][0]["pts"][3][:2], 1.0); log("editor world", W.get_name(), "ground under a lane:", g_[0])
    if g_[0] is None: unreal.log_warning("WORLD no collision in this world: use check.sh")
    else: main()
else: unreal.register_slate_post_tick_callback(tick)
