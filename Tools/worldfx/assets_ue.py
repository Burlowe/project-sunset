"""Editor Python: parameter collection, textures and helper meshes of the world effects.  Tools/ue.sh py Tools/worldfx/assets_ue.py [mpc tex mesh]"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
from ue_lib import *
want = set(sys.argv[1:]); do = lambda n: not want or n in want

# ---- MPC_World. Names are a contract: only add, never rename. Defaults are a clear late afternoon, so materials look right in the editor.
SCALARS = dict(Hour=17.5, Night=0, Wetness=0, Rain=0, WindStrength=.35, LampsOn=0,
               SeaState=1, CloudCover=.38, CloudDensity=1, CloudType=.5, CloudAlto=.35, CloudCirrus=.5, StarLight=0, StarTurn=0, Lightning=0, MoonGlow=0, Haze=0, SkyLuminance=2000, Birds=1, WindTravel=0)
VECTORS = dict(WindDir=(.3, .95, 0, 0), SunDir=(-.25, -.9, .3, 0), SunColor=(1, .82, .6, 1), MoonDir=(-.5, .5, .7, 0), CloudOffset=(0, 0, 0, 0), HorizonGlow=(0, 0, 0, 0), RainMap=(0, 0, 0, 0), RainFall=(0, 0, -9, 0), RainDrift=(0, 0, 0, 0), CloudGlow=(0, 0, 0, 0))
if do("mpc"):
    c, new = asset("MPC_World", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    for prop, cls, vals, conv in (("scalar_parameters", unreal.CollectionScalarParameter, SCALARS, float), ("vector_parameters", unreal.CollectionVectorParameter, VECTORS, lambda v: unreal.LinearColor(*v))):
        a = list(c.get_editor_property(prop)); have = {str(p.get_editor_property("parameter_name")) for p in a}
        for k, v in vals.items():
            if k not in have: p = cls(); p.set_editor_property("parameter_name", k); p.set_editor_property("default_value", conv(v)); a.append(p)
        c.set_editor_property(prop, a)
    EAL.save_loaded_asset(c, False); unreal.log("WORLDFX MPC_World ok")

if do("tex"):
    T = unreal.TextureCompressionSettings; vol = {"T_OceanFFT": 256, "T_CloudNoise": 128}
    for f in sorted(os.listdir(ART)):
        if not f.endswith(".png"): continue
        n = f[:-4]; t = unreal.AssetImportTask(); t.filename = f"{ART}/{f}"; t.destination_path = D + "/Textures"; t.automated = t.save = t.replace_existing = True; AT.import_asset_tasks([t]); a = unreal.load_asset(f"{D}/Textures/{n}")
        a.set_editor_property("srgb", False); a.set_editor_property("compression_settings", T.TC_GRAYSCALE if n == "T_MoonFace" else T.TC_BC7); a.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if n in vol else unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        EAL.save_loaded_asset(a, False)
        if n in vol:
            fac = unreal.VolumeTextureFactory(); v, new = asset("V" + n, unreal.VolumeTexture, fac, "/Textures")
            for k, x in dict(source2d_texture=a, source2d_tile_size_x=vol[n], source2d_tile_size_y=vol[n], srgb=False, compression_settings=T.TC_BC7, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE).items():
                try: v.set_editor_property(k, x)
                except Exception as e: unreal.log_error(f"{n} {k}: {e}; {[q for q in dir(v) if 'ource' in q]}")
            EAL.save_loaded_asset(v, False); unreal.log(f"WORLDFX volume {n} {v.blueprint_get_size_x() if hasattr(v, 'blueprint_get_size_x') else ''}")
        unreal.log(f"WORLDFX {n} ok")

if do("mesh"):
    R = random.Random(7); V3, V2 = unreal.Vector, unreal.Vector2D

    def mesh(name, v, tri, uv0=None, uv1=None, uv2=None, nrm=None, nanite=False, mat=None, solid=False):
        b = unreal.GeometryScriptSimpleMeshBuffers(); b.vertices = [V3(*p) for p in v]; b.triangles = [unreal.IntVector(*t) for t in tri]; b.normals = [V3(*n) for n in nrm] if nrm else [V3(0, 0, 1)] * len(v)
        b.uv0 = [V2(*q) for q in (uv0 or [(p[0] / 100, p[1] / 100) for p in v])]
        if uv1: b.uv1 = [V2(*q) for q in uv1]
        if uv2: b.uv2 = [V2(*q) for q in uv2]
        m = unreal.DynamicMesh(); unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(m, b); p = f"{D}/Meshes/{name}"
        o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False; o.enable_nanite = nanite; o.enable_collision = False
        if EAL.does_asset_exist(p):
            s = unreal.load_asset(p); q = unreal.GeometryScriptCopyMeshToAssetOptions(); q.enable_recompute_normals = q.enable_recompute_tangents = False; unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(m, s, q, unreal.GeometryScriptMeshWriteLOD())
        else: r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(m, p, o); s = r[0] if isinstance(r, tuple) else r
        if mat and EAL.does_asset_exist(f"{D}/{mat}"): s.set_material(0, unreal.load_asset(f"{D}/{mat}"))
        if solid: s.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(s, False); bb = s.get_bounding_box(); unreal.log(f"WORLDFX {name}: {len(v)} points, {len(tri)} triangles, box {bb.min} {bb.max}")

    # ocean: square rings around the camera, each with cells twice as large, joined without cracks. 1 m cells inside, 24.6 km to the edge
    H, LEV = 48, 10; ids, v, tri = {}, [], []
    def vid(x, y):
        if (x, y) not in ids: ids[x, y] = len(v); v.append((x * 100, y * 100, 0))
        return ids[x, y]
    for L in range(LEV):
        c = 1 << L; h = H // 2
        for i in range(-H, H):
            for j in range(-H, H):
                if L and -h <= i < h and -h <= j < h: continue
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; q = [(x * c, y * c) for x, y in q]
                if L:      # the side that touches the finer ring gets its middle point; the fan starts at a corner away from it
                    m = c // 2
                    if i == -h - 1 and -h <= j < h: q = [q[0], q[1], q[2], (q[2][0], q[2][1] - m), q[3]]
                    elif i == h and -h <= j < h: q = [q[2], q[3], q[0], (q[0][0], q[0][1] + m), q[1]]
                    elif j == -h - 1 and -h <= i < h: q = [q[3], q[0], q[1], (q[1][0] + m, q[1][1]), q[2]]
                    elif j == h and -h <= i < h: q = [q[1], q[2], q[3], (q[3][0] - m, q[3][1]), q[0]]
                n = [vid(*p) for p in q]; tri += [(n[0], n[k], n[k + 1]) for k in range(1, len(n) - 1)]
    mesh("SM_OceanClip", v, tri, uv0=[(0, 0)] * len(v))

    # beach and sea floor. shore.py is the one description of the beach shape
    import shore
    span = lambda *a: [x for lo, hi, st in a for x in [lo + k * st for k in range(int(round((hi - lo) / st)))]] + [a[-1][1]]
    X = span((-700, -400, 20), (-400, -330, 3.5), (-330, 330, 5), (330, 400, 3.5), (400, 700, 20)); Y = span((-900, -340, 20), (-340, -215, 2), (-215, -200, 5), (-200, 270, 10), (270, 290, 2), (290, 700, 20.5))
    keep = lambda x, y: shore.distance(x, y) > (-90 if y < -196 and abs(x) < 330 else -28 if y < 262 else .3); ids, v, tri, nr = {}, [], [], []
    def sid(x, y):
        if (x, y) not in ids:
            ids[x, y] = len(v); v.append((x * 100, y * 100, shore.ground(x, y) * 100)); e = .8; n = V3(shore.ground(x - e, y) - shore.ground(x + e, y), shore.ground(x, y - e) - shore.ground(x, y + e), 2 * e).normal(); nr.append((n.x, n.y, n.z))
        return ids[x, y]
    for a in range(len(X) - 1):
        for b in range(len(Y) - 1):
            q = [(X[a], Y[b]), (X[a], Y[b + 1]), (X[a + 1], Y[b + 1]), (X[a + 1], Y[b])]
            if all(keep(*p) for p in q): n = [sid(*p) for p in q]; tri += [(n[0], n[1], n[2]), (n[0], n[2], n[3])]
    mesh("SM_Shore", v, tri, uv0=[(p[1] / 400, p[0] / 400) for p in v], nrm=nr, mat="M_Shore", solid=True)

    # own basic shapes: engine shapes that only C++ names would be missing in the packaged game
    N, M = 96, 48; v = [(1e4 * math.sin(math.pi * b / M) * math.cos(2 * math.pi * a / N), 1e4 * math.sin(math.pi * b / M) * math.sin(2 * math.pi * a / N), 1e4 * math.cos(math.pi * b / M)) for b in range(M + 1) for a in range(N)]; tri = []
    for b in range(M):
        for a in range(N):
            q = [b * N + a, b * N + (a + 1) % N, (b + 1) * N + (a + 1) % N, (b + 1) * N + a]
            if b < M - 1: tri.append((q[0], q[1] if b else q[2], q[2]) if b else (q[0], q[2], q[3])); b and tri.append((q[0], q[2], q[3]))
            else: tri.append((q[0], q[1], q[2]))
    mesh("SM_Dome", v, tri, uv0=[(0, 0)] * len(v), nrm=[(-p[0] / 1e4, -p[1] / 1e4, -p[2] / 1e4) for p in v])
    mesh("SM_Card", [(-50, -50, 0), (50, -50, 0), (50, 50, 0), (-50, 50, 0)], [(0, 3, 2), (0, 2, 1)], uv0=[(0, 0), (1, 0), (1, 1), (0, 1)])
    v = [(50 * math.cos(math.pi * a / 6), 50 * math.sin(math.pi * a / 6), z) for z in (-50, 50) for a in range(12)]; mesh("SM_Post", v, [t for a in range(12) for t in ((a, 12 + a, 12 + (a + 1) % 12), (a, 12 + (a + 1) % 12, (a + 1) % 12))], nrm=[(p[0] / 50, p[1] / 50, 0) for p in v])

    # a stand-in palm for the wind test. uv1: x bend of the trunk, y flutter
    v, tri, a, b = [], [], [], []; TH = 900
    def strip(pts):
        for i, (p, w, sd, st, fl) in enumerate(pts):
            v.extend([(p[0] - sd[0] * w, p[1] - sd[1] * w, p[2] - 6 * fl), (p[0] + sd[0] * w, p[1] + sd[1] * w, p[2] - 6 * fl)]); a.extend([(0, i), (1, i)]); b.extend([(st, fl)] * 2)
            if i: k = len(v) - 4; tri.extend([(k, k + 1, k + 3), (k, k + 3, k + 2)])
    for ax in ((1, 0), (0, 1), (.7, .7)): strip([((40 * (i / 10) ** 2, 0, TH * i / 10), 17 - .7 * i, ax, i / 10, 0) for i in range(11)])
    for q in range(22): t = q * 2.4; L = R.uniform(230, 320); up = R.uniform(.05, .9); c, s = math.cos(t), math.sin(t); strip([((40 + c * L * f * (1 - .12 * f), s * L * f * (1 - .12 * f), TH + L * (up * f - 1.15 * f * f)), 30 * math.sin(math.pi * min(1, f * .92 + .06)) + 1, (-s, c), 1, .02 + f) for f in [i / 7 for i in range(8)]])
    mesh("SM_TestPalm", v, tri, a, b)

    # particles without a particle system: quads (or small shapes) that the vertex shader moves. uv0 corner, uv1 and uv2 random numbers
    def swarm(name, n, box, size):
        v, tri, a, b, c = [], [], [], [], []
        for i in range(n):
            r = [R.random() for _ in range(4)]; o = [(r[k] - .5) * box[k] for k in range(3)]; s = len(v)
            for x, y in ((-.5, 0), (-.5, 1), (.5, 1), (.5, 0)): v.append((o[0] + x * size, o[1], o[2] + y * size)); a.append((x + .5, y)); b.append((r[0], r[1])); c.append((r[2], r[3]))
            tri += [(s, s + 1, s + 2), (s, s + 2, s + 3)]
        mesh(name, v, tri, a, b, c)
    swarm("SM_RainDrops", 9000, (2400, 2400, 1600), 8); swarm("SM_RainSplash", 2600, (1800, 1800, 40), 6); swarm("SM_Litter", 70, (4000, 4000, 300), 10); swarm("SM_Insects", 26, (90, 90, 70), 3)

    # seagulls: 18 birds in one mesh. uv1 = place inside the bird (metres), uv2 = height inside the bird, bird number
    v, tri, a, b, c = [], [], [], [], []
    P = [(.24, 0, .0), (.05, .05, .035), (-.20, .035, .01), (-.30, .055, .0), (-.30, -.055, .0), (-.20, -.035, .01), (.05, -.05, .035), (.02, 0, -.05),                                    # body
         (.10, .05, .02), (-.05, .05, .02), (.13, .34, .03), (-.04, .32, .03), (-.02, .72, .02), (-.10, .62, .02), (.10, -.05, .02), (-.05, -.05, .02), (.13, -.34, .03), (-.04, -.32, .03), (-.02, -.72, .02), (-.10, -.62, .02)]
    F = [(0, 1, 6), (1, 2, 5), (1, 5, 6), (2, 3, 4), (2, 4, 5), (0, 7, 1), (0, 6, 7), (1, 7, 2), (6, 5, 7), (2, 7, 5), (8, 10, 11), (8, 11, 9), (10, 12, 13), (10, 13, 11), (14, 17, 16), (14, 15, 17), (16, 19, 18), (16, 17, 19)]
    for i in range(18):
        s = len(v); o = (R.uniform(-60, 60) * 100, R.uniform(-60, 60) * 100, R.uniform(0, 20) * 100)
        for f in F:
            for p in (P[k] for k in f): v.append(tuple(o[k] + p[k] * 100 for k in range(3))); a.append((abs(p[1]) / .72, .5 - p[0])); b.append((p[0], p[1])); c.append((p[2], i / 18 + .01))
            tri.append((len(v) - 3, len(v) - 2, len(v) - 1))
    mesh("SM_Gulls", v, tri, a, b, c)

    # lightning bolts, 1500 m high, built from thin crossed ribbons; origin at the foot
    for num in range(3):
        v, tri, a = [], [], []
        def branch(p, d, n, w):
            for i in range(n):
                j = R.choice((500, 900, 1900)); q = (p[0] + d[0] * 2100 + R.gauss(0, j), p[1] + d[1] * 2100 + R.gauss(0, j), p[2] - R.uniform(900, 2600)); q = (q[0], q[1], max(0, q[2])); w1 = w * .985
                for ax in ((1, 0), (0, 1)):
                    s = len(v); v.extend([(p[0] - ax[0] * w, p[1] - ax[1] * w, p[2]), (p[0] + ax[0] * w, p[1] + ax[1] * w, p[2]), (q[0] + ax[0] * w1, q[1] + ax[1] * w1, q[2]), (q[0] - ax[0] * w1, q[1] - ax[1] * w1, q[2])]); a.extend([(0, w / 190)] * 4); tri.extend([(s, s + 1, s + 2), (s, s + 2, s + 3)])
                if w > 70 and R.random() < .13: branch(q, (R.uniform(-1, 1), R.uniform(-1, 1)), R.randint(6, 26), w * .42)
                p, w = q, w1
                if p[2] <= 0: break
        branch((R.uniform(-9000, 9000), R.uniform(-9000, 9000), 150000), (0, 0), 160, 190); mesh(f"SM_Bolt_{num}", v, tri, a)
