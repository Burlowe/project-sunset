#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/SunsetInterfaces.h"
#include "SunsetBreakable.generated.h"

class UBoxComponent;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

/** Small street furniture (bins, signs, parking meters, cones) that stands still until a car or a hard punch knocks it loose. Set the mesh in the level or use Spawn. */
UCLASS()
class SUNSET_API ASunsetBreakable : public AActor, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetBreakable();
	static ASunsetBreakable* Spawn(UWorld* World, UStaticMesh* InMesh, const FTransform& At, float InMass = 25.f, FName InKind = NAME_None, const FIntPoint& InCell = FIntPoint::ZeroValue, int32 InItem = INDEX_NONE);

	UPROPERTY(EditAnywhere, Category = Sunset) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(EditAnywhere, Category = Sunset) float Mass = 25.f;
	/** Speed in km/h a car needs to knock it over. */
	UPROPERTY(EditAnywhere, Category = Sunset) float Strength = 9.f;
	/** "bin", "sign", "meter", "cone", "hydrant" (sprays water), ... */
	UPROPERTY(EditAnywhere, Category = Sunset) FName Kind;
	/** Stands up again after this many seconds once nobody is near; 0 never. */
	UPROPERTY(EditAnywhere, Category = Sunset) float RestoreAfter = 180.f;

	/** Where it stood in the vehicle manager's list of loose things; it goes back there instead of standing up as an actor. */
	FIntPoint LooseCell = FIntPoint::ZeroValue; int32 LooseItem = INDEX_NONE;
	bool IsBroken() const { return bBroken; }
	/** Velocity in cm/s that the thing gets. */
	void Break(const FVector& Velocity, const FVector& At, APawn* By);
	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) override;
	virtual void Tick(float DeltaSeconds) override;
	FVector GetExtent() const { return Extent; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
	UPROPERTY() TObjectPtr<UBoxComponent> Box; FTransform Home; FVector Extent = FVector(20, 20, 40), Offset = FVector::ZeroVector; bool bBroken = false, bResting = false; float Age = 0;
	void Fit();
	void Freeze(bool bFrozen);
};

/** A part that came off a car: flies, lies there, fades. */
UCLASS()
class SUNSET_API ASunsetDebris : public AActor
{
	GENERATED_BODY()
public:
	ASunsetDebris();
	static ASunsetDebris* Throw(UStaticMeshComponent* From, const FVector& Velocity, const FVector& Spin, float Mass = 14.f);
private:
	UPROPERTY() TObjectPtr<UBoxComponent> Box; UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
};
