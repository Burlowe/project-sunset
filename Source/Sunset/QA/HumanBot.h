#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Misc/OutputDevice.h"
#include "HAL/CriticalSection.h"
#include "QA/PlayerTests.h"
#include "HumanBot.generated.h"

class ASunsetHUD;
class ASunsetPerson;
class ASunsetVehicle;

/** Collects errors, ensures and warnings of the whole run, so that a flood in the log is a finding. */
class FSunsetLogWatch : public FOutputDevice
{
public:
	virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override;
	virtual bool CanBeUsedOnMultipleThreads() const override { return true; }
	virtual bool CanBeUsedOnAnyThread() const override { return true; }
	struct FRow { FString First; int32 Count = 0; bool bError = false; };
	TMap<FString, FRow> Rows; FCriticalSection Lock; int32 Errors = 0, Warnings = 0, Ensures = 0;
};

/**
 * Plays like an average, somewhat clumsy person: sees everything a quarter of a second late, turns the view with the mouse, presses whole keys (W A S D, never half a W),
 * overshoots a little, brakes late, does not mind every red light. Everything goes through ASunsetPlayerController::TestInput or through real key events of the window.
 * Fast runs: -UseFixedTimeStep -FPS=60. A real start of the game with missions: -SunsetMenuStart.
 */
UCLASS(Abstract)
class USunsetHuman : public USunsetPlayerTest
{
	GENERATED_BODY()
public:
	USunsetHuman() { bCity = true; }
	virtual void Begin() override;
	/** The plan of the test: Do, Wait, Until, Human... */
	virtual void Story() {}
	virtual void Watch(float Dt) override;
	virtual void Step(float Dt, float Time) override;
	virtual void BeginDestroy() override;
	virtual float TimeLimit() const override { return 240.f; }

protected:
	// --- eyes
	struct FSeen { float At = 0.f; FVector Pos = FVector::ZeroVector; float View = 0.f, Nose = 0.f, Kmh = 0.f; };
	TArray<FSeen> Memory; float Clock = 0.f; FRandomStream Rnd = FRandomStream(12); static constexpr float Reaction = 0.25f;
	/** What he knows now: the world of a quarter second ago. */
	const FSeen& Eyes() const;

	// --- feet
	/** Along the pavements if bPaved, else straight. */
	void Head(const FVector& Goal, bool bPaved = false, bool bSprint = false);
	/** Call every frame. True when he is there. */
	bool Walk(float Dt, float Within = 110.f);
	/** Turns the view towards a point; the return value is the remaining error in degrees. */
	float LookTowards(const FVector& P, float Dt, bool bPitch = false);
	TArray<FVector> Way; int32 WayAt = 0; bool bRunning = false; float NoWay = 0.f, Trick = 0.f; int32 Tricks = 0, TrickKind = 0; FVector NoWayFrom = FVector::ZeroVector; FVector2D MouseWish = FVector2D::ZeroVector;
	/** Places where he could not go on for a while: what, where. */
	TArray<FString> Trouble;

	// --- hands on the wheel
	struct FDrive { TArray<FVector> Route; int32 At = 0; float Want = 60.f, StuckFor = 0.f, BackFor = 0.f, Steer = 0.f, Side = 0.f, SideFor = 0.f, Patience = 0.f, Wander = 0.f, WanderIn = 0.f, SeenGap = 1e6f, GapAt = 0.f, LightIn = 0.f; int32 Backs = 0; bool bBrake = false, bLightMinds = false; FVector Goal = FVector::ZeroVector; FSeen Old; } Car_;
	struct FTrip { float Seconds = 0.f, Metres = 0.f, Standing = 0.f, Top = 0.f, Hardest = 0.f, Slide = 0.f, Air = 0.f; int32 Crashes = 0, Hard = 0, Stuck = 0, Flips = 0, People = 0; bool bFlipped = false; FString Say() const; } Trip;
	void SteerTo(const FVector& Goal, float Kmh);
	/** Call every frame. True when the car is there (it stops only if asked). */
	bool Drive(float Dt, float Within = 1200.f, bool bStop = false);
	/** A place somewhere on a road, that far away. */
	FVector RandomRoad(float MinM, float MaxM);

	// --- keyboard of the window: real key events, as Windows sends them
	bool Lost(const FKey& K, bool bDown); void KeyDown(const FKey& K); void KeyUp(const FKey& K); void Tap(const FKey& K) { KeyDown(K); KeyUp(K); }
	void Type(const FKey& K, float After = 0.35f) { Do([this, K] { Tap(K); }); WaitReal(After); }
	/** Waits also while the game is paused. */
	void WaitReal(float Seconds) { Wait(Seconds); }

	// --- plan helpers
	void Human(float Limit, const FString& What, TFunction<bool(float T, float Dt)> Done, bool bMust = true);
	void WalkThere(const FString& What, TFunction<FVector()> Where, float Limit, float Within = 110.f, bool bPaved = false, bool bSprint = false, bool bMust = true);
	/** Leaves the keyboard alone. */
	void HandsOff();
	void HoldSprint(bool bOn);
	/** Begins the game the way a player does: the main menu is open, Enter on "Yeni Oyun". Needs -SunsetMenuStart. */
	void StartFromMenu();
	/** The first mission begins by itself; a curious player leaves it. */
	void DropMission();
	ASunsetHUD* HUD() const;
	FName Page() const;
	FString Where() const;
	/** A line in the log with time and place. */
	void Tell(const FString& What) const;
	FString Around(const FVector& P, float Radius = 90.f) const;
	bool bDied = false, bBusted = false; int32 Deaths = 0, Arrests = 0, Crimes = 0, Warnings = 0; TArray<FString> Heard;
	TSharedPtr<FSunsetLogWatch> Log; void ReportLog();
	/** Memory in MB, actors, cars, people, game thread ms averaged over the last seconds. */
	FString Census() const; float FrameMs = 0.f; double LastReal = 0.;
	bool bPausedTick = false;
public:
	bool bPart = false;		// one of several bots of a round, stepped by it
};
