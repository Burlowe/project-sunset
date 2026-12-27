#include "Missions/SunsetObjective.h"
#include "AI/SunsetTraffic.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PrimitiveComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetPathDriver.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"

#define LOCTEXT_NAMESPACE "SunsetObjective"

/** How races, tails and taxi rides feel. */
namespace SunsetDrive
{
	constexpr float Countdown = 3.4f, GridGap = 850.f, GateWidth = 1500.f;	// a gate counts anywhere on the street, also for who cuts the corner
	constexpr float BandBehind = 0.07f, BandAhead = 0.18f, BandLength = 140.f;	// rubber band: at most 7 % faster behind the player, 18 % slower in front, full effect at 140 m: one crash does not lose the race
	// after a lost race the rivals give way without a word, in full after four: they drive their line a little slower, their band pulls them to a place behind the player instead of beside him,
	// and it holds the ones in front back sooner. The first race knows nothing of this
	constexpr float MercySkill = 0.30f, MercyBehind = 90.f, MercyAhead = 0.27f, MercyLength = 50.f;
	constexpr float RaceCarLeast = 0.52f, RaceDriverLeast = 0.55f;	// below half of its health a car gets weak and pulls to one side
	constexpr float SeenNear = 1.f / 5.f, SeenCool = 1.f / 9.f, LostAfter = 11.f;	// tailing: noticed after 5 s too close, lost after 11 s too far
	// taxi: fare in dollars, distances in metres; "par" is a brisk but legal time
	constexpr float FareBase = 28.f, FarePerMetre = 0.17f, ParMs = 10.5f, ParExtra = 9.f, HurryBonus = 0.7f, SmoothTip = 55.f, CalmTip = 25.f;
}

static void HoldStill(ASunsetVehicle* V)
{
	if (UPrimitiveComponent* P = V ? Cast<UPrimitiveComponent>(V->GetRootComponent()) : nullptr; P && P->IsSimulatingPhysics()) { P->SetPhysicsLinearVelocity(FVector(0, 0, P->GetPhysicsLinearVelocity().Z)); P->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector); }
}
static void PutCar(ASunsetVehicle* V, const FVector& P, const FVector& Dir) { V->SetActorTransform(FTransform(Dir.Rotation(), FSunsetPlace::Ground(V->GetWorld(), P + FVector(0, 0, 40)) + FVector(0, 0, 6)), false, nullptr, ETeleportType::ResetPhysics); }

// --- race: {"car", "through": [junctions], "laps", "rivals": [{"name", "model", "paint", "skill"}], "need", "record"}
class FSunsetRace : public FSunsetObjective
{
	struct FRival { FText Name; FSunsetPathDriver Driver; float Finished = 0.f; };
	FSunsetTrack Track, Easy; TArray<FRival> Rivals; TArray<float> Gates;	// distances along the track, the last is the finish
	float Clock = -SunsetDrive::Countdown, Mine2 = 0.f, Finish = 0.f, Grid = 0.f, Idle = 0.f, Mercy = 0.f; int32 Gate = 0, Laps = 1, Need = 1; int32 Shown = 99; bool bTold = false;
	TWeakObjectPtr<ASunsetMarker> Now, Then;

	/** Lost races count until one is won, also over a mission that was given up and over a save. */
	FName LostKey() const { return FName(*(TEXT("lost_") + Def.Str(TEXT("record")))); }
	void Lost(const FText& Reason) { if (USunsetProfile* Pr = USunsetProfile::Get(M)) Pr->AddStat(LostKey(), 1); Fail(Reason); }
	int32 Position() const { int32 P = 1; for (const FRival& R : Rivals) P += R.Finished > 0.f || R.Driver.Along > Mine2; return P; }
	FVector GatePos(int32 I) const { return FSunsetPlace::Ground(M->GetWorld(), Track.At(Gates[I])); }
	void ShowGates()
	{
		if (Now.IsValid()) { Now->Move(GatePos(Gate)); } if (Then.IsValid()) { const bool b = Gates.IsValidIndex(Gate + 1); Then->SetOn(b); if (b) Then->Move(GatePos(Gate + 1)); }
	}
	virtual void Begin() override
	{
		const TArray<FString> Through = Def.Strings(TEXT("through")); Laps = FMath::Max(1, int32(Def.Num(TEXT("laps"), 1))); Need = int32(Def.Num(TEXT("need"), 1));
		const TArray<FVector> Road = SunsetRoadPath(M->GetWorld(), Through, true); ASunsetVehicle* V = NeedCar(); ASunsetCharacter* C = Player(); if (Road.Num() < 40 || !V || !C) { Done(); return; }
		Track.Set(Road, true, 62.f); Grid = float(Def.Num(TEXT("grid"), 60)) * 100.f; Finish = Grid + Laps * Track.Length();
		TArray<float> One; for (const FString& S : Through) if (const FSunsetPlace P = M->Place(S); P.bOk) { float Best = 0, BD = MAX_flt; for (int32 I = 0; I < Road.Num(); ++I) { const float D = float(FVector::DistSquared2D(Road[I], P.Pos)); if (D < BD) { BD = D; Best = I * FSunsetTrack::Gap; } } One.Add(Best); }
		One.Sort(); for (int32 L = 0; L <= Laps; ++L) for (const float D : One) { const float G = D + L * Track.Length(); if (G > Grid + 2500.f && G < Finish - 2500.f) Gates.Add(G); } Gates.Add(Finish);
		// the grid stands on both lanes of the street
		float Beside = 330.f; if (const USunsetCity* City = USunsetCity::Get(M)) { FVector Dir; const FVector P = Track.At(Grid, &Dir); float D; const int32 L = City->NearestLane(P, D, Dir); if (L != INDEX_NONE) for (const int32 S : City->Lanes[L].Side) Beside = float((City->Lanes[S].At(City->Lanes[S].Project(P)) - P) | FVector(-Dir.Y, Dir.X, 0)); }
		const TArray<FSunsetJson> List = Def.List(TEXT("rivals")); Mercy = M->Mercy(); if (const USunsetProfile* Pr = USunsetProfile::Get(M); Pr && Pr->Data) if (const float* N = Pr->Data->Stats.Find(LostKey())) Mercy = FMath::Clamp(FMath::Max(Mercy, *N * 0.25f), 0.f, 1.f);
		const auto Slot = [&](int32 I, FVector& P, FVector& Dir) { const float D = Grid - 500.f - (I / 2) * SunsetDrive::GridGap; P = Track.At(D, &Dir) + FVector(-Dir.Y, Dir.X, 0) * (I % 2 ? Beside : 0.f); return D; };
		if (USunsetTraffic* T = USunsetTraffic::Get(M)) T->ClearArea(Track.At(Grid), 9000.f);
		for (int32 I = 0; I < List.Num(); ++I)
		{
			FVector P, Dir; const float D = Slot(I, P, Dir); const FLinearColor Paint = List[I].Color(TEXT("paint"), FLinearColor::White); const FName Model = List[I].Has(TEXT("model")) ? List[I].Name(TEXT("model")) : FName(TEXT("strix"));
			ASunsetVehicle* R = ASunsetVehicle::Spawn(M->GetWorld(), Model, FTransform(Dir.Rotation(), FSunsetPlace::Ground(M->GetWorld(), P) + FVector(0, 0, 6)), ESunsetVehicleMode::Physics, &Paint); if (!R) continue;
			R->bKeep = true; Extras.Add(R); FRival N; N.Name = List[I].Text(TEXT("name")); N.Driver.Start(R, &Track, D, I % 2 ? Beside : 0.f); N.Driver.Lane = (I - 1) * 55.f; N.Driver.Skill = float(List[I].Num(TEXT("skill"), 0.95)) * (1.f - SunsetDrive::MercySkill * Mercy); Rivals.Add(N);
			if (ASunsetMissionPerson* Man = ASunsetMissionPerson::Spawn(M->GetWorld(), TEXT("any"), FSunsetPlace{P, 0.f, true})) { Man->Board(R, 0, true); R->SetDriver(Man); Extras.Add(Man); }
		}
		FVector P, Dir; Mine2 = Slot(Rivals.Num(), P, Dir); PutCar(V, P, Dir); if (C->GetVehicle() != V) C->EnterVehicle(V, true);
		if (APlayerController* PC = Cast<APlayerController>(C->GetController())) { PC->SetControlRotation(FRotator(-8, Dir.Rotation().Yaw, 0)); if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1, 0, 0.8f, FLinearColor::Black); }
		Now = AddMarker(GatePos(0), ESunsetMarker::Race, 640.f); Then = AddMarker(GatePos(0), ESunsetMarker::Race, 640.f); if (Then.IsValid()) Then->Strength = 0.35f; ShowGates();
	}
	virtual void Tick(float Dt) override
	{
		ASunsetVehicle* V = NeedCar(); USunsetEvents* E = USunsetEvents::Get(M); if (!V || !Gates.Num()) return; Clock += Dt;
		if (Clock < 0.f) { HoldStill(V); if (const int32 N = Countdown(); N != Shown && N > 0) { Shown = N; if (E) E->Sound(TEXT("race_beep"), V->GetActorLocation(), 0.8f); } }
		else if (Shown != 0) { Shown = 0; for (FRival& R : Rivals) R.Driver.bGo = true; if (E) E->Sound(TEXT("race_go"), V->GetActorLocation(), 1.f); }
		int32 Home = 0;
		for (FRival& R : Rivals)
		{
			const float Behind = ((Mine2 - R.Driver.Along) / 100.f - SunsetDrive::MercyBehind * Mercy) / (SunsetDrive::BandLength - SunsetDrive::MercyLength * Mercy);
			R.Driver.Scale = 1.f + FMath::Clamp(Behind, -1.f, 1.f) * (Behind > 0 ? SunsetDrive::BandBehind : SunsetDrive::BandAhead + SunsetDrive::MercyAhead * Mercy);
			if (R.Finished > 0.f) R.Driver.Scale = 0.4f; R.Driver.Tick(Dt); if (R.Finished <= 0.f && R.Driver.Along >= Finish) R.Finished = Clock; Home += R.Finished > 0.f;
		}
		if (V->GetHealth01() < SunsetDrive::RaceCarLeast && !V->IsWrecked()) V->SetHealth01(SunsetDrive::RaceCarLeast);	// it may look like scrap, but nobody loses the cup to an exploding engine
		if (ASunsetCharacter* C = Player(); C && !C->IsDead() && C->GetHealth01() < SunsetDrive::RaceDriverLeast) C->Heal((SunsetDrive::RaceDriverLeast - C->GetHealth01()) * 100.f);	// ... or to his seat belt
		const FVector P = V->GetActorLocation(); Mine2 = FMath::Min(Track.Nearest(P, Mine2), Gates[Gate] - 1.f); Idle += Dt;
		if (FVector::DistSquared2D(P, Track.At(Gates[Gate])) < FMath::Square(SunsetDrive::GateWidth))
		{
			Mine2 = Gates[Gate]; Idle = 0.f; if (E) E->Sound(TEXT("race_gate"), P, 0.7f);
			if (++Gate == Gates.Num())
			{
				--Gate; const int32 Place = 1 + Home; M->ResultRow(LOCTEXT("Place", "Derece"), FText::Format(LOCTEXT("Nth", "{0}."), Place)); M->ResultRow(LOCTEXT("RaceTime", "Yarış süresi"), SunsetClock(Clock));
				if (USunsetProfile* Pr = USunsetProfile::Get(M); Pr && Pr->Data) { Pr->AddStat(TEXT("races"), 1); if (Place == 1) Pr->AddStat(TEXT("races_won"), 1); if (Place <= Need) Pr->Data->Stats.Remove(LostKey()); if (Def.Has(TEXT("record"))) { float& B = Pr->Data->Stats.FindOrAdd(FName(*(TEXT("best_") + Def.Str(TEXT("record"))))); if (B <= 0.f || Clock < B) B = Clock; } }
				if (Place <= Need) Done(); else Lost(FText::Format(LOCTEXT("RaceLost", "Yarışı {0}. sırada bitirdin."), Place)); return;
			}
			ShowGates(); if (E && Gate == Gates.Num() - 1) E->Notify(LOCTEXT("LastGate", "Son düzlük!"), ESunsetNotify::Mission);
		}
		if (Home == Rivals.Num() && Rivals.Num() && Gates.Num() - Gate > 3) Lost(LOCTEXT("RaceOver", "Herkes bitirdi, sen hâlâ yoldasın.")); else if (Idle > 75.f) Lost(LOCTEXT("RaceLeft", "Yarıştan koptun."));
	}
	virtual void End() override { for (FRival& R : Rivals) if (ASunsetVehicle* V = R.Driver.Car.Get()) { V->SetDriveInput(0, 0, true); if (FVector::Dist2D(V->GetActorLocation(), PlayerPos()) > 6000. && !V->WasRecentlyRendered(0.5f)) { if (APawn* Man = V->GetDriver()) Man->Destroy(); V->Destroy(); } } FSunsetObjective::End(); }	// nobody stays standing across the street where he does not look
	virtual FText Text() const override { const ASunsetCharacter* C = Player(); return Clock < 0.f ? LOCTEXT("Ready", "Hazırlan") : C && !C->IsDriving() ? LOCTEXT("BackRace", "Arabana dön!") : FSunsetObjective::Text(); }
	virtual void Targets(TArray<FVector>& Out) const override { if (Gates.Num()) { Out.Add(Track.At(Gates[Gate])); if (Gates.IsValidIndex(Gate + 1)) Out.Add(Track.At(Gates[Gate + 1])); } }
	virtual bool Way(TArray<FVector>& Out) const override
	{
		if (!Gates.Num()) return false; const float To = Gates[FMath::Min(Gate + 1, Gates.Num() - 1)]; for (float D = FMath::Max(0.f, Mine2); D <= To; D += FSunsetTrack::Gap) Out.Add(Track.At(D)); return Out.Num() > 1;
	}
	virtual int32 Countdown() const override { return Clock < 0.f ? FMath::Min(3, FMath::CeilToInt(-Clock)) : Clock < 1.f ? 0 : -1; }
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const override
	{
		Out.Add({LOCTEXT("Rank", "Sıra"), FText::FromString(FString::Printf(TEXT("%d / %d"), Position(), Rivals.Num() + 1))}); if (Laps > 1) Out.Add({LOCTEXT("Lap", "Tur"), FText::FromString(FString::Printf(TEXT("%d / %d"), FMath::Clamp(1 + FMath::FloorToInt((Mine2 - Grid) / Track.Length()), 1, Laps), Laps))});
		Out.Add({LOCTEXT("Time", "Süre"), SunsetClock(FMath::Max(0.f, Clock))});
	}
	virtual void Markers(TArray<FSunsetMapMarker>& Out) const override { for (const FRival& R : Rivals) if (const ASunsetVehicle* V = R.Driver.Car.Get()) Out.Add({V->GetActorLocation(), ESunsetMarker::Race, R.Name, false}); }
};

// --- follow: {"target": car key, "through": [junctions], "from": metres along the way, "speed": km/h, "min", "max", "lines": spoken on the way}
class FSunsetFollow : public FSunsetObjective
{
	FSunsetTrack Track; FSunsetPathDriver Driver; float Seen = 0.f, Lost = 0.f, Min = 1400.f, Max = 12000.f; bool bSaid = false;
	ASunsetVehicle* Him() const { return Driver.Car.Get(); }
	virtual void Begin() override
	{
		const FName Key = Def.Name(TEXT("target")); const float Kmh = float(Def.Num(TEXT("speed"), 42)); Track.Set(SunsetRoadPath(M->GetWorld(), Def.Strings(TEXT("through")), false), false, Kmh / 3.6f, 4.f, 3.5f, true); if (Track.Points.Num() < 10) { Done(); return; }
		Min = float(Def.Num(TEXT("min"), 14)) * 100.f; Max = float(Def.Num(TEXT("max"), 120)) * 100.f; const float From = FMath::Max(6.f, float(Def.Num(TEXT("from")))) * 100.f; FVector Dir; FSunsetPlace P; P.Pos = FSunsetPlace::Ground(M->GetWorld(), Track.At(From, &Dir)); P.Yaw = Dir.Rotation().Yaw; P.bOk = true;
		if (USunsetTraffic* T = USunsetTraffic::Get(M)) T->ClearArea(P.Pos, 1500.f);
		ASunsetVehicle* V = M->SpawnCar(Key, &P); if (!V) { Done(); return; } PutCar(V, P.Pos, Dir); V->SetMode(ESunsetVehicleMode::Physics); V->bPlayerOwned = false; Driver.Start(V, &Track, From, 0.f); Driver.bGo = true;
		if (ASunsetMissionPerson* Man = ASunsetMissionPerson::Spawn(M->GetWorld(), TEXT("any"), P)) { Man->Board(V, 0, true); V->SetDriver(Man); Extras.Add(Man); }
		if (ASunsetMarker* A = AddMarker(P.Pos, ESunsetMarker::Enemy, 190.f)) { A->Follow(V); A->Strength = 0.5f; }
	}
	virtual void Tick(float Dt) override
	{
		ASunsetVehicle* V = Him(); if (!V) { Fail(LOCTEXT("TailGone", "Aracı kaybettin.")); return; } const float D = float(FVector::Dist2D(PlayerPos(), V->GetActorLocation())); Driver.Scale = FMath::FInterpTo(Driver.Scale, D > Max * 0.8f ? 0.5f : D > Max * 0.55f ? 0.78f : 1.f, Dt, 0.8f); Driver.Tick(Dt);	// a courier behind a red light of his own when the traffic holds the player
		if (!bSaid && Driver.Along > Track.Length() * 0.22f) { bSaid = true; M->Say(Def.Lines(TEXT("lines"))); }
		Seen = FMath::Clamp(Seen + Dt * (D < Min ? SunsetDrive::SeenNear : -SunsetDrive::SeenCool), 0.f, 1.f); Lost = D > Max ? Lost + Dt : 0.f;
		if (Seen >= 1.f) Fail(LOCTEXT("TailSeen", "Kurye seni fark etti.")); else if (Lost > SunsetDrive::LostAfter) Fail(LOCTEXT("TailGone", "Aracı kaybettin.")); else if (V->IsWrecked()) Fail(LOCTEXT("TailWreck", "Kuryenin arabası hurda. Artık hiçbir yere gitmiyor."));
		if (Driver.Remaining() < 900.f) { V->SetDriveInput(0, 0, true); if (D < Max) Done(); }
	}
	virtual FText Text() const override { return Lost > 0.f ? FText::Format(LOCTEXT("TailLosing", "Kaybediyorsun! {0}"), FMath::CeilToInt(SunsetDrive::LostAfter - Lost)) : Seen > 0.45f ? LOCTEXT("TailClose", "Çok yakınsın, biraz geride kal") : FSunsetObjective::Text(); }
	virtual void Targets(TArray<FVector>& Out) const override { if (Him()) Out.Add(Him()->GetActorLocation()); }
	virtual bool Meter(FSunsetMeter& Out) const override { Out = { LOCTEXT("Suspicion", "Şüphe"), Seen, false }; return true; }
};

// --- taxi: {"car", "fares", "script": [passenger ids]}; the passengers are in missions.json under "passengers"
class FSunsetTaxi : public FSunsetObjective
{
	enum class EPart : uint8 { Pick, Board, Ride, Pay, Off } Part = EPart::Off;
	TArray<FSunsetJson> Queue; int32 Index = -1, Fares = 3, Total = 0; TWeakObjectPtr<ASunsetMissionPerson> Guest; TWeakObjectPtr<ASunsetMarker> Mark;
	FSunsetPlace From, To; float Metres = 0.f, Par = 0.f, Ride = 0.f, Held = 0.f, Pause = 0.f, Away = 0.f; FText ToName; FName Mood; bool bMid = false; FString LastTo;

	static float RouteMetres(const UObject* W, const FVector& A, const FVector& B) { const USunsetCity* C = USunsetCity::Get(W); const TArray<FVector> R = C ? C->FindRoutePoints(A, B) : TArray<FVector>(); float D = 0; for (int32 I = 1; I < R.Num(); ++I) D += float(FVector::Dist(R[I - 1], R[I])); return FMath::Max(D, float(FVector::Dist2D(A, B))) / 100.f; }
	float Taximeter() const { return SunsetDrive::FareBase + Metres * SunsetDrive::FarePerMetre; }
	float Patience() const { return Mood == TEXT("hurry") ? Par * 1.75f : 0.f; }
	FSunsetPlace Curb(const FString& Poi) const { FSunsetPlace P = M->Place(TEXT("road:") + Poi); return P.bOk ? P : M->Place(Poi); }
	FString Some(const FSunsetJson& J, const TCHAR* K) const { TArray<FString> L = J.Strings(K); L.Remove(LastTo); return L.Num() ? L[FMath::RandRange(0, L.Num() - 1)] : FString(TEXT("diner")); }

	void NextGuest()
	{
		if (++Index >= Fares || !Queue.IsValidIndex(Index)) { M->ResultRow(LOCTEXT("Fares", "Müşteri"), FText::AsNumber(Fares)); M->ResultRow(LOCTEXT("Takings", "Hasılat"), SunsetMoney(Total)); Done(); return; }
		const FSunsetJson& G = Queue[Index]; const FString A = Some(G, TEXT("from")); LastTo = A; const FString B = Some(G, TEXT("to")); LastTo = B; From = Curb(A); To = Curb(B); const USunsetCity* City = USunsetCity::Get(M); const FSunsetPoi* Poi = City ? City->FindPoi(FName(*B)) : nullptr; ToName = Poi ? Poi->Name : FText::GetEmpty();
		Mood = G.Name(TEXT("mood")); Metres = RouteMetres(M, From.Pos, To.Pos); Par = SunsetDrive::ParExtra + Metres / SunsetDrive::ParMs; Ride = 0.f; bMid = false; Held = 0.f; Part = EPart::Pick;
		FSunsetPlace Wait = M->Place(A); Guest = ASunsetMissionPerson::Spawn(M->GetWorld(), G.Name(TEXT("look")), Wait, G.Flag(TEXT("female"))); if (Guest.IsValid()) Extras.Add(Guest.Get());
		SetMark(From.Pos);
	}
	void SetMark(const FVector& P) { if (Mark.IsValid()) { Mark->Move(P); Mark->SetOn(true); } else Mark = AddMarker(P, ESunsetMarker::Target, 480.f); }
	bool Arrived(const FVector& P, float Dt)
	{
		const ASunsetVehicle* V = NeedCar(); const bool b = V && InNeedCar() && FVector::DistSquared2D(V->GetActorLocation(), P) < FMath::Square(620.f) && FMath::Abs(V->GetSpeedKmh()) < 7.f; Held = b ? Held + Dt : 0.f; return Held > 0.3f;
	}
	void Pay()
	{
		const FSunsetJson& G = Queue[Index]; const float Comfort = M->GetComfort(); float Tip = 0.f; const TCHAR* Say = TEXT("good");
		if (Mood == TEXT("hurry")) { if (Ride <= Par) Tip = Taximeter() * SunsetDrive::HurryBonus; else Say = TEXT("bad"); } else if (Mood == TEXT("smooth")) { Tip = SunsetDrive::SmoothTip * FMath::Max(0.f, Comfort - 0.35f) / 0.65f; if (Comfort < 0.55f) Say = TEXT("bad"); } else { Tip = SunsetDrive::CalmTip * Comfort; if (Comfort < 0.4f) Say = TEXT("bad"); }
		const int32 Sum = FMath::RoundToInt(Taximeter() + Tip); Total += Sum; M->Say(G.Lines(Say), true); M->Earn(Sum, FText::Format(LOCTEXT("FarePaid", "Ücret {0}, bahşiş {1}"), SunsetMoney(FMath::RoundToInt(Taximeter())), SunsetMoney(FMath::RoundToInt(Tip))));
		if (USunsetProfile* P = USunsetProfile::Get(M)) P->AddStat(TEXT("taxi_fares"), 1); M->KeepProgress(Index + 1);
	}
	void DropOff(bool bPaid)
	{
		M->SetComfort(FText::GetEmpty()); if (Mark.IsValid()) Mark->SetOn(false); if (bPaid) Pay(); else M->Say(Queue[Index].Lines(TEXT("bad")), true);
		if (Guest.IsValid()) { Guest->Leave(); const FVector G = Guest->GetActorLocation(); const FVector Out = (G - NeedCar()->GetActorLocation()).GetSafeNormal2D(); Guest->WalkTo(G + Out * 900.f); Guest->SetLifeSpan(14.f); } Part = EPart::Pay; Pause = 2.6f;
	}
	virtual void Begin() override
	{
		TArray<FSunsetJson> Pool = M->GetData().List(TEXT("passengers")); const TArray<FString> Script = Def.Strings(TEXT("script")); Fares = int32(Def.Num(TEXT("fares"), 3));
		for (const FString& S : Script) if (const FSunsetJson* P = Pool.FindByPredicate([&](const FSunsetJson& J) { return J.Str(TEXT("id")) == S; })) Queue.Add(*P);
		Pool.RemoveAll([](const FSunsetJson& J) { return J.Flag(TEXT("story")); }); while (Queue.Num() < Fares && Pool.Num()) { const int32 I = FMath::RandRange(0, Pool.Num() - 1); Queue.Add(Pool[I]); Pool.RemoveAt(I); }
		if (M->GetProgress() > 0) { Index = M->GetProgress() - 1; Total = M->GetEarned(); }	// a second try goes on with the next guest
		NextGuest();
	}
	virtual void Tick(float Dt) override
	{
		ASunsetVehicle* V = NeedCar(); if (!V) { Fail(LOCTEXT("NoTaxi", "Taksi gitti.")); return; } Away = InNeedCar() ? 0.f : Away + Dt; if (Away > 90.f) { Fail(LOCTEXT("LeftTaxi", "Taksiyi bıraktın.")); return; }
		switch (Part)
		{
		case EPart::Pick: if (Arrived(From.Pos, Dt)) { Part = EPart::Board; if (Mark.IsValid()) Mark->SetOn(false); if (Guest.IsValid()) Guest->Board(V, 3); } break;
		case EPart::Board: if (!Guest.IsValid() || Guest->IsSeated()) { Part = EPart::Ride; Held = 0.f; M->Say(Queue[Index].Lines(TEXT("start")), true); SetMark(To.Pos); M->SetComfort(Mood == TEXT("smooth") ? LOCTEXT("Comfort", "Konfor") : LOCTEXT("Mood", "Keyif"), Mood == TEXT("smooth") ? 1.f : 0.6f); } break;
		case EPart::Ride:
			Ride += Dt; if (!bMid && Ride > Par * 0.4f && !M->IsTalking()) { bMid = true; M->Say(Queue[Index].Lines(TEXT("mid"))); }
			if (Arrived(To.Pos, Dt)) DropOff(true); else if (Patience() > 0.f && Ride > Patience()) DropOff(false); break;
		case EPart::Pay: if ((Pause -= Dt) <= 0.f && !M->IsTalking()) NextGuest(); break;
		default: break;
		}
	}
	virtual void End() override { M->SetComfort(FText::GetEmpty()); FSunsetObjective::End(); }
	virtual FText Text() const override
	{
		if (!InNeedCar()) return LOCTEXT("BackTaxi", "Taksiye dön"); switch (Part) { case EPart::Pick: return LOCTEXT("PickUp", "Müşteriyi al"); case EPart::Board: return LOCTEXT("Boarding", "Bekle, müşteri biniyor"); case EPart::Ride: return FText::Format(Mood == TEXT("hurry") ? LOCTEXT("RideFast", "{0}: acele et") : Mood == TEXT("smooth") ? LOCTEXT("RideSmooth", "{0}: sarsmadan sür") : LOCTEXT("RideTo", "{0}: müşteriyi götür"), ToName); default: return FText(); }
	}
	virtual void Targets(TArray<FVector>& Out) const override { if (!InNeedCar() && NeedCar()) Out.Add(NeedCar()->GetActorLocation()); else if (Part == EPart::Pick) Out.Add(From.Pos); else if (Part == EPart::Ride) Out.Add(To.Pos); }
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const override
	{
		Out.Add({LOCTEXT("Guest", "Müşteri"), FText::FromString(FString::Printf(TEXT("%d / %d"), FMath::Min(Index + 1, Fares), Fares))}); if (Part == EPart::Ride) Out.Add({LOCTEXT("TaxiMeter", "Taksimetre"), SunsetMoney(FMath::RoundToInt(FMath::Min(Taximeter(), SunsetDrive::FareBase + Ride / FMath::Max(1.f, Par) * Metres * SunsetDrive::FarePerMetre)))});
		if (Part == EPart::Ride && Patience() > 0.f) Out.Add({LOCTEXT("Patience", "Sabrı"), SunsetClock(Patience() - Ride)}); Out.Add({LOCTEXT("Takings", "Hasılat"), SunsetMoney(Total)});
	}
};

TSharedPtr<FSunsetObjective> MakeSunsetTaxi() { return MakeShared<FSunsetTaxi>(); }
TSharedPtr<FSunsetObjective> MakeSunsetRace() { return MakeShared<FSunsetRace>(); }
TSharedPtr<FSunsetObjective> MakeSunsetFollow() { return MakeShared<FSunsetFollow>(); }

#undef LOCTEXT_NAMESPACE
