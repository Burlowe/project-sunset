#include "QA/VehicleTests.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficDriver.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/DirectionalLight.h"
#include "Engine/OverlapResult.h"
#include "Components/LightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Vehicles/SunsetBreakable.h"
#include "Vehicles/SunsetVehicle.h"
#include "Vehicles/SunsetVehicleFx.h"
#include "Vehicles/SunsetVehicleManager.h"
#include "World/SunsetSky.h"

ASunsetVehicle* USunsetVehicleTest::Car(FName Model, const FVector& At, float Yaw, ESunsetVehicleMode Mode)
{
	ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), Model, FTransform(FRotator(0, Yaw, 0), At), Mode); Check(V != nullptr, FString::Printf(TEXT("%s spawned"), *Model.ToString())); return V;
}
AActor* USunsetVehicleTest::Floor(const FVector& Centre, const FVector2D& Size)
{
	FActorSpawnParameters P; P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; AStaticMeshActor* A = GetWorld()->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(FRotator::ZeroRotator, Centre - FVector(0, 0, 50), FVector(Size.X, Size.Y, 1)));
	A->SetMobility(EComponentMobility::Movable); A->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube"))); A->FinishSpawning(FTransform(FRotator::ZeroRotator, Centre - FVector(0, 0, 50), FVector(Size.X, Size.Y, 1))); A->GetStaticMeshComponent()->SetCollisionObjectType(ECC_WorldStatic); return A;
}
float USunsetVehicleTest::Kmh(const ASunsetVehicle* V) { return float(V->GetVelocity().Size()) * .036f; }
float USunsetVehicleTest::Cruise(const ASunsetVehicle* V, float Want) { return FMath::Clamp((Want - V->GetSpeedKmh()) * .12f + .12f, -.3f, 1.f); }
float USunsetVehicleTest::LeanDeg(const ASunsetVehicle* V) { return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(V->GetActorUpVector().Z), -1.f, 1.f))); }

// ------------------------------------------------------------------------------------------------ speed

void USunsetTest_VehicleSpeed::Begin()
{
	Floor(FVector(400000, 250000, 0), FVector2D(9000, 260)); int32 I = 0;
	for (const auto& S : ASunsetVehicle::Catalog()) { FRun R; R.Id = S.Key; R.V = Car(S.Key, FVector(-40000, 240000 + 1800 * I++, 0), 0); Runs.Add(R); }
}
void USunsetTest_VehicleSpeed::Step(float Dt, float T)
{
	bool bAll = true; if (T < 1) return; const float t = T - 1;
	for (FRun& R : Runs)
	{
		if (!R.V) continue; const float K = R.V->GetSpeedKmh(); if (R.Phase < 2) bAll = false;
		if (R.Phase == 0)
		{
			R.V->SetDriveInput(1, 0, false); if (!R.T50 && K >= 50) R.T50 = t; if (!R.T100 && K >= 100) R.T100 = t; if (K > R.Top + .15f) { R.Top = K; R.TopSince = t; }
			if (t - R.TopSince > 2.5f || t > 110) { R.Phase = 1; UE_LOG(LogSunset, Display, TEXT("%s top %.1f at %.0f s, gear %d rpm %.2f"), *R.Id.ToString(), R.Top, t, R.V->GetGear(), R.V->GetRpm01()); }
		}
		else if (R.Phase == 1) { R.V->SetDriveInput(K > 1 ? -1 : 0, 0, false); if (!R.BrakeFrom && K <= 100) { R.BrakeFrom = K; R.Mark = R.V->GetActorLocation(); } if (K < 1) { R.BrakeDist = float(FVector::Dist(R.Mark, R.V->GetActorLocation())) * .01f; R.Phase = 2; } }
		else R.V->SetDriveInput(0, 0, false);
	}
	if (!bAll) return;
	for (FRun& R : Runs) if (R.V)
	{
		const auto& U = R.V->GetTuning(); Note(R.Id.ToString(), FString::Printf(TEXT("0-50 %.2f s, 0-100 %.2f s (sheet %.1f), top %.0f km/h (sheet %.0f), 100-0 in %.1f m"), R.T50, R.T100, U.Zero100, R.Top, U.TopKmh, R.BrakeDist));
		Check(FMath::Abs(R.T100 - U.Zero100) < U.Zero100 * .12f, FString::Printf(TEXT("%s 0-100 km/h %.2f s, data sheet %.1f s"), *R.Id.ToString(), R.T100, U.Zero100)); Check(FMath::Abs(R.Top - U.TopKmh) < U.TopKmh * .04f, FString::Printf(TEXT("%s top speed %.0f km/h, data sheet %.0f"), *R.Id.ToString(), R.Top, U.TopKmh));
		Check(R.BrakeDist > 22 && R.BrakeDist < 48, FString::Printf(TEXT("%s brakes from 100 km/h in %.1f m"), *R.Id.ToString(), R.BrakeDist)); Check(FMath::Abs(R.V->GetActorLocation().Y - 240000 - 1800 * Runs.IndexOfByPredicate([&](const FRun& X) { return X.V == R.V; })) < 500, FString::Printf(TEXT("%s ran straight (off by %.1f m)"), *R.Id.ToString(), FMath::Abs(R.V->GetActorLocation().Y - 240000 - 1800 * Runs.IndexOfByPredicate([&](const FRun& X) { return X.V == R.V; })) * .01));
	}
	Finish();
}

// ------------------------------------------------------------------------------------------------ handling

void USunsetTest_VehicleHandling::Clear() { for (ASunsetVehicle* X : V) if (IsValid(X)) X->Destroy(); V.Reset(); A.Reset(); B.Reset(); Crashes = 0; Hardest = 0; Crimes.Reset(); }

void USunsetTest_VehicleHandling::Begin()
{
	Floor(FVector(0, 400000, 0), FVector2D(3000, 1500)); USunsetEvents* E = USunsetEvents::Get(this);
	E->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle*, AActor*, float K) { ++Crashes; Hardest = FMath::Max(Hardest, K); }); E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime C, const FVector&, APawn*, AActor*) { Crimes.Add(C); });

	for (const float Speed : { 60.f, 110.f }) Scenes.Add({ Speed < 100 ? TEXT("corner60") : TEXT("corner110"), [this] { int32 I = 0; for (const auto& S : ASunsetVehicle::Catalog()) { V.Add(Car(S.Key, FVector(-120000 + 34000 * I++, 400000, 0), 90)); A.Add(0); B.Add(0); } },
		[this, Speed](float Dt, float T)
		{
			const float Turn = Speed < 100 ? 8.f : 14.f; const bool bEnd = T > Turn + 7;
			for (int32 I = 0; I < V.Num(); ++I)
			{
				ASunsetVehicle* X = V[I]; X->SetDriveInput(Cruise(X, Speed), T > Turn ? 1 : 0, false); if (T > Turn + 1.5f && T < Turn + 6.5f) { A[I] = FMath::Max(A[I], LeanDeg(X)); B[I] = FMath::Max(B[I], FMath::Abs(X->GetState().BodySlip)); }
				if (bEnd) { const float Yr = float(CastChecked<UPrimitiveComponent>(X->GetRootComponent())->GetPhysicsAngularVelocityInRadians().Z), Lat = Yr * float(X->GetVelocity().Size()) * .01f / 9.81f; Check(LeanDeg(X) < 12 && A[I] < 14, FString::Printf(TEXT("%s full lock at %.0f km/h: %.2f g, %.0f km/h, lean %.1f deg, tail out at most %.0f deg, radius %.0f m"), *X->GetSpec().Id.ToString(), Speed, Lat, Kmh(X), A[I], B[I], X->GetVelocity().Size() * .01 / FMath::Max(.01f, FMath::Abs(Yr)))); Check(Lat > .5f, FString::Printf(TEXT("%s really corners"), *X->GetSpec().Id.ToString())); }
			}
			return bEnd;
		} });

	Scenes.Add({ TEXT("handbrake"), [this] { int32 I = 0; for (const auto& S : ASunsetVehicle::Catalog()) { V.Add(Car(S.Key, FVector(-120000 + 34000 * I++, 400000, 0), 90)); A.Add(0); B.Add(0); } },
		[this](float Dt, float T)
		{
			const float H = 7; for (int32 I = 0; I < V.Num(); ++I) { ASunsetVehicle* X = V[I]; if (T < H) X->SetDriveInput(Cruise(X, 70), 0, false); else if (T < H + .9f) X->SetDriveInput(0, 1, true); else if (T < H + 1.9f) X->SetDriveInput(1, 1, false); else X->SetDriveInput(.6f, 0, false); if (T < H) A[I] = float(X->GetActorRotation().Yaw); B[I] = FMath::Max(B[I], FMath::Abs(X->GetState().BodySlip)); }
			if (T > H + 1.9f && T - Dt <= H + 1.9f) for (int32 I = 0; I < V.Num(); ++I) { const float D = FMath::Abs(FMath::FindDeltaAngleDegrees(A[I], float(V[I]->GetActorRotation().Yaw))); Check(D > 70, FString::Printf(TEXT("%s handbrake turn: %.0f deg in 1.9 s, %.0f km/h left, tail out %.0f deg"), *V[I]->GetSpec().Id.ToString(), D, Kmh(V[I]), B[I])); }
			if (T > H + 5) for (ASunsetVehicle* X : V) Check(LeanDeg(X) < 6 && FMath::Abs(X->GetState().BodySlip) < 8, FString::Printf(TEXT("%s runs straight again after the slide (%.0f km/h, slip %.0f deg)"), *X->GetSpec().Id.ToString(), Kmh(X), X->GetState().BodySlip)); return T > H + 5;
		} });

	Scenes.Add({ TEXT("drift"), [this] { V.Add(Car(TEXT("strix"), FVector(0, 380000, 0), 90)); A.Add(0); B.Add(0); },
		[this](float Dt, float T) { ASunsetVehicle* X = V[0]; if (T < 6) X->SetDriveInput(Cruise(X, 85), 0, false); else if (T < 6.5f) X->SetDriveInput(.3f, 1, true); else X->SetDriveInput(1, 1, false); if (T > 7 && T < 11) { if (FMath::Abs(X->GetState().BodySlip) > 12) A[0] += Dt; B[0] = FMath::Max(B[0], FMath::Abs(X->GetState().BodySlip)); }
			if (T > 11) Check(A[0] > 2.5f && B[0] < 65, FString::Printf(TEXT("strix holds a power slide %.1f of 4 s, up to %.0f deg, %.0f km/h at the end"), A[0], B[0], Kmh(X))); return T > 11; } });

	Scenes.Add({ TEXT("jump"), [this] { V.Add(Car(TEXT("meridian"), FVector(900, 0, 0), 0, ESunsetVehicleMode::Kinematic)); V[0]->MoveKinematic(FVector(900, 0, 0), FRotator::ZeroRotator, FVector(2500, 0, 0), 0, false); V[0]->SetMode(ESunsetVehicleMode::Physics); A.Init(0, 3); },
		[this](float Dt, float T) { ASunsetVehicle* X = V[0]; X->SetDriveInput(X->GetActorLocation().X < 3600 ? Cruise(X, 90) : 0, 0, false); A[0] = FMath::Max(A[0], X->GetState().AirTime); A[1] = FMath::Max(A[1], float(X->GetActorLocation().Z)); if (X->GetState().AirTime > .2f) A[2] = LeanDeg(X);
			if (T > 8) Check(A[0] > .45f && LeanDeg(X) < 5 && X->GetHealth01() > .9f, FString::Printf(TEXT("ramp jump: %.2f s in the air, %.1f m high, lands upright (%.0f deg), health %.2f"), A[0], A[1] * .01f, LeanDeg(X), X->GetHealth01())); return T > 8; } });

	Scenes.Add({ TEXT("bumps"), [this] { V.Add(Car(TEXT("meridian"), FVector(-11000, 3120, 0), 0)); V.Add(Car(TEXT("strix"), FVector(-11000, 3480, 0), 0)); A.Init(0, 2); },
		[this](float Dt, float T) { for (int32 I = 0; I < 2; ++I) { V[I]->SetDriveInput(Cruise(V[I], 55), 0, false); A[I] = FMath::Max(A[I], LeanDeg(V[I])); } if (T > 12) for (int32 I = 0; I < 2; ++I) Check(A[I] < 14 && V[I]->GetHealth01() > .97f && Kmh(V[I]) > 40, FString::Printf(TEXT("%s over 12 cm bumps at 55 km/h: tilt %.1f deg, health %.2f, %.0f km/h"), *V[I]->GetSpec().Id.ToString(), A[I], V[I]->GetHealth01(), Kmh(V[I]))); return T > 12; } });

	Scenes.Add({ TEXT("wall"), [this] { V.Add(Car(TEXT("meridian"), FVector(1950, -3000, 0), 90)); V.Add(Car(TEXT("meridian"), FVector(-2250, -300, 0), 90)); A.Init(0, 4); },
		[this](float Dt, float T) { for (int32 I = 0; I < 2; ++I) { if (!V[I]->NumDents()) A[I] = FMath::Max(A[I], Kmh(V[I])); V[I]->SetDriveInput(V[I]->NumDents() ? 0 : Cruise(V[I], I ? 40 : 90), 0, false); } 
			if (T > 13) { Check(V[0]->GetHealth01() < .9f && V[0]->GetHealth01() > .3f && V[0]->NumDents() > 0, FString::Printf(TEXT("into the wall at %.0f km/h: health %.2f, %d dents, hardest hit %.0f km/h, %d crash reports"), A[0], V[0]->GetHealth01(), V[0]->NumDents(), Hardest, Crashes)); Check(V[1]->GetHealth01() > V[0]->GetHealth01() + .05f, FString::Printf(TEXT("at %.0f km/h less: health %.2f"), A[1], V[1]->GetHealth01())); Check(V[0]->GetActorLocation().Y < 5950, TEXT("the wall held")); V[0]->Repair(); Check(V[0]->GetHealth01() == 1 && !V[0]->NumDents(), TEXT("repair clears it")); } return T > 13; } });

	Scenes.Add({ TEXT("fastwall"), [this] { V.Add(Car(TEXT("strix"), FVector(-2250, -38000, 0), 90)); A.Init(0, 1); },
		[this](float Dt, float T) { if (!V[0]->NumDents()) A[0] = FMath::Max(A[0], Kmh(V[0])); V[0]->SetDriveInput(V[0]->NumDents() ? 0 : 1, 0, false); if (T > 13) Check(V[0]->GetActorLocation().Y < 6000 && V[0]->GetHealth01() < .5f && V[0]->GetActorLocation().Z > -50, FString::Printf(TEXT("strix into the wall at %.0f km/h: health %.2f, does not pass through"), A[0], V[0]->GetHealth01())); return T > 13; } });

	Scenes.Add({ TEXT("traffic"), [this] { V.Add(Car(TEXT("taxi"), FVector(-20000, 390000, 0), 0, ESunsetVehicleMode::Kinematic)); V.Add(Car(TEXT("pico"), FVector(20000, 395000, 0), 0, ESunsetVehicleMode::Parked)); V.Add(Car(TEXT("strix"), FVector(12000, 395040, 0), 0)); A.Init(0, 4); P0 = FVector(-20000, 390000, 0); },
		[this](float Dt, float T)
		{
			if (T < 3) { P0.X += 1500 * Dt; V[0]->MoveKinematic(P0, FRotator::ZeroRotator, FVector(1500, 0, 0), 0, false); A[0] = V[0]->GetState().Wheel[0].Spin; }
			else if (!A[1]) { A[1] = 1; V[0]->SetMode(ESunsetVehicleMode::Physics); A[2] = Kmh(V[0]); } else if (T < 3.3f) A[3] = Kmh(V[0]);
			V[2]->SetDriveInput(V[2]->NumDents() ? -.2f : Cruise(V[2], 60), 0, false); V[0]->SetDriveInput(.2f, 0, false);
			if (T > 8) { Check(FMath::Abs(A[2] - 54) < 2 && A[3] > 48, FString::Printf(TEXT("kinematic 54 km/h -> physics %.1f km/h, after 0.3 s %.1f km/h"), A[2], A[3])); Check(FMath::Abs(V[0]->GetActorLocation().Z) < 6 && LeanDeg(V[0]) < 2, TEXT("the taken over car stays on the road")); Check(FMath::Abs(V[1]->GetActorLocation().X - 20000) > 150 && V[1]->GetHealth01() < 1 && V[2]->GetHealth01() < 1, FString::Printf(TEXT("a parked car is pushed %.1f m by a 60 km/h hit, health %.2f, the other %.2f"), FMath::Abs(V[1]->GetActorLocation().X - 20000) * .01, V[1]->GetHealth01(), V[2]->GetHealth01())); }
			return T > 8;
		} });

	Scenes.Add({ TEXT("people"), [this] { V.Add(Car(TEXT("meridian"), FVector(-6000, 385000, 0), 0)); ASunsetCharacter* Me = ASunsetCharacter::Get(this); V[0]->SetDriver(Me); FActorSpawnParameters P; P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; Thing = GetWorld()->SpawnActor<ASunsetCharacter>(FVector(0, 385000, 95), FRotator::ZeroRotator, P);
			ASunsetBreakable::Spawn(GetWorld(), LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder")), FTransform(FRotator::ZeroRotator, FVector(2500, 385030, 50), FVector(.5, .5, 1)), 30, TEXT("bin")); A.Init(0, 3); },
		[this](float Dt, float T)
		{
			V[0]->SetDriveInput(V[0]->GetActorLocation().X < 4500 ? Cruise(V[0], 65) : -1, 0, false); if (V[0]->GetActorLocation().X < 1500) A[0] = Kmh(V[0]); else if (V[0]->GetActorLocation().X < 3500) A[1] = Kmh(V[0]);
			if (T > 9) { const ISunsetDamageable* D = Cast<ISunsetDamageable>(Thing.Get()); Check(D && D->IsDead(), FString::Printf(TEXT("a person hit at %.0f km/h is down"), A[0])); Check(Crimes.Contains(ESunsetCrime::KilledPedestrian), TEXT("KilledPedestrian reported")); Check(Crimes.Contains(ESunsetCrime::PropertyDamage), TEXT("bin knocked over, PropertyDamage reported")); Check(A[1] > A[0] - 9, FString::Printf(TEXT("the bin hardly slows the car (%.0f -> %.0f km/h)"), A[0], A[1])); if (Thing.IsValid()) Thing->Destroy(); }
			return T > 9;
		} });

	Scenes.Add({ TEXT("roof"), [this] { for (const FName M : { FName("ridgeback"), FName("strix") }) { ASunsetVehicle* X = Car(M, FVector(V.Num() * 2000, 385000, 0), 0); X->SetActorLocationAndRotation(FVector(V.Num() * 2000, 385000, 200), FRotator(0, 0, 178), false, nullptr, ETeleportType::TeleportPhysics); V.Add(X); } A.Init(0, 2); },
		[this](float Dt, float T) { for (int32 I = 0; I < 2; ++I) { V[I]->SetDriveInput(.4f, 0, false); if (T > 1 && !A[I] && LeanDeg(V[I]) < 15 && V[I]->GetState().Grounded == 4) A[I] = T; } if (T > 9) for (int32 I = 0; I < 2; ++I) Check(A[I] > 0, FString::Printf(TEXT("%s turns itself back onto its wheels after %.1f s"), *V[I]->GetSpec().Id.ToString(), A[I])); return T > 9; } });

	Scenes.Add({ TEXT("fire"), [this] { V.Add(Car(TEXT("meridian"), FVector(0, 380000, 0), 0)); V.Add(Car(TEXT("pico"), FVector(0, 380000 + 330, 0), 0, ESunsetVehicleMode::Parked)); V[0]->SetHealth01(.05f); A.Init(0, 1); },
		[this](float Dt, float T) { V[0]->SetDriveInput(0, 0, false); if (!A[0] && V[0]->IsWrecked()) A[0] = T; if (T > 8) { Check(A[0] > 2, FString::Printf(TEXT("burning car blows up after %.1f s"), A[0])); Check(V[1]->GetHealth01() < .97f && V[1]->GetHealth01() > 0, FString::Printf(TEXT("the car beside it is hurt: %.2f"), V[1]->GetHealth01())); Check(!V[0]->CanInteract(nullptr), TEXT("a wreck cannot be entered")); } return T > 8; } });

	Scenes.Add({ TEXT("sleep"), [this] { V.Add(Car(TEXT("meridian"), FVector(0, 380000, 0), 0)); V[0]->SetDriveInput(0, 0, false); },
		[this](float Dt, float T) { if (T > 5) { Check(V[0]->GetMode() == ESunsetVehicleMode::Parked, TEXT("a car nobody drives goes to sleep")); Check(FMath::Abs(V[0]->GetActorLocation().Z) < 3, FString::Printf(TEXT("stands at road height (%.1f cm)"), V[0]->GetActorLocation().Z)); Check(ASunsetVehicle::GetAll(GetWorld()).Num() == V.Num(), TEXT("registry counts the cars")); FTransform S; Check(V[0]->GetDoorStand(0, S) && S.GetLocation().Y < 380000 - 110, TEXT("the driver's door can be reached from the left")); } return T > 5; } });
}

void USunsetTest_VehicleHandling::Step(float Dt, float T)
{
	if (Now < 0 || Scenes[Now].Run(Dt, T - Began)) { Clear(); if (++Now >= Scenes.Num()) { Finish(); return; } UE_LOG(LogSunset, Display, TEXT("[test] --- %s"), Scenes[Now].Name); Began = T; Scenes[Now].Start(); }
}

// ------------------------------------------------------------------------------------------------ surfaces

void USunsetTest_VehicleSurfaces::Begin()
{
	Floor(FVector(0, 400000, 0), FVector2D(3000, 1500)); if (AActor* A = Floor(FVector(0, 500000, 0), FVector2D(1500, 200))) CastChecked<UPrimitiveComponent>(A->GetRootComponent())->ComponentTags.Add(TEXT("Surface.Sand"));
	Floor(FVector(3000, 400000, 15), FVector2D(6, 60)); if (USunsetSky* S = USunsetSky::Get(this)) { S->SetHour(12); S->SetWeather(ESunsetWeather::Clear, .1f); }
	for (const FName M : { FName("meridian"), FName("ridgeback"), FName("strix") }) Sand.Add(Car(M, FVector(-60000, 498000 + 1500 * Sand.Num(), 0), 0));
	int32 I = 0; for (const FName M : { FName("meridian"), FName("strix"), FName("ridgeback"), FName("pico") }) { Kerb.Add(Car(M, FVector(-1500, 398500 + 700 * I, 0), I == 3 ? 12 : 0)); Lean.Add(0); ++I; }
	Rev = Car(TEXT("meridian"), FVector(0, 380000, 0), 0); Dry = Car(TEXT("meridian"), FVector(-60000, 370000, 0), 0); Show = Car(TEXT("police"), FVector(0, 390000, 0), 0);
}

void USunsetTest_VehicleSurfaces::BrakeRun(ASunsetVehicle* V, int32 I)
{
	const float K = V->GetSpeedKmh(); if (Phase[I] == 0) { V->SetDriveInput(1, 0, false); if (K > 101) Phase[I] = 1; } else { V->SetDriveInput(K > 1 ? -1 : 0, 0, false); if (Phase[I] == 1 && K <= 100) { Mark[I] = V->GetActorLocation(); Phase[I] = 2; } if (Phase[I] == 2 && K < 1) { Stop[I] = float(FVector::Dist(Mark[I], V->GetActorLocation())) * .01f; Phase[I] = 3; } }
}

void USunsetTest_VehicleSurfaces::Step(float Dt, float T)
{
	if (T < 12) for (ASunsetVehicle* X : Sand) X->SetDriveInput(1, 0, false);
	for (int32 I = 0; I < Kerb.Num(); ++I) { Kerb[I]->SetDriveInput(T < 9 ? Cruise(Kerb[I], 38) : -.5f, 0, false); if (T > 1) Lean[I] = FMath::Max(Lean[I], LeanDeg(Kerb[I])); }
	Rev->SetDriveInput(T < 8 ? -1 : 1, 0, false); if (T < 8) { Back = Rev->GetSpeedKmh(); BackGear = Rev->GetGear(); } if (!Wet) BrakeRun(Dry, 0);
	if (T < 1) { Show->SetDriver(ASunsetCharacter::Get(this)); Show->SetDoor(0, 1); Show->SetHeadlights(true); Show->SetSiren(true); Show->SetHorn(true); }
	else if (T < 1.5f && !Reach) for (UActorComponent* C : Show->GetComponents()) if (C->GetName().Contains(TEXT("Door_FL"))) { const USceneComponent* S = CastChecked<USceneComponent>(C); Reach = float(Show->GetActorTransform().InverseTransformPosition(S->GetComponentTransform().TransformPosition(FVector(-90, 0, 0))).Y); }
	if (T > 12 && !bTold)
	{
		bTold = true; Check(Kmh(Sand[1]) > Kmh(Sand[0]) + 8 && Kmh(Sand[0]) > 25, FString::Printf(TEXT("12 s flat out on sand: sedan %.0f, SUV %.0f, sports car %.0f km/h"), Kmh(Sand[0]), Kmh(Sand[1]), Kmh(Sand[2])));
		for (int32 I = 0; I < Kerb.Num(); ++I) Check(Kerb[I]->GetActorLocation().X > 3500 && Kerb[I]->GetHealth01() > .98f && Lean[I] < 16, FString::Printf(TEXT("%s takes a 15 cm kerb at 38 km/h: tilt %.1f deg, health %.2f"), *Kerb[I]->GetSpec().Id.ToString(), Lean[I], Kerb[I]->GetHealth01()));
		Check(Back < -36 && Back > -46 && BackGear == -1, FString::Printf(TEXT("reverse: %.0f km/h in gear %d"), Back, BackGear)); Check(Rev->GetSpeedKmh() > 15 && Rev->GetGear() > 0, FString::Printf(TEXT("then forwards again: %.0f km/h in gear %d"), Rev->GetSpeedKmh(), Rev->GetGear()));
		Check(Reach < -130, FString::Printf(TEXT("the open driver's door reaches %.0f cm to the left"), -Reach)); Check(Show->AreHeadlightsOn() && Show->IsSirenOn() && Show->IsHornOn() && Show->GetRpm01() > .05f, TEXT("lamps, siren, horn and engine are on")); Show->SetDoor(0, 0); Check(Show->GetPanelOpen(0) == 0, TEXT("door closed again")); Check(Show->NumSeats() == 4 && ASunsetVehicle::FindSpec(TEXT("strix")), TEXT("seats"));
		USunsetSky::Get(this)->SetWeather(ESunsetWeather::Storm, .1f);
	}
	if (T > 48 && !Wet) { Dry->Destroy(); Wet = Car(TEXT("meridian"), FVector(-60000, 370000, 0), 0); Note(TEXT("wetness"), USunsetSky::Get(this)->GetWetness()); } if (Wet) BrakeRun(Wet, 1);
	if (Phase[1] == 3 || T > 80) { Check(Stop[0] > 20 && Stop[1] > Stop[0] * 1.12f && Stop[1] < Stop[0] * 1.6f, FString::Printf(TEXT("100-0 km/h: dry %.1f m, wet %.1f m"), Stop[0], Stop[1])); Finish(); }
}

// ------------------------------------------------------------------------------------------------ frame rate

void USunsetTest_VehicleStep::Begin() { Floor(FVector(0, 400000, 0), FVector2D(3000, 1500)); V[0] = Car(TEXT("meridian"), FVector(0, 390000, 0), 0); V[1] = Car(TEXT("strix"), FVector(0, 410000, 0), 0); }
void USunsetTest_VehicleStep::Step(float Dt, float T)
{
	for (ASunsetVehicle* X : V) X->SetDriveInput(T < 5 ? 1 : T < 8 ? .4f : T < 9.5f ? -1 : T < 10.2f ? .3f : 1, T < 5 ? 0 : T < 6.5f ? .5f : T < 8 ? -.5f : T < 9.5f ? 0 : 1, T > 9.5f && T < 10.2f);
	if (T >= Next) { ++Next; for (ASunsetVehicle* X : V) { const FVector P = X->GetActorLocation(); Log += FString::Printf(TEXT("%.2f %.2f %.2f %.2f\n"), P.X * .01, P.Y * .01, Kmh(X), X->GetActorRotation().Yaw); } }
	if (T < 13.05f) return;
	const int32 Fps = FMath::RoundToInt32(1 / FApp::GetFixedDeltaTime()), Other = Fps == 30 ? 120 : 30; const FString Dir = FPaths::ProjectSavedDir() / TEXT("SunsetTests/VehicleStep_"); FFileHelper::SaveStringToFile(Log, *(Dir + FString::FromInt(Fps) + TEXT(".txt"))); FString Text; TArray<FString> La, Lb; Log.ParseIntoArrayLines(La); Check(La.Num() == 26, TEXT("recorded"));
	if (Fps != 30 && FFileHelper::LoadFileToString(Text, *(Dir + FString::FromInt(Other) + TEXT(".txt"))))
	{
		// ten seconds of hard driving must match closely; then a handbrake spin, where the moment of a key press inside a 33 ms frame already matters
		Text.ParseIntoArrayLines(Lb); float Worst[2] = {}, WorstV[2] = {}, Path[2] = {}, Spin[2] = {}; FVector2D Last[2] = { FVector2D(0, 3900), FVector2D(0, 4100) };
		for (int32 I = 0; I < FMath::Min(La.Num(), Lb.Num()); ++I)
		{
			TArray<FString> X, Y; La[I].ParseIntoArrayWS(X); Lb[I].ParseIntoArrayWS(Y); const FVector2D P(FCString::Atof(*X[0]), FCString::Atof(*X[1])), Q(FCString::Atof(*Y[0]), FCString::Atof(*Y[1])); const int32 C = I & 1; const float D = float((P - Q).Size()); if (I / 2 >= 10) { Spin[C] = FMath::Max(Spin[C], D); continue; }
			Worst[C] = FMath::Max(Worst[C], D); WorstV[C] = FMath::Max(WorstV[C], FMath::Abs(FCString::Atof(*X[2]) - FCString::Atof(*Y[2]))); Path[C] += float((P - Last[C]).Size()); Last[C] = P;
		}
		for (int32 C = 0; C < 2; ++C) Check(Worst[C] < Path[C] * .008f && WorstV[C] < 3 && Spin[C] < 6, FString::Printf(TEXT("%s: same drive at %d and %d fps, at most %.2f m apart on %.0f m and %.1f km/h; after a handbrake spin %.1f m"), C ? TEXT("strix") : TEXT("meridian"), Fps, Other, Worst[C], Path[C], WorstV[C], Spin[C]));
	}
	Finish();
}

// ------------------------------------------------------------------------------------------------ pictures

void USunsetTest_VehicleShots::Look(const FVector& From, const FVector& At, float Fov) { Cam->SetActorLocationAndRotation(From, (At - From).Rotation()); Cam->GetCameraComponent()->SetFieldOfView(Fov); }

void USunsetTest_VehicleShots::Begin()
{
	Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Cam); if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->SetActorLocation(FVector(0, -39000, 200));
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It) CastChecked<ULightComponent>(It->GetLightComponent())->SetIntensity(110000);	// real units, as the game's sky has them
	const FVector O(-9000, -9000, 0); auto Follow = [this](const FVector& Off, float Fov = 50) { const FVector P = V[0]->GetActorLocation(); Look(P + FRotator(0, V[0]->GetVelocity().Size() > 100 ? V[0]->GetVelocity().Rotation().Yaw : V[0]->GetActorRotation().Yaw, 0).RotateVector(Off), P + FVector(0, 0, 65), Fov); };
	auto Models = [this, O] { int32 I = 0; for (const auto& S : ASunsetVehicle::Catalog()) { V.Add(Car(S.Key, O + FVector(-900.f * (I / 4), 420.f * (I % 4), 0), 25, ESunsetVehicleMode::Parked)); ++I; } };
	Scenes.Add({ TEXT("models"), Models, [this, O](float) { Look(O + FVector(1150, -250, 330), O + FVector(-350, 600, 40), 60); }, 14, 14.5f });
	Scenes.Add({ TEXT("front"), [this, O] { V.Add(Car(TEXT("meridian"), O, 0)); V[0]->SetPaint(FLinearColor(.02f, .10f, .25f)); }, [this, O](float) { V[0]->SetDriveInput(0, .8f, false); Look(O + FVector(520, -390, 150), O + FVector(20, 0, 60), 48); }, 2, 2.5f });
	Scenes.Add({ TEXT("doors"), [this, O] { V.Add(Car(TEXT("meridian"), O, 0)); V[0]->SetDriver(ASunsetCharacter::Get(this)); V[0]->SetHeadlights(true); V[0]->SetTurnSignal(2); }, [this, O](float) { V[0]->SetDriveInput(0, 0, true); for (int32 I = 0; I < 4; ++I) V[0]->SetDoor(I, 1); Look(O + FVector(-480, -470, 210), O + FVector(0, 0, 60), 50); }, 2.2f, 2.8f });
	Scenes.Add({ TEXT("drive"), [this, O] { V.Add(Car(TEXT("strix"), O + FVector(-12000, 0, 0), 0)); }, [this, Follow](float t) { V[0]->SetDriveInput(1, FMath::Clamp(FMath::Sin(t * .9f) * .5f, -1.f, 1.f), false); Follow(FVector(-560, -160, 170)); }, 6, 6.4f });
	Scenes.Add({ TEXT("brake"), [this, O] { V.Add(Car(TEXT("police"), O + FVector(-14000, 0, 0), 0)); V[0]->SetSiren(true); }, [this, Follow](float t) { V[0]->SetDriveInput(t < 5.5f ? 1 : -1, 0, false); Follow(FVector(-520, -260, 150)); }, 6.15f, 6.6f });
	Scenes.Add({ TEXT("drift"), [this, O] { V.Add(Car(TEXT("strix"), O + FVector(-8000, 0, 0), 0)); }, [this](float t) { V[0]->SetDriveInput(t < 4.0f ? Cruise(V[0], 80) : 1, t < 4 ? 0 : 1, t > 4 && t < 4.5f); const FVector P = V[0]->GetActorLocation(); Look(P + FVector(420, -640, 240), P + FVector(0, 0, 40), 55); }, 6.6f, 7.1f });
	Scenes.Add({ TEXT("crash_front"), [this] { V.Add(Car(TEXT("meridian"), FVector(1950, -1500, 0), 90)); V[0]->SetPaint(FLinearColor(.45f, .02f, .015f)); }, [this](float t) { V[0]->SetDriveInput(V[0]->NumDents() ? 0 : 1, 0, false); const FVector P = V[0]->GetActorLocation(); Look(P + FVector(-560, 60, 210), P + FVector(0, 60, 60), 55); }, 7.5f, 7.8f });
	Scenes.Add({ TEXT("crash_near"), [this, O] { V.Add(Car(TEXT("meridian"), O, 0)); V[0]->SetPaint(FLinearColor(.7f, .7f, .68f)); }, [this, O](float t) { V[0]->SetDriveInput(0, 0, false); if (t > .5f && !V[0]->NumDents()) { V[0]->Crash(FVector(-15, 3, 0), FVector(15, 0, 0), nullptr, V[0]->GetActorTransform().TransformPosition(FVector(230, -50, 60))); V[0]->Crash(FVector(-1, 10, 0), FVector(0, -10, 0), nullptr, V[0]->GetActorTransform().TransformPosition(FVector(20, -92, 65))); } Look(O + FVector(470, -400, 190), O + FVector(60, 0, 50), 48); }, 3.5f, 3.9f });
	Scenes.Add({ TEXT("fire"), [this, O] { V.Add(Car(TEXT("ridgeback"), O, 0)); V[0]->SetHealth01(.06f); }, [this, O](float t) { V[0]->SetDriveInput(0, 0, false); if (t > 4) V[0]->SetHealth01(0); Look(O + FVector(900, -800, 330), O + FVector(0, 0, 130), 55); }, 4.35f, 4.8f });
	Scenes.Add({ TEXT("night"), [this, O] { if (USunsetSky* S = USunsetSky::Get(this)) S->SetHour(22); for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->GetClass()->GetName().Contains(TEXT("DirectionalLight")) || It->GetClass()->GetName().Contains(TEXT("SkyLight"))) if (USceneComponent* C = It->GetRootComponent()) C->SetVisibility(false, true); V.Add(Car(TEXT("police"), O, 0)); V.Add(Car(TEXT("meridian"), O + FVector(900, 420, 0), 180)); for (ASunsetVehicle* X : V) { X->SetDriver(GetWorld()->SpawnActor<APawn>(FVector(0, 0, -5000), FRotator::ZeroRotator)); X->SetHeadlights(true); } V[0]->SetSiren(true); V[1]->SetTurnSignal(-1); }, [this, O](float) { for (ASunsetVehicle* X : V) X->SetDriveInput(0, 0, false); Look(O + FVector(-650, -430, 230), O + FVector(300, 120, 50), 58); }, 4, 4.5f });
	Scenes.Add({ TEXT("inside"), [this, O] { V.Add(Car(TEXT("strix"), O + FVector(-9000, 0, 0), 0)); }, [this](float t) { V[0]->SetDriveInput(.5f, .6f, false); const FTransform T = V[0]->GetActorTransform(); Look(T.TransformPosition(V[0]->GetDriverEye()), T.TransformPosition(V[0]->GetDriverEye() + FVector(100, 0, -14)), 75); }, 3, 3.4f });
}

void USunsetTest_VehicleShots::Step(float Dt, float T)
{
	if (Now < 0 || T - Began > Scenes[Now].End) { for (ASunsetVehicle* X : V) if (IsValid(X)) X->Destroy(); V.Reset(); bShot = false; if (++Now >= Scenes.Num()) { Check(true, TEXT("pictures taken")); Finish(); return; } Began = T; Scenes[Now].Start(); }
	Scenes[Now].Run(T - Began); if (!bShot && T - Began > Scenes[Now].Shoot) { bShot = true; Shot(Scenes[Now].Name); }
}

// ------------------------------------------------------------------------------------------------ town

void USunsetTest_VehicleCity::Begin()
{
	const USunsetCity* City = USunsetCity::Get(this); Check(City && City->Lanes.Num() > 10, TEXT("lanes")); if (!City || City->Lanes.IsEmpty()) { Finish(); return; }
	const TPair<FName, float> Models[] = { { TEXT("meridian"), 1.f }, { TEXT("strix"), 1.7f }, { TEXT("ridgeback"), 1.25f }, { TEXT("hauler"), .9f }, { TEXT("meridian"), 1.05f }, { TEXT("strix"), 1.5f } }; int32 From = 0;	// the last two press keys: all or nothing
	for (const auto& M : Models) { while (From < City->Lanes.Num() && (City->Lanes[From].bJunction || City->Lanes[From].Length < 6000)) ++From; if (!City->Lanes.IsValidIndex(From)) break; FTrip R; R.Lane = From; R.Dist = 1000; R.Pace = M.Value; FVector Dir; const FVector P = City->Lanes[From].At(R.Dist, &Dir); R.V = Car(M.Key, P + FVector(0, 0, 4), float(Dir.Rotation().Yaw)); R.Last = P; R.bKeys = Trips.Num() > 3; Trips.Add(R); From += 17; }
	USunsetEvents::Get(this)->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* X, AActor* Other, float K) 
	{
		if (Cast<ASunsetBreakable>(Other)) { UE_LOG(LogSunset, Display, TEXT("%s knocks something over beside the lane at %s"), *X->GetSpec().Id.ToString(), *X->GetActorLocation().ToString()); return; }		// gives way, does not stop anybody
		for (FTrip& R : Trips) if (R.V == X)
		{
			++R.Crashes; FString What = GetNameSafe(Other); TArray<FOverlapResult> Near; TSet<FString> Names;	// the town is built of instances: name the meshes that touch the car
			GetWorld()->OverlapMultiByObjectType(Near, X->GetActorLocation() + FVector(0, 0, 85), X->GetActorQuat(), FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_WorldStatic) | ECC_TO_BITFIELD(ECC_WorldDynamic)), FCollisionShape::MakeBox(X->GetExtent() * FVector(1, 1, 0) + FVector(30, 30, 55)));
			for (const FOverlapResult& O : Near) if (const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(O.GetComponent()); C && C->GetStaticMesh()) Names.Add(C->GetStaticMesh()->GetName()); for (const FString& N : Names) What += TEXT(" ") + N;
			UE_LOG(LogSunset, Display, TEXT("%s hits %s at %.0f km/h, %s"), *X->GetSpec().Id.ToString(), *What, K, *X->GetActorLocation().ToString());
		}
	});
	if (USunsetTraffic* Tr = USunsetTraffic::Get(this)) { Tr->Density = 0; Tr->ClearArea(FVector::ZeroVector, 1e6f); }	// this is about the streets, not about other drivers
	Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Cam);
}

void USunsetTest_VehicleCity::Step(float Dt, float T)
{
	const USunsetCity* City = USunsetCity::Get(this);
	for (FTrip& R : Trips)
	{
		const FVector P = R.V->GetActorLocation(); const FSunsetLane* L = &City->Lanes[R.Lane]; float Side = 0; R.Dist = L->Project(P, &Side); if (R.Dist > L->Length - 60 && L->Next.Num()) { R.Lane = L->Next[(R.Turns++ * 7 + R.Lane) % L->Next.Num()]; L = &City->Lanes[R.Lane]; R.Dist = L->Project(P, &Side); }
		auto Ahead = [&](float D, FVector* Dir) { const FSunsetLane* A = L; float S = R.Dist + D; int32 Id = R.Lane, N = R.Turns; while (S > A->Length && A->Next.Num()) { S -= A->Length; Id = A->Next[(N++ * 7 + Id) % A->Next.Num()]; A = &City->Lanes[Id]; } return A->At(FMath::Min(S, A->Length), Dir); };
		const float V = FMath::Max(0.f, R.V->GetSpeedKmh() / 3.6f); FVector D0, D1; const FVector Aim = Ahead(350 + V * 38, nullptr), To = R.V->GetActorTransform().InverseTransformPosition(Aim); float Want = 200;
		for (float S = 0; S < 1500 + V * V * 9; S += 350) { Ahead(S, &D0); Ahead(S + 500, &D1); const float Bend = FMath::Acos(FMath::Clamp(float(D0 | D1), -1.f, 1.f)) / 5.f, Vc = FMath::Sqrt(5.0f * FMath::Min(1.35f, R.Pace) / FMath::Max(Bend, .002f)); Want = FMath::Min(Want, FMath::Sqrt(Vc * Vc + 2 * 4.5f * S * .01f) * 3.6f); }
		Want = FMath::Min(Want, L->SpeedLimit * R.Pace); const float K = V * 3.6f, Curve = 2 * float(To.Y) / FMath::Max(1.f, float(To.SizeSquared2D())) * 100, Angle = FMath::RadiansToDegrees(FMath::Atan(Curve * R.V->GetTuning().Wheelbase)), Lim = FMath::Min(38.f, FMath::RadiansToDegrees(FMath::Atan(R.V->GetTuning().Wheelbase * 11 / FMath::Max(1.f, V * V))) + 6.5f);
		if (R.bKeys) { const float A = Angle / Lim; R.V->SetDriveInput(Want - K > 2 ? 1.f : Want - K < -7 ? -1.f : 0.f, FMath::Abs(A) > .30f ? FMath::Sign(A) : 0.f, false); }
		else R.V->SetDriveInput(FMath::Clamp((Want - K) * .14f + .08f, -1.f, 1.f), FMath::Clamp(Angle / Lim, -1.f, 1.f), false);
		R.Way += float(FVector::Dist2D(P, R.Last)); R.Last = P; if (T > 2) { if (!L->bJunction) R.Off = FMath::Max(R.Off, FMath::Abs(Side)); R.Air = FMath::Max(R.Air, R.V->GetState().AirTime); R.Lean = FMath::Max(R.Lean, LeanDeg(R.V)); if (K < 3) R.Slow += Dt; }
	}
	if (Trips.Num() > 1) { const FTransform X = Trips[1].V->GetActorTransform(); const FVector From = X.TransformPosition(FVector(-650, -120, 230)); Cam->SetActorLocationAndRotation(From, (X.GetLocation() + FVector(0, 0, 80) - From).Rotation()); if (T > 10 + 12 * Took && Took < 3) Shot(FString::Printf(TEXT("%d"), ++Took)); }
	if (T < 90) return;
	for (FTrip& R : Trips) Check(R.Way > 40000 && R.Crashes == 0 && R.Air < .25f && R.Lean < 14 && R.V->GetHealth01() > .99f, FString::Printf(TEXT("%s%s: %.1f km through town in 90 s (%.0f km/h on average), %d lane changes, at most %.1f m beside the lane, %d crashes, longest hop %.2f s, lean %.1f deg, stood %.0f s"), *R.V->GetSpec().Id.ToString(), R.bKeys ? TEXT(" on keys") : TEXT(""), R.Way * 1e-5f, R.Way * .036f / 90, R.Turns, R.Off * .01f, R.Crashes, R.Air, R.Lean, R.Slow)); Finish();
}

// ------------------------------------------------------------------------------------------------ load

void USunsetTest_VehicleLoad::Begin() { TArray<FName> Ids; ASunsetVehicle::Catalog().GetKeys(Ids); for (int32 I = 0; I < 60; ++I) Kin.Add(Car(Ids[I % Ids.Num()], FVector(-10000 + 1200 * (I % 10), -3000 + 600 * (I / 10), 0), 0, ESunsetVehicleMode::Kinematic)); for (int32 I = 0; I < 8; ++I) Sim.Add(Car(Ids[I % Ids.Num()], FVector(-15000, -20000 + 900 * I, 0), 0)); for (int32 I = 0; I < 40; ++I) Car(Ids[I % Ids.Num()], FVector(-10000 + 600 * I, -26000, 0), 90, ESunsetVehicleMode::Parked); }
void USunsetTest_VehicleLoad::Step(float Dt, float T)
{
	const double T0 = FPlatformTime::Seconds(); for (int32 I = 0; I < Kin.Num(); ++I) { const FVector P(-10000 + 1200 * (I % 10) + 800 * T, -3000 + 600 * (I / 10), 0); Kin[I]->MoveKinematic(P, FRotator::ZeroRotator, FVector(800, 0, 0), 3, false); } const double Move = (FPlatformTime::Seconds() - T0) * 1000; for (ASunsetVehicle* X : Sim) X->SetDriveInput(1, FMath::Sin(T) * .3f, false);
	if (T > 2) { const float Ms = USunsetVehicleManager::Get(this)->LastMs; Sum += Ms; Worst = FMath::Max(Worst, double(Ms)); MoveSum += Move; PhysSum += USunsetVehicleManager::Get(this)->PhysicsMs; ++N; }
	if (T > 8) { Note(TEXT("manager ms"), Sum / N); Note(TEXT("worst ms"), Worst); Note(TEXT("60 MoveKinematic ms"), MoveSum / N); Note(TEXT("8 cars on the physics thread ms"), PhysSum / N); Check(Sum / N + MoveSum / N < 1.6, FString::Printf(TEXT("60 traffic, 8 simulated and 40 parked cars cost %.2f ms on the game thread"), Sum / N + MoveSum / N)); Finish(); }
}

// ------------------------------------------------------------------------------------------------ things to knock over

void USunsetTest_VehicleProps::Begin()
{
	const USunsetVehicleManager* M = USunsetVehicleManager::Get(this); if (USunsetTraffic* Tr = USunsetTraffic::Get(this)) { Tr->Density = 0; Tr->ClearArea(FVector::ZeroVector, 1e6f); }
	Check(M->NumLoose() > 500, FString::Printf(TEXT("%d things in the town give way to a car"), M->NumLoose())); TSet<FString> Seen; const FCollisionObjectQueryParams Solid(ECC_TO_BITFIELD(ECC_WorldStatic) | ECC_TO_BITFIELD(ECC_WorldDynamic));
	for (const auto& Cell : M->GetLoose()) for (int32 I = 0; I < Cell.Value.Num(); ++I)
	{
		const auto& L = Cell.Value[I]; const UInstancedStaticMeshComponent* K = L.Comp.Get(); if (L.Rule < 0 || !K || !K->GetStaticMesh()) continue; const FString Name = K->GetStaticMesh()->GetName(); if (Seen.Contains(Name)) continue; const FVector P = L.At.GetLocation();
		for (int32 A = 0; A < 8; ++A)	// a free way of 8 m on level ground that leads to it
		{
			const FVector D = FRotator(0, A * 45, 0).Vector(), From = P - D * 800; FHitResult H, G; if (!GetWorld()->LineTraceSingleByObjectType(G, From + FVector(0, 0, 150), From - FVector(0, 0, 60), Solid) || FMath::Abs(G.ImpactPoint.Z - P.Z) > 22) continue;
			if (GetWorld()->SweepSingleByObjectType(H, From + FVector(0, 0, 100), P - D * 380 + FVector(0, 0, 100), D.ToOrientationQuat(), Solid, FCollisionShape::MakeBox(FVector(230, 105, 60)))) continue;
			if (GetWorld()->SweepSingleByObjectType(H, P + D * 60 + FVector(0, 0, 115), P + D * 420 + FVector(0, 0, 115), D.ToOrientationQuat(), Solid, FCollisionShape::MakeBox(FVector(20, 100, 40)))) continue;
			TArray<FOverlapResult> On; GetWorld()->OverlapMultiByObjectType(On, P - D * 190 + FVector(0, 0, 95), D.ToOrientationQuat(), Solid, FCollisionShape::MakeBox(FVector(620, 112, 68)));		// nothing else on the way, also no trunk beside the thing
			if (On.ContainsByPredicate([&](const FOverlapResult& R) { return R.GetComponent() != K || R.ItemIndex != L.Index; })) continue;
			Seen.Add(Name); Goals.Add({ Cell.Key, I, Name, P, FVector(From.X, From.Y, G.ImpactPoint.Z + 6), D }); break;
		}
	}
	Check(Goals.Num() > 10, FString::Printf(TEXT("%d kinds of things with a free way to them"), Goals.Num()));
}

int32 USunsetTest_VehicleProps::Lying() const { int32 N = 0; for (TActorIterator<ASunsetBreakable> It(GetWorld()); It; ++It) N += It->LooseItem != INDEX_NONE; return N; }

void USunsetTest_VehicleProps::Step(float Dt, float T)
{
	static const bool bPictures = USunsetTestRunner::Option(TEXT("PropShots")); constexpr float Each = 4.2f; const float S = T - Began;
	if (Back >= 0)
	{
		if (T - Back < 8 || (Lying() > 0 && T - Back < 34)) return; int32 Gone = 0; for (const auto& Cell : USunsetVehicleManager::Get(this)->GetLoose()) for (const auto& L : Cell.Value) Gone += L.bGone; Check(Lying() == 0 && Gone == 0, FString::Printf(TEXT("nobody near: everything stands in its place again (%d still lie, %d places empty)"), Lying(), Gone));
		int32 Solid = 0, Tried = 0; for (const FGoal& G : Goals) { const auto* L = USunsetVehicleManager::Get(this)->GetLoose().Find(G.Cell); const UInstancedStaticMeshComponent* C = L ? (*L)[G.Item].Comp.Get() : nullptr; if (!C || C->GetCollisionEnabled() == ECollisionEnabled::NoCollision) continue; ++Tried; TArray<FOverlapResult> At; GetWorld()->OverlapMultiByObjectType(At, (*L)[G.Item].At.TransformPosition(C->GetStaticMesh()->GetBoundingBox().GetCenter()), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(70)); Solid += At.ContainsByPredicate([&](const FOverlapResult& R) { return R.GetComponent() == C && R.ItemIndex == (*L)[G.Item].Index; }); }
		Check(Solid >= Tried * .9f, FString::Printf(TEXT("and is solid again (%d of %d)"), Solid, Tried)); Finish(); return;
	}
	if (Now >= 0 && Goals.IsValidIndex(Now))
	{
		if (S < 1.5f && V) { V->SetDriveInput(.4f, 0, false); if (S < .68f) Goals[Now].Kmh = V->GetSpeedKmh(); }
		else if (V) { V->Destroy(); V = nullptr; }
		static const float When[] = { .5f, .8f, 1.3f, 3.6f }; if (bPictures && Shots < 4 && S > When[Shots]) { ++Shots; Shot(FString::Printf(TEXT("%02d_%s_%d"), Now, *Goals[Now].Name.RightChop(3), Shots)); }
		if (S < Each) return;
		const FGoal& G = Goals[Now]; const auto* L = USunsetVehicleManager::Get(this)->GetLoose().Find(G.Cell); const bool bGone = L && L->IsValidIndex(G.Item) && (*L)[G.Item].bGone;
		Check(bGone && G.Kmh > 22, FString::Printf(TEXT("%s %s, the car still does %.0f of 45 km/h"), *G.Name, bGone ? TEXT("is knocked over") : TEXT("STANDS"), G.Kmh));
		const ASunsetBreakable* Thing = nullptr; for (TActorIterator<ASunsetBreakable> It(GetWorld()); It; ++It) if (It->LooseCell == G.Cell && It->LooseItem == G.Item) Thing = *It;
		if (bGone && Thing)
		{
			const FBox B = Thing->Mesh->Bounds.GetBox(); FHitResult H; FCollisionQueryParams Q(NAME_None, false, Thing); const FVector C = B.GetCenter(); const bool bGround = GetWorld()->LineTraceSingleByObjectType(H, C + FVector(0, 0, 20), C - FVector(0, 0, 600), FCollisionObjectQueryParams(ECC_WorldStatic), Q);
			const double Gap = bGround ? B.Min.Z - H.ImpactPoint.Z : 999, Flew = FVector::Dist2D(C, G.At); Check(Gap < 25 && Gap > -120 && Flew < 4500, FString::Printf(TEXT("%s lies on the ground: %.0f cm above it, %.1f m away, tilt %.0f"), *G.Name, Gap, Flew / 100, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Thing->GetActorUpVector().Z, -1., 1.)))));
		}
		else if (bGone) Check(false, G.Name + TEXT(" vanished")); Check(Sounds > SoundsWas, G.Name + TEXT(" is heard"));
	}
	else if (Now < 0) if (USunsetEvents* E = USunsetEvents::Get(this)) { E->OnSound.AddWeakLambda(this, [this](FName Name, const FVector&, float, AActor*) { Sounds += Name == TEXT("prop_break"); }); E->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* Who, AActor* Other, float Kmh) { if (Who == V && Kmh > 8 && !Cast<ASunsetBreakable>(Other)) { TArray<FOverlapResult> On; FString N; FCollisionQueryParams Q(NAME_None, false, V); GetWorld()->OverlapMultiByObjectType(On, V->GetActorLocation() + FVector(0, 0, 90), V->GetActorQuat(), FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeBox(V->GetExtent() + FVector(35, 20, -10)), Q); for (const FOverlapResult& R : On) if (const UPrimitiveComponent* C = R.GetComponent()) if (C->GetCollisionResponseToChannel(ECC_Vehicle) == ECR_Block) { const UStaticMeshComponent* M = Cast<UStaticMeshComponent>(C); N += TEXT(" ") + (M && M->GetStaticMesh() ? M->GetStaticMesh()->GetName() : C->GetName()); } UE_LOG(LogSunset, Display, TEXT("[test] %.1f s: crash %.0f km/h into %s, near:%s"), GetWorld()->GetTimeSeconds(), Kmh, *GetNameSafe(Other), *N.Left(200)); } }); }
	SoundsWas = Sounds; Shots = 0; const auto Taken = [this] { const auto* L = USunsetVehicleManager::Get(this)->GetLoose().Find(Goals[Now + 1].Cell); return L && (*L)[Goals[Now + 1].Item].bGone; }; while (Goals.IsValidIndex(Now + 1) && Taken()) Goals.RemoveAt(Now + 1);		// one of the things before took it along
	if (++Now >= FMath::Min(Goals.Num(), bPictures ? 16 : 45))
	{
		Note(TEXT("things lying about"), double(Lying())); Back = T; for (TActorIterator<ASunsetBreakable> It(GetWorld()); It; ++It) It->RestoreAfter = .5f;
		if (!Cam) Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->SetActorLocation(FVector(0, 0, 60000)); if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Cam); return;
	}
	if (USunsetTraffic* Tr = USunsetTraffic::Get(this)) Tr->ClearArea(FVector::ZeroVector, 1e6f);		// parked cars come back after 25 s and would stand in the way
	const FGoal& G = Goals[Now]; Began = T; V = Car(TEXT("meridian"), G.From, float(G.Dir.Rotation().Yaw), ESunsetVehicleMode::Kinematic); V->MoveKinematic(G.From, G.Dir.Rotation(), G.Dir * 1250, 0, false); V->SetMode(ESunsetVehicleMode::Physics);
	if (bPictures)
	{
		if (!Cam) { Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; } if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Cam);
		const FVector Side(-G.Dir.Y, G.Dir.X, 0), To = G.At + G.Dir * 330 + FVector(0, 0, 60); FVector At = To; FHitResult H; for (const float X : { 1.f, -1.f }) { At = To + Side * X * 800 + G.Dir * 260 + FVector(0, 0, 260); if (!GetWorld()->LineTraceSingleByObjectType(H, To + FVector(0, 0, 60), At, FCollisionObjectQueryParams(ECC_WorldStatic))) break; At = H.ImpactPoint + (To - H.ImpactPoint).GetSafeNormal() * 40; }
		Cam->SetActorLocationAndRotation(At, (To - At).Rotation()); if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->PlaceAt(G.At - G.Dir * 2500, 0);
	}
}

// ------------------------------------------------------------------------------------------------ a car that does not answer

void USunsetTest_VehicleWake::Begin() { Floor(FVector(0, -60000, 0), FVector2D(300, 200)); }
void USunsetTest_VehicleWake::Step(float Dt, float T)
{
	static const TCHAR* Names[] = { TEXT("nothing"), TEXT("parked by somebody"), TEXT("on rails that nobody moves"), TEXT("no longer simulated"), TEXT("asleep"), TEXT("forgotten by the manager"), TEXT("without a driver"), TEXT("held by the traffic driver of before"), TEXT("on a block with its wheels in the air"), TEXT("bumper to bumper with a parked car") };
	ASunsetCharacter* C = ASunsetCharacter::Get(this); ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(GetWorld()->GetFirstPlayerController()); if (!C || !PC) return; const float S = T - Began;
	if (Now >= 0 && S < 1.2f) return;
	if (Now >= 0 && !bBroken)
	{
		bBroken = true; UPrimitiveComponent* R = Cast<UPrimitiveComponent>(V->GetRootComponent());
		switch (Now)
		{
		case 1: V->SetMode(ESunsetVehicleMode::Parked); break;
		case 2: V->SetMode(ESunsetVehicleMode::Kinematic); break;
		case 3: R->SetSimulatePhysics(false); break;
		case 4: R->PutAllRigidBodiesToSleep(); break;
		case 5: USunsetVehicleManager::Get(this)->Remove(V.Get()); break;
		case 6: V->SetDriver(nullptr); break;
		case 7: USunsetTrafficDriver::Attach(V)->Stop(); break;
		default: break;
		}
		From = V->GetActorLocation(); PC->TestInput(FVector2D(0, 1), FVector2D::ZeroVector);
	}
	if (Now >= 0 && S < 6.2f) return;
	if (Now >= 0) { const double D = FVector::Dist2D(From, V->GetActorLocation()) / 100; Check(D > 8, FString::Printf(TEXT("%s: %.0f m in 5 s, %.0f km/h"), Names[Now], D, V->GetSpeedKmh())); PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); C->ExitVehicle(true); V->Destroy(); if (Other) Other->Destroy(); Other = nullptr; }
	if (++Now >= UE_ARRAY_COUNT(Names)) { Finish(); return; }
	Began = T; bBroken = false; const FVector P(-12000, -66000 + Now * 1100, 0); if (Now == 8) Floor(P + FVector(0, 0, 55), FVector2D(1.2, 1));
	V = Car(TEXT("ridgeback"), P + FVector(0, 0, Now == 8 ? 40 : 10), 0, ESunsetVehicleMode::Parked); V->bPlayerOwned = V->bKeep = true; if (Now == 9) Other = Car(TEXT("pico"), P + FVector(V->GetExtent().X + 189.5, 0, 0), 0, ESunsetVehicleMode::Parked); C->EnterVehicle(V, true);
}
