"""Editor Python: the master materials of Project Sunset in /Game/Sunset/Materials.   Tools/ue.sh py Tools/art/tech/masters_ue.py [M_Surface M_Sign ...]
Light: the world is in real units (sun 110 000 lux, night about EV 2). Glowing things ask for a brightness on the SCREEN (1 = white) and a limit in nits, so they
glow at dusk, do not burn out the picture at night and are pale in the noon sun."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, ue_lib; importlib.reload(ue_lib)
from ue_lib import *
want = set(a for a in sys.argv[1:] if a[0] != "-"); do = lambda n: not want or n in want
LIB = open(HERE + "/common.hlsl", encoding="utf-8").read(); NOISE = "FX/T_Noise"

# ---- parameter collection of the world engineer; made here only when it does not exist yet
if not have(MPC):
    c = AT.create_asset("MPC_World", "/Game/Sunset/World", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); a, b = [], []
    for k, v in dict(Hour=17.5, Night=0, Wetness=0, Rain=0, WindStrength=.35, LampsOn=0).items(): p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", k); p.set_editor_property("default_value", v); a.append(p)
    for k, v in dict(WindDir=(.3, .95, 0, 0), SunDir=(-.25, -.9, .3, 0), SunColor=(1, .82, .6, 1)).items(): p = unreal.CollectionVectorParameter(); p.set_editor_property("parameter_name", k); p.set_editor_property("default_value", unreal.LinearColor(*v)); b.append(p)
    c.set_editor_property("scalar_parameters", a); c.set_editor_property("vector_parameters", b); EAL.save_loaded_asset(c, False)

GLOW = "min(Shown * InvExp, Nits)"


def seed(g): return g.once("seed", lambda: g.hlsl("return frac(P.xy * float2(.137, .211) + P.z * .073);", 2, P=g.objpos()))
def dist(g): return g.once("dist", lambda: g.hlsl("return length(P - C);", 1, P=g.world(), C=g.cam()))


def surface():
    """Everything solid. UV0 in metres (V down as glTF has it). Roughness map = place inside RoughMin..RoughMax, D.a = height, ORM.b = bare metal or bare wood."""
    g = Graph("M_Surface", usage="nanite instanced_static_meshes static_mesh skeletal_mesh"); uv = g.hlsl("return float2(UV.x, UV.y - 1) / Tile + float2(0, 1);", 2, UV=g.uv(), Tile=g.par("Tile", 2.0, "Look"))
    D, N, O = g.tex("TexD", "Generic/generic_D", uv), g.tex("TexN", "Generic/generic_N", uv, "nrm"), g.tex("TexORM", "Generic/generic_ORM", uv, "msk")
    # hides the tiling of loose ground: a turned second layer, mixed by large noise and by height
    P_, W = g.world(), g.once("wn", lambda: g.make("TextureSample", {"UVs": g.hlsl("return P.yx / 11;", 2, P=g.world())}, texture=unreal.load_asset(f"{TEX}/{NOISE}"), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS))
    uv2 = g.hlsl("return float2(dot(UV, float2(-.5148, -.8573)), dot(UV, float2(.8573, -.5148))) * .87 + float2(.37, .61);", 2, UV=uv); D2, N2, O2 = (g.make("TextureSample", {"UVs": uv2, "Tex": g.once("o" + k, lambda k=k, a=a, t=t: g.obj(a, k, t))}, sampler_type=dict(col=ST.SAMPLERTYPE_COLOR, nrm=ST.SAMPLERTYPE_NORMAL, msk=ST.SAMPLERTYPE_MASKS)[t], sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS) for k, a, t in (("TexD", "Generic/generic_D", "col"), ("TexN", "Generic/generic_N", "nrm"), ("TexORM", "Generic/generic_ORM", "msk")))
    mix = g.hlsl("""float w = smoothstep(.38, .62, W.r * .75 + W.b * .25 + (D2.a - D.a) * .35); float3 n2 = float3(dot(N2.xy, float2(-.5148, .8573)), dot(N2.xy, float2(-.8573, -.5148)), N2.z);
ON = normalize(lerp(N, n2, w)); OO = lerp(O, O2, w); return lerp(D, D2, w);""", 4, dict(ON=3, OO=3), D=(D, "RGBA"), D2=(D2, "RGBA"), N=N, N2=N2, O=O, O2=O2, W=(W, "RGBA"))
    d, n, o = (g.switch("BreakTiling", a, b) for a, b in ((mix, (D, "RGBA")), ((mix, "ON"), N), ((mix, "OO"), O)))
    M = g.make("TextureSample", {"UVs": g.hlsl("return UV / 9.7 + S;", 2, UV=g.uv(), S=seed(g))}, texture=unreal.load_asset(f"{TEX}/{NOISE}"), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    S = g.make("TextureSample", {"UVs": g.hlsl("return UV * float2(.29, .127) + S.yx;", 2, UV=g.uv(), S=seed(g))}, texture=unreal.load_asset(f"{TEX}/{NOISE}"), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    b = g.hlsl("""float bare = O.b, wall = saturate(1 - abs(NW.z) * 1.3); float3 c = D.rgb * lerp(Tint.rgb, 1, bare * Bare); H = D.a; float r = lerp(RoughMin, RoughMax, O.g);
float m = (M.r - .5) * .45 + (M.b - .5) * .35 + (S.b - .5) * .30; c *= 1 + Macro * m * .36; c *= lerp(1, float3(1.045, 1, .94), Macro * (M.g - .35)); r += Macro * (M.b - .5) * .10;
float foot = saturate(1 - LP.z / max(GrimeHeight, .01)); foot = saturate(foot * foot * 1.5 + (S.b - .55) * foot * 2.2) * wall * step(-.5, LP.z);
float run = smoothstep(.62, .97, S.g) * wall * smoothstep(.30, .75, M.r) * Streaks; float ledge = smoothstep(.5, .95, NW.z) * Grime * .35 * smoothstep(.35, .8, M.b);
float dirt = saturate(foot * Grime * .75 + run * .42 + ledge) * (1 - .35 * H); c = lerp(c, c * float3(.40, .345, .28) + float3(.012, .010, .007), dirt); r = lerp(r, max(r, .9), dirt * .8);
Rough = clamp(r, .03, 1); Metallic = saturate(MetalBase + bare * Metal) * (1 - dirt * .7); AO = O.r; return c;""", 3, dict(Rough=1, Metallic=1, AO=1, H=1), D=d, O=o, M=(M, "RGBA"), S=(S, "RGBA"), NW=g.vnormal(), LP=g.local(), Tint=g.par("Tint", (1, 1, 1), "Look"), RoughMin=g.par("RoughMin", .7, "Look"), RoughMax=g.par("RoughMax", .9, "Look"), Metal=g.par("Metal", 0., "Look"), MetalBase=g.par("MetalBase", 0., "Look"), Bare=g.par("Bare", 0., "Look"), Macro=g.par("Macro", .5, "Wear"), Grime=g.par("Grime", 0., "Wear"), GrimeHeight=g.par("GrimeHeight", .9, "Wear"), Streaks=g.par("Streaks", 0., "Wear"))
    e = g.hlsl("""float3 c = C, n = normalize(float3(N.xy * NormalStrength, N.z)); float r = R, s = .5; float pud = StWet(c, r, n, s, H, NW.z, P.xy, Dist, Wetness * Exposed, Rain * Exposed, T, Porosity, Puddles, float2(W.r, W.b));
Rough = r; Nrm = n; Spec = s; AOut = lerp(AO, 1, pud * .8); return c;""", 3, dict(Rough=1, Nrm=3, Spec=1, AOut=1), LIB, C=b, R=(b, "Rough"), AO=(b, "AO"), H=(b, "H"), N=n, NW=g.vnormal(), P=P_, W=g.switch("Ground", (W, "RGBA"), (M, "RGBA")), Dist=dist(g), T=g.time(), Wetness=True, Rain=True, NormalStrength=g.par("NormalStrength", 1., "Look"), Exposed=g.par("Exposed", 1., "Rain"), Porosity=g.par("Porosity", .6, "Rain"), Puddles=g.par("Puddles", 0., "Rain"))
    g.out(BASE_COLOR=e, ROUGHNESS=(e, "Rough"), NORMAL=(e, "Nrm"), SPECULAR=(e, "Spec"), AMBIENT_OCCLUSION=(e, "AOut"), METALLIC=(b, "Metallic")); g.done()


def road():
    """Asphalt laid out in world metres. UV1 = (metres beside the middle of the lane, metres along it), 0 0 where nobody drives. Repairs, dark wheel tracks, oil line, puddles in the tracks. Paint: worn road marking on the same asphalt."""
    g = Graph("M_Road"); P_ = g.world(); smp = lambda t, uv, k: g.make("TextureSample", {"UVs": uv}, texture=unreal.load_asset(f"{TEX}/{t}"), sampler_type=dict(col=ST.SAMPLERTYPE_COLOR, nrm=ST.SAMPLERTYPE_NORMAL, msk=ST.SAMPLERTYPE_MASKS, lin=ST.SAMPLERTYPE_LINEAR_COLOR)[k], sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    u1 = g.hlsl("return P.yx / 4;", 2, P=P_); u2 = g.hlsl("float2 q = P.yx / 4.6; return float2(dot(q, float2(-.5148, -.8573)), dot(q, float2(.8573, -.5148))) + .37;", 2, P=P_); u3 = g.hlsl("return P.yx / 3 + .21;", 2, P=P_)
    A = [smp("Sets/asphalt_worn_D", u1, "col"), smp("Sets/asphalt_worn_N", u1, "nrm"), smp("Sets/asphalt_worn_ORM", u1, "msk")]; B = [smp("Sets/asphalt_worn_D", u2, "col"), smp("Sets/asphalt_worn_N", u2, "nrm"), smp("Sets/asphalt_worn_ORM", u2, "msk")]; F = [smp("Sets/asphalt_new_D", u3, "col"), smp("Sets/asphalt_new_N", u3, "nrm"), smp("Sets/asphalt_new_ORM", u3, "msk")]
    W, V = smp(NOISE, g.hlsl("return P.yx / 11;", 2, P=P_), "lin"), smp(NOISE, g.hlsl("return P.xy / 47 + .3;", 2, P=P_), "lin")
    b = g.hlsl("""float w = smoothstep(.36, .64, W.r * .75 + W.b * .25 + (B0.a - A0.a) * .35); float3 n2 = float3(dot(B1.xy, float2(-.5148, .8573)), dot(B1.xy, float2(-.8573, -.5148)), B1.z); float4 d = lerp(A0, B0, w); float3 n = normalize(lerp(A1, n2, w)), o = lerp(A2, B2, w);
float3 c = d.rgb * Tint.rgb * (1 + (V.r - .5) * .42 + (V.b - .5) * .20); float h = d.a, r = lerp(.70, .95, o.g);
// repairs: straight cut fields of newer asphalt with a tar seam
float2 g0 = P.xy / float2(19, 13) + .5, id = floor(g0), f = frac(g0); float2 q = StHash2(id), q2 = StHash2(id + 7.7); float2 lo = q * .5 + .02, hi = lo + .10 + q2 * float2(.28, .22); float2 e = min(f - lo, hi - f) * float2(19, 13); float ed = min(e.x, e.y) + (W.g - .5) * .03; float has = step(q2.x * .5 + q.y * .5, Repairs);
float inr = saturate(ed * 40) * has, seam = (1 - smoothstep(.02, .055, abs(ed))) * has; c = lerp(c, F0.rgb * Tint.rgb * 1.25, inr * .85); n = normalize(lerp(n, F1, inr)); r = lerp(r, lerp(.72, .92, F2.g), inr); h = lerp(h, F0.a, inr); c = lerp(c, .014, seam * .85); r = lerp(r, .42, seam * .8); n = normalize(lerp(n, float3(0, 0, 1), seam * .8));
// traffic
float used = saturate(abs(L.y) * 50) * Tracks, a = abs(L.x) + (W.r - .5) * .16, tr = exp(-pow((a - .80) / .24, 2)) * used, oil = exp(-pow(L.x / .22, 2)) * used * smoothstep(.25, .8, V.g * .4 + W.b * .6), side = smoothstep(1.45, 1.95, a) * used;
c *= lerp(1, .80, tr); r -= tr * .13; n = normalize(lerp(n, float3(0, 0, 1), tr * .35)); c = lerp(c, c * .55, oil * .7); r -= oil * .16; c = lerp(c, c * 1.12 + float3(.016, .013, .009), side * (.35 + .5 * W.b)); r += side * .05;
float mk = 0; if (Paint > 0) { mk = 1.25 - PaintWear * (.25 + .95 * W.b + .45 * V.r + .75 * (1 - h)) - tr * .18; mk = smoothstep(.30, .62, mk); c = lerp(c, PaintColor.rgb * (.86 + .14 * h) * (1 - .22 * oil), mk); r = lerp(r, .55, mk); n = normalize(lerp(n, float3(0, 0, 1), mk * .45)); }
Rough = saturate(r); H = h - tr * .22; Nrm = n; AO = lerp(A2.r, B2.r, w); return c;""", 3, dict(Rough=1, H=1, Nrm=3, AO=1), LIB, A0=(A[0], "RGBA"), A1=A[1], A2=A[2], B0=(B[0], "RGBA"), B1=B[1], B2=B[2], F0=(F[0], "RGBA"), F1=F[1], F2=F[2], W=(W, "RGBA"), V=(V, "RGBA"), P=P_, L=g.uv(1), Tint=g.par("Tint", (1, 1, 1)), Repairs=g.par("Repairs", .22), Tracks=g.par("Tracks", 1.), Paint=g.par("Paint", 0.), PaintColor=g.par("PaintColor", (.8, .8, .77)), PaintWear=g.par("PaintWear", .55))
    e = g.hlsl("""float3 c = C, n = N; float r = R, s = .5; float pud = StWet(c, r, n, s, H, NW.z, P.xy, Dist, Wetness, Rain, T, .5, Puddles, float2(W.r, W.b)); Rough = r; Nrm = n; AOut = lerp(AO, 1, pud); return c;""", 3, dict(Rough=1, Nrm=3, AOut=1), LIB, C=b, R=(b, "Rough"), H=(b, "H"), N=(b, "Nrm"), AO=(b, "AO"), NW=g.vnormal(), P=P_, W=(W, "RGBA"), Dist=dist(g), T=g.time(), Wetness=True, Rain=True, Puddles=g.par("Puddles", .9))
    g.out(BASE_COLOR=e, ROUGHNESS=(e, "Rough"), NORMAL=(e, "Nrm"), AMBIENT_OCCLUSION=(e, "AOut")); g.done()


def stripe():
    """Awnings and parasols: stripes run down the slope, found from the local normal, so any awning direction works. The sun shines through the cloth."""
    g = Graph("M_Stripe", two_sided=True, shading_model=SM.MSM_TWO_SIDED_FOLIAGE); ln = g.make("Transform", {"Input": g.vnormal()}, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE)
    uv = g.hlsl("return UV / .8;", 2, UV=g.uv()); cl = "Sets/fabric_canvas" if have(f"{TEX}/Sets/fabric_canvas_N") else "Generic/generic"; N = g.tex("TexN", cl + "_N", uv, "nrm"); D = g.tex("TexD", cl + "_D", uv); M = g.tex("TexNoise", NOISE, g.hlsl("return UV / 3.7 + S;", 2, UV=g.uv(), S=seed(g)), "lin")
    s = g.hlsl("""float2 d = float2(-LN.y, LN.x); float l = length(d); return l > .12 ? dot(LP.xy, d / l) : UV.x;""", 1, LN=ln, LP=g.local(), UV=g.uv()); fw = g.make("DDX", {"Value": s}); fh = g.make("DDY", {"Value": s})
    e = g.hlsl("""float w = (abs(FX) + abs(FY)) / Tile + .01, x = abs(frac(X / Tile) - .5) * 2; float a = smoothstep(.5 - w, .5 + w, x); a = lerp(a, .5, saturate(w * 1.2 - .5)); float3 c = lerp(Color2.rgb, Tint.rgb, a) * D.rgb;
c *= 1 - .26 * smoothstep(.45, .95, M.r) - .20 * smoothstep(.55, 1, M.g); c = lerp(c, dot(c, .33) * float3(1.03, 1, .95), .10 + .10 * M.b); float w2 = saturate(Wetness); c *= lerp(1, .62, w2); Rough = lerp(Rgh, .5, w2); Sub = c * c * 1.1; return c;""", 3, dict(Rough=1, Sub=3), X=s, FX=fw, FY=fh, Tile=g.par("Tile", .5), Tint=g.par("Tint", (.76, .2, .22)), Color2=g.par("Color2", (.95, .93, .88)), D=D, M=(M, "RGBA"), Rgh=g.par("Rough", .9), Wetness=True)
    g.out(BASE_COLOR=e, ROUGHNESS=(e, "Rough"), NORMAL=N, SUBSURFACE_COLOR=(e, "Sub"), SPECULAR=.25); g.done()


def window():
    """Opaque pane with furnished rooms behind it. The import tool writes per pane: UV1 = metres from its lower left corner, UV2 = its width and height, UV3.x = random number.
    Without them the wall UV gives rooms of 3 x 3 m. Lit: share of rooms with light in the evening; they go on at dusk one after another and off late. Mirror: coated tower glass."""
    g = Graph("M_GlassWindow"); u = g.hlsl("return UV1;", 2, UV1=g.uv(1))
    g1 = g.hlsl("""float3 F = -normalize(float3(N.xy, 0) + 1e-5), R = float3(-F.y, F.x, 0), d = -V; bool pane = UV2.x > .05; float2 q = pane ? UV1 : float2(UV0.x, 1 - UV0.y), size = pane ? UV2 : float2(1000, 1000);
float sd = round(UV3.x * 250) / 250; float2 rnd0 = pane ? float2(frac(sd), frac(sd * 7.13)) : float2(0, 0); rnd0 = frac(rnd0 + S);
float fh = RoomH, floors = pane ? max(1, floor(size.y / fh + .503)) : 0; fh = pane ? size.y / floors : 3; float fl = floor(q.y / fh); float open = pane ? fh : 1.6;           // one storey of the pane
float sill = pane ? (floors > 1.5 ? .06 : saturate((2.4 - open) / 1.1) * .92) : .0, rh = pane ? max(2.7, open + sill + .32) : 3; float rw = RoomW; float nr = pane ? max(1, floor(size.x / RoomW + .503)) : 0; rw = pane ? size.x / nr : 3; float ix = floor(q.x / rw); float2 id = float2(ix, fl);
float2 h = StHash2(id * 3.17 + rnd0 * 91.7 + 1.3), h2 = StHash2(id * 5.31 + rnd0 * 57.3 + 8.1), h3 = StHash2(id * 7.7 + rnd0 * 23.9 + 4.4);
float inx = q.x - ix * rw, w = rw, off = 0; if (pane && rw < RoomW * .85 - .003) { w = max(RoomW, rw + 1.2); off = (w - rw) * lerp(.15, .85, h3.x); }                      // a small window sits somewhere in its room
float2 p = float2((inx + off) / w, (q.y - fl * fh + sill) / rh) * 2 - 1; float3 dir = float3(dot(d, R), d.z, max(.02, dot(d, F))); float dep = lerp(3.4, 5.2, h3.y);
float3 k = dir / float3(w * .5, rh * .5, dep); float2 t2 = (sign(k.xy) - p) / select(abs(k.xy) > 1e-4, k.xy, (float2)1e-4); float t = min(min(t2.x, t2.y), 1 / k.z); float3 hit = float3(p, 0) + k * t; float s = 1 / (1 + saturate(hit.z));
float2 c = hit.xy; if (h3.x > .5) c.x = -c.x; float n = Office > .5 ? 10 + floor(h.y * 3.99) : floor(h.y * 9.99); if (h2.y > .955) n = 15; float2 cell = float2(fmod(n, 4), floor(n / 4)); float2 at = clamp(c * s * .5 + .5, .004, .996); AtlasUV = (cell + float2(at.x, 1 - at.y)) / 4;
Lod = log2(max(FW, 1e-5) * (1 + hit.z * dep / max(Dist, 1)) / w * 1024 * s) - .3; Depth = saturate(hit.z);
Curt = float4(inx + dir.x / dir.z * .10, q.y - fl * fh + dir.y / dir.z * .10, rw, fh); Q = float4(q, size); H1 = float4(h, h2); H2 = float4(h3, rnd0); return hit;""", 3, dict(AtlasUV=2, Lod=1, Depth=1, Curt=4, Q=4, H1=4, H2=4), LIB, N=g.vnormal(), V=g.node("CameraVectorWS"), UV0=g.uv(0), UV1=g.uv(1), UV2=g.uv(2), UV3=g.uv(3), S=seed(g), Office=g.par("Office", 0.), RoomW=g.par("RoomW", 3.4), RoomH=g.par("RoomH", 3.3), Dist=dist(g), FW=g.hlsl("return max(length(A), length(B));", 1, A=g.make("DDX", {"Value": g.uv(0)}), B=g.make("DDY", {"Value": g.uv(0)})))
    smp = lambda t: g.make("TextureSample", {"UVs": (g1, "AtlasUV"), "Level": (g1, "Lod")}, texture=unreal.load_asset(f"{TEX}/FX/{t}"), sampler_type=ST.SAMPLERTYPE_COLOR, mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, sampler_source=unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS); day, nig = smp("T_Rooms_day"), smp("T_Rooms_night")
    M = g.tex("TexNoise", NOISE, g.hlsl("return Q.xy / 2.3 + H2.zw;", 2, Q=(g1, "Q"), H2=(g1, "H2")), "lin")
    e = g.hlsl("""// who is at home: on from dusk, off between 22:30 and 5:00, a few get up early
float hr = Hour < 12 ? Hour + 24 : Hour, on0 = Office > .5 ? 16.6 + 1.6 * H1.z : 17.9 + 2.3 * H1.z * H1.z, off0 = Office > .5 ? 19.6 + 4.5 * H1.w * H1.w : 22.4 + 6.5 * H1.w * H1.w; float lit = step(H1.x, Lit) * smoothstep(on0, on0 + .02, hr) * (1 - smoothstep(off0, off0 + .02, hr));
lit = max(lit, step(H1.x, Lit * .4) * smoothstep(29.6 + H1.z, 29.62 + H1.z, hr) * (1 - smoothstep(31, 31.02, hr))) ; float dark = saturate(Night * 1.6);
float3 tone = H2.y < .6 ? float3(1, .80, .56) : H2.y < .82 ? float3(1, .93, .82) : float3(.80, .92, 1.08); if (Office > .5) tone = H2.y < .55 ? float3(.95, .98, 1) : float3(1, .9, .74); float lum = frac(H1.x * 7.31 + H2.y * 3.7); float3 lamp = NightT * tone * lerp(.42, 1.12, lum * lum * (3 - 2 * lum));
if (H1.y > .90 && Office < .5) lamp = NightT.b * float3(.45, .62, 1.15) * (.55 + .45 * sin(T * 3.1 + H1.z * 40) * sin(T * 7.7 + H1.x * 17));                                      // only a television
float3 room = DayT * (1 - dark) * DayLevel * lerp(1, .45, Depth) + lamp * lit * lerp(.65, 1, dark) * LampLevel + DayT * dark * .012;
// curtains, blinds
float x = Curt.x, z = Curt.y, w = Curt.z, h = Curt.w, st = H2.x, a = 0, sh = 1; float3 cc = H1.w < .45 ? float3(.80, .77, .69) : H1.w < .65 ? float3(.66, .42, .32) : H1.w < .8 ? float3(.36, .52, .52) : float3(.78, .66, .46); float thin = .55;
if (Office > .5) { if (st > .45) { float dn = lerp(.15, 1, H1.w), y = (h - z) / h; float sl = frac(z / .05); a = step(y, dn) * smoothstep(.0, .12, sl) * lerp(.92, .55, step(.75, H1.z)); sh = .55 + .5 * sl; cc = .72; thin = .35; } }
else if (st < .52) { float cL = lerp(.10, .34, H1.z), cR = lerp(.10, .34, H1.w), wv = .02 * sin(z * 5 + H1.x * 9); float e0 = min((x - wv) / (w * cL), (w - x - wv) / (w * cR)); a = smoothstep(1.02, .97, e0); float fo = sin(x * 52 + 1.7 * sin(z * 2.1 + H1.x * 20) + H1.y * 30); sh = .72 + .28 * fo; }
else if (st < .70) { float dn = lerp(.12, .85, H1.z); a = smoothstep(dn + .004, dn, (h - z) / h); sh = .92 + .08 * sin(z * 90); cc = lerp(cc, .82, .7); thin = .7; sh *= ((h - z) / h > dn - .035) ? .6 : 1; }
else if (st < .82) { float sl = frac(z / .05); a = smoothstep(.0, .12, sl) * .9; sh = .55 + .5 * sl; cc = .78; thin = .35; }
a *= step(.3, w) * Curtains * (1 - Mirror * .5); float3 cloth = cc * sh * ((1 - dark) * DayLevel * 1.5 + lit * tone * thin * .55 * LampLevel * lerp(.65, 1, dark) + dark * .010); room = lerp(room, cloth, a);
// the pane itself: slightly tilted and wavy, dirt at the edges, coating
float2 ed = min(Q.xy, Q.zw - Q.xy); float edge = Q.z < 900 ? saturate(1 - min(ed.x, ed.y) / .10) : 0; float dirt = saturate(edge * edge * .45 + M.r * .05 + smoothstep(.72, 1, M.g) * .07 * saturate(1 - z / h)) * Dirt;
float2 id = floor(Q.xy / float2(Mirror > .01 ? 1.6 : 1.1, 40)); float2 tl = (StHash2(id * 1.37 + H2.zw * 37 + floor(Q.y / max(h, .5)) * 3.1) - .5) * lerp(.010, .017, Mirror); float2 wav = (float2(M.r, M.b) - .5) * .006; Nrm = normalize(float3(tl + wav, 1));
float band = Spandrel * smoothstep(.80, .74, z) * step(1.8, h); room *= (1 - band); float ndv = saturate(dot(V, N)), f = .08 + .92 * pow(1 - ndv, 5); float3 tint = Tint.rgb;
Metallic = Mirror * (1 - dirt) ; Rough = lerp(Rgh, .5, dirt) ; Spec = .9; Glow = min(room * lerp(lerp(1, tint * 1.5, .6), tint * .9, saturate(Mirror * 2)) * (1 - f) * (1 - dirt * .6) * InvExp, 900); return lerp(lerp(.006, lerp(dot(tint, .333), tint, .55) * .62, Mirror), float3(.17, .155, .13), dirt * .55);""", 3, dict(Nrm=3, Metallic=1, Rough=1, Spec=1, Glow=3), LIB, DayT=day, NightT=nig, Depth=(g1, "Depth"), Curt=(g1, "Curt"), Q=(g1, "Q"), H1=(g1, "H1"), H2=(g1, "H2"), M=(M, "RGBA"), N=g.vnormal(), V=g.node("CameraVectorWS"), T=g.time(), InvExp=g.inv_exposure(), Hour=True, Night=True,
        Office=g.par("Office", 0.), Lit=g.par("Lit", .45), Mirror=g.par("Mirror", 0.), Spandrel=g.par("Spandrel", 0.), Curtains=g.par("Curtains", 1.), Dirt=g.par("Dirt", .7), Tint=g.par("Tint", (.8, .9, .95)), Rgh=g.par("Rough", .05), DayLevel=g.par("DayLevel", .13), LampLevel=g.par("LampLevel", 1.5))
    g.out(BASE_COLOR=e, NORMAL=(e, "Nrm"), METALLIC=(e, "Metallic"), ROUGHNESS=(e, "Rough"), SPECULAR=(e, "Spec"), EMISSIVE_COLOR=(e, "Glow")); g.done()


def clear():
    """See-through glass: shop fronts, railings, car windows. Reflection and tint grow towards flat angles."""
    g = Graph("M_GlassClear", usage="instanced_static_meshes static_mesh skeletal_mesh", blend_mode=BM.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False)
    M = g.tex("TexNoise", NOISE, g.hlsl("return UV / 2.9 + S;", 2, UV=g.uv(), S=seed(g)), "lin")
    e = g.hlsl("""float ndv = saturate(abs(dot(V, N))), f = .04 + .96 * pow(1 - ndv, 5), wipe = (M.r * .035 + M.b * .025 + smoothstep(.8, 1, M.g) * .03) * Dirt; float a = saturate(Alpha + wipe * .6); Op = saturate(a + (1 - a) * f * .85); Rough = Rgh + wipe * .5 + Frost * .35; Nrm = normalize(float3((float2(M.r, M.b) - .5) * .008, 1)); return lerp(Tint.rgb * .22, float3(.5, .47, .42), saturate(wipe * 2)) * lerp(.35, 1, Alpha) + Frost * Tint.rgb * .5;""", 3, dict(Op=1, Rough=1, Nrm=3), N=g.vnormal(), V=g.node("CameraVectorWS"), M=(M, "RGBA"), Tint=g.par("Tint", (.87, .93, .94)), Alpha=g.par("Alpha", .16), Rgh=g.par("Rough", .04), Dirt=g.par("Dirt", 1.), Frost=g.par("Frost", 0.))
    g.out(BASE_COLOR=e, OPACITY=(e, "Op"), ROUGHNESS=(e, "Rough"), NORMAL=(e, "Nrm"), SPECULAR=.9, METALLIC=0.); g.done()


def emissive():
    """Neon and lamps. Shown = brightness on the screen; the middle of a tube is nearly white, the edge has the full colour. Glow (0..1) is for code, Always = 1 ignores the evening."""
    g = Graph("M_Emissive", usage="nanite instanced_static_meshes static_mesh skeletal_mesh")
    e = g.hlsl("""float ndv = saturate(dot(V, N)), on = max(Always, LampsOn) * Glow; float2 h = StHash2(S * 77.7); if (h.x > .94 && Always < .5) on *= .35 + .65 * step(.22, frac(sin(floor(T * 11 + h.y * 50)) * 43758.5)) ; on *= 1 - .03 * sin(T * 47 + h.y * 9);
float core = pow(ndv, 1.6) * Core; float3 c = Tint.rgb, hue = c / max(max(c.r, c.g), max(c.b, .02)); float3 l = lerp(hue * hue * .8, lerp(hue, 1, .26) * 1.4, core); Base = lerp(c * .55 + .08, c * .3, on); return min(l * Emit * .26 * on * InvExp, l * Emit * Nits);""", 3, dict(Base=3), LIB, N=g.vnormal(), V=g.node("CameraVectorWS"), S=seed(g), T=g.time(), LampsOn=True, InvExp=g.inv_exposure(), Tint=g.par("Tint", (1, .31, .64)), Emit=g.par("Emit", 14.), Always=g.par("Always", 0.), Glow=g.par("Glow", 1.), Core=g.par("Core", 1.), Nits=g.par("Nits", 420.))
    g.out(BASE_COLOR=(e, "Base"), EMISSIVE_COLOR=e, ROUGHNESS=g.par("Rough", .18)); g.done()


def sign():
    """A 0..1 picture. Its alpha is the part that glows (tubes, light box); painted signs glow only a little, from the lamps above them."""
    g = Graph("M_Sign", usage="nanite instanced_static_meshes static_mesh skeletal_mesh"); X = g.tex("TexD", "Generic/generic_D", g.uv()); M = g.tex("TexNoise", NOISE, g.hlsl("return P.xy * .31 + P.z * float2(.17, .43);", 2, P=g.local()), "lin")
    e = g.hlsl("""float on = max(Always, LampsOn * Lit) * Glow; float2 h = StHash2(S * 91.3); float a = lerp(1, X.a, UseAlpha); if (Flicker > 0) on *= lerp(1, .3 + .7 * step(.25, frac(sin(floor(T * 13 + h.y * 50)) * 43758.5)), Flicker * step(.6, frac(T * .11 + h.x)));
float3 c = X.rgb * Tint.rgb; float k = dot(c, float3(.3, .6, .1)); float wear = (smoothstep(.62, 1, M.b) * .20 + smoothstep(.75, 1, M.g) * .14) * Wear; float3 b = lerp(c * .92, c * .7 + .03, wear); Rough = lerp(Rgh, .75, wear * 2) ; float w = saturate(Wetness * Exposed); Rough = lerp(Rough, .12, w * .7); Base = b * lerp(1, .55, on * a);
float3 l = c * (1 + a * k * .6) * a; return min(l * Emit * .42 * on * InvExp, l * Emit * Nits);""", 3, dict(Base=3, Rough=1), LIB, X=(X, "RGBA"), M=(M, "RGBA"), S=seed(g), T=g.time(), LampsOn=True, Wetness=True, InvExp=g.inv_exposure(), Tint=g.par("Tint", (1, 1, 1)), Emit=g.par("Emit", 3.), Always=g.par("Always", 0.), Lit=g.par("Lit", 1.), Glow=g.par("Glow", 1.), Flicker=g.par("Flicker", 0.), Wear=g.par("Wear", .6), Rgh=g.par("Rough", .4), Nits=g.par("Nits", 300.), UseAlpha=g.par("UseAlpha", 1.), Exposed=g.par("Exposed", 1.))
    g.out(BASE_COLOR=(e, "Base"), EMISSIVE_COLOR=e, ROUGHNESS=(e, "Rough")); g.done()


def pool():
    """Swimming pool: single layer water with waves, colour by depth and moving light nets on the tiles below."""
    g = Graph("M_Water", usage="instanced_static_meshes static_mesh water", shading_model=SM.MSM_SINGLE_LAYER_WATER, blend_mode=BM.BLEND_OPAQUE); P_ = g.world(); T = g.time(); smp = lambda n, uv: g.tex(n, "FX/T_Pool", uv, "lin")
    a, b = smp("TexA", g.hlsl("return P.xy / 2.7 + T * float2(.021, .013);", 2, P=P_, T=T)), smp("TexB", g.hlsl("return P.yx / 1.9 + T * float2(-.017, .024) + .4;", 2, P=P_, T=T)); c1, c2 = smp("TexC", g.hlsl("return P.xy / 2.1 + T * float2(.03, .011);", 2, P=P_, T=T)), smp("TexC2", g.hlsl("return P.xy / 2.3 + T * float2(-.022, .026) + .3;", 2, P=P_, T=T))
    e = g.hlsl("""float2 n = (A.xy + B.xy - 1) * 1.1 * Waves; if (Rain > .01) n -= StRipples(P.xy, T, Rain * .9); float c = pow(min(C1, C2) * 1.9, 1.3); Net = lerp(.80, 1, 1 - Night) + float3(1, 1.02, .98) * c * 2.6 * lerp(.5, 1, 1 - Night); float3 t = Tint.rgb; Sca = t * .00045; Abs = (1.02 - t) * float3(.0115, .0042, .0034); return normalize(float3(n, 1));""", 3, dict(Sca=3, Abs=3, Net=3), LIB, A=a, B=b, C1=(c1, "B"), C2=(c2, "B"), P=P_, T=T, Rain=True, Night=True, Tint=g.par("Tint", (.1, .57, .67)), Waves=g.par("Waves", .22))
    g.make("SingleLayerWaterMaterialOutput", {"ScatteringCoefficients": (e, "Sca"), "AbsorptionCoefficients": (e, "Abs"), "PhaseG": g.const(.2), "ColorScaleBehindWater": (e, "Net")}); g.out(NORMAL=e, ROUGHNESS=.03, SPECULAR=.26, OPACITY=0., BASE_COLOR=0.); g.done()


def foliage(bark):
    """Leaves (light shines through) and bark. Vertex colour: R wind weight, G phase, B ambient occlusion."""
    g = Graph("M_Bark" if bark else "M_Foliage", max_world_position_offset_displacement=160.0, **({} if bark else dict(two_sided=True, shading_model=SM.MSM_TWO_SIDED_FOLIAGE))); VC = g.node("VertexColor"); uv = g.hlsl("return float2(UV.x, UV.y - 1) / Tile + float2(0, 1);", 2, UV=g.uv(), Tile=g.par("Tile", 1.))
    D, N, O = g.tex("TexD", "Generic/generic_D", uv), g.tex("TexN", "Generic/generic_N", uv, "nrm"), g.tex("TexORM", "Generic/generic_ORM", uv, "msk")
    e = g.hlsl("""float2 h = StHash2(S * 53.1); float ao = lerp(1, VC.b, .85); float3 c = D.rgb * Tint.rgb; float l = dot(c, float3(.3, .6, .1)); c = lerp(l, c, .92 + .2 * h.x) * (.86 + .28 * h.y) * lerp(float3(1.06, 1, .88), float3(.94, 1, 1.04), frac(VC.g * 7.3 + h.x)); Rough = lerp(RoughMin, RoughMax, O.g); float w = saturate(Wetness);
c *= lerp(1, Bark > .5 ? .55 : .85, w); Rough = lerp(Rough, Rough * .72, w); Sub = Sss.rgb * (.40 + 1.9 * l) * lerp(.35, 1, ao) * lerp(1, .8, w); AO = O.r * ao; return c * lerp(.55, 1, ao);""", 3, dict(Rough=1, Sub=3, AO=1), LIB, D=D, O=O, VC=(VC, "RGBA") if "RGBA" in [str(x) for x in MEL.get_material_expression_output_names(VC)] else VC, S=seed(g), Tint=g.par("Tint", (1, 1, 1)), Sss=g.par("Sss", (.39, .48, .07)), RoughMin=g.par("RoughMin", .4), RoughMax=g.par("RoughMax", .7), Wetness=True, Bark=1. if bark else 0.)
    w = g.hlsl("""float3 L = LP; float W = saturate(WindStrength); float2 D = normalize(WindDir.xy + 1e-4); float z = max(0, L.z), ph = dot(OP.xy, float2(.173, .291)), along = dot(OP.xy, D), r = VC.r;
float gust = .55 + .45 * sin(T * .55 - along * .045 + 1.7 * sin(T * .17 + ph)); float sway = sin(T * (1.15 + .35 * frac(ph)) + ph * 6.28) * .30 + sin(T * 2.7 + ph * 3) * .08;
float b = min(z * z * .0024, z * .12) * W * (gust * .8 + sway * (.35 + .65 * gust)) * BendScale; float sz = clamp(z * .11, .03, .55); float p = VC.g * 6.28 + ph * 6.28;
float sw = r * r * sz * (.10 + W * (.35 + .75 * gust)); float3 o = float3(D * b, -b * b * .06); o += float3(D * sw * .55 * W * gust, 0) + sw * .42 * float3(sin(T * 1.7 + p) * D.y, -sin(T * 1.7 + p) * D.x, sin(T * 2.1 + p * 1.7) * .9);
float k = dot(P, float3(4.9, 3.3, 6.3)); o += r * .035 * (.12 + W * gust) * float3(sin(T * 7.1 + k), cos(T * 6.3 + k * 1.3), sin(T * 5.2 + k * 1.7)); return o * 100;""", 3, LP=g.local(), OP=g.objpos(), P=g.world(), T=g.time(), VC=VC, WindDir=True, WindStrength=True, BendScale=g.par("BendScale", 1.))
    g.out(BASE_COLOR=e, ROUGHNESS=(e, "Rough"), NORMAL=N, AMBIENT_OCCLUSION=(e, "AO"), WORLD_POSITION_OFFSET=w, SPECULAR=.35); (None if bark else g.out(SUBSURFACE_COLOR=(e, "Sub"))); g.done()


def car(paint):
    """Car body: clear coat over coloured paint with flakes, dust from the bottom up, scratches and bare primer with Damage. M_CarPart: the other parts of a car, same dirt, no coat."""
    g = Graph("M_CarPaint" if paint else "M_CarPart", usage="nanite instanced_static_meshes static_mesh skeletal_mesh", **(dict(shading_model=SM.MSM_CLEAR_COAT) if paint else {})); LP, NW = g.local(), g.vnormal()
    ln = g.make("Transform", {"Input": NW}, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE); pj = g.hlsl("return float2(P.x + .7 * P.y, P.z + .6 * P.y);", 2, P=LP)      # one skewed projection for all sides: no seams
    X = g.tex("TexD", "Generic/generic_D", g.hlsl("return UV / Tile;", 2, UV=g.uv(), Tile=g.par("Tile", 1.))); M = g.tex("TexNoise", NOISE, g.hlsl("return P / 1.9;", 2, P=pj), "lin"); K = g.tex("TexNoise2", NOISE, g.hlsl("return P.yx / float2(.43, 1.7);", 2, P=pj), "lin")
    common = """float3 x = lerp(1, X.rgb, UseTex); float up = NL.z, low = saturate(1 - (P.z + PartZ) / .95); float cloud = M.r * .45 + M.b * .55; float dust = saturate(Dirt * (.16 + 1.05 * low * low + .30 * saturate(up)) * (.45 + 1.1 * cloud)); float scr = Damage * smoothstep(.86 - .3 * Damage, .97, K.g) * smoothstep(.45, .7, M.r + Damage * .2), chip = Damage * smoothstep(.80, .86, M.b + (K.a - .5) * .2) * smoothstep(.35, .6, M.r); float w = saturate(Wetness); dust *= 1 - .6 * w; float3 mud = float3(.235, .19, .135);\n"""
    I = dict(X=(X, "RGBA"), P=LP, NL=ln, M=(M, "RGBA"), K=(K, "RGBA"), UseTex=g.par("UseTex", 0.), Dirt=g.par("Dirt", .12), Damage=g.par("Damage", 0.), PartZ=g.par("PartZ", 0.), Wetness=True, Tint=g.par("PaintColor", (.19, .007, .014)) if paint else g.par("Tint", (.5, .5, .5)), Rgh=g.par("Rough", .32), Metal=g.par("Metal", .35 if paint else 0.))
    if paint:
        F = g.tex("TexFlakes", "FX/T_Flakes", g.hlsl("return P * 3.1;", 2, P=pj), "lin")
        e = g.hlsl(common + """float ndv = saturate(dot(V, NW)), far = saturate(1 - (Dist - 2) / 10); float3 c = lerp(Color2.rgb, Tint.rgb, lerp(1, saturate(ndv * 1.25), Flop)) * x; float fl = Flake * far; c *= 1 + fl * (F.b - .5) * 1.5; float3 n = normalize(float3((F.xy * 2 - 1) * fl * .32, 1)); float met = Metal;
c = lerp(c, .30, scr * .8); c = lerp(c, float3(.10, .055, .04), chip); met = lerp(met, 0, max(chip, dust)); c = lerp(c, mud * (.8 + .4 * M.b), dust * .85); Rough = lerp(lerp(Rgh, .62, max(scr, chip)), .85, dust); Coat = saturate(CoatW * (1 - dust * .9) * (1 - scr * .7) * (1 - chip)); CoatR = lerp(.035, .32, saturate(dust * 1.5 + scr + Damage * .25 * M.b)) ; CoatR = lerp(CoatR, .02, w * .5);
float2 dn = (float2(M.r, M.b) - .5) * Damage * .22 + (float2(K.r, M.g) - .5) * .004; CN = normalize(float3(dn, 1)); N = normalize(float3(n.xy + dn, 1)); Met = met; return c;""", 3, dict(Rough=1, Coat=1, CoatR=1, CN=3, N=3, Met=1), F=(F, "RGBA"), V=g.node("CameraVectorWS"), NW=NW, Dist=dist(g), Color2=g.par("Color2", (.02, .001, .002)), Flop=g.par("Flop", 1.), Flake=g.par("Flake", .25), CoatW=g.par("Coat", 1.), **I)
        g.make("ClearCoatNormalCustomOutput", {"Input": (e, "CN")}); g.out(BASE_COLOR=e, METALLIC=(e, "Met"), ROUGHNESS=(e, "Rough"), NORMAL=(e, "N"), CUSTOM_DATA0=(e, "Coat"), CUSTOM_DATA1=(e, "CoatR"))
    else:
        e = g.hlsl(common + """float3 c = Tint.rgb * x; c = lerp(c, .28, scr * .5 * (1 - Metal)); c = lerp(c, mud * (.8 + .4 * M.b), dust * .75); Met = Metal * (1 - dust * .8); Rough = lerp(Rgh * (1 + (M.b - .5) * .25), .88, saturate(dust * 1.1 + scr * .3)); Rough = lerp(Rough, Rough * .55, w * .7); Glow = min(X.rgb * Emit * .42 * UseTex * InvExp, X.rgb * Emit * 60) * On; return c;""", 3, dict(Met=1, Rough=1, Glow=3), InvExp=g.inv_exposure(), Emit=g.par("Emit", 0.), On=g.par("On", 1.), **I); g.out(BASE_COLOR=e, METALLIC=(e, "Met"), ROUGHNESS=(e, "Rough"), EMISSIVE_COLOR=(e, "Glow"))
    g.done()


def carlight():
    """One lamp of a car. Set Head, Brake, Reverse, TurnL, TurnR, Siren (0..1) on every material of the car: each lamp listens only to its own (Is* = how much)."""
    g = Graph("M_CarLight", usage="nanite instanced_static_meshes static_mesh skeletal_mesh"); K = ("Head", "Brake", "Reverse", "TurnL", "TurnR", "Siren"); ins = {k: g.par(k, 0., "State") for k in K} | {"Is" + k: g.par("Is" + k, 0., "Kind") for k in K}
    e = g.hlsl("float on = saturate(" + " + ".join(f"{k} * Is{k}" for k in K) + """ + On); float2 q = LP.yz * 34; float2 f = frac(q) - .5; float cell = saturate(1.25 - dot(f, f) * 3.2), ndv = saturate(dot(V, N)); float3 c = Tint.rgb, hue = c / max(max(c.r, c.g), max(c.b, .02)); float3 l = lerp(hue * hue, lerp(hue, 1, .5) * 1.6, pow(ndv, 2) * cell * Core); Base = c * lerp(.30, .75, cell); return min(l * Emit * .5 * on * InvExp, l * Emit * Nits) * (.45 + .75 * cell);""", 3, dict(Base=3), LP=g.local(), N=g.vnormal(), V=g.node("CameraVectorWS"), InvExp=g.inv_exposure(), Tint=g.par("Tint", (1, .9, .75)), Emit=g.par("Emit", 14.), Nits=g.par("Nits", 900.), On=g.par("On", 0., "State"), Core=g.par("Core", 1.), **ins)
    g.out(BASE_COLOR=(e, "Base"), EMISSIVE_COLOR=e, ROUGHNESS=g.par("Rough", .15)); g.done()


def decal():
    """Deferred decal: picture with alpha, roughness 0..1 and a normal of its own strength. Worn: noise that eats it away."""
    g = Graph("M_Decal", usage="static_mesh", material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=BM.BLEND_TRANSLUCENT); X = g.tex("TexD", "Generic/generic_D", g.uv()); P_ = g.world(); M = g.tex("TexNoise", NOISE, g.hlsl("return P.xy / 2.3 + P.z * .31;", 2, P=P_), "lin")
    e = g.hlsl("""float a = X.a * Opacity; a *= lerp(1, smoothstep(.15, .75, M.b * .7 + M.a * .3), Worn); float w = saturate(Wetness); Op = saturate(a); Rough = lerp(Rgh, Rgh * .45, w); return X.rgb * Tint.rgb * lerp(1, .6, w);""", 3, dict(Op=1, Rough=1), X=(X, "RGBA"), M=(M, "RGBA"), Tint=g.par("Tint", (1, 1, 1)), Opacity=g.par("Opacity", 1.), Worn=g.par("Worn", .3), Rgh=g.par("Rough", .8), Wetness=True)
    g.out(BASE_COLOR=e, OPACITY=(e, "Op"), ROUGHNESS=(e, "Rough")); g.done()


ALL = dict(M_Surface=surface, M_Road=road, M_Stripe=stripe, M_GlassWindow=window, M_GlassClear=clear, M_Emissive=emissive, M_Sign=sign, M_Water=pool, M_Foliage=lambda: foliage(False), M_Bark=lambda: foliage(True), M_CarPaint=lambda: car(True), M_CarPart=lambda: car(False), M_CarLight=carlight, M_Decal=decal)
for n, f in ALL.items():
    if do(n):
        try: f()
        except Exception as e:
            import traceback; q = traceback.extract_tb(e.__traceback__); unreal.log_error(f"TECH {n}: {type(e).__name__} {str(e)[:300]} at " + " < ".join(f"{os.path.basename(x.filename)}:{x.lineno}" for x in reversed(q)))
