"""Contact sheet of all samples of a job (one row each) with numbers: review.py <set> <job> [az] [frames per row] [raw]"""
from retarget import *; from view import shot, Cam
import cv2


def rows(set_, job, az=30, n=10, post=True, size=(112, 160), h=215, pick=None, a=0, b=None, follow=True):
    z = np.load(f"{RAW}gen/{set_}/{job}.npz"); K = len(z["pos"]); out = []
    for i in range(K):
        if pick is not None and i not in pick: continue
        m = Mo.load(job, i, post, set_); m = m.cut(a, b or m.T); c = solve(m, "x", feet="lock"); r = report(c); GP, GQ = fk(c.P, c.Q); row = []
        for f in np.linspace(0, c.N - 1, n).astype(int):
            cen = A(GP[f, 1, 0], GP[f, 1, 1], h * .43) if follow else A(0, 0, h * .43); im = shot(GP[f], GQ[f], Cam(az, 7, cen, h, size)); row.append((im**(1 / 1.6) * 255).astype(np.uint8)[..., ::-1].copy())
        R_ = np.hstack(row); d = GP[-1, 1] - GP[0, 1]; cv2.putText(R_, f"{job} #{i}  slip {r['slip']} low {r['low']} jerk {r['jerk']} move {d[0]:.0f},{d[1]:.0f} turn {m.heading()[-1] - m.heading()[0]:.0f}", (4, 11), 0, .36, (120, 255, 255), 1, cv2.LINE_AA); out.append(R_)
    return np.vstack(out)


if __name__ == "__main__":
    s, j = sys.argv[1:3]; az = float(sys.argv[3]) if len(sys.argv) > 3 else 30; n = int(sys.argv[4]) if len(sys.argv) > 4 else 10; os.makedirs(RAW + "rev", exist_ok=True)
    for job in j.split(","): cv2.imwrite(f"{RAW}rev/{s}_{job}.png", rows(s, job, az, n, "raw" not in sys.argv)); print(job)
