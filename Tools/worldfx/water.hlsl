#ifndef SUNSET_WATER
#define SUNSET_WATER
// The sea of Santa Vela in metres; W = (north, east). SunsetOcean.cpp holds the same functions for the game: change both.
float SwHash(float n) { n = frac(n * 0.1031); n *= n + 33.33; n *= n + n; return frac(n); }
float SwOpen(float2 W) { return 1 - smoothstep(-200, 60, W.y); }										// 1 open ocean, 0 the bay
float SwShore(float2 W)																					// distance to the waterline, + over water
{
	float x = W.x + 4.1, c = cos(3.14159265 * clamp(x, -400, 400) / 540);
	float a = max(-268 + 5 * sin(x / 47) + 3 * sin(x / 19) - 17 * c - W.y, W.y - (279 - 6.2 * c)), n = abs(W.x) - 352 - 6 * sin(W.y / 41);
	return a > 0 && n > 0 ? length(float2(a, n)) : max(a, n);
}
static const float4 SwSwell[6] = { float4(.10, 41, .150, 0.0), float4(-.34, 29, .110, 2.1), float4(.42, 19.7, .075, 4.4), float4(-.12, 12.9, .050, 1.2), float4(.71, 8.3, .030, 5.1), float4(-.62, 5.7, .020, 3.3) };	// angle from east, length, height, phase
float3 SwWaves(float2 W, float s, float t, float Sea, float Cell, out float2 Slope)
{
	float Shelter = smoothstep(3, 95, s) * lerp(.14, 1, SwOpen(W)) * Sea; float3 d = 0; Slope = 0;
	for (int i = 0; i < 6; i++)
	{
		float4 q = SwSwell[i]; float2 D = float2(sin(q.x), cos(q.x)); float k = 6.2831853 / q.y, h = k * dot(D, W) - sqrt(9.81 * k) * t + q.w, A = q.z * Shelter * saturate(q.y / (Cell * 4) - .6), S = sin(h), C = cos(h);
		d += float3(D * A * .8 * C, A * S); Slope += D * (k * A * C / max(.4, 1 - .8 * k * A * S));
	}
	return d;
}
// Breakers rolling to the west beach, and the sheet of water that runs up the sand. x: height, y: foam
float2 SwSurf(float2 W, float s, float t, float Sea)
{
	const float T = 7.5; float o = saturate(SwOpen(W) * 1.6 - .5); if (o <= 0 || s > 110 || s < -30) return 0;
	float wob = .24 * sin(W.x / 61 + 1.3) + .13 * sin(W.x / 23 + 4) + .04 * sin(W.x / 7.3), f = t / T + 3 * (sqrt(max(s, 0) + 4) - 2) / T + wob, n = floor(f), w = f - n - .5, r = SwHash(n);
	float H = lerp(.5, 1, r) * lerp(.4, 1, .5 + .5 * sin(W.x / (31 + 30 * r) + r * 40)) * lerp(.8, 1.35, saturate(Sea - 1)), broken = 1 - smoothstep(13, 13 + 16 * H, s);
	float hump = w < 0 ? exp(-w * w / .0022) : exp(-w * w / .014), env = (1 - smoothstep(30, 95, s)) * lerp(.22, 1, smoothstep(0, 21, s)) * smoothstep(-6, 3, s);
	float foam = broken * smoothstep(.22, .5, H) * smoothstep(-2, 4, s) * saturate(1.3 * exp(-pow((w + .012) / .045, 2)) + (w > 0 ? .85 * exp(-w * 3.6) : 0));
	float g = t / T + wob - .5, m = floor(g), q = g - m, R = lerp(.5, 1, SwHash(m)) * lerp(.4, 1, .5 + .5 * sin(W.x / (31 + 30 * SwHash(m)) + SwHash(m) * 40));
	float run = q < .26 ? sin(q / .26 * 1.5708) : pow(cos((q - .26) / .74 * 1.5708), 1.4), sheet = .20 * R * run * (1 - smoothstep(0, 10, s));
	return float2((.62 * H * hump * env + sheet) * o, foam * o);
}
#endif
