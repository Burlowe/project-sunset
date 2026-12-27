"""Coachwork: turns a smooth skin into a car with panels, glass, lamps, grilles, trims. Left side is built, the right side is its mirror (turn lamps swapped)."""
from carkit import *

GAP, RL = .0042, .0024                       # shut line width, radius of the sheet edges
SWAP = {"Car_LightTurnL": "Car_LightTurnR"}


def catmull(P, n=6): return crom(P, n)


class Car:
    def __init__(s, id, body, sculpt=None, fit=0.0, tol=(.6, .0006), extra=()):
        s.id, s.body = id, body; s.full = body.skin(4, fit=fit, sculpt=sculpt, tol=tol)
        for e in extra: k = len(s.full.V); s.full.V = np.vstack([s.full.V, e.V]); s.full.N = np.vstack([s.full.N, e.N]); s.full.F += [tuple(i + k for i in f) for f in e.F]          # e.g. the load bed of a pickup
        s.half = s.full.where(lambda c: c[:, 1] > 0); s.sk = s.half.copy(); s.parts, s.whole = {}, {}; s.pivot = {}; s.data = dict(wheels=[], doors=[], seats=[], head_lights=[], tail_lights=[], turn_lights=[], reverse_lights=[], exhausts=[])
        s.tree = s.full.bvh()

    def add(s, part, *geos):
        for g in geos:
            if g is None or not g.F: continue
            lo, hi = g.box(); s._put(s.whole if lo[1] < -.004 else s.parts, part, g)

    def addw(s, part, *geos):
        """Geometry that is not mirrored (steering wheel, letters)."""
        for g in geos:
            if g is not None and g.F: s._put(s.whole, part, g)

    def _put(s, d, part, g): d.setdefault(part, Geo()); d[part] += g

    # ---- the uncut skin
    def on(s, pts, view, off=0.0, both=False):
        """Points of the skin under 2D points of a view: positions and normals; off metres outside."""
        P, N = [], []
        for a, b in np.atleast_2d(pts):
            o = view.at(a, b); h = s.tree.ray_cast(Vector(o), Vector(view.d), 20)
            if h[0] is None: h = s.tree.find_nearest(Vector(o + view.d * 7.2)); 
            f = s.full.F[h[2]]; q = view.p(s.full.V[list(f)]); w = mvc(q, view.p(A(h[0]))) if abs(area2(q)) > 1e-7 else np.ones(len(f)) / len(f); n = unit(np.clip(w, 0, 1) @ s.full.N[list(f)]); P.append(A(h[0]) + n * off); N.append(n)
        return A(P), A(N)

    def patch(s, poly, view, off=0.0, src=None, **k):
        """A copy of the skin inside an outline, moved along its normals."""
        t = (src or s.half).copy(); return t.cut(poly, view, **k).clean().offset(off)

    # ---- openings
    def hole(s, poly, view, prof=None, mat="Car_Paint", into=None, sk=None, **k):
        """Cuts an opening in the body and turns its edge inwards."""
        sk = sk or s.sk; sk.cut(poly, view, **k); return sk.rim(on_poly(poly, view), prof or round_lip(RL, .03), mat if isinstance(mat, str) else "Car_Paint", into, False, None if isinstance(mat, str) else mat)

    def panel(s, poly, view, host=None, prof=None, jamb=None, into=None, part="Body", mat="Car_Paint", beside=None, jmats=None, **k):
        """Shut line along the outline: returns the loose panel (a Skin); the opening left behind gets a stepped jamb."""
        g = GAP / 2 + RL; host = host or s.sk; t = host.cut(offset(poly, -g), view, **k); out = offset(poly, g); host.cut(out, view, **k)
        j = jamb or [(0, 0, 0), (RL * .71, RL * .29, 45), (RL, RL, 90), (RL, .010, 90), (RL + .016, .012, 45), (RL + .016, .05, 90)]
        sel = on_poly(out, view)
        if beside is not None: q2 = offset(beside, .004); sel0 = sel; sel = lambda P: sel0(P) & ~inside(q2, view.p(P))
        s.add(part, host.rim(sel, j[:4], mat, into, mats=jmats[:3] if jmats else None), *([reduce(host.rim(sel, j[3:], mat, into), .35, 35)] if not jmats else [reduce(host.rim(sel, j[3:-1], mat, into), .4, 35), reduce(host.rim(sel, j[-2:], jmats[-1], into), .35, 35)])); return t.clean()          # the visible edge is exact, the depth of the gap is light

    def groove(s, path, view, w=.0036, depth=.012, sk=None, mat="Car_Paint", part="Body", **k):
        """Shut line that does not free a panel (bumper joints, fuel flap)."""
        sk = sk or s.sk; q = strip(path, w + 2 * RL); sk.cut(q, view, **k); g = sk.rim(on_poly(q, view), round_lip(RL, depth), mat); P, N = s.on(resample(path, .03), view); g += border(P, N, [(-.008, depth - .001, 0), (.008, depth - .001, 0)], "Car_Plastic", open_path=True); s.add(part, g)

    def ring_groove(s, poly, view, sk=None, mat="Car_Paint", part="Body", depth=.012):
        g = .0018 + RL; sk = sk or s.sk; t = sk.cut(offset(poly, -g), view); o = offset(poly, g); sk.cut(o, view); s.add(part, sk.rim(on_poly(o, view), round_lip(RL, depth), mat), t.geo(mat), t.lip(round_lip(RL, depth), mat), s.patch(offset(poly, .006), view, -depth + .001).geo("Car_Plastic"))

    # ---- trims on the surface
    def molding(s, path, view, mat="Car_Chrome", w=.010, h=.004, off=0.0, closed=False, clip=None, flat=False):
        """Bar that lies on the skin along a 2D path. clip(points 2D) -> bool keeps a part of the path."""
        path = np.asarray(path, float)
        if clip is not None:
            m = clip(path); runs, r = [], []
            for p, q in zip(list(path) + ([path[0]] if closed else []), list(m) + ([m[0]] if closed else [])):
                if q: r.append(p)
                elif r: runs.append(r); r = []
            if r: runs.append(r)
            if closed and len(runs) > 1 and m[0]: runs[0] = runs[-1][:-1] + runs[0]; runs.pop()
            closed = closed and bool(m.all())
        else: runs = [path]
        g = Geo(); a = w / 2; prof = [(-a, .002, -90), (-a, -h * .55, -90), (-a * .72, -h * .93, -35), (0, -h, 0), (a * .72, -h * .93, 35), (a, -h * .55, 90), (a, .002, 90)]
        for r in runs:
            if len(r) < 2: continue
            P, N = s.on(r, view, off); g += border(P, N, prof, mat, open_path=not closed)
            if not closed:
                T = frames(P, N, False)
                for e, sg in ((0, -1), (-1, 1)):
                    d = unit((P[1] - P[0]) if e == 0 else (P[-1] - P[-2])) * sg; q = A([P[e] + T[e] * x - N[e] * y for x, y, _ in prof]); f = list(range(len(q)))
                    if np.cross(q[1] - q[0], q[3] - q[0]) @ d < 0: f = f[::-1]
                    g.add(q, [f], mat, np.tile(d, (len(q), 1)))
        return g

    # ---- lamps
    def lamp(s, poly, view, depth=.085, bucket="Car_Trim", lens="Car_LensClear", host=None, part="Body", lens_off=-.0006, squeeze=.86, floor=None, shift=(0, 0), rim="Car_Trim", push=None):
        """Opening, clear lens flush with the skin and a deep housing behind it. Returns a Lamp to put light sources in."""
        host = host or s.sk; o = offset(poly, .0032); host.cut(o, view); g = host.rim(on_poly(o, view), round_lip(.0018, .012), "Car_Paint"); p = s.patch(offset(poly, .0004), view, lens_off); lg = p.geo(lens); lg += p.lip([(0, 0, 0), (.0008, .0004, 45), (.0012, .0014, 90), (.0012, .006, 90)], lens)
        q = s.patch(offset(poly, .0016), view, -.005); L = q.loops()[0]; c = q.V[L].mean(0); d = view.d if push is None else unit(A(push, float)); sh = view.r * shift[0] + view.u * shift[1]
        ring = lambda t, k: (lambda V: c + (V - c) @ (np.outer(d, d)) + ((V - c) - np.outer((V - c) @ d, d)) * k + d * t + sh * (t / depth))
        P = q.V[L]; R = [P] + [ring(depth * t, 1 - (1 - squeeze) * t**1.3)(P) for t in (.12, .35, .7, .95)] + [ring(depth, squeeze * .97)(P)]; n = len(P); V = np.vstack(R); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]; b = smooth(V, F, bucket, 40)
        m = view.p(P); ctr = b.V[0][:n].mean(0); f0 = F[0]; nn = np.cross(V[f0[1]] - V[f0[0]], V[f0[3]] - V[f0[0]])
        if nn @ (c - V[f0[0]]) < 0: b = smooth(V, [f[::-1] for f in F], bucket, 40)
        fl = Skin(ring(depth, squeeze * .97)(q.V), q.F, q.N).geo(floor or bucket); s.add(part, g, b, fl); s.add("Glass" if part == "Body" else part, lg); return Lamp(s, view, d, part, depth, poly)

    # ---- grilles
    def grille(s, poly, view, depth=.05, frame=None, fw=.012, fh=.006, part="Body", back="Car_Plastic", host=None, inner="Car_Trim"):
        """Opening with a turned-in edge and a dark back; frame: material of a bar round it."""
        host = host or s.sk; host.cut(poly, view); g = host.rim(on_poly(poly, view), round_lip(.004, .012), "Car_Paint"); g += host.rim(on_poly(poly, view), [(.004, .012, 90), (.004, depth, 90, 0)], inner); q = s.patch(offset(poly, .010), view, -depth); g += q.geo(back)
        if frame: P = resample(offset(poly, -.001), .02, True); X, N = s.on(P, view); a, h = fw / 2, fh; s.add(part, border(X, N, [(-a, .012, -90), (-a, -h * .5, -90), (-a * .7, -h * .9, -40), (0, -h, 0), (a * .7, -h * .9, 40), (a, -h * .5, 90), (a, .012, 90)], frame))
        s.add(part, g); return poly

    def slats(s, poly, view, lines, prof, mat="Car_Trim", depth=.012, part="Body", step=.03, seg=None):
        """Bars across an opening. lines: 2D paths; they are clipped to the outline."""
        for ln in lines:
            Q = resample(ln, step / 3); m = inside(poly, Q); r = []
            for q, k in zip(list(Q) + [None], list(m) + [False]):
                if k: r.append(q)
                elif r:
                    if len(r) > 2: Q2 = resample(A(r), step) if len(r) > 3 else A(r); P, N = s.on(Q2, view); N = unit(N + np.array(-view.d) * 1.0) if True else N; s.add(part, sweep(P + view.d * depth, prof, mat, up=N, caps=True, angle=40))
                    r = []

    def mesh_grille(s, poly, view, cell=.022, bar=.0022, depth=.02, mat="Car_Trim", part="Body", ratio=1.0):
        """Honeycomb wire inside an outline."""
        lo, hi = poly.min(0), poly.max(0); h = cell * ratio * math.sqrt(3) / 2; E = set(); key = lambda p: (round(p[0], 4), round(p[1], 4)); r = cell / math.sqrt(3); j = 0; b = lo[1] - cell
        while b < hi[1] + cell:
            a = lo[0] - cell + (cell / 2 if j % 2 else 0)
            while a < hi[0] + cell:
                c = [(a + r * math.sin(rad(60 * k)), b + ratio * r * math.cos(rad(60 * k))) for k in range(6)]
                for k in range(3): E.add(tuple(sorted((key(c[k]), key(c[k + 1])))))
                a += cell
            b += h; j += 1
        g = Geo(); ends = sorted({p for e in E for p in e}); m = dict(zip(ends, inside(poly, A(ends)))); use = [p for p in ends if m[p]]
        if not use: return
        P, N = s.on(A(use), view); pos = {p: X + view.d * depth for p, X in zip(use, P)}; V, F, Nn = [], [], []
        for p, q in E:
            if m.get(p) and m.get(q):
                x, y = pos[p], pos[q]; t = unit(y - x); u = np.cross(t, -view.d); f = -view.d; k = len(V); V += [x - u * bar - f * .006, x + f * bar * .8, x + u * bar - f * .006, y - u * bar - f * .006, y + f * bar * .8, y + u * bar - f * .006]; F += [(k + 0, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
        g = smooth(V, F, mat, 30); V0 = A(V); f = F[0]; nn = np.cross(V0[f[1]] - V0[f[0]], V0[f[2]] - V0[f[0]])
        if nn @ -view.d < 0: g = smooth(V, [f[::-1] for f in F], mat, 30)
        s.add(part, g)

    # ---- letters and marks
    def text(s, txt, size, at, view, mat="Car_Chrome", h=.0042, part="Body", shear=0.0, space=1.0, font=None, flip=False, bold=0.0, P=None, N=None, up=None):
        """Raised letters centred on a 2D point of the skin, or on a free point P with normal N."""
        cu = bpy.data.curves.new("t", "FONT"); cu.body = txt; cu.size = size; cu.extrude = h / 2; cu.bevel_depth = min(.0006, h * .2); cu.bevel_resolution = 0; cu.resolution_u = 3; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.shear = shear; cu.space_character = space; cu.offset = bold
        if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
        o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); V = A([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
        if P is None:                       # wrap the letters on the skin
            sgn = view.hand; Q = A(at) + V[:, :2] * A([sgn, 1]); xs = np.unique(np.round(Q, 3), axis=0); X, Nn = s.on(Q, view); W = X + Nn * (V[:, 2:3] + h / 2)
            return smooth(W, F, mat, 30)
        n = unit(A(N, float)); u = unit(A(up if up is not None else (0, 0, 1), float)); r = unit(np.cross(u, n)); u = np.cross(n, r); return smooth(A(P) + V[:, :1] * r + V[:, 1:2] * u + V[:, 2:3] * n + n * h / 2, F, mat, 30)

    def mark(s, polys, at, view, size, mat="Car_Chrome", h=.004, holes=(), base=None):
        """Flat emblem from outlines in unit size (-1..1), bevelled, put on the skin."""
        g = Geo(); P, N = s.on([at], view); n = unit(N[0] - view.d * .1); r = unit(view.r * view.hand - n * (view.r * view.hand @ n)); u = np.cross(n, r); u = u if u @ view.u > 0 else -u; T = lambda Q, z: P[0] + n * (.0045 if base else 0) + (Q[:, :1] * r + Q[:, 1:2] * u) * size + n * z
        if base: g += lathe([(0, .0), (size * 1.02, 0), (size * 1.10, .002), (size * 1.12, -.004)][::-1], base, 40, "z").moved(M=Matrix((*[(*row, p) for row, p in zip(np.stack([r, u, n], 1), P[0] + n * .0025)], (0, 0, 0, 1))))
        for poly in polys:
            Q = A(poly, float); Q = Q if area2(Q) > 0 else Q[::-1]; I = offset(Q, -.05); m = len(Q); k = len(I)
            if k != m: I = Q * .94 + Q.mean(0) * .06
            V = np.vstack([T(Q, 0), T(Q, h * .7), T(I, h)]); F = [(a * m + i, a * m + (i + 1) % m, (a + 1) * m + (i + 1) % m, (a + 1) * m + i) for a in range(2) for i in range(m)] + [tuple(range(2 * m, 3 * m))]; g += smooth(V, F, mat, 25)
        return g

    # ---- 2D helpers
    def mix(s, view, pts):
        """2D points of a (skewed) view from easier ones: ("f", y, z) front, ("r", y, z) rear, ("s", x, z) left side, ("t", x, y) top."""
        V = dict(f=FRONT, r=REAR, s=LEFT, t=TOP); return [view.p(s.on([q[1:3]], V[q[0]])[0][0]) for q in pts]

    # ---- output
    def finish(s):
        """Mirrors the left half; doors get their right twin. Returns {part: Geo}."""
        out = {}
        for part in sorted(set(s.parts) | set(s.whole)):
            g = Geo(); h = s.parts.get(part)
            if part.startswith("Door_") and part.endswith("L"):
                g += h; r = h.mirrored().remat(SWAP); tw = part[:-1] + "R"; k = 0
                for f, mm in zip(r.F, r.M):     # the livery of the right side is the next row, seen the other way round
                    if mm == "Car_Livery": r.U[0][k:k + len(f)] = r.U[0][k:k + len(f)] * A([-1, 1]) + A([1, -.25])
                    k += len(f)
                if tw in s.whole: r += s.whole[tw]
                if part in s.whole: g += s.whole[part]
                out[part], out[tw] = g, r; x, y, z = s.pivot[part]; s.pivot[tw] = (x, -y, z); continue
            if part in out: continue
            if h: g += h; g += h.mirrored().remat(SWAP)
            if part in s.whole: g += s.whole[part]
            out[part] = g
        return out


class Lamp:
    """Light sources inside a lamp: places are 2D points of the view, d metres behind the lens."""
    def __init__(s, car, view, d, part, depth, poly): s.car, s.view, s.d, s.part, s.depth, s.poly = car, view, d, part, depth, poly
    def at(s, pts, d): P, N = s.car.on(pts, s.view); return P + s.d * d, N

    def projector(s, a, b, r=.026, d=.03, mat="Car_LightHead", ring="Car_Chrome", axis=(1, 0, 0), seg=28, inner="Car_Trim"):
        """Ball lens with a chrome collar and a dark tunnel."""
        P, _ = s.at([(a, b)], d); ax = unit(A(axis, float)); q = Vector((0, 0, 1)).rotation_difference(Vector(ax)).to_matrix().to_4x4(); M = Matrix.Translation(P[0]) @ q; g = lathe([(0, r * .42), (r * .35, r * .39), (r * .62, r * .27), (r * .80, r * .08), (r * .84, -.004)], mat, seg, "z"); g += lathe([(r * .82, -.002), (r * .86, .004), (r * 1.0, .010), (r * 1.10, .010), (r * 1.16, .004), (r * 1.16, -.045)], ring, seg, "z"); g += lathe([(r * 1.16, -.012), (r * 1.55, -.016), (r * 1.6, -.05)], inner, seg, "z"); s.car.add(s.part, g.moved(M=M)); return P[0]

    def guide(s, path, mat="Car_LightHead", w=.010, h=.006, d=.012, closed=False, back="Car_Trim"):
        """Light bar that follows the lens."""
        P, N = s.at(path, d); a = w / 2; g = border(P, N, [(-a, h, -90), (-a, h * .3, -70), (-a * .5, 0, -20), (a * .5, 0, 20), (a, h * .3, 70), (a, h, 90)], mat, open_path=not closed); s.car.add(s.part, g); return P.mean(0)

    def shelf(s, path, mat="Car_Chrome", d=.02, w=.004, h=.03):
        """Thin fin standing in the housing."""
        P, N = s.at(path, d); a = w / 2; s.car.add(s.part, border(P, N, [(-a, h, -90), (-a, 0, -90), (0, -.001, 0), (a, 0, 90), (a, h, 90)], mat, open_path=True))

    def plate(s, poly, mat, d=.02, edge=.01):
        """Flat piece inside the lamp, parallel to the lens."""
        p = s.car.patch(poly, s.view); p = Skin(p.V + s.d * d, p.F, p.N); g = p.geo(mat); g += p.lip([(0, 0, 0), (.0015, .001, 60), (.002, edge, 90)], mat); s.car.add(s.part, g); return p.V.mean(0)


# ---------------------------------------------------------------------------------------------- doors, wheel arches, glass
def low_y(car, x0, x1, z, d):
    """Largest y that stays d inside the skin between x0 and x1 at height z."""
    P, _ = car.on([(x, z) for x in np.linspace(x0, x1, 7)], LEFT); return float(P[:, 1].min()) - d


def door(car, poly, dlo, glass, part, hinge, depth=.085, frame_depth=.034, belt=(.93, .99), handle=None, view=LEFT, black="Car_Trim", card=None, chrome=True, dlo_mat=None, paint="Car_Paint", beside=None, livery=None):
    """Left door: outer sheet, black window surround, pane, turned edges, inner shell. dlo: outline of the whole dark window band; glass: list of pane outlines."""
    dp = lambda P: frame_depth + (depth - frame_depth) * (1 - sstep(belt[0], belt[1], P[:, 2])); w = car.panel(poly, view, part="Body", beside=beside, into=(0, -1, 0), jamb=[(0, 0, 0), (RL * .71, RL * .29, 45), (RL, RL, 90), (RL, .012, 90), (RL, .012, 0), (RL + .014, .014, 90), (RL + .014, .034, 90), (RL + .014, lambda P: .036 + .075 * (1 - sstep(belt[0], belt[1], P[:, 2])), 90)], jmats=["Car_Paint"] * 6 + ["Car_Interior"])
    whole = w.copy(); g = Geo()
    for q in glass:
        o = offset(q, .001); w.cut(o, view); g += w.rim(on_poly(o, view), [(0, 0, 0), (.0015, .0008, 45), (.002, .003, 90), (.002, lambda P: dp(P), 90)], black)
        pane = whole.copy().cut(offset(q, .010), view).clean().offset(-.0055); g += pane.geo("Car_Glass"); g += pane.lip([(0, 0, 90), (0, .004, 90)], "Car_Glass"); back = pane.offset(-.004).flipped(); g += back.geo("Car_Glass")
        P, N = car.on(resample(offset(q, -.0012), .03, True), view); g += border(P, N, [(.006, .001, 0), (0, .0012, 0), (-.003, .004, -60), (-.003, .008, -90)], "Car_Rubber")
    w.split(A([(-9, belt[0] + .02), (9, belt[0] + .02), (9, 9), (-9, 9)]), view); m = w.split(dlo, view) if dlo is not None else np.zeros(len(w.F), bool); ids = [v for f in w.F for v in f]; U = None
    if livery:                              # (row, x front, x rear, z low, z high): the sheet below the windows shows a strip of the livery picture
        row, xa, xb, za, zb = livery; q = w.V[ids]; u = np.clip((xa - q[:, 0]) / (xa - xb), .001, .999); v = np.clip((q[:, 2] - za) / (zb - za), .02, .98); U = np.c_[u, 1 - (row + 1 - v) / 4]
    mats = [dlo_mat or black if i else ("Car_Livery" if livery else paint) for i in m]; g.add(w.V, w.F, mats, w.N[ids], U)
    outer = on_poly(offset(poly, -(GAP / 2 + RL)), view); g += w.rim(outer, round_lip(RL, .012), paint); g += w.rim(outer, [(RL, .012, 90), (RL, .032, 90)], paint); g += reduce(w.rim(outer, [(RL, .032, 90), (RL, dp, 90)], "Car_Interior"), .35, 35)
    inn = w.offset(lambda P: -dp(P)).flipped(); hi = w.centers()[:, 2] > belt[0] + .02; g += reduce(inn.take(hi).geo(black), .5); g += reduce(inn.take(~hi).geo("Car_Interior"), .4); car.add(part, g); car.pivot[part] = hinge; return w


def quarter(car, dlo, wins, frit=.012, view=LEFT, black="Car_Trim"):
    """The part of the dark window band that stays on the body (doors are cut out already), with its fixed panes."""
    q = car.sk.cut(dlo, view)
    for w in wins: o = offset(w, .001); q.cut(o, view); car.add("Body", q.rim(on_poly(o, view), [(0, 0, 0), (.0015, .0008, 45), (.002, .003, 90), (.002, .024, 90)], black)); pane(car, w, view, frit=frit, opening=False, seal=False, off=-.005)
    car.add("Body", q.geo(black), q.offset(-.024).flipped().geo(black))


def pane(car, poly, view, part="Glass", frit=.035, off=-.004, seal=True, opening=True, mat="Car_Glass", rim_depth=.028, src=None, inner=None):
    """Fixed window: opening in the body, black printed border, pane, rubber."""
    if opening: car.add("Body", car.hole(offset(poly, .004), view, [(0, 0, 0), (.0018, .0006, 45), (.0025, .003, 90), (.0025, .006, 90), (.0025, rim_depth, 90)], ["Car_Paint"] * 3 + ["Car_Trim"]))
    t = car.patch(offset(poly, .0005), view, off, src); inn = inner if inner is not None else offset(poly, -frit); g = Geo(); m = t.split(inn, view); a, b = t.take(m), t.take(~m); g += a.geo(mat); g += b.geo("Car_Trim"); g += t.rim(on_poly(offset(poly, .0005), view, .003), [(0, 0, 0), (.001, .0006, 45), (.0015, .005, 90)], "Car_Trim"); g += a.offset(-.005).flipped().geo(mat); g += b.offset(-.005).flipped().geo("Car_Trim")
    if seal: P, N = car.on(resample(offset(poly, .002), .03, True), view); car.add(part if part != "Glass" else "Body", border(P, N, [(.003, .003, 60), (0, .0018, 0), (-.004, .0035, -50)], "Car_Rubber"))
    car.add(part, g); return t


def arch(car, x, z, r, side_view=LEFT, liner_y=.50, r_top=None, lip=.006, mat="Car_Paint", flat=None, sq=2.0, trim=None, low=.20, ymin=None):
    """Wheel opening (circle, or squarer with sq > 2) with a turned edge and an inner wheel house."""
    t = np.linspace(0, 2 * math.pi, 97)[:-1]; f = lambda a: (abs(math.cos(a))**sq + abs(math.sin(a))**sq)**(-1 / sq); P = A([(x + r * f(a) * math.cos(a), z + (r_top or r) * f(a) * math.sin(a)) for a in t]); P[:, 1] = np.maximum(P[:, 1], .02); ym = ymin or float(car.half.V[:, 1].max()) * .70; car.sk.cut(P, side_view, facing=-.2, keep=lambda q: q[:, 1] > ym); g = car.sk.rim(on_poly(P, side_view, .003), [(0, 0, 0), (lip * .4, lip * .1, 25), (lip * .8, lip * .45, 60), (lip, lip, 90), (lip, .028, 90)], mat, (0, -1, 0)); car.add("Body", g)
    n = 40; pr = [(0, 0), (.0, .02)]; V, F = [], []; a0 = math.asin(max(-.55, min(.5, (low - z) / (r_top or r)))); ang = np.linspace(a0, math.pi - a0, n + 1); yo = [None] * (n + 1)
    for i, a in enumerate(ang):
        k = f(a); c, s_ = math.cos(a) * k, math.sin(a) * k; q, nn = car.on([(x + (r + .004) * c, max(z + (r_top or r) * s_, .19))], side_view); y0 = q[0][1] - .016
        for rr, y in ((r - lip * .9, y0 - .009), *[(r + .010, (y0 - .030) * (1 - u) + (liner_y + .05) * u) for u in (0, .25, .5, .75, 1)], (r - .02, liner_y), (.10, liner_y)): V.append((x + rr * c, y, z + rr * s_ * (r_top or r) / r))
    for k, p in enumerate(V):               # the wheel house stays under the sheet, also below a low bonnet
        h = car.tree.ray_cast(Vector((p[0], p[1], 5)), Vector((0, 0, -1)), 9)[0]
        if h is not None and h.z > z and p[2] > h.z - .028: V[k] = (p[0], p[1], h.z - .028)
    car.__dict__.setdefault("arches", []).append((x, z, r * 1.12 if sq > 2.1 else r)); F = [(i * 8 + j, i * 8 + j + 1, (i + 1) * 8 + j + 1, (i + 1) * 8 + j) for i in range(n) for j in range(7)]; g = smooth(V, F, "Car_Plastic", 40); V = A(V); nn = np.cross(V[F[1][1]] - V[F[1][0]], V[F[1][3]] - V[F[1][0]])
    f1 = F[n // 2 * 7 + 2]; nn = np.cross(V[f1[1]] - V[f1[0]], V[f1[3]] - V[f1[0]])
    G = [f[::-1] for f in F] if nn[2] > 0 else F
    car.add("Body", smooth(V, G, "Car_Plastic", 40), smooth(V, [f[::-1] for f in G], "Car_Plastic", 40))          # seen from the wheel and from the engine bay
    if trim: car.add("Body", car.molding(A([p for p in P if p[1] > .16]), side_view, trim, .03, .008))
