"""Vault_Low and Climb_High against their walls: deepest skin point inside the wall per frame (> 2 cm), old and new; and how far the holding hands are from the place where the first version had them"""
from hands import *; from pops import read; from view import body, skin
b = body()
for n, H, D, holds in (("Vault_Low", 90, 30, (("r", .27, .50),)), ("Climb_High", 180, 200, (("l", .42, 1.2), ("r", .42, 1.2)))):
    ref = None
    for d in (OUT, KIM):
        h, P, Q = read(d + f"clips/A_{n}.anim.gz"); r = h["start"]; q = euler(0., 0., r[3]); P, Q = P.copy(), Q.copy(); P[:, 0] = qv(q, P[:, 0]) + np.array(r[:3]); Q[:, 0] = qm(np.broadcast_to(q, Q[:, 0].shape), Q[:, 0]); gp, gq = fk(P, Q); out = []
        for f in range(len(P)): v = skin(b, gp[f], gq[f]); k = np.minimum(np.minimum(v[:, 1], D - v[:, 1]), H - v[:, 2]); j = k.argmax(); out += [(round(f / 30, 2), round(float(k[j]), 1), NAMES[b["wi"][j, 0]])] if k[j] > 2 else []
        print(n, "old" if d == OUT else "new", "inside:", out); ref = gp if ref is None else ref
        if d == KIM: print("   hand error cm:", {s: round(float(np.linalg.norm(gp[int(a * 30):int(e * 30) + 1, HA[s]] - ref[int(a * 30):int(e * 30) + 1, HA[s]], axis=1).max()), 1) for s, a, e in holds})
