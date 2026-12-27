"""Shared parts of team homes (houses, villas, beach, marina): real roof tiles, windows, doors, porches, clutter, plants, letters, previews.

Class Home extends the kit. Wall frame: `with h.on(a, b, z):` puts local x along the wall, -y out of the wall, z up; a to b as in Kit.wall (outside on the right-hand side)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import Kit, inset, rounded_rect, ROOT, CLEAR
import bpy, numpy as np
from mathutils import Matrix, Vector, Euler, geometry

CLAY = ("Clay_A", "Clay_B", "Clay_C")
R = random.Random


def clip(poly, Q):
    """Cuts a polygon [(u, v, h)] with a convex counter-clockwise outline Q [(u, v)]."""
    out = poly
    for (ax, ay), (bx, by) in zip(Q, Q[1:] + Q[:1]):
        inp, out = out, []; ex, ey = bx - ax, by - ay
        if not inp: break
        D = [ex * (p[1] - ay) - ey * (p[0] - ax) for p in inp]
        for j in range(len(inp)):
            p, q, dp, dq = inp[j], inp[j - 1], D[j], D[j - 1]
            if (dp >= -1e-9) != (dq >= -1e-9): t = dq / (dq - dp); out.append(tuple(q[i] + (p[i] - q[i]) * t for i in range(3)))
            if dp >= -1e-9: out.append(p)
    return out if len(out) > 2 else []


class Home(Kit):
    def __init__(self, id, folder="buildings", footprint=True, seed=1):
        super().__init__(id, team="homes", folder=folder, footprint=footprint); self.r = R(seed * 7919 + sum(map(ord, id)))
        self.alias = {"Trim_Black": "Metal_Dark", "Fabric_Dark": "Metal_Dark", "Trim_Grey": "Metal_Grey", "Trim_Chrome": "Metal_Grey", "Trim_Aluminium": "Metal_Grey", "Trim_Brass": "Metal_Dark", "Wood_Dark": "Timber_Dark"}; self.grain = None; self.tile_n = 8; self.collision = None   # keeps the number of materials of a building low

    def add(self, verts, faces, mat, uv=None, smooth=False):
        """Kit.add with the material alias; double points and broken faces are left out (they can hang the mesh clean-up)."""
        V = [Vector(v) for v in verts]; F, W = [], []; K = [tuple(round(c, 4) for c in v) for v in V]
        for i, f in enumerate(faces):
            g = [j for n, j in enumerate(f) if K[j] != K[f[n - 1]]]
            if len({K[j] for j in g}) < 3 or any(c != c for j in g for c in K[j]): continue
            if len(g) > 4 and len({K[j] for j in g}) < len(g): seen = set(); g = [j for j in g if not (K[j] in seen or seen.add(K[j]))]
            F.append(tuple(g))
            if uv is not None and uv != "unit": W.append([uv[i][n] for n, j in enumerate(f) if j in g][:len(g)] if len(g) == len(f) else [uv[i][list(f).index(j)] for j in g])
        for _ in range(4): mat = self.alias.get(mat, mat)
        if uv is None and self.grain is not None and str(self.M[mat].get("tex")).startswith(("leaf_", "wood_teak", "wood_deck")):      # wood: the grain runs along the piece, every piece has its own part of the picture
            T, G, W, uv = self.stack[-1], self.grain, [], 0; o, q = self.r.uniform(0, 9), self.r.uniform(0, 9)
            for f in F:
                P = [T @ V[j] for j in f]; n = geometry.normal(P) if len(P) > 2 else Vector((0, 0, 1)); s = n.cross(G); s = s.normalized() if s.length > .2 else (Vector((0, 0, 1)).cross(n).normalized() if abs(n.z) < .9 else Vector((1, 0, 0))); g = G if n.cross(G).length > .2 else n.cross(s); W.append([(o + p.dot(s), q + p.dot(g)) for p in P])
        if F: super().add(V, F, mat, uv if uv is None or uv == "unit" else W, smooth)

    def shell(self, pts, z0, z1, mat, op=None, thick=.22, skip=(), **k):
        """Walls around a counter-clockwise outline; op: {edge number: [openings]}."""
        for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
            if i not in skip: self.wall(a, b, z0, z1, thick, mat, (op or {}).get(i, ()), **k)

    def band(self, pts, z, h, mat, out=.03, closed=True, bevel=True):
        """Plinth, string course or cornice strip along wall points (outside on the right)."""
        b = min(.02, out * .6) if bevel else 0; self.sweep([(-.05, 0), (out, 0), (out, h - b), (out - b, h), (-.05, h)], [(*p, z) for p in pts], mat, closed)

    # ---------------------------------------------------------------- frames
    def on(self, a, b, z=0): return self.at((a[0], a[1], z), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))

    def frame(self, o, x, up=(0, 0, 1)):
        X = Vector(x).normalized(); Y = Vector(up).cross(X).normalized(); Z = X.cross(Y); M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(o); return Kit._At(self, M)

    # own sweep: outline in (side, up) of any direction always gives faces that look outwards
    def sweep(self, prof, path, mat, closed=False, up=(0, 0, 1), smooth=False, caps=True):
        prof = list(prof); a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(prof, prof[1:] + prof[:1])); prof = prof[::-1] if a > 0 else prof
        P = [Vector(p) for p in path]; n, m = len(P), len(prof); U = Vector(up); V = []
        for i in range(n):
            a = (P[i] - P[i - 1]).normalized() if (i or closed) else (P[1] - P[0]).normalized(); b = (P[(i + 1) % n] - P[i]).normalized() if (i < n - 1 or closed) else a
            t = (a + b); t = t.normalized() if t.length > 1e-6 else a; s = t.cross(U); s = s.normalized() if s.length > 1e-4 else t.cross(Vector((1, 0, 0))).normalized(); u = s.cross(t); k_ = 1 / max(.3, math.sqrt(max(0, (1 + a.dot(b)) / 2))); V += [P[i] + s * (x * k_) + u * y for x, y in prof]
        with self.along(P[1] - P[0] if n == 2 else max((b - a for a, b in zip(P, P[1:])), key=lambda d: d.length)): self.add(V, [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n if closed else n - 1) for j in range(m)], mat, smooth=smooth)
        if caps and not closed: self.add(V, [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))], mat)

    def tube(self, path, r, mat, seg=8, closed=False):
        self.sweep([(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)], path, mat, closed, smooth=True)

    def rail(self, path, w, h, mat, closed=False, up=(0, 0, 1)): self.sweep([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], path, mat, closed, up)

    def beam(self, a, b, w, h, mat, up=(0, 0, 1)): self.sweep([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], [a, b], mat, up=up)

    def along(self, d):
        """with h.along(local direction): wood added inside gets its grain that way."""
        h = self; w = (h.stack[-1].to_3x3() @ Vector(d)).normalized()
        class A:
            def __enter__(s): s.old, h.grain = h.grain, w
            def __exit__(s, *a): h.grain = s.old
        return A()

    def box(self, size, loc, mat, bevel=0.0, yaw=0, faces="all", taper=1.0):
        i = max(range(3), key=lambda k: size[k]); a = math.radians(yaw)
        with self.along(((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1))[i]): super().box(size, loc, mat, bevel, yaw, faces, taper)

    def cable(self, a, b, sag=.3, r=.012, mat="Trim_Black", n=10):
        a, b = Vector(a), Vector(b); self.tube([a + (b - a) * (i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, mat, 5)

    def twoside(self, verts, faces, mat, gap=.001):
        """Thin sheet seen from both sides (the back is 1 mm behind, or the clean-up would merge the two)."""
        V = [Vector(v) for v in verts]; N = [Vector((0, 0, 0)) for _ in V]; faces = [t for f in faces for t in ([(f[0], f[1], f[2]), (f[0], f[2], f[3])] if len(f) == 4 else [tuple(f)])]
        for f in faces:
            n = (V[f[1]] - V[f[0]]).cross(V[f[-1]] - V[f[0]])
            for j in f: N[j] += n
        self.add(V, faces, mat); self.add([v - n.normalized() * gap for v, n in zip(V, N)], [tuple(f)[::-1] for f in faces], mat)

    def plate(self, P, t, mat, y=0.0):
        """Sawn board: outline (x, z), counter-clockwise for somebody outside, thickness t around y of a wall frame."""
        n = len(P); self.add([(x, y - t / 2, z) for x, z in P] + [(x, y + t / 2, z) for x, z in P], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], mat)

    def railing(self, path, h, mat="Trim_White", kind="bars", gap=.11, glass="Glass_Railing", r=.022):
        super().railing(path, h, mat, kind, gap, glass, r)
        if kind == "glass":                                                       # clear glass is drawn from one side only: a second sheet for the other side
            P = [Vector(p) for p in path]
            for a, b in zip(P, P[1:]): d = (b - a).normalized(); s = d.cross(Vector((0, 0, 1))) * -.010; o = Vector((0, 0, .06)) + s; self.quad(b + o, a + o, a + Vector((0, 0, h * .96)) + s, b + Vector((0, 0, h * .96)) + s, glass)

    def mesh(self, a, b, z0, z1, mat="Screen_Mesh"):
        """Upright insect screen or net between two points (x, y)."""
        self.twoside([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], mat, .003)

    def plank(self, a, b, w, t, mat, up=(0, 0, 1), ch=.006, side=0.0):
        """A board from a to b (top middle line) with chamfered top edges and its own piece of the wood picture (grain along the board)."""
        a, b, U = Vector(a), Vector(b), Vector(up); d = (b - a).normalized(); s = d.cross(U).normalized(); u = s.cross(d); L = (b - a).length; h = w / 2
        pr = [(-h, -t), (-h, -ch), (-h + ch, 0), (h - ch, 0), (h, -ch), (h, -t)]; m = len(pr); V = [p + s * x + u * z for p in (a, b) for x, z in pr]; cu = [0, t, t + ch, t + w - ch, t + w, 2 * t + w, 3 * t + w]; o, q = self.r.uniform(0, 8), self.r.uniform(0, 8)
        F, W = [], []
        for j in range(m): c0, c1 = cu[j], cu[j + 1] if j < m - 1 else cu[j] + w; F.append((j, j + 1 if j < m - 1 else 0, m + (j + 1) % m, m + j)); W.append([(o + c0, q), (o + c1, q), (o + c1, q + L), (o + c0, q + L)])
        F += [tuple(range(m))[::-1], tuple(range(m, 2 * m))]; W += [[(o + p[0], q + p[1]) for p in pr][::-1], [(o + p[0], q + p[1]) for p in pr]]; self.add(V, F, mat, W)

    def poly(self, pts, mat, uv=None): self.add(pts, [tuple(range(len(pts)))], mat, uv)

    # ---------------------------------------------------------------- letters (Blender's own font, real geometry)
    def text(self, s, h, loc, mat, depth=.03, yaw=0, align="CENTER", bold=.0, space=1.0, spacing=1.0):
        """Raised letters of capital height h; loc = middle of the base line, they look along yaw (0 = +X)."""
        c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = h / .70; c.extrude = depth / 2; c.offset = bold; c.align_x = align; c.space_character = spacing; c.resolution_u = 3; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o)
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = [(v.co.z + depth / 2, v.co.x * space, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        with self.at(loc, yaw): self.add(V, F, mat)
        w = max((v[1] for v in V), default=0) - min((v[1] for v in V), default=0); bpy.data.objects.remove(o); bpy.data.curves.remove(c); return w

    def poster(self, name, w, loc, yaw=0, frame=None, h=None, t=.02, mat="Sign_Homes"):
        """Picture from the team atlas (Tools/art/homes/atlas.json), centre at loc, looks along yaw."""
        u0, v0, u1, v1 = json.load(open(ROOT + "/Tools/art/homes/atlas.json"))[name]; h = h or w * (v1 - v0) / (u1 - u0)
        with self.at(loc, yaw):
            if frame: self.box((t, w + .08, h + .08), (-t / 2, 0, 0), frame, bevel=.004)
            self.add([(.004, -w / 2, -h / 2), (.004, w / 2, -h / 2), (.004, w / 2, h / 2), (.004, -w / 2, h / 2)], [(0, 1, 2, 3)], mat, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])

    # ---------------------------------------------------------------- roofs
    def cover(self, poly, kind="barrel", mats=CLAY, seam=.42, base=None, org=None):
        """Real roofing on a flat sloping polygon; corners counter-clockwise seen from above, the first edge is the eave. kind: barrel, flat, shingle, seam, corr."""
        P = [Vector(p) for p in poly]; O, U, N = org or (P[0], (P[1] - P[0]).normalized(), (P[1] - P[0]).cross(P[-1] - P[0]).normalized()); V = N.cross(U); Q = [((p - O).dot(U), (p - O).dot(V)) for p in P]; r = self.r; B = {}
        u0, u1, v0, v1 = min(q[0] for q in Q), max(q[0] for q in Q), min(q[1] for q in Q), max(q[1] for q in Q); E = [(a, b) for a, b in zip(Q, Q[1:] + Q[:1])]
        J0, I0 = lambda ex: int(math.floor(v0 / ex + 1e-6)), lambda W: int(math.floor(u0 / W + 1e-6))
        ins = lambda u, v: all((b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0]) >= -1e-6 for a, b in E)

        def put(mat, faces, whole):
            vs, fs = B.setdefault(mat, ([], []))
            for f in faces:
                f = f if whole else clip(f, Q)
                if not f: continue
                k = len(vs); vs += [O + U * p[0] + V * p[1] + N * p[2] for p in f]; fs.append(tuple(range(k, k + len(f))))

        def cell(a, b, c, d):
            t = [ins(a, c), ins(b, c), ins(b, d), ins(a, d)]
            if all(t): return 1
            return 0 if (any(t) or clip([(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], Q)) else None
        if kind in ("barrel", "corr"):
            pw, ex, amp, lift, n = (.30, .40, .034, .030, self.tile_n) if kind == "barrel" else (.10, 1.9, .010, .006, 8); hh = lambda u: amp + amp * math.cos(2 * math.pi * u / pw + math.pi * (7 / 6 if kind == "barrel" and n == 6 else 1)); W = pw if kind == "barrel" else .9
            for j in range(J0(ex), int(v1 / ex) + 1):
                a, b = j * ex, (j + 1) * ex; low = -.02 if j == 0 else 0
                for i in range(I0(W), int(math.ceil(u1 / W)) + 1):
                    x = i * W; c = cell(x, x + W, a, b)
                    if c is None: continue
                    q = r.random(); m = mats[0] if q < .62 else mats[1 % len(mats)] if q < .88 else mats[2 % len(mats)]; dz = r.uniform(0, .006) if kind == "barrel" else 0; k = n if kind == "barrel" else round(W / pw) * n; us = [x + W * s / k for s in range(k + 1)]; H = [hh(u) + dz for u in us]
                    put(m, [f for s in range(k) for f in ([(us[s], a, H[s] + lift), (us[s + 1], a, H[s + 1] + lift), (us[s + 1], b, H[s + 1]), (us[s], b, H[s])], [(us[s], a, H[s] - .004 if j else -.03), (us[s + 1], a, H[s + 1] - .004 if j else -.03), (us[s + 1], a, H[s + 1] + lift), (us[s], a, H[s] + lift)])], c)
        elif kind in ("flat", "shingle"):
            W, ex, th, gap = (.33, .36, .030, .006) if kind == "flat" else (.31, .15, .010, .0)
            put(base or mats[0], [[(q[0], q[1], .002) for q in Q]], True)
            for j in range(J0(ex), int(v1 / ex) + 1):
                a, b = j * ex, (j + 1) * ex; sh = (j % 2) * W / 2 if kind == "flat" else (j * 7 % 5) * W / 5
                for i in range(I0(W) - 1, int(math.ceil(u1 / W)) + 2):
                    w = W; x = i * W - sh; c = cell(x, x + w, a, b)
                    if c is None: continue
                    q = r.random(); m = mats[0] if q < .6 else mats[1 % len(mats)] if q < .86 else mats[2 % len(mats)]; t = th + r.uniform(-.003, .004) if kind == "flat" else r.uniform(.006, .016); p, q_ = x + gap / 2, x + w - gap / 2; z = .004
                    F = [[(p, a, t), (q_, a, t), (q_, b, z), (p, b, z)], [(p, a, -.01), (q_, a, -.01), (q_, a, t), (p, a, t)]]
                    if kind == "flat": F += [[(q_, a, 0), (q_, b, 0), (q_, b, z), (q_, a, t)], [(p, b, 0), (p, a, 0), (p, a, t), (p, b, z)]]
                    put(m, F, c)
        elif kind == "seam":
            put(mats[0], [[(q[0], q[1], .012) for q in Q]], True); (v0 < 1e-3) and put(mats[0], [[(u0, 0, -.012), (u1, 0, -.012), (u1, 0, .012), (u0, 0, .012)]], False); n0 = int(math.ceil(u0 / seam - 1e-6))
            for i in range(n0, int(math.floor(u1 / seam + 1e-6)) + 1):
                x = i * seam; p, q = x - .011, x + .011; c = 0; h = .042
                put(mats[0], [[(p, v0, h), (q, v0, h), (q, v1, h), (p, v1, h)], [(q, v0, 0), (q, v1, 0), (q, v1, h), (q, v0, h)], [(p, v1, 0), (p, v0, 0), (p, v0, h), (p, v1, h)], [(p, v0, 0), (q, v0, 0), (q, v0, h), (p, v0, h)]], c)
        for m, (vs, fs) in B.items(): self.add(vs, fs, m, smooth=True)

    def caps(self, p, q, mats=CLAY, r=.115, flat=1.0, step=.36, end=True):
        """Row of overlapping half-round ridge tiles from p up to q."""
        p, q = Vector(p), Vector(q); L = (q - p).length; n = max(1, round(L / step)); s = L / n; g = self.r
        with self.frame(p, q - p):
            for i in range(n):
                a, b, m = i * s - .03, (i + 1) * s + .03, 6; z = g.uniform(-.004, .004); A = [math.pi * t / m for t in range(m + 1)]; k = g.random(); mt = mats[0] if k < .6 else mats[1 % len(mats)] if k < .87 else mats[2 % len(mats)]
                V = [(x, -math.cos(t) * rr, math.sin(t) * rr * flat + dz + z) for x, rr, dz in ((a, r * 1.06, .022), (b, r * .92, -.004)) for t in A]; e = m + 1; self.add([V[0], V[e], (b, V[e][1], -.09), (a, V[0][1], -.09), V[m], V[e + m], (b, V[e + m][1], -.09), (a, V[m][1], -.09)], [(0, 3, 2, 1), (4, 5, 6, 7)], mt); self.add(V, [(t + 1, t, e + t, e + t + 1) for t in range(m)], mt, smooth=True)
                V2 = [(a, -math.cos(t) * rr, math.sin(t) * rr * flat + .022 + z) for rr in (r * 1.06, r * .90) for t in A]; self.add(V2, [(t, t + 1, e + t + 1, e + t) for t in range(m)], mt)
            if end:
                for x, o in ((-.02, 1), (L + .02, -1)): self.add([(x, -math.cos(math.pi * t / 6) * r * .98, math.sin(math.pi * t / 6) * r * flat + .015) for t in range(7)] + [(x, r * .98, -.09), (x, -r * .98, -.09)], [tuple(range(9))[::o]], mats[0])

    def roof(self, x0, x1, y0, y1, z, tan, axis="y", ends="hh", **k): return self.roofs([dict(x0=x0, x1=x1, y0=y0, y1=y1, z=z, tan=tan, axis=axis, ends=ends)], **k)[0]

    def roofs(self, specs, cover="barrel", mats=CLAY, fascia="Trim_White", soffit="Trim_White", gutters="", gmat=None, flat=True, fh=.17, cap=None, base=None, rafters=0.0, seam=.42, drop=0.0, go=.5):
        """One roof made of several hipped, gabled or single-pitch parts (dicts x0 x1 y0 y1 = eave lines, z, tan, axis of the ridge, ends "hg" = low end hipped, high end gabled; or shed="f": falls to that side).
        Parts may overlap: hidden pieces are cut away, valleys come out right. gutters: sides of "fblr" (front, back, left +Y, right -Y). Returns the ridge heights."""
        S = []
        for s in specs:
            x0, x1, y0, y1, z, t = s["x0"], s["x1"], s["y0"], s["y1"], s["z"], s["tan"]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; e = s.get("ends", "hh"); PL, lines, rakes = {}, [], []
            C = dict(f=[(x1, y0, z), (x1, y1, z)], b=[(x0, y1, z), (x0, y0, z)], l=[(x1, y1, z), (x0, y1, z)], r=[(x0, y0, z), (x1, y0, z)])
            if "shed" in s:
                q = s["shed"]; o = dict(f="b", b="f", l="r", r="l")[q]; up = z + ((x1 - x0) if q in "fb" else (y1 - y0)) * t; PL[q] = C[q] + [(p[0], p[1], up) for p in C[o]]; zr = up; P4 = PL[q]; rakes = [(P4[0], P4[3]), (P4[1], P4[2]), (P4[3], P4[2])]
            else:
                ax = s.get("axis", "y"); h = (x1 - x0) / 2 if ax == "y" else (y1 - y0) / 2; lo, hi = (y0, y1) if ax == "y" else (x0, x1); a = lo + (h if e[0] == "h" else 0); b = hi - (h if e[1] == "h" else 0); zr = z + h * t
                if a > b: a = b = (lo + hi) / 2
                A, B = ((cx, a, zr), (cx, b, zr)) if ax == "y" else ((a, cy, zr), (b, cy, zr)); eq = b - a < .02
                PL = dict(f=C["f"] + [B, A], b=C["b"] + [A, B]) if ax == "y" else dict(l=C["l"] + [A, B], r=C["r"] + [B, A])
                if eq: PL = {k_: v[:3] for k_, v in PL.items()}
                sd = ("r", "l") if ax == "y" else ("b", "f")
                for i, apex in enumerate((A, B)):
                    if e[i] == "h": PL[sd[i]] = C[sd[i]] + [apex]; lines += [(C[sd[i]][0], apex), (C[sd[i]][1], apex)]
                    else: rakes += [(C[sd[i]][0], apex), (C[sd[i]][1], apex)]
                if not eq: lines.append((A, B))
            D = []
            for k_, p in PL.items():
                a, b, c = Vector(p[0]), Vector(p[1]), Vector(p[-1]); n = (b - a).cross(c - a); D.append((k_, p, (-n.x / n.z, -n.y / n.z, (n.x * a.x + n.y * a.y) / n.z + a.z)))
            S.append(dict(box=(x0, x1, y0, y1), pl=D, lines=lines, rakes=rakes, z=z, tan=t, zr=zr, C=C, ax=s.get("axis", "y"), e=e if "shed" not in s else "ss", go=s.get("go", go)))

        def H(s, x, y):
            a, b, c, d = s["box"]
            return min(p[2][0] * x + p[2][1] * y + p[2][2] for p in s["pl"]) if a - 1e-6 <= x <= b + 1e-6 and c - 1e-6 <= y <= d + 1e-6 else -1e9

        def half(poly, n):                                             # part of a polygon [(x, y, z)] with n.x + n.y + n.d >= 0
            out = []
            for i in range(len(poly)):
                p, q = poly[i], poly[i - 1]; dp, dq = (n[0] * v[0] + n[1] * v[1] + n[2] for v in (p, q))
                if (dp >= 0) != (dq >= 0): t = dq / (dq - dp); out.append(tuple(q[j] + (p[j] - q[j]) * t for j in range(3)))
                if dp >= 0: out.append(p)
            ar = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(out, out[1:] + out[:1]))) / 2; return out if len(out) > 2 and ar > 1e-4 else []

        def cut(poly, i, plane, flatz=False):                          # pieces of the polygon that no other part covers
            P_ = [poly]
            for j, o in enumerate(S):
                if j == i: continue
                a, b, c, d = o["box"]; e = -1e-4 if j < i else 1e-4
                if not flatz:                                             # a lower roof goes on under the overhang of a higher one
                    v = o["go"] if abs(o["z"] - S[i]["z"]) > .1 else 0; ex = [v + (o["go"] if ch == "g" and not v else 0) for ch in o["e"]]; a, b, c, d = (a + ex[0], b - ex[1], c + v, d - v) if o["ax"] == "x" else (a + v, b - v, c + ex[0], d - ex[1])
                N = [(1, 0, -a), (-1, 0, b), (0, 1, -c), (0, -1, d)]
                if flatz:
                    if abs(o["z"] - S[i]["z"]) > .02 or j > i: continue
                else: N += [(q[2][0] - plane[0], q[2][1] - plane[1], q[2][2] - plane[2] - e) for q in o["pl"]]
                if any(abs(n[0]) + abs(n[1]) < 1e-7 and n[2] < 0 for n in N): continue
                N = [n for n in N if abs(n[0]) + abs(n[1]) >= 1e-7]; new = []
                for p in P_:
                    for n in N:
                        out = half(p, (-n[0], -n[1], -n[2])); new += [out] if out else []; p = half(p, n)
                        if not p: break
                P_ = new
            return P_

        def seen(i, p, q, off, eave=False):                            # visible stretches of a line
            p, q = Vector(p), Vector(q); L = (q - p).length; n = max(2, int(L / .05)); d = (q - p).normalized(); s = Vector((d.y, -d.x, 0)).normalized(); run, out = None, []
            for t in range(n + 1):
                c = p + (q - p) * (t / n); ok = True
                for o in ((-off, off) if not eave else (-off,)):
                    m = c + s * o; own = H(S[i], m.x, m.y)
                    for j, r_ in enumerate(S):
                        if j != i and own > -1e8 and H(r_, m.x, m.y) > own + (1e-3 if j > i else -1e-3): ok = False
                if eave: m = c + s * .06; ok = ok and not any(j != i and H(r_, m.x, m.y) > c.z - .05 for j, r_ in enumerate(S))
                if ok: run = (run[0], t) if run else (t, t)
                if run and (not ok or t == n):
                    if run[1] > run[0]: out.append((p + (q - p) * (run[0] / n), p + (q - p) * (run[1] / n), run[0] == 0, run[1] == n))
                    run = None
            return out
        rr, fl = (.115, 1.0) if cover == "barrel" else (.12, .62) if cover == "flat" else (.10, .42); caps = cap or mats; keep = {}; i_ = .045
        for i, s in enumerate(S):
            for k_, p, pl in s["pl"]:
                a, b, c = Vector(p[0]), Vector(p[1]), Vector(p[-1]); O, U, N = keep.setdefault(tuple(round(v, 3) for v in pl), (a, (b - a).normalized(), (b - a).cross(c - a).normalized()))
                for piece in cut(p, i, pl): self.cover(piece, cover, mats, seam=seam, base=base, org=(O, U, N))
                if not flat or "g" in s["e"]:
                    for piece in cut(p, i, pl): self.poly([(v[0], v[1], v[2] - .05) for v in piece][::-1], soffit)
            for p, q in s["lines"]:
                for a, b, *_ in seen(i, p, q, .12):
                    d = Vector((0, 0, .03))
                    if cover in ("seam", "corr"): self.sweep([(-.13, -.055), (-.13, -.045), (0, .02), (.13, -.045), (.13, -.055), (0, .008)], [a + d * 1.6, b + d * 1.6], caps[0])
                    else: self.caps(a + d * .9, b + d * .9, caps, rr, fl)
            for k_, p, pl in s["pl"]:
                E = s["C"][k_]
                for a, b, e0, e1 in seen(i, E[0], E[1], .06, True):
                    with self.on(a, b, s["z"]):
                        l = (b - a).length; g0, g1 = (i_ if e0 else 0), (i_ if e1 else 0)
                        self.box((l - g0 - g1 + .03, .03, fh), (g0 + (l - g0 - g1) / 2, i_ + .015, -fh / 2 + .02), fascia); self.box((l - g0 - g1, .012, .05), (g0 + (l - g0 - g1) / 2, i_ - .004, -.005), fascia)
                        self.quad((0, 0, -.006), (0, i_, -.006), (l, i_, -.006), (l, 0, -.006), fascia)
                        if k_ in gutters:
                            gm = gmat or fascia; self.sweep([(0, 0), (0, -.10), (.075, -.10), (.105, -.045), (.118, -.005), (.118, 0), (.108, 0), (.095, -.045), (.07, -.088), (.012, -.088), (.012, 0)], [(g0, i_, -.012), (l - g1, i_, -.012)], gm)
                            for t in range(int(l / .9) + 1): self.box((.02, .11, .008), (min(l - .02, .1 + t * .9), i_ - .055, -.016), gm)
                        if rafters:
                            n = max(1, round(l / .61))
                            for t in range(n + 1): x = .08 + (l - .16) * t / n; self.beam((x, .09, -.11 + .09 * s["tan"]), (x, rafters + .1, -.11 + (rafters + .1) * s["tan"]), .05, .11, fascia)
            for p, q in s["rakes"]:
                m = (Vector(p) + Vector(q)) / 2; ins = Vector(((s["box"][0] + s["box"][1]) / 2, (s["box"][2] + s["box"][3]) / 2, 0)) - m; d = (Vector(q) - Vector(p)).normalized(); side = Vector((d.y, -d.x, 0)).normalized(); side = -side if side.dot(ins) > 0 else side
                if any(j != i and H(o, (m + side * .1).x, (m + side * .1).y) > m.z - .02 for j, o in enumerate(S)): continue
                w = side * -.02; self.sweep([(-.016, -fh - .02), (.016, -fh - .02), (.016, .03), (-.016, .03)], [Vector(p) + w, Vector(q) + w], fascia); self.sweep([(-.035, .02), (.035, .02), (.035, .06), (-.035, .06)], [Vector(p) + w, Vector(q) + w], fascia if cover in ("shingle",) else caps[0])
            if flat:
                x0, x1, y0, y1 = s["box"]; zs = s["z"] - fh + .03 - drop
                for k_, sg in ((0, -1), (1, 1)):                          # boxed eaves end at the gable wall; a closing triangle stands just behind it
                    if s["e"][k_] != "g": continue
                    if s["ax"] == "x":
                        q = (x1 if k_ else x0) - sg * (s["go"] + .012); V = [(q, y0 + i_, zs), (q, y1 - i_, zs), (q, y1 - i_, s["z"] - .03), (q, (y0 + y1) / 2, s["zr"] - .05), (q, y0 + i_, s["z"] - .03)]; x0, x1 = (x0, q - i_ + 0.0) if k_ else (q - i_, x1)
                        x1 = q + i_ if k_ else x1
                    else:
                        q = (y1 if k_ else y0) - sg * (s["go"] + .012); V = [(x1 - i_, q, zs), (x0 + i_, q, zs), (x0 + i_, q, s["z"] - .03), ((x0 + x1) / 2, q, s["zr"] - .05), (x1 - i_, q, s["z"] - .03)]; y0, y1 = (y0, q + i_) if k_ else (q - i_, y1)
                    self.poly(V if k_ else V[::-1], soffit)
                for piece in cut([(x0 + i_, y0 + i_, 0), (x1 - i_, y0 + i_, 0), (x1 - i_, y1 - i_, 0), (x0 + i_, y1 - i_, 0)], i, None, True): self.poly([(v[0], v[1], zs) for v in piece][::-1], soffit)
        return [s["zr"] for s in S]

    def gable(self, a, b, z, rise, mat, t=.02, siding=0.0, thick=.0):
        """Triangle wall over a-b (outside as in wall)."""
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        with self.on(a, b, z):
            if not siding: self.poly([(0, 0, 0), (L, 0, 0), (L / 2, 0, rise)], mat)
            else:
                n = int(rise / siding) + 1
                for i in range(n):
                    z0, z1 = i * siding, min(rise, (i + 1) * siding); f = lambda q: (q / rise) * L / 2
                    if z1 - z0 < .01: continue
                    with self.along((1, 0, 0)): self.quad((f(z0), -t, z0), (L - f(z0), -t, z0), (L - f(z1), -.004, z1), (f(z1), -.004, z1), mat)
                    self.quad((f(z0), 0, z0), (L - f(z0), 0, z0), (L - f(z0), -t, z0), (f(z0), -t, z0), mat)
            if thick: self.poly([(L, thick, 0), (0, thick, 0), (L / 2, thick, rise)], mat)

    # ---------------------------------------------------------------- walls
    def siding(self, a, b, z0, z1, mat, openings=(), exp=.16, corner="Trim_White", t=.022, batten=False):
        """Clapboards (or board and batten) as geometry in front of a wall made with Kit.wall."""
        L = math.hypot(b[0] - a[0], b[1] - a[1]); H = z1 - z0
        with self.on(a, b, z0):
            if batten:
                n = max(1, round(L / exp)); s = L / n
                for i in range(n + 1):
                    x = i * s; seg = [(0, H)]
                    for o in openings:
                        if o[0] - .02 < x < o[1] + .02: seg = [q for (p0, p1) in seg for q in ((p0, min(p1, o[2])), (max(p0, o[3]), p1)) if q[1] - q[0] > .02]
                    for p, q in seg: self.box((.045, .022, q - p), (x, -.011, (p + q) / 2), mat, faces="XxyZz")
            else:
                n = max(1, round(H / exp)); s = H / n; us = sorted({0, L, *[o[0] for o in openings], *[o[1] for o in openings]})
                for i in range(n):
                    z, zz = i * s, (i + 1) * s; run = None; R_ = []
                    for p, q in zip(us, us[1:]):
                        free = not any(o[0] < (p + q) / 2 < o[1] and o[2] < (z + zz) / 2 < o[3] for o in openings)
                        if free: run = [run[0], q] if run else [p, q]
                        if run and (not free or q == L): R_.append(run); run = None
                    for p, q in R_:
                      with self.along((1, 0, 0)): self.quad((p, -t, z), (q, -t, z), (q, -.004, zz), (p, -.004, zz), mat); self.quad((p, 0, z), (q, 0, z), (q, -t, z), (p, -t, z), mat); self.quad((q, -t, z), (q, 0, z), (q, 0, zz), (q, -.004, zz), mat); self.quad((p, 0, z), (p, -t, z), (p, -.004, zz), (p, 0, zz), mat)
            if corner:
                for x in (0, L): self.box((.11, .034, H), (x + (.04 if x == 0 else -.04), -.016, H / 2), corner)

    def arch(self, rise, mat, inner=None, then=None, seg=18, trim=None, tw=.12, key=False, tout=.03):
        """Opening kind for Kit.wall: fills the corners of the rectangle so that an arch of that rise remains (rise = half the width: round). then: function(w, h, t) drawn in the opening."""
        def f(w, h, t):
            c = w / 2; rr = (c * c + rise * rise) / (2 * rise); a0 = math.asin(min(1, c / rr)); A = [(-a0 + 2 * a0 * i / seg) if rise < c - 1e-6 else (-math.pi / 2 + math.pi * i / seg) for i in range(seg + 1)]; cz = h - rr; arc = [(c + rr * math.sin(q), cz + rr * math.cos(q)) for q in A]; f.arc = arc; m = seg // 2
            for i in range(seg):
                (x0, z0), (x1, z1) = arc[i], arc[i + 1]; k = 0 if i < m else w
                self.add([(k, 0, h), (x0, 0, z0), (x1, 0, z1), (k, t, h), (x0, t, z0), (x1, t, z1)], [(0, 1, 2)], mat); self.add([(k, t, h), (x0, t, z0), (x1, t, z1)], [(2, 1, 0)], inner or mat)
                self.add([(x0, 0, z0), (x0, t, z0), (x1, t, z1), (x1, 0, z1)], [(0, 1, 2, 3)], mat, smooth=True)
            if trim: self.arch_trim(arc, trim, tw, tout, key, 0)
            if then: then(w, h, t)
        return f

    def arch_trim(self, arc, mat, tw=.12, out=.03, key=False, low=0.0):
        c = (arc[0][0] + arc[-1][0]) / 2; P = [(arc[0][0], low)] + list(arc) + [(arc[-1][0], low)] if low is not None else list(arc); cz = arc[0][1]; O = []
        for i, (x, z) in enumerate(P):
            a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; nx, nz = -(b[1] - a[1]) / d, (b[0] - a[0]) / d; O.append((x + nx * tw, z + nz * tw))
        for i in range(len(P) - 1):
            (x0, z0), (x1, z1), (p0, q0), (p1, q1) = P[i], P[i + 1], O[i], O[i + 1]
            self.add([(x0, -out, z0), (x1, -out, z1), (p1, -out, q1), (p0, -out, q0), (x0, 0, z0), (x1, 0, z1), (p1, 0, q1), (p0, 0, q0)], [(0, 1, 2, 3), (3, 2, 6, 7), (1, 0, 4, 5)], mat, smooth=True)
        if key: self.box((.16, .06 + out, .30), (c, -(.06 + out) / 2, max(z for _, z in arc) + .10), mat, bevel=.012)

    # ---------------------------------------------------------------- windows (opening kinds: x 0..w, outside -y, z 0..h)
    def louvre(self, w, h, mat, th=.032, pitch=.055, mid=True):
        """Shutter leaf standing on the origin, x 0..w, back at y = 0, front at y = -th."""
        s = .05
        for x in (s / 2, w - s / 2): self.box((s, th, h), (x, -th / 2, h / 2), mat, bevel=.004)
        rows = [(s * 1.3, h * .5 - s / 2), (h * .5 + s / 2, h - s)] if mid else [(s, h - s)]
        for z, hh in ((s * .65, s * 1.3), (h - s / 2, s), *(((h * .5, s),) if mid else ())): self.box((w - 2 * s, th * .9, hh), (w / 2, -th / 2, z), mat)
        for z0, z1 in rows:
            n = max(1, int((z1 - z0) / pitch)); q = (z1 - z0) / n
            for i in range(n):
                z = z0 + i * q; self.add([(s, -th + .004, z), (w - s, -th + .004, z), (w - s, -.006, z + q * 1.15), (s, -.006, z + q * 1.15), (s, -th + .004, z - .008), (w - s, -th + .004, z - .008)], [(0, 1, 2, 3), (4, 5, 1, 0)], mat)

    def boards(self, w, h, mat, th=.035, n=3, z_=False):
        """Board and batten shutter or gate leaf."""
        for i in range(n): self.box((w / n - .006, th, h), (w * (i + .5) / n, -th / 2, h / 2), mat, bevel=.004)
        for z in (h * .16, h * .84): self.box((w - .04, .022, .09), (w / 2, -th - .011, z), mat, bevel=.004)
        if z_: self.beam((.06, -th - .011, h * .2), (w - .06, -th - .011, h * .8), .07, .02, mat, up=(0, 1, 0))

    def pane(self, x0, x1, z0, z1, y, cols, rows, frame, glass, fw=.045, d=.035, mw=.018):
        for x in (x0 + fw / 2, x1 - fw / 2): self.box((fw, d, z1 - z0), (x, y, (z0 + z1) / 2), frame)
        for z in (z0 + fw / 2, z1 - fw / 2): self.box((x1 - x0 - 2 * fw, d, fw), ((x0 + x1) / 2, y, z), frame)
        for i in range(1, cols): self.box((mw, d * .7, z1 - z0 - 2 * fw), (x0 + fw + (x1 - x0 - 2 * fw) * i / cols, y - .003, (z0 + z1) / 2), frame)
        for i in range(1, rows): self.box((x1 - x0 - 2 * fw, d * .7, mw), ((x0 + x1) / 2, y - .003, z0 + fw + (z1 - z0 - 2 * fw) * i / rows), frame)
        self.quad((x0 + fw, y, z0 + fw), (x1 - fw, y, z0 + fw), (x1 - fw, y, z1 - fw), (x0 + fw, y, z1 - fw), glass)

    def sash(self, cols=2, rows=2, units=None, frame="Trim_White", glass="Glass_Window", case=None, cw=.10, sill=True, shutters=None, sw=None, skind="louvre", hood=False, box=None, grid="all", ac=False, bahama=None, proud=.025, smat=None):
        """Single-hung window(s) with casing, drip cap, sill, shutters, flower box, Bahama shutter or window air conditioner."""
        def f(w, h, t):
            y = min(t * .5, .09); n = units or max(1, round(w / 1.15)); g = .07; uw = (w - g * (n - 1)) / n
            for i in range(n):
                x0 = i * (uw + g); x1 = x0 + uw; m = h * .5
                if i: self.box((g, .07, h), (x0 - g / 2, y, h / 2), frame)
                self.pane(x0, x1, m - .02, h, y, cols, rows if grid != "none" else 1, frame, glass); self.pane(x0, x1, 0, m + .02, y + .035, cols if grid == "all" else 1, rows if grid == "all" else 1, frame, glass); self.box((.05, .02, .02), ((x0 + x1) / 2, y + .01, m + .03), "Trim_Chrome")
                if ac and i == 0:
                    aw = min(.62, uw - .1); self.box((aw, .5, .38), ((x0 + x1) / 2, -.12, .22), "Metal_White", bevel=.02)
                    for q in range(7): self.box((aw - .08, .01, .018), ((x0 + x1) / 2, -.372, .09 + q * .042), "Trim_Grey")
                    self.beam(((x0 + x1) / 2 - .2, 0, -.25), ((x0 + x1) / 2 - .2, -.3, .03), .025, .025, "Trim_Grey"); self.beam(((x0 + x1) / 2 + .2, 0, -.25), ((x0 + x1) / 2 + .2, -.3, .03), .025, .025, "Trim_Grey")
            if case:
                for x in (-cw / 2, w + cw / 2): self.box((cw, proud * 2, h), (x, 0, h / 2), case)
                self.box((w + 2 * cw + .04, proud * 2 + .01, cw * 1.15), (w / 2, 0, h + cw * .575), case); self.box((w + 2 * cw + .12, proud * 2 + .07, .03), (w / 2, 0, h + cw * 1.15 + .015), case, bevel=.006)
            if sill: self.box((w + 2 * (cw if case else .06), .15, .055), (w / 2, -.02, -.028), smat or case or frame, bevel=.010)
            if hood: self.box((w + .5, .55, .07), (w / 2, -.27, h + .22), smat or case or frame, bevel=.015)
            if shutters:
                s = sw or min(.5, w * .5); o = (cw if case else .03) + .01
                for x, a in ((-o - s, 2), (w + o, -2)):
                    with self.at((x, -.012, .0)): self.louvre(s, h, shutters) if skind == "louvre" else self.boards(s, h, shutters)
                    for z in (.25, h - .25): self.box((.05, .05, .035), (x + (s if a > 0 else 0), -.03, z), "Metal_Dark")
            if bahama:
                L, W = h * .96, w + .16; n2 = max(1, round(W / .85)); S, C = math.sin(math.radians(38)), math.cos(math.radians(38))
                with self.at((-.08, -.05, h + .04), roll=-38):
                    for i in range(n2):
                        with self.at((i * W / n2, 0, -L)): self.louvre(W / n2, L, bahama, mid=False)
                self.box((W, .05, .06), (w / 2, -.025, h + .05), bahama)
                for x in (.04, w - .04): self.tube([(x, -.01, h * .30), (x, -.05 - S * L * .80, h + .04 - C * L * .80)], .011, "Metal_Dark", 6)
            if box: self.flowerbox(w / 2, -.02, w + .1, box)
        return f

    def slider(self, cols=2, frame="Trim_Aluminium", glass="Glass_Window", fw=.055, tracks=True):
        def f(w, h, t):
            y = min(t * .5, .1); lw = w / cols
            for z in (.02, h - .025): self.box((w, .1, .05), (w / 2, y, z), frame)
            for x in (.02, w - .02): self.box((.04, .1, h), (x, y, h / 2), frame)
            for i in range(cols): self.pane(max(.03, i * lw - .03), min(w - .03, (i + 1) * lw + .03), .045, h - .05, y + (.022 if i % 2 else -.022), 1, 1, frame, glass, fw)
            x = lw + (.02 if cols > 1 else -.1); self.box((.025, .03, .3), (x, y - .055, 1.05), "Metal_Dark", bevel=.006)
        return f

    def slider_french(self, frame="Trim_White", glass="Glass_Window", cols=2, rows=4, metal="Metal_Dark", case=True):
        """Pair of French doors with small panes."""
        def f(w, h, t):
            y = min(t * .55, .11); self.box((.05, .1, h), (.025, y, h / 2), frame); self.box((.05, .1, h), (w - .025, y, h / 2), frame); self.box((w - .1, .1, .06), (w / 2, y, h - .03), frame); m = w / 2
            for a, b, k in ((.05, m - .003, 1), (m + .003, w - .05, -1)):
                self.pane(a, b, .02, h - .065, y + .01, cols, rows, frame, glass, .085, .042); self.box((b - a - .17, .044, .16), ((a + b) / 2, y + .01, .16), frame); x = b - .045 if k > 0 else a + .045; self.box((.02, .02, .16), (x, y - .022, 1.0), metal); self.tube([(x, y - .02, 1.02), (x, y - .06, 1.02), (x - k * .1, y - .065, 1.02)], .008, metal, 6)
            if case:
                for x in (-.05, w + .05): self.box((.10, .08, h), (x, 0, h / 2), frame)
                self.box((w + .24, .09, .12), (w / 2, 0, h + .06), frame); self.box((w + .32, .15, .03), (w / 2, 0, h + .135), frame, bevel=.006)
            self.box((w, t + .06, .03), (w / 2, t / 2 - .03, .0), frame)
        return f

    def jalousie(self, frame="Trim_Aluminium", glass="Glass_Window", units=None, case=None, sill="Trim_White"):
        """Florida glass louvre window."""
        def f(w, h, t):
            y = min(t * .5, .09); n = units or max(1, round(w / .8)); uw = w / n
            for i in range(n):
                x0, x1 = i * uw, (i + 1) * uw; self.pane(x0, x1, 0, h, y + .02, 1, 1, frame, glass, .035, .06); m = max(3, int((h - .07) / .1)); s = (h - .07) / m
                for j in range(m): z = .035 + j * s; self.add([(x0 + .035, y - .035, z), (x1 - .035, y - .035, z), (x1 - .035, y - .038, z + .012), (x0 + .035, y - .038, z + .012), (x1 - .035, y + .01, z + .05), (x0 + .035, y + .01, z + .05)], [(0, 1, 2, 3), (3, 2, 4, 5)], frame)
            if sill: self.box((w + .16, .16, .06), (w / 2, -.02, -.03), sill, bevel=.01)
        return f

    # ---------------------------------------------------------------- doors
    def door6(self, leaf="Wood_Dark", frame="Trim_White", case=.12, lites=0, transom=0.0, side=0.0, mail=True, knocker=True, metal="Trim_Brass", glass="Glass_Window", kick=False, mat_=True):
        """Panelled front door with casing, transom, side lights, mail slot, knob and mat."""
        def f(w, h, t):
            y = min(t * .55, .12); x0, x1 = side, w - side; H = h - transom; lw = x1 - x0 - .08; X = x0 + .04
            for x in (x0 + .02, x1 - .02): self.box((.04, .09, H), (x, y, H / 2), frame)
            self.box((w, .09, .06), (w / 2, y, H - .03), frame); self.box((w, t + .08, .03), (w / 2, t / 2 - .03, .012), "Trim_Aluminium")
            if transom: self.pane(0, w, H, h, y, max(1, round(w / .35)), 1, frame, glass, .035)
            if side:
                for a, b in ((0, x0), (x1, w)): self.pane(a, b, .55, H, y, 1, 4, frame, glass, .035); self.box((b - a, .05, .55), ((a + b) / 2, y, .275), frame); self.box((b - a - .12, .02, .35), ((a + b) / 2, y - .03, .28), frame, bevel=.008)
            LH = H - .07; st = .11; d = .045; Z = [.02, .22, LH * .40, LH * .40 + .13, LH * .76, LH * .76 + .1, LH - .11, LH] if lites != 9 else [.02, .22, LH * .36, LH * .36 + .15, LH - .11, LH]
            xs = [X, X + st, X + lw / 2 - st * .45, X + lw / 2 + st * .45, X + lw - st, X + lw]
            for a, b in ((xs[0], xs[1]), (xs[4], xs[5])): self.box((b - a, d, LH - .02), ((a + b) / 2, y + .02, LH / 2 + .01), leaf)
            for a, b in zip(Z[::2], Z[1::2]): self.box((lw - 2 * st, d, b - a), (X + lw / 2, y + .02, (a + b) / 2), leaf)
            rows = list(zip(Z[1::2], Z[2::2]))
            for j, (a, b) in enumerate(rows):
                top = j == len(rows) - 1
                if lites and top: self.quad((xs[1], y + .02, a), (xs[4], y + .02, a), (xs[4], y + .02, b), (xs[1], y + .02, b), glass); [self.box((.016, .03, b - a), (xs[1] + (xs[4] - xs[1]) * i / 3, y + .01, (a + b) / 2), leaf) for i in (1, 2)]; lites == 9 and [self.box((xs[4] - xs[1], .03, .016), (X + lw / 2, y + .01, a + (b - a) * i / 3), leaf) for i in (1, 2)]; continue
                self.box((xs[3] - xs[2], d, b - a), (X + lw / 2, y + .02, (a + b) / 2), leaf)
                for p, q in ((xs[1], xs[2]), (xs[3], xs[4])): self.quad((p, y + .03, a), (q, y + .03, a), (q, y + .03, b), (p, y + .03, b), leaf); self.box((q - p - .05, .024, b - a - .05), ((p + q) / 2, y + .022, (a + b) / 2), leaf, bevel=.010)
            kx = X + lw - .065; self.cyl(.032, .012, (kx, y - .008, 1.0), metal, 12, axis="y"); self.cyl(.028, .04, (kx, y - .045, 1.0), metal, 12, axis="y"); self.cyl(.011, .05, (kx, y - .02, 1.0), metal, 8, axis="y"); self.cyl(.024, .02, (kx, y - .01, 1.17), metal, 12, axis="y")
            if mail: self.box((.26, .012, .065), (X + lw / 2, y - .009, LH * .40 + .065), metal, bevel=.004); self.box((.22, .01, .035), (X + lw / 2, y - .018, LH * .40 + .062), metal)
            if knocker and not lites: self.tube([(X + lw / 2 + .035 * math.sin(q), y - .03, 1.52 - .045 * math.cos(q) + .0) for q in np.linspace(.6, 2 * math.pi - .6, 9)], .008, metal, 6); self.box((.03, .03, .04), (X + lw / 2, y - .02, 1.555), metal)
            if kick: self.box((lw - .04, .006, .2), (X + lw / 2, y - .006, .13), metal)
            if case:
                for x in (-case / 2, w + case / 2): self.box((case, .06, h), (x, 0, h / 2), frame, bevel=.006)
                self.box((w + 2 * case + .06, .08, case * 1.2), (w / 2, 0, h + case * .6), frame, bevel=.006); self.box((w + 2 * case + .16, .14, .035), (w / 2, -.01, h + case * 1.2 + .017), frame, bevel=.008)
            if mat_: self.box((.85, .5, .016), (w / 2, -.45, .008), "Fabric_Dark" if mat_ is True else mat_)
        return f

    def plank_door(self, mat="Wood_Dark", metal="Metal_Dark", frame="Wood_Dark", rise=0.0, grille=True, double=False):
        """Rustic plank door with studs, strap hinges and a small grille; rise: arched top."""
        def f(w, h, t):
            y = min(t * .6, .2); n = max(4, round(w / .16)); s = w / n; c = w / 2; rr = (c * c + rise * rise) / (2 * rise) if rise else 0; top = lambda x: h if not rise else (h - rr + math.sqrt(max(0, rr * rr - (x - c)**2)))
            for i in range(n):
                a, b = i * s + .003, (i + 1) * s - .003; self.add([(a, y, 0), (b, y, 0), (b, y, top(b)), ((a + b) / 2, y, top((a + b) / 2)), (a, y, top(a)), (a, y + .03, 0), (b, y + .03, 0), (b, y + .03, top(b)), (a, y + .03, top(a))], [(0, 1, 2, 3, 4), (1, 6, 7, 2), (5, 0, 4, 8)], mat)
            for z in (.35, h * .52, h - max(.35, rise * .75)):
                hw = w - .1 if z < h - rise else 2 * math.sqrt(max(.01, rr * rr - (z - (h - rr))**2)) - .1; self.box((hw, .014, .06), (c, y - .007, z), metal)
                for i in range(int(hw / .16)): self.lathe([(.016, 0), (.010, .008), (0, .012)], (0, 0, 0), metal, 6) if False else self.box((.024, .02, .024), (c - hw / 2 + .08 + i * .16, y - .02, z), metal, bevel=.006)
            if double: self.box((.02, .02, h - .02), (c, y - .01, h / 2), mat)
            x = (c + .07) if double else w - .13; self.tube([(x, y - .015, .92), (x, y - .06, .95), (x, y - .06, 1.17), (x, y - .015, 1.2)], .012, metal, 6); self.box((.06, .012, .16), (x, y - .008, .82), metal)
            if grille:
                gx = c if not double else c / 2; g = .24
                for gx in ([c] if not double else [c * .5, c * 1.5]):
                    self.box((g + .06, .03, g + .10), (gx, y - .012, h * .74), metal, bevel=.006); self.quad((gx - g / 2, y - .03, h * .74 - g * .55), (gx + g / 2, y - .03, h * .74 - g * .55), (gx + g / 2, y - .03, h * .74 + g * .55), (gx - g / 2, y - .03, h * .74 + g * .55), "Glass_Window")
                    for i in range(1, 4): self.box((.012, .02, g * 1.1), (gx - g / 2 + g * i / 4, y - .04, h * .74), metal)
        return f

    def garage(self, mat="Trim_White", rows=4, cols=4, lites=True, frame="Trim_White", case=.12, planks=False):
        def f(w, h, t):
            y = min(t * .7, .16); rh = h / rows; cw_ = w / cols; self.box((w, .02, h), (w / 2, y + .02, h / 2), mat, faces="y")
            for r in range(rows):
                self.box((w - .01, .03, rh - .012), (w / 2, y, rh * (r + .5)), mat, bevel=.004)
                for c in range(cols):
                    x = cw_ * (c + .5); z = rh * (r + .5)
                    if lites and r == rows - 1: self.pane(x - cw_ / 2 + .06, x + cw_ / 2 - .06, z - rh / 2 + .08, z + rh / 2 - .08, y - .018, 2, 1, mat, "Glass_Window", .03, .02)
                    elif planks:
                        for q in range(4): self.box((cw_ / 4 - .02, .012, rh - .04), (x - cw_ / 2 + cw_ * (q + .5) / 4, y - .02, z), mat, bevel=.004)
                    else: self.box((cw_ - .12, .024, rh - .14), (x, y - .016, z), mat, bevel=.011)
            self.box((w, .04, .035), (w / 2, y, .018), "Trim_Black"); self.box((.16, .03, .03), (w / 2, y - .035, .42), "Metal_Dark"); self.box((.05, .03, .09), (w / 2, y - .03, rh * 2 - .1), "Metal_Dark")
            if case:
                for x in (-case / 2, w + case / 2): self.box((case, .06, h), (x, 0, h / 2), frame)
                self.box((w + 2 * case + .06, .08, case * 1.3), (w / 2, 0, h + case * .65), frame, bevel=.008)
        return f

    def flush(self, leaf="Metal_Grey", frame="Trim_White", vent=False, glass=0.0, screen=False, push=False):
        """Plain back or service door; vent: louvres at the bottom; screen: insect screen door in front."""
        def f(w, h, t):
            y = min(t * .6, .1); self.box((.06, .1, h), (.03, y, h / 2), frame); self.box((.06, .1, h), (w - .03, y, h / 2), frame); self.box((w - .12, .1, .06), (w / 2, y, h - .03), frame); self.box((w - .13, .04, h - .08), (w / 2, y + .01, (h - .08) / 2 + .01), leaf, bevel=.004); self.box((w, t + .04, .025), (w / 2, t / 2 - .02, .01), "Trim_Aluminium")
            if vent:
                for i in range(7): self.add([(.18, y - .03, .22 + i * .05), (w - .18, y - .03, .22 + i * .05), (w - .18, y - .008, .26 + i * .05), (.18, y - .008, .26 + i * .05)], [(0, 1, 2, 3)], leaf)
            if glass: self.pane(.2, w - .2, h - .1 - glass, h - .2, y - .018, 1, 1, leaf, "Glass_Window", .035, .03)
            self.cyl(.026, .05, (w - .13, y - .04, 1.0), "Trim_Chrome", 10, axis="y"); self.box((.05, .01, .16), (w - .13, y - .015, 1.03), "Trim_Chrome")
            if screen:
                q = -.0
                for x in (.09, w - .09): self.box((.07, .03, h - .06), (x, q, h / 2), frame)
                for z in (.12, 1.0, h - .1): self.box((w - .2, .03, .09 if z > .2 else .2), (w / 2, q, z), frame)
                for i in range(1, 9): self.box((w - .24, .003, .004), (w / 2, q, .25 + i * .2), frame)
        return f

    # ---------------------------------------------------------------- fittings in a wall frame (u along, out = -y, z)
    def lantern(self, u, z, s=1.0, metal="Metal_Dark", lamp="Lamp_Warm", kind="box", real=0, radius=7, y0=0):
        with self.at((u, y0, z), 0, scale=s):
            self.box((.11, .025, .2), (0, -.012, 0), metal, bevel=.008); self.tube([(0, -.02, .06), (0, -.10, .13), (0, -.17, .12)], .009, metal, 6)
            if kind == "box":
                with self.at((0, -.17, -.02)):
                    self.lathe([(.075, -.13), (.085, -.12), (.085, -.105), (.07, -.10)], (0, 0, 0), metal, 6); self.lathe([(.05, -.10), (.066, .06)], (0, 0, 0), lamp, 6); self.lathe([(.095, .06), (.095, .07), (.02, .14), (.012, .17), (0, .175)], (0, 0, 0), metal, 6); self.lathe([(0, .055), (.095, .06)], (0, 0, 0), metal, 6)
                    for i in range(6): a = math.pi / 3 * i; self.tube([(.075 * math.cos(a), .075 * math.sin(a), -.11), (.088 * math.cos(a), .088 * math.sin(a), .065)], .006, metal, 4)
            elif kind == "barn":
                with self.at((0, -.24, .03)): self.tube([(0, .07, .09), (0, .0, .16), (0, 0, .06)], .012, metal, 6); self.lathe([(.17, -.07), (.16, -.055), (.07, .03), (.035, .06), (0, .065)], (0, 0, 0), metal, 16); self.lathe([(0, .02), (.06, .015), (.155, -.062)], (0, 0, 0), metal, 16); self.lathe([(0, -.075), (.035, -.06), (.045, -.02), (.03, .015)], (0, 0, 0), lamp, 10)
            else: self.lathe([(0, -.09), (.05, -.08), (.085, -.03), (.09, .02), (.07, .07), (.04, .095)], (0, -.17, 0), lamp, 14); self.lathe([(.045, .09), (.045, .12), (0, .13)], (0, -.17, 0), metal, 10)
            if real: self.light("point", (0, -.32, -.02), lumens=real, color="ffc98a", radius=radius)

    def spout(self, u, zt, out=.5, zb=.12, mat="Trim_White", kick=1):
        """Downpipe from a gutter out metres in front of the wall."""
        p = [(-.035, -.025), (.035, -.025), (.035, .025), (-.035, .025)]; d = .045; P = [(u, -out, zt), (u, -out, zt - .10), (u, -d, zt - .10 - out * .55), (u, -d, zb + .08), (u, -d - .22, zb - .04)]
        for a, b in zip(P, P[1:]):
            self.sweep(p, [a, b], mat, up=(1, 0, 0) if abs(b[2] - a[2]) > .01 and abs(a[1] - b[1]) < .001 else (0, 0, 1))
        for z in (zb + .5, (zb + zt) / 2, zt - .5 - out * .55):
            if zb + .2 < z < zt - .2: self.box((.11, .062, .03), (u, -.032, z), mat)
        self.box((.26, .5, .05), (u, -.42, .025), "Concrete_Smooth", bevel=.012)

    def meter(self, u, z=1.35, zt=3.0, mat="Metal_Grey", mast=0.0):
        self.box((.26, .11, .40), (u, -.055, z), mat, bevel=.01); self.cyl(.085, .05, (u, -.13, z + .06), "Trim_Chrome", 16, axis="y"); self.cyl(.075, .06, (u, -.16, z + .06), "Plastic_White" if "Plastic_White" in self.names else mat, 16, axis="y"); self.tube([(u, -.05, z + .2), (u, -.05, zt)], .024, mat, 8); self.tube([(u + .06, -.05, z - .2), (u + .06, -.05, .02)], .018, mat, 8)
        self.box((.34, .10, .5), (u + .42, -.05, z + .02), mat, bevel=.01); self.tube([(u + .13, -.05, z), (u + .26, -.05, z)], .016, mat, 6)
        if mast: self.tube([(u, -.05, zt), (u, -.05, zt + mast)], .028, mat, 8); self.tube([(u, -.05, zt + mast), (u, -.10, zt + mast + .06), (u, -.17, zt + mast - .01)], .034, mat, 8)

    def hose(self, u, z=.75, mat="Metal_Green", tap=True):
        self.box((.10, .10, .22), (u, -.05, z), "Metal_Dark")
        for i in range(5): rr = .19 - .012 * (i % 3); self.tube([(u + rr * math.cos(a) * (1 if i % 2 else .95), -.06 - i * .024, z + rr * 1.1 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]], .012, mat, 6, closed=True)
        if tap: self.tube([(u - .35, 0, .5), (u - .35, -.09, .5), (u - .35, -.10, .44)], .013, "Trim_Brass", 6); self.box((.07, .012, .012), (u - .35, -.06, .545), "Metal_Red" if "Metal_Red" in self.names else "Trim_Brass"); self.tube([(u - .35, -.10, .43), (u - .35, -.13, .2), (u - .1, -.12, .3), (u, -.1, z - .2)], .012, mat, 6)

    def vent(self, u, z, w=.35, h=.25, mat="Trim_White"):
        self.box((w, .03, h), (u, -.015, z), mat); n = max(3, int(h / .045))
        for i in range(n): q = z - h / 2 + .02 + (h - .04) * i / n; self.add([(u - w / 2 + .02, -.05, q), (u + w / 2 - .02, -.05, q), (u + w / 2 - .02, -.03, q + .035), (u - w / 2 + .02, -.03, q + .035)], [(0, 1, 2, 3)], mat)

    def dryer(self, u, z=.45, mat="Trim_White"): self.box((.17, .02, .17), (u, -.01, z), mat); self.box((.15, .10, .13), (u, -.06, z), mat, bevel=.02)

    def number(self, s, u, z, h=.16, mat="Metal_Dark"):
        with self.at((u, -.004, z), -90): self.text(s, h, (0, 0, 0), mat, .018)

    def flowerbox(self, u, out, w, mat, n=None, flowers=("Flower_Magenta",), z=-.3):
        self.box((w, .2, .2), (u, out - .11, z + .1), mat, bevel=.01)
        for s in (-1, 1): self.beam((u + s * w * .38, out, z - .18), (u + s * w * .38, out - .16, z), .03, .04, mat)
        self.leaves([(u + w * (i / 7 - .5) * .92, out - .11, z + .27) for i in range(8)], int(130 * w), .055, .11, ("Leaf_Green", "Leaf_Light"), flowers, .3)

    def lattice(self, u0, u1, z0, z1, mat="Trim_White", step=.14, w=.032, y=-.02, frame=.07):
        """Crossed laths between two heights in a wall frame."""
        H = z1 - z0; n = int((u1 - u0 + H) / step) + 1
        for d in (0, 1):
            yy = y - d * .008
            for i in range(n):
                a, b = u0 - H + i * step, u0 + i * step; za, zb = z0, z1
                if a < u0: za += u0 - a; a = u0
                if b > u1: zb -= b - u1; b = u1
                if zb - za < .02: continue
                P = [(a, za), (b, zb)] if d == 0 else [(u0 + u1 - a, za), (u0 + u1 - b, zb)]; q = w * .7; (x0, a0), (x1, a1) = P; s = 1 if x1 > x0 else -1
                V = [(x0 + q * s, yy, a0), (x0, yy, a0 + q), (x1 - q * s, yy, a1), (x1, yy, a1 - q)]; f = [(0, 3, 2, 1)] if s > 0 else [(1, 2, 3, 0)]; self.add(V, f, mat)
        if frame: self.box((u1 - u0, .03, frame), ((u0 + u1) / 2, y - .012, z0 + frame / 2), mat); self.box((u1 - u0, .03, frame), ((u0 + u1) / 2, y - .012, z1 - frame / 2), mat); [self.box((frame, .03, z1 - z0), (x, y - .012, (z0 + z1) / 2), mat) for x in (u0 + frame / 2, u1 - frame / 2)]

    def knee(self, u, z, out=.6, mat="Trim_White", s=.08):
        """Triangular eave bracket in a wall frame; z = top."""
        self.box((s, out, s), (u, -out / 2, z - s / 2), mat, bevel=.008); self.box((s, s, out * .95), (u, -s / 2, z - out * .475), mat, bevel=.008); self.beam((u, -s * .6, z - out * .86), (u, -out * .86, z - s * .7), s * .8, s * .8, mat)

    def post(self, x, y, z0, z1, mat="Trim_White", kind="square", s=.14, base=None, bh=.0):
        """Porch post: square (with base and cap), turned, round (Tuscan), tapered (craftsman, on a masonry foot of height bh)."""
        if bh: self.box((s * 2.9, s * 2.9, bh), (x, y, z0 + bh / 2), base or mat); self.box((s * 3.3, s * 3.3, .07), (x, y, z0 + bh + .035), "Concrete_Smooth", bevel=.012); z0 += bh + .07
        H = z1 - z0
        with self.at((x, y, z0)):
            if kind == "square": self.box((s, s, H), (0, 0, H / 2), mat, bevel=.008); self.box((s + .05, s + .05, .16), (0, 0, .08), mat, bevel=.008); self.box((s + .05, s + .05, .05), (0, 0, H - .20), mat, bevel=.008); self.box((s + .07, s + .07, .07), (0, 0, H - .035), mat, bevel=.01)
            elif kind == "tapered": self.box((s * 2.1, s * 2.1, H - .08), (0, 0, (H - .08) / 2), mat, bevel=.01, taper=.68); self.box((s * 2, s * 2, .08), (0, 0, H - .04), mat, bevel=.01)
            elif kind == "round": self.box((s * 1.5, s * 1.5, .06), (0, 0, .03), mat, bevel=.008); self.lathe([(s * .72, .06), (s * .74, .09), (s * .6, .12), (s * .52, .15), (s * .5, H * .35), (s * .43, H - .16), (s * .5, H - .15), (s * .5, H - .13), (s * .44, H - .12), (s * .62, H - .06)], (0, 0, 0), mat, 20); self.box((s * 1.4, s * 1.4, .06), (0, 0, H - .03), mat, bevel=.008)
            else:
                b = s / 2; self.box((s, s, .75), (0, 0, .375), mat, bevel=.008); self.box((s, s, .5), (0, 0, H - .25), mat, bevel=.008)
                q = H - 1.25; self.lathe([(b * .95, .75), (b * .6, .79), (b * .98, .84), (b * .7, .90), (b * .78, .75 + q * .35), (b * .68, .75 + q * .8), (b * .98, .75 + q - .08), (b * .6, .75 + q - .04), (b * .95, .75 + q)], (0, 0, 0), mat, 14)

    def balusters(self, pts, z, h=.95, mat="Trim_White", kind="turned", gap=.13, posts=True, ps=.09):
        """Wooden balustrade along 2D points."""
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            with self.on(a, b, z):
                self.rail([(0, 0, h - .05), (L, 0, h - .05)], .085, .05, mat); self.rail([(0, 0, .08), (L, 0, .08)], .06, .05, mat); n = max(1, round(L / gap))
                for i in range(n):
                    x = L * (i + .5) / n; q = h - .18
                    if kind == "turned": self.lathe([(.018, 0), (.018, q * .16), (.011, q * .2), (.024, q * .38), (.012, q * .74), (.018, q * .8), (.018, q)], (x, 0, .13), mat, 7)
                    elif kind == "flat":                                                      # sawn boards with a waist
                        P = [(-.045, 0), (.045, 0), (.045, q * .2), (.022, q * .35), (.045, q * .5), (.022, q * .65), (.045, q * .8), (.045, q), (-.045, q), (-.045, q * .8), (-.022, q * .65), (-.045, q * .5), (-.022, q * .35), (-.045, q * .2)]
                        self.plate([(x + p[0], .13 + p[1]) for p in P], .02, mat)
                    else: self.box((.032, .032, q), (x, 0, .13 + q / 2), mat, faces="XxYy")
        if posts:
            for p in pts: self.box((ps, ps, h + .06), (*p, z + (h + .06) / 2), mat, bevel=.006); self.box((ps + .04, ps + .04, .03), (*p, z + h + .075), mat, bevel=.008)

    def flight(self, x, y, z, yaw, n, rise, run, w, mat="Plank_Grey", side="Trim_White", rails=(1, -1), h=.92, closed=True, foot=0.0):
        """Wooden stair going up along yaw from (x, y, z), front bottom middle."""
        with self.at((x, y, z), yaw):
            for i in range(n):
                a = i * run; t = rise * (i + 1)
                for q in range(2): self.plank((a + run * (q + .5) / 2 - .012, -w / 2 - .03, t), (a + run * (q + .5) / 2 - .012, w / 2 + .03, t), run / 2 - .008, .036, mat)
                if closed: self.box((.018, w, rise - .036), (a + .012, 0, t - rise / 2 - .018), side)
            L = math.hypot(n * run, n * rise)
            for s in (1, -1):
                Y = s * (w / 2 - .02); q = .26; self.add([(0, Y - .02, 0), (run * n, Y - .02, rise * n - .03), (run * n, Y - .02, rise * n - .03 - q), (q * .9, Y - .02, 0), (0, Y - .02, rise - .03), (0, Y + .02, 0), (run * n, Y + .02, rise * n - .03), (run * n, Y + .02, rise * n - .03 - q), (q * .9, Y + .02, 0), (0, Y + .02, rise - .03)], [(0, 3, 2, 1, 4), (5, 9, 6, 7, 8), (3, 8, 7, 2), (0, 4, 9, 5), (4, 1, 6, 9)], side)
            for s in rails:
                Y = s * (w / 2 - .02); A, B = Vector((run * .4, Y, rise)), Vector((run * (n - .4), Y, rise * n)); self.beam(A + Vector((0, 0, h - .03)), B + Vector((0, 0, h - .03)), .075, .05, side); self.beam(A + Vector((0, 0, .12)), B + Vector((0, 0, .12)), .05, .05, side); m = max(1, round((B - A).length / .14))
                for i in range(1, m): p = A + (B - A) * (i / m); self.box((.03, .03, h - .17), (p.x, p.y, p.z + .12 + (h - .17) / 2), side, faces="XxYy")
                for p, e in ((A, .05), (B, .05)): self.box((.09, .09, h + .08 + rise), (p.x, p.y, p.z + (h + .08) / 2 - rise / 2), side, bevel=.006); self.box((.13, .13, .03), (p.x, p.y, p.z + h + .055), side, bevel=.008)

    def breeze(self, w, h, mat="Trim_White", s=.30, t=.10, kind="ring"):
        """Screen of breeze blocks: x 0..w, z 0..h, centred on y = 0; kinds ring, star, wave."""
        nx, nz = max(1, round(w / s)), max(1, round(h / s)); a, b = w / nx, h / nz; e = .016
        for i in range(nx + 1): self.box((e * 2, t, h), (i * a, 0, h / 2), mat, faces="XxYyZ")
        for j in range(nz + 1): self.box((w, t, e * 2), (w / 2, 0, j * b), mat, faces="YyZz")

        def rib(P, th=.013):
            for (x0, z0), (x1, z1) in zip(P, P[1:]):
                d = math.hypot(x1 - x0, z1 - z0); nx_, nz_ = -(z1 - z0) / d * th, (x1 - x0) / d * th; V = [(x0 - nx_, -t / 2, z0 - nz_), (x1 - nx_, -t / 2, z1 - nz_), (x1 + nx_, -t / 2, z1 + nz_), (x0 + nx_, -t / 2, z0 + nz_)]; V += [(p[0], t / 2, p[2]) for p in V]
                self.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (3, 2, 6, 7)], mat, smooth=True)
        for i in range(nx):
            for j in range(nz):
                x, z = i * a, j * b; m = 5
                if kind == "ring": [rib([(x + cx * a + (a * .5) * math.cos(q) * .98, z + cz * b + (b * .5) * math.sin(q) * .98) for q in np.linspace(q0, q0 + math.pi / 2, m)]) for cx, cz, q0 in ((0, 0, 0), (1, 0, math.pi / 2), (1, 1, math.pi), (0, 1, 1.5 * math.pi))]
                elif kind == "star": [rib([(x + a * p[0], z + b * p[1]) for p in q]) for q in (((.0, .0), (.36, .5), (0, 1)), ((1, 0), (.64, .5), (1, 1)), ((0, 0), (.5, .36), (1, 0)), ((0, 1), (.5, .64), (1, 1)))]
                else: rib([(x + a * q, z + b * (.5 + .46 * math.sin(2 * math.pi * q + (i % 2) * math.pi * 0))) for q in np.linspace(0, 1, 9)]); rib([(x + a * q, z + b * (.5 - .46 * math.sin(2 * math.pi * q))) for q in np.linspace(0, 1, 9)])

    # ---------------------------------------------------------------- plants
    def leaves(self, centres, n, size, spread, mats=("Leaf_Green",), flowers=(), share=.25, squash=1.0, long=1.7, gravity=0.0):
        """Loose leaves (folded, seen from both sides) around the given centres."""
        g = self.r; B = {}
        for _ in range(n):
            c = Vector(g.choice(centres)); d = Vector((g.gauss(0, 1), g.gauss(0, 1), g.gauss(0, 1) * squash)); d = d.normalized() if d.length > .01 else Vector((0, 0, 1)); p = c + Vector((d.x, d.y, d.z * squash)) * spread * (g.random()**.45); fl = flowers and g.random() < share; m = g.choice(flowers) if fl else (mats[0] if g.random() < .62 else g.choice(mats)); s = size * g.uniform(.7, 1.25) * (.8 if fl else 1)
            t = (d + Vector((g.uniform(-.7, .7), g.uniform(-.7, .7), g.uniform(-.2, .7) - gravity))).normalized(); w = t.cross(Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-1, 1)))); w = w.normalized() if w.length > .01 else Vector((1, 0, 0)); u = w.cross(t); L = s * (long if not fl else 1.0); W = s * .5 if not fl else s * .6
            vs, fs = B.setdefault(m, ([], [])); k = len(vs); vs += [p, p + t * L * .45 + w * W + u * W * .5, p + t * L, p + t * L * .45 - w * W + u * W * .5]; fs += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        for m, (vs, fs) in B.items(): self.twoside(vs, fs, m)

    def frond(self, base, yaw, L, droop=.9, lift=.9, n=13, mats=("Leaf_Green",), w=.32, r=.012):
        """Pinnate palm leaf made of folded leaflets."""
        g = self.r; d = Vector((math.cos(yaw), math.sin(yaw), 0)); s = Vector((-d.y, d.x, 0)); P = []; z = 0; m = g.choice(mats)
        for i in range(n + 1): t = i / n; P.append(Vector(base) + d * (L * (t - .16 * t * t)) + Vector((0, 0, L * (lift * t - (lift * .55 + droop * .5) * t * t))))
        self.tube([P[0], P[n // 3], P[2 * n // 3], P[n]], r, m, 4); V, F = [], []
        for i in range(1, n * 2):
            t = i / (2 * n); j = min(n - 1, int(t * n)); q = P[j] + (P[j + 1] - P[j]) * (t * n - j); l = w * L * math.sin(math.pi * min(1, t * .86 + .12))**.7 * g.uniform(.85, 1.1); ax = (P[j + 1] - P[j]).normalized()
            for sg in (-1, 1): e = (s * sg * .82 + ax * .55 + Vector((0, 0, -.28 + .3 * (1 - t)))).normalized() * l; h = ax * (.018 * L); k = len(V); V += [q, q + e * .35 + h, q + e + Vector((0, 0, -.12 * l)), q + e * .35 - h]; F += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        self.twoside(V, F, m)

    def pot(self, x, y, r=.22, h=.38, mat="Clay_A", kind="bush", z=0, s=1.0, flowers=("Flower_Magenta",), mats=("Leaf_Green", "Leaf_Light")):
        with self.at((x, y, z)):
            self.lathe([(0, .0), (r * .68, 0), (r * .92, h * .8), (r * 1.06, h * .82), (r * 1.08, h), (r * .93, h), (r * .9, h * .86), (0, h * .86)], (0, 0, 0), mat, 18)
            if kind == "bush": self.leaves([(0, 0, h + .16 * s), (.08 * s, .05 * s, h + .22 * s), (-.08 * s, -.03 * s, h + .2 * s)], int(150 * s), .065 * s, .24 * s, mats, flowers, .22)
            elif kind == "palm": [self.frond((0, 0, h), i * 2.4, self.r.uniform(.8, 1.15) * s, .8, self.r.uniform(.8, 1.5), 9, mats, .3) for i in range(8)]
            elif kind == "snake":
                V, F = [], []
                for i in range(12):
                    a = self.r.uniform(0, 6.3); q = r * .55 * self.r.random()**.5; hh = self.r.uniform(.45, .85) * s; c = Vector((q * math.cos(a), q * math.sin(a), h * .85)); w = Vector((math.cos(a * 3), math.sin(a * 3), 0)) * .03 * s; tp = c + Vector((math.cos(a) * .12 * s, math.sin(a) * .12 * s, hh)); md = c + (tp - c) * .55; k = len(V); V += [c - w, c + w, md + w * 1.2, md - w * 1.2, tp]; F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
                self.twoside(V, F, mats[0])
            elif kind == "agave":
                V, F = [], []
                for i in range(22):
                    a = i * 2.4; e = .25 + .95 * (i / 22); L = (.55 - .18 * i / 22) * s; c = Vector((0, 0, h)); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); w = Vector((-math.sin(a), math.cos(a), 0)) * .045 * s; k = len(V); V += [c - w * .7, c + d * L * .45 - w + Vector((0, 0, .02)), c + d * L, c + d * L * .45 + w + Vector((0, 0, .02)), c + w * .7, c + d * L * .4 - Vector((0, 0, .015))]; F += [(k, k + 1, k + 5), (k + 1, k + 2, k + 5), (k + 2, k + 3, k + 5), (k + 3, k + 4, k + 5), (k + 4, k, k + 5)]
                self.twoside(V, F, mats[0])

    def climber(self, path, n=700, size=.075, spread=.35, flowers=("Flower_Magenta",), share=.45, stem="Wood_Dark", mats=("Leaf_Green", "Leaf_Light")):
        """Bougainvillea along 3D points."""
        P = [Vector(p) for p in path]; self.tube(P, .022, stem, 6); C = [a + (b - a) * (i / 6) for a, b in zip(P, P[1:]) for i in range(7)]; self.leaves(C[4:], n, size, spread, mats, flowers, share, gravity=.4)

    def hedge(self, x0, x1, y0, y1, z0, z1, n, mats=("Leaf_Green", "Leaf_Light"), size=.07, flowers=(), share=.1):
        """Clipped hedge: dark body with a skin of leaves."""
        self.box((x1 - x0 - .12, y1 - y0 - .12, z1 - z0 - .06), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .03), mats[0], bevel=.05); g = self.r; C = []
        for _ in range(220):
            x, y, z = g.uniform(x0 + .06, x1 - .06), g.uniform(y0 + .06, y1 - .06), g.uniform(z0 + .1, z1 - .04); f = g.random(); A = [(y1 - y0) * (z1 - z0)] * 2 + [(x1 - x0) * (z1 - z0)] * 2 + [(x1 - x0) * (y1 - y0) * 1.4]; f *= sum(A); q = 0
            for q, a in enumerate(A):
                if f < a: break
                f -= a
            C.append([(x0 + .05, y, z), (x1 - .05, y, z), (x, y0 + .05, z), (x, y1 - .05, z), (x, y, z1 - .05)][q])
        self.leaves(C, n, size, .12, mats, flowers, share)

    def shrub(self, x, y, r=.5, h=.8, z=0, n=None, size=.085, mats=("Leaf_Green", "Leaf_Light"), flowers=(), share=.15):
        """Round garden shrub: a dark core under a coat of leaves."""
        g = self.r; self.lathe([(r * .30, 0), (r * .52, h * .3), (r * .5, h * .6), (r * .3, h * .76), (0, h * .8)], (x, y, z), mats[0], 9); C = []
        for _ in range(90): a, e = g.uniform(0, 6.283), g.uniform(-.9, 1.5); q = .80 * g.uniform(.86, 1.08); C.append((x + r * q * math.cos(a) * math.cos(e), y + r * q * math.sin(a) * math.cos(e), z + h * (.45 + (.46 if e > 0 else .42) * math.sin(e))))
        self.leaves(C, n or int(1900 * r * (h + r)), size, .17, mats, flowers, share)

    def cypress(self, x, y, r=.45, h=3.6, z=0, n=1700, mats=("Leaf_Green", "Leaf_Light")):
        """Slim column tree."""
        g = self.r; f = lambda t: r * (math.sin(math.pi * min(1, t * .8 + .2))**.8) * (1 - t * .25); self.lathe([(.05, 0), (.05, .15)] + [(f(t) * .72, .15 + (h - .15) * t) for t in np.linspace(.02, .96, 9)] + [(0, h)], (x, y, z), mats[0], 9); C = []
        for _ in range(170): t = g.random()**.9; a = g.uniform(0, 6.283); C.append((x + f(t) * .85 * math.cos(a), y + f(t) * .85 * math.sin(a), z + .15 + (h - .1) * t))
        self.leaves(C, n, .09, .12, mats, long=2.4, gravity=-.9)

    def pavers(self, x0, x1, y0, y1, z, s=.4, mats=CLAY, gap=.012, t=.035, base=None, skip=None):
        """Floor of single slabs with open joints; z = top."""
        nx, ny = max(1, round((x1 - x0) / s)), max(1, round((y1 - y0) / s)); a, b = (x1 - x0) / nx, (y1 - y0) / ny; g = self.r
        if base: self.quad((x0, y0, z - .008), (x1, y0, z - .008), (x1, y1, z - .008), (x0, y1, z - .008), base)
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + (i + .5) * a, y0 + (j + .5) * b
                if skip and skip(cx, cy): continue
                self.box((a - gap, b - gap, t), (cx, cy, z - t / 2 + g.uniform(-.002, .002)), g.choice(mats), faces="ZXxYy")

    def stone_rail(self, pts, z, h=.95, mat="Concrete_White", gap=.23, piers=True, balls=False, pw=.32):
        """Heavy balustrade with turned stone balusters along 2D points."""
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            with self.on(a, b, z):
                self.box((L, .26, .12), (L / 2, 0, .06), mat, bevel=.012); self.box((L, .28, .10), (L / 2, 0, h - .05), mat, bevel=.02); m = max(1, round(L / 2.6)); n = max(1, round(L / gap)); q = h - .22
                for i in range(n): self.lathe([(.075, 0), (.075, .05), (.04, .08), (.05, q * .2), (.082, q * .36), (.06, q * .58), (.038, q * .78), (.05, q * .84), (.075, q - .05), (.075, q)], (L * (i + .5) / n, 0, .12), mat, 9)
        if piers:
            for p in pts:
                self.box((pw, pw, h + .06), (*p, z + (h + .06) / 2), mat, bevel=.01); self.box((pw + .08, pw + .08, .07), (*p, z + h + .095), mat, bevel=.015)
                if balls: self.lathe([(.05, 0), (.06, .04), (.13, .10), (.16, .19), (.13, .28), (.06, .33), (0, .35)], (*p, z + h + .13), mat, 14)

    # ---------------------------------------------------------------- things around the house
    def bin(self, x, y, yaw=0, mat="Metal_Green", z=0):
        """Wheelie bin, front along yaw."""
        with self.at((x, y, z), yaw):
            self.box((.52, .5, .86), (0, 0, .52), mat, bevel=.03, taper=1.16); self.box((.66, .62, .05), (.02, 0, .99), mat, bevel=.02); self.box((.10, .50, .05), (-.33, 0, .96), mat, bevel=.015)
            for s in (-1, 1): self.cyl(.1, .06, (-.22, s * .24, .1), "Trim_Black", 14, axis="y")
            for i in (-1, 0, 1): self.box((.015, .03, .5), (.275, i * .13, .55), mat)

    def tank(self, x, y, r=.18, h=.95, mat="Metal_White", z=0): self.lathe([(r * .8, 0), (r * .8, .06), (r, .1), (r, h * .78), (r * .8, h * .92), (r * .3, h), (r * .3, h * 1.08), (0, h * 1.09)], (x, y, z), mat, 18)

    def pipevent(self, x, y, z, h=.45, r=.05, mat="Metal_Grey", cap=False):
        self.cyl(r, h, (x, y, z), mat, 12); self.lathe([(r * 3, 0), (r * 1.4, .10), (r * 1.1, .14)], (x, y, z - .02), mat, 14)
        if cap: self.lathe([(0, h - .02), (r * 2, h - .02), (r * 2.1, h), (0, h + .10)], (x, y, z), mat, 14)

    def turbine(self, x, y, z, s=1.0, mat="Metal_Grey"):
        with self.at((x, y, z), scale=s):
            self.cyl(.15, .22, (0, 0, -.05), mat, 16); self.lathe([(.16, .16), (.17, .19), (.12, .20)], (0, 0, 0), mat, 16)
            for i in range(16):
                a, b = i * math.pi / 8, i * math.pi / 8 + .5; V = [(.16 * math.cos(a), .16 * math.sin(a), .2), (.245 * math.cos(a), .245 * math.sin(a), .33), (.12 * math.cos(a), .12 * math.sin(a), .47), (.16 * math.cos(b), .16 * math.sin(b), .2), (.225 * math.cos(b), .225 * math.sin(b), .33), (.12 * math.cos(b), .12 * math.sin(b), .47)]; self.twoside(V, [(0, 3, 4, 1), (1, 4, 5, 2)], mat)
            self.lathe([(.13, .465), (.12, .49), (0, .51)], (0, 0, 0), mat, 16)

    def dish(self, x, y, z, yaw=0, r=.32, mat="Metal_Grey"):
        with self.at((x, y, z), yaw):
            self.tube([(-.16, 0, -.25), (-.16, 0, .1), (-.03, 0, .22)], .02, mat, 8)
            with self.at((0, 0, .25), 0, 52): self.lathe([(0, .0), (r * .5, .025), (r, .10), (r, .108), (r * .5, .035), (0, .012)], (0, 0, 0), mat, 24)
            a = Vector((.03, 0, .1)); self.tube([a, (.36, 0, .22), (.38, 0, .42)], .011, mat, 6); self.box((.06, .05, .09), (.38, 0, .45), mat, bevel=.012)

    def yagi(self, x, y, z, h=1.6, yaw=20, mat="Trim_Aluminium"):
        with self.at((x, y, z), yaw):
            self.tube([(0, 0, 0), (0, 0, h)], .018, mat, 6); self.tube([(-.7, 0, h - .1), (.75, 0, h - .1)], .010, mat, 6)
            for i in range(8): l = .52 - i * .045; self.tube([(-.65 + i * .19, -l, h - .1), (-.65 + i * .19, l, h - .1)], .006, mat, 4)

    def chair(self, x, y, yaw, mat="Wood_White", z=0, s=1.0):
        """Adirondack chair; seat height .36."""
        with self.at((x, y, z), yaw, scale=s):
            for sd in (-1, 1):
                self.beam((.42, sd * .27, .02), (.42, sd * .27, .56), .04, .09, mat, up=(1, 0, 0)); self.beam((.44, sd * .25, .36), (-.42, sd * .25, .03), .03, .11, mat); self.box((.72, .13, .025), (.10, sd * .30, .575), mat, bevel=.008); self.beam((-.2, sd * .29, .56), (-.24, sd * .27, .12), .035, .07, mat, up=(1, 0, 0))
            for i in range(6): t = i / 5; self.box((.085, .52, .02), (.42 - t * .46, 0, .375 - t * .16), mat, bevel=.005)
            for i in range(5): o = (i - 2) * .105; H = .82 - abs(i - 2) * .06; self.sweep([(-.046, -.01), (.046, -.01), (.046, .01), (-.046, .01)], [(-.04, o, .2), (-.04 - .42 * H * .55, o * 1.15, .2 + H * .9)], mat, up=(1, 0, 0) if False else (.9, 0, .45))
            self.box((.03, .56, .07), (-.24, 0, .60), mat)

    def bench(self, x, y, yaw, L=1.5, mat="Wood_Teak", leg="Metal_Dark", back=True, z=0):
        with self.at((x, y, z), yaw):
            for s in (-1, 1):
                q = s * (L / 2 - .15); self.tube([(.20, q, 0), (.20, q, .42), (-.18, q, .42), (-.24, q, .0)], .018, leg, 6)
                if back: self.tube([(-.18, q, .42), (-.30, q, .88)], .018, leg, 6)
            for i in range(4): self.box((.085, L, .025), (.17 - i * .105, 0, .45), mat, bevel=.005)
            if back: [self.beam((-.215 - i * .032, -L / 2, .56 + i * .12), (-.215 - i * .032, L / 2, .56 + i * .12), .025, .09, mat) for i in range(3)]

    def crate(self, x, y, yaw=0, s=(.5, .36, .28), mat="Wood_Teak", z=0):
        with self.at((x, y, z), yaw):
            a, b, c = s
            for i in range(3):
                h = c * (i + .5) / 3
                for q in (-1, 1): self.box((a, .016, c / 3 - .02), (0, q * b / 2, h), mat); self.box((.016, b, c / 3 - .02), (q * a / 2, 0, h), mat)
            for p in (-1, 1):
                for q in (-1, 1): self.box((.03, .03, c), (p * (a / 2 - .02), q * (b / 2 - .02), c / 2), mat)
            self.box((a - .02, b - .02, .015), (0, 0, .02), mat)

    def ring(self, x, y, z, yaw=0, R_=.33, mats=("Trim_Red", "Trim_White")):
        """Life ring, flat against a wall behind it (looks along yaw)."""
        with self.at((x, y, z), yaw):
            for q in range(8):
                A = np.linspace(q * math.pi / 4, (q + 1) * math.pi / 4, 5); n = 10; V = [((.06 * math.cos(2 * math.pi * j / n)) * .9, (R_ - .06 + .06 * math.sin(2 * math.pi * j / n)) * math.cos(a), (R_ - .06 + .06 * math.sin(2 * math.pi * j / n)) * math.sin(a)) for a in A for j in range(n)]
                self.add(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(4) for j in range(n)], mats[q % 2], smooth=True)

    def rope(self, pts, r=.016, mat="Rope", sag=.12, n=8):
        for a, b in zip(pts, pts[1:]): self.cable(a, b, sag, r, mat, n)

    def bulbs(self, pts, sag=.25, step=.45, lamp="Lamp_Warm", wire="Trim_Black", r=.03):
        """String of warm bulbs hanging between points."""
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b); L = (b - a).length; self.cable(a, b, sag, .006, wire, 10)
            for i in range(1, int(L / step)): t = i * step / L; p = a + (b - a) * t - Vector((0, 0, sag * 4 * t * (1 - t) + .05)); self.lathe([(0, -r), (r * .75, -r * .6), (r, 0), (r * .7, r * .8), (r * .4, r * 1.4)], p, lamp, 8); self.cyl(r * .45, .03, p + Vector((0, 0, r * 1.2)), wire, 6)

    # ---------------------------------------------------------------- simple versions of objects that belong to a building, built right into it
    def prop(self, mesh, loc, yaw=0, scale=1.0):
        f = dict(ac_unit=self._acunit, bbq=self._kettle, oil_drum=self._drum, crab_traps=self._traps, tyre_stack=self._tyres, tool_chest=self._chest, kayak=self._kayak, cooler=self._cooler, trash_beach=self._barrel, boat_engine=self._engine).get(mesh)
        if not f: super().prop("pool_chair" if mesh == "sunlounger" else mesh, loc, yaw, scale); return
        with self.at(loc, yaw, scale=scale): f()

    def _acunit(self, b="Metal_Grey", d="Metal_Dark"):
        self.box((.80, .80, .06), (0, 0, .03), d); self.box((.78, .78, .60), (0, 0, .36), d); self.box((.84, .84, .07), (0, 0, .70), b, bevel=.015); self.box((.84, .84, .07), (0, 0, .09), b, bevel=.01)
        for x in (-1, 1):
            for y in (-1, 1): self.box((.07, .07, .60), (x * .385, y * .385, .40), b, bevel=.01)
        for q in range(4):
            with self.at((0, 0, 0), q * 90):
                for i in range(11): z = .15 + i * .046; self.add([(.40, -.35, z), (.40, .35, z), (.385, .35, z + .035), (.385, -.35, z + .035), (.40, -.35, z - .006), (.40, .35, z - .006)], [(0, 1, 2, 3), (4, 5, 1, 0)], b)
        self.lathe([(0, .738), (.33, .738)][::-1], (0, 0, 0), d, 24); self.lathe([(.33, .735), (.36, .76), (.37, .74)][::-1], (0, 0, 0), b, 24); [self.tube([(r * math.cos(a), r * math.sin(a), .755) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], .004, b, 4, closed=True) for r in (.08, .14, .20, .26, .31)]; [self.tube([(0, 0, .76), (.33 * math.cos(a), .33 * math.sin(a), .755)], .005, b, 4) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]; self.cyl(.06, .02, (0, 0, .755), b, 14)

    def _kettle(self, d="Metal_Dark", m="Metal_Grey"):
        self.lathe([(0, .52), (.12, .53), (.22, .60), (.275, .72), (.285, .80)], (0, 0, 0), d, 22); self.lathe([(.29, .80), (.285, .84), (.24, .95), (.13, 1.03), (0, 1.055)], (0, 0, 0), d, 22); self.tube([(-.07, 0, 1.03), (-.06, 0, 1.10), (.06, 0, 1.10), (.07, 0, 1.03)], .012, m, 6); [self.tube([(.16 * math.cos(a), .16 * math.sin(a), .57), (.30 * math.cos(a), .30 * math.sin(a), .03)], .013, m, 6) for a in (.5, 2.6, 4.7)]; self.lathe([(0, .26), (.2, .27), (.21, .29), (0, .29)], (0, 0, 0), m, 16); [self.cyl(.075, .035, (.30 * math.cos(a), .30 * math.sin(a), .075), d, 12, axis="y") for a in (.5, 2.6)]; self.tube([(.05, .28, .74), (.05, .36, .76), (-.05, .36, .76), (-.05, .28, .74)], .012, m, 6)

    def _drum(self, mat="Metal_Grey"):
        self.lathe([(.27, 0), (.29, .02), (.285, .04), (.285, .28), (.30, .30), (.285, .32), (.285, .58), (.30, .60), (.285, .62), (.285, .85), (.29, .88), (.27, .88), (.27, .86), (0, .86)], (0, 0, 0), mat, 26); self.cyl(.035, .02, (.16, 0, .86), "Metal_Dark", 12)

    def _barrel(self, mat="Metal_Teal"):
        self._drum(mat if mat in self.names else "Metal_Dark"); self.lathe([(.31, .86), (.31, .92), (.24, 1.02), (0, 1.06)], (0, 0, 0), "Paint_Butter" if "Paint_Butter" in self.names else "Metal_Grey", 26); self.box((.05, .3, .16), (.27, 0, .95), "Metal_Dark", bevel=.01)

    def _traps(self, wood="Pile_Wood", net="Metal_Dark"):
        for i, (dx, a) in enumerate(((0, 0), (.04, 7), (-.03, -5))):
            with self.at((dx, 0, i * .40), a):
                for x in (-.36, .36):
                    for y in (-.26, .26): self.box((.035, .035, .38), (x, y, .19), wood)
                for z in (.02, .36): [self.box((.75, .035, .03), (0, y, z), wood) for y in (-.26, .26)]; [self.box((.035, .5, .03), (x, 0, z), wood) for x in (-.36, .36)]
                for k in range(1, 8): x = -.36 + k * .09; [self.tube([(x, y, .02), (x, y, .36)], .004, net, 3) for y in (-.265, .265)]; self.tube([(x, -.26, .375), (x, .26, .375)], .004, net, 3)
                for z in (.10, .19, .28): [self.tube([(-.36, y, z), (.36, y, z)], .004, net, 3) for y in (-.265, .265)]; [self.tube([(x, -.26, z), (x, .26, z)], .004, net, 3) for x in (-.365, .365)]
        self.lathe([(0, 0), (.09, .03), (.11, .12), (.09, .21), (.02, .25), (0, .25)], (.12, .02, 1.17), "Paint_Red" if "Paint_Red" in self.names else net, 14)

    def _tyres(self, n=4):
        for i in range(n): z = i * .20; r = .31 + .012 * (i % 2); self.lathe([(.18, z + .03), (.20, z + .01), (r - .03, z), (r, z + .04), (r + .008, z + .10), (r, z + .16), (r - .03, z + .195), (.20, z + .19), (.18, z + .17), (.18, z + .03)], (self.r.uniform(-.03, .03), self.r.uniform(-.03, .03), 0), "Metal_Dark", 26)

    def _chest(self, mat="Paint_Red"):
        self.box((.46, .78, .86), (0, 0, .55), mat, bevel=.02); self.box((.40, .74, .30), (-.01, 0, 1.14), mat, bevel=.02); [self.box((.02, .70, .10), (.232, 0, .22 + i * .118), mat, bevel=.006) or self.box((.02, .60, .016), (.25, 0, .25 + i * .118), "Metal_Grey") for i in range(6)]; [self.box((.02, .32, .07), (.192, s * .17, 1.06 + i * .085), mat, bevel=.005) or self.box((.02, .24, .014), (.206, s * .17, 1.08 + i * .085), "Metal_Grey") for i in range(2) for s in (-1, 1)]; [self.cyl(.05, .04, (a * .17, b * .32, .06), "Metal_Dark", 12, axis="y") for a in (-1, 1) for b in (-1, 1)]; self.tube([(0, .40, .85), (0, .46, .85), (.0, .46, .70), (0, .40, .70)], .012, "Metal_Grey", 6)

    def _kayak(self, mat="Metal_Yellow", d="Metal_Dark"):
        R_ = []; n = 14
        for i in range(17):
            t = -1 + i / 8; w, z0, z1 = .33 * max(.03, 1 - abs(t)**2.2), .46 + .20 * abs(t)**3, .76 + .07 * abs(t)**2; R_.append([(t * 1.65, w * math.cos(a), (z0 + z1) / 2 + (z1 - z0) / 2 * math.sin(a) * (1 - .55 * abs(t)**4)) for a in [2 * math.pi * k / n for k in range(n)]])
        V = [p for r in R_ for p in r]; self.add(V, [(i * n + j, i * n + n + j, i * n + n + (j + 1) % n, i * n + (j + 1) % n)[::-1] for i in range(16) for j in range(n)], mat, smooth=True); self.lathe([(.27, .74), (.29, .79), (.25, .80), (.23, .74), (0, .70)], (-.1, 0, 0), d, 20)
        for x in (-.8, .8): self.box((.08, .8, .06), (x, 0, .45), "Pile_Wood"); [self.beam((x, s * .34, .44), (x, s * .42, .0), .06, .06, "Pile_Wood") for s in (-1, 1)]

    def _cooler(self): self.box((.60, .36, .30), (0, 0, .15), "Metal_Teal", bevel=.03); self.box((.63, .39, .08), (0, 0, .34), "Trim_White", bevel=.03); self.tube([(-.31, 0, .28), (-.33, 0, .42), (.33, 0, .42), (.31, 0, .28)], .012, "Trim_White", 6)

    def _engine(self):
        from boats import outboard
        for s in (-1, 1): self.beam((-.30, s * .28, 0), (.05, s * .10, 1.02), .05, .05, "Pile_Wood"); self.beam((.42, s * .28, 0), (.05, s * .10, 1.02), .05, .05, "Pile_Wood")
        self.box((.10, .34, .30), (.05, 0, 1.0), "Pile_Wood"); outboard(self, -.02, 1.12, 0, .85, "Metal_Dark", "Metal_Grey")

    # ---------------------------------------------------------------- checks and pictures
    def finish(self, views=None, person=(0, 0), max_tris=160000, **k):
        rep = super().finish(preview=False, max_tris=max_tris)
        if self.collision: rep["collision"] = self.collision; json.dump(rep, open(f"{ROOT}/SourceArt/Models/{self.folder}/{self.id}.json", "w", encoding="utf-8"), indent=1)
        if not int(os.environ.get("NOPREVIEW", "0")): P = np.array([v[:] for v in self.v]); self.shots(P.min(0), P.max(0), views, person)
        return rep

    def shots(self, lo, hi, views=None, person=None, size=(1000, 720)):
        S = bpy.context.scene; c = (lo + hi) / 2; X, Y, H = float(hi[0]), float(hi[1] - lo[1]) / 2, float(hi[2]); R_ = float(max(hi - lo)); w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
        g = nt.nodes.new("ShaderNodeValToRGB"); tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[2], g.inputs[0]); nt.links.new(g.outputs[0], bg.inputs[0]); e = g.color_ramp.elements; e[0].color = (.95, .62, .42, 1); e[0].position = .0; e[1].color = (.16, .30, .62, 1); e[1].position = .7; q = e.new(.18); q.color = (.62, .62, .72, 1); bg.inputs[1].default_value = .75
        su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.energy = 5.0; su.data.angle = .012; su.data.color = (1, .82, .62); su.rotation_euler = Vector((-.62, .50, -.52)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(su)
        m = bpy.data.meshes.new("g"); m.from_pydata([(-200, -200, -.004), (200, -200, -.004), (200, 200, -.004), (-200, 200, -.004)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", m); gm = bpy.data.materials.new("g"); gm.use_nodes = True; b = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs[0].default_value = (*getattr(self, "ground", (.20, .21, .13)), 1); b.inputs["Roughness"].default_value = .95; m.materials.append(gm)
        if getattr(self, "ground", 1): S.collection.objects.link(go)
        for mt in bpy.data.materials:
            if mt.name != "g": mt.use_backface_culling = True
        if person:
            k = Kit.__new__(Kit)
            for px, py, *pz in (person if hasattr(person[0], "__len__") else [person]):
                for r, h, z in ((.16, .85, 0), (.21, .62, .85), (.11, .26, 1.54)): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(px, py, (pz[0] if pz else 0) + z + h / 2)); bpy.context.object.data.materials.append(gm)
        PS = dict(ac_unit=(.9, .9, .8), planter_big=(1, 1, 1.4), planter_agave=(.8, .8, .8), bbq=(.6, .6, 1), garden_set=(1, .6, 1), mailbox=(.5, .5, 1.3), surfboards=(1, 2, 2.2), kayak=(3.2, .8, .6), sunlounger=(1.9, .7, .5), beach_umbrella=(2.2, 2.2, 2.3), cafe_table=(1.7, .8, .9), trash_bin=(.6, .6, 1.1), trash_beach=(.6, .6, 1), crab_traps=(.9, .9, 1.2), boat_engine=(.6, .5, 1.3), tool_chest=(.5, .8, 1.3), pool_chair=(1.9, .7, .6), cooler=(.6, .4, .4), roof_vent=(1, 1, 1), flamingo=(.6, .5, 1.4), fridge_shop=(.7, .8, 2), bench_deco=(.6, 1.6, .9), vending_soda=(.8, .9, 1.9), icecream_cart=(1, 1.6, 1.9), patio_heater=(2.6, 2.6, 2.5), tyre_stack=(.65, .65, .9), dumpster=(1.2, 1.9, 1.4), crate=(1, 1, 1), newspaper_box=(.5, .5, 1.2))
        pm = bpy.data.materials.new("px"); pm.use_nodes = True; next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.35, .5, .75, 1)
        for p in self.props:
            s = [q * p["scale"] for q in PS.get(p["mesh"], (.6, .6, .6))]; bpy.ops.mesh.primitive_cube_add(size=1, location=(p["p"][0], p["p"][1], p["p"][2] + s[2] / 2), rotation=(0, 0, math.radians(p["yaw"]))); bpy.context.object.scale = s; bpy.context.object.data.materials.append(pm)
        for l in self.lights:
            if int(os.environ.get("NIGHT", "0")): d = bpy.data.lights.new("l", "POINT"); d.energy = l["lumens"] / 12; o = bpy.data.objects.new("l", d); o.location = l["p"]; d.color = (1, .75, .5); d.shadow_soft_size = .1; S.collection.objects.link(o)
        if int(os.environ.get("NIGHT", "0")): su.data.energy = .15; bg.inputs[1].default_value = .06
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 2000; cam.data.clip_start = .05; S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = size; S.eevee.taa_render_samples = 20
        try: S.eevee.use_raytracing = True
        except Exception: pass
        try: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .35
        except Exception as ex: print("view", ex)
        hx = (float(hi[0]) - float(lo[0])) / 2; V = views or [("front", (X + R_ * .62, -Y * .85, 2.4), (0, -.3, H * .42), 27), ("left", (X + R_ * .42, Y + R_ * .30, H * 1.0), (0, 0, H * .30), 27), ("close", (X + 3.4, -1.5, 1.65), (X - 3, .6, 1.7), 22), ("back", (float(lo[0]) - R_ * .5, -Y - R_ * .2, H * 1.2), (0, 0, H * .3), 27)]
        if os.environ.get("CAM"): V = [(q.split(":")[0], tuple(map(float, q.split(":")[1].split(","))), tuple(map(float, q.split(":")[2].split(","))), float(q.split(":")[3])) for q in os.environ["CAM"].split(";")]   # name:x,y,z:x,y,z:lens;...
        if os.environ.get("FACES"): self.faces(V, S, cam, lo, hi, float(os.environ["FACES"])); return
        os.makedirs(ROOT + "/SourceArt/Models/_preview", exist_ok=True); only = os.environ.get("VIEWS"); T = []
        for n, p, t, lens in V:
            if only and n not in only.split(","): continue
            cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{self.id}_{n}.png"; bpy.ops.render.render(write_still=True); T.append(n)
        sheet(self.id, T)


def _faces(self, V, S, cam, lo, hi, share):
    """FACES=0.001: paints every face seen from behind red and reports the pictures in which more than this share of the pixels is red."""
    m = bpy.data.materials.new("chk"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry"); a, b = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeEmission"); a.inputs[0].default_value = (.2, .5, .9, 1); b.inputs[0].default_value = (1, 0, 0, 1); x = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g.outputs["Backfacing"], x.inputs[0]); nt.links.new(a.outputs[0], x.inputs[1]); nt.links.new(b.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])
    for ob in list(S.collection.objects):
        if ob.type != "MESH": continue
        if ob.name.startswith("g"): bpy.data.objects.remove(ob); continue
        for i in range(len(ob.data.materials)): ob.data.materials[i] = m
    S.view_settings.view_transform = "Raw"; S.view_settings.look = "None"; S.view_settings.exposure = 0; S.render.resolution_x, S.render.resolution_y = 900, 650; S.eevee.taa_render_samples = 1; c = (lo + hi) / 2; r = float(max(hi - lo)); W = list(V)
    for i in range(8): q = i * math.pi / 4 + .3; W += [(f"a{i}", (c[0] + r * .85 * math.cos(q), c[1] + r * .85 * math.sin(q), 1.7 if lo[2] > -1 else 2.4), (c[0], c[1], min(3.0, float(hi[2]) * .5)), 26), (f"b{i}", (c[0] + r * .8 * math.cos(q + .4), c[1] + r * .8 * math.sin(q + .4), float(hi[2]) + r * .35), (c[0], c[1], 0), 30)]
    os.makedirs(ROOT + "/SourceArt/Models/_preview/_faces", exist_ok=True)
    for n, p, t, lens in W:
        cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); f = f"{ROOT}/SourceArt/Models/_preview/_faces/{self.id}_{n}.png"; S.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); q = np.empty(900 * 650 * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(-1, 4); red = float(((q[:, 0] > .8) & (q[:, 1] < .2)).mean()); bpy.data.images.remove(im)
        if red > share: print(f"KIT FACES {self.id} {n}: {red * 100:.2f} % red", flush=True)
        else: os.remove(f)


Home.faces = _faces


def sheet(id, names):
    """All previews of a model in one picture: <id>_sheet.png."""
    ims = []
    for n in names: im = bpy.data.images.load(f"{ROOT}/SourceArt/Models/_preview/{id}_{n}.png", check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4))
    if not ims: return
    h, w = ims[0].shape[:2]; c = 2 if len(ims) > 1 else 1; r = (len(ims) + c - 1) // c; A = np.zeros((r * h, c * w, 4), np.float32); A[..., 3] = 1
    for i, a in enumerate(ims): y, x = r - 1 - i // c, i % c; A[y * h:(y + 1) * h, x * w:(x + 1) * w] = a
    o = bpy.data.images.new("sheet", c * w, r * h); o.pixels.foreach_set(A.ravel()); o.filepath_raw = f"{ROOT}/SourceArt/Models/_preview/{id}_sheet.png"; o.file_format = "PNG"; o.save()

