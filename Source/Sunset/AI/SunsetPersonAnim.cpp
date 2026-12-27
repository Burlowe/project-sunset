#include "AI/SunsetPersonAnim.h"
#include "AnimationRuntime.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimationPoseData.h"
#include "Components/SkeletalMeshComponent.h"

void USunsetPersonAnim::BlendFromBody() { if (USkeletalMeshComponent* M = GetSkelMeshComponent()) { M->SnapshotPose(Snap); ++SnapId; } }

void FSunsetPersonAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds); const USunsetPersonAnim* A = CastChecked<USunsetPersonAnim>(InAnimInstance); Want = A->Want;
	if (A->SnapId != SnapId) { SnapId = A->SnapId; Snap = A->Snap; SnapWeight = 1.f; }
}

void FSunsetPersonAnimProxy::UpdateAnimationNode(const FAnimationUpdateContext& InContext)
{
	const float Dt = InContext.GetDeltaTime(); IdleTime += Dt; Speed = FMath::FInterpTo(Speed, Want.Speed, Dt, 9.f);
	// A calm walk is slower than the walk animation: shorter steps (mixed with standing) and a slightly slower beat
	RunMix = FMath::Clamp((Speed - 185.f) / 70.f, 0.f, 1.f); const float Rel = Speed / FMath::Max(1.f, Want.WalkSpeed); Stride = FMath::Clamp(0.28f + 0.8f * Rel, 0.f, 1.f) * FMath::Clamp(Speed / 40.f, 0.f, 1.f);
	const float WalkRate = Rel / FMath::Max(0.3f, Stride), RunRate = Speed / FMath::Max(1.f, Want.RunSpeed) * 1.05f;
	if (Want.Walk && Want.Run) { const float W = WalkRate / Want.Walk->GetPlayLength(), R = RunRate / Want.Run->GetPlayLength(); Phase = FMath::Frac(Phase + Dt * FMath::Lerp(W, R, RunMix)); }
	if (Want.ActionId != ActionId)
	{
		ActionId = Want.ActionId; if (Now.Weight > 0.01f) { Old = Now; Old.Goal = 0; Old.Blend = Want.ActionBlend; }
		Now = FSunsetPersonPlay(); Now.Seq = Want.Action; Now.Rate = Want.ActionRate; Now.bLoop = Want.bActionLoop; Now.Goal = Want.Action ? 1.f : 0.f; Now.Blend = Want.ActionBlend; Now.Time = Want.ActionStart;
	}
	for (FSunsetPersonPlay* P : { &Now, &Old })
	{
		if (!P->Seq) continue; P->Time += Dt * P->Rate; const float Len = P->Seq->GetPlayLength();
		if (P->bLoop) P->Time = FMath::Fmod(P->Time + Len, Len); else if (P == &Now && P->Time > Len - P->Blend) P->Goal = 0;
		P->Weight = FMath::FInterpConstantTo(P->Weight, P->Goal, Dt, 1.f / FMath::Max(0.02f, P->Blend));
	}
	if (Want.HitId != HitId) { HitId = Want.HitId; HitTime = 0; } HitTime += Dt;
	for (int32 I = 1; I < 10; ++I) PoseWeight[I] = FMath::FInterpConstantTo(PoseWeight[I], int32(Want.Pose) == I ? 1.f : 0.f, Dt, 3.2f);
	HeadYaw = FMath::FInterpTo(HeadYaw, Want.HeadYaw, Dt, 5.f); HeadPitch = FMath::FInterpTo(HeadPitch, Want.HeadPitch, Dt, 5.f); SnapWeight = FMath::Max(0.f, SnapWeight - Dt / 0.75f);
}

void FSunsetPersonAnimProxy::Sample(const UAnimSequence* Seq, float Time, bool bLoop, FPoseContext& Out) const
{
	if (!Seq) { Out.ResetToRefPose(); return; }
	FAnimationPoseData Data(Out); Seq->GetAnimationPose(Data, FAnimExtractContext(double(FMath::Clamp(Time, 0.f, Seq->GetPlayLength())), true, {}, bLoop));
}

static void MixIn(FPoseContext& A, FPoseContext& B, float WeightB) { FAnimationPoseData X(A), Y(B); FAnimationRuntime::BlendTwoPosesTogetherInPlace(X, Y, 1.f - WeightB); }

bool FSunsetPersonAnimProxy::Evaluate(FPoseContext& Output)
{
	const bool bLegs = Now.Weight < 0.99f || Now.bLoop == false;
	if (bLegs)
	{
		if (Stride < 0.99f || !Want.Walk) Sample(Want.Idle, FMath::Fmod(IdleTime + Want.IdleStart, Want.Idle ? Want.Idle->GetPlayLength() : 1.f), true, Output);
		if (Stride > 0.01f && Want.Walk && Want.Run)
		{
			FPoseContext Move(Output); if (RunMix < 0.99f) Sample(Want.Walk, Phase * Want.Walk->GetPlayLength(), true, Move);
			if (RunMix > 0.01f) { FPoseContext Fast(Output); Sample(Want.Run, Phase * Want.Run->GetPlayLength(), true, Fast); if (RunMix >= 0.99f) Move = Fast; else MixIn(Move, Fast, RunMix); }
			if (Stride >= 0.99f) Output = Move; else MixIn(Output, Move, Stride);
		}
	}
	for (const FSunsetPersonPlay* P : { &Old, &Now })
		if (P->Seq && P->Weight > 0.01f)
		{
			const float W = FMath::SmoothStep(0.f, 1.f, P->Weight); if (W > 0.99f) Sample(P->Seq, P->Time, P->bLoop, Output); else { FPoseContext Act(Output); Sample(P->Seq, P->Time, P->bLoop, Act); MixIn(Output, Act, W); }
		}
	if (Want.Hit && HitTime < Want.Hit->GetPlayLength())
	{
		FPoseContext Add(Output); FAnimationPoseData AddData(Add), OutData(Output); Want.Hit->GetAnimationPose(AddData, FAnimExtractContext(double(HitTime), false)); FAnimationRuntime::AccumulateAdditivePose(OutData, AddData, 1.f, Want.Hit->GetAdditiveAnimType());
	}
	Tweaks(Output);
	if (SnapWeight > 0.f && Snap.LocalTransforms.Num())
	{
		const FBoneContainer& Bones = Output.Pose.GetBoneContainer(); const float W = FMath::SmoothStep(0.f, 1.f, SnapWeight);
		for (const FCompactPoseBoneIndex B : Output.Pose.ForEachBoneIndex()) { const int32 M = Bones.MakeMeshPoseIndex(B).GetInt(); if (Snap.LocalTransforms.IsValidIndex(M)) { FTransform T = Output.Pose[B]; T.BlendWith(Snap.LocalTransforms[M], W); Output.Pose[B] = T; } }
	}
	Output.Pose.NormalizeRotations(); return true;
}

// Turns of single bones in the space of the body (X left, Y front, Z up), against the standing pose. Pitch > 0 swings a hanging limb to the front and leans the spine back; yaw > 0 turns to the right.
namespace
{
	struct FTurn { const TCHAR* Bone; float Pitch, Yaw, Roll; };
	struct FShape { float Drop, Back; TArray<FTurn> Turns; };
	const FShape& Shape(ESunsetPose P)
	{
		static const FShape S[] = {
			{ 0, 0, {} },
			/* Sit */		{ 38, 0, { { TEXT("spine_01"), 4, 0, 0 }, { TEXT("thigh_l"), 84, -4, 0 }, { TEXT("thigh_r"), 84, 4, 0 }, { TEXT("calf_l"), 4, 0, 0 }, { TEXT("calf_r"), -2, 0, 0 }, { TEXT("foot_l"), 0, 0, 0 }, { TEXT("foot_r"), 0, 0, 0 }, { TEXT("upperarm_l"), 28, 0, 0 }, { TEXT("upperarm_r"), 28, 0, 0 }, { TEXT("lowerarm_l"), 62, 0, 0 }, { TEXT("lowerarm_r"), 62, 0, 0 } } },
			/* Drive */		{ 38, 0, { { TEXT("spine_01"), 14, 0, 0 }, { TEXT("head"), 0, 0, 0 }, { TEXT("thigh_l"), 78, -6, 0 }, { TEXT("thigh_r"), 78, 6, 0 }, { TEXT("calf_l"), 34, 0, 0 }, { TEXT("calf_r"), 38, 0, 0 }, { TEXT("foot_l"), 20, 0, 0 }, { TEXT("foot_r"), 20, 0, 0 }, { TEXT("upperarm_l"), 44, 0, 0 }, { TEXT("upperarm_r"), 44, 0, 0 }, { TEXT("lowerarm_l"), 82, 10, 0 }, { TEXT("lowerarm_r"), 82, -10, 0 } } },
			/* Lounge */	{ 52, 0, { { TEXT("spine_01"), 48, 0, 0 }, { TEXT("spine_03"), 52, 0, 0 }, { TEXT("neck_01"), 30, 0, 0 }, { TEXT("head"), 24, 0, 0 }, { TEXT("thigh_l"), 88, -3, 0 }, { TEXT("thigh_r"), 96, 3, 0 }, { TEXT("calf_l"), 84, 0, 0 }, { TEXT("calf_r"), 60, 0, 0 }, { TEXT("foot_l"), 70, 0, 0 }, { TEXT("foot_r"), 40, 0, 0 }, { TEXT("upperarm_l"), 0, 0, 0 }, { TEXT("upperarm_r"), 0, 0, 0 } } },
			/* Cower */		{ 46, 4, { { TEXT("spine_01"), -34, 0, 0 }, { TEXT("spine_03"), -52, 0, 0 }, { TEXT("head"), -48, 0, 0 }, { TEXT("thigh_l"), 92, -6, 0 }, { TEXT("thigh_r"), 58, 6, 0 }, { TEXT("calf_l"), -18, 0, 0 }, { TEXT("calf_r"), -72, 0, 0 }, { TEXT("foot_l"), 0, 0, 0 }, { TEXT("foot_r"), -40, 0, 0 }, { TEXT("upperarm_l"), 96, 0, 0 }, { TEXT("upperarm_r"), 96, 0, 0 }, { TEXT("lowerarm_l"), 172, 0, 0 }, { TEXT("lowerarm_r"), 172, 0, 0 } } },
			/* Phone */		{ 0, 0, { { TEXT("head"), -18, 0, 0 }, { TEXT("upperarm_r"), 18, 0, 0 }, { TEXT("lowerarm_r"), 104, -24, 0 } } },
			/* Film */		{ 0, 0, { { TEXT("upperarm_r"), 62, 0, 0 }, { TEXT("lowerarm_r"), 128, -14, 0 }, { TEXT("upperarm_l"), 50, 0, 0 }, { TEXT("lowerarm_l"), 120, 14, 0 } } },
			/* HandsUp */	{ 0, 0, { { TEXT("upperarm_r"), 100, 0, 0 }, { TEXT("lowerarm_r"), 170, 0, 0 }, { TEXT("upperarm_l"), 100, 0, 0 }, { TEXT("lowerarm_l"), 170, 0, 0 } } },
			/* Lean */		{ 2, -9, { { TEXT("spine_01"), 6, 0, 0 }, { TEXT("thigh_l"), 12, 0, 0 }, { TEXT("thigh_r"), 40, 0, 0 }, { TEXT("calf_l"), 10, 0, 0 }, { TEXT("calf_r"), -44, 0, 0 } } },
			/* Kneel */		{ 42, 0, { { TEXT("spine_01"), -26, 0, 0 }, { TEXT("thigh_l"), 88, 0, 0 }, { TEXT("thigh_r"), 8, 0, 0 }, { TEXT("calf_l"), 0, 0, 0 }, { TEXT("calf_r"), -84, 0, 0 }, { TEXT("foot_l"), 0, 0, 0 }, { TEXT("foot_r"), -50, 0, 0 }, { TEXT("upperarm_l"), 40, 0, 0 }, { TEXT("lowerarm_l"), 60, 0, 0 } } } };
		return S[int32(P)];
	}
}

void FSunsetPersonAnimProxy::Tweaks(FPoseContext& Out) const
{
	FCompactPose& Pose = Out.Pose; const FBoneContainer& Bones = Pose.GetBoneContainer();
	auto Index = [&](const TCHAR* Name) { const int32 M = Bones.GetPoseBoneIndexForBoneName(FName(Name)); return M == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(M)); };
	auto InBody = [&](FCompactPoseBoneIndex B) { FQuat Q = FQuat::Identity; for (; B.GetInt() != INDEX_NONE; B = Pose.GetParentBoneIndex(B)) Q = Pose[B].GetRotation() * Q; return Q; };
	auto Apply = [&](const TArray<FTurn>& Turns, float W)
	{
		TArray<TPair<FCompactPoseBoneIndex, FQuat>, TInlineAllocator<16>> Goal;		// first all goals from the untouched pose, then parents before children
		for (const FTurn& T : Turns) { const FCompactPoseBoneIndex B = Index(T.Bone); if (B.GetInt() == INDEX_NONE) continue; const FQuat R = FQuat(FVector::UpVector, FMath::DegreesToRadians(T.Yaw * W)) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(T.Pitch * W)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(T.Roll * W)); Goal.Emplace(B, R * InBody(B)); }
		for (const auto& G : Goal) { const FCompactPoseBoneIndex P = Pose.GetParentBoneIndex(G.Key); Pose[G.Key].SetRotation((InBody(P).Inverse() * G.Value).GetNormalized()); }
	};
	for (int32 I = 1; I < 10; ++I) if (PoseWeight[I] > 0.01f)
	{
		const float W = FMath::SmoothStep(0.f, 1.f, PoseWeight[I]); const FShape& S = Shape(ESunsetPose(I)); Apply(S.Turns, W);
		const FCompactPoseBoneIndex Pelvis = Index(TEXT("pelvis")); if (Pelvis.GetInt() != INDEX_NONE) Pose[Pelvis].AddToTranslation(InBody(Pose.GetParentBoneIndex(Pelvis)).UnrotateVector(FVector(0, S.Back, -S.Drop) * W));
	}
	if (FMath::Abs(HeadYaw) + FMath::Abs(HeadPitch) > 1.f)
	{
		TArray<FTurn> T; T.Add({ TEXT("spine_03"), 0, HeadYaw * 0.18f, 0 }); T.Add({ TEXT("neck_01"), HeadPitch * 0.4f, HeadYaw * 0.5f, 0 }); T.Add({ TEXT("head"), HeadPitch, HeadYaw, 0 }); Apply(T, 1.f);
	}
	if (FMath::Abs(Want.Lean) > 0.5f) { TArray<FTurn> T; T.Add({ TEXT("spine_02"), Want.Lean, 0, 0 }); T.Add({ TEXT("head"), Want.Lean * 0.4f, 0, 0 }); Apply(T, 1.f); }
}
