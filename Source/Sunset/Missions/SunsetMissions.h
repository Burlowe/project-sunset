#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/SunsetTypes.h"
#include "Missions/SunsetMissionData.h"
#include "SunsetMissions.generated.h"

class ASunsetMissionPerson;
class ASunsetMissionSpot;
class ASunsetVehicle;
class FSunsetObjective;

UENUM()
enum class ESunsetMissionState : uint8 { Locked, Available, Active, Done };

/** Free roaming, a mission is running, or it failed and waits for Retry() or GiveUp(). */
UENUM()
enum class ESunsetMissionPhase : uint8 { Free, Running, Failed };

UENUM()
enum class ESunsetMarker : uint8 { Mission, SideJob, Target, Race, Shop, Car, Enemy };

/** One row of the mission list, for the pause menu and the map. */
struct FSunsetMissionInfo
{
	FName Id;
	FText Title, Giver, Summary;		// Turkish
	ESunsetMissionState State = ESunsetMissionState::Locked;
	bool bStory = true;					// false: side job
	bool bRepeatable = false;
	int32 Reward = 0;
	FVector Start = FVector::ZeroVector;
	float BestSeconds = 0.f;			// 0: none yet
};

/** Anything the minimap should show: mission starts, targets, shops, mission cars, enemies. */
struct FSunsetMapMarker { FVector Pos = FVector::ZeroVector; ESunsetMarker Kind = ESunsetMarker::Target; FText Label; bool bMain = false; };

/** A bar on the HUD while an objective needs one (car damage, a passenger's stomach, suspicion). */
struct FSunsetMeter { FText Label; float Value = 1.f; bool bHighIsGood = true; };

/** Rows: extra lines for the card, without money and time: {"Derece", "1."}, {"Yeni araç", "Lumo Pico"}. */
struct FSunsetMissionResult { FName Id; FText Title; int32 Money = 0; float Seconds = 0.f; bool bNewBest = false; TArray<TPair<FText, FText>> Rows; };

/** A phone message or a call that came in. Newest last. */
struct FSunsetMessage { FText From, Text; FName Mission; float Hour = 0.f; };

DECLARE_MULTICAST_DELEGATE_OneParam(FSunsetMissionResultSignature, const FSunsetMissionResult&);
DECLARE_MULTICAST_DELEGATE_OneParam(FSunsetMessageSignature, const FSunsetMessage&);
DECLARE_MULTICAST_DELEGATE(FSunsetMissionSimpleSignature);

/** Missions and objectives. Data: Content/Data/missions.json. Shops live in SunsetShops.h. Owner: Missions folder. */
UCLASS()
class SUNSET_API USunsetMissions : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetMissions* Get(const UObject* WorldContext);
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetMissions, STATGROUP_Tickables); }

	// --- for everyone
	virtual bool StartMission(FName Id);
	virtual void FailMission(const FText& Why);
	virtual FName GetActive() const { return Active; }
	/** One line for the HUD, Turkish. Empty when free roaming. */
	virtual FText GetObjectiveText() const;
	/** Seconds left, or -1 without a time limit. */
	virtual float GetTimeLeft() const;
	/** Where the marker and the GPS line go. */
	virtual bool GetTarget(FVector& Out) const;

	// --- for the HUD, the map and the menus
	ESunsetMissionPhase GetPhase() const { return Phase; }
	FText GetActiveTitle() const;
	/** Every place of the current objective; the first is the main one. */
	TArray<FVector> GetTargets() const;
	/** Driving route from the player to the main target, refreshed about once a second. Empty when the target is near or there is none. */
	const TArray<FVector>& GetRoute() const { return Route; }
	bool GetMeter(FSunsetMeter& Out) const;
	/** Extra small rows beside the objective, already Turkish: {"Sıra", "2 / 4"}, {"Taksimetre", "$34"}. */
	TArray<TPair<FText, FText>> GetRows() const;
	/** A race has a course of its own; the shortest legal way to the next gate may lead round a block. */
	bool GetWay(TArray<FVector>& Out) const;
	/** Big number in the middle before a race, 3..1; 0 for "go" during the first second, -1 otherwise. */
	int32 GetCountdown() const;
	/** A choice is open when this is not empty. Keys 1..3 choose too, so a HUD that only draws the list is enough. */
	TArray<FText> GetChoices() const;
	void Choose(int32 Index);

	TArray<FSunsetMissionInfo> GetMissionList() const;
	TArray<FSunsetMapMarker> GetMapMarkers() const;
	const TArray<FSunsetMessage>& GetMessages() const { return Messages; }

	/** After a failure: the reason, and what can be done. */
	FText GetFailReason() const { return FailReason; }
	/** False while the player lies in hospital or sits at the police station. */
	bool CanRetry() const;
	void Retry();
	void GiveUp();
	/** Leaves a running mission without a failure screen. */
	void Abort() { GiveUp(); }
	/** Set by the HUD if it shows its own failure screen with buttons. Otherwise the mission retries by itself after a few seconds. */
	bool bFailScreenHandled = false;
	/** A conversation is shown with its own cameras: the HUD should leave only the subtitles. */
	bool bDialogueCamera = false;

	FSunsetMissionResultSignature OnResult;		// a mission was completed: show the card
	FSunsetMessageSignature OnMessage;			// a message or a call came in
	FSunsetMissionSimpleSignature OnObjective;	// the objective changed
	FSunsetMissionSimpleSignature OnFailed;		// see GetFailReason
	FSunsetMissionSimpleSignature OnChoice;		// GetChoices changed

	/** Missions run once the game was started from the menu. Tests switch them on by hand. */
	void SetLive(bool bOn) { bForceLive = bOn; }
	bool IsLive() const;
	FName GetObjectiveType() const;				// "goto", "talk", ... for tests
	int32 GetStep() const { return Step; }

	// --- for the objectives (Missions folder only)
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

	FSunsetObjective* GetObjective() const { return Objective.Get(); }
	ASunsetVehicle* Car(FName Key) const;
	ASunsetMissionPerson* Person(FName Key) const;
	ASunsetVehicle* SpawnCar(FName Key, const FSunsetPlace* At = nullptr);
	ASunsetMissionPerson* SpawnPerson(FName Key, const FSunsetPlace* At = nullptr);
	FText PersonName(FName Key) const;
	/** Who of the mission's people has this name on the subtitle, or null: then it is the player or a voice on the phone. */
	ASunsetMissionPerson* Speaker(const FText& Who) const;
	const FSunsetJson& GetData() const { return Root; }
	void RemoveCar(FName Key);
	void RemovePerson(FName Key);
	/** Also knows "car:<key>" and "person:<key>". */
	FSunsetPlace Place(const FString& Spec) const;
	void Say(const TArray<FSunsetLine>& Lines, bool bReplace = false);
	bool IsTalking() const { return Lines.Num() > 0 || LineLeft > 0.f; }
	/** The line on screen now, or null. */
	const FSunsetLine* CurrentLine() const { return LineLeft > 0.f ? &Line : nullptr; }
	void SkipLine();
	void Act(const FSunsetJson& Do);
	/** Money the mission earned on the way (fares, bonuses); paid at once, shown on the result card. */
	void Earn(int32 Amount, const FText& Reason);
	/** Not needed any more, but he may be in view: goes when the player is away. */
	void LeaveBehind(AActor* A) { if (A) Leftovers.Add({TEXT("extra"), A}); }
	void ResultRow(const FText& Name, const FText& Value) { ExtraRows.Add({Name, Value}); }
	void AddTime(float Seconds) { if (TimeLeft >= 0.f) TimeLeft = FMath::Max(0.f, TimeLeft + Seconds); }
	float GetComfort() const { return Comfort; }
	/** Something inside a long step is done for good (a taxi fare): a second try goes on after it, and its money stays. */
	void KeepProgress(int32 Done) { Progress = Done; ProgressStep = Step; Checkpoint.Earned = Earned; }
	int32 GetProgress() const { return Progress; }
	int32 GetEarned() const { return Earned; }
	/** 0 at the first try of a checkpoint, 1 after four failures there: clocks, rivals, fists and the police give way a little, without a word about it. */
	float Mercy() const { return FMath::Clamp(FailsInRow * 0.25f, 0.f, 1.f); }
	/** A passenger who feels every bump. Label empty: off. */
	void SetComfort(const FText& Label, float Sensitivity = 1.f);
	float MissionSeconds = 0.f;
	TSet<FName> Flags;							// set by choices, read by steps with "if" and "unless"

private:
	struct FDef
	{
		FName Id; FText Title, Giver, Summary; bool bStory = true, bRepeat = false; int32 Reward = 0;
		TArray<FName> Requires; FSunsetJson Json; TArray<FSunsetJson> Steps;
	};
	struct FCarShot { FSunsetPlace At; float Health = 1.f; };
	struct FCheckpoint
	{
		int32 Step = 0; FSunsetPlace Player; FName InCar, OwnCar; FLinearColor OwnPaint; TMap<FName, FCarShot> Cars; TMap<FName, FSunsetPlace> People; TMap<FName, TPair<FName, int32>> Riders;
		TSet<FName> Flags; float Hour = 0.f, TimeLeft = -1.f, Comfort = 1.f, KeepMin = 0.f, HourEnd = -1.f; FName Keep; FText KeepLabel; bool bNoPolice = false; int32 Earned = 0;
	};
	void Load();
	const FDef* Find(FName Id) const { return Defs.FindByPredicate([Id](const FDef& D) { return D.Id == Id; }); }
	ESunsetMissionState StateOf(const FDef& D) const;
	void BeginStep(int32 Index, bool bFromCheckpoint = false);
	void NextStep();
	void Complete();
	void EndMission();
	void TakeCheckpoint();
	void RefreshStarts();
	void TickLines(float Dt);
	FText KeyHint; float KeyHintIn = 0.f; int32 KeyHintLeft = 0;		// the keys of the first mission, shown again
	void TickRules(float Dt);
	void TickCalls(float Dt);
	void TickStomach(float Dt, const ASunsetVehicle& V, float Lost);
	bool PassengerNoise(FName Sound);
	void Reset();
	void Listen();
	/** The same person still stands there from the last mission: take him over. Somewhere else: he goes, nobody exists twice. */
	ASunsetMissionPerson* Reuse(FName Key, const FVector& At);
	bool MayRemove(const AActor* A) const;
	void SetNoPolice(bool bOff);

	FSunsetJson Root; TArray<FDef> Defs;
	FName Active; int32 Step = INDEX_NONE;
	ESunsetMissionPhase Phase = ESunsetMissionPhase::Free;
	TSharedPtr<FSunsetObjective> Objective;
	FCheckpoint Checkpoint;
	TMap<FName, TWeakObjectPtr<ASunsetVehicle>> Cars;
	TMap<FName, TWeakObjectPtr<ASunsetMissionPerson>> People;
	TMap<FName, TWeakObjectPtr<ASunsetMissionSpot>> Starts;
	TMap<FName, TWeakObjectPtr<ASunsetMissionPerson>> Givers;
	bool bStartsDirty = true, bForceLive = false, bWaitRespawn = false, bNoPolice = false;

	TArray<FSunsetLine> Lines; FSunsetLine Line; float LineLeft = 0.f, LineGap = 0.f;
	TArray<FSunsetMessage> Messages;
	FName GuideTo; float CallDelay = 0.f;		// the free roaming GPS leads to this mission after its call
	TSet<int32> Said;							// steps whose lines he heard to the end: a second try does not repeat them
	TSet<FName> Refused;						// missions that start by themselves do so once

	int32 Progress = 0, ProgressStep = INDEX_NONE; float TimeLeft = -1.f, FailTime = 0.f, RouteAge = 0.f, OldDensity = 1.f, FarTime = 0.f;
	FText FailReason; int32 FailsInRow = 0;
	FName KeepCar; float KeepMin = 0.f; FText KeepLabel;
	float HourEnd = -1.f, HourWas = 0.f;		// the light of a scene: the clock slows down towards this hour and never passes it
	FText ComfortLabel; float Comfort = 1.f, ComfortSense = 1.f; FVector OldVelocity = FVector::ZeroVector, SmoothAccel = FVector::ZeroVector;
	float BendLoss = 0.f, HardBrake = 0.f, NoiseAge = 99.f, SickAge = 99.f; bool bCounted = false;		// Benny's noises, see TickStomach
	int32 Earned = 0; TArray<TPair<FText, FText>> ExtraRows;
	TArray<FVector> Route;
	TWeakObjectPtr<class USunsetSave> SeenSave;
	TArray<TPair<FName, TWeakObjectPtr<AActor>>> Leftovers;	// cars and people of finished missions, removed when far away
	TWeakObjectPtr<ASunsetVehicle> LastRide;	// the leftover car he still uses: it waits for him
};
