#pragma once
#include "CoreMinimal.h"
#include "QA/SunsetTest.h"
#include "WorldTests.generated.h"

/** Shared by the world tests: a free camera, a beach in the grey city, hours and weather set at once. */
UCLASS(Abstract)
class USunsetWorldTest : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual float TimeLimit() const override { return 420.f; }
protected:
	void Prepare();
	/** Eye and target in metres. */
	void Look(const FVector& EyeM, const FVector& AtM, float Fov = 75.f);
	class USunsetSky* Sky() const;
	UPROPERTY() TObjectPtr<class ACameraActor> Eye;
};

/** Numbers without a GPU: sun path, night curve, weather blends, wetness, waves, lamps at dusk, roof map, cost on the game thread. */
UCLASS()
class USunsetTest_World : public USunsetWorldTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
private:
	int32 Phase = 0; float Since = 0.f, FirstLit = -1.f, MaxWave = -1e9f, MinWave = 1e9f; double Cost = 0; int32 Frames = 0;
};

/** Pictures of the day. Options: -Shots=dawn,noon,... picks some, without it all are taken; -Looks=a.txt,b.txt takes them once more for each look file (ASunsetSkyRig::TryLook). */
UCLASS()
class USunsetTest_WorldLook : public USunsetWorldTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
private:
	int32 At = -1, LookAt = -1; float Left = 0.f; bool bTaken = false; TArray<int32> Wanted; TArray<FString> Looks;
	UPROPERTY() TArray<TObjectPtr<class AStaticMeshActor>> Buoys;
	void Next();
};

/** Frame cost at 1440p in six scenes, written with the csv profiler (Saved/Profiling/CSV/world_*.csv). Tools/worldfx/cost.py prints the parts. */
UCLASS()
class USunsetTest_WorldCost : public USunsetWorldTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
private:
	void Next();
	int32 At = -1, Frames = 0; float Left = 0.f; double Start = 0; bool bRunning = false;
};
