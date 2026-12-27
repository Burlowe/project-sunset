#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Core/SunsetInterfaces.h"
#include "SunsetCharacter.generated.h"

class ASunsetVehicle;
class UCameraComponent;
class USpringArmComponent;
class USunsetAnimInstance;
class USunsetCameraBoom;
class USunsetMovement;

/** What the body is busy with. Only Foot listens to the movement keys, only Drive steers a car. */
enum class ESunsetBody : uint8 { Foot, Climb, ToCar, GetIn, Drive, GetOut, Tumble, GetUp };

/** Something in front of the player that he can get over or onto. */
struct FSunsetObstacle
{
	float Height = 0.f;							// above the feet
	FVector Edge = FVector::ZeroVector;			// the near top edge
	FVector Normal = FVector::ZeroVector;		// of the wall, towards the player
	FVector Landing = FVector::ZeroVector;		// feet, after it
	float Depth = 200.f;						// how thick it is, if known
	bool bOver = false;							// thin enough to vault; otherwise he ends up on top
};

/** The player's body. Stays the possessed pawn's owner even while driving. Owner: Player folder. */
UCLASS()
class SUNSET_API ASunsetCharacter : public ACharacter, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetCharacter(const FObjectInitializer& Init);
	/** The player's character, on foot or in a car. */
	static ASunsetCharacter* Get(const UObject* WorldContext);

	// --- cars
	/** Walks to the door and gets in; bInstant skips the walk and the door. The controller keeps possessing this character; input goes to the car. */
	virtual bool EnterVehicle(ASunsetVehicle* Vehicle, bool bInstant = false);
	virtual void ExitVehicle(bool bInstant = false);
	ASunsetVehicle* GetVehicle() const { return Vehicle.Get(); }
	bool IsDriving() const { return Vehicle.IsValid(); }

	// --- state
	float GetHealth01() const { return Health / 100.f; }
	float GetStamina01() const { return Stamina; }
	virtual void Heal(float Amount);
	virtual void Revive();
	virtual void Die();
	/** Puts the player on the ground at that place, on foot, camera behind him. */
	virtual void PlaceAt(const FVector& Ground, float Yaw);
	/** The police caught him: hands up, no control. */
	virtual void SetArrested(bool bOn);
	bool IsArrested() const { return bArrested; }
	virtual void SetOutfit(FName Outfit);
	FName GetOutfit() const { return CurrentOutfit; }

	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) override;
	virtual bool IsDead() const override { return bDead; }

	/** What the interact key would use right now; the HUD shows its text. */
	UPROPERTY() TWeakObjectPtr<AActor> Focus;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Boom;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;

	// --- from the controller
	/** X right, Y forward, -1..1. */
	void InputMove(const FVector2D& Move) { Stick = Move.GetClampedToMaxSize(1.); }
	void InputLook(const FVector2D& Degrees);
	void InputAction(FName Action, bool bDown);
	void ClearInput();
	/** Called once a frame after the keys were read and before the body moves. */
	void ApplyInput(float Dt);

	// --- for the camera, the HUD and tests
	ESunsetBody GetBody() const { return Body; }
	bool IsSprinting() const { return bSprinting; }
	bool IsLow() const { return bIsCrouched; }
	bool IsBlocking() const { return bBlocking; }
	bool IsAttacking() const { return Attack.Id != 0; }
	bool IsFighting() const { return bBlocking || FightTime > 0.f; }
	/** He fights and somebody stands before him who still can: no moment for hints about cars and doors. */
	bool HasOpponent() const { return bOpponent; }
	bool IsSwimming() const { return bSwimming; }
	/** Tests can put the sea anywhere: world height of the water surface. */
	TOptional<float> TestSea;
	bool IsTumbling() const { return Body == ESunsetBody::Tumble || bDead; }
	bool CanCameraFollow() const { return Body == ESunsetBody::Foot && !IsFighting(); }
	/** The point the camera keeps in view: the capsule's middle as if standing, or the hips of a ragdoll. */
	FVector GetViewCenter() const;
	FVector GetFeet() const;
	USunsetAnimInstance* GetAnim() const;
	USunsetCameraBoom* GetCameraBoom() const;
	USunsetMovement* GetMove() const;
	/** The camera is about to sit inside the head: hide the body from this view only. */
	void SetTooClose(bool bClose);
	bool FindObstacle(FSunsetObstacle& Out, float Reach) const;
	/** How often the game had to free him from a gap between props, for tests. */
	int32 TimesFreed = 0;
	/** The car F would take now. */
	ASunsetVehicle* FindCar() const;
	/** Throws the body as a ragdoll; he gets up by himself unless dead. */
	void Tumble(const FVector& Velocity, float Seconds = 1.1f);

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void Landed(const FHitResult& Hit) override;
	virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;

protected:
	TWeakObjectPtr<ASunsetVehicle> Vehicle;
	float Health = 100.f, Stamina = 1.f;
	bool bDead = false, bArrested = false;
	FName CurrentOutfit;

private:
	// input
	FVector2D Stick = FVector2D::ZeroVector;
	bool bSprintKey = false, bWalk = false, bCrouchKey = false, bBlockKey = false, bHandbrake = false, bSprinting = false, bBlocking = false, bTired = false;
	float JumpBuffer = 0.f, SteerShown = 0.f;
	FVector WishDirection() const;

	// body
	ESunsetBody Body = ESunsetBody::Foot;
	float BodyTime = 0.f, HurtAgo = 100.f, HitByCarAgo = 10.f, AirTop = 0.f, FocusTimer = 0.f, StepAgo = 1.f, WalkedCm = 0.f, DrivenCm = 0.f;
	bool bWasFalling = false; FVector SafeGround = FVector::ZeroVector; float SafeTimer = 0.f;
	void SetBody(ESunsetBody New) { Body = New; BodyTime = 0.f; }
	void TickHealth(float Dt);
	void TickFocus();
	void TickWater(float Dt);
	float WaterDepth = 0.f;
	bool bWade() const;
	bool bSwimming = false, bSea = false; float SeaTop = 0.f, SwimKeep = 150.f, IdleSeconds = 0.f; int32 Fidget = 0;
	void SwimInput(float Dt);
	void SetSwimming(bool bOn);
	// wedged between two things: free places of the last steps, how long and in how many directions he has tried to get away
	TArray<FVector> Trail; FVector WedgedAt = FVector::ZeroVector; float WedgedFor = 0.f, HangFor = 0.f; uint32 WedgedWays = 0;
	FVector PocketAt = FVector::ZeroVector; float PocketFor = 0.f; uint32 PocketWays = 0;	// the same for a pocket of a metre or two that he cannot leave
	void TickWedged(float Dt);
	/** True if steps, drops and climbs lead nowhere further away than that. */
	bool IsClosedIn(double Reach) const;
	bool bToldFire = false; float SunkFor = 0.f;
	void TickCarsAround();
	void OnFoot(int32 Foot, const FVector& Where, float Speed);
	FName SurfaceAt(const FVector& Where) const;
	void SetSolid(bool bSolid);
	void LoadLook(FName Id);
	void OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh);

	// over and onto things
	struct FClimb { FSunsetObstacle O; FVector Start = FVector::ZeroVector, Exit = FVector::ZeroVector; float Time = 0.7f, Speed = 0.f; int32 Anim = 0; bool bHigh = false, bLow = false; const class UAnimSequence* Seq = nullptr; float From = 0.f, Rate = 1.f, EdgeAt = 0.f, ClipHeight = 90.f; bool bMirror = false; } Climb;
	void StartClimb(const FSunsetObstacle& O);
	void TickClimb(float Dt);
	void TickClimbClip(float Dt);
	void FinishClimb();

	// ragdoll
	float TumbleFor = 1.f, StillTime = 0.f; int32 GetUpAnim = 0; FVector RagdollAt = FVector::ZeroVector;
	void TickTumble(float Dt);
	void StartGetUp();
	void EndRagdoll();

	// cars
	struct FRide { TWeakObjectPtr<ASunsetVehicle> Car; int32 Seat = 0; FTransform From = FTransform::Identity; TArray<FVector> Path; int32 Anim = 0; float Stuck = 0.f, DoorOpen = 0.f; bool bTheft = false, bPulled = false, bRoof = false, bDoorSound = false, bLetGo = false; FVector Out = FVector::ZeroVector; float OutYaw = 0.f; FVector Wheel = FVector::ZeroVector; bool bWheel = false; const class UAnimSequence* Seq = nullptr; float Clip = 0.f, Held = 0.f, Floor = 0.f; } Ride;
	bool PickDoor(ASunsetVehicle& Car, int32& OutSeat, FTransform& OutStand) const;
	bool FindExit(ASunsetVehicle& Car, int32& OutSeat, FVector& OutFeet, float& OutYaw) const;
	bool FitsAt(const FVector& Feet, const AActor* Ignore = nullptr) const;
	void TickToCar(float Dt);
	/** Where to stand for that door: the start of the enter clip if there is one, else the car's own door point. */
	bool DoorSpot(const ASunsetVehicle& Car, int32 Seat, FTransform& Out) const;
	void StartGetIn();
	void TickInClip(ASunsetVehicle& Car, float Dt);
	void TickOutClip(ASunsetVehicle& Car, float Dt);
	void PullDriverOut(ASunsetVehicle& Car);
	void StepOut();
	void TickGetIn(float Dt);
	void TakeSeat();
	void TickDrive(float Dt);
	void TickGetOut(float Dt);
	void LeaveSeat();
	void SitPose(ASunsetVehicle& Car, int32 Seat, float Alpha, bool bHands);
	void CancelRide();
	void TickDoorBehind(float Dt);
	TWeakObjectPtr<ASunsetVehicle> ClosingCar; int32 ClosingSeat = 0; float ClosingDoor = 0.f;
	void ReportTheft();

	// fighting
	struct FAttack { int32 Id = 0, Step = 0; float Time = 0.f, Strike = 0.35f, Length = 1.f, Gap = 90.f, Scale = 1.f, Glide = 0.f; bool bHeavy = false, bLanded = false, bQueued = false, bQueuedHeavy = false; TWeakObjectPtr<AActor> Target; TArray<TWeakObjectPtr<AActor>> Done; } Attack;
	int32 Guard = 0; bool bOpponent = false;
	float FightTime = 0.f, StaggerTime = 0.f, StopTime = 0.f; TWeakObjectPtr<AActor> Stopped;
	void StartAttack(bool bHeavy);
	void TickAttack(float Dt);
	void EndAttack();
	void Strike();
	AActor* FindTarget(const FVector& Toward) const;
	void HitStop(AActor* Other, float Seconds);
};
