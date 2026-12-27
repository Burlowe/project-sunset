#pragma once
#include "CoreMinimal.h"
#include "QA/HumanBot.h"
#include "FreePlayTests.generated.h"

/**
 * Free play the way a curious person does it, on /Game/Maps/SantaVela. All need -SunsetMenuStart (a real start of the game with the main menu, missions and police), except QaCrawl.
 * Logic runs: Tools/ue.sh test <Name> /Game/Maps/SantaVela -SunsetMenuStart -UseFixedTimeStep -FPS=60
 */

/** Main menu, new game, first minutes with real key events: does every key do what the hints say, does the way through the first mission work, save, back to the menu, continue at the same place. */
UCLASS() class USunsetTest_QaStart : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } void First(); void Second(); FVector A = FVector::ZeroVector; float N0 = 0.f; };

/** Every row of every settings page by keyboard: the value changes, the engine follows, the file on disk has it. Run it twice: the second process finds the values and puts the defaults back. */
UCLASS() class USunsetTest_QaSettings : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; FString Dump() const; TArray<FString> Before; int32 Same = 0; };

/** Many bodies walk at random all over the town with the player's own movement; lists every place where one cannot get out. */
UCLASS()
class USunsetTest_QaCrawl : public USunsetHuman
{
	GENERATED_BODY()
public:
	virtual void Story() override; virtual void Watch(float Dt) override; virtual float TimeLimit() const override { return 5000.f; }
	struct FWalker { TWeakObjectPtr<ASunsetCharacter> C; FVector Goal, Anchor, Yard; float GoalIn = 0.f, AnchorAge = 0.f, YardAge = 0.f, JumpIn = 1.f, Air = 0.f; int32 Goals = 0; bool bSprint = false; };
	TArray<FWalker> Crew; double Began = 0.; TArray<FString> Holes, Yards, Fell; int32 Rescues = 0, Falls = 0, Died = 0; double Metres = 0.; TSet<FIntPoint> Seen; bool bGo = false; void Seat(FWalker& W);
	/** Fills the ground around a place step by step (steps, drops, climbs up to 2 m). False if one gets further away than 28 m; else the closed area in m2. */
	bool Closed(const FVector& Feet, float& Area) const;
};

/** Takes cars from the traffic: steps to a car that stands or crawls, F, the driver flies out, drives off, gets out, next one. */
UCLASS() class USunsetTest_QaTheft : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; void Steal(int32 Round); virtual float TimeLimit() const override { return 400.f; } TWeakObjectPtr<ASunsetVehicle> Prey; TWeakObjectPtr<ASunsetPerson> Driver; int32 Got = 0, Tried = 0, Pressed = 0; float Since = 0.f; };

/** All cars of the catalog on real streets with traffic, a clumsy driver at the wheel. */
UCLASS(Abstract) class USunsetQaCars : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } virtual TArray<FName> Models() const { return {}; } UPROPERTY() TObjectPtr<ASunsetVehicle> Car; int32 Goals = 0; };
UCLASS() class USunsetTest_QaCarsA : public USunsetQaCars { GENERATED_BODY() public: virtual TArray<FName> Models() const override { return { "pico", "meridian", "strix" }; } };
UCLASS() class USunsetTest_QaCarsB : public USunsetQaCars { GENERATED_BODY() public: virtual TArray<FName> Models() const override { return { "ridgeback", "drover", "hauler" }; } };
UCLASS() class USunsetTest_QaCarsC : public USunsetQaCars { GENERATED_BODY() public: virtual TArray<FName> Models() const override { return { "taxi", "police" }; } };

/** On the roof, burning, into the sea, off the pier, falls from roofs: does he always get on with the game, and is he told what happens. */
UCLASS() class USunsetTest_QaAccidents : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } void Fall(float Metres); UPROPERTY() TObjectPtr<ASunsetVehicle> Car; float H0 = 1.f; };

/** Through the door of every walk-in building, round the room and out again; the counter, buying and leaving by keyboard. */
UCLASS() class USunsetTest_QaDoors : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } int32 Cash = 0; };

/** Buys a car at the dealer, drives it to Lola through the traffic, repairs and paints it there, leaves it somewhere and has it brought back; the same with a wreck. */
UCLASS() class USunsetTest_QaGarage : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } int32 Cash = 0; FLinearColor Old; void Ring(const TCHAR* Poi, bool bPlace); ASunsetVehicle* Own() const; };

/** Punches people, waits for the police, is arrested, comes back; is run over or beaten, wakes up at the hospital. */
UCLASS() class USunsetTest_QaFists : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } TWeakObjectPtr<ASunsetPerson> Prey; int32 Blows = 0, Down = 0, Ran = 0, Fought = 0; float BlowIn = 0.f; bool Hunt(float Dt); TMap<FString, int32> States; };

/** One full day and night, every weather, on foot and in the car. */
UCLASS() class USunsetTest_QaDay : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 420.f; } int32 K = 0; };

/** Half an hour (-QaMinutes=30) of anything that comes to his mind, with memory, actors and frame time at the start and the end. */
UCLASS()
class USunsetTest_QaLong : public USunsetHuman
{
	GENERATED_BODY()
public:
	virtual void Story() override; virtual float TimeLimit() const override { return 4000.f; }
	bool Live(float T, float Dt); int32 Mood = 0, Acts = 0; float MoodFor = 0.f, CensusIn = 0.f, HardStuck = 0.f, Worst = 0.f, PageFor = 0.f; FVector Last = FVector::ZeroVector; TMap<FString, int32> Done; TWeakObjectPtr<ASunsetVehicle> Prey; TArray<FString> Hangs;
};

/** Most of the bots above one after another in one process: one start of the game instead of nine. */
UCLASS(Abstract) class USunsetQaRound : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual TArray<UClass*> Bots() const { return {}; } virtual float TimeLimit() const override { return 6000.f; } UPROPERTY() TArray<TObjectPtr<USunsetHuman>> Parts; };
UCLASS() class USunsetTest_QaRoundA : public USunsetQaRound { GENERATED_BODY() public: virtual TArray<UClass*> Bots() const override { return { USunsetTest_QaSettings::StaticClass(), USunsetTest_QaDoors::StaticClass(), USunsetTest_QaGarage::StaticClass(), USunsetTest_QaAccidents::StaticClass() }; } };
UCLASS() class USunsetTest_QaRoundB : public USunsetQaRound { GENERATED_BODY() public: virtual TArray<UClass*> Bots() const override { return { USunsetTest_QaTheft::StaticClass(), USunsetTest_QaCarsB::StaticClass(), USunsetTest_QaCarsC::StaticClass(), USunsetTest_QaFists::StaticClass() }; } };

/** Gets into car after car and presses W: does every one of them drive off? Once a car stood for 70 s with the gas pressed; this looks for it and writes down the state of the car. */
UCLASS() class USunsetTest_QaGo : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 1500.f; } UPROPERTY() TObjectPtr<ASunsetVehicle> Car; int32 Dead = 0, Tried = 0; FVector From = FVector::ZeroVector; FString State() const; };

/** Pictures of the dealer's window over the sea with one part of the renderer switched off at a time: which one paints it magenta? Run with "shot". */
UCLASS() class USunsetTest_QaStage : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 260.f; } };

/** The sights everybody sees in the first minutes. Run with "shot". -QaSet=walk|car|sunset|night|chase */
UCLASS() class USunsetTest_QaLook : public USunsetHuman { GENERATED_BODY() public: virtual void Story() override; virtual float TimeLimit() const override { return 260.f; } void Photo(const TCHAR* Name) { const FString N = Name; Do([this, N] { Shot(N); }); Wait(0.12f); } UPROPERTY() TObjectPtr<ASunsetVehicle> Car; };
