#include "Missions/SunsetMissions.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetObjective.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "QA/SunsetTest.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"
#if __has_include("Audio/SunsetAudio.h")	// spoken lines come with the audio branch
#include "Audio/SunsetAudio.h"
#define SUNSET_VOICES 1
#else
#define SUNSET_VOICES 0
#endif

#define LOCTEXT_NAMESPACE "SunsetMissions"

/** Times and tolerances of the mission flow. */
namespace SunsetFlow
{
	constexpr float LineGap = 0.18f;				// silence between two lines, seconds
	constexpr float CallAfter = 7.f;				// a call comes this long after a mission
	constexpr float HintAgain = 24.f;				// the keys of the first mission are shown again if he still stands there
	constexpr float RetryAfter = 4.5f;				// without a failure screen the mission starts again by itself
	constexpr float DuskSlow = 0.6f;				// hours before the end of a scene's light from which the clock runs slower and slower
	constexpr int32 RetryLimit = 4;					// ... but not for ever
	constexpr float LeaveCar = 25000.f, LeaveTime = 20.f;	// needed car left behind: distance and patience
	constexpr float SightIn = 13000.f, SightOut = 17000.f;	// people at the mission starts exist only near the player
	// ride comfort: accelerations in m/s2 that a passenger accepts, and how fast the bar falls and recovers
	constexpr float ComfortFree = 4.2f, ComfortLoss = 0.040f, ComfortBack = 0.022f, ComfortCrash = 0.011f;	// a corner at 25 km/h costs about a tenth, at 30 a quarter
	// what Benny lets out of himself: loss of the bar in one bend, braking in m/s2 for so many seconds, impact in km/h; the rest between two noises, and how long the last one counts as recent
	constexpr float SickLoss = 0.12f, ScreamBrake = 7.5f, ScreamAfter = 0.3f, ScreamCrash = 10.f, NoiseRest = 6.1f, SickAgain = 12.f;	// the rest is a little over 6 s, because a crash is reported in the middle of a frame
}

USunsetMissions* USunsetMissions::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetMissions>() : nullptr;
}

// --- set-up

void USunsetMissions::Initialize(FSubsystemCollectionBase& Collection) { Super::Initialize(Collection); Load(); }

void USunsetMissions::Load()
{
	Root = FSunsetJson::File(TEXT("missions.json")); Defs.Reset();
	for (const FSunsetJson& J : Root.List(TEXT("missions")))
	{
		FDef D; D.Id = J.Name(TEXT("id")); D.Title = J.Text(TEXT("title")); D.Giver = J.Text(TEXT("giver")); D.Summary = J.Text(TEXT("summary")); D.bStory = J.Flag(TEXT("story")); D.bRepeat = J.Flag(TEXT("repeat")); D.Reward = int32(J.Num(TEXT("reward")));
		for (const FString& S : J.Strings(TEXT("requires"))) D.Requires.Add(FName(*S)); D.Json = J; D.Steps = J.List(TEXT("steps")); Defs.Add(MoveTemp(D));
	}
	UE_LOG(LogSunset, Display, TEXT("Missions: %d loaded"), Defs.Num());
}

void USunsetMissions::OnWorldBeginPlay(UWorld& InWorld) { Super::OnWorldBeginPlay(InWorld); Listen(); }

void USunsetMissions::Listen()
{
	USunsetEvents* E = USunsetEvents::Get(this); if (!E) return;
	E->OnPlayerDied.AddWeakLambda(this, [this] { if (Phase != ESunsetMissionPhase::Free) bWaitRespawn = true; if (Phase == ESunsetMissionPhase::Running) { FailMission(LOCTEXT("Died", "Hastanelik oldun.")); } });
	E->OnPlayerBusted.AddWeakLambda(this, [this] { if (Phase != ESunsetMissionPhase::Free) bWaitRespawn = true; if (Phase == ESunsetMissionPhase::Running) { FailMission(LOCTEXT("Busted", "Polis seni yakaladı.")); } });
	E->OnPlayerRespawned.AddWeakLambda(this, [this] { bWaitRespawn = false; });
	E->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* V, AActor*, float Kmh) { const ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!ComfortLabel.IsEmpty() && C && V && C->GetVehicle() == V) { Comfort = FMath::Max(0.f, Comfort - Kmh * SunsetFlow::ComfortCrash * ComfortSense); if (Kmh > SunsetFlow::ScreamCrash) PassengerNoise(TEXT("benny_scream")); } });
}

void USunsetMissions::Deinitialize() { Objective.Reset(); Super::Deinitialize(); }

bool USunsetMissions::IsLive() const
{
	if (bForceLive) return true; const UWorld* W = GetWorld(); const USunsetGameInstance* G = W ? Cast<USunsetGameInstance>(W->GetGameInstance()) : nullptr; return G && G->bInGame;
}

/** Another save was loaded or a new game started. */
void USunsetMissions::Reset()
{
	if (Phase != ESunsetMissionPhase::Free) EndMission();
	for (auto& L : Leftovers) if (L.Value.IsValid()) L.Value->Destroy(); Leftovers.Reset();
	Messages.Reset(); Lines.Reset(); LineLeft = 0.f; GuideTo = NAME_None; Refused.Reset(); CallDelay = 2.f; bStartsDirty = true; bWaitRespawn = false;
	// old calls stay readable in the phone
	const USunsetProfile* P = USunsetProfile::Get(this); if (P) for (const FDef& D : Defs) if (const FSunsetJson C = D.Json.Obj(TEXT("call")); C && P->IsUnlocked(FName(*(TEXT("call_") + D.Id.ToString())))) Messages.Add({C.Text(TEXT("from")), C.Text(TEXT("sms")), D.Id, 0.f});
	for (int32 I = Defs.Num() - 1; I >= 0; --I) if (Defs[I].bStory && StateOf(Defs[I]) == ESunsetMissionState::Available) GuideTo = Defs[I].Id;
}

// --- questions

ESunsetMissionState USunsetMissions::StateOf(const FDef& D) const
{
	if (D.Id == Active) return ESunsetMissionState::Active; const USunsetProfile* P = USunsetProfile::Get(this); if (!P) return ESunsetMissionState::Locked;
	if (P->IsMissionDone(D.Id)) return ESunsetMissionState::Done;
	for (const FName R : D.Requires) if (!P->IsMissionDone(R)) return ESunsetMissionState::Locked;
	return ESunsetMissionState::Available;
}

FText USunsetMissions::GetObjectiveText() const { return Phase == ESunsetMissionPhase::Running && Objective ? Objective->Text() : FText(); }
FText USunsetMissions::GetActiveTitle() const { const FDef* D = Find(Active); return D ? D->Title : FText(); }
float USunsetMissions::GetTimeLeft() const { return Phase == ESunsetMissionPhase::Running ? TimeLeft : -1.f; }
FName USunsetMissions::GetObjectiveType() const { return Phase == ESunsetMissionPhase::Running && Objective ? Objective->Def.Name(TEXT("type")) : NAME_None; }
int32 USunsetMissions::GetCountdown() const { return Objective ? Objective->Countdown() : -1; }
TArray<FText> USunsetMissions::GetChoices() const { return Objective ? Objective->Choices() : TArray<FText>(); }
void USunsetMissions::Choose(int32 Index) { if (Objective) Objective->Choose(Index); }
TArray<TPair<FText, FText>> USunsetMissions::GetRows() const { TArray<TPair<FText, FText>> R; if (Phase == ESunsetMissionPhase::Running && Objective) Objective->Rows(R); return R; }

TArray<FVector> USunsetMissions::GetTargets() const
{
	TArray<FVector> T; if (Phase == ESunsetMissionPhase::Running && Objective) Objective->Targets(T);
	else if (Phase == ESunsetMissionPhase::Free && IsLive()) if (const FDef* D = Find(GuideTo); D && StateOf(*D) == ESunsetMissionState::Available) { const TWeakObjectPtr<ASunsetMissionSpot>* S = Starts.Find(GuideTo); if (S && S->IsValid()) T.Add((*S)->GetActorLocation()); }
	return T;
}
bool USunsetMissions::GetTarget(FVector& Out) const { const TArray<FVector> T = GetTargets(); if (T.Num()) Out = T[0]; return T.Num() > 0; }

bool USunsetMissions::GetWay(TArray<FVector>& Out) const { return Phase == ESunsetMissionPhase::Running && Objective && Objective->Way(Out); }
bool USunsetMissions::GetMeter(FSunsetMeter& Out) const
{
	if (Phase != ESunsetMissionPhase::Running) return false; if (Objective && Objective->Meter(Out)) return true;
	if (!ComfortLabel.IsEmpty()) { Out = { ComfortLabel, Comfort, true }; return true; }
	if (const ASunsetVehicle* V = KeepCar.IsNone() ? nullptr : Car(KeepCar)) { Out = { KeepLabel, FMath::Clamp((V->GetHealth01() - KeepMin) / FMath::Max(0.01f, 1.f - KeepMin), 0.f, 1.f), true }; return true; }
	return false;
}

TArray<FSunsetMissionInfo> USunsetMissions::GetMissionList() const
{
	TArray<FSunsetMissionInfo> Out; const USunsetProfile* P = USunsetProfile::Get(this);
	for (const FDef& D : Defs)
	{
		FSunsetMissionInfo I; I.Id = D.Id; I.Title = D.Title; I.Giver = D.Giver; I.Summary = D.Summary; I.State = StateOf(D); I.bStory = D.bStory; I.bRepeatable = D.bRepeat; I.Reward = D.Reward; const TWeakObjectPtr<ASunsetMissionSpot>* Ring = Starts.Find(D.Id); I.Start = Ring && Ring->IsValid() ? (*Ring)->GetActorLocation() : Place(D.Json.Obj(TEXT("start")).Str(TEXT("at"))).Pos;
		if (P && P->Data) if (const float* B = P->Data->Stats.Find(FName(*(TEXT("best_") + D.Id.ToString())))) I.BestSeconds = *B; Out.Add(I);
	}
	return Out;
}

TArray<FSunsetMapMarker> USunsetMissions::GetMapMarkers() const
{
	TArray<FSunsetMapMarker> Out; if (!IsLive()) return Out;
	if (Phase == ESunsetMissionPhase::Running) { bool bMain = true; for (const FVector& T : GetTargets()) { Out.Add({T, ESunsetMarker::Target, FText(), bMain}); bMain = false; } if (Objective) Objective->Markers(Out); }
	else for (const FDef& D : Defs) if (const TWeakObjectPtr<ASunsetMissionSpot>* S = Starts.Find(D.Id); S && S->IsValid()) Out.Add({(*S)->GetActorLocation(), D.bStory ? ESunsetMarker::Mission : ESunsetMarker::SideJob, D.Title, D.Id == GuideTo});
	const USunsetShops* Sh = USunsetShops::Get(this); const USunsetProfile* P = USunsetProfile::Get(this); const ASunsetCharacter* C = ASunsetCharacter::Get(this);
	if (Sh && P && P->Data) for (const FSunsetOwnedVehicle& O : P->Data->Vehicles) if (const ASunsetVehicle* V = Sh->GetOwnedCar(O.Model); V && (!C || C->GetVehicle() != V)) Out.Add({V->GetActorLocation(), ESunsetMarker::Car, V->GetSpec().Name, false});
	return Out;
}

// --- people and cars

ASunsetVehicle* USunsetMissions::Car(FName Key) const { const TWeakObjectPtr<ASunsetVehicle>* V = Cars.Find(Key); return V ? V->Get() : nullptr; }
ASunsetMissionPerson* USunsetMissions::Person(FName Key) const { const TWeakObjectPtr<ASunsetMissionPerson>* P = People.Find(Key); return P ? P->Get() : nullptr; }

FSunsetPlace USunsetMissions::Place(const FString& Spec) const
{
	FString K, V; if (Spec.Split(TEXT(":"), &K, &V))
	{
		const AActor* A = K == TEXT("car") ? static_cast<const AActor*>(Car(FName(*V))) : K == TEXT("person") ? static_cast<const AActor*>(Person(FName(*V))) : nullptr;
		if (A) { FSunsetPlace P; P.Pos = FSunsetPlace::Ground(GetWorld(), A->GetActorLocation()); P.Yaw = A->GetActorRotation().Yaw; P.bOk = true; return P; }
	}
	return FSunsetPlace::Resolve(GetWorld(), Spec);
}

FText USunsetMissions::PersonName(FName Key) const { const FDef* D = Find(Active); const FSunsetJson P = D ? D->Json.Obj(TEXT("people")).Obj(*Key.ToString()) : FSunsetJson(); const FText Local = P.Text(TEXT("name")); return Local.IsEmpty() ? Root.Obj(TEXT("cast")).Obj(*Key.ToString()).Text(TEXT("name")) : Local; }

ASunsetMissionPerson* USunsetMissions::Speaker(const FText& Who) const
{
	ASunsetMissionPerson* Best = nullptr; const ASunsetCharacter* C = ASunsetCharacter::Get(this); double Near = FMath::Square(2500.);	// further away it is a voice on the phone
	for (const auto& P : People) if (P.Value.IsValid() && C && PersonName(P.Key).EqualTo(Who)) if (const double D = FVector::DistSquared2D(P.Value->GetActorLocation(), C->GetActorLocation()); D < Near) { Near = D; Best = P.Value.Get(); }
	return Best;
}

/** Far enough, and not in view. A car he came with stays until he starts something new. */
bool USunsetMissions::MayRemove(const AActor* A) const
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C || A == C->GetVehicle() || A == LastRide.Get()) return false;
	const double Far = FVector::Dist2D(A->GetActorLocation(), C->GetActorLocation()); return Far > (A->IsA<ASunsetVehicle>() ? 20000. : 7000.) && (Far > 40000. || !A->WasRecentlyRendered(1.f));
}

ASunsetVehicle* USunsetMissions::SpawnCar(FName Key, const FSunsetPlace* At)
{
	if (ASunsetVehicle* Old = Car(Key)) return Old; const FDef* D = Find(Active); const FSunsetJson J = D ? D->Json.Obj(TEXT("cars")).Obj(*Key.ToString()) : FSunsetJson(); if (!J) return nullptr;
	const FSunsetPlace P = At ? *At : Place(J.Str(TEXT("at"))).Clear(GetWorld(), true); if (!P.bOk) return nullptr; const FLinearColor Paint = J.Color(TEXT("paint"), FLinearColor(0.5f, 0.5f, 0.52f));
	if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->ClearArea(P.Pos, 450.f);
	// his own car stands there: it moves to the next bay; an old mission car goes
	USunsetShops* Sh = USunsetShops::Get(this); const ASunsetCharacter* C = ASunsetCharacter::Get(this); TArray<FName> Move;
	// ... and what he left standing in the lane right in front of it
	const auto InTheWay = [&P](const ASunsetVehicle* X) { const FVector L = FTransform(FRotator(0, P.Yaw, 0), P.Pos).InverseTransformPosition(X->GetActorLocation()); return L.X > 0 && L.X < 1700 && FMath::Abs(L.Y) < 210; };
	for (ASunsetVehicle* X : ASunsetVehicle::GetAll(GetWorld())) if (const bool bNear = X && FVector::Dist2D(X->GetActorLocation(), P.Pos) < 450.f; X && (!C || X != C->GetVehicle()) && (bNear || (!X->GetDriver() && X->GetMode() != ESunsetVehicleMode::Kinematic && InTheWay(X))))
	{
		if (Sh && Sh->GetOwnedCar(X->GetSpec().Id) == X) Move.Add(X->GetSpec().Id); else if (Leftovers.ContainsByPredicate([X](const TPair<FName, TWeakObjectPtr<AActor>>& L) { return L.Value == X; }) || (!bNear && !X->bKeep)) X->Destroy();
	}
	if (Move.Num()) Sh->StoreCars();
	ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), J.Name(TEXT("model")), FTransform(FRotator(0, P.Yaw, 0), P.Pos), ESunsetVehicleMode::Parked, &Paint); if (!V) return nullptr;
	V->bKeep = true; V->bPlayerOwned = !J.Flag(TEXT("stolen")); if (J.Has(TEXT("health"))) V->SetHealth01(float(J.Num(TEXT("health"), 1))); Cars.Add(Key, V); for (const FName Model : Move) Sh->FetchCar(Model, P.Pos); return V;
}

ASunsetMissionPerson* USunsetMissions::SpawnPerson(FName Key, const FSunsetPlace* At)
{
	if (ASunsetMissionPerson* Old = Person(Key)) return Old; const FDef* D = Find(Active); const FSunsetJson J = D ? D->Json.Obj(TEXT("people")).Obj(*Key.ToString()) : FSunsetJson(), Cast = Root.Obj(TEXT("cast")).Obj(*Key.ToString());
	const FSunsetPlace P = At ? *At : Place(J.Str(TEXT("at"))).Clear(GetWorld()); if (!P.bOk) return nullptr; const FSunsetJson& L = J.Has(TEXT("look")) || !Cast ? J : Cast;
	ASunsetMissionPerson* A = Reuse(Key, P.Pos); if (!A) A = ASunsetMissionPerson::Spawn(GetWorld(), L.Has(TEXT("look")) ? L.Name(TEXT("look")) : Key, P, L.Flag(TEXT("female"))); if (!A) return nullptr;
	A->LookAt(ASunsetCharacter::Get(this)); if (J.Has(TEXT("anim"))) A->Play(J.Str(TEXT("anim")), true); People.Add(Key, A); return A;
}

ASunsetMissionPerson* USunsetMissions::Reuse(FName Key, const FVector& At)
{
	ASunsetMissionPerson* Out = nullptr;
	Leftovers.RemoveAll([&](TPair<FName, TWeakObjectPtr<AActor>>& L)
	{
		ASunsetMissionPerson* P = L.Key == Key ? Cast<ASunsetMissionPerson>(L.Value.Get()) : nullptr; if (!P) return false;
		if (!Out && !P->IsDead() && FVector::Dist2D(P->GetActorLocation(), At) < 500.f) Out = P; else P->Destroy(); return true;
	});
	return Out;
}

void USunsetMissions::RemoveCar(FName Key) { if (ASunsetVehicle* V = Car(Key)) { if (ASunsetCharacter* C = ASunsetCharacter::Get(this); C && C->GetVehicle() == V) C->ExitVehicle(true); for (auto& P : People) if (P.Value.IsValid() && P.Value->GetSeatCar() == V) P.Value->Leave(); V->Destroy(); } Cars.Remove(Key); }
void USunsetMissions::RemovePerson(FName Key) { if (ASunsetMissionPerson* P = Person(Key)) P->Destroy(); People.Remove(Key); }

// --- actions of a step

// The police branch can switch itself off (SetEnabled); before it is merged only the stars can be cleared, which TickRules does every frame.
template <class T> static auto SwitchPolice(T* W, bool bOn, int) -> decltype(W->SetEnabled(bOn)) { W->SetEnabled(bOn); }
template <class T> static void SwitchPolice(T* W, bool bOn, long) {}
void USunsetMissions::SetNoPolice(bool bOff) { if (bNoPolice == bOff) return; bNoPolice = bOff; if (USunsetWanted* W = USunsetWanted::Get(this)) SwitchPolice(W, !bOff, 0); }

static void Fade(const UWorld* W, float Seconds) { if (APlayerController* PC = W->GetFirstPlayerController(); PC && PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1, 0, Seconds, FLinearColor::Black); }
/** The clock jumps: from day to night the renderer needs about two seconds until the light of the day has left the streets, so it stays black that long (more than 1 is black as well). */
static void FadeToHour(const UWorld* W, USunsetSky* Sky, float Hour)
{
	const float Way = FMath::Abs(FMath::FindDeltaAngleDegrees(Sky->GetHour() * 15.f, Hour * 15.f)) / 15.f; APlayerController* PC = W->GetFirstPlayerController(); Sky->SetHour(Hour);
	if (Way < 1.f) Fade(W, 1.6f); else if (PC && PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(3.4f, 0.f, 3.8f, FLinearColor::Black);
}

void USunsetMissions::Act(const FSunsetJson& Do)
{
	USunsetEvents* E = USunsetEvents::Get(this); ASunsetCharacter* C = ASunsetCharacter::Get(this);
	if (Do.Has(TEXT("if")) && !Flags.Contains(Do.Name(TEXT("if")))) return;
	if (Do.Has(TEXT("car"))) SpawnCar(Do.Name(TEXT("car")));
	for (const FString& S : Do.Strings(TEXT("person"))) SpawnPerson(FName(*S));
	if (Do.Has(TEXT("remove"))) { RemoveCar(Do.Name(TEXT("remove"))); RemovePerson(Do.Name(TEXT("remove"))); }
	if (Do.Has(TEXT("board"))) if (ASunsetMissionPerson* P = Person(Do.Name(TEXT("board")))) P->Board(Do.Has(TEXT("in")) ? Car(Do.Name(TEXT("in"))) : C ? C->GetVehicle() : nullptr, int32(Do.Num(TEXT("seat"), 1)), Do.Flag(TEXT("now")));
	if (Do.Has(TEXT("leave"))) if (ASunsetMissionPerson* P = Person(Do.Name(TEXT("leave")))) P->Leave();
	if (Do.Has(TEXT("walk"))) if (ASunsetMissionPerson* P = Person(Do.Name(TEXT("walk")))) if (const FSunsetPlace To = Place(Do.Str(TEXT("to"))); To.bOk) P->WalkTo(To.Pos);
	if (Do.Has(TEXT("play"))) if (ASunsetMissionPerson* P = Person(Do.Name(TEXT("play")))) P->Play(Do.Str(TEXT("anim")), Do.Flag(TEXT("loop")));
	if (Do.Has(TEXT("stars"))) if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetStars(int32(Do.Num(TEXT("stars"))));
	if (Do.Has(TEXT("traffic"))) if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Density = OldDensity * float(Do.Num(TEXT("traffic")));
	if (Do.Has(TEXT("hour"))) if (USunsetSky* Sky = USunsetSky::Get(this)) { HourWas = float(Do.Num(TEXT("hour"))); FadeToHour(GetWorld(), Sky, HourWas); HourEnd = float(Do.Num(TEXT("until"), -1)); }
	if (Do.Has(TEXT("weather"))) if (USunsetSky* Sky = USunsetSky::Get(this)) { const FString W = Do.Str(TEXT("weather")); Sky->SetWeather(W == TEXT("rain") ? ESunsetWeather::Rain : W == TEXT("overcast") ? ESunsetWeather::Overcast : W == TEXT("cloudy") ? ESunsetWeather::PartlyCloudy : ESunsetWeather::Clear, float(Do.Num(TEXT("over"), 20))); }
	if (Do.Has(TEXT("heal")) && C) C->Heal(float(Do.Num(TEXT("heal"))));
	if (Do.Has(TEXT("money"))) Earn(int32(Do.Num(TEXT("money"))), Do.Text(TEXT("reason")));
	if (Do.Has(TEXT("flag"))) Flags.Add(Do.Name(TEXT("flag")));
	if (Do.Has(TEXT("sound")) && E && C) E->Sound(Do.Name(TEXT("sound")), C->GetActorLocation());
	if (Do.Has(TEXT("hint")) && E) { E->Notify(Do.Text(TEXT("hint")), ESunsetNotify::Info); if (const FDef* D = Find(Active); D && D->Json.Obj(TEXT("start")).Flag(TEXT("auto"))) { KeyHint = Do.Text(TEXT("hint")); KeyHintIn = SunsetFlow::HintAgain; KeyHintLeft = 2; } }
	if (Do.Has(TEXT("nopolice"))) SetNoPolice(Do.Flag(TEXT("nopolice")));
	if (Do.Has(TEXT("keep"))) { KeepCar = Do.Name(TEXT("keep")); KeepMin = float(Do.Num(TEXT("min"), 0.5)); KeepLabel = Do.Has(TEXT("label")) ? Do.Text(TEXT("label")) : LOCTEXT("CarState", "Aracın durumu"); }
	if (Do.Has(TEXT("comfort"))) SetComfort(Do.Text(TEXT("comfort")), float(Do.Num(TEXT("sense"), 1)) * (1.f - 0.4f * Mercy()));
	if (Do.Has(TEXT("timer"))) TimeLeft = Do.Num(TEXT("timer")) > 0 ? float(Do.Num(TEXT("timer"))) * (1.f + 0.4f * Mercy()) : -1.f;
}

void USunsetMissions::Earn(int32 Amount, const FText& Reason) { Earned += Amount; if (USunsetProfile* P = USunsetProfile::Get(this)) P->AddMoney(Amount, FText::Format(LOCTEXT("Earned", "+{0}  {1}"), SunsetMoney(Amount), Reason)); }

void USunsetMissions::SetComfort(const FText& Label, float Sensitivity) { ComfortLabel = Label; ComfortSense = Sensitivity; Comfort = 1.f; BendLoss = HardBrake = 0.f; SmoothAccel = FVector::ZeroVector; const ASunsetCharacter* C = ASunsetCharacter::Get(this); OldVelocity = C && C->GetVehicle() ? C->GetVehicle()->GetVelocity() : FVector::ZeroVector; }

void USunsetMissions::Say(const TArray<FSunsetLine>& In, bool bReplace) { if (!In.Num()) return; if (bReplace) { Lines.Reset(); LineLeft = LineGap = 0.f; } Lines.Append(In); }

// --- mission flow

bool USunsetMissions::StartMission(FName Id)
{
	const FDef* D = Find(Id); USunsetEvents* E = USunsetEvents::Get(this); const ASunsetCharacter* C = ASunsetCharacter::Get(this);
	if (!D || Phase != ESunsetMissionPhase::Free || !D->Steps.Num() || !C || C->IsDead() || C->IsArrested()) return false;
	const ESunsetMissionState S = StateOf(*D); if (S == ESunsetMissionState::Locked || (S == ESunsetMissionState::Done && !D->bRepeat)) return false;
	if (const USunsetWanted* W = USunsetWanted::Get(this); W && W->GetStars() > 0) { if (E) E->Notify(LOCTEXT("LosePolice", "Önce peşindeki polisi atlat."), ESunsetNotify::Warning); return false; }
	Active = Id; Phase = ESunsetMissionPhase::Running; MissionSeconds = 0.f; Earned = Progress = 0; ProgressStep = INDEX_NONE; ExtraRows.Reset(); Flags.Reset(); Said.Reset(); FailsInRow = 0; Lines.Reset(); LineLeft = 0.f; LastRide = nullptr; bCounted = false; NoiseAge = SickAge = 99.f; if (GuideTo == Id) GuideTo = NAME_None;
	if (const USunsetTraffic* T = USunsetTraffic::Get(this)) OldDensity = T->Density;
	// the person who gives the mission stays and becomes part of it
	const FName Key = D->Json.Obj(TEXT("start")).Name(TEXT("person")); if (TWeakObjectPtr<ASunsetMissionPerson>* G = Givers.Find(Id); G && G->IsValid()) { People.Add(Key, *G); Givers.Remove(Id); } else if (!Key.IsNone()) { const FSunsetPlace At = Place(D->Json.Obj(TEXT("start")).Str(TEXT("at"))).Clear(GetWorld()); SpawnPerson(Key, &At); }
	// what the last job left in front of the door goes while the picture cuts to the conversation
	const bool bCut = D->Steps[0].Str(TEXT("type")) == TEXT("talk"); Leftovers.RemoveAll([C, bCut](TPair<FName, TWeakObjectPtr<AActor>>& L) { ASunsetVehicle* V = Cast<ASunsetVehicle>(L.Value.Get()); if (!V || V == C->GetVehicle() || (!bCut && V->WasRecentlyRendered(1.f) && FVector::Dist2D(V->GetActorLocation(), C->GetActorLocation()) < 9000.)) return false; V->Destroy(); return true; });
	RefreshStarts(); UE_LOG(LogSunset, Display, TEXT("Mission started: %s"), *Id.ToString());
	if (E) { E->OnMissionStarted.Broadcast(Id); E->Sound(TEXT("mission_start"), C->GetActorLocation()); }
	if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetLenient(true); BeginStep(0); return true;
}

void USunsetMissions::BeginStep(int32 Index, bool bFromCheckpoint)
{
	const FDef* D = Find(Active); if (!D) return;
	while (D->Steps.IsValidIndex(Index) && ((D->Steps[Index].Has(TEXT("if")) && !Flags.Contains(D->Steps[Index].Name(TEXT("if")))) || (D->Steps[Index].Has(TEXT("unless")) && Flags.Contains(D->Steps[Index].Name(TEXT("unless")))))) ++Index;
	if (!D->Steps.IsValidIndex(Index)) { Complete(); return; }
	KeyHintLeft = 0; Step = Index; if (Step > ProgressStep) { Progress = 0; ProgressStep = INDEX_NONE; } const FSunsetJson S = D->Steps[Index]; if (!bFromCheckpoint && (Index == 0 || S.Flag(TEXT("checkpoint")))) TakeCheckpoint();
	for (const FSunsetJson& A : S.List(TEXT("do"))) Act(A);
	if (!Said.Contains(Index)) Say(S.Lines(TEXT("say"))); FarTime = 0.f; RouteAge = 9.f;
	Objective = FSunsetObjective::Make(this, S); Objective->Begin(); OnObjective.Broadcast();
}

void USunsetMissions::NextStep()
{
	if (Objective) { const TSharedPtr<FSunsetObjective> Old = Objective; Objective.Reset(); for (const FSunsetJson& A : Old->Def.List(TEXT("then"))) Act(A); Old->End(); }
	if (const USunsetEvents* E = USunsetEvents::Get(this)) if (const ASunsetCharacter* C = ASunsetCharacter::Get(this)) E->OnSound.Broadcast(TEXT("mission_step"), C->GetActorLocation(), 0.6f, nullptr);
	BeginStep(Step + 1);
}

void USunsetMissions::Complete()
{
	const FDef* D = Find(Active); USunsetProfile* P = USunsetProfile::Get(this); USunsetEvents* E = USunsetEvents::Get(this); if (!D || !P || !P->Data) { EndMission(); return; }
	const FName Id = Active; FSunsetMissionResult R; R.Id = Id; R.Title = D->Title; R.Money = Earned + D->Reward; R.Seconds = MissionSeconds; const bool bFirst = !P->IsMissionDone(Id);
	if (D->Reward) P->AddMoney(D->Reward, FText::Format(LOCTEXT("Reward", "+{0}  {1}"), SunsetMoney(D->Reward), D->Title));
	float& Best = P->Data->Stats.FindOrAdd(FName(*(TEXT("best_") + Id.ToString()))); R.bNewBest = Best > 0.f && MissionSeconds < Best; if (Best <= 0.f || MissionSeconds < Best) Best = MissionSeconds;
	P->Data->CompletedMissions.AddUnique(Id); P->AddStat(TEXT("missions"), 1); P->AddStat(TEXT("mission_money"), float(R.Money)); for (const FString& U : D->Json.Strings(TEXT("unlocks"))) P->Unlock(FName(*U));
	R.Rows = ExtraRows;
	if (const FSunsetJson G = D->Json.Obj(TEXT("gives")); G && bFirst) if (USunsetShops* Sh = USunsetShops::Get(this))
	{
		ASunsetVehicle* V = Car(G.Name(TEXT("car"))); const FName Model = V ? V->GetSpec().Id : G.Name(TEXT("model")); const FSunsetVehicleSpec* Spec = ASunsetVehicle::FindSpec(Model);
		if (Spec && P->Data->Vehicles.ContainsByPredicate([Model](const FSunsetOwnedVehicle& O) { return O.Model == Model; }))	// he bought one already: he gets its price instead
		{
			P->AddMoney(Spec->Price, FText::Format(LOCTEXT("CarMoney", "+{0}  {1} yerine"), SunsetMoney(Spec->Price), Spec->Name)); R.Money += Spec->Price;
		}
		else
		{
			Cars.Remove(G.Name(TEXT("car"))); if (V) { V->Repair(); for (auto& Pe : People) if (Pe.Value.IsValid() && Pe.Value->GetSeatCar() == V) Pe.Value->Leave(); }
			Sh->GiveCar(Model, V ? V->GetPaint() : G.Color(TEXT("paint"), FLinearColor::White), V); if (Spec) R.Rows.Add({LOCTEXT("NewCar", "Yeni araç"), Spec->Name});
		}
	}
	const TArray<FSunsetLine> Bye = D->Json.Lines(TEXT("goodbye")); EndMission(); Say(Bye); CallDelay = SunsetFlow::CallAfter;
	UE_LOG(LogSunset, Display, TEXT("Mission completed: %s, %d $, %.0f s"), *Id.ToString(), R.Money, R.Seconds);
	if (E) { E->OnMissionCompleted.Broadcast(Id); if (const ASunsetCharacter* C = ASunsetCharacter::Get(this)) E->Sound(TEXT("mission_complete"), C->GetActorLocation()); } OnResult.Broadcast(R);
	if (USunsetShops* Sh = USunsetShops::Get(this)) Sh->StoreCars(); if (!USunsetTestRunner::IsTestRun()) P->Save();
}

void USunsetMissions::FailMission(const FText& Why)
{
	if (Phase != ESunsetMissionPhase::Running) return; UE_LOG(LogSunset, Display, TEXT("Mission failed: %s, %s"), *Active.ToString(), *Why.ToString());
	Phase = ESunsetMissionPhase::Failed; FailReason = Why; FailTime = 0.f; ++FailsInRow; if (Objective) { Objective->End(); Objective.Reset(); } Lines.Reset(); LineLeft = 0.f; Route.Reset(); ComfortLabel = FText::GetEmpty();
	if (USunsetProfile* P = USunsetProfile::Get(this)) P->AddStat(TEXT("missions_failed"), 1);
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->OnMissionFailed.Broadcast(Active); E->Notify(FText::Format(LOCTEXT("Failed", "Görev başarısız: {0}"), Why), ESunsetNotify::Warning); if (const ASunsetCharacter* C = ASunsetCharacter::Get(this)) E->Sound(TEXT("mission_failed"), C->GetActorLocation()); }
	OnFailed.Broadcast();
}

/** Everything a mission leaves behind: rules go at once, cars and people when the player is away. */
void USunsetMissions::EndMission()
{
	if (Objective) { Objective->End(); Objective.Reset(); }
	for (auto& P : People) if (P.Value.IsValid()) { if (P.Value->GetSeatCar()) P.Value->Leave(); Leftovers.Add({P.Key, P.Value.Get()}); }
	const ASunsetCharacter* Pl = ASunsetCharacter::Get(this);
	for (auto& C : Cars) if (C.Value.IsValid()) { if (!Pl || Pl->GetVehicle() != C.Value) { C.Value->SetDriveInput(0, 0, true); } Leftovers.Add({C.Key, C.Value.Get()}); }	// what a friend lent stays free to use until it is out of sight: nobody calls the police about Lola's Pico after the first mission
	Cars.Reset(); People.Reset(); Active = NAME_None; Step = INDEX_NONE; Phase = ESunsetMissionPhase::Free; TimeLeft = -1.f; KeepCar = NAME_None; HourEnd = -1.f; ComfortLabel = FText::GetEmpty(); SetNoPolice(false); if (USunsetWanted* W = USunsetWanted::Get(this)) W->SetLenient(false); Route.Reset(); bStartsDirty = true; FailReason = FText::GetEmpty();
	if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Density = OldDensity;
	OnObjective.Broadcast();
}

bool USunsetMissions::CanRetry() const { return Phase == ESunsetMissionPhase::Failed && !bWaitRespawn; }
void USunsetMissions::GiveUp() { if (Phase == ESunsetMissionPhase::Free) return; const FName Id = Active; const FDef* D = Find(Id);
	if (D && D->bStory && Earned > 0) { if (USunsetProfile* P = USunsetProfile::Get(this)) P->AddMoney(-Earned); Earned = 0; }	// half a story mission pays nothing; side jobs keep their fares
	EndMission(); Lines.Reset(); LineLeft = 0.f; if (D && D->bStory) GuideTo = Id; CallDelay = SunsetFlow::CallAfter; }

// --- checkpoints

void USunsetMissions::TakeCheckpoint()
{
	if (Step != Checkpoint.Step) FailsInRow = 0; FCheckpoint K; K.Step = Step; ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C) return; ASunsetVehicle* In = C->GetVehicle();
	const auto At = [](const AActor* A) { FSunsetPlace P; P.Pos = FSunsetPlace::Ground(A->GetWorld(), A->GetActorLocation()); P.Yaw = A->GetActorRotation().Yaw; P.bOk = true; return P; };
	K.Player = At(In ? static_cast<AActor*>(In) : C); for (auto& V : Cars) if (V.Value.IsValid()) { K.Cars.Add(V.Key, {At(V.Value.Get()), V.Value->GetHealth01()}); if (V.Value == In) K.InCar = V.Key; }
	if (In && K.InCar.IsNone() && !In->bPolice) K.OwnCar = In->GetSpec().Id; K.OwnPaint = In ? In->GetPaint() : FLinearColor::White;
	for (auto& P : People) if (P.Value.IsValid() && !P.Value->IsDead()) { if (P.Value->IsSeated()) { for (auto& V : Cars) if (V.Value == P.Value->GetSeatCar()) K.Riders.Add(P.Key, {V.Key, P.Value->GetSeat()}); } K.People.Add(P.Key, At(P.Value.Get())); }
	K.Flags = Flags; K.TimeLeft = TimeLeft; K.Comfort = Comfort; if (const USunsetSky* Sky = USunsetSky::Get(this)) K.Hour = Sky->GetHour(); K.HourEnd = HourEnd; K.Keep = KeepCar; K.KeepMin = KeepMin; K.KeepLabel = KeepLabel; K.bNoPolice = bNoPolice; K.Earned = Earned; Checkpoint = MoveTemp(K);
}

void USunsetMissions::Retry()
{
	if (!CanRetry()) return; ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C) return; const FCheckpoint K = Checkpoint; Fade(GetWorld(), 1.2f);
	Leftovers.RemoveAll([](TPair<FName, TWeakObjectPtr<AActor>>& L) { if (L.Key != TEXT("extra")) return false; if (L.Value.IsValid()) L.Value->Destroy(); return true; });
	TArray<FName> Keys; Cars.GetKeys(Keys); C->ExitVehicle(true); for (const FName Key : Keys) RemoveCar(Key); People.GetKeys(Keys); for (const FName Key : Keys) RemovePerson(Key);
	if (USunsetWanted* W = USunsetWanted::Get(this)) W->Clear(); if (C->IsDead()) C->Revive(); C->Heal(100.f); C->PlaceAt(K.Player.Pos, K.Player.Yaw);
	Phase = ESunsetMissionPhase::Running; Flags = K.Flags; TimeLeft = K.TimeLeft; KeepCar = K.Keep; KeepMin = K.KeepMin; KeepLabel = K.KeepLabel; SetNoPolice(K.bNoPolice); HourEnd = K.HourEnd; HourWas = K.Hour; if (USunsetSky* Sky = USunsetSky::Get(this)) Sky->SetHour(K.Hour);
	if (Earned > K.Earned) { if (USunsetProfile* P = USunsetProfile::Get(this)) P->AddMoney(K.Earned - Earned); Earned = K.Earned; } ExtraRows.Reset();
	for (const auto& V : K.Cars) if (ASunsetVehicle* N = SpawnCar(V.Key, &V.Value.At)) N->SetHealth01(FMath::Max(V.Value.Health, 0.7f));	// a second try in a wreck is no second try
	for (const auto& P : K.People) if (ASunsetMissionPerson* N = SpawnPerson(P.Key, &P.Value)) if (const auto* R = K.Riders.Find(P.Key)) N->Board(Car(R->Key), R->Value, true);
	ASunsetVehicle* In = K.InCar.IsNone() ? nullptr : Car(K.InCar);
	if (!In && !K.OwnCar.IsNone())	// the player's own car, or one he had borrowed from the street
	{
		USunsetShops* Sh = USunsetShops::Get(this); In = Sh ? Sh->GetOwnedCar(K.OwnCar) : nullptr; const FTransform T(FRotator(0, K.Player.Yaw, 0), K.Player.Pos); if (USunsetTraffic* Tr = USunsetTraffic::Get(this)) Tr->ClearArea(K.Player.Pos, 450.f);
		if (In) { In->SetActorTransform(T, false, nullptr, ETeleportType::ResetPhysics); if (In->IsWrecked()) In->Repair(); } else if ((In = ASunsetVehicle::Spawn(GetWorld(), K.OwnCar, T, ESunsetVehicleMode::Parked, &K.OwnPaint)) != nullptr) { In->bKeep = true; In->bPlayerOwned = true; Leftovers.Add({K.OwnCar, In}); }
	}
	if (In) C->EnterVehicle(In, true);
	if (APlayerController* PC = Cast<APlayerController>(C->GetController())) PC->SetControlRotation(FRotator(-8, K.Player.Yaw, 0));
	BeginStep(K.Step, true);
}

// --- every frame

void USunsetMissions::Tick(float Dt)
{
	SUNSET_MEMORY("Missions");
	Super::Tick(Dt); USunsetProfile* P = USunsetProfile::Get(this); if (!P || !P->Data || !IsLive()) return;
	if (SeenSave.Get() != P->Data.Get()) { SeenSave = P->Data.Get(); Reset(); }
	TickLines(Dt);
	if (Phase == ESunsetMissionPhase::Running)
	{
		MissionSeconds += Dt; if (!IsTalking()) for (int32 I = FMath::Max(0, FMath::Min(Checkpoint.Step, Step)); I <= Step; ++I) Said.Add(I);
		TickRules(Dt);
		if (Phase == ESunsetMissionPhase::Running && Objective)
		{
			const TSharedPtr<FSunsetObjective> Now = Objective; Now->Tick(Dt); if (Objective != Now) return;	// it may have been ended from inside
			if (Objective->State == FSunsetObjective::EState::Failed) FailMission(FText(Objective->Why)); else if (Objective->State == FSunsetObjective::EState::Done) NextStep();
		}
	}
	else if (Phase == ESunsetMissionPhase::Failed) { FailTime += Dt; if (!bFailScreenHandled && FailTime > SunsetFlow::RetryAfter && CanRetry()) { if (FailsInRow <= SunsetFlow::RetryLimit) Retry(); else GiveUp(); } }
	else { TickCalls(Dt); RefreshStarts(); }
	if ((RouteAge += Dt) > 1.f)
	{
		RouteAge = 0.f; Route.Reset(); FVector T; const ASunsetCharacter* C = ASunsetCharacter::Get(this); const USunsetCity* City = USunsetCity::Get(this);
		if (C && City && GetTarget(T)) { const AActor* A = C->GetVehicle() ? static_cast<const AActor*>(C->GetVehicle()) : C; if (FVector::Dist2D(A->GetActorLocation(), T) > 4000.f) { Route = City->FindRoutePoints(A->GetActorLocation(), T, C->GetVehicle() ? A->GetActorForwardVector() : FVector::ZeroVector); Route.Add(T); } }
		if (C && C->GetVehicle() && Leftovers.ContainsByPredicate([C](const TPair<FName, TWeakObjectPtr<AActor>>& L) { return L.Value == C->GetVehicle(); })) LastRide = C->GetVehicle();
		Leftovers.RemoveAll([this](TPair<FName, TWeakObjectPtr<AActor>>& L) { AActor* A = L.Value.Get(); if (!A) return true; if (!MayRemove(A)) return false; A->Destroy(); return true; });
	}
}

void USunsetMissions::TickLines(float Dt)
{
	if (LineLeft > 0.f) { LineLeft -= Dt; if (LineLeft <= 0.f) LineGap = SunsetFlow::LineGap; return; } if ((LineGap -= Dt) > 0.f || !Lines.Num()) return;
	Line = Lines[0]; Lines.RemoveAt(0); LineLeft = Line.Seconds;
#if SUNSET_VOICES
	if (const USunsetAudio* A = USunsetAudio::Get(this)) if (const float Voice = A->VoiceSeconds(Line.Who, Line.Text); Voice > 0.f) LineLeft = Voice + 0.25f;
#endif
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Say(Line.Who, Line.Text, LineLeft);
}

void USunsetMissions::SkipLine()
{
	LineLeft = 0.f;
#if SUNSET_VOICES
	if (USunsetAudio* A = USunsetAudio::Get(this)) A->StopVoice();
#endif
}

void USunsetMissions::TickRules(float Dt)
{
	if (USunsetSky* Sky = HourEnd >= 0.f ? USunsetSky::Get(this) : nullptr)
	{
		const float Went = Sky->GetHour() - HourWas; if (Went > 0.f && Went < 0.2f) { HourWas += Went * FMath::Clamp((HourEnd - HourWas) / SunsetFlow::DuskSlow, 0.f, 1.f); Sky->SetHour(HourWas); } else HourWas = Sky->GetHour();
	}
	if (KeyHintLeft > 0 && (KeyHintIn -= Dt) < 0.f) { KeyHintIn = SunsetFlow::HintAgain; --KeyHintLeft; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(KeyHint, ESunsetNotify::Info); }
	if (TimeLeft >= 0.f && (TimeLeft -= Dt) < 0.f) { TimeLeft = 0.f; FailMission(LOCTEXT("TimeUp", "Süre doldu.")); return; }
	ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C) return;
	for (auto& V : Cars) if (V.Value.IsValid() && V.Value->IsWrecked()) { FailMission(LOCTEXT("Wrecked", "Araba hurdaya döndü.")); return; }
	if (const ASunsetVehicle* V = KeepCar.IsNone() ? nullptr : Car(KeepCar); V && V->GetHealth01() < KeepMin) { FailMission(LOCTEXT("TooDamaged", "Araba fazla hasar aldı.")); return; }
	if (USunsetWanted* W = bNoPolice ? USunsetWanted::Get(this) : nullptr; W && W->GetStars() > 0) W->Clear();
	if (const ASunsetVehicle* Need = Objective ? Car(Objective->Def.Name(TEXT("car"))) : nullptr)
	{
		FarTime = C->GetVehicle() != Need && FVector::Dist2D(Need->GetActorLocation(), C->GetVehicle() ? C->GetVehicle()->GetActorLocation() : C->GetActorLocation()) > SunsetFlow::LeaveCar ? FarTime + Dt : 0.f;
		if (FarTime > SunsetFlow::LeaveTime) { FailMission(LOCTEXT("LeftCar", "Arabayı geride bıraktın.")); return; }
	}
	if (!ComfortLabel.IsEmpty()) if (const ASunsetVehicle* V = C->GetVehicle(); V && Dt > 0.f)
	{
		const FVector Vel = V->GetVelocity(); FVector A = (Vel - OldVelocity) * (0.01f / Dt); OldVelocity = Vel; A.Z *= 0.35; if (A.SizeSquared() > 3600.f) A = SmoothAccel;	// a teleport is not a bump
		SmoothAccel = FMath::Lerp(SmoothAccel, A, FMath::Min(1.f, Dt * 5.f)); const float G = float(SmoothAccel.Size()), Before = Comfort;
		Comfort = FMath::Clamp(Comfort + Dt * (G > SunsetFlow::ComfortFree ? -(G - SunsetFlow::ComfortFree) * SunsetFlow::ComfortLoss * ComfortSense : G < 2.f ? SunsetFlow::ComfortBack : 0.f), 0.f, 1.f);
		TickStomach(Dt, *V, Before - Comfort);
		if (Comfort <= 0.f && ComfortSense >= 0.5f && GetObjectiveType() != TEXT("taxi")) FailMission(Objective && Objective->Def.Has(TEXT("comfort_fail")) ? Objective->Def.Text(TEXT("comfort_fail")) : LOCTEXT("Sick", "Yolcun daha fazla dayanamadı."));
	}
}

/** Benny in "Narin Yolcu" shows without words what he thinks of the driving. The audio system has the sounds. */
void USunsetMissions::TickStomach(float Dt, const ASunsetVehicle& V, float Lost)
{
	NoiseAge += Dt; SickAge += Dt; const FVector Vel = V.GetVelocity(); const FVector2D Dir(Vel.SizeSquared2D() > 1e4 ? Vel.GetSafeNormal2D() : V.GetActorForwardVector()), Acc(SmoothAccel); const float Brake = -float(Acc | Dir), Side = FMath::Abs(float(FVector2D::CrossProduct(Dir, Acc)));
	BendLoss = BendLoss * FMath::Exp(-Dt / 2.5f) + (Side > FMath::Abs(Brake) ? FMath::Max(0.f, Lost) : 0.f); HardBrake = Brake > SunsetFlow::ScreamBrake ? HardBrake + Dt : 0.f;
	if (HardBrake > SunsetFlow::ScreamAfter) PassengerNoise(TEXT("benny_scream"));
	else if (BendLoss > SunsetFlow::SickLoss) { if (PassengerNoise(SickAge < SunsetFlow::SickAgain ? TEXT("benny_sick_short") : TEXT("benny_sick"))) BendLoss = SickAge = 0.f; }
	else if (Comfort < 0.5f && !bCounted) bCounted = PassengerNoise(TEXT("benny_count"));		// he counts palms to calm himself
}

/** Never over a spoken line, and not one after the other. True if it was made. */
bool USunsetMissions::PassengerNoise(FName Sound)
{
	ASunsetMissionPerson* B = Person(TEXT("benny")); USunsetEvents* E = USunsetEvents::Get(this); if (!E || !B || !B->IsSeated() || IsTalking() || NoiseAge < SunsetFlow::NoiseRest) return false;
	NoiseAge = 0.f; E->Sound(Sound, B->GetActorLocation(), 1.f, B); UE_LOG(LogSunset, Display, TEXT("Passenger: %s, stomach %.2f"), *Sound.ToString(), Comfort); return true;
}

/** The next story mission announces itself by phone, once. */
void USunsetMissions::TickCalls(float Dt)
{
	USunsetProfile* P = USunsetProfile::Get(this); if ((CallDelay -= Dt) > 0.f || IsTalking()) return; const USunsetWanted* W = USunsetWanted::Get(this); if (W && W->GetStars() > 0) { CallDelay = 3.f; return; } CallDelay = 1.f;
	for (const FDef& D : Defs)
	{
		if (StateOf(D) != ESunsetMissionState::Available) continue;
		if (D.Json.Obj(TEXT("start")).Flag(TEXT("auto"))) { if (const ASunsetCharacter* C = ASunsetCharacter::Get(this); C && !C->IsDriving() && !Refused.Contains(D.Id)) { Refused.Add(D.Id); StartMission(D.Id); } return; }
		const FSunsetJson C = D.Json.Obj(TEXT("call")); const FName Key(*(TEXT("call_") + D.Id.ToString())); if (!C || P->IsUnlocked(Key)) continue;
		P->Unlock(Key); const FText From = C.Text(TEXT("from")); if (D.bStory) GuideTo = D.Id; const USunsetSky* Sky = USunsetSky::Get(this); const FSunsetMessage Msg{From, C.Text(TEXT("sms")), D.Id, Sky ? Sky->GetHour() : 0.f}; Messages.Add(Msg); OnMessage.Broadcast(Msg);
		if (USunsetEvents* E = USunsetEvents::Get(this)) { if (const ASunsetCharacter* Pl = ASunsetCharacter::Get(this)) E->Sound(C.Has(TEXT("lines")) ? TEXT("phone_ring") : TEXT("phone_message"), Pl->GetActorLocation()); E->Notify(FText::Format(LOCTEXT("Message", "{0}: {1}"), From, Msg.Text), ESunsetNotify::Mission); }
		Say(C.Lines(TEXT("lines"))); CallDelay = 6.f; return;
	}
}

/** Rings of the missions that can start now, with the person who gives them. */
void USunsetMissions::RefreshStarts()
{
	const ASunsetCharacter* C = ASunsetCharacter::Get(this);
	if (Phase != ESunsetMissionPhase::Free) { for (auto& S : Starts) if (S.Value.IsValid()) S.Value->Destroy(); for (auto& G : Givers) if (G.Value.IsValid()) if (const FDef* D = Find(G.Key)) Leftovers.Add({D->Json.Obj(TEXT("start")).Name(TEXT("person")), G.Value.Get()}); Starts.Reset(); Givers.Reset(); return; }
	const FVector At = C ? C->GetVehicle() ? C->GetVehicle()->GetActorLocation() : C->GetActorLocation() : FVector::ZeroVector;
	if (bStartsDirty)
	{
		bStartsDirty = false;
		for (const FDef& D : Defs)
		{
			const ESunsetMissionState St = StateOf(D); const FSunsetJson S = D.Json.Obj(TEXT("start")); const bool bOpen = St == ESunsetMissionState::Available || (St == ESunsetMissionState::Done && D.bRepeat);
			if (!bOpen || S.Flag(TEXT("auto")) && !Refused.Contains(D.Id)) { if (auto* Old = Starts.Find(D.Id); Old && Old->IsValid()) (*Old)->Destroy(); Starts.Remove(D.Id); if (auto* G = Givers.Find(D.Id); G && G->IsValid()) (*G)->Destroy(); Givers.Remove(D.Id); continue; }
			if (Starts.Contains(D.Id)) continue; const FSunsetPlace P = Place(S.Str(TEXT("at"))).Clear(GetWorld()); if (!P.bOk) continue; const FName Id = D.Id;
			if (ASunsetMissionSpot* Spot = ASunsetMissionSpot::Spawn(GetWorld(), P.Pos, S.Has(TEXT("text")) ? S.Text(TEXT("text")) : FText::Format(LOCTEXT("TalkTo", "{0} ile konuş"), D.Giver), D.bStory ? ESunsetMarker::Mission : ESunsetMarker::SideJob, 130.f, true, [this, Id](APawn*) { StartMission(Id); })) { Spot->Priority = D.bStory ? 14 : 12; Starts.Add(D.Id, Spot); }
		}
	}
	for (const auto& S : Starts)
	{
		const FDef* D = Find(S.Key); if (!D || !S.Value.IsValid()) continue; const FSunsetJson J = D->Json.Obj(TEXT("start")); const FName Key = J.Name(TEXT("person")); if (Key.IsNone()) continue; const float Far = float(FVector::Dist2D(At, S.Value->GetActorLocation())); TWeakObjectPtr<ASunsetMissionPerson>& G = Givers.FindOrAdd(S.Key);
		if (!G.IsValid() && Far < SunsetFlow::SightIn) { const FSunsetJson Cast = Root.Obj(TEXT("cast")).Obj(*Key.ToString()); const FSunsetPlace P = Place(J.Str(TEXT("at"))).Clear(GetWorld()); G = Reuse(Key, P.Pos); if (!G.IsValid()) G = ASunsetMissionPerson::Spawn(GetWorld(), Cast.Has(TEXT("look")) ? Cast.Name(TEXT("look")) : Key, P, Cast.Flag(TEXT("female"))); if (G.IsValid()) G->LookAt(ASunsetCharacter::Get(this)); }
		else if (G.IsValid() && Far > SunsetFlow::SightOut) G->Destroy();
	}
}

#undef LOCTEXT_NAMESPACE
