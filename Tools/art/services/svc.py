"""Shared parts of the "services" buildings: kit extensions (flat colours from the atlas, letters, goods, furniture, roof and wall equipment) and previews.
Material shorthand everywhere in the kit: "@red" = flat colour swatch c_red of Svc_Atlas, "#cell" = one atlas picture stretched over the whole part."""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np
from mathutils import Matrix, Vector, Euler, geometry
from kit import Kit, ROOT, inset, rounded_rect, srgb
HERE = os.path.dirname(os.path.abspath(__file__)); CELL = json.load(open(HERE + "/atlas.json"))
PRINT, LIT = CELL["print"], CELL["lit"]
# Lettering of the 3D signs. Only free fonts: Roboto from the engine folder (Apache 2.0, Google); "script" is our own brush lettering (script.py). name: (file, width, extra weight, extra letter spacing)
FNT = os.environ.get("UE_ROOT", UE_ROOT).replace("\\", "/") + "/Engine/Content/Slate/Fonts/"; SCRIPT = json.load(open(HERE + "/script.json", encoding="utf-8"))
FONTS = dict(wide=("Roboto-Black", 1.24, .012, 1.04), heavy=("Roboto-Black", 1.12, .008, 1.02), heavy_italic=("Roboto-BlackItalic", 1.14, .010, 1.03), din=("Roboto-Medium", 1.0, .004, 1.04), poster=("Roboto-BoldCondensed", .92, .024, 1.06), bold=("Roboto-Bold", 1.0, 0, 1.0), italic=("Roboto-BoldItalic", 1.05, .006, 1.02), mono=("Roboto-Bold", 1.06, 0, 1.06), serif=("Roboto-BoldCondensed", 1.10, 0, 1.12))
sin, cos, pi = math.sin, math.cos, math.pi
PROP = dict(vending_soda=(.9, 1, 1.85), vending_snack=(.9, 1, 1.85), trash_bin=(.6, .6, 1.1), dumpster=(1.4, 2.0, 1.4), bench_deco=(.7, 1.8, .9), parking_meter=(.4, .4, 1.6), newspaper_box=(.5, .5, 1.1), mailbox=(.5, .6, 1.2), cafe_table=(.9, 1.6, .85), planter_big=(1.0, 1.0, 1.5), planter_agave=(.7, .7, .9), gas_pump=(.6, 1.0, 1.9), atm=(.7, .8, 1.7),
            tool_chest=(.55, .9, 1.5), engine_stand=(.8, 1, 1.2), tyre_stack=(.7, .7, .9), oil_drum=(.6, .6, .9), jukebox=(.7, .95, 1.5), shopping_cart=(.95, .6, 1.0), mannequin=(.5, .5, 1.85), surfboards=(.8, 2.0, 2.3), ac_unit=(.4, .9, .8), roof_vent=(1.2, 1.2, 1.0), cone=(.4, .4, .7), suitcase=(.3, .7, .5), parcel=(.4, .5, .35), cash_register=(.7, 1.4, 1.2), bbq=(.6, .6, 1), barrier=(.5, 1.6, .9), hydrant=(.4, .4, .8), cooler=(.4, .6, .4), arcade=(.8, .7, 1.8), clothes_rack=(.6, 1.5, 1.6), shelf_shop=(.9, 1.2, 1.9), fridge_shop=(.7, .7, 2.0), kayak=(.8, 3, .6), boat_engine=(.5, .5, 1.2), bus_shelter=(1.6, 3.5, 2.6), statue_marlin=(1.2, 2, 2.6), flamingo=(.8, 1, 1.8))


RE = dict(Trim_White="@white", Trim_Black="@black", Trim_Grey="@grey", Trim_Cream="@cream", Trim_Pink="@pink", Trim_Aqua="@aqua", Trim_Coral="@coral", Trim_Navy="@navy", Trim_Green="@forest", Trim_Yellow="@yellow", Trim_Red="@red", Trim_Orange="@orange", Rubber="@rubber", Trim_Aluminium="Trim_Chrome", Trim_Brass="@brass",
          Metal_Grey="#m_grey", Metal_Dark="#m_dark", Metal_White="#m_white", Metal_Red="#m_red", Metal_Blue="#m_blue", Metal_Teal="#m_teal", Metal_Green="#m_green", Metal_Yellow="#m_yellow", Metal_Cream="#m_cream", Metal_Brushed="#m_galv", Metal_Rust="#m_rust", Leather_Brown="#m_leather", Leather_Black="@black", Leather_Red="#m_leather_red", Wood_Teak="#m_wood", Wood_Dark="#m_wood_dark", Wood_Deck="#m_wood_light")


def Kit_add(k, verts, faces, mat, uv=None, smooth=False): n0 = len(k.f); Kit.add(k, verts, faces, mat, uv, smooth); k.tg += [-1 if smooth else 0] * (len(k.f) - n0)


class S(Kit):
    def __init__(k, id, seed=1): super().__init__(id, team="services"); k.rng = random.Random(seed); k.re = dict(RE); k.lean = False; k.tg = []; k._t = 0; k._m = 1; k.dim = .42; k.rooms = []

    # ---- materials: shorthand
    def keep(k, *names, **merge):
        """Uses these materials as they are (by default small painted parts move to the atlas, so that a building has few materials); name="other": replace."""
        [k.re.pop(n, 0) for n in names]; k.re.update(merge)

    def sweep(k, prof, path, *a, **kw):
        """The kit's sweep gives inside-out bodies for outlines that are counter-clockwise in (side, up): turn them."""
        ar = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(prof, list(prof[1:]) + [prof[0]])); super().sweep(list(prof)[::-1] if ar > 0 else prof, path, *a, **kw)

    def cyl(k, *a, **kw): t, k._t = k._t, -1; super().cyl(*a, **kw); k._t = t
    def tube(k, *a, **kw): t, k._t = k._t, -1; super().tube(*a, **kw); k._t = t
    def lathe(k, prof, *a, **kw): t, m, k._t, k._m = k._t, k._m, 1, len(prof) - 1; super().lathe(prof, *a, **kw); k._t, k._m = t, m

    def add(k, verts, faces, mat, uv=None, smooth=False):
        """Also keeps a shading tag per face (round parts stay smooth although they have few sides) and moves the second side of thin two-sided sheets back by 1.5 mm."""
        seen = set(); dup = []
        for i, f in enumerate(faces): q = tuple(sorted(f)); dup.append(i) if q in seen else seen.add(q)
        glass = mat in k.M and k.M[mat].get("kind") == "glass_clear" and uv is None
        if glass: dup = list(range(len(faces), 2 * len(faces))); faces = [tuple(f) for f in faces] + [tuple(f)[::-1] for f in faces]     # one pane per side: whoever looks sees exactly one layer
        if dup:
            verts = [Vector(v) for v in verts]; faces = [tuple(f) for f in faces]; N = {}; back = set(dup); tris = []
            for i in dup:
                n = geometry.normal([verts[j] for j in faces[i]])
                for j in faces[i]: N[j] = N.get(j, Vector((0, 0, 0))) + n
            idx = {j: len(verts) + q for q, j in enumerate(N)}; twin = {tuple(sorted(faces[i])) for i in dup}; verts = verts + [verts[j] + (n.normalized() if n.length > .1 else n) * .003 for j, n in N.items()]
            for i, f in enumerate(faces):
                if tuple(sorted(f)) not in twin or uv is not None: tris.append(tuple(idx[j] for j in f) if i in back else f); continue
                s_ = f.index(min(f)); f = f[s_:] + f[:s_]; T_ = [(f[0], f[q], f[q + 1]) for q in range(1, len(f) - 1)]; tris += [tuple(idx[j] for j in t) for t in T_] if i in back else T_   # same diagonals on both sides
            faces = tris
        n0 = len(k.f); k._add(verts, faces, mat, uv, smooth); m = len(k.f) - n0; k.tg += [0] * m if not smooth or not k._t else [-1] * m if k._t < 0 else [i % k._m + 1 for i in range(m)]

    def _object(k, name, pick):
        """Like the kit's, but edges between two faces of one round part are never sharp."""
        idx = [i for i in range(len(k.f)) if pick(k.M[k.names[k.m[i]]].get("kind", "surface"))]
        if not idx: return None
        import bmesh
        used = sorted({j for i in idx for j in k.f[i]}); new = {j: i for i, j in enumerate(used)}; ms = sorted({k.m[i] for i in idx}); me = bpy.data.meshes.new(name)
        me.from_pydata([k.v[j][:] for j in used], [], [[new[j] for j in k.f[i]] for i in idx]); [me.materials.append(k._mat(k.names[q])) for q in ms]; me.polygons.foreach_set("material_index", [ms.index(k.m[i]) for i in idx])
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for i in idx for p in k.uv[i] for c in p]); me.polygons.foreach_set("use_smooth", [True] * len(idx)); a = me.attributes.new("tag", "INT", "FACE"); a.data.foreach_set("value", [k.tg[i] for i in idx]); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0002); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        L = bm.faces.layers.int.get("tag"); lim = math.radians(32)
        for e in bm.edges:
            F = e.link_faces
            if len(F) == 2: t = F[0][L]; e.smooth = (t != 0 and t == F[1][L]) or F[0].normal.angle(F[1].normal, 0) < lim
            else: e.smooth = False
        bm.faces.layers.int.remove(L); bm.to_mesh(me); bm.free(); me.validate(clean_customdata=False)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

    def _add(k, verts, faces, mat, uv=None, smooth=False):
        mat = k.re.get(mat, mat)
        if mat[0] == "@": u = PRINT["c_" + mat[1:]]; c = ((u[0] + u[2]) / 2, (u[1] + u[3]) / 2); return super().add(verts, faces, "Svc_Atlas", [[c] * len(f) for f in faces], smooth)
        if mat[0] == "#":
            u = PRINT[mat[1:]]; P = np.array([tuple(p) for p in verts]); lo, hi = P.min(0), P.max(0); sz = np.maximum(hi - lo, 1e-4); a = 1 if sz[1] >= sz[0] else 0; b = 2 if sz[2] > .12 * max(sz[0], sz[1]) or sz[2] > min(sz[0], sz[1]) else 1 - a
            q = lambda i: (u[0] + (u[2] - u[0]) * (P[i, a] - lo[a]) / sz[a], u[1] + (u[3] - u[1]) * (P[i, b] - lo[b]) / sz[b]); return super().add(verts, faces, "Svc_Atlas", [[q(i) for i in f] for f in faces], smooth)
        return super().add(verts, faces, mat, uv, smooth)

    def cuv(k, name, lit=False, crop=(0, 0, 1, 1)): u = (LIT if lit else PRINT)[name]; w, h = u[2] - u[0], u[3] - u[1]; a, b, c, d = u[0] + w * crop[0], u[1] + h * crop[1], u[0] + w * crop[2], u[1] + h * crop[3]; return [(a, b), (c, b), (c, d), (a, d)]

    def pic(k, name, w, h, loc, yaw=0, lit=False, pitch=0, back=None, thick=0, edge="@dark", crop=(0, 0, 1, 1)):
        """A picture from the atlas, centre at loc, looking along yaw."""
        with k.at(loc, yaw, pitch):
            if thick: k.box((thick, w, h), (-thick / 2 - .001, 0, 0), edge)
            Kit_add(k, [(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)], [(0, 1, 2, 3)], "Svc_Lit" if lit else "Svc_Atlas", [k.cuv(name, lit, crop)])
            if back: b = back if isinstance(back, str) else name; x = -thick - .002; Kit_add(k, [(x, w / 2, -h / 2), (x, -w / 2, -h / 2), (x, -w / 2, h / 2), (x, w / 2, h / 2)], [(0, 1, 2, 3)], "Svc_Lit" if lit else "Svc_Atlas", [k.cuv(b, lit, crop)])

    def light(k, kind, loc, lumens=600, *a, **kw):
        """Lumens in the lists below were chosen for bright pictures; the town is exposed for EV 2 at night (27 lux on white = white), so they are scaled here (k.dim, per building: white rooms need less)."""
        super().light(kind, loc, round(lumens * k.dim), *a, **kw)

    def flat(k, name, w, d, loc, yaw=0, lit=False):
        """A picture lying on the floor or a table (its top points to -X, readable from +X)."""
        if name in ("mat", "rug"): loc = (loc[0], loc[1], loc[2] + .008); k.box((d - .01, w - .01, .012), (loc[0], loc[1], loc[2] - .0075), "@dark" if name == "mat" else "@navy", yaw=yaw)
        with k.at(loc, yaw): Kit_add(k, [(d / 2, -w / 2, 0), (d / 2, w / 2, 0), (-d / 2, w / 2, 0), (-d / 2, -w / 2, 0)], [(0, 1, 2, 3)], "Svc_Lit" if lit else "Svc_Atlas", [k.cuv(name, lit)])

    def pbox(k, name, size, loc, side="light", yaw=0, back=False, bottom=False):
        """Box with a printed front (+X); sides in one flat colour."""
        x, y, z = (s / 2 for s in size)
        with k.at(loc, yaw):
            k.box(size, (0, 0, 0), "@" + side, faces="ZyY" + ("" if back else "x") + ("z" if bottom else "")); Kit_add(k, [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)], [(0, 1, 2, 3)], "Svc_Atlas", [k.cuv(name)])
            if back: Kit_add(k, [(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)], [(0, 1, 2, 3)], "Svc_Atlas", [k.cuv(name)])

    def can(k, name, r, h, loc, yaw=0, seg=9, top="silver", neck=None):
        """Tin or bottle with a printed label wrapped around."""
        u = PRINT[name]
        with k.at(loc, yaw):
            A = [2 * pi * i / seg for i in range(seg + 1)]; V = [(r * cos(a), r * sin(a), z) for a in A for z in (0, h)]
            Kit_add(k, V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(seg)], "Svc_Atlas", [[(u[0] + (u[2] - u[0]) * t, v) for t, v in ((i / seg, u[1]), ((i + 1) / seg, u[1]), ((i + 1) / seg, u[3]), (i / seg, u[3]))] for i in range(seg)], True)
            if neck: H, cap = neck; k.lathe([(r, h), (r * .92, h + H * .15), (r * .38, h + H * .55), (r * .36, h + H)] if not k.lean else [(r, h), (r * .36, h + H * .55), (r * .36, h + H + .02)], (0, 0, 0), "@" + top, seg); not k.lean and k.cyl(r * .42, .02, (0, 0, h + H), "@" + cap, 6)
            elif top: k.add([(r * cos(a), r * sin(a), h) for a in A[:-1]], [tuple(range(seg))], "@" + top)

    # ---- letters
    def _glyphs(k, txt, h, font, spacing=1.0, res=3):
        kx = 1.32
        if font == "script":
            c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "2D"; c.fill_mode = "FRONT"
            for q in SCRIPT[txt]: s_ = c.splines.new("POLY"); s_.points.add(len(q) - 1); s_.points.foreach_set("co", [v for x, y in q for v in (x, y, 0, 1)]); s_.use_cyclic_u = True
        else:
            n, kx, bold, sp = FONTS[font]; c = bpy.data.curves.new("t", "FONT"); c.body = txt; c.font = bpy.data.fonts.load(FNT + n + ".ttf", check_existing=True); c.size = 1; c.offset = bold; c.resolution_u = res; c.align_x = "CENTER"; c.space_character = spacing * sp; c.fill_mode = "FRONT"
        o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); V = [(v.co[0] * kx, v.co[1]) for v in m.vertices]; F_ = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
        W = {}; idx = {}                                                                 # weld by position: the fill gives loose points sometimes
        for i, p in enumerate(V): idx[i] = W.setdefault((round(p[0], 5), round(p[1], 5)), len(W))
        P = np.array(list(W)); F_ = [tuple(idx[i] for i in f) for f in F_]; F_ = [f for f in F_ if len(set(f)) == len(f)]; lo, hi = P.min(0), P.max(0); s = h / (hi[1] - lo[1]); P = (P - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]) * s
        A = lambda f: sum(P[f[i - 1]][0] * P[f[i]][1] - P[f[i]][0] * P[f[i - 1]][1] for i in range(len(f))); F_ = [f if A(f) > 0 else f[::-1] for f in F_]
        ed = {(f[i - 1], f[i]) for f in F_ for i in range(len(f))}; return P, F_, [e_ for e_ in ed if (e_[1], e_[0]) not in ed]

    def letters(k, txt, h, loc, yaw=0, face="Lamp_Warm", side="Trim_White", depth=.12, font="wide", spacing=1.0, neon=None, tube=.016, width=None, res=3, stand=0.0, pitch=0, back=False):
        """3D letters, centre at loc (the wall), h = height of the drawing. face: material of the front; neon: material of tubes along the outline. Returns the width."""
        P, F_, E = k._glyphs(txt, h, font, spacing, res); w = float(P[:, 0].max() - P[:, 0].min())
        if width and w > width: s = width / w; P = P * s; w = width
        with k.at(loc, yaw, pitch):
            x0, x1 = stand, stand + depth
            if face: k.add([(x1, float(a), float(b)) for a, b in P], F_, face)
            if back: k.add([(x0, float(a), float(b)) for a, b in P], [f[::-1] for f in F_], side or face)
            if side and depth: n = len(P); k.add([(x0, float(a), float(b)) for a, b in P] + [(x1, float(a), float(b)) for a, b in P], [(a, b, n + b, n + a) for a, b in E], side)
            if neon:
                nx = dict(E); used = set()
                for a0 in list(nx):
                    if a0 in used: continue
                    L = [a0]; used.add(a0); a = nx[a0]
                    while a not in used and a in nx: L.append(a); used.add(a); a = nx[a]
                    Q = [tuple(P[i]) for i in L]; R = [Q[0]]
                    for q in Q[1:]:
                        if math.dist(q, R[-1]) > h * .035: R.append(q)
                    if len(R) > 3 and math.dist(R[0], R[-1]) < h * .03: R.pop()
                    if len(R) > 3: k.tube([(x1 + .02, a, b) for a, b in inset(R, h * .022)], tube, neon, 5, closed=True)
        return w

    # ---- walls and openings (functions for k.wall: local x along the wall, y into it)
    def o(k, kind, **kw):
        f = getattr(k, "o_" + kind) if hasattr(k, "o_" + kind) else getattr(k, "_" + kind); return lambda w, h, t: f(w, h, t, **kw)

    def o_frame(k, w, h, t, frame="Trim_White", fw=.07, y=None, transom=None, glass="Glass_Store", d=.09):
        """Open doorway with a frame; transom: height of the clear opening below a fan light."""
        y = min(t * .5, .15) if y is None else y
        for x in (fw / 2, w - fw / 2): k.box((fw, d, h), (x, y, h / 2), frame, bevel=.008)
        k.box((w - 2 * fw, d, fw), (w / 2, y, h - fw / 2), frame)
        if transom: k.box((w - 2 * fw, d, fw), (w / 2, y, transom + fw / 2), frame); k.quad((fw, y, transom + fw), (w - fw, y, transom + fw), (w - fw, y, h - fw), (fw, y, h - fw), glass)

    def o_steel(k, w, h, t, mat="Metal_Grey", frame="Metal_Dark", vent=False, lamp=True, sign=None, win=False):
        """Back door of steel."""
        y = min(.1, t * .5)
        for x in (.03, w - .03): k.box((.06, .12, h), (x, y, h / 2), frame)
        k.box((w, .12, .06), (w / 2, y, h - .03), frame); k.box((w - .13, .05, h - .08), (w / 2, y + .02, h / 2 - .02), mat); k.box((w - .2, .012, .3), (w / 2, y - .01, .22), "Trim_Aluminium")
        for z in (.35, h / 2, h - .4): k.cyl(.014, .12, (.07, y - .015, z), "Trim_Aluminium", 6)
        k.box((.05, .03, .16), (w - .16, y - .02, 1.02), "Trim_Aluminium"); k.tube([(w - .16, y - .05, 1.05), (w - .28, y - .05, 1.05)], .011, "Trim_Aluminium", 6)
        if vent: [k.box((w * .55, .02, .03), (w / 2, y - .012, h - .75 + i * .055), frame) for i in range(7)]
        if win: k.quad((w * .3, y - .008, h - .95), (w * .7, y - .008, h - .95), (w * .7, y - .008, h - .45), (w * .3, y - .008, h - .45), "Glass_Window")
        if sign:
            with k.at((w / 2, y - .008, 1.62), -90): k.pic(sign, .36, .16, (0, 0, 0))
        if lamp:
            with k.at((w / 2, 0, h + .28), -90): k.bulkhead()

    def o_roller(k, w, h, t, mat="Metal_Grey", open=1.0, y=None, box=True, guide="Metal_Dark", graffiti=None):
        """Roller door; open 0..1. The coil box sits inside above the opening."""
        y = t * .75 if y is None else y; zb = h * open
        for x in (.05, w - .05): k.box((.1, .09, h), (x, y, h / 2), guide)
        if box: k.cyl(.2, w + .1, (w / 2, t + .24, h + .16), mat, 14, axis="x"); [k.box((.05, .5, .5), (x, t + .24, h + .16), guide) for x in (-.03, w + .03)]
        if open < .97:
            n = max(1, int((h - zb) / .1)); V, F = [], []
            for i in range(n + 1): z = zb + (h - zb) * i / n; V += [(.08, y, z), (w - .08, y, z), (.08, y - .022, z + .05 * (i < n)), (w - .08, y - .022, z + .05 * (i < n))]
            for i in range(n): b = 4 * i; F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
            k.add(V, F, mat); k.quad((w - .08, y + .012, zb), (.08, y + .012, zb), (.08, y + .012, h), (w - .08, y + .012, h), mat); k.box((w - .12, .06, .1), (w / 2, y - .01, zb + .03), guide)

    def o_sash(k, w, h, t, frame="Metal_Dark", glass="Glass_Window", cols=4, rows=4, tilt=1, sill=True):
        """Old steel factory window with small panes; tilt: number of open middle panes."""
        y = min(t * .5, .12); k.o_frame(w, h, t, frame, .05, y)
        for i in range(1, cols): k.box((.025, .035, h - .1), (w * i / cols, y, h / 2), frame)
        for i in range(1, rows): k.box((w - .1, .035, .025), (w / 2, y, h * i / rows), frame)
        k.quad((.05, y, .05), (w - .05, y, .05), (w - .05, y, h - .05), (.05, y, h - .05), glass); k.box((w, .09, .05), (w / 2, y, .025), frame)
        if tilt and rows > 2:
            pw, ph = w * 2 / cols if cols > 3 else w / cols, h / rows
            with k.at((w / 2, y - .06, h * (rows // 2 + .5) / rows), 0, 0, -24): k.box((pw, .03, .04), (0, 0, ph / 2), frame); k.box((pw, .03, .04), (0, 0, -ph / 2), frame); [k.box((.03, .03, ph), (s * pw / 2, 0, 0), frame) for s in (-1, 1)]; k.quad((-pw / 2, 0, -ph / 2), (pw / 2, 0, -ph / 2), (pw / 2, 0, ph / 2), (-pw / 2, 0, ph / 2), glass)
        if sill: k.box((w + .14, y + .1, .07), (w / 2, y / 2 - .05, -.035), "Concrete_White", bevel=.01)

    def o_louvre(k, w, h, t, mat="Metal_Grey", n=None):
        k.o_frame(w, h, t, mat, .05, .05); n = n or int(h / .09); k.quad((0, .12, 0), (w, .12, 0), (w, .12, h), (0, .12, h), "@black"); k.box((w, .1, .05), (w / 2, .05, .025), mat)
        for i in range(n):
            with k.at((w / 2, .06, .08 + (h - .13) * i / n), 0, 0, 38): k.box((w - .08, .1, .008), (0, 0, 0), mat)

    def o_hung(k, w, h, t, frame="Trim_White", glass="Glass_Window", blind=0.0, ac=False, curtain=None, bars=None):
        """Double hung flat window with blind, window AC or curtains."""
        y = min(t * .55, .14); k._win(w, h, t, frame, glass, 1, 2, True, .06)
        k.box((w - .12, .06, .05), (w / 2, y - .02, h * .5), frame)
        if blind: k.box((w - .13, .02, h * blind), (w / 2, y - .012, h - .06 - h * blind / 2), "@offwhite"); k.box((w - .13, .03, .03), (w / 2, y - .015, h - .06 - h * blind), "@light")
        if ac: k.ac_window((w / 2, y - .12, .27))
        if bars: [k.tube([(w * (i + .5) / 7, -.04, -.02), (w * (i + .5) / 7, -.04, h + .02)], .009, bars, 5) for i in range(7)]; [k.box((w + .1, .012, .03), (w / 2, -.04, z), bars) for z in (.08, h * .5, h - .08)]

    def face(k, a, b, z=0):
        """Local frame on the wall a -> b: x along it, -y outside, z up."""
        return k.at((a[0], a[1], z), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))

    def plinth(k, a, b, h=.35, d=.05, mat="Concrete_Wall", gaps=(), z=0):
        L = math.dist(a, b); u = 0
        with k.face(a, b, z):
            for g0, g1 in sorted(gaps) + [(L, L)]:
                if g0 - u > .05: k.box((g0 - u, d + .02, h), ((u + g0) / 2, -d / 2 + .01, h / 2), mat, bevel=.012)
                u = g1

    # ---- lamps
    def bulkhead(k, loc=(0, 0, 0), yaw=0, lamp="Lamp_Warm"):
        with k.at(loc, yaw): k.box((.05, .24, .15), (.025, 0, 0), "Metal_Dark", bevel=.01); k.box((.07, .17, .09), (.085, 0, 0), lamp, bevel=.02); [k.box((.012, .2, .012), (.125, 0, z), "Metal_Dark") for z in (-.03, .03)]

    def goose(k, loc, yaw=0, out=.65, mat="Metal_Dark", lamp="Lamp_Warm", r=.2, light=0, color="ffd49a"):
        """Swan neck barn lamp above a sign."""
        with k.at(loc, yaw):
            k.cyl(.06, .03, (.015, 0, 0), mat, 10, axis="x"); q = [(0, 0, 0), (.12, 0, .12), (.3, 0, .24), (out * .72, 0, .22), (out * .93, 0, .1), (out, 0, -.03)]; k.tube(q, .014, mat, 7)
            k.lathe([(r, -.2), (r * .97, -.17), (r * .72, -.09), (r * .3, -.045), (.045, 0), (.04, .05), (0, .055)], (out, 0, 0), mat, 18); k.cyl(r * .55, .02, (out, 0, -.15), lamp, 12); k.lathe([(r * .26, -.056), (r * .67, -.102), (r * .93, -.172), (r, -.2)], (out, 0, 0), "@offwhite", 18)
            if light: k.light("spot", (out, 0, -.2), light, color, 6, 62, (-.25, 0, -1), flicker=0)

    def sconce(k, loc, yaw=0, mat="Trim_Brass", lamp="Lamp_Warm", h=.42):
        """Up and down wall lamp, half round."""
        with k.at(loc, yaw): k.cyl(.09, h, (.02, 0, -h / 2), mat, 12, arc=(-90, 90)); k.cyl(.075, .012, (.02, 0, h / 2), lamp, 12, arc=(-90, 90)); k.cyl(.075, .012, (.02, 0, -h / 2 - .012), lamp, 12, arc=(-90, 90)); k.box((.02, .13, h * .6), (.01, 0, 0), mat)

    def tube_light(k, L, loc, yaw=0, chain=0, lamp="Lamp_Inside", mat="Metal_White", light=0, color="fff0dc", n=2, radius=9):
        """Fluorescent batten under a ceiling, along local Y. chain: hanging length."""
        with k.at(loc, yaw):
            k.box((.22, L, .035), (0, 0, -.018), mat); k.box((.09, L, .05), (0, 0, -.055), mat); [k.cyl(.019, L - .1, (x, 0, -.075), lamp, 6, axis="y") for x in ((-.07, .07) if n == 2 else (0,))]
            if chain: [k.tube([(0, y, 0), (0, y, chain)], .005, "Metal_Dark", 4) for y in (-L * .38, L * .38)]
            if light: k.light("rect", (0, 0, -.12), light, color, radius, 80, (0, 0, -1), (.25, L), night=False)

    def panel_light(k, w, d, loc, light=0, color="fff4e4", lamp="Lamp_Inside", frame="Trim_White", radius=9, drop=.0):
        x, y, z = loc; k.box((w + .05, d + .05, .03), (x, y, z - .01), frame); k.quad((x - w / 2, y + d / 2, z - .028), (x + w / 2, y + d / 2, z - .028), (x + w / 2, y - d / 2, z - .028), (x - w / 2, y - d / 2, z - .028), lamp)
        if light: k.light("rect", (x, y, z - .08), light, color, radius, 80, (0, 0, -1), (w, d), night=False)

    def pendant(k, loc, drop=1.0, r=.2, mat="Trim_Brass", shape="dome", lamp="Lamp_Inside", light=0, color="ffd9a0", radius=5, inner="@ivory"):
        """Hangs from loc."""
        with k.at(loc):
            k.cyl(.05, .025, (0, 0, -.025), mat, 10); k.tube([(0, 0, -.02), (0, 0, -drop)], .006, "@black", 5)
            if shape == "dome": P = [(r, -drop - r * .75), (r * .96, -drop - r * .55), (r * .74, -drop - r * .2), (r * .35, -drop + r * .05), (.03, -drop + r * .15)]; k.lathe(P, (0, 0, 0), mat, 18); k.lathe([(a * .97 if i else a, b - .004 * (i > 0)) for i, (a, b) in enumerate(P)][::-1], (0, 0, 0), inner, 18); k.lathe([(0, -.05), (.035, -.035), (.045, 0), (.03, .04), (0, .05)], (0, 0, -drop - r * .45), lamp, 10)
            elif shape == "globe": k.lathe([(0, -r), (r * .5, -r * .87), (r * .87, -r * .5), (r, 0), (r * .87, r * .5), (r * .5, r * .87), (.03, r)], (0, 0, -drop - r), lamp, 16); k.cyl(.05, .05, (0, 0, -drop), mat, 10)
            elif shape == "disc": k.lathe([(r, -drop - .05), (r, -drop - .02), (.05, -drop + .05)], (0, 0, 0), mat, 20); k.cyl(r * .93, .012, (0, 0, -drop - .055), lamp, 20)
            elif shape == "cone": k.lathe([(r, -drop - r * 1.3), (.05, -drop), (0, -drop + .02)], (0, 0, 0), mat, 16); k.lathe([(.05, -drop - .005), (r, -drop - r * 1.3)], (0, 0, 0), inner, 16); k.cyl(.05, .05, (0, 0, -drop - r * .9), lamp, 10)
            if light: k.light("spot" if shape in ("dome", "cone") else "point", (0, 0, -drop - r - .08), light, color, radius, 70, night=False)

    # ---- pipes, meters, equipment on walls
    def downpipe(k, x, y, z0, z1, yaw=0, mat="Metal_White", r=.05, shoe=True):
        """Rain pipe on a wall; yaw = direction away from the wall."""
        with k.at((x, y, 0), yaw):
            d = r + .035; k.box((.2, .26, .24), (.1, 0, z1 + .06), mat, bevel=.015); q = [(d, 0, z1), (d, 0, z0 + .16)] + ([(d + .05, 0, z0 + .08), (d + .2, 0, z0 + .05)] if shoe else [(d, 0, z0)]); k.tube(q, r, mat, 10)
            for i in range(max(2, int((z1 - z0) / 1.6))): z = z0 + .45 + i * 1.6; k.box((d + r, r * 2 + .05, .035), ((d + r) / 2, 0, z), mat)

    def conduit(k, path, r=.014, mat="Metal_Grey"): k.tube(path, r, mat, 6)

    def meters(k, loc, yaw=0, n=3, up=2.2):
        """Row of electric meters with conduits going up."""
        with k.at(loc, yaw):
            k.box((.1, n * .34 + .3, .16), (.06, 0, .62), "Metal_Grey", bevel=.01); k.box((.16, .4, .6), (.09, n * .17 + .42, .2), "Metal_Grey", bevel=.015); k.box((.012, .06, .12), (.176, n * .17 + .3, .2), "Trim_Black")
            for i in range(n): y = (i - (n - 1) / 2) * .34; k.box((.12, .26, .42), (.07, y, .26), "Metal_Grey", bevel=.012); k.cyl(.1, .1, (.18, y, .32), "@light", 14, axis="x"); k.cyl(.08, .03, (.24, y, .32), "@white", 14, axis="x"); k.box((.008, .1, .04), (.257, y, .335), "@black"); k.tube([(.07, y, .05), (.07, y, -.5)], .02, "Metal_Grey", 6)
            k.tube([(.07, 0, .7), (.07, 0, up)], .035, "Metal_Grey", 8); k.pic("n_danger", .14, .17, (.176, n * .17 + .46, .24))

    def gasmeter(k, loc, yaw=0):
        with k.at(loc, yaw): k.box((.18, .36, .3), (.2, 0, .55), "@grey", bevel=.04); k.cyl(.07, .08, (.31, 0, .57), "@light", 12, axis="x"); k.tube([(.2, -.12, 0), (.2, -.12, .85), (.2, -.12, .7)], .02, "@amber", 6); k.tube([(.2, -.12, .78), (.2, .12, .78), (.2, .12, .68)], .02, "@amber", 6); k.tube([(.2, .12, .74), (.02, .12, .74)], .02, "@amber", 6); k.cyl(.075, .05, (.2, -.12, .25), "@steel", 10)

    def ac_split(k, loc, yaw=0, bracket=True, size=(.32, .85, .6)):
        """Outdoor unit; loc = wall point at its lower edge (or floor point)."""
        d, w, h = size
        with k.at(loc, yaw):
            x = .1 + d / 2; k.box((d, w, h), (x, 0, h / 2 + .05), "@offwhite", bevel=.018); f = .1 + d
            k.cyl(h * .4, .012, (f + .002, -w * .12, h / 2 + .05), "@dark", 20, axis="x"); [k.lathe([(r_, -.006), (r_ + .012, 0), (r_, .006)], (0, 0, 0), "@light", 16) for r_ in ()]
            for r_ in (.12, .22, .32, .41): q = [(f + .018, -w * .12 + h * r_ * cos(a), h / 2 + .05 + h * r_ * sin(a)) for a in np.linspace(0, 2 * pi, 17)[:-1]]; k.tube(q, .004, "@light", 4, True)
            for a in range(6): k.box((.006, .012, h * .8), (f + .012, -w * .12, h / 2 + .05), "@light") if a == 0 else None
            for i in range(3):
                with k.at((f + .008, -w * .12, h / 2 + .05), 0, 0, i * 60): k.box((.004, .06, h * .7), (0, 0, 0), "@steel")
            [k.box((.01, w * .16, .012), (f + .002, w * .38, h * .3 + i * .05), "@light") for i in range(6)]
            if bracket: [k.box((d + .12, .035, .035), (x - .06, s * w * .35, .03), "Metal_Grey") for s in (-1, 1)]; [k.tube([(.01, s * w * .35, -.25), (d + .02, s * w * .35, .02)], .012, "Metal_Grey", 5) for s in (-1, 1)]
            else: [k.box((d, .06, .05), (x, s * w * .35, .025), "@dark") for s in (-1, 1)]
            k.tube([(.12 + d * .5, w / 2, .2), (.12 + d * .5, w / 2 + .07, .22), (.03, w / 2 + .09, .3), (.03, w / 2 + .09, .75)], .018, "@offwhite", 6)

    def ac_window(k, loc):
        """Window AC box (local frame of an opening: -y is outside)."""
        x, y, z = loc; k.box((.6, .5, .38), (x, y - .1, z), "@offwhite", bevel=.015); [k.box((.52, .01, .012), (x, y - .356, z - .13 + i * .035), "@steel") for i in range(8)]; [k.box((.01, .3, .012), (x + s * .304, y - .15, z - .1 + i * .04), "@steel") for i in range(5) for s in (-1, 1)]

    def cctv(k, loc, yaw=0, tilt=22):
        with k.at(loc, yaw):
            k.cyl(.05, .03, (.015, 0, 0), "@offwhite", 10, axis="x"); k.tube([(.03, 0, 0), (.16, 0, 0), (.2, 0, .05)], .014, "@offwhite", 6)
            with k.at((.24, 0, .1), 25, tilt): k.box((.26, .09, .085), (0, 0, 0), "@offwhite", bevel=.012); k.box((.3, .11, .012), (.015, 0, .052), "@offwhite"); k.cyl(.03, .01, (.133, 0, 0), "@black", 10, axis="x")

    def ladder(k, x, y, z0, z1, yaw=0, cage=True, mat="Metal_Grey"):
        with k.at((x, y, 0), yaw):
            for s in (-1, 1): k.tube([(.2, s * .22, z0), (.2, s * .22, z1 + 1.0), (-.25, s * .22, z1 + 1.0), (-.25, s * .22, z1)], .018, mat, 6); [k.box((.2, .04, .03), (.1, s * .22, z), mat) for z in np.arange(z0 + .6, z1, 1.8)]
            for z in np.arange(z0 + .3, z1 + .3, .3): k.cyl(.011, .44, (.2, 0, z), mat, 5, axis="y")
            if cage and z1 - z0 > 3.4:
                A = np.linspace(-100, 100, 9); hoop = lambda z: [(.2 + .36 + .36 * cos(math.radians(a)), .36 * sin(math.radians(a)), z) for a in A]
                for z in np.arange(z0 + 2.3, z1 + 1.0, .9): k.tube([(.2, -.22, z)] + hoop(z) + [(.2, .22, z)], .011, mat, 4)
                for a in (-70, -35, 0, 35, 70): k.tube([(.56 + .36 * cos(math.radians(a)), .36 * sin(math.radians(a)), z) for z in (z0 + 2.3, z1 + .95)], .009, mat, 4)

    def cable(k, a, b, sag=.3, r=.012, mat="@black", n=9): a, b = Vector(a), Vector(b); k.tube([a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, mat, 5)

    def bollard(k, x, y, h=.95, mat="Metal_Yellow", r=.09): k.lathe([(r, 0), (r, h - .05), (r * .8, h - .015), (r * .4, h), (0, h + .003)], (x, y, 0), mat, 14); k.cyl(r + .004, .1, (x, y, h * .72), "@black", 14, caps=False)

    def bin(k, loc, yaw=0, col="forest", lid="black"):
        """Wheelie bin."""
        with k.at(loc, yaw):
            k.add([(x * a, y * a, z) for z, a in ((.08, .8), (.98, 1)) for x, y in ((-.29, -.27), (.29, -.27), (.29, .27), (-.29, .27))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)], "@" + col); k.box((.66, .6, .05), (.01, 0, 1.005), "@" + lid, bevel=.015); k.box((.5, .5, .04), (0, 0, 1.045), "@" + lid, bevel=.015); k.tube([(-.36, -.22, .98), (-.36, .22, .98)], .016, "@" + lid, 6); [k.cyl(.1, .05, (-.24, s * .27, .1), "@black", 12, axis="y") for s in (-1, 1)]

    def carton(k, loc, s=(.4, .5, .35), yaw=0, col="kraft"): x, y, z = loc; k.box(s, (x, y, z + s[2] / 2), "@" + col, yaw=yaw); k.box((s[0] + .004, .05, s[2] + .004), (x, y, z + s[2] / 2), "@tan", yaw=yaw)

    def crate(k, loc, yaw=0, s=(.4, .6, .3), col="@blue", fill=None):
        """Plastic crate, open at the top; fill: list of colours for round fruit."""
        with k.at(loc, yaw):
            x, y, z = s; t = .02; k.box((x, y, t), (0, 0, t / 2 + .005), col)
            for h0, h1 in ((0.0, z * .42), (z * .55, z)): zc, hh = (h0 + h1) / 2, h1 - h0; [k.box((x, t, hh), (0, q * (y - t) / 2, zc), col) for q in (-1, 1)]; [k.box((t, y, hh), (q * (x - t) / 2, 0, zc), col) for q in (-1, 1)]
            [k.box((.03, .03, z), (a * (x - .02) / 2, b * (y - .02) / 2, z / 2), col) for a in (-1, 1) for b in (-1, 1)]
            if fill: k.box((x - .05, y - .05, .01), (0, 0, z * .6), "@" + fill[0]); k.fruit(x - .06, y - .06, z * .72, fill)

    def fruit(k, x, y, z, cols, r=.042, top=.05):
        r = r * 1.32 if k.lean else r; n, m = max(1, int(x / (r * 2.02))), max(1, int(y / (r * 2.02)))
        for i in range(n):
            for j in range(m):
                q = k.rng.uniform(.88, 1.05) * r; X, Y = (i + .5) / n * x - x / 2 + k.rng.uniform(-.008, .008), (j + .5) / m * y - y / 2 + k.rng.uniform(-.008, .008); zz = z + top * (1 - abs(2 * X / x)**2) * (1 - abs(2 * Y / y)**2) * k.rng.uniform(.7, 1.3)
                k.lathe([(q * .72, -q * .6), (q, 0), (q * .72, q * .66), (0, q * .95)] if not k.lean else [(q * .8, -q * .55), (q, q * .05), (q * .72, q * .66), (0, q * .92)], (X, Y, zz), "@" + k.rng.choice(cols), 6 if not k.lean else 8)

    def pallet(k, loc, yaw=0, load=None, h=1.1):
        with k.at(loc, yaw):
            [k.box((1.2, .12, .022), (0, y, .133), "Wood_Deck") for y in np.linspace(-.44, .44, 6)]; [k.box((.1, 1.0, .1), (x, 0, .07), "Wood_Deck") for x in (-.52, 0, .52)]
            if load == "boxes":
                for zi in range(int(h / .36)):
                    for i in range(3):
                        for j in range(2):
                            if zi == int(h / .36) - 1 and k.rng.random() < .35: continue
                            k.carton((-.39 + i * .39, -.24 + j * .48, .146 + zi * .36), (.37, .46, .35), k.rng.uniform(-3, 3), k.rng.choice(["kraft", "kraft", "tan", "bread"]))
            elif load == "sacks":
                for zi in range(int(h / .17)): [k.box((.56, .42, .17), (-.29 + i * .58, -.24 + j * .48, .23 + zi * .165), "@" + ("offwhite" if zi % 3 else "cream"), bevel=.06, yaw=k.rng.uniform(-4, 4)) for i in range(2) for j in range(2)]
            elif load == "wrapped": k.box((1.12, .92, h), (0, 0, .146 + h / 2), "@water", bevel=.03); [k.box((1.13, .93, .012), (0, 0, .3 + i * .22), "@light") for i in range(int(h / .23))]

    def interior(k, x0, x1, y0, y1, z1, z0=0, ev_day=7.5, ev_night=2.2, name="room"):
        """Box of a walk-in room for the exposure (goes to the JSON as "rooms": min, max in metres, EV100 by day and by night)."""
        k.rooms.append(dict(name=name, min=[x0, y0, z0], max=[x1, y1, z1], ev_day=ev_day, ev_night=ev_night))

    # ---- roofs
    def flat_roof(k, poly, z, par=.6, t=.25, wall="Stucco_White", floor="Roof_Gravel", cap="Concrete_White", over=.05, capt=.08, outer=False):
        """Roof floor at z with a parapet ring up to z + par on the outline poly (counter-clockwise) and a coping. outer: also its outside, when the walls end at z."""
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); P = list(poly) if a > 0 else list(poly)[::-1]; n = len(P); Q = inset(P, t); k.add([(*p, z) for p in Q], [tuple(range(n))], floor)
        if par: k.add([(*p, z) for p in Q] + [(*p, z + par) for p in Q], [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], wall)
        if outer: k.add([(*p, z) for p in P] + [(*p, z + par) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], wall)
        k.coping(P, z + par, t, cap, over, capt)

    def coping(k, P, z, t=.25, mat="Concrete_White", over=.05, h=.08):
        n = len(P); A, B = inset(P, -over), inset(P, t + over); k.add([(*p, z) for p in A] + [(*p, z + h * .8) for p in A] + [(*p, z + h) for p in inset(P, -over + .02)] + [(*p, z + h) for p in inset(P, t + over - .02)] + [(*p, z + h * .8) for p in B] + [(*p, z) for p in B], [(j * n + i, j * n + (i + 1) % n, ((j + 1) % 6) * n + (i + 1) % n, ((j + 1) % 6) * n + i) for j in range(6) for i in range(n)], mat)

    def band(k, P, z, h, d, mat, closed=True, chamfer=.0):
        """Projecting band around an outline (counter-clockwise): cornice, string course."""
        k.sweep([(0, 0), (d, chamfer), (d, h), (0, h)], [(*p, z) for p in P], mat, closed=closed)

    def rtu(k, loc, yaw=0, size=(2.2, 1.5, 1.2), duct=True, fans=2):
        """Packaged roof air conditioner on a kerb."""
        L, W, H = size
        with k.at(loc, yaw):
            k.box((L * .92, W * .9, .22), (0, 0, .11), "Metal_Dark"); k.box((L, W, H), (0, 0, .22 + H / 2), "Metal_Grey", bevel=.03); [k.box((.012, W + .012, H * .92), (x, 0, .22 + H / 2), "Metal_Dark") for x in (-L * .18, L * .2)]
            for i in range(9): [k.box((L * .24, .02, .03), (L * .36, s * (W / 2 + .008), .4 + i * (H - .3) / 9), "Metal_Dark") for s in (-1, 1)]
            for i in range(fans):
                x = -L * .34 + i * L * .36 if fans > 1 else 0; k.cyl(W * .27, .12, (x, 0, .22 + H), "Metal_Dark", 20); k.cyl(W * .23, .005, (x, 0, .345 + H), "@black", 18); k.cyl(.06, .02, (x, 0, .35 + H), "Metal_Grey", 8)
                for a in range(4):
                    with k.at((x, 0, .352 + H), a * 45): k.box((W * .5, .015, .008), (0, 0, 0), "Metal_Grey")
            [k.cyl(.015, .02, (L * .05, s * (W / 2 + .01), .5 + q), "Trim_Chrome", 6, axis="y") for s in (-1, 1) for q in (0, H * .5)]
            if duct: k.duct([(-L / 2, 0, .22 + H * .55), (-L / 2 - .5, 0, .22 + H * .55), (-L / 2 - .5, 0, .0)], .6, .55)

    def duct(k, path, w=.5, h=.4, mat="Metal_Brushed", seams=True):
        k.sweep([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], path, mat, up=(0, 1, 0) if abs(Vector(path[0]).z - Vector(path[-1]).z) > .1 and abs(path[0][1] - path[-1][1]) < .01 else (0, 0, 1))
        if seams:
            for a, b in zip(path, path[1:]):
                a, b = Vector(a), Vector(b); d = b - a; m = int(d.length / 1.2)
                for i in range(1, m + 1): p = a + d * i / (m + 1); ax = max(range(3), key=lambda q: abs(d[q])); s = [w + .03, w + .03, h + .03]; s[ax] = .025; ax != 2 and k.box((s[0], s[1], s[2]), tuple(p), mat)

    def spiral(k, path, r=.2, mat="Metal_Brushed"):
        k.tube(path, r, mat, 14)
        for a, b in zip(path, path[1:]):
            a, b = Vector(a), Vector(b); d = b - a; m = int(d.length / 1.1); q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            for i in range(m + 1): k.stack.append(k.stack[-1] @ Matrix.Translation(a + d * min(1, i / max(1, m))) @ q); k.lathe([(r + .001, -.02), (r + .014, 0), (r + .001, .02)], (0, 0, 0), mat, 14); k.stack.pop()

    def vent(k, loc, kind="mushroom", s=1.0, mat="Metal_Grey"):
        with k.at(loc, scale=s):
            if kind == "mushroom": k.cyl(.16, .35, (0, 0, 0), mat, 14); k.lathe([(.16, .3), (.3, .34), (.31, .4), (.2, .5), (0, .54)], (0, 0, 0), mat, 16)
            elif kind == "turbine":
                k.cyl(.2, .3, (0, 0, 0), mat, 14); k.cyl(.12, .42, (0, 0, .3), "@dark", 10); k.lathe([(.2, .72), (.12, .8), (0, .83)], (0, 0, 0), mat, 16); k.cyl(.22, .03, (0, 0, .3), mat, 16)
                for i in range(16):
                    a = 2 * pi * i / 16; k.add([(.2 * cos(a), .2 * sin(a), .33), (.2 * cos(a + .3), .2 * sin(a + .3), .33), (.33 * cos(a + .3), .33 * sin(a + .3), .52), (.31 * cos(a), .31 * sin(a), .52), (.2 * cos(a + .3), .2 * sin(a + .3), .72), (.2 * cos(a), .2 * sin(a), .72)], [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)], mat)
            elif kind == "goose": k.tube([(0, 0, 0), (0, 0, .5), (.06, 0, .66), (.2, 0, .72), (.34, 0, .66), (.38, 0, .5)], .09, mat, 10); k.cyl(.14, .05, (0, 0, 0), mat, 12)
            elif kind == "stack": k.cyl(.12, 1.6, (0, 0, 0), mat, 12); k.cyl(.17, .06, (0, 0, 0), mat, 12); k.lathe([(0, 1.69), (.24, 1.7), (.2, 1.72), (0, 1.84)], (0, 0, 0), mat, 12); [k.tube([(.11 * cos(a), .11 * sin(a), 1.55), (.18 * cos(a), .18 * sin(a), 1.72)], .008, mat, 4) for a in (0, 2.1, 4.2)]
            elif kind == "pipe": k.cyl(.05, .45, (0, 0, 0), "@offwhite", 10); k.cyl(.11, .03, (0, 0, 0), "@dark", 10)
            elif kind == "hood": k.box((.7, .7, .3), (0, 0, .15), mat); k.cyl(.36, .42, (0, 0, .3), mat, 18); k.cyl(.44, .05, (0, 0, .72), mat, 18); k.cyl(.3, .01, (0, 0, .775), "@black", 16)

    def hatch(k, loc, yaw=0):
        with k.at(loc, yaw): k.box((1.0, 1.2, .3), (0, 0, .15), "Metal_Grey"); k.box((1.1, 1.3, .06), (0, 0, .33), "Metal_Grey", bevel=.02); k.tube([(.56, -.2, .3), (.62, -.2, .3), (.62, .2, .3), (.56, .2, .3)], .012, "Metal_Dark", 5)

    def skylight(k, loc, w=1.2, L=2.4, yaw=0, glass="Glass_Window"):
        with k.at(loc, yaw): k.box((w, L, .25), (0, 0, .125), "Metal_White"); k.add([(-w / 2, -L / 2, .25), (w / 2, -L / 2, .25), (w / 2, L / 2, .25), (-w / 2, L / 2, .25), (0, -L / 2 + w * .3, .55), (0, L / 2 - w * .3, .55)], [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5)], glass); k.tube([(0, -L / 2 + w * .3, .56), (0, L / 2 - w * .3, .56)], .02, "Metal_White", 5); [k.tube([(s * w / 2, y, .26), (0, max(-L / 2 + w * .3, min(L / 2 - w * .3, y)), .56)], .014, "Metal_White", 4) for s in (-1, 1) for y in np.linspace(-L / 2, L / 2, 5)]

    def dish(k, loc, yaw=0, r=.45, tilt=35, mat="@offwhite"):
        with k.at(loc, yaw):
            k.tube([(0, 0, 0), (0, 0, .5 + r)], .03, "Metal_Grey", 7); k.cyl(.16, .02, (0, 0, 0), "Metal_Grey", 8)
            with k.at((.06, 0, .55 + r), 0, 90 - tilt): P = [(r * t, .28 * r * t * t) for t in (0.02, .3, .55, .8, 1)]; k.lathe([(a, b - (.012 if i < len(P) - 1 else 0)) for i, (a, b) in enumerate(P)], (0, 0, 0), mat, 20); k.lathe(P[::-1], (0, 0, 0), mat, 20); k.tube([(r * .5, 0, .05), (0, 0, r * .8)], .01, "Metal_Grey", 5); k.cyl(.035, .07, (0, 0, r * .75), "@dark", 8)

    def antenna(k, loc, h=4, kind="yagi", yaw=0):
        with k.at(loc, yaw):
            k.tube([(0, 0, 0), (0, 0, h)], .022, "Metal_Grey", 6); [k.tube([(0, 0, h * .7), (cos(a) * h * .3, sin(a) * h * .3, .02)], .004, "@dark", 4) for a in (0, 2.1, 4.2)]
            if kind == "yagi": k.tube([(-.5, 0, h - .15), (.6, 0, h - .15)], .01, "Trim_Aluminium", 5); [k.tube([(x, -l, h - .15), (x, l, h - .15)], .005, "Trim_Aluminium", 4) for x, l in zip(np.linspace(-.5, .6, 8), np.linspace(.42, .2, 8))]
            elif kind == "whip": k.tube([(0, 0, h), (0, 0, h + 1.6)], .008, "@offwhite", 5); k.cyl(.03, .25, (0, 0, h), "@offwhite", 7)

    def mast(k, loc, h=8, w=.5, mat="Metal_White", top=None):
        """Triangular lattice mast."""
        with k.at(loc):
            C = [(w * .58 * cos(a), w * .58 * sin(a)) for a in (0, 2.0944, 4.1888)]; n = int(h / .7); f = lambda z: 1 - .55 * z / h
            for c in C: k.tube([(c[0], c[1], 0), (c[0] * f(h), c[1] * f(h), h)], .024, mat, 6)
            for i in range(n):
                z0, z1 = h * i / n, h * (i + 1) / n
                for a in range(3): p, q = C[a], C[(a + 1) % 3]; k.tube([(p[0] * f(z0), p[1] * f(z0), z0), (q[0] * f(z1), q[1] * f(z1), z1)], .011, mat, 4); k.tube([(p[0] * f(z1), p[1] * f(z1), z1), (q[0] * f(z1), q[1] * f(z1), z1)], .011, mat, 4)
            k.lathe([(0, h + .02), (.05, h + .03), (.06, h + .12), (.03, h + .18), (0, h + .19)], (0, 0, 0), "Neon_Red", 8)

    def tank(k, loc, r=.9, h=1.7, legs=.9, mat="Metal_Rust"):
        with k.at(loc): [k.box((.09, .09, legs), (s * r * .62, q * r * .62, legs / 2), "Metal_Dark") for s in (-1, 1) for q in (-1, 1)]; k.box((r * 1.7, r * 1.7, .08), (0, 0, legs), "Metal_Dark"); k.cyl(r, h, (0, 0, legs + .04), mat, 24); k.lathe([(r + .04, legs + h), (r + .04, legs + h + .05), (.1, legs + h + .35), (0, legs + h + .36)], (0, 0, 0), mat, 24); [k.lathe([(r, z - .02), (r + .02, z), (r, z + .02)], (0, 0, 0), "Metal_Dark", 24) for z in np.linspace(legs + .25, legs + h - .2, 4)]; k.tube([(r * .8, 0, legs), (r * .8, 0, 0)], .04, "Metal_Dark", 7)

    def solar(k, loc, n=4, yaw=0):
        with k.at(loc, yaw):
            for i in range(n):
                with k.at((0, i * 1.08, .45), 0, 20): k.box((1.7, 1.04, .035), (0, 0, 0), "@navy"); k.box((1.72, .02, .04), (0, -.51, 0), "Trim_Aluminium"); [k.box((.012, 1.0, .037), (x, 0, 0), "@steel") for x in np.linspace(-.7, .7, 5)]
            [k.tube([(-.7, i * 1.08, .7), (-.7, i * 1.08, 0)], .02, "Trim_Aluminium", 5) for i in range(n)]

    # ---- inside
    def ceiling(k, x0, x1, y0, y1, z, mat="Plaster_White", grid=0, bar="@white"):
        k.quad((x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), mat)
        if grid: [k.box((.03, y1 - y0, .012), (x, (y0 + y1) / 2, z - .004), bar) for x in np.arange(x0 + grid, x1 - .1, grid)]; [k.box((x1 - x0, .03, .012), ((x0 + x1) / 2, y, z - .004), bar) for y in np.arange(y0 + grid, y1 - .1, grid)]

    def floor(k, x0, x1, y0, y1, mat, z=.02): k.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat)

    def iwall(k, a, b, z0, z1, mat="Plaster_White", openings=(), t=.12, inner=None): k.wall(a, b, z0, z1, t, mat, openings, inner)

    def stool(k, loc, h=.75, seat="Leather_Red", r=.19, base="Trim_Chrome"):
        with k.at(loc): k.lathe([(r * 1.15, 0), (r * 1.1, .03), (r * .35, .07), (.04, .1), (.04, h - .1), (r * .7, h - .07)], (0, 0, 0), base, 16); k.lathe([(r * .92, h - .075), (r * 1.02, h - .07), (r * 1.02, h - .045), (r * .95, h - .04)], (0, 0, 0), base, 18); k.lathe([(r * .95, h - .04), (r * 1.02, h - .02), (r * .98, h + .02), (r * .7, h + .04), (0, h + .045)], (0, 0, 0), seat, 18); k.tube([(r * cos(a), r * sin(a), .27) for a in np.linspace(0, 2 * pi, 17)[:-1]], .011, base, 6, True); [k.tube([(0, 0, .27), (r * cos(a), r * sin(a), .27)], .008, base, 5) for a in (.4, 2.5, 4.6)]

    def chair(k, loc, yaw=0, seat="@teal", leg="Trim_Chrome", back=True):
        """Simple tube chair, looks along +X."""
        with k.at(loc, yaw):
            k.box((.42, .44, .05), (0, 0, .45), seat, bevel=.018); [k.tube([(.19 * a, .19 * b, .44), (.23 * a, .22 * b, 0)], .012, leg, 6) for a in (-1, 1) for b in (-1, 1)]
            if back:
                with k.at((-.21, 0, .7), 0, -10): k.box((.04, .42, .34), (0, 0, .03), seat, bevel=.015); [k.tube([(0, s * .17, -.3), (0, s * .17, .0)], .012, leg, 6) for s in (-1, 1)]

    def wait_row(k, loc, yaw=0, n=4, seat="@navy"):
        """Row of joined waiting chairs."""
        with k.at(loc, yaw):
            k.box((.06, n * .58, .05), (0, 0, .36), "Metal_Dark"); [k.box((.5, .05, .04), (0, s * (n * .29 - .3), .02), "Metal_Dark") for s in (-1, 1)]; [k.box((.05, .05, .36), (0, s * (n * .29 - .3), .18), "Metal_Dark") for s in (-1, 1)]
            for i in range(n):
                y = (i - (n - 1) / 2) * .58; k.box((.46, .5, .05), (.02, y, .43), seat, bevel=.02)
                with k.at((-.23, y, .72), 0, -12): k.box((.045, .5, .42), (0, 0, 0), seat, bevel=.02)
            for i in range(n + 1): k.box((.34, .035, .03), (.0, (i - n / 2) * .58, .64), "Metal_Dark"); k.box((.03, .03, .24), (0, (i - n / 2) * .58, .52), "Metal_Dark")

    def office_chair(k, loc, yaw=0, col="@dark"):
        with k.at(loc, yaw):
            [k.tube([(0, 0, .09), (.27 * cos(a), .27 * sin(a), .05)], .016, "Metal_Dark", 5) for a in np.linspace(0, 2 * pi, 6)[:-1]]; k.cyl(.025, .36, (0, 0, .08), "Trim_Chrome", 8); k.box((.46, .47, .08), (0, 0, .47), col, bevel=.03)
            with k.at((-.24, 0, .82), 0, -8): k.box((.07, .44, .55), (0, 0, 0), col, bevel=.03)
            [k.box((.26, .04, .03), (0, s * .27, .67), "@black") for s in (-1, 1)]

    def monitor(k, loc, yaw=0, name="s_desk", w=.52, stand=True):
        with k.at(loc, yaw):
            h = w * .6; z = .13 + h / 2 if stand else 0; k.box((.035, w + .03, h + .03), (0, 0, z), "@black", bevel=.006); k.pic(name, w, h, (.0185, 0, z), 0, True)
            if stand: k.box((.03, .06, .16), (-.03, 0, .09), "@black"); k.cyl(.11, .012, (-.03, 0, 0), "@black", 14)

    def desk_set(k, loc, yaw=0, name="s_desk"):
        """Monitor (its screen looks along yaw), keyboard, mouse, papers, mug."""
        with k.at(loc, yaw): k.monitor((0, 0, 0), 0, name); k.box((.15, .42, .018), (.26, 0, .01), "@dark"); k.box((.1, .06, .02), (.26, .3, .012), "@black", bevel=.006); k.box((.3, .21, .012), (.2, -.42, .007), "@paper", yaw=8); k.cyl(.04, .09, (.05, .42, 0), "@" + k.rng.choice(["coral", "teal", "yellow"]), 10)

    def shelf_goods(k, L, d, h, cells, y0=0, dens=1.0, stack=True):
        """Fills one shelf board: local x = 0 is the front edge (goods look to +X), y from -L/2, z = 0 the board, h = free height."""
        y = -L / 2 + .01; r = k.rng
        while y < L / 2 - .1:
            c = r.choice(cells); n = r.randint(2, 4)
            if k.lean and c.startswith("can") and r.random() < .5: c = r.choice([q for q in cells if not q.startswith(("can", "lab"))] or [c])
            if c.startswith(("can", "lab")):
                bottle = c.startswith("lab"); rad = .036; H = .115 if not bottle else min(.13, h * .45); lv = 1 if bottle or not stack else max(1, min(2 if k.lean else 3, int(h / .12) - 1)); k.lean and n > 3 and (n := 3)
                for i in range(n + 2):
                    yy = y + rad + i * rad * 2.08
                    if yy > L / 2 - rad: break
                    if r.random() < .06: continue
                    lv_ = lv - (r.random() < .2 and lv > 1)
                    for z in range(lv_): k.can(c, rad, H, (-rad - .02 - r.random() * .012, yy, z * H), r.uniform(-25, 25) - 100, 8 if k.lean else 10, neck=(min(.1, h - H - .03), r.choice(["red", "yellow", "white", "blue"])) if bottle else None, top="silver" if not bottle else {"lab_1": "water", "lab_2": "choco", "lab_3": "red", "lab_4": "yellow", "lab_5": "brown", "lab_6": "lime"}[c] if not (k.lean and z < lv_ - 1) else None)
                y += (n + 2) * rad * 2.08 + .02
            else:
                H = min(h * r.uniform(.72, .9), .30 if c[:3] in ("cer", "bag", "det") else .24 if c[:3] == "car" else .22); w = H * (.5 if c.startswith("carton") else .71); lv = max(1, int(h / (H + .005))) if H < .16 else 1
                col = dict(cereal_1="orange", cereal_2="brown", cereal_3="teal", cereal_4="cream", pack_1="blue", pack_2="red", pack_3="offwhite", pack_4="forest", pack_5="navy", pack_6="pink", pack_7="yellow", pack_8="white", pack_9="teal", pack_10="orange", bag_1="blue", bag_2="red", bag_3="leaf", bag_4="amber", bag_5="offwhite", det_1="blue", det_2="yellow", det_3="lilac", carton_1="white", carton_2="amber", carton_3="coral", carton_4="tan", z_auto_1="crimson", z_auto_2="light", z_auto_3="navy", z_auto_4="amber", z_auto_5="teal").get(c, "light")
                if k.lean:                                                      # neighbours of one brand as one block with a printed front each: few triangles
                    n = min(n, int((L / 2 - y) / w)); sh = r.uniform(0, .02); D = d * .62; j0 = 0
                    while j0 < n:
                        m = n - j0 if r.random() < .6 else 1; Y0 = y + j0 * w; hh = H; xf = -sh - r.uniform(0, .03); k.box((D, m * w * .985, hh), (xf - D / 2, Y0 + m * w / 2, hh / 2), "@" + col, faces="ZyY")
                        for i in range(m): Kit_add(k, [(xf, Y0 + i * w * .985, 0), (xf, Y0 + (i + 1) * w * .985, 0), (xf, Y0 + (i + 1) * w * .985, hh), (xf, Y0 + i * w * .985, hh)], [(0, 1, 2, 3)], "Svc_Atlas", [k.cuv(c)])
                        j0 += m
                    y += max(1, n) * w + .015; continue
                for i in range(n):
                    if y + w > L / 2: break
                    if r.random() > .05: k.pbox(c, (d * r.uniform(.55, .75), w * .97, H), (-d * .33 - r.random() * .015, y + w / 2, H / 2), col, r.uniform(-2.5, 2.5))
                    y += w * 1.015
                y += .012

    def gondola(k, loc, yaw, L, cells, n=5, H=1.85, d=.42, double=True, frame="@offwhite", ends=None, strip=True):
        """Shop shelf along local Y; goods to +X (and -X)."""
        with k.at(loc, yaw):
            sides = ((0, cells[0]), (180, cells[1])) if double else ((0, cells[0]),); k.box((.04, L, H), (0, 0, H / 2), frame); k.box((2 * d * .98 if double else d, L, .14), (0 if double else d / 2, 0, .07), "@dark")
            for a, cs in sides:
                with k.at((0, 0, 0), a):
                    for i in range(n):
                        z = .15 + i * (H - .3) / (n - 1) * (.93 if n > 1 else 1) if n > 1 else .15; dd = d if i < n - 1 else d * .8; h = (H - .3) / (n - 1) * .93 - .05 if i < n - 1 else .32
                        k.box((dd, L, .025), (dd / 2, 0, z), frame)
                        if strip:
                            m = max(1, round(L / 1.0)); [k.pic("price_strip", L / m, .05, (dd + .008, -L / 2 + L * (j + .5) / m, z + .002)) for j in range(m)]; k.box((.012, L, .05), (dd, 0, z), "@light")
                        with k.at((dd - .01, 0, z + .013)): k.shelf_goods(L, dd, h, cs if isinstance(cs[0], str) else cs[i % len(cs)])
            for s in (-1, 1): k.box((2 * d if double else d, .03, H), (0 if double else d / 2, s * (L / 2 + .015), H / 2), frame)
            if ends:
                for s in (-1, 1):
                    with k.at((0, s * (L / 2 + .04), 0), s * 90): k.gondola((0, 0, 0), 0, d * 1.9, [ends], 4, H * .82, .36, False, frame, None, strip)

    def fridge(k, loc, yaw, n=4, w=.75, H=2.05, d=.7, cells=None, frame="@white", head="@teal", door=True):
        """Row of glass door fridges; doors look to +X, back at x = 0."""
        L = n * w; cells = cells or ["lab_1", "lab_2", "lab_6", "carton_1", "carton_2", "carton_3", "can_1", "can_9", "can_3"]
        with k.at(loc, yaw):
            k.box((d, L, .16), (d / 2, 0, .08), "@dark"); k.box((.05, L, H), (.025, 0, H / 2), frame); k.box((d, L, .28), (d / 2, 0, H - .14 + .14), frame); k.box((.03, L + .02, .24), (d + .01, 0, H + .01), head); k.quad((.056, -L / 2, .16), (.056, L / 2, .16), (.056, L / 2, H - .0), (.056, -L / 2, H - .0), "Svc_Lit"); k.uv[-1] = k.cuv("l_drinks", True)
            [k.box((d, .04, H), (d / 2, s * (L / 2), H / 2), frame) for s in (-1, 1)]; k.box((.05, L, .02), (d - .08, 0, H - .02), "Lamp_Inside")
            for i in range(5):
                z = .2 + i * .36; k.box((d - .2, L - .08, .015), (d / 2 - .04, 0, z), "@light")
                with k.at((d - .16, 0, z + .01)): k.shelf_goods(L - .1, d - .25, .33, cells, stack=True)
            for i in range(n):
                y = -L / 2 + (i + .5) * w; [k.box((.045, .045, H - .18), (d + .0, y + s * (w / 2 - .025), H / 2 + .07), "@dark") for s in (-1, 1)]; [k.box((.045, w - .05, .05), (d + .0, y, z), "@dark") for z in (.2, H - .13)]; k.tube([(d + .06, y + (w / 2 - .06) * (1 if i % 2 else -1), .85), (d + .06, y + (w / 2 - .06) * (1 if i % 2 else -1), 1.35)], .012, "Trim_Chrome", 6)
                if door: k.quad((d + .01, y - w / 2 + .05, .22), (d + .01, y + w / 2 - .05, .22), (d + .01, y + w / 2 - .05, H - .15), (d + .01, y - w / 2 + .05, H - .15), "Glass_Clear")

    def garment(k, loc, cell, kind="shirt", yaw=0, s=1.0):
        """Cloth on a hanger; the flat side looks to +X. Hook at loc, hangs down."""
        r = k.rng; m = "#" + cell if not cell.startswith("@") else cell
        with k.at(loc, yaw, scale=s):
            k.tube([(0, 0, 0), (0, .02, .02), (0, .0, .04)], .004, "@steel", 4); k.tube([(0, -.2, -.1), (0, 0, -.03), (0, .2, -.1)], .008, "@wood", 4)
            if kind == "shirt": P = [(-.23, -.11), (-.36, -.32), (-.27, -.37), (-.21, -.26), (-.22, -.72), (.22, -.72), (.21, -.26), (.27, -.37), (.36, -.32), (.23, -.11), (.07, -.05), (0, -.09), (-.07, -.05)]
            elif kind == "dress": P = [(-.12, -.08), (-.15, -.28), (-.14, -.42), (-.3, -1.02), (.3, -1.02), (.14, -.42), (.15, -.28), (.12, -.08), (.08, -.07), (0, -.16), (-.08, -.07)]
            elif kind == "pants": P = [(-.18, -.1), (-.2, -.95), (-.04, -.95), (0, -.38), (.04, -.95), (.2, -.95), (.18, -.1)]
            else: P = [(-.2, -.1), (-.2, -.6), (.2, -.6), (.2, -.1)]
            P = P[::-1] if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) < 0 else P; n = len(P); b = lambda p, q: q * (.018 + .02 * cos(p[0] * 26) + .012 * sin(p[1] * 9)) + .0
            k.add([(b(p, 1) + .012, p[0], p[1]) for p in P] + [(-b(p, 1) - .012, p[0], p[1]) for p in P] + [(.03, 0, sum(p[1] for p in P) / n)], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m)

    def rack(k, loc, yaw=0, L=1.5, cells=None, kind="shirt", h=1.45, bar="Trim_Brass", dens=.075):
        """Clothes rail along local Y; clothes are seen from the side, the first one looks out."""
        cells = cells or ["cl_floral_1", "cl_floral_2", "cl_floral_3", "cl_floral_4", "cl_stripe_1", "cl_palms", "cl_dots", "cl_linen", "cl_denim"]
        with k.at(loc, yaw):
            for s in (-1, 1): k.tube([(-.26, s * L / 2, .03), (.26, s * L / 2, .03)], .016, bar, 7); k.tube([(0, s * L / 2, .03), (0, s * L / 2, h)], .016, bar, 7)
            k.tube([(0, -L / 2 - .04, h), (0, L / 2 + .04, h)], .016, bar, 7); y = -L / 2 + .1
            while y < L / 2 - .08: k.garment((0, y, h - .035), k.rng.choice(cells), kind if kind != "mix" else k.rng.choice(["shirt", "dress", "pants"]), 90 + k.rng.uniform(-9, 9)); y += dens * k.rng.uniform(.8, 1.25)

    def folded(k, loc, cols, n=4, yaw=0, s=(.26, .32)):
        with k.at(loc, yaw): [k.box((s[0], s[1], .032), (k.rng.uniform(-.006, .006), k.rng.uniform(-.006, .006), .017 + i * .034), k.rng.choice(cols), bevel=.012) for i in range(n)]

    def dressform(k, loc, cell, yaw=0, hat=None, skirt=True, h=1.0):
        """Tailor's bust with a dress on a wooden stand."""
        with k.at(loc, yaw):
            k.lathe([(.19, 0), (.18, .03), (.03, .05), (.018, .1), (.018, .85 * h)], (0, 0, 0), "@brown", 14); z = .82 * h; seg = 18; P = [(.29, -.3), (.24, -.1), (.17, .1), (.15, .18), (.125, .27), (.155, .4), (.17, .47), (.165, .55), (.12, .62), (.05, .65), (.045, .73), (.0, .74)] if skirt else [(.15, .05), (.14, .15), (.125, .27), (.155, .4), (.17, .47), (.165, .55), (.12, .62), (.05, .65), (.045, .73), (.0, .74)]
            V = [(r * cos(a) * .72 * (1 + (.07 * cos(a * 6) if zz < .1 and skirt else 0)), r * sin(a) * (1 + (.07 * cos(a * 6) if zz < .1 and skirt else 0)), z + zz) for r, zz in P for a in np.linspace(0, 2 * pi, seg, endpoint=False)]; q = 8 if skirt else 6
            F = lambda i0, i1: [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(i0, i1) for j in range(seg)]; k.add(V, F(0, q), "#" + cell, smooth=True); k.add(V, F(q, len(P) - 1), "@offwhite", smooth=True); k.cyl(.012, .1, (0, 0, z + .74), "@wood", 6)
            if hat: k.lathe([(.26, .0), (.25, .015), (.12, .03), (.115, .1), (.06, .14), (0, .145)], (0, 0, z + .82), "@" + hat, 18); k.cyl(.122, .025, (0, 0, z + .845), "@red", 16, caps=False)

    def bag(k, loc, yaw=0, col="@coral", s=1.0):
        with k.at(loc, yaw, scale=s): k.box((.12, .3, .22), (0, 0, .11), col, bevel=.03, taper=.86); k.tube([(0, -.08, .21), (0, -.06, .33), (0, 0, .37), (0, .06, .33), (0, .08, .21)], .009, col, 5); k.box((.13, .04, .03), (0, 0, .17), "Trim_Brass")

    def plant(k, loc, h=1.0, pot="@offwhite", kind="palm", r=.2, n=16):
        """Potted indoor plant."""
        with k.at(loc):
            k.lathe([(r * .7, 0), (r * .78, .02), (r, h * .3), (r * 1.05, h * .32), (r * .92, h * .33), (r * .85, h * .3)], (0, 0, 0), pot, 16); k.cyl(r * .86, .01, (0, 0, h * .29), "@choco", 12)
            for i in range(n):
                a = 2 * pi * i / n * 2.4 + k.rng.uniform(-.2, .2); up = k.rng.uniform(.5, 1); L = h * k.rng.uniform(.5, .8); w = (.035 if kind == "palm" else .075) * h; c = "@" + k.rng.choice(["leaf", "green", "forest"]); V = []; m = 5
                for j in range(m + 1): t = j / m; d_ = L * (.08 + .62 * t) * (1.25 - up * .6); z = h * .3 + L * (1.05 * t * up + .15 * t - .62 * t * t * (1.1 - up * .55)); ww = w * (.25 + sin(pi * min(1, t * .86 + .08))) * (1 if t < 1 else .1); V += [(d_ * cos(a) - ww * sin(a), d_ * sin(a) + ww * cos(a), z), (d_ * cos(a), d_ * sin(a), z - ww * .35), (d_ * cos(a) + ww * sin(a), d_ * sin(a) - ww * cos(a), z)]
                F = [(3 * j + q, 3 * j + q + 1, 3 * j + q + 4, 3 * j + q + 3) for j in range(m) for q in (0, 1)]; k.add(V, F + [f[::-1] for f in F], c, smooth=True)

    def rail_sign(k, name, loc, yaw=0, w=1.1, h=.42, drop=.7, col="@forest"):
        """Hanging two-sided aisle sign."""
        with k.at(loc, yaw): k.pic(name, w, h, (.018, 0, -drop - h / 2), 0, False, 0, name, .036, col); [k.tube([(0, s * w * .4, -drop), (0, s * w * .4, 0)], .004, "@steel", 4) for s in (-1, 1)]

    def clock(k, loc, yaw=0, r=.2, rim="Trim_Chrome", neon=None):
        with k.at(loc, yaw):
            k.cyl(r, .04, (.02, 0, 0), rim, 24, axis="x"); k.cyl(r * .9, .006, (.043, 0, 0), "@white", 24, axis="x")
            for i in range(12):
                with k.at((.048, 0, 0), 0, 0, i * 30): k.box((.004, .012, r * .14), (0, 0, r * .76), "@black")
            for a, l in ((-50, .5), (75, .72)):
                with k.at((.052, 0, 0), 0, 0, a): k.box((.004, .014, r * l), (0, 0, r * l / 2), "@black")
            if neon: k.tube([(.05, r * 1.12 * cos(a), r * 1.12 * sin(a)) for a in np.linspace(0, 2 * pi, 28, endpoint=False)], .012, neon, 6, True)

    def extinguisher(k, loc, yaw=0):
        with k.at(loc, yaw): k.lathe([(0, 0), (.07, .005), (.075, .03), (.075, .38), (.05, .44), (.025, .46), (.025, .5)], (.1, 0, 0), "@red", 12); k.box((.05, .12, .02), (.1, 0, .52), "@black"); k.tube([(.12, 0, .5), (.17, .05, .4), (.17, .05, .15)], .01, "@black", 5); k.pic("n_fire", .14, .2, (.006, 0, .85))

    def fan(k, loc, drop=.4, r=.65, blade="Wood_Dark", mat="Trim_Brass", lamp=True):
        with k.at(loc):
            k.cyl(.07, .05, (0, 0, -.05), mat, 12); k.cyl(.014, drop, (0, 0, -drop), mat, 6); k.lathe([(.06, -.12), (.11, -.1), (.12, -.02), (.07, .03)], (0, 0, -drop), mat, 14)
            for i in range(5):
                with k.at((0, 0, -drop - .05), i * 72 + 11, 0, 9): k.box((r - .1, .13, .012), (r / 2 + .08, 0, 0), blade, bevel=.004)
            if lamp: k.lathe([(0, -.11), (.07, -.09), (.1, -.03), (.09, 0)], (0, 0, -drop - .11), "Lamp_Inside", 12)

    def poster(k, name, loc, yaw=0, w=.6, frame=None):
        h = w / .7; k.pic(name, w, h, loc, yaw, False, 0, None, .012 if frame else 0, frame or "@dark")
        if frame:
            with k.at(loc, yaw): [k.box((.03, w + .06, .03), (0, 0, s * (h / 2 + .015)), frame) for s in (-1, 1)]; [k.box((.03, .03, h), (0, s * (w / 2 + .015), 0), frame) for s in (-1, 1)]

    FALL = dict(floor_epoxy="8d9192", plaster_wall="ded8cc", wood_teak="8a5a34", wood_deck="9a7a58", tile_checker="8a8a88", roof_gravel="a09a90", concrete_smooth="b5b2ac", concrete_slab="b3ab9c", metal_corrugated="a4a8aa", brick_red="8f4a38", brick_white="d9d4ca", rock_coral="cbb08a", wood_painted="d9d6cc", tile_white="e6e8e6", terrazzo_pink="e0c4bc", carpet_club="4a3a5a", paving_coral="c98a72", paving_deco="b9a08a", tiles_luna="b08a70", roof_terracotta="b0603c", roof_shingle="5a544e", marble_white="e4e2dc", metal_brushed="b0b4b6", fabric_canvas="d9d4c8", leather_grain="5a4a40")
    def _mat(k, n):
        new = bpy.data.materials.get(n) is None; m = super()._mat(n); t = k.M[n].get("tex")
        if new and t and k.M[n].get("kind", "surface") == "surface" and not os.path.exists(f"{ROOT}/SourceArt/ComfyUI/textures/{t}.png"):   # texture not painted yet: a likely colour for the preview
            c = [a * b for a, b in zip(srgb(k.M[n].get("color", "ffffff")), srgb(k.FALL.get(t, "bbbbbb")))]; next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*c, 1)
        if new and k.M[n].get("kind") == "glass_clear": m.use_backface_culling = True
        return m

    # ---- previews with the building's own lamps and stand-ins for the props
    def shots(k, views, props=True, res=(1100, 720)):
        """views: (name, camera, target, lens[, mode]) with mode "day" (default), "dusk", "night"."""
        rep = k.finish(preview=False, max_tris=190000)
        if k.rooms: f = f"{ROOT}/SourceArt/Models/buildings/{k.id}.json"; rep["rooms"] = k.rooms; json.dump(rep, open(f, "w", encoding="utf-8"), indent=1)
        only = [a[6:] for a in sys.argv if a.startswith("views=")]; views = [v for v in views if not only or v[0] in only[0].split(",")]
        if "nopreview" in sys.argv or not views: return
        sc = bpy.context.scene; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.angle = .02; sc.collection.objects.link(su)
        g = bpy.data.meshes.new("g"); g.from_pydata([(-300, -300, -.004), (300, -300, -.004), (300, 300, -.004), (-300, 300, -.004)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", g); gm = bpy.data.materials.new("g"); gm.use_nodes = True; b = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs[0].default_value = (.23, .22, .21, 1); b.inputs["Roughness"].default_value = .75; g.materials.append(gm); sc.collection.objects.link(go)
        LL = []
        for l in k.lights:
            t = {"point": "POINT", "spot": "SPOT", "rect": "AREA"}[l["kind"]]; d = bpy.data.lights.new("l", t); d.color = srgb(l["color"]); d.energy = l["lumens"] / k.dim * (.05 if t != "AREA" else .035); d.use_shadow = True
            if t == "SPOT": d.spot_size = math.radians(l["cone"] * 2); d.spot_blend = .5
            if t == "AREA": d.shape = "RECTANGLE"; d.size, d.size_y = max(.05, l["size"][1]), max(.05, l["size"][0])
            else: d.shadow_soft_size = .08
            o = bpy.data.objects.new("l", d); o.location = l["p"]; o.rotation_euler = Vector(l["dir"]).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); LL.append((o, l["night"]))
        if props:
            pm = bpy.data.materials.new("proxy"); pm.use_nodes = True; next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.5, .42, .36, 1); cache = {}
            for p in k.props:
                f = f"{ROOT}/SourceArt/Models/props/{p['mesh']}.glb"; T = Matrix.Translation(p["p"]) @ Euler((0, 0, math.radians(p["yaw"]))).to_matrix().to_4x4() @ Matrix.Scale(p["scale"], 4)
                if os.path.exists(f):
                    if p["mesh"] not in cache: old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); cache[p["mesh"]] = [(o, o.matrix_world.copy()) for o in set(bpy.data.objects) - old if o.type == "MESH"]; [setattr(o, "hide_render", True) for o, _ in cache[p["mesh"]]]
                    for o, m in cache[p["mesh"]]: c = o.copy(); c.parent = None; c.hide_render = False; c.matrix_world = T @ m; sc.collection.objects.link(c)
                else:
                    s = PROP.get(p["mesh"], (.6, .6, .8)); me = bpy.data.meshes.new("p"); V = [(x * s[0] / 2, y * s[1] / 2, z * s[2]) for z in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; me.from_pydata(V, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]); me.materials.append(pm); o = bpy.data.objects.new("p", me); o.matrix_world = T; sc.collection.objects.link(o)
        if "check" in sys.argv:                                                     # faces seen from behind turn magenta (Unreal would not draw them)
            for m in bpy.data.materials:
                if m.name in ("g", "proxy") or not m.use_nodes or m.name.startswith("Glass_") and m.surface_render_method == "BLENDED": continue
                nt = m.node_tree; out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
                if not out or not out.inputs[0].links: continue
                g_ = nt.nodes.new("ShaderNodeNewGeometry"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 0, 1, 1); e.inputs[1].default_value = .8; mx = nt.nodes.new("ShaderNodeMixShader"); src = out.inputs[0].links[0].from_socket; nt.links.new(g_.outputs["Backfacing"], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
            views = [("chk_" + v[0], *v[1:]) for v in views]
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .05; cam.data.clip_end = 2000; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = res; sc.eevee.taa_render_samples = 20; sc.eevee.use_raytracing = True; sc.eevee.shadow_pool_size = '1024'
        os.makedirs(ROOT + "/SourceArt/Models/_preview", exist_ok=True)
        for n, p, t, lens, *mode in views:
            mode = mode[0] if mode else "day"; col, st, sc_, se, ro, ex = dict(day=((.38, .55, .85), .8, (1, .93, .82), 3.6, (48, 0, 62), 0), dusk=((.55, .42, .5), .45, (1, .62, .34), 2.4, (76, 0, 70), .35), night=((.05, .07, .16), .5, (.5, .6, 1), .05, (50, 0, 60), 1.0), inside=((.45, .52, .66), .9, (1, .8, .58), 3.0, (66, 0, 74), .25))[mode]
            bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = st; su.data.color = sc_; su.data.energy = se; su.rotation_euler = Euler(tuple(math.radians(a) for a in ro)); sc.view_settings.exposure = ex
            for o, nt in LL: o.hide_render = nt and mode in ("day",)
            cam.location = p; cam.data.clip_start = .05 if "in" in mode or mode == "inside" else .4; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{k.id}_{n}.png"; bpy.ops.render.render(write_still=True)
        print("shots", len(views), flush=True)


def std_views(w, d, h, m=1.0):
    """Outside views: front corner, street level, back corner, roof."""
    R = max(w, d)
    return [("front", (d / 2 + R * .85 * m, -R * .62 * m, max(3.0, h * .75)), (0, 0, h * .42), 32), ("street", (d / 2 + 8, w * .33, 1.7), (d / 2 - 2, -w * .06, h * .36), 22), ("back", (-d / 2 - R * .75 * m, R * .6 * m, h * .95), (0, 0, h * .4), 32), ("dusk", (d / 2 + R * .62 * m, R * .42 * m, 2.4), (0, 0, h * .42), 26, "dusk")]


# ---- more parts (added to the class)
def slab(k, poly, x0, x1, mat, back=None, rim=None):
    """Upright slab: outline poly [(y, z), ...] seen from the front (+X side), from x0 (back) to x1 (front)."""
    poly = [p for i, p in enumerate(poly) if math.dist(p, poly[i - 1]) > 1e-4]
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); P = list(poly) if a > 0 else list(poly)[::-1]; n = len(P); F, B = [(x1, y, z) for y, z in P], [(x0, y, z) for y, z in P]
    k.add(F, [tuple(range(n))], mat); back is not False and k.add(B, [tuple(range(n))[::-1]], back or mat); rim is not False and k.add(B + F, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], rim or mat)


def tyre(k, loc, r=.32, w=.2, axis="z", rim=None, yaw=0):
    """Tyre; axis z = lying, y = standing (rolls along X)."""
    with k.at(loc, yaw, 0, -90 if axis == "y" else 0):
        ri = r * .6; k.lathe([(ri, -w * .38), (r * .8, -w * .5), (r * .95, -w * .44), (r, -w * .3), (r, w * .3), (r * .95, w * .44), (r * .8, w * .5), (ri, w * .38), (ri, -w * .38)], (0, 0, 0), "Rubber", 20)
        if rim: k.lathe([(ri, w * .36), (ri * .92, w * .28), (ri * .85, w * .1), (ri * .3, w * .2), (0, w * .22)], (0, 0, 0), rim, 20); k.lathe([(ri, w * .36), (ri * .92, w * .28), (ri * .85, w * .1), (ri * .3, w * .2), (0, w * .22)][::-1], (0, 0, -.012), rim, 20); [k.cyl(.012, .02, (ri * .45 * cos(a), ri * .45 * sin(a), w * .17), "@black", 6) for a in np.linspace(0, 2 * pi, 6)[:-1]]


def wrench(k, loc, L=.25, roll=0, mat="Trim_Chrome"):
    """Hangs flat on a board that looks to +X."""
    with k.at(loc, 0, 0, roll): k.box((.008, L * .09, L), (0, 0, 0), mat); k.cyl(L * .1, .012, (0, 0, L / 2), mat, 8, axis="x"); k.cyl(L * .085, .012, (0, 0, -L / 2), mat, 6, axis="x")


def pegboard(k, loc, yaw=0, w=2.4, h=1.0, n=26):
    with k.at(loc, yaw):
        k.box((.02, w, h), (.01, 0, 0), "@tan"); [k.box((.03, w + .06, .04), (.015, 0, s * h / 2), "@wood") for s in (-1, 1)]; r = k.rng; y = -w / 2 + .12
        while y < w / 2 - .1:
            t = r.choice("wwwshpgd"); z = r.uniform(.02, .12)
            if t == "w": [k.wrench((.035, y + i * .06, h * .22 - i * .012), .26 - i * .03) for i in range(4)]; k.box((.012, .012, .2), (.035, y, -h * .28), "Trim_Chrome"); k.box((.026, .026, .1), (.035, y, -h * .16), "@red"); k.box((.012, .012, .2), (.035, y + .1, -h * .28), "Trim_Chrome"); k.box((.026, .026, .1), (.035, y + .1, -h * .16), "@yellow"); y += .3
            elif t == "s": k.box((.006, .11, .36), (.03, y + .06, -.05), "Trim_Chrome", taper=.5); k.box((.03, .12, .13), (.035, y + .06, .2), "@orange"); y += .24
            elif t == "h": k.box((.025, .03, .32), (.035, y + .05, -.04), "@wood"); k.box((.035, .13, .04), (.035, y + .05, .14), "Metal_Dark"); y += .22
            elif t == "p": [k.tube([(.03, y + .06, .02), (.03, y + .06 + s * .03, -.08), (.03, y + .06 + s * .02, -.17)], .009, "@red", 5) for s in (-1, 1)]; k.box((.012, .03, .07), (.03, y + .06, .05), "Metal_Dark"); y += .2
            elif t == "g": k.tube([(.05, y + .1 + .09 * cos(a), .1 + .09 * sin(a)) for a in np.linspace(0, 2 * pi, 14, endpoint=False)], .012, "@black", 5, True); y += .26
            else: k.box((.05, .16, .07), (.05, y + .08, .1), "@amber", bevel=.012); k.box((.045, .05, .14), (.05, y + .05, .0), "@black", bevel=.01); y += .26


def bench(k, loc, yaw=0, L=3, h=.9, d=.7, vise=True):
    """Workbench along local Y, its back at x = 0."""
    with k.at(loc, yaw):
        k.box((d, L, .06), (d / 2, 0, h - .03), "Wood_Teak", bevel=.008); [k.box((.06, .06, h - .06), (x, y, (h - .06) / 2), "Metal_Dark") for x in (.06, d - .06) for y in np.linspace(-L / 2 + .06, L / 2 - .06, max(2, round(L / 1.6) + 1))]; k.box((d - .1, L - .1, .03), (d / 2, 0, .2), "Metal_Dark")
        for y in np.arange(-L / 2 + .4, L / 2 - .5, 1.5): k.box((d - .12, .5, .55), (d / 2, y, h - .36), "@red", bevel=.008); [(k.box((.012, .46, .012), (d - .05, y, h - .22 - i * .13), "@crimson"), k.tube([(d - .035, y - .12, h - .17 - i * .13), (d - .035, y + .12, h - .17 - i * .13)], .008, "Trim_Chrome", 5)) for i in range(4)]
        for i in range(int(L * 1.6)): y = k.rng.uniform(-L / 2 + .15, L / 2 - .15); c = k.rng.choice(["det_1", "bag_2", "can_4", "can_5", "box"]); (k.can(c, .045, .13, (k.rng.uniform(.12, .3), y, h), k.rng.uniform(0, 360)) if c.startswith("can") else k.box((.12, .2, .1), (k.rng.uniform(.12, .3), y, h + .05), "@" + k.rng.choice(["blue", "grey", "amber", "dark"]), bevel=.01, yaw=k.rng.uniform(-20, 20)))
        if vise: k.box((.26, .12, .1), (d - .14, L * .32, h + .06), "Metal_Blue", bevel=.015); k.box((.05, .16, .09), (d + .03, L * .32, h + .1), "Metal_Blue", bevel=.012); k.tube([(d + .1, L * .32 - .12, h + .08), (d + .1, L * .32 + .12, h + .08)], .009, "Trim_Chrome", 5)


for f_ in (slab, tyre, wrench, pegboard, bench): setattr(S, f_.__name__, f_)


def along(path, step, ends=False):
    """Even points on a flat path: [(x, y, yaw of the right-hand normal)]."""
    P = [Vector(p[:2]) for p in path]; L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    n = max(1, round(L[-1] / step)); out = []
    for i in range(n + 1 if ends else n):
        s = L[-1] * (i / n if ends else (i + .5) / n); j = min(len(P) - 2, max(0, next((q for q in range(len(L)) if L[q] >= s - 1e-6), 1) - 1)); a, b = P[j], P[j + 1]; d = (b - a).normalized(); p = a + d * (s - L[j]); out.append((p.x, p.y, math.degrees(math.atan2(-d.x, d.y))))
    return out


def booth(k, loc, yaw=0, seat="Leather_Red", trim="@ivory", L=1.15, H=1.05, both=False):
    """Diner bench: people look along +X, width L along Y; both = second bench on the back side."""
    with k.at(loc, yaw):
        k.box((.52, L, .3), (.27, 0, .17), "@crimson"); k.box((.02, L, .08), (.535, 0, .05), "Trim_Chrome")
        for s in ((1, -1) if both else (1,)):
            with k.at((0, 0, 0), 0 if s > 0 else 180):
                if s < 0: k.box((.52, L, .3), (.27, 0, .17), "@crimson")
                k.box((.52, L, .13), (.3, 0, .385), seat, bevel=.045); n = max(4, round(L / .17))
                for i in range(n):
                    with k.at((.07, -L / 2 + (i + .5) * L / n, .73), 0, -7): k.box((.1, L / n * .97, .52), (0, 0, 0), seat if i % 2 or True else trim, bevel=.035)
                k.box((.09, L, .07), (.025, 0, H - .03), trim, bevel=.025)
        [k.box((.04 if not both else .06, .03, H - .06), (0, s * (L / 2 + .005), (H - .06) / 2), "Trim_Chrome") for s in (-1, 1)]


def diner_table(k, loc, yaw=0, w=1.15, d=.68, set_=True):
    """Table top w along Y ... d along X, chrome edge, one leg."""
    with k.at(loc, yaw):
        k.box((d, w, .035), (0, 0, .745), "@ivory"); k.box((d + .02, w + .02, .028), (0, 0, .742), "Trim_Chrome"); k.lathe([(.24, 0), (.22, .025), (.05, .06), (.035, .1), (.035, .73)], (0, 0, 0), "Trim_Chrome", 14)
        if set_:
            y = w / 2 - .12; k.can("can_5", .03, .16, (-.06, y, .762), 20, neck=(.05, "red")); k.can("can_8", .03, .15, (.03, y, .762), 80, neck=(.05, "yellow")); k.box((.1, .07, .11), (.13, y, .815), "Trim_Chrome", bevel=.008); k.box((.09, .06, .1), (.13, y - .003, .83), "@white"); [k.cyl(.018, .08, (-.17, y + q, .762), "@silver", 8) for q in (0, .05)]
            with k.at((-.02, y + .02, .87), 0): k.pic("menu_burger", .16, .2, (.0, 0, 0), 90) if False else None


def plate_food(k, loc, kind="burger"):
    with k.at(loc):
        k.lathe([(.07, 0), (.13, .012), (.135, .016), (.08, .006), (0, .005)], (0, 0, 0), "@white", 18)
        if kind == "burger": k.lathe([(.05, .008), (.055, .03)], (0, 0, 0), "@bread", 12); k.cyl(.06, .015, (0, 0, .03), "@lettuce", 10); k.cyl(.056, .02, (0, 0, .043), "@choco", 12); k.lathe([(.056, .062), (.05, .09), (.02, .108), (0, .11)], (0, 0, 0), "@bread", 12); [k.box((.008, .06, .008), (.085 + (i % 3) * .008, -.03 + i * .008, .02 + i * .002), "@yellow", yaw=i * 23) for i in range(8)]
        elif kind == "pie": k.add([(0, 0, .012), (.1, -.035, .012), (.1, .035, .012), (0, 0, .055), (.1, -.035, .055), (.1, .035, .055)], [(3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "@butter")
        elif kind == "coffee": k.lathe([(.03, .012), (.04, .06), (.042, .08), (.036, .08), (.033, .07), (0, .068)], (0, 0, 0), "@white", 12)
        elif kind == "eggs": [k.lathe([(.045, .008), (.03, .014), (0, .015)], (x, y, 0), "@white", 10) for x, y in ((-.03, -.03), (.03, .03))]; [k.lathe([(.018, .013), (.012, .024), (0, .027)], (x, y, 0), "@amber", 8) for x, y in ((-.03, -.03), (.03, .03))]; [k.box((.1, .018, .006), (.02, -.05 - i * .02, .012), "@brick", yaw=20 + i * 6) for i in range(2)]


for f_ in (booth, diner_table, plate_food): setattr(S, f_.__name__, f_)


def prop_row(k, name, loc, step, n, yaw=0): [k.prop(name, tuple(a + b * i for a, b in zip(loc, step)), yaw) for i in range(n)]


def cart(k, loc, yaw=0, n=1, nest=.32):
    """Row of nested shopping trolleys (wire baskets), first one at loc, looking along +X."""
    for i in range(n):
        with k.at(loc, yaw):
            with k.at((-i * nest, 0, 0)):
                T, B = [(.45, -.2, .95), (.45, .2, .95), (-.4, .28, 1.0), (-.4, -.28, 1.0)], [(.38, -.16, .5), (.38, .16, .5), (-.3, .23, .52), (-.3, -.23, .52)]; k.tube(T, .011, "Trim_Chrome", 5, True); k.tube(B, .008, "Trim_Chrome", 4, True); lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
                for a in range(4):
                    m = 5 if a % 2 == 0 else 9; a2 = (a + 1) % 4; [k.tube([lerp(T[a], T[a2], q / m), lerp(B[a], B[a2], q / m)], .004, "Trim_Chrome", 3) for q in range(m)]; k.tube([lerp(T[a], B[a], .5), lerp(T[a2], B[a2], .5)], .004, "Trim_Chrome", 3)
                [k.tube([lerp(B[0], B[3], q / 5), lerp(B[1], B[2], q / 5)], .004, "Trim_Chrome", 3) for q in range(1, 5)]; k.tube([(-.46, -.27, 1.03), (-.46, .27, 1.03)], .017, "@red", 7)
                for s in (-1, 1): k.tube([(-.42, s * .27, 1.02), (-.34, s * .25, .5), (-.3, s * .24, .2), (.42, s * .2, .14)], .012, "Trim_Chrome", 5); [k.cyl(.055, .03, (x, s * .22, .06), "@black", 8, axis="y") for x in (-.32, .4)]


def till(k, loc, yaw=0, n=1, L=2.7, col="@teal"):
    """Checkout lane: customers walk along +X on its -Y side; the clerk sits on the +Y side."""
    with k.at(loc, yaw):
        k.box((L, .62, .82), (0, 0, .43), "@offwhite", bevel=.015); k.box((L + .02, .64, .12), (0, 0, .5), col); k.box((L * .52, .46, .03), (-L * .2, -.02, .855), "@black"); k.box((L + .04, .05, .1), (0, -.32, .87), "Trim_Chrome", bevel=.01); k.box((L * .4, .6, .03), (L * .3, 0, .85), "Trim_Chrome"); k.box((.32, .4, .02), (L * .12, 0, .868), "@dark")
        with k.at((L * .1, .46, .84), -90): k.box((.06, .06, .3), (0, 0, .15), "@dark"); k.pic("s_till", .3, .19, (.03, 0, .38), 0, True, -12, None, .025, "@black")
        k.box((.08, .12, .16), (L * .02, -.3, .99), "@black", bevel=.01); k.box((.3, .5, 1.2), (-L * .5 + .1, .2, .6), "@offwhite") if False else None; k.tube([(L * .1, .32, .84), (L * .1, .32, 2.25)], .02, "Trim_Chrome", 6); k.box((.08, .34, .3), (L * .1, .32, 2.38), "Lamp_Inside"); k.letters(str(n), .2, (L * .1 + .045, .32, 2.38), 0, col, None, .004, "wide"); k.letters(str(n), .2, (L * .1 - .045, .32, 2.38), 180, col, None, .004, "wide")
        for i in range(3): k.box((.5, .16, .02), (-L * .28, -.0 + .42, .35 + i * .22), "@light"); [k.pbox(k.rng.choice(["pack_6", "pack_10", "bag_3", "pack_2"]), (.1, .1, .14), (-L * .28 - .19 + j * .125, .43, .43 + i * .22), "light", 90) for j in range(4)]
        k.stool((L * .1, .75, 0), .62, "@dark", .17); [k.box((.02, .28, .34), (L * .5 - .05, y, .72 - .1), "@offwhite") for y in (-.0,)]


def island(k, loc, yaw=0, L=2.4, W=1.2, fill=None, h=.72, skirt="Wood_Teak"):
    """Produce island: sloped crates of fruit on both sides."""
    with k.at(loc, yaw):
        k.box((W * .8, L - .1, h - .1), (0, 0, (h - .1) / 2 + .02), skirt); n = max(2, round(L / .62))
        for s in (0, 180):
            with k.at((0, 0, 0), s):
                for i in range(n):
                    with k.at((W * .27, -L / 2 + (i + .5) * L / n, h + .05), 0, 14): k.crate((0, 0, 0), 0, (W * .5, L / n - .03, .16), "@wood", fill[(i + (s > 0) * 2) % len(fill)])
        k.box((.03, L * .8, .03), (0, 0, h + .4), "@dark"); [k.box((.03, .03, .45), (0, q * L * .36, h + .2), "@dark") for q in (-1, 1)]


for f_ in (prop_row, cart, till, island): setattr(S, f_.__name__, f_)


def room(k, x0, x1, y0, y1, h, wall="@offwhite", floor="Tile_Checker", ceil="@white", z=.024, back=None, front=False):
    """Inside faces of a shop room that is only seen through its window (open towards +X)."""
    k.floor(x0, x1, y0, y1, floor, z); k.quad((x0, y1, h), (x1, y1, h), (x1, y0, h), (x0, y0, h), ceil); k.quad((x0, y0, 0), (x0, y1, 0), (x0, y1, h), (x0, y0, h), back or wall); k.quad((x1, y0, 0), (x0, y0, 0), (x0, y0, h), (x1, y0, h), wall); k.quad((x0, y1, 0), (x1, y1, 0), (x1, y1, h), (x0, y1, h), wall)


def surfboard(k, loc, yaw=0, h=2.2, c="@coral", c2="@ivory", lean=0, w=.52, fins=True):
    """Stands upright, its deck looks along yaw."""
    with k.at(loc, yaw, lean):
        n = 22; T = np.linspace(0, 1, n); W = lambda t: w / 2 * (sin(pi * min(1, .10 + .9 * t) ** .82)) ** .62 * (1 if t < 1 else 0); R_ = [(W(t), h * t) for t in T]; P = [(a, b) for a, b in R_] + [(-a, b) for a, b in R_[::-1][1:]]; Q = [(a * .84, h * .5 + (b - h * .5) * .97) for a, b in P]; m = len(P)
        k.add([(0, a, b) for a, b in P] + [(.032, a, b) for a, b in Q] + [(-.032, a, b) for a, b in Q], [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [((i + 1) % m, i, 2 * m + i, 2 * m + (i + 1) % m) for i in range(m)] + [tuple(range(m, 2 * m)), tuple(range(2 * m, 3 * m))[::-1]], c); k.box((.004, .014, h * .93), (.034, 0, h * .5), c2)
        for z0, z1 in ((.62, .70), (.72, .74)): k.slab([(-W(z0) * .82, h * z0), (W(z0) * .82, h * z0), (W(z1) * .82, h * z1), (-W(z1) * .82, h * z1)], .032, .036, c2, False, False)


def washer(k, loc, yaw=0, w=.7, h=1.02, d=.72, c="@white", dry=False):
    with k.at(loc, yaw):
        k.box((d, w - .02, h), (-d / 2, 0, h / 2), c, bevel=.015); z = h * .5; k.lathe([(.25, 0), (.25, .03), (.21, .045), (.185, .02)], (0, 0, 0), "Trim_Chrome", 22) if False else None
        with k.at((0, 0, z), 0, 90): k.lathe([(.25, 0), (.25, .03), (.215, .045), (.18, .03)], (0, 0, 0), "Trim_Chrome", 24); k.lathe([(.18, .03), (.12, .012), (0, .0)], (0, 0, 0), "@navy" if not dry else "@soot", 24)
        k.box((.05, .05, .1), (.045, -.2, z), "Trim_Chrome"); k.box((.012, w - .1, .14), (.006, 0, h - .12), "@silver"); k.cyl(.035, .03, (.02, w * .22, h - .12), "@dark", 12, axis="x"); k.box((.006, .18, .07), (.014, -.08, h - .12), "@black"); k.box((.008, .08, .02), (.017, -.1, h - .115), "@lime"); k.box((.04, w - .04, .06), (-.03, 0, .05), "@dark")


def guitar(k, loc, yaw=0, c="@crust", roll=0):
    with k.at(loc, yaw, 0, roll):
        R_ = [(0, -.27), (.09, -.262), (.155, -.215), (.185, -.14), (.175, -.06), (.135, .01), (.118, .055), (.128, .11), (.138, .16), (.115, .215), (.055, .24), (.02, .243)]; P = R_ + [(-x, z) for x, z in R_[::-1] if x]
        k.slab(P, 0, .08, c, False, "@brown"); k.cyl(.045, .004, (.083, 0, .05), "@black", 14, axis="x"); k.box((.02, .05, .62), (.085, 0, .5), "@choco"); k.box((.025, .075, .16), (.08, 0, .87), "@brown"); k.box((.015, .12, .03), (.085, 0, -.1), "@choco")


for f_ in (room, surfboard, washer, guitar): setattr(S, f_.__name__, f_)
