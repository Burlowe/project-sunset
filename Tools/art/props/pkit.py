"""Kit of the props team: Kit plus numpy meshes with vertex colours (R wind weight, G phase, B ambient occlusion), own preview light with a 1.8 m person, id registry.

    @prop("palm_royal_l", "hull", "tree, 15 m", n=60)
    def _(k): ...
Run: Blender ... --python Tools/art/props/<veg|street>.py -- id id* ... ("all"; a * matches). Every id gives SourceArt/Models/props/<id>.glb + .json and pictures in _preview.
Unreal's mesh builder writes vertex colours with FLinearColor::ToFColor(true) (StaticMeshBuilder.cpp), which bends the numbers; the values are stored the other way round here, so that the VertexColor node reads exactly what R, G, B say."""
import bpy, bmesh, fnmatch, json, math, os, sys, time, traceback
import numpy as np
from mathutils import Matrix, Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import Kit, ROOT, CLEAR, srgb
REG = {}


def prop(id, col="none", what="", brk=False, n=1, views=None, **kw):
    """col: none, box, hull, mesh (collision hint). brk: breaks when a car hits it. n: instances expected in the town."""
    def deco(f): REG[id] = dict(f=f, col=col, what=what, brk=brk, n=n, views=views, kw=kw); return f
    return deco


class PKit(Kit):
    def __init__(s, id): super().__init__(id, team="props", folder="props", footprint=False); s.ch = []

    def mesh(s, V, F, mat, UV, N=None, R=0.0, G=0.0, B=1.0):
        """V (n, 3), F (m, 3) or (m, 4), UV (n, 2) per vertex, N normals (n, 3) or None, R, G, B numbers or (n,)."""
        if mat not in s.M: raise KeyError(mat)
        T = np.array(s.stack[-1]); V = np.asarray(V, float) @ T[:3, :3].T + T[:3, 3]; n = len(V); F = np.asarray(F, int)
        if F.shape[1] == 4: F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
        if N is not None: N = np.asarray(N, float) @ np.linalg.inv(T[:3, :3]); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
        if np.linalg.det(T[:3, :3]) < 0: F = F[:, ::-1]
        C = np.ones((n, 4)); C[:, 0], C[:, 1], C[:, 2] = np.clip(R, 0, 1), np.asarray(G) % 1.0, np.clip(B, 0, 1); s.ch.append((V, F, mat, np.asarray(UV, float), N, C))

    # ---- solid helpers (UV in metres unless said otherwise)
    def box(s, size, loc, mat, bevel=0.0, yaw=0, faces="all", taper=1.0):
        """Wood: the grain (v of the picture) follows the longest side, and every board gets its own part of the picture."""
        s.grain = (max(range(3), key=lambda i: size[i]), Vector(loc), (len(s.f) * .377) % 1, (len(s.f) * .619) % 1) if ("Wood" in mat or "Teak" in mat) and not mat.startswith("Wood_") else None; super().box(size, loc, mat, bevel, yaw, faces, taper); s.grain = None

    def add(s, verts, faces, mat, uv=None, smooth=False):
        g = getattr(s, "grain", None)
        if uv is None and g:
            V = [Vector(p) for p in verts]; ax = Vector([float(i == g[0]) for i in range(3)]); uv = []
            for f in faces: P = [V[i] for i in f]; n = Vector((0, 0, 0)); [n.__iadd__((P[i] - P[0]).cross(P[i + 1] - P[0])) for i in range(1, len(P) - 1)]; t = n.normalized().cross(ax); t = t.normalized() if t.length > .3 else Vector([float(i == (g[0] + 1) % 3) for i in range(3)]); uv.append([(p.dot(t) + g[2], p.dot(ax) + g[3]) for p in P])
        super().add(verts, faces, mat, uv, smooth)

    def lathe(s, prof, loc, mat, seg=32, arc=(0, 360)):
        """Like Kit.lathe, but the texture runs around the body without a jump at every face."""
        full = arc[1] - arc[0] >= 360; n = seg if full else seg + 1; A = [math.radians(arc[0] + (arc[1] - arc[0]) * i / seg) for i in range(seg + 1)]; m = len(prof); rm = max(r for r, _ in prof) or 1; L = [0.0]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]): L.append(L[-1] + math.hypot(r1 - r0, z1 - z0))
        t = s.M[mat].get("tile", 1) or 1; c = 2 * math.pi * rm; ku = (max(1, round(c / t)) * t / c if c > t * .6 else 1) * rm
        with s.at(loc): s.add([(r * math.cos(a), r * math.sin(a), z) for a in A[:n] for r, z in prof], [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1) for i in range(seg) for j in range(m - 1)], mat, [[(A[i] * ku, L[j]), (A[i + 1] * ku, L[j]), (A[i + 1] * ku, L[j + 1]), (A[i] * ku, L[j + 1])] for i in range(seg) for j in range(m - 1)], smooth=True)

    def cyl(s, r, h, loc, mat, seg=24, r2=None, caps=True, axis="z", arc=(0, 360)):
        r2 = r if r2 is None else r2
        with s.at(loc, 0, 90 if axis == "x" else 0, -90 if axis == "y" else 0):
            z0, z1 = (0, h) if axis == "z" else (-h / 2, h / 2); s.lathe([(r, z0), (r2, z1)], (0, 0, 0), mat, seg, arc)
            if caps and arc[1] - arc[0] >= 360: P = [(math.cos(2 * math.pi * i / seg), math.sin(2 * math.pi * i / seg)) for i in range(seg)]; s.add([(r * x, r * y, z0) for x, y in P] + [(r2 * x, r2 * y, z1) for x, y in P], ([tuple(range(seg))[::-1]] if r > 1e-4 else []) + ([tuple(range(seg, 2 * seg))] if r2 > 1e-4 else []), mat)

    def pipe(s, path, r, mat, seg=10, closed=False, caps=True, squash=1.0):
        """Round bar along any path, also vertical ones; r: number or one per point."""
        P = [Vector(p) for p in path]; n = len(P); R = list(r) if hasattr(r, "__len__") else [r] * n; T = [((P[(i + 1) % n] - P[i - 1]) if closed else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)])).normalized() for i in range(n)]; a = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0)); X = (a - T[0] * a.dot(T[0])).normalized(); V, L, l = [], [], 0.0
        for i in range(n):
            X = (X - T[i] * X.dot(T[i])).normalized(); Y = T[i].cross(X); l += (P[i] - P[i - 1]).length if i else 0; L.append(l); k = 1.0
            if 0 < i < n - 1 or closed: d = (P[i] - P[i - 1]).normalized().dot((P[(i + 1) % n] - P[i]).normalized()); k = min(1.6, 1 / max(.3, math.sqrt(max(0, (1 + d) / 2))))
            V += [P[i] + X * (math.cos(2 * math.pi * j / seg) * R[i] * k) + Y * (math.sin(2 * math.pi * j / seg) * R[i] * squash) for j in range(seg)]
        L.append(l + (P[0] - P[-1]).length); c = 2 * math.pi * max(R); m = n if closed else n - 1; F = [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % n) * seg + (j + 1) % seg, ((i + 1) % n) * seg + j) for i in range(m) for j in range(seg)]
        s.add(V, F, mat, [[(j / seg * c, L[i]), ((j + 1) / seg * c, L[i]), ((j + 1) / seg * c, L[i + 1]), (j / seg * c, L[i + 1])] for i in range(m) for j in range(seg)], smooth=True)
        if caps and not closed: s.add(V, [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))], mat)

    def ball(s, c, r, mat, seg=20, rings=12, z0=-1.0, z1=1.0):
        """Ellipsoid or a slice of it (z0..z1 in -1..1)."""
        r = (r,) * 3 if not hasattr(r, "__len__") else r; a0, a1 = math.asin(z0), math.asin(z1); A = [a0 + (a1 - a0) * i / rings for i in range(rings + 1)]
        with s.at(c, scale=(r[0], r[1], r[2])): s.lathe([(max(0, math.cos(a)), math.sin(a)) for a in A], (0, 0, 0), mat, seg)

    def torus(s, c, R, r, mat, seg=32, sides=8, axis="z", arc=(0, 360), squash=1.0):
        full = arc[1] - arc[0] >= 360; n = seg if full else seg + 1; P = []
        for i in range(n): a = math.radians(arc[0] + (arc[1] - arc[0]) * i / seg); u, v = R * math.cos(a), R * math.sin(a); P.append(Vector(c) + Vector(dict(z=(u, v, 0), x=(0, u, v), y=(u, 0, v))[axis]))
        s.pipe(P, r, mat, sides, closed=full, squash=squash)

    def plate(s, out, x0, x1, mat, front=None, back=None, fit=None):
        """Flat outline [(y, z), ...] (counter-clockwise seen from +X) between x0 and x1. front: a sign material on the +X side with a 0..1 UV over fit = (y0, z0, y1, z1) or the bounds."""
        n = len(out); s.add([(x0, *p) for p in out] + [(x1, *p) for p in out], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat); ys, zs = [p[0] for p in out], [p[1] for p in out]; y0, z0, y1, z1 = fit or (min(ys), min(zs), max(ys), max(zs)); uv = [((p[0] - y0) / (y1 - y0), (p[1] - z0) / (z1 - z0)) for p in out]
        s.add([(x1, *p) for p in out], [tuple(range(n))], front or mat, [uv] if front else None); s.add([(x0, *p) for p in out], [tuple(range(n))[::-1]], back or mat, [[(1 - u, v) for u, v in uv][::-1]] if back and back.startswith("Sign") else None)

    def cloth(s, f, nu, nv, mat, uv="unit", thick=0.0, size=(1, 1), smooth=True):
        """Surface f(u, v) -> (x, y, z), both sides visible."""
        V = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]; q = (1, 1) if uv == "unit" else size; U = [[(i / nu * q[0], j / nv * q[1]), ((i + 1) / nu * q[0], j / nv * q[1]), ((i + 1) / nu * q[0], (j + 1) / nv * q[1]), (i / nu * q[0], (j + 1) / nv * q[1])] for j in range(nv) for i in range(nu)]
        s.add(V, F, mat, U, smooth); W = V
        if True:
            N = [Vector((0, 0, 0)) for _ in V]
            for a, b, c, d in F: k = (Vector(V[b]) - Vector(V[a])).cross(Vector(V[d]) - Vector(V[a])); [N.__setitem__(i, N[i] + k) for i in (a, b, c, d)]
            W = [Vector(p) - n.normalized() * max(thick, .0015) for p, n in zip(V, N)]
        s.add(W, [f_[::-1] for f_ in F], mat, [[((1 - x) if uv == "unit" else x, y) for x, y in u][::-1] for u in U], smooth)

    def _mat(s, n):
        d = s.M[n]
        if d.get("kind") != "foliage": return super()._mat(n)
        m = bpy.data.materials.get(n)
        if m: return m
        m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); ad, ln = nt.nodes.new, nt.links.new; out = ad("ShaderNodeOutputMaterial"); b = ad("ShaderNodeBsdfPrincipled"); c = srgb(d["color"]); m.diffuse_color = (*c, 1); r = d["rough"]; b.inputs["Roughness"].default_value = r if not isinstance(r, list) else sum(r) / 2
        col = ad("ShaderNodeVertexColor"); col.layer_name = "Col"; sp = ad("ShaderNodeSeparateColor"); gm = ad("ShaderNodeGamma"); gm.inputs[1].default_value = 1 / 2.2; ln(col.outputs[0], gm.inputs[0]); ln(gm.outputs[0], sp.inputs[0]); tex = f"{ROOT}/SourceArt/ComfyUI/textures/{d['tex']}.png"; mx = ad("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; mx.inputs[6].default_value = (*c, 1)
        if os.path.exists(tex): t = ad("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex, check_existing=True); mp = ad("ShaderNodeMapping"); uv = ad("ShaderNodeUVMap"); mp.inputs["Scale"].default_value = (1 / d["tile"], 1 / d["tile"], 1); ln(uv.outputs[0], mp.inputs[0]); ln(mp.outputs[0], t.inputs[0]); m2 = ad("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs[0].default_value = 1; m2.inputs[7].default_value = (*c, 1); ln(t.outputs[0], m2.inputs[6]); ln(m2.outputs[2], mx.inputs[6])
        ln(sp.outputs[2], mx.inputs[7]); ln(mx.outputs[2], b.inputs["Base Color"])
        if d.get("bark"): ln(b.outputs[0], out.inputs[0]); return m
        tr = ad("ShaderNodeBsdfTranslucent"); g = ad("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs[0].default_value = 1; g.inputs[7].default_value = tuple(min(1, 1.6 * x) for x in srgb(d.get("sss", "ffffff"))) + (1,); ln(mx.outputs[2], g.inputs[6]); k = ad("ShaderNodeHueSaturation"); k.inputs["Value"].default_value = 2.2; ln(g.outputs[2], k.inputs["Color"]); ln(k.outputs[0], tr.inputs[0]); ms = ad("ShaderNodeMixShader"); ms.inputs[0].default_value = .30; ln(b.outputs[0], ms.inputs[1]); ln(tr.outputs[0], ms.inputs[2]); ln(ms.outputs[0], out.inputs[0]); return m

    def _chunk_object(s, name):
        ms = sorted({c[2] for c in s.ch}); off = 0; V, F, M, U, N, C = [], [], [], [], [], []; anyn = any(c[4] is not None for c in s.ch)
        for v, f, m, u, n, c in s.ch: V.append(v); F.append(f + off); M.append(np.full(len(f), ms.index(m))); U.append(u); N.append(n if n is not None else np.zeros_like(v)); C.append(c); off += len(v)
        V, F, M, U, N, C = (np.concatenate(x) for x in (V, F, M, U, N, C)); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.loops.add(F.size); me.polygons.add(len(F)); me.vertices.foreach_set("co", V.ravel().astype(np.float32)); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
        [me.materials.append(s._mat(m)) for m in ms]; me.polygons.foreach_set("material_index", M.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", U[F.ravel()].ravel().astype(np.float32)); at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); C[:, :3] = np.where(C[:, :3] <= .04045, C[:, :3] / 12.92, ((C[:, :3] + .055) / 1.055)**2.4); at.data.foreach_set("color", C.ravel().astype(np.float32)); me.color_attributes.active_color = at; me.validate(clean_customdata=False)
        if anyn: me.normals_split_custom_set_from_vertices(N.astype(np.float32).tolist())            # zero = automatic
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

    def _object(s, name, pick):
        a = super()._object(name, pick) if s.f else None
        if a: a.data.validate(clean_customdata=False)
        if not s.ch or not pick("surface"): return a
        b = s._chunk_object(name)
        if a is None: return b
        at = a.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.tile([0, 0, 1, 1], len(a.data.vertices)).astype(np.float32)); a.data.color_attributes.active_color = at
        for o in bpy.context.selected_objects: o.select_set(False)
        a.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active = a; bpy.ops.object.join(); return a

    def finish(s, preview=True, max_tris=240000, views=None, meta=None):
        if s.ch:
            for v, f, m, u, n, c in s.ch:
                if m not in s.names: s.names.append(m)
        a, b = s._object(s.id, lambda k: k not in CLEAR), (s._object(s.id + "__glass", lambda k: k in CLEAR) if s.f else None)
        if b and b.name.split(".")[0] == s.id: b = None
        obs = [o for o in (a, b) if o]; out = f"{ROOT}/SourceArt/Models/props"; os.makedirs(out, exist_ok=True); P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in obs]); lo, hi = P.min(0), P.max(0); tris = 0; err = []
        for o in obs: o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        if tris > max_tris: err.append(f"{tris} triangles, limit {max_tris}")
        rep = dict(id=s.id, team="props", tris=tris, size=[round(float(c), 2) for c in hi - lo], min=[round(float(c), 2) for c in lo], max=[round(float(c), 2) for c in hi], materials=sorted(s.names), points=s.points, lights=s.lights, props=s.props, glass=bool(b), wind=bool(s.ch), problems=err, **(meta or {}))
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.gltf(filepath=f"{out}/{s.id}.glb", export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_materials="EXPORT", **(dict(export_vertex_color="NAME", export_vertex_color_name="Col") if s.ch else {})); json.dump(rep, open(f"{out}/{s.id}.json", "w", encoding="utf-8"), indent=1)
        if preview: shoot(s.id, lo, hi, views)
        print(f"PROP {s.id}: {tris} tris, {rep['size']} m, {len(s.names)} mat, {time.time() - s.t0:.1f} s", "PROBLEMS " + "; ".join(err) if err else "ok", flush=True); return rep


def person(x, y, yaw=0):
    """1.8 m figure for scale."""
    bm = bmesh.new()
    def ell(c, r, rot=(0, 0, 0)): bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1, matrix=Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*r, 1)))
    ell((0, 0, 1.68), (.095, .08, .12)); ell((0, 0, 1.54), (.05, .05, .08)); ell((0, 0, 1.30), (.12, .20, .22)); ell((0, 0, 1.05), (.11, .165, .20)); ell((0, 0, .95), (.12, .175, .12))
    for s in (-1, 1): ell((0, s * .095, .70), (.075, .08, .27)); ell((0, s * .10, .30), (.05, .055, .27)); ell((.04, s * .10, .035), (.13, .045, .035)); ell((0, s * .24, 1.28), (.045, .045, .17), (s * .12, 0, 0)); ell((.02, s * .28, 1.02), (.037, .037, .17), (s * .1, 0, 0))
    me = bpy.data.meshes.new("person"); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); m = bpy.data.materials.new("person"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.10, .13, .22, 1); me.materials.append(m)
    o = bpy.data.objects.new("person", me); o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.scene.collection.objects.link(o); return o


def stage(sun=(38, 62), ground=(.33, .315, .295)):
    S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    cr.color_ramp.elements[0].color = (.95, .74, .55, 1); cr.color_ramp.elements[1].color = (.16, .32, .68, 1); cr.color_ramp.elements[1].position = .75; e = cr.color_ramp.elements.new(.22); e.color = (.55, .62, .76, 1); bg.inputs[1].default_value = .8; S.view_settings.look = "AgX - Medium High Contrast"
    su = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); su.data.energy = 5.5; su.data.color = (1, .87, .70); su.data.angle = .01; su.rotation_euler = Euler((math.radians(90 - sun[0]), 0, math.radians(sun[1]))); S.collection.objects.link(su)
    g = bpy.data.meshes.new("g"); g.from_pydata([(-400, -400, -.002), (400, -400, -.002), (400, 400, -.002), (-400, 400, -.002)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("ground", g); gm = bpy.data.materials.new("g"); gm.use_nodes = True; p = gm.node_tree.nodes["Principled BSDF"]; p.inputs[0].default_value = (*ground, 1); p.inputs["Roughness"].default_value = .9; g.materials.append(gm); S.collection.objects.link(go)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 2000; cam.data.clip_start = .02; S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 24
    try: S.eevee.use_raytracing = True
    except Exception: pass
    return S, cam


def aim(cam, p, t, lens): cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()


def shoot(id, lo, hi, views=None, size=(900, 900), who=True, prefix="props"):
    """views: list of (name, camera, target, lens); default: a full view with a person beside it and a near view from eye height."""
    S, cam = stage(); g0 = min(0.0, float(lo[2])) if float(lo[2]) < -.05 and not id.startswith(("pool", "palm", "tree", "rope", "power", "roof", "rock")) else 0.0; bpy.data.objects["ground"].location.z = g0; S.render.resolution_x, S.render.resolution_y = size; c = (lo + hi) / 2; R = float(max(hi[2] - lo[2], np.hypot(*(hi - lo)[:2]) * .8, .25)); near = R < 1.2
    if who and R > .5: person(float(c[0]) + .2, float(lo[1]) - .55, 20).location.z = g0
    d = R * 1.62 + .1; a = math.radians(-32); tall = float(hi[2]) > 4.4 and id.startswith(("palm", "tree")); T = (float(c[0]), float(c[1]) - (.25 if R > .5 else 0), float(c[2])); V = views or [("full", (T[0] + d * math.cos(a), T[1] + d * math.sin(a), max(T[2] + R * .22, 1.6 if R > 2 else 0)), T, 50)]
    if tall and not views: t0 = (float(c[0]), float(c[1]), float(hi[2]) * .80); V += [("crown", (float(c[0]) + float(hi[2]) * .62, float(c[1]) + float(hi[2]) * .35, 1.65), t0, 42), ("base", (2.3, .9, 1.65), (0, 0, .75), 32)]
    elif not views: h = min(1.65, max(float(hi[2]) * .9, .4)); r = max(float(hi[0]) + (1.9 if R > 2 else R * 1.0), R * .5 if near else 1.9); V.append(("near", (r, float(hi[1]) * .25 + R * .12, h + (R * .3 if near else 0)), (0, 0, min(float(hi[2]) * .55, 1.5)), 32 if not near else 45))
    os.makedirs(ROOT + "/SourceArt/Models/_preview/" + prefix, exist_ok=True)
    for n, p, t, lens in V: aim(cam, p, t, lens); S.render.filepath = f"{ROOT}/SourceArt/Models/_preview/{prefix}/{id}_{n}.png"; bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]; flags = [a for a in args if a.startswith("+")]; pats = [a for a in args if not a.startswith("+")] or ["all"]; ids = [i for i in REG if "all" in pats or any(fnmatch.fnmatch(i, p) for p in pats)]; bad = []
    for i in ids:
        r = REG[i]
        try: k = PKit(i); r["f"](k); k.finish(preview="+fast" not in flags, views=r["views"], meta=dict(collision=r["col"], what=r["what"], breakable=r["brk"], instances=r["n"], **r["kw"]))
        except Exception: traceback.print_exc(); bad.append(i)
    print("DONE", len(ids) - len(bad), "of", len(ids), "BAD " + " ".join(bad) if bad else "", flush=True); sys.exit(4 if bad else 0)
