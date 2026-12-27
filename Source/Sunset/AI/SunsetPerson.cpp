#include "AI/SunsetPerson.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetTraffic.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

// ------------------------------------------------------------------ numbers that shape the feel (cm, seconds)
namespace Feel
{
	constexpr float HalfHeight = 90, Radius = 30;
	constexpr float PersonGap = 62;				// people keep at least this far apart
	constexpr float FightReach = 135, FightDamage = 7;
	constexpr float LieMin = 1.8f, LieMax = 3.6f, KnockOut = 14;
}

static float YawOf(const FVector2D& D) { return FMath::RadiansToDegrees(FMath::Atan2(float(D.Y), float(D.X))); }

ASunsetPerson::ASunsetPerson()
{
	PrimaryActorTick.bCanEverTick = false; AutoPossessAI = EAutoPossessAI::Disabled; bCollideWhenPlacing = false;
	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule")); RootComponent = Capsule; Capsule->InitCapsuleSize(Feel::Radius, Feel::HalfHeight);
	Capsule->SetCollisionObjectType(ECC_Pawn); Capsule->SetCollisionResponseToAllChannels(ECR_Ignore); Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block); Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); Capsule->SetGenerateOverlapEvents(false); Capsule->CanCharacterStepUpOn = ECB_No; Capsule->SetCanEverAffectNavigation(false);
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh")); Mesh->SetupAttachment(Capsule); Mesh->SetRelativeLocationAndRotation(FVector(0, 0, -Feel::HalfHeight), FRotator(0, -90, 0));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->SetGenerateOverlapEvents(false); Mesh->SetCanEverAffectNavigation(false); Mesh->bReceivesDecals = false; Mesh->KinematicBonesUpdateType = EKinematicBonesUpdateToPhysics::SkipAllBones; Mesh->bDisableMorphTarget = true; Mesh->bComponentUseFixedSkelBounds = true;
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered; Mesh->SetAnimInstanceClass(USunsetPersonAnim::StaticClass());
}

// ------------------------------------------------------------------ looks
void ASunsetPerson::SetLook(FName Wanted, int32 Seed)
{
	USunsetCrowd* C = Crowd.Get(); if (!C) { C = USunsetCrowd::Get(this); Crowd = C; } if (!C) return;
	const FSunsetLook* L = C->ChooseLook(Wanted, Seed); Rng.Initialize(Seed * 31 + 7); if (!L) return;
	Look = L->Id; bMale = !L->Has(TEXT("female")); bPolice = L->Has(TEXT("police")); Scale = L->Scale * (L->Has(TEXT("named")) ? 1.f : Rng.FRandRange(0.955f, 1.04f));
	USkeletalMesh* M = nullptr;
	for (const FString& Path : { L->Mesh, FString(bMale ? TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple") : TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")) })
	{
		if (M) break; if (const TObjectPtr<USkeletalMesh>* Known = C->Meshes.Find(Path)) M = *Known;
	}
	if (M && Mesh->GetSkeletalMeshAsset() != M) { Mesh->EmptyOverrideMaterials(); Mesh->SetSkeletalMesh(M); }
	Mesh->SetRelativeScale3D(FVector(Scale));
	if (L->Tints.Num()) for (int32 I = 0; I < Mesh->GetNumMaterials(); ++I)
	{
		UMaterialInstanceDynamic* D = Mesh->CreateDynamicMaterialInstance(I); if (!D) continue;
		for (const auto& T : L->Tints) if (T.Value.Num()) D->SetVectorParameterValue(T.Key, T.Value[(Seed + I * 5) % T.Value.Num()]);
	}
	Brave = Rng.FRand(); Pref = Rng.FRand(); WalkSpeed = Rng.FRandRange(112, 168); RunSpeed = Rng.FRandRange(400, 560) * (bMale ? 1.04f : 0.97f); if (L->Has(TEXT("old"))) { WalkSpeed *= 0.74f; RunSpeed *= 0.62f; Brave *= 0.45f; } if (L->Has(TEXT("sport")) && Rng.FRand() < 0.6f) WalkSpeed = Rng.FRandRange(250, 300);		// joggers
	if (USunsetPersonAnim* A = Anim())
	{
		FSunsetPersonPose& W = A->Want; const int32 Id = W.ActionId; W = FSunsetPersonPose(); W.ActionId = Id; Look0 = Rng.RandHelper(100000);
		const USunsetSky* Sky = USunsetSky::Get(this); const bool bLate = Sky && (Sky->GetHour() > 22 || Sky->GetHour() < 4); const float Odd = Rng.FRand(); bWalkPhone = false; FName Walk = bMale ? TEXT("walk_m") : TEXT("walk_f");
		if (L->Has(TEXT("police")) || L->Has(TEXT("thug")) || L->Has(TEXT("named"))) {} else if (L->Has(TEXT("old"))) Walk = TEXT("walk_elder"); else if (bLate && Odd < .07f) Walk = TEXT("walk_drunk"); else if (Odd < .16f) { Walk = TEXT("walk_phone"); bWalkPhone = true; } else if (Odd < .24f) Walk = TEXT("walk_hurry"); else if (L->Has(TEXT("tourist")) && Odd < .7f) Walk = TEXT("walk_tourist");
		Walk = C->Variant(Walk, Look0); UAnimSequence* Own = C->FindAnim(Walk); if (!Own) { bWalkPhone = false; Walk = bMale ? TEXT("Walk_Relaxed") : TEXT("Walk_Woman"); Own = C->FindAnim(Walk); }
		const float ClipSpeed = C->AnimSpeed(Walk, bMale ? 133.f : 128.f); if (Own && WalkSpeed < 200) WalkSpeed = ClipSpeed * Rng.FRandRange(.9f, 1.12f); ShowPhone(bWalkPhone);		// ground speeds: Content/Data/anim_sets.json
		W.Idle = C->FindAnim(C->Variant(TEXT("idle"), Look0)); if (!W.Idle) W.Idle = C->FindAnim(TEXT("Idle_Look")); if (!W.Idle) W.Idle = C->FindAnim(TEXT("MM_Idle")); W.Walk = Own ? Own : C->FindAnim(TEXT("MF_Unarmed_Walk_Fwd")); W.WalkSpeed = !Own ? 300.f : ClipSpeed; W.Lean = Rng.FRandRange(-4, 3); W.IdleStart = Rng.FRand() * 8; SetGait(false);
	}
}

// ------------------------------------------------------------------ poses
struct FPoseName { ESunsetPose Pose; const TCHAR* Anim; };
static const FPoseName PoseNames[] = { { ESunsetPose::Drive, TEXT("Sit_Drive") }, { ESunsetPose::Sit, TEXT("Sit_Bench") }, { ESunsetPose::Sit, TEXT("Sit_Passenger") }, { ESunsetPose::Lounge, TEXT("Sit_Lounger") }, { ESunsetPose::Cower, TEXT("Cower") },
	{ ESunsetPose::Phone, TEXT("Phone_Idle") }, { ESunsetPose::Film, TEXT("Film_Phone") }, { ESunsetPose::HandsUp, TEXT("HandsUp") }, { ESunsetPose::Lean, TEXT("Lean_Wall") } };

void ASunsetPerson::SetGait(bool bPanic)
{
	USunsetPersonAnim* A = Anim(); if (!A || !Crowd.IsValid()) return; const FName Run = Crowd->Variant(bPanic ? TEXT("Flee_Run") : TEXT("Jog_Relaxed"), Look0); UAnimSequence* Own = Crowd->FindAnim(Run);
	A->Want.Run = Own ? Own : Crowd->FindAnim(TEXT("MF_Unarmed_Jog_Fwd")); A->Want.RunSpeed = !Own ? 600.f : Crowd->AnimSpeed(Run, bPanic ? 534.f : 289.f);
}

void ASunsetPerson::ShowPhone(bool bOn)
{
	if (!bOn) { if (Phone) Phone->SetVisibility(false); return; }
	if (!Phone)
	{
		UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")); Phone = NewObject<UStaticMeshComponent>(this); Phone->SetStaticMesh(Cube); Phone->SetCollisionEnabled(ECollisionEnabled::NoCollision); Phone->SetCastShadow(false); Phone->SetupAttachment(Mesh, TEXT("hand_r")); Phone->SetRelativeScale3D(FVector(0.15, 0.009, 0.075));
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/Materials/MI/Plastic_Black.Plastic_Black"))) Phone->SetMaterial(0, M);		// engine materials are not in the packaged game
		Phone->SetRelativeLocation(FVector(bMale ? 8 : -8, bMale ? 2.6 : -2.6, 0)); Phone->RegisterComponent();
	}
	Phone->SetVisibility(true);
}

void ASunsetPerson::SetPose(ESunsetPose P)
{
	USunsetPersonAnim* A = Anim(); if (!A) return; Mesh->SetComponentTickEnabled(true); FreezeIn = -1; ShowPhone(P == ESunsetPose::Phone || P == ESunsetPose::Film);
	for (const FPoseName& N : PoseNames) if (N.Pose == P) if (UAnimSequence* S = Crowd.IsValid() ? Crowd->FindAnim(Crowd->Variant(N.Anim, Look0)) : nullptr) { A->Want.Pose = ESunsetPose::None; A->Want.Action = S; A->Want.bActionLoop = true; A->Want.ActionRate = 1; A->Want.ActionBlend = 0.3f; A->Want.ActionStart = Rng.FRand() * S->GetPlayLength(); ++A->Want.ActionId; return; }
	A->Want.Pose = P; if (A->Want.Action && A->Want.bActionLoop) { A->Want.Action = nullptr; ++A->Want.ActionId; }
}

void ASunsetPerson::PlayAnim(FName Name, bool bLoop, float Blend)
{
	USunsetPersonAnim* A = Anim(); UAnimSequence* S = Crowd.IsValid() ? Crowd->FindAnim(Name) : nullptr; if (!A) return; Mesh->SetComponentTickEnabled(true); FreezeIn = -1;
	if (!S) { for (const FPoseName& N : PoseNames) if (Name == N.Anim) A->Want.Pose = N.Pose; return; }
	A->Want.Pose = ESunsetPose::None; A->Want.Action = S; A->Want.bActionLoop = bLoop; A->Want.ActionBlend = Blend; A->Want.ActionRate = 1; A->Want.ActionStart = 0; ++A->Want.ActionId;
}
void ASunsetPerson::StopAnim(float Blend) { ShowPhone(bWalkPhone); if (USunsetPersonAnim* A = Anim()) { A->Want.Pose = ESunsetPose::None; A->Want.ActionBlend = Blend; if (A->Want.Action) { A->Want.Action = nullptr; ++A->Want.ActionId; } } }

/** Where the hips are, from the point between the feet: X front, Y right, Z up. */
FVector ASunsetPerson::HipOffset(ESunsetPose P) const
{
	for (const FPoseName& N : PoseNames) if (N.Pose == P) if (Crowd.IsValid() && Crowd->FindAnim(N.Anim)) return FVector(0, 0, 45) * Scale;		// the drawn ones all keep the hips over the root
	const float Drop = P == ESunsetPose::Lounge ? 52.f : 38.f; return FVector(-3, 0, 93 - Drop) * Scale;
}

// ------------------------------------------------------------------ state
void ASunsetPerson::SetState(ESunsetPersonState S, float Time)
{
	if (State == ESunsetPersonState::Cower || State == ESunsetPersonState::Film || State == ESunsetPersonState::Sit || State == ESunsetPersonState::Stand) StopAnim(0.3f);
	State = S; StateAge = 0; StateLeft = Time; WaitTime = 0;
	if (USunsetPersonAnim* A = Anim()) { A->Want.HeadYaw = A->Want.HeadPitch = 0; }
	if (S == ESunsetPersonState::Cower) SetPose(ESunsetPose::Cower); else if (S == ESunsetPersonState::Film) SetPose(ESunsetPose::Film); SetGait(S == ESunsetPersonState::Flee || S == ESunsetPersonState::Dodge || S == ESunsetPersonState::Fight);
}

void ASunsetPerson::Place(bool bTeleport)
{
	SetActorLocationAndRotation(Feet + FVector(0, 0, Feel::HalfHeight), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	if (bTeleport) { GroundZ = Feet.Z; GroundIn = 0; Velocity = FVector::ZeroVector; Speed = 0; Avoid = 0; }
}

void ASunsetPerson::SetTier(int32 T, bool bNear)
{
	if (T == LastTier && bNear == bWasNear) return; LastTier = T; bWasNear = bNear; const bool bSolid = bNear && State != ESunsetPersonState::InCar && State != ESunsetPersonState::Ragdoll && State != ESunsetPersonState::Dead;
	Capsule->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	Mesh->SetComponentTickEnabled(T < 4); Mesh->SetComponentTickInterval(T == 0 ? 0.f : T == 1 ? 0.03f : T == 2 ? 0.066f : 0.12f); if (T < 4) Mesh->SetCastShadow(T < 3);		// 4: out of sight, the pose sleeps
}

void ASunsetPerson::Think(float Dt, int32 Tier, bool bNear)
{
	if (ScareIn > 0 && (ScareIn -= Dt) <= 0 && !bScripted) Crowd->Decide(this);
	StateAge += Dt; SetTier(Tier, bNear); HurtLeft = FMath::Max(0.f, HurtLeft - Dt);
	switch (State)
	{
	case ESunsetPersonState::Walk: ThinkWalk(Dt, Tier, false); break;
	case ESunsetPersonState::Flee:
		StateLeft -= Dt; if (const AActor* T = Threat.Get()) if (StateAge < 6) ThreatAt = T->GetActorLocation();
		if (StateLeft <= 0) { if (FVector::DistSquared2D(Feet, ThreatAt) > FMath::Square(3000.f) || StateAge > 30) { SetState(ESunsetPersonState::Walk); break; } StateLeft = 4; }
		ThinkWalk(Dt, Tier, true); break;
	case ESunsetPersonState::Wait:
	{
		WaitTime += Dt; const FVector2D D = bNextForward ? Crowd->Edges[NextEdge].Dir : -Crowd->Edges[NextEdge].Dir; const FVector Look2 = Feet + FVector(D.X, D.Y, 0) * 100; MoveTo(Feet, 0, Dt, Tier, &Look2);
		if (USunsetPersonAnim* A = Anim(); A && Tier < 2) A->Want.HeadYaw = 55 * FMath::Sin(WaitTime * 0.9f + Pref * 6);
		if ((StateLeft -= Dt) > 0) break; StateLeft = 0.15f;
		if (MayCross(NextEdge, bNextForward)) { if (WaitTime > 0.4f) { StateLeft = Rng.FRandRange(0.05f, 0.5f); WaitTime = -10; break; } SetState(ESunsetPersonState::Walk); Edge = NextEdge; bForward = bNextForward; NextEdge = INDEX_NONE; PickNext(nullptr); }
		else if (WaitTime < -5) WaitTime = 0.5f;
		else if (WaitTime > 45) { const int32 Not = NextEdge; for (int32 I = 0; I < 6 && NextEdge == Not; ++I) PickNext(nullptr); SetState(ESunsetPersonState::Walk); }
		break;
	}
	case ESunsetPersonState::Stand:
	{
		const FVector P = Home.GetLocation(), F = P + Home.GetRotation().GetForwardVector() * 100; const AActor* Fr = Friend.Get(); const FVector To = Fr ? Fr->GetActorLocation() : F;
		if (StateLeft > 0 && (StateLeft -= Dt) <= 0) { RejoinNet(); break; }
		if (FVector::DistSquared2D(Feet, P) > 45 * 45) MoveTo(P, WalkSpeed, Dt, Tier); else MoveTo(Feet, 0, Dt, Tier, &To);
		if ((TalkIn -= Dt) < 0 && Tier < 2)
		{
			TalkIn = Rng.FRandRange(6, 11); if (Kind == TEXT("talk") || Fr) { PlayAnim(Crowd.IsValid() ? Crowd->Variant(TEXT("talk"), Rng.RandHelper(1000)) : FName(TEXT("Talk_01")), false, 0.35f); if (USunsetPersonAnim* A = Anim()) { A->Want.HeadYaw = Rng.FRandRange(-28, 28); A->Want.HeadPitch = Rng.FRandRange(-8, 6); } }
			else if (Kind == TEXT("look")) { PlayAnim(Crowd.IsValid() ? Crowd->Variant(TEXT("idle"), Rng.RandHelper(1000)) : FName(TEXT("Idle_Look")), false, 0.4f); if (USunsetPersonAnim* A = Anim()) A->Want.HeadYaw = Rng.FRandRange(-45, 45); }
		}
		break;
	}
	case ESunsetPersonState::Sit: if ((TalkIn -= Dt) < 0 && Tier < 2) { TalkIn = Rng.FRandRange(4, 12); if (USunsetPersonAnim* A = Anim()) { A->Want.HeadYaw = Rng.FRandRange(-50, 50); A->Want.HeadPitch = Rng.FRandRange(-14, 6); } } break;
	case ESunsetPersonState::Cower: MoveTo(Feet, 0, Dt, Tier); if ((StateLeft -= Dt) <= 0) { if (Rng.FRand() < 0.6f) RunFrom(Threat.Get(), ThreatAt, 6); else RejoinNet(); } break;
	case ESunsetPersonState::Film:
	{
		if (const AActor* T = Threat.Get()) ThreatAt = T->GetActorLocation(); MoveTo(Feet, 0, Dt, Tier, &ThreatAt); const double D2 = FVector::DistSquared2D(Feet, ThreatAt);
		if (D2 < 700 * 700) RunFrom(Threat.Get(), ThreatAt, 8); else if ((StateLeft -= Dt) <= 0 || D2 > 7000.0 * 7000.0) RejoinNet();
		break;
	}
	case ESunsetPersonState::Stumble: case ESunsetPersonState::Dodge:
		Velocity *= FMath::Exp(-Dt * (State == ESunsetPersonState::Dodge ? 1.2f : 3.2f)); Feet += Velocity * Dt; Speed = float(Velocity.Size2D()); if (State == ESunsetPersonState::Dodge) Yaw = FMath::FixedTurn(Yaw, YawOf(FVector2D(Velocity)), 700 * Dt); MoveTo(Feet, 0, 0, Tier);
		if ((StateLeft -= Dt) <= 0) { if (bScripted) SetState(ESunsetPersonState::Stand); else RejoinNet(); } break;
	case ESunsetPersonState::Fight: ThinkFight(Dt, Tier); break;
	case ESunsetPersonState::Go: case ESunsetPersonState::ToCar: ThinkGo(Dt, Tier); break;
	case ESunsetPersonState::CarClip: ThinkCar(Dt); break;
	case ESunsetPersonState::Ragdoll: ThinkBody(Dt); break;
	case ESunsetPersonState::GetUp:
		MoveTo(Feet, 0, Dt, Tier); if (StateAge > 0.9f) if (USunsetPersonAnim* A = Anim()) A->Want.Pose = ESunsetPose::None;
		if (StateAge > 2.f) { if (bScripted) { Home = FTransform(FRotator(0, Yaw, 0), Feet); SetState(ESunsetPersonState::Stand); } else Crowd->React(this, Threat.Get(), Health < 60 || Brave < 0.7f ? ESunsetReaction::Scared : ESunsetReaction::Bumped); }
		break;
	case ESunsetPersonState::InCar: if (!GetAttachParentActor()) { PulledOut(); return; } if (FreezeIn > 0) { if (Mesh->WasRecentlyRendered(0.1f)) FreezeIn -= Dt; if (FreezeIn <= 0) Mesh->SetComponentTickEnabled(false); } return;		// once the pose stands, sitting costs nothing
	case ESunsetPersonState::Dead: return;
	}
	if (USunsetPersonAnim* A = Anim()) A->Want.Speed = State == ESunsetPersonState::Sit ? 0.f : Speed;
	if (State != ESunsetPersonState::Ragdoll && State != ESunsetPersonState::InCar && State != ESunsetPersonState::Sit && (Speed > 1 || Tier < 2 || StateAge < 1)) Place();
}

FString ASunsetPerson::Describe() const { return FString::Printf(TEXT("%s state %d edge %d %s along %.0f switch %.0f lat %.0f next %d speed %.0f avoid %.0f wall %.0f post %d"), *Look.ToString(), int32(State), Edge, bForward ? TEXT("fwd") : TEXT("back"), Along, SwitchAt, Lat, NextEdge, Speed, Avoid, WallSide, Post); }

// ------------------------------------------------------------------ moving
void ASunsetPerson::MoveTo(const FVector& Goal, float WantSpeed, float Dt, int32 Tier, const FVector* Face)
{
	FVector2D To(Goal - Feet); const float Dist = float(To.Size()); FVector2D Dir = Dist > 1 ? To / Dist : FVector2D(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw)));
	const FVector2D Me(Feet); FVector2D Push(0, 0); float V = Dist > 1 ? WantSpeed : 0.f, Aside = 0;
	if (Tier < 3)
	{
		auto Near = [&](const FVector2D& P, const FVector2D& PV, float Gap, bool bPole)
		{
			const FVector2D D = P - Me; const float L = float(D.Size()); if (L > 330) return; const float Ahead = float(D | Dir), Off = float(FVector2D::CrossProduct(Dir, D));
			if (L < Gap && L > 0.1f) Push -= D / L * (Gap - L);
			if (V > 10 && Ahead > 0 && FMath::Abs(Off) < Gap + 22 && V - float(PV | Dir) > 15) { Aside += (Off > 0 || (Off == 0 && Pref > 0.5f) ? -1.f : 1.f) * (Gap + 26 - FMath::Abs(Off)) * (1 - Ahead / 340); if (!bPole && Ahead < 105 && FMath::Abs(Off) < Gap * 0.7f) V = FMath::Min(V, FMath::Max(25.f, float(PV | Dir))); }
		};
		for (const ASunsetPerson* P : Crowd->People) if (P != this && FMath::Abs(P->Feet.X - Feet.X) < 330 && FMath::Abs(P->Feet.Y - Feet.Y) < 330 && P != Friend.Get() && P->State != ESunsetPersonState::Sit) Near(FVector2D(P->Feet), FVector2D(P->Velocity), P->State == ESunsetPersonState::Dead || P->State == ESunsetPersonState::Ragdoll ? 85.f : Feel::PersonGap, false);
		if (Tier < 2) for (int32 X = -1; X <= 1; ++X) for (int32 Y = -1; Y <= 1; ++Y) if (const auto* C = Crowd->Poles.Find(FIntPoint(FMath::FloorToInt(Feet.X / 400) + X, FMath::FloorToInt(Feet.Y / 400) + Y))) for (const FVector2D& P : *C) Near(P, FVector2D::ZeroVector, 44, true);
		if (Tier == 0) if (const ASunsetCharacter* P = ASunsetCharacter::Get(this); P && !P->IsDriving() && P != Threat.Get() && FMath::Abs(P->GetActorLocation().Z - Feet.Z) < 200) Near(FVector2D(P->GetActorLocation()), FVector2D(P->GetVelocity()), 66, false);
	}
	// low walls, benches, planters: feel for them near the player only
	if (Tier == 0 && V > 20 && Dt > 0)
	{
		AvoidLeft -= Dt; if (AvoidLeft <= 0) WallSide = 0;
		if ((ProbeIn -= Dt) <= 0)
		{
			ProbeIn = 0.3f; static const FCollisionQueryParams Q(TEXT("SunsetPersonProbe"), false); const FCollisionObjectQueryParams O(ECC_WorldStatic); const FVector From = Feet + FVector(0, 0, 48);
			auto Hit = [&](const FVector2D& D, float L) { FHitResult H; return GetWorld()->LineTraceSingleByObjectType(H, From, From + FVector(D.X, D.Y, 0) * L, O, Q) && H.ImpactNormal.Z < 0.6f; };
			if (Hit(Dir, 60 + V * 0.6f)) { const bool bR = Hit(Dir.GetRotated(48), 130), bL = Hit(Dir.GetRotated(-48), 130); WallSide = bR == bL ? (Pref > 0.5f ? 1.f : -1.f) : bR ? -1.f : 1.f; AvoidLeft = 0.7f; }
		}
	}
	Avoid = FMath::FInterpTo(Avoid, FMath::Clamp(Aside + WallSide * 90, -110.f, 110.f), Dt, 5.f);
	if (Dt > 0)
	{
		const FVector2D Right(-Dir.Y, Dir.X); FVector2D Vel = Dir * V + Right * FMath::Clamp(Avoid * 1.1f, -0.75f * V, 0.75f * V); const float L = float(Vel.Size()); if (L > V && L > 0) Vel *= V / L;
		const float Goal2 = V <= 0 ? 0.f : float(Vel.Size()); Speed = FMath::FInterpConstantTo(Speed, Goal2, Dt, Goal2 > Speed ? (WantSpeed > 250 ? 700.f : 260.f) : 750.f); if (Dist < 60 && V > 0) Speed = FMath::Min(Speed, FMath::Max(40.f, Dist * 3));
		FVector2D Way2 = L > 1 ? Vel / FMath::Max(1.f, float(Vel.Size())) : Dir; Velocity = FVector(Way2 * Speed, 0); FVector2D StepV = Way2 * Speed * Dt; if (V > 0 && StepV.Size() > Dist) StepV = To;
		Feet += FVector(StepV + Push * FMath::Min(1.f, Dt * 6), 0);
		if (Tier == 0 && Speed > 30 && (StepRoom -= Speed * Dt) <= 0)		// quiet steps of the people next to the player
		{
			StepRoom = Speed > 230 ? 135 : 70; const FName K = Edge == INDEX_NONE ? NAME_None : Crowd->City->WalkEdges[Edge].Kind;
			if (Crowd->Cars.IsValid() && FVector::DistSquared2D(Feet, Crowd->Cars->GetObserver().Eye) < 1000 * 1000) if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(K == TEXT("crossing") ? TEXT("step_asphalt") : K == TEXT("boardwalk") ? TEXT("step_wood") : K == TEXT("park") ? TEXT("step_gravel") : TEXT("step_concrete"), Feet, Speed > 230 ? 0.4f : 0.2f, this);
		}
		const float WantYaw = Speed > 18 ? YawOf(Way2) : Face ? YawOf(FVector2D(*Face - Feet)) : Yaw; Yaw = FMath::FixedTurn(Yaw, WantYaw, Dt * (Speed > 250 ? 620.f : Speed > 18 ? 330.f : 200.f));
	}
	if ((GroundIn -= Dt) <= 0 && (Speed > 1 || StateAge < 1.5f || Dt == 0))
	{
		GroundIn = Tier == 0 ? 0.07f : Tier == 1 ? 0.2f : 0.6f; FHitResult H; static const FCollisionQueryParams Q(TEXT("SunsetPersonGround"), false);
		if (GetWorld()->LineTraceSingleByObjectType(H, Feet + FVector(0, 0, 75), Feet - FVector(0, 0, 160), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { if (H.ImpactPoint.Z < Feet.Z + 38 || StateAge < 0.2f) GroundZ = H.ImpactPoint.Z; }
		else if (Edge != INDEX_NONE) GroundZ = Crowd->Edges[Edge].ZA;
	}
	Feet.Z = FMath::Abs(Feet.Z - GroundZ) > 120 ? GroundZ : FMath::FInterpTo(Feet.Z, GroundZ, FMath::Max(Dt, 0.001f), 14.f);
}

void ASunsetPerson::JoinNet(int32 E, bool bFwd, float A)
{
	Edge = E; bForward = bFwd; NextEdge = INDEX_NONE; const auto& I = Crowd->Edges[E]; const float Lo = bFwd ? I.Min : -I.Max, Hi = bFwd ? I.Max : -I.Min; Lat = FMath::Lerp(FMath::Max(Lo, -25.f), Hi, 0.1f + 0.8f * Pref); Along = bFwd ? A : I.Len - A; PickNext(nullptr);
}

void ASunsetPerson::RejoinNet()
{
	int32 E; float A; const float D = Crowd->NearestEdge(Feet, E, A, true); if (E == INDEX_NONE) return; SetState(ESunsetPersonState::Walk); Friend = nullptr; Kind = NAME_None;
	const auto& I = Crowd->Edges[E]; JoinNet(E, (FVector2D(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw))) | I.Dir) >= 0, A);
	if (D > 260) { Way = { Crowd->EdgePoint(E, A, 0) }; WayYaw = NAN; bWayRun = false; State = ESunsetPersonState::Go; Then = [this]() { SetState(ESunsetPersonState::Walk); }; }
}

void ASunsetPerson::RunFrom(AActor* From, const FVector& At, float Time)
{
	Threat = From; ThreatAt = At; const bool bOnNet = Edge != INDEX_NONE && (State == ESunsetPersonState::Walk || State == ESunsetPersonState::Wait || State == ESunsetPersonState::Flee); int32 E = Edge; float A = 0, D = 0; Friend = nullptr; Kind = NAME_None;
	if (!bOnNet) D = Crowd->NearestEdge(Feet, E, A, true); if (E == INDEX_NONE) return;
	const FVector Away = (Feet - At).GetSafeNormal2D();
	if (D > 500) { Way = { Feet + Away * 1700 }; WayYaw = NAN; bWayRun = true; SetState(ESunsetPersonState::Go); Then = [this]() { SetState(ESunsetPersonState::Cower, 6); }; return; }	// on the beach: just run
	SetState(ESunsetPersonState::Flee, Time); JoinNet(E, (FVector2D(Away) | Crowd->Edges[E].Dir) >= 0, A); PickNext(&ThreatAt);
}

void ASunsetPerson::PickNext(const FVector* AwayFrom)
{
	const USunsetCity* City = Crowd->City.Get(); const FSunsetWalkEdge& W = City->WalkEdges[Edge]; const int32 Node = bForward ? W.B : W.A; const auto& I = Crowd->Edges[Edge]; const FVector2D D = bForward ? I.Dir : -I.Dir;
	float Best = -1e9f; NextEdge = Edge; bNextForward = !bForward;
	const FVector2D Away = AwayFrom ? FVector2D(City->WalkNodes[Node].Pos - *AwayFrom).GetSafeNormal() : FVector2D::ZeroVector;
	for (int32 E : City->WalkNodes[Node].Edges)
	{
		if (E == Edge) continue; const FSunsetWalkEdge& X = City->WalkEdges[E]; const bool bF = X.A == Node; const FVector2D D2 = bF ? Crowd->Edges[E].Dir : -Crowd->Edges[E].Dir;
		float Score = AwayFrom ? float(D2 | Away) * 2 + Rng.FRand() * 0.5f - (X.bCrossing ? 0.35f : 0.f) : Rng.FRand() * (1.f + 0.45f * float(D | D2)) * (X.bCrossing ? 0.72f : X.Kind == TEXT("sidewalk") ? 1.f : 1.15f);
		if (Score > Best) { Best = Score; NextEdge = E; bNextForward = bF; }
	}
	const auto& N = Crowd->Edges[NextEdge]; const FVector2D D2 = bNextForward ? N.Dir : -N.Dir; SwitchAt = I.Len;
	const float C = float(FVector2D::CrossProduct(D, D2)); if (NextEdge == Edge) { SwitchAt -= 25; return; }
	const float Lo = bNextForward ? N.Min : -N.Max, Hi = bNextForward ? N.Max : -N.Min, L2 = FMath::Lerp(FMath::Max(Lo, -25.f), Hi, 0.1f + 0.8f * Pref);
	if (FMath::Abs(C) > 0.25f) { const FVector2D R1(-D.Y, D.X), R2(-D2.Y, D2.X); SwitchAt += FMath::Clamp(float(FVector2D::CrossProduct(R2 * L2 - R1 * Lat, D2)) / C, -170.f, City->WalkEdges[NextEdge].bCrossing ? 25.f : 90.f); }
}

/** Green man with enough time left, or a gap in the traffic (or cars that already stop for me). */
bool ASunsetPerson::MayCross(int32 E, bool bFwd)
{
	const USunsetCity* City = Crowd->City.Get(); const USunsetTraffic* T = Crowd->Cars.Get(); const FSunsetWalkEdge& W = City->WalkEdges[E]; const auto& I = Crowd->Edges[E]; const float Pace = WalkSpeed * 1.12f, Need = (I.Len - 260) / Pace;
	if (W.SignalNode != INDEX_NONE)
	{
		bool bYellow; if (City->SignalPhaseNow(W.SignalNode, bYellow) != W.SignalPhase || bYellow || !T) return false;
		const FSunsetNode& N = City->Nodes[W.SignalNode]; const float Age = T->SignalAge(W.SignalNode); return Age < FMath::Max(3.5f, N.GreenTime + N.YellowTime - Need);
	}
	if (!T || !T->Roads().IsReady()) return true;
	const float Start = bFwd ? 0 : I.Len; const TArray<FSunsetRoads::FEdgeLane>* Lanes = T->Roads().EdgeLanes.Find(E);
	if (Lanes) for (const FSunsetTrafficCar& C : T->GetCars())
	{
		if (C.V < 90) continue; float D = -C.Path.S - C.Length * 0.5f;
		for (int32 K = 0; K < C.Path.Lanes.Num() && D < 6500; D += T->Roads().Lane(C.Path.Lanes[K++]).Length) for (const auto& X : *Lanes) if (X.Lane == C.Path.Lanes[K])
		{
			const float Gap = D + X.S; if (Gap < -C.Length - 60) continue; const float Mine = (FMath::Abs(X.T - Start) + 170) / Pace, Its = FMath::Max(0.f, Gap) / C.V;
			if (Its < Mine + 0.9f && !(C.V < 420 && Gap > 260 && C.A < -20)) return false;
		}
	}
	const FVector2D Mid = I.A + I.Dir * I.Len * 0.5f;
	for (const FSunsetRoadBody& B : T->GetBodies())
	{
		const float V = float(B.V.Size()); if (B.bPerson || V < 150) continue; const FVector2D D = Mid - B.P; const float A = float(D | B.V) / V; if (A > -300 && A / V < Need * 0.6f + 1.5f && FMath::Abs(float(FVector2D::CrossProduct(B.V, D))) / V < I.Len * 0.6f) return false;
	}
	return true;
}

void ASunsetPerson::ThinkWalk(float Dt, int32 Tier, bool bPanic)
{
	if (Edge == INDEX_NONE) { RejoinNet(); return; }
	const USunsetCity* City = Crowd->City.Get(); const auto* I = &Crowd->Edges[Edge]; FVector2D D = bForward ? I->Dir : -I->Dir, S = bForward ? I->A : I->A + I->Dir * I->Len; Along = float((FVector2D(Feet) - S) | D);
	if (NextEdge == INDEX_NONE) PickNext(bPanic ? &ThreatAt : nullptr);
	if (Along >= SwitchAt - 8)
	{
		if (City->WalkEdges[NextEdge].bCrossing && NextEdge != Edge && !(bPanic && Brave < 0.8f) && !MayCross(NextEdge, bNextForward)) { if (bPanic) { const int32 Not = NextEdge; for (int32 K = 0; K < 4 && NextEdge == Not; ++K) PickNext(&ThreatAt); if (NextEdge != Not) return; } SetState(ESunsetPersonState::Wait, 0.2f); return; }
		Edge = NextEdge; bForward = bNextForward; NextEdge = INDEX_NONE; I = &Crowd->Edges[Edge]; D = bForward ? I->Dir : -I->Dir; S = bForward ? I->A : I->A + I->Dir * I->Len; Along = float((FVector2D(Feet) - S) | D); const float OldLat = Lat; Lat = float(FVector2D::CrossProduct(D, FVector2D(Feet) - S)); PickNext(bPanic ? &ThreatAt : nullptr); (void)OldLat;
	}
	if (const FSunsetWalkEdge& W = City->WalkEdges[Edge]; !bPanic && W.SignalNode != INDEX_NONE && Along > 60 && Along < 270)		// held up at the first steps and the light has changed: back to the kerb
	{
		bool bY; if (City->SignalPhaseNow(W.SignalNode, bY) != W.SignalPhase) { bForward = !bForward; NextEdge = INDEX_NONE; Lat = -Lat; PickNext(nullptr); return; }
	}
	const bool bZebra = City->WalkEdges[Edge].bCrossing; const FVector2D R(-D.Y, D.X); const float Lo = bForward ? I->Min : -I->Max, Hi = bForward ? I->Max : -I->Min;
	Lat = FMath::FInterpConstantTo(Lat, FMath::Lerp(FMath::Max(Lo, -25.f), Hi, 0.1f + 0.8f * Pref), Dt, 70);
	float Pace = bPanic ? RunSpeed : WalkSpeed; if (bZebra && !bPanic) { Pace *= 1.12f; const FSunsetWalkEdge& W = City->WalkEdges[Edge]; bool bY; if (W.SignalNode != INDEX_NONE && (City->SignalPhaseNow(W.SignalNode, bY) != W.SignalPhase || bY) && Along < I->Len - 120) Pace = FMath::Max(Pace, 270.f); }
	const float Look2 = bPanic ? 220.f : 130.f; FVector2D Goal;
	if (Along + Look2 > SwitchAt && NextEdge != Edge && !City->WalkEdges[NextEdge].bCrossing) { const auto& N = Crowd->Edges[NextEdge]; const FVector2D D2 = bNextForward ? N.Dir : -N.Dir; Goal = S + D * SwitchAt + R * Lat + D2 * (Along + Look2 - SwitchAt); }
	else Goal = S + D * FMath::Max(Along + 40, FMath::Min(Along + Look2, SwitchAt + 30)) + R * Lat;
	if (const float Fwd = float((Goal - FVector2D(Feet)) | D); Fwd < 30) Goal += D * (30 - Fwd);		// always on towards the corner
	const float Before = float(FVector2D::CrossProduct(D, FVector2D(Feet) - S)); MoveTo(FVector(Goal, Feet.Z), Pace, Dt, Tier);
	float Now = float(FVector2D::CrossProduct(D, FVector2D(Feet) - S)); const float Fix = FMath::Clamp(Now, FMath::Min(Lo - 12, Before), FMath::Max(Hi + 12, Before)) - Now; if (Fix != 0) Feet += FVector(R * Fix, 0);	// stay on the pavement
}

void ASunsetPerson::ThinkGo(float Dt, int32 Tier)
{
	if (State == ESunsetPersonState::ToCar && !Way.Num())		// at the door
	{
		ASunsetVehicle* V = Vehicle.Get(); if (!V) { SetState(ESunsetPersonState::Stand); return; }
		if (Seat == 0 && Crowd->FindAnim(TEXT("Car_Enter_L"))) { SetState(ESunsetPersonState::CarClip); bClipIn = true; ClipTime = 0; PlayAnim(TEXT("Car_Enter_L"), false, 0.2f); return; }
		StateLeft += Dt; V->SetDoor(Seat, FMath::Clamp(StateLeft / 0.45f, 0.f, 1.f)); const FVector C = V->GetSeatTransform(Seat).GetLocation(); MoveTo(Feet, 0, Dt, Tier, &C);
		if (StateLeft > 0.9f) { V->SetDoor(Seat, 0); AttachToSeat(); } return;
	}
	if (!Way.Num()) return; const bool bLast = Way.Num() == 1; const float D = float(FVector::Dist2D(Feet, Way[0]));
	if (D < (bLast ? 14 : 70)) { Way.RemoveAt(0); if (Way.Num()) return; if (State == ESunsetPersonState::ToCar) { StateLeft = 0; return; } Home = FTransform(FRotator(0, FMath::IsNaN(WayYaw) ? Yaw : WayYaw, 0), Feet); TFunction<void()> Do = MoveTemp(Then); Then = nullptr; if (Do) Do(); else SetState(ESunsetPersonState::Stand); return; }
	const FVector Goal = Way[0]; MoveTo(Goal, bWayRun ? RunSpeed : WalkSpeed, Dt, Tier);
	if (StateAge > 90 || (State == ESunsetPersonState::ToCar && StateAge > 14)) { Feet = Way.Last(); Way.SetNum(1); Place(true); StateAge = 0; }		// stuck behind something: be there
}

void ASunsetPerson::ThinkFight(float Dt, int32 Tier)
{
	AActor* T = Threat.Get(); const ASunsetCharacter* P = Cast<ASunsetCharacter>(T); StateLeft -= Dt; ISunsetDamageable* Dm = Cast<ISunsetDamageable>(T);
	if (!T || StateLeft <= 0 || (P && P->IsDriving()) || (Dm && Dm->IsDead()) || FVector::DistSquared2D(Feet, T->GetActorLocation()) > 1600.0 * 1600.0) { Crowd->Shout(this, ESunsetBark::Angry); RejoinNet(); return; }
	const FVector At = T->GetActorLocation(); const float D = float(FVector::Dist2D(Feet, At)); NextBlow -= Dt;
	if (BlowIn > 0) { if ((BlowIn -= Dt) <= 0 && D < Feel::FightReach + 25) { FSunsetDamageEvent E; E.Amount = Feel::FightDamage; E.Type = ESunsetDamage::Melee; E.Impulse = (At - Feet).GetSafeNormal2D() * 160; E.Location = At; E.Causer = this; E.Responsible = this; Dm->TakeSunsetDamage(E); if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("punch"), At, 0.8f, this); } MoveTo(Feet, 0, Dt, Tier, &At); return; }
	if (D > Feel::FightReach) MoveTo(At, D > 350 ? 380.f : 190.f, Dt, Tier); else { MoveTo(Feet, 0, Dt, Tier, &At); if (NextBlow <= 0 && Dm && HurtLeft <= 0) { NextBlow = Rng.FRandRange(1.2f, 2.3f); BlowIn = 0.42f; PlayAnim(Rng.FRand() < 0.5f ? TEXT("MM_Attack_01") : TEXT("MM_Attack_02"), false, 0.12f); } }
}

// ------------------------------------------------------------------ told by missions
void ASunsetPerson::WalkTo(const FVector& Ground, bool bRun, float ArriveYaw)
{
	if (IsDead() || !Crowd.IsValid()) return; StopAnim(); Friend = nullptr; Way = FVector::DistSquared2D(Feet, Ground) > FMath::Square(1500.f) ? Crowd->FindWalk(Feet, Ground) : TArray<FVector>{ Ground };
	SetState(ESunsetPersonState::Go); bWayRun = bRun; WayYaw = ArriveYaw; Then = nullptr;
}
void ASunsetPerson::StopWalking() { Way.Reset(); Then = nullptr; Home = FTransform(FRotator(0, Yaw, 0), Feet); SetState(ESunsetPersonState::Stand); }
void ASunsetPerson::SetTalkingTo(AActor* Other) { if (IsDead()) return; if (Other) { Home = FTransform(FRotator(0, Yaw, 0), Feet); Kind = TEXT("talk"); SetState(ESunsetPersonState::Stand); TalkIn = 0; } else { Kind = NAME_None; StopAnim(); } Friend = Other; }
void ASunsetPerson::SetHandsUp(bool bOn) { if (bOn) { StopWalking(); SetPose(ESunsetPose::HandsUp); } else SetPose(ESunsetPose::None); }

void ASunsetPerson::SitAt(const FTransform& Ground, FName InKind)
{
	if (IsDead()) return; const ESunsetPose P = InKind == TEXT("beach_chair") ? ESunsetPose::Lounge : ESunsetPose::Sit; const FVector Hip = HipOffset(P); Yaw = Ground.Rotator().Yaw; Kind = InKind;
	Feet = Ground.GetLocation() - Ground.GetRotation().RotateVector(FVector(Hip.X + (P == ESunsetPose::Lounge ? 20 : -2), InKind == TEXT("bench") ? (Rng.FRand() < 0.5f ? 42 : -42) : 0, 0)); Feet.Z = Ground.GetLocation().Z; Home = Ground; Place(true); SetState(ESunsetPersonState::Sit); SetPose(P); TalkIn = Rng.FRand() * 6;
}

void ASunsetPerson::EnterVehicle(ASunsetVehicle* V, int32 InSeat, bool bInstant)
{
	if (!V || IsDead()) return; Vehicle = V; Seat = InSeat; StopAnim(); Friend = nullptr; if (bInstant) { AttachToSeat(); return; }
	FTransform Door; if (!V->GetDoorStand(Seat, Door)) { AttachToSeat(); return; } Way = { Door.GetLocation() };
	if (Seat == 0 && Crowd.IsValid() && Crowd->FindAnim(TEXT("Car_Enter_L"))) Way[0] = V->GetSeatTransform(0).TransformPositionNoScale(FVector(-50, -118, 0)); Way[0].Z = Door.GetLocation().Z; SetState(ESunsetPersonState::ToCar); bWayRun = FVector::DistSquared2D(Feet, Door.GetLocation()) > 600 * 600; Then = nullptr;
}

void ASunsetPerson::AttachToSeat()
{
	ASunsetVehicle* V = Vehicle.Get(); if (!V) return; SetState(ESunsetPersonState::InCar); LastTier = -1; Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); Speed = 0; Velocity = FVector::ZeroVector; Edge = INDEX_NONE;
	const ESunsetPose P = Seat == 0 ? ESunsetPose::Drive : ESunsetPose::Sit; if (USunsetPersonAnim* A = Anim()) A->Want.Speed = 0; SetPose(P);
	const FTransform S = V->GetSeatTransform(Seat); const FName Class = V->GetSpec().Class; const bool bLow = Class == TEXT("sport"), bSedan = Class == TEXT("sedan") || Class == TEXT("taxi") || Class == TEXT("police") || Class == TEXT("hatch");
	const FVector Fit(Seat > 1 ? 9 : 0, 0, bLow ? -11 : Seat > 1 && bSedan ? -14 : -2);		// a little deeper in the cushion where the roof is low, so that no head comes through it
	SetActorTransform(FTransform(S.GetRotation(), S.TransformPositionNoScale(-HipOffset(P) + Fit + FVector(0, 0, Feel::HalfHeight))), false, nullptr, ETeleportType::TeleportPhysics);
	if (V->GetRootComponent()) AttachToComponent(V->GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform); if (Seat == 0 && !V->GetDriver()) V->SetDriver(this); FreezeIn = 1.2f;
}

void ASunsetPerson::LeaveVehicle(bool bSmooth, TFunction<void()> Done)
{
	ASunsetVehicle* V = Vehicle.Get(); if (State != ESunsetPersonState::InCar) return; DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); FTransform Door; Mesh->SetComponentTickEnabled(true); FreezeIn = -1; bool bFree = true;
	if (V && !V->GetDoorStand(Seat, Door)) { bFree = false; V->GetDoorStand(Seat ^ 1, Door); } if (V && V->GetDriver() == this) V->SetDriver(nullptr);
	if (bRider && Crowd.IsValid()) { bRider = false; Crowd->Riders.Remove(this); Crowd->People.AddUnique(this); } LastTier = -1;
	if (bSmooth && bFree && V && Seat == 0 && Crowd.IsValid() && Crowd->FindAnim(TEXT("Car_Exit_L")) && FMath::Abs(V->GetSpeedKmh()) < 4) { SetState(ESunsetPersonState::CarClip); bClipIn = false; ClipTime = 0; Then = MoveTemp(Done); PlayAnim(TEXT("Car_Exit_L"), false, 0.15f); return; }
	if (V) { Feet = Door.GetLocation(); Yaw = Door.Rotator().Yaw + 180; } else Feet = GetActorLocation();
	Vehicle = nullptr; Home = FTransform(FRotator(0, Yaw, 0), Feet); SetPose(ESunsetPose::None); SetState(ESunsetPersonState::Stand); Place(true); if (Done) Done();
}

/** Getting in or out: the clip carries its own path around the seat and the angle of the door. */
void ASunsetPerson::ThinkCar(float Dt)
{
	ASunsetVehicle* V = Vehicle.Get(); UAnimSequence* S = Crowd->FindAnim(bClipIn ? TEXT("Car_Enter_L") : TEXT("Car_Exit_L")); if (!V || !S) { SetPose(ESunsetPose::None); SetState(ESunsetPersonState::Stand); return; }
	ClipTime += Dt; const float Len = S->GetPlayLength(), T = FMath::Min(ClipTime, Len); const FTransform M = S->ExtractRootTrackTransform(FAnimExtractContext(double(T), false), nullptr), M0 = S->ExtractRootTrackTransform(FAnimExtractContext(0.0, false), nullptr);
	const FVector D = M.GetLocation() - M0.GetLocation(); const float Turn = float(M.Rotator().Yaw - M0.Rotator().Yaw); const FTransform Seat0 = V->GetSeatTransform(0), Base = bClipIn ? FTransform(FRotator(0, 90, 0), FVector(-50, -118, -45)) * Seat0 : FTransform(FVector(0, 0, -45)) * Seat0;
	Feet = Base.TransformPositionNoScale(FVector(D.Y, -D.X, 0)); Yaw = Base.Rotator().Yaw + Turn; const float Low = bClipIn ? 1 - FMath::SmoothStep(1.1f, 1.8f, T) : FMath::SmoothStep(0.55f, 1.15f, T);		// from the car floor to the street
	FHitResult H; static const FCollisionQueryParams Q(TEXT("SunsetCarStep"), false); if (Low > 0 && GetWorld()->LineTraceSingleByObjectType(H, Feet + FVector(0, 0, 60), Feet - FVector(0, 0, 140), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) Feet.Z = FMath::Lerp(Feet.Z, H.ImpactPoint.Z, double(Low));
	V->SetDoor(0, FMath::Clamp(S->EvaluateCurveData(TEXT("DoorAngle"), FAnimExtractContext(double(T), false)) / 60.f, 0.f, 1.f)); Speed = 0; Velocity = FVector::ZeroVector; GroundZ = Feet.Z;
	if (ClipTime < Len - (bClipIn ? 0.f : 0.15f)) return; V->SetDoor(0, 0); if (bClipIn) { AttachToSeat(); return; }
	Vehicle = nullptr; Home = FTransform(FRotator(0, Yaw, 0), Feet); StopAnim(0.2f); SetState(ESunsetPersonState::Stand); TFunction<void()> Do = MoveTemp(Then); Then = nullptr; if (Do) Do();
}

/** The player's code detached him from the seat and put him on the street. */
void ASunsetPerson::PulledOut()
{
	Vehicle = nullptr; Feet = GetActorLocation() - FVector(0, 0, Feel::HalfHeight); Yaw = GetActorRotation().Yaw; Home = FTransform(FRotator(0, Yaw, 0), Feet); SetPose(ESunsetPose::None); SetState(ESunsetPersonState::Stumble, 0.6f); LastTier = -1; Place(true); Velocity = GetActorForwardVector() * 190;
	if (bRider) bLeft = true;
}

// ------------------------------------------------------------------ hurt
void ASunsetPerson::Bump(const FVector& Push, bool bHard)
{
	if (State == ESunsetPersonState::Ragdoll || State == ESunsetPersonState::InCar || IsDead()) return; if (bHard) { Knock(Push, false); return; }
	SetState(ESunsetPersonState::Stumble, 0.75f); Velocity = Push; if (USunsetPersonAnim* A = Anim()) { A->Want.Hit = Crowd->FindAnim(TEXT("MM_HitReact_Front_Med_01")); ++A->Want.HitId; }
}

void ASunsetPerson::Knock(const FVector& Push, bool bKill)
{
	if (State == ESunsetPersonState::Dead || State == ESunsetPersonState::InCar) return; if (bKill) Health = 0;
	if (State != ESunsetPersonState::Ragdoll)
	{
		SetState(ESunsetPersonState::Ragdoll); ++Crowd->Dolls; Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->SetComponentTickEnabled(true); Mesh->SetComponentTickInterval(0); LastTier = -1;
		Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; Mesh->SetCollisionProfileName(TEXT("Ragdoll")); Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Mesh->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);	// else moving the capsule after the body would push the body on and on
		Mesh->bComponentUseFixedSkelBounds = false; Mesh->SetSimulatePhysics(true); if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("body_fall"), Feet, 0.7f, this);
	}
	Mesh->SetAllPhysicsLinearVelocity(Push); Mesh->AddAngularImpulseInDegrees(FVector::CrossProduct(FVector::UpVector, Push).GetSafeNormal() * FMath::Min(420.0, Push.Size() * 0.45), TEXT("pelvis"), true); StateLeft = Health <= 25 && !bKill ? Feel::KnockOut : Rng.FRandRange(Feel::LieMin, Feel::LieMax);
}

void ASunsetPerson::ThinkBody(float Dt)
{
	const bool bBody = Mesh->IsSimulatingPhysics(); const FVector Hip = bBody ? Mesh->GetSocketLocation(TEXT("pelvis")) : Feet + FVector(0, 0, 20); const FVector V = bBody ? Mesh->GetPhysicsLinearVelocity(TEXT("pelvis")) : FVector::ZeroVector;
	Feet = FVector(Hip.X, Hip.Y, Feet.Z); Velocity = V; Speed = 0; Capsule->SetWorldLocation(Hip + FVector(0, 0, 30), false, nullptr, ETeleportType::TeleportPhysics); if (V.SizeSquared() < 45 * 45) StateLeft -= Dt;
	if (Health <= 0) { if (StateLeft <= 0 || StateAge > 12) { State = ESunsetPersonState::Dead; StateAge = 0; Velocity = FVector::ZeroVector; --Crowd->Dolls; Mesh->PutAllRigidBodiesToSleep(); Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered; } return; }
	if (StateLeft > 0 && StateAge < 20) return;
	FHitResult H; if (GetWorld()->LineTraceSingleByObjectType(H, Hip + FVector(0, 0, 60), Hip - FVector(0, 0, 250), FCollisionObjectQueryParams(ECC_WorldStatic))) Feet.Z = H.ImpactPoint.Z;
	const FTransform HipW = Mesh->GetSocketTransform(TEXT("pelvis")); USunsetPersonAnim* A = Anim(); const FVector Up = Mesh->GetSocketLocation(TEXT("head")) - Hip, Across = Mesh->GetSocketLocation(TEXT("upperarm_r")) - Mesh->GetSocketLocation(TEXT("upperarm_l")); const bool bOnBack = FVector::CrossProduct(Across, Up).Z > 0; Yaw = YawOf(FVector2D(bOnBack ? -Up : Up)); if (A) Mesh->SnapshotPose(A->Snap);
	Mesh->SetSimulatePhysics(false); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->AttachToComponent(Capsule, FAttachmentTransformRules::KeepWorldTransform); Mesh->SetRelativeLocationAndRotation(FVector(0, 0, -Feel::HalfHeight), FRotator(0, -90, 0)); Mesh->SetRelativeScale3D(FVector(Scale));
	--Crowd->Dolls; Mesh->bComponentUseFixedSkelBounds = true; SetState(ESunsetPersonState::GetUp); Place(true); Home = FTransform(FRotator(0, Yaw, 0), Feet); Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered; Edge = INDEX_NONE;
	if (A && A->Snap.LocalTransforms.Num()) { const int32 P = A->Snap.BoneNames.Find(TEXT("pelvis")); A->Snap.LocalTransforms[0] = FTransform::Identity; if (P > 0) A->Snap.LocalTransforms[P] = HipW.GetRelativeTransform(Mesh->GetComponentTransform()); ++A->SnapId; A->Want.Speed = 0; const FName Clip = bOnBack ? TEXT("GetUp_Back") : TEXT("GetUp_Front"); if (Crowd->FindAnim(Clip)) PlayAnim(Clip, false, 0.05f); else A->Want.Pose = ESunsetPose::Kneel; }
}

float ASunsetPerson::TakeSunsetDamage(const FSunsetDamageEvent& E)
{
	if (IsDead() || State == ESunsetPersonState::InCar) return 0; APawn* By = E.Responsible.Get(); const float Took = FMath::Min(Health, E.Amount);
	if (By) Threat = By; else if (E.Causer.IsValid()) Threat = E.Causer; ThreatAt = Threat.IsValid() ? Threat->GetActorLocation() : E.Location; ++HitsTaken; const bool bFirst = HurtLeft <= 0; HurtLeft = 0.45f;
	if (E.Type == ESunsetDamage::Melee)
	{
		Health -= Took; const bool bDown = Health <= 0; if (bDown) Health = 25;		// whoever strikes reports it
		if (bDown) { Crowd->Shout(this, ESunsetBark::Hurt); Knock(E.Impulse * 0.9f + FVector(0, 0, 120), false); return Took; }
		if (State == ESunsetPersonState::Ragdoll) return Took; if (USunsetPersonAnim* A = Anim()) { const bool bBack = (E.Impulse | GetActorForwardVector()) > 0; A->Want.Hit = Crowd->FindAnim(bBack ? TEXT("MM_HitReact_Back_Med_01") : TEXT("MM_HitReact_Front_Med_01")); ++A->Want.HitId; }
		if (bPolice && bScripted) return Took; if (State != ESunsetPersonState::Fight) { if (E.Impulse.Z > 150 && Rng.FRand() < 0.55f) { Knock(E.Impulse * 0.75f, false); return Took; } SetState(ESunsetPersonState::Stumble, 0.4f); Velocity = E.Impulse.GetClampedToMaxSize2D(260); Velocity.Z = 0; if (bFirst && !bScripted) Crowd->React(this, Threat.Get(), ESunsetReaction::Punched); }
		else if (Health < 38) Crowd->React(this, Threat.Get(), ESunsetReaction::Scared);
		return Took;
	}
	const bool bKill = E.Type != ESunsetDamage::Taser && (Took >= Health || E.Type == ESunsetDamage::Explosion); if (E.Type != ESunsetDamage::Taser) Health -= Took;
	if (!bKill) Crowd->Shout(this, ESunsetBark::Hurt); Knock(E.Impulse, bKill); return Took;
}
