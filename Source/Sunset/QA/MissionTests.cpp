#include "QA/MissionTests.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/OverlapResult.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetObjective.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

USunsetMissions* USunsetMissionPlayer::M() const { return USunsetMissions::Get(this); }
ASunsetCharacter* USunsetMissionPlayer::C() const { return ASunsetCharacter::Get(this); }
static FString N(FName X) { return X.ToString(); }

void USunsetMissionPlayer::NewGame(bool bContinue)
{
	// the empty stand-in car of the first days has no body at all: give it a place in the world, so that the missions can be played without the car physics
	GetWorld()->AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateLambda([](AActor* A) { if (A && A->IsA<ASunsetVehicle>() && !A->GetRootComponent()) { USceneComponent* R = NewObject<USceneComponent>(A, TEXT("StandIn")); R->SetMobility(EComponentMobility::Movable); A->SetRootComponent(R); R->RegisterComponent(); } }));
	Cast<USunsetGameInstance>(GetWorld()->GetGameInstance())->StartGame(bContinue); M()->SetLive(true);
}

void USunsetMissionPlayer::Go(const FVector& P) { if (C()->IsDriving()) C()->ExitVehicle(true); C()->PlaceAt(FSunsetPlace::Ground(GetWorld(), P), C()->GetActorRotation().Yaw); }
void USunsetMissionPlayer::Drive(const FVector& P)
{
	ASunsetVehicle* V = C()->GetVehicle(); if (!V) { Go(P); return; }
	V->SetActorTransform(FTransform(V->GetActorRotation(), FSunsetPlace::Ground(GetWorld(), P) + FVector(0, 0, 8)), false, nullptr, ETeleportType::ResetPhysics); if (C()->GetAttachParentActor() != V) C()->SetActorLocation(V->GetActorLocation() + FVector(0, 0, 60), false, nullptr, ETeleportType::ResetPhysics);
}

bool USunsetMissionPlayer::UseSpot(float Radius)
{
	ASunsetMissionSpot* Best = nullptr; for (TActorIterator<ASunsetMissionSpot> It(GetWorld()); It; ++It) if (It->CanInteract(C()) && FVector::Dist2D(It->GetActorLocation(), C()->GetActorLocation()) < Radius && (!Best || It->GetInteractionPriority() > Best->GetInteractionPriority())) Best = *It;
	if (Best) Best->Interact(C()); return Best != nullptr;
}

void USunsetMissionPlayer::Act(float Dt)
{
	USunsetMissions* Ms = M(); FSunsetObjective* O = Ms->GetObjective(); if (!O) return; const FString Type = N(Ms->GetObjectiveType()); TArray<FVector> T = Ms->GetTargets();
	if (Ms->GetStep() != LastStep) { LastStep = Ms->GetStep(); StepTime = 0.f; Seen.AddUnique(Type); } StepTime += Dt; if (Ms->IsTalking() && StepTime > 0.1f) Ms->SkipLine();
	if ((Wait -= Dt) > 0.f) return; Wait = 0.25f; ASunsetVehicle* Need = Ms->Car(O->Def.Name(TEXT("car")));
	if (Need && C()->GetVehicle() != Need && (Type == TEXT("enter") || Type == TEXT("goto") || Type == TEXT("aboard") || Type == TEXT("taxi") || Type == TEXT("follow") || Type == TEXT("lose"))) { C()->EnterVehicle(Need, true); return; }
	if (Type == TEXT("goto")) { if (T.Num()) { if (O->Def.Flag(TEXT("foot"))) Go(T[0]); else Drive(T[0]); } }
	else if (Type == TEXT("talk") || Type == TEXT("collect")) { if (T.Num()) { Go(T[0] + FVector(90, 90, 0)); UseSpot(); } }
	else if (Type == TEXT("deliver")) { if (Need) C()->EnterVehicle(Need, true); T = Ms->GetTargets(); if (T.Num()) { Drive(T[0] + FVector(0, -900, 0)); C()->ExitVehicle(true); Go(T[0] + FVector(60, 0, 0)); UseSpot(); } }
	else if (Type == TEXT("lose")) { USunsetWanted* W = USunsetWanted::Get(this); if (W->GetStars() > 0 && StepTime < 1.f) return; if (StepTime > 1.f && W->GetStars() > 0) { Check(W->GetStars() == int32(O->Def.Num(TEXT("stars"))), FString::Printf(TEXT("%s: %d stars were raised"), *N(Ms->GetActive()), W->GetStars())); W->Clear(); } }
	else if (Type == TEXT("beat")) { if (T.Num() && StepTime < 0.5f) Go(T[0] + FVector(0, 500, 0)); else if (T.Num() && StepTime > 2.f) for (TActorIterator<ASunsetMissionPerson> It(GetWorld()); It; ++It) if (It->IsFighting()) { FSunsetDamageEvent E; E.Amount = 25.f; E.Type = ESunsetDamage::Melee; E.Impulse = FVector(300, 0, 0); E.Responsible = C(); It->TakeSunsetDamage(E); break; } }
	else if (Type == TEXT("race")) { if (T.Num() && Ms->GetCountdown() < 0) Drive(T[0]); }
	else if (Type == TEXT("follow")) { if (T.Num() && C()->GetVehicle() && FVector::Dist2D(T[0], C()->GetVehicle()->GetActorLocation()) > 6000.f) { const FVector Dir = Ms->Car(O->Def.Name(TEXT("target")))->GetActorForwardVector(); C()->GetVehicle()->SetActorRotation(Dir.Rotation()); Drive(T[0] - Dir * 2600.f); } }
	else if (Type == TEXT("taxi")) { if (T.Num()) Drive(T[0]); Wait = 0.8f; }
	else if (Type == TEXT("choose")) { const TArray<FText> L = Ms->GetChoices(); if (L.Num()) { Check(L.Num() == 2, TEXT("two answers are offered")); Ms->Choose(1); } }
}

bool USunsetMissionPlayer::PlayMission(FName Id, float Dt)
{
	USunsetMissions* Ms = M(); USunsetProfile* P = USunsetProfile::Get(this); Running += Dt;
	if (!bStarted)
	{
		if (Ms->GetActive() == Id) { bStarted = true; LastStep = -1; MoneyBefore = P->GetMoney(); Running = 0.f; return false; }	// the first mission starts by itself
		if (Ms->IsTalking()) Ms->SkipLine(); if ((Wait -= Dt) > 0.f) return false; Wait = 0.4f; if (Id == TEXT("eve_donus")) return false;
		for (const FSunsetMissionInfo& I : Ms->GetMissionList()) if (I.Id == Id) { if (I.State == ESunsetMissionState::Locked) { Check(false, N(Id) + TEXT(" is locked")); bDone = true; return false; } Go(I.Start + FVector(100, 60, 0)); UseSpot(); }
		if (Running > 12.f) { Check(false, N(Id) + TEXT(" cannot be started at its ring")); bDone = true; } return false;
	}
	if (Ms->GetActive() == Id) { if (Ms->GetPhase() == ESunsetMissionPhase::Failed) { Check(false, FString::Printf(TEXT("%s failed at step %d: %s"), *N(Id), Ms->GetStep(), *Ms->GetFailReason().ToString())); bDone = true; } else Act(Dt); if (StepTime > 130.f) { Check(false, FString::Printf(TEXT("%s hangs at step %d (%s): %s"), *N(Id), Ms->GetStep(), *N(Ms->GetObjectiveType()), *Ms->GetObjectiveText().ToString())); bDone = true; } return false; }
	bStarted = false; const bool bOk = P->IsMissionDone(Id); Check(bOk, FString::Printf(TEXT("%s completed in %.0f s, %d $ earned"), *N(Id), Running, P->GetMoney() - MoneyBefore)); Running = 0.f; if (C()->IsDriving()) C()->ExitVehicle(true); return true;
}

FString USunsetMissionPlayer::Digest() const
{
	const USunsetSave* D = USunsetProfile::Get(this)->Data; FString S = FString::Printf(TEXT("money %d\noutfit %s\n"), D->Money, *N(D->Outfit)); TArray<FString> L;
	for (const FName X : D->CompletedMissions) L.Add(TEXT("done ") + N(X)); for (const FName X : D->Unlocks) L.Add(TEXT("unlock ") + N(X)); for (const FSunsetOwnedVehicle& V : D->Vehicles) L.Add(FString::Printf(TEXT("car %s %s %.3f"), *N(V.Model), *V.Paint.ToString(), V.Health));
	for (const auto& X : D->Stats) L.Add(FString::Printf(TEXT("stat %s %.2f"), *N(X.Key), X.Value)); for (const FSunsetMissionInfo& I : M()->GetMissionList()) L.Add(FString::Printf(TEXT("mission %s %d"), *N(I.Id), int32(I.State))); L.Sort(); return S + FString::Join(L, TEXT("\n"));
}

// --- all missions

void USunsetTest_Missions::Begin()
{
	NewGame(); Order = { TEXT("eve_donus"), TEXT("sisedeki_mesajlar"), TEXT("dort_paket"), TEXT("kurye_turu"), TEXT("taksimetre"), TEXT("taksi_vardiyasi"), TEXT("kirmizi_iz") };
	int32 Open = 0; for (const FSunsetMissionInfo& I : M()->GetMissionList()) Open += I.State != ESunsetMissionState::Locked; Check(Open == 1, FString::Printf(TEXT("a new game opens one mission (%d)"), Open)); Check(M()->GetMissionList().Num() >= 7, FString::Printf(TEXT("%d missions in the data"), M()->GetMissionList().Num()));
}
void USunsetTest_Missions::Step(float Dt, float Time)
{
	if (!Order.IsValidIndex(Index))
	{
		const USunsetProfile* P = USunsetProfile::Get(this); Note(TEXT("money at the end"), P->GetMoney()); Note(TEXT("objective types"), FString::Join(Seen, TEXT(" "))); Check(Seen.Num() >= Kinds, FString::Printf(TEXT("%d kinds of objectives were played"), Seen.Num()));
		if (Kinds == 9) Check(P->Data->Vehicles.Num() == 1 && P->Data->Vehicles[0].Model == TEXT("pico"), TEXT("the Pico is the reward of the third mission")); Check(M()->GetPhase() == ESunsetMissionPhase::Free && M()->GetObjectiveText().IsEmpty(), TEXT("free roaming after the last mission")); Finish(); return;
	}
	const FName Id = Order[Index]; if (PlayMission(Id, Dt)) { Note(N(Id), USunsetProfile::Get(this)->GetMoney()); ++Index; }
}

void USunsetTest_MissionsLate::Begin()
{
	NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("sisedeki_mesajlar"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz") }; Kinds = 9 - 1; Order = { TEXT("gun_batimi_kupasi"), TEXT("gece_yarisi"), TEXT("golge"), TEXT("narin_yolcu"), TEXT("son_isik") };
}

// --- failure and retry

void USunsetTest_MissionFail::Begin() { NewGame(); USunsetProfile* P = USunsetProfile::Get(this); for (const TCHAR* Id : { TEXT("eve_donus") }) P->Data->CompletedMissions.Add(Id); }
void USunsetTest_MissionFail::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); USunsetProfile* P = USunsetProfile::Get(this); T += Dt; const FString Type = N(Ms->GetObjectiveType());
	switch (Part)
	{
	case 0: if (Time > 0.5f) { Check(Ms->StartMission(TEXT("dort_paket")), TEXT("the parcel mission starts")); Check(!Ms->StartMission(TEXT("taksimetre")), TEXT("a second mission cannot start beside it")); ++Part; } break;
	case 1: if (Type == TEXT("deliver") && Ms->GetRows().Num() && Ms->GetRows()[0].Value.ToString().StartsWith(TEXT("2"))) { Earlier = Ms->GetStep(); Check(Ms->GetTimeLeft() > 60.f, FString::Printf(TEXT("the clock runs: %.0f s left"), Ms->GetTimeLeft())); Ms->AddTime(-1000.f); T = 0.f; ++Part; } else Act(Dt); break;
	case 2: if (T > 0.3f) { Check(Ms->GetPhase() == ESunsetMissionPhase::Failed && Ms->CanRetry(), TEXT("no time left: failed, ") + Ms->GetFailReason().ToString()); Ms->Retry(); Check(Ms->GetPhase() == ESunsetMissionPhase::Running && Ms->GetStep() <= Earlier, FString::Printf(TEXT("retry goes back to step %d"), Ms->GetStep())); Check(Ms->Car(TEXT("van")) != nullptr, TEXT("the van is there again")); T = 0.f; ++Part; } break;
	case 3: if (Type == TEXT("deliver") && T > 0.2f) { Check(Ms->GetRows()[0].Value.ToString().StartsWith(TEXT("0")), TEXT("the parcels are back in the van")); Check(Ms->GetTimeLeft() > 200.f, TEXT("the clock is full again")); ++Part; } else Act(Dt); break;
	case 4: if (Ms->GetActive().IsNone()) { Check(P->IsMissionDone(TEXT("dort_paket")), TEXT("after the retry the mission can be completed")); P->Data->CompletedMissions.AddUnique(TEXT("taksimetre")); if (C()->IsDriving()) C()->ExitVehicle(true); Check(Ms->StartMission(TEXT("kirmizi_iz")), TEXT("the stolen car mission starts")); LastStep = -1; ++Part; } else Act(Dt); break;
	case 5: // knocked out in the fight
		if (Type == TEXT("beat")) { Earlier = Ms->GetStep(); C()->Die(); T = 0.f; ++Part; } else Act(Dt); break;
	case 6: if (T > 0.3f && T < 0.4f + Dt) { Check(Ms->GetPhase() == ESunsetMissionPhase::Failed && !Ms->CanRetry(), TEXT("knocked out: failed, and no retry before the hospital")); GetWorld()->GetAuthGameMode<ASunsetGameMode>()->RespawnPlayer(TEXT("hospital"), 0.1f, 0); T = 0.5f; ++Part; } break;
	case 7: if (Ms->CanRetry()) { Ms->Retry(); Check(Ms->GetStep() == Earlier && !C()->IsDead(), TEXT("back at the fight, on his feet")); Check(Ms->Person(TEXT("g1")) && !Ms->Person(TEXT("g1"))->IsDead(), TEXT("the guards stand again")); LastStep = -1; StepTime = 0.f; ++Part; } break;
	case 8: // too much damage on the way home
		if (Type == TEXT("goto") && Ms->Car(TEXT("strix")) && C()->GetVehicle() == Ms->Car(TEXT("strix"))) { FSunsetMeter B; const bool bBar = Ms->GetMeter(B); Check(bBar && B.Value > 0.9f, TEXT("the damage bar is on: ") + B.Label.ToString()); Ms->Car(TEXT("strix"))->SetHealth01(0.3f); T = 0.f; ++Part; } else Act(Dt); break;
	case 9: if (T > 0.3f) { Check(Ms->GetPhase() == ESunsetMissionPhase::Failed, TEXT("too much damage: ") + Ms->GetFailReason().ToString()); Ms->Retry(); Check(C()->GetVehicle() && C()->GetVehicle() == Ms->Car(TEXT("strix")) && C()->GetVehicle()->GetHealth01() > 0.9f, TEXT("he sits in the undamaged Strix again")); T = 0.f; ++Part; } break;
	case 10: Ms->FailMission(FText::FromString(TEXT("test"))); T = 0.f; ++Part; break;
	case 11: if (T > 6.f) { Check(Ms->GetPhase() == ESunsetMissionPhase::Running, TEXT("without a failure screen the mission goes on by itself")); Ms->GiveUp(); Check(Ms->GetPhase() == ESunsetMissionPhase::Free && Ms->GetActive().IsNone(), TEXT("giving up ends it")); T = 0.f; ++Part; } break;
	case 12: // leaving the finale after taking Crane's money
		if (T > 1.f) { P->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz"), TEXT("gun_batimi_kupasi"), TEXT("golge"), TEXT("narin_yolcu") }; if (C()->IsDriving()) C()->ExitVehicle(true); MoneyBefore = P->GetMoney();
			USunsetShops* Sh = USunsetShops::Get(this); Sh->GiveCar(TEXT("drover"), FLinearColor::White); const FVector Door = USunsetCity::Get(this)->FindPoi(TEXT("garage"))->Transform.GetLocation(); ASunsetVehicle* Own = Sh->FetchCar(TEXT("drover"), Door); Check(Own && FVector::Dist2D(Own->GetActorLocation(), FSunsetPlace::Resolve(GetWorld(), TEXT("garage@6,-18,180")).Pos) < 100, TEXT("his pickup stands in the first bay"));
			Check(Ms->StartMission(TEXT("son_isik")), TEXT("the finale starts")); Own = Sh->GetOwnedCar(TEXT("drover")); const ASunsetVehicle* New = Ms->Car(TEXT("tuned")); const double Gap = Own && New ? FVector::Dist2D(Own->GetActorLocation(), New->GetActorLocation()) : 0; Check(Gap > 400, FString::Printf(TEXT("the mission car gets the bay, his own stands %.1f m beside it"), Gap / 100)); LastStep = -1; ++Part; } break;
	case 13: if (Ms->Flags.Contains(TEXT("kurnaz")) && Ms->GetObjectiveType() == TEXT("enter")) { Check(P->GetMoney() == MoneyBefore + 15000, TEXT("Crane pays")); Ms->GiveUp(); Check(P->GetMoney() == MoneyBefore && !Ms->IsTalking(), TEXT("giving up returns the money and ends the talking")); T = 0.f; ++Part;
			// somebody is pulled out of a car
			if (ASunsetVehicle* V = USunsetShops::Get(this)->GetOwnedCar(TEXT("drover"))) if (ASunsetMissionPerson* Man = ASunsetMissionPerson::Spawn(GetWorld(), TEXT("any"), FSunsetPlace{V->GetActorLocation() + FVector(0, 300, 0), 0.f, true})) { Man->Board(V, 0, true); Check(Man->IsSeated(), TEXT("a driver sits")); Man->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); FTransform Door; V->GetDoorStand(0, Door); Man->SetActorLocation(Door.GetLocation() + FVector(0, 0, 95), false, nullptr, ETeleportType::TeleportPhysics); Pulled = Man; }
		} else if (Ms->GetActive().IsNone()) { Check(false, TEXT("the finale was lost on the way")); Finish(); } else Act(Dt); break;
	case 14: if (T > 1.f) { Check(Pulled.IsValid() && !Pulled->IsSeated() && Pulled->GetVelocity().Size2D() > 50, TEXT("pulled out of the car he stands up and walks away")); Check(P->Data->Stats.FindRef(TEXT("missions_failed")) == 4.f, TEXT("four failures were counted")); Finish(); } break;
	}
}

// --- shops

void USunsetTest_Shops::Begin() { NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre") }; }
void USunsetTest_Shops::Step(float Dt, float Time)
{
	USunsetShops* S = USunsetShops::Get(this); USunsetProfile* P = USunsetProfile::Get(this); FSunsetShopView V; const USunsetCity* City = USunsetCity::Get(this); if (Time < 0.5f) return;
	const auto Item = [&V](FName Id) { const FSunsetShopItem* I = V.Items.FindByPredicate([Id](const FSunsetShopItem& X) { return X.Id == Id; }); return I ? *I : FSunsetShopItem(); };
	const FVector Garage = City->FindPoi(TEXT("garage"))->Transform.GetLocation(), Dealer = City->FindPoi(TEXT("dealer"))->Transform.GetLocation();
	if (Part == 0)
	{
		for (const TCHAR* K : { TEXT("dealer"), TEXT("garage"), TEXT("clothes"), TEXT("market"), TEXT("food"), TEXT("club"), TEXT("fuel") }) { const FSunsetPoi* Poi = City->NearestPoi(K, FVector::ZeroVector); const bool b = S->GetShop(K, Poi->Id, V); Check(b && V.Items.Num() > 1 && !V.Title.IsEmpty() && !V.Greeting.IsEmpty(), FString::Printf(TEXT("%s: %s, %d items"), K, *V.Title.ToString(), V.Items.Num())); }
		Go(Dealer); S->GetShop(TEXT("dealer"), TEXT("dealer"), V); Check(Item(TEXT("strix")).State == ESunsetItemState::Locked, TEXT("the Strix is locked: ") + Item(TEXT("strix")).StateText.ToString()); Check(Item(TEXT("meridian")).State == ESunsetItemState::TooExpensive, TEXT("250 $ is not enough: ") + Item(TEXT("meridian")).StateText.ToString());
		Check(!S->Buy(TEXT("dealer"), TEXT("meridian"), TEXT("lacivert")).bOk && P->GetMoney() == 250, TEXT("no money, no car, nothing paid"));
		P->AddMoney(9750); const FSunsetBuyResult R = S->Buy(TEXT("dealer"), TEXT("meridian"), TEXT("lacivert")); Check(R.bOk && P->GetMoney() == 500, FString::Printf(TEXT("bought for 9500: %s (%d $ left)"), *R.Message.ToString(), P->GetMoney()));
		ASunsetVehicle* A = S->GetOwnedCar(TEXT("meridian")); Check(A && A->bPlayerOwned, TEXT("the car stands in the world")); if (A) { Note(TEXT("metres from the dealer door"), FVector::Dist2D(A->GetActorLocation(), Dealer) / 100); Check(A->GetPaint().Equals(FLinearColor(FColor::FromHex(TEXT("#132A4F"))), 0.01f), TEXT("in the chosen paint")); }
		S->GetShop(TEXT("dealer"), TEXT("dealer"), V); Check(Item(TEXT("meridian")).State == ESunsetItemState::Owned, TEXT("the dealer knows it: ") + Item(TEXT("meridian")).StateText.ToString());
		S->GetShop(TEXT("garage"), TEXT("garage"), V); Check(Item(TEXT("repair")).State == ESunsetItemState::Locked, TEXT("the garage needs the car at the door")); if (A) { A->SetHealth01(0.4f); C()->EnterVehicle(A, true); Drive(Garage + FVector(0, -900, 0)); } ++Part;
	}
	else if (Part == 1 && Time > 1.5f)
	{
		C()->ExitVehicle(true); Go(Garage); P->AddMoney(2000); const int32 Before = P->GetMoney(); S->GetShop(TEXT("garage"), TEXT("garage"), V); const FSunsetShopItem Fix = Item(TEXT("repair")); ASunsetVehicle* A = S->GetOwnedCar(TEXT("meridian")); Check(Fix.State == ESunsetItemState::Available && Fix.Price > 0, FString::Printf(TEXT("repair of a 40 %% car costs %d $"), Fix.Price));
		Check(S->Buy(TEXT("garage"), TEXT("repair")).bOk && A && A->GetHealth01() > 0.99f && P->GetMoney() == Before - Fix.Price, TEXT("repaired and paid")); S->GetShop(TEXT("garage"), TEXT("garage"), V); Check(Item(TEXT("repair")).State == ESunsetItemState::Equipped, Item(TEXT("repair")).StateText.ToString());
		Check(Item(TEXT("paint_altin")).State == ESunsetItemState::Locked, TEXT("cup gold is locked: ") + Item(TEXT("paint_altin")).StateText.ToString()); Check(S->Buy(TEXT("garage"), TEXT("paint_mercan")).bOk && A && A->GetPaint().Equals(FLinearColor(FColor::FromHex(TEXT("#E8553A"))), 0.01f), TEXT("repainted coral")); Check(P->Data->Vehicles[0].Paint.Equals(A->GetPaint(), 0.01f), TEXT("the profile has the new paint"));
		A->SetActorLocation(Dealer + FVector(0, -900, 50), false, nullptr, ETeleportType::ResetPhysics); Check(S->Buy(TEXT("garage"), TEXT("fetch_meridian")).bOk, TEXT("the garage fetches it")); A = S->GetOwnedCar(TEXT("meridian")); if (A) { const float D = float(FVector::Dist2D(A->GetActorLocation(), Garage)) / 100; Check(D < 45, FString::Printf(TEXT("it stands %.0f m from the garage door"), D)); }
		Go(City->FindPoi(TEXT("clothes"))->Transform.GetLocation()); Check(S->Buy(TEXT("clothes"), TEXT("teo_gece")).bOk && C()->GetOutfit() == TEXT("teo_gece"), TEXT("the suit is bought and worn")); Check(S->Buy(TEXT("clothes"), TEXT("teo_yolcu")).bOk && C()->GetOutfit() == TEXT("teo_yolcu"), TEXT("back to the old clothes")); const int32 M1 = P->GetMoney(); Check(S->Buy(TEXT("clothes"), TEXT("teo_gece")).bOk && P->GetMoney() == M1, TEXT("changing again costs nothing"));
		S->GetShop(TEXT("clothes"), TEXT("clothes"), V); Check(Item(TEXT("teo_gece")).State == ESunsetItemState::Equipped && Item(TEXT("teo_deri")).State == ESunsetItemState::Locked, TEXT("the suit is on, the racing jacket is locked: ") + Item(TEXT("teo_deri")).StateText.ToString()); Note(TEXT("clothes on sale"), double(V.Items.Num()));
		FSunsetDamageEvent E; E.Amount = 70; C()->TakeSunsetDamage(E); Go(City->FindPoi(TEXT("diner"))->Transform.GetLocation()); const float H = C()->GetHealth01(); const bool bAte = S->Buy(TEXT("food"), TEXT("omlet")).bOk; Check(bAte && C()->GetHealth01() > H + 0.4f, FString::Printf(TEXT("the omelette heals: %.2f -> %.2f"), H, C()->GetHealth01()));
		Go(City->FindPoi(TEXT("club"))->Transform.GetLocation()); const float Hour = USunsetSky::Get(this)->GetHour(); Check(S->Buy(TEXT("club"), TEXT("giris")).bOk && C()->GetHealth01() > 0.99f && FMath::Abs(USunsetSky::Get(this)->GetHour() - Hour - 2.5f) < 0.1f, TEXT("a night at the club: 2.5 hours later, full health"));
		P->Data->CompletedMissions.Append({ TEXT("kirmizi_iz"), TEXT("gun_batimi_kupasi") }); S->GetShop(TEXT("dealer"), TEXT("dealer"), V); Check(Item(TEXT("strix")).Price == 35700 && Item(TEXT("strix")).State == ESunsetItemState::TooExpensive, FString::Printf(TEXT("after the cup the Strix costs %d $"), Item(TEXT("strix")).Price)); ++Part;
	}
	else if (Part == 2 && Time > 2.5f) { int32 Doors = 0; for (TActorIterator<ASunsetMissionSpot> It(GetWorld()); It; ++It) Doors += It->Kind == ESunsetMarker::Shop; Check(Doors >= 8, FString::Printf(TEXT("%d shop doors in the city"), Doors)); Finish(); }
}

// --- save in one process, load in the next

static FString StateFile() { return FPaths::ProjectSavedDir() / TEXT("SunsetTests/mission_state.txt"); }
void USunsetTest_MissionSave::Begin() { NewGame(); }
void USunsetTest_MissionSave::Step(float Dt, float Time)
{
	static const FName Order[] = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre") }; if (Index < 3) { if (PlayMission(Order[Index], Dt)) ++Index; return; } if (!M()->GetMessages().Num() && Time < 150.f) return;	// the next call comes a few seconds later
	USunsetShops* S = USunsetShops::Get(this); USunsetProfile* P = USunsetProfile::Get(this); const USunsetCity* City = USunsetCity::Get(this); ASunsetVehicle* A = S->GetOwnedCar(TEXT("pico")); Check(A != nullptr, TEXT("the Pico is his")); if (!A) { Finish(); return; }
	C()->EnterVehicle(A, true); Drive(City->FindPoi(TEXT("garage"))->Transform.GetLocation() + FVector(0, -900, 0)); S->Tick(0.01f); A->SetHealth01(0.62f); Check(S->Buy(TEXT("garage"), TEXT("paint_turkuaz")).bOk, TEXT("painted turquoise")); C()->ExitVehicle(true);
	Go(City->FindPoi(TEXT("clothes"))->Transform.GetLocation()); Check(S->Buy(TEXT("clothes"), TEXT("teo_gece")).bOk, TEXT("linen suit"));
	S->StoreCars(); const FString D = Digest(); Check(P->Save(), TEXT("saved")); FFileHelper::SaveStringToFile(D, *StateFile(), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM); Note(TEXT("lines of state"), D.ParseIntoArrayLines(Seen)); Finish();
}

void USunsetTest_MissionLoad::Begin() { NewGame(true); }
void USunsetTest_MissionLoad::Step(float Dt, float Time)
{
	if (Time < 1.f) return; FString Old; Check(FFileHelper::LoadFileToString(Old, *StateFile()), TEXT("the state of the first process is there")); TArray<FString> A, B; Old.ParseIntoArrayLines(A); Digest().ParseIntoArrayLines(B); int32 Bad = 0;
	for (int32 I = 0; I < FMath::Max(A.Num(), B.Num()); ++I) { const FString X = A.IsValidIndex(I) ? A[I] : TEXT("-"), Y = B.IsValidIndex(I) ? B[I] : TEXT("-"); if (X != Y) { ++Bad; Note(FString::Printf(TEXT("difference %d"), I), X + TEXT(" | ") + Y); } }
	Check(Bad == 0 && A.Num() > 10, FString::Printf(TEXT("%d lines of state are the same after loading in a new process (%d differ)"), A.Num(), Bad)); const ASunsetVehicle* V = USunsetShops::Get(this)->GetOwnedCar(TEXT("pico")); Check(V && FMath::Abs(V->GetHealth01() - 0.62f) < 0.01f && V->GetPaint().Equals(FLinearColor(FColor::FromHex(TEXT("#1E9C9A"))), 0.01f), TEXT("the turquoise Pico waits near him, as damaged as before"));
	if (V) Note(TEXT("metres to the Pico"), FVector::Dist2D(V->GetActorLocation(), C()->GetActorLocation()) / 100); Check(C()->GetOutfit() == TEXT("teo_gece"), TEXT("he wears the linen suit")); Check(M()->GetPhase() == ESunsetMissionPhase::Free && M()->GetMessages().Num() > 0, TEXT("free roaming, old messages are readable")); FVector G; Check(M()->GetTarget(G), TEXT("the GPS leads to the next mission")); Finish();
}

// --- places

static void Walk(const TSharedPtr<FJsonValue>& V, TArray<TPair<FString, FString>>& Out, bool bCar)
{
	const TSharedPtr<FJsonObject>* O; const TArray<TSharedPtr<FJsonValue>>* A;
	if (V->TryGetArray(A)) { for (const auto& X : *A) Walk(X, Out, false); } else if (V->TryGetObject(O))
	{
		for (const auto& P : (*O)->Values) { const FString K(*FString(P.Key)); FString S; if ((K == TEXT("at") || K == TEXT("place") || K == TEXT("to")) && P.Value->TryGetString(S)) Out.AddUnique({(*O)->HasField(TEXT("model")) ? TEXT("car") : K, S}); else Walk(P.Value, Out, false); }
	}
}
void USunsetTest_MissionPlaces::Step(float Dt, float Time)
{
	const FSunsetJson Root = M()->GetData(); TArray<TPair<FString, FString>> L; for (const auto& P : Root.O->Values) if (FString(P.Key) == TEXT("missions")) Walk(P.Value, L, false); int32 Bad = 0, Unknown = 0, Air = 0;
	for (const auto& P : L)
	{
		const FSunsetPlace Written = FSunsetPlace::Resolve(GetWorld(), P.Value), At = Written.Clear(GetWorld(), P.Key == TEXT("car")); if (!At.bOk) { ++Unknown; Note(TEXT("unknown ") + P.Value, TEXT("")); continue; } if (const double Moved = FVector::Dist2D(At.Pos, Written.Pos); Moved > 1) Note(TEXT("moved ") + P.Value, Moved / 100); TArray<FOverlapResult> Hits; const bool bCar = P.Key == TEXT("car"); FHitResult G;
		if (!GetWorld()->LineTraceSingleByObjectType(G, At.Pos + FVector(0, 0, 100), At.Pos - FVector(0, 0, 60), FCollisionObjectQueryParams(ECC_WorldStatic))) { ++Air; Note(TEXT("no ground ") + P.Value, At.Pos.ToString()); }
		const FCollisionShape Shape = bCar ? FCollisionShape::MakeBox(FVector(235, 95, 45)) : FCollisionShape::MakeCapsule(34, 70);
		if (GetWorld()->OverlapMultiByObjectType(Hits, At.Pos + FVector(0, 0, bCar ? 95 : 100), At.Transform().GetRotation(), FCollisionObjectQueryParams(ECC_WorldStatic), Shape)) { ++Bad; Note(P.Key + TEXT(" blocked ") + P.Value, At.Pos.ToString() + TEXT(" by ") + GetNameSafe(Hits[0].GetActor())); }
	}
	Check(L.Num() > 40, FString::Printf(TEXT("%d places in the missions"), L.Num())); Check(Unknown == 0, FString::Printf(TEXT("%d unknown"), Unknown)); Check(Air == 0, FString::Printf(TEXT("%d without ground"), Air)); Check(Bad == 0, FString::Printf(TEXT("%d blocked by walls"), Bad)); Finish();
}

// --- race

void USunsetTest_MissionRace::Begin() { NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz") }; }
void USunsetTest_MissionRace::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); if (Time < 0.5f) return; if (Ms->GetActive().IsNone() && !bStartedRace) { Check(Ms->StartMission(TEXT("gun_batimi_kupasi")), TEXT("the cup starts")); bStartedRace = true; return; }
	if (Ms->GetObjectiveType() != TEXT("race")) { if (RaceTime > 0.f) { Check(false, TEXT("the race ended early: ") + Ms->GetFailReason().ToString()); Finish(); } else Act(Dt); return; }
	if (!Cars.Num()) for (TActorIterator<ASunsetVehicle> It(GetWorld()); It; ++It) if (*It != C()->GetVehicle() && It->GetMode() == ESunsetVehicleMode::Physics && It->GetDriver()) Cars.Add({*It, It->GetActorLocation()});
	if (Ms->GetCountdown() > 0) return;
	// he waits on the beach and only touches a gate now and then, so that the race does not give him up
	const int32 Was = int32(RaceTime * 2) % 80; RaceTime += Dt; const int32 Is = int32(RaceTime * 2) % 80; if (Was != Is) { FVector G; if (Is == 0 && Ms->GetTarget(G)) Drive(G); else if (Is == 1) Drive(FVector(-10000, -24000, 0)); } bool bLog = (Said += Dt) > 10.f; if (bLog) Said = 0.f; int32 K = 0;
	for (FRec& R : Cars) if (ASunsetVehicle* V = R.Car.Get()) { const FVector P = V->GetActorLocation(); R.Metres += float(FVector::Dist2D(P, R.Old)) / 100; R.Old = P; const float S = FMath::Abs(V->GetSpeedKmh()); R.Top = FMath::Max(R.Top, S); if (S < 5.f) R.Slow += Dt; if (bLog) Note(FString::Printf(TEXT("t%.0f car %d"), RaceTime, ++K), FString::Printf(TEXT("%.0f km/h, %.0f m, at %.0f %.0f"), S, R.Metres, P.X / 100, P.Y / 100)); }
	if (RaceTime < 150.f) return; K = 0; for (const FRec& R : Cars) { ++K; Check(R.Metres > 1700.f, FString::Printf(TEXT("rival %d drove %.0f m in 150 s, top %.0f km/h, %.0f s standing, mode %d"), K, R.Metres, R.Top, R.Slow, R.Car.IsValid() ? int32(R.Car->GetMode()) : -1)); Check(R.Slow < 12.f, FString::Printf(TEXT("rival %d did not get stuck"), K)); } Finish();
}

// --- real keys

void USunsetTest_MissionDrive::Begin() { NewGame(); if (USunsetTraffic* T = USunsetTraffic::Get(this)) { T->Density = 0.f; T->ClearArea(FVector::ZeroVector, 100000.f); } }
void USunsetTest_MissionDrive::Play(float Dt)
{
	USunsetMissions* Ms = M(); ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(C()->GetController()); const FString Type = N(Ms->GetObjectiveType()); FSunsetObjective* O = Ms->GetObjective(); if (!PC || !O) return; Press -= Dt; StepAge += Dt;
	if (Ms->GetStep() != AtStep) { AtStep = Ms->GetStep(); StepAge = 0.f; Goal = FVector::ZeroVector; Note(FString::Printf(TEXT("%s step %d at %.0f s"), *N(Ms->GetActive()), AtStep, Running), FString::Printf(TEXT("%s %s, comfort %.2f, time left %.0f"), *Type, *Ms->GetObjectiveText().ToString(), WorstComfort, LeastTime)); }
	if (const ASunsetVehicle* Mine = C()->GetVehicle(); Mine && int32(StepAge / 15.f) != int32((StepAge - Dt) / 15.f)) Note(FString::Printf(TEXT("  %.0f s into step %d"), StepAge, AtStep), FString::Printf(TEXT("%.0f km/h, %.0f m to go, at %.0f %.0f"), Mine->GetSpeedKmh(), (Track.Length() - Pilot.Along) / 100, Mine->GetActorLocation().X / 100, Mine->GetActorLocation().Y / 100));
	const auto Tap = [&](const TCHAR* Key) { if (Press <= 0.f) { Press = 0.8f; PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector, Key); return; } PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); };
	ASunsetVehicle* V = C()->GetVehicle(); FVector T; const bool bT = Ms->GetTarget(T); FSunsetMeter B; if (Ms->GetMeter(B)) WorstComfort = FMath::Min(WorstComfort, B.Value); if (Ms->GetTimeLeft() >= 0.f) LeastTime = FMath::Min(LeastTime, Ms->GetTimeLeft());
	const bool bFootStep = Type == TEXT("talk") || (Type == TEXT("goto") && O->Def.Flag(TEXT("foot")));
	if (V)
	{
		Fastest = FMath::Max(Fastest, V->GetSpeedKmh()); if (Ms->IsTalking() && Type == TEXT("talk")) { Tap(TEXT("enter")); return; }
		if (bFootStep && bT && FVector::Dist2D(T, V->GetActorLocation()) < 6000.f) { if (V->GetSpeedKmh() > 4.f) PC->TestInput(FVector2D(0, -1), FVector2D::ZeroVector); else Tap(TEXT("enter")); return; }
		if (!bT) { PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); return; }
		if (!Goal.Equals(T, 50.f)) { Goal = T; Track.Set(FSunsetTrack::Even(USunsetCity::Get(this)->FindRoutePoints(V->GetActorLocation(), T, V->GetActorForwardVector())), false, 13.5f, 2.4f, 2.2f, true); Pilot.Start(V, &Track, 0.f, 0.f); }
		float Throttle, Steer; Pilot.Think(Dt, Throttle, Steer); PC->TestInput(FVector2D(Steer, FMath::Clamp(Throttle, -0.6f, 0.55f)), FVector2D::ZeroVector); return;
	}
	if (!bT) { PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); return; }
	if (int32(StepAge / 15.f) != int32((StepAge - Dt) / 15.f))	// on foot for long: say where, and what is in the way
	{
		const FVector P = C()->GetActorLocation(), To = (T - P).GetSafeNormal2D(); FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(C()); const bool bHit = GetWorld()->SweepSingleByChannel(H, P, P + To * 150, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(30, 60), Q); const UStaticMeshComponent* K = bHit ? Cast<UStaticMeshComponent>(H.GetComponent()) : nullptr;
		Note(FString::Printf(TEXT("  %.0f s into step %d on foot"), StepAge, AtStep), FString::Printf(TEXT("at %.1f %.1f, target %.1f %.1f, %.1f m, in the way: %s %s"), P.X / 100, P.Y / 100, T.X / 100, T.Y / 100, FVector::Dist2D(T, P) / 100, bHit ? *GetNameSafe(H.GetActor()) : TEXT("nothing"), K ? *GetNameSafe(K->GetStaticMesh()) : TEXT("")));
	}
	const float D = float(FVector::Dist2D(T, C()->GetActorLocation())); const bool bCar = Type == TEXT("enter") || Type == TEXT("aboard") || (Type == TEXT("goto") && !O->Def.Flag(TEXT("foot")));
	if (D < (bCar ? 380.f : 160.f)) { Tap(bCar ? TEXT("enter") : TEXT("interact")); return; } if (bCar && Press > 0.f) return;
	StuckFor = C()->GetVelocity().Size2D() < 60.f ? StuckFor + Dt : 0.f; const float Off = StuckFor > 0.6f ? FMath::Sin(StepAge * 1.3f) * 70.f : 0.f; PC->SetControlRotation(FRotator(-6, (T - C()->GetActorLocation()).Rotation().Yaw + Off, 0)); PC->TestInput(FVector2D(0, 1), FVector2D::ZeroVector);
}
void USunsetTest_MissionDrive::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); USunsetProfile* P = USunsetProfile::Get(this); static const FName Ids[] = { TEXT("eve_donus"), TEXT("narin_yolcu") }; Running += Dt;
	if (Part == 0 && Ms->GetActive() == Ids[0]) { Part = 1; Running = 0.f; }
	else if (Part == 2 && Running > 1.f) { P->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz"), TEXT("gun_batimi_kupasi"), TEXT("golge") }; Go(FSunsetPlace::Resolve(GetWorld(), TEXT("hotel_miramar@0,-3")).Pos); Check(Ms->StartMission(Ids[1]), TEXT("the delicate passenger mission starts")); WorstComfort = 1.f; LeastTime = 999.f; Part = 3; Running = 0.f; }
	else if (Part == 1 || Part == 3)
	{
		const FName Id = Ids[Part / 2]; if (Ms->GetPhase() == ESunsetMissionPhase::Failed) { Check(false, N(Id) + TEXT(" failed: ") + Ms->GetFailReason().ToString()); Finish(); return; }
		if (Ms->GetActive() == Id) { Play(Dt); return; }
		Check(P->IsMissionDone(Id), FString::Printf(TEXT("%s played with real keys in %.0f s, fastest %.0f km/h"), *N(Id), Running, Fastest)); if (Part == 3) { Check(WorstComfort > 0.35f, FString::Printf(TEXT("lowest stomach bar of a careful driver: %.2f"), WorstComfort)); Check(LeastTime > 4.f, FString::Printf(TEXT("smallest time left: %.0f s"), LeastTime)); Finish(); } ++Part; Running = 0.f;
	}
}

// --- wedged in

void USunsetTest_WedgedCar::Step(float Dt, float Time)
{
	T += Dt; ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(C()->GetController()); USunsetTraffic* Cars = USunsetTraffic::Get(this); if (!PC || !Cars) return;
	if (Part == 0 && T > 1.f)
	{
		if (M()->GetPhase() != ESunsetMissionPhase::Free) M()->GiveUp(); Cars->Density = 0.f; const FSunsetPlace At = FSunsetPlace::Resolve(GetWorld(), TEXT("road:marina")); Cars->ClearArea(At.Pos, 6000.f); const FVector Along = FRotator(0, At.Yaw, 0).Vector(), Nose(-Along.Y, Along.X, 0.);
		const auto Put = [&](const TCHAR* Model, const FVector& P, const FVector& Dir, ESunsetVehicleMode Mode) { return ASunsetVehicle::Spawn(GetWorld(), Model, FTransform(Dir.Rotation(), FSunsetPlace::Ground(GetWorld(), P + FVector(0, 0, 40)) + FVector(0, 0, 4)), Mode); };
		Mine = Put(TEXT("meridian"), At.Pos, Nose, ESunsetVehicleMode::Parked); if (!Mine.IsValid()) { Check(false, TEXT("the car is there")); Finish(); return; } Mine->bKeep = Mine->bPlayerOwned = true; const double Gap = Mine->GetExtent().X + 12.;
		Ahead = Put(TEXT("meridian"), At.Pos + Nose * (Gap + Mine->GetExtent().Y), Along, ESunsetVehicleMode::Kinematic); Behind = Put(TEXT("meridian"), At.Pos - Nose * (Gap + Mine->GetExtent().Y), Along, ESunsetVehicleMode::Kinematic); C()->EnterVehicle(Mine.Get(), true); Part = 1; T = 0.f;
	}
	else if (Part == 1) { PC->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); if (T > 1.5f) { From = Mine->GetActorLocation(); Part = 2; T = 0.f; } }
	else if (Part == 2)
	{
		PC->TestInput(FVector2D(0, 1), FVector2D::ZeroVector); const double Went = FVector::Dist2D(Mine->GetActorLocation(), From) / 100.; if (T > 2.5f && T - Dt <= 2.5f) Check(Went < 0.8, FString::Printf(TEXT("at first the cars hold him: %.2f m in 2.5 s"), Went));
		if (T < 9.f) return; Check(Went > 2.5, FString::Printf(TEXT("then they give way: %.1f m in 9 s, now %.0f km/h"), Went, Mine->GetSpeedKmh())); Check(Mine->GetHealth01() > 0.95f, FString::Printf(TEXT("nothing is broken by it: car %.2f"), Mine->GetHealth01())); Finish();
	}
}

// --- pictures

void USunsetTest_MissionLook::Begin() { NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus") }; }
void USunsetTest_MissionLook::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); T += Dt; FVector P; const auto Next = [this] { ++Part; T = 0.f; };
	switch (Part)
	{
	case 0: if (T > 1.f) { for (const FSunsetMissionInfo& I : Ms->GetMissionList()) if (I.Id == TEXT("dort_paket")) { Go(I.Start + FVector(200, -520, 0)); C()->GetController()->SetControlRotation((I.Start + FVector(0, 0, 60) - C()->GetActorLocation()).Rotation()); } Next(); } break;
	case 1: if (T > 4.f) { Shot(TEXT("1_giver")); Next(); } break;
	case 2: if (T > 1.f) { for (const FSunsetMissionInfo& I : Ms->GetMissionList()) if (I.Id == TEXT("dort_paket")) { Go(I.Start + FVector(0, -170, 0)); UseSpot(); } Next(); } break;
	case 3: if (T > 1.6f) { Shot(TEXT("2_dialog_a")); Next(); } break;
	case 4: if (T > 1.2f) { Ms->SkipLine(); Next(); } break;
	case 5: if (T > 1.4f) { Shot(TEXT("3_dialog_b")); Next(); } break;
	case 6: if (T > 0.6f) { Ms->SkipLine(); Next(); } break;
	case 7: if (T > 1.4f) { Shot(TEXT("4_dialog_c")); Next(); } break;
	case 8: if (Ms->GetObjectiveType() == TEXT("enter")) { if (T > 2.f && Ms->GetTarget(P)) { if (T < 90.f) { T = 100.f; C()->GetController()->SetControlRotation((P + FVector(0, 0, 120) - C()->GetActorLocation()).Rotation()); } else if (T > 101.f) { Shot(TEXT("5_car_marker")); Next(); } } } else { Ms->SkipLine(); T = 0.f; } break;
	case 9: if (T > 0.5f && !C()->IsDriving()) C()->EnterVehicle(Ms->Car(TEXT("van")), true); if (T > 3.5f) { Shot(TEXT("6_targets")); Next(); } break;
	case 10: if (T > 0.5f) { Ms->GiveUp(); C()->ExitVehicle(true); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre") }; Ms->StartMission(TEXT("kirmizi_iz")); LastStep = -1; Next(); } break;
	case 11: if (Ms->GetObjectiveType() == TEXT("beat")) { if (Ms->GetTarget(P)) { Go(P + FVector(0, 420, 0)); C()->GetController()->SetControlRotation((P + FVector(0, 0, 90) - C()->GetActorLocation()).Rotation()); } Next(); } else Act(Dt); break;
	case 12: if (T > 2.2f) { Shot(TEXT("7_fight")); Next(); } break;
	case 13: if (T > 1.5f) { Shot(TEXT("8_fight")); Next(); } break;
	case 14: if (T > 0.5f) { Ms->GiveUp(); USunsetProfile::Get(this)->Data->CompletedMissions.Add(TEXT("kirmizi_iz")); Ms->StartMission(TEXT("gun_batimi_kupasi")); LastStep = -1; Next(); } break;
	case 15: if (Ms->GetObjectiveType() == TEXT("race")) { if (T > 1.5f) { Shot(TEXT("9_grid")); Next(); } } else { T = 0.f; Act(Dt); } break;
	case 16: if (T > 8.f) { Shot(TEXT("10_race")); Next(); } break;
	default: if (T > 1.f) { Check(true, TEXT("pictures taken")); Finish(); }
	}
}

void USunsetTest_MissionLookLate::Begin() { NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz"), TEXT("gun_batimi_kupasi"), TEXT("golge") }; }
void USunsetTest_MissionLookLate::Photo(const FVector& At, const FVector& From, float Fov)
{
	if (!Cam) Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->SetFieldOfView(Fov); Cam->GetCameraComponent()->SetConstraintAspectRatio(false); Cam->SetActorLocationAndRotation(At + From, (-From).Rotation()); GetWorld()->GetFirstPlayerController()->SetViewTarget(Cam);
}
void USunsetTest_MissionLookLate::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); T += Dt; const auto Next = [this] { ++Part; T = 0.f; }; const auto Mine = [this] { GetWorld()->GetFirstPlayerController()->SetViewTarget(C()); };
	switch (Part)
	{
	case 0: if (T > 1.f) { Go(FSunsetPlace::Resolve(GetWorld(), TEXT("hotel_miramar@0,-3")).Pos); Ms->StartMission(TEXT("narin_yolcu")); Next(); } break;
	case 1: if (Ms->GetStep() < 2) { T = 0.f; Act(Dt); } else if (T < 0.5f) { if (const ASunsetVehicle* V = Ms->Car(TEXT("sedan"))) Photo(V->GetActorLocation() + FVector(0, 0, 100), V->GetActorQuat().RotateVector(FVector(-60, -430, 70)), 40.f); } else if (T > 2.f)
		{
			Shot(TEXT("1_passenger")); const ASunsetVehicle* V = Ms->Car(TEXT("sedan")); const ASunsetMissionPerson* B = Ms->Person(TEXT("benny")); const double Off = V && B ? FVector::Dist(B->GetMesh()->GetSocketLocation(TEXT("pelvis")), V->GetSeatTransform(3).GetLocation()) : 999;
			Check(B && !B->IsHidden() && Off < 6, FString::Printf(TEXT("Benny sits on the back seat, hips %.1f cm from the seat point"), Off)); Next();
		}
		break;
	case 2: if (T > 0.5f) { if (const ASunsetVehicle* V = Ms->Car(TEXT("sedan"))) Photo(V->GetActorLocation() + FVector(0, 0, 95), V->GetActorQuat().RotateVector(FVector(520, -60, 60)), 24.f); Next(); } break;
	case 3: if (T > 1.5f) { Shot(TEXT("2_windscreen")); Next(); } break;
	case 4: if (T > 0.5f) { Mine(); Ms->GiveUp(); USunsetProfile::Get(this)->Data->CompletedMissions.Add(TEXT("narin_yolcu")); Ms->StartMission(TEXT("son_isik")); LastStep = -1; Next(); } break;
	case 5: { const bool bHale = Ms->GetObjectiveType() == TEXT("talk") && Ms->GetStep() > 5; if (!bHale || Ms->GetTargets().Num()) { T = 0.f; Act(Dt); } else if (T > 1.8f) { Shot(TEXT("3_lighthouse")); Next(); } } break;
	case 6: if (T > 0.5f) { Ms->SkipLine(); Next(); } break;
	case 7: if (T > 1.8f) { Shot(TEXT("4_lighthouse")); Next(); } break;
	case 8: { const ASunsetMissionPerson* L = Ms->Person(TEXT("lola_end")); if (!(L && Ms->GetObjectiveType() == TEXT("talk") && Ms->GetTargets().Num() == 0)) { T = 0.f; Act(Dt); } else if (T > 1.8f) { Shot(TEXT("5_pier")); Next(); } } break;
	case 9: if (T > 0.4f) { Photo(FSunsetPlace::Resolve(GetWorld(), TEXT("pier_end@-3,0")).Pos + FVector(0, 0, 110), FVector(60, 950, 90), 52.f); Next(); } break;
	case 10: if (T > 1.5f) { Shot(TEXT("6_everybody")); Next(); } break;
	default: if (T > 1.f) { Check(true, TEXT("pictures taken")); Finish(); }
	}
}
