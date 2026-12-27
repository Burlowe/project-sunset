#pragma once
#include "CoreMinimal.h"
#include "QA/SunsetTest.h"
#include "TrafficTests.generated.h"

class ASunsetVehicle;

/** Shared help for the AI tests: a stand-in body for cars whose real one is not there yet, a flying camera, a watched observer. */
UCLASS(Abstract)
class USunsetAiTest : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	void Observe(const FVector& Ground, float Yaw, const FVector& Velocity = FVector::ZeroVector);
	/** Camera in the picture and as the eye of the traffic at the same time. */
	void Film(const FVector& Eye, const FVector& At);
	class USunsetTraffic* Traffic = nullptr; class USunsetCrowd* Crowd = nullptr; const class USunsetCity* City = nullptr;
	static void GiveBody(ASunsetVehicle* V, const FTransform& T);
private:
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
};

/** Five minutes of town traffic: no touching, no red light runs, nobody stuck, counts and speeds. Run with -UseFixedTimeStep -FPS=30. */
UCLASS()
class USunsetTest_Traffic : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 360.f; }
private:
	struct FTrack { float Still = 0.f, Worst = 0.f, Close = 0.f; int32 Lane = -1; float Front = 0.f; bool bGone = false; };
	TMap<TWeakObjectPtr<ASunsetVehicle>, FTrack> Tracks;
	int32 Touches = 0, RedRuns = 0, StopRuns = 0, Samples = 0, MinCars = 999, MaxCars = 0, Passed_ = 0; double SumSpeed = 0, SumMs = 0, SumCrowdMs = 0; float WorstStill = 0.f, MaxDecel = 0.f; TSet<uint64> Touching; TSet<int32> LanesUsed; double T0 = 0;
	int32 CloseCars = 0, Empty = 0; int32 SignalChecks = 0, HardStops = 0, Moving = 0; double StandBy[16] = {}, SumMoving = 0;
};

/** The observer drives across town at 60 km/h and jumps once: cars and people stay in range and appear out of view. */
UCLASS()
class USunsetTest_TrafficMove : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 200.f; }
private:
	float Along = 0.f; int32 MinCars = 999, MaxCars = 0, MinPeople = 999, MaxPeople = 0, Frames = 0, Pops = 0, Born = 0; TArray<FVector> Way; TSet<TWeakObjectPtr<ASunsetVehicle>> Known; bool bJumped = false; float JumpAt = 0; FVector LowAt = FVector::ZeroVector, LowPeopleAt = FVector::ZeroVector;
};

/** Release, theft, a hit by a fast car, an obstacle in the lane, a siren, and the reusable driver. */
UCLASS()
class USunsetTest_TrafficReact : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 260.f; }
private:
	int32 Stage = 0; float At = 0.f, Best = 0.f; TWeakObjectPtr<ASunsetVehicle> Car, Other; int32 Lane = -1; float MinGap = 1e9f, S0 = 0.f; bool bHorn = false, bPassed = false, bWarned = false; int32 Before = 0; FVector From; bool bTold = false;
	TWeakObjectPtr<class ASunsetPerson> Who;
};

/** What all cars and people cost on the game thread: the same view with them and without. Run as "shot". */
UCLASS()
class USunsetTest_TrafficPerf : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 120.f; }
private:
	double Ms[5] = {}, Own[2][7] = {}; int32 ParkedLeft = 0; int32 N[5] = {}, Cars = 0, People = 0, Near = 0, Parked = 0;
};

/** Pictures from the street and from above. */
UCLASS()
class USunsetTest_TrafficShots : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 200.f; }
private:
	int32 Shots = 0; float Next = 0.f; bool bAimed = false; TWeakObjectPtr<ASunsetVehicle> Who;
};
