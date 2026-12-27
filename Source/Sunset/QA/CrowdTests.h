#pragma once
#include "CoreMinimal.h"
#include "QA/TrafficTests.h"
#include "CrowdTests.generated.h"

class ASunsetPerson;

/** Four minutes of pedestrians: on the pavement, over crossings only, at red they wait. Run with -UseFixedTimeStep -FPS=30. */
UCLASS()
class USunsetTest_Crowd : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 300.f; }
private:
	int32 Off = 0, Samples = 0, RedStarts = 0, Starts = 0, Overlaps = 0, Pairs = 0, Min = 999, Max = 0, Hits = 0; TMap<TWeakObjectPtr<ASunsetPerson>, int32> LastEdge; TMap<TWeakObjectPtr<ASunsetPerson>, float> Still; float WorstStill = 0; double SumMs = 0; TSet<int32> Told;
};

/** Panic, a punch, a car that hits somebody, a fight, falling and getting up. */
UCLASS()
class USunsetTest_CrowdReact : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 150.f; }
private:
	int32 Stage = 0, Crimes = 0, Killed = 0; float At = 0.f; FVector Where; TMap<TWeakObjectPtr<ASunsetPerson>, float> Before; TWeakObjectPtr<ASunsetPerson> A, B; TWeakObjectPtr<ASunsetVehicle> Car; bool bDown = false, bFought = false;
};

/** What missions use: named looks, walking, sitting, talking, cars. */
UCLASS()
class USunsetTest_Person : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 150.f; }
private:
	int32 Stage = 0; float At = 0.f; TWeakObjectPtr<ASunsetPerson> A, B; TWeakObjectPtr<ASunsetVehicle> Car;
};

/** Pictures of people at street level, poses and a crowd from above. */
UCLASS()
class USunsetTest_CrowdShots : public USunsetAiTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 240.f; }
private:
	int32 Shots = 0; float Next = 0.f; bool bAimed = false; TArray<TWeakObjectPtr<ASunsetPerson>> Row;
};
