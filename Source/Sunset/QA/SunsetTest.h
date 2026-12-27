#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SunsetTest.generated.h"

/**
 * Automatic play tests. Run: Tools/ue.sh test <Name> [map]   (or "shot" to render and save pictures)
 * A test derives from USunsetTest, overrides Begin and Step, and calls Check(...) and Finish(). Its name is the class
 * name without "SunsetTest_": class USunsetTest_VehicleDrive runs as -SunsetTest=VehicleDrive. Put tests in Tests/<Area>Tests.cpp/.h.
 * The result goes to Saved/SunsetTests/<Name>.json and the log; the process exits with 0 only if every check passed.
 */
UCLASS(Abstract)
class SUNSET_API USunsetTest : public UObject
{
	GENERATED_BODY()
public:
	virtual void Begin() {}
	/** Called every frame. Time: seconds since Begin. */
	virtual void Step(float DeltaTime, float Time) {}
	virtual float TimeLimit() const { return 90.f; }
	virtual UWorld* GetWorld() const override { return World.Get(); }

	void Check(bool bOk, const FString& What);
	void Note(const FString& Key, const FString& Value);
	void Note(const FString& Key, double Value) { Note(Key, FString::Printf(TEXT("%.3f"), Value)); }
	/** Saves Saved/SunsetTests/<Test>_<Name>.png. Only in "shot" runs. */
	void Shot(const FString& Name);
	void Finish() { bDone = true; }

	TWeakObjectPtr<UWorld> World;
	bool bDone = false; int32 Failed = 0, Passed = 0;
	TArray<FString> Lines; TMap<FString, FString> Notes;
	FString TestName;
};

UCLASS()
class SUNSET_API USunsetTestRunner : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetTestRunner, STATGROUP_Tickables); }
	/** True when the process was started for a test: no main menu, no autosave. */
	static bool IsTestRun();
	/** A start option for tests, like -SunsetSkipMenu. Always false in a build made with --no-tests. */
	static bool Option(const TCHAR* Name);
	static bool Option(const TCHAR* NameAndEquals, FString& Value);
	virtual bool IsTickableWhenPaused() const override { return true; }		// a test may pause the game
private:
	UPROPERTY() TObjectPtr<USunsetTest> Test;
	float Time = -1.f; bool bWritten = false;
	void Write();
};

/** The simplest test: the map loads, the player stands, the city data is there. */
UCLASS()
class USunsetTest_Smoke : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
};
