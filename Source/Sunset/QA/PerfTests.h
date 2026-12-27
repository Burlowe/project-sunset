#pragma once
#include "CoreMinimal.h"
#include "Missions/SunsetPathDriver.h"
#include "QA/SunsetTest.h"
#include "PerfTests.generated.h"

/**
 * Speed measurements. The steps come from a text file: -PerfPlan=<path> (default Tools/perf/plans/default.txt), the result goes to Saved/perf/<-PerfTag=>.json,
 * one CSV per run to Saved/perf/csv/<tag>_<label>.csv. Start it with Tools/perf/run.sh, which stays inside one turn of the queue.
 *   quality 2                      0 Dusuk .. 3 Cok yuksek
 *   cvar NAME VALUE                stays set
 *   cmd WORDS...                   console command
 *   scene coast|downtown|beach|neon|homes [traffic and crowd density]
 *   ready SECONDS                  waits until pipelines are compiled and textures are in, at most that long, and writes down the time
 *   run LABEL SECONDS [cvar=value ...]    settles, measures, takes a picture if "pictures 1", then puts the cvars back
 *   drive LABEL KMH [LIMIT SECONDS]       the fixed route through the whole town with the player in a car
 *   mesh PATTERN shadow=0|1 cull=METRES wpo=METRES hide=0|1 indirect=0|1    tries a flag on all meshes of the level with that name
 *   pictures 0|1, shot NAME, wait SECONDS, count
 */
UCLASS()
class USunsetTest_Perf : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override;

private:
	struct FSample { float Frame, Game, Render, Rhi, Gpu; };
	struct FHitch { float At, Frame, Game, Render, Rhi, Gpu; int32 Pso; FVector Where; };
	void NextStep();
	void SetScene(const FString& Name, float Density);
	bool StartDrive(float Kmh);
	void MoveCar(float Dt);
	void StartRecord(const FString& Label);
	void EndRecord();
	void Restore();
	void Command(const FString& C) const;
	void SetVar(const FString& Name, const FString& Value, bool bRemember);
	void SetMeshes(const TArray<FString>& W);
	void Save() const;

	TArray<TArray<FString>> Plan; int32 At = -1; double Until = 0, StepStart = 0, RecordFrom = 0, RecordStart = 0; float RecordFor = 0; int32 Phase = 0;
	bool bPictures = false, bRecording = false, bCsv = true; FString Tag, Scene, Label; float Density = 1.f;
	TArray<FSample> Samples; TArray<FHitch> Hitches; TArray<TPair<FString, FString>> Old; FString Runs, Events;
	FSunsetTrack Track; float Along = 0.f, Speed = 0.f, TopSpeed = 0.f; double DriveLimit = 0; FRotator Nose = FRotator::ZeroRotator; int32 LastPso = 0; double LastFrame = 0;
	TWeakObjectPtr<class ASunsetVehicle> Car;
};
