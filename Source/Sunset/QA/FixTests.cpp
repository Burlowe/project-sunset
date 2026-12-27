#include "QA/FixTests.h"
#include "AI/SunsetTraffic.h"
#include "Audio/SunsetAudio.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetUISettings.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

// ------------------------------------------------------------------ life and saving
void USunsetTest_FixLife::Begin()
{
	const auto Visits = [this] { return USunsetProfile::Get(this)->Data->Stats.FindRef(TEXT("hospital")); }; const auto Cash = [this] { return USunsetProfile::Get(this)->GetMoney(); };
	Do([this]
	{
		const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlur.Scale")); const float Want = USunsetUISettings::Get()->MotionBlur * 0.5f;
		Check(V && (V->GetFlags() & ECVF_SetByMask) == ECVF_SetByGameSetting && FMath::IsNearlyEqual(V->GetFloat(), Want, 0.01f), FString::Printf(TEXT("the blur option is applied at the start (%.2f, wanted %.2f)"), V ? V->GetFloat() : -1.f, Want)); Go(FVector(0, -2500, 0), 0);
	});
	Wait(0.5f); Do([this, Visits, Cash] { Kept[0] = Visits(); Kept[1] = float(Cash()); Me()->Die(); Check(Visits() == Kept[0] + 1.f, TEXT("a hospital visit is counted")); });
	// somebody helps him up before the ambulance: the timer must not take him away any more
	Wait(1.f); Do([this] { Me()->Revive(); Go(FVector(600, -2500, 0), 0); Mark = Me()->GetActorLocation(); }); Wait(5.f);
	Do([this, Cash]
	{
		const double Off = FVector::Dist2D(Me()->GetActorLocation(), Mark); const APlayerCameraManager* Cam = Hands()->PlayerCameraManager; Check(Off < 60. && float(Cash()) == Kept[1], FString::Printf(TEXT("helped up in time he stays where he is (%.0f cm) and pays nothing"), Off)); Check(!Cam->bEnableFading || Cam->FadeAmount < 0.05f, TEXT("and the picture is not black"));
	});
	// saved under an awning 2.55 m above the ground
	Do([this] { Block(FVector(600, -2500, 260), FVector(500, 500, 10)); }); Wait(0.3f); Do([this] { Check(USunsetProfile::Get(this)->Save(), TEXT("saved under an awning")); Go(FVector(600, -4200, 0), 0); }); Wait(0.3f);
	Do([this] { Cast<USunsetGameInstance>(GetWorld()->GetGameInstance())->StartGame(true); }); Wait(0.5f); Do([this] { const FVector F = Me()->GetFeet(); Check(FVector::Dist2D(F, FVector(600, -2500, 0)) < 60. && F.Z < 30., FString::Printf(TEXT("Continue puts him under it, not on top (feet at %.0f cm)"), F.Z)); });
}

void USunsetTest_FixSave::Plan()
{
	Then(1.f, [this]
	{
		USunsetShops* S = USunsetShops::Get(this); ASunsetCharacter* Me = ASunsetCharacter::Get(this); HUD()->ShowInTest(true); S->GiveCar(TEXT("pico"), FLinearColor::White); ASunsetVehicle* V = S->FetchCar(TEXT("pico"), Me->GetActorLocation());
		Check(V && Me->EnterVehicle(V, true) && Me->IsDriving(), TEXT("he sits in his own car")); if (V) V->SetHealth01(0.5f); HUD()->TogglePause(); Check(Page() == TEXT("pause"), TEXT("the pause page is open"));
	});
	Then(0.4f, [this]
	{
		for (int32 I = 0; I < 3; ++I) Key(EKeys::Down); Key(EKeys::Enter); const USunsetSave* S = Cast<USunsetSave>(UGameplayStatics::LoadGameFromSlot(USunsetProfile::Get(this)->Slot, 0));
		Check(S && S->Vehicles.Num() == 1 && FMath::IsNearlyEqual(S->Vehicles[0].Health, 0.5f, 0.02f), FString::Printf(TEXT("Kaydet writes the car as it is now (health %.2f)"), S && S->Vehicles.Num() ? S->Vehicles[0].Health : -1.f));
	});
	Then(0.3f, [this] { HUD()->CloseAll(); });
}

// ------------------------------------------------------------------ two blows
void USunsetTest_FixCrash::Begin()
{
	const FVector O(0, 300000, 0); Floor(O, FVector2D(300, 60)); const auto Box = [this, O](const FVector& At, const FVector& Size)
	{
		AStaticMeshActor* A = GetWorld()->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(FRotator::ZeroRotator, O + At, Size / 100)); A->SetMobility(EComponentMobility::Movable); A->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); A->FinishSpawning(FTransform(FRotator::ZeroRotator, O + At, Size / 100)); return A->GetStaticMeshComponent();
	};
	UStaticMeshComponent* Loose = Box(FVector(0, 0, 51), FVector(60, 160, 100)); Loose->SetSimulatePhysics(true); Loose->SetMassOverrideInKg(NAME_None, 320.f); Box(FVector(125, 0, 150), FVector(100, 700, 300));
	USunsetEvents::Get(this)->OnVehicleCrash.AddWeakLambda(this, [this](ASunsetVehicle* X, AActor*, float K) { if (X != V) return; const float Now = float(GetWorld()->GetTimeSeconds()); if (!Crashes++) { First = K; FirstAt = Now; } if (K > Hardest) { Hardest = K; HardAt = Now; } });
	V = Car(TEXT("meridian"), O + FVector(-3000, 0, 0), 0, ESunsetVehicleMode::Kinematic); if (!V) { Finish(); return; } V->MoveKinematic(O + FVector(-3000, 0, 0), FRotator::ZeroRotator, FVector(1700, 0, 0), 0, false); V->SetMode(ESunsetVehicleMode::Physics);
}
void USunsetTest_FixCrash::Step(float Dt, float Time)
{
	if (!V) return; if (!Crashes) Entry = Kmh(V); else if (!WallAt && Kmh(V) < Entry * 0.5f) WallAt = float(GetWorld()->GetTimeSeconds()); V->SetDriveInput(Crashes ? 0.f : Cruise(V, 60), 0, false); if (Time < 5.f) return;
	Note(TEXT("frames a second"), 1.f / FMath::Max(Dt, 0.001f)); Note(TEXT("km/h towards the wall"), Entry); Note(TEXT("first blow km/h"), First); Note(TEXT("ms between the reports"), (HardAt - FirstAt) * 1000); Note(TEXT("ms from the box to the wall"), (WallAt - FirstAt) * 1000); Note(TEXT("hardest report km/h"), Hardest);
	Check(Crashes >= 2 && First < 25.f, FString::Printf(TEXT("the box is a light blow (%.0f km/h), %d reports"), First, Crashes)); Check(WallAt > 0.f && WallAt - FirstAt < 0.075f, FString::Printf(TEXT("the wall comes %.0f ms later, while the car takes no new report"), (WallAt - FirstAt) * 1000));
	// how hard: the car reports the strongest single step of the physics, and the box between them softens it. What matters is that it is not lost, at any frame rate
	Check(Hardest > First * 1.3f && HardAt - FirstAt < 0.2f && V->GetHealth01() < 0.99f, FString::Printf(TEXT("and still counts: %.0f km/h after %.0f, health %.2f"), Hardest, First, V->GetHealth01())); Finish();
}

// ------------------------------------------------------------------ set down on another car
void USunsetTest_FixPlace::Begin()
{
	const FVector O(0, 300000, 0); Floor(O, FVector2D(300, 80)); A = Car(TEXT("hauler"), O + FVector(-6000, 2000, 0), 0); B = Car(TEXT("meridian"), O + FVector(0, 2000, 0), 0); C = Car(TEXT("meridian"), O + FVector(-5000, -2000, 0), 0, ESunsetVehicleMode::Kinematic);
	AStaticMeshActor* W = GetWorld()->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(O + FVector(0, -2000, 150))); W->SetMobility(EComponentMobility::Movable); W->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); W->FinishSpawning(FTransform(FRotator::ZeroRotator, O + FVector(0, -2000, 150), FVector(1, 7, 3)));
	if (C) { C->MoveKinematic(O + FVector(-5000, -2000, 0), FRotator::ZeroRotator, FVector(1700, 0, 0), 0, false); C->SetMode(ESunsetVehicleMode::Physics); }
}
void USunsetTest_FixPlace::Step(float Dt, float Time)
{
	if (!A || !B || !C) { Finish(); return; } C->SetDriveInput(C->NumDents() ? 0.f : Cruise(C, 60), 0, false);
	if (Time > Next && Drops < 16) { Next = Time + 0.25f; ++Drops; const FVector P = B->GetActorLocation() + FVector(60, 40, 8); A->SetActorTransform(FTransform(A->GetActorRotation(), P), false, nullptr, ETeleportType::ResetPhysics); }
	if (Time < 7.f) return;
	Note(TEXT("health of the car below"), B->GetHealth01()); Check(A->GetHealth01() > 0.98f && !B->IsWrecked(), FString::Printf(TEXT("set down %d times on another car: health %.2f, the other one %.2f"), Drops, A->GetHealth01(), B->GetHealth01())); Check(C->GetHealth01() < 0.95f && C->NumDents() > 0, FString::Printf(TEXT("a wall at 60 km/h hurts as before: health %.2f"), C->GetHealth01())); Finish();
}

// ------------------------------------------------------------------ sound
int32 USunsetTest_FixSound::Voices() const { TArray<UAudioComponent*> L; GetWorld()->GetWorldSettings()->GetComponents(L); return L.Num(); }
void USunsetTest_FixSound::Begin()
{
	const auto Audio = [this] { return USunsetAudio::Get(this); };
	Until(20.f, TEXT("the sounds are loaded (needs -enablesound)"), [Audio] { return Audio() && Audio()->GetBank() && Audio()->GetBank()->IsReady(); }); Wait(3.f); Do([this, Audio] { if (!Audio()->GetBank()) { Finish(); return; } Audio()->bQuiet = true; }); Wait(1.f); Do([this] { Kept[0] = float(Voices()); });
	for (int32 I = 0; I < 16; ++I) { Plan.Add([this, Audio, I](float T, float Dt) { Loop.Drive(this, Audio()->GetBank(), I % 2 ? FName("palm_loop") : FName("wind_loop"), 1.f, 1.f, nullptr, Dt, 8.f); return T > 0.25f; }); Do([this] { Loop.Stop(0.15f); }); }
	Wait(1.5f); Do([this, Audio] { const int32 N = Voices(); Check(N <= int32(Kept[0]) + 2, FString::Printf(TEXT("16 faded loops leave nothing behind (%d components before, %d after)"), int32(Kept[0]), N)); Audio()->bQuiet = false; });
	// the shop page tells the mixer where he is
	Do([this] { ASunsetHUD* H = ASunsetHUD::Get(this); Check(H != nullptr, TEXT("the interface is there")); if (H) { H->ShowInTest(true); H->OpenShop(TEXT("club"), TEXT("club")); Check(H->IsMenuOpen(), TEXT("the club page opens")); } });
	Until(6.f, TEXT("music of the club inside"), [Audio] { return Audio()->GetPlaying().Contains(TEXT("club_inside_loop")); }); Do([this] { if (ASunsetHUD* H = ASunsetHUD::Get(this)) H->CloseAll(); }); Until(6.f, TEXT("and gone in the street"), [Audio] { return !Audio()->GetPlaying().Contains(TEXT("club_inside_loop")); });
	// the real town has rooms to walk into
	if (!GetWorld()->GetMapName().Contains(TEXT("SantaVela"))) return;
	const auto Walk = [this, Audio](const TCHAR* Poi, float Deep, FName Room) { Do([this, Poi, Deep] { const FTransform P = USunsetCity::Get(this)->FindPoi(Poi)->Transform; Go(P.TransformPosition(FVector(Deep * 100, 0, 5)), float(P.Rotator().Yaw)); }); Until(4.f, FString::Printf(TEXT("%.0f m from the door of %s the mixer knows: %s"), Deep, Poi, *Room.ToString()), [Audio, Room] { return Audio()->GetInside() == Room; }); };
	Do([this] { if (USunsetSky* Sky = USunsetSky::Get(this)) { Sky->SetHour(23.f); Sky->bPaused = true; } }); Walk(TEXT("club"), 15.f, TEXT("club")); Walk(TEXT("club"), -6.f, NAME_None); Walk(TEXT("market"), 14.f, TEXT("shop")); Walk(TEXT("market"), -6.f, NAME_None);
}

// ------------------------------------------------------------------ kerbs
/** Finds kerbs beside the lanes: a step of about 15 cm with free room before and behind it. */
void USunsetTest_FixKerb::Look()
{
	const USunsetCity* City = USunsetCity::Get(this); FCollisionQueryParams Q(NAME_None, false, Me()); const auto Height = [&](const FVector& P) { FHitResult H; return GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 150), P - FVector(0, 0, 150), ECC_Pawn, Q) ? float(H.ImpactPoint.Z) : -999.f; };
	const auto Free = [&](const FVector& Ground) { return !GetWorld()->OverlapBlockingTestByChannel(Ground + FVector(0, 0, 112), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(38.f, 90.f), Q); };
	Kerbs.Add({ FVector(-5700, 4738, 0), FVector(0, 1, 0) });		// in front of the police station, where a test got stuck
	for (int32 I = 0; I < City->Lanes.Num() && Kerbs.Num() < 14; I += 5)
	{
		const FSunsetLane& L = City->Lanes[I]; if (L.bJunction || L.Length < 3000) continue; FVector D; const FVector P = L.At(L.Length * 0.45f, &D), R(-D.Y, D.X, 0);
		for (float Far = 120.f; Far < 900.f; Far += 10.f) if (const float A = Height(P + R * (Far - 30)), B = Height(P + R * (Far + 10)); A > -50 && B - A > 11.f && B - A < 26.f) { const FVector K = FVector(P.X, P.Y, A) + R * Far; if (Free(FVector(K.X, K.Y, A) - R * 70) && Free(FVector(K.X, K.Y, B) + R * 90)) Kerbs.Add({ K, R }); break; }
	}
	Note(TEXT("kerbs"), Kerbs.Num());
}
void USunsetTest_FixKerb::Try(float Slope, bool bWalking)
{
	const FString What = FString::Printf(TEXT("%s, slope limit %.0f"), bWalking ? TEXT("walking") : TEXT("jogging"), Slope); Do([this, Slope, bWalking] { Me()->GetCharacterMovement()->SetWalkableFloorAngle(Slope); Next = Over = Tries = Frames = 0; Clock = 0.f; Stuck.Reset(); if (bWalking) Press("walk"); }); Wait(0.2f);
	Plan.Add([this, bWalking](float T, float Dt)
	{
		if (!Kerbs.IsValidIndex(Next)) return true; const FKerb& K = Kerbs[Next]; Clock += Dt; ++Frames;
		if (Clock <= Dt * 1.5f) { Go(K.At - K.Dir * 62, float(K.Dir.Rotation().Yaw)); return false; } if (Clock < 0.35f) return false; Keys(FVector2D(0, 1));
		const float Past = float((Me()->GetActorLocation() - K.At) | K.Dir); const bool bOver = Past > 45.f; if (!bOver && Clock < (bWalking ? 2.6f : 1.6f)) return false;
		++Tries; Over += bOver; if (!bOver) Stuck += FString::Printf(TEXT("%.0f %.0f (%.0f cm), "), K.At.X / 100, K.At.Y / 100, Past); ++Next; Clock = 0.f; Keys(FVector2D::ZeroVector); return false;
	});
	Do([this, What, Slope, bWalking]
	{
		if (bWalking) Press("walk"); const FString Text = FString::Printf(TEXT("%s: over %d of %d kerbs"), *What, Over, Tries); if (!Stuck.IsEmpty()) Note(What + TEXT(", stuck at"), Stuck); if (Slope < Feel::SlopeMax) Note(What, Text); else Check(Over == Tries && Tries > 6, Text);
	});
}
void USunsetTest_FixKerb::Begin()
{
	Wait(0.5f); Do([this] { Look(); }); for (const float Slope : { 48.f, Feel::SlopeMax }) for (const bool bWalking : { false, true }) Try(Slope, bWalking);
	Do([this] { Check(Me()->GetCharacterMovement()->GetWalkableFloorAngle() == Feel::SlopeMax, TEXT("the last limit is the one of the game")); });
}

// ------------------------------------------------------------------ Benny
void USunsetTest_FixBenny::Begin()
{
	NewGame(); USunsetProfile::Get(this)->Data->CompletedMissions = { TEXT("eve_donus"), TEXT("dort_paket"), TEXT("taksimetre"), TEXT("kirmizi_iz"), TEXT("gun_batimi_kupasi"), TEXT("golge") }; if (USunsetTraffic* Tr = USunsetTraffic::Get(this)) { Tr->Density = 0.f; Tr->ClearArea(FVector::ZeroVector, 100000.f); }
	USunsetEvents::Get(this)->OnSound.AddWeakLambda(this, [this](FName Name, const FVector& Where, float, AActor* Source) { if (!Name.ToString().StartsWith(TEXT("benny_"))) return; const AActor* B = M()->Person(TEXT("benny")); Heard.Add({ Name, Clock, M()->CurrentLine() != nullptr, B && Source == B && FVector::Dist(Where, B->GetActorLocation()) < 50 }); });
}
void USunsetTest_FixBenny::Carry(float Dt, float Bend, float Push)
{
	ASunsetVehicle* V = M()->Car(TEXT("sedan")); UPrimitiveComponent* Root = V ? Cast<UPrimitiveComponent>(V->GetRootComponent()) : nullptr; if (!Root || !Root->IsSimulatingPhysics()) return;
	Speed = FMath::Clamp(Speed + Push * Dt, 2.f, 20.f); Yaw += FMath::RadiansToDegrees(Bend / Speed) * Dt; Root->SetEnableGravity(false); Root->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector); Root->SetPhysicsLinearVelocity(FRotator(0, Yaw, 0).Vector() * Speed * 100);
}
void USunsetTest_FixBenny::Step(float Dt, float Time)
{
	USunsetMissions* Ms = M(); T += Dt; Clock += Dt; const auto Next = [this] { ++Part; T = 0.f; }; if (Part > 1 && Ms->GetPhase() != ESunsetMissionPhase::Running) { Check(false, TEXT("the mission ended: ") + Ms->GetFailReason().ToString()); Finish(); return; }
	switch (Part)
	{
	case 0: if (T > 0.5f) { Go(FSunsetPlace::Resolve(GetWorld(), TEXT("hotel_miramar@0,-3")).Pos); Check(Ms->StartMission(TEXT("narin_yolcu")), TEXT("the delicate passenger mission starts")); Next(); } break;
	case 1: if (Ms->GetStep() < 2) { Act(Dt); if (T > 40.f) { Check(false, TEXT("Benny does not get in")); Finish(); } break; }
		if (ASunsetVehicle* V = Ms->Car(TEXT("sedan"))) { V->SetMode(ESunsetVehicleMode::Physics); V->SetActorLocation(V->GetActorLocation() + FVector(0, 0, 15000), false, nullptr, ETeleportType::TeleportPhysics); } Next(); break;
	case 2: Carry(Dt, T > 0.5f && T < 2.f ? 9.f : 0.f, 0.f); if (T > 2.2f) { FSunsetMeter B; Check(Ms->IsTalking() && Heard.Num() == 0 && Ms->GetMeter(B) && B.Value < 0.9f, FString::Printf(TEXT("a hard bend while he speaks: silence, the bar falls to %.2f"), Ms->GetComfort())); Next(); } break;
	case 3: Carry(Dt, 0.f, 0.f); if (Ms->IsTalking()) Ms->SkipLine(); else if (T > 1.f) { Ms->SetComfort(FText::FromString(TEXT("mide")), 1.25f); Next(); } break;
	case 4: Carry(Dt, T < 1.4f ? 8.f : 0.f, 0.f); if (T > 8.f) Next(); break;		// a hard bend
	case 5: Carry(Dt, T < 1.4f ? 8.f : 0.f, 0.f); if (T > 8.f) Next(); break;		// another one soon after
	case 6: Carry(Dt, 0.f, T < 1.f ? -10.f : T < 7.5f ? 1.4f : 0.f); if (T > 8.f) Next(); break;	// full brake, then gently on
	case 7: Carry(Dt, 0.f, 0.f); if (T > 0.1f) { USunsetEvents::Get(this)->OnVehicleCrash.Broadcast(Ms->Car(TEXT("sedan")), nullptr, 32.f); Next(); } break;
	case 8: Carry(Dt, 0.f, 0.f); if (T > 8.f) Next(); break;
	default:
	{
		FString All; float Gap = 99.f; bool bClean = true, bHim = true; for (int32 I = 0; I < Heard.Num(); ++I) { All += FString::Printf(TEXT("%s %.1f s, "), *Heard[I].Name.ToString(), Heard[I].At); if (I) Gap = FMath::Min(Gap, Heard[I].At - Heard[I - 1].At); bClean &= !Heard[I].bTalking; bHim &= Heard[I].bAtHim; }
		Note(TEXT("heard"), All); Note(TEXT("stomach at the end"), Ms->GetComfort()); static const FName Want[] = { "benny_sick", "benny_sick_short", "benny_scream", "benny_scream", "benny_count" }; bool bOrder = Heard.Num() == 5; for (int32 I = 0; I < 5 && bOrder; ++I) bOrder = Heard[I].Name == Want[I];
		Check(bOrder, TEXT("bend: sick, next bend: short, brake: scream, crash: scream, below half: counts")); Check(Gap >= 5.95f, FString::Printf(TEXT("at least 6 s between two, measured to a frame (%.2f s)"), Gap)); Check(bClean, TEXT("never over a spoken line")); Check(bHim && Heard.Num(), TEXT("they come from Benny's seat")); Ms->GiveUp(); Finish();
	}
	}
}
