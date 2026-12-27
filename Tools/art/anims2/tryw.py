"""walk clip from several samples: tryw.py <name for the comparison> <v> <cycles> job:i,i ..."""
import types; import sys, os
_a = sys.argv[1:]; sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); _k = sys.modules["__main__"]; sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
import compare as C; np = m.np; rows = []; h, P, Q = m.read(m.OUT + f"clips/A_{_a[0]}.anim.gz"); rows.append(C.strip(h, P, Q, {}, 10, 80, 6, (124, 165), "old"))
m.walk.__globals__["src"] = lambda s, j, k, post=True: m.Mo.load(j, k, post, s)
for x in _a[3:]:
    j, _, ii = x.partition(":")
    for i in ii.split(","):
        c = m.walk("t", j, int(i), float(_a[1]), cycles=int(_a[2]), tile=3 - int(_a[2]), up=6, set_="b"); r = m.report(c); print(j, i, "err", round(c.loop_err, 1), "slip", r["slip"], "low", r["low"], "jerk", r["jerk"], "turn", r["turn"], "frames", c.N - 1, "speed", c.speed); rows.append(C.strip(dict(start=None, loop=True, root_motion=False), c.P, c.Q, {}, 10, 80, 6, (124, 165), f"{j} {i}"))
C.cv2.imwrite(m.RAW + "rev/tryw.png", np.vstack(rows))
