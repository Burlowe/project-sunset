#pragma once
#include "CoreMinimal.h"
#include "AI/SunsetTrafficPath.h"
#include "Components/ActorComponent.h"
#include "SunsetTrafficDriver.generated.h"

class ASunsetVehicle;

UENUM()
enum class ESunsetDrive : uint8 { None, Stop, Lanes, To, Chase, Flee };

/**
 * Steers any ASunsetVehicle: police, scared drivers, mission cars. Physics cars get throttle and steering every frame;
 * kinematic cars are moved by a small bicycle model with the same decisions, so far police can stay cheap.
 *   USunsetTrafficDriver* D = USunsetTrafficDriver::Attach(Car); D->Chase(PlayerCar, 160);
 * Remove it with DestroyComponent(). Traffic sees cars with a driver as obstacles and makes way when the siren is on.
 */
UCLASS()
class SUNSET_API USunsetTrafficDriver : public UActorComponent
{
	GENERATED_BODY()
public:
	USunsetTrafficDriver();
	static USunsetTrafficDriver* Attach(ASunsetVehicle* Vehicle);

	/** Wander along the lanes. */
	void DriveLanes(float Kmh = 45.f);
	/** Drive to a place over the roads and stop there. */
	void DriveTo(const FVector& Goal, float Kmh = 60.f, float StopWithin = 600.f);
	/** Follow and ram or block somebody: over the roads while he is far, straight at him (with lead) when near. */
	void Chase(AActor* Target, float Kmh = 150.f, float KeepDistance = 0.f);
	/** Get away from somebody along the lanes. */
	void FleeFrom(AActor* From, float Kmh = 90.f);
	void Stop();

	ESunsetDrive GetTask() const { return Task; }
	bool HasArrived() const { return bArrived; }
	/** cm to the goal or the chased one, straight. */
	float GetGoalDistance() const;
	/** Waits at red lights, stops at stop signs, queues behind others. Police in pursuit and scared drivers do not. */
	bool bObeySignals = false;
	/** Drives round cars in the way instead of stopping behind them. */
	bool bOvertake = true;
	/** 1 normal driver, 1.6 police, 2 racing: how fast bends are taken. */
	float Skill = 1.25f;
	bool IsStuck() const { return StuckFor > 1.5f || BackFor > 0; }
	/** One line for logs and tests. */
	FString Describe() const;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void PlanRoute();
	float Obstacles(const FVector& Pos, const FVector& Fwd, float V, const FSunsetRoads* R, const FVector& Aim);
	void Apply(ASunsetVehicle* Car, float Throttle, float Steer, bool bHand, float Dt);
	ESunsetDrive Task = ESunsetDrive::None;
	TWeakObjectPtr<AActor> Target;
	FVector Goal = FVector::ZeroVector;
	float Speed = 45.f, Within = 600.f, Keep = 0.f;
	FSunsetLanePath Path;
	FRandomStream Rng;
	bool bArrived = false, bDirect = false;
	float PlanIn = 0.f, StuckFor = 0.f, BackFor = 0.f, BackSteer = 0.f, Aside = 0.f, AsideGoal = 0.f, KinV = 0.f, KinSteer = 0.f, LastWant = 0.f, LastFree = 0.f;
	float StopFor = 0.f; int32 StoppedAt = INDEX_NONE;		// stop signs
	float Held = 0.f, WideFor = 0.f, PushFor = 0.f; bool bRearBlocked = false;		// hemmed in by other cars
};
