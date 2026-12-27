"""How well samples fit the contacts of an old clip: fitscore.py <set> <old clip> <offset> <job,job> ; windows are written below"""
from hands import *; from pops import read
WIN = {"Vault_Low": dict(hand_r=(.25, .50), foot_r=(.82, .95)), "Climb_High": dict(hand_l=(.42, 1.2), hand_r=(.42, 1.2), foot_l=(1.36, 1.9), foot_r=(1.72, 2.)), "Car_Enter_L": dict(hand_l=(.30, .55), foot_l=(0, 1.5), foot_r=(1.6, 2.5), pelvis=(2.0, 2.6)), "Car_Exit_L": dict(pelvis=(0, .3), foot_l=(.95, 1.3), foot_r=(1.6, 2.3), hand_l=(1.75, 2.05))}
s, o, off, jobs = sys.argv[1:5]; off = int(off); h, P0, Q0 = read(OUT + f"clips/A_{o}.anim.gz"); g0, _ = fk(P0, Q0); L = len(P0); sh = -8 * off if o == "Vault_Low" else 0; T = []
for j in jobs.split(","):
    for i in range(len(np.load(f"{RAW}gen/{s}/{j}.npz")["pos"])):
        m = Mo.load(j, i, False, s).shift(A(0, sh, 0)).cut(off, off + L); c = solve(m, "x", dz=1.5); g, _ = fk(c.P, c.Q); r = report(c); d = {}
        for b, (a, e) in WIN[o].items(): f = slice(int(a * 30), int(e * 30) + 1); d[b] = float(np.linalg.norm(g[f, IX[b]] - g0[f, IX[b]], axis=1).mean())
        d["pelvis_all"] = float(np.linalg.norm(g[:, 1] - g0[:, 1], axis=1).mean()); T.append((sum(d.values()), j, i, {k: round(v, 1) for k, v in d.items()}, r["slip"], r["jerk"]))
T.sort(key=lambda t: t[0]); [print(f"{t[1]} #{t[2]} {t[0]:.0f}", *t[3:]) for t in T[:16]]
