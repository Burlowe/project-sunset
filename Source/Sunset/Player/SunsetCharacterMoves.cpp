// Getting over things, falling, being thrown, dying and getting up.
#include "Player/SunsetCharacter.h"
#include "Sunset.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCamera.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetMovement.h"
#include "Vehicles/SunsetVehicle.h"

// ------------------------------------------------------------------ over and onto things
bool ASunsetCharacter::FitsAt(const FVector& Feet, const AActor* Ignore) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetFits), false, this); if (Ignore) Q.AddIgnoredActor(Ignore);
	return !GetWorld()->OverlapBlockingTestByChannel(Feet + FVector(0, 0, Feel::CapsuleHalf + 4.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Feel::CapsuleRadius - 4.f, Feel::CapsuleHalf - 4.f), Q);
}

/** Looks for a wall in front, then for its top, then for what lies behind it. */
bool ASunsetCharacter::FindObstacle(FSunsetObstacle& O, float Reach) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetObstacle), false, this); const FVector Feet = GetFeet(), Wish = WishDirection(), Fwd = Wish.IsNearlyZero(0.1) ? GetActorForwardVector() : Wish.GetSafeNormal(); const UWorld* W = GetWorld();
	FHitResult Wall; bool bWall = false; double Near = 1e9; const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	for (const float Up : { Feel::VaultMin - 8.f, 62.f, 98.f, 138.f, 178.f })
	{
		FHitResult H; const FVector A = Feet + FVector(0, 0, Up); if (!W->SweepSingleByChannel(H, A, A + Fwd * (Radius + Reach), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(7.f), Q) || H.bStartPenetrating) continue;
		if (FMath::Abs(H.ImpactNormal.Z) > 0.55 || !H.GetActor()) continue;
		if (H.GetActor()->IsA<APawn>() && !H.GetActor()->IsA<ASunsetVehicle>()) return false; if (H.GetActor()->GetVelocity().Size() > 130.) return false;	// not over people, not over moving cars
		if (H.Distance < Near - 6.) { Near = H.Distance; Wall = H; bWall = true; }
	}
	if (!bWall) return false;
	const FVector N = Wall.ImpactNormal.GetSafeNormal2D(); if ((N | -Fwd) < 0.6) return false;
	FHitResult Top; bool bTop = false; for (const double Deep : { 11., 3. })	// the second look finds the thin rail of a balcony or a pier
	{
		const FVector In = Wall.ImpactPoint - N * Deep; if (!W->SweepSingleByChannel(Top, FVector(In.X, In.Y, Feet.Z + Feel::ClimbMax + 45.f), FVector(In.X, In.Y, Feet.Z + 15.), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(6.f), Q) || Top.bStartPenetrating) continue; if (Top.ImpactPoint.Z - Feet.Z >= Feel::VaultMin) { bTop = true; break; }
	}
	if (!bTop) return false;
	O.Height = float(Top.ImpactPoint.Z - Feet.Z); if (O.Height < Feel::VaultMin || O.Height > Feel::ClimbMax || Top.ImpactNormal.Z < 0.7) return false;
	O.Normal = N; O.Edge = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Top.ImpactPoint.Z);
	// thin? then over it, if there is ground behind
	if (O.Height <= Feel::VaultMax) for (float D = 35.f; D <= Feel::VaultDepth; D += 18.f)
	{
		const FVector P = O.Edge - N * D; FHitResult G; if (W->SweepSingleByChannel(G, P + FVector(0, 0, 24), P - FVector(0, 0, O.Height + 160.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(9.f), Q) && (G.bStartPenetrating || G.ImpactPoint.Z > O.Edge.Z - 28.)) { if (G.bStartPenetrating || G.ImpactPoint.Z > O.Edge.Z + 20.) break; continue; }
		if (!G.bBlockingHit) break; const FVector L(P.X - N.X * 46., P.Y - N.Y * 46., 0.); FHitResult F;
		if (W->LineTraceSingleByChannel(F, FVector(L.X, L.Y, O.Edge.Z + 10.), FVector(L.X, L.Y, O.Edge.Z - O.Height - 160.), ECC_Pawn, Q) && F.ImpactNormal.Z > 0.7 && FitsAt(F.ImpactPoint)) { O.Landing = F.ImpactPoint; O.Depth = D; O.bOver = true; return true; }
		break;
	}
	O.bOver = false; O.Landing = O.Edge - N * (Feel::CapsuleRadius + 14.f); FHitResult F; if (W->LineTraceSingleByChannel(F, O.Landing + FVector(0, 0, 40), O.Landing - FVector(0, 0, 40), ECC_Pawn, Q)) O.Landing.Z = F.ImpactPoint.Z;
	return FitsAt(O.Landing);
}

void ASunsetCharacter::StartClimb(const FSunsetObstacle& O)
{
	const FVector Vel = GetVelocity(); Climb = FClimb(); Climb.O = O; Climb.Start = GetFeet(); Climb.Speed = float(FMath::Max(0., Vel | -O.Normal)); Climb.bLow = O.Height <= Feel::VaultMax; Climb.bHigh = !Climb.bLow;
	const float Way = float(FVector::Dist2D(Climb.Start, O.Landing)); Climb.Time = O.bOver ? FMath::Clamp(Way / FMath::Max(Climb.Speed, 330.f), 0.5f, Feel::VaultTime) : Climb.bLow ? Feel::StepUpTime + O.Height * 0.0012f : Feel::ClimbTime * FMath::GetMappedRangeValueClamped(FVector2f(110, 210), FVector2f(0.8f, 1.f), O.Height);
	SetBody(ESunsetBody::Climb); if (bIsCrouched) UnCrouch(); bBlocking = false; EndAttack(); GetCharacterMovement()->StopMovementImmediately(); GetCharacterMovement()->DisableMovement(); GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	USunsetAnimInstance* A = GetAnim(); USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this);
	if (A && L)
	{
		FSunsetPlay P; P.BlendIn = 0.12f; P.BlendOut = 0.2f; const FName Name = O.bOver ? "Vault_Low" : "Climb_High";
		if (L->HasOwn(Name))
		{
			// the clip knows the way: find the moment in it that fits where he is now, then follow its root over the real wall
			Climb.Seq = L->Find(Name); Climb.EdgeAt = O.bOver ? 95.f : 48.f; Climb.ClipHeight = O.bOver ? 90.f : 180.f; const float Gap = float((O.Edge - Climb.Start) | -O.Normal), Len = Climb.Seq->GetPlayLength(); float Best = 1e9f;
			const float Last = O.bOver ? 0.22f : 1.3f; for (float T = 0.f; T <= Last; T += 0.02f) { const FVector R = USunsetAnimLibrary::RootAt(Climb.Seq, T).GetTranslation(); const float Miss = O.bOver ? FMath::Abs(Climb.EdgeAt - float(R.X) - Gap) : T < 0.36f ? FMath::Abs(O.Height - Climb.ClipHeight) : FMath::Abs(Climb.ClipHeight - float(R.Z) - O.Height); if (Miss < Best - 0.5f) { Best = Miss; Climb.From = T; } }
			if (!O.bOver && O.Height > 150.f) Climb.From = 0.06f;
			Climb.Rate = O.bOver ? FMath::Clamp(Climb.Speed / 400.f, 1.f, 1.5f) : FMath::GetMappedRangeValueClamped(FVector2f(40, 200), FVector2f(1.7f, 1.45f), O.Height); Climb.Time = (Len - Climb.From) / Climb.Rate; P.From = Climb.From; P.Rate = Climb.Rate; P.bHold = true; Climb.Anim = A->Play(Name, P);
		}
		else { P.bHold = true; P.Rate = 0.6f; P.From = 0.2f; Climb.Anim = A->Play("Jump", P); }
	}
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(Climb.bHigh ? "climb" : "vault", O.Edge, 0.6f, this);
}

/** The capsule follows the root of the clip, laid over the real wall: its height, its thickness and the ground behind it. */
void ASunsetCharacter::TickClimbClip(float Dt)
{
	const FSunsetObstacle& O = Climb.O; const float T = Climb.From + BodyTime * Climb.Rate, Len = Climb.Seq->GetPlayLength(); const FVector In = -O.Normal, R = USunsetAnimLibrary::RootAt(Climb.Seq, T).GetTranslation(), R0 = USunsetAnimLibrary::RootAt(Climb.Seq, Climb.From).GetTranslation();
	const float Lift = USunsetAnimLibrary::CurveAt(Climb.Seq, "HeightBlend", T), Lift0 = USunsetAnimLibrary::CurveAt(Climb.Seq, "HeightBlend", Climb.From), Along = float(R.X) - Climb.EdgeAt; const auto Up = [&](double Z, float L) { return Z + (O.Height - Climb.ClipHeight) * L; };
	const float Wide = O.bOver ? FMath::Max(0.f, O.Depth - 45.f) * FMath::SmoothStep(-10.f, 90.f, Along) : 0.f; FVector F = O.Edge + In * (Along + Wide); F.Z = Climb.Start.Z + Up(R.Z, Lift);
	if (O.bOver) F.Z += (O.Landing.Z - Climb.Start.Z) * FMath::SmoothStep(20.f, 100.f, Along);
	FVector Start0 = O.Edge + In * (float(R0.X) - Climb.EdgeAt); Start0.Z = Climb.Start.Z + Up(R0.Z, Lift0); const float Fade = 1.f - FMath::SmoothStep(0.f, 0.26f, BodyTime); F += (Climb.Start - Start0) * Fade;	// from where he really stood
	const FVector Was = GetActorLocation(); SetActorLocationAndRotation(F + FVector(0, 0, Feel::CapsuleHalf + 2.f), FMath::RInterpTo(GetActorRotation(), FRotator(0, In.Rotation().Yaw, 0), Dt, 16.f), false);
	if (Dt > 1e-4f) GetCharacterMovement()->Velocity = FVector((GetActorLocation() - Was).X, (GetActorLocation() - Was).Y, 0.) / Dt;
	const bool bGoOn = !Stick.IsNearlyZero(0.3); if (T >= Len - (O.bOver ? (bGoOn ? 0.10f : 0.02f) : bGoOn ? 0.32f : 0.06f)) FinishClimb();
}

void ASunsetCharacter::FinishClimb()
{
	const FSunsetObstacle& O = Climb.O; if (USunsetAnimInstance* A = GetAnim()) { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); A->Stop(Climb.Anim, O.bOver ? 0.16f : 0.25f); if (O.bOver && !Climb.Seq) A->AddDip(90.f); }
	SetBody(ESunsetBody::Foot); SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking); GetCharacterMovement()->Velocity = -O.Normal * (Stick.IsNearlyZero(0.1) ? (O.bOver ? 160. : 30.) : FMath::Min(FMath::Max(Climb.Speed, 260.f), O.bOver ? Feel::SprintSpeed : 260.f));
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(*(FString(TEXT("step_")) + SurfaceAt(GetFeet()).ToString()), GetFeet(), 0.8f, this);
}

void ASunsetCharacter::TickClimb(float Dt)
{
	if (Climb.Seq) { TickClimbClip(Dt); return; }
	// no clip yet: a made-up way with hands and feet pulled along
	const FSunsetObstacle& O = Climb.O; const float U = FMath::Clamp(BodyTime / Climb.Time, 0.f, 1.f), Half = Feel::CapsuleHalf; const FVector In = -O.Normal, Side = FVector::CrossProduct(FVector::UpVector, In); USunsetAnimInstance* A = GetAnim();
	const bool bOwn = false; FVector F; float Hip = 92.f, Tuck = 0.f, Hands = 0.f;
	if (Climb.bLow)
	{
		// one sweep: up to the top edge, across, down behind it (or stay on top)
		const float Go = O.bOver ? U : FMath::SmoothStep(0.f, 1.f, U); F = FMath::Lerp(Climb.Start, O.Landing, Go); const double Edge = FMath::Clamp(((O.Edge - Climb.Start) | In) / FMath::Max(1., (O.Landing - Climb.Start) | In), 0.05, 0.9);
		const float Rise = FMath::SmoothStep(0.f, FMath::Max(0.18f, float(Edge) * 0.95f), Go), Fall = O.bOver ? FMath::SmoothStep(FMath::Min(0.62f, float(Edge) + 0.22f), 1.f, Go) : 0.f;
		const float Peak = float(O.Edge.Z) + (O.bOver ? 2.f : 0.f); F.Z = FMath::Lerp(FMath::Lerp(float(Climb.Start.Z), Peak, Rise), float(O.Landing.Z), Fall);
		Tuck = O.bOver ? FMath::Sin(FMath::Clamp(Go / 0.95f, 0.f, 1.f) * UE_PI) : 0.6f * FMath::Sin(U * UE_PI); Hip = 92.f - Tuck * (O.bOver ? 38.f : 22.f); Hands = O.Height > 55.f ? 1.f - FMath::SmoothStep(0.42f, 0.62f, U) : 0.f;
	}
	else
	{
		// hang, pull up, swing a leg over
		const float Lift = FMath::SmoothStep(0.12f, 0.72f, U), Over = FMath::SmoothStep(0.55f, 0.98f, U); FVector Wall = O.Edge - In * (Feel::CapsuleRadius + 3.f); Wall.Z = Climb.Start.Z; const FVector Near = FMath::Lerp(Climb.Start, Wall, FMath::SmoothStep(0.f, 0.22f, U));
		F = FMath::Lerp(Near, O.Landing, Over); F.Z = FMath::Lerp(float(Climb.Start.Z), float(O.Landing.Z), Lift); Tuck = 0.75f * FMath::SmoothStep(0.35f, 0.6f, U) * (1.f - FMath::SmoothStep(0.75f, 1.f, U)); Hip = 92.f - 34.f * Tuck; Hands = 1.f - FMath::SmoothStep(0.68f, 0.82f, U);
	}
	const FRotator Want(0, In.Rotation().Yaw, 0); SetActorLocationAndRotation(F + FVector(0, 0, Half + 2.f), FMath::RInterpTo(GetActorRotation(), Want, Dt, 14.f), false);
	if (A)
	{
		const FVector HipAt = F + FVector(0, 0, Hip); const float In01 = FMath::SmoothStep(0.f, 0.15f, U) * (1.f - FMath::SmoothStep(0.86f, 1.f, U)); A->SetHip(HipAt, In01, bOwn ? 0.f : -18.f * Tuck, bOwn || !O.bOver ? 0.f : 16.f * Tuck);
		const FVector Grip = O.Edge + In * 7. + FVector(0, 0, 3);
		A->SetLimb(ESunsetLimb::HandL, Grip - Side * 21., Hands, FVector::ZeroVector, 22.f); A->SetLimb(ESunsetLimb::HandR, Grip + Side * 21., O.bOver ? 0.f : Hands, FVector::ZeroVector, 22.f);
		if (!bOwn)
		{
			const float Legs = Tuck > 0.25f ? 0.9f : 0.f; const FVector Knee = In + FVector(0, 0, 0.4);
			A->SetLimb(ESunsetLimb::FootL, HipAt + In * (O.bOver ? 38. : 18.) - Side * 6. - FVector(0, 0, O.bOver ? 34 : 52), Legs, Knee, 14.f); A->SetLimb(ESunsetLimb::FootR, HipAt + In * (O.bOver ? 14. : -6.) + Side * 16. - FVector(0, 0, O.bOver ? 42 : 66), Legs, Knee, 14.f);
		}
	}
	GetCharacterMovement()->Velocity = FVector::ZeroVector;
	if (U < 1.f) return;
	FinishClimb();
}

// ------------------------------------------------------------------ falls
void ASunsetCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit); const float Drop = AirTop - float(GetFeet().Z); bWasFalling = false; if (Body != ESunsetBody::Foot || bDead) return;
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("land", GetFeet(), FMath::Clamp(Drop / 500.f, 0.15f, 1.f), this);
	if (Drop > 220.f && GetCameraBoom()) GetCameraBoom()->AddShake(FMath::Min(0.55f, Drop / 1400.f));
	if (Drop < Feel::FallSafe || WaterDepth > 60.f || bSwimming) return;
	FSunsetDamageEvent D; D.Type = ESunsetDamage::Fall; D.Amount = FMath::GetMappedRangeValueClamped(FVector2f(Feel::FallSafe, Feel::FallDeadly), FVector2f(18.f, 100.f), Drop); D.Location = GetFeet(); const FVector V = GetVelocity();
	TakeSunsetDamage(D); if (!bDead && Drop > Feel::FallSafe * 1.25f) Tumble(FVector(V.X, V.Y, 0.) * 0.8, 0.9f);
}

// ------------------------------------------------------------------ damage
float ASunsetCharacter::TakeSunsetDamage(const FSunsetDamageEvent& Event)
{
	if (bDead || Event.Amount <= 0.f) return 0.f;
	float Amount = Event.Amount; const FVector From = Event.Causer.IsValid() ? Event.Causer->GetActorLocation() : Event.Location; const FVector To = (From - GetActorLocation()).GetSafeNormal2D(); USunsetAnimInstance* A = GetAnim(); USunsetEvents* E = USunsetEvents::Get(this);
	if (Event.Type == ESunsetDamage::Vehicle) { if (HitByCarAgo < 0.7f) return 0.f; HitByCarAgo = 0.f; }
	const bool bGuard = Event.Type == ESunsetDamage::Melee && bBlocking && (To | GetActorForwardVector()) > 0.2; if (bGuard) { Amount *= Feel::BlockShare; if (E) E->Sound("block", Event.Location, 0.8f, this); }
	Amount = FMath::Min(Amount, Health); Health -= Amount; HurtAgo = 0.f;
	if (USunsetCameraBoom* B = GetCameraBoom()) B->AddShake(FMath::Clamp(Amount / 45.f, 0.12f, 0.7f));
	if (Health <= 0.f) { const FVector V = GetVelocity(); UE_LOG(LogSunset, Display, TEXT("Player down: kind %d, last blow %.0f by %s of %s at %s"), int32(Event.Type), Event.Amount, *GetNameSafe(Event.Causer.Get()), *GetNameSafe(Event.Responsible.Get()), *GetActorLocation().ToCompactString()); Die(); if (!Event.Impulse.IsNearlyZero() && GetMesh()->IsSimulatingPhysics()) GetMesh()->SetAllPhysicsLinearVelocity(V + Event.Impulse); return Amount; }
	if (Body == ESunsetBody::ToCar) CancelRide();
	if (Body != ESunsetBody::Foot) return Amount;
	if (Event.Impulse.Size() > 420. && !bGuard) { Tumble(GetVelocity() + Event.Impulse, 1.2f); return Amount; }
	if (Event.Type == ESunsetDamage::Taser) { Tumble(GetVelocity() * 0.5, 2.2f); return Amount; }
	if (A && Event.Type != ESunsetDamage::Water && Event.Type != ESunsetDamage::Script)
	{
		const bool bBack = (To | GetActorForwardVector()) < -0.3, bHard = Amount > 16.f, bStumble = bHard && !bBack && !bGuard && Event.Type == ESunsetDamage::Melee && USunsetAnimLibrary::Get(this)->HasOwn("Hit_Stumble");
		if (bStumble) { FSunsetPlay P; P.Rate = 1.35f; P.BlendIn = 0.06f; P.BlendOut = 0.25f; P.bRootMotion = true; EndAttack(); A->TakeRootMotion(); A->Play("Hit_Stumble", P); if (GetMove()) GetMove()->FaceYaw = float(To.Rotation().Yaw); StaggerTime = 0.85f; FightTime = 3.f; return Amount; }
		A->Play(bBack ? "Hit_Back" : bHard ? "Hit_Heavy" : FMath::RandBool() ? "Hit_Light_1" : "Hit_Light_2", { .Rate = 1.15f, .BlendIn = 0.05f });
		if (!bGuard && Event.Type == ESunsetDamage::Melee) { EndAttack(); StaggerTime = bHard ? 0.55f : 0.28f; GetCharacterMovement()->Velocity += FVector(Event.Impulse.X, Event.Impulse.Y, 0.); FightTime = 3.f; }
	}
	return Amount;
}

/** Cars that run into the body, whoever drives and whether they are simulated or moved along a lane. */
void ASunsetCharacter::TickCarsAround()
{
	if (Body == ESunsetBody::Drive || Body == ESunsetBody::GetIn || Body == ESunsetBody::GetOut || IsTumbling() || HitByCarAgo < 0.7f) return;
	TArray<FOverlapResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetHitByCar), false, this); if (Ride.Car.IsValid()) Q.AddIgnoredActor(Ride.Car.Get());
	const UCapsuleComponent* C = GetCapsuleComponent(); GetWorld()->OverlapMultiByObjectType(Hits, GetActorLocation() + FVector(0, 0, 12), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeCapsule(C->GetScaledCapsuleRadius() + 14.f, C->GetScaledCapsuleHalfHeight() - 10.f), Q);
	for (const FOverlapResult& O : Hits) if (ASunsetVehicle* V = Cast<ASunsetVehicle>(O.GetActor()))
	{
		const FVector Vel = V->GetVelocity(), To = (GetActorLocation() - V->GetActorLocation()).GetSafeNormal2D(); const float Kmh = float((Vel - GetVelocity() * 0.5) | Vel.GetSafeNormal()) * 0.036f; if (Kmh < 11.f || (Vel.GetSafeNormal2D() | To) < 0.15) continue;
		FSunsetDamageEvent D; D.Type = ESunsetDamage::Vehicle; D.Amount = Kmh < 22.f ? 4.f : (Kmh - 16.f) * 1.15f; D.Impulse = Kmh < 22.f ? Vel * 0.5 : Vel * 0.85 + FVector(0, 0, FMath::Min(420.f, Kmh * 6.f)); if (Kmh >= 22.f && D.Impulse.Size() < 430.) D.Impulse = D.Impulse.GetSafeNormal() * 430.;
		D.Location = GetActorLocation(); D.Causer = V; D.Responsible = V->GetDriver(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("body_hit", GetActorLocation(), FMath::Clamp(Kmh / 60.f, 0.3f, 1.f), this); TakeSunsetDamage(D); return;
	}
}

// ------------------------------------------------------------------ ragdoll, death, getting up
void ASunsetCharacter::Tumble(const FVector& Velocity, float Seconds)
{
	if (Body == ESunsetBody::Tumble && !bDead) return; EndAttack(); bBlocking = bSprinting = false; if (USunsetAnimInstance* A = GetAnim()) { A->ReleaseLimbs(); A->SetHip(FVector::ZeroVector, 0.f); A->StopAll(0.1f); }
	SetBody(ESunsetBody::Tumble); TumbleFor = Seconds; StillTime = 0.f; SetSolid(false);
	USkeletalMeshComponent* M = GetMesh(); M->SetCollisionProfileName(TEXT("Ragdoll")); M->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); M->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); M->SetAllBodiesSimulatePhysics(true); M->SetSimulatePhysics(true); M->WakeAllRigidBodies(); M->SetAllPhysicsLinearVelocity(Velocity);
	RagdollAt = M->GetBoneLocation(TEXT("pelvis"));
}

void ASunsetCharacter::TickTumble(float Dt)
{
	USkeletalMeshComponent* M = GetMesh(); if (!M->IsSimulatingPhysics()) { if (!bDead) StartGetUp(); return; }
	RagdollAt = M->GetBoneLocation(TEXT("pelvis")); const FVector V = M->GetPhysicsLinearVelocity(TEXT("pelvis")); StillTime = V.Size() < 90. ? StillTime + Dt : 0.f;
	SetActorLocation(RagdollAt + FVector(0, 0, 30), false, nullptr, ETeleportType::None);
	if (!bDead && !bArrested && BodyTime > TumbleFor && (StillTime > 0.25f || BodyTime > TumbleFor + 3.5f)) StartGetUp();
}

/** Puts the capsule back under the body and blends from the ragdoll into standing up. */
void ASunsetCharacter::StartGetUp()
{
	USkeletalMeshComponent* M = GetMesh(); USunsetAnimInstance* A = GetAnim(); TArray<FTransform> Local; FTransform Pelvis; const FVector Hip = M->GetBoneLocation(TEXT("pelvis")), Head = M->GetBoneLocation(TEXT("head")), Right = M->GetBoneLocation(TEXT("thigh_r")) - M->GetBoneLocation(TEXT("thigh_l"));
	if (A) A->CapturePose(Local, Pelvis);
	const FVector Along = (Head - Hip).GetSafeNormal2D(); const bool bFaceUp = FVector::CrossProduct(Right, Head - Hip).Z > 0.;	// right x up = forward
	EndRagdoll(); FVector Feet = Hip; FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetGetUp), false, this); if (GetWorld()->SweepSingleByChannel(H, Hip + FVector(0, 0, 60), Hip - FVector(0, 0, 220), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(12.f), Q)) Feet.Z = H.ImpactPoint.Z; else Feet.Z -= 20.;
	if (!FitsAt(Feet)) for (int32 I = 0; I < 12; ++I) { const FVector P = Feet + FRotator(0, I * 30., 0).Vector() * (I % 2 ? 90. : 55.); if (FitsAt(P)) { Feet = P; break; } }
	const float Yaw = float((bFaceUp ? -Along : Along).Rotation().Yaw); SetActorLocationAndRotation(Feet + FVector(0, 0, Feel::CapsuleHalf + 3.f), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking); GetCharacterMovement()->StopMovementImmediately(); SetBody(ESunsetBody::GetUp); bWasFalling = false; AirTop = float(Feet.Z); if (GetMove()) GetMove()->StopTurning();
	if (A) { const FName Own = bFaceUp ? "GetUp_Back" : "GetUp_Front"; USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this); FSunsetPlay P; P.BlendIn = 0.01f; P.BlendOut = 0.35f; P.bReverse = !L->HasOwn(Own); P.Rate = P.bReverse ? 0.95f : 1.4f; GetUpAnim = A->Play(P.bReverse ? FName(bFaceUp ? "Death_Front" : "Death_Back") : Own, P); A->BlendFromPose(Local, Pelvis, 0.45f); }
}

void ASunsetCharacter::EndRagdoll()
{
	USkeletalMeshComponent* M = GetMesh(); if (!M->IsSimulatingPhysics() && M->GetCollisionProfileName() != TEXT("Ragdoll")) return;
	M->SetAllBodiesSimulatePhysics(false); M->SetSimulatePhysics(false); M->SetCollisionProfileName(TEXT("NoCollision")); M->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); M->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepRelativeTransform);
	const float Drop = GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f; M->SetRelativeLocationAndRotation(FVector(0, 0, -Drop), FRotator(0, -90, 0), false, nullptr, ETeleportType::TeleportPhysics); M->SetPhysicsBlendWeight(0.f);
}

void ASunsetCharacter::Die()
{
	if (bDead) return; const FVector V = GetVelocity(); if (Vehicle.IsValid() || Ride.Car.IsValid()) ExitVehicle(true);
	Health = 0.f; if (Body == ESunsetBody::Tumble) TumbleFor = 1e6f; else Tumble(V * 0.9 - GetActorForwardVector() * 60., 1e6f); bDead = true; Focus = nullptr; ClearInput(); RagdollAt = GetMesh()->GetBoneLocation(TEXT("pelvis"));
	if (USunsetProfile* P = USunsetProfile::Get(this)) P->AddStat("hospital", 1.f);
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->Sound("player_death", GetActorLocation(), 1.f, this); E->OnPlayerDied.Broadcast(); }
	if (ASunsetGameMode* G = GetWorld()->GetAuthGameMode<ASunsetGameMode>()) G->RespawnPlayer("hospital", 4.5f, Feel::HospitalFee);
}

void ASunsetCharacter::Revive()
{
	const bool bWasDead = bDead; bDead = false; SetArrested(false); Health = 100.f; Stamina = 1.f; bTired = false; HurtAgo = 100.f; StaggerTime = FightTime = 0.f; EndRagdoll(); EndAttack();
	if (bWasDead || Body == ESunsetBody::Tumble || Body == ESunsetBody::GetUp) { SetBody(ESunsetBody::Foot); SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking); if (USunsetAnimInstance* A = GetAnim()) { A->StopAll(0.05f); A->ResetFeet(); } }
}
