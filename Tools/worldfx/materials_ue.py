"""Editor Python: all materials and material functions of the world effects.  Tools/ue.sh py Tools/worldfx/materials_ue.py [names]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
from ue_lib import *
want = set(sys.argv[1:]); do = lambda n: not want or n in want
WATER, WET = code("water"), code("wet"); U = unreal.MaterialUsage; TR = unreal.BlendMode.BLEND_TRANSLUCENT; ADD = unreal.BlendMode.BLEND_ADDITIVE; UNLIT = unreal.MaterialShadingModel.MSM_UNLIT
OCEAN, NOISE, FOAM, WEATHER, CNOISE = "VT_OceanFFT", "T_WorldNoise", "T_SeaFoam", "T_CloudWeather", "VT_CloudNoise"

# ============================================================ functions for the art teams (Docs/MATERIALS_WORLD.md)
if do("MF_Wetness"):
    g = Graph("MF_Wetness", function=True, description="Rain wetness: darkens, smooths, fills puddles with rain rings", expose_to_library=True)
    bc = g.finput("BaseColor", 3, (.5, .5, .5), 0); ro = g.finput("Roughness", 1, .8, 1); no = g.finput("NormalWS", 3, (0, 0, 1), 2, "world space normal of the dry surface"); po = g.finput("Porosity", 1, .6, 3, "0 metal, glass, paint; .5 concrete, asphalt; 1 sand, soil, cloth"); pu = g.finput("Puddles", 1, .5, 4, "0 none, 1 many puddles on flat ground"); he = g.finput("Height", 1, .5, 5, "height map 0..1: puddles fill the low parts first")
    e = g.hlsl("""float wet = saturate(Wetness), up = smoothstep(.2, .85, NormalWS.z); wet *= lerp(.55, 1, up);
float4 n = Texture2DSample(Noise, NoiseSampler, P.yx / 11), n2 = Texture2DSample(Noise, NoiseSampler, P.yx / 3.1 + .37);
float level = n.r * .7 + n2.g * .3 + (.5 - Height) * .5, pud = smoothstep(.02, .10, level - (1.02 - .42 * Puddles * wet)) * step(.01, Puddles) * smoothstep(.93, .985, NormalWS.z) * saturate(wet * 1.6 - .3);
Color = BaseColor * lerp(1, lerp(.92, .42, Porosity), wet) * lerp(1, .72, pud); Rough = lerp(Roughness, max(.07, Roughness * lerp(.55, .30, up)), wet); Rough = lerp(Rough, .035, pud); Puddle = pud;
float3 N = normalize(lerp(NormalWS, float3(0, 0, 1), pud)); float d = length(P - Cam);
if (Rain > .01 && up > .2 && d < 28) { float2 r = SwRipples(P.xy, T, Rain * .9) * saturate(1.3 - d / 24) * up * lerp(.25, 1, pud) * wet; N = normalize(N + float3(-r, 0)); }
return N;""", 3, dict(Color=3, Rough=1, Puddle=1), WET, BaseColor=bc, Roughness=ro, NormalWS=no, Porosity=po, Puddles=pu, Height=he, Wetness=True, Rain=True, P=g.world(True), Cam=g.camera(), T=g.time(), Noise=NOISE)
    for i, (n, o) in enumerate((("BaseColor", "Color"), ("Roughness", "Rough"), ("NormalWS", "return"), ("PuddleMask", "Puddle"))): g.foutput(n, (e, o), i)
    g.done()
if do("MF_Wind"):
    g = Graph("MF_Wind", function=True, description="Wind for palms, bushes, flags and cloth: World Position Offset", expose_to_library=True)
    st = g.finput("Stiffness", 1, 0, 0, "bend of the trunk: share of the height above the pivot, 0 at the foot, 1 at the top"); fl = g.finput("Flutter", 1, 0, 1, "0 at the stem .. 1 at the leaf tip or free edge"); am = g.finput("BendCm", 1, 60, 2, "how far the top moves in a storm, cm"); fc = g.finput("FlutterCm", 1, 6, 3, "how far leaf tips move, cm"); hz = g.finput("FlutterSpeed", 1, 1, 4)
    pv = g.hlsl("return P / 100;", 3, P=g.make("TruncateLWC", {"": g.node("ObjectPositionWS")}))
    e = g.hlsl("""float2 D = normalize(WindDir.xy + 1e-4); float w = saturate(WindStrength), ph = dot(Piv.xy, float2(.173, .291)), along = dot(Piv.xy, D);
float gust = .55 + .45 * sin(T * .55 - along * .045 + 1.7 * sin(T * .17 + ph)) ; float sway = sin(T * (1.15 + .35 * frac(ph)) + ph * 6.28) * .28 + sin(T * 2.7 + ph * 3) * .07;
float b = Stiffness * Stiffness * BendCm * w * (gust * .8 + sway * (.35 + .65 * gust)); float3 o = float3(D * b, -b * b * .0012);
float k = dot(P, float3(1.9, 1.3, 2.3)); float f = Flutter * FlutterCm * (.15 + w * (.4 + .9 * gust)); float s = T * FlutterSpeed * 6;
return o + f * float3(sin(s + k) * .6 + sin(s * 1.73 + k * 2.1) * .4, cos(s * 1.11 + k * 1.3) * .6, sin(s * .83 + k * 1.7));""", 3, Stiffness=st, Flutter=fl, BendCm=am, FlutterCm=fc, FlutterSpeed=hz, WindDir=True, WindStrength=True, T=g.time(), P=g.world(), Piv=pv)
    g.foutput("WorldPositionOffset", e); g.done()
if do("MF_Shore"):
    g = Graph("MF_Shore", function=True, description="Beach sand: where the sea has just been (wet) and the thin foam it leaves", expose_to_library=True)
    e = g.hlsl("""float s = SwShore(P.xy), o = SwOpen(P.xy), n = Texture2DSample(Noise, NoiseSampler, P.yx / 17).g; float z = P.z + .6;
float t = T / 7.5 + .24 * sin(P.x / 61 + 1.3) + .13 * sin(P.x / 23 + 4) + .04 * sin(P.x / 7.3) - .5, m = floor(t), q = t - m, r = SwHash(m), R = .20 * lerp(.5, 1, r) * lerp(.4, 1, .5 + .5 * sin(P.x / (31 + 30 * r) + r * 40));
float reach = .165 + .05 * (n - .5); float wet = o * (1 - smoothstep(reach * .75, reach * 1.35, z)); float top = R * (q < .26 ? sin(q / .26 * 1.5708) : 1);
float shine = o * (1 - smoothstep(top * .8, top + .01, z)) * lerp(1, .25, smoothstep(.45, 1, q)); float line_ = exp(-pow((z - R) / .008, 2)) * step(.26, q) * (1 - q);
float4 f = Texture2DSample(Foam, FoamSampler, P.yx / 5.3), f2 = Texture2DSample(Foam, FoamSampler, P.xy / 2.1); float left = shine * smoothstep(.2, .4, q) * (1 - smoothstep(.4, .95, q));
FoamMask = saturate(o * step(z, .4) * (line_ * (.4 + f2.r) + left * smoothstep(.62, .95, f.r + .25 * f2.r))); Shine = shine; return wet;""", 1, dict(FoamMask=1, Shine=1), WATER, P=g.world(True), T=g.time(), Noise=NOISE, Foam=FOAM)
    g.foutput("Wet", (e, "return"), 0); g.foutput("Foam", (e, "FoamMask"), 1); g.foutput("Shine", (e, "Shine"), 2); g.done()

# ============================================================ sky dome: atmosphere, stars, moon, high ice clouds
if do("M_SkyDome"):
    g = Graph("M_SkyDome", shading_model=UNLIT, is_sky=True, two_sided=True)
    v = g.hlsl("return -C;", 3, C=g.node("CameraVectorWS")); sky = g.node("SkyAtmosphereViewLuminance"); disk = g.make("SkyAtmosphereLightDiskLuminance", {"DiskAngularDiameterOverride": g.const(1.2)}, light_index=0); p9 = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 900000, 0)); ill = g.make("SkyAtmosphereLightIlluminance", {"": p9}, light_index=0)
    PRE = """#ifndef SW_SKY
#define SW_SKY
float3 SwH3(float3 p) { p = frac(p * float3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
float3 SwStars(float3 d, float n, float keep, float t)
{
	float3 a = abs(d); float m = max(a.x, max(a.y, a.z)); float2 u = m == a.x ? d.yz / d.x : m == a.y ? d.xz / d.y + 7 : d.xy / d.z + 14; float side = m == a.x ? sign(d.x) : m == a.y ? 3 * sign(d.y) : 9 * sign(d.z);
	u *= n; float2 id = floor(u), f = u - id - .5; float3 h = SwH3(float3(id, side)), c = SwH3(float3(id + 37, side)); if (h.x > keep) return 0;
	float px = max(1e-5, length(d.xy) * 0 + max(length(ddx(d)), length(ddy(d))) * n / max(.5, m)), r = max(.035, px * .75), q = length(f - (h.yz - .5) * .7) / r; float b = pow(c.x, 9) * 11 + .30 + c.x * .5;
	b *= .82 + .18 * sin(t * (2 + 5 * c.y) + c.z * 40); return exp(-q * q) * b * min(1, .0018 * n * n * 0 + pow(.035 / r, .8)) * lerp(float3(1, .74, .52), float3(.70, .84, 1.2), c.y);
}
#endif"""
    e = g.hlsl("""float3 L = Sky * lerp(1, float3(.30, .36, .42), smoothstep(0, -.0015, V.z)); float up = saturate(V.z), cosS = dot(V, SunDir.xyz); float low = exp(-max(V.z, 0) * 5.5);
float2 vh = normalize(V.xy + 1e-5), sh = normalize(SunDir.xy + 1e-5); float az = saturate(dot(vh, sh) * .5 + .5);
L *= lerp(1, float3(.62, .64, .72), smoothstep(.017, .006, V.z) * saturate(CloudCover * 2.4) * (1 - saturate((CloudCover - .72) * 4.5)) * (1 - smoothstep(.955, .995, dot(vh, sh)) * saturate(1.3 - abs(SunDir.z) * 5)));		// clouds end before the horizon does: no bright strip there
L += HorizonGlow.rgb * (low * pow(az, 5) + .55 * exp(-max(V.z, 0) * 11) * pow(az, 1.5) + .5 * pow(saturate(cosS), 24));
if (StarLight > .002 && V.z > 0)
{
	float a = StarTurn, tl = .42; float3 q = float3(V.x * cos(tl) + V.z * sin(tl), V.y, V.z * cos(tl) - V.x * sin(tl)); q.xy = float2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a));
	float3 s = SwStars(q, 46, .20, T) * 1.5 + SwStars(q, 120, .24, T) * .55 + SwStars(q, 230, .30, T) * .22;
	float3 ax = normalize(float3(.45, .62, .64)); float b = dot(q, ax); float3 e1 = normalize(cross(ax, float3(0, 0, 1))), e2 = cross(ax, e1); float lon = atan2(dot(q, e1), dot(q, e2)) / 6.2831853;
	float4 n = Noise.SampleLevel(NoiseSampler, float2(lon * 3, b * 1.1), 0), n2 = Noise.SampleLevel(NoiseSampler, float2(lon * 7 + .3, b * 2.6 + .4), 0); float band = exp(-b * b * 22), dust = smoothstep(.35, .85, n.g * .6 + n2.r * .6) * exp(-b * b * 90);
	s += band * (.10 + .30 * n.r * n2.g) * (1 - .85 * dust) * lerp(float3(.62, .74, 1), float3(1, .82, .70), exp(-b * b * 60)) * .42;
	L += s * StarLight * smoothstep(0, .28, V.z);
}
float3 M = MoonDir.xyz; float cm = dot(V, M); const float R = .0135;
if (MoonGlow > .001)
{
	float3 mx = normalize(cross(M, float3(0, 0, 1))), my = cross(mx, M); float2 q = float2(dot(V, mx), dot(V, my)) / R; float d = length(q);
	if (cm > .9 && d < 1.05) { float face = Moon.SampleLevel(MoonSampler, q * float2(.5, -.5) + .5, 0).r; L = lerp(L, face * face * float3(1, .97, .90) * 26 * MoonGlow, smoothstep(1.0, .95, d)); }
	L += float3(.55, .72, 1) * MoonGlow * (.55 * exp(-max(d - 1, 0) * .55) + .10 * pow(saturate(cm), 60) + .030 * pow(saturate(cm), 6)) * step(0, V.z);
}
if (V.z > .004)
{	// ice clouds 9 km up: they catch the sun long after the ground lost it
	float2 u = V.xy / (V.z + .045) * 9 / 62 + CloudOffset.xy / 104000; float2 dx = ddx(u), dy = ddy(u); float c = Weather.SampleGrad(WeatherSampler, u.yx, dx.yx, dy.yx).b, c2 = Weather.SampleGrad(WeatherSampler, u.yx * 3.7 + .31, dx.yx * 3.7, dy.yx * 3.7).b, m = Weather.SampleGrad(WeatherSampler, u.yx * .43 + .6, dx.yx * .43, dy.yx * .43).a;
	float dens = saturate((c * .72 + c2 * .28 - (1 - CloudCirrus * (.45 + .75 * m))) * 1.6) * smoothstep(.004, .10, V.z); dens *= dens * (3 - 2 * dens); float ph = .32 + 1.6 * pow(saturate(cosS), 10) + .5 * pow(saturate(cosS), 3);
	float3 lit = Ill * ph * .16 + L * .55; L = lerp(L, L * .35 + lit, dens * .72);
}
float closed = saturate((CloudCover - .72) * 4.5); L = lerp(L, dot(L, float3(.25, .6, .15)) * float3(.35, .37, .41), closed);		// behind a closed cloud cover, so no bright seams show at edges
return L + Disk * (1 - closed) + Lightning * 900 * exp(-max(V.z, 0) * 2.2) * float3(.72, .80, 1) * saturate(.25 + .75 * V.z);""", 3, None, PRE, V=v, Sky=sky, Disk=disk, Ill=ill, SunDir=True, MoonDir=True, HorizonGlow=True, StarLight=True, StarTurn=True, MoonGlow=True, CloudCirrus=True, CloudOffset=True, CloudCover=True, Lightning=True, T=g.time(), Noise=NOISE, Weather=WEATHER, Moon="T_MoonFace")
    g.out(MP.MP_EMISSIVE_COLOR, e); g.done()

# ============================================================ volumetric clouds: heaped clouds low, a sheet of small ones higher
if do("M_Clouds"):
    g = Graph("M_Clouds", material_domain=unreal.MaterialDomain.MD_VOLUME, blend_mode=ADD); at = g.node("CloudSampleAttribute")
    BASE = """float2 o = CloudOffset.xy, dv = P.xy - Cam.xy; float far = max(1, length(dv)), lod = clamp(log2(far / 5000), 0, 4), h = N; float3 q = float3(P.xy + o, P.z) / 4333.33;
float wr = (Noise.SampleLevel(NoiseSampler, q.yxz * .5, lod).a - .5) * .05; float4 w = Weather.SampleLevel(WeatherSampler, (P.yx + o.yx) / 26000 + float2(wr, -wr), 0);
// a gap where the low sun stands: the sunset is the picture of this game and must not hide behind a cloud every evening
float gap = .30 * smoothstep(.94, .998, dot(dv / far, normalize(SunDir.xy + 1e-4))) * smoothstep(2500, 9000, far) * saturate(1.3 - abs(SunDir.z) * 5) * saturate(3 - CloudCover * 5);
float m = saturate((w.r - (1 - CloudCover + gap)) / .42), hh = h / (.08 + .34 * CloudType); m *= 2 - m; float cum = saturate(m * 1.3 - (pow(max(hh, 0), 1.5) * .8 + .28)) * smoothstep(0, .02, h);
float a = saturate((w.g - (1 - CloudAlto + gap)) / .34) * smoothstep(.60, .635, h) * smoothstep(.74, .66, h) * .55;"""
    IN = dict(P=g.world(True), Cam=g.camera(), N=(at, "NormAltitudeInLayer"), SunDir=True, CloudOffset=True, CloudCover=True, CloudType=True, CloudAlto=True, Weather=WEATHER, Noise=CNOISE)
    cons = g.hlsl(BASE + " return far > 92000 ? 0 : max(cum, a);", 1, **IN)
    ext = g.hlsl(BASE + """float4 n = Noise.SampleLevel(NoiseSampler, q.yxz, lod); float d = saturate((max(cum, a) - (1 - n.r) * .55) / .45 * 1.2);
if (d <= 0) return 0; float4 n2 = Noise.SampleLevel(NoiseSampler, q.yxz * 3 + float3(0, 0, CloudOffset.z), min(5, lod + 1)); float er = lerp(n2.g, 1 - n2.g, saturate(h * 6 - .1) * .55); d = saturate(d - er * .24 * (1 - .75 * saturate((CloudCover - .7) * 4)) * (1 - d * .8) * exp(-far / 30000)) * smoothstep(92000, 70000, far);
return d * CloudDensity * lerp(.030, .085, saturate(h * 2.2)) * (cum > a ? 1 : .32);""", 1, CloudDensity=True, **IN)
    g.out(MP.MP_SUBSURFACE_COLOR, ext); g.out(MP.MP_BASE_COLOR, g.const((.985, .985, .985)))
    g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("return E * (CloudGlow.rgb * lerp(.6, 1.15, saturate(H * 2.5)) + Lightning * float3(.6, .7, 1) * 2.2);", 3, Lightning=True, CloudGlow=True, H=(at, "NormAltitudeInLayer"), E=ext))
    g.make("VolumetricAdvancedMaterialOutput", {"ConservativeDensity": cons}, const_phase_g=.62, const_phase_g2=-.18, const_phase_blend=.42, multi_scattering_approximation_octave_count=1, const_multi_scattering_contribution=.75, const_multi_scattering_occlusion=.22, const_multi_scattering_eccentricity=.5, ground_contribution=False, gray_scale_material=False, ray_march_volume_shadow=True); MEL.set_base_material_usage(g.a, U.MATUSAGE_VOLUMETRIC_CLOUD, True); g.done()

# ============================================================ ocean
if do("M_Ocean2"):		# a new name: the file of M_Ocean is locked while anybody plays; SunsetOcean.cpp takes this one if it is there
    g = Graph("M_Ocean2", shading_model=unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER, tangent_space_normal=False); W, T = g.world(), g.time()
    vs = g.hlsl("float s = SwShore(P.xy), c = max(1, length(P.xy - Cam.xy) / 48); float2 sl; float3 d = SwWaves(P.xy, s, T, SeaState, c, sl); d.z += SwSurf(P.xy, s, T, SeaState).x; d.z = min(d.z, s < -12 ? .15 : 9); return d * 100;", 3, None, WATER, P=W, Cam=g.camera(), T=T, SeaState=True)
    g.out(MP.MP_WORLD_POSITION_OFFSET, vs); P0 = g.vs(g.hlsl("return P;", 3, P=W))
    ps = g.hlsl("""float2 X = P.xy; float s = SwShore(X), D = length(Cam - Now), open_ = SwOpen(X); float2 fx = ddx(X), fy = ddy(X); float fp = max(length(fx), length(fy)); float3 V = (Cam - Now) / D;
float2 g; SwWaves(X, s, T, SeaState, max(.25, fp * .9), g); float2 su = 0;
if (s < 110 && s > -30) { su = SwSurf(X, s, T, SeaState); const float e = .22; g += float2(SwSurf(X + float2(e, 0), SwShore(X + float2(e, 0)), T, SeaState).x - su.x, SwSurf(X + float2(0, e), SwShore(X + float2(0, e)), T, SeaState).x - su.x) / e; }
float calm = lerp(.45, 1, open_) * lerp(.5, 1, smoothstep(0, 40, s)), st = calm * lerp(.75, 1.25, saturate(SeaState - .6)); float2 gx = fx.yx * .5, gy = fy.yx * .5; float t8 = T / 8;
float4 a = Oc.SampleGrad(OcSampler, float3(X.yx / 32, t8), float3(gx / 32, 0), float3(gy / 32, 0)); float2 r1 = float2(X.y * .891 + X.x * .454, X.x * .891 - X.y * .454), d1 = float2(gx.x * .891 + gx.y * .454, gx.y * .891 - gx.x * .454), d2 = float2(gy.x * .891 + gy.y * .454, gy.y * .891 - gy.x * .454);
float4 b = Oc.SampleGrad(OcSampler, float3(r1 / 9.7, t8 * 1.7 + .4), float3(d1 / 9.7, 0), float3(d2 / 9.7, 0)), c = Oc.SampleGrad(OcSampler, float3(X.yx / 141 + .3, t8 * .5), float3(gx / 141, 0), float3(gy / 141, 0));
float2 sb = (b.rg - .5) / .8; sb = float2(sb.x * .891 - sb.y * .454, sb.y * .891 + sb.x * .454);
g += st * ((a.rg - .5) / .8 * .85 + sb * .55 + (c.rg - .5) / .8 * .7);
float nearRain = Rain * saturate(1.4 - D / 26); if (nearRain > .01) g -= SwRipples(X, T, Rain) * nearRain * .8; float lost = saturate(1 - exp(-fp * 1.1)); Rough = sqrt(.0022 + .030 * lost * st + .010 * Rain);
float thick = max(0, Behind - Dist) / 100, deep = thick * max(.08, abs(V.z)); float2 fu = X.yx - d2 * 0; float2 dr = float2(.6 * sin(T * .21), T * .16);
float lace = Fo.SampleGrad(FoSampler, (X.yx + dr) / 6.1, fx.yx / 6.1, fy.yx / 6.1).r, lace2 = Fo.SampleGrad(FoSampler, (X.xy - dr) / 2.3, fx / 2.3, fy / 2.3).r, big = Fo.SampleGrad(FoSampler, X.yx / 47 + T * .004, fx.yx / 47, fy.yx / 47).b; float web = max(lace, lace2 * .8);
float torn = Fo.SampleGrad(FoSampler, X.yx / 15.7 + .4, fx.yx / 15.7, fy.yx / 15.7).a; if (s < 110 && s > -30) su.y = SwSurf(X, s + (big - .5) * 7 + (torn - .5) * 4.5, T, SeaState).y * smoothstep(-.5, 2, s);		// ragged foam front
float edge = (1 - smoothstep(.0, .11 + .10 * big, deep)) * saturate(deep * 60), cap = saturate((a.a * .8 + b.a * .25 + big * .35 - 1.10 + .42 * saturate(SeaState - .55)) * 2.2) * smoothstep(20, 90, s) * open_;
float inner = open_ * (1 - smoothstep(4, 26, s)) * (.25 + .4 * big), cov = saturate(max(max(su.y, edge * .95), max(cap, inner)));
Cover = smoothstep(1 - cov, 1.02 - cov + .30, web + .10 * a.a) * saturate(cov * 3); Cover = saturate(max(Cover, su.y * su.y * (.30 + .75 * web) * (.55 + .6 * big))); Cover *= saturate(deep * 45); Rough = lerp(Rough, .55, Cover);
FoamColor = lerp(float3(.62, .70, .72), .86, saturate(web + su.y * .5)); float murk = lerp(1, .55, open_); float sand = exp(-max(s, 0) / 26) * open_;
Scatter = lerp(float3(.0034, .0145, .0200), float3(.036, .057, .057), sand * .55 + (1 - open_) * .10) * lerp(1, float3(.50, .42, .40), saturate(SeaState * 1.1 - 1.2)) / 100; Absorb = (float3(.36, .058, .034) + (1 - open_) * float3(.10, .055, .09)) / 100; Behind0 = 1;
#if MATERIAL_SHADINGMODEL_SINGLELAYERWATER && !HIT_PROXY_SHADER && !SCENE_TEXTURES_DISABLED && !SHADING_PATH_MOBILE && (SINGLE_LAYER_WATER_SHADING_QUALITY == SINGLE_LAYER_WATER_SHADING_QUALITY_FULL)
{	// the ground under the water is lit as if it were a wet beach: the glint of the low sun on it shone through the sea as a neon green streak. Nothing below is brighter than sunlit sand
	float4 r = GetSingleLayerWaterRefractionUVMinMax(SingleLayerWater.SceneWithoutSingleLayerWaterTextureSize, SingleLayerWater.SceneWithoutSingleLayerWaterInvTextureSize);
	float3 b = SingleLayerWater.SceneColorWithoutSingleLayerWaterTexture.SampleLevel(SingleLayerWaterSceneColorSampler, clamp(ScreenAlignedPosition(GetScreenPosition(Parameters)), r.xy, r.zw), 0).rgb * View.OneOverPreExposure;
	float top = max(b.r, max(b.g, b.b)), most = SkyLuminance * lerp(.16, 1.1, smoothstep(.12, .55, SunDir.z)); if (!(top < 1e30)) Behind0 = 0; else if (top > most) Behind0 = most * (1 + .5 * (1 - most / top)) / top;
}
#endif
Rough = clamp(Rough, .035, .6); return normalize(float3(-g * lerp(1, .5, Cover), 1));""", 3, dict(Rough=1, Cover=1, FoamColor=3, Scatter=3, Absorb=3, Behind0=3), WATER + "\n" + WET, P=P0, Now=g.world(True), Cam=g.camera(), T=T, SeaState=True, Rain=True, SunDir=True, SkyLuminance=True, Behind=g.node("SceneDepthWithoutWater"), Dist=g.node("PixelDepth"), Oc=OCEAN, Fo=FOAM)
    for p, o in ((MP.MP_NORMAL, "return"), (MP.MP_ROUGHNESS, "Rough"), (MP.MP_OPACITY, "Cover"), (MP.MP_BASE_COLOR, "FoamColor")): g.out(p, (ps, o))
    g.out(MP.MP_SPECULAR, g.const(.255)); g.make("SingleLayerWaterMaterialOutput", {"ScatteringCoefficients": (ps, "Scatter"), "AbsorptionCoefficients": (ps, "Absorb"), "PhaseG": g.const(.15), "ColorScaleBehindWater": (ps, "Behind0")}); g.done()

# ============================================================ guard in front of the anti-aliasing: a pixel that is broken (NaN), endless or far too bright never reaches the history and the bloom
if do("M_Guard"):
    g = Graph("M_Guard", material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    c = g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("""float top = 4000 * View.OneOverPreExposure; float3 c = C.rgb; uint3 b = asuint(c) & 0x7fffffff;		// anti-aliasing adds up to four times a channel in half floats, which end at 65504
c = float3(b.x > 0x7f800000 ? 0 : c.x, b.y > 0x7f800000 ? 0 : c.y, b.z > 0x7f800000 ? 0 : c.z); return clamp(c, 0, top);""", 3, C=(c, "Color"))); g.done()

# ============================================================ the beach used until (or unless) the art team brings a better one
if do("M_Shore"):
    g = Graph("M_Shore", tangent_space_normal=False); f = g.make("MaterialFunctionCall", material_function=unreal.load_asset(D + "/MF_Shore")); w = g.world(True)
    e = g.hlsl("""float s = SwShore(P.xy); float4 n = Texture2DSample(Noise, NoiseSampler, P.yx / 7), n2 = Texture2DSample(Noise, NoiseSampler, P.xy / 1.3), n3 = Texture2DSample(Noise, NoiseSampler, P.yx / 41); float dry = smoothstep(6, 14, -s), D = length(P - Cam);
float3 c = lerp(float3(.60, .475, .335), float3(.70, .585, .435), n3.r * .6 + n.g * .4) * lerp(.86, 1.06, n2.b); float w = saturate(max(Wet, Wetness * .9)); float under = smoothstep(0, 3, s);
c *= lerp(1, .50, w * (1 - under * .55)); c = lerp(c, .80, Foam); Rough = lerp(.92, .55, w); Rough = lerp(Rough, .10, saturate(Shine) * (1 - under)); Rough = lerp(Rough, .6, Foam); Color = c;
float2 q = P.xy; float rp = q.y * .9 + .6 * sin(q.x * .55 + 2 * n3.g) + n.r * 1.4; float2 g = float2(.18 * cos(q.x * .55), .9) * cos(rp * 9) * .10 * (1 - w) * dry * saturate(1.3 - D / 40);
g += (n2.gb - .5) * .30 * (1 - w) * lerp(.35, 1, dry) + (n.gb - .5) * .20 * dry; g *= saturate(1.1 - D / 90) * lerp(.55, 1, saturate(SunDir.z * 4)); return normalize(N + float3(-g, 0));""", 3, dict(Color=3, Rough=1), WATER, P=w, Cam=g.camera(), N=g.node("VertexNormalWS"), Wet=(f, "Wet"), Foam=(f, "Foam"), Shine=(f, "Shine"), Wetness=True, SunDir=True, Noise=NOISE)
    g.out(MP.MP_NORMAL, e); g.out(MP.MP_BASE_COLOR, (e, "Color")); g.out(MP.MP_ROUGHNESS, (e, "Rough")); g.out(MP.MP_SPECULAR, g.const(.35)); g.done()

# ============================================================ rain: quads wrapped around the camera, hidden under roofs by a small height map
ROOF = "float3 Roof(Texture2D M, float4 R, float2 W, out float Z) { int2 c = int2(floor(W / R.x)); Z = M.Load(int3(((c % 64) + 64) % 64, 0)).r; return 0; }"
if do("M_Rain"):
    g = Graph("M_Rain", blend_mode=TR, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL, disable_depth_test=False); uv0, uv1, uv2 = [g.node("TextureCoordinate", coordinate_index=i) for i in range(3)]; T = g.time()
    rm = g.param("Roofs", (0, 0, 0)); g.a and MEL.delete_material_expression(g.a, rm); tx = g.node("TextureObjectParameter", parameter_name="RoofMap", texture=unreal.load_asset(D + "/Textures/T_WorldNoise"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    v = g.hlsl("""float3 B = float3(24, 24, 15), r = float3(U1, U2.x), vel = RainFall.xyz; float3 w = r * B + RainDrift.xyz - float3(0, 0, T * 3 * U2.y), rel = frac((w - Cam) / B) * B - B * .5; float3 p = Cam + rel;
float k = frac(U2.y * 7.31 + U1.x * 3.7); float z = -1000; if (RainMap.x > 0) { int2 c = int2(floor(p.xy / RainMap.x)); z = Roofs.Load(int3(((c % 64) + 64) % 64, 0)).r / 100; }
float d = length(rel), show = k < Rain * 1.15 && p.z > z ? 1 : 0; float3 dir = normalize(vel); float len = lerp(.45, .85, U2.y); float3 side = normalize(cross(dir, rel + 1e-4)); float wd = max(.0016, d * .00095);
float3 q = p - dir * len * U0.y + side * (U0.x - .5) * wd * 2; if (p.z - len * .2 < z) q = p; Fade = show * saturate(d * .8 - .5) * saturate(6 - d * .5) * min(1, .0022 / wd); return show ? (q - Me) * 100 : (Cam + float3(0, 0, 40) - Me) * 100;""", 3, dict(Fade=1), "", Me=g.world(), Cam=g.camera(), U0=uv0, U1=uv1, U2=uv2, T=T, Rain=True, RainFall=True, RainDrift=True, RainMap=True, Roofs=tx)
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); fade = g.vs((v, "Fade")); g.out(MP.MP_BASE_COLOR, g.const((.85, .9, 1))); g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("return SkyLuminance * lerp(.30, .03, Night) * float3(.92, .97, 1);", 3, SkyLuminance=True, Night=True))
    g.out(MP.MP_OPACITY, g.hlsl("float x = U.x * 2 - 1; return F * (1 - x * x) * smoothstep(0, .25, U.y) * smoothstep(1, .55, U.y) * .85;", 1, U=uv0, F=fade)); g.done()
if do("M_RainSplash"):
    g = Graph("M_RainSplash", blend_mode=TR, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL); uv0, uv1, uv2 = [g.node("TextureCoordinate", coordinate_index=i) for i in range(3)]; T = g.time()
    tx = g.node("TextureObjectParameter", parameter_name="RoofMap", texture=unreal.load_asset(D + "/Textures/T_WorldNoise"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    v = g.hlsl("""float a = T * (2.6 + U2.x) + U2.y * 31, n = floor(a); Age = a - n; float2 B = 20, r = frac(U1 + n * float2(.618, .7549)), rel = frac((r * B - Cam.xy) / B) * B - B * .5; float2 p = Cam.xy + rel; float z = -1000;
if (RainMap.x > 0) { int2 c = int2(floor(p / RainMap.x)); z = Roofs.Load(int3(((c % 64) + 64) % 64, 0)).r / 100; } float d = length(rel); bool on = U2.x < Rain && abs(z - Cam.z) < 9 && d > .5; float s = lerp(.05, .11, U2.y) * (.5 + .6 * Age); Fade = on ? saturate(5 - d * .5) * (1 - Age) : 0;
float3 side = normalize(float3(-rel.y, rel.x, 0) + 1e-4); float3 q = float3(p, z + .01) + side * (U0.x - .5) * s * 1.6 + float3(0, 0, U0.y * s); return on ? (q - Me) * 100 : (Cam + float3(0, 0, 40) - Me) * 100;""", 3, dict(Age=1, Fade=1), "", Me=g.world(), Cam=g.camera(), U0=uv0, U1=uv1, U2=uv2, T=T, Rain=True, RainMap=True, Roofs=tx)
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); g.out(MP.MP_BASE_COLOR, g.const((.85, .9, 1)))
    g.out(MP.MP_OPACITY, g.hlsl("float2 p = float2(U.x * 2 - 1, U.y); float o = 0; for (int i = 0; i < 6; i++) { float k = i / 5.0 * 2 - 1, h = .55 + .45 * frac(sin(i * 12.9) * 43.7); float2 c = float2(k * A * .85, h * 3.2 * A * (1 - A) + .04); o += exp(-dot(p - c, p - c) * 170); } o += exp(-pow((length(p * float2(1, 3.5)) - A) * 7, 2)) * .5 * step(p.y, .25); return saturate(o) * F * .6;", 1, U=uv0, A=g.vs((v, "Age")), F=g.vs((v, "Fade")))); g.done()

# ============================================================ small life: gulls, blown leaves and paper, insects at lamps, lightning bolts, lamp glow
if do("M_Gulls"):
    g = Graph("M_Gulls", two_sided=True); uv0, uv1, uv2 = [g.node("TextureCoordinate", coordinate_index=i) for i in range(3)]
    v = g.hlsl("""float id = floor(U2.y * 18), a = frac(id * .618 + .13), b = frac(id * .7549 + .4), c = frac(id * .4142 + .7), sg = a > .5 ? 1 : -1; float2 home = float2(lerp(-300, 300, b), lerp(-300, -205, c)); home += 22 * float2(sin(T * .021 + a * 40), cos(T * .017 + b * 40));
float R = lerp(12, 38, a), w = 7.6 / R, th = T * w * sg + b * 6.28; float2 pos = home + R * float2(cos(th), .8 * sin(th)); float z = lerp(7, 34, b) + 2.6 * sin(T * .23 + c * 9); float2 f = normalize(float2(-sin(th), .8 * cos(th)) * sg); float3 F3 = normalize(float3(f, .10 * cos(T * .23 + c * 9))), S = float3(-f.y, f.x, 0); float bank = -.42 * sg; float3 Up = cross(F3, S); 
float3 S2 = S * cos(bank) + Up * sin(bank), U = Up * cos(bank) - S * sin(bank); float glide = smoothstep(-.2, .35, sin(T * .37 + a * 30)), ph = T * (15 + 3 * c) + a * 20, wing = abs(U1.y); float flap = lerp(sin(ph) * .85 - .1, .13 + .03 * sin(T * 1.7 + a * 9), glide), tip = lerp(sin(ph - .9) * .5, -.12, glide);
float inner = min(wing, .34), outer = max(0, wing - .34); float hgt = inner * flap + outer * (flap + tip) + U2.x, wid = sign(U1.y) * (inner * cos(flap) + outer * cos(flap + tip)); float sc = Birds * lerp(.9, 1.15, c);
float3 q = float3(pos, z) + (F3 * U1.x + S2 * wid + U * hgt) * sc; Nrm = normalize(U + S2 * (-flap * sign(U1.y) * step(.06, wing))); return (q - Me) * 100;""", 3, dict(Nrm=3), "", Me=g.world(), U1=uv1, U2=uv2, T=g.time(), Birds=True)
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); g.a.set_editor_property("tangent_space_normal", False); g.out(MP.MP_NORMAL, g.vs((v, "Nrm")))
    g.out(MP.MP_BASE_COLOR, g.hlsl("float w = U.x; return w > .82 ? .03 : w > .1 ? lerp(float3(.46, .48, .52), .8, step(U.y, .42)) : .82;", 3, U=uv0)); g.out(MP.MP_ROUGHNESS, g.const(.75)); g.done()
if do("M_Litter"):
    g = Graph("M_Litter", two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED); uv0, uv1, uv2 = [g.node("TextureCoordinate", coordinate_index=i) for i in range(3)]
    tx = g.node("TextureObjectParameter", parameter_name="RoofMap", texture=unreal.load_asset(D + "/Textures/T_WorldNoise"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    v = g.hlsl("""float2 D = normalize(WindDir.xy + 1e-4); float w = WindStrength, gust = saturate(.35 + .65 * sin(T * .5 + U1.x * 9) + w * .5), t = WindTravel + 3 * sin(T * .5 + U1.x * 9) * w; float2 B = 44, rel = frac((U1 * B + D * t * (.6 + .8 * U2.x) + float2(sin(T * .7 + U2.y * 50), cos(T * .6 + U2.x * 50)) * .5 - Cam.xy) / B) * B - B * .5, p = Cam.xy + rel; float z = -1000;
if (RainMap.x > 0) { int2 c = int2(floor(p / RainMap.x)); z = Roofs.Load(int3(((c % 64) + 64) % 64, 0)).r / 100; } bool on = U2.y < .25 + w && abs(z - Cam.z) < 8 && length(rel) > 1.5; float hop = pow(saturate(sin(T * (1.1 + U2.x) + U2.y * 60)), 3) * gust * w; float s = lerp(.035, .10, U2.x * U2.x) * saturate((21 - length(rel)) * .5);
float r = U1.y * 40 + hop * 5 + WindTravel * (U2.x - .5) * 1.4, tl = hop * 4 + .12; float3 a = float3(cos(r), sin(r), 0), b = float3(-sin(r) * cos(tl), cos(r) * cos(tl), sin(tl)); float3 q = float3(p, z + .012 + hop * (.3 + U2.y)) + a * (U0.x - .5) * s + b * (U0.y - .5) * s * 1.5; Kind = U2.x; return on ? (q - Me) * 100 : (Cam + float3(0, 0, 60) - Me) * 100;""", 3, dict(Kind=1), "", Me=g.world(), Cam=g.camera(), U0=uv0, U1=uv1, U2=uv2, T=g.time(), WindDir=True, WindStrength=True, WindTravel=True, RainMap=True, Roofs=tx)
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); k = g.vs((v, "Kind")); g.out(MP.MP_BASE_COLOR, g.hlsl("return K > .8 ? float3(.62, .60, .55) : lerp(float3(.23, .15, .06), float3(.30, .27, .08), frac(K * 9));", 3, K=k)); g.out(MP.MP_ROUGHNESS, g.const(.85))
    g.out(MP.MP_OPACITY_MASK, g.hlsl("float2 p = U * 2 - 1; return K > .8 ? 1 : 1 - smoothstep(.75, .85, abs(p.x) / max(.01, 1 - p.y * p.y));", 1, U=uv0, K=k)); g.done()
if do("M_Insects"):
    g = Graph("M_Insects", blend_mode=ADD, shading_model=UNLIT, two_sided=True); uv0, uv1, uv2 = [g.node("TextureCoordinate", coordinate_index=i) for i in range(3)]; ob = g.hlsl("return P / 100;", 3, P=g.make("TruncateLWC", {"": g.node("ObjectPositionWS")}))
    v = g.hlsl("""float s = U1.x * 6.28, t = T * (1.6 + 2.4 * U1.y) + s * 9 + O.x; float r = .18 + .62 * U2.x; float3 c = float3(cos(t) * r + .12 * sin(t * 3.7), sin(t * 1.13 + s) * r + .12 * cos(t * 4.3), .35 * sin(t * .71 + U2.y * 9) + .08 * sin(t * 5.1) - .15); float3 p = O + c, d = p - Cam; float L = length(d); float3 S = normalize(float3(-d.y, d.x, 0)), Up = cross(d / L, S); float w = max(.006, L * .0007) * step(L, 22) * On;
Fade = On * saturate(3 - L / 8) * (.55 + .45 * sin(t * 23)) * (1 - Wind * .8); return (p + (S * (U0.x - .5) + Up * (U0.y - .5)) * w * 2 - Me) * 100;""", 3, dict(Fade=1), "", Me=g.world(), O=ob, Cam=g.camera(), U0=uv0, U1=uv1, U2=uv2, T=g.time(), On=g.mpc("LampsOn"), Wind=g.mpc("WindStrength"))
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("float2 p = U * 2 - 1; return exp(-dot(p, p) * 3) * F * float3(1, .82, .55) * 26;", 3, U=uv0, F=g.vs((v, "Fade")))); MEL.set_base_material_usage(g.a, U.MATUSAGE_INSTANCED_STATIC_MESHES, True); g.done()
if do("M_Bolt"):
    g = Graph("M_Bolt", blend_mode=ADD, shading_model=UNLIT, two_sided=True); g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("return U.y * U.y * I * float3(.80, .88, 1.25) * 90000;", 3, U=g.node("TextureCoordinate"), I=g.param("Flash", 0.0))); g.done()
if do("M_LampGlow"):   # the bright glass of a street lamp and a soft halo that stays visible far away. custom data: 0 on, 1..3 colour
    g = Graph("M_LampGlow", blend_mode=ADD, shading_model=UNLIT, two_sided=True); uv0 = g.node("TextureCoordinate"); cd = [g.node("PerInstanceCustomData", data_index=i, const_default_value=1.0) for i in range(4)]; ob = g.hlsl("return P / 100;", 3, P=g.make("TruncateLWC", {"": g.node("ObjectPositionWS")}))
    v = g.hlsl("float3 d = O - Cam; float L = max(.5, length(d)); float3 S = normalize(float3(-d.y, d.x, 0) + 1e-5), Up = cross(d / L, S); float w = On > .01 ? max(.55, L * .012) : 0; Col = float4(R, G, B, On); return (O - d / L * .25 + (S * (U0.x - .5) - Up * (U0.y - .5)) * w * 2 - Me) * 100;", 3, dict(Col=4), "", Me=g.world(), O=ob, Cam=g.camera(), U0=uv0, On=cd[0], R=cd[1], G=cd[2], B=cd[3])
    g.out(MP.MP_WORLD_POSITION_OFFSET, v); g.out(MP.MP_EMISSIVE_COLOR, g.hlsl("float r = length(U * 2 - 1); float L = length(Now - Cam), core = exp(-r * r * lerp(60, 260, saturate(L / 60))), halo = pow(saturate(1 - r), 3); return C.rgb * C.a * (core * 60 + halo * (.55 + 2.2 * Wet) * saturate(L / 12)) * saturate(L * .4 - .3);", 3, U=uv0, C=g.vs((v, "Col")), Now=g.world(True), Cam=g.camera(), Wet=g.mpc("Rain")))
    MEL.set_base_material_usage(g.a, U.MATUSAGE_INSTANCED_STATIC_MESHES, True); g.done()
if do("M_LampBody"):   # grey posts for maps without art
    g = Graph("M_LampBody"); g.out(MP.MP_BASE_COLOR, g.const((.05, .055, .06))); g.out(MP.MP_ROUGHNESS, g.const(.45)); g.out(MP.MP_METALLIC, g.const(.8)); MEL.set_base_material_usage(g.a, U.MATUSAGE_INSTANCED_STATIC_MESHES, True); g.done()

# ============================================================ only for the pictures of the tests: wet asphalt and a palm in the wind
if do("M_TestGround"):
    g = Graph("M_TestGround", sub="/Test", tangent_space_normal=False); w = g.world(True)
    d = g.hlsl("""float4 a = Texture2DSample(Noise, NoiseSampler, P.yx / 7.3), b = Texture2DSample(Noise, NoiseSampler, P.yx / 43), c = Texture2DSample(Noise, NoiseSampler, P.xy / 2.9); Rough = lerp(.72, .92, a.b); H = saturate(b.g * .7 + a.g * .3); N = normalize(float3((c.bg - .5) * .22 + (a.bg - .5) * .10, 1)); return lerp(.055, .095, b.g * .6 + c.b * .4);""", 3, dict(Rough=1, H=1, N=3), P=w, Noise=NOISE)
    f = g.make("MaterialFunctionCall", dict(BaseColor=(d, "return"), Roughness=(d, "Rough"), NormalWS=(d, "N"), Porosity=g.const(.6), Puddles=g.const(.7), Height=(d, "H")), material_function=unreal.load_asset(D + "/MF_Wetness"))
    g.out(MP.MP_BASE_COLOR, (f, "BaseColor")); g.out(MP.MP_ROUGHNESS, (f, "Roughness")); g.out(MP.MP_NORMAL, (f, "NormalWS")); g.done()
if do("M_TestPalm"):
    g = Graph("M_TestPalm", sub="/Test", two_sided=True); uv1 = g.node("TextureCoordinate", coordinate_index=1); st = g.hlsl("return U.x;", 1, U=uv1); fl = g.hlsl("return U.y;", 1, U=uv1)
    f = g.make("MaterialFunctionCall", dict(Stiffness=st, Flutter=fl, BendCm=g.const(110), FlutterCm=g.const(14)), material_function=unreal.load_asset(D + "/MF_Wind")); g.out(MP.MP_WORLD_POSITION_OFFSET, (f, "WorldPositionOffset")); g.out(MP.MP_BASE_COLOR, g.hlsl("return F > 0 ? float3(.07, .15, .035) : float3(.22, .17, .12);", 3, F=fl)); g.out(MP.MP_ROUGHNESS, g.const(.6)); g.done()
unreal.log("WORLDFX materials finished")
