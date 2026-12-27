#include "Missions/SunsetMissionActors.h"
#include "Sunset.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "Player/SunsetCharacter.h"
#include "UObject/ConstructorHelpers.h"
#include "Vehicles/SunsetVehicle.h"

/** How the fist fights feel. */
namespace SunsetBrawl
{
	constexpr float RunSpeed = 380.f, CircleSpeed = 130.f;	// cm/s
	constexpr float Reach = 175.f;							// a punch lands inside this distance
	constexpr float StandOff = 330.f;						// where the others wait for their turn
	constexpr float Windup = 0.34f;							// seconds between the swing and the hit: time to step back
	constexpr float PauseMin = 1.1f, PauseMax = 2.3f;		// seconds between two punches of one person
	constexpr float StaggerTime = 0.55f;
	constexpr int32 AtOnce = 2;								// so many attack at the same time
}

template <class T> static T* LoadQuiet(const FString& Path)
{
	static TSet<FString> Missing; if (Missing.Contains(Path)) return nullptr;
	T* Out = LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Out) { Missing.Add(Path); UE_LOG(LogSunset, Log, TEXT("Missions: no asset %s yet, using a fallback"), *Path); }
	return Out;
}
static FString Full(const FString& Folder, const FString& Name) { return Folder / Name + TEXT(".") + Name; }

// --- marker

ASunsetMarker::ASunsetMarker()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickInterval = 0.05f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable);
	const auto Make = [this](const TCHAR* Name, UStaticMesh* Mesh)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name); C->SetupAttachment(RootComponent); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false); C->bReceivesDecals = false; C->SetVisibleInRayTracing(false); C->SetAffectDistanceFieldLighting(false); C->SetAffectDynamicIndirectLighting(false); return C;
	};
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane")), Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Ring = Make(TEXT("Ring"), Plane.Object); Column = Make(TEXT("Column"), Cylinder.Object); Ring->SetRelativeLocation(FVector(0, 0, 4));
}

FLinearColor ASunsetMarker::ColorOf(ESunsetMarker K)
{
	switch (K)
	{
	case ESunsetMarker::Mission: return FLinearColor(1.f, 0.24f, 0.10f);	// sunset coral
	case ESunsetMarker::SideJob: return FLinearColor(0.05f, 0.62f, 0.85f);
	case ESunsetMarker::Race: return FLinearColor(1.f, 0.13f, 0.42f);	// neon pink, against palms and evening sun
	case ESunsetMarker::Shop: return FLinearColor(0.10f, 0.75f, 0.42f);
	case ESunsetMarker::Car: return FLinearColor(0.25f, 0.55f, 1.f);
	case ESunsetMarker::Enemy: return FLinearColor(0.95f, 0.05f, 0.06f);
	default: return FLinearColor(1.f, 0.50f, 0.10f);
	}
}

ASunsetMarker* ASunsetMarker::Spawn(UWorld* World, const FVector& Pos, ESunsetMarker Kind, float Radius, bool bColumn)
{
	ASunsetMarker* M = World ? World->SpawnActor<ASunsetMarker>(Pos, FRotator::ZeroRotator) : nullptr; if (M) M->Setup(Kind, Radius, bColumn); return M;
}

void ASunsetMarker::Setup(ESunsetMarker InKind, float InRadius, bool bInColumn)
{
	Kind = InKind; Radius = InRadius; bColumn = bInColumn;
	const auto Mat = [this](UStaticMeshComponent* C, const TCHAR* Name) -> UMaterialInstanceDynamic*
	{
		UMaterialInterface* M = LoadQuiet<UMaterialInterface>(Full(TEXT("/Game/Sunset/Missions"), Name)); if (!M) { C->SetVisibility(FCString::Strstr(Name, TEXT("Ring")) != nullptr); return C->CreateDynamicMaterialInstance(0); }
		return C->CreateDynamicMaterialInstance(0, M);
	};
	RingMat = Mat(Ring, TEXT("M_MissionRing")); ColumnMat = Mat(Column, TEXT("M_MissionColumn"));
	for (UMaterialInstanceDynamic* M : { RingMat.Get(), ColumnMat.Get() }) if (M) M->SetVectorParameterValue(TEXT("Color"), ColorOf(Kind));
	Ring->SetWorldScale3D(FVector(Radius / 50.f, Radius / 50.f, 1)); Column->SetVisibility(bColumn && Column->IsVisible()); Tick(0);
}

void ASunsetMarker::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime); if (!bOn) return;
	if (const AActor* L = Leader.Get()) { FVector P = L->GetActorLocation(); if (const ACharacter* C = Cast<ACharacter>(L)) P.Z -= C->GetSimpleCollisionHalfHeight(); SetActorLocation(P); }
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (!PC || !PC->PlayerCameraManager) return;
	const float D = float(FVector::Dist2D(PC->PlayerCameraManager->GetCameraLocation(), GetActorLocation()));
	// low and faint beside the player, tall from far away
	const float High = FMath::Clamp(D * 0.13f, 350.f, 5200.f), Near = FMath::Clamp((D - Radius) / 1500.f, 0.12f, 1.f);
	if (bColumn) { Column->SetWorldScale3D(FVector(Radius / 58.f, Radius / 58.f, High / 100.f)); Column->SetRelativeLocation(FVector(0, 0, High * 0.5f)); }
	if (ColumnMat) { ColumnMat->SetScalarParameterValue(TEXT("Strength"), Strength * Near); ColumnMat->SetScalarParameterValue(TEXT("High"), High); }
	Ring->SetVisibility(D < 16000.f); if (RingMat) RingMat->SetScalarParameterValue(TEXT("Strength"), Strength);
}

// --- interaction spot

ASunsetMissionSpot::ASunsetMissionSpot()
{
	Touch = CreateDefaultSubobject<USphereComponent>(TEXT("Touch")); Touch->SetupAttachment(RootComponent); Touch->InitSphereRadius(70.f); Touch->SetRelativeLocation(FVector(0, 0, 90));
	Touch->SetCollisionEnabled(ECollisionEnabled::QueryOnly); Touch->SetCollisionObjectType(ECC_WorldDynamic); Touch->SetCollisionResponseToAllChannels(ECR_Ignore); Touch->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Overlap);
}

ASunsetMissionSpot* ASunsetMissionSpot::Spawn(UWorld* World, const FVector& Pos, const FText& Text, ESunsetMarker Kind, float RingRadius, bool bColumn, TFunction<void(APawn*)> OnUse)
{
	ASunsetMissionSpot* S = World ? World->SpawnActor<ASunsetMissionSpot>(Pos, FRotator::ZeroRotator) : nullptr; if (!S) return nullptr;
	S->Setup(Kind, RingRadius, bColumn); S->Text = Text; S->OnUse = MoveTemp(OnUse); return S;
}

bool ASunsetMissionSpot::CanInteract(const APawn* By) const
{
	if (!bOn || !OnUse || (OnCheck && !OnCheck())) return false;
	const ASunsetCharacter* C = Cast<ASunsetCharacter>(By); return !C || (!C->IsDriving() && !C->IsDead() && !C->IsArrested());
}
void ASunsetMissionSpot::Interact(APawn* By) { if (CanInteract(By)) { const TFunction<void(APawn*)> F = OnUse; F(By); } }	// a copy: the use may destroy this spot

// --- people

ASunsetMissionPerson::ASunsetMissionPerson()
{
	PrimaryActorTick.bCanEverTick = true; GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -90), FRotator(0, -90, 0)); GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	GetMesh()->bEnableUpdateRateOptimizations = true; bUseControllerRotationYaw = false;
	UCharacterMovementComponent* M = GetCharacterMovement(); M->bRunPhysicsWithNoController = true; M->bOrientRotationToMovement = true; M->RotationRate = FRotator(0, 420, 0); M->MaxWalkSpeed = 170.f; M->MaxAcceleration = 900.f; M->BrakingDecelerationWalking = 900.f;
	AutoPossessAI = EAutoPossessAI::Disabled; AIControllerClass = nullptr;
}

/** Look: an id of people.json, else a tag such as "thug" or "waiter", else anybody of that sex. */
static USkeletalMesh* FindBody(FName Look, bool bFemale)
{
	static const FSunsetJson People = FSunsetJson::File(TEXT("people.json")); TArray<FString> Fit, Others; FString Exact;
	const auto Load = [](FString Path) { if (!Path.Contains(TEXT("."))) Path += TEXT(".") + FPaths::GetBaseFilename(Path); return LoadQuiet<USkeletalMesh>(Path); };
	if (People) for (const auto& P : People.O->Values)
	{
		const TSharedPtr<FJsonObject>* O = nullptr; if (!P.Value->TryGetObject(O)) continue; const FSunsetJson J(*O); const TArray<FString> Tags = J.Strings(TEXT("tags"));
		if (FName(*FString(P.Key)) == Look) { Exact = J.Str(TEXT("mesh")); break; }
		if (Tags.Contains(TEXT("named")) || Tags.Contains(TEXT("police")) || Tags.Contains(TEXT("female")) != bFemale) continue;
		if (Tags.Contains(Look.ToString())) Fit.Add(J.Str(TEXT("mesh"))); else if (!Tags.Contains(TEXT("thug"))) Others.Add(J.Str(TEXT("mesh")));
	}
	if (!Exact.IsEmpty()) if (USkeletalMesh* M = Load(Exact)) return M;
	if (!Fit.Num()) Fit = Others; if (Fit.Num()) if (USkeletalMesh* M = Load(Fit[FMath::RandRange(0, Fit.Num() - 1)])) return M;
	return LoadQuiet<USkeletalMesh>(Full(TEXT("/Game/Characters/Mannequins/Meshes"), bFemale ? TEXT("SKM_Quinn_Simple") : TEXT("SKM_Manny_Simple")));
}

ASunsetMissionPerson* ASunsetMissionPerson::Spawn(UWorld* World, FName Look, const FSunsetPlace& At, bool bFemale)
{
	FActorSpawnParameters P; P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	ASunsetMissionPerson* A = World ? World->SpawnActor<ASunsetMissionPerson>(At.Pos + FVector(0, 0, 93), FRotator(0, At.Yaw, 0), P) : nullptr; if (!A) return nullptr;
	A->Look = Look; A->GetMesh()->SetSkeletalMeshAsset(FindBody(Look, bFemale || (Look == TEXT("any") && FMath::RandBool())));
	// Epic's template animation blueprint: idle, walk, jog, foot placement and a slot for everything else
	if (UClass* Abp = LoadClass<UAnimInstance>(nullptr, TEXT("/Game/Variant_Combat/Anims/ABP_Manny_Combat.ABP_Manny_Combat_C"), nullptr, LOAD_NoWarn | LOAD_Quiet)) A->GetMesh()->SetAnimInstanceClass(Abp);
	return A;
}

static UAnimSequence* FindAnim(const FString& Name)
{
	if (Name.StartsWith(TEXT("/"))) return LoadQuiet<UAnimSequence>(Name + TEXT(".") + FPaths::GetBaseFilename(Name));
	return LoadQuiet<UAnimSequence>(Full(TEXT("/Game/Sunset/Characters/Anims"), TEXT("A_") + Name));
}

bool ASunsetMissionPerson::Play(const FString& Anim, bool bLoop, float Blend, float Rate)
{
	UAnimSequence* S = FindAnim(Anim); UAnimInstance* I = GetMesh()->GetAnimInstance(); if (!S || !I) return false;
	return I->PlaySlotAnimationAsDynamicMontage(S, TEXT("DefaultSlot"), Blend, Blend, Rate, bLoop ? 9999 : 1) != nullptr;
}
void ASunsetMissionPerson::StopAnim(float Blend) { if (UAnimInstance* I = GetMesh()->GetAnimInstance()) I->Montage_Stop(Blend); }
void ASunsetMissionPerson::Talk() { if (!bSeated && !bWalking && !bDown) Play(FMath::RandBool() ? TEXT("Talk_01") : TEXT("Talk_02")); }

void ASunsetMissionPerson::WalkTo(const FVector& P, float Speed) { if (bDown) return; Goal = P; bWalking = true; WalkTime = 0.f; GetCharacterMovement()->MaxWalkSpeed = Speed; StopAnim(); }

void ASunsetMissionPerson::Board(ASunsetVehicle* V, int32 Seat, bool bInstant)
{
	if (!V || bDown) return; RideIn = V; RideSeat = Seat; bBoarding = true; WalkTime = 0.f; SeatWait = 0.f; Watch = nullptr;
	if (bInstant) SitNow(); else WalkTo(GetActorLocation(), 230.f);
}

void ASunsetMissionPerson::SitNow()
{
	ASunsetVehicle* V = RideIn.Get(); if (!V) return; bBoarding = bWalking = false; bSeated = true; V->SetDoor(RideSeat, 0.f);
	GetCharacterMovement()->DisableMovement(); SetActorEnableCollision(false);
	const FTransform Seat = V->GetSeatTransform(RideSeat); const bool bPose = Play(RideSeat == 0 ? TEXT("Sit_Drive") : TEXT("Sit_Passenger"), true, 0.f); SetActorHiddenInGame(!bPose);	// better nobody than somebody standing in a seat
	SetActorLocationAndRotation(Seat.GetLocation(), Seat.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics); AttachToComponent(V->GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform);
	if (bPose) { GetMesh()->TickAnimation(0.01f, false); GetMesh()->RefreshBoneTransforms(); HoldSeat(); }
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("car_door"), GetActorLocation(), 0.8f, V);
}

/** Keeps the hips on the seat point. Again every frame: the pose may be worked out only once the car is on the screen. */
void ASunsetMissionPerson::HoldSeat()
{
	const ASunsetVehicle* V = RideIn.Get(); if (!V || IsHidden()) return; const FVector Off = V->GetSeatTransform(RideSeat).GetLocation() - GetMesh()->GetSocketLocation(TEXT("pelvis")); if (!Off.ContainsNaN() && Off.SizeSquared() > 9.f) AddActorWorldOffset(Off);
}

void ASunsetMissionPerson::Leave()
{
	ASunsetVehicle* V = RideIn.Get(); RideIn = nullptr; bBoarding = false; if (!bSeated) return; bSeated = false; StopAnim(0.f);
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); FTransform T(GetActorRotation(), GetActorLocation()); if (V) { V->GetDoorStand(RideSeat, T); V->SetDoor(RideSeat, 0.f); }
	const FVector G = FSunsetPlace::Ground(GetWorld(), T.GetLocation() + FVector(0, 0, 60)); SetActorLocationAndRotation(G + FVector(0, 0, 93), FRotator(0, T.Rotator().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorHiddenInGame(false); SetActorEnableCollision(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("car_door"), GetActorLocation(), 0.8f, V);
}

void ASunsetMissionPerson::FaceTo(const FVector& P, float Dt, float Speed)
{
	const FVector D = P - GetActorLocation(); if (D.SizeSquared2D() < 100.f) return;
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, D.Rotation().Yaw, 0), Dt, Speed));
}

void ASunsetMissionPerson::Tick(float Dt)
{
	Super::Tick(Dt); if (bDown) return;
	if (bSeated) { if (!GetAttachParentActor()) { const AActor* From = RideIn.Get(); const FVector Away = From ? (GetActorLocation() - From->GetActorLocation()).GetSafeNormal2D() : -GetActorRightVector(); RideIn = nullptr; Leave(); WalkTo(GetActorLocation() + Away * 1400.f, 300.f); } else HoldSeat(); return; }	// somebody pulled him out of his car
	if (bBoarding)
	{
		ASunsetVehicle* V = RideIn.Get(); if (!V) { bBoarding = bWalking = false; return; }
		FTransform Door; if (!V->GetDoorStand(RideSeat, Door)) V->GetDoorStand(RideSeat ^ 1, Door);
		Goal = Door.GetLocation(); bWalking = true; WalkTime += Dt; const float D = float(FVector::Dist2D(GetActorLocation(), Goal));
		if (SeatWait > 0.f) { SeatWait -= Dt; bWalking = false; if (SeatWait <= 0.f) { SitNow(); return; } }
		else if (D < 75.f || WalkTime > 9.f) { SeatWait = 0.45f; bWalking = false; V->SetDoor(RideSeat, 1.f); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("car_door_open"), GetActorLocation(), 0.8f, V); }
	}
	if (bWalking)
	{
		FVector D = Goal - GetActorLocation(); D.Z = 0; const float L = float(D.Size()); if (!bBoarding) WalkTime += Dt;
		if (L < 40.f || (!bBoarding && WalkTime > 25.f)) bWalking = false;
		else
		{
			// step round what stands in the way, usually the car itself
			FHitResult H; FCollisionQueryParams Q(NAME_None, false, this); FVector Dir = D / L; const FVector At = GetActorLocation();
			if (GetWorld()->SweepSingleByChannel(H, At, At + Dir * FMath::Min(L, 130.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(30.f), Q)) { const FVector Along = FVector::CrossProduct(H.ImpactNormal, FVector::UpVector).GetSafeNormal2D(); Dir = (Along * ((Along | Dir) < 0 ? -1.f : 1.f) + Dir * 0.2f).GetSafeNormal2D(); }
			AddMovementInput(Dir);
		}
		return;
	}
	if (bFight) TickFight(Dt);
	else if (const AActor* W = Watch.Get(); W && FVector::DistSquared(W->GetActorLocation(), GetActorLocation()) < FMath::Square(900.f)) FaceTo(W->GetActorLocation(), Dt, 5.f);
}

// --- fighting

void ASunsetMissionPerson::Fight(float InHealth, float InDamage)
{
	bFight = true; Health = InHealth; Damage = InDamage; Watch = nullptr; bWalking = false; Side = FMath::RandBool() ? 1.f : -1.f; AttackIn = FMath::FRandRange(0.5f, 1.4f);
	UCharacterMovementComponent* M = GetCharacterMovement(); M->MaxWalkSpeed = SunsetBrawl::RunSpeed; M->MaxAcceleration = 1500.f; M->bOrientRotationToMovement = false; StopAnim();
}

void ASunsetMissionPerson::TickFight(float Dt)
{
	ASunsetCharacter* P = ASunsetCharacter::Get(this); if (!P || P->IsDead() || P->IsArrested()) return;
	const FVector To = P->GetActorLocation() - GetActorLocation(); const float D = float(To.Size2D()); const FVector Dir = To.GetSafeNormal2D();
	if (D > 6000.f) return;	// he ran away; they wait here
	FaceTo(P->GetActorLocation(), Dt, 10.f);
	if (Stagger > 0.f) { Stagger -= Dt; HitIn = -1.f; return; }
	if (HitIn >= 0.f)
	{
		HitIn -= Dt; if (HitIn >= 0.f) { if (D > 110.f) AddMovementInput(Dir, 0.35f); return; }
		if (D < SunsetBrawl::Reach && FMath::Abs(To.Z) < 120.f && (Dir | GetActorForwardVector()) > 0.4f && !P->IsDriving())
		{
			FSunsetDamageEvent E; E.Amount = Damage; E.Type = ESunsetDamage::Melee; E.Impulse = Dir * 160.f; E.Location = P->GetActorLocation() - Dir * 30.f + FVector(0, 0, 50); E.Causer = this; E.Responsible = this;
			P->TakeSunsetDamage(E); if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("punch"), E.Location, 0.9f, this);
		}
		else if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("punch_miss"), GetActorLocation(), 0.6f, this);
		return;
	}
	AttackIn -= Dt;
	int32 Busy = 0, Nearer = 0;
	for (TActorIterator<ASunsetMissionPerson> It(GetWorld()); It; ++It) if (*It != this && It->IsFighting()) { Busy += It->HitIn >= 0.f; Nearer += FVector::DistSquared2D(It->GetActorLocation(), P->GetActorLocation()) < D * D; }
	const bool bMyTurn = Nearer < SunsetBrawl::AtOnce; const float Want = bMyTurn ? 130.f : SunsetBrawl::StandOff;
	if (D > Want + 40.f) AddMovementInput(Dir); else if (D < Want - 45.f) AddMovementInput(-Dir, 0.5f); else AddMovementInput(FVector(-Dir.Y, Dir.X, 0) * Side, SunsetBrawl::CircleSpeed / SunsetBrawl::RunSpeed);
	// keep some room between them
	for (TActorIterator<ASunsetMissionPerson> It(GetWorld()); It; ++It) if (*It != this && It->IsFighting()) { const FVector A = GetActorLocation() - It->GetActorLocation(); if (A.SizeSquared2D() < FMath::Square(150.f)) AddMovementInput(A.GetSafeNormal2D(), 0.5f); }
	if (AttackIn <= 0.f && bMyTurn && D < SunsetBrawl::Reach && Busy < SunsetBrawl::AtOnce && !P->IsDriving())
	{
		static const TCHAR* Swings[] = { TEXT("MM_Attack_01"), TEXT("MM_Attack_02"), TEXT("MM_Attack_03") };
		Play(FString(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/")) + Swings[AttackIndex++ % 3], false, 0.12f); HitIn = SunsetBrawl::Windup; AttackIn = FMath::FRandRange(SunsetBrawl::PauseMin, SunsetBrawl::PauseMax); if (FMath::RandBool()) Side = -Side;
	}
}

float ASunsetMissionPerson::TakeSunsetDamage(const FSunsetDamageEvent& Event)
{
	if (bDown || !bFight) return 0.f;	// friends of the story cannot be hurt
	const float D = FMath::Min(Health, Event.Amount); Health -= D;
	if (Health <= 0.f) { GoDown(Event.Impulse); return D; }
	Stagger = SunsetBrawl::StaggerTime; HitIn = -1.f; LaunchCharacter(Event.Impulse.GetClampedToMaxSize(420.f) * FVector(1, 1, 0.3f), true, false);
	const bool bFront = (Event.Impulse | GetActorForwardVector()) <= 0; Play(FString(TEXT("/Game/Characters/Mannequins/Anims/Rifle/HitReact/")) + (bFront ? TEXT("MM_HitReact_Front_Med_01") : TEXT("MM_HitReact_Back_Med_01")), false, 0.08f);
	return D;
}

void ASunsetMissionPerson::GoDown(const FVector& Impulse)
{
	bDown = true; Health = 0.f; GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision); GetCharacterMovement()->DisableMovement();
	if (GetMesh()->GetPhysicsAsset())
	{
		GetMesh()->SetCollisionProfileName(TEXT("Ragdoll")); GetMesh()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); GetMesh()->SetSimulatePhysics(true);
		GetMesh()->SetAllPhysicsLinearVelocity(Impulse.GetClampedToMaxSize(700.f) * 0.6f + FVector(0, 0, 90));
	}
	else Play(TEXT("/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01"));
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("body_fall"), GetActorLocation(), 0.8f, this);
}
