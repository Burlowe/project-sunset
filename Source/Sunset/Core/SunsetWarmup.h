#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SunsetWarmup.generated.h"

/**
 * A curtain over the first seconds of the game. The very first start on a PC compiles a few thousand graphics pipelines; until they are done meshes are missing
 * or pop in and frames take 40 to 300 ms. The curtain stays until nothing is left to compile and the picture has run smoothly for a moment, at most MaxSeconds (a slow PC must not wait for ever).
 * The first start needs about 6 to 10 s, later starts 2 to 3 s. Keys and mouse buttons are ignored until the menu shows through.
 */
UCLASS()
class SUNSET_API USunsetWarmup : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetWarmup, STATGROUP_Tickables); }
	virtual bool IsTickable() const override { return Curtain.IsValid(); }
	virtual bool IsTickableWhenPaused() const override { return true; }
	bool IsActive() const { return Curtain.IsValid(); }
	/** Keys and mouse buttons still go nowhere. */
	bool EatsKeys() const { return Eater.IsValid(); }
	float GetAlpha() const { return Alpha; }
	static constexpr float MaxSeconds = 20.f;
	static constexpr float Quiet = 1.2f;
	static constexpr float Fade = .7f;
	static constexpr float Seen = .7f;			// less curtain than this: the menu can be read
	static constexpr float SmoothMs = 45.f;		// a frame longer than SmoothMs counts as busy
private:
	void Lift(); void GiveKeys();
	TSharedPtr<class SWidget> Curtain; TSharedPtr<class IInputProcessor> Eater; double Start = 0, LastBusy = 0, LastTick = 0, FadeFrom = -1; int32 Peak = 0; float Shown = 0.f, Alpha = 1.f;
};
