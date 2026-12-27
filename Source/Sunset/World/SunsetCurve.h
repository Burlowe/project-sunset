#pragma once
#include "CoreMinimal.h"

/** Smooth curves through a few (x, y) keys without overshoot, for everything that changes over the day. */
namespace SunsetCurve
{
	/** Smooth step that also runs backwards (A > B), unlike FMath::SmoothStep. */
	inline float Step(float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); }

	inline float Eval(TConstArrayView<FVector2f> K, float X)
	{
		const int32 N = K.Num(); if (X <= K[0].X) return K[0].Y; if (X >= K[N - 1].X) return K[N - 1].Y;
		int32 I = 0; while (X > K[I + 1].X) ++I;
		const auto Slope = [&](int32 J) { return (K[J + 1].Y - K[J].Y) / (K[J + 1].X - K[J].X); };
		const auto Tangent = [&](int32 J) { if (J == 0) return Slope(0); if (J == N - 1) return Slope(N - 2); const float A = Slope(J - 1), B = Slope(J); return A * B <= 0 ? 0.f : 2.f * A * B / (A + B); };
		const float H = K[I + 1].X - K[I].X, T = (X - K[I].X) / H, T2 = T * T, T3 = T2 * T;
		return K[I].Y * (2 * T3 - 3 * T2 + 1) + Tangent(I) * H * (T3 - 2 * T2 + T) + K[I + 1].Y * (3 * T2 - 2 * T3) + Tangent(I + 1) * H * (T3 - T2);
	}
}
