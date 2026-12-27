#include "Player/SunsetMovement.h"
#include "GameFramework/Character.h"
#include "Player/SunsetFeel.h"

USunsetMovement::USunsetMovement()
{
	MaxWalkSpeed = Feel::JogSpeed; MaxWalkSpeedCrouched = Feel::CrouchSpeed; MaxAcceleration = Feel::Accel; BrakingDecelerationWalking = Feel::Brake; GroundFriction = Feel::Friction;
	bUseSeparateBrakingFriction = true; BrakingFriction = 0.6f; BrakingFrictionFactor = 1.f; BrakingDecelerationFalling = 60.f; FallingLateralFriction = 0.f;
	JumpZVelocity = Feel::JumpSpeed; GravityScale = Feel::Gravity; AirControl = Feel::AirControl; MaxStepHeight = Feel::StepHeight; SetWalkableFloorAngle(Feel::SlopeMax); PerchRadiusThreshold = 12.f; PerchAdditionalHeight = 30.f;
	SetCrouchedHalfHeight(Feel::CrouchHalf); NavAgentProps.bCanCrouch = true; bCanWalkOffLedgesWhenCrouching = true; bOrientRotationToMovement = true; bUseFlatBaseForFloorChecks = false;
	MaxDepenetrationWithPawn = 40.f; bPushForceUsingZOffset = false; InitialPushForceFactor = 120.f; PushForceFactor = 25000.f; bEnablePhysicsInteraction = true;
}

void USunsetMovement::PhysicsRotation(float Dt)
{
	if (!CharacterOwner || !UpdatedComponent || Dt < 1e-6f || !HasValidData()) return;
	const FRotator Now = UpdatedComponent->GetComponentRotation(); float Want = float(Now.Yaw);
	if (FaceYaw.IsSet()) Want = FaceYaw.GetValue();
	else if (!Acceleration.IsNearlyZero(1.) && !IsFalling()) Want = float(Acceleration.Rotation().Yaw);
	const float Off = FMath::FindDeltaAngleDegrees(float(Now.Yaw), Want); float Turned = 0.f;
	FMath::CriticallyDampedSmoothing(Turned, YawRate, Off, 0.f, Dt, TurnTime);
	YawRate = FMath::Clamp(YawRate, -MaxTurnRate, MaxTurnRate); Turned = FMath::Clamp(Turned, -MaxTurnRate * Dt, MaxTurnRate * Dt);
	if (FMath::Abs(Off) < 0.05f && FMath::Abs(YawRate) < 1.f) { YawRate = 0.f; Turned = Off; }
	const FRotator Next(0., FRotator::NormalizeAxis(Now.Yaw + Turned), 0.);
	if (!Now.Equals(Next, 1e-3)) MoveUpdatedComponent(FVector::ZeroVector, Next, false);
}
