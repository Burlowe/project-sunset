#include "AI/SunsetTrafficDriver.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "Core/SunsetCity.h"
#include "Engine/World.h"
#include "Vehicles/SunsetVehicle.h"

namespace Wheel
{
	constexpr float MaxSteer = 34.f;			// degrees at the front wheels for Steer = 1
	constexpr float LookBase = 420, LookPerSpeed = 0.42f, LookMax = 2400;	// how far ahead the driver aims
	constexpr float Brake = 520;				// cm/s2 planned before bends
	constexpr float DirectWithin = 4500;		// chase straight at him inside this
	constexpr float AsideMost = 560, AsideWide = 950;	// how far beside his line he goes to pass something; after being hemmed in
	constexpr float Patience = 3.5f, PatienceChase = 1.5f;	// seconds hemmed in before he backs up or pushes
}

USunsetTrafficDriver::USunsetTrafficDriver() { PrimaryComponentTick.bCanEverTick = true; PrimaryComponentTick.TickGroup = TG_PrePhysics; }

USunsetTrafficDriver* USunsetTrafficDriver::Attach(ASunsetVehicle* V)
{
	if (!V) return nullptr; if (USunsetTrafficDriver* D = V->FindComponentByClass<USunsetTrafficDriver>()) return D;
	USunsetTrafficDriver* D = NewObject<USunsetTrafficDriver>(V); D->Rng.Initialize(int32(V->GetUniqueID())); D->KinV = FMath::Max(0.f, V->GetSpeedKmh() / 0.036f); V->AddInstanceComponent(D); D->RegisterComponent(); return D;
}

void USunsetTrafficDriver::DriveLanes(float Kmh) { Task = ESunsetDrive::Lanes; Speed = Kmh; Target = nullptr; Path = FSunsetLanePath(); bArrived = false; PlanIn = 0; }
void USunsetTrafficDriver::DriveTo(const FVector& G, float Kmh, float StopWithin) { Task = ESunsetDrive::To; Goal = G; Speed = Kmh; Within = StopWithin; Target = nullptr; bArrived = false; PlanIn = 0; Path = FSunsetLanePath(); }
void USunsetTrafficDriver::Chase(AActor* T, float Kmh, float KeepDistance) { if (Task != ESunsetDrive::Chase || Target != T) { Path = FSunsetLanePath(); PlanIn = 0; } Task = ESunsetDrive::Chase; Target = T; Speed = Kmh; Keep = KeepDistance; bArrived = false; if (Skill < 1.6f) Skill = 1.6f; }
void USunsetTrafficDriver::FleeFrom(AActor* From, float Kmh) { Task = ESunsetDrive::Flee; Target = From; Speed = Kmh; Path = FSunsetLanePath(); PlanIn = 0; bArrived = false; if (Skill < 1.5f) Skill = 1.5f; }
void USunsetTrafficDriver::Stop() { Task = ESunsetDrive::Stop; }
float USunsetTrafficDriver::GetGoalDistance() const { const AActor* T = Target.Get(); return GetOwner() ? float(FVector::Dist2D(GetOwner()->GetActorLocation(), T ? T->GetActorLocation() : Goal)) : 0.f; }

void USunsetTrafficDriver::PlanRoute()
{
	const USunsetTraffic* T = USunsetTraffic::Get(this); const USunsetCity* City = USunsetCity::Get(this); if (!T || !T->Roads().IsReady()) { Path = FSunsetLanePath(); return; }
	const FSunsetRoads& R = T->Roads(); const FVector Pos = GetOwner()->GetActorLocation(), Fwd = GetOwner()->GetActorForwardVector(); const AActor* Tg = Target.Get();
	if (Task == ESunsetDrive::Lanes || Task == ESunsetDrive::Flee)
	{
		if (Path.IsValid()) { float Off; Path.Extend(R, 14000, Rng); R.Lane(Path.Lanes[0]).Project(Pos, &Off); if (FMath::Abs(Off) < 700) return; }
		float S = 0; const int32 L = City->NearestLane(Pos, S, Fwd); if (L == INDEX_NONE) return; Path.Start(L, S);
		if (Task == ESunsetDrive::Flee && Tg) { const FVector Away = Pos + (Pos - Tg->GetActorLocation()).GetSafeNormal2D() * 30000; Path.Extend(R, 14000, Rng, &Away); } else Path.Extend(R, 14000, Rng);
		return;
	}
	if (Path.Lanes.Num() > 1 && R.Lane(Path.Lanes[0]).bJunction) { float Off; R.Lane(Path.Lanes[0]).Project(Pos, &Off); if (FMath::Abs(Off) < 450) return; }		// finish the turn first: in the middle of a junction the nearest lane is any lane
	const FVector To = Tg ? Tg->GetActorLocation() + Tg->GetVelocity() * 0.7f : Goal; float A = 0, B = 0; const int32 LA = City->NearestLane(Pos, A, Fwd), LB = City->NearestLane(To, B, Tg ? Tg->GetVelocity() : FVector::ZeroVector); if (LA == INDEX_NONE || LB == INDEX_NONE) return;
	if (LA == LB && B >= A) { Path.Start(LA, A); Path.Extend(R, 6000, Rng); return; }
	const TArray<int32> Way = City->FindRoute(LA, A, LB); if (Way.Num()) Path.Follow(R, Way, Pos); else { Path.Start(LA, A); Path.Extend(R, 9000, Rng, &To); }
}

FString USunsetTrafficDriver::Describe() const { return FString::Printf(TEXT("task %d direct %d want %.0f free %.0f aside %.0f/%.0f stuck %.1f held %.1f back %.1f push %.1f"), int32(Task), bDirect, LastWant * 0.036f, FMath::Min(LastFree, 9999.f), Aside, AsideGoal, StuckFor, Held, FMath::Max(0.f, BackFor), FMath::Max(0.f, PushFor)); }

/** Free distance along my way (the lanes with their bends, or the straight line to the target), at the side offset I drive with.
 *  Also decides how far beside that way to drive so that everything on it is passed: AsideGoal, right positive. */
float USunsetTrafficDriver::Obstacles(const FVector& Pos, const FVector& Fwd, float V, const FSunsetRoads* R, const FVector& Aim)
{
	AsideGoal = 0; bRearBlocked = false; const USunsetTraffic* T = USunsetTraffic::Get(this); if (!T) return 1e9f; const FVector Size = USunsetTraffic::CarSize(Cast<ASunsetVehicle>(GetOwner())); const FVector2D P0(Pos), F(Fwd); const float Look = 700 + V * 1.3f, Half = float(Size.X) * 0.5f, Wide = float(Size.Y) * 0.5f; float Free = 1e9f;
	constexpr int32 Most = 30; constexpr float Step = 160; FVector2D Way[Most], WayDir[Most]; const int32 Ways = FMath::Min(Most, FMath::CeilToInt((Look + Half + 500) / Step)); const FVector2D Straight = FVector2D(Aim - Pos).GetSafeNormal();
	for (int32 I = 0; I < Ways; ++I) { if (R) { FVector D; Way[I] = FVector2D(Path.Sample(*R, (I - 2) * Step, &D)); WayDir[I] = FVector2D(D).GetSafeNormal(); } else { Way[I] = P0 + Straight * ((I - 2) * Step); WayDir[I] = Straight; } }
	struct FBlock { float Lat, Need; }; TArray<FBlock, TInlineAllocator<16>> Blocks;
	auto See = [&](const FVector2D& P, const FVector2D& Vel, const FVector2D& Ax, float HL, float HW, const AActor* Who, bool bPerson)
	{
		if (Who == GetOwner() || (Who == Target.Get() && Task == ESunsetDrive::Chase)) return; const FVector2D D = P - P0; if (D.SizeSquared() > FMath::Square(Look + HL + 600)) return;
		int32 At = 0; double Near = 1e18; for (int32 I = 0; I < Ways; ++I) if (const double Q = FVector2D::DistSquared(P, Way[I]); Q < Near) { Near = Q; At = I; }
		const FVector2D L = WayDir[At]; const float Co = FMath::Abs(float(Ax | L)), Si = FMath::Sqrt(FMath::Max(0.f, 1 - Co * Co)), EL = bPerson ? HL : Co * HL + Si * HW, EW = bPerson ? HW : Si * HL + Co * HW, Need = EW + Wide + (bPerson ? 70 : WideFor > 0 ? 14 : 40);
		const float Ab = (At - 2) * Step + float((P - Way[At]) | L), Lat = float(FVector2D::CrossProduct(L, P - Way[At])), Ahead = Ab - EL - Half, VL = float(Vel | L);
		if (Ab > 0 && Ahead < Look && FMath::Abs(Lat - Aside) < Need - 15 && (V - VL > 60 || Ahead < 300)) Free = FMath::Min(Free, FMath::Max(0.f, Ahead));
		if (Ab > -(EL + Half + 90) && Ahead < Look && V + 150 - VL > 0) Blocks.Add({ Lat, Need });
		// right at my bumpers, wherever the way goes
		const float A = float(D | F), S = float(FVector2D::CrossProduct(F, D)), Cf = FMath::Abs(float(Ax | F)), Sf = FMath::Sqrt(FMath::Max(0.f, 1 - Cf * Cf)), FL = bPerson ? HL : Cf * HL + Sf * HW, FW = bPerson ? HW : Sf * HL + Cf * HW; if (FMath::Abs(S) > FW + Wide) return;
		if (A > 0 && A - FL - Half < 70 + V * 0.3f) Free = FMath::Min(Free, FMath::Max(0.f, A - FL - Half)); if (A < 0 && -A - FL - Half < 260) bRearBlocked = true;
	};
	for (const FSunsetTrafficCar& C : T->GetCars()) See(FVector2D(C.Pos), FVector2D(C.Dir * C.V), FVector2D(C.Dir), C.Length * 0.5f, C.Width * 0.5f, C.Vehicle.Get(), false);
	for (const FSunsetRoadBody& B : T->GetBodies()) See(B.P, B.V, B.Ax, B.HalfL, B.HalfW, B.Who, B.bPerson);
	for (const FSunsetRoadBody& B : T->GetParkedBodies()) See(B.P, B.V, B.Ax, B.HalfL, B.HalfW, B.Who, false);
	auto Clear = [&](float Lat) { for (const FBlock& B : Blocks) if (FMath::Abs(B.Lat - Lat) < B.Need) return false; return true; };
	if (Clear(0)) return Free;
	float Best = 1e9f;		// the nearest free track beside the way; what is already begun is kept
	for (const FBlock& B : Blocks) for (const float Side : { -1.f, 1.f }) { const float Lat = B.Lat + Side * (B.Need + 12), Price = FMath::Abs(Lat) + FMath::Abs(Lat - Aside) * 0.6f; if (FMath::Abs(Lat) < (WideFor > 0 ? Wheel::AsideWide : Wheel::AsideMost) && Price < Best && Clear(Lat)) { Best = Price; AsideGoal = Lat; } }
	return Free;
}

void USunsetTrafficDriver::Apply(ASunsetVehicle* Car, float Throttle, float Steer, bool bHand, float Dt)
{
	if (Car->GetMode() != ESunsetVehicleMode::Kinematic) { Car->SetDriveInput(Throttle, Steer, bHand); return; }
	const FVector Size = USunsetTraffic::CarSize(Car); KinSteer = FMath::FInterpConstantTo(KinSteer, Steer * Wheel::MaxSteer, Dt, 90); KinV = FMath::Clamp(KinV + (Throttle >= 0 ? Throttle * 520 : Throttle * (KinV > 0 ? 850 : 350)) * Dt - KinV * 0.02f * Dt, -500.f, 6000.f); if (bHand) KinV = FMath::FInterpConstantTo(KinV, 0, Dt, 800);
	FRotator Rot(0, Car->GetActorRotation().Yaw, 0); const float Grip = FMath::Min(1.f, 900.f * float(Size.Z) / FMath::Max(1.f, KinV * KinV * FMath::Abs(FMath::Tan(FMath::DegreesToRadians(KinSteer))))); Rot.Yaw += FMath::RadiansToDegrees(KinV * Dt * FMath::Tan(FMath::DegreesToRadians(KinSteer)) / float(Size.Z)) * Grip;
	const FVector Vel = Rot.Vector() * KinV; Car->MoveKinematic(Car->GetActorLocation() + Vel * Dt, Rot, Vel, KinSteer, Throttle < -0.1f);
}

void USunsetTrafficDriver::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* F)
{
	Super::TickComponent(Dt, TickType, F); ASunsetVehicle* Car = Cast<ASunsetVehicle>(GetOwner()); if (!Car || Dt <= 0 || Task == ESunsetDrive::None) return;
	if (Car->IsWrecked()) { Car->SetDriveInput(0, 0, true); return; }
	const FVector Pos = Car->GetActorLocation(), Fwd = Car->GetActorForwardVector().GetSafeNormal2D(), Right(-Fwd.Y, Fwd.X, 0); const float V = Car->GetMode() == ESunsetVehicleMode::Kinematic ? KinV : Car->GetSpeedKmh() / 0.036f;
	if (Task == ESunsetDrive::Stop) { Apply(Car, V > 60 ? -0.8f : 0.f, 0, V < 100, Dt); return; }
	const USunsetTraffic* T = USunsetTraffic::Get(this); const FSunsetRoads* R = T && T->Roads().IsReady() ? &T->Roads() : nullptr; const AActor* Tg = Target.Get(); if (Task == ESunsetDrive::Chase && !Tg) { Stop(); return; }
	const float GoalDist = GetGoalDistance();
	if ((PlanIn -= Dt) <= 0) { PlanIn = Task == ESunsetDrive::Chase ? 0.8f : 1.2f; PlanRoute(); }
	bDirect = !R || !Path.IsValid() || ((Task == ESunsetDrive::Chase && GoalDist < Wheel::DirectWithin) || (Task == ESunsetDrive::To && GoalDist < 1600));
	if (Task == ESunsetDrive::Chase && bDirect && R)		// a house between us: keep to the streets
	{
		FHitResult H; if (GetWorld()->LineTraceSingleByObjectType(H, Pos + FVector(0, 0, 120), Tg->GetActorLocation() + FVector(0, 0, 60), FCollisionObjectQueryParams(ECC_WorldStatic)) && Path.IsValid()) bDirect = false;
	}
	float Want = Speed / 0.036f; const float Ahead = FMath::Min(Wheel::LookBase + FMath::Max(0.f, V) * Wheel::LookPerSpeed, Wheel::LookMax); FVector Aim;
	if (bDirect)
	{
		const FVector TV = Tg ? Tg->GetVelocity() : FVector::ZeroVector; const float Lead = FMath::Clamp(GoalDist / FMath::Max(800.f, V + 200), 0.f, 1.2f); Aim = (Tg ? Tg->GetActorLocation() : Goal) + TV * Lead;
		if (Task == ESunsetDrive::To) { Want = FMath::Min(Want, FMath::Sqrt(2 * 320 * FMath::Max(0.f, GoalDist - Within * 0.5f))); if (GoalDist < Within) bArrived = true; }
		else if (Keep > 0) Want = FMath::Min(Want, float(TV.Size()) + FMath::Max(0.f, GoalDist - Keep) * 1.1f);
	}
	else
	{
		float Off; float Best = 1e9f; int32 K = 0; for (int32 I = 0; I < FMath::Min(3, Path.Lanes.Num()); ++I) { const float S = R->Lane(Path.Lanes[I]).Project(Pos, &Off); if (FMath::Abs(Off) + I * 20 < Best) { Best = FMath::Abs(Off) + I * 20; K = I; Path.S = S; } } while (K-- > 0) { Path.Prev = Path.Lanes[0]; Path.Lanes.RemoveAt(0); }
		Aim = Path.Sample(*R, Ahead); Want = FMath::Min(Want, Path.SpeedCap(*R, Wheel::Brake, Skill));
		if (Task == ESunsetDrive::Lanes || Task == ESunsetDrive::To) Want = FMath::Min(Want, R->Lane(Path.Lanes[0]).SpeedLimit / 0.036f * Skill);
		if (bObeySignals && !T->LaneOpen(Path.Lanes[0])) { const float ToLine = R->Lane(Path.Lanes[0]).Length - Path.S - 280; if (ToLine > -50) Want = FMath::Min(Want, FMath::Sqrt(2 * 350 * FMath::Max(0.f, ToLine))); }
		if (const FSunsetLane& Ln = R->Lane(Path.Lanes[0]); bObeySignals && Ln.bStopSign && StoppedAt != Ln.Id)
		{
			const float ToLine = Ln.Length - Path.S - 280; if (ToLine > -50) Want = FMath::Min(Want, FMath::Sqrt(2 * 350 * FMath::Max(0.f, ToLine))); if (ToLine < 200 && V < 60) StopFor += Dt;
			bool bFree = StopFor > 0.8f; if (bFree && StopFor < 12 && Path.Lanes.Num() > 1) for (const FSunsetLaneExtra::FZone& Z : R->Extra[Path.Lanes[1]].Zones) for (const FSunsetTrafficCar& C : T->GetCars())
				if (!Z.bSameStart && (C.Path.Lanes[0] == Z.Other || (C.Path.Lanes.Num() > 1 && C.Path.Lanes[1] == Z.Other && (C.bHold || (C.V > 250 && R->Lane(C.Path.Lanes[0]).Length - C.Path.S < C.V * 2.5f && T->LaneOpen(C.Path.Lanes[0])))))) bFree = false;
			if (bFree) { StopFor = 0; StoppedAt = Ln.Id; }
		}
		else if (!Ln.bStopSign && !Ln.bJunction) StoppedAt = INDEX_NONE;
		if (Task == ESunsetDrive::To && GoalDist < 4000) Want = FMath::Min(Want, FMath::Sqrt(2 * 320 * FMath::Max(100.f, GoalDist - Within)));
	}
	if (bArrived && Task == ESunsetDrive::To) { Apply(Car, V > 50 ? -0.7f : 0.f, 0, V < 120, Dt); return; }
	FVector LineDir = (Aim - Pos).GetSafeNormal2D(); const float Free = Obstacles(Pos, Fwd, FMath::Max(0.f, V), bDirect ? nullptr : R, Aim); if (!bOvertake || bObeySignals) AsideGoal = 0; if (bDirect && GoalDist < 1400) AsideGoal = FMath::Clamp(AsideGoal, -250.f, 250.f);
	Aside = FMath::FInterpConstantTo(Aside, AsideGoal, Dt, FMath::Clamp(FMath::Abs(V) * 0.45f, 140.f, 520.f)); if (!bDirect) Path.Sample(*R, Ahead, &LineDir); Aim += FVector(-LineDir.Y, LineDir.X, 0) * Aside;
	if (Free < 1e8f) Want = FMath::Min(Want, FMath::Sqrt(2 * 420 * FMath::Max(0.f, Free - (AsideGoal != 0 ? 40.f : 260.f))) + (AsideGoal != 0 ? 260.f : 0.f));		// slow enough to stop, or to swing round it
	// hemmed in: back up and look for a wider gap; no room behind either: push
	WideFor -= Dt; Held = !bObeySignals && Want < 80 && FMath::Abs(V) < 70 && BackFor <= 0 ? Held + Dt : FMath::Max(0.f, Held - Dt);
	if (Held > (Task == ESunsetDrive::Chase || Task == ESunsetDrive::Flee ? Wheel::PatienceChase : Wheel::Patience)) { Held = 0; WideFor = 8; if (bRearBlocked) PushFor = 1.6f; else { BackFor = 1.2f; BackSteer = Rng.FRand() < 0.5f ? -0.5f : 0.5f; } }
	if (PushFor > 0) { PushFor -= Dt; Want = FMath::Max(Want, 340.f); }
	LastWant = Want; LastFree = Free;
	const FVector To = Aim - Pos; const float X = float(To | Fwd), Y = float(To | Right), L2 = FMath::Max(1.f, X * X + Y * Y); const FVector Size = USunsetTraffic::CarSize(Car);
	float Steer = FMath::RadiansToDegrees(FMath::Atan(2 * float(Size.Z) * Y / L2)) / Wheel::MaxSteer; if (X < 0) { Steer = Y >= 0 ? 1.f : -1.f; Want = FMath::Min(Want, 600.f); }		// pure pursuit; behind me: turn round
	Steer = FMath::Clamp(Steer, -1.f, 1.f); float Throttle = FMath::Clamp((Want - V) / 260.f, -1.f, 1.f); if (Throttle > 0 && FMath::Abs(Steer) > 0.6f && V > 900) Throttle *= 0.5f; if (Throttle < 0 && V < 60 && Want > 20) Throttle = 0;
	// stuck against something: back out with the wheel the other way
	if (BackFor > 0) { BackFor -= Dt; Apply(Car, V > 100 ? -1.f : -0.65f, BackSteer, false, Dt); return; }
	StuckFor = Want > 200 && FMath::Abs(V) < 70 ? StuckFor + Dt : FMath::Max(0.f, StuckFor - Dt * 2); if (StuckFor > 1.7f) { StuckFor = 0; BackFor = Rng.FRandRange(1.0f, 1.7f); BackSteer = FMath::Abs(Steer) > 0.15f ? -FMath::Sign(Steer) : Rng.FRand() < 0.5f ? -0.8f : 0.8f; }
	Apply(Car, Throttle, Steer, false, Dt);
}
