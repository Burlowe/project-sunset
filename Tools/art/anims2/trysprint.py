import types; import sys, os, warnings
sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
m.walk.__globals__["src"] = lambda s, j, k, post=True: m.Mo.load(j, k, post, s); T = []; rc = m.Mo.run_contacts
for fast in (90., 150.):
    m.Mo.run_contacts = lambda s, high=2.6, fast_=fast: rc(s, high, fast_)
    for j in ("sprint_0_v650", "sprint_1_v650", "sprint_0_v560", "sprint_0_v750"):
        for i in range(8):
            for cyc, tile in ((1, 2), (2, 1)):
                try: c = m.walk("t", j, i, 787.5, cycles=cyc, tile=tile, set_="b", up=6); r = m.report(c)
                except Exception as e: continue
                T.append((max(r["jerk"][2:4]) + 2 * max(r["jerk"][:2] + r["jerk"][4:]) + 6 * r["slip"], fast, j, i, cyc, r["slip"], r["jerk"], r["turn"], c.N - 1, float(c.speed), r["reach"]["leg_l"], r["reach"]["leg_r"]))
T.sort(key=lambda t: t[0]); [print(round(t[0]), *t[1:]) for t in T[:10]]
