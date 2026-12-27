#include "QA/TrafficTests.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficDriver.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "RenderTimer.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "Vehicles/SunsetVehicleManager.h"

// ------------------------------------------------------------------ help
void USunsetAiTest::GiveBody(ASunsetVehicle* V, const FTransform& T)
{
	if (!V || V->GetRootComponent()) return;		// the real car is there
	const FVector S = USunsetTraffic::CarSize(V); USceneComponent* Root = NewObject<USceneComponent>(V, TEXT("StandIn")); V->SetRootComponent(Root); Root->RegisterComponent(); V->SetActorTransform(T);
	UStaticMesh *Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")), *Pipe = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	auto Part = [&](UStaticMesh* Mesh, const FVector& P, const FRotator& R, const FVector& Size, const FLinearColor& C) { UStaticMeshComponent* K = NewObject<UStaticMeshComponent>(V); K->SetupAttachment(Root); K->SetStaticMesh(Mesh); K->SetRelativeLocationAndRotation(P, R); K->SetRelativeScale3D(Size / 100); K->SetCollisionEnabled(ECollisionEnabled::NoCollision); UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(M, V); D->SetVectorParameterValue(TEXT("Color"), C); K->SetMaterial(0, D); K->RegisterComponent(); };
	Part(Cube, FVector(0, 0, 62), FRotator::ZeroRotator, FVector(S.X, S.Y, 62), V->GetPaint()); Part(Cube, FVector(-S.X * 0.06, 0, 116), FRotator::ZeroRotator, FVector(S.X * 0.5, S.Y * 0.86, 50), FLinearColor(0.02f, 0.03f, 0.04f));
	for (int32 I = 0; I < 4; ++I) Part(Pipe, FVector(I < 2 ? S.Z / 2 : -S.Z / 2, (I % 2 ? 1 : -1) * (S.Y / 2 - 10), 33), FRotator(0, 0, 90), FVector(66, 66, 22), FLinearColor(0.01f, 0.01f, 0.01f));
}

void USunsetAiTest::Begin()
{
	Traffic = USunsetTraffic::Get(this); Crowd = USunsetCrowd::Get(this); City = USunsetCity::Get(this);
	for (const FSunsetTrafficCar& C : Traffic->GetCars()) GiveBody(C.Vehicle.Get(), FTransform(C.Dir.Rotation(), C.Pos)); Traffic->OnCarSpawned.AddStatic(&USunsetAiTest::GiveBody);
}
void USunsetAiTest::Observe(const FVector& Ground, float Yaw, const FVector& Velocity) { const FTransform T(FRotator(0, Yaw, 0), Ground); Traffic->SetFakeObserver(&T, Velocity); }
void USunsetAiTest::Film(const FVector& Eye, const FVector& At)
{
	if (!Camera) { Camera = GetWorld()->SpawnActor<ACameraActor>(); Camera->GetCameraComponent()->SetConstraintAspectRatio(false); Camera->GetCameraComponent()->SetFieldOfView(78); }
	Camera->SetActorLocationAndRotation(Eye, (At - Eye).Rotation()); if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
	Observe(FVector(Eye.X, Eye.Y, 15), float((At - Eye).Rotation().Yaw));
}

static bool Touch(const FSunsetTrafficCar& A, const FSunsetTrafficCar& B)
{
	const FVector2D P(A.Pos), Q(B.Pos), D = Q - P, X(A.Dir), Y(B.Dir); if (D.SizeSquared() > 640 * 640) return false; const FVector2D Xr(-X.Y, X.X), Yr(-Y.Y, Y.X);
	auto Apart = [&](const FVector2D& N) { return FMath::Abs(D | N) > A.Length * 0.5 * FMath::Abs(X | N) + A.Width * 0.5 * FMath::Abs(Xr | N) + B.Length * 0.5 * FMath::Abs(Y | N) + B.Width * 0.5 * FMath::Abs(Yr | N); };
	return !(Apart(X) || Apart(Xr) || Apart(Y) || Apart(Yr));
}

// ------------------------------------------------------------------ five minutes in the middle of town
void USunsetTest_Traffic::Begin() { Super::Begin(); T0 = FPlatformTime::Seconds(); Observe(FVector(-500, 5000, 15), 30); }

void USunsetTest_Traffic::Step(float Dt, float Time)
{
	const TArray<FSunsetTrafficCar>& Cars = Traffic->GetCars(); if (Time < 4) return;
	++Samples; SumMs += Traffic->LastMs; SumCrowdMs += Crowd->LastMs; MinCars = FMath::Min(MinCars, Cars.Num()); MaxCars = FMath::Max(MaxCars, Cars.Num());
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		const FSunsetTrafficCar& C = Cars[I]; SumSpeed += C.V; ++Passed_; if (C.V < 50) StandBy[int32(C.Why)] += 1; else { ++Moving; SumMoving += C.V; } MaxDecel = FMath::Min(MaxDecel, C.A); if (C.A < -600) ++HardStops;
		FTrack& K = Tracks.FindOrAdd(C.Vehicle); K.Still = C.V < 20 && !C.bBehindSignal ? K.Still + Dt : 0; WorstStill = FMath::Max(WorstStill, K.Still); if (K.Still > 40 && K.Worst < 40) UE_LOG(LogSunset, Display, TEXT("[traffic] stands 40 s: lane %d S %.0f/%.0f next %d hold %d waitline %.1f at %s blocked %s"), C.Path.Lanes[0], C.Path.S, City->Lanes[C.Path.Lanes[0]].Length, C.Path.Lanes.Num() > 1 ? C.Path.Lanes[1] : -1, C.bHold, C.WaitLine, *C.Pos.ToCompactString(), *GetNameSafe(C.BlockedBy.Get())); K.Worst = FMath::Max(K.Worst, K.Still);
		K.Close = FVector::Dist2D(C.Pos, Traffic->GetObserver().Body) < 5000 ? K.Close + Dt : 0;
		if (K.Close > 2) { ++CloseCars; const ASunsetPerson* D = C.Driver.Get(); if (!D || D->GetState() != ESunsetPersonState::InCar || D->GetAttachParentActor() != C.Vehicle.Get() || D->IsHidden() || FVector::Dist2D(D->GetActorLocation(), C.Vehicle->GetSeatTransform(0).GetLocation()) > 40) if (Empty++ < 6) UE_LOG(LogSunset, Display, TEXT("[traffic] %.0f nobody drives this %s: %s"), Time, *C.Vehicle->GetSpec().Id.ToString(), D ? *D->Describe() : TEXT("no driver")); }
		// the nose passes the line: what does the light show?
		const FSunsetLane& L = City->Lanes[C.Path.Lanes[0]]; const float Front = C.Path.S + C.Length * 0.5f; LanesUsed.Add(L.Id);
		if (!L.bJunction && K.Lane == L.Id && K.Front <= L.Length && Front > L.Length) { bool bY; if (L.SignalNode != INDEX_NONE) { ++SignalChecks; if (!City->IsGreen(L, bY)) { ++RedRuns; UE_LOG(LogSunset, Display, TEXT("[traffic] red run lane %d v %.0f"), L.Id, C.V); } } if (L.bStopSign && C.V > 450) ++StopRuns; }
		K.Lane = L.Id; K.Front = Front;
		for (int32 J = I + 1; J < Cars.Num(); ++J) if (Touch(C, Cars[J]))
		{
			const uint64 Key = (uint64(FMath::Min(C.Vehicle->GetUniqueID(), Cars[J].Vehicle->GetUniqueID())) << 32) | FMath::Max(C.Vehicle->GetUniqueID(), Cars[J].Vehicle->GetUniqueID()); bool bOld; Touching.Add(Key, &bOld); if (bOld) continue; ++Touches;
			const auto& D = Cars[J]; UE_LOG(LogSunset, Display, TEXT("[traffic] %.1f touch: lane %d S %.0f v %.0f side %.0f pass %d | lane %d S %.0f v %.0f side %.0f pass %d at %s"), Time, C.Path.Lanes[0], C.Path.S, C.V, C.Side, C.bPassing, D.Path.Lanes[0], D.Path.S, D.V, D.Side, D.bPassing, *C.Pos.ToCompactString());
		}
	}
	if (Time < 304) return;
	Note(TEXT("cars seen"), Tracks.Num()); Note(TEXT("cars min"), MinCars); Note(TEXT("cars max"), MaxCars); Note(TEXT("average speed km/h"), SumSpeed / FMath::Max(1, Passed_) * 0.036); Note(TEXT("longest stand without a red light s"), WorstStill); Note(TEXT("lines passed with lights"), SignalChecks); Note(TEXT("lanes used"), LanesUsed.Num());
	{ static const TCHAR* W[] = { TEXT("free"), TEXT("light"), TEXT("stop sign"), TEXT("not first"), TEXT("exit full"), TEXT("junction busy"), TEXT("right of way"), TEXT("fast car"), TEXT("people"), TEXT("queue"), TEXT("zebra"), TEXT("obstacle") }; FString S; for (int32 I = 0; I < 12; ++I) S += FString::Printf(TEXT("%s %.1f%%, "), W[I], StandBy[I] * 100 / FMath::Max(1, Passed_)); Note(TEXT("share of time standing by reason"), S); Note(TEXT("speed while moving km/h"), SumMoving / FMath::Max(1, Moving) * 0.036); }
	Note(TEXT("traffic ms per frame"), SumMs / Samples); Note(TEXT("crowd ms per frame"), SumCrowdMs / Samples); Note(TEXT("hardest braking m/s2"), MaxDecel / 100); Note(TEXT("share of hard braking"), double(HardStops) / FMath::Max(1, Passed_)); Note(TEXT("real seconds"), FPlatformTime::Seconds() - T0); Note(TEXT("parked"), Traffic->NumParked()); Note(TEXT("people"), Crowd->NumPeople());
	Check(Touches == 0, FString::Printf(TEXT("traffic cars never touch (%d)"), Touches)); Check(RedRuns == 0 && SignalChecks > 40, FString::Printf(TEXT("nobody runs a red light (%d of %d)"), RedRuns, SignalChecks)); Check(StopRuns == 0, FString::Printf(TEXT("everybody slows down at stop signs (%d)"), StopRuns));
	Check(WorstStill < 60, FString::Printf(TEXT("every car moves within 60 s (%.0f s)"), WorstStill)); Check(MinCars >= 25 && MaxCars <= 35, FString::Printf(TEXT("25 to 35 cars (%d to %d)"), MinCars, MaxCars));
	Check(Empty == 0 && CloseCars > 500, FString::Printf(TEXT("every car near the player has its driver at the wheel (%d of %d samples empty)"), Empty, CloseCars));
	const double Mean = SumSpeed / FMath::Max(1, Passed_) * 0.036; Check(Mean > 12 && Mean < 45, FString::Printf(TEXT("average speed is that of a town (%.1f km/h)"), Mean)); Finish();
}

// ------------------------------------------------------------------ the observer moves
void USunsetTest_TrafficMove::Step(float Dt, float Time)
{
	if (!Way.Num()) Way = City->FindRoutePoints(FVector(-24000, -17500, 0), FVector(24000, 25500, 0)); if (Way.Num() < 2) { Check(false, TEXT("a way across town")); Finish(); return; }
	Along += Dt * 1667; float D = Along, Len = 0; for (int32 I = 0; I + 1 < Way.Num(); ++I) Len += float(FVector::Dist(Way[I], Way[I + 1])); const bool bBack = int32(Along / Len) % 2 == 1; D = FMath::Fmod(Along, Len); if (bBack) D = Len - D;
	int32 I = 0; while (I + 2 < Way.Num() && D > FVector::Dist(Way[I], Way[I + 1])) D -= float(FVector::Dist(Way[I], Way[I + 1])), ++I; const FVector Dir = (Way[I + 1] - Way[I]).GetSafeNormal() * (bBack ? -1 : 1); FVector P = Way[I] + (Way[I + 1] - Way[I]).GetSafeNormal() * D;
	if (Time > 90) { P = FVector(18000, -5000, 15); if (!bJumped) { bJumped = true; JumpAt = Time; } }
	Observe(P + FVector(0, 0, 15), float(Dir.Rotation().Yaw), Time > 90 ? FVector::ZeroVector : Dir * 1667); const FSunsetObserver& O = Traffic->GetObserver();
	for (const FSunsetTrafficCar& C : Traffic->GetCars()) { bool bOld; Known.Add(C.Vehicle, &bOld); if (bOld || Time < 5 || (bJumped && Time < JumpAt + 3)) continue; ++Born; if (FVector::Dist2D(C.Pos, O.Body) < 8500 || (O.CanSee(GetWorld(), C.Pos, 250) && FVector::Dist2D(C.Pos, O.Body) < 17000)) ++Pops; }
	if (Time > 8 && (!bJumped || Time > JumpAt + 5)) { ++Frames; const int32 N = Traffic->NumMoving(), M = Crowd->NumPeople(); if (N < MinCars) LowAt = P; if (M < MinPeople) LowPeopleAt = P; MinCars = FMath::Min(MinCars, N); MaxCars = FMath::Max(MaxCars, N); MinPeople = FMath::Min(MinPeople, M); MaxPeople = FMath::Max(MaxPeople, M); }
	if (Time < 120) return;
	Note(TEXT("new cars"), Born); Note(TEXT("fewest cars at"), LowAt.ToCompactString()); Note(TEXT("fewest people at"), LowPeopleAt.ToCompactString()); Check(MinCars >= 22 && MaxCars <= 35, FString::Printf(TEXT("cars stay in range while driving (%d to %d)"), MinCars, MaxCars)); Check(MinPeople >= 38 && MaxPeople <= 72, FString::Printf(TEXT("people stay in range while driving (%d to %d)"), MinPeople, MaxPeople)); Check(Pops == 0 && Born > 20, FString::Printf(TEXT("new cars appear out of sight (%d of %d in view)"), Pops, Born)); Finish();
}

// ------------------------------------------------------------------ reactions of drivers
void USunsetTest_TrafficReact::Step(float Dt, float Time)
{
	UWorld* W = GetWorld(); At += Dt; const TArray<FSunsetTrafficCar>& Cars = Traffic->GetCars();
	auto Next = [&]() { ++Stage; At = 0; Best = 0; MinGap = 1e9f; bHorn = bPassed = bWarned = false; };
	auto Find = [&](float MinS, float Room, bool bSingle) -> const FSunsetTrafficCar* { for (const auto& C : Cars) { const FSunsetLane& L = City->Lanes[C.Path.Lanes[0]]; if (!L.bJunction && C.V > 500 && C.Path.S > MinS && L.Length - C.Path.S > Room && C.OldLane == INDEX_NONE && (!bSingle || !L.Side.Num()) && FVector::Dist2D(C.Pos, Traffic->GetObserver().Body) < 14000) { bool bAlone = true; for (const auto& O : Cars) if (&O != &C && O.Path.Lanes[0] == L.Id) bAlone = false; if (bAlone) return &C; } } return nullptr; };
	switch (Stage)
	{
	case 0: Observe(FVector(-500, 5000, 15), 30); if (At > 6) Next(); break;
	case 1:		// release
		if (const auto* C = Find(800, 1500, false)) { Car = C->Vehicle; Before = Cars.Num(); Traffic->Release(Car.Get()); Traffic->Release(Car.Get()); Check(Car->GetMode() == ESunsetVehicleMode::Physics && Cars.Num() == Before - 1, TEXT("Release makes a physics car and takes it out of the traffic, twice is harmless")); Next(); } break;
	case 2: if (At > 3) { USunsetTrafficDriver* D = Car.IsValid() ? Car->FindComponentByClass<USunsetTrafficDriver>() : nullptr; Note(TEXT("after release"), D ? TEXT("drives on") : TEXT("driver got out")); Next(); } break;
	case 3:		// theft: the driver is thrown out and reacts
		for (const auto& C : Cars) if (C.V < 700) { Observe(C.Pos + FVector(300, 300, 15), 0); break; } if (At > 1.5f) for (const auto& C : Cars) if (C.Driver.IsValid()) { Car = C.Vehicle; Who = Traffic->EjectDriver(Car.Get(), ASunsetCharacter::Get(this)); Check(Who.IsValid() && Who->GetState() != ESunsetPersonState::InCar && !Car->GetDriver(), TEXT("a stolen car throws its driver out")); Check(Crowd->GetBarks().Num() > 0, TEXT("he shouts something")); Next(); break; }
		if (At > 40) { Check(false, TEXT("no driver near the player")); Next(); } break;
	case 4: if (At > 4) { if (!bTold) { bTold = true; Check(Who.IsValid() && !Who->IsDead(), TEXT("the driver lives on as a pedestrian")); } Observe(FVector(-500, 5000, 15), 30); if (At > 8) Next(); } break;
	case 5:		// something stands in a one-lane street: brake, honk, drive round it
		if (const auto* C = Find(400, 5500, true)) { Car = C->Vehicle; Lane = C->Path.Lanes[0]; S0 = C->Path.S + 3600; FVector D; const FVector P = City->Lanes[Lane].At(S0, &D); const FTransform T(D.Rotation(), P); Other = ASunsetVehicle::Spawn(W, TEXT("meridian"), T, ESunsetVehicleMode::Physics); GiveBody(Other.Get(), T); Other->bKeep = true; Next(); } break;
	case 6:
		for (const auto& C : Cars) if (C.Vehicle == Car) { const FVector D = C.Pos - Other->GetActorLocation(); MinGap = FMath::Min(MinGap, float(D.Size2D())); bHorn |= C.HornLeft > 0; Best = FMath::Max(Best, C.Blocked); if (C.Path.Lanes[0] != Lane || C.Path.S > S0 + 700) bPassed = true; }
		if (bPassed || At > 45) { Note(TEXT("wait behind the obstacle s"), Best); Note(TEXT("time to get past s"), At); Note(TEXT("smallest distance of the middles cm"), MinGap); Check(bPassed, TEXT("a car gets round something that blocks its lane")); Check(bHorn, TEXT("and honks first")); Check(MinGap > 185, TEXT("without touching it")); if (Other.IsValid()) Other->Destroy(); Next(); } break;
	case 7:		// a car races at 90 into a lane car: the lane car must be loose before the impact
		if (const auto* C = Find(1500, 1500, false)) { Car = C->Vehicle; From = C->Pos - C->Dir * 2500; const FTransform T(C->Dir.Rotation(), From); Other = ASunsetVehicle::Spawn(W, TEXT("strix"), T, ESunsetVehicleMode::Kinematic); GiveBody(Other.Get(), T); Before = Cars.Num(); if (USunsetTrafficDriver* D = USunsetTrafficDriver::Attach(Other.Get())) D->Chase(Car.Get(), 110); Next(); } break;
	case 8:
		if (Car.IsValid() && Car->GetMode() == ESunsetVehicleMode::Physics) bPassed = true; if (Car.IsValid() && Other.IsValid()) MinGap = FMath::Min(MinGap, float(FVector::Dist2D(Car->GetActorLocation(), Other->GetActorLocation())));
		if (bPassed || At > 20) { Note(TEXT("chase came to cm"), MinGap); Check(MinGap < 900, TEXT("the driver component chases and reaches a moving car")); if (Other.IsValid()) Other->Destroy(); Next(); } break;
	case 9:		// the driver component goes to a place over the roads
	{
		float S; const int32 L = City->NearestLane(FVector(-6000, -6000, 0), S); FVector D; const FVector P = City->Lanes[L].At(S, &D); const FTransform T(D.Rotation(), P); Other = ASunsetVehicle::Spawn(W, TEXT("meridian"), T, ESunsetVehicleMode::Physics); if (!Other->GetRootComponent()) Other->SetMode(ESunsetVehicleMode::Kinematic); GiveBody(Other.Get(), T); Other->bKeep = true; if (USunsetTrafficDriver* Drv = USunsetTrafficDriver::Attach(Other.Get())) Drv->DriveTo(FVector(12000, 16000, 0), 60); S0 = 0; Next(); break;
	}
	case 10:
	{
		USunsetTrafficDriver* D = Other.IsValid() ? Other->FindComponentByClass<USunsetTrafficDriver>() : nullptr; if (Other.IsValid()) { float S, Off = 0; const int32 L = City->NearestLane(Other->GetActorLocation(), S, Other->GetActorForwardVector()); if (L != INDEX_NONE && S > 600 && S < City->Lanes[L].Length - 200) { City->Lanes[L].Project(Other->GetActorLocation(), &Off); Best = FMath::Max(Best, FMath::Abs(Off)); } if (int32(At) != int32(At - Dt) && int32(At) % 3 == 0) UE_LOG(LogSunset, Display, TEXT("[drive to] %.0f s %.0f km/h, %.0f m to go, %.0f cm beside the lane, %s"), At, Other->GetSpeedKmh(), D ? D->GetGoalDistance() / 100 : 0, Off, D ? *D->Describe() : TEXT("")); if (Other->GetSpeedKmh() < 2) S0 += Dt; }
		if (!D || D->HasArrived() || At > 80) { Note(TEXT("drive to a place s"), At); Note(TEXT("of it standing s"), S0); Note(TEXT("largest offset from a lane cm"), Best); Check(D && D->HasArrived(), TEXT("the driver component drives a physics car over the roads to a place")); if (Other.IsValid()) Other->Destroy(); Next(); } break;
	}
	case 11:		// the player's car stands in the inner lane of a four-lane road: use the other lane, never the oncoming side
		if (At > 40) { Check(false, TEXT("a car in the inner lane of a wide road")); Next(); break; }
		for (const auto& C : Cars)
		{
			const FSunsetLane& L = City->Lanes[C.Path.Lanes[0]]; if (L.bJunction || !L.Side.Num() || C.V < 450 || C.OldLane != INDEX_NONE || L.Length - C.Path.S < 5200 || C.Path.S < 300) continue; float Off = 0; City->Lanes[L.Side[0]].Project(C.Pos, &Off); if (Off > 0) continue;
			Car = C.Vehicle; Lane = L.Id; S0 = C.Path.S + 3300; FVector D; const FVector P = L.At(S0, &D); const FTransform T(D.Rotation(), P); Other = ASunsetVehicle::Spawn(W, TEXT("meridian"), T, ESunsetVehicleMode::Physics); GiveBody(Other.Get(), T); Other->bKeep = true; Next(); break;
		}
		break;
	case 12:
	{
		bool bThere = false; for (const auto& C : Cars) if (C.Vehicle == Car) { bThere = true; float Off = 0; const float S = City->Lanes[Lane].Project(C.Pos, &Off); if (S > 200 && S < City->Lanes[Lane].Length - 200) Best = FMath::Min(Best, Off); MinGap = FMath::Min(MinGap, float((C.Pos - Other->GetActorLocation()).Size2D())); if (S > S0 + 600 || City->Lanes[C.Path.Lanes[0]].bJunction) bPassed = true; }
		if (bPassed || !bThere || At > 60) { Note(TEXT("four lanes: time to get past s"), At); Note(TEXT("most to the oncoming side cm"), -Best); Check(bPassed, TEXT("on a wide road the next lane is used to pass")); Check(Best > -110 && MinGap > 185, TEXT("without going to the oncoming side or touching")); if (Other.IsValid()) Other->Destroy(); Next(); } break;
	}
	case 13: Traffic->ClearArea(FVector(-500, 5000, 0), 6000); { bool bNone = true; for (const auto& C : Cars) if (FVector::Dist2D(C.Pos, FVector(-500, 5000, 0)) < 6000) bNone = false; Check(bNone, TEXT("ClearArea empties the place")); } Finish(); break;
	}
}

// ------------------------------------------------------------------ cost
void USunsetTest_TrafficPerf::Step(float Dt, float Time)
{
	// the same view all the time. First everything, every other second without the savings (phase 4); then without people; without most parked cars too; with nothing
	Film(FVector(-2100, 6900, 175), FVector(400, 4200, 120)); const int32 P = Time < 36 ? (int32(Time) % 2 ? 4 : 0) : Time < 48 ? 1 : Time < 60 ? 2 : 3; const float In = Time < 36 ? 0 : FMath::Fmod(Time - 36, 12.f); const FVector Me = Traffic->GetObserver().Body; USunsetVehicleManager* Vm = USunsetVehicleManager::Get(this);
	Traffic->bThrift = P != 4; if (Vm) Vm->bThrift = P != 4; const bool bAll = P == 0 || P == 4;
	if (!bAll) { Crowd->Density = 0; if (In < 3) Crowd->ClearArea(Me, 30000); } if (P == 2 || P == 3) Traffic->ParkedDensity = 0; if (P == 2) ParkedLeft = Traffic->NumParked(); if (P == 3) { Traffic->Density = 0; if (In < 3) Traffic->ClearArea(Me, 30000); }
	if (bAll ? Time > 14 && FMath::Frac(Time) > 0.15f : In > 4)
	{
		Ms[P] += FPlatformTime::ToMilliseconds(GGameThreadTime); ++N[P]; if (bAll) { double* O = Own[P ? 1 : 0]; O[0] += Traffic->LastMs; O[1] += Crowd->LastMs; if (Vm) O[2] += Vm->LastMs; for (int32 I = 0; I < 3; ++I) O[3 + I] += Traffic->PartMs[I]; O[6] += Traffic->Moved; }
		if (!P) { Cars = Traffic->NumMoving(); Parked = Traffic->NumParked(); People = Crowd->NumPeople(); Near = 0; for (const auto& X : Crowd->GetPeople()) Near += FVector::Dist2D(X->GetFeet(), Me) < 2200; }
	}
	if (Time < 72) return; double M[5]; for (int32 I = 0; I < 5; ++I) M[I] = Ms[I] / FMath::Max(1, N[I]);
	Note(TEXT("cars moving"), Cars); Note(TEXT("cars parked"), Parked); Note(TEXT("people"), People); Note(TEXT("people nearer than 22 m"), Near); Note(TEXT("frames"), N[0]); Note(TEXT("game thread ms with all"), M[0]); Note(TEXT("game thread ms with all, no savings"), M[4]); Note(TEXT("people cost ms"), M[0] - M[1]); Note(TEXT("cars cost ms (moving, drivers, parked)"), M[1] - M[3]); Note(TEXT("of it parked cars ms"), M[1] - M[2]); Note(TEXT("parked cars left in that phase"), ParkedLeft); Note(TEXT("game thread ms with none"), M[3]);
	static const TCHAR* Names[] = { TEXT("traffic logic ms, moving the cars included"), TEXT("crowd logic ms"), TEXT("vehicle manager ms"), TEXT("traffic: obstacles ms"), TEXT("traffic: driving ms"), TEXT("traffic: moving the cars ms"), TEXT("traffic: cars moved per frame") }; for (int32 I = 0; I < 7; ++I) Note(Names[I], FString::Printf(TEXT("%.3f, without savings %.3f"), Own[0][I] / FMath::Max(1, N[0]), Own[1][I] / FMath::Max(1, N[4])));
	Check(M[0] - M[3] < 2.0, FString::Printf(TEXT("cars and people cost less than 2 ms of the game thread (%.2f ms, %.2f without the savings)"), M[0] - M[3], M[4] - M[3])); Finish();
}

// ------------------------------------------------------------------ pictures
void USunsetTest_TrafficShots::Step(float Dt, float Time)
{
	struct FView { const TCHAR* Name; FVector Eye, At; }; static TArray<FView> Views;
	if (!Views.Num())
	{
		Views = { { TEXT("cross_street"), FVector(-2100, 6900, 175), FVector(400, 4200, 120) }, { TEXT("cross_above"), FVector(-3800, 8200, 2600), FVector(100, 4700, 0) }, { TEXT("town_above"), FVector(-9000, -2500, 9000), FVector(0, 5200, 0) } };
		for (const TCHAR* Road : { TEXT("sunset"), TEXT("coralline"), TEXT("marlin"), TEXT("palmetto") }) for (const FSunsetLane& L : City->Lanes) if (!L.bJunction && L.Road == FName(Road)) { FVector D; const FVector P = L.At(L.Length * 0.35f, &D), R(-D.Y, D.X, 0); Views.Add({ Road, P + R * 480 + FVector(0, 0, 175), P + D * 2600 + R * 120 + FVector(0, 0, 90) }); break; }
	}
	if (Shots < Views.Num())
	{
		Film(Views[Shots].Eye, Views[Shots].At); if (!bAimed) { bAimed = true; Next = Time + (Shots ? 7 : 14); } if (Time > Next) { Shot(Views[Shots].Name); ++Shots; bAimed = false; } return;
	}
	if (Shots == Views.Num())		// next to a driver
	{
		if (!bAimed) { Observe(FVector(-500, 5000, 15), 30); bAimed = true; Next = Time + 8; } const FSunsetTrafficCar* Best = nullptr; float D = 1e9f; for (const auto& C : Traffic->GetCars()) if (C.Driver.IsValid() && C.V < 400 && FVector::Dist2D(C.Pos, FVector(-500, 5000, 0)) < D) { D = float(FVector::Dist2D(C.Pos, FVector(-500, 5000, 0))); Best = &C; }
		if (Time < Next) return; if (!Best) { if (Time > Next + 20) { ++Shots; bAimed = false; } return; }
		const FVector R(-Best->Dir.Y, Best->Dir.X, 0); if (!Who.IsValid()) { Who = Best->Vehicle; Next = Time + 0.7f; } Film(Best->Pos + Best->Dir * 330 - R * 330 + FVector(0, 0, 150), Best->Pos + FVector(0, 0, 95)); if (Time > Next + 0.6f) { Shot(TEXT("driver")); ++Shots; bAimed = false; Next = Time + 1.5f; } return;
	}
	if (Time > Next) { Check(Traffic->NumMoving() > 20, TEXT("cars in the town")); Finish(); }
}
