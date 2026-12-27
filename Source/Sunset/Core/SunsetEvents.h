#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/SunsetTypes.h"
#include "SunsetEvents.generated.h"

class ASunsetVehicle;

DECLARE_MULTICAST_DELEGATE_FourParams(FSunsetCrimeSignature, ESunsetCrime /*Crime*/, const FVector& /*Where*/, APawn* /*Offender*/, AActor* /*Victim*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetNotifySignature, const FText& /*Message*/, ESunsetNotify /*Kind*/);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FSunsetPanicSignature, const FVector& /*Where*/, float /*Radius cm*/, AActor* /*Cause*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FSunsetVehicleSignature, ASunsetVehicle*);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FSunsetCrashSignature, ASunsetVehicle* /*Vehicle*/, AActor* /*Other*/, float /*Impact speed km/h*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetIntSignature, int32 /*New*/, int32 /*Old*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FSunsetNameSignature, FName);
DECLARE_MULTICAST_DELEGATE(FSunsetSimpleSignature);
DECLARE_MULTICAST_DELEGATE_FourParams(FSunsetSoundSignature, FName /*Sound*/, const FVector& /*Where*/, float /*Volume 0..1*/, AActor* /*Source, may be null*/);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FSunsetSubtitleSignature, const FText& /*Speaker*/, const FText& /*Line*/, float /*Seconds*/);

/** The one message board of a running world. Systems talk through it and never include each other just to listen. */
UCLASS()
class SUNSET_API USunsetEvents : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetEvents* Get(const UObject* WorldContext);

	FSunsetCrimeSignature OnCrime;
	FSunsetNotifySignature OnNotify;
	FSunsetSubtitleSignature OnSubtitle;
	/** One-shot sounds by name, played by the audio system: "step_concrete", "step_sand", "punch", "car_door", "cash", "ui_click", ... */
	FSunsetSoundSignature OnSound;
	FSunsetPanicSignature OnPanic;				// gunshot-like events: crashes, fights, sirens. Pedestrians flee
	FSunsetVehicleSignature OnPlayerEnteredVehicle;
	FSunsetVehicleSignature OnPlayerExitedVehicle;
	FSunsetCrashSignature OnVehicleCrash;
	FSunsetIntSignature OnMoneyChanged;
	FSunsetIntSignature OnWantedChanged;
	FSunsetSimpleSignature OnPlayerDied;
	FSunsetSimpleSignature OnPlayerBusted;
	FSunsetSimpleSignature OnPlayerRespawned;
	FSunsetNameSignature OnMissionStarted;
	FSunsetNameSignature OnMissionCompleted;
	FSunsetNameSignature OnMissionFailed;
	FSunsetNameSignature OnDistrictEntered;

	void Notify(const FText& Message, ESunsetNotify Kind = ESunsetNotify::Info) { OnNotify.Broadcast(Message, Kind); }
	void ReportCrime(ESunsetCrime Crime, const FVector& Where, APawn* Offender, AActor* Victim) { OnCrime.Broadcast(Crime, Where, Offender, Victim); }
	void Panic(const FVector& Where, float Radius, AActor* Cause) { OnPanic.Broadcast(Where, Radius, Cause); }
	void Sound(FName Name, const FVector& Where, float Volume = 1.f, AActor* Source = nullptr) { OnSound.Broadcast(Name, Where, Volume, Source); }
	void Say(const FText& Speaker, const FText& Line, float Seconds = 4.f) { OnSubtitle.Broadcast(Speaker, Line, Seconds); }
};
