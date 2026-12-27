#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Core/SunsetInterfaces.h"
#include "QA/SunsetTest.h"
#include "PlayerTests.generated.h"

class ASunsetCharacter;
class ASunsetPlayerController;
class ASunsetVehicle;

/** A person to hit: stands, takes damage, falls over. */
UCLASS(NotPlaceable)
class ASunsetTestDummy : public ACharacter, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetTestDummy();
	virtual void BeginPlay() override;
	virtual float TakeSunsetDamage(const FSunsetDamageEvent& E) override;
	virtual bool IsDead() const override { return Health <= 0.f; }
	float Health = 100.f; int32 Hits = 0; float LastDistance = 0.f;
};

/** Plays a list of steps one after another; each runs until it returns true. */
UCLASS(Abstract)
class USunsetPlayerTest : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Step(float Dt, float Time) override;
	virtual float TimeLimit() const override { return 120.f; }
protected:
	TArray<TFunction<bool(float /*T*/, float /*Dt*/)>> Plan;
	bool bCity = false; int32 At = 0; float StepTime = 0.f, Kept[8] = {}; FVector Mark = FVector::ZeroVector; mutable FVector2D HeldMove = FVector2D::ZeroVector;
	ASunsetCharacter* Me() const;
	ASunsetPlayerController* Hands() const;
	void Keys(const FVector2D& Move, const FVector2D& Look = FVector2D::ZeroVector) const;
	void Press(FName Action, bool bDown = true) const;
	/** Adds a step that only waits (keys stay as they are). */
	void Wait(float Seconds);
	void Do(TFunction<void()> What);
	void Until(float Limit, const FString& What, TFunction<bool()> Done);
	void Go(const FVector& Ground, float Yaw);
	AActor* Block(const FVector& Center, const FVector& Size, float Yaw = 0.f) const;
	virtual void Watch(float Dt) {}
};

UCLASS() class USunsetTest_PlayerWalk : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; double Slide[2] = {}, Way = 0.; int32 SlideN = 0; bool bWatch = false; double Hop = 0., LastHead = 0.; };
UCLASS() class USunsetTest_PlayerClimb : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; };
UCLASS() class USunsetTest_PlayerCar : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; UPROPERTY() TObjectPtr<ASunsetVehicle> Car; UPROPERTY() TArray<TObjectPtr<AActor>> Things; int32 Thefts = 0, Entered = 0, Left = 0; };
UCLASS() class USunsetTest_PlayerDeath : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; int32 Died = 0, Back = 0; };
UCLASS() class USunsetTest_PlayerSwim : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; };
UCLASS() class USunsetTest_PlayerFight : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; UPROPERTY() TObjectPtr<ASunsetTestDummy> Dummy; int32 Assaults = 0, Kills = 0; };
UCLASS() class USunsetTest_PlayerCamera : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; int32 Inside = 0, Frames = 0; double MaxStep = 0., MinReach = 1.; FVector Last = FVector::ZeroVector; bool bWatch = false; };
/** Camera and body at speed: a fast straight, a hard turn, a jump out, and being hit by a car. */
UCLASS() class USunsetTest_PlayerDrive : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; virtual float TimeLimit() const override { return 150.f; } UPROPERTY() TObjectPtr<ASunsetVehicle> Car; bool bWatch = false; int32 Frames = 0, InCar = 0; double Jerk = 0., Top = 0., MaxFov = 0., Far = 0.; FVector R1 = FVector::ZeroVector, R2 = FVector::ZeroVector; };
/** The player in the real town: runs and drives there, checks that nothing falls through or sticks. Run with "shot" on /Game/Maps/SantaVela or Greybox. */
UCLASS() class USunsetTest_PlayerTown : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual float TimeLimit() const override { return 150.f; } UPROPERTY() TObjectPtr<ASunsetVehicle> Car; };
/** Into the real sea at the south beach, a swim, and back to the sand. Only on /Game/Maps/SantaVela. */
UCLASS() class USunsetTest_PlayerSea : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual float TimeLimit() const override { return 150.f; } };
/** What the anim instance costs for a crowd: 60 walkers. Run without a frame limit. */
UCLASS() class USunsetTest_PlayerAnimCost : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; UPROPERTY() TArray<TObjectPtr<ASunsetTestDummy>> Crowd; double Sum = 0.; int32 N = 0; bool bWalk = false; };
/** Pictures of every pose, from the side and from the game camera. Run with "shot". */
UCLASS() class USunsetTest_PlayerPictures : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; void Photo(const TCHAR* Name, float After, const FVector& From = FVector(0, 340, 20), bool bGameCamera = false); UPROPERTY() TObjectPtr<class ACameraActor> Cam; FVector Offset = FVector(0, 340, 20); bool bSide = false; UPROPERTY() TArray<TObjectPtr<AActor>> Things; };
