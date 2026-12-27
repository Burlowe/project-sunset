"""Prepares GLB files for the import (called by import_models.py, needs numpy).   $PY prep_glb.py <list.json>   list: [[source.glb, target folder, name, collision, wind], ...]
One file per mesh object: <target>/<name><suffix>.glb (suffix: "" or "__glass" as in the kit, or the object name when a file holds more objects). For window glass it adds
TEXCOORD_1 = metres from the lower left corner of the pane (seen from outside), TEXCOORD_2 = width and height of the pane, TEXCOORD_3 = (random number, 0).
Neighbouring faces that share an edge and turn less than 40 degrees are one pane, so ribbon windows around a corner are one pane too. Embedded pictures (AI made props) are written beside it."""
import json, os, struct, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/")
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def load(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); return j, b[20 + n + 8:]


def acc(j, B, i):
    a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t, c = CT[a["componentType"]], NC[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", 0); w = t().itemsize * c
    if s and s != w: r = np.frombuffer(B, np.uint8, s * (a["count"] - 1) + w, o); return np.lib.stride_tricks.as_strided(r, (a["count"], w), (s, 1)).copy().view(t).reshape(a["count"], c)
    return np.frombuffer(B, t, a["count"] * c, o).reshape(a["count"], c).copy()


def panes(P, N, I):
    """glTF space: Y up. Returns the three uv sets, one value per corner of every triangle."""
    T = I.reshape(-1, 3); nt = len(T); key = np.unique(np.round(P * 1000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); W = key[T]; X = P[T]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    edges = {}; [edges.setdefault((min(a, b), max(a, b)), []).append(t) for t, w in enumerate(W.tolist()) for a, b in ((w[0], w[1]), (w[1], w[2]), (w[2], w[0]))]; near = [[] for _ in range(nt)]
    for e, L in edges.items():
        for a in L:
            for b in L:
                if a != b and n[a] @ n[b] > .766: near[a].append(b)
    U = np.zeros((nt, 3, 2), np.float32); S = np.zeros((nt, 3, 2), np.float32); R = np.zeros((nt, 3, 2), np.float32); seen = np.zeros(nt, bool); count = 0
    for s in range(nt):
        if seen[s]: continue
        seen[s] = True; todo, comp = [s], []; at = {}
        while todo:
            t = todo.pop(0); comp.append(t); h = np.array([n[t][2], 0, -n[t][0]]); l = np.linalg.norm(h); r = h / l if l > .05 else np.array([1., 0, 0])                      # to the right for somebody who looks at the pane from outside (glTF: up x normal)
            loc = X[t] @ r; known = [k for k in range(3) if W[t][k] in at]; off = np.mean([at[W[t][k]] - loc[k] for k in known]) if known else 0.0
            for k in range(3): U[t, k, 0] = loc[k] + off; at.setdefault(W[t][k], loc[k] + off)
            for b in near[t]:
                if not seen[b]: seen[b] = True; todo.append(b)
        c = np.array(comp); U[c, :, 1] = X[c][:, :, 1]; lo = U[c].reshape(-1, 2).min(0); U[c] -= lo; S[c] = U[c].reshape(-1, 2).max(0); mid = X[c].reshape(-1, 3).mean(0); R[c, :, 0] = np.round(abs(np.sin(mid @ np.array([12.9898, 78.233, 37.719])) * 43758.5453) % 1 * 250) / 250; count += 1      # steps of 1/250, so that the shader can round away the noise of interpolation
    return U, S, R, count


def colliders(prims, mats, hint, wind):
    """Simple collision as convex pieces. box: a tall thing gets its own box for the lower part, cut where it gets wide, so nobody bumps into the arm of a lamp or the cloth of a parasol.
    hull: trees only by their trunk, in slices, so that people walk under the crown; everything else one hull."""
    from scipy.spatial import ConvexHull
    P = np.concatenate([A["POSITION"][np.unique(I)] for _, A, I in prims]).astype(float); lo, hi = P.min(0), P.max(0); H = hi[1] - lo[1]; out = []
    def box(q):
        if len(q) < 3: return
        a, b = q.min(0), q.max(0); m = np.maximum(.03 - (b - a), 0) / 2; a, b = a - m, b + m; v = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); out.append((v, np.array([0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3])))
    def hull(q):
        try: h = ConvexHull(q)
        except Exception: return box(q)
        if len(h.vertices) > 40:                                      # few corners are enough
            d = np.array([[np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)] for e in np.radians([-75, -40, -10, 20, 50, 80]) for a in np.radians(np.arange(0, 360, 60) + e * 9)]); h = ConvexHull(q := q[np.unique((q @ d.T).argmax(0))])
        k = np.unique(h.simplices, return_inverse=True); v = q[k[0]]; f = k[1].reshape(-1, 3); c = v.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); flip = ((v[f[:, 0]] - c) * n).sum(1) < 0; f[flip] = f[flip][:, ::-1]; out.append((v, f.reshape(-1)))
    if hint == "hull" and wind:
        B = [A["POSITION"][np.unique(I)] for m, A, I in prims if mats[m]["name"].startswith(("Bark", "Palm_", "Pr_Bark"))]; B = np.concatenate(B).astype(float) if B else P; top = min(9.0, hi[1])
        for a, b in ((0, 1.1), (1.1, 2.3), (2.3, 4.2), (4.2, 6.4), (6.4, 9.0)):
            q = B[(B[:, 1] >= a - .15) & (B[:, 1] <= b + .15)]
            if a >= top or len(q) < 6: continue
            c = np.median(q, 0); r = np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]); q = q[r <= max(.12, np.percentile(r, 70) * 1.6)] if a > 1 else q
            if len(q) > 5: hull(q)
    elif hint == "hull": hull(P)
    elif H > 1.8:                                                     # a post that carries something wider: cut where it gets wide
        E = np.linspace(lo[1], hi[1], 25); w = np.array([max(0, *(np.ptp(q[:, [0, 2]], 0))) if len(q := P[(P[:, 1] >= a - .02) & (P[:, 1] <= b + .02)]) else 0 for a, b in zip(E, E[1:])]); w = np.where(w == 0, np.nan, w); cut = next((E[k] for k in range(6, 24) if E[k] - lo[1] > 1.1 and w[k] > max(.45, 1.8 * np.nanmedian(w[2:k]))), None)
        if cut is None: box(P)
        else: box(P[P[:, 1] < cut + .02]); box(P[P[:, 1] >= cut - .02])
    else: box(P)
    return out


def write(path, name, prims, mats, solid=()):
    """prims: [(material, dict attr -> array, index array)]"""
    J = dict(asset=dict(version="2.0", generator="Project Sunset prep_glb"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], meshes=[dict(name=name, primitives=[])], materials=mats, accessors=[], bufferViews=[], buffers=[]); out = bytearray()
    def put(a, target, typ):
        a = np.ascontiguousarray(a); out.extend(b"\0" * (-len(out) % 4)); J["bufferViews"].append(dict(buffer=0, byteOffset=len(out), byteLength=a.nbytes, target=target)); out.extend(a.tobytes()); d = dict(bufferView=len(J["bufferViews"]) - 1, componentType={np.dtype(v): k for k, v in CT.items()}[a.dtype], count=len(a), type=typ)
        if a.dtype != np.float32 and typ in ("VEC4", "VEC3"): d["normalized"] = True
        if typ == "VEC3" and target == 34962 and a.dtype == np.float32: d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        J["accessors"].append(d); return len(J["accessors"]) - 1
    for m, A, I in prims: J["meshes"][0]["primitives"].append(dict(attributes={k: put(v, 34962, {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]]) for k, v in A.items()}, indices=put(I.reshape(-1).astype(np.uint32), 34963, "SCALAR"), material=m))
    for i, (v, f) in enumerate(solid): J["nodes"].append(dict(mesh=i + 1, name=f"UCX_{name}_{i:02d}")); J["scenes"][0]["nodes"].append(i + 1); J["meshes"].append(dict(name=f"UCX_{name}_{i:02d}", primitives=[dict(attributes=dict(POSITION=put(v.astype(np.float32), 34962, "VEC3")), indices=put(np.asarray(f).reshape(-1).astype(np.uint32), 34963, "SCALAR"))]))
    J["buffers"] = [dict(byteLength=len(out))]; j = json.dumps(J, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); out += b"\0" * (-len(out) % 4); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(out)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(out), 0x004E4942) + out)


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); KIND = {}
    import glob
    for p in [ROOT + "/Tools/art/materials.json"] + sorted(glob.glob(ROOT + "/Tools/art/materials/*.json")): KIND.update({k: v.get("kind", "surface") for k, v in json.load(open(p, encoding="utf-8")).items() if k[0] != "_"})
    done = []
    for src, target, name, hint, wind in json.load(open(sys.argv[1], encoding="utf-8")):
        try:
            j, B = load(src); objs = [n for n in j["nodes"] if "mesh" in n]; stem = os.path.splitext(os.path.basename(src))[0]; mats = [dict(name=m.get("name", f"slot{i}")) for i, m in enumerate(j.get("materials", []))] or [dict(name="Trim_Grey")]; pics = {}
            for i, m in enumerate(j.get("materials", [])):                                                       # pictures inside the file: props made by the AI model
                q = m.get("pbrMetallicRoughness", {}); W = dict(D=q.get("baseColorTexture"), ORM=q.get("metallicRoughnessTexture"), N=m.get("normalTexture"), AO=m.get("occlusionTexture"))
                for k, t in W.items():
                    if t:
                        im = j["images"][j["textures"][t["index"]]["source"]]
                        if "bufferView" in im: v = j["bufferViews"][im["bufferView"]]; f = f"{target}/{name}_{k}." + im["mimeType"].split("/")[1].replace("jpeg", "jpg"); os.makedirs(target, exist_ok=True); open(f, "wb").write(B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]); pics[k] = f
            if pics: pics = pictures(pics, target, name)
            for o in objs:
                sfx = o["name"][len(stem):] if o["name"].startswith(stem) else "_" + o["name"]; sfx = "" if len(objs) == 1 and not sfx.startswith("__") else sfx; prims = []; np_ = 0; M = np.array(o["matrix"], float).reshape(4, 4).T if "matrix" in o else trs(o)
                for p in j["meshes"][o["mesh"]]["primitives"]:
                    A = {k: acc(j, B, i) for k, i in p["attributes"].items() if not k.startswith(("JOINTS", "WEIGHTS"))}; I = acc(j, B, p["indices"]).reshape(-1).astype(np.int64) if "indices" in p else np.arange(len(A["POSITION"])); m = p.get("material", 0)
                    if not np.allclose(M, np.eye(4)): A["POSITION"] = (A["POSITION"] @ M[:3, :3].T + M[:3, 3]).astype(np.float32); q = A["NORMAL"] @ np.linalg.inv(M[:3, :3]); A["NORMAL"] = (q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9)).astype(np.float32); I = I.reshape(-1, 3)[:, ::-1].reshape(-1) if np.linalg.det(M[:3, :3]) < 0 else I
                    A = {k: v for k, v in A.items() if k in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0", "TANGENT") and not (k == "TANGENT")}
                    if KIND.get(mats[m]["name"]) in ("glass_window", "glass_tower"):
                        U, S, R, c = panes(A["POSITION"].astype(float), A["NORMAL"], I); np_ += c; A = {k: v[I] for k, v in A.items()}; A.update(TEXCOORD_1=U.reshape(-1, 2), TEXCOORD_2=S.reshape(-1, 2), TEXCOORD_3=R.reshape(-1, 2)); I = np.arange(len(I))
                    prims.append((m, A, I))
                used = sorted({m for m, _, _ in prims}); prims = [(used.index(m), A, I) for m, A, I in prims]; f = f"{target}/{name}{sfx}.glb"; mm = [mats[m] for m in used]; write(f, name + sfx, prims, mm, colliders(prims, mm, hint, wind) if hint in ("box", "hull") and sfx != "__glass" else ()); done.append(dict(src=src, file=f, asset=name + sfx, slots=[mats[m]["name"] for m in used], tris=int(sum(len(I) for _, _, I in prims) // 3), panes=np_, pics=pics))
        except Exception as e: done.append(dict(src=src, error=f"{type(e).__name__}: {e}"))
    json.dump(done, open(sys.argv[1] + ".out", "w"), indent=0); print(len(done), "meshes")


def trs(o):
    x, y, z, w = o.get("rotation", (0, 0, 0, 1)); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M = np.eye(4); M[:3, :3] = R * np.array(o.get("scale", (1, 1, 1))); M[:3, 3] = o.get("translation", (0, 0, 0)); return M


def pictures(p, target, name):
    """-> <name>_D.png (sRGB), _N.png (DirectX), _ORM.png (R occlusion, G roughness, B metal), power of two."""
    from PIL import Image
    out = {}; op = lambda f, m="RGB": Image.open(f).convert(m); pot = lambda im: im.resize([min(2048, 1 << round(np.log2(s))) for s in im.size], Image.LANCZOS) if any(s & (s - 1) or s > 2048 for s in im.size) else im
    if "D" in p: im = pot(op(p["D"])); im.putalpha(128); out["D"] = f"{target}/{name}_D.png"; im.save(out["D"])
    if "N" in p: a = np.asarray(pot(op(p["N"]))).copy(); a[..., 1] = 255 - a[..., 1]; out["N"] = f"{target}/{name}_N.png"; Image.fromarray(a).save(out["N"])
    if "ORM" in p or "AO" in p:
        o = np.asarray(pot(op(p["ORM"])) if "ORM" in p else Image.new("RGB", (1024, 1024), (255, 180, 0))).copy(); o[..., 0] = np.asarray(op(p["AO"]).resize(o.shape[1::-1], Image.LANCZOS))[..., 0] if "AO" in p else 255; out["ORM"] = f"{target}/{name}_ORM.png"; Image.fromarray(o).save(out["ORM"])
    return out


if __name__ == "__main__": main()
