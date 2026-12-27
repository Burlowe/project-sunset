"""Skeleton maths of the mannequin (numpy, all arrays are [frames, ...]). Space: component space of the mesh in cm, +Y = the character's front, +X = its LEFT, +Z = up; quaternions are xyzw as in Unreal."""
import json, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/")
REF = ROOT + "/SourceArt/Animations/ref/"; OUT = ROOT + "/SourceArt/Animations/"
_m = np.load(REF + "SKM_Manny_Simple.npz")
NAMES = [str(x) for x in _m["names"]]; IX = {n: i for i, n in enumerate(NAMES)}; PAR = _m["parent"].astype(int); NB = len(NAMES)
REFP = _m["local"][:, :3].copy(); REFQ = _m["local"][:, 3:7] / np.linalg.norm(_m["local"][:, 3:7], axis=1, keepdims=True)
A = lambda *v: np.array(v, float)


def qn(q): return q / np.linalg.norm(q, axis=-1, keepdims=True)
def qc(q): return q * A(-1, -1, -1, 1)


def qm(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qv(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float); u = q[..., :3]; t = 2 * np.cross(u, v); return v + q[..., 3:4] * t + np.cross(u, t)


def qaa(axis, deg):
    """axis [..., 3], degrees [...]"""
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis, axis=-1, keepdims=True); h = np.radians(np.asarray(deg, float)) / 2; h = h[..., None]
    return np.concatenate([axis * np.sin(h), np.broadcast_to(np.cos(h), np.broadcast_shapes(axis[..., :1].shape, h.shape))], -1) if axis.ndim >= h.ndim and axis.shape[:-1] == h.shape[:-1] else np.concatenate(np.broadcast_arrays(axis * np.sin(h), np.cos(h) * np.ones(3)), -1)[..., :4]


def qlog(q):
    """rotation vector in degrees"""
    q = qn(np.where(np.asarray(q)[..., 3:4] < 0, -np.asarray(q), q)); s = np.linalg.norm(q[..., :3], axis=-1, keepdims=True); a = 2 * np.degrees(np.arctan2(s, q[..., 3:4])); return np.where(s > 1e-9, q[..., :3] / np.maximum(s, 1e-12) * a, 0.)


def qexp(r): r = np.asarray(r, float); a = np.linalg.norm(r, axis=-1); return np.where(a[..., None] > 1e-9, qaa(np.where(a[..., None] > 1e-9, r, A(1, 0, 0)), a), A(0, 0, 0, 1))


def slerp(a, b, t):
    a, b = np.broadcast_arrays(a, b); t = np.asarray(t, float); t = t[..., None] if t.ndim == a.ndim - 1 else t; d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d).clip(0, 1); th = np.arccos(d); s = np.sin(th)
    return qn(np.where(s > 1e-5, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.maximum(s, 1e-9), a + (b - a) * t))


def euler(pitch=0, roll=0, yaw=0):
    """Rotation in character terms, degrees: pitch + = lean / look DOWN to the front, roll + = lean to the character's LEFT, yaw + = turn to its LEFT. Order: yaw outside, then pitch, then roll."""
    p, r, y = np.broadcast_arrays(np.asarray(pitch, float), np.asarray(roll, float), np.asarray(yaw, float))
    return qm(qm(qaa(np.broadcast_to(A(0, 0, 1), p.shape + (3,)), -y), qaa(np.broadcast_to(A(1, 0, 0), p.shape + (3,)), -p)), qaa(np.broadcast_to(A(0, 1, 0), p.shape + (3,)), r))


def m2q(X, Y, Z):
    """Quaternion of the frame with the given axes (columns)."""
    from scipy.spatial.transform import Rotation as Ro
    M = np.stack([X, Y, Z], -1); s = M.shape[:-2]; return Ro.from_matrix(M.reshape(-1, 3, 3)).as_quat().reshape(s + (4,))


def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def fk(P, Q):
    """local -> component space"""
    GP, GQ = np.empty_like(P), np.empty_like(Q)
    for i in range(NB):
        p = PAR[i]
        if p < 0: GP[:, i], GQ[:, i] = P[:, i], Q[:, i]
        else: GQ[:, i] = qm(GQ[:, p], Q[:, i]); GP[:, i] = GP[:, p] + qv(GQ[:, p], P[:, i])
    return GP, GQ


GREFP, GREFQ = (x[0] for x in fk(REFP[None], REFQ[None]))


def children(b): return [i for i in range(NB) if PAR[i] == b]


def below(b):
    out = [b]
    for i in range(b + 1, NB):
        if PAR[i] in out: out.append(i)
    return out


def load(name):
    """Epic clip -> P, Q (local, only the bones of the simple mesh), info"""
    z = np.load(REF + name + ".npz"); n = [str(x) for x in z["names"]]; f = z["f"][:, [n.index(b) for b in NAMES]]; q = qn(f[..., 3:7].copy())
    for i in range(1, len(q)): q[i] = np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -q[i], q[i])
    return f[..., :3].copy(), q, json.loads(str(z["info"]))
