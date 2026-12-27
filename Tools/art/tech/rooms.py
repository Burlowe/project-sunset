"""Blender: 16 furnished rooms, seen through their open front, for the interior mapping of the windows.
python Tools/heavy.py --lane blender --name tech --timeout 900 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/tech/rooms.py -- [cells]
Room 4.0 x 2.8 m, 4.5 m deep; the camera stands 4.5 m in front of the opening, which fills the picture exactly, so a point at depth d is found at xy * 4.5 / (4.5 + d) (M_Glass_Window does that).
Cells 0-9 homes and hotel, 10-13 offices, 14-15 shop store and stairs. Two pictures per cell: day (light from the window) and night (lamps on)."""
import bpy, math, os, random, sys
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); OUT = ROOT + "/SourceArt/Textures/_fx/rooms"; os.makedirs(OUT, exist_ok=True)
W, H, D = 4.0, 2.8, 4.5; X0, X1 = -W / 2, W / 2
lin = lambda h: tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


class Room:
    def __init__(s, seed): s.R = random.Random(seed); s.lamps = []; s.mats = {}; bpy.ops.wm.read_factory_settings(use_empty=True); s.S = bpy.context.scene
    def mat(s, c, rough=.6, emit=0, noise=0, metal=0):
        k = (c, rough, emit, noise, metal)
        if k in s.mats: return s.mats[k]
        m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*lin(c), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if emit: b.inputs["Emission Color"].default_value = (*lin(c), 1); s.lamps.append((b.inputs["Emission Strength"], emit))
        if noise:
            t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = noise; t.inputs["Detail"].default_value = 6; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*[x * .72 for x in lin(c)], 1); mx.inputs[7].default_value = (*[min(1, x * 1.18) for x in lin(c)], 1); nt.links.new(t.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        s.mats[k] = m; return m
    def fin(s, m, bevel=0, smooth=False):
        o = bpy.context.object; o.data.materials.append(m)
        if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
        if smooth or bevel: [setattr(p, "use_smooth", True) for p in o.data.polygons]
        if bevel: o.modifiers.new("w", "WEIGHTED_NORMAL")
        return o
    def box(s, size, loc, c, bevel=.012, rot=0, **k):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, math.radians(rot))); bpy.context.object.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False); return s.fin(s.mat(c, **k), min(bevel, min(size) * .45))
    def cyl(s, r, h, loc, c, r2=None, rot=(0, 0, 0), **k):
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=h, location=loc, rotation=rot, vertices=28); return s.fin(s.mat(c, **k), 0, True)
    def ball(s, r, loc, c, sc=(1, 1, 1), **k): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12); bpy.context.object.scale = sc; return s.fin(s.mat(c, **k), 0, True)
    def light(s, loc, w, c, r=.08):
        L = bpy.data.lights.new("l", "POINT"); L.energy = 0; L.color = lin(c); L.shadow_soft_size = r; o = bpy.data.objects.new("l", L); o.location = loc; s.S.collection.objects.link(o); s.lamps.append((L, w))
    # ---- room parts. y = depth from the window
    def shell(s, wall, floor="b08a62", ceil="efeae0", accent=None, wood=True, panels=False):
        t = .1; s.box((W + .4, D, t), (0, D / 2, -t / 2), floor, 0, noise=3); s.box((W + .4, D, t), (0, D / 2, H + t / 2), ceil, 0); s.box((t, D + .4, H + .3), (X0 - t / 2, D / 2, H / 2), wall, 0); s.box((t, D + .4, H + .3), (X1 + t / 2, D / 2, H / 2), wall, 0); s.box((W + .4, t, H), (0, D + t / 2, H / 2), accent or wall, 0)
        if wood: [s.box((.006, D, .004), (X0 + .16 * i, D / 2, .001), "4c3826", 0) for i in range(26)]
        for z, h in ((.06, .12), (H - .04, .08)): s.box((W, .025, h), (0, D - .012, z), "f4f1ea", .006); [s.box((.025, D, h), (x, D / 2, z), "f4f1ea", .006) for x in (X0 + .012, X1 - .012)]
    def sofa(s, x, y, c, w=2.0, rot=0):
        with_ = lambda dx, dy: (x + dx * math.cos(math.radians(rot)) - dy * math.sin(math.radians(rot)), y + dx * math.sin(math.radians(rot)) + dy * math.cos(math.radians(rot)))
        s.box((w, .85, .26), (*with_(0, 0), .24), c, .06, rot, noise=30); s.box((w, .24, .62), (*with_(0, .34), .52), c, .09, rot, noise=30); [s.box((.22, .85, .5), (*with_(q * (w / 2 - .08), 0), .38), c, .08, rot, noise=30) for q in (-1, 1)]; n = 2 if w < 2.1 else 3
        for i in range(n): cx = (i - (n - 1) / 2) * (w - .42) / n; s.box(((w - .44) / n, .6, .16), (*with_(cx, -.08), .44), c, .06, rot, noise=30)
        for i in (-1, 1): s.box((.42, .14, .40), (*with_(i * (w / 2 - .42), .12), .66), s.R.choice(["e6b04a", "e87f5e", "4f9fa3", "f0e6d2", "304c6e"]), .07, rot + i * 8)
    def lamp(s, x, y, c="ffd9a0", w=70, h=1.55): s.cyl(.14, .03, (x, y, .015), "2b2723", metal=1, rough=.3); s.cyl(.012, h, (x, y, h / 2), "2b2723", metal=1, rough=.3); s.cyl(.20, .26, (x, y, h + .1), c, .14, emit=5); s.light((x, y, h + .34), w * .5, c); s.light((x, y, h - .1), w * .5, c)
    def tlamp(s, x, y, z, c="ffd2a0", w=30): s.cyl(.07, .2, (x, y, z + .1), s.R.choice(["d8cbb0", "4f8e92", "b9653f"]), .05); s.cyl(.14, .17, (x, y, z + .3), c, .10, emit=5); s.light((x, y, z + .46), w * .5, c, .05); s.light((x, y - .2, z + .25), w * .5, c, .05)
    def pendant(s, x, y, z=1.9, c="ffdcaa", w=70, r=.2): s.cyl(.004, H - z, (x, y, (H + z) / 2), "222222"); s.cyl(r, .18, (x, y, z), s.R.choice(["2b2b2e", "e9e4d8", "c0643f", "3e7f80"]), .05); s.ball(.06, (x, y, z - .08), c, emit=20); s.light((x, y, z - .2), w, c)
    def picture(s, x, z, w, h, side=0):
        P = [["f2e8d5", "e87f5e", "2f6f7a", "e6b04a"], ["10243f", "ee6a4a", "f7c873", "7fb7be"], ["f6efe4", "304c6e", "c9734f", "a8c4a2"]][s.R.randrange(3)]
        def put(sz, off, c, d):
            a, b = off
            if side == 0: s.box((sz[0], .02, sz[1]), (x + a, D - .03 - d, z + b), c, .003)
            else: s.box((.02, sz[0], sz[1]), (side * (W / 2 - .03 - d), x + a, z + b), c, .003)
        put((w + .08, h + .08), (0, 0), s.R.choice(["1f1d1b", "e9e2d2", "8a6238"]), 0); put((w, h), (0, 0), P[0], .008)
        for i in range(4): q = s.R.uniform(.18, .5); put((w * q, h * s.R.uniform(.15, .45)), (s.R.uniform(-.24, .24) * w, s.R.uniform(-.25, .25) * h), P[1 + i % 3], .012 + .003 * i)
    def plant(s, x, y, h=1.1):
        s.cyl(.15, .32, (x, y, .16), s.R.choice(["c4683f", "efe9dc", "3b4a52"]), .19); R = s.R
        for i in range(17):
            a, l, t = R.uniform(0, 6.28), R.uniform(.45, .8) * h, R.uniform(.3, 1.0); p = Vector((x, y, .3)); prev = p
            for j in range(1, 5): q = Vector((x + math.cos(a) * l * t * (j / 4)**1.3, y + math.sin(a) * l * t * (j / 4)**1.3, .3 + l * (j / 4) * (1.35 - .5 * t * (j / 4)))); m = (prev + q) / 2; bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, location=m, segments=8, ring_count=5); o = bpy.context.object; o.scale = (.05 + .05 * math.sin(j / 5 * 3.1), .012, (q - prev).length * 1.15); o.rotation_euler = (q - prev).to_track_quat("Z", "Y").to_euler(); s.fin(s.mat(R.choice(["3f6b34", "527f3c", "2f5a35"]), .45), 0, True); prev = q
    def shelf(s, x, y, w=1.2, h=2.0, c="8a6238", side=0, full=.85):
        d = .3; R = s.R; put = (lambda sz, p, col, b=.006, **k: s.box((sz[0], sz[1], sz[2]), (x + p[0], y + p[1], p[2]), col, b, **k)) if side == 0 else (lambda sz, p, col, b=.006, **k: s.box((sz[1], sz[0], sz[2]), (x + side * p[1], y + p[0], p[2]), col, b, **k))
        put((w, .02, h), (0, d / 2, h / 2), c); [put((.03, d, h), (q * w / 2, 0, h / 2), c) for q in (-1, 1)]; n = max(3, int(h / .38))
        for i in range(n + 1): put((w, d, .025), (0, 0, .06 + i * (h - .08) / n), c)
        for i in range(n):
            z = .075 + i * (h - .08) / n; u = -w / 2 + .05
            while u < w / 2 - .08:
                if R.random() > full: u += R.uniform(.05, .2); continue
                if R.random() < .1: put((.12, .12, .16), (u + .07, 0, z + .08), R.choice(["e9e2d2", "4f9fa3", "c9734f"]), .03); u += .17; continue
                b = R.uniform(.02, .05); hh = R.uniform(.18, .27); put((b * .94, .2, hh), (u + b / 2, .01, z + hh / 2), R.choice(["9c3d34", "2f5a6b", "e2c48a", "efe6d6", "38402f", "c77b3a", "20262e", "71878a", "6b2f45"]), .002); u += b
    def table(s, x, y, w, d, h=.74, c="7a5434", legs=True): s.box((w, d, .04), (x, y, h), c, .01, noise=6); [s.box((.05, .05, h), (x + i * (w / 2 - .06), y + j * (d / 2 - .06), h / 2), c, .008) for i in (-1, 1) for j in (-1, 1)] if legs else s.cyl(.05, h, (x, y, h / 2), c)
    def chair(s, x, y, rot=0, c="d8c7a4"):
        a = math.radians(rot); f = lambda dx, dy: (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a)); s.box((.42, .42, .05), (*f(0, 0), .45), c, .015, rot); s.box((.40, .04, .42), (*f(0, .2), .72), c, .015, rot); [s.cyl(.016, .45, (*f(i * .17, j * .17), .225), "3a2f26") for i in (-1, 1) for j in (-1, 1)]
    def bed(s, x, y, c, w=1.5, head="7a5434"):
        s.box((w + .06, 2.0, .28), (x, y, .2), head, .03); s.box((w, 1.96, .22), (x, y, .44), "f3efe6", .08); s.box((w + .06, 1.3, .16), (x, y - .36, .5), c, .07, noise=14); s.box((w + .2, .07, 1.05), (x, y + 1.02, .62), head, .03); [s.box((w * .42, .36, .16), (x + q * w * .24, y + .72, .62), "faf7f0", .07) for q in (-1, 1)]; s.box((w * .5, .2, .22), (x, y + .5, .64), s.R.choice(["e87f5e", "e6b04a", "4f9fa3"]), .08)
    def tv(s, x, z, w=1.2): s.box((w, .04, w * .57), (x, D - .06, z), "0a0b0d", .008, rough=.15); s.box((w * .96, .01, w * .53), (x, D - .084, z), "5f9ad8", 0, emit=.8); s.light((x, D - .5, z), 9, "7fb0ff", .3)
    def door(s, x, c="efeae0"): s.box((1.0, .06, 2.15), (x, D - .02, 1.07), "f7f4ec", .01); s.box((.86, .05, 2.05), (x, D - .05, 1.03), c, .008); [s.box((.62, .02, .72), (x, D - .08, z), c, .02) for z in (.55, 1.45)]; s.ball(.03, (x + .35, D - .1, 1.0), "c79a4b", metal=1, rough=.25)
    def desk(s, x, y, rot=0): s.table(x, y, 1.4, .7, .74, s.R.choice(["d9cdb8", "e8e6e1", "8a6a4a"])); s.box((.56, .03, .34), (x - .1, y + .1, 1.02), "0d0e11", .008); s.box((.52, .008, .30), (x - .1, y + .08, 1.02), "9fc4e8", 0, emit=1.1); s.box((.05, .05, .2), (x - .1, y + .12, .84), "222222"); s.box((.42, .14, .02), (x - .1, y - .18, .77), "e6e6e6", .004); s.box((.22, .3, .06), (x + .45, y, .79), "f4f2ec", .004); s.box((.46, .46, .08), (x, y - .62, .48), "26292e", .03); s.box((.44, .07, .55), (x, y - .86, .8), "26292e", .03); s.cyl(.03, .45, (x, y - .62, .25), "555555", metal=1)
    def panels(s, c="f3f7ff", w=60):
        for i in (-1, 1):
            for y in (1.1, 3.0): s.box((1.1, .55, .02), (i * .95, y, H - .015), c, 0, emit=6); s.light((i * .95, y, H - .25), w, c, .3)


def build(n):
    s = Room(100 + n); R = s.R
    if n == 0: s.shell("e9dcc2", accent="5f9a98"); s.sofa(-.2, D - .75, "d9cdb6", 2.1); s.lamp(1.45, D - .55); s.picture(-.2, 1.72, 1.1, .7); s.plant(-1.65, D - .5, 1.2); s.box((1.0, .55, .06), (-.2, 2.55, .36), "7a5434", .02); s.box((2.3, 1.6, .02), (-.2, 2.7, .012), "c9674a", .005, noise=20); s.picture(2.4, 1.65, .6, .8, -1); s.shelf(X1 - .17, 2.2, 1.1, 1.9, "e9e2d2", 1)
    if n == 1: s.shell("f3e6da", "8b6a4c", accent="c9785a"); s.sofa(-1.35, 2.6, "3d6672", 1.8, 90); s.tv(.45, 1.35, 1.35); s.box((2.0, .42, .42), (.45, D - .3, .25), "6b4a32", .015, noise=8); s.tlamp(1.7, D - .35, .02, w=35); s.plant(-1.55, D - .4, 1.4); s.pendant(.1, 2.3, 2.1, r=.28); s.picture(2.0, 1.7, 1.0, .7, 1)
    if n == 2: s.shell("dfe3dc", accent="9db7ad"); s.bed(0, D - 1.15, "e8e0d0"); s.table(-1.25, D - .3, .5, .42, .5); s.table(1.25, D - .3, .5, .42, .5); s.tlamp(-1.25, D - .3, .52); s.tlamp(1.25, D - .3, .52); s.picture(0, 1.85, 1.3, .55); s.box((2.6, 1.4, .02), (0, 1.9, .012), "efe6d6", .005, noise=20); s.box((.6, 1.4, 2.2), (X0 + .3, 1.5, 1.1), "f4f1ea", .015)
    if n == 3: s.shell("f0c9b4", "a57c56"); s.bed(-.5, D - 1.15, "3f7a86", 1.4, "efe9dc"); s.table(.75, D - .3, .5, .42, .5, "efe9dc"); s.tlamp(.75, D - .3, .52, "ffc890"); s.picture(-.5, 1.8, .8, .8); s.lamp(1.6, 1.9, "ffd0a0", 40); s.shelf(X1 - .17, 3.4, 1.0, 1.6, "8a6238", 1, .7); s.plant(-1.65, 1.6, 1.0)
    if n == 4:
        s.shell("f2ead8", "c9b89a", wood=False); s.box((3.2, .6, .88), (-.3, D - .3, .44), "4f8e8a", .01); s.box((3.24, .64, .05), (-.3, D - .32, .91), "efe9dc", .01); s.box((3.2, .015, .55), (-.3, D - .02, 1.24), "f7f6f1", .003); s.box((2.2, .34, .7), (-.8, D - .17, 1.95), "4f8e8a", .01); s.box((.75, .68, 2.0), (1.6, D - .36, 1.0), "e4e8ea", .04, rough=.3)
        for i in range(6): s.box((.012, .02, .7), (-1.75 + i * .53, D - .615, .45), "2c5250", 0); s.cyl(.05, .16, (-1.6 + i * .33, D - .3, 1.0), R.choice(["c9734f", "efe9dc", "e6b04a", "2f5a6b"]))
        s.table(0, 2.0, 1.5, .8); [s.chair(x, 2.0 + q * .62, 180 if q < 0 else 0) for x in (-.4, .4) for q in (-1, 1)]; s.pendant(-.35, 2.0, 1.75, w=50); s.pendant(.35, 2.0, 1.75, w=50); s.box((2.1, .05, .03), (-.8, D - .3, 1.58), "fff0d6", 0, emit=8); s.light((-.8, D - .45, 1.45), 25, "ffe6c0"); s.ball(.12, (0, 2.0, .84), "e8862e")
    if n == 5: s.shell("cfd9d6", "7b5a3e", accent="304c5c"); s.table(0, D - 1.7, 1.9, .95); [s.chair(x, D - 1.7 + q * .7, 180 if q < 0 else 0, "c9a06a") for x in (-.6, 0, .6) for q in (-1, 1)]; s.pendant(0, D - 1.7, 1.7, w=110, r=.34); s.picture(0, 1.65, 1.5, .8); s.shelf(X0 + .17, 2.6, 1.2, 1.1, "7a5434", -1, .8); s.plant(1.6, D - .45, 1.5); s.cyl(.09, .24, (.1, D - 1.7, .88), "4f9fa3", .05)
    if n == 6: s.shell("e6d9bd", "6f4d34"); s.shelf(-.75, D - .17, 2.3, 2.45, "6b4a32", 0, .95); s.shelf(X1 - .17, 3.0, 1.6, 2.45, "6b4a32", 1, .92); s.table(.9, 2.7, 1.2, .65, .74, "5a3b27"); s.tlamp(.6, 2.75, .76, "ffcf8f", 55); s.chair(.9, 2.05, 180, "7a2f2c"); s.lamp(-1.6, 2.2, w=45); s.box((2.4, 1.8, .02), (-.2, 2.2, .012), "7c2f33", .005, noise=24)
    if n == 7: s.shell("f4dcd2", "d8c3a0", accent="ef9a94"); s.bed(-.1, D - 1.1, "f6efe4", 1.8, "e2b16a"); [s.cyl(.28 + .14 * i, .05, (-.1, D - .04 - .012 * i, 1.35), "e2b16a" if i % 2 else "f6e6cf", rot=(math.pi / 2, 0, 0)) for i in (3, 2, 1)]; s.table(-1.4, D - .3, .45, .4, .5, "efe9dc"); s.table(1.25, D - .3, .45, .4, .5, "efe9dc"); s.tlamp(-1.4, D - .3, .52, "ffc994", 32); s.tlamp(1.25, D - .3, .52, "ffc994", 32); s.plant(1.65, 2.2, 1.0); s.tv(9, 1, .1)
    if n == 8: s.shell("dfe8e4", "bfa27c"); s.sofa(.2, D - .8, "e6a24a", 2.3); s.plant(-1.6, D - .5, 1.5); s.plant(1.65, D - .4, 1.3); s.plant(-1.5, 1.7, .9); s.pendant(0, 2.2, 2.0, "ffe2b8", 80, .26); s.picture(-.45, 1.75, .6, .8); s.picture(.45, 1.75, .6, .8); s.table(.2, 2.4, .9, .5, .38); s.box((2.4, 1.7, .02), (.2, 2.5, .012), "efe6d6", .005, noise=22)
    if n == 9: s.shell("b8c7d6", "8f7355"); s.table(-.6, D - .45, 1.7, .6, .74, "e9e2d2"); s.box((.9, .03, .5), (-.7, D - .3, 1.14), "0d0e11", .008); s.box((.86, .01, .46), (-.7, D - .32, 1.14), "c27bff", 0, emit=2.2); s.light((-.7, D - .8, 1.2), 28, "a66bff", .3); s.chair(-.6, D - 1.2, 180, "2a2d33"); s.picture(1.1, 1.6, .7, 1.0); s.bed(1.0, 2.0, "d9574f", 1.0); s.shelf(X0 + .17, 2.4, 1.1, 1.8, "e9e2d2", -1, .6); s.lamp(1.6, D - .4, "ffb98a", 24)
    if n in (10, 11): s.shell("eceeee" if n == 10 else "dfe4e8", "6d7278", "f7f8f8", "3f6f88" if n == 10 else None, wood=False); s.panels("f4f8ff" if n == 10 else "fff3df"); s.desk(-1.0, 1.7); s.desk(.95, 1.7); s.desk(-1.0, 3.5); s.desk(.95, 3.5) if n == 10 else s.plant(1.5, 4.0, 1.5); s.picture(.2, 1.7, 1.2, .8); s.shelf(X1 - .17, 3.2, 1.4, 1.5, "c9cdd1", 1, .8)
    if n == 12: s.shell("e6e9ea", "7a6a5a", "f7f8f8", "c9b28c", wood=False); s.panels("ffffff", 45); s.table(0, 2.5, 1.3, 2.9, .74, "4a3425"); [s.chair(q * .95, y, -q * 90, "23262b") for q in (-1, 1) for y in (1.4, 2.1, 2.8, 3.5)]; s.box((1.8, .05, 1.0), (0, D - .05, 1.55), "101216", .01); s.box((1.72, .02, .93), (0, D - .085, 1.55), "8fc7ff", 0, emit=1.4)
    if n == 13: s.shell("d7dcdc", "8a8f92", "f2f3f2", "e0a24a", wood=False); s.panels("eef5ff", 50); s.shelf(-1.1, D - .17, 1.5, 2.2, "b9bec2", 0, .9); s.door(1.0, "7a8a92"); s.desk(.6, 2.3); s.plant(-1.6, 1.8, 1.3); s.box((.5, .5, .9), (1.65, 3.6, .45), "e9ebec", .02)
    if n == 14:
        s.shell("d9d2c2", "9a948a", wood=False); s.panels("fff2dc", 38); s.shelf(-.9, D - .17, 1.9, 2.3, "a9adb0", 0, .5); s.shelf(X1 - .17, 2.6, 2.2, 2.3, "a9adb0", 1, .5)
        for i in range(16): a = R.uniform(.28, .5); s.box((a, a, a * .8), (R.uniform(-1.6, 1.0), R.uniform(2.6, 4.0), a * .4 + (.4 if R.random() < .4 else 0)), R.choice(["b98a56", "a87a48", "c79c66"]), .008, R.uniform(-25, 25))
    if n == 15:
        s.shell("f1e4cc", "b7a48a", wood=False, accent="6ba7a4"); s.door(-1.0, "e9775d"); [s.box((1.3, .27, .17), (1.2, 2.0 + i * .27, .085 + i * .17), "d9cbb0", .01) for i in range(9)]; s.tube = None; s.box((.05, 2.7, .05), (.52, 3.2, 1.75), "3a2f26", .02, 0).rotation_euler = (math.atan2(.17, .27), 0, 0); s.ball(.16, (-.2, 2.4, H - .2), "ffe4bc", emit=6); s.light((-.2, 2.4, H - .5), 95, "ffdcae"); s.plant(-1.65, 3.3, 1.1); s.picture(3.0, 1.6, .6, .8, -1)
    return s


def render(s, n):
    S = s.S; S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = 1200, 840; S.eevee.taa_render_samples = 48; S.view_settings.view_transform = "Standard"
    for k, v in dict(use_raytracing=True, use_shadows=True).items():
        try: setattr(S.eevee, k, v)
        except Exception as e: print(k, e)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(c); S.camera = c; c.location = (0, -D, H / 2); c.rotation_euler = (math.pi / 2, 0, 0); c.data.sensor_fit = "HORIZONTAL"; c.data.angle_x = 2 * math.atan(W / 2 / D); c.data.clip_start = .1
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); A = bpy.data.lights.new("win", "AREA"); A.shape = "RECTANGLE"; A.size, A.size_y = W * .95, H * .9; o = bpy.data.objects.new("win", A); o.location = (0, -.25, H / 2 + .1); o.rotation_euler = (math.radians(82), 0, 0); S.collection.objects.link(o)
    def go(tag, amb, col, win, wc, lamps):
        bg.inputs[0].default_value = (*lin(col), 1); bg.inputs[1].default_value = amb; A.energy = win; A.color = lin(wc)
        for l, v in s.lamps:
            if hasattr(l, "energy"): l.energy = v * lamps
            else: l.default_value = v * (lamps if lamps else .02)
        S.render.filepath = f"{OUT}/{n:02d}_{tag}.png"; bpy.ops.render.render(write_still=True)
    go("day", .26, "cfe0f4", 85, "e6f0ff", 0); go("night", .10, "e8b27a" if n < 10 or n > 13 else "c8d4ea", 0, "ffffff", 1.9 if n < 10 or n > 13 else .9)


A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for n in [int(a) for a in A] or range(16): render(build(n), n); print("ROOM", n, flush=True)
