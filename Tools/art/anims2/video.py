"""Comparison pictures for the video: video.py -> Video_Materials/03_blender/animasyon_<nn>_<Name>.jpg   first version (written in code) on top, Kimodo below"""
import compare as C
from soma import *
from pops import read
from PIL import Image, ImageDraw, ImageFont
import cv2
V = OUT + "../../Video_Materials/03_blender/"; F = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", s)
L = [("Walk_Relaxed", "Yürüyüş", 70), ("Vault_Low", "Duvardan atlama", 90), ("Climb_High", "Tırmanma", 90), ("GetUp_Front", "Yerden kalkma", 70), ("Car_Enter_L", "Arabaya binme", 40), ("Talk_01", "Sohbet", 25), ("Dance_01", "Dans", 20), ("Lean_Wall", "Duvara yaslanma", 50)]
for k, (n, title, az) in enumerate(L, 1):
    if not os.path.exists(C.file(n, True)): print("not there", n); continue
    kw = dict(C.REG[n][1]); kw.update({"Car_Enter_L": dict(center=(72, -22, 95), height=270)}.get(n, {})); R_ = []
    for new in (False, True): h, P, Q = read(C.file(n, new)); R_.append(C.strip(h, P, Q, kw, 8, az, 7, (240, 330), ""))
    im = Image.fromarray(np.vstack([np.full((64, R_[0].shape[1], 3), 24, np.uint8), R_[0], np.full((8, R_[0].shape[1], 3), 24, np.uint8), R_[1]])[..., ::-1]); d = ImageDraw.Draw(im); d.text((18, 12), title, font=F(32), fill=(255, 255, 255)); d.text((14, 74), "ilk sürüm: kodla yazıldı", font=F(22), fill=(255, 170, 110)); d.text((14, 74 + 338), "yeni: Kimodo (yapay zekâ) + ayak kilidi", font=F(22), fill=(120, 255, 235)); im.save(V + f"animasyon_{k:02d}_{n}.jpg", quality=92); print(n)
