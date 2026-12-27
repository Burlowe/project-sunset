#include "AI/SunsetPoliceFx.h"
#include "AI/SunsetPerson.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

static constexpr int32 TaserPieces = 11;		// per wire

ASunsetTaserBeam::ASunsetTaserBeam()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bStartWithTickEnabled = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Wire = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Wire")); Wire->SetupAttachment(RootComponent); Wire->SetCollisionEnabled(ECollisionEnabled::NoCollision); Wire->SetCastShadow(false); Wire->SetCanEverAffectNavigation(false);
	for (TObjectPtr<UPointLightComponent>* L : { &Glow, &Spark })
	{
		*L = CreateDefaultSubobject<UPointLightComponent>(L == &Glow ? TEXT("Glow") : TEXT("Spark")); (*L)->SetupAttachment(RootComponent); (*L)->IntensityUnits = ELightUnits::Candelas; (*L)->Intensity = 0; (*L)->AttenuationRadius = 520; (*L)->LightColor = FColor(120, 200, 255); (*L)->SetCastShadows(false);
	}
}

FVector ASunsetTaserBeam::Hand() const
{
	const AActor* A = From.Get(); if (!A) return GetActorLocation(); if (const ASunsetPerson* P = Cast<ASunsetPerson>(A); P && P->Mesh->DoesSocketExist(TEXT("hand_r"))) return P->Mesh->GetSocketLocation(TEXT("hand_r")) + A->GetActorForwardVector() * 14;
	return A->GetActorLocation() + A->GetActorForwardVector() * 45 + FVector(0, 0, 50);
}

void ASunsetTaserBeam::Fire(AActor* Shooter, AActor* Target, float Seconds, const FVector* Miss)
{
	if (!Wire->GetStaticMesh())
	{
		Wire->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"))); const FString M = TEXT("/Game/Sunset/Materials/MI/Neon_Cyan"); UMaterialInterface* Mat = FPackageName::DoesPackageExist(M) ? LoadObject<UMaterialInterface>(nullptr, *(M + TEXT(".Neon_Cyan"))) : nullptr;
		if (Mat) { UMaterialInstanceDynamic* M2 = UMaterialInstanceDynamic::Create(Mat, this); M2->SetScalarParameterValue(TEXT("Always"), 1); M2->SetScalarParameterValue(TEXT("Glow"), 1); M2->SetScalarParameterValue(TEXT("Emit"), 9); Wire->SetMaterial(0, M2); }		// also bright by day
		for (int32 I = 0; I < TaserPieces * 2; ++I) Wire->AddInstance(FTransform(FQuat::Identity, FVector::ZeroVector, FVector(0.001f)));
	}
	From = Shooter; To = Target; bMiss = Miss != nullptr; if (Miss) MissAt = *Miss; Left = Seconds; Age = LayIn = 0.f; SetActorHiddenInGame(false); SetActorTickEnabled(true); Lay();
}

void ASunsetTaserBeam::Lay()
{
	const FVector A = Hand(), B = bMiss ? MissAt : To.IsValid() ? To->GetActorLocation() + FVector(0, 0, 22) : A; const FVector D = B - A; const float Len = float(D.Size()), Fly = FMath::Clamp(Age / 0.07f, 0.12f, 1.f); if (Len < 5.f) return;
	const FVector Dir = D / Len, Side = FVector::CrossProduct(Dir, FVector::UpVector).GetSafeNormal(), Up = FVector::CrossProduct(Side, Dir); TArray<FTransform, TInlineAllocator<TaserPieces * 2>> T;
	for (int32 W = 0; W < 2; ++W)
	{
		FVector Was = A; for (int32 I = 1; I <= TaserPieces; ++I)
		{
			const float S = float(I) / TaserPieces, Arc = 4 * S * (1 - S), Loose = I == TaserPieces ? 0.f : 1.f; FVector P = A + D * S * Fly + Side * ((W ? 6.f : -6.f) * S + FMath::FRandRange(-4.5f, 4.5f) * Loose * Arc) + Up * (FMath::FRandRange(-4.5f, 4.5f) * Loose * Arc - Arc * Len * 0.012f);
			const FVector E = P - Was; T.Add(FTransform(FRotationMatrix::MakeFromZ(E).ToQuat(), (P + Was) * 0.5, FVector(0.017, 0.017, E.Size() * 0.0104))); Was = P;
		}
	}
	for (int32 I = 0; I < T.Num(); ++I) Wire->UpdateInstanceTransform(I, T[I], true, I + 1 == T.Num(), true); const float F = FMath::FRandRange(0.35f, 1.f);
	Glow->SetWorldLocation(A + Dir * 12); Spark->SetWorldLocation(A + D * Fly - Dir * 18); Glow->SetIntensity(30 * F); Spark->SetIntensity(Fly >= 1.f ? 75 * F : 0.f);
}

void ASunsetTaserBeam::Tick(float Dt)
{
	Super::Tick(Dt); Age += Dt; if ((Left -= Dt) <= 0.f || !From.IsValid()) { Left = 0.f; Glow->SetIntensity(0); Spark->SetIntensity(0); SetActorHiddenInGame(true); SetActorTickEnabled(false); return; }
	if ((LayIn -= Dt) <= 0.f) { LayIn = 0.045f; Lay(); }
}
