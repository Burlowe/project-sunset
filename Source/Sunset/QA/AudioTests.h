#pragma once
#include "CoreMinimal.h"
#include "Audio/SunsetAudioBank.h"
#include "QA/SunsetTest.h"
#include "Vehicles/SunsetVehicle.h"
#include "AudioTests.generated.h"

/** A car without physics that says what the test wants it to say, so the sound tests do not depend on the driving model. */
UCLASS(NotPlaceable, Transient)
class ASunsetTestCar : public ASunsetVehicle
{
	GENERATED_BODY()
public:
	ASunsetTestCar();
	static ASunsetTestCar* Make(UWorld* World, FName Model, const FVector& Where, float Yaw);
	virtual void Tick(float) override {}
	virtual float GetSpeedKmh() const override { return Kmh; }
	virtual int32 GetGear() const override { return Gear; }
	virtual float GetRpm01() const override { return Rpm; }
	virtual float GetThrottle() const override { return Foot; }
	virtual float GetSkid01() const override { return Skid; }
	virtual bool IsHornOn() const override { return bHorn; }
	virtual bool IsSirenOn() const override { return bSiren; }
	virtual FVector GetVelocity() const override { return GetActorForwardVector() * (Kmh / 0.036f); }
	void Advance(float Dt) { SetActorLocation(GetActorLocation() + GetVelocity() * Dt); }
	/** Accelerates through the gears; Target km/h. */
	void DriveTo(float Target, float Dt);
	float Kmh = 0, Rpm = 0, Foot = 0, Skid = 0; int32 Gear = 1; bool bHorn = false, bSiren = false;
};

/** Every sound of the table exists, loads and has the right length, channels, sample rate and loop flag. Works with -nosound. */
UCLASS()
class USunsetTest_AudioAssets : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
};

/**
 * Listens in five situations in the town: street by day, beach, night, driving, rain. Checks which sounds play and records each one.
 * Tools/ue.sh test AudioPlaces /Game/Maps/Greybox -enablesound -DeterministicAudio -UseFixedTimeStep -FPS=30
 * Recordings: Saved/BouncedWavFiles/audio_<situation>.wav, measured by Tools/audio/listen.py.
 */
UCLASS()
class USunsetTest_AudioPlaces : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 240.f; }
private:
	void Enter(int32 Index);
	void Leave(int32 Index);
	void During(int32 Index, float T, float Dt);
	int32 Now = -1; float Since = 0.f; bool bRecording = false; TMap<FName, float> Heard; TMap<FName, int32> Before;
	UPROPERTY() TArray<TObjectPtr<ASunsetTestCar>> Cars;
};

/** Radio, pursuit music, ducking, engine crossfade, crash sizes and doubled requests. */
UCLASS()
class USunsetTest_AudioLogic : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 120.f; }
private:
	int32 Stage = 0; float At = 0.f; UPROPERTY() TObjectPtr<ASunsetTestCar> Car; float Loud0 = 0, Loud1 = 0; int32 Steps = 0; float WorstGap = 0.f, WorstRpm = 0.f, LastLoud = 0.f, Jump = 0.f; TMap<FName, int32> Count;
};

/**
 * Plays single sources at known distances with everything else silent and records each: does the loudness of the table arrive at the ear?
 * Recordings audio_level_<case>.wav; listen.py compares them with the table.
 */
UCLASS()
class USunsetTest_AudioLevels : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 150.f; }
private:
	int32 Case = -1; float Since = 0.f; bool bRecording = false; FVector Spot = FVector::ZeroVector;
	UPROPERTY() FSunsetLoop Loop; UPROPERTY() TObjectPtr<UAudioComponent> Plain;
};

/** Assets, Logic and Places one after the other in one run, because every start of the engine costs a turn in the queue. */
UCLASS()
class USunsetTest_Audio : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 420.f; }
private:
	UPROPERTY() TObjectPtr<USunsetTest> Part; int32 Index = 0; float Since = 0.f;
};

/**
 * The dearest moment: night, storm, nine cars with two sirens, pursuit. Rendered offline on the game thread, once with all of it and once in silence; the
 * difference is what the sound costs, whatever threads the engine would spread it over in a real run.
 */
UCLASS()
class USunsetTest_AudioCost : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
private:
	UPROPERTY() TArray<TObjectPtr<ASunsetTestCar>> Cars; double Cpu0 = 0, Wall0 = 0, Busy = 0; float Sum = 0, Worst = 0; int32 Frames = 0, Loops = 0;
};
