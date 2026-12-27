#include "AI/SunsetTraffic.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTrafficDriver.h"
#include "AI/SunsetTrafficLights.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Components/PrimitiveComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

// ------------------------------------------------------------------ numbers that shape the feel (cm, seconds)
namespace Tune
{
	constexpr int32 MovingCars = 31, ParkedCars = 60;
	constexpr float SpawnNear = 9000, SpawnFar = 19000, RemoveAt = 22000;
	constexpr float ParkNear = 17000, ParkRemove = 19500, ParkSeenOk = 15500;	// parked cars may appear in view only beyond the last one
	constexpr float PeopleInCars = 5500;			// drivers are visible inside this distance
	constexpr float StepMax = 0.05f;
	constexpr float ThinkEvery = 0.045f, ThinkAlways = 3000;	// a driver looks at the road about 20 times a second; near the player in every frame
	constexpr uint32 ParkedLook = 8;				// frames between two looks at the cars that only stand
	constexpr float LookTime = 3.5f;				// how far ahead (in time) a driver asks for the junction
	constexpr float PassSpeed = 420, SirenSpeed = 130;
	constexpr float JamAfter = 3.f, PushPace = 150.f;	// a wedged player: seconds with the pedal down, and the pace at which the others give way
	constexpr float RoadSpeedNight = 0.65f;			// share of cars late at night
	struct FModel { FName Class; float Share; };
	const FModel Mix[] = { { TEXT("sedan"), 27 }, { TEXT("hatch"), 22 }, { TEXT("suv"), 17 }, { TEXT("pickup"), 10 }, { TEXT("van"), 8 }, { TEXT("sport"), 8 }, { TEXT("taxi"), 8 } };
	// paint for a sunny beach town: many light cars, some pastel and candy colours
	struct FPaint { FColor C; float Share; };
	const FPaint Paints[] = { { FColor(236, 236, 230), 20 }, { FColor(188, 192, 196), 13 }, { FColor(58, 62, 68), 10 }, { FColor(18, 19, 22), 8 }, { FColor(222, 208, 178), 7 }, { FColor(46, 150, 160), 7 }, { FColor(120, 190, 214), 7 },
		{ FColor(232, 110, 92), 7 }, { FColor(178, 24, 28), 7 }, { FColor(24, 62, 130), 6 }, { FColor(244, 190, 60), 4 }, { FColor(150, 204, 170), 4 }, { FColor(238, 150, 170), 3 }, { FColor(226, 104, 34), 3 } };
}

static FName PickModel(FRandomStream& Rng)
{
	float Sum = 0; for (const auto& M : Tune::Mix) Sum += M.Share; float X = Rng.FRand() * Sum; FName Class = Tune::Mix[0].Class; for (const auto& M : Tune::Mix) { Class = M.Class; if ((X -= M.Share) <= 0) break; }
	TArray<FName, TInlineAllocator<8>> Fit; FName Any; for (const auto& P : ASunsetVehicle::Catalog()) { if (P.Value.Class == Class) Fit.Add(P.Key); if (!P.Value.Class.IsNone() && P.Value.Class != TEXT("police")) Any = P.Key; }
	return Fit.Num() ? Fit[Rng.RandHelper(Fit.Num())] : Any;
}
static FLinearColor PickPaint(FRandomStream& Rng, FName Model)
{
	const FSunsetVehicleSpec* S = ASunsetVehicle::FindSpec(Model); if (S && S->Class == TEXT("taxi")) return FLinearColor(FColor(246, 178, 20));
	float Sum = 0; for (const auto& P : Tune::Paints) Sum += P.Share; float X = Rng.FRand() * Sum; for (const auto& P : Tune::Paints) if ((X -= P.Share) <= 0) return FLinearColor(P.C); return FLinearColor::White;
}

FVector USunsetTraffic::CarSize(const ASunsetVehicle* V)
{
	static TMap<FName, FVector> Known; if (V) if (const FVector* K = Known.Find(V->GetSpec().Id)) return *K;		// asked for every car in every frame
	const FName C = V ? V->GetSpec().Class : NAME_None;
	FVector S = C == TEXT("hatch") ? FVector(390, 172, 245) : C == TEXT("sport") ? FVector(450, 195, 265) : C == TEXT("suv") ? FVector(495, 200, 290) : C == TEXT("van") ? FVector(560, 205, 335) : C == TEXT("pickup") ? FVector(550, 200, 340) : FVector(475, 187, 280);
	const UPrimitiveComponent* Body = V ? Cast<UPrimitiveComponent>(V->GetRootComponent()) : nullptr; const FVector E = Body ? Body->CalcBounds(FTransform::Identity).BoxExtent : FVector::ZeroVector;	// the real body, once it is there
	const bool bReal = E.X > 140 && E.X < 450 && E.Y > 60 && E.Y < 150; if (bReal) S = FVector(E.X * 2, E.Y * 2, E.X * 1.18);
	double Base; if (V && V->GetSpec().Raw && V->GetSpec().Raw->TryGetNumberField(TEXT("wheelbase"), Base) && Base > 1.5) S.Z = Base * 100; if (bReal) Known.Add(V->GetSpec().Id, S); return S;
}

/** Do two flat boxes overlap? */
static bool BoxesTouch(const FVector2D& P, const FVector2D& A, float L, float W, const FVector2D& Q, const FVector2D& B, float M, float N)
{
	const FVector2D D = Q - P, Ar(-A.Y, A.X), Br(-B.Y, B.X);
	auto Apart = [&](const FVector2D& X) { return FMath::Abs(D | X) > L * FMath::Abs(A | X) + W * FMath::Abs(Ar | X) + M * FMath::Abs(B | X) + N * FMath::Abs(Br | X); };
	return !(Apart(A) || Apart(Ar) || Apart(B) || Apart(Br));
}

// ------------------------------------------------------------------ observer
bool FSunsetObserver::InView(const FVector& P, float Radius) const
{
	const FVector D = P - Eye; const float L = float(D.Size2D()); if (L < Radius * 2) return true;
	const float Ang = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(D.GetSafeNormal2D() | Dir.GetSafeNormal2D()), -1.f, 1.f))); return Ang < HalfFov + FMath::RadiansToDegrees(Radius / L);
}
bool FSunsetObserver::CanSee(const UWorld* World, const FVector& P, float Radius) const
{
	if (!InView(P, Radius)) return false;
	FHitResult H; static const FCollisionQueryParams Q(TEXT("SunsetSee"), false);
	return !World->LineTraceSingleByObjectType(H, Eye, P + FVector(0, 0, 130), FCollisionObjectQueryParams(ECC_WorldStatic), Q);
}

void USunsetTraffic::SetFakeObserver(const FTransform* Where, const FVector& Velocity)
{
	if (Where) Fake = *Where; else Fake.Reset();
	FakeVelocity = Velocity;
}

void USunsetTraffic::UpdateObserver(float Dt)
{
	if (Fake) { Observer.Body = Fake->GetLocation(); Observer.Eye = Observer.Body + FVector(0, 0, 170); Observer.Dir = Fake->GetRotation().GetForwardVector(); Observer.Velocity = FakeVelocity; Observer.HalfFov = 52; Observer.bFake = true; }
	else if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->PlayerCameraManager)
	{
		Observer.Eye = PC->PlayerCameraManager->GetCameraLocation(); Observer.Dir = PC->PlayerCameraManager->GetCameraRotation().Vector(); Observer.HalfFov = PC->PlayerCameraManager->GetFOVAngle() * 0.5f + 7; Observer.bFake = false;
		const ASunsetCharacter* Me = ASunsetCharacter::Get(this); const AActor* B = Me && Me->GetVehicle() ? static_cast<const AActor*>(Me->GetVehicle()) : Me; if (!B) B = PC->GetPawn();
		Observer.Body = B ? B->GetActorLocation() : Observer.Eye; Observer.Velocity = B ? B->GetVelocity() : FVector::ZeroVector;
	}
	if (FVector::DistSquared2D(Observer.Body, LastBody) > FMath::Square(6000.f)) { bRefill = true; RefillFor = 1.5f; }	// new game, respawn, mission jump
	LastBody = Observer.Body; if (bRefill && (RefillFor -= Dt) <= 0) bRefill = false;
}

// ------------------------------------------------------------------ life
USunsetTraffic* USunsetTraffic::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetTraffic>() : nullptr;
}

void USunsetTraffic::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); const USunsetCity* City = USunsetCity::Get(this); if (!InWorld.IsGameWorld() || !City || !City->bLoaded) return;
	// the test map has no streets: stay quiet there
	if (InWorld.GetMapName().Contains(TEXT("TestMap"))) return;
	RoadTables.Build(*City); Occ.SetNum(City->Lanes.Num()); Signals.SetNum(City->Nodes.Num()); LastBody = FVector(1e8);
	// two narrow streets have one lane each way and kerb parking on both sides: whoever got stuck there closed the street. One side stays empty
	for (int32 I = 0; I < City->Parking.Num(); ++I) if (City->Parking[I].Kind == TEXT("street"))
	{
		const FTransform& S = City->Parking[I].Transform; float D; const int32 L = City->NearestLane(S.GetLocation(), D, FVector::ZeroVector, 600.f); if (L == INDEX_NONE) continue;
		const FSunsetLane& X = City->Lanes[L]; if ((X.Road == TEXT("luna") || X.Road == TEXT("lighthouse")) && X.FromNode > X.ToNode) TakenSpots.Add(I);
	}
	Lights = InWorld.SpawnActor<ASunsetTrafficLights>();
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->OnVehicleCrash.AddUObject(this, &USunsetTraffic::OnCrash); E->OnPlayerEnteredVehicle.AddUObject(this, &USunsetTraffic::OnEntered); E->OnPanic.AddUObject(this, &USunsetTraffic::OnPanic); }
}

void USunsetTraffic::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Traffic");
	Super::Tick(DeltaTime); if (DeltaTime <= 0) return; const double T0 = FPlatformTime::Seconds(); UpdateObserver(DeltaTime); if (!RoadTables.IsReady()) return;
	++Frame; UpdateSignals(DeltaTime); GatherBodies(); const double T1 = FPlatformTime::Seconds();
	for (int32 I = Quiet.Num() - 1; I >= 0; --I) if ((Quiet[I].Left -= DeltaTime) <= 0) Quiet.RemoveAtSwap(I);
	const int32 N = FMath::Max(1, FMath::CeilToInt(DeltaTime / Tune::StepMax)); for (int32 I = 0; I < N; ++I) Step(DeltaTime / N);
	const double T2 = FPlatformTime::Seconds(); Moved = 0; for (FSunsetTrafficCar& C : Cars) Publish(C, DeltaTime);
	const double T3 = FPlatformTime::Seconds(); LastMs = float(T3 - T0) * 1000; PartMs[0] = float(T1 - T0) * 1000; PartMs[1] = float(T2 - T1) * 1000; PartMs[2] = float(T3 - T2) * 1000;
	RemoveCars(DeltaTime); SpawnMoving(DeltaTime); SpawnParked(DeltaTime); KeepDrivers(DeltaTime); KeepLoose(DeltaTime); MakeRoom(DeltaTime);
}

void USunsetTraffic::UpdateSignals(float Dt)
{
	for (const FSunsetNode& N : RoadTables.City->Nodes)
	{
		if (!N.bLights) continue;
		FSignal& S = Signals[N.Id]; bool bYellow; const int32 P = RoadTables.City->SignalPhaseNow(N.Id, bYellow);
		if (P != S.Phase) { S.Age = S.Phase == -2 ? 100.f : 0.f; S.Phase = P; } else S.Age += Dt;
		S.bYellow = bYellow;
	}
}
bool USunsetTraffic::LaneOpen(int32 Lane) const
{
	const FSunsetLane& L = RoadTables.Lane(Lane); if (L.SignalNode == INDEX_NONE) return true;
	const FSignal& S = Signals[L.SignalNode]; return S.Phase == L.SignalPhase && !S.bYellow;
}

void USunsetTraffic::GatherBodies()
{
	Bodies.Reset(); const FVector Me = Observer.Body; const bool bParked = !bThrift || Frame % Tune::ParkedLook == 0 || ParkedBodies.Num() != Parked.Num(); if (bParked) ParkedBodies.Reset();
	if (bParked) for (const auto& P : Parked) if (const ASunsetVehicle* V = P.Value.Get(); V && V->GetRootComponent()) { const FVector S = CarSize(V); ParkedBodies.Add({ FVector2D(V->GetActorLocation()), FVector2D::ZeroVector, FVector2D(V->GetActorForwardVector()).GetSafeNormal(), float(S.X) * 0.5f, float(S.Y) * 0.5f, const_cast<ASunsetVehicle*>(V), false, false }); }
	TSet<const ASunsetVehicle*, DefaultKeyFuncs<const ASunsetVehicle*>, TInlineSetAllocator<128>> Mine; for (const FSunsetTrafficCar& C : Cars) Mine.Add(C.Vehicle.Get()); for (const auto& P : Parked) Mine.Add(P.Value.Get());
	for (ASunsetVehicle* V : ASunsetVehicle::All(GetWorld()))
	{
		if (!V || Mine.Contains(V) || !V->GetRootComponent()) continue; const FVector P = V->GetActorLocation(); if (FVector::DistSquared2D(P, Me) > FMath::Square(26000.f)) continue;
		const FVector S = CarSize(V), F = V->GetActorForwardVector(); Bodies.Add({ FVector2D(P), FVector2D(V->GetVelocity()), FVector2D(F).GetSafeNormal(), float(S.X) * 0.5f, float(S.Y) * 0.5f, V, false, V->IsSirenOn() });
	}
	for (const FSunsetTrafficCar& C : Cars) if (FMath::Abs(C.Side) > 160 && C.OldLane == INDEX_NONE) Bodies.Add({ FVector2D(C.Pos), FVector2D(C.Dir * C.V), FVector2D(C.Dir), C.Length * 0.5f, C.Width * 0.5f, C.Vehicle.Get(), false, false });
	if (const ASunsetCharacter* P = ASunsetCharacter::Get(this); P && !P->IsDriving()) Bodies.Add({ FVector2D(P->GetActorLocation()), FVector2D(P->GetVelocity()), FVector2D(P->GetActorForwardVector()), 40, 40, const_cast<ASunsetCharacter*>(P), true, false });
	if (const USunsetCrowd* Crowd = USunsetCrowd::Get(this)) Crowd->AddRoadBodies(Bodies);
	// something fast is about to hit a lane car: make that car a real physics car just before the impact
	for (int32 B = 0; B < Bodies.Num(); ++B)
	{
		const FSunsetRoadBody Q = Bodies[B]; if (Q.bPerson || Q.V.SizeSquared() < FMath::Square(260.f)) continue;
		for (int32 I = Cars.Num() - 1; I >= 0; --I)
		{
			const FSunsetTrafficCar& C = Cars[I]; if (C.Vehicle.Get() == Q.Who || FVector2D::DistSquared(FVector2D(C.Pos), Q.P) > FMath::Square(900.f)) continue;
			const FVector2D Rel = Q.V - FVector2D(C.Dir * C.V); const float Speed = float(Rel.Size()); if (Speed < 260 || (Rel | (FVector2D(C.Pos) - Q.P)) < 0) continue;
			if (BoxesTouch(FVector2D(C.Pos), FVector2D(C.Dir), C.Length * 0.5f, C.Width * 0.5f, Q.P + Rel * 0.05f, Q.Ax, Q.HalfL + Speed * 0.03f, Q.HalfW)) Loosen(I, Speed * 0.036f);
		}
	}
}

// ------------------------------------------------------------------ the simulation
void USunsetTraffic::FillLanes()
{
	for (int32 L : Touched) Occ[L].Reset(); Touched.Reset();
	auto Put = [this](int32 L, int32 I, float Mid, float Half) { if (!Occ[L].Num()) Touched.Add(L); Occ[L].Add({ I, Mid + Half, Mid, Mid - Half }); };
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		const FSunsetTrafficCar& C = Cars[I]; const float H = C.Length * 0.5f; Put(C.Path.Lanes[0], I, C.Path.S, H);
		if (C.Path.S < H && C.Path.Prev != INDEX_NONE) Put(C.Path.Prev, I, RoadTables.Lane(C.Path.Prev).Length + C.Path.S, H);
		if (C.OldLane != INDEX_NONE) Put(C.OldLane, I, C.Path.S, H);
	}
}

float USunsetTraffic::RearOn(const FSunsetTrafficCar& C, int32 Lane) const
{
	if (C.Path.Lanes[0] == Lane) return C.Path.S - C.Length * 0.5f;
	if (C.Path.Prev == Lane) return RoadTables.Lane(Lane).Length + C.Path.S - C.Length * 0.5f;
	if (C.bHold && C.Path.Lanes.Num() > 1 && C.Path.Lanes[1] == Lane) return -100.f;
	return 1e9f;
}

bool USunsetTraffic::PeopleOnCrossing(const FSunsetLaneExtra::FCross& X, float CarEta, bool bAsk) const
{
	const USunsetCrowd* Crowd = USunsetCrowd::Get(this); if (!Crowd) return false;
	for (const FSunsetCrosser& P : Crowd->GetCrossers())
	{
		if (P.Edge != X.Edge) continue;
		if (P.bWaiting) { if (bAsk) return true; continue; }
		const float D = (X.T - P.T) * P.Dir; if (FMath::Abs(D) < 220) return true;
		if (D > 0 && D < 1100 && (D - 220) / FMath::Max(P.Speed, 90.f) < CarEta + 1.6f) return true;
	}
	return false;
}

/** Who may enter which junction. A car needs a hold before it passes its line; a hold is given only if every touching way is free. */
void USunsetTraffic::Holds(float Dt)
{
	struct FAsk { float Key; int32 Car; }; TArray<FAsk, TInlineAllocator<48>> Ask;
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		FSunsetTrafficCar& C = Cars[I]; if (C.Path.Lanes.Num() < 2) continue;
		const FSunsetLane& L = RoadTables.Lane(C.Path.Lanes[0]); if (L.bJunction) { C.bHold = false; C.bStopped = false; C.WaitLine = 0; continue; }
		const float ToLine = L.Length - C.Path.S - C.Length * 0.5f; const bool bOpen = LaneOpen(L.Id);
		if (C.bHold)
		{
			if (ToLine > 0 && !bOpen && C.V * C.V / (2 * FMath::Max(ToLine, 1.f)) < 330) C.bHold = false;		// yellow and still able to stop
			else if (ToLine > -40 && (C.HoldIdle = C.V < 25 ? C.HoldIdle + Dt : 0) > 3.5f) C.bHold = false;										// cannot go after all: let others
			continue;
		}
		if (ToLine > C.V * Tune::LookTime + 800) { C.WaitLine = 0; continue; }
		C.Line = ESunsetWhy::Light; if (!bOpen || C.SirenLeft > 0) { C.WaitLine = 0; continue; }
		C.Line = ESunsetWhy::StopSign; if (L.bStopSign && !C.bStopped) { if (C.V < 40 && ToLine < 280) { C.WaitLine += Dt; if (C.WaitLine > 0.5f + 0.6f * (1 - C.Temper)) C.bStopped = true; } if (!C.bStopped) continue; }
		bool bFirst = true; for (const FOcc& O : Occ[L.Id]) if (O.Car != I && O.Mid > C.Path.S && !Cars[O.Car].bHold && Cars[O.Car].Path.Lanes[0] == L.Id) bFirst = false;
		C.Line = ESunsetWhy::NotFirst; if (!bFirst) continue;
		if (C.V < 60) C.WaitLine += Dt;
		const float Rank = (L.bStopSign ? 0.f : 2.f) + (RoadTables.Extra[C.Path.Lanes[1]].Turn == 0 ? 0.5f : RoadTables.Extra[C.Path.Lanes[1]].Turn > 0 ? 0.4f : 0.f);
		Ask.Add({ -Rank * 1000.f + ToLine * 0.01f - C.WaitLine * 25.f, I });
	}
	Ask.Sort([](const FAsk& A, const FAsk& B) { return A.Key < B.Key; });
	for (const FAsk& A : Ask) { FSunsetTrafficCar& C = Cars[A.Car]; C.Line = TryHold(A.Car); C.bHold = C.Line == ESunsetWhy::Free; C.HoldIdle = 0; }
}

ESunsetWhy USunsetTraffic::TryHold(int32 I) const
{
	const FSunsetTrafficCar& C = Cars[I]; const FSunsetLane& L = RoadTables.Lane(C.Path.Lanes[0]); const int32 J = C.Path.Lanes[1]; const FSunsetLaneExtra& X = RoadTables.Extra[J];
	const float ToLine = L.Length - C.Path.S - C.Length * 0.5f, Late = C.WaitLine;
	if (C.Path.Lanes.Num() > 2)		// room for the whole car behind the junction
	{
		const int32 E = C.Path.Lanes[2]; float Room = RoadTables.Lane(E).Length, Need = C.Length + 160;
		for (const FOcc& O : Occ[E]) if (Cars[O.Car].V < 300) Room = FMath::Min(Room, O.Rear);
		for (const FOcc& O : Occ[E]) if (Cars[O.Car].V >= 300 && O.Rear > 0 && O.Mid < Room) Need += Cars[O.Car].Length + 200;	// they will stand in that queue too
		for (int32 K = 0; K < Cars.Num(); ++K) { const auto& P = Cars[K].Path.Lanes; if (K != I && ((P.Num() > 1 && P[1] == E && RoadTables.Lane(P[0]).bJunction) || (Cars[K].bHold && P.Num() > 2 && P[2] == E))) Need += Cars[K].Length + 200; }
		if (Room < Need) return ESunsetWhy::ExitFull;
		if (Late < 14) { const FVector2D Q(RoadTables.Lane(E).At(FMath::Min(450.f, RoadTables.Lane(E).Length))); for (const FSunsetRoadBody& B : Bodies) if (!B.bPerson && B.V.SizeSquared() < 40000 && FVector2D::DistSquared(B.P, Q) < FMath::Square(620.f)) return ESunsetWhy::ExitFull; }
	}
	float End = 0;
	for (const FSunsetLaneExtra::FZone& Z : X.Zones)
	{
		if (Z.bSameStart) continue;
		for (int32 K = 0; K < Cars.Num(); ++K) if (K != I && RearOn(Cars[K], Z.Other) < Z.B1 + 60) return ESunsetWhy::Crossing;
		End = FMath::Max(End, Z.A1);
	}
	if (Late < 25)					// others with the right of way who are about to arrive
	{
		const float Mean = FMath::Max(260.f, 0.5f * (C.V + FMath::Min(RoadTables.Lane(J).SpeedLimit / 0.036f, C.V + C.Accel * 3))), Clear = (ToLine + End + C.Length) / Mean, Margin = Late > 10 ? -0.6f : 0.7f + 0.6f * (1 - C.Temper);
		const float Mine = (L.bStopSign ? 0.f : 2.f) + (X.Turn == 0 ? 0.5f : X.Turn > 0 ? 0.4f : 0.f);
		for (const FSunsetLaneExtra::FZone& Z : X.Zones)
		{
			if (Z.bSameStart) continue;
			for (int32 K = 0; K < Cars.Num(); ++K)
			{
				const FSunsetTrafficCar& O = Cars[K]; if (K == I || O.V < 250 || O.Path.Lanes.Num() < 2 || O.Path.Lanes[1] != Z.Other) continue;
				const FSunsetLane& M = RoadTables.Lane(O.Path.Lanes[0]); if (M.bStopSign || !LaneOpen(M.Id)) continue;
				const float Theirs = 2.f + (RoadTables.Extra[Z.Other].Turn == 0 ? 0.5f : RoadTables.Extra[Z.Other].Turn > 0 ? 0.4f : 0.f); if (Theirs <= Mine) continue;
				if ((M.Length - O.Path.S - O.Length * 0.5f) / O.V < Clear + Margin) return ESunsetWhy::RightOfWay;
			}
		}
		for (const FSunsetRoadBody& B : Bodies)		// the player or police coming fast through the junction
		{
			if (B.bPerson || B.V.SizeSquared() < 160000) continue; const FVector2D N(RoadTables.City->Nodes[RoadTables.Lane(J).FromNode].Pos), D = N - B.P; const float V = float(B.V.Size()), Along = float(D | B.V) / V;
			if (Along > 0 && Along / V < 2.6f && FMath::Abs(float(FVector2D::CrossProduct(B.V, D)) / V) < 900 && (FVector2D(C.Dir) | B.V) / V < 0.6f) return ESunsetWhy::FastCar;
		}
	}
	const float Eta = FMath::Max(0.f, ToLine) / FMath::Max(C.V, 250.f);
	for (const FSunsetLaneExtra::FCross& Cr : X.Crossings) if (PeopleOnCrossing(Cr, Eta + Cr.S / 450.f, Late < 8) && (C.V < 200 || ToLine > C.V * C.V / 600)) return ESunsetWhy::People;
	return ESunsetWhy::Free;
}

float USunsetTraffic::Drive(int32 I, float Dt)
{
	FSunsetTrafficCar& C = Cars[I]; const FSunsetRoads& R = RoadTables; const float Nose = C.Length * 0.5f; const bool bInJunction = R.Lane(C.Path.Lanes[0]).bJunction;
	float V0 = C.Path.SpeedCap(R, C.Brake * 0.8f) * C.Eager * (C.ScaredLeft > 0 ? 1.25f : 1.f);
	if (C.bPassing || C.bSharp) V0 = FMath::Min(V0, Tune::PassSpeed); if (C.SirenLeft > 0 && !bInJunction) V0 = FMath::Min(V0, Tune::SirenSpeed);
	float Acc = C.V <= V0 ? C.Accel * (1 - FMath::Pow(C.V / V0, 4)) : -FMath::Min(700.f, (C.V - V0) * 2.5f);
	const float Look = FMath::Min(8000.f, C.V * 4.2f + 1500);
	auto Behind = [&C, &Acc](float Gap, float VL, float S0, float T)	// intelligent driver model
	{
		if (Gap < 5) { Acc = FMath::Min(Acc, C.V > VL ? -900.f : -50.f); return; }
		const float Want = S0 + FMath::Max(0.f, C.V * T + C.V * (C.V - VL) / (2 * FMath::Sqrt(C.Accel * C.Brake))); Acc = FMath::Min(Acc, C.Accel * (1 - FMath::Square(Want / Gap)));
	};
	bool bSignalQueue = false; C.Why = ESunsetWhy::Free;
	// the car in front, along the way I will take
	float D = -C.Path.S;
	for (int32 K = 0; K < C.Path.Lanes.Num() && D < Look; ++K)
	{
		const int32 Id = C.Path.Lanes[K]; float Gap = 1e9f; int32 Who = INDEX_NONE;
		for (const FOcc& O : Occ[Id]) if (O.Car != I && (D + O.Mid > 0 || (D + O.Mid == 0 && O.Car < I)) && D + O.Rear - Nose < Gap) { Gap = D + O.Rear - Nose; Who = O.Car; }
		if (R.Lane(Id).bJunction) for (const FSunsetLaneExtra::FZone& Z : R.Extra[Id].Zones) if (Z.bSameStart) for (const FOcc& O : Occ[Z.Other]) if (O.Car != I && O.Rear < Z.B1 && D + O.Mid > 0 && D + O.Rear - Nose < Gap) { Gap = D + O.Rear - Nose; Who = O.Car; }
		if (Who != INDEX_NONE) { Behind(Gap, Cars[Who].V, C.MinGap, C.Headway); if (Gap < 900) { C.Why = ESunsetWhy::Queue; if (Cars[Who].bBehindSignal) bSignalQueue = true; } break; }
		D += R.Lane(Id).Length;
	}
	if (C.OldLane != INDEX_NONE) for (const FOcc& O : Occ[C.OldLane]) if (O.Car != I && O.Mid > C.Path.S && FMath::Abs(C.Side) > 140) Behind(O.Rear - C.Path.S - Nose, Cars[O.Car].V, 120, 0.5f);
	// the line before the junction
	if (!bInJunction && !C.bHold)
	{
		const FSunsetLane& L = R.Lane(C.Path.Lanes[0]); const float ToLine = L.Length - C.Path.S - Nose;
		if (ToLine < C.V * Tune::LookTime + 800) { Behind(ToLine + 40, 0, 70, 0.7f); if (C.Why == ESunsetWhy::Free) C.Why = C.Line; if (L.SignalNode != INDEX_NONE && !LaneOpen(L.Id) && ToLine < 900) bSignalQueue = true; }
	}
	// zebra crossings
	D = -C.Path.S;
	for (int32 K = 0; K < C.Path.Lanes.Num() && D < Look; D += R.Lane(C.Path.Lanes[K++]).Length)
		for (const FSunsetLaneExtra::FCross& X : R.Extra[C.Path.Lanes[K]].Crossings)
		{
			const float Gap = D + X.S - X.Half - 110 - Nose; if (Gap > C.V * C.V / 400 + C.V * 1.2f + 700) continue;
			if (Gap < -70)		// too late to stop before the zebra: go on and clear it, but not into somebody right in front of the nose
			{
				const USunsetCrowd* Folk = D + X.S + X.Half > Nose - 50 ? USunsetCrowd::Get(this) : nullptr; if (Folk) for (const ASunsetPerson* P : Folk->GetPeople())
				{
					if (!P || P->GetState() == ESunsetPersonState::InCar) continue; const FVector2D To(P->GetFeet() - C.Pos), Fwd(C.Dir); const float Ahead = float(To | Fwd) - Nose; if (Ahead < -40 || Ahead > 260 || FMath::Abs(float(FVector2D::CrossProduct(Fwd, To))) > C.Width * 0.5f + 45) continue;
					Behind(FMath::Max(0.f, Ahead - 40), 0, 40, 0.3f); C.Why = ESunsetWhy::Zebra;
				}
				continue;
			}
			if (PeopleOnCrossing(X, FMath::Max(Gap, 0.f) / FMath::Max(C.V, 220.f), Gap > C.V * C.V / 500 + 150)) { Behind(Gap + 45, 0, 60, 0.6f); C.Why = ESunsetWhy::Zebra; }
		}
	// everything else on the road
	C.BlockedBy = nullptr; const FVector2D Me(C.Pos); FVector Way[26], WayDir[26]; int32 Ways = 0; float Best = 1e9f; const float Reach = FMath::Min(Look, C.V * C.V / 500 + C.V * 1.3f + 900);
	for (const FSunsetRoadBody& B : Bodies)
	{
		if (B.Who == C.Vehicle.Get() || FVector2D::DistSquared(B.P, Me) > FMath::Square(Reach + B.HalfL + Nose) || (C.bPassing && B.Who == C.PassBody.Get())) continue;
		if (!Ways) for (; Ways < 26 && Ways * 200.f < Reach + Nose; ++Ways) Way[Ways] = C.Path.Sample(R, Ways * 200.f, &WayDir[Ways]);
		for (int32 T = 0; T < 2; ++T)			// where it is and where it will be soon
		{
			const FVector2D P = B.P + B.V * (T ? 0.8f : 0.f); int32 At = INDEX_NONE; float Near = 1e9f;
			for (int32 W = 0; W < Ways; ++W) { const float Q = float(FVector2D::DistSquared(P, FVector2D(Way[W]))); if (Q < Near) { Near = Q; At = W; } }
			if (At == INDEX_NONE) break;
			const FVector2D Dir = FVector2D(WayDir[At]).GetSafeNormal(), Rel = P - FVector2D(Way[At]); const float Along = At * 200.f + float(Rel | Dir), Lat = float(FVector2D::CrossProduct(Dir, Rel)), Co = FMath::Abs(float(B.Ax | Dir)), Si = FMath::Sqrt(FMath::Max(0.f, 1 - Co * Co));
			const float EL = Co * B.HalfL + Si * B.HalfW, EW = Si * B.HalfL + Co * B.HalfW, Swing = FMath::Max(0.f, Along - EL - Nose) * (C.bPassing || C.bSharp ? 0.55f : 0.22f), Off = C.Side + FMath::Clamp(C.SideGoal - C.Side, -Swing, Swing);
			if (Along + EL < Nose * 0.6f || FMath::Abs(Lat - Off) > EW + C.Width * 0.5f + (B.bPerson ? 55 : 25)) continue;
			const float Gap = Along - EL - Nose, VL = FMath::Max(0.f, float(B.V | Dir)); const bool bStands = VL < 80;
			Behind(Gap, B.bPerson ? 0.f : VL, B.bPerson ? 190.f : bStands ? 480.f : 260.f, B.bPerson ? 0.7f : 1.2f);
			if (Gap < Best && Gap < 1100) { Best = Gap; C.Why = ESunsetWhy::Obstacle; if (C.V < 80) { C.BlockedBy = B.Who; C.BlockSide = Lat; C.BlockHalf = EW; } }
			break;
		}
	}
	C.bBehindSignal = C.V < 100 && bSignalQueue; C.Blocked = C.BlockedBy.IsValid() && !C.bBehindSignal ? C.Blocked + Dt : FMath::Max(0.f, C.Blocked - Dt * 2);
	return FMath::Clamp(Acc, -900.f, C.Accel * 1.2f);
}

void USunsetTraffic::SideMoves(int32 I, float Dt)
{
	FSunsetTrafficCar& C = Cars[I]; const FSunsetLane& L = RoadTables.Lane(C.Path.Lanes[0]); const float ToLine = L.Length - C.Path.S - C.Length * 0.5f;
	auto LaneFree = [&](int32 M, float S)
	{
		for (const FOcc& O : Occ[M]) { if (O.Car == I) continue; const float VO = Cars[O.Car].V, G = O.Mid > S ? O.Rear - S - C.Length * 0.5f : S - C.Length * 0.5f - O.Front; if (G < (O.Mid > S ? 500 + 0.9f * FMath::Max(0.f, C.V - VO) : 550 + 1.1f * FMath::Max(0.f, VO - C.V) + 0.4f * VO)) return false; }
		for (const FSunsetRoadBody& B : Bodies)
		{
			if (B.Who == C.Vehicle.Get() || FVector2D::DistSquared(B.P, FVector2D(C.Pos)) > 2600.0 * 2600.0) continue; float Off; const float At = RoadTables.Lane(M).Project(FVector(B.P, C.Pos.Z), &Off);
			if (FMath::Abs(Off) < B.HalfW + C.Width * 0.5f + 45 && At > S - C.Length * 0.5f - B.HalfL - 300 && At < S + C.Length * 0.5f + B.HalfL + 450 + C.V * 1.2f) return false;
		}
		return true;
	};
	// change lanes: signal first, then go if it is still free
	if (!L.bJunction && L.Side.Num() && C.OldLane == INDEX_NONE && !C.bPassing)
	{
		if (C.ChangeTo != INDEX_NONE)
		{
			if ((C.ChangeAt -= Dt) <= 0)
			{
				const int32 M = C.ChangeTo; C.ChangeTo = INDEX_NONE; float Off; const float S = RoadTables.Lane(M).Project(C.Pos, &Off);
				if (!C.bHold && ToLine > (C.Blocked > 2 ? 400 : 1300 + C.V * 3) && LaneFree(M, S)) { C.bSharp = C.V < 250; C.OldLane = L.Id; C.Path.Start(M, S); C.Path.Extend(RoadTables, 12000, C.Rng); C.Side = Off; C.SideV = 0; C.SideGoal = 0; C.Blocked = 0; }
			}
		}
		else if ((C.ChangeIn -= Dt * (C.Blocked > 2 ? 6 : 1)) <= 0)
		{
			C.ChangeIn = C.Rng.FRandRange(5, 16); float Slow = 1e9f; for (const FOcc& O : Occ[L.Id]) if (O.Car != I && O.Mid > C.Path.S && O.Mid < C.Path.S + 3500) Slow = FMath::Min(Slow, Cars[O.Car].V);
			const bool bWant = C.Blocked > 2 || (C.V > 400 && (Slow < C.V * 0.85f + 60 || C.Rng.FRand() < 0.22f)); const int32 M = L.Side[C.Rng.RandHelper(L.Side.Num())];
			if (bWant && !C.bHold && ToLine > (C.Blocked > 2 ? 500 : 1500 + C.V * 4) && LaneFree(M, RoadTables.Lane(M).Project(C.Pos))) { C.ChangeTo = M; C.ChangeAt = C.Rng.FRandRange(0.9f, 1.7f); C.ChangeIn = C.Rng.FRandRange(10, 26); }
		}
	}
	else C.ChangeTo = INDEX_NONE;
	// drive round something that stands in the way
	if (C.bPassing)
	{
		C.PassLeft -= Dt; bool bPast = true;
		if (const AActor* B = C.PassBody.Get()) bPast = ((B->GetActorLocation() - C.Pos) | C.Dir) < -(C.Length * 0.5f + 330);
		if (C.PassLeft <= 0 || (bPast && C.PassLeft < 9)) { C.bPassing = false; C.SideGoal = 0; C.Blocked = 0; }
	}
	else if (C.Blocked > 3.2f + 3 * (1 - C.Temper) && C.V < 60 && C.OldLane == INDEX_NONE && C.BlockedBy.IsValid())
	{
		const float Right = C.BlockSide + C.BlockHalf + C.Width * 0.5f + 65, Left = C.BlockSide - C.BlockHalf - C.Width * 0.5f - 65; float Goal = 0; const bool bLong = C.Blocked > 12;
		const FVector2D Side2(-C.Dir.Y, C.Dir.X); auto ParkedClear = [&](float Lat) { for (const FSunsetRoadBody& B : ParkedBodies) { const FVector2D D = B.P - FVector2D(C.Pos); if (FMath::Abs(float(D | FVector2D(C.Dir))) < 1300 && FMath::Abs(float(D | Side2) + C.Side - Lat) < B.HalfW + C.Width * 0.5f + 12) return false; } return true; };
		if (!L.bJunction && L.Side.Num()) { if (Right > 0 && Right < 100) Goal = Right; else if (Left < 0 && Left > -100) Goal = Left; }		// four lanes: only a small swing inside the own lane, else the other lane (above)
		else if (Right > 0 && Right < (bLong ? 230 : 140) && ParkedClear(Right)) Goal = Right;
		else if (Left < 0 && Left > (L.bJunction ? -300 : -480))
		{
			bool bFree = ParkedClear(Left); const int32 Op = RoadTables.Extra[L.Id].Opposite;
			if (Op != INDEX_NONE && Left < -90) { const float S = RoadTables.Lane(Op).Project(C.Pos); for (const FOcc& O : Occ[Op]) if (O.Front > S - 5200 && O.Rear < S + 400) bFree = false; if (S < 1500) bFree = bFree && bLong; }
			if (bFree) Goal = Left;
		}
		if (Goal != 0) { C.bPassing = true; C.PassBody = C.BlockedBy; C.SideGoal = Goal; C.PassLeft = 11; }
	}
	const bool bAside = C.SirenLeft > 0 && !L.bJunction; float Goal = C.SideGoal; if (bAside) { float Off = 0; bool bRightmost = true; for (int32 M : L.Side) { RoadTables.Lane(M).Project(C.Pos, &Off); if (Off < 0) bRightmost = false; } Goal = bRightmost ? 105.f : -55.f; }
	const float Most = FMath::Min(C.bPassing || C.bSharp ? 230.f : 135.f, C.V * (C.bPassing || C.bSharp ? 0.62f : 0.24f)); if (C.bSharp && FMath::Abs(C.Side) < 60) C.bSharp = false;
	C.SideV = FMath::FInterpTo(C.SideV, FMath::Clamp((Goal - C.Side) * 1.3f, -Most, Most), Dt, 4.5f); C.Side += C.SideV * Dt;
	if (C.OldLane != INDEX_NONE && (FMath::Abs(C.Side) < 120 || L.bJunction)) C.OldLane = INDEX_NONE;
}

/** Horn, indicators, headlights, and making way for sirens. */
void USunsetTraffic::Manners(int32 I, float Dt)
{
	FSunsetTrafficCar& C = Cars[I]; ASunsetVehicle* V = C.Vehicle.Get(); if (!V) return;
	C.SirenLeft = FMath::Max(0.f, C.SirenLeft - Dt); C.ScaredLeft = FMath::Max(0.f, C.ScaredLeft - Dt); C.HornIn -= Dt;
	for (const FSunsetRoadBody& B : Bodies) if (B.bSiren) { const FVector2D D = FVector2D(C.Pos) - B.P; const float L = float(D.Size()), S = float(B.V.Size()); if (L < 6500 && S > 250 && (D | B.V) > 0 && FMath::Abs(float(FVector2D::CrossProduct(B.V, D))) / S < 1100) C.SirenLeft = FMath::Max(C.SirenLeft, 2.2f); }
	const FSunsetLane& L = RoadTables.Lane(C.Path.Lanes[0]); int32 Want = 0;
	if (C.bPassing) Want = C.SideGoal < 0 ? -1 : 1; else if (C.SirenLeft > 0) Want = 1; else if (C.OldLane != INDEX_NONE) Want = C.Side > 0 ? -1 : 1;
	else if (C.ChangeTo != INDEX_NONE) { float Off; RoadTables.Lane(C.ChangeTo).Project(C.Pos, &Off); Want = Off > 0 ? -1 : 1; }
	else if (L.bJunction) Want = RoadTables.Extra[L.Id].Turn; else if (C.Path.Lanes.Num() > 1 && L.Length - C.Path.S < 4200) Want = RoadTables.Extra[C.Path.Lanes[1]].Turn;
	if (Want != C.Signal) { C.Signal = Want; V->SetTurnSignal(Want); }
	if (C.HornLeft > 0) { if ((C.HornLeft -= Dt) <= 0) V->SetHorn(false); }
	else if (C.HornIn <= 0 && ((C.Blocked > 1.4f && C.BlockedBy.IsValid()) || (C.A < -650 && C.V > 200))) { V->SetHorn(true); C.HornLeft = C.Rng.FRandRange(0.2f, 0.4f + 0.8f * C.Temper); C.HornIn = C.Rng.FRandRange(2.f, 8.f - 4.f * C.Temper); }
}

void USunsetTraffic::Step(float Dt)
{
	FillLanes(); Holds(Dt); const FVector To = Observer.Body;
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		FSunsetTrafficCar& C = Cars[I]; C.ThinkOwed += Dt;
		if ((C.ThinkIn -= Dt) <= 0 || !bThrift || C.bHold != C.bHeld || C.bPassing || C.Want < -300 || FVector::DistSquared2D(C.Pos, To) < FMath::Square(Tune::ThinkAlways)) { C.Want = Drive(I, C.ThinkOwed); C.ThinkIn = Tune::ThinkEvery; C.ThinkOwed = 0; C.bHeld = C.bHold; }
		const float Acc = C.Want;
		C.A = FMath::FInterpConstantTo(C.A, Acc, Dt, Acc > C.A ? 800.f : Acc < -400 ? 7000.f : 1900.f);
		C.V += C.A * Dt; if (C.V <= 0 || (Acc < 10 && C.V < 12)) { C.V = 0; C.A = 0; }
		C.Wait = C.V < 25 ? C.Wait + Dt : 0;
	}
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		FSunsetTrafficCar& C = Cars[I]; SideMoves(I, Dt); C.Path.Advance(RoadTables, C.V * Dt);
		const bool bFar = FVector::DistSquared2D(C.Pos, To) > FMath::Square(9000.f); C.Path.Extend(RoadTables, 12000, C.Rng, bFar ? &To : nullptr);
		FVector DF, DR; const FVector F = C.Path.Sample(RoadTables, C.Base * 0.5f, &DF), B = C.Path.Sample(RoadTables, -C.Base * 0.5f, &DR); const FVector Dir = (F - B).GetSafeNormal(), Right(-Dir.Y, Dir.X, 0);
		const float Slip = FMath::Atan2(C.SideV, FMath::Max(C.V, 150.f)); C.Dir = Dir.RotateAngleAxisRad(Slip, FVector::UpVector); C.Pos = (F + B) * 0.5f + Right.GetSafeNormal2D() * C.Side;
		C.Steer = FMath::FindDeltaAngleDegrees(FMath::RadiansToDegrees(FMath::Atan2(float(Dir.Y), float(Dir.X))), FMath::RadiansToDegrees(FMath::Atan2(float(DF.Y), float(DF.X)))) * 1.1f + FMath::RadiansToDegrees(Slip) * 0.8f;
	}
}

void USunsetTraffic::Publish(FSunsetTrafficCar& C, float Dt)
{
	ASunsetVehicle* V = C.Vehicle.Get(); if (!V) return;
	// moving a car with all its parts is the dearest thing here: cars behind the camera and far ones take turns
	const double D2 = FVector::DistSquared2D(C.Pos, Observer.Body); const bool bSeen = Observer.InView(C.Pos, 400); bool bMove;
	if (bThrift)
	{
		// in seconds: a body that trails far behind its true place knocks over people who walk behind the car. It may rest longer once it stands and has settled on its springs
		const float Gap = C.V <= 0 && C.Wait > 1.5f ? 0.17f : D2 < 1500.0 * 1500.0 || (bSeen && D2 < 11000.0 * 11000.0) ? 0.f : D2 < 4500.0 * 4500.0 ? 0.03f : bSeen ? 0.045f : 0.095f; bMove = (C.BodyOwed += Dt) >= Gap; if (bMove) C.BodyOwed = 0;
	}
	else bMove = (Frame + V->GetUniqueID()) % (D2 < 4500.0 * 4500.0 ? 1 : bSeen ? (D2 < 11000.0 * 11000.0 ? 1 : 2) : 5) == 0;
	if (bMove) ++Moved, V->MoveKinematic(C.Pos, C.Dir.Rotation(), C.Dir * C.V, C.Steer, C.A < -45 || C.V < 8);
	Manners(int32(&C - Cars.GetData()), Dt);
	const USunsetSky* Sky = USunsetSky::Get(this); const bool bOn = Sky && Sky->LampsOn(); if (bOn != C.bHeadlights) { C.bHeadlights = bOn; V->SetHeadlights(bOn); }
}

// ------------------------------------------------------------------ coming and going
bool USunsetTraffic::IsQuiet(const FVector& P) const { for (const FQuiet& Q : Quiet) if (FVector::DistSquared2D(P, Q.P) < Q.R * Q.R) return true; return false; }
bool USunsetTraffic::SpotFree(const FVector& P, float Radius) const { for (const FSunsetRoadBody& B : Bodies) if (FVector2D::DistSquared(B.P, FVector2D(P)) < FMath::Square(Radius + B.HalfL)) return false; return true; }

ASunsetVehicle* USunsetTraffic::Make(FName Model, const FTransform& T, ESunsetVehicleMode Mode, const FLinearColor& Paint)
{
	ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), Model, T, Mode, &Paint); if (V) OnCarSpawned.Broadcast(V, T); return V;
}

void USunsetTraffic::SpawnMoving(float Dt)
{
	const USunsetSky* Sky = USunsetSky::Get(this); const float Hour = Sky ? Sky->GetHour() : 12; const int32 Want = FMath::RoundToInt(Tune::MovingCars * Density * (Hour > 0.5f && Hour < 5.5f ? Tune::RoadSpeedNight : 1.f));
	SpawnIn -= Dt; if (Cars.Num() >= Want || (SpawnIn > 0 && !bRefill)) return;
	const bool bFew = Cars.Num() < Want * 0.88f; SpawnIn = bFew ? 0.03f : 0.22f; int32 Made = 0; const FVector Go = Observer.Velocity; const bool bFast = Go.Size2D() > 700;
	for (int32 Try = 0; Try < (bRefill ? 60 : bFew ? 50 : 14) && Cars.Num() < Want && Made < (bRefill ? 5 : 1); ++Try)
	{
		const int32 Id = RoadTables.RoadLanes[Rng.RandHelper(RoadTables.RoadLanes.Num())]; const FSunsetLane& L = RoadTables.Lane(Id); const float S = Rng.FRandRange(600, FMath::Max(700.f, L.Length - 1500)); FVector Dir; const FVector P = L.At(S, &Dir);
		const float D = float(FVector::Dist2D(P, Observer.Body)); if (D > Tune::SpawnFar || D < (bRefill ? 2200 : Tune::SpawnNear)) continue;
		if (bFast && !bRefill && ((P - Observer.Body).GetSafeNormal2D() | Go.GetSafeNormal2D()) < 0.1f && Rng.FRand() < 0.75f) continue;	// the player drives: new cars belong in front of him
		if (IsQuiet(P) || !SpotFree(P, 900)) continue;
		bool bFree = true; for (const FOcc& O : Occ[Id]) if (FMath::Abs(O.Mid - S) < 1700) bFree = false; if (!bFree || (!bRefill && D < (bFew ? 17500.f : 1e9f) && Observer.CanSee(GetWorld(), P, 300))) continue;
		FSunsetTrafficCar C; C.Rng.Initialize(Rng.RandHelper(MAX_int32)); const FName Model = PickModel(C.Rng);
		C.Path.Start(Id, S); C.Path.Extend(RoadTables, 12000, C.Rng, &Observer.Body); C.Pos = P; C.Dir = Dir;
		ASunsetVehicle* V = Make(Model, FTransform(Dir.Rotation(), P), ESunsetVehicleMode::Kinematic, PickPaint(C.Rng, Model)); if (!V) return;
		const FVector Size = CarSize(V); C.Vehicle = V; C.Length = Size.X; C.Width = Size.Y; C.Base = Size.Z;
		C.Temper = C.Rng.FRand(); C.Eager = 0.86f + 0.3f * C.Temper + C.Rng.FRandRange(-0.03f, 0.05f); C.Headway = 1.75f - 0.65f * C.Temper; C.MinGap = 310 - 110 * C.Temper; C.Accel = 145 + 110 * C.Temper; C.Brake = 210 + 80 * C.Temper;
		if (V->GetSpec().Class == TEXT("van")) { C.Accel *= 0.8f; C.Eager *= 0.94f; } else if (V->GetSpec().Class == TEXT("sport")) { C.Accel *= 1.25f; C.Eager *= 1.06f; }
		C.ChangeIn = C.Rng.FRandRange(4, 20); C.V = C.Path.SpeedCap(RoadTables, 160) * 0.75f; C.ThinkIn = C.Rng.FRand() * Tune::ThinkEvery; C.BodyOwed = C.Rng.FRand() * 0.09f; Cars.Add(MoveTemp(C)); FillLanes(); ++Made;
	}
}

void USunsetTraffic::RemoveCars(float Dt)
{
	if ((RemoveIn -= Dt) > 0) return; RemoveIn = 0.2f; USunsetCrowd* Crowd = USunsetCrowd::Get(this); const int32 Want = FMath::RoundToInt(Tune::MovingCars * Density);
	for (int32 I = Cars.Num() - 1; I >= 0; --I)
	{
		FSunsetTrafficCar& C = Cars[I]; ASunsetVehicle* V = C.Vehicle.Get(); const float D = float(FVector::Dist2D(C.Pos, Observer.Body)); bool bGo = !V;
		if (V && !V->bKeep) bGo = D > Tune::RemoveAt || (bRefill && D > Tune::SpawnFar) || (D > 6000 && C.Wait > 50 && !C.bBehindSignal && !Observer.CanSee(GetWorld(), C.Pos, 300)) || (Cars.Num() > (Density <= 0 ? 0 : Want + 1) && (Density <= 0 ? D > 3000 : D > 9000) && !Observer.CanSee(GetWorld(), C.Pos, 300));
		if (!bGo) continue;
		for (ASunsetPerson* P : { C.Driver.Get(), C.Passenger.Get() }) if (P && Crowd) Crowd->Retire(P);
		if (V) V->Destroy(); Cars.RemoveAtSwap(I);
	}
	FillLanes();
}

void USunsetTraffic::SpawnParked(float Dt)
{
	if ((ParkIn -= Dt) > 0 && !bRefill) return; ParkIn = 0.2f; const TArray<FSunsetSpot>& Spots = RoadTables.City->Parking; const FVector Me = Observer.Body; const int32 Most = FMath::RoundToInt(Tune::ParkedCars * ParkedDensity);
	for (auto It = Parked.CreateIterator(); It; ++It)
	{
		ASunsetVehicle* V = It.Value().Get(); const FVector P = Spots[It.Key()].Transform.GetLocation();
		if (!V) { TakenSpots.Add(It.Key()); It.RemoveCurrent(); continue; }
		const bool bTaken = V->GetDriver() || V->bPlayerOwned || (V->GetRootComponent() && FVector::DistSquared2D(V->GetActorLocation(), P) > 150 * 150);
		if (bTaken) { TakenSpots.Add(It.Key()); if (!Loose.ContainsByPredicate([V](const FLoose& L) { return L.Vehicle == V; })) { FLoose L; L.Vehicle = V; L.Plan = 1; Loose.Add(L); } It.RemoveCurrent(); continue; }
		const float D = float(FVector::Dist2D(P, Me)); if (V->bKeep) continue;
		if (D > Tune::ParkRemove || (Parked.Num() > Most && !Observer.CanSee(GetWorld(), P, 300))) { V->Destroy(); It.RemoveCurrent(); }
	}
	// which cars belong there now: near ones, those ahead before those behind, the street before the car park. The same car always stands in the same spot
	struct FWish { float Score; int32 Spot; }; static TArray<FWish> Wish; Wish.Reset(); const FVector2D Look(Observer.Dir.GetSafeNormal2D());
	for (int32 I = 0; I < Spots.Num(); ++I)
	{
		const FSunsetSpot& S = Spots[I]; const FVector2D To(S.Transform.GetLocation() - Me); const float D = float(To.Size()); if (D > Tune::ParkNear || TakenSpots.Contains(I)) continue;
		if (FRandomStream(I * 7919 + 13).FRand() > (S.Kind == TEXT("driveway") ? 0.6f : S.Kind == TEXT("street") ? 0.44f : 0.3f)) continue; Wish.Add({ D * (1.55f - 0.55f * float(To | Look) / FMath::Max(1.f, D)) * (S.Kind == TEXT("street") ? 1.f : 1.5f), I });
	}
	Wish.Sort([](const FWish& A, const FWish& B) { return A.Score < B.Score; }); const int32 Take = FMath::Min(Most, Wish.Num()); int32 Made = 0;
	if (Parked.Num() >= Most) for (int32 N = Wish.Num() - 1; N >= Take + 6; --N) if (const auto* Car = Parked.Find(Wish[N].Spot)) if (ASunsetVehicle* V = Car->Get(); V && !V->bKeep && !Observer.CanSee(GetWorld(), V->GetActorLocation(), 300)) { V->Destroy(); Parked.Remove(Wish[N].Spot); ParkIn = 0.08f; break; }		// make room for a better one
	for (int32 N = 0; N < Take && Parked.Num() < Most && Made < (bRefill ? 4 : 1); ++N)
	{
		const int32 I = Wish[N].Spot; if (Parked.Contains(I)) continue; const FSunsetSpot& S = Spots[I]; const FVector P = S.Transform.GetLocation(); if (IsQuiet(P) || !SpotFree(P, 80) || (!bRefill && FVector::Dist2D(P, Me) < Tune::ParkSeenOk && Observer.CanSee(GetWorld(), P, 300))) continue;
		FRandomStream Hash(I * 7919 + 13); Hash.FRand(); const FName Model = PickModel(Hash); const FSunsetVehicleSpec* Spec = ASunsetVehicle::FindSpec(Model); if (Spec && Spec->Class == TEXT("taxi") && Hash.FRand() < 0.6f) continue;
		FTransform T = S.Transform; if (S.Kind == TEXT("lot") && Hash.FRand() < 0.35f) T.SetRotation(T.GetRotation() * FQuat(FVector::UpVector, UE_PI)); T.AddToTranslation(T.GetRotation().GetRightVector() * Hash.FRandRange(-9, 9) + T.GetRotation().GetForwardVector() * Hash.FRandRange(-22, 22));
		if (ASunsetVehicle* V = Make(Model, T, ESunsetVehicleMode::Parked, PickPaint(Hash, Model))) { Parked.Add(I, V); ++Made; ParkIn = 0.08f; }		// more to come
	}
}

/** People inside cars near the player. */
void USunsetTraffic::KeepDrivers(float Dt)
{
	if ((DriverIn -= Dt) > 0) return; DriverIn = 0.12f; USunsetCrowd* Crowd = USunsetCrowd::Get(this); if (!Crowd) return; int32 Made = 0;
	for (FLoose& L : Loose)		// scared drivers and cars on their way back to a lane
		if (ASunsetVehicle* V = L.Vehicle.Get(); V && (L.Plan == 2 || L.Plan == 5) && !L.Driver.IsValid() && !V->GetDriver() && Made < 2 && FVector::DistSquared2D(V->GetActorLocation(), Observer.Body) < FMath::Square(Tune::PeopleInCars)) { L.Driver = Crowd->MakeRider(V, 0); ++Made; }
	for (FSunsetTrafficCar& C : Cars)
	{
		ASunsetVehicle* V = C.Vehicle.Get(); if (!V) continue; const float D = float(FVector::Dist2D(C.Pos, Observer.Body));
		if (D > Tune::PeopleInCars * 1.25f) { for (TWeakObjectPtr<ASunsetPerson>* P : { &C.Driver, &C.Passenger }) if (P->IsValid()) { Crowd->Retire(P->Get()); *P = nullptr; } if (V->GetDriver()) V->SetDriver(nullptr); }
		else if (D < Tune::PeopleInCars && !C.Driver.IsValid() && Made++ < 2) { C.Driver = Crowd->MakeRider(V, 0); if (C.Rng.FRand() < 0.28f || V->GetSpec().Class == TEXT("taxi")) C.Passenger = Crowd->MakeRider(V, V->GetSpec().Class == TEXT("taxi") ? 3 : 1); }
	}
}

// ------------------------------------------------------------------ cars that left the lanes
void USunsetTraffic::Loosen(int32 I, float HitSpeed)
{
	FSunsetTrafficCar C = Cars[I]; Cars.RemoveAtSwap(I); FillLanes(); ASunsetVehicle* V = C.Vehicle.Get(); if (!V) return;
	V->SetHorn(false); V->SetTurnSignal(0); V->SetMode(ESunsetVehicleMode::Physics);
	FLoose L; L.Vehicle = V; L.Driver = C.Driver; L.Passenger = C.Passenger; L.Hit = HitSpeed; L.DecideIn = C.Rng.FRandRange(0.7f, 1.6f); Loose.Add(L);
}

void USunsetTraffic::Release(ASunsetVehicle* Vehicle)
{
	const int32 I = Cars.IndexOfByPredicate([Vehicle](const FSunsetTrafficCar& C) { return C.Vehicle == Vehicle; }); if (I != INDEX_NONE) { Loosen(I, 0.f); if (const ASunsetCharacter* Me = ASunsetCharacter::Get(this); Me && !Me->IsDriving() && FVector::DistSquared2D(Me->GetActorLocation(), Vehicle->GetActorLocation()) < 450 * 450) Loose.Last().DecideIn = 4.5f; }		// he is about to be pulled out: wait for it
}

ASunsetPerson* USunsetTraffic::EjectDriver(ASunsetVehicle* Vehicle, AActor* Because)
{
	Release(Vehicle); FLoose* L = Loose.FindByPredicate([Vehicle](const FLoose& X) { return X.Vehicle == Vehicle; }); USunsetCrowd* Folk = USunsetCrowd::Get(this);
	if (L && L->Passenger.IsValid()) { ASunsetPerson* Q = L->Passenger.Get(); L->Passenger = nullptr; Q->LeaveVehicle(); if (Folk) Folk->React(Q, Because, ESunsetReaction::Scared); }
	if (!Vehicle || !L || L->Plan != 0) return nullptr;
	if (USunsetTrafficDriver* D = Vehicle->FindComponentByClass<USunsetTrafficDriver>()) D->DestroyComponent();
	L->Plan = 1; USunsetCrowd* Crowd = USunsetCrowd::Get(this); ASunsetPerson* P = L->Driver.Get(); if (!P && Crowd) P = Crowd->MakeRider(Vehicle, 0);
	if (P) { P->LeaveVehicle(); if (Crowd) Crowd->React(P, Because, ESunsetReaction::Robbed); } L->Driver = nullptr; return P;
}

void USunsetTraffic::OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh)
{
	if (Kmh < 5) return;
	for (AActor* A : { static_cast<AActor*>(V), Other }) { const int32 I = Cars.IndexOfByPredicate([A](const FSunsetTrafficCar& C) { return C.Vehicle.Get() == A; }); if (I != INDEX_NONE) Loosen(I, Kmh); else if (FLoose* L = Loose.FindByPredicate([A](const FLoose& X) { return X.Vehicle.Get() == A; })) L->Hit = FMath::Max(L->Hit, Kmh); }
}

void USunsetTraffic::OnEntered(ASunsetVehicle* V)
{
	if (!V) return; EjectDriver(V, ASunsetCharacter::Get(this));
	if (!V->bPlayerOwned && !V->bPolice && !Loose.ContainsByPredicate([V](const FLoose& L) { return L.Vehicle == V; })) { FLoose L; L.Vehicle = V; L.Plan = 1; Loose.Add(L); }
}

void USunsetTraffic::OnPanic(const FVector& Where, float Radius, AActor*)
{
	for (FSunsetTrafficCar& C : Cars) if (FVector::DistSquared2D(C.Pos, Where) < FMath::Square(Radius) && C.Rng.FRand() < 0.6f) C.ScaredLeft = C.Rng.FRandRange(5, 14);
}

/** Back into the flow once it runs straight on a lane again. */
bool USunsetTraffic::Rejoin(FLoose& L, ASunsetVehicle* V)
{
	const FVector P = V->GetActorLocation(), F = V->GetActorForwardVector(); float S = 0, Off = 0; const int32 Id = V->IsWrecked() ? INDEX_NONE : RoadTables.City->NearestLane(P, S, F, 500); if (Id == INDEX_NONE) return false;
	const FSunsetLane& Ln = RoadTables.Lane(Id); FVector Dir; Ln.At(S, &Dir); Ln.Project(P, &Off); if (FMath::Abs(Off) > 70 || (Dir | F) < 0.99f || S > Ln.Length - 1500 || S < 500) return false; for (const FOcc& O : Occ[Id]) if (FMath::Abs(O.Mid - S) < 900) return false;
	FSunsetTrafficCar C; C.Rng.Initialize(Rng.RandHelper(MAX_int32)); C.Vehicle = V; C.Driver = L.Driver; C.Passenger = L.Passenger; const FVector Z = CarSize(V); C.Length = Z.X; C.Width = Z.Y; C.Base = Z.Z; C.Path.Start(Id, S); C.Path.Extend(RoadTables, 12000, C.Rng); C.Side = Off; C.Pos = P; C.Dir = F; C.V = FMath::Max(0.f, V->GetSpeedKmh() / 0.036f);
	if (USunsetTrafficDriver* Drv = V->FindComponentByClass<USunsetTrafficDriver>()) Drv->DestroyComponent(); V->SetMode(ESunsetVehicleMode::Kinematic); Cars.Add(MoveTemp(C)); FillLanes(); return true;
}

/** Cars that were hit, stolen or left: the driver decides what to do; wrecks and empty cars go when nobody looks. */
void USunsetTraffic::KeepLoose(float Dt)
{
	const ASunsetCharacter* Me = ASunsetCharacter::Get(this); USunsetCrowd* Crowd = USunsetCrowd::Get(this);
	for (int32 I = Loose.Num() - 1; I >= 0; --I)
	{
		FLoose& L = Loose[I]; ASunsetVehicle* V = L.Vehicle.Get(); if (!V || V->bPlayerOwned) { Loose.RemoveAtSwap(I); continue; }
		if (V->GetDriver() && V->GetDriver() == Me) { L.Age = 0; L.Plan = 1; continue; }
		L.Age += Dt; const FVector P = V->GetActorLocation(); const float D = float(FVector::Dist2D(P, Observer.Body)); USunsetTrafficDriver* Drv = V->FindComponentByClass<USunsetTrafficDriver>();
		if (L.Driver.IsValid() && L.Driver->GetState() != ESunsetPersonState::InCar) { L.Driver = nullptr; if (L.Plan == 0) L.Plan = 1; if (Drv) { Drv->DestroyComponent(); continue; } }		// pulled out by the player
		if (L.Plan == 0)
		{
			V->SetDriveInput(0, 0, true); if ((L.DecideIn -= Dt) > 0) continue;
			const float X = Rng.FRand(); L.Plan = V->IsWrecked() || V->GetHealth01() < 0.35f ? (X < 0.4f ? 3 : 4) : L.Hit < 14 ? (X < 0.94f || L.bCalm ? 5 : 3) : X < 0.38f ? 2 : X < 0.74f ? 3 : 4;
			AActor* By = const_cast<ASunsetCharacter*>(Me);
			if (L.Plan == 2) { Drv = USunsetTrafficDriver::Attach(V); Drv->FleeFrom(By, 85); if (Crowd && L.Driver.IsValid()) Crowd->Shout(L.Driver.Get(), ESunsetBark::Scared); }
			else if (L.Plan == 5) { Drv = USunsetTrafficDriver::Attach(V); Drv->bObeySignals = true; Drv->DriveLanes(38); if (Crowd && L.Driver.IsValid()) Crowd->Shout(L.Driver.Get(), ESunsetBark::Angry); }
			else if (Crowd && D < 9000) { ASunsetPerson* W = L.Driver.IsValid() ? L.Driver.Get() : Crowd->MakeRider(V, 0); if (W) { if (ASunsetPerson* Q = L.Passenger.Get()) { L.Passenger = nullptr; Q->LeaveVehicle(); Crowd->React(Q, By, ESunsetReaction::Scared); } V->SetTurnSignal(2); TWeakObjectPtr<USunsetCrowd> Cr = Crowd; TWeakObjectPtr<ASunsetPerson> Wk = W; TWeakObjectPtr<AActor> Bk = By; const ESunsetReaction Re = L.Plan == 3 ? ESunsetReaction::CarHit : ESunsetReaction::Scared; Crowd->Shout(W, L.Plan == 3 ? ESunsetBark::Angry : ESunsetBark::Scared); W->LeaveVehicle(true, [Cr, Wk, Bk, Re]() { if (Cr.IsValid() && Wk.IsValid()) Cr->React(Wk.Get(), Bk.Get(), Re); }); } L.Driver = nullptr; }
		}
		else if (((L.Plan == 5 && L.Age > 4) || (L.Plan == 2 && L.Age > 14)) && Rejoin(L, V)) { Loose.RemoveAtSwap(I); continue; }
		if (!V->bKeep && (D > Tune::RemoveAt || (L.Age > 25 && D > 7000 && !Observer.CanSee(GetWorld(), P, 300)))) { if (Crowd) for (ASunsetPerson* P2 : { L.Driver.Get(), L.Passenger.Get() }) if (P2) Crowd->Retire(P2); V->Destroy(); Loose.RemoveAtSwap(I); }
	}
}

/** The player presses the pedal and his car stands, because cars stand against it and wait for him, and he for them: after three seconds he can push them aside at walking pace. */
void USunsetTraffic::MakeRoom(float Dt)
{
	const ASunsetCharacter* Me = ASunsetCharacter::Get(this); ASunsetVehicle* Mine = Me && Me->IsDriving() ? Me->GetVehicle() : nullptr; if (!Mine || Mine->IsWrecked() || Mine->IsFlipped()) { PressFor = 0.f; return; }
	const float Pedal = Mine->GetThrottle(); const bool bPress = FMath::Abs(Pedal) > 0.3f; PressFor = FMath::Clamp(PressFor + (bPress && FMath::Abs(Mine->GetSpeedKmh()) < 5.f ? Dt : -Dt), 0.f, Tune::JamAfter + 1.5f); if (PressFor < Tune::JamAfter || !bPress) return;
	const USunsetWanted* W = USunsetWanted::Get(this); const bool bHunted = W && W->GetStars() > 0; const FVector2D Way = FVector2D(Mine->GetActorForwardVector()).GetSafeNormal() * (Pedal > 0.f ? 1. : -1.), Side(-Way.Y, Way.X);
	const auto Half = [](const ASunsetVehicle* V, const FVector2D& Ax) { const FVector2D F = FVector2D(V->GetActorForwardVector()).GetSafeNormal(); const FVector E = V->GetExtent(); return FMath::Abs(F | Ax) * E.X + FMath::Abs(FVector2D::CrossProduct(F, Ax)) * E.Y; };
	TArray<ASunsetVehicle*, TInlineAllocator<6>> Row; Row.Add(Mine); const TArray<ASunsetVehicle*> All = ASunsetVehicle::GetAll(GetWorld());
	for (int32 K = 0; K < Row.Num() && Row.Num() < 6; ++K) for (ASunsetVehicle* V : All)
	{
		if (!V || Row.Contains(V) || (V->bPolice && bHunted)) continue; const FVector D3 = V->GetActorLocation() - Row[K]->GetActorLocation(); const FVector2D D(D3); if (D.SizeSquared() > 900. * 900. || FMath::Abs(D3.Z) > 200.) continue;
		const double Gap = (D | Way) - Half(V, Way) - Half(Row[K], Way), Beside = FMath::Abs(D | Side) - Half(V, Side) - Half(Row[K], Side); if ((D | Way) < 0. || Gap > 70. || Beside > -12.) continue; Row.Add(V);
	}
	for (int32 K = 1; K < Row.Num(); ++K)
	{
		ASunsetVehicle* V = Row[K]; const int32 I = Cars.IndexOfByPredicate([V](const FSunsetTrafficCar& C) { return C.Vehicle == V; }); if (I != INDEX_NONE) { Loosen(I, 0.f); Loose.Last().DecideIn = 4.f; Loose.Last().bCalm = true; } if (V->GetMode() != ESunsetVehicleMode::Physics) V->SetMode(ESunsetVehicleMode::Physics);
		if (UPrimitiveComponent* B = Cast<UPrimitiveComponent>(V->GetRootComponent()); B && B->IsSimulatingPhysics()) { const FVector Vel = B->GetPhysicsLinearVelocity(), Dir(Way, 0.); if (const double Now = Vel | Dir; Now < Tune::PushPace) B->SetPhysicsLinearVelocity(Vel + Dir * (Tune::PushPace - Now)); }
	}
}

void USunsetTraffic::ClearArea(const FVector& Where, float Radius)
{
	auto Near = [&](const FVector& P) { return FVector::DistSquared2D(P, Where) < Radius * Radius; }; Quiet.Add({ Where, Radius, 25.f }); USunsetCrowd* Crowd = USunsetCrowd::Get(this);
	for (int32 I = Cars.Num() - 1; I >= 0; --I) if (Near(Cars[I].Pos)) { if (ASunsetVehicle* V = Cars[I].Vehicle.Get(); V && !V->bKeep) { for (ASunsetPerson* P : { Cars[I].Driver.Get(), Cars[I].Passenger.Get() }) if (P && Crowd) Crowd->Retire(P); V->Destroy(); Cars.RemoveAtSwap(I); } }
	for (int32 I = Loose.Num() - 1; I >= 0; --I) if (ASunsetVehicle* V = Loose[I].Vehicle.Get(); V && !V->bKeep && !V->bPlayerOwned && !V->GetDriver() && Near(V->GetActorLocation())) { V->Destroy(); Loose.RemoveAtSwap(I); }
	for (auto It = Parked.CreateIterator(); It; ++It) if (Near(RoadTables.City->Parking[It.Key()].Transform.GetLocation())) if (ASunsetVehicle* V = It.Value().Get(); !V || !V->bKeep) { if (V) V->Destroy(); It.RemoveCurrent(); }
	if (RoadTables.IsReady()) FillLanes();
}
