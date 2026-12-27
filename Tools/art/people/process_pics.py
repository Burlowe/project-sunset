"""Process pictures for the video: body -> clothing picture (front, back) -> raw 3D -> finished person.   python process_pics.py <id>[,<id>]   -> Video_Materials/04_comfyui/people_<id>.png"""
import os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fit import RAW, ROOT, cast, hexc, load_cloth; from ras import view, wr, rd
VM = ROOT + "../Video_Materials/04_comfyui/"; H = 1080
for i in sys.argv[1].split(","):
    c = cast(i); crop = lambda im: cv2.resize(im[60:1536, 300:1236], (int(H * 936 / 1476), H), interpolation=cv2.INTER_AREA); P = [crop(rd(ROOT + f"ComfyUI/people/body/{c['preset']}_front.png")), crop(rd(ROOT + f"ComfyUI/people/{i}.png")), crop(rd(ROOT + f"ComfyUI/people/{i}_back.png"))]; w = P[0].shape[1]
    mid = lambda im: im[:, (im.shape[1] - w) // 2:(im.shape[1] + w) // 2]; V, F, UV, bc, _, _ = load_cloth(i); V = np.c_[V[:, 0], -V[:, 2], V[:, 1]]; P.append(mid(view([dict(V=V, F=F, UV=UV, tex=bc)], -30, H, (0, 0, 0), .98, bg=(186, 186, 190))))
    o = np.load(RAW + f"fit/{i}.npz"); t = lambda n: cv2.imdecode(np.fromfile(ROOT + f"Characters/Textures/{i}_{n}.png", np.uint8), cv2.IMREAD_UNCHANGED); A = t("Hair_A"); tint = np.clip(hexc(c["hc"]) * (.55 + .9 * A[..., :1].astype(np.float32) / 255) * np.where(A[..., 2:3] < 8, .15, 1), 0, 255).astype(np.uint8)
    q = [dict(V=o["Cloth_V"], F=o["Cloth_F"], UV=o["Cloth_UV"], tex=t("Cloth_C")), dict(V=o["L0_Skin_V"], F=o["L0_Skin_F"], UV=o["L0_Skin_UV"], N=o["L0_Skin_N"], tex=t("Skin_C"))] + ([dict(V=o["L0_Hair_V"], F=o["L0_Hair_F"], UV=o["L0_Hair_UV"], N=o["L0_Hair_N"], tex=tint, alpha=A[..., 3].astype(np.float32) / 255, cut=.25)] if "L0_Hair_V" in o.files else [])
    for y in (-30, 180): P.append(mid(view(q, y, H, (0, 0, c["h"] / 2), c["h"] * 1.1, bg=(186, 186, 190))))
    wr(VM + f"people_{i}.png", np.hstack(P[1:])); print("OK", i)
