"""Do the car clips clear the car? seat space (x = left of the seat, y = front): roof 131 cm over x -48..58, y -45..40; sill about 34 cm high at x 52..74. usage: carcheck.py in|out [set]"""
from hands import *; from pops import read; from view import body, skin
_b = body(); _pick = np.arange(0, len(_b["v"]), 5); SUB = dict(_b, v=_b["v"][_pick], wi=_b["wi"][_pick], w=_b["w"][_pick]); _HI = np.array([NAMES[i] in ("head", "neck_02", "neck_01", "spine_05", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r") for i in SUB["wi"][:, 0]])
def check(P, Q, start):
    P, Q = P.copy(), Q.copy(); q = euler(0., 0., start[3]); P[:, 0] = qv(q, P[:, 0]) + np.array(start[:3]); Q[:, 0] = qm(np.broadcast_to(q, Q[:, 0].shape), Q[:, 0]); gp, gq = fk(P, Q); roof, wr, sill = 0, 0, {}
    for f in range(len(P)):
        v = skin(SUB, gp[f], gq[f]); k = (v[:, 0] > -48) & (v[:, 0] < 58) & (v[:, 1] > -45) & (v[:, 1] < 40); z = float(v[k, 2].max()) if k.any() else 0
        if z > 131: roof += 1; wr = max(wr, z - 131)
        for s in "lr":
            ft = np.isin(SUB["wi"][:, 0], [FO[s], BA[s]]); u = v[ft]; k = (u[:, 0] > 52) & (u[:, 0] < 74) & (u[:, 1] > -60) & (u[:, 1] < 100)
            if k.any(): sill[s] = min(sill.get(s, 99), float(u[k, 2].min()))
    return roof, round(wr, 1), {k: round(v) for k, v in sill.items()}
if __name__ == "__main__":
    inn = sys.argv[1] == "in"; o = "Car_Enter_L" if inn else "Car_Exit_L"; h, P, Q = read(OUT + f"clips/A_{o}.anim.gz"); L = len(P); print("old", check(P, Q, h["start"])); T = []; q = euler(0., 0., h["start"][3])
    for j in ("carin_k6", "carin_k5", "carin_k4", "carin_k8") if inn else ("carout_k6", "carout_k4", "carout_k5", "carout_k8"):
        if not os.path.exists(f"{RAW}gen/b/{j}.npz"): continue
        for i in range(10): m = Mo.load(j, i, False, "b"); c = solve(m, "x", dz=1.5); r = check(c.P, c.Q, h["start"]); T.append((r[1] * 2 + r[0] + sum(max(0, 30 - x) for x in r[2].values()), j, i, r, report(c)["jerk"]))
    T.sort(key=lambda t: t[0]); [print(round(t[0]), *t[1:]) for t in T[:10]]
