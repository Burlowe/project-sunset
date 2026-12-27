"""Pieces every car shares: underbody, mirrors, handles, wipers, plates, inner shell, export."""
from carkit import *
from coach import *
import interior as I

PLATE = dict(meridian=0, strix=1, ridgeback=2, police=3, taxi=4, pico=5, hauler=6, drover=7)      # cell in the plate picture (2 columns, 4 rows)


def inner_shell(c, belt=1.0, d=.022, low="Car_Interior", high="Car_Liner", x=(-9, 9), low_x=None):
    """The painted body sheet and the same seen from inside. Only faces between x[0] and x[1]."""
    c.sk.split(A([(-6, -1), (6, -1), (6, belt), (-6, belt)]), LEFT, facing=.0)
    m2 = np.zeros(len(c.sk.F), bool)
    if getattr(c, "two", None): c.sk.split(A([(-6, c.two), (6, c.two), (6, 5), (-6, 5)]), LEFT, facing=0); m2 = c.sk.centers()[:, 2] > c.two          # second colour for the roof
    lw = np.zeros(len(c.sk.F), bool)
    if getattr(c, "skirt", None):           # (height, front x, rear x): bare plastic below the bumpers
        for xa, xb in ((c.skirt[1], 9), (-9, c.skirt[2])): c.sk.split(A([(xa, -1), (xb, -1), (xb, c.skirt[0]), (xa, c.skirt[0])]), LEFT, facing=-.3)
        q = c.sk.centers(); lw = (q[:, 2] < c.skirt[0]) & ((q[:, 0] > c.skirt[1]) | (q[:, 0] < c.skirt[2])); m2 = c.sk.centers()[:, 2] > c.two if getattr(c, "two", None) else np.zeros(len(c.sk.F), bool)
    c.add("Body", c.sk.take(~m2 & ~lw).geo("Car_Paint"), c.sk.take(m2).geo("Car_Paint2"), c.sk.take(lw).geo("Car_Plastic")); k = c.sk.offset(-d)
    for x_, z_, r_ in getattr(c, "arches", []): near = (np.hypot(c.sk.V[:, 0] - x_, c.sk.V[:, 2] - z_) < r_ + .05) & (c.sk.V[:, 1] > .5) & (c.sk.N[:, 1] > .75); k.V[near] = c.sk.V[near] - A([0, d, 0])          # straight in, so nothing shows in the wheel opening
    k = k.flipped(); q = c.sk.centers(); m = (q[:, 0] > x[0]) & (q[:, 0] < x[1]); g = k.take(m & (q[:, 2] >= belt)).geo(high); lo = m & (q[:, 2] < belt); cab = lo & (q[:, 0] > (low_x or (-9, 9))[0]) & (q[:, 0] < (low_x or (-9, 9))[1]); g += reduce(k.take(cab).geo(low), .4); g += reduce(k.take(lo & ~cab & (q[:, 2] > .55)).geo("Car_Plastic"), .35); c.add("Body", g)


def plate(c, id, view, at, part="Body", tilt=0.0, w=.305, h=.152, off=.012, frame="Car_Chrome"):
    P, N = c.on([at], view); n = unit(-view.d + A([0, 0, math.sin(rad(tilt))])); Q, _ = c.on([(at[0] + a * w * .5, at[1] + b * h * .5) for a in (-1, 0, 1) for b in (-1, 0, 1)], view); off = max(off, float(((Q - P[0]) @ n).max()) + .004) if off > 0 else off; p = P[0] + n * off; M = I.basis(p, n); k = PLATE[id]; u, v = (k % 2) / 2, 1 - (k // 2 + 1) / 4; g = I.panel2(I.rbox2(w + .016, h + .016, .014), M @ Matrix.Translation((0, 0, -.001)), frame, .010, .002); g += I.panel2(I.rbox2(w, h, .010), M @ Matrix.Translation((0, 0, .0006)), "Car_Plate", .001, .0005, uv=(u, v, u + .5, v + .25))
    for s in (1, -1): g += lathe([(0, .003), (.005, .002), (.006, 0)], "Car_Chrome", 10, "z").moved(M=M @ Matrix.Translation((s * .11, h * .40, .0008)))
    c.addw(part, g); c.data.setdefault("plate", []).append([*[round(float(q), 3) for q in p], "front" if view is FRONT else "rear"])


def handle(c, part, x, z, w=.17, mat="Car_Paint", insert="Car_Chrome", tilt=0.0):
    """Pull handle over a shallow bowl."""
    P, N = c.on([(x, z)], LEFT); p, n = P[0], N[0]; M = I.basis(p, n) @ Matrix.Rotation(rad(tilt), 4, "Z"); g = Geo(); t = np.linspace(-1, 1, 11); bowl = []
    g += lathe([(.0, -.0005), (.6, -.0002), (1.0, .0006)], "Car_Trim", 32, "z").moved(scale=(.050, .021, 1)).moved(M=M @ Matrix.Translation((.012, 0, .0006)))
    path = [(u * w / 2, 0, .006 + .026 * (1 - abs(u)**4)) for u in t]; sec = I.rbox2(.024, .011, .005, 2); g += sweep(path, [(a, b) for a, b in sec], mat, up=(0, 0, 1), scale=[.62 + .38 * (1 - abs(u)**3) for u in t], angle=50).moved(M=M)
    path = [(u * w * .40, 0, .0125 + .026 * (1 - abs(u * .8)**4)) for u in t]; g += sweep(path, [(-.0035, -.001), (.0035, -.001), (.0025, .0014), (-.0025, .0014)], insert, up=(0, 0, 1), angle=30).moved(M=M); g += lathe([(0, .0035), (.0055, .003), (.007, 0)], "Car_Chrome", 14, "z").moved(M=M @ Matrix.Translation((-w * .5 - .018, 0, 0)))
    c.add(part, g)


def side_mirror(c, part, p, size=(.115, .215, .135), base=(.60, 1.0), mat="Car_Paint", low="Car_Trim", yaw=8, foot=None, turn=True):
    """Wing mirror; p = middle of the housing; base = (x, z) of its foot on the skin."""
    g = Geo(); sx, sy, sz = size
    def fn(u, v, w): k = 1 - .16 * max(0, v)**2 - .06 * max(0, -v); f = .72 if u > 0 else 1.0; e = 1 - .10 * v * v; return (u * sx / 2 * (1.12 if u > 0 else 1) * e + (.02 * v if u > 0 else 0), v * sy / 2 * (f if False else 1), w * sz / 2 * k * (.70 if u > 0 else 1) + (.006 if w < 0 else 0))
    h = subbox((1, 1, 1), mat=mat, n=(1, 2, 1), hold=.26, levels=2, fn=fn); g += h
    M = I.basis((-sx * .5 + .001, 0, 0), (-1, 0, 0)); o = I.rbox2(sy * .84, sz * .76, .035, 6); g += I.panel2(offset(A(o), .010), M, "Car_Trim", .012, .005); g += I.panel2(o, M @ Matrix.Translation((0, 0, .0012)), "Car_Mirror", .002, .001)
    if turn: q = [(sx * .5 * (1.02 - .28 * abs(t)**3) + .008, t * sy * .42, -.012) for t in np.linspace(-.5, 1, 8)]; g += tube(q, .0042, "Car_LightTurnL", 8)
    g = g.moved(p, (0, 0, yaw)); P, N = c.on([base], LEFT); a = A(p) + A([0, -sy * .38, -sz * .30]); b = P[0]; mid = (a + b) / 2 + A([0, 0, -.012]); X = crom([b - N[0] * .01, mid, a], 6); g += sweep(X, I.rbox2(.075, .024, .010, 2), low, up=(0, 0, 1), scale=np.linspace(1.15, .8, len(X)))
    if foot is not None: g += foot
    c.add(part, g); c.data["turn_lights"].append([*A(p).round(3), "left"])


def wipers(c, view, pairs, up=.016):
    """pairs: [((x, y) pivot, (x, y) blade start, (x, y) blade end)] on the windscreen, in the 2D frame of the view."""
    for pv, a, b in pairs:
        P, N = c.on([pv, a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], view, up); g = lathe([(0, .012), (.013, .010), (.016, 0), (.016, -.02)], "Car_Plastic", 14, "z").moved(tuple(P[0] - N[0] * .008)); m = P[3] + N[3] * .010; g += sweep([P[0], P[0] + (m - P[0]) * .35 + N[0] * .008, m], [(-.009, -.003), (.009, -.003), (.006, .004), (-.006, .004)], "Car_Plastic", up=N[0], scale=[1.1, .9, .5]); Q, M = c.on(resample(A([a, b]), .05), view, up * .5); g += sweep(Q, [(-.006, .0), (.006, .0), (.002, .008), (-.002, .008)], "Car_Plastic", up=M); Q2 = Q - M * (up * .5 - .001); g += sweep(Q2, [(-.0015, .0), (.0015, .0), (.0015, .009), (-.0015, .009)], "Car_Rubber", up=M); c.addw("Body", g)


def underbody(c, x0, x1, w, z=.175, zr=.27, wb=(1.5, -1.3), notch=.46, well=.44, exhaust=((-.5, .33),), tip="Car_Chrome", r=.034, tips="round", muffler=None, tip_out=.02, tank=True, th=.06):
    """Floor plate with cut-outs for the wheels, exhaust pipe, silencer, axles. Half geometry where it is symmetric."""
    P = [(x0, 0), (x0, w * .80), (wb[0] + well, w * .84), (wb[0] + well, notch), (wb[0] - well, notch), (wb[0] - well, w), (wb[1] + well, w), (wb[1] + well, notch), (wb[1] - well, notch), (wb[1] - well, w * .84), (x1, w * .78), (x1, 0)]; P = A(P); P = P if area2(P) > 0 else P[::-1]; m = len(P); V = np.vstack([np.c_[P, np.full(m, z)], np.c_[P, np.full(m, z + th)]]); g = fixed(V, [tuple(range(m))[::-1], tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], "Car_Plastic", 30)
    v = g.V[0]; v[:, 2] += (zr - z) * sstep(wb[1] - .35, wb[1] - well - .15, v[:, 0]) * 1.0
    for y in (.30, .52): g += box((wb[0] - wb[1] - 2 * well - .1, .07, .03), ((wb[0] + wb[1]) / 2, y, z - .008), "Car_Plastic", .008, 1)
    for x in wb: g += tube([(x, 0, .26), (x, notch + .16, .30)], .032, "Car_Plastic", 10); g += tube([(x + .12, .22, .225), (x, notch + .16, .235), (x - .16, .22, .225)], .022, "Car_Disc", 8); g += tube([(x - .03, notch + .06, .26), (x - .03, notch - .01, .55)], .05, "Car_Plastic", 12); g += tube([(x - .03, notch + .06, .30), (x - .03, notch + .0, .52)], .062, "Car_Disc", 12)
    c.add("Body", g); e = Geo()
    if exhaust:
        ym = muffler or (-.35, .0); X = [(wb[0] - .35, .08, z + .03), (wb[0] - .8, .04, z - .012), (wb[1] + .55, .04, z - .012), (wb[1] + .25, .10, z + .02), (wb[1] - .35, .16, zr + .03)]; e += tube(crom(X, 5), .026, "Car_Disc", 10); y = exhaust[0][0]; e += pillow3((.42, .56, .15), (x1 + .34, 0, zr + .06), "Car_Disc")
        for y, zz in exhaust:
            q = c.on([(y, zz)], REAR)[0][0]; xe = q[0] - tip_out
            if tips == "round": t = lathe([(r * .86, .10), (r * .86, -.0), (r * .93, -.008), (r, .0), (r, .16)], tip, 32, "x", angle=50); t += lathe([(0, .06), (r * .86, .06)], "Car_Trim", 24, "x"); e += t.moved((xe, y, zz))
            else: sec = I.rbox2(r * 3.4, r * 1.75, r * .7, 4); n = len(sec); o = A(sec); i = offset(o[::1] if area2(o) > 0 else o[::-1], -.006); o = o if area2(o) > 0 else o[::-1]; R = [np.c_[np.full(len(q2), xx), q2] for q2, xx in ((o, .16), (o, .004), (o * .985, 0), (i, .0), (i * .99, .006), (i * .98, .10))]; V = np.vstack(R) + A([xe, y, zz]); F = [(a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k) for a in range(5) for k in range(n)]; t = fixed(V, F, tip, 30); t += smooth(V[4 * n:5 * n] + A([.05, 0, 0]), [list(range(n))], "Car_Trim", 30); t += smooth(V[4 * n:5 * n] + A([.05, 0, 0]), [list(range(n))[::-1]], "Car_Trim", 30); e += t
            c.data["exhausts"].append([round(float(xe), 3), y, zz])
        e = reduce(e, .5, 45, (tip,)); c.add("Body", e) if all(y > 0 for y, _ in exhaust) else c.addw("Body", e)


def pillow3(size, loc, mat): return subbox(size, loc, mat, (1, 1, 1), .3, (0, 0, 0), 1)


def antenna(c, x, mat="Car_Paint"):
    P, N = c.on([(x, 0)], TOP); p = P[0]; T = np.linspace(0, 1, 9); H = np.interp(T, [0, .25, .5, .7, .82, .92, 1], [.002, .014, .034, .050, .054, .036, .004]); W = .024 * np.sin(np.pi * np.clip(T, .03, .97))**.6; q = lambda t: c.on([(p[0] + .02 - .16 * t, 0)], TOP)[0][0][2]
    V = A([[(p[0] + .02 - .16 * t, s * w * (1 - .92 * k**.7), q(t) - .003 + h * k) for s, k in ((1, 0), (1, .35), (1, .75), (1, 1), (-1, 1), (-1, .75), (-1, .35), (-1, 0))] for t, h, w in zip(T, H, W)]); g = grid(V, mat, 60); f = g.F[7 * 4 + 1]; X = g.V[0]; n = np.cross(X[f[1]] - X[f[0]], X[f[2]] - X[f[0]]); c.addw("Body", g if n[1] > 0 else grid(V, mat, 60, flip=True))


# ---------------------------------------------------------------------------------------------- output
ORDER = ["Body", "Glass", "Interior", "Wheel", "Caliper", "SteeringWheel", "Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Trunk"]


def ue(p): return [round(float(p[0]), 4), round(-float(p[1]), 4), round(float(p[2]), 4)]


def boxuv(ob):
    """Metric box projection for faces that have no picture uv."""
    me = ob.data; n = len(me.loops); uv = np.zeros(n * 2); L = me.uv_layers[0].data; L.foreach_get("uv", uv); uv = uv.reshape(-1, 2); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); vi = np.zeros(n, int); me.loops.foreach_get("vertex_index", vi); fn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3); tot = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_total", tot); pid = np.repeat(np.arange(len(tot)), tot); has = np.zeros(len(tot)); np.add.at(has, pid, np.abs(uv).sum(1)); ax = np.abs(fn).argmax(1)[pid]; p = co[vi]; W = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])); free = has[pid] < 1e-9; uv[free] = W[free]; L.foreach_set("uv", uv.ravel())


def save(c, parts, wheel, caliper, wheels, W, R, seats, steer, extra={}, dims=None, export=True):
    """Objects, GLB files and the JSON for the game. wheels: [(x, y, z, front)]."""
    out = f"{ROOT}/SourceArt/Models/vehicles/{c.id}"; os.makedirs(out, exist_ok=True); obs = {}; tri = {}
    parts = dict(parts); parts["Interior"] = reduce(parts["Interior"], .50, 42, ("Car_Dash", "Car_Trim", "Car_Chrome", "Car_Mirror", "Car_LightBrake", "Car_Belt")); parts["Wheel"] = wheel; parts["Caliper"] = caliper
    for n in ORDER:
        if n not in parts: continue
        piv = c.pivot.get(n, (0, 0, 0)); ob = to_object(parts[n], f"SM_{c.id}_{n}", piv if n not in ("Wheel", "Caliper") else (0, 0, 0)); boxuv(ob); ob.data.calc_loop_triangles(); tri[n] = len(ob.data.loop_triangles); obs[n] = ob
    if export:
        for n, ob in obs.items():
            keep = ob.location.copy(); ob.location = (0, 0, 0); bpy.context.view_layer.update()
            for o in bpy.context.selected_objects: o.select_set(False)
            ob.select_set(True); bpy.context.view_layer.objects.active = ob; ux = hulls(parts[n], ob.name, extra.get("belt", 1.0)) if n == "Body" else []; [u.select_set(True) for u in ux]
            bpy.ops.export_scene.gltf(filepath=f"{out}/_SM_{c.id}_{n}.glb", export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_materials="EXPORT", export_normals=True, export_tangents=False, export_apply=False); ob.location = keep; [bpy.data.objects.remove(u) for u in ux]
    P = np.vstack([parts[n].flat().V[0] for n in ("Body",)]); lo, hi = P.min(0), P.max(0); D = c.data; both = lambda k: [[*ue(p[:3]), *([("right" if s < 0 else "left")] if k == "turn_lights" else [])] for p in D[k] for s in ((1, -1) if abs(p[1]) > .02 else (1,)) for p in [(p[0], p[1] * s, p[2])]]
    js = dict(id=c.id, wheels=[dict(p=ue(w[:3]), radius=R, width=W, front=bool(w[3])) for w in wheels], wheel_mesh="the outer face of SM_*_Wheel looks to -Y (left side of the car); turn it 180 degrees round Z on the right side. SM_*_Caliper: same place and steering, does not spin",
              doors=[dict(part=k, hinge=ue(c.pivot[k]), seat=i, open_deg=(1 if k.endswith("L") else -1) * {"F": 62, "R": 58}[k[5]]) for i, k in enumerate([k for k in ("Door_FL", "Door_FR", "Door_RL", "Door_RR") if k in parts])],
              seats=[dict(p=ue(p), yaw=0) for p in seats], steering_wheel=dict(p=ue(steer[0]), tilt=steer[1], note="mesh stands upright and faces -X; rotation: pitch -tilt, roll = steering"), head_lights=both("head_lights"), tail_lights=both("tail_lights"), turn_lights=both("turn_lights"), reverse_lights=both("reverse_lights"), exhausts=[ue(p) for p in D["exhausts"] for p in ([p] if not c.__dict__.get("ex_mirror") else [p, [p[0], -p[1], p[2]]])], siren=[ue(p) for p in D.get("siren", [])], plate=[dict(p=ue(p[:3]), side=p[3]) for p in D.get("plate", [])],
              dims=dict(length=round(float(hi[0] - lo[0]), 3), width=round(float(hi[1] - lo[1]), 3), height=round(float(hi[2]), 3), x_front=round(float(hi[0]), 3), x_rear=round(float(lo[0]), 3), clearance=round(float(lo[2]), 3), wheelbase=round(abs(wheels[0][0] - wheels[-1][0]), 3), track=round(2 * abs(wheels[0][1]), 3)), hinges={k: ue(c.pivot[k]) for k in ("Hood", "Trunk") if k in parts and k in c.pivot}, triangles=tri)
    js["hood"], js["trunk"] = dict(rot="pitch", open_deg=50), dict(rot="pitch", open_deg=-65)          # Unreal signs, turned round the hinge
    import paints; js.update(paints.rows(c.id))
    for k, v in extra.items(): js[k] = v
    T = sum(tri.values())
    if not export: print(f"CAR {c.id}: {T} triangles", tri, js["dims"], flush=True); return obs, js
    os.makedirs(ROOT + "/Content/Data/vehicle_parts", exist_ok=True); json.dump(js, open(f"{ROOT}/Content/Data/vehicle_parts/{c.id}.json", "w", encoding="utf-8"), indent=1); T = sum(tri.values()); print(f"CAR {c.id}: {T} triangles, with four wheels {T + 3 * (tri['Wheel'] + tri['Caliper'])}", tri, js["dims"], flush=True); return obs, js


def hulls(g, name, split):
    """Simple convex collision (UCX_ meshes): the lower body and the cabin."""
    V = g.flat().V[0]; out = []; H = float(V[:, 2].max()); zs = split
    for i, (lo, hi) in enumerate(((-1, zs + .02), (zs - .02, 9))):
        P = V[(V[:, 2] > lo) & (V[:, 2] < hi)]
        if len(P) < 8: continue
        D = unit(A([(x, y, z) for x in (-1, -.5, 0, .5, 1) for y in (-1, -.5, 0, .5, 1) for z in (-1, -.35, .35, 1) if x or y or z], float)); Q = np.unique(P[(P @ D.T).argmax(0)].round(3), axis=0); bm = bmesh.new(); [bm.verts.new(tuple(p)) for p in Q]; r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[e for e in r["geom_interior"] if isinstance(e, bmesh.types.BMVert)], context="VERTS"); bmesh.ops.triangulate(bm, faces=bm.faces); me = bpy.data.meshes.new(f"UCX_{name}_{i:02d}"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob); out.append(ob)
    return out


def show(c, obs, wheels, steer):
    """Puts wheels and steering wheel in place for pictures."""
    for n in ("Wheel", "Caliper"):
        for i, w in enumerate(wheels):
            o = obs[n] if i == 0 else bpy.data.objects.new(f"{n}{i}", obs[n].data)
            if i: bpy.context.scene.collection.objects.link(o)
            o.location = w[:3]; o.rotation_euler = (0, 0, 0 if w[1] > 0 else math.pi)
    if "SteeringWheel" in obs: obs["SteeringWheel"].matrix_world = Matrix.Translation(steer[0]) @ Matrix.Rotation(rad(steer[1]), 4, "Y")


# ---------------------------------------------------------------------------------------------- shared coachwork steps
def symloop(a, side, b, r, axis=1, step=.02):
    """Outline that is the same on both sides. a and b run from the middle to the side; side: from the end of a to the end of b. axis: which 2D coordinate is y."""
    m = lambda q: [tuple(-v if i == axis else v for i, v in enumerate(p)) for p in q]; a, side, b = [tuple(p) for p in a], [tuple(p) for p in side], [tuple(p) for p in b]; r = [r] * 4 if np.isscalar(r) else r
    return loop([m(a[::-1])[:-1] + a if abs(a[0][axis]) < 1e-6 else m(a[::-1]) + a, side, (b[::-1] + m(b)[1:]) if abs(b[0][axis]) < 1e-6 else b[::-1] + m(b), m(side[::-1])], [r[0], r[0], r[1], r[1]], step)


def lid(c, poly, view, part, hinge, depth=.022, mat="Car_Paint", sheet=None):
    """Bonnet, boot or hatch: loose panel with turned edges and an inner skin. Returns (sheet, finish function): cut more into the sheet, then call finish."""
    t = sheet or c.panel(poly, view); sel = on_poly(offset(poly, -(GAP / 2 + RL)), view); c.pivot[part] = hinge

    def finish(inner="Car_Plastic"): g = t.geo(mat); g += t.rim(sel, round_lip(RL, depth), mat); g += t.offset(-depth).flipped().geo(inner); c.add(part, g)
    return t, finish


def scuttle(c, front, rear, down=.012):
    """Black plastic strip between the bonnet and the windscreen. front, rear: (x, y) from the middle outwards."""
    q = symloop(front, [front[-1], rear[-1]], rear, 0); c.sk.cut(q, TOP); p = c.patch(offset(q, .02), TOP, -down); c.add("Body", p.geo("Car_Plastic"), p.offset(-.004).flipped().geo("Car_Plastic")); f = lambda pts, s: A([(x + s, y) for x, y in resample(crom(pts, 6), .08)])
    for k in (.25, .5, .75): P, N = c.on([(a[0] * (1 - k) + b[0] * k, a[1]) for a, b in zip(resample(A(front), .1), resample(A(rear), .1))], TOP, -down + .001); c.add("Body", sweep(P, [(-.004, 0), (.004, 0), (.002, .005), (-.002, .005)], "Car_Plastic", up=N))


def bay(c, x0, x1, w, z, top, name="", h=.16):
    """Engine compartment under the bonnet: tray, cover, battery, hose."""
    g = lambda *q: c.addw("Interior", *q); xm = (x0 + x1) / 2; L = x0 - x1; g(I.pillow((L * .52, w * .75, h), (xm - .02, 0, top - h * .6), "Car_Plastic", hold=.3, levels=2)); g(box((L, w * .95, .03), (xm, 0, z), "Car_Plastic", 0)); g(box((L * .28, .17, .18), (xm + L * .25, w * .40, top - .14), "Car_Trim", .01, 1)); g(I.pillow((L * .22, .20, .15), (xm + L * .22, -w * .40, top - .12), "Car_Plastic")); g(tube(crom([(x0 - .06, -.36, top - .10), (xm + L * .22, -.18, top - .03), (xm, -.05, top - .02)], 6), .033, "Car_Rubber", 10))
    if name: g(c.text(name, .055, None, None, P=(xm - .02, 0, top - h * .10 + .001), N=(0, 0, 1), up=(1, 0, 0)))


def kick(c, x, z0, z1, d=.115, back=.10, front=.42):
    """Closing panels beside the foot wells: from the front edge of the door to the toe board."""
    P, _ = c.on([(a, z) for a in (x - back, x + front * .3) for z in (z0 + .1, (z0 + z1) / 2)], LEFT); y = float(P[:, 1].min()) - d; c.add("Interior", box((front + back, .022, z1 - z0), (x + (front - back) / 2, y, (z0 + z1) / 2), "Car_Interior", .004, 1))


def ends(P): return [(P[i], P[i + 1]) for i in range(len(P) - 1)]


def poly(pts, r=.012, step=.02): """Rounded outline from plain corners."""; pts = [tuple(p) for p in pts]; return loop([[a, b] for a, b in zip(pts, pts[1:] + pts[:1])], r, step)


def body_from(J, H, M, a, D, center, X, W, inset, Z, top, pa, rail, pc, ridge={}, bulge=.012, crown=2.2, n0=(1, .25), n1=(-1, .25), xshift=None, K=4):
    """Cage from a plan outline (X, W per column), insets and heights per row (functions of the column or of x)."""
    C = H + M + D; X, W = A(X), A(W); T = unit(np.gradient(np.stack([X, W], 1), axis=0)); N = np.stack([-T[:, 1], T[:, 0]], 1); N[N[:, 1] < 0] *= -1; N[0], N[-1] = unit(A(n0, float)), unit(A(n1, float)); c = np.arange(C + 1); S = np.zeros((J + 1, C + 1, 3))
    for j in range(J):
        i = inset[j](c); S[j, :, 0] = X - N[:, 0] * i; S[j, :, 1] = W - N[:, 1] * i; S[j, :, 2] = Z[j](X)
        if xshift: S[j, :, 0] += xshift(j, c)
    S[J] = top; b = Body(J, H, M, a, D, K); b.gbulge = bulge; return b.build(center, S, pa, rail, pc, crown=crown, ridge=ridge)


def kn(**k):
    """Knots by column: kn(c0=.1, c5=.2)."""
    return pchip([int(q[1:]) for q in k], list(k.values()))


def flare(V, wheels, r0, amp=.016, width=.15, ymin=.70, zmin=.15):
    """Lets the skin swell softly round the wheel arches."""
    V = V.copy(); s = np.sign(V[:, 1]); y = np.abs(V[:, 1]); k = sstep(ymin, ymin + .12, y)
    for x, z in wheels: d = np.hypot(V[:, 0] - x, V[:, 2] - z); V[:, 1] += s * k * amp * np.exp(-((d - r0) / width)**2) * sstep(zmin, zmin + .1, V[:, 2])
    return V
