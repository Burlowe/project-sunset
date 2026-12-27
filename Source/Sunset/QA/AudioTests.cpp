#include "QA/AudioTests.h"
#include "Audio/SunsetAudio.h"
#include "Audio/SunsetMix.h"
#include "AI/SunsetWanted.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "Sound/SoundSubmix.h"
#include "Sound/SoundWave.h"
#include "World/SunsetSky.h"

ASunsetTestCar::ASunsetTestCar() { PrimaryActorTick.bCanEverTick = false; if (!RootComponent) { RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("TestRoot")); } RootComponent->SetMobility(EComponentMobility::Movable); }

ASunsetTestCar* ASunsetTestCar::Make(UWorld* World, FName Model, const FVector& Where, float Yaw)
{
	const FTransform T(FRotator(0, Yaw, 0), Where); ASunsetTestCar* C = World->SpawnActorDeferred<ASunsetTestCar>(StaticClass(), T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (const FSunsetVehicleSpec* S = FindSpec(Model)) C->Spec = *S; C->Mode = ESunsetVehicleMode::Kinematic; C->bKeep = true; C->FinishSpawning(T); return C;
}

void ASunsetTestCar::DriveTo(float Target, float Dt)
{
	static const float Top[] = { 0, 46, 82, 122, 168, 240 }; const float Diff = Target - Kmh; Foot = FMath::FInterpConstantTo(Foot, Diff > 1.f ? 1.f : Diff < -4.f ? -0.6f : 0.25f, Dt, 5.f); Kmh = FMath::FInterpConstantTo(Kmh, Target, Dt, Diff > 0 ? 24.f - Kmh * 0.09f : 34.f);
	const float R = Kmh / Top[Gear]; if (R > 0.94f && Gear < 5) ++Gear; else if (Gear > 1 && Kmh / Top[Gear - 1] < 0.62f) --Gear; Rpm = FMath::FInterpTo(Rpm, FMath::Clamp(Kmh / Top[Gear], 0.f, 1.f), Dt, 12.f); Advance(Dt);
}

void USunsetTest_AudioAssets::Step(float DeltaTime, float Time)
{
	USunsetAudioBank* Bank = NewObject<USunsetAudioBank>(this); Bank->Load(GetWorld()); int32 Files = 0, NoWave = 0, BadLength = 0, BadLoop = 0, BadChannels = 0, BadRate = 0, Unplaced = 0; double Seconds = 0; FString Names;
	for (const FSunsetSound& S : Bank->Sounds) for (int32 I = 0; I < S.Files.Num(); ++I)
	{
		++Files; const USoundWave* W = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Sunset/Audio/%s.%s"), *S.Files[I], *S.Files[I]), nullptr, LOAD_Quiet | LOAD_NoWarn);
		if (!W) { ++NoWave; Names += S.Files[I] + TEXT(" "); continue; } Seconds += W->Duration; const bool bLength = FMath::Abs(W->Duration - S.Seconds[I]) < 0.02f, bChannels = W->NumChannels == (S.bStereo ? 2 : 1), bRate = FMath::IsNearlyEqual(W->GetSampleRateForCurrentPlatform(), 48000.f, 1.f);
		if (!bLength) { ++BadLength; Names += FString::Printf(TEXT("%s(%.3f not %.3f) "), *S.Files[I], W->Duration, S.Seconds[I]); } if (!bChannels) { ++BadChannels; Names += S.Files[I] + TEXT("(channels) "); } if (!bRate) { ++BadRate; Names += S.Files[I] + TEXT("(rate) "); }
		if (W->bLooping != S.bLoop) { ++BadLoop; Names += S.Files[I] + TEXT("(loop) "); } if (S.Falloff && W->NumChannels != 1) ++Unplaced;
	}
	Note(TEXT("files"), Files); Note(TEXT("minutes"), Seconds / 60.0); if (!Names.IsEmpty()) Note(TEXT("wrong"), Names.Left(1500));
	Check(Files > 250, FString::Printf(TEXT("the table lists the sounds (%d files)"), Files)); Check(NoWave == 0, FString::Printf(TEXT("every file is imported and loads (%d missing)"), NoWave)); Check(BadLength == 0, FString::Printf(TEXT("lengths as measured offline (%d differ)"), BadLength)); Check(BadLoop == 0, FString::Printf(TEXT("loop flags (%d wrong)"), BadLoop));
	Check(BadChannels == 0, FString::Printf(TEXT("channel counts (%d wrong)"), BadChannels)); Check(BadRate == 0, FString::Printf(TEXT("48 kHz (%d wrong)"), BadRate)); Check(Unplaced == 0, FString::Printf(TEXT("sounds with a place in the world are mono (%d are not)"), Unplaced));
	int32 Broken = 0; for (const FSunsetStation& S : Bank->Stations) { double L = 0; for (const FName& T : S.Tracks) { const FSunsetSound* W = Bank->Find(T); if (W) L += W->Length(); } if (L < 110) ++Broken; Note(TEXT("station ") + S.Id.ToString(), L); } Check(Bank->Stations.Num() >= 3 && Broken == 0, TEXT("three radio stations with at least two minutes of music each"));
	Finish();
}

namespace SunsetAudioTests
{
	struct FSpot { const TCHAR* Name; float X, Y, Yaw, Hour; ESunsetWeather Weather; TArray<FName> Must, MustNot; };
	static const TArray<FSpot>& Spots()
	{
		static const TArray<FSpot> S = {
			{ TEXT("street_day"), -60.f, -88.f, 0.f, 13.f, ESunsetWeather::Clear, { "city_day_loop", "wind_loop", "engine_sedan_on_2" }, { "crickets_loop", "rain_street_loop", "city_night_loop" } },
			{ TEXT("beach"), -110.f, -255.f, -90.f, 17.5f, ESunsetWeather::Clear, { "sea_near_loop", "sea_far_loop", "wind_loop" }, { "crickets_loop", "rain_street_loop", "marina_loop" } },
			{ TEXT("night"), -150.f, 215.f, 0.f, 23.f, ESunsetWeather::Clear, { "crickets_loop", "city_night_loop" }, { "city_day_loop", "cicadas_loop", "rain_street_loop", "sea_near_loop" } },
			{ TEXT("driving"), -230.f, -190.f, 0.f, 16.f, ESunsetWeather::Clear, { "wind_rush_loop", "tyre_asphalt_loop", "tyre_squeal_loop", "tyre_skid_loop", "engine_v8_on_3", "engine_v8_off_4", "horn_sport_loop", "siren_wail_loop" }, { "rain_roof_loop", "crickets_loop" } },
			{ TEXT("rain"), 60.f, 30.f, 0.f, 15.f, ESunsetWeather::Rain, { "rain_street_loop", "rain_leaves_loop" }, { "cicadas_loop", "crickets_loop" } } };
		return S;
	}
	static ASunsetCharacter* Player(UObject* O) { return ASunsetCharacter::Get(O); }
}

void USunsetTest_AudioPlaces::Begin() { USunsetSettings* S = USunsetSettings::Get(); S->MasterVolume = 1.f; S->MusicVolume = S->EffectsVolume = S->AmbienceVolume = 1.f; Check(GetWorld()->GetAudioDevice().IsValid(), TEXT("there is an audio device (run with -enablesound)")); }

void USunsetTest_AudioPlaces::Enter(int32 I)
{
	const SunsetAudioTests::FSpot& S = SunsetAudioTests::Spots()[I]; USunsetSky* Sky = USunsetSky::Get(this); Sky->bPaused = true; Sky->SetHour(S.Hour); Sky->SetWeather(S.Weather, 0.1f); for (ASunsetTestCar* C : Cars) if (C) C->Destroy(); Cars.Reset();
	SunsetAudioTests::Player(this)->ExitVehicle(true); SunsetAudioTests::Player(this)->PlaceAt(FVector(S.X * 100, S.Y * 100, 15), S.Yaw); Heard.Reset(); if (USunsetAudio* A = USunsetAudio::Get(this)) { A->SetRadio(INDEX_NONE); Before = A->GetCounts(); }
	if (I == 0) Cars = { ASunsetTestCar::Make(GetWorld(), "meridian", FVector(-14000, -7400, 0), 0), ASunsetTestCar::Make(GetWorld(), "pico", FVector(2500, -7100, 0), 180), ASunsetTestCar::Make(GetWorld(), "hauler", FVector(-9000, -7400, 0), 0) };
	if (I == 3) { USunsetSettings::Get()->bRadioOn = false; Cars = { ASunsetTestCar::Make(GetWorld(), "strix", FVector(-23000, -19000, 0), 0), ASunsetTestCar::Make(GetWorld(), "police", FVector(9000, -18600, 0), 180), ASunsetTestCar::Make(GetWorld(), "taxi", FVector(2000, -18600, 0), 180) }; SunsetAudioTests::Player(this)->EnterVehicle(Cars[0], true); USunsetEvents::Get(this)->OnPlayerEnteredVehicle.Broadcast(Cars[0]); }
}

void USunsetTest_AudioPlaces::During(int32 I, float T, float Dt)
{
	USunsetEvents* E = USunsetEvents::Get(this); ASunsetCharacter* P = SunsetAudioTests::Player(this); const FVector Feet = P->GetActorLocation() - FVector(0, 0, 90); auto Every = [T, Dt](float Period, float Offset = 0.f) { return FMath::FloorToInt((T - Offset) / Period) != FMath::FloorToInt((T - Dt - Offset) / Period) && T > Offset; };
	if (I == 0) { Cars[0]->DriveTo(48, Dt); Cars[1]->DriveTo(40, Dt); Cars[2]->DriveTo(36, Dt); }
	if (I != 3 && Every(0.55f)) E->Sound(I == 1 ? TEXT("step_sand") : TEXT("step_concrete"), Feet, 0.7f, P);
	if (I == 0 && Every(30.f, 6.f)) E->Sound(TEXT("car_door"), Feet + FVector(400, 200, 0));
	if (I == 0 && Every(30.f, 7.5f)) E->Sound(TEXT("punch"), Feet + FVector(120, 0, 100));
	if (I == 3)
	{
		ASunsetTestCar* C = Cars[0]; const float U = T - 1.5f; C->DriveTo(U < 0 ? 0 : U < 7.f ? 130 : U < 9.f ? 40 : 90, Dt); C->Skid = U > 7.2f && U < 8.8f ? 0.85f : U > 10.f && U < 11.4f ? 0.6f : 0.f; C->bHorn = U > 4.f && U < 4.7f; Cars[1]->bSiren = true; Cars[1]->DriveTo(95, Dt); Cars[2]->DriveTo(45, Dt);
		P->SetActorLocation(C->GetActorLocation() + FVector(-600, 0, 220)); if (Every(30.f, 11.f)) E->OnVehicleCrash.Broadcast(C, Cars[2], 50.f);
	}
}

void USunsetTest_AudioPlaces::Leave(int32 I)
{
	const SunsetAudioTests::FSpot& S = SunsetAudioTests::Spots()[I]; const USunsetAudio* A = USunsetAudio::Get(this); USunsetAudioBank::Master()->StopRecordingOutput(GetWorld(), EAudioRecordingExportType::WavFile, FString(TEXT("audio_")) + S.Name, FString()); bRecording = false;
	FString Loops, Once; Heard.ValueSort([](float X, float Y) { return X > Y; }); for (const auto& H : Heard) Loops += FString::Printf(TEXT("%s %.2f, "), *H.Key.ToString(), H.Value); for (const auto& C : A->GetCounts()) if (const int32 N = C.Value - (Before.Contains(C.Key) ? Before[C.Key] : 0)) Once += FString::Printf(TEXT("%s x%d, "), *C.Key.ToString(), N);
	Note(FString(S.Name) + TEXT(" loops"), Loops); Note(FString(S.Name) + TEXT(" single"), Once);
	for (const FName& M : S.Must) Check(Heard.Contains(M), FString::Printf(TEXT("%s: %s is heard"), S.Name, *M.ToString())); for (const FName& M : S.MustNot) Check(!Heard.Contains(M), FString::Printf(TEXT("%s: no %s"), S.Name, *M.ToString()));
}

void USunsetTest_AudioPlaces::Step(float Dt, float Time)
{
	USunsetAudio* A = USunsetAudio::Get(this); if (!A || !A->GetBank() || !A->GetBank()->IsReady()) { if (Time > 40) { Check(false, TEXT("the sounds load")); Finish(); } return; }
	FPlatformProcess::Sleep(0.008f);	// the offline render runs far ahead of the clock; waves still need real time to stream in
	const float Settle = 6.f, Length = Now == 3 ? 14.f : 12.f; Since += Dt;
	if (Now < 0 || Since > Settle + Length)
	{
		if (Now >= 0) Leave(Now); if (++Now >= SunsetAudioTests::Spots().Num()) { Note(TEXT("own code ms a frame"), A->GetGameThreadMs()); Finish(); return; } Since = 0.f; Enter(Now); return;
	}
	if (Since < Settle) { if (Now == 0) return; if (Now != 3) During(Now, Since, Dt); return; }
	if (!bRecording) { bRecording = true; USunsetAudioBank::Master()->StartRecordingOutput(GetWorld(), Length + 2.f); }
	During(Now, Since - Settle, Dt); for (const auto& P : A->GetPlaying()) { float& V = Heard.FindOrAdd(P.Key); V = FMath::Max(V, P.Value); }
}

void USunsetTest_AudioLogic::Step(float Dt, float Time)
{
	USunsetAudio* A = USunsetAudio::Get(this); USunsetEvents* E = USunsetEvents::Get(this); if (!A || !A->GetBank() || !A->GetBank()->IsReady()) { if (Time > 40) { Check(false, TEXT("the sounds load (run with -enablesound)")); Finish(); } return; }
	const float T = Time - At; auto Next = [this, Time]() { ++Stage; At = Time; }; auto On = [A](const TCHAR* N) { const float* V = A->GetPlaying().Find(N); return V ? *V : 0.f; }; ASunsetCharacter* P = SunsetAudioTests::Player(this); const FVector Here = P->GetActorLocation();
	auto Radio = [A, &On](int32 I) { float V = 0.f; for (const FName& Track : A->GetBank()->Stations[I].Tracks) V = FMath::Max(V, On(*Track.ToString())); return V; };
	switch (Stage)
	{
	case 0: Car = ASunsetTestCar::Make(GetWorld(), "strix", Here + FVector(300, 0, -90), 0); USunsetSettings::Get()->bRadioOn = true; P->EnterVehicle(Car, true); E->OnPlayerEnteredVehicle.Broadcast(Car); Next(); break;
	case 1: if (T > 4.f) { Check(A->GetCounts().Contains("engine_v8_start"), TEXT("getting in starts the engine")); Check(On(TEXT("engine_v8_off_1")) > 0.05f, TEXT("then it idles")); Check(Radio(0) > 0.9f, TEXT("the radio plays in the car")); Note(TEXT("station"), A->GetStationName(A->GetStation()).ToString() + TEXT(" / ") + A->GetTrackName().ToString()); A->NextStation(); Next(); } break;
	case 2: if (T > 2.5f) { Check(Radio(1) > 0.9f && Radio(0) < 0.01f, TEXT("next station")); A->NextStation(); A->NextStation(); Next(); } break;
	case 3: if (T > 2.5f) { Check(A->GetStation() == INDEX_NONE && Radio(2) < 0.01f, TEXT("after the last station the radio is off")); A->NextStation(); Next(); } break;
	case 4:	// a full acceleration: the engine never drops out between two loops and never jumps
		if (const FSunsetCarVoice* V = A->FindCar(Car))
		{
			Car->DriveTo(170, Dt); float Loud = 0; for (int32 I = 0; I < 2; ++I) Loud += FMath::Square(V->On[I].Volume) + FMath::Square(V->Off[I].Volume); Loud = FMath::Sqrt(Loud);
			if (T > 1.f) { ++Steps; WorstGap = Steps == 1 ? Loud : FMath::Min(WorstGap, Loud); Jump = FMath::Max(Jump, FMath::Abs(Loud - LastLoud) / FMath::Max(Dt, 0.01f) * 0.033f); } LastLoud = Loud; WorstRpm = FMath::Max(WorstRpm, V->Rpm);
		}
		if (T > 12.f) { Note(TEXT("quietest engine level while accelerating"), WorstGap); Note(TEXT("largest level step in 33 ms"), Jump); Note(TEXT("highest rpm"), WorstRpm); Check(WorstGap > 0.25f, TEXT("no hole in the engine sound through five gears")); Check(Jump < 0.35f, TEXT("no jump in the engine level")); Check(WorstRpm > 5500, TEXT("the engine revs out")); Check(A->GetCounts().Contains("car_shift"), TEXT("gear changes are heard")); Jump = 0.f; Next(); }
		break;
	case 5: if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetStars(3); E->OnWantedChanged.Broadcast(3, 0); Next(); break;
	case 6: if (T > 3.5f) { Check(On(TEXT("music_pursuit_low")) > 0.9f, TEXT("three stars: pursuit music")); Check(Radio(0) < 0.05f, TEXT("the radio steps back")); Check(A->GetCounts().Contains("wanted_up"), TEXT("wanted sting")); if (USunsetWanted* W = USunsetWanted::Get(this)) W->Clear(); E->OnWantedChanged.Broadcast(0, 3); Next(); } break;
	case 7: if (T > 6.f) { Check(On(TEXT("music_pursuit_low")) < 0.05f && Radio(0) > 0.9f, TEXT("clear: the radio comes back")); A->SetRadio(0); Loud0 = A->GetBus(ESunsetBus::Music); E->Say(FText::FromString(TEXT("Lola")), FText::FromString(TEXT("Merhaba")), 2.f); Next(); } break;
	case 8: if (T > 1.2f && Loud1 == 0.f) { Loud1 = A->GetBus(ESunsetBus::Music); Check(Loud1 < Loud0 * 0.45f, FString::Printf(TEXT("speech turns the music down (%.2f to %.2f)"), Loud0, Loud1)); } if (T > 4.f) { Check(FMath::IsNearlyEqual(A->GetBus(ESunsetBus::Music), Loud0, 0.02f), TEXT("and it comes back")); Count = A->GetCounts(); Next(); } break;
	case 9: Car->SetActorLocation(Here + FVector(500, 0, -90)); Car->Kmh = 0; E->Sound("benny_sick", Here, 1.f, Car); E->Sound("benny_count", Here, 1.f, Car);
		for (int32 I = 0; I < 3; ++I) E->Sound("body_hit", Here, 0.8f); E->Sound("car_door_open", Here); E->Sound("mission_start", Here); E->OnMissionStarted.Broadcast("test"); E->Sound("no_such_sound", Here); E->Sound("car_door", Here); E->Sound("step_marble", Here); E->Sound("scrape", Here + FVector(300, 0, 0), 1.f, Car); E->OnVehicleCrash.Broadcast(Car, nullptr, 20.f); Next(); break;
	case 10: if (T > 0.15f && T < 0.2f) Jump = FMath::Max(0.f, On(TEXT("scrape_loop"))); if (T > 0.5f) { Check(Jump > 0.3f && On(TEXT("scrape_loop")) < 0.02f, TEXT("a loop asked for once fades again by itself")); E->OnVehicleCrash.Broadcast(Car, nullptr, 50.f); Next(); } break;
	case 11: if (T > 0.5f) { E->Sound("benny_scream", Here, 1.f, Car); E->OnVehicleCrash.Broadcast(Car, nullptr, 95.f); Next(); } break;
	case 12:
	{
		if (T < 0.3f) { Steps = 0; break; } auto New = [this, A](FName N) { const int32* X = A->GetCounts().Find(N); const int32* Y = Count.Find(N); return (X ? *X : 0) - (Y ? *Y : 0); };
		Check(New("body_hit") == 1, FString::Printf(TEXT("three reports of the same hit are one sound (%d)"), New("body_hit"))); Check(New("mission_start") == 1, FString::Printf(TEXT("one mission sting although two systems ask for it (%d)"), New("mission_start"))); Check(New("car_door_close") == 1, TEXT("car_door is known")); Check(New("step_concrete") == 1, TEXT("unknown ground becomes concrete"));
		if (A->GetBank()->Find("benny_sick")) Check(New("benny_sick") == 1 && New("benny_count") == 0 && New("benny_scream") == 1, FString::Printf(TEXT("one mouth: sick %d, count %d, scream %d"), New("benny_sick"), New("benny_count"), New("benny_scream")));
		Check(New("crash_small") == 1 && New("crash_medium") == 1 && New("crash_large") == 1, FString::Printf(TEXT("three crash sizes by speed (%d %d %d)"), New("crash_small"), New("crash_medium"), New("crash_large"))); P->ExitVehicle(true); E->OnPlayerExitedVehicle.Broadcast(Car); Car->SetMode(ESunsetVehicleMode::Parked); Next(); break;
	}
	case 13: if (T > 2.5f) { Check(On(TEXT("engine_v8_off_1")) < 0.01f && Radio(0) < 0.01f, TEXT("on foot again: engine and radio are off")); Next(); } break;
	case 14:	// spoken dialogue: the line with a voice speaks, the next subtitle cuts it off, the switch silences it
	{
		const FText Who = INVTEXT("Teo"), Line = INVTEXT("Otobüs on dört saat sürdü, Lola. Dizlerim hâlâ yolda."); const float Long = A->VoiceSeconds(Who, Line); if (Long <= 0.f) { Note(TEXT("voices"), 0); Finish(); break; }
		if (Steps == 0 || T < 0.05f) { Steps = 1; E->Say(Who, Line, 5.f); break; }
		if (T > 1.2f && Steps == 1) { Steps = 2; Check(Long > 2.f && Long < 9.f, FString::Printf(TEXT("the voice knows its length (%.1f s)"), Long)); Check(A->IsSpeaking(), TEXT("the line is spoken")); E->Say(Who, INVTEXT("Bu cümlenin sesi yok."), 1.f); }
		if (T > 1.6f && Steps == 2) { Steps = 3; Check(!A->IsSpeaking(), TEXT("the next line ends it")); IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("sunset.Voices")); V->Set(0); Check(A->VoiceSeconds(Who, Line) == 0.f, TEXT("switched off, nobody speaks")); V->Set(1); Finish(); }
		break;
	}
	}
}

namespace SunsetAudioTests
{
	/** Metres 0: no place. Mode: loop as the game drives it, the same without a pitch change and from the start, a bare component, a single sound through the message board; Seam: starts 1.5 s before the loop point. */
	struct FLevel { const TCHAR* Sound; float Metres; int32 Mode; };
	enum { Driven, FromStart, Bare, Once, Seam };
	static const FLevel Levels[] = { { TEXT("wind_rush_loop"), 0, Driven }, { TEXT("wind_rush_loop"), 0, FromStart }, { TEXT("engine_v8_on_4"), 3, Driven }, { TEXT("engine_v8_on_4"), 3, FromStart }, { TEXT("engine_v8_on_4"), 3, Bare }, { TEXT("engine_v8_on_4"), 10, Driven }, { TEXT("engine_v8_on_4"), 40, Driven },
		{ TEXT("horn_sedan_loop"), 4, Driven }, { TEXT("siren_wail_loop"), 9, Driven }, { TEXT("siren_wail_loop"), 100, Driven }, { TEXT("rain_street_loop"), 0, Driven }, { TEXT("sea_near_loop"), 10, Driven }, { TEXT("crash_medium"), 4, Once }, { TEXT("step_concrete"), 1.2f, Once }, { TEXT("punch"), 2, Once }, { TEXT("music_candela"), 0, Driven },
		{ TEXT("rain_street_loop"), 0, Seam }, { TEXT("sea_far_loop"), 0, Seam }, { TEXT("music_menu"), 0, Seam }, { TEXT("music_pursuit_high"), 0, Seam }, { TEXT("horn_sedan_loop"), 4, Seam }, { TEXT("siren_wail_loop"), 9, Seam } };
}

void USunsetTest_AudioLevels::Begin()
{
	USunsetSettings* S = USunsetSettings::Get(); S->MasterVolume = S->MusicVolume = S->EffectsVolume = S->AmbienceVolume = 1.f; USunsetAudio::Get(this)->bQuiet = true; USunsetSky::Get(this)->bPaused = true;
	SunsetAudioTests::Player(this)->PlaceAt(FVector(0, 0, 0), 0);
}

void USunsetTest_AudioLevels::Step(float Dt, float Time)
{
	using namespace SunsetAudioTests; USunsetAudio* A = USunsetAudio::Get(this); if (!A->GetBank() || !A->GetBank()->IsReady() || Time < 4.f) return;
	FPlatformProcess::Sleep(0.008f); Since += Dt; if (Case < 0 || Since > 3.4f)
	{
		if (bRecording) { USunsetAudioBank::Master()->StopRecordingOutput(GetWorld(), EAudioRecordingExportType::WavFile, FString::Printf(TEXT("audio_level_%02d_%s_%.0fm_%d"), Case, Levels[Case].Sound, Levels[Case].Metres, Levels[Case].Mode), FString()); bRecording = false; }
		Loop.Stop(0.f); if (Plain) { Plain->Stop(); Plain = nullptr; } Since = 0.f; if (++Case >= UE_ARRAY_COUNT(Levels)) { Check(true, TEXT("recorded; judged by listen.py")); Finish(); } return;
	}
	const FLevel& L = Levels[Case]; FVector Eye; FRotator Look; GetWorld()->GetFirstPlayerController()->GetPlayerViewPoint(Eye, Look); const FVector P = Eye + FRotator(0, Look.Yaw, 0).Vector() * (L.Metres * 100); const FVector* Where = L.Metres > 0 ? &P : nullptr;
	if (Since < 0.3f) return; const bool bFirst = Since - Dt < 0.3f;
	if (L.Mode == Driven) Loop.Drive(this, A->GetBank(), L.Sound, 1.f, 1.12f, Where, Dt, 14.f); else if (L.Mode == FromStart) Loop.Drive(this, A->GetBank(), L.Sound, 1.f, 1.f, Where, Dt, 14.f, 0.f, false, 0.f);
	else if (L.Mode == Seam) Loop.Drive(this, A->GetBank(), L.Sound, 1.f, 1.f, Where, Dt, 14.f, 0.f, false, A->GetBank()->Find(L.Sound)->Length() - 1.5f);
	else if (L.Mode == Bare && bFirst) { FSunsetSound* S = A->GetBank()->Find(L.Sound); Plain = UGameplayStatics::SpawnSoundAtLocation(this, S->Waves[0], P, FRotator::ZeroRotator, S->Gain[0], 1.f, 0.f, S->Falloff, nullptr, false); }
	else if (L.Mode == Once && Since > 1.2f && Since - Dt <= 1.2f) USunsetEvents::Get(this)->Sound(L.Sound, P, 1.f);
	if (Since > 1.f && !bRecording) { bRecording = true; USunsetAudioBank::Master()->StartRecordingOutput(GetWorld(), 3.f); }
}

void USunsetTest_Audio::Step(float Dt, float Time)
{
	UClass* const Parts[] = { USunsetTest_AudioAssets::StaticClass(), USunsetTest_AudioLogic::StaticClass(), USunsetTest_AudioPlaces::StaticClass() };
	if (!Part) { Part = NewObject<USunsetTest>(this, Parts[Index]); Part->World = World; Part->TestName = TestName; Since = 0.f; Part->Begin(); }
	Since += Dt; Part->Step(Dt, Since); if (!Part->bDone && Since > Part->TimeLimit()) { Part->Check(false, TEXT("time limit reached")); Part->bDone = true; } if (!Part->bDone) return;
	Passed += Part->Passed; Failed += Part->Failed; Lines.Append(Part->Lines); Notes.Append(Part->Notes); Part = nullptr; if (++Index >= UE_ARRAY_COUNT(Parts)) Finish();
}

void USunsetTest_AudioCost::Begin()
{
	USunsetSky* Sky = USunsetSky::Get(this); Sky->SetHour(22.f); Sky->SetWeather(ESunsetWeather::Storm, 0.1f); SunsetAudioTests::Player(this)->PlaceAt(FVector(4500, -17600, 15), 90); const TCHAR* Models[] = { TEXT("strix"), TEXT("police"), TEXT("meridian"), TEXT("pico"), TEXT("hauler"), TEXT("taxi"), TEXT("ridgeback"), TEXT("drover"), TEXT("police") };
	for (int32 I = 0; I < 9; ++I) { ASunsetTestCar* C = ASunsetTestCar::Make(GetWorld(), Models[I], FVector(4500 + 900 * (I - 4), -18600 + 300 * (I % 3), 0), I % 2 ? 180 : 0); C->Kmh = 30 + 6 * I; C->Rpm = 0.2f + 0.08f * I; C->Foot = 0.5f; C->Skid = I % 3 == 0 ? 0.5f : 0.f; C->bSiren = Models[I] == FString(TEXT("police")); Cars.Add(C); }
	if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetStars(4);
}

void USunsetTest_AudioCost::Step(float Dt, float Time)
{
	USunsetAudio* A = USunsetAudio::Get(this); constexpr float Warm = 12.f, Span = 20.f; if (Time < Warm) { FPlatformProcess::Sleep(0.008f); return; }
	if (Wall0 == 0) { Wall0 = FPlatformTime::Seconds(); Frames = 0; return; } ++Frames;
	if (Time < Warm + Span) { Sum += A->GetGameThreadMs(); Loops = FMath::Max(Loops, A->GetPlaying().Num()); return; }
	if (Busy == 0) { Busy = (FPlatformTime::Seconds() - Wall0) / Frames; Sum /= Frames; A->bQuiet = true; A->StopAll(0.f); Cpu0 = Time; return; }
	if (Time < Cpu0 + 1.f) { Wall0 = FPlatformTime::Seconds(); Frames = 0; return; } if (Time < Cpu0 + 1.f + Span) return;
	const double Calm = (FPlatformTime::Seconds() - Wall0) / Frames, Share = (Busy - Calm) / Dt * 100.0; Note(TEXT("different loops"), Loops); Note(TEXT("frame with everything, ms"), Busy * 1000); Note(TEXT("frame in silence, ms"), Calm * 1000); Note(TEXT("sound, percent of one core"), Share); Note(TEXT("sound, ms for every 16.7 ms played"), Share / 100.0 * 16.7); Note(TEXT("own game thread code, ms a frame"), Sum);
	Check(Loops > 15, FString::Printf(TEXT("a busy scene, %d different loops"), Loops)); Check(Share > 0.5 && Share < 40, FString::Printf(TEXT("mixing costs %.1f %% of one core"), Share)); Check(Sum < 0.35f, FString::Printf(TEXT("own code %.3f ms a frame"), Sum)); Finish();
}
