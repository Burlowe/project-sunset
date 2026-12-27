import types; import sys, os
_a = sys.argv[1:]; sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
for f in ("dance", "stand"): m.__dict__[f].__globals__["src"] = lambda s, j, k, post=True: m.Mo.load(j, k, post, s)
np = m.np; ARM = [i for i, n in enumerate(m.NAMES) if n.startswith(("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_"))]
def pop(c): d = np.degrees(2 * np.arccos(np.abs((c.Q[1:] * c.Q[:-1]).sum(-1)).clip(0, 1)))[:, ARM]; k = np.unravel_index(d.argmax(), d.shape); return round(d.max()), m.NAMES[ARM[k[1]]], int(k[0])
for j, i in (("dance1_0", 2), ("dance1_1", 3), ("dance3_1", 3), ("dance1_0", 0), ("dance3_0", 2)):
    for w in ((20, 224), (20, 180), (60, 224), (90, 294), (110, 294)):
        try: c = m.dance("t", j, i, w, beats=(8, 12))
        except Exception: continue
        r = m.report(c); print(j, i, w, c.tempo, round(float(c.loop_err), 1), "pop", pop(c), "slip", r["slip"], r["jerk"][:2], r["wrist_l"], r["wrist_r"])
for i in range(6): c = m.stand("t", "talk3_0", i, 150, 240); print("talk3_0", i, round(c.loop_err, 1), pop(c), c.N)
for i in range(6): c = m.stand("t", "talk3_1", i, 150, 240); print("talk3_1", i, round(c.loop_err, 1), pop(c), c.N)
