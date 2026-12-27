#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/PoseSnapshot.h"
#include "SunsetPersonAnim.generated.h"

/** Poses made in code for as long as the drawn animation is missing. */
enum class ESunsetPose : uint8 { None, Sit, Drive, Lounge, Cower, Phone, Film, HandsUp, Lean, Kneel };

/** What the pawn wants to look like. Written on the game thread, copied once per update. */
struct FSunsetPersonPose
{
	const UAnimSequence *Idle = nullptr, *Walk = nullptr, *Run = nullptr;
	float WalkSpeed = 300.f, RunSpeed = 600.f;		// ground speed at which the animations do not slide, cm/s
	float Speed = 0.f;								// now, cm/s
	const UAnimSequence* Action = nullptr; float ActionRate = 1.f, ActionBlend = 0.2f, ActionStart = 0.f; bool bActionLoop = false; int32 ActionId = 0;
	const UAnimSequence* Hit = nullptr; int32 HitId = 0;	// additive flinch
	ESunsetPose Pose = ESunsetPose::None;
	float HeadYaw = 0.f, HeadPitch = 0.f;			// degrees, looks at the player or a friend
	float Lean = 0.f;								// personal posture, degrees
	float IdleStart = 0.f;							// so that people do not move in step
};

struct FSunsetPersonPlay { const UAnimSequence* Seq = nullptr; float Time = 0.f, Rate = 1.f, Weight = 0.f, Goal = 0.f, Blend = 0.2f; bool bLoop = false; };

USTRUCT()
struct FSunsetPersonAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FSunsetPersonAnimProxy() {}
	FSunsetPersonAnimProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void UpdateAnimationNode(const FAnimationUpdateContext& InContext) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	FSunsetPersonPose Want;
	float IdleTime = 0.f, Phase = 0.f, Stride = 0.f, RunMix = 0.f, Speed = 0.f;
	FSunsetPersonPlay Now;
	FSunsetPersonPlay Old;
	int32 ActionId = 0, HitId = 0; float HitTime = 10.f;
	float PoseWeight[10] = {};
	float HeadYaw = 0.f, HeadPitch = 0.f;
	FPoseSnapshot Snap; float SnapWeight = 0.f; int32 SnapId = 0;
	void Sample(const UAnimSequence* Seq, float Time, bool bLoop, FPoseContext& Out) const;
	void Tweaks(FPoseContext& Out) const;
};

/** Animation of every pedestrian: legs that follow the speed, one action on top, no Blueprint. Runs on worker threads. */
UCLASS(Transient, NotBlueprintable)
class SUNSET_API USunsetPersonAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	USunsetPersonAnim() { bUseMultiThreadedAnimationUpdate = true; RootMotionMode = ERootMotionMode::IgnoreRootMotion; }
	FSunsetPersonPose Want;
	/** Start the next pose from where the body lies now (after a ragdoll). */
	void BlendFromBody();
	FPoseSnapshot Snap; int32 SnapId = 0;
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSunsetPersonAnimProxy(this); }
};
