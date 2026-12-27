#include "QA/WorldTests.h"
#include "Sunset.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "World/SunsetLamps.h"
#include "World/SunsetOcean.h"
#include "World/SunsetSky.h"
#include "World/SunsetSkyRig.h"

USunsetSky* USunsetWorldTest::Sky() const { return USunsetSky::Get(this); }

void USunsetWorldTest::Prepare()
{
	UWorld* W = GetWorld(); FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Eye = W->SpawnActor<ACameraActor>(S); Eye->GetCameraComponent()->bConstrainAspectRatio = false;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->SetViewTarget(Eye); if (PC->GetHUD()) PC->GetHUD()->bShowHUD = false; if (PC->GetPawn()) PC->GetPawn()->SetActorHiddenInGame(true); }
	Sky()->bPaused = true;
	// the grey city lies on one flat plate that also covers the sea: put land, beach and sea floor in its place
	bool bGrey = false; for (TActorIterator<AStaticMeshActor> It(W); It; ++It) if (const UStaticMesh* M = It->GetStaticMeshComponent()->GetStaticMesh(); M && M->GetName() == TEXT("GB_Ground")) { It->SetActorHiddenInGame(true); It->SetActorEnableCollision(false); bGrey = true; }
	if (bGrey && Sky()->GetOcean())
	{
		Sky()->GetOcean()->AddShore(); UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")); UMaterialInterface* Mat = nullptr;
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It) if (It->GetStaticMeshComponent()->GetStaticMesh() && It->GetStaticMeshComponent()->GetStaticMesh()->GetName() == TEXT("GB_Ground")) Mat = It->GetStaticMeshComponent()->GetMaterial(0);
		AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(FVector(0, 2850, -52), FRotator::ZeroRotator, S); A->SetMobility(EComponentMobility::Movable); A->GetStaticMeshComponent()->SetStaticMesh(Cube); A->GetStaticMeshComponent()->SetMaterial(0, Mat); A->SetActorScale3D(FVector(660, 490, 1)); A->SetActorLocation(FVector(0, 2850, -50.5));
		// wet asphalt and palms, so the pictures show what the art teams can do with MF_Wetness and MF_Wind
		if (UMaterialInterface* Wet = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/Test/M_TestGround.M_TestGround"), nullptr, LOAD_NoWarn)) A->GetStaticMeshComponent()->SetMaterial(0, Wet);
		if (UStaticMesh* Palm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Sunset/World/Meshes/SM_TestPalm.SM_TestPalm"), nullptr, LOAD_NoWarn)) for (int32 I = 0; I < 22; ++I)
		{
			AStaticMeshActor* P = W->SpawnActor<AStaticMeshActor>(FVector(-24000 + I * 2200 + 300 * (I % 3), -20900 - 250 * (I % 2), 0), FRotator(0, I * 77, 0), S); P->SetMobility(EComponentMobility::Movable); P->GetStaticMeshComponent()->SetStaticMesh(Palm); P->SetActorScale3D(FVector(.85 + .07 * (I % 5)));
			P->GetStaticMeshComponent()->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/Test/M_TestPalm.M_TestPalm"))); P->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision); P->GetStaticMeshComponent()->BoundsScale = 1.3f;
		}
	}
}

void USunsetWorldTest::Look(const FVector& E, const FVector& A, float Fov) { Eye->SetActorLocationAndRotation(E * 100, (A - E).Rotation()); Eye->GetCameraComponent()->SetFieldOfView(Fov); if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame(); }

// ------------------------------------------------------------------------------------------------ numbers
void USunsetTest_World::Begin()
{
	Prepare(); USunsetSky* S = Sky(); const auto Elev = [](float H) { return FMath::RadiansToDegrees(FMath::Asin(USunsetSky::SunDirAt(H).Z)); };
	Check(FMath::Abs(Elev(6.5f)) < .5 && USunsetSky::SunDirAt(6.5f).Y > .99, TEXT("the sun rises at 6.5 in the east")); Check(FMath::Abs(Elev(19.5f)) < .5 && USunsetSky::SunDirAt(19.5f).Y < -.99, TEXT("the sun sets at 19.5 in the west"));
	Check(Elev(13.f) > 50 && USunsetSky::SunDirAt(13.f).X < 0, FString::Printf(TEXT("the noon sun is high in the south (%.0f degrees)"), Elev(13.f))); Check(Elev(17.5f) > 9 && Elev(17.5f) < 17, FString::Printf(TEXT("low golden sun at 17.5 (%.1f degrees)"), Elev(17.5f)));
	float Jump = 0; for (float H = 0; H < 24; H += .01f) Jump = FMath::Max(Jump, FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1.0, FVector::DotProduct(USunsetSky::SunDirAt(H), USunsetSky::SunDirAt(FMath::Fmod(H + .01f, 24.f))))))); Check(Jump < .6f, FString::Printf(TEXT("the sun path has no jumps (largest step %.2f degrees in 0.01 h)"), Jump));
	Jump = 0; for (float H = 0; H < 24; H += .01f) Jump = FMath::Max(Jump, FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1.0, FVector::DotProduct(USunsetSky::MoonDirAt(H), USunsetSky::MoonDirAt(FMath::Fmod(H + .01f, 24.f))))))); Check(Jump < .6f, FString::Printf(TEXT("the moon path has no jumps (%.2f)"), Jump));
	S->SetHour(12); Check(S->GetNight() == 0 && !S->LampsOn(), TEXT("noon: no night, lamps off")); S->SetHour(23); Check(S->GetNight() == 1 && S->LampsOn(), TEXT("23 h: night, lamps on")); S->SetHour(3); Check(S->GetNight() == 1, TEXT("3 h: night"));
	Check(S->GetRig() && S->GetRig()->Sun && S->GetRig()->Clouds && S->GetRig()->Fog && S->GetRig()->Dome, TEXT("sky rig is complete")); Check(S->GetOcean() != nullptr, TEXT("the ocean exists")); Check(S->GetParameters() != nullptr, TEXT("MPC_World is loaded"));
	int32 Suns = 0; for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->FindComponentByClass<USkyAtmosphereComponent>()) ++Suns; Check(Suns == 1, FString::Printf(TEXT("one sky atmosphere in the world (%d)"), Suns));
	Check(USunsetSky::DistanceToShore(FVector(0, -25000, 0)) < 0 && USunsetSky::DistanceToShore(FVector(0, -32000, 0)) > 0 && USunsetSky::DistanceToShore(FVector(0, 0, 0)) < 0 && USunsetSky::DistanceToShore(FVector(0, 29500, 0)) > 0, TEXT("distance to the shore has the right sign on beach, sea, town and bay"));
	S->SetWeather(ESunsetWeather::Clear, 0); S->SetWetness(0); S->SetHour(18.9f); Look(FVector(-30, -205, 3), FVector(-30, -300, 0));
}

void USunsetTest_World::Step(float Dt, float T)
{
	USunsetSky* S = Sky(); USunsetLamps* L = USunsetLamps::Get(this); Since += Dt;
	const double C0 = FPlatformTime::Seconds(); const float H = S->GetWaterHeight(FVector(2000, -42000, 0)); Cost += FPlatformTime::Seconds() - C0; ++Frames; MaxWave = FMath::Max(MaxWave, H); MinWave = FMath::Min(MinWave, H);
	switch (Phase)
	{
	case 0: if (Since > 12) { Check(MaxWave - MinWave > 15 && MaxWave - MinWave < 200, FString::Printf(TEXT("waves move the open sea by %.0f cm around level %.0f"), MaxWave - MinWave, (MaxWave + MinWave) / 2)); Note(TEXT("wave height us"), Cost / Frames * 1e6); Check(L->NumLit() == L->NumAlwaysOn(), FString::Printf(TEXT("no lamp is lit at 18.9 h except inside buildings (%d of %d)"), L->NumLit(), L->NumAlwaysOn())); Check(L->NumLamps() >= 200, FString::Printf(TEXT("%d lamps from the city plan"), L->NumLamps())); S->SetHour(20.1f); Phase = 1; Since = 0; } break;
	case 1: if (FirstLit < 0 && L->NumLit() > L->NumAlwaysOn()) { FirstLit = Since; Note(TEXT("lamps lit after the first second"), FString::FromInt(L->NumLit())); }
		if (FirstLit >= 0 && Since > 3 && Since - Dt <= 3) { const int32 N = L->NumLit(); Check(N > 5 && N < L->NumLamps() * .9f, FString::Printf(TEXT("lamps switch one after the other (%d of %d after 3 s)"), N, L->NumLamps())); }
		if (Since > 18) { Check(L->NumLit() == L->NumLamps(), FString::Printf(TEXT("all lamps are lit (%d of %d)"), L->NumLit(), L->NumLamps())); Note(TEXT("real lights near the camera"), FString::FromInt(L->NumLightsNear())); Check(L->NumShadows() <= 10, FString::Printf(TEXT("%d lamps cast shadows"), L->NumShadows())); S->SetWeather(ESunsetWeather::Rain, 6); Phase = 2; Since = 0; } break;
	case 2: if (Since > 3 && Since - Dt <= 3) Note(TEXT("rain in the middle of the blend"), S->GetRain()); if (Since > 24) { Check(S->GetRain() > .5f, FString::Printf(TEXT("rain falls (%.2f)"), S->GetRain())); Check(S->GetWetness() > .5f, FString::Printf(TEXT("streets are wet after 24 s (%.2f)"), S->GetWetness())); S->SetWeather(ESunsetWeather::Storm, 1); MaxWave = -1e9f; MinWave = 1e9f; Phase = 3; Since = 0; } break;
	case 3: if (Since > 14) { Check(MaxWave - MinWave > 40, FString::Printf(TEXT("storm waves %.0f cm"), MaxWave - MinWave)); S->SetWeather(ESunsetWeather::Clear, 1); Phase = 4; Since = 0; } break;
	case 4: if (Since > 12) { Check(S->GetRain() == 0 && S->GetWetness() > .3f && S->GetWetness() < 1.f, FString::Printf(TEXT("rain has stopped, streets dry slowly (%.2f)"), S->GetWetness())); IConsoleManager::Get().FindConsoleVariable(TEXT("sunset.Hour"))->Set(9.f); IConsoleManager::Get().FindConsoleVariable(TEXT("sunset.Weather"))->Set(TEXT("overcast")); Phase = 5; Since = 0; } break;
	case 5: if (Since > 10) { Check(FMath::IsNearlyEqual(S->GetHour(), 9.f, .01f) && S->GetWeather() == ESunsetWeather::Overcast, TEXT("console variables set hour and weather")); Check(L->NumLit() == L->NumAlwaysOn(), FString::Printf(TEXT("lamps are off by day except inside buildings (%d of %d)"), L->NumLit(), L->NumAlwaysOn())); Finish(); } break;
	}
}

// ------------------------------------------------------------------------------------------------ pictures
struct FShotPlan { const TCHAR* Name; float Hour; ESunsetWeather Weather; FVector Eye, At; float Fov; float Wait; };
// places in metres: promenade at the pier, the wet sand, Sunset Drive, a downtown street, a roof over the beach, the marina
#define AT_PROMENADE FVector(-128, -213, 2.6), FVector(-134, -330, 5.5)
#define AT_SAND FVector(40, -270, 1.5), FVector(-40, -330, 1.0)
#define SAND_WEST FVector(12, -266, 1.6), FVector(4, -330, 6.5)
#define AT_DRIVE FVector(-120, -196, 3.2), FVector(30, -199, 6)
#define AT_STREET FVector(-8, 20, 2.2), FVector(-9, -120, 7)
#define AT_ROOF FVector(-55, -165, 34), FVector(-150, -330, 0)
#define AT_PATHS FVector(-20, -207, 1.9), FVector(60, -212, 2.6)
static const FShotPlan WorldShots[] =
{
	{ TEXT("06_dawn"),        6.0f,  ESunsetWeather::PartlyCloudy, FVector(60, 262, 3), FVector(20, 400, 8), 75, 7 },
	{ TEXT("09_beach"),       9.0f,  ESunsetWeather::Clear,        AT_SAND, 75, 6 },
	{ TEXT("12_roof"),        12.0f, ESunsetWeather::PartlyCloudy, AT_ROOF, 80, 6 },
	{ TEXT("12_drive"),       12.0f, ESunsetWeather::Clear,        AT_DRIVE, 80, 5 },
	{ TEXT("175_street"),     17.5f, ESunsetWeather::PartlyCloudy, AT_STREET, 70, 6 },
	{ TEXT("175_sand"),       17.5f, ESunsetWeather::PartlyCloudy, AT_SAND, 75, 5 },
	{ TEXT("188_promenade"),  18.8f, ESunsetWeather::PartlyCloudy, AT_PROMENADE, 70, 6 },
	{ TEXT("188_drive"),      18.8f, ESunsetWeather::PartlyCloudy, AT_DRIVE, 80, 5 },
	{ TEXT("192_sand"),       19.2f, ESunsetWeather::PartlyCloudy, SAND_WEST, 78, 5 },
	{ TEXT("195_promenade"),  19.45f, ESunsetWeather::PartlyCloudy, AT_PROMENADE, 70, 6 },
	{ TEXT("195_roof"),       19.4f, ESunsetWeather::PartlyCloudy, AT_ROOF, 80, 5 },
	{ TEXT("198_sand"),       19.8f, ESunsetWeather::PartlyCloudy, SAND_WEST, 78, 6 },
	{ TEXT("202_promenade"),  20.2f, ESunsetWeather::PartlyCloudy, AT_PROMENADE, 70, 20 },
	{ TEXT("202_drive"),      20.2f, ESunsetWeather::PartlyCloudy, AT_DRIVE, 80, 5 },
	{ TEXT("23_drive"),       23.0f, ESunsetWeather::Clear,        AT_DRIVE, 80, 7 },
	{ TEXT("23_promenade"),   23.0f, ESunsetWeather::Clear,        AT_PATHS, 75, 5 },
	{ TEXT("23_sea"),         23.0f, ESunsetWeather::Clear,        AT_ROOF, 80, 5 },
	{ TEXT("rain_day"),       14.0f, ESunsetWeather::Rain,         AT_DRIVE, 80, 8 },
	{ TEXT("rain_night"),     22.0f, ESunsetWeather::Rain,         AT_DRIVE, 80, 20 },
	{ TEXT("rain_close"),     14.0f, ESunsetWeather::Rain,         FVector(-100, -197, 1.1), FVector(-94, -196.5, .1), 65, 6 },
	{ TEXT("storm_sea"),      16.0f, ESunsetWeather::Storm,        FVector(12, -262, 2.6), FVector(-20, -330, 5.5), 78, 8 },
	{ TEXT("225_moon"),       22.5f, ESunsetWeather::PartlyCloudy, FVector(-128, -206, 2.6), FVector(-183, -162, 32), 88, 8 },
	{ TEXT("10_buoys"),       10.0f, ESunsetWeather::PartlyCloudy, FVector(18, -291, 1.6), FVector(24, -304, -.4), 60, 8 },
	{ TEXT("10_surf"),        10.0f, ESunsetWeather::PartlyCloudy, FVector(35, -284, 1.0), FVector(0, -303, -.2), 65, 5 },
	{ TEXT("10_waterline"),   10.0f, ESunsetWeather::Clear,        FVector(60, -262, 4.5), FVector(20, -300, -1), 75, 5 },
	{ TEXT("overcast"),       11.0f, ESunsetWeather::Overcast,     AT_ROOF, 80, 6 },
};

void USunsetTest_WorldLook::Begin()
{
	Prepare(); GAreScreenMessagesEnabled = false; FString Only; UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	for (int32 I = 0; I < 5; ++I) { AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(FVector(0, -40000, 0), FRotator::ZeroRotator); A->SetMobility(EComponentMobility::Movable); A->GetStaticMeshComponent()->SetStaticMesh(Ball); A->SetActorScale3D(FVector(.7)); Buoys.Add(A); }
	 FParse::Value(FCommandLine::Get(), TEXT("Shots="), Only, false); TArray<FString> Words; Only.ParseIntoArray(Words, TEXT(","));
	for (int32 I = 0; I < UE_ARRAY_COUNT(WorldShots); ++I) if (!Words.Num() || Words.ContainsByPredicate([&](const FString& W) { return FString(WorldShots[I].Name).Contains(W); })) Wanted.Add(I);
	FString Files; if (FParse::Value(FCommandLine::Get(), TEXT("Looks="), Files, false)) Files.ParseIntoArray(Looks, TEXT(","));
	Next();
}
void USunsetTest_WorldLook::Next()
{
	const auto Skip = [this] { return LookAt >= 0 && Wanted.Num() == UE_ARRAY_COUNT(WorldShots) && At < Wanted.Num() && FMath::Abs(WorldShots[Wanted[At]].Hour - 19.3f) > 1.2f; };		// looks are tried on the evening
	do ++At; while (Skip()); if (At >= Wanted.Num() && ++LookAt < Looks.Num() && ASunsetSkyRig::TryLook(Looks[LookAt])) { At = 0; while (Skip()) ++At; }
	if (At >= Wanted.Num()) { Check(Wanted.Num() > 0, FString::Printf(TEXT("%d pictures"), Wanted.Num())); Finish(); return; }
	const FShotPlan& P = WorldShots[Wanted[At]]; USunsetSky* S = Sky(); S->SetHour(P.Hour); S->SetWeather(P.Weather, 0); S->SetWetness(P.Weather >= ESunsetWeather::Rain ? 1.f : 0.f); Look(P.Eye, P.At, P.Fov); Left = P.Wait; bTaken = false; for (AStaticMeshActor* B : Buoys) B->SetActorHiddenInGame(!FString(P.Name).Contains(TEXT("buoys")));
}
void USunsetTest_WorldLook::Step(float Dt, float T)
{
	if (At >= Wanted.Num()) return; const FShotPlan& P = WorldShots[Wanted[At]]; Left -= Dt;
	for (int32 I = 0; I < Buoys.Num(); ++I) { FVector B((20 + I * 3.5) * 100, (-300 - I * 5) * 100, 0); B.Z = Sky()->GetWaterHeight(B); Buoys[I]->SetActorLocation(B); }		// they must float half under water: C++ and shader agree on the waves
	if (P.Weather == ESunsetWeather::Storm && Left <= .265f && Left + Dt > .265f) { Sky()->Lightning(true); Sky()->GetRig()->ShowBolt(FVector(-14000, -110000, -60), 0, 40); }
	if (!bTaken && Left <= 0) { Shot(LookAt < 0 ? FString(P.Name) : FString::Printf(TEXT("%s_look%d"), P.Name, LookAt)); bTaken = true; }
	if (bTaken && Left < -.6f) Next();
}

// ------------------------------------------------------------------------------------------------ cost
struct FCostPlan { const TCHAR* Name; float Hour; ESunsetWeather Weather; FVector Eye, At; float Fov; const TCHAR* Before; const TCHAR* After; };
static const FCostPlan WorldCosts[] =
{
	{ TEXT("noon_drive"),     12.f,  ESunsetWeather::PartlyCloudy, AT_DRIVE, 80, TEXT(""), TEXT("") },
	{ TEXT("sunset_sea"),     19.2f, ESunsetWeather::PartlyCloudy, AT_PROMENADE, 75, TEXT(""), TEXT("") },
	{ TEXT("night_drive"),    22.f,  ESunsetWeather::Clear,        AT_DRIVE, 80, TEXT(""), TEXT("") },
	{ TEXT("night_noshadow"), 22.f,  ESunsetWeather::Clear,        AT_DRIVE, 80, TEXT("sunset.LampShadows 0"), TEXT("sunset.LampShadows 10") },
	{ TEXT("night_allshadow"), 22.f, ESunsetWeather::Clear,        AT_DRIVE, 80, TEXT("sunset.LampShadows 150"), TEXT("sunset.LampShadows 10") },
	{ TEXT("night_mega"),     22.f,  ESunsetWeather::Clear,        AT_DRIVE, 80, TEXT("sunset.MegaLights 1 | sunset.LampShadows 150"), TEXT("sunset.MegaLights 0 | sunset.LampShadows 10") },
	{ TEXT("night_nolamps"),  22.f,  ESunsetWeather::Clear,        AT_DRIVE, 80, TEXT("sunset.LampDistance 0"), TEXT("sunset.LampDistance 170") },
	{ TEXT("rain_night"),     22.f,  ESunsetWeather::Rain,         AT_DRIVE, 80, TEXT(""), TEXT("") },
};
void USunsetTest_WorldCost::Begin()
{
	// 1600 x 900 at 160 % is 2560 x 1440 pixels
	Prepare(); const auto Do = [this](const TCHAR* C) { UKismetSystemLibrary::ExecuteConsoleCommand(GetWorld(), C); };
	Do(TEXT("t.MaxFPS 0")); Do(TEXT("r.VSync 0")); Do(TEXT("r.ScreenPercentage 160")); Do(TEXT("r.GPUCsvStatsEnabled 1")); Next();
}
void USunsetTest_WorldCost::Next()
{
	const auto Do = [this](const TCHAR* C) { if (*C) UKismetSystemLibrary::ExecuteConsoleCommand(GetWorld(), C); };
	if (At == 0) { const FIntPoint V = GEngine->GameViewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint(); const IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")); Note(TEXT("window and scale"), FString::Printf(TEXT("%d x %d at %.0f %%"), V.X, V.Y, C ? C->GetFloat() : 0.f)); }
	if (At >= 0) Do(WorldCosts[At].After); if (++At >= UE_ARRAY_COUNT(WorldCosts)) { Check(true, TEXT("profiles written to Saved/Profiling/CSV")); Finish(); return; }
	const FCostPlan& P = WorldCosts[At]; Do(P.Before); Sky()->SetHour(P.Hour); Sky()->SetWeather(P.Weather, 0); Sky()->SetWetness(P.Weather >= ESunsetWeather::Rain ? 1.f : 0.f); Look(P.Eye, P.At, P.Fov); Left = At == 0 ? 14 : At == 2 ? 24 : 8; bRunning = false; Frames = 0; Start = FPlatformTime::Seconds();
}
void USunsetTest_WorldCost::Step(float Dt, float T)
{
	if (At >= UE_ARRAY_COUNT(WorldCosts)) return; Left -= Dt; const FCostPlan& P = WorldCosts[At];
#if CSV_PROFILER
	if (!bRunning && Left <= 4 && !FCsvProfiler::Get()->IsWritingFile()) { bRunning = true; Frames = 0; Start = FPlatformTime::Seconds(); FCsvProfiler::Get()->BeginCapture(-1, FString(), FString::Printf(TEXT("world_%s.csv"), P.Name)); }
	if (bRunning) ++Frames;
	if (bRunning && Left <= 0) { Note(FString(TEXT("frame ms ")) + P.Name, (FPlatformTime::Seconds() - Start) * 1000 / Frames); FCsvProfiler::Get()->EndCapture(); Next(); }
#endif
}
