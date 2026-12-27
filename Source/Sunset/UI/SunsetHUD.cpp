#include "UI/SunsetHUD.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetInterfaces.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Missions/SunsetMissions.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "QA/SunsetTest.h"
#include "TimerManager.h"
#include "UI/SunsetHudWidget.h"
#include "UI/SunsetMenuKit.h"
#include "UI/SunsetScreens.h"
#include "UI/SunsetStage.h"
#include "UI/SunsetUISettings.h"
#include "Vehicles/SunsetVehicle.h"
#include "Widgets/Layout/SDPIScaler.h"

#define LOCTEXT_NAMESPACE "SunsetHUD"

/** Times and distances of the HUD logic. */
namespace SunsetUI::Rules
{
	constexpr float WaypointReached = 1600.f, NoteGap = 10.f, RouteEvery = 1.2f, DistrictQuiet = 20.f;
	constexpr int32 MaxNotes = 5;
}

void USunsetUISettings::Apply() const
{
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlur.Scale"))) V->Set(MotionBlur * 0.5f, ECVF_SetByGameSetting);
}

ASunsetHUD::ASunsetHUD() { PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true; }

ASunsetHUD* ASunsetHUD::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr; const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? Cast<ASunsetHUD>(PC->GetHUD()) : nullptr;
}

void ASunsetHUD::BeginPlay()
{
	Super::BeginPlay(); const bool bTest = USunsetTestRunner::IsTestRun() && !USunsetTestRunner::Option(TEXT("SunsetMenuStart")); bShown = !bTest || USunsetTestRunner::Option(TEXT("SunsetHUD"));		// SunsetMenuStart: a test that wants the normal start of the game
	USunsetUISettings::Get()->Apply();
	if (UGameViewportClient* VC = GetWorld()->GetGameViewport())
	{
		// one unit is one pixel of a 1080p screen; narrow windows shrink a little more
		auto Scale = [](const TWeakPtr<SWidget>& Host, float Extra) { TSharedPtr<SWidget> S = Host.Pin(); const FGeometry G = S ? S->GetTickSpaceGeometry() : FGeometry(); const FVector2f A = FVector2f(G.GetAbsoluteSize()); return A.Y > 8.f ? FMath::Max(0.2f, FMath::Min(A.X / 1720.f, A.Y / 1080.f) * Extra / FMath::Max(0.01f, G.Scale)) : 1.f; };
		TSharedRef<SDPIScaler> A = SNew(SDPIScaler)[SAssignNew(Hud, SunsetUI::SSunsetHud, this)]; A->SetDPIScale(TAttribute<float>::CreateLambda([Scale, W = TWeakPtr<SWidget>(A)] { return Scale(W, USunsetUISettings::Get()->HudScale / 100.f); }));
		TSharedRef<SDPIScaler> B = SNew(SDPIScaler)[SAssignNew(Menu, SunsetUI::SSunsetMenuRoot, this)]; B->SetDPIScale(TAttribute<float>::CreateLambda([Scale, W = TWeakPtr<SWidget>(B)] { return Scale(W, 1.f); }));
		A->SetVisibility(EVisibility::SelfHitTestInvisible); B->SetVisibility(EVisibility::SelfHitTestInvisible); HudHost = A; MenuHost = B; VC->AddViewportWidgetContent(A, 5); VC->AddViewportWidgetContent(B, 20);
	}
	Listen(); if (const USunsetProfile* P = USunsetProfile::Get(this)) { MoneyShown = P->GetMoney(); if (P->Data) SeenSave = P->Data->SavedAt; }
	USunsetGameInstance* GI = GetGameInstance<USunsetGameInstance>();
	if (!bTest && GI && !GI->bInGame) { if (USunsetTestRunner::Option(TEXT("SunsetSkipMenu"))) GI->StartGame(false); else GetWorldTimerManager().SetTimerForNextTick(this, &ASunsetHUD::ShowMainMenu); }
}

void ASunsetHUD::ShowInTest(bool bOn) { bShown = bOn; if (!bOn) GAreScreenMessagesEnabled = true; }

void ASunsetHUD::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Menu) Menu->Clear(); if (UGameViewportClient* VC = GetWorld()->GetGameViewport()) { if (HudHost) VC->RemoveViewportWidgetContent(HudHost.ToSharedRef()); if (MenuHost) VC->RemoveViewportWidgetContent(MenuHost.ToSharedRef()); }
	Hud.Reset(); Menu.Reset(); HudHost.Reset(); MenuHost.Reset(); Super::EndPlay(Reason);
}

// ---- events of the world

void ASunsetHUD::Listen()
{
	USunsetEvents* E = USunsetEvents::Get(this); if (!E) return;
	E->OnNotify.AddWeakLambda(this, [this](const FText& Message, ESunsetNotify Kind)
	{
		const FString Text = Message.ToString(); if (Text.IsEmpty() || (FailAge < 0.1f && Text.StartsWith(TEXT("Görev başarısız")))) return;		// the failure page says it already
		if (FSunsetHudNote* Same = Notes.FindByPredicate([&](const FSunsetHudNote& N) { return N.Text == Text && N.Kind == Kind && N.Age < N.Life - 0.5f; })) { ++Same->Count; Same->Age = FMath::Min(Same->Age, 0.4f); return; }
		FSunsetHudNote N; N.Text = Text; N.Kind = Kind; N.Lines = SunsetUI::Wrap(Text, SunsetUI::Font(SunsetUI::EFace::Text, SunsetUI::Small), 298.f); N.Height = 26.f + 24.f * N.Lines.Num(); N.Life = 4.5f + 0.045f * Text.Len(); Notes.Add(N);
		while (Notes.Num() > SunsetUI::Rules::MaxNotes) Notes.RemoveAt(0);
	});
	E->OnSubtitle.AddWeakLambda(this, [this](const FText& Who, const FText& Line, float Seconds) { Speech.Who = Who.ToString(); Speech.Line = Line.ToString(); Speech.Life = FMath::Max(0.5f, Seconds); Speech.Age = 0.f; });
	E->OnMoneyChanged.AddWeakLambda(this, [this](int32 New, int32 Old)
	{
		if (New == Old) { MoneyShown = New; MoneyDelta = 0; MoneyAge = 0.f; return; }
		MoneyDelta = MoneyAge < 2.5f ? MoneyDelta + New - Old : New - Old; MoneyAge = 0.f;
	});
	E->OnPlayerDied.AddWeakLambda(this, [this] { ShowTitle(LOCTEXT("Hospital", "HASTANELİK OLDUN"), LOCTEXT("HospitalSub", "Santa Vela Hastanesi'ne götürülüyorsun"), SunsetUI::Red, 5.f); });
	E->OnPlayerBusted.AddWeakLambda(this, [this] { ShowTitle(LOCTEXT("Busted", "YAKALANDIN"), LOCTEXT("BustedSub", "Santa Vela Polisi seni karakola götürüyor"), SunsetUI::Blue, 5.f); });
	E->OnPlayerRespawned.AddWeakLambda(this, [this] { LastHealth = 1.f; Hurt = 0.f; HurtAge = 99.f; RouteAge = 99.f; });
	E->OnMissionStarted.AddWeakLambda(this, [this](FName) { RouteAge = 99.f; });
	// words of passers-by: the crowd offers OnBark(speaker, text) in newer versions
	auto Hook = [this](auto* Crowd) { if constexpr (requires { Crowd->OnBark; }) if (Crowd) Crowd->OnBark.AddWeakLambda(this, [this](AActor* Who, const FText& Text) { Bark(Who, Text, 2.6f); }); }; Hook(USunsetCrowd::Get(this));
	E->OnMissionFailed.AddWeakLambda(this, [this](FName) { FailAge = 0.f; });
	if (USunsetMissions* M = USunsetMissions::Get(this)) M->OnResult.AddWeakLambda(this, [this](const FSunsetMissionResult& R)
	{
		ShowTitle(LOCTEXT("Passed", "GÖREV TAMAMLANDI"), FText(), SunsetUI::Gold, 7.f); FSunsetHudTitle& T = Titles.Last(); T.Extra = R.Title.ToString();
		if (R.Money > 0) T.Rows.Add({ TEXT("Kazanç"), SunsetUI::Money(R.Money) }); if (R.Seconds > 0.f) T.Rows.Add({ TEXT("Süre"), SunsetUI::Timer(R.Seconds) + (R.bNewBest ? TEXT("  yeni rekor") : TEXT("")) }); for (const auto& Row : R.Rows) T.Rows.Add({ Row.Key.ToString(), Row.Value.ToString() });
	});
}

void ASunsetHUD::Bark(const AActor* Over, const FText& Text, float Seconds)
{
	if (!Over || Text.IsEmpty()) return; Barks.RemoveAll([Over](const FSunsetHudBark& B) { return B.Over == Over || !B.Over.IsValid(); }); if (Barks.Num() > 7) Barks.RemoveAt(0);
	FSunsetHudBark B; B.Over = Over; B.Text = Text.ToString(); B.Life = Seconds; Barks.Add(B);
}

void ASunsetHUD::ShowTitle(const FText& Main, const FText& Sub, const FLinearColor& Color, float Seconds)
{
	FSunsetHudTitle T; T.Main = Main.ToString(); T.Sub = Sub.ToString(); T.Color = Color; T.Life = Seconds; if (Titles.Num() > 2) Titles.SetNum(2); Titles.Add(T); DistrictAge = 99.f;
}

void ASunsetHUD::SetWaypoint(const FVector& Where) { bWaypoint = true; Waypoint = Where; RouteAge = 99.f; UiSound("ui_waypoint"); }

bool ASunsetHUD::GetGoal(FVector& Out, bool* bOutMission) const
{
	// a running mission comes first; the hint where the next one starts gives way to the player's own mark
	const USunsetMissions* M = USunsetMissions::Get(this); FVector T; const bool bTarget = M && M->GetTarget(T), bRunning = M && M->GetPhase() == ESunsetMissionPhase::Running;
	if (bOutMission) *bOutMission = bTarget && (bRunning || !bWaypoint); if (bTarget && (bRunning || !bWaypoint)) { Out = T; return true; }
	if (bWaypoint) Out = Waypoint; return bWaypoint;
}

// ---- every frame

void ASunsetHUD::Tick(float DeltaTime)
{
	SUNSET_MEMORY("HUD");
	Super::Tick(DeltaTime); const float Dt = FMath::Min(DeltaTime, 0.1f); SavingAge += Dt; if (bShown) GAreScreenMessagesEnabled = false;		// no engine messages over the picture; the engine switches them on again by itself
	if (const USunsetProfile* P = USunsetProfile::Get(this); P && P->Data && P->Data->SavedAt != SeenSave) { SeenSave = P->Data->SavedAt; ShowSaving(); }
	if (!GetWorld()->IsPaused()) { TickState(Dt); TickFailure(Dt); if (const USunsetGameInstance* GI = GetGameInstance<USunsetGameInstance>(); GI && GI->bInGame) if (const USunsetProfile* P = USunsetProfile::Get(this); P && P->Data) P->Data->PlaySeconds += Dt; } if (HudVisible() || IsMenuOpen()) TickRoute(Dt);
}

void ASunsetHUD::TickState(float Dt)
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); float Y = 0.f;
	for (FSunsetHudNote& N : Notes) { N.Age += Dt; N.Y = N.Y < 0.f ? Y : FMath::FInterpTo(N.Y, Y, Dt, 10.f); Y += (N.Height + SunsetUI::Rules::NoteGap) * FMath::Clamp((N.Life - N.Age) / 0.4f, 0.f, 1.f); } Notes.RemoveAll([](const FSunsetHudNote& N) { return N.Age >= N.Life; });
	for (FSunsetHudBark& B : Barks) B.Age += Dt; Barks.RemoveAll([](const FSunsetHudBark& B) { return B.Age >= B.Life || !B.Over.IsValid(); });
	Speech.Age += Dt; if (Titles.Num() && (Titles[0].Age += Dt) >= Titles[0].Life) Titles.RemoveAt(0);
	MoneyAge += Dt; HurtAge += Dt; DistrictAge += Dt; if (const USunsetProfile* P = USunsetProfile::Get(this)) { const float M = P->GetMoney(); MoneyShown = FMath::Abs(M - MoneyShown) < 1.f ? M : FMath::FInterpTo(MoneyShown, M, Dt, 7.f); }
	if (!C) return;
	const float Hp = C->GetHealth01(); if (Hp < LastHealth - 0.004f) { Hurt = FMath::Clamp(0.25f + (LastHealth - Hp) * 3.f, 0.f, 1.f); HurtAge = 0.f; } LastHealth = Hp;

	if ((PlaceAge -= Dt) <= 0.f)
	{
		PlaceAge = 0.35f; const FVector Pos = C->GetActorLocation(); const USunsetCity* City = USunsetCity::Get(this);
		if (City && City->bLoaded)
		{
			float Along = 0; const int32 Lane = City->NearestLane(Pos, Along, FVector::ZeroVector, 1600.f); StreetName = Lane != INDEX_NONE ? SunsetUI::StreetName(City->Lanes[Lane].Road) : FString();
			const FSunsetDistrict* Dis = City->DistrictAt(Pos); if (Dis) DistrictName = Dis->Name.ToString();
			if (Dis && Dis->Id != LastDistrict) { const bool bFirst = LastDistrict.IsNone(); LastDistrict = Dis->Id; if ((bFirst || DistrictAge > SunsetUI::Rules::DistrictQuiet) && !Titles.Num() && !bMainMenu) { DistrictTitle = DistrictName; DistrictAge = 0.f; } if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnDistrictEntered.Broadcast(LastDistrict); }
		}
		if (bWaypoint && FVector::Dist2D(Pos, Waypoint) < SunsetUI::Rules::WaypointReached) { ClearWaypoint(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(LOCTEXT("Arrived", "İşaretlediğin yere vardın."), ESunsetNotify::Info); }
	}
	if ((PoliceAge -= Dt) <= 0.f)
	{
		PoliceAge = 0.5f; Police.Reset(); const USunsetWanted* W = USunsetWanted::Get(this);
		if (W && W->GetStars() > 0) for (TActorIterator<APawn> It(GetWorld()); It; ++It) if (const ISunsetDamageable* Who = Cast<ISunsetDamageable>(*It); Who && Who->IsPolice() && !Who->IsDead() && !It->IsHidden() && !(Cast<ASunsetPerson>(*It) && Cast<ASunsetPerson>(*It)->GetVehicle()) && FVector::DistSquared2D(It->GetActorLocation(), C->GetActorLocation()) < FMath::Square(32000.f)) Police.Add(*It);
	}
}

/** The failure page comes a moment after the failure, or when the player is back from hospital or the police. */
void ASunsetHUD::TickFailure(float Dt)
{
	USunsetMissions* M = USunsetMissions::Get(this); if (!M) return; M->bFailScreenHandled = HudVisible(); FailAge += Dt;
	if (HudVisible() && M->GetPhase() == ESunsetMissionPhase::Failed && M->CanRetry() && FailAge > 1.4f && !IsMenuOpen()) { Titles.Reset(); Open(SunsetUI::SunsetScreens::Failed()); }
}

void ASunsetHUD::TickRoute(float Dt)
{
	RouteAge += Dt; FVector Goal; const ASunsetCharacter* C = ASunsetCharacter::Get(this); const USunsetCity* City = USunsetCity::Get(this);
	if (!C || !City || !GetGoal(Goal)) { Route.Reset(); return; }
	if (RouteAge < SunsetUI::Rules::RouteEvery && FVector::DistSquared(Goal, RouteGoal) < FMath::Square(300.f)) return; RouteAge = 0.f; RouteGoal = Goal;
	const AActor* Me = C->GetVehicle() ? static_cast<const AActor*>(C->GetVehicle()) : C; const FVector From = Me->GetActorLocation(); Route.Reset();
	if (const USunsetMissions* M = USunsetMissions::Get(this)) if (TArray<FVector> Way; M->GetWay(Way)) { Route = MoveTemp(Way); Route.Insert(From, 0); return; }
	if (FVector::Dist2D(From, Goal) < 4500.f) return;
	Route = City->FindRoutePoints(From, Goal, C->GetVehicle() ? Me->GetActorForwardVector() : FVector::ZeroVector); if (Route.Num()) { Route.Insert(From, 0); Route.Add(Goal); }
}

// ---- menus

TSharedPtr<SunsetUI::SSunsetScreen> ASunsetHUD::TopScreen() const { return Menu ? Menu->Top() : nullptr; }
float ASunsetHUD::GetHudCostMs() const { return Hud ? Hud->CostMs : 0.f; }
bool ASunsetHUD::IsMenuOpen() const { return Menu && Menu->Num() > 0; }

void ASunsetHUD::UiSound(FName Name, float Volume)
{
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(Name, PlayerOwner && PlayerOwner->PlayerCameraManager ? PlayerOwner->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector, Volume);
}

ASunsetStage* ASunsetHUD::GetStage() { if (!Stage) Stage = GetWorld()->SpawnActor<ASunsetStage>(); return Stage; }

void ASunsetHUD::SetPaused(bool bOn)
{
	if (bOn == bPausedByMenu) return; bPausedByMenu = bOn; UGameplayStatics::SetGamePaused(this, bOn);
}

void ASunsetHUD::Open(TSharedRef<SunsetUI::SSunsetScreen> Screen)
{
	if (!Menu) return; ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(PlayerOwner); if (!bInMenu) { bInMenu = true; if (PC) PC->PushMenu(); }
	if (Screen->PausesGame() && !bMainMenu) SetPaused(true); Menu->Push(Screen);
}

void ASunsetHUD::Back() { if (!Menu) return; Menu->Pop(); if (!Menu->Num()) OnMenuClosed(); }
void ASunsetHUD::CloseAll() { if (!Menu) return; Menu->Clear(); OnMenuClosed(); }

void ASunsetHUD::OnMenuClosed()
{
	SetPaused(false); if (Stage && Stage->GetMode() != ASunsetStage::EMode::Off && !bMainMenu) Stage->Off();
	if (bInMenu) { bInMenu = false; if (ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(PlayerOwner)) PC->PopMenu(); }
}

void ASunsetHUD::ShowMainMenu()
{
	if (!Menu || bMainMenu) return; if (Menu->Num()) CloseAll(); bMainMenu = true; if (USunsetGameInstance* GI = GetGameInstance<USunsetGameInstance>()) GI->bInGame = false;
	GetStage()->ShowCity(); Open(SunsetUI::SunsetScreens::Main());
}

void ASunsetHUD::TogglePause()
{
	if (!Menu || bMainMenu) return; if (Menu->Num()) { if (Menu->Top()->Id() == TEXT("pause")) CloseAll(); return; }
	UiSound("ui_open"); Open(SunsetUI::SunsetScreens::Pause());
}

void ASunsetHUD::ToggleMap()
{
	if (!Menu || bMainMenu) return; if (Menu->Num()) { if (Menu->Top()->Id() == TEXT("map")) Back(); return; }
	UiSound("ui_open"); Open(SunsetUI::SunsetScreens::Map());
}

void ASunsetHUD::OpenShop(FName Kind, FName PoiId) { if (Menu && !Menu->Num() && !bMainMenu) { UiSound("ui_open"); Open(SunsetUI::SunsetScreens::Shop(Kind, PoiId)); } }

void ASunsetHUD::StartGame(bool bContinue)
{
	bMainMenu = false; if (Stage) Stage->Off(); CloseAll(); LastDistrict = NAME_None; DistrictAge = 99.f; Notes.Reset(); Titles.Reset(); Barks.Reset(); Speech = FSunsetHudSpeech(); bWaypoint = false;
	if (USunsetGameInstance* GI = GetGameInstance<USunsetGameInstance>()) GI->StartGame(bContinue);
	if (const USunsetProfile* P = USunsetProfile::Get(this); P && P->Data) SeenSave = P->Data->SavedAt;
	if (PlayerOwner && PlayerOwner->PlayerCameraManager) PlayerOwner->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black);
}

void ASunsetHUD::LeaveToMainMenu()
{
	// a fresh world is the cleanest way back: missions, police and traffic all start over
	if (USunsetGameInstance* GI = GetGameInstance<USunsetGameInstance>()) GI->bInGame = false; CloseAll(); UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
}

#undef LOCTEXT_NAMESPACE
