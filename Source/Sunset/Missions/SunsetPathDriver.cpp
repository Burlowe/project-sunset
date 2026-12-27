#include "Missions/SunsetPathDriver.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Missions/SunsetMissionData.h"
#include "Vehicles/SunsetVehicle.h"

/** How the rivals drive. */
namespace SunsetDriver
{
	constexpr float Preview = 1.2f, PreviewTime = 0.24f;					// the direction of the road is read this far ahead: metres + seconds of driving
	constexpr float LineGain = 1.7f;										// pull back to the line; stronger when slow
	constexpr float SteerGain = 1.9f;										// full lock at about 30 degrees off
	constexpr float ThrottleGain = 0.45f, BrakeGain = 0.30f;				// per m/s of error
	constexpr float Overtake = 330.f;										// cm to the side to pass another car
}

int32 FSunsetTrack::Index(float D) const
{
	const int32 N = Points.Num(), I = FMath::FloorToInt(D / Gap); return bLoop ? ((I % N) + N) % N : FMath::Clamp(I, 0, N - 2);
}
FVector FSunsetTrack::At(float D, FVector* OutDir) const
{
	const int32 N = Points.Num(); if (N < 2) return N ? Points[0] : FVector::ZeroVector;
	if (!bLoop) D = FMath::Clamp(D, 0.f, Length() - 1.f);
	const int32 I = Index(D), J = (I + 1) % N; if (OutDir) *OutDir = (Points[J] - Points[I]).GetSafeNormal2D();
	return FMath::Lerp(Points[I], Points[J], FMath::Frac(D / Gap));
}
float FSunsetTrack::SpeedAt(float D) const { return Speed.Num() ? Speed[Index(D)] : 10.f; }
float FSunsetTrack::Nearest(const FVector& P, float Guess, float Window) const
{
	float Best = Guess, BD = TNumericLimits<float>::Max();
	for (float D = Guess - Window * 0.4f; D <= Guess + Window; D += Gap)
	{
		if (!bLoop && (D < 0 || D > Length())) continue;
		FVector Dir; const FVector A = At(D, &Dir); const float X = FMath::Clamp(float((P - A) | Dir), 0.f, Gap), Q = float(FVector::DistSquared2D(P, A + Dir * X)); if (Q < BD) { BD = Q; Best = D + X; }
	}
	return Best;
}
TArray<FVector> FSunsetTrack::Even(const TArray<FVector>& In, bool bLoop)
{
	TArray<FVector> Out; if (In.Num() < 2) return In; float Carry = 0.f;
	for (int32 I = 0; I < (bLoop ? In.Num() : In.Num() - 1); ++I) { const FVector A = In[I], B = In[(I + 1) % In.Num()]; const float L = float(FVector::Dist(A, B)); float D = Carry; for (; D < L; D += Gap) Out.Add(FMath::Lerp(A, B, D / L)); Carry = D - L; }
	if (!bLoop) Out.Add(In.Last()); return Out;
}
void FSunsetTrack::Set(const TArray<FVector>& InPoints, bool bInLoop, float TopMs, float Lateral, float Brake, bool bStopAtEnd)
{
	Points = InPoints; bLoop = bInLoop; const int32 N = Points.Num(); Speed.Init(TopMs, N); if (N < 5) return;
	const auto P = [&](int32 I) { return FVector2D(Points[bLoop ? ((I % N) + N) % N : FMath::Clamp(I, 0, N - 1)]) * 0.01; };
	for (int32 I = 0; I < N; ++I)
	{
		const FVector2D A = P(I - 2), B = P(I), C = P(I + 2); const double Area = FMath::Abs(FVector2D::CrossProduct(B - A, C - A)), Curve = 2.0 * Area / FMath::Max(0.01, FVector2D::Distance(A, B) * FVector2D::Distance(B, C) * FVector2D::Distance(A, C));
		Speed[I] = FMath::Clamp(float(FMath::Sqrt(Lateral / FMath::Max(Curve, 1e-4))), 6.f, TopMs);
	}
	if (bStopAtEnd) for (int32 I = N - 2; I < N; ++I) Speed[I] = 0.f;
	// brake in time for what comes
	const float Step = 2.f * Brake * Gap * 0.01f;
	for (int32 K = bLoop ? 2 * N - 1 : N - 2; K >= 0; --K) { const int32 I = K % N; Speed[I] = FMath::Min(Speed[I], FMath::Sqrt(FMath::Square(Speed[(I + 1) % N]) + Step)); }
}

void FSunsetPathDriver::Start(ASunsetVehicle* InCar, const FSunsetTrack* InTrack, float InAlong, float InLane) { *this = FSunsetPathDriver(); Car = InCar; Track = InTrack; Along = InAlong; Lane = Shift = InLane; }

void FSunsetPathDriver::PutBack()
{
	FVector Dir; const FVector P = Track->At(Along + 300.f, &Dir); ASunsetVehicle* V = Car.Get();
	V->SetActorTransform(FTransform(Dir.Rotation(), FSunsetPlace::Ground(V->GetWorld(), P) + FVector(0, 0, 12)), false, nullptr, ETeleportType::ResetPhysics); Tries = 0; StuckTime = 0.f;
}

void FSunsetPathDriver::Think(float Dt, float& Throttle, float& Steer)
{
	ASunsetVehicle* V = Car.Get(); Throttle = Steer = 0.f; if (!V || !Track || Track->Points.Num() < 5) return;
	const FVector Pos = V->GetActorLocation(); Along = Track->Nearest(Pos, Along); const float Speed = V->GetSpeedKmh() / 3.6f;
	// what is ahead?
	if ((LookIn -= Dt) <= 0.f)
	{
		LookIn = 0.12f; Blocked = 1.f; float WantShift = Lane; FHitResult H; FCollisionQueryParams Q(NAME_None, false, V); FCollisionObjectQueryParams O; O.AddObjectTypesToQuery(ECC_Vehicle); O.AddObjectTypesToQuery(ECC_Pawn); O.AddObjectTypesToQuery(ECC_PhysicsBody); O.AddObjectTypesToQuery(ECC_WorldDynamic);
		const FVector From = Pos + FVector(0, 0, 70), Ahead = V->GetActorForwardVector() * (600.f + Speed * 95.f);
		if (V->GetWorld()->SweepSingleByObjectType(H, From, From + Ahead, FQuat::Identity, O, FCollisionShape::MakeSphere(100.f), Q) && H.GetActor())
		{
			FVector Dir; const FVector On = Track->At(Along + H.Distance, &Dir); const float Beside = float((H.GetActor()->GetActorLocation() - On) | FVector(-Dir.Y, Dir.X, 0));
			WantShift = Beside > 0.f ? Beside - SunsetDriver::Overtake : Beside + SunsetDriver::Overtake; if (FMath::Abs(WantShift) > 480.f) WantShift = Beside > 0.f ? Beside + SunsetDriver::Overtake : Beside - SunsetDriver::Overtake;
			WantShift = FMath::Clamp(WantShift, -480.f, 480.f);
			const float Closing = Speed - float(H.GetActor()->GetVelocity() | V->GetActorForwardVector()) * 0.01f; if (Closing > 2.f && H.Distance < Closing * 110.f) Blocked = FMath::Clamp(H.Distance / FMath::Max(1.f, Closing * 110.f), 0.25f, 1.f);
		}
		Shift = FMath::FInterpTo(Shift, WantShift, 0.12f, WantShift == Lane ? 1.2f : 5.f);
	}
	// follow the line with the front axle, not a point far ahead: that would cut the corners and meet the lamp posts there
	const FVector Fwd = V->GetActorForwardVector().GetSafeNormal2D(), Front = Pos + Fwd * 140.f; const float At = Track->Nearest(Front, Along + 140.f, 2500.f); FVector Dir, Ahead;
	const FVector On = Track->At(At, &Dir); Track->At(At + (SunsetDriver::Preview + FMath::Max(0.f, Speed) * SunsetDriver::PreviewTime) * 100.f, &Ahead); const FVector Right(-Dir.Y, Dir.X, 0);
	const float Off = float((On - Front) | Right) * 0.01f + Shift * 0.01f, Turn = float(FMath::Atan2(Fwd.X * Ahead.Y - Fwd.Y * Ahead.X, Fwd | Ahead)), Angle = Turn + FMath::Atan(SunsetDriver::LineGain * Off / (FMath::Abs(Speed) + 3.f));
	Wanted = FMath::Min(Track->SpeedAt(Along + FMath::Max(0.f, Speed) * 18.f) * Skill * Scale * Blocked, TopKmh / 3.6f); const float Err = Wanted - Speed;
	Throttle = FMath::Clamp(Err * (Err > 0 ? SunsetDriver::ThrottleGain : SunsetDriver::BrakeGain), -1.f, 1.f); Steer = FMath::Clamp(Angle * SunsetDriver::SteerGain, -1.f, 1.f);
	if (FMath::Abs(Angle) > 0.5f) Throttle = FMath::Min(Throttle, 0.45f);
}

void FSunsetPathDriver::Tick(float Dt)
{
	ASunsetVehicle* V = Car.Get(); if (!V || !Track || Track->Points.Num() < 5) return;
	if (!bGo || Dt <= 0.f) { V->SetDriveInput(0, 0, true); return; }
	const FVector Pos = V->GetActorLocation();
	if (bGhost)
	{
		GhostSpeed = FMath::FInterpConstantTo(GhostSpeed, FMath::Min(Track->SpeedAt(Along) * Skill * Scale, TopKmh / 3.6f), Dt, 7.f); Along += GhostSpeed * 100.f * Dt;
		FVector Dir; FVector P = Track->At(Along, &Dir) + FVector(-Dir.Y, Dir.X, 0) * Lane; P.Z = FSunsetPlace::Ground(V->GetWorld(), P + FVector(0, 0, 50)).Z; V->MoveKinematic(P, Dir.Rotation(), Dir * GhostSpeed * 100.f, 0.f, false); return;
	}
	float Throttle = 0.f, Steer = 0.f; Think(Dt, Throttle, Steer); const float Speed = V->GetSpeedKmh() / 3.6f, Want = Wanted;
	if (BackTime > 0.f) { BackTime -= Dt; V->SetDriveInput(-1.f, -Steer, false); if (BackTime <= 0.f) StuckTime = 0.f; return; }
	V->SetDriveInput(Throttle, Steer, false);
	if (FMath::Abs(Speed) < 1.2f && Want > 3.f) StuckTime += Dt; else { StuckTime = FMath::Max(0.f, StuckTime - Dt); if (Speed > 6.f) Tries = 0; }
	const bool bOver = V->GetActorUpVector().Z < 0.3f, bAway = FVector::DistSquared2D(Pos, Track->At(Along)) > FMath::Square(1800.f);
	if (StuckTime > 1.6f || ((bOver || bAway) && StuckTime > 0.8f))
	{
		StuckTime = 0.f; ++Tries; const APlayerController* PC = V->GetWorld()->GetFirstPlayerController(); const bool bUnseen = !PC || !PC->PlayerCameraManager || FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(), Pos) > 6000.f || !V->WasRecentlyRendered(0.5f);
		if (Tries >= 5) { bGhost = true; V->SetMode(ESunsetVehicleMode::Kinematic); GhostSpeed = 0.f; }
		else if (bOver || bAway || Tries >= 4 || (Tries >= 2 && bUnseen)) { const int32 K = Tries; PutBack(); Tries = K; }
		else BackTime = 1.2f;
	}
}
