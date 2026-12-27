"""Runs inside the game (-game): flies a camera to fixed places and saves pictures. Started by Tools/world/shoot.sh. args: step name, list of views, hours, resolution"""
import json, math, os, sys, time, unreal
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); ROOT = os.path.dirname(os.path.dirname(HERE)); J = json.load(open(ROOT + "/" + (sys.argv[1] if len(sys.argv) > 1 else "Saved/world_shoot.json"), encoding="utf-8"))
OUT = ROOT + "/" + J["out"]; os.makedirs(OUT, exist_ok=True); MAP = J["map"]; S = dict(world=None, t0=time.time(), i=-1, t=time.time(), phase="wait", n=0, cam=None, last=time.time(), dt=[]); GS, SYS = unreal.GameplayStatics, unreal.SystemLibrary


def begin():
    w = unreal.find_object(None, f"{MAP}.{MAP.rsplit('/', 1)[1]}"); S["world"] = w
    if not w: return False
    cmd = lambda c: SYS.execute_console_command(w, c); S["cmd"] = cmd; pc = GS.get_player_controller(w, 0)
    if not pc: return False
    S["cam"] = [a for a in GS.get_all_actors_of_class(w, unreal.CameraActor) if a.actor_has_tag("ShootCamera")][0]; cc = S["cam"].camera_component; cc.set_editor_property("constrain_aspect_ratio", False); pc.set_view_target_with_blend(S["cam"]); [cmd(c) for c in ["DisableAllScreenMessages", "ShowHUD"] + J.get("cmds", [])]; p = pc.get_controlled_pawn(); p and p.set_actor_hidden_in_game(True); return True


def place(v): cc = S["cam"].camera_component; cc.set_field_of_view(v.get("fov", 74)); S["cam"].set_actor_location_and_rotation(unreal.Vector(*[c * 100 for c in v["p"]]), unreal.Rotator(roll=0, pitch=v["pitch"], yaw=v["yaw"]), False, True); GS.get_player_controller(S["world"], 0).set_view_target_with_blend(S["cam"])


def leave(code): unreal.log("WORLD shoot ends"); S.update(phase="end", t=time.time(), code=code); S["world"] and SYS.execute_console_command(S["world"], "quit")


def tick(dt):
    if S["phase"] == "end": time.time() - S["t"] > 25 and os._exit(S["code"]); return
    if time.time() - S["t0"] > J.get("limit", 560): leave(5); return
    now = time.time(); S["dt"].append(dt)
    try:
        if S["phase"] == "wait":
            if now - S["t"] > 3 and begin(): S.update(phase="warm", t=now); place(J["views"][0]); unreal.log("WORLD shoot begins")
            elif now - S["t"] > 200: leave(4)
        elif S["phase"] == "warm":
            k = int((now - S["t"]) / max(1, J.get("warm", 40)) * len(J["views"])); place(J["views"][min(k, len(J["views"]) - 1)])      # look everywhere once, so shaders and textures get ready
            if now - S["t"] > J.get("warm", 40): S.update(phase="go", i=0, t=now); place(J["views"][0])
        elif S["phase"] == "go" and now - S["t"] > max(J.get("settle", 4), J["views"][S["i"]].get("settle", 0)):
            v = J["views"][S["i"]]; d = sorted(S["dt"][-60:]); unreal.log(f"WORLD view {v['name']}: {1000 * d[len(d) // 2]:.1f} ms per frame"); S["cmd"](f'HighResShot {J["w"]}x{J["h"]} filename="{OUT}/{v["file"]}"'); S.update(phase="shot", t=now)
        elif S["phase"] == "shot" and now - S["t"] > 2.0:
            S["i"] += 1
            if S["i"] >= len(J["views"]): leave(0); return
            place(J["views"][S["i"]]); S.update(phase="go", t=now)
            for c in J["views"][S["i"]].get("cmds", []): S["cmd"](c)
    except Exception as e: unreal.log_error(f"WORLD shoot: {e}"); leave(3)


unreal.register_slate_post_tick_callback(tick)
