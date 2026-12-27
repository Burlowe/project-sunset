#ifndef SUNSET_WET
#define SUNSET_WET
float2 SwH2(float2 p) { float3 q = frac(p.xyx * float3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
// Rings of rain drops on a flat wet surface: slope of the water. P in metres
float2 SwRipples(float2 P, float t, float Rain)
{
	float2 g = 0;
	for (int l = 0; l < 3; l++)
	{
		float2 q = P / (.17 + .09 * l) + l * 17.3, id = floor(q), f = q - id - .5; float h = SwH2(id + l * 7.7).x, a = t * (1.5 + .5 * h) + h * 9, n = floor(a), p = a - n; float2 j = SwH2(id + n * 1.7);
		if (j.y > Rain) continue;
		float2 v = f - (j - .5) * .5; float d = length(v) + 1e-4, x = (d - p * .46) * 34; g += v / d * sin(x) * exp(-x * x * .09) * (1 - p) * (1 - p) * smoothstep(.5, .3, d);
	}
	return g * .55;
}
#endif
