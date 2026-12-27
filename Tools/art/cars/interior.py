"""Seats, dash, steering wheel, console, door cards, belts, liner. Driver on the left (+Y in Blender)."""
from carkit import *
from coach import *


def pillow(size, loc=(0, 0, 0), mat="Car_Seat", rot=(0, 0, 0), hold=.38, levels=1, fn=None, n=(1, 1, 1)):
    return subbox(size, loc, mat, n, hold, rot, levels, fn)


def rbox2(w, h, r, seg=4):
    """Rounded rectangle outline round the origin."""
    return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [rad(a0 + 90 * i / seg) for i in range(seg + 1)]]


def panel2(poly, M, mat, depth=.004, r=.0015, uv=None):
    """Flat plate from a 2D outline (x right, y up, z out of the plate), placed with the matrix M."""
    P = A(poly, float); P = P if area2(P) > 0 else P[::-1]; m = len(P); I = offset(P, -r); I = I if len(I) == m else P * .97 + P.mean(0) * .03; V = np.vstack([np.c_[P, np.zeros(m) - depth], np.c_[P, np.zeros(m) - r], np.c_[I, np.zeros(m)]]); F = [(a * m + i, a * m + (i + 1) % m, (a + 1) * m + (i + 1) % m, (a + 1) * m + i) for a in range(2) for i in range(m)]
    g = smooth(V, F + [tuple(range(2 * m, 3 * m))], mat, 30)
    if uv: (u0, v0, u1, v1) = uv; lo, hi = P.min(0), P.max(0); idx = [i for f in g.F for i in f]; W = (V[idx][:, :2] - lo) / (hi - lo); g.U = [np.c_[u0 + W[:, 0] * (u1 - u0), v0 + W[:, 1] * (v1 - v0)]]
    return g.moved(M=M)


def basis(p, out, up=(0, 0, 1)):
    """Matrix of a plate at p whose z axis is out and whose y axis is close to up."""
    z = unit(A(out, float)); x = unit(np.cross(A(up, float), z)); y = np.cross(z, x); return Matrix((*[(x[i], y[i], z[i], p[i]) for i in range(3)], (0, 0, 0, 1)))


def seat(style="road", recline=22, width=.50, mat="Car_Seat", insert="Car_SeatInsert", height=.60, base=.20, low=False):
    """Hip point at the origin, looking to +X."""
    g = Geo(); w = width / 2; b = w - .085; sp = style == "sport"
    for i, x in enumerate((-.10, .045, .19)): g += pillow((.150, 2 * b + .012, .115), (x, 0, -.135 + (.012 * i)), insert, (0, -4 - i, 0), .30)
    g += pillow((.13, 2 * w - .03, .125), (.315, 0, -.118), mat, (0, -10, 0), .30, n=(1, 2, 1))
    for s in (1, -1): g += pillow((.50, .105, .150 if not sp else .175), (.075, s * (w - .048), -.112 if not sp else -.098), mat, (0, -4, s * -1), .30, n=(2, 1, 1))
    if low: V = g.flat().V[0]; V[:, 2] = np.where(V[:, 2] < -.085, -.085 + (V[:, 2] + .085) * .55, V[:, 2])          # thin cushion for a car with a low floor
    B = Geo(); H = height; k = 4
    for i in range(k): h = (H - .16) / k; B += pillow((.105, 2 * b + (.012 if i < 3 else 0), h * 1.04), (-.045 + (.012 if i == 1 else 0), 0, .07 + h * (i + .5)), insert, (0, 0, 0), .30)
    for s in (1, -1): B += pillow((.165 if not sp else .20, .100, H - .14), (-.018 if not sp else .0, s * (w - .050), .05 + (H - .14) / 2), mat, (0, 0, s * -8), .30, n=(1, 1, 2), fn=None)
    B += pillow((.120, 2 * w - .07, .135), (-.055, 0, H - .035), mat, (0, 0, 0), .28, n=(1, 2, 1)); B += pillow((.05, 2 * w - .05, H - .02), (-.112, 0, H / 2 + .02), "Car_Interior", (0, 0, 0), .4)
    if sp: B += pillow((.09, .24, .17), (-.06, 0, H + .095), mat, (0, 6, 0), .3); B += pillow((.03, .16, .06), (-.02, 0, H + .095), insert, (0, 6, 0), .3)
    else:
        B += pillow((.10, .255, .165), (-.045, 0, H + .125), mat, (0, 7, 0), .28)
        for s in (1, -1): B += tube([(-.055, s * .055, H - .02), (-.052, s * .055, H + .08)], .006, "Car_Chrome", 8)
    g += B.moved((-.155, 0, -.10), (0, -recline, 0))
    if low: return g
    g += box((.46, 2 * w - .03, .07), (.05, 0, -.195), "Car_Plastic", .02, 2)
    for s in (1, -1): g += box((.52, .035, base - .05), (.03, s * (w - .06), -.21 - (base - .05) / 2), "Car_Plastic", .006, 1)
    return g


def bench(width=1.24, recline=24, mat="Car_Seat", insert="Car_SeatInsert", height=.56, rests=3, split=3):
    g = Geo(); w = width / 3
    for i in (-1, 0, 1):
        y = i * w; g += pillow((.44, w * 1.01, .13), (.075, y, -.135), insert if i else mat, (0, -5, 0), .28, n=(2, 1, 1)); B = Geo(); B += pillow((.12, w * 1.01, height - .10), (-.05, y, height / 2 - .01), insert if i else mat, (0, 0, 0), .26, n=(1, 1, 2)); B += pillow((.125, w * 1.01, .12), (-.055, y, height - .02), mat, (0, 0, 0), .28)
        if rests == 3 or i: B += pillow((.09, .24, .12), (-.055, y, height + .085), mat, (0, 5, 0), .28)
        g += B.moved((-.14, 0, -.10), (0, -recline, 0))
    g += pillow((.11, width, .14), (.31, 0, -.14), mat, (0, -8, 0), .3, n=(1, 3, 1)); g += box((.50, width - .02, .10), (.06, 0, -.24), "Car_Interior", .02, 1); return g


def belt(points, mat="Car_Belt", w=.046):
    P = resample(crom(points, 8), .03); T = unit(np.gradient(P, axis=0)); return sweep(P, [(-w / 2, 0), (w / 2, 0), (w / 2, .0018), (-w / 2, .0018)], mat, up=np.tile(A([1.0, 0, .35]), (len(P), 1)), angle=30)


def steering_wheel(r=.185, sport=False, mark=None):
    """Centre at the origin, the driver looks along -Z of the wheel plane: the wheel faces +Z (to the driver), top is +Y. Turned into place by place_wheel."""
    g = Geo(); a = np.linspace(0, 2 * math.pi, 49)[:-1]; flat = lambda t: 1.0 if not sport else 1 - .10 * max(0, -math.sin(t))**6; P = A([(r * math.cos(t) * 1.0, r * math.sin(t) * flat(t), 0) for t in a]); g += tube(P, [.0155 + .002 * (abs(math.cos(3 * t + .5)) > .93) for t in a], "Car_Seat", 10, closed=True, up=(0, 0, 1), flat=1.12)
    g += pillow((.155, .115, .045), (0, -.008, -.012), "Car_Plastic", hold=.35, levels=2)
    for t in ((0, 180, 270) if not sport else (8, 172, 262, 278)):
        d = A([math.cos(rad(t)), math.sin(rad(t))]); p = [(*(d * k), z) for k, z in ((.05, -.018), (.09, -.014), (.13, -.006), (r - .006, 0))]; g += sweep(p, [(-.017, -.006), (.017, -.006), (.014, .005), (-.014, .005)], "Car_Trim" if t in (0, 180, 8, 172) else "Car_Chrome", up=(0, 0, 1), scale=[1.15, 1.0, .85, .8])
    for s in (1, -1):
        for j in range(3): g += box((.018, .010, .006), (s * .096, .010 - .013 * j, -.004), "Car_Plastic", .002, 1)
    g += lathe([(0, .0145), (.017, .0135), (.020, .010)], "Car_Chrome", 24, "z"); return g


def wheel_matrix(p, tilt):
    """The wheel stands at p, its axis points back and up to the driver by tilt degrees."""
    z = A([-math.cos(rad(tilt)), 0, math.sin(rad(tilt))]); x = A([0, -1.0, 0]); y = np.cross(z, x); return Matrix((*[(x[i], y[i], z[i], p[i]) for i in range(3)], (0, 0, 0, 1)))


def vent(w=.12, h=.055, slats=4):
    g = panel2(rbox2(w + .012, h + .012, .012), Matrix.Translation((0, 0, .002)), "Car_Chrome", .012, .002); g += panel2(rbox2(w, h, .009), Matrix.Translation((0, 0, .0026)), "Car_Trim", .004, .001)
    for i in range(slats): g += box((w * .94, .004, .010), (0, h * ((i + .5) / slats - .5) * .92, .005), "Car_Plastic", .0012, 1, rot=(25, 0, 0))
    g += box((.010, .016, .012), (0, 0, .010), "Car_Plastic", .002, 1); return g


def dash(x=.62, z=.90, width=1.40, yd=.36, back=.95, zb=.96, drop=.34, style="road", band="Car_Trim", top="Car_Interior", tilt=24, wheel=(.40, .93), screen=True, bow=.10):
    """Instrument panel: x = front edge (towards the seats), z = height of the edge, back / zb = where it meets the windscreen."""
    g = Geo(); ny = 41; Y = np.linspace(-width / 2, width / 2, ny); S = []
    for y in Y:
        e = abs(y) / (width / 2); curve = -.05 * e**3; hump = .052 * math.exp(-((y - yd) / .17)**4) if yd else 0; xx = x - curve * -1 * 0 + .05 * e**4; b = back - bow * e**2.5
        S.append([(b, y, zb - .012), (b - .03, y, zb + .006), ((b + xx) / 2 + .03, y, (zb + z) / 2 + .020 + hump * .45), (xx + .045, y, z + .020 + hump), (xx + .012, y, z + .012 + hump), (xx, y, z - .004 + hump), (xx + .006, y, z - .018 + hump * .9), (xx + .028, y, z - .030), (xx + .030, y, z - .085), (xx + .018, y, z - .092), (xx + .010, y, z - .10), (xx + .018, y, z - .17), (xx + .06, y, z - .25), (xx + .14, y, z - drop)])
    S = A(S); g += grid(S[:, :7], top, 50); g += grid(S[:, 6:9], band, 40); g += grid(S[:, 8:], "Car_Interior", 40)
    for e, f in ((0, 1), (ny - 1, -1)): q = S[e]; g += smooth(list(q) + [(back, q[0][1], z - drop)], [list(range(len(q) + 1))[::f]], "Car_Interior", 30)
    fx = A([-1, 0, .10]); edge = lambda y: float(np.interp(y, Y, S[:, 7, 0]))
    # instruments in the binnacle
    if yd: g += panel2(rbox2(.30, .115, .025), basis((x + .040, yd, z + .012), (-1, 0, .22)), "Car_Dash", .01, .002, uv=(0, .5, 1, 1)); g += tube(resample(A([(x + .012, yd - .165, z - .03), (x + .008, yd - .16, z + .045), (x + .004, yd - .08, z + .068), (x + .003, yd, z + .072), (x + .004, yd + .08, z + .068), (x + .008, yd + .16, z + .045), (x + .012, yd + .165, z - .03)]), .03), .010, top, 8)
    if screen: M = basis((x - .004, -.0, z + .035), (-1, .10, .16)); g += panel2(rbox2(.285, .165, .012), M, "Car_Trim", .016, .003); g += panel2(rbox2(.262, .142, .006), M @ Matrix.Translation((0, 0, .0009)), "Car_Dash", .001, .0005, uv=(0, 0, 1, .5))
    for y in (width / 2 - .10, -width / 2 + .10): g += vent(.105, .050).moved(M=basis((edge(y) - .002, y, z - .058), (-1, 0, .05)))
    for y in (.085, -.085): g += vent(.13, .042, 3).moved(M=basis((edge(y) - .002, y, z - .062), (-1, 0, .05)))
    M = basis((x + .018, 0, z - .140), (-1, 0, .12)); g += panel2(rbox2(.30, .062, .010), M, "Car_Trim", .012, .002)
    for i in range(3): g += lathe([(0, .016), (.0135, .0155), (.0155, .013), (.0165, 0)], "Car_Chrome" if i != 1 else "Car_Plastic", 22, "z").moved(M=M @ Matrix.Translation((-.10 + .10 * i, 0, 0)))
    for i in range(4): g += box((.022, .012, .004), (0, 0, 0), "Car_Plastic", .001, 1).moved(M=M @ Matrix.Translation((-.065 + (.03 if i % 2 else 0) + (.10 if i > 1 else 0), 0, .001)))
    if yd: g += panel2(rbox2(.40, .16, .02), basis((x + .040, -yd, z - .19), (-1, 0, -.28)), "Car_Interior", .006, .003); g += box((.004, .07, .012), (x + .008, -yd, z - .135), "Car_Chrome", .002, 1)
    return g


def column(p, tilt):
    M = wheel_matrix(p, tilt); g = Geo(); g += pillow((.115, .10, .20), (0, -.005, -.135), "Car_Plastic", hold=.35, levels=1); g += tube([(0, 0, -.03), (0, 0, -.10)], .026, "Car_Plastic", 12)
    for s in (1, -1): g += tube([(s * .04, .012, -.075), (s * .10, .020, -.070), (s * .15, .026, -.062)], [.006, .006, .0085], "Car_Plastic", 8)
    return g.moved(M=M)


def console(x0=.62, x1=-.36, z=.52, floor=.27, w=.19, gear="auto"):
    g = Geo(); P = [(x0 + .06, z + .10), (x0 - .06, z + .06), (x0 - .22, z), (x0 - .55, z - .005), (x1, z + .0)]; X = resample(crom(P, 8), .05); n = len(X); sec = rbox2(w, .10, .022, 3); V = []
    for x, zz in X: V.append([(x, a, zz - .05 + b if b > 0 else floor) for a, b in sec])
    V = A(V); g += grid(V, "Car_Interior", 40, closed_v=True, flip=True); g += smooth(V[-1], [list(range(len(sec)))], "Car_Interior", 30); g += smooth(V[0], [list(range(len(sec)))[::-1]], "Car_Interior", 30)
    xg = x0 - .24; g += panel2(rbox2(.13, .20, .02), basis((xg, 0, z + .005), (0, 0, 1), (1, 0, 0)), "Car_Trim", .006, .002); g += pillow((.075, .065, .045), (xg - .01, 0, z + .012), "Car_Seat", hold=.3)
    g += tube([(xg - .01, 0, z + .02), (xg - .015, 0, z + .085)], .008, "Car_Chrome", 10); g += pillow((.05, .042, .062), (xg - .018, 0, z + .105), "Car_Seat", (0, -10, 0), .32, 2)
    for i in range(2): g += lathe([(.038, .001), (.041, .0035), (.044, .001)], "Car_Chrome", 28, "z").moved((xg - .15, .044 * (1 if i else -1), z + .001)); g += lathe([(.038, .0015), (0, .0015)], "Car_Trim", 24, "z").moved((xg - .15, .044 * (1 if i else -1), z + .0005))
    g += pillow((.30, w * .96, .085), (x1 + .13, 0, z + .045), "Car_Seat", (0, 0, 0), .34, 2); return g


def floorpan(x0, x1, w, z=.265, tunnel=.13, toe=(.72, 1.0, .70), step=None):
    """Carpet with a tunnel and the toe board. toe: (x where it starts to rise, x at the top, z at the top). step: (x, dz) raises the floor behind x."""
    X = np.concatenate([np.linspace(x1, toe[0], 14), np.linspace(toe[0], toe[1], 7)[1:]]); Y = np.linspace(-w, w, 25); P = np.zeros((len(X), 25, 3))
    for i, x in enumerate(X):
        for j, y in enumerate(Y):
            t = max(0, (x - toe[0]) / (toe[1] - toe[0])); zz = z + (toe[2] - z) * t**1.5 + tunnel * math.exp(-(y / .115)**4) * (1 - t); zz += step[1] * float(sstep(step[0] + .03, step[0] - .03, x)) if step else 0; P[i, j] = (x, y, zz)
    return grid(P, "Car_Carpet", 60)


def pedals(x=.72, y=.36, z=.40):
    g = Geo()
    for dy, w, h, zz in ((.0, .085, .055, .03), (-.13, .05, .13, .0)): g += box((.012, w, h), (x, y + dy, z + zz), "Car_Rubber", .004, 1, rot=(0, 28, 0)); g += tube([(x + .01, y + dy, z + zz), (x + .07, y + dy, z + .16)], .008, "Car_Plastic", 6)
    return g


def mirror_inside(p): g = pillow((.035, .23, .065), p, "Car_Plastic", hold=.3, levels=1); g += panel2(rbox2(.205, .048, .018), basis((p[0] - .0185, p[1], p[2]), (-1, 0, -.02)), "Car_Mirror", .002, .001); g += tube([(p[0] + .01, p[1], p[2] + .02), (p[0] + .030, p[1], p[2] + .038)], .008, "Car_Plastic", 8); return g


def visor(x, y, z, pitch=-14, w=.36): return pillow((.15, w, .018), (x, y, z), "Car_Liner", (0, pitch, 0), .3, 1)


def door_card(car, part, x0, x1, zb, z0, depth=.085, handle_x=None, speaker=True):
    """Things on the inner door sheet between x0 (front) and x1 (rear); zb: belt height, z0: lower edge. The sheet lies depth inside the skin."""
    g = Geo(); L = x0 - x1; xm = (x0 + x1) / 2; Y = lambda z, a=None, b=None: low_y(car, a if a is not None else x0, b if b is not None else x1, z, depth); y = Y(zb - .185, xm - L * .4, xm + L * .3)
    g += pillow((L * .62, .080, .060), (xm - L * .05, y - .030, zb - .195), "Car_Seat", (0, 0, 0), .32, 1, n=(2, 1, 1)); g += pillow((L * .84, .026, .120), (xm, Y(zb - .12) - .004, zb - .115), "Car_SeatInsert", (0, 0, 0), .34, 1, n=(3, 1, 1)); g += box((L * .82, .012, .010), (xm, Y(zb - .23) - .008, zb - .235), "Car_Chrome", .004, 1)
    hx = handle_x if handle_x is not None else x0 - .20; yh = Y(zb - .095, hx - .08, hx + .08) - .014; g += pillow((.115, .014, .030), (hx, yh - .012, zb - .095), "Car_Chrome", hold=.3); g += pillow((.15, .012, .055), (hx, yh - .004, zb - .095), "Car_Trim", hold=.3)
    for i in range(3): g += box((.030, .018, .006), (xm + .13 - .045 * i, y - .044, zb - .163), "Car_Plastic", .002, 1)
    yl = Y(z0 + .10, xm - L * .3, xm + L * .3); g += pillow((L * .60, .060, .11), (xm, yl - .014, z0 + .10), "Car_Interior", (0, 0, 0), .34, 1)
    if speaker: ys = Y(z0 + .16, x0 - .24, x0 - .08); g += lathe([(.080, 0), (.080, .010), (.074, .013), (0, .014)], "Car_Plastic", 28).moved((x0 - .16, ys, z0 + .16), (180, 0, 0)); g += lathe([(.079, .010), (.083, .013), (.087, .010)], "Car_Chrome", 28).moved((x0 - .16, ys, z0 + .16), (180, 0, 0))
    car.add(part, reduce(g, .5, 42, ("Car_Chrome", "Car_Trim")))
