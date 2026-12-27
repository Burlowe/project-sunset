#pragma once
#include "CoreMinimal.h"
#include "Missions/SunsetPathDriver.h"
#include "QA/SunsetTest.h"
#include "MissionTests.generated.h"

class ASunsetCharacter;
class ASunsetVehicle;
class USunsetMissions;

/** Plays missions by itself: goes to each target, uses the same interact call as the key, fakes only police, punches and long drives. */
UCLASS(Abstract)
class USunsetMissionPlayer : public USunsetTest
{
	GENERATED_BODY()
protected:
	void NewGame(bool bContinue = false);
	/** Starts a mission the way a player does (at its ring) and works on it. True once it is completed. */
	bool PlayMission(FName Id, float Dt);
	/** One action for the current objective. */
	void Act(float Dt);
	bool UseSpot(float Radius = 260.f);
	void Go(const FVector& P);			// on foot
	void Drive(const FVector& P);		// with the car
	/** Everything of the save that must survive, as text. */
	FString Digest() const;
	USunsetMissions* M() const; ASunsetCharacter* C() const;
	float Wait = 0.f, Running = 0.f, StepTime = 0.f; int32 LastStep = -1, MoneyBefore = 0, Stuck = 0; bool bStarted = false; TArray<FString> Seen;
};

/** The missions from start to end, in story order: the first seven of the list, MissionsLate plays the rest. */
UCLASS()
class USunsetTest_Missions : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 290.f; }
	int32 Index = 0, Kinds = 9; TArray<FName> Order;
};
UCLASS()
class USunsetTest_MissionsLate : public USunsetTest_Missions
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
};

/** Failures: time runs out, the car takes too much damage, the player is knocked out. Each one goes back to its checkpoint. */
UCLASS()
class USunsetTest_MissionFail : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 240.f; }
	int32 Part = 0, Earlier = 0; float T = 0.f; TWeakObjectPtr<class ASunsetMissionPerson> Pulled;
};

/** Dealer, garage, clothes, food, club. */
UCLASS()
class USunsetTest_Shops : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override;
	int32 Part = 0;
};

/** First process: play, shop, save. Second process (MissionLoad): the same state comes back. */
UCLASS()
class USunsetTest_MissionSave : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 300.f; }
	int32 Index = 0;
};
UCLASS()
class USunsetTest_MissionLoad : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override;
};

/** Every place in missions.json: known, on the ground, and free of walls. Run it again when the real city is there. */
UCLASS()
class USunsetTest_MissionPlaces : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Step(float DeltaTime, float Time) override;
};

/** The rivals drive the cup alone: how long they need and whether they get stuck. Needs real car physics. */
UCLASS()
class USunsetTest_MissionRace : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 290.f; }
	struct FRec { TWeakObjectPtr<ASunsetVehicle> Car; FVector Old; float Metres = 0.f, Slow = 0.f, Top = 0.f; };
	TArray<FRec> Cars; float RaceTime = 0.f; bool bStartedRace = false; float Said = 0.f;
};

/** Played with the real keys and real physics, no teleport inside a mission: walk to the car, F, drive the GPS route, F, walk, E.
 *  First "Eve Dönüş", then "Narin Yolcu", which must be possible for a careful driver in the given time. */
UCLASS()
class USunsetTest_MissionDrive : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 290.f; }
	void Play(float Dt);
	int32 Part = 0; float Press = 0.f, StuckFor = 0.f, WorstComfort = 1.f, LeastTime = 999.f, Fastest = 0.f, StepAge = 0.f; int32 AtStep = -1; FSunsetTrack Track; FSunsetPathDriver Pilot; FVector Goal = FVector::ZeroVector;
};

/** The player stands across a street, bumper to bumper between two cars that wait for him: with the pedal down he gets out within a few seconds. */
UCLASS()
class USunsetTest_WedgedCar : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override { NewGame(); } virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 60.f; }
	int32 Part = 0; float T = 0.f; FVector From = FVector::ZeroVector; TWeakObjectPtr<ASunsetVehicle> Mine, Ahead, Behind;
};

/** Pictures: ring and column, mission giver, dialogue cameras, the race grid. Run with "shot". */
UCLASS()
class USunsetTest_MissionLook : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 180.f; }
	int32 Part = 0; float T = 0.f;
};

/** Pictures of the later missions: a passenger in his seat, the talk at the lighthouse, everybody on the pier. Run with "shot". */
UCLASS()
class USunsetTest_MissionLookLate : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 200.f; }
	/** Looks at a point from an offset with a camera of its own. */
	void Photo(const FVector& At, const FVector& From, float Fov = 50.f);
	UPROPERTY() TObjectPtr<class ACameraActor> Cam;
	int32 Part = 0; float T = 0.f;
};
