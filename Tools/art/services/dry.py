"""Checks building scripts without Blender (tiny stand-ins for bpy, bmesh and mathutils): python errors, footprint, triangles, materials.   $PY dry.py <id ...>"""
import sys, types, math, json, os, traceback
import numpy as np


class Vector:
    def __init__(s, v=(0, 0, 0)): s.a = np.array([float(x) for x in v])
    x = property(lambda s: s.a[0], lambda s, v: s.a.__setitem__(0, v)); y = property(lambda s: s.a[1], lambda s, v: s.a.__setitem__(1, v)); z = property(lambda s: s.a[2], lambda s, v: s.a.__setitem__(2, v)); length = property(lambda s: float(np.linalg.norm(s.a)))
    def __iter__(s): return iter(s.a.tolist())
    def __len__(s): return len(s.a)
    def __getitem__(s, i): return s.a[i].tolist() if isinstance(i, slice) else float(s.a[i])
    def __add__(s, o): return Vector(s.a + Vector(o).a)
    def __sub__(s, o): return Vector(s.a - Vector(o).a)
    def __mul__(s, f): return Vector(s.a * f)
    __rmul__ = __mul__
    def __truediv__(s, f): return Vector(s.a / f)
    def __neg__(s): return Vector(-s.a)
    def dot(s, o): return float(s.a @ Vector(o).a)
    def cross(s, o): return Vector(np.cross(s.a, Vector(o).a))
    def normalized(s): n = np.linalg.norm(s.a); return Vector(s.a / n if n > 1e-12 else s.a * 0)
    def lerp(s, o, t): return Vector(s.a * (1 - t) + o.a * t)
    def normalize(s): s.a = s.normalized().a
    def to_2d(s): return Vector(s.a[:2])
    def copy(s): return Vector(s.a)
    def to_track_quat(s, *a): return Matrix.Identity(4)


class Matrix:
    def __init__(s, m): s.m = np.array(m, float)
    @staticmethod
    def Identity(n): return Matrix(np.eye(n))
    @staticmethod
    def Translation(v): m = np.eye(4); m[:3, 3] = Vector(v).a; return Matrix(m)
    @staticmethod
    def Diagonal(v): return Matrix(np.diag([float(x) for x in v]))
    def __matmul__(s, o):
        if isinstance(o, Matrix): return Matrix(s.m @ o.m)
        return Vector((s.m @ np.append(o.a, 1))[:3]) if s.m.shape[0] == 4 else Vector(s.m @ o.a)
    def determinant(s): return float(np.linalg.det(s.m))
    def to_3x3(s): return Matrix(s.m[:3, :3])
    def to_4x4(s): m = np.eye(4); m[:3, :3] = s.m[:3, :3]; return Matrix(m)
    def to_matrix(s): return s
    def to_euler(s): return Vector((0, 0, math.atan2(s.m[1, 0], s.m[0, 0])))


class Euler:
    def __init__(s, v, o="XYZ"): s.v = v
    def to_matrix(s):
        (cx, sx), (cy, sy), (cz, sz) = [(math.cos(a), math.sin(a)) for a in s.v]
        return Matrix(np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def normal(P): P = [p.a for p in P]; n = np.zeros(3); [n.__iadd__(np.cross(P[i] - P[0], P[i + 1] - P[0])) for i in range(1, len(P) - 1)]; return Vector(n).normalized()


mu = types.ModuleType("mathutils"); mu.Vector, mu.Matrix, mu.Euler = Vector, Matrix, Euler; mu.geometry = types.SimpleNamespace(normal=normal); sys.modules["mathutils"] = mu
class Any:
    def __getattr__(s, n): return Any()
    def __call__(s, *a, **k): return Any()
sys.modules["bpy"] = Any(); sys.modules["bmesh"] = Any()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svc, kit
box0 = kit.Kit.box
def box(k, size, loc, mat, bevel=0.0, yaw=0, faces="all", taper=1.0): n = len(k.f); box0(k, size, loc, mat, 0, yaw, faces, taper); k.extra += (32 if bevel < .02 else 96) if bevel and faces == "all" else 0
kit.Kit.box = box
def glyphs(k, txt, h, font, spacing=1.0, res=3): w = h * .7 * len(txt) * spacing; k.extra += 40 * len(txt); return np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]), [(0, 1, 2, 3)], [(0, 1), (1, 2), (2, 3), (3, 0)]
svc.S._glyphs = glyphs; bad = 0
for i in sys.argv[1:]:
    try:
        import importlib; m = importlib.import_module("b_" + i); svc.S.extra = 0; k = svc.S(i, seed=sum(map(ord, i))); m.build(k)
        P = np.array([v.a for v in k.v]); lo, hi = P.min(0), P.max(0); T = sum(len(f) - 2 for f in k.f) + k.extra; D = k.dims; out = []
        for n_, l, h, s in (("x", lo[0], hi[0], D["d"] / 2 + 1.55), ("y", lo[1], hi[1], D["w"] / 2 + 1.55)): (l < -s or h > s) and out.append(f"{n_} {l:.2f}..{h:.2f} limit {s:.2f}")
        cnt = {}; [cnt.__setitem__(k.names[a], cnt.get(k.names[a], 0) + len(f) - 2) for a, f in zip(k.m, k.f)]
        bad_f = sum(1 for f in k.f if len(set(f)) < len(f))
        print(f"{i}: ~{T} tris, x {lo[0]:.1f}..{hi[0]:.1f}, y {lo[1]:.1f}..{hi[1]:.1f}, z {lo[2]:.2f}..{hi[2]:.1f}, {len(k.names)} materials, {len(k.lights)} lights, {len(k.points)} points, {len(k.props)} props", "OUT " + str(out) if out else "", "no door" if "door" not in k.points else "", bad_f or ""); print("   ", ", ".join(f"{a} {b}" for a, b in sorted(cnt.items(), key=lambda q: -q[1])))
        for q in k.props:
            s = svc.PROP.get(q["mesh"]); s or print("    prop without size:", q["mesh"])
    except Exception: traceback.print_exc(limit=-3); bad += 1
