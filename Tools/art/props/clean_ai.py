"""Takes over the AI made objects (Pixal3D, SourceArt/Models/_raw/<id>.glb): level, straight, real size, front to +X, pivot on the ground in the middle, loose bits removed, normals and
triangle count checked, textures at most 2K (1K for small things). Writes SourceArt/Models/props/<id>.glb (textures inside), <id>.json, plus pictures.
  bash Tools/art/props/run.sh clean_ai [id ...] [+look]     without ids: every raw file that is newer than its result. +look: only eight views of the levelled raw model, to choose the yaw.
Then: $PY Tools/art/props/clean_sheet.py (before / after sheets for the video)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkit import *
from mathutils.kdtree import KDTree
RAW, OUT, PV = ROOT + "/SourceArt/Models/_raw", ROOT + "/SourceArt/Models/props", ROOT + "/SourceArt/Models/_preview/ai"
if os.environ.get("AI_TEST"): RAW, OUT, PV = (os.environ["AI_TEST"] + x for x in ("/raw", "/out", "/out/pv"))                     # dry run with a made-up file
TEX = ROOT + "/SourceArt/Models/_tmp/aitex"

# id: (axis that is measured: h height, w greatest horizontal size; metres; extra yaw in degrees after levelling and straightening; collision; breaks; instances; texture size; what)
T = dict(
 vending_soda=("h", 1.85, 0, "box", 0, 24, 2048, "soft drink machine"), vending_snack=("h", 1.83, 0, "box", 0, 14, 2048, "snack machine"), trash_bin=("h", 1.05, 0, "box", 1, 110, 1024, "street bin"), trash_beach=("h", .95, 0, "hull", 1, 60, 1024, "beach bin, steel drum"),
 dumpster=("w", 1.95, 0, "box", 0, 40, 2048, "dumpster"), bench_deco=("w", 1.90, 0, "box", 0, 60, 2048, "Deco concrete bench"), hydrant=("h", .82, 0, "hull", 1, 60, 1024, "fire hydrant"), parking_meter=("h", 1.60, 0, "box", 1, 50, 1024, "parking pay station"),
 newspaper_box=("h", 1.15, 0, "box", 1, 40, 1024, "newspaper box"), mailbox=("h", 1.30, 0, "box", 1, 20, 1024, "street post box"), cooler=("w", .60, 0, "box", 1, 50, 1024, "beach cool box"), cafe_table=("w", 1.75, 0, "mesh", 1, 80, 2048, "bistro table with two chairs"),
 patio_heater=("h", 2.55, 0, "hull", 1, 40, 2048, "cafe parasol on a round foot"), planter_big=("h", 1.55, 0, "hull", 0, 70, 2048, "square planter with monstera and bromeliads"), planter_agave=("h", 1.05, 0, "hull", 1, 60, 2048, "terracotta pot with agave"), gas_pump=("h", 2.05, 0, "box", 1, 8, 2048, "fuel pump"),
 atm=("h", 1.90, 0, "box", 0, 10, 2048, "cash machine"), hotdog_cart=("h", 2.30, 0, "box", 1, 5, 2048, "hot dog cart"), icecream_cart=("h", 2.05, 0, "box", 1, 5, 2048, "ice cream cart"), fountain=("h", 2.60, 0, "mesh", 0, 3, 2048, "stone fountain"), statue_marlin=("h", 3.40, 0, "hull", 0, 2, 2048, "bronze marlin statue"),
 flamingo=("h", 2.40, 0, "hull", 0, 6, 2048, "large pink flamingo sculpture"), tool_chest=("h", 1.45, 0, "box", 0, 6, 2048, "tool chest"), engine_stand=("h", 1.25, 0, "box", 0, 4, 2048, "engine on a stand"), tyre_stack=("h", .84, 0, "hull", 1, 24, 1024, "four tyres"), oil_drum=("h", .89, 0, "hull", 1, 40, 1024, "oil drum"),
 jukebox=("h", 1.52, 0, "box", 0, 4, 2048, "jukebox"), arcade=("h", 1.78, 0, "box", 0, 12, 2048, "arcade machine"), dj_booth=("w", 2.0, 0, "box", 0, 2, 2048, "DJ table"), sofa_club=("w", 2.7, 0, "mesh", 0, 12, 2048, "club sofa"), cash_register=("h", 1.35, 0, "box", 0, 10, 2048, "shop counter with cash register"),
 shopping_cart=("h", 1.02, 0, "box", 1, 24, 1024, "shopping trolley"), fridge_shop=("h", 2.0, 0, "box", 0, 14, 2048, "drinks fridge"), shelf_shop=("h", 1.75, 0, "box", 0, 24, 2048, "supermarket shelf"), clothes_rack=("h", 1.55, 0, "box", 1, 14, 2048, "clothes rack"), mannequin=("h", 1.88, 0, "hull", 1, 12, 2048, "shop mannequin"),
 sunlounger=("w", 2.0, 0, "box", 0, 80, 2048, "wooden sun lounger"), beach_umbrella=("h", 2.30, 0, "hull", 1, 80, 2048, "beach umbrella in a mound of sand"), surfboards=("h", 2.45, 0, "box", 1, 12, 2048, "rack with four surfboards"), kayak=("w", 3.3, 0, "box", 0, 12, 2048, "sea kayak"), crab_traps=("h", 1.35, 0, "box", 1, 20, 2048, "crab traps with a buoy"),
 boat_engine=("h", 1.45, 0, "hull", 0, 12, 2048, "outboard engine on a stand"), ac_unit=("w", .95, 0, "box", 1, 160, 1024, "air conditioner"), roof_vent=("w", 1.9, 0, "box", 0, 50, 2048, "roof vents and ducts"), bus_shelter=("w", 3.6, 0, "mesh", 0, 10, 2048, "bus shelter"), barrier=("w", 1.5, 0, "box", 1, 60, 1024, "plastic road barrier"),
 cone=("h", .72, 0, "hull", 1, 90, 1024, "traffic cone"), bbq=("h", 1.05, 0, "hull", 1, 30, 1024, "kettle barbecue"), garden_set=("h", .95, 0, "hull", 1, 16, 1024, "garden flamingo and bird bath"), suitcase=("w", .66, 0, "box", 1, 6, 1024, "old suitcase"), parcel=("h", .55, 0, "box", 1, 24, 1024, "parcels"))
FRONT = 90                                    # Pixal3D: the side that looks into the picture is -Y in Blender; +90 turns it to +X. T and ai_fix.json: extra yaw on top
# simple collision as boxes, each the bounding box of the points inside a region {axis: (from, to)} in metres after cleaning (Blender axes); put on the Unreal mesh by ai_ue.py. Without an entry: box or hull of everything
BOXES = dict(planter_big=[dict(z=(0, .42))], planter_agave=[dict(z=(0, .40))], beach_umbrella=[dict(z=(.5, 1.5))], patio_heater=[dict(z=(0, .25)), dict(z=(.6, 1.5))], cafe_table=[dict(y=(-9, -.42)), dict(y=(-.36, .36)), dict(y=(.42, 9))],
 bench_deco=[dict(z=(0, .46)), dict(x=(-9, -.08), z=(.40, 9))], sunlounger=[dict(z=(0, .42)), dict(x=(-9, -.35))], hotdog_cart=[dict(z=(0, 1.15))], icecream_cart=[dict(z=(0, 1.15))], statue_marlin=[dict(z=(0, .8)), dict(x=(-.35, .35), y=(-.5, .5), z=(.8, 9))], flamingo=[dict(z=(0, .25)), dict(z=(.3, .9)), dict(z=(1.0, 9))],
 parking_meter=[dict(z=(.05, 1.25))], clothes_rack=[dict(z=(0, 9))], garden_set=[dict(z=(0, .6))], surfboards=[dict(z=(0, 9))])
ROUND = {"trash_bin", "trash_beach", "hydrant", "patio_heater", "planter_agave", "fountain", "oil_drum", "tyre_stack", "beach_umbrella", "cone", "bbq"}         # no straight sides to turn square
FIX = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/ai_fix.json", encoding="utf-8")) if os.path.exists(os.path.dirname(os.path.abspath(__file__)) + "/ai_fix.json") else {}   # id: {yaw, tilt: [x, y], level: false, h: metres, reject: "why", keep: true (no bits removed), rough: lowest roughness (.36), ax: "h" or "w" (what "size" means), ao: darkest occlusion (.4), lift: brightness of the colours as a share of the picture, sink: metres, upright: false, drop: [regions in parts of the box], fit: [x, y] metres (stretched a little to a wanted footprint), tris, boxes: like BOXES}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path); M = [o for o in bpy.context.scene.objects if o.type == "MESH"]; bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active = M[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    if len(M) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return o


def co(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
def put(o, A): o.data.vertices.foreach_set("co", A.astype(np.float32).ravel()); o.data.update()
def turn(o, M): o.data.transform(Matrix(M).to_4x4() if not isinstance(M, Matrix) else M.to_4x4()); o.data.update()


def bits(o, keep=False):
    """Removes islands that float beside the object. Returns how many."""
    bm = bmesh.new(); bm.from_mesh(o.data); P = np.array([v.co[:] for v in bm.verts]); size = float(np.linalg.norm(P.max(0) - P.min(0))); kd = {}; root = np.full(len(P), -1)
    key = np.round(P / (size * 2e-5)).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); parent = np.arange(inv.max() + 1)                                                # welded view, because UV seams split the vertices
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for e in bm.edges:
        a, b = find(inv[e.verts[0].index]), find(inv[e.verts[1].index])
        if a != b: parent[a] = b
    root = np.array([find(i) for i in inv]); area = {}
    for f in bm.faces: r = root[f.verts[0].index]; area[r] = area.get(r, 0) + f.calc_area()
    tot = sum(area.values()); order = sorted(area, key=lambda r: -area[r]); good = [order[0]]; bad = []; rest = order[1:]
    if not keep:
        ch = True
        while ch and rest:
            ch = False; t = KDTree(sum(int((root == r).sum()) for r in good)); [t.insert(P[i], int(i)) for r in good for i in np.nonzero(root == r)[0]]; t.balance()
            for r in list(rest):
                I = np.nonzero(root == r)[0]; d = min(t.find(P[i])[2] for i in I[::max(1, len(I) // 60)])
                if d < size * .012 and area[r] > tot * 2e-5: good.append(r); rest.remove(r); ch = True
        bad = rest; B = set(bad); bmesh.ops.delete(bm, geom=[v for v in bm.verts if root[v.index] in B], context="VERTS")
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=size * 1e-6); bm.to_mesh(o.data); bm.free(); return len(bad), sum(area[r] for r in bad) / tot, len(good)


def level(o):
    """Turns the object so that the widest flat support below it lies on the ground. Returns the angle."""
    bm = bmesh.new(); P = co(o); [bm.verts.new(p) for p in P[:: max(1, len(P) // 6000)]]; r = bmesh.ops.convex_hull(bm, input=bm.verts); F = [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace)]; [f.normal_update() for f in F]; best = (0, None)
    for f in F:
        if f.normal.z < -.75: a = sum(g.calc_area() for g in F if g.normal.dot(f.normal) > .9985); best = max(best, (a * (-f.normal.z)**2, tuple(f.normal)))
    bm.free()
    if best[1] is None: return 0.0
    q = Vector(best[1]).rotation_difference(Vector((0, 0, -1))); turn(o, q.to_matrix()); return math.degrees(q.angle)


def square(o):
    """Turns the object around the vertical so that its sides are parallel to the axes."""
    P = co(o)[:, :2]; P = P[:: max(1, len(P) // 8000)]; best = (1e9, 0)
    for a in np.arange(-45, 45, .5): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); X, Y = P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c; q = lambda v: np.percentile(v, 99.4) - np.percentile(v, .6); best = min(best, (q(X) * q(Y), a))
    turn(o, Matrix.Rotation(math.radians(best[1]), 3, "Z")); return best[1]


def upright(o, box):
    """Fine turn (up to 14 degrees each way) so that as much surface as possible stands exactly vertical or lies flat; box: also parallel to the axes. The generator works in the view of the picture, so its models lean a little. Returns the angle."""
    n = len(o.data.polygons); N, A = np.empty(n * 3, np.float32), np.empty(n, np.float32); o.data.polygons.foreach_get("normal", N); o.data.polygons.foreach_get("area", A); N = N.reshape(-1, 3).astype(float); A = A / A.sum(); best = np.zeros(3)
    R = lambda v: np.array(Euler([math.radians(a) for a in v]).to_matrix())
    def score(v, sg):
        M = np.abs(N @ R(v).T); f = lambda c: np.exp(-(np.degrees(np.arccos(np.clip(c, 0, 1))) / sg)**2)
        return float((A * (f(M.max(1)) if box else f(M[:, 2]) + f(np.sqrt(np.clip(1 - M[:, 2]**2, 0, 1))))).sum()) - .0004 * float(np.abs(v[:2]).sum())
    for sg, step, reach in ((7, 3.5, 14), (4, 1.5, 5), (2.2, .6, 2.4), (1.4, .25, .75)):
        for _ in range(2):
            for k in ((0, 1, 2) if box else (0, 1)): c = [best + np.eye(3)[k] * d for d in np.arange(-reach, reach + 1e-6, step)]; c = [v for v in c if abs(v[:2]).max() <= 14 and abs(v[2]) <= 12]; best = max(c, key=lambda v: score(v, sg))
    turn(o, Matrix(R(best).tolist())); return round(float(np.linalg.norm(best)), 1)


def drop(o, regions):
    """Cuts away a fused lump the generator invented. Regions in parts of the bounding box, 0 to 1 per axis ({"x": [0, .24], "z": [0, .35]}); the hole is closed."""
    P = co(o); lo, e = P.min(0), P.max(0) - P.min(0); Q = (P - lo) / e; bad = np.zeros(len(P), bool)
    for r in regions: bad |= np.all([(Q[:, "xyz".index(k)] >= a) & (Q[:, "xyz".index(k)] <= b) for k, (a, b) in r.items()], axis=0)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seam = {x for x in bm.edges if x.is_boundary}; F = [f for f in bm.faces if any(bad[v.index] for v in f.verts)]; bmesh.ops.delete(bm, geom=F, context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    rim = [x for x in bm.edges if x.is_boundary and x not in seam]                       # only the new cut: the edges of the texture charts are open too and must stay
    if rim: bmesh.ops.holes_fill(bm, edges=rim, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); print("DROP", len(F), "faces"); bm.to_mesh(o.data); bm.free()


def lift(im, id):
    """The generator takes the light out of the colours and leaves them too dark: a curve brings the median brightness near that of the picture (87 percent; "lift" in ai_fix.json: other share, 0: off)."""
    k = FIX.get(id, {}).get("lift", .87); f = f"{ROOT}/SourceArt/ComfyUI/models/{id}.png"
    if not k or not os.path.exists(f): return
    p = bpy.data.images.load(f); a = np.empty(len(p.pixels), np.float32); p.pixels.foreach_get(a); a = a.reshape(p.size[1], p.size[0], 4)[..., :3]; bg = np.median(a[-80:].reshape(-1, 3), 0); a = a[np.abs(a - bg).max(2) > .11]; bpy.data.images.remove(p)
    px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); q = px.reshape(-1, 4); used = q[:, :3].sum(1) > .05; w = np.array([.3, .55, .15]); t, y = float(np.median(a @ w)) * k, float(np.median(q[used, :3] @ w)); g = float(np.clip(math.log(max(t, .02)) / math.log(max(y, .02)), .5, 1.0))
    q[:, :3] = np.clip(q[:, :3], 0, 1)**g; im.pixels.foreach_set(px); im.update(); print(f"LIFT {id}: {y:.2f} -> {t:.2f}, curve {g:.2f}")


def images(o, size, id):
    """Finds colour, metal/roughness/occlusion and normal pictures, reduces them, stores copies as PNG."""
    out = {}; os.makedirs(TEX, exist_ok=True)
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        for l in m.node_tree.links:
            n = l.from_node
            if n.type != "TEX_IMAGE" or not n.image: continue
            to = l.to_socket.name; kind = "color" if to == "Base Color" else ("normal" if l.to_node.type == "NORMAL_MAP" else ("orm" if l.to_node.type in ("SEPARATE_COLOR", "SEPRGB") or to in ("Roughness", "Metallic") else ("occlusion" if "Occlusion" in to else None)))
            if kind and kind not in out: out[kind] = n.image
    info = {}
    if "orm" in out:                                                                   # the generator makes everything look wet and its hollows black: lift the roughness and the occlusion
        im = out["orm"]; r0, a0 = FIX.get(id, {}).get("rough", .36), FIX.get(id, {}).get("ao", .4); px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); q = px.reshape(-1, 4); q[:, 0] = a0 + (1 - a0) * q[:, 0]; q[:, 1] = np.clip(r0 + (1 - r0) * q[:, 1], 0, 1); q[:, 2] = np.clip((q[:, 2] - .35) / .4, 0, 1); im.pixels.foreach_set(px); im.update()       # half metal is painted metal: not metal
    if "color" in out: lift(out["color"], id)
    for k, im in out.items():
        w0 = im.size[0]
        if max(im.size) > size: im.scale(size, max(1, round(size * im.size[1] / im.size[0])))
        info[k] = [w0, im.size[0]]; e = "PNG" if k == "normal" else "JPEG"; p = f"{TEX}/{id}_{k}.{dict(PNG="png", JPEG="jpg")[e]}"; im.file_format = e; im.filepath_raw = p; im.save(quality=94)        # JPEG for colour and roughness keeps the GLB small
        try: im.pack()
        except Exception: pass
    return info


def boxes(id, P, own=None):
    """[[cx, cy, cz, sx, sy, sz], ...] in metres, Blender axes."""
    out = []
    for r in own or BOXES.get(id, []):
        q = P[np.all([(P[:, "xyz".index(k)] >= a) & (P[:, "xyz".index(k)] <= b) for k, (a, b) in r.items()], axis=0)]
        if len(q) < 8: print(f"BOX {id}: no points in {r}"); continue
        a, b = np.percentile(q, .5, axis=0), np.percentile(q, 99.5, axis=0); a[2] = 0 if a[2] < .62 else a[2]; out.append([round(float(v), 3) for v in (*((a + b) / 2), *np.maximum(b - a, .06))])
    return out


def clean(id):
    ax, dim, yaw, col, brk, inst, ts, what = T[id]; fx = FIX.get(id, {}); ax = fx.get("ax", ax); path = f"{RAW}/{id}.glb"; o = load(path); o.name = id; t0 = len(o.data.polygons); P = co(o); raw = dict(tris=t0, size=[round(float(x), 3) for x in P.max(0) - P.min(0)], bytes=os.path.getsize(path))
    nb, ab, isl = bits(o, fx.get("keep")); lv = level(o) if fx.get("level", True) else 0
    if fx.get("tilt"): turn(o, Euler([math.radians(a) for a in fx["tilt"]] + [0]).to_matrix())
    sq = square(o) if id not in ROUND and fx.get("square", True) else 0; up = upright(o, id not in ROUND) if fx.get("upright", True) else 0; turn(o, Matrix.Rotation(math.radians(FRONT + fx.get("yaw", yaw)), 3, "Z")); fx.get("drop") and drop(o, fx["drop"]); P = co(o); lo, hi = np.percentile(P, .02, axis=0), np.percentile(P, 99.98, axis=0); e = hi - lo; dim = fx.get("size", dim); s = dim / (e[2] if ax == "h" else max(e[0], e[1])); z0 = np.percentile(P[:, 2], .05)
    f = np.array([fx["fit"][0] / (e[0] * s), fx["fit"][1] / (e[1] * s), 1]) if fx.get("fit") else 1; put(o, (P - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, z0]) * s * f); 
    if fx.get("sink"): Q = co(o); Q[:, 2] = np.maximum(Q[:, 2] - fx["sink"], 0); put(o, Q)          # feet, screws or rubble below the real floor are pressed flat
    bm = bmesh.new(); bm.from_mesh(o.data); before = [f.normal.copy() for f in bm.faces]; vol = bm.calc_volume(signed=True); fl = 0
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); fl = len(before); bm.to_mesh(o.data)
    bm.free(); lim = fx.get("tris", 20000)
    if len(o.data.polygons) > lim: m = o.modifiers.new("d", "DECIMATE"); m.ratio = lim / len(o.data.polygons); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="d")
    im = images(o, ts, id); P = co(o); lo, hi = P.min(0), P.max(0); o.data.calc_loop_triangles(); tris = len(o.data.loop_triangles); [o.data.materials[i].__setattr__("name", f"AI_{id}" + (f"_{i}" if i else "")) for i in range(len(o.data.materials)) if o.data.materials[i]]; o.data.name = id
    solid = boxes(id, P, fx.get("boxes")); err = [fx["reject"]] if fx.get("reject") else []; rep = dict(id=id, team="props", ai="Pixal3D", tris=tris, size=[round(float(c), 2) for c in hi - lo], min=[round(float(c), 2) for c in lo], max=[round(float(c), 2) for c in hi], materials=[m.name for m in o.data.materials if m], points={}, lights=[], props=[], glass=False, wind=False, problems=err, collision="box" if solid else col, solid=solid, what=what, breakable=bool(brk), instances=inst, texture_size=im, raw=raw, cleaned=dict(floating_parts=nb, floating_area=round(ab, 5), islands=isl, level_deg=round(lv, 1), turn_deg=round(sq + FRONT + fx.get("yaw", yaw), 1), scale=round(float(s), 3), flipped=fl), rejected=bool(fx.get("reject")))
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); glb = f"{OUT}/{id}.glb"
    if fx.get("reject"):
        for p in (glb, f"{OUT}/{id}.json"): os.path.exists(p) and os.remove(p)
        json.dump(rep, open(f"{PV}/{id}_rejected.json", "w"), indent=1)
    else: bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_yup=True, export_image_format="AUTO", export_image_quality=94, export_tangents=False); rep["bytes"] = os.path.getsize(glb); json.dump(rep, open(f"{OUT}/{id}.json", "w", encoding="utf-8"), indent=1)
    turntable(o, id, lo, hi, 8); wire(o, id, lo, hi); print(f"AI {id}: raw {raw['tris']} -> {tris} tris, {rep['size']} m, bits {nb} ({ab:.4%}), level {lv:.1f}, turn {sq:.1f}, upright {up}, tex {im}", "REJECTED " + err[0] if err else "ok", flush=True)


def turntable(o, id, lo, hi, n, tag="turn", size=(480, 480)):
    S, cam = stage(); S.render.resolution_x, S.render.resolution_y = size; S.eevee.taa_render_samples = 16; c = (lo + hi) / 2; R = float(max(hi[2] - lo[2], np.hypot(*(hi - lo)[:2]) * .85)); d = R * 1.95; os.makedirs(PV, exist_ok=True); per = person(0, 0) if R > .5 else None
    for i in range(n):
        a = math.radians(360 * i / n); p = (c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2] + R * .28); aim(cam, p, tuple(c), 50); r = np.hypot(*(hi - lo)[:2]) / 2 + .42
        if per: per.location = (c[0] - math.cos(a) * .1 + r * math.sin(a) * (1 if i % 2 else 1), c[1] - math.sin(a) * .1 - r * math.cos(a), 0); per.rotation_euler = (0, 0, a)
        S.render.filepath = f"{PV}/{id}_{tag}{i}.png"; bpy.ops.render.render(write_still=True)


def wire(o, id, lo, hi, tag="wire"):
    """The same object as a clay model with its triangles drawn, for the before / after sheet."""
    S = bpy.context.scene; cam = S.camera; m = bpy.data.materials.new("clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs[0].default_value = (.55, .56, .60, 1); w = nt.nodes.new("ShaderNodeWireframe"); w.use_pixel_size = True; w.inputs[0].default_value = .7; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (.60, .61, .66, 1); mx.inputs[7].default_value = (.02, .05, .12, 1); nt.links.new(w.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs[0]); keep = list(o.data.materials)
    [o.data.materials.__setitem__(i, m) for i in range(len(keep))]; c = (lo + hi) / 2; R = float(max(hi[2] - lo[2], np.hypot(*(hi - lo)[:2]) * .85)); d = R * 1.75; a = math.radians(-38); [setattr(x, "hide_render", True) for x in bpy.data.objects if x.name.startswith("person")]; aim(cam, (c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2] + R * .35), tuple(c), 50); S.render.resolution_x = S.render.resolution_y = 900
    S.render.filepath = f"{PV}/{id}_{tag}.png"; bpy.ops.render.render(write_still=True); [o.data.materials.__setitem__(i, k) for i, k in enumerate(keep)]; S.render.filepath = f"{PV}/{id}_{tag.replace('wire', 'beauty')}.png"; bpy.ops.render.render(write_still=True)


def raw_shots(id):
    """The model as it came from the generator, untouched."""
    p = f"{RAW}/{id}_ham.glb"; p = p if os.path.exists(p) else f"{RAW}/{id}.glb"; o = load(p); P = co(o); lo, hi = P.min(0), P.max(0); stage(); n = len(o.data.polygons)
    if p.endswith("_ham.glb") and o.data.color_attributes:
        for m in o.data.materials: 
            if m and m.use_nodes and not any(x.type == "TEX_IMAGE" for x in m.node_tree.nodes): v = m.node_tree.nodes.new("ShaderNodeVertexColor"); v.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(v.outputs[0], next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    bpy.data.objects["ground"].location.z = float(lo[2]); wire(o, id, lo, hi, "rawwire"); json.dump(dict(tris=n, bytes=os.path.getsize(p), size=[round(float(x), 3) for x in hi - lo]), open(f"{PV}/{id}_raw.json", "w"))


def look(id):
    fx = FIX.get(id, {}); o = load(f"{RAW}/{id}.glb"); b = bits(o); lv = level(o) if fx.get("level", True) else 0; sq = square(o) if id not in ROUND else 0; P = co(o); lo, hi = P.min(0), P.max(0); s = 1.0 / (hi[2] - lo[2]); put(o, (P - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * s); P = co(o); turntable(o, id, P.min(0), P.max(0), 4, "look", (320, 320)); print("LOOK", id, "level", round(lv, 1), "square", sq, "bits", b, "size", np.round(P.max(0) - P.min(0), 2), flush=True)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; ids = [a for a in A if a[0] != "+"]; os.makedirs(PV, exist_ok=True); bad = 0
    if not ids: ids = [i for i in T if os.path.exists(f"{RAW}/{i}.glb") and (not os.path.exists(f"{OUT}/{i}.json") or os.path.getmtime(f"{OUT}/{i}.json") < os.path.getmtime(f"{RAW}/{i}.glb"))]
    for i in ids:
        try:
            if "+look" in A: look(i)
            else: clean(i); "+noraw" in A or raw_shots(i)
        except Exception: traceback.print_exc(); bad += 1
    print("DONE", len(ids), "bad", bad); sys.exit(4 if bad else 0)
