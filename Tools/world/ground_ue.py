"""Editor Python: ground textures, ground materials and the ground meshes.   Tools/ue.sh py Tools/world/ground_ue.py [tex mat mesh]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
from uelib import *
want = [a for a in sys.argv[1:] if a[0] != "-"]; do = lambda n: not want or n in want
SRC = ROOT + "/SourceArt/Models/ground"; TX = D + "/Textures/T_G_"
if do("tex"):
    only = [a[4:] for a in want if a.startswith("tex=")]
    for f in sorted(os.listdir(SRC + "/tex")):
        n, k = f[:-4].rsplit("_", 1)
        if f.endswith(".png") and k in "CNM" and (not only or n in only): texture(f"{SRC}/tex/{f}", f"{TX}{n}_{k}", dict(C="color", N="normal", M="mask")[k])
    log("textures ok")

# ------------------------------------------------------------------------------------------------ the ground material
COMMON = """
#ifndef SUNSET_GROUND
#define SUNSET_GROUND
float2 GRot(float2 p, float a) { float s, c; sincos(a, s, c); return float2(p.x * c - p.y * s, p.x * s + p.y * c); }
#endif
"""
LAYER = """
float2 q = Rot > .5 ? float2(UV.y, -UV.x) : UV; q = Unit > .5 ? UV : q / Tile;
float4 c = Texture2DSample(TC, TCSampler, q), m = Texture2DSample(TM, TMSampler, q); float2 n = Texture2DSample(TN, TNSampler, q).rg * 2 - 1;
if (Break > .01)
{   // a second, turned and larger reading of the same picture hides the repeat
    float2 q2 = GRot(q * .71, .9) + .37; float k = smoothstep(.42, .58, Big.g + (m.r - .5) * .25) * Break; float4 c2 = Texture2DSample(TC, TCSampler, q2), m2 = Texture2DSample(TM, TMSampler, q2); float2 n2 = GRot(Texture2DSample(TN, TNSampler, q2).rg * 2 - 1, -.9);
    c = lerp(c, c2, k); m = lerp(m, m2, k); n = lerp(n, n2, k);
}
if (Rot > .5) n = float2(-n.y, n.x);
c.rgb *= Tint; Mask = m; Nrm = n * Bump; return c.rgb;"""
MIX = """
float3 c = C1; float4 m = M1; float2 n = N1; float r = lerp(R1.x, R1.y, saturate(m.g + (Big.b - .5) * .25)); float dirt = VC.r;
#if G_TWO
float k2 = saturate(VC.g * Two); k2 = smoothstep(0, 1, saturate((k2 * 1.7 - .35 + (Big.r - .5) * .9 + (M2.r - m.r) * .45 + (Fine.g - .5) * .3) * 1.4)) * step(.01, VC.g * Two); c = lerp(c, C2, k2); m = lerp(m, M2, k2); n = lerp(n, N2, k2); r = lerp(r, lerp(R2.x, R2.y, M2.g), k2);
#endif
c *= lerp(1, lerp(.72, 1.22, Big.r) * lerp(.88, 1.10, Fine.r), Macro);
float pud = VC.b;
#if G_LANE
float f = frac(L.x) - .5, on = L.y * step(0, L.x); float tr = exp(-pow((abs(f) - .25) / .085, 2)) * on, oil = exp(-pow(f / .11, 2)) * on; float brk = .55 + .9 * Big.g; tr *= brk; oil *= brk * (.6 + .8 * Fine.b);
c *= 1 - .20 * tr - .26 * oil; r -= .15 * tr + .06 * oil; c = lerp(c, c * .55, smoothstep(.70, .86, Fine.b + .15 * oil) * .55 * saturate(oil + .15)); pud = max(pud, tr * .35);
#endif
#if G_PAINT
float hold = m.r * .30 + Fine.a * .45 + Big.g * .25; float w = Wear + .16 * saturate(VC.r); float p = smoothstep(w - .07, w + .05, hold); float3 pc = Paint * lerp(.80, 1.02, Fine.r) * lerp(1, .74, saturate(Big.r * 1.3 - .35)); c = lerp(c * 1.05, pc, p * .96); r = lerp(r, .52, p); n *= lerp(1, .45, p);
#endif
c *= lerp(1, .58, saturate(dirt * lerp(.45, 1.25, Fine.r))); r = saturate(r + .08 * dirt);
Rough = r; Puddle = saturate(Pud * lerp(.45, 1.35, pud)); Ao = lerp(1, m.b, .8); Hgt = m.r;
float3 t = float3(n, sqrt(saturate(1 - dot(n, n)))); NW = normalize(mul(t, (MaterialFloat3x3)Parameters.TangentToWorld)); return c;"""


WETNESS = """
float wet = saturate(Wetness), up = smoothstep(.2, .85, NormalWS.z); wet *= lerp(.55, 1, up);
float4 n = Texture2DSample(Noise, NoiseSampler, P.yx / 11), n2 = Texture2DSample(Noise, NoiseSampler, P.yx / 3.1 + .37);
float level = n.r * .7 + n2.g * .3 + (.5 - Height) * .5, pud = smoothstep(.02, .10, level - (1.02 - .42 * Puddles * wet)) * step(.01, Puddles) * smoothstep(.93, .985, NormalWS.z) * saturate(wet * 1.6 - .3);
Color = BaseColor * lerp(1, lerp(.92, .42, Porosity), wet) * lerp(1, .72, pud); Rough = lerp(Roughness, max(.07, Roughness * lerp(.55, .30, up)), wet); Rough = lerp(Rough, .035, pud);
float3 N = normalize(lerp(NormalWS, float3(0, 0, 1), pud)); float d = length(P - Cam);
if (Rain > .01 && up > .2 && d < 28) { float2 r = SwRipples(P.xy, T, Rain * .9) * saturate(1.3 - d / 24) * up * lerp(.25, 1, pud) * wet; N = normalize(N + float3(-r, 0)); }
return N;"""
RUNUP = """
float s = SwShore(P.xy), o = SwOpen(P.xy), n = Texture2DSample(Noise, NoiseSampler, P.yx / 17).g; float z = P.z + .6;
float t = T / 7.5 + .24 * sin(P.x / 61 + 1.3) + .13 * sin(P.x / 23 + 4) + .04 * sin(P.x / 7.3) - .5, m = floor(t), q = t - m, r = SwHash(m), R = .20 * lerp(.5, 1, r) * lerp(.4, 1, .5 + .5 * sin(P.x / (31 + 30 * r) + r * 40));
float reach = .165 + .05 * (n - .5); float wet = o * (1 - smoothstep(reach * .75, reach * 1.35, z)); float top = R * (q < .26 ? sin(q / .26 * 1.5708) : 1);
float shine = o * (1 - smoothstep(top * .8, top + .01, z)) * lerp(1, .25, smoothstep(.45, 1, q)); float line_ = exp(-pow((z - R) / .008, 2)) * step(.26, q) * (1 - q);
float4 f = Texture2DSample(Foam, FoamSampler, P.yx / 5.3), f2 = Texture2DSample(Foam, FoamSampler, P.xy / 2.1); float left = shine * smoothstep(.2, .4, q) * (1 - smoothstep(.4, .95, q));
FoamMask = saturate(o * step(z, .4) * (line_ * (.4 + f2.r) + left * smoothstep(.62, .95, f.r + .25 * f2.r))); Shine = shine; return wet;"""
WX = "/Game/Sunset/World/Textures/"; WNOISE = WX + "T_WorldNoise" if have(WX + "T_WorldNoise") else TX + "noise_M"


def rain(g, c, r, n, por, pud, hgt):
    """Wet look and rain rings: the same rules as the world engineer's MF_Wetness, written out here because a rebuilt function breaks the materials that call it."""
    cam = g.hlsl("return P / 100;", 3, P=g.make("TruncateLWC", {"": g.node("CameraPositionWS")})); f = g.hlsl(WETNESS, 3, dict(Color=3, Rough=1), g.code("wet"), BaseColor=c, Roughness=r, NormalWS=n, Porosity=por, Puddles=pud, Height=hgt, Wetness=g.mpc("Wetness"), Rain=g.mpc("Rain"), P=g.world(), Cam=cam, T=g.node("Time"), Noise=g.tex("WorldNoise", WNOISE, "LINEAR_COLOR")); return (f, "Color"), (f, "Rough"), f


def ground_material(name, two=False, lane=False, paint=False):
    g = Graph(f"{D}/Materials/{name}", tangent_space_normal=False); P = g.world(); noise = g.tex("Noise", TX + "noise_M", "LINEAR_COLOR"); XY = g.make("ComponentMask", {"": P}, r=True, g=True, b=False, a=False)
    big = g.hlsl("float4 a = Texture2DSample(N, NSampler, P / 61), b = Texture2DSample(N, NSampler, P / 17 + .31); return float4(a.r * .6 + b.r * .4, b.g, a.b, a.a);", 4, P=XY, N=noise); fine = g.hlsl("float4 a = Texture2DSample(N, NSampler, P / 4.3), b = Texture2DSample(N, NSampler, P / 1.37 + .7); return float4(a.r, a.g, a.b, b.a);", 4, P=XY, N=noise); uv = g.uv(0)

    def layer(i, tile, tint, bump): return g.hlsl(LAYER, 3, dict(Mask=4, Nrm=2), COMMON, UV=uv, TC=g.tex(f"Color{i}", TX + "asphalt_worn_C"), TN=g.tex(f"Normal{i}", TX + "asphalt_worn_N", "NORMAL"), TM=g.tex(f"Masks{i}", TX + "asphalt_worn_M", "LINEAR_COLOR"), Tile=g.num(f"Tile{i}", tile), Tint=(g.vec(f"Tint{i}", tint), "RGB"), Bump=g.num(f"Bump{i}", bump), Break=g.num(f"Break{i}", 0), Rot=g.num(f"Rot{i}", 0), Unit=g.num(f"Unit{i}", 0), Big=big)
    a = layer(1, 4, (1, 1, 1), 1); vc = g.make("AppendVector", {"A": (g.node("VertexColor"), ""), "B": (g.node("VertexColor"), "A")}); pre = f"#define G_TWO {int(two)}\n#define G_LANE {int(lane)}\n#define G_PAINT {int(paint)}\n"
    kw = dict(C1=a, M1=(a, "Mask"), N1=(a, "Nrm"), R1=(g.vec("Rough1", (.6, .9, 0)), "RGB"), VC=vc, Big=big, Fine=fine, Macro=g.num("Macro", .6), Pud=g.num("Puddles", .5))
    if two: b = layer(2, 3, (1, 1, 1), 1); kw.update(C2=b, M2=(b, "Mask"), N2=(b, "Nrm"), R2=(g.vec("Rough2", (.7, .95, 0)), "RGB"), Two=g.num("Second", 1))
    if lane: kw.update(L=g.uv(1))
    if paint: kw.update(Paint=(g.vec("Paint", (.8, .8, .78)), "RGB"), Wear=g.num("Wear", .30))
    e = g.hlsl(pre + MIX, 3, dict(Rough=1, Puddle=1, Ao=1, Hgt=1, NW=3), **kw); c, r, n = e, (e, "Rough"), (e, "NW")
    c, r, n = rain(g, c, r, n, g.num("Porosity", .55), (e, "Puddle"), (e, "Hgt"))
    g.out(MP.MP_BASE_COLOR, c); g.out(MP.MP_ROUGHNESS, r); g.out(MP.MP_NORMAL, n); g.out(MP.MP_AMBIENT_OCCLUSION, (e, "Ao")); g.out(MP.MP_SPECULAR, g.num("Specular", .45)); return g.done()


SHORE = """
#ifndef WRAP
#define WRAP View.MaterialTextureBilinearWrapedSampler
#endif
#define RD(T, q) Texture2DSample(T##C, WRAP, q)
float2 p = P.yx; float wild = VC.r, rock = VC.g, rip = VC.b, path = VC.a, z = P.z; float up = N0.z;
float2 qa = p / 2.6, qb = GRot(p, .8) / 3.7 + .4; float k = smoothstep(.4, .6, Big.g); float3 c = lerp(RD(Sa, qa).rgb, RD(Sa, qb).rgb, k); float4 m = lerp(Texture2DSample(SaM, WRAP, qa), Texture2DSample(SaM, WRAP, qb), k); float2 n = lerp(Texture2DSample(SaN, WRAP, qa).rg * 2 - 1, GRot(Texture2DSample(SaN, WRAP, qb).rg * 2 - 1, -.8), k) * .8;
float2 qr = GRot(p, .35) / 3.2; float r_ = saturate(rip * 1.3 * smoothstep(.35, .65, Big.b)); c = lerp(c, RD(Ri, qr).rgb, r_); n = lerp(n, GRot(Texture2DSample(RiN, WRAP, qr).rg * 2 - 1, -.35) * 1.3, r_);
float2 qs = p / 5.2, qs2 = GRot(p, 2.1) / 5.9 + .3; float4 st = Texture2DSample(StM, WRAP, qs), st2 = Texture2DSample(StM, WRAP, qs2); float2 sn = (Texture2DSample(StN, WRAP, qs).rg * 2 - 1) + GRot(Texture2DSample(StN, WRAP, qs2).rg * 2 - 1, -2.1); float walk = saturate(1.15 - .7 * r_ - .75 * smoothstep(.55, .8, Big.a)) * smoothstep(-.55, -.25, z) * step(-420, P.y) * step(abs(P.x), 345) * step(P.y, -170); n += sn * walk; c *= lerp(1, lerp(.80, 1.05, min(st.r, st2.r)), walk);
c *= Tint * lerp(.86, 1.10, Big.r) * lerp(.94, 1.05, Fine.r); float r = lerp(.86, .98, m.g); float ao = m.b;
float damp = smoothstep(.02, -.42, z + (Big.g - .5) * .16) ; float wet = saturate(max(Wet, step(z, -.55))); float3 cw = lerp(RD(We, p / 3.0).rgb, RD(We, GRot(p, 1.2) / 4.1).rgb, k) * WetTint; c = lerp(c, c * float3(.60, .56, .52), damp * .8); r = lerp(r, .72, damp); n *= lerp(1, .35, wet); c = lerp(c, cw, wet); r = lerp(r, .34, wet); r = lerp(r, .10, saturate(Shine)); 
float3 cg = lerp(RD(Wi, p / 3.0).rgb, RD(Wi, GRot(p, 1.0) / 4.3).rgb, k) * WildTint; float4 mg = Texture2DSample(WiM, WRAP, p / 3.0); float g = smoothstep(.30, .62, wild + (mg.r - m.r) * .22 + (Fine.g - .5) * .55 + (Big.b - .5) * .45); c = lerp(c, cg, g); n = lerp(n, (Texture2DSample(WiN, WRAP, p / 3.0).rg * 2 - 1), g); r = lerp(r, .93, g);
float2 qk = p / 3.5; float3 ck = lerp(RD(Ro, qk).rgb, RD(Ro, GRot(p, .7) / 6.3).rgb, .45) * RockTint; float4 mk = Texture2DSample(RoM, WRAP, qk); float ro = smoothstep(.35, .55, rock + (mk.r - .5) * .35 + (Fine.g - .5) * .3 + (1 - up) * .8); float low = smoothstep(.35, -.35, z); ck *= lerp(1, float3(.34, .36, .30), low); c = lerp(c, ck, ro); n = lerp(n, (Texture2DSample(RoN, WRAP, qk).rg * 2 - 1) * 1.3, ro); r = lerp(r, lerp(.85, .5, low), ro); ao = lerp(ao, mk.b, ro);
float3 ct = RD(Tr, p / 1.6).rgb * float3(.88, .84, .76); float t_ = smoothstep(.35, .6, path + (Fine.g - .5) * .4); c = lerp(c, ct, t_); n = lerp(n, Texture2DSample(TrN, WRAP, p / 1.6).rg * 2 - 1, t_);
float f = saturate(Foam); c = lerp(c, .82, f); r = lerp(r, .6, f); c *= lerp(1, .6, smoothstep(-.7, -3.5, z)); Rough = r; Ao = lerp(1, ao, .7); NW = normalize(N0 + float3(n.y, n.x, 0) * lerp(1, .3, f)); return c;"""


def shore_material():
    g = Graph(f"{D}/Materials/M_Ground_Shore", tangent_space_normal=False); P = g.world(); noise = g.tex("Noise", TX + "noise_M", "LINEAR_COLOR"); XY = g.make("ComponentMask", {"": P}, r=True, g=True, b=False, a=False); kw = {}
    big = g.hlsl("float4 a = Texture2DSample(N, NSampler, P / 61), b = Texture2DSample(N, NSampler, P / 17 + .31); return float4(a.r * .6 + b.r * .4, b.g, a.b, a.a);", 4, P=XY, N=noise); fine = g.hlsl("float4 a = Texture2DSample(N, NSampler, P / 4.3), b = Texture2DSample(N, NSampler, P / 1.37 + .7); return float4(a.r, a.g, a.b, b.a);", 4, P=XY, N=noise)
    for k, n, parts in (("Sa", "sand", "CNM"), ("Ri", "ripple", "CN"), ("We", "sandwet", "C"), ("Wi", "wild", "CNM"), ("Ro", "rock", "CNM"), ("Tr", "gravel", "CN"), ("St", "steps", "NM")):
        for q in parts: kw[k + q] = g.tex(k + q, TX + (n if n == "steps" else ok(n)) + "_" + q, dict(C="COLOR", N="NORMAL", M="LINEAR_COLOR")[q])
    f = g.hlsl(RUNUP, 1, dict(FoamMask=1, Shine=1), g.code("water"), P=P, T=g.node("Time"), Noise=g.tex("WorldNoise", WNOISE, "LINEAR_COLOR"), Foam=g.tex("SeaFoam", WX + "T_SeaFoam" if have(WX + "T_SeaFoam") else TX + "noise_M", "LINEAR_COLOR")); w = [f, (f, "FoamMask"), (f, "Shine")]
    vc = g.make("AppendVector", {"A": (g.node("VertexColor"), ""), "B": (g.node("VertexColor"), "A")}); V = lambda n, c: (g.vec(n, c), "RGB")
    e = g.hlsl(SHORE, 3, dict(Rough=1, Ao=1, NW=3), COMMON, P=P, N0=g.node("VertexNormalWS"), VC=vc, Big=big, Fine=fine, Wet=w[0], Foam=w[1], Shine=w[2], Tint=V("SandTint", (1.0, .97, .90)), WetTint=V("WetTint", (.62, .56, .48)), WildTint=V("WildTint", (.95, 1, .85)), RockTint=V("RockTint", (.80, .78, .72)), **kw); c, r, n = e, (e, "Rough"), (e, "NW")
    c, r, n = rain(g, c, r, n, g.num("Porosity", .9), g.num("Puddles", 0), g.num("Hgt", .5))
    g.out(MP.MP_BASE_COLOR, c); g.out(MP.MP_ROUGHNESS, r); g.out(MP.MP_NORMAL, n); g.out(MP.MP_AMBIENT_OCCLUSION, (e, "Ao")); g.out(MP.MP_SPECULAR, g.num("Specular", .35)); m = g.done(); instance(f"{D}/Materials/MI_G_Shore", m)


T3 = lambda n, i=1: {f"Color{i}": TX + n + "_C", f"Normal{i}": TX + n + "_N", f"Masks{i}": TX + n + "_M"}
ok = lambda n: n if have(TX + n + "_C") else dict(lawn="gravel", wild="gravel", soil="gravel", gravel="slab", deck="slab").get(n, "slab") if have(TX + dict(lawn="gravel").get(n, "slab") + "_C") else "slab"
W3 = (1, 1, 1)
# name: (master, texture, tile, tint, rough, dict(bump, brk, macro, pud, por, rot, unit), second layer (texture, tile, tint, rough, brk, amount))
SANDY = ("sand", 2.6, (.95, .92, .86), (.85, 1), .8, .9)
MATS = dict(
    Asphalt=("Lane", "asphalt_new", 3.0, (2.75, 2.68, 2.58), (.50, .82), dict(brk=1, bump=.8, macro=.75, pud=.9), ("asphalt_worn", 4.0, (.84, .815, .785), (.56, .88), 1, 1)), AsphaltLot=("Two", "asphalt_new", 3.0, (2.45, 2.40, 2.33), (.6, .88), dict(brk=1, bump=.8, macro=.85, pud=1), ("asphalt_worn", 4.0, (.78, .76, .735), (.62, .9), 1, 1)),
    Patch=("Plain", "asphalt_new", 2.2, (1.75, 1.74, 1.74), (.6, .85), dict(brk=1, bump=1, macro=.5, pud=.5)), Gutter=("Plain", "kerb", 3.0, (.80, .78, .74), (.55, .85), dict(macro=.8, pud=1)), Kerb=("Plain", "kerb", 3.0, (1.08, 1.05, 1.0), (.6, .88), dict(macro=.7, pud=.3)), Edging=("Plain", "kerb", 3.0, (1.12, 1.08, 1.0), (.6, .88), dict(macro=.5, pud=.2)), Coping=("Plain", "kerb", 3.0, (1.55, 1.52, 1.45), (.4, .65), dict(macro=.3, pud=.6, bump=.6)),
    Slab=("Two", "slab", 3.0, (.84, .82, .79), (.62, .88), dict(macro=.75, pud=.7), SANDY[:5] + (.5,)), Drive=("Plain", "yard", 4.0, (.88, .86, .82), (.55, .85), dict(macro=.9, pud=.7)), Yard=("Plain", "yard", 4.0, (.74, .73, .70), (.5, .85), dict(macro=1, pud=.8)),
    Deco=("Two", "deco", 2.4, (.86, .84, .80), (.30, .58), dict(macro=.45, pud=.8, por=.35), SANDY), Coral=("Two", "coral", 1.6, (.98, .93, .88), (.62, .88), dict(macro=.6, pud=.6), SANDY), Luna=("Plain", "luna", 1.6, (1.02, .97, .92), (.24, .55), dict(macro=.45, pud=.7, por=.35)), Terrazzo=("Plain", "terrazzo", 2.4, (.86, .84, .82), (.14, .36), dict(macro=.3, pud=.7, por=.2)),
    Plaza=("Plain", "plaza", 3.6, (1.02, .99, .94), (.36, .68), dict(macro=.5, pud=.8, por=.4)), PlazaDark=("Plain", "plaza", 3.6, (.36, .35, .345), (.32, .62), dict(macro=.5, pud=.8, por=.35)), Tactile=("Plain", "tactile", .6, (.95, .9, .8), (.5, .8), dict(macro=.4, pud=.3)),
    Lawn=("Two", "lawn", 2.4, (.92, 1.0, .80), (.85, 1), dict(brk=1, macro=.7, pud=.15, por=.9, spec=.2), ("wild", 3.0, W3, (.9, 1), 1, 1)), Soil=("Plain", "soil", 2.0, (.9, .88, .85), (.88, 1), dict(brk=1, macro=.6, pud=.4, por=.95, spec=.25)), Gravel=("Plain", "gravel", 1.6, (.92, .90, .86), (.85, 1), dict(brk=1, macro=.5, pud=.1, por=.6)), Bed=("Plain", "gravel", 1.6, (.25, .33, .28), (.6, .9), dict(brk=1, macro=.6)),
    DeckX=("Plain", "deck", 2.0, (.95, .9, .84), (.55, .85), dict(macro=.6, pud=.3, por=.8)), DeckY=("Plain", "deck", 2.0, (.95, .9, .84), (.55, .85), dict(macro=.6, pud=.3, por=.8, rot=1)), PoolTile=("Plain", "pool", 1.0, (.85, .95, 1), (.1, .4), dict(macro=.15, pud=0, por=0)), QuayStone=("Plain", "kerb", 3.0, (.98, .94, .86), (.55, .85), dict(macro=.8, pud=.6)), QuayWall=("Plain", "quay", 5.0, (.75, .73, .68), (.6, .9), dict(macro=1, pud=0)),
    Manhole=("Plain", "manhole", 1, (.8, .8, .8), (.35, .7), dict(unit=1, macro=.4, spec=.8)), Drain=("Plain", "drain", 1, (.8, .8, .8), (.4, .75), dict(unit=1, macro=.4, spec=.8)), Grate=("Plain", "grate", 1, (.8, .8, .8), (.4, .75), dict(unit=1, macro=.4, spec=.8)), Cover=("Plain", "cover", 1, (.95, .93, .9), (.35, .7), dict(unit=1, macro=.4, spec=.8)))
PAINTS = dict(White=("e9e7de", .30), Yellow=("e2a82a", .32), Bike=("b0604a", .20), ArtCoral=("ef7056", .26), ArtYellow=("f2bb45", .26), ArtPink=("ee86a0", .26), ArtTeal=("3fa79f", .26), ArtBlue=("3f74b5", .26))
if do("mat"):
    M = dict(Plain=ground_material("M_Ground_Plain"), Two=ground_material("M_Ground_Two", two=True), Lane=ground_material("M_Ground_Lane", two=True, lane=True), Paint=ground_material("M_Ground_Paint", lane=True, paint=True))
    for n, (ms, tx, tile, tint, rough, o, *sec) in MATS.items():
        sc = dict(Tile1=tile, Bump1=o.get("bump", 1), Break1=o.get("brk", 0), Rot1=o.get("rot", 0), Unit1=o.get("unit", 0), Macro=o.get("macro", .6), Puddles=o.get("pud", .5), Porosity=o.get("por", .55), Specular=o.get("spec", .45)); ve = dict(Tint1=tint, Rough1=(*rough, 0)); te = T3(ok(tx))
        if sec: t2, ti2, tn2, r2, b2, am = sec[0]; t2 = ok(t2); sc.update(Tile2=ti2, Break2=b2, Bump2=1, Second=am); ve.update(Tint2=tn2, Rough2=(*r2, 0)); te.update(T3(t2, 2))
        instance(f"{D}/Materials/MI_G_{n}", M[ms], sc, ve, te)
    for n, (c, w) in PAINTS.items(): instance(f"{D}/Materials/MI_G_{n}", M["Paint"], dict(Tile1=4.0 if n != "Bike" else 3.0, Break1=1, Wear=w, Macro=.6, Puddles=.7), dict(Tint1=(.84, .815, .785), Rough1=(.56, .88, 0), Paint=lin(c)), T3("asphalt_worn"))
    shore_material(); log("ground materials ok")
if do("mesh"):
    mats = {n: unreal.load_asset(f"{D}/Materials/MI_G_{n}") for n in list(MATS) + list(PAINTS) + ["Shore"]}
    for f in ("town", "shore"):
        S = import_glb(f"{SRC}/{f}.glb", D + "/Meshes"); [setup_mesh(m, mats, nanite=False) for m in S.values()]; log(f, len(S), "meshes")      # no Nanite: its coarser shadow copy of a nearly flat road shades itself at sunset
