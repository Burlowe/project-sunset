"""Kimodo turn 2.. (kimodo's own Python, through run_kimodo.sh): generates motions from the stored prompt vectors, without the text encoder.
usage: gen.py <set> ...      reads  _raw/jobs/<set>.json (+ <set>.npz with constraint arrays), writes  _raw/gen/<set>/<job>.npz  (joints and rotations of the 30 joint SOMA skeleton, all samples)
Job: {id, emb: "family/n", frames, n: samples, seed, cfg: [text, constraint], steps, cons: [{type: root2d|fullbody|end-effector, key: name in the npz, joints: [..]}]}"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "../../../SourceArt/Animations/kimodo/_raw"); LIMIT = min(float(os.environ.get("KIMODO_STOP", 840)), 850.)       # the queue stops every turn after 900 s: nothing is started that would not be finished by LIMIT
import numpy as np, torch


class Stored:
    """stands in for the text encoder: looks the vectors up"""
    def __init__(s):
        s.d = {}
        for f in os.listdir(RAW + "/emb"): z = np.load(f"{RAW}/emb/{f}"); s.d[str(z["text"])] = torch.tensor(z["v"])
    def __call__(s, texts): v = torch.stack([s.d[t] for t in texts]); return v.to("cuda"), [1] * len(texts)
    def to(s, *a): return s
    def eval(s): return s


def constraints(sk, job, Z):
    from kimodo.constraints import EndEffectorConstraintSet, FullBodyConstraintSet, Root2DConstraintSet
    out = []; T = lambda k: torch.tensor(Z[k], dtype=torch.float32, device="cuda")
    for c in job.get("cons", []):
        k = c["key"]; fr = torch.tensor(Z[k + ".f"].astype(np.int64)).to("cuda")
        if c["type"] == "root2d": out.append(Root2DConstraintSet(sk, fr, T(k + ".root"), global_root_heading=T(k + ".head") if k + ".head" in Z else None)); continue
        a = (sk, fr, T(k + ".pos"), T(k + ".rot"), T(k + ".root") if k + ".root" in Z else None); out.append(FullBodyConstraintSet(*a) if c["type"] == "fullbody" else EndEffectorConstraintSet(*a, joint_names=c["joints"]))
    return out


MODEL = []; BATCH = int(os.environ.get("KIMODO_BATCH", 12)); RATE = [1.3e-4]      # RATE: measured seconds per sample, frame and step


def main(name, t0=None):
    t0 = t0 or time.time(); from kimodo import load_model; from kimodo.postprocess import post_process_motion; from kimodo.sanitize import sanitize_text; from kimodo.tools import seed_everything; from prompts import P
    J = json.load(open(f"{RAW}/jobs/{name}.json")); z = f"{RAW}/jobs/{name}.npz"; Z = dict(np.load(z)) if os.path.exists(z) else {}; out = f"{RAW}/gen/{name}"; os.makedirs(out, exist_ok=True)
    J = [j for j in J if not os.path.exists(f"{out}/{j['id']}.npz")]; print("jobs:", len(J), flush=True)
    if not J: return
    have = set(os.listdir(RAW + "/emb")); MODEL[:] = MODEL or [load_model("Kimodo-SOMA-RP-v1.2", device="cuda", text_encoder=Stored())]; model = MODEL[0]; sk = model.skeleton; print(f"model ready {time.time() - t0:.0f} s, GPU {torch.cuda.memory_allocated() / 2**30:.1f} GB", flush=True)
    J = [dict(j, emb=j["emb"][0] if isinstance(j["emb"], list) else j["emb"]) for j in J]; bad = [j for j in J if j["emb"].replace("/", "_") + ".npz" not in have]; [print("  no vector yet for", j["id"]) for j in bad]; J = [j for j in J if j not in bad]
    # samples of several jobs go through the model together (same guidance and number of steps); every sample keeps its own length and constraints
    G, cur = [], []
    for j in J:
        if cur and (sum(x["n"] for x in cur) + j["n"] > BATCH or (j.get("cfg"), j.get("steps")) != (cur[0].get("cfg"), cur[0].get("steps")) or max(x["frames"] for x in cur + [j]) > 1.6 * min(x["frames"] for x in cur + [j])): G.append(cur); cur = []
        cur.append(j)
    G += [cur] if cur else []
    total = len(J); done = 0; print(f"{total} jobs in {len(G)} batches", flush=True)
    for g in G:
        need = sum(x["n"] for x in g) * max(x["frames"] for x in g) * g[0].get("steps", 100) * RATE[0] * 1.2 + 6
        if time.time() - t0 + need > LIMIT: print(f"  {time.time() - t0:.0f} s: no time for {' '.join(j['id'] for j in g)} (needs {need:.0f} s), left for the next turn", flush=True); continue
        t1 = time.time()
        try:
            seed_everything(g[0].get("seed", 1)); tx, fr, co = [], [], []
            for j in g: j["_t"] = sanitize_text(P[j["emb"].split("/")[0]][int(j["emb"].split("/")[1])]); j["_c"] = constraints(sk, j, Z); tx += [j["_t"]] * j["n"]; fr += [j["frames"]] * j["n"]; co += [j["_c"]] * j["n"]
            o = model(tx, fr, num_denoising_steps=g[0].get("steps", 100), cfg_weight=g[0].get("cfg", [2., 2.]), constraint_lst=co if any(co) else [], progress_bar=lambda x: x); t2 = time.time(); i = 0; RATE[0] = (t2 - t1) / (len(tx) * max(fr) * g[0].get("steps", 100))
            for j in g:
                n, T, q = j["n"], j["frames"], slice(i, i + j["n"]); i += n; L = sk.from_SOMASkeleton77(o["local_rot_mats"][q, :T].reshape(-1, 77, 3, 3)).reshape(n, T, 30, 3, 3); rp = o["root_positions"][q, :T]; fc = o["foot_contacts"][q, :T][..., [0, 1, 3, 4]].float(); R, X, _ = sk.fk(L.reshape(-1, 30, 3, 3), rp.reshape(-1, 3)); res = dict(pos=X.reshape(n, T, 30, 3), rot=R.reshape(n, T, 30, 3, 3), con=fc)
                if j.get("post", True): p = post_process_motion(L, rp, fc, sk, [j["_c"]] * n if j["_c"] else None, root_margin=j.get("margin", .04)); res["ppos"] = p["posed_joints"]; res["prot"] = p["global_rot_mats"]
                np.savez_compressed(f"{out}/{j['id']}.part.npz", **{k: v.detach().cpu().numpy().astype(np.float32) for k, v in res.items()}, meta=json.dumps(dict({k: v for k, v in j.items() if k[0] != "_"}, text=[j["_t"]]))); os.replace(f"{out}/{j['id']}.part.npz", f"{out}/{j['id']}.npz"); done += 1
            print(f"  {time.time() - t0:.0f} s: {done}/{total} {' '.join(j['id'] for j in g)}: {len(tx)} samples, model {t2 - t1:.1f} s, rest {time.time() - t2:.1f} s, on disk", flush=True)
        except Exception as e: import traceback; print("  FAILED", [j["id"] for j in g], repr(e)); traceback.print_exc()
    print(f"gen done {time.time() - t0:.0f} s, peak GPU {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)


if __name__ == "__main__": sys.path.insert(0, HERE); T0 = time.time(); [main(x, T0) for x in sys.argv[1:]]
