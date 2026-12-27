"""Review of motions that must fit an object: vaultrev.py <set> <job> <old clip> <frame offset> [az] -> one row per sample over the old clip, drawn in the world of the old clip with its props"""
from hands import *; import compare as C
from pops import read
def rows(set_, job, oldn, off, az=90, pick=None, shift=(0, 0)):
    h, P0, Q0 = read(OUT + f"clips/A_{oldn}.anim.gz"); L = len(P0); kw = C.REG[oldn][1]; out = [C.strip(h, P0, Q0, kw, 10, az, 8, (118, 165), "old " + oldn)]; K = len(np.load(f"{RAW}gen/{set_}/{job}.npz")["pos"]); pre = off
    for i in range(K):
        if pick and i not in pick: continue
        m = Mo.load(job, i, False, set_); m = m.shift(A(*shift, 0)).cut(off, min(off + L, m.T)); c = solve(m, "x", dz=1.5); hh = dict(h, root_motion=True); out.append(C.strip(dict(h), c.P, c.Q, kw, 10, az, 8, (118, 165), f"new {job} #{i}"))
    return np.vstack(out)
if __name__ == "__main__":
    s, j, o, off = sys.argv[1:5]; az = float(sys.argv[5]) if len(sys.argv) > 5 else 90; sh = -8 * int(off) if o == "Vault_Low" else 0; os.makedirs(RAW + "rev", exist_ok=True)
    for x in j.split(","): C.cv2.imwrite(f"{RAW}rev/{s}_{x}_{az:.0f}.png", rows(s, x, o, int(off), az, shift=(0, sh))); print(x)
