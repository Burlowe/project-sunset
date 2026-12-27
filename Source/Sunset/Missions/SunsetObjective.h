#pragma once
#include "CoreMinimal.h"
#include "Missions/SunsetMissions.h"

class ASunsetCharacter;
class ASunsetMarker;
class ASunsetMissionSpot;

/** One step of a mission. The type in missions.json picks the class (see FSunsetObjective::Make). */
class FSunsetObjective
{
public:
	enum class EState : uint8 { Running, Done, Failed };
	static TSharedPtr<FSunsetObjective> Make(USunsetMissions* M, const FSunsetJson& Def);
	virtual ~FSunsetObjective() {}
	virtual void Begin() {}
	virtual void Tick(float Dt) {}
	/** Always called: after success, failure and when the player gives up. */
	virtual void End();
	virtual FText Text() const { return Def.Text(TEXT("text")); }
	virtual void Targets(TArray<FVector>& Out) const {}
	virtual bool Meter(FSunsetMeter& Out) const { return false; }
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const {}
	virtual void Markers(TArray<FSunsetMapMarker>& Out) const {}
	virtual int32 Countdown() const { return -1; }
	/** A line for the map that is not simply the way to the target. */
	virtual bool Way(TArray<FVector>& Out) const { return false; }
	virtual TArray<FText> Choices() const { return {}; }
	virtual void Choose(int32 Index) {}

	EState State = EState::Running; FText Why;
	FSunsetJson Def;

protected:
	void Done() { if (State == EState::Running) State = EState::Done; }
	void Fail(const FText& InWhy) { if (State == EState::Running) { State = EState::Failed; Why = InWhy; } }
	ASunsetCharacter* Player() const;
	FVector PlayerPos() const;
	/** The mission's car that this step needs, or null when any will do. */
	ASunsetVehicle* NeedCar() const { return M->Car(Def.Name(TEXT("car"))); }
	bool InNeedCar() const;
	ASunsetMarker* AddMarker(const FVector& P, ESunsetMarker Kind, float Radius, bool bColumn = true);
	ASunsetMissionSpot* AddSpot(const FVector& P, const FText& Text, ESunsetMarker Kind, float Radius, bool bColumn, TFunction<void(APawn*)> Use);
	USunsetMissions* M = nullptr;
	TArray<TWeakObjectPtr<AActor>> Mine;	// markers and spots: removed in End
	TArray<TWeakObjectPtr<AActor>> Extras;	// people and cars: they stay where they are until the player is away
};

TSharedPtr<FSunsetObjective> MakeSunsetTaxi();
TSharedPtr<FSunsetObjective> MakeSunsetRace();
TSharedPtr<FSunsetObjective> MakeSunsetFollow();
