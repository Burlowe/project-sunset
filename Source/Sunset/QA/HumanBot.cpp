#include "QA/HumanBot.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/GameViewportClient.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "HAL/PlatformMemory.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Kismet/GameplayStatics.h"
#include "Missions/SunsetMissions.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetMenuKit.h"
#include "Vehicles/SunsetVehicle.h"

// ------------------------------------------------------------------ the log
void FSunsetLogWatch::Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category)
{
	const ELogVerbosity::Type L = ELogVerbosity::Type(Verbosity & ELogVerbosity::VerbosityMask); if (L > ELogVerbosity::Warning || L == ELogVerbosity::NoLogging) return;
	const FString Text = V; if (Text.StartsWith(TEXT("[test]"))) return; FString Key = Category.ToString() + TEXT(": ");
	for (int32 I = 0; I < FMath::Min(90, Text.Len()); ++I) if (!FChar::IsDigit(Text[I])) Key.AppendChar(Text[I]);
	FScopeLock S(&Lock); FRow& R = Rows.FindOrAdd(Key); if (!R.Count++) R.First = Category.ToString() + TEXT(": ") + Text.Left(220); R.bError |= L <= ELogVerbosity::Error; (L <= ELogVerbosity::Error ? Errors : Warnings)++; if (Text.Contains(TEXT("Ensure condition failed"))) ++Ensures;
}

void USunsetHuman::ReportLog()
{
	if (!Log) return; GLog->RemoveOutputDevice(Log.Get()); FScopeLock S(&Log->Lock); TArray<FSunsetLogWatch::FRow> L; Log->Rows.GenerateValueArray(L); L.Sort([](const auto& A, const auto& B) { return A.bError != B.bError ? A.bError : A.Count > B.Count; });
	int32 Flood = 0, Bad = 0; for (int32 I = 0; I < L.Num(); ++I) { Flood = FMath::Max(Flood, L[I].Count); Bad += L[I].bError; if (I < 14) Note(FString::Printf(TEXT("log_%02d"), I), FString::Printf(TEXT("%d x %s%s"), L[I].Count, L[I].bError ? TEXT("ERROR ") : TEXT(""), *L[I].First)); }
	Check(Log->Ensures == 0, FString::Printf(TEXT("no ensure in the log (%d)"), Log->Ensures)); Check(Bad == 0, FString::Printf(TEXT("no error in the log (%d kinds, %d lines)"), Bad, Log->Errors)); Check(Flood < 200, FString::Printf(TEXT("no flood of warnings (most: %d times the same)"), Flood));
}

// ------------------------------------------------------------------ frame
void USunsetHuman::Begin()
{
	Log = MakeShared<FSunsetLogWatch>(); GLog->AddOutputDevice(Log.Get()); FString Seed; if (FParse::Value(FCommandLine::Get(), TEXT("BotSeed="), Seed)) Rnd.Initialize(FCString::Atoi(*Seed));
	if (USunsetEvents* E = USunsetEvents::Get(this))
	{
		E->OnPlayerDied.AddWeakLambda(this, [this] { bDied = true; ++Deaths; Tell(TEXT("DIED")); }); E->OnPlayerBusted.AddWeakLambda(this, [this] { bBusted = true; ++Arrests; Tell(TEXT("ARRESTED")); });
		E->OnPlayerRespawned.AddWeakLambda(this, [this] { bDied = bBusted = false; Memory.Reset(); Tell(TEXT("back again")); });
		E->OnNotify.AddWeakLambda(this, [this](const FText& T, ESunsetNotify) { Heard.Add(FString::Printf(TEXT("%.1f note: %s"), Clock, *T.ToString())); Tell(TEXT("note: ") + T.ToString()); });
		E->OnSubtitle.AddWeakLambda(this, [this](const FText& W, const FText& T, float S) { Heard.Add(FString::Printf(TEXT("%.1f %s: %s (%.1f s)"), Clock, *W.ToString(), *T.ToString(), S)); });
		E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime C, const FVector&, APawn* Who, AActor* V) { if (Who == Me() || (Me() && Who == Me()->GetVehicle())) { ++Crimes; Tell(FString::Printf(TEXT("crime %s, victim %s"), *StaticEnum<ESunsetCrime>()->GetNameStringByValue(int64(C)), V ? *V->GetName() : TEXT("-"))); } });
		E->OnWantedChanged.AddWeakLambda(this, [this](int32 N, int32 O) { Tell(FString::Printf(TEXT("stars %d -> %d"), O, N)); });
		E->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* V, AActor* Other, float Kmh) { if (!Me() || V != Me()->GetVehicle()) return; ++Trip.Crashes; if (Kmh > 25.f) { ++Trip.Hard; Tell(FString::Printf(TEXT("crash %.0f km/h into %s, health %.2f"), Kmh, Other ? *Around(V->GetActorLocation() + V->GetActorForwardVector() * 260., 170.f) : TEXT("-"), V->GetHealth01())); } Trip.Hardest = FMath::Max(Trip.Hardest, Kmh); });
	}
	// the runner sleeps while the world is paused; a player does not
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float Dt) { if (!bPart && !bDone && GetWorld() && GetWorld()->IsPaused()) { bPausedTick = true; Step(FMath::Min(Dt, 0.05f), 0.f); bPausedTick = false; if (bDone) UGameplayStatics::SetGamePaused(GetWorld(), false); } return !bDone; }));
	Story(); Do([this] { HandsOff(); ReportLog(); });
}
void USunsetHuman::BeginDestroy() { if (Log && GLog) GLog->RemoveOutputDevice(Log.Get()); Super::BeginDestroy(); }

void USunsetHuman::Step(float Dt, float Time) { Clock += Dt; Super::Step(Dt, Time); }

void USunsetHuman::Watch(float Dt)
{
	const double Now = FPlatformTime::Seconds(); if (LastReal > 0. && !bPausedTick) FrameMs = FMath::Lerp(FrameMs, float((Now - LastReal) * 1000.), 0.02f); LastReal = Now;
	const ASunsetCharacter* C = Me(); if (!C) return; const ASunsetVehicle* V = C->GetVehicle(); FSeen S; S.At = Clock; S.Pos = V ? V->GetActorLocation() : C->GetActorLocation(); S.View = C->GetController() ? float(C->GetController()->GetControlRotation().Yaw) : 0.f; S.Nose = float(V ? V->GetActorRotation().Yaw : C->GetActorRotation().Yaw); S.Kmh = V ? V->GetSpeedKmh() : float(C->GetVelocity().Size2D()) * 0.036f;
	Memory.Add(S); int32 Old = 0; while (Old + 1 < Memory.Num() && Memory[Old + 1].At < Clock - Reaction) ++Old; if (Old) Memory.RemoveAt(0, Old, EAllowShrinking::No);
	if (V)
	{
		Trip.Seconds += Dt; Trip.Metres += FMath::Abs(V->GetSpeedKmh()) / 3.6f * Dt; if (FMath::Abs(V->GetSpeedKmh()) < 4.f) Trip.Standing += Dt; Trip.Top = FMath::Max(Trip.Top, V->GetSpeedKmh()); if (V->GetSkid01() > 0.4f) Trip.Slide += Dt; if (V->GetState().Grounded == 0) Trip.Air += Dt;
		if (V->IsFlipped() != Trip.bFlipped) { Trip.bFlipped = V->IsFlipped(); if (Trip.bFlipped) { ++Trip.Flips; Tell(TEXT("car on its roof or side")); } }
	}
}
const USunsetHuman::FSeen& USunsetHuman::Eyes() const { static const FSeen None; return Memory.Num() ? Memory[0] : None; }
FString USunsetHuman::FTrip::Say() const { return FString::Printf(TEXT("%.0f s, %.0f m, average %.0f km/h, top %.0f, standing %.0f s, sliding %.1f s, %d crashes (%d hard, hardest %.0f), stuck %d times, %d flips, air %.1f s"), Seconds, Metres, Seconds > 0 ? Metres / Seconds * 3.6f : 0.f, Top, Standing, Slide, Crashes, Hard, Hardest, Stuck, Flips, Air); }

// ------------------------------------------------------------------ words
ASunsetHUD* USunsetHuman::HUD() const { return ASunsetHUD::Get(this); }
FName USunsetHuman::Page() const { const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD() ? HUD()->TopScreen() : nullptr; return S ? S->Id() : NAME_None; }
FString USunsetHuman::Where() const { const ASunsetCharacter* C = Me(); if (!C) return TEXT("?"); const FVector P = C->GetActorLocation() / 100.; return FString::Printf(TEXT("(%.1f, %.1f, %.1f)"), P.X, P.Y, P.Z); }
void USunsetHuman::Tell(const FString& What) const { if (!bDone) UE_LOG(LogSunset, Display, TEXT("[bot] %6.1f %s %s"), Clock, *Where(), *What); }
FString USunsetHuman::Around(const FVector& P, float Radius) const
{
	TArray<FOverlapResult> Hits; FCollisionQueryParams Q(SCENE_QUERY_STAT(BotAround), false); Q.AddIgnoredActor(Me()); GetWorld()->OverlapMultiByChannel(Hits, P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(Radius), Q); TSet<FString> Names;
	for (const FOverlapResult& H : Hits) { const UPrimitiveComponent* C = H.GetComponent(); if (!C) continue; const UStaticMeshComponent* M = Cast<UStaticMeshComponent>(C); FString N = M && M->GetStaticMesh() ? M->GetStaticMesh()->GetName() : C->GetName(); if (H.GetActor() && H.GetActor()->IsA<APawn>()) N = H.GetActor()->GetClass()->GetName(); Names.Add(N); } return FString::Join(Names, TEXT(", ")).Left(240);
}
FString USunsetHuman::Census() const
{
	int32 Actors = 0, Cars = 0, Pawns = 0; for (TActorIterator<AActor> It(GetWorld()); It; ++It) { ++Actors; Pawns += It->IsA<ASunsetPerson>(); } Cars = ASunsetVehicle::All(GetWorld()).Num(); const FPlatformMemoryStats M = FPlatformMemory::GetStats(); int32 Objects = GUObjectArray.GetObjectArrayNumMinusAvailable();
	return FString::Printf(TEXT("%.0f MB, %d actors, %d objects, %d cars, %d people bodies, frame %.2f ms"), M.UsedPhysical / 1048576., Actors, Objects, Cars, Pawns, FrameMs);
}

// ------------------------------------------------------------------ keys
/** Without a GPU the window may have no focus, then the key goes where Windows would send it: to the open page, else to the player's key map. */
bool USunsetHuman::Lost(const FKey& K, bool bDown)
{
	if (FApp::CanEverRender() && FSlateApplication::Get().GetUserFocusedWidget(0).IsValid()) return false; if (HUD() && HUD()->IsMenuOpen()) { if (bDown) if (const TSharedPtr<SunsetUI::SSunsetScreen> S = HUD()->TopScreen()) S->HandleKey(K, false); return true; }
	if (Hands()) Hands()->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), K, bDown ? IE_Pressed : IE_Released, FPlatformTime::Cycles64())); return true;
}
void USunsetHuman::KeyDown(const FKey& K)
{
	if (Lost(K, true)) return; FSlateApplication& S = FSlateApplication::Get();
	// the click must land on the picture of the game
	if (K.IsMouseButton()) { if (const UGameViewportClient* V = GetWorld()->GetGameViewport()) if (const TSharedPtr<SWidget> W = V->GetGameViewportWidget()) { const FGeometry G = W->GetTickSpaceGeometry(); S.SetCursorPos(FVector2D(G.GetAbsolutePosition()) + FVector2D(G.GetAbsoluteSize()) * 0.5); } const TSet<FKey> D = { K }; S.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, 0, S.GetCursorPos(), S.GetCursorPos(), D, K, 0, FModifierKeysState())); return; }
	S.ProcessKeyDownEvent(FKeyEvent(K, FModifierKeysState(), 0, false, 0, 0));
}
void USunsetHuman::KeyUp(const FKey& K)
{
	if (Lost(K, false)) return; FSlateApplication& S = FSlateApplication::Get(); if (K.IsMouseButton()) { S.ProcessMouseButtonUpEvent(FPointerEvent(0, 0, S.GetCursorPos(), S.GetCursorPos(), TSet<FKey>(), K, 0, FModifierKeysState())); return; }
	S.ProcessKeyUpEvent(FKeyEvent(K, FModifierKeysState(), 0, false, 0, 0));
}
void USunsetHuman::HandsOff() { if (!Hands()) return; Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); for (const TCHAR* A : { TEXT("sprint"), TEXT("block"), TEXT("handbrake"), TEXT("horn"), TEXT("look_back") }) Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector, A, false); HeldMove = MouseWish = FVector2D::ZeroVector; bRunning = false; }
void USunsetHuman::HoldSprint(bool bOn) { if (bRunning != bOn) { bRunning = bOn; Hands()->TestInput(HeldMove, MouseWish, "sprint", bOn); } }

// ------------------------------------------------------------------ plan
void USunsetHuman::Human(float Limit, const FString& What, TFunction<bool(float, float)> Done, bool bMust)
{
	Plan.Add([this, Limit, What, Done, bMust](float T, float Dt)
	{
		if (Done(T, Dt)) { if (bMust) Check(true, FString::Printf(TEXT("%s (%.1f s)"), *What, T)); HandsOff(); return true; }
		if (T > Limit) { if (bMust) Check(false, FString::Printf(TEXT("%s: not within %.0f s, at %s, near %s"), *What, Limit, *Where(), *Around(Me()->GetActorLocation(), 120.f))); else Tell(What + TEXT(": gave up")); HandsOff(); return true; } return false;
	});
}
void USunsetHuman::WalkThere(const FString& What, TFunction<FVector()> Goal, float Limit, float Within, bool bPaved, bool bSprint, bool bMust)
{
	Do([this, Goal, bPaved, bSprint] { Head(Goal(), bPaved, bSprint); }); Human(Limit, What, [this, Within](float, float Dt) { return Walk(Dt, Within); }, bMust);
}
void USunsetHuman::StartFromMenu()
{
	// a second bot of the same process: a new game over the running town
	if (const USunsetGameInstance* G = GetWorld() ? Cast<USunsetGameInstance>(GetWorld()->GetGameInstance()) : nullptr; G && G->bInGame) { Do([this] { HandsOff(); if (Me()->IsDead() || Me()->IsArrested()) Me()->Revive(); HUD()->CloseAll(); if (USunsetWanted* W = USunsetWanted::Get(this)) W->Clear(); HUD()->StartGame(false); }); Wait(1.f); return; }
	Do([this] { UGameplayStatics::DeleteGameInSlot(USunsetProfile::Get(this)->Slot, 0); }); Until(6.f, TEXT("the main menu is open"), [this] { return Page() == "main"; }); Wait(0.8f);
	// the first line is "Yeni Oyun" without a save; with an old one it is "Devam Et"
	Do([this] { Tap(EKeys::Enter); }); Wait(1.2f); Do([this] { if (const USunsetGameInstance* G = Cast<USunsetGameInstance>(GetWorld()->GetGameInstance()); G && !G->bInGame) { Tell(TEXT("Enter did not start the game (an old save in the menu), starting by hand")); HUD()->StartGame(false); } }); Wait(0.8f);
}
void USunsetHuman::DropMission() { Wait(2.6f); Do([this] { USunsetMissions* M = USunsetMissions::Get(this); if (M && !M->GetActive().IsNone()) { M->GiveUp(); Tell(TEXT("leaves the first mission")); } HUD()->CloseAll(); }); }

// ------------------------------------------------------------------ feet
float USunsetHuman::LookTowards(const FVector& P, float Dt, bool bPitch)
{
	const FSeen& S = Eyes(); const FVector Eye = Me()->GetActorLocation(); const float Err = FMath::FindDeltaAngleDegrees(S.View, float((P - Eye).Rotation().Yaw)); if (FMath::Abs(Err) < 2.5f) MouseWish.X = FMath::FInterpTo(MouseWish.X, 0., Dt, 14.f); else MouseWish.X = FMath::FInterpTo(MouseWish.X, double(FMath::Clamp(Err * 2.4f / Feel::StickDegrees, -1.7f, 1.7f)), Dt, 16.f);
	MouseWish.Y = 0.; if (bPitch && Me()->GetController()) { const float Now = float(FRotator::NormalizeAxis(Me()->GetController()->GetControlRotation().Pitch)), Want = FMath::Clamp(float((P - Eye).Rotation().Pitch), -35.f, 25.f); MouseWish.Y = FMath::Clamp((Want - Now) * 1.5f / Feel::StickDegrees, -0.6f, 0.6f); } return Err;
}
void USunsetHuman::Head(const FVector& Goal, bool bPaved, bool bSprint)
{
	Way.Reset(); if (bPaved) if (const USunsetCrowd* Cr = USunsetCrowd::Get(this)) Way = Cr->FindWalk(Me()->GetFeet(), Goal); Way.Add(Goal); WayAt = 0; NoWay = Trick = 0.f; Tricks = 0; NoWayFrom = Me()->GetActorLocation(); HoldSprint(bSprint);
}
bool USunsetHuman::Walk(float Dt, float Within)
{
	if (!Way.IsValidIndex(WayAt)) return true; const FVector Here = Me()->GetActorLocation(), Seen = Eyes().Pos; const bool bLast = WayAt + 1 >= Way.Num(); const FVector G = Way[WayAt]; const double Far = FVector::Dist2D(Here, G);
	if (Far < (bLast ? Within : 190.)) { ++WayAt; NoWay = 0.f; NoWayFrom = Here; if (WayAt >= Way.Num()) { Keys(FVector2D::ZeroVector); return true; } return false; }
	if (Me()->GetBody() != ESunsetBody::Foot || Me()->IsDead() || Me()->IsArrested()) { Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); NoWay = 0.f; NoWayFrom = Here; return false; }
	const float Err = LookTowards(G, Dt); FVector2D Key(0., FMath::Abs(Err) < 75.f ? 1. : 0.); if (Far < 260. && FMath::Abs(Err) > 35.f) Key.Y = 0.;		// close to the goal he turns first
	// something is in the way: jump, then left or right around it, then back off and try another line
	if (FVector::Dist2D(Here, NoWayFrom) > 70.) { NoWayFrom = Here; NoWay = 0.f; } else if (Key.Y > 0.) NoWay += Dt;
	if (Trick > 0.f) { Trick -= Dt; Key = TrickKind == 0 ? FVector2D(0, 1) : TrickKind == 1 ? FVector2D(1, 0.25) : TrickKind == 2 ? FVector2D(-1, 0.25) : TrickKind == 3 ? FVector2D(0.7, -1) : FVector2D(-0.7, -1); if (Trick <= 0.f) { NoWay = 0.f; NoWayFrom = Here; } }
	else if (NoWay > 0.7f)
	{
		if (Tricks == 3) { const FString T = FString::Printf(TEXT("%s: %s"), *Where(), *Around(Here + (G - Here).GetSafeNormal2D() * 60., 70.f)); Trouble.Add(T); Tell(TEXT("blocked by ") + T); }
		TrickKind = Tricks % 5; if (TrickKind == 1 && Rnd.FRand() < 0.5f) TrickKind = 2; Trick = TrickKind == 0 ? 0.6f : TrickKind < 3 ? Rnd.FRandRange(0.5f, 1.3f) : Rnd.FRandRange(0.6f, 1.1f); ++Tricks; if (TrickKind == 0) { Hands()->TestInput(FVector2D(0, 1), MouseWish, "jump"); HeldMove = FVector2D(0, 1); return false; }
	}
	HeldMove = Key; Hands()->TestInput(Key, MouseWish); return false;
}

// ------------------------------------------------------------------ the wheel
FVector USunsetHuman::RandomRoad(float MinM, float MaxM)
{
	const USunsetCity* City = USunsetCity::Get(this); const FVector P = Eyes().Pos; for (int32 I = 0; I < 400; ++I) { const FSunsetLane& L = City->Lanes[Rnd.RandRange(0, City->Lanes.Num() - 1)]; if (L.bJunction || L.Length < 2500.f) continue; const FVector Q = L.At(L.Length * 0.5f); const double D = FVector::Dist2D(P, Q) / 100.; if (D > MinM && D < MaxM) return Q; } return P;
}
void USunsetHuman::SteerTo(const FVector& Goal, float Kmh)
{
	const ASunsetVehicle* V = Me()->GetVehicle(); if (!V) return; const FVector From = V->GetActorLocation(); Car_.Route = USunsetCity::Get(this)->FindRoutePoints(From, Goal, V->GetActorForwardVector()); Car_.Route.Add(Goal); Car_.At = 0; Car_.Want = Kmh; Car_.Goal = Goal; Car_.StuckFor = Car_.BackFor = Car_.Side = Car_.SideFor = 0.f; Car_.Backs = 0;
}
bool USunsetHuman::Drive(float Dt, float Within, bool bStop)
{
	const ASunsetVehicle* V = Me()->GetVehicle(); FDrive& C = Car_; if (!V || !C.Route.Num()) return true; const FSeen& S = Eyes(); const FVector Now = V->GetActorLocation(), Fwd = V->GetActorForwardVector(); const float Kmh = V->GetSpeedKmh();
	const double Rest = FVector::Dist2D(Now, C.Route.Last()); if (Rest < Within && (!bStop || FMath::Abs(Kmh) < 6.f)) { Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector); return true; }
	// where on the line he thinks he is
	int32 Near = C.At; double Best = 1e18; for (int32 I = C.At; I < FMath::Min(C.At + 14, C.Route.Num()); ++I) { const double D = FVector::DistSquared2D(C.Route[I], S.Pos); if (D < Best) { Best = D; Near = I; } } C.At = Near;
	// the point he aims at: further ahead when fast, not exact (he wanders a little)
	if ((C.WanderIn -= Dt) < 0.f) { C.WanderIn = Rnd.FRandRange(0.8f, 2.2f); C.Wander = Rnd.FRandRange(-55.f, 55.f); }
	const double Ahead = 650. + FMath::Max(0.f, S.Kmh) * 13.; double Run = 0.; int32 K = Near; while (K + 1 < C.Route.Num() && Run < Ahead) { Run += FVector::Dist2D(C.Route[K], C.Route[K + 1]); ++K; } const int32 K0 = FMath::Max(Near, K - 1); const FVector Dir = (C.Route[K] - C.Route[K0]).GetSafeNormal2D(), Right(-Dir.Y, Dir.X, 0.);
	const FVector Aim = C.Route[K] + (K == C.Route.Num() - 1 ? FVector::ZeroVector : Right * (C.Wander + C.Side)); const float Err = FMath::FindDeltaAngleDegrees(S.Nose, float((Aim - S.Pos).Rotation().Yaw));
	// the sharpest bend within the next few seconds
	float Bend = 0.f; double Way1 = 0.; for (int32 I = Near + 1; I + 1 < C.Route.Num() && Way1 < 900. + FMath::Max(0.f, S.Kmh) * 45.; ++I) { Way1 += FVector::Dist2D(C.Route[I - 1], C.Route[I]); int32 J = I + 1; double L = FVector::Dist2D(C.Route[I], C.Route[J]); while (J + 1 < C.Route.Num() && L < 900.) { L += FVector::Dist2D(C.Route[J], C.Route[J + 1]); ++J; } Bend = FMath::Max(Bend, FMath::Abs(FMath::FindDeltaAngleDegrees(float((C.Route[I] - C.Route[I - 1]).Rotation().Yaw), float((C.Route[J] - C.Route[J - 1]).Rotation().Yaw)))); }
	float Want = C.Want; if (Bend > 18.f) Want = FMath::Min(Want, FMath::GetMappedRangeValueClamped(FVector2f(18, 80), FVector2f(C.Want, 30.f), Bend)); if (bStop) Want = FMath::Min(Want, float(Rest / 100.) * 1.1f + 4.f); if (FMath::Abs(Err) > 50.f) Want = FMath::Min(Want, 24.f);
	// what stands or drives in front of him, noticed late
	float Gap = 1e6f, Their = 0.f; const FVector Nose(FMath::Cos(FMath::DegreesToRadians(S.Nose)), FMath::Sin(FMath::DegreesToRadians(S.Nose)), 0.), Rgt(-Nose.Y, Nose.X, 0.); const FVector Look2 = (Aim - Now).GetSafeNormal2D(), LookR(-Look2.Y, Look2.X, 0.);
	for (const ASunsetVehicle* O : ASunsetVehicle::All(GetWorld())) if (O && O != V) { const FVector D = O->GetActorLocation() - Now; const double F = D | Look2, L = FMath::Abs(D | LookR); if (F > 100. && F < 5200. && L < 185. + F * 0.012 && FMath::Abs(D.Z) < 300. && F < Gap) { Gap = float(F); Their = float(O->GetVelocity() | Look2) * 0.036f; } }
	if (const USunsetCrowd* Cr = USunsetCrowd::Get(this)) for (const ASunsetPerson* P : Cr->GetPeople()) if (P && !P->IsDead()) { const FVector D = P->GetActorLocation() - Now; const double F = D | Look2; if (F > 100. && F < 2600. && FMath::Abs(D | LookR) < 170. && F < Gap) { Gap = float(F); Their = 0.f; } }
	if (Clock - C.GapAt > Reaction) { C.GapAt = Clock; C.SeenGap = Gap; } const float Free = FMath::Max(0.f, C.SeenGap - 650.f) / 100.f; if (C.SeenGap < 5000.f) Want = FMath::Min(Want, FMath::Max(0.f, Their) + FMath::Sqrt(2.f * 5.5f * Free) * 3.6f * 0.8f);
	// behind something slow for a while: he goes round it
	if (C.SeenGap < 1500.f && Kmh < 14.f) C.Patience += Dt; else C.Patience = FMath::Max(0.f, C.Patience - Dt * 0.5f); if (C.Patience > 3.5f && C.SideFor <= 0.f) { C.SideFor = 5.f; C.Side = Rnd.FRand() < 0.75f ? -330.f : 330.f; C.Patience = 0.f; if (Rnd.FRand() < 0.5f) Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector, "horn"); }
	if (C.SideFor > 0.f && (C.SideFor -= Dt) <= 0.f) { C.Side = 0.f; Hands()->TestInput(FVector2D::ZeroVector, FVector2D::ZeroVector, "horn", false); } if (C.SideFor > 0.f) Want = FMath::Max(Want, 22.f);
	// whole keys, but tapped: the further off, the longer he holds the key; he feels how fast the car already turns
	const FSeen& Last = Memory.Last(); const float Turning = Last.At - S.At > 0.05f ? FMath::FindDeltaAngleDegrees(S.Nose, Last.Nose) / (Last.At - S.At) : 0.f, Off = Err - Turning * (Reaction + 0.12f), Zone = FMath::Clamp(3.6f - S.Kmh * 0.015f, 1.8f, 3.6f);
	constexpr float Beat = 0.22f; const float Hold = FMath::Abs(Off) < Zone ? 0.f : FMath::Clamp(FMath::Abs(Off) / FMath::GetMappedRangeValueClamped(FVector2f(20, 100), FVector2f(20.f, 34.f), S.Kmh), 0.25f, 1.f); C.Steer = FMath::Fmod(Clock, Beat) < Beat * Hold ? FMath::Sign(Off) : 0.f; float Gas = S.Kmh < Want - 3.f ? 1.f : S.Kmh > Want + 9.f ? -1.f : 0.f; if (S.Kmh < 3.f && Gas < 0.f) Gas = 0.f;
	// stuck: back, with the wheel the other way
	if (C.BackFor > 0.f) { C.BackFor -= Dt; Gas = -1.f; C.Steer = -FMath::Sign(Err); if (C.BackFor <= 0.f) C.StuckFor = 0.f; }
	else if (FMath::Abs(Kmh) < 4.f && Gas > 0.f) { if ((C.StuckFor += Dt) > 1.6f) { C.StuckFor = 0.f; C.BackFor = Rnd.FRandRange(1.2f, 2.4f); ++C.Backs; ++Trip.Stuck; if (C.Backs == 3) { Trouble.Add(FString::Printf(TEXT("car %s: %s"), *Where(), *Around(Now + Fwd * 250., 160.f))); Tell(TEXT("car hangs at ") + Trouble.Last()); } if (C.Backs > 5) { SteerTo(C.Goal, C.Want); } } } else { C.StuckFor = 0.f; if (Kmh > 20.f) C.Backs = 0; }
	static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("BotTrace")); if (bTrace && (C.LightIn -= Dt) < 0.f) { C.LightIn = 0.4f; Tell(FString::Printf(TEXT("drive %.0f/%.0f km/h err %.0f off %.0f key %.0f gas %.0f gap %.0f bend %.0f side %.0f back %.1f skid %.2f gear %d nose %.0f at %d/%d line %.1f m"), Kmh, Want, Err, Off, C.Steer, Gas, C.SeenGap / 100.f, Bend, C.Side, C.BackFor, V->GetSkid01(), V->GetGear(), S.Nose, C.At, C.Route.Num(), FMath::Sqrt(Best) / 100.)); }
	HeldMove = FVector2D(C.Steer, Gas); Hands()->TestInput(HeldMove, FVector2D::ZeroVector); return false;
}
