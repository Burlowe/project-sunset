#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Missions/SunsetPathDriver.h"
#include "QA/SunsetTest.h"
#include "MissionBot.generated.h"

class ASunsetCharacter;
class ASunsetPlayerController;
class ASunsetVehicle;
class USunsetMissions;

/** How this person plays: an average, somewhat clumsy one. */
struct FSunsetBotPerson
{
	float Reaction = 0.25f;								// seconds between what he sees and what his fingers do
	float TopKmh = 88.f, Corner = 6.f, Brake = 5.5f;	// normal driving: top speed, sideways and braking m/s2 he dares
	float LineError = 60.f, SpeedError = 0.13f;			// wanders so many cm beside his line, misjudges bends by this share
	float PunchGap = 0.40f, BlockShare = 0.18f, HeavyShare = 0.14f;
	float ReadShare = 0.5f;								// so many lines he hears to the end, the others he skips
};

enum class ESunsetBotDrive : uint8 { Normal, Smooth, Hurry, Flee, Race };

/**
 * Plays missions with nothing but keys and mouse: real key events go to the player controller (or to Slate while a menu is open), 0.25 s after
 * he saw a reason for them. He steers with A and D like everybody without a gamepad, reads the GPS line, the markers and the text of the objective.
 * Command line: -BotPlay=id,id  -BotTries=n  -BotSeed=n  -BotContinue (go on from the save)  -BotFail (fail once at every checkpoint)  -BotAnswer=1|2  -BotTop=km/h -BotCorner=m/s2
 * -BotChain: one life through the whole list, never a prepared profile; a mission that cannot be done ends it.  -BotFree=s: roams the town for so long after the last mission.
 * -BotSeconds=wall clock limit. The report of every try goes to the log as "[bot]" and to the test's notes.
 */
UCLASS()
class USunsetTest_BotMission : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float Dt, float Time) override;
	virtual float TimeLimit() const override { return 1e6f; }		// the wall clock decides, see WallLimit

protected:
	// --- what to play
	TArray<FName> List; int32 Tries = 1, Try = 0, Index = 0, Seed = 1, Answer = 0; bool bContinue = false, bFailAll = false, bTwoLegs = false, bChain = false; float WallLimit = 215.f; double WallStart = 0.;
	FSunsetBotPerson Who; FRandomStream Rng;
	virtual void Defaults() {}
	/** Profile and place as before this mission: only for repeated tries, a chain never calls it. */
	void Prepare(FName Id);
	void NextMission(bool bOk);
	void Summary();

	// --- hands: key events, later by the reaction time
	struct FMoment { float At = 0.f; TArray<FKey> Down; FVector2D Mouse = FVector2D::ZeroVector; };
	TArray<FMoment> Coming; TArray<FKey> Want, Held; FVector2D WantMouse = FVector2D::ZeroVector; TMap<FKey, float> TapUntil, TapNext; float Now = 0.f; double Sent = 0., Turned = 0., YawWas = 0.; float GaugeAge = 0.f; bool bStick = false; int32 Gauges = 0;
	void Hold(const FKey& K) { Want.AddUnique(K); }
	bool Tap(const FKey& K, float Gap = 0.6f);
	void Commit(float Dt);
	void ReleaseAll();
	void SendKey(const FKey& K, bool bDown);
	/** Turns the view towards a point with the mouse; returns how many degrees are missing. */
	float Look(const FVector& P, float Dt, float Rate = 420.f);

	// --- going places
	/** On foot along a way he can see. True when there. */
	bool Walk(const FVector& P, float Dt, float Near = 110.f, bool bRun = true);
	bool FindWay(const FVector& To);
	/** A* round what stands there, for his feet or for a car that leaves a yard. True if the end was reached. */
	bool Plan(const FVector& From, const FVector& To, float Cell, float Radius, const AActor* Self, TArray<FVector>& Out) const;
	bool GetIn(ASunsetVehicle* V, float Dt);
	/** Drives there; true when he stands at the end. */
	bool Drive(const FVector& P, ESunsetBotDrive Mode, float Dt, bool bStop = true);
	void Follow(float Dt, ESunsetBotDrive Mode, bool bStop);
	/** By car if it is far, on foot if it is near. bOut: he must stand there on his feet. */
	bool Go(const FVector& P, bool bOut, float Dt, float Near = 110.f, ESunsetBotDrive Mode = ESunsetBotDrive::Normal);
	ASunsetVehicle* FindRide() const;
	void NewRoute(const TArray<FVector>& Points, ESunsetBotDrive Mode, bool bStop);
	float Free(float Shift, float Range, float Speed) const;
	TArray<FVector> Way; int32 WayAt = 0; float WayAge = 99.f, FootStuck = 0.f, FootStuckAll = 0.f, HoldW = 0.f; FVector WayTo = FVector(1e9);
	FSunsetTrack Track; float Along = 0.f, Shift = 0.f, ShiftTo = 0.f, LookIn = 0.f, FreeNow = 1e5f, Wander = 0.f, Judge = 1.f, JudgeIn = 0.f, RouteAge = 0.f, SteerAcc = 0.f, GasAcc = 0.f, CarStuck = 0.f, Back = 0.f, BackSteer = 0.f, YawRate = 0.f, LastYaw = 0.f, Dizzy = 0.f, DizzyIn = 20.f; int32 SteerKey = 0, GasKey = 0, Backs = 0, WalkStep = -9;
	FVector RouteTo = FVector(1e9), StuckAt = FVector(1e9), FleeTo = FVector(1e9); float FleeAge = 99.f; TWeakObjectPtr<ASunsetVehicle> Ride; TArray<FVector> Trail; ESunsetBotDrive RouteMode = ESunsetBotDrive::Normal;

	// --- the game
	void Play(float Dt);
	void Fight(float Dt);
	void Flee(float Dt);
	void Tail(float Dt);
	void Race(float Dt);
	void Menu(float Dt);
	/** After the story: from place to place through the town, then the checks that the game is open again. */
	void Roam(float Dt); float FreeFor = 0.f, PlaceAge = 99.f, HourFrom = 0.f; FVector RoamTo = FVector::ZeroVector; int32 Trips = 0;
	/** What stands about from missions, who exists twice, and a clock that jumps back: said in the log. */
	void Audit(const TCHAR* When); float HourWas = -1.f; bool bRetried = false;
	/** -BotLeave=n: at step n he gives the mission up through the pause menu with the keyboard, then takes it again. */
	int32 LeaveAt = -1, LeavePart = 0, MenuKeys = 0; FName MenuPage; void LeaveByMenu(FName Page);
	/** Only when the run renders: a picture of what the player sees, at most one in Gap seconds. */
	void Picture(const TCHAR* Name, float Pause = 4.f); float PictureIn = 0.f, StepPicture = -1.f; int32 Pictures = 0; bool bRenders = false;
	void Listen();
	/** -BotChase=strix:2,meridian:3 : only the pursuit, again and again: a car at Depo 9, the stars, and off. */
	void Chase(float Dt); void StartChase(); TArray<TPair<FName, int32>> Hunts; int32 Hunt = -1; float HuntAge = 0.f, SeenFor = 0.f, GapSum = 0.f, Speeds = 0.f; int32 GapN = 0; TWeakObjectPtr<ASunsetVehicle> HuntCar; TMap<FString, FIntPoint> HuntSum;
	float LineSeen = 0.f, LineWait = 1.f, PunchIn = 0.f, BlockFor = 0.f, StepAge = 0.f, Idle = 0.f, Tell = 0.f, FailIn = -1.f, MenuAge = 0.f; int32 LastStep = -2; FString LastLine; FName LastMission; TSet<int32> FailedAt;

	// --- the report
	struct FTry { FName Id; int32 Number = 0; bool bDone = false; float Seconds = 0.f, LeastTime = 1e4f, LeastHealth = 1.f, LeastMeter = 1.f, CarHealth = 1.f; int32 Fails = 0, Crashes = 0, Stars = 0, Busted = 0, Died = 0, StuckCar = 0, StuckFoot = 0; FString Why; };
	TArray<FTry> Report; FTry T; float TryAge = 0.f; bool bInTry = false, bBegun = false; float FreeAge = 0.f;
	void Say(const FString& S) const;
	ASunsetCharacter* C() const; ASunsetPlayerController* PC() const; USunsetMissions* M() const; FVector Pos() const;
};

/** The parts of the story, each short enough for one process; they can run side by side. A chain through all of them: run them one after the other with -BotContinue. */
UCLASS() class USunsetTest_BotStory1 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("eve_donus"), TEXT("dort_paket") }; } };
UCLASS() class USunsetTest_BotStory2 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("taksimetre") }; } };
UCLASS() class USunsetTest_BotStory3 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("kirmizi_iz") }; } };
UCLASS() class USunsetTest_BotStory4 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("gun_batimi_kupasi") }; } };
UCLASS() class USunsetTest_BotStory5 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("golge"), TEXT("narin_yolcu") }; } };
UCLASS() class USunsetTest_BotStory6 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("son_isik") }; } };
UCLASS() class USunsetTest_BotSide : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("sisedeki_mesajlar"), TEXT("kurye_turu") }; } };
UCLASS() class USunsetTest_BotSide2 : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override { List = { TEXT("taksi_vardiyasi"), TEXT("gece_yarisi") }; } };
/** How hard the escapes of the missions are, without the missions around them. */
UCLASS() class USunsetTest_BotChase : public USunsetTest_BotMission { GENERATED_BODY() protected: virtual void Defaults() override; };
