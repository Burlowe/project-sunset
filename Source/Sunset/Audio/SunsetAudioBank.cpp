#include "Audio/SunsetAudioBank.h"
#include "Audio/SunsetMix.h"
#include "Sunset.h"
#include "AudioDevice.h"
#include "AudioMixerBlueprintLibrary.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundSubmix.h"
#include "Sound/SoundWave.h"
#include "SubmixEffects/AudioMixerSubmixEffectDynamicsProcessor.h"
#include "SubmixEffects/AudioMixerSubmixEffectEQ.h"
#include "SubmixEffects/AudioMixerSubmixEffectReverb.h"

namespace SunsetAudioParts
{
	/** The mixer lives as long as the process: the audio device keeps pointers to it across level changes. */
	struct FMixer
	{
		USoundSubmix* Master = nullptr; USoundSubmix* Bus[int32(ESunsetBus::Num)] = {}; USoundSubmix* Reverb = nullptr;
		USubmixEffectReverbPreset* Room = nullptr; USubmixEffectSubmixEQPreset* Tone[2] = {}; USubmixEffectDynamicsProcessorPreset* Limiter = nullptr;
		float Sent[int32(ESunsetBus::Num)] = { -1, -1, -1, -1 }, RoomSize = -1.f, Muffle = -1.f; uint32 Device = MAX_uint32;
	};
	static FMixer Mix;

	template <class T> T* Keep(const TCHAR* Name) { T* O = NewObject<T>(GetTransientPackage(), Name); O->AddToRoot(); return O; }

	double Num(const TSharedPtr<FJsonObject>& O, const TCHAR* K, double D = 0) { double V = D; O->TryGetNumberField(K, V); return V; }
	FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* K) { FString V; O->TryGetStringField(K, V); return V; }
	bool Flag(const TSharedPtr<FJsonObject>& O, const TCHAR* K) { bool V = false; O->TryGetBoolField(K, V); return V; }

	/** Real distance law (6 dB for every doubling) with a soft end at the reach, instead of a straight line. */
	USoundAttenuation* MakeFalloff(UObject* Outer, const TSharedPtr<FJsonObject>& O)
	{
		USoundAttenuation* A = NewObject<USoundAttenuation>(Outer); FSoundAttenuationSettings& S = A->Attenuation; const float Inner = Num(O, TEXT("inner"), 2) * 100, Reach = Num(O, TEXT("reach"), 50) * 100;
		S.bAttenuate = true; S.bSpatialize = true; S.DistanceAlgorithm = EAttenuationDistanceModel::Custom; S.AttenuationShape = EAttenuationShape::Sphere; S.AttenuationShapeExtents = FVector(Inner, 0, 0); S.FalloffDistance = Reach - Inner;
		FRichCurve* C = S.CustomAttenuationCurve.GetRichCurve();
		for (int32 I = 0; I <= 16; ++I)
		{
			const float X = FMath::Square(I / 16.f), D = Inner + X * (Reach - Inner), G = FMath::Pow(Inner / D, 0.92f) * (1.f - FMath::SmoothStep(0.55f, 1.f, X)); C->SetKeyInterpMode(C->AddKey(X, G), RCIM_Linear);
		}
		S.bAttenuateWithLPF = true; S.AbsorptionMethod = EAirAbsorptionMethod::Linear; S.LPFRadiusMin = Num(O, TEXT("dark_from")) * 100; S.LPFRadiusMax = Num(O, TEXT("dark_to")) * 100; S.LPFFrequencyAtMin = 20000; S.LPFFrequencyAtMax = Num(O, TEXT("dark_hz"), 3000); S.bEnableLogFrequencyScaling = true; S.HPFFrequencyAtMin = S.HPFFrequencyAtMax = 0;
		S.NonSpatializedRadiusStart = Inner * 0.6f; S.NonSpatializedRadiusEnd = Inner * 0.25f; S.bEnableReverbSend = false;		// the way to our own reverb is set on each wave, see LoadWaves
		S.bEnableOcclusion = Flag(O, TEXT("walls")); S.OcclusionTraceChannel = ECC_Visibility; S.OcclusionLowPassFilterFrequency = 1900.f; S.OcclusionVolumeAttenuation = 0.55f; S.OcclusionInterpolationTime = 0.25f; S.bUseComplexCollisionForOcclusion = false;
		return A;
	}
}

using SunsetAudioParts::Mix;

void USunsetAudioBank::MakeMixer(UWorld* World)
{
	using namespace SunsetAudioParts;
	FAudioDeviceHandle Device = World->GetAudioDevice(); if (!Device) return;
	if (!Mix.Master)
	{
		Mix.Master = Keep<USoundSubmix>(TEXT("SunsetMaster")); const TCHAR* Names[] = { TEXT("SunsetMusic"), TEXT("SunsetEffects"), TEXT("SunsetAmbience"), TEXT("SunsetUi") };
		for (int32 I = 0; I < int32(ESunsetBus::Num); ++I) { Mix.Bus[I] = Keep<USoundSubmix>(Names[I]); Mix.Bus[I]->SetParentSubmix(Mix.Master, false); }
		Mix.Reverb = Keep<USoundSubmix>(TEXT("SunsetReverb")); Mix.Reverb->SetParentSubmix(Mix.Bus[int32(ESunsetBus::Effects)], false);
		Mix.Limiter = Keep<USubmixEffectDynamicsProcessorPreset>(TEXT("SunsetLimiter")); FSubmixEffectDynamicsProcessorSettings L; L.DynamicsProcessorType = ESubmixEffectDynamicsProcessorType::Limiter; L.ThresholdDb = -2.5f; L.KneeBandwidthDb = 3.f; L.LookAheadMsec = 5.f; L.AttackTimeMsec = 1.f; L.ReleaseTimeMsec = 90.f; L.LinkMode = ESubmixEffectDynamicsChannelLinkMode::Peak; Mix.Limiter->SetSettings(L); Mix.Master->SubmixEffectChain.Add(Mix.Limiter);
		Mix.Room = Keep<USubmixEffectReverbPreset>(TEXT("SunsetRoom")); Mix.Reverb->SubmixEffectChain.Add(Mix.Room);
		for (int32 I = 0; I < 2; ++I) { Mix.Tone[I] = Keep<USubmixEffectSubmixEQPreset>(I ? TEXT("SunsetToneAmbience") : TEXT("SunsetToneEffects")); Mix.Bus[int32(I ? ESunsetBus::Ambience : ESunsetBus::Effects)]->SubmixEffectChain.Add(Mix.Tone[I]); }
	}
	SetRoom(0.5f); SetMuffle(0.f);
	if (Mix.Device == Device.GetDeviceID()) return;
	Mix.Device = Device.GetDeviceID(); for (float& S : Mix.Sent) S = -1.f;
	Device->RegisterSoundSubmix(Mix.Master, true); for (USoundSubmix* B : Mix.Bus) Device->RegisterSoundSubmix(B, true); Device->RegisterSoundSubmix(Mix.Reverb, true);
}

USoundSubmix* USunsetAudioBank::Submix(ESunsetBus Bus) { return Mix.Bus[int32(Bus)]; }
USoundSubmix* USunsetAudioBank::Master() { return Mix.Master; }

void USunsetAudioBank::SetBus(const UObject* World, ESunsetBus Bus, float Volume)
{
	float& Sent = Mix.Sent[int32(Bus)]; if (!Mix.Master || FMath::Abs(Volume - Sent) < 0.002f) return;
	Sent = Volume; Mix.Bus[int32(Bus)]->SetSubmixOutputVolume(World, FMath::Clamp(Volume, 0.f, 1.f));
}

void USunsetAudioBank::SetRoom(float Size)
{
	if (!Mix.Room || FMath::Abs(Size - Mix.RoomSize) < 0.06f) return; Mix.RoomSize = Size;
	FSubmixEffectReverbSettings S; const float Street = FMath::Clamp(Size, 0.f, 1.f), Hall = FMath::Clamp(Size - 1.f, 0.f, 1.f);
	S.WetLevel = 0.10f + 0.26f * Street + 0.24f * Hall; S.DryLevel = 0.f; S.DecayTime = 0.7f + 0.7f * Street + 1.5f * Hall; S.LateDelay = 0.02f + 0.03f * Street; S.ReflectionsDelay = 0.008f + 0.02f * Street; S.ReflectionsGain = 0.10f + 0.35f * Street; S.DecayHFRatio = 0.62f; S.GainHF = 0.55f; S.LateGain = 1.f; S.Density = 0.9f; S.Diffusion = 0.9f; S.AirAbsorptionGainHF = 0.985f; S.Gain = 0.5f; Mix.Room->SetSettings(S);
}

void USunsetAudioBank::SetMuffle(float Amount)
{
	if (!Mix.Tone[0] || FMath::Abs(Amount - Mix.Muffle) < 0.02f) return; Mix.Muffle = Amount;
	for (int32 I = 0; I < 2; ++I)
	{
		FSubmixEffectSubmixEQSettings S; const float Depth = I ? 1.f : 0.25f;	// the own engine is on the effects bus, so that one keeps most of its highs
		for (float F : { 3200.f, 7000.f, 12500.f }) { FSubmixEffectEQBand B; B.Frequency = F; B.Bandwidth = 1.6f; B.GainDb = -11.f * Amount * Depth; B.bEnabled = Amount > 0.01f; S.EQBands.Add(B); }
		Mix.Tone[I]->SetSettings(S);
	}
}

void USunsetAudioBank::Load(UWorld* World)
{
	using namespace SunsetAudioParts;
	FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/sounds.json");
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) { UE_LOG(LogSunset, Warning, TEXT("[audio] table missing or broken: %s"), *Path); return; }
	MakeMixer(World);
	TMap<FString, USoundAttenuation*> Falloffs; TMap<FString, USoundConcurrency*> Groups; TMap<FString, FVector4f> Reach;
	for (const auto& P : Root->GetObjectField(TEXT("falloff"))->Values) { const TSharedPtr<FJsonObject>* O; if (P.Value->TryGetObject(O)) { Falloffs.Add(FString(P.Key), MakeFalloff(this, *O)); Reach.Add(FString(P.Key), FVector4f(Num(*O, TEXT("inner")) * 100, Num(*O, TEXT("reach")) * 100, Num(*O, TEXT("reverb_near")), Num(*O, TEXT("reverb_far")))); } }
	for (const auto& P : Root->GetObjectField(TEXT("groups"))->Values)
	{
		const TSharedPtr<FJsonObject> O = P.Value->AsObject(); USoundConcurrency* C = NewObject<USoundConcurrency>(this); const FString Rule = Str(O, TEXT("rule")); C->Concurrency.MaxCount = int32(Num(O, TEXT("max"), 8)); C->Concurrency.VoiceStealReleaseTime = 0.05f; C->Concurrency.RetriggerTime = 0.f;
		C->Concurrency.ResolutionRule = Rule == TEXT("new") ? EMaxConcurrentResolutionRule::PreventNew : Rule == TEXT("old") ? EMaxConcurrentResolutionRule::StopOldest : EMaxConcurrentResolutionRule::StopFarthestThenOldest; Groups.Add(FString(P.Key), C);
	}
	for (const auto& P : Root->GetObjectField(TEXT("alias"))->Values) Alias.Add(FName(*FString(P.Key)), FName(*P.Value->AsString()));
	for (const auto& V : Root->GetArrayField(TEXT("stations"))) { const TSharedPtr<FJsonObject> O = V->AsObject(); FSunsetStation S; S.Id = FName(*Str(O, TEXT("id"))); S.Name = FText::FromString(Str(O, TEXT("name"))); for (const auto& T : O->GetArrayField(TEXT("tracks"))) S.Tracks.Add(FName(*T->AsString())); Stations.Add(S); }
	for (const auto& V : Root->GetArrayField(TEXT("sounds")))
	{
		const TSharedPtr<FJsonObject> O = V->AsObject(); FSunsetSound S; S.Name = FName(*Str(O, TEXT("name"))); const FString Bus = Str(O, TEXT("bus")), Fall = Str(O, TEXT("falloff"));
		for (const auto& F : O->GetArrayField(TEXT("files"))) S.Files.Add(F->AsString()); for (const auto& F : O->GetArrayField(TEXT("gain"))) S.Gain.Add(F->AsNumber()); for (const auto& F : O->GetArrayField(TEXT("seconds"))) S.Seconds.Add(F->AsNumber());
		S.Bus = Bus == TEXT("music") ? ESunsetBus::Music : Bus == TEXT("ambience") ? ESunsetBus::Ambience : Bus == TEXT("ui") ? ESunsetBus::Ui : ESunsetBus::Effects; S.bLoop = Flag(O, TEXT("loop")); S.bStereo = Flag(O, TEXT("stereo")); S.Pitch = Num(O, TEXT("pitch")); S.Vol = Num(O, TEXT("vol")); S.Rpm = Num(O, TEXT("rpm")); S.Title = FText::FromString(Str(O, TEXT("title")));
		if (USoundAttenuation** A = Falloffs.Find(Fall)) { S.Falloff = *A; S.Room = Reach[Fall]; S.Reach = S.Room.Y; } if (USoundConcurrency** C = Groups.Find(Str(O, TEXT("group")))) S.Group = *C;
		Index.Add(S.Name, Sounds.Add(MoveTemp(S)));
	}
	TArray<FSoftObjectPath> Paths;
	for (const FSunsetSound& S : Sounds) for (const FString& F : S.Files) { const FString Package = TEXT("/Game/Sunset/Audio/") + F; if (FPackageName::DoesPackageExist(Package)) Paths.Add(FSoftObjectPath(Package + TEXT(".") + F)); else ++Missing; }
	if (Missing) UE_LOG(LogSunset, Warning, TEXT("[audio] %d of %d sound files are not imported yet; they stay silent"), Missing, Missing + Paths.Num());
	if (Paths.Num()) Handle = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths, FStreamableDelegate::CreateUObject(this, &USunsetAudioBank::LoadWaves)); else bReady = true;
}

void USunsetAudioBank::LoadWaves()
{
	int32 N = 0;
	for (FSunsetSound& S : Sounds)
	{
		S.Waves.Reset(); TArray<float> G, L;
		for (int32 I = 0; I < S.Files.Num(); ++I) if (USoundWave* W = FindObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Sunset/Audio/%s.%s"), *S.Files[I], *S.Files[I])))
		{
			W->SoundSubmixObject = Mix.Bus[int32(S.Bus)]; W->bLooping = S.bLoop; if (S.bLoop) W->VirtualizationMode = EVirtualizationMode::PlayWhenSilent; W->Priority = S.Bus == ESunsetBus::Music || S.Bus == ESunsetBus::Ui ? 90.f : S.bLoop ? 40.f : 20.f;
			W->SoundSubmixSends.Reset(); if (S.Room.W > 0.f) { FSoundSubmixSendInfo& R = W->SoundSubmixSends.AddDefaulted_GetRef(); R.SoundSubmix = Mix.Reverb; R.SendLevelControlMethod = ESendLevelControlMethod::Linear; R.MinSendDistance = S.Room.X; R.MaxSendDistance = S.Room.Y * 0.5f; R.MinSendLevel = S.Room.Z; R.MaxSendLevel = S.Room.W; }
			S.Waves.Add(W); G.Add(S.Gain[I] * SunsetMix::Headroom * (S.bStereo ? 1.f : SunsetMix::MonoSplit)); L.Add(S.Seconds[I]); ++N;
		}
		S.Gain = G; S.Seconds = L;
	}
	bReady = true; UE_LOG(LogSunset, Display, TEXT("[audio] %d sounds in %d files ready"), Sounds.Num(), N);
}

FSunsetSound* USunsetAudioBank::Find(FName Name)
{
	if (const int32* I = Index.Find(Name)) return &Sounds[*I];
	if (const FName* A = Alias.Find(Name)) if (const int32* I = Index.Find(*A)) return &Sounds[*I];
	if (Name.ToString().StartsWith(TEXT("step_"))) if (const int32* I = Index.Find(TEXT("step_concrete"))) return &Sounds[*I];
	if (Index.Num() && !Unknown.Contains(Name)) { Unknown.Add(Name); UE_LOG(LogSunset, Warning, TEXT("[audio] unknown sound: %s"), *Name.ToString()); }
	return nullptr;
}

int32 USunsetAudioBank::Pick(FSunsetSound& S) const
{
	const int32 N = S.Waves.Num(); if (N < 2) return S.Last = N - 1;
	int32 I = FMath::RandRange(0, N - 2); if (S.Last >= 0 && I >= S.Last) ++I; return S.Last = I;
}

void FSunsetLoop::Drive(UObject* Outer, USunsetAudioBank* Bank, FName Sound, float Target, float WantedPitch, const FVector* Where, float Dt, float Speed, float Lowpass, bool bRandomStart, float StartAt)
{
	if (IsOn() && Playing != Sound) Stop(0.15f);
	if (!IsOn())
	{
		if (Target < 0.004f) return;
		FSunsetSound* S = Bank->Find(Sound); if (!S || !S->Has()) return;
		if (!C)
		{
			const UWorld* World = Outer->GetWorld(); C = NewObject<UAudioComponent>(World->GetWorldSettings()); C->bAutoDestroy = false; C->bAutoActivate = false; C->bStopWhenOwnerDestroyed = true; C->RegisterComponentWithWorld(const_cast<UWorld*>(World));
		}
		C->SetSound(S->Waves[0]); C->bAllowSpatialization = S->Falloff != nullptr; C->AttenuationSettings = S->Falloff; Gain = S->Gain[0]; Playing = Sound; Volume = 0.f; Silent = 0.f; SentVolume = SentPitch = -1.f; SentLowpass = 0.f; SentWhere = FVector(1e9);
		C->bIsUISound = S->Bus == ESunsetBus::Music || S->Bus == ESunsetBus::Ambience; C->bIsMusic = S->Bus == ESunsetBus::Music;	// these go on, turned down, while the game is paused
		if (Where) { C->SetWorldLocation(*Where); SentWhere = *Where; }
		C->SetVolumeMultiplier(0.0001f); C->SetPitchMultiplier(WantedPitch); SentPitch = WantedPitch; C->Play(StartAt >= 0.f ? StartAt : bRandomStart ? FMath::FRand() * S->Length() * 0.95f : 0.f);
	}
	Volume = FMath::FInterpConstantTo(Volume, Target, Dt, Speed); Pitch = WantedPitch;
	Silent = Volume < 0.004f ? Silent + Dt : 0.f; if (Silent > 0.6f && Target < 0.004f) { Stop(0.02f); return; }
	if (FMath::Abs(Volume - SentVolume) > 0.004f || (Volume < 0.004f && SentVolume > 0.004f)) { SentVolume = Volume; C->SetVolumeMultiplier(FMath::Max(0.0001f, Volume * Gain)); }
	if (FMath::Abs(WantedPitch - SentPitch) > 0.002f) { SentPitch = WantedPitch; C->SetPitchMultiplier(FMath::Clamp(WantedPitch, 0.2f, 4.f)); }
	if (Where && FVector::DistSquared(*Where, SentWhere) > 25.f) { SentWhere = *Where; C->SetWorldLocation(*Where); }
	if (FMath::Abs(Lowpass - SentLowpass) > 0.03f * FMath::Max(SentLowpass, 100.f)) { C->SetLowPassFilterEnabled(Lowpass > 0.f); if (Lowpass > 0.f) C->SetLowPassFilterFrequency(Lowpass); SentLowpass = Lowpass; }
}

void FSunsetLoop::Stop(float Fade)
{
	if (C && IsOn()) { if (Fade > 0.03f && Volume > 0.004f && C->IsActive()) { C->bAutoDestroy = true; C->FadeOut(Fade, 0.f); C = nullptr; } else C->Stop(); }	// a fading voice is let go and removes itself: the next sound gets a new one
	Playing = NAME_None; Volume = 0.f;
}
