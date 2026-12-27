"""ComfyUI client for Project Sunset (local API, installed models only).

  python Tools/art/comfy.py image   <jobs.json> [only,ids]    pictures with MOSS Image (or krea2) -> SourceArt/ComfyUI/<out>/<id>.png
  python Tools/art/comfy.py model3d <jobs.json> [only,ids]    picture -> cleaned 3D model (GLB)     -> SourceArt/Models/_raw/<id>.glb
Always run through Tools/heavy.py. Models are unloaded at the end so that Unreal gets the memory back."""
import json, os, random, sys, time, urllib.parse, urllib.request, uuid

API = "http://127.0.0.1:8188"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REMESH = {}


def call(path, data=None, raw=False, headers=None):
    if isinstance(data, dict): data = json.dumps(data).encode(); headers = {"Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(API + path, data, headers or {}), timeout=120) as r:
        b = r.read(); return b if raw else json.loads(b or b"{}")


def free(): call("/api/free", {"unload_models": True, "free_memory": True}, raw=True)


def upload(path):
    b = uuid.uuid4().hex; name = "sunset_" + os.path.basename(path)
    body = (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n').encode() + open(path, "rb").read()
    body += (f'\r\n--{b}\r\nContent-Disposition: form-data; name="subfolder"\r\n\r\nproject_sunset\r\n--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{b}--\r\n').encode()
    r = call("/api/upload/image", body, headers={"Content-Type": f"multipart/form-data; boundary={b}"}); return f'{r["subfolder"]}/{r["name"]}'


def run(graph, limit=900):
    try: pid = call("/api/prompt", {"prompt": graph, "client_id": "sunset"})["prompt_id"]
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode("utf-8", "replace")[:900])
    t = time.time()
    while time.time() - t < limit:
        h = call(f"/api/history/{pid}")
        if pid in h:
            s = h[pid]["status"]
            if s.get("status_str") == "error": raise RuntimeError(str([(m[1].get("node_type"), m[1].get("exception_message", "")) for m in s["messages"] if m[0] == "execution_error"])[:700])
            return h[pid]["outputs"], time.time() - t
        time.sleep(1)
    raise TimeoutError(pid)


def fetch(f, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    q = urllib.parse.urlencode(dict(filename=f["filename"], subfolder=f.get("subfolder", ""), type=f.get("type", "output")))
    open(dest, "wb").write(call("/api/view?" + q, raw=True))


def N(cls, **i): return {"class_type": cls, "inputs": i}


def image_graph(j):
    w, h = j.get("size", [1024, 1024]); m = j.get("model", "moss"); seed = j.get("seed", random.Random(j["id"]).randrange(2**48))
    if m == "krea2":
        g = {"u": N("UNETLoader", unet_name="krea2_turbo_int8_convrot.safetensors", weight_dtype="default"),
             "c": N("CLIPLoader", clip_name="qwen3vl_4b_fp8_scaled.safetensors", type="krea2", device="default"), "v": N("VAELoader", vae_name="qwen_image_vae.safetensors"),
             "p": N("CLIPTextEncode", clip=["c", 0], text=j["prompt"]), "n": N("ConditioningZeroOut", conditioning=["p", 0]), "l": N("EmptyLatentImage", width=w, height=h, batch_size=1)}
        ks = dict(steps=8, cfg=1.0, sampler_name="euler", scheduler="simple")
    else:
        g = {"u": N("UNETLoader", unet_name=f"moss_image_{m[5:] or 'sft'}_int8_convrot.safetensors", weight_dtype="default"),
             "c": N("CLIPLoader", clip_name="qwen3.5_9b_w4a8_gptq.safetensors", type="moss_image", device="default"), "v": N("VAELoader", vae_name="flux2-vae_small.safetensors"),
             "p": N("CLIPTextEncode", clip=["c", 0], text=j["prompt"]), "n": N("CLIPTextEncode", clip=["c", 0], text=j.get("negative", "")), "l": N("EmptyFlux2LatentImage", width=w, height=h, batch_size=1)}
        ks = dict(steps=j.get("steps", 25), cfg=j.get("cfg", 2.5), sampler_name="er_sde", scheduler="simple")
    mo, va = ["u", 0], ["v", 0]
    if j.get("tile"):
        g["st"] = N("SeamlessTiling", model=mo, tile_x=True, tile_y=True); g["sv"] = N("SeamlessTilingVAE", vae=va, tile_x=True, tile_y=True); mo, va = ["st", 0], ["sv", 0]
    g["k"] = N("KSampler", model=mo, seed=seed, positive=["p", 0], negative=["n", 0], latent_image=["l", 0], denoise=1.0, **ks)
    g["d"] = N("VAEDecode", samples=["k", 0], vae=va); g["o"] = N("PreviewImage", images=["d", 0]); return g


def model_graph(j, img):
    """Pixal3D (or TRELLIS.2) picture to mesh; remeshed, reduced to j["faces"], unwrapped, with baked colour, metal, roughness, occlusion, normal."""
    t = j.get("engine", "pixal3d") == "trellis2"; tex = j.get("texture", 2048); s = j.get("seed", 42)

    def ks(m, p, n, l, st, cfg, sch="normal", sd=0):
        return N("KSampler", model=m, seed=s + sd, steps=st, cfg=cfg, sampler_name="euler", scheduler=sch, positive=p, negative=n, latent_image=l, denoise=1.0)
    g = {"img": N("LoadImage", image=img), "bgm": N("LoadBackgroundRemovalModel", bg_removal_name="BiRefNet-HR.safetensors"),
         "mask": N("RemoveBackground", bg_removal_model=["bgm", 0], image=["img", 0], resolution=1024),
         "crop": N("ImageCropToMask", images=["img", 0], masks=["mask", 0], width=1024, height=1024, pad_factor=1.1, grow_mask=0, background="#000000"),
         "clip": N("CLIPVisionLoader", clip_name="dino_v3_L_naf_fp32.safetensors"),
         "u": N("UNETLoader", unet_name="trellis_2_int8_convrot.safetensors" if t else "pixal3d_int8_convrot.safetensors", weight_dtype="default"),
         "sv": N("VAELoader", vae_name="trellis_2_shape_vae_bf16.safetensors"), "tv": N("VAELoader", vae_name="trellis_2_texture_vae_bf16.safetensors"),
         "m1a": N("CFGOverride", model=["u", 0], cfg=1.0, start_percent=.667, end_percent=1.0), "m1b": N("RescaleCFG", model=["m1a", 0], multiplier=.7), "m1": N("ModelSamplingSD3", model=["m1b", 0], shift=5.0),
         "m2a": N("CFGOverride", model=["u", 0], cfg=1.0, start_percent=.769, end_percent=1.0), "m2": N("RescaleCFG", model=["m2a", 0], multiplier=.5), "l0": N("EmptyTrellis2LatentStructure", batch_size=1)}
    if t: g["cond"] = N("Trellis2Conditioning", clip_vision_model=["clip", 0], image=["crop", 0])
    else:
        g["mg"] = N("LoadMoGeModel", model_name="moge_3_vitg_fp16.safetensors")
        g["geo"] = N("MoGeInference", moge_model=["mg", 0], image=["crop", 0], resolution_level=9, fov_x_degrees=0.0, batch_size=4, force_projection=True, apply_mask=True, refine_steps=3)
        g["fov"] = N("MoGeGeometryToFOV", moge_geometry=["geo", 0], axis="horizontal", unit="degrees")
        g["cond"] = N("Pixal3DConditioning", clip_vision_model=["clip", 0], image=["crop", 0], camera_angle_x=["fov", 0])
    P_, Q = ["cond", 0], ["cond", 1]
    g |= {"k0": ks(["m1", 0], P_, Q, ["l0", 0], 12, 7.5, sd=14), "vox": N("VaeDecodeStructureTrellis2", samples=["k0", 0], vae=["sv", 0], resolution="32"),
          "s1": N("Trellis2ShapeStage", positive=P_, negative=Q, voxel=["vox", 0]), "k1": ks(["m2", 0], ["s1", 0], ["s1", 1], ["s1", 2], 20, 7.5),
          "s2": N("Trellis2UpsampleStage", positive=["s1", 0], negative=["s1", 1], shape_latent=["k1", 0], vae=["sv", 0], target_resolution=j.get("res", 1024)),
          "k2": ks(["m2", 0], ["s2", 0], ["s2", 1], ["s2", 2], 12, 7.5, "simple"), "mesh": N("VaeDecodeShapeTrellis", samples=["k2", 0], vae=["sv", 0]),
          "s3": N("Trellis2TextureStage", positive=["s2", 0], negative=["s2", 1], shape_latent=["k2", 0]), "k3": ks(["u", 0], ["s3", 0], ["s3", 1], ["s3", 2], 12, 1.0, sd=1),
          "col": N("VaeDecodeTextureTrellis", samples=["k3", 0], vae=["tv", 0], shape_subdivides=["mesh", 1]),
          "rem": {"class_type": "RemeshMesh", "inputs": {"mesh": ["mesh", 0], "resolution": 768, "sign_mode": "solid", **REMESH, "band": 1.0, "project_back": 0.0, "fix_poles": False,
                                                         "smooth_iters": j.get("smooth", 4), "drop_small_components": .01, "precluster_max_verts": 20000000}},
          "dec": N("DecimateMesh", mesh=["rem", 0], target_face_count=j.get("faces", 12000), placement_mode="midpoint"), "smo": N("MeshSmoothNormals", mesh=["dec", 0], crease_angle=float(j.get("crease", 60))),
          "uv": N("UnwrapMesh", mesh=["smo", 0], segmenter="pec", resolution=tex, padding=2, weld_distance=.0002),
          "bk": N("BakeTextureFromVoxel", mesh=["uv", 0], voxel_colors=["col", 0], texture_size=tex, reference_mesh=["mesh", 0]),
          "ao": N("BakeAmbientOcclusion", low_poly=["uv", 0], high_poly=["rem", 0], resolution=1024, samples=64, max_distance=.7, strength=1.0, bias=.01),
          "nm": N("BakeNormalMapFromMesh", low_poly=["uv", 0], high_poly=["rem", 0], resolution=tex, cage_distance=.05, ignore_backfaces=True),
          "app": N("ApplyTextureToMesh", mesh=["uv", 0], base_color=["bk", 0], metallic=["bk", 1], roughness=["bk", 2], occlusion=["ao", 0], normal_map=["nm", 0]),
          "out": N("SaveGLB", mesh=["app", 0], filename_prefix=f"project_sunset/{j['id']}")}
    if j.get("keep_high"): g["high"] = N("PaintMesh", mesh=["rem", 0], voxel_colors=["col", 0]); g["outh"] = N("SaveGLB", mesh=["high", 0], filename_prefix=f"project_sunset/{j['id']}_ham")
    return g


def main():
    kind, spec = sys.argv[1:3]; only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and not sys.argv[3].startswith("-") else None
    S = json.load(open(spec, encoding="utf-8")); ok = bad = 0
    for o in call("/api/object_info/RemeshMesh")["RemeshMesh"]["input"]["required"]["sign_mode"][1]["options"]:
        if o["key"] == "solid":
            for k, v in {**o["inputs"].get("required", {}), **o["inputs"].get("optional", {})}.items(): REMESH[f"sign_mode.{k}"] = v[1].get("default")
    try:
        for j in S["jobs"]:
            if only and j["id"] not in only: continue
            j = {**S.get("defaults", {}), **j}; j["prompt"] = S.get("prefix", "") + j.get("prompt", "") + S.get("suffix", "")
            dest = os.path.join(ROOT, "SourceArt/ComfyUI", j.get("out", ""), j["id"] + ".png") if kind == "image" else os.path.join(ROOT, "SourceArt/Models/_raw", j["id"] + ".glb")
            if os.path.exists(dest) and not only and "--force" not in sys.argv: continue
            try:
                if kind == "image": o, t = run(image_graph(j)); fetch(o["o"]["images"][0], dest)
                else:
                    src = j.get("image") or f"SourceArt/ComfyUI/models/{j['id']}.png"
                    o, t = run(model_graph(j, upload(os.path.join(ROOT, src))))
                    for k, sfx in (("out", ""), ("outh", "_ham")):
                        for v in o.get(k, {}).values():
                            if isinstance(v, list) and v and isinstance(v[0], dict) and "filename" in v[0]: fetch(v[0], dest[:-4] + sfx + ".glb")
                ok += 1; print(f"OK {j['id']} {t:.0f} sn", flush=True)
            except Exception as e: bad += 1; print(f"HATA {j['id']}: {type(e).__name__} {e}", flush=True)
    finally: free()
    print(f"bitti: {ok} tamam, {bad} hata"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
