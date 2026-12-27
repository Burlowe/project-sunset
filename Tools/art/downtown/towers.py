"""Office towers of team downtown: tower_vela, tower_halcyon, tower_atrium."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dt import *
from apts import fit_lobby


def fit_tower_lobby(k, w, d, h, wall="@dwood", art="mural"):
    """Two-storey lobby behind glass: timber wall, reception, lifts, ring lamps, seats."""
    n = int(w / .3); [k.box((.06, .16, h - .4), (-d + .05, .15 + i * .3, h / 2), wall, faces="XyY") for i in range(n)]
    W = min(7, w * .36); k.pic(art, W, W / 3, (-d + .14, w * .5, 3.6), 0, "@black"); k.box((.8, 4.6, 1.1), (-d + 1.8, w * .5, .55), "@char", bevel=.04); k.box((.95, 4.8, .06), (-d + 1.8, w * .5, 1.13), "@ivory", bevel=.012); k.box((.02, 4.2, .05), (-d + 2.22, w * .5, .2), "Lamp_Inside"); [k.box((.05, .55, .36), (-d + 1.7, w * .5 + q, 1.4), "@black", bevel=.01) for q in (-1.2, 1.2)]
    for y in (w * .12, w * .12 + 1.8, w * .88 - 1.8, w * .88): k.box((.1, 1.6, 2.7), (-d + .1, y, 1.35), "@steel"); k.pic("elevator", 1.2, 2.3, (-d + .17, y, 1.15)); k.box((.03, .4, .12), (-d + .17, y, 2.5), "@black"); k.box((.02, .1, .08), (-d + .19, y, 2.5), "@red")
    for i, y in enumerate(np.linspace(w * .2, w * .8, 4)):
        z = h - 1.6 - .5 * (i % 2); r = 1.0 - .2 * (i % 2); k.tube([(-d * .45 + r * cos(a), y + r * sin(a), z) for a in np.linspace(0, 2 * pi, 25)[:-1]], .05, "Lamp_Inside", 6, True); [k.tube([(-d * .45 + r * cos(a), y + r * sin(a), z), (-d * .45, y, h)], .006, "@black", 3) for a in (0, 2.1, 4.2)]
    for y, a in ((w * .2, 200), (w * .8, 160)): k.pic("rug1", 2.2, 3.2, (-1.9, y, .02)) if 0 else k.box((2.4, 3.4, .015), (-1.9, y, .018), "@navy"); k.chair((-2.6, y, .02), 0, "sofa", "@teal"); k.chair((-1.2, y - .8, .02), 180, "lounge", "@coral"); k.chair((-1.2, y + .8, .02), 180, "lounge", "@coral"); k.table((-1.9, y, .02), .42, .4)
    for y in (.8, w - .8, w * .36, w * .64): k.plant("palm", (-.9, y, .01), 2.2, (.34, .6, "@white"), 12)


# ================================================================ VELA TOWER: two sails back to back, mast, lit edges
def tower_vela():
    k = DT("tower_vela"); k.tall = True; g = k.rng; GB, GS, MP, MD, GR, CW, NW = "Glass_Tower_Blue", "Glass_Tower_Silver", "Metal_Panel", "Metal_Dark", "Stone_Granite", "Concrete_White", "Neon_White"; k.P.update(frame=MD, metal="@lgrey", dark=MD, glass="Glass_Office", clear="Glass_Store")
    B, fh = 9.0, 3.75; Y0 = 13.5; xo = lambda y: 7.4 + 5.7 * cos(pi / 2 * y / 14.2); xi = 1.25
    def sail(zs, zt, pw=2.15, reach=25.2, lit=4, lounge=False):
        """One shell in its own frame: glass bow to +X, mast at +Y, curved leech on the -Y side."""
        yl = lambda z: -Y0 + (reach * max(0, (z - zs) / (zt - zs))**pw); nf = int((zt - B) / fh + .999); arc = [(xo(y), y) for y in np.linspace(-Y0, Y0, 19)]; zof = lambda y: zt if y >= yl(zt) else zs + (zt - zs) * max(0, (y + Y0) / reach)**(1 / pw)
        N = k.curtain(arc, B, nf, fh, GB, yl, 1.5, band=(GS, .95, .012)); top = lambda p: zof(p.y) if p.y > -Y0 + .02 else zs; k.mullions(N, B, top, .07, .13, MD, skip=lambda i: i % 3 == 0); k.mullions(N, B, top, .11, .42, MP, skip=lambda i: i % 3)
        E = k.curtain([(xo(Y0), Y0), (xi, Y0)], B, nf, fh, GB, yl, 1.6, band=(GS, .95, .012)); k.mullions(E[1:-1], B, zt - 1, .07, .13, MD); I = k.curtain([(xi, Y0), (xi, -Y0)], B, nf, fh, GS, yl, 1.8, band=(MP, 1.3, .03)); k.mullions(I, B + 40, top, .1, .16, MP)
        for f in range(1, nf + 1):                                              # floor lines, thin sun shelves, light in the crown
            z = B + f * fh
            if z > zt - .5: break
            y0 = yl(z); path = [(xo(y0), y0)] + [p for p in arc if p[1] > y0 + .25]; k.ledge(path, z + .06, .2 if f % 3 else .5, .12, MP)
            if f >= nf - lit: k.tube([(x + .28, y, z - .1) for x, y in path], .04, NW, 5)
        # leech: stepped skin with glass bands
        ZZ = [B + fh * i for i in range(nf)] + [zt]; nx = 6
        for a, b in zip(ZZ, ZZ[1:]):
            if b - a < .2: continue
            m = a + (b - a) * .62
            for z0, z1, mt, off in ((a, m, GB, .0), (m, b, MP, .16)):
                for i in range(nx):
                    P = [(xi + (xo(yl(z)) - xi) * t, yl(z) - off, z) for z, t in ((z0, i / nx), (z0, (i + 1) / nx), (z1, (i + 1) / nx), (z1, i / nx))]; k.add(P, [(0, 1, 2, 3)], mt, [[(p[0] + 60, p[2]) for p in P]] if mt == GB else None)
            k.box((xo(yl(m)) - xi, .3, .1), ((xo(yl(m)) + xi) / 2, yl(m) - .02, m), MP)
        zz = np.linspace(B, zt, 40); edge = [(xo(yl(z)) + .1, yl(z) - .06, z) for z in zz]; k.sweep([(-.34, -.34), (.34, -.34), (.34, .34), (-.34, .34)], edge, MP, up=(1, 0, 0), smooth=False); k.sweep([(-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2)], [(xi, yl(z) - .06, z) for z in zz], MP, up=(1, 0, 0)); k.tube([(x + .3, y - .32, z) for x, y, z in edge], .055, NW, 6)
        # mast blade
        k.prism([(xi - .3, Y0 - .06), (xo(Y0) + .7, Y0 - .06), (xo(Y0) + 1.1, Y0 + .16), (xo(Y0) + .7, Y0 + .4), (xi - .3, Y0 + .4)], B - 1.2, zt + .4, MP, bevel=.05); k.prism([(3.0, Y0 - .02), (7.2, Y0 - .02), (7.2, Y0 + .36), (3.0, Y0 + .36)], zt + .4, zt + 3.4, MP, bevel=.05)
        k.box((.03, .1, zt - B - 1), (xo(Y0) + 1.12, Y0 + .16, (zt + B) / 2), NW); k.add([(*p, B) for p in [(xi, -Y0), (xi, Y0)] + arc[::-1]], [tuple(range(21))], CW)
        k.ledge([(xi, -Y0), *arc, (xi, Y0)], B + .1, .22, .5, CW); return yl
    sail(31, 88)
    with k.at((0, 0, 0), 180): sail(22, 75, lit=3)
    # core between the sails: dark slot, sky terrace, mast, cleaning crane
    zc = B + fh * 15; k.block(-xi + .02, xi - .02, -11.2, 11.2, B, zc, MD); [(k.mullions([(Vector((sx * xi, y)), Vector((sx, 0)), 0) for y in np.arange(-11, 11.1, 1.1)], B + 34, zc, .08, .2, MP), [k.box((.12, 22.2, .5), (sx * xi, 0, B + fh * f), GS) for f in range(9, 15)]) for sx in (-1, 1)]; [k.box((.9, .04, zc - B), (0, s_ * 11.24, (zc + B) / 2), "Glass_Office") for s_ in (-1, 1)]; [k.box((.12, .06, zc - B - 2), (0, s_ * 11.3, (zc + B) / 2), "Lamp_Warm") for s_ in (-1, 1)]; [k.box((2.4, .12, .16), (0, s_ * 11.25, B + fh * f), MP) for s_ in (-1, 1) for f in range(1, 15)]; k.quad((-xi, -Y0, B), (-xi, Y0, B), (xi, Y0, B), (xi, -Y0, B), CW)
    k.box((2.6, 22.6, .2), (0, 0, zc), MP, bevel=.03); k.bmu((0, 1.5, zc + .1), 90); k.mast((0, 6.5, zc), 34, .16, "Neon_Red" if 0 else "@red", 2)
    # ---- base: overhang on columns, tall lobby, granite sides, service back
    xl = 7.4; wy = 11.8
    k.facade((xl, -wy), (xl, wy), 0, B, GR, [], .3) if 0 else None
    # front glass wall with fins
    n = 13; 
    for a, b in ((-wy, -1.9), (1.9, wy)):
        m = 5; W = (b - a) / m; k.box((.24, b - a, .35), (xl, (a + b) / 2, .175), GR, bevel=.02)
        for i in range(m + 1): y = a + W * i; k.box((.5, .06, B - .3), (xl - .1, y, B / 2), MP, faces="XxyY")
        for z in (3.1, 6.0, B - .1): k.box((.12, b - a, .09), (xl, (a + b) / 2, z), MD)
        for i in range(m): k.quad((xl, a + W * i + .04, .35), (xl, a + W * (i + 1) - .04, .35), (xl, a + W * (i + 1) - .04, B - .1), (xl, a + W * i + .04, B - .1), "Glass_Store")
    k.box((.2, 3.8, .3), (xl, 0, 3.4), MD); k.quad((xl, -1.9, 3.5), (xl, 1.9, 3.5), (xl, 1.9, B - .1), (xl, -1.9, B - .1), "Glass_Store"); k.box((.08, .08, B - 3.5), (xl, 0, (B + 3.5) / 2), MD); [k.box((.4, .5, 3.4), (xl, s_ * 1.68, 1.7), GR, bevel=.02) for s_ in (-1, 1)]; k.revolving((xl + .1, 0, 0), 0, 1.4, 2.8, MD)
    with k.at((xl, -wy, 0)): k.room(-9.5, -.3, .4, 2 * wy - .4, 0, B - .05, "@tan", "@ivory", "@white", False); fit_tower_lobby(k, 2 * wy, 9.4, B)
    # side and back walls of the base
    office = lambda n=4: k.win(MD, "Glass_Office", n, False, .07, .2, transom=2.4)
    for s_ in (-1, 1):
        a, b = ((-12.4, -wy), (xl, -wy)) if s_ < 0 else ((xl, wy), (-12.4, wy)); L = xl + 12.4; ops = [(.8, 5.4, .8, B - 1.2, office()), (6.4, 11.0, .8, B - 1.2, office())] if s_ < 0 else [(L - 5.4, L - .8, .8, B - 1.2, office()), (L - 11, L - 6.4, .8, B - 1.2, office())]
        ops += [(12.6, 13.8, 0, 2.4, k.door("@lgrey")), (15, 18.6, 3.6, 6.4, k.louvers())] if s_ > 0 and 0 else [((13.0, 14.2, 0, 2.4, k.door("@lgrey")) if s_ < 0 else (5.6, 6.8, 0, 2.4, k.door("@lgrey"))), ((15.2, 18.8, 4.2, 7.2, k.louvers()) if s_ < 0 else (1.0, 4.6, 4.2, 7.2, k.louvers()))]
        k.facade(a, b, 0, B, GR, ops, .35)
        with k.face(a, b):
            c = (3.1, 8.7) if s_ < 0 else (L - 3.1, L - 8.7); [k.planter(4.4, .9, .55, (.95, y, 0), CW, ("agave", "fern", "bush", "snake"), size=.8, step=.6) for y in c]; [k.lamp_wall(y, 3.0, "box") for y in ((5.9, 12.0) if s_ < 0 else (L - 5.9, L - 12))]; k.pic("staff", .5, .25, (.012, 12.6 if s_ < 0 else 7.2, 1.7)); [k.box((.05, L, .05), (.01, L / 2, z), "@black") for z in (3.0, 6.0)]
    ops = [(1.4, 6.4, 0, 3.8, k.roller("@lgrey")), (7.4, 12.0, 1.1, 4.2, k.roller("@lgrey")), (13.2, 14.4, 0, 2.4, k.door("@lgrey")), (15.6, 22.2, .8, 3.6, k.louvers()), (1.4, 6.4, 5, 7.8, office(5)), (8.4, 14.4, 5, 7.8, office(6)), (16, 22.2, 5, 7.8, office(6))]; k.facade((-12.4, wy), (-12.4, -wy), 0, B, GR, ops, .35)
    with k.face((-12.4, wy), (-12.4, -wy)):
        k.box((1.4, 5.4, 1.0), (.7, 9.7, .5), CW, bevel=.03); [k.box((.12, .3, .5), (1.44, 9.7 + q, .6), "@black", bevel=.02) for q in (-1.9, 0, 1.9)]; [k.bollard(.9, y) for y in (1.0, 6.8, 12.8)]; k.box((1.5, 11.4, .16), (.7, 6.9, 4.5), MD, bevel=.02); [k.box((.3, .9, .05), (.8, y, 4.4), "Lamp_Warm") for y in (3.9, 9.7)]; k.lamp_wall(13.8, 2.8, "bulk"); k.fusebox(14.9); k.pic("deliver", .6, .3, (.012, 13.0, 2.0) if 0 else (.012, 12.6, 1.8)); k.camera(7.0, 4.1, 20); k.prop("dumpster", (1.2, 17.2, 0)); k.prop("dumpster", (1.2, 20.2, 0)); [k.box((.05, 23.6, .05), (.01, 11.8, z), "@black") for z in (4.75, 8.2)]; k.pipe(22.9, 0, B - .3, "@grey"); k.meters(15.0, 2.9, 2, 1) if 0 else None; k.pic("cctv", .3, .22, (.012, 7.0, 2.4))
    k.quad((-12.4, -wy, B - .02), (xl, -wy, B - .02), (xl, wy, B - .02), (-12.4, wy, B - .02), "Roof_Gravel"); [k.box(sz, p, GR, bevel=.02) for sz, p in (((.3, 2 * wy, .5), (-12.25, 0, B + .2)), ((4.4, .3, .5), (-10.3, wy - .15, B + .2)), ((4.4, .3, .5), (-10.3, .15 - wy, B + .2)))]
    # columns under the overhang
    for x, y in [(xo(y) - .9, y) for y in (-11.4, -6.6, 6.6, 11.4)] + [(-xo(y) + .5, y) for y in (-7.2, 0, 7.2) if 0]: k.lathe([(.62, 0), (.62, .12), (.52, .16), (.46, 5.5), (.52, 7.6), (.8, 8.6), (.95, B - .02)], (x, y, 0), CW, 28); k.cyl(.53, .05, (x, y, 2.6), MD, 28, caps=False)
    for x in (9.4, 11.4):
        for y in np.arange(-10.5, 11, 2.1):
            if x < xo(y) - .8: k.cyl(.12, .03, (x, y, B - .03), "Lamp_Warm", 14)
    # canopy: a small sail over the entrance
    V = []; nu, nv = 8, 12
    for i in range(nu + 1):
        for j in range(nv + 1): t, v = i / nu, -1 + 2 * j / nv; V.append((xl + .1 + 7.0 * t * (1 - .16 * v * v), v * (3.6 - .7 * t), 3.75 + .25 * t + 1.5 * t**2.2 + .35 * abs(v)**2))
    F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]; k.add(V, F, MP, smooth=True); k.add([(x, y, z - .14) for x, y, z in V], [f[::-1] for f in F], CW, smooth=True); rim = [j for j in range(nv + 1)][::-1] + [i * (nv + 1) for i in range(1, nu + 1)] + [nu * (nv + 1) + j for j in range(1, nv + 1)] + [i * (nv + 1) + nv for i in range(nu - 1, 0, -1)]; k.sweep([(-.06, -.17), (.08, -.17), (.08, .05), (-.06, .05)], [V[i] for i in rim], MP, True)
    [k.tube([(xl + 4.8, s_ * 2.2, 5.0), (xl + .2, s_ * 2.6, 8.2)], .03, "@chrome", 6) for s_ in (-1, 1)]; [k.cyl(.09, .02, (xl + 1.4 + i * 1.5, s_ * 1.4, 3.66 + .05 * i + (.18 * i)**2 * 1.5 - .02), "Lamp_Warm", 12) for i in range(3) for s_ in (-1, 1)]
    # plaza edge: name wall, planters with trees, bollards
    k.box((.7, 6.4, .7), (13.2, -9.4, .35), GR, bevel=.04); k.text("VELA", 1.75, (13.05, -9.4, .7), "Lamp_Inside", MP, .22, space=1.1); k.box((.05, 5.8, .05), (13.58, -9.4, .12), "Lamp_Warm")
    k.box((1.5, 6.4, .5), (12.9, 9.4, .25), GR, bevel=.04); k.box((1.2, 6.1, .02), (12.9, 9.4, .5), "@soil"); [k.plant("tree", (12.9, 7.4 + i * 2.6, .5), 4.2) for i in range(2)]; [k.plant(q, (12.9 + .3 * (-1)**i, 6.6 + i * .8, .5), .6) for i, q in enumerate(("fern", "agave", "flower", "fern", "bush", "agave", "flower", "fern"))]
    for y in (-5.2, -3.4, 3.4, 5.2): k.bollard(14.0, y, "@char", .85, .09); k.cyl(.093, .06, (14.0, y, .68), "Lamp_Warm", 12, caps=False)
    k.bench((11.6, 9.4, 0), 180, 2.4, "@wood", "@char", False); k.box((.12, 1.0, 2.2), (9.4, -3.2, 1.1), "@char", bevel=.02); k.pic("directory", .84, 1.26, (9.465, -3.2, 1.35)); k.box((5.6, 3.0, .014), (xl + 3.9, 0, .012), "@navy")
    k.prop("trash_bin", (12.4, -4.4, 0)); k.prop("planter_long", (10.4, 4.6, 0), 90); k.point("door", xl + 2.4, 0, 0); k.point("dock", -15, 9.7 - wy if 0 else wy - 9.7, 0, 180); k.point("garage", -15.5, wy - 3.9, 0, 180); k.point("bench_1", 11.6, 8.8, 0, 180); k.point("bench_2", 11.6, 10, 0, 180)
    k.light("rect", (11, 0, 4.6), 1500, "ffdcaa", 11, size=(3, 3)); k.light("rect", (10.4, -8.5, B - .4), 1500, "ffdcaa", 14, size=(1.5, 5)); k.light("rect", (10.4, 8.5, B - .4), 1500, "ffdcaa", 14, size=(1.5, 5)); k.light("point", (2.5, 0, 6.5), 2200, "ffdcaa", 14)
    k.person(11.4, 1.2); k.person(14.4, -5)
    k.done([("front", (88, -58, 18), (0, 0, 44), 33), ("street", (34, 19, 1.7), (4, -3, 22), 18), ("back", (-92, 52, 30), (0, 0, 44), 34), ("close", (23, -13, 1.7), (7, 0, 5), 24), ("lobby", (15.8, 4.5, 1.7), (2, -4, 3.2), 22), ("crown", (46, 24, 84), (0, 1, 72), 34), ("night", (78, 50, 4), (0, 0, 44), 30, 1), ("backlow", (-32, 18, 1.8), (-6, -2, 8), 24)])


# ================================================================ HALCYON CENTER: two shifted slabs of white sculpted grid, sky gardens, open crown
def tower_halcyon():
    k = DT("tower_halcyon"); k.tall = True; g = k.rng; W, GB, GO, MD, GR = "Concrete_White", "Glass_Tower_Blue", "Glass_Office", "Metal_Dark", "Stone_Granite"; k.P.update(frame=MD, metal="@lgrey", dark=MD, glass=GO, clear="Glass_Store")
    B, fh = 7.6, 3.6; F1, F2 = 13, 10; H1, H2 = B + F1 * fh, B + F2 * fh; x0, x1, y0, y1 = -.8, 11.5, -16, 16; r0, r1, s0, s1 = -12, -2.0, -8, 16
    # sky gardens: cells (bay, floor) of the front wall
    gardens = [(4, 7, 3, 2), (1, 3, 8, 2)]; skip = {(b, f) for b0, b1, f0, n in gardens for b in range(b0, b1) for f in range(f0, f0 + n)}
    k.gridwall((x1, y0), (x1, y1), B, F1, fh, 8, W, GB, skip=skip); k.gridwall((x0, y0), (x1, y0), B, F1, fh, 3, W, GB, wave=(.9, .35, 1.2)); k.gridwall((x1, y1), (x0, y1), B, F1, fh, 3, W, GB, wave=(.9, .35, 2.4)); k.gridwall((x0, y1), (x0, y0), B, F1, fh, 8, W, GB, wave=(.8, -.35, 2))
    k.gridwall((r0, s1), (r0, s0), B, F2, fh, 6, W, GB, wave=(.7, .3, 1), cap=1.1); k.gridwall((r0, s0), (r1, s0), B, F2, fh, 2, W, GB, wave=(1.4, .35, 0), pier=1.2, cap=1.1); k.gridwall((r1, s1), (r0, s1), B, F2, fh, 2, W, GB, wave=(1.4, .35, 3), pier=1.2, cap=1.1); k.facade((r1, s0), (r1, s1), B, H2 + 1.1, W)
    for f, (xa, xb, ya, yb) in enumerate([(r1, x0, s0 + 1.4, y1 - 1.4)]): k.block(xa, xb, ya, yb, 0, H2 + .6, MD, top="Roof_Gravel"); [k.box((.9, .05, H2 - B - 1), ((xa + xb) / 2, y, (H2 + B) / 2), GO) for y in (ya - .02, yb + .02)]; [k.box((.08, .1, H2 - 4), ((xa + xb) / 2, y, (H2 + 4) / 2), "Lamp_Warm") for y in (ya - .05, yb + .05)]
    for b0, b1, f0, n in gardens:                                              # recess with trees, glass behind, warm ceiling
        ya, yb = y0 + b0 * 4 + .3, y0 + b1 * 4 - .3; za, zb = B + f0 * fh, B + (f0 + n) * fh; D = 3.6; xg = x1 - D
        k.quad((xg, ya, za + .02), (x1, ya, za + .02), (x1, yb, za + .02), (xg, yb, za + .02), GR); k.quad((xg, yb, zb), (x1, yb, zb), (x1, ya, zb), (xg, ya, zb), W); k.quad((x1, ya, za), (xg, ya, za), (xg, ya, zb), (x1, ya, zb), W); k.quad((xg, yb, za), (x1, yb, za), (x1, yb, zb), (xg, yb, zb), W)
        N = k.curtain([(xg, ya), (xg, yb)], za, n, fh, GO, None, 1.4); k.mullions(N, za, zb, .07, .12, MD); k.box((.3, yb - ya, .3), (xg + .1, (ya + yb) / 2, za + fh), W)
        for b in range(b0 + 1, b1): k.box((.85, .6, zb - za), (x1 - .43, y0 + b * 4, (za + zb) / 2), W, bevel=.04)
        for b in range(b0, b1): k.box((.85, 3.4, .62), (x1 - .43, y0 + b * 4 + 2, za + fh + .31), W, bevel=.04); k.quad((x1, y0 + b * 4 + .3, zb), (x1, y0 + b * 4 + 3.7, zb), (x1, y0 + b * 4 + 3.7, zb - .02), (x1, y0 + b * 4 + .3, zb - .02), W) if 0 else None
        k.grail([(x1 - .2, ya, za + .3), (x1 - .2, yb, za + .3)], 1.0, MD, "Glass_Store"); k.edgeplant((x1 - .35, ya + .1), (x1 - .35, yb - .1), za, .9, .55, W, .0, 3, size=.8); [k.cyl(.13, .03, (xg + 1.4, y, zb - .03), "Lamp_Warm", 12) for y in np.arange(ya + 1, yb, 1.9)]; k.bench((xg + 1.0, (ya + yb) / 2 - 1, za + .02), 0, 2.2, "@wood", MD); k.table((xg + 1.2, (ya + yb) / 2 + 1.6, za + .02), .4, .74); [k.chair((xg + 1.2 + .75 * cos(a), (ya + yb) / 2 + 1.6 + .75 * sin(a), za + .02), math.degrees(a) + 180) for a in (0, 2.1, 4.2)]
    # open crown: the grid goes on without glass around a roof garden
    zt = H1 + 7.6; k.quad((x0, y0, H1), (x1, y0, H1), (x1, y1, H1), (x0, y1, H1), "Roof_Gravel"); pz = lambda a, b, n: [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    for a, b, n in (((x1 - .42, y0 + .3), (x1 - .42, y1 - .3), 8), ((x0 + .42, y0 + .3), (x0 + .42, y1 - .3), 8)):
        for i, (x, y) in enumerate(pz(a, b, n)): k.box((.85, .6, 7.6), (x, y, H1 + 3.8), W, bevel=.03)
        k.box((.85, 32, .75), (a[0], 0, H1 + .375), W, bevel=.03); k.box((.8, 31.9, .5), (a[0], 0, H1 + 3.9), W, bevel=.03); k.box((.95, 32.1, .95), (a[0], 0, zt - .47), W, bevel=.05); k.box((.05, 30.6, .05), (a[0], 0, zt - 1.0), "Lamp_Warm")
    for y in (y0 + .3, y1 - .3):
        for i in (1, 2): k.box((.6, .6, 7.6), (x0 + (x1 - x0) * i / 3, y, H1 + 3.8), W, bevel=.03)
        k.box((x1 - x0 - .4, .6, .75), ((x0 + x1) / 2, y, H1 + .375), W, bevel=.03); k.box((x1 - x0 - .4, .55, .5), ((x0 + x1) / 2, y, H1 + 3.9), W, bevel=.03); k.box((x1 - x0 - .2, .7, .95), ((x0 + x1) / 2, y, zt - .47), W, bevel=.05)
    [k.box((x1 - x0 - 1.4, .3, .7), ((x0 + x1) / 2, y0 + 4 * i, zt - .5), W) for i in range(1, 8)]
    k.block(1.4, 8.2, -8.6, 7.4, H1, H1 + 4.8, MD, {"X": [(1 + i * 5.0, 5.4 + i * 5.0, .5, 4.2, k.louvers("@lgrey", .16)) for i in range(3)], "x": [(1 + i * 5.0, 5.4 + i * 5.0, .5, 4.2, k.louvers("@lgrey", .16)) for i in range(3)]}, .25, None, "Roof_Gravel"); k.hvac((3.4, -4, H1 + 4.8), 90); k.hvac((3.4, 2, H1 + 4.8), 90); k.mast((6.6, 5.5, H1 + 4.8), 11, .1); k.bmu((9.6, 11.4, H1), 60)
    k.text("HALCYON", 1.9, (x1 + .06, 0, zt - 1.15 + .0), "Lamp_Inside", MD, .16, space=1.25, gap=.08) if 0 else k.text("HALCYON", 2.6, (x1 + .02, 0, H1 + 4.6), "Lamp_Inside", MD, .2, space=1.3)
    k.box((.06, 21, .12), (x1 - .05, 0, H1 + 4.48), MD); [k.plant("tree", (9.9, y, H1), 3.0, (.5, .7, "@white"), 260) for y in (-13, -10, 9)]
    # rear slab roof: cooling towers, terrace
    k.quad((r0, s0, H2), (r1, s0, H2), (r1, s1, H2), (r0, s1, H2), "Roof_Gravel"); I = [(r0, s0), (r1, s0), (r1, s1), (r0, s1)]; k.add([(*p, H2) for p in inset(I, .3)] + [(*p, H2 + 1.1) for p in inset(I, .3)], [((i + 1) % 4, i, 4 + i, 4 + (i + 1) % 4) for i in range(4)], W); k.prism(inset(I, -.04), H2 + 1.1, H2 + 1.2, W, top=False, bottom=False); k.add([(*p, H2 + 1.2) for p in inset(I, -.04)] + [(*p, H2 + 1.2) for p in inset(I, .34)], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], W)
    for y in (-3.4, .6): k.block(-10.4, -6.6, y - 1.5, y + 1.5, H2 + .4, H2 + 3.2, "@lgrey", {c: [(.4, 2.6, .3, 1.7, k.louvers("@grey", .15))] for c in "Xx"}, .15, None, "@lgrey"); k.cyl(1.15, .7, (-8.5, y, H2 + 3.2), "@grey", 24, r2=1.25, caps=False); k.cyl(1.14, .02, (-8.5, y, H2 + 3.4), "@tar", 24); [k.box((2.2, .06, .06), (-8.5, y, H2 + 3.85), "@lgrey", yaw=a) for a in (0, 60, 120)]
    k.rooftop(-11, -3.5, 4, 15, H2, 2, "@lgrey"); k.stairhead((-4.6, -5.4, H2), 2.6, 3.2, 2.7, W); [k.tube([(-5.8, y, H2 + 1.2), (-3.2, y, H2 + 1.2), (-3.2, y, H2 + .2)], .14, "@steel", 10) for y in (-3.0, .2)]
    # ---- base: branching columns, arcade, lobby, cafe, studio
    k.quad((x0, y1, B), (x1, y1, B), (x1, y0, B), (x0, y0, B), W); xl = 7.4
    def branch(x, y, d, along):                                                # two arms meet in one foot
        P = [(-.36, -.3), (.36, -.3), (.36, .3), (-.36, .3)]
        for q in (-1, 1): e = (x + (q * d if not along else 0), y + (q * d if along else 0)); b = (x + (q * .3 if not along else 0), y + (q * .3 if along else 0)); k.sweep(P if along else P, [(b[0], b[1], 1.9), (e[0], e[1], B + .1)], W, up=(1, 0, 0) if along else (0, 1, 0))
        k.box((.8, 1.25, 2.3) if along else (1.25, .8, 2.3), (x, y, 1.15), W, bevel=.06, taper=.98); k.box((1.0, 1.45, .25) if along else (1.45, 1.0, .25), (x, y, .12), GR, bevel=.03)
    for y in (-14, -6, 6, 14): branch(x1 - .42, y * .985, 1.9, True)
    k.box((.82, 1.5, .5), (x1 - .42, 0, B - .1), W, bevel=.05)
    for y in np.arange(-15, 15.1, 1.5): k.box((3.2, .14, .28), ((xl + x1) / 2 + .1, y, B - .14), W)
    for y in np.arange(-14.25, 15, 3): k.cyl(.14, .03, ((xl + x1) / 2 + .2, y, B - .03), "Lamp_Warm", 14)
    studio = lambda k, w, d, h: ([(k.box((1.4, .7, .05), (-1.6 - 1.6 * (i % 2), 1.0 + 1.5 * (i // 2), .74), "@wood"), k.box((.04, .5, .32), (-1.6 - 1.6 * (i % 2), 1.0 + 1.5 * (i // 2), 1.0), "@black"), k.box((.03, .46, .28), (-1.575 - 1.6 * (i % 2), 1.0 + 1.5 * (i // 2), 1.0), "Screen_Blue" if 0 else "@sky"), k.chair((-1.6 - 1.6 * (i % 2), 1.5 + 1.5 * (i // 2), .01), -90, "plastic", "@char")) for i in range(int(w / 1.5) * 2 - 2)], k.pic("art3", 2.2, 2.2, (-d + .04, w * .3, 2.2), 0, "@black"), k.pic("books", 2.6, .9, (-d + .04, w * .72, 1.6)), k.plant("banana", (-.7, .6, .01), 1.8, (.26, .45, "@white")), k.plant("palm", (-.7, w - .7, .01), 1.7, (.26, .45, "@terra")))
    from apts import fit_bakery
    ops = [(.8, 9.2, .02, 5.2, k.shopfront(fit_bakery, 5.6, MD, .4, GR, 1.7, 3.6, 1.2, wall="@terra2", floor="@ivory")), (10.6, 21.4, .02, B - .7, None), (22.8, 31.2, .02, 5.2, k.shopfront(studio, 1.6, MD, .4, GR, 1.7, 4.2, 1.2, wall="@white", floor="@grey"))]
    k.facade((xl, y0), (xl, y1), 0, B, GR, ops, .3)
    with k.at((xl - .2, 0, 0)):
        for a, b in ((-5.4, -1.9), (1.9, 5.4)): k.box((.14, b - a, .25), (0, (a + b) / 2, .125), GR); [k.box((.16, .07, B - .7), (0, y, (B - .7) / 2), MD) for y in np.linspace(a, b, 3)]; k.quad((0, a, .25), (0, b, .25), (0, b, B - .75), (0, a, B - .75), "Glass_Store"); [k.box((.12, b - a, .08), (0, (a + b) / 2, z), MD) for z in (3.4, B - .74)]
        k.quad((0, -1.9, 3.3), (0, 1.9, 3.3), (0, 1.9, B - .75), (0, -1.9, B - .75), "Glass_Store"); k.box((.16, 3.9, .14), (0, 0, 3.3), MD); [k.box((.3, .45, 3.3), (0, q * 1.7, 1.65), GR) for q in (-1, 1)]; k.revolving((.1, 0, 0), 0, 1.4, 2.8, MD)
    with k.at((xl - .25, -5.4, 0)): k.room(-7, -.1, 0, 10.8, 0, B - .7, "@white", "@ivory", "@white", False); fit_tower_lobby(k, 10.8, 6.9, B - .8, "@navy", "art2")
    k.box((3.4, 7.2, .3), (xl + 2.0, 0, 3.75), W, bevel=.06); k.box((3.1, 6.9, .03), (xl + 2.0, 0, 3.59), "@wood"); [k.cyl(.1, .02, (xl + 1 + 1.2 * i, y, 3.565), "Lamp_Warm", 12) for i in range(3) for y in (-2.2, 0, 2.2)]; k.text("HALCYON CENTER", .55, (xl + 3.66, 0, 3.92), "Lamp_Inside", MD, .08, space=1.05)
    with k.face((xl, y0), (xl, y1)):
        k.sign("Sign_DT_Cafe", 3.6, .6, (.1, 5.0, 5.75)); [k.lamp_wall(y, 2.8, "box") for y in (.4, 9.9, 22.1, 31.6)]; k.awning(8.6, 1.5, .5, (.02, 5.0, 3.75), "@terra2") if 0 else None; k.pic("menu", .56, .84, (.012, 9.9, 1.6)); [k.prop("patio_set", (1.9, y, 0), y * 40) for y in (1.6, 4.0, 8.0)]; k.pic("hours", .3, .45, (-.1, 6.95, 1.5)) if 0 else None; [k.planter(1.6, .45, .6, (3.6, y, 0), "@char", ("bush", "fern"), size=.6, step=.45) for y in (4.2, 6.0)]; k.pic("directory", .84, 1.26, (.012, 22.1, 1.5))
    for y in (-13.2, 13.2): k.box((1.7, 4.4, .5), (13.1 - .9, y, .25), GR, bevel=.04) if 0 else None
    for y in (-10, 10): k.planter(4.6, 1.2, .5, (12.6, y, 0), GR, ("agave", "flower", "fern", "bush"), size=.7, step=.6); [k.plant("tree", (12.6, y + q, .5), 4.2) for q in (-1.3, 1.3)]
    for i, c in enumerate(("@blue", "@coral", "@yellow")): k.flag((12.9, -4.4 + i * 1.5 if 0 else 3.6 + i * 1.3, 0), c, 9.5, 35)
    for y in (-2.8, -1.4, 1.4, 2.8): k.bollard(13.4, y, "@char", .85, .09); k.cyl(.093, .06, (13.4, y, .68), "Lamp_Warm", 12, caps=False)
    k.box((5, 3, .014), (xl + 2.9, 0, .012), "@navy"); k.bench((9.4, 12.2, 0), 0, 2.2, "@wood", "@char", False); k.bench((9.4, 8.6, 0), 0, 2.2, "@wood", "@char", False)
    # sides and back of the base
    for a, b, fl in (((x0, y0), (xl, y0), 0), ((xl, y1), (x0, y1), 1)):
        k.facade(a, b, 0, B, GR, [(.8, 7.2, .8, 5.6, k.win(MD, GO, 5, False, .07, .2, transom=1.6))], .35)
        with k.face(a, b): k.planter(5.6, .8, .5, (.9, 4, 0), W, ("agave", "fern", "bush"), size=.7, step=.6)
    for y in (y0 + .3, y1 - .3): k.box((.85, .6, B), (x1 - .43, y, B / 2), W, bevel=.03) if 0 else None
    k.facade((r0, s1), (r0, s0), 0, B, GR, [(1, 5.6, 0, 3.8, k.roller("@lgrey")), (6.6, 11.2, 1.1, 4.0, k.roller("@lgrey")), (12.4, 13.6, 0, 2.4, k.door("@lgrey")), (15, 22.6, .7, 3.4, k.louvers()), (1, 11.2, 4.8, 6.9, k.win(MD, GO, 8, False, .07, .2)), (13, 22.6, 4.8, 6.9, k.win(MD, GO, 8, False, .07, .2))], .35); k.facade((r0, s0), (r1, s0), 0, B, GR, [(1, 4.4, 0, 3.4, k.roller(MD)), (5.6, 9, .8, 5.6, k.louvers())], .35); k.facade((r1, s1), (r0, s1), 0, B, GR, [(1, 4.4, .8, 5.6, k.win(MD, GO, 3, False, .07, .2, transom=1.6)), (6, 7.2, 0, 2.4, k.door("@lgrey"))], .35); k.facade((x0, s0 + 1.4), (x0, y0), 0, B, GR, [(2, 5, 1.2, 4.6, k.louvers())], .35); k.facade((x0, y1), (x0, y1 - 1.6), 0, B, GR); k.facade((r1, s0), (r1, s1), 0, B, GR)
    with k.face((r0, s1), (r0, s0)): k.box((1.4, 5.2, 1.0), (.7, 8.9, .5), W, bevel=.03); [k.box((.12, .3, .5), (1.44, 8.9 + q, .6), "@black", bevel=.02) for q in (-1.9, 0, 1.9)]; [k.bollard(.9, y) for y in (.6, 6.0, 12.0)]; k.box((1.4, 10.8, .16), (.7, 6.1, 4.3), MD, bevel=.02); [k.box((.3, .9, .05), (.8, y, 4.2), "Lamp_Warm") for y in (3.3, 8.9)]; k.fusebox(14.3); k.lamp_wall(13.0, 2.8, "bulk"); k.pic("deliver", .6, .3, (.012, 11.8, 1.8)); k.camera(6.1, 4.0, 20); k.prop("dumpster", (1.2, 17, 0)); k.prop("dumpster", (1.2, 20, 0)); k.pipe(23.6, 0, B, "@grey")
    with k.face((r1, s1), (r0, s1)): k.lamp_wall(5.4, 2.8, "bulk"); k.meters(8.6, 1.5, 3, 2); k.pic("staff", .5, .25, (.012, 5.4, 1.6))
    k.prop("trash_bin", (12.6, 5.4 - .2 - .4 if 0 else -5.4, 0)); k.point("door", xl + 2.4, 0, 0); k.point("shop_cafe", xl + 1.4, y0 + 7.0, 0); k.point("shop_studio", xl + 1.4, y0 + 25.0, 0); k.point("dock", r0 - 3, 7.1, 0, 180); k.point("garage", r0 - 3.5, 12.7, 0, 180); k.point("bench_1", 9.4, 12.2, 0); k.point("bench_2", 9.4, 8.6, 0)
    k.light("rect", (xl + 2, 0, 3.4), 1400, "ffdcaa", 10, size=(2.5, 5)); k.light("rect", (9.6, -10.5, B - .4), 1500, "ffdcaa", 13, size=(1, 7)); k.light("rect", (9.6, 10.5, B - .4), 1500, "ffdcaa", 13, size=(1, 7)); k.light("point", (4, 0, 5.4), 1600, "ffdcaa", 12); k.light("point", (9.6, -9, H1 + 3), 1500, "ffdcaa", 14); k.light("point", (9.6, 6, H1 + 3), 1500, "ffdcaa", 14)
    k.person(11, 1.2); k.person(13.8, -7)
    k.done([("front", (72, -46, 14), (0, 0, 31.5), 34), ("street", (32, 19, 1.7), (4, -3, 17), 19), ("back", (-74, 46, 24), (0, 0, 30), 34), ("close", (22, -13, 1.7), (7, 0, 4.4), 24), ("lobby", (16, 6, 1.7), (6, -3, 3), 22), ("crown", (40, 24, 58), (2, 0, 51), 32), ("night", (62, 38, 4), (0, 0, 31.5), 30, 1), ("mid", (26, 10, 26), (8, 2, 24), 34)])


# ================================================================ ATRIUM 12: bronze terraces full of plants, a glass cascade with a lit lantern on top
def tower_atrium():
    k = DT("tower_atrium"); k.tall = True; g = k.rng; GZ, BD, LS, WT, GO = "Glass_Tower_Bronze", "Metal_BronzeDark", "Stone_Lime", "Wood_Teak", "Glass_Office"; k.P.update(frame=BD, metal="@lgrey", dark=BD, glass=GO, clear="Glass_Store")
    B, fh = 6.2, 3.6; c0, c1 = -9.2, -4.2; Z1, Z2, Z3, Z4 = B + 3 * fh, B + 6 * fh, B + 9 * fh, B + 11 * fh
    rr = lambda x0, x1, y0, y1, r=1.6: rounded_rect(x0, x1, y0, y1, r, 4)
    A = rr(-17, 17, -13, 13); i = max(range(len(A)), key=lambda q: (A[q][0] > 16.99) * (100 - abs(A[q][1] + 11.4))); A = A[:i + 1] + [(17, c0), (9, c0), (9, c1), (17, c1)] + A[i + 1:]
    blocks = [(A, B, 3), (rr(-17, 12, -13, 9), Z1, 3), (rr(-17, 7, -13, 5), Z2, 3), (rr(-17, 1.5, -13, 1), Z3, 2)]
    for bi, (P, z0, nf) in enumerate(blocks):
        C = P + [P[0]]; z1 = z0 + nf * fh; N = k.curtain(C, z0, nf, fh, GZ, None, 1.5); k.mullions(N[:-1], z0, z1, .055, .16, BD, skip=lambda i: i % 2); k.mullions(N[:-1], z0, z1, .07, .5, BD, skip=lambda i: i % 2 == 0)
        for f in range(nf + 1):
            z = z0 + f * fh; k.ledge(P, z + .1, .72, .42, LS, closed=True)
            if f < nf: k.ledge(P, z + fh - .62, .62, .05, BD, closed=True); k.ledge(P, z + fh - .86, .52, .05, BD, closed=True); k.ledge(P, z + .95, .1, .08, BD, closed=True)
        k.add([(*p, z1 + .1) for p in P], [tuple(range(len(P)))], WT if bi < 3 else "Roof_Gravel"); k.add([(*p, z0 - .32) for p in inset(P, -.7)], [tuple(range(len(P)))[::-1]], WT)
    # ---- terraces: planters along the edges, trees, seats, pergolas
    def terrace(z, x0, x1, y0, y1, xb, yb, far):
        """L-shaped roof: front strip xb..x1, side strip yb..y1; corners rounded by 1.6."""
        k.far = far; k.edgeplant((x1, c1 + .3), (x1, y1 - 1.7), z, tree=5); k.edgeplant((x1, y0 + 1.7), (x1, c0 - .3), z, tree=3); k.edgeplant((x1 - 1.7, y1), (x0 + 1.7, y1), z, tree=7); k.far = False
        for a in (45,): k.plant("tree", (x1 - 1.4, y1 - 1.4, z), 3.2, (.55, .8, LS), 260)
        k.box((.05, y1 - c1 - 2, 1.0), (x1 - 1.0, 0, z - 9), BD) if 0 else None
    zz = .1; terrace(Z1 + zz, -17, 17, -13, 13, 12, 9, False); terrace(Z2 + zz, -17, 12, -13, 9, 7, 5, True); terrace(Z3 + zz, -17, 7, -13, 5, 1.5, 1, True)
    k.far = True; k.edgeplant((1.5, c1 + .3), (1.5, -.7), Z4 + zz, tree=0); k.edgeplant((-.2, 1), (-15.4, 1), Z4 + zz, tree=6); k.edgeplant((-17, -.7), (-17, -11.4), Z4 + zz, tree=0); k.far = False
    for z, x0, y0, y1 in ((Z1 + zz, 12.8, 0, 8), (Z2 + zz, 7.8, -3.2, 4), (Z3 + zz, 2.3, -3.4, .4)):   # furniture between planters and glass
        k.chair((x0 + .6, y0 + 1.0, z), 0, "sofa", g.choice(("@cream", "@olive", "@terra"))); k.table((x0 + 1.7, y0 + 1.0, z), .42, .42); k.chair((x0 + 1.0, y0 + 3.0, z), -30, "lounge", "@cream"); y1 - y0 > 6 and (k.table((x0 + 1.4, y0 + 5.6, z), .55, .74), [k.chair((x0 + 1.4 + .9 * cos(a), y0 + 5.6 + .9 * sin(a), z), math.degrees(a) + 180) for a in (0, 1.6, 3.1, 4.7)])
    for z, x0, x1, y0 in ((Z1 + zz, -13, 9, 9.6), (Z2 + zz, -13, 5, 5.6), (Z3 + zz, -12, 0, 1.6)):       # pergolas on the side strips
        xs = np.linspace(x0, x1, 6); [k.box((.12, .12, 2.7), (x, y0 + 2.1, z + 1.35), BD) for x in xs]; k.box((x1 - x0 + .5, .1, .2), ((x0 + x1) / 2, y0 + 2.1, z + 2.75), BD); k.box((x1 - x0 + .5, .1, .2), ((x0 + x1) / 2, y0 + .1, z + 2.75), BD); n = int((x1 - x0) / .55); [k.box((.06, 2.6, .14), (x0 + (x1 - x0) * i / n, y0 + 1.1, z + 2.92), WT) for i in range(n + 1)]; [k.trail((x + .5, y0 + 2.2, z + 2.85), (x + 2.2, y0 + 2.2, z + 2.85), 1.0, 7) for x in xs[:-1:2]]; [k.bench((x + 1.2, y0 + .5, z), 90, 1.8, "@wood", "@dbrown") for x in xs[:-1:2]]; [k.box((.5, .06, .05), (x + 1.2, y0 + 1.1, z + 2.84), "Lamp_Warm") for x in xs[:-1]]
    # ---- the glass cascade
    xs0, zs0, xs1, zs1 = 17.35, 20.2, 1.5, 49.0; sl = lambda x: zs0 + (xs0 - x) / (xs0 - xs1) * (zs1 - zs0); GC = "Glass_Store"; ym = (c0 + c1) / 2
    n = 5; [k.quad((xs0, c0 + (c1 - c0) * i / n, B + .4), (xs0, c0 + (c1 - c0) * (i + 1) / n, B + .4), (xs0, c0 + (c1 - c0) * (i + 1) / n, zs0), (xs0, c0 + (c1 - c0) * i / n, zs0), GC) for i in range(n)]; [k.box((.22, .08, zs0 - B - .3), (xs0, c0 + (c1 - c0) * i / n, (zs0 + B + .3) / 2), BD) for i in range(n + 1)]; [k.box((.28, c1 - c0, .12), (xs0, ym, z), BD) for z in np.arange(B + .5, zs0, 1.8)]
    m = 14; sx = np.linspace(xs0, xs1, m + 1); L = math.hypot(xs0 - xs1, zs1 - zs0); pit = -math.degrees(math.atan2(zs1 - zs0, xs0 - xs1))
    for a, b in zip(sx, sx[1:]): [k.quad((a, c0 + (c1 - c0) * i / n, sl(a)), (a, c0 + (c1 - c0) * (i + 1) / n, sl(a)), (b, c0 + (c1 - c0) * (i + 1) / n, sl(b)), (b, c0 + (c1 - c0) * i / n, sl(b)), GC) for i in range(n)]
    for i in range(n + 1): e = i in (0, n); w, d = (.17, .32) if e else (.05, .14); k.sweep([(-w, -d), (w, -d), (w, .1), (-w, .1)], [(xs0, c0 + (c1 - c0) * i / n, zs0 - .15), (xs1, c0 + (c1 - c0) * i / n, zs1)], BD); e and k.box((.34, .34, zs0 - B), (xs0, c0 + (c1 - c0) * i / n, (zs0 + B) / 2), BD, bevel=.03)
    for x in sx: k.box((.16, c1 - c0, .26), (x, ym, sl(x) - .12), BD)
    for y in (c0 - .02, c1 + .02):                                              # side glass over the terraces, light line
        for xa, xb, z in ((12, xs0, Z1), (7, 12, Z2), (xs1, 7, Z3)): V = [(xa, y, z + .1), (xb, y, z + .1), (xb, y, sl(xb) - .2), (xa, y, sl(xa) - .2)]; k.add(V, [(0, 1, 2, 3)] if y < ym else [(3, 2, 1, 0)], GC); [k.box((.09, .1, max(.1, sl(x) - z - .2)), (x, y, (sl(x) + z) / 2), BD) for x in np.arange(xa + .1, xb, 1.7)]; k.box((xb - xa, .12, .14), ((xa + xb) / 2, y, z + .2), BD)
        k.tube([(xs0 + .1, y, B + .5), (xs0 + .1, y, zs0), (xs1, y, zs1 + .18)], .05, "Lamp_Warm", 6)
    for z, xa, xb, far in ((Z1 + .1, 12, 16.6, False), (Z2 + .1, 7, 11.6, True), (Z3 + .1, 2, 6.6, True)):  # gardens under the glass
        k.far = far; [k.plant(q, (x, y, z), s_, (.36, .6, "@terra")) for q, x, y, s_ in (("banana", xb - .8, c0 + 1, 2.0), ("palm", xb - .7, c1 - 1, 2.4), ("tree", xb - 2.4, ym, 3.6), ("fern", xa + .8, c0 + .8, 1.0))]; [k.tube([(xb - 1.6, y, z + 5), (xb - 1.6, y, z + 3.4)], .008, "@black", 3) for y in (ym - 1.2, ym + 1.2)]; [k.lathe([(0, z + 3.0), (.22, z + 3.1), (.24, z + 3.3), (.05, z + 3.45)], (xb - 1.6, y, 0), "Lamp_Inside", 12) for y in (ym - 1.2, ym + 1.2)]
    k.far = False
    for f in range(4):                                                         # galleries round the void on the lower floors
        z = B + f * fh; k.box((1.6, 5, .3), (9.8, ym, z - .05), LS); k.grail([(10.55, c0, z + .1), (10.55, c1, z + .1)], 1.05, BD, GC, .06); k.trail((10.62, c0 + .2, z + .1), (10.62, c1 - .2, z + .1), 1.5, 16); k.box((.1, 4.4, .06), (10.2, ym, z - .22), "Lamp_Inside")
        if f < 3: k.box((5.6, 1.1, .22), (13.7, c0 + .55, z + fh / 2 + .4), LS) if 0 else None
    k.box((1.9, 1.9, Z1 - .5), (12.3, c0 + 1.05, (Z1 - .5) / 2), GC, faces="XYxy") if 0 else None
    [k.box((.12, .12, Z1 + 1), (12.3 + a * .9, c0 + 1.2 + b * .9, (Z1 + 1) / 2), BD) for a in (-1, 1) for b in (-1, 1)]; k.box((1.7, 1.7, 2.4), (12.3, c0 + 1.2, 9.6), "@gold", bevel=.05); k.box((1.72, 1.3, 1.7), (12.3, c0 + 1.2, 9.7), "Lamp_Inside"); [k.box((1.9, .1, .2), (12.3, c0 + 1.2 + b * .9, z), BD) for b in (-1, 1) for z in np.arange(B, Z1 + 1, fh)]
    # ---- lantern: crown of the cascade
    zl, zt = Z4, 53.4; lx0, lx1, ly0, ly1 = -6.5, 1.5, c0 - .4, c1 + .4; k.block(lx0 + .3, lx1 - .3, ly0 + .3, ly1 - .3, zl, zt, GC); [k.box((.5, .1, zt - zl - .6), (x, y, (zl + zt) / 2), BD) for x in np.linspace(lx0, lx1, 13) for y in (ly0, ly1)]; [k.box((.1, .5, zt - zl - .6), (x, y, (zl + zt) / 2), BD) for y in np.linspace(ly0, ly1, 9) for x in (lx0, lx1)]
    k.box((lx1 - lx0 + 1.2, ly1 - ly0 + 1.2, .4), ((lx0 + lx1) / 2, ym, zt), BD, bevel=.06); k.box((lx1 - lx0 + .8, ly1 - ly0 + .8, .06), ((lx0 + lx1) / 2, ym, zt - .24), WT); k.box((lx1 - lx0 + .5, ly1 - ly0 + .5, .3), ((lx0 + lx1) / 2, ym, zl + .2), BD); [k.box((.16, .16, zt - zl - 1.4), (x, y, (zl + zt) / 2), "Lamp_Inside") for x in (-5, -2.5, 0) for y in (ym - 1.4, ym + 1.4)]
    k.text("12", 4.4, (lx1 + .3, ym, zl + 2.8), "Lamp_Inside", BD, .25) if 0 else None; k.mast((-5.4, ym + 1, zt), 7, .07)
    k.rooftop(-16, -7.6, -12, 0, Z4 + .1, 3, "@lgrey", duct=False); k.stairhead((-11.5, -1.6, Z4 + .1), 2.4, 3, 2.6, LS) if 0 else None; k.bmu((-9.5, -1.8, Z4 + .1), 120) if 0 else None
    # ---- base: set-back stone ground floor, timber soffit, bronze columns, portal
    xg = 14.2; k.add([(*p, B - .33) for p in A], [tuple(range(len(A)))[::-1]], WT)
    plants = lambda k, w, d, h: ([k.plant(q, (-d + .6 + 1.1 * (j % 3), .6 + j * .85 % (w - 1), .01 + .5 * (j % 2)), .8 + .3 * (j % 3), (.2, .32, POTS[j % 6])) for j, q in enumerate(("palm", "agave", "banana", "cactus", "flower", "snake", "fern", "flower", "palm", "bush", "agave", "fern"))], k.box((.6, 2.2, .95), (-d + 1.2, w * .5, .48), "@wood", bevel=.03), [k.box((.35, w * .8, .04), (-d + .25, w / 2, z), "@wood") for z in (1.5, 2.2)], [k.plant("fern", (-d + .25, w * .15 + j * w * .14, 1.54 + .7 * (j % 2)), .4, (.1, .16, POTS[j % 6]), 9) for j in range(6)])
    gallery = lambda k, w, d, h: ([k.pic(q, s_, s_, (-d + .04, w * p, 1.9), 0, "@black") for q, s_, p in (("art1", 1.9, .2), ("art3", 1.5, .52), ("art2", 1.9, .82))], k.box((1.1, 1.1, .9), (-2.0, w * .3, .45), "@white", bevel=.01), k.lathe([(.12, .9), (.34, 1.2), (.1, 1.55), (.26, 1.8), (.05, 2.1), (0, 2.12)], (-2.0, w * .3, 0), "@bronze", 18), k.bench((-1.4, w * .65, .01), 180, 1.8, "@black", "@black", False))
    k.facade((xg, -12.4), (xg, c0 - .4), 0, B, LS, [], .3); k.facade((xg, c1 + .4), (xg, 12.4), 0, B, LS, [(.6, 7.4, .02, 4.2, k.shopfront(plants, 4.6, BD, .4, LS, 1.1, 4, 1.2, wall="@cream", floor="@terra")), (8.6, 15.6, .02, 4.2, k.shopfront(gallery, 1.0, BD, .4, LS, 1.1, 4, 1.2, wall="@white", floor="@grey"))], .3)
    with k.face((xg, -12.4), (xg, c0 - .4)):
        with k.at((.02, .25, .5)): k.greenwall(2.4, 4.9, 420)
        k.box((.5, 2.8, .5), (.25, 1.4, .25), LS, bevel=.03)
    with k.face((xg, c1 + .4), (xg, 12.4)): [k.lamp_wall(y, 2.6, "box") for y in (.3, 8.0, 15.9)]; k.neon_text("orquídea", .8, (.0, 4.0, 4.7), "Lamp_Warm", 0, "Italic"); k.text("GALERÍA 12", .5, (.02, 12.1, 4.75), BD, depth=.06, font="Light"); k.planter(3.0, .8, .5, (2.0, 2.0, 0), LS, ("fern", "flower"), size=.6) if 0 else None; k.box((.05, .62, .92), (1.3, 8.0, .52), "@dwood", yaw=8); k.pic("poster6", .56, .84, (1.33, 8.004, .54), 8)
    for y in (-12.2, -.6, 4.0, 8.4, 12.2): k.cyl(.2, B - .35, (16.4, y, 0), BD, 20, caps=False); k.cyl(.27, .1, (16.4, y, 0), LS, 20); k.cyl(.3, .12, (16.4, y, B - .46), BD, 20)
    for x in (15.2, 16.6): [k.cyl(.1, .02, (x, y, B - .345), "Lamp_Warm", 12) for y in np.arange(-2.8, 12.5, 2.2)]
    # portal and lobby
    for y in (c0 - .15, c1 + .15): k.box((4.0, .5, B + .8), (15.6, y, (B + .8) / 2), LS, bevel=.05)
    k.box((4.0, 5.8, .9), (15.6, ym, B + .35), LS, bevel=.05); k.text("ATRIUM 12", .78, (17.62, ym, B + .08), BD, depth=.07, space=1.1); [k.cyl(.11, .02, (x, y, B - .11), "Lamp_Warm", 12) for x in (14.6, 16.4) for y in (ym - 1.4, ym + 1.4)]
    xd = 13.6; [k.quad((xd, a, .02), (xd, b, .02), (xd, b, B - .1), (xd, a, B - .1), GC) for a, b in ((c0 + .1, ym - 1.6), (ym + 1.6, c1 - .1))]; k.quad((xd, ym - 1.6, 3.2), (xd, ym + 1.6, 3.2), (xd, ym + 1.6, B - .1), (xd, ym - 1.6, B - .1), GC); [k.box((.14, .09, B - .1), (xd, y, B / 2), BD) for y in (c0 + .15, ym - 1.6, ym + 1.6, c1 - .15)]; k.box((.14, 4.8, .12), (xd, ym, 3.2), BD); k.revolving((xd, ym, 0), 0, 1.4, 2.8, BD)
    k.quad((1, c0, .014), (17.6, c0, .014), (17.6, c1, .014), (1, c1, .014), "@ivory"); k.quad((9, c0, B - .2), (9, c0, 0), (9, c1, 0), (9, c1, B - .2), "@tan") if 0 else k.quad((2, c0, 0), (2, c1, 0), (2, c1, B), (2, c0, B), "@dwood"); k.quad((2, c0, 0), (2, c0, B), (13.6, c0, B), (13.6, c0, 0), "@tan"); k.quad((2, c1, 0), (13.6, c1, 0), (13.6, c1, B), (2, c1, B), "@tan"); k.quad((2, c1, B - .1), (9.2, c1, B - .1), (9.2, c0, B - .1), (2, c0, B - .1), "@white")
    k.box((.8, 2.6, 1.1), (6.0, ym, .55), LS, bevel=.04); k.pic("art1", 2.4, 2.4, (2.05, ym, 2.6), 0, "@black"); [k.box((1.2, .12, .04), (x, ym, B - .14), "Lamp_Inside") for x in (4, 6, 8)]; [k.plant("palm", (11.8, y, .02), 2.4, (.36, .6, "@terra"), 12) for y in (c1 - .8,)]; k.pic("directory", .84, 1.26, (12.6, c1 - .03, 1.6), -90)
    # ground floor sides and back
    k.facade((-16.5, -12.4), (xg, -12.4), 0, B, LS, [(u, u + 3.4, .8, 4.4, k.win(BD, GO, 3, False, .06, .2, transom=1.2)) for u in (22.6, 27)] + [(15.6, 20.6, .02, 4.4, k.win(BD, GO, 4, False, .06, .2, transom=1.2)), (12.6, 13.8, 0, 2.4, k.door("@dbrown")), (2, 10.6, 1.0, 4.0, k.louvers("@bronze"))], .35); k.facade((xg, 12.4), (-16.5, 12.4), 0, B, LS, [(u, u + 3.4, .8, 4.4, k.win(BD, GO, 3, False, .06, .2, transom=1.2)) for u in (1.0, 5.4, 9.8, 14.2)] + [(19.6, 20.8, 0, 2.4, k.door("@dbrown")), (23, 29, 1.0, 4.0, k.louvers("@bronze"))], .35)
    k.facade((-17 + .5, 12.4), (-17 + .5, -12.4), 0, B, LS, [(1.4, 6.0, 0, 3.8, k.roller(BD)), (7, 11.6, 1.1, 4.0, k.roller("@lgrey")), (12.8, 14, 0, 2.4, k.door("@dbrown")), (15.6, 23, 1.0, 4.0, k.louvers("@bronze"))], .35)
    for a, b, ys in (((-17, -12.4), (xg, -12.4), (18, 26.5)), ((xg, 12.4), (-17, 12.4), (4.8, 13))):
        with k.face(a, b): [k.planter(6.4, .9, .55, (1.0, y, 0), LS, ("fern", "agave", "bush", "flower"), size=.8, step=.65) for y in ys]; [k.lamp_wall(y, 2.6, "box") for y in ys]; k.box((.06, 31, .35), (.03, 15.6, .17), "@dbrown")
    with k.face((-16.5, 12.4), (-16.5, -12.4)): k.box((1.4, 5.2, 1.0), (.7, 9.3, .5), "@concrete", bevel=.03); [k.box((.12, .3, .5), (1.44, 9.3 + q, .6), "@black", bevel=.02) for q in (-1.9, 0, 1.9)]; [k.bollard(.9, y) for y in (1.0, 6.4, 12.4)]; k.fusebox(14.8); k.lamp_wall(13.4, 2.8, "bulk"); k.pic("deliver", .6, .3, (.012, 12.2, 1.8)); k.prop("dumpster", (1.2, 17.4, 0)); k.prop("dumpster", (1.2, 20.4, 0)); k.camera(6.5, 4.3, 20); [k.box((.3, .9, .05), (.5, y, 4.3), "Lamp_Warm") for y in (3.7, 9.3)]; k.pipe(24.3, 0, B, "@bronze")
    # plaza edge
    for y0, w in ((-1.0, 3.4), (7.4, 5.0)): k.box((.9, w, .45), (17.8, y0 + w / 2 - 1, .225), LS, bevel=.04); k.box((.6, w - .2, .05), (17.8, y0 + w / 2 - 1, .475), WT, bevel=.015)
    [k.plant("tree", (17.4, y, .0), 4.0, (.55, .7, LS)) for y in (3.5,)] ; k.plant("palm", (17.2, -11.2, 0), 2.4, (.5, .75, "@terra"), 14); k.prop("planter_long", (17.5, -3.4, 0)); k.box((3.6, 3, .014), (15.6, ym, .02), "@dbrown"); k.prop("patio_set", (15.6, 1.4, 0), 20)
    k.point("door", 16.4, ym, 0); k.point("shop_plants", 15.6, c1 + .4 + 5.2, 0); k.point("shop_gallery", 15.6, c1 + 10.6, 0); k.point("dock", -19.8, 3.1, 0, 180); k.point("garage", -20, 8.7, 0, 180); k.point("bench_1", 17.8, -.3, .5); k.point("bench_2", 17.8, 8.9, .5)
    k.light("rect", (15.6, ym, B - .4), 1400, "ffdcaa", 10, size=(2.5, 3)); k.light("point", (12.5, ym, 14), 2600, "ffcf90", 16); k.light("point", (9.5, ym, 30), 2000, "ffcf90", 14); k.light("point", (-2.5, ym, 49), 2600, "ffcf90", 16); k.light("rect", (15.6, 7, B - .5), 1100, "ffdcaa", 10, size=(1, 8))
    k.person(17.4, ym + 1.2); k.person(16, 9.6)
    k.done([("front", (58, 38, 16), (0, 0, 25), 34), ("street", (33, -21, 1.7), (6, -2, 14), 20), ("back", (-60, -36, 22), (0, 0, 23), 34), ("close", (26, 8, 1.7), (13, -1, 4.2), 24), ("lobby", (22, -4, 1.7), (12, -7, 6), 22), ("crown", (34, 20, 50), (4, -2, 34), 32), ("night", (52, 32, 4), (0, 0, 25), 30, 1), ("mid", (27, 6, 24), (9, 0, 21), 30)])


TABLE = dict(tower_vela=tower_vela, tower_halcyon=tower_halcyon, tower_atrium=tower_atrium)
if __name__ == "__main__": main(TABLE)
