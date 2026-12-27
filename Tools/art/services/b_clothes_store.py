"""Ola Moda: boutique with a fluted pink front that ends in a wave, curved glass show windows leading to a set-back open entrance, brass frames, warm salon inside."""
from svc import *
W, D = 8, 7; XF = 6.75; XE = 4.5; Y = 7.7; ZL = 3.15; BR = "Trim_Brass"; PK = "Stucco_Pink"; IV = "Stucco_White"
RC = 1.55; YD = 1.35
def curve(s):
    """Shop window line from the outer pier to the door, s = -1 left, 1 right."""
    cx, cy = XF - RC, s * (YD + RC); return [(XF, s * 7.05)] + [(cx + RC * cos(math.radians(a)), cy - s * RC * sin(math.radians(a))) for a in np.linspace(0, 90, 10)] + [(XE, s * YD)]
wave = lambda y: 5.45 + .42 * sin((y + 8) / 16 * 2 * pi * 1.25 + 2.6) + .1 * sin(y * 1.1)


def build(k):
    k.dim = 0.32
    k.keep("Trim_Brass", Metal_White="#m_white", Plaster_Warm=IV, Concrete_White=IV, Neon_White="Lamp_Warm", Lamp_Warm="Lamp_Inside", Glass_Clear="Glass_Store")
    k.box((13.6, 15.5, .3), (-.1, 0, -.135), "Concrete_Slab"); k.floor(-6.4, XF + .12, -Y + .1, Y - .1, "Terrazzo_Pink", .024)
    # ---- fluted front with the wave on top
    ys = np.arange(-Y, Y + .001, .22); V, F = [], []
    for i, y in enumerate(ys[:-1]):
        for j in range(5): a = pi * j / 4; yy = y + .11 - .11 * cos(a); xx = XF + .32 + .085 * sin(a); V += [(xx, yy, ZL + .28), (xx, yy, wave(yy))]
    n = len(V) // 2; k.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], PK, smooth=True)
    T = [(y, wave(y)) for y in np.linspace(-Y, Y, 60)]; k.sweep([(-.36, -.04), (.14, -.04), (.17, 0), (.17, .07), (.14, .1), (-.36, .1)], [(XF + .32, y, z) for y, z in T], BR, smooth=False); k.slab([(-Y, ZL)] + [(Y, ZL)] + T[::-1], XF - .02, XF + .1, IV, IV); k.quad((XF + .1, -Y, ZL + .28), (XF + .32, -Y, ZL + .28), (XF + .32, -Y, wave(-Y)), (XF + .1, -Y, wave(-Y)), PK); k.quad((XF + .32, Y, ZL + .28), (XF + .1, Y, ZL + .28), (XF + .1, Y, wave(Y)), (XF + .32, Y, wave(Y)), PK)
    k.box((.62, 2 * Y, .3), (XF + .22, 0, ZL + .14), IV, bevel=.03); k.box((.03, 2 * Y, .05), (XF + .545, 0, ZL + .05), BR); k.tube([(XF + .56, -Y, ZL + .22), (XF + .56, Y, ZL + .22)], .018, "Neon_Pink", 6)
    k.letters("Ola", 1.5, (XF + .42, -1.9, 4.48), 0, "@ivory", BR, .09, "script", neon="Neon_Pink", tube=.024); k.letters("MODA", .62, (XF + .42, 1.95, 4.3), 0, "Lamp_Inside", BR, .1, "din", spacing=1.35)
    for s in (-1, 1):
        k.box((.8, .62, ZL + .02), (XF - .02, s * 7.38, ZL / 2), "Marble_White", bevel=.02); k.box((.84, .66, .3), (XF - .02, s * 7.38, .15), "@soot", bevel=.012); k.sconce((XF + .39, s * 7.38, 2.1), 0, BR); k.box((.03, .3, .42), (XF + .4, s * 7.38, 1.25), BR); k.pic("n_hours" if s > 0 else "po_fashion", .24, .33 if s < 0 else .3, (XF + .418, s * 7.38, 1.25))
    # ---- curved show windows
    for s in (-1, 1):
        P = curve(s); Q = P if s < 0 else P[::-1]; k.sweep([(-.24, 0), (.03, 0), (.03, .36), (-.24, .36)], [(*p, .02) for p in Q], "Marble_White"); k.sweep([(-.05, 0), (.05, 0), (.05, .05), (-.05, .05)], [(*p, .38) for p in Q], BR); k.sweep([(-.05, 0), (.05, 0), (.05, .09), (-.05, .09)], [(*p, ZL - .09) for p in Q], BR); k.add([(*p, z) for p in Q for z in (.42, ZL - .08)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(Q) - 1)], "Glass_Store", smooth=True)
        for x, y in (P[0], (XF, s * 4.95), P[1], P[-2], P[-1]): k.box((.055, .055, ZL - .4), (x, y, ZL / 2 + .18), BR)
        fl = [(XF - .1, s * 7.05)] + [(x - .1, y) for x, y in P[1:]] + [(XE - .0, s * YD), (XE, s * 7.05)]; k.prism(fl, .02, .36, "Wood_White", "@ivory")
        # what stands in the window
        k.prop("mannequin", (5.85, s * 6.2, .36), 8 * -s); k.dressform((5.75, s * 5.15, .36), "cl_floral_2" if s < 0 else "cl_floral_4", 10, "bread" if s < 0 else None); k.dressform((5.4, s * 2.9, .36), "cl_floral_3" if s < 0 else "cl_palms", s * 25, None if s < 0 else "ivory", h=.95); k.box((.5, .5, .42), (5.7, s * 4.0, .57), "@coral" if s < 0 else "@aqua", bevel=.012); k.bag((5.72, s * 4.0, .78), 20, "@teal" if s < 0 else "@crimson", 1.2); k.box((.36, .36, .22), (6.15, s * 3.5, .47), "@ivory", bevel=.01); [k.box((.24, .085, .07), (6.15, s * 3.5 + q, .62), "@" + ("red" if s < 0 else "brass"), bevel=.03) for q in (-.06, .06)]
        k.plant((5.0, s * 6.6, .36), 1.3, "@white", "palm", .18, 18); k.box((.03, 4.6, 1.5), (XE + .03, s * 4.6, 1.1), "#cl_linen") if False else k.pic("promo_1", .1, .1, (0, 0, -.1)) if False else None
        for i in range(5): y = s * (2.4 + i * 1.05); k.cyl(.06, .12, (5.6 if i else 5.1, y, ZL - .13), "@black", 10); k.cyl(.045, .01, (5.6 if i else 5.1, y, ZL - .14), "Lamp_Inside", 10)
        k.wall((XE + .02, s * 7.4) if s > 0 else (XE + .02, -7.4), (XE + .02, s * (YD + .9)) if s > 0 else (XE + .02, -(YD + .9)), .36, 1.55, .06, "@ivory") if False else k.box((.05, 4.7, 1.15), (XE + .0, s * 4.85, .95), "@ivory", bevel=.01); k.box((.07, 4.74, .04), (XE, s * 4.85, 1.54), BR)
        k.light("rect", (5.7, s * 4.4, ZL - .2), 1900, "ffdcb0", 5, 80, (-.1, 0, -1), (.4, 4), night=False)
    k.quad((XE - .3, Y - .3, ZL - .01), (XF + .3, Y - .3, ZL - .01), (XF + .3, -Y + .3, ZL - .01), (XE - .3, -Y + .3, ZL - .01), "@ivory"); k.flat("mat", 2.1, 1.0, (5.3, 0, .03)); k.box((.02, .02, .02), (0, 0, 1), BR) if False else None
    for s in (-1, 1): k.box((.12, .1, ZL), (XE, s * (YD - .0), ZL / 2), BR)
    k.box((.12, 2.7, .1), (XE, 0, 2.7), BR); k.quad((XE, -YD, 2.75), (XE, YD, 2.75), (XE, YD, ZL), (XE, -YD, ZL), "Glass_Store"); k.letters("ola", .26, (XE + .02, 0, 2.93), 0, BR, None, .01, "script"); k.pendant((5.4, 0, ZL - .01), .12, .16, BR, "globe"); k.light("point", (5.6, 0, 2.6), 600, "ffd9a8", 5)
    # ---- plain sides and back
    H = 4.7; k.wall((XF + .1, Y), (-6.65, Y), 0, H, .28, "StuccoOld_Pink", [(4.4, 6.2, 2.2, 3.2, k.o("win", cols=3, frame="Trim_White")), (8.6, 10.4, 2.2, 3.2, k.o("win", cols=3, frame="Trim_White"))], inner=IV); k.wall((-6.65, Y), (-6.65, -Y), 0, H, .28, "StuccoOld_Pink", [(1.4, 2.4, 0, 2.15, k.o("steel", mat="Metal_Teal", sign="n_staff")), (4.2, 5.6, 1.4, 2.6, k.o("hung", bars="Metal_White", blind=.6)), (7.6, 9.0, 1.4, 2.6, k.o("hung", bars="Metal_White")), (11.8, 13.2, 3.72, 4.25, k.o("louvre"))], inner=IV); k.wall((-6.65, -Y), (XF + .1, -Y), 0, H, .28, "StuccoOld_Pink", [(3.0, 4.8, 2.2, 3.2, k.o("win", cols=3, frame="Trim_White")), (7.2, 9.0, 2.2, 3.2, k.o("win", cols=3, frame="Trim_White"))], inner=IV)
    RP = [(-6.65, -Y), (XF, -Y), (XF, Y), (-6.65, Y)]; k.flat_roof(RP, H - .35, .35, .28, IV, cap=IV); [k.plinth(a, b, .4, .04, "Concrete_Slab", g) for a, b, g in (((XF - .4, Y), (-6.65, Y), []), ((-6.65, Y), (-6.65, -Y), [(1.35, 2.45)]), ((-6.65, -Y), (XF - .4, -Y), []))]; [k.band(q, H - .62, .1, .04, IV, False) for q in ([(XF - .4, Y), (-6.65, Y), (-6.65, -Y), (XF - .4, -Y)],)]
    [k.tube([(XF, y, wave(y) - .25), (XF - 1.3, y, H - .3)], .035, "Metal_Dark", 6) for y in (-6, -2, 2, 6)]
    zz = H - .35; k.rtu((-2.6, 2.4, zz), 0, (2.0, 1.4, 1.1)); k.vent((-5.2, -3.6, zz), "mushroom"); k.vent((-4.4, -5.8, zz), "goose"); k.vent((1.6, -4.6, zz), "pipe"); k.hatch((-4.6, .2, zz)); k.dish((-6, 6.2, zz), 200, .4); k.skylight((2.0, 0, zz), 1.3, 3.0); k.vent((1.2, 5.4, zz), "turbine")
    k.meters((-6.65, 1.2, 1.1), 180, 1, 3.4); k.ac_split((-6.65, 2.85, 3.1), 180); k.ac_split((-6.65, -.55, 3.1), 180); k.box((.05, 5.5, 3.26), (-6.67, -4.45, 2.13), IV); k.quad((-6.7, -1.75, .55), (-6.7, -7.15, .55), (-6.7, -7.15, 3.71), (-6.7, -1.75, 3.71), "Svc_Mural_B", True); k.goose((-6.65, -4.45, 3.95), 180, .75, light=500); k.prop("bench_wood", (-7.25, -4.45, 0), 180); [k.downpipe(-6.65, y, 0, zz, 180) for y in (7.35, -7.35)]; k.bin((-7.1, 3.9, 0), 180, "blue"); [k.carton((-7.05, 4.9 + (i % 2) * .45 - .2, .0 + (i // 2) * .34), (.42, .42, .33), i * 5, "kraft") for i in range(3)]; k.poster("po_fashion", (1.4, Y + .012, 2.3 - .3), 90, 1.3, BR); k.poster("po_movie", (3.2, -Y - .012, 1.9), -90, 1.0, BR); k.goose((1.4, Y, 3.6), 90, .5); k.cctv((XF + .1, 7.5, 3.6), -20) if False else None; k.gasmeter((-3.6, -Y, 0), -90)
    [k.plant((XF + .75, s * 6.6, 0), 1.25, "@ivory", "leafy", .28, 20) for s in (-1, 1)]
    inside(k)


def inside(k):
    IV = "Plaster_White"; k.interior(-6.3, 4.5, -7.3, 7.3, 3.6, ev_day=8.7, name="shop")
    x0, x1, yy, zc = -6.35, XE, Y - .28, 3.6; k.ceiling(x0, x1 + .4, -yy, yy, zc, IV); k.wall((x1 + .02, -yy), (x1 + .02, yy), ZL - .02, zc, .05, "@ivory")
    k.sweep([(-.0, 0), (.09, .0), (.06, .1), (.0, .14)], [(x1, -yy, zc - .15), (x0, -yy, zc - .15), (x0, yy, zc - .15), (x1, yy, zc - .15)], "@ivory") if False else None; [k.box(s, l, "@ivory", bevel=.02) for s, l in (((x1 - x0, .1, .14), ((x0 + x1) / 2, yy - .05, zc - .08)), ((x1 - x0, .1, .14), ((x0 + x1) / 2, -yy + .05, zc - .08)), ((.1, 2 * yy, .14), (x0 + .05, 0, zc - .08)))]
    k.quad((x0 + .004, -yy, 0), (x0 + .004, yy, 0), (x0 + .004, yy, zc), (x0 + .004, -yy, zc), IV); k.quad((x1, -yy + .004, 0), (x0, -yy + .004, 0), (x0, -yy + .004, zc), (x1, -yy + .004, zc), IV) if False else [k.quad(*q, IV) for q in (((x0, -yy + .004, zc), (x1, -yy + .004, zc), (x1, -yy + .004, 0), (x0, -yy + .004, 0)), ((x0, yy - .004, 0), (x1, yy - .004, 0), (x1, yy - .004, zc), (x0, yy - .004, zc)))]
    # left wall: brass rails, shelves with folded clothes, bags and hats
    for s in (-1, 1):
        for i, x in enumerate((-4.9, -2.3, .3, 2.9)):
            if s > 0 and i == 0: continue
            with k.at((x, s * (yy - .01), .024), -90 * s):
                k.box((.03, 2.3, 2.5), (.015, 0, 1.28), "Wood_White" if (i + (s > 0)) % 2 else "#cl_dots" if s < 0 else "#cl_linen"); [k.box((.05, .05, 2.6), (.05, q * 1.17, 1.3), BR) for q in (-1, 1)]; k.box((.4, 2.3, .04), (.2, 0, 2.2), "@ivory", bevel=.008); k.box((.42, 2.3, .12), (.21, 0, .06), "@ivory")
                if (i + (s > 0)) % 2 == 0:
                    k.tube([(.3, -1.1, 1.95), (.3, 1.1, 1.95)], .014, BR, 6); y = -1.0; cs = ["cl_floral_1", "cl_floral_2", "cl_floral_3", "cl_floral_4", "cl_palms", "cl_dots", "cl_linen", "cl_stripe_1"]
                    while y < 1.0: k.garment((.3, y, 1.92), k.rng.choice(cs), "dress" if i % 2 == (s > 0) else "shirt", 90 + k.rng.uniform(-10, 10), 1.12); y += .085 * k.rng.uniform(.8, 1.3)
                else:
                    for z in (.55, 1.0, 1.45, 1.85 - .02): k.box((.36, 2.25, .03), (.19, 0, z), "@ivory", bevel=.005)
                    for z in (.565, 1.015): [k.folded((.2, -.95 + j * .38, z), ["@coral", "@aqua", "@ivory", "@butter", "@teal", "@pink", "#cl_denim"], k.rng.randint(4, 8)) for j in range(6)]
                    [k.bag((.18, -.85 + j * .43, 1.465), k.rng.uniform(-12, 12), "@" + c, .85) for j, c in enumerate(("crimson", "teal", "tan", "black", "coral"))]
                for j in range(4): (k.lathe([(.2, .0), (.19, .015), (.1, .03), (.095, .1), (.05, .125), (0, .13)], (.2, -.8 + j * .55, 2.22), "@" + ("bread", "ivory", "tan", "coral")[j], 14), k.cyl(.1, .022, (.2, -.8 + j * .55, 2.25), "@" + ("red", "teal", "black", "white")[j], 14, caps=False))
                k.box((.05, 2.1, .02), (.36, 0, 2.17), "Lamp_Inside")
    # free racks, round table, bench, rug
    k.rack((1.9, -3.4, .024), 0 + 90, 1.7, None, "shirt"); k.rack((-1.1, -3.4, .024), 90, 1.7, ["cl_floral_1", "cl_floral_3", "cl_linen", "cl_palms"], "dress", 1.6); k.rack((1.9, 3.4, .024), 90, 1.7, ["cl_denim", "cl_linen", "@navy", "@tan"], "pants"); k.prop("clothes_rack", (-1.1, 3.4, .024), 90) if False else k.rack((-1.1, 3.4, .024), 90, 1.7, ["cl_stripe_1", "cl_stripe_2", "cl_stripe_3", "cl_check", "cl_palms"], "shirt")
    for x in (1.7,):
        k.lathe([(.75, .0), (.78, .03)], (x, 0, .7), "Marble_White", 32); k.cyl(.78, .035, (x, 0, .72), "Marble_White", 32); k.cyl(.55, .03, (x, 0, .3), "Marble_White", 28); [k.tube([(x + .5 * cos(a), .5 * sin(a), .02), (x + .5 * cos(a), .5 * sin(a), .72)], .016, BR, 6) for a in np.linspace(0, 2 * pi, 6)[:-1]]
        for i in range(7): a = i * .9; k.folded((x + .5 * cos(a), .5 * sin(a), .757), ["@coral", "@aqua", "@butter", "@ivory", "@pink"], 3 + i % 3, math.degrees(a)) 
        k.plant((x, 0, .757), .6, "@white", "leafy", .1, 14)
    k.flat("rug", 3.4, 2.5, (-2.6, 0 - .2, .03)); k.lathe([(.5, .06), (.55, .12), (.55, .36), (.5, .43), (0, .45)], (-2.5, -.2, .024), "@hotpink", 28); k.cyl(.48, .06, (-2.5, -.2, .024), BR, 24)
    # mirrors: big round one on the left back wall, a tall one next to the cabins
    def mirror(loc, yaw, w, h, arch=True):
        with k.at(loc, yaw):
            P = [(-w / 2, 0), (w / 2, 0), (w / 2, h - w / 2 if arch else h)] + ([(w / 2 * cos(a), h - w / 2 + w / 2 * sin(a)) for a in np.linspace(0, pi, 15)][1:-1] if arch else []) + [(-w / 2, h - w / 2 if arch else h)]; k.slab(P, .02, .045, "Trim_Chrome", False, BR); k.tube([(.045, a, b) for a, b in P], .025, BR, 6, True)
    mirror((-6.34, -.2, .12), 0, 1.5, 2.5); k.point("mirror", -4.6, -.2, .024, 180)
    # counter on the right at the back
    k.box((.62, 2.6, 1.0), (-4.1, 4.4, .53), "Marble_White", bevel=.015); [k.box((.02, .05, .92), (-3.785, 3.2 + i * .1, .53), BR) for i in range(25)]; k.box((.74, 2.74, .05), (-4.08, 4.4, 1.05), "Marble_White", bevel=.015); k.monitor((-4.15, 5.1, 1.075), 180, "s_till", .36); k.box((.2, .16, .08), (-3.95, 4.55, 1.115), "@black", bevel=.012); [k.box((.1, .3, .34), (-4.0 - i * .02, 3.5 + i * .02, 1.25), "@" + c) for i, c in enumerate(("hotpink",))]; k.letters("ola", .12, (-3.945, 3.5, 1.26), 0, "@ivory", None, .003, "script"); k.plant((-4.1, 3.95, 1.075), .4, "@aqua", "leafy", .07, 10)
    k.box((.03, 3.6, 2.4), (x0 + .02, 4.6, 1.25), "#cl_floral_1") if False else None
    for i in range(4):
        for j in range(3): k.pic("cl_floral_1", .95, .95, (x0 + .012, 3.05 + i * .95 - .0, .55 + j * .95))
    k.letters("hola, guapa", .5, (x0 + .03, 4.45, 2.6), 0, None, None, .02, "script", neon="Neon_Pink", tube=.014, width=2.9) if False else k.letters("hola", .62, (x0 + .03, 4.45, 2.15), 0, "@ivory", "@ivory", .03, "script", neon="Neon_Pink", tube=.016)
    k.point("clerk", -5.0, 4.3, .024, 0); k.point("counter", -3.2, 4.3, .024, 180); k.point("customer", -3.2, 4.3, .024, 180); k.point("door", XF + .9, 0, 0, 0)
    # fitting rooms at the back left
    for i in range(3):
        y = -6.55 + i * 1.62 + .1; [k.box((1.35, .06, 2.3), (x0 + .68, y + q * .81, 1.17), "@ivory", bevel=.008) for q in ((-1, 1) if i == 0 else (1,))]; k.tube([(x0 + 1.32, y - .8, 2.2), (x0 + 1.32, y + .8, 2.2)], .015, BR, 6); a0, a1 = (y - .75, y - .1) if i % 2 == 0 else (y - .7, y + .74); m = int((a1 - a0) / .09)
        V = [(x0 + 1.32 + (.045 if j % 2 else -.045), a0 + (a1 - a0) * j / m, z) for j in range(m + 1) for z in (.06, 2.18)]; k.add(V, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(m)] + [(2 * j + 1, 2 * j + 3, 2 * j + 2, 2 * j) for j in range(m)], "#cl_curtain", smooth=True); k.box((.03, .5, 1.6), (x0 + .02, y, 1.2), "Trim_Chrome"); k.box((.35, .5, .06), (x0 + .25, y, .5), "@tan"); k.point(f"fitting_{i + 1}", x0 + .8, y, .024, 180)
    k.box((.06, 5.0, .34), (x0 + 1.36, -4.85, 2.5), "@ivory"); k.pic("n_fit", 1.5, .27, (x0 + 1.395, -4.85, 2.5))
    for x, y in ((-2.5, -.2), (1.7, 0)): k.pendant((x, y, zc), .85, .3, BR, "dome")
    for y in (3.6, 4.4, 5.2): k.pendant((-4.1, y, zc), 1.3, .13, BR, "globe")
    for x in (-4.4, -1.2, 2.2): [(k.cyl(.07, .1, (x, s * 5.6, zc - .1), "@black", 12), k.cyl(.05, .01, (x, s * 5.6, zc - .11), "Lamp_Inside", 12)) for s in (-1, 1)]
    for x in (-3.6, 1.6): [k.light("rect", (x, s * 4.2, zc - .16), 1500, "ffd9ac", 7, 80, (0, 0, -1), (2.5, 1.5), night=False) for s in (-1, 1)]
    k.light("point", (-1.0, 0, 2.5), 1300, "ffcf98", 7, night=False); k.plant((3.7, 6.7, .024), 1.8, "@ivory", "palm", .26, 22); k.plant((-5.7, 1.5, .024), 1.6, "@ivory", "leafy", .24, 20); k.plant((3.7, -6.7, .024), 1.5, "@hotpink", "palm", .22, 20); k.cctv((x0 + .05, 6.9, 3.2), -40)


VIEWS = std_views(16, 14, 6, 1.05) + [("in_a", (3.8, 1.0, 1.75), (-5.5, -1.2, 1.3), 18, "inside"), ("in_b", (-5.6, .9, 1.8), (3, -1.5, 1.2), 17, "inside"), ("in_c", (.4, -.6, 1.75), (-5.4, 4.6, 1.3), 20, "inside")]
