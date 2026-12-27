#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetPoliceFx.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;

/** The two crackling wires of a taser. One actor for the whole game; it hides itself and stops ticking after each shot. */
UCLASS(NotPlaceable, Transient)
class ASunsetTaserBeam : public AActor
{
	GENERATED_BODY()
public:
	ASunsetTaserBeam();
	/** From: the hand. Target may move; Miss: it flies past him to this point. */
	void Fire(AActor* Shooter, AActor* Target, float Seconds, const FVector* Miss = nullptr);
	bool IsFiring() const { return Left > 0.f; }
	virtual void Tick(float Dt) override;
private:
	FVector Hand() const;
	void Lay();
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Wire;
	UPROPERTY() TObjectPtr<UPointLightComponent> Glow;
	UPROPERTY() TObjectPtr<UPointLightComponent> Spark;
	TWeakObjectPtr<AActor> From, To; FVector MissAt = FVector::ZeroVector; bool bMiss = false; float Left = 0.f, Age = 0.f, LayIn = 0.f;
};
