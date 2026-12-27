#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/SunsetTypes.h"
#include "SunsetSky.generated.h"

class ASunsetSkyRig;
class ASunsetOcean;
class UMaterialParameterCollection;
class UMaterialParameterCollectionInstance;

/** What the weather does to the air. The five kinds live in one table in SunsetSky.cpp; changes blend between them. */
struct FSunsetAir
{
	float Cover = .3f, Density = 1.f, Type = .5f, Alto = .3f, Cirrus = .5f;	// clouds: share of sky, thickness, height of the heaps, high sheet, ice streaks
	float Sun = 1.f, Fog = 1.f, Haze = 1.f, Grey = 0.f;						// direct light, ground fog, dust and salt in the air, loss of colour
	float Rain = 0.f, Wind = .3f, Sea = 1.f, Bolts = 0.f, Exposure = 0.f;	// 0..1, 0..1, wave height factor, lightning per minute, EV change
};

/** Time of day and weather: the single truth for sun, lamps, wet streets, car headlights and ambience. Owner: World folder. */
UCLASS()
class SUNSET_API USunsetSky : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetSky* Get(const UObject* WorldContext);
	virtual void Tick(float DeltaTime) override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetSky, STATGROUP_Tickables); }

	/** 0..24. The sun rises at about 6.5 in the east and sets at about 19.5 over the ocean in the west. */
	float GetHour() const { return Hour; }
	void SetHour(float NewHour) { Hour = FMath::Fmod(NewHour + 24.f, 24.f); }
	/** Real minutes for a full day. */
	float DayMinutes = 36.f;
	bool bPaused = false;
	/** 0 by day, 1 in full night; eased over dusk and dawn. */
	float GetNight() const;
	bool LampsOn() const { return GetNight() > 0.35f || Wetness > 0.6f; }

	ESunsetWeather GetWeather() const { return Weather; }
	void SetWeather(ESunsetWeather W, float BlendSeconds = 20.f);
	/** 0 dry, 1 soaked. Follows the rain with a delay. */
	float GetWetness() const { return Wetness; }
	/** Skips the slow drying or soaking, for tests and mission starts. */
	void SetWetness(float W) { Wetness = FMath::Clamp(W, 0.f, 1.f); }
	float GetRain() const { return Rain; }
	/** 0 calm .. 1 storm, with gusts. */
	float GetWind() const { return Wind; }
	FVector GetWindDir() const { return WindDir; }
	/** Direction towards the sun and the moon. */
	FVector GetSunDir() const { return SunDir; }
	FVector GetMoonDir() const { return MoonDir; }
	const FSunsetAir& GetAir() const { return Air; }
	/** The weather changes by itself (mostly fine; fair skies are favoured around sunset). Off in tests. */
	bool bAutoWeather = true;

	/** Height of the sea surface with its waves, world cm. Works for any point; only means something over the sea or bay. */
	float GetWaterHeight(const FVector& P) const;
	/** Distance to the waterline in cm: positive over water, negative on land. */
	static float DistanceToShore(const FVector& P);

	/** Time for a day of the sun's path in degrees along its arc: 0 rises, 180 sets. */
	static float SunArc(float H);
	static FVector SunDirAt(float H);
	static FVector MoonDirAt(float H);

	DECLARE_MULTICAST_DELEGATE_TwoParams(FLightningSignature, const FVector& /*Where*/, float /*Seconds until the thunder is heard*/);
	FLightningSignature OnLightning;
	void Lightning(bool bNear = false);
	float GetLightning() const { return Flash; }

	UMaterialParameterCollectionInstance* GetParameters() const { return Mpc; }
	ASunsetSkyRig* GetRig() const { return Rig; }
	ASunsetOcean* GetOcean() const { return Ocean; }

protected:
	void ChooseWeather();
	void WriteParameters();
	void ApplyConsole();
	float Hour = 17.2f;
	ESunsetWeather Weather = ESunsetWeather::Clear;
	float Wetness = 0.f, Rain = 0.f, Wind = .3f, Gust = 0.f, WeatherHours = 3.f, BlendTime = 1.f, BlendLeft = 0.f, Flash = 0.f, FlashAge = 9.f, NextBolt = 5.f, LastConsoleHour = -1.f;
	FSunsetAir Air, AirFrom, AirTo;
	FVector WindDir = FVector(.30, .95, 0).GetSafeNormal(), SunDir = FVector::UpVector, MoonDir = FVector::UpVector;
	FVector CloudOffset = FVector::ZeroVector, RainFall = FVector(0, 0, -8.6), RainDrift = FVector::ZeroVector;
	float WindTravel = 0.f;
	FString LastConsoleWeather;
	FRandomStream Random;
	struct FThunder { FVector Where; float Left; float Volume; };
	TArray<FThunder> Thunders;
	UPROPERTY() TObjectPtr<UMaterialParameterCollectionInstance> Mpc;
	UPROPERTY() TObjectPtr<ASunsetSkyRig> Rig;
	UPROPERTY() TObjectPtr<ASunsetOcean> Ocean;
};
