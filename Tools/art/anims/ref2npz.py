"""Turns the JSON files of export_ref.py into small npz files (faster to load)."""
import glob, json, os, numpy as np
D = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))) + "/SourceArt/Animations/ref"
sk = json.load(open(D + "/skeleton.json"))
for f in glob.glob(D + "/*.json"):
    n = os.path.basename(f)[:-5]; j = json.load(open(f))
    if n == "skeleton": continue
    if n.startswith("SKM"):
        W = np.zeros((len(j["v"]), 8), np.float32); I = np.zeros((len(j["v"]), 8), np.int32)
        for a, w in enumerate(j["w"]):
            for b, (i, x) in enumerate(sorted(w, key=lambda q: -q[1])[:8]): I[a, b] = i; W[a, b] = x
        W /= np.maximum(W.sum(1, keepdims=True), 1e-6); B = j["bones"]
        np.savez_compressed(D + f"/{n}.npz", v=np.array(j["v"], np.float32), t=np.array(j["t"], np.int32), wi=I, w=W, names=np.array([b[0] for b in B]), index=np.array([b[1] for b in B]), parent=np.array([b[2] for b in B]), local=np.array([b[3] for b in B], np.float64))
    else: np.savez_compressed(D + f"/{n}.npz", names=np.array(sk["names"]), f=np.array(j["f"], np.float64), info=json.dumps(j["info"]))
print("ok", len(glob.glob(D + "/*.npz")))
