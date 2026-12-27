import types; import sys, os
_a = sys.argv[1:]; sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
m.dance.__globals__["src"] = lambda s, j, k, post=True: m.Mo.load(j, k, post, s); np = m.np
for j in _a:
    n = len(np.load(f"{m.RAW}gen/a/{j}.npz")["pos"]); T = []
    for i in range(n):
        for w in ((20, None), (60, None), (90, None)):
            q = m.Mo.load(j, i, True, "a"); w2 = (w[0], q.T - 6)
            try: c = m.dance("t", j, i, w2)
            except Exception as e: continue
            r = m.report(c); x = q.P[w[0]:, [13, 19, 0, 6]]; T.append((c.loop_err, i, w2, c.tempo, "act", np.linalg.norm(x - x.mean(0), axis=2).mean(0).round(0).astype(int).tolist(), "slip", r["slip"], r["jerk"]))
    T.sort(key=lambda t: t[0]); print(j); seen = set(); [(print("  ", round(t[0], 1), *t[1:]), seen.add(t[1])) for t in T if t[1] not in seen]
