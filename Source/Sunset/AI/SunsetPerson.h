#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "AI/SunsetPersonAnim.h"
#include "Core/SunsetInterfaces.h"
#include "SunsetPerson.generated.h"

class ASunsetVehicle;
class UCapsuleComponent;
class USkeletalMeshComponent;
class USunsetCrowd;

UENUM()
enum class ESunsetPersonState : uint8
{
	Walk,		// along the walking network
	Wait,		// at the kerb
	Stand,		// at a place: talking, phone, leaning, queueing, watching
	Sit,
	Flee, Cower, Film, Stumble, Dodge, Fight,
	Ragdoll, GetUp, Dead,
	InCar, ToCar, CarClip,	// sitting; walking to the door; getting in or out with the drawn animation
	Go			// over free ground to a point, then what comes next
};

/** Who this is: one entry of Content/Data/people.json. */
struct FSunsetLook
{
	FName Id;
	FString Mesh;
	TArray<FName> Tags;				// male, female, police, player, named, beach, ...
	float Scale = 1.f;
	TMap<FName, TArray<FLinearColor>> Tints;	// material colour parameter -> colours to choose from
	bool Has(FName Tag) const { return Tags.Contains(Tag); }
};

/** A pedestrian or a mission person. Cheap: no tick of its own (USunsetCrowd moves everybody), no CharacterMovement. */
UCLASS()
class SUNSET_API ASunsetPerson : public APawn, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetPerson();

	// --- for missions, shops and police. A scripted person never flees, never despawns and does only what he is told.
	/** "any", "male", "female", "police", or an id of people.json. */
	void SetLook(FName Look, int32 Seed = 0);
	FName GetLook() const { return Look; }
	/** Walks (or runs) there, along the pavements if it is far. Yaw: where to look on arrival, NAN for any. */
	void WalkTo(const FVector& Ground, bool bRun = false, float ArriveYaw = NAN);
	bool HasArrived() const { return State != ESunsetPersonState::Go; }
	void StopWalking();
	/** Ground: point on the floor under the hips, looking forward. Kind: bench, beach_chair, cafe, chair. */
	void SitAt(const FTransform& Ground, FName Kind = TEXT("bench"));
	/** Name of our own animation (A_<Name>) or an animation of the mannequin set; poses made in code stand in for missing ones. */
	void PlayAnim(FName Name, bool bLoop = false, float Blend = 0.25f);
	void StopAnim(float Blend = 0.25f);
	/** Walks to the door and gets in; bInstant: sits there at once. Seat 0 becomes the driver. */
	void EnterVehicle(ASunsetVehicle* Vehicle, int32 Seat, bool bInstant = false);
	/** At once, or (bSmooth, driver's seat) with the drawn animation; Done runs when he stands beside the car. */
	void LeaveVehicle(bool bSmooth = false, TFunction<void()> Done = nullptr);
	ASunsetVehicle* GetVehicle() const { return Vehicle.Get(); }
	/** Turns to somebody and talks with him; null ends it. */
	void SetTalkingTo(AActor* Other);
	void SetHandsUp(bool bOn);
	/** Scripted: held by a mission or the police. False: joins the crowd and lives his own life. */
	void SetScripted(bool bOn) { bScripted = bOn; }
	bool IsScripted() const { return bScripted; }
	/** Sends an unscripted person back to the pavements. */
	void JoinCrowd() { RejoinNet(); }
	/** One line for logs and tests. */
	FString Describe() const;

	ESunsetPersonState GetState() const { return State; }
	bool IsMale() const { return bMale; }
	bool IsAlarmed() const { return State == ESunsetPersonState::Flee || State == ESunsetPersonState::Cower || State == ESunsetPersonState::Film || State == ESunsetPersonState::Fight || State == ESunsetPersonState::Dodge; }
	float GetSpeed() const { return Speed; }
	FVector GetFeet() const { return Feet; }
	float GetHealth() const { return Health; }

	/** Falls like a doll. Push: velocity in cm/s. */
	void Knock(const FVector& Push, bool bKill);

	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) override;
	virtual bool IsDead() const override { return State == ESunsetPersonState::Dead || Health <= 0; }
	virtual bool IsPolice() const override { return bPolice; }
	virtual FVector GetVelocity() const override { return Velocity; }

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Phone;

private:
	friend class USunsetCrowd;
	void Think(float Dt, int32 Tier, bool bNear = true);
	void ThinkWalk(float Dt, int32 Tier, bool bPanic);
	void ThinkGo(float Dt, int32 Tier);
	void ThinkFight(float Dt, int32 Tier);
	void ThinkBody(float Dt);
	/** One step towards a point with avoidance; the only place that moves a walking person. */
	void MoveTo(const FVector& Goal, float WantSpeed, float Dt, int32 Tier, const FVector* Face = nullptr);
	void Place(bool bTeleport = false);
	void SetState(ESunsetPersonState S, float Time = 0.f);
	/** Puts him on a walking edge at Along cm from its A end. */
	void JoinNet(int32 Edge, bool bForward, float Along);
	void RejoinNet();						// from wherever he stands
	void RunFrom(AActor* From, const FVector& At, float Time);
	void PickNext(const FVector* AwayFrom);
	bool MayCross(int32 Edge, bool bForward);
	void SetPose(ESunsetPose P);
	void SetTier(int32 Tier, bool bNear);
	void Bump(const FVector& Push, bool bHard);
	void AttachToSeat();
	void PulledOut();
	void ThinkCar(float Dt);
	void SetGait(bool bPanic);
	void ShowPhone(bool bOn);
	FVector HipOffset(ESunsetPose P) const;
	USunsetPersonAnim* Anim() const { return Cast<USunsetPersonAnim>(Mesh->GetAnimInstance()); }

	TWeakObjectPtr<USunsetCrowd> Crowd;
	ESunsetPersonState State = ESunsetPersonState::Stand;
	float StateLeft = 0.f, StateAge = 0.f;
	FName Look;
	bool bMale = true, bPolice = false, bScripted = false, bPooled = false, bRider = false, bLeft = false;
	float Brave = 0.5f, Pref = 0.5f, WalkSpeed = 140.f, RunSpeed = 460.f, Scale = 1.f;
	float Health = 100.f;
	// place and motion
	FVector Feet = FVector::ZeroVector, Velocity = FVector::ZeroVector;
	float Yaw = 0.f, Speed = 0.f, GroundZ = 0.f, GroundIn = 0.f, ProbeIn = 0.f, Avoid = 0.f, AvoidLeft = 0.f, WallSide = 0.f;
	// on the network
	int32 Edge = INDEX_NONE, NextEdge = INDEX_NONE;
	bool bForward = true, bNextForward = true;
	float SwitchAt = 0.f, Lat = 0.f, WaitTime = 0.f, Along = 0.f;
	// over free ground
	TArray<FVector> Way; float WayYaw = NAN; bool bWayRun = false; TFunction<void()> Then;
	// reactions
	TWeakObjectPtr<AActor> Threat; FVector ThreatAt = FVector::ZeroVector; int32 HitsTaken = 0; float NextBlow = 0.f, BlowIn = -1.f, HurtLeft = 0.f;
	TWeakObjectPtr<AActor> Friend;
	TWeakObjectPtr<ASunsetVehicle> Vehicle; int32 Seat = 0;
	int32 Post = INDEX_NONE, LastTier = -1; bool bWasNear = false; float UnseenFor = 0.f, TalkIn = 0.f, FreezeIn = -1.f, Owed = 0.f, ScareIn = -1.f, DodgeIn = 0.f, ClipTime = 0.f, StepRoom = 0.f; bool bClipIn = false, bGetUpBack = false;
	FTransform Home = FTransform::Identity;		// the place he belongs to: seat, spot in a group
	FName Kind;
	FRandomStream Rng; int32 Look0 = 0; bool bWalkPhone = false;		// which animation variants are his; walks with the phone in the hand
};
