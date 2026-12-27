"""Pictures for the people: dresses a rendered body in exactly the same pose with FLUX.2 klein 9B (edit), or makes plain pictures.
  python Tools/art/people/dress.py <jobs.json> [only,ids] [--force]
job: {"id", "image": "<path of the body picture>", "prompt", "seed", "size": [w, h], "steps", "cfg"} -> SourceArt/ComfyUI/people/<id>.png
Always through Tools/heavy.py. Uses Tools/art/comfy.py for the connection."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comfy
from comfy import N


def edit_graph(j, img):
    w, h = j.get("size", [1024, 1024]); fast = j.get("fast", True); seed = j.get("seed", random.Random(j["id"]).randrange(2**48))
    g = {"u": N("UNETLoader", unet_name="flux-2-klein-base-9b_int8_convrot.safetensors", weight_dtype="default"),
         "c": N("CLIPLoader", clip_name="qwen3vl_8b_int8_convrot.safetensors", type="flux2", device="default"), "v": N("VAELoader", vae_name="flux2-vae.safetensors"),
         "p": N("CLIPTextEncode", clip=["c", 0], text=j["prompt"]), "n": N("CLIPTextEncode", clip=["c", 0], text=""), "l": N("EmptyFlux2LatentImage", width=w, height=h, batch_size=1)}
    m = ["u", 0]
    if fast: g["lo"] = N("LoraLoaderModelOnly", model=m, lora_name="flux-2-klein-9b_distill_lora_avg_rank_345_bf16.safetensors", strength_model=1.0); m = ["lo", 0]
    pos, neg = ["p", 0], ["n", 0]
    for i, im in enumerate(img):
        g[f"i{i}"] = N("LoadImage", image=im); g[f"s{i}"] = N("ImageScale", image=[f"i{i}", 0], upscale_method="lanczos", width=w, height=h, crop="disabled")
        g[f"e{i}"] = N("VAEEncode", pixels=[f"s{i}", 0], vae=["v", 0])
        g[f"rp{i}"] = N("ReferenceLatent", conditioning=pos, latent=[f"e{i}", 0]); g[f"rn{i}"] = N("ReferenceLatent", conditioning=neg, latent=[f"e{i}", 0]); pos, neg = [f"rp{i}", 0], [f"rn{i}", 0]
    g |= {"g": N("CFGGuider", model=m, positive=pos, negative=neg, cfg=j.get("cfg", 1.0 if fast else 4.0)), "ss": N("KSamplerSelect", sampler_name="euler"),
          "sc": N("Flux2Scheduler", steps=j.get("steps", 6 if fast else 24), width=w, height=h), "r": N("RandomNoise", noise_seed=seed),
          "k": N("SamplerCustomAdvanced", noise=["r", 0], guider=["g", 0], sampler=["ss", 0], sigmas=["sc", 0], latent_image=["l", 0]),
          "d": N("VAEDecode", samples=["k", 0], vae=["v", 0]), "o": N("PreviewImage", images=["d", 0])}
    return g


def main():
    S = json.load(open(sys.argv[1], encoding="utf-8")); only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else None; bad = 0
    try:
        for j in S["jobs"]:
            if only and j["id"] not in only: continue
            j = {**S.get("defaults", {}), **j}; j["prompt"] = S.get("prefix", "") + j["prompt"] + S.get("suffix", ""); dest = os.path.join(comfy.ROOT, "SourceArt/ComfyUI/people", j["id"] + ".png")
            if os.path.exists(dest) and "--force" not in sys.argv: continue
            try:
                im = j["image"] if isinstance(j["image"], list) else [j["image"]]
                o, t = comfy.run(edit_graph(j, [comfy.upload(os.path.join(comfy.ROOT, x)) for x in im])); comfy.fetch(o["o"]["images"][0], dest); print(f"OK {j['id']} {t:.0f} sn", flush=True)
            except Exception as e: bad += 1; print(f"HATA {j['id']}: {e}", flush=True)
    finally: comfy.free()
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
