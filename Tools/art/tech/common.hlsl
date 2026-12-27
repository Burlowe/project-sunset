#ifndef SUNSET_TECH
#define SUNSET_TECH
float2 StHash2(float2 p) { float3 q = frac(p.xyx * float3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
float StHash1(float2 p) { return StHash2(p).x; }
// Rings of rain drops on flat water: slope. P in metres
float2 StRipples(float2 P, float t, float Rain)
{
	float2 g = 0;
	for (int l = 0; l < 2; l++)
	{
		float2 q = P / (.17 + .11 * l) + l * 17.3, id = floor(q), f = q - id - .5; float h = StHash2(id + l * 7.7).x, a = t * (1.5 + .5 * h) + h * 9, n = floor(a), p = a - n; float2 j = StHash2(id + n * 1.7);
		if (j.y > Rain) continue;
		float2 v = f - (j - .5) * .5; float d = length(v) + 1e-4, x = (d - p * .46) * 34; g += v / d * sin(x) * exp(-x * x * .09) * (1 - p) * (1 - p) * smoothstep(.5, .3, d);
	}
	return g * .55;
}
// Rain on a surface. N: tangent space normal, Up: 1 on level ground, 0 on walls. Returns the puddle mask
float StWet(inout float3 C, inout float R, inout float3 N, inout float Spec, float H, float Up, float2 Pxy, float Dist, float Wet, float Rain, float T, float Por, float Pud, float2 Nz)
{
	float up = smoothstep(.2, .85, Up), w = saturate(Wet) * lerp(.6, 1, up); if (w < .004) return 0;
	float level = Nz.x * .86 + Nz.y * .14 + (.5 - H) * .22, pud = smoothstep(.0, .13, level - (1.0 - .36 * Pud * w)) * step(.01, Pud) * smoothstep(.93, .985, Up) * saturate(w * 1.6 - .3);
	C *= lerp(1, lerp(.92, .42, Por), w) * lerp(1, .72, pud); R = lerp(R, max(.07, R * lerp(.6, .30, up)), w * lerp(.6, 1, Por + .3)); R = lerp(R, .035, pud); N = normalize(lerp(N, float3(0, 0, 1), max(pud, w * .35))); Spec = lerp(Spec, .5, w);
	if (Rain > .01 && up > .2 && Dist < 28) N = normalize(N + float3(-StRipples(Pxy, T, Rain * .9) * saturate(1.3 - Dist / 24) * up * lerp(.25, 1, pud) * w, 0));
	return pud;
}
#endif
