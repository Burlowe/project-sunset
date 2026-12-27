#include "QA/UITests.h"
#include "Sunset.h"
#include "AI/SunsetWanted.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Core/SunsetWarmup.h"
#include "Misc/App.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetObjective.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetMap.h"
#include "UI/SunsetMenuKit.h"
#include "UI/SunsetScreens.h"
#include "UI/SunsetStage.h"
#include "UI/SunsetStyle.h"
#include "UI/SunsetUISettings.h"
#include "Vehicles/SunsetVehicle.h"

void USunsetUITest::Begin()
{
	// the runner sleeps while the world is paused, so the steps go on from here
	Started = FPlatformTime::Seconds(); FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float Dt)
	{
		if (FPlatformTime::Seconds() - Started > TimeLimit() + 20.f) { UE_LOG(LogSunset, Error, TEXT("[test] stuck at step %d of %d"), Next, Steps.Num()); FPlatformMisc::RequestExitWithStatus(true, 3); return false; }
		if (!bDone && GetWorld() && GetWorld()->IsPaused()) { Step(Dt, 0.f); if (bDone) UGameplayStatics::SetGamePaused(GetWorld(), false); } return !bDone;
	}));
	FString R; TArray<FString> Sizes; if (FParse::Value(FCommandLine::Get(), TEXT("UIRes="), R, false)) R.ParseIntoArray(Sizes, TEXT(",")); if (!Sizes.Num()) Plan();
	for (const FString& Size : Sizes) { Suffix = TEXT("_") + Size; Then(0.2f, [this, Size] { GetWorld()->GetFirstPlayerController()->ConsoleCommand(TEXT("r.SetRes ") + Size + TEXT("w")); }); Then(1.f, nullptr); Plan(); }
	Then(0.1f, [this] { for (USunsetUITest* P : Parts) { Passed += P->Passed; Failed += P->Failed; Lines.Append(P->Lines); Notes.Append(P->Notes); } });
}

void USunsetTest_UIAll::Plan()
{
	for (UClass* C : { USunsetTest_UIHud::StaticClass(), USunsetTest_UIMenus::StaticClass(), USunsetTest_UIMap::StaticClass(), USunsetTest_UIShops::StaticClass(), USunsetTest_UIMissions::StaticClass(), USunsetTest_UISettings::StaticClass() })
	{
		USunsetUITest* P = NewObject<USunsetUITest>(this, C); P->World = World; P->TestName = C->GetName().RightChop(FCString::Strlen(TEXT("SunsetTest_"))); P->Suffix = Suffix; Parts.Add(P); P->Plan();
		Then(0.3f, [this] { HUD()->CloseAll(); HUD()->ClearWaypoint(); HUD()->Notes.Reset(); HUD()->Titles.Reset(); HUD()->Barks.Reset(); HUD()->Speech = FSunsetHudSpeech(); USunsetProfile::Get(GetWorld())->NewGame(); USunsetWanted::Get(GetWorld())->Clear(); USunsetMissions::Get(GetWorld())->SetLive(false); ASunsetCharacter* Pl = ASunsetCharacter::Get(GetWorld()); if (ASunsetVehicle* V = Pl->GetVehicle()) { Pl->ExitVehicle(true); V->Destroy(); } Pl->Revive(); if (const FSunsetPoi* H = USunsetCity::Get(GetWorld())->FindPoi("player_start")) Pl->PlaceAt(H->Transform.GetLocation(), 0.f); });
		Steps.Append(P->Steps); P->Steps.Reset();
	}
}

void USunsetUITest::Step(float DeltaTime, float Time)
{
	Waited += DeltaTime; if (Next >= Steps.Num()) { Finish(); return; }
	if (Waited >= Steps[Next].Key) { Waited = 0; TFunction<void()> F = Steps[Next++].Value; if (F) F(); }
}
void USunsetUITest::Photo(float Wait, const FString& Name) { Then(Wait, [this, File = Name + Suffix] { Shot(File); }); Then(0.25f, nullptr); }
void USunsetUITest::Key(const FKey& K)
{
	FSlateApplication& S = FSlateApplication::Get();
	if (!FApp::CanEverRender() && !S.GetUserFocusedWidget(0).IsValid()) { if (const TSharedPtr<SunsetUI::SSunsetScreen> Top = HUD()->TopScreen()) Top->HandleKey(K, false); return; }		// without a GPU no widget is ever arranged and none can have the focus: the key goes where Windows would send it, to the open page
	const FKeyEvent E(K, FModifierKeysState(), 0, false, 0, 0); S.ProcessKeyDownEvent(E); S.ProcessKeyUpEvent(E);
}
void USunsetUITest::Mouse(const FVector2D& P, bool bClick)
{
	FSlateApplication& S = FSlateApplication::Get(); FVector2D Size(1600, 900); FVector2D Origin = FVector2D::ZeroVector; if (UGameViewportClient* V = GetWorld()->GetGameViewport()) if (TSharedPtr<SWidget> W = V->GetGameViewportWidget()) { Origin = FVector2D(W->GetTickSpaceGeometry().GetAbsolutePosition()); Size = FVector2D(W->GetTickSpaceGeometry().GetAbsoluteSize()); }
	const FVector2D At = Origin + P * Size, Old = S.GetCursorPos(); S.SetCursorPos(At); S.ProcessMouseMoveEvent(FPointerEvent(0, 0, At, Old, TSet<FKey>(), EKeys::Invalid, 0, FModifierKeysState()));
	if (bClick) { const TSet<FKey> Down = { EKeys::LeftMouseButton }; S.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, 0, At, At, Down, EKeys::LeftMouseButton, 0, FModifierKeysState())); S.ProcessMouseButtonUpEvent(FPointerEvent(0, 0, At, At, TSet<FKey>(), EKeys::LeftMouseButton, 0, FModifierKeysState())); }
}
/** Ends steps of the running mission until one of that type begins; gets into the mission's car where a step asks for it. */
void USunsetUITest::SkipTo(FName Type)
{
	const TSharedRef<bool> bThere = MakeShared<bool>(false);
	for (int32 I = 0; I < 60; ++I) Then(0.02f, [this, Type, bThere, I]
	{
		if (*bThere) { Waited = 1.f; return; } USunsetMissions* M = USunsetMissions::Get(GetWorld()); if (!M->GetObjective()) return; if (M->GetObjectiveType() == Type) { *bThere = true; return; } if (I % 6) return;
		if (M->GetObjectiveType() == "enter") if (ASunsetVehicle* V = M->Car(M->GetObjective()->Def.Name(TEXT("car")))) ASunsetCharacter::Get(GetWorld())->EnterVehicle(V, true);
		if (M->CurrentLine()) M->SkipLine(); M->GetObjective()->State = FSunsetObjective::EState::Done;
	});
}
ASunsetHUD* USunsetUITest::HUD() const { return ASunsetHUD::Get(GetWorld()); }
FName USunsetUITest::Page() const { const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD() ? HUD()->TopScreen() : nullptr; return S ? S->Id() : NAME_None; }

bool USunsetUITest::DownTo(const TCHAR* Label)
{
	for (int32 I = 0; I < 14; ++I) { const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD()->TopScreen(); if (!S) return false; for (const TSharedRef<SunsetUI::SSunsetItem>& X : S->Items) if (X->bChosen && StaticCastSharedRef<SunsetUI::SSunsetButton>(X)->Label == Label) return true; Key(EKeys::Down); } return false;
}

void USunsetTest_UIHud::Plan()
{
	Then(0, [this] { Check(HUD() != nullptr, TEXT("HUD exists")); if (Suffix.IsEmpty()) Check(!HUD()->HudVisible(), TEXT("hidden in test runs until asked")); HUD()->ShowInTest(); Check(HUD()->HudVisible(), TEXT("shown when asked")); });
	Then(0.3f, [this]
	{
		USunsetEvents* E = USunsetEvents::Get(GetWorld()); E->Say(INVTEXT("Lola"), INVTEXT("Şu eski Meridian'ı görüyor musun? Işıkları çalışıyor, gerisi Allah'a emanet. Yağmur başlamadan önce Güney Plajı'na götür."), 30.f);
		E->Notify(INVTEXT("Lola'dan yeni mesaj var"), ESunsetNotify::Info); E->Notify(INVTEXT("İlk aracın artık senin: Halcyon Meridian garajda duruyor, istediğin zaman alabilirsin."), ESunsetNotify::Success); USunsetProfile::Get(GetWorld())->AddMoney(12500, INVTEXT("Yarış ödülü"));
		if (const USunsetCity* C = USunsetCity::Get(GetWorld())) if (const FSunsetPoi* P = C->FindPoi("dealer")) HUD()->SetWaypoint(P->Transform.GetLocation());
	});
	Photo(1.6f, TEXT("foot"));
	Then(0.1f, [this] { USunsetWanted::Get(GetWorld())->SetStars(3); FSunsetDamageEvent D; D.Amount = 55; ASunsetCharacter::Get(GetWorld())->TakeSunsetDamage(D); USunsetEvents::Get(GetWorld())->Notify(INVTEXT("Polis seni arıyor"), ESunsetNotify::Police); USunsetEvents::Get(GetWorld())->Notify(INVTEXT("Dikkat: fırtına yaklaşıyor"), ESunsetNotify::Warning); });
	Photo(0.5f, TEXT("wanted"));
	Then(5.f, [this] { HUD()->ShowTitle(INVTEXT("GÖREV TAMAMLANDI"), INVTEXT("Gün Batımı Teslimatı"), SunsetUI::Gold, 6.f); });
	Photo(1.6f, TEXT("title"));
	Then(5.f, [this] { ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); FVector P = C->GetActorLocation() + C->GetActorForwardVector() * 60.f + C->GetActorRightVector() * 240.f; P.Z -= 90.f; Car = ASunsetVehicle::Spawn(GetWorld(), "strix", FTransform(FRotator(0, C->GetActorRotation().Yaw, 0), P), ESunsetVehicleMode::Parked); });
	Then(0.9f, [this] { ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); if (!C->Focus.IsValid()) C->Focus = Car; const ISunsetInteractable* I = Cast<ISunsetInteractable>(C->Focus.Get()); Check(I != nullptr, TEXT("something to use beside the player: ") + (I ? I->GetInteractionText(C).ToString() : TEXT("-"))); }); Photo(0.5f, TEXT("hint"));
	Then(0.1f, [this] { ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); ASunsetVehicle* V = Car.Get(); Check(V && C->EnterVehicle(V, true), TEXT("player sits in a car")); if (V) V->SetHealth01(0.55f); });
	Photo(2.f, TEXT("car"));
	Then(0.1f, [this] { Note(TEXT("hud_draw_ms"), HUD()->GetHudCostMs()); Check(HUD()->GetHudCostMs() < 1.f, FString::Printf(TEXT("drawing the whole HUD takes %.2f ms"), HUD()->GetHudCostMs())); });
	Then(0.1f, [this] { HUD()->bCinematic = true; }); Photo(0.3f, TEXT("cinematic")); Then(0.1f, [this] { HUD()->bCinematic = false; });
}

void USunsetTest_UIMenus::Plan()
{
	Then(0, [this] { HUD()->ShowInTest(); HUD()->ShowMainMenu(); }); Then(1.2f, [this] { Check(Page() == "main", TEXT("main menu is open")); Check(HUD()->GetStage()->GetMode() == ASunsetStage::EMode::City, TEXT("city camera runs")); });
	Photo(0.2f, TEXT("main")); for (int32 I = 1; I < 5; ++I) { Then(0.05f, [this, I] { HUD()->GetStage()->SetShot(I); }); Photo(2.2f, FString::Printf(TEXT("city%d"), I)); }
	Then(0.1f, [this] { Key(EKeys::Down); Key(EKeys::Down); }); Photo(0.6f, TEXT("main_down"));
	Then(0.1f, [this] { Key(EKeys::Up); Key(EKeys::Enter); }); Then(0.6f, [this] { Check(Page() == "settings", TEXT("Enter opens the settings: ") + Page().ToString()); });
	for (int32 I = 0; I < 4; ++I) { Photo(0.5f, FString::Printf(TEXT("settings%d"), I)); Then(0.05f, [this] { Key(EKeys::E); }); }
	Then(0.3f, [this] { Key(EKeys::Escape); }); Then(0.4f, [this] { Check(Page() == "main", TEXT("Esc goes back")); Key(EKeys::Escape); }); Photo(0.7f, TEXT("confirm"));
	Then(0.1f, [this] { Check(Page() == "confirm", TEXT("Esc on the main menu asks before leaving")); Key(EKeys::Escape); });
	Then(0.3f, [this] { HUD()->StartGame(false); }); Then(0.6f, [this] { Check(Page().IsNone(), TEXT("the game starts without a menu")); Check(!GetWorld()->IsPaused(), TEXT("the world runs")); HUD()->TogglePause(); });
	Then(0.8f, [this] { Check(Page() == "pause", TEXT("pause menu is open")); Check(GetWorld()->IsPaused(), TEXT("pausing pauses the world")); }); Photo(0.1f, TEXT("pause"));
	Then(0.1f, [this] { for (int32 I = 0; I < 5; ++I) Key(EKeys::Down); Key(EKeys::Enter); }); Photo(0.7f, TEXT("controls")); Then(0.1f, [this] { Check(Page() == "controls", TEXT("controls page opens")); Key(EKeys::Escape); });
	Then(0.3f, [this] { Key(EKeys::Escape); }); Then(0.5f, [this] { Check(Page().IsNone() && !GetWorld()->IsPaused(), TEXT("Esc goes on with the game")); const ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(GetWorld()->GetFirstPlayerController()); Check(PC && !PC->InMenu(), TEXT("the controls belong to the player again")); });
}

void USunsetTest_UIMap::Plan()
{
	Then(0, [this] { HUD()->ShowInTest(); HUD()->ToggleMap(); }); Photo(1.f, TEXT("start")); Then(0.1f, [this] { Check(Page() == "map", TEXT("the map is open")); Check(GetWorld()->IsPaused(), TEXT("the world is paused")); Key(EKeys::Tab); Key(EKeys::Tab); Key(EKeys::Tab); });
	Photo(1.2f, TEXT("place")); Then(0.1f, [this] { Key(EKeys::Enter); });
	Then(0.3f, [this] { const FSunsetPoi* P = USunsetCity::Get(GetWorld())->FindPoi("dealer"); Check(HUD()->HasWaypoint() && FVector::Dist2D(HUD()->GetWaypoint(), P->Transform.GetLocation()) < 300.f, TEXT("Enter marks the dealer")); Check(HUD()->GetRoute().Num() > 3, FString::Printf(TEXT("a route leads there: %d points"), HUD()->GetRoute().Num())); });
	Then(0.1f, [this] { FSlateApplication& S = FSlateApplication::Get(); for (int32 I = 0; I < 6; ++I) S.ProcessKeyDownEvent(FKeyEvent(EKeys::Hyphen, FModifierKeysState(), 0, I > 0, 0, 0)); }); Then(0.9f, [this] { FSlateApplication::Get().ProcessKeyUpEvent(FKeyEvent(EKeys::Hyphen, FModifierKeysState(), 0, false, 0, 0)); Key(EKeys::SpaceBar); }); Photo(1.f, TEXT("far"));
	Then(0.1f, [this] { Key(EKeys::X); Check(!HUD()->HasWaypoint(), TEXT("X takes the mark away")); Mouse(FVector2D(0.72, 0.35), true); }); Then(0.4f, [this] { Check(HUD()->HasWaypoint(), TEXT("a click marks a place")); Note(TEXT("clicked"), HUD()->GetWaypoint().ToString()); }); Photo(0.6f, TEXT("click"));
	Then(0.1f, [this] { Key(EKeys::M); }); Then(0.3f, [this] { Check(Page().IsNone() && !GetWorld()->IsPaused(), TEXT("M closes the map")); }); Photo(1.6f, TEXT("minimap"));
}

void USunsetTest_UIShops::Plan()
{
	auto Visit = [this](const TCHAR* Kind) { return [this, Kind] { const FSunsetPoi* P = USunsetCity::Get(GetWorld())->NearestPoi(Kind, FVector::ZeroVector); if (!P) return; ASunsetCharacter::Get(GetWorld())->PlaceAt(P->Transform.GetLocation(), P->Transform.Rotator().Yaw); ShopKind = P->Type; ShopId = P->Id; }; }; auto Enter = [this] { HUD()->OpenShop(ShopKind, ShopId); };
	Then(0, [this] { HUD()->ShowInTest(); USunsetMissions::Get(GetWorld())->SetLive(true); USunsetProfile::Get(GetWorld())->AddMoney(24000); }); Then(0.4f, Visit(TEXT("dealer"))); Then(1.5f, Enter);
	Photo(3.f, TEXT("dealer")); Then(0.1f, [this] { Check(Page() == "shop", TEXT("the dealer is open")); Check(HUD()->GetStage()->GetCar() != nullptr, TEXT("a car stands on the platform")); Key(EKeys::Down); }); Then(0.2f, [this] { Key(EKeys::Right); Key(EKeys::Right); Key(EKeys::Right); }); Photo(1.6f, TEXT("dealer_paint"));
	Then(0.1f, [this] { Key(EKeys::Left); Key(EKeys::Left); Key(EKeys::Left); Key(EKeys::Enter); }); Photo(0.7f, TEXT("dealer_ask")); Then(0.1f, [this] { Check(Page() == "confirm", TEXT("buying a car asks first")); Money = USunsetProfile::Get(GetWorld())->GetMoney(); Key(EKeys::Enter); });
	Then(0.6f, [this] { const USunsetProfile* P = USunsetProfile::Get(GetWorld()); Check(P->Data->Vehicles.Num() == 1 && P->GetMoney() < Money, FString::Printf(TEXT("the car is bought: %d -> %d"), Money, P->GetMoney())); }); Photo(0.4f, TEXT("dealer_bought"));
	Then(0.1f, [this] { for (int32 I = 0; I < 6; ++I) Key(EKeys::Down); }); Photo(1.5f, TEXT("dealer_locked")); Then(0.1f, [this] { Key(EKeys::Escape); }); Then(0.5f, [this] { Check(Page().IsNone(), TEXT("Esc leaves the shop")); Check(HUD()->GetStage()->GetMode() == ASunsetStage::EMode::Off, TEXT("the camera is back at the player")); });
	Then(0.2f, Visit(TEXT("garage"))); Then(1.8f, Enter); Photo(2.f, TEXT("garage")); Then(0.1f, [this] { Key(EKeys::E); }); Photo(1.5f, TEXT("garage_paint")); Then(0.1f, [this] { Key(EKeys::E); }); Photo(1.5f, TEXT("garage_fetch")); Then(0.1f, [this] { Key(EKeys::Escape); });
	Then(0.4f, Visit(TEXT("clothes"))); Then(1.5f, Enter); Photo(2.f, TEXT("clothes")); Then(0.1f, [this] { Key(EKeys::Down); Key(EKeys::Down); }); Photo(0.8f, TEXT("clothes2")); Then(0.1f, [this] { Key(EKeys::Escape); });
	Then(0.4f, Visit(TEXT("market"))); Then(2.f, Enter); Photo(1.2f, TEXT("market")); Then(0.1f, [this] { Key(EKeys::Enter); }); Photo(0.5f, TEXT("market_bought")); Then(0.1f, [this] { Key(EKeys::Escape); });
}

void USunsetTest_UIMissions::Plan()
{
	Then(0, [this] { HUD()->ShowInTest(); USunsetMissions::Get(GetWorld())->SetLive(true); }); Then(1.f, [this] { HUD()->TogglePause(); }); Then(0.4f, [this] { Key(EKeys::Down); Key(EKeys::Down); Key(EKeys::Enter); });
	Photo(1.f, TEXT("list")); Then(0.1f, [this] { Check(Page() == "missions", TEXT("the mission list opens from the pause menu")); for (int32 I = 0; I < 3; ++I) Key(EKeys::Down); }); Photo(0.6f, TEXT("list_locked")); Then(0.1f, [this] { HUD()->CloseAll(); });
	Then(0.3f, [this] { USunsetMissions* M = USunsetMissions::Get(GetWorld()); FName First; for (const FSunsetMissionInfo& I : M->GetMissionList()) if (I.State == ESunsetMissionState::Available) { First = I.Id; break; } Check(M->StartMission(First), TEXT("a mission starts: ") + First.ToString()); }); Photo(1.5f, TEXT("objective"));
	Then(2.f, [this] { HUD()->TogglePause(); }); Photo(0.8f, TEXT("pause")); Then(0.1f, [this] { Key(EKeys::Escape); }); Then(0.3f, [this] { USunsetMissions::Get(GetWorld())->FailMission(INVTEXT("Araba kullanılamaz hâle geldi")); }); Photo(3.2f, TEXT("failed"));
	Then(0.1f, [this] { Check(Page() == "fail", TEXT("the failure page is open")); Key(EKeys::Enter); }); Then(0.6f, [this] { Check(USunsetMissions::Get(GetWorld())->GetPhase() == ESunsetMissionPhase::Running, TEXT("Enter tries again")); USunsetMissions::Get(GetWorld())->Abort(); });
	Then(0.4f, [this] { FSunsetMissionResult R; R.Id = "test"; R.Title = INVTEXT("Gün Batımı Kupası"); R.Money = 5250; R.Seconds = 187; R.bNewBest = true; R.Rows = { { INVTEXT("Sıralama"), INVTEXT("1 / 4") }, { INVTEXT("Hasar"), INVTEXT("%12") } }; USunsetMissions::Get(GetWorld())->OnResult.Broadcast(R); }); Photo(2.f, TEXT("result"));
	// countdown and rows of a race, the choice of the last mission: earlier steps are skipped by hand
	Then(6.f, [this] { USunsetProfile* P = USunsetProfile::Get(GetWorld()); for (const TCHAR* Id : { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz") }) P->Data->CompletedMissions.AddUnique(Id); Check(USunsetMissions::Get(GetWorld())->StartMission("gun_batimi_kupasi"), TEXT("the race mission starts")); }); SkipTo("race");
	Then(0.4f, [this] { Check(USunsetMissions::Get(GetWorld())->GetCountdown() > 0, FString::Printf(TEXT("the countdown runs: %d"), USunsetMissions::Get(GetWorld())->GetCountdown())); }); Photo(0.1f, TEXT("countdown")); Photo(4.f, TEXT("race"));
	Then(0.1f, [this] { USunsetMissions* M = USunsetMissions::Get(GetWorld()); M->Abort(); USunsetProfile* P = USunsetProfile::Get(GetWorld()); for (const TCHAR* Id : { TEXT("gun_batimi_kupasi"), TEXT("golge"), TEXT("narin_yolcu") }) P->Data->CompletedMissions.AddUnique(Id); USunsetWanted::Get(GetWorld())->Clear(); }); Then(0.4f, [this] { Check(USunsetMissions::Get(GetWorld())->StartMission("son_isik"), TEXT("the last mission starts")); }); SkipTo("choose");
	for (int32 I = 0; I < 10; ++I) Then(0.15f, [this] { USunsetMissions* M = USunsetMissions::Get(GetWorld()); if (M->IsTalking()) M->SkipLine(); }); Then(0.8f, [this] { Check(USunsetMissions::Get(GetWorld())->GetChoices().Num() == 2, FString::Printf(TEXT("%d answers are offered"), USunsetMissions::Get(GetWorld())->GetChoices().Num())); }); Photo(0.4f, TEXT("choice")); Then(0.1f, [this] { USunsetMissions::Get(GetWorld())->Abort(); });
	Then(1.f, [this]
	{
		USunsetEvents* E = USunsetEvents::Get(GetWorld()); E->Say(INVTEXT("Kaptan Ruiz"), INVTEXT("Pijamalı hasta yağız şoföre çabucak güvendi: ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ abcçdefgğhıijklmnoöprsştuüvyz âîû. Bu cümle, altyazıların üç satıra bölündüğünü ve hiçbir harfin eksik kalmadığını görmek için bilerek çok uzun tutuldu."), 20.f);
		E->Notify(INVTEXT("Çok uzun bir bildirim: Şükrü Bey'in yağmurlu günde bıraktığı ıslak şemsiye İskele Girişi'nde bulundu, sahibi aranıyor."), ESunsetNotify::Info); for (int32 I = 0; I < 3; ++I) E->Notify(INVTEXT("Aynı bildirim"), ESunsetNotify::Warning);
		const ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); HUD()->Bark(C, INVTEXT("Hey, önüne baksana! Güneş gözüme giriyor."), 10.f);
	});
	Photo(0.8f, TEXT("long"));
}

void USunsetTest_UISettings::Plan()
{
	// the player's own values come back at the end
	Then(0, [this] { USunsetSettings* S = USunsetSettings::Get(); USunsetUISettings* U = USunsetUISettings::Get(); OldFov = S->FieldOfView; OldMusic = S->MusicVolume; OldInvert = S->bInvertY; OldBlur = U->MotionBlur; S->FieldOfView = 85; S->MusicVolume = 0.6f; S->bInvertY = false; U->MotionBlur = 2; HUD()->ShowInTest(); HUD()->TogglePause(); HUD()->Open(SunsetUI::SunsetScreens::Settings()); });
	Then(0.5f, [this] { for (int32 I = 0; I < 5; ++I) Key(EKeys::Down); for (int32 I = 0; I < 7; ++I) Key(EKeys::Right); Check(FMath::IsNearlyEqual(USunsetSettings::Get()->FieldOfView, 92.f), FString::Printf(TEXT("seven steps right: field of view %.0f"), USunsetSettings::Get()->FieldOfView)); Key(EKeys::Down); Key(EKeys::Right); Check(USunsetUISettings::Get()->MotionBlur == 0, TEXT("motion blur turns over to off")); const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlur.Scale")); Check(V && V->GetFloat() == 0.f, TEXT("and the engine follows at once")); });
	Then(0.2f, [this] { Key(EKeys::E); }); Then(0.2f, [this] { Key(EKeys::Down); Key(EKeys::Left); Key(EKeys::Left); Check(FMath::IsNearlyEqual(USunsetSettings::Get()->MusicVolume, 0.5f, 0.001f), FString::Printf(TEXT("music two steps down: %.2f"), USunsetSettings::Get()->MusicVolume)); Key(EKeys::E); });
	Then(0.2f, [this] { Key(EKeys::Down); Key(EKeys::Enter); Check(USunsetSettings::Get()->bInvertY, TEXT("Enter switches the vertical axis")); });
	Then(0.2f, [this]
	{
		// what a new start of the game would read: the file on disk
		FConfigFile F; const FString Path = (FPaths::GeneratedConfigDir() + ANSI_TO_TCHAR(FPlatformProperties::PlatformName())) / TEXT("GameUserSettings.ini"); F.Read(Path); FString Fov, Music, Invert, Blur; F.GetString(TEXT("/Script/Sunset.SunsetSettings"), TEXT("FieldOfView"), Fov); F.GetString(TEXT("/Script/Sunset.SunsetSettings"), TEXT("MusicVolume"), Music); F.GetString(TEXT("/Script/Sunset.SunsetSettings"), TEXT("bInvertY"), Invert); F.GetString(TEXT("/Script/Sunset.SunsetUISettings"), TEXT("MotionBlur"), Blur);
		Note(TEXT("file"), Path); Check(FMath::IsNearlyEqual(FCString::Atof(*Fov), 92.f), TEXT("file: field of view ") + Fov); Check(FMath::IsNearlyEqual(FCString::Atof(*Music), 0.5f, 0.001f), TEXT("file: music ") + Music); Check(Invert.Equals(TEXT("True"), ESearchCase::IgnoreCase), TEXT("file: invert ") + Invert); Check(FCString::Atoi(*Blur) == 0 && !Blur.IsEmpty(), TEXT("file: motion blur ") + Blur);
		USunsetSettings* S = USunsetSettings::Get(); USunsetUISettings* U = USunsetUISettings::Get(); S->FieldOfView = OldFov; S->MusicVolume = OldMusic; S->bInvertY = OldInvert; U->MotionBlur = OldBlur; S->Apply(); U->Save(); HUD()->CloseAll();
	});
}

void USunsetTest_UIRestart::Plan()
{
	Then(0, [this]
	{
		const FString File = FPaths::ProjectSavedDir() / TEXT("ui_restart.txt"); FString Text; USunsetSettings* S = USunsetSettings::Get(); USunsetUISettings* U = USunsetUISettings::Get();
		if (!FFileHelper::LoadFileToString(Text, *File))
		{
			Note(TEXT("run"), TEXT("first: change and save")); FFileHelper::SaveStringToFile(FString::Printf(TEXT("%f %f %d %d"), S->FieldOfView, S->MusicVolume, S->bInvertY, U->SubtitleSize), *File);
			S->FieldOfView = 97; S->MusicVolume = 0.35f; S->bInvertY = !S->bInvertY; U->SubtitleSize = 2; S->Apply(); U->Save(); Check(true, TEXT("saved, now run the test again")); return;
		}
		TArray<FString> V; Text.ParseIntoArray(V, TEXT(" ")); Note(TEXT("run"), TEXT("second: a new process")); if (V.Num() < 4) { Check(false, TEXT("notes of the first run are broken")); return; }
		Check(FMath::IsNearlyEqual(S->FieldOfView, 97.f), FString::Printf(TEXT("field of view after the restart: %.0f"), S->FieldOfView)); Check(FMath::IsNearlyEqual(S->MusicVolume, 0.35f, 0.001f), FString::Printf(TEXT("music after the restart: %.2f"), S->MusicVolume));
		Check(S->bInvertY != (FCString::Atoi(*V[2]) != 0), TEXT("inverted axis after the restart")); Check(U->SubtitleSize == 2, FString::Printf(TEXT("subtitle size after the restart: %d"), U->SubtitleSize));
		S->FieldOfView = FCString::Atof(*V[0]); S->MusicVolume = FCString::Atof(*V[1]); S->bInvertY = FCString::Atoi(*V[2]) != 0; U->SubtitleSize = FCString::Atoi(*V[3]); S->Apply(); U->Save(); IFileManager::Get().Delete(*File);
	});
}

void USunsetTest_UIStart::Plan()
{
	// the test object is made anew with the second world, so what the first one found waits here
	static struct { int32 World = 0, Ok = 0, Bad = 0, Money = 0; TArray<FString> Lines; FVector At; } Keep; const int32 Part = Keep.World++;
	if (Part == 0)
	{
		Then(0, [this] { UGameplayStatics::DeleteGameInSlot(USunsetProfile::Get(GetWorld())->Slot, 0); }); Then(1.f, [this] { Check(Page() == "main", TEXT("the game starts in the main menu")); Check(!HUD()->HudVisible(), TEXT("no HUD over the main menu")); }); Photo(0.5f, TEXT("1_menu"));
		Then(0.1f, [this] { Key(EKeys::Enter); }); Then(2.5f, [this] { Check(Page().IsNone() && HUD()->HudVisible(), TEXT("Enter on Yeni Oyun starts to play")); const FSunsetPoi* H = USunsetCity::Get(GetWorld())->FindPoi("player_start"); const ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); Check(H && FVector::Dist2D(H->Transform.GetLocation(), C->GetActorLocation()) < 400.f, TEXT("the player stands at home")); Check(!C->IsHidden(), TEXT("and can be seen")); }); Photo(0.2f, TEXT("2_play"));
		Then(0.1f, [this] { USunsetProfile::Get(GetWorld())->AddMoney(777); if (const FSunsetPoi* P = USunsetCity::Get(GetWorld())->FindPoi("park")) ASunsetCharacter::Get(GetWorld())->PlaceAt(P->Transform.GetLocation(), 90.f); }); Then(1.5f, [this] { Keep.At = ASunsetCharacter::Get(GetWorld())->GetActorLocation(); Keep.Money = USunsetProfile::Get(GetWorld())->GetMoney(); USunsetMissions* M = USunsetMissions::Get(GetWorld()); if (!M->GetActive().IsNone()) M->Abort(); HUD()->TogglePause(); });
		Then(0.4f, [this] { Check(DownTo(TEXT("Kaydet")), TEXT("the arrow keys reach Kaydet")); Key(EKeys::Enter); Check(USunsetProfile::Get(GetWorld())->HasSave(), TEXT("Kaydet writes the save")); }); Photo(0.5f, TEXT("3_saved"));
		Then(0.1f, [this] { Check(DownTo(TEXT("Ana Menü")), TEXT("and Ana Menü")); Key(EKeys::Enter); }); Then(0.4f, [this] { Check(Page() == "confirm", TEXT("Ana Menü asks first")); Keep.Ok = Passed; Keep.Bad = Failed; Keep.Lines = Lines; Key(EKeys::Enter); }); Then(60.f, [this] { Check(false, TEXT("the world was not loaded again")); });
		return;
	}
	Then(0, [this] { Passed += Keep.Ok; Failed += Keep.Bad; Lines = Keep.Lines; }); Then(1.f, [this] { Check(Page() == "main", TEXT("a fresh world opens with the main menu")); }); Photo(0.5f, TEXT("4_continue")); Then(0.1f, [this] { Key(EKeys::Enter); });
	Then(2.5f, [this]
	{
		const ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); const int32 Now = USunsetProfile::Get(GetWorld())->GetMoney(); Check(Page().IsNone(), TEXT("Enter on Devam Et goes on")); Check(Now == Keep.Money && Now > 777, FString::Printf(TEXT("the money is back: %d"), Now));
		Check(FVector::Dist2D(C->GetActorLocation(), Keep.At) < 300.f, FString::Printf(TEXT("the player is back at his place (%.0f cm off)"), FVector::Dist2D(C->GetActorLocation(), Keep.At)));
	}); Photo(0.2f, TEXT("5_back")); Then(0.1f, [this] { UGameplayStatics::DeleteGameInSlot(USunsetProfile::Get(GetWorld())->Slot, 0); });
}

void USunsetTest_UIFirst::Begin() { bMouse = USunsetTestRunner::Option(TEXT("UIMouse")); UGameplayStatics::DeleteGameInSlot(USunsetProfile::Get(GetWorld())->Slot, 0); }
FName USunsetTest_UIFirst::Page() const { const ASunsetHUD* H = ASunsetHUD::Get(GetWorld()); const TSharedPtr<SunsetUI::SSunsetScreen> S = H ? H->TopScreen() : nullptr; return S ? S->Id() : NAME_None; }
void USunsetTest_UIFirst::Use()
{
	FSlateApplication& S = FSlateApplication::Get(); ++Pressed; if (!bMouse) { const FKeyEvent E(EKeys::Enter, FModifierKeysState(), 0, false, 0, 0); S.ProcessKeyDownEvent(E); S.ProcessKeyUpEvent(E); return; }
	const TSharedPtr<SunsetUI::SSunsetScreen> M = ASunsetHUD::Get(GetWorld())->TopScreen(); if (!M || !M->Items.Num()) return; const FGeometry G = M->Items[0]->GetTickSpaceGeometry(); const FVector2D At(FVector2f(G.GetAbsolutePosition()) + FVector2f(G.GetAbsoluteSize()) * FVector2f(0.3f, 0.5f)), Old = S.GetCursorPos();
	S.SetCursorPos(At); S.ProcessMouseMoveEvent(FPointerEvent(0, 0, At, Old, TSet<FKey>(), EKeys::Invalid, 0, FModifierKeysState())); const TSet<FKey> Down = { EKeys::LeftMouseButton }; S.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, 0, At, At, Down, EKeys::LeftMouseButton, 0, FModifierKeysState())); S.ProcessMouseButtonUpEvent(FPointerEvent(0, 0, At, At, TSet<FKey>(), EKeys::LeftMouseButton, 0, FModifierKeysState()));
}
void USunsetTest_UIFirst::Step(float Dt, float T)
{
	const USunsetWarmup* W = GetWorld()->GetSubsystem<USunsetWarmup>(); const ASunsetCharacter* C = ASunsetCharacter::Get(GetWorld()); ASunsetHUD* H = ASunsetHUD::Get(GetWorld()); Since += Dt; const auto Go = [this](int32 P) { Phase = P; Since = 0.f; };
	switch (Phase)
	{
	case 0: if (W && W->EatsKeys()) { if (Page() == "main" && (Early -= Dt) < 0.f) { Early = 0.25f; Use(); } return; } Note(TEXT("presses against the curtain"), double(Pressed)); Note(TEXT("curtain left when the keys count"), W ? W->GetAlpha() : -1.f); Check(Pressed > 0, TEXT("he pressed while the curtain was there")); Check(Page() == "main", TEXT("and that started nothing")); Shot(TEXT("1_menu_shows")); Go(1); break;
	case 1: if (Since < 0.05f) return; Pressed = 0; Use(); Go(2); break;		// at once, not after a rest
	case 2: if (!Page().IsNone() && Since < 2.f) return; Check(Page().IsNone() && H->HudVisible(), FString::Printf(TEXT("the first press on the visible menu starts the game (%.2f s)"), Since)); From = C->GetActorLocation(); Check(!C->IsAttacking() && !C->IsFighting(), TEXT("he does not punch the air")); { const FKeyEvent E(EKeys::W, FModifierKeysState(), 0, false, 0, 0); FSlateApplication::Get().ProcessKeyDownEvent(E); } Go(3); break;
	case 3: if (Since < 1.5f) return; { const double D = FVector::Dist2D(From, C->GetActorLocation()); Check(D > 250., FString::Printf(TEXT("W walks from the first moment (%.0f cm in 1.5 s)"), D)); Check(!GetWorld()->GetFirstPlayerController()->bShowMouseCursor, TEXT("no mouse pointer over the game")); const FKeyEvent E(EKeys::W, FModifierKeysState(), 0, false, 0, 0); FSlateApplication::Get().ProcessKeyUpEvent(E); } Shot(TEXT("2_walks")); Go(4); break;
	case 4: if (Since < 2.5f) return; Check(!C->GetVelocity().Size2D() || C->GetVelocity().Size2D() < 60., TEXT("and stops when the key is let go")); Shot(TEXT("3_told")); Go(5); break;
	default: if (Since > 0.5f) Finish(); break;
	}
}

void USunsetTest_UICredits::Plan()
{
	auto Choose = [this](const TCHAR* Label) { if (const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD()->TopScreen()) for (const TSharedRef<SunsetUI::SSunsetItem>& I : S->Items) if (StaticCastSharedRef<SunsetUI::SSunsetButton>(I)->Label == Label) { S->Choose(I); return true; } return false; };
	auto Offset = [this]() { const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD()->TopScreen(); return S && S->Id() == "credits" ? SunsetUI::SunsetScreens::CreditsOffset(S.ToSharedRef()) : -1.f; };
	Then(0, [this] { HUD()->ShowInTest(); HUD()->ShowMainMenu(); }); Photo(1.6f, TEXT("main"));
	Then(0.1f, [this, Choose] { Check(Choose(TEXT("Emeği Geçenler")), TEXT("the main menu has a line for the credits")); Key(EKeys::Enter); }); Photo(1.2f, TEXT("top"));
	Then(3.f, [this, Offset] { Check(Page() == "credits", TEXT("Enter opens the credits")); At = Offset(); Check(At > 20.f, FString::Printf(TEXT("the credits roll by themselves: %.0f px"), At)); Key(EKeys::Down); Key(EKeys::Down); });
	Then(1.f, [this, Offset] { const float B = Offset(); Check(B > At + 150.f, FString::Printf(TEXT("the down key scrolls: %.0f px"), B)); At = B; }); Then(1.f, [this, Offset] { Check(FMath::Abs(Offset() - At) < 3.f, TEXT("after a key they stand still")); }); Photo(0.1f, TEXT("middle"));
	Then(0.1f, [this] { for (int32 I = 0; I < 6; ++I) Key(EKeys::PageDown); }); Photo(1.2f, TEXT("end")); Then(0.1f, [this] { Key(EKeys::Escape); }); Then(0.4f, [this] { Check(Page() == "main", TEXT("Esc goes back to the main menu")); HUD()->StartGame(false); });
	Then(0.8f, [this] { HUD()->TogglePause(); }); Photo(1.f, TEXT("pause")); Then(0.1f, [this, Choose] { Check(Choose(TEXT("Emeği Geçenler")), TEXT("the pause menu has the line too")); Key(EKeys::Enter); });
	Then(0.6f, [this] { Check(Page() == "credits", TEXT("the credits open from the pause menu")); Key(EKeys::Escape); }); Then(0.4f, [this] { Check(Page() == "pause", TEXT("Esc goes back to the pause menu")); HUD()->CloseAll(); });
}
