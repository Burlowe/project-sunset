"""Old against new: compare.py <Name>[=<new name>] ... [-n frames]   -> SourceArt/Animations/kimodo/_raw/cmp/<Name>.png   (two angles, old rows on top; props of the first version)"""
import types
from soma import *
import rig
_m = types.ModuleType("__main__"); _keep = sys.modules["__main__"]; sys.modules["__main__"] = _m; _f = os.path.join(HERE, "../anims/clips.py").replace("\\", "/"); _m.__file__ = _f; exec(compile(open(_f, encoding="utf-8").read().replace('if __name__ == "__main__":', "if False:"), "clips", "exec"), _m.__dict__); sys.modules["__main__"] = _keep; REG = _m.REG
from view import shot, Cam
from pops import read
import cv2
CMP = RAW + "cmp/"; os.makedirs(CMP, exist_ok=True)


def file(name, new): return (KIM if new else OUT) + f"clips/A_{name}.anim.gz"


def strip(h, P, Q, kw, n, az, el, size, label, follow=False):
    P, Q = P.copy(), Q.copy(); r = h.get("start") or [0, 0, 0, 0]
    if any(r): q = euler(0., 0., r[3]); P[:, 0] = qv(q, P[:, 0]) + np.array(r[:3]); Q[:, 0] = qm(np.broadcast_to(q, Q[:, 0].shape), Q[:, 0])
    N = len(P); idx = np.linspace(0, N - 1 if not h["loop"] else N - 1 - (N - 1) / n, n).round().astype(int); GP, GQ = fk(P[idx], Q[idx]); row = []; ht = kw.get("height", 215); cen = kw.get("center"); props = kw.get("props", ())
    for j, i in enumerate(idx):
        c = A(*(cen(i) if callable(cen) else cen)) if cen is not None else A(0, 0, ht * .43)
        if h["root_motion"] and cen is None or follow: c = A(GP[j, 1, 0], GP[j, 1, 1], ht * .43)
        try: pr = props(i) if callable(props) else props
        except Exception: pr = ()
        im = shot(GP[j], GQ[j], Cam(az, el, c, ht, size), pr); im = (im**(1 / 1.6) * 255).astype(np.uint8)[..., ::-1].copy(); cv2.putText(im, f"{i / 30:.2f}", (5, 14), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); row.append(im)
    R_ = np.hstack(row); cv2.putText(R_, label, (6, R_.shape[0] - 7), 0, .5, (120, 255, 255) if label.startswith("new") else (120, 170, 255), 1, cv2.LINE_AA); return R_


def compare(name, new=None, n=9, size=(150, 215), out=None, views=None):
    new = new or name; kw = dict(REG[name][1]) if name in REG else {}; kw.update({"Car_Enter_L": dict(center=(40, 10, 88), height=250), "Car_Exit_L": dict(center=(40, 10, 88), height=250)}.get(name, {})); views = views or kw.get("views", ((60, 6), (-20, 8))); rows = []
    for isnew, nm in ((False, name), (True, new)):
        f = file(nm, isnew)
        if not os.path.exists(f): continue
        h, P, Q = read(f)
        for az, el in views[:2]: rows.append(strip(h, P, Q, kw, n, az, el, size, f"{'new' if isnew else 'old'} {nm}"))
    S = np.vstack(rows); o = out or CMP + f"{new}.png"; cv2.imwrite(o, S); return o


if __name__ == "__main__":
    a = sys.argv[1:]; n = 9
    if "-n" in a: i = a.index("-n"); n = int(a[i + 1]); a = a[:i] + a[i + 2:]
    for x in a: o, _, w = x.partition("="); print(compare(o, w or None, n))
