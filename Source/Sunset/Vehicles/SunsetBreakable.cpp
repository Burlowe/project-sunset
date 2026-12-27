#include "Vehicles/SunsetBreakable.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Vehicles/SunsetVehicleFx.h"
#include "Vehicles/SunsetVehicleManager.h"

ASunsetBreakable::ASunsetBreakable()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bStartWithTickEnabled = false; PrimaryActorTick.TickInterval = .1f;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box")); RootComponent = Box; Box->SetMobility(EComponentMobility::Movable); Box->SetCollisionProfileName(TEXT("BlockAllDynamic")); Box->SetGenerateOverlapEvents(false); Box->SetCollisionResponseToChannel(ECC_GameTraceChannel2, ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); Box->SetCanEverAffectNavigation(false);
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); Mesh->SetupAttachment(Box); Mesh->SetMobility(EComponentMobility::Movable); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->SetGenerateOverlapEvents(false); Mesh->SetCanEverAffectNavigation(false);
}

ASunsetBreakable* ASunsetBreakable::Spawn(UWorld* World, UStaticMesh* InMesh, const FTransform& At, float InMass, FName InKind, const FIntPoint& InCell, int32 InItem)
{
	if (!World || !InMesh) return nullptr; ASunsetBreakable* B = World->SpawnActorDeferred<ASunsetBreakable>(StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn); if (!B) return nullptr;
	B->Mesh->SetStaticMesh(InMesh); B->Mass = InMass; B->Kind = InKind; B->LooseCell = InCell; B->LooseItem = InItem; B->FinishSpawning(At); if (InItem != INDEX_NONE) B->SetActorTickEnabled(true); return B;
}

/** The actor stands at the mesh origin; the box is moved to the middle of the mesh so that it tumbles about its centre. */
void ASunsetBreakable::Fit()
{
	if (!Mesh->GetStaticMesh()) return; const FBox B = Mesh->GetStaticMesh()->GetBoundingBox(); const FVector Sc = GetActorScale3D(); Extent = B.GetExtent().ComponentMax(FVector(3)); Offset = B.GetCenter();
	if (LooseItem != INDEX_NONE && Mesh->GetStaticMesh()->GetName().Contains(TEXT("umbrella"))) { Extent.X *= .4; Extent.Y *= .4; }		// a wide top on a thin pole: the box of the whole would let it roll on air
	Box->SetBoxExtent(Extent, false); AddActorWorldOffset(GetActorQuat().RotateVector(Offset * Sc), false, nullptr, ETeleportType::TeleportPhysics); Mesh->SetRelativeLocation(-Offset); Extent *= Sc.GetAbs(); Home = GetActorTransform();
}

void ASunsetBreakable::BeginPlay() { Super::BeginPlay(); Fit(); if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->Add(this); }
void ASunsetBreakable::EndPlay(const EEndPlayReason::Type Reason) { if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->Remove(this); Super::EndPlay(Reason); }

void ASunsetBreakable::Freeze(bool bFrozen)
{
	bResting = bFrozen; if (bFrozen) { Box->SetSimulatePhysics(false); Box->SetCollisionEnabled(ECollisionEnabled::NoCollision); }	// lies there as decoration, no more cost and no more stumbling
	SetActorTickInterval(bFrozen ? 2.f : .1f);
}

void ASunsetBreakable::Break(const FVector& Velocity, const FVector& At, APawn* By)
{
	if (bBroken) return; bBroken = true; Age = 0;
	Box->SetCollisionObjectType(ECC_PhysicsBody); Box->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);		// things that stood in each other (a lounger under its umbrella) must not blow each other up
	Box->SetSimulatePhysics(true); Box->SetLinearDamping(Mass < 20 ? .45f : .15f); Box->SetMassOverrideInKg(NAME_None, Mass); Box->SetAngularDamping(.6f);
	Box->SetPhysicsLinearVelocity(Velocity); const FVector Arm = (At - GetActorLocation()).GetClampedToMaxSize(60); Box->SetPhysicsAngularVelocityInRadians(((Arm ^ Velocity) * .0009 + FMath::VRand() * 1.5).GetClampedToMaxSize(14)); SetActorTickEnabled(true);
	if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) if (ASunsetVehicleFx* Fx = M->Fx()) { Fx->Sparks(At, Velocity.GetSafeNormal(), 7, 500); Fx->Chips(At, Velocity.GetSafeNormal(), 6, FLinearColor(.2f, .2f, .2f), 4, 300); }
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->Sound(TEXT("prop_break"), At, FMath::Clamp(float(Velocity.Size()) / 1500, .3f, 1.f), this); if (By) E->ReportCrime(ESunsetCrime::PropertyDamage, At, By, this); }
}

float ASunsetBreakable::TakeSunsetDamage(const FSunsetDamageEvent& Ev)
{
	if (bBroken || Ev.Amount < 18) return 0; Break(Ev.Impulse.IsNearlyZero() ? FVector(0, 0, 150) : Ev.Impulse * FMath::Min(1.f, 40 / FMath::Max(5.f, Mass)) + FVector(0, 0, 60), Ev.Location, Ev.Responsible.Get()); return Ev.Amount;
}

void ASunsetBreakable::Tick(float Dt)
{
	Super::Tick(Dt); Age += Dt; if (!bBroken) { if (Age > 1.5f && LooseItem != INDEX_NONE) { if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->PutBack(LooseCell, LooseItem); Destroy(); } return; }		// taken out of the scenery, but the car stopped in time
	ASunsetVehicleFx* Fx = USunsetVehicleManager::Get(this) ? USunsetVehicleManager::Get(this)->Fx() : nullptr;
	if (Kind == TEXT("hydrant") && Age < 25 && Fx) for (int32 I = 0; I < 3; ++I) { FSunsetPuff P; P.P = Home.GetLocation() - FVector(0, 0, Extent.Z) + FMath::VRand() * 8; P.V = FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(620.f, 900.f)); P.Rise = -760; P.Drag = .35f; P.Life = 1.5f; P.Size0 = 22; P.Size1 = 130; P.Alpha = .5f; P.Color = FLinearColor(.85f, .9f, .95f); Fx->AddPuff(P); }
	if (!bResting && Age > 2.5f && (Box->GetPhysicsLinearVelocity().Size() < 12 || Age > 12) && (Kind != TEXT("hydrant") || Age > 25)) Freeze(true);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	if (bResting && RestoreAfter > 0 && Age > RestoreAfter && FVector::Dist(Eye, Home.GetLocation()) > 6000 && FVector::Dist(Eye, GetActorLocation()) > 6000)
	{
		if (LooseItem != INDEX_NONE) { if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->PutBack(LooseCell, LooseItem); Destroy(); return; }
		Freeze(false); bBroken = false; Box->SetCollisionProfileName(TEXT("BlockAllDynamic")); Box->SetCollisionResponseToChannel(ECC_GameTraceChannel2, ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); SetActorTransform(Home, false, nullptr, ETeleportType::TeleportPhysics); SetActorTickEnabled(false);
	}
}

ASunsetDebris::ASunsetDebris()
{
	PrimaryActorTick.bCanEverTick = false; InitialLifeSpan = 45;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box")); RootComponent = Box; Box->SetMobility(EComponentMobility::Movable); Box->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly); Box->SetCollisionObjectType(ECC_PhysicsBody); Box->SetCollisionResponseToAllChannels(ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block); Box->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block); Box->SetGenerateOverlapEvents(false); Box->SetCanEverAffectNavigation(false);
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); Mesh->SetupAttachment(Box); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->SetGenerateOverlapEvents(false);
}

ASunsetDebris* ASunsetDebris::Throw(UStaticMeshComponent* From, const FVector& Velocity, const FVector& Spin, float Mass)
{
	if (!From || !From->GetStaticMesh()) return nullptr; const FTransform T = From->GetComponentTransform(); const FBox B = From->GetStaticMesh()->GetBoundingBox(); FTransform At(T.GetRotation(), T.TransformPosition(B.GetCenter()));
	ASunsetDebris* D = From->GetWorld()->SpawnActorDeferred<ASunsetDebris>(StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn); if (!D) return nullptr;
	D->Box->SetBoxExtent((B.GetExtent() * T.GetScale3D() * .92).ComponentMax(FVector(3)), false); D->Mesh->SetStaticMesh(From->GetStaticMesh()); D->Mesh->SetRelativeScale3D(T.GetScale3D()); D->Mesh->SetRelativeLocation(-B.GetCenter() * T.GetScale3D()); for (int32 I = 0; I < From->GetNumMaterials(); ++I) D->Mesh->SetMaterial(I, From->GetMaterial(I));
	D->FinishSpawning(At); D->Box->SetSimulatePhysics(true); D->Box->SetMassOverrideInKg(NAME_None, Mass); D->Box->SetAngularDamping(.5f); D->Box->SetPhysicsLinearVelocity(Velocity); D->Box->SetPhysicsAngularVelocityInRadians(Spin); return D;
}
