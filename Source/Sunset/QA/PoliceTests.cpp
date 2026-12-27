#include "QA/PoliceTests.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetPolice.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/WorldSettings.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "Sunset.h"
#include "UI/SunsetHUD.h"
#include "Vehicles/SunsetVehicle.h"
#include "Vehicles/SunsetVehicleManager.h"
#include "World/SunsetSky.h"

// ------------------------------------------------------------------ help
USunsetWanted* USunsetPoliceTest::W() const { return USunsetWanted::Get(this); }
USunsetPolice* USunsetPoliceTest::F() const { return USunsetPolice::Get(this); }
USunsetTraffic* USunsetPoliceTest::T() const { return USunsetTraffic::Get(this); }
USunsetCrowd* USunsetPoliceTest::C() const { return USunsetCrowd::Get(this); }
TArray<FVector> USunsetPoliceTest::Loop() { return { FVector(-150, -180, 0), FVector(150, -165, 0), FVector(190, 40, 0), FVector(150, 230, 0), FVector(-150, 235, 0), FVector(-190, 40, 0) }; }
void USunsetPoliceTest::Hour(float H) { if (USunsetSky* S = USunsetSky::Get(this)) { S->SetHour(H); S->bPaused = true; } }

void USunsetPoliceTest::Begin()
{
	USunsetProfile* P = USunsetProfile::Get(this); P->Slot = TEXT("SunsetPoliceTest"); P->NewGame(); P->AddMoney(1000 - P->GetMoney()); Hour(14);
	USunsetEvents* E = USunsetEvents::Get(this); E->OnPlayerBusted.AddWeakLambda(this, [this] { ++Busted; }); E->OnPlayerRespawned.AddWeakLambda(this, [this] { ++Back; });
	E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime K, const FVector& Place, APawn* By, AActor*) { const ASunsetPerson* P = Cast<ASunsetPerson>(By); if (By == Me()) ++Crimes; if (P && P->IsPolice() && (K == ESunsetCrime::HitPedestrian || K == ESunsetCrime::KilledPedestrian)) { ++PoliceHits; PoliceKills += K == ESunsetCrime::KilledPedestrian; UE_LOG(LogSunset, Display, TEXT("[test] police car hit somebody at %s, dead %d"), *Place.ToCompactString(), K == ESunsetCrime::KilledPedestrian); } });
}

void USunsetPoliceTest::Report(ESunsetCrime K, AActor* Victim) { USunsetEvents::Get(this)->ReportCrime(K, Me()->GetActorLocation(), Me(), Victim); }
void USunsetPoliceTest::Empty() { for (USunsetTraffic* X : { T() }) { X->Density = X->ParkedDensity = 0; X->ClearArea(FVector::ZeroVector, 200000); } C()->Density = 0; C()->ClearArea(FVector::ZeroVector, 200000); F()->RemoveAll(); }

ASunsetVehicle* USunsetPoliceTest::Ride(FName Model, const FVector& Near, float Kmh)
{
	Me()->ExitVehicle(true); if (Car.IsValid()) Car->Destroy(); const USunsetCity* City = USunsetCity::Get(this); float S = 0; const int32 L = City->NearestLane(Near, S); if (L == INDEX_NONE) return nullptr; FVector D; const FVector P = City->Lanes[L].At(FMath::Clamp(S, 300.f, FMath::Max(300.f, City->Lanes[L].Length - 300)), &D);
	Me()->PlaceAt(P + FVector(0, 0, 20) + FVector(-D.Y, D.X, 0) * 260, float(D.Rotation().Yaw)); ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), Model, FTransform(D.Rotation(), P), ESunsetVehicleMode::Kinematic); if (!V) return nullptr; V->bPlayerOwned = true; V->bKeep = true;
	if (Kmh > 0) V->MoveKinematic(P, D.Rotation(), D * Kmh / 0.036f, 0, false); V->SetMode(ESunsetVehicleMode::Physics); Me()->EnterVehicle(V, true); Car = V; return V;
}

void USunsetPoliceTest::DriveRound(const TArray<FVector>& Places, float TopKmh, float Lateral)
{
	const ASunsetVehicle* V = Me()->GetVehicle(); if (!V) return; Round = Places; const FVector From = V->GetActorLocation(), Dir = V->GetActorForwardVector(); float Best = -1e9f;
	for (int32 I = 0; I < Places.Num(); ++I) { const FVector To = Places[I] * 100 - From; const float S = float(To.GetSafeNormal2D() | Dir) * 20000 - float(To.Size2D()); if (S > Best && To.Size2D() > 6000) { Best = S; NextPlace = I; } }
	Pilot.Reset(); Course = FSunsetPoliceOrder(); Course.Top = TopKmh / 0.036f; Course.Lateral = Lateral * 100; Course.DirectWithin = 0; bDrive = true; DriveStuck = 0; DriveAnchor = From; Driven = 0;
}

void USunsetPoliceTest::Tell()
{
	const AActor* A = Me()->GetVehicle() ? static_cast<const AActor*>(Me()->GetVehicle()) : Me(); const FVector P = A->GetActorLocation(); FString S;
	for (const FSunsetPoliceCar& U : F()->GetCars()) if (U.Car.IsValid()) S += FString::Printf(TEXT(" [%d t%d r%d %.0fm %.0fkmh%s%s s%.0f]"), U.Id, int32(U.Task), int32(U.Role), FVector::Dist2D(U.Car->GetActorLocation(), P) / 100, U.Car->GetSpeedKmh(), U.Drive.IsDirect() ? TEXT(" direct") : TEXT(""), U.Drive.HasArrived() ? TEXT(" there") : TEXT(""), U.Drive.GetStuck());
	for (const FSunsetOfficer& O : F()->GetOfficers()) if (O.Who.IsValid() && O.Task != ESunsetOfficerTask::Seated) S += FString::Printf(TEXT(" (t%d s%d%s %.0fm)"), int32(O.Task), int32(O.Who->GetState()), C()->GetPeople().Contains(O.Who.Get()) ? TEXT("") : TEXT(" UNKNOWN"), FVector::Dist2D(O.Who->GetFeet(), P) / 100);
	UE_LOG(LogSunset, Display, TEXT("[test] %s%d stars, me %.0f km/h at %.0f %.0f, health %.2f car %.2f, seen %d, search %.2f, hold %.2f%s"), GetWorld()->IsPaused() ? TEXT("PAUSED ") : TEXT(""), W()->GetStars(), A->GetVelocity().Size2D() * 0.036, P.X / 100, P.Y / 100, Me()->GetHealth01(), Me()->GetVehicle() ? Me()->GetVehicle()->GetHealth01() : 0.f, W()->IsSeen(), W()->GetSearch01(), W()->GetArrest01(), *S);
}

void USunsetPoliceTest::Watch(float Dt)
{
	if (const bool bPause = GetWorld()->IsPaused(); bPause != bWasPaused) { bWasPaused = bPause; const ASunsetHUD* H = ASunsetHUD::Get(this); const AWorldSettings* Ws = GetWorld()->GetWorldSettings(); UE_LOG(LogSunset, Display, TEXT("[test] FAIL? the game is %s: menu open %d, pauser %s, step %d, frame %llu"), bPause ? TEXT("PAUSED") : TEXT("running again"), H && H->IsMenuOpen(), *GetNameSafe(Ws ? Ws->GetPauserPlayerState() : nullptr), At, GFrameCounter); }
	if (F()->GetCars().Num() + F()->GetOfficers().Num() > 0) { ++Frames; Ms += F()->LastMs; MsMax = FMath::Max(MsMax, double(F()->LastMs)); } MostCars = FMath::Max(MostCars, F()->NumVehicles()); MostOfficers = FMath::Max(MostOfficers, F()->GetOfficers().Num());
	if (W()->GetStars() > 0 && TellEvery > 0 && (TellIn -= Dt) <= 0) { TellIn = TellEvery; Tell(); } if (F()->LastMs > 5) UE_LOG(LogSunset, Display, TEXT("[test] spike %.1f ms, cars made %d, officers %d"), F()->LastMs, F()->Spawned, F()->GetOfficers().Num());
	ASunsetVehicle* V = Me()->GetVehicle(); if (!bDrive || !V || Me()->IsArrested()) return; Course.At = Round[NextPlace] * 100; if (FVector::DistSquared2D(Course.At, V->GetActorLocation()) < 3000.f * 3000.f) NextPlace = (NextPlace + 1) % Round.Num();
	if (FVector::DistSquared2D(V->GetActorLocation(), DriveAnchor) > 600 * 600) { DriveAnchor = V->GetActorLocation(); DriveStuck = 0; } else DriveStuck += Dt; Driven += FMath::Abs(V->GetSpeedKmh()) / 3.6f * Dt;
	float Gas = 0, Wheel = 0; bool bHand = false; Pilot.Think(Dt, *V, Course, Gas, Wheel, bHand); Keys(FVector2D(Wheel, Gas));
}

// ------------------------------------------------------------------ what counts
void USunsetTest_PoliceCrime::Begin()
{
	Super::Begin(); const FVector Here = Spot(-70, 100); static float Told;
	auto Fresh = [this, Here] { Do([this, Here] { W()->Clear(); F()->RemoveAll(); Empty(); if (Who.IsValid()) C()->Retire(Who.Get()); if (Other.IsValid()) C()->Retire(Other.Get()); Who = Other = nullptr; const USunsetCity* City = USunsetCity::Get(this); int32 N = City->NearestWalkNode(Here); Go(City->WalkNodes[N].Pos + FVector(0, 0, 10), 0); }); Wait(1.f); };
	auto Witness = [this](float M) { Do([this, M] { APawn* P = C()->SpawnActorPerson(TEXT("Town_03"), FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(M * 100, 0, 0))); Who = Cast<ASunsetPerson>(P); if (Who.IsValid()) Who->SetScripted(false); }); Wait(0.3f); };

	Fresh(); Do([this] { Report(ESunsetCrime::KilledPedestrian); Report(ESunsetCrime::VehicleTheft); }); Wait(12.f); Do([this] { Check(W()->GetStars() == 0 && !W()->IsBeingReported(), TEXT("a crime that nobody saw gives no star")); });
	Do([this] { APawn* Else = C()->SpawnActorPerson(TEXT("Town_02"), FTransform(Me()->GetFeet() + FVector(600, 600, 0))); Other = Cast<ASunsetPerson>(Else); USunsetEvents::Get(this)->ReportCrime(ESunsetCrime::KilledPolice, Me()->GetActorLocation(), Else, nullptr); }); Wait(0.5f); Do([this] { Check(W()->GetStars() == 0, TEXT("what others do is not his fault")); });

	Fresh(); Witness(14); Do([this] { Told = 0; Report(ESunsetCrime::KilledPedestrian); Check(W()->GetStars() == 0 && W()->IsBeingReported(), TEXT("a witness starts to call, no star yet")); });
	Plan.Add([this](float S, float) { if (W()->GetStars() == 0 && S < 14) return false; Check(W()->GetStars() == 2 && S > 5 && S < 11, FString::Printf(TEXT("the call is through after %.1f s: %d stars"), S, W()->GetStars())); return true; });
	Fresh(); Witness(14); Do([this] { Report(ESunsetCrime::KilledPedestrian); }); Wait(2.f); Do([this] { if (Who.IsValid()) Who->Knock(FVector(200, 0, 100), true); }); Wait(11.f); Do([this] { Check(W()->GetStars() == 0, TEXT("a silenced witness tells nobody")); });
	Fresh(); Witness(14); Do([this] { Report(ESunsetCrime::KilledPedestrian); }); Wait(2.f); Do([this] { Go(Spot(-70, -175), 0); }); Wait(11.f); Do([this] { Check(W()->GetStars() == 0, TEXT("gone far away before the call: no star")); });

	Fresh(); Do([this] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(1500, 0, 0))); }); Wait(0.4f); Do([this] { Report(ESunsetCrime::HitVehicle); Check(W()->GetStars() == 0, TEXT("a bump without speed is nobody's business")); Report(ESunsetCrime::Assault); Check(W()->GetStars() == 1 && W()->IsSeen(), FString::Printf(TEXT("an assault in front of a policeman: %d star at once"), W()->GetStars())); });
	Wait(2.f); Do([this] { const FSunsetOfficer* O = F()->GetOfficers().Num() ? &F()->GetOfficers()[0] : nullptr; Check(O && O->Task == ESunsetOfficerTask::Hunt, TEXT("he comes after him")); });
	Do([this] { Report(ESunsetCrime::AssaultedPolice); Note(TEXT("stars after hitting an officer"), W()->GetStars()); Check(W()->GetStars() >= 2, TEXT("hitting an officer: two stars")); Report(ESunsetCrime::KilledPolice); Check(W()->GetStars() >= 4, FString::Printf(TEXT("killing one: %d stars"), W()->GetStars())); Report(ESunsetCrime::KilledPolice); Check(W()->GetStars() == 5, FString::Printf(TEXT("and another: %d stars"), W()->GetStars())); });
	Fresh(); Do([this] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(1500, 0, 0))); }); Wait(0.4f); Do([this] { int32 N = 0; Report(ESunsetCrime::PropertyDamage); const int32 One = W()->GetStars(); for (N = 1; N < 12 && W()->GetStars() == 0; ++N) Report(ESunsetCrime::PropertyDamage); Check(One == 0 && W()->GetStars() == 1 && N >= 3, FString::Printf(TEXT("broken things add up: a star after %d"), N)); });
	Fresh(); Do([this] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 0, 0), Me()->GetFeet() + FVector(3000, 0, 0))); }); Wait(0.4f); Do([this] { Report(ESunsetCrime::Assault); Check(W()->GetStars() == 0, TEXT("a policeman 30 m away who looks elsewhere sees nothing")); });
	Do([this] { W()->SetEnabled(false); Report(ESunsetCrime::KilledPolice); Check(W()->GetStars() == 0, TEXT("switched off: nothing counts")); W()->SetEnabled(true); W()->SetStars(3); Check(W()->GetStars() == 3 && W()->GetSearch01() > 0.99f, TEXT("missions can set the stars")); W()->Clear(); Check(W()->GetStars() == 0 && W()->GetSearch01() == 0, TEXT("and clear them")); });
}

// ------------------------------------------------------------------ the search
void USunsetTest_PoliceSearch::Begin()
{
	Super::Begin(); Do([this] { Empty(); if (F()->CanDrive()) Check(false, TEXT("run this test on TestMap")); });
	for (const int32 S : { 1, 3, 5 })
	{
		Do([this, S] { W()->SetStars(S); }); Wait(1.f); Do([this] { Check(W()->IsSeen() && W()->GetSearch01() > 0.99f, TEXT("they know where he is at first")); });
		Plan.Add([this, S](float X, float) { const float Want = FSunsetPoliceRules::Get().At(S).Search + 0.6f; if (W()->GetStars() > 0 && X < 80) return false; Check(FMath::Abs(X - Want) < 1.5f, FString::Printf(TEXT("%d stars: unseen for %.1f s until they give up (rule %.0f s)"), S, X + 1, Want + 1)); return true; });
	}
	Do([this] { W()->SetStars(3); }); Wait(3.f); Do([this] { ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), TEXT("pico"), FTransform(Me()->GetFeet() + FVector(300, 0, 0)), ESunsetVehicleMode::Parked); V->bPlayerOwned = true; Me()->EnterVehicle(V, true); Check(W()->IsDisguised(), TEXT("another car, unseen: harder to recognise")); });
	Plan.Add([this](float X, float) { if (W()->GetStars() > 0 && X < 60) return false; Check(X < 24, FString::Printf(TEXT("then they give up after %.1f s more instead of 31"), X)); return true; });
}

// ------------------------------------------------------------------ caught
void USunsetTest_PoliceArrest::Begin()
{
	Super::Begin(); const FVector Here = Spot(-60, 150);
	Do([this, Here] { Empty(); const USunsetCity* City = USunsetCity::Get(this); Go(City->WalkNodes[City->NearestWalkNode(Here)].Pos + FVector(0, 0, 10), 90); }); Wait(1.f); Do([this] { W()->SetStars(1); });
	Until(20, TEXT("a car is on its way"), [this] { return F()->NumOnDuty() == 1; }); Do([this] { const auto& U = F()->GetCars()[0]; Note(TEXT("spawned at m"), FVector::Dist2D(U.Car->GetActorLocation(), Me()->GetActorLocation()) / 100); Check(!T()->GetObserver().CanSee(GetWorld(), U.Car->GetActorLocation(), 200) || U.Age > 0.5f, TEXT("it appears out of sight")); });
	Until(60, TEXT("an officer gets out"), [this] { for (const FSunsetOfficer& O : F()->GetOfficers()) if (O.Task == ESunsetOfficerTask::Hunt) return true; return false; });
	Until(25, TEXT("standing still leads to the arrest"), [this] { return Busted == 1; }); Do([this] { Check(Me()->IsArrested() && W()->GetStars() == 0, TEXT("hands up, the stars are gone")); }); Wait(1.2f); Do([this] { Mark = Me()->GetActorLocation(); Keys(FVector2D(0, 1)); }); Wait(0.8f); Do([this] { Check(FVector::Dist2D(Mark, Me()->GetActorLocation()) < 30, TEXT("he cannot walk away")); Keys(FVector2D::ZeroVector); });
	Until(8, TEXT("free again in front of the station"), [this] { return Back == 1; }); Wait(0.5f);
	Do([this] { const USunsetCity* City = USunsetCity::Get(this); const float D = float(FVector::Dist2D(Me()->GetActorLocation(), City->NearestPoi(TEXT("police"), Me()->GetActorLocation())->Transform.GetLocation())); const int32 M = USunsetProfile::Get(this)->GetMoney(); Check(D < 300, FString::Printf(TEXT("he stands %.1f m from the station's door"), D / 100)); Check(M == 940, FString::Printf(TEXT("the fine is paid: $%d of $1000 left"), M)); Check(!Me()->IsArrested() && F()->NumOnDuty() == 0 && F()->NumVehicles() == 0, TEXT("free, no police left")); Check(USunsetProfile::Get(this)->Data->Stats.FindRef(TEXT("busted")) == 1, TEXT("counted in the statistics")); });

	Do([this, Here] { Ride(TEXT("meridian"), Here); }); Wait(1.f); Do([this] { W()->SetStars(2); }); Until(100, TEXT("arrested in the standing car"), [this] { return Busted == 2; }); Do([this] { Check(!Me()->IsDriving(), TEXT("pulled out of the car")); }); Until(8, TEXT("released again"), [this] { return Back == 2; }); Do([this] { Check(USunsetProfile::Get(this)->GetMoney() == 790, FString::Printf(TEXT("two stars cost $150 ($%d left)"), USunsetProfile::Get(this)->GetMoney())); });

	Do([this, Here] { Ride(TEXT("meridian"), Here); }); Wait(1.f); Do([this] { const float H = W()->GetHeat(); W()->AddHeat(10, Me()->GetActorLocation(), true); Check(H < 10 && W()->GetStars() == 1, TEXT("a traffic matter")); });
	Until(100, TEXT("the officer writes a ticket"), [this] { return W()->GetStars() == 0; }); Do([this] { Check(Busted == 2 && Me()->IsDriving() && USunsetProfile::Get(this)->GetMoney() == 730, FString::Printf(TEXT("no arrest, $%d left"), USunsetProfile::Get(this)->GetMoney())); Note(TEXT("police ms average"), Ms / FMath::Max(1, Frames)); });
}

// ------------------------------------------------------------------ on foot
void USunsetTest_PoliceFoot::Begin()
{
	Super::Begin(); const FVector Here = Spot(-20, -178); auto Fresh = [this, Here] { Do([this, Here] { W()->Clear(); Empty(); Me()->Revive(); const USunsetCity* City = USunsetCity::Get(this); Go(City->WalkNodes[City->NearestWalkNode(Here)].Pos + FVector(0, 0, 10), 0); Hands()->SetControlRotation(FRotator(-6, 0, 0)); }); Wait(1.f); };
	auto Officer = [this](float M) { Do([this, M] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(M * 100, 0, 0))); }); Wait(0.3f); };
	// he comes, and the player leaves in time
	Fresh(); Officer(12); Do([this] { W()->AddHeat(11, Me()->GetActorLocation(), true); }); Until(12, TEXT("the officer has his hands on him"), [this] { return W()->GetArrest01() > 0.35f; }); Do([this] { Hands()->SetControlRotation(FRotator(-6, 180, 0)); Press("sprint"); Keys(FVector2D(0, 1)); });
	Plan.Add([this](float S, float) { Press("sprint"); if (S > 1.2f && W()->GetArrest01() > 0) Best = FMath::Max(Best, W()->GetArrest01()); if (S < 6) return false; Keys(FVector2D::ZeroVector); Press("sprint", false); Check(Busted == 0 && Best < 0.2f, FString::Printf(TEXT("running away in time breaks the arrest (%.0f m away after 6 s)"), Who.IsValid() ? FVector::Dist2D(Who->GetFeet(), Me()->GetFeet()) / 100 : -1)); return true; });
	// a fight
	Fresh(); Officer(3); Do([this] { W()->AddHeat(11, Me()->GetActorLocation(), true); }); Wait(0.8f);
	Plan.Add([this](float S, float) { const bool bDown = Who.IsValid() && (Who->GetState() == ESunsetPersonState::Ragdoll || Who->IsDead()); if (!bDown && S < 14 && Busted == 0) { if (Who.IsValid()) Hands()->SetControlRotation(FRotator(-6, (Who->GetFeet() - Me()->GetFeet()).Rotation().Yaw, 0)); if (FMath::Fmod(S, 0.5f) < 0.25f) Press("attack"); return false; } Note(TEXT("health after the fight"), Me()->GetHealth01()); Check(bDown, FString::Printf(TEXT("an officer can be knocked out (%.1f s)"), S)); Check(W()->GetStars() >= 3, FString::Printf(TEXT("and that makes it much worse: %d stars"), W()->GetStars())); return true; });
	// the taser
	Fresh(); Officer(6); Do([this] { W()->SetStars(4); Kept[0] = F()->TaserHits; Hands()->SetControlRotation(FRotator(-6, 180, 0)); Keys(FVector2D(0, 1)); }); Until(30, TEXT("he runs and gets the taser"), [this] { return F()->TaserHits > Kept[0]; }); Do([this] { Keys(FVector2D::ZeroVector); }); Do([this] { Check(Me()->IsTumbling(), TEXT("he falls")); Check(Me()->GetHealth01() > 0.8f, FString::Printf(TEXT("without much harm (%.2f)"), Me()->GetHealth01())); });
	Until(20, TEXT("stunned: arrested"), [this] { return Busted == 1; }); Wait(5.f);
	// on a roof, out of their reach
	Fresh(); Do([this] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(600, 0, 0))); Block(Me()->GetFeet() + FVector(0, 0, 110), FVector(220, 220, 220)); Me()->PlaceAt(Me()->GetFeet() + FVector(0, 0, 230), 0); }); Wait(0.6f); Do([this] { W()->SetStars(1); }); Until(45, TEXT("out of reach on a roof: arrested all the same"), [this] { return Busted == 2; });
}

// ------------------------------------------------------------------ in cars
void USunsetTest_PoliceChase::Watch(float Dt)
{
	Super::Watch(Dt); if (!bDrive || W()->GetStars() == 0) return; float D = 1e9f; for (const FSunsetPoliceCar& U : F()->GetCars()) if (U.Task == ESunsetUnitTask::Chase && U.Car.IsValid() && Me()->GetVehicle()) D = FMath::Min(D, float(FVector::Dist2D(U.Car->GetActorLocation(), Me()->GetVehicle()->GetActorLocation()))); if (D > 1e8f) return; ++N; Gap += D / 100; Seen += W()->IsSeen(); Nearest = FMath::Min(Nearest, D / 100);
}

void USunsetTest_PoliceChase::Begin()
{
	Super::Begin(); auto Start = [this](int32 S, float Top, float Lat) { Do([this, S, Top, Lat] { W()->Clear(); F()->RemoveAll(); Me()->Revive(); Ride(TEXT("meridian"), Spot(-150, -180), 30); DriveRound(Loop(), Top, Lat); N = 0; Gap = Seen = 0; Nearest = 1e9f; W()->SetStars(S); }); };
	auto Sum = [this](const TCHAR* What) { Note(FString::Printf(TEXT("%s: mean gap m"), What), Gap / FMath::Max(1, N)); Note(FString::Printf(TEXT("%s: nearest m"), What), Nearest); Note(FString::Printf(TEXT("%s: share seen"), What), Seen / FMath::Max(1, N)); if (const ASunsetVehicle* V = Me()->GetVehicle()) Note(FString::Printf(TEXT("%s: car health"), What), V->GetHealth01()); };
	Do([this] { T()->Density = 0.5f; C()->Density = 0.4f; }); Start(1, 125, 7.5f);
	Plan.Add([this, Sum](float S, float) { if (W()->GetStars() > 0 && S < 140 && Busted == 0 && !Me()->IsDead()) return false; Sum(TEXT("one star")); Check(W()->GetStars() == 0 && Busted == 0 && !Me()->IsDead(), FString::Printf(TEXT("a fast driver loses one star after %.0f s and %.0f m (%.0f km/h on average)"), S, Driven, Driven / FMath::Max(1.f, S) * 3.6f)); return true; });
	for (const int32 Lv : { 2, 3 })		// only noted: the scripted driver is not as clever as a person
	{
		Do([this] { W()->Clear(); F()->RemoveAll(); Me()->Revive(); }); Do([this, Lv] { Ride(TEXT("strix"), Spot(-150, -180), 30); DriveRound(Loop(), 165, 9.5f); N = 0; Gap = Seen = 0; Nearest = 1e9f; W()->SetStars(Lv); });
		Plan.Add([this, Lv](float S, float) { if (S < 110 && W()->GetStars() > 0 && Busted == 0 && Me()->IsDriving() && !Me()->IsDead()) return false; Note(FString::Printf(TEXT("%d stars, sports car"), Lv), FString::Printf(TEXT("%.0f s, %.0f km/h on average, %s, mean gap %.0f m, seen %.2f"), S, Driven / FMath::Max(1.f, S) * 3.6f, Busted ? TEXT("busted") : W()->GetStars() == 0 ? TEXT("escaped") : TEXT("still hunted"), Gap / FMath::Max(1, N), Seen / FMath::Max(1, N))); return true; }); Wait(5.f); Do([this] { Busted = 0; });
	}
	Start(4, 125, 7.5f); Plan.Add([this, Sum](float S, float) { if (S < 100 && W()->GetStars() > 0 && Busted == 0 && Me()->IsDriving() && !Me()->IsDead()) return false; Sum(TEXT("four stars")); Check(N > 200 && (W()->GetStars() == 4 || Busted > 0 || Me()->IsDead()), FString::Printf(TEXT("the same driving does not shake off four stars (%.0f s, %.0f m, %d stars, busted %d, health of the car %.2f)"), S, Driven, W()->GetStars(), Busted, Me()->GetVehicle() ? Me()->GetVehicle()->GetHealth01() : 0.f)); return true; });
	Do([this] { Note(TEXT("nudges"), F()->Nudges); Note(TEXT("roadblocks"), F()->Blocks); Note(TEXT("spawned"), F()->Spawned); Note(TEXT("recycled"), F()->Recycled); Note(TEXT("police ms average"), Ms / FMath::Max(1, Frames)); Note(TEXT("police ms worst"), MsMax); Note(TEXT("people hit by police cars"), PoliceHits); });
}

void USunsetTest_PoliceDrive::Begin()
{
	Super::Begin(); FSunsetPoliceDriver::bTell = true; Do([this] { Go(Spot(0, 50), 0); }); Wait(3.f);
	Do([this] { const TArray<FVector> L = Loop(); const USunsetCity* City = USunsetCity::Get(this); for (int32 I = 0; I < 6; ++I) { float S = 0; const int32 Lane = City->NearestLane(L[I] * 100, S); FVector D; const FVector P = City->Lanes[Lane].At(S, &D); FRun R; R.V = ASunsetVehicle::Spawn(GetWorld(), TEXT("police"), FTransform(D.Rotation(), P), ESunsetVehicleMode::Physics); R.V->bKeep = true; R.V->SetSiren(true); R.Goal = (I + 2 + I % 3) % 6; R.Last = P; Runs.Add(R); } });
	Plan.Add([this](float S, float Dt)
	{
		const TArray<FVector> L = Loop(); for (FRun& R : Runs) { ASunsetVehicle* V = R.V.Get(); if (!V) continue; FSunsetPoliceOrder O; O.At = L[R.Goal] * 100; O.Top = 140 / 0.036f; O.Lateral = 800; R.D.Tick(Dt, *V, O); R.Way += float(FVector::Dist2D(R.Last, V->GetActorLocation())); R.Last = V->GetActorLocation(); R.Slow += FMath::Abs(V->GetSpeedKmh()) < 8 ? Dt : 0; if (FVector::DistSquared2D(O.At, V->GetActorLocation()) < 2000 * 2000) { ++R.Done; R.Goal = (R.Goal + 1 + (R.Done * 2 + 1) % 4) % 6; } }
		if (S < 150) return false; float Way = 0, Slow = 0; int32 Backs = 0, Done = 0; for (FRun& R : Runs) { Way += R.Way / 100; Slow += R.Slow; Backs += R.D.GetBacks(); Done += R.Done; if (R.V.IsValid()) { Note(FString::Printf(TEXT("car %d"), int32(&R - Runs.GetData())), FString::Printf(TEXT("%.0f m, slow %.0f s, %d backs, %d goals, health %.2f"), R.Way / 100, R.Slow, R.D.GetBacks(), R.Done, R.V->GetHealth01())); R.V->Destroy(); } }
		FSunsetPoliceDriver::bTell = false; const float Kmh = Way / (S * Runs.Num()) * 3.6f; Note(TEXT("backs"), Backs); Note(TEXT("share standing"), Slow / (S * Runs.Num())); Check(Kmh > 38, FString::Printf(TEXT("across the town at %.0f km/h on average, %d goals reached"), Kmh, Done)); return true;
	});
}

void USunsetTest_PoliceLong::Watch(float Dt)
{
	Super::Watch(Dt); if (!bOn) return; const ASunsetVehicle* V = Me()->GetVehicle();
	if (W()->GetStars() == 0 && !W()->IsBusted() && !Me()->IsDead() && !Me()->IsArrested()) { ++Again; if (Busted == 0 || V) ++Lost; if (!V || V->GetHealth01() < 0.25f || V->IsWrecked()) { Ride(TEXT("meridian"), Spot(-150, -180), 30); DriveRound(Loop(), 62, 5.5f); } W()->SetStars(3); return; }
	if (V && V->GetHealth01() < 0.3f) const_cast<ASunsetVehicle*>(V)->Repair(); if (Me()->GetHealth01() < 0.5f) Me()->Heal(100); if (V && DriveStuck > 25) { Ride(TEXT("meridian"), Me()->GetActorLocation() + FVector(6000, 0, 0), 30); DriveRound(Loop(), 62, 5.5f); ++Resets; }
	float D = 1e9f; for (const FSunsetPoliceCar& U : F()->GetCars())
	{
		const ASunsetVehicle* X = U.Car.Get(); if (!X || U.Task != ESunsetUnitTask::Chase) continue; if (V) D = FMath::Min(D, float(FVector::Dist2D(X->GetActorLocation(), V->GetActorLocation()))); WorstStuck = FMath::Max(WorstStuck, U.Drive.GetStuck()); int32 Close = 0; for (const FSunsetPoliceCar& Y : F()->GetCars()) Close += &Y != &U && Y.Car.IsValid() && Y.Task == ESunsetUnitTask::Chase && FVector::DistSquared2D(Y.Car->GetActorLocation(), X->GetActorLocation()) < 620 * 620 && FMath::Abs(Y.Car->GetSpeedKmh()) < 4;
		float& P = Pile.FindOrAdd(U.Id); const float Was = P; P = Close >= 1 && FMath::Abs(X->GetSpeedKmh()) < 4 && V && V->GetSpeedKmh() > 15 && U.EmptyFor <= 0 ? P + Dt : 0; if (Was < 10 && P >= 10) { ++Piles; UE_LOG(LogSunset, Display, TEXT("[test] pile of police cars at %s"), *X->GetActorLocation().ToCompactString()); } WorstPile = FMath::Max(WorstPile, P);
	}
	if (D < 1e8f) { ++N; Near += D / 100; Seen += W()->IsSeen(); }
}

void USunsetTest_PoliceLong::Begin()
{
	Super::Begin(); TellEvery = 20; Do([this] { F()->bTownLife = true; Ride(TEXT("meridian"), Spot(-150, -180), 30); DriveRound(Loop(), 62, 5.5f); W()->SetStars(3); bOn = true; });
	Plan.Add([this](float S, float Dt) { if (int32(S / 60) != int32((S - Dt) / 60)) UE_LOG(LogSunset, Display, TEXT("[test] minute %d: %d cars, %d officers, busted %d, set again %d, hits %d, piles %d, worst stuck %.1f, my resets %d"), int32(S / 60), F()->NumVehicles(), F()->GetOfficers().Num(), Busted, Again, PoliceHits, Piles, WorstStuck, Resets); return S > 600; });
	Do([this] { bOn = false; Note(TEXT("police cars made"), F()->Spawned); Note(TEXT("recycled"), F()->Recycled); Note(TEXT("nudges"), F()->Nudges); Note(TEXT("roadblocks"), F()->Blocks); Note(TEXT("busted"), Busted); Note(TEXT("escaped"), Lost); Note(TEXT("my car put back"), Resets); Note(TEXT("mean distance of the nearest m"), Near / FMath::Max(1, N)); Note(TEXT("share seen"), Seen / FMath::Max(1, N)); Note(TEXT("most police cars"), MostCars); Note(TEXT("most officers"), MostOfficers); Note(TEXT("police ms average"), Ms / FMath::Max(1, Frames)); Note(TEXT("police ms worst"), MsMax); Note(TEXT("killed by police cars"), PoliceKills);
		Check(WorstStuck < 21, FString::Printf(TEXT("no police car hangs longer than 21 s (%.1f s)"), WorstStuck)); Check(Piles <= 1, FString::Printf(TEXT("police cars do not pile up (%d times, longest %.1f s)"), Piles, WorstPile)); Check(PoliceHits <= 4, FString::Printf(TEXT("police cars hit %d people in ten minutes"), PoliceHits)); Check(MostCars <= 10, FString::Printf(TEXT("at most %d police cars at once"), MostCars)); Check(Ms / FMath::Max(1, Frames) < 0.6, FString::Printf(TEXT("police cost %.3f ms per frame"), Ms / FMath::Max(1, Frames))); });
}

// ------------------------------------------------------------------ afterwards
void USunsetTest_PoliceClean::Begin()
{
	Super::Begin(); Do([this] { T()->Density = 0.6f; C()->Density = 0.5f; Ride(TEXT("ridgeback"), Spot(-150, -180), 30); DriveRound(Loop(), 90, 6.5f); W()->SetStars(5); Frames = 0; Ms = MsMax = 0; });
	Plan.Add([this](float S, float) { if (ASunsetVehicle* V = Me()->GetVehicle(); V && V->GetHealth01() < 0.4f) V->Repair(); if (S < 60 && Busted == 0) return false; Note(TEXT("cars at five stars"), F()->NumOnDuty()); Note(TEXT("most police cars"), MostCars); Note(TEXT("most officers"), MostOfficers); Note(TEXT("police ms average at five stars"), Ms / FMath::Max(1, Frames)); Note(TEXT("police ms worst"), MsMax); if (const USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) Note(TEXT("all car physics ms"), M->PhysicsMs); Check(MostCars >= 5, FString::Printf(TEXT("five stars bring %d cars"), MostCars)); Check(Ms / FMath::Max(1, Frames) < 0.6, FString::Printf(TEXT("police cost %.3f ms per frame"), Ms / FMath::Max(1, Frames))); return true; });
	Do([this] { Check(Busted == 0, TEXT("not caught while driving")); W()->Clear(); }); Wait(0.5f); Do([this] { int32 Sirens = 0; for (const ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) Sirens += V->IsSirenOn(); Check(Sirens == 0, TEXT("the sirens stop")); });
	Until(75, TEXT("every police car and officer is gone"), [this] { return F()->NumVehicles() == 0 && F()->GetOfficers().Num() == 0; });
	Do([this] { int32 Cars = 0, Men = 0; for (const ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) Cars += V->bPolice; for (TActorIterator<ASunsetPerson> It(GetWorld()); It; ++It) Men += It->IsPolice() && !It->IsHidden(); for (const FSunsetPoliceCar& U : F()->GetCars()) UE_LOG(LogSunset, Display, TEXT("[test] left: car %d task %d age %.0f at %s"), U.Id, int32(U.Task), U.Age, *U.Car->GetActorLocation().ToCompactString()); for (const FSunsetOfficer& O : F()->GetOfficers()) UE_LOG(LogSunset, Display, TEXT("[test] left: officer task %d age %.0f"), int32(O.Task), O.Age); Check(Cars == 0 && Men == 0, FString::Printf(TEXT("nothing is left in the world (%d cars, %d people)"), Cars, Men)); });
}

// ------------------------------------------------------------------ one star
bool USunsetTest_PoliceStand::Taken() const { const float* X = USunsetProfile::Get(this)->Data->Stats.Find(TEXT("tickets")); return Busted > 0 || (X && *X > Tickets); }
void USunsetTest_PoliceStand::Begin()
{
	Super::Begin(); TellEvery = 5; Do([this] { F()->bTownLife = true; T()->Density = 0.8f; C()->Density = 0.7f; }); struct FAt { const TCHAR* Poi; double X, Y; }; static const FAt Places[] = { { TEXT("hotel_flamenca"), -350, 0 }, { TEXT("theater"), -250, 0 }, { TEXT("cafe"), -250, 0 }, { TEXT("park"), 0, 0 }, { TEXT("market"), -500, 300 } };
	for (const FAt& P : Places)
	{
		Do([this, P] { Busted = 0; W()->Clear(); const float* X = USunsetProfile::Get(this)->Data->Stats.Find(TEXT("tickets")); Tickets = X ? *X : 0.f; USunsetProfile::Get(this)->AddMoney(500); Go(USunsetCity::Get(this)->FindPoi(P.Poi)->Transform.TransformPosition(FVector(P.X, P.Y, 10)), 0); }); Wait(7.f); Do([this] { W()->AddHeat(13, Me()->GetActorLocation(), false); });
		Plan.Add([this, P](float S, float) { if (S < 95 && !Taken() && (S < 3 || W()->GetStars() > 0)) return false; Caught += Taken(); Sum += Taken() ? S : 0; Note(FString::Printf(TEXT("stands at %s"), P.Poi), FString::Printf(TEXT("%s after %.0f s"), Taken() ? TEXT("taken") : W()->GetStars() ? TEXT("STILL WANTED") : TEXT("FORGOTTEN"), S)); return true; }); Wait(6.f);
	}
	Do([this] { Check(Caught >= 4, FString::Printf(TEXT("standing still with one star: taken %d of 5 times, after %.0f s on average"), Caught, Sum / FMath::Max(1, Caught))); Sum = 0; });
	struct FTry { FName Car; double X, Y; float Top, Lat; }; static const FTry Tries[] = { { TEXT("meridian"), -150, -180, 95, 6.f }, { TEXT("pico"), 150, 230, 90, 6.f }, { TEXT("ridgeback"), 190, 40, 95, 6.f }, { TEXT("strix"), -190, 40, 120, 7.f } };
	for (const FTry& R : Tries)
	{
		Do([this, R] { Busted = 0; W()->Clear(); const float* X = USunsetProfile::Get(this)->Data->Stats.Find(TEXT("tickets")); Tickets = X ? *X : 0.f; Me()->Revive(); Ride(R.Car, Spot(R.X, R.Y), 30); DriveRound(Loop(), R.Top, R.Lat); }); Wait(2.f); Do([this] { W()->AddHeat(10, Me()->GetVehicle() ? Me()->GetVehicle()->GetActorLocation() : Me()->GetActorLocation(), true); });
		Plan.Add([this, R](float S, float) { if (S < 110 && W()->GetStars() > 0 && !Taken() && !Me()->IsDead()) return false; const bool bFree = W()->GetStars() == 0 && !Taken() && !Me()->IsDead(); Free += bFree && S < 80; Sum += bFree ? S : 110.f; Note(FString::Printf(TEXT("drives away in the %s"), *R.Car.ToString()), FString::Printf(TEXT("%s after %.0f s, %.0f m"), bFree ? TEXT("free") : Taken() ? TEXT("TAKEN") : TEXT("still wanted"), S, Driven)); return true; }); Wait(3.f);
	}
	Do([this] { Check(Free >= 3, FString::Printf(TEXT("a normal driver shakes off one star within 80 s: %d of 4 times, %.0f s on average"), Free, Sum / 4)); });
}

// ------------------------------------------------------------------ town life
void USunsetTest_PoliceTown::Watch(float Dt)
{
	Super::Watch(Dt); for (const FSunsetPoliceCar& U : F()->GetCars()) if (U.Car.IsValid()) { bool bOld; Known.Add(U.Car, &bOld); if (!bOld) { ++Seen0; if (T()->GetObserver().CanSee(GetWorld(), U.Car->GetActorLocation(), 250)) ++Pops; } if (U.Task == ESunsetUnitTask::Patrol) Moved = FMath::Max(Moved, U.Car->GetSpeedKmh()); }
}
void USunsetTest_PoliceTown::Begin()
{
	Super::Begin(); Do([this] { F()->bTownLife = true; const USunsetCity* City = USunsetCity::Get(this); Go(City->WalkNodes[City->NearestWalkNode(Spot(0, 50))].Pos + FVector(0, 0, 10), 0); });
	Until(20, TEXT("two patrol cars and two officers on their beat"), [this] { int32 P = 0, B = 0; for (const FSunsetPoliceCar& U : F()->GetCars()) P += U.Task == ESunsetUnitTask::Patrol; for (const FSunsetOfficer& O : F()->GetOfficers()) B += O.Task == ESunsetOfficerTask::Beat; return P == 2 && B == 2; });
	Wait(40.f); Do([this] { Check(Pops == 0, FString::Printf(TEXT("they appear out of sight (%d of %d in view)"), Pops, Seen0)); Check(Moved > 20 && Moved < 60, FString::Printf(TEXT("patrols drive calmly (up to %.0f km/h)"), Moved)); Check(W()->GetStars() == 0, TEXT("and leave him alone")); Note(TEXT("police ms average, calm"), Ms / FMath::Max(1, Frames)); W()->SetStars(1); });
	Do([this] { FSunsetPoliceDriver::bTell = true; }); Wait(2.f); Do([this] { Check(F()->NumOnDuty() >= 1, FString::Printf(TEXT("a crime: the nearest patrol turns on its siren (%d on duty)"), F()->NumOnDuty())); }); Until(70, TEXT("and arrests him"), [this] { return Busted == 1; });
}

// ------------------------------------------------------------------ pictures
void USunsetTest_PoliceShots::Camera(const FVector& Eye, const FVector& Look, float Fov)
{
	if (!Cam) { Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->SetConstraintAspectRatio(false); } Cam->GetCameraComponent()->SetFieldOfView(Fov); Cam->SetActorLocationAndRotation(Eye, (Look - Eye).Rotation()); if (GetWorld()->GetFirstPlayerController()->GetViewTarget() != Cam) GetWorld()->GetFirstPlayerController()->SetViewTarget(Cam);
}
void USunsetTest_PoliceShots::Snap(const TCHAR* Name) { Do([this, Name] { Shot(Name); }); Wait(0.5f); }
void USunsetTest_PoliceShots::Watch(float Dt)
{
	Super::Watch(Dt); const AActor* A = Me()->GetVehicle() ? static_cast<const AActor*>(Me()->GetVehicle()) : Me(); if (const ASunsetVehicle* V = Me()->GetVehicle(); V && V->GetHealth01() < 0.6f) const_cast<ASunsetVehicle*>(V)->Repair();
	const FVector P = A->GetActorLocation(), Fw = A->GetActorForwardVector(), Rt = A->GetActorRightVector();
	if (View == 1) Camera(P + Fw * 950 + Rt * 260 + FVector(0, 0, 210), P - Fw * 350 + FVector(0, 0, 70), 62); else if (View == 2) Camera(P - Fw * 300 + Rt * 700 + FVector(0, 0, 900), P - Fw * 500, 75); else if (View == 3) Camera(P + Fw * 420 + Rt * 330 + FVector(0, 0, 60), P - Fw * 60 + FVector(0, 0, 10), 60);
	else if (GetWorld()->GetFirstPlayerController()->GetViewTarget() != Me()) GetWorld()->GetFirstPlayerController()->SetViewTarget(Me());
}
void USunsetTest_PoliceShots::Begin()
{
	Super::Begin(); struct FScene { float Hour; const TCHAR* Name; }; static const FScene Scenes[] = { { 15.5f, TEXT("day") }, { 19.2f, TEXT("sunset") }, { 22.5f, TEXT("night") } };
	for (const FScene& S : Scenes)
	{
		Do([this, S] { W()->Clear(); F()->RemoveAll(); Hour(S.Hour); View = 0; Ride(TEXT("strix"), Spot(-150, -180), 30); DriveRound(Loop(), 68, 5.5f); W()->SetStars(4); });
		Plan.Add([this](float X, float) { int32 N = 0; if (Me()->GetVehicle()) for (const FSunsetPoliceCar& U : F()->GetCars()) N += U.Task == ESunsetUnitTask::Chase && U.Car.IsValid() && FVector::DistSquared2D(U.Car->GetActorLocation(), Me()->GetVehicle()->GetActorLocation()) < 2200.f * 2200.f; return (N >= 2 && X > 9) || X > 30 || !Me()->IsDriving(); });
		const FString N = S.Name; Do([this, N] { Shot(N + TEXT("_1_player")); View = 1; }); Wait(0.6f); Do([this, N] { Shot(N + TEXT("_2_front")); }); Wait(0.5f); Do([this] { View = 2; }); Wait(1.2f); Do([this, N] { Shot(N + TEXT("_3_above")); }); Wait(0.5f); Do([this] { View = 1; }); Wait(2.f); Do([this, N] { Shot(N + TEXT("_4_front")); View = 0; }); Wait(0.5f);
	}
	// on foot: the taser and the arrest, in the evening
	Do([this] { StopDriving(); W()->Clear(); Me()->ExitVehicle(true); Empty(); T()->ParkedDensity = 1; Hour(19.0f); const USunsetCity* City = USunsetCity::Get(this); Go(City->WalkNodes[City->NearestWalkNode(Spot(-40, -178))].Pos + FVector(0, 0, 10), 0); }); Wait(2.f);
	Do([this] { Who = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(620, 60, 0))); Other = F()->PlaceOfficer(FTransform(FRotator(0, 180, 0), Me()->GetFeet() + FVector(760, -160, 0))); W()->SetStars(4); View = 3; Kept[0] = F()->TaserHits; Kept[1] = Busted; }); Plan.Add([this](float X, float) { return F()->TaserHits > Kept[0] || X > 15; }); Wait(0.15f); Snap(TEXT("foot_1_taser")); Plan.Add([this](float X, float) { return Busted > Kept[1] || X > 25; }); Wait(1.6f); Snap(TEXT("foot_2_arrest"));
	Do([this] { Check(true, TEXT("pictures taken")); Note(TEXT("police ms average"), Ms / FMath::Max(1, Frames)); });
}

// ------------------------------------------------------------------ several in a row
void USunsetTest_PoliceSet::Begin() { FString L; FParse::Value(FCommandLine::Get(), TEXT("PoliceSet="), L); L.ParseIntoArray(Names, TEXT("+")); }
void USunsetTest_PoliceSet::Step(float Dt, float Time)
{
	if (!Now)
	{
		if ((Rest -= Dt) > 0) return; if (!Names.Num()) { Finish(); return; } const FString Name = Names[0]; Names.RemoveAt(0); UClass* K = FindObject<UClass>(nullptr, *(TEXT("/Script/Sunset.SunsetTest_Police") + Name)); if (!K) { Check(false, TEXT("unknown: ") + Name); return; }
		USunsetPolice::Get(this)->bTownLife = false; USunsetWanted::Get(this)->SetEnabled(true); USunsetWanted::Get(this)->Clear(); USunsetPolice::Get(this)->RemoveAll(); USunsetTraffic::Get(this)->Density = USunsetTraffic::Get(this)->ParkedDensity = 1; USunsetCrowd::Get(this)->Density = 1; ASunsetCharacter::Get(this)->ExitVehicle(true); ASunsetCharacter::Get(this)->Revive();
		Now = NewObject<USunsetTest>(this, K); Now->World = World; Now->TestName = TEXT("Police") + Name; SubTime = 0; UE_LOG(LogSunset, Display, TEXT("[test] === %s"), *Name); Now->Begin(); return;
	}
	SubTime += Dt; Now->Step(Dt, SubTime); if (!Now->bDone && SubTime > Now->TimeLimit()) { Now->Check(false, TEXT("time limit reached")); Now->bDone = true; } if (!Now->bDone) return;
	Passed += Now->Passed; Failed += Now->Failed; for (const FString& X : Now->Lines) Lines.Add(Now->TestName + TEXT(": ") + X); for (const auto& X : Now->Notes) Notes.Add(Now->TestName + TEXT(": ") + X.Key, X.Value); UE_LOG(LogSunset, Display, TEXT("[test] === %s: %d ok, %d failed, %.0f s"), *Now->TestName, Now->Passed, Now->Failed, SubTime); Now = nullptr; Rest = 5.f;		// a respawn may still be on its way
}
