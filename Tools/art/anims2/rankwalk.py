"""loop errors of all samples of walking jobs: rankwalk.py <set> <cycles> <job> ..."""
import types; import sys, os
_a = sys.argv[1:]; sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__); np = m.np
for j in _a[2:]:
    z = np.load(f"{m.RAW}gen/{_a[0]}/{j}.npz"); T = []
    for i in range(len(z["pos"])):
        q = m.Mo.load(j, i, "ppos" in z, _a[0]); y = np.degrees(np.arctan2(q.P[-1, 0, 0] - q.P[0, 0, 0], q.P[-1, 0, 1] - q.P[0, 0, 1])); q = q.turn(-y, q.P[0, 0, :2]); real = (q.P[-1, 0, 1] - q.P[0, 0, 1]) / (q.T - 1) * 30; q = q.run_contacts() if real > 400 else q; r = m.cycles_of(q, int(_a[1]), real); T.append((round(r[0], 1), i, r[1:], round(real)))
    T.sort(key=lambda t: t[0]); print(j, json.loads(str(z["meta"]))["text"] if False else "", *[f"#{t[1]} {t[0]} {t[2][:2]} {t[3]}" for t in T], sep="  ")
