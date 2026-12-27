#pragma once
#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SunsetMovement.generated.h"

/** Character movement whose body turns with inertia: the yaw eases towards the wanted direction with a speed-dependent delay. */
UCLASS()
class SUNSET_API USunsetMovement : public UCharacterMovementComponent
{
	GENERATED_BODY()
public:
	USunsetMovement();
	/** Overrides the direction to face (fighting, blocking, doors). Unset: face where the stick points. */
	TOptional<float> FaceYaw;
	float TurnTime = 0.1f, MaxTurnRate = 620.f;
	float GetYawRate() const { return YawRate; }
	void StopTurning() { YawRate = 0.f; }
	virtual void PhysicsRotation(float DeltaTime) override;
private:
	float YawRate = 0.f;
};
