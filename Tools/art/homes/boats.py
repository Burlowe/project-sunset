"""Boats of the marina. Bow to +X, waterline z = 0. Hulls are lofted from stations; every boat has its own deck, fittings and wear."""
from common import *


class Hull:
    """L length, B beam; b(t), zs(t), zk(t) = half breadth 0..1, sheer height, keel depth, t = 0 stern .. 1 bow. kind: round or vee. rake: how much shorter the keel line is than the deck; tr: how far the transom leans aft."""
    def __init__(s, h, L, B, b, zs, zk, kind="round", rake=.12, tr=.0, chine=.30, n=44, dead=.35, flare=.0):
        s.h, s.L, s.B, s.b, s.zs, s.zk, s.kind, s.rake, s.tr, s.ch, s.n, s.dead, s.flare = h, L, B, b, zs, zk, kind, rake, tr, chine, n, dead, flare
        s.T = [1 - (1 - i / n)**1.35 if False else (i / n) for i in range(n + 1)]; s.T = [t if t < .8 else .8 + .2 * (1 - (1 - (t - .8) / .2)**1.6) for t in s.T]

    def p(s, t, u):                                                            # u = 0 keel .. 1 sheer, port side
        zk, zs, b = s.zk(t), s.zs(t), s.b(t) * s.B / 2; k = min(1, max(0, (t - .55) / .45)); x = -s.L / 2 + t * s.L * (1 - s.rake * (1 - u)**1.3) + (1 - t)**6 * s.tr * (1 - u)
        if s.kind == "round":
            a = u * math.pi / 2; y = b * math.sin(a)**(.82 + .9 * k); z = zk + (zs - zk) * (1 - math.cos(a)**(1.25 - .25 * k))
        else:
            c = s.ch; hc = s.dead * (1 + 1.1 * k)
            if u < c: q = u / c; y = b * .84 * (1 - .32 * k) * q; z = zk + (zs - zk) * hc * q * (1 - .10 * math.sin(math.pi * q))
            else: q = (u - c) / (1 - c); w = b * .84 * (1 - .32 * k); y = w + (b - w) * (q**(1 + s.flare * k)); z = zk + (zs - zk) * (hc + (1 - hc) * q)
        return Vector((x, max(0, y), z))

    def build(s, bottom, side, boot=None, stripe=None, wl=.0, bh=.07, sh=.10, lo=5, hi=8, transom=None, sm=True):
        """Skin with a sharp waterline. stripe: colour band of height sh under the deck edge."""
        h, R_ = s.h, []
        for t in s.T:
            def at_z(z):
                a, b = 0., 1.
                if s.p(t, 0).z >= z: return 0.
                if s.p(t, 1).z <= z: return 1.
                for _ in range(26): m = (a + b) / 2; a, b = (m, b) if s.p(t, m).z < z else (a, m)
                return (a + b) / 2
            u0, u1, u2 = at_z(wl), at_z(wl + bh), at_z(s.zs(t) - sh); U = [u0 * i / lo for i in range(lo + 1)] + [u1] + [u1 + (u2 - u1) * i / hi for i in range(1, hi + 1)] + [1.]
            if s.kind == "vee":                                                # keep the chine as a clean edge
                j = min(range(1, len(U) - 1), key=lambda i: abs(U[i] - s.ch)); U[j] = s.ch if j not in (lo, lo + 1, lo + 1 + hi) else U[j]
            R_.append([s.p(t, max(0, min(1, u))) for u in U])
        m = len(R_[0]); nm = lambda j: bottom if j < lo else (boot or side) if j == lo else (stripe or side) if j == m - 2 else side
        for sg in (1, -1):
            for j in range(m - 1):
                V, F = [], []
                for i in range(len(R_)): V += [(q.x, q.y * sg, q.z) for q in (R_[i][j], R_[i][j + 1])]
                for i in range(len(R_) - 1): f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2); F.append(f if sg > 0 else f[::-1])
                h.add(V, F, nm(j), smooth=True)
        r0 = R_[0]; hw = lambda j: transom or nm(j)                          # transom
        for j in range(m - 1): h.add([(r0[j].x, -r0[j].y, r0[j].z), (r0[j].x, r0[j].y, r0[j].z), (r0[j + 1].x, r0[j + 1].y, r0[j + 1].z), (r0[j + 1].x, -r0[j + 1].y, r0[j + 1].z)], [(1, 0, 3, 2)], bottom if j < lo else hw(j), smooth=True)
        s.R = R_; return s

    def edge(s, t, inset=0.0, dz=0.0):
        q = s.p(t, 1); return Vector((q.x - (inset * .6 if t > .97 else 0), max(0.0, q.y - inset), q.z + dz))

    def x2t(s, x): return min(1, max(0, (x + s.L / 2) / s.L))

    def rubrail(s, mat, r=.03, dz=-.02, h2=None):
        P = [s.edge(t, 0, dz) for t in s.T]; s.h.sweep([(-r * .4, -r * 1.2), (r * .9, -r * .7), (r * .9, r * .7), (-r * .4, r * 1.2)], [(p.x, p.y, p.z) for p in P] + [(p.x, -p.y, p.z) for p in P[::-1][1:]], mat, up=(0, 0, 1)) if False else [s.h.tube([(p.x, p.y * g, p.z) for p in P], r, mat, 6) for g in (1, -1)]

    def deck(s, mat, t0=0., t1=1., inner=None, crown=.05, dz=0.0, m=6, lip=0.0):
        """Deck from t0 to t1; inner(t): half width that stays open (cockpit)."""
        T = [t0] + [t for t in s.T if t0 < t < t1] + [t1]; f = lambda t, y: s.edge(t).z + dz + crown * (1 - (y / max(.05, s.edge(t).y))**2)
        for g in (1, -1):
            V, F = [], []
            for t in T:
                e = s.edge(t); a = inner(t) if inner else 0; a = min(a, e.y)
                for i in range(m + 1): y = a + (e.y - a) * i / m; V.append((e.x, y * g, f(t, y)))
            for k in range(len(T) - 1):
                for i in range(m): q = (k * (m + 1) + i, (k + 1) * (m + 1) + i, (k + 1) * (m + 1) + i + 1, k * (m + 1) + i + 1); F.append(q if g > 0 else q[::-1])
            s.h.add(V, F, mat, smooth=True)
        if t0 == 0: e = s.edge(0); Y = [e.y * v for v in np.linspace(1, -1, 9)]; s.h.add([(e.x, e.y, e.z - .03), (e.x, -e.y, e.z - .03)] + [(e.x, y, f(0, y)) for y in Y[::-1]], [tuple(range(11))], mat)      # closes the crown above the transom
        s.f = f; return f

    def half(s, x, z):
        """Half breadth of the hull at a place and height."""
        def at(t):
            a, b = 0., 1.
            for _ in range(18): m = (a + b) / 2; a, b = (m, b) if s.p(t, m).z < z else (a, m)
            return s.p(t, (a + b) / 2)
        a, b = 0., 1.
        for _ in range(18): m = (a + b) / 2; a, b = (m, b) if at(m).x < x else (a, m)
        return at((a + b) / 2).y

    def bottom(s, x):
        """Height of the keel or stem line at x."""
        q = (lambda t: s.p(t, 0)) if x < s.p(1, 0).x else (lambda u: s.p(1, u)); a, b = 0., 1.
        for _ in range(20): m = (a + b) / 2; a, b = (m, b) if q(m).x < x else (a, m)
        return q((a + b) / 2).z

    def label(s, txt, x, u, hgt, mat, sides=(1, -1), depth=.03, out=.012):
        """Letters on the side of the hull, following its slope; x: middle, u: height on the skin 0..1."""
        t = s.x2t(x)
        for g in sides:
            a, b, c, d = s.p(t - .03, u), s.p(t + .03, u), s.p(t, u - .05), s.p(t, u + .05); T, U = (b - a).normalized(), (d - c).normalized(); n = U.cross(T); n = n if n.y > 0 else -n; m = s.p(t, u) + n * (out - depth)
            with s.h.frame((m.x, m.y * g, m.z), (n.x, n.y * g, n.z), up=(U.x, U.y * g, U.z)): s.h.text(txt, hgt, (0, 0, -hgt / 2), mat, depth)

    def rail(s, t0, t1, hgt, mat, r=.013, inset=.08, n=8, mid=(.5,), both=True, stand=True, dz=.0, open_=False, top=.0):
        """Tubular rail along the deck edge."""
        for g in (1, -1) if both else (1,):
            T = np.linspace(t0, t1, max(n * 3, 6)); P = [s.edge(t, inset, dz) for t in T]; h = s.h
            h.tube([(p.x, p.y * g, p.z + hgt + top * k / len(P)) for k, p in enumerate(P)], r, mat, 7)
            for q in mid: h.tube([(p.x, p.y * g, p.z + hgt * q) for p in P], r * .5, mat, 5)
            if stand:
                for t in np.linspace(t0, t1, n): p = s.edge(t, inset, dz); h.tube([(p.x, p.y * g, p.z), (p.x, p.y * g, p.z + hgt)], r * .9, mat, 6); h.cyl(r * 2.2, .02, (p.x, p.y * g, p.z), mat, 8)


def loft(h, rings, mats, closed=True, cap=None, capmat=None, smooth=True):
    """Skin over rings of equal point count (counter-clockwise from above, from below to above). mats: one per gap or a single name."""
    n = len(rings[0])
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        m = mats if isinstance(mats, str) else mats[k]
        if m: h.add(list(a) + list(b), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n if closed else n - 1)], m, smooth=smooth)
    if cap: h.add(rings[-1], [tuple(range(n))], capmat or (mats if isinstance(mats, str) else mats[-1]), smooth=smooth)


def plan(xa, xb, w, z, nose=1.0, taper=.9, ra=.15, n=10, ma=3):
    """Outline of a deckhouse: square stern end with radius ra, sides narrowing to taper * w, round front of length nose."""
    P = []; f = w * taper
    for i in range(ma + 1): a = math.pi + math.pi / 2 * i / ma; P.append((xa + ra + ra * math.cos(a), -w + ra + ra * math.sin(a)))      # right rear corner
    for i in range(1, 4): t = i / 4; P.append((xa + ra + (xb - nose - xa - ra) * t, -(w + (f - w) * t)))
    for i in range(n + 1): a = -math.pi / 2 + math.pi * i / n; P.append((xb - nose + nose * math.cos(a), f * math.sin(a) if abs(a) > 1e9 else f * (abs(math.sin(a))**.8) * (1 if a > 0 else -1)))
    for i in range(3, 0, -1): t = i / 4; P.append((xa + ra + (xb - nose - xa - ra) * t, (w + (f - w) * t)))
    for i in range(ma + 1): a = math.pi / 2 + math.pi / 2 * i / ma; P.append((xa + ra + ra * math.cos(a), w - ra + ra * math.sin(a)))
    zf = z if callable(z) else (lambda x: z); return [(x, y, zf(x)) for x, y in P]


def cleat(h, x, y, z, yaw=0, mat="Trim_Chrome", s=1.0):
    with h.at((x, y, z), yaw, scale=s): h.box((.05, .03, .04), (-.035, 0, .02), mat); h.box((.05, .03, .04), (.035, 0, .02), mat); h.tube([(-.11, 0, .055), (-.05, 0, .045), (.05, 0, .045), (.11, 0, .055)], .013, mat, 6)


def fender(h, x, y, z, top, mat="Porcelain", r=.10, L=.55):
    h.lathe([(0, z), (r * .5, z + .01), (r, z + .09), (r, z + L - .09), (r * .5, z + L), (.03, z + L + .05), (0, z + L + .06)], (x, y, 0), mat, 12); h.tube([(x, y, z + L + .04), (x, y * .985, top)], .007, "Rope", 4)


def wheel(h, x, y, z, r, mat, tilt=0, spokes=5):
    """Steering wheel, axis along +X, tilted."""
    with h.at((x, y, z), 0, tilt): h.tube([(0, r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 6.283, 25)[:-1]], .014, mat, 6, closed=True); [h.tube([(-.02, 0, 0), (0, r * math.cos(a), r * math.sin(a))], .008, mat, 5) for a in np.linspace(0, 6.283, spokes + 1)[:-1] + 1.57]; h.cyl(.035, .05, (0, 0, 0), mat, 12, axis="x")


def outboard(h, x, z, y=0, s=1.0, body="Porcelain", dark="Metal_Dark"):
    """Outboard engine on the transom at x; z = top of the transom."""
    with h.at((x, y, z), 180, scale=s):                                            # local +X points aft
        rr = lambda x0, x1, w, zz, r: [(a, b, zz) for a, b in rounded_rect(x0, x1, -w, w, r, 4)]
        loft(h, [rr(.0, .52, .17, .05, .07), rr(-.03, .58, .20, .14, .08), rr(-.04, .60, .205, .38, .09), rr(.0, .56, .19, .52, .09), rr(.08, .46, .13, .59, .08)], [dark, body, body, body], cap=True); h.box((.42, .42, .03), (.27, 0, .30), dark, bevel=.01)
        h.box((.26, .24, .22), (.04, 0, -.05), dark, bevel=.02); loft(h, [rr(.12, .46, .07, -.62, .05), rr(.08, .48, .10, .06, .06)], body); h.box((.62, .24, .025), (.36, 0, -.60), body, bevel=.008); loft(h, [rr(.18, .44, .035, -1.02, .03), rr(.12, .48, .06, -.60, .04)], body)
        h.lathe([(0, 0), (.05, .06), (.075, .2), (.07, .42), (.045, .55), (0, .57)], (0, 0, 0), body, 10) if False else h.tube([(.02, 0, -.98), (.10, 0, -.98), (.5, 0, -.98)], .065, body, 10); h.lathe([(0, 0), (.06, .02)], (0, 0, 0), body, 3) if False else None
        h.add([(.20, 0, -1.02), (.44, 0, -1.02), (.40, 0, -1.26), (.30, 0, -1.24)], [(0, 1, 2, 3), (3, 2, 1, 0)], body)
        for i in range(3):
            a = i * 2.094; c, q = math.cos(a), math.sin(a); V = [(.52, .03 * c - .02 * q, -.98 + .03 * q + .02 * c), (.50, .19 * c - .07 * q, -.98 + .19 * q + .07 * c), (.55, .20 * c + .06 * q, -.98 + .20 * q - .06 * c), (.56, .03 * c + .02 * q, -.98 + .03 * q - .02 * c)]; h.twoside(V, [(0, 1, 2, 3)], dark, .006)


def line(h, a, b, r=.005, mat="Trim_Chrome"): h.tube([a, b], r, mat, 4)


def boat_sail():
    h = Home("boat_sail", "props", False); h.collision = "mesh"; h.ground = (.05, .16, .19); W, K, C, D, TK = "Gelcoat_White", "Antifoul_Red", "Trim_Chrome", "Metal_Dark", "Wood_Teak"; h.alias = {"Metal_Dark": "Trim_Black", "Wood_Teak": "Timber_Teak"}; CV = "Fabric_Blue"
    b = lambda t: (.80 + .20 * math.sin(math.pi * min(1, t / .42) / 2)) if t < .42 else max(0.0, 1 - ((t - .42) / .58)**2.3); zs = lambda t: .92 + .34 * max(0, (t - .3) / .7)**2 + .02 * (1 - t); zk = lambda t: -.42 + .34 * (1 - t)**3 + .40 * t**5
    H = Hull(h, 9.0, 3.0, b, zs, zk, "round", .13, -.30); H.build(K, W, "Gelcoat_Navy", "Gelcoat_Navy", .02, .07, .13, 5, 8, transom=W); H.rubrail(TK, .022, -.005)
    x_a, x_b, cw = -3.95, -.55, .60; ta, tb = H.x2t(x_a), H.x2t(x_b); inner = lambda t: cw if ta <= t <= tb else 0
    H.deck(W, 0, ta); H.deck(W, ta, tb, lambda t: cw); H.deck(W, tb, 1); f = lambda x, y: H.f(H.x2t(x), y)
    # cockpit well with teak seats and grating, wheel, instruments
    zf = .42; zz = f(-2, cw); P = [(x_b, -cw), (x_b, cw), (x_a, cw), (x_a, -cw)]
    for a, q in zip(P, P[1:] + P[:1]): h.quad((*q, zf), (*a, zf), (*a, zz + .03), (*q, zz + .03), W)
    h.quad((x_a, -cw, zf), (x_b, -cw, zf), (x_b, cw, zf), (x_a, cw, zf), W); [h.box((x_b - x_a - .15, .055, .02), ((x_a + x_b) / 2, -.27 + i * .068, zf + .015), TK) for i in range(9)]
    for g in (1, -1):
        h.box((x_b - x_a - 1.0, .32, .36), (x_b - (x_b - x_a - 1.0) / 2 - .02, g * (cw - .16), zf + .18), W); [h.box((x_b - x_a - 1.04, .055, .018), (x_b - (x_b - x_a - 1.0) / 2 - .02, g * (cw - .05 - i * .062), zf + .372), TK) for i in range(5)]
        h.sweep([(-.06, 0), (.06, 0), (.035, .18), (-.035, .18)], [(x_a + .1, g * (cw + .10), f(x_a + .1, cw) - .02), (-2, g * (cw + .10), f(-2, cw) - .02), (x_b + .02, g * (cw + .10), f(x_b, cw) - .02)], W); h.box((x_b - x_a - .3, .05, .018), ((x_a + x_b) / 2, g * (cw + .10), f(-2, cw) + .17), TK)
        for x in (-1.15, -2.15): h.lathe([(.07, 0), (.06, .03), (.05, .07), (.066, .12), (.05, .135), (0, .14)], (x, g * (cw + .13), f(x, cw) + .15), C, 14); h.box((.22, .03, .015), (x - .06, g * (cw + .13), f(x, cw) + .30), C)
    h.box((.22, .26, .62), (-2.95, 0, zf + .32), W, bevel=.03); h.box((.16, .34, .16), (-2.98, 0, zf + .70), D, bevel=.03); wheel(h, -3.16, 0, zf + .62, .44, C, -8, 6); h.lathe([(.07, 0), (.08, .03), (.05, .09), (0, .10)], (-2.95, 0, zf + .78), D, 12); h.tube([(-2.84, -.17, zf + .1), (-2.84, -.17, zf + .92), (-2.84, .17, zf + .92), (-2.84, .17, zf + .1)], .014, C, 6)
    h.box((.55, 1.5, .10), (x_a + .02, 0, f(x_a, .3) + .08), TK, bevel=.02) if False else None
    # coachroof: lofted, long dark windows, hatches, grab rails, companionway with sprayhood
    R_ = []
    for z, xa, xf, w, no in ((0, x_b, 2.95, .98, 1.0), (.16, x_b, 2.72, .95, .95), (.34, x_b, 2.05, .89, .75), (.41, x_b, 1.65, .78, .6)): R_.append([(x, y, max(f(x, min(abs(y), .9)) - .02, 0) + z * (1 if x < 1.4 else max(.25, 1 - (x - 1.4) * .33))) for x, y, _ in plan(xa, xf, w, 0, no, .70, .06, 12)])
    loft(h, R_, W, cap=True)
    for g in (1, -1):
        A = [(-.30, .20), (1.20, .20), (1.62, .17), (1.35, .33), (-.18, .33)]; yy = lambda x, z: (.955 - (.27 * max(0, (x - x_b) / 3.0)) - (z - .16) * .33); V = [(x, g * (yy(x, z) + .012), f(x, .8) - .02 + z * (1 if x < 1.4 else .92)) for x, z in A]; h.poly(V if g < 0 else V[::-1], "Glass_Yacht")
        h.tube([(-.3, g * .66, f(0, .6) + .40), (-.25, g * .66, f(0, .6) + .47), (1.1, g * .55, f(1, .6) + .46), (1.15, g * .55, f(1, .6) + .39)], .014, TK, 6)
    for x, s in ((.95, .46), (3.05, .50)): z = f(x, 0) + (.40 if x < 2 else .0); h.box((s, s, .05), (x, 0, z), W, bevel=.012); h.box((s - .07, s - .07, .02), (x, 0, z + .03), "Glass_Yacht", bevel=.006)
    h.box((.03, .56, .62), (x_b - .02, 0, zf + .55), D); [h.box((.03, .5, .13), (x_b - .04, 0, zf + .28 + i * .14), TK) for i in range(2)]; h.box((.75, .66, .04), (-.12, 0, f(-.1, 0) + .42), TK, bevel=.01)
    a = np.linspace(-1, 1, 9); hood = lambda x, w, z, q: [(x + q * (1 - abs(v)**2.5), v * w, z(v)) for v in a]; z0 = f(-.3, .6); rg = [hood(.10, .80, lambda v: z0 + .30 + .10 * (1 - abs(v)**3), .18), hood(-.25, .84, lambda v: z0 + .15 + .60 * (1 - abs(v)**4), .05), hood(-.75, .86, lambda v: z0 + .15 + .66 * (1 - abs(v)**4), 0)]; h.twoside([p for r_ in rg for p in r_], [(9 * k + i, 9 * k + i + 1, 9 * k + i + 10, 9 * k + i + 9) for k in range(2) for i in range(8)], CV, .012); v_ = [(p[0] + .012, p[1] * .55, p[2]) for p in rg[0]]
    # mast, boom with the sail under a blue cover, spreaders, rigging, furled genoa
    mx, mt = 1.25, 11.6; mz = f(mx, 0) + .38; h.sweep([(.055 * math.cos(q), .085 * math.sin(q)) for q in np.linspace(0, 6.283, 13)[:-1]], [(mx, 0, mz), (mx, 0, mt)], "Trim_Aluminium", up=(0, 1, 0), smooth=True); bz = mz + .95; h.box((.3, .22, .04), (mx, 0, mz + .02), C, bevel=.01)
    h.tube([(mx - .1, 0, bz), (-2.95, 0, bz + .10)], .06, "Trim_Aluminium", 10); Q = [(mx - .16, .13, .30), (0, .15, .27), (-1.2, .14, .23), (-2.2, .11, .17), (-2.85, .06, .09)]; rg = []
    for x, w, hh in Q: z = bz + .02 + (mx - x) * .024; rg.append([(x, -w * .55, z - .02), (x, -w, z + hh * .35), (x, -w * .75, z + hh * .8), (x, 0, z + hh * 1.12), (x, w * .75, z + hh * .8), (x, w, z + hh * .35), (x, w * .55, z - .02)])
    loft(h, rg, CV, closed=True); h.poly(rg[0][::-1], CV); h.poly(rg[-1], CV); [h.tube([(x, -.13, bz + .06 + (mx - x) * .024), (x, 0, bz - .08 + (mx - x) * .024), (x, .13, bz + .06 + (mx - x) * .024)], .008, W, 4) for x in (.6, -.3, -1.2, -2.1)]
    for z, w in ((5.4, .85), (8.7, .62)):
        for g in (1, -1): h.tube([(mx, 0, z), (mx - .12, g * w, z + .07)], .022, "Trim_Aluminium", 6)
    bow, st = H.edge(1), H.edge(0)
    for g in (1, -1): e = H.edge(H.x2t(mx - .15), .10); q = (e.x, e.y * g, e.z + .05); line(h, q, (mx - .12, g * .85, 5.47)); line(h, (mx - .12, g * .85, 5.47), (mx - .12, g * .62, 8.77)); line(h, (mx - .12, g * .62, 8.77), (mx, 0, mt - .1)); line(h, (q[0] - .35, q[1], q[2]), (mx, 0, 5.4)); h.box((.10, .02, .14), (q[0], q[1], q[2]), C); line(h, (st.x + .12, g * .75, st.z + .06), (mx - 3.4, 0, 6.2), .004)
    line(h, (mx - 3.4, 0, 6.2), (mx, 0, mt)); top = Vector((mx + .08, 0, mt - .4)); q0 = Vector((bow.x - .16, 0, bow.z + .16)); line(h, q0, top); h.sweep([(.05 * math.cos(q), .05 * math.sin(q)) for q in np.linspace(0, 6.283, 9)[:-1]], [q0 + (top - q0) * .04, q0 + (top - q0) * .10, q0 + (top - q0) * .35, q0 + (top - q0) * .9], CV, smooth=True); h.cyl(.09, .10, q0 + (top - q0) * .025, D, 12)
    h.box((.10, .10, .06), (mx, 0, mt + .02), D); line(h, (mx, -.03, mt), (mx, -.03, mt + .9), .005, W); h.tube([(mx, .04, mt), (mx + .25, .04, mt + .2)], .005, D, 4); h.lathe([(0, 0), (.035, .01), (.035, .07), (0, .08)], (mx, .06, mt + .04), "Lamp_Warm", 8); h.tube([(-2.95, .02, bz + .08), (-2.7, 0, zf + .9)], .009, "Rope", 4)
    # rails, lifelines, pulpit, pushpit with solar panel, anchor, fenders, ropes, ladder, rudder and keel
    H.rail(.16, .88, .60, C, .009, .09, 8, (.5,)); e = [H.edge(t, .08) for t in (.88, .94, .985)]; loop = [(p.x, p.y, p.z + .62) for p in e] + [(bow.x - .02, 0, bow.z + .66)] + [(p.x, -p.y, p.z + .62) for p in e[::-1]]; h.tube(loop, .014, C, 7); [h.tube([(p.x, g * p.y, p.z), (p.x, g * p.y, p.z + .62)], .012, C, 6) for p in e for g in (1, -1)]
    s0, s1 = H.edge(.02, .10), H.edge(.16, .09); h.tube([(s1.x, s1.y, s1.z + .6), (s0.x, s0.y, s0.z + .66), (s0.x, -s0.y, s0.z + .66), (s1.x, -s1.y, s1.z + .6)], .014, C, 7); h.tube([(s0.x, s0.y, s0.z + .33), (s0.x, -s0.y, s0.z + .33)], .009, C, 6); [h.tube([(s0.x, g * y, s0.z), (s0.x, g * y, s0.z + .66)], .012, C, 6) for y in (s0.y, .35) for g in (1, -1)]
    h.box((.55, .95, .025), (s0.x + .05, 0, s0.z + .72), "Glass_Yacht", bevel=.005); h.ring(s0.x - .05, .82, s0.z + .36, 180, .24, ("Fabric_White", CV)); h.tube([(st.x + .02, -.9, st.z), (st.x + .02, -.9, st.z + 1.35)], .012, TK, 6); h.twoside([(st.x + .02, -.9, st.z + .85), (st.x + .02, -.9, st.z + 1.3), (st.x - .28, -.93, st.z + 1.22), (st.x - .55, -.88, st.z + 1.20), (st.x - .54, -.86, st.z + .80), (st.x - .28, -.95, st.z + .78)], [(0, 1, 2, 5), (5, 2, 3, 4)], "Antifoul_Red", .004)
    for g in (1, -1): cleat(h, 3.75, g * .42, f(3.75, .42), 10 * g, C); cleat(h, -4.05, g * .98, f(-4.05, .98), 0, C); cleat(h, 0, g * 1.33, f(0, 1.33), 0, C)
    h.box((.55, .14, .05), (bow.x - .22, 0, bow.z + .03), C, bevel=.01); h.tube([(bow.x - .45, 0, bow.z + .09), (bow.x + .08, 0, bow.z + .05), (bow.x + .13, 0, bow.z - .12)], .02, C, 6); h.twoside([(bow.x + .10, -.16, bow.z - .05), (bow.x + .16, 0, bow.z - .22), (bow.x + .10, .16, bow.z - .05), (bow.x + .13, 0, bow.z - .10)], [(0, 1, 3), (1, 2, 3)], C, .01)
    for x in (-1.6, .2, 1.8): e = H.edge(H.x2t(x)); fender(h, x, e.y + .09, .18, e.z + .04)
    h.tube([(2.85 + .13 * math.cos(q) * (1 + q * .02), -.92 + .13 * math.sin(q) * (1 + q * .02), f(2.85, .9) + .02 + q * .003) for q in np.linspace(0, 19, 40)], .011, "Rope", 5)
    h.add([(-.35, .06, -.35), (.95, .06, -.35), (.75, .07, -1.45), (-.15, .07, -1.45), (-.35, -.06, -.35), (.95, -.06, -.35), (.75, -.07, -1.45), (-.15, -.07, -1.45), (1.05, 0, -.3), (.85, 0, -1.45), (-.55, 0, -.3), (-.3, 0, -1.45)], [(0, 1, 2, 3), (5, 4, 7, 6), (1, 8, 9, 2), (8, 5, 6, 9), (10, 0, 3, 11), (4, 10, 11, 7)], K); h.tube([(-.4, 0, -1.55), (.0, 0, -1.55), (1.0, 0, -1.55)], .14, K, 10)
    h.add([(-4.0, .03, .1), (-3.65, .03, 0), (-3.7, .02, -1.15), (-3.95, .02, -1.15), (-4.0, -.03, .1), (-3.65, -.03, 0), (-3.7, -.02, -1.15), (-3.95, -.02, -1.15)], [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)], K)
    h.tube([(st.x + .0, .35, st.z - .02), (st.x - .05, .35, .25), (st.x - .05, .65, .25), (st.x + .0, .65, st.z - .02)], .012, C, 6); h.text("MARISOL", .15, (H.p(0, .72).x - .015, 0, .56), "Gelcoat_Navy", .012, 180)
    h.point("seat_1", -2.0, .45, zf + .38, -90); h.point("helm", -3.5, 0, zf, 0); h.point("board", -1.5, 1.4, f(-1.5, 1.35), 90); h.light("point", (-.9, 0, 1.75), 160, "ffc98a", 3)
    V = [("side", (4.5, -13, 3.2), (0, 0, 3.2), 24), ("low", (8.2, -5.5, 1.5), (.3, 0, 1.2), 26), ("aft", (-8.0, 4.0, 2.9), (0, 0, 1.0), 30), ("cock", (-4.9, 1.3, 2.5), (-1.2, -.1, 1.0), 20)]; h.finish(views=V, person=[(-1.2, -1.1, .93)])


def boat_speed():
    h = Home("boat_speed", "props", False); h.collision = "mesh"; h.ground = (.05, .16, .19); W, R1, C, D = "Gelcoat_White", "Gelcoat_Red", "Trim_Chrome", "Metal_Dark"; h.alias = {"Trim_Black": D, "Trim_Grey": D}
    b = lambda t: .90 + .10 * math.sin(math.pi * min(1, t / .45) / 2) if t < .45 else max(0., 1 - ((t - .45) / .55)**2.7); zs = lambda t: .72 + .26 * max(0, (t - .15) / .85)**1.6; zk = lambda t: -.32 + .03 * t + .42 * max(0, (t - .62) / .38)**2.2
    H = Hull(h, 6.0, 2.35, b, zs, zk, "vee", .19, .12, .32, 44, .30, .9); H.build(W, W, "Gelcoat_White", None, .02, .04, .10, 5, 8)
    for g in (1, -1):                                                            # colour wedge and spray rails on the side
        T = np.linspace(.0, .93, 40); V = []; q = 7
        for t in T: u0 = .62 - .10 * t; u1 = .90 - .02 * t; u0 = min(u1 - .02, u0 + max(0, t - .55) * .75); V += [(p.x, (p.y + .008) * g, p.z) for p in (H.p(t, u0 + (u1 - u0) * k / (q - 1)) for k in range(q))]
        F = [(q * i + k, q * i + k + 1, q * i + q + k + 1, q * i + q + k) for i in range(39) for k in range(q - 1)]; h.add(V, F if g > 0 else [f[::-1] for f in F], R1, smooth=True); P = [H.p(t, .32) for t in np.linspace(0, .9, 26)]; h.tube([(p.x, (p.y + .008) * g, p.z) for p in P], .017, W, 5)
        for q in (.16,): P = [H.p(t, q) for t in np.linspace(0, .75, 20)]; h.tube([(p.x, (p.y + .004) * g, p.z) for p in P], .012, W, 5)
    H.rubrail(D, .026, -.02); x_a, x_b = -2.35, .55; ta, tb = H.x2t(x_a), H.x2t(x_b); cw = lambda t: max(.1, H.edge(t).y - .20); bx0, bx1 = .95, 2.0; t0, t1 = H.x2t(bx0), H.x2t(bx1); bw = lambda t: max(.08, H.edge(t).y - .26 - .1 * (t - t0))
    H.deck(W, 0, ta, crown=.02); H.deck(W, ta, tb, cw, crown=.02, m=3); H.deck(W, tb, t0, crown=.02); H.deck(W, t0, t1, bw, crown=.02, m=3); H.deck(W, t1, 1, crown=.02); f = lambda x, y=0: H.f(H.x2t(x), y); zf = .10

    def well(x0, x1, w, z, m=10):                                               # liner of an open cockpit
        T = np.linspace(H.x2t(x0), H.x2t(x1), m); zl = {t: max(z, H.bottom(H.edge(t).x) + .10) for t in T}; lw = {t: max(.03, min(w(t), H.half(H.edge(t).x, zl[t]) - .05)) for t in T}; wf = lambda t: lw[t]
        for g in (1, -1): V = [q for t in T for q in ((H.edge(t).x, g * wf(t), zl[t]), (H.edge(t).x, g * w(t), H.f(t, w(t))))]; h.add(V, [((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if g > 0 else (2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i)) for i in range(m - 1)], W, smooth=True)
        for t, s in ((T[0], 1), (T[-1], -1)): e = H.edge(t).x; q = [(e, -wf(t), zl[t]), (e, wf(t), zl[t]), (e, w(t), H.f(t, w(t))), (e, -w(t), H.f(t, w(t)))]; h.poly(q if s > 0 else q[::-1], W); h.add([(e, -w(t), H.f(t, w(t))), (e, w(t), H.f(t, w(t)))] + [(e, w(t) * v, H.f(t, w(t) * v)) for v in (.66, .33, 0, -.33, -.66)], [tuple(range(7))] if s > 0 else [tuple(range(7))[::-1]], W)
        V = [q for t in T for q in ((H.edge(t).x, -wf(t), zl[t]), (H.edge(t).x, wf(t), zl[t]))]; h.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m - 1)], "Fabric_Dark" if False else "Wood_Teak")
    well(x_a, x_b, cw, zf); well(bx0, bx1, bw, zf + .12)
    LW = "Leather_White"
    def seat(x, y, z, w=.52, back=.52, dep=.48, m=LW, yaw=0):
        with h.at((x, y, z), yaw): h.box((dep, w, .14), (0, 0, .07), m, bevel=.05); h.box((.12, w, back), (-dep / 2 + .02, 0, back / 2 + .08), m, bevel=.05); h.box((.13, w * .5, back * .8), (-dep / 2 + .03, 0, back / 2 + .1), R1, bevel=.045); [h.box((dep * .8, .05, .02), (0, s * w * .3, .142), R1, bevel=.008) for s in (1, -1)]
    for y in (-.48, .48): h.cyl(.05, .30, (-.55, y, zf), C, 10); h.cyl(.16, .03, (-.55, y, zf), D, 14); seat(-.55, y, zf + .30)
    h.box((.55, 1.8, .38), (-1.98, 0, zf + .19), W, bevel=.03); h.box((.50, 1.72, .14), (-1.94, 0, zf + .44), LW, bevel=.05); h.box((.14, 1.72, .46), (-2.22, 0, zf + .68), LW, bevel=.05); [h.box((.15, .32, .40), (-2.215, y, zf + .69), R1, bevel=.045) for y in (-.55, 0, .55)]
    for g in (1, -1): w = lambda x: min(bw(H.x2t(x)), H.half(x, zf + .5) - .05); V = [(bx0 + .02, g * w(bx0), zf + .50), (bx1 - .02, g * w(bx1), zf + .50), (bx1 - .02, g * max(.03, w(bx1) - .30), zf + .50), (bx0 + .02, g * (w(bx0) - .40), zf + .50)]; h.poly(V if g < 0 else V[::-1], LW); q = [(p[0], g * max(.02, min(abs(p[1]), H.half(p[0], max(zf + .12, H.bottom(p[0]) + .10)) - .05)), max(zf + .12, H.bottom(p[0]) + .10)) for p in V]; h.quad(*( (q[3], q[2], V[2], V[3]) if g > 0 else (q[2], q[3], V[3], V[2])), LW)
    # dashboards, wheel, windscreen with frame, tower, engine
    for y in (-.62, .62): h.box((.34, .74, .34), (.52, y, f(.4) - .08), W, bevel=.05); h.add([(.36, y - .33, f(.4) - .02), (.36, y + .33, f(.4) - .02), (.50, y + .30, f(.4) + .13), (.50, y - .30, f(.4) + .13)], [(1, 0, 3, 2)], D)
    wheel(h, .22, -.60, f(.4) + .0, .18, D, 20, 3); [h.cyl(.04, .02, (.375, -.80 + i * .10, f(.4) + .05), C, 12, axis="x") for i in range(4)]; h.box((.03, .24, .14), (.40, .60, f(.4) + .07), "Screen_Blue"); h.tube([(-.05, -.98, zf + .5), (.05, -.98, zf + .62)], .014, C, 6)
    W0 = [(.62 + .42 * (1 - (abs(v))**2.4), v * .98) for v in np.linspace(-1, 1, 13)]; B0 = [(-.10, -1.04)] + W0 + [(-.10, 1.04)]; lo = [(x, y, f(x, y) + .02) for x, y in B0]; hi = [(x - .26 if 0 < i < 14 else x - .05, y * .93, f(x, y) + (.40 if 0 < i < 14 else .10)) for i, (x, y) in enumerate(B0)]; h.twoside(lo + hi, [(i, i + 1, 16 + i - 1 + 0, 15 + i) for i in range(14)], "Glass_Clear", .005); h.tube(hi, .014, C, 6); h.tube(lo, .012, C, 6); [h.tube([lo[i], hi[i]], .012, C, 6) for i in (1, 5, 9, 13)]
    TW = [[(-.95, g * 1.10, f(-.95, 1.0)), (-1.15, g * 1.08, 1.6), (-1.45, g * .95, 2.18), (-1.5, g * .8, 2.27), (-1.5, 0, 2.29)] for g in (1, -1)]; [h.tube(q, .025, D, 8) for q in TW]; [h.tube([(-1.65, g * 1.06, f(-1.65, 1.0)), (-1.5, g * 1.06, 1.5), (-1.45, g * .95, 2.18)], .022, D, 8) for g in (1, -1)]
    q = [(-.35, -.85, 2.24), (-1.75, -.85, 2.30), (-1.75, .85, 2.30), (-.35, .85, 2.24)]; h.twoside(q[::-1], [(0, 1, 2, 3)], "Fabric_Red", .02); h.tube(q, .018, D, 6, closed=True); [h.tube([(-1.35, g * .9, 2.16), (-.42, g * .84, 2.24)], .015, D, 6) for g in (1, -1)]
    outboard(h, -2.98, .72, 0, 1.15, "Porcelain" if False else D, D); h.box((.30, .62, .012), (-3.08, .75, .16), "Wood_Teak") if False else None; [h.box((.38, .55, .03), (-3.12, g * .72, .30), W, bevel=.01) for g in (1, -1)]; h.tube([(-3.28, .55, .30), (-3.30, .55, -.35), (-3.30, .85, -.35), (-3.28, .85, .30)], .012, C, 6)
    for g in (1, -1): cleat(h, 2.35, g * .45, f(2.35, .45), 25 * g, C, .8); cleat(h, -2.6, g * .85, f(-2.6, .85), 0, C, .8); h.tube([(H.edge(.86).x, g * (H.edge(.86).y - .1), H.edge(.86).z + .02), (H.edge(.9).x, g * (H.edge(.9).y - .09), H.edge(.9).z + .14), (H.edge(.965).x, g * (H.edge(.965).y - .05), H.edge(.965).z + .14), (H.edge(.98).x, g * .06, H.edge(.98).z + .03)], .011, C, 6)
    h.lathe([(0, 0), (.03, .01), (.03, .05), (0, .06)], (2.72, 0, f(2.72)), "Lamp_Warm", 8); h.tube([(-2.5, -.95, f(-2.5, .9)), (-2.5, -.95, 1.55)], .008, C, 5); h.lathe([(0, 0), (.03, .01), (.03, .06), (0, .07)], (-2.5, -.95, 1.55), "Lamp_Cool" if False else "Lamp_Warm", 8)
    for x in (-2.1, .4): e = H.edge(H.x2t(x)); fender(h, x, e.y + .08, .12, e.z + .02, "Porcelain", .08, .45)
    H.label("FLAMINGO 60", -1.0, .72, .15, W)
    h.point("driver", -.5, -.48, zf + .42, 0); h.point("seat_1", -.5, .48, zf + .42, 0); h.point("board", -1.6, 1.2, .74, 90)
    V = [("front", (6.8, -4.6, 2.2), (0, 0, .55), 32), ("aft", (-6.2, 3.8, 2.6), (0, 0, .5), 32), ("in", (-3.0, 1.2, 2.2), (.4, -.3, .5), 20), ("low", (5.2, 3.4, .7), (.5, 0, .6), 28)]; h.finish(views=V, person=[(-1.25, .1, zf)])


def boat_row():
    h = Home("boat_row", "props", False); h.collision = "mesh"; h.ground = (.05, .16, .19); O, I, TK = "Paint_Teal", "Paint_White", "Timber_Teak"
    b = lambda t: .72 + .28 * math.sin(math.pi * min(1, t / .5) / 2) if t < .5 else max(0., 1 - ((t - .5) / .5)**2.4); zs = lambda t: .40 + .22 * abs(t - .42)**1.7 * 2.0; zk = lambda t: -.10 + .09 * (1 - t)**4 + .22 * t**7; L = 3.6
    H = Hull(h, L, 1.38, b, zs, zk, "round", .12, .02, n=30); T = H.T; m = 7                              # lapped planks, outside and inside
    for g in (1, -1):
        for j in range(m):
            u0, u1 = j / m, (j + 1) / m
            for skin in (0, 1):
                V = []
                for t in T: a, c = H.p(t, u0), H.p(t, u1); o0, o1 = (.016, .003) if skin == 0 else (-.006, -.006); V += [(a.x, (a.y + o0 * (1 if t < .98 else .3)) * g, a.z - (.004 if skin == 0 else -.004)), (c.x, (c.y + o1) * g, c.z + (0 if skin == 0 else .004))]
                F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(T) - 1)]; F = F if (g > 0) == (skin == 0) else [f[::-1] for f in F]; h.add(V, F, (O if j < m - 1 else I) if skin == 0 else I, smooth=True)
            V = []
            for t in T: a = H.p(t, u0); V += [(a.x, (a.y + .001) * g, a.z), (a.x, (a.y + .016) * g, a.z - .004)]
            if j: F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(T) - 1)]; h.add(V, F if g > 0 else [f[::-1] for f in F], O)
        P = [H.edge(t) for t in T]; h.sweep([(-.028, -.035), (.022, -.035), (.022, .018), (-.028, .018)], [(p.x, p.y * g, p.z) for p in P], TK)
    q = [H.p(0, u) for u in np.linspace(0, 1, 9)]; V = [(p.x + .0, p.y, p.z) for p in q] + [(p.x, -p.y, p.z) for p in q[::-1]]; h.poly(V[::-1], TK) if False else (h.poly([(p[0] - .003, p[1], p[2]) for p in V][::-1], TK), h.poly([(p[0] + .02, p[1], p[2] + .004) for p in V], TK)); e = H.edge(0); h.box((.05, e.y * 2, .05), (e.x, 0, e.z), TK, bevel=.01)
    P = [H.p(t, 0) for t in np.linspace(.0, 1, 24)] + [H.p(1, u) for u in np.linspace(.2, 1, 6)]; h.sweep([(-.02, -.035), (.02, -.035), (.02, .02), (-.02, .02)], [(p.x + (.02 if i > 22 else 0), 0, p.z - .01) for i, p in enumerate(P)], TK)
    for x, w in ((-1.42, .30), (-.35, .24), (.62, .24)): y = min(H.half(x - w / 2, .26), H.half(x + w / 2, .26)) - .012; h.box((w, y * 2, .028), (x, 0, .27), TK, bevel=.006); [h.box((.03, .03, .28), (x, 0, .12), TK)]
    h.poly([(1.08, -H.half(1.08, .33) + .01, .34), (1.55, -H.half(1.55, .33) + .01, .34), (1.55, H.half(1.55, .33) - .01, .34), (1.08, H.half(1.08, .33) - .01, .34)], TK); h.box((.03, 2 * H.half(1.08, .33) - .02, .05), (1.08, 0, .32), TK)
    X = np.linspace(-1.68, 1.45, 14); h.add([q for x in X for q in ((x, -H.half(x, .045) + .004, .045), (x, H.half(x, .045) - .004, .045))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(13)], I)
    for i in range(12): x = -1.45 + i * .24; w = H.p(H.x2t(x), .5).y; h.tube([(H.p(H.x2t(x), u).x, H.p(H.x2t(x), u).y * g - .012 * g, H.p(H.x2t(x), u).z + .012) for g in (1, -1) for u in (np.linspace(.96, .02, 9) if g > 0 else np.linspace(.02, .96, 9))], .011, TK, 4)
    for y in (-.30, -.15, 0, .15, .30): h.box((2.1 if abs(y) < .2 else 1.5, .125, .016), (-.30, y, .060), TK, bevel=.004)
    for g in (1, -1):                                                             # oars and rowlocks
        e = H.edge(H.x2t(-.05)); h.cyl(.012, .07, (-.05, g * e.y, e.z + .015), "Metal_Grey", 6); h.tube([(-.05 + .035 * math.cos(a), g * e.y, e.z + .115 + .035 * math.sin(a)) for a in np.linspace(-3.9, .8, 9)], .008, "Metal_Grey", 5); q0, q1, qe = Vector((-1.42, g * .34, .315)), Vector((.70, g * .13, .33)), Vector((1.22, g * .085, .365)); h.tube([q0, q1], .021, TK, 8); h.tube([q0 - (q1 - q0).normalized() * .16, q0], .016, "Metal_Dark", 6); d = (qe - q1); o = Vector((0, 1, 0)); h.twoside([q1 - o * .02 + Vector((0, 0, .02)), q1 + d * .3 - o * .062 + Vector((0, 0, .02)), qe - o * .068, qe + o * .068, q1 + d * .3 + o * .062 + Vector((0, 0, .02)), q1 + o * .02 + Vector((0, 0, .02))], [(0, 1, 2, 3, 4, 5)], TK, .016)
    h.tube([(1.68, 0, H.edge(1).z), (1.55, .05, .36), (1.25, .10, .355)], .011, "Rope", 5); h.tube([(1.2 + .10 * math.cos(q) * (1 + q * .015), .08 + .10 * math.sin(q) * (1 + q * .015), .355 + q * .002) for q in np.linspace(0, 20, 44)], .011, "Rope", 5); h.crate(-.85, .0, 8, (.36, .26, .2), TK, .07); h.tube([(1.72 + .03 * math.cos(q), 0, H.edge(1).z - .10 + .03 * math.sin(q)) for q in np.linspace(0, 6.283, 9)[:-1]], .007, "Metal_Grey", 5, closed=True)
    H.label("PEPA", 1.0, .78, .11, I, depth=.012, out=.022)
    h.point("seat_1", -.35, 0, .28, 180); V = [("a", (3.2, -2.6, 1.7), (0, 0, .15), 32), ("b", (-3.2, 1.9, 1.5), (0, 0, .15), 32)]; h.finish(views=V, person=[(0, 1.3, 0)])


def boat_yacht():
    h = Home("boat_yacht", "props", False); h.collision = "mesh"; h.ground = (.05, .16, .19); W, N, C, D, G, TK, U_ = "Gelcoat_White", "Gelcoat_Navy", "Trim_Chrome", "Metal_Dark", "Glass_Yacht", "Timber_Teak", "Leather_White"; h.alias = {"Trim_Black": D, "Trim_Grey": D}
    b = lambda t: .93 + .07 * math.sin(math.pi * min(1, t / .5) / 2) if t < .5 else max(0., 1 - ((t - .5) / .5)**2.5); zs = lambda t: 1.42 + .90 * max(0, (t - .12) / .88)**1.35; zk = lambda t: -.72 + .02 * t + .95 * max(0, (t - .60) / .40)**2.3
    H = Hull(h, 14.9, 4.5, b, zs, zk, "vee", .20, .1, .30, 52, .30, 1.1); H.build("Antifoul_Blue", N, W, None, .04, .09, .14, 5, 10); H.rubrail(C, .03, -.03); H.rubrail(W, .045, -.10) if False else None
    # hull windows: long dark blades with chrome edge
    for g in (1, -1):
        for a, c, u0, u1 in ((.36, .60, .66, .80), (.64, .80, .70, .82)):
            T = np.linspace(a, c, 18); lo, hi = [], []
            for i, t in enumerate(T): q = i / 17; k = math.sin(math.pi * min(1, q * 6) / 2) * math.sin(math.pi * min(1, (1 - q) * 2.2) / 2); m = (u0 + u1) / 2; lo.append(H.p(t, m - (m - u0) * k)); hi.append(H.p(t, m + (u1 - m) * k))
            V = [(p.x, (p.y + .008) * g, p.z) for q in zip(lo, hi) for p in q]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(17)]; h.add(V, F if g > 0 else [f[::-1] for f in F], G, smooth=True); h.tube([(p.x, (p.y + .008) * g, p.z) for p in lo + hi[::-1]], .010, C, 5, closed=True)
        for x in (-3.4, -2.6): t = H.x2t(x); p = H.p(t, .74); h.lathe([(0, 0), (.13, .002), (.16, .012), (.16, 0)], (0, 0, 0), C, 3) if False else h.cyl(.15, .02, (x, g * (p.y + .004), p.z), C, 18, axis="y"); h.cyl(.115, .03, (x, g * (p.y + .004), p.z), G, 18, axis="y")
    # bulwark, main deck, aft cockpit sole of teak
    f = H.deck(W, 0, 1, crown=.05, dz=-.02); fx = lambda x, y=0: H.f(H.x2t(x), y); xq = -7.05
    for g in (1, -1): T = [t for t in H.T if .0 <= t <= .985]; P = [H.edge(t, .03) for t in T]; h.sweep([(-.04, -.03), (.04, -.03), (.03, .16), (-.03, .16)], [(p.x, p.y * g, p.z) for p in P], W, smooth=False)
    zd = 1.48; h.box((3.1, 3.7, .06), (-5.35, 0, zd), W); n = 27; [h.box((3.02, .125, .016), (-5.35, -1.76 + i * .1355, zd + .036), TK) for i in range(n)]
    # swim platform, steps, transom door, garage line, name
    pl = [(x, y) for x, y in rounded_rect(-8.35, -7.3, -2.0, 2.0, .3, 6, "bc")]; h.prism(pl, .32, .46, W, bevel=.03); [h.box((.98, .125, .014), (-7.83, -1.72 + i * .1355, .467), TK) for i in range(26)]
    for g in (1,):
        for i in range(4): h.box((.26, .72, .07), (-7.42 + i * .13, 1.35, .62 + i * .22), TK, bevel=.012)
        h.tube([(-7.45, .92, .5), (-7.45, .92, 1.35), (-7.0, .92, 2.2), (-6.9, .92, 1.5)], .018, C, 7)
    h.text("AURELIA", .26, (H.p(0, .7).x - .03, -.55, .82), W, .02, 180); h.text("SANTA VELA", .11, (H.p(0, .6).x - .03, -.55, .62), W, .012, 180); h.box((.02, 1.9, .03), (H.p(0, .5).x - .02, -.55, .50), "Screen_Blue")
    # aft sofa, table, side benches
    h.box((.75, 2.3, .42), (-6.65, -.45, zd + .23), W, bevel=.04); h.box((.70, 2.2, .14), (-6.60, -.45, zd + .50), U_, bevel=.05); h.box((.18, 2.2, .50), (-6.93, -.45, zd + .74), U_, bevel=.06); h.cyl(.06, .62, (-5.65, -.45, zd + .03), C, 12); h.box((.75, 1.3, .045), (-5.65, -.45, zd + .67), TK, bevel=.015); [h.box((.5, .5, .06), (-4.95, -.45 + s * .35, zd + .46), U_, bevel=.02) or h.tube([(-5.15, -.45 + s * .35 - .2, zd + .04), (-4.75, -.45 + s * .35 + .2, zd + .44)], .012, C, 5) or h.tube([(-4.75, -.45 + s * .35 - .2, zd + .04), (-5.15, -.45 + s * .35 + .2, zd + .44)], .012, C, 5) for s in (-1, 1)]
    # saloon: lofted deckhouse, dark window band, raked screen
    w0 = 1.72; zz = 1.40; L_ = [(zz, 3.55, 2.0, w0, .62), (2.02, 3.25, 2.1, w0 - .03, .62), (2.10, 3.10, 2.1, w0 - .06, .62), (3.02, 1.30, 1.7, w0 - .20, .66), (3.10, 1.25, 1.7, w0 - .20, .66), (3.32, 1.35, 1.7, w0 - .10, .68)]
    rg = [plan(-3.9, xf, w, (lambda z: (lambda x: z + (max(0, fx(x) - zz - .1) * .6 if z < 2.05 and False else 0)))(z), no, ta, .10, 16) for z, xf, no, w, ta in L_]; loft(h, rg, [W, W, G, W, W])
    P = rg[2]; Q = rg[3]; m = len(P)
    for i in (5, 7, 9, 11, 15, 19, 21, 23, 25): i = min(i, m - 1); a, c = Vector(P[i]), Vector(Q[i]); d = Vector((a.x + 1.0, a.y, 0)).normalized() * .012; h.beam(a + d, c + d, .05, .03, W, up=(d.x * 50, d.y * 50, .1))
    h.quad((-3.93, -1.2, zd + .05), (-3.93, 1.2, zd + .05), (-3.93, 1.2, 3.0), (-3.93, -1.2, 3.0), G); h.add([(-3.94, 1.2, zd + .05), (-3.94, -1.2, zd + .05), (-3.94, -1.2, 3.0), (-3.94, 1.2, 3.0)], [(0, 1, 2, 3)], G); [h.box((.05, .05, 1.5), (-3.96, y, zd + .78), C) for y in (-1.2, -.4, .4, 1.2)]; h.box((.06, 2.5, .06), (-3.96, 0, 3.0), C)
    # flybridge: deck over the cockpit on two arms, coaming, screen, helm, sofas, table, hard top with radar
    fb = lambda z, o: [(x, y, z) for x, y in rounded_rect(-6.55 - o * .3, 1.35 + o * .0, -1.72 - o, 1.72 + o, .5, 6)]; fr = lambda z, o, xf: [(min(x, xf - (abs(y) / 1.8)**2.5 * 1.1) if x > 0 else x, y, z) for x, y, _ in fb(z, o)]
    loft(h, [fr(3.26, -.12, 1.2), fr(3.32, .04, 1.55), fr(3.46, .08, 1.65), fr(3.50, .02, 1.6)], W, cap=True); h.poly(fr(3.26, -.12, 1.2)[::-1], W); [h.box((5.6, .125, .014), (-3.55, -1.42 + i * .1355, 3.507), TK) for i in range(22)]
    fc = [(p[0], p[1]) for p in fr(0, -.02, 1.55)]; seg = [p for p in fc if p[0] > -3.2]; i0 = max(range(len(fc)), key=lambda i: 0); right = sorted([p for p in seg if p[1] <= 0], key=lambda p: p[0]); left = sorted([p for p in seg if p[1] > 0], key=lambda p: -p[0]); path = [(-3.3, right[0][1])] + right + left + [(-3.3, left[-1][1])]; cl = []
    for p in path:
        if not cl or math.hypot(p[0] - cl[-1][0], p[1] - cl[-1][1]) > .04: cl.append(p)
    h.sweep([(-.10, 0), (.02, 0), (-.04, .42), (-.10, .42)], [(*p, 3.48) for p in cl], W, smooth=True)
    sc = [p for p in cl if p[0] > -.4]; h.twoside([(x - .02, y * .985, 3.88) for x, y in sc] + [(x - .30, y * .94, 4.28) for x, y in sc], [(i, i + 1, len(sc) + i + 1, len(sc) + i) for i in range(len(sc) - 1)], "Glass_Clear", .006); h.tube([(x - .30, y * .94, 4.29) for x, y in sc], .014, C, 6)
    T = [(-3.3, 1.66), (-6.2, 1.66), (-6.5, 1.35), (-6.5, .45)]; [h.railing([(x, y * g, 3.5) for x, y in (T if g > 0 else [(-3.3, 1.66), (-6.2, 1.66), (-6.5, 1.35), (-6.5, -.4)])], .72, C, "horizontal", r=.016) for g in (1, -1)]
    h.box((.55, 1.15, .75), (.05, -.70, 3.88), W, bevel=.06); h.add([(-.24, -1.2, 4.18), (-.24, -.2, 4.18), (.02, -.24, 4.34), (.02, -1.16, 4.34)], [(1, 0, 3, 2)], D); wheel(h, -.36, -.70, 4.12, .20, D, 25, 3); h.box((.02, .5, .20), (-.02, -.70, 4.36), "Screen_Blue"); [h.box((.5, .55, .14), (-1.0, y, 4.05), U_, bevel=.05) or h.box((.14, .55, .55), (-1.24, y, 4.33), U_, bevel=.05) or h.cyl(.06, .5, (-1.0, y, 3.5), C, 10) for y in (-.95, -.38)]
    h.box((2.0, .62, .36), (-2.3, 1.25, 3.68), W, bevel=.03); h.box((1.94, .58, .13), (-2.3, 1.23, 3.92), U_, bevel=.05); h.box((1.94, .14, .42), (-2.3, 1.50, 4.12), U_, bevel=.05); h.box((.62, 1.3, .36), (-.95 + .0, .75, 3.68), W, bevel=.03); h.box((.58, 1.2, .13), (-.95, .75, 3.92), U_, bevel=.05); h.cyl(.05, .6, (-2.2, .55, 3.5), C, 10); h.box((1.0, .62, .04), (-2.2, .55, 4.12), TK, bevel=.012); h.box((1.6, .6, .85), (-3.0, -1.15, 3.92), W, bevel=.03); h.box((1.66, .66, .04), (-3.0, -1.15, 4.36), D, bevel=.01)
    AR = [[(-3.1, g * 1.62, 3.5), (-3.7, g * 1.55, 4.7), (-3.9, g * 1.35, 5.42)] for g in (1, -1)]; [h.sweep([(-.05, -.24), (.05, -.24), (.05, .24), (-.05, .24)], q, W, up=(1, 0, .2)) for q in AR]; [h.tube([(.10, g * 1.42, 3.9), (-.15, g * 1.38, 5.42)], .03, W, 8) for g in (1, -1)]
    tp = lambda z, o: [(x, y, z) for x, y in rounded_rect(-4.6 + o, .55 - o, -1.6 + o, 1.6 - o, .45, 6)]; loft(h, [tp(5.40, .10), tp(5.44, 0), tp(5.52, 0), tp(5.58, .16)], W, cap=True); h.poly(tp(5.40, .10)[::-1], W); h.box((1.6, 1.2, .02), (-1.6, 0, 5.585), G, bevel=.006); [h.lathe([(0, 5.385), (.045, 5.39), (.05, 5.40)], (x, y, 0), "Lamp_Warm", 10) for x in (-3.6, -2.0, -.4) for y in (-.9, .9)]
    h.lathe([(.12, 0), (.10, .12), (.32, .16), (.33, .30), (.26, .37), (0, .40)], (-3.4, 0, 5.56), W, 20); h.box((.22, 1.25, .08), (-2.75, 0, 5.80), W, bevel=.03); h.cyl(.09, .2, (-2.75, 0, 5.56), W, 12); [h.tube([(-4.1, y, 5.55), (-4.35, y, 7.6)], .010, W, 5) for y in (-1.1, 1.1)]; h.tube([(-3.9, 0, 5.56), (-3.95, 0, 6.6)], .018, W, 6); h.lathe([(0, 0), (.04, .01), (.04, .08), (0, .09)], (-3.95, 0, 6.6), "Lamp_Warm", 8); h.lathe([(.16, 0), (.17, .05), (.12, .16), (0, .2)], (-4.1, .6, 5.56), W, 16)
    for g in (1, -1): h.sweep([(-.05, -.22), (.05, -.22), (.05, .22), (-.05, .22)], [(-6.3, g * 1.78, 1.5), (-5.6, g * 1.75, 2.5), (-5.0, g * 1.70, 3.3)], W, up=(1, 0, -.6))
    # stair from the cockpit to the flybridge
    for i in range(8): h.box((.26, .62, .04), (-4.35 - i * .235 + .0, 1.18, zd + .24 + i * .235), TK, bevel=.01)
    h.beam((-4.2, .85, zd + .1), (-6.05, .85, zd + 1.95), .04, .14, W); h.beam((-4.2, 1.51, zd + .1), (-6.05, 1.51, zd + 1.95), .04, .14, W); h.tube([(-4.2, .85, zd + .95), (-5.95, .85, zd + 2.75)], .016, C, 6)
    # foredeck: sun pad, hatches, windlass, anchor, rails, cleats, fenders, lamps, flag
    z = fx(4.1); h.box((1.9, 1.9, .18), (4.25, 0, z + .05), W, bevel=.05); [h.box((1.8, .58, .10), (4.25, y, z + .18), U_, bevel=.04) for y in (-.62, 0, .62)]; [h.box((.35, .5, .10), (3.5, y, z + .26), U_, bevel=.045) for y in (-.62, 0, .62)]; h.box((.55, .55, .05), (5.55, 0, fx(5.55) + .03), G, bevel=.012); h.box((.62, .62, .03), (5.55, 0, fx(5.55) + .015), C, bevel=.008)
    e = H.edge(1); h.lathe([(.10, 0), (.10, .10), (.06, .13), (.09, .2), (0, .22)], (6.45, 0, fx(6.45)), C, 14); h.box((.7, .22, .06), (7.05, 0, fx(7.05) + .05), C, bevel=.012); h.tube([(6.5, 0, fx(6.5) + .1), (7.2, 0, fx(7.2) + .10)], .014, C, 5); h.tube([(7.0, 0, e.z + .10), (e.x + .06, 0, e.z + .05), (e.x + .16, 0, e.z - .25)], .03, C, 7); h.twoside([(e.x + .10, -.24, e.z - .15), (e.x + .20, 0, e.z - .42), (e.x + .10, .24, e.z - .15), (e.x + .15, 0, e.z - .22)], [(0, 1, 3), (1, 2, 3)], C, .015)
    H.rail(.36, .985, .74, C, .016, .12, 12, (.35, .68), dz=.12); e2 = H.edge(.985, .12, .12); h.tube([(e2.x, e2.y, e2.z + .74), (e2.x + .10, 0, e2.z + .76), (e2.x, -e2.y, e2.z + .74)], .016, C, 7)
    for g in (1, -1):
        for x in (6.0, 1.0, -6.6): cleat(h, x, g * (H.edge(H.x2t(x)).y - .22), fx(x, H.edge(H.x2t(x)).y - .22) + .0, 0, C, 1.5)
        for x in (-4.2, -1.2, 1.8): q = H.edge(H.x2t(x)); fender(h, x, g * (q.y + .13), .35, q.z + .15, "Porcelain", .14, .75)
        h.lathe([(0, 0), (.035, .01), (.035, .06), (0, .07)], (6.9, g * .45, fx(6.9, .45) + .17), "Lamp_Warm", 8); h.box((.9, .02, .025), (-5.2, g * 1.66, 3.24), "Lamp_Warm")
    h.tube([(-7.15, -1.9, 1.5), (-7.45, -1.9, 2.5)], .014, TK, 6); h.twoside([(-7.28, -1.9, 2.0), (-7.44, -1.9, 2.48), (-7.80, -1.94, 2.30), (-8.15, -1.88, 2.18), (-8.0, -1.86, 1.72), (-7.64, -1.95, 1.82)], [(0, 1, 2, 5), (5, 2, 3, 4)], "Fabric_Red", .004)
    h.light("point", (-5.4, 0, 3.0), 420, "ffcf98", 6); h.light("point", (-2.0, 0, 5.1), 380, "ffcf98", 6); h.light("point", (-8.0, 0, .2), 220, "7fd8ff", 5)
    h.point("board", -7.8, .3, .47, 180); h.point("helm", -.9, -.7, 3.5, 0); h.point("seat_1", -6.55, -.45, zd + .57, 0); h.point("sun", 4.2, 0, fx(4.1) + .24, 180)
    V = [("side", (6, -17, 3.4), (0, 0, 2.4), 30), ("bow", (13.5, -8.5, 2.6), (0, 0, 2.0), 30), ("aft", (-13.5, 6.5, 4.2), (0, 0, 2.2), 30), ("cock", (-9.3, -2.2, 3.0), (-3.5, .3, 2.2), 20), ("fly", (-7.2, 2.6, 6.6), (-.8, -.3, 4.0), 22), ("top", (3, -9, 11), (0, 0, 2.5), 28)]; h.finish(views=V, person=[(-6.0, .75, zd + .04), (-3.4, 0, 3.51)])
