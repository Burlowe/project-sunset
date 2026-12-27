import types; import sys, os
sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
from view import body, skin; np = m.np; b = body(); pick = np.arange(0, len(b["v"]), 5); S = dict(b, v=b["v"][pick], wi=b["wi"][pick], w=b["w"][pick]); T = []; body_ = np.array([not any(k in m.NAMES[i] for k in ("hand", "index", "middle", "ring", "pinky", "thumb")) for i in S["wi"][:, 0]])
for job in ("climb_k3", "climb_k4", "climb_k5", "climb_k6"):
    for i in range(10):
        m.fitted.__globals__["src"] = lambda s, j, k, post=True: m.Mo.load(job, i, False, "b"); c = m.B["Climb_High"](); r = m.report(c); st = np.array(c.start[:3]); gp, gq = m.fk(c.P, c.Q); d = []
        for f in range(c.N): v = (skin(S, gp[f], gq[f]) + st)[body_]; k = np.minimum(v[:, 1], 180 - v[:, 2]); d.append(max(0, float(k.max()) - 2))
        T.append((sum(d) / 3 + max(d) + 2 * max(r["jerk"]), job, i, round(max(d), 1), round(sum(d)), r["jerk"], r["turn"], r["reach"]["arm_l"], r["reach"]["arm_r"]))
T.sort(key=lambda t: t[0]); [print(round(t[0]), *t[1:]) for t in T[:8]]
