"""One long efficient ComfyUI turn for the AI made props: decides at run time what is missing, pictures first (one model load, many pictures), then the meshes of the objects that are cleared for 3D.
Stops by itself before the cap of a turn, so that nothing is cut off. State = files: move a picture or a raw GLB away to have it made again (new seed or prompt in objects.json / objects3d.json).
  python Tools/heavy.py --name comfy_props --timeout 480 --wait 10000 -- $PY Tools/art/props/ai_turn.py [seconds]
Saved/ai_props/plan.json: {"order": [ids], "go3d": [ids] or "all", "pictures": true}. Times: Saved/ai_props/times.csv"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, ROOT + "/Tools/art")
import comfy
T0, CAP = time.time(), float(sys.argv[1]) if len(sys.argv) > 1 else 455.0; SP = ROOT + "/Saved/ai_props"
IMG = lambda i: f"{ROOT}/SourceArt/ComfyUI/models/{i}.png"; RAW = lambda i: f"{ROOT}/SourceArt/Models/_raw/{i}.glb"
rd = lambda p: json.load(open(p, encoding="utf-8"))


def job(spec, i):
    S = rd(f"{ROOT}/Tools/art/jobs/{spec}.json"); j = {**S.get("defaults", {}), **next(x for x in S["jobs"] if x["id"] == i)}; j["prompt"] = S.get("prefix", "") + j.get("prompt", "") + S.get("suffix", ""); return j


def main():
    for o in comfy.call("/api/object_info/RemeshMesh")["RemeshMesh"]["input"]["required"]["sign_mode"][1]["options"]:
        if o["key"] == "solid":
            for k, v in {**o["inputs"].get("required", {}), **o["inputs"].get("optional", {})}.items(): comfy.REMESH[f"sign_mode.{k}"] = v[1].get("default")
    est = {"image": 25.0, "model3d": 65.0}; first = {"image": 45.0, "model3d": 45.0}; failed = set(); last = None; n = 0
    try:
        while True:
            P = rd(SP + "/plan.json"); go = P["order"] if P.get("go3d") == "all" else [i for i in P["order"] if i in P.get("go3d", [])]
            todo = [("image", i) for i in P["order"] if P.get("pictures", True) and not os.path.exists(IMG(i))] + [("model3d", i) for i in go if not os.path.exists(RAW(i))]
            todo = [t for t in todo if t not in failed]
            if P.get("models_first"): todo.sort(key=lambda t: t[0] != "model3d")
            todo = [t for t in todo if t[0] == "image" or os.path.exists(IMG(t[1]))]
            if not todo: print("nothing left to do", flush=True); break
            kind, i = todo[0]; need = est[kind] * 1.25 + (first[kind] if kind != last else 0)
            if time.time() - T0 + need > CAP: print(f"time is over, {len(todo)} left", flush=True); break
            t1 = time.time()
            try:
                if kind == "image": o, t = comfy.run(comfy.image_graph(job("objects", i)), 300); comfy.fetch(o["o"]["images"][0], IMG(i))
                else:
                    j = job("objects3d", i); o, t = comfy.run(comfy.model_graph(j, comfy.upload(j.get("image") and f"{ROOT}/{j['image']}" or IMG(i))), 400)
                    for k, sfx in (("outh", "_ham"), ("out", "")):
                        for v in o.get(k, {}).values():
                            if isinstance(v, list) and v and isinstance(v[0], dict) and "filename" in v[0]: comfy.fetch(v[0], RAW(i)[:-4] + sfx + ".glb")
                dt = time.time() - t1; n += 1; est[kind] = dt if kind == last else est[kind]; last = kind; print(f"OK {kind} {i} {dt:.0f} s", flush=True)
                open(SP + "/times.csv", "a").write(f"{time.strftime('%H:%M:%S')},{kind},{i},{dt:.0f}\n")
            except Exception as e: failed.add((kind, i)); last = None; print(f"HATA {kind} {i}: {type(e).__name__} {e}", flush=True); open(SP + "/times.csv", "a").write(f"{time.strftime('%H:%M:%S')},{kind},{i},error {str(e)[:200]!r}\n")
    finally: comfy.free()
    print(f"turn over: {n} made, {len(failed)} errors, {time.time() - T0:.0f} s", flush=True)


if __name__ == "__main__": main()
