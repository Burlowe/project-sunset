#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Audio/SunsetAudioBank.h"
#include "SunsetAudio.generated.h"

class ASunsetVehicle;
class USoundWave;
class USoundAttenuation;

DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetRadioSignature, const FText& /*Station, empty when off*/, const FText& /*Track*/);

struct FSunsetRecentSound { FName Name; double Time = -10; FVector Where = FVector::ZeroVector; };

/** A loop that somebody keeps alive by asking for it again and again: scraping metal, spraying water. */
USTRUCT()
struct FSunsetHeldLoop
{
	GENERATED_BODY()
	UPROPERTY() FSunsetLoop Loop;
	FName Sound; TWeakObjectPtr<AActor> Source; FVector Where = FVector::ZeroVector; float Volume = 0.f; double Until = 0;
};

/** A spoken line of the dialogue: name of its sound and its length. */
struct FSunsetVoiceLine { FString Asset; float Seconds = 0.f; };

/** The voices of one car near the listener. */
USTRUCT()
struct FSunsetCarVoice
{
	GENERATED_BODY()
	TWeakObjectPtr<ASunsetVehicle> Car;
	UPROPERTY() FSunsetLoop On[2];						// engine, foot down: the two nearest engine speeds
	UPROPERTY() FSunsetLoop Off[2];						// the same, foot off
	UPROPERTY() FSunsetLoop Roll;
	UPROPERTY() FSunsetLoop Wet;
	UPROPERTY() FSunsetLoop Skid;
	UPROPERTY() FSunsetLoop Horn;
	UPROPERTY() FSunsetLoop Siren;
	int32 Slot[2] = { INDEX_NONE, INDEX_NONE };			// which engine speed each pair plays
	float Rpm = 0.f, Load = 0.f, Speed = 0.f, LastSpeed = 0.f, Accel = 0.f, Running = 0.f, Hold = 0.f, Lift = 0.f, SirenClock = 0.f;
	int32 Gear = 1, PseudoGear = 1; float RideZ = 0.f, KerbRest = 0.f, ChirpRest = 0.f;		// smoothed vertical speed, to feel kerbs and landings
	bool bOwn = false;
	void StopAll(float Fade);
};

/**
 * Everything that is heard. Listens to USunsetEvents (sounds by name, crashes, missions, wanted stars), looks at cars, sky and place,
 * and mixes. Other systems normally only call USunsetEvents::Sound(Name, Where, Volume, Source).
 * Sounds: Content/Data/sounds.json. Numbers of the mix: the SunsetMix namespace at the top of SunsetAudio.cpp.
 */
UCLASS()
class SUNSET_API USunsetAudio : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetAudio* Get(const UObject* WorldContext);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetAudio, STATGROUP_Tickables); }

	// --- single sounds
	/** Volume 0..1 (up to 2 is allowed). Sounds without a place in the table (interface) ignore Where. A loop ("scrape") sounds for 0.2 s after the last call: call it as long as it lasts. */
	void Play(FName Sound, const FVector& Where, float Volume = 1.f, AActor* Source = nullptr);
	void PlayUi(FName Sound, float Volume = 1.f) { Play(Sound, FVector::ZeroVector, Volume); }

	// --- radio: works while the player sits in a car
	/** The radio key. Station 1, 2, 3, off, 1, ... */
	void NextStation();
	/** INDEX_NONE switches it off. */
	void SetRadio(int32 NewStation);
	int32 GetStation() const { return Station; }
	int32 NumStations() const { return Bank ? Bank->Stations.Num() : 0; }
	FText GetStationName(int32 Index) const;
	FText GetTrackName() const { return TrackName; }
	FSunsetRadioSignature OnRadioChanged;

	// --- spoken dialogue (SunsetAudioVoice.cpp). Starts by itself with every subtitle that has a voice; console: sunset.Voices 0 switches it off
	/** How long the voice of this line takes, 0 if nobody speaks it. A line should stay on screen at least that long. */
	float VoiceSeconds(const FText& Speaker, const FText& Line) const;
	bool IsSpeaking() const;
	void StopVoice(float FadeSeconds = 0.06f);

	// --- mix
	/** Turns music and ambience down while somebody speaks. Subtitles do this by themselves. */
	void Duck(float Seconds);
	/** The page of a shop or the club is open: "club", "shop", or none. Walking into one of the open buildings is noticed without a call. */
	void SetInside(FName Room) { Page = Room; Inside = Page.IsNone() ? RoomHere : Page; }
	FName GetInside() const { return Inside; }
	/** No beds, no cars, no music: only what is asked for by name. For measuring. */
	bool bQuiet = false;
	void StopAll(float FadeSeconds);

	// --- for tests and tools
	/** What sounds right now: loops with their volume. */
	TMap<FName, float> GetPlaying() const;
	/** Single sounds started so far, by name. */
	const TMap<FName, int32>& GetCounts() const { return Counts; }
	USunsetAudioBank* GetBank() const { return Bank; }
	float GetGameThreadMs() const { return CostMs; }
	const FSunsetCarVoice* FindCar(const ASunsetVehicle* Car) const;
	float GetBus(ESunsetBus Bus) const { return BusNow[int32(Bus)]; }

private:
	void OnSound(FName Name, const FVector& Where, float Volume, AActor* Source);
	void OnCrash(ASunsetVehicle* Vehicle, AActor* Other, float Kmh);
	void Voice(FName Cause, const FVector& Where, float Volume, AActor* Source);
	void OnLine(const FText& Speaker, const FText& Line, float Seconds);
	void LoadVoices();
	const FSunsetVoiceLine* FindVoice(const FText& Speaker, const FText& Line) const;
	void StartVoice(USoundWave* Wave);
	void Mouth(const FSunsetSound& S, USoundBase* Wave, float Volume, const FVector& Where, AActor* Source);
	void TickVoice(float Dt);
	void OnEntered(ASunsetVehicle* Vehicle);
	void OnExited(ASunsetVehicle* Vehicle);
	void OnWanted(int32 New, int32 Old);
	void TickMix(float Dt);
	void TickCars(float Dt);			// SunsetAudioCars.cpp
	void DriveCar(FSunsetCarVoice& V, float Dt);
	void AssignCars();
	void TickPlaces(float Dt);			// SunsetAudioPlaces.cpp
	void LookAround();
	void TickMusic(float Dt);			// SunsetAudioMusic.cpp
	void StartTrack();
	void TellRadio();
	FName GroundAt(const FVector& P) const;
	bool IsRepeat(const FSunsetSound& S, const FVector& Where, const AActor* Source);
	TArray<FSunsetRecentSound> Recent;

	UPROPERTY() TObjectPtr<USunsetAudioBank> Bank;
	UPROPERTY() TArray<FSunsetCarVoice> Cars;
	UPROPERTY() TArray<FSunsetHeldLoop> Held;
	UPROPERTY() TArray<FSunsetLoop> Beds;				// index: EBed in SunsetAudioPlaces.cpp
	UPROPERTY() TArray<FSunsetLoop> Music;				// radio, menu, pursuit low, pursuit high, club
	UPROPERTY() TObjectPtr<UAudioComponent> VoiceOut;
	UPROPERTY() TObjectPtr<UAudioComponent> MouthOut;			// being sick, counting, screaming: one mouth, never two at once
	UPROPERTY() TObjectPtr<USoundAttenuation> VoiceFalloff;
	TMap<FString, FSunsetVoiceLine> VoiceLines; TMap<FString, FName> VoiceLooks; FString VoicePlayer = TEXT("Teo"); TWeakObjectPtr<AActor> VoiceFrom, MouthFrom; FString VoiceWho; int32 VoiceSerial = 0; float VoiceShown = 0.f, VoiceAge = 0.f;
	TArray<float> BedTarget; TArray<FVector> Lawns;
	TMap<FName, int32> Counts;
	TMap<uint32, double> LastCrash, LastVoice;

	FVector Ear = FVector::ZeroVector, EarVelocity = FVector::ZeroVector; FRotator EarRotation = FRotator::ZeroRotator;
	float BusNow[int32(ESunsetBus::Num)] = { 0, 0, 0, 0 };
	float DuckLeft = 0.f, DuckNow = 0.f, PauseNow = 0.f, InCar = 0.f, Fade = 0.f, CostMs = 0.f, StingLeft = 0.f, StingNow = 0.f;
	double NextAssign = 0, NextLook = 0, NextGull = 0, NextBird = 0, NextThunder = 0, NextFar = 0;
	float Shelter = 0.f, Street = 0.f; bool bFirstLook = true, bSkyThunders = false;
	FName Inside, Page, RoomHere, District; FName OwnGround = TEXT("asphalt");
	int32 Station = INDEX_NONE, LastStation = 0; bool bSilentNotify = false; float PursuitLow = 0.f, PursuitHigh = 0.f; double RadioEpoch = 0; bool bRadioLive = false; FText TrackName; FName RadioTrack; float RadioStart = -1.f; double RadioEnds = 0;
	int32 Stars = 0;
	bool bBound = false;
};
