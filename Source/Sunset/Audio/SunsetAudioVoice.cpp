#include "Audio/SunsetAudio.h"
#include "Audio/SunsetAudioPeers.h"
#include "Audio/SunsetMix.h"
#include "Sunset.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Player/SunsetCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundSubmix.h"
#include "Sound/SoundWave.h"

/**
 * The spoken lines. Content/Data/voices.json names a sound for "speaker|exact line"; a line that is not in it stays silent, so the game runs without the
 * file, without the sounds and with only some of them. All of it stands apart from the other sounds, because its licence does not allow selling the game with it.
 */
namespace SunsetAudioVoice
{
	static TAutoConsoleVariable<bool> CVarVoices(TEXT("sunset.Voices"), true, TEXT("Spoken dialogue. 0: subtitles only."));
	static FString KeyOf(const FText& Speaker, const FText& Line) { return Speaker.ToString() + TEXT("|") + Line.ToString(); }
}

void USunsetAudio::LoadVoices()
{
	FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/voices.json"); if (!FFileHelper::LoadFileToString(Text, *Path)) return;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) { UE_LOG(LogSunset, Warning, TEXT("[audio] broken voice list: %s"), *Path); return; }
	const TSharedPtr<FJsonObject>* O = nullptr; Root->TryGetStringField(TEXT("player"), VoicePlayer);
	if (Root->TryGetObjectField(TEXT("looks"), O)) for (const auto& P : (*O)->Values) VoiceLooks.Add(FString(P.Key), FName(*P.Value->AsString()));
	if (Root->TryGetObjectField(TEXT("lines"), O)) for (const auto& P : (*O)->Values) { const TSharedPtr<FJsonObject> L = P.Value->AsObject(); FSunsetVoiceLine V; double S = 0; if (L && L->TryGetStringField(TEXT("asset"), V.Asset) && L->TryGetNumberField(TEXT("seconds"), S)) { V.Seconds = float(S); VoiceLines.Add(FString(P.Key), V); } }
	UE_LOG(LogSunset, Display, TEXT("[audio] %d spoken lines"), VoiceLines.Num());
}

const FSunsetVoiceLine* USunsetAudio::FindVoice(const FText& Speaker, const FText& Line) const
{
	if (!SunsetAudioVoice::CVarVoices.GetValueOnGameThread()) return nullptr;
	const FSunsetVoiceLine* V = VoiceLines.Find(SunsetAudioVoice::KeyOf(Speaker, Line)); return V && FPackageName::DoesPackageExist(TEXT("/Game/Sunset/Audio/Voice/") + V->Asset) ? V : nullptr;
}

float USunsetAudio::VoiceSeconds(const FText& Speaker, const FText& Line) const { const FSunsetVoiceLine* V = FindVoice(Speaker, Line); return V ? V->Seconds : 0.f; }

bool USunsetAudio::IsSpeaking() const { return VoiceOut && VoiceOut->IsPlaying(); }

void USunsetAudio::StopVoice(float FadeSeconds)
{
	++VoiceSerial; if (VoiceOut) { if (VoiceOut->IsPlaying()) VoiceOut->FadeOut(FMath::Max(FadeSeconds, 0.02f), 0.f); VoiceOut = nullptr; } VoiceShown = 0.f; VoiceFrom = nullptr;
}

/** A subtitle appears: whatever was said before ends, and the voice of this line begins if there is one. */
void USunsetAudio::OnLine(const FText& Speaker, const FText& Line, float Seconds)
{
	StopVoice(0.06f); const FSunsetVoiceLine* V = FindVoice(Speaker, Line); VoiceWho = Speaker.ToString(); if (V && VoiceWho == TEXT("Benny") && MouthOut) { MouthOut->FadeOut(0.12f, 0.f); MouthOut = nullptr; } Duck(FMath::Max(Seconds, V ? V->Seconds : 0.f)); if (!V || !GetWorld()->GetAudioDevice()) return;
	// telephone voices and the player are in the head, everybody else stands somewhere, if he can be found
	const FName* Look = VoiceWho == VoicePlayer || VoiceWho.EndsWith(TEXT(")")) ? nullptr : VoiceLooks.Find(VoiceWho); VoiceFrom = Look ? SunsetPeers::FindSpeaker(GetWorld(), *Look, Ear, SunsetMix::VoiceFind) : nullptr;
	VoiceShown = SunsetPeers::MissionShows(GetWorld(), Line) ? Seconds : 0.f; VoiceAge = 0.f;
	const FString Path = TEXT("/Game/Sunset/Audio/Voice/") + V->Asset + TEXT(".") + V->Asset; const FSoftObjectPath Soft(Path); const int32 Serial = VoiceSerial;
	UAssetManager::GetStreamableManager().RequestAsyncLoad(Soft, FStreamableDelegate::CreateWeakLambda(this, [this, Serial, Soft]() { if (Serial == VoiceSerial) StartVoice(Cast<USoundWave>(Soft.ResolveObject())); }));
}

void USunsetAudio::StartVoice(USoundWave* Wave)
{
	if (!Wave) return; UWorld* World = GetWorld(); Wave->SoundSubmixObject = USunsetAudioBank::Submix(ESunsetBus::Ui); Wave->Priority = 95.f;	// the interface bus: never ducked by the voice itself, never muffled by the car
	if (!VoiceFalloff)
	{
		VoiceFalloff = NewObject<USoundAttenuation>(this); FSoundAttenuationSettings& S = VoiceFalloff->Attenuation; S.bAttenuate = true; S.bSpatialize = true; S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound; S.dBAttenuationAtMax = -40.f; S.AttenuationShape = EAttenuationShape::Sphere;
		S.AttenuationShapeExtents = FVector(SunsetMix::VoiceNear, 0, 0); S.FalloffDistance = SunsetMix::VoiceReach; S.NonSpatializedRadiusStart = 220.f; S.NonSpatializedRadiusEnd = 80.f; S.bEnableReverbSend = false;
	}
	UAudioComponent* C = NewObject<UAudioComponent>(World->GetWorldSettings()); C->bAutoDestroy = true; C->bAutoActivate = false; C->bStopWhenOwnerDestroyed = true; C->RegisterComponentWithWorld(World); C->SetSound(Wave);
	const AActor* A = VoiceFrom.Get(); C->bAllowSpatialization = A != nullptr; C->AttenuationSettings = A ? VoiceFalloff : nullptr; if (A) C->SetWorldLocation(A->GetActorLocation() + FVector(0, 0, 65));
	C->SetVolumeMultiplier(SunsetMix::VoiceGain * SunsetMix::Headroom * SunsetMix::MonoSplit); C->Play(); VoiceOut = C; ++Counts.FindOrAdd(TEXT("voice"));
}

/** A noise of the passenger. While he makes one, or speaks, the next is dropped; only the scream comes through. */
void USunsetAudio::Mouth(const FSunsetSound& S, USoundBase* Wave, float Volume, const FVector& Where, AActor* Source)
{
	if (!SunsetAudioVoice::CVarVoices.GetValueOnGameThread()) return; const bool bNoise = MouthOut && MouthOut->IsPlaying(), bTalks = IsSpeaking() && VoiceWho == TEXT("Benny"), bScream = S.Name == TEXT("benny_scream"); if ((bNoise || bTalks) && !bScream) return;
	if (bNoise) MouthOut->FadeOut(0.04f, 0.f); if (bTalks) StopVoice(0.04f);
	UWorld* World = GetWorld(); UAudioComponent* C = NewObject<UAudioComponent>(World->GetWorldSettings()); C->bAutoDestroy = true; C->bAutoActivate = false; C->bStopWhenOwnerDestroyed = true; C->RegisterComponentWithWorld(World); C->SetSound(Wave); C->bAllowSpatialization = S.Falloff != nullptr; C->AttenuationSettings = S.Falloff;
	MouthFrom = Source; C->SetWorldLocation(Source ? Source->GetActorLocation() + FVector(0, 0, 65) : Where); C->SetVolumeMultiplier(Volume); C->Play(); MouthOut = C; ++Counts.FindOrAdd(S.Name); Duck(S.Length());
}

void USunsetAudio::TickVoice(float Dt)
{
	if (MouthOut) { if (!MouthOut->IsPlaying()) MouthOut = nullptr; else if (const AActor* A = MouthFrom.Get()) MouthOut->SetWorldLocation(A->GetActorLocation() + FVector(0, 0, 65)); }
	if (!VoiceOut) return; if (!VoiceOut->IsPlaying()) { VoiceOut = nullptr; return; }
	if (const AActor* A = VoiceFrom.Get()) VoiceOut->SetWorldLocation(A->GetActorLocation() + FVector(0, 0, 65));
	// the mission took the line away before its time: the player skipped it. When the time is simply over, the sentence may still end.
	VoiceAge += Dt; if (VoiceShown > 0.f && VoiceAge < VoiceShown - 0.2f && !SunsetPeers::MissionTalks(GetWorld())) StopVoice(0.08f);
}
