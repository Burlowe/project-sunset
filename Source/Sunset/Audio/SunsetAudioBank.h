#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "SunsetAudioBank.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;
class USoundConcurrency;
class USoundSubmix;

enum class ESunsetBus : uint8 { Music, Effects, Ambience, Ui, Num };

/** One row of Content/Data/sounds.json (written by Tools/audio/make.py): a sound with its variants and its place in the mix. */
USTRUCT()
struct FSunsetSound
{
	GENERATED_BODY()
	FName Name;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> Waves;	// empty until loaded, or when the asset is missing
	TArray<FString> Files;
	TArray<float> Gain, Seconds;
	UPROPERTY() TObjectPtr<USoundAttenuation> Falloff;	// null: not placed in the world
	UPROPERTY() TObjectPtr<USoundConcurrency> Group;
	ESunsetBus Bus = ESunsetBus::Effects;
	bool bLoop = false, bStereo = false;
	float Pitch = 0.f, Vol = 0.f;						// random spread, semitones and dB
	float Rpm = 0.f, Reach = 0.f;						// Reach: cm, 0 for sounds without a place
	FVector4f Room = FVector4f(0, 0, 0, 0);				// inner radius, reach, reverb send near and far
	FText Title;
	int32 Last = INDEX_NONE;
	bool Has() const { return Waves.Num() > 0; }
	float Length() const { return Seconds.Num() ? Seconds[0] : 0.f; }
};

struct FSunsetStation { FName Id; FText Name; TArray<FName> Tracks; };

/** The sound library: reads the table, loads the waves in the background, owns falloffs, voice limits and the mixer. */
UCLASS()
class SUNSET_API USunsetAudioBank : public UObject
{
	GENERATED_BODY()
public:
	void Load(UWorld* World);
	/** Resolves other names for the same sound ("car_door") and unknown ground types ("step_marble"). Null and one log line if there is none. */
	FSunsetSound* Find(FName Name);
	/** Never the same variant twice in a row. */
	int32 Pick(FSunsetSound& S) const;
	bool IsReady() const { return bReady; }
	int32 NumMissing() const { return Missing; }
	const TMap<FName, int32>& All() const { return Index; }

	UPROPERTY() TArray<FSunsetSound> Sounds;
	TArray<FSunsetStation> Stations;

	// --- mixer: Master (limiter) <- Music, Effects, Ambience, Ui, Reverb
	static USoundSubmix* Submix(ESunsetBus Bus);
	static USoundSubmix* Master();
	/** Volume of a bus, linear. Cheap to call every frame. */
	static void SetBus(const UObject* World, ESunsetBus Bus, float Volume);
	/** Size 0 open field .. 1 street between houses .. 2 covered garage. */
	static void SetRoom(float Size);
	/** 0 open, 1 windows closed: the world loses its highs. */
	static void SetMuffle(float Amount);

private:
	void LoadWaves();
	void MakeMixer(UWorld* World);
	TMap<FName, int32> Index;
	TMap<FName, FName> Alias;
	TSet<FName> Unknown;
	bool bReady = false; int32 Missing = 0;
	TSharedPtr<struct FStreamableHandle> Handle;
};

/** A looping voice that is told every frame how it should sound; it starts and stops itself and only sends real changes on. */
USTRUCT()
struct FSunsetLoop
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UAudioComponent> C;
	FName Playing;
	float Volume = 0.f, Pitch = 1.f;
	/** Volume 0..1 before the table's gain. Speed: volume change a second. Lowpass in Hz, 0 for none. bRandomStart: beds that should not all begin at the same bar. */
	void Drive(UObject* Outer, USunsetAudioBank* Bank, FName Sound, float Target, float WantedPitch, const FVector* Where, float Dt, float Speed = 4.f, float Lowpass = 0.f, bool bRandomStart = true, float StartAt = -1.f);
	void Stop(float Fade = 0.1f);
	bool IsOn() const { return !Playing.IsNone(); }
private:
	float SentVolume = -1.f, SentPitch = -1.f, SentLowpass = 0.f, Silent = 0.f, Gain = 1.f; FVector SentWhere = FVector(1e9);
};
