"""Pose test without Unreal: plays frames of the mannequin animations on finished people (linear skinning like in the game) and renders contact sheets.
  python pose.py <id>[,<id>]      -> _raw/fit/<id>_pose.png"""
import gzip, json, os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fit import RAW, ROOT, cast, hexc; from ras import view, wr, vnormals
A = ROOT + "Animations/"; SK = json.load(open(A + "ref/skeleton.json")); S = np.diag([1, -1, 1, 1.])


def mat(t):
    x, y, z, w = t[3:7]; n = (x * x + y * y + z * z + w * w)**.5; x, y, z, w = x / n, y / n, z / n, w / n; M = np.eye(4); M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; M[:3, 3] = t[:3]; return M


def clip(name):
    p = A + f"clips/{name}.anim.gz"
    if os.path.exists(p):
        with gzip.open(p) as f: n = int.from_bytes(f.read(4), "little"); h = json.loads(f.read(n)); a = np.frombuffer(f.read(), np.float32)
        return h, a
    j = json.load(open(A + f"ref/{name}.json")); return {"names": SK["names"]}, np.array(j["f"], np.float32)


def pose(D, names, par, F, fn):
    """F: local transforms of one frame by bone name. Returns skin matrices (blender space, metres)."""
    bind = {n: S @ D["bones"][k] @ S for k, n in enumerate(names)}
    for n in bind: bind[n][:3, 3] *= 100
    ref = {n: np.linalg.inv(bind[par[n]]) @ bind[n] if par[n] else bind[n] for n in names}; G = {}; man = dict(zip(SK["names"], SK["ref"]))
    for n in names:
        L = ref[n].copy()
        if n in F:
            Q = mat(F[n]); L[:3, :3] = Q[:3, :3]
            if n == "pelvis": k = ref[n][2, 3] / man["pelvis"][2]; L[:3, 3] = Q[:3, 3] * k
            if n == "root": L[:3, 3] = 0
        G[n] = G[par[n]] @ L if par[n] else L
    X = np.stack([S @ G[n] @ np.linalg.inv(bind[n]) @ S for n in names]); X[:, :3, 3] /= 100; return X


def skin(V, J, W, X): M = (X[J] * W[..., None, None]).sum(1); return np.einsum("nij,nj->ni", M[:, :3, :3], V) + M[:, :3, 3], M


def parts(i, X, L=0):
    o = np.load(RAW + f"fit/{i}.npz"); t = lambda n: cv2.imdecode(np.fromfile(ROOT + f"Characters/Textures/{i}_{n}.png", np.uint8), cv2.IMREAD_UNCHANGED); H = t("Hair_A"); hc = hexc(cast(i)["hc"]); out = []
    for k, tex in (("Cloth", t("Cloth_C")), (f"L{L}_Skin", t("Skin_C")), (f"L{L}_Hair", np.clip(hc * (.55 + .9 * H[..., :1].astype(np.float32) / 255), 0, 255).astype(np.uint8))):
        if k + "_V" not in o.files: continue
        v, _ = skin(o[k + "_V"].astype(float), o[k + "_J"], o[k + "_W"], X); d = dict(V=v, F=o[k + "_F"], UV=o[k + "_UV"], tex=tex)
        if k.endswith("Hair"): d.update(alpha=H[..., 3].astype(np.float32) / 255, cut=.25)
        out.append(d)
    return out


SHOTS = [("MF_Unarmed_Jog_Fwd", .1, 40), ("MF_Unarmed_Jog_Fwd", .6, -140), ("A_Sprint_Fwd", .3, 90), ("MF_Unarmed_Walk_Fwd", .3, 20), ("MM_Attack_01", .35, 30), ("MM_Attack_01", .35, -150), ("A_Sit_Drive", .1, 50), ("A_Sit_Bench", .3, 20), ("A_Crouch_Idle", .2, 60), ("A_HandsUp", .5, 10), ("A_Dance_01", .3, 0), ("MM_Idle", .1, 0)]
if __name__ == "__main__":
    for i in sys.argv[1].split(","):
        D = np.load(RAW + f"fit/{i}.npz"); names = [str(x) for x in D["names"]]; par = dict(zip(names, [str(x) for x in D["parents"]])); im = []; h = cast(i)["h"]
        for c, t, yaw in SHOTS:
            try: head, a = clip(c)
            except FileNotFoundError: print("no clip", c); continue
            nm = head.get("names") or head.get("bones"); a = a.reshape(-1, len(nm), a.shape[-1] if a.ndim == 3 else 7); f = a[int(t * (len(a) - 1))]; F = {n: f[k] for k, n in enumerate(nm)}; X = pose(D, names, par, F, t); P = parts(i, X); lo = P[0]["V"][:, 2].min(); u = view(P, yaw, 620, (0, 0, .92), 2.1); cv2.putText(u, f"{c} {t} low {lo * 100:.1f}cm", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (30, 30, 30), 1); im.append(u)
        while len(im) % 6: im.append(im[0] * 0)
        wr(RAW + f"fit/{i}_pose.png", np.vstack([np.hstack(im[k:k + 6]) for k in range(0, len(im), 6)])); print("OK", i)
