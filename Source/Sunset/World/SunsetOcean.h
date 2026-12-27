#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetOcean.generated.h"

/** The sea in numbers: the same functions as Tools/worldfx/water.hlsl, metres, X north, Y east. Change both together. */
namespace SunsetWater
{
	constexpr float Level = -0.6f;							// m
	SUNSET_API float Shore(const FVector2f& W);				// distance to the waterline, + over water
	SUNSET_API float Open(const FVector2f& W);				// 1 open ocean, 0 the bay
	SUNSET_API FVector3f Waves(const FVector2f& W, float S, float T, float Sea);
	SUNSET_API float Surf(const FVector2f& W, float S, float T, float Sea, float* OutFoam = nullptr);
	/** World cm in, world cm out. */
	SUNSET_API float Height(const FVector& P, float Time, float Sea);
}

/** The visible sea: one mesh of nested grids that follows the camera out to the horizon, plus the beach and sea floor where the level has none. */
UCLASS()
class SUNSET_API ASunsetOcean : public AActor
{
	GENERATED_BODY()
public:
	ASunsetOcean();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	UStaticMeshComponent* GetSurface() const { return Surface; }
	/** Shows our own beach and sea floor. Done at the start unless the level has an actor with the tag SunsetShore. */
	void AddShore();
private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Surface;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Shore;
};
