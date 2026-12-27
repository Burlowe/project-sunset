"""Shared parts of team downtown on top of Tools/art/kit.py.
Facade frame ("with k.face(a, b, z):"): local X points OUT of the wall, Y runs along the wall from a to b (0..L), Z up, so kit parts that look to +X fit as they are.
Opening frame (inside wall openings, from the kit): x along 0..w, y INTO the wall, z 0..h.
Material names that start with "@" are colour swatches or pictures ("@i:name", uv="unit") of the one material Clutter_Downtown."""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np
from mathutils import Vector, Matrix, Euler, geometry
from kit import Kit, ROOT, inset, rounded_rect, srgb, CLEAR
ATLAS = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/atlas.json")); CLUT = "Clutter_Downtown"; FONTS = UE_ROOT + "/Engine/Content/Slate/Fonts/Roboto-%s.ttf"
sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
LEAF = ["@leaf1", "@leaf2", "@leaf3", "@leaf4", "@leaf6"]; POTS = ["@terra", "@terra2", "@white", "@dgrey", "@teal", "@sand"]; CLOTH = ["@coral", "@aqua", "@yellow", "@white", "@navy", "@rose", "@mint", "@red", "@sky"]


REAL = dict(tree=("tree_ficus_s", .165, 0), palm=("palm_cluster_s", .52, 0), agave=("agave", .72, 0), fern=[("palm_cluster_s", .42, 0), ("grass_muhly", .6, 0)], bush=[("bush_hibiscus", .6, 0), ("bush_seagrape", .4, 0)], flower=[("flowers_lantana", 1.15, 1), ("flowers_pink", 1.2, 1), ("flowers_yellow", 1.15, 1), ("bush_hibiscus", .5, 0)])    # id, scale, fixed scale?


class DT(Kit):
    def __init__(s, id, **k):
        super().__init__(id, "downtown", **k); s.rng = random.Random(id); s.P = dict(frame="Trim_White", metal="Metal_Grey", dark="Metal_Dark", glass="Glass_Window", clear="Glass_Store", lamp="Lamp_Warm", roof="Roof_White")

        s.tall = False; s.far = False; s.stats = {}                                       # far = simple versions (upper floors)
        for n in ("ac", "plant", "balcony", "facade", "grail", "breeze", "hvac", "slab", "towel", "bike", "chair", "table", "planter", "text", "lamp_wall", "railing", "flight", "rooftop", "door", "trail"): setattr(s, n, s._count(n, getattr(s, n)))

    def _count(s, n, fn):
        def w(*a, **k):
            b = len(s.f); r = fn(*a, **k); s.stats[n] = s.stats.get(n, 0) + sum(max(1, len(q) - 2) for q in s.f[b:]) if len(s.f) - b < 60000 else 0; return r
        return w

    # ---- swatch materials
    def add(s, verts, faces, mat, uv=None, smooth=False):
        if mat[0] != "@": return super().add(verts, faces, mat, uv, smooth)
        c = ATLAS[mat[1:]]; W = []
        for f in faces:
            if len(c) == 4 and len(f) == 4 and uv == "unit": W.append([(c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3])]); continue
            if len(c) == 4: c = [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]
            P = [Vector(verts[i]) for i in f]; o = P[0]; e = (P[1] - o); e = e.normalized() if e.length > 1e-6 else Vector((1, 0, 0)); n = geometry.normal(P) if len(P) > 2 else Vector((0, 0, 1)); q = n.cross(e)
            W.append([(c[0] + max(-.01, min(.01, (p - o).dot(e) * .003)), c[1] + max(-.01, min(.01, (p - o).dot(q) * .003))) for p in P])
        super().add(verts, faces, CLUT, W, smooth)

    def pic(s, name, w, h, loc, yaw=0, frame=None, d=.03):
        """Flat picture from the clutter texture, front to +X of the local frame, loc = centre."""
        with s.at(loc, yaw):
            if frame: s.box((d, w + .05, h + .05), (-d / 2 - .002, 0, 0), frame)
            s.add([(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)], [(0, 1, 2, 3)], "@i:" + name, "unit")

    def sign(s, mat, w, h, loc, yaw=0, depth=.08, frame="@black", double=False): super().sign(mat, w, h, loc, yaw, depth, frame, double)

    # ---- walls
    def prism(s, poly, z0, z1, mat, top=None, bottom=None, smooth=False, bevel=0.0): super().prism(poly, z0, z1, mat, top, z0 > .3 if bottom is None else bottom, smooth, bevel)      # hanging pieces get an underside

    def face(s, a, b, z=0):
        return s.at((a[0], a[1], z), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90)

    def out(s): return s.at((0, 0, 0), -90)                       # from the opening frame to the facade frame (X out, Y along)

    def facade(s, a, b, z0, z1, mat, ops=(), rev=.28, reveal=None):
        """Like Kit.wall but only the outside and the reveals. ops: (u0, u1, v0, v1, fn or None) with fn(k, w, h, rev)."""
        L = math.hypot(b[0] - a[0], b[1] - a[1]); H = z1 - z0; r = reveal or mat
        with s.at((a[0], a[1], z0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            us = sorted({0, L, *[o[0] for o in ops], *[o[1] for o in ops]}); vs = sorted({0, H, *[o[2] for o in ops], *[o[3] for o in ops]})
            for i in range(len(us) - 1):
                if us[i + 1] - us[i] < 1e-4: continue
                run = None
                for j in range(len(vs) - 1):
                    u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2; solid = not any(o[0] < u < o[1] and o[2] < v < o[3] for o in ops)
                    if solid: run = [run[0] if run else vs[j], vs[j + 1]]
                    if run and (not solid or j == len(vs) - 2): s.quad((us[i], 0, run[0]), (us[i + 1], 0, run[0]), (us[i + 1], 0, run[1]), (us[i], 0, run[1]), mat); run = None
            for u0, u1, v0, v1, *fn in ops:
                s.quad((u0, 0, v0), (u0, rev, v0), (u0, rev, v1), (u0, 0, v1), r); s.quad((u1, rev, v0), (u1, 0, v0), (u1, 0, v1), (u1, rev, v1), r); s.quad((u0, rev, v1), (u1, rev, v1), (u1, 0, v1), (u0, 0, v1), r)
                if v0 > 0: s.quad((u0, 0, v0), (u1, 0, v0), (u1, rev, v0), (u0, rev, v0), r)
                if fn and fn[0]:
                    with s.at((u0, 0, v0)): fn[0](s, u1 - u0, v1 - v0, rev)

    def block(s, x0, x1, y0, y1, z0, z1, mat, ops=None, rev=.28, reveal=None, top=None):
        """Four walls; ops: dict with "X" (front), "Y" (left, +y), "x" (back), "y" (right) lists. Walls run counter-clockwise."""
        o = ops or {}
        for c, a, b in (("X", (x1, y0), (x1, y1)), ("Y", (x1, y1), (x0, y1)), ("x", (x0, y1), (x0, y0)), ("y", (x0, y0), (x1, y0))): s.facade(a, b, z0, z1, mat, o.get(c, ()), rev, reveal)
        if top: s.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), top)

    def slab(s, poly, z, t, mat, soffit=None, bevel=.03):
        """Floor plate with its TOP at z."""
        s.prism(poly, z - t, z, mat, bevel=bevel); a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); P = list(poly) if a > 0 else list(poly)[::-1]; s.add([(*p, z - t) for p in P], [tuple(range(len(P)))[::-1]], soffit or mat)

    # ---- windows (opening frame)
    def win(s, frame=None, glass=None, n=None, sill=True, fw=.06, y=.2, transom=0, mull=.05, slide=False, bars=0):
        fr, gl = frame or s.P["frame"], glass or s.P["glass"]
        def f(k, w, h, t):
            m = n or max(1, round(w / 1.05)); B = "zZyXx"
            for x in (fw / 2, w - fw / 2): k.box((fw, .07, h), (x, y, h / 2), fr, faces="yXx")
            for z in (fw / 2, h - fw / 2): k.box((w - 2 * fw, .07, fw), (w / 2, y, z), fr, faces="zZy")
            for i in range(1, m): k.box((mull, .06, h - 2 * fw), (w * i / m, y - (.02 if slide and i % 2 else 0), h / 2), fr, faces="yXx")
            if transom: k.box((w - 2 * fw, .06, mull), (w / 2, y, h - transom), fr, faces="zZy")
            for i in range(bars): k.box((w - 2 * fw, .03, .022), (w / 2, y - .02, h * (i + 1) / (bars + 1)), fr, faces="zZy")
            k.quad((fw, y, fw), (w - fw, y, fw), (w - fw, y, h - fw), (fw, y, h - fw), gl)
            if sill: k.box((w + .14, y + .08, .05), (w / 2, y / 2 - .06, -.02), fr if sill is True else sill, bevel=.008)
        return f

    def jalousie(s, frame=None, n=None):
        """Florida louvre window: tilted glass slats."""
        fr = frame or s.P["frame"]
        def f(k, w, h, t):
            k.quad((0, .2, 0), (w, .2, 0), (w, .2, h), (0, .2, h), s.P["glass"]); m = n or max(1, round(w / .8))
            for i in range(m + 1): k.box((.05, .09, h), (.025 + (w - .05) * i / m, .15, h / 2), fr, faces="yXx")
            for z in (.02, h - .02): k.box((w, .09, .05), (w / 2, .15, z), fr, faces="zZy")
            c = int(h / .14)
            for i in range(c): z = .06 + (h - .1) * (i + .5) / c; k.add([(.05, .10, z - .05), (w - .05, .10, z - .05), (w - .05, .16, z + .05), (.05, .16, z + .05)], [(0, 1, 2, 3)], s.P["glass"]); k.box((w - .1, .012, .012), (w / 2, .098, z - .05), fr, faces="zZy")
            k.box((w + .12, .22, .05), (w / 2, .05, -.02), fr, bevel=.008)
        return f

    def shutter(s, mat, frame=None, openf=.5):
        """Louvred wooden sliding shutter over a window: covers a share of it."""
        w0 = s.win(frame)
        def f(k, w, h, t):
            w0(k, w, h, t); sw = w * openf; k.box((sw, .03, .06), (sw / 2, .02, .05), mat); k.box((sw, .03, .06), (sw / 2, .02, h - .04), mat); [k.box((.06, .04, h - .02), (x, .02, h / 2), mat) for x in (.03, sw - .03)]; c = int(h / .09); [k.box((sw - .1, .025, .05), (sw / 2, .02, .1 + (h - .18) * i / c), mat, faces="yZz") for i in range(c)]
        return f

    def door(s, leaf="Metal_Dark", frame=None, kind="flush", num=None, transom=0):
        """Closed door in an opening. kind: flush, panel, glass, louver."""
        fr = frame or s.P["frame"]
        def f(k, w, h, t):
            y = .14; H = h - transom
            for x in (.03, w - .03): k.box((.06, .12, h), (x, y, h / 2), fr)
            k.box((w - .12, .12, .06), (w / 2, y, h - .03), fr)
            if transom: k.box((w - .12, .1, .05), (w / 2, y, H), fr); k.quad((.06, y, H), (w - .06, y, H), (w - .06, y, h - .06), (.06, y, h - .06), s.P["glass"])
            n = 2 if w > 1.5 else 1; lw = (w - .12) / n
            for i in range(n):
                x0 = .06 + i * lw; c = x0 + lw / 2
                if kind == "glass":
                    for x in (x0 + .05, x0 + lw - .05): k.box((.09, .045, H - .06), (x, y, H / 2 - .02), leaf)
                    for z, hh in ((.12, .24), (H - .11, .1)): k.box((lw - .18, .045, hh), (c, y, z), leaf)
                    k.quad((x0 + .09, y, .24), (x0 + lw - .09, y, .24), (x0 + lw - .09, y, H - .16), (x0 + .09, y, H - .16), s.P["clear"])
                else:
                    k.box((lw - .01, .045, H - .05), (c, y + .02, H / 2 - .015), leaf, bevel=.004)
                    if kind == "panel":
                        for z0, z1 in ((.18, .95), (1.1, H - .22)): [k.box((lw * .34, .02, z1 - z0), (c + q * lw * .21, y - .008, (z0 + z1) / 2), leaf, bevel=.009) for q in (-1, 1)]
                    if kind == "louver": [k.box((lw * .7, .02, .03), (c, y - .01, .3 + i_ * .06), leaf, faces="zZy") for i_ in range(12)]
                    if kind == "flush": k.box((lw - .1, .01, .22), (c, y - .006, .14), "Trim_Aluminium" if "Trim_Aluminium" in k.names else "@steel")
                hx = x0 + (.1 if (i or n == 1 and num is None) else lw - .1); k.box((.05, .02, .16), (hx, y - .012, 1.03), "@chrome"); k.tube([(hx, y - .02, 1.05), (hx, y - .065, 1.05), (hx + (.12 if hx < c else -.12), y - .065, 1.05)], .011, "@chrome", 6)
            k.box((w, t, .02), (w / 2, t / 2, .004), "@steel")
        return f

    def louvers(s, mat=None, gap=.12):
        m = mat or s.P["metal"]
        def f(k, w, h, t):
            k.quad((0, .22, 0), (w, .22, 0), (w, .22, h), (0, .22, h), "@tar"); n = int(h / gap)
            for i in range(n): z = (i + .5) * h / n; k.add([(0, .02, z - gap * .5), (w, .02, z - gap * .5), (w, .15, z + gap * .45), (0, .15, z + gap * .45), (0, .02, z - gap * .5 - .012), (w, .02, z - gap * .5 - .012)], [(0, 1, 2, 3), (4, 5, 1, 0)], m)
            for i in range(1, max(1, round(w / 1.5))): k.box((.04, .05, h), (w * i / round(w / 1.5), .03, h / 2), m)
            for x in (.02, w - .02): k.box((.05, .06, h), (x, 0, h / 2), m)
            for z in (.02, h - .02): k.box((w, .06, .05), (w / 2, 0, z), m)
        return f

    def roller(s, mat="Metal_Grey", up=0.0):
        """Garage roller door, up = open share."""
        def f(k, w, h, t):
            n = int(h * (1 - up) / .16)
            for i in range(n): z = h - (h * (1 - up)) + (i + .5) * h * (1 - up) / n; k.box((w - .1, .03, .145), (w / 2, .16, z), mat, bevel=.012)
            k.quad((0, .18, h * up), (w, .18, h * up), (w, .18, h), (0, .18, h), mat)
            for x in (.05, w - .05): k.box((.1, .12, h), (x, .14, h / 2), s.P["dark"])
            k.box((w, .26, .35), (w / 2, .14, h - .17), s.P["dark"], bevel=.02); k.box((w - .1, .05, .06), (w / 2, .16, h * up + .03), "@tar")
        return f

    def shopfront(s, fit=None, door=None, frame="Metal_Dark", plinth=.4, base=None, transom=.55, depth=3.2, dw=1.1, col=1.5, y=.12, wall="@cream", floor="@sand"):
        """Shop window with clear glass and a room with goods behind it. door: x position of the (closed) glass door or None. fit(k, w, d, h): goods in the facade frame (X out; room x -d..0, y 0..w)."""
        def f(k, w, h, t):
            z0 = plinth; b = base or frame; segs = [(0, w)] if door is None else [(0, door), (door + dw, w)]
            for a, c in segs:
                if c - a < .1: continue
                if plinth: k.box((c - a, .16, plinth), ((a + c) / 2, y, plinth / 2), b); k.box((c - a + .02, .24, .05), ((a + c) / 2, y - .02, plinth + .01), frame)
                n = max(1, round((c - a) / col))
                for i in range(n + 1): k.box((.055, .08, h - z0), (a + .0275 + (c - a - .055) * i / n, y, (h + z0) / 2), frame)
                for z in (h - .03, h - transom): k.box((c - a, .08, .06), ((a + c) / 2, y, z), frame)
                k.quad((a, y, z0), (c, y, z0), (c, y, h), (a, y, h), s.P["clear"])
            if door is not None:
                with k.at((door, 0, 0)): s.door(frame, frame, "glass", 1, transom)(k, dw, h, t)
                k.box((dw + .3, .8, .015), (door + dw / 2, -.45, .012), "@dgrey")
            with k.out():
                s.room(-depth, -y - .06, 0, w, 0, h + .15, wall, floor); fit and fit(k, w, depth, h)
        return f

    def room(s, x0, x1, y0, y1, z0, z1, wall="@cream", floor="@sand", ceil="@white", lamps=True, mats=None):
        """Inside of a closed box, open at x1 (the window side). Not walkable: scenery behind glass."""
        s.quad((x0, y0, z0 + .01), (x1, y0, z0 + .01), (x1, y1, z0 + .01), (x0, y1, z0 + .01), floor); s.quad((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1), ceil); s.quad((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1), wall)
        s.quad((x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0), wall); s.quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), wall)
        if lamps:
            n = max(1, round((y1 - y0) / 2.2))
            for i in range(n): s.box((abs(x1 - x0) * .55, .14, .05), ((x0 + x1) / 2, y0 + (y1 - y0) * (i + .5) / n, z1 - .04), s.P.get("inside", "Lamp_Inside"), faces="zXxYy")

    def rustic(s, a, b, z0, z1, h, mat, ops=(), rev=.35, gap=.05, d=.05):
        """Ashlar wall: courses of height h with real grooves. Openings (u0, u1, v0, v1, fn) with v on whole courses."""
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = round((z1 - z0) / h); h = (z1 - z0) / n
        with s.at((a[0], a[1], z0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            for i in range(n):
                c = (i + .5) * h; cut = sorted((o[0], o[1]) for o in ops if o[2] - .01 < c < o[3] + .01); u = 0; run = []
                for p, q in cut + [(L, L)]:
                    if p > u + .01: run.append((u, p))
                    u = max(u, q)
                v0, v1 = i * h, (i + 1) * h - gap
                for p, q in run: s.quad((p, 0, v0), (q, 0, v0), (q, 0, v1), (p, 0, v1), mat); s.quad((p, 0, v1), (q, 0, v1), (q, d, v1), (p, d, v1), mat); s.quad((p, d, v1), (q, d, v1), (q, d, v1 + gap), (p, d, v1 + gap), mat); s.quad((p, d, v1 + gap), (q, d, v1 + gap), (q, 0, v1 + gap), (p, 0, v1 + gap), mat)
            for u0, u1, v0, v1, *fn in ops:
                s.quad((u0, 0, v0), (u0, rev, v0), (u0, rev, v1), (u0, 0, v1), mat); s.quad((u1, rev, v0), (u1, 0, v0), (u1, 0, v1), (u1, rev, v1), mat); s.quad((u0, rev, v1), (u1, rev, v1), (u1, 0, v1), (u0, 0, v1), mat)
                if v0 > 0: s.quad((u0, 0, v0), (u1, 0, v0), (u1, rev, v0), (u0, rev, v0), mat)
                if fn and fn[0]:
                    with s.at((u0, 0, v0)): fn[0](s, u1 - u0, v1 - v0, rev)

    def column(s, loc, r, h, mat, flutes=20, base=None, seg=4):
        """Fluted column with entasis, moulded base and a stylised capital."""
        x, y, z = loc; b = base or mat; s.box((r * 2.9, r * 2.9, r * .5), (x, y, z + r * .25), b, bevel=.03); s.lathe([(r * 1.36, r * .5), (r * 1.42, r * .62), (r * 1.36, r * .78), (r * 1.18, r * .86), (r * 1.16, r * .95), (r * 1.24, r * 1.04), (r * 1.18, r * 1.16), (r * 1.02, r * 1.24)], (x, y, z), b, 40)
        z0, z1 = z + r * 1.24, z + h - r * 1.9; n = flutes * seg; V = []; lv = np.linspace(0, 1, 9)
        for t in lv:
            R = r * (1 - .14 * t**1.8)
            for i in range(n): a = 2 * pi * i / n; q = (i % seg) / seg; V.append((x + (R - .085 * r * sin(pi * q)) * cos(a), y + (R - .085 * r * sin(pi * q)) * sin(a), z0 + (z1 - z0) * t))
        s.add(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(lv) - 1) for i in range(n)], mat, smooth=True)
        k_ = r * .86; s.lathe([(k_, z1 - .01), (k_ * 1.1, z1 + r * .05), (k_ * 1.1, z1 + r * .16), (k_, z1 + r * .22), (k_, z1 + r * .5), (k_ * 1.12, z1 + r * .8), (k_ * 1.42, z1 + r * 1.2), (k_ * 1.5, z1 + r * 1.36), (k_ * 1.42, z1 + r * 1.45)], (x, y, 0), mat, 40); s.box((r * 2.75, r * 2.75, r * .46), (x, y, z1 + r * 1.67), mat, bevel=.03)
        for i in range(12): a = 2 * pi * i / 12; s.box((.05, r * .26, r * .5), (x + cos(a) * k_ * 1.13, y + sin(a) * k_ * 1.13, z1 + r * .72), mat, bevel=.02, yaw=math.degrees(a))

    def arrow(s, x, y, yaw=0, L=2.6, c="@white", z=.018):
        with s.at((x, y, z), yaw): s.add([(-L / 2, -.09, 0), (L * .12, -.09, 0), (L * .12, .09, 0), (-L / 2, .09, 0), (L * .1, -.38, 0), (L / 2, 0, 0), (L * .1, .38, 0)], [(0, 1, 2, 3), (4, 5, 6)], c)

    # ---- curtain walls
    def curtain(s, pts, z0, nf, fh, glass, clip=None, step=1.5, tilt=.009, band=None, zoff=0.0):
        """Glass panels along a polyline (outside on the right of the way), every panel tilted a hair so that reflections break. clip(z) -> smallest y that stays. band: (material, height, out) at the foot of every floor.
        Returns nodes [(point, normal, u)] for mullions."""
        g = s.rng; u = 0; N = []; m = len(pts)
        for q in range(m - 1):
            a, b = Vector(pts[q]), Vector(pts[q + 1]); L = (b - a).length; d = (b - a) / L; o = Vector((d.y, -d.x)); n = max(1, round(L / step)); V, F, U = [], [], []; VB, FB = [], []
            for i in range(n):
                ua, ub = L * i / n, L * (i + 1) / n; N.append((a + d * ua, o, u + ua))
                for f in range(nf):
                    za, zb = z0 + f * fh, z0 + (f + 1) * fh; P = [(ua, za), (ub, za), (ub, zb), (ua, zb)]; hb = [(ua, za), (ub, za), (ub, za + band[1]), (ua, za + band[1])] if band else None
                    if clip: P = s._cut(P, a.y, d.y, za, zb, clip); hb = hb and s._cut(hb, a.y, d.y, za, zb, clip)
                    if len(P) < 3: continue
                    ta, tb = g.uniform(-tilt, tilt), g.uniform(-tilt, tilt); c0, c1 = (ua + ub) / 2, (za + zb) / 2; i0 = len(V)
                    for uu, zz in P: h = ta * (uu - c0) / step + tb * (zz - c1) / fh; w = a + d * uu + o * h; V.append((w.x, w.y, zz)); 
                    F.append(tuple(range(i0, i0 + len(P)))); U.append([(u + uu, zz + zoff) for uu, zz in P])
                    if hb and len(hb) > 2: j0 = len(VB); VB += [(*(a + d * uu + o * band[2]), zz) for uu, zz in hb]; FB.append(tuple(range(j0, j0 + len(hb))))
            s.add(V, F, glass, U); band and VB and s.add(VB, FB, band[0]); u += L
        N.append((Vector(pts[-1]), N[-1][1], u)); return N

    def _cut(s, P, y0, dy, za, zb, clip):
        """Keeps the part of a panel (u, z) whose y = y0 + dy * u lies above the line clip(za)..clip(zb)."""
        ya, yb = clip(za), clip(zb); f = lambda p: y0 + dy * p[0] - (ya + (yb - ya) * (p[1] - za) / (zb - za)); out = []
        for p, q in zip(P, P[1:] + P[:1]):
            a, b = f(p), f(q)
            if a >= 0: out.append(p)
            if a * b < 0: t = a / (a - b); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        R = []
        for p in out:
            if not R or math.hypot(p[0] - R[-1][0], p[1] - R[-1][1]) > .01: R.append(p)
        return R

    def mullions(s, nodes, z0, top, w, d, mat, back=.04, skip=None):
        """Long upright bars on curtain nodes; top: height or function(point)."""
        for i, (p, o, u) in enumerate(nodes):
            z1 = top(p) if callable(top) else top
            if z1 - z0 < .3 or (skip and skip(i)): continue
            c = p + o * ((d - back) / 2); s.box((d + back, w, z1 - z0), (c.x, c.y, (z0 + z1) / 2), mat, yaw=math.degrees(math.atan2(o.y, o.x)), faces="XxyYZ")

    def ledge(s, pts, z, d, t, mat, back=.05, closed=False): s.sweep([(-back, -t), (d, -t), (d, 0), (-back, 0)], [(p[0], p[1], z) for p in pts], mat, closed)

    def gridwall(s, a, b, z0, nf, fh, nb, mat, glass, pier=.6, beam=.62, depth=.85, wave=(.8, .35, 0), cap=0.0, skip=()):
        """Sculpted precast grid: every cell has splayed reveals that change over the wall. skip: cells (bay, floor) left open (bay, floor from 0)."""
        L = math.hypot(b[0] - a[0], b[1] - a[1]); bw = L / nb; H = nf * fh; c = .07; fr = s.P["dark"]
        with s.at((a[0], a[1], z0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            for i in range(nb + 1): u0, u1 = max(0, i * bw - pier / 2), min(L, i * bw + pier / 2); s.quad((u0, 0, 0), (u1, 0, 0), (u1, 0, H + cap), (u0, 0, H + cap), mat)
            for i in range(nb):
                u0, u1 = i * bw + pier / 2, (i + 1) * bw - pier / 2; cap and s.quad((u0, 0, H), (u1, 0, H), (u1, 0, H + cap), (u0, 0, H + cap), mat)
                for f in range(nf):
                    v0, v1 = f * fh + beam, (f + 1) * fh; s.quad((u0, 0, f * fh), (u1, 0, f * fh), (u1, 0, v0), (u0, 0, v0), mat)
                    if (i, f) in skip: continue
                    q = .5 + .5 * sin(i * wave[0] + f * wave[1] + wave[2]); l, r_ = .1 + .75 * q, .1 + .75 * (1 - q); R0 = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; R1 = [(u0 + c, v0 + c), (u1 - c, v0 + c), (u1 - c, v1 - c), (u0 + c, v1 - c)]; R2 = [(u0 + l, v0 + .28), (u1 - r_, v0 + .28), (u1 - r_, v1 - .16), (u0 + l, v1 - .16)]
                    V = [(x, 0, z) for x, z in R0] + [(x, c, z) for x, z in R1] + [(x, depth, z) for x, z in R2]; s.add(V, [(k_ * 4 + j, (k_ + 1) * 4 + j, (k_ + 1) * 4 + (j + 1) % 4, k_ * 4 + (j + 1) % 4)[::-1] for k_ in range(2) for j in range(4)], mat)
                    g0, g1, h0, h1 = R2[0][0], R2[1][0], R2[0][1], R2[2][1]; s.quad((g0, depth - .02, h0), (g1, depth - .02, h0), (g1, depth - .02, h1), (g0, depth - .02, h1), glass); s.box((.07, .12, h1 - h0), (g0 + (g1 - g0) * (.62 if q > .5 else .38), depth - .07, (h0 + h1) / 2), fr, faces="yxX"); s.box((g1 - g0, .1, .07), ((g0 + g1) / 2, depth - .06, h1 - .62), fr, faces="yzZ")

    def edgeplant(s, a, b, z, w=.85, h=.7, mat="Stone_Lime", trail=1.1, tree=0, kinds=("bush", "fern", "flower", "agave", "bush"), step=.85, size=.85):
        """Planter along a roof edge from a to b (outside on the right), plants hang over the edge."""
        with s.face(a, b, z):
            L = math.hypot(b[0] - a[0], b[1] - a[1]); s.box((w, L, h), (-w / 2, L / 2, h / 2), mat, bevel=.03); s.quad((-w + .1, .1, h + .005), (-.1, .1, h + .005), (-.1, L - .1, h + .005), (-w + .1, L - .1, h + .005), "@soil"); n = max(1, int((L - .3) / step))
            for i in range(n):
                y = .15 + (L - .3) * (i + .5) / n
                if tree and i % tree == tree // 2: s.plant("tree", (-w / 2, y, h), 2.6 + .8 * s.rng.random(), None, 220)
                else: s.plant(s.rng.choice(kinds), (-w / 2 + s.rng.uniform(-.1, .1), y, h), size * s.rng.uniform(.7, 1.2))
            trail and s.trail((-.02, .2, h), (-.02, L - .2, h), trail, int(L * 1.7))

    def greenwall(s, w, h, n=500, d=.12):
        """Vertical garden in the facade frame, y 0..w, z 0..h."""
        s.box((d, w, h), (d / 2, w / 2, h / 2), "@leafd"); g = s.rng; by = {}
        for _ in range(n):
            y, z = g.uniform(.05, w - .05), g.uniform(.05, h); m = LEAF[int((sin(y * 1.7) + sin(z * 2.1 + y) + 2) * 1.2) % 5] if g.random() < .75 else g.choice(["@leaf5", "@leafy", "@rose", "@leaf2"]); a = g.uniform(-.6, .6); q = g.uniform(.13, .28); V, F = by.setdefault(m, ([], [])); i = len(V); V += [(d, y - q * .35, z), (d + .02, y + q * .35, z), (d + q * .75, y + a * q, z - q * .8), (d + q * .5, y, z + .03)]; F += [(i, i + 3, i + 2), (i + 3, i + 1, i + 2)]
        for m, (V, F) in by.items(): s.add(V, [f[::-1] for f in F] + [], m); s.add([(x - .003, y, z) for x, y, z in V], F, m)

    def revolving(s, loc, yaw=0, r=1.35, h=2.7, mat="Metal_Dark"):
        with s.at(loc, yaw):
            s.cyl(r + .08, .5, (0, 0, h), mat, 36); s.cyl(r + .1, .02, (0, 0, .004), "@dgrey", 36); s.cyl(r - .2, .02, (0, 0, h - .02), s.P["lamp"], 28)
            for a0 in (50, 230): s.cyl(r, h, (0, 0, 0), s.P["clear"], 10, caps=False, arc=(a0, a0 + 80)); s.cyl(r + .02, .1, (0, 0, .01), mat, 10, caps=False, arc=(a0, a0 + 80)); [s.box((.09, .09, h), (r * cos(rad(q)), r * sin(rad(q)), h / 2), mat, yaw=q) for q in (a0, a0 + 80)]
            s.cyl(.06, h, (0, 0, 0), mat, 10)
            for i in range(4):
                with s.at((0, 0, 0), 22 + 90 * i): s.box((r - .1, .05, .12), (r / 2, 0, .08), mat); s.box((r - .1, .05, .1), (r / 2, 0, h - .06), mat); s.box((.06, .05, h), (r - .06, 0, h / 2), mat); s.quad((.06, 0, .14), (r - .09, 0, .14), (r - .09, 0, h - .1), (.06, 0, h - .1), s.P["clear"]); s.tube([(r - .3, .07, .9), (r - .3, .07, 1.5)], .015, "@chrome", 6)

    def flag(s, loc, c, h=8, yaw=20):
        with s.at(loc, yaw):
            s.cyl(.07, h, (0, 0, 0), "@lgrey", 10, r2=.035); s.lathe([(.06, h), (.08, h + .06), (0, h + .14)], (0, 0, 0), "@gold", 8); s.cyl(.14, .12, (0, 0, 0), "@dgrey", 10); V = [(0, .05 + 1.7 * i / 7, h - .15 - 1.1 * j - .12 * (i / 7)**1.5) for i in range(8) for j in range(2)]; V = [(.13 * sin(y * 4.4) * min(1, y), y, z) for _, y, z in V]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(7)]; s.add(V, F, c, smooth=True); s.add([(x - .006, y, z) for x, y, z in V], [f[::-1] for f in F], c, smooth=True)

    def bmu(s, loc, yaw=0):
        """Window cleaning crane on a roof."""
        with s.at(loc, yaw): s.box((2.2, 1.6, .3), (0, 0, .35), "@dgrey", bevel=.03); [s.cyl(.2, .16, (a * .8, b * .7, .2), "@black", 10, axis="y") for a in (-1, 1) for b in (-1, 1)]; s.box((1.0, .9, 1.8), (-.2, 0, 1.4), "@white", bevel=.05); s.cyl(.22, .7, (0, 0, 2.3), "@dgrey", 12); s.box((5.6, .35, .4), (1.9, 0, 3.0), "@white", bevel=.03); s.box((.9, .7, .7), (-1.3, 0, 3.0), "@dgrey", bevel=.03); s.box((.3, 2.4, .2), (4.6, 0, 2.95), "@white"); [s.tube([(4.6, q * 1.1, 2.9), (4.6, q * 1.1, .8)], .01, "@dgrey", 4) for q in (-1, 1)]; s.box((.7, 2.6, .1), (4.6, 0, .4), "@yellow"); s.railing([(4.3, -1.25, .4), (4.9, -1.25, .4), (4.9, 1.25, .4), (4.3, 1.25, .4), (4.3, -1.25, .4)], .95, "@yellow", "horizontal", r=.02)

    # ---- greenery
    def leaf(s, p, az, el, L, w, mat, droop=.6, n=3, fold=.25):
        """One bent blade from p."""
        flat = w < .11 or s.far; n = max(1, n - 1) if s.far else n; A = Vector((cos(az), sin(az), 0)); S = Vector((-sin(az), cos(az), 0)); q = Vector(p); V = []; e = el
        for i in range(n + 1):
            t = i / n; ww = w * (.35 + 1.3 * t if t < .5 else 1) * (1 - t**2.2) * .5 + .002; up = Vector((0, 0, ww * fold)); V += [q - S * ww + up, q + S * ww + up] if flat else [q - S * ww + up, q.copy(), q + S * ww + up]; q = q + (A * cos(e) + Vector((0, 0, sin(e)))) * (L / n); e -= droop * 1.6 / n
        F = [(i * 2 + 1, i * 2, i * 2 + 2, i * 2 + 3) for i in range(n)] if flat else [f for i in range(n) for f in ((i * 3 + 1, i * 3, i * 3 + 3, i * 3 + 4), (i * 3 + 2, i * 3 + 1, i * 3 + 4, i * 3 + 5))]; m = len(V); V += [v - Vector((0, 0, .004)) for v in V]; s.add(V, F + [tuple(m + j for j in f[::-1]) for f in F], mat, smooth=True)

    def leaves(s, c, r, n, mats, size=.12, flat=0):
        """Cloud of small leaves in the ellipsoid shell c, r (3 radii)."""
        g = s.rng; by = {}
        for _ in range(n):
            a, u = g.random() * 2 * pi, g.uniform(-.75, 1); q = math.sqrt(max(0, 1 - u * u)); d = Vector((q * cos(a), q * sin(a), u)); p = Vector((c[0] + d.x * r[0] * g.uniform(.82, 1.12), c[1] + d.y * r[1] * g.uniform(.82, 1.12), c[2] + d.z * r[2] * g.uniform(.82, 1.12))); z = size * g.uniform(.7, 1.3)
            t = d.cross(Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-.3, 1)))).normalized(); b = (d + Vector((g.uniform(-.5, .5), g.uniform(-.5, .5), g.uniform(-.2, .7)))).normalized(); m = g.choice(mats); V, F = by.setdefault(m, ([], [])); i = len(V); nn = t.cross(b) * .004
            P = [p, p + b * z * .5 - t * z * .3 + nn * 5, p + b * z * .5 + t * z * .3 + nn * 5, p + b * z]; V += P + [q - nn for q in P]; F += [(i, i + 2, i + 1), (i + 1, i + 2, i + 3), (i + 4, i + 5, i + 6), (i + 5, i + 7, i + 6)]
        for m, (V, F) in by.items(): s.add(V, F, m, smooth=True)

    def pot(s, r, h, mat, loc=(0, 0, 0)): s.lathe([(r * .68, 0), (r * .74, .01), (r * .96, h * .86), (r * 1.06, h * .88), (r * 1.06, h), (r * .9, h), (r * .88, h * .9), (0, h * .9)], loc, mat, 9 if s.far else 14)

    def plant(s, kind, loc, size=1.0, pot=None, n=None):
        """palm, agave, snake, bush, flower, fern, banana, tree, cactus, trail; size = height over the pot in m. pot: (radius, height, material) or None."""
        g = s.rng; x, y, z = loc
        q = REAL.get(kind) if not s.far or kind == "tree" else None
        if q and size >= .55 and ((s.stack[-1] @ Vector(loc)).z < 7.5 or kind == "tree"):                        # near the ground: the props team's plants
            if pot: s.pot(*pot, loc); z += pot[1] * .88
            q = q[int(g.random() * len(q))] if isinstance(q, list) else q; s.prop(q[0], (x, y, z), round(g.random() * 360), round((q[1] if q[2] else size * q[1]) * g.uniform(.92, 1.08), 3)); return
        if s.far: n = dict(palm=7, banana=5, agave=10, snake=7, fern=9, bush=42, flower=48, tree=150).get(kind, n) if n is None else max(4, int(n * .6))
        if pot: s.pot(*pot, loc); z += pot[1] * .9
        with s.at((x, y, z), g.random() * 360):
            if kind == "palm":
                m = n or 11
                for i in range(m):
                    az = 2 * pi * i / m + g.uniform(-.25, .25); el = g.uniform(.75, 1.4); L = size * g.uniform(.8, 1.1); c = g.choice(LEAF[:2] + ["@leaf4"]); p = Vector((0, 0, 0)); e = el; rib = [p.copy()]
                    for j in range(5 if s.far else 7):
                        p = p + Vector((cos(az) * cos(e), sin(az) * cos(e), sin(e))) * (L / (4 if s.far else 6)); e -= (.36 if s.far else .24) + (1.4 - el) * .1; rib.append(p.copy())
                        if j: ww = L * .3 * (1 - (j / (5.6 if s.far else 7.6))**2); [s.leaf(p, az + sd * (1.0 - j * .07), e + .25, ww, ww * .24 + .014, c, .5, 1) for sd in (-1, 1)]
                    s.tube(rib, .006 + size * .003, "@leaf5", 3)
            elif kind == "banana": [s.leaf((0, 0, size * .15 * i / 7), i * 2.4, g.uniform(1.0, 1.4), size * g.uniform(.85, 1.1), size * .24, g.choice(LEAF[1:]), 1.0, 5, .3) for i in range(n or 7)]; s.cyl(.03 * size + .02, size * .35, (0, 0, 0), "@leaf5", 6)
            elif kind == "agave": [s.leaf((0, 0, .02), i * 2.4, .25 + 1.15 * i / 17, size * (1.05 - .25 * i / 17), size * .16, "@leaf6" if i % 3 else "@leaf5", -.25, 3, .5) for i in range(n or 18)]
            elif kind == "snake": [s.leaf((cos(i * 2.4) * .06, sin(i * 2.4) * .06, 0), i * 2.4, 1.38, size * g.uniform(.65, 1.05), .07, "@leaf6" if i % 3 else "@leafy", -.05, 3, .3) for i in range(n or 11)]
            elif kind == "fern": [s.leaf((0, 0, 0), i * 2.4, g.uniform(.4, 1.3), size * g.uniform(.7, 1.1), size * .14, g.choice(LEAF[1:4]), 1.3, 4) for i in range(n or 16)]
            elif kind in ("bush", "flower"):
                r = size * .5; s.lathe([(r * .3, 0), (r * .6, size * .3), (r * .55, size * .6), (r * .3, size * .78), (0, size * .82)], (0, 0, 0), "@leafd", 8); s.leaves((0, 0, size * .46), (r * .92, r * .92, size * .5), n or 110, LEAF + (["@rose", "@magenta", "@pink"] * 2 if kind == "flower" else []), size * .24)
            elif kind == "tree":
                h = size; s.tube([(0, 0, 0), (.04 * h, .02 * h, h * .25), (.0, .03 * h, h * .5)], .022 * h, "@bark", 7); C = [(0, 0, .68, .27), (.17, .06, .6, .2), (-.15, .1, .62, .2), (.02, -.17, .59, .19), (.0, .02, .82, .2)]
                for cx, cy, cz, cr in C: s.tube([(0, .03 * h, h * .45), (cx * h, cy * h, cz * h)], .011 * h, "@bark", 5); s.lathe([(0, -cr * h * .5), (cr * h * .62, -cr * h * .2), (cr * h * .66, cr * h * .2), (0, cr * h * .55)], (cx * h, cy * h, cz * h), "@leafd", 7); s.leaves((cx * h, cy * h, cz * h), (cr * h, cr * h, cr * h * .8), (n or 300) // 5, LEAF, .05 * h + .05)
            elif kind == "cactus": s.lathe([(size * .1, 0), (size * .14, size * .3), (size * .13, size * .8), (size * .06, size * .97), (0, size)], (0, 0, 0), "@leaf6", 9); [s.tube([(0, 0, size * a), (0, q * size * .22, size * a), (0, q * size * .24, size * (a + .28))], size * .055, "@leaf6", 7) for q, a in ((1, .35), (-1, .5))]

    def trail(s, a, b, L=.6, n=None, z=0, mats=None):
        """Hanging plants over the edge from a to b (local points)."""
        a, b = Vector(a), Vector(b); g = s.rng; m = n or max(2, int((b - a).length / .28)); d = (b - a).normalized(); o = d.cross(Vector((0, 0, 1)))
        for i in range(m):
            p = a + (b - a) * (i + g.random()) / m; l = L * g.uniform(.4, 1.1); c = g.choice(mats or LEAF); q = p + o * .05; s.tube([p, q, q - Vector((0, 0, l))], .006, "@leaf3", 3)
            for j in range(int(l / .075)): s.leaf(q - Vector((0, 0, .02 + j * .075)), g.random() * 6.28, g.uniform(-.4, .5), .11, .07, c, .5, 1)

    def planter(s, w, d, h, loc, mat, kinds=("bush", "fern", "agave"), yaw=0, step=.55, size=.6, wall=.06, bevel=.02):
        """Long box with plants; w along Y."""
        with s.at(loc, yaw):
            s.box((d, w, h), (0, 0, h / 2), mat, bevel=bevel); s.box((d - 2 * wall, w - 2 * wall, .02), (0, 0, h + .004), "@soil", faces="Z"); n = max(1, int((w - .2) / step))
            for i in range(n): s.plant(s.rng.choice(kinds), (s.rng.uniform(-.1, .1) * d, -w / 2 + .1 + (w - .2) * (i + .5) / n, h), size * s.rng.uniform(.75, 1.2))

    # ---- life on balconies and walkways (origin on the floor, front to +X)
    def chair(s, loc, yaw=0, kind="plastic", c=None, c2=None):
        c = c or s.rng.choice(("@white", "@aqua", "@coral", "@dgreen", "@lgrey"))
        with s.at(loc, yaw):
            if kind == "plastic":
                s.box((.44, .46, .035), (0, 0, .43), c, bevel=.012); s.add([(-.2, -.22, .44), (-.2, .22, .44), (-.32, .2, .88), (-.32, -.2, .88), (-.23, -.22, .44), (-.23, .22, .44), (-.35, .2, .88), (-.35, -.2, .88)], [(0, 1, 2, 3), (5, 4, 7, 6), (3, 2, 6, 7), (1, 5, 6, 2), (4, 0, 3, 7)], c)
                [s.box((.04, .04, .43), (a * .19, b * .2, .215), c, faces="xXyY") for a in (-1, 1) for b in (-1, 1)]; [s.box((.42, .045, .03), (-.03, b * .24, .64), c) for b in (-1, 1)]; [s.box((.035, .035, .2), (.16, b * .24, .54), c, faces="xXyY") for b in (-1, 1)]
            elif kind == "lounge":                                            # low wooden armchair with cushions
                w = "@wood"; [s.box((.72, .07, .06), (0, b * .34, .52), w, bevel=.01) for b in (-1, 1)]; [s.box((.06, .06, .52), (a * .3, b * .34, .26), w, faces="xXyY") for a in (-1, 1) for b in (-1, 1)]; s.box((.62, .62, .05), (0, 0, .27), w); s.box((.6, .58, .13), (.02, 0, .36), c, bevel=.04)
                with s.at((-.27, 0, .4), 0, -14): s.box((.14, .58, .5), (0, 0, .25), c2 or c, bevel=.05)
            elif kind == "sofa":
                s.box((.8, 1.7, .3), (0, 0, .2), "@dwood", bevel=.03); [s.box((.66, .78, .16), (.04, b * .4, .42), c, bevel=.05) for b in (-1, 1)]; [s.box((.18, .78, .42), (-.3, b * .4, .64), c, bevel=.06) for b in (-1, 1)]; [s.box((.75, .1, .5), (0, b * .85, .32), "@dwood", bevel=.02) for b in (-1, 1)]; s.box((.12, .38, .36), (-.14, .5, .66), c2 or "@yellow", bevel=.05)
            elif kind == "sun":                                               # sunbed
                [s.box((1.85, .05, .06), (0, b * .3, .3), "@white") for b in (-1, 1)]; [s.box((.05, .05, .3), (a, b * .3, .15), "@white", faces="xXyY") for a in (-.75, .6) for b in (-1, 1)]; s.box((1.2, .58, .07), (.32, 0, .36), c, bevel=.025)
                with s.at((-.28, 0, .36), 0, 40): s.box((.68, .58, .07), (-.34, 0, 0), c, bevel=.025)

    def table(s, loc, r=.33, h=.72, c="@white", leg="@dgrey", stuff=True):
        with s.at(loc):
            s.cyl(r, .025, (0, 0, h - .025), c, 16); s.cyl(.02, h, (0, 0, 0), leg, 6, caps=False); s.cyl(r * .6, .02, (0, 0, 0), leg, 10, r2=r * .5)
            if stuff: g = s.rng; s.cyl(.035, .1, (r * .4, r * .1, h), g.choice(CLOTH), 8); s.cyl(.03, .22, (-r * .3, r * .3, h), "@bottle", 8, r2=.02) if g.random() < .5 else s.plant("bush", (-r * .2, 0, h), .2, (.06, .09, "@terra"), 14)

    def towel(s, a, b, z, u, w=.6, L=.75, pic=None):
        """Hangs over a railing from a to b (floor points), z = rail top, u = share along it."""
        a, b = Vector((*a[:2], 0)), Vector((*b[:2], 0)); d = (b - a).normalized(); o = d.cross(Vector((0, 0, 1))); p = a + (b - a) * u; pc = "@i:" + (pic or s.rng.choice(("towel1", "towel2", "towel3", "towel4"))); g = s.rng; L2 = L * g.uniform(.5, .9)
        prof = [(-.045, z - L2), (-.04, z - L2 * .5), (-.032, z), (0, z + .034), (.032, z), (.045, z - L * .5), (.05, z - L)]; V = []; N = 5
        for i in range(N):
            for j, (q, h) in enumerate(prof): V.append(p + d * (w * i / (N - 1) - w / 2) + o * (q + .012 * sin(i * 2.1 + j)) + Vector((0, 0, h)))
        m = len(prof); F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(N - 1) for j in range(m - 1)]; c = ATLAS[pc[1:]]; uv = lambda i, j: (c[0] + (c[2] - c[0]) * i / (N - 1), c[1] + (c[3] - c[1]) * j / (m - 1)); W = [[uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)] for i in range(N - 1) for j in range(m - 1)]
        Kit.add(s, V, F, CLUT, W, True); V2 = [v - Vector((0, 0, .004)) for v in V]; Kit.add(s, V2, [f[::-1] for f in F], CLUT, [q[::-1] for q in W], True)

    def bike(s, loc, yaw=0, c=None, lean=8):
        c = c or s.rng.choice(("@red", "@teal", "@mint", "@black", "@orange"))
        with s.at(loc, yaw, 0, lean):
            for x in (-.52, .52): s.tube([(x + .33 * cos(a), 0, .34 + .33 * sin(a)) for a in np.linspace(0, 2 * pi, 17)[:-1]], .017, "@black", 5, True); [s.tube([(x - .32 * cos(a), 0, .34 - .32 * sin(a)), (x + .32 * cos(a), 0, .34 + .32 * sin(a))], .003, "@chrome", 3) for a in np.arange(0, pi, pi / 5)]
            A, B, C, D, E = (-.52, 0, .34), (-.08, 0, .3), (-.2, 0, .78), (.36, 0, .84), (.52, 0, .34); [s.tube(q, .015, c, 6) for q in ([A, B, D, C, B], [A, C], [(.33, 0, .95), D, E], [C, (-.23, 0, .9)])]
            s.box((.24, .13, .05), (-.24, 0, .93), "@black", bevel=.02); s.tube([(.3, .27, .98), (.36, .1, 1.0), (.33, 0, .97), (.36, -.1, 1.0), (.3, -.27, .98)], .012, "@chrome", 6); s.cyl(.09, .015, (-.08, 0, .3), "@dgrey", 12, axis="y")

    def ac(s, loc, yaw=0, w=.82, h=.56, d=.3, mat="@ivory", bracket=True, pipe=0):
        """Split AC outdoor unit, back at the wall (local x = 0), loc = bottom middle."""
        with s.at(loc, yaw):
            if s.far:
                x = d + .065; s.box((d, w, h), (d / 2 + .06, 0, h / 2 + .04), mat, faces="XyYzZ"); C = [(x, -w * .13 + h * .4 * cos(a), h / 2 + .04 + h * .4 * sin(a)) for a in np.linspace(0, 2 * pi, 13)[:-1]]; s.add(C, [tuple(range(12))], "@tar"); s.tube([(x + .01, y, z) for _, y, z in C], .008, "@lgrey", 3, True); [s.box((.012, w * .18, .02), (x, w * .36, .15 + i * .1), "@dgrey", faces="zX") for i in range(4)]
                s.box((.012, h * .8, .02), (x + .01, -w * .13, h / 2 + .04), "@lgrey", faces="XzZ"); s.box((.012, .02, h * .8), (x + .01, -w * .13, h / 2 + .04), "@lgrey", faces="XyY"); [s.box((d, .04, .05), (d / 2 + .03, q * w * .32, .01), "@steel") for q in (-1, 1) if bracket]; return
            s.box((d, w, h), (d / 2 + .06, 0, h / 2 + .04), mat, bevel=.015); x = d + .062
            with s.at((x, -w * .13, h / 2 + .04)): s.cyl(h * .41, .012, (0, 0, 0), "@tar", 18, axis="x"); [s.tube([(.012, r * cos(a), r * sin(a)) for a in np.linspace(0, 2 * pi, 13)[:-1]], .006, "@lgrey", 3, True) for r in (h * .4, h * .28, h * .15)]; [s.box((.008, h * .8, .012), (.012, 0, 0), "@lgrey") if q == 0 else s.box((.008, .012, h * .8), (.012, 0, 0), "@lgrey") for q in (0, 1)]
            [s.box((.006, w * .18, .008), (x, w * .36, .12 + i * .045), "@dgrey", faces="zZX") for i in range(int((h - .15) / .045))]
            if bracket: [s.box((d + .1, .04, .04), (d / 2 + .03, q * w * .32, .02), "@steel") for q in (-1, 1)]; [s.box((.04, .04, .3), (.02, q * w * .32, -.12), "@steel") for q in (-1, 1)]
            if pipe: s.tube([(.1, w / 2 - .01, .12), (.1, w / 2 + .1, .12), (.05, w / 2 + .1, .2), (.05, w / 2 + .1, .2 + pipe)], .022, "@white", 6)

    def washline(s, a, b, z, n=5):
        a, b = Vector((*a, z)), Vector((*b, z)); d = (b - a).normalized(); L = (b - a).length; s.tube([a, (a + b) / 2 - Vector((0, 0, .04)), b], .005, "@white", 4); g = s.rng; o = d.cross(Vector((0, 0, 1)))
        for i in range(n):
            p = a + d * (L * (i + .5) / n) - Vector((0, 0, .03)); w = g.uniform(.3, .5); h = g.uniform(.45, .75); c = g.choice(CLOTH); q = o * .012
            if g.random() < .5: P = [p - d * w / 2, p + d * w / 2, p + d * w * .5 - Vector((0, 0, h * .3)), p + d * w * .34 - Vector((0, 0, h * .28)), p + d * w * .32 - Vector((0, 0, h)), p - d * w * .32 - Vector((0, 0, h)), p - d * w * .34 - Vector((0, 0, h * .28)), p - d * w * .5 - Vector((0, 0, h * .3))]
            else: P = [p - d * w / 2, p + d * w / 2, p + d * w * .48 - Vector((0, 0, h)), p - d * w * .48 - Vector((0, 0, h))]
            m = len(P); s.add([v + q for v in P] + [v - q for v in P], [tuple(range(m))[::-1], tuple(range(m, 2 * m))], c)

    def balcony(s, w, d, level=1.0, rail=None, items=None, ac=False):
        """Fills a balcony with everyday things. Local frame: wall at x = 0, edge at x = d, y 0..w (along). rail: rail height for towels."""
        g = s.rng; it = items or g.sample(["lounge", "plastic", "table", "plants", "sun", "bike", "wash", "bbq", "empty", "sofa", "boards"], 1)[0]
        c = g.choice(CLOTH); y = w * g.uniform(.35, .65); dd = min(d, 1.7); X = dd * .5
        if it == "lounge": s.chair((X, y - .65, 0), g.uniform(-15, 25), "lounge", c); s.chair((X, y + .65, 0), g.uniform(-25, 15), "lounge", c); s.table((X + .1, y, 0), .22, .42)
        elif it == "plastic": s.chair((X, y - .6, 0), g.uniform(30, 90)); s.table((X, y, 0), .3, .7); s.chair((X, y + .62, 0), g.uniform(-90, -40))
        elif it == "table": s.table((X, y, 0), .4, .73); s.chair((X, y - .7, 0), 90); s.chair((X, y + .7, 0), -90)
        elif it == "sofa" and w > 2.6: s.chair((.5, y, 0), 0, "sofa", c)
        elif it == "sun" and w > 2.6: s.chair((X, y, 0), 90, "sun", c)
        elif it == "bike" and w > 2.4: s.bike((.32, y, 0), 90); s.box((.35, .5, .45), (.25, .4, .225), g.choice(("@teal", "@dgrey", "@tan")), bevel=.02)
        elif it == "wash": s.washline((X, .15), (X, w - .15), 1.75, max(3, int(w / .7)))
        elif it == "bbq": s.lathe([(0, .55), (.2, .6), (.26, .74), (.26, .78), (.2, .92), (.05, .99), (0, .99)], (X, y, 0), g.choice(("@black", "@red")), 14); [s.tube([(X + .15 * cos(a), y + .15 * sin(a), .62), (X + .28 * cos(a), y + .28 * sin(a), 0)], .012, "@dgrey", 5) for a in (0, 2.1, 4.2)]; s.chair((X, y + .9 if y < w / 2 else y - .9, 0), 0)
        elif it == "boards": [s.surfboard((.22, .5 + i * .55, 0), g.choice(CLOTH)) for i in range(2)]
        for _ in range(g.choice((0, 1, 1, 2)) + (3 if it == "plants" else 0)): py = g.choice((.3, w - .3)) if it != "plants" else g.uniform(.3, w - .3); q = g.uniform(.14, .22); s.plant(g.choice(("palm", "snake", "banana", "fern", "bush", "cactus", "flower")), (g.uniform(.3, max(.32, d - .3)), py, 0), g.uniform(.5, 1.15), (q, q * 1.7, g.choice(POTS)), None if g.random() < .5 else 8)
        if rail and g.random() < .45: s.towel((d, 0), (d, w), rail, g.uniform(.2, .8), g.uniform(.45, .8))
        if ac: s.ac((.0, g.choice((.55, w - .55)), .1), bracket=False)

    def surfboard(s, loc, c, L=2.1, lean=8):
        with s.at(loc, 0, -lean):
            P = [(.26 * sin(pi * t)**.7, L * t) for t in np.linspace(.02, .98, 11)]; O = [(q, z) for q, z in P] + [(-q, z) for q, z in P[::-1]]; m = len(O); s.add([(.03, q, z) for q, z in O] + [(-.03, q, z) for q, z in O], [tuple(range(m)), tuple(range(m, 2 * m))[::-1]] + [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], c); s.box((.004, .03, L * .95), (.033, 0, L / 2), "@white")

    # ---- facade equipment (facade frame)
    def lamp_wall(s, y, z, kind="cyl", mat=None, lamp=None):
        m = mat or s.P["dark"]; l = lamp or s.P["lamp"]
        with s.at((0, y, z)):
            if kind == "cyl": s.box((.03, .1, .12), (.015, 0, 0), m); s.cyl(.05, .3, (.09, 0, -.15), m, 12, caps=False); s.cyl(.044, .01, (.09, 0, -.15), l, 12); s.cyl(.044, .01, (.09, 0, .14), l, 12)
            elif kind == "box": s.box((.05, .12, .5), (.03, 0, 0), m, bevel=.01); s.box((.06, .07, .42), (.07, 0, 0), l, bevel=.02)
            elif kind == "lantern": s.box((.03, .12, .2), (.015, 0, .05), m); s.tube([(.02, 0, .12), (.16, 0, .2), (.2, 0, .14)], .012, m, 6); s.cyl(.09, .04, (.2, 0, .1), m, 6, r2=.03); s.cyl(.07, .2, (.2, 0, -.1), l, 6); [s.tube([(.2 + .08 * cos(a), .08 * sin(a), -.11), (.2 + .08 * cos(a), .08 * sin(a), .11)], .007, m, 4) for a in np.arange(0, 6.2, pi / 3)]; s.cyl(.08, .02, (.2, 0, -.12), m, 6)
            elif kind == "bulk": s.box((.07, .22, .13), (.035, 0, 0), m, bevel=.02); s.box((.03, .17, .08), (.075, 0, 0), l, bevel=.01)
            elif kind == "goose": s.cyl(.06, .02, (.01, 0, 0), m, 10, axis="x"); s.tube([(0, 0, 0), (.25, 0, .18), (.5, 0, .16), (.55, 0, .05)], .014, m, 6); s.cyl(.14, .12, (.55, 0, -.06), m, 12, r2=.04, caps=False); s.cyl(.05, .04, (.55, 0, -.05), l, 8)

    def pipe(s, y, z0, z1, mat=None, r=.045, off=.09, foot=True):
        m = mat or s.P["metal"]; s.tube([(off, y, z0 + (.25 if foot else 0)), (off, y, z1)] if not foot else [(off + .16, y, z0 + .06), (off, y, z0 + .25), (off, y, z1)], r, m, 8); [s.box((off + .02, r * 2.7, .035), (off / 2, y, z), m) for z in np.arange(z0 + .8, z1, 2.4)]

    def conduit(s, pts, r=.014, mat=None): s.tube(pts, r, mat or "@lgrey", 5)

    def meters(s, y, z, nx=4, ny=2):
        s.box((.12, nx * .34 + .1, ny * .42 + .1), (.06, y, z), "@grey", bevel=.01)
        for i in range(nx):
            for j in range(ny): a, b = y + (i - (nx - 1) / 2) * .34, z + (j - (ny - 1) / 2) * .42; s.cyl(.12, .09, (.165, a, b), "@glassd", 14, axis="x"); s.pic("meter" if (i + j) % 2 else "meter2", .17, .17, (.212, a, b))
        s.conduit([(.05, y - nx * .12, z + ny * .21), (.05, y - nx * .12, z + ny * .21 + 1.6)], .025); s.conduit([(.05, y, z - ny * .21), (.05, y, 0)], .03)

    def fusebox(s, y, z=1.3, w=.6, h=.9): s.box((.22, w, h), (.11, y, z), "@grey", bevel=.012); s.pic("fuse", w - .06, h - .06, (.223, y, z)); s.conduit([(.08, y, z + h / 2), (.08, y, z + h / 2 + 1.2)], .025)

    def camera(s, y, z, yaw=0): s.box((.04, .1, .1), (.02, y, z), "@white"); s.tube([(.03, y, z), (.14, y, z - .03)], .014, "@white", 5); s.box((.22, .08, .08), (.22, y, z - .05), "@white", bevel=.012, yaw=yaw)

    def vent(s, y, z, w=.5, h=.3, mat=None):
        m = mat or s.P["metal"]; s.box((.03, w, h), (.015, y, z), m, bevel=.006); n = int(h / .05); [s.box((.03, w - .07, .012), (.035, y, z - h / 2 + .04 + i * (h - .07) / max(1, n - 1)), "@dgrey") for i in range(n)]

    def ladder(s, y, z0, z1, mat=None, cage=2.4):
        m = mat or s.P["metal"]; [s.tube([(.2, y + q * .22, z0), (.2, y + q * .22, z1 + 1), (.0, y + q * .22, z1 + 1), (-.35, y + q * .22, z1 + .9), (-.35, y + q * .22, z1)], .02, m, 6) for q in (-1, 1)]; [s.tube([(.2, y - .22, z), (.2, y + .22, z)], .013, m, 5) for z in np.arange(z0 + .3, z1 + .9, .3)]; [s.box((.2, .04, .04), (.1, y + q * .22, z), m) for q in (-1, 1) for z in np.arange(z0 + .5, z1, 2.2)]
        if cage and z1 - z0 > cage + 1: H = np.arange(z0 + cage, z1 + 1, .8); A = np.linspace(-pi / 2, pi / 2, 9); [s.tube([(.2 + .55 * cos(a), y + .36 * sin(a), z) for a in A], .012, m, 4) for z in H]; [s.tube([(.2 + .55 * cos(a), y + .36 * sin(a), H[0]), (.2 + .55 * cos(a), y + .36 * sin(a), H[-1])], .01, m, 4) for a in A[1:-1:2]]

    def bollard(s, x, y, mat="@yellow", h=.95, r=.08): s.cyl(r, h - .06, (x, y, 0), mat, 12); s.lathe([(r, h - .06), (r * .8, h - .02), (0, h)], (x, y, 0), mat, 12); s.cyl(r * 1.03, .08, (x, y, h * .68), "@white", 12, caps=False)

    def mat_(s, x, y, w=1.5, d=.8, c="@dgrey", yaw=0): s.box((d, w, .014), (x, y, .011), c, yaw=yaw)

    def bin(s, x, y, c="@dgreen", yaw=0): s.prop("bin_wheelie_blue" if "blue" in c else "bin_wheelie_green", (x, y, 0), yaw + s.rng.uniform(-6, 6))

    def bench(s, loc, yaw=0, L=1.8, slat="@wood", leg="@dgrey", back=True):
        with s.at(loc, yaw):
            [s.box((.09, L, .035), (-.17 + i * .115, 0, .45), slat, bevel=.008) for i in range(4)]; [s.box((.42, .06, .43), (0, q * L * .38, .215), leg, bevel=.01) for q in (-1, 1)]
            if back: [s.box((.035, L, .09), (-.24 - i * .025, 0, .6 + i * .13), slat, bevel=.008) for i in range(3)]; [s.box((.04, .06, .5), (-.22, q * L * .38, .66), leg) for q in (-1, 1)]

    def text(s, t, size, loc, mat, side=None, depth=.08, yaw=0, font="Black", align="CENTER", space=1.0, res=3, gap=0):
        """Solid letters, front to +X; loc = middle of the base line, letters are `size` high (capitals ~0.73 of it)."""
        c = bpy.data.curves.new("t", "FONT"); c.font = s.__dict__.setdefault("fonts", {}).get(font) or s.fonts.setdefault(font, bpy.data.fonts.load(FONTS % font)); c.body = t; c.size = size; c.extrude = depth / 2; c.align_x = align; c.resolution_u = res; c.space_character = space
        o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = [(v.co.z + depth / 2 + gap, v.co.x, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; N = [p.normal.z for p in me.polygons]
        with s.at(loc, yaw): A = [f for f, n in zip(F, N) if n > .9]; B = [f for f, n in zip(F, N) if -.9 <= n <= .9]; C = [f for f, n in zip(F, N) if n < -.9]; s.add(V, A, mat); s.add(V, B + (C if gap else []), side or mat)
        bpy.data.objects.remove(o)

    def neon_text(s, t, size, loc, mat, yaw=0, font="BoldItalic", r=.014, off=.07, seg=5):
        """Letter outlines as glass tubes."""
        c = bpy.data.curves.new("t", "FONT"); c.font = s.__dict__.setdefault("fonts", {}).get(font) or s.fonts.setdefault(font, bpy.data.fonts.load(FONTS % font)); c.body = t; c.size = size; c.align_x = "CENTER"; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="CURVE")
        with s.at(loc, yaw):
            for sp in bpy.context.object.data.splines:
                B = list(sp.bezier_points); P = []
                for a, b in zip(B, B[1:] + B[:1]): P += [q for q in geometry.interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, 5 if (a.co - b.co).length > size * .02 else 2)][:-1]
                Q = [P[0]]
                for p in P[1:]:
                    if (p - Q[-1]).length > size * .035: Q.append(p)
                if len(Q) > 3: s.tube([(off, p.x, p.y) for p in Q], r, mat, seg, True)
        bpy.data.objects.remove(bpy.context.object)

    # ---- roofs
    def parapet(s, poly, z, h, mat, t=.25, cope=None, over=.05, ct=.08):
        """Wall around a roof with a coping; poly counter-clockwise, z = roof level."""
        n = len(poly); I = inset(poly, t); s.add([(*p, z - .001) for p in poly] + [(*p, z + h) for p in poly], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat); s.add([(*p, z) for p in I] + [(*p, z + h) for p in I], [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], mat)
        a, b = inset(poly, -over), inset(poly, t + over); Z0, Z1 = z + h, z + h + ct; R = [(a, Z0), (a, Z1), (b, Z1), (b, Z0)]; V = [(*p, zz) for P, zz in R for p in P]; s.add(V, [(r * n + i, r * n + (i + 1) % n, ((r + 1) % 4) * n + (i + 1) % n, ((r + 1) % 4) * n + i) for r in range(4) for i in range(n)], cope or mat)

    def rooftop(s, x0, x1, y0, y1, z, n=3, mat=None, tank=True, dish=True, solar=False, duct=True, hatch=True):
        """Usual machines on a flat roof inside the rectangle."""
        g = s.rng; m = mat or "@lgrey"; W, D = y1 - y0, x1 - x0
        for i in range(n): s.hvac((x0 + D * g.uniform(.3, .7), y0 + W * (i + .5) / n, z), g.choice((0, 90)), m, big=min(D, W / n) > 4)
        if duct: y = y0 + W * .5; s.box((.45, W * .7, .4), (x0 + D * .16, y, z + .5), m, bevel=.02); [s.box((.5, .06, .5), (x0 + D * .16, y + W * q, z + .25), "@dgrey") for q in (-.3, -.1, .1, .3)]
        if hatch: s.box((1, 1, .35), (x1 - .9, y0 + 1, z + .17), m, bevel=.02); s.box((1.1, 1.1, .06), (x1 - .9, y0 + 1, z + .38), "@steel", bevel=.02)
        for _ in range(3): a, b = g.uniform(x0 + .4, x1 - .4), g.uniform(y0 + .4, y1 - .4); s.cyl(.06, .6, (a, b, z), "@lgrey", 8); s.lathe([(.16, .6), (.14, .72), (0, .78)], (a, b, z), "@steel", 10)
        if dish: s.dish((x1 - .6, y1 - .8, z), g.uniform(-60, 60))

    def hvac(s, loc, yaw=0, mat="@lgrey", big=True):
        with s.at(loc, yaw, scale=1 if big else .72):
            L = 2.6; s.box((1.5, L, .12), (0, 0, .16), "@dgrey"); [s.box((1.6, .12, .1), (0, q, .05), "@tar") for q in (-1, 1)]; s.box((1.4, L, 1.05), (0, 0, .75), mat, bevel=.02)
            for q in (-.65, .62): s.cyl(.5, .14, (0, q, 1.27), "@dgrey", 20, caps=False); s.cyl(.49, .01, (0, q, 1.32), "@tar", 20); [s.tube([(r * cos(a), q + r * sin(a), 1.41) for a in np.linspace(0, 2 * pi, 17)[:-1]], .007, "@lgrey", 3, True) for r in (.5, .34, .18)]; [s.box((1.0, .015, .015), (0, q, 1.41), "@lgrey", yaw=a) for a in (0, 90)]
            [s.box((.012, L * .4, .03), (.705, -L * .23, .4 + i * .075), "@dgrey", faces="XzZ") for i in range(9)]; s.box((.03, .7, .7), (.705, .7, .72), mat, bevel=.01); s.tube([(.4, L / 2, .5), (.4, L / 2 + .35, .5), (.4, L / 2 + .35, 0)], .05, "@steel", 7); s.pic("volt", .16, .22, (.722, .7, .85))

    def tank(s, loc, r=1.0, h=1.7, mat="@lgrey", legs=.9):
        with s.at(loc): [s.box((.1, .1, legs), (r * .7 * a, r * .7 * b, legs / 2), "@steel") for a in (-1, 1) for b in (-1, 1)]; s.cyl(r * 1.02, .08, (0, 0, legs), "@steel", 20); s.lathe([(r, legs + .08), (r, legs + h), (r * .96, legs + h + .06), (r * .25, legs + h + .35), (r * .25, legs + h + .45), (0, legs + h + .45)], (0, 0, 0), mat, 24); [s.cyl(r * 1.015, .05, (0, 0, legs + h * q), "@steel", 24, caps=False) for q in (.25, .55, .85)]; s.tube([(r * .8, 0, 0), (r * .8, 0, legs)], .04, "@steel", 6)

    def dish(s, loc, yaw=0, r=.42):
        with s.at(loc, yaw): s.tube([(0, 0, 0), (0, 0, .7)], .03, "@steel", 6)
        with s.at((loc[0], loc[1], loc[2] + .75), yaw, 55): s.lathe([(0, 0), (r * .5, .04), (r, .15)], (0, 0, 0), "@lgrey", 16); s.lathe([(r, .152), (r * .5, .045), (0, .006)], (0, 0, 0), "@white", 16); s.tube([(r * .8, 0, .1), (0, 0, .42)], .01, "@steel", 4); s.box((.06, .06, .1), (0, 0, .44), "@dgrey")

    def mast(s, loc, h=8, r=.06, lamp="@red", dishes=2):
        with s.at(loc): s.cyl(r, h * .6, (0, 0, 0), "@lgrey", 8); s.cyl(r * .6, h * .4, (0, 0, h * .6), "@lgrey", 6, r2=r * .3); s.cyl(.07, .12, (0, 0, h), lamp, 8); [s.box((.05, .22, .9), (.2 * cos(a), .2 * sin(a), h * .55), "@white", yaw=math.degrees(a)) for a in (0, 2.1, 4.2)]; [s.cyl(.3, .16, (.26, .1 * i, h * (.25 + .12 * i)), "@lgrey", 14, axis="x") for i in range(dishes)]

    def stairhead(s, loc, w=2.6, d=3.4, h=2.6, mat=None, yaw=0, roof=None):
        """Little house over the roof stairs, door to +X."""
        with s.at(loc, yaw): s.block(-d / 2, d / 2, -w / 2, w / 2, 0, h, mat, {"X": [(w / 2 - .5, w / 2 + .5, 0, 2.1, s.door("@grey"))]}, .2); s.box((d + .3, w + .3, .16), (0, 0, h + .08), roof or mat, bevel=.03); s.box((.1, .3, .12), (d / 2 + .05, 0, 2.3), "@dgrey"); s.box((.04, .24, .07), (d / 2 + .11, 0, 2.28), s.P["lamp"])

    def flight(s, loc, yaw, w, rise, run, n, tread="Concrete_Smooth", side="Metal_Dark", rails=(-1, 1), solid=False, gap=.12):
        """Open steel stair going up along +X; loc = front bottom middle. rails: sides (-1 right, 1 left)."""
        with s.at(loc, yaw):
            for i in range(n): s.box((run + .03, w, .05), (run * (i + .5), 0, rise * (i + 1) - .025), tread, bevel=.008); solid and s.box((.02, w, rise - .03), (run * i + .02, 0, rise * (i + .5)), tread, faces="xX")
            L, H = run * n, rise * n
            for q in (-1, 1): s.sweep([(-.025, -.15), (.025, -.15), (.025, .13), (-.025, .13)], [(-.05, q * (w / 2 + .025), rise * .4), (L + .02, q * (w / 2 + .025), H - rise * .3)], side)
            for q in rails:
                y = q * (w / 2 + .025); s.tube([(0, y, rise + .95), (L, y, H + .95)], .022, side, 7); s.tube([(0, y, rise + .5), (L, y, H + .5)], .01, side, 5) if gap > .3 else None; [s.tube([(x, y, rise * x / run), (x, y, rise * x / run + rise + .95 if x < L else H + .95)], .018, side, 6) for x in (0, L)]
                m = int(L / gap); [s.box((.014, .014, .95), (L * (i + .5) / m, y, H * (i + .5) / m + .55 + rise * .5), side, faces="xXyY") for i in range(m)]

    def grail(s, path, h=1.05, mat="Metal_Dark", glass=None, shoe=.12, z0=0.0, bars=0):
        """Glass railing (or bars every `bars` m) along 3D floor points with a slim cap; works for curves."""
        P = [Vector(p) + Vector((0, 0, z0)) for p in path]; Z = Vector((0, 0, h)); s.sweep([(-.035, -.02), (.035, -.02), (.035, .02), (-.035, .02)], [p + Z for p in P], mat)
        if shoe: s.sweep([(-.03, 0), (.03, 0), (.03, shoe), (-.03, shoe)], P, mat)
        for a, b in zip(P, P[1:]):
            d = b - a
            if bars: n = max(1, round(d.length / (bars * (1.35 if s.far else 1)))); yw = math.degrees(math.atan2(d.y, d.x)); [s.box((.016, .016, h - .04), a + d * (i + .5) / n + Z / 2, mat, yaw=yw, faces="xXyY") for i in range(n)]
            else:
                n = max(1, round(d.length / 1.5)); e = d.normalized() * (.008 if d.length > .8 else 0)
                for i in range(n): p, q = a + d * i / n + e, a + d * (i + 1) / n - e; s.quad(p + Vector((0, 0, shoe)), q + Vector((0, 0, shoe)), q + Z, p + Z, glass or s.P["clear"])

    def porthole(s, y, z, r=.55, ring="@white", glass=None, x=0):
        """Round window on a wall (facade frame)."""
        s.lathe_x([(r * .98, .02), (r * .98, .09), (r * 1.04, .13), (r * 1.18, .11), (r * 1.2, 0)], (x, y, z), ring, 28); n = 24; s.add([(x + .025, y + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n)) for i in range(n)], [tuple(range(n))], glass or s.P["glass"]); s.box((.05, .04, r * 1.96), (x + .04, y, z), ring); s.box((.05, r * 1.96, .04), (x + .04, y, z), ring)

    def lathe_x(s, prof, loc, mat, seg=24):
        """Lathe around the X axis: prof [(radius, x)] from the inside to the outside edge."""
        m = len(prof); V = [(loc[0] + h, loc[1] + r * cos(2 * pi * i / seg), loc[2] + r * sin(2 * pi * i / seg)) for i in range(seg) for r, h in prof]; s.add(V, [(i * m + j + 1, i * m + j, ((i + 1) % seg) * m + j, ((i + 1) % seg) * m + j + 1)[::-1] for i in range(seg) for j in range(m - 1)][::1], mat, smooth=True)

    def breeze(s, y0, y1, z0, z1, mat, x=0, t=.09, m=.32, kind=0):
        """Decorative screen blocks in the facade frame."""
        ny, nz = max(1, round((y1 - y0) / m)), max(1, round((z1 - z0) / m)); a, b = (y1 - y0) / ny, (z1 - z0) / nz; B = "XxyYzZ"
        for i in range(ny + 1): s.box((t, .035, z1 - z0), (x, y0 + a * i, (z0 + z1) / 2), mat, faces="XxyY")
        for j in range(nz + 1): s.box((t, y1 - y0, .035), (x, (y0 + y1) / 2, z0 + b * j), mat, faces="XxzZ")
        for i in range(ny):
            for j in range(nz):
                c, d = y0 + a * (i + .5), z0 + b * (j + .5)
                if kind == 0: P = [(c - a / 2, d), (c, d - b / 2), (c + a / 2, d), (c, d + b / 2)]
                else: r = min(a, b) * .36; P = [(c + r * cos(q), d + r * sin(q)) for q in np.linspace(0, 2 * pi, 9)[:-1]]
                Q = inset(P, .03); n = len(P); V = [(x + h, *p) for h, S_ in ((t * .42, P), (t * .42, Q), (-t * .42, P), (-t * .42, Q)) for p in S_]; F = []
                for k_ in range(n): l = (k_ + 1) % n; F += [(k_, l, n + l, n + k_), (n + k_, n + l, 3 * n + l, 3 * n + k_), (l, k_, 2 * n + k_, 2 * n + l), (2 * n + l, 2 * n + k_, 3 * n + k_, 3 * n + l)]
                s.add(V, F, mat)

    def solar(s, x, y, z, nx=2, ny=4, yaw=0):
        with s.at((x, y, z), yaw):
            for i in range(nx):
                with s.at((i * 1.6, 0, .25), 0, 16): s.box((1.0, ny * 1.02, .04), (0, 0, .15), "@steel"); [s.box((.94, .97, .01), (0, (j - (ny - 1) / 2) * 1.02, .176), "@navy", faces="Z") for j in range(ny)]
                [s.box((.05, .05, .5), (i * 1.6 - .4, q * ny * .45, .25), "@steel") for q in (-1, 1)]

    def person(s, x, y, z=0): s.__dict__.setdefault("people", []).append(tuple(s.stack[-1] @ Vector((x, y, z))))      # 1.8 m figure, only in the previews

    # ---- pictures
    def shoot(s, views, size=(1200, 800)):
        """views: (name, camera, target, lens[, "night"]). Golden-hour light like the target picture, plus stand-ins for props."""
        S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
        tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB"); no = nt.nodes.new("ShaderNodeTexNoise"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 1.2, 5); r2 = nt.nodes.new("ShaderNodeValToRGB")
        L.new(tc.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs[2], rp.inputs[0]); L.new(tc.outputs["Generated"], mp.inputs[0]); L.new(mp.outputs[0], no.inputs["Vector"]); no.inputs["Scale"].default_value = 2.2; no.inputs["Detail"].default_value = 6; L.new(no.outputs[0], r2.inputs[0]); r2.color_ramp.elements[0].position = .5; r2.color_ramp.elements[1].position = .72; r2.color_ramp.elements[1].color = (.75, .75, .75, 1); L.new(r2.outputs[0], mx.inputs[0]); L.new(rp.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1.0, .62, .48, 1); L.new(mx.outputs[2], bg.inputs[0])
        su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.angle = .012; S.collection.objects.link(su); g = bpy.data.meshes.new("g"); g.from_pydata([(-600, -600, -.004), (600, -600, -.004), (600, 600, -.004), (-600, 600, -.004)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", g); gm = bpy.data.materials.new("g"); gm.use_nodes = True; b = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs[0].default_value = (.36, .33, .31, 1); b.inputs["Roughness"].default_value = .55; g.materials.append(gm); S.collection.objects.link(go)
        DIM = dict(dumpster=(1.3, 2, 1.4), planter_big=(1.2, 1.2, 1.3), planter_agave=(.9, .9, .9), trash_bin=(.6, .6, 1.1), bench_deco=(.7, 1.9, .9), ac_unit=(.4, .9, .7), cafe_table=(1.6, 1.6, 1.1), garden_set=(1.8, 1.8, 1.1), sunlounger=(1.9, .7, .8), vending_soda=(.8, 1, 1.9), vending_snack=(.8, 1, 1.9), atm=(.7, .8, 1.6), beach_umbrella=(2.2, 2.2, 2.3), parking_meter=(.25, .25, 1.4))
        pm = bpy.data.materials.new("prop"); pm.diffuse_color = (.5, .3, .5, 1); pm.use_nodes = True; next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.35, .22, .38, 1)
        def add_box(n, p, dim, yaw, m):
            x, y, z = dim; me = bpy.data.meshes.new(n); me.from_pydata([(a * x / 2, b * y / 2, c * z) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = bpy.data.objects.new(n, me); me.materials.append(m); o.location = p; o.rotation_euler.z = rad(yaw); S.collection.objects.link(o)
        lib = {}
        for q in s.props:
            n, f = q["mesh"], f"{ROOT}/SourceArt/Models/props/{q['mesh']}.glb"
            if n not in lib:
                lib[n] = []
                if os.path.exists(f):
                    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f)
                    new = [o for o in bpy.data.objects if o not in before]; names = {}
                    for o in new:
                        for sl in o.material_slots if o.type == "MESH" else []:
                            if sl.material and not sl.material.name.startswith("_imp"): nm = sl.material.name.split(".")[0]; sl.material.name = "_imp" + nm; names[sl.material.name] = nm
                    for o in new:
                        if o.type == "MESH":
                            for sl in o.material_slots: nm = names.get(sl.material.name if sl.material else "", ""); sl.material = s._mat(nm) if nm in s.M else sl.material
                            lib[n].append((o.data, o.matrix_world.copy()))
                        o.hide_render = True
                else: print("   prop not there yet:", n)
            if not lib[n]: add_box("prop", q["p"], [c * q["scale"] for c in DIM.get(n, (.6, .6, .8))], q["yaw"], pm); continue
            for me, W in lib[n]: o = bpy.data.objects.new("prop", me); o.matrix_world = Matrix.Translation(q["p"]) @ Matrix.Rotation(rad(q["yaw"]), 4, "Z") @ Matrix.Scale(q["scale"], 4) @ W; S.collection.objects.link(o)
        fm = bpy.data.materials.new("man"); fm.use_nodes = True; next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.7, .06, .05, 1)
        for p in s.__dict__.get("people", []): add_box("man", p, (.24, .42, 1.5), 0, fm); add_box("head", (p[0], p[1], p[2] + 1.54), (.2, .18, .26), 0, fm)
        for n, d in s.M.items():                                              # glass that reflects the sky and lights up at night
            m = bpy.data.materials.get(n)
            if not m or d.get("kind") not in ("glass_window", "glass_tower"): continue
            nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); tw = d["kind"] == "glass_tower"; b.inputs["Metallic"].default_value = .85 if tw else .35; c = srgb(d["color"]); f = 1.0 if tw else .5; b.inputs[0].default_value = (c[0] * f, c[1] * f, c[2] * f, 1)
            uv = nt.nodes.new("ShaderNodeUVMap"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "DIVIDE"; vm.inputs[1].default_value = (3.0, 3.6, 1); fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"; gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 1 - d.get("lit", .4); gt.name = "lit"; mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 0; mu.name = "night"
            nt.links.new(uv.outputs[0], vm.inputs[0]); nt.links.new(vm.outputs[0], fl.inputs[0]); nt.links.new(fl.outputs[0], wn.inputs["Vector"]); nt.links.new(wn.outputs["Value"], gt.inputs[0]); nt.links.new(gt.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1, .72, .42, 1)
        AVG = dict(wood_teak="a8713f", wood_deck="9a7c5e", wood_painted="e9e4d8", roof_gravel="a39c90", concrete_smooth="b9b6ae", concrete_wall="a8a49b", concrete_slab="b3aea4", paving_deco="d8cbb8", terrazzo_pink="e6cfc6", floor_epoxy="8e9496", stucco_worn="e2ddd2", marble_white="e6e4df", tile_checker="8d8a86", metal_brushed="b4b7ba", pool_tiles="7fc6d2", asphalt_new="3c3d40", paving_coral="d9b8a0", plaster_wall="dedbd4", rock_coral="c9bda4")
        for n, d in s.M.items():                                              # textures that are not painted yet: average colour
            m = bpy.data.materials.get(n)
            if m and d.get("tex") in AVG and not os.path.exists(f"{ROOT}/SourceArt/ComfyUI/textures/{d['tex']}.png"): c = [a * b for a, b in zip(srgb(AVG[d["tex"]]), srgb(d.get("color", "ffffff")))]; next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs[0].default_value = (*c, 1)
        for m in bpy.data.materials: m.use_backface_culling = not m.name.startswith(("Foliage", "_imp", "Glass_Store", "Glass_Clear", "Glass_Rail"))      # as in Unreal: wrong way round = hole
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 3000; S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = size; S.eevee.taa_render_samples = 32; lamps = []
        try: S.eevee.use_raytracing = True
        except Exception: pass
        for l in s.lights:
            t = {"point": "POINT", "spot": "SPOT", "rect": "AREA"}[l["kind"]]; d = bpy.data.lights.new("l", t); d.energy = l["lumens"] / 12; d.color = srgb(l["color"]); o = bpy.data.objects.new("l", d); o.location = l["p"]; o.rotation_euler = Vector(l["dir"]).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o); lamps.append(o)
            if t == "SPOT": d.spot_size = rad(min(170, l["cone"] * 2)); d.spot_blend = .6
        os.makedirs(ROOT + "/SourceArt/Models/_preview", exist_ok=True); only = [a[8:].split(",") for a in sys.argv if a.startswith("--views=")]
        for n, p, t, lens, *night in views:
            if only and n not in only[0]: continue
            nx = bool(night); E = rp.color_ramp.elements
            while len(E) > 2: E.remove(E[1])
            C = [(.0, (.012, .010, .02, 1)), (.5, (.05, .035, .06, 1)), (.56, (.02, .025, .06, 1)), (1, (.006, .009, .025, 1))] if nx else [(0, (.28, .22, .2, 1)), (.5, (1.0, .56, .28, 1)), (.6, (.72, .52, .50, 1)), (.75, (.28, .42, .68, 1)), (1, (.13, .26, .52, 1))]
            E[0].position, E[0].color = C[0]; E[-1].position, E[-1].color = C[-1]
            for q, c in C[1:-1]: e = E.new(q); e.color = c
            mx.inputs[7].default_value = (.05, .03, .05, 1) if nx else (1.0, .62, .48, 1); bg.inputs[1].default_value = 1.0 if nx else .85; su.data.energy = .12 if nx else 4.4; su.data.color = (.5, .6, 1) if nx else (1, .78, .55); back = n.startswith("back") or n.startswith("side"); su.rotation_euler = Euler((rad(58), 0, rad(62 if not back else 235)))
            S.render.resolution_x, S.render.resolution_y = (850, 1200) if n in ("front", "back", "side", "night") and s.tall else size
            for m in bpy.data.materials:
                if m.use_nodes and "night" in m.node_tree.nodes: m.node_tree.nodes["night"].inputs[1].default_value = .9 if nx else 0
            for o in lamps: o.hide_render = not nx
            cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{s.id}_{n}.png"; bpy.ops.render.render(write_still=True)

    def backcheck(s):
        """Paints every face that is seen from behind red (Unreal would draw nothing there) and reports how much of each picture is red."""
        S = bpy.context.scene; g = bpy.data.objects.get(s.id + "__glass"); g and setattr(g, "hide_render", True); w = bpy.data.worlds.new("w"); S.world = w; m = bpy.data.materials.new("back"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); a = nt.nodes.new("ShaderNodeEmission"); b = nt.nodes.new("ShaderNodeEmission"); ge = nt.nodes.new("ShaderNodeNewGeometry"); dt_ = nt.nodes.new("ShaderNodeVectorMath"); dt_.operation = "DOT_PRODUCT"; dt_.inputs[1].default_value = (.5, .35, .7); mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY_ADD"; mu.inputs[1].default_value = .3; mu.inputs[2].default_value = .35
        b.inputs[0].default_value = (1, 0, 0, 1); L = nt.links; L.new(ge.outputs["Normal"], dt_.inputs[0]); L.new(dt_.outputs["Value"], mu.inputs[0]); L.new(mu.outputs[0], a.inputs["Strength"]); a.inputs[0].default_value = (0, 1, .6, 1); L.new(ge.outputs["Backfacing"], mx.inputs[0]); L.new(a.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); bpy.context.view_layer.material_override = m
        P = np.array([v[:] for v in s.v]); lo, hi = P.min(0), P.max(0); R = float(max(hi - lo)); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 2000; S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 1; S.render.resolution_x, S.render.resolution_y = 480, 360; S.view_settings.view_transform = "Raw"; out = f"{ROOT}/Saved/downtown_back"; os.makedirs(out, exist_ok=True); res = []
        V = [(f"low{i}", (cos(t) * (hi[0] + 8), sin(t) * (hi[1] + 8), 1.7), (0, 0, min(5, hi[2] * .4)), 20) for i, t in enumerate(np.arange(0, 6.2, pi / 4) + .3)] + [(f"high{i}", (cos(t) * R * .9, sin(t) * R * .9, hi[2] + R * .35), (0, 0, hi[2] * .75), 26) for i, t in enumerate(np.arange(0, 6.2, pi / 2) + .6)] + [("arcade1", (hi[0] - 1.2, hi[1] + 4, 1.7), (hi[0] - 3, 0, 2), 20), ("arcade2", (hi[0] - 1.2, lo[1] - 4, 1.7), (hi[0] - 3, 0, 2), 20)] + [(n, p, t, 20) for n, p, t in s.__dict__.get("spots", [])]
        for n, p, t, lens in V:
            cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); f = f"{out}/{s.id}_{n}.png"; S.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); q = np.array(im.pixels[:]).reshape(-1, 4); r = float(((q[:, 0] > .6) & (q[:, 1] < .3)).mean() * 100); res.append((round(r, 2), n))
        print("   seen from behind, % of the picture:", " ".join(f"{n}={r}" for r, n in sorted(res, reverse=True)[:14]))

    def done(s, views, max_tris=160000):
        r = s.finish(preview=False, max_tris=max_tris)
        print("   materials:", " ".join(s.names)); from collections import Counter; print("   props:", len(s.props), dict(Counter(q["mesh"] for q in s.props))); print("   triangles:", " ".join(f"{a}={b}" for a, b in sorted(s.stats.items(), key=lambda q: -q[1])[:12]))
        if "--backcheck" in sys.argv: s.backcheck()
        elif "--nopic" not in sys.argv: s.shoot(views)
        return r


def main(table):
    import traceback
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; ids = [x for x in a if not x.startswith("--")] or list(table); bad = []
    for i in ids:
        try: table[i]()
        except Exception: bad.append(i); traceback.print_exc()
    if bad: sys.exit("FAILED " + " ".join(bad))
