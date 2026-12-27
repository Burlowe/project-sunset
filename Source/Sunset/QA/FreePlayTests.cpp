#include "QA/FreePlayTests.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetMenuKit.h"
#include "UI/SunsetStage.h"
#include "UI/SunsetUISettings.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetOcean.h"
#include "World/SunsetSky.h"

namespace
{
	double Off(const FVector& A, const FVector& B) { return FVector::Dist2D(A, B); }
	FString Num(double V) { return FString::Printf(TEXT("%.2f"), V); }
}

// ------------------------------------------------------------------ the start of the game
void USunsetTest_QaStart::Story()
{
	static int32 Worlds = 0; if (Worlds++ == 0) First(); else Second();
}
namespace { struct FKept { int32 Ok = 0, Bad = 0, Money = 0, Missions = 0; float Hour = 0.f; FVector At = FVector::ZeroVector; TArray<FString> Lines; TMap<FString, FString> Notes; } Kept_; }

void USunsetTest_QaStart::First()
{
	const auto Moved = [this](const FString& What, float Min, bool bLess = false) { Do([this, What, Min, bLess] { const double D = Off(A, Me()->GetActorLocation()); Check(bLess ? D < Min : D > Min, FString::Printf(TEXT("%s (%.0f cm)"), *What, D)); }); };
	const auto Mark_ = [this] { Do([this] { A = Me()->GetActorLocation(); }); };
	Do([this] { UGameplayStatics::DeleteGameInSlot(USunsetProfile::Get(this)->Slot, 0); }); Until(8.f, TEXT("the game starts in the main menu"), [this] { return Page() == "main"; }); Wait(1.f); Do([this] { Shot(TEXT("01_menu")); Check(!HUD()->HudVisible(), TEXT("no HUD over the menu")); }); Wait(0.2f);
	Type(EKeys::Enter, 1.5f); Do([this] { if (Page() == "confirm") { Tell(TEXT("an old save was there")); Tap(EKeys::Left); Tap(EKeys::Enter); } }); Until(4.f, TEXT("Enter on the first line starts a new game"), [this] { return Page().IsNone() && HUD()->HudVisible(); });
	Do([this] { N0 = Clock; Shot(TEXT("02_first_second")); }); Until(8.f, TEXT("he is told what to do (objective on screen)"), [this] { return !USunsetMissions::Get(this)->GetObjectiveText().IsEmpty(); }); Do([this] { Note(TEXT("objective"), USunsetMissions::Get(this)->GetObjectiveText().ToString()); Check(Heard.ContainsByPredicate([](const FString& S) { return S.Contains(TEXT("W A S D")); }), TEXT("and which keys walk and enter")); }); Wait(2.f); Do([this] { Shot(TEXT("03_told")); }); Wait(0.2f);
	// real keys of the window
	Mark_(); Do([this] { KeyDown(EKeys::W); }); Wait(1.2f); Do([this] { KeyUp(EKeys::W); }); Moved(TEXT("the W key walks"), 250.f); Wait(0.6f); Mark_(); Wait(0.5f); Moved(TEXT("and letting go stops"), 25.f, true);
	Do([this] { KeyDown(EKeys::S); }); Wait(1.2f); Do([this] { KeyUp(EKeys::S); }); Moved(TEXT("S walks back"), 200.f); Wait(0.5f);
	Mark_(); Do([this] { KeyDown(EKeys::LeftShift); KeyDown(EKeys::D); }); Wait(1.f); Do([this] { Check(Me()->IsSprinting(), TEXT("Shift sprints")); KeyUp(EKeys::D); KeyUp(EKeys::LeftShift); }); Moved(TEXT("D goes right"), 200.f); Wait(0.7f);
	Do([this] { N0 = float(Me()->GetActorLocation().Z); Tap(EKeys::SpaceBar); }); Until(1.5f, TEXT("Space jumps"), [this] { return Me()->GetActorLocation().Z > N0 + 25.; }); Wait(1.2f);
	Type(EKeys::LeftControl, 0.6f); Do([this] { Check(Me()->bIsCrouched, TEXT("Ctrl crouches")); }); Type(EKeys::LeftControl, 0.6f); Do([this] { Check(!Me()->bIsCrouched, TEXT("and again stands up")); });
	Do([this] { KeyDown(EKeys::LeftMouseButton); }); Wait(0.1f); Do([this] { KeyUp(EKeys::LeftMouseButton); Check(Me()->IsAttacking(), TEXT("the left button hits")); }); Wait(1.2f); Do([this] { KeyDown(EKeys::RightMouseButton); }); Wait(0.3f); Do([this] { Check(Me()->IsBlocking(), TEXT("the right button guards")); KeyUp(EKeys::RightMouseButton); }); Wait(0.4f);
	Do([this] { N0 = float(Hands()->GetControlRotation().Yaw); for (int32 I = 0; I < 10; ++I) FSlateApplication::Get().OnRawMouseMove(40, 0); }); Wait(0.3f); Do([this] { Note(TEXT("raw mouse 400 counts turned the view by degrees"), FMath::FindDeltaAngleDegrees(N0, float(Hands()->GetControlRotation().Yaw))); });
	// menus in between: the keys must belong to the player again
	for (const TPair<FKey, FString>& P : TArray<TPair<FKey, FString>>{ { EKeys::Escape, TEXT("pause") }, { EKeys::P, TEXT("pause") }, { EKeys::M, TEXT("map") } })
	{
		const FKey K = P.Key; const FString Id = P.Value; Type(K, 0.6f); Do([this, K, Id] { Check(Page() == *Id && GetWorld()->IsPaused(), FString::Printf(TEXT("%s opens the page %s and the game waits"), *K.ToString(), *Id)); Shot(TEXT("04_") + K.ToString()); }); Wait(0.3f); Type(K == EKeys::P ? EKeys::Escape : K, 0.5f); Do([this, K] { Check(Page().IsNone() && !GetWorld()->IsPaused(), K.ToString() + TEXT(" closes it again")); });
		Mark_(); Do([this] { KeyDown(EKeys::W); }); Wait(0.9f); Do([this] { KeyUp(EKeys::W); }); Moved(TEXT("after the page W walks at once"), 120.f); Wait(0.4f);
	}
	Type(EKeys::Escape, 0.5f); for (int32 I = 0; I < 3; ++I) Type(EKeys::Down, 0.08f); Type(EKeys::Enter, 0.4f); Do([this] { Check(!USunsetProfile::Get(this)->HasSave(), TEXT("no save while the first mission runs, the menu says so")); Shot(TEXT("05_no_save")); }); Wait(0.2f); Type(EKeys::Escape, 0.4f); Do([this] { if (!Page().IsNone()) HUD()->CloseAll(); });
	// to the car at his door
	WalkThere(TEXT("finds the way to the Pico"), [this] { FVector T = Me()->GetActorLocation(); USunsetMissions::Get(this)->GetTarget(T); return T; }, 25.f, 330.f); Do([this] { Note(TEXT("hint at the car"), Me()->FindCar() ? Me()->FindCar()->GetInteractionText(Me()).ToString() : TEXT("-")); Shot(TEXT("06_at_car")); }); Wait(0.2f);
	Type(EKeys::F, 0.1f); Until(6.f, TEXT("F gets in"), [this] { return Me()->IsDriving(); }); Do([this] { if (!Me()->IsDriving()) if (ASunsetVehicle* V = Me()->FindCar()) Me()->EnterVehicle(V, true); if (!Me()->IsDriving()) { Check(false, TEXT("no car, the rest makes no sense")); Finish(); } }); Wait(1.6f); Do([this] { Shot(TEXT("07_in_car")); Note(TEXT("objective in the car"), USunsetMissions::Get(this)->GetObjectiveText().ToString()); Check(Heard.ContainsByPredicate([](const FString& S) { return S.Contains(TEXT("W gaz")); }), TEXT("he is told how to drive")); }); Mark_(); Do([this] { KeyDown(EKeys::W); }); Wait(1.6f); Do([this] { KeyUp(EKeys::W); }); Moved(TEXT("W drives off"), 250.f);
	// what a person tries: brake, get out with F, in again
	Do([this] { KeyDown(EKeys::S); }); Until(5.f, TEXT("S brakes"), [this] { return Me()->GetVehicle() && FMath::Abs(Me()->GetVehicle()->GetSpeedKmh()) < 5.f; }); Do([this] { KeyUp(EKeys::S); }); Type(EKeys::F, 0.1f); Until(4.f, TEXT("F gets out"), [this] { return !Me()->IsDriving() && Me()->GetBody() == ESunsetBody::Foot; }); Wait(0.4f); Type(EKeys::E, 0.1f); Until(6.f, TEXT("E at the car gets in as well, as the sign on the screen says"), [this] { return Me()->IsDriving(); });
	Do([this] { FVector T; if (USunsetMissions::Get(this)->GetTarget(T)) SteerTo(T, 58.f); Trip = FTrip(); }); Human(120.f, TEXT("drives to Lola's garage through the traffic"), [this](float, float Dt) { return USunsetMissions::Get(this)->GetObjectiveType() == "talk" || (Drive(Dt, 500.f, true) && false); }); Do([this] { Note(TEXT("first drive"), Trip.Say()); Shot(TEXT("08_garage")); }); Wait(0.3f);
	Type(EKeys::F, 0.2f); Until(5.f, TEXT("gets out at the garage"), [this] { return Me()->GetBody() == ESunsetBody::Foot && !Me()->IsDriving(); }); WalkThere(TEXT("walks to Lola"), [this] { FVector T = Me()->GetActorLocation(); USunsetMissions::Get(this)->GetTarget(T); return T; }, 40.f, 200.f); Do([this] { Note(TEXT("sign at Lola"), Cast<ISunsetInteractable>(Me()->Focus.Get()) ? Cast<ISunsetInteractable>(Me()->Focus.Get())->GetInteractionText(Me()).ToString() : TEXT("none")); }); Type(EKeys::E, 1.f);
	Do([this] { Check(USunsetMissions::Get(this)->IsTalking(), TEXT("E starts the talk")); Shot(TEXT("09_talk")); }); Until(60.f, TEXT("the first mission is done"), [this] { return USunsetProfile::Get(this)->IsMissionDone("eve_donus"); }); Wait(1.6f); Do([this] { Shot(TEXT("10_done")); Note(TEXT("minutes until the first mission was done"), Clock / 60.f); }); Wait(3.f);
	// free for the first time: does somebody tell him what to do next
	Until(25.f, TEXT("somebody calls with the next thing to do"), [this] { return USunsetMissions::Get(this)->GetMessages().Num() > 0; }); Do([this] { FVector G; bool bM = false; Check(HUD()->GetGoal(G, &bM), TEXT("a mark shows where to go next")); });
	Wait(1.f); Type(EKeys::Escape, 0.5f); for (int32 I = 0; I < 3; ++I) Type(EKeys::Down, 0.08f); Type(EKeys::Enter, 0.4f); Do([this] { Check(USunsetProfile::Get(this)->HasSave(), TEXT("Kaydet writes the save")); Shot(TEXT("11_saved")); }); Wait(0.2f); for (int32 I = 0; I < 4; ++I) Type(EKeys::Down, 0.08f); Type(EKeys::Enter, 0.4f);		// "Emeği Geçenler" stands between
	Do([this]
	{
		Check(Page() == "confirm", TEXT("Ana Menü asks first")); const USunsetProfile* P = USunsetProfile::Get(this); Kept_.Money = P->GetMoney(); Kept_.At = Me()->GetActorLocation(); Kept_.Hour = P->Data->Hour; Kept_.Missions = P->Data->CompletedMissions.Num(); Kept_.Ok = Passed; Kept_.Bad = Failed; Kept_.Lines = Lines; Notes.Add(TEXT("said"), FString::Join(Heard, TEXT(" | "))); Kept_.Notes = Notes; ReportLog(); Kept_.Ok = Passed; Kept_.Bad = Failed; Kept_.Lines = Lines; Kept_.Notes.Append(Notes); Tap(EKeys::Enter);
	}); WaitReal(60.f); Do([this] { Check(false, TEXT("the world was not loaded again")); });
}

void USunsetTest_QaStart::Second()
{
	Do([this] { Passed += Kept_.Ok; Failed += Kept_.Bad; Lines = Kept_.Lines; Notes = Kept_.Notes; }); Until(8.f, TEXT("back in the main menu"), [this] { return Page() == "main"; }); Wait(0.8f); Do([this] { Shot(TEXT("12_menu_again")); }); Wait(0.2f); Type(EKeys::Enter, 1.8f);
	Do([this]
	{
		const USunsetProfile* P = USunsetProfile::Get(this); Check(Page().IsNone() && HUD()->HudVisible(), TEXT("Devam Et is the first line")); Check(P->GetMoney() == Kept_.Money, FString::Printf(TEXT("money %d (was %d)"), P->GetMoney(), Kept_.Money)); Check(P->Data->CompletedMissions.Num() == Kept_.Missions, TEXT("finished missions are kept"));
		Check(Off(Me()->GetActorLocation(), Kept_.At) < 200., FString::Printf(TEXT("the same place (%.0f cm off)"), Off(Me()->GetActorLocation(), Kept_.At))); Check(FMath::Abs(USunsetSky::Get(this)->GetHour() - Kept_.Hour) < 0.2f, TEXT("the same hour")); Shot(TEXT("13_continued"));
		const ASunsetVehicle* Own = USunsetShops::Get(this)->GetOwnedCar("pico"); Note(TEXT("own Pico after continuing"), Own ? FString::Printf(TEXT("%.0f m away"), Off(Own->GetActorLocation(), Me()->GetActorLocation()) / 100.) : TEXT("not there")); A = Me()->GetActorLocation(); KeyDown(EKeys::S);		// back: the last one he talked to may stand in front of him
	}); Wait(1.f); Do([this] { KeyUp(EKeys::S); Check(Off(A, Me()->GetActorLocation()) > 60., TEXT("he can walk")); FVector G; Check(HUD()->GetGoal(G), TEXT("the mark of the next mission is there again")); }); Wait(2.f);
}

// ------------------------------------------------------------------ settings
FString USunsetTest_QaSettings::Dump() const
{
	FString S; for (const UObject* O : { static_cast<const UObject*>(USunsetSettings::Get()), static_cast<const UObject*>(USunsetUISettings::Get()) }) for (TFieldIterator<FProperty> It(O->GetClass()); It; ++It) if (It->HasAnyPropertyFlags(CPF_Config)) { FString V; It->ExportText_InContainer(0, V, O, O, nullptr, PPF_None); S += It->GetName() + TEXT("=") + V + TEXT("\n"); }
	if (const UGameUserSettings* U = GEngine->GetGameUserSettings()) S += FString::Printf(TEXT("VSync=%d\nLimit=%.0f\nMode=%d\nSize=%dx%d\n"), U->IsVSyncEnabled(), U->GetFrameRateLimit(), int32(U->GetFullscreenMode()), U->GetScreenResolution().X, U->GetScreenResolution().Y); return S;
}
void USunsetTest_QaSettings::Story()
{
	StartFromMenu(); DropMission(); const FString File = FPaths::ProjectSavedDir() / TEXT("qa_settings.txt"); FString Old; const bool bSecond = FFileHelper::LoadFileToString(Old, *File);
	if (bSecond)
	{
		Do([this, Old, File] { const FString Now = Dump(); TArray<FString> X, Y; Old.ParseIntoArrayLines(X); Now.ParseIntoArrayLines(Y); for (int32 I = 0; I < X.Num(); ++I) Check(Y.IsValidIndex(I) && X[I] == Y[I], FString::Printf(TEXT("kept in a new process: %s%s"), *X[I], Y.IsValidIndex(I) && X[I] != Y[I] ? *(TEXT(", found ") + Y[I]) : TEXT(""))); IFileManager::Get().Delete(*File);
			const float Fov = USunsetSettings::Get()->FieldOfView; Note(TEXT("camera angle now"), FString::Printf(TEXT("%.0f, option %.0f"), Me()->Camera->FieldOfView, Fov)); Check(FMath::Abs(Me()->Camera->FieldOfView - Fov) < 3.f, TEXT("the camera uses the kept field of view"));
			USunsetSettings* S = USunsetSettings::Get(); USunsetUISettings* U = USunsetUISettings::Get(); const USunsetSettings* D = GetDefault<USunsetSettings>(); (void)D; S->MasterVolume = 0.8f; S->MusicVolume = 0.6f; S->EffectsVolume = 0.9f; S->AmbienceVolume = 0.8f; S->MouseSensitivity = 1.f; S->bInvertY = false; S->FieldOfView = 85.f; S->Quality = 2; S->bSubtitles = S->bRadioOn = true; U->MotionBlur = 2; U->SubtitleSize = 1; U->bMapTurns = true; U->HudScale = 100; S->Apply(); U->Save(); if (UGameUserSettings* G = GEngine->GetGameUserSettings()) { G->SetVSyncEnabled(false); G->SetFrameRateLimit(0.f); G->SaveSettings(); } });
		return;
	}
	Type(EKeys::Escape, 0.5f); for (int32 I = 0; I < 4; ++I) Type(EKeys::Down, 0.08f); Type(EKeys::Enter, 0.5f); Do([this] { Check(Page() == "settings", TEXT("Ayarlar opens from the pause page")); });
	// row by row: Right changes something, and something else than before
	for (int32 Tab = 0; Tab < 4; ++Tab)
	{
		const int32 Rows = Tab == 0 ? 7 : Tab == 1 ? 5 : Tab == 2 ? 2 : 4; Do([this, Tab] { Shot(FString::Printf(TEXT("tab%d"), Tab)); }); Wait(0.2f);
		for (int32 R = 0; R < Rows; ++R)
		{
			if (Tab == 0 && R < 2) { Type(EKeys::Down, 0.1f); continue; }	// window mode and size: a test window has none
			Do([this] { Before = { Dump() }; Tap(EKeys::Right); }); Wait(0.25f);
			Do([this, Tab, R] { const FString Now = Dump(); TArray<FString> X, Y; Before[0].ParseIntoArrayLines(X); Now.ParseIntoArrayLines(Y); FString Diff; for (int32 I = 0; I < Y.Num(); ++I) if (X.IsValidIndex(I) && X[I] != Y[I]) Diff += X[I] + TEXT(" -> ") + Y[I] + TEXT("; "); const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD()->TopScreen(); if (Diff.IsEmpty()) { Tap(EKeys::Left); Diff = Dump() != Now ? TEXT("at its end, Left changes it") : TEXT(""); } Check(!Diff.IsEmpty(), FString::Printf(TEXT("page %d row %d: %s"), Tab, R, Diff.IsEmpty() ? TEXT("nothing changes") : *Diff)); }); Wait(0.1f);
			Type(EKeys::Down, 0.1f);
		}
		Type(EKeys::E, 0.35f);
	}
	Do([this]
	{
		const UGameUserSettings* U = GEngine->GetGameUserSettings(); const auto Var = [](const TCHAR* N) { const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N); return V ? V->GetFloat() : -1.f; }; const USunsetSettings* S = USunsetSettings::Get(); Check(int32(Var(TEXT("sg.ShadowQuality"))) == S->Quality && int32(Var(TEXT("sg.GlobalIlluminationQuality"))) == S->Quality, FString::Printf(TEXT("the engine runs at quality %d (shadows %.0f)"), S->Quality, Var(TEXT("sg.ShadowQuality"))));
		Check(FMath::IsNearlyEqual(Var(TEXT("t.MaxFPS")), U->GetFrameRateLimit(), 1.f), FString::Printf(TEXT("frame limit in the engine %.0f, chosen %.0f"), Var(TEXT("t.MaxFPS")), U->GetFrameRateLimit())); Check((Var(TEXT("r.VSync")) > 0.f) == U->IsVSyncEnabled(), TEXT("vertical sync in the engine")); Check(FMath::IsNearlyEqual(Var(TEXT("r.MotionBlur.Scale")), USunsetUISettings::Get()->MotionBlur * 0.5f, 0.01f), FString::Printf(TEXT("motion blur survives the change of quality: %.2f"), Var(TEXT("r.MotionBlur.Scale"))));
	});
	Type(EKeys::Escape, 0.3f); Type(EKeys::Escape, 0.5f); Wait(0.8f); Do([this, File] { Check(Page().IsNone(), TEXT("two times Esc leads back into the game")); Check(FMath::Abs(Me()->Camera->FieldOfView - USunsetSettings::Get()->FieldOfView) < 3.f, FString::Printf(TEXT("the camera follows the field of view: %.0f, chosen %.0f"), Me()->Camera->FieldOfView, USunsetSettings::Get()->FieldOfView)); FFileHelper::SaveStringToFile(Dump(), *File); Note(TEXT("saved"), Dump().Replace(TEXT("\n"), TEXT(" "))); });
	// the vertical axis really turns round
	Do([this] { Me()->GetController()->SetControlRotation(FRotator(0, 0, 0)); Hands()->TestInput(FVector2D::ZeroVector, FVector2D(0, 0.3)); }); Wait(0.4f); Do([this] { const float P = float(FRotator::NormalizeAxis(Hands()->GetControlRotation().Pitch)); Check(USunsetSettings::Get()->bInvertY ? P < -2.f : P > 2.f, FString::Printf(TEXT("mouse forward with the axis %s: view %.0f degrees"), USunsetSettings::Get()->bInvertY ? TEXT("inverted") : TEXT("normal"), P)); });
}

// ------------------------------------------------------------------ getting stuck
void USunsetTest_QaCrawl::Seat(FWalker& W)
{
	const USunsetCity* City = USunsetCity::Get(this); ASunsetCharacter* C = W.C.Get(); if (!C) return; if (C->IsDead()) C->Revive(); const bool bPoi = Rnd.FRand() < 0.2f; const FVector P = bPoi ? City->Pois[Rnd.RandRange(0, City->Pois.Num() - 1)].Transform.GetLocation() : City->WalkNodes[Rnd.RandRange(0, City->WalkNodes.Num() - 1)].Pos; C->PlaceAt(P, Rnd.FRandRange(-180.f, 180.f)); W.Anchor = W.Yard = P; W.AnchorAge = W.YardAge = W.Air = 0.f; W.GoalIn = 0.f; W.Goals = 0;
}
void USunsetTest_QaCrawl::Story()
{
	Do([this]
	{
		if (USunsetTraffic* T = USunsetTraffic::Get(this)) { T->Density = T->ParkedDensity = 0.f; T->ClearArea(FVector::ZeroVector, 200000.f); } if (USunsetCrowd* C = USunsetCrowd::Get(this)) { C->Density = 0.f; C->ClearArea(FVector::ZeroVector, 200000.f); } if (USunsetSky* S = USunsetSky::Get(this)) { S->bPaused = true; S->bAutoWeather = false; }
		int32 N = 48; FParse::Value(FCommandLine::Get(), TEXT("Crew="), N); FActorSpawnParameters Sp; Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		for (int32 I = 0; I < N; ++I) { ASunsetCharacter* C = GetWorld()->SpawnActor<ASunsetCharacter>(FVector(0, 0, 5000 + I * 300), FRotator::ZeroRotator, Sp); if (!C) continue; C->GetCharacterMovement()->bRunPhysicsWithNoController = true; C->SetActorEnableCollision(true); FWalker W; W.C = C; Crew.Add(W); }
		for (FWalker& A_ : Crew) for (FWalker& B : Crew) if (A_.C.IsValid() && B.C.IsValid() && A_.C != B.C) A_.C->MoveIgnoreActorAdd(B.C.Get()); for (FWalker& W : Crew) Seat(W); bGo = true; Began = FPlatformTime::Seconds(); Tell(FString::Printf(TEXT("%d walkers"), Crew.Num()));
	});
	float Real = 200.f; FParse::Value(FCommandLine::Get(), TEXT("CrawlSeconds="), Real); Plan.Add([this, Real](float, float) { return FPlatformTime::Seconds() - Began > Real; });
	Do([this]
	{
		bGo = false; for (const FWalker& W : Crew) if (W.C.IsValid()) Rescues += W.C->TimesFreed; Note(TEXT("walked km"), Metres / 1000.); Note(TEXT("cells of 10 m seen"), double(Seen.Num())); Note(TEXT("hours of walking"), Crew.Num() * Clock / 3600.); Note(TEXT("falls that killed"), double(Died)); Note(TEXT("rescued by the unstuck rule"), double(Rescues)); for (int32 I = 0; I < FMath::Min(60, Holes.Num()); ++I) Note(FString::Printf(TEXT("stuck_%02d"), I), Holes[I]); for (int32 I = 0; I < FMath::Min(40, Yards.Num()); ++I) Note(FString::Printf(TEXT("yard_%02d"), I), Yards[I]); for (int32 I = 0; I < FMath::Min(20, Fell.Num()); ++I) Note(FString::Printf(TEXT("fell_%02d"), I), Fell[I]);
		Check(Holes.Num() == 0, FString::Printf(TEXT("nobody is stuck for good (%d places)"), Holes.Num())); Check(Fell.Num() == 0, FString::Printf(TEXT("nobody falls through the world (%d)"), Fell.Num())); Check(Yards.Num() == 0, FString::Printf(TEXT("yards without a way out: %d"), Yards.Num()));
	});
}
bool USunsetTest_QaCrawl::Closed(const FVector& Feet, float& Area) const
{
	constexpr double Cell = 55.; TMap<FIntPoint, float> Known; TArray<FIntPoint> Open = { FIntPoint(0, 0) }; Known.Add(FIntPoint(0, 0), float(Feet.Z)); FCollisionQueryParams Q(SCENE_QUERY_STAT(BotYard), false); for (const FWalker& W : Crew) if (W.C.IsValid()) Q.AddIgnoredActor(W.C.Get()); if (Me()) Q.AddIgnoredActor(Me()); const UWorld* Wd = GetWorld();
	while (Open.Num() && Known.Num() < 9000)
	{
		const FIntPoint A = Open.Pop(EAllowShrinking::No); const float Z = Known[A]; for (const FIntPoint D : { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) })
		{
			const FIntPoint B = A + D; if (Known.Contains(B)) continue; const FVector P(Feet.X + B.X * Cell, Feet.Y + B.Y * Cell, 0.); bool bOk = false; float Z1 = 0.f;
			for (const float Up : { 45.f, 212.f }) { FHitResult H; if (!Wd->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Z + Up), FVector(P.X, P.Y, Z - 900.), ECC_Pawn, Q) || H.bStartPenetrating || H.ImpactNormal.Z < 0.7) continue; if (Wd->OverlapBlockingTestByChannel(H.ImpactPoint + FVector(0, 0, 96), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(28.f, 86.f), Q)) continue; bOk = true; Z1 = float(H.ImpactPoint.Z); break; }
			// a fence that he can vault: the ground one or two steps behind it
			for (int32 Far = 2; Far <= 3 && !bOk && !Known.Contains(A + D * Far); ++Far)
			{
				const FVector P2(Feet.X + (A + D * Far).X * Cell, Feet.Y + (A + D * Far).Y * Cell, 0.), From(Feet.X + A.X * Cell, Feet.Y + A.Y * Cell, Z + 136.); FHitResult H; if (Wd->SweepSingleByChannel(H, From, FVector(P2.X, P2.Y, From.Z), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(22.f), Q)) break;
				if (!Wd->LineTraceSingleByChannel(H, FVector(P2.X, P2.Y, Z + 45.), FVector(P2.X, P2.Y, Z - 900.), ECC_Pawn, Q) || H.bStartPenetrating || H.ImpactNormal.Z < 0.7 || Wd->OverlapBlockingTestByChannel(H.ImpactPoint + FVector(0, 0, 96), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(28.f, 86.f), Q)) continue; Known.Add(A + D * Far, float(H.ImpactPoint.Z)); Open.Add(A + D * Far); break;
			}
			if (!bOk) continue; if (B.SizeSquared() * Cell * Cell > FMath::Square(2800.)) return false; Known.Add(B, Z1); Open.Add(B);
		}
	}
	Area = Known.Num() * Cell * Cell / 1e4; return Known.Num() < 9000;
}
void USunsetTest_QaCrawl::Watch(float Dt)
{
	Super::Watch(Dt); if (!bGo || Dt <= 0.f) return;
	for (FWalker& W : Crew)
	{
		ASunsetCharacter* C = W.C.Get(); if (!C) continue; const FVector P = C->GetActorLocation(); const FString Here = FString::Printf(TEXT("%.1f, %.1f, %.1f"), P.X / 100., P.Y / 100., C->GetFeet().Z / 100.);
		if (C->IsDead()) { ++Died; Seat(W); continue; } if (P.Z < -900.) { Fell.Add(FString::Printf(TEXT("from %.1f, %.1f"), W.Anchor.X / 100., W.Anchor.Y / 100.)); Tell(TEXT("falls through the world ") + Fell.Last()); Seat(W); continue; }
		Metres += C->GetVelocity().Size2D() * Dt / 100.; Seen.Add(FIntPoint(int32(P.X / 1000.), int32(P.Y / 1000.)));
		if (FVector::Dist(P, W.Anchor) > 160.) { if (FVector::Dist(P, W.Anchor) > 100000.) W.Anchor = P; W.Anchor = P; W.AnchorAge = 0.f; W.Goals = 0; } else W.AnchorAge += Dt; if (Off(P, W.Yard) > 1100.) { W.Yard = P; W.YardAge = 0.f; } else W.YardAge += Dt;
		if (W.AnchorAge > 22.f) { const FString S = FString::Printf(TEXT("%s  %s%s: %s"), *Here, C->GetCharacterMovement()->IsFalling() ? TEXT("hangs in the air, ") : TEXT(""), C->GetBody() != ESunsetBody::Foot ? TEXT("busy") : TEXT("on foot"), *Around(P, 75.f)); Holes.Add(S); Tell(TEXT("STUCK ") + S); Seat(W); continue; }
		if (W.YardAge > 45.f) { float Area = 0.f; if (!Closed(C->GetFeet(), Area) || Area < 3.f) { W.YardAge = 0.f; if (Rnd.FRand() < 0.3f) Seat(W); continue; } const FString S = FString::Printf(TEXT("%s, %.0f m2: %s"), *Here, Area, *Around(P, 300.f)); Yards.Add(S); Tell(TEXT("YARD ") + S); Seat(W); continue; }
		// a person who wants to get somewhere: straight on, a jump, another direction
		if ((W.GoalIn -= Dt) < 0.f || Off(P, W.Goal) < 150.) { ++W.Goals; const bool bTight = W.AnchorAge > 2.f; W.GoalIn = bTight ? Rnd.FRandRange(1.2f, 2.4f) : Rnd.FRandRange(4.f, 14.f); W.Goal = P + FRotator(0, Rnd.FRandRange(-180.f, 180.f), 0).Vector() * Rnd.FRandRange(600.f, 5000.f); W.bSprint = Rnd.FRand() < 0.25f; C->InputAction("sprint", W.bSprint); }
		const FVector D = C->GetActorRotation().UnrotateVector((W.Goal - P).GetSafeNormal2D()); C->InputMove(FVector2D(D.Y, D.X)); if ((W.JumpIn -= Dt) < 0.f) { W.JumpIn = W.AnchorAge > 0.8f ? Rnd.FRandRange(0.7f, 1.6f) : Rnd.FRandRange(3.f, 9.f); if (C->GetVelocity().Size2D() < 200. || Rnd.FRand() < 0.3f) C->InputAction("jump", true); } C->ApplyInput(Dt);
	}
}

// ------------------------------------------------------------------ stealing
void USunsetTest_QaTheft::Steal(int32 Round)
{
	Do([this, Round] { ++Tried; Prey = nullptr; Since = 0.f; Heard.Reset(); USunsetWanted::Get(this)->Clear(); Tell(FString::Printf(TEXT("theft %d"), Round)); });
	// waits at the kerb until a car with a driver comes near, steps in front of it if it does not stop, goes to its door
	Human(60.f, FString::Printf(TEXT("theft %d: takes a car from the traffic"), Round), [this](float T, float Dt)
	{
		ASunsetCharacter* C = Me(); if (C->IsDriving()) { ++Got; Note(FString::Printf(TEXT("theft_%d"), Tried), FString::Printf(TEXT("%s after %.1f s, F pressed %d times"), *C->GetVehicle()->GetSpec().Id.ToString(), T, Pressed)); return true; }
		if (C->GetBody() != ESunsetBody::Foot) { Keys(FVector2D::ZeroVector); return false; } Since += Dt; const FVector P = C->GetActorLocation();
		if (!Prey.IsValid() || Off(Prey->GetActorLocation(), P) > 4500. || !Prey->GetDriver() || Since > 14.f) { Prey = nullptr; double Best = 4000.; for (const FSunsetTrafficCar& X : USunsetTraffic::Get(this)->GetCars()) if (ASunsetVehicle* V = X.Vehicle.Get(); V && X.Driver.IsValid()) { const FVector To = V->GetActorLocation() - P; double S = To.Size2D() + V->GetSpeedKmh() * 40.; if ((V->GetVelocity() | To) > 0.) S += 2000.; if (S < Best) { Best = S; Prey = V; Driver = X.Driver; } } Since = 0.f; if (Prey.IsValid()) Head(Prey->GetActorLocation()); else { Keys(FVector2D::ZeroVector); return false; } }
		const float Kmh = FMath::Abs(Prey->GetSpeedKmh()); const FVector Door = Prey->GetActorLocation() - Prey->GetActorRightVector() * 170. + Prey->GetActorForwardVector() * 40.; const FVector Front = Prey->GetActorLocation() + Prey->GetVelocity() * 1.1 + Prey->GetActorForwardVector() * 620.;
		if (Off(P, Prey->GetActorLocation()) < 430. && Kmh < 18.f) { if (FMath::Fmod(Since, 0.7f) < Dt) { ++Pressed; Press("enter"); } return false; }
		Way = { Kmh > 12.f ? Front : Door }; WayAt = 0; Walk(Dt, 60.f); return false;
	});
	Wait(0.6f); Do([this] { const ASunsetPerson* D = Driver.Get(); Check(Me()->IsDriving() && Me()->GetVehicle()->GetDriver() == Me(), TEXT("he sits at the wheel alone")); Check(D && D->GetVehicle() != Me()->GetVehicle() && Off(D->GetActorLocation(), Me()->GetActorLocation()) < 1500., FString::Printf(TEXT("the driver stands outside: %s"), D ? *D->Describe() : TEXT("gone"))); }); Wait(2.5f); Do([this] { if (const ASunsetPerson* D = Driver.Get()) Note(FString::Printf(TEXT("robbed_%d"), Tried), D->Describe()); Trip = FTrip(); SteerTo(RandomRoad(150.f, 400.f), 70.f); });
	Human(30.f, TEXT("drives off with it"), [this](float T, float Dt) { return Drive(Dt) || T > 22.f; }); Do([this] { Note(FString::Printf(TEXT("getaway_%d"), Tried), Trip.Say()); Note(FString::Printf(TEXT("stars_%d"), Tried), double(USunsetWanted::Get(this)->GetStars())); }); Do([this] { Keys(FVector2D(0, -1)); }); Plan.Add([this](float T, float) { return !Me()->IsDriving() || FMath::Abs(Me()->GetVehicle()->GetSpeedKmh()) < 4.f || T > 5.f; });
	Do([this] { Keys(FVector2D::ZeroVector); Press("enter"); }); Human(6.f, TEXT("gets out again"), [this](float, float) { return !Me()->IsDriving() && Me()->GetBody() == ESunsetBody::Foot; });
}
void USunsetTest_QaTheft::Story()
{
	StartFromMenu(); DropMission(); Do([this] { const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("hotel_flamenca"); Go(P->Transform.TransformPosition(FVector(-300, 0, 0)), float(P->Transform.Rotator().Yaw) + 180.f); }); Wait(8.f); for (int32 I = 1; I <= 4; ++I) Steal(I); Do([this] { Check(Got >= 4, FString::Printf(TEXT("%d of %d thefts work"), Got, Tried)); });
}

// ------------------------------------------------------------------ all cars
void USunsetQaCars::Story()
{
	StartFromMenu(); DropMission(); Do([this] { const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("cafe"); Go(P->Transform.TransformPosition(FVector(-300, 0, 0)), float(P->Transform.Rotator().Yaw) + 180.f); }); Wait(5.f);
	for (const FName Id : Models())
	{
		Do([this, Id]
		{
			USunsetWanted::Get(this)->Clear(); Me()->Heal(100.f); float D = 0.f; const USunsetCity* City = USunsetCity::Get(this); const int32 L = City->NearestLane(Me()->GetActorLocation(), D); FVector Dir; const FVector Here = City->Lanes[L].At(D, &Dir); USunsetTraffic::Get(this)->ClearArea(Here, 1200.f);
			Car = ASunsetVehicle::Spawn(GetWorld(), Id, FTransform(Dir.Rotation(), Here + FVector(0, 0, 10))); if (Car) { Car->bPlayerOwned = Car->bKeep = true; const FVector Out = Car->GetActorTransform().TransformPosition(FVector(40, -330, 0)); Go(Out, float((Here - Out).Rotation().Yaw)); }
		}); Wait(0.8f); Do([this] { Press("enter"); }); Human(8.f, FString::Printf(TEXT("%s: gets in"), *Id.ToString()), [this](float, float) { return Me()->IsDriving(); }); Do([this] { Trip = FTrip(); Goals = 0; SteerTo(RandomRoad(250.f, 700.f), 72.f); });
		Human(100.f, FString::Printf(TEXT("%s: drives about for a minute"), *Id.ToString()), [this](float T, float Dt) { if (!Me()->IsDriving()) return true; if (Drive(Dt)) { ++Goals; SteerTo(RandomRoad(250.f, 700.f), Rnd.FRandRange(55.f, 95.f)); } return T > 70.f; });
		Do([this, Id] { Note(Id.ToString(), FString::Printf(TEXT("%s, %d goals, car health %.2f, own health %.2f, stars %d"), *Trip.Say(), Goals, Car ? Car->GetHealth01() : -1.f, Me()->GetHealth01(), USunsetWanted::Get(this)->GetStars())); Check(Me()->IsDriving(), FString::Printf(TEXT("%s: still driving after 70 s"), *Id.ToString())); Check(Trip.Metres > 450.f, FString::Printf(TEXT("%s: gets %.0f m far"), *Id.ToString(), Trip.Metres)); Check(Trip.Stuck < 9, FString::Printf(TEXT("%s: %d times stuck"), *Id.ToString(), Trip.Stuck)); });
		Do([this] { Me()->ExitVehicle(true); if (Car) Car->Destroy(); Car = nullptr; }); Wait(0.5f);
	}
	Do([this] { for (int32 I = 0; I < Trouble.Num(); ++I) Note(FString::Printf(TEXT("trouble_%02d"), I), Trouble[I]); });
}

// ------------------------------------------------------------------ accidents
void USunsetTest_QaAccidents::Fall(float M)
{
	Do([this, M] { if (Me()->IsDead()) return; Me()->Heal(100.f); const FVector P(20000 + M * 700., -24500, 0); FHitResult H; GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 500), P - FVector(0, 0, 900), ECC_Pawn); const double Z = H.ImpactPoint.Z; if (AActor* B = Block(FVector(P.X, P.Y, Z + M * 100. - 20.), FVector(400, 400, 40))) B->SetLifeSpan(6.f); Go(FVector(P.X, P.Y, Z + M * 100. + 5.), 90.f); }); Wait(0.5f); Do([this] { H0 = Me()->GetHealth01(); bDied = false; Keys(FVector2D(0, 1)); }); Wait(1.1f); Do([this] { Keys(FVector2D::ZeroVector); }); Wait(3.2f);
	Do([this, M] { Note(FString::Printf(TEXT("fall_%.0f_m"), M), FString::Printf(TEXT("health %.2f -> %.2f%s, body %d"), H0, Me()->GetHealth01(), bDied ? TEXT(", dead") : TEXT(""), int32(Me()->GetBody()))); }); Plan.Add([this](float T, float) { return (!Me()->IsDead() && Me()->GetBody() == ESunsetBody::Foot) || T > 9.f; }); Do([this, M] { Check(!Me()->IsDead() && Me()->GetBody() == ESunsetBody::Foot, FString::Printf(TEXT("on his feet again after a fall of %.0f m"), M)); }); Wait(0.6f);
}
void USunsetTest_QaAccidents::Story()
{
	StartFromMenu(); DropMission(); const auto Spawn = [this](FName Id, const FVector& Here, float Yaw) { if (Car) Car->Destroy(); FHitResult H; FVector P = Here; if (GetWorld()->LineTraceSingleByChannel(H, Here + FVector(0, 0, 400), Here - FVector(0, 0, 900), ECC_Pawn)) P = H.ImpactPoint; Car = ASunsetVehicle::Spawn(GetWorld(), Id, FTransform(FRotator(0, Yaw, 0), P + FVector(0, 0, 10))); Car->bPlayerOwned = Car->bKeep = true; Me()->EnterVehicle(Car, true); USunsetTraffic::Get(this)->ClearArea(P, 3000.f); };
	const auto Poi = [this](const TCHAR* Id) { return USunsetCity::Get(this)->FindPoi(Id)->Transform.GetLocation(); }; const auto Alive = [this](const FString& What, float Limit) { Human(Limit, What, [this](float, float) { return !Me()->IsDead() && !Me()->IsDriving() && Me()->GetBody() == ESunsetBody::Foot; }); };
	// falls
	for (const float M : { 3.f, 5.f, 7.f, 9.f, 12.f, 20.f }) Fall(M);
	// on the roof with him inside: he presses gas and turns the wheel
	Do([this, Spawn, Poi] { Me()->Heal(100.f); float D = 0; const USunsetCity* City = USunsetCity::Get(this); const int32 L = City->NearestLane(Poi(TEXT("lighthouse")), D); FVector Dir; const FVector Here = City->Lanes[L].At(D, &Dir); Spawn("meridian", Here, float(Dir.Rotation().Yaw)); }); Wait(1.f); Do([this] { Car->SetActorTransform(FTransform(FRotator(0, Car->GetActorRotation().Yaw, 180), Car->GetActorLocation() + FVector(0, 0, 170)), false, nullptr, ETeleportType::ResetPhysics); }); Wait(1.2f); Do([this] { Check(Car->IsFlipped(), TEXT("the car lies on its roof")); Shot(TEXT("flipped")); Keys(FVector2D(1, 1)); }); Human(12.f, TEXT("gas and steering bring it back onto its wheels"), [this](float, float) { return !Car->IsFlipped() && Car->GetState().Grounded >= 3; }); Wait(0.5f); Do([this] { Mark = Car->GetActorLocation(); Keys(FVector2D(0, 1)); }); Wait(2.f); Do([this] { Check(Off(Mark, Car->GetActorLocation()) > 250., TEXT("and it drives on")); Keys(FVector2D::ZeroVector); }); Wait(1.f);
	// on its roof again, but this time he climbs out at once: then F must turn it over
	Do([this] { Keys(FVector2D(0, -1)); }); Plan.Add([this](float T, float) { return FMath::Abs(Car->GetSpeedKmh()) < 3.f || T > 4.f; }); Do([this] { Keys(FVector2D::ZeroVector); Car->SetActorTransform(FTransform(FRotator(0, Car->GetActorRotation().Yaw, 180), Car->GetActorLocation() + FVector(0, 0, 160)), false, nullptr, ETeleportType::ResetPhysics); Heard.Reset(); }); Wait(0.7f); Do([this] { Press("enter"); }); Alive(TEXT("climbs out of the car on its roof"), 6.f); Wait(1.5f);
	Do([this] { Check(Car->IsFlipped(), FString::Printf(TEXT("nobody inside: it stays on its roof (up %.2f)"), Car->GetActorUpVector().Z)); const ISunsetInteractable* I = Cast<ISunsetInteractable>(Me()->Focus.Get()); Note(TEXT("sign at a car on its roof"), I ? I->GetInteractionText(Me()).ToString() : TEXT("none")); Shot(TEXT("roof")); Press("enter"); }); Human(8.f, TEXT("F turns it back onto its wheels"), [this](float, float) { return !Car->IsFlipped() && Car->GetActorUpVector().Z > 0.8; }); Wait(1.2f); Do([this] { Note(TEXT("health after turning it"), Me()->GetHealth01()); Press("enter"); }); Human(9.f, TEXT("and F gets in again"), [this](float, float) { return Me()->IsDriving(); }); Do([this] { Me()->ExitVehicle(true); });
	// burning with him inside
	Do([this, Spawn, Poi] { float D = 0; const USunsetCity* City = USunsetCity::Get(this); const int32 L = City->NearestLane(Poi(TEXT("park")), D); FVector Dir; const FVector Here = City->Lanes[L].At(D, &Dir); Spawn("pico", Here, float(Dir.Rotation().Yaw)); Heard.Reset(); bDied = false; }); Wait(1.f); Do([this] { Car->SetHealth01(0.095f); Tell(TEXT("the car burns")); Mark = FVector(Clock, 0, 0); }); Wait(0.7f); Do([this] { Shot(TEXT("burning")); Note(TEXT("said when the car burns"), Heard.Num() ? Heard[0] : FString(TEXT("nothing"))); Check(Heard.ContainsByPredicate([](const FString& S) { return S.Contains(TEXT("yanı")); }), TEXT("he is told that the car burns")); }); Wait(1.5f); Do([this] { Press("enter"); }); Alive(TEXT("he gets out of the burning car in time"), 6.f);
	Do([this] { Head(Me()->GetActorLocation() - Car->GetActorForwardVector() * 1600.); HoldSprint(true); }); Human(9.f, TEXT("runs away"), [this](float, float Dt) { return Walk(Dt); }, false); Human(12.f, TEXT("then it blows up"), [this](float, float) { return !Car || Car->IsWrecked(); }); Do([this] { Note(TEXT("seconds from fire to bang"), Clock - Mark.X); Shot(TEXT("bang")); Note(TEXT("health after the bang"), Me()->GetHealth01()); }); Wait(1.f);
	// stays inside
	Do([this, Spawn, Poi] { float D = 0; const USunsetCity* City = USunsetCity::Get(this); const int32 L = City->NearestLane(Poi(TEXT("fuel")), D); FVector Dir; const FVector Here = City->Lanes[L].At(D, &Dir); if (!Me()->IsDead()) Spawn("pico", Here, float(Dir.Rotation().Yaw)); }); Wait(0.8f); Do([this] { if (Car) Car->SetHealth01(0.05f); }); Human(9.f, TEXT("who stays inside dies"), [this](float, float) { return Me()->IsDead(); }); Alive(TEXT("and wakes up at the hospital"), 9.f); Do([this, Poi] { Check(Off(Me()->GetActorLocation(), Poi(TEXT("hospital"))) < 700., TEXT("in front of the hospital")); Shot(TEXT("hospital")); }); Wait(0.3f);
	// into the sea at the beach, and off the end of the pier
	for (const TCHAR* Place : { TEXT("beach_south"), TEXT("pier_end") })
	{
		const FString N = Place; Do([this, Spawn, Poi, N] { Spawn("meridian", N == TEXT("pier_end") ? FMath::Lerp(Poi(TEXT("pier_start")), Poi(TEXT("pier_end")), 0.5) + FVector(0, 0, 130) : Poi(*N) + FVector(0, 800, 60), -90.f); Heard.Reset(); }); Wait(1.f); Do([this] { Note(TEXT("car stands at"), Car->GetActorLocation().ToCompactString()); Keys(FVector2D(0, 1)); }); Human(35.f, N + TEXT(": the car is in the water"), [this](float T, float) { const bool bBack = FMath::Fmod(T, 7.f) > 5.6f && FMath::Abs(Car->GetSpeedKmh()) < 12.f; HeldMove = FVector2D(bBack ? 1. : 0., bBack ? -1. : 1.); Hands()->TestInput(HeldMove, FVector2D::ZeroVector); if (FMath::Fmod(T, 1.f) < 0.017f) Tell(FString::Printf(TEXT("%.0f km/h, height %.0f, flood %.2f"), Car->GetSpeedKmh(), Car->GetActorLocation().Z, Car->GetState().Flood)); return Car->GetState().Flood > 0.05f || Car->IsWrecked(); }); Do([this, N] { Shot(N + TEXT("_1")); Tell(TEXT("water")); Mark = FVector(Clock, 0, 0); });
		// he only sits there and looks: then he must come out by himself, or be told
		Human(25.f, N + TEXT(": comes out of the sinking car"), [this](float T, float) { if (T > 9.f && FMath::Fmod(T, 1.5f) < 0.02f && Me()->IsDriving()) Press("enter"); return !Me()->IsDriving(); }); Do([this, N] { Note(N + TEXT("_seconds_in_the_car"), Clock - Mark.X); Note(N + TEXT("_said"), Heard.Num() ? FString::Join(Heard, TEXT(" | ")) : TEXT("nothing")); Shot(N + TEXT("_2")); }); Wait(2.f); Do([this, N] { Note(N + TEXT("_then"), FString::Printf(TEXT("swimming %d, feet at %.0f cm, health %.2f"), Me()->IsSwimming(), Me()->GetFeet().Z, Me()->GetHealth01())); Shot(N + TEXT("_3")); });
		Do([this] { Head(Me()->GetActorLocation() + FVector(0, 30000, 0)); }); Human(90.f, N + TEXT(": back on land"), [this](float, float Dt) { Walk(Dt); return !Me()->IsSwimming() && Me()->GetCharacterMovement()->IsMovingOnGround() && Me()->GetFeet().Z > -40. && Me()->GetVelocity().Size2D() > 200.; }); Wait(0.5f);
	}
	// on foot off the pier
	Do([this, Poi] { Me()->Heal(100.f); Go(Poi(TEXT("pier_end")) + FVector(0, 200, 10), -90.f); }); Wait(0.6f); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); }); Human(20.f, TEXT("over the railing of the pier into the sea"), [this](float T, float) { if (FMath::Fmod(T, 1.2f) < 0.02f) Hands()->TestInput(FVector2D(0, 1), FVector2D::ZeroVector, "jump"); return Me()->IsSwimming(); }); Do([this] { Shot(TEXT("swims")); });
	Do([this] { Head(Me()->GetActorLocation() + FVector(0, 30000, 0)); }); Human(150.f, TEXT("reaches the shore from the end of the pier"), [this](float, float Dt) { Walk(Dt); return !Me()->IsSwimming() && Me()->GetCharacterMovement()->IsMovingOnGround() && Me()->GetFeet().Z > -40.; }); Do([this] { Note(TEXT("health on the shore"), Me()->GetHealth01()); });
}

// ------------------------------------------------------------------ doors
void USunsetTest_QaDoors::Story()
{
	StartFromMenu(); DropMission(); struct FRoom { const TCHAR* Id; float Deep; }; static const FRoom Rooms[] = { { TEXT("market"), 1300.f }, { TEXT("clothes"), 750.f }, { TEXT("diner"), 700.f }, { TEXT("dealer"), 1000.f }, { TEXT("garage"), 900.f }, { TEXT("police"), 800.f }, { TEXT("club"), 1400.f } };
	Do([this] { USunsetProfile::Get(this)->AddMoney(400); });
	for (const FRoom& R : Rooms)
	{
		const FString N = R.Id; const float Deep = R.Deep; const auto Here = [this, N](double X, double Y) { const FTransform T = USunsetCity::Get(this)->FindPoi(*N)->Transform; return T.TransformPosition(FVector(X, Y, 0)); }; const auto In = [this, N] { const FTransform T = USunsetCity::Get(this)->FindPoi(*N)->Transform; return T.InverseTransformPosition(Me()->GetFeet()); };
		Do([this, Here] { if (Me()->IsDead()) Me()->Revive(); USunsetWanted::Get(this)->Clear(); Go(Here(-450, 260), 0.f); Trouble.Reset(); }); Wait(2.5f);
		// the ring at the door first
		WalkThere(N + TEXT(": to the ring at the door"), [Here] { return Here(-30, 0); }, 12.f, 90.f); Wait(0.3f);
		Do([this, N] { const ISunsetInteractable* I = Cast<ISunsetInteractable>(Me()->Focus.Get()); Note(N + TEXT("_sign"), I ? I->GetInteractionText(Me()).ToString() : TEXT("none")); Cash = USunsetProfile::Get(this)->GetMoney(); Tap(EKeys::E); }); WaitReal(1.2f);
		if (N != TEXT("police"))
		{
			Do([this, N] { Check(Page() == "shop", N + TEXT(": E opens the shop, page ") + Page().ToString()); Shot(N + TEXT("_shop")); }); WaitReal(0.3f);
			if (N == TEXT("market") || N == TEXT("diner") || N == TEXT("club")) { Type(EKeys::Enter, 0.8f); Do([this, N] { if (Page() == "confirm") Tap(EKeys::Enter); }); WaitReal(1.f); Do([this, N] { Note(N + TEXT("_paid"), double(Cash - USunsetProfile::Get(this)->GetMoney())); }); }
			Type(EKeys::Escape, 0.6f); Do([this, N] { Check(Page().IsNone() && !GetWorld()->IsPaused(), N + TEXT(": Esc leaves the shop")); if (!Page().IsNone()) HUD()->CloseAll(); }); Wait(0.6f);
		}
		// into the room
		WalkThere(N + TEXT(": walks in through the door"), [Here, Deep] { return Here(Deep, 0); }, 22.f, 260.f); Do([this, N, In] { const FVector P = In(); Note(N + TEXT("_inside"), FString::Printf(TEXT("%.1f m behind the door, camera %.0f cm from him"), P.X / 100., FVector::Dist(Me()->Camera->GetComponentLocation(), Me()->GetActorLocation()))); Shot(N + TEXT("_inside")); }); Wait(0.3f);
		for (int32 I = 0; I < 3; ++I) WalkThere(N + TEXT(": looks round"), [this, Here, Deep] { return Here(Rnd.FRandRange(0.5f, 1.2f) * Deep, Rnd.FRandRange(-600.f, 600.f)); }, 7.f, 150.f, false, false, false);
		Human(30.f, N + TEXT(": finds the way out"), [this, Here, In, Deep](float T, float Dt) { const FVector P = In(); if (P.X < -250.) return true; if (T < 0.05f || FMath::Fmod(T, 12.f) < 0.02f) { Way = { Here(FMath::Min(P.X, double(Deep)), 0), Here(150, 0), Here(-500, 0) }; WayAt = 0; } Walk(Dt, 100.f); return false; });
		Do([this, N] { if (Trouble.Num()) Note(N + TEXT("_blocked"), FString::Join(Trouble, TEXT(" | "))); });
	}
}

// ------------------------------------------------------------------ own cars
ASunsetVehicle* USunsetTest_QaGarage::Own() const { return USunsetShops::Get(this)->GetOwnedCar("pico"); }
void USunsetTest_QaGarage::Ring(const TCHAR* Poi, bool bPlace)
{
	const FString N = Poi; const auto Spot = [this, N](double X, double Y) { return USunsetCity::Get(this)->FindPoi(*N)->Transform.TransformPosition(FVector(X, Y, 0)); };
	if (bPlace) { Do([this, Spot] { Go(Spot(-450, 200), 0.f); }); Wait(1.5f); } WalkThere(N + TEXT(": to the ring"), [Spot] { return Spot(-30, 0); }, 40.f, 90.f); Wait(0.4f); Type(EKeys::E, 1.f); Do([this, N] { Check(Page() == "shop", N + TEXT(": the page is open")); });
}
void USunsetTest_QaGarage::Story()
{
	StartFromMenu(); DropMission(); Do([this] { USunsetProfile::Get(this)->AddMoney(9750); }); Ring(TEXT("dealer"), true); Do([this] { Shot(TEXT("1_dealer")); Cash = USunsetProfile::Get(this)->GetMoney(); }); Wait(0.3f);
	Type(EKeys::Enter, 0.6f); Do([this] { Check(Page() == "confirm", TEXT("buying a car asks first")); }); Type(EKeys::Enter, 1.f); Do([this] { const USunsetProfile* P = USunsetProfile::Get(this); Check(P->Data->Vehicles.Num() == 1 && Own(), FString::Printf(TEXT("the cheapest car is bought: %d -> %d $"), Cash, P->GetMoney())); }); Type(EKeys::Escape, 0.8f);
	Do([this] { if (!Own()) return; const FVector D = Own()->GetActorLocation() - Me()->GetActorLocation(); Note(TEXT("new car stands"), FString::Printf(TEXT("%.0f m from the door, turned %.0f degrees from his view, %s"), D.Size2D() / 100., FMath::FindDeltaAngleDegrees(Me()->GetController()->GetControlRotation().Yaw, D.Rotation().Yaw), *Around(Own()->GetActorLocation(), 260.f))); Shot(TEXT("2_bought")); });
	WalkThere(TEXT("walks to his new car"), [this] { return Own()->GetActorLocation() - Own()->GetActorRightVector() * 200.; }, 40.f, 260.f); Do([this] { Crimes = 0; }); Type(EKeys::F, 0.1f); Human(8.f, TEXT("gets into his new car"), [this](float, float) { return Me()->IsDriving() && Me()->GetVehicle() == Own(); }); Do([this] { Check(Crimes == 0, TEXT("his own car is no theft")); Trip = FTrip(); SteerTo(USunsetCity::Get(this)->FindPoi("garage")->Transform.GetLocation(), 62.f); });
	Human(170.f, TEXT("drives it to Lola's garage"), [this](float, float Dt) { return Drive(Dt, 1500.f, true); }); Do([this] { Note(TEXT("way to the garage"), Trip.Say()); Note(TEXT("damage on the way"), Own() ? 1.f - Own()->GetHealth01() : -1.f); if (Own() && Own()->GetHealth01() > 0.95f) Own()->SetHealth01(0.8f); }); Type(EKeys::F, 0.1f); Human(6.f, TEXT("gets out"), [this](float, float) { return !Me()->IsDriving() && Me()->GetBody() == ESunsetBody::Foot; });
	Ring(TEXT("garage"), false); Do([this] { Shot(TEXT("3_garage")); Cash = USunsetProfile::Get(this)->GetMoney(); Old = Own() ? Own()->GetPaint() : FLinearColor::White; }); Wait(0.3f); Type(EKeys::Enter, 0.8f); Do([this] { Check(Own() && Own()->GetHealth01() > 0.99f, FString::Printf(TEXT("repaired for %d $"), Cash - USunsetProfile::Get(this)->GetMoney())); Cash = USunsetProfile::Get(this)->GetMoney(); });
	Type(EKeys::E, 0.6f); Type(EKeys::Down, 0.3f); Type(EKeys::Down, 0.3f); Do([this] { Shot(TEXT("4_paint")); }); Type(EKeys::Enter, 0.8f); Do([this] { Check(Own() && !Own()->GetPaint().Equals(Old, 0.01f), FString::Printf(TEXT("painted for %d $"), Cash - USunsetProfile::Get(this)->GetMoney())); }); Type(EKeys::Escape, 0.8f);
	// leaves it far away, broken, and has it brought
	for (const float Health : { 0.5f, 0.f })
	{
		Do([this, Health] { if (ASunsetVehicle* V = Own()) { const FVector P = USunsetCity::Get(this)->FindPoi("market")->Transform.TransformPosition(FVector(-900, 0, 30)); V->SetActorLocation(P, false, nullptr, ETeleportType::ResetPhysics); if (Health > 0.f) V->SetHealth01(Health); else { V->SetHealth01(0.02f); V->SetHealth01(0.f); } } }); Wait(3.f);
		Ring(TEXT("garage"), true); Do([this] { Cash = USunsetProfile::Get(this)->GetMoney(); }); Type(EKeys::E, 0.4f); Type(EKeys::E, 0.6f); Do([this] { Shot(TEXT("5_fetch")); }); Type(EKeys::Enter, 0.9f); Type(EKeys::Escape, 0.8f); Do([this, Health] { const double D = Own() ? Off(Own()->GetActorLocation(), Me()->GetActorLocation()) / 100. : -1.; Check(Own() && D < 60. && !Own()->IsWrecked(), FString::Printf(TEXT("%s: brought to the door for %d $, %.0f m away, health %.2f"), Health > 0.f ? TEXT("left somewhere") : TEXT("a wreck"), Cash - USunsetProfile::Get(this)->GetMoney(), D, Own() ? Own()->GetHealth01() : -1.f)); });
	}
	WalkThere(TEXT("walks to it"), [this] { return Own()->GetActorLocation() - Own()->GetActorRightVector() * 200.; }, 25.f, 280.f); Type(EKeys::F, 0.1f); Human(8.f, TEXT("and gets in"), [this](float, float) { return Me()->IsDriving(); }); Do([this] { KeyDown(EKeys::W); Mark = Me()->GetActorLocation(); }); Wait(2.5f); Do([this] { KeyUp(EKeys::W); Check(Off(Mark, Me()->GetVehicle() ? Me()->GetVehicle()->GetActorLocation() : Mark) > 200., TEXT("it drives")); });
}

// ------------------------------------------------------------------ fists and police
bool USunsetTest_QaFists::Hunt(float Dt)
{
	ASunsetCharacter* C = Me(); if (C->GetBody() != ESunsetBody::Foot) { Keys(FVector2D::ZeroVector); return false; } const FVector P = C->GetActorLocation(); BlowIn -= Dt;
	if (!Prey.IsValid() || Prey->IsDead() || Prey->GetState() == ESunsetPersonState::Ragdoll || Off(Prey->GetActorLocation(), P) > 2600.) { if (Prey.IsValid() && (Prey->IsDead() || Prey->GetState() == ESunsetPersonState::Ragdoll)) ++Down; Prey = nullptr; double Best = 4500.; for (ASunsetPerson* X : USunsetCrowd::Get(this)->GetPeople()) if (X && !X->IsDead() && !X->IsPolice() && X->GetState() != ESunsetPersonState::InCar && X->GetState() != ESunsetPersonState::Ragdoll && X->GetState() != ESunsetPersonState::Flee) if (const double D = Off(X->GetActorLocation(), P); D < Best && FMath::Abs(X->GetActorLocation().Z - P.Z) < 120. && X->GetState() != ESunsetPersonState::Sit) { Best = D; Prey = X; } if (!Prey.IsValid()) { Keys(FVector2D::ZeroVector); return false; } Head(Prey->GetActorLocation()); }
	States.FindOrAdd(FString::FromInt(int32(Prey->GetState())))++; const double D = Off(Prey->GetActorLocation(), P); if (D < 150.) { LookTowards(Prey->GetActorLocation(), Dt); HeldMove = FVector2D::ZeroVector; Hands()->TestInput(HeldMove, MouseWish); if (BlowIn <= 0.f) { BlowIn = Rnd.FRandRange(0.35f, 0.7f); ++Blows; Press("attack"); } return true; }
	Way = { Prey->GetActorLocation() }; WayAt = 0; HoldSprint(D > 600.); Walk(Dt, 100.f); return false;
}
void USunsetTest_QaFists::Story()
{
	StartFromMenu(); DropMission(); Do([this] { const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("hotel_flamenca"); Go(P->Transform.TransformPosition(FVector(-350, 0, 0)), 0.f); USunsetProfile::Get(this)->AddMoney(600); }); Wait(7.f);
	Human(70.f, TEXT("hits people until the police want him"), [this](float, float Dt) { Hunt(Dt); return USunsetWanted::Get(this)->GetStars() > 0 || Me()->IsDead(); }); Do([this] { FString S; for (const auto& X : States) S += FString::Printf(TEXT("state %s %d, "), *X.Key, X.Value); Note(TEXT("fight"), FString::Printf(TEXT("%d blows, %d down, own health %.2f, %s"), Blows, Down, Me()->GetHealth01(), *S)); Kept[0] = Clock; Kept[1] = float(USunsetProfile::Get(this)->GetMoney()); Shot(TEXT("fight")); });
	Human(80.f, TEXT("stands still and is arrested"), [this](float T, float Dt)
	{
		Keys(FVector2D::ZeroVector); if (FMath::Fmod(T, 5.f) < Dt) { FString S; for (TActorIterator<APawn> It(GetWorld()); It; ++It) if (const ISunsetDamageable* P = Cast<ISunsetDamageable>(*It); P && P->IsPolice()) { const FVector D = It->GetActorLocation() - Me()->GetActorLocation(); S += FString::Printf(TEXT(" %s %.0f m (%.0f km/h)"), It->IsA<ASunsetVehicle>() ? TEXT("car") : TEXT("officer"), D.Size2D() / 100., It->GetVelocity().Size() * 0.036); } Tell(FString::Printf(TEXT("waits, stars %d, seen %d, search %.2f, police:%s"), USunsetWanted::Get(this)->GetStars(), USunsetWanted::Get(this)->IsSeen(), USunsetWanted::Get(this)->GetSearch01(), *S)); }
		return bBusted || (T > 25.f && USunsetWanted::Get(this)->GetStars() == 0);
	}); Do([this] { Note(TEXT("seconds from the first star to the arrest"), Clock - Kept[0]); }); Wait(1.2f); Do([this] { Shot(TEXT("arrest")); }); Human(12.f, TEXT("stands in front of the station"), [this](float, float) { return !Me()->IsArrested() && Off(Me()->GetActorLocation(), USunsetCity::Get(this)->FindPoi("police")->Transform.GetLocation()) < 900.; });
	Wait(1.5f); Do([this] { Note(TEXT("fine"), Kept[1] - USunsetProfile::Get(this)->GetMoney()); Check(USunsetWanted::Get(this)->GetStars() == 0, TEXT("no stars any more")); Mark = Me()->GetActorLocation(); Shot(TEXT("station")); Keys(FVector2D(0, 1)); }); Wait(1.5f); Do([this] { Check(Off(Mark, Me()->GetActorLocation()) > 150., FString::Printf(TEXT("he can walk away (%.0f cm)"), Off(Mark, Me()->GetActorLocation()))); Keys(FVector2D::ZeroVector); });
	// a longer brawl: how much can he take, does he die, does he come back
	Do([this] { const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("theater"); Go(P->Transform.TransformPosition(FVector(-250, 0, 0)), 0.f); Blows = Down = 0; States.Reset(); Prey = nullptr; bDied = bBusted = false; USunsetWanted::Get(this)->Clear(); }); Wait(6.f); Do([this] { Kept[2] = Clock; }); Human(75.f, TEXT("fights on whatever comes"), [this](float T, float Dt) { Hunt(Dt); Kept[3] = FMath::Max(Kept[3], float(USunsetWanted::Get(this)->GetStars())); return bDied || bBusted || T > 70.f; });
	Do([this] { Note(TEXT("brawl"), FString::Printf(TEXT("%.0f s, %d blows, %d down, stars up to %.0f, health %.2f, %s"), Clock - Kept[2], Blows, Down, Kept[3], Me()->GetHealth01(), bDied ? TEXT("dead") : bBusted ? TEXT("arrested") : TEXT("on his feet"))); }); Human(14.f, TEXT("back in the game"), [this](float, float) { return !Me()->IsDead() && !Me()->IsArrested() && Me()->GetBody() == ESunsetBody::Foot; });
	// flees from the police on foot
	Do([this] { USunsetWanted::Get(this)->Clear(); bDied = bBusted = false; Kept[4] = Clock; Kept[5] = 0.f; Prey = nullptr; }); Human(60.f, TEXT("wanted once more"), [this](float, float Dt) { Hunt(Dt); return USunsetWanted::Get(this)->GetStars() > 0 || bDied; }); Do([this] { Kept[4] = Clock; Head(RandomRoad(200.f, 500.f), true, true); });
	Human(100.f, TEXT("runs from the police: free, arrested or dead within 100 s"), [this](float, float Dt) { if (Walk(Dt, 300.f)) Head(RandomRoad(200.f, 500.f), true, true); return USunsetWanted::Get(this)->GetStars() == 0 || bBusted || bDied; }); Do([this] { Note(TEXT("flight on foot"), FString::Printf(TEXT("%.0f s, %s"), Clock - Kept[4], bBusted ? TEXT("arrested") : bDied ? TEXT("dead") : USunsetWanted::Get(this)->GetStars() ? TEXT("still wanted") : TEXT("got away"))); });
}

// ------------------------------------------------------------------ day and night
void USunsetTest_QaDay::Story()
{
	StartFromMenu(); DropMission(); Do([this] { USunsetSky* S = USunsetSky::Get(this); S->DayMinutes = 5.f; S->bAutoWeather = false; const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("cafe"); Go(P->Transform.TransformPosition(FVector(-250, 0, 0)), 0.f); }); Wait(4.f);
	static const ESunsetWeather W[] = { ESunsetWeather::Clear, ESunsetWeather::PartlyCloudy, ESunsetWeather::Overcast, ESunsetWeather::Rain, ESunsetWeather::Storm, ESunsetWeather::Rain, ESunsetWeather::Overcast, ESunsetWeather::Clear };
	for (int32 I = 0; I < 8; ++I)
	{
		const ESunsetWeather X = W[I]; Do([this, X] { USunsetSky::Get(this)->SetWeather(X, 8.f); Me()->Heal(100.f); USunsetWanted::Get(this)->Clear(); });
		if (I % 2 == 0) { Do([this] { if (!Me()->IsDriving()) Head(RandomRoad(120.f, 300.f), true); }); Human(38.f, TEXT("walks"), [this](float T, float Dt) { if (Me()->IsDriving()) return true; if (Walk(Dt)) Head(RandomRoad(120.f, 300.f), true); return T > 36.f; }, false); }
		else
		{
			Do([this] { float D = 0; const USunsetCity* C = USunsetCity::Get(this); const int32 L = C->NearestLane(Me()->GetActorLocation(), D); FVector Dir; const FVector Here = C->Lanes[L].At(D, &Dir); USunsetTraffic::Get(this)->ClearArea(Here, 1200.f); if (ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(Dir.Rotation(), Here + FVector(0, 0, 10)))) { V->bPlayerOwned = true; Me()->EnterVehicle(V, true); } Trip = FTrip(); SteerTo(RandomRoad(250.f, 700.f), 65.f); });
			Human(38.f, TEXT("drives"), [this](float T, float Dt) { if (!Me()->IsDriving()) return true; if (Drive(Dt)) SteerTo(RandomRoad(250.f, 700.f), 65.f); return T > 36.f; }, false); Do([this, I] { Note(FString::Printf(TEXT("drive_%d"), I), Trip.Say()); Keys(FVector2D(0, -1)); }); Plan.Add([this](float T, float) { return !Me()->IsDriving() || FMath::Abs(Me()->GetVehicle()->GetSpeedKmh()) < 4.f || T > 6.f; }); Do([this] { Keys(FVector2D::ZeroVector); if (Me()->IsDriving()) Press("enter"); }); Wait(3.f);
		}
		Do([this, I]
		{
			const USunsetSky* S = USunsetSky::Get(this); int32 Lit = 0, Cars = 0; for (const ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) if (V && V->GetMode() != ESunsetVehicleMode::Parked) { ++Cars; Lit += V->AreHeadlightsOn(); } Note(FString::Printf(TEXT("part_%d"), I), FString::Printf(TEXT("%05.2f h, night %.2f, weather %d, rain %.2f, wet %.2f, lamps %d, %d people, %d cars, %d with lights, %s"), S->GetHour(), S->GetNight(), int32(S->GetWeather()), S->GetRain(), S->GetWetness(), S->LampsOn(), USunsetCrowd::Get(this)->NumPeople(), Cars, Lit, *Census()));
			if (S->GetNight() > 0.8f) Check(Cars == 0 || Lit * 2 > Cars, FString::Printf(TEXT("at night the cars drive with lights (%d of %d)"), Lit, Cars)); Check(USunsetCrowd::Get(this)->NumPeople() > 8, FString::Printf(TEXT("people in the street at %.0f h"), S->GetHour()));
		});
	}
}

// ------------------------------------------------------------------ half an hour
bool USunsetTest_QaLong::Live(float T, float Dt)
{
	ASunsetCharacter* C = Me(); const FVector P = Eyes().Pos; static const TCHAR* Names[] = { TEXT("stroll"), TEXT("run"), TEXT("steal"), TEXT("drive"), TEXT("race"), TEXT("shop"), TEXT("punch"), TEXT("stand"), TEXT("map") };
	if ((CensusIn -= Dt) < 0.f) { CensusIn = 60.f; const USunsetSky* S = USunsetSky::Get(this); Note(FString::Printf(TEXT("minute_%02d"), int32(T / 60.f)), FString::Printf(TEXT("%s, %.1f h, weather %d, money %d, deaths %d, arrests %d"), *Census(), S->GetHour(), int32(S->GetWeather()), USunsetProfile::Get(this)->GetMoney(), Deaths, Arrests)); }
	// nothing may hold him for a minute
	if (Off(P, Last) > 500.) { Last = P; HardStuck = 0.f; } else if (Mood != 7 && Page().IsNone()) HardStuck += Dt; Worst = FMath::Max(Worst, HardStuck); if (HardStuck > 60.f) { Hangs.Add(FString::Printf(TEXT("%s, body %d, driving %d, dead %d, arrested %d, mood %s: %s"), *Where(), int32(C->GetBody()), C->IsDriving(), C->IsDead(), C->IsArrested(), Names[Mood], *Around(C->GetActorLocation(), 150.f))); Tell(TEXT("LOST ") + Hangs.Last()); HardStuck = 0.f; if (const FSunsetPoi* H = USunsetCity::Get(this)->FindPoi("cafe")) Go(H->Transform.GetLocation(), 0.f); }
	if (!Page().IsNone()) { if ((PageFor += Dt) > 1.5f) { Tap(EKeys::Escape); PageFor = 0.f; MoodFor = 0.f; } return T > 60.f * Kept[7]; }
	if (C->IsDead() || C->IsArrested()) { Keys(FVector2D::ZeroVector); return false; }
	if (C->IsDriving() && Mood == 2) MoodFor = 0.f;		// he has it: now he drives it
	if ((MoodFor -= Dt) <= 0.f)
	{
		++Acts; Trouble.Reset(); const bool bIn = C->IsDriving(); const float R = Rnd.FRand(); Mood = bIn ? (R < 0.55f ? 3 : R < 0.85f ? 4 : 0) : R < 0.18f ? 0 : R < 0.36f ? 1 : R < 0.74f ? 2 : R < 0.82f ? 5 : R < 0.90f ? 6 : R < 0.95f ? 7 : 8; Done.FindOrAdd(Names[Mood])++; MoodFor = Mood == 7 ? 6.f : Mood == 8 ? 2.f : Rnd.FRandRange(25.f, 75.f); Prey = nullptr;
		if (Mood < 2 && !bIn) Head(RandomRoad(60.f, 400.f), Rnd.FRand() < 0.7f, Mood == 1); if (Mood == 3 || Mood == 4) SteerTo(RandomRoad(200.f, 900.f), Mood == 4 ? 125.f : 60.f); if (Mood == 5) { const TArray<FSunsetPoi>& Pois = USunsetCity::Get(this)->Pois; const FSunsetPoi* Best = nullptr; for (const FSunsetPoi& X : Pois) if (X.Type == "market" || X.Type == "food" || X.Type == "clothes" || X.Type == "dealer" || X.Type == "club") if (!Best || Off(X.Transform.GetLocation(), P) < Off(Best->Transform.GetLocation(), P)) Best = &X; if (Best) Head(Best->Transform.GetLocation(), true, true); } if (Mood == 8) Tap(EKeys::M);
	}
	if (C->IsDriving())
	{
		if (C->GetVehicle()->IsWrecked() || C->GetVehicle()->IsBurning() || Mood < 3) { if (FMath::Abs(C->GetVehicle()->GetSpeedKmh()) < 8.f || C->GetVehicle()->IsBurning()) { if (FMath::Fmod(Clock, 1.f) < Dt) Press("enter"); } else Keys(FVector2D(0, -1)); return false; } if (Drive(Dt)) SteerTo(RandomRoad(200.f, 900.f), Mood == 4 ? 125.f : 60.f); return T > 60.f * Kept[7];
	}
	switch (Mood)
	{
	case 0: case 1: if (Walk(Dt)) Head(RandomRoad(60.f, 400.f), true, Mood == 1); break;
	case 2: { if (C->GetBody() != ESunsetBody::Foot) { Keys(FVector2D::ZeroVector); break; } if (!Prey.IsValid() || Prey->IsWrecked() || Off(Prey->GetActorLocation(), P) > 6000.) { Prey = nullptr; double Best = 5000.; for (ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) if (V && !V->IsWrecked() && !V->IsFlipped()) { const double D = Off(V->GetActorLocation(), P) + V->GetSpeedKmh() * 50.; if (D < Best) { Best = D; Prey = V; } } if (Prey.IsValid()) Head(Prey->GetActorLocation()); else { MoodFor = 0.f; break; } }
		if (Off(Prey->GetActorLocation(), P) < 430.) { if (FMath::Fmod(Clock, 0.8f) < Dt) Press("enter"); else Keys(FVector2D::ZeroVector); } else { Way = { Prey->GetActorLocation() - Prey->GetActorRightVector() * 170. + Prey->GetVelocity() * 0.6 }; WayAt = 0; HoldSprint(true); Walk(Dt, 60.f); } break; }
	case 5: if (Walk(Dt, 100.f)) { Tap(EKeys::E); MoodFor = 0.5f; if (Rnd.FRand() < 0.3f) MoodFor = 0.f; } break;
	case 6: { ASunsetPerson* X = nullptr; double Best = 3000.; for (ASunsetPerson* Q : USunsetCrowd::Get(this)->GetPeople()) if (Q && !Q->IsDead() && Q->GetState() != ESunsetPersonState::InCar) if (const double D = Off(Q->GetActorLocation(), P); D < Best) { Best = D; X = Q; } if (!X) { MoodFor = 0.f; break; } if (Best < 150.) { LookTowards(X->GetActorLocation(), Dt); Hands()->TestInput(FVector2D::ZeroVector, MouseWish); if (FMath::Fmod(Clock, 0.55f) < Dt) Press("attack"); } else { Way = { X->GetActorLocation() }; WayAt = 0; Walk(Dt, 90.f); } break; }
	default: Keys(FVector2D::ZeroVector); break;
	}
	return T > 60.f * Kept[7];
}
void USunsetTest_QaLong::Story()
{
	StartFromMenu(); DropMission(); Do([this] { float M = 30.f; FParse::Value(FCommandLine::Get(), TEXT("QaMinutes="), M); Kept[7] = M; Last = Me()->GetActorLocation(); }); Wait(5.f); Do([this] { Note(TEXT("census_start"), Census()); }); Plan.Add([this](float T, float Dt) { return Live(T, Dt); }); Do([this] { HandsOff(); if (!Page().IsNone()) HUD()->CloseAll(); }); Wait(3.f);
	Do([this] { Note(TEXT("census_end"), Census()); FString S; for (const auto& X : Done) S += FString::Printf(TEXT("%s %d, "), *X.Key, X.Value); Note(TEXT("did"), S); Note(TEXT("trips"), Trip.Say()); Note(TEXT("crimes, deaths, arrests"), FString::Printf(TEXT("%d, %d, %d"), Crimes, Deaths, Arrests)); Note(TEXT("longest time within 5 m"), Worst); for (int32 I = 0; I < Hangs.Num(); ++I) Note(FString::Printf(TEXT("lost_%02d"), I), Hangs[I]); Check(Hangs.Num() == 0, FString::Printf(TEXT("never held for a minute (%d times)"), Hangs.Num())); });
}

// ------------------------------------------------------------------ all in one process
void USunsetQaRound::Story()
{
	for (UClass* C : Bots())
	{
		Do([this, C] { USunsetHuman* P = NewObject<USunsetHuman>(this, C); P->World = World; P->TestName = C->GetName().RightChop(FCString::Strlen(TEXT("SunsetTest_"))); P->bPart = true; Parts.Add(P); P->Begin(); Tell(TEXT("=== ") + P->TestName); });
		Plan.Add([this](float T, float Dt)
		{
			USunsetHuman* P = Parts.Last(); if (!P->bDone) P->Step(Dt, T); if (!P->bDone && T < P->TimeLimit()) return false; if (!P->bDone) { P->Check(false, TEXT("time limit reached")); P->bDone = true; } HandsOff();
			for (const FString& L : P->Lines) Lines.Add(L.Left(5) + P->TestName + TEXT(" ") + L.Mid(5)); Passed += P->Passed; Failed += P->Failed; for (const auto& N : P->Notes) Notes.Add(P->TestName + TEXT(" ") + N.Key, N.Value); return true;
		});
	}
}

// ------------------------------------------------------------------ does every car drive off
FString USunsetTest_QaGo::State() const
{
	if (!Car) return TEXT("no car"); const FSunsetVehicleOut& S = Car->GetState(); UPrimitiveComponent* R = Cast<UPrimitiveComponent>(Car->GetRootComponent());
	return FString::Printf(TEXT("%s mode %d, throttle %.2f, gear %d, rpm %.2f, engine %d, grounded %d, wheel %.2f rad/s, speed %.1f km/h, simulating %d, awake %d, collision %d, health %.2f, driver is me %d, body %d, in menu %d, near %s"), *Car->GetSpec().Id.ToString(), int32(Car->GetMode()), Car->GetThrottle(), Car->GetGear(), Car->GetRpm01(), Car->IsEngineOn(), S.Grounded, S.Wheel[2].Omega, Car->GetSpeedKmh(),
		R && R->IsSimulatingPhysics(), R && R->IsAnyRigidBodyAwake(), R ? int32(R->GetCollisionEnabled()) : -1, Car->GetHealth01(), Car->GetDriver() == Me(), int32(Me()->GetBody()), Hands()->InMenu(), *Around(Car->GetActorLocation() + FVector(0, 0, 80), 330.f));
}
void USunsetTest_QaGo::Story()
{
	StartFromMenu(); DropMission(); static const FName Ids[] = { "ridgeback", "pico", "meridian", "strix", "drover", "hauler", "taxi", "police" };
	for (int32 I = 0; I < 72; ++I)
	{
		const FName Id = Ids[I % 3 == 0 ? 0 : I % 8]; Do([this, Id]
		{
			if (Me()->IsDead() || Me()->IsArrested()) Me()->Revive(); USunsetWanted::Get(this)->Clear(); Me()->Heal(100.f); float D = 0.f; const USunsetCity* City = USunsetCity::Get(this); const int32 L = City->NearestLane(RandomRoad(40.f, 260.f), D); FVector Dir; const FVector P = City->Lanes[L].At(D, &Dir); USunsetTraffic::Get(this)->ClearArea(P, 1200.f);
			Car = ASunsetVehicle::Spawn(GetWorld(), Id, FTransform(Dir.Rotation(), P + FVector(0, 0, 10))); if (Car) { Car->bPlayerOwned = Car->bKeep = true; const FVector Out = Car->GetActorTransform().TransformPosition(FVector(40, -330, 0)); Go(Out, float((P - Out).Rotation().Yaw)); }
		});
		Wait(0.3f + 0.25f * (I % 5)); Do([this] { Press("enter"); }); Plan.Add([this](float T, float) { return Me()->IsDriving() || T > 7.f; }); Wait(0.15f * (I % 4));
		Do([this] { if (!Me()->IsDriving()) { Tell(TEXT("did not get in: ") + State()); return; } ++Tried; From = Car->GetActorLocation(); Keys(FVector2D(0, 1)); }); Wait(2.f);
		Do([this] { if (!Me()->IsDriving()) return; const double W = Off(From, Car->GetActorLocation()); if (W < 120.) { ++Dead; const FString S = FString::Printf(TEXT("moved %.0f cm in 2 s: %s"), W, *State()); Tell(TEXT("DEAD CAR ") + S); Note(FString::Printf(TEXT("dead_%02d"), Dead), S); Kept[6] = 1.f; } else Kept[6] = 0.f; });
		Plan.Add([this](float T, float) { if (Kept[6] == 0.f || !Me()->IsDriving()) return true; if (T < 3.f) { Keys(FVector2D(0, -1)); return false; } Tell(TEXT("after 3 s of S: ") + State()); return true; });
		Do([this] { Keys(FVector2D::ZeroVector); Me()->ExitVehicle(true); if (Car) Car->Destroy(); Car = nullptr; });
	}
	Do([this] { Note(TEXT("tried"), double(Tried)); Check(Tried > 60, FString::Printf(TEXT("%d of 72 times he got in"), Tried)); Check(Dead == 0, FString::Printf(TEXT("every car drives off (%d of %d did not)"), Dead, Tried)); });
}

// ------------------------------------------------------------------ the magenta window
void USunsetTest_QaStage::Story()
{
	StartFromMenu(); DropMission(); int32 Many = 0; FParse::Value(FCommandLine::Get(), TEXT("QaOpenings="), Many);
	if (Many > 0)	// how often: opened again and again, by turns with and without the clean start; count the magenta pictures afterwards
	{
		Do([this] { USunsetSky* S = USunsetSky::Get(this); S->SetHour(18.3f); S->bPaused = true; const FTransform T = USunsetCity::Get(this)->FindPoi("dealer")->Transform; Go(T.TransformPosition(FVector(-60, 0, 0)), float(T.Rotator().Yaw)); }); Wait(5.f);
		for (int32 I = 0; I < Many; ++I) { Do([this, I] { ASunsetStage::bCleanStart = I % 2 == 1; HUD()->OpenShop("dealer", "dealer"); }); Wait(1.3f); Do([this, I] { Shot(FString::Printf(TEXT("n%02d_%s"), I, I % 2 ? TEXT("clean") : TEXT("plain"))); }); Wait(0.25f); Do([this] { HUD()->CloseAll(); }); Wait(0.6f); }
		Do([] { ASunsetStage::bCleanStart = true; }); return;
	}
	struct FTry { const TCHAR* Name; const TCHAR* Off; const TCHAR* On; }; static const FTry Tries[] = { { TEXT("0_as_it_is"), TEXT(""), TEXT("") }, { TEXT("1_no_ocean"), TEXT("OCEAN0"), TEXT("OCEAN1") }, { TEXT("2_no_bloom"), TEXT("ShowFlag.Bloom 0"), TEXT("ShowFlag.Bloom 1") }, { TEXT("3_no_flares"), TEXT("ShowFlag.LensFlares 0"), TEXT("ShowFlag.LensFlares 1") },
		{ TEXT("4_no_water_reflections"), TEXT("r.Water.SingleLayer.Reflection 0"), TEXT("r.Water.SingleLayer.Reflection 1") }, { TEXT("5_taa"), TEXT("r.AntiAliasingMethod 2"), TEXT("r.AntiAliasingMethod 4") }, { TEXT("6_no_specular"), TEXT("ShowFlag.Specular 0"), TEXT("ShowFlag.Specular 1") }, { TEXT("7_no_lumen_gi"), TEXT("r.DynamicGlobalIlluminationMethod 0"), TEXT("r.DynamicGlobalIlluminationMethod 1") }, { TEXT("8_as_it_is"), TEXT(""), TEXT("") } };
	const auto Say = [this](const FString& C) { if (C.StartsWith(TEXT("OCEAN"))) { if (const USunsetSky* S = USunsetSky::Get(this); S && S->GetOcean()) S->GetOcean()->SetActorHiddenInGame(C.EndsWith(TEXT("0"))); } else if (!C.IsEmpty()) GEngine->Exec(GetWorld(), *C); };
	Do([this] { USunsetSky* S = USunsetSky::Get(this); S->SetHour(18.3f); S->bPaused = true; const FTransform T = USunsetCity::Get(this)->FindPoi("dealer")->Transform; Go(T.TransformPosition(FVector(-60, 0, 0)), float(T.Rotator().Yaw)); }); Wait(6.f);
	for (const FTry& X : Tries)
	{
		const FString Name = X.Name, A = X.Off, B = X.On; Do([this, Say, A] { Say(A); HUD()->OpenShop("dealer", "dealer"); }); Wait(2.2f); Do([this, Name] { Shot(Name + TEXT("_a")); }); Wait(4.f); Do([this, Name] { Shot(Name + TEXT("_b")); }); Wait(0.4f); Do([this, Say, B] { HUD()->CloseAll(); Say(B); }); Wait(1.2f);
	}
}

// ------------------------------------------------------------------ pictures
void USunsetTest_QaLook::Story()
{
	FString Set = TEXT("walk"); FParse::Value(FCommandLine::Get(), TEXT("QaSet="), Set); const auto Hour = [this](float H, ESunsetWeather W, float Wet) { Do([this, H, W, Wet] { USunsetSky* S = USunsetSky::Get(this); S->SetHour(H); S->SetWeather(W, 0.1f); S->SetWetness(Wet); S->bAutoWeather = false; }); }; const auto Place = [this](const TCHAR* Id, double X, double Y, float Turn) { const FString N = Id; Do([this, N, X, Y, Turn] { const FTransform T = USunsetCity::Get(this)->FindPoi(*N)->Transform; Go(T.TransformPosition(FVector(X, Y, 10)), float(T.Rotator().Yaw) + Turn); }); };
	const auto Ride = [this](FName Id) { Do([this, Id] { float D = 0; const USunsetCity* C = USunsetCity::Get(this); const int32 L = C->NearestLane(Me()->GetActorLocation(), D); FVector Dir; const FVector Here = C->Lanes[L].At(D, &Dir); USunsetTraffic::Get(this)->ClearArea(Here, 900.f); Car = ASunsetVehicle::Spawn(GetWorld(), Id, FTransform(Dir.Rotation(), Here + FVector(0, 0, 10))); Car->bPlayerOwned = true; const FVector Out = Car->GetActorTransform().TransformPosition(FVector(40, -330, 0)); Go(Out, float((Here - Out).Rotation().Yaw)); }); };
	StartFromMenu(); DropMission();
	if (Set == TEXT("walk")) { Hour(17.6f, ESunsetWeather::Clear, 0.f); Place(TEXT("cafe"), -250, 0, 90.f); Wait(12.f); Photo(TEXT("walk_1")); Do([this] { Head(USunsetCity::Get(this)->FindPoi("hotel_miramar")->Transform.GetLocation(), true); }); for (int32 I = 2; I < 6; ++I) { Human(7.f, TEXT("walks"), [this](float T, float Dt) { Walk(Dt); return T > 5.f; }, false); Do([this, I] { Shot(FString::Printf(TEXT("walk_%d"), I)); }); Wait(0.15f); } }
	else if (Set == TEXT("car") || Set == TEXT("sunset") || Set == TEXT("night"))
	{
		if (Set == TEXT("night")) Hour(22.3f, ESunsetWeather::Rain, 1.f); else Hour(Set == TEXT("sunset") ? 19.05f : 15.f, ESunsetWeather::Clear, 0.f); Place(TEXT("cafe"), -250, 0, 90.f); Wait(8.f); Ride(Set == TEXT("sunset") ? "strix" : "meridian"); Wait(3.f); Photo(*(Set + TEXT("_0"))); Do([this] { Press("enter"); }); Wait(0.9f); Photo(*(Set + TEXT("_enter1"))); Wait(0.7f); Photo(*(Set + TEXT("_enter2"))); Human(8.f, TEXT("in"), [this](float, float) { return Me()->IsDriving(); }, false); Wait(1.2f); Photo(*(Set + TEXT("_in")));
		Do([this] { SteerTo(USunsetCity::Get(this)->FindPoi("condo_azure")->Transform.GetLocation(), 75.f); }); for (int32 I = 0; I < 6; ++I) { Human(8.f, TEXT("drives"), [this](float T, float Dt) { Drive(Dt); return T > 5.f; }, false); Do([this, Set, I] { Shot(FString::Printf(TEXT("%s_drive%d"), *Set, I)); }); Wait(0.15f); }
	}
	else if (Set == TEXT("chase"))
	{
		Hour(18.4f, ESunsetWeather::Clear, 0.f); Place(TEXT("theater"), -250, 0, 90.f); Wait(6.f); Ride("strix"); Wait(1.f); Do([this] { Press("enter"); }); Human(8.f, TEXT("in"), [this](float, float) { return Me()->IsDriving(); }, false); Do([this] { USunsetWanted::Get(this)->SetStars(3); SteerTo(RandomRoad(400.f, 900.f), 95.f); }); for (int32 I = 0; I < 9; ++I) { Human(9.f, TEXT("flees"), [this](float T, float Dt) { if (Drive(Dt)) SteerTo(RandomRoad(400.f, 900.f), 95.f); return T > 6.f; }, false); Do([this, I] { Shot(FString::Printf(TEXT("chase_%d"), I)); }); Wait(0.15f); }
	}
}
