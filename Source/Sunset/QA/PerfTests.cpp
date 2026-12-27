#include "QA/PerfTests.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "ContentStreaming.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetGame.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "DynamicRHI.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissionData.h"
#include "PipelineStateCache.h"
#include "Player/SunsetCharacter.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "Scalability.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetLamps.h"
#include "World/SunsetSky.h"

namespace PerfPlaces
{
	struct FPlace { const TCHAR* Name; float Hour; ESunsetWeather Weather; FVector2D Near, To; };		// metres; the player stands on the walking network near the first point and looks at the second
	static const FPlace All[] =
	{
		{ TEXT("coast"),    18.7f, ESunsetWeather::PartlyCloudy, { -60, -186 }, { 60, -193 } },
		{ TEXT("downtown"), 22.f,  ESunsetWeather::Rain,         { -14, 30 },   { 40, 62 } },
		{ TEXT("beach"),    12.f,  ESunsetWeather::Clear,        { 70, -236 },  { -40, -200 } },
		{ TEXT("neon"),     21.3f, ESunsetWeather::Clear,        { 30, -186 },  { 90, -178 } },
		{ TEXT("homes"),    9.f,   ESunsetWeather::PartlyCloudy, { -200, 160 }, { -130, 168 } },
	};
	/** Sunset Drive from end to end, then zigzag through downtown, the houses and the marina. */
	static const FVector2D Route[] = { { -235, -184 }, { 235, -184 }, { 256, -20 }, { 200, -68 }, { 126, 0 }, { 60, 41 }, { 1, -20 }, { -60, -73 }, { -122, -10 }, { -122, 100 }, { -60, 158 }, { -2, 210 }, { 60, 257 }, { 123, 200 }, { 126, 100 }, { 60, 41 }, { 1, 100 }, { -60, 158 }, { -122, 100 }, { -122, -10 }, { -126, -130 }, { -60, -193 }, { 100, -193 } };
	constexpr float HitchMs = 50.f, Settle = 1.6f;
}
static double Now() { return FPlatformTime::Seconds(); }

float USunsetTest_Perf::TimeLimit() const { float L = 900.f; FParse::Value(FCommandLine::Get(), TEXT("PerfLimit="), L); return L; }
void USunsetTest_Perf::Command(const FString& C) const { UKismetSystemLibrary::ExecuteConsoleCommand(GetWorld(), C); }

void USunsetTest_Perf::SetVar(const FString& Name, const FString& Value, bool bRemember)
{
	IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*Name); if (!V) { Check(false, FString::Printf(TEXT("console variable %s exists"), *Name)); return; }
	if (bRemember) Old.Emplace(Name, V->GetString());
	V->Set(*Value, ECVF_SetByConsole);
}
void USunsetTest_Perf::Restore() { for (int32 I = Old.Num() - 1; I >= 0; --I) if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*Old[I].Key)) V->Set(*Old[I].Value, ECVF_SetByConsole); Old.Reset(); }

void USunsetTest_Perf::Begin()
{
	Tag = TEXT("test"); FParse::Value(FCommandLine::Get(), TEXT("PerfTag="), Tag); FString File = FPaths::ProjectDir() / TEXT("Tools/perf/plans/default.txt"); FParse::Value(FCommandLine::Get(), TEXT("PerfPlan="), File); bCsv = !FParse::Param(FCommandLine::Get(), TEXT("PerfNoCsv"));
	FString Text; if (!FFileHelper::LoadFileToString(Text, *File)) { Check(false, TEXT("plan file ") + File); Finish(); return; }
	TArray<FString> Rows; Text.ParseIntoArrayLines(Rows); for (FString& R : Rows) { R.TrimStartAndEndInline(); if (R.IsEmpty() || R.StartsWith(TEXT("#"))) continue; TArray<FString> W; R.ParseIntoArrayWS(W); Plan.Add(MoveTemp(W)); }
	Command(TEXT("t.MaxFPS 0")); Command(TEXT("r.VSync 0")); if (bCsv) Command(TEXT("r.GPUCsvStatsEnabled 1")); GAreScreenMessagesEnabled = false;
	if (USunsetSky* S = USunsetSky::Get(this)) { S->bPaused = true; S->bAutoWeather = false; } if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetEnabled(false);
	const FIntPoint V = GEngine->GameViewport && GEngine->GameViewport->Viewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint(); Note(TEXT("window"), FString::Printf(TEXT("%d x %d"), V.X, V.Y));
	Note(TEXT("seconds from process start"), Now() - GStartTime); Note(TEXT("pipelines waiting at the start"), double(PipelineStateCache::GetNumActivePipelinePrecompileTasks())); LastFrame = Now(); NextStep();
}

void USunsetTest_Perf::SetScene(const FString& Name, float InDensity)
{
	const PerfPlaces::FPlace* P = nullptr; for (const auto& X : PerfPlaces::All) if (Name == X.Name) P = &X; if (!P) { Check(false, TEXT("scene ") + Name); return; }
	Scene = Name; Density = InDensity; if (USunsetSky* S = USunsetSky::Get(this)) { S->SetHour(P->Hour); S->SetWeather(P->Weather, 0); S->SetWetness(P->Weather >= ESunsetWeather::Rain ? 1.f : 0.f); }
	if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Density = T->ParkedDensity = Density; if (USunsetCrowd* C = USunsetCrowd::Get(this)) C->Density = Density;
	ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C) return; FVector Stand(P->Near * 100, 0);
	if (const USunsetCity* City = USunsetCity::Get(this)) if (const int32 N = City->NearestWalkNode(Stand); City->WalkNodes.IsValidIndex(N) && FVector::Dist2D(City->WalkNodes[N].Pos, Stand) < 2500) Stand = City->WalkNodes[N].Pos;
	const float Yaw = float((FVector(P->To * 100, 0) - Stand).Rotation().Yaw); C->PlaceAt(Stand, Yaw); if (C->GetController()) C->GetController()->SetControlRotation(FRotator(-3, Yaw, 0)); Note(TEXT("place ") + Name, Stand.ToCompactString());
}

/** mesh PATTERN shadow=0|1 cull=METRES wpo=METRES hide=0|1 indirect=0|1: tries a flag on every mesh of the level with that name. */
void USunsetTest_Perf::SetMeshes(const TArray<FString>& W)
{
	int32 N = 0;
	for (TObjectIterator<UStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->IsRegistered() && It->GetStaticMesh() && It->GetStaticMesh()->GetName().MatchesWildcard(W[1]))
	{
		++N;
		for (int32 I = 2; I < W.Num(); ++I)
		{
			FString K, V; if (!W[I].Split(TEXT("="), &K, &V)) continue; const float X = FCString::Atof(*V); UInstancedStaticMeshComponent* Ism = Cast<UInstancedStaticMeshComponent>(*It);
			if (K == TEXT("shadow")) It->SetCastShadow(X > 0); else if (K == TEXT("hide")) It->SetVisibility(X <= 0); else if (K == TEXT("wpo")) It->SetWorldPositionOffsetDisableDistance(int32(X * 100)); else if (K == TEXT("indirect")) It->SetAffectDynamicIndirectLighting(X > 0);
			else if (K == TEXT("cull")) { if (Ism) Ism->SetCullDistances(int32(X * 80), int32(X * 100)); else It->SetCullDistance(X * 100); }
		}
	}
	Note(FString::Join(W, TEXT(" ")), double(N));
}

bool USunsetTest_Perf::StartDrive(float Kmh)
{
	const USunsetCity* City = USunsetCity::Get(this); ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!City || !C) return false;
	if (!Track.Points.Num())
	{
		TArray<FVector> Way; FVector Dir = FVector::ForwardVector;
		for (int32 I = 0; I + 1 < UE_ARRAY_COUNT(PerfPlaces::Route); ++I) { const TArray<FVector> Leg = City->FindRoutePoints(FVector(PerfPlaces::Route[I] * 100, 0), FVector(PerfPlaces::Route[I + 1] * 100, 0), Dir); for (const FVector& P : Leg) if (!Way.Num() || FVector::Dist2D(Way.Last(), P) > 50) Way.Add(P); if (Way.Num() > 1) Dir = (Way.Last() - Way[Way.Num() - 2]).GetSafeNormal2D(); }
		Track.Points = FSunsetTrack::Even(Way);
	}
	if (Track.Points.Num() < 50) { Check(false, FString::Printf(TEXT("the route has %d points"), Track.Points.Num())); return false; }
	Track.Set(TArray<FVector>(Track.Points), false, Kmh / 3.6f, 9.f, 9.f); Along = 600.f; Speed = 0.f; FVector Dir; const FVector P = Track.At(Along, &Dir); Nose = Dir.Rotation();
	if (!Car.IsValid()) Car = ASunsetVehicle::Spawn(GetWorld(), TEXT("strix"), FTransform(Nose, FSunsetPlace::Ground(GetWorld(), P + FVector(0, 0, 50))), ESunsetVehicleMode::Parked); if (!Car.IsValid()) { Check(false, TEXT("a car for the route")); return false; }
	Car->bKeep = Car->bPlayerOwned = true; C->EnterVehicle(Car.Get(), true); Car->SetMode(ESunsetVehicleMode::Kinematic); MoveCar(0.f); Note(TEXT("route metres"), Track.Length() / 100.f); return true;
}
void USunsetTest_Perf::MoveCar(float Dt)
{
	if (!Car.IsValid()) return; if (Car->GetHealth01() < .97f) Car->SetHealth01(1.f); if (ASunsetCharacter* C = ASunsetCharacter::Get(this); C && C->GetVehicle() != Car.Get()) { C->Revive(); C->EnterVehicle(Car.Get(), true); }		// people and cars on the way must not end the drive
	if (Car->GetMode() != ESunsetVehicleMode::Kinematic) Car->SetMode(ESunsetVehicleMode::Kinematic);
	Speed = FMath::FInterpConstantTo(Speed, Track.SpeedAt(Along), Dt, 9.f); Along += Speed * 100.f * Dt; TopSpeed = FMath::Max(TopSpeed, Speed);
	const FVector P = Track.At(Along), Back = Track.At(Along - 250.f), Front = Track.At(Along + 350.f), Dir = (Front - Back).GetSafeNormal2D(); FVector On = FMath::Lerp(P, (Back + Front) * .5, .35); On.Z = FSunsetPlace::Ground(GetWorld(), On + FVector(0, 0, 50)).Z;
	const FRotator Old_ = Nose; Nose = Dt > 0 ? FMath::RInterpTo(Nose, Dir.Rotation(), Dt, 12.f) : Dir.Rotation(); const float Turn = Dt > 0 ? FMath::Clamp(FMath::FindDeltaAngleDegrees(Old_.Yaw, Nose.Yaw) / Dt * .4f, -30.f, 30.f) : 0.f;
	Car->MoveKinematic(On, Nose, Dir * Speed * 100.f, Turn, false);
}

void USunsetTest_Perf::StartRecord(const FString& InLabel)
{
	Label = Scene + TEXT("_") + InLabel; Samples.Reset(); Hitches.Reset(); bRecording = true; RecordStart = Now(); LastPso = PipelineStateCache::GetNumActivePipelinePrecompileTasks();
#if CSV_PROFILER
	if (bCsv && !FCsvProfiler::Get()->IsCapturing()) FCsvProfiler::Get()->BeginCapture(-1, FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("perf/csv"), Tag + TEXT("_") + Label + TEXT(".csv"));
#endif
}
void USunsetTest_Perf::EndRecord()
{
	bRecording = false;
#if CSV_PROFILER
	if (bCsv && FCsvProfiler::Get()->IsCapturing()) FCsvProfiler::Get()->EndCapture();
#endif
	if (Samples.Num() < 5) { Check(false, Label + TEXT(": no frames")); return; }
	const auto Line = [this](const TCHAR* Name, float FSample::* M)
	{
		TArray<float> V; double Sum = 0; for (const FSample& S : Samples) { V.Add(S.*M); Sum += S.*M; } V.Sort(); const auto P = [&V](float Q) { return V[FMath::Clamp(int32(Q * V.Num()), 0, V.Num() - 1)]; };
		return FString::Printf(TEXT("\"%s\": {\"mean\": %.3f, \"p50\": %.3f, \"p95\": %.3f, \"p99\": %.3f, \"max\": %.3f}"), Name, Sum / V.Num(), P(.5f), P(.95f), P(.99f), V.Last());
	};
	FString H; int32 N33 = 0, N50 = 0; for (const FHitch& X : Hitches) { N50 += X.Frame > PerfPlaces::HitchMs; ++N33; H += FString::Printf(TEXT("%s[%.2f, %.1f, %.1f, %.1f, %.1f, %.1f, %d, %.0f, %.0f]"), H.IsEmpty() ? TEXT("") : TEXT(", "), X.At, X.Frame, X.Game, X.Render, X.Rhi, X.Gpu, X.Pso, X.Where.X / 100, X.Where.Y / 100); }
	const FPlatformMemoryStats M = FPlatformMemory::GetStats(); FTextureMemoryStats Tm; RHIGetTextureMemoryStats(Tm); const USunsetTraffic* T = USunsetTraffic::Get(this); const USunsetCrowd* C = USunsetCrowd::Get(this); const USunsetLamps* L = USunsetLamps::Get(this);
	double Sum = 0; for (const FSample& S : Samples) Sum += S.Frame; const double Fps = Samples.Num() * 1000.0 / Sum;
	Runs += FString::Printf(TEXT("%s\n  {\"label\": \"%s\", \"frames\": %d, \"seconds\": %.1f, \"fps\": %.1f, %s, %s, %s, %s, %s,\n   \"over_33ms\": %d, \"over_50ms\": %d, \"hitches\": [%s],\n   \"ram_mb\": %.0f, \"texture_pool_mb\": %.0f, \"streaming_mb\": %.0f, \"cars\": %d, \"parked\": %d, \"people\": %d, \"lights\": %d, \"shadow_lights\": %d}"),
		Runs.IsEmpty() ? TEXT("") : TEXT(","), *Label, Samples.Num(), Sum / 1000, Fps, *Line(TEXT("frame"), &FSample::Frame), *Line(TEXT("game"), &FSample::Game), *Line(TEXT("render"), &FSample::Render), *Line(TEXT("rhi"), &FSample::Rhi), *Line(TEXT("gpu"), &FSample::Gpu), N33, N50, *H,
		M.UsedPhysical / 1048576.0, Tm.TexturePoolSize / 1048576.0, Tm.StreamingMemorySize / 1048576.0, T ? T->NumMoving() : 0, T ? T->NumParked() : 0, C ? C->NumPeople() : 0, L ? L->NumLightsNear() : 0, L ? L->NumShadows() : 0);
	UE_LOG(LogSunset, Display, TEXT("[perf] %s: %.1f fps, %d hitches"), *Label, Fps, N50); Save();
}
void USunsetTest_Perf::Save() const
{
	FString Q; for (const TCHAR* N : { TEXT("sg.ShadowQuality"), TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ResolutionQuality"), TEXT("r.ScreenPercentage"), TEXT("sg.TextureQuality") }) if (const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N)) Q += FString::Printf(TEXT("\"%s\": \"%s\", "), N, *V->GetString());
	FString Ns; for (const auto& N : Notes) Ns += FString::Printf(TEXT("%s\n  \"%s\": \"%s\""), Ns.IsEmpty() ? TEXT("") : TEXT(","), *N.Key, *N.Value.ReplaceCharWithEscapedChar());
	FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\"tag\": \"%s\", \"when\": \"%s\", %s\"runs\": [%s\n ],\n \"notes\": {%s\n }}\n"), *Tag, *FDateTime::Now().ToString(), *Q, *Runs, *Ns), *(FPaths::ProjectSavedDir() / TEXT("perf") / Tag + TEXT(".json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

void USunsetTest_Perf::NextStep()
{
	while (++At < Plan.Num())
	{
		const TArray<FString>& W = Plan[At]; const FString& K = W[0]; const auto Num = [&W](int32 I, float D) { return W.IsValidIndex(I) ? FCString::Atof(*W[I]) : D; }; Phase = 0; StepStart = Now(); Until = 0;
		if (K == TEXT("quality")) { const int32 Q = int32(Num(1, 2)); Scalability::FQualityLevels L; L.SetFromSingleQualityLevel(Q); Scalability::SetQualityLevels(L); USunsetSettings::Get()->Quality = Q; }
		else if (K == TEXT("cvar") && W.Num() > 2) SetVar(W[1], W[2], false);
		else if (K == TEXT("cmd")) { FString C; for (int32 I = 1; I < W.Num(); ++I) C += (I > 1 ? TEXT(" ") : TEXT("")) + W[I]; Command(C); Until = Now() + .3; return; }
		else if (K == TEXT("pictures")) bPictures = Num(1, 0) > 0;
		else if (K == TEXT("scene")) { SetScene(W.IsValidIndex(1) ? W[1] : FString(), Num(2, 1.f)); Until = Now() + 1; return; }
		else if (K == TEXT("shot") && W.Num() > 1) { FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("perf/pictures") / Tag + TEXT("_") + W[1] + TEXT(".png"), true, false); Until = Now() + .5; return; }
		else if (K == TEXT("wait")) { Until = Now() + Num(1, 1); return; }
		else if (K == TEXT("ready")) { Until = Now() + Num(1, 30); return; }
		else if (K == TEXT("count"))
		{
			TMap<FString, int32> N; for (TObjectIterator<ULightComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->IsRegistered() && It->IsVisible()) { N.FindOrAdd(FString(TEXT("lights ")) + It->GetClass()->GetName())++; if (It->CastShadows) N.FindOrAdd(FString(TEXT("shadow lights ")) + It->GetClass()->GetName())++; }
			for (const auto& X : N) Note(Scene + TEXT(" ") + X.Key, double(X.Value));
		}
		else if (K == TEXT("mesh") && W.Num() > 2) SetMeshes(W);
		else if (K == TEXT("run")) { RecordFor = Num(2, 6); for (int32 I = 3; I < W.Num(); ++I) { FString N, V; if (W[I].Split(TEXT("="), &N, &V)) SetVar(N, V, true); } Until = Now() + PerfPlaces::Settle; return; }
		else if (K == TEXT("drive")) { if (StartDrive(Num(2, 90))) { DriveLimit = Now() + Num(3, 200); Until = Now() + 3; return; } }
		else Check(false, TEXT("plan word ") + K);
	}
	Save(); Check(!Runs.IsEmpty(), TEXT("measured, see Saved/perf")); Finish();
}

void USunsetTest_Perf::Step(float DeltaTime, float Time)
{
	const double T = Now(); const float Real = float((T - LastFrame) * 1000); LastFrame = T; if (At >= Plan.Num()) return;
	const int32 Pso = PipelineStateCache::GetNumActivePipelinePrecompileTasks(); const auto Ms = [](uint32 C) { return float(FPlatformTime::ToMilliseconds(C)); };
	if (bRecording && T > RecordStart + .05)
	{
		const FSample S{ Real, Ms(GGameThreadTime), Ms(GRenderThreadTime), Ms(GRHIThreadTime), Ms(RHIGetGPUFrameCycles()) }; Samples.Add(S);
		if (Real > 33.4f && Hitches.Num() < 400) { const APlayerController* PC = GetWorld()->GetFirstPlayerController(); Hitches.Add({ float(T - RecordStart), S.Frame, S.Game, S.Render, S.Rhi, S.Gpu, Pso, PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector }); }
	}
	const TArray<FString>& W = Plan[At]; const FString& K = W[0];
	if (K == TEXT("ready"))
	{
		const int32 Wanting = IStreamingManager::Get().GetNumWantingResources(); if (T - StepStart > 3 && Pso == 0 && Phase == 0) { Phase = 1; Note(Scene + TEXT(" pipelines ready after"), T - StepStart); }
		if (T > Until || (Phase == 1 && T - StepStart > 5 && Wanting < 5)) { Note(Scene + TEXT(" ready after"), T - StepStart); Note(Scene + TEXT(" pipelines and textures still waiting"), FString::Printf(TEXT("%d, %d"), Pso, Wanting)); NextStep(); } return;
	}
	if (K == TEXT("run"))
	{
		if (T < Until) return;
		if (Phase == 0) { StartRecord(W.IsValidIndex(1) ? W[1] : TEXT("run")); Phase = 1; Until = T + RecordFor; return; }
		if (Phase == 1) { EndRecord(); Phase = 2; if (bPictures) FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("perf/pictures") / Tag + TEXT("_") + Label + TEXT(".png"), true, false); Until = T + (bPictures ? .9 : .3); return; }
		Restore(); NextStep(); return;
	}
	if (K == TEXT("drive"))
	{
		if (Phase == 0) { MoveCar(0.f); if (T < Until) return; Scene = TEXT("drive"); StartRecord(W.IsValidIndex(1) ? W[1] : TEXT("town")); Phase = 1; TopSpeed = 0; return; }
		MoveCar(DeltaTime); if (Along < Track.Length() - 1500 && T < DriveLimit) return;
		EndRecord(); Note(TEXT("drive top km/h"), TopSpeed * 3.6f); Note(TEXT("drive metres done"), Along / 100); Speed = 0; if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->ExitVehicle(true); if (Car.IsValid()) Car->Destroy(); NextStep(); return;
	}
	if (T >= Until) NextStep();
}
