// Fists: a combo of three, a heavy strike, block, and what follows from a hit.
#include "Player/SunsetCharacter.h"
#include "Sunset.h"
#include "Core/SunsetEvents.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCamera.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetMovement.h"
#include "Vehicles/SunsetVehicle.h"

/** The living person the next strike should go for: near, and close to where the stick or the body points. */
AActor* ASunsetCharacter::FindTarget(const FVector& Toward) const
{
	TArray<FOverlapResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetTarget), false, this); GetWorld()->OverlapMultiByObjectType(Hits, GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Feel::AimRange), Q);
	AActor* Best = nullptr; double Score = 1e9; const double MinDot = FMath::Cos(FMath::DegreesToRadians(Feel::AimCone));
	for (const FOverlapResult& O : Hits)
	{
		AActor* A = O.GetActor(); const ISunsetDamageable* D = Cast<ISunsetDamageable>(A); if (!D || D->IsDead() || A->IsA<ASunsetVehicle>()) continue;
		const FVector To = A->GetActorLocation() - GetActorLocation(); const double Far = To.Size2D(), Dot = To.GetSafeNormal2D() | Toward.GetSafeNormal2D(); if (Dot < MinDot && Far > 110.) continue; if (FMath::Abs(To.Z) > 130.) continue;
		const double S = Far * (1.6 - Dot * 0.6); if (S < Score) { Score = S; Best = A; }
	}
	return Best;
}

void ASunsetCharacter::StartAttack(bool bHeavy)
{
	if (Body != ESunsetBody::Foot || bDead || bArrested || StaggerTime > 0.1f || !GetCharacterMovement()->IsMovingOnGround() || bWade()) return;
	if (IsAttacking()) { if (Attack.Time > Attack.Strike * 0.45f) { Attack.bQueued = true; Attack.bQueuedHeavy = bHeavy; } return; }
	if (bIsCrouched) { bCrouchKey = false; UnCrouch(); }
	USunsetAnimInstance* A = GetAnim(); USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this); if (!A || !L) return;
	const int32 Step = bHeavy ? 0 : Attack.Step % 3; const FName Name = bHeavy ? FName("Attack_Heavy") : FName(*FString::Printf(TEXT("Attack_%d"), Step + 1)); const FSunsetStrike& S = L->Strike(Name);
	const FVector Wish = WishDirection(), Toward = Wish.SizeSquared() > 0.1 ? Wish : Controller ? FRotator(0, Controller->GetControlRotation().Yaw, 0).Vector() : GetActorForwardVector(); AActor* Target = FindTarget(Toward); if (!Target) Target = FindTarget(GetActorForwardVector());
	const FVector Face = Target ? (Target->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : Wish.SizeSquared() > 0.1 ? Wish.GetSafeNormal2D() : GetActorForwardVector();
	const float Rate = bHeavy ? 1.25f : 1.3f, From = S.Start; FSunsetPlay P; P.Rate = Rate; P.BlendIn = 0.09f; P.BlendOut = 0.24f; P.From = From; P.bRootMotion = true; P.To = FMath::Min(S.Length, S.Time + 0.62f);
	Attack = FAttack(); Attack.Id = A->Play(Name, P); if (!Attack.Id) return; A->TakeRootMotion();
	Attack.Step = Step; Attack.bHeavy = bHeavy; Attack.Strike = (S.Time - From) / Rate; Attack.Length = (P.To - From) / Rate; Attack.Target = Target; Attack.Gap = FMath::Clamp(S.Reach + 11.f, 70.f, 110.f);
	// the step is stretched or shortened so that the fist lands on the target
	const float Need = Target ? float(FVector::Dist2D(Target->GetActorLocation(), GetActorLocation())) - Attack.Gap : S.Travel * 0.7f; Attack.Scale = S.Travel > 12.f ? FMath::Clamp(Need / S.Travel, 0.f, 2.4f) : 0.f; if (S.Travel <= 12.f) Attack.Glide = Target ? FMath::Clamp(Need / FMath::Max(0.1f, Attack.Strike), 0.f, 420.f) : 0.f;
	if (GetMove()) { GetMove()->FaceYaw = float(Face.Rotation().Yaw); GetMove()->TurnTime = 0.07f; GetMove()->MaxTurnRate = 900.f; } FightTime = 3.5f; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("swing", GetActorLocation() + FVector(0, 0, 50), bHeavy ? 0.9f : 0.6f, this);
}

void ASunsetCharacter::TickAttack(float Dt)
{
	if (StopTime > 0.f) return;
	Attack.Time += Dt; USunsetAnimInstance* A = GetAnim(); if (!A || !A->IsPlaying(Attack.Id)) { const bool bQ = Attack.bQueued, bH = Attack.bQueuedHeavy; const int32 Step = Attack.Step + 1; EndAttack(); if (bQ) { Attack.Step = Step; StartAttack(bH); } return; }
	if (Attack.Target.IsValid() && Attack.Time < Attack.Strike && GetMove()) GetMove()->FaceYaw = float((Attack.Target->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
	if (Attack.Time > Attack.Strike - 0.05f && Attack.Time < Attack.Strike + 0.09f) Strike(); if (Attack.Time > Attack.Strike) Attack.bLanded = true;
	if (Attack.bQueued && Attack.Time > Attack.Strike + 0.13f) { const int32 Step = Attack.bHeavy ? 0 : Attack.Step + 1; const bool bH = Attack.bQueuedHeavy; Attack = FAttack(); Attack.Step = Step; StartAttack(bH); }
}

void ASunsetCharacter::EndAttack()
{
	if (!Attack.Id) return; if (USunsetAnimInstance* A = GetAnim()) { A->Stop(Attack.Id, 0.22f); A->TakeRootMotion(); } Attack = FAttack(); if (GetMove()) GetMove()->FaceYaw.Reset();
}

void ASunsetCharacter::HitStop(AActor* Other, float Seconds)
{
	if (Stopped.IsValid()) Stopped->CustomTimeDilation = 1.f; Stopped = nullptr; StopTime = Seconds; if (USunsetAnimInstance* A = GetAnim()) A->Freeze(Seconds);
	if (Other && Other->IsA<ACharacter>()) { Stopped = Other; Other->CustomTimeDilation = 0.05f; }
}

void ASunsetCharacter::Strike()
{
	USunsetEvents* E = USunsetEvents::Get(this); const FVector Fwd = GetActorForwardVector(), Chest = GetActorLocation() + FVector(0, 0, 38); TArray<FHitResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetStrike), false, this);
	GetWorld()->SweepMultiByObjectType(Hits, Chest, Chest + Fwd * (Attack.bHeavy ? 112. : 98.), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(34.f), Q);
	for (const FHitResult& H : Hits)
	{
		AActor* A = H.GetActor(); ISunsetDamageable* D = Cast<ISunsetDamageable>(A); if (!D || Attack.Done.Contains(A) || D->IsDead()) continue; Attack.Done.Add(A);
		const bool bCar = A->IsA<ASunsetVehicle>(), bFinisher = Attack.Step == 2, bPolice = D->IsPolice(); if (!bCar && Attack.Done.Num() > (Attack.bHeavy ? 2 : 1)) continue;
		FSunsetDamageEvent Ev; Ev.Type = ESunsetDamage::Melee; Ev.Amount = bCar ? (Attack.bHeavy ? 3.f : 1.5f) : Attack.bHeavy ? Feel::HeavyDamage : bFinisher ? Feel::FinisherDamage : Feel::PunchDamage; Ev.Location = H.ImpactPoint.IsNearlyZero() ? A->GetActorLocation() : FVector(H.ImpactPoint); Ev.Causer = this; Ev.Responsible = this;
		const FVector Push = (A->GetActorLocation() - GetActorLocation()).GetSafeNormal2D(); Ev.Impulse = Push * (Attack.bHeavy ? 520. : bFinisher ? 330. : 130.) + FVector(0, 0, Attack.bHeavy ? 190. : 0.);
		const bool bFelt = D->TakeSunsetDamage(Ev) > 0.f || bCar, bKilled = !bCar && D->IsDead(); if (E && !bFelt) E->Sound("punch_miss", Ev.Location, 0.5f, A);		// friends of the story cannot be hurt: no crime, no panic
		if (E && bFelt)
		{
			E->Sound(bCar ? "punch_metal" : Attack.bHeavy || bFinisher ? "punch_heavy" : "punch", Ev.Location, 1.f, A); if (!bCar) E->Panic(GetActorLocation(), 1400.f, this);
			E->ReportCrime(bCar ? (bPolice ? ESunsetCrime::AssaultedPolice : ESunsetCrime::PropertyDamage) : bKilled ? (bPolice ? ESunsetCrime::KilledPolice : ESunsetCrime::KilledPedestrian) : bPolice ? ESunsetCrime::AssaultedPolice : ESunsetCrime::Assault, GetActorLocation(), this, A);
		}
		HitStop(A, Attack.bHeavy || bFinisher ? Feel::HeavyHitStop : Feel::HitStop); if (GetCameraBoom()) GetCameraBoom()->AddShake(Attack.bHeavy ? 0.5f : bFinisher ? 0.4f : 0.28f); FightTime = 4.f;
	}
}
