"""Core of the car builder: smooth body skins from subdivision cages, clean cuts with exact shading, rounded shut lines, sweeps, lathes, parts.

Axes X forward, Y left, Z up, metres, car origin on the ground in the middle. The shading normals of every cut panel come from the uncut
smooth skin, so reflections run across shut lines without a bump, whatever the triangles look like."""
import bpy, bmesh, glob, json, math, os, sys, time, traceback
import numpy as np
from mathutils import Vector, Matrix, Euler, kdtree
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/")
A = np.array
rad = math.radians


def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-12)


# ---------------------------------------------------------------------------------------------- curves
def pchip(xs, ys):
    """Monotone cubic through knots (any order of xs)."""
    o = np.argsort(xs); xs, ys = A(xs, float)[o], A(ys, float)[o]
    if len(xs) == 1: return lambda x: np.full(np.shape(x), ys[0]) * 1.0
    h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros_like(xs)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]

    def f(x):
        x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]
        return (2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h[i] * m[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h[i] * m[i + 1]
    return f


def sstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def crom(P, n=6, closed=False):
    """Centripetal-like Catmull-Rom through points; n pieces per span."""
    P = [np.asarray(p, float) for p in P]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        p1, p2 = P[i], P[(i + 1) % m]; p0 = P[i - 1] if (i or closed) else 2 * p1 - p2; p3 = P[(i + 2) % m] if (i + 2 < m or closed) else 2 * p2 - p1
        t0 = 0; t1 = t0 + max(1e-6, np.linalg.norm(p1 - p0))**.5; t2 = t1 + max(1e-6, np.linalg.norm(p2 - p1))**.5; t3 = t2 + max(1e-6, np.linalg.norm(p3 - p2))**.5
        for k in range(n):
            t = t1 + (t2 - t1) * k / n; a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed: out.append(P[-1])
    return A(out)


def outline(pts, step=.02, seg=5):
    """Closed 2D outline from corners (a, b[, radius[, bulge]]). bulge: how far the edge to the next corner bows out (+ = to the left of the walk direction negated, i.e. outwards for a
    counter-clockwise outline), metres. Returned counter-clockwise."""
    P = [tuple(p) + (0,) * (4 - len(p)) for p in pts]; n = len(P); area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    if area < 0: P = [(*P[-1 - i][:3], P[(-2 - i) % n][3]) for i in range(n)]
    out = []
    # edge polylines
    E = []
    for i in range(n):
        a, b = A(P[i][:2]), A(P[(i + 1) % n][:2]); L = np.linalg.norm(b - a); k = max(1, int(round(L / step))); d = (b - a) / L; nrm = A([d[1], -d[0]]); bl = P[i][3]; t = np.linspace(0, 1, k * 4 + 1 if bl else k + 1)
        E.append(A([a + (b - a) * s + nrm * bl * 4 * s * (1 - s) for s in t]))
    def trim(poly, r):                      # cut r metres (arc length) from the start
        L = 0
        for i in range(len(poly) - 1):
            s = np.linalg.norm(poly[i + 1] - poly[i])
            if L + s > r: q = poly[i] + (poly[i + 1] - poly[i]) * (r - L) / s; return np.vstack([[q], poly[i + 1:]])
            L += s
        return poly[-1:]
    T = []
    for i in range(n):
        r = P[i][2]; e0, e1 = E[i - 1], E[i]; u = unit(e0[-2] - e0[-1]); v = unit(e1[1] - e1[0]); c = float(np.clip(u @ v, -1, 1)); ang = math.acos(c)
        t = r / math.tan(ang / 2) if ang > .02 and r > 0 else 0; lim = .48 * min(np.linalg.norm(e0[0] - e0[-1]), np.linalg.norm(e1[0] - e1[-1])); T.append(min(t, lim))
    for i in range(n):
        e = E[i]; t0, t1 = T[i], T[(i + 1) % n]
        if t0: e = trim(e, t0)
        if t1: e = trim(e[::-1], t1)[::-1]
        if T[i]:                            # corner arc as a conic between the end of the edge before and the start of this one
            p0 = trim(E[i - 1][::-1], t0)[0]; p2 = e[0]; p1 = A(P[i][:2]); w = .75; k = seg if P[i][2] > .012 else max(2, seg // 2)
            for s in np.linspace(0, 1, k + 1)[:-1]: ww = 2 * (1 - s) * s * w; q = ((1 - s)**2 * p0 + ww * p1 + s * s * p2) / ((1 - s)**2 + ww + s * s); out.append(q)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]); k = max(1, int(round(L[-1] / step))); s = np.linspace(0, L[-1], k + 1)[:-1]
        out += [A([np.interp(q, L, e[:, 0]), np.interp(q, L, e[:, 1])]) for q in s]
    return simplify(dedupe(A(out)))


def loop(segs, radii=0, step=.02, seg=5):
    """Closed outline from pieces that share their end points; each piece is a point list (more than 2 points: a smooth curve). radii[i]: rounding where piece i starts."""
    E = [resample(crom(q, 10), step / 4) if len(q) > 2 else resample(A(q, float), step / 4) for q in segs]; n = len(E); R = [radii] * n if np.isscalar(radii) else radii

    def trim(poly, r):
        L = 0
        for i in range(len(poly) - 1):
            d = np.linalg.norm(poly[i + 1] - poly[i])
            if L + d > r: return np.vstack([[poly[i] + (poly[i + 1] - poly[i]) * (r - L) / d], poly[i + 1:]])
            L += d
        return poly[-1:]
    T = []
    for i in range(n):
        e0, e1 = E[i - 1], E[i]; u, v = unit(e0[max(-4, -len(e0))] - e0[-1]), unit(e1[min(3, len(e1) - 1)] - e1[0]); ang = math.acos(float(np.clip(u @ v, -1, 1))); T.append(R[i] / math.tan(ang / 2) if R[i] > 0 and .05 < ang < 3.1 else 0)
    out = []
    for i in range(n):
        e = E[i]; t0, t1 = T[i], T[(i + 1) % n]
        if t0: e = trim(e, t0)
        if t1: e = trim(e[::-1], t1)[::-1]
        if t0:
            p0 = trim(E[i - 1][::-1], t0)[0]; p2 = e[0]; p1 = E[i][0]
            for x in np.linspace(0, 1, seg + 1)[:-1]: ww = 1.5 * (1 - x) * x; out.append(((1 - x)**2 * p0 + ww * p1 + x * x * p2) / ((1 - x)**2 + ww + x * x))
        out += list(resample(e, step)[:-1])
    P = simplify(dedupe(A(out))); return P if area2(P) > 0 else P[::-1]


def simplify(P, tol=.00025, most=.10):
    """Fewer points on a dense closed outline: the shape stays within tol, no piece is longer than most."""
    n = len(P); keep = [0]; i = 0; Q = np.vstack([P, P[:1]])
    while i < n:
        j = i + 1
        while j < n:
            a, b = Q[i], Q[j + 1]; d = b - a; L = np.linalg.norm(d)
            if L > most or L < 1e-9: break
            m = Q[i + 1:j + 1] - a
            if np.abs(m[:, 0] * d[1] - m[:, 1] * d[0]).max() / L > tol: break
            j += 1
        i = j
        if i < n: keep.append(i)
    return P[keep] if len(keep) > 3 else P


def clip_half(P, at, n):
    """Part of an outline on the side of a line where (p - at) . n > 0."""
    P = np.asarray(P, float); at, n = A(at, float), unit(A(n, float)); out = []; d = (P - at) @ n
    for i in range(len(P)):
        k = (i + 1) % len(P)
        if d[i] >= 0: out.append(P[i])
        if (d[i] >= 0) != (d[k] >= 0): out.append(P[i] + (P[k] - P[i]) * d[i] / (d[i] - d[k]))
    return dedupe(A(out))


def soften(P, r, ang=30, step=.02):
    """Rounds the sharp corners of a dense outline."""
    n = len(P); u = unit(P - np.roll(P, 1, 0)); v = unit(np.roll(P, -1, 0) - P); c = [i for i in range(n) if (u[i] * v[i]).sum() < math.cos(rad(ang))]
    if len(c) < 2: return P
    S = []
    for a, b in zip(c, c[1:] + [c[0] + n]): S.append([P[i % n] for i in range(a, b + 1)])
    E = [s_ if len(s_) < 3 else s_ for s_ in S]; return loop_poly(E, r, step)


def loop_poly(segs, r, step):
    """Like loop, but the pieces are used as they are (no smoothing)."""
    global crom; keep = crom
    try: crom = lambda P, n=6, closed=False: A(P, float); return loop(segs, r, step)
    finally: crom = keep


def strip(P, w):
    """Thin closed outline of width w along an open 2D path."""
    P = np.asarray(P, float); t = unit(np.gradient(P, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1); Q = np.vstack([P + n * w / 2, (P - n * w / 2)[::-1]]); return Q if area2(Q) > 0 else Q[::-1]


def on_poly(poly, view, tol=.0016):
    """Selector of points that lie on an outline as seen in a view."""
    a = np.asarray(poly, float); b = np.roll(a, -1, 0); d = b - a; L = np.maximum((d * d).sum(1), 1e-12)

    def f(P): q = view.p(P); t = np.clip(((q[:, None] - a) * d).sum(-1) / L, 0, 1); return np.linalg.norm(a + d * t[..., None] - q[:, None], axis=-1).min(1) < tol
    return f


def dedupe(P, d=2e-4):
    keep = [i for i in range(len(P)) if np.linalg.norm(P[i] - P[i - 1]) > d]; return P[keep]


def spline_loop(pts, step=.02):
    """Closed smooth 2D outline through points, counter-clockwise."""
    Q = resample(crom(pts, 12, True), step, True); return Q if area2(Q) > 0 else Q[::-1]


def area2(P): Q = np.roll(P, -1, 0); return float((P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]).sum() / 2)


def resample(P, step, closed=False):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]) if closed else P; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); k = max(2, int(round(L[-1] / step))); s = np.linspace(0, L[-1], k + 1)
    if closed: s = s[:-1]
    return np.stack([np.interp(s, L, Q[:, i]) for i in range(Q.shape[1])], 1)


def offset(P, d):
    """Offsets a counter-clockwise outline outwards by d (negative: inwards)."""
    P = np.asarray(P, float); a = unit(P - np.roll(P, 1, 0)); b = unit(np.roll(P, -1, 0) - P); n1 = np.stack([a[:, 1], -a[:, 0]], 1); n2 = np.stack([b[:, 1], -b[:, 0]], 1); m = n1 + n2; k = np.maximum(.35, (m * n1).sum(1)); Q = P + m / k[:, None] * d
    if d < 0:                               # throw away points that folded over
        good = [i for i in range(len(Q)) if (Q[(i + 1) % len(Q)] - Q[i - 1]) @ (P[(i + 1) % len(P)] - P[i - 1]) > 0]; Q = Q[good]
    return dedupe(Q)


def mirror2(P, axis=0):
    Q = np.array(P, float); Q[:, axis] *= -1; return Q[::-1]


def inside(P, q):
    """Even-odd test of points q (n, 2) in outline P."""
    q = np.atleast_2d(q); x, y = q[:, 0], q[:, 1]; r = np.zeros(len(q), bool); a = P; b = np.roll(P, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 == y1: continue
        r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r


# ---------------------------------------------------------------------------------------------- view frames for cutting
class View:
    """A direction to look at the car: 2D (a, b) = (p . r, p . u); d points into the car."""
    def __init__(s, r, u, d): s.r, s.u, s.d = unit(A(r, float)), unit(A(u, float)), unit(A(d, float)); s.hand = 1 if np.cross(s.r, s.u) @ -s.d > 0 else -1
    def p(s, V): V = np.asarray(V, float); return np.stack([V @ s.r, V @ s.u], -1)
    def at(s, a, b, dist=8): return s.r * a + s.u * b - s.d * dist


LEFT = View((1, 0, 0), (0, 0, 1), (0, -1, 0)); RIGHT = View((1, 0, 0), (0, 0, 1), (0, 1, 0)); TOP = View((1, 0, 0), (0, 1, 0), (0, 0, -1)); BOTTOM = View((1, 0, 0), (0, 1, 0), (0, 0, 1))
FRONT = View((0, 1, 0), (0, 0, 1), (-1, 0, 0)); REAR = View((0, 1, 0), (0, 0, 1), (1, 0, 0))


def yawed(deg, pitch=0):
    """View from the front turned to the left side by deg (0 = FRONT, 90 = LEFT, 180 = REAR; negative: right side). a grows to the car's left at 0; pitch looks down from above."""
    c, s = math.cos(rad(deg)), math.sin(rad(deg)); r = A([-s, c, 0]); d = -A([c * math.cos(rad(pitch)), s * math.cos(rad(pitch)), math.sin(rad(pitch))]); return View(r, unit(np.cross(d, r) * (1 if np.cross(d, r)[2] > 0 else -1)), d)


# ---------------------------------------------------------------------------------------------- geometry container
class Geo:
    """Finished geometry: vertices, faces, material name per face, normal and uv per face corner."""
    def __init__(s): s.V, s.F, s.M, s.N, s.U, s.n = [], [], [], [], [], 0

    def add(s, V, F, mat, N, U=None):
        """N: per corner (total corners, 3); mat: name or list per face."""
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V); s.F += [tuple(int(i) + s.n for i in f) for f in F]; s.M += [mat] * len(F) if isinstance(mat, str) else list(mat); s.N.append(np.asarray(N, float).reshape(-1, 3)); c = sum(len(f) for f in F)
        s.U.append(np.asarray(U, float).reshape(-1, 2) if U is not None else np.zeros((c, 2))); s.n += len(V); return s

    def __iadd__(s, g):
        if g.F: g = g.flat(); s.V.append(g.V[0]); s.F += [tuple(i + s.n for i in f) for f in g.F]; s.M += g.M; s.N.append(g.N[0]); s.U.append(g.U[0]); s.n += g.n
        return s

    def flat(s):
        if len(s.V) != 1: s.V = [np.vstack(s.V) if s.V else np.zeros((0, 3))]; s.N = [np.vstack(s.N) if s.N else np.zeros((0, 3))]; s.U = [np.vstack(s.U) if s.U else np.zeros((0, 2))]
        return s

    def moved(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), M=None):
        s.flat(); M = M if M is not None else Matrix.Translation(loc) @ Euler([rad(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*((scale,) * 3 if np.isscalar(scale) else scale), 1)); M = A(M); R = M[:3, :3]; NR = np.linalg.inv(R).T
        g = Geo(); g.V = [s.V[0] @ R.T + M[:3, 3]]; N = unit(s.N[0] @ NR.T); U = s.U[0].copy(); F = s.F
        if np.linalg.det(R) < 0:
            F, idx, k = [], [], 0
            for f in s.F: L = len(f); F.append(f[::-1]); idx += range(k + L - 1, k - 1, -1); k += L
            N, U = N[idx], U[idx]
        g.F, g.M, g.N, g.U, g.n = list(F), list(s.M), [N], [U], s.n; return g

    def flipped(s):
        """The same surface seen from its other side."""
        s.flat(); g = Geo(); F, ix, k = [], [], 0
        for f in s.F: n = len(f); F.append(tuple(f[::-1])); ix += range(k + n - 1, k - 1, -1); k += n
        g.V, g.F, g.M, g.N, g.U, g.n = [s.V[0].copy()], F, list(s.M), [-s.N[0][ix]], [s.U[0][ix]], s.n; return g

    def facing_axis(s, axis=1):
        """Turns an open tube round an axis so that it is seen from inside."""
        s.flat(); f = s.F[0]; V = s.V[0]; n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); r = V[list(f)].mean(0); r[axis] = 0; return s.flipped() if n @ r > 0 else s

    def mirrored(s): return s.moved(scale=(1, -1, 1))
    def both(s): g = Geo(); g += s; g += s.mirrored(); return g
    def remat(s, d): g = s.moved(); g.M = [d.get(m, m) for m in g.M]; return g
    def tris(s): return sum(len(f) - 2 for f in s.F)
    def box(s): s.flat(); return s.V[0].min(0), s.V[0].max(0)


def smooth(V, F, mat, angle=35, U=None):
    """Plain vertices and faces to Geo with smooth shading and sharp edges above the angle."""
    me = bpy.data.meshes.new("t"); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set("use_smooth", [True] * len(F))
    if angle < 180: me.set_sharp_from_angle(angle=rad(angle))
    n = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get("vector", n); bpy.data.meshes.remove(me); return Geo().add(V, F, mat, n, U)


def reduce(g, ratio, angle=40, keep=()):
    """Fewer triangles for things that are seen through glass or hardly at all; faces of the materials in keep stay as they are."""
    g.flat(); k = [m in keep for m in g.M]; out = Geo(); U = g.U[0]; st = np.cumsum([0] + [len(f) for f in g.F])
    if any(k): F = [f for f, q in zip(g.F, k) if q]; ids = sorted({i for f in F for i in f}); nw = {v: i for i, v in enumerate(ids)}; ix = [i for j, q in enumerate(k) if q for i in range(st[j], st[j + 1])]; out.add(g.V[0][ids], [tuple(nw[i] for i in f) for f in F], [m for m, q in zip(g.M, k) if q], g.N[0][ix], U[ix])
    F = [f for f, q in zip(g.F, k) if not q]
    if not F: return out
    M = [m for m, q in zip(g.M, k) if not q]; names = sorted(set(M)); ids = sorted({i for f in F for i in f}); nw = {v: i for i, v in enumerate(ids)}; me = bpy.data.meshes.new("r"); me.from_pydata([tuple(v) for v in g.V[0][ids]], [], [tuple(nw[i] for i in f) for f in F]); [me.materials.append(None) for _ in names]; me.polygons.foreach_set("material_index", [names.index(m) for m in M])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("r", me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new("d", "DECIMATE"); md.ratio = ratio; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); V = A([v.co[:] for v in m2.vertices]); G = [tuple(p.vertices) for p in m2.polygons]; MM = [names[p.material_index] for p in m2.polygons]
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(m2); out += smooth(V, G, MM, angle); return out


def from_bm(bm, mat, angle=35, U=None):
    bm.verts.index_update(); g = smooth([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, angle, U); bm.free(); return g


def box(size, loc=(0, 0, 0), mat="Car_Plastic", r=.004, seg=2, rot=(0, 0, 0), taper=(1, 1), shear=(0, 0)):
    """Rounded box. taper: x, y scale of the top; shear: x, y shift of the top."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); hx, hy, hz = size
    if r: r = min(r, min(size) * .49)
    for v in bm.verts:
        t = v.co.z > 0; v.co = Vector((v.co.x * hx * (taper[0] if t else 1) + (shear[0] if t else 0), v.co.y * hy * (taper[1] if t else 1) + (shear[1] if t else 0), v.co.z * hz))
    if r: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=.5, affect="EDGES")
    return from_bm(bm, mat, 50 if r else 30).moved(loc, rot)


def lathe(prof, mat, seg=48, axis="y", arc=(0, 360), angle=35, closed=False, mats=None):
    """prof [(radius, h), ...] turned round the axis; outside is to the right of the walk direction for axis y with h growing (tested by recalc)."""
    full = abs(arc[1] - arc[0]) >= 360; n = seg if full else seg + 1; m = len(prof); V = []; F = []; MM = []
    for i in range(n):
        a = rad(arc[0] + (arc[1] - arc[0]) * i / seg); c, s_ = math.cos(a), math.sin(a)
        for r, h in prof: V.append((r * c, h, r * s_) if axis == "y" else (h, r * c, r * s_) if axis == "x" else (r * c, r * s_, h))
    for i in range(n if full else n - 1):
        for j in range(m if closed else m - 1):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j; f = [a, b, c, d]
            if prof[j][0] < 1e-6: f = [a, b, c]
            if prof[(j + 1) % m][0] < 1e-6: f = [a, b, d]
            F.append(f); MM.append(mats[j] if mats else mat)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; ly = bm.faces.layers.int.new("m"); names = sorted(set(MM))
    for f, k in zip(F, MM):
        try: q = bm.faces.new([vs[i] for i in f]); q[ly] = names.index(k)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update(); bm.faces.ensure_lookup_table()
    mm = [names[f[ly]] for f in bm.faces]; return from_bm(bm, mm, angle)


def tube(P, r, mat, seg=8, closed=False, caps=True, up=None, flat=1.0):
    """Round (or flattened) bar along points. r: number or list."""
    P = np.asarray(P, float); n = len(P); R = np.full(n, r) if np.isscalar(r) else np.asarray(r, float); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); V = []; Nn = []
    u = A(up if up is not None else ((0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)), float)
    for i in range(n):
        s = unit(np.cross(T[i], u)); u2 = unit(np.cross(s, T[i])); u = u2 if up is None else u
        for k in range(seg): a = 2 * math.pi * k / seg; V.append(P[i] + R[i] * (s * math.cos(a) + u2 * math.sin(a) * flat)); Nn.append(unit(s * math.cos(a) * flat + u2 * math.sin(a)))
    F = [(i * seg + k, i * seg + (k + 1) % seg, ((i + 1) % n) * seg + (k + 1) % seg, ((i + 1) % n) * seg + k) for i in range(n if closed else n - 1) for k in range(seg)]; V, Nn = A(V), A(Nn)
    g = Geo(); a = F[0]; nn = np.cross(V[a[1]] - V[a[0]], V[a[3]] - V[a[0]])
    if nn @ Nn[a[0]] < 0: F = [f[::-1] for f in F]
    g.add(V, F, mat, Nn[[i for f in F for i in f]])
    if caps and not closed:
        for e, s_ in ((0, -1), (n - 1, 1)):
            idx = list(range(e * seg, (e + 1) * seg)); Q = V[idx]; f = list(range(seg)); nrm = np.cross(Q[1] - Q[0], Q[2] - Q[1])
            if nrm @ (T[e] * s_) < 0: f = f[::-1]
            g.add(Q, [f], mat, np.tile(T[e] * s_, (seg, 1)))
    return g


def sweep(P, prof, mat, up=(0, 0, 1), closed=False, caps=True, angle=40, scale=None):
    """Sweeps a closed outline prof [(side, up)] along 3D points."""
    P = np.asarray(P, float); n, m = len(P), len(prof); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); U = np.asarray(up, float); V = []
    for i in range(n):
        uu = U[i] if U.ndim == 2 else U; s = unit(np.cross(T[i], uu)); u = np.cross(s, T[i]); k = 1 if scale is None else scale[i]; V += [P[i] + (s * a + u * b) * k for a, b in prof]
    F = [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n if closed else n - 1) for j in range(m)]
    if caps and not closed: F += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    return fixed(V, F, mat, angle)


def fixed(V, F, mat, angle=35):
    """Like smooth, but turns all faces outwards first (closed bodies)."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(v)) for v in V]
    for f in F:
        try: bm.faces.new([vs[int(i)] for i in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return from_bm(bm, mat, angle)


def grid(P, mat, angle=180, flip=False, uv=None, closed_u=False, closed_v=False):
    """Surface over a (nu, nv, 3) array of points."""
    P = np.asarray(P, float); a, b = P.shape[:2]; F = [(i * b + j, ((i + 1) % a) * b + j, ((i + 1) % a) * b + (j + 1) % b, i * b + (j + 1) % b) for i in range(a if closed_u else a - 1) for j in range(b if closed_v else b - 1)]; F = [f[::-1] for f in F] if flip else F; U = None
    if uv is not None: W = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing="ij"), -1).reshape(-1, 2); U = W[[i for f in F for i in f]]
    return smooth(P.reshape(-1, 3), F, mat, angle, U)


def subd(V, F, mat, levels=2, crease={}, angle=180, sharp=None):
    """Catmull-Clark of a small cage, for soft shapes (seats, mirrors, consoles)."""
    k = adapt(V, F, crease, max(2, levels), (15.0 if levels < 2 else 6.0, .0030 if levels < 2 else .0010)); return k.geo(mat)


def subbox(size, loc=(0, 0, 0), mat="Car_Seat", n=(1, 1, 1), hold=.25, rot=(0, 0, 0), levels=2, fn=None, crease=0.0):
    """Soft box (a subdivided cage with n divisions); hold = how close the edges stay to the corners (0 soft .. .5 hard); fn(p) moves cage points (unit cube coords -1..1 -> metres)."""
    ax = []
    for k in range(3): m = n[k]; ax.append(sorted({-1.0, 1.0, *([-1 + 2 * i / m for i in range(1, m)]), *([-(1 - hold), 1 - hold] if hold else [])}))
    idx, V, F = {}, [], []

    def vid(p):
        if p not in idx: idx[p] = len(V); V.append(p)
        return idx[p]
    for d in range(3):
        a, b = [(1, 2), (2, 0), (0, 1)][d]
        for s in (-1.0, 1.0):
            for i in range(len(ax[a]) - 1):
                for j in range(len(ax[b]) - 1):
                    q = []
                    for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): p = [0, 0, 0]; p[d] = s; p[a] = ax[a][u]; p[b] = ax[b][v]; q.append(vid(tuple(p)))
                    F.append(q if s > 0 else q[::-1])
    W = [fn(*p) if fn else (p[0] * size[0] / 2, p[1] * size[1] / 2, p[2] * size[2] / 2) for p in V]; return subd(W, F, mat, levels).moved(loc, rot)


def subdivide(V, F, crease, level, nlevel=None):
    """Limit surface of a cage: vertices and faces at one level, normals from a finer one. crease: {(i, j): 0..1}."""
    me = bpy.data.meshes.new("cage"); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.validate(); ob = bpy.data.objects.new("cage", me); bpy.context.scene.collection.objects.link(ob)
    if crease:
        at = me.attributes.new("crease_edge", "FLOAT", "EDGE"); c = {tuple(sorted(k)): w for k, w in crease.items()}; at.data.foreach_set("value", [c.get(tuple(sorted(e.vertices)), 0.0) for e in me.edges])
    md = ob.modifiers.new("s", "SUBSURF"); md.quality = 5; md.use_limit_surface = True; md.boundary_smooth = "ALL"; md.use_custom_normals = False

    def ev(l):
        md.levels = md.render_levels = l; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); v = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get("co", v); n = np.zeros(len(m.vertices) * 3); m.vertex_normals.foreach_get("vector", n)
        f = [tuple(p.vertices) for p in m.polygons]; bpy.data.meshes.remove(m); return v.reshape(-1, 3), f, n.reshape(-1, 3)
    v, f, n = ev(level)
    if nlevel and nlevel > level:
        v2, f2, n2 = ev(nlevel); kd = kdtree.KDTree(len(v2)); [kd.insert(p, i) for i, p in enumerate(v2)]; kd.balance(); n = n2[[kd.find(p)[1] for p in v]]
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return v, f, n


# ---------------------------------------------------------------------------------------------- skins that can be cut
class Skin:
    """A smooth sheet: vertices, polygons, one smooth normal per vertex."""
    def __init__(s, V, F, N): s.V, s.F, s.N = np.asarray(V, float), [tuple(f) for f in F], unit(N)

    def copy(s): return Skin(s.V.copy(), list(s.F), s.N.copy())
    def normals(s): return unit(A([s.N[list(f)].mean(0) for f in s.F])) if s.F else np.zeros((0, 3))
    def centers(s): return A([s.V[list(f)].mean(0) for f in s.F]) if s.F else np.zeros((0, 3))

    def split(s, poly, view, facing=.02, keep=None):
        """Cuts the outline into the sheet as seen in the view and returns a mask of the faces inside. keep: optional test on face centres (n, 3) -> bool."""
        P = np.asarray(poly, float); q = view.p(s.V); lo, hi = P.min(0), P.max(0); fn = s.normals() @ -view.d; ok = fn > facing
        if keep is not None: ok &= keep(s.centers())
        ins = np.zeros(len(s.F), bool); e0, e1 = P, np.roll(P, -1, 0); elo, ehi = np.minimum(e0, e1), np.maximum(e0, e1); near, test = [], []
        for i, f in enumerate(s.F):
            if not ok[i]: continue
            c = q[list(f)]; a, b = c.min(0), c.max(0)
            if (a > hi).any() or (b < lo).any(): continue
            hit = np.nonzero(((elo <= b + 1e-6) & (ehi >= a - 1e-6)).all(1))[0]; thin = abs(area2(c)) * 2 < 2.5e-4 * float(np.linalg.norm(c - np.roll(c, 1, 0), axis=1).max())          # slivers are only sorted, not cut
            if len(hit) and not thin: near.append((i, hit))
            else: test.append(i)
        if test: c = A([q[list(s.F[i])].mean(0) for i in test]); m = inside(P, c); ins[A(test)[m]] = True
        if not near: return ins
        base = len(s.V); addV, addN, kd, pend = [], [], {}, []; cell = lambda p: (int(math.floor(p[0] * 2e3)), int(math.floor(p[1] * 2e3)))

        def vid(p, V, N, corner=None):      # the same point in two neighbours becomes one vertex
            c = cell(p)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for r, k in kd.get((c[0] + dx, c[1] + dy), ()):
                        if abs(r[0] - p[0]) < 4e-6 and abs(r[1] - p[1]) < 4e-6: return k
            k = base + len(addV); addV.append(V); addN.append(N); kd.setdefault(c, []).append((p, k)); return k
        for i, _ in near:
            for v in s.F[i]:
                p = q[v]; c = cell(p); l = kd.setdefault(c, [])
                if not any(k == v for _, k in l): l.append((p, v))
        out, lost = {}, 0.0
        for i, hit in near:
            f = s.F[i]; n = len(f); g = f if view.hand > 0 else f[::-1]; Q = q[list(g)]; pt = {}; ed = []; co = [Vector(p) for p in Q]
            for h in hit:
                e = []
                for k in (int(h), int(h + 1) % len(P)):
                    if k not in pt: pt[k] = len(co); co.append(Vector(P[k]))
                    e.append(pt[k])
                ed.append(tuple(e))
            ov, oe, of, orv, ore, orf = delaunay_2d_cdt(co, ed, [list(range(n))], 3, 1e-7, True); ar = area2(Q); parts, su = [], 0.0
            for k, h in enumerate(of):
                if not orf[k]: continue
                R = A([ov[v] for v in h]); a = area2(R); su += abs(a)
                if abs(a) > 1e-10: parts.append((h, R))
            if abs(su - abs(ar)) > 1e-6 + 1e-3 * abs(ar) or not parts: lost += abs(ar); out[i] = [(f, bool(inside(P, interior_point(Q))[0]))]; continue
            ids = {}; L = list(g); res = []
            for h, R in parts:
                w = []
                for v, p in zip(h, R):
                    if v not in ids:
                        src = [x for x in orv[v] if x < n]
                        if src: ids[v] = L[src[0]]
                        else: k = mvc(Q, p); ids[v] = vid(p, k @ s.V[L], k @ s.N[L])
                    if not w or w[-1] != ids[v]: w.append(ids[v])
                if len(w) > 1 and w[0] == w[-1]: w.pop()
                if len(w) > 2: res.append((tuple(w if view.hand > 0 else w[::-1]), bool(inside(P, interior_point(R))[0])))
            out[i] = res
        F, I = [], []
        for i, f in enumerate(s.F):
            for h, k in out.get(i, [(f, ins[i])]): F.append(tuple(h)); I.append(bool(k))
        if addV: s.V = np.vstack([s.V, A(addV)]); s.N = np.vstack([s.N, unit(A(addN))])
        s.F = F
        if lost > 1e-3: print(f"  WARNING cut: {lost:.4f} m2 left whole", " < ".join(f"{os.path.basename(z.filename)}:{z.lineno}" for z in traceback.extract_stack()[-5:-1]), flush=True)
        return A(I, bool)

    def take(s, mask):
        F = [f for f, m in zip(s.F, mask) if m]; ids = sorted({v for f in F for v in f}); new = {v: i for i, v in enumerate(ids)}; return Skin(s.V[ids], [tuple(new[v] for v in f) for f in F], s.N[ids])

    def cut(s, poly, view, **k):
        """Takes the part inside the outline out of the sheet and returns it."""
        m = s.split(poly, view, **k); t = s.take(m); s.F = [f for f, i in zip(s.F, m) if not i]; return t

    def where(s, fn): return s.take(fn(s.centers()))

    def clean(s, d=.0012):
        """Joins vertices that lie closer than d along the open border, so lips get even rings."""
        L = s.loops(); mp = {}
        for lp in L:
            keep = lp[0]
            for v in lp[1:]:
                if np.linalg.norm(s.V[v] - s.V[keep]) < d and not (v == lp[-1] and False): mp[v] = keep
                else: keep = v
        if mp:
            def r(v):
                while v in mp and mp[v] != v: v = mp[v]
                return v
            F = []
            for f in s.F:
                g = []
                for v in f:
                    v = r(v)
                    if v not in g: g.append(v)
                if len(g) > 2: F.append(tuple(g))
            s.F = F
        return s

    def loops(s):
        """Open borders as vertex loops, the sheet on the left of the walk direction."""
        e = {}
        for f in s.F:
            for a, b in zip(f, f[1:] + f[:1]): e[(a, b)] = e.get((a, b), 0) + 1
        nx = {}
        for a, b in e:
            if (b, a) not in e: nx.setdefault(a, []).append(b)
        out = []
        while nx:
            a = next(iter(nx)); lp = [a]; cur = a
            while True:
                if cur not in nx: break
                b = nx[cur].pop()
                if not nx[cur]: del nx[cur]
                if b == a: break
                lp.append(b); cur = b
            if len(lp) > 2: out.append(lp)
        return sorted(out, key=lambda l: -len(l))

    def paths(s, sel):
        """Pieces of the open border whose points pass the test: [(vertex list, closed)]."""
        ok = sel(s.V); out = []
        for lp in s.loops():
            m = [bool(ok[v]) for v in lp]; n = len(lp)
            if all(m): out.append((lp, True)); continue
            if not any(m): continue
            k = m.index(False); r = []
            for i in range(1, n + 1):
                j = (k + i) % n
                if m[j]: r.append(lp[j])
                else:
                    if len(r) > 1: out.append((r, False))
                    r = []
        return out

    def rim(s, sel, prof, mat, into=None, closed=False, mats=None):
        """Like lip, only along the border pieces chosen by sel."""
        g = Geo()
        for lp, cl in s.paths(sel): g += border(s.V[lp], s.N[lp], prof, mat, into, closed, mats, open_path=not cl)
        return g

    def offset(s, d):
        d = np.asarray(d(s.V))[:, None] if callable(d) else d; return Skin(s.V + s.N * d, s.F, s.N)
    def flipped(s): return Skin(s.V, [f[::-1] for f in s.F], -s.N)

    def geo(s, mat, uv=None):
        """uv: function of (n, 3) points -> (n, 2), or None."""
        ids = [v for f in s.F for v in f]
        return Geo().add(s.V, s.F, mat, s.N[ids], uv(s.V)[ids] if uv else None) if s.F else Geo()

    def lip(s, prof, mat, into=None, loops=None, closed=False, pick=None, mats=None):
        """Strip along the open borders. prof: [(out, down[, angle[, into]])]: metres outwards in the sheet and below it; angle 0 = normal of the sheet, 90 = outwards, 180 = below.
        into: a fixed direction for the 4th value. pick(points) -> bool: only loops for which it is true."""
        g = Geo()
        for lp in (loops if loops is not None else s.loops()):
            P, N = s.V[lp], s.N[lp]
            if pick and not pick(P): continue
            g += border(P, N, prof, mat, into, closed, mats)
        return g

    def bvh(s): return BVHTree.FromPolygons([tuple(v) for v in s.V], s.F)


def interior_point(P):
    """Some point inside a simple polygon."""
    c = P.mean(0)
    if inside(P, c)[0]: return c
    a = np.roll(P, 1, 0); b = np.roll(P, -1, 0); s = 1 if area2(P) > 0 else -1
    for i in range(len(P)):
        cr = (P[i][0] - a[i][0]) * (b[i][1] - P[i][1]) - (P[i][1] - a[i][1]) * (b[i][0] - P[i][0])
        if cr * s > 1e-14:
            q = (a[i] + b[i] + P[i]) / 3
            if inside(P, q)[0]: return q
    return c


def mvc(P, x):
    """Mean value coordinates of x in polygon P: exact on edges, smooth inside."""
    d = P - x; r = np.linalg.norm(d, axis=1); n = len(P)
    i = int(r.argmin())
    if r[i] < 1e-9: w = np.zeros(n); w[i] = 1; return w
    e = np.roll(d, -1, 0) - d; el = np.maximum((e * e).sum(1), 1e-18); tt = np.clip(-(d * e).sum(1) / el, 0, 1); q = np.linalg.norm(d + e * tt[:, None], axis=1); j = int(q.argmin())
    if q[j] < 3e-5: w = np.zeros(n); w[j] += 1 - tt[j]; w[(j + 1) % n] += tt[j]; return w
    dn = np.roll(d, -1, 0); rn = np.roll(r, -1); cr = d[:, 0] * dn[:, 1] - d[:, 1] * dn[:, 0]; dt = (d * dn).sum(1); on = np.nonzero((np.abs(cr) < 1e-10 * (1 + r * rn)) & (dt < 0))[0]
    if len(on): i = on[0]; w = np.zeros(n); t = r[i] / (r[i] + rn[i]); w[i] = 1 - t; w[(i + 1) % n] = t; return w
    t = np.tan(np.arctan2(cr, dt) / 2); w = (t + np.roll(t, 1)) / r; q = w.sum(); w = w / q if abs(q) > 1e-9 else w * 0 + 9
    if w.min() > -.15 and w.max() < 1.15: return w
    best = None                             # a concave or thin polygon: use the triangle under the point, or the nearest one
    for a, b, c in tessellate_polygon([[Vector((*p, 0)) for p in P]]):
        A2, B2, C2 = P[a], P[b], P[c]; v0, v1, v2 = B2 - A2, C2 - A2, x - A2; de = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(de) < 1e-14: continue
        v = (v2[0] * v1[1] - v1[0] * v2[1]) / de; u = (v0[0] * v2[1] - v2[0] * v0[1]) / de; k = min(v, u, 1 - u - v)
        if best is None or k > best[0]: best = (k, (a, b, c), np.clip([1 - u - v, v, u], 0, 1))
    w = np.zeros(n)
    if best is None: w[int(r.argmin())] = 1; return w
    w[list(best[1])] = best[2] / best[2].sum(); return w


def frames(P, N, closed=True):
    """Outward in-sheet direction with mitre length along a border loop (sheet on the left)."""
    a = unit(P - np.roll(P, 1, 0)); b = unit(np.roll(P, -1, 0) - P)
    if not closed: a[0] = b[0]; b[-1] = a[-1]
    t1 = unit(np.cross(a, N)); t2 = unit(np.cross(b, N)); m = t1 + t2; l = np.linalg.norm(m, axis=1); m = np.where(l[:, None] > 1e-6, m / np.maximum(l, 1e-9)[:, None], t2); return m / np.clip((m * t1).sum(1), .5, 1)[:, None]


def border(P, N, prof, mat, into=None, closed=False, mats=None, open_path=False, turn=1):
    """Ring strip along a loop P with sheet normals N; see Skin.lip. closed: the profile closes on itself (a bar)."""
    P, N = np.asarray(P, float), unit(N); T = frames(P, N, not open_path) * turn; n, m = len(P), len(prof); pr = [tuple(p) + (0,) * (4 - len(p)) for p in prof]; I = np.zeros(3) if into is None else unit(A(into, float)); V, Q = [], []; Tu = unit(T)
    for a, b, g, c in pr:
        b = np.asarray(b(P))[:, None] if callable(b) else b; c = np.asarray(c(P))[:, None] if callable(c) else c
        V.append(P + T * a - N * b + I * c); Q.append(N * math.cos(rad(g)) + Tu * math.sin(rad(g)))
    V, Q = np.stack(V, 1).reshape(-1, 3), np.stack(Q, 1).reshape(-1, 3); auto = all(len(p) < 3 for p in prof); F, MM = [], []
    for i in range(n - 1 if open_path else n):
        k = (i + 1) % n
        for j in range(m if closed else m - 1): h = (j + 1) % m; f = (i * m + j, i * m + h, k * m + h, k * m + j); F.append(f if turn > 0 else f[::-1]); MM.append(mats[j] if mats else mat)
    if auto: return smooth(V, F, MM, 40)
    return Geo().add(V, F, MM, unit(Q)[[i for f in F for i in f]])


def round_lip(r=.0025, depth=.03, seg=2, start=0):
    """Profile of a rounded sheet edge that turns down into the gap."""
    return [(r * math.sin(rad(a)), r * (1 - math.cos(rad(a))), a) for a in np.linspace(start, 90, seg + 1)] + [(r, depth, 90)]


# ---------------------------------------------------------------------------------------------- body cage: top strip T, side band S, greenhouse side G
class Body:
    """Half cage of a car. Counts: J side rows, H hood pieces, M door-window pieces, a pillar pieces, D deck pieces, K strip columns.
    center[(x, z)]: J+1 fascia rows, H hood, a windscreen, M roof, a rear window, D deck, J tail (each adds its points after the shared one).
    S[j][c]: (x, y, z) for j = 0..J, c = 0..H+M+D. pillar_a, rail, pillar_c: inner points of the edge line (a-1, M+1, a-1)."""
    def __init__(s, J, H, M, a, D, K=4): s.J, s.H, s.M, s.a, s.D, s.K = J, H, M, a, D, K; s.C = H + M + D; s.crease = {}; s.gbulge = .0; s.crown = {}

    def build(s, center, S, pillar_a, rail, pillar_c, crown=2.2, fascia_pow=2.0, gfix=None, tfix=None, ridge={}):
        """ridge: {row: (x, y, z)} puts strip column K-1 on a given point; the columns inside follow it."""
        J, H, M, a, D, K, C = s.J, s.H, s.M, s.a, s.D, s.K, s.C; S = np.asarray(S, float); R = 2 * J + H + M + 2 * a + D + 1; assert len(center) == R, (len(center), R); assert S.shape == (J + 1, C + 1, 3), S.shape
        V, idx = [], {}

        def put(k, p): idx[k] = len(V); V.append(np.asarray(p, float)); return idx[k]
        for j in range(J + 1):
            for c in range(C + 1): put(("S", j, c), S[j, c])
        for q in range(1, a): put(("G", 0, q), pillar_a[q - 1]); put(("G", M, q), pillar_c[q - 1])
        for m in range(M + 1): put(("G", m, a), rail[m])
        for m in range(M + 1): idx[("G", m, 0)] = idx[("S", J, H + m)]
        gp = lambda m, q: V[idx[("G", m, q)]]
        for m in range(1, M):
            for q in range(1, a):
                u, v = m / M, q / a; p = (1 - v) * gp(m, 0) + v * gp(m, a) + (1 - u) * gp(0, q) + u * gp(M, q) - ((1 - u) * (1 - v) * gp(0, 0) + u * (1 - v) * gp(M, 0) + (1 - u) * v * gp(0, a) + u * v * gp(M, a)); p = p + A([0, s.gbulge * math.sin(math.pi * v), 0])
                put(("G", m, q), gfix(m, q, p) if gfix else p)
        edge = [("S", j, 0) for j in range(J + 1)] + [("S", J, h) for h in range(1, H + 1)] + [("G", 0, q) for q in range(1, a + 1)] + [("G", m, a) for m in range(1, M + 1)] + [("G", M, a - q) for q in range(1, a + 1)] + [("S", J, H + M + d) for d in range(1, D + 1)] + [("S", J - q, C) for q in range(1, J + 1)]
        s.edge = edge
        for i in range(R):
            idx[("T", i, K)] = idx[edge[i]]; e = V[idx[edge[i]]]; c0 = center[i]; KK = K
            if i in ridge: put(("T", i, K - 1), ridge[i]); e = A(ridge[i], float); KK = K - 1
            for k in range(KK):
                t = k / KK; w = t**(crown if J < i < R - J - 1 else fascia_pow); p = A([c0[0] + (e[0] - c0[0]) * w, e[1] * t, c0[1] + (e[2] - c0[1]) * w]); put(("T", i, k), tfix(i, k, p) if tfix else p)
        F = []
        for i in range(R - 1):
            for k in range(K): F.append([idx[("T", i, k)], idx[("T", i, k + 1)], idx[("T", i + 1, k + 1)], idx[("T", i + 1, k)]])
        for j in range(J):
            for c in range(C): F.append([idx[("S", j, c)], idx[("S", j, c + 1)], idx[("S", j + 1, c + 1)], idx[("S", j + 1, c)]])
        for m in range(M):
            for q in range(a): F.append([idx[("G", m, q)], idx[("G", m + 1, q)], idx[("G", m + 1, q + 1)], idx[("G", m, q + 1)]])
        s.V, s.F, s.idx, s.R = A(V), F, idx, R; return s

    def row(s, j, c0, c1): return [(s.idx[("S", j, c)], s.idx[("S", j, c + 1)]) for c in range(c0, c1)]
    def trow(s, i, k0=0, k1=None): return [(s.idx[("T", i, k)], s.idx[("T", i, k + 1)]) for k in range(k0, k1 or s.K)]
    def eline(s, i0, i1): return [(s.idx[s.edge[i]], s.idx[s.edge[i + 1]]) for i in range(i0, i1)]

    def set_crease(s, edges, w):
        for e in edges: s.crease[tuple(sorted(e))] = w

    def skin(s, level=4, fit=0.0, sculpt=None, tol=(.6, .0006)):
        """Mirrors the half cage, subdivides it. fit 0..1: pushes the cage so that the surface comes back towards the given points. sculpt(V) -> V moves the fine vertices."""
        n = len(s.V); mid = [abs(v[1]) < 1e-9 for v in s.V]; mp = {}; W = list(s.V)
        for i in range(n):
            if mid[i]: mp[i] = i
            else: mp[i] = len(W); W.append(s.V[i] * A([1, -1, 1]))
        F = [tuple(f) for f in s.F] + [tuple(mp[i] for i in f)[::-1] for f in s.F]; cr = dict(s.crease); cr.update({tuple(sorted((mp[a], mp[b]))): w for (a, b), w in s.crease.items()}); W = A(W); T = W.copy()
        if fit:
            for _ in range(3): L = subdivide(W, F, cr, 1)[0][:len(W)]; W = W + (T - L) * fit
        s.sk = adapt(W, F, cr, level, tol, sculpt); return s.sk

    def _face(s, f, u, v, what="GV"):
        g = s.sk.GG[f]; n = g.shape[0] - 1; Q = getattr(s.sk, what); a, b = min(int(v * n), n - 1), min(int(u * n), n - 1); fv, fu = v * n - a, u * n - b; return (Q[g[a, b]] * (1 - fu) + Q[g[a, b + 1]] * fu) * (1 - fv) + (Q[g[a + 1, b]] * (1 - fu) + Q[g[a + 1, b + 1]] * fu) * fv

    def tp(s, i, k):
        """Point of the finished surface on the top strip: row i, column k (fractions allowed)."""
        a = min(int(i), s.R - 2); b = min(int(k), s.K - 1); return s._face(a * s.K + b, k - b, i - a)

    def sp(s, j, c): a = min(int(j), s.J - 1); b = min(int(c), s.C - 1); return s._face((s.R - 1) * s.K + a * s.C + b, c - b, j - a)
    def gp(s, m, q): a = min(int(m), s.M - 1); b = min(int(q), s.a - 1); return s._face((s.R - 1) * s.K + s.J * s.C + a * s.a + b, m - a, q - b)


def adapt(W, F, crease, level=4, tol=(.6, .0006), sculpt=None):
    """Fine limit surface of an all-quad cage, then every cage face is split only where the normals need it (tol: degrees, metres). Small triangles count, exact shading."""
    V, G, N = subdivide(W, F, crease, level); n = 2**level
    if sculpt is not None:
        V = sculpt(V); me = bpy.data.meshes.new("n"); me.from_pydata([tuple(p) for p in V], [], G); q = np.zeros(len(V) * 3); me.vertex_normals.foreach_get("vector", q); N = q.reshape(-1, 3); bpy.data.meshes.remove(me)
    ring = [(0, x) for x in range(n)] + [(y, n - 1) for y in range(1, n)] + [(n - 1, x) for x in range(n - 2, -1, -1)] + [(y, 0) for y in range(n - 2, 0, -1)]; perm = np.zeros((n, n), int)      # Blender: the inner grid row by row, then the ring
    for i, (y, x) in enumerate([(y, x) for y in range(1, n - 1) for x in range(1, n - 1)] + ring): perm[y, x] = i
    G = np.asarray(G).reshape(len(F), n * n, 4)[:, perm]; top = int(np.argmax(V[:, 2])); flip = N[top][2] < 0; ct = math.cos(rad(tol[0])); blocks, used = [], set()
    if flip: N = -N
    for f in range(len(F)):
        g = np.zeros((n + 1, n + 1), int); q = G[f]; g[:n, :n] = q[..., 0]; g[:n, n] = q[:, n - 1, 1]; g[n, :n] = q[n - 1, :, 3]; g[n, n] = q[n - 1, n - 1, 2]; assert (q[:, 1:, 0] == q[:, :-1, 1]).all() and (q[1:, :, 0] == q[:-1, :, 3]).all(), "face order"
        P, M = V[g], N[g]; st = [(0, n, 0, n)]
        while st:
            a, b, c, d = st.pop(); p, m = P[a:b + 1, c:d + 1], M[a:b + 1, c:d + 1]; u = np.linspace(0, 1, b - a + 1)[:, None, None]; v = np.linspace(0, 1, d - c + 1)[None, :, None]; er = []
            for x, i in ((u, 0), (v, 1)):
                f0, f1 = (lambda z: (z[:1], z[-1:]))(p) if i == 0 else (p[:, :1], p[:, -1:]); g0, g1 = (m[:1], m[-1:]) if i == 0 else (m[:, :1], m[:, -1:]); mi = unit(g0 * (1 - x) + g1 * x); er.append(max(math.acos(min(1, float((mi * m).sum(-1).min()))) / rad(tol[0]), float(np.linalg.norm(f0 * (1 - x) + f1 * x - p, axis=-1).max()) / tol[1]))
            if b - a == 1: er[0] = 0
            if d - c == 1: er[1] = 0
            if max(er) <= 1: blocks.append((f, a, b, c, d)); used.update((g[a, c], g[a, d], g[b, d], g[b, c])); continue
            if er[0] >= er[1]: h = (a + b) // 2; st += [(a, h, c, d), (h, b, c, d)]
            else: h = (c + d) // 2; st += [(a, b, c, h), (a, b, h, d)]
        if f == 0: GG = np.zeros((len(F), n + 1, n + 1), int)
        GG[f] = g
    out = []
    for f, a, b, c, d in blocks:
        g = GG[f]; ring = [g[a, j] for j in range(c, d)] + [g[i, d] for i in range(a, b)] + [g[b, j] for j in range(d, c, -1)] + [g[i, c] for i in range(b, a, -1)]; r = [int(i) for i in ring if i in used]; out.append(tuple(r[::-1] if flip else r))
    ids = sorted({i for f in out for i in f}); new = {v: i for i, v in enumerate(ids)}; sk = Skin(V[ids], [tuple(new[i] for i in f) for f in out], N[ids]); sk.GG, sk.GV, sk.GN = GG, V, N; return sk


# ---------------------------------------------------------------------------------------------- materials (preview look), parts, export
def srgb(h): return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4 for x in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


ROWS = {}


def rows():
    if not ROWS: ROWS.update({k: v for k, v in json.load(open(ROOT + "/Tools/art/materials/cars.json", encoding="utf-8")).items() if k[0] != "_"})
    return ROWS


PAINT = {"Car_Paint": "7a1420", "Car_Paint2": "101114"}


def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    d = rows()[name]; m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); I = b.inputs; c = srgb(PAINT.get(name, d.get("color", "888888"))); I["Base Color"].default_value = (*c, 1); m.diffuse_color = (*c, 1)
    r = d.get("rough", .5); I["Roughness"].default_value = r if not isinstance(r, list) else sum(r) / 2; I["Metallic"].default_value = d.get("metal", 0); I["Coat Weight"].default_value = d.get("coat", 0); I["Coat Roughness"].default_value = .03
    if d.get("emit"): I["Emission Color"].default_value = (*c, 1); I["Emission Strength"].default_value = d.get("preview_emit", d["emit"] * .15)
    if d.get("tex_file"):
        p = f"{ROOT}/{d['tex_file']}"
        if os.path.exists(p):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p, check_existing=True); nt.links.new(t.outputs[0], I["Base Color"])
            if d.get("emit"): nt.links.new(t.outputs[0], I["Emission Color"])
    if "alpha" in d:
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .02; mx = nt.nodes.new("ShaderNodeMixShader"); fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5
        k = 1 - d["alpha"]; tr.inputs[0].default_value = (*(k * (x + (1 - x) * (.4 if d.get("tint") is None else 0)) for x in c), 1); nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); ge = nt.nodes.new("ShaderNodeNewGeometry"); cl = nt.nodes.new("ShaderNodeBsdfTransparent"); m2 = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(ge.outputs["Backfacing"], m2.inputs[0]); nt.links.new(mx.outputs[0], m2.inputs[1]); nt.links.new(cl.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], out.inputs[0]); m.surface_render_method = "BLENDED"; m.use_backface_culling = True
    return m


def outward(g):
    """Turns every face whose winding disagrees with its shading normals (the game draws one side only)."""
    g.flat(); V, N = g.V[0], g.N[0]; L = A([len(f) for f in g.F]); st = np.cumsum(np.r_[0, L[:-1]]); idx = np.fromiter((i for f in g.F for i in f), int, int(L.sum())); fid = np.repeat(np.arange(len(L)), L); nx = np.arange(len(idx)) + 1; nx[st + L - 1] = st; P = V[idx]; cr = np.cross(P, P[nx]); fn = np.zeros((len(L), 3)); np.add.at(fn, fid, cr); mn = np.zeros((len(L), 3)); np.add.at(mn, fid, N); bad = np.nonzero((fn * mn).sum(1) < 0)[0]
    U = g.U[0]
    for b in bad: a, e = st[b], st[b] + L[b]; g.F[b] = g.F[b][::-1]; N[a:e] = N[a:e][::-1]; U[a:e] = U[a:e][::-1]
    return len(bad)


def to_object(g, name, origin=(0, 0, 0)):
    """Geo -> Blender object with its own pivot; the object stands at the origin point."""
    outward(g); o = A(origin, float); me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in g.V[0] - o], [], g.F); names = sorted(set(g.M)); [me.materials.append(material(n)) for n in names]
    if len(me.polygons) != len(g.F): raise RuntimeError(name + ": faces lost")
    me.polygons.foreach_set("material_index", [names.index(m) for m in g.M]); me.polygons.foreach_set("use_smooth", [True] * len(g.F)); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", g.U[0].ravel()); me.update(); me.normals_split_custom_set([tuple(n) for n in g.N[0]])
    ob = bpy.data.objects.new(name, me); ob.location = o; bpy.context.scene.collection.objects.link(ob); return ob
