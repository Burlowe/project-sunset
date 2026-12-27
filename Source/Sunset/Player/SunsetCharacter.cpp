#include "Player/SunsetCharacter.h"
#include "Sunset.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCamera.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetMovement.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetPlayer"

ASunsetCharacter::ASunsetCharacter(const FObjectInitializer& Init) : Super(Init.SetDefaultSubobjectClass<USunsetMovement>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(Feel::CapsuleRadius, Feel::CapsuleHalf); GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	bUseControllerRotationYaw = false; JumpMaxHoldTime = 0.f;
	USkeletalMeshComponent* M = GetMesh(); M->SetRelativeLocationAndRotation(FVector(0, 0, -Feel::CapsuleHalf - 2.f), FRotator(0, -90, 0)); M->SetCollisionProfileName(TEXT("NoCollision")); M->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; M->bCastDynamicShadow = true;
	Boom = CreateDefaultSubobject<USunsetCameraBoom>(TEXT("Boom")); Boom->SetupAttachment(RootComponent); Boom->TargetArmLength = Feel::ArmIdle; Boom->bUsePawnControlRotation = true;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera")); Camera->SetupAttachment(Boom, USpringArmComponent::SocketName); Camera->bUsePawnControlRotation = false; Camera->FieldOfView = 85.f;
}

ASunsetCharacter* ASunsetCharacter::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr; const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? Cast<ASunsetCharacter>(PC->GetPawn()) : nullptr;
}

USunsetAnimInstance* ASunsetCharacter::GetAnim() const { return Cast<USunsetAnimInstance>(GetMesh()->GetAnimInstance()); }
USunsetCameraBoom* ASunsetCharacter::GetCameraBoom() const { return Cast<USunsetCameraBoom>(Boom); }
USunsetMovement* ASunsetCharacter::GetMove() const { return Cast<USunsetMovement>(GetCharacterMovement()); }
FVector ASunsetCharacter::GetFeet() const { return GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()); }
FVector ASunsetCharacter::GetViewCenter() const
{
	if (Body == ESunsetBody::Tumble || bDead) return RagdollAt + FVector(0, 0, 20);
	return GetFeet() + FVector(0, 0, Feel::CapsuleHalf);
}

void ASunsetCharacter::BeginPlay()
{
	Super::BeginPlay(); LoadLook(NAME_None); RagdollAt = SafeGround = GetActorLocation();
	if (USunsetAnimInstance* A = GetAnim()) { A->bGroundFeet = true; A->OnFootstep.AddUObject(this, &ASunsetCharacter::OnFoot); }
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnVehicleCrash.AddUObject(this, &ASunsetCharacter::OnCrash);
	if (GetCameraBoom()) GetCameraBoom()->Snap();
}

// ------------------------------------------------------------------ look
/** The mesh named by an outfit, else the "player" entry of people.json, else Epic's mannequin. */
void ASunsetCharacter::LoadLook(FName Id)
{
	USkeletalMesh* Skin = nullptr; FString Text; TSharedPtr<FJsonObject> Root; float Scale = 1.f;
	const auto Load = [](const FString& Name) { return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/Sunset/Characters/%s/SKM_%s.SKM_%s"), *Name, *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	// what the clothes shop sells -> the meshes the art team made
	static const TMap<FName, const TCHAR*> Wardrobe = { { "teo_yolcu", TEXT("Teo_Street") }, { "teo_palmiye", TEXT("Teo_Beach") }, { "teo_deri", TEXT("Teo_Racer") }, { "teo_gece", TEXT("Teo_Suit") }, { "teo_keten", TEXT("Teo_Suit") }, { "teo_tulum", TEXT("Teo_Street") } };
	if (!Id.IsNone()) { Skin = Load(Id.ToString()); if (!Skin) if (const TCHAR* const* W = Wardrobe.Find(Id)) Skin = Load(*W); if (!Skin && GetMesh()->GetSkeletalMeshAsset()) return; }
	if (!Skin && FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/people.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root)
		for (const auto& P : Root->Values)
		{
			const TSharedPtr<FJsonObject>* O; TArray<FString> Marks; if (!P.Value->TryGetObject(O) || !(*O)->TryGetStringArrayField(TEXT("tags"), Marks) || !Marks.Contains(TEXT("player")) || Marks.Contains(TEXT("outfit"))) continue;
			FString Path; if ((*O)->TryGetStringField(TEXT("mesh"), Path)) Skin = LoadObject<USkeletalMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet); if (!Skin) Skin = Load(FString(P.Key)); (*O)->TryGetNumberField(TEXT("scale"), Scale); if (Skin) break;
		}
	if (!Skin) { Skin = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"), nullptr, LOAD_NoWarn | LOAD_Quiet); Scale = 1.f; }
	if (!Skin) { UE_LOG(LogSunset, Warning, TEXT("No mesh for the player")); return; }
	GetMesh()->SetSkeletalMeshAsset(Skin); GetMesh()->SetRelativeScale3D(FVector(Scale));
	if (!Cast<USunsetAnimInstance>(GetMesh()->GetAnimInstance())) GetMesh()->SetAnimInstanceClass(USunsetAnimInstance::StaticClass());
}

void ASunsetCharacter::SetOutfit(FName Outfit)
{
	if (Outfit.ToString().StartsWith(TEXT("acc_"))) return;	// glasses, hats: no meshes for them yet
	CurrentOutfit = Outfit; if (IsTumbling()) return; LoadLook(Outfit);
	if (USunsetAnimInstance* A = GetAnim()) { A->bGroundFeet = true; if (!A->OnFootstep.IsBoundToObject(this)) A->OnFootstep.AddUObject(this, &ASunsetCharacter::OnFoot); }
}

void ASunsetCharacter::SetTooClose(bool bClose) { if (GetMesh()->bOwnerNoSee != bClose) GetMesh()->SetOwnerNoSee(bClose); }

// ------------------------------------------------------------------ input
void ASunsetCharacter::InputLook(const FVector2D& Degrees) { if (USunsetCameraBoom* B = GetCameraBoom()) B->AddLook(Degrees); }
void ASunsetCharacter::ClearInput()
{
	Stick = FVector2D::ZeroVector; bSprintKey = bBlockKey = bHandbrake = false; JumpBuffer = 0.f; if (USunsetCameraBoom* B = GetCameraBoom()) B->SetLookBack(false);
	if (ASunsetVehicle* V = Vehicle.Get()) { V->SetHorn(false); V->SetDriveInput(0.f, 0.f, false); }
}

void ASunsetCharacter::InputAction(FName A, bool bDown)
{
	ASunsetVehicle* V = Vehicle.Get();
	if (A == "sprint") bSprintKey = bDown;
	else if (A == "block") bBlockKey = bDown;
	else if (A == "handbrake") bHandbrake = bDown;
	else if (A == "horn") { if (V) V->SetHorn(bDown); }
	else if (A == "look_back") { if (USunsetCameraBoom* B = GetCameraBoom()) B->SetLookBack(bDown && V); }
	else if (!bDown) return;
	else if (A == "camera") { if (V && GetCameraBoom()) GetCameraBoom()->ToggleCarView(); }
	else if (A == "lights") { if (V) { V->SetHeadlights(!V->AreHeadlightsOn()); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("switch", V->GetActorLocation(), 0.5f, V); } }
	else if (bDead || bArrested) return;
	else if (A == "enter")
	{
		if (Body == ESunsetBody::Drive) ExitVehicle();
		else if (Body == ESunsetBody::ToCar) CancelRide();
		else if (Body == ESunsetBody::Foot) if (ASunsetVehicle* C = FindCar()) EnterVehicle(C);
	}
	else if (Body == ESunsetBody::ToCar && (A == "jump" || A == "attack")) CancelRide();
	else if (Body != ESunsetBody::Foot) return;
	else if (A == "walk") bWalk = !bWalk;
	else if (A == "crouch") { bCrouchKey = !bCrouchKey; }
	else if (A == "jump") JumpBuffer = 0.16f;
	else if (A == "attack") StartAttack(bBlockKey);
	else if (A == "heavy") StartAttack(true);
	else if (A == "interact") { TickFocus(); if (AActor* F = Focus.Get()) if (ISunsetInteractable* I = Cast<ISunsetInteractable>(F)) if (I->CanInteract(this)) I->Interact(this); }
}

FVector ASunsetCharacter::WishDirection() const
{
	const FRotator Yaw(0., Controller ? Controller->GetControlRotation().Yaw : GetActorRotation().Yaw, 0.);
	return (Yaw.RotateVector(FVector(Stick.Y, Stick.X, 0.))).GetClampedToMaxSize(1.);
}

void ASunsetCharacter::ApplyInput(float Dt)
{
	USunsetMovement* M = GetMove(); if (!M) return;
	if (Body == ESunsetBody::Drive) { if (ASunsetVehicle* V = Vehicle.Get()) { V->SetDriveInput(bDead || bArrested ? 0.f : float(Stick.Y), bDead || bArrested ? 0.f : float(Stick.X), bHandbrake); V->KeepAlive(this, Dt); } return; }
	if (Body == ESunsetBody::ToCar) { if (Stick.Size() < 0.3) Ride.bLetGo = true; else if (Ride.bLetGo && Stick.Size() > 0.5 && BodyTime > 0.35f) CancelRide(); }	// who still holds W from the way here wants to get in; only a new push changes his mind
	if (Body != ESunsetBody::Foot || bDead || bArrested) return;

	if (bSwimming) { SwimInput(Dt); return; }
	const FVector Wish = StaggerTime > 0.f ? FVector::ZeroVector : WishDirection(); const bool bMoving = Wish.SizeSquared() > 0.05; const float Speed = float(M->Velocity.Size2D());
	bBlocking = bBlockKey && !IsAttacking() && M->IsMovingOnGround(); if (bBlocking) { FightTime = 1.2f; bCrouchKey = false; }
	bSprinting = bSprintKey && bMoving && !bTired && !bBlocking && !IsAttacking() && !bWade(); if (bSprinting && bIsCrouched) bCrouchKey = false;
	if (bCrouchKey && !bIsCrouched && M->IsMovingOnGround() && !IsAttacking()) Crouch(); else if (!bCrouchKey && bIsCrouched) UnCrouch();

	const bool bRun = bSprinting || Speed > Feel::JogSpeed + 60.f;
	M->MaxWalkSpeed = bWade() ? Feel::WadeSpeed : bBlocking ? Feel::StrafeSpeed * 0.75f : bWalk && !bSprinting ? Feel::WalkSpeed : bSprinting ? Feel::SprintSpeed : Feel::JogSpeed;
	M->MaxAcceleration = bRun ? Feel::SprintAccel : Feel::Accel; M->GroundFriction = bRun ? Feel::SprintFriction : Feel::Friction; M->BrakingDecelerationWalking = bRun ? Feel::SprintBrake : FMath::GetMappedRangeValueClamped(FVector2f(Feel::WalkSpeed, Feel::JogSpeed), FVector2f(Feel::WalkBrake, Feel::Brake), Speed); M->BrakingFriction = 0.6f;
	M->TurnTime = FMath::GetMappedRangeValueClamped(FVector2f(Feel::JogSpeed, Feel::SprintSpeed), FVector2f(Feel::TurnTime, Feel::SprintTurnTime), Speed); M->MaxTurnRate = FMath::GetMappedRangeValueClamped(FVector2f(Feel::JogSpeed, Feel::SprintSpeed), FVector2f(Feel::MaxTurnRate, Feel::SprintMaxTurnRate), Speed);
	if (bBlocking && Controller) M->FaceYaw = float(Controller->GetControlRotation().Yaw); else if (!IsAttacking() && StaggerTime <= 0.f) M->FaceYaw.Reset();

	if (IsAttacking())
	{
		// the clip's own step carries him, stretched so that the fist arrives at the target
		USunsetAnimInstance* A = GetAnim(); const FVector D = A ? A->TakeRootMotion() : FVector::ZeroVector; M->BrakingDecelerationWalking = 900.f;
		if (M->IsMovingOnGround())
		{
			// before the blow: just far enough. After it: the clip's own steps, but not into the one who was hit
			const AActor* T = Attack.Target.Get(); const double Gap = T ? FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) : 1e4, After = FMath::Clamp((Gap - Attack.Gap) / 40., 0., 1.); const bool bBefore = Attack.Time < Attack.Strike;
			const double Go = StopTime > 0.f || Dt < 1e-4f ? 0. : bBefore ? FMath::Min(D.X * Attack.Scale + (Gap > Attack.Gap ? Attack.Glide : 0.f), 620.) : FMath::Min(D.X * After, 420.); const FVector V = GetActorForwardVector() * Go; M->Velocity.X = V.X; M->Velocity.Y = V.Y;
		}
		if (Attack.bLanded && Attack.Time > Attack.Strike + 0.28f && bMoving && !Attack.bQueued) EndAttack();	// may walk out of the recovery
		return;
	}
	if (StaggerTime > 0.f && GetAnim()) { const FVector D = GetAnim()->TakeRootMotion(); if (!D.IsNearlyZero(1.)) { const FVector V = GetActorRotation().RotateVector(D); M->Velocity.X = V.X; M->Velocity.Y = V.Y; } }
	if (JumpBuffer > 0.f)
	{
		JumpBuffer -= Dt; FSunsetObstacle O;
		if (M->IsMovingOnGround() && !bIsCrouched && FindObstacle(O, 62.f + Speed * 0.16f)) { JumpBuffer = 0.f; StartClimb(O); return; }
		if (M->IsFalling() && M->Velocity.Z > -500. && FindObstacle(O, 48.f) && O.Height > 30.f) { JumpBuffer = 0.f; StartClimb(O); return; }
		if (bIsCrouched) { bCrouchKey = false; JumpBuffer = 0.f; }
		else if (M->IsMovingOnGround() && StaggerTime <= 0.f) { JumpBuffer = 0.f; Stamina = FMath::Max(0.f, Stamina - Feel::JumpStamina); if (bMoving && Speed > 100.f) M->Velocity += Wish * 40.f; Jump(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("jump", GetFeet(), 0.4f, this); }
	}
	else StopJumping();
	if (bSprinting && M->IsMovingOnGround() && Speed > 300.f) { FSunsetObstacle O; if (FindObstacle(O, 34.f + Speed * 0.13f) && (Wish.GetSafeNormal() | -O.Normal) > 0.7) { StartClimb(O); return; } }
	if (bMoving) AddMovementInput(Wish, 1.f);
}

// ------------------------------------------------------------------ every frame
void ASunsetCharacter::Tick(float Dt)
{
	SUNSET_MEMORY("Player");
	Super::Tick(Dt); BodyTime += Dt; HurtAgo += Dt; HitByCarAgo += Dt; StepAgo += Dt; FightTime = FMath::Max(0.f, FightTime - Dt); StaggerTime = FMath::Max(0.f, StaggerTime - Dt);
	if (StopTime > 0.f && (StopTime -= Dt) <= 0.f && Stopped.IsValid()) Stopped->CustomTimeDilation = 1.f;
	switch (Body)
	{
	case ESunsetBody::Climb: TickClimb(Dt); break;
	case ESunsetBody::ToCar: TickToCar(Dt); break;
	case ESunsetBody::GetIn: TickGetIn(Dt); break;
	case ESunsetBody::Drive: TickDrive(Dt); break;
	case ESunsetBody::GetOut: TickGetOut(Dt); break;
	case ESunsetBody::Tumble: TickTumble(Dt); break;
	case ESunsetBody::GetUp: if (!GetAnim() || !GetAnim()->IsPlaying(GetUpAnim) || BodyTime > 2.2f) { SetBody(ESunsetBody::Foot); GetCharacterMovement()->SetMovementMode(MOVE_Walking); } break;
	default: if (IsAttacking()) TickAttack(Dt); break;
	}
	TickHealth(Dt); TickCarsAround(); TickWater(Dt); TickWedged(Dt); TickDoorBehind(Dt);
	if ((FocusTimer -= Dt) <= 0.f) { FocusTimer = 0.1f; TickFocus(); }

	UCharacterMovementComponent* M = GetCharacterMovement(); const float Moved = float(GetVelocity().Size()) * Dt;
	if (Body == ESunsetBody::Foot && M->IsFalling()) { AirTop = bWasFalling ? FMath::Max(AirTop, float(GetFeet().Z)) : float(GetFeet().Z); bWasFalling = true; } else bWasFalling = false;
	if (USunsetAnimInstance* A = GetAnim())
	{
		// looks around when nothing happens for a while
		IdleSeconds = Body == ESunsetBody::Foot && Stick.IsNearlyZero() && GetVelocity().Size2D() < 5. && !IsFighting() && !bArrested && !bIsCrouched && !bSwimming && M->IsMovingOnGround() ? IdleSeconds + Dt : 0.f;
		if (IdleSeconds > 11.f && !Fidget && USunsetAnimLibrary::Get(this)->HasOwn("Idle_Look")) { FSunsetPlay P; P.BlendIn = 0.7f; P.BlendOut = 0.7f; Fidget = A->Play("Idle_Look", P); }
		if (Fidget && (IdleSeconds == 0.f || !A->IsPlaying(Fidget))) { A->Stop(Fidget, 0.18f); Fidget = 0; IdleSeconds = 0.f; }
	}
	if (Body == ESunsetBody::Drive) DrivenCm += Moved; else if (Body == ESunsetBody::Foot) WalkedCm += Moved;
	if (WalkedCm + DrivenCm > 5000.f) if (USunsetProfile* P = USunsetProfile::Get(this)) { P->AddStat("distance_walked", WalkedCm / 100.f); P->AddStat("distance_driven", DrivenCm / 100.f); WalkedCm = DrivenCm = 0.f; }

	if (USunsetAnimInstance* A = GetAnim())
	{
		if (bBlocking && !IsAttacking())
		{
			// the fighting stance of the first punch, fists closed, pulled up in front of the chin
			if (!Guard) { FSunsetPlay P; P.bUpper = P.bHold = true; P.To = 0.03f; P.BlendIn = 0.12f; P.BlendOut = 0.18f; Guard = A->Play("Attack_1", P); }
			const FVector F = GetActorForwardVector(), R = GetActorRightVector(), H = GetFeet() + FVector(0, 0, 143); A->SetLimb(ESunsetLimb::HandL, H + F * 36. - R * 10., 0.9f, -R * 0.35 + F * 0.1 - FVector(0, 0, 1), 16.f); A->SetLimb(ESunsetLimb::HandR, H + F * 25. + R * 13. - FVector(0, 0, 3), 0.9f, R * 0.4 - FVector(0, 0, 1), 16.f);
		}
		else if (Body == ESunsetBody::Foot) A->ReleaseLimbs();
		if (Guard && (!bBlocking || IsAttacking())) { A->Stop(Guard, 0.15f); Guard = 0; }
		const bool bLook = Body == ESunsetBody::Foot && !Fidget && !bDead && !bArrested && !IsAttacking() && Controller; const AActor* T = IsFighting() ? FindTarget(GetActorForwardVector()) : nullptr;
		if (bLook) A->LookAt(T ? T->GetActorLocation() + FVector(0, 0, 60) : GetActorLocation() + FVector(0, 0, 65) + Controller->GetControlRotation().Vector() * 1000., bIsCrouched ? 0.7f : 0.85f); else if (Body != ESunsetBody::Drive) A->LookAt(FVector::ZeroVector, 0.f);
	}
}

void ASunsetCharacter::TickHealth(float Dt)
{
	if (bDead) return;
	if (HurtAgo > Feel::RegenDelay && Health < Feel::RegenUpTo) Health = FMath::Min(Feel::RegenUpTo, Health + Feel::RegenRate * Dt);
	const bool bBurn = bSprinting && GetVelocity().Size2D() > Feel::JogSpeed * 0.9f; if (!bSwimming) Stamina = FMath::Clamp(Stamina + (bBurn ? -Feel::SprintDrain : Feel::StaminaRest * (GetVelocity().Size2D() < 60. ? 1.35f : 0.8f)) * Dt, 0.f, 1.f);
	if (Stamina <= 0.f && !bTired) { bTired = true; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("breath", GetActorLocation(), 0.6f, this); } else if (Stamina > Feel::TiredUntil) bTired = false;
}

/** The best thing to use near the player: highest priority first, then the one closest to where he looks. */
void ASunsetCharacter::TickFocus()
{
	Focus = nullptr; bOpponent = false; if (Body != ESunsetBody::Foot || bDead || bArrested || !Controller) return;
	if (IsFighting()) if (const AActor* Foe = FindTarget(GetActorForwardVector())) bOpponent = FVector::DistSquared2D(Foe->GetActorLocation(), GetActorLocation()) < 420. * 420.;
	TArray<FOverlapResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetFocus), false, this); const FVector Me = GetActorLocation(); const FCollisionShape Ball = FCollisionShape::MakeSphere(450.f);
	GetWorld()->OverlapMultiByObjectType(Hits, Me, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), Ball, Q);
	TArray<FOverlapResult> More; GetWorld()->OverlapMultiByChannel(More, Me, FQuat::Identity, ECC_GameTraceChannel1, Ball, Q); Hits.Append(More);
	TArray<AActor*, TInlineAllocator<16>> Seen; float Best = -1e9f; const FVector Eye = Camera->GetComponentLocation(), Look = Controller->GetControlRotation().Vector();
	for (const FOverlapResult& O : Hits)
	{
		AActor* A = O.GetActor(); if (!A || Seen.Contains(A)) continue; Seen.Add(A);
		const ISunsetInteractable* I = Cast<ISunsetInteractable>(A); if (!I || !I->CanInteract(this)) continue;
		const FVector P = I->GetInteractionLocation(); const double Far = FVector::Dist2D(P, Me); if (Far > I->GetInteractionRadius() || FMath::Abs(P.Z - Me.Z) > 260.) continue;
		const FVector To = (P - Me).GetSafeNormal2D(); const double See = (P - Eye).GetSafeNormal() | Look, Face = To | GetActorForwardVector(); if (Far > 90. && See < 0.25 && Face < 0.1) continue;
		FHitResult Wall; FCollisionQueryParams W(SCENE_QUERY_STAT(SunsetFocusWall), false, this); W.AddIgnoredActor(A); if (GetWorld()->LineTraceSingleByChannel(Wall, Me + FVector(0, 0, 40), FVector(P.X, P.Y, FMath::Max(P.Z, Me.Z + 20.)), ECC_Visibility, W) && !(Wall.GetActor() && Wall.GetActor()->IsA<APawn>())) continue;
		const float Score = I->GetInteractionPriority() * 1000.f - float(Far) + float(See) * 120.f + float(Face) * 60.f; if (Score > Best) { Best = Score; Focus = A; }
	}
}

ASunsetVehicle* ASunsetCharacter::FindCar() const
{
	if (ASunsetVehicle* F = Cast<ASunsetVehicle>(Focus.Get())) return F;
	TArray<FOverlapResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetCar), false, this); GetWorld()->OverlapMultiByObjectType(Hits, GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(Feel::EnterRange), Q);
	ASunsetVehicle* Best = nullptr; double Score = 1e9;
	for (const FOverlapResult& O : Hits) if (ASunsetVehicle* V = Cast<ASunsetVehicle>(O.GetActor())) if (V != Best && V->CanInteract(this)) { const FVector D = V->GetActorLocation() - GetActorLocation(); const double S = D.Size2D() * (1.35 - 0.35 * (D.GetSafeNormal2D() | GetActorForwardVector())); if (S < Score) { Score = S; Best = V; } }
	if (!Best) for (ASunsetVehicle* V : ASunsetVehicle::GetAll(GetWorld())) if (V && V->CanInteract(this)) if (const double S = FVector::Dist2D(V->GetActorLocation(), GetActorLocation()); S < Score && S < Feel::EnterRange) { Score = S; Best = V; }	// cars without a body yet
	return Best;
}

// ------------------------------------------------------------------ steps, water
FName ASunsetCharacter::SurfaceAt(const FVector& Where) const
{
	static const TCHAR* Names[] = { TEXT("asphalt"), TEXT("concrete"), TEXT("grass"), TEXT("sand"), TEXT("wood"), TEXT("metal"), TEXT("water"), TEXT("tile"), TEXT("gravel") };
	if (bWade()) return "water";
	FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetStep), true, this); Q.bReturnPhysicalMaterial = true;
	if (!GetWorld()->LineTraceSingleByChannel(H, Where + FVector(0, 0, 40), Where - FVector(0, 0, 45), ECC_Visibility, Q)) return "concrete";
	// the world builder marks its parts with "Surface.<name>"
	if (const UPrimitiveComponent* C = H.GetComponent()) for (const FName& Tag : C->ComponentTags) { FString S = Tag.ToString(); S.RemoveFromStart(TEXT("Surface.")); for (const TCHAR* N : Names) if (S == N) return N; }
	if (const UPhysicalMaterial* P = H.PhysMaterial.Get()) { const FString S = P->GetName(); for (const TCHAR* N : Names) if (S.Contains(N)) return N; }
	return "concrete";
}

void ASunsetCharacter::OnFoot(int32, const FVector& Where, float Speed)
{
	if (Body != ESunsetBody::Foot || StepAgo < 0.12f) return; StepAgo = 0.f;
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(*(FString(TEXT("step_")) + SurfaceAt(Where).ToString()), Where, FMath::Clamp(Speed / Feel::SprintSpeed, 0.18f, 1.f) * (bIsCrouched ? 0.35f : 1.f), this);
}

namespace
{
	// the world team adds these two functions to the sky; until they are here there is no sea
	template<class T> float SeaDepth(const T* Sky, const FVector& P) { if constexpr (requires { Sky->GetWaterHeight(P); T::DistanceToShore(P); }) return Sky && T::DistanceToShore(P) > 0.f ? float(Sky->GetWaterHeight(P) - P.Z) : 0.f; else return 0.f; }
}
bool ASunsetCharacter::bWade() const { return WaterDepth > Feel::WadeDepth; }

void ASunsetCharacter::SetSwimming(bool bOn)
{
	if (bSwimming == bOn) return; bSwimming = bOn; UCharacterMovementComponent* M = GetCharacterMovement(); if (USunsetAnimInstance* A = GetAnim()) A->bSwimming = bOn;
	if (bOn) { EndAttack(); bBlocking = bSprinting = false; if (bIsCrouched) { bCrouchKey = false; UnCrouch(); } M->SetMovementMode(MOVE_Flying); M->Velocity.Z *= 0.3; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("splash", GetActorLocation(), FMath::Clamp(float(M->Velocity.Size()) / 700.f, 0.3f, 1.f), this); }
	else if (Body == ESunsetBody::Foot) M->SetMovementMode(MOVE_Falling);
}

/** Floats with the head over the water, slower with every metre away from the shore once he is tired. */
void ASunsetCharacter::SwimInput(float Dt)
{
	USunsetMovement* M = GetMove(); const FVector Wish = WishDirection(); const bool bFast = bSprintKey && !bTired && Wish.SizeSquared() > 0.05; bSprinting = false; JumpBuffer = 0.f;
	M->MaxFlySpeed = bFast ? Feel::SwimFast : Feel::SwimSpeed; M->MaxAcceleration = 420.f; M->BrakingDecelerationFlying = 220.f; M->TurnTime = 0.28f; M->MaxTurnRate = 220.f; M->FaceYaw.Reset();
	M->Velocity.Z = FMath::Clamp((WaterDepth - SwimKeep) * 3.2f, -260.f, 260.f); if (!Wish.IsNearlyZero()) AddMovementInput(Wish, 1.f);
	Stamina = FMath::Max(0.f, Stamina - Dt * (bFast ? 1.f / 16.f : GetVelocity().Size2D() > 40. ? 1.f / 55.f : 1.f / 90.f));
}

void ASunsetCharacter::TickWater(float Dt)
{
	if (Body == ESunsetBody::Drive || bDead) { WaterDepth = 0.f; SetSwimming(false); return; }
	const FVector Feet = IsTumbling() ? RagdollAt - FVector(0, 0, 60) : GetFeet(); const float Raw = TestSea.IsSet() ? FMath::Max(0.f, TestSea.GetValue() - float(Feet.Z)) : SeaDepth(USunsetSky::Get(this), Feet);
	// waves come and go; what he does follows the calm middle of the surface
	SeaTop = bSea ? FMath::FInterpTo(SeaTop, float(Feet.Z) + Raw, Dt, 2.5f) : float(Feet.Z) + Raw; bSea = Raw > 0.f; WaterDepth = bSea ? FMath::Max(0.f, SeaTop - float(Feet.Z)) : 0.f;
	UCharacterMovementComponent* M = GetCharacterMovement(); const bool bKnowsHow = GetAnim() && USunsetAnimLibrary::Get(this)->HasOwn("Swim_Idle"), bCanSwim = bKnowsHow && Body == ESunsetBody::Foot;
	if ((SafeTimer -= Dt) <= 0.f && Body == ESunsetBody::Foot && M->IsMovingOnGround() && WaterDepth < 25.f) { SafeTimer = 0.5f; SafeGround = GetFeet(); }
	if (bCanSwim && !bSwimming && WaterDepth > Feel::SwimFrom) SetSwimming(true);
	if (bSwimming)
	{
		// over shallow ground he floats higher, and stands up where the water reaches his chest
		FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetSeabed), false, this); const bool bBed = GetWorld()->LineTraceSingleByChannel(H, GetActorLocation(), GetActorLocation() - FVector(0, 0, 320), ECC_Pawn, Q); const float Deep = bBed ? SeaTop - float(H.ImpactPoint.Z) : 1000.f;
		SwimKeep = FMath::Min(Feel::SwimFloat, Deep - 6.f); if (!bCanSwim || !bSea || Deep < Feel::StandFrom) SetSwimming(false);
	}
	const bool bDrown = bSwimming ? Stamina <= 0.f : !bKnowsHow && WaterDepth > Feel::SwimFrom; if (!bDrown && GetActorLocation().Z > -1600.) return;
	// exhausted or carried off: the sea gives him back on the shore, a little hurt
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->Sound("splash", GetActorLocation(), 1.f, this); E->Notify(LOCTEXT("Sea", "Dalgalar seni kıyıya attı"), ESunsetNotify::Warning); }
	const FVector Back = SafeGround; FSunsetDamageEvent D; D.Amount = 18.f; D.Type = ESunsetDamage::Water; D.Location = GetActorLocation(); TakeSunsetDamage(D); if (bDead) return;
	SetSwimming(false); EndRagdoll(); SetBody(ESunsetBody::Foot); Stamina = 0.4f; PlaceAt(Back, float(GetActorRotation().Yaw)); if (APlayerController* PC = Cast<APlayerController>(Controller)) if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.9f, FLinearColor::Black);
}

bool ASunsetCharacter::IsClosedIn(double Reach) const
{
	constexpr double Cell = 50.; const FVector Feet = GetFeet(); TMap<FIntPoint, float> Known; TArray<FIntPoint> Open; Known.Add(FIntPoint(0, 0), float(Feet.Z)); Open.Add(FIntPoint(0, 0)); FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetClosed), false, this); const UWorld* W = GetWorld();
	while (Open.Num() && Known.Num() < 400)
	{
		const FIntPoint A = Open.Pop(EAllowShrinking::No); const float Z = Known[A]; for (const FIntPoint D : { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1), FIntPoint(2, 0), FIntPoint(-2, 0), FIntPoint(0, 2), FIntPoint(0, -2) })
		{
			const FIntPoint B = A + D; if (Known.Contains(B)) continue; const FVector P(Feet.X + B.X * Cell, Feet.Y + B.Y * Cell, 0.); const bool bFar = FMath::Abs(D.X) + FMath::Abs(D.Y) > 1; FHitResult H;
			if (bFar && W->SweepSingleByChannel(H, FVector(Feet.X + A.X * Cell, Feet.Y + A.Y * Cell, Z + 136.), FVector(P.X, P.Y, Z + 136.), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(22.f), Q)) continue;	// two cells at once: over something low
			for (const float Up : { 45.f, Feel::ClimbMax - 2.f }) if (W->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Z + Up), FVector(P.X, P.Y, Z - 900.), ECC_Pawn, Q) && !H.bStartPenetrating && H.ImpactNormal.Z > 0.7 && FitsAt(H.ImpactPoint + FVector(0, 0, 4))) { if (B.SizeSquared() * Cell * Cell > Reach * Reach) return false; Known.Add(B, float(H.ImpactPoint.Z)); Open.Add(B); break; }
		}
	}
	return Known.Num() < 400;
}

/** Nobody stays wedged between a bin, a wall and a parked car: who presses in three directions for a few seconds without moving is put back to where he last walked freely. */
void ASunsetCharacter::TickWedged(float Dt)
{
	UCharacterMovementComponent* M = GetCharacterMovement(); const FVector Feet = GetFeet(); if (Body != ESunsetBody::Foot || bDead || bArrested || IsAttacking() || StaggerTime > 0.f) { WedgedFor = HangFor = PocketFor = 0.f; WedgedWays = PocketWays = 0; WedgedAt = PocketAt = Feet; return; }
	const FVector Wish = WishDirection(); const double Speed = GetVelocity().Size2D(); const bool bTry = Wish.SizeSquared() > 0.25;
	if (FVector::DistSquared(Feet, WedgedAt) > FMath::Square(45.)) { WedgedAt = Feet; WedgedFor = HangFor = 0.f; WedgedWays = 0; }
	if (M->IsMovingOnGround() && Speed > 140. && (!Trail.Num() || FVector::DistSquared(Trail.Last(), Feet) > FMath::Square(150.))) { if (Trail.Num() > 9) Trail.RemoveAt(0, 1, EAllowShrinking::No); Trail.Add(Feet); }
	if (FVector::DistSquared(Feet, PocketAt) > FMath::Square(170.)) { PocketAt = Feet; PocketFor = 0.f; PocketWays = 0; } else if (bTry && !bSwimming) { PocketFor += Dt; PocketWays |= 1u << (FMath::FloorToInt32(FRotator::ClampAxis(Wish.Rotation().Yaw) / 60.) % 6); }
	if (bTry) { WedgedFor += Speed < 70. ? Dt : Dt * 0.35f;	/* thrown to and fro between two walls counts too */ WedgedWays |= 1u << (FMath::FloorToInt32(FRotator::ClampAxis(Wish.Rotation().Yaw) / 60.) % 6); }
	HangFor = M->IsFalling() && !bSwimming ? HangFor + Dt : 0.f;		// held in the air by two edges
	const bool bWedged = WedgedFor > Feel::WedgedSeconds && FMath::CountBits(uint64(WedgedWays)) >= 3, bHangs = HangFor > Feel::HangSeconds;
	bool bPocket = false; if (!bWedged && !bHangs && PocketFor > Feel::PocketSeconds && FMath::CountBits(uint64(PocketWays)) >= 3) { PocketFor = 0.f; bPocket = IsClosedIn(450.); } if (!bWedged && !bHangs && !bPocket) return;
	FVector Free = FVector::ZeroVector; bool bFound = false; for (int32 I = Trail.Num() - 1; I >= 0 && !bFound; --I) if (const double D = FVector::Dist(Trail[I], bPocket ? PocketAt : Feet); D > (bPocket ? 175. : 110.) && D < 2500. && FitsAt(Trail[I] + FVector(0, 0, 4))) { Free = Trail[I]; bFound = true; }
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetWedged), false, this); for (int32 Ring = bPocket ? 4 : 1; Ring < (bPocket ? 12 : 7) && !bFound; ++Ring) for (int32 I = 0; I < 12 && !bFound; ++I) { const FVector P = Feet + FRotator(0, I * 30., 0).Vector() * Ring * 70.; FHitResult H; if (GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 150), P - FVector(0, 0, 300), ECC_Pawn, Q) && !H.bStartPenetrating && H.ImpactNormal.Z > 0.7 && FitsAt(H.ImpactPoint + FVector(0, 0, 4))) { Free = H.ImpactPoint; bFound = true; } }
	FString Between; TArray<FOverlapResult> Near; GetWorld()->OverlapMultiByChannel(Near, GetActorLocation(), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Feel::CapsuleRadius + 25.f, Feel::CapsuleHalf), Q); for (const FOverlapResult& O : Near) { const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(O.GetComponent()); const FString N = C && C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : GetNameSafe(O.GetActor()); if (!Between.Contains(N)) Between += TEXT(" ") + N; }
	UE_LOG(LogSunset, Display, TEXT("[unstuck] %s at %.1f, %.1f, %.1f between%s, %s"), bHangs ? TEXT("hangs in the air") : bPocket ? TEXT("closed in") : TEXT("wedged"), Feet.X / 100., Feet.Y / 100., Feet.Z / 100., *Between.Left(200), bFound ? *FString::Printf(TEXT("put %.1f m away"), FVector::Dist(Free, Feet) / 100.) : TEXT("no free place"));
	WedgedFor = HangFor = 0.f; WedgedWays = 0; if (!bFound) return; ++TimesFreed; Trail.Reset(); const bool bFar = FVector::Dist(Free, Feet) > 350.;
	SetActorLocation(Free + FVector(0, 0, Feel::CapsuleHalf + 4.f), false, nullptr, ETeleportType::TeleportPhysics); M->StopMovementImmediately(); M->SetMovementMode(MOVE_Falling); bWasFalling = false; AirTop = float(Free.Z); WedgedAt = Free; if (USunsetAnimInstance* A = GetAnim()) A->ResetFeet();
	if (bFar) { if (USunsetCameraBoom* B = GetCameraBoom()) B->Snap(); if (APlayerController* PC = Cast<APlayerController>(Controller); PC && PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.5f, FLinearColor::Black); }
}

// ------------------------------------------------------------------ places and states
void ASunsetCharacter::PlaceAt(const FVector& Ground, float Yaw)
{
	if (Vehicle.IsValid() || Ride.Car.IsValid()) ExitVehicle(true);
	EndRagdoll(); EndAttack(); SetSwimming(false); if (Body != ESunsetBody::Foot) SetBody(ESunsetBody::Foot);
	if (bIsCrouched) { bCrouchKey = false; UnCrouch(); }
	FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetPlace), false, this); FVector At = Ground + FVector(0, 0, Feel::CapsuleHalf + 3.f);
	if (GetWorld()->SweepSingleByChannel(H, Ground + FVector(0, 0, 220), Ground - FVector(0, 0, 600), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(28.f), Q) && !H.bStartPenetrating) At.Z = H.ImpactPoint.Z + Feel::CapsuleHalf + 3.f;
	else if (GetWorld()->LineTraceSingleByChannel(H, Ground + FVector(0, 0, 120), Ground - FVector(0, 0, 900), ECC_Pawn, Q)) At.Z = H.ImpactPoint.Z + Feel::CapsuleHalf + 3.f;
	SetActorLocationAndRotation(At, FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics); SetSolid(true); if (Controller) Controller->SetControlRotation(FRotator(-6, Yaw, 0));
	UCharacterMovementComponent* M = GetCharacterMovement(); M->StopMovementImmediately(); M->SetMovementMode(MOVE_Falling); bWasFalling = false; AirTop = float(At.Z); RagdollAt = At; SafeGround = At - FVector(0, 0, Feel::CapsuleHalf); if (GetMove()) GetMove()->StopTurning();
	if (USunsetAnimInstance* A = GetAnim()) { A->ResetFeet(); A->ReleaseLimbs(); if (!bArrested) A->StopAll(0.05f); } if (USunsetCameraBoom* B = GetCameraBoom()) B->Snap();
}

void ASunsetCharacter::SetArrested(bool bOn)
{
	if (bArrested == bOn) return; bArrested = bOn; USunsetAnimInstance* A = GetAnim();
	if (!bOn) { if (A) A->StopAll(0.3f); return; }
	if (Body == ESunsetBody::Drive || Body == ESunsetBody::ToCar || Body == ESunsetBody::GetIn || Body == ESunsetBody::GetOut) ExitVehicle(true);
	EndAttack(); ClearInput(); bBlocking = bSprinting = false; if (GetMove()) GetMove()->FaceYaw.Reset(); FSunsetPlay P; P.bLoop = true; P.BlendIn = 0.35f; if (A) A->Play("HandsUp", P);
}

void ASunsetCharacter::Heal(float Amount) { if (!bDead) Health = FMath::Clamp(Health + Amount, 0.f, 100.f); }

/** Collision and movement of the capsule on or off together. */
void ASunsetCharacter::SetSolid(bool bSolid)
{
	GetCapsuleComponent()->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (!bSolid) { GetCharacterMovement()->StopMovementImmediately(); GetCharacterMovement()->DisableMovement(); }
}

void ASunsetCharacter::OnStartCrouch(float H, float S) { Super::OnStartCrouch(H, S); }
void ASunsetCharacter::OnEndCrouch(float H, float S) { Super::OnEndCrouch(H, S); }

#undef LOCTEXT_NAMESPACE
