#pragma once
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "GameFramework/GameModeBase.h"
#include "SunsetGame.generated.h"

/** Player options, saved in GameUserSettings.ini style through its own config section. The settings menu edits these and calls Apply. */
UCLASS(config = GameUserSettings)
class SUNSET_API USunsetSettings : public UObject
{
	GENERATED_BODY()
public:
	static USunsetSettings* Get();
	UPROPERTY(config) float MasterVolume = 0.8f;
	UPROPERTY(config) float MusicVolume = 0.6f;
	UPROPERTY(config) float EffectsVolume = 0.9f;
	UPROPERTY(config) float AmbienceVolume = 0.8f;
	UPROPERTY(config) float MouseSensitivity = 1.0f;
	UPROPERTY(config) bool bInvertY = false;
	UPROPERTY(config) float FieldOfView = 85.f;
	UPROPERTY(config) int32 Quality = 3;			// 0 low .. 3 very high
	UPROPERTY(config) bool bSubtitles = true;
	UPROPERTY(config) bool bRadioOn = true;
	DECLARE_MULTICAST_DELEGATE(FSunsetSettingsChanged);
	FSunsetSettingsChanged& OnChanged() { return Changed; }
	/** Applies volumes and quality, saves the file and tells listeners. */
	void Apply();
private:
	FSunsetSettingsChanged Changed;
};

UCLASS()
class SUNSET_API USunsetGameInstance : public UGameInstance
{
	GENERATED_BODY()
public:
	virtual void Init() override;
	/** The main menu shows over the running city. Set once a game was started or continued. */
	bool bInGame = false;
	/** Start fresh or from the save: moves the player, sets the hour, tells the systems. */
	void StartGame(bool bContinue);
};

UCLASS()
class SUNSET_API ASunsetGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ASunsetGameMode();
	virtual void StartPlay() override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
	/** Fade out, move the player to the nearest place of that type ("hospital", "police"), heal him, fade in. */
	void RespawnPlayer(FName PoiType, float Delay, int32 Fee);
};
