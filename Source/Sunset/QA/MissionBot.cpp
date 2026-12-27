// A clumsy person who plays the missions with keys and mouse only. See MissionBot.h.
#include "QA/MissionBot.h"
#include "Sunset.h"
#include "AI/SunsetPolice.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/PlatformTime.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetObjective.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetMenuKit.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

ASunsetCharacter* USunsetTest_BotMission::C() const { return ASunsetCharacter::Get(this); }
ASunsetPlayerController* USunsetTest_BotMission::PC() const { return World.IsValid() ? Cast<ASunsetPlayerController>(World->GetFirstPlayerController()) : nullptr; }
USunsetMissions* USunsetTest_BotMission::M() const { return USunsetMissions::Get(this); }
FVector USunsetTest_BotMission::Pos() const { const ASunsetCharacter* Me = C(); return !Me ? FVector::ZeroVector : Me->GetVehicle() ? Me->GetVehicle()->GetActorLocation() : Me->GetActorLocation(); }
void USunsetTest_BotMission::Say(const FString& S) const { const FVector P = Pos() / 100.; UE_LOG(LogSunset, Display, TEXT("[bot] %6.1f %s #%d s%d @%.0f,%.0f | %s"), TryAge, *T.Id.ToString(), T.Number, M() ? M()->GetStep() : -1, P.X, P.Y, *S); }

// ------------------------------------------------------------------ start and end

void USunsetTest_BotMission::Begin()
{
	Defaults(); const TCHAR* Cmd = FCommandLine::Get(); FString S; if (FParse::Value(Cmd, TEXT("BotPlay="), S, false)) { TArray<FString> L; S.ParseIntoArray(L, TEXT(",")); List.Reset(); for (const FString& X : L) List.Add(FName(*X)); }
	if (!List.Num()) List = { TEXT("eve_donus") };
	FParse::Value(Cmd, TEXT("BotTries="), Tries); FParse::Value(Cmd, TEXT("BotSeed="), Seed); FParse::Value(Cmd, TEXT("BotAnswer="), Answer); FParse::Value(Cmd, TEXT("BotTop="), Who.TopKmh); FParse::Value(Cmd, TEXT("BotCorner="), Who.Corner); FParse::Value(Cmd, TEXT("BotSeconds="), WallLimit); FParse::Value(Cmd, TEXT("BotReaction="), Who.Reaction);
	bRenders = FParse::Param(Cmd, TEXT("RenderOffScreen")); bContinue |= FParse::Param(Cmd, TEXT("BotContinue")); bFailAll |= FParse::Param(Cmd, TEXT("BotFail")); bChain |= FParse::Param(Cmd, TEXT("BotChain")); FParse::Value(Cmd, TEXT("BotFree="), FreeFor); Rng.Initialize(Seed * 7919 + 13); FMath::RandInit(Seed); WallStart = FPlatformTime::Seconds();
	if (ASunsetHUD* H = ASunsetHUD::Get(this)) H->ShowInTest(); if (USunsetPolice* P = USunsetPolice::Get(this)) P->bTownLife = true; Listen();
	Cast<USunsetGameInstance>(GetWorld()->GetGameInstance())->StartGame(bContinue);
	if (bChain) while (List.Num() > 1 && USunsetProfile::Get(this)->IsMissionDone(List[0])) List.RemoveAt(0);
	if (!bContinue && Tries > 1 || (List[0] != TEXT("eve_donus") && !bContinue)) Prepare(List[0]); T = FTry(); T.Id = List[0]; T.Number = 1;
	if (FParse::Value(Cmd, TEXT("BotChase="), S, false)) { Hunts.Reset(); TArray<FString> L; S.ParseIntoArray(L, TEXT(",")); for (const FString& X : L) { FString Model, Stars; if (X.Split(TEXT(":"), &Model, &Stars)) Hunts.Add({FName(*Model), FCString::Atoi(*Stars)}); } }
	if (Hunts.Num()) T.Id = TEXT("chase"); FParse::Value(Cmd, TEXT("BotLeave="), LeaveAt);
	Say(FString::Printf(TEXT("starts, seed %d, top %.0f km/h, corner %.1f, $%d"), Seed, Who.TopKmh, Who.Corner, USunsetProfile::Get(this)->GetMoney()));
}

void USunsetTest_BotMission::Picture(const TCHAR* Name, float Pause)
{
	if (!bRenders || PictureIn > 0.f || Pictures > 70) return; PictureIn = Pause; ++Pictures; const FString S = FString::Printf(TEXT("%02d_%s_s%d_%s"), Pictures, *T.Id.ToString(), M()->GetStep(), Name); Shot(S); Say(TEXT("PICTURE ") + S);
}

void USunsetTest_BotMission::Listen()
{
	USunsetEvents* E = USunsetEvents::Get(this); USunsetMissions* Ms = M(); if (!E || !Ms) return;
	E->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* V, AActor* Other, float Kmh) { if (C() && V && C()->GetVehicle() == V && Kmh > 14.f) { ++T.Crashes; Say(FString::Printf(TEXT("crash %.0f km/h into %s, car %.2f"), Kmh, *GetNameSafe(Other), V->GetHealth01())); } });
	E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime Kind, const FVector&, APawn* By, AActor* Victim) { if (By && (By == C() || By == C()->GetVehicle())) Say(FString::Printf(TEXT("crime %s, victim %s, %.0f km/h"), *UEnum::GetValueAsString(Kind), *GetNameSafe(Victim), By->GetVelocity().Size2D() * 0.036)); });
	E->OnPlayerBusted.AddWeakLambda(this, [this] { ++T.Busted; Say(TEXT("ARRESTED")); }); E->OnPlayerDied.AddWeakLambda(this, [this] { ++T.Died; Say(TEXT("KNOCKED OUT")); });
	E->OnPlayerRespawned.AddWeakLambda(this, [this] { Say(TEXT("respawned")); });
	E->OnWantedChanged.AddWeakLambda(this, [this](int32 New, int32 Old) { T.Stars = FMath::Max(T.Stars, New); Say(FString::Printf(TEXT("stars %d -> %d"), Old, New)); });
	E->OnNotify.AddWeakLambda(this, [this](const FText& X, ESunsetNotify) { Say(TEXT("note: ") + X.ToString()); });
	E->OnSubtitle.AddWeakLambda(this, [this](const FText& Who2, const FText& X, float) { Say(FString::Printf(TEXT("\"%s: %s\""), *Who2.ToString(), *X.ToString())); });
	E->OnMissionStarted.AddWeakLambda(this, [this](FName Id) { LastStep = -2; HourWas = -1.f; Say(TEXT("MISSION ") + Id.ToString()); });
	Ms->OnFailed.AddWeakLambda(this, [this] { ++T.Fails; bRetried = true; const FString Why = M()->GetFailReason().ToString(); T.Why += FString::Printf(TEXT("%s step %d: %s"), T.Why.IsEmpty() ? TEXT("") : TEXT("; "), M()->GetStep(), *Why); Say(TEXT("FAILED: ") + Why); });
	Ms->OnResult.AddWeakLambda(this, [this](const FSunsetMissionResult& R) { FString Rows; for (const auto& X : R.Rows) Rows += TEXT(", ") + X.Key.ToString() + TEXT(" ") + X.Value.ToString(); Say(FString::Printf(TEXT("DONE %s in %.0f s, $%d%s"), *R.Id.ToString(), R.Seconds, R.Money, *Rows)); if (R.Id == T.Id) { T.Seconds = R.Seconds; T.bDone = true; } });
}

/** What a player has when this mission calls him: the missions before it, a full bar and his Pico at the kerb. */
void USunsetTest_BotMission::Prepare(FName Id)
{
	USunsetProfile* P = USunsetProfile::Get(this); USunsetMissions* Ms = M(); if (Ms->GetPhase() != ESunsetMissionPhase::Free) Ms->GiveUp(); USunsetWanted::Get(this)->Clear(); if (C()->IsDead()) C()->Revive();
	TMap<FName, TArray<FName>> Needs; for (const FSunsetJson& J : Ms->GetData().List(TEXT("missions"))) { TArray<FName>& L = Needs.Add(J.Name(TEXT("id"))); for (const FString& S : J.Strings(TEXT("requires"))) L.Add(FName(*S)); }
	TArray<FName> Done; TFunction<void(FName)> Add = [&](FName X) { if (const TArray<FName>* L = Needs.Find(X)) for (const FName R : *L) { Add(R); Done.AddUnique(R); } }; Add(Id); P->NewGame(); P->Data->CompletedMissions = Done; for (const auto& N : Needs) P->Unlock(FName(*(TEXT("call_") + N.Key.ToString())));
	C()->ExitVehicle(true); C()->Heal(100.f); for (const FSunsetMissionInfo& I : Ms->GetMissionList()) if (I.Id == Id)
	{
		if (Id == TEXT("eve_donus")) { const FSunsetPoi* Home = USunsetCity::Get(this)->FindPoi(TEXT("player_start")); C()->PlaceAt(Home->Transform.GetLocation(), Home->Transform.Rotator().Yaw); break; }
		const FSunsetPlace At = [&] { FSunsetPlace S; const USunsetCity* City = USunsetCity::Get(this); S.Pos = City->WalkNodes[City->NearestWalkNode(I.Start + FVector(0, 900, 0))].Pos; S.bOk = true; return S.Clear(GetWorld()); }(); C()->PlaceAt(At.Pos, float((I.Start - At.Pos).Rotation().Yaw));
	}
	if (Done.Contains(TEXT("taksimetre"))) { USunsetShops::Get(this)->GiveCar(TEXT("pico"), FLinearColor(FColor::FromHex(TEXT("#E8553A")))); USunsetShops::Get(this)->FetchCar(TEXT("pico"), C()->GetActorLocation()); }
	if (USunsetPolice* F = USunsetPolice::Get(this)) F->PlayerMoved();
}

void USunsetTest_BotMission::NextMission(bool bOk)
{
	Audit(TEXT("end")); T.bDone = bOk; Report.Add(T); Say(FString::Printf(TEXT("TRY %d of %s: %s, %d failures, health %.2f, meter %.2f, least time %.0f, %d crashes, %d stars, arrested %d, knocked out %d, stuck car %d foot %d"), T.Number, *T.Id.ToString(), bOk ? TEXT("done") : TEXT("GIVEN UP"), T.Fails, T.LeastHealth, T.LeastMeter, T.LeastTime, T.Crashes, T.Stars, T.Busted, T.Died, T.StuckCar, T.StuckFoot));
	const int32 N = T.Number; T = FTry(); TryAge = FreeAge = 0.f; LastStep = -2; FailedAt.Reset(); FleeAge = 99.f; Trail.Reset(); RouteTo = WayTo = FVector(1e9); Ride = nullptr;
	if (N < Tries) { T.Id = List[Index]; T.Number = N + 1; Prepare(T.Id); return; }
	if (Tries <= 1) { USunsetShops::Get(this)->StoreCars(); USunsetProfile::Get(this)->Save(); }	// the game saves here by itself, but not in tests
	if (++Index >= List.Num()) { if (FreeFor <= 0.f || !bOk) { Summary(); return; } T.Id = TEXT("free"); T.Number = 1; HourFrom = USunsetSky::Get(this)->GetHour(); Say(TEXT("free play after the story")); return; }
	if (bChain && !bOk) { Summary(); return; } T.Id = List[Index]; T.Number = 1; bool bLocked = false; for (const FSunsetMissionInfo& I : M()->GetMissionList()) bLocked |= I.Id == T.Id && I.State == ESunsetMissionState::Locked; if (bChain) { Check(!bLocked, T.Id.ToString() + TEXT(" is open after the one before")); if (bLocked) Summary(); } else if (Tries > 1 || bLocked) Prepare(T.Id);
}

void USunsetTest_BotMission::Audit(const TCHAR* When)
{
	const USunsetSky* Sky = USunsetSky::Get(this); FString S = FString::Printf(TEXT("AUDIT %s: %.2f h, $%d, kept cars"), When, Sky ? Sky->GetHour() : -1.f, USunsetProfile::Get(this)->GetMoney());
	for (const ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) if (V && V->bKeep) S += FString::Printf(TEXT(" %s@%.0f,%.0f%s"), *V->GetSpec().Id.ToString(), V->GetActorLocation().X / 100, V->GetActorLocation().Y / 100, V->IsWrecked() ? TEXT("(wreck)") : TEXT(""));
	S += TEXT(", people"); TMap<FName, int32> Same; for (TActorIterator<ASunsetMissionPerson> It(GetWorld()); It; ++It) { S += FString::Printf(TEXT(" %s@%.0f,%.0f"), *It->Look.ToString(), It->GetActorLocation().X / 100, It->GetActorLocation().Y / 100); if (!It->IsHidden()) ++Same.FindOrAdd(It->Look); } Say(S);
	for (const TCHAR* Who2 : { TEXT("lola"), TEXT("nina"), TEXT("dex"), TEXT("ruiz"), TEXT("hale"), TEXT("benny"), TEXT("sorel") }) if (Same.FindRef(Who2) > 1) Say(FString::Printf(TEXT("FINDING: %s exists %d times"), Who2, Same.FindRef(Who2)));
}

void USunsetTest_BotMission::Roam(float Dt)
{
	const USunsetCity* City = USunsetCity::Get(this); if ((PlaceAge += Dt) > 70.f || Go(RoamTo, false, Dt)) { if (PlaceAge > 2.f || !Trips) { const FSunsetPoi& P = City->Pois[Rng.RandRange(0, City->Pois.Num() - 1)]; RoamTo = FSunsetPlace::Resolve(GetWorld(), TEXT("road:") + P.Id.ToString()).Pos; PlaceAge = 0.f; ++Trips; Backs = 0; Ride = nullptr; Say(TEXT("roams to ") + P.Name.ToString()); } }
	if (TryAge < FreeFor) return; USunsetMissions* Ms = M(); int32 Story = 0, Open = 0; for (const FSunsetMissionInfo& I : Ms->GetMissionList()) { Story += I.bStory && I.State == ESunsetMissionState::Done; Open += !I.bStory && (I.State == ESunsetMissionState::Available || I.bRepeatable); }
	const float Went = FMath::Fmod(USunsetSky::Get(this)->GetHour() - HourFrom + 24.f, 24.f); Check(Story == 8, FString::Printf(TEXT("%d story missions are done in this save"), Story)); Check(Open >= 3, FString::Printf(TEXT("%d side jobs are open after the ending"), Open)); Check(Went > FreeFor / 90.f * 0.7f, FString::Printf(TEXT("the clock goes on after the ending: %.1f h in %.0f s"), Went, FreeFor));
	Check(USunsetProfile::Get(this)->IsUnlocked(TEXT("story_done")) && Ms->GetPhase() == ESunsetMissionPhase::Free && Ms->GetMapMarkers().Num() >= Open && PC() && !PC()->InMenu(), TEXT("free play after the ending: no mission runs, the side jobs are on the map, the keys work")); FreeFor = 0.f; NextMission(true);
}

void USunsetTest_BotMission::Summary()
{
	ReleaseAll(); int32 Clean = 0, Done = 0; for (int32 I = 0; I < Report.Num(); ++I)
	{
		const FTry& X = Report[I]; Done += X.bDone; Clean += X.bDone && !X.Fails;
		Note(FString::Printf(TEXT("%s try %d"), *X.Id.ToString(), X.Number), FString::Printf(TEXT("%s %.0f s, %d failures%s%s, health %.2f, meter %.2f, time left %.0f, crashes %d, stars %d, stuck %d/%d"), X.bDone ? TEXT("done") : TEXT("NOT DONE"), X.Seconds, X.Fails, X.Fails ? TEXT(": ") : TEXT(""), *X.Why, X.LeastHealth, X.LeastMeter, X.LeastTime > 9999.f ? -1.f : X.LeastTime, X.Crashes, X.Stars, X.StuckCar, X.StuckFoot));
	}
	Say(FString::Printf(TEXT("SUMMARY %d tries, %d done, %d without a failure"), Report.Num(), Done, Clean)); Check(Report.Num() > 0 && Done == Report.Num(), FString::Printf(TEXT("%d of %d tries completed, %d without a single failure"), Done, Report.Num(), Clean)); Finish();
}

// ------------------------------------------------------------------ hands

bool USunsetTest_BotMission::Tap(const FKey& K, float Gap) { if (Now < TapNext.FindRef(K)) return false; TapNext.Add(K, Now + Gap); TapUntil.Add(K, Now + Rng.FRandRange(0.07f, 0.13f)); return true; }

void USunsetTest_BotMission::SendKey(const FKey& K, bool bDown)
{
	ASunsetPlayerController* P = PC(); if (!P) return; FViewport* V = GetWorld()->GetGameViewport() ? GetWorld()->GetGameViewport()->Viewport : nullptr;
	P->InputKey(FInputKeyEventArgs(V, IPlatformInputDeviceMapper::Get().GetDefaultInputDevice(), K, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f, false, FPlatformTime::Cycles64()));
}

void USunsetTest_BotMission::ReleaseAll() { for (const FKey& K : Held) SendKey(K, false); Held.Reset(); Coming.Reset(); Want.Reset(); WantMouse = FVector2D::ZeroVector; TapUntil.Reset(); SteerKey = GasKey = 0; }

/** What he wants now arrives at the keys a reaction time later. */
void USunsetTest_BotMission::Commit(float Dt)
{
	for (const auto& X : TapUntil) if (Now < X.Value) Want.AddUnique(X.Key); FMoment N; N.At = Now + Who.Reaction; N.Down = MoveTemp(Want); N.Mouse = WantMouse; Coming.Add(MoveTemp(N)); Want.Reset(); WantMouse = FVector2D::ZeroVector;
	FVector2D Mouse = FVector2D::ZeroVector; const FMoment* Last = nullptr; int32 Used = 0; for (const FMoment& X : Coming) { if (X.At > Now) break; Mouse += X.Mouse; Last = &X; ++Used; }
	if (Last)
	{
		for (const FKey& K : Held) if (!Last->Down.Contains(K)) SendKey(K, false); for (const FKey& K : Last->Down) if (!Held.Contains(K)) SendKey(K, true); Held = Last->Down;
	}
	// does the view turn as far as the hand moved?
	if (ASunsetPlayerController* P = PC(); P && C() && !C()->IsDriving() && !M()->bDialogueCamera)
	{
		const double Yaw = P->GetControlRotation().Yaw; Turned += FMath::FindDeltaAngleDegrees(YawWas, Yaw); YawWas = Yaw; GaugeAge += Dt;
		if (GaugeAge > 1.5f) { if (FMath::Abs(Sent) > 50. && FMath::Abs(Turned) < FMath::Abs(Sent) * 0.5) { if (++Gauges < 6) Say(FString::Printf(TEXT("the mouse moved %.0f degrees, the view only %.0f"), Sent, Turned)); if (Gauges == 4) bStick = true; } GaugeAge = 0.f; Sent = Turned = 0.; }
		Sent += Mouse.X;
	}
	else { Sent = Turned = 0.; GaugeAge = 0.f; if (ASunsetPlayerController* P2 = PC()) YawWas = P2->GetControlRotation().Yaw; }
	if (bStick && PC()) PC()->TestInput(FVector2D::ZeroVector, Mouse / FMath::Max(0.001f, Feel::StickDegrees * Dt));
	if (ASunsetPlayerController* P = PC(); P && !Mouse.IsNearlyZero() && !bStick)
	{
		const float Counts = 1.f / (Feel::MouseDegrees * FMath::Max(0.05f, USunsetSettings::Get()->MouseSensitivity)); FViewport* V = GetWorld()->GetGameViewport() ? GetWorld()->GetGameViewport()->Viewport : nullptr; const FInputDeviceId Dev = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
		P->InputKey(FInputKeyEventArgs(V, Dev, EKeys::MouseX, float(Mouse.X) * Counts, Dt, 1, FPlatformTime::Cycles64())); P->InputKey(FInputKeyEventArgs(V, Dev, EKeys::MouseY, float(Mouse.Y) * Counts, Dt, 1, FPlatformTime::Cycles64()));
	}
	Coming.RemoveAt(0, Used);
}

float USunsetTest_BotMission::Look(const FVector& P, float Dt, float Rate)
{
	const ASunsetCharacter* Me = C(); const FRotator R = PC()->GetControlRotation(), To = (P - (Me->GetActorLocation() + FVector(0, 0, 50))).Rotation(); double Yaw = R.Yaw, Pitch = FRotator::NormalizeAxis(R.Pitch); for (const FMoment& X : Coming) { Yaw += X.Mouse.X; Pitch += X.Mouse.Y; }	// he knows what his hand did already
	const float Off = float(FMath::FindDeltaAngleDegrees(Yaw, To.Yaw)), Down = float(FMath::FindDeltaAngleDegrees(Pitch, FMath::Clamp(To.Pitch - 6., -30., 8.)));
	WantMouse.X += FMath::Clamp(Off * 7.f, -Rate, Rate) * Dt; if (FMath::Abs(Down) > 3.f) WantMouse.Y += FMath::Clamp(Down * 3.f, -90.f, 90.f) * Dt; return FMath::Abs(Off);
}

// ------------------------------------------------------------------ on foot

/** A way round walls and cars as he sees it: A* on squares, looked at only where needed. */
bool USunsetTest_BotMission::Plan(const FVector& From, const FVector& To, float Cell, float Radius, const AActor* Self, TArray<FVector>& Out) const
{
	constexpr int32 MaxNodes = 6000, Reach = 80; const UWorld* W = GetWorld(); Out.Reset(); struct FNode { float G = 1e9f, Z = 0.f; FIntPoint Prev = FIntPoint::ZeroValue; bool bClosed = false; }; TMap<FIntPoint, FNode> Nodes; using FItem = TPair<float, FIntPoint>; TArray<FItem> Open; const auto Less = [](const FItem& A, const FItem& B) { return A.Key < B.Key; };
	const auto At = [&](const FIntPoint& P, float Z) { return FVector(From.X + P.X * Cell, From.Y + P.Y * Cell, Z); }; const FVector2D Aim((To.X - From.X) / Cell, (To.Y - From.Y) / Cell); const auto Guess = [&](const FIntPoint& P) { return float(FVector2D::Distance(FVector2D(P.X, P.Y), Aim)); };
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BotWay), false, Self); Q.AddIgnoredActor(C()); FCollisionResponseParams R; R.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore); { FNode& First = Nodes.Add(FIntPoint::ZeroValue); First.G = 0.f; First.Z = float(From.Z); } Open.HeapPush({Guess(FIntPoint::ZeroValue), FIntPoint::ZeroValue}, Less);
	FIntPoint Best = FIntPoint::ZeroValue; float BestLeft = Guess(Best); int32 Looked = 0;
	while (Open.Num() && Looked < MaxNodes)
	{
		FItem It; Open.HeapPop(It, Less); FNode& N = Nodes[It.Value]; if (N.bClosed) continue; N.bClosed = true; ++Looked; const FNode Here = N; const float Left = Guess(It.Value); if (Left < BestLeft) { BestLeft = Left; Best = It.Value; } if (Left < 1.2f) break;
		for (int32 X = -1; X <= 1; ++X) for (int32 Y = -1; Y <= 1; ++Y) if (X || Y)
		{
			const FIntPoint P = It.Value + FIntPoint(X, Y); if (FMath::Abs(P.X) > Reach || FMath::Abs(P.Y) > Reach) continue; const FNode* Old = Nodes.Find(P); const float G = Here.G + (X && Y ? 1.42f : 1.f); if (Old && (Old->bClosed || Old->G <= G)) continue; float Z = Old ? Old->Z : Here.Z;
			if (!Old)
			{
				const FVector A = At(P, Here.Z); FHitResult H; const bool bNearStart = FMath::Max(FMath::Abs(P.X), FMath::Abs(P.Y)) * Cell < Radius * 0.8f;
				if (!W->LineTraceSingleByChannel(H, A + FVector(0, 0, 90), A - FVector(0, 0, 160), ECC_Pawn, Q, R) || H.ImpactNormal.Z < 0.65f || FMath::Abs(H.ImpactPoint.Z - Here.Z) > 40.f || (!bNearStart && W->OverlapBlockingTestByChannel(FVector(A.X, A.Y, H.ImpactPoint.Z + 45. + FMath::Max(Radius, 66.f)), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, FMath::Max(Radius, 66.f)), Q, R))) { FNode& Bad = Nodes.Add(P); Bad.bClosed = true; Bad.G = 0.f; continue; } Z = float(H.ImpactPoint.Z);
			}
			FNode& New = Nodes.FindOrAdd(P); New.G = G; New.Z = Z; New.Prev = It.Value; Open.HeapPush({G + Guess(P) * 1.05f, P}, Less);
		}
	}
	for (FIntPoint P = Best; P != FIntPoint::ZeroValue; P = Nodes[P].Prev) Out.Insert(At(P, Nodes[P].Z), 0); const bool bAll = BestLeft < 1.5f; if (bAll) Out.Add(To); return bAll;
}

bool USunsetTest_BotMission::FindWay(const FVector& To) { WayAt = 0; WayAge = 0.f; WayTo = To; Plan(C()->GetFeet(), To, 60.f, 40.f, C(), Way); return Way.Num() > 0; }

bool USunsetTest_BotMission::Walk(const FVector& P, float Dt, float Near, bool bRun)
{
	ASunsetCharacter* Me = C(); if (Me->GetBody() == ESunsetBody::ToCar) { if (Now > TapNext.FindRef(EKeys::W)) Hold(EKeys::W); return false; } if (Me->GetBody() != ESunsetBody::Foot) return false;
	const FVector Feet = Me->GetFeet(); const float D = float(FVector::Dist2D(Feet, P)); if (D < Near) { FootStuck = FootStuckAll = 0.f; return true; }
	if ((WayAge += Dt) > 2.2f || !Way.Num() || FVector::DistSquared2D(P, WayTo) > FMath::Square(150.f)) FindWay(P);
	// he looks a few steps along the way, from where he will be when his fingers move
	const FVector Soon = Feet + Me->GetVelocity() * Who.Reaction; double Best = 1e18; for (int32 I = WayAt; I < FMath::Min(Way.Num(), WayAt + 12); ++I) if (const double X = FVector::DistSquared2D(Way[I], Soon); X < Best) { Best = X; WayAt = I; }
	int32 Aim = WayAt; float Along2 = 0.f; while (Aim + 1 < Way.Num() && Along2 < 260.f) { Along2 += float(FVector::Dist2D(Way[Aim], Way[Aim + 1])); ++Aim; } const FVector To = Way.IsValidIndex(Aim) ? Way[Aim] : P; const float Off = Look(FVector(To.X, To.Y, Me->GetActorLocation().Z), Dt), Close = float(FVector::Dist2D(To, Soon));
	if (Off < (Close < 200.f ? 35.f : 60.f)) Hold(EKeys::W); if (bRun && D > 900.f && Off < 25.f && Me->GetStamina01() > 0.3f) Hold(EKeys::LeftShift);
	FootStuck = Me->GetVelocity().Size2D() < 50. && Off < 60.f ? FootStuck + Dt : 0.f; FootStuckAll = FootStuck > 0.f ? FootStuckAll + Dt : FMath::Max(0.f, FootStuckAll - Dt * 0.5f);
	if (FootStuck > 0.8f) { Tap(EKeys::SpaceBar, 0.9f); Hold(int32(Now) % 2 ? EKeys::A : EKeys::D); if (FootStuck > 1.4f) { FootStuck = 0.01f; WayAge = 99.f; } }
	if (FootStuckAll > 7.f) { FootStuckAll = 0.f; ++T.StuckFoot; FHitResult H; const FVector Dir = (P - Feet).GetSafeNormal2D(); FCollisionQueryParams Q(NAME_None, false, Me); GetWorld()->SweepSingleByChannel(H, Me->GetActorLocation(), Me->GetActorLocation() + Dir * 150., FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(30.f), Q); Say(FString::Printf(TEXT("STUCK ON FOOT, %.1f m to go, in front: %s"), D / 100, *GetNameSafe(H.GetComponent()))); }
	return false;
}

bool USunsetTest_BotMission::GetIn(ASunsetVehicle* V, float Dt)
{
	ASunsetCharacter* Me = C(); if (!V) return false; if (Me->GetVehicle() == V) return true; if (Me->IsDriving()) { if (FMath::Abs(V->GetSpeedKmh()) < 8.f) Tap(EKeys::F, 2.5f); else Hold(EKeys::S); return false; }
	const ESunsetBody B = Me->GetBody(); if (B == ESunsetBody::ToCar || B == ESunsetBody::GetIn) { if ((HoldW -= Dt) > 0.f) Hold(EKeys::W); return false; } if (B != ESunsetBody::Foot) return false;
	FTransform Door; FVector P = V->GetActorLocation(); if (V->GetDoorStand(0, Door)) P = Door.GetLocation(); if (Walk(P, Dt, 240.f)) { if (Look(V->GetActorLocation(), Dt) < 60.f && Tap(EKeys::F, 2.2f)) HoldW = Rng.FRandRange(0.f, 0.5f); }		// many keep W down for a moment
	return false;
}

// ------------------------------------------------------------------ driving

void USunsetTest_BotMission::NewRoute(const TArray<FVector>& In, ESunsetBotDrive Mode, bool bStop)
{
	float Top = Who.TopKmh, Corner = Who.Corner, Brake = Who.Brake; int32 Smooth = 5;
	switch (Mode) { case ESunsetBotDrive::Smooth: Top = 55.f; Corner = 2.9f; Brake = 2.6f; break; case ESunsetBotDrive::Hurry: Top *= 1.12f; Corner *= 1.1f; break; case ESunsetBotDrive::Flee: Top = 122.f; Corner *= 1.2f; Brake *= 1.2f; Smooth = 8; break; case ESunsetBotDrive::Race: Top = 168.f; Corner = 8.f; Brake = 7.5f; Smooth = 8; break; default: break; }
	TArray<FVector> P = FSunsetTrack::Even(In); const int32 N = P.Num(); for (int32 K = 0; K < Smooth && N > 4; ++K) { const TArray<FVector> Q = P; for (int32 I = 1; I < N - 1; ++I) P[I] = Q[I - 1] * 0.25 + Q[I] * 0.5 + Q[I + 1] * 0.25; }
	Track.Set(P, false, Top / 3.6f, Corner, Brake, bStop);
	// crossings with lights: he does not wait at red, but he lifts his foot and looks left and right
	if (Mode != ESunsetBotDrive::Race) if (const USunsetCity* City = USunsetCity::Get(this))
	{
		const float Slow = (Mode == ESunsetBotDrive::Flee ? 62.f : 42.f) / 3.6f; for (const FSunsetNode& X : City->Nodes) if (X.bLights) for (int32 I = 0; I < Track.Points.Num(); ++I) if (FVector::DistSquared2D(Track.Points[I], X.Pos) < FMath::Square(1500.f)) Track.Speed[I] = FMath::Min(Track.Speed[I], Slow);
		const float Step2 = 2.f * Brake * FSunsetTrack::Gap * 0.01f; for (int32 I = Track.Speed.Num() - 2; I >= 0; --I) Track.Speed[I] = FMath::Min(Track.Speed[I], FMath::Sqrt(FMath::Square(Track.Speed[I + 1]) + Step2));
	}
	Along = Track.Nearest(Pos(), 0.f, 6000.f); RouteAge = 0.f; RouteMode = Mode;
}

/** How far the car could go on this line before it meets something. */
float USunsetTest_BotMission::Free(float Side, float Range, float Speed) const
{
	ASunsetVehicle* V = C()->GetVehicle(); FCollisionQueryParams Q(SCENE_QUERY_STAT(BotDrive), false, V); Q.AddIgnoredActor(C()); FCollisionResponseParams R; const FVector X = V->GetExtent(); FVector A = V->GetActorLocation() + FVector(0, 0, 85); float Went = 0.f;
	for (float S = X.X + 250.f; S <= Range; S += 500.f)
	{
		FVector Dir; const FVector On = Track.At(Along + S, &Dir); const FVector B = On + FVector(-Dir.Y, Dir.X, 0) * FMath::Lerp(Shift, Side, FMath::Min(1.f, S / FMath::Clamp(500.f + Speed * 90.f, 500.f, 1400.f))) + FVector(0, 0, 85); FHitResult H, H2; const FCollisionShape Box = FCollisionShape::MakeBox(FVector(60, X.Y + 14., 32)); const FQuat Rot = (B - A).Rotation().Quaternion();
		bool b = GetWorld()->SweepSingleByChannel(H, A, B, Rot, ECC_Vehicle, Box, Q, R); if (b && H.ImpactNormal.Z > 0.7f) b = false; if (GetWorld()->SweepSingleByObjectType(H2, A, B, Rot, FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_Pawn) | ECC_TO_BITFIELD(ECC_Vehicle)), Box, Q) && (!b || H2.Distance < H.Distance)) { H = H2; b = true; }
		if (b) { Went += H.Distance; const float His = H.GetActor() ? float(H.GetActor()->GetVelocity() | Dir) * 0.01f : 0.f; const float Closing = FMath::Max(1.f, Speed - His), Time = Went * 0.01f / Closing; return FMath::Clamp(Went + His * 100.f * FMath::Min(Time, 3.f), 0.f, Range); }
		Went += float(FVector::Dist(A, B)); A = B;
	}
	return Range;
}

bool USunsetTest_BotMission::Drive(const FVector& P, ESunsetBotDrive Mode, float Dt, bool bStop)
{
	ASunsetVehicle* V = C()->GetVehicle(); if (!V) return false; RouteAge += Dt; const float Off = Track.Points.Num() > 1 ? float(FVector::Dist2D(Track.At(Along), Pos())) : 1e9f;
	if (!P.Equals(RouteTo, 250.) || Mode != RouteMode || (Off > 1300.f && RouteAge > 1.5f))
	{
		RouteTo = P; TArray<FVector> R = USunsetCity::Get(this)->FindRoutePoints(Pos(), P, V->GetActorForwardVector());
		// the line on the map goes on in his direction; if turning round is much shorter he does that
		if (Mode != ESunsetBotDrive::Flee) { const auto Metres = [](const TArray<FVector>& L) { double D = 0; for (int32 I = 1; I < L.Num(); ++I) D += FVector::Dist2D(L[I - 1], L[I]); return D; }; TArray<FVector> R2 = USunsetCity::Get(this)->FindRoutePoints(Pos(), P, -V->GetActorForwardVector()); if (R2.Num() > 1 && Metres(R2) + 7000. < Metres(R)) R = MoveTemp(R2); }
		if (R.Num() < 2) R = { Pos(), P };
		else if (FVector::Dist2D(Pos(), R[0]) > 450.)	// out of a yard or a parking bay first: the way he sees between the walls
		{
			R = FSunsetTrack::Even(R); int32 In = 0; for (int32 K = 1; K < FMath::Min(9, R.Num()) && !In; ++K) if (FVector::Dist2D(Pos(), R[K]) > 700.) { FHitResult H; FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(C()); const FVector A = Pos() + FVector(0, 0, 85), B(R[K].X, R[K].Y, A.Z); if (!GetWorld()->SweepSingleByChannel(H, A, B, (B - A).Rotation().Quaternion(), ECC_Vehicle, FCollisionShape::MakeBox(FVector(60, 115, 32)), Q)) In = K; }
			if (In) { R.RemoveAt(0, In); R.Insert(Pos(), 0); NewRoute(R, Mode, bStop); return false; } In = FMath::Min(4, R.Num() - 1); TArray<FVector> Yard; const bool bWay = Plan(Pos() - FVector(0, 0, 10), R[In], 130.f, 125.f, V, Yard); R.RemoveAt(0, In); if (!bWay) Say(FString::Printf(TEXT("no clear way from the yard to the road, %.0f m away"), FVector::Dist2D(Pos(), R[0]) / 100.)); if (bWay) { Yard.Append(R); R = MoveTemp(Yard); } R.Insert(Pos(), 0);
		}
		NewRoute(R, Mode, bStop);
	}
	// stopped a little short of the light: he rolls on into it
	if (const double Short = FVector::Dist2D(Pos(), P); bStop && RouteAge > 2.5f && FMath::Abs(V->GetSpeedKmh()) < 3.f && Short > 430. && Short < 2500. && Track.Length() - Along < 700.f) { const FVector To = (P - Pos()).GetSafeNormal2D(); TArray<FVector> R; for (double S = 0.; S < FMath::Max(1500., Short + 500.); S += 300.) R.Add(Pos() + To * S); NewRoute(R, Mode, true); }
	Follow(Dt, Mode, bStop); const float Left = Track.Length() - Along; return bStop && FMath::Abs(V->GetSpeedKmh()) < 5.f && (Left < 900.f || FVector::Dist2D(Pos(), P) < 500.);
}

/** Along the track with A, D, W and S: looks a little ahead, wanders, passes what stands in the way, backs off from what he hit. */
void USunsetTest_BotMission::Follow(float Dt, ESunsetBotDrive Mode, bool bStop)
{
	ASunsetVehicle* V = C()->GetVehicle(); if (!V || Track.Points.Num() < 5) { if (V) Hold(EKeys::S); return; } const float Speed = V->GetSpeedKmh() / 3.6f; const FVector Fwd0 = V->GetActorForwardVector().GetSafeNormal2D(); const float Yaw = float(Fwd0.Rotation().Yaw); YawRate = FMath::Lerp(YawRate, FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / FMath::Max(Dt, 0.005f), 0.35f); LastYaw = Yaw;
	// where the car will be when his fingers move
	const FVector Fwd = FRotator(0, Yaw + YawRate * Who.Reaction * 0.8f, 0).Vector(), At = Pos() + V->GetVelocity() * Who.Reaction, Front = At + Fwd * 140.; Along = Track.Nearest(Pos(), Along); Wander += (-Wander * 0.5f + Rng.FRandRange(-1.f, 1.f) * 9.f * FMath::Sqrt(1.f / FMath::Max(Dt, 0.005f)) * 0.18f) * Dt; Wander = FMath::Clamp(Wander, -1.6f, 1.6f);
	if ((JudgeIn -= Dt) <= 0.f) { JudgeIn = Rng.FRandRange(3.f, 7.f); Judge = 1.f + Rng.FRandRange(-1.f, 1.f) * Who.SpeedError; }
	if ((LookIn -= Dt) <= 0.f)
	{
		LookIn = 0.13f; const float Range = FMath::Clamp(900.f + FMath::Max(0.f, Speed) * 220.f, 900.f, 9000.f); static const float Sides[] = { 0.f, 180.f, -180.f, 340.f, -340.f, 520.f, -520.f }; float Best = -1e9f; for (const float S : Sides) { const float F = Free(S, Range, Speed), Score = F - FMath::Abs(S) * 1.1f - FMath::Abs(S - ShiftTo) * 0.6f; if (Score > Best) { Best = Score; ShiftTo = S; FreeNow = F; } if (F >= Range) { if (Score >= Best) FreeNow = 1e6f; if (S == 0.f) break; } }
	}
	Shift = FMath::FInterpConstantTo(Shift, ShiftTo, Dt, 420.f);
	const float Ahead = 180.f + FMath::Max(0.f, Speed) * 30.f, Near = Track.Nearest(Front, Along + 140.f, 2500.f); FVector Dir, Far; const FVector On = Track.At(Near, &Dir); Track.At(Near + Ahead, &Far); const FVector Right(-Dir.Y, Dir.X, 0);
	const float Off = float((On - Front) | Right) * 0.01f + (Shift + Wander * Who.LineError) * 0.01f, Turn = float(FMath::Atan2(Fwd.X * Far.Y - Fwd.Y * Far.X, Fwd | Far)), Angle = Turn + FMath::Atan(1.4f * Off / (FMath::Abs(Speed) + 4.f));
	float WantV = Track.SpeedAt(Along + FMath::Max(0.f, Speed) * (20.f + Who.Reaction * 100.f)) * Judge; const float Left = Track.Length() - Along; if (bStop && Left < 260.f) WantV = 0.f;
	const float BrakeAt = FMath::Max(0.f, FreeNow - 450.f - FMath::Max(0.f, Speed) * Who.Reaction * 100.f) * 0.01f; WantV = FMath::Min(WantV, FMath::Sqrt(2.f * Who.Brake * BrakeAt)); if (FMath::Abs(Angle) > 0.6f) WantV = FMath::Min(WantV, 6.5f);
	float Gas = FMath::Clamp((WantV - Speed) * (WantV > Speed ? 0.5f : 0.32f), -1.f, 1.f), Steer = FMath::Clamp(Angle * 1.7f, -1.f, 1.f); if (Mode == ESunsetBotDrive::Smooth) Gas = FMath::Clamp(Gas, -0.45f, 0.6f);
	// stuck: back off with the wheel the other way, longer each time
	if (Back > 0.f) { Back -= Dt; Gas = -1.f; Steer = BackSteer; if (Back <= 0.f) { CarStuck = 0.f; LookIn = 0.f; } }
	else
	{
		CarStuck = FMath::Abs(Speed) < 0.8f && WantV > 1.5f ? CarStuck + Dt : CarStuck - Dt; CarStuck = FMath::Max(0.f, CarStuck); const bool bWall = FMath::Abs(Speed) < 0.8f && WantV <= 1.5f && !(bStop && Left < 900.f); if (bWall) CarStuck += Dt * 1.8f;
		if (CarStuck > 1.5f)
		{
			if (FVector::Dist2D(StuckAt, Pos()) > 900.) { StuckAt = Pos(); Backs = 0; } if (++Backs == 4) { ++T.StuckCar; FHitResult H; FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(C()); GetWorld()->SweepSingleByChannel(H, V->GetActorLocation() + FVector(0, 0, 80), V->GetActorLocation() + FVector(0, 0, 80) + V->GetActorForwardVector() * 450., V->GetActorQuat(), ECC_Vehicle, FCollisionShape::MakeBox(FVector(40, 90, 30)), Q); FHitResult H2; GetWorld()->SweepSingleByChannel(H2, V->GetActorLocation() + FVector(0, 0, 80), V->GetActorLocation() + FVector(0, 0, 80) - V->GetActorForwardVector() * 450., V->GetActorQuat(), ECC_Vehicle, FCollisionShape::MakeBox(FVector(40, 90, 30)), Q); const ASunsetVehicle* Him = Cast<ASunsetVehicle>(H.GetActor()), *Him2 = Cast<ASunsetVehicle>(H2.GetActor());
				Say(FString::Printf(TEXT("CAR STUCK, in front: %s %s %.0f cm%s, behind: %s %s %.0f cm%s, up %.2f, engine %d, pedal %.1f, gear %d, yaw %.0f"), *GetNameSafe(H.GetActor()), *GetNameSafe(H.GetComponent()), H.Distance, Him && Him->bPolice ? TEXT(" police") : TEXT(""), *GetNameSafe(H2.GetActor()), *GetNameSafe(H2.GetComponent()), H2.Distance, Him2 && Him2->bPolice ? TEXT(" police") : TEXT(""), V->GetActorUpVector().Z, V->IsEngineOn(), V->GetThrottle(), V->GetGear(), Yaw)); }
			Back = Rng.FRandRange(1.3f, 2.1f) + 0.35f * FMath::Min(Backs, 5); BackSteer = Backs % 3 == 0 ? Rng.FRandRange(-1.f, 1.f) : -Steer; CarStuck = 0.f; Gas = -1.f; Steer = BackSteer;
		}
	}
	// fingers: a key is down or not, so he taps
	const auto Tapped = [Dt](float Need, float& Acc, int32& Key) { Acc = FMath::Clamp(Acc + (Need - Key) * Dt, -0.09f, 0.09f); if (Key == 0) { if (Acc > 0.035f) Key = 1; else if (Acc < -0.035f) Key = -1; } else if (Acc * Key < -0.02f) Key = 0; };
	Tapped(Steer, SteerAcc, SteerKey); Tapped(Gas, GasAcc, GasKey); if (bStop && Left < 300.f && FMath::Abs(Speed) < 1.f) GasKey = 0;
	if (SteerKey) Hold(SteerKey > 0 ? EKeys::D : EKeys::A); if (GasKey > 0) Hold(EKeys::W); else if (GasKey < 0 && (Speed > 0.5f || Back > 0.f)) Hold(EKeys::S);
	if (V->GetSpeedKmh() < 6.f && FreeNow < 700.f && CarStuck > 0.7f) Tap(EKeys::H, 2.5f);
}

/** His own car or the one of the mission first, else the next one at the kerb. */
ASunsetVehicle* USunsetTest_BotMission::FindRide() const
{
	ASunsetVehicle* Best = nullptr; double Score = 14000.; for (ASunsetVehicle* V : ASunsetVehicle::All(GetWorld())) { if (!V || V->IsWrecked() || V->IsFlipped() || V->bPolice || V->GetDriver() || FMath::Abs(V->GetSpeedKmh()) > 5.f) continue; const double S = FVector::Dist2D(V->GetActorLocation(), Pos()) + (V->bPlayerOwned ? 0. : V->bKeep ? 3000. : 7000.); if (S < Score) { Score = S; Best = V; } } return Best;
}

bool USunsetTest_BotMission::Go(const FVector& P, bool bOut, float Dt, float Near, ESunsetBotDrive Mode)
{
	ASunsetCharacter* Me = C(); const float D = float(FVector::Dist2D(P, Pos()));
	if (ASunsetVehicle* V = Me->GetVehicle())
	{
		if (Me->GetBody() != ESunsetBody::Drive) return false; const bool bThere = Drive(P, Mode, Dt); if (!bOut) return bThere;
		if (Backs >= 4 && D < 20000.f) WalkStep = LastStep;		// wedged in: he leaves the car and walks
		if (bThere || (D < 3000.f && V->GetSpeedKmh() < 45.f) || WalkStep == LastStep) { if (FMath::Abs(V->GetSpeedKmh()) < 7.f) Tap(EKeys::F, 2.f); else { Want.Reset(); Hold(EKeys::S); } } return false;
	}
	if (WalkStep != LastStep && (D > 11000.f || (!bOut && D > 5000.f))) { if (!Ride.IsValid() || Ride->IsWrecked() || FVector::Dist2D(Ride->GetActorLocation(), Pos()) > 16000.) Ride = FindRide(); if (Ride.IsValid() && FVector::Dist2D(Ride->GetActorLocation(), Pos()) < D) { GetIn(Ride.Get(), Dt); return false; } }
	return Walk(P, Dt, Near);
}

// ------------------------------------------------------------------ playing

/** Esc, twice down to "Görevler", Enter on the running mission, and the left answer. */
void USunsetTest_BotMission::LeaveByMenu(FName Page)
{
	if (Page != MenuPage) { MenuPage = Page; MenuKeys = 0; Say(TEXT("menu page ") + Page.ToString()); Picture(TEXT("leave"), 0.1f); return; } FKey K = EKeys::Enter; const int32 N = MenuKeys++; if (Page == TEXT("pause")) K = N < 2 ? EKeys::Down : EKeys::Enter; else if (Page == TEXT("confirm")) K = N == 0 ? EKeys::Left : EKeys::Enter;
	FSlateApplication& A = FSlateApplication::Get(); const FKeyEvent E(K, FModifierKeysState(), 0, false, 0, 0); A.ProcessKeyDownEvent(E); A.ProcessKeyUpEvent(E); if (N > 8) { Check(false, FString::Printf(TEXT("the mission can be left through the menu (hangs on page %s)"), *Page.ToString())); LeavePart = 3; }
}

void USunsetTest_BotMission::Menu(float Dt)
{
	ASunsetHUD* H = ASunsetHUD::Get(this); MenuAge += FMath::Min(Dt, 0.05f); if (Held.Num() || Coming.Num()) ReleaseAll(); if (MenuAge > 0.9f) Picture(TEXT("menu"), 3.f); PictureIn -= Dt; if (MenuAge < 1.1f) return; const TSharedPtr<SunsetUI::SSunsetScreen> S = H->TopScreen(); if (!S) return; MenuAge = 0.f;
	if (LeavePart == 1) { MenuAge = 0.7f; LeaveByMenu(S->Id()); return; } Say(FString::Printf(TEXT("menu page %s: Enter"), *S->Id().ToString())); FSlateApplication& A = FSlateApplication::Get(); const FKeyEvent E(EKeys::Enter, FModifierKeysState(), 0, false, 0, 0); A.ProcessKeyDownEvent(E); A.ProcessKeyUpEvent(E);
	if (H->TopScreen() == S && ++Idle > 3.f) { Say(TEXT("Enter did not reach the page through Slate")); S->HandleKey(EKeys::Enter, false); Idle = 0.f; }
}

void USunsetTest_BotMission::Fight(float Dt)
{
	ASunsetCharacter* Me = C(); AActor* Foe = nullptr; double Best = 1e9; for (TActorIterator<ASunsetMissionPerson> It(GetWorld()); It; ++It) if (It->IsFighting()) { const double D = FVector::Dist2D(It->GetActorLocation(), Me->GetActorLocation()); if (D < Best) { Best = D; Foe = *It; } }
	if (!Foe) { FVector P; if (M()->GetTarget(P)) Go(P, true, Dt, 150.f); return; } if (Me->IsDriving()) { Go(Foe->GetActorLocation(), true, Dt); return; } PunchIn -= Dt;
	if (Best > 190.) { if (Best > 900.) Walk(Foe->GetActorLocation(), Dt, 150.f); else { const float Off = Look(Foe->GetActorLocation(), Dt); if (Off < 60.f) Hold(EKeys::W); } if (Best > 330.) return; } else Look(Foe->GetActorLocation(), Dt);
	if (BlockFor > 0.f) { BlockFor -= Dt; Hold(EKeys::RightMouseButton); if (BlockFor < 0.12f && Rng.FRand() < Dt * 6.f) Tap(EKeys::LeftMouseButton, 0.3f); return; }
	if (PunchIn <= 0.f && Best < 260.) { PunchIn = Who.PunchGap * Rng.FRandRange(0.7f, 1.5f); const float R = Rng.FRand(); if (R < Who.BlockShare) BlockFor = Rng.FRandRange(0.4f, 0.9f); else if (R < Who.BlockShare + Who.HeavyShare) { BlockFor = 0.25f; Hold(EKeys::RightMouseButton); } else Tap(EKeys::LeftMouseButton, 0.1f); }
}

/** Away from the blips on the map, on roads, round corners; keeps moving after they lost him. */
void USunsetTest_BotMission::Flee(float Dt)
{
	ASunsetCharacter* Me = C(); const ASunsetHUD* H = ASunsetHUD::Get(this); const USunsetWanted* W = USunsetWanted::Get(this); const USunsetCity* City = USunsetCity::Get(this); FleeAge += Dt;
	if (!Me->IsDriving()) { if (!Ride.IsValid() || Ride->IsWrecked() || Ride->GetDriver() || FVector::Dist2D(Ride->GetActorLocation(), Pos()) > 9000.) Ride = FindRide(); if (Ride.IsValid()) GetIn(Ride.Get(), Dt); return; } if (Me->GetBody() != ESunsetBody::Drive) return;
	const FVector P = Pos(), Fwd = Me->GetVehicle()->GetActorForwardVector(); bool bAhead = false; if (H && FleeAge > 2.5f) for (const auto& A : H->Police) if (A.IsValid()) for (float S = 1500.f; S < 7000.f; S += 800.f) if (FVector::Dist2D(Track.At(Along + S), A->GetActorLocation()) < 900. && float((A->GetActorLocation() - P).GetSafeNormal2D() | Fwd) > 0.3f) bAhead = true;
	if (FleeAge > 40.f || bAhead || FVector::Dist2D(P, FleeTo) < 6000.)
	{
		float Best = -1e9f; for (int32 I = 0; I < 14; ++I)
		{
			const FSunsetLane& L = City->Lanes[Rng.RandRange(0, City->Lanes.Num() - 1)]; if (L.bJunction) continue; const FVector To = L.At(L.Length * 0.5f); const float D = float(FVector::Dist2D(To, P)) / 100.f; if (D < 180.f || D > 750.f) continue; const TArray<FVector> R = City->FindRoutePoints(P, To, Fwd); if (R.Num() < 3) continue; const TArray<FVector> E = FSunsetTrack::Even(R); float S = FMath::Min(D, 450.f) * 0.2f + Rng.FRandRange(0.f, 30.f);
			S += 60.f * float((E[FMath::Min(8, E.Num() - 1)] - P).GetSafeNormal2D() | Fwd); if (H) for (const auto& A : H->Police) if (A.IsValid()) { float Near = 1e9f; for (int32 K = 3; K < FMath::Min(60, E.Num()); K += 3) Near = FMath::Min(Near, float(FVector::Dist2D(E[K], A->GetActorLocation())) / 100.f); if (Near < 60.f) S -= (60.f - Near) * 2.f; } S += FMath::Min(200.f, float(FVector::Dist2D(To, W->GetLastKnown())) / 100.f) * 0.3f;
			if (S > Best) { Best = S; FleeTo = To; }
		}
		FleeAge = 0.f;
	}
	Drive(FleeTo, ESunsetBotDrive::Flee, Dt, false);
}

/** Behind the car with the marker, at the distance he thinks is right. */
void USunsetTest_BotMission::Tail(float Dt)
{
	const FSunsetObjective* O = M()->GetObjective(); ASunsetVehicle* Him = M()->Car(O->Def.Name(TEXT("target"))), *V = C()->GetVehicle(); if (!Him) return; if (!V || V == Him) { GetIn(M()->Car(O->Def.Name(TEXT("car"))), Dt); return; }
	const FVector P = Him->GetActorLocation(); if (!Trail.Num()) { Trail = USunsetCity::Get(this)->FindRoutePoints(Pos(), P, V->GetActorForwardVector()); Trail.Add(P); RouteAge = 9.f; } if (FVector::Dist2D(Trail.Last(), P) > 300.) Trail.Add(P);
	RouteAge += Dt; if (RouteAge > 0.6f) { const float Keep = float(FVector::Dist2D(Pos(), P)); TArray<FVector> Q = Trail; const FVector Me = Pos(); int32 From = 0; double B = 1e12; for (int32 I = 0; I < Q.Num(); ++I) if (const double D = FVector::DistSquared2D(Q[I], Me); D < B) { B = D; From = I; } if (From > 8) Trail.RemoveAt(0, From - 8); NewRoute(Trail, ESunsetBotDrive::Normal, false); for (float& S : Track.Speed) S = FMath::Min(S, FMath::Max(0.f, float(Him->GetVelocity().Size2D()) * 0.01f + (Keep - 4500.f) * 0.0028f)); }
	Follow(Dt, ESunsetBotDrive::Normal, false);
}

/** From gate to gate as the two markers and the line on the map show it. */
void USunsetTest_BotMission::Race(float Dt)
{
	const TArray<FVector> G = M()->GetTargets(); ASunsetVehicle* V = C()->GetVehicle(); if (!V) { GetIn(M()->Car(M()->GetObjective()->Def.Name(TEXT("car"))), Dt); return; } if (!G.Num() || C()->GetBody() != ESunsetBody::Drive) return; if (M()->GetCountdown() > 0) { Hold(EKeys::W); return; } RouteAge += Dt;
	if (!G[0].Equals(RouteTo, 250.) || RouteAge > 0.9f) { RouteTo = G[0]; TArray<FVector> R; if (M()->GetWay(R)) { if (FVector::Dist2D(Pos(), R[0]) > 900.) R.Insert(Pos(), 0); NewRoute(R, ESunsetBotDrive::Race, false); } }		// the line on the map
	Follow(Dt, ESunsetBotDrive::Race, false);
}

void USunsetTest_BotMission::Play(float Dt)
{
	USunsetMissions* Ms = M(); ASunsetCharacter* Me = C(); USunsetWanted* W = USunsetWanted::Get(this); StepAge += Dt; if (Me->IsDead() || Me->IsArrested()) return;
	// a conversation with its own cameras: listens or presses on
	if (Ms->bDialogueCamera) { const FSunsetLine* L = Ms->CurrentLine(); const FString Text = L ? L->Text.ToString() : FString(); if (Text != LastLine) { LastLine = Text; LineSeen = 0.f; LineWait = Rng.FRand() < Who.ReadShare && Tries <= 1 ? 99.f : Rng.FRandRange(0.5f, 1.8f); } LineSeen += Dt; if (LineSeen > 0.45f) Picture(TEXT("talk"), 9.f); if (L && LineSeen > LineWait) { Tap(Rng.FRand() < 0.5f ? EKeys::E : Rng.FRand() < 0.5f ? EKeys::SpaceBar : EKeys::LeftMouseButton, 0.5f); } return; }
	if (Ms->GetChoices().Num()) { if (StepAge > 1.2f) Tap(Answer == 1 ? EKeys::One : Answer == 2 ? EKeys::Two : Try % 2 ? EKeys::Two : EKeys::One, 1.f); return; }
	FVector G; const bool bG = Ms->GetTarget(G);
	if (T.Id == TEXT("free") && Ms->GetPhase() == ESunsetMissionPhase::Free) { if (W->GetStars() > 0 && TryAge < FreeFor) Flee(Dt); else Roam(Dt); return; }
	if (Ms->GetPhase() == ESunsetMissionPhase::Free)
	{
		if (LeavePart == 1) { LeavePart = 2; Check(Ms->GetObjectiveText().IsEmpty() && Ms->GetTimeLeft() < 0.f && !Ms->IsTalking() && PC() && !PC()->InMenu() && !GetWorld()->IsPaused(), TEXT("the mission was left through the pause menu with the keyboard, he roams freely")); Say(TEXT("LEFT the mission")); }
		FreeAge += Dt; for (const FSunsetMissionInfo& I : Ms->GetMissionList()) if (I.Id == T.Id && I.State != ESunsetMissionState::Locked && I.Id != TEXT("eve_donus"))
		{
			if (W->GetStars() > 0) { Flee(Dt); return; } if (Me->IsDriving() ? Go(I.Start, true, Dt) : Me->Focus.IsValid() && Me->Focus->IsA<ASunsetMissionSpot>() && FVector::Dist2D(I.Start, Me->GetActorLocation()) < 330. ? true : Go(I.Start, true, Dt, 120.f)) { if (Look(I.Start + FVector(0, 0, 90), Dt) < 40.f) Tap(EKeys::E, 1.1f); } return;
		}
		return;
	}
	const FSunsetObjective* O = Ms->GetObjective(); if (!O) return; const FString Type = Ms->GetObjectiveType().ToString(); ASunsetVehicle* Need = Ms->Car(O->Def.Name(TEXT("car")));
	if (Ms->GetStep() != LastStep)
	{
		LastStep = Ms->GetStep(); StepAge = 0.f; StepPicture = 2.2f; Idle = 0.f; RouteTo = WayTo = FVector(1e9); FleeAge = 99.f; Trail.Reset(); Backs = 0; Ride = nullptr; const float Hour = USunsetSky::Get(this)->GetHour(); if (LastStep == 0) Audit(TEXT("start")); Say(FString::Printf(TEXT("STEP %d %s %.2f h '%s' time %.0f, health %.2f, car %.2f, stars %d"), LastStep, *Type, Hour, *Ms->GetObjectiveText().ToString(), Ms->GetTimeLeft(), Me->GetHealth01(), Me->GetVehicle() ? Me->GetVehicle()->GetHealth01() : -1.f, W->GetStars()));
		if (bFailAll && O->Def.Flag(TEXT("checkpoint")) && !FailedAt.Contains(LastStep)) { FailedAt.Add(LastStep); FailIn = Rng.FRandRange(2.f, 9.f); }
	}
	if (LeaveAt >= 0 && LeavePart == 0 && LastStep >= LeaveAt && StepAge > 6.f) { LeavePart = 1; Tap(EKeys::Escape, 3.f); return; }
	if (LeavePart == 1) { Tap(EKeys::Escape, 3.f); return; }
	if (FailIn > 0.f && (FailIn -= Dt) <= 0.f) { Ms->FailMission(FText::FromString(TEXT("test: failure at a checkpoint"))); return; }
	const float Left = Ms->GetTimeLeft(); if (Left >= 0.f) T.LeastTime = FMath::Min(T.LeastTime, Left); T.LeastHealth = FMath::Min(T.LeastHealth, Me->GetHealth01()); FSunsetMeter Bar; const bool bBar = Ms->GetMeter(Bar); if (bBar) T.LeastMeter = FMath::Min(T.LeastMeter, Bar.bHighIsGood ? Bar.Value : 1.f - Bar.Value);
	const bool bStomach = bBar && Bar.bHighIsGood && !O->Def.Has(TEXT("keep")) && Bar.Label.ToString() != TEXT("Strix"); const ESunsetBotDrive Mode = bStomach && Bar.Label.ToString() != TEXT("Keyif") ? ESunsetBotDrive::Smooth : Left >= 0.f && Left < 60.f ? ESunsetBotDrive::Hurry : ESunsetBotDrive::Normal;
	if (Type == TEXT("lose") && StepAge > 8.f) Picture(TEXT("chase"), 14.f); if (Type == TEXT("beat") && StepAge > 1.f) Picture(TEXT("fight"), 2.5f); if (Type == TEXT("race")) Picture(TEXT("race"), 18.f); if (Type == TEXT("follow")) Picture(TEXT("tail"), 18.f); if (Type == TEXT("taxi") || Type == TEXT("deliver")) Picture(TEXT("job"), 16.f);
	if (Type == TEXT("lose")) { if (Need && Me->GetVehicle() != Need) GetIn(Need, Dt); else Flee(Dt); return; }
	if (W->GetStars() > 0 && Type != TEXT("race") && Type != TEXT("beat") && !(Left >= 0.f && Left < 70.f)) { if (Need && Me->GetVehicle() != Need && FVector::Dist2D(Need->GetActorLocation(), Pos()) < 6000.) GetIn(Need, Dt); else Flee(Dt); return; }
	if (Type == TEXT("beat")) { Fight(Dt); return; } if (Type == TEXT("race")) { Race(Dt); return; } if (Type == TEXT("follow")) { Tail(Dt); return; } if (Type == TEXT("wait") || Type == TEXT("choose")) return;
	if (Type == TEXT("enter")) { GetIn(Need, Dt); return; } if (Type == TEXT("aboard")) { if (Me->GetVehicle() != Need) GetIn(Need, Dt); return; }
	if (Type == TEXT("taxi")) { if (Me->GetVehicle() != Need) GetIn(Need, Dt); else if (bG) Drive(G, Mode, Dt); return; }
	if (Type == TEXT("deliver"))
	{
		const TArray<FVector> All = Ms->GetTargets(); if (!All.Num()) return; if (Need && FVector::Dist2D(All[0], Need->GetActorLocation()) < 200.) { GetIn(Need, Dt); return; }		// "back to the van"
		const FVector To = All[0]; const bool bVan = Need && FVector::Dist2D(Need->GetActorLocation(), To) < 3800.; if (Me->GetVehicle() == Need && Need) { Go(To, true, Dt); return; } if (!bVan) { GetIn(Need, Dt); return; }
		if (Me->Focus.IsValid() && Me->Focus->IsA<ASunsetMissionSpot>()) Tap(EKeys::E, 0.9f); else if (Walk(To, Dt, 90.f)) { Look(To + FVector(0, 0, 90), Dt); Tap(EKeys::E, 0.9f); } return;
	}
	if (!bG) return; const bool bOut = Type == TEXT("talk") || Type == TEXT("collect") || O->Def.Flag(TEXT("foot"));
	if (Need && Me->GetVehicle() != Need && Type == TEXT("goto")) { GetIn(Need, Dt); return; }
	if (bOut && !Me->IsDriving() && !O->Def.Flag(TEXT("foot")) && !O->Def.Flag(TEXT("touch")) && Me->Focus.IsValid() && Me->Focus->IsA<ASunsetMissionSpot>() && FVector::Dist2D(G, Me->GetActorLocation()) < 330.) { if (Tap(EKeys::E, 0.9f)) return; }
	if (Go(G, bOut, Dt, O->Def.Flag(TEXT("foot")) ? 60.f : 110.f, Mode) && Type != TEXT("goto") && !O->Def.Flag(TEXT("touch"))) { Look(G + FVector(0, 0, 90), Dt); Tap(EKeys::E, 0.9f); }
}

void USunsetTest_BotChase::Defaults() { for (int32 I = 0; I < 4; ++I) Hunts.Append({ { TEXT("strix"), 2 }, { TEXT("meridian"), 3 }, { TEXT("meridian"), 4 } }); }

void USunsetTest_BotMission::StartChase()
{
	if (HuntCar.IsValid()) { C()->ExitVehicle(true); HuntCar->Destroy(); } if (++Hunt >= Hunts.Num()) { for (const auto& X : HuntSum) Check(X.Value.X > 0, FString::Printf(TEXT("%s: %d of %d escapes"), *X.Key, X.Value.X, X.Value.Y)); Hunts.Reset(); Finish(); return; }
	USunsetWanted* W = USunsetWanted::Get(this); W->Clear(); USunsetPolice::Get(this)->RemoveAll(); if (C()->IsDead()) C()->Revive(); C()->Heal(100.f); static const TCHAR* Places[] = { TEXT("road:depot"), TEXT("road:marina"), TEXT("road:dealer"), TEXT("road:hotel_miramar") }; const FSunsetPlace At = FSunsetPlace::Resolve(GetWorld(), Places[Hunt / 3 % 2]);
	USunsetTraffic::Get(this)->ClearArea(At.Pos, 1500.f); ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), Hunts[Hunt].Key, At.Transform(), ESunsetVehicleMode::Parked); if (!V) return; V->bKeep = V->bPlayerOwned = true; HuntCar = V; C()->EnterVehicle(V, true); static const float Eases[] = { 1.f, 1.f, 0.7f, 0.45f, 0.33f, 0.33f }; float Ease = Eases[FMath::Clamp(Hunts[Hunt].Value, 0, 5)]; FParse::Value(FCommandLine::Get(), TEXT("BotEase="), Ease); W->SetEase(Ease, Hunts[Hunt].Value); W->SetStars(Hunts[Hunt].Value); HuntAge = SeenFor = GapSum = Speeds = 0.f; GapN = 0; FleeAge = 99.f; RouteTo = FVector(1e9); T = FTry(); T.Id = TEXT("chase"); T.Number = Hunt + 1; TryAge = 0.f;
}

void USunsetTest_BotMission::Chase(float Dt)
{
	const USunsetWanted* W = USunsetWanted::Get(this); if (Hunt < 0) { StartChase(); return; } HuntAge += Dt; ASunsetVehicle* V = HuntCar.Get(); if (!V) { StartChase(); return; }
	double Near = 1e9; if (const ASunsetHUD* H = ASunsetHUD::Get(this)) for (const auto& A : H->Police) if (A.IsValid()) Near = FMath::Min(Near, FVector::Dist2D(A->GetActorLocation(), Pos())); if (Near < 1e8) { GapSum += float(Near) / 100.f; ++GapN; } SeenFor += W->IsSeen() ? Dt : 0.f; Speeds += V->GetSpeedKmh() * Dt;
	const TCHAR* End = T.Busted || W->IsBusted() ? TEXT("arrested") : T.Died ? TEXT("knocked out") : W->GetStars() == 0 && HuntAge > 1.f ? TEXT("ESCAPED") : V->IsWrecked() ? TEXT("car wrecked") : HuntAge > 240.f ? TEXT("still hunted after 240 s") : nullptr;
	if (End)
	{
		const FString Key = FString::Printf(TEXT("%s, %d stars"), *Hunts[Hunt].Key.ToString(), Hunts[Hunt].Value); FIntPoint& S = HuntSum.FindOrAdd(Key, FIntPoint(0, 0)); ++S.Y; S.X += FCString::Strcmp(End, TEXT("ESCAPED")) == 0; const FString Line = FString::Printf(TEXT("%s in %.0f s, seen %.0f s, mean gap %.0f m, %.0f km/h, car %.2f, %d crashes, most stars %d"), End, HuntAge, SeenFor, GapSum / FMath::Max(1, GapN), Speeds / HuntAge, V->GetHealth01(), T.Crashes, T.Stars);
		Say(FString::Printf(TEXT("CHASE %s: %s"), *Key, *Line)); Note(FString::Printf(TEXT("%02d %s"), Hunt + 1, *Key), Line); if (!C()->IsArrested() && !C()->IsDead()) StartChase(); else HuntCar->Destroy(); return;
	}
	Flee(Dt);
}

void USunsetTest_BotMission::Step(float Dt, float Time)
{
	if (const USunsetSky* Sky = USunsetSky::Get(this)) { const float Hour = Sky->GetHour(); if (HourWas > 0.f && Hour < HourWas - 0.01f && HourWas < 23.5f && !bRetried && M()->GetPhase() == ESunsetMissionPhase::Running) Say(FString::Printf(TEXT("FINDING: the clock jumps back from %.2f to %.2f"), HourWas, Hour)); HourWas = Hour; if (M()->GetPhase() == ESunsetMissionPhase::Running) bRetried = false; }
	Now += Dt; const ASunsetHUD* H = ASunsetHUD::Get(this); if (FPlatformTime::Seconds() - WallStart > WallLimit) { Say(TEXT("out of wall clock time")); if (Hunts.Num()) { Hunt = Hunts.Num(); StartChase(); return; } if (T.Fails || TryAge > 1.f) { FTry X = T; X.Why += TEXT(" (cut off by the clock)"); Note(TEXT("unfinished"), FString::Printf(TEXT("%s try %d after %.0f s: %d failures %s"), *X.Id.ToString(), X.Number, TryAge, X.Fails, *X.Why)); } Summary(); return; }
	if (H && H->IsMenuOpen()) { Menu(Dt); return; } MenuAge = 0.f; if (GetWorld()->IsPaused()) return; TryAge += Dt; PictureIn -= Dt; if (StepPicture > 0.f && (StepPicture -= Dt) <= 0.f) Picture(TEXT("step"), 1.f);
	if (T.bDone && !Hunts.Num()) { NextMission(true); return; } if (T.Fails >= 12 || TryAge > 1500.f) { Say(TEXT("nobody would try this any longer")); M()->GiveUp(); NextMission(false); return; }
	if ((Tell -= Dt) <= 0.f) { Tell = 10.f; const ASunsetVehicle* V = C()->GetVehicle(); const USunsetWanted* W = USunsetWanted::Get(this); FVector G; const bool bG = M()->GetTarget(G); FString Rows; for (const auto& X : M()->GetRows()) Rows += TEXT(" ") + X.Key.ToString() + TEXT(" ") + X.Value.ToString(); FSunsetMeter B; const bool bB = M()->GetMeter(B);
		Say(FString::Printf(TEXT("... %s, %.0f km/h, %.0f m to go, time %.0f, hp %.2f, car %.2f%s%s, stars %d%s, '%s'"), V ? *V->GetSpec().Id.ToString() : TEXT("foot"), V ? V->GetSpeedKmh() : C()->GetVelocity().Size2D() * 0.036, bG ? FVector::Dist2D(G, Pos()) / 100. : -1., M()->GetTimeLeft(), C()->GetHealth01(), V ? V->GetHealth01() : -1.f, *(Rows + (V ? FString() : FString::Printf(TEXT(" yaw %.0f way %d/%d"), PC()->GetControlRotation().Yaw, WayAt, Way.Num()))), bB ? *FString::Printf(TEXT(", bar %.2f"), B.Value) : TEXT(""), W->GetStars(), W->GetStars() ? *FString::Printf(TEXT(" search %.2f seen %d blips %d"), W->GetSearch01(), W->IsSeen(), H ? H->Police.Num() : 0) : TEXT(""), *M()->GetObjectiveText().ToString())); }
	// now and then his eyes are on the map or the phone: the fingers go on with what they did
	if ((DizzyIn -= Dt) <= 0.f) { DizzyIn = Rng.FRandRange(18.f, 45.f); Dizzy = Rng.FRandRange(0.35f, 0.8f); }
	if ((Dizzy -= Dt) > 0.f && Coming.Num()) { Want = Coming.Last().Down; Commit(Dt); return; }
	if (Hunts.Num()) { if (!C()->IsArrested() && !C()->IsDead()) Chase(Dt); Commit(Dt); return; } Play(Dt); Commit(Dt);
}
