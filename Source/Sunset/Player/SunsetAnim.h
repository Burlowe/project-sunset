#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "BonePose.h"
#include "Subsystems/WorldSubsystem.h"
#include <atomic>
#include "SunsetAnim.generated.h"

class UAnimSequence;

/** An animation plus what was measured from its feet: real ground speed and when each foot is down. */
struct FSunsetClip
{
	const UAnimSequence* Seq = nullptr;		// kept alive by the library
	float Length = 1.f;
	float Speed = 0.f;						// cm/s the feet cover at play rate 1
	float Cycles = 1.f;						// left foot strikes in the whole clip
	float Strike[2] = { 0.f, 0.5f };		// in cycles, when the left and the right foot land
	float Stance = 0.5f;					// share of a cycle a foot stays down
	bool bAdditive = false;
	bool IsValid() const { return Seq != nullptr; }
	float Stride() const { return Speed * Length / FMath::Max(1.f, Cycles); }
	/** Clip time for a running count of cycles that is 0 when the left foot lands. */
	float TimeAt(double Phase) const { const double U = (Phase + Strike[0]) / Cycles; return float(U - FMath::FloorToDouble(U)) * Length; }
};

/** A blow, measured from the hands and feet of the clip. Times in clip seconds. */
struct FSunsetStrike { float Start = 0.f, Time = 0.35f, Length = 1.f, Travel = 0.f, Reach = 80.f; int32 Limb = 1; };	// Travel: root cm from Start to Time; Limb: 0 left hand, 1 right hand, 2 left foot, 3 right foot

struct FSunsetGaits
{
	FSunsetClip Idle, Walk[8], Jog[8];		// 8 directions, 45 degrees apart, clockwise from forward
	FSunsetClip Sprint, CrouchIdle, CrouchWalk, Jump, Fall, Land, Drive, SteerL, SteerR, SwimIdle, SwimFwd;
};

/** Finds animations by short name ("HandsUp", "Attack_1"): our own A_<Name> first, then the best mannequin clip. One per world. */
UCLASS()
class SUNSET_API USunsetAnimLibrary : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetAnimLibrary* Get(const UObject* WorldContext);
	/** Null if neither our own animation nor a stand-in exists (logged once). */
	UAnimSequence* Find(FName Name);
	const FSunsetClip& Clip(FName Name);
	const FSunsetGaits& Gaits();
	const FSunsetStrike& Strike(FName Name);
	/** Where the clip's root is at that time, in actor space (X forward, Y right), relative to its first frame. */
	static FTransform RootAt(const UAnimSequence* Seq, float Time, bool bMirror = false);
	static float CurveAt(const UAnimSequence* Seq, FName Curve, float Time);
	/** True if the art team's own A_<Name> is there, not a stand-in. */
	bool HasOwn(FName Name) { Find(Name); return Own.Contains(Name); }
private:
	UPROPERTY() TMap<FName, TObjectPtr<UAnimSequence>> Loaded;
	TSet<FName> Own;
	TMap<FName, TUniquePtr<FSunsetClip>> Clips;
	TMap<FName, FSunsetStrike> Strikes;
	TUniquePtr<FSunsetGaits> Set;
	static FSunsetClip Measure(const UAnimSequence* Seq);
};

/** CPU cycles spent by all instances so far, for measuring. */
namespace SunsetAnimCost { SUNSET_API std::atomic<int64>& Evaluate(); SUNSET_API std::atomic<int64>& Update(); }

struct FSunsetPlay
{
	float Rate = 1.f, BlendIn = 0.15f, BlendOut = 0.2f, From = 0.f, To = -1.f;
	bool bLoop = false;			// until Stop
	bool bHold = false;			// stays on the last frame until Stop
	bool bUpper = false;		// only from the lower spine up, legs keep walking
	bool bReverse = false;		// from the end to the start
	bool bMirror = false;		// left and right swapped
	bool bRootMotion = false;	// collects the clip's forward travel for TakeRootMotion
	/** Plays so that it lasts this long. 0: use Rate. */
	float Duration = 0.f;
};

enum class ESunsetLimb : uint8 { HandL, HandR, FootL, FootR };

/** What the body does right now. Filled from an ACharacter owner automatically, or by hand when bAutoMotion is off. */
struct FSunsetMotion
{
	FVector Velocity = FVector::ZeroVector;
	bool bGrounded = true, bCrouch = false;
};

/** Everything the worker thread needs to build one pose. */
struct FSunsetPoseInput
{
	struct FSample { const UAnimSequence* Seq = nullptr; float Time = 0.f, Weight = 0.f; bool bLoop = true; };
	struct FLayer : FSample { bool bUpper = false, bAdditive = false, bMirror = false; };
	struct FLimb { FVector Pos = FVector::ZeroVector; FVector Pole = FVector::ZeroVector; float Alpha = 0.f; bool bOffset = false; };	// component space; bOffset: Pos is added to the animated place
	TArray<FSample, TInlineAllocator<8>> Base;
	TArray<FLayer, TInlineAllocator<4>> Layers;
	FLimb Limbs[4];
	float Dt = 0.f;
	double Phase = 0.;
	float Strike[2] = { 0.f, 0.5f }, Stance = 0.5f;
	FVector MoveDir = FVector::ZeroVector;		// component space
	float StrideScale = 1.f, Speed = 0.f, FullBody = 0.f;
	float LeanSide = 0.f, LeanFwd = 0.f, SpineFwd = 0.f;	// radians
	float Crouch = 0.f, Dip = 0.f, StepZ = 0.f;	// cm the hips go down
	float LookYaw = 0.f, LookPitch = 0.f;		// radians
	float HandsUp = 0.f, Cower = 0.f, Sit = 0.f;	// procedural stand-ins while the art is missing
	FVector Hip = FVector::ZeroVector; float HipAlpha = 0.f, HipPitch = 0.f, HipRoll = 0.f;
	bool bGrounded = true, bFeet = true, bLock = true, bSeated = false;
	float Ground[2] = { 0.f, 0.f }; FVector Normal[2] = { FVector::UpVector, FVector::UpVector };
	float Snapshot = 0.f;
	bool bReset = false;
};

struct FSunsetAnimProxy : public FAnimInstanceProxy
{
	FSunsetAnimProxy() {}
	explicit FSunsetAnimProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual bool Evaluate(FPoseContext& Output) override;

	FSunsetPoseInput In;
	TArray<FTransform> Snap;					// mesh bone order, local
	struct FFoot
	{
		FVector Offset = FVector::ZeroVector, Lock = FVector::ZeroVector, From = FVector::ZeroVector, World = FVector::ZeroVector, Normal = FVector::UpVector;
		float YawOffset = 0.f, LockYaw = 0.f, YawFrom = 0.f, Step = -1.f, Ground = 0.f, Slide = 0.f; bool bDown = false;
	};
	FFoot Feet[2];
	float HipDrop = 0.f, LockAlpha = 0.f;
	FVector HeadWorld = FVector::ZeroVector, HandWorld[2] = { FVector::ZeroVector, FVector::ZeroVector };
private:
	enum EBone { Root, Pelvis, Spine1, Spine2, Spine3, Spine4, Spine5, Neck1, Neck2, Head, ThighL, CalfL, FootL, BallL, ThighR, CalfR, FootR, BallR, ClavL, ArmL, ForeL, HandL, ClavR, ArmR, ForeR, HandR, NumBones };
	int32 Bone[NumBones];
	TArray<bool> UpperMask;
	TArray<FCompactPoseBoneIndex> MirrorBones; TCustomBoneIndexArray<FQuat, FCompactPoseBoneIndex> MirrorRef;
	int32 Serial = -1; bool bHasBones = false;
	FVector LastOrigin = FVector::ZeroVector;
	void FindBones(const FBoneContainer& Bones);
	void Shape(FCompactPose& Pose);
	void PlaceFeet(FCompactPose& Pose, const FTransform (&Ankle)[2], const FVector (&Ball)[2]);
};

/**
 * The animation brain for everyone on the mannequin skeleton: the player, pedestrians, police.
 * Set it with Mesh->SetAnimInstanceClass(USunsetAnimInstance::StaticClass()); an ACharacter owner needs nothing else to walk, run, turn, jump and
 * crouch without sliding feet. Anything more goes through Play / SetLimb / LookAt. No blueprint, no montage; evaluates on worker threads.
 */
UCLASS(Transient, NotBlueprintable)
class SUNSET_API USunsetAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Reads velocity, falling and crouch from an ACharacter owner. Switch off and fill Motion for other owners. */
	bool bAutoMotion = true;
	FSunsetMotion Motion;
	/** Traces the ground under each foot. Costs two line traces a frame; keep it off for crowds. */
	bool bGroundFeet = false;
	/** Leg correction (stride, planted feet, stairs). Off for far away people: saves about half of the cost. */
	bool bFeet = true;
	/** Names of the forward walk below about 2 m/s and of the run: "Walk_Relaxed", "Walk_Woman"; "Jog_Relaxed", "Flee_Run". None: the default. */
	FName WalkStyle = "Walk_Relaxed", RunStyle;
	/** Behind a steering wheel (eased), and how far it is turned: -1 left, 1 right. */
	bool bDriving = false; float Steer = 0.f;
	/** In deep water; the surface is 150 cm over the feet. */
	bool bSwimming = false;

	/** Plays an animation by name over the walk cycle. Returns an id for Stop and friends, 0 if there is nothing to play. */
	int32 Play(FName Name, const FSunsetPlay& How = FSunsetPlay());
	void Stop(int32 Id, float BlendOut = 0.2f);
	void StopAll(float BlendOut = 0.2f);
	bool IsPlaying(int32 Id) const;
	/** Seconds into the clip and its length, -1 if it is gone. */
	float TimeOf(int32 Id) const;
	float LengthOf(int32 Id) const;
	void SetRate(int32 Id, float Rate);
	/** Holds every animation for a moment: hit stop. */
	void Freeze(float Seconds) { FreezeLeft = FMath::Max(FreezeLeft, Seconds); }
	/** Forward (X), right (Y) speed in cm/s in actor space of the clips played with bRootMotion since the last call. A speed, so uneven frames do not matter. */
	FVector TakeRootMotion() { const FVector R = TravelTime > 1e-4f ? Travel / TravelTime : FVector::ZeroVector; Travel = FVector::ZeroVector; TravelTime = 0.f; return R; }

	/** Pulls a hand or foot to a world point. Alpha is eased; call every frame while it should hold, or once with Alpha 0 to let go. PoleWorld: where elbow or knee points. */
	void SetLimb(ESunsetLimb Limb, const FVector& World, float Alpha, const FVector& PoleWorld = FVector::ZeroVector, float EaseSpeed = 10.f);
	/** The same, but moves the hand or foot by a world offset from where the animation puts it. */
	void ShiftLimb(ESunsetLimb Limb, const FVector& WorldOffset, float Alpha, float EaseSpeed = 10.f);
	void ReleaseLimbs();
	/** Head and shoulders turn towards a world point; Alpha 0 lets go. */
	void LookAt(const FVector& World, float Alpha = 1.f);
	/** Sitting: puts the hips on a world point whatever the clip does. */
	void SetHip(const FVector& World, float Alpha, float PitchDegrees = 0.f, float RollDegrees = 0.f);
	/** Starts from the pose the mesh has right now (a ragdoll) and eases into the animation. Call after the mesh was put back on the capsule. */
	void BlendFromCurrentPose(float Seconds);
	void CapturePose(TArray<FTransform>& OutLocal, FTransform& OutPelvisWorld) const;
	void BlendFromPose(const TArray<FTransform>& Local, const FTransform& PelvisWorld, float Seconds);
	/** Landing: hips dip and spring back. */
	void AddDip(float SpeedDown) { DipRate += SpeedDown; }
	/** After a teleport. */
	void ResetFeet() { bResetFeet = true; }

	float GetPhase() const { return float(FMath::Frac(Phase)); }
	float GetGroundSpeed() const { return GroundSpeed; }
	/** How far (cm) each foot that should stand still moved over the ground in the last frame; tests read it. */
	float GetFootSlide(int32 Foot);
	FVector GetFootWorld(int32 Foot);
	FVector GetHeadWorld();
	FVector GetHandWorld(int32 Hand);

	/** Foot 0 left, 1 right; place; ground speed cm/s. */
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FSunsetFootstep, int32, const FVector&, float);
	FSunsetFootstep OnFootstep;

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float Dt) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSunsetAnimProxy(this); }

private:
	struct FAct { int32 Id = 0; FName Name; const UAnimSequence* Seq = nullptr; FSunsetPlay How; float Time = 0.f, End = 0.f, Rate = 1.f, Weight = 0.f; bool bOut = false, bAdditive = false; float OutTime = 0.2f; };
	struct FLimbState { FVector World = FVector::ZeroVector, Pole = FVector::ZeroVector; float Alpha = 0.f, Want = 0.f, Ease = 10.f; bool bOffset = false; };
	TArray<FAct> Acts;
	FLimbState Limbs[4];
	FSunsetPoseInput Next;
	FVector Travel = FVector::ZeroVector, LookPoint = FVector::ZeroVector, HipWorld = FVector::ZeroVector, LastVelocity = FVector::ZeroVector, LastPlace = FVector::ZeroVector;
	FVector2D Dir = FVector2D(1, 0), Accel2 = FVector2D::ZeroVector;
	double Phase = 0.;
	float GroundSpeed = 0.f, MoveWeight = 0.f, AirWeight = 0.f, AirTime = 0.f, GroundTime = 1.f, LandTime = 10.f, CrouchWeight = 0.f, Dip = 0.f, DipRate = 0.f, StepZ = 0.f;
	float LeanSide = 0.f, LeanFwd = 0.f, LeanSideRate = 0.f, LeanFwdRate = 0.f, LastYaw = 0.f, YawRate = 0.f, FallSpeed = 0.f;
	float LookAlpha = 0.f, LookWant = 0.f, LookYaw = 0.f, LookPitch = 0.f, HipAlpha = 0.f, HipPitch = 0.f, HipRoll = 0.f, SnapWeight = 0.f, SnapTime = 0.3f, FreezeLeft = 0.f, IdleTime = 0.f, FidgetAt = 9.f;
	float TravelTime = 0.f, DriveWeight = 0.f, SwimWeight = 0.f, SwimTime = 0.f;
	int32 NextId = 1; bool bResetFeet = true, bJumped = false;
	void ReadOwner();
	void UpdateGait(float Dt);
	void UpdateActs(float Dt);
	void UpdateBody(float Dt);
	void UpdateFeet(float Dt);
};
