"""builds one clip of clips2.py with every sample of a job: tryall.py <Name> <set> <job> [az]   -> numbers and a sheet"""
import types; import sys, os
_a = sys.argv[1:]; sys.argv = ["build.py"]; m = types.ModuleType("__main__"); m.__file__ = os.path.abspath("build.py"); _k = sys.modules["__main__"]; sys.modules["__main__"] = m; exec(compile(open("build.py", encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "build", "exec"), m.__dict__)
import compare as C
name, st, jobs = _a[:3]; az = float(_a[3]) if len(_a) > 3 else 60; rows = []; o_ = m.src; KP = m.KIM
kw = dict(C.REG[name][1]) if name in C.REG else {}
for job in jobs.split(","):
    for i in range(len(m.np.load(f"{m.RAW}gen/{st}/{job}.npz")["pos"])):
        m.src = lambda s, j, k, post=True: m.Mo.load(job, i, post and "ppos" in m.np.load(f"{m.RAW}gen/{st}/{job}.npz"), st)
        for x in ("walk", "stand", "once", "fitted"): m.__dict__[x].__globals__["src"] = m.src
        try: c = m.B[name](); r = m.report(c)
        except Exception as e: print(job, i, repr(e)); continue
        print(f"{job} #{i} err {getattr(c, 'loop_err', 0):.1f} slip {r['slip']} low {getattr(c, 'low', '')} jerk {r['jerk']} turn {r['turn']} wrist {r['wrist_l'][2]} {r['wrist_r'][2]} reach {r['reach']['arm_l']} {r['reach']['arm_r']}", flush=True); h = dict(start=getattr(c, "start", None), loop=c.loop, root_motion=c.root); rows.append(C.strip(h, c.P, c.Q, kw, 11, az, 7, (112, 155), f"{job} #{i}"))
C.cv2.imwrite(f"{m.RAW}rev/try_{name}.png", m.np.vstack(rows))
