#include "World/SunsetSky.h"
#include "Sunset.h"
#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "QA/SunsetTest.h"
#include "World/SunsetCurve.h"
#include "World/SunsetOcean.h"
#include "World/SunsetSkyRig.h"

CSV_DEFINE_CATEGORY(SunsetWorld, true);

static TAutoConsoleVariable<float> CVarSkyHour(TEXT("sunset.Hour"), -1.f, TEXT("Sets the hour of the day (0..24). -1 leaves it alone."));
static TAutoConsoleVariable<FString> CVarSkyWeather(TEXT("sunset.Weather"), TEXT(""), TEXT("clear, partly, overcast, rain or storm; changes the weather at once and switches automatic weather off. auto: back on."));
static TAutoConsoleVariable<float> CVarSkyTimeScale(TEXT("sunset.TimeScale"), 1.f, TEXT("Speed of the day. 0 stops the sun, 1 normal, 60 one hour in 1.5 s."));

/** The weather table: everything that makes the five kinds of weather different. */
static FSunsetAir SunsetAirOf(ESunsetWeather W)
{
	FSunsetAir A;
	switch (W)
	{
	case ESunsetWeather::Clear:        A = { .22f, .85f, .32f, .30f, .52f,  1.f, 1.0f, 1.0f, 0.f,   0.f,  .28f, .90f, 0.f,  0.f }; break;
	case ESunsetWeather::PartlyCloudy: A = { .37f, 1.0f, .46f, .42f, .60f,  1.f, 1.2f, 1.1f, 0.f,   0.f,  .38f, 1.05f, 0.f, 0.f }; break;
	case ESunsetWeather::Overcast:     A = { .95f, 1.0f, .36f, .90f, .50f,  .90f, 3.0f, 1.4f, .30f, 0.f,  .50f, 1.30f, 0.f, 0.f }; break;
	case ESunsetWeather::Rain:         A = { 1.02f, 1.3f, .50f, .95f, .40f,  .85f, 4.0f, 1.8f, .42f, .62f, .60f, 1.50f, 0.f, -.10f }; break;
	case ESunsetWeather::Storm:        A = { 1.08f, 1.8f, .90f, 1.0f, .30f, .80f, 5.0f, 2.0f, .55f, 1.f,  .95f, 2.10f, 7.f, .35f }; break;
	}
	return A;
}

static FSunsetAir MixAir(const FSunsetAir& A, const FSunsetAir& B, float T)
{
	static_assert(sizeof(FSunsetAir) == 14 * sizeof(float)); FSunsetAir R; const float *X = &A.Cover, *Y = &B.Cover; float* Z = &R.Cover;
	for (int32 I = 0; I < 14; ++I) Z[I] = FMath::Lerp(X[I], Y[I], T);
	return R;
}

USunsetSky* USunsetSky::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetSky>() : nullptr;
}

float USunsetSky::GetNight() const
{
	// 19.2 -> 20.6 dusk, 5.4 -> 6.8 dawn
	const float Dusk = FMath::SmoothStep(19.2f, 20.6f, Hour), Dawn = 1.f - FMath::SmoothStep(5.4f, 6.8f, Hour);
	return Hour > 12.f ? Dusk : Dawn;
}

/** Degrees along the arc for each hour. The sun crawls near the horizon between 17.5 and 20: the golden hour is the picture of this game. */
float USunsetSky::SunArc(float H)
{
	static const FVector2f K[] = { {-3.f, -164.f}, {0.f, -110.f}, {2.5f, -70.f}, {5.f, -19.f}, {6.f, -6.f}, {6.5f, 0.f}, {7.5f, 11.f}, {9.f, 32.f}, {13.f, 90.f}, {16.f, 141.f}, {17.f, 156.5f}, {17.5f, 162.8f}, {18.f, 168.f}, {18.5f, 172.4f}, {19.f, 176.4f}, {19.5f, 180.f}, {20.f, 184.f}, {20.5f, 189.f}, {21.f, 196.f}, {24.f, 250.f}, {26.5f, 290.f} };
	return SunsetCurve::Eval(K, H);
}
FVector USunsetSky::SunDirAt(float H)
{
	const float A = FMath::DegreesToRadians(SunArc(H)), Tilt = FMath::DegreesToRadians(30.f);
	return FVector(-FMath::Sin(A) * FMath::Sin(Tilt), FMath::Cos(A), FMath::Sin(A) * FMath::Cos(Tilt)).GetSafeNormal();
}
FVector USunsetSky::MoonDirAt(float H)
{
	static const FVector2f K[] = { {-4.7f, 0.f}, {-3.5f, 30.f}, {-1.f, 72.f}, {1.f, 103.f}, {4.5f, 152.f}, {6.4f, 182.f}, {13.f, 270.f}, {19.3f, 360.f}, {20.5f, 390.f}, {23.f, 432.f}, {25.f, 463.f} };
	const float A = FMath::DegreesToRadians(SunsetCurve::Eval(K, H)), Tilt = FMath::DegreesToRadians(38.f);
	return FVector(-FMath::Sin(A) * FMath::Sin(Tilt), FMath::Cos(A), FMath::Sin(A) * FMath::Cos(Tilt)).GetSafeNormal();
}

void USunsetSky::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld()) return;
	Random.Initialize(USunsetTestRunner::IsTestRun() ? 7 : int32(FPlatformTime::Cycles())); bAutoWeather = !USunsetTestRunner::IsTestRun();
	Air = AirTo = AirFrom = SunsetAirOf(Weather); Wind = Air.Wind; CloudOffset = FVector(Random.FRandRange(0.f, 20000.f), Random.FRandRange(0.f, 20000.f), 0);
	SunDir = SunDirAt(Hour); MoonDir = MoonDirAt(Hour);
	if (UMaterialParameterCollection* C = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Sunset/World/MPC_World.MPC_World"))) Mpc = InWorld.GetParameterCollectionInstance(C);
	else UE_LOG(LogSunset, Warning, TEXT("MPC_World is missing: run Tools/worldfx/assets_ue.py"));
	ApplyConsole();
	FActorSpawnParameters S; S.ObjectFlags |= RF_Transient;
	Rig = InWorld.SpawnActor<ASunsetSkyRig>(S); Ocean = InWorld.SpawnActor<ASunsetOcean>(S);
}

void USunsetSky::SetWeather(ESunsetWeather W, float BlendSeconds)
{
	Weather = W; AirFrom = Air; AirTo = SunsetAirOf(W); BlendTime = BlendLeft = FMath::Max(.01f, BlendSeconds); WeatherHours = Random.FRandRange(2.5f, 5.f);
	if (BlendSeconds < .1f) { Air = AirTo; BlendLeft = 0; Rain = Air.Rain; Wind = Air.Wind; }
}

void USunsetSky::ChooseWeather()
{
	// Mostly fine. Rain only follows an overcast sky and is short; the hours before sunset stay fair almost always
	const bool bGolden = Hour > 15.5f && Hour < 20.f; const float R = Random.FRand(); ESunsetWeather W;
	switch (Weather)
	{
	case ESunsetWeather::Overcast: W = R < .42f && !bGolden ? ESunsetWeather::Rain : ESunsetWeather::PartlyCloudy; break;
	case ESunsetWeather::Rain:     W = R < .22f ? ESunsetWeather::Storm : R < .5f ? ESunsetWeather::Overcast : ESunsetWeather::PartlyCloudy; break;
	case ESunsetWeather::Storm:    W = ESunsetWeather::Rain; break;
	default:                       W = R < .46f ? ESunsetWeather::Clear : R < (bGolden ? .96f : .84f) ? ESunsetWeather::PartlyCloudy : ESunsetWeather::Overcast;
	}
	SetWeather(W, 55.f); WeatherHours = W >= ESunsetWeather::Rain ? Random.FRandRange(.9f, 2.f) : W == ESunsetWeather::Overcast ? Random.FRandRange(1.2f, 2.5f) : Random.FRandRange(2.5f, 5.f);
}

void USunsetSky::ApplyConsole()
{
	const float H = CVarSkyHour.GetValueOnGameThread(); if (H != LastConsoleHour) { LastConsoleHour = H; if (H >= 0.f) SetHour(H); }
	const FString W = CVarSkyWeather.GetValueOnGameThread(); if (W == LastConsoleWeather) return; LastConsoleWeather = W;
	static const TCHAR* Names[] = { TEXT("clear"), TEXT("partly"), TEXT("overcast"), TEXT("rain"), TEXT("storm") };
	if (W.Equals(TEXT("auto"), ESearchCase::IgnoreCase)) bAutoWeather = true;
	for (int32 I = 0; I < 5; ++I) if (W.StartsWith(Names[I], ESearchCase::IgnoreCase) || W == FString::FromInt(I)) { bAutoWeather = false; SetWeather(ESunsetWeather(I), 0.f); if (I < 3) Wetness = 0; else Wetness = 1; }
}

void USunsetSky::Lightning(bool bNear)
{
	const float Km = bNear ? Random.FRandRange(.5f, 1.2f) : Random.FRandRange(1.5f, 5.f), A = FMath::DegreesToRadians(Random.FRandRange(-160.f, -20.f));	// over the sea
	FVector Eye = FVector::ZeroVector; if (const APlayerCameraManager* C = UGameplayStatics::GetPlayerCameraManager(this, 0)) Eye = C->GetCameraLocation();
	const FVector Where(Eye.X + FMath::Cos(A) * Km * 1e5, FMath::Min(Eye.Y + FMath::Sin(A) * Km * 1e5, -45000.0), -60);
	FlashAge = 0; const float Delay = Km * 2.9f; Thunders.Add({ Where, Delay, FMath::Clamp(1.15f - Km * .17f, .25f, 1.f) }); OnLightning.Broadcast(Where, Delay);
	if (Rig) Rig->ShowBolt(Where, Random.RandHelper(3), Random.FRand() * 360.f);
}

void USunsetSky::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Sky");
	Super::Tick(DeltaTime); CSV_SCOPED_TIMING_STAT(SunsetWorld, Sky); ApplyConsole();
	const float Hours = bPaused ? 0.f : DeltaTime * 24.f / (DayMinutes * 60.f) * FMath::Max(0.f, CVarSkyTimeScale.GetValueOnGameThread());
	if (Hours > 0) SetHour(Hour + Hours);
	if (bAutoWeather && (WeatherHours -= Hours) <= 0) ChooseWeather();
	if (BlendLeft > 0) { BlendLeft = FMath::Max(0.f, BlendLeft - DeltaTime); const float T = 1.f - BlendLeft / BlendTime; Air = MixAir(AirFrom, AirTo, T * T * (3 - 2 * T)); }
	// It rains only once the clouds are there, and stops before they leave
	Rain = Air.Rain * FMath::SmoothStep(.90f, 1.0f, Air.Cover);
	Wetness = FMath::FInterpConstantTo(Wetness, Rain > .05f ? 1.f : 0.f, DeltaTime, Rain > .05f ? .02f + .05f * Rain : .006f);
	const float T = GetWorld()->GetTimeSeconds(); Gust = .5f + .32f * FMath::Sin(T * .43f + 1.9f * FMath::Sin(T * .11f)) + .18f * FMath::Sin(T * 1.31f);
	Wind = FMath::Clamp(Air.Wind * (.72f + .5f * Gust), 0.f, 1.f);
	RainFall = FVector(WindDir.X * Wind * 5.5, WindDir.Y * Wind * 5.5, -8.6); RainDrift += RainFall * DeltaTime; WindTravel = FMath::Fmod(WindTravel + Wind * 2.2f * DeltaTime, 100000.f);
	RainDrift = FVector(FMath::Fmod(RainDrift.X, 24.0), FMath::Fmod(RainDrift.Y, 24.0), FMath::Fmod(RainDrift.Z, 15.0));		// the box of drops around the camera, see M_Rain
	CloudOffset -= WindDir * (DeltaTime * (7.f + 22.f * Air.Wind) + Hours * 1500.f); CloudOffset.Z += DeltaTime * .004f + Hours * .15f;		// metres; clouds drift with the wind
	for (int32 I = 0; I < 2; ++I) { double& C = CloudOffset[I]; if (C < 0) C += 26000.0 * 60; }
	CloudOffset.Z = FMath::Fmod(CloudOffset.Z, 1.0);
	if (Air.Bolts > .1f && (NextBolt -= DeltaTime * Air.Bolts / 60.f) <= 0) { NextBolt = Random.FRandRange(.3f, 1.8f); Lightning(Random.FRand() < .2f); }
	FlashAge += DeltaTime; const auto Pulse = [this](float At, float W) { return FMath::Exp(-FMath::Square((FlashAge - At) / W)); };
	Flash = FlashAge < 1.2f ? Pulse(.03f, .03f) + .55f * Pulse(.16f, .025f) + .8f * Pulse(.27f, .04f) + .25f * FMath::Exp(-FlashAge * 5.f) : 0.f;
	for (int32 I = Thunders.Num() - 1; I >= 0; --I) if ((Thunders[I].Left -= DeltaTime) <= 0) { if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("thunder"), Thunders[I].Where, Thunders[I].Volume); Thunders.RemoveAtSwap(I); }
	SunDir = SunDirAt(Hour); MoonDir = MoonDirAt(Hour);
	WriteParameters();
	if (Rig) Rig->Follow(*this, DeltaTime);
}

void USunsetSky::WriteParameters()
{
	if (!Mpc) return; const auto S = [this](const TCHAR* N, float V) { Mpc->SetScalarParameterValue(N, V); }; const auto V = [this](const TCHAR* N, const FVector& A, float W = 0) { Mpc->SetVectorParameterValue(N, FLinearColor(A.X, A.Y, A.Z, W)); };
	S(TEXT("Hour"), Hour); S(TEXT("Night"), GetNight()); S(TEXT("Wetness"), Wetness); S(TEXT("Rain"), Rain); S(TEXT("WindStrength"), Wind); S(TEXT("LampsOn"), LampsOn() ? 1.f : 0.f);
	S(TEXT("SeaState"), Air.Sea); S(TEXT("CloudCover"), Air.Cover); S(TEXT("CloudDensity"), Air.Density); S(TEXT("CloudType"), Air.Type); S(TEXT("CloudAlto"), Air.Alto); S(TEXT("CloudCirrus"), Air.Cirrus);
	S(TEXT("Lightning"), Flash); S(TEXT("Haze"), Air.Haze); S(TEXT("Birds"), (1.f - GetNight()) * FMath::Clamp(1.f - Rain * 2.f, 0.f, 1.f)); S(TEXT("StarTurn"), Hour / 24.f * 2.f * PI);
	V(TEXT("WindDir"), WindDir); V(TEXT("SunDir"), SunDir); V(TEXT("MoonDir"), MoonDir); V(TEXT("CloudOffset"), CloudOffset);
	S(TEXT("WindTravel"), WindTravel); V(TEXT("RainFall"), RainFall); V(TEXT("RainDrift"), RainDrift);
}

float USunsetSky::GetWaterHeight(const FVector& P) const { return SunsetWater::Height(P, GetWorld()->GetTimeSeconds(), Air.Sea); }
float USunsetSky::DistanceToShore(const FVector& P) { return SunsetWater::Shore(FVector2f(P.X, P.Y) / 100.f) * 100.f; }
