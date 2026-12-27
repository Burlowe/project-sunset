"""Shapes of the deco team on top of the shared kit: walls along curved lines with real openings, eyebrows, canopies, neon lettering, roof gear, lobby and terrace furniture, plants,
golden hour and night previews. Axes as in the kit: +X front, Y left, Z up, metres. An outline runs counter-clockwise, so its outside is on the right-hand side."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import random
from strokes import caps, script, art, spline, a as _arc2

sin, cos, pi, rad = lambda d: math.sin(math.radians(d)), lambda d: math.cos(math.radians(d)), math.pi, math.radians


class Kit(Kit):
    """The shared kit with a tube that also works along vertical lines (the frame is carried along the path)."""
    def add(self, verts, faces, mat, uv=None, smooth=False):
        mat = getattr(self, "swap", {}).get(mat, mat)                          # a building may fold rare materials into others, that saves draw work
        if not hasattr(self, "cost"): import collections; self.cost = collections.Counter()
        f = sys._getframe(1); n = sum(len(q) - 2 for q in faces)
        while f and f.f_code.co_filename.endswith(("kit.py",)) or (f and f.f_code.co_name in ("add", "tube", "bar", "pane", "<listcomp>", "<lambda>", "leaf", "slab", "band")): f = f.f_back
        self.cost[f.f_code.co_qualname if f else "?"] += n; super().add(verts, faces, mat, uv, smooth)

    def tube(self, path, r, mat, seg=8, closed=False):
        P = [Vector(p) for p in path]; P = [p for i, p in enumerate(P) if not i or (p - P[i - 1]).length > 1e-5]; n = len(P); V = []; N = None; last = None
        for i in range(n):
            a = (P[i] - P[i - 1]).normalized() if (i or closed) else (P[1] - P[0]).normalized(); b = (P[(i + 1) % n] - P[i]).normalized() if (i < n - 1 or closed) else a; t = a + b; t = a if t.length < .05 else t.normalized()
            if N is None: N = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
            else: N = (last.rotation_difference(t) @ N); N = (N - t * N.dot(t)).normalized()
            last = t; B = t.cross(N); m = b - a; e = min(2.2, 1 / max(.3, t.dot(a))) - 1; m = m.normalized() if m.length > 1e-4 else Vector((0, 0, 0))
            for j in range(seg): v = N * (r * math.cos(2 * pi * j / seg)) + B * (r * math.sin(2 * pi * j / seg)); V.append(P[i] + v + m * (v.dot(m) * e))
        self.add(V, [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % n) * seg + (j + 1) % seg, ((i + 1) % n) * seg + j) for i in range(n if closed else n - 1) for j in range(seg)], mat, smooth=True)
        if not closed: self.add(V, [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))], mat)


class Kit(Kit):
    def awning(self, w, d, h, loc, mat, yaw=0, drop=.22, frame="Trim_White", scallop=.12):
        """Fabric awning like the kit's, but with a real underside and stripes that run down the slope."""
        with self.at(loc, yaw):
            n = max(4, round(w / .25)); L = math.hypot(d, h)
            for o, g in ((0, 1), (.007, -1)):
                V, F, W = [], [], []
                for i in range(n):
                    y0, y1, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n, len(V); V += [(0, y0, -o), (0, y1, -o), (d - o, y0, -h - o), (d - o, y1, -h - o), (d - o, y1, -h - drop), (d - o, (y0 + y1) / 2, -h - drop - scallop * .5), (d - o, y0, -h - drop)]
                    for f, q in (((b, b + 2, b + 3, b + 1), ((y0, 0), (y0, L), (y1, L), (y1, 0))), ((b + 2, b + 6, b + 5, b + 4, b + 3), ((y0, L), (y0, L + drop), ((y0 + y1) / 2, L + drop + .06), (y1, L + drop), (y1, L)))): F.append(f if g > 0 else f[::-1]); W.append(list(q) if g > 0 else list(q)[::-1])
                self.add(V, F, mat, W)
                for s in (-1, 1): V = [(0, s * (w / 2 - o), 0), (d, s * (w / 2 - o), -h), (d, s * (w / 2 - o), -h - drop), (0, s * (w / 2 - o), -h - drop)]; f = (0, 3, 2, 1) if (s > 0) == (g > 0) else (0, 1, 2, 3); f = f[::-1]; self.add(V, [f], mat, [[(V[j][0], V[j][2]) for j in f]])
            self.tube([(0, -w / 2 + .02, -h - .03), (d - .03, -w / 2 + .02, -h - .03), (d - .03, w / 2 - .02, -h - .03), (0, w / 2 - .02, -h - .03)], .016, frame, 6)


def arc(cx, cy, r, a0, a1, step=7.5):
    n = max(2, math.ceil(abs(a1 - a0) / step - 1e-6)); return [(cx + r * cos(a0 + (a1 - a0) * i / n), cy + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def rnd(C, closed=True, step=7.5):
    """Outline with rounded corners: C = [(x, y) or (x, y, radius), ...]."""
    out, n = [], len(C)
    for i, c in enumerate(C):
        p = Vector(c[:2]); r = c[2] if len(c) > 2 else 0
        if not r or (not closed and i in (0, n - 1)): out.append(tuple(p)); continue
        a, b = (Vector(C[i - 1][:2]) - p), (Vector(C[(i + 1) % n][:2]) - p); la, lb = a.length, b.length; a.normalize(); b.normalize(); h = a.angle(b) / 2
        if h > pi / 2 - .02: out.append(tuple(p)); continue
        t = min(r / math.tan(h), la * .499, lb * .499); r = t * math.tan(h); q = p + (a + b).normalized() * (r / math.sin(h)); s, e = p + a * t - q, p + b * t - q
        a0 = math.atan2(s.y, s.x); d = (math.atan2(e.y, e.x) - a0 + pi) % (2 * pi) - pi; m = max(2, math.ceil(abs(math.degrees(d)) / step - 1e-6)); out += [(q.x + r * math.cos(a0 + d * j / m), q.y + r * math.sin(a0 + d * j / m)) for j in range(m + 1)]
    return out


class Path:
    """Flat line with a running length u; "out" is on its right-hand side."""
    def __init__(s, pts, closed=False):
        P = [Vector(q[:2]) for q in pts]; Q = [P[0]]; [Q.append(p) for p in P[1:] if (p - Q[-1]).length > 1e-4]
        if closed and (Q[0] - Q[-1]).length > 1e-4: Q.append(Q[0].copy())
        s.p, s.closed, s.s = Q, closed, [0.0]; [s.s.append(s.s[-1] + (b - a).length) for a, b in zip(Q, Q[1:])]; s.L = s.s[-1]
        D = [(b - a).normalized() for a, b in zip(Q, Q[1:])]; s.d = D; s.n = [Vector((d.y, -d.x)) for d in D]; n = len(D); s.vn = []
        for i in range(n + 1):
            a, b = (s.n[i - 1] if i else (s.n[-1] if closed else s.n[0])), (s.n[i] if i < n else (s.n[0] if closed else s.n[-1])); m = a + b; m = a if m.length < 1e-6 else m.normalized(); s.vn.append(m / max(.35, m.dot(a)))

    def seg(s, u):
        for i in range(len(s.d)):
            if u < s.s[i + 1] - 1e-6: return i
        return len(s.d) - 1

    def at(s, u, inn=0.0):
        """Point at length u, moved inwards by inn (negative = outwards)."""
        if u < 0: return s.p[0] + s.d[0] * u - s.n[0] * inn
        if u > s.L: return s.p[-1] + s.d[-1] * (u - s.L) - s.n[-1] * inn
        for i, v in enumerate(s.s):
            if abs(v - u) < 1e-5: return s.p[i] - s.vn[i] * inn
        i = s.seg(u); return s.p[i] + s.d[i] * (u - s.s[i]) - s.n[i] * inn

    def yaw(s, u): n = s.n[s.seg(u)]; return math.degrees(math.atan2(n.y, n.x))               # direction that looks out of the wall
    def cuts(s, a, b): return [a] + [v for v in s.s if a + 1e-4 < v < b - 1e-4] + [b]
    def sub(s, a, b, inn=0.0): return [tuple(s.at(u, inn)) for u in s.cuts(a, b)]
    def u(s, x, y):
        """Length at the point of the line that is nearest to (x, y)."""
        q = Vector((x, y)); best = (1e9, 0)
        for i, d in enumerate(s.d): t = max(0, min(s.s[i + 1] - s.s[i], (q - s.p[i]).dot(d))); best = min(best, ((s.p[i] + d * t - q).length, s.s[i] + t))
        return best[1]
    def span(s, p, q): return s.u(*p), s.u(*q)


class Slot:
    """A hole in a path wall: u 0..w along the wall, y inwards from the outer face, z 0..h."""
    def __init__(s, k, path, u0, u1, z0, z1, t): s.k, s.path, s.u0, s.w, s.z0, s.h, s.t = k, path, u0, u1 - u0, z0, z1 - z0, t
    def pt(s, u, y, z): p = s.path.at(s.u0 + u, y); return (p.x, p.y, s.z0 + z)
    def bar(s, a, b, z0, z1, y0, y1, mat): bar(s.k, s.path, s.u0 + a, s.u0 + b, s.z0 + z0, s.z0 + z1, y0, y1, mat)
    def pane(s, a, b, z0, z1, y, mat):
        U = s.path.cuts(s.u0 + a, s.u0 + b); V = [(*s.path.at(u, y), s.z0 + z) for u in U for z in (z0, z1)]; n = len(U)
        s.k.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], mat, [[(U[i], s.z0 + z0), (U[i + 1], s.z0 + z0), (U[i + 1], s.z0 + z1), (U[i], s.z0 + z1)] for i in range(n - 1)], smooth=True)
    def frame(s): return s.k.at((*s.path.at(s.u0 + s.w / 2), s.z0), s.path.yaw(s.u0 + s.w / 2))     # local: +x out of the wall, y left, middle of the hole


def bar(k, path, a, b, z0, z1, y0, y1, mat):
    """Box that follows the path from a to b, between the depths y0 (outside) and y1 (inside)."""
    U = path.cuts(a, b); V = []
    for u in U: p, q = path.at(u, y0), path.at(u, y1); V += [(p.x, p.y, z0), (p.x, p.y, z1), (q.x, q.y, z1), (q.x, q.y, z0)]
    F, W = [], []
    for i in range(len(U) - 1):
        o = 4 * i
        for j in range(4): F.append((o + j, o + 4 + j, o + 4 + (j + 1) % 4, o + (j + 1) % 4)); c = [z0, z0 + (z1 - z0), z1 + (y1 - y0), z1 + (y1 - y0) + (z1 - z0), 2 * (z1 + y1 - y0) - z0]; W.append([(U[i], c[j]), (U[i + 1], c[j]), (U[i + 1], c[j + 1]), (U[i], c[j + 1])])
    e = 4 * (len(U) - 1); F += [(0, 1, 2, 3), (e + 3, e + 2, e + 1, e)]; W += [[(0, z0), (0, z1), (y1 - y0, z1), (y1 - y0, z0)], [(y1 - y0, z0), (y1 - y0, z1), (0, z1), (0, z0)]]; k.add(V, F, mat, W, smooth=True)


def thin(k, V, F, mat, t=.002, uv=None, back=None):
    """Two-sided thin sheet: F is the visible side, the other side lies t behind it with the same diagonals, so the two never cross."""
    V = [Vector(v) for v in V]; T, W = [], []
    for i, f in enumerate(F):
        for j in range(1, len(f) - 1): T.append((f[0], f[j], f[j + 1])); W.append(uv and [uv[i][0], uv[i][j], uv[i][j + 1]])
    N = [Vector((0, 0, 0)) for _ in V]
    for a, b, c in T: n = (V[b] - V[a]).cross(V[c] - V[a]); N[a] += n; N[b] += n; N[c] += n
    k.add(V, T, mat, W if uv else None, smooth=True); k.add([v - (n.normalized() if n.length > 1e-12 else n) * t for v, n in zip(V, N)], [q[::-1] for q in T], back or mat, [w[::-1] for w in W] if uv else None, smooth=True)


def tin(k, a, b, y0, y1, mat="Metal_Rust", wave=.13, h=.032, t=.02):
    """Corrugated sheet between the lines a = (x, z) and b = (x, z), from y0 to y1, closed at its edges."""
    n = max(4, round((y1 - y0) / wave * 4)); Z = [h / 2 * math.sin(i * pi / 2 + .4) for i in range(n + 1)]; Y = [y0 + (y1 - y0) * i / n for i in range(n + 1)]; V = [(x, y, z + d - o) for y, d in zip(Y, Z) for x, z in (a, b) for o in (0, t)]; s = 1 if b[0] > a[0] else -1; F = []
    for i in range(n): p = 4 * i; F += [(p, p + 2, p + 6, p + 4), (p + 1, p + 5, p + 7, p + 3), (p + 2, p + 3, p + 7, p + 6), (p + 1, p, p + 4, p + 5)]
    F += [(0, 1, 3, 2), (4 * n, 4 * n + 2, 4 * n + 3, 4 * n + 1)]; k.add(V, F if s > 0 else [f[::-1] for f in F], mat, smooth=True)


# ------------------------------------------------------------------ walls, slabs, bands
def wall(k, path, z0, z1, mat, ops=(), t=.3, inner=None, reveal=None, u0=0, u1=None):
    """Wall along the path. ops: (a, b, z0, z1, draw) with absolute heights; draw(k, slot) fills the hole (None = empty hole). inner: material of the inside face (walk-in rooms)."""
    a0, a1 = u0, path.L if u1 is None else u1; ops = [o for o in ops if o[1] > a0 and o[0] < a1]; near = lambda L: [v for i, v in enumerate(L) if not i or v - L[i - 1] > 1e-4]
    U = near(sorted([*path.cuts(a0, a1), *[o[0] for o in ops], *[o[1] for o in ops]])); r = reveal or mat
    def q(a, b, c, d, y, m, rev=False):
        A, B = path.at(a, y), path.at(b, y); V = [(A.x, A.y, c), (B.x, B.y, c), (B.x, B.y, d), (A.x, A.y, d)]; W = [(a, c), (b, c), (b, d), (a, d)]; k.add(V, [(3, 2, 1, 0) if rev else (0, 1, 2, 3)], m, [W[::-1] if rev else W], smooth=True)
    for a, b in zip(U, U[1:]):
        m = (a + b) / 2; hs = sorted((max(z0, o[2]), min(z1, o[3])) for o in ops if o[0] < m < o[1]); z = z0
        for c, d in hs + [(z1, z1)]:
            if c > z + 1e-4: q(a, b, z, c, 0, mat); inner and q(a, b, z, c, t, inner, True)
            z = max(z, d)
        for c, d in hs:                                                      # soffit and sill of the hole
            A, B, C, D = path.at(a), path.at(b), path.at(b, t), path.at(a, t)
            k.add([(*A, d), (*B, d), (*C, d), (*D, d)], [(3, 2, 1, 0)], r, [[(a, t), (b, t), (b, 0), (a, 0)]])
            if c > z0 + 1e-3: k.add([(*A, c), (*B, c), (*C, c), (*D, c)], [(0, 1, 2, 3)], r, [[(a, 0), (b, 0), (b, t), (a, t)]])
    for a, b, c, d, *f in ops:
        for u, s in ((a, 1), (b, -1)):
            A, B = path.at(u), path.at(u, t); F = (0, 1, 2, 3) if s > 0 else (3, 2, 1, 0); W = [(0, c), (t, c), (t, d), (0, d)]; k.add([(*A, c), (*B, c), (*B, d), (*A, d)], [F], r, [W if s > 0 else W[::-1]])
        if f and f[0]: f[0](k, Slot(k, path, a, b, c, d, t), *f[1:])


def under(k, path, z, mat, d=.6):
    """Closes the lower edge of a storey that hangs over the one below."""
    U = path.s if path.closed else path.cuts(0, path.L); V = [(*path.at(u, y), z) for u in U for y in (-.0, d)]; k.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(U) - 1)], mat)


def slab(k, poly, z0, z1, mat, b=.03, under=None, top=None):
    """Flat plate with soft edges at top and bottom (canopies, eyebrows, steps, porches)."""
    s = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); P = list(poly) if s > 0 else list(poly)[::-1]; n = len(P); b = min(b, (z1 - z0) * .45); Q = inset(P, b) if b else P; R = [(Q, z0), (P, z0 + b), (P, z1 - b), (Q, z1)] if b else [(P, z0), (P, z1)]
    k.add([(*p, z) for L, z in R for p in L], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(R) - 1) for i in range(n)], mat, smooth=True)
    k.add([(*p, z1) for p in Q], [tuple(range(n))], top or mat); k.add([(*p, z0) for p in Q], [tuple(range(n))[::-1]], under or mat)


def brow_poly(path, a, b, out, inn=.0, r=.3):
    O = [tuple(path.at(u, -out)) for u in path.cuts(a, b)]; O[0] = (*O[0], r); O[-1] = (*O[-1], r); return rnd([tuple(path.at(a, inn))] + O + [tuple(path.at(b, inn))] + ([tuple(path.at(u, inn)) for u in path.cuts(a, b)[1:-1]][::-1] if len(path.cuts(a, b)) > 2 else []))


def brow(k, path, a, b, z, out=.6, h=.12, mat="Trim_White", neon=None, r=.3, groove=None):
    """Eyebrow over windows: thin plate with rounded ends, optional light line on its edge."""
    slab(k, brow_poly(path, a, b, out, .02, min(r, out * .95)), z, z + h, mat, b=.025)
    if groove: slab(k, brow_poly(path, a + .12, b - .12, out - .1, .02, min(r, out * .8)), z - .05, z + .01, groove, b=0)
    if neon: edge(k, path, a, b, z + h * .5, out + .03, neon, r)


def edge(k, path, a, b, z, out, neon, r=.3, tube=.02, ret=0):
    """Neon line along a plate made with the same numbers."""
    P = brow_poly(path, a, b, out, ret, min(r, abs(out) * .95) if out > .1 else 0); i = len(path.cuts(a, b)) - 2; P = P[1:len(P) - 1 - max(0, i)] if out > .1 else path.sub(a, b, -out); k.tube([(*p, z) for p in P], tube, neon, 6)


def band(k, path, z, h, out, mat, a=None, b=None, prof=None, inn=.0):
    """Moulding along the wall: a soft rectangle, or prof [(out, up), ...] counter-clockwise."""
    a, b = 0 if a is None else a, path.L if b is None else b; c = min(.02, out * .3, h * .3); full = path.closed and a <= 0 and b >= path.L; P = path.sub(a, b)
    k.sweep(prof or [(-inn, 0), (out - c, 0), (out, c), (out, h - c), (out - c, h), (-inn, h)], [(*p, z) for p in (P[:-1] if full else P)], mat, closed=full, smooth=True)


def stripes(k, path, z, n=3, gap=.17, h=.07, out=.045, mat="Trim_White", a=None, b=None):
    """Speed lines: a few parallel half-round bands."""
    for i in range(n): band(k, path, z + i * gap, h, out, mat, a, b, [(0, 0), (out * .7, h * .12), (out, h * .5), (out * .7, h * .88), (0, h)])


def parapet(k, path, z0, z1, mat, cap="Trim_White", t=.25, over=.06, ch=.09, roof=None, zr=None):
    """Upper edge of a roof: outer and inner face, coping; roof: material of the flat roof inside at height zr."""
    n = len(path.p) - 1
    for i in range(n):
        for y, rev in ((0, False), (t, True)):
            A, B = path.at(path.s[i], y), path.at(path.s[i + 1], y); lo = z0 if not rev else (zr or z0); W = [(path.s[i], lo), (path.s[i + 1], lo), (path.s[i + 1], z1), (path.s[i], z1)]; k.add([(*A, lo), (*B, lo), (*B, z1), (*A, z1)], [(3, 2, 1, 0) if rev else (0, 1, 2, 3)], mat, [W[::-1] if rev else W], smooth=True)
    if not path.closed: [k.add([(*path.at(u), z0), (*path.at(u, t), z0), (*path.at(u, t), z1), (*path.at(u), z1)], [(0, 1, 2, 3) if s else (3, 2, 1, 0)], mat) for u, s in ((0, 1), (path.L, 0))]
    P = [path.at(u) for u in path.s[:-1 if path.closed else None]]; k.sweep([(-t - over, -.0), (over, 0), (over, ch - .025), (over - .025, ch), (-t - over + .025, ch), (-t - over, ch - .025)], [(*p, z1) for p in P], cap, closed=path.closed, smooth=True)
    if roof: P = [tuple(path.at(u, t - .01)) for u in path.s[:-1]]; k.add([(*p, zr) for p in P], [tuple(range(len(P)))], roof)


# ------------------------------------------------------------------ windows and doors (all are factories: they return draw(k, slot))
def win(cols=None, rows=1, frame="Trim_White", glass="Glass_Window", y=.15, fw=.065, thin=.026, sill=.09, leaf=True, transom=0, ac=False, surround=None, hood=None):
    """Framed window; rows: thin horizontal bars per casement (the deco look); works on curves too."""
    def draw(k, S):
        n = cols or max(1, round(S.w / .95)); w, h = S.w, S.h; S.bar(0, w, 0, fw, y - .05, y + .03, frame); S.bar(0, w, h - fw, h, y - .05, y + .03, frame)
        for i in range(n + 1): u = w * i / n; c = fw * (1 if i in (0, n) else .55); S.bar(max(0, u - c), min(w, u + c), fw, h - fw, y - .05, y + .03, frame)
        ht = h - transom if transom else h
        if transom: S.bar(fw, w - fw, ht - .03, ht + .03, y - .04, y + .02, frame)
        for i in range(n):
            a, b = w * i / n + fw * (1 if i == 0 else .55), w * (i + 1) / n - fw * (1 if i == n - 1 else .55)
            if leaf:
                for p, q in ((a, a + .035), (b - .035, b)): S.bar(p, q, fw, ht - fw * .5, y - .015, y + .025, frame)
                for p, q in ((fw, fw + .04), (ht - fw * .5 - .035, ht - fw * .5)): S.bar(a, b, p, q, y - .015, y + .025, frame)
            for j in range(1, rows): z = fw + (ht - 1.5 * fw) * j / rows; S.bar(a, b, z - thin / 2, z + thin / 2, y - .012, y + .012, frame)
        S.pane(0, w, 0, h, y + .012, glass)
        if sill: S.bar(-.07, w + .07, -.055, .0, -sill, y - .04, frame)
        if surround: [S.bar(p, q, r, s, -.045, .0, surround) for p, q, r, s in ((-.11, 0, -.0, h + .11), (w, w + .11, -.0, h + .11), (0, w, h, h + .11))]
        if ac:
            with S.frame():
                k.box((.62, .66, .42), (.08, w * .0, .28), "Metal_Grey", bevel=.015); [k.box((.012, .56, .014), (.394, 0, .13 + .045 * i), "Metal_Dark") for i in range(7)]; k.tube([(.3, .2, .05), (.0, .2, -.3)], .012, "Metal_Dark", 5); k.tube([(.3, -.2, .05), (.0, -.2, -.3)], .012, "Metal_Dark", 5)
    return draw


def jalousie(frame="Trim_White", y=.12, sill=.07, glass="Glass_Window"):
    """Old Florida louvre window: tilted glass slats."""
    def draw(k, S):
        f = .05; w, h = S.w, S.h; n = max(3, round(h / .11)); m = max(1, round(w / .8)); S.bar(0, w, 0, f, y - .04, y + .06, frame); S.bar(0, w, h - f, h, y - .04, y + .06, frame); [S.bar(max(0, w * i / m - f * .6), min(w, w * i / m + f * .6), f, h - f, y - .04, y + .06, frame) for i in range(m + 1)]
        for i in range(n): z = f + (h - 2 * f) * i / n; A, B, C, D = S.pt(f, y - .03, z), S.pt(w - f, y - .03, z), S.pt(w - f, y + .03, z + .105), S.pt(f, y + .03, z + .105); k.add([A, B, C, D], [(0, 1, 2, 3)], glass, [[(S.u0, S.z0 + z), (S.u0 + w, S.z0 + z), (S.u0 + w, S.z0 + z + .1), (S.u0, S.z0 + z + .1)]])
        S.bar(0, w, 0, h, y + .055, y + .07, "Metal_Dark")
        if sill: S.bar(-.05, w + .05, -.05, 0, -sill, y - .03, frame)
    return draw


def porthole(ring="Trim_White", glass="Glass_Window", bars=True, wallmat=None, big=.13, y=.14):
    """Round window; the hole in the wall must be square."""
    def draw(k, S):
        n = 32; w = S.w; r = w / 2 - .012; c = w / 2; A = [2 * pi * (i + .5) / n for i in range(n)]
        sq = [(c + c * math.cos(t) / max(abs(math.cos(t)), abs(math.sin(t))), c + c * math.sin(t) / max(abs(math.cos(t)), abs(math.sin(t)))) for t in A]; R = [(c + r * math.cos(t), c + r * math.sin(t)) for t in A]
        P = lambda L, d: [S.pt(p, d, q) for p, q in L]; U = lambda L: [(S.u0 + p, S.z0 + q) for p, q in L]; o, i_ = U(sq), U(R)
        k.add(P(sq, 0) + P(R, 0), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], wallmat, [[o[i], o[(i + 1) % n], i_[(i + 1) % n], i_[i]] for i in range(n)])
        for e in (45, 135, 225, 315):                                        # the four little corner triangles
            j = int((e / 360) * n - .5); q = (c + c * (1 if cos(e) > 0 else -1), c + c * (1 if sin(e) > 0 else -1)); T = [sq[j], q, sq[(j + 1) % n]]; k.add(P(T, 0), [(0, 1, 2)], wallmat, [U(T)])
        def ringm(prof, mat): k.add([S.pt(c + a * math.cos(t), d, c + a * math.sin(t)) for t in A for a, d in prof], [(i * len(prof) + j, i * len(prof) + j + 1, ((i + 1) % n) * len(prof) + j + 1, ((i + 1) % n) * len(prof) + j)[::-1] for i in range(n) for j in range(len(prof) - 1)], mat, smooth=True)
        ringm([(r - .06, y), (r - .06, -.03), (r - .03, -.06), (r + big * .5, -.065), (r + big - .03, -.045), (r + big, 0)][::-1], ring); D = [(c + (r - .05) * math.cos(t), c + (r - .05) * math.sin(t)) for t in A]; k.add(P(D, y), [tuple(range(n))], glass, [U(D)])
        if bars: S.bar(.05, w - .05, c - .014, c + .014, y - .03, y, ring); S.bar(c - .014, c + .014, .05, w - .05, y - .03, y, ring)
    return draw


def blocks(mat="Deco_GlassBlock", size=.2, y=.06, joint="Trim_White"):
    """Glass block wall."""
    def draw(k, S):
        n, m = max(1, round(S.w / size)), max(1, round(S.h / size)); a, b = S.w / n, S.h / m; S.pane(0, S.w, 0, S.h, y + .03, joint); g = .008; e = .022; d = .028
        for i in range(n):
            for j in range(m):
                p, q, r, s = i * a + g, (i + 1) * a - g, j * b + g, (j + 1) * b - g; k.add([S.pt(p, y + .03, r), S.pt(q, y + .03, r), S.pt(q, y + .03, s), S.pt(p, y + .03, s), S.pt(p + e, y + .03 - d, r + e), S.pt(q - e, y + .03 - d, r + e), S.pt(q - e, y + .03 - d, s - e), S.pt(p + e, y + .03 - d, s - e)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mat, smooth=False)
    return draw


def grille(mat="Metal_Grey", y=.05, gap=.07):
    def draw(k, S):
        f = .035; w, h = S.w, S.h; S.bar(0, w, 0, h, y + .08, y + .1, "Metal_Dark"); S.bar(0, w, 0, f, 0, y + .04, mat); S.bar(0, w, h - f, h, 0, y + .04, mat); S.bar(0, f, f, h - f, 0, y + .04, mat); S.bar(w - f, w, f, h - f, 0, y + .04, mat); n = max(2, int((h - 2 * f) / gap))
        for i in range(n): z = f + (h - 2 * f) * i / n; k.add([S.pt(f, y - .02, z), S.pt(w - f, y - .02, z), S.pt(w - f, y + .04, z + gap * .8), S.pt(f, y + .04, z + gap * .8)], [(0, 1, 2, 3)], mat)
    return draw


def door(n=2, frame="Trim_White", leaf="Metal_Dark", glass="Glass_Store", y=.2, transom=.0, pull="Trim_Chrome", style="deco", kick=.28, side=0.0):
    """Glazed entrance doors. side: width of a fixed side light left and right. style: deco (half-moon pulls), port (round window in a solid leaf), solid."""
    def draw(k, S):
        f = .07; w, h = S.w, S.h; S.bar(0, f, 0, h, y - .06, y + .06, frame); S.bar(w - f, w, 0, h, y - .06, y + .06, frame); S.bar(f, w - f, h - f, h, y - .06, y + .06, frame); hd = h - transom if transom else h - f
        if transom: S.bar(f, w - f, hd, hd + .07, y - .06, y + .06, frame); S.pane(f, w - f, hd + .07, h - f, y, glass); [S.bar(u - .015, u + .015, hd + .07, h - f, y - .02, y + .02, frame) for u in np.linspace(f, w - f, max(2, round(w / .7)) + 1)[1:-1]]
        a, b = f, w - f
        if side:
            for p, q in ((f, f + side), (w - f - side, w - f)): S.bar(p, q, 0, .4, y - .03, y + .03, leaf); S.pane(p, q, .4, hd, y, glass); [S.bar(p, q, z - .015, z + .015, y - .02, y + .02, frame) for z in (hd * .45, hd * .72)]
            S.bar(f + side, f + side + f, 0, hd, y - .06, y + .06, frame); S.bar(w - 2 * f - side, w - f - side, 0, hd, y - .06, y + .06, frame); a, b = a + side + f, b - side - f
        lw = (b - a) / n
        for i in range(n):
            p, q = a + i * lw + .006, a + (i + 1) * lw - .006
            if style == "deco":
                for c, d in ((p, p + .085), (q - .085, q)): S.bar(c, d, .01, hd - .01, y - .024, y + .024, leaf)
                S.bar(p, q, .01, kick, y - .024, y + .024, leaf); S.bar(p, q, hd - .13, hd - .01, y - .024, y + .024, leaf); S.pane(p + .08, q - .08, kick, hd - .12, y, glass); S.bar(p + .1, q - .1, .05, kick - .05, y - .03, y, pull)
            else:
                S.bar(p, q, .01, hd - .01, y - .024, y + .024, leaf)
                if style == "port":
                    c = (p + q) / 2; r = .2; z = 1.55; A = [2 * pi * j / 20 for j in range(20)]; k.add([S.pt(c + m * math.cos(t), d, z + m * math.sin(t)) for t in A for m, d in ((r + .04, y - .024), (r + .03, y - .05), (r, y - .045))], [(j * 3 + e, ((j + 1) % 20) * 3 + e, ((j + 1) % 20) * 3 + e + 1, j * 3 + e + 1) for j in range(20) for e in (0, 1)], pull, smooth=True); k.add([S.pt(c + r * math.cos(t), y - .03, z + r * math.sin(t)) for t in A], [tuple(range(20))], "Glass_Window" if glass == "Glass_Store" else glass)
                elif style == "panel": [S.bar(p + .1, q - .1, c, d, y - .034, y - .02, leaf) for c, d in ((.12, .85), (.95, hd - .14))]
            s = 1 if (i % 2 == 0 and n > 1) else -1; e = q - .05 if s > 0 else p + .05
            if pull and style != "service":
                if style == "deco" and n > 1: k.tube([S.pt(e - s * .24 * sin(t), y - .075, 1.12 - .24 * cos(t)) for t in range(0, 181, 15)], .014, pull, 6); [k.tube([S.pt(e, y - .075, z), S.pt(e, y - .02, z)], .012, pull, 6) for z in (.88, 1.36)]
                else: k.tube([S.pt(e, y - .07, .92), S.pt(e, y - .07, 1.32)], .013, pull, 6); [k.tube([S.pt(e, y - .07, z), S.pt(e, y - .02, z)], .01, pull, 6) for z in (.96, 1.28)]
            elif style == "service": k.box((.05, .05, .16), S.pt(e, y - .045, 1.02), "Trim_Chrome", yaw=S.path.yaw(S.u0 + e)); k.tube([S.pt(e, y - .07, 1.04), S.pt(e - s * .12, y - .07, 1.04)], .011, "Trim_Chrome", 6)
        S.bar(0, w, -.005, .02, y - .12, y + .1, "Metal_Grey" if "Metal_Grey" in k.names else leaf)
    return draw


def shop(cols=None, base=.45, frame="Trim_White", glass="Glass_Store", basemat=None, y=.12, transom=0, fw=.06):
    """Big shop window on a low plinth; follows curves."""
    def draw(k, S):
        w, h = S.w, S.h; n = cols or max(1, round(w / 1.7)); base and S.bar(0, w, 0, base, .03, y + .12, basemat or frame); base and S.bar(-.0, w, base, base + .05, -.03, y + .14, frame); b = base + .05 if base else 0; S.bar(0, w, b, b + fw, y - .04, y + .04, frame); S.bar(0, w, h - fw, h, y - .04, y + .04, frame)
        for i in range(n + 1): u = w * i / n; S.bar(max(0, u - fw / 2 - (.02 if i in (0, n) else 0)), min(w, u + fw / 2 + (.02 if i in (0, n) else 0)), b, h, y - .04, y + .04, frame)
        if transom: S.bar(0, w, h - transom - .025, h - transom + .025, y - .035, y + .035, frame)
        S.pane(0, w, b, h, y, glass)
    return draw


def shutter(mat="Metal_Grey", y=.12, box=.3, tag=False):
    """Closed roll-up shutter."""
    def draw(k, S):
        w, h = S.w, S.h; n = int((h - box) / .1); S.bar(0, w, h - box, h, y - .1, y + .1, mat); S.bar(0, .07, 0, h - box, y - .06, y + .05, mat); S.bar(w - .07, w, 0, h - box, y - .06, y + .05, mat)
        P = [(z, d) for i in range(n) for z, d in ((i * .1, y + .03), (i * .1 + .02, y), (i * .1 + .08, y), (i * .1 + .1, y + .03))]; V = [S.pt(u, d, z * (h - box) / (n * .1)) for z, d in P for u in (.05, w - .05)]; k.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)], mat); S.bar(.05, w - .05, 0, .08, y - .03, y + .04, mat); k.box((.03, .14, .03), S.pt(w / 2, y - .05, .1), "Trim_Chrome", yaw=S.path.yaw(S.u0 + w / 2))
    return draw


# ------------------------------------------------------------------ columns, rails, lamps
def column(k, x, y, z0, z1, r, mat, rings=1, base=None, seg=18):
    h = z1 - z0; P = [(r * 1.28, 0), (r * 1.28, .1), (r * 1.2, .13), (r, .16)]; [P.extend([(r, h - .5 - i * .13), (r + .03, h - .485 - i * .13), (r + .03, h - .43 - i * .13), (r, h - .415 - i * .13)]) for i in range(rings)[::-1]]
    P += [(r, h - .14), (r * 1.12, h - .1), (r * 1.3, h - .05), (r * 1.3, h)]; k.lathe(P, (x, y, z0), mat, seg)
    if base: k.cyl(r * 1.45, .06, (x, y, z0), base, seg)


def pipe_rail(k, P, h=1.0, mat="Trim_White", n=3, r=.024, post=1.5):
    """Ship railing: round top rail, thinner lines, posts with small feet. P: 3D floor points."""
    P = [Vector(p) for p in P]; Z = lambda z: Vector((0, 0, z)); k.tube([p + Z(h) for p in P], r, mat, 8); [k.tube([p + Z(h * (i + .6) / (n + .4)) for p in P], r * .55, mat, 6) for i in range(n)]; L = 0; posts(k, P, h, mat, r * .85, post)


def posts(k, P, h, mat, r, gap):
    T = sum((b - a).length for a, b in zip(P, P[1:])); n = max(1, round(T / gap)); q = [T * i / n for i in range(n + 1)]; s = 0
    for a, b in zip(P, P[1:]):
        d = (b - a).length
        while q and q[0] <= s + d + 1e-4: p = a + (b - a) * ((q[0] - s) / d); k.cyl(r, h, p, mat, 8, caps=False); k.cyl(r * 2.2, .015, p, mat, 10); q.pop(0)
        s += d


def deco_rail(k, P, h=1.0, mat="Trim_White", w=1.3, style="fan"):
    """Railing with deco ironwork panels (fan, circle or step pattern) between posts."""
    for a, b in zip(P, P[1:]):
        a, b = Vector(a), Vector(b); d = b - a; L = d.length; n = max(1, round(L / w)); e = L / n
        with k.at(a, math.degrees(math.atan2(d.y, d.x))):
            B = lambda x0, x1, z0, z1, t=.022: k.box((x1 - x0, t, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), mat); k.box((L, .06, .045), (L / 2, 0, h), mat, bevel=.012); B(0, L, .08, .105); B(0, L, h - .16, h - .14)
            for i in range(n + 1): B(i * e - .018, i * e + .018, 0, h, .036)
            for i in range(n):
                c = (i + .5) * e; z0, z1 = .105, h - .16; H = z1 - z0
                if style == "fan":
                    for t in range(0, 181, 30): R = min(e / 2 - .03, H) ; k.tube([(c, 0, z0), (c + R * cos(t), 0, z0 + R * sin(t))], .008, mat, 4)
                    for f in (.45, .72, 1): R = min(e / 2 - .03, H) * f; k.tube([(c + R * cos(t), 0, z0 + R * sin(t)) for t in range(0, 181, 15)], .009, mat, 4)
                    [B(x - .007, x + .007, z0, z1) for x in (i * e + .02, (i + 1) * e - .02)]
                elif style == "circle":
                    R = H * .5; k.tube([(c + R * cos(t), 0, z0 + H / 2 + R * sin(t)) for t in range(0, 360, 15)], .011, mat, 4, closed=True); k.tube([(c + R * .6 * cos(t), 0, z0 + H / 2 + R * .6 * sin(t)) for t in range(0, 360, 20)], .009, mat, 4, closed=True); m = max(1, int((e / 2 - R) / .11)); [B(x - .007, x + .007, z0, z1) for q in range(m) for x in (i * e + (q + .7) * (e / 2 - R) / m, (i + 1) * e - (q + .7) * (e / 2 - R) / m)]
                else:
                    for q in range(4): s = e * .5 * (1 - q * .24); B(c - s + .02, c - s + .034, z0, z1 - H * .2 * q * .9); B(c + s - .034, c + s - .02, z0, z1 - H * .2 * q * .9); B(c - s + .02, c + s - .02, z1 - H * .18 * q - .014, z1 - H * .18 * q)


def balustrade(k, P, h=.95, mat="Trim_White", gap=.31):
    """Cast stone balusters under a heavy rail."""
    prof = [(.05, 0), (.05, .05), (.036, .07), (.066, .22), (.044, .38), (.03, .51), (.046, .56), (.034, .59), (.05, .66)]; s = (h - .26) / .66
    for a, b in zip(P, P[1:]):
        a, b = Vector(a), Vector(b); d = b - a; L = d.length; y = math.degrees(math.atan2(d.y, d.x))
        with k.at(a, y): k.box((L + .2, .22, .14), (L / 2, 0, .07), mat, bevel=.02); k.box((L + .24, .26, .12), (L / 2, 0, h - .06), mat, bevel=.03); n = max(1, round(L / gap)); [k.lathe([(r, z * s) for r, z in prof], (L * (i + .5) / n, 0, .14), mat, 8) for i in range(n)]; [k.box((.26, .27, h - .1), (x, 0, h / 2 - .05), mat, bevel=.02) for x in (0, L)]


def sconce(k, x, y, z, yaw, mat="Trim_Chrome", lamp="Lamp_Warm", s=1.0):
    """Stepped deco wall lamp."""
    with k.at((x, y, z), yaw, scale=s):
        k.box((.03, .2, .5), (.015, 0, 0), mat, bevel=.008); k.cyl(.085, .34, (.04, 0, -.17), lamp, 14, arc=(-90, 90)); [k.cyl(.1 - .0 * i, .03, (.03, 0, zz), mat, 14, arc=(-92, 92)) for i, zz in enumerate((-.19, -.07, .05, .17))]; k.cyl(.105, .05, (.03, 0, .2), mat, 14, r2=.05, arc=(-92, 92)); k.cyl(.05, .05, (.03, 0, -.24), mat, 14, r2=.1, arc=(-92, 92))


def bulkhead(k, x, y, z, yaw, mat="Metal_Dark", lamp="Lamp_Warm"):
    with k.at((x, y, z), yaw): k.box((.05, .2, .26), (.025, 0, 0), mat, bevel=.01); k.box((.09, .15, .16), (.09, 0, -.02), lamp, bevel=.03); k.box((.2, .28, .018), (.14, 0, .115), mat); [k.box((.16, .014, .06), (.12, q, .08), mat) for q in (-.13, .13)]


def pendant(k, x, y, z, drop=.8, r=.22, mat="Trim_Brass", lamp="Lamp_Inside", kind="globe"):
    k.tube([(x, y, z), (x, y, z - drop)], .008, mat, 5); k.cyl(.06, .03, (x, y, z - .03), mat, 12)
    if kind == "globe": k.lathe([(r * sin(t), -r * cos(t)) for t in range(0, 181, 22)], (x, y, z - drop - r), lamp, 14); k.lathe([(r * 1.04, -.02), (r * 1.08, 0), (r * 1.04, .02)], (x, y, z - drop - r), mat, 20)
    elif kind == "tier": [k.lathe([(r * f, 0), (r * f, .07)], (x, y, z - drop - .1 * i), lamp, 24) or k.lathe([(0, .07), (r * f + .03, .07), (r * f + .03, .09), (0, .09)], (x, y, z - drop - .1 * i), mat, 24) or k.lathe([(0, 0), (r * f, 0)], (x, y, z - drop - .1 * i), lamp, 24) for i, f in enumerate((1, .72, .44))]
    else: k.lathe([(r, 0), (r * .9, .08), (r * .3, .2), (.03, .24)], (x, y, z - drop - .2), mat, 20); k.lathe([(0, .06), (r * .93, .005)], (x, y, z - drop - .2), lamp, 20); k.lathe([(r * .28, .19), (r * .88, .075), (r * .98, -.002), (r, 0)], (x, y, z - drop - .2), mat, 20)


def bulbs(k, P, gap=.25, r=.035, mat="Lamp_Warm", base=None, dir=(0, 0, 1)):
    """Row of small light bulbs along 3D points, sticking out along dir."""
    P = [Vector(p) for p in P]; T = sum((b - a).length for a, b in zip(P, P[1:])); n = max(1, round(T / gap)); q = [T * (i + .5) / n for i in range(n)]; s = 0; d = Vector(dir).normalized(); R = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        while q and q[0] <= s + L:
            k.stack.append(k.stack[-1] @ Matrix.Translation(a + (b - a) * ((q[0] - s) / L)) @ R); base and k.cyl(r * .75, r * .7, (0, 0, 0), base, 6, caps=False); k.lathe([(r * .5, r * .5), (r, r * 1.4), (r * .75, r * 2.2), (0, r * 2.5)], (0, 0, 0), mat, 6); k.stack.pop(); q.pop(0)
        s += L


def festoon(k, a, b, sag=.35, gap=.45, mat="Lamp_Warm", wire="Metal_Dark"):
    """Hanging string of bulbs between two points."""
    a, b = Vector(a), Vector(b); n = max(6, int((b - a).length / .4)); f = lambda t: a + (b - a) * t - Vector((0, 0, 4 * sag * t * (1 - t))); k.tube([f(i / n) for i in range(n + 1)], .008, wire, 4); m = max(2, round((b - a).length / gap))
    for i in range(1, m): p = f(i / m); k.cyl(.014, .05, p - Vector((0, 0, .055)), wire, 5); k.lathe([(0, -.135), (.026, -.12), (.034, -.095), (.024, -.065), (.013, -.05)], p, mat, 7)


# ------------------------------------------------------------------ lettering: x out of the wall, text along +y (that is left to right for somebody who looks at the front)
def letters(k, text, h, loc, yaw=0, kind="tube", neon="Neon_Pink", mat="Trim_White", style="caps", align=0, r=None, depth=.12, sw=None, back=None, gap=.2, wide=1.0, stand=.05, pitch=0):
    """kind: tube (glass tubes on little holders), channel (metal letter with a tube in it), solid (cast letters). align: 0 middle, -1 starts here, 1 ends here. Returns the width."""
    L, w = caps(text, h, gap, wide) if style == "caps" else script(text, h); y0 = -w * (align + 1) / 2; r = r or max(.012, h * .024); sw = sw or h * .15
    with k.at(loc, yaw, pitch):
        for l in L:
            cl = len(l) > 3 and math.dist(l[0], l[-1]) < 1e-3; P = [(y0 + p, z) for p, z in (l[:-1] if cl else l)]
            if kind != "tube": k.sweep([(sw / 2, 0), (sw / 2, depth * .85), (sw * .4, depth), (-sw * .4, depth), (-sw / 2, depth * .85), (-sw / 2, 0)][::1], [(0, *p) for p in P], mat, closed=cl, up=(1, 0, 0))
            if kind in ("tube", "channel"):
                d = depth + r * .9 if kind == "channel" else stand + r; k.tube([(d, *p) for p in P], r, neon, 6, cl)
                if kind == "tube": [k.box((stand, .02, .02), (stand / 2, *P[i]), mat) for i in sorted({0, len(P) // 2, len(P) - 1})]
    return w


def drawing(k, name, h, loc, yaw=0, a="Neon_Pink", b="Neon_White", r=.02, stand=.06, flip=False, back=None):
    with k.at(loc, yaw, scale=(1, -1 if flip else 1, 1)):
        for c, l in art(name, h): k.tube([(stand, *p) for p in l], r, a if c == "a" else b, 6); [k.box((stand, .025, .025), (stand / 2, *l[i]), back or "Trim_White") for i in (0, len(l) // 2, len(l) - 1)]


def number(k, text, h, loc, yaw=0, mat="Trim_Chrome"): letters(k, text, h, loc, yaw, "solid", mat=mat, sw=h * .16, depth=.02, gap=.28)


def star(cx, cy, R, r=None, n=5, rot=90):
    r = r or R * .42; return [(cx + (R if i % 2 == 0 else r) * cos(rot + 180 * i / n), cy + (R if i % 2 == 0 else r) * sin(rot + 180 * i / n)) for i in range(2 * n)]


# ------------------------------------------------------------------ roof and back yard gear
def ac(k, x, y, z, yaw=0, s=1.0, body="Metal_Grey", dark="Metal_Dark"):
    with k.at((x, y, z), yaw, scale=s):
        [k.box((1.1, .09, .1), (0, q, .05), dark) for q in (-.32, .32)]; k.box((.98, .92, .78), (0, 0, .5), body, bevel=.025); k.cyl(.36, .05, (0, 0, .89), body, 22); k.cyl(.33, .012, (0, 0, .935), dark, 22)
        for r in (.12, .24, .35): k.tube([(r * cos(t), r * sin(t), .955) for t in range(0, 360, 30)], .006, body, 4, closed=True)
        [k.box((.68 if i % 2 else .01, .01 if i % 2 else .68, .008), (0, 0, .955), body) for i in (0, 1)]
        for f in range(4):
            with k.at((0, 0, 0), 90 * f): k.box((.012, .74, .56), (.482 if f % 2 == 0 else .452, 0, .5), dark); [k.box((.018, .74, .02), (.494 if f % 2 == 0 else .464, 0, .25 + .06 * i), body) for i in range(9)]
        k.tube([(-.5, .3, .3), (-.62, .3, .3), (-.62, .3, .03), (-1.1, .3, .03)], .022, dark, 6)


def vent(k, x, y, z, h=.7, r=.13, mat="Metal_Grey"):
    k.cyl(r, h, (x, y, z), mat, 14); k.cyl(r * 1.5, .04, (x, y, z), mat, 14); [k.cyl(r * 1.15, .02, (x, y, z + h + .03 + .05 * i), mat, 14) for i in range(3)]; k.cyl(r * 1.6, .12, (x, y, z + h + .16), mat, 14, r2=.02); k.cyl(r * 1.6, .015, (x, y, z + h + .145), mat, 14)


def mushroom(k, x, y, z, r=.4, mat="Metal_Grey"): k.box((r * 1.7, r * 1.7, .25), (x, y, z + .125), mat, bevel=.02); k.lathe([(r * .8, .25), (r * .8, .42), (r * 1.25, .4), (r * 1.25, .5), (r * .8, .68), (0, .74)], (x, y, z), mat, 22)


def stairhouse(k, x, y, z, w=3.2, d=3.0, h=2.5, yaw=0, mat="Stucco_White", trim="Trim_White", roof="Roof_Gravel"):
    """Roof hut with a steel door (faces local +x)."""
    with k.at((x, y, z), yaw):
        P = Path([(-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)], True); wall(k, P, 0, h, mat, [(d + w / 2 - .95, d + w / 2 + .0, .12, 2.15, door(1, trim, "Metal_Grey", y=.06, style="service")), (d + w - .9, d + w - .35, 1.4, 1.95, grille("Metal_Grey"))]); parapet(k, P, h, h + .18, mat, trim, .18, .05, .06, roof, h + .05); bulkhead(k, d / 2, .2, 2.4, 0); k.box((.9, 1.2, .1), (d / 2 + .45, -.47, .06), trim)


def tank(k, x, y, z, r=.95, h=1.7, legs=1.2, mat="Metal_Grey", dark="Metal_Dark"):
    A = [45 + 90 * i for i in range(4)]; [k.tube([(x + r * .85 * cos(t), y + r * .85 * sin(t), z), (x + r * .8 * cos(t), y + r * .8 * sin(t), z + legs)], .045, dark, 6) for t in A]; Q = [(x + r * .82 * cos(t), y + r * .82 * sin(t)) for t in A]
    for i in range(4): a, b = Q[i], Q[(i + 1) % 4]; k.tube([(*a, z + .15), (*b, z + legs - .1)], .014, dark, 5); k.tube([(*b, z + .15), (*a, z + legs - .1)], .014, dark, 5)
    k.cyl(r * 1.02, .08, (x, y, z + legs), dark, 26); P = [(r, 0)]; [P.extend([(r, h * f - .02), (r + .025, h * f), (r, h * f + .02)]) for f in (.2, .5, .8)]; k.lathe(P + [(r, h), (r * .7, h + .18), (.16, h + .3), (.16, h + .36), (0, h + .36)], (x, y, z + legs + .08), mat, 26); ladder(k, x + r + .12, y, z, z + legs + h + .2, 0, dark); k.tube([(x - r * .5, y, z + legs), (x - r * .5, y, z + .1), (x - r - .6, y, z + .1)], .035, mat, 6)


def ladder(k, x, y, z0, z1, yaw=0, mat="Metal_Dark", cage=False, over=0):
    with k.at((x, y, z0), yaw):
        h = z1 - z0; [k.tube([(0, s * .2, 0), (0, s * .2, h + over)] + ([(-.3, s * .2, h + over)] if over else []), .02, mat, 6) for s in (-1, 1)]; [k.tube([(0, -.2, .3 * i + .25), (0, .2, .3 * i + .25)], .012, mat, 5) for i in range(int(h / .3))]; [k.tube([(0, s * .2, q), (-.13, s * .2, q)], .012, mat, 5) for s in (-1, 1) for q in np.arange(.6, h, 1.8)]
        if cage:
            for q in np.arange(2.3, h + over, .9): k.tube([(0, -.2, q)] + [(.36 + .36 * cos(t), .36 * sin(t), q) for t in range(-120, 121, 20)] + [(0, .2, q)], .01, mat, 4)
            [k.tube([(.36 + .36 * cos(t), .36 * sin(t), 2.3), (.36 + .36 * cos(t), .36 * sin(t), h + over)], .008, mat, 4) for t in (-60, 0, 60)]


def antenna(k, x, y, z, h=3.0, yaw=0, mat="Metal_Grey"):
    with k.at((x, y, z), yaw): k.tube([(0, 0, 0), (0, 0, h)], .022, mat, 6); k.box((.3, .3, .03), (0, 0, .015), mat); k.tube([(-.7, 0, h - .1), (.75, 0, h - .1)], .013, mat, 5); [k.tube([(-.6 + .2 * i, -.48 + .045 * i, h - .1), (-.6 + .2 * i, .48 - .045 * i, h - .1)], .007, mat, 4) for i in range(7)]; [k.tube([(0, 0, h * .6), (.9 * cos(t), .9 * sin(t), 0)], .005, mat, 4) for t in (30, 150, 270)]


def dish(k, x, y, z, yaw=0, r=.45, mat="Trim_White"):
    with k.at((x, y, z), yaw): k.tube([(0, 0, 0), (0, 0, .5)], .025, mat, 6); k.box((.35, .35, .03), (0, 0, .015), mat)
    with k.at((x, y, z + .55), yaw, -52): k.lathe([(0, 0), (r * .4, .02), (r * .75, .08), (r, .16), (r * .98, .175), (r * .73, .1), (r * .38, .04), (0, .02)], (0, 0, 0), mat, 22); k.tube([(r * .9, 0, .15), (0, 0, .5)], .01, mat, 5); k.box((.07, .07, .12), (0, 0, .5), mat, bevel=.01)


def duct(k, P, w=.45, h=.35, mat="Metal_Grey", feet=0, wall="x"):
    """Square sheet metal duct with flanges along axis-parallel 3D points. w x h; upright parts lie flat on a wall whose normal is wall ("x" or "y")."""
    P = [Vector(p) for p in P]
    for a, b in zip(P, P[1:]):
        d = b - a; L = d.length; d /= L; ax = max(range(3), key=lambda i: abs(d[i])); S = [w, w, h] if ax != 2 else ([h, w, 0] if wall == "x" else [w, h, 0]); q = [v / 2 if i == ax else 0 for i, v in enumerate(S)]; c = (a + b) / 2; T = list(S); e = (w if ax != 2 else h); T[ax] = L + e; k.box(T, c, mat); n = max(1, round(L / 1.15))
        for i in range(n + 1): p = a + d * (L * i / n); U = [v + .06 for v in S]; U[ax] = .035; k.box(U, p + d * (e / 2 * (1 if i == n else -1 if i == 0 else 0)), mat)
        if feet and ax != 2: [k.box((.05, .05, feet), a + d * (L * (i + .5) / n) + Vector((0, 0, -h / 2 - feet / 2)), "Metal_Dark") for i in range(n)]


def curved(k, text, h, cx, cy, z, r, mid=0, mat="Trim_White", sw=None, depth=.03, gap=.24):
    """Cast letters around a drum of radius r, middle of the text at the angle mid."""
    _, W = caps(text, h, gap); x = -W / 2
    for c in text: _, w = caps(c, h, 0); c != " " and letters(k, c, h, (cx + r * cos(mid + math.degrees((x + w / 2) / r)), cy + r * sin(mid + math.degrees((x + w / 2) / r)), z), mid + math.degrees((x + w / 2) / r), "solid", mat=mat, sw=sw or h * .16, depth=depth); x += w + gap * h


def fit(text, h, room, gap=.26):
    """Cap height that lets the text fit into the room."""
    return min(h, h * room / caps(text, h, gap)[1])


def downpipe(k, path, u, z0, z1, mat="Trim_White", r=.045, hopper=True):
    P = path.at(u, -.09); Q = path.at(u, -.28); k.tube([(*P, z1), (*P, z0 + .25), (*Q, z0 + .08)], r, mat, 8); y = path.yaw(u)
    for z in np.arange(z0 + .7, z1, 2.2): k.box((.12, .15, .035), (*path.at(u, -.05), z), mat, yaw=y)
    if hopper: k.box((.2, .28, .26), (*path.at(u, -.1), z1 + .05), mat, bevel=.03, yaw=y)


def meters(k, path, u, z=1.0, n=3, top=4.0):
    """Electricity meters with conduits."""
    y = path.yaw(u)
    with k.at((*path.at(u), z), y):
        k.box((.12, .42 * n + .1, .62), (.06, 0, .3), "Metal_Grey", bevel=.01)
        for i in range(n): q = (i - (n - 1) / 2) * .42; k.cyl(.105, .05, (.145, q, .38), "Metal_Grey", 18, axis="x"); k.cyl(.09, .07, (.19, q, .38), "Plastic_White" if "Plastic_White" in k.names else "Trim_White", 18, axis="x"); k.box((.02, .1, .03), (.232, q, .4), "Metal_Dark"); k.box((.015, .2, .14), (.127, q, .13), "Metal_Dark")
        k.tube([(.05, .1, .6), (.05, .1, top - z)], .028, "Metal_Grey", 7); k.tube([(.05, -.12, 0), (.05, -.12, -z)], .035, "Metal_Grey", 7)


def cable(k, P, r=.012, mat="Metal_Dark"): k.tube(P, r, mat, 5)


def hang(k, a, b, sag=.4, r=.012, mat="Metal_Dark"):
    a, b = Vector(a), Vector(b); n = 10; k.tube([a + (b - a) * (i / n) - Vector((0, 0, 4 * sag * (i / n) * (1 - i / n))) for i in range(n + 1)], r, mat, 4)


def flag(k, x, y, z, h=5.0, col=("Trim_White", "Trim_Aqua"), size=(1.5, .9), yaw=0, pole="Trim_White", lean=0):
    """Pole with a flag in the wind (three stripes in two colours)."""
    with k.at((x, y, z), yaw, lean):
        k.cyl(.05, .12, (0, 0, 0), pole, 14, r2=.045); k.cyl(.034, h, (0, 0, 0), pole, 10, r2=.022); k.lathe([(0, 0), (.05, .03), (.06, .07), (.04, .11), (0, .13)], (0, 0, h), "Trim_Brass" if "Trim_Brass" in k.names else pole, 12); W, H = size; n = 12
        for s in range(3):
            for d in (0,): V = [(q * W / n * .96, .09 * math.sin(q * .95 + j * .35) * (q / n) ** .6 + d, h - .12 - H * (s + j) / 3 - .1 * (q / n) ** 2) for q in range(n + 1) for j in (0, 1)]; F = [(2 * q, 2 * q + 1, 2 * q + 3, 2 * q + 2) for q in range(n)]; thin(k, V, F, col[s % 2], .006)


def fire_escape(k, x, y, zs, yaw=180, w=4.2, d=1.05, mat="Metal_Dark"):
    """Zigzag iron stairs on a wall point; zs: platform heights from low to high; local +x is away from the wall."""
    with k.at((x, y, 0), yaw):
        for i, z in enumerate(zs):
            [k.box((.045, w, .03), (d * (j + .5) / 7, 0, z - .02), mat) for j in range(7)]; [k.box((d, .05, .09), (d / 2, q, z - .07), mat) for q in (-w / 2, 0, w / 2)]; [k.tube([(.0, q, z - .8), (d - .05, q, z - .08)], .02, mat, 5) for q in (-w / 2 + .05, w / 2 - .05)]
            k.railing([(.05, -w / 2, z), (d, -w / 2, z), (d, w / 2, z), (.05, w / 2, z)], 1.0, mat, "horizontal", r=.018); lo = zs[i - 1] if i else None
            if lo is not None:
                s = 1 if i % 2 else -1; n = max(6, round((z - lo) / .24)); y0, y1 = -s * (w / 2 - .55), s * (w / 2 - .75)
                for q in (.16, .72): k.sweep([(-.015, -.09), (.015, -.09), (.015, .09), (-.015, .09)], [(q, y0, lo + .05), (q, y1, z - .02)], mat)
                [k.box((.56, .2, .025), (.44, y0 + (y1 - y0) * (j + .5) / n, lo + (z - lo) * (j + 1) / n - .03), mat) for j in range(n)]; k.tube([(.76, y0, lo + .95), (.76, y1, z + .9)], .016, mat, 5)
        ladder(k, d - .1, -w / 2 + .5, zs[0] - 2.2, zs[0], 0, mat)


def washing(k, a, b, mats=("Trim_White", "Fabric_Coral"), z=0, seed=0):
    """Clothes line with a few pieces of laundry."""
    R = random.Random(seed); a, b = Vector(a), Vector(b); hang(k, a, b, .12, .005); L = (b - a).length; d = (b - a) / L; t = .25; nrm = Vector((-d.y, d.x, 0))
    while t < L - .5:
        w = R.uniform(.35, .75); h = R.uniform(.45, .95); f = lambda q: a + d * q - Vector((0, 0, .48 * (q / L) * (1 - q / L))); m = R.choice(mats); V = [f(t + w * i / 4) - Vector((0, 0, h * j / 2)) + nrm * (.03 * math.sin(i * 1.7 + j)) for j in range(3) for i in range(5)]; F = [(j * 5 + i, j * 5 + i + 1, (j + 1) * 5 + i + 1, (j + 1) * 5 + i) for j in (0, 1) for i in range(4)]
        thin(k, V, F, m, .006); t += w + R.uniform(.08, .3)


# ------------------------------------------------------------------ plants
def leaf(k, base, dirv, L, w, droop, mat="Deco_Leaf", n=5, fold=.25):
    """One sword leaf with a fold in the middle and a thin underside."""
    d = Vector(dirv).normalized(); p = Vector(base); s = d.cross(Vector((0, 0, 1))); s = Vector((1, 0, 0)) if s.length < .05 else s.normalized(); up = s.cross(d); V = []
    for i in range(n + 1):
        t = i / n; ww = w * (.55 + 1.6 * t * (1 - t)) * (1 - t ** 3) + .002; c = p + d * L * t - Vector((0, 0, droop * t * t)); V += [c - s * ww / 2 + up * ww * fold, c, c + s * ww / 2 + up * ww * fold]
    thin(k, V, [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(n) for j in (0, 1)], mat, .0015)


def agave(k, x, y, z, s=.6, mat="Deco_Leaf", n=16, seed=0):
    R = random.Random(seed + int(x * 97 + y * 31)); [leaf(k, (x + .03 * cos(i * 137.5), y + .03 * sin(i * 137.5), z), (cos(i * 137.5), sin(i * 137.5), .35 + 1.9 * i / n), s * R.uniform(.8, 1.1), s * .16, s * .1, mat, 4, .35) for i in range(n)]


def palmlet(k, x, y, z, h=1.6, mat="Deco_Leaf", n=9, seed=0, trunk="Wood_Dark"):
    """Potted areca palm: arching fronds with leaflets."""
    R = random.Random(seed + int(x * 97 + y * 31))
    for i in range(n):
        a = i * 137.5 + R.uniform(-15, 15); L = h * R.uniform(.75, 1.05); e = R.uniform(55, 78) - i * 1.5; P = []; p = Vector((x + .05 * cos(a), y + .05 * sin(a), z)); m = 11
        for j in range(m): P.append(p.copy()); q = e - 95 * (j / m) ** 1.7; p = p + Vector((cos(a) * cos(q), sin(a) * cos(q), sin(q))) * (L / m)
        k.tube(P, .008, mat, 4)
        for j in range(3, m):
            t = (P[min(j + 1, m - 1)] - P[j - 1]).normalized(); s = Vector((-sin(a), cos(a), 0)); l = .34 * h * .5 * (1.25 - .75 * abs(j / m - .5) * 1.6)
            for g in (-1, 1): leaf(k, P[j], t * .75 + s * g + Vector((0, 0, .12)), l, .035, l * .35, mat, 2, .2)


def bush(k, x, y, z, rx=.4, ry=.4, rz=.35, n=140, mat="Deco_Leaf", s=.13, seed=0, flower=None):
    """Dense small-leaved shrub or hedge block."""
    R = random.Random(seed + int(x * 97 + y * 31)); V, F, VF, FF = [], [], [], []
    for i in range(n):
        a, u = R.uniform(0, 360), R.uniform(-.55, 1); c = math.sqrt(1 - u * u); q = R.uniform(.72, 1.05); f = lambda t: math.copysign(abs(t) ** .7, t); o = Vector((f(c * cos(a)) * rx * q, f(c * sin(a)) * ry * q, max(-.2, f(u)) * rz * q)); nrm = Vector((c * cos(a), c * sin(a), u + .3)).normalized()
        d = (nrm.cross(Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)))).normalized() + nrm * R.uniform(.1, .6)).normalized(); e = d.cross(nrm).normalized(); l = s * R.uniform(.7, 1.25); p = Vector((x, y, z)) + o; fl = flower and i % 5 == 0; A, B = (VF, FF) if fl else (V, F); l *= .8 if fl else 1; b = len(A)
        A += [p, p + d * l * .5 + e * l * .32 + nrm * .01, p + d * l, p + d * l * .5 - e * l * .32 + nrm * .01]; B.append((b, b + 1, b + 2, b + 3))
    thin(k, V, F, mat, .0015); VF and thin(k, VF, FF, flower, .0015)


def pot(k, x, y, z, r=.28, h=.5, mat="Trim_White", plant="palm", s=1.0, soil="Metal_Dark", seed=0):
    k.lathe([(r * .7, 0), (r * .78, .03), (r * .95, h * .85), (r * 1.08, h * .88), (r * 1.08, h), (r * .95, h), (r * .92, h - .05)], (x, y, z), mat, 22); k.cyl(r * .93, .01, (x, y, z + h - .06), soil, 18)
    dict(palm=lambda: palmlet(k, x, y, z + h - .06, 1.7 * s, seed=seed, n=8), agave=lambda: agave(k, x, y, z + h - .08, .62 * s, seed=seed), bush=lambda: bush(k, x, y, z + h + .14 * s, r * 1.15 * s, r * 1.15 * s, .3 * s, 110, seed=seed))[plant]()


def planter(k, a, b, w=.45, h=.55, mat="Stucco_White", trim=None, plant="mix", seed=0, z=0, flower=None):
    """Long masonry planter from a to b with greenery."""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    with k.at((*a, z), math.degrees(math.atan2(d.y, d.x))):
        for s in (-1, 1): k.box((L, .08, h), (L / 2, s * (w / 2 - .04), h / 2), mat)
        for x in (.04, L - .04): k.box((.08, w - .1, h), (x, 0, h / 2), mat)
        k.box((L - .1, w - .1, .02), (L / 2, 0, h - .07), "Metal_Dark"); t = trim or mat; [k.box((L + .06, .13, .06), (L / 2, s * (w / 2 - .035), h + .02), t, bevel=.015) for s in (-1, 1)]; [k.box((.13, w - .1, .06), (x, 0, h + .02), t, bevel=.015) for x in (.035, L - .035)]
        n = max(1, round(L / .75)); R = random.Random(seed + 5)
        for i in range(n):
            x = L * (i + .5) / n; c = plant if plant != "mix" else ("agave", "bush", "flowers", "bush", "agave", "snake")[(i + seed) % 6]
            if c == "bush": bush(k, x, 0, h + .14, L / n * .56, w * .46, .3 * R.uniform(.85, 1.2), 90, seed=seed + i, flower=flower)
            elif c == "agave": agave(k, x, 0, h - .08, .55 * R.uniform(.85, 1.1), seed=seed + i, n=14)
            elif c == "flowers": k.prop("flowers_pink" if seed % 2 else "flowers_yellow", (x, 0, h - .08), 70 * i, 1.0); bush(k, x, 0, h + .06, L / n * .5, w * .4, .16, 40, seed=seed + i)
            elif c == "palm": palmlet(k, x, 0, h - .06, 1.3 * R.uniform(.85, 1.15), seed=seed + i, n=7)
            else: [leaf(k, (x + R.uniform(-.2, .2), R.uniform(-w * .28, w * .28), h - .08), (R.uniform(-.22, .22), R.uniform(-.22, .22), 1), R.uniform(.5, .85), .075, .02, n=4) for _ in range(9)]


# ------------------------------------------------------------------ furniture
def chair(k, x, y, z, yaw, mat="Trim_White", seat=None, kind="shell"):
    """Terrace chair, somebody on it looks along yaw. kind shell (scalloped metal), bent (round tube), club (upholstered)."""
    with k.at((x, y, z), yaw):
        s = seat or mat
        if kind == "club": k.box((.62, .56, .2), (.02, 0, .32), s, bevel=.06); k.box((.2, .74, .62), (-.3, 0, .42), s, bevel=.07); [k.box((.66, .15, .42), (0, q * .33, .33), s, bevel=.06) for q in (-1, 1)]; [k.cyl(.022, .14, (a, b, 0), mat, 8) for a in (-.3, .28) for b in (-.3, .3)]; return
        for q in (-1, 1): k.tube([(.2, q * .2, 0), (.21, q * .21, .44)], .012, mat, 6); k.tube([(-.22, q * .19, 0), (-.18, q * .2, .44), (-.27, q * .19, .84 if kind == "bent" else .7)], .012, mat, 6)
        k.box((.43, .44, .035), (.01, 0, .45), s, bevel=.014)
        if kind == "bent":
            k.tube([(-.27, -.19, .84), (-.28, -.12, .89), (-.28, .12, .89), (-.27, .19, .84)], .012, mat, 6); [k.box((.012, .37, .035), (-.225 - .02 * i, 0, .58 + .09 * i), s) for i in range(3)]; [k.tube([(-.2, q * .2, .66), (.05, q * .24, .66), (.2, q * .23, .62), (.21, q * .21, .44)], .011, mat, 6) for q in (-1, 1)]
        else: n = 9; V = [(-.2 - .1 * t - .05 * cos(a), .25 * sin(a) * (.8 + .35 * t), .47 + .42 * t * (cos(a) ** .5 if t == 1 else 1)) for t in (0, .5, 1) for a in np.linspace(-78, 78, n)]; F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in (0, 1) for j in range(n - 1)]; thin(k, V, F, s, .012); k.tube([Vector(V[2 * n + j]) + Vector((-.004, 0, 0)) for j in range(n)], .013, mat, 6); [k.tube([V[(n - 1) * g + n * j] for j in range(3)], .012, mat, 6) for g in (0, 1)]


def table(k, x, y, z, r=.38, top="Trim_White", leg="Metal_Dark", set_=True, h=.74, seed=0, square=False):
    if square: k.box((2 * r, 2 * r, .03), (x, y, z + h - .015), top, bevel=.01)
    else: k.lathe([(0, h - .03), (r - .01, h - .03), (r, h - .015), (r - .012, h), (0, h)], (x, y, z), top, 20)
    k.lathe([(r * .62, 0), (r * .6, .02), (.05, .06), (.028, .1), (.028, h - .08), (.1, h - .03)], (x, y, z), leg, 12)
    if set_:
        R = random.Random(seed + int(x * 91 + y * 17)); a = R.uniform(0, 360)
        for i in range(2): q = a + 180 * i; cx, cy = x + r * .55 * cos(q), y + r * .55 * sin(q); k.lathe([(0, .003), (.075, .003), (.09, .016), (.075, .01), (0, .008)], (cx, cy, z + h), "Trim_White", 9); k.lathe([(.024, .01), (.034, .05), (.038, .09), (.032, .09), (.022, .02), (0, .02)] if i or R.random() < .5 else [(.03, .0), (.004, .01), (.004, .09), (.036, .13), (.04, .18), (.034, .18), (.03, .135), (0, .1)], (cx + .02, cy, z + h), "Trim_White", 8)
        k.box((.05, .09, .12), (x, y, z + h + .06), leg, bevel=.006)


def parasol(k, x, y, z, r=1.35, h=2.55, mat="Fabric_White", pole="Trim_White", n=8, rot=0, base="Trim_White"):
    """Open terrace umbrella with ribs, vent cap and a short valance."""
    k.cyl(.3, .07, (x, y, z), base, 22); k.cyl(.1, .1, (x, y, z + .07), base, 14, r2=.045); k.cyl(.024, h - .1, (x, y, z), pole, 10); A = [rot + 360 * i / n for i in range(n)]; zz = z + h
    for i in range(n):
        a, b = A[i], A[i] + 360 / n; P = lambda q, f, d=0: (x + r * f * cos(q), y + r * f * sin(q), zz - .52 * f ** 1.25 - d); m = (a + b) / 2; c = cos(180 / n); M = lambda f, d=0: (x + r * f * c * cos(m), y + r * f * c * sin(m), zz - .52 * f ** 1.25 - d - .035 * f)
        V = []; [V.extend([P(a, f), M(f), P(b, f)]) for f in (.14, .45, .75, 1)]; thin(k, V, [(3 * j + t, 3 * j + 3 + t, 3 * j + 4 + t, 3 * j + 1 + t) for j in range(3) for t in (0, 1)], mat, .006)
        thin(k, [P(a, 1), P(b, 1), P(b, 1, .16), (x + r * c * cos(m), y + r * c * sin(m), zz - .52 - .225), P(a, 1, .16), M(1)], [(0, 4, 3, 5), (5, 3, 2, 1)], mat, .006)
        k.tube([(x, y, zz - .12), P(a, 1, .02)], .008, pole, 4); k.tube([(x, y, zz - .75), P(a, .52, .02)], .006, pole, 4)
    k.cyl(r * .2, .17, (x, y, zz - .1), mat, n, r2=.02); k.cyl(.02, .08, (x, y, zz + .06), pole, 8, r2=.006)


def sofa(k, x, y, z, yaw, w=1.9, mat="Fabric_Teal", leg="Trim_Brass"):
    with k.at((x, y, z), yaw): k.box((.86, w, .2), (0, 0, .24), mat, bevel=.05); n = max(1, round(w / .75)); e = (w - .3) / n; [k.box((.62, e - .02, .17), (.06, -w / 2 + .15 + e * (i + .5), .42), mat, bevel=.05) for i in range(n)]; [k.box((.2, e - .02, .46), (-.3, -w / 2 + .15 + e * (i + .5), .62), mat, bevel=.07) for i in range(n)]; k.box((.14, w, .62), (-.38, 0, .45), mat, bevel=.05); [k.box((.84, .15, .44), (0, s * (w / 2 - .075), .36), mat, bevel=.06) for s in (-1, 1)]; [k.cyl(.025, .14, (a, b, 0), leg, 8) for a in (-.36, .36) for b in (-w / 2 + .1, w / 2 - .1)]


def stool(k, x, y, z, seat="Leather_Red", metal="Trim_Chrome", h=.76): k.lathe([(.2, 0), (.19, .02), (.04, .05), (.025, .08), (.025, h - .1), (.06, h - .08)], (x, y, z), metal, 16); k.lathe([(0, h - .08), (.17, h - .08), (.185, h - .05), (.18, h - .01), (.12, h), (0, h)], (x, y, z), seat, 18); k.tube([(x + .15 * cos(t), y + .15 * sin(t), z + .28) for t in range(0, 360, 30)], .009, metal, 5, closed=True)


def bottles(k, a, b, z, n=8, mats=("Trim_Green", "Trim_Brass", "Trim_White"), seed=0, s=1.0):
    R = random.Random(seed); a, b = Vector(a), Vector(b)
    for i in range(n): p = a + (b - a) * ((i + .5) / n); r = R.uniform(.032, .045) * s; h = R.uniform(.2, .3) * s; k.lathe([(0, 0), (r, 0), (r, h * .58), (r * .35, h * .74), (r * .35, h), (0, h)], (p.x, p.y, z), R.choice(mats), 8)


def lampstand(k, x, y, z, h=1.6, mat="Trim_Brass", lamp="Lamp_Inside", r=.2): k.lathe([(r * .7, 0), (r * .7, .02), (.02, .05), (.012, .1), (.012, h)], (x, y, z), mat, 14); k.lathe([(r, h - .28), (r * .62, h + .02)], (x, y, z), lamp, 18); k.lathe([(r * .62, h + .02), (r, h - .28)], (x, y, z - .001), lamp, 18)


def curtain(k, path, a, b, z0, z1, y, mat="Fabric_White", amp=.05, pitch=.16):
    """Folded cloth behind glass."""
    n = max(4, int((b - a) / pitch * 4)); V = []
    for i in range(n + 1): u = a + (b - a) * i / n; p = path.at(u, y + amp * math.sin(i * pi / 2)); V += [(p.x, p.y, z0), (p.x, p.y, z1)]
    k.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], mat, smooth=True)


def room(k, x0, x1, y0, y1, z0, z1, floor, wallm, ceil, skip=""):
    """Inside of a box, seen from within. skip: sides without a wall, letters of xXyY."""
    k.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), floor); k.quad((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1), ceil)
    for c, p, q in (("x", (x0, y1), (x0, y0)), ("X", (x1, y0), (x1, y1)), ("y", (x0, y0), (x1, y0)), ("Y", (x1, y1), (x0, y1))):
        if c not in skip: k.quad((*q, z0), (*p, z0), (*p, z1), (*q, z1), wallm)


def mat_(k, x, y, z, yaw, w=1.8, d=.9, m="Metal_Dark"): k.box((d, w, .015), (x, y, z + .0075), m, yaw=yaw)


def sheet(k, loc, yaw, w=.42, h=.58, pitch=0, paper="Trim_White", ink="Metal_Dark", frame="Metal_Dark", seed=1, head=None):
    """Printed card or menu drawn as thin lines, so it needs no picture."""
    R = random.Random(seed)
    with k.at(loc, yaw, pitch):
        k.box((.03, w + .05, h + .05), (0, 0, 0), frame, bevel=.006); k.quad((.018, -w / 2, -h / 2), (.018, w / 2, -h / 2), (.018, w / 2, h / 2), (.018, -w / 2, h / 2), paper); q = lambda y0, y1, z, t, m=ink: k.quad((.0205, y0, z - t / 2), (.0205, y1, z - t / 2), (.0205, y1, z + t / 2), (.0205, y0, z + t / 2), m)
        q(-w * .28, w * .28, h * .4, h * .055, head or ink); n = int(h * .7 / .035)
        for i in range(n):
            z = h * .3 - .035 * i
            if i % 6 != 5: q(-w * .4, -w * .4 + w * R.uniform(.35, .55), z, .011); q(w * .3, w * .4, z, .011)


def menuboard(k, x, y, z, yaw, frame="Metal_Dark", head=None, seed=1):
    """Menu on a stand."""
    with k.at((x, y, z), yaw): k.lathe([(.2, 0), (.2, .02), (.03, .05), (.016, .08), (.016, 1.05)], (0, 0, 0), frame, 14)
    sheet(k, (x, y, z + 1.25), yaw, .42, .56, -18, frame=frame, head=head, seed=seed)


def rope(k, a, b, post="Trim_Brass", mat="Fabric_Red", ends=(1, 1)):
    for p, e in ((a, ends[0]), (b, ends[1])): e and k.lathe([(.16, 0), (.16, .02), (.05, .05), (.025, .08), (.025, .9), (.04, .92), (.045, .96), (.03, 1.0), (0, 1.01)], p, post, 16)
    hang(k, Vector(a) + Vector((0, 0, .88)), Vector(b) + Vector((0, 0, .88)), .2, .022, mat)


# ------------------------------------------------------------------ pictures
def finish(k, shots=("front", "street", "back"), night=(), extra=None, size=(1280, 860), max_tris=160000, eye=1.65):
    """Exports with the kit, then renders golden hour pictures (sun over the sea in front of the building) and night pictures. shots: names or (name, camera, target, lens)."""
    rep = k.finish(preview=False, max_tris=max_tris); census(k)
    if "--nopics" in sys.argv: return rep
    P = np.array([v[:] for v in k.v]); lo, hi = P.min(0), P.max(0); S = bpy.context.scene; c = (lo + hi) / 2; H = float(hi[2]); W = float(hi[1] - lo[1]); X = float(hi[0]); x0 = float(lo[0]); f = W * 1.02 + 4; mats = {}
    def m(name, col, rough=.8, emit=0):
        q = bpy.data.materials.new(name); q.use_nodes = True; b = next(n for n in q.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; return q
    def mesh(name, V, F, mt): q = bpy.data.meshes.new(name); q.from_pydata(V, [], F); q.materials.append(mt); o = bpy.data.objects.new(name, q); S.collection.objects.link(o); return o
    guess = dict(wood_teak="96633c", wood_painted="e8e4da", wood_deck="9c8a74", metal_rust="8a5030", metal_corrugated="a9adb0", metal_brushed="b8bbbf", metal_painted="d8d8d8", brick_red="9c4a38", brick_white="dcd6ca", tile_checker="8a8f94", terrazzo_pink="e6c8bd", roof_gravel="a39d92", carpet_club="4a2350", marble_white="e8e6e2", paving_deco="d9cfc0", leather_grain="3a3230", floor_epoxy="8d8f90", tile_white="eceeec")
    for mt in bpy.data.materials:                                                # picture not made yet: use a likely colour in the preview
        d = k.M.get(mt.name, {}); t = d.get("tex")
        if t in guess and not os.path.exists(f"{ROOT}/SourceArt/ComfyUI/textures/{t}.png"): c1, c2 = srgb(guess[t]), srgb(d.get("color", "ffffff")); next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*[a * b for a, b in zip(c1, c2)], 1)
    for mt in bpy.data.materials: mt.use_backface_culling = k.M.get(mt.name, {}).get("kind") not in CLEAR              # as in Unreal: wrongly turned faces show up as holes
    e = 200; mesh("pave", [(-e, -e, -.004), (X + 9, -e, -.004), (X + 9, e, -.004), (-e, e, -.004)], [(0, 1, 2, 3)], m("pave", (.42, .38, .34), .6)); mesh("road", [(X + 9, -e, -.15), (e, -e, -.15), (e, e, -.15), (X + 9, e, -.15)], [(0, 1, 2, 3)], m("road", (.07, .07, .075), .55))
    skin = m("person", (.05, .12, .3)); dp = k.points.get("door", [X, 0, 0, 0])
    if "--noperson" not in sys.argv:
        bm = bmesh.new()
        for (px, py) in [(dp[0] + 1.6, dp[1] + 1.4), (X + 3.2, float(lo[1]) + W * .28)]:
            for r, z0, z1 in ((.16, 0, .85), (.21, .85, 1.45), (.1, 1.5, 1.8)): bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r, radius2=r * .85, depth=z1 - z0, matrix=Matrix.Translation((px, py, (z0 + z1) / 2 + (dp[2] if px < X else 0))))
        q = bpy.data.meshes.new("p"); bm.to_mesh(q); q.materials.append(skin); S.collection.objects.link(bpy.data.objects.new("p", q))
    for p in k.props:
        g = f"{ROOT}/SourceArt/Models/props/{p['mesh']}.glb"
        if os.path.exists(g):
            old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in bpy.data.objects if o not in old]; M = Matrix.Translation(p["p"]) @ Matrix.Rotation(math.radians(p["yaw"]), 4, "Z") @ Matrix.Scale(p["scale"], 4); [setattr(o, "matrix_world", M @ o.matrix_world) for o in new if not o.parent]
        else: mesh("prop", [(p["p"][0] + a * .25, p["p"][1] + b * .25, p["p"][2] + z) for z in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m("prop", (.8, .1, .7)))
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0]); E = rp.color_ramp.elements
    su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.angle = .012; S.collection.objects.link(su); lamps = []
    for l in k.lights:
        q = bpy.data.lights.new("l", "SPOT" if l["kind"] == "spot" else "POINT"); q.energy = l["lumens"] / 683 * 30; q.color = srgb(l["color"]); q.shadow_soft_size = .1; o = bpy.data.objects.new("l", q); o.location = l["p"]
        if l["kind"] == "spot": q.spot_size = math.radians(l["cone"] * 2 if l["cone"] < 85 else 170); q.spot_blend = .6; o.rotation_euler = Vector(l["dir"]).to_track_quat("-Z", "Y").to_euler()
        S.collection.objects.link(o); lamps.append(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 1500; S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = size; S.eevee.taa_render_samples = 24; S.view_settings.look = "AgX - Medium High Contrast"
    try: S.eevee.use_raytracing = True
    except Exception: pass
    std = dict(front=((X + f * .92, -W * .42, 2.6), (c[0] + 2, .3, H * .44), 30), left=((X + f * .75, W * .62, 1.8), (c[0] + 2, -1, H * .42), 27), street=((X + 5.6, W * .46, eye), (X - 2.2, -W * .16, H * .23), 22), back=((x0 - f * .62, W * .72, H * .95 + 4), (c[0], 0, H * .42), 28), side=((X * .2, -W / 2 - 15, 2.2), (0, 0, H * .4), 20), top=((X + 9, -W * .7, H * 1.75 + 4), (0, 0, H * .7), 26), door=((dp[0] + 5.2, dp[1] - 2.2, eye), (dp[0] - 1, dp[1] + .2, 1.9), 24))
    if extra: std.update(extra)
    if "--backs" in sys.argv:                                                       # test pictures: faces seen from behind are red, those would be holes in Unreal
        backs(k, std, shots + tuple(n for n in night if n not in shots), S, cam); return rep
    only = [q.split("=")[1].split(",") for q in sys.argv if q.startswith("--shots=")]
    for dark, L in ((False, shots), (True, night)):
        if dark: E[0].position, E[0].color, E[1].position, E[1].color = 0, (.035, .028, .06, 1), .55, (.004, .007, .02, 1); bg.inputs[1].default_value = 1; su.data.energy = .06; su.data.color = (.6, .7, 1); S.view_settings.exposure = .5
        else: E[0].position, E[0].color, E[1].position, E[1].color = .0, (.95, .62, .42, 1), .5, (.2, .36, .66, 1); bg.inputs[1].default_value = .8; su.data.energy = 5.5; su.data.color = (1, .74, .5); su.rotation_euler = Vector((-cos(24) * cos(38), -cos(24) * sin(38), -sin(24))).to_track_quat("-Z", "Y").to_euler()
        for mt in bpy.data.materials:
            d = k.M.get(mt.name, {})
            if d.get("kind") == "emissive": next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = d.get("emit", 6) * ((.55 if dark else .12) if d.get("night") else .35)
            if d.get("kind") == "glass_window": b = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.03, .05, .06, 1); b.inputs["Emission Color"].default_value = (1, .7, .4, 1); b.inputs["Emission Strength"].default_value = .22 if dark else 0
        for o in lamps: o.hide_render = not dark and k.lights[lamps.index(o)]["night"]
        for n in L:
            if only and (n + "_night" if dark else n) not in only[0]: continue
            p, t, lens = std[n]; cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector([float(q) for q in t]) - Vector([float(q) for q in p])).to_track_quat("-Z", "Y").to_euler(); os.makedirs(ROOT + "/SourceArt/Models/_preview", exist_ok=True); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{k.id}_{n}{'_night' if dark else ''}.png"; bpy.ops.render.render(write_still=True)
    return rep


def backs(k, std, names, S, cam):
    for mt in bpy.data.materials:
        nt = mt.node_tree; mt.use_backface_culling = False
        if not nt or k.M.get(mt.name, {}).get("kind") in CLEAR: continue
        g, e, x = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (.12, .13, .15, 1); x.inputs[7].default_value = (1, 0, 0, 1); nt.links.new(g.outputs["Backfacing"], x.inputs[0]); nt.links.new(x.outputs[2], e.inputs[0]); nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.eevee.taa_render_samples = 4; S.render.resolution_x, S.render.resolution_y = 960, 640; S.world.node_tree.nodes["Background"].inputs[1].default_value = 0 if "Background" in S.world.node_tree.nodes else 0
    for n in names:
        p, t, lens = std[n]; cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector([float(q) for q in t]) - Vector([float(q) for q in p])).to_track_quat("-Z", "Y").to_euler(); f = f"{ROOT}/SourceArt/Models/_preview/_tmp/{k.id}_{n}_backs.png"; os.makedirs(os.path.dirname(f), exist_ok=True); S.render.filepath = f; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f); A = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4); ys, xs = np.nonzero((A[:, :, 0] > .6) & (A[:, :, 1] < .3)); dg = bpy.context.evaluated_depsgraph_get(); hit = {}; q = cam.matrix_world.to_3x3(); W, H = im.size; sx = cam.data.sensor_width / lens / 2
        for i in np.random.RandomState(1).permutation(len(xs))[:1500]:                     # who is it? follow the ray of the pixel
            d = q @ Vector(((xs[i] + .5 - W / 2) / (W / 2) * sx, (ys[i] + .5 - H / 2) / (W / 2) * sx, -1)); o = cam.location.copy()
            for _ in range(6):
                ok, loc, n_, fi, ob, _m = S.ray_cast(dg, o, d.normalized())
                if not ok: break
                me = ob.data; mn = me.materials[me.polygons[fi].material_index].name if me.materials else "?"
                if ob.name.endswith("__glass") or k.M.get(mn, {}).get("kind") in CLEAR: o = loc + d.normalized() * .002; continue
                if n_.dot(d) > 0 and ob.name.startswith(k.id): e = hit.setdefault((mn, round(loc.x), round(loc.y), round(loc.z)), 0); hit[mn, round(loc.x), round(loc.y), round(loc.z)] = e + 1
                break
        print(f"BACKS {k.id} {n}: {len(xs)} red pixels;", "  ".join(f"{m[0]}@{m[1]},{m[2]},{m[3]}:{c}" for m, c in sorted(hit.items(), key=lambda t: -t[1])[:14]), flush=True)


def census(k):
    """Which helper made how many triangles (for tuning)."""
    import collections; C = collections.Counter()
    for f, m in zip(k.f, k.m): C[k.names[m]] += len(f) - 2
    print("TRIS", " ".join(f"{a}:{n // 1000}k" for a, n in C.most_common()), "|", " ".join(f"{a}:{n // 1000}k" for a, n in k.cost.most_common(16)))
