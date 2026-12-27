"""Tyres, rims, brakes. Wheel centre at the origin, axis Y, outer face to +Y (left wheel)."""
from carkit import *


def tyre(R, W, Rr, pitches=36, style="road", name="SOLARA  GT-4"):
    """R tyre radius, W width, Rr rim radius. style: road, sport, offroad."""
    hw = W / 2; H = R - Rr; gd = dict(road=.0075, sport=.0065, offroad=.012)[style]; g = Geo(); sh = hw * (.86 if style != "offroad" else .90); crown = lambda y: R - .004 * (y / sh)**2 * (1 if style == "sport" else 1.6)
    # tread: rows across the width, each row (y, depth, lateral grooves reach here)
    G = dict(road=[(-.56, .10), (-.19, .11), (.19, .11), (.56, .10)], sport=[(-.45, .13), (0, .12), (.45, .13)], offroad=[(-.36, .17), (.36, .17)])[style]; ys = [(-1.0, 0, 1)]
    for c, w in G:
        a, b = c - w / 2, c + w / 2; q = abs(a) > .3 or abs(b) > .3; ys += [(a - .012, 0, 1 if c < 0 else 0), (a, .0, 0), (a + .014, 1, 0), (b - .014, 1, 0), (b, 0, 0), (b + .012, 0, 1 if c > 0 else 0)]
    ys += [(1.0, 0, 1)]; lat = lambda y: abs(y) > (.50 if style == "road" else .40 if style == "sport" else .0); n = pitches; ph = [0, .80, .84, .96]; A0 = []
    for i in range(n): A0 += [(i + p, p > .81) for p in ph]
    P = np.zeros((len(A0), len(ys), 3)); slant = dict(road=.55, sport=-1.3, offroad=.35)[style]
    for i, (t, gr) in enumerate(A0):
        for j, (y, dn, k) in enumerate(ys):
            r = crown(y * sh) - (gd if dn else (gd * .85 if gr and lat(y) else 0)); a = 2 * math.pi * (t + slant * (abs(y) if style != "offroad" else y)) / n; P[i, j] = (r * math.cos(a), y * sh, r * math.sin(a))
    g += grid(P, "Car_Rubber", 30, closed_u=True, flip=True)
    # shoulders and side walls
    f = lambda y, r: (r, y); s0 = crown(sh)
    for s in (1, -1):
        pr = [(s0, sh), (s0 - .004, sh + .006), (R - .020, hw * .975), (R - .032, hw * 1.0), (R - .0325, hw * 1.012), (R - .036, hw * 1.014), (R - .0365, hw * 1.004), (Rr + H * .5, hw * 1.025), (Rr + H * .30, hw * 1.01), (Rr + H * .29, hw * 1.022), (Rr + H * .24, hw * 1.022), (Rr + H * .23, hw * 1.0), (Rr + .010, hw * .93), (Rr + .003, hw * .88), (Rr - .006, hw * .86)]
        g += lathe([(r, y * s) for r, y in pr], "Car_Rubber", 72, angle=28)
        if style == "offroad":
            for i in range(n): a = 360 * (i + .3) / n; g += box((.020, .012, .030), (0, 0, 0), "Car_Rubber", .003, 1).moved((R - .026, s * hw * .985, 0)).moved(rot=(0, -a, 0))
    # name on the side wall
    if name:
        cu = bpy.data.curves.new("t", "FONT"); cu.body = name; cu.size = min(.030, H * .30); cu.resolution_u = 1; cu.extrude = .0006; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.space_character = 1.2; o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); V = A([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o); rm = Rr + H * .62
        for a0 in (90, 270):
            a = rad(a0) + V[:, 0] / rm; r = rm + V[:, 1]; g += smooth(np.stack([r * np.cos(a), hw * 1.018 + V[:, 2], r * np.sin(a)], 1), [f[::-1] for f in F], "Car_Rubber", 20)
    return g


def dish(prof, seg=60):
    """Skin of a rim face. prof: [(r, y)] from the middle outwards, smooth."""
    Q = resample(crom([A(p, float) for p in prof], 10), .020) if len(prof) > 2 else A(prof, float); d = unit(np.gradient(Q, axis=0)); nr = np.stack([-d[:, 1], d[:, 0]], 1); nr[nr[:, 1] < 0] *= -1; V, N, F = [], [], []; m = len(Q)
    for i in range(seg):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a)
        for k in range(m): V.append((Q[k][0] * c, Q[k][1], Q[k][0] * s)); N.append((nr[k][0] * c, nr[k][1], nr[k][0] * s))
    F = [(i * m + k, ((i + 1) % seg) * m + k, ((i + 1) % seg) * m + k + 1, i * m + k + 1) for i in range(seg) for k in range(m - 1)]; V = A(V); f = F[1]; nn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
    if nn[1] < 0: F = [f[::-1] for f in F]
    return Skin(V, F, N)


def polar(pts, rot=0): return [(r * math.cos(rad(a + rot)), r * math.sin(rad(a + rot))) for r, a in pts]


def window(r0, r1, a0, a1, rc=.010, w0=None, bow=.0, rot=0, twist=0, step=.012):
    """Outline of an opening between two spokes: radii r0..r1, half angles at the outer (a1) and inner (a0) end, twist in degrees."""
    out = [polar([(r1, a)], rot + twist)[0] for a in np.linspace(-a1, a1, 7)]; inn = [polar([(r0, a)], rot)[0] for a in np.linspace(a0, -a0, 3)]; mid = lambda s: polar([((r0 + r1) / 2, s * ((a0 + a1) / 2 + bow))], rot + twist * .5)[0]
    return loop([out, [out[-1], mid(1), inn[0]], inn, [inn[-1], mid(-1), out[0]]], rc, step)


def rim(Rr, W, face, holes, mat="Car_Rim", pocket="Car_Rim", depth=.032, r_edge=.003, et=.0, lugs=5, cap=.030, cap_mat="Car_Chrome", lug_r=.056, barrel="Car_Rim", edge_mat=None, nut="Car_Chrome", split=None):
    """face: dish profile up to the rim lip; holes: outlines seen from outside."""
    hw = W / 2; g = Geo(); d = dish(face)
    for h in holes: d.cut(h, LEFT); g += d.rim(on_poly(h, LEFT), [(0, 0, 0), (r_edge * .7, r_edge * .3, 45), (r_edge, r_edge, 90), (r_edge * 1.3, depth, 88, 0)], pocket)
    g += d.geo(mat); ye = face[-1][1]; re = face[-1][0]
    g += lathe([(re, ye), (Rr - .004, ye + .004), (Rr + .004, ye + .008), (Rr + .008, ye + .006), (Rr + .009, ye), (Rr + .003, ye - .006), (Rr - .006, ye - .012)], edge_mat or mat, 80, angle=30); g += lathe([(re, ye), (re - .001, ye - .010), (Rr - .016, ye - .03), (Rr - .020, ye - .07), (Rr - .012, -hw * .80), (Rr + .006, -hw * .88)], barrel, 64, angle=40).facing_axis(); b = d.offset(-depth * .92).flipped(); g += reduce(b.geo("Car_Plastic"), .35)
    yc = face[0][1]
    for i in range(lugs):
        a = 360 * (i + .5) / lugs; y = float(np.interp(lug_r, [p[0] for p in face], [p[1] for p in face])); x = lug_r * math.cos(rad(a)); z = lug_r * math.sin(rad(a)); g += lathe([(0, .008), (.0062, .007), (.0078, .004), (.0078, -.006)], nut, 6, angle=25).moved((x, y, z)); g += lathe([(.0085, .0005), (.0115, .001), (.0125, -.002)], "Car_Trim", 14).moved((x, y, z))
    if cap: g += lathe([(0, .0055), (cap * .75, .0048), (cap * .93, .003), (cap, -.002)], cap_mat, 28).moved((0, yc, 0))
    return g


def brake(Rr, y=.0, r=None, caliper="Car_Caliper", big=1.0, drilled=False):
    """Disc that turns with the wheel and a caliper that does not: (disc, caliper)."""
    r = r or Rr * .74; g = lathe([(r * .56, y + .012), (r - .002, y + .012), (r, y + .010), (r, y - .010), (r - .002, y - .012), (r * .56, y - .012)], "Car_Disc", 56, angle=30); g += lathe([(0, y + .034), (r * .50, y + .032), (r * .55, y + .026), (r * .56, y + .010)], "Car_Disc", 40, angle=35); g += lathe([(r * .60, y + .0125), (r * .60, y + .0131), (r * .62, y + .0131), (r * .62, y + .0125)], "Car_Plastic", 40)
    c = Geo(); w = .17 * big
    def cal(px, py, pz): a = rad(px * 27 * big); rr = r * .86 + pz * .030 * (1.0 if abs(px) < .5 else .85); return (rr * math.sin(-a) * -1, y + .004 + py * (.036 if abs(px) < .8 else .030), rr * math.cos(a))
    b = subbox((1, 1, 1), mat=caliper, n=(5, 1, 1), hold=.22, levels=2, fn=cal); c += b
    for s in (-1, 1): c += lathe([(0, .004), (.012, .003), (.014, 0)], "Car_Trim", 14).moved((r * .86 * math.sin(rad(11 * s)), y + .040, r * .86 * math.cos(rad(11 * s))))
    return g, c.moved(rot=(0, -72, 0))
