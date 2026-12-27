"""Kimodo turn 1 (kimodo's own Python, through run_kimodo.sh): encodes all prompts of prompts.py with the local text encoder (layer by layer, 4 GB RAM; with KIMODO_BIG=1 the original way, 16 GB) and stores the vectors in SourceArt/Animations/kimodo/_raw/emb/<family>_<n>.npy.
Then it lets go of the encoder and, with the time that is left, runs the jobs file given as argument (gen.py)."""
import gc, os, sys, time
T0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
from prompts import KEYS
from kimodo.sanitize import sanitize_text
E = os.path.join(HERE, "../../../SourceArt/Animations/kimodo/_raw/emb"); os.makedirs(E, exist_ok=True)
LIMIT = float(os.environ.get("KIMODO_LIMIT", 760))                       # leave time for the test clips inside the 900 s of the queue


def todo():
    out = []
    for k, t in KEYS:
        f = os.path.join(E, k.replace("/", "_") + ".npz")
        if not (os.path.exists(f) and str(np.load(f)["text"]) == sanitize_text(t)): out.append((f, sanitize_text(t)))
    return out


if __name__ == "__main__":
    L = todo(); print("prompts to encode:", len(L), flush=True)
    if L and "KIMODO_BIG" not in os.environ:                              # the light way: layer by layer, see encode_light.py
        import encode_light
        k = 48                                                               # groups of 48 prompts (about 80 s each) are written as soon as they are ready; the next turn goes on where this one stopped
        for a in range(0, len(L), k):
            if a and (time.time() - T0) / a * k + time.time() - T0 > LIMIT: print("time is up,", len(L) - a, "prompts left"); break
            for (f, t), v in zip(L[a:a + k], encode_light.encode([t for _, t in L[a:a + k]])): np.savez(f, v=v.numpy(), text=t)
            print(f"{min(a + k, len(L))}/{len(L)} prompts on disk {time.time() - T0:.0f} s", flush=True)
    elif L:
        from kimodo.model import LLM2VecEncoder
        torch.set_num_threads(max(1, (os.cpu_count() or 8) // 2)); enc = LLM2VecEncoder("McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp", "McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp-supervised", "bfloat16", 4096, "cpu"); print(f"encoder ready {time.time() - T0:.0f} s", flush=True)
        for n, (f, t) in enumerate(L):
            if time.time() - T0 > LIMIT: print("time is up,", len(L) - n, "prompts left"); break
            v, _ = enc([t]); np.savez(f, v=v.float().cpu().numpy()[0], text=t)
            if n % 10 == 0: print(f"  {n} {time.time() - T0:.0f} s {tuple(v.shape)} {t}", flush=True)
        del enc; gc.collect()
    print(f"encoding done {time.time() - T0:.0f} s, left {len(todo())}", flush=True)
    import gen; [gen.main(x, T0) for x in sys.argv[1:]]
