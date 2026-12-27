#include "Audio/SunsetAudio.h"
#include "Audio/SunsetAudioPeers.h"
#include "Audio/SunsetMix.h"
#include "Sunset.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "QA/SunsetTest.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

USunsetAudio* USunsetAudio::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetAudio>() : nullptr;
}

void USunsetAudio::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld() || !InWorld.GetAudioDevice()) return;	// -nosound: no device, nothing to do
	Bank = NewObject<USunsetAudioBank>(this); Bank->Load(&InWorld);
	if (USunsetEvents* E = USunsetEvents::Get(this))
	{
		E->OnSound.AddUObject(this, &USunsetAudio::OnSound); E->OnVehicleCrash.AddUObject(this, &USunsetAudio::OnCrash); E->OnPlayerEnteredVehicle.AddUObject(this, &USunsetAudio::OnEntered); E->OnPlayerExitedVehicle.AddUObject(this, &USunsetAudio::OnExited); E->OnWantedChanged.AddUObject(this, &USunsetAudio::OnWanted);
		E->OnSubtitle.AddUObject(this, &USunsetAudio::OnLine);
		E->OnMissionStarted.AddWeakLambda(this, [this](FName) { PlayUi(TEXT("mission_start")); }); E->OnMissionCompleted.AddWeakLambda(this, [this](FName) { PlayUi(TEXT("mission_passed")); StingLeft = 6.f; }); E->OnMissionFailed.AddWeakLambda(this, [this](FName) { PlayUi(TEXT("mission_failed")); StingLeft = 6.f; });
		E->OnPlayerDied.AddWeakLambda(this, [this]() { PlayUi(TEXT("wasted")); StingLeft = 6.f; }); E->OnPlayerBusted.AddWeakLambda(this, [this]() { PlayUi(TEXT("busted")); StingLeft = 6.f; });
		E->OnMoneyChanged.AddWeakLambda(this, [this](int32 New, int32 Old) { if (New != Old) PlayUi(New > Old ? TEXT("cash") : TEXT("cash_spend")); });
		E->OnNotify.AddWeakLambda(this, [this](const FText&, ESunsetNotify Kind) { if (bSilentNotify) return; if (Kind == ESunsetNotify::Info || Kind == ESunsetNotify::Success) PlayUi(TEXT("notify"), 0.8f); else if (Kind == ESunsetNotify::Warning) PlayUi(TEXT("ui_error")); else if (Kind == ESunsetNotify::Mission) PlayUi(TEXT("objective")); });
	}
	LoadVoices(); Cars.SetNum(SunsetMix::NumCars); Recent.SetNum(24); Held.SetNum(5); bBound = true; RadioEpoch = FMath::FRand() * 600.0;
}

void USunsetAudio::StopAll(float FadeSeconds) { StopVoice(FadeSeconds); for (FSunsetHeldLoop& H : Held) H.Loop.Stop(FadeSeconds); for (FSunsetCarVoice& V : Cars) V.StopAll(FadeSeconds); for (FSunsetLoop& L : Beds) L.Stop(FadeSeconds); for (FSunsetLoop& L : Music) L.Stop(FadeSeconds); }

void USunsetAudio::Deinitialize() { StopAll(0.f); Super::Deinitialize(); }

void USunsetAudio::Tick(float Dt)
{
	SUNSET_MEMORY("Sound");
	Super::Tick(Dt); if (!bBound || !Bank) return;
	const double T0 = FPlatformTime::Seconds(); Dt = FMath::Min(Dt, 0.1f);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (!PC) return;
	FVector P; PC->GetPlayerViewPoint(P, EarRotation);
	const FVector Move = (P - Ear) / FMath::Max(Dt, 0.001f); if (Move.SizeSquared() < FMath::Square(9000.f)) EarVelocity = FMath::VInterpTo(EarVelocity, Move, Dt, 8.f); else EarVelocity = FVector::ZeroVector;	// a jump of the camera is no speed
	Ear = P; if (!FApp::CanEverRender()) if (FAudioDeviceHandle D = GetWorld()->GetAudioDevice()) D->SetListener(GetWorld(), 0, FTransform(EarRotation, Ear), Dt);	// the viewport does this while it draws, which test runs without a GPU never do
	if (!Bank->IsReady()) return;
	TickMix(Dt); if (bQuiet) return; if (!GetWorld()->IsPaused()) TickCars(Dt);
	for (FSunsetHeldLoop& H : Held) if (H.Loop.IsOn() || H.Until > GetWorld()->GetTimeSeconds()) H.Loop.Drive(this, Bank, H.Sound, H.Until > GetWorld()->GetTimeSeconds() ? H.Volume : 0.f, 1.f, &H.Where, Dt, 11.f);
	TickPlaces(Dt); TickMusic(Dt); if (!GetWorld()->IsPaused()) TickVoice(Dt);
	CostMs = FMath::Lerp(CostMs, float((FPlatformTime::Seconds() - T0) * 1000.0), 0.05f);
}

void USunsetAudio::TickMix(float Dt)
{
	const USunsetSettings* S = USunsetSettings::Get(); const ASunsetCharacter* C = ASunsetCharacter::Get(this); const ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(GetWorld()->GetFirstPlayerController());
	const USunsetGameInstance* GI = GetWorld()->GetGameInstance<USunsetGameInstance>(); const bool bMenu = GI && !GI->bInGame && !USunsetTestRunner::IsTestRun(), bPause = GetWorld()->IsPaused() || (PC && PC->InMenu() && !SunsetPeers::DialogueShot(this));	// a talk holds the keys like a menu, but the world goes on
	Fade = FMath::FInterpConstantTo(Fade, 1.f, Dt, 1.f / SunsetMix::FadeInSeconds); DuckLeft -= Dt; StingLeft -= Dt;
	DuckNow = FMath::FInterpConstantTo(DuckNow, DuckLeft > 0.f ? 1.f : 0.f, Dt, DuckLeft > 0.f ? 5.f : 1.2f); StingNow = FMath::FInterpConstantTo(StingNow, StingLeft > 0.f ? 1.f : 0.f, Dt, StingLeft > 0.f ? 6.f : 0.8f);
	PauseNow = FMath::FInterpConstantTo(PauseNow, bPause ? 1.f : 0.f, Dt, 4.f); InCar = FMath::FInterpConstantTo(InCar, C && C->IsDriving() ? 1.f : 0.f, Dt, 2.f);
	const float M = S->MasterVolume * Fade;
	BusNow[int32(ESunsetBus::Music)] = M * S->MusicVolume * FMath::Lerp(1.f, SunsetMix::DuckMusic, DuckNow) * FMath::Lerp(1.f, SunsetMix::PauseMusic, bMenu ? 0.f : PauseNow) * FMath::Lerp(1.f, 0.15f, StingNow);
	BusNow[int32(ESunsetBus::Effects)] = M * S->EffectsVolume * FMath::Lerp(1.f, SunsetMix::DuckEffects, DuckNow) * (bMenu ? SunsetMix::MenuEffects : 1.f) * FMath::Lerp(1.f, 0.55f, StingNow);
	BusNow[int32(ESunsetBus::Ambience)] = M * S->AmbienceVolume * FMath::Lerp(1.f, SunsetMix::DuckAmbience, DuckNow) * FMath::Lerp(1.f, SunsetMix::PauseAmbience, PauseNow) * FMath::Lerp(1.f, SunsetMix::CarAmbience, InCar);
	BusNow[int32(ESunsetBus::Ui)] = M * S->EffectsVolume;
	for (int32 I = 0; I < int32(ESunsetBus::Num); ++I) USunsetAudioBank::SetBus(this, ESunsetBus(I), BusNow[I]);
	USunsetAudioBank::SetMuffle(FMath::Max(InCar * SunsetMix::CarMuffle, FMath::Max(PauseNow * 0.7f, Inside.IsNone() ? 0.f : 0.8f)));
}

void USunsetAudio::Play(FName Sound, const FVector& Where, float Volume, AActor* Source)
{
	if (!Bank || !Bank->IsReady() || Volume <= 0.01f) return;
	if (Sound == TEXT("step")) Sound = FName(*(TEXT("step_") + GroundAt(Where).ToString())); else if (Sound == TEXT("land") && GroundAt(Where) == TEXT("sand")) Sound = TEXT("land_soft");
	if ((Sound == TEXT("grunt") || Sound == TEXT("pain")) && SunsetPeers::IsWoman(Source)) Sound = Sound == TEXT("pain") ? TEXT("pain_f") : TEXT("grunt_f");
	FSunsetSound* S = Bank->Find(Sound); if (!S || !S->Has()) return;
	if (S->Reach > 0.f && FVector::DistSquared(Where, Ear) > FMath::Square(S->Reach)) return;
	const int32 I = Bank->Pick(*S); const float V = FMath::Min(Volume, 2.f) * S->Gain[I] * FMath::Pow(10.f, FMath::FRandRange(-S->Vol, S->Vol) / 20.f), P = FMath::Pow(2.f, FMath::FRandRange(-S->Pitch, S->Pitch) / 12.f);
	if (S->Name.ToString().StartsWith(TEXT("benny_"))) { Mouth(*S, S->Waves[I], V, Where, Source); return; }	// noises of a passenger: they travel with the car
	if (S->bLoop)
	{
		FSunsetHeldLoop* H = Held.FindByPredicate([S, Source](const FSunsetHeldLoop& Q) { return Q.Sound == S->Name && Q.Source.Get() == Source; }); if (!H) H = Held.FindByPredicate([](const FSunsetHeldLoop& Q) { return !Q.Loop.IsOn(); }); if (!H) return;
		H->Sound = S->Name; H->Source = Source; H->Where = Where; H->Volume = FMath::Min(Volume, 1.5f); H->Until = GetWorld()->GetTimeSeconds() + 0.2; return;
	}
	if (IsRepeat(*S, Where, Source)) return; ++Counts.FindOrAdd(S->Name);
	if (S->Falloff) UGameplayStatics::PlaySoundAtLocation(this, S->Waves[I], Where, FRotator::ZeroRotator, V, P, 0.f, S->Falloff, S->Group, Source);
	else UGameplayStatics::PlaySound2D(this, S->Waves[I], V, P, 0.f, S->Group, nullptr, S->Bus == ESunsetBus::Ui || S->Bus == ESunsetBus::Music);
	// wet ground: a little water under every shoe
	if (S->Name.ToString().StartsWith(TEXT("step_")) && S->Name != TEXT("step_water")) if (const USunsetSky* Sky = USunsetSky::Get(this); Sky && Sky->GetWetness() > 0.45f) if (FSunsetSound* W = Bank->Find(TEXT("step_water")); W && W->Has()) { const int32 K = Bank->Pick(*W); UGameplayStatics::PlaySoundAtLocation(this, W->Waves[K], Where, FRotator::ZeroRotator, V * 0.30f * Sky->GetWetness(), P * 1.15f, 0.f, W->Falloff, W->Group, Source); }
}

/** Several systems may report the same thing (the car, the person it hit and the crash message; a mission sting and its event). Only the first one is heard. */
bool USunsetAudio::IsRepeat(const FSunsetSound& S, const FVector& Where, const AActor* Source)
{
	const FString N = S.Name.ToString(); if (N.StartsWith(TEXT("step_"))) return false;
	const FName Key = N.StartsWith(TEXT("cash")) ? FName(TEXT("cash")) : S.Name; const double Now = GetWorld()->GetRealTimeSeconds(), Gap = !S.Falloff ? 0.25 : N.StartsWith(TEXT("car_door")) ? 0.45 : 0.12; int32 Oldest = 0;
	for (int32 I = 0; I < Recent.Num(); ++I) { if (Recent[I].Name == Key && Now - Recent[I].Time < Gap && (!S.Falloff || FVector::DistSquared(Recent[I].Where, Where) < FMath::Square(450.f))) return true; if (Recent[I].Time < Recent[Oldest].Time) Oldest = I; }
	Recent[Oldest] = { Key, Now, Where }; return false;
}

void USunsetAudio::OnSound(FName Name, const FVector& Where, float Volume, AActor* Source)
{
	if (Name == TEXT("radio_next")) { NextStation(); return; }						// the radio key comes in as a sound request
	if (Name == TEXT("step_concrete") && Where.Z < 80.f && Shelter < 0.5f) Name = TEXT("step");	// also what callers say when they do not know: the city plan knows better
	if (Name == TEXT("thunder")) { bSkyThunders = true; Name = Volume > 0.93f ? TEXT("thunder_near") : TEXT("thunder_far"); }	// from now on the sky does it, together with its lightning
	if (Name == TEXT("swing") && Volume > 0.8f) Name = TEXT("whoosh_heavy");			// the player's kick
	Play(Name, Where, Volume, Source); Voice(Name, Where, Volume, Source);
}

/** The short voices that belong to a fight: whoever takes a hit groans now and then, the player grunts with a kick. No words, and nobody more often than once in a while. */
void USunsetAudio::Voice(FName Cause, const FVector& Where, float Volume, AActor* Source)
{
	const bool bHeavy = Cause == TEXT("punch_heavy") || Cause == TEXT("body_hit"), bDeath = Cause == TEXT("player_death"), bHit = bHeavy || bDeath || Cause == TEXT("punch"), bEffort = Cause == TEXT("whoosh_heavy"); if (!bHit && !bEffort) return;
	// the report of a hit names the struck person or the one who struck: whoever stands nearer to the blow was hit
	AActor* Player = ASunsetCharacter::Get(this); AActor* Who = bHit && Player && Source != Player && (!Source || FVector::DistSquared2D(Where, Player->GetActorLocation()) < FVector::DistSquared2D(Where, Source->GetActorLocation())) && FVector::DistSquared2D(Where, Player->GetActorLocation()) < FMath::Square(100.f) ? Player : Source; if (!Who || Who->IsA<ASunsetVehicle>()) return;
	const double Now = GetWorld()->GetTimeSeconds(); double& Last = LastVoice.FindOrAdd(Who->GetUniqueID(), -10.0); if (Now - Last < (bDeath ? 0.0 : SunsetMix::VoiceGap) || FMath::FRand() > (bDeath ? 1.f : bHeavy ? SunsetMix::VoiceHeavy : bHit ? SunsetMix::VoiceHit : SunsetMix::VoiceEffort)) return;
	Last = Now; if (LastVoice.Num() > 64) LastVoice.Empty(); Play(bHit ? TEXT("pain") : TEXT("grunt"), Who->GetActorLocation() + FVector(0, 0, 65), FMath::Clamp(Volume, 0.5f, 1.f), Who);
}

void USunsetAudio::OnCrash(ASunsetVehicle* Vehicle, AActor* Other, float Kmh)
{
	if (!Vehicle || Kmh < SunsetMix::CrashFrom) return;
	const double Now = GetWorld()->GetTimeSeconds(); double& Last = LastCrash.FindOrAdd(Vehicle->GetUniqueID(), -10.0); if (Now - Last < 0.16) return; Last = Now; if (LastCrash.Num() > 64) LastCrash.Empty();
	const FVector P = Vehicle->GetActorLocation() + (Other ? (Other->GetActorLocation() - Vehicle->GetActorLocation()).GetClampedToMaxSize(180.f) : Vehicle->GetActorForwardVector() * 180.f) + FVector(0, 0, 60);
	if (Other && Other->IsA<APawn>() && !Other->IsA<ASunsetVehicle>()) { Play(TEXT("body_hit"), P, FMath::GetMappedRangeValueClamped(FVector2D(8, 50), FVector2D(0.35, 1.1), Kmh), Vehicle); Voice(TEXT("body_hit"), P, 1.f, Other); return; }
	if (Kmh < SunsetMix::CrashMedium) Play(TEXT("crash_small"), P, FMath::GetMappedRangeValueClamped(FVector2D(SunsetMix::CrashFrom, SunsetMix::CrashMedium), FVector2D(0.3, 1.0), Kmh), Vehicle);
	else if (Kmh < SunsetMix::CrashLarge) Play(TEXT("crash_medium"), P, FMath::GetMappedRangeValueClamped(FVector2D(SunsetMix::CrashMedium, SunsetMix::CrashLarge), FVector2D(0.7, 1.1), Kmh), Vehicle);
	else { Play(TEXT("crash_large"), P, FMath::GetMappedRangeValueClamped(FVector2D(SunsetMix::CrashLarge, 130), FVector2D(0.8, 1.2), Kmh), Vehicle); Play(TEXT("glass_break"), P, 0.8f, Vehicle); }
}

void USunsetAudio::OnWanted(int32 New, int32 Old)
{
	Stars = New; if (New > Old) PlayUi(TEXT("wanted_up"), 0.7f + 0.1f * New); else if (New == 0 && Old > 0) PlayUi(TEXT("wanted_clear"));
}

void USunsetAudio::Duck(float Seconds) { DuckLeft = FMath::Max(DuckLeft, Seconds); }

FName USunsetAudio::GroundAt(const FVector& P) const
{
	const float X = P.X / 100.f, Y = P.Y / 100.f; const USunsetCity* City = USunsetCity::Get(this); if (!City || !City->bLoaded) return TEXT("concrete");
	if (Y < SunsetMix::ShoreY) return P.Z > 60.f ? TEXT("wood") : TEXT("water");		// the pier stands above the water
	float D; const int32 L = City->NearestLane(P, D, FVector::ZeroVector, 900.f); if (L != INDEX_NONE && FVector::DistSquared2D(City->Lanes[L].At(D), P) < FMath::Square(420.f)) return TEXT("asphalt");
	if (const int32 W = City->NearestWalkNode(P); W != INDEX_NONE) for (int32 E : City->WalkNodes[W].Edges)
	{
		const FSunsetWalkEdge& Edge = City->WalkEdges[E]; if (FMath::PointDistToSegmentSquared(P * FVector(1, 1, 0), City->WalkNodes[Edge.A].Pos * FVector(1, 1, 0), City->WalkNodes[Edge.B].Pos * FVector(1, 1, 0)) > FMath::Square(Edge.Width * 0.7f)) continue;
		return Edge.Kind == TEXT("boardwalk") ? TEXT("wood") : Edge.bCrossing ? TEXT("asphalt") : Edge.Kind == TEXT("beach") ? TEXT("sand") : TEXT("concrete");
	}
	const FSunsetDistrict* Here = City->DistrictAt(P); const FName Id = Here ? Here->Id : NAME_None;
	if (Y < SunsetMix::SandY || X < -295.f || X > 295.f) return TEXT("sand");
	return Id == TEXT("palmetto") || Id == TEXT("solana") || Id == TEXT("northshore") || Id == TEXT("marina") ? TEXT("grass") : TEXT("concrete");
}

TMap<FName, float> USunsetAudio::GetPlaying() const
{
	TMap<FName, float> Out; auto Add = [&Out](const FSunsetLoop& L) { if (L.IsOn() && L.Volume > 0.004f) { float& V = Out.FindOrAdd(L.Playing); V = FMath::Max(V, L.Volume); } };
	for (const FSunsetHeldLoop& H : Held) Add(H.Loop); for (const FSunsetLoop& L : Beds) Add(L); for (const FSunsetLoop& L : Music) Add(L);
	for (const FSunsetCarVoice& V : Cars) { for (int32 I = 0; I < 2; ++I) { Add(V.On[I]); Add(V.Off[I]); } Add(V.Roll); Add(V.Wet); Add(V.Skid); Add(V.Horn); Add(V.Siren); }
	return Out;
}
