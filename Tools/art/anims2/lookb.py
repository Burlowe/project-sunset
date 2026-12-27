"""quick look at samples: lookb.py <set> <job:i,i,..> ... [-az 60] [-n 10] [-win a:b] [-raw]    one row per sample, two if -two"""
from hands import *; from view import shot, Cam; import cv2
a = sys.argv[1:]; SZ = (int(a[a.index("-size") + 1]), int(int(a[a.index("-size") + 1]) * 1.42)) if "-size" in a else (124, 176); opt = lambda k, d: (a[a.index(k) + 1] if k in a else d); az = float(opt("-az", 60)); n = int(opt("-n", 10)); win = opt("-win", None); raw = "-raw" in a; out = []; h = float(opt("-h", 215))
for t in a[1:]:
    if t.startswith("-") or ":" not in t or t == win: continue
    job, _, ii = t.partition(":")
    for i in [int(x) for x in ii.split(",")]:
        z = np.load(f"{RAW}gen/{a[0]}/{job}.npz"); m = Mo.load(job, i, not raw and "ppos" in z, a[0]); m = m.cut(*[int(x) for x in win.split("-")]) if win else m; c = solve(m, "x"); GP, GQ = fk(c.P, c.Q)
        for z_ in ((az, az - 90) if "-two" in a else (az,)):
            row = []
            for f in np.linspace(0, c.N - 1, n).astype(int): im = shot(GP[f], GQ[f], Cam(z_, 7, A(GP[f, 1, 0], GP[f, 1, 1], h * .43), h, SZ)); row.append((im**(1 / 1.6) * 255).astype(np.uint8)[..., ::-1].copy())
            R_ = np.hstack(row); cv2.putText(R_, f"{job} #{i}", (4, 12), 0, .42, (120, 255, 255), 1, cv2.LINE_AA); out.append(R_)
cv2.imwrite(RAW + "rev/look.png", np.vstack(out))
