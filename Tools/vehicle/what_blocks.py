"""Runs inside the game (Tools/vehicle/what_blocks.sh "x,y x,y ..."): names every solid component around points where a car got stuck, in cm."""
import os, time, unreal
SYS, V = unreal.SystemLibrary, unreal.Vector; PTS = [tuple(float(c) for c in p.split(",")) for p in os.environ["SUNSET_POINTS"].split()]; T = dict(t=time.time(), done=False)


def look():
    w = unreal.find_object(None, "/Game/Maps/SantaVela.SantaVela"); types = [getattr(unreal.ObjectTypeQuery, f"OBJECT_TYPE_QUERY{i}") for i in range(1, 7)]
    for x, y in PTS:
        for lo, hi in ((16, 30), (30, 150)):
            for c in SYS.box_overlap_components(w, V(x, y, (lo + hi) / 2), V(260, 260, (hi - lo) / 2), types, unreal.PrimitiveComponent, []) or []:
                m = c.get_editor_property("static_mesh").get_name() if isinstance(c, unreal.StaticMeshComponent) and c.get_editor_property("static_mesh") else ""
                unreal.log(f"BLOCK ({x:.0f},{y:.0f}) z {lo}-{hi}: {c.get_owner().get_name()} {c.get_name()} {type(c).__name__} {m} {c.get_collision_profile_name()} {c.get_collision_enabled()}")
        for d in ((1, 0), (0, 1)):      # and what a slow car would meet, simple shapes, both ways
            for s in (1, -1):
                h = SYS.box_trace_single_for_objects(w, V(x - d[0] * 400 * s, y - d[1] * 400 * s, 85), V(x + d[0] * 400 * s, y + d[1] * 400 * s, 85), V(60, 60, 60), unreal.Rotator(), types, False, [], unreal.DrawDebugTrace.NONE, True)
                if h: q = h.to_tuple(); c = q[10]; unreal.log(f"BLOCK sweep ({x:.0f},{y:.0f}) dir {d[0] * s},{d[1] * s}: {q[9] and q[9].get_name()} {c and c.get_name()} {c.get_editor_property('static_mesh').get_name() if isinstance(c, unreal.StaticMeshComponent) else type(c).__name__} at {q[5]}")
    unreal.log("BLOCK done")


def tick(dt):
    if T["done"]: time.time() - T["t"] > 15 and os._exit(0); return
    if time.time() - T["t"] < 8: return
    try: look()
    except Exception as e: unreal.log_error(f"BLOCK {e}")
    T.update(done=True, t=time.time()); SYS.execute_console_command(None, "quit")


unreal.register_slate_post_tick_callback(tick)
