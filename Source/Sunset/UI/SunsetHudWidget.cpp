#include "UI/SunsetHudWidget.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetInterfaces.h"
#include "Core/SunsetProfile.h"
#include "GameFramework/PlayerController.h"
#include "Missions/SunsetMissions.h"
#include "Player/SunsetCharacter.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetUISettings.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

namespace SunsetUI
{

// ---- sizes and places of the HUD, 1080p pixels
namespace
{
	constexpr float MapR = 112.f, RingGap = 10.f, RingThick = 5.f;
	constexpr float MapWalkRange = 105.f, MapDriveRange = 175.f, MapFastRange = 260.f;		// metres from the middle to the edge
	constexpr float SpeedR = 104.f, SpeedFrom = -128.f, SpeedTo = 128.f;
	constexpr float NoteWidth = 372.f, GoalWidth = 470.f, SubtitleWidth = 940.f;
	constexpr float LowHealth = 0.3f, LowTime = 15.f;
	float Follow(float Now, float Goal, float Dt, float Speed) { return FMath::FInterpTo(Now, Goal, Dt, Speed); }
	float Pulse(float Time, float Hz) { return 0.5f + 0.5f * FMath::Sin(Time * Hz * 2.f * PI); }
}

void SSunsetHud::Construct(const FArguments&, ASunsetHUD* InHUD)
{
	HUD = InHUD; SetCanTick(true); SetVisibility(EVisibility::HitTestInvisible); Places = PlaceBlips(USunsetCity::Get(InHUD));
}

void SSunsetHud::Tick(const FGeometry& Geo, const double Now, const float RawDt)
{
	const ASunsetHUD* U = HUD.Get(); if (!U || !U->GetWorld()) return;
	const float Dt = FMath::Min(RawDt, 0.1f); Time += Dt; const bool bPaused = U->GetWorld()->IsPaused();
	Show = U->bCinematic ? 0.f : FMath::FInterpConstantTo(Show, U->HudVisible() && !U->IsMenuOpen() ? 1.f : 0.f, Dt, 5.f);
	const ASunsetCharacter* C = ASunsetCharacter::Get(U); if (!C || bPaused) return;
	const ASunsetVehicle* V = C->GetVehicle(); const APlayerCameraManager* Cam = U->PlayerOwner ? U->PlayerOwner->PlayerCameraManager : nullptr;

	if (V && LastCar.Get() != V) { CarAge = 0; CarName = V->GetSpec().Name.ToString(); CarHealth = V->GetHealth01(); Speed = 0; } LastCar = V; CarAge += Dt;
	InCar = Follow(InCar, V ? 1.f : 0.f, Dt, Easy);
	if (V) { Speed = Follow(Speed, FMath::Abs(V->GetSpeedKmh()), Dt, 14.f); Rpm = Follow(Rpm, FMath::Clamp(V->GetRpm01(), 0.f, 1.f), Dt, 18.f); CarHealth = Follow(CarHealth, V->GetHealth01(), Dt, 5.f); }

	Health = Follow(Health, C->GetHealth01(), Dt, 14.f); HealthLag = Health > HealthLag ? Health : FMath::FInterpConstantTo(HealthLag, Health, Dt, 0.25f); Stamina = Follow(Stamina, C->GetStamina01(), Dt, 12.f);
	HealthShow = FMath::FInterpConstantTo(HealthShow, Health < 0.985f || U->HurtAge < 3.f ? 1.f : 0.f, Dt, Health < 0.985f ? 5.f : 0.8f);
	StaminaShow = FMath::FInterpConstantTo(StaminaShow, Stamina < 0.985f ? 1.f : 0.f, Dt, Stamina < 0.985f ? 5.f : 0.8f);

	const USunsetWanted* Wanted = USunsetWanted::Get(U); const int32 S = Wanted ? Wanted->GetStars() : 0;
	Stars = FMath::FInterpConstantTo(Stars, S > 0 ? 1.f : 0.f, Dt, 4.f); if (S > LastStars) StarsPop = 1.f; LastStars = S; StarsPop = Follow(StarsPop, 0.f, Dt, 5.f);
	MoneyShow = FMath::FInterpConstantTo(MoneyShow, U->MoneyAge < 5.f ? 1.f : 0.f, Dt, 4.f);
	NotesY = Follow(NotesY, Margin + Stars * 62.f + MoneyShow * 62.f, Dt, Easy);

	// the interaction hint keeps its words while it fades
	const ISunsetInteractable* Use = Cast<ISunsetInteractable>(C->Focus.Get()); const bool bUse = Use && !V && Use->CanInteract(C) && !C->IsDead() && !C->IsArrested() && !C->HasOpponent();
	if (bUse) { HintText = Use->GetInteractionText(C).ToString(); bHintCar = Cast<ASunsetVehicle>(C->Focus.Get()) != nullptr; } HintShow = FMath::FInterpConstantTo(HintShow, bUse ? 1.f : 0.f, Dt, 7.f);

	const USunsetMissions* M = USunsetMissions::Get(U); const FString Goal = M && !M->GetChoices().Num() ? M->GetObjectiveText().ToString() : FString(); if (!Goal.IsEmpty() && M) GoalTitle = M->GetActiveTitle().ToString();
	FSunsetMeter Mt; if (M && M->GetMeter(Mt)) Meter = Follow(Meter, Mt.Value, Dt, 8.f); ChoiceShow = FMath::FInterpConstantTo(ChoiceShow, M && M->GetChoices().Num() ? 1.f : 0.f, Dt, 5.f);
	if (!Goal.IsEmpty() && Goal != GoalText) { GoalText = Goal; GoalLines = Wrap(Goal, Font(EFace::Medium, Body + 1), GoalWidth - 34.f); GoalFlash = 0; }
	GoalFlash += Dt; GoalShow = FMath::FInterpConstantTo(GoalShow, Goal.IsEmpty() ? 0.f : 1.f, Dt, 3.f);

	// the map turns with the camera and looks ahead while driving
	const float WantHeading = GetDefault<USunsetUISettings>()->bMapTurns && Cam ? float(Cam->GetCameraRotation().Yaw) : 0.f; Heading += FMath::FindDeltaAngleDegrees(Heading, WantHeading) * FMath::Min(1.f, Dt * 20.f);
	const float Range = V ? FMath::Lerp(MapDriveRange, MapFastRange, FMath::Clamp((Speed - 60.f) / 120.f, 0.f, 1.f)) : MapWalkRange; MapRange = Follow(MapRange, Range, Dt, 1.6f);
	MapPos = V ? V->GetActorLocation() : C->GetActorLocation(); PlayerYaw = float((V ? V->GetActorRotation() : C->GetActorRotation()).Yaw);
	const float Ahead = InCar * MapRange * 100.f * 0.42f, A = FMath::DegreesToRadians(Heading); MapCenter = FVector2D(MapPos) + FVector2D(FMath::Cos(A), FMath::Sin(A)) * Ahead;
}

int32 SSunsetHud::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const ASunsetHUD* U = HUD.Get(); if (!U || U->bCinematic || Show <= 0.001f) return Layer;
	const double T0 = FPlatformTime::Seconds(); W = Geo.GetLocalSize().X; H = Geo.GetLocalSize().Y; FSunsetDraw D(Geo, Out, Layer, Show);
	Vignette(D); { const float T = U->Titles.Num() ? Envelope(U->Titles[0].Age, U->Titles[0].Life, 0.4f, 0.6f) : 0.f; D.Opacity = Show * (1.f - 0.85f * T); Marks(D); D.Opacity = Show; } Minimap(D); Speedo(D); Corner(D); Objective(D); Hint(D); Choices(D); Subtitle(D); BigTitle(D); Saving(D);
	CostMs = FMath::Lerp(CostMs, float(FPlatformTime::Seconds() - T0) * 1000.f, 0.05f);
	return D.Layer;
}

void SSunsetHud::Vignette(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get(); const float Hit = U->Hurt * FMath::Exp(-U->HurtAge * 2.4f), Low = Health < LowHealth ? (1.f - Health / LowHealth) * (0.45f + 0.25f * Pulse(Time, 1.1f)) : 0.f;
	const float A = FMath::Clamp(Hit * 0.95f + Low, 0.f, 0.95f); if (A > 0.01f) D.Image("vignette", -2, -2, W + 4, H + 4, Hex(0xB0122A, A));
}

bool SSunsetHud::Project(const FVector& P, FVector2f& Out) const
{
	const APlayerController* PC = HUD->PlayerOwner; if (!PC || !PC->PlayerCameraManager) return false;
	const FVector Rel = PC->PlayerCameraManager->GetCameraRotation().UnrotateVector(P - PC->PlayerCameraManager->GetCameraLocation());
	const float Tan = FMath::Tan(FMath::DegreesToRadians(PC->PlayerCameraManager->GetFOVAngle() * 0.5f)), F = W * 0.5f / Tan; const float Depth = FMath::Max(1.f, float(FMath::Abs(Rel.X)));
	Out = FVector2f(W * 0.5f + float(Rel.Y) / Depth * F, H * 0.5f - float(Rel.Z) / Depth * F); if (Rel.X <= 1.f) { Out.Y = H * 2.f; return false; }
	return true;
}

void SSunsetHud::Mark(FSunsetDraw& D, const FVector& P, FName Icon, const FLinearColor& Color, float NearFade) const
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get()); if (!C) return;
	FVector2f Q; bool bIn = Project(P, Q); const float Dist = float(FVector::Dist(P, C->GetActorLocation())); const float Fade = FMath::Clamp((Dist - NearFade) / 400.f, 0.f, 1.f); if (Fade <= 0.f) return;
	const FVector2f M(W * 0.5f, H * 0.5f - 80.f), R(W * 0.5f - 150.f, H * 0.5f - 210.f); FVector2f E = (Q - M) / R; const float L = E.Size(); float Turn = 0.f;
	const bool bOut = !bIn || L > 1.f; if (bOut) { E /= FMath::Max(L, 0.001f); Q = M + E * R; Turn = FMath::RadiansToDegrees(FMath::Atan2(E.X * R.X, -E.Y * R.Y)); }
	const float A = Fade * (bOut ? 0.95f : 0.9f), Bob = bOut ? 0.f : FMath::Sin(Time * 2.6f) * 2.5f;
	if (bOut) { const float T = FMath::DegreesToRadians(Turn); D.Icon("play", Q.X + FMath::Sin(T) * 29.f, Q.Y - FMath::Cos(T) * 29.f, 15.f, Alpha(Color, A), Turn - 90.f, true); }
	D.Image("glow", Q.X - 36, Q.Y - 36 + Bob, 72, 72, Alpha(Night, 0.5f * A)); D.Icon(Icon, Q.X, Q.Y + Bob, 27.f, Alpha(Night, 0.7f * A)); D.Icon(Icon, Q.X, Q.Y + Bob, 21.f, Alpha(Color, A));
	D.Text(Metres(Dist), Q.X, Q.Y + 27.f + (bOut ? 8.f : 0.f), Font(EFace::Bold, Tiny), Alpha(Cream, A), 0.5f, 1.f);
}

void SSunsetHud::Marks(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get();
	if (const USunsetMissions* M = USunsetMissions::Get(U); M && M->GetCountdown() < 0)
	{
		const bool bRun = M->GetPhase() == ESunsetMissionPhase::Running; const TArray<FVector> T = M->GetTargets();
		for (int32 I = 0; I < T.Num(); ++I) if (I == 0 || FVector::Dist2D(T[I], MapPos) < 30000.f) Mark(D, T[I] + FVector(0, 0, 210), bRun ? "target" : "mission", I ? Alpha(Coral, 0.7f) : Coral, bRun ? 350.f : 900.f);
	}
	if (U->HasWaypoint()) Mark(D, U->GetWaypoint() + FVector(0, 0, 260), "waypoint", Gold, 1200.f);

	const APlayerController* PC = U->PlayerOwner; if (!PC || !PC->PlayerCameraManager) return; const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
	for (const FSunsetHudBark& B : U->Barks)
	{
		FVector2f Q; if (!B.Over.IsValid() || !Project(B.Over->GetActorLocation() + B.Offset, Q)) continue;
		const float Dist = float(FVector::Dist(Eye, B.Over->GetActorLocation())) / 100.f, A = Envelope(B.Age, B.Life, 0.15f, 0.4f) * FMath::Clamp((26.f - Dist) / 8.f, 0.f, 1.f); if (A <= 0.01f) continue;
		const float S = FMath::Clamp(9.f / Dist, 0.72f, 1.f); const FSlateFontInfo F = Font(EFace::Medium, Small * S); const TArray<FString> Rows = Wrap(B.Text, F, 300.f * S); float BW = 0; for (const FString& R : Rows) BW = FMath::Max(BW, Measure(R, F).X);
		const float RowH = 23.f * S, BH = Rows.Num() * RowH + 14.f * S, X = Q.X - BW / 2 - 13.f, Y = Q.Y - BH + (1.f - Ease(B.Age / 0.2f)) * 8.f;
		D.Box(X, Y, BW + 26.f, BH, Alpha(Night, 0.62f * A), 9.f); for (int32 I = 0; I < Rows.Num(); ++I) D.Text(Rows[I], Q.X, Y + 7.f * S + RowH * (I + 0.5f), F, Alpha(Cream, A), 0.5f);
	}
}

void SSunsetHud::Minimap(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get(); const float X = Margin + MapR + RingGap, Y = H - Margin - MapR - RingGap;
	FSunsetMapView V; V.Center = MapCenter; V.PxPerM = MapR / MapRange; V.Heading = Heading; V.X = X; V.Y = Y; V.Radius = MapR;
	const USunsetWanted* Wanted = USunsetWanted::Get(U); const bool bSeen = Wanted && Wanted->GetStars() > 0 && Wanted->IsSeen();

	D.Image("glow", X - MapR * 1.75f, Y - MapR * 1.75f, MapR * 3.5f, MapR * 3.5f, FLinearColor(0, 0, 0.01f, 0.42f));
	V.DrawRound(D, 0.94f); if (const TArray<FVector> Ring = SearchRing(U); Ring.Num()) V.DrawRoute(D, Ring, Alpha(Blue, 0.8f), 2.6f, true);
	bool bMission = false; FVector Goal; const bool bGoal = U->GetGoal(Goal, &bMission);
	if (bGoal && U->GetRoute().Num() > 1)
	{
		// the line starts at the player, not where he was when the route was made
		const TArray<FVector>& R = U->GetRoute(); int32 Near = 0; double Best = 1e18; for (int32 I = 0; I + 1 < FMath::Min(R.Num(), 40); ++I) { const double L = FMath::PointDistToSegmentSquared(FVector(MapPos.X, MapPos.Y, 0), FVector(R[I].X, R[I].Y, 0), FVector(R[I + 1].X, R[I + 1].Y, 0)); if (L < Best) { Best = L; Near = I; } }
		TArray<FVector> Rest; Rest.Reserve(R.Num() - Near); Rest.Add(MapPos); Rest.Append(R.GetData() + Near + 1, R.Num() - Near - 1); V.DrawRoute(D, Rest, bMission ? Coral : Gold, 4.6f, true);
	}

	auto Draw = [&](const FSunsetBlip& B)
	{
		FVector2f Q = V.ToScreen(B.Pos); const FVector2f E = Q - FVector2f(X, Y); const float L = E.Size(), Edge = MapR - 9.f;
		if (B.bClamp) { if (L > Edge) Q = FVector2f(X, Y) + E * (Edge / L); DrawBlip(D, B, Q.X, Q.Y, L > Edge ? 0.86f : 1.f); }
		else if (L < Edge + 4.f) DrawBlip(D, B, Q.X, Q.Y, 1.f, FMath::Clamp((Edge + 4.f - L) / 10.f, 0.f, 1.f));
	};
	for (const FSunsetBlip& B : Places) if (!B.bMinor) Draw(B);
	const TArray<FSunsetBlip> Live = LiveBlips(U); for (int32 I = Live.Num() - 1; I >= 0; --I) Draw(Live[I]);
	const FVector2f Me = V.ToScreen(MapPos); D.Icon("arrow", Me.X, Me.Y, 25.f, Alpha(Night, 0.9f), PlayerYaw - Heading); D.Icon("arrow", Me.X, Me.Y, 18.5f, Cream, PlayerYaw - Heading);

	// ring: a thin line, health on the left, stamina on the right, both only when they matter
	const float R = MapR + RingGap * 0.5f + RingThick * 0.5f; const float Beat = Pulse(Time, 1.6f);
	const FLinearColor Rim = bSeen ? Pulse(Time, 1.2f) > 0.5f ? Blue : Red : Alpha(Cream, 0.42f);
	D.Arc(X, Y, MapR + 1.f, bSeen ? 3.f : 2.2f, 0, 360, Rim, Rim, false);
	if (HealthShow > 0.01f)
	{
		const FLinearColor C = Health < LowHealth ? FMath::Lerp(Red, Hex(0xFF9AA4), Beat * 0.6f) : Cream; D.Arc(X, Y, R, RingThick, 196, 344, Alpha(Night, 0.62f * HealthShow), Alpha(Night, 0.62f * HealthShow));
		if (HealthLag > Health + 0.01f) D.Arc(X, Y, R, RingThick, 196, 196 + 148 * HealthLag, Alpha(Red, 0.8f * HealthShow), Alpha(Red, 0.8f * HealthShow));
		if (Health > 0.01f) D.Arc(X, Y, R, RingThick, 196, 196 + 148 * Health, Alpha(C, HealthShow), Alpha(C, HealthShow));
	}
	if (StaminaShow > 0.01f)
	{
		D.Arc(X, Y, R, RingThick, 164, 16, Alpha(Night, 0.62f * StaminaShow), Alpha(Night, 0.62f * StaminaShow)); const FLinearColor C = Stamina < 0.2f ? FMath::Lerp(Coral, Gold, Beat) : Gold;
		if (Stamina > 0.01f) D.Arc(X, Y, R, RingThick, 164, 164 - 148 * Stamina, Alpha(C, StaminaShow), Alpha(C, StaminaShow));
	}
	const float N = FMath::DegreesToRadians(-Heading), NX = X + FMath::Sin(N) * (MapR + 1.f), NY = Y - FMath::Cos(N) * (MapR + 1.f);
	D.Disc(NX, NY, 10.f, Night); D.Text(TEXT("K"), NX, NY, Font(EFace::Bold, 13.f), Coral, 0.5f);

	// where and when
	const float TX = X + MapR + 30.f, TY = H - Margin; const USunsetSky* Sky = USunsetSky::Get(U); D.Image("band", TX - 110.f, TY - 92.f, 380.f, 108.f, FLinearColor(0, 0, 0.01f, 0.26f));
	if (Sky)
	{
		static const FName Icons[] = { "sky_clear", "sky_part", "sky_cloud", "sky_rain", "sky_storm" }; const bool bNight = Sky->GetNight() > 0.5f && Sky->GetWeather() <= ESunsetWeather::PartlyCloudy;
		D.Icon(bNight ? FName("sky_moon") : Icons[int32(Sky->GetWeather())], TX + 9.f, TY - 65.f, 19.f, Gold, 0, true); D.Text(Clock(Sky->GetHour()), TX + 27.f, TY - 65.f, Font(EFace::Bold, Small, 30), Cream, 0, 1.f);
	}
	const FString& Street = U->StreetName.IsEmpty() ? U->DistrictName : U->StreetName;
	D.Text(Street, TX, TY - 38.f, Font(EFace::Medium, Body), Cream, 0, 1.f); if (Street != U->DistrictName) D.Text(U->DistrictName, TX, TY - 13.f, Font(EFace::Text, Tiny + 1), Soft, 0, 1.f);
}

void SSunsetHud::Speedo(FSunsetDraw& D) const
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get()); if (InCar < 0.02f || !C) return; const ASunsetVehicle* V = C->GetVehicle(); FSunsetDraw S(D.Geo, D.Out, D.Layer, D.Opacity * InCar);
	const float X = W - Margin - SpeedR - 6.f, Y = H - Margin - SpeedR * 0.82f + (1.f - InCar) * 24.f;
	S.Image("glow", X - SpeedR * 1.9f, Y - SpeedR * 1.9f, SpeedR * 3.8f, SpeedR * 3.8f, FLinearColor(0, 0, 0.01f, 0.5f));
	const FLinearColor Track = Alpha(Cream, 0.2f); constexpr float Redline = 0.86f; const float Span = SpeedTo - SpeedFrom, Cut = SpeedFrom + Span * Redline;
	S.Arc(X, Y, SpeedR, 5.f, SpeedFrom, Cut - 2.5f, Track, Track); S.Arc(X, Y, SpeedR, 5.f, Cut + 2.5f, SpeedTo, Alpha(Coral, 0.5f), Alpha(Coral, 0.5f));
	const float Now = SpeedFrom + Span * Rpm; const FLinearColor Tip = Rpm > Redline ? Coral : FMath::Lerp(Cream, Gold, FMath::Clamp(Rpm / Redline, 0.f, 1.f)); if (Rpm > 0.01f) S.Arc(X, Y, SpeedR, 5.f, SpeedFrom, Now, Cream, Tip);
	for (int32 I = 0; I <= 8; ++I) { const float A = SpeedFrom + Span * I / 8.f; S.Arc(X, Y, SpeedR - 12.f, 5.f, A - 0.5f, A + 0.5f, Alpha(Cream, I / 8.f <= Rpm ? 0.8f : 0.3f), Alpha(Cream, I / 8.f <= Rpm ? 0.8f : 0.3f), false); }
	S.Text(FString::FromInt(FMath::RoundToInt(Speed)), X, Y - 6.f, Font(EFace::Thin, Display), Cream, 0.5f, 0.8f); S.Text(TEXT("km/sa"), X, Y + 36.f, Font(EFace::Medium, Tiny, 40), Soft, 0.5f, 0.8f);
	const int32 G = V ? V->GetGear() : 1; S.Text(G < 0 ? TEXT("R") : G == 0 ? TEXT("N") : FString::FromInt(G), X, Y + 73.f, Font(EFace::Caps, 34.f), Rpm > Redline ? Coral : Gold, 0.5f, 0.8f);
	if (CarHealth < 0.93f)
	{
		const FLinearColor Hc = CarHealth > 0.5f ? FMath::Lerp(Gold, Cream, (CarHealth - 0.5f) * 2.f) : FMath::Lerp(Red, Gold, CarHealth * 2.f); const float B = CarHealth < 0.25f ? 0.45f + 0.55f * Pulse(Time, 2.f) : 1.f;
		S.Icon("car_side", X - 47.f, Y + 73.f, 25.f, Alpha(Hc, B), 0, true); S.Box(X + 30.f, Y + 71.f, 36.f, 4.f, Alpha(Cream, 0.22f), 2.f); S.Box(X + 30.f, Y + 71.f, 36.f * FMath::Max(0.04f, CarHealth), 4.f, Alpha(Hc, B), 2.f);
	}
	if (const float A = Envelope(CarAge - 0.6f, 4.2f, 0.4f, 0.8f); A > 0.f && CarAge > 0.6f) S.Text(CarName, W - Margin, Y - SpeedR - 34.f, Font(EFace::Medium, Large), Alpha(Cream, A), 1.f, 1.f);
	D.Layer = S.Layer;
}

void SSunsetHud::Corner(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get(); const float Right = W - Margin; float Y = Margin + 15.f;
	if (Stars > 0.01f)
	{
		const USunsetWanted* Wd = USunsetWanted::Get(U); const int32 N = Wd ? Wd->GetStars() : 0; const bool bSeen = Wd && Wd->IsSeen(); const float Search = Wd ? Wd->GetSearch01() : 0.f; constexpr float Step = 37.f, Size = 30.f;
		D.Image("band", Right - Step * 5 - 110, Y - 46, Step * 5 + 220, 92, FLinearColor(0, 0, 0.01f, 0.27f * Stars));
		for (int32 I = 0; I < 5; ++I)
		{
			const float X = Right - Size / 2 - (4 - I) * Step; const bool bOn = I < N; const float Wave = Pulse(Time - I * 0.09f, 1.25f);
			const float A = !bOn ? 0.32f : bSeen ? 1.f : FMath::Frac(Time * 1.1f) < 0.55f ? 0.95f : 0.28f; const float S = Size * (bOn && bSeen ? 1.f + 0.12f * Wave : 1.f) * (bOn && I == N - 1 ? 1.f + StarsPop * 0.9f : 1.f);
			D.Icon(bOn ? "star_full" : "star_line", X, Y, S, Alpha(bOn ? bSeen ? FMath::Lerp(Gold, Cream, Wave * 0.6f) : Cream : Cream, A * Stars), 0, true);
		}
		if (N > 0 && !bSeen) { const float Bw = Step * 5 - 7.f; D.Box(Right - Bw, Y + 24.f, Bw, 3.f, Alpha(Cream, 0.2f * Stars), 1.5f); D.Box(Right - Bw * Search, Y + 24.f, Bw * Search, 3.f, Alpha(Blue, 0.95f * Stars), 1.5f); }
		Y += 62.f * Ease(Stars);
		// an officer is about to cuff him: he can still run
		if (const float Hold = Wd && !Wd->IsBusted() ? Wd->GetArrest01() : 0.f; Hold > 0.02f)
		{
			constexpr float Bw = 300.f; const float X0 = W / 2 - Bw / 2, Y0 = H * 0.70f; D.Image("band", X0 - 110, Y0 - 52, Bw + 220, 104, FLinearColor(0, 0, 0.01f, 0.5f));
			D.Text(TEXT("TUTUKLANIYORSUN"), W / 2, Y0 - 14.f, Font(EFace::Caps, 22.f, 60), Cream, 0.5f); D.Box(X0, Y0 + 12.f, Bw, 5.f, Alpha(Cream, 0.25f), 2.5f); D.Box(X0, Y0 + 12.f, Bw * FMath::Clamp(Hold, 0.f, 1.f), 5.f, Pulse(Time, 2.f) > 0.5f ? Red : Blue, 2.5f);
		}
	}
	if (MoneyShow > 0.01f)
	{
		const float E = Ease(MoneyShow), Bump = FMath::Exp(-U->MoneyAge * 5.f); D.Image("band", Right - 420, Y - 48, 640, 96, FLinearColor(0, 0, 0.01f, 0.36f * E)); const float Tw = D.Text(Money(FMath::RoundToInt64(U->MoneyShown)), Right, Y, Font(EFace::Caps, 38.f + Bump * 3.f, 20), Alpha(Cream, E), 1.f, 1.f);
		if (U->MoneyDelta) D.Text(Money(U->MoneyDelta, true), Right - Tw - 18.f, Y + 1.f, Font(EFace::Bold, Body), Alpha(U->MoneyDelta > 0 ? Mint : Coral, E * FMath::Clamp(4.2f - U->MoneyAge, 0.f, 1.f)), 1.f, 1.f);
	}
	static const TMap<ESunsetNotify, TPair<FName, FLinearColor>> Kinds = { { ESunsetNotify::Info, { "info", Soft } }, { ESunsetNotify::Success, { "check", Mint } }, { ESunsetNotify::Warning, { "warning", Gold } }, { ESunsetNotify::Money, { "money", Mint } }, { ESunsetNotify::Police, { "police", Blue } }, { ESunsetNotify::Mission, { "mission", Coral } } };
	for (const FSunsetHudNote& N : U->Notes)
	{
		const float A = Envelope(N.Age, N.Life, 0.28f, 0.45f); if (A <= 0.01f || N.Y < 0.f) continue; const auto& K = Kinds[N.Kind]; const float X = Right - NoteWidth + (1.f - A) * 46.f, Ny = NotesY + N.Y; const FSlateFontInfo F = Font(EFace::Text, Small);
		FSunsetDraw B(D.Geo, D.Out, D.Layer, D.Opacity * A); B.GlassBox(X, Ny, NoteWidth, N.Height, 10.f, 0.72f, D.Opacity > 0.95f); B.Icon(K.Key, X + 29.f, Ny + N.Height / 2, 21.f, K.Value);
		for (int32 I = 0; I < N.Lines.Num(); ++I) B.Text(N.Lines[I], X + 55.f, Ny + N.Height / 2 + (I - (N.Lines.Num() - 1) * 0.5f) * 24.f, F, Cream);
		if (N.Count > 1) { B.Disc(X + NoteWidth - 6.f, Ny + 5.f, 13.f, K.Value); B.Text(FString::FromInt(N.Count), X + NoteWidth - 6.f, Ny + 5.f, Font(EFace::Bold, Tiny), Night, 0.5f); } D.Layer = B.Layer;
	}
}

void SSunsetHud::Objective(FSunsetDraw& D) const
{
	if (GoalShow <= 0.01f) return; const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); const float E = Ease(GoalShow), New = Ease(GoalFlash / 0.45f), X = Margin - (1.f - E) * 40.f; float Y = Margin + 13.f; const float Wide = GoalWidth;
	const float Tall = GoalLines.Num() * 29.f + (GoalTitle.IsEmpty() ? 0.f : 26.f);
	FSunsetMeter Bar; const TArray<TPair<FText, FText>> Rows = M ? M->GetRows() : TArray<TPair<FText, FText>>(); const float All = Tall + (M && M->GetTimeLeft() >= 0.f ? 46.f : 0.f) + (M && M->GetMeter(Bar) ? 36.f : 0.f) + Rows.Num() * 28.f;
	D.Image("band", X - 330, Y - 70, Wide + 560, All + 116, FLinearColor(0, 0, 0.01f, 0.5f * E));
	D.Box(X, Y - 11.f, 3.f, Tall - 4.f, Alpha(Coral, E), 1.5f); if (GoalFlash < 1.2f) D.Fade(X + 3.f, Y - 11.f, Wide * New, Tall - 4.f, Alpha(Coral, 0.34f * (1.f - Ease(GoalFlash / 1.2f)) * E), Alpha(Coral, 0.f));
	if (!GoalTitle.IsEmpty()) { D.Text(GoalTitle, X + 18.f, Y, Font(EFace::Bold, Tiny + 1, 20), Alpha(Gold, E), 0, 1.f); Y += 27.f; }
	for (const FString& L : GoalLines) { D.Text(L, X + 18.f + (1.f - New) * 14.f, Y, Font(EFace::Medium, Body + 1), Alpha(Cream, E * New), 0, 1.f); Y += 29.f; }
	if (const float T = M ? M->GetTimeLeft() : -1.f; T >= 0.f)
	{
		const bool bLow = T < LowTime; const FLinearColor C = bLow ? FMath::Lerp(Red, Cream, Pulse(Time, 1.f) * 0.5f) : Cream; Y += 12.f; D.Icon("clock", X + 29.f, Y, 22.f, Alpha(C, E), 0, true); D.Text(Timer(T), X + 48.f, Y, Font(EFace::Caps, 32.f, 20), Alpha(C, E), 0, 1.f); Y += 34.f;
	}
	if (!M) return;
	if (const FSunsetMeter& Mt = Bar; !Mt.Label.IsEmpty() && M->GetMeter(Bar))
	{
		const float V = FMath::Clamp(Meter, 0.f, 1.f), Good = Mt.bHighIsGood ? V : 1.f - V; const FLinearColor C = Good > 0.5f ? FMath::Lerp(Gold, Mint, Good * 2.f - 1.f) : FMath::Lerp(Red, Gold, Good * 2.f); Y += 8.f;
		const float Tw = D.Text(Mt.Label.ToString(), X + 18.f, Y, Font(EFace::Medium, Small), Alpha(Cream, 0.88f * E), 0, 1.4f); const float Bx = X + 18.f + FMath::Max(Tw + 16.f, 150.f); D.Box(Bx, Y - 2.f, 150.f, 5.f, Alpha(Cream, 0.2f * E), 2.5f); D.Box(Bx, Y - 2.f, 150.f * FMath::Max(0.03f, V), 5.f, Alpha(C, E * (Good < 0.25f ? 0.55f + 0.45f * Pulse(Time, 2.f) : 1.f)), 2.5f); Y += 28.f;
	}
	for (const TPair<FText, FText>& R : Rows) { Y += 6.f; const float Tw = D.Text(R.Key.ToString(), X + 18.f, Y, Font(EFace::Medium, Small), Alpha(Cream, 0.88f * E), 0, 1.4f); D.Text(R.Value.ToString(), X + 18.f + FMath::Max(Tw + 16.f, 150.f), Y, Font(EFace::Bold, Small + 1), Alpha(Cream, E), 0, 1.f); Y += 22.f; }
}

void SSunsetHud::Hint(FSunsetDraw& D) const
{
	if (HintShow <= 0.01f || HintText.IsEmpty()) return; const float E = Ease(HintShow), Y = H * 0.765f + (1.f - E) * 14.f; const FSlateFontInfo F = Font(EFace::Medium, 23.f);
	const float Tw = Measure(HintText, F).X, Wide = 36.f + 14.f + Tw + 34.f, X = W * 0.5f - Wide / 2; FSunsetDraw S(D.Geo, D.Out, D.Layer, D.Opacity * E);
	S.Box(X, Y - 27.f, Wide, 54.f, Alpha(Night, 0.62f), 27.f, Hair, 1.f); S.Key(bHintCar ? TEXT("F") : TEXT("E"), X + 13.f, Y - 1.f, 34.f); S.Text(HintText, X + 61.f, Y, F, Cream, 0, 0.6f); D.Layer = S.Layer;
}

void SSunsetHud::Choices(FSunsetDraw& D) const
{
	const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); if (!M) return;
	if (const TArray<FText> L = M->GetChoices(); L.Num() && ChoiceShow > 0.01f)
	{
		const FSlateFontInfo F = Font(EFace::Medium, Body + 1); float Wide = 260.f; for (const FText& T : L) Wide = FMath::Max(Wide, Measure(T.ToString(), F).X); Wide += 96.f; const float X = W / 2 - Wide / 2, Y0 = H * 0.62f - L.Num() * 29.f; FSunsetDraw S(D.Geo, D.Out, D.Layer, D.Opacity * Ease(ChoiceShow));
		S.Box(X, Y0 - 14.f, Wide, L.Num() * 58.f + 20.f, Alpha(Night, 0.62f), PanelRadius, Hair); for (int32 I = 0; I < L.Num(); ++I) { const float Y = Y0 + 25.f + I * 58.f; S.Key(FString::FromInt(I + 1), X + 22.f, Y, 34.f); S.Text(L[I].ToString(), X + 74.f, Y, F, Cream, 0, 0.6f); if (I + 1 < L.Num()) S.Box(X + 22.f, Y + 29.f, Wide - 44.f, 1.f, Hair); } D.Layer = S.Layer;
	}
	if (const int32 C = M->GetCountdown(); C >= 0) { const float Beat = 1.f - FMath::Frac(Time), Px = 150.f + 40.f * FMath::Square(Beat); D.Image("glow", W / 2 - 260, H * 0.36f - 260, 520, 520, Alpha(C ? Coral : Mint, 0.3f)); D.Text(C ? FString::FromInt(C) : TEXT("BAŞLA"), W / 2, H * 0.36f, Font(C ? EFace::Thin : EFace::Bold, C ? Px : 110.f, C ? 0 : 120), Cream, 0.5f, 1.f); }
}

void SSunsetHud::Subtitle(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get(); const FSunsetHudSpeech& S = U->Speech; if (S.Line.IsEmpty() || S.Age >= S.Life || !USunsetSettings::Get()->bSubtitles) return;
	const float A = FMath::Min(Ease(S.Age / 0.15f), Ease((S.Life - S.Age) / 0.2f)), Px = 22.f + 5.f * GetDefault<USunsetUISettings>()->SubtitleSize; const FSlateFontInfo F = Font(EFace::Medium, Px); const TArray<FString> Rows = Wrap(S.Line, F, FMath::Min(SubtitleWidth, W * 0.49f));
	const float Row = Px * 1.36f; float Wide = 0; for (const FString& R : Rows) Wide = FMath::Max(Wide, Measure(R, F).X); float Y = H - 74.f - Row * (Rows.Num() - 0.5f);
	const float Top = Y - Row * 0.5f - (S.Who.IsEmpty() ? 0.f : 30.f); D.Image("band", W / 2 - Wide * 0.5f - 260.f, Top - 34.f, Wide + 520.f, H - 74.f - Top + 68.f, FLinearColor(0, 0, 0.01f, 0.5f * A));
	if (!S.Who.IsEmpty()) D.Text(S.Who, W / 2, Y - Row * 0.5f - 14.f, Font(EFace::Bold, Small, 20), Alpha(Gold, A), 0.5f, 1.f);
	for (const FString& R : Rows) { D.Text(R, W / 2, Y, F, Alpha(Cream, A), 0.5f, 1.f); Y += Row; }
}

void SSunsetHud::BigTitle(FSunsetDraw& D) const
{
	const ASunsetHUD* U = HUD.Get();
	if (U->Titles.Num())
	{
		const FSunsetHudTitle& T = U->Titles[0]; const float A = Envelope(T.Age, T.Life, 0.5f, 0.7f), Y = H * 0.33f, Grow = Ease(T.Age / 0.9f); if (A <= 0.01f) return; FSunsetDraw S(D.Geo, D.Out, D.Layer, D.Opacity * A);
		const FSlateFontInfo F = Font(EFace::Thin, Display, 160 + int32(60 * Grow)); const float Tw = FMath::Min(W - 200.f, Measure(T.Main, F).X), Line_ = (Tw + 120.f) * Grow, Tall = 210.f + T.Rows.Num() * 34.f;
		S.Image("band", W * 0.02f, Y - 190.f, W * 0.96f, Tall + 200.f, Alpha(Night, 0.78f)); S.Image("band", W / 2 - Tw * 0.7f, Y - 130.f, Tw * 1.4f, 280.f, Alpha(T.Color, 0.13f));
		S.Text(T.Main, W / 2 + 6.f, Y, F, Cream, 0.5f, 0.8f); S.Fade(W / 2 - Line_ / 2, Y + 56.f, Line_ / 2, 2.f, Alpha(T.Color, 0.f), T.Color); S.Fade(W / 2, Y + 56.f, Line_ / 2, 2.f, T.Color, Alpha(T.Color, 0.f));
		if (!T.Sub.IsEmpty()) S.Text(T.Sub, W / 2, Y + 86.f, Font(EFace::Medium, Large), Alpha(Soft, Ease((T.Age - 0.25f) / 0.5f)), 0.5f, 0.8f);
		if (!T.Extra.IsEmpty()) S.Text(T.Extra, W / 2, Y - 78.f, Font(EFace::Bold, Body, 120), Alpha(T.Color, Ease((T.Age - 0.35f) / 0.5f)), 0.5f, 0.8f);
		for (int32 I = 0; I < T.Rows.Num(); ++I) { const float Ry = Y + 128.f + I * 34.f, Ra = Ease((T.Age - 0.5f - I * 0.12f) / 0.4f); S.Text(T.Rows[I].Key, W / 2 - 14.f, Ry, Font(EFace::Text, Body), Alpha(Soft, Ra), 1.f, 0.8f); S.Text(T.Rows[I].Value, W / 2 + 14.f, Ry, Font(EFace::Bold, Body), Alpha(Cream, Ra), 0.f, 0.6f); }
		D.Layer = S.Layer;
	}
	else if (const float A = Envelope(U->DistrictAge, 4.6f, 0.7f, 1.1f); U->DistrictAge < 4.6f && A > 0.01f && !(USunsetMissions::Get(U) && USunsetMissions::Get(U)->GetCountdown() >= 0))
	{
		const float Y = H * 0.17f, Grow = Ease(U->DistrictAge / 1.2f); const FSlateFontInfo F = Font(EFace::Thin, 46.f, 90 + int32(40 * Grow)); const float Tw = D.Text(U->DistrictTitle, W / 2, Y, F, Alpha(Cream, A * 0.95f), 0.5f, 1.f), L = (Tw * 0.5f + 20.f) * Grow;
		D.Fade(W / 2 - L, Y + 38.f, L, 1.6f, Alpha(Gold, 0.f), Alpha(Gold, A)); D.Fade(W / 2, Y + 38.f, L, 1.6f, Alpha(Gold, A), Alpha(Gold, 0.f));
	}
}

void SSunsetHud::Saving(FSunsetDraw& D) const
{
	const float Age = HUD->SavingAge, A = Envelope(Age, 2.6f, 0.3f, 0.5f); if (Age >= 2.6f || A <= 0.01f) return; const float X = W - Margin, Y = H - Margin - 6.f - InCar * (SpeedR * 2.f + 66.f);
	const float Tw = D.Text(TEXT("Kaydediliyor"), X, Y, Font(EFace::Medium, Small), Alpha(Cream, A), 1.f, 1.f), Cx = X - Tw - 24.f; D.Arc(Cx, Y, 10.f, 2.4f, Time * 300.f, Time * 300.f + 250.f, Alpha(Coral, 0.f), Alpha(Coral, A)); D.Disc(Cx, Y, 3.6f, Alpha(Gold, A));
}
}
