"""Checks the clips that touch the world: head and body against the car's roof, bodies against the vault wall and the climb wall."""
import sys, types
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); A0 = sys.argv[1:]; m = types.ModuleType("__main__"); m.__file__ = __file__; sys.modules["__main__"] = m; src = open(__file__.replace("collide.py", "clips.py"), encoding="utf-8").read(); exec(compile(src.replace('if __name__ == "__main__":', "if False:"), "clips", "exec"), m.__dict__)
from rig import *; from view import body, skin
b = body()
for n in A0 or ("Car_Enter_L", "Car_Exit_L", "Climb_High", "Vault_Low"):
    c = m.REG[n][0](); c.solve(); P, Q = c.P.copy(), c.Q.copy(); r = c.start; q = euler(0., 0., r[3]); P[:, 0] = qv(q, P[:, 0]) + r[:3]; Q[:, 0] = qm(np.broadcast_to(q, Q[:, 0].shape), Q[:, 0]); gp, gq = fk(P, Q); out = []
    for f in range(c.N):
        v = skin(b, gp[f], gq[f])
        if n.startswith("Car"): k = (v[:, 0] > -48) & (v[:, 0] < 58) & (v[:, 1] > -45) & (v[:, 1] < 40); z = float(v[k, 2].max()) if k.any() else 0; out.append((round(z), "")) if z > 131 else out.append(None)
        else:
            H, D = (180, 200) if n == "Climb_High" else (90, 30); d = np.minimum(np.minimum(v[:, 1], D - v[:, 1]), H - v[:, 2]); j = d.argmax(); out.append((round(float(d[j]), 1), NAMES[b["wi"][j, 0]]) if d[j] > 2 else None)
    print(n, "too high under the roof (cm)" if n.startswith("Car") else "inside the wall (cm)", [(round(f / FPS, 2), *o) for f, o in enumerate(out) if o])
