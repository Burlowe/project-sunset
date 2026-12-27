#include "AI/SunsetWanted.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetPolice.h"
#include "AI/SunsetPoliceRules.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"

#define LOCTEXT_NAMESPACE "SunsetWanted"

USunsetWanted* USunsetWanted::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetWanted>() : nullptr;
}

float USunsetWanted::Now() const { return float(GetWorld()->GetTimeSeconds()); }

void USunsetWanted::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld()) return; bPlay = true; Force = InWorld.GetSubsystem<USunsetPolice>(); for (FVector& V : CarVel) V = FVector::ZeroVector;
	USunsetEvents* E = USunsetEvents::Get(this); if (!E) return;
	E->OnCrime.AddUObject(this, &USunsetWanted::OnCrime); E->OnVehicleCrash.AddUObject(this, &USunsetWanted::OnCrash);
	E->OnPlayerDied.AddWeakLambda(this, [this] { Calls.Reset(); Clear(); });
	E->OnPlayerRespawned.AddWeakLambda(this, [this] { bBusted = false; Calls.Reset(); Clear(); if (Force.IsValid()) Force->PlayerMoved(); });
	E->OnPlayerEnteredVehicle.AddWeakLambda(this, [this](ASunsetVehicle* V)
	{
		if (Stars <= 0 || !V) return; if (IsSeen()) { KnownCar = V; bDisguised = false; return; }
		if (V != KnownCar && !V->bPolice && !bDisguised) { bDisguised = true; if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Notify(LOCTEXT("NewCar", "Polis hâlâ eski aracını arıyor"), ESunsetNotify::Police); }
	});
}

// ------------------------------------------------------------------ what counts
void USunsetWanted::OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh)
{
	const ASunsetCharacter* Me = ASunsetCharacter::Get(this); if (!bPlay || !Me || !V || Me->GetVehicle() != V) return;
	const FVector Dir = Other ? (Other->GetActorLocation() - V->GetActorLocation()).GetSafeNormal2D() : V->GetVelocity().GetSafeNormal2D(); float Into = 0.f; for (const FVector& X : CarVel) Into = FMath::Max(Into, float(X | Dir) * 0.036f);
	Knock.Other = Other; Knock.Into = Into; Knock.Kmh = Kmh; Knock.At = Now(); Knock.Dir = Dir;
	if (Cast<ASunsetVehicle>(Other) && Kmh > 12.f && Into < Kmh * 0.4f) PushedUntil = Now() + 1.1f;		// somebody drove into him: what he hits now is not his doing
}

float USunsetWanted::Weigh(ESunsetCrime Crime, AActor* Victim, FName& OutName)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); const ASunsetVehicle* Car = Cast<ASunsetVehicle>(Victim); const bool bFresh = Now() - Knock.At < 0.3f, bPushed = Now() < PushedUntil; float Scale = 1.f;
	OutName = FName(*StaticEnum<ESunsetCrime>()->GetNameStringByValue(int64(Crime)));
	switch (Crime)
	{
	case ESunsetCrime::HitVehicle:
	{
		if (bPushed) return 0.f; const float Into = bFresh ? Knock.Into : 0.f; if (Into < R.Bump) return 0.f;		// a tiny bump, or the other one did it
		if (Car && Car->bPolice)
		{
			const float His = Force.IsValid() ? float(Force->SpeedBefore(Car) | -Knock.Dir) * 0.036f : 0.f; if (Into < (Stars > 0 ? 24.f : bLenient ? 32.f : 15.f) || Into < His * 1.15f) return 0.f;
			OutName = TEXT("RamPolice"); break;
		}
		Scale = FMath::Clamp(Into / 40.f, 0.4f, 2.f) * (Stars > 0 ? 0.5f : 1.f); break;
	}
	case ESunsetCrime::PropertyDamage: if (bPushed) return 0.f; if (Stars > 0) Scale = 0.4f; break;
	case ESunsetCrime::HitPedestrian: case ESunsetCrime::KilledPedestrian: if (bPushed) return 0.f; break;
	case ESunsetCrime::VehicleTheft: if (Car && Car->bPolice) OutName = TEXT("StealPolice"); else if (Car && !Car->GetDriver()) Scale = 0.75f; break;
	case ESunsetCrime::AssaultedPolice: if (Car) { OutName = TEXT("PropertyDamage"); Scale = 2.f; } else if (bPushed) return 0.f; break;
	case ESunsetCrime::KilledPolice: if (bPushed) return 0.f; break;
	default: break;
	}
	if (Victim && Victim == LastVictim && Now() - LastVictimAt < R.Repeat && Crime != ESunsetCrime::KilledPedestrian && Crime != ESunsetCrime::KilledPolice) Scale *= R.RepeatShare;
	LastVictim = Victim; LastVictimAt = Now(); return R.HeatOf(OutName) * Scale;
}

void USunsetWanted::OnCrime(ESunsetCrime Crime, const FVector& Where, APawn* Offender, AActor* Victim)
{
	ASunsetCharacter* Me = ASunsetCharacter::Get(this); if (!bPlay || !bEnabled || bBusted || !Me || Me->IsDead() || !Offender || (Offender != Me && Offender != Me->GetVehicle())) return;
	FName Name; const float H = Weigh(Crime, Victim, Name); if (H <= 0.f) return; const FSunsetPoliceRules& R = FSunsetPoliceRules::Get();
	const bool bPoliceVictim = Name == TEXT("AssaultedPolice") || Name == TEXT("KilledPolice") || Name == TEXT("RamPolice") || (Name == TEXT("StealPolice") && Victim && Cast<ASunsetVehicle>(Victim)->GetDriver());
	const bool bSmall = Name == TEXT("RecklessDriving") || Name == TEXT("HitVehicle") || Name == TEXT("PropertyDamage"), bLoud = Name != TEXT("VehicleTheft") && Name != TEXT("Assault") && Name != TEXT("StealPolice");
	if (bLenient && bSmall && Stars == 0) return; if (Name == TEXT("AssaultedPolice") || Name == TEXT("KilledPolice")) ResistAge = 0.f;
	if (bPoliceVictim || IsSeen() || (Force.IsValid() && Force->Notices(Where, bLoud))) { bSerious |= !bSmall; AddHeat(H, Me->GetActorLocation(), true); return; }

	// nobody in uniform saw it: does somebody call them?
	for (FCall& C : Calls) if (FVector::DistSquared2D(C.Where, Where) < FMath::Square(4500.f)) { C.Heat += H; C.bSerious |= !bSmall; return; }
	const float* Chance = R.Phone.Find(Name); if (Calls.Num() >= 2 || Rng.FRand() > (Chance ? *Chance : 0.5f)) return;
	if (ASunsetPerson* W = FindWitness(Where, Victim)) { FCall C; C.Who = W; C.Where = Where; C.Heat = H; C.Left = Rng.FRandRange(R.CallMin, R.CallMax); C.bSerious = !bSmall; Calls.Add(C); }
}

/** The nearest pedestrian who can see the place and still has his wits together. */
ASunsetPerson* USunsetWanted::FindWitness(const FVector& Where, AActor* Victim) const
{
	const USunsetCrowd* Crowd = USunsetCrowd::Get(this); if (!Crowd) return nullptr; ASunsetPerson* Best = nullptr; float Score = 1e9f; const float Range = FSunsetPoliceRules::Get().WitnessRange; const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
	for (ASunsetPerson* P : Crowd->GetPeople())
	{
		if (!IsValid(P) || P->IsDead() || P->IsPolice() || P->IsScripted() || P->GetState() == ESunsetPersonState::Ragdoll || P->GetState() == ESunsetPersonState::InCar || P->GetState() == ESunsetPersonState::Fight) continue;
		const float D = float(FVector::Dist(P->GetFeet(), Where)); float S = P == Victim ? D + 1500.f : D < 600.f ? D + 900.f : D; if (D > Range || S >= Score) continue;		// those a little away have the nerve to phone
		FHitResult H; if (D > 500.f && GetWorld()->LineTraceSingleByObjectType(H, P->GetFeet() + FVector(0, 0, 160), Where + FVector(0, 0, 120), Walls)) continue; Best = P; Score = S;
	}
	return Best;
}

void USunsetWanted::HangUp(FCall& C)
{
	if (ASunsetPerson* P = C.Who.Get(); P && C.bPhone && !P->IsDead()) { P->StopAnim(); P->SetScripted(false); if (P->GetState() == ESunsetPersonState::Stand) P->JoinCrowd(); } C.bPhone = false;
}

void USunsetWanted::TickCalls(float Dt, ASunsetCharacter& Me)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get();
	for (int32 I = Calls.Num() - 1; I >= 0; --I)
	{
		FCall& C = Calls[I]; ASunsetPerson* P = C.Who.Get(); const float D = P ? float(FVector::Dist2D(P->GetFeet(), Me.GetActorLocation())) : 1e9f;
		if (!P || P->IsHidden() || P->IsDead() || P->GetState() == ESunsetPersonState::Ragdoll || P->GetState() == ESunsetPersonState::GetUp) { HangUp(C); Calls.RemoveAt(I); continue; }		// he will tell nobody
		if (C.Left < R.CallMin && Now() - ToldCall > 20.f) { ToldCall = Now(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(LOCTEXT("Witness", "Bir tanık polisi arıyor"), ESunsetNotify::Police); }
		if (!C.bPhone && C.Left < 4.5f && D > 700.f && P->GetState() != ESunsetPersonState::Sit)
		{
			C.bPhone = true; P->SetScripted(true); P->StopWalking(); P->PlayAnim(TEXT("Phone_Idle"), true); if (USunsetCrowd* Crowd = USunsetCrowd::Get(this)) Crowd->Bark(P, Rng.FRand() < 0.5f ? LOCTEXT("Call1", "Alo, polis mi? Çabuk gelin!") : LOCTEXT("Call2", "Evet, hâlâ burada, onu görüyorum!"), 3.f);
		}
		if ((C.Left -= Dt) > 0.f) continue;
		if (D < R.WitnessRange * 1.4f) C.Where = Me.GetVehicle() ? Me.GetVehicle()->GetActorLocation() : Me.GetActorLocation();		// the caller still sees him and says where he is now
		const FCall Done = C; HangUp(C); Calls.RemoveAt(I); if (FVector::Dist2D(Done.Where, Me.GetActorLocation()) > R.Forget) continue; bSerious |= Done.bSerious; AddHeat(Done.Heat, Done.Where, false);
	}
}

/** Nobody reports speeding, so the patrol must see it. */
void USunsetWanted::TickSpeeding(float Dt, ASunsetCharacter& Me)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); SpeedPause -= Dt; const ASunsetVehicle* V = Me.GetVehicle();
	const bool bFast = V && !bLenient && V->GetSpeedKmh() > R.SpeedingKmh && Stars == 0 && Force.IsValid() && Force->GetEyesAge() < 0.6f; SpeedFor = bFast ? SpeedFor + Dt : FMath::Max(0.f, SpeedFor - Dt);
	if (SpeedFor > R.SpeedingSeconds && SpeedPause <= 0.f) { SpeedPause = 8.f; SpeedFor = 0.f; if (USunsetEvents* E = USunsetEvents::Get(this)) { E->Notify(LOCTEXT("Speeding", "Hız ihlali: polis seni gördü"), ESunsetNotify::Police); E->ReportCrime(ESunsetCrime::RecklessDriving, Me.GetActorLocation(), &Me, nullptr); } }
}

// ------------------------------------------------------------------ stars
void USunsetWanted::Raise(int32 New)
{
	New = FMath::Clamp(New, 0, 5); const int32 Old = Stars; if (New == Old) return; Stars = New; StarAge = 0.f;
	if (Old == 0) { Search = 1.f; bArrived = !Force.IsValid() || !Force->CanDrive(); bDisguised = false; bToldLost = false; if (const ASunsetCharacter* Me = ASunsetCharacter::Get(this)) KnownCar = Me->GetVehicle(); }
	if (New == 0) { Ease = 1.f; Most = 5; Heat = Search = Arrest01 = Tip = 0.f; SeenAge = 100.f; bSerious = bDisguised = false; KnownCar = nullptr; }
	if (Force.IsValid()) Force->StarsChanged(New, Old);
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnWantedChanged.Broadcast(New, Old);
}

void USunsetWanted::AddHeat(float Points, const FVector& Where, bool bSeenByPolice)
{
	if (!bEnabled || bBusted) return; const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); const ASunsetCharacter* Me = ASunsetCharacter::Get(this); Heat = FMath::Min(Heat + Points, R.StarAt[5] * 1.2f);
	const int32 Cap = FMath::Min(Most, bLenient ? 3 : 5); Heat = FMath::Min(Heat, Cap < 5 ? R.StarAt[Cap + 1] - 1.f : Heat); const int32 New = FMath::Max(Stars, FMath::Min(Cap, R.StarsFor(Heat))); if (New <= 0) return;
	if (bSeenByPolice && Me) { const AActor* B = Me->GetVehicle() ? static_cast<const AActor*>(Me->GetVehicle()) : Me; Spotted(B->GetActorLocation(), B->GetVelocity()); }
	else if (!IsSeen()) { LastKnown = Where; LastVelocity = FVector::ZeroVector; Search = FMath::Max(Search, 0.75f); if (Stars == 0) SeenAge = 3.f; }
	const bool bNew = Stars == 0; Raise(New); if (bSeenByPolice && bNew) Tip = FSunsetPoliceRules::Get().TipSeen;
}

void USunsetWanted::SetStars(int32 NewStars)
{
	NewStars = FMath::Clamp(NewStars, 0, 5); if (NewStars == 0) { Clear(); return; } if (NewStars == Stars) return;
	Heat = FSunsetPoliceRules::Get().StarAt[NewStars]; bSerious = true; if (const ASunsetCharacter* Me = ASunsetCharacter::Get(this)) { const AActor* B = Me->GetVehicle() ? static_cast<const AActor*>(Me->GetVehicle()) : Me; LastKnown = B->GetActorLocation(); LastVelocity = B->GetVelocity(); }
	Raise(NewStars); Search = 1.f; SeenAge = 0.f; Tip = FSunsetPoliceRules::Get().TipSet * Ease;
}

void USunsetWanted::Clear() { Heat = 0.f; if (Stars > 0) Raise(0); }

void USunsetWanted::Spotted(const FVector& Pos, const FVector& Velocity)
{
	LastKnown = Pos; LastVelocity = Velocity; SeenAge = 0.f; Search = 1.f; Tip = 0.f; bDisguised = false; bArrived = true; if (const ASunsetCharacter* Me = ASunsetCharacter::Get(this)) KnownCar = Me->GetVehicle();
}

float USunsetWanted::GetSearchRadius() const { const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); return FMath::Min(R.Circle0 + R.CircleGrow * FMath::Max(0.f, SeenAge), R.CircleMax); }

/** A roof over the head and walls around: a garage, a shop, a parking deck. */
bool USunsetWanted::IsIndoors(const FVector& P) const
{
	const FCollisionObjectQueryParams Walls(ECC_WorldStatic); FHitResult H; const FVector Eye = P + FVector(0, 0, 60); if (!GetWorld()->LineTraceSingleByObjectType(H, Eye, Eye + FVector(0, 0, 900), Walls)) return false;
	int32 N = 0; for (int32 I = 0; I < 6; ++I) N += GetWorld()->LineTraceSingleByObjectType(H, Eye, Eye + FRotator(0, I * 60.f, 0).Vector() * 1100.f, Walls); return N >= 4;
}

void USunsetWanted::Tick(float Dt)
{
	SUNSET_MEMORY("Wanted");
	Super::Tick(Dt); ASunsetCharacter* Me = ASunsetCharacter::Get(this); if (!bPlay || !Me || Dt <= 0.f) return; const FSunsetPoliceRules& R = FSunsetPoliceRules::Get();
	const ASunsetVehicle* V = Me->GetVehicle(); CarVelAt = (CarVelAt + 1) % UE_ARRAY_COUNT(CarVel); CarVel[CarVelAt] = V ? V->GetVelocity() : FVector::ZeroVector; ResistAge += Dt;
	if (bBusted || !bEnabled) return;
	TickCalls(Dt, *Me); TickSpeeding(Dt, *Me); if (Stars == 0) { Heat = FMath::Max(0.f, Heat - R.Cool * Dt); return; }

	StarAge += Dt; SeenAge += Dt; const float Speed = float((V ? V->GetVelocity() : Me->GetVelocity()).Size2D());
	if (IsSeen())		// running makes it worse, but not endlessly
	{
		Search = 1.f; if (Stars < R.EvadeMax && !bLenient && Speed > 500.f && StarAge > 5.f) { Heat = FMath::Min(Heat + R.Evade * Dt, R.StarAt[R.EvadeMax] + 1.f); if (R.StarsFor(Heat) > Stars) Raise(R.StarsFor(Heat)); } return;
	}
	if (Tip > 0.f && Force.IsValid() && Force->CanDrive()) { Tip -= Dt; const AActor* B = V ? static_cast<const AActor*>(V) : Me; LastKnown = B->GetActorLocation(); LastVelocity = B->GetVelocity(); SeenAge = FMath::Min(SeenAge, 2.f); return; }
	const bool bStays = Force.IsValid() && Force->CanDrive() && !Me->IsLow() && !bIndoors && StarAge < 100.f && FVector::DistSquared2D((V ? static_cast<const AActor*>(V) : Me)->GetActorLocation(), LastKnown) < 2500.f * 2500.f;		// he just stands where he was reported: they come and look before they give up
	if (!bArrived) { bArrived = StarAge > (bStays ? 60.f : 24.f) || !Force.IsValid() || Force->IsNear(LastKnown, 6000.f); return; }		// they are still on their way
	if (SeenAge < 1.6f) return;
	if (!bToldLost && SeenAge > 3.f) { bToldLost = true; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(LOCTEXT("Hide", "Gözden kayboldun. Arama bitene kadar saklan"), ESunsetNotify::Police); }
	if ((IndoorsIn -= Dt) <= 0.f) { IndoorsIn = 0.5f; bIndoors = Speed < 900.f && IsIndoors(Me->GetActorLocation()); }
	Search -= Dt / FMath::Max(1.f, R.At(Stars).Search * GetEase()) * (bIndoors ? R.IndoorsFaster : 1.f) * (bDisguised ? R.DisguiseFaster : 1.f); if (bStays) Search = FMath::Max(Search, 0.3f);
	if (Search <= 0.f) { Clear(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(LOCTEXT("Escaped", "Polisi atlattın"), ESunsetNotify::Success); }
}

// ------------------------------------------------------------------ caught
void USunsetWanted::Catch(ASunsetPerson* By)
{
	ASunsetCharacter* Me = ASunsetCharacter::Get(this); if (bBusted || !Me || Me->IsDead() || Stars <= 0) return; USunsetEvents* E = USunsetEvents::Get(this); USunsetProfile* P = USunsetProfile::Get(this); USunsetCrowd* Crowd = USunsetCrowd::Get(this);
	const int32 Fine = FSunsetPoliceRules::Get().At(Stars).Fine;
	if (!bSerious && Stars == 1)		// a traffic matter: a ticket through the window
	{
		const int32 Pay = P ? FMath::Min(Fine, P->GetMoney()) : 0; if (P) { P->AddMoney(-Pay, LOCTEXT("Ticket", "Trafik cezası")); P->AddStat(TEXT("tickets"), 1); P->AddStat(TEXT("fines"), float(Pay)); }
		if (Crowd && By) Crowd->Bark(By, LOCTEXT("TicketSay", "Bu seferlik ceza yazıyorum. Dikkatli sür."), 4.f); if (E) E->Notify(FText::Format(LOCTEXT("TicketPaid", "Trafik cezası ödendi: ${0}"), FText::AsNumber(Pay)), ESunsetNotify::Police);
		Clear(); return;
	}
	Me->SetArrested(true); if (Crowd && By) Crowd->Bark(By, Rng.FRand() < 0.5f ? LOCTEXT("Busted1", "Tutuklusun. Karakola gidiyoruz.") : LOCTEXT("Busted2", "Buraya kadar. Ellerini arkaya ver."), 3.5f);
	if (Force.IsValid()) Force->Hold(By); if (P) { P->AddStat(TEXT("busted"), 1); P->AddStat(TEXT("fines"), float(FMath::Min(Fine, P->GetMoney()))); }
	Calls.Reset(); Clear(); bBusted = true; Arrest01 = 1.f;
	if (E) { E->OnPlayerBusted.Broadcast(); E->Notify(FText::Format(LOCTEXT("Bail", "Kefalet ve ceza: ${0}"), FText::AsNumber(Fine)), ESunsetNotify::Police); }
	if (ASunsetGameMode* G = Cast<ASunsetGameMode>(GetWorld()->GetAuthGameMode())) G->RespawnPlayer(TEXT("police"), 3.4f, Fine); else { bBusted = false; Me->SetArrested(false); }
}

#undef LOCTEXT_NAMESPACE
