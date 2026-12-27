#include "AI/SunsetPolice.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetPoliceFx.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficDriver.h"
#include "AI/SunsetWanted.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "HAL/PlatformTime.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCharacter.h"
#include "QA/SunsetTest.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetPolice"

// ------------------------------------------------------------------ numbers that shape the feel (cm, seconds); the rules are in police.json
namespace Force
{
	constexpr float SpawnNear = 10500, SpawnFar = 25000, PatrolNear = 9000, PatrolFar = 21000;
	constexpr float CallCalm = 26000, CallWalker = 7000;		// calm ones inside this distance join in
	constexpr float FootStop = 1050;							// cars stop this far from a person on foot
	constexpr float CrewOutWithin = 2400;
	constexpr int32 MostOut = 5, MostVehicles = 10;
	constexpr float BlowReach = 150, BlowDamage = 8;
}

USunsetPolice* USunsetPolice::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetPolice>() : nullptr;
}

void USunsetPolice::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld()) return; bPlay = true; bTownLife = !USunsetTestRunner::IsTestRun();
	Wanted = InWorld.GetSubsystem<USunsetWanted>(); Traffic = InWorld.GetSubsystem<USunsetTraffic>(); Crowd = InWorld.GetSubsystem<USunsetCrowd>();
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->OnVehicleCrash.AddUObject(this, &USunsetPolice::OnCrash); E->OnPlayerEnteredVehicle.AddUObject(this, &USunsetPolice::OnEntered); }
}

bool USunsetPolice::CanDrive() const { return Traffic.IsValid() && Traffic->Roads().IsReady() && Crowd.IsValid(); }
bool USunsetPolice::PlayerSees(const FVector& P, float Radius) const { return !Traffic.IsValid() || Traffic->GetObserver().CanSee(GetWorld(), P, Radius); }
int32 USunsetPolice::NumOnDuty() const { int32 N = 0; for (const FSunsetPoliceCar& U : Units) N += U.Task == ESunsetUnitTask::Chase || U.Task == ESunsetUnitTask::Block; return N; }
int32 USunsetPolice::CrewOf(int32 Id, bool bSeated) const { int32 N = 0; for (const FSunsetOfficer& O : Officers) N += O.CarId == Id && O.Who.IsValid() && !O.Who->IsDead() && (!bSeated || O.Who->GetState() == ESunsetPersonState::InCar); return N; }
bool USunsetPolice::HasDriver(const FSunsetPoliceCar& U) const { const ASunsetVehicle* V = U.Car.Get(); return V && Cast<ASunsetPerson>(V->GetDriver()); }
FVector USunsetPolice::SpeedBefore(const ASunsetVehicle* Car) const { for (const FSunsetPoliceCar& U : Units) if (U.Car.Get() == Car) return U.Vels[U.VelAt]; return FVector::ZeroVector; }
bool USunsetPolice::IsNear(const FVector& P, float Radius) const
{
	for (const FSunsetPoliceCar& U : Units) if (U.Task == ESunsetUnitTask::Chase && U.Car.IsValid() && FVector::DistSquared2D(U.Car->GetActorLocation(), P) < Radius * Radius) return true;
	for (const FSunsetOfficer& O : Officers) if (O.Task == ESunsetOfficerTask::Hunt && O.Who.IsValid() && FVector::DistSquared2D(O.Who->GetFeet(), P) < Radius * Radius) return true; return false;
}

// ------------------------------------------------------------------ what they say
void USunsetPolice::Say(AActor* Who, int32 Kind, float Seconds)
{
	static const TArray<FText> Lines[] = {
		/* 0 stop the car */	{ LOCTEXT("C1", "Polis! Sağa çek!"), LOCTEXT("C2", "Aracı durdur!"), LOCTEXT("C3", "Sürücü, kenara yanaş!"), LOCTEXT("C4", "Motoru kapat, elini direksiyonda tut!") },
		/* 1 hard chase */		{ LOCTEXT("D1", "Kaçış yok, dur artık!"), LOCTEXT("D2", "Son uyarı, aracı durdur!"), LOCTEXT("D3", "Önünü kesiyoruz!"), LOCTEXT("D4", "Etrafın sarıldı!") },
		/* 2 on foot */			{ LOCTEXT("F1", "Dur, polis!"), LOCTEXT("F2", "Olduğun yerde kal!"), LOCTEXT("F3", "Kaçma, nafile!"), LOCTEXT("F4", "Polis! Kımıldama!") },
		/* 3 hands */			{ LOCTEXT("H1", "Ellerini göster!"), LOCTEXT("H2", "Eller yukarı!"), LOCTEXT("H3", "Sakin ol, ellerini kaldır!") },
		/* 4 out of the car */	{ LOCTEXT("O1", "Araçtan in, hemen!"), LOCTEXT("O2", "Kapıyı aç, ellerini göster!"), LOCTEXT("O3", "Motoru kapat!") },
		/* 5 fight */			{ LOCTEXT("K1", "Direnme!"), LOCTEXT("K2", "Polise el kaldırmak ha?"), LOCTEXT("K3", "Yere yat!") },
		/* 6 taser */			{ LOCTEXT("T1", "Şok cihazı! Kımıldama!"), LOCTEXT("T2", "Dur yoksa vururum!") },
		/* 7 lost */			{ LOCTEXT("L1", "Nereye kayboldu bu?"), LOCTEXT("L2", "Gözden kaçırdık!"), LOCTEXT("L3", "Buralarda bir yerde, arayın!") } };
	if (!Who || !Crowd.IsValid() || FVector::DistSquared(Who->GetActorLocation(), Prey.True) > FMath::Square(5200.f)) return; const TArray<FText>& L = Lines[Kind]; Crowd->Bark(Who, L[Rng.RandHelper(L.Num())], Seconds); SayIn = 1.4f;
}

// ------------------------------------------------------------------ people and cars come and go
ASunsetPerson* USunsetPolice::MakeOfficer(const FTransform& Ground)
{
	if (!Crowd.IsValid()) return nullptr;
	if (LookId.IsNone()) { LookId = TEXT("police"); for (const auto& L : Crowd->GetLooks()) if (L.Value.Has(TEXT("police")) && !L.Value.Has(TEXT("named"))) { LookId = L.Key; break; } }		// by its own name, so that the crowd's pool gives the same people back
	return Cast<ASunsetPerson>(Crowd->SpawnActorPerson(LookId, Ground));
}

void USunsetPolice::Enroll(ASunsetPerson* P, int32 CarId, int32 Seat, ESunsetOfficerTask Task)
{
	if (!P) return; Officers.RemoveAllSwap([P](const FSunsetOfficer& X) { return X.Who.Get() == P; }); FSunsetOfficer O; O.Who = P; O.CarId = CarId; O.Seat = Seat; O.Task = Task; O.Health = P->GetHealth(); O.LookIn = Rng.FRand() * 0.25f; O.StepIn = Rng.FRand() * 0.1f; O.TalkIn = Rng.FRand() * 1.5f; O.TaserIn = Rng.FRandRange(0.2f, 1.4f); Officers.Add(O);
}

/** Back to the crowd's pool, and away from the town: the map draws every policeman it finds. */
void USunsetPolice::RetirePerson(ASunsetPerson* P) { if (!IsValid(P)) return; if (Crowd.IsValid()) Crowd->Retire(P); if (IsValid(P)) P->SetActorLocation(FVector(3e6, 3e6, 0), false, nullptr, ETeleportType::TeleportPhysics); }
void USunsetPolice::DropOfficer(int32 I) { RetirePerson(Officers[I].Who.Get()); Officers.RemoveAtSwap(I); }

FSunsetPoliceCar* USunsetPolice::SpawnUnit(const FTransform& At, float Speed, int32 Crew, bool bSiren)
{
	ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), TEXT("police"), At, ESunsetVehicleMode::Kinematic); if (!V) return nullptr; V->bKeep = true; V->bPolice = true; if (Speed > 0) V->MoveKinematic(At.GetLocation(), At.Rotator(), At.GetRotation().GetForwardVector() * Speed, 0, false);
	FSunsetPoliceCar U; U.Id = NextId++; U.Car = V; U.Side = Rng.FRand() < 0.5f ? -1.f : 1.f; U.LookIn = Rng.FRand() * 0.25f; U.CheckIn = Rng.FRand() * 0.4f; U.TalkIn = Rng.FRandRange(1.5f, 5.f); for (FVector& X : U.Vels) X = FVector::ZeroVector; const int32 Id = U.Id; U.CrewDue = Crew - 1; Units.Add(U);
	if (Crew > 0) if (ASunsetPerson* P = MakeOfficer(At)) { P->EnterVehicle(V, 0, true); Enroll(P, Id, 0, ESunsetOfficerTask::Seated); }
	V->SetSiren(bSiren); ++Spawned; return FindUnit(Id);
}

/** A point on a lane out of the player's sight, best with a car that then comes towards him. */
bool USunsetPolice::FindSpawn(FTransform& Out, float Near, float Far, bool bStation)
{
	if (!CanDrive()) return false; const FSunsetRoads& R = Traffic->Roads(); if (!R.RoadLanes.Num()) return false; const FVector Me = Traffic->GetObserver().Body; const FSunsetPoi* Hq = bStation ? R.City->NearestPoi(TEXT("police"), Me) : nullptr; float Best = -1e9f;
	for (int32 I = 0; I < 70; ++I)
	{
		const FSunsetLane& L = R.Lane(R.RoadLanes[Rng.RandHelper(R.RoadLanes.Num())]); if (L.Length < 1200) continue; FVector D; const FVector P = L.At(Rng.FRandRange(500, L.Length - 500), &D); const float Dist = float(FVector::Dist2D(P, Me)); if (Dist < Near || Dist > Far) continue;
		const FVector To = (Prey.Pos - P).GetSafeNormal2D(); float Score = float(D | To) * 3.f - FMath::Abs(Dist - Near - 3500) * 0.0004f + Rng.FRand() * 3.f; if (Prey.Speed > 900 && Prey.bDriving && Stars >= 3) Score -= float(Prey.Dir | To) * 3.f; if (Hq && FVector::DistSquared2D(P, Hq->Transform.GetLocation()) < 4500.f * 4500.f) Score += 5.f;
		if (Score <= Best || PlayerSees(P, 320)) continue; bool bFree = true; for (const FSunsetTrafficCar& C : Traffic->GetCars()) bFree &= FVector::DistSquared2D(C.Pos, P) > 1100.f * 1100.f; for (const FSunsetRoadBody& B : Traffic->GetBodies()) bFree &= FVector2D::DistSquared(B.P, FVector2D(P)) > 950.f * 950.f;
		for (const FSunsetPoliceCar& U : Units) bFree &= !U.Car.IsValid() || FVector::DistSquared2D(U.Car->GetActorLocation(), P) > 1500.f * 1500.f; if (!bFree) continue; Best = Score; Out = FTransform(D.Rotation(), P);
	}
	return Best > -1e8f;
}

void USunsetPolice::Delete(int32 I)
{
	const int32 Id = Units[I].Id; ASunsetVehicle* V = Units[I].Car.Get(); for (int32 K = Officers.Num() - 1; K >= 0; --K) if (Officers[K].CarId == Id) DropOfficer(K); if (IsValid(V)) V->Destroy(); Units.RemoveAt(I);
}

void USunsetPolice::Abandon(int32 I)
{
	const int32 Id = Units[I].Id; ASunsetVehicle* V = Units[I].Car.Get();
	for (FSunsetOfficer& O : Officers) if (O.CarId == Id) { O.CarId = 0; if (ASunsetPerson* P = O.Who.Get(); P && P->GetState() == ESunsetPersonState::InCar) P->LeaveVehicle(); O.Task = Stars > 0 ? ESunsetOfficerTask::Hunt : ESunsetOfficerTask::Return; }
	if (IsValid(V)) { if (USunsetTrafficDriver* D = V->FindComponentByClass<USunsetTrafficDriver>()) D->DestroyComponent(); V->SetSiren(false); FStray S; S.Car = V; Strays.Add(S); } Units.RemoveAt(I);
}

void USunsetPolice::RemoveAll()
{
	for (int32 I = Officers.Num() - 1; I >= 0; --I) DropOfficer(I); const ASunsetCharacter* Me = ASunsetCharacter::Get(this);
	for (const FSunsetPoliceCar& U : Units) if (ASunsetVehicle* V = U.Car.Get()) V->Destroy(); Units.Reset();
	for (int32 I = Strays.Num() - 1; I >= 0; --I) { ASunsetVehicle* V = Strays[I].Car.Get(); if (V && (V->bPlayerOwned || (Me && V->GetDriver() == Me))) continue; if (V) V->Destroy(); Strays.RemoveAt(I); }
	Block.bOn = false;
}

ASunsetVehicle* USunsetPolice::PlacePatrol(const FTransform& OnRoad) { FSunsetPoliceCar* U = SpawnUnit(OnRoad, 0, 2, false); return U ? U->Car.Get() : nullptr; }
ASunsetPerson* USunsetPolice::PlaceOfficer(const FTransform& Ground, bool bStands) { ASunsetPerson* P = MakeOfficer(Ground); if (P) { if (!bStands) { P->SetScripted(false); P->JoinCrowd(); } Enroll(P, 0, 0, ESunsetOfficerTask::Beat); } return P; }

// ------------------------------------------------------------------ told by the wanted system
void USunsetPolice::ToChase(FSunsetPoliceCar& U)
{
	ASunsetVehicle* V = U.Car.Get(); if (!V) return; if (USunsetTrafficDriver* D = V->FindComponentByClass<USunsetTrafficDriver>()) D->DestroyComponent();
	V->SetMode(ESunsetVehicleMode::Physics); V->SetTurnSignal(0); V->SetSiren(true); U.Task = ESunsetUnitTask::Chase; U.Drive.Reset(); U.Age = 0; U.bSearchFirst = true; U.NudgeIn = 4; RoleIn = 0;
}

void USunsetPolice::SendAway(FSunsetPoliceCar& U) { if (ASunsetVehicle* V = U.Car.Get()) { V->SetSiren(false); V->SetHorn(false); } U.Task = ESunsetUnitTask::Leave; U.Age = 0; U.CrewWait = 0; }

void USunsetPolice::StarsChanged(int32 New, int32 Old)
{
	Stars = Wanted->ForceFor(New); if (New > 0 && Old == 0)
	{
		const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); SpawnIn = Rng.FRandRange(1.5f, 3.f); BlockIn = Rng.FRandRange(16, 24); Arrest = 0; Prey.StandsFor = 0; bShook = false; const FVector At = Wanted->GetLastKnown();
		for (int32 N = NumOnDuty(); N < R.At(Stars).Cars; ++N) { FSunsetPoliceCar* Best = nullptr; float BD = Force::CallCalm; for (FSunsetPoliceCar& U : Units) if ((U.Task == ESunsetUnitTask::Patrol || U.Task == ESunsetUnitTask::Leave) && HasDriver(U) && U.Car->GetHealth01() > 0.3f) if (const float D = float(FVector::Dist2D(U.Car->GetActorLocation(), At)); D < BD) { BD = D; Best = &U; } if (!Best) break; ToChase(*Best); SpawnIn = R.At(New).SpawnEvery; }
		for (FSunsetOfficer& O : Officers) if (ASunsetPerson* P = O.Who.Get(); P && !P->IsDead() && (O.Task == ESunsetOfficerTask::Beat || O.Task == ESunsetOfficerTask::Return) && FVector::DistSquared2D(P->GetFeet(), At) < FMath::Square(Force::CallWalker)) { P->SetScripted(true); if (P->GetState() != ESunsetPersonState::Ragdoll && P->GetState() != ESunsetPersonState::GetUp && P->GetState() != ESunsetPersonState::CarClip) P->StopWalking(); O.Task = ESunsetOfficerTask::Hunt; O.StepIn = 0; }
	}
	if (New == 0 && !bHold)
	{
		Block.bOn = false; Arrest = 0; for (FSunsetPoliceCar& U : Units) if (U.Task == ESunsetUnitTask::Chase || U.Task == ESunsetUnitTask::Block) SendAway(U);
		for (FSunsetOfficer& O : Officers) if (O.Task == ESunsetOfficerTask::Hunt || O.Task == ESunsetOfficerTask::Guard) { O.Task = ESunsetOfficerTask::Return; O.AimLeft = O.BlowIn = -1; O.LostFor = 0; O.StepIn = 0; }
	}
	if (New > Old) SpawnIn = FMath::Min(SpawnIn, 2.5f);
}

void USunsetPolice::Hold(ASunsetPerson* By)
{
	bHold = true; ++Arrested; Arrest = 0; const ASunsetCharacter* Me = ASunsetCharacter::Get(this);
	for (FSunsetOfficer& O : Officers) if (ASunsetPerson* P = O.Who.Get(); P && !P->IsDead() && O.Task != ESunsetOfficerTask::Seated && O.Task != ESunsetOfficerTask::Beat) { O.Task = ESunsetOfficerTask::Hold; O.AimLeft = O.BlowIn = -1; if (P != By && P->GetState() != ESunsetPersonState::Ragdoll && P->GetState() != ESunsetPersonState::GetUp && P->GetState() != ESunsetPersonState::CarClip) P->StopWalking(); }
	if (By && Me) { CuffBy = By; CuffIn = 1.5f; By->WalkTo(Me->GetFeet() - Me->GetActorForwardVector() * 58, false, float(Me->GetActorRotation().Yaw)); }
}

void USunsetPolice::PlayerMoved() { bHold = false; CuffBy = nullptr; RemoveAll(); Stars = Wanted.IsValid() ? Wanted->ForceFor(Wanted->GetStars()) : 0; LifeIn = 1.f; EyesAge = 100; }

void USunsetPolice::OnEntered(ASunsetVehicle* V) { for (int32 I = 0; I < Units.Num(); ++I) if (Units[I].Car.Get() == V) { Abandon(I); break; } }
void USunsetPolice::OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh)
{
	if (!Prey.Car || Kmh < 4) return; for (FSunsetPoliceCar& U : Units) if ((U.Car.Get() == V && Other == Prey.Car) || (U.Car.Get() == Other && V == Prey.Car)) { U.NudgeLeft = FMath::Min(U.NudgeLeft, 0.15f); U.NudgeIn = FMath::Max(U.NudgeIn, FSunsetPoliceRules::Get().At(Stars).NudgeEvery * 0.7f); }
}

// ------------------------------------------------------------------ eyes
bool USunsetPolice::Sees(const FVector& Eye, const FVector& Dir, float Range, float Cone, const FVector& What, float Up, const AActor* Self) const
{
	const FVector To = What - Eye; const float D = float(To.Size2D()); if (D > Range) return false; if (Cone < 179 && D > FSunsetPoliceRules::Get().Near && (To.GetSafeNormal2D() | Dir.GetSafeNormal2D()) < FMath::Cos(FMath::DegreesToRadians(Cone))) return false;
	FHitResult H; const FCollisionObjectQueryParams Walls(ECC_WorldStatic); for (const float Z : { Up, Up + 65.f }) if (!GetWorld()->LineTraceSingleByObjectType(H, Eye, What + FVector(0, 0, Z), Walls)) return true; return false;
}

bool USunsetPolice::ForEyes(TFunctionRef<bool(const FVector&, const FVector&, const FSunsetPoliceCar*, const FSunsetOfficer*)> Do) const
{
	for (const FSunsetPoliceCar& U : Units) if (HasDriver(U)) if (Do(U.Car->GetActorLocation() + FVector(0, 0, 135), U.Car->GetActorForwardVector(), &U, nullptr)) return true;
	for (const FSunsetOfficer& O : Officers) if (const ASunsetPerson* P = O.Who.Get(); P && !P->IsDead() && !P->IsHidden() && P->GetState() != ESunsetPersonState::InCar && P->GetState() != ESunsetPersonState::Ragdoll) if (Do(P->GetFeet() + FVector(0, 0, 165), P->GetActorForwardVector(), nullptr, &O)) return true;
	return false;
}

bool USunsetPolice::Notices(const FVector& Where, bool bLoud) const
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get();
	return ForEyes([&](const FVector& Eye, const FVector& Dir, const FSunsetPoliceCar* U, const FSunsetOfficer*) { return (bLoud && FVector::DistSquared2D(Eye, Where) < R.Hear * R.Hear) || Sees(Eye, Dir, (U ? R.SeeCalm : R.SeeFoot) * NightShare, R.ConeCalm, Where, 90, nullptr); });
}

void USunsetPolice::LookOut(float Dt)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); EyesAge += Dt; for (FSunsetPoliceCar& U : Units) U.LookIn -= Dt; for (FSunsetOfficer& O : Officers) O.LookIn -= Dt; if (!Prey.Me || Prey.Me->IsDead() || bHold) return;
	if ((SkyIn -= Dt) <= 0) { SkyIn = 1; const USunsetSky* Sky = USunsetSky::Get(this); const float Night = Sky ? Sky->GetNight() : 0, Rain = Sky ? Sky->GetRain() : 0; NightShare = (1 - (1 - R.Night) * Night * (Prey.Car && Prey.Car->AreHeadlightsOn() ? 0.35f : 1.f)) * (1 - (1 - R.Rain) * Rain); }
	const float Share = NightShare * (Prey.Me->IsLow() && !Prey.bDriving ? R.Crouch : 1.f) * (Stars > 0 && Wanted->IsDisguised() ? R.Disguise : 1.f); const bool bHot = Stars > 0 && Prey.bKnown; const float Up = Prey.bDriving ? 85.f : 20.f;
	const bool bSeen = ForEyes([&](const FVector& Eye, const FVector& Dir, const FSunsetPoliceCar* U, const FSunsetOfficer* O)
	{
		float& In = const_cast<float&>(U ? U->LookIn : O->LookIn); if (In > 0) return false; In = 0.2f + 0.05f * float((U ? U->Id : O->CarId) % 3);
		const bool bCalm = U ? U->Task == ESunsetUnitTask::Patrol || U->Task == ESunsetUnitTask::Leave : O->Task == ESunsetOfficerTask::Beat; const float Range = (U ? (bCalm ? R.SeeCalm : R.SeeChase * R.At(Stars).Sight * (0.5f + 0.5f * Wanted->GetEase())) : R.SeeFoot) * Share; return Sees(Eye, Dir, Range, bCalm && !bHot ? R.ConeCalm : bHot ? 180.f : R.ConeAlert, Prey.True, Up, Prey.Car);
	});
	if (bSeen) { EyesAge = 0; if (Stars > 0) Wanted->Spotted(Prey.True, Prey.TrueVel); }
}

// ------------------------------------------------------------------ the hunted one, as they know him
void USunsetPolice::ReadPrey(float Dt)
{
	Prey.Me = ASunsetCharacter::Get(this); if (!Prey.Me) return; Prey.Car = Prey.Me->GetVehicle(); Prey.bDriving = Prey.Car != nullptr;
	Prey.True = Prey.Car ? Prey.Car->GetActorLocation() : Prey.Me->IsTumbling() ? Prey.Me->GetViewCenter() : Prey.Me->GetActorLocation(); Prey.TrueVel = Prey.Car ? Prey.Car->GetVelocity() : Prey.Me->GetVelocity();
	Prey.bKnown = Stars > 0 && (Wanted->GetSeenAge() < 2.5f || Wanted->IsTipped()); Prey.Pos = Prey.bKnown || Stars == 0 ? Prey.True : Wanted->GetLastKnown(); Prey.Vel = Prey.bKnown || Stars == 0 ? Prey.TrueVel : FVector::ZeroVector; Prey.Vel.Z = 0; Prey.Speed = float(Prey.Vel.Size2D());
	if (Prey.Speed > 250) Prey.Dir = Prey.Vel.GetSafeNormal2D(); else if (Prey.Car) Prey.Dir = Prey.Car->GetActorForwardVector().GetSafeNormal2D(); Prey.Right = FVector(-Prey.Dir.Y, Prey.Dir.X, 0);
	Prey.StandsFor = Prey.bDriving && Prey.bKnown && Prey.TrueVel.Size2D() < 190 ? Prey.StandsFor + Dt : FMath::Max(0.f, Prey.StandsFor - Dt * 3);
}

/** Where his road leads: for cars that wait ahead of him, and for roadblocks. */
void USunsetPolice::PlanAhead(float Dt)
{
	if ((AheadIn -= Dt) > 0) return; AheadIn = 0.6f; bAhead = false; if (!Prey.bKnown || !Prey.bDriving || !CanDrive() || Prey.Speed < 400) return; const FSunsetRoads& R = Traffic->Roads();
	float S = 0; const int32 L = R.City->NearestLane(Prey.Pos, S, Prey.Dir, 1100); if (L == INDEX_NONE) return; AheadPath.Start(L, S);
	while (AheadPath.Lanes.Num() < 8 && AheadPath.Length(R) < 24000) { const TArray<int32>& N = R.Lane(AheadPath.Lanes.Last()).Next; if (!N.Num()) break; int32 Pick = N[0]; for (int32 I : N) if (FMath::Abs(R.Extra[I].Turn) < FMath::Abs(R.Extra[Pick].Turn)) Pick = I; AheadPath.Lanes.Add(Pick); }
	AheadAt = AheadPath.Sample(R, FMath::Clamp(Prey.Speed * 4.f, 4500.f, 13000.f), &AheadDir); bAhead = true;
}

void USunsetPolice::GiveRoles()
{
	TArray<TPair<float, FSunsetPoliceCar*>, TInlineAllocator<8>> By; for (FSunsetPoliceCar& U : Units) if (U.Task == ESunsetUnitTask::Chase && HasDriver(U)) By.Add({ float(FVector::Dist2D(U.Car->GetActorLocation(), Prey.Pos)) - (U.Role == ESunsetUnitRole::Tail ? 700.f : 0.f), &U });
	By.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; }); static const ESunsetUnitRole Order[] = { ESunsetUnitRole::Tail, ESunsetUnitRole::FlankLeft, ESunsetUnitRole::Cut, ESunsetUnitRole::FlankRight, ESunsetUnitRole::Ahead, ESunsetUnitRole::Second }; float First = 0;
	for (int32 I = 0; I < By.Num(); ++I)
	{
		FSunsetPoliceCar& U = *By[I].Value; U.Role = Order[FMath::Min(I, 5)]; const float Lat = float((U.Car->GetActorLocation() - Prey.Pos) | Prey.Right);
		if (U.Role == ESunsetUnitRole::FlankLeft) { First = Lat >= 0 ? 1.f : -1.f; U.Side = First; if (First > 0) U.Role = ESunsetUnitRole::FlankRight; } else if (U.Role == ESunsetUnitRole::FlankRight) { U.Side = -First; if (First > 0) U.Role = ESunsetUnitRole::FlankLeft; } else if (FMath::Abs(Lat) > 60) U.Side = FMath::Sign(Lat);
	}
}

// ------------------------------------------------------------------ who comes
void USunsetPolice::Dispatch(float Dt)
{
	const FSunsetPoliceLevel& L = FSunsetPoliceRules::Get().At(Stars); SpawnIn -= Dt; if (SpawnIn > 0 || !CanDrive() || Prey.Me->IsDead()) return; int32 On = 0; for (const FSunsetPoliceCar& U : Units) On += U.Task == ESunsetUnitTask::Chase || U.Task == ESunsetUnitTask::Block; if (On >= FMath::Max(1, FMath::RoundToInt32(L.Cars * (0.5f + 0.5f * Wanted->GetEase())))) return;
	for (FSunsetPoliceCar& U : Units) if ((U.Task == ESunsetUnitTask::Patrol || U.Task == ESunsetUnitTask::Leave) && HasDriver(U) && U.Car->GetHealth01() > 0.3f && FVector::DistSquared2D(U.Car->GetActorLocation(), Prey.Pos) < FMath::Square(Force::CallCalm)) { ToChase(U); SpawnIn = L.SpawnEvery; return; }
	if (NumVehicles() >= Force::MostVehicles) { SpawnIn = 1; return; }
	FTransform T; if (!FindSpawn(T, Stars >= 3 || (Prey.bDriving && bShook) ? L.Near : Force::SpawnNear, Force::SpawnFar, On == 0)) { SpawnIn = 0.7f; return; } if (FSunsetPoliceCar* U = SpawnUnit(T, 1100, L.Crew, true)) ToChase(*U); SpawnIn = L.SpawnEvery * Rng.FRandRange(0.8f, 1.3f);
}

/** Two cars across his road, officers behind them, a gap at each kerb for a good driver. */
void USunsetPolice::TryBlock(float Dt)
{
	const FSunsetPoliceLevel& L = FSunsetPoliceRules::Get().At(Stars);
	if (Block.bOn)
	{
		Block.Age += Dt; const bool bPassed = float((Prey.Pos - Block.At) | Block.Dir) > 1500 && Prey.bKnown; if (!bPassed && Block.Age < 32 && L.BlockEvery > 0 && !(Block.Age > 8 && !Prey.bKnown)) return; Block.bOn = false;
		for (FSunsetPoliceCar& U : Units) if (U.Task == ESunsetUnitTask::Block) { ToChase(U); for (FSunsetOfficer& O : Officers) if (O.CarId == U.Id && O.Task == ESunsetOfficerTask::Guard) { O.Task = ESunsetOfficerTask::Return; O.StepIn = 0; } } return;
	}
	if (L.BlockEvery <= 0 || (BlockIn -= Dt) > 0) return; BlockIn = 3.f; if (!bAhead || Prey.Speed < 1000 || !Wanted->IsSeen()) return; const FSunsetRoads& R = Traffic->Roads(); int32 On = 0; for (const FSunsetPoliceCar& U : Units) On += U.Task == ESunsetUnitTask::Chase;
	for (int32 D = 13000; D <= 22000; D += 1500)
	{
		if (D > AheadPath.Length(R)) return; float S = AheadPath.S + D; int32 K = 0; while (K + 1 < AheadPath.Lanes.Num() && S > R.Lane(AheadPath.Lanes[K]).Length) S -= R.Lane(AheadPath.Lanes[K++]).Length; const FSunsetLane& A = R.Lane(AheadPath.Lanes[K]); if (A.bJunction || S < 1500 || S > A.Length - 1500) continue;
		FVector Dir; const FVector P = A.At(S, &Dir), Rt(-Dir.Y, Dir.X, 0); if (PlayerSees(P, 500)) continue; float Lo = 0, Hi = 0;
		for (int32 Id : R.RoadLanes) { const FSunsetLane& B = R.Lane(Id); const float Sb = B.Project(P); FVector Db; const FVector Q = B.At(Sb, &Db); if (FVector::DistSquared2D(Q, P) < 1500.f * 1500.f && FMath::Abs(Db | Dir) > 0.9f && FMath::Abs(float((Q - P) | Dir)) < 120) { const float X = float((Q - P) | Rt); Lo = FMath::Min(Lo, X); Hi = FMath::Max(Hi, X); } }
		bool bFree = true; const FVector Mid = P + Rt * (Lo + Hi) * 0.5f; for (const FSunsetTrafficCar& C : Traffic->GetCars()) bFree &= FVector::DistSquared2D(C.Pos, Mid) > 1000.f * 1000.f; for (const FSunsetRoadBody& B : Traffic->GetBodies()) bFree &= FVector2D::DistSquared(B.P, FVector2D(Mid)) > 900.f * 900.f; if (!bFree) continue;
		for (; On > L.Cars - 2; --On) { int32 Far = INDEX_NONE; float FD = 5500; for (int32 I = 0; I < Units.Num(); ++I) if (Units[I].Task == ESunsetUnitTask::Chase && Units[I].UnseenFor > 0.4f) if (const float X = float(FVector::Dist2D(Units[I].Car->GetActorLocation(), Prey.Pos)); X > FD) { FD = X; Far = I; } if (Far == INDEX_NONE) return; Delete(Far); }
		Block.bOn = true; Block.At = Mid; Block.Dir = Dir; Block.Age = 0; ++Blocks; BlockIn = L.BlockEvery * Rng.FRandRange(0.8f, 1.25f);
		Due.Reset(); for (const float X : { -1.f, 1.f }) Due.Add({ FTransform(FRotator(0, Dir.Rotation().Yaw + 90 * X + 14, 0), Mid + Rt * X * 262), -1, X < 0 ? 0 : 1 });
		for (int32 N = 0; N < L.Crew; ++N) for (const float X : { -1.f, 1.f }) Due.Add({ FTransform(FRotator(0, (-Dir).Rotation().Yaw, 0), Mid + Rt * X * (330 + 150 * N) + Dir * 330), N, X < 0 ? 0 : 1 });
		return;
	}
}

void USunsetPolice::BuildBlock()
{
	if (!Due.Num()) return; const FDue D = Due[0]; Due.RemoveAt(0); if (!Block.bOn) { Due.Reset(); return; }
	if (D.Seat < 0) { FSunsetPoliceCar* U = SpawnUnit(D.At, 0, 0, true); DueCar[D.Car] = U ? U->Id : 0; if (U) { U->Task = ESunsetUnitTask::Block; U->Car->SetMode(ESunsetVehicleMode::Parked); } return; }
	if (DueCar[D.Car] && FindUnit(DueCar[D.Car])) if (ASunsetPerson* P = MakeOfficer(D.At)) { Enroll(P, DueCar[D.Car], D.Seat, ESunsetOfficerTask::Guard); Officers.Last().Post = P->GetFeet(); P->PlayAnim(TEXT("Point"), true); }
}

/** Calm patrols: part of the town, and its eyes. */
void USunsetPolice::TownLife(float Dt)
{
	if ((LifeIn -= Dt) > 0) return; LifeIn = 1.3f; if (!bTownLife || !CanDrive()) return; const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); int32 Cars = 0, Walk = 0; for (const FSunsetPoliceCar& U : Units) Cars += U.Task == ESunsetUnitTask::Patrol; for (const FSunsetOfficer& O : Officers) Walk += O.Task == ESunsetOfficerTask::Beat; const FVector Me = Traffic->GetObserver().Body;
	if (Cars < R.PatrolCars && NumVehicles() < Force::MostVehicles)
	{
		FTransform T; if (FindSpawn(T, Force::PatrolNear, Force::PatrolFar, true)) if (FSunsetPoliceCar* U = SpawnUnit(T, 700, 2, false)) if (USunsetTrafficDriver* D = USunsetTrafficDriver::Attach(U->Car.Get())) { D->bObeySignals = true; D->Skill = 1.05f; D->DriveLanes(R.PatrolKmh); }
	}
	else if (Walk < R.Walkers)
	{
		const USunsetCity& City = *Traffic->Roads().City; for (int32 I = 0; I < 14; ++I)
		{
			const FSunsetWalkEdge& E = City.WalkEdges[Rng.RandHelper(City.WalkEdges.Num())]; if (E.bCrossing || E.Length < 1500) continue; const FVector P = FMath::Lerp(City.WalkNodes[E.A].Pos, City.WalkNodes[E.B].Pos, Rng.FRandRange(0.2f, 0.8f)); const float D = float(FVector::Dist2D(P, Me)); if (D < 3500 || D > 9500 || PlayerSees(P, 100)) continue;
			PlaceOfficer(FTransform(FRotator(0, Rng.FRand() * 360, 0), P), false); break;
		}
	}
}

// ------------------------------------------------------------------ cars
void USunsetPolice::CrewOut(FSunsetPoliceCar& U, int32 Number)
{
	int32 Out = 0, Manned = 0; for (const FSunsetOfficer& O : Officers) Out += O.Task == ESunsetOfficerTask::Hunt; for (const FSunsetPoliceCar& X : Units) Manned += X.Task == ESunsetUnitTask::Chase && HasDriver(X); if (Out >= Force::MostOut || (Stars >= 3 && Manned <= 1 && Out >= 2)) return;
	ASunsetVehicle* V = U.Car.Get(); bool bAny = false; for (FSunsetOfficer& O : Officers) if (O.CarId == U.Id && O.Task == ESunsetOfficerTask::Seated && Number > 0) if (ASunsetPerson* P = O.Who.Get(); P && P->GetState() == ESunsetPersonState::InCar)
	{
		P->LeaveVehicle(true); O.Task = ESunsetOfficerTask::Hunt; O.StepIn = 0.15f; O.TalkIn = 0.2f + Rng.FRand(); O.LostFor = O.NoWay = 0; O.Nearest = 1e9f; O.Way = FVector(1e9); O.Health = P->GetHealth(); --Number; bAny = true;
	}
	if (bAny && V) { if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("car_door"), V->GetActorLocation() + FVector(0, 0, 80), 0.9f, V); U.EmptyFor = 0; }
}

void USunsetPolice::ChaseCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); const FSunsetPoliceLevel& L = R.At(Stars); const FVector Pos = V.GetActorLocation(); const float D = float(FVector::Dist2D(Pos, Prey.Pos)), Kmh = FMath::Abs(V.GetSpeedKmh());
	FSunsetPoliceOrder O; const USunsetSky* Sky = USunsetSky::Get(this); const float Ease = Wanted->GetEase(); O.Top = L.Top * (1 + 0.12f * FMath::Clamp((D - 9000) / 6000, 0.f, 1.f)) * (0.8f + 0.2f * Ease); O.Lateral = L.Lateral * (0.85f + 0.15f * Ease) * (Sky ? 1 - 0.28f * Sky->GetWetness() : 1.f); O.Prey = Prey.Car; O.At = Prey.Pos; O.Velocity = Prey.Vel; U.StillFor = Kmh < 5 ? U.StillFor + Dt : 0;
	if (!Prey.bKnown) { SearchCar(U, V, Dt); return; } U.bSearchFirst = true; U.SearchFor = 0; U.NudgeIn -= Dt;
	if ((U.TalkIn -= Dt) <= 0 && Prey.bDriving) { U.TalkIn = Rng.FRandRange(8, 15); if (U.Role == ESunsetUnitRole::Tail && D < 3200) Say(&V, Stars <= 2 ? 0 : 1, 3.f); }

	if (!Prey.bDriving)		// on foot: stop well before him and get out
	{
		O.StopAt = Force::FootStop; O.Velocity = FVector::ZeroVector; O.Prey = nullptr; if (D < 6000) O.Top = FMath::Min(O.Top, 1650.f); if (Kmh < 7 && ((D < Force::CrewOutWithin && U.StillFor > 0.8f) || (D < 6500 && U.Drive.HasArrived()))) CrewOut(U, L.Crew);
	}
	else if (Prey.StandsFor > 0.7f)		// box him in, then to the doors
	{
		const FVector Ext = Prey.Car->GetExtent(); FVector At = Prey.Pos - Prey.Dir * (Ext.X + 420); switch (U.Role) { case ESunsetUnitRole::FlankLeft: case ESunsetUnitRole::FlankRight: At = Prey.Pos + Prey.Right * U.Side * 400 - Prey.Dir * 120; break; case ESunsetUnitRole::Cut: case ESunsetUnitRole::Ahead: At = Prey.Pos + Prey.Dir * (Ext.X + 480) + Prey.Right * U.Side * 120; break; case ESunsetUnitRole::Second: At = Prey.Pos - Prey.Dir * 1500; break; default: break; }
		O.At = At; O.Velocity = FVector::ZeroVector; O.StopAt = 60; if (D < 4000) O.Top = FMath::Min(O.Top, 1500.f); if (Prey.StandsFor > 1.1f && Kmh < 7 && ((D < 1900 && U.StillFor > 0.25f) || (D < 4000 && U.StillFor > 1.5f && U.Drive.HasArrived()))) CrewOut(U, L.Crew);
	}
	else
	{
		const FVector Rel = Pos - Prey.Pos; const float Along = float(Rel | Prey.Dir), Lat = float(Rel | Prey.Right); ESunsetUnitRole Role = U.Role; if (Role == ESunsetUnitRole::Ahead && (D < 3000 || !bAhead)) Role = ESunsetUnitRole::Cut;
		if (L.NudgeSpeed > 0 && U.NudgeIn <= 0 && D < 1900 && Prey.Speed > 600 && Role != ESunsetUnitRole::Second) { U.NudgeLeft = 2.4f; U.NudgeIn = L.NudgeEvery * Rng.FRandRange(0.85f, 1.3f) / Ease; if (FMath::Abs(Lat) > 40) U.Side = FMath::Sign(Lat); ++Nudges; } U.NudgeLeft = FMath::Max(0.f, U.NudgeLeft - Dt);
		switch (Role)
		{
		case ESunsetUnitRole::Tail: case ESunsetUnitRole::Second:
			O.At = Prey.Pos - Prey.Dir * (Role == ESunsetUnitRole::Second ? 1700.f : Stars <= 2 ? 900.f : 740.f); if (U.NudgeLeft > 0) { O.At = Prey.Pos - Prey.Dir * 130 + Prey.Right * U.Side * 95; O.Velocity = Prey.Vel + Prey.Dir * L.NudgeSpeed; O.bPush = true; O.Top += L.NudgeSpeed; } break;
		case ESunsetUnitRole::FlankLeft: case ESunsetUnitRole::FlankRight:
		{
			const bool bPush = U.NudgeLeft > 0 && FMath::Abs(Along) < 420; O.At = Prey.Pos + Prey.Dir * 90 + Prey.Right * U.Side * (bPush ? 120.f : 345.f); O.bPush = bPush; if (!bPush) U.NudgeLeft = 0; if (D > 4500) O.At = Prey.Pos; break;
		}
		case ESunsetUnitRole::Cut:
			if (D > 4200 && bAhead) { O.At = AheadAt; O.Velocity = FVector::ZeroVector; } else if (Along > 380) { O.At = Prey.Pos + Prey.Dir * 900; O.Velocity = Prey.Vel * (Stars >= 4 ? 0.6f : 0.74f); O.bPush = Stars >= 3; } else { O.At = Prey.Pos + Prey.Dir * 950 + Prey.Right * U.Side * 365; O.Velocity = Prey.Vel + Prey.Dir * 350; } break;
		default: O.At = AheadAt; O.Velocity = FVector::ZeroVector; O.StopAt = 250; break;
		}
	}
	U.Drive.Tick(Dt, V, O);
}

/** Nobody sees him: first where he went, then street by street inside the circle. */
void USunsetPolice::SearchCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt)
{
	const FSunsetPoliceLevel& L = FSunsetPoliceRules::Get().At(Stars); const FVector Known = Wanted->GetLastKnown(); FSunsetPoliceOrder O; O.Lateral = L.Lateral * 0.85f; U.SearchFor += Dt;
	const float Far = float(FVector::Dist2D(V.GetActorLocation(), Known)), Kmh = FMath::Abs(V.GetSpeedKmh());
	if (U.bSearchFirst) { U.bSearchFirst = U.bNear = false; U.bLook = true; U.SearchFor = 0; U.SearchAt = Known + Wanted->GetLastVelocity().GetClampedToMaxSize2D(2200) * 1.6f; U.StillFor = 0; if (U.Role == ESunsetUnitRole::Tail && U.Age > 6) Say(&V, 7, 3.f); }
	if (!U.bNear && Far < 7000) { U.bNear = true; U.SearchFor = 0; }		// the time for this place counts from here, not from the call: they used to pass by
	if (U.bLook && !Prey.bDriving)		// somebody on foot is not far: stop there, get out and look
	{
		if (Kmh < 7 && ((Far < Force::CrewOutWithin && U.StillFor > 0.5f) || (Far < 6500 && U.Drive.HasArrived()))) { U.bLook = false; CrewOut(U, L.Crew); V.SetDriveInput(0, 0, true); return; }
		if (U.SearchFor > (U.bNear ? 22.f : 60.f)) U.bLook = false;
		O.At = Known; O.StopAt = Force::FootStop; O.Top = U.bNear ? FMath::Min(L.Top, 1650.f) : L.Top; U.Drive.Tick(Dt, V, O); return;
	}
	const bool bGoing = U.SearchFor < 40 && FVector::DistSquared2D(U.SearchAt, Known) < 6000.f * 6000.f && !U.bSearchFirst && FVector::DistSquared2D(V.GetActorLocation(), Known) > 7000.f * 7000.f;
	if (FVector::DistSquared2D(V.GetActorLocation(), U.SearchAt) < 1500.f * 1500.f || (U.SearchFor > 13 && !bGoing))
	{
		const FSunsetRoads& R = Traffic->Roads(); const float Rad = FMath::Max(5000.f, Wanted->GetSearchRadius()); for (int32 I = 0; I < 25; ++I) { const FSunsetLane& A = R.Lane(R.RoadLanes[Rng.RandHelper(R.RoadLanes.Num())]); const FVector P = A.At(Rng.FRand() * A.Length); if (FVector::DistSquared2D(P, Known) < Rad * Rad && FVector::DistSquared2D(P, V.GetActorLocation()) > 3500.f * 3500.f) { U.SearchAt = P; break; } } U.SearchFor = 0;
	}
	O.At = U.SearchAt; O.Top = bGoing ? L.Top : FMath::Min(L.Top, 1750.f); if (O.Top < L.Top) O.DirectWithin = 2500; U.Drive.Tick(Dt, V, O);
}

/** It is over: crew aboard, siren off, back into the traffic, gone round the corner. */
void USunsetPolice::LeaveCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt)
{
	USunsetTrafficDriver* D = V.FindComponentByClass<USunsetTrafficDriver>();
	if (!D)
	{
		bool bWait = !HasDriver(U); for (const FSunsetOfficer& O : Officers) bWait |= O.CarId == U.Id && O.Task == ESunsetOfficerTask::Return; U.CrewWait += Dt; if (bWait && U.CrewWait < 12) { V.SetDriveInput(0, 0, true); return; }
		if (!HasDriver(U)) { U.EmptyFor = 100; return; } D = USunsetTrafficDriver::Attach(&V); D->bObeySignals = true; D->Skill = 1.1f; D->DriveLanes(42); return;
	}
	if (V.GetMode() != ESunsetVehicleMode::Physics || (U.CheckIn -= Dt) > 0) return; U.CheckIn = 0.5f;
	const FSunsetRoads& R = Traffic->Roads(); float S = 0, Off = 0; const FVector P = V.GetActorLocation(), F = V.GetActorForwardVector(); const int32 L = R.City->NearestLane(P, S, F, 500); if (L == INDEX_NONE || FVector::DistSquared2D(P, Prey.True) < 2500.f * 2500.f) return; FVector Dir; R.Lane(L).At(S, &Dir); R.Lane(L).Project(P, &Off);
	if (FMath::Abs(Off) > 60 || (Dir | F) < 0.995f || V.GetSpeedKmh() < 10) return; D->DestroyComponent(); V.SetMode(ESunsetVehicleMode::Kinematic); D = USunsetTrafficDriver::Attach(&V); D->bObeySignals = true; D->Skill = 1.05f; D->DriveLanes(FSunsetPoliceRules::Get().PatrolKmh);		// on rails it costs next to nothing
	int32 Calm = 0; for (const FSunsetPoliceCar& X : Units) Calm += X.Task == ESunsetUnitTask::Patrol; if (bTownLife && Calm < FSunsetPoliceRules::Get().PatrolCars && V.GetHealth01() > 0.85f && CrewOf(U.Id, true) > 1) U.Task = ESunsetUnitTask::Patrol;
}

void USunsetPolice::TickCar(FSunsetPoliceCar& U, float Dt)
{
	ASunsetVehicle* V = U.Car.Get(); if (U.CrewDue > 0 && U.Age > 0) { if (HasDriver(U) && U.Task != ESunsetUnitTask::Block) if (ASunsetPerson* P = MakeOfficer(V->GetActorTransform())) { P->EnterVehicle(V, 1, true); Enroll(P, U.Id, 1, ESunsetOfficerTask::Seated); } U.CrewDue = 0; }
	U.Age += Dt; U.Vels[U.VelAt] = V->GetVelocity(); U.VelAt = (U.VelAt + 1) % UE_ARRAY_COUNT(U.Vels); if (bHold) { if (V->GetMode() == ESunsetVehicleMode::Physics && HasDriver(U)) V->SetDriveInput(V->GetSpeedKmh() > 3 ? -0.8f : 0.f, 0, V->GetSpeedKmh() < 8); return; }
	if (V->GetActorUpVector().Z < 0.3f) U.BlownFor += Dt; else U.BlownFor = 0;
	switch (U.Task)
	{
	case ESunsetUnitTask::Chase:
	{
		if (!HasDriver(U))
		{
			U.EmptyFor += Dt; V->SetDriveInput(0, 0, true); bool bComing = false; FSunsetOfficer* Mate = nullptr; for (FSunsetOfficer& O : Officers) if (O.CarId == U.Id && O.Who.IsValid() && !O.Who->IsDead()) { bComing |= O.Seat == 0; if (O.Task == ESunsetOfficerTask::Seated) Mate = &O; }
			if (Mate && !bComing && U.EmptyFor > 1.2f && Prey.Me->GetBody() != ESunsetBody::ToCar && Prey.Me->GetBody() != ESunsetBody::GetIn) { ASunsetPerson* P = Mate->Who.Get(); P->LeaveVehicle(); P->EnterVehicle(V, 0, true); Mate->Seat = 0; U.EmptyFor = 0; } return;
		}
		bool bWait = false; for (const FSunsetOfficer& O : Officers) if (O.CarId == U.Id && O.Task == ESunsetOfficerTask::Return && O.Who.IsValid() && FVector::DistSquared2D(O.Who->GetFeet(), V->GetActorLocation()) < 1100.f * 1100.f) bWait = true;
		if (bWait && U.CrewWait < 3.5f) { U.CrewWait += Dt; V->SetDriveInput(0, 0, true); return; } if (!bWait) U.CrewWait = 0; U.EmptyFor = 0; ChaseCar(U, *V, Dt); break;
	}
	case ESunsetUnitTask::Leave: LeaveCar(U, *V, Dt); break;
	case ESunsetUnitTask::Patrol: if (V->GetMode() == ESunsetVehicleMode::Physics && V->FindComponentByClass<USunsetTrafficDriver>()) LeaveCar(U, *V, Dt); break;		// somebody bumped into him: back onto the rails
	default: break;		// calm patrols are driven by their traffic driver, roadblocks stand
	}
}

// ------------------------------------------------------------------ officers on foot
/** The next point on the way: round cars and corners. bOutNet: too far or behind houses, take the pavements. */
FVector USunsetPolice::WayRound(const FVector& From, const FVector& To, FSunsetOfficer& O, bool& bOutNet) const
{
	bOutNet = false; const FCollisionObjectQueryParams Walls(ECC_WorldStatic); FHitResult H; FVector D = To - From; D.Z = 0; const float Dist = float(D.Size()); if (Dist < 30) return To; const FVector Dir = D / Dist; auto Clear = [&](const FVector& A, const FVector& B) { return !GetWorld()->LineTraceSingleByObjectType(H, A + FVector(0, 0, 55), B + FVector(0, 0, 55), Walls); };
	FVector Goal = Dist > 1350 ? From + Dir * 1300 : To; const bool bOpen = Clear(From, Dist > 3000 ? From + Dir * 3000 : FVector(To.X, To.Y, FMath::Max(To.Z, From.Z)));
	if (!bOpen && Dist > 1600) { bOutNet = true; return To; }
	// cars in the way: to the corner that costs least
	const ASunsetVehicle* Hit = nullptr; float First = 1.f; const FVector2D A2(From), B2(Goal);
	auto Cross = [](const ASunsetVehicle& V, const FVector2D& A, const FVector2D& B, float Grow, float& T0) { const FTransform& X = V.GetActorTransform(); const FVector E = V.GetExtent(), P = X.InverseTransformPosition(FVector(A, X.GetLocation().Z)), Q = X.InverseTransformPosition(FVector(B, X.GetLocation().Z)) - P; float In = 0, Out = 1; for (int32 I = 0; I < 2; ++I) { const float S = float(P[I]), M = float(Q[I]), Ex = float(E[I]) + Grow; if (FMath::Abs(M) < 0.01f) { if (FMath::Abs(S) > Ex) return false; continue; } float N = (-Ex - S) / M, F = (Ex - S) / M; if (N > F) Swap(N, F); In = FMath::Max(In, N); Out = FMath::Min(Out, F); } T0 = In; return In < Out && Out > 0.01f; };
	for (const ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) if (V && FVector::DistSquared2D(V->GetActorLocation(), From) < FMath::Square(1900.f)) { float T; if (Cross(*V, A2, B2, 34, T) && T < First) { First = T; Hit = V; } }
	if (Hit)
	{
		const FTransform& X = Hit->GetActorTransform(); const FVector E = Hit->GetExtent(); float Best = 1e9f; FVector Pick = Goal; for (int32 I = 0; I < 4; ++I)
		{
			FVector C = X.TransformPosition(FVector((E.X + 52) * (I & 1 ? 1 : -1), (E.Y + 52) * (I & 2 ? 1 : -1), 0)); C.Z = From.Z; const float DC = float(FVector::Dist2D(From, C)); if (DC < 45) continue; float T; const float Cost = DC + float(FVector::Dist2D(C, To)) + (Cross(*Hit, A2, FVector2D(C), 30, T) ? 900.f : 0.f) + (Clear(From, C) ? 0.f : 1500.f); if (Cost < Best) { Best = Cost; Pick = C; }
		}
		return Pick;
	}
	if (Clear(From, Goal)) return Goal;
	// a wall or a planter: feel along it and stay on the chosen side for a moment
	float Best = 1e9f; FVector Pick = Goal; float Side = O.TurnSide; for (const float Deg : { 30.f, 60.f, 95.f, 130.f }) for (const float S : { 1.f, -1.f }) { if (O.TurnFor > 0 && S != O.TurnSide) continue; const FVector P = From + Dir.RotateAngleAxis(Deg * S, FVector::UpVector) * 330; if (!Clear(From, P)) continue; const float C = float(FVector::Dist2D(P, To)) + Deg; if (C < Best) { Best = C; Pick = P; Side = S; } }
	if (O.TurnFor <= 0) { O.TurnSide = Side; O.TurnFor = 1.3f; } return Pick;
}

void USunsetPolice::WalkOfficer(FSunsetOfficer& O, ASunsetPerson& P, const FVector& To, bool bRun, float Every)
{
	if (O.StepIn > 0) return; O.StepIn = Every; if (Prey.Me->IsSwimming() && USunsetSky::DistanceToShore(P.GetFeet()) > -260) { O.StepIn = 0.8f; O.Way = FVector(1e9); P.WalkTo(P.GetFeet(), false, float((Prey.True - P.GetFeet()).Rotation().Yaw)); return; }		// he swims: wait for him on the shore
	bool bNet; const FVector W = WayRound(P.GetFeet(), To, O, bNet); if (bNet) { O.StepIn = 2.f; O.Way = FVector(1e9); P.WalkTo(To, bRun); return; }
	if (FVector::DistSquared2D(W, O.Way) < 40 * 40 && !P.HasArrived() && bRun == O.bRun) return; O.Way = W; O.bRun = bRun; P.WalkTo(W, bRun);
}

/** Aims with a warning, then two wires that everybody can see. True while he is busy with it. */
bool USunsetPolice::TaserHim(FSunsetOfficer& O, ASunsetPerson& P, float Dt, float Dist)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); ASunsetCharacter* Me = Prey.Me; const FVector Eye = P.GetFeet() + FVector(0, 0, 140); FHitResult H; auto Free = [&] { return !GetWorld()->LineTraceSingleByObjectType(H, Eye, Prey.True + FVector(0, 0, 20), FCollisionObjectQueryParams(ECC_WorldStatic)); }; const float Yaw = float((Prey.True - P.GetFeet()).Rotation().Yaw);
	if (O.AimLeft < 0)
	{
		if ((Stars < R.TaserFrom && Wanted->GetResistAge() > 14 && Standoff < 9) || O.TaserIn > 0 || TaserPause > 0 || (Dist < R.TaserMin && Standoff < 9) || Dist > R.TaserMax || Me->IsTumbling() || Prey.bDriving || Me->GetBody() != ESunsetBody::Foot || !Prey.bKnown || !Free()) return false;
		O.AimLeft = R.TaserAim; TaserPause = R.TaserPause; P.WalkTo(P.GetFeet(), false, Yaw); P.PlayAnim(TEXT("Point"), true, 0.15f); O.Way = FVector(1e9); Say(&P, 6, 1.8f); return true;
	}
	if ((O.AimLeft -= Dt) > 0) return true; O.AimLeft = -1; O.TaserIn = R.TaserEvery * Rng.FRandRange(0.9f, 1.3f); TaserPause = R.TaserPause; O.StepIn = 0.7f; ++TaserShots;
	if (!Beam) { FActorSpawnParameters S; S.ObjectFlags |= RF_Transient; Beam = GetWorld()->SpawnActor<ASunsetTaserBeam>(S); } USunsetEvents* E = USunsetEvents::Get(this); if (E) E->Sound(TEXT("taser"), Eye, 1.f, &P);
	const FVector To = Prey.True - P.GetFeet(), Dir = To.GetSafeNormal2D(); const float Across = FMath::Abs(float(FVector2D::CrossProduct(FVector2D(Dir), FVector2D(Prey.TrueVel)))); const bool bHit = Dist < R.TaserMax * 1.2f && !Prey.bDriving && Me->GetBody() == ESunsetBody::Foot && Free() && Rng.FRand() < 0.94f - 0.5f * FMath::Clamp(Across / 700, 0.f, 1.f);
	if (!bHit) { const FVector Miss = P.GetFeet() + Dir.RotateAngleAxis(Rng.FRand() < 0.5f ? 9 : -9, FVector::UpVector) * FMath::Min(Dist + 200, 1000.f) + FVector(0, 0, 40); if (Beam) Beam->Fire(&P, Me, R.TaserHold * 0.6f, &Miss); return true; }
	if (Beam) Beam->Fire(&P, Me, R.TaserHold); ++TaserHits; FSunsetDamageEvent Ev; Ev.Type = ESunsetDamage::Taser; Ev.Amount = R.TaserDamage; Ev.Location = Prey.True; Ev.Causer = &P; Ev.Responsible = &P; Me->TakeSunsetDamage(Ev); return true;
}

void USunsetPolice::Hunt(FSunsetOfficer& O, ASunsetPerson& P, float Dt)
{
	const FVector Feet = P.GetFeet(); const float D = float(FVector::Dist2D(Feet, Prey.Pos)); const FSunsetPoliceCar* Mine = O.CarId ? FindUnit(O.CarId) : nullptr; auto Back = [&] { O.Task = ESunsetOfficerTask::Return; O.StepIn = 0; O.AimLeft = O.BlowIn = -1; O.LostFor = 0; };
	if (!Prey.bKnown)
	{
		O.LostFor += Dt; O.AimLeft = O.BlowIn = -1; if (O.LostFor > (Mine ? Prey.bDriving ? 5.f : 15.f : 18.f)) { Back(); return; } if (D > 250) WalkOfficer(O, P, Prey.Pos + Wanted->GetLastVelocity().GetClampedToMaxSize2D(500) * 0.6f, D > 700); return;
	}
	O.LostFor = 0; if (Prey.bDriving && Prey.StandsFor <= 0 && (Prey.Speed > 700 || D > 1600)) { Back(); return; } if (!Prey.bDriving && D > 6500 && Mine) { Back(); return; }
	const float Yaw = float((Prey.True - Feet).Rotation().Yaw);
	if ((O.TalkIn -= Dt) <= 0 && SayIn <= 0 && D < 2600) { O.TalkIn = Rng.FRandRange(4, 9); Say(&P, Prey.bDriving ? 4 : Wanted->GetResistAge() < 6 && D < 400 ? 5 : D < 420 ? 3 : 2); }
	if (Prey.bDriving)
	{
		// to a door; if other cars leave no way to it, just to the side of the car that is nearest
		const FTransform& X = Prey.Car->GetActorTransform(); const FVector E = Prey.Car->GetExtent(), L = X.InverseTransformPosition(Feet), Edge(FMath::Clamp(L.X, -E.X, E.X), FMath::Clamp(L.Y, -E.Y, E.Y), 0); const float Gap = float(FVector::Dist2D(L, Edge));
		if (Gap < O.Nearest - 12 || Gap > 700) { O.Nearest = Gap; O.NoWay = 0; } else O.NoWay += Dt;
		FTransform Door; FVector At; if (O.NoWay < 1.6f && (Prey.Car->GetDoorStand(0, Door) || Prey.Car->GetDoorStand(1, Door))) At = Door.GetLocation(); else { At = X.TransformPosition(Edge + (L - Edge).GetSafeNormal2D() * 60); At.Z = Feet.Z; }
		if (Gap > 95 && FVector::DistSquared2D(Feet, At) > 60 * 60) WalkOfficer(O, P, At, FVector::DistSquared2D(Feet, At) > 350.f * 350.f || Stars > 1); else if (O.StepIn <= 0) { O.StepIn = 0.6f; O.Way = FVector(1e9); P.WalkTo(Feet, false, Yaw); } return;
	}
	O.NoWay = 0; O.Nearest = 1e9f;
	if (TaserHim(O, P, Dt, D)) return; const bool bFight = Wanted->GetResistAge() < 9 && !Prey.Me->IsTumbling() && !Prey.Me->IsArrested(); O.NextBlow -= Dt;
	if (O.BlowIn > 0)
	{
		if ((O.BlowIn -= Dt) <= 0 && D < Force::BlowReach + 25 && P.GetState() == ESunsetPersonState::Stand) { FSunsetDamageEvent E; E.Amount = Force::BlowDamage; E.Type = ESunsetDamage::Melee; E.Impulse = (Prey.True - Feet).GetSafeNormal2D() * 170; E.Location = Prey.True; E.Causer = &P; E.Responsible = &P; Prey.Me->TakeSunsetDamage(E); if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("punch"), Prey.True, 0.9f, &P); } return;
	}
	if (Standoff > 4)		// he stands where nobody can reach him: step back until there is a clear line for the taser
	{
		FVector Away = (Feet - Prey.True).GetSafeNormal2D(); if (Away.IsNearlyZero()) Away = P.GetActorForwardVector(); if (D < 480) { const FVector To = Prey.True + Away * 580; WalkOfficer(O, P, FVector(To.X, To.Y, Feet.Z), false, 0.5f); }
		else if (O.StepIn <= 0) { O.StepIn = 0.6f; O.Way = FVector(1e9); P.WalkTo(Feet, false, Yaw); } return;
	}
	if (D > 125) { const FVector To = Prey.True + Prey.TrueVel.GetClampedToMaxSize2D(500) * FMath::Clamp(D / 1100, 0.f, 0.7f); WalkOfficer(O, P, FVector(To.X, To.Y, Feet.Z) - (To - Feet).GetSafeNormal2D() * 80, D > 380 || Prey.Speed > 200, D < 500 ? 0.16f : 0.28f); }
	else if (O.StepIn <= 0 && FMath::Abs(FMath::FindDeltaAngleDegrees(float(P.GetActorRotation().Yaw), Yaw)) > 22) { O.StepIn = 0.35f; O.Way = FVector(1e9); P.WalkTo(Feet, false, Yaw); }
	if (bFight && D < Force::BlowReach && O.NextBlow <= 0 && P.GetState() == ESunsetPersonState::Stand) { O.NextBlow = Rng.FRandRange(1.4f, 2.5f); O.BlowIn = 0.42f; O.StepIn = 0.5f; P.PlayAnim(Rng.FRand() < 0.5f ? TEXT("MM_Attack_01") : TEXT("MM_Attack_02"), false, 0.12f); }
}

void USunsetPolice::GoBack(FSunsetOfficer& O, ASunsetPerson& P, float Dt)
{
	const ESunsetPersonState S = P.GetState(); if (S == ESunsetPersonState::InCar) { O.Task = ESunsetOfficerTask::Seated; return; } FSunsetPoliceCar* U = O.CarId ? FindUnit(O.CarId) : nullptr; ASunsetVehicle* V = U ? U->Car.Get() : nullptr; const float D = float(FVector::Dist2D(P.GetFeet(), Prey.Pos));
	if (Stars > 0 && Prey.bKnown && ((!Prey.bDriving && D < 2600) || (Prey.StandsFor > 1 && D < 1300))) { if (S == ESunsetPersonState::ToCar) P.StopWalking(); O.Task = ESunsetOfficerTask::Hunt; O.StepIn = 0; return; }
	const float C = V ? float(FVector::Dist2D(P.GetFeet(), V->GetActorLocation())) : 1e9f; O.LostFor += Dt;
	if (!V || V->IsWrecked() || V->IsFlipped() || C > 6000 || O.LostFor > 25 || (V->GetDriver() && V->GetSpeedKmh() > 14))		// no car: back to the beat
	{
		O.CarId = 0; if (Stars > 0) { if (Prey.bKnown && !Prey.bDriving && D < 6000) { O.Task = ESunsetOfficerTask::Hunt; O.LostFor = 0; } else if (O.LostFor < 25) { if (D > 600) WalkOfficer(O, P, Prey.Pos, true, 0.5f); return; } } if (O.Task != ESunsetOfficerTask::Hunt) { P.SetScripted(false); P.JoinCrowd(); O.Task = ESunsetOfficerTask::Beat; } return;
	}
	if (S == ESunsetPersonState::ToCar) return; bool bTaken = false; for (const FSunsetOfficer& X : Officers) bTaken |= &X != &O && X.CarId == O.CarId && X.Seat == 0 && X.Who.IsValid() && !X.Who->IsDead(); if (!bTaken) O.Seat = 0; else if (O.Seat == 0) O.Seat = 1;
	FTransform Door; if (!V->GetDoorStand(O.Seat, Door)) Door = FTransform(V->GetActorTransform().TransformPosition(FVector(20, (V->GetExtent().Y + 60) * (O.Seat ? 1 : -1), 0)));
	if (FVector::DistSquared2D(P.GetFeet(), Door.GetLocation()) > 170 * 170) WalkOfficer(O, P, Door.GetLocation(), true); else { P.EnterVehicle(V, O.Seat, false); O.StepIn = 0.2f; }
}

void USunsetPolice::TickOfficer(FSunsetOfficer& O, float Dt)
{
	ASunsetPerson* P = O.Who.Get(); O.Age += Dt; O.StepIn -= Dt; O.TurnFor -= Dt; O.TaserIn -= Dt; const ESunsetPersonState S = P->GetState(); if (P->IsDead()) { if (O.Task != ESunsetOfficerTask::Down) { O.Task = ESunsetOfficerTask::Down; O.Age = 0; O.CarId = 0; } return; }
	if (P->GetHealth() < O.Health - 1) { O.NextBlow = FMath::Min(O.NextBlow, 0.6f); O.AimLeft = O.BlowIn = -1; } O.Health = P->GetHealth(); if (S == ESunsetPersonState::CarClip)		// getting in or out; should that ever hang, stand him beside the car
	{
		if ((O.ClipFor += Dt) < 6) return; O.ClipFor = 0; UE_LOG(LogSunset, Display, TEXT("[police] car clip hangs, known to the crowd %d: %s"), Crowd->GetPeople().Contains(P), *P->Describe());
		const FSunsetPoliceCar* U = FindUnit(O.CarId); const FTransform At = U && U->Car.IsValid() ? FTransform(FRotator(0, P->GetActorRotation().Yaw, 0), U->Car->GetActorTransform().TransformPosition(FVector(20, -(U->Car->GetExtent().Y + 70), 0))) : FTransform(P->GetFeet());
		const ESunsetOfficerTask Task = O.Task; const int32 CarId = O.CarId, Seat = O.Seat; RetirePerson(P); if (ASunsetPerson* New = MakeOfficer(At)) { O.Who = New; O.CarId = CarId; O.Seat = Seat; O.Task = Task; O.Health = New->GetHealth(); O.StepIn = 0; O.Way = FVector(1e9); } return;
	}
	O.ClipFor = 0; if (S == ESunsetPersonState::Ragdoll || S == ESunsetPersonState::GetUp || S == ESunsetPersonState::Stumble) { O.AimLeft = O.BlowIn = -1; O.Way = FVector(1e9); return; }
	switch (O.Task)
	{
	case ESunsetOfficerTask::Seated: if (S != ESunsetPersonState::InCar) { P->SetScripted(true); O.Task = Stars > 0 ? ESunsetOfficerTask::Hunt : ESunsetOfficerTask::Return; O.StepIn = 0.6f; O.LostFor = 0; } break;		// pulled out
	case ESunsetOfficerTask::Hunt: if (Stars == 0) { O.Task = ESunsetOfficerTask::Return; O.LostFor = 0; } else Hunt(O, *P, Dt); break;
	case ESunsetOfficerTask::Return: GoBack(O, *P, Dt); break;
	case ESunsetOfficerTask::Guard: { const float D = float(FVector::Dist2D(P->GetFeet(), Prey.Pos)); if (Prey.bKnown && ((!Prey.bDriving && D < 3000) || (Prey.StandsFor > 1 && D < 2500))) { P->StopAnim(); O.Task = ESunsetOfficerTask::Hunt; O.StepIn = 0; } break; }
	default: break;
	}
}

// ------------------------------------------------------------------ the arrest
void USunsetPolice::TickArrest(float Dt)
{
	const FSunsetPoliceRules& R = FSunsetPoliceRules::Get(); ASunsetPerson* By = nullptr; int32 N = 0; float Near = 1e9f; const bool bSlow = Prey.bDriving ? Prey.TrueVel.Size2D() < 190 : Prey.TrueVel.Size2D() < R.Slow || Prey.Me->IsTumbling();
	if (Stars > 0 && Prey.bKnown && !Prey.Me->IsDead()) for (const FSunsetOfficer& O : Officers)
	{
		ASunsetPerson* P = O.Who.Get(); if (!P || P->IsDead() || O.Task != ESunsetOfficerTask::Hunt || (P->GetState() != ESunsetPersonState::Stand && P->GetState() != ESunsetPersonState::Go) || FMath::Abs(P->GetFeet().Z + 90 - Prey.True.Z) > 190) continue; float D;
		if (Prey.bDriving) { const FVector L = Prey.Car->GetActorTransform().InverseTransformPosition(P->GetFeet()), E = Prey.Car->GetExtent(); D = float(FVector2D(FMath::Max(0.0, FMath::Abs(L.X) - E.X), FMath::Max(0.0, FMath::Abs(L.Y) - E.Y)).Size()); if (D > R.ReachCar && !(O.NoWay > 2.5f && D < 330)) continue; } else { D = float(FVector::Dist2D(P->GetFeet(), Prey.True)); if (D > R.Reach) continue; }
		++N; if (D < Near) { Near = D; By = P; }
	}
	bool bClose = false; if (!By && bSlow && !Prey.bDriving && Stars > 0) for (const FSunsetOfficer& O : Officers) bClose |= O.Task == ESunsetOfficerTask::Hunt && O.Who.IsValid() && FVector::DistSquared2D(O.Who->GetFeet(), Prey.True) < 750.f * 750.f; Standoff = Prey.Me->IsTumbling() ? 0.f : bClose ? Standoff + Dt : FMath::Max(0.f, Standoff - Dt * 2);		// out of reach on a wall or a roof: the taser ends that
	if (By && bSlow) { if (Arrest <= 0 && SayIn <= 0) Say(By, Prey.bDriving ? 4 : 3); if (!Prey.Me->IsAttacking()) Arrest += Dt / R.ArrestSeconds * FMath::Clamp(Wanted->GetEase() + 0.1f, 0.4f, 1.f) * (1 + 0.35f * FMath::Min(N - 1, 2)); } else Arrest = FMath::Max(0.f, Arrest - Dt / R.ArrestSeconds * (bSlow ? 1.f : 2.5f));
	Wanted->SetArrest(FMath::Min(Arrest, 1.f)); if (Arrest >= 1 && By) { Arrest = 0; Wanted->Catch(By); }
}

// ------------------------------------------------------------------ order
void USunsetPolice::Tidy(float Dt)
{
	if ((TidyIn -= Dt) > 0) return; const float Step = 0.4f; TidyIn = Step; const FVector Me = Prey.True; const FSunsetPoliceRules& R = FSunsetPoliceRules::Get();
	for (int32 I = Units.Num() - 1; I >= 0; --I)
	{
		FSunsetPoliceCar& U = Units[I]; ASunsetVehicle* V = U.Car.Get(); if (!V) { Abandon(I); continue; } const FVector P = V->GetActorLocation(); const float D = float(FVector::Dist2D(P, Me)); const bool bSeen = PlayerSees(P, 300) && D < 24000; U.UnseenFor = bSeen ? 0 : U.UnseenFor + Step;
		if (V->IsWrecked() || (CrewOf(U.Id, false) == 0 && U.Age > 1.5f) || (U.Task == ESunsetUnitTask::Leave && U.EmptyFor > 60)) { Abandon(I); continue; }
		bool bGo = false; const float Stuck = U.Drive.GetStuck(); switch (U.Task)
		{
		case ESunsetUnitTask::Patrol: bGo = D > 27000 || (D > 16000 && U.UnseenFor > 8 && !bTownLife) || (!bTownLife && U.UnseenFor > 2 && D > 6000 && V->FindComponentByClass<USunsetTrafficDriver>()); break;
		case ESunsetUnitTask::Leave: bGo = (U.UnseenFor > 0.7f && D > 5000) || (U.Age > 25 && U.UnseenFor > 0.3f && D > 2500) || D > 20000; break;
		// a car that he shook off must not come round the next corner at once: Again
		case ESunsetUnitTask::Chase: bGo = D > 23000 || (D > (Stars >= 3 ? 11000 : 13000) && U.UnseenFor > 3 && U.Age > (Stars >= 3 ? 9 : 16)) || (Stuck > 8 && U.UnseenFor > 0.5f && D > 2500) || (U.BlownFor > 3 && U.UnseenFor > 0.5f) || (U.EmptyFor > 20 && U.UnseenFor > 2 && D > 6000); if (bGo) { ++Recycled; bShook |= Prey.bDriving; const float Again = R.At(Stars).Again; SpawnIn = Prey.bDriving && Again > 2 ? FMath::Max(SpawnIn, Again) : FMath::Min(SpawnIn, 1.5f); } else if (Stuck > 20 || U.BlownFor > 6) { UE_LOG(LogSunset, Display, TEXT("[police] car %d gives up at %s (stuck %.0f s)"), U.Id, *P.ToCompactString(), Stuck); Abandon(I); continue; } break;
		default: break;
		}
		if (bGo) Delete(I);
	}
	for (int32 I = Strays.Num() - 1; I >= 0; --I)
	{
		FStray& S = Strays[I]; ASunsetVehicle* V = S.Car.Get(); if (!V || V->bPlayerOwned) { Strays.RemoveAt(I); continue; } if (V->GetDriver() && V->GetDriver() == Prey.Me) { S.Age = S.Unseen = 0; continue; }
		const FVector P = V->GetActorLocation(); const float D = float(FVector::Dist2D(P, Me)); S.Age += Step; S.Unseen = PlayerSees(P, 300) ? 0 : S.Unseen + Step; if ((S.Unseen > 1.2f && D > (Strays.Num() > 3 ? 2500.f : 4000.f)) || D > 20000) { V->Destroy(); Strays.RemoveAt(I); }
	}
	int32 Beat = 0;
	for (int32 I = Officers.Num() - 1; I >= 0; --I)
	{
		FSunsetOfficer& O = Officers[I]; ASunsetPerson* P = O.Who.Get(); if (!P || P->IsHidden()) { if (P) P->SetActorLocation(FVector(3e6, 3e6, 0)); Officers.RemoveAtSwap(I); continue; } if (P->GetState() == ESunsetPersonState::InCar) continue;		// hidden: the crowd took him back already
		const float D = float(FVector::Dist2D(P->GetFeet(), Me)); O.Unseen = PlayerSees(P->GetFeet(), 100) ? 0 : O.Unseen + Step; bool bGo = false;
		if (O.Task == ESunsetOfficerTask::Down) bGo = (O.Unseen > 3 && O.Age > 12 && D > 1500) || D > 12000 || O.Age > 120; else if (O.Task == ESunsetOfficerTask::Beat) bGo = !P->IsScripted() && O.Unseen > 1 && D > 2500 && (++Beat > R.Walkers || !bTownLife); else bGo = O.CarId == 0 && O.Unseen > 3 && D > 7000;
		if (bGo) DropOfficer(I);
	}
}

void USunsetPolice::Tick(float Dt)
{
	SUNSET_MEMORY("Police");
	Super::Tick(Dt); if (!bPlay || Dt <= 0 || !Wanted.IsValid() || !Traffic.IsValid() || !Crowd.IsValid()) return; const double T0 = FPlatformTime::Seconds(); ReadPrey(Dt); if (!Prey.Me) return; SayIn -= Dt; TaserPause -= Dt;
	if (CuffIn > 0 && (CuffIn -= Dt) <= 0) if (USunsetAnimInstance* A = Prey.Me->GetAnim(); A && Prey.Me->IsArrested() && !Prey.Me->IsTumbling()) { FSunsetPlay P; P.bLoop = true; P.BlendIn = 0.45f; A->Play("Cuff", P); }		// wrists behind the back
	if (!bHold) { LookOut(Dt); if (Stars > 0) { PlanAhead(Dt); if ((RoleIn -= Dt) <= 0) { RoleIn = 1.1f; GiveRoles(); } Dispatch(Dt); TryBlock(Dt); BuildBlock(); } else TownLife(Dt); }
	for (int32 I = Units.Num() - 1; I >= 0; --I) if (Units[I].Car.IsValid()) TickCar(Units[I], Dt);
	if (!bHold) { for (int32 I = Officers.Num() - 1; I >= 0; --I) if (Officers[I].Who.IsValid()) TickOfficer(Officers[I], Dt); TickArrest(Dt); if (!bHold) Tidy(Dt); }
	LastMs = float(FPlatformTime::Seconds() - T0) * 1000;
}

#undef LOCTEXT_NAMESPACE
