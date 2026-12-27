#include "Audio/SunsetAudio.h"
#include "Audio/SunsetMix.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Engine/World.h"
#include "Player/SunsetCharacter.h"
#include "QA/SunsetTest.h"
#include "AI/SunsetWanted.h"

#define LOCTEXT_NAMESPACE "SunsetAudio"

namespace SunsetAudioMusic { enum EMusic { Radio, Menu, ChaseLow, ChaseHigh, Club, NumMusic }; }

FText USunsetAudio::GetStationName(int32 Index) const { return Bank && Bank->Stations.IsValidIndex(Index) ? Bank->Stations[Index].Name : LOCTEXT("RadioOff", "Radyo kapalı"); }

void USunsetAudio::NextStation() { SetRadio(Station + 1 >= NumStations() ? INDEX_NONE : Station + 1); }

void USunsetAudio::SetRadio(int32 NewStation)
{
	NewStation = Bank && Bank->Stations.IsValidIndex(NewStation) ? NewStation : INDEX_NONE; if (NewStation == Station) return;
	Station = NewStation; if (Station != INDEX_NONE) LastStation = Station; if (bRadioLive) PlayUi(TEXT("radio_tune")); if (Music.Num()) Music[SunsetAudioMusic::Radio].Stop(0.15f); RadioTrack = NAME_None; TrackName = FText();
	if (Station != INDEX_NONE) StartTrack(); TellRadio();
}

void USunsetAudio::TellRadio()
{
	OnRadioChanged.Broadcast(Station == INDEX_NONE ? FText() : GetStationName(Station), TrackName); if (!bRadioLive) return;
	if (USunsetEvents* E = USunsetEvents::Get(this)) { TGuardValue<bool> Guard(bSilentNotify, true); E->Notify(Station == INDEX_NONE || TrackName.IsEmpty() ? GetStationName(Station) : FText::Format(LOCTEXT("RadioNow", "{0}: {1}"), GetStationName(Station), TrackName), ESunsetNotify::Info); }
}

/** A station is always on the air: tuning in lands somewhere in the running programme, and the same station goes on while you walk. */
void USunsetAudio::StartTrack()
{
	const FSunsetStation& S = Bank->Stations[Station]; double Total = 0; for (const FName& T : S.Tracks) if (const FSunsetSound* W = Bank->Find(T); W && W->Has()) Total += W->Length();
	if (Total <= 1.0) { RadioTrack = NAME_None; return; }
	double At = FMath::Fmod(RadioEpoch + 97.0 * Station + GetWorld()->GetRealTimeSeconds(), Total);
	for (const FName& T : S.Tracks) { const FSunsetSound* W = Bank->Find(T); if (!W || !W->Has()) continue; if (At < W->Length() - 1.0) { RadioTrack = T; RadioStart = float(At); RadioEnds = GetWorld()->GetRealTimeSeconds() + W->Length() - At - 0.1; TrackName = W->Title; return; } At = FMath::Max(0.0, At - W->Length()); }
	RadioTrack = S.Tracks[0]; RadioStart = 0.f; const FSunsetSound* W = Bank->Find(RadioTrack); RadioEnds = GetWorld()->GetRealTimeSeconds() + W->Length(); TrackName = W->Title;
}

void USunsetAudio::TickMusic(float Dt)
{
	using namespace SunsetAudioMusic;
	if (Music.Num() != NumMusic) Music.SetNum(NumMusic);
	const USunsetGameInstance* GI = GetWorld()->GetGameInstance<USunsetGameInstance>(); const bool bMenu = GI && !GI->bInGame && !USunsetTestRunner::IsTestRun(); const ASunsetCharacter* C = ASunsetCharacter::Get(this); const USunsetWanted* W = USunsetWanted::Get(this); const double Now = GetWorld()->GetRealTimeSeconds();
	if (W) Stars = W->GetStars(); const bool bChase = Stars >= SunsetMix::PursuitStars && C && !C->IsDead() && !C->IsArrested(); const float Heat = W ? FMath::Max(W->IsSeen() ? 1.f : 0.f, W->GetSearch01()) : 0.f;
	Music[Menu].Drive(this, Bank, TEXT("music_menu"), bMenu ? 1.f : 0.f, 1.f, nullptr, Dt, 0.5f, 0.f, false, 0.f);

	// both pursuit layers always run together, so the second one can come in on the beat
	PursuitLow = FMath::FInterpConstantTo(PursuitLow, bChase ? 1.f : 0.f, Dt, bChase ? 0.8f : 0.25f); PursuitHigh = FMath::FInterpConstantTo(PursuitHigh, bChase && Stars >= SunsetMix::PursuitHighStars && Heat > 0.45f ? 1.f : 0.f, Dt, 0.45f);
	const bool bLayers = PursuitLow > 0.004f; Music[ChaseLow].Drive(this, Bank, TEXT("music_pursuit_low"), PursuitLow, 1.f, nullptr, Dt, 5.f, 0.f, false, 0.f); Music[ChaseHigh].Drive(this, Bank, TEXT("music_pursuit_high"), bLayers ? FMath::Max(0.005f, PursuitHigh) : 0.f, 1.f, nullptr, Dt, 5.f, 0.f, false, 0.f);

	const bool bWasLive = bRadioLive; bRadioLive = C && C->IsDriving() && !bMenu;
	if (bRadioLive && !bWasLive) { Station = USunsetSettings::Get()->bRadioOn ? LastStation : INDEX_NONE; RadioTrack = NAME_None; }			// the option decides whether it plays by itself in the next car
	if (Station != INDEX_NONE && (RadioTrack.IsNone() || Now >= RadioEnds)) { StartTrack(); if (!TrackName.IsEmpty() || bWasLive != bRadioLive) TellRadio(); }		// not for the jingle between two songs
	const bool bOn = bRadioLive && Station != INDEX_NONE && !bChase; if (bOn && !Music[Radio].IsOn() && !RadioTrack.IsNone()) { const FSunsetSound* S = Bank->Find(RadioTrack); if (S) RadioStart = FMath::Clamp(float(S->Length() - (RadioEnds - Now)), 0.f, S->Length()); }
	if (!RadioTrack.IsNone()) Music[Radio].Drive(this, Bank, RadioTrack, bOn ? 1.f : 0.f, 1.f, nullptr, Dt, 1.f / SunsetMix::RadioFade, 0.f, false, RadioStart);
	Music[Club].Drive(this, Bank, TEXT("club_inside_loop"), Inside == TEXT("club") ? 1.f : 0.f, 1.f, nullptr, Dt, 1.f, 0.f, false);
}

#undef LOCTEXT_NAMESPACE
