"""Shared Blender kit of the art teams (Blender 5.3, background). Geometry is collected as plain lists, so big buildings build in seconds.

Local axes of every model: X forward (front looks to +X), Y left, Z up, metres, origin on the ground in the middle of the footprint.

    import sys; sys.path.insert(0, r"Tools/art")
    from kit import Kit
    k = Kit("deco_marlin", team="deco")
    k.box((10, 8, 3), (0, 0, 1.5), "Stucco_Aqua", bevel=.03)
    k.wall((11, -10), (11, 10), 0, 4, .3, "Stucco_White", openings=[(2, 3.4, 0, 2.4, "door"), (5, 8, .8, 2.6, "win")])
    k.point("door", 11.2, 0, 0, yaw=0); k.light("spot", (11.5, 0, 3), lumens=800, color="ffd9a0", radius=9)
    k.finish()        # joins, checks, exports GLB + JSON, renders previews to SourceArt/Models/_preview/<id>_*.png
Run: python Tools/heavy.py --lane blender --name <team> --timeout 300 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python <script.py> -- [args]

Materials are names from Tools/art/materials.json and Tools/art/materials/<team>.json (add your own rows there). UVs are in METRES by box projection
(1 unit = 1 m), the material decides the tile size; signs, posters and screens use a 0..1 UV ("unit")."""
import bpy, bmesh, glob, json, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector, Euler, geometry

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
CLEAR = ("glass_clear", "water")            # kinds that go to the separate <id>__glass mesh, because Nanite cannot draw them


def materials():
    M = {}
    for p in [ROOT + "/Tools/art/materials.json"] + sorted(glob.glob(ROOT + "/Tools/art/materials/*.json")):
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if k[0] != "_": M[k] = v
    return M


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4 for x in c)


class Kit:
    def __init__(self, id, team="", folder="buildings", footprint=True):
        self.id, self.team, self.folder, self.t0 = id, team, folder, time.time(); self.M = materials(); self.v, self.f, self.m, self.uv, self.sm = [], [], [], [], []
        self.names = []; self.points, self.lights, self.props = {}, [], []; self.stack = [Matrix.Identity(4)]
        self.dims = json.load(open(ROOT + "/Tools/city/buildings.json", encoding="utf-8")).get(id) if footprint else None
        bpy.ops.wm.read_factory_settings(use_empty=True)

    # ---- transforms: with k.at((x, y, z), yaw): ... everything inside is placed relative to that
    class _At:
        def __init__(s, k, M): s.k, s.M = k, M
        def __enter__(s): s.k.stack.append(s.k.stack[-1] @ s.M); return s.k
        def __exit__(s, *a): s.k.stack.pop()

    def at(self, loc=(0, 0, 0), yaw=0, pitch=0, roll=0, scale=1.0):
        return Kit._At(self, Matrix.Translation(loc) @ Euler((math.radians(roll), math.radians(pitch), math.radians(yaw))).to_matrix().to_4x4() @ (Matrix.Diagonal((*((scale,) * 3 if not hasattr(scale, "__len__") else scale), 1))))

    # ---- raw geometry
    def add(self, verts, faces, mat, uv=None, smooth=False):
        """uv: None = metres by box projection; "unit" = 0..1 over each quad (corner order: left-bottom, right-bottom, right-top, left-top); or one (u, v) list per face."""
        if mat not in self.M: raise KeyError(f"material not in the lists: {mat}")
        if mat not in self.names: self.names.append(mat)
        T = self.stack[-1]; V = [T @ Vector(p) for p in verts]; flip = T.determinant() < 0; b = len(self.v); mi = self.names.index(mat); self.v += V
        for i, f in enumerate(faces):
            f = list(f); w = None if uv is None else ([(0, 0), (1, 0), (1, 1), (0, 1)] if uv == "unit" else list(uv[i]))
            if flip: f.reverse(); w and w.reverse()
            if w is None:
                P = [V[j] for j in f]; n = geometry.normal(P) if len(P) > 2 else Vector((0, 0, 1)); a = [abs(c) for c in n]
                if a[2] > max(a[0], a[1]): w = [(p.x, p.y) for p in P]
                else: t = Vector((-n.y, n.x, 0)).normalized(); w = [(p.dot(t), p.z) for p in P]
            self.f.append([b + j for j in f]); self.m.append(mi); self.uv.append(w); self.sm.append(smooth)

    def box(self, size, loc, mat, bevel=0.0, yaw=0, faces="all", taper=1.0):
        """Centre at loc. bevel: chamfer in metres. faces: "all" or letters of the sides to keep out of "xXyYzZ" (small = negative side)."""
        x, y, z = (s / 2 for s in size)
        with self.at(loc, yaw):
            if bevel and faces == "all":
                b = min(bevel, x * .49, y * .49, z * .49); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
                for v in bm.verts: v.co = Vector((v.co.x * x * (taper if v.co.z > 0 else 1), v.co.y * y * (taper if v.co.z > 0 else 1), v.co.z * z))
                bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=1 if b < .02 else 2, profile=.5, affect="EDGES"); bm.verts.index_update()
                self.add([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, smooth=True); bm.free(); return
            t = taper; V = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * t, -y * t, z), (x * t, -y * t, z), (x * t, y * t, z), (-x * t, y * t, z)]
            F = dict(z=(3, 2, 1, 0), Z=(4, 5, 6, 7), y=(0, 1, 5, 4), X=(1, 2, 6, 5), Y=(2, 3, 7, 6), x=(3, 0, 4, 7)); self.add(V, [F[c] for c in ("zZyXYx" if faces == "all" else faces)], mat)

    def prism(self, poly, z0, z1, mat, top=None, bottom=False, smooth=False, bevel=0.0):
        """Upright extrusion of a flat outline [(x, y), ...] (any direction, may be concave). top: another material, or False for none."""
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); P = list(poly) if a > 0 else list(poly)[::-1]; n = len(P); z = z1 - bevel
        self.add([(*p, z0) for p in P] + [(*p, z) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, smooth=smooth)
        Q = P
        if bevel:
            Q = inset(P, bevel); self.add([(*p, z) for p in P] + [(*p, z1) for p in Q], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, smooth=smooth)
        if top is not False: self.add([(*p, z1) for p in Q], [tuple(range(n))], top or mat)
        if bottom: self.add([(*p, z0) for p in P], [tuple(range(n))[::-1]], mat)

    def cyl(self, r, h, loc, mat, seg=24, r2=None, caps=True, axis="z", arc=(0, 360)):
        """Cylinder or cone standing on loc (axis z), or centred along x / y."""
        r2 = r if r2 is None else r2; full = arc[1] - arc[0] >= 360; n = seg if full else seg + 1; A = [math.radians(arc[0] + (arc[1] - arc[0]) * i / seg) for i in range(n)]
        with self.at(loc, 0, 90 if axis == "x" else 0, -90 if axis == "y" else 0):
            z0, z1 = (0, h) if axis == "z" else (-h / 2, h / 2); V = [(r * math.cos(a), r * math.sin(a), z0) for a in A] + [(r2 * math.cos(a), r2 * math.sin(a), z1) for a in A]
            self.add(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n if full else n - 1)], mat, smooth=True)
            if caps: self.add(V, ([tuple(range(n))[::-1]] if r > 1e-4 else []) + ([tuple(range(n, 2 * n))] if r2 > 1e-4 else []), mat)

    def lathe(self, prof, loc, mat, seg=32, arc=(0, 360)):
        """prof: [(radius, z), ...] from bottom to top, turned around z."""
        full = arc[1] - arc[0] >= 360; n = seg if full else seg + 1; A = [math.radians(arc[0] + (arc[1] - arc[0]) * i / seg) for i in range(n)]; m = len(prof)
        with self.at(loc): self.add([(r * math.cos(a), r * math.sin(a), z) for a in A for r, z in prof], [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1) for i in range(n if full else n - 1) for j in range(m - 1)], mat, smooth=True)

    def sweep(self, prof, path, mat, closed=False, up=(0, 0, 1), smooth=False, caps=True, frame="up"):
        """Sweeps an outline prof [(side, up), ...] (any direction; side is to the right of the travel direction) along 3D points with mitred corners.
        frame "up" keeps the outline upright; "min" (round pipes) turns as little as possible and also works for paths that go straight up. For cornices, kerbs, pipes, rails."""
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(prof, [*prof[1:], prof[0]])) > 0: prof = list(prof)[::-1]   # either direction works; the faces must look outwards
        P = [Vector(p) for p in path]; n, m = len(P), len(prof); U = Vector(up); V = []
        for i in range(n):
            a = (P[i] - P[i - 1]).normalized() if (i or closed) else (P[1] - P[0]).normalized(); b = (P[(i + 1) % n] - P[i]).normalized() if (i < n - 1 or closed) else a
            t = (a + b).normalized(); s = t.cross(U)
            if frame == "min" and i: s = last - t * last.dot(t)
            if s.length < 1e-3: s = t.cross(Vector((1, 0, 0))) if abs(t.x) < .9 else t.cross(Vector((0, 1, 0)))
            s.normalize(); last = s; u = s.cross(t); k_ = 1 if frame == "min" else 1 / max(.3, math.sqrt(max(0, (1 + a.dot(b)) / 2))); V += [P[i] + s * (x * k_) + u * y for x, y in prof]
        self.add(V, [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n if closed else n - 1) for j in range(m)], mat, smooth=smooth)
        if caps and not closed: self.add(V, [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))], mat)

    def tube(self, path, r, mat, seg=8, closed=False): self.sweep([(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)], path, mat, closed, smooth=True, frame="min")

    def quad(self, a, b, c, d, mat, unit=False): self.add([a, b, c, d], [(0, 1, 2, 3)], mat, "unit" if unit else None)

    def sign(self, mat, w, h, loc, yaw=0, depth=.08, frame="Trim_Black", double=False):
        """A flat panel with a 0..1 picture; its front looks along yaw (0 = +X). mat: a "sign" material."""
        with self.at(loc, yaw):
            if depth: self.box((depth, w + .06, h + .06), (0, 0, 0), frame)
            x = depth / 2 + .006; self.quad((x, w / 2, -h / 2), (x, -w / 2, -h / 2), (x, -w / 2, h / 2), (x, w / 2, h / 2), mat, True) if False else self.quad((x, -w / 2, -h / 2), (x, w / 2, -h / 2), (x, w / 2, h / 2), (x, -w / 2, h / 2), mat, True)
            if double: self.quad((-x, w / 2, -h / 2), (-x, -w / 2, -h / 2), (-x, -w / 2, h / 2), (-x, w / 2, h / 2), mat, True)

    def neon(self, path, mat, r=.018, closed=False, stand=.03):
        """Glass tube with light, a little in front of a wall."""
        self.tube(path, r, mat, 6, closed)

    # ---- architecture
    def wall(self, a, b, z0, z1, thick, mat, openings=(), inner=None, reveal=None, ends=True, top=True, style=None):
        """Wall from a to b (x, y); its OUTSIDE is on the right-hand side when walking from a to b. openings: (u0, u1, v0, v1, kind) in metres along the wall and
        above z0; kind "win", "door", "shop", "hole" or a function(kit, w, h, thick) that draws into the opening (local: x out of the wall, y along to the left.. 0..w, z 0..h)."""
        ax, ay, bx, by = *a, *b; L = math.hypot(bx - ax, by - ay); yaw = math.degrees(math.atan2(by - ay, bx - ax)); H = z1 - z0
        with self.at((ax, ay, z0), yaw):                                             # local: x along the wall, -y outside
            us = sorted({0, L, *[o[0] for o in openings], *[o[1] for o in openings]}); vs = sorted({0, H, *[o[2] for o in openings], *[o[3] for o in openings]}); inn = inner or mat
            for i in range(len(us) - 1):
                run = None
                for j in range(len(vs) - 1):
                    u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2; solid = not any(o[0] < u < o[1] and o[2] < v < o[3] for o in openings)
                    if solid: run = [run[0], vs[j + 1]] if run else [vs[j], vs[j + 1]]
                    if run and (not solid or j == len(vs) - 2):
                        u0, u1 = us[i], us[i + 1]; self.quad((u0, 0, run[0]), (u1, 0, run[0]), (u1, 0, run[1]), (u0, 0, run[1]), mat); thick and self.quad((u1, thick, run[0]), (u0, thick, run[0]), (u0, thick, run[1]), (u1, thick, run[1]), inn); run = None
            if thick:
                if ends: self.quad((0, thick, 0), (0, 0, 0), (0, 0, H), (0, thick, H), mat); self.quad((L, 0, 0), (L, thick, 0), (L, thick, H), (L, 0, H), mat)
                if top: self.quad((0, 0, H), (L, 0, H), (L, thick, H), (0, thick, H), mat)
            for u0, u1, v0, v1, *kind in openings:
                r = reveal or mat; t = thick or .15
                self.quad((u0, 0, v0), (u0, t, v0), (u0, t, v1), (u0, 0, v1), r); self.quad((u1, t, v0), (u1, 0, v0), (u1, 0, v1), (u1, t, v1), r); self.quad((u0, t, v1), (u1, t, v1), (u1, 0, v1), (u0, 0, v1), r)
                if v0 > 0: self.quad((u0, 0, v0), (u1, 0, v0), (u1, t, v0), (u0, t, v0), r)
                kd = kind[0] if kind else "win"
                if kd == "hole": continue
                with self.at((u0, 0, v0)): (kd if callable(kd) else getattr(self, "_" + kd))(u1 - u0, v1 - v0, t, **(style or {}))

    # local axes inside an opening: x along the wall 0..w, y into the wall 0..t (outside is y = 0), z 0..h
    def _win(self, w, h, t, frame="Trim_White", glass="Glass_Window", cols=None, rows=1, sill=True, fw=.055, depth=None):
        y = min(t * .55, .14) if depth is None else depth; cols = cols or max(1, round(w / 1.1)); d = .05
        for x in (fw / 2, w - fw / 2): self.box((fw, d, h), (x, y, h / 2), frame)
        for z in (fw / 2, h - fw / 2): self.box((w - 2 * fw, d, fw), (w / 2, y, z), frame)
        for i in range(1, cols): self.box((fw * .7, d * .8, h - 2 * fw), (w * i / cols, y, h / 2), frame)
        for i in range(1, rows): self.box((w - 2 * fw, d * .8, fw * .7), (w / 2, y, h * i / rows), frame)
        self.quad((fw, y, fw), (w - fw, y, fw), (w - fw, y, h - fw), (fw, y, h - fw), glass)
        if sill: self.box((w + .16, y + .10, .05), (w / 2, y / 2 - .05, -.02), frame, bevel=.008)

    def _door(self, w, h, t, frame="Trim_White", glass="Glass_Store", leaf="Metal_Dark", panels=None, fw=.07):
        y = min(t * .6, .16); n = panels or max(1, round(w / 1.05))
        for x in (fw / 2, w - fw / 2): self.box((fw, .08, h), (x, y, h / 2), frame)
        self.box((w - 2 * fw, .08, fw), (w / 2, y, h - fw / 2), frame); lw = (w - 2 * fw) / n
        for i in range(n):
            x0 = fw + i * lw
            for x in (x0 + .045, x0 + lw - .045): self.box((.07, .045, h - fw), (x, y, (h - fw) / 2), leaf)
            for z, hh in ((.11, .22), (h - fw - .05, .10)): self.box((lw - .16, .045, hh), (x0 + lw / 2, y, z), leaf)
            self.quad((x0 + .08, y, .22), (x0 + lw - .08, y, .22), (x0 + lw - .08, y, h - fw - .1), (x0 + .08, y, h - fw - .1), glass)
            hx = x0 + (lw - .12 if i % 2 == 0 else .12); self.tube([(hx, y - .06, .85), (hx, y - .06, 1.25)], .014, "Trim_Chrome", 6)

    def _shop(self, w, h, t, frame="Metal_Dark", glass="Glass_Store", cols=None, plinth=.35, base="Metal_Dark"):
        y = min(t * .5, .12); self.box((w, .1, plinth), (w / 2, y, plinth / 2), base); n = cols or max(1, round(w / 1.6))
        with self.at((0, 0, plinth)): self._win(w, h - plinth, t, frame, glass, n, 1, False, .06, y)

    def railing(self, path, h, mat="Trim_White", kind="bars", gap=.11, glass="Glass_Railing", r=.022):
        """kind: bars, horizontal, glass, wall. path: 3D floor points."""
        P = [Vector(p) for p in path]; Z = Vector((0, 0, h))
        if kind == "wall":
            for a, b in zip(P, P[1:]):
                d = (b - a); self.box((d.length, .14, h), (a + b) / 2 + Z / 2, mat, yaw=math.degrees(math.atan2(d.y, d.x)))
            return
        self.tube([p + Z for p in P], r, mat, 8)
        for a, b in zip(P, P[1:]):
            d = b - a; n = max(1, round(d.length / 1.4))
            for i in range(n + 1): p = a + d * i / n; self.tube([p, p + Z], r * .85, mat, 6)
            if kind == "bars": m = max(1, round(d.length / gap)); [self.box((.014, .014, h - .12), a + d * (i + .5) / m + Vector((0, 0, h / 2 + .02)), mat, yaw=math.degrees(math.atan2(d.y, d.x))) for i in range(m)]; self.tube([a + Vector((0, 0, .09)), b + Vector((0, 0, .09))], r * .7, mat, 6)
            elif kind == "horizontal": [self.tube([a + Vector((0, 0, z)), b + Vector((0, 0, z))], r * .5, mat, 6) for z in np.linspace(.15, h - .15, 5)]
            elif kind == "glass": o = Vector((0, 0, .06)); self.quad(a + o, b + o, b + Z * .96, a + Z * .96, glass)

    def stairs(self, w, rise, run, n, loc, mat, yaw=0, side=None):
        """n steps going up along +X from loc (front bottom middle)."""
        with self.at(loc, yaw):
            for i in range(n): self.box((run * (n - i), w, rise), (run * i + run * (n - i) / 2, 0, rise * (i + .5)), mat)
            if side: [self.box((run * n, .2, rise * n + .1), (run * n / 2, s * (w / 2 + .1), (rise * n + .1) / 2), side) for s in (1, -1)]

    def awning(self, w, d, h, loc, mat, yaw=0, drop=.22, frame="Trim_White", scallop=.16):
        """Fabric awning fixed at loc (top middle at the wall), sticking out d along +X and falling h."""
        with self.at(loc, yaw):
            n = max(4, int(w / .3)); self.add([(0, -w / 2, 0), (0, w / 2, 0), (d, w / 2, -h), (d, -w / 2, -h)], [(0, 3, 2, 1), (0, 1, 2, 3)], mat)
            V, F = [], []
            for i in range(n):
                y0, y1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n; b = len(V); V += [(d, y0, -h), (d, y1, -h), (d, y1, -h - drop + scallop * .4), (d, (y0 + y1) / 2, -h - drop - scallop * .2), (d, y0, -h - drop + scallop * .4)]; F += [(b + 4, b + 3, b + 2, b + 1, b), (b, b + 1, b + 2, b + 3, b + 4)]
            self.add(V, F, mat); [self.add([(0, s * w / 2, 0), (d, s * w / 2, -h), (0, s * w / 2, -h)], [(0, 1, 2), (2, 1, 0)], mat) for s in (1, -1)]; self.tube([(d - .02, -w / 2, -h - .02), (d - .02, w / 2, -h - .02)], .02, frame, 6)

    # ---- data for the game
    def point(self, name, x, y, z=0, yaw=0):
        """Named place (door, counter, spawn, car_in, seat_1 ...); yaw: where a person there looks (0 = +X)."""
        p = self.stack[-1] @ Vector((x, y, z)); self.points[name] = [round(c, 3) for c in p] + [round(yaw + math.degrees(self.stack[-1].to_euler().z), 1)]

    def light(self, kind, loc, lumens=600, color="ffdca8", radius=8, cone=60, dir=(0, 0, -1), size=(1, .1), night=True, flicker=0.0):
        """kind: point, spot, rect. Only a few per building, they cost frame time; glowing materials do the rest."""
        T = self.stack[-1]; self.lights.append(dict(kind=kind, p=[round(c, 3) for c in T @ Vector(loc)], dir=[round(c, 3) for c in (T.to_3x3() @ Vector(dir)).normalized()], lumens=lumens, color=color, radius=radius, cone=cone, size=list(size), night=night, flicker=flicker))

    def prop(self, mesh, loc, yaw=0, scale=1.0):
        """Places a finished prop with this building (names from SourceArt/Models/PROPS.md, e.g. "ac_unit", "cafe_table")."""
        self.props.append(dict(mesh=mesh, p=[round(c, 3) for c in self.stack[-1] @ Vector(loc)], yaw=round(yaw + math.degrees(self.stack[-1].to_euler().z), 1), scale=scale))

    # ---- output
    def _mat(self, n):
        m = bpy.data.materials.get(n)
        if m: return m
        d = self.M[n]; m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); c = srgb(d.get("color", "bbbbbb")); b.inputs["Base Color"].default_value = (*c, 1); m.diffuse_color = (*c, 1)
        r = d.get("rough", .7); b.inputs["Roughness"].default_value = r if not isinstance(r, list) else sum(r) / 2; b.inputs["Metallic"].default_value = d.get("metal", 0); kind = d.get("kind", "surface")
        tex = f"{ROOT}/SourceArt/ComfyUI/{'textures' if kind != 'sign' else 'signs'}/{d.get('tex')}.png"
        if d.get("tex") and os.path.exists(tex) and not getattr(self, "plain", False):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex, check_existing=True); mp = nt.nodes.new("ShaderNodeMapping"); uv = nt.nodes.new("ShaderNodeUVMap"); s = 1 / d.get("tile", 2.0) if kind != "sign" else 1; mp.inputs["Scale"].default_value = (s, s, 1); nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1 if kind != "sign" else 0; mx.inputs[7].default_value = (*c, 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
            if kind == "sign": nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .4
        if kind == "emissive": b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = d.get("emit", 6) * .5
        if kind in CLEAR: b.inputs["Alpha"].default_value = d.get("alpha", .25); m.surface_render_method = "BLENDED"
        if kind in ("glass_window", "glass_clear", "glass_tower"): b.inputs["Roughness"].default_value = .06
        return m

    def _object(self, name, pick):
        idx = [i for i in range(len(self.f)) if pick(self.M[self.names[self.m[i]]].get("kind", "surface"))]
        if not idx: return None
        used = sorted({j for i in idx for j in self.f[i]}); new = {j: i for i, j in enumerate(used)}; ms = sorted({self.m[i] for i in idx}); me = bpy.data.meshes.new(name)
        me.from_pydata([self.v[j][:] for j in used], [], [[new[j] for j in self.f[i]] for i in idx]); [me.materials.append(self._mat(self.names[k])) for k in ms]; me.polygons.foreach_set("material_index", [ms.index(self.m[i]) for i in idx])
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for i in idx for p in self.uv[i] for c in p]); me.polygons.foreach_set("use_smooth", [True] * len(idx)); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0002); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=math.radians(32))
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

    def finish(self, preview=True, max_tris=160000, views=None):
        a, b = self._object(self.id, lambda k: k not in CLEAR), self._object(self.id + "__glass", lambda k: k in CLEAR); obs = [o for o in (a, b) if o]; out = f"{ROOT}/SourceArt/Models/{self.folder}"; os.makedirs(out, exist_ok=True); err = []
        P = np.array([v[:] for v in self.v]); lo, hi = P.min(0), P.max(0); tris = 0
        for o in obs: o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        if self.dims:
            w, d, h = self.dims["w"], self.dims["d"], self.dims["h"]
            if hi[0] > d / 2 + 1.6 or lo[0] < -d / 2 - 1.6 or hi[1] > w / 2 + 1.6 or lo[1] < -w / 2 - 1.6: err.append(f"sticks out of the footprint: x {lo[0]:.1f}..{hi[0]:.1f} (+-{d / 2}), y {lo[1]:.1f}..{hi[1]:.1f} (+-{w / 2})")
            if "door" not in self.points: err.append("point 'door' is missing")
        if lo[2] < -1.0: err.append(f"goes {-lo[2]:.2f} m below the ground")
        if tris > max_tris: err.append(f"{tris} triangles, limit {max_tris}")
        rep = dict(id=self.id, team=self.team, tris=tris, size=[round(float(c), 2) for c in hi - lo], min=[round(float(c), 2) for c in lo], max=[round(float(c), 2) for c in hi], materials=sorted(self.names), points=self.points, lights=self.lights, props=self.props, glass=bool(b), problems=err)
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in obs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=f"{out}/{self.id}.glb", export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_materials="EXPORT"); json.dump(rep, open(f"{out}/{self.id}.json", "w", encoding="utf-8"), indent=1)
        if preview: self.preview(lo, hi, views)
        print(f"KIT {self.id}: {tris} tris, {rep['size']} m, {len(self.names)} materials, {len(self.lights)} lights, {time.time() - self.t0:.1f} s", "PROBLEMS " + "; ".join(err) if err else "ok", flush=True); return rep

    def preview(self, lo, hi, views=None, size=(1100, 800)):
        """views: list of (name, camera position, target, lens) or None for front, street and back views."""
        S = bpy.context.scene; c = Vector(((lo + hi) / 2).tolist()); R = float(max(hi - lo)); w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.42, .58, .85, 1); bg.inputs[1].default_value = .75
        su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.energy = 3.6; su.data.angle = .01; su.rotation_euler = Euler((math.radians(50), math.radians(8), math.radians(62))); S.collection.objects.link(su)
        g = bpy.data.meshes.new("g"); g.from_pydata([(-300, -300, -.002), (300, -300, -.002), (300, 300, -.002), (-300, 300, -.002)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", g); gm = bpy.data.materials.new("g"); gm.use_nodes = True; next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.32, .31, .30, 1); g.materials.append(gm); S.collection.objects.link(go)
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 2000; S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = size; S.eevee.taa_render_samples = 24
        try: S.eevee.use_raytracing = True
        except Exception: pass
        V = views or [("front", (float(hi[0]) + R * 1.15, -R * .75, max(1.7, R * .45)), tuple(c), 38), ("street", (float(hi[0]) + max(7, R * .32), R * .42, 1.7), (float(hi[0]) * .5, -R * .1, float(hi[2]) * .42), 24), ("back", (float(lo[0]) - R * 1.1, R * .8, R * .7), tuple(c), 38)]
        os.makedirs(ROOT + "/SourceArt/Models/_preview", exist_ok=True)
        for n, p, t, lens in V: cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{self.id}_{n}.png"; bpy.ops.render.render(write_still=True)


def inset(P, d):
    """Offsets a counter-clockwise outline inwards by d (negative: outwards)."""
    n = len(P); out = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]).to_2d(), Vector(P[i]).to_2d(), Vector(P[(i + 1) % n]).to_2d(); u, v = (b - a).normalized(), (c - b).normalized(); n1, n2 = Vector((-u.y, u.x)), Vector((-v.y, v.x)); m = n1 + n2
        m = n1 if m.length < 1e-6 else m / max(.35, m.dot(n1)); out.append(tuple(b + m * d))
    return out


def rounded_rect(x0, x1, y0, y1, r, seg=8, corners="abcd"):
    """Counter-clockwise outline. corners: a = (x1, y1), b = (x0, y1), c = (x0, y0), d = (x1, y0); only the named ones are round."""
    out = []
    for k_, cx, cy, a0 in (("d", x1, y0, 270), ("a", x1, y1, 0), ("b", x0, y1, 90), ("c", x0, y0, 180)):
        if k_ not in corners: out.append((cx, cy)); continue
        ox, oy = cx + (-r if cx == x1 else r), cy + (-r if cy == y1 else r); out += [(ox + r * math.cos(math.radians(a0 + 90 * i / seg)), oy + r * math.sin(math.radians(a0 + 90 * i / seg))) for i in range(seg + 1)]
    return out
