#include "QA/PlayerTests.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetTraffic.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCamera.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetPlayerController.h"
#include "Vehicles/SunsetVehicle.h"

// ------------------------------------------------------------------ helpers
ASunsetTestDummy::ASunsetTestDummy()
{
	GetCapsuleComponent()->InitCapsuleSize(34.f, 92.f); GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -94), FRotator(0, -90, 0)); AutoPossessAI = EAutoPossessAI::Disabled; GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; GetCharacterMovement()->bRunPhysicsWithNoController = true;
}
void ASunsetTestDummy::BeginPlay() { Super::BeginPlay(); GetMesh()->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"))); GetMesh()->SetAnimInstanceClass(USunsetAnimInstance::StaticClass()); }
float ASunsetTestDummy::TakeSunsetDamage(const FSunsetDamageEvent& E)
{
	if (IsDead()) return 0.f; ++Hits; Health -= E.Amount; if (E.Causer.IsValid()) LastDistance = float(FVector::Dist2D(E.Causer->GetActorLocation(), GetActorLocation())); LaunchCharacter(E.Impulse, false, false); if (USunsetAnimInstance* A = Cast<USunsetAnimInstance>(GetMesh()->GetAnimInstance())) A->Play(E.Amount > 16.f ? "Hit_Heavy" : "Hit_Light_1", { .BlendIn = 0.05f });
	if (IsDead()) { GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision); GetCharacterMovement()->DisableMovement(); GetMesh()->SetCollisionProfileName(TEXT("Ragdoll")); GetMesh()->SetAllBodiesSimulatePhysics(true); GetMesh()->SetSimulatePhysics(true); }
	return E.Amount;
}

ASunsetCharacter* USunsetPlayerTest::Me() const { return ASunsetCharacter::Get(this); }
ASunsetPlayerController* USunsetPlayerTest::Hands() const { return World.IsValid() ? Cast<ASunsetPlayerController>(World->GetFirstPlayerController()) : nullptr; }
void USunsetPlayerTest::Keys(const FVector2D& Move, const FVector2D& Look) const { HeldMove = Move; if (Hands()) Hands()->TestInput(Move, Look); }
void USunsetPlayerTest::Press(FName A, bool bDown) const { if (ASunsetPlayerController* H = Hands()) H->TestInput(HeldMove, FVector2D::ZeroVector, A, bDown); }
void USunsetPlayerTest::Wait(float S) { Plan.Add([S](float T, float) { return T >= S; }); }
void USunsetPlayerTest::Do(TFunction<void()> What) { Plan.Add([What](float, float) { What(); return true; }); }
void USunsetPlayerTest::Until(float Limit, const FString& What, TFunction<bool()> Done) { Plan.Add([this, Limit, What, Done](float T, float) { if (Done()) { Check(true, FString::Printf(TEXT("%s (%.2f s)"), *What, T)); return true; } if (T > Limit) { Check(false, FString::Printf(TEXT("%s within %.1f s"), *What, Limit)); return true; } return false; }); }
void USunsetPlayerTest::Go(const FVector& G, float Yaw) { Keys(FVector2D::ZeroVector); if (Me()) Me()->PlaceAt(G, Yaw); }
AActor* USunsetPlayerTest::Block(const FVector& Center, const FVector& Size, float Yaw) const
{
	AStaticMeshActor* A = GetWorld()->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(FRotator(0, Yaw, 0), Center, Size / 100.)); A->SetMobility(EComponentMobility::Movable); A->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); A->FinishSpawning(FTransform(FRotator(0, Yaw, 0), Center, Size / 100.)); return A;
}
void USunsetPlayerTest::Step(float Dt, float)
{
	if (!Me() || !Hands()) { Check(false, TEXT("the player exists")); Finish(); return; }
	if (!bCity && At == 0 && StepTime == 0.f)	// these tests want an empty stage
	{
		if (USunsetTraffic* T = USunsetTraffic::Get(this)) { T->Density = T->ParkedDensity = 0.f; T->ClearArea(Me()->GetActorLocation(), 100000.f); } if (USunsetCrowd* C = USunsetCrowd::Get(this)) { C->Density = 0.f; C->ClearArea(Me()->GetActorLocation(), 100000.f); }
	}
	Watch(Dt); if (!Plan.IsValidIndex(At)) { Finish(); return; }
	if (Plan[At](StepTime, Dt)) { ++At; StepTime = 0.f; } else StepTime += Dt;
}

// ------------------------------------------------------------------ walking
void USunsetTest_PlayerWalk::Watch(float Dt)
{
	if (!bWatch || Dt <= 0.f) return; USunsetAnimInstance* A = Me()->GetAnim(); if (!A) return;
	for (int32 F = 0; F < 2; ++F) Slide[0] += A->GetFootSlide(F); Way += Me()->GetVelocity().Size2D() * Dt; ++SlideN;
	if (Me()->GetActorLocation().X < -790. && Me()->GetActorLocation().X > -1000. && Me()->GetActorLocation().Y > -200.) return;	// the drop behind the stairs
	const double H = A->GetHeadWorld().Z; if (LastHead != 0.) Hop = FMath::Max(Hop, FMath::Abs(H - LastHead)); LastHead = H;
}

void USunsetTest_PlayerWalk::Begin()
{
	const auto Speed = [this](const TCHAR* What, float Want) { Check(FMath::Abs(Kept[0] - Want) < Want * 0.04f, FString::Printf(TEXT("%s speed %.0f cm/s, wanted %.0f"), What, Kept[0], Want)); };
	const auto Slip = [this](const TCHAR* What, double Max) { const double S = Way > 1. ? Slide[0] / Way : 0.; Note(FString(What) + TEXT("_foot_slide_share"), S); Check(S < Max, FString::Printf(TEXT("%s: planted feet slide %.1f %% of the way"), What, S * 100.)); bWatch = false; };
	const auto Start = [this] { Slide[0] = Way = 0.; SlideN = 0; bWatch = true; Hop = LastHead = 0.; };
	const auto Stop = [this](const TCHAR* What, float Max) { Do([this] { Mark = Me()->GetActorLocation(); Keys(FVector2D::ZeroVector); }); Plan.Add([this](float T, float) { if (Me()->GetVelocity().Size2D() < 5. || T > 2.f) { Kept[2] = T; return true; } return false; });
		Do([this, What, Max] { const float D = float(FVector::Dist2D(Mark, Me()->GetActorLocation())); Check(D < Max && D > Max * 0.2f, FString::Printf(TEXT("%s stops after %.0f cm in %.2f s (at most %.0f cm)"), What, D, Kept[2], Max)); }); };

	Do([this] { Go(FVector(-1500, -2500, 0), 0); }); Wait(1.f);
	Do([this] { Check(FMath::Abs(Me()->GetFeet().Z) < 4., FString::Printf(TEXT("stands on the ground, feet at %.1f cm"), Me()->GetFeet().Z)); });
	Do([this] { const auto List = Hands()->GetControlList(); bool bFull = List.Num() >= 17; for (const auto& R : List) bFull &= !R.Key.IsEmpty() && !R.Value.IsEmpty(); Check(bFull, FString::Printf(TEXT("%d rows for the controls screen"), List.Num())); });
	// jog
	Do([this] { Mark = Me()->GetActorLocation(); Keys(FVector2D(0, 1)); }); Plan.Add([this](float T, float) { if (Me()->GetVelocity().Size2D() > Feel::JogSpeed * 0.95 || T > 2.f) { Kept[1] = T; return true; } return false; });
	Do([this] { Check(Kept[1] > 0.18f && Kept[1] < 0.65f, FString::Printf(TEXT("reaches the jog in %.2f s"), Kept[1])); }); Wait(0.6f); Do(Start); Wait(2.f); Do([this, Speed, Slip] { Kept[0] = float(Me()->GetVelocity().Size2D()); Speed(TEXT("jog"), Feel::JogSpeed); Slip(TEXT("jog"), 0.06); }); Stop(TEXT("jog"), 120.f); Wait(0.8f);
	// walk
	Do([this, Start] { Press("walk"); }); Wait(0.2f); Do([this] { Keys(FVector2D(0, 1)); }); Wait(1.f); Do(Start); Wait(2.f); Do([this, Speed, Slip] { Kept[0] = float(Me()->GetVelocity().Size2D()); Speed(TEXT("walk"), Feel::WalkSpeed); Slip(TEXT("walk"), 0.08); }); Stop(TEXT("walk"), 45.f); Do([this] { Press("walk"); }); Wait(0.5f);
	// sprint and stamina
	Do([this] { Go(FVector(-3500, -2500, 0), 0); }); Wait(0.5f); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); Kept[3] = Me()->GetStamina01(); }); Wait(1.5f); Do(Start); Wait(1.5f);
	Do([this, Speed, Slip] { Kept[0] = float(Me()->GetVelocity().Size2D()); Speed(TEXT("sprint"), Feel::SprintSpeed); Slip(TEXT("sprint"), 0.08); Check(Me()->GetStamina01() < Kept[3] - 0.1f, FString::Printf(TEXT("sprinting costs stamina: %.2f to %.2f in 3 s"), Kept[3], Me()->GetStamina01())); });
	Do([this] { HeldMove = FVector2D::ZeroVector; Press("sprint", false); Mark = Me()->GetActorLocation(); }); Plan.Add([this](float T, float) { return Me()->GetVelocity().Size2D() < 5. || T > 2.5f; });
	Do([this] { const float D = float(FVector::Dist2D(Mark, Me()->GetActorLocation())); Check(D > 60.f && D < 260.f, FString::Printf(TEXT("sprint stops after %.0f cm"), D)); });
	// out of breath
	Do([this] { Go(FVector(-3800, -2500, 0), 0); }); Wait(0.3f); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); }); Plan.Add([this](float T, float) { if (Me()->GetActorLocation().X > 3400.) { const FVector P = Me()->GetFeet(); Me()->SetActorLocation(FVector(-3800, P.Y, Me()->GetActorLocation().Z), false, nullptr, ETeleportType::TeleportPhysics); } return T > 15.f; });
	Do([this] { Check(!Me()->IsSprinting() && Me()->GetVelocity().Size2D() < Feel::JogSpeed * 1.1, FString::Printf(TEXT("after 15 s he is out of breath: %.0f cm/s, stamina %.2f"), Me()->GetVelocity().Size2D(), Me()->GetStamina01())); HeldMove = FVector2D::ZeroVector; Press("sprint", false); }); Wait(1.f);
	// turning round while running keeps some weight but answers quickly
	Do([this] { Go(FVector(-1500, -2500, 0), 0); }); Wait(0.3f); Do([this] { Keys(FVector2D(0, 1)); }); Wait(1.2f); Do([this] { Keys(FVector2D(0, -1)); }); Plan.Add([this](float T, float) { if (Me()->GetVelocity().X < -Feel::JogSpeed * 0.9 || T > 3.f) { Kept[4] = T; return true; } return false; });
	Do([this] { Check(Kept[4] < 1.1f && Kept[4] > 0.35f, FString::Printf(TEXT("turns right round in %.2f s"), Kept[4])); Keys(FVector2D::ZeroVector); }); Wait(0.6f);
	// crouch
	Do([this] { Press("crouch"); }); Wait(0.5f); Do([this] { Check(Me()->bIsCrouched, TEXT("crouches")); Keys(FVector2D(0, 1)); }); Wait(1.2f); Do([this, Speed] { Kept[0] = float(Me()->GetVelocity().Size2D()); Speed(TEXT("crouched"), Feel::CrouchSpeed); Keys(FVector2D::ZeroVector); Press("crouch"); }); Wait(0.6f); Do([this] { Check(!Me()->bIsCrouched, TEXT("stands up again")); });
	// steps: x -600 to -775, 15 cm each
	Do([this] { Go(FVector(-300, 0, 0), 180); }); Wait(0.5f); Do([this, Start] { Start(); Keys(FVector2D(0, 1)); }); Plan.Add([this](float T, float) { Kept[5] = FMath::Max(Kept[5], float(Me()->GetFeet().Z)); return Me()->GetActorLocation().X < -950. || T > 4.f; });
	Do([this] { Check(Kept[5] > 80.f && Me()->GetActorLocation().X < -940., FString::Printf(TEXT("jogs up the stairs to %.0f cm and off them"), Kept[5])); Note(TEXT("stairs_largest_head_step_cm"), Hop); Check(Hop < 9., FString::Printf(TEXT("the head never jumps on stairs: at most %.1f cm in a frame"), Hop)); Keys(FVector2D::ZeroVector); bWatch = false; });
}

// ------------------------------------------------------------------ obstacles
void USunsetTest_PlayerClimb::Begin()
{
	struct FCase { float Y, H; bool bSprint; }; const FCase Cases[] = { { -900, 40, false }, { -400, 90, false }, { 100, 140, false }, { 600, 200, false }, { -900, 40, true }, { -400, 90, true } };
	for (const FCase& C : Cases)
	{
		Do([this, C] { Go(FVector(C.bSprint ? -150 : 250, C.Y, 0), 0); }); Wait(0.4f); Do([this, C] { HeldMove = FVector2D(0, 1); if (C.bSprint) Press("sprint"); else Keys(HeldMove); Kept[0] = 0.f; });
		Plan.Add([this, C](float T, float) { if (!C.bSprint && Kept[0] == 0.f && Me()->GetActorLocation().X > 415.) { Kept[0] = 1.f; Press("jump"); } if (Me()->GetBody() == ESunsetBody::Climb) { Kept[0] = 2.f; return true; } return T > 3.f; });
		Do([this, C] { Check(Kept[0] == 2.f, FString::Printf(TEXT("%.0f cm: %s starts the climb"), C.H, C.bSprint ? TEXT("sprinting into it") : TEXT("jump"))); HeldMove = FVector2D::ZeroVector; Press("sprint", false); Keys(FVector2D::ZeroVector); }); Plan.Add([this](float T, float) { return Me()->GetBody() != ESunsetBody::Climb || T > 3.f; }); Wait(0.35f);
		Do([this, C] { const FVector F = Me()->GetFeet(); Check(FMath::Abs(F.Z - C.H) < 5. && F.X > 495., FString::Printf(TEXT("%.0f cm: stands on top, feet at %.1f cm"), C.H, F.Z)); });
	}
	// thin walls are vaulted, high ones are not climbable
	const float Walls[] = { 45, 75, 108, 240 }; for (int32 I = 0; I < 4; ++I) { const float H = Walls[I], Y = -3000.f - I * 500.f; const bool bCan = H < 200.f;
		Do([this, H, Y] { Block(FVector(600, Y, H / 2), FVector(30, 300, H)); Go(FVector(-100, Y, 0), 0); }); Wait(0.4f); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); Kept[0] = 0.f; Kept[1] = 1e9f; });
		Plan.Add([this](float T, float) { if (Me()->GetBody() == ESunsetBody::Climb) Kept[0] = 1.f; if (Me()->GetActorLocation().X > 560.) Kept[1] = FMath::Min(Kept[1], float(Me()->GetVelocity().Size2D())); return Me()->GetActorLocation().X > 900. || T > 3.f; });
		Do([this, H, bCan] { const FVector F = Me()->GetFeet(); if (bCan) Check(Kept[0] == 1.f && F.X > 880. && FMath::Abs(F.Z) < 6., FString::Printf(TEXT("%.0f cm wall: vaulted at a run, lands at x %.0f, feet %.1f"), H, F.X, F.Z)); else Check(Kept[0] == 0.f && F.X < 600., FString::Printf(TEXT("%.0f cm wall: stays in front of it"), H)); HeldMove = FVector2D::ZeroVector; Press("sprint", false); }); Wait(0.3f); }
}

// ------------------------------------------------------------------ cars
void USunsetTest_PlayerCar::Begin()
{
	USunsetEvents* E = USunsetEvents::Get(this); E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime C, const FVector&, APawn*, AActor*) { if (C == ESunsetCrime::VehicleTheft) ++Thefts; }); E->OnPlayerEnteredVehicle.AddWeakLambda(this, [this](ASunsetVehicle*) { ++Entered; }); E->OnPlayerExitedVehicle.AddWeakLambda(this, [this](ASunsetVehicle*) { ++Left; });
	const FVector Spot(-1500, -3000, 0); Do([this, Spot] { Car = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(FRotator(0, 0, 0), Spot), ESunsetVehicleMode::Parked); Check(Car != nullptr, TEXT("a car is there")); }); Wait(1.f);
	const auto Trip = [this, Spot](const TCHAR* Side, const FVector& From, float Yaw)
	{
		Do([this, Spot, From, Yaw] { Go(Spot + From, Yaw); }); Wait(0.5f); Do([this] { Check(Me()->FindCar() == Car, TEXT("the car is offered")); Press("enter"); });
		Until(7.f, FString(Side) + TEXT(": he gets in"), [this] { return Me()->IsDriving(); }); Wait(1.2f);
		Do([this, Side] { const FVector Hip = Me()->GetMesh()->GetBoneLocation(TEXT("pelvis")), Seat = Car->GetSeatTransform(0).GetLocation(); const double D = FVector::Dist(Hip, Seat); Check(D < 8., FString::Printf(TEXT("%s: hips on the driver's seat, %.1f cm off"), Side, D)); Check(Car->GetDriver() == Me(), TEXT("he is the driver")); });
		Do([this] { Press("enter"); }); Until(3.f, FString(Side) + TEXT(": he gets out"), [this] { return Me()->GetBody() == ESunsetBody::Foot && !Me()->IsDriving(); }); Wait(0.7f);
		Do([this, Side] { const FVector L = Car->GetActorTransform().InverseTransformPosition(Me()->GetActorLocation()); Check(FMath::Abs(L.Y) > 100. && FMath::Abs(Me()->GetFeet().Z) < 8. && Me()->GetCharacterMovement()->IsMovingOnGround(), FString::Printf(TEXT("%s: stands clear beside the car, %.0f cm to the side, feet at %.1f"), Side, L.Y, Me()->GetFeet().Z)); Check(Car->GetDriver() == nullptr, TEXT("the seat is free")); });
	};
	Trip(TEXT("left"), FVector(-60, -330, 0), 60); Trip(TEXT("right"), FVector(-40, 340, 0), -60); Trip(TEXT("behind"), FVector(-420, 30, 0), 0);
	Do([this] { Check(Thefts == 1 && Entered == 3 && Left == 3, FString::Printf(TEXT("the same car three times is one theft: %d, %d in, %d out"), Thefts, Entered, Left)); });
	// the left side is walled up: he uses the other one
	Do([this, Spot] { Things.Add(Block(Spot + FVector(0, -135, 100), FVector(600, 30, 200))); }); Wait(0.2f); Do([this, Spot] { Car->bPlayerOwned = true; Go(Spot + FVector(40, 330, 0), -90); }); Wait(0.4f); Do([this] { Press("enter"); }); Until(7.f, TEXT("wall on the left: he gets in on the right"), [this] { return Me()->IsDriving(); }); Wait(1.2f); Do([this] { Press("enter"); });
	Until(3.f, TEXT("and out on the right"), [this] { return Me()->GetBody() == ESunsetBody::Foot && !Me()->IsDriving(); }); Do([this] { Check(Car->GetActorTransform().InverseTransformPosition(Me()->GetActorLocation()).Y > 80., TEXT("on the free side")); Check(Thefts == 1, TEXT("his own car is no theft")); });
	// instant, and the way out when everything is gone
	Do([this] { Me()->EnterVehicle(Car, true); Check(Me()->IsDriving(), TEXT("instant entry")); }); Wait(0.5f); Do([this] { Me()->ExitVehicle(true); Check(!Me()->IsDriving(), TEXT("instant exit")); }); Wait(0.3f); Do([this] { Me()->EnterVehicle(Car, true); }); Wait(0.3f); Do([this] { Car->Destroy(); }); Wait(0.6f); Do([this] { Check(!Me()->IsDriving() && Me()->GetBody() == ESunsetBody::Foot && Me()->GetFeet().Z > -20., TEXT("a car that disappears leaves him on his feet")); });
	// the interact key offers it from close by
	Do([this, Spot] { Car = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(FRotator(0, 0, 0), Spot + FVector(0, 1200, 0))); Go(Spot + FVector(0, 960, 0), 90); }); Wait(0.7f); Do([this] { Check(Me()->Focus.Get() == Car, TEXT("E offers the car from beside it")); Car->Destroy(); }); Wait(0.3f);
	// on its roof: he crawls out beside it
	Do([this, Spot] { Car = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(FRotator(0, 0, 0), Spot + FVector(0, 1200, 0)), ESunsetVehicleMode::Physics); Me()->EnterVehicle(Car, true); }); Wait(0.5f); Do([this, Spot] { Car->SetActorLocationAndRotation(Spot + FVector(0, 1200, 175), FRotator(0, 0, 180), false, nullptr, ETeleportType::TeleportPhysics); }); Wait(1.2f);
	Do([this] { Kept[6] = float(Car->GetActorUpVector().Z); Press("enter"); }); Until(5.f, TEXT("out of a car on its roof"), [this] { return Me()->GetBody() == ESunsetBody::Foot && !Me()->IsDriving(); }); Wait(0.5f); Do([this] { Check(Kept[6] < 0.f && FMath::Abs(Me()->GetFeet().Z) < 10. && FVector::Dist2D(Me()->GetActorLocation(), Car->GetActorLocation()) > 120., FString::Printf(TEXT("stands beside it (car up %.2f, %.0f cm away, feet %.1f)"), Kept[6], FVector::Dist2D(Me()->GetActorLocation(), Car->GetActorLocation()), Me()->GetFeet().Z)); });
	Do([this] { Check(!Me()->EnterVehicle(Car), TEXT("and cannot get in again while it lies there")); Car->Destroy(); });
	// walking away cancels
	Do([this, Spot] { Car = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(FRotator(0, 0, 0), Spot + FVector(1500, 0, 0))); Go(Spot + FVector(1500, -460, 0), 90); }); Wait(0.5f); Do([this] { Press("enter"); }); Wait(0.42f); Do([this] { Keys(FVector2D(0, -1)); }); Wait(0.4f); Do([this] { Check(Me()->GetBody() == ESunsetBody::Foot && !Me()->IsDriving(), TEXT("moving away calls it off")); Keys(FVector2D::ZeroVector); });
}

// ------------------------------------------------------------------ damage, death, falls
void USunsetTest_PlayerDeath::Begin()
{
	USunsetEvents* E = USunsetEvents::Get(this); E->OnPlayerDied.AddWeakLambda(this, [this] { ++Died; }); E->OnPlayerRespawned.AddWeakLambda(this, [this] { ++Back; });
	const auto Hurt = [this](float A, ESunsetDamage T, const FVector& Push) { FSunsetDamageEvent D; D.Amount = A; D.Type = T; D.Impulse = Push; D.Location = Me()->GetActorLocation() + FVector(50, 0, 0); Me()->TakeSunsetDamage(D); };
	Do([this] { Go(FVector(0, -2500, 0), 0); }); Wait(0.5f); Do([this, Hurt] { Hurt(70.f, ESunsetDamage::Melee, FVector::ZeroVector); Check(FMath::IsNearlyEqual(Me()->GetHealth01(), 0.3f, 0.01f), TEXT("70 damage leaves 30")); }); Wait(5.f); Do([this] { Check(Me()->GetHealth01() < 0.31f, TEXT("no healing right after a hit")); }); Wait(10.5f);
	Do([this] { Check(Me()->GetHealth01() > 0.47f && Me()->GetHealth01() <= 0.501f, FString::Printf(TEXT("heals slowly up to half: %.2f"), Me()->GetHealth01())); Me()->Heal(100.f); });
	// falls
	const float Heights[] = { 300, 550, 800 }; for (const float H : Heights) { Do([this, H] { Me()->Heal(100.f); Go(FVector(500, -2500, 0), 0); Me()->SetActorLocation(FVector(500, -2500, H + 95)); }); Until(4.f, FString::Printf(TEXT("falls %.0f cm"), H), [this] { return Me()->GetFeet().Z < 30. && (Me()->GetCharacterMovement()->IsMovingOnGround() || Me()->IsTumbling()); }); Wait(0.3f); Do([this, H] { const float L = 1.f - Me()->GetHealth01(); Check(H < 600.f ? L < 0.01f : L > 0.15f && L < 0.8f, FString::Printf(TEXT("a fall of %.0f cm costs %.0f"), H, L * 100.f)); }); }
	Until(6.f, TEXT("gets up after the bad fall"), [this] { return Me()->GetBody() == ESunsetBody::Foot; }); Do([this] { Check(FMath::Abs(Me()->GetFeet().Z) < 6., FString::Printf(TEXT("and stands on the ground (%.1f)"), Me()->GetFeet().Z)); });
	// a car hits him: thrown, then up again
	Do([this, Hurt] { Me()->Heal(100.f); Hurt(25.f, ESunsetDamage::Vehicle, FVector(700, 100, 250)); Check(Me()->IsTumbling(), TEXT("a hard hit throws him")); Mark = Me()->GetViewCenter(); }); Wait(0.8f); Do([this] { const double D = FVector::Dist2D(Mark, Me()->GetViewCenter()); Check(D > 100., FString::Printf(TEXT("the body flies %.0f cm"), D)); }); Until(7.f, TEXT("gets up"), [this] { return Me()->GetBody() == ESunsetBody::Foot; });
	// death
	Do([this, Hurt] { Hurt(500.f, ESunsetDamage::Explosion, FVector(300, 0, 300)); Check(Me()->IsDead() && Died == 1, TEXT("dies once, and says so")); }); Wait(2.f); Do([this] { Check(Me()->GetMesh()->IsSimulatingPhysics(), TEXT("lies as a ragdoll")); Note(TEXT("body_z"), Me()->GetMesh()->GetBoneLocation(TEXT("pelvis")).Z); Check(Me()->GetMesh()->GetBoneLocation(TEXT("pelvis")).Z < 60., TEXT("on the ground")); });
	Until(6.f, TEXT("wakes up at the hospital"), [this] { return Back > 0; }); Wait(0.6f); Do([this] { Check(!Me()->IsDead() && Me()->GetHealth01() > 0.99f && Me()->GetBody() == ESunsetBody::Foot && !Me()->GetMesh()->IsSimulatingPhysics(), TEXT("healthy, on his feet")); Mark = Me()->GetActorLocation(); Note(TEXT("hospital"), Mark.ToString()); Keys(FVector2D(0, 1)); }); Wait(1.f);
	Do([this] { Check(FVector::Dist2D(Mark, Me()->GetActorLocation()) > 200., TEXT("and can walk")); Keys(FVector2D::ZeroVector); Check(Died == 1, TEXT("one death only")); });
	// arrest
	Wait(1.f); Do([this] { Me()->SetArrested(true); Mark = Me()->GetActorLocation(); Keys(FVector2D(0, 1)); }); Wait(1.2f); Do([this] { const USunsetAnimInstance* A = Me()->GetAnim(); Check(FVector::Dist2D(Mark, Me()->GetActorLocation()) < 10., TEXT("under arrest he does not move")); const double Up = const_cast<USunsetAnimInstance*>(A)->GetHandWorld(0).Z - const_cast<USunsetAnimInstance*>(A)->GetHeadWorld().Z; Check(Up > -8., FString::Printf(TEXT("hands up, %.0f cm above the head bone"), Up)); Keys(FVector2D::ZeroVector); Me()->SetArrested(false); }); Wait(0.5f);
}

// ------------------------------------------------------------------ water
void USunsetTest_PlayerSwim::Begin()
{
	// the sea is lent to the flat test map: 60 cm deep to wade, 300 cm to swim
	Do([this] { Go(FVector(0, -2500, 0), 0); }); Wait(0.6f); Do([this] { Me()->TestSea = 60.f; Keys(FVector2D(0, 1)); }); Wait(1.5f); Do([this] { const double V = Me()->GetVelocity().Size2D(); Check(V < Feel::WadeSpeed * 1.05 && V > 100., FString::Printf(TEXT("wades at %.0f cm/s"), V)); });
	Do([this] { Me()->TestSea = 300.f; }); Until(2.f, TEXT("swims in deep water"), [this] { return Me()->IsSwimming(); }); Wait(2.5f);
	Do([this] { const double V = Me()->GetVelocity().Size2D(), Z = Me()->GetFeet().Z; Check(FMath::Abs(V - Feel::SwimSpeed) < 15., FString::Printf(TEXT("swims at %.0f cm/s"), V)); Check(FMath::Abs(Z - 150.) < 12., FString::Printf(TEXT("floats with the feet at %.0f of 300 cm"), Z)); const double H = Me()->GetAnim()->GetHeadWorld().Z; Note(TEXT("head_over_water"), H - 300.); Shot(TEXT("swim")); });
	Do([this] { Keys(FVector2D::ZeroVector); }); Wait(1.f); Do([this] { Me()->TestSea = 100.f; }); Until(3.f, TEXT("stands again where it is shallow"), [this] { return !Me()->IsSwimming() && Me()->GetCharacterMovement()->IsMovingOnGround(); });
	Do([this] { Me()->TestSea = 0.f; }); Wait(1.f); Do([this] { Mark = Me()->GetFeet(); Me()->TestSea = 320.f; HeldMove = FVector2D(0, 1); Press("sprint"); Kept[0] = Me()->GetHealth01(); }); Until(40.f, TEXT("an exhausted swimmer comes back to the shore"), [this] { return FVector::Dist(Mark, Me()->GetFeet()) < 60. && Me()->GetHealth01() < Kept[0] - 0.1f; }); Do([this] { Me()->TestSea = 0.f; HeldMove = FVector2D::ZeroVector; Press("sprint", false); }); Wait(0.6f); Do([this] { Check(!Me()->IsDead() && !Me()->IsSwimming(), TEXT("alive")); });
}

// ------------------------------------------------------------------ fists
void USunsetTest_PlayerFight::Begin()
{
	USunsetEvents::Get(this)->OnCrime.AddWeakLambda(this, [this](ESunsetCrime C, const FVector&, APawn*, AActor*) { Assaults += C == ESunsetCrime::Assault; Kills += C == ESunsetCrime::KilledPedestrian; });
	const auto Put = [this](double X, double Y) { if (Dummy) Dummy->Destroy(); FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; Dummy = GetWorld()->SpawnActor<ASunsetTestDummy>(FVector(X, Y, 96), FRotator(0, 180, 0), S); };
	Do([this, Put] { Go(FVector(0, -2500, 0), 0); Put(200, -2460); }); Wait(0.8f); for (int32 I = 0; I < 3; ++I) { Do([this] { Press("attack"); }); Wait(0.42f); } Wait(1.f);
	Do([this] { Check(Dummy->Hits == 3, FString::Printf(TEXT("three clicks, %d hits"), Dummy->Hits)); Check(Dummy->Health < 60.f && Dummy->Health > 30.f, FString::Printf(TEXT("the combo leaves %.0f of 100"), Dummy->Health)); Check(Assaults >= 1, TEXT("assault is reported")); Note(TEXT("distance_at_hit"), Dummy->LastDistance); Check(Dummy->LastDistance > 50.f && Dummy->LastDistance < 150.f, FString::Printf(TEXT("fist reach %.0f cm"), Dummy->LastDistance)); });
	Do([this, Put] { Go(FVector(0, -2500, 0), 0); Put(170, -2500); }); Wait(0.6f); Do([this] { Press("block"); }); Wait(0.3f); Do([this] { Check(Me()->IsBlocking(), TEXT("blocks")); FSunsetDamageEvent D; D.Amount = 20.f; D.Type = ESunsetDamage::Melee; D.Causer = Dummy; D.Location = Dummy->GetActorLocation(); const float T = Me()->TakeSunsetDamage(D); Check(T < 6.f, FString::Printf(TEXT("a blocked blow of 20 costs %.1f"), T)); }); Wait(0.5f);
	Do([this] { Press("attack"); }); Wait(1.3f); Do([this] { Check(Dummy->Hits == 1 && Dummy->Health < 70.f, FString::Printf(TEXT("heavy strike out of the guard leaves %.0f"), Dummy->Health)); Press("block", false); Dummy->Health = 5.f; }); Wait(0.4f); Do([this] { Me()->PlaceAt(Dummy->GetActorLocation() - FVector(120, 0, 96), 0); }); Wait(0.5f); Do([this] { Press("attack"); }); Wait(1.2f); Do([this] { Check(Dummy->IsDead() && Kills == 1, TEXT("the last blow is reported as a killing")); });
	Do([this] { Go(FVector(0, -3500, 0), 0); }); Wait(0.4f); Do([this] { Mark = Me()->GetActorLocation(); Press("attack"); }); Wait(1.4f); Do([this] { const double D = FVector::Dist2D(Mark, Me()->GetActorLocation()); Check(!Me()->IsAttacking() && D < 260., FString::Printf(TEXT("a blow into the air ends by itself, %.0f cm further on"), D)); Keys(FVector2D(0, 1)); }); Wait(0.8f); Do([this] { Check(Me()->GetVelocity().Size2D() > 300., TEXT("and he can run again")); Keys(FVector2D::ZeroVector); });
}

// ------------------------------------------------------------------ camera
void USunsetTest_PlayerCamera::Watch(float Dt)
{
	if (!bWatch) { Last = FVector::ZeroVector; return; } const FVector P = Me()->Camera->GetComponentLocation(), Rel = P - Me()->GetActorLocation(); ++Frames; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetTestCamera), false, Me());
	if (GetWorld()->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(7.f), Q)) ++Inside;
	if (!Last.IsZero()) MaxStep = FMath::Max(MaxStep, (Rel - Last).Size() / FMath::Max(Dt, 0.004f)); Last = Rel; MinReach = FMath::Min(MinReach, double(Me()->GetCameraBoom()->GetReach()));
}

void USunsetTest_PlayerCamera::Begin()
{
	// the wall runs along x at y 5950 to 6050, 4 m high
	Do([this] { Go(FVector(-2600, 5880, 0), 0); }); Wait(0.6f); Do([this] { bWatch = true; Keys(FVector2D(0, 1)); }); Wait(3.f);
	Do([this] { Check(Inside == 0 && Frames > 30, FString::Printf(TEXT("along the wall: %d of %d frames inside geometry"), Inside, Frames)); Note(TEXT("camera_fastest_cm_s"), MaxStep); });
	Do([this] { Keys(FVector2D(0, 1), FVector2D(-0.4, 0.05)); }); Wait(3.5f); Do([this] { Keys(FVector2D(0, 0), FVector2D(0.6, -0.2)); }); Wait(3.f); Do([this] { Keys(FVector2D(1, 0), FVector2D(-0.5, 0.35)); }); Wait(3.f);
	Do([this] { Keys(FVector2D::ZeroVector); Check(Inside == 0, FString::Printf(TEXT("turning next to the wall: %d of %d frames inside geometry"), Inside, Frames)); Check(MinReach < 0.9, FString::Printf(TEXT("the wall really pushed the camera: least reach %.2f"), MinReach)); bWatch = false; Inside = Frames = 0; MaxStep = 0.; });
	// a narrow corner
	Do([this] { Block(FVector(3300, 3000, 150), FVector(30, 400, 300)); Block(FVector(3500, 3185, 150), FVector(400, 30, 300)); Block(FVector(3420, 2900, 150), FVector(30, 60, 300)); Go(FVector(3370, 3110, 0), 0); }); Wait(0.5f); Do([this] { bWatch = true; Keys(FVector2D::ZeroVector, FVector2D(0.7, 0.1)); }); Wait(3.f); Do([this] { Keys(FVector2D::ZeroVector, FVector2D(-0.4, -0.3)); }); Wait(3.f);
	Do([this] { Check(Inside == 0, FString::Printf(TEXT("in a corner: %d of %d frames inside geometry"), Inside, Frames)); bWatch = false; Keys(FVector2D::ZeroVector); });
	// follows a runner when the mouse rests
	Do([this] { Go(FVector(-1500, -2500, 0), 0); }); Wait(0.5f); Do([this] { Keys(FVector2D(0.7, 0.7)); }); Wait(5.f); Do([this] { const double Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Hands()->GetControlRotation().Yaw, 0.)); Check(Off > 25., FString::Printf(TEXT("the camera turned %.0f degrees after the runner by itself"), Off)); Keys(FVector2D::ZeroVector); });
}

// ------------------------------------------------------------------ at speed
void USunsetTest_PlayerDrive::Watch(float)
{
	if (!bWatch || !Car) { R1 = R2 = FVector::ZeroVector; return; } const FVector P = Me()->Camera->GetComponentLocation(), R = Car->GetActorTransform().InverseTransformPosition(P), H = Car->GetExtent(); ++Frames;
	if (FMath::Abs(R.X) < H.X + 8. && FMath::Abs(R.Y) < H.Y + 8. && R.Z < H.Z * 2. + 8.) ++InCar; if (!R2.IsZero()) Jerk = FMath::Max(Jerk, (R - R1 * 2. + R2).Size()); R2 = R1; R1 = R; Top = FMath::Max(Top, double(Car->GetSpeedKmh())); MaxFov = FMath::Max(MaxFov, double(Hands()->PlayerCameraManager->GetFOVAngle())); Far = FMath::Max(Far, R.Size2D());
}

void USunsetTest_PlayerDrive::Begin()
{
	Do([this] { Go(FVector(-38000, -12000, 0), 0); Car = ASunsetVehicle::Spawn(GetWorld(), "strix", FTransform(FVector(-37500, -12000, 0))); Car->bPlayerOwned = true; }); Wait(1.f); Do([this] { Me()->EnterVehicle(Car, true); Kept[0] = Hands()->PlayerCameraManager->GetFOVAngle(); }); Wait(1.f); Do([this] { bWatch = true; Keys(FVector2D(0, 1)); }); Plan.Add([this](float T, float) { return Car->GetSpeedKmh() > 200.f || Car->GetActorLocation().X > 22000. || T > 22.f; });
	Do([this] { Check(Top > 150., FString::Printf(TEXT("the keys drive the car: %.0f km/h"), Top)); Check(Jerk < 9., FString::Printf(TEXT("the camera is steady up to there: %.1f cm largest frame to frame jolt"), Jerk)); Check(InCar == 0, FString::Printf(TEXT("never inside the car (%d of %d frames)"), InCar, Frames)); Check(MaxFov > Kept[0] + 5., FString::Printf(TEXT("the view opens from %.0f to %.0f degrees"), Kept[0], MaxFov)); Note(TEXT("camera_farthest_cm"), Far); Shot(TEXT("fast")); Jerk = 0.; });
	Do([this] { Keys(FVector2D(0, -1)); }); Plan.Add([this](float T, float) { return Car->GetSpeedKmh() < 75.f || T > 8.f; }); Do([this] { Keys(FVector2D(1, 0.6)); }); Wait(0.9f); Do([this] { Shot(TEXT("turn")); }); Wait(1.4f); Do([this] { HeldMove = FVector2D(0, 0.5); Press("look_back"); Jerk = 0.; }); Wait(0.3f); Do([this] { const double Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Hands()->PlayerCameraManager->GetCameraRotation().Yaw, Car->GetActorRotation().Yaw)); Check(Off > 130., FString::Printf(TEXT("Q looks back (%.0f degrees)"), Off)); Shot(TEXT("back")); Press("look_back", false); });
	Do([this] { Check(InCar == 0, TEXT("never inside the car in the turn")); bWatch = false; Keys(FVector2D::ZeroVector, FVector2D(0.8, 0)); }); Wait(0.7f); Do([this] { Keys(FVector2D(0, 0.4)); Kept[1] = float(FMath::Abs(FMath::FindDeltaAngleDegrees(Hands()->PlayerCameraManager->GetCameraRotation().Yaw, Car->GetActorRotation().Yaw))); }); Wait(3.8f); Do([this] { const double Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Hands()->PlayerCameraManager->GetCameraRotation().Yaw, Car->GetActorRotation().Yaw)); Check(Kept[1] > 60.f && Off < 20., FString::Printf(TEXT("the mouse looks around (%.0f degrees) and the view comes back (%.0f)"), Kept[1], Off)); });
	Do([this] { Keys(FVector2D(0, 1)); }); Plan.Add([this](float T, float) { return Car->GetSpeedKmh() > 60.f || T > 6.f; }); Do([this] { Kept[2] = Car->GetSpeedKmh(); HeldMove = FVector2D::ZeroVector; Press("enter"); }); Wait(0.15f); Do([this] { Check(Me()->IsTumbling() && !Me()->IsDriving(), FString::Printf(TEXT("jumps out at %.0f km/h"), Kept[2])); }); Until(9.f, TEXT("rolls and gets up"), [this] { return Me()->GetBody() == ESunsetBody::Foot; }); Do([this] { Check(!Me()->IsDead() && Me()->GetHealth01() < 0.99f, FString::Printf(TEXT("hurt but alive: %.2f"), Me()->GetHealth01())); Me()->Heal(100.f); });
	// run over
	Do([this] { const FVector P = Me()->GetFeet(); Me()->PlaceAt(P, 0); ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(FRotator(0, 0, 0), P + FVector(-1500, 0, 0)), ESunsetVehicleMode::Kinematic); Car = V; Mark = P; Kept[3] = 0.f; }); Plan.Add([this](float T, float) { Car->MoveKinematic(Mark + FVector(-1500. + T * 1100., 0, 0), FRotator::ZeroRotator, FVector(1100, 0, 0), 0.f, false); if (Me()->IsTumbling()) Kept[3] = 1.f; return T > 1.7f; });
	Do([this] { Check(Kept[3] == 1.f, TEXT("a car at 40 km/h throws him")); Check(Me()->GetHealth01() < 0.9f && !Me()->IsDead(), FString::Printf(TEXT("and leaves %.2f"), Me()->GetHealth01())); }); Until(9.f, TEXT("he gets up again"), [this] { return Me()->GetBody() == ESunsetBody::Foot; });
}

// ------------------------------------------------------------------ town
void USunsetTest_PlayerTown::Begin()
{
	bCity = true; const USunsetCity* City = USunsetCity::Get(this); const TCHAR* Places[] = { TEXT("cafe"), TEXT("hotel_flamenca"), TEXT("beach_south"), TEXT("calle_luna"), TEXT("marina") };
	for (int32 K = 0; K < 5; ++K) if (const FSunsetPoi* P = City->FindPoi(Places[K]))
	{
		const FVector Spot = P->Transform.GetLocation(); const float Yaw = float(P->Transform.Rotator().Yaw) + 90.f; const FString N = Places[K]; Do([this, Spot, Yaw] { Go(Spot, Yaw); }); Wait(2.5f);
		Do([this, Spot, N] { Check(FMath::Abs(Me()->GetFeet().Z - Spot.Z) < 60. && Me()->GetCharacterMovement()->IsMovingOnGround(), FString::Printf(TEXT("%s: stands at %.0f cm (plan %.0f)"), *N, Me()->GetFeet().Z, Spot.Z)); Mark = Me()->GetActorLocation(); Shot(N + TEXT("_stand")); Keys(FVector2D(0, 1)); }); Wait(1.8f);
		Do([this, N] { Check(FVector::Dist2D(Mark, Me()->GetActorLocation()) > 120., FString::Printf(TEXT("%s: runs %.0f cm"), *N, FVector::Dist2D(Mark, Me()->GetActorLocation()))); Shot(N + TEXT("_run")); Keys(FVector2D::ZeroVector); }); Wait(0.3f);
	}
	Do([this, City] { float D = 0.f; const FSunsetPoi* P = City->FindPoi("cafe"); const int32 L = City->NearestLane(P->Transform.GetLocation(), D); FVector Dir; const FVector Pos = City->Lanes[L].At(D, &Dir); Car = ASunsetVehicle::Spawn(GetWorld(), "strix", FTransform(Dir.Rotation(), Pos + FVector(0, 0, 10))); Car->bPlayerOwned = true; const FVector Side = Pos - Car->GetActorRightVector() * 330.; Go(Side, float(Dir.Rotation().Yaw) + 40.f); }); Wait(1.5f);
	Do([this] { Shot(TEXT("car_before")); Press("enter"); }); Wait(1.1f); Do([this] { Shot(TEXT("car_enter")); }); Until(7.f, TEXT("gets into a car on the street"), [this] { return Me()->IsDriving(); }); Wait(0.8f); Do([this] { Mark = Me()->GetActorLocation(); Keys(FVector2D(0, 0.7)); }); Wait(2.2f); Do([this] { Shot(TEXT("car_drive")); Check(FVector::Dist2D(Mark, Me()->GetActorLocation()) > 500., FString::Printf(TEXT("drives off, %.0f km/h"), Car->GetSpeedKmh())); Keys(FVector2D(0, -1)); });
	Plan.Add([this](float T, float) { return FMath::Abs(Car->GetSpeedKmh()) < 4.f || T > 5.f; }); Do([this] { Keys(FVector2D::ZeroVector); Press("enter"); }); Wait(0.9f); Do([this] { Shot(TEXT("car_exit")); }); Until(4.f, TEXT("gets out again"), [this] { return Me()->GetBody() == ESunsetBody::Foot; }); Wait(0.5f); Do([this] { Check(Me()->GetCharacterMovement()->IsMovingOnGround(), TEXT("stands on the street")); });
}

void USunsetTest_PlayerSea::Begin()
{
	const FSunsetPoi* P = USunsetCity::Get(this)->FindPoi("beach_south"); if (!P) { Check(false, TEXT("the beach is in the city data")); return; } const FVector Sand = P->Transform.GetLocation() + FVector(0, -1500, 0);
	Do([this, Sand] { Go(Sand, -90); }); Wait(1.5f); Do([this] { Mark = Me()->GetFeet(); Check(Me()->GetCharacterMovement()->IsMovingOnGround(), FString::Printf(TEXT("stands on the sand at %.0f cm"), Mark.Z)); HeldMove = FVector2D(0, 1); Press("sprint"); });
	Until(30.f, TEXT("runs into the sea and swims"), [this] { return Me()->IsSwimming(); }); Do([this] { Note(TEXT("sea_begins_to_be_deep_at_m"), (Mark.Y - Me()->GetActorLocation().Y) / 100.); Press("sprint", false); Keys(FVector2D(0, 1)); }); Wait(4.f);
	Do([this] { const double V = Me()->GetVelocity().Size2D(); Check(Me()->IsSwimming() && V > 90., FString::Printf(TEXT("swims on at %.0f cm/s, feet at %.0f cm, stamina %.2f"), V, Me()->GetFeet().Z, Me()->GetStamina01())); Shot(TEXT("swim")); }); Wait(0.3f); Do([this] { Keys(FVector2D(0, -1)); });
	Until(40.f, TEXT("comes back and stands on the ground"), [this] { return !Me()->IsSwimming() && Me()->GetCharacterMovement()->IsMovingOnGround(); }); Wait(0.6f); Do([this] { Shot(TEXT("wade")); }); Until(30.f, TEXT("walks out to the dry sand"), [this] { return Me()->GetFeet().Z > Mark.Z - 40. && Me()->GetVelocity().Size2D() > Feel::JogSpeed * 0.9; }); Do([this] { Check(Me()->GetHealth01() > 0.99f, TEXT("unhurt")); Keys(FVector2D::ZeroVector); });
}

// ------------------------------------------------------------------ cost
void USunsetTest_PlayerAnimCost::Watch(float Dt)
{
	Sum += Dt; ++N; if (bWalk) for (int32 I = 0; I < Crowd.Num(); ++I) if (Crowd[I]) Crowd[I]->AddMovementInput(FVector(I % 2 ? 1 : -1, 0, 0), 1.f, true);
}
void USunsetTest_PlayerAnimCost::Begin()
{
	const auto Clock = [this](int32 K) { Do([this, K] { Sum = 0.; N = 0; Kept[4 + K] = 0.f; SunsetAnimCost::Evaluate() = 0; SunsetAnimCost::Update() = 0; }); Wait(3.f); Do([this, K] { Kept[K] = float(Sum / FMath::Max(1, N) * 1000.); const double Per = FPlatformTime::GetSecondsPerCycle64() * 1e6 / FMath::Max(1, N) / 61.; Note(FString::Printf(TEXT("us_per_person_%d"), K), FString::Printf(TEXT("evaluate %.1f (worker threads), update %.1f (game thread)"), double(SunsetAnimCost::Evaluate().load()) * Per, double(SunsetAnimCost::Update().load()) * Per)); }); };
	Wait(1.f); Clock(0); Do([this] { FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; for (int32 I = 0; I < 60; ++I) { ASunsetTestDummy* D = GetWorld()->SpawnActor<ASunsetTestDummy>(FVector(-2000 + (I % 10) * 300, -9000 - (I / 10) * 300, 96), FRotator::ZeroRotator, S); D->GetCharacterMovement()->MaxWalkSpeed = 140.f; D->GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision); Crowd.Add(D); } bWalk = true; }); Wait(1.f); Clock(1);
	Do([this] { for (ASunsetTestDummy* D : Crowd) if (USunsetAnimInstance* A = Cast<USunsetAnimInstance>(D->GetMesh()->GetAnimInstance())) A->bFeet = false; }); Wait(0.3f); Clock(2); Do([this] { for (ASunsetTestDummy* D : Crowd) D->GetMesh()->SetComponentTickEnabled(false); }); Wait(0.3f); Clock(3);
	Do([this] { Note(TEXT("frame_ms_empty"), Kept[0]); Note(TEXT("frame_ms_60_walkers"), Kept[1]); Note(TEXT("frame_ms_60_walkers_simple_feet"), Kept[2]); Note(TEXT("frame_ms_60_walkers_no_animation"), Kept[3]); Check(Kept[1] - Kept[3] < 4.f, FString::Printf(TEXT("60 animated people cost %.2f ms a frame, %.2f without foot planting"), Kept[1] - Kept[3], Kept[2] - Kept[3])); });
}

// ------------------------------------------------------------------ pictures
void USunsetTest_PlayerPictures::Watch(float)
{
	if (!Cam || !bSide) return; const FVector C = Me()->GetViewCenter(); const FRotator Yaw(0, Me()->IsDriving() ? Me()->GetVehicle()->GetActorRotation().Yaw : Me()->GetActorRotation().Yaw, 0); const FVector P = C + Yaw.RotateVector(Offset); Cam->SetActorLocationAndRotation(P, (C - FVector(0, 0, 8) - P).Rotation());
}
void USunsetTest_PlayerPictures::Photo(const TCHAR* Name, float After, const FVector& From, bool bGame)
{
	Do([this, From, bGame] { Offset = From; bSide = !bGame; Hands()->SetViewTarget(bGame ? static_cast<AActor*>(Me()) : Cam.Get()); }); Wait(After); const FString N = Name; Do([this, N] { Shot(N); }); Wait(0.12f);
}

void USunsetTest_PlayerPictures::Begin()
{
	const FVector Side(0, 340, 20), Front(330, 130, 30), Back(-300, 160, 60); const FVector Spot(-1500, -2500, 0);
	Do([this, Spot] { Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->SetFieldOfView(60.f); Cam->GetCameraComponent()->bConstrainAspectRatio = false; Go(Spot, 0); });
	Photo(TEXT("01_idle_front"), 1.5f, Front); Photo(TEXT("02_idle_game"), 0.6f, Side, true);
	Do([this] { Press("walk"); }); Wait(0.1f); Do([this] { Keys(FVector2D(0, 1)); }); Photo(TEXT("03_walk"), 1.2f, Side); Photo(TEXT("03b_walk"), 0.2f, Side); Do([this] { Press("walk"); });
	Photo(TEXT("04_jog"), 1.2f, Side); Photo(TEXT("04b_jog"), 0.1f, Side); Photo(TEXT("04c_jog_front"), 0.2f, Front); Photo(TEXT("05_jog_game"), 0.5f, Side, true); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); }); Photo(TEXT("06_sprint"), 1.0f, Side); Photo(TEXT("06b_sprint"), 0.1f, Side); Photo(TEXT("07_sprint_game"), 0.5f, Side, true);
	Do([this] { HeldMove = FVector2D::ZeroVector; Press("sprint", false); Hands()->SetViewTarget(Cam); }); Photo(TEXT("08_stopping"), 0.12f, Side); Photo(TEXT("08b_stopped"), 0.9f, Side);
	Do([this, Spot] { Go(Spot, 0); Press("crouch"); }); Photo(TEXT("09_crouch"), 0.9f, Side); Do([this] { Keys(FVector2D(0, 1)); }); Photo(TEXT("10_crouch_walk"), 0.9f, Side); Do([this] { Keys(FVector2D::ZeroVector); Press("crouch"); }); Wait(0.4f);
	Do([this] { Keys(FVector2D(0, 1)); }); Wait(0.6f); Do([this] { Press("jump"); }); Photo(TEXT("11_jump_up"), 0.16f, Side); Photo(TEXT("12_jump_fall"), 0.22f, Side); Photo(TEXT("13_land"), 0.06f, Side); Do([this] { Keys(FVector2D::ZeroVector); }); Wait(0.3f);
	for (int32 K = 0; K < 3; ++K) { Do([this, K] { Things.Add(Block(FVector(600, -3000 - K * 400, 45), FVector(30, 300, 90))); Go(FVector(150, -3000 - K * 400, 0), 0); }); Wait(0.4f); Do([this] { HeldMove = FVector2D(0, 1); Press("sprint"); }); Plan.Add([this](float T, float) { return Me()->GetBody() == ESunsetBody::Climb || T > 2.f; }); Photo(*FString::Printf(TEXT("14_vault_%d"), K), 0.1f + 0.2f * K, FVector(60, 330, 50)); Do([this] { HeldMove = FVector2D::ZeroVector; Press("sprint", false); }); Wait(0.3f); }
	for (int32 K = 0; K < 3; ++K) { Do([this] { Go(FVector(440, 600, 0), 0); }); Wait(0.4f); Do([this] { Keys(FVector2D(0, 1)); Press("jump"); }); Plan.Add([this](float T, float) { return Me()->GetBody() == ESunsetBody::Climb || T > 1.f; }); Photo(*FString::Printf(TEXT("15_climb_%d"), K), 0.2f + 0.38f * K, FVector(-120, 330, 70)); Do([this] { Keys(FVector2D::ZeroVector); }); Wait(1.2f); }
	Do([this, Spot] { Go(Spot, 0); FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; Things.Add(GetWorld()->SpawnActor<ASunsetTestDummy>(Spot + FVector(170, 0, 96), FRotator(0, 180, 0), S)); }); Wait(0.6f);
	Do([this] { Press("attack"); }); Photo(TEXT("16_punch1"), 0.24f, FVector(60, 340, 30)); Do([this] { Press("attack"); }); Photo(TEXT("17_punch2"), 0.36f, FVector(60, 340, 30)); Do([this] { Press("attack"); }); Photo(TEXT("18_punch3"), 0.42f, FVector(60, 340, 30)); Wait(1.f); Do([this] { Press("block"); }); Photo(TEXT("19_block"), 0.5f, FVector(260, 200, 30)); Photo(TEXT("19b_block_game"), 0.3f, Side, true); Do([this] { Press("block", false); }); Wait(0.3f);
	Do([this, Spot] { Go(Spot + FVector(0, 900, 0), 0); Me()->SetArrested(true); }); Photo(TEXT("20_hands_up"), 1.f, Front); Do([this] { Me()->SetArrested(false); }); Wait(0.3f);
	Do([this] { Me()->Tumble(FVector(500, 80, 200)); }); Photo(TEXT("21_ragdoll"), 0.7f, FVector(0, 380, 80)); Plan.Add([this](float T, float) { return Me()->GetBody() == ESunsetBody::GetUp || T > 6.f; }); Photo(TEXT("22_getup_a"), 0.35f, FVector(0, 340, 60)); Photo(TEXT("22_getup_b"), 0.35f, FVector(0, 340, 60)); Photo(TEXT("22_getup_c"), 0.3f, FVector(0, 340, 60)); Wait(0.8f);
	Do([this, Spot] { const FVector P = Spot + FVector(0, -1500, 0); ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(P)); V->bPlayerOwned = true; Things.Add(V); Go(P + FVector(-80, -330, 0), 60); }); Wait(0.5f); Do([this] { Press("enter"); }); Plan.Add([this](float T, float) { return Me()->GetBody() == ESunsetBody::GetIn || T > 5.f; }); Photo(TEXT("23_enter_a"), 0.4f, FVector(-60, -380, 60)); Photo(TEXT("23_enter_b"), 0.35f, FVector(60, -380, 60)); Photo(TEXT("23_enter_c"), 0.1f, FVector(300, -300, 60)); Plan.Add([this](float T, float) { return Me()->IsDriving() || T > 5.f; });
	Photo(TEXT("24_drive_side"), 0.9f, FVector(30, -260, 40)); Photo(TEXT("24b_drive_front"), 0.2f, FVector(230, -150, 60)); Do([this] { Keys(FVector2D(1, 0)); }); Photo(TEXT("24c_drive_steer"), 0.6f, FVector(-90, 60, 90)); Photo(TEXT("25_drive_game"), 1.2f, Side, true); Do([this] { Keys(FVector2D::ZeroVector); Press("camera"); }); Photo(TEXT("26_drive_far"), 1.2f, Side, true); Do([this] { Press("enter"); }); Photo(TEXT("27_exit"), 0.4f, FVector(60, -380, 60)); Wait(1.f);
}
