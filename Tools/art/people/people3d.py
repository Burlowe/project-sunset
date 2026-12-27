"""Clothing picture -> 3D mesh with Pixal3D. The camera is known (body_view.py), so the opening angle of the crop is computed instead of guessed: the mesh then lies over the MetaHuman body.
  python Tools/art/people/people3d.py [only,ids] [--force]    -> SourceArt/Characters/_raw/cloth/<id>.glb (+ <id>_crop.json)     (through Tools/heavy.py)"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comfy, numpy as np
from comfy import N
from PIL import Image
CAST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cast.json"), encoding="utf-8")); FACES = {"hero": 46000, "named": 40000, "crowd": 24000}


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]; only = a[0].split(",") if a else [i for i in CAST if i[0] != "_"]; bad = 0; out = os.path.join(comfy.ROOT, "SourceArt/Characters/_raw/cloth"); os.makedirs(out, exist_ok=True)
    for o in comfy.call("/api/object_info/RemeshMesh")["RemeshMesh"]["input"]["required"]["sign_mode"][1]["options"]:
        if o["key"] == "solid":
            for k, v in {**o["inputs"].get("required", {}), **o["inputs"].get("optional", {})}.items(): comfy.REMESH[f"sign_mode.{k}"] = v[1].get("default")
    try:
        for i in only:
            src = os.path.join(comfy.ROOT, "SourceArt/ComfyUI/people", i + ".png"); dest = os.path.join(out, i + ".glb")
            if not os.path.exists(src) or (os.path.exists(dest) and "--force" not in sys.argv): continue
            c = CAST[i]; c = {**CAST[c["like"]], **c} if "like" in c else c; cam = json.load(open(os.path.join(comfy.ROOT, f"SourceArt/ComfyUI/people/body/{c['preset']}.json")))
            im = np.asarray(Image.open(src).convert("RGB")).astype(float); bg = np.median(np.concatenate([im[:40].reshape(-1, 3), im[:, :40].reshape(-1, 3)]), 0); m = np.abs(im - bg).max(2) > 40
            m[:, :] &= True; ys, xs = np.where(m); n = len(im); lo = [np.percentile(xs, .02), np.percentile(ys, .02)]; hi = [np.percentile(xs, 99.98), np.percentile(ys, 99.98)]
            S = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.1; fov = math.degrees(2 * math.atan(math.tan(math.radians(cam["fov"] / 2)) * S / n))
            j = {"id": "people_" + i, "faces": c.get("faces", FACES[c["tier"]]), "texture": 4096 if c["tier"] == "hero" else 2048, "smooth": 2, "crease": 80, "keep_high": False, "seed": c.get("seed3d", 42)}
            try:
                g = comfy.model_graph(j, comfy.upload(src)); g["cond"]["inputs"]["camera_angle_x"] = fov
                for k in ("mg", "geo", "fov"): g.pop(k, None)
                o, t = comfy.run(g)
                for k, sfx in (("out", ""), ("outh", "_high")):
                    for v in o.get(k, {}).values():
                        if isinstance(v, list) and v and isinstance(v[0], dict) and "filename" in v[0]: comfy.fetch(v[0], dest[:-4] + sfx + ".glb")
                json.dump(dict(lo=lo, hi=hi, S=S, fov=fov, cam=cam), open(dest[:-4] + "_crop.json", "w")); print(f"OK {i} fov {fov:.1f} {t:.0f} sn", flush=True)
            except Exception as e: bad += 1; print(f"HATA {i}: {type(e).__name__} {e}", flush=True)
    finally: comfy.free()
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
