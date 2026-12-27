#include "AI/SunsetTrafficPath.h"
#include "Sunset.h"
#include "HAL/PlatformTime.h"

namespace
{
	constexpr float TouchWidth = 265.f;		// cars on two lanes touch when the lane middles are closer than this
	constexpr float SideGrip = 230.f;		// cm/s2 a normal driver accepts in a bend
	constexpr float BendBrake = 200.f;		// cm/s2 for slowing down before a bend

	float DirYaw(const FVector& D) { return FMath::RadiansToDegrees(FMath::Atan2(float(D.Y), float(D.X))); }
}

void FSunsetRoads::Build(const USunsetCity& InCity)
{
	const double T0 = FPlatformTime::Seconds(); City = &InCity; const TArray<FSunsetLane>& L = City->Lanes;
	Extra.SetNum(L.Num()); RoadLanes.Reset(); EdgeLanes.Reset();
	for (const FSunsetLane& A : L)
	{
		FSunsetLaneExtra& X = Extra[A.Id]; const int32 N = A.Points.Num(); if (N < 2) continue;
		if (!A.bJunction) { RoadLanes.Add(A.Id); for (int32 J : A.Next) Extra[J].From = A.Id; }
		X.Cap.SetNum(N);
		for (int32 I = 0; I < N; ++I)
		{
			float V = A.SpeedLimit / 0.036f;
			if (I > 0 && I + 1 < N)
			{
				const FVector U = A.Points[I] - A.Points[I - 1], W = A.Points[I + 1] - A.Points[I];
				const float Ang = FMath::Abs(FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(DirYaw(U), DirYaw(W)))), Arc = 0.5f * float(U.Size2D() + W.Size2D());
				if (Ang > 0.004f) V = FMath::Min(V, FMath::Sqrt(SideGrip * Arc / Ang));
			}
			X.Cap[I] = FMath::Max(V, 280.f);
		}
		for (int32 I = N - 2; I >= 0; --I) X.Cap[I] = FMath::Min(X.Cap[I], FMath::Sqrt(FMath::Square(X.Cap[I + 1]) + 2 * BendBrake * (A.Distance[I + 1] - A.Distance[I])));
		if (A.bJunction) { FVector D0, D1; A.At(0, &D0); A.At(A.Length, &D1); const float Turn = FMath::FindDeltaAngleDegrees(DirYaw(D0), DirYaw(D1)); X.Turn = Turn > 35 ? 1 : Turn < -35 ? -1 : 0; }
		else if (!A.Side.Num())
		{
			float Best = 900.f; const FVector Mid = A.At(A.Length / 2);
			for (const FSunsetLane& B : L) if (!B.bJunction && B.FromNode == A.ToNode && B.ToNode == A.FromNode) { const float D = FVector::Dist2D(B.At(B.Length / 2), Mid); if (D < Best) { Best = D; X.Opposite = B.Id; } }
		}
	}
	// where two ways through a junction touch: fine steps, because the city data has points far apart
	auto Fine = [](const FSunsetLane& A) { TArray<FVector2D> P; for (float S = 0; S < A.Length; S += 50.f) P.Add(FVector2D(A.At(S))); P.Add(FVector2D(A.Points.Last())); return P; };
	TMap<int32, TArray<int32>> AtNode; for (const FSunsetLane& A : L) if (A.bJunction) AtNode.FindOrAdd(A.FromNode).Add(A.Id);
	for (const auto& Pair : AtNode)
	{
		TArray<TArray<FVector2D>> P; for (int32 Id : Pair.Value) P.Add(Fine(L[Id]));
		for (int32 I = 0; I < Pair.Value.Num(); ++I) for (int32 J = I + 1; J < Pair.Value.Num(); ++J)
		{
			const int32 A = Pair.Value[I], B = Pair.Value[J]; const bool bSame = Extra[A].From == Extra[B].From;
			float A0 = 1e9f, A1 = -1, B0 = 1e9f, B1 = -1;
			for (int32 K = 0; K < P[I].Num(); ++K)
			{
				bool bHit = false;
				for (int32 M = 0; M < P[J].Num(); ++M) if (FVector2D::DistSquared(P[I][K], P[J][M]) < FMath::Square(TouchWidth)) { bHit = true; B0 = FMath::Min(B0, M * 50.f); B1 = FMath::Max(B1, M * 50.f); }
				if (bHit) { A0 = FMath::Min(A0, K * 50.f); A1 = FMath::Max(A1, K * 50.f); }
			}
			if (A1 < 0) continue;
			Extra[A].Zones.Add({ B, A0, A1, B0, B1, bSame }); Extra[B].Zones.Add({ A, B0, B1, A0, A1, bSame });
		}
	}
	for (int32 E = 0; E < City->WalkEdges.Num(); ++E)
	{
		const FSunsetWalkEdge& W = City->WalkEdges[E]; if (!W.bCrossing) continue;
		const FVector2D P(City->WalkNodes[W.A].Pos), Q(City->WalkNodes[W.B].Pos), PQ = Q - P; const float Len = float(PQ.Size());
		for (const FSunsetLane& A : L) for (int32 I = 0; I + 1 < A.Points.Num(); ++I)
		{
			const FVector2D C(A.Points[I]), CD = FVector2D(A.Points[I + 1]) - C; const double Den = FVector2D::CrossProduct(PQ, CD); if (FMath::Abs(Den) < 1) continue;
			const double T = FVector2D::CrossProduct(C - P, CD) / Den, U = FVector2D::CrossProduct(C - P, PQ) / Den; if (T < 0 || T > 1 || U < 0 || U > 1) continue;
			const float Sin = FMath::Max(0.45f, float(FMath::Abs(Den) / FMath::Max(1.0, PQ.Size() * CD.Size()))), S = A.Distance[I] + float(U) * (A.Distance[I + 1] - A.Distance[I]);
			Extra[A.Id].Crossings.Add({ E, S, W.Width * 0.5f / Sin, float(T) * Len }); EdgeLanes.FindOrAdd(E).Add({ A.Id, S, float(T) * Len }); break;
		}
	}
	int32 Zones = 0; for (const FSunsetLaneExtra& X : Extra) Zones += X.Zones.Num();
	UE_LOG(LogSunset, Display, TEXT("Traffic: %d road lanes, %d touching pairs in junctions, %d zebra crossings, tables built in %.0f ms"), RoadLanes.Num(), Zones / 2, EdgeLanes.Num(), (FPlatformTime::Seconds() - T0) * 1000);
}

float FSunsetRoads::CapAt(int32 Id, float S) const
{
	const FSunsetLane& A = Lane(Id); const TArray<float>& C = Extra[Id].Cap; int32 I = 0; while (I + 2 < A.Points.Num() && A.Distance[I + 1] < S) ++I;
	return FMath::Lerp(C[I], C[I + 1], FMath::Clamp((S - A.Distance[I]) / FMath::Max(1.f, A.Distance[I + 1] - A.Distance[I]), 0.f, 1.f));
}

void FSunsetLanePath::Advance(const FSunsetRoads& R, float Ds)
{
	S += Ds;
	while (Lanes.Num() > 1 && S > R.Lane(Lanes[0]).Length) { S -= R.Lane(Lanes[0]).Length; Prev = Lanes[0]; Lanes.RemoveAt(0); }
}

float FSunsetLanePath::Length(const FSunsetRoads& R) const { float D = -S; for (int32 Id : Lanes) D += R.Lane(Id).Length; return D; }

void FSunsetLanePath::Extend(const FSunsetRoads& R, float Ahead, FRandomStream& Rng, const FVector* Toward)
{
	float Left = Length(R);
	while (Lanes.Num() && Lanes.Num() < 8 && (Left < Ahead || Lanes.Num() < 4))
	{
		const TArray<int32>& Next = R.Lane(Lanes.Last()).Next; if (!Next.Num()) return;
		int32 Pick = Next[0];
		if (Next.Num() > 1)
		{
			float Sum = 0; float W[8] = {}; const int32 N = FMath::Min(Next.Num(), 8);
			for (int32 I = 0; I < N; ++I)
			{
				const FSunsetLane& J = R.Lane(Next[I]); W[I] = R.Extra[J.Id].Turn == 0 ? 0.52f : R.Extra[J.Id].Turn > 0 ? 0.26f : 0.22f;
				if (Toward) { FVector D; const FVector P = J.At(J.Length, &D); W[I] *= 1.f + 0.85f * float(D | (*Toward - P).GetSafeNormal2D()); }
				Sum += W[I];
			}
			float X = Rng.FRand() * Sum; for (int32 I = 0; I < N; ++I) { Pick = Next[I]; if ((X -= W[I]) <= 0) break; }
		}
		Lanes.Add(Pick); Left += R.Lane(Pick).Length;
	}
}

void FSunsetLanePath::Follow(const FSunsetRoads& R, const TArray<int32>& Route, const FVector& Pos)
{
	Lanes.Reset(); Prev = INDEX_NONE; if (!Route.Num()) return;
	int32 First = 0; while (First + 1 < Route.Num() && R.Lane(Route[First]).Side.Contains(Route[First + 1])) ++First;	// the next turn needs another lane: go for that one now
	for (int32 I = First; I < Route.Num() && Lanes.Num() < 8; ++I) if (I + 1 >= Route.Num() || !R.Lane(Route[I]).Side.Contains(Route[I + 1])) Lanes.Add(Route[I]);
	S = R.Lane(Lanes[0]).Project(Pos);
}

FVector FSunsetLanePath::Sample(const FSunsetRoads& R, float Offset, FVector* OutDir) const
{
	float D = S + Offset;
	if (D < 0)
	{
		if (Prev != INDEX_NONE) return R.Lane(Prev).At(FMath::Max(0.f, R.Lane(Prev).Length + D), OutDir);
		FVector Dir; const FVector P = R.Lane(Lanes[0]).At(0, &Dir); if (OutDir) *OutDir = Dir; return P + Dir * D;
	}
	for (int32 I = 0; I < Lanes.Num(); ++I)
	{
		const FSunsetLane& L = R.Lane(Lanes[I]); if (D <= L.Length) return L.At(D, OutDir);
		D -= L.Length;
		if (I + 1 == Lanes.Num()) { FVector Dir; const FVector P = L.At(L.Length, &Dir); if (OutDir) *OutDir = Dir; return P + Dir * D; }
	}
	return FVector::ZeroVector;
}

float FSunsetLanePath::SpeedCap(const FSunsetRoads& R, float Brake, float Scale) const
{
	float V = R.CapAt(Lanes[0], S) * Scale, D = R.Lane(Lanes[0]).Length - S;
	for (int32 I = 1; I < Lanes.Num() && D < 9000.f; ++I)
	{
		const float C = R.Extra[Lanes[I]].Cap[0] * Scale; V = FMath::Min(V, FMath::Sqrt(C * C + 2 * Brake * FMath::Max(0.f, D))); D += R.Lane(Lanes[I]).Length;
	}
	return V;
}
