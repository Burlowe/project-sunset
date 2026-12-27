#include "Missions/SunsetObjective.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetWanted.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Missions/SunsetMissionActors.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetObjective"

/** Default sizes of the rings, metres. */
namespace SunsetRing { constexpr float Foot = 1.3f, Car = 4.5f; constexpr float StopKmh = 7.f; }

/** A soft light beside the dialogue camera, so that a face against the sun can still be read. In step with the exposure the sky aims for (EV100 by the hour). */
static float DialogueFill(const UObject* World, float Metres)
{
	constexpr float Share = 0.32f;	// 0.6 would light a face in full shadow to middle grey
	static const FVector2f Day[] = { {0, 1.7f}, {5.f, 2.f}, {5.8f, 4.8f}, {6.5f, 8.2f}, {7.5f, 11.4f}, {9.5f, 13.f}, {13, 13.8f}, {16, 13.4f}, {17.5f, 12.5f}, {18.5f, 11.3f}, {19.1f, 10.1f}, {19.5f, 8.9f}, {20, 6.8f}, {20.5f, 4.3f}, {21.2f, 2.3f}, {24.1f, 1.7f} };
	const USunsetSky* Sky = USunsetSky::Get(World); const float H = Sky ? Sky->GetHour() : 12.f; int32 I = 0; while (I + 2 < int32(UE_ARRAY_COUNT(Day)) && Day[I + 1].X < H) ++I;
	return Share * FMath::Pow(2.f, FMath::Lerp(Day[I].Y, Day[I + 1].Y, FMath::Clamp((H - Day[I].X) / (Day[I + 1].X - Day[I].X), 0.f, 1.f))) * Metres * Metres;
}

// --- shared helpers

void FSunsetObjective::End() { for (auto& A : Mine) if (A.IsValid()) A->Destroy(); Mine.Reset(); for (auto& A : Extras) if (A.IsValid()) M->LeaveBehind(A.Get()); Extras.Reset(); }
ASunsetCharacter* FSunsetObjective::Player() const { return ASunsetCharacter::Get(M); }
FVector FSunsetObjective::PlayerPos() const { const ASunsetCharacter* C = Player(); if (!C) return FVector::ZeroVector; return C->GetVehicle() ? C->GetVehicle()->GetActorLocation() : C->GetActorLocation(); }
bool FSunsetObjective::InNeedCar() const { const ASunsetCharacter* C = Player(); const ASunsetVehicle* V = NeedCar(); return !Def.Has(TEXT("car")) || (C && V && C->GetVehicle() == V); }
ASunsetMarker* FSunsetObjective::AddMarker(const FVector& P, ESunsetMarker Kind, float Radius, bool bColumn) { ASunsetMarker* A = ASunsetMarker::Spawn(M->GetWorld(), P, Kind, Radius, bColumn); Mine.Add(A); return A; }
ASunsetMissionSpot* FSunsetObjective::AddSpot(const FVector& P, const FText& Text, ESunsetMarker Kind, float Radius, bool bColumn, TFunction<void(APawn*)> Use) { ASunsetMissionSpot* A = ASunsetMissionSpot::Spawn(M->GetWorld(), P, Text, Kind, Radius, bColumn, MoveTemp(Use)); Mine.Add(A); return A; }

static FVector Feet(const AActor* A) { FVector P = A->GetActorLocation(); if (const ACharacter* C = Cast<ACharacter>(A)) P.Z -= C->GetSimpleCollisionHalfHeight(); return P; }

/** While a certain car is needed and the player is not in it: the way back to it. Returns true if it took over. */
class FSunsetCarStep : public FSunsetObjective
{
protected:
	TWeakObjectPtr<ASunsetMarker> Over;
	bool Away() const { return State == EState::Running && !InNeedCar() && NeedCar(); }
	void TickCarMarker()
	{
		const bool bAway = Away();
		if (bAway && !Over.IsValid()) { Over = AddMarker(NeedCar()->GetActorLocation(), ESunsetMarker::Car, 260.f); if (Over.IsValid()) Over->Follow(NeedCar()); }
		else if (!bAway && Over.IsValid()) Over->Destroy();
	}
	FText BackText() const { return FText::Format(LOCTEXT("BackToCar", "Araca geri dön: {0}"), NeedCar()->GetSpec().Name); }
};

// --- goto: {"place", "radius", "car", "foot", "stop"}
class FSunsetGoto : public FSunsetCarStep
{
	FSunsetPlace At; float Radius = 400.f; bool bFoot = false, bStop = false; TWeakObjectPtr<ASunsetMarker> Mark; float Held = 0.f;
public:
	virtual void Begin() override
	{
		At = M->Place(Def.Str(TEXT("place"))); bFoot = Def.Flag(TEXT("foot")); bStop = Def.Flag(TEXT("stop")); Radius = float(Def.Num(TEXT("radius"), bFoot ? SunsetRing::Foot * 1.5f : SunsetRing::Car)) * 100.f;
		if (!At.bOk) { Done(); return; }
		Mark = AddMarker(At.Pos, ESunsetMarker::Target, bFoot ? FMath::Min(Radius, SunsetRing::Foot * 100.f) : Radius);
	}
	virtual void Tick(float Dt) override
	{
		TickCarMarker(); if (Mark.IsValid()) Mark->SetOn(!Away()); const ASunsetCharacter* C = Player(); if (!C || Away()) return;
		const FVector P = PlayerPos(); const bool bIn = FVector::DistSquared2D(P, At.Pos) < FMath::Square(Radius) && FMath::Abs(P.Z - At.Pos.Z) < 450.f;
		const bool bSlow = !bStop || !C->GetVehicle() || FMath::Abs(C->GetVehicle()->GetSpeedKmh()) < SunsetRing::StopKmh;
		Held = bIn && bSlow && (!bFoot || !C->IsDriving()) ? Held + Dt : 0.f; if (Held > (bStop && C->IsDriving() ? 0.35f : 0.f)) Done();
	}
	virtual FText Text() const override
	{
		if (Away()) return BackText(); const ASunsetCharacter* C = Player();
		if (C && C->IsDriving() && FVector::DistSquared2D(PlayerPos(), At.Pos) < FMath::Square(Radius)) { if (bFoot) return LOCTEXT("GetOut", "Araçtan in"); if (bStop) return LOCTEXT("Stop", "Işığın içinde dur"); }
		return Def.Text(TEXT("text"));
	}
	virtual void Targets(TArray<FVector>& Out) const override { if (Away()) Out.Add(NeedCar()->GetActorLocation()); else if (At.bOk) Out.Add(At.Pos); }
};

// --- enter: {"car"}
class FSunsetEnter : public FSunsetCarStep
{
	virtual void Begin() override { if (!NeedCar()) Done(); }
	virtual void Tick(float Dt) override { TickCarMarker(); const ASunsetCharacter* C = Player(); if (C && NeedCar() && C->GetVehicle() == NeedCar()) Done(); }
	virtual void Targets(TArray<FVector>& Out) const override { if (NeedCar()) Out.Add(NeedCar()->GetActorLocation()); }
};

// --- talk: {"person", "lines", "auto", "camera"}
class FSunsetTalk : public FSunsetObjective
{
	bool bTalking = false; float Auto = -1.f, Push = 0.f, Along = 0.f; int32 Shot = 0; TWeakObjectPtr<ACameraActor> Cam; TWeakObjectPtr<ASunsetMissionPerson> Partner; TWeakObjectPtr<UPointLightComponent> Fill; const FSunsetLine* Seen = nullptr; FString SeenText;
	ASunsetMissionPerson* Who() const { return M->Person(Def.Name(TEXT("person"))); }
	APlayerController* PC() const { return M->GetWorld()->GetFirstPlayerController(); }

	void StartTalk()
	{
		if (bTalking) return; bTalking = true; FSunsetObjective::End(); M->Say(Def.Lines(TEXT("lines")), true);
		if (M->Flags.Contains(Def.Name(TEXT("extra_if")))) M->Say(Def.Lines(TEXT("extra")));
		ASunsetCharacter* C = Player(); ASunsetMissionPerson* W = Who(); if (!C || !W || C->IsDriving()) return;
		W->LookAt(C); C->SetActorRotation(FRotator(0, (W->GetActorLocation() - C->GetActorLocation()).Rotation().Yaw, 0));
		if (!Def.Flag(TEXT("camera"), true) || FVector::Dist2D(C->GetActorLocation(), W->GetActorLocation()) > 450.f) return;
		FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; ACameraActor* A = M->GetWorld()->SpawnActor<ACameraActor>(C->GetActorLocation(), FRotator::ZeroRotator, S); if (!A) return;
		if (USunsetCrowd* Crowd = USunsetCrowd::Get(M)) Crowd->ClearArea(C->GetActorLocation(), 450.f);	// nobody walks through the picture
		Cam = A; A->GetCameraComponent()->SetConstraintAspectRatio(false); A->GetCameraComponent()->SetFieldOfView(34.f);
		UPointLightComponent* L = NewObject<UPointLightComponent>(A); L->SetMobility(EComponentMobility::Movable); L->SetIntensityUnits(ELightUnits::Candelas); L->SetCastShadows(false); L->SetAttenuationRadius(420.f); L->SetSourceRadius(18.f); L->SetSpecularScale(0.35f); L->SetLightColor(FLinearColor(1.f, 0.93f, 0.86f));
		L->SetupAttachment(A->GetCameraComponent()); L->SetRelativeLocation(FVector(20, 55, 40)); L->RegisterComponent(); Fill = L; PC()->SetIgnoreMoveInput(true); PC()->SetIgnoreLookInput(true); M->bDialogueCamera = true; if (ASunsetPlayerController* Keys = Cast<ASunsetPlayerController>(PC())) { Keys->PushMenu(); HideMouse(); }	// the keys that skip a line must not punch or jump
	}
	void HideMouse() const { APlayerController* P = PC(); const ASunsetHUD* H = ASunsetHUD::Get(M); if (P && P->bShowMouseCursor && !(H && H->IsMenuOpen())) { P->SetInputMode(FInputModeGameOnly()); P->bShowMouseCursor = false; } }
	static FVector Head(const ACharacter* C) { return C->GetMesh()->DoesSocketExist(TEXT("head")) ? C->GetMesh()->GetSocketLocation(TEXT("head")) + FVector(0, 0, 4) : C->GetActorLocation() + FVector(0, 0, 68); }
	/** One shot per line: over the listener's shoulder, now and then closer; pushes in a little. */
	void Frame(float Dt)
	{
		ASunsetCharacter* C = Player(); ASunsetMissionPerson* W = Who(); if (!Cam.IsValid() || !C || !W) return;
		const FSunsetLine* L = M->CurrentLine(); if (!L) return;
		// whoever speaks is in the picture; the player answers over the shoulder of the last one
		if (ASunsetMissionPerson* Now = M->Speaker(L->Who)) Partner = Now; const bool bPlayer = !M->Speaker(L->Who); if (Partner.IsValid()) W = Partner.Get(); const bool bCut = L->Text.ToString() != SeenText;
		if (bCut) { SeenText = L->Text.ToString(); ++Shot; Push = 0.f; if (!bPlayer) W->Talk(); }
		Push += Dt; const ACharacter* S = bPlayer ? static_cast<ACharacter*>(C) : W; const ACharacter* O = bPlayer ? static_cast<ACharacter*>(W) : C;
		const FVector HS = Head(S), HO = Head(O), Dir = (HS - HO).GetSafeNormal2D(), Right(-Dir.Y, Dir.X, 0); const float Sd = bPlayer ? -1.f : 1.f;	// both cameras stay on one side of the line between them
		const bool bBehindRuiz = bPlayer && W->Look == TEXT("ruiz"), bClose = Shot % 3 == 2 || bBehindRuiz;	// the captain's white hair shows holes from behind: no shot over his shoulder
		const float In = FMath::Min(Push * 2.2f, 14.f);
		FVector P = bClose ? HS - Dir * (125.f - In) + Right * Sd * 42.f : HO - Dir * (78.f - In) + Right * Sd * 44.f + FVector(0, 0, 6);
		FHitResult H; FCollisionQueryParams Q(NAME_None, false, C); Q.AddIgnoredActor(W); if (M->GetWorld()->SweepSingleByChannel(H, HS, P, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(9.f), Q)) P = H.Location;
		Cam->SetActorLocationAndRotation(P, (HS + FVector(0, 0, -7) - Right * Sd * (bClose ? 6.f : 14.f) - P).Rotation());
		if (Fill.IsValid()) { Fill->SetRelativeLocation(FVector(20, Sd * -55, 40)); Fill->SetIntensity(DialogueFill(M, float(FVector::Dist(Fill->GetComponentLocation(), HS)) * 0.01f)); }
		if (bCut) { Cam->GetCameraComponent()->SetFieldOfView(bClose ? 32.f : 38.f); PC()->SetViewTarget(Cam.Get()); if (PC()->PlayerCameraManager) PC()->PlayerCameraManager->SetGameCameraCutThisFrame(); }
	}
public:
	virtual void Begin() override
	{
		ASunsetMissionPerson* W = Who(); if (!W) { StartTalk(); return; }
		W->LookAt(Player()); if (Def.Has(TEXT("auto"))) Auto = float(Def.Num(TEXT("auto"))) * 100.f;
		if (Auto != 0.f) AddSpot(Feet(W), FText::Format(LOCTEXT("TalkTo", "{0} ile konuş"), M->PersonName(Def.Name(TEXT("person")))), ESunsetMarker::Target, SunsetRing::Foot * 100.f, true, [this](APawn*) { StartTalk(); });
	}
	virtual void Tick(float Dt) override
	{
		const ASunsetCharacter* C = Player(); const ASunsetMissionPerson* W = Who();
		if (!bTalking) { if (Auto >= 0.f && C && !C->IsDriving() && (Auto == 0.f || !W || FVector::Dist2D(C->GetActorLocation(), W->GetActorLocation()) < Auto)) StartTalk(); return; }
		if (Cam.IsValid()) { HideMouse(); Frame(Dt); if (PC()->WasInputKeyJustPressed(EKeys::SpaceBar) || PC()->WasInputKeyJustPressed(EKeys::E) || PC()->WasInputKeyJustPressed(EKeys::LeftMouseButton)) if (Push > 0.35f) M->SkipLine(); }
		if (!M->IsTalking()) Done();
	}
	virtual void End() override
	{
		FSunsetObjective::End(); if (!Cam.IsValid()) return;
		M->bDialogueCamera = false; if (ASunsetPlayerController* S = Cast<ASunsetPlayerController>(PC())) { S->PopMenu(); S->RestButtons(0.6f); } if (APlayerController* P = PC()) { P->SetIgnoreMoveInput(false); P->SetIgnoreLookInput(false); P->SetViewTargetWithBlend(P->GetPawn(), 0.45f, VTBlend_EaseInOut, 2.f); } if (Fill.IsValid()) Fill->DestroyComponent(); Cam->SetLifeSpan(1.f);
	}
	virtual FText Text() const override { return bTalking ? FText() : Def.Has(TEXT("text")) ? Def.Text(TEXT("text")) : FText::Format(LOCTEXT("TalkTo", "{0} ile konuş"), M->PersonName(Def.Name(TEXT("person")))); }
	virtual void Targets(TArray<FVector>& Out) const override { if (!bTalking && Who()) Out.Add(Feet(Who())); }
};

// --- wait: {"seconds"} or until the lines are spoken
class FSunsetWait : public FSunsetObjective
{
	float Left = 0.f;
	virtual void Begin() override { Left = float(Def.Num(TEXT("seconds"), 0.2)); }
	virtual void Tick(float Dt) override { Left -= Dt; if (Left <= 0.f && !M->IsTalking()) Done(); }
};

// --- aboard: {"person", "car", "seat"}: the player is in the car and the person sits beside or behind him
class FSunsetAboard : public FSunsetCarStep
{
	bool bCalled = false;
	virtual void Tick(float Dt) override
	{
		TickCarMarker(); ASunsetMissionPerson* W = M->Person(Def.Name(TEXT("person"))); ASunsetVehicle* V = NeedCar(); if (!W || !V) { Done(); return; }
		if (!bCalled && InNeedCar() && FMath::Abs(V->GetSpeedKmh()) < SunsetRing::StopKmh) { bCalled = true; W->Board(V, int32(Def.Num(TEXT("seat"), 1))); }
		if (W->IsSeated() && InNeedCar()) Done();
	}
	virtual void Targets(TArray<FVector>& Out) const override { if (Away()) Out.Add(NeedCar()->GetActorLocation()); }
};

// --- deliver: {"car", "stops": [{"at", "name", "look", "lines"}], "pick": n, "range": m}
class FSunsetDeliver : public FSunsetCarStep
{
	struct FStop { FSunsetJson Def; FSunsetPlace At; bool bDone = false; TWeakObjectPtr<ASunsetMissionSpot> Spot; TWeakObjectPtr<ASunsetMissionPerson> Person; };
	TArray<FStop> Stops; int32 Count = 0; float Range = 4500.f;
	bool CarNear(const FStop& S) const { return !NeedCar() || FVector::Dist2D(NeedCar()->GetActorLocation(), S.At.Pos) < Range; }
	/** Nearest open stop. */
	const FStop* Next() const { const FStop* B = nullptr; double D = 0; for (const FStop& S : Stops) if (!S.bDone) { const double X = FVector::DistSquared2D(PlayerPos(), S.At.Pos); if (!B || X < D) { B = &S; D = X; } } return B; }
	void Give(int32 I)
	{
		FStop& S = Stops[I]; if (S.bDone || State != EState::Running) return; S.bDone = true; ++Count; if (S.Spot.IsValid()) S.Spot->SetOn(false); if (S.Person.IsValid()) S.Person->Talk();
		M->Say(S.Def.Lines(TEXT("lines")), true); if (const int32 Tip = int32(S.Def.Num(TEXT("tip")))) M->Earn(Tip, LOCTEXT("Tip", "Bahşiş"));
		if (USunsetEvents* E = USunsetEvents::Get(M)) E->Sound(TEXT("mission_step"), S.At.Pos); if (USunsetProfile* P = USunsetProfile::Get(M)) P->AddStat(TEXT("parcels"), 1);
	}
	virtual void Begin() override
	{
		Range = float(Def.Num(TEXT("range"), 45)) * 100.f; TArray<FSunsetJson> L = Def.List(TEXT("stops")); const int32 Pick = int32(Def.Num(TEXT("pick"), L.Num())); while (L.Num() > Pick) L.RemoveAt(FMath::RandRange(0, L.Num() - 1));
		for (const FSunsetJson& J : L)
		{
			FStop S; S.Def = J; S.At = M->Place(J.Str(TEXT("at"))); const int32 I = Stops.Num(); if (!S.At.bOk) continue;
			FSunsetPlace Stand = S.At; Stand.Pos = FSunsetPlace::Ground(M->GetWorld(), S.At.Pos + S.At.Transform().GetRotation().RotateVector(FVector(130, 60, 0))); Stand.Yaw += 180.f; Stand = Stand.Clear(M->GetWorld()); S.Person = ASunsetMissionPerson::Spawn(M->GetWorld(), J.Has(TEXT("look")) ? J.Name(TEXT("look")) : FName(TEXT("any")), Stand, J.Flag(TEXT("female"))); if (S.Person.IsValid()) { S.Person->LookAt(Player()); Extras.Add(S.Person.Get()); }
			S.Spot = AddSpot(S.At.Pos, LOCTEXT("GiveParcel", "Paketi teslim et"), ESunsetMarker::Target, SunsetRing::Foot * 100.f, true, [this, I](APawn*) { Give(I); });
			if (S.Spot.IsValid()) S.Spot->OnCheck = [this, I] { return CarNear(Stops[I]); }; Stops.Add(MoveTemp(S));
		}
		if (!Stops.Num()) Done();
	}
	virtual void Tick(float Dt) override
	{
		TickCarMarker(); if (Count < Stops.Num() || !Stops.Num()) return;
		if (const int32 Bonus = FMath::RoundToInt(FMath::Max(0.f, M->GetTimeLeft()) * float(Def.Num(TEXT("time_bonus"))))) { M->Earn(Bonus, LOCTEXT("TimeBonus", "Zaman primi")); M->ResultRow(LOCTEXT("TimeBonus", "Zaman primi"), SunsetMoney(Bonus)); } Done();
	}
	bool FarFromAll() const { const FStop* S = Next(); return S && FVector::Dist2D(PlayerPos(), S->At.Pos) > Range && Away(); }
	virtual FText Text() const override
	{
		if (FarFromAll()) return BackText(); const FStop* S = Next(); if (!S) return FText(); const FText Name = S->Def.Text(TEXT("name"));
		if (!CarNear(*S) && FVector::Dist2D(PlayerPos(), S->At.Pos) < 1500.f) return LOCTEXT("BringVan", "Paket minibüste: aracı kapıya yaklaştır");
		return FText::Format(LOCTEXT("Deliver", "Paketi götür: {0}"), Name);
	}
	virtual void Targets(TArray<FVector>& Out) const override
	{
		if (FarFromAll()) Out.Add(NeedCar()->GetActorLocation()); if (const FStop* N = Next()) { Out.Add(N->At.Pos); for (const FStop& S : Stops) if (!S.bDone && &S != N) Out.Add(S.At.Pos); }
	}
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const override { Out.Add({LOCTEXT("Parcel", "Paket"), FText::FromString(FString::Printf(TEXT("%d / %d"), Count, Stops.Num()))}); }
};

// --- collect: {"items": [{"at", "text", "lines", "touch"}], "need": n, "label"}
class FSunsetCollect : public FSunsetObjective
{
	struct FItem { FSunsetJson Def; FVector Pos; bool bDone = false; TWeakObjectPtr<ASunsetMissionSpot> Spot; };
	TArray<FItem> Items; int32 Need = 0, Count = 0; float Reach = 170.f;
	void Take(int32 I)
	{
		FItem& X = Items[I]; if (X.bDone || State != EState::Running) return; X.bDone = true; ++Count; if (X.Spot.IsValid()) X.Spot->SetOn(false); M->Say(X.Def.Lines(TEXT("lines")), true);
		if (USunsetEvents* E = USunsetEvents::Get(M)) E->Sound(TEXT("pickup"), X.Pos);
		if (Def.Has(TEXT("lines_in_order"))) { const TArray<FSunsetLine> L = Def.Lines(TEXT("lines_in_order")); if (L.IsValidIndex(Count - 1)) M->Say({L[Count - 1]}, true); }
	}
	virtual void Begin() override
	{
		for (const FSunsetJson& J : Def.List(TEXT("items")))
		{
			const FSunsetPlace P = M->Place(J.Str(TEXT("at"))).Clear(M->GetWorld()); if (!P.bOk) continue; const int32 I = Items.Num(); FItem X; X.Def = J; X.Pos = P.Pos;
			X.Spot = AddSpot(P.Pos, J.Has(TEXT("text")) ? J.Text(TEXT("text")) : LOCTEXT("Take", "Al"), ESunsetMarker::Target, SunsetRing::Foot * 80.f, true, [this, I](APawn*) { Take(I); }); Items.Add(MoveTemp(X));
		}
		Need = FMath::Min(Items.Num(), int32(Def.Num(TEXT("need"), Items.Num()))); if (!Need) Done();
	}
	virtual void Tick(float Dt) override
	{
		const ASunsetCharacter* C = Player(); if (C && !C->IsDriving() && Def.Flag(TEXT("touch"))) for (int32 I = 0; I < Items.Num(); ++I) if (!Items[I].bDone && FVector::Dist2D(C->GetActorLocation(), Items[I].Pos) < Reach) Take(I);
		if (Count >= Need && !M->IsTalking()) Done();
	}
	virtual void Targets(TArray<FVector>& Out) const override
	{
		for (const FItem& X : Items) if (!X.bDone) Out.Add(X.Pos); const FVector P = PlayerPos(); Out.Sort([&P](const FVector& A, const FVector& B) { return FVector::DistSquared2D(A, P) < FVector::DistSquared2D(B, P); });
	}
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const override { if (Need > 1) Out.Add({Def.Has(TEXT("label")) ? Def.Text(TEXT("label")) : LOCTEXT("Clue", "İpucu"), FText::FromString(FString::Printf(TEXT("%d / %d"), Count, Need))}); }
};

// --- lose: {"stars": raise to this first, "ease": 1 as in the town, less: a milder pursuit}
class FSunsetLose : public FSunsetObjective
{
	float Quiet = 0.f;
	virtual void Begin() override { USunsetWanted* W = USunsetWanted::Get(M); const int32 S = int32(Def.Num(TEXT("stars"))); if (!W) return; W->SetEase(float(Def.Num(TEXT("ease"), 1)) * (1.f - 0.45f * M->Mercy()), S); if (W->GetStars() < S) W->SetStars(S); }
	virtual void Tick(float Dt) override { const USunsetWanted* W = USunsetWanted::Get(M); Quiet = !W || W->GetStars() == 0 ? Quiet + Dt : 0.f; if (Quiet > 0.4f) Done(); }
};

// --- beat: {"people": [keys], "health", "damage"}
class FSunsetBeat : public FSunsetObjective
{
	TArray<FName> Keys; TMap<FName, TWeakObjectPtr<ASunsetMarker>> Rings; bool bOn = false; float Wake = 1200.f;
	int32 Left() const { int32 N = 0; for (const FName K : Keys) if (const ASunsetMissionPerson* P = M->Person(K)) N += !P->IsDead(); return N; }
	void Wakeup()
	{
		bOn = true; if (USunsetCrowd* Crowd = USunsetCrowd::Get(M)) Crowd->ClearArea(PlayerPos(), 2200.f);	// no joggers between the fists
		for (const FName K : Keys) if (ASunsetMissionPerson* P = M->Person(K); P && !P->IsDead()) { P->Fight(float(Def.Num(TEXT("health"), 60)) * (1.f - 0.25f * M->Mercy()), float(Def.Num(TEXT("damage"), 8)) * (1.f - 0.45f * M->Mercy())); if (ASunsetMarker* A = AddMarker(P->GetActorLocation(), ESunsetMarker::Enemy, 55.f, false)) { A->Follow(P); Rings.Add(K, A); } } M->Say(Def.Lines(TEXT("shout")), true);
	}
	virtual void Begin() override { for (const FString& S : Def.Strings(TEXT("people"))) Keys.Add(FName(*S)); Wake = float(Def.Num(TEXT("wake"), 12)) * 100.f; for (const FName K : Keys) if (ASunsetMissionPerson* P = M->Person(K)) P->LookAt(Player()); }
	virtual void Tick(float Dt) override
	{
		if (!bOn) for (const FName K : Keys) if (const ASunsetMissionPerson* P = M->Person(K); P && FVector::Dist2D(P->GetActorLocation(), PlayerPos()) < Wake) { Wakeup(); break; }
		for (auto& R : Rings) if (const ASunsetMissionPerson* P = M->Person(R.Key); R.Value.IsValid() && (!P || P->IsDead())) R.Value->Destroy();
		if (Left() == 0) Done();
	}
	virtual void Targets(TArray<FVector>& Out) const override { for (const FName K : Keys) if (const ASunsetMissionPerson* P = M->Person(K); P && !P->IsDead()) Out.Add(Feet(P)); }
	virtual void Markers(TArray<FSunsetMapMarker>& Out) const override { for (const FName K : Keys) if (const ASunsetMissionPerson* P = M->Person(K); P && !P->IsDead()) Out.Add({P->GetActorLocation(), ESunsetMarker::Enemy, FText(), false}); }
	virtual void Rows(TArray<TPair<FText, FText>>& Out) const override { Out.Add({LOCTEXT("Left", "Kalan"), FText::AsNumber(Left())}); }
};

// --- choose: {"options": [{"text", "flag", "do": [...]}]}
class FSunsetChoose : public FSunsetObjective
{
	TArray<FSunsetJson> Options; bool bOpen = false;
	virtual void Begin() override { Options = Def.List(TEXT("options")); }
	virtual void Tick(float Dt) override
	{
		if (!bOpen && !M->IsTalking()) { bOpen = true; M->OnChoice.Broadcast(); }
		const APlayerController* PC = M->GetWorld()->GetFirstPlayerController(); if (!bOpen || !PC) return;
		static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three }; for (int32 I = 0; I < 3; ++I) if (PC->WasInputKeyJustPressed(Keys[I])) { Choose(I); break; }
	}
	virtual TArray<FText> Choices() const override { TArray<FText> Out; if (bOpen && State == EState::Running) for (const FSunsetJson& O : Options) Out.Add(O.Text(TEXT("text"))); return Out; }
	virtual void Choose(int32 I) override
	{
		if (!Options.IsValidIndex(I) || State != EState::Running) return; if (Options[I].Has(TEXT("flag"))) M->Flags.Add(Options[I].Name(TEXT("flag")));
		for (const FSunsetJson& A : Options[I].List(TEXT("do"))) M->Act(A); M->Say(Options[I].Lines(TEXT("lines")), true); Done(); M->OnChoice.Broadcast();
	}
	virtual FText Text() const override
	{
		if (!bOpen) return FText(); FString S; for (int32 I = 0; I < Options.Num(); ++I) S += FString::Printf(TEXT("%s%d: %s"), I ? TEXT("    ") : TEXT(""), I + 1, *Options[I].Str(TEXT("text"))); return FText::FromString(S);
	}
};

TSharedPtr<FSunsetObjective> FSunsetObjective::Make(USunsetMissions* M, const FSunsetJson& Def)
{
	const FString T = Def.Str(TEXT("type")); TSharedPtr<FSunsetObjective> O;
	if (T == TEXT("goto")) O = MakeShared<FSunsetGoto>(); else if (T == TEXT("enter")) O = MakeShared<FSunsetEnter>(); else if (T == TEXT("talk")) O = MakeShared<FSunsetTalk>(); else if (T == TEXT("wait")) O = MakeShared<FSunsetWait>();
	else if (T == TEXT("deliver")) O = MakeShared<FSunsetDeliver>(); else if (T == TEXT("collect")) O = MakeShared<FSunsetCollect>(); else if (T == TEXT("lose")) O = MakeShared<FSunsetLose>(); else if (T == TEXT("beat")) O = MakeShared<FSunsetBeat>();
	else if (T == TEXT("aboard")) O = MakeShared<FSunsetAboard>(); else if (T == TEXT("choose")) O = MakeShared<FSunsetChoose>(); else if (T == TEXT("taxi")) O = MakeSunsetTaxi(); else if (T == TEXT("race")) O = MakeSunsetRace(); else if (T == TEXT("follow")) O = MakeSunsetFollow();
	else O = MakeShared<FSunsetWait>();
	O->M = M; O->Def = Def; return O;
}

#undef LOCTEXT_NAMESPACE
