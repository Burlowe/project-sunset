#include "UI/SunsetMap.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetProfile.h"
#include "Missions/SunsetMissions.h"
#include "UI/SunsetHUD.h"
#include "Vehicles/SunsetVehicle.h"
#include "AI/SunsetWanted.h"
#include "Rendering/RenderingCommon.h"

namespace SunsetUI
{
#include "UI/SunsetMapLabels.inl"

	FName PlaceIcon(FName Type, FName Id)
	{
		static const TMap<FName, FName> ById = { { "lighthouse", "lighthouse" }, { "marina", "boat" }, { "park", "tree" }, { "beach_north", "tree" }, { "beach_south", "tree" }, { "pier_end", "camera" } };
		if (const FName* I = ById.Find(Id)) return *I;
		static const TSet<FName> Own = { "home", "garage", "dealer", "clothes", "market", "food", "club", "police", "hospital", "fuel", "landmark" };
		return Own.Contains(Type) ? Type : FName("landmark");
	}

	FLinearColor PlaceColor(FName Type)
	{
		static const TMap<FName, FLinearColor> C = { { "home", Mint }, { "garage", Gold }, { "dealer", Gold }, { "clothes", Hex(0xF59AD0) }, { "market", Hex(0x8FD6F2) }, { "food", Hex(0xFFA77A) }, { "club", Hex(0xC79BFF) }, { "police", Blue }, { "hospital", Hex(0xFF7A86) }, { "fuel", Hex(0xFFD98F) } };
		const FLinearColor* F = C.Find(Type); return F ? *F : Soft;
	}

	TArray<FSunsetBlip> PlaceBlips(const USunsetCity* City)
	{
		TArray<FSunsetBlip> Out; if (!City) return Out;
		for (const FSunsetPoi& P : City->Pois)
		{
			if (P.Id == TEXT("player_start") || P.Id == TEXT("pier_start") || P.Type == TEXT("mission")) continue;
			FSunsetBlip B; B.Pos = P.Transform.GetLocation(); B.Icon = PlaceIcon(P.Type, P.Id); B.Color = PlaceColor(P.Type); B.Label = P.Name.ToString(); B.Group = P.Type; B.bMinor = P.Type == TEXT("landmark"); Out.Add(B);
		}
		return Out;
	}

	TArray<FVector> SearchRing(const ASunsetHUD* HUD)
	{
		TArray<FVector> Out; const USunsetWanted* W = HUD ? USunsetWanted::Get(HUD) : nullptr; if (!W || !W->IsSearching()) return Out; const double R = W->GetSearchRadius(); if (R < 500) return Out;
		for (int32 I = 0; I <= 48; ++I) { const double A = 2 * UE_DOUBLE_PI * I / 48; Out.Add(W->GetLastKnown() + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 0)); } return Out;
	}

	TArray<FSunsetBlip> LiveBlips(const ASunsetHUD* HUD)
	{
		TArray<FSunsetBlip> Out; if (!HUD) return Out; const UWorld* World = HUD->GetWorld(); FVector P;
		if (const USunsetMissions* M = USunsetMissions::Get(World))
	{
		const bool bRunning = M->GetPhase() == ESunsetMissionPhase::Running;
		for (const FSunsetMapMarker& K : M->GetMapMarkers())
		{
			FSunsetBlip B; B.Pos = K.Pos; B.Label = K.Label.ToString(); B.bRound = false; B.Group = "target"; B.bClamp = K.bMain;
			switch (K.Kind)
			{
			case ESunsetMarker::Mission: B.Icon = "mission"; B.Color = Coral; B.Size = 21; break;
			case ESunsetMarker::SideJob: B.Icon = "mission"; B.Color = Gold; B.Size = 19; break;
			case ESunsetMarker::Target: B.Icon = "target"; B.Color = Coral; B.Size = K.bMain ? 21 : 15; break;
			case ESunsetMarker::Race: B.Icon = "flag"; B.Color = Gold; B.Size = K.bMain ? 21 : 15; break;
			case ESunsetMarker::Car: B.Icon = "car_side"; B.Color = Mint; B.Size = 17; B.bRound = true; break;
			case ESunsetMarker::Enemy: B.Icon = "dot"; B.Color = Red; B.Size = 12; break;
			default: continue;		// shops are places of the town and drawn as such
			}
			Out.Add(B);
		}
		if (!Out.ContainsByPredicate([](const FSunsetBlip& B) { return B.bClamp; }) && M->GetTarget(P)) { FSunsetBlip B; B.Pos = P; B.Icon = bRunning ? "target" : "mission"; B.Color = Coral; B.Size = 21; B.bRound = false; B.bClamp = true; B.Group = "target"; Out.Insert(B, 0); }
	}
		if (HUD->HasWaypoint()) { FSunsetBlip B; B.Pos = HUD->GetWaypoint(); B.Icon = "waypoint"; B.Color = Gold; B.Size = 23; B.bRound = false; B.bClamp = true; B.Group = "waypoint"; Out.Add(B); }
		const bool bFlash = FMath::Frac(World->GetRealTimeSeconds() * 2.4f) < 0.5f;
		for (const TWeakObjectPtr<const AActor>& A : HUD->Police) if (A.IsValid()) { FSunsetBlip B; B.Pos = A->GetActorLocation(); B.Icon = "dot"; B.Color = bFlash ? Blue : Red; B.Size = 11; B.bRound = false; B.Group = "police"; Out.Add(B); }
		return Out;
	}

	FString StreetName(FName Road)
	{
		static TMap<FName, FString> Map; if (Map.IsEmpty()) for (const auto& P : GStreetNames) Map.Add(FName(P.Key), P.Value);
		const FString* S = Map.Find(Road); return S ? *S : FString();
	}
	TConstArrayView<FSunsetStreetLabel> StreetLabels() { return MakeConstArrayView(GStreetLabels); }

	void DrawBlip(FSunsetDraw& D, const FSunsetBlip& B, float X, float Y, float Scale, float Fade)
	{
		const float S = B.Size * Scale; const FLinearColor C = Alpha(B.Color, Fade);
		if (B.Icon == TEXT("dot")) { D.Disc(X, Y, S * 0.72f, Alpha(Night, 0.6f * Fade)); D.Disc(X, Y, S * 0.5f, C); return; }
		if (B.bRound) { D.Disc(X, Y, S * 0.86f, Alpha(Night, 0.88f * Fade)); D.Icon(B.Icon, X, Y, S, C); return; }
		const float Lift = B.Icon == TEXT("waypoint") ? S * 0.42f : 0.f;	// the tip of the pin marks the place
		D.Icon(B.Icon, X, Y - Lift, S * 1.34f, Alpha(Night, 0.85f * Fade)); D.Icon(B.Icon, X, Y - Lift, S, C);
	}

void FSunsetMapView::DrawRound(FSunsetDraw& D, float Opacity) const
{
	constexpr int32 N = 72; TArray<FSlateVertex> V; V.Reserve(N * 2 + 3); TArray<uint32> I; I.Reserve(N * 9); const float F = 0.8f / FMath::Max(0.1f, D.Geo.Scale);
	const FSlateBrush* B = Picture("map_vela"); const FLinearColor C = B ? FLinearColor(1, 1, 1, Opacity * D.Opacity) : Alpha(Panel, Opacity * D.Opacity);
	auto Add = [&](float PX, float PY, const FLinearColor& Tint) { V.Add(D.Vertex({ PX, PY }, MapUV(ToWorld({ PX, PY })), Tint)); };
	Add(X, Y, C);
	for (int32 K = 0; K <= N; ++K) { float S, Co; FMath::SinCos(&S, &Co, 2 * PI * K / N); Add(X + S * (Radius - F), Y - Co * (Radius - F), C); Add(X + S * (Radius + F), Y - Co * (Radius + F), Alpha(C, 0)); }
	for (uint32 K = 0; K < N; ++K) { const uint32 P = 1 + K * 2; I.Append({ 0, P, P + 2, P, P + 1, P + 3, P, P + 3, P + 2 }); }
	D.Mesh(B, V, I);
}

void FSunsetMapView::DrawRect(FSunsetDraw& D, float X0, float Y0, float W, float H, float Round) const
{
	if (Round <= 0.f) D.Box(X0, Y0, W, H, Sea); const FVector2f A = ToScreen(FVector(MapHalf, -MapHalf, 0)), B = ToScreen(FVector(-MapHalf, MapHalf, 0));
	TArray<FVector2f> Edge; if (Round > 0.f) for (int32 I = 0; I <= 16; ++I) { float S, C; FMath::SinCos(&S, &C, PI * 0.5f * (I <= 8 ? I / 8.f : (I - 9) / 7.f)); Edge.Add(I <= 8 ? FVector2f(X0 + Round * (1 - C), Y0 + Round * (1 - S)) : FVector2f(X0 + W - Round * (1 - S), Y0 + Round * (1 - C))); }
	const float L = FMath::Max(A.X, X0), T = FMath::Max(A.Y, Y0), R = FMath::Min(B.X, X0 + W), Bt = FMath::Min(B.Y, Y0 + H); if (Round <= 0.f && (R <= L || Bt <= T)) return;
	if (Round > 0.f) Edge.Append({ FVector2f(X0 + W, Y0 + H), FVector2f(X0, Y0 + H) }); else Edge = { FVector2f(L, T), FVector2f(R, T), FVector2f(R, Bt), FVector2f(L, Bt) };
	const FSlateBrush* Pic = Picture("map_vela"); if (!Pic) return; const FLinearColor C(1, 1, 1, D.Opacity); TArray<FSlateVertex> V; TArray<uint32> Index; for (const FVector2f& P : Edge) V.Add(D.Vertex(P, MapUV(ToWorld(P)), C)); for (int32 I = 1; I + 1 < V.Num(); ++I) Index.Append({ 0u, uint32(I), uint32(I + 1) });
	D.Mesh(Pic, V, Index);
}

void FSunsetMapView::DrawRoute(FSunsetDraw& D, const TArray<FVector>& Points, const FLinearColor& Color, float Thick, bool bRound) const
{
	TArray<TArray<FVector2f>> Parts; TArray<FVector2f> Part; const FVector2f M(X, Y); const float R = Radius - 3.f;
	auto Flush = [&] { if (Part.Num() > 1) Parts.Add(Part); Part.Reset(); };
	auto Push = [&](const FVector2f& P) { if (Part.Num() == 0 || FVector2f::DistSquared(Part.Last(), P) > 2.f) Part.Add(P); };
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		FVector2f A = ToScreen(Points[I]), B = ToScreen(Points[I + 1]);
		if (bRound)
		{
			const FVector2f E = B - A, Q = A - M; const float a = E.SizeSquared(), b = 2 * FVector2f::DotProduct(Q, E), c = Q.SizeSquared() - R * R, Disc = b * b - 4 * a * c;
			if (a < 1e-4f) continue; if (Disc <= 0) { Flush(); continue; }
			const float S = FMath::Sqrt(Disc), T0 = (-b - S) / (2 * a), T1 = (-b + S) / (2 * a); if (T1 <= 0 || T0 >= 1) { Flush(); continue; }
			const FVector2f A2 = A + E * FMath::Max(0.f, T0), B2 = A + E * FMath::Min(1.f, T1); if (T0 > 0) Flush(); Push(A2); Push(B2); if (T1 < 1) Flush();
		}
		else { Push(A); Push(B); }
	}
	Flush();
	for (const TArray<FVector2f>& P : Parts) D.Lines(P, Alpha(Night, 0.55f), Thick + 3.5f);
	for (const TArray<FVector2f>& P : Parts) { D.Lines(P, Color, Thick); for (const FVector2f& E : { P[0], P.Last() }) D.Disc(E.X, E.Y, Thick * 0.5f, Color); }
}
}
