#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SunsetProfile.generated.h"

USTRUCT()
struct FSunsetOwnedVehicle
{
	GENERATED_BODY()
	UPROPERTY() FName Model;
	UPROPERTY() FLinearColor Paint = FLinearColor::White;
	UPROPERTY() float Health = 1.f;		// 0..1
	bool operator==(const FSunsetOwnedVehicle& O) const { return Model == O.Model; }
};

/** Everything a save game holds. Add fields at the end; old saves then still load. */
UCLASS()
class SUNSET_API USunsetSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() int32 Version = 1;
	UPROPERTY() FDateTime SavedAt;
	UPROPERTY() int32 Money = 250;
	UPROPERTY() TArray<FSunsetOwnedVehicle> Vehicles;
	UPROPERTY() TArray<FName> CompletedMissions;
	UPROPERTY() TArray<FName> Unlocks;			// outfits, shops, cars on sale
	UPROPERTY() FName Outfit;
	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() bool bHasLocation = false;
	UPROPERTY() float Hour = 17.2f;
	UPROPERTY() float PlaySeconds = 0.f;
	UPROPERTY() TMap<FName, float> Stats;		// distance driven, missions, busted count, ...
};

/** The player's progress. Lives in the game instance, so it survives level changes. The only place that writes saves. */
UCLASS()
class SUNSET_API USunsetProfile : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	static USunsetProfile* Get(const UObject* WorldContext);
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UPROPERTY() TObjectPtr<USunsetSave> Data;

	bool HasSave() const;
	void NewGame();
	bool Load();
	/** Collects the player's place and the hour, then writes the slot. */
	bool Save();

	int32 GetMoney() const { return Data ? Data->Money : 0; }
	/** Positive or negative; never goes below zero. Broadcasts OnMoneyChanged. */
	void AddMoney(int32 Delta, const FText& Reason = FText());
	bool Spend(int32 Price, const FText& Reason = FText());
	void AddStat(FName Stat, float Delta);
	bool IsUnlocked(FName Id) const { return Data && Data->Unlocks.Contains(Id); }
	void Unlock(FName Id) { if (Data) Data->Unlocks.AddUnique(Id); }
	bool IsMissionDone(FName Id) const { return Data && Data->CompletedMissions.Contains(Id); }

	/** Automatic tests use their own slot, so they can never touch the player's save. */
	FString Slot = TEXT("SantaVela");
};
