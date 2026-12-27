#pragma once
#include "CoreMinimal.h"
#include "SunsetUISettings.generated.h"

/** Options only the interface needs, saved beside USunsetSettings in GameUserSettings.ini. */
UCLASS(config = GameUserSettings)
class SUNSET_API USunsetUISettings : public UObject
{
	GENERATED_BODY()
public:
	static USunsetUISettings* Get() { return GetMutableDefault<USunsetUISettings>(); }
	UPROPERTY(config) int32 MotionBlur = 2;			// 0 off, 1 weak, 2 normal
	UPROPERTY(config) int32 SubtitleSize = 1;		// 0 small .. 2 large
	UPROPERTY(config) bool bMapTurns = true;		// the minimap turns with the camera
	UPROPERTY(config) int32 HudScale = 100;			// percent
	/** Pushes the values into the engine. */
	void Apply() const;
	void Save() { SaveConfig(); Apply(); }
};
