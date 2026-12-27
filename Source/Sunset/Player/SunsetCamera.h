#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SpringArmComponent.h"
#include "SunsetCamera.generated.h"

class ASunsetCharacter;
class ASunsetVehicle;

/** The one gameplay camera: over the shoulder on foot, chase camera in a car, and the way between them. Ticks after physics, so it is steady at any speed. */
UCLASS()
class SUNSET_API USunsetCameraBoom : public USpringArmComponent
{
	GENERATED_BODY()
public:
	/** Mouse movement in degrees: X right, Y up. */
	void AddLook(const FVector2D& Degrees);
	/** Jumps to its place without easing: after teleports. */
	void Snap() { bSnap = true; }
	/** 0..1, adds up and fades by itself. */
	void AddShake(float Trauma) { Shake = FMath::Clamp(Shake + Trauma, 0.f, 1.f); }
	void ToggleCarView() { bFar = !bFar; }
	void SetLookBack(bool bOn) { bBack = bOn; }
	bool IsLookingBack() const { return bBack; }
	/** Share of the wanted distance the camera has now; 1 when nothing is in the way. */
	float GetReach() const { return Reach; }
	float GetFov() const { return Fov; }

	virtual void UpdateDesiredArmLocation(bool bDoTrace, bool bDoLocationLag, bool bDoRotationLag, float DeltaTime) override;

private:
	struct FView { FVector From = FVector::ZeroVector, Side = FVector::ZeroVector, Pos = FVector::ZeroVector; FQuat Rot = FQuat::Identity; float Fov = 85.f; };
	void FootView(ASunsetCharacter& C, float Dt, FView& V);
	void CarView(ASunsetCharacter& C, ASunsetVehicle& Car, float Dt, FView& V);
	float Clear(const FVector& From, const FVector& To, float Radius, const ASunsetVehicle* Car) const;

	FVector Pivot = FVector::ZeroVector, PivotRate = FVector::ZeroVector, SwitchPos = FVector::ZeroVector, CarHalf = FVector(230, 95, 72), LastVelocity = FVector::ZeroVector;
	FQuat SwitchRot = FQuat::Identity;
	TWeakObjectPtr<ASunsetVehicle> LastCar;
	float PivotZ = 0.f, PivotZRate = 0.f, Up = 58.f, Arm = 285.f, Shoulder = 44.f, Reach = 1.f, SideReach = 1.f, Fov = 85.f, Shake = 0.f, ShakeTime = 0.f, MouseRest = 0.f, Switch = 0.f;
	float CarYaw = 0.f, CarYawRate = 0.f, FreeYaw = 0.f, FreePitch = 0.f, CarZ = 0.f, CarZRate = 0.f, Pull = 0.f, Speed01 = 0.f, CarPitch = 0.f, HoldIn = 0.f, FarBlend = 0.f, CarUp = 0.f, TightNow = 0.f;
	bool bSnap = true, bFar = false, bBack = false, bWasBack = false;
};
