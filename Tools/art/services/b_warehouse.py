"""Depot 9: sawtooth roof warehouse in ribbed sheet metal on a concrete base, three dock doors with levellers, one half-open door with cargo behind it, office corner, painted side walls."""
from svc import *
W, D = 15, 11; X, Y, XB = 9.2, 14.6, -10.6; ZP = 1.35; LO, HI, NT = 6.3, 8.9, 4; SH, SB = "Corrugated_Cream", "Corrugated_Blue"; CC = "Concrete_Wall"
TW = 2 * Y / NT
def ztop(y):
    """Sawtooth outline: every tooth climbs towards +Y and drops steeply (the steep side is glazed)."""
    t = ((y + Y) / TW) % 1.0 if y < Y - 1e-6 else 1.0; return LO + (HI - LO) * (t / .86 if t < .86 else (1 - t) / .14)


def ribs(k, a, b, z0, top, mat, gaps=(), step=.3, d=.045):
    """Trapezoid ribs on a wall; gaps: (u0, u1, v0, v1) left free. top: height or function of u."""
    L = math.dist(a, b); n = int(L / step)
    with k.face(a, b):
        V, F = [], []
        for i in range(n):
            u = (i + .5) * L / n; zt = top(u) if callable(top) else top; cuts = sorted((g[2], g[3]) for g in gaps if g[0] - .06 < u < g[1] + .06); z = z0
            for c0, c1 in cuts + [(zt, zt)]:
                c0 = min(c0, zt)
                if c0 - z > .05: b0 = len(V); V += [(u - .075, 0, z), (u - .035, -d, z), (u + .035, -d, z), (u + .075, 0, z), (u - .075, 0, c0), (u - .035, -d, c0), (u + .035, -d, c0), (u + .075, 0, c0)]; F += [(b0 + j, b0 + j + 1, b0 + j + 5, b0 + j + 4) for j in range(3)] + [(b0 + 4, b0 + 5, b0 + 6, b0 + 7)]
                z = max(z, min(c1, zt))
        k.add(V, F, mat)


def build(k):
    k.keep("Metal_Rust", Lamp_Warm="Lamp_Inside", Concrete_White=CC, Concrete_Slab=CC, Plaster_White=CC); k.box((20.6, 29.6, .3), (-.7, 0, -.135), CC)
    ys = sorted({-Y, Y, *[-Y + TW * i for i in range(NT + 1)], *[-Y + TW * (i + .86) for i in range(NT)]}); PT = [(y, LO if abs(((y + Y) / TW) % 1.0) < 1e-6 or y == Y else HI) for y in ys]
    # ---- front: base, sheet wall, openings
    DK = [(-6.4, "3"), (-1.8, "2"), (2.8, "1")]; fo = [(y - 1.5 + Y, y + 1.5 + Y, 1.15, 4.25) for y, _ in DK] + [(6.5 + Y, 10.3 + Y, 0, 4.5), (11.9 + Y, 13.0 + Y, 0, 2.25), (-13.4 + Y, -9.6 + Y, 1.6, 3.2)]
    kinds = [k.o("roller", mat="Metal_Yellow", open=0), k.o("roller", mat="Metal_Yellow", open=.62), k.o("roller", mat="Metal_Yellow", open=0), k.o("roller", mat="Metal_Blue", open=.6), k.o("steel", mat="Metal_Blue", win=True, sign="n_staff"), k.o("sash", cols=6, rows=3, tilt=1)]
    k.wall((X, -Y), (X, Y), 0, LO, .25, SH, [(*o, f) for o, f in zip(fo, kinds)], inner="Metal_White", reveal="Metal_Dark"); Q = [(-Y, LO)] + [(Y, LO)] + [p for p in PT[::-1]][1:-1]
    for i in range(NT): a = -Y + TW * i; k.slab([(a, LO - .01), (a + TW, LO - .01), (a + TW * .86, HI)], X - .25, X, SH, SH, False); k.slab([(a + TW, LO - .01), (a, LO - .01), (a + TW * .86, HI)][::-1], XB, XB + .25, SH, SH, False)
    ribs(k, (X, -Y), (X, Y), ZP, lambda u: ztop(u - Y) - .06, SH, [(a - .12, b + .12, c - .1, d + .12) for a, b, c, d in fo]); P0 = [(a - .02, b + .02) for a, b, c, d in fo if c < 1]
    k.plinth((X, -Y), (X, Y), ZP, .06, CC, P0 + [(y - 1.52 + Y, y + 1.52 + Y) for y, _ in DK]); [k.box((.1, 3.04, 1.12), (X + .02, y, .56), CC) for y, _ in DK]
    # ---- painted number and name
    k.letters("9", 5.0, (X + .05, -11.2 - .2, 5.4), 0, "@orange", "@orange", .02, "poster") if False else None; k.letters("DEPOT", 1.15, (X + .05, 4.4, 5.55), 0, "@navy", "@navy", .03, "poster", spacing=1.08); k.letters("9", 2.7, (X + .05, 8.75, 6.35), 0, "@orange", "@orange", .035, "poster"); k.letters("SANTA VELA CARGO", .34, (X + .05, 4.4, 4.72), 0, "@navy", "@navy", .02, "din", width=4.4)
    # ---- docks
    for i, (y, n) in enumerate(DK):
        k.box((.32, 2.4, .1), (X + .2, y, 1.12), "Metal_Dark", bevel=.01); [k.box((.02, 2.4, .1), (X + .37, y, 1.12), "@hazard")]; [k.box((.24, .28, .55), (X + .18, y + s * 1.42, .72), "@black", bevel=.02) for s in (-1, 1)]; [k.box((.26, .16, 3.0), (X + .1, y + s * 1.62, 2.7), "@soot", bevel=.03) for s in (-1, 1)]; k.box((.34, 3.4, .2), (X + .14, y, 4.36), "@soot", bevel=.03); [[k.box((.012, .17, .1), (X + .235, y + s * 1.62, 1.35 + j * .3), "@hazard") for j in range(9)] for s in (-1, 1)]
        k.box((.06, .72, .72), (X + .06, y - 2.3, 3.7), "@navy", bevel=.01); k.letters(n, .5, (X + .095, y - 2.3, 3.7), 0, "@ivory", None, .006, "poster"); k.goose((X, y, 4.9), 0, .75, "Metal_Dark", light=900 if i != 1 else 0, r=.22)
        [k.lathe([(.1, 0), (.1, .9), (.06, .95), (0, .96)], (X + 1.4, y + s * 1.95, 0), "@hazard", 14) for s in (-1, 1)]; k.box((.1, .13, .36), (X + .06, y + 1.95, 1.9), "@dark"); k.cyl(.05, .03, (X + .12, y + 1.95, 2.0), "Neon_Red" if i == 1 else "Neon_Green", 10, axis="x")
    k.goose((X, 8.4, 4.95), 0, .75, "Metal_Dark", r=.22, light=900); [k.bollard(X + .5, y, 1.0) for y in (6.1, 10.7)]
    k.stairs(1.1, .19, .28, 6, (X + 1.95, 5.2, 0), "Metal_Grey", 180) if False else None
    # ---- cargo behind the half open doors
    zf = 1.14; k.box((5.5, 12.6, .1), (X - 3.0, -1.8, zf - .06), CC); k.box((5.5, 5.0, .04), (X - 3.0, 8.4, .0), CC); k.quad((X - 5.7, -8.1, 0), (X - 5.7, 11.0, 0), (X - 5.7, 11.0, 4.6), (X - 5.7, -8.1, 4.6), "Metal_White"); k.quad((X - 5.7, 11.0, 4.6), (X - .2, 11.0, 4.6), (X - .2, -8.1, 4.6), (X - 5.7, -8.1, 4.6), "Metal_White"); [k.quad((X - (5.7 if s < 0 else .2), y, 0), (X - (.2 if s < 0 else 5.7), y, 0), (X - (.2 if s < 0 else 5.7), y, 4.6), (X - (5.7 if s < 0 else .2), y, 4.6), "Metal_White") for y, s in ((-8.1, 1), (11.0, -1))]
    [k.pallet((X - 2.4, -2.5 + i * 1.4, zf - .01), 90, l, h) for i, (l, h) in enumerate((("boxes", 1.4), ("wrapped", 1.5)))]; k.pallet((X - 4.2, -1.8, zf), 90, "wrapped", 1.6); k.gondola((X - 4.9, 8.6, .02), 0, 4.0, (["pack_8", "det_1", "det_2"], []), 3, 2.6, .8, False, "Metal_Blue", strip=False) if False else [k.pallet((X - 4.6, 7.3 + i * 1.3, z), 90, l, 1.0) for i, l in enumerate(("boxes", "sacks", "wrapped")) for z in (.02,)]
    [k.box((.1, .1, 3.8), (X - 4.6 + q * .6, y, 1.9), "Metal_Blue") for q in (-1, 1) for y in (6.6, 9.25, 10.7)]; [k.box((.1, 4.2, .12), (X - 4.6 + q * .6, 8.65, 1.75), "Metal_Yellow") for q in (-1, 1)]; [k.pallet((X - 4.6, 7.4 + i * 1.35, 1.8), 90, l, .9) for i, l in enumerate(("wrapped", "boxes"))]
    forklift(k, (X - 2.0, 9.2, .02), 15); k.tube_light(2.4, (X - 2.6, -1.8, 4.4), 90, light=1300, radius=6); k.tube_light(2.4, (X - 2.4, 8.4, 4.4), 90, light=1500, radius=6)
    # ---- sides: painted concrete walls below the sheets
    for s, mural in ((1, "Svc_Mural_A"), (-1, "Svc_Mural_C")):
        a, b = ((X, Y), (XB, Y)) if s > 0 else ((XB, -Y), (X, -Y)); L = X - XB; k.wall(a, b, 0, LO, .25, SH, inner="Metal_White"); k.plinth(a, b, ZP * .3, .05, CC); u0, u1, z0, z1 = (2.0, 15.6, .55, 6.0) if s > 0 else (4.4, 18.4, .5, 6.1)
        with k.face(a, b): k.box((u1 - u0 + .2, .1, z1 - z0 + .2), ((u0 + u1) / 2, -.03, (z0 + z1) / 2), CC); k.quad((u0, -.086, z0), (u1, -.086, z0), (u1, -.086, z1), (u0, -.086, z1), mural, True); [k.box((.02, .015, z1 - z0), (u, -.083, (z0 + z1) / 2), "@grey") for u in np.arange(u0 + 2.8, u1 - 1, 2.8)] if False else None
        ribs(k, a, b, ZP * .3, LO - .1, SH, [(u0 - .15, u1 + .15, z0 - .15, z1 + .15)]); [k.goose((x, s * Y, 6.05), s * 90, .8, "Metal_Dark", r=.2, light=0) for x in ((5.4, .4, -4.6) if s > 0 else (6.0, 0.8, -4.2))]; k.light("rect", ((.4 if s > 0 else .8), s * (Y + 1.0), 6.0), 1500, "ffdcae", 9, 80, (0, -s * .5, -1), (9, .3))
    # ---- back: windows, door, rust, equipment
    bo = [(3.0, 6.4, 2.4, 4.4), (8.4, 11.8, 2.4, 4.4), (13.4, 14.5, 0, 2.2), (17.0, 20.4, 0, 4.0), (23.0, 26.4, 2.4, 4.4)]; k.wall((XB, Y), (XB, -Y), 0, LO, .25, SH, [(*o, f) for o, f in zip(bo, (k.o("sash", cols=6, rows=4), k.o("sash", cols=6, rows=4, tilt=0), k.o("steel", mat="Metal_Blue"), k.o("roller", mat="Metal_Blue", open=0), k.o("sash", cols=6, rows=4)))], inner="Metal_White", reveal="Metal_Dark"); ribs(k, (XB, Y), (XB, -Y), ZP, lambda u: ztop(Y - u) - .06, SH, [(a - .12, b + .12, c - .12, d + .12) for a, b, c, d in bo]); k.plinth((XB, Y), (XB, -Y), ZP, .06, CC, [(13.38, 14.52), (16.98, 20.42)])
    k.meters((XB, -9.8 + .4, 1.3), 180, 2, 3.4); k.pallet((XB - .7, 9.8, 0), 90, None); [k.pallet((XB - .7, 9.8, .15 * i), 90 + i, None) for i in range(1, 7)]; [k.prop("oil_drum", (XB - .5, 12.3 + i * .66, 0), i * 40) for i in range(3)]; k.duct([(XB - .32, 2.0, 1.6), (XB - .32, 2.0, 7.6)], .55, .5); k.box((.7, .9, .9), (XB - .4, 2.0, 1.15), "Metal_Grey", bevel=.03); k.ladder(XB, -7.05, .3, HI - 1.3, 180); [k.downpipe(XB, -Y + TW * i + .15 if i else -Y + .3, 0, LO - .1, 180, "Metal_Rust") for i in range(NT)]; k.bin((XB - .5, -13.4, 0), 180, "forest"); k.ac_split((XB, -13.2, 4.9), 180); k.prop("dumpster", (XB - .85, -11.8, 0), 180)
    [k.tyre((XB - .45, 7.4 + (i % 2) * .03, .13 + i * .24), .4, .24) for i in range(5)]; k.cable((XB - .05, -9.4, 5.0), (XB - .05, 14.0, 5.6), .5)
    # ---- roof: slopes, glazing, gutters
    for i in range(NT):
        a = -Y + TW * i; m = a + TW * .86; b = a + TW; k.quad((XB - .1, a, LO), (X + .1, a, LO), (X + .1, m, HI), (XB - .1, m, HI), "Metal_Corrugated")
        for x in np.arange(XB + .1, X, .45): k.add([(x - .05, a, LO), (x + .05, a, LO), (x + .05, m, HI), (x - .05, m, HI), (x - .025, a, LO + .05), (x + .025, a, LO + .05), (x + .025, m, HI + .05), (x - .025, m, HI + .05)], [(4, 5, 6, 7), (1, 2, 6, 5), (3, 0, 4, 7)], "Metal_Corrugated")
        k.quad((X, b, LO + .35), (XB, b, LO + .35), (XB, m, HI), (X, m, HI), "Glass_Window"); k.box((X - XB + .2, .16, .35), ((X + XB) / 2, b, LO + .17), SH) if i < NT - 1 else k.box((X - XB + .2, .1, .35), ((X + XB) / 2, b, LO + .17), SH); [k.tube([(x, b + .01, LO + .35), (x, m + .01, HI + .01)], .025, "Metal_Dark", 4) for x in np.arange(XB, X + .1, .99)]; [k.tube([(XB, b + (m - b) * t, LO + .35 + (HI - LO - .35) * t), (X, b + (m - b) * t, LO + .35 + (HI - LO - .35) * t)], .02, "Metal_Dark", 4) for t in (.35, .68)]; k.box((X - XB + .24, .28, .1), ((X + XB) / 2, m, HI + .04), "Metal_White")
        [k.sweep([(-.03, -.12), (.03, -.12), (.03, .06), (-.03, .06)], [(x, a, LO), (x, m, HI), (x, b, LO)], "Metal_White", up=(1, 0, 0) if False else (0, 0, 1)) for x in (X + .06, XB - .06)]
        for q, x in enumerate((-6.8, 3.4)): y = a + TW * .45; k.vent((x, y, LO + (HI - LO) * .45 / .86 - .08), "turbine", 1.35)
    k.vent((6.6, -11.4, LO + .55), "stack", 1.4); k.antenna((-9.6, -9.8, HI - 1.6), 3.4); k.dish((7.8, 13.0 - 7.0, LO + 1.5), 20, .5)
    # ---- in front: drums, crates, forklift way
    [k.prop("oil_drum", (X + .6, 13.6 + (i % 2) * .1, 0) if i == 0 else (X + 1.3, 13.75, 0), i * 50) for i in range(2)]; k.pallet((X + .95, -9.3, 0), 0, "boxes", .8); k.pallet((X + .95, -11.0, 0), 4, "sacks", .6); [k.crate((X + .6, -12.9 + (i // 3) * .7, (i % 3) * .31), 90, (.5, .65, .3), "@" + c) for i, c in enumerate(("blue", "blue", "orange", "blue", "teal"))]; k.ac_split((X, -14.0 + .0, 3.6), 0); k.pic("n_cctv", .4, .5, (X + .06, 11.45, 2.0)); k.cctv((X, 14.1, 4.6), -30); k.cctv((X, -8.6, 5.0), 20); k.box((.08, 1.3, .7), (X + .05, 12.45, 3.1), "@orange"); k.letters("OFFICE", .28, (X + .095, 12.45, 3.1), 0, "@ivory", None, .006, "wide")
    [k.box((2.6, .1, .01), (X + 1.45, y, .018), "@hazard") for y in (6.4, 10.4)]; k.point("door", X + 1.0, 12.45, 0, 0); k.point("dock_1", X + 1.6, 2.8, 0, 180); k.point("dock_2", X + 1.6, -1.8, 0, 180); k.point("dock_3", X + 1.6, -6.4, 0, 180); k.point("gate", X + 1.6, 8.4, 0, 180)


def forklift(k, loc, yaw):
    with k.at(loc, yaw):
        k.box((1.5, 1.0, .5), (-.3, 0, .55), "@orange", bevel=.06); k.box((.5, 1.0, .85), (-1.0, 0, .75), "@dark", bevel=.1); k.box((.5, .5, .1), (-.35, 0, .9), "@black", bevel=.03); k.box((.1, .48, .5), (-.62, 0, 1.15), "@black", bevel=.03); [k.tube([(-.95, s * .45, 1.1), (-.8, s * .45, 2.1), (.25, s * .45, 2.1), (.4, s * .45, .8)], .03, "@dark", 6) for s in (-1, 1)]; [k.box((1.1, .05, .03), (-.28, y, 2.12), "@dark") for y in np.linspace(-.42, .42, 6)]
        [k.box((.08, .1, 2.2), (.62, s * .34, 1.15), "@dark") for s in (-1, 1)]; k.box((.06, .9, .4), (.7, 0, .5), "@dark"); [k.box((1.05, .12, .05), (1.2, s * .28, .2), "@soot") for s in (-1, 1)]; k.tube([(.35, 0, .8), (.2, 0, 1.15)], .025, "@black", 6); k.tube([(.2 + .0, .16 * cos(a), 1.17 + .1 * sin(a)) for a in np.linspace(0, 6.28, 13)[:-1]], .013, "@black", 5, True)
        for x, r in ((.35, .3), (-.95, .24)): [k.tyre((x, s * .47, r), r, .2, "y", "@silver") for s in (-1, 1)]
        k.cyl(.05, .1, (-.7, 0, 2.14), "Neon_Orange" if False else "@orange", 10)


VIEWS = std_views(30, 22, 9, .95) + [("mural_a", (3, 30, 2.2), (0, 14, 3.2), 26), ("mural_c", (2, -30, 2.2), (0, -14, 3.2), 26), ("docks", (16.5, 3.5, 1.7), (7, -3, 2.2), 22), ("top", (22, 22, 20), (0, 0, 5), 32)]
