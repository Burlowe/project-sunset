#include "Player/SunsetCamera.h"
#include "Camera/CameraComponent.h"
#include "Core/SunsetGame.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Vehicles/SunsetVehicle.h"

void USunsetCameraBoom::AddLook(const FVector2D& D)
{
	if (D.IsNearlyZero(1e-4)) return;
	MouseRest = 0.f; ASunsetCharacter* C = Cast<ASunsetCharacter>(GetOwner()); if (!C || !C->GetController()) return;
	if (C->IsDriving()) { FreeYaw = FMath::Clamp(FreeYaw + float(D.X), -175.f, 175.f); FreePitch = FMath::Clamp(FreePitch + float(D.Y), -38.f, 24.f); return; }
	FRotator R = C->GetController()->GetControlRotation(); R.Yaw += D.X; R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + D.Y, double(Feel::PitchMin), double(Feel::PitchMax)); R.Roll = 0.; C->GetController()->SetControlRotation(R);
}

/** Free share of the way from one point to another. Looks past people, thin poles and cars that do not cover the end point. */
float USunsetCameraBoom::Clear(const FVector& From, const FVector& To, float Radius, const ASunsetVehicle* Car) const
{
	const FVector D = To - From; if (D.SizeSquared() < 1.) return 1.f;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetCamera), false, GetOwner()); if (Car) Q.AddIgnoredActor(Car);
	const FCollisionShape Ball = FCollisionShape::MakeSphere(Radius); const FVector Right = FVector::CrossProduct(FVector::UpVector, D).GetSafeNormal();
	for (int32 I = 0; I < 5; ++I)
	{
		FHitResult H; if (!GetWorld()->SweepSingleByChannel(H, From, To, FQuat::Identity, ProbeChannel, Ball, Q)) return 1.f;
		const AActor* A = H.GetActor(); const bool bBody = A && A->IsA<APawn>(); bool bPass = (A && A->ActorHasTag("NoCamera")) || (H.GetComponent() && H.GetComponent()->ComponentHasTag("NoCamera"));
		if (!bPass && !H.bStartPenetrating)
		{
			FHitResult L, R; const bool bThin = bBody || (!GetWorld()->LineTraceSingleByChannel(L, From + Right * 24., To + Right * 48., ProbeChannel, Q) && !GetWorld()->LineTraceSingleByChannel(R, From - Right * 24., To - Right * 48., ProbeChannel, Q));
			if (bThin) { TArray<FOverlapResult> In; GetWorld()->OverlapMultiByChannel(In, To, FQuat::Identity, ProbeChannel, FCollisionShape::MakeSphere(Radius + 6.f), Q); bPass = !In.ContainsByPredicate([&](const FOverlapResult& O) { return O.GetComponent() == H.GetComponent(); }); }
		}
		if (!bPass) return H.bStartPenetrating ? 0.f : H.Time;
		if (H.GetComponent()) Q.AddIgnoredComponent(H.GetComponent()); else return H.Time;
	}
	return 1.f;
}

void USunsetCameraBoom::FootView(ASunsetCharacter& C, float Dt, FView& V)
{
	AController* PC = C.GetController(); const FVector Center = C.GetViewCenter(), Vel = C.GetVelocity(); const float Speed = float(Vel.Size2D());
	FRotator R = PC ? PC->GetControlRotation() : C.GetActorRotation(); R.Pitch = FRotator::NormalizeAxis(R.Pitch); R.Roll = 0.;

	// behind a running player when the mouse rests
	if (MouseRest > Feel::FollowDelay && Speed > 230.f && PC && C.CanCameraFollow())
	{
		const float Off = FMath::FindDeltaAngleDegrees(float(R.Yaw), float(Vel.Rotation().Yaw)), Side = FMath::Sin(FMath::DegreesToRadians(FMath::Min(FMath::Abs(Off), 90.f))), Away = 1.f - FMath::SmoothStep(110.f, 150.f, FMath::Abs(Off));
		const float In = FMath::SmoothStep(0.f, 1.2f, MouseRest - Feel::FollowDelay); R.Yaw += FMath::Clamp(Off, -1.f, 1.f) * Side * Away * In * Feel::FollowRate * Dt; R.Pitch += (-7. - R.Pitch) * (1. - FMath::Exp(-Dt * 0.55 * In)); PC->SetControlRotation(R);
	}

	const bool bLow = C.IsLow(), bFight = C.IsFighting(), bSprint = C.IsSprinting() && Speed > Feel::JogSpeed; const float WantArm = bLow ? Feel::ArmCrouch : bFight ? Feel::ArmFight : bSprint ? Feel::ArmSprint : FMath::Lerp(Feel::ArmIdle, Feel::ArmRun, FMath::SmoothStep(120.f, Feel::JogSpeed, Speed));
	Arm = FMath::FInterpTo(Arm, WantArm, Dt, 3.2f); Up = FMath::FInterpTo(Up, bLow ? Feel::PivotUpCrouch : Feel::PivotUp, Dt, 6.f); Shoulder = FMath::FInterpTo(Shoulder, C.IsTumbling() ? 0.f : Feel::Shoulder, Dt, 3.f);
	if (bSnap) { Pivot = Center; PivotRate = FVector::ZeroVector; PivotZ = float(Center.Z); PivotZRate = 0.f; Arm = WantArm; }
	FVector Flat(Center.X, Center.Y, 0.), P(Pivot.X, Pivot.Y, 0.); FMath::CriticallyDampedSmoothing(P, PivotRate, Flat, FVector::ZeroVector, Dt, Feel::PivotLag); const FVector Lag = (P - Flat).GetClampedToMaxSize(Feel::PivotMaxLag); P = Flat + Lag;
	FMath::CriticallyDampedSmoothing(PivotZ, PivotZRate, float(Center.Z), 0.f, Dt, C.GetCharacterMovement()->IsFalling() ? 0.08f : Feel::PivotLagZ); PivotZ = FMath::Clamp(PivotZ, float(Center.Z) - 70.f, float(Center.Z) + 70.f); Pivot = FVector(P.X, P.Y, PivotZ);

	const FQuat Yaw(FVector::UpVector, FMath::DegreesToRadians(R.Yaw)); const float Under = FMath::SmoothStep(0.f, 45.f, float(R.Pitch));
	V.From = Center + FVector(0, 0, Up); V.Rot = R.Quaternion(); V.Side = Pivot + FVector(0, 0, Up) + Yaw.GetRightVector() * Shoulder; V.Pos = V.Side - V.Rot.GetForwardVector() * (Arm * (1.f - 0.35f * Under)) + FVector(0, 0, 6);
	V.Fov = USunsetSettings::Get()->FieldOfView + (bSprint ? Feel::SprintFov * FMath::SmoothStep(Feel::JogSpeed, Feel::SprintSpeed, Speed) : 0.f) - (bFight ? 3.f : 0.f);
}

void USunsetCameraBoom::CarView(ASunsetCharacter& C, ASunsetVehicle& Car, float Dt, FView& V)
{
	const FTransform T = Car.GetActorTransform(); const FVector Vel = Car.GetVelocity(), Fwd = T.GetUnitAxis(EAxis::X); const float Kmh = float(Vel.Size()) * 0.036f, Along = float(Vel | Fwd) * 0.036f;
	const bool bNew = LastCar.Get() != &Car;
	if (bNew)
	{
		LastCar = &Car; CarHalf = Car.GetExtent(); if (CarHalf.X < 100.) CarHalf = FVector(230, 95, 72);
		CarYaw = float(Fwd.Rotation().Yaw); CarYawRate = 0.f; FreeYaw = FreePitch = 0.f; CarZ = float(T.GetLocation().Z); CarZRate = 0.f; LastVelocity = Vel; Pull = 0.f; CarPitch = 0.f;
	}
	if (bSnap) { CarYaw = float(Fwd.Rotation().Yaw); CarYawRate = 0.f; CarZ = float(T.GetLocation().Z); CarZRate = 0.f; }
	Speed01 = FMath::FInterpTo(Speed01, FMath::Clamp(Kmh / Feel::CarFullKmh, 0.f, 1.f), Dt, 2.5f); FarBlend = FMath::FInterpConstantTo(FarBlend, bFar ? 1.f : 0.f, Dt, 2.6f);
	if (Dt > 1e-4f) { const float Acc = float((Vel - LastVelocity) | Fwd) / Dt; LastVelocity = Vel; Pull = FMath::FInterpTo(Pull, FMath::Clamp(Acc / 900.f, -1.f, 1.f), Dt, 3.f); }

	// swings behind the car, partly towards where it really goes, and leans into the turn
	float Head = float(Fwd.Rotation().Yaw); if (Along > 14.f) { const float Slip = FMath::FindDeltaAngleDegrees(Head, float(Vel.Rotation().Yaw)); Head += FMath::Clamp(Slip, -50.f, 50.f) * 0.55f * FMath::SmoothStep(14.f, 45.f, Along); }
	if (FMath::Abs(Fwd.Z) > 0.92) Head = CarYaw;
	const float Off = FMath::FindDeltaAngleDegrees(CarYaw, Head); float Turned = 0.f; FMath::CriticallyDampedSmoothing(Turned, CarYawRate, Off, 0.f, Dt, FMath::Lerp(Feel::CarYawTime, Feel::CarYawTimeFast, Speed01)); CarYaw = FRotator::NormalizeAxis(CarYaw + Turned);
	if (MouseRest > Feel::CarFreeLookRest && Kmh > 8.f) { const float K = 1.f - FMath::Exp(-Dt * FMath::SmoothStep(0.f, 0.8f, MouseRest - Feel::CarFreeLookRest) * 3.2f); FreeYaw *= 1.f - K; FreePitch *= 1.f - K; }

	// the height follows softly, but never far: kerbs and bumps do not shake the picture
	const float Z = float(T.GetLocation().Z); FMath::CriticallyDampedSmoothing(CarZ, CarZRate, Z, float(Vel.Z) * 0.85f, Dt, 0.16f); CarZ = FMath::Clamp(CarZ, Z - 60.f, Z + 60.f);
	CarPitch = FMath::FInterpTo(CarPitch, FMath::Clamp(float(Fwd.Rotation().Pitch), -22.f, 22.f), Dt, 2.4f);
	const FVector Body(T.GetLocation().X, T.GetLocation().Y, CarZ); const float Roof = float(CarHalf.Z) * 2.f, Look = bBack ? 180.f : FreeYaw, Turn = FMath::DegreesToRadians(Look);
	const FRotator Orbit(FMath::Clamp(-5.f - 2.f * FarBlend + (bBack ? 0.f : FreePitch) + CarPitch * FMath::Cos(Turn) * 0.75f, -62.f, 20.f), CarYaw + Look, 0.f); const FVector Dir = Orbit.Vector();
	const FVector4f Wish = Car.GetCameraTuning(); const float Dist = FMath::Max(Wish.X, float(CarHalf.X) + 220.f) + Feel::CarFar * FMath::SmoothStep(0.f, 1.f, FarBlend) + Feel::CarSpeedPull * Speed01 + Pull * 38.f;
	const FVector Anchor = Body + FVector(0, 0, Roof * 0.72f + 38.f + 26.f * FarBlend); V.From = Body + FVector(0, 0, Roof + 24.f); V.Side = Anchor; V.Pos = Anchor - Dir * Dist + FVector(0, 0, Wish.Y - 158.f + 30.f * FarBlend) + FRotationMatrix(Orbit).GetUnitAxis(EAxis::Y) * Wish.W;
	const FVector Ahead = Anchor + FRotator(0, CarYaw, 0).Vector() * ((90.f + 260.f * Speed01) * FMath::Max(0.f, FMath::Cos(Turn))) + FVector(0, 0, 8);
	V.Rot = (Ahead - V.Pos).Rotation().Quaternion(); V.Fov = USunsetSettings::Get()->FieldOfView + Wish.Z * FMath::SmoothStep(0.12f, 1.f, Speed01);
	if (AController* PC = C.GetController()) { FRotator R = V.Rot.Rotator(); R.Roll = 0.; PC->SetControlRotation(R); }
}

void USunsetCameraBoom::UpdateDesiredArmLocation(bool bTrace, bool bLag, bool bRotLag, float Dt)
{
	ASunsetCharacter* C = Cast<ASunsetCharacter>(GetOwner()); if (!C || !GetWorld() || !GetWorld()->IsGameWorld() || !C->HasActorBegunPlay()) { Super::UpdateDesiredArmLocation(false, false, false, Dt); return; }
	Dt = FMath::Min(Dt, 0.1f); MouseRest += Dt; ASunsetVehicle* Car = C->GetVehicle(); FView V;
	const bool bWasCar = LastCar.IsValid(); if (Car) CarView(*C, *Car, Dt, V); else { LastCar = nullptr; FootView(*C, Dt, V); }
	const FVector Base = C->GetActorLocation(); const FTransform Now = GetSocketTransform(SocketName, RTS_World);
	if (bWasCar != (Car != nullptr)) { SwitchPos = Now.GetLocation() - V.Pos; SwitchRot = Now.GetRotation() * V.Rot.Inverse(); Switch = SwitchPos.Size() < 1500. ? 1.f : 0.f; if (!Car) { Pivot = C->GetViewCenter(); PivotZ = float(Pivot.Z); PivotRate = FVector::ZeroVector; PivotZRate = 0.f; } }
	if (bSnap || bBack != bWasBack) Switch = 0.f;
	if (Switch > 0.f) { Switch = FMath::Max(0.f, Switch - Dt / 1.0f); const float A = FMath::SmoothStep(0.f, 1.f, Switch); V.Pos += SwitchPos * A; V.Rot = FQuat::Slerp(FQuat::Identity, SwitchRot, A) * V.Rot; }

	// room: first sideways to the shoulder, then back to the camera. In at once, out slowly, and early when a wall comes near on either side
	const FVector From = V.From; const float SideNow = Clear(From, V.Side, Feel::ProbeRadius, Car); SideReach = SideNow < SideReach ? SideNow : FMath::FInterpTo(SideReach, SideNow, Dt, 5.f); const FVector Side = FMath::Lerp(From, V.Side, SideReach);
	const float Hard = Clear(Side, V.Pos, Feel::ProbeRadius, Car); float Soft = Hard; const FVector Back = V.Pos - Side;
	if (Hard > 0.35f) for (const float Deg : { -26.f, -13.f, 13.f, 26.f }) { const float W = Clear(Side, Side + Back.RotateAngleAxis(Deg, FVector::UpVector), 6.f, Car); Soft = FMath::Min(Soft, FMath::Lerp(W, 1.f, FMath::Abs(Deg) / 26.f * 0.55f + 0.1f)); }
	const float Want = FMath::Min(Hard, FMath::Max(Soft, 0.3f)); HoldIn = Want < Reach - 0.01f ? 0.25f : FMath::Max(0.f, HoldIn - Dt);
	if (Want < Reach) Reach = FMath::Max(Want, FMath::FInterpTo(Reach, Want, Dt, 9.f)); else if (HoldIn <= 0.f) Reach = FMath::FInterpTo(Reach, Want, Dt, 1.f / Feel::ZoomOutTime * 1.8f);
	if (Hard < Reach || bSnap || bBack != bWasBack) Reach = Hard;
	FVector Pos = FMath::Lerp(Side, V.Pos, Reach);
	if (Car)
	{
		// a wall right behind the car: rise over the roof instead of sinking into the boot
		const double Need = CarHalf.X + 70., Have = FVector::Dist2D(Pos, Car->GetActorLocation()); const float Rise = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(float((Need - Have) / 220.), 0.f, 1.f)); CarUp = FMath::FInterpTo(CarUp, Rise, Dt, 7.f);
		if (CarUp > 0.01f) { const FVector Over = Pos + FVector(0, 0, 95. * CarUp); Pos = FMath::Lerp(Pos, Over, Clear(Pos, Over, Feel::ProbeRadius, Car)); }
	}
	if (!Car)
	{
		// his back to a wall: look over his head instead of through it
		const float Tight = 1.f - FMath::SmoothStep(60.f, 180.f, float(FVector::Dist(Pos, Side))); TightNow = FMath::FInterpTo(TightNow, Tight, Dt, 8.f); if (TightNow > 0.01f) { const FVector Over = Pos + FVector(0, 0, 44. * TightNow); Pos = FMath::Lerp(Pos, Over, Clear(Pos, Over, Feel::ProbeRadius, nullptr)); }
	}
	bWasBack = bBack; bSnap = false;

	Fov = FMath::FInterpTo(Fov, V.Fov, Dt, 4.5f); if (C->Camera) C->Camera->SetFieldOfView(Fov);
	FQuat Rot = V.Rot; if (!Car && TightNow > 0.01f) Rot = Rot * FRotator(-11.f * TightNow, 0, 0).Quaternion(); Shake = FMath::Max(0.f, Shake - Dt * 1.5f); const float Hum = Car ? FMath::Square(FMath::Max(0.f, Speed01 - 0.45f)) * 0.10f : 0.f, S = Shake * Shake + Hum;
	if (S > 1e-4f) { ShakeTime += Dt * 17.f; Rot = Rot * FRotator(FMath::PerlinNoise1D(ShakeTime) * 3.2f * S, FMath::PerlinNoise1D(ShakeTime + 71.3f) * 3.2f * S, FMath::PerlinNoise1D(ShakeTime + 153.1f) * 3.6f * S).Quaternion(); }
	C->SetTooClose(!Car && C->GetAnim() && FVector::Dist(Pos, C->GetAnim()->GetHeadWorld() + FVector(0, 0, 8)) < 27.);
	bIsCameraFixed = Reach < 0.99f; UnfixedCameraPosition = V.Pos;
	const FTransform Rel = FTransform(Rot, Pos).GetRelativeTransform(GetComponentTransform()); RelativeSocketLocation = Rel.GetLocation(); RelativeSocketRotation = Rel.GetRotation(); UpdateChildTransforms();
}
