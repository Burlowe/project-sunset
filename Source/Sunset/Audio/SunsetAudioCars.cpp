#include "Audio/SunsetAudio.h"
#include "Audio/SunsetAudioPeers.h"
#include "Audio/SunsetMix.h"
#include "Camera/PlayerCameraManager.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

namespace SunsetAudioCars
{
	/** How a model sounds: which engine recording set, pitch, brightness (Hz, 0 open), loudness, horn. A row "engine" in vehicles.json wins. */
	struct FVoice { FName Engine; float Pitch, Dark, Loud; FName Horn; };
	static const FVoice& VoiceOf(const ASunsetVehicle* Car)
	{
		static const TMap<FName, FVoice> Models = {
			{ TEXT("meridian"), { TEXT("sedan"), 1.00f, 0, 0.90f, TEXT("horn_sedan_loop") } }, { TEXT("taxi"), { TEXT("sedan"), 0.95f, 7000, 0.90f, TEXT("horn_sedan_loop") } },
			{ TEXT("strix"), { TEXT("v8"), 1.10f, 0, 1.25f, TEXT("horn_sport_loop") } }, { TEXT("ridgeback"), { TEXT("v8"), 0.88f, 5200, 0.90f, TEXT("horn_truck_loop") } },
			{ TEXT("police"), { TEXT("v8"), 0.97f, 8000, 1.00f, TEXT("horn_sedan_loop") } }, { TEXT("pico"), { TEXT("small4"), 1.05f, 0, 0.85f, TEXT("horn_small_loop") } },
			{ TEXT("hauler"), { TEXT("diesel"), 0.96f, 0, 1.00f, TEXT("horn_truck_loop") } }, { TEXT("drover"), { TEXT("diesel"), 1.08f, 0, 1.00f, TEXT("horn_truck_loop") } } };
		static const TMap<FName, FName> Classes = { { TEXT("sport"), TEXT("strix") }, { TEXT("suv"), TEXT("ridgeback") }, { TEXT("van"), TEXT("hauler") }, { TEXT("pickup"), TEXT("drover") }, { TEXT("hatch"), TEXT("pico") }, { TEXT("police"), TEXT("police") }, { TEXT("taxi"), TEXT("taxi") } };
		const FSunsetVehicleSpec& S = Car->GetSpec(); if (const FVoice* V = Models.Find(S.Id)) return *V;
		if (const FName* C = Classes.Find(S.Class)) return Models[*C]; return Models[TEXT("meridian")];
	}
	/** The loops of one engine with their rpm, once per process. */
	struct FEngineSet { TArray<FName> On, Off; TArray<float> Rpm; FName Start, Stop; };
	static const FEngineSet& EngineSet(USunsetAudioBank* Bank, FName Kind)
	{
		static TMap<FName, FEngineSet> Sets; if (const FEngineSet* S = Sets.Find(Kind)) return *S;
		FEngineSet S; const FString K = Kind.ToString(); S.Start = FName(*FString::Printf(TEXT("engine_%s_start"), *K)); S.Stop = FName(*FString::Printf(TEXT("engine_%s_stop"), *K));
		for (int32 I = 1; I <= 12; ++I)
		{
			const FName On(*FString::Printf(TEXT("engine_%s_on_%d"), *K, I)); const int32* Row = Bank->All().Find(On); if (!Row) break;
			S.On.Add(On); S.Off.Add(FName(*FString::Printf(TEXT("engine_%s_off_%d"), *K, I))); S.Rpm.Add(Bank->Sounds[*Row].Rpm);
		}
		return Sets.Add(Kind, S);
	}
}

void FSunsetCarVoice::StopAll(float Fade)
{
	for (int32 I = 0; I < 2; ++I) { On[I].Stop(Fade); Off[I].Stop(Fade); Slot[I] = INDEX_NONE; } Roll.Stop(Fade); Wet.Stop(Fade); Skid.Stop(Fade); Horn.Stop(FMath::Min(Fade, 0.05f)); Siren.Stop(Fade); Running = 0.f; Rpm = 0.f; Lift = 0.f;
}

/** Four times a second: who is near enough to be heard. Sirens count as much nearer than they are; the own car is always first. */
void USunsetAudio::AssignCars()
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); ASunsetVehicle* Own = C ? C->GetVehicle() : nullptr; TArray<TPair<float, ASunsetVehicle*>, TInlineAllocator<128>> Near;
	for (ASunsetVehicle* V : SunsetPeers::AllCars(GetWorld()))
	{
		if (!IsValid(V)) continue; if (V == Own) { Near.Emplace(-1.f, V); continue; }
		const float D = FVector::Dist(V->GetActorLocation(), Ear); const bool bLoud = V->IsSirenOn() || V->IsHornOn(); if (D > (V->IsSirenOn() ? SunsetMix::SirenReach : SunsetMix::CarReach)) continue;
		if (!bLoud && V->GetMode() == ESunsetVehicleMode::Parked) continue; if (!bLoud && V->IsWrecked()) continue;
		if (!bLoud && V->GetMode() == ESunsetVehicleMode::Physics && !V->GetDriver() && V->GetSkid01() < 0.05f && FMath::Abs(V->GetSpeedKmh()) < 3.f) continue;
		Near.Emplace(bLoud ? D * 0.25f : D, V);
	}
	Near.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; }); if (Near.Num() > Cars.Num()) Near.SetNum(Cars.Num());
	for (FSunsetCarVoice& V : Cars) if (!V.Car.IsValid() || !Near.ContainsByPredicate([&V](const auto& N) { return N.Value == V.Car.Get(); })) { if (V.Slot[0] != INDEX_NONE || V.Roll.IsOn() || V.Siren.IsOn() || V.Horn.IsOn() || V.Skid.IsOn()) V.StopAll(0.25f); V.Car = nullptr; }
	for (const auto& N : Near) if (!FindCar(N.Value)) if (FSunsetCarVoice* V = Cars.FindByPredicate([](const FSunsetCarVoice& Q) { return !Q.Car.IsValid(); }))
	{
		V->Car = N.Value; V->LastSpeed = N.Value->GetSpeedKmh(); V->Speed = V->LastSpeed; V->Accel = V->Load = 0.f; V->Hold = 0.f; V->PseudoGear = 1; V->Gear = N.Value->GetGear(); V->SirenClock = FMath::FRand() * 13.f;
	}
	for (FSunsetCarVoice& V : Cars) V.bOwn = Own && V.Car.Get() == Own;
	if (Own) OwnGround = GroundAt(Own->GetActorLocation());
}

const FSunsetCarVoice* USunsetAudio::FindCar(const ASunsetVehicle* Car) const { return Cars.FindByPredicate([Car](const FSunsetCarVoice& V) { return V.Car.Get() == Car; }); }

void USunsetAudio::TickCars(float Dt)
{
	const double Now = GetWorld()->GetTimeSeconds(); if (Now >= NextAssign) { NextAssign = Now + 0.25; AssignCars(); }
	for (FSunsetCarVoice& V : Cars) if (V.Car.IsValid()) DriveCar(V, Dt);
}

void USunsetAudio::DriveCar(FSunsetCarVoice& V, float Dt)
{
	using namespace SunsetAudioCars;
	ASunsetVehicle* Car = V.Car.Get(); const FVoice& Voice = VoiceOf(Car); const FEngineSet& Set = EngineSet(Bank, Voice.Engine); const int32 N = Set.Rpm.Num();
	const FVector P = Car->GetActorLocation() + FVector(0, 0, 50); const FVector To = (Ear - P).GetSafeNormal(); const float Speed = Car->GetSpeedKmh(), Fast = FMath::Abs(Speed);
	V.Accel = FMath::FInterpTo(V.Accel, (Fast - FMath::Abs(V.LastSpeed)) / FMath::Max(Dt, 0.005f), Dt, 4.f); V.LastSpeed = Speed; V.Speed = Fast;
	// Doppler from both movements along the line between car and ear; the own car stays as it is
	const float Doppler = V.bOwn ? 1.f : FMath::Clamp((SunsetMix::SpeedOfSound - float(EarVelocity | To)) / (SunsetMix::SpeedOfSound - float(Car->GetVelocity() | To)), 0.72f, 1.38f);
	const float Closed = V.bOwn ? 0.f : InCar * 7500.f;							// other cars through the own windows
	const bool bRuns = SunsetPeers::EngineRuns(Car);
	V.Hold = FMath::Max(0.f, V.Hold - Dt); V.Running = FMath::FInterpConstantTo(V.Running, bRuns && V.Hold <= 0.f ? 1.f : 0.f, Dt, bRuns ? 1.8f : 5.f);

	if (N >= 2)
	{
		// engine speed: the car knows it, or it is guessed from the road speed with five gears
		float R01 = Car->GetRpm01(), Foot = Car->GetThrottle(); const float Idle = Set.Rpm[0], Top = Set.Rpm.Last() * 1.04f;
		if (R01 <= 0.001f && (Car->GetMode() == ESunsetVehicleMode::Kinematic || Fast > 4.f))
		{
			static const float GearTop[] = { 0, 42, 74, 112, 158, 230 }; const float F = Fast / GearTop[V.PseudoGear];
			if (F > (V.Accel > 6.f ? 0.80f : 0.62f) && V.PseudoGear < 5) ++V.PseudoGear; else if (V.PseudoGear > 1 && Fast / GearTop[V.PseudoGear - 1] < 0.50f) --V.PseudoGear;
			R01 = FMath::Max(0.f, 0.04f + 0.86f * Fast / GearTop[V.PseudoGear] - 0.05f); if (Fast < 4.f) R01 = 0.f; Foot = FMath::Clamp(0.18f + V.Accel * 0.075f, 0.f, 1.f) * (Fast > 2.f || V.Accel > 1.f ? 1.f : 0.f);
		}
		const bool bBrakes = Foot * Speed < -0.5f; const float WantLoad = bBrakes ? 0.f : FMath::Clamp(FMath::Abs(Foot), 0.f, 1.f), WantRpm = Idle + FMath::Clamp(R01, 0.f, 1.05f) * (Top - Idle);
		if (V.Rpm <= 0.f) V.Rpm = WantRpm; V.Rpm = FMath::FInterpTo(V.Rpm, WantRpm, Dt, WantRpm > V.Rpm ? SunsetMix::RpmUp : SunsetMix::RpmDown);
		const float Before = V.Load; V.Load = FMath::FInterpTo(V.Load, WantLoad, Dt, WantLoad > V.Load ? SunsetMix::LoadUp : SunsetMix::LoadDown);
		const float Rev = (V.Rpm - Idle) / (Top - Idle);
		if (V.bOwn)
		{
			if (Car->GetGear() != V.Gear) { if (V.Gear > 0 && Fast > 5.f) Play(TEXT("car_shift"), P, 0.8f, Car); V.Gear = Car->GetGear(); }
			V.Lift = Before > 0.6f && Rev > 0.55f ? 0.35f : FMath::Max(0.f, V.Lift - Dt);			// foot off at high revs: the sport exhaust crackles
			if (Voice.Engine == TEXT("v8") && V.Lift > 0.f && V.Lift < 0.35f && V.Load < 0.25f) { V.Lift = 0.f; if (FMath::FRand() < 0.6f) Play(TEXT("exhaust_pop"), P - Car->GetActorForwardVector() * 200.f, 0.35f + 0.5f * Rev, Car); }
		}
		int32 A = 0; while (A < N - 2 && V.Rpm > Set.Rpm[A + 1]) ++A;
		const float X = FMath::Clamp((V.Rpm - Set.Rpm[A]) / (Set.Rpm[A + 1] - Set.Rpm[A]), 0.f, 1.f), Pitch = Voice.Pitch * Doppler * (Car->IsWrecked() ? 0.9f : 1.f), Health = Car->GetHealth01(), Rough = Health < 0.35f ? 1.f + 0.03f * FMath::Sin(GetWorld()->GetTimeSeconds() * 31.f) * FMath::FRand() : 1.f;
		const float Loud = Voice.Loud * V.Running * (V.bOwn ? 1.f : SunsetMix::OtherEngine) * FMath::Lerp(SunsetMix::EngineIdle, SunsetMix::EngineFull, FMath::Clamp(0.55f * Rev + 0.45f * V.Load, 0.f, 1.f)), OnGain = FMath::Sqrt(V.Load), OffGain = FMath::Sqrt(1.f - V.Load);
		const float Dark = FMath::Min(Voice.Dark > 0.f ? Voice.Dark : 20000.f, Closed > 0.f && InCar > 0.1f ? Closed : 20000.f), Lp = Dark < 19000.f ? Dark : 0.f; const FVector Tail = P - Car->GetActorForwardVector() * (V.bOwn ? 120.f : 90.f);
		for (int32 I = 0; I < 2; ++I)
		{
			// even engine speeds always on voice 0, odd ones on voice 1: moving up one step only exchanges the silent voice
			const int32 Step = (A % 2 == I) ? A : A + 1; const float W = FMath::Sin((Step == A ? 1.f - X : X) * HALF_PI), Q = V.Rpm / Set.Rpm[Step] * Pitch * Rough; V.Slot[I] = Step;
			V.On[I].Drive(this, Bank, Set.On[Step], Loud * W * OnGain, Q, &Tail, Dt, 14.f, Lp); V.Off[I].Drive(this, Bank, Set.Off[Step], Loud * W * OffGain, Q, &Tail, Dt, 14.f, Lp);
		}
	}

	// kerbs and landings: the body gets a sudden push upwards
	const float Vz = float(Car->GetVelocity().Z), Push = Vz - V.RideZ; V.RideZ = FMath::FInterpTo(V.RideZ, Vz, Dt, 12.f); V.KerbRest -= Dt;
	if (V.bOwn && Push > SunsetMix::KerbPush && V.KerbRest <= 0.f && Fast > 6.f) { V.KerbRest = 0.17f; Play(TEXT("kerb"), P, FMath::Clamp(Push / (SunsetMix::KerbPush * 4.f), 0.25f, 1.2f), Car); }

	// tyres on the road: louder with speed, sand and wet ground sound different
	const USunsetSky* Sky = USunsetSky::Get(this); const float Wet = Sky ? Sky->GetWetness() : 0.f, Own = V.bOwn ? SunsetMix::OwnTyres : SunsetMix::OtherTyres, Rolling = FMath::Clamp(FMath::Pow(Fast / 95.f, 1.3f), 0.f, 1.3f); const FName Under = V.bOwn ? OwnGround : FName(TEXT("asphalt")); const bool bSoft = Under == TEXT("sand") || Under == TEXT("grass");
	const FName RollName = Under == TEXT("sand") ? TEXT("tyre_sand_loop") : Under == TEXT("grass") || Under == TEXT("gravel") ? TEXT("tyre_gravel_loop") : TEXT("tyre_asphalt_loop"); const float LpCar = Closed > 0.f && InCar > 0.1f ? Closed : 0.f;
	V.Roll.Drive(this, Bank, RollName, Rolling * Own * (bSoft ? 1.5f : 1.f - 0.4f * Wet), (0.72f + 0.55f * FMath::Min(Fast / 130.f, 1.2f)) * Doppler, &P, Dt, 5.f, LpCar);
	V.Wet.Drive(this, Bank, TEXT("tyre_wet_loop"), bSoft ? 0.f : Rolling * Own * Wet, (0.85f + 0.3f * FMath::Min(Fast / 130.f, 1.2f)) * Doppler, &P, Dt, 4.f, LpCar);
	const float Slide = Car->GetSkid01(), Squeal = bSoft ? 0.f : FMath::SmoothStep(0.12f, 0.75f, Slide) * FMath::Clamp(Fast / 22.f, 0.f, 1.f) * (1.f - 0.75f * Wet); const bool bLocked = Slide > 0.7f && Car->GetThrottle() * Speed < 0.f;
	V.ChirpRest -= Dt; if (Squeal > 0.3f && V.ChirpRest <= 0.f && (!V.Skid.IsOn() || V.Skid.Volume < 0.12f)) Play(TEXT("tyre_chirp"), P, 0.3f + 0.5f * Slide, Car); if (Squeal > 0.12f) V.ChirpRest = 0.7f;		// the tyre lets go: only at the start of a slide
	V.Skid.Drive(this, Bank, V.Skid.IsOn() ? V.Skid.Playing : bLocked ? FName(TEXT("tyre_skid_loop")) : FName(TEXT("tyre_squeal_loop")), Squeal, (0.88f + 0.16f * FMath::Min(Fast / 90.f, 1.3f) + 0.05f * Slide) * Doppler, &P, Dt, 9.f, LpCar);

	const FVector Nose = P + Car->GetActorForwardVector() * 160.f; V.Horn.Drive(this, Bank, Voice.Horn, Car->IsHornOn() && !Car->IsWrecked() ? 1.f : 0.f, Doppler, &Nose, Dt, 30.f, LpCar, true);
	// siren: mostly the slow wail, the quick yelp near the prey and for a few seconds now and then
	const FVector Roof = P + FVector(0, 0, 110); float Siren = 0.f; FName SirenName = V.Siren.IsOn() ? V.Siren.Playing : FName(TEXT("siren_wail_loop"));
	if (Car->IsSirenOn() && !Car->IsWrecked()) { V.SirenClock += Dt; Siren = 1.f; const bool bYelp = FMath::Fmod(V.SirenClock, 13.f) > (FVector::DistSquared(P, Ear) < FMath::Square(4500.f) ? 5.f : 9.5f); SirenName = bYelp ? TEXT("siren_yelp_loop") : TEXT("siren_wail_loop"); }
	V.Siren.Drive(this, Bank, SirenName, Siren, Doppler, &Roof, Dt, 12.f, LpCar, true);
}

void USunsetAudio::OnEntered(ASunsetVehicle* Vehicle)
{
	if (!Vehicle || !Bank || !Bank->IsReady()) return; NextAssign = 0; const FVector P = Vehicle->GetActorLocation() + FVector(0, 0, 50);
	AssignCars(); if (FSunsetCarVoice* V = Cars.FindByPredicate([Vehicle](const FSunsetCarVoice& Q) { return Q.Car.Get() == Vehicle; }); V && V->Running < 0.5f && !Vehicle->IsWrecked()) { Play(SunsetAudioCars::EngineSet(Bank, SunsetAudioCars::VoiceOf(Vehicle).Engine).Start, P, 1.f, Vehicle); V->Hold = 1.15f; }	// the loop takes over while the engine settles
}

void USunsetAudio::OnExited(ASunsetVehicle* Vehicle)
{
	if (Vehicle && Bank && Bank->IsReady() && !Vehicle->IsWrecked()) Play(SunsetAudioCars::EngineSet(Bank, SunsetAudioCars::VoiceOf(Vehicle).Engine).Stop, Vehicle->GetActorLocation() + FVector(0, 0, 50), 1.f, Vehicle);
}
