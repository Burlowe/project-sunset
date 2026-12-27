#include "Audio/SunsetAudio.h"
#include "Audio/SunsetAudioPeers.h"
#include "Audio/SunsetMix.h"
#include "Components/AudioComponent.h"
#include "Core/SunsetCity.h"
#include "Engine/World.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

namespace SunsetAudioPlaces
{
	enum EBed { SeaA, SeaB, SeaFar, Wind, Palm, CityDay, CityNight, Crickets, Frogs, Cicadas, RainStreet, RainLeaves, RainRoof, WindRush, Marina, CrowdA, CrowdB, ClubWall, Neon, Ac, Sprinkler, NumBeds };
	static const TCHAR* const BedSound[NumBeds] = { TEXT("sea_near_loop"), TEXT("sea_near_loop"), TEXT("sea_far_loop"), TEXT("wind_loop"), TEXT("palm_loop"), TEXT("city_day_loop"), TEXT("city_night_loop"), TEXT("crickets_loop"), TEXT("frogs_loop"), TEXT("cicadas_loop"), TEXT("rain_street_loop"), TEXT("rain_leaves_loop"), TEXT("rain_roof_loop"), TEXT("wind_rush_loop"), TEXT("marina_loop"), TEXT("crowd_loop"), TEXT("crowd_loop"), TEXT("club_wall_loop"), TEXT("neon_loop"), TEXT("ac_loop"), TEXT("sprinkler_loop") };

	/** How a district sounds. Town: far traffic. Green: plants, so leaves, insects and birds. Open: wind. */
	struct FPlace { float Town, Green, Open, People; };
	static const FPlace& PlaceOf(FName District)
	{
		static const TMap<FName, FPlace> Map = { { TEXT("beach"), { 0.25f, 0.25f, 1.00f, 0.5f } }, { TEXT("deco"), { 0.60f, 0.45f, 0.70f, 1.0f } }, { TEXT("neon"), { 0.85f, 0.25f, 0.60f, 1.0f } }, { TEXT("northshore"), { 0.45f, 0.65f, 0.65f, 0.3f } }, { TEXT("coralline"), { 0.55f, 0.55f, 0.40f, 0.6f } }, { TEXT("downtown"), { 1.00f, 0.15f, 0.45f, 0.7f } },
			{ TEXT("solana"), { 0.60f, 1.00f, 0.45f, 0.4f } }, { TEXT("industrial"), { 0.85f, 0.10f, 0.45f, 0.2f } }, { TEXT("civic"), { 0.80f, 0.35f, 0.40f, 0.5f } }, { TEXT("palmetto"), { 0.32f, 0.90f, 0.40f, 0.2f } }, { TEXT("marina"), { 0.28f, 0.35f, 0.85f, 0.4f } } };
		static const FPlace None = { 0.4f, 0.4f, 0.6f, 0.2f }; const FPlace* P = Map.Find(District); return P ? *P : None;
	}
	/** Places with people talking; from and to in hours. */
	struct FTalk { const TCHAR* Poi; float From, To, Level; };
	static const FTalk Talks[] = { { TEXT("cafe"), 8, 24, 1.f }, { TEXT("diner"), 7, 23, 0.8f }, { TEXT("club"), 20, 29, 1.f }, { TEXT("theater"), 18, 24, 0.8f }, { TEXT("calle_luna"), 10, 26, 1.f }, { TEXT("pier_start"), 9, 23, 0.7f }, { TEXT("hotel_flamenca"), 9, 25, 0.6f }, { TEXT("beach_north"), 10, 19, 0.6f }, { TEXT("beach_south"), 10, 19, 0.6f }, { TEXT("market"), 8, 21, 0.4f } };
	static const TCHAR* const NeonAt[] = { TEXT("club"), TEXT("theater"), TEXT("diner"), TEXT("hotel_flamenca"), TEXT("hotel_miramar"), TEXT("fuel") };
	static const TCHAR* const AcAt[] = { TEXT("market"), TEXT("hospital"), TEXT("police"), TEXT("dealer"), TEXT("depot"), TEXT("clothes"), TEXT("bank") };
	/** Buildings with rooms to walk into, seen from the door place: from and to in depth, half the width, metres. */
	struct FRoom { const TCHAR* Poi; float From, To, Half; };
	static const FRoom Rooms[] = { { TEXT("club"), 4.6f, 28.f, 12.5f }, { TEXT("diner"), 3.f, 8.6f, 10.4f }, { TEXT("garage"), 3.4f, 19.4f, 11.2f }, { TEXT("fuel"), 21.5f, 26.3f, 12.f }, { TEXT("dealer"), 4.4f, 18.4f, 17.2f }, { TEXT("market"), 6.8f, 23.6f, 19.2f }, { TEXT("clothes"), 4.9f, 15.7f, 7.3f }, { TEXT("police"), 8.1f, 18.f, 8.2f } };
	static float Between(float Hour, float From, float To) { if (Hour < From && To > 24.f) Hour += 24.f; return FMath::SmoothStep(From - 0.6f, From + 0.6f, Hour) * (1.f - FMath::SmoothStep(To - 0.6f, To + 0.6f, Hour)); }
}

/** Every 0.4 s: is there a roof above, are there walls around? Sets the reverb and shelters from rain and wind. */
void USunsetAudio::LookAround()
{
	const UWorld* World = GetWorld(); FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetEar), false); if (const ASunsetCharacter* C = ASunsetCharacter::Get(this)) { Q.AddIgnoredActor(C); if (C->GetVehicle()) Q.AddIgnoredActor(C->GetVehicle()); }
	FHitResult H; const bool bRoof = World->LineTraceSingleByChannel(H, Ear, Ear + FVector(0, 0, 900), ECC_Visibility, Q); float Walls = 0.f;
	for (int32 I = 0; I < 6; ++I) { const FVector D = FRotator(6, I * 60.f + 15.f, 0).Vector(); if (World->LineTraceSingleByChannel(H, Ear, Ear + D * 3200.f, ECC_Visibility, Q)) Walls += FMath::Lerp(1.f, 0.35f, H.Distance / 3200.f) / 6.f; }
	const float K = bFirstLook ? 1.f : 0.45f; Shelter = FMath::Lerp(Shelter, bRoof ? 1.f : 0.f, K); Street = FMath::Lerp(Street, Walls, K); bFirstLook = false;
	USunsetAudioBank::SetRoom(FMath::RoundToFloat((Shelter > 0.5f ? 1.f + Street : FMath::Min(1.f, Street * 1.4f)) * 10.f) / 10.f);
	const USunsetCity* City = USunsetCity::Get(this); const FSunsetDistrict* D = City ? City->DistrictAt(Ear) : nullptr; District = D ? D->Id : NAME_None;
	RoomHere = NAME_None; if (bRoof && City) for (const SunsetAudioPlaces::FRoom& R : SunsetAudioPlaces::Rooms) if (const FSunsetPoi* P = City->FindPoi(R.Poi)) if (const FVector L = P->Transform.InverseTransformPosition(Ear) / 100.0; L.X > R.From && L.X < R.To && FMath::Abs(L.Y) < R.Half && L.Z < 8)
	{
		const USunsetSky* Sky = USunsetSky::Get(this); RoomHere = P->Type == TEXT("club") && Sky && SunsetAudioPlaces::Between(Sky->GetHour(), 19.f, 29.f) > 0.3f ? FName("club") : FName("shop"); break;		// by day the club is an empty hall
	}
	SetInside(Page);
}

void USunsetAudio::TickPlaces(float Dt)
{
	using namespace SunsetAudioPlaces;
	if (Beds.Num() != NumBeds) { Beds.SetNum(NumBeds); BedTarget.Init(0.f, NumBeds); }
	const double Now = GetWorld()->GetTimeSeconds(); if (Now >= NextLook) { NextLook = Now + 0.4; LookAround(); }
	const USunsetSky* Sky = USunsetSky::Get(this); const USunsetCity* City = USunsetCity::Get(this); const ASunsetCharacter* C = ASunsetCharacter::Get(this); const ASunsetVehicle* Car = C ? C->GetVehicle() : nullptr;
	const float Hour = Sky ? Sky->GetHour() : 12.f, Night = Sky ? Sky->GetNight() : 0.f, Rain = Sky ? Sky->GetRain() : 0.f, Wet = Sky ? Sky->GetWetness() : 0.f; const ESunsetWeather Weather = Sky ? Sky->GetWeather() : ESunsetWeather::Clear;
	const float Blow = 0.25f + 1.3f * SunsetPeers::Wind(Sky); const FPlace& Here = PlaceOf(District);
	const float X = Ear.X / 100.f, Y = Ear.Y / 100.f, Up = FMath::Clamp(Ear.Z / 6000.f, 0.f, 1.f), Open = 1.f - 0.8f * Shelter, Dry = 1.f - FMath::Clamp(Rain * 1.4f, 0.f, 1.f), In = Inside.IsNone() ? 1.f : 0.12f;
	const bool bCity = City && City->bLoaded; const float ToSea = !bCity ? 1e4f : Y < 100.f ? SunsetPeers::ToWater(Ear, SunsetMix::ShoreY) : Y - SunsetMix::ShoreY, ShoreY = FMath::Min(Y - ToSea, SunsetMix::ShoreY + 25.f); FVector Where[NumBeds]; bool bWhere[NumBeds] = {}; auto Put = [&](EBed B, const FVector& P) { Where[B] = P; bWhere[B] = true; };
	float* T = BedTarget.GetData(); for (int32 I = 0; I < NumBeds; ++I) T[I] = 0.f;

	// the sea: two stretches of beach left and right of the listener with their own waves, and the roar of the whole coast
	const float Surf = 0.8f + 0.25f * Blow; Put(SeaA, FVector((X - 26.f) * 100, FMath::Min(Y - 4.f, ShoreY - 3.f) * 100, 40)); Put(SeaB, FVector((X + 26.f) * 100, FMath::Min(Y - 4.f, ShoreY - 3.f) * 100, 40));
	if (bCity) { T[SeaA] = T[SeaB] = ToSea < 225.f ? 0.75f * Surf : 0.f; T[SeaFar] = Surf * FMath::Square(FMath::Clamp(1.f - ToSea / SunsetMix::SeaFade, 0.f, 1.f)) * FMath::Lerp(1.f, 0.75f, Street); }
	T[Wind] = Blow * FMath::Max(Here.Open, Up) * Open * (0.75f + 0.5f * Up); T[Palm] = FMath::Clamp(Here.Green + 0.25f * Here.Open, 0.f, 1.f) * FMath::Min(Blow * 1.1f, 1.2f) * Open * (1.f - Up);
	const float Busy = FMath::Lerp(1.f, 0.55f, Night) * (Hour > 1.f && Hour < 5.5f ? 0.6f : 1.f) * (bCity ? 1.f : 0.4f); T[CityDay] = Here.Town * (1.f - Night) * (0.8f + 0.3f * Up); T[CityNight] = Here.Town * Night * Busy * 1.6f;
	T[Crickets] = Night * FMath::Pow(Here.Green, 0.7f) * Dry * (1.f - Up) * Open; T[Frogs] = Night * Here.Green * FMath::Clamp(Wet * 1.2f - Rain, 0.15f, 1.f) * (1.f - Up); T[Cicadas] = Between(Hour, 10.5f, 18.5f) * FMath::Max(0.f, Here.Green - 0.4f) * 1.4f * Dry * (1.f - Up);
	T[RainStreet] = FMath::Pow(Rain, 0.8f) * (Shelter > 0.5f ? 0.45f : 1.f) * (Car ? 0.55f : 1.f); T[RainLeaves] = Rain * Here.Green * 0.8f * Open; T[RainRoof] = Car ? FMath::Pow(Rain, 0.7f) * (Shelter > 0.5f ? 0.f : 1.f) : 0.f;
	if (Car) T[WindRush] = FMath::Clamp(FMath::Pow(FMath::Abs(Car->GetSpeedKmh()) / SunsetMix::WindFull, 1.8f), 0.f, 1.2f);
	if (bCity && Y > 215.f) { Put(Marina, FVector(FMath::Clamp(X, -230.f, 230.f) * 100, FMath::Max(Y + 3.f, SunsetMix::BayY - 14.f) * 100, 20)); T[Marina] = 1.f; }
	if (bCity)
	{
		float Best[2] = { 6500.f, 6500.f }; const FTalk* Who[2] = {}; FVector At[2];
		for (const FTalk& K : Talks) if (const FSunsetPoi* P = City->FindPoi(K.Poi)) { const float D = FVector::Dist(P->Transform.GetLocation(), Ear); const float L = Between(Hour, K.From, K.To); if (L < 0.05f) continue; if (D < Best[0]) { Best[1] = Best[0]; Who[1] = Who[0]; At[1] = At[0]; Best[0] = D; Who[0] = &K; At[0] = P->Transform.GetLocation(); } else if (D < Best[1]) { Best[1] = D; Who[1] = &K; At[1] = P->Transform.GetLocation(); } }
		if (auto Is = [&](EBed B, int32 I) { return Who[I] && Beds[B].IsOn() && Beds[B].C && FVector::DistSquared2D(Beds[B].C->GetComponentLocation(), At[I]) < 1e4; }; Is(CrowdA, 1) || Is(CrowdB, 0)) { Swap(Who[0], Who[1]); Swap(At[0], At[1]); }	// a voice stays at its place when the order of the two changes
		for (int32 I = 0; I < 2; ++I) if (Who[I]) { Put(EBed(CrowdA + I), At[I] + FVector(0, 0, 160)); T[CrowdA + I] = Who[I]->Level * Between(Hour, Who[I]->From, Who[I]->To) * (0.35f + 0.65f * Dry); }
		if (const FSunsetPoi* P = City->FindPoi(TEXT("club"))) { Put(ClubWall, P->Transform.GetLocation() + P->Transform.GetRotation().GetForwardVector() * 900.f + FVector(0, 0, 200)); T[ClubWall] = Inside == TEXT("club") ? 0.f : Between(Hour, 19.f, 29.f); }
		auto Nearest = [&](TConstArrayView<const TCHAR* const> Names, EBed B, float Height, float Level) { float D = 1800.f; for (const TCHAR* Id : Names) if (const FSunsetPoi* P = City->FindPoi(Id)) { const FVector Q = P->Transform.GetLocation() + FVector(0, 0, Height); if (const float E = FVector::Dist(Q, Ear); E < D) { D = E; Put(B, Q); T[B] = Level; } } };
		Nearest(NeonAt, Neon, 380.f, Night > 0.3f ? 1.f : 0.f); Nearest(AcAt, Ac, 320.f, 1.f);
		// every third lawn beside a driveway is watered in the morning and before sunset
		if (Lawns.IsEmpty()) { int32 K = 0; for (const FSunsetSpot& S : City->Parking) if (S.Kind == TEXT("driveway") && ++K % 3 == 0) Lawns.Add(S.Transform.GetLocation() + S.Transform.GetRotation().GetRightVector() * 650.f + FVector(0, 0, 25)); if (Lawns.IsEmpty()) Lawns.Add(FVector(0, 0, -1e6)); }
		if (const float Watering = FMath::Max(Between(Hour, 6.5f, 9.5f), Between(Hour, 16.5f, 19.6f)) * Dry; Watering > 0.05f) { float D = 5000.f; for (const FVector& L : Lawns) if (const float E = FVector::Dist(L, Ear); E < D) { D = E; Put(Sprinkler, L); T[Sprinkler] = Watering; } }
	}
	for (int32 I = 0; I < NumBeds; ++I)
	{
		// two moving beach stretches keep their component; the others jump only while they are silent
		const bool bFollow = I <= SeaB || I == Marina; const FVector* P = bWhere[I] ? &Where[I] : nullptr; float Want = T[I] * (I == RainRoof || I == WindRush ? 1.f : In);
		if (P && !bFollow && Beds[I].IsOn() && FVector::DistSquared(Beds[I].C->GetComponentLocation(), *P) > FMath::Square(300.f)) { Want = 0.f; P = nullptr; if (Beds[I].Volume < 0.02f) Beds[I].Stop(0.f); }
		Beds[I].Drive(this, Bank, BedSound[I], Want, I == WindRush && Car ? 0.8f + 0.45f * FMath::Min(FMath::Abs(Car->GetSpeedKmh()) / 170.f, 1.2f) : 1.f, P, Dt, I == WindRush || I == RainRoof ? 2.5f : Fade < 1.f ? 10.f : SunsetMix::BedSpeed);
	}
	if (GetWorld()->IsPaused()) return;

	// single calls around the listener
	auto Around = [this](float Near, float Far, float Height) { const float A = FMath::FRand() * TWO_PI, D = FMath::FRandRange(Near, Far); return Ear + FVector(FMath::Cos(A) * D, FMath::Sin(A) * D, Height); };
	if (Now >= NextGull) { const bool bFirst = NextGull == 0; NextGull = Now + FMath::FRandRange(5.0, 17.0); if (!bFirst && Night < 0.4f && Dry > 0.3f && bCity && (ToSea < 170.f || Y > 235.f)) { FVector P = Around(1500, 6500, FMath::FRandRange(900.f, 2200.f)); if (ToSea < 170.f) P.Y = FMath::Min(P.Y, Ear.Y + 1500.f); Play(TEXT("gull"), P); } }
	if (Now >= NextBird) { const bool bFirst = NextBird == 0; NextBird = Now + FMath::FRandRange(2.5, 9.0) / FMath::Max(0.25f, Here.Green) * (Hour < 9.f ? 0.6 : 1.0); if (!bFirst && Night < 0.35f && Dry > 0.4f && Up < 0.5f && FMath::FRand() < Here.Green + 0.1f) Play(TEXT("bird"), Around(900, 3800, FMath::FRandRange(250.f, 900.f))); }
	if (Now >= NextFar) { const bool bFirst = NextFar == 0; NextFar = Now + FMath::FRandRange(14.0, 45.0); if (bFirst) {} else if (Wet > 0.4f && Rain < 0.1f) Play(TEXT("drip"), Around(200, 700, 0)); else if (Dry > 0.7f && Night < 0.5f && FMath::FRand() < 0.20f) Play(TEXT("plane_far"), Ear, 1.f - 0.4f * Street); else if (bCity && (ToSea < 320.f || Y > 200.f) && FMath::FRand() < 0.16f) Play(TEXT("ship_horn"), Ear, 1.f - 0.4f * Street); }
	if (Weather == ESunsetWeather::Storm && !bSkyThunders && Now >= NextThunder) { const bool bFirst = NextThunder == 0 || Now - NextThunder > 60; NextThunder = Now + FMath::FRandRange(11.0, 34.0); if (!bFirst) Play(FMath::FRand() < 0.28f ? TEXT("thunder_near") : TEXT("thunder_far"), Ear, FMath::FRandRange(0.7f, 1.f)); }
}
