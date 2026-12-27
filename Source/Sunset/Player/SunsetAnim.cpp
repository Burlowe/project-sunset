#include "Player/SunsetAnim.h"
#include "Sunset.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Player/SunsetFeel.h"

// Component space of the mannequin: +X left, +Y forward, +Z up.

// ------------------------------------------------------------------ library
USunsetAnimLibrary* USunsetAnimLibrary::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetAnimLibrary>() : nullptr;
}

static const TCHAR* StandIn(FName Name)
{
	static const TMap<FName, const TCHAR*> Map = {
		{ "Idle", TEXT("Unarmed/MM_Idle") }, { "Jump", TEXT("Unarmed/Jump/MM_Jump") }, { "Fall", TEXT("Unarmed/Jump/MM_Fall_Loop") }, { "Land", TEXT("Unarmed/Jump/MM_Land") },
		{ "Attack_1", TEXT("Unarmed/Attack/MM_Attack_01") }, { "Attack_2", TEXT("Unarmed/Attack/MM_Attack_02") }, { "Attack_3", TEXT("Unarmed/Attack/MM_Attack_03") }, { "Attack_Heavy", TEXT("Unarmed/Attack/MM_ChargedAttack") },
		{ "Hit_Light_1", TEXT("Rifle/HitReact/MM_HitReact_Front_Lgt_01") }, { "Hit_Light_2", TEXT("Rifle/HitReact/MM_HitReact_Front_Lgt_02") }, { "Hit_Heavy", TEXT("Rifle/HitReact/MM_HitReact_Front_Hvy_01") }, { "Hit_Back", TEXT("Rifle/HitReact/MM_HitReact_Back_Med_01") },
		{ "Death_Front", TEXT("Death/MM_Death_Front_01") }, { "Death_Back", TEXT("Death/MM_Death_Back_01") }, { "Death_Left", TEXT("Death/MM_Death_Left_01") }, { "Death_Right", TEXT("Death/MM_Death_Right_01") },
		{ "Flee_Run", TEXT("Unarmed/Jog/MF_Unarmed_Jog_Fwd") }, { "Dash", TEXT("Unarmed/Jump/MM_Dash") }, { "WallJump", TEXT("Unarmed/Jump/MM_WallJump") } };
	const TCHAR* const* P = Map.Find(Name); return P ? *P : nullptr;
}

UAnimSequence* USunsetAnimLibrary::Find(FName Name)
{
	if (const TObjectPtr<UAnimSequence>* Hit = Loaded.Find(Name)) return *Hit;
	const FString N = Name.ToString(); UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Sunset/Characters/Anims/A_%s.A_%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Seq) Own.Add(Name);
	else if (const TCHAR* S = StandIn(Name)) { const FString Path = FString(TEXT("/Game/Characters/Mannequins/Anims/")) + S; Seq = LoadObject<UAnimSequence>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet); }
	else if (N.StartsWith(TEXT("Walk_")) || N.StartsWith(TEXT("Jog_"))) { const FString Kind = N.Left(N.Find(TEXT("_"))); Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/%s/MF_Unarmed_%s"), *Kind, *N), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	if (!Seq) UE_LOG(LogSunset, Display, TEXT("Animation A_%s is not there yet"), *N);
	return Loaded.Add(Name, Seq);
}

const FSunsetClip& USunsetAnimLibrary::Clip(FName Name)
{
	if (const TUniquePtr<FSunsetClip>* C = Clips.Find(Name)) return **C;
	return *Clips.Add(Name, MakeUnique<FSunsetClip>(Measure(Find(Name))));
}

const FSunsetGaits& USunsetAnimLibrary::Gaits()
{
	if (Set) return *Set;
	Set = MakeUnique<FSunsetGaits>();
	static const TCHAR* Dirs[8] = { TEXT("Fwd"), TEXT("Fwd_Right"), TEXT("Right"), TEXT("Bwd_Right"), TEXT("Bwd"), TEXT("Bwd_Left"), TEXT("Left"), TEXT("Fwd_Left") };
	for (int32 I = 0; I < 8; ++I) { Set->Walk[I] = Clip(*FString::Printf(TEXT("Walk_%s"), Dirs[I])); Set->Jog[I] = Clip(*FString::Printf(TEXT("Jog_%s"), Dirs[I])); }
	Set->Idle = Clip("Idle"); Set->Sprint = Clip("Sprint_Fwd"); Set->CrouchIdle = Clip("Crouch_Idle"); Set->CrouchWalk = Clip("Crouch_Walk"); Set->Jump = Clip("Jump"); Set->Fall = Clip("Fall"); Set->Land = Clip("Land");
	Set->Drive = Clip("Sit_Drive"); Set->SteerL = Clip("Steer_L"); Set->SteerR = Clip("Steer_R"); Set->SwimIdle = Clip("Swim_Idle"); Set->SwimFwd = Clip("Swim_Fwd");
	return *Set;
}

/** Plays the clip in memory and watches the feet: speed over ground, strikes, share of the cycle on the ground. */
FSunsetClip USunsetAnimLibrary::Measure(const UAnimSequence* Seq)
{
	FSunsetClip C; if (!Seq || !Seq->GetSkeleton()) return C;
	C.Seq = Seq; C.Length = FMath::Max(0.05f, Seq->GetPlayLength()); C.bAdditive = Seq->IsValidAdditive(); if (C.bAdditive) return C;
	const FReferenceSkeleton& Ref = Seq->GetSkeleton()->GetReferenceSkeleton(); const int32 N = FMath::Clamp(FMath::RoundToInt(C.Length * 60.f), 24, 240);
	const auto Local = [&](int32 Bone, double T) { FTransform X = Ref.GetRefBonePose()[Bone]; Seq->GetBoneTransform(X, FSkeletonPoseBoneIndex(Bone), FAnimExtractContext(T), false); return X; };
	const FTransform Start = Local(0, 0.), End = Local(0, C.Length); const float Travel = float((End.GetTranslation() - Start.GetTranslation()).Size2D());
	TArray<float> Height[2]; TArray<FVector> Place[2];
	for (int32 F = 0; F < 2; ++F)
	{
		const int32 Ball = Ref.FindBoneIndex(F ? "ball_r" : "ball_l"), Foot = Ref.FindBoneIndex(F ? "foot_r" : "foot_l"); if (Ball < 0 || Foot < 0) return C;
		float LowBall = 1e6f, LowFoot = 1e6f; TArray<float> HB, HF;
		for (int32 I = 0; I < N; ++I)
		{
			const double T = C.Length * I / N; FTransform X = Local(Foot, T); FTransform B = Local(Ball, T) * X;
			for (int32 P = Ref.GetParentIndex(Foot); P > 0; P = Ref.GetParentIndex(P)) { const FTransform L = Local(P, T); X *= L; B *= L; }
			HB.Add(float(B.GetLocation().Z)); HF.Add(float(X.GetLocation().Z)); LowBall = FMath::Min(LowBall, HB.Last()); LowFoot = FMath::Min(LowFoot, HF.Last()); Place[F].Add(B.GetLocation());
		}
		for (int32 I = 0; I < N; ++I) Height[F].Add(FMath::Min(HB[I] - LowBall, HF[I] - LowFoot));
	}
	// on the spot clips: the lowest feet run backwards at the ground speed
	FVector Step = (End.GetTranslation() - Start.GetTranslation()) * double(1.f / N); const auto Delta = [&](int32 F, int32 I) { return (Place[F][(I + 1) % N] - Place[F][(I + N - 1) % N]) * 0.5; };
	if (Travel <= 20.f && C.Length < 3.f)
	{
		TArray<TPair<float, FVector>> Low; for (int32 F = 0; F < 2; ++F) for (int32 I = 0; I < N; ++I) Low.Emplace(Height[F][I], Delta(F, I)); Low.Sort([](const TPair<float, FVector>& A, const TPair<float, FVector>& B) { return A.Key < B.Key; });
		TArray<double> X, Y; for (int32 I = 0; I < FMath::Max(3, Low.Num() / 5); ++I) { X.Add(Low[I].Value.X); Y.Add(Low[I].Value.Y); } X.Sort(); Y.Sort(); Step = FVector(-X[X.Num() / 2], -Y[Y.Num() / 2], 0.);
	}
	const bool bWalks = Step.Size2D() * N / C.Length > 25.; int32 Strikes[2] = { 0, 0 }, Down = 0; float First[2] = { -1.f, -1.f };
	for (int32 F = 0; F < 2; ++F)
	{
		TArray<bool> On; On.SetNum(N); for (int32 I = 0; I < N; ++I) On[I] = bWalks ? Height[F][I] < 11.f && (Delta(F, I) + Step).Size2D() < Step.Size2D() * 0.42 : Height[F][I] < 3.2f;	// down: still over the ground
		for (int32 I = 0; I < N; ++I) if (On[I] != On[(I + N - 1) % N] && On[I] == On[(I + N - 2) % N]) On[(I + N - 1) % N] = On[I];	// single frame blips
		for (int32 I = 0; I < N; ++I) { const int32 J = (I + 1) % N; Down += On[I]; if (!On[I] && On[J]) { ++Strikes[F]; if (First[F] < 0.f) First[F] = float(J) / N; } }
	}
	int32 Marks[2] = { 0, 0 }; float Mark0[2] = { -1.f, -1.f }; for (const FAnimSyncMarker& M : Seq->AuthoredSyncMarkers) for (int32 F = 0; F < 2; ++F) if (M.MarkerName == FName(F ? "R" : "L")) { ++Marks[F]; if (Mark0[F] < 0.f) Mark0[F] = M.Time / C.Length; }
	if (Marks[0] && Marks[0] == Marks[1]) for (int32 F = 0; F < 2; ++F) { Strikes[F] = Marks[F]; First[F] = Mark0[F]; }	// the animator knows better
	C.Cycles = FMath::Max(1, Strikes[0]); C.Stance = FMath::Clamp(float(Down) / (2.f * N), 0.15f, 0.9f); C.Speed = bWalks ? float(Step.Size2D()) * N / C.Length : 0.f;
	const float L = FMath::Max(0.f, First[0]) * C.Cycles, R = FMath::Max(0.f, First[1]) * C.Cycles; C.Strike[0] = L; C.Strike[1] = Strikes[1] ? FMath::Frac(R - L) : 0.5f;
	UE_LOG(LogSunset, Display, TEXT("Clip %s: %.2f s, %.0f cm/s, %.0f cycles of %.0f cm, right foot at %.2f, stance %.2f"), *Seq->GetName(), C.Length, C.Speed, C.Cycles, C.Stride(), C.Strike[1], C.Stance);
	return C;
}

/** The blow lands when a hand or foot is farthest from the hips; the wind-up starts when the body begins to move forward. */
const FSunsetStrike& USunsetAnimLibrary::Strike(FName Name)
{
	if (const FSunsetStrike* S = Strikes.Find(Name)) return *S;
	FSunsetStrike S; const UAnimSequence* Seq = Find(Name); if (!Seq || !Seq->GetSkeleton()) return Strikes.Add(Name, S);
	S.Length = Seq->GetPlayLength(); const FReferenceSkeleton& Ref = Seq->GetSkeleton()->GetReferenceSkeleton(); const int32 Limbs[4] = { Ref.FindBoneIndex("hand_l"), Ref.FindBoneIndex("hand_r"), Ref.FindBoneIndex("foot_l"), Ref.FindBoneIndex("foot_r") }, Pelvis = Ref.FindBoneIndex("pelvis");
	const auto At = [&](int32 Bone, double T) { FTransform X; for (int32 P = Bone; P > 0; P = Ref.GetParentIndex(P)) { FTransform L = Ref.GetRefBonePose()[P]; Seq->GetBoneTransform(L, FSkeletonPoseBoneIndex(P), FAnimExtractContext(T), false); X *= L; } return X.GetLocation(); };
	const auto RootAt = [&](double T) { FTransform L; Seq->GetBoneTransform(L, FSkeletonPoseBoneIndex(0), FAnimExtractContext(T), false); return L.GetTranslation().Y; };
	double Far = -1e9; const int32 N = FMath::Clamp(int32(S.Length * 60.f), 20, 200);
	for (int32 I = 0; I <= N; ++I) { const double T = double(S.Length) * I / N; const FVector H = At(Pelvis, T); for (int32 B = 0; B < 4; ++B) if (Limbs[B] >= 0) { const FVector P = At(Limbs[B], T); const double R = (P.Y - H.Y) - (B > 1 && P.Z < 45. ? 1000. : 0.); if (R > Far + 0.5) { Far = R; S.Time = float(T); S.Limb = B; } } }
	const float WindUp = S.Time > 0.42f ? 0.36f : FMath::Max(0.f, S.Time - 0.02f); S.Start = FMath::Max(0.f, S.Time - WindUp); S.Travel = float(RootAt(S.Time) - RootAt(S.Start)); S.Reach = float(Far);
	UE_LOG(LogSunset, Display, TEXT("Strike %s: %.2f to %.2f of %.2f s, limb %d, reach %.0f, travel %.0f"), *Name.ToString(), S.Start, S.Time, S.Length, S.Limb, Far, S.Travel);
	return Strikes.Add(Name, S);
}

FTransform USunsetAnimLibrary::RootAt(const UAnimSequence* Seq, float Time, bool bMirror)
{
	FTransform A = FTransform::Identity, B = A; if (!Seq) return A; Seq->GetBoneTransform(A, FSkeletonPoseBoneIndex(0), FAnimExtractContext(0.), false); Seq->GetBoneTransform(B, FSkeletonPoseBoneIndex(0), FAnimExtractContext(double(FMath::Clamp(Time, 0.f, Seq->GetPlayLength()))), false);
	const FVector P = B.GetTranslation() - A.GetTranslation(); const double Yaw = FMath::FindDeltaAngleDegrees(A.Rotator().Yaw, B.Rotator().Yaw), S = bMirror ? -1. : 1.; return FTransform(FRotator(0, Yaw * S, 0), FVector(P.Y, -P.X * S, P.Z));
}

float USunsetAnimLibrary::CurveAt(const UAnimSequence* Seq, FName Curve, float Time) { return Seq ? Seq->EvaluateCurveData(Curve, FAnimExtractContext(double(Time))) : 0.f; }

// ------------------------------------------------------------------ pose, worker thread
namespace
{
	/** Component space edits on a local pose. Chains are short, so walking up the parents is cheaper than a full conversion. */
	struct FEdit
	{
		FCompactPose& P;
		static FCompactPoseBoneIndex I(int32 B) { return FCompactPoseBoneIndex(B); }
		FTransform Get(int32 B) const { FTransform T = P[I(B)]; for (FCompactPoseBoneIndex Up = P.GetParentBoneIndex(I(B)); Up.GetInt() != INDEX_NONE; Up = P.GetParentBoneIndex(Up)) T *= P[Up]; return T; }
		void Set(int32 B, const FTransform& T) { const int32 Up = P.GetParentBoneIndex(I(B)).GetInt(); P[I(B)] = Up == INDEX_NONE ? T : T.GetRelativeTransform(Get(Up)); P[I(B)].NormalizeRotation(); }
		void Turn(int32 B, const FQuat& Q) { FTransform T = Get(B); T.SetRotation(Q * T.GetRotation()); Set(B, T); }
		/** Two bone reach. Pole: direction the middle joint points to; zero keeps the animated plane. KeepEnd: the end bone keeps its direction in the world. */
		void Reach(int32 Up, int32 Mid, int32 End, FVector Goal, const FVector& Pole, float Alpha, const FQuat* EndRotation)
		{
			if (Alpha < 0.002f) return;
			FTransform A = Get(Up), B = Get(Mid), C = Get(End); const FVector a = A.GetLocation(), b = B.GetLocation(), c = C.GetLocation(); Goal = FMath::Lerp(c, Goal, Alpha);
			const double L1 = (b - a).Size(), L2 = (c - b).Size(), D = FMath::Clamp((Goal - a).Size(), FMath::Abs(L1 - L2) + 0.5, (L1 + L2) * 0.9985); const FVector Dir = (Goal - a).GetSafeNormal(); if (Dir.IsNearlyZero() || L1 < 1. || L2 < 1.) return;
			FVector Bend = b - a; Bend -= Dir * (Bend | Dir); if (!Pole.IsNearlyZero()) { FVector Q = Pole - Dir * (Pole | Dir); Bend = FMath::Lerp(Bend.GetSafeNormal(), Q.GetSafeNormal(), double(Alpha)); }
			Bend = Bend.GetSafeNormal(1e-4, FVector(0, 1, 0)); const double Cos = FMath::Clamp((L1 * L1 + D * D - L2 * L2) / (2. * L1 * D), -1., 1.);
			const FVector NewB = a + Dir * (L1 * Cos) + Bend * (L1 * FMath::Sqrt(FMath::Max(0., 1. - Cos * Cos))), NewC = a + Dir * D;
			const FQuat Q1 = FQuat::FindBetweenVectors(b - a, NewB - a), Q2 = FQuat::FindBetweenVectors(Q1.RotateVector(c - b), NewC - NewB);
			A.SetRotation(Q1 * A.GetRotation()); B.SetRotation(Q2 * Q1 * B.GetRotation()); B.SetLocation(NewB); C.SetLocation(NewC); C.SetRotation(EndRotation ? *EndRotation : Q2 * Q1 * C.GetRotation());
			Set(Up, A); Set(Mid, B); Set(End, C);
		}
	};
	void SampleClip(FPoseContext& Ctx, const UAnimSequence* Seq, float Time, bool bLoop, bool bAdditive)
	{
		FAnimationPoseData Data(Ctx); Seq->GetAnimationPose(Data, FAnimExtractContext(double(Time), false, {}, bLoop));
		if (!bAdditive) Ctx.Pose[FCompactPoseBoneIndex(0)] = Ctx.Pose.GetRefPose(FCompactPoseBoneIndex(0));	// the capsule moves people, never the root track
	}
}

void FSunsetAnimProxy::FindBones(const FBoneContainer& Bones)
{
	static const FName Names[NumBones] = { "root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head", "thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r" };
	Serial = Bones.GetSerialNumber(); bHasBones = true;
	for (int32 I = 0; I < NumBones; ++I) { const int32 M = Bones.GetPoseBoneIndexForBoneName(Names[I]); Bone[I] = M == INDEX_NONE ? INDEX_NONE : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(M)).GetInt(); if (Bone[I] == INDEX_NONE && I != Neck2) bHasBones = false; }
	const int32 N = Bones.GetCompactPoseNumBones(); UpperMask.Init(false, N); const int32 From = Bone[Spine2];
	for (int32 I = 0; I < N; ++I) { const int32 Up = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(I)).GetInt(); UpperMask[I] = I == From || (Up != INDEX_NONE && UpperMask[Up]); }
	MirrorBones.Init(FCompactPoseBoneIndex(0), N); MirrorRef.SetNumUninitialized(N); const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
	for (int32 I = 0; I < N; ++I)
	{
		const FCompactPoseBoneIndex C(I), Up = Bones.GetParentBoneIndex(C); MirrorRef[C] = Up.GetInt() == INDEX_NONE ? Bones.GetRefPoseTransform(C).GetRotation() : MirrorRef[Up] * Bones.GetRefPoseTransform(C).GetRotation();
		FString Name = Ref.GetBoneName(Bones.MakeMeshPoseIndex(C).GetInt()).ToString(); if (Name.EndsWith(TEXT("_l"))) Name = Name.LeftChop(1) + TEXT("r"); else if (Name.EndsWith(TEXT("_r"))) Name = Name.LeftChop(1) + TEXT("l");
		const int32 M = Bones.GetPoseBoneIndexForBoneName(*Name); const FCompactPoseBoneIndex Other = M == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(M)); MirrorBones[I] = Other.GetInt() == INDEX_NONE ? C : Other;
	}
}

namespace SunsetAnimCost { std::atomic<int64>& Evaluate() { static std::atomic<int64> C{ 0 }; return C; } std::atomic<int64>& Update() { static std::atomic<int64> C{ 0 }; return C; } }
namespace { struct FClock { std::atomic<int64>& To; const uint64 T = FPlatformTime::Cycles64(); ~FClock() { To += int64(FPlatformTime::Cycles64() - T); } }; }

bool FSunsetAnimProxy::Evaluate(FPoseContext& Out)
{
	const FClock Clock{ SunsetAnimCost::Evaluate() };
	const FBoneContainer& Bones = Out.Pose.GetBoneContainer(); if (int32(Bones.GetSerialNumber()) != Serial || UpperMask.Num() != Bones.GetCompactPoseNumBones()) FindBones(Bones);
	float Total = 0.f;
	for (const FSunsetPoseInput::FSample& S : In.Base)
	{
		if (!S.Seq) continue;
		if (Total <= 0.f) { SampleClip(Out, S.Seq, S.Time, S.bLoop, false); Total = S.Weight; continue; }
		FPoseContext Other(Out); SampleClip(Other, S.Seq, S.Time, S.bLoop, false); Total += S.Weight;
		FAnimationPoseData A(Out); const FAnimationPoseData B(Other); FAnimationRuntime::BlendTwoPosesTogetherInPlace(A, B, 1.f - S.Weight / Total);
	}
	if (Total <= 0.f) Out.ResetToRefPose();
	for (const FSunsetPoseInput::FLayer& L : In.Layers)
	{
		FPoseContext Other(Out, L.bAdditive); SampleClip(Other, L.Seq, L.Time, L.bLoop, L.bAdditive); if (L.bMirror && !L.bAdditive) FAnimationRuntime::MirrorPose(Other.Pose, EAxis::X, MirrorBones, MirrorRef);
		if (L.bAdditive) { FAnimationPoseData A(Out); const FAnimationPoseData B(Other); FAnimationRuntime::AccumulateAdditivePose(A, B, L.Weight, AAT_LocalSpaceBase); Out.Pose.NormalizeRotations(); }
		else if (!L.bUpper) { FAnimationPoseData A(Out); const FAnimationPoseData B(Other); FAnimationRuntime::BlendTwoPosesTogetherInPlace(A, B, 1.f - L.Weight); }
		else for (const FCompactPoseBoneIndex I : Out.Pose.ForEachBoneIndex()) if (UpperMask[I.GetInt()]) Out.Pose[I].BlendWith(Other.Pose[I], L.Weight);
	}
	if (In.Snapshot > 0.f && Snap.Num()) for (const FCompactPoseBoneIndex I : Out.Pose.ForEachBoneIndex()) { const int32 M = Bones.MakeMeshPoseIndex(I).GetInt(); if (Snap.IsValidIndex(M)) Out.Pose[I].BlendWith(Snap[M], In.Snapshot); }
	if (bHasBones) Shape(Out.Pose);
	return true;
}

void FSunsetAnimProxy::Shape(FCompactPose& Pose)
{
	FEdit E{ Pose }; const FVector Fwd(0, 1, 0), Left(1, 0, 0), Up(0, 0, 1);
	if (In.HipAlpha > 0.f)
	{
		FTransform H = E.Get(Bone[Pelvis]); H.SetRotation(FQuat(Fwd, In.HipRoll * In.HipAlpha) * FQuat(Left, In.HipPitch * In.HipAlpha) * H.GetRotation()); H.SetLocation(FMath::Lerp(H.GetLocation(), In.Hip, double(In.HipAlpha))); E.Set(Bone[Pelvis], H);
	}
	const FTransform Foot[2] = { E.Get(Bone[FootL]), E.Get(Bone[FootR]) }; const FVector Ball[2] = { E.Get(Bone[BallL]).GetLocation(), E.Get(Bone[BallR]).GetLocation() };

	// hips down: crouch without a clip, landing, stairs
	if (const float Down = (In.Crouch * 34.f + In.Cower * 46.f + In.Dip) * (1.f - In.HipAlpha) - In.StepZ; Down != 0.f) { FTransform H = E.Get(Bone[Pelvis]); H.AddToTranslation(-Up * Down - Fwd * (In.Crouch * 9.f + In.Cower * 8.f)); E.Set(Bone[Pelvis], H); }
	const FQuat Lean = FQuat(Fwd, In.LeanSide) * FQuat(Left, -In.LeanFwd);
	if (!Lean.IsIdentity(1e-4f)) { FTransform H = E.Get(Bone[Pelvis]); H = H * FTransform(Lean); E.Set(Bone[Pelvis], H); }
	const float Bow = In.SpineFwd + In.Crouch * 0.42f + In.Cower * 0.75f;
	if (FMath::Abs(Bow) > 1e-3f) for (const EBone B : { Spine1, Spine2, Spine3, Spine4 }) E.Turn(Bone[B], FQuat(Left, -Bow * 0.25f));

	if (In.bFeet && !In.bSeated) PlaceFeet(Pose, Foot, Ball);

	if (FMath::Abs(In.LookYaw) + FMath::Abs(In.LookPitch) > 1e-3f)
	{
		const TPair<EBone, float> Share[] = { { Spine3, 0.10f }, { Spine5, 0.14f }, { Neck1, 0.30f }, { Head, 0.46f } };
		for (const TPair<EBone, float>& S : Share) E.Turn(Bone[S.Key], FQuat(Up, In.LookYaw * S.Value) * FQuat(Left, In.LookPitch * S.Value));
		if (In.Crouch > 0.f) E.Turn(Bone[Head], FQuat(Left, In.Crouch * 0.35f));
	}

	const float Proc = FMath::Max(In.HandsUp, In.Cower);
	if (Proc > 0.f) for (int32 H = 0; H < 2; ++H)
	{
		const double S = H ? -1. : 1.; const FVector HeadAt = E.Get(Bone[Head]).GetLocation(); const FVector Raised = HeadAt + FVector(S * 31., 7., 21.), Cover = HeadAt + FVector(S * 11., 7., 9.);
		E.Reach(Bone[H ? ArmR : ArmL], Bone[H ? ForeR : ForeL], Bone[H ? HandR : HandL], FMath::Lerp(Raised, Cover, double(In.Cower / FMath::Max(Proc, 0.01f))), FVector(S, 0.35, -0.45), Proc, nullptr);
	}
	for (int32 H = 0; H < 2; ++H)
		if (const FSunsetPoseInput::FLimb& L = In.Limbs[H]; L.Alpha > 0.f) E.Reach(Bone[H ? ArmR : ArmL], Bone[H ? ForeR : ForeL], Bone[H ? HandR : HandL], L.bOffset ? E.Get(Bone[H ? HandR : HandL]).GetLocation() + L.Pos : L.Pos, L.bOffset ? FVector::ZeroVector : L.Pole.IsZero() ? FVector(H ? -0.6 : 0.6, -0.35, -1.) : L.Pole, L.Alpha, nullptr);

	const FTransform& C = GetComponentTransform();
	HeadWorld = C.TransformPosition(E.Get(Bone[Head]).GetLocation()); HandWorld[0] = C.TransformPosition(E.Get(Bone[HandL]).GetLocation()); HandWorld[1] = C.TransformPosition(E.Get(Bone[HandR]).GetLocation());
}

/** Stride length, feet that stay where they stand, slopes and stairs; then both legs reach for the result. */
void FSunsetAnimProxy::PlaceFeet(FCompactPose& Pose, const FTransform (&Ankle)[2], const FVector (&Ball)[2])
{
	FEdit E{ Pose }; const FTransform& C = GetComponentTransform(); const float Dt = FMath::Clamp(In.Dt, 0.f, 0.1f); const FVector Up(0, 0, 1);
	const bool bJump = In.bReset || FVector::DistSquared(C.GetLocation(), LastOrigin) > FMath::Square(180.f); LastOrigin = C.GetLocation();
	const float CompYaw = float(C.Rotator().Yaw); const bool bIdle = In.Speed < 8.f;
	const float WantLock = In.bLock && In.bGrounded && In.FullBody < 0.35f && In.HipAlpha < 0.05f && In.Snapshot <= 0.f ? 1.f : 0.f; LockAlpha = bJump ? 0.f : FMath::FInterpConstantTo(LockAlpha, WantLock, Dt, 7.f);
	FVector Goal[2]; float Low = 0.f;
	for (int32 F = 0; F < 2; ++F)
	{
		FFoot& S = Feet[F]; FVector P = Ball[F];	// the ball of the foot is what stays on the ground while the heel lifts
		if (FMath::Abs(In.StrideScale - 1.f) > 0.01f && !In.MoveDir.IsZero()) P += In.MoveDir * ((P | In.MoveDir) * (In.StrideScale - 1.f));
		const FVector World = C.TransformPosition(P); const float Side = float(FMath::Frac(In.Phase - (F ? In.Strike[1] : 0.f)));
		if (bJump) { S = FFoot(); S.World = World; }
		const FVector Was = S.World; const bool bHeld = S.bDown;
		bool bDown = false;
		if (LockAlpha > 0.f && bIdle)
		{
			// standing: feet stay planted and take small steps when the body has turned or stopped away from them
			FFoot& O = Feet[1 - F];
			if (S.Step >= 0.f)
			{
				S.Step += Dt / 0.26f; const float A = FMath::SmoothStep(0.f, 1.f, FMath::Min(1.f, S.Step)); S.Offset = S.From * (1.f - A); S.YawOffset = S.YawFrom * (1.f - A);
				if (S.Step >= 1.f) { S.Step = -1.f; S.Offset = FVector::ZeroVector; S.YawOffset = 0.f; S.bDown = false; }
			}
			else
			{
				if (!S.bDown) { S.Lock = World + S.Offset; S.LockYaw = CompYaw + S.YawOffset; }
				S.Offset = S.Lock - World; S.Offset.Z = 0.; S.YawOffset = FMath::FindDeltaAngleDegrees(CompYaw, S.LockYaw); bDown = true;
				const float Off = float(S.Offset.Size2D()) + FMath::Abs(S.YawOffset) * 0.35f, Other = float(O.Offset.Size2D()) + FMath::Abs(O.YawOffset) * 0.35f;
				if (Off > 9.f && O.Step < 0.f && Off >= Other) { S.Step = 0.f; S.From = S.Offset; S.YawFrom = S.YawOffset; bDown = false; }
			}
		}
		else if (LockAlpha > 0.f && Side > 0.04f && Side < In.Stance - 0.05f)
		{
			// walking: a foot on the ground holds its place
			if (!S.bDown) { S.Lock = World + S.Offset; S.LockYaw = CompYaw + S.YawOffset; }
			S.Offset = S.Lock - World; S.Offset.Z = 0.; const double Far = S.Offset.Size2D(), Max = 13.; if (Far > Max) { S.Offset *= Max / Far; S.Lock = World + S.Offset; }
			S.YawOffset = FMath::Clamp(FMath::FindDeltaAngleDegrees(CompYaw, S.LockYaw), -28.f, 28.f); bDown = true; S.Step = -1.f;
		}
		else { const float Fade = FMath::Exp(-Dt * 13.f); S.Offset *= Fade; S.YawOffset *= Fade; S.Step = -1.f; }
		S.bDown = bDown;
		S.Ground = FMath::FInterpTo(S.Ground, In.bGrounded ? In.Ground[F] : 0.f, Dt, 16.f); S.Normal = FMath::VInterpTo(S.Normal, In.bGrounded ? In.Normal[F] : FVector::UpVector, Dt, 10.f).GetSafeNormal(1e-4, FVector::UpVector);
		const float Lift = S.Step >= 0.f ? FMath::Sin(FMath::Clamp(S.Step, 0.f, 1.f) * UE_PI) * FMath::Clamp(float(S.From.Size()) * 0.35f, 2.5f, 8.f) : 0.f;
		const FVector Held = P + C.InverseTransformVectorNoScale(S.Offset) * LockAlpha + Up * (S.Ground + Lift); Goal[F] = Held + FQuat(Up, FMath::DegreesToRadians(S.YawOffset * LockAlpha)).RotateVector(Ankle[F].GetLocation() - Ball[F]); Low = FMath::Min(Low, S.Ground);
		S.World = C.TransformPosition(Held); S.Slide = bDown && bHeld && !bJump ? float(FVector::Dist2D(S.World, Was)) : 0.f;
	}
	HipDrop = FMath::FInterpTo(HipDrop, In.bGrounded && In.HipAlpha < 0.05f ? FMath::Max(Low, -42.f) : 0.f, Dt, 11.f);
	if (FMath::Abs(HipDrop) > 0.05f) { FTransform H = E.Get(Bone[Pelvis]); H.AddToTranslation(Up * HipDrop); E.Set(Bone[Pelvis], H); }
	for (int32 F = 0; F < 2; ++F)
	{
		FFoot& S = Feet[F]; const double Out = F ? -1. : 1.; const FSunsetPoseInput::FLimb& L = In.Limbs[2 + F];
		const FQuat Tilt = FQuat::FindBetweenNormals(FVector::UpVector, C.InverseTransformVectorNoScale(S.Normal)) * FQuat(Up, FMath::DegreesToRadians(S.YawOffset * LockAlpha)); FQuat Rot = Tilt * Ankle[F].GetRotation();
		FVector Pole = FVector::ZeroVector; if (In.Crouch + In.Cower > 0.05f) Pole = FVector(Out * 0.35, 1., 0.);
		if (L.Alpha > 0.f) { Goal[F] = FMath::Lerp(Goal[F], L.Pos, L.Alpha); Pole = L.Pole.IsZero() ? FVector(Out * 0.25, 0.7, 0.7) : L.Pole; }
		E.Reach(Bone[F ? ThighR : ThighL], Bone[F ? CalfR : CalfL], Bone[F ? FootR : FootL], Goal[F], Pole, 1.f, L.Alpha > 0.5f && In.HipAlpha > 0.5f ? nullptr : &Rot);
	}
}

// ------------------------------------------------------------------ game thread
void USunsetAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation(); bResetFeet = true; LastPlace = GetSkelMeshComponent() ? GetSkelMeshComponent()->GetComponentLocation() : FVector::ZeroVector;
	if (GetWorld() && GetWorld()->IsGameWorld()) if (USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this)) L->Gaits();
}

void USunsetAnimInstance::ReadOwner()
{
	const ACharacter* C = Cast<ACharacter>(GetOwningActor()); if (!C) { if (const AActor* A = GetOwningActor()) Motion.Velocity = A->GetVelocity(); return; }
	const UCharacterMovementComponent* M = C->GetCharacterMovement();
	Motion.Velocity = M->Velocity; Motion.bGrounded = M->IsMovingOnGround() || M->MovementMode == MOVE_None; Motion.bCrouch = C->bIsCrouched;
}

void USunsetAnimInstance::NativeUpdateAnimation(float Dt)
{
	SUNSET_MEMORY("Anim");
	Super::NativeUpdateAnimation(Dt); const FClock Clock{ SunsetAnimCost::Update() };
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent(); USunsetAnimLibrary* Lib = GetWorld() && GetWorld()->IsGameWorld() ? USunsetAnimLibrary::Get(this) : nullptr; if (!Mesh || !Lib) return;
	if (FreezeLeft > 0.f) { FreezeLeft -= Dt; Dt = 0.f; }
	if (bAutoMotion) ReadOwner();
	Next = FSunsetPoseInput(); Next.Dt = Dt;
	UpdateActs(Dt); UpdateGait(Dt); UpdateBody(Dt); UpdateFeet(Dt);
	Next.bReset = bResetFeet; bResetFeet = false;
	GetProxyOnGameThread<FSunsetAnimProxy>().In = Next;
}

void USunsetAnimInstance::UpdateGait(float Dt)
{
	USunsetAnimLibrary* Lib = USunsetAnimLibrary::Get(this); const FSunsetGaits& G = Lib->Gaits(); const FSunsetClip* Stroll = WalkStyle.IsNone() ? nullptr : &Lib->Clip(WalkStyle); const FSunsetClip* Run = RunStyle.IsNone() ? nullptr : &Lib->Clip(RunStyle); if (!G.Idle.IsValid() || !G.Walk[0].IsValid() || !G.Jog[0].IsValid()) return;
	const FTransform& T = GetSkelMeshComponent()->GetComponentTransform(); const FVector Local = T.InverseTransformVectorNoScale(Motion.Velocity);	// X left, Y forward
	GroundSpeed = float(Local.Size2D());
	const bool bMoving = GroundSpeed > 6.f; if (bMoving && MoveWeight < 0.05f) Phase = FMath::FloorToDouble(Phase) + 0.42;	// start with a foot in the air
	MoveWeight = FMath::FInterpTo(MoveWeight, FMath::SmoothStep(6.f, 85.f, GroundSpeed), Dt, bMoving ? 14.f : 9.f);
	if (bMoving) { const FVector2D Want = FVector2D(Local.Y, -Local.X).GetSafeNormal(); const FVector2D Eased = FMath::Lerp(Dir, Want, 1.f - FMath::Exp(-Dt * 11.f)).GetSafeNormal(); Dir = MoveWeight < 0.1f || Eased.IsNearlyZero() ? Want : Eased; }
	CrouchWeight = FMath::FInterpConstantTo(CrouchWeight, Motion.bCrouch ? 1.f : 0.f, Dt, 4.5f); const float Cr = FMath::SmoothStep(0.f, 1.f, CrouchWeight);

	// in the air
	if (!Motion.bGrounded) { if (AirTime == 0.f) { bJumped = Motion.Velocity.Z > 120.f; } AirTime += Dt; GroundTime = 0.f; FallSpeed = FMath::Max(0.f, -float(Motion.Velocity.Z)); }
	else { if (AirTime > 0.12f) { LandTime = 0.f; if (FallSpeed > 250.f) DipRate += FMath::Min(FallSpeed * 0.28f, 330.f); } AirTime = 0.f; GroundTime += Dt; LandTime += Dt; }
	const float WantAir = !Motion.bGrounded && (AirTime > 0.09f || bJumped) ? 1.f : 0.f; AirWeight = FMath::FInterpConstantTo(AirWeight, WantAir, Dt, WantAir > 0.f ? 8.f : 7.f);

	// which clips
	struct FPick { const FSunsetClip* C; float W; }; TArray<FPick, TInlineAllocator<8>> Pick;
	const float Turn = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X)), Slot = FMath::Fmod(Turn + 360.f, 360.f) / 45.f; const int32 A = FMath::FloorToInt(Slot) % 8, B = (A + 1) % 8; float SlotMix = FMath::Frac(Slot);
	SlotMix = FMath::SmoothStep(0.15f, 0.85f, SlotMix);
	const float Jog = FMath::SmoothStep(215.f, 330.f, GroundSpeed), Sprint = G.Sprint.IsValid() && A != 3 && A != 4 ? FMath::SmoothStep(Feel::JogSpeed + 40.f, Feel::SprintSpeed - 70.f, GroundSpeed) : 0.f, Low = G.CrouchWalk.IsValid() ? Cr : 0.f;
	const auto Add = [&](const FSunsetClip& C, float W) { if (W > 0.015f && C.IsValid()) Pick.Add({ &C, W }); };
	const float Ahead = A == 0 ? 1.f - SlotMix : A == 7 ? SlotMix : 0.f, Easy = Stroll && Stroll->IsValid() ? Ahead * (1.f - FMath::SmoothStep(190.f, 235.f, GroundSpeed)) : 0.f, Own = Run && Run->IsValid() ? Ahead : 0.f;
	if (Easy > 0.f) Add(*Stroll, (1.f - Jog) * Easy * (1.f - Low)); if (Own > 0.f) Add(*Run, Jog * (1.f - Sprint) * Own * (1.f - Low));
	Add(G.Walk[A], (1.f - Jog) * (1.f - SlotMix - (A == 0 ? Easy : 0.f)) * (1.f - Low)); Add(G.Walk[B], (1.f - Jog) * (SlotMix - (A == 7 ? Easy : 0.f)) * (1.f - Low)); Add(G.Jog[A], Jog * (1.f - Sprint) * (1.f - SlotMix - (A == 0 ? Own : 0.f)) * (1.f - Low)); Add(G.Jog[B], Jog * (1.f - Sprint) * (SlotMix - (A == 7 ? Own : 0.f)) * (1.f - Low)); Add(G.Sprint, Sprint * (1.f - Low)); Add(G.CrouchWalk, Low);
	float Sum = 0.f, Speed = 0.f, Stride = 0.f, Stance = 0.f; const FPick* Best = nullptr;
	for (const FPick& P : Pick) { Sum += P.W; Speed += P.C->Speed * P.W; Stride += P.C->Stride() * P.W; Stance += P.C->Stance * P.W; if (!Best || P.W > Best->W) Best = &P; }
	if (Sum <= 0.f || !Best) return;
	Speed /= Sum; Stride /= Sum; Stance /= Sum;

	// the pace and the length of the steps share the difference to the clip's own speed, so their product always equals the ground speed
	const float Ratio = GroundSpeed / FMath::Max(1.f, Speed), Rate = FMath::Clamp(FMath::Pow(Ratio, 0.58f), 0.42f, 1.35f), Scale = FMath::Clamp(Ratio / Rate, 0.25f, 1.22f);
	const double Old = Phase; if (Motion.bGrounded) Phase = FMath::Fmod(Phase + double(Dt) * Rate * Speed / FMath::Max(20.f, Stride), 5040.);
	const float Ground = 1.f - AirWeight, Act = Next.FullBody;
	Next.Phase = Phase; Next.Strike[1] = Best->C->Strike[1]; Next.Stance = Stance; Next.Speed = GroundSpeed; Next.bGrounded = Motion.bGrounded;
	Next.StrideScale = FMath::Lerp(1.f, Scale, MoveWeight * Ground * (1.f - Act)); Next.MoveDir = FVector(-Dir.Y, Dir.X, 0.);
	if (Motion.bGrounded && MoveWeight > 0.35f && Act < 0.5f && Dt > 0.f) for (int32 F = 0; F < 2; ++F)
		if (FMath::FloorToDouble(Phase - (F ? Next.Strike[1] : 0.f)) != FMath::FloorToDouble(Old - (F ? Next.Strike[1] : 0.f))) OnFootstep.Broadcast(F, GetFootWorld(F), GroundSpeed);

	const auto Push = [&](const FSunsetClip& C, float Time, float W, bool bLoop) { if (W > 0.01f && C.IsValid()) { FSunsetPoseInput::FSample& S = Next.Base.AddDefaulted_GetRef(); S.Seq = C.Seq; S.Time = Time; S.Weight = W; S.bLoop = bLoop; } };
	IdleTime += Dt; const float Loop = FMath::Fmod(IdleTime, G.Idle.Length), Still = (1.f - MoveWeight) * Ground, LowIdle = G.CrouchIdle.IsValid() ? Cr : 0.f;
	Push(G.Idle, Loop, Still * (1.f - LowIdle), true); if (LowIdle > 0.f) Push(G.CrouchIdle, FMath::Fmod(IdleTime, G.CrouchIdle.Length), Still * LowIdle, true);
	for (const FPick& P : Pick) Push(*P.C, P.C->TimeAt(Phase), P.W / Sum * MoveWeight * Ground, true);
	if (AirWeight > 0.f)
	{
		const float Leap = bJumped ? 1.f - FMath::SmoothStep(0.35f, 0.75f, AirTime) : 0.f;
		Push(G.Jump, FMath::Min(AirTime + 0.06f, G.Jump.Length - 0.02f), AirWeight * Leap, false); Push(G.Fall, FMath::Fmod(IdleTime, G.Fall.Length), AirWeight * (1.f - Leap), true);
	}
	if (LandTime < G.Land.Length && GroundSpeed < 160.f && Motion.bGrounded) { FSunsetPoseInput::FLayer L; L.Seq = G.Land.Seq; L.Time = LandTime; L.bLoop = false; L.Weight = (1.f - FMath::SmoothStep(0.25f, 0.6f, LandTime)) * (1.f - GroundSpeed / 160.f) * (1.f - Act); if (L.Weight > 0.02f) Next.Layers.Insert(L, 0); }
	DriveWeight = FMath::FInterpConstantTo(DriveWeight, bDriving && G.Drive.IsValid() ? 1.f : 0.f, Dt, 5.f); SwimWeight = FMath::FInterpConstantTo(SwimWeight, bSwimming && G.SwimIdle.IsValid() ? 1.f : 0.f, Dt, 3.f);
	if (const float Other = FMath::Max(DriveWeight, SwimWeight); Other > 0.f)
	{
		for (FSunsetPoseInput::FSample& S : Next.Base) S.Weight *= 1.f - Other; if (Other >= 1.f) Next.Base.Reset(); const float Sit = FMath::Fmod(IdleTime, FMath::Max(0.1f, G.Drive.Length)), Rim = FMath::Clamp(Steer, -1.f, 1.f);
		if (DriveWeight > 0.f) { Push(G.Drive, Sit, DriveWeight * (1.f - FMath::Abs(Rim)), true); Push(Rim < 0.f ? G.SteerL : G.SteerR, Sit, DriveWeight * FMath::Abs(Rim), true); Next.bSeated = DriveWeight > 0.5f; }
		else { const float Fwd = G.SwimFwd.IsValid() ? FMath::SmoothStep(25.f, 90.f, GroundSpeed) : 0.f; SwimTime += Dt * FMath::Clamp(GroundSpeed / 130.f, 0.75f, 1.6f); Push(G.SwimIdle, FMath::Fmod(IdleTime, G.SwimIdle.Length), SwimWeight * (1.f - Fwd), true); Push(G.SwimFwd, FMath::Fmod(SwimTime, FMath::Max(0.1f, G.SwimFwd.Length)), SwimWeight * Fwd, true); Next.bSeated = SwimWeight > 0.5f; }
	}
	const bool bClipCrouch = Low > 0.f; Next.Crouch = Cr * (bClipCrouch && G.CrouchIdle.IsValid() ? 0.f : 1.f) * Ground * (1.f - FMath::Max(DriveWeight, SwimWeight));
}

void USunsetAnimInstance::UpdateActs(float Dt)
{
	TravelTime += Dt;
	for (int32 I = Acts.Num() - 1; I >= 0; --I)
	{
		FAct& A = Acts[I]; const float Old = A.Time; A.Time += Dt * A.Rate;
		if (A.Seq && A.Time >= A.End) { if (A.How.bLoop) A.Time = A.How.From + FMath::Fmod(A.Time - A.How.From, FMath::Max(0.05f, A.End - A.How.From)); else { A.Time = A.End; if (!A.How.bHold) A.bOut = true; } }
		if (!A.How.bLoop && !A.How.bHold && !A.bOut && A.End - A.Time < A.How.BlendOut * A.Rate) { A.bOut = true; A.OutTime = A.How.BlendOut; }
		A.Weight = A.bOut ? A.Weight - Dt / FMath::Max(0.01f, A.OutTime) : FMath::Min(1.f, A.Weight + Dt / FMath::Max(0.01f, A.How.BlendIn));
		if (A.How.bRootMotion && A.Seq && A.Time > Old) { const FVector D = A.Seq->ExtractRootMotionFromRange(Old, A.Time, FAnimExtractContext()).GetTranslation(); Travel += FVector(D.Y, A.How.bMirror ? D.X : -D.X, 0.); }
		if (A.bOut && A.Weight <= 0.f) Acts.RemoveAt(I);
	}
	for (const FAct& A : Acts)
	{
		const float W = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(A.Weight, 0.f, 1.f));
		if (!A.Seq) { if (A.Name == "HandsUp") Next.HandsUp = FMath::Max(Next.HandsUp, W); else if (A.Name == "Cower") Next.Cower = FMath::Max(Next.Cower, W); continue; }
		if (W < 0.01f) continue;
		FSunsetPoseInput::FLayer& L = Next.Layers.AddDefaulted_GetRef(); L.Seq = A.Seq; L.Time = A.How.bReverse ? A.How.From + A.End - A.Time : A.Time; L.Weight = W; L.bLoop = A.How.bLoop; L.bUpper = A.How.bUpper; L.bAdditive = A.bAdditive; L.bMirror = A.How.bMirror;
		if (!L.bUpper && !L.bAdditive) Next.FullBody = FMath::Max(Next.FullBody, W);
	}
}

void USunsetAnimInstance::UpdateBody(float Dt)
{
	const FTransform& T = GetSkelMeshComponent()->GetComponentTransform(); const float Yaw = float(T.Rotator().Yaw);
	if (Dt > 0.f)
	{
		const float Raw = FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / Dt; LastYaw = Yaw; YawRate = FMath::FInterpTo(YawRate, FMath::Clamp(Raw, -500.f, 500.f), Dt, 9.f);
		const FVector Acc = T.InverseTransformVectorNoScale((Motion.Velocity - LastVelocity) / Dt); LastVelocity = Motion.Velocity;
		Accel2 = FMath::Lerp(Accel2, FVector2D(FMath::Clamp(Acc.Y, -1800., 1800.), 0.), 1.f - FMath::Exp(-Dt * 9.f));
	}
	// a runner tilts into a curve and into his start, and sits back when he stops
	const float On = Motion.bGrounded ? 1.f - Next.FullBody : 0.25f, Run = FMath::Clamp(GroundSpeed / Feel::SprintSpeed, 0.f, 1.1f);
	const float WantSide = On * FMath::Clamp(-FMath::DegreesToRadians(YawRate) * GroundSpeed / 980.f * 0.30f, -0.24f, 0.24f), Sprinting = FMath::SmoothStep(Feel::JogSpeed + 20.f, Feel::SprintSpeed, GroundSpeed);
	const bool bOwnSprint = USunsetAnimLibrary::Get(this)->Gaits().Sprint.IsValid(); const float WantFwd = On * (FMath::Clamp(float(Accel2.X) / 1800.f, -0.75f, 1.f) * 0.17f + Run * 0.035f + (bOwnSprint ? 0.f : Sprinting * 0.13f) - 0.075f * FMath::SmoothStep(230.f, 330.f, GroundSpeed) * (1.f - Sprinting)) * FMath::Max(0.f, float(Dir.X));	// Epic's jog is made for 6 m/s; ours is calmer, so he stands more upright
	FMath::CriticallyDampedSmoothing(LeanSide, LeanSideRate, WantSide, 0.f, Dt, 0.16f); FMath::CriticallyDampedSmoothing(LeanFwd, LeanFwdRate, WantFwd, 0.f, Dt, 0.15f);
	Next.LeanSide = LeanSide; Next.LeanFwd = LeanFwd; Next.SpineFwd = LeanFwd * 0.5f;

	DipRate += (-Dip * 260.f - DipRate * 24.f) * FMath::Min(Dt, 0.033f); Dip = FMath::Clamp(Dip + DipRate * FMath::Min(Dt, 0.033f), -4.f, 38.f); Next.Dip = FMath::Abs(Dip) > 0.05f ? Dip : 0.f;

	LookAlpha = FMath::FInterpTo(LookAlpha, LookWant, Dt, 5.f);
	if (LookAlpha > 0.01f)
	{
		const FVector L = T.InverseTransformPositionNoScale(LookPoint) - FVector(0, 5, 155); const float Y = FMath::Atan2(float(-L.X), float(L.Y)), P = FMath::Atan2(float(L.Z), float(L.Size2D()));	// Y: right positive
		const float Off = FMath::Abs(Y), Reach = 1.f - FMath::SmoothStep(1.9f, 2.5f, Off), K = 1.f - FMath::Exp(-Dt * 7.f);
		LookYaw = FMath::Lerp(LookYaw, FMath::Clamp(Y, -1.15f, 1.15f) * Reach, K); LookPitch = FMath::Lerp(LookPitch, FMath::Clamp(P, -0.7f, 0.6f) * Reach, K);
		Next.LookYaw = LookYaw * LookAlpha * (1.f - Next.FullBody); Next.LookPitch = LookPitch * LookAlpha * (1.f - Next.FullBody);
	}
	HipAlpha = FMath::Clamp(HipAlpha, 0.f, 1.f); Next.HipAlpha = HipAlpha; Next.Hip = T.InverseTransformPositionNoScale(HipWorld); Next.HipPitch = HipPitch; Next.HipRoll = HipRoll;
	for (int32 I = 0; I < 4; ++I)
	{
		FLimbState& S = Limbs[I]; S.Alpha = FMath::FInterpTo(S.Alpha, S.Want, Dt, S.Ease); if (S.Want == 0.f && S.Alpha < 0.01f) S.Alpha = 0.f; if (S.Alpha <= 0.f) continue;
		FSunsetPoseInput::FLimb& L = Next.Limbs[I]; L.Alpha = S.Alpha; L.bOffset = S.bOffset; L.Pos = S.bOffset ? T.InverseTransformVectorNoScale(S.World) : T.InverseTransformPositionNoScale(S.World); L.Pole = S.Pole.IsZero() ? FVector::ZeroVector : T.InverseTransformVectorNoScale(S.Pole);
	}
	if (SnapWeight > 0.f) { SnapWeight -= Dt / SnapTime; Next.Snapshot = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(SnapWeight, 0.f, 1.f)); }
}

void USunsetAnimInstance::UpdateFeet(float Dt)
{
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent(); const FVector Place = Mesh->GetComponentLocation();
	Next.bFeet = bFeet || Next.Crouch > 0.01f || Next.Cower > 0.01f || Next.HipAlpha > 0.f; Next.bLock = bFeet;
	// a stair lifts the capsule in one frame; the hips follow smoothly
	if (Motion.bGrounded && GroundTime > 0.1f && Dt > 0.f)
	{
		const FVector D = Place - LastPlace; FVector N = FVector::UpVector; if (const ACharacter* C = Cast<ACharacter>(GetOwningActor())) if (C->GetCharacterMovement()->CurrentFloor.IsWalkableFloor()) N = C->GetCharacterMovement()->CurrentFloor.HitResult.ImpactNormal;
		const float Jump = float(D.Z - (N.Z > 0.3 ? -(N.X * D.X + N.Y * D.Y) / N.Z : 0.)); if (FMath::Abs(Jump) > 1.5f && FMath::Abs(Jump) < 60.f && D.Size2D() < 100.) StepZ = FMath::Clamp(StepZ - Jump, -34.f, 34.f);
	}
	LastPlace = Place; StepZ *= FMath::Exp(-Dt * 10.f); Next.StepZ = FMath::Abs(StepZ) > 0.05f ? StepZ : 0.f;
	if (!bGroundFeet || !bFeet || !Motion.bGrounded || Next.HipAlpha > 0.05f || !GetWorld()) return;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetFeet), false, GetOwningActor());
	for (int32 F = 0; F < 2; ++F)
	{
		const FVector W = GetProxyOnGameThread<FSunsetAnimProxy>().Feet[F].World + Motion.Velocity * Dt; FHitResult H;
		if (GetWorld()->LineTraceSingleByChannel(H, FVector(W.X, W.Y, Place.Z + 48.), FVector(W.X, W.Y, Place.Z - 48.), ECC_Visibility, Q) && !H.bStartPenetrating && H.ImpactNormal.Z > 0.6) { Next.Ground[F] = float(H.ImpactPoint.Z - Place.Z); Next.Normal[F] = H.ImpactNormal; if (FMath::Abs(Next.Ground[F]) < 0.6f) Next.Ground[F] = 0.f; }
	}
}

// ------------------------------------------------------------------ requests
int32 USunsetAnimInstance::Play(FName Name, const FSunsetPlay& How)
{
	USunsetAnimLibrary* Lib = USunsetAnimLibrary::Get(this); if (!Lib) return 0;
	const FSunsetClip& C = Lib->Clip(Name); const bool bMade = Name == "HandsUp" || Name == "Cower"; if (!C.IsValid() && !bMade) return 0;
	FAct A; A.Id = NextId++; A.Name = Name; A.Seq = C.Seq; A.How = How; A.Time = How.From; A.End = How.To > 0.f ? FMath::Min(How.To, C.Length) : C.Length; A.bAdditive = C.bAdditive; A.OutTime = How.BlendOut;
	if (!C.IsValid()) { A.How.bLoop = true; A.End = 1e6f; }
	A.Rate = How.Duration > 0.f ? (A.End - A.Time) / How.Duration : How.Rate;
	if (!A.bAdditive && !How.bUpper) for (FAct& O : Acts) if (!O.bAdditive && !O.How.bUpper && !O.bOut) { O.bOut = true; O.OutTime = FMath::Max(0.05f, How.BlendIn * 1.4f); }
	Acts.Add(A); return A.Id;
}

void USunsetAnimInstance::Stop(int32 Id, float BlendOut) { for (FAct& A : Acts) if (A.Id == Id && !A.bOut) { A.bOut = true; A.OutTime = BlendOut; } }
void USunsetAnimInstance::StopAll(float BlendOut) { for (FAct& A : Acts) { A.bOut = true; A.OutTime = BlendOut; } }
bool USunsetAnimInstance::IsPlaying(int32 Id) const { for (const FAct& A : Acts) if (A.Id == Id) return !A.bOut; return false; }
float USunsetAnimInstance::TimeOf(int32 Id) const { for (const FAct& A : Acts) if (A.Id == Id) return A.Time; return -1.f; }
float USunsetAnimInstance::LengthOf(int32 Id) const { for (const FAct& A : Acts) if (A.Id == Id) return A.End; return -1.f; }
void USunsetAnimInstance::SetRate(int32 Id, float Rate) { for (FAct& A : Acts) if (A.Id == Id) A.Rate = Rate; }

void USunsetAnimInstance::SetLimb(ESunsetLimb Limb, const FVector& World, float Alpha, const FVector& PoleWorld, float EaseSpeed) { FLimbState& S = Limbs[int32(Limb)]; if (Alpha > 0.f) { S.World = World; S.Pole = PoleWorld; S.bOffset = false; } S.Want = Alpha; S.Ease = EaseSpeed; }
void USunsetAnimInstance::ShiftLimb(ESunsetLimb Limb, const FVector& WorldOffset, float Alpha, float EaseSpeed) { SetLimb(Limb, WorldOffset, Alpha, FVector::ZeroVector, EaseSpeed); if (Alpha > 0.f) Limbs[int32(Limb)].bOffset = true; }
void USunsetAnimInstance::ReleaseLimbs() { for (FLimbState& S : Limbs) S.Want = 0.f; }
void USunsetAnimInstance::LookAt(const FVector& World, float Alpha) { if (Alpha > 0.f) LookPoint = World; LookWant = Alpha; }
void USunsetAnimInstance::SetHip(const FVector& World, float Alpha, float PitchDegrees, float RollDegrees) { HipWorld = World; HipAlpha = Alpha; HipPitch = FMath::DegreesToRadians(PitchDegrees); HipRoll = FMath::DegreesToRadians(RollDegrees); }

void USunsetAnimInstance::CapturePose(TArray<FTransform>& OutLocal, FTransform& OutPelvisWorld) const
{
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent(); OutLocal.Reset(); if (!Mesh || !Mesh->GetSkeletalMeshAsset()) return;
	const TArray<FTransform>& CS = Mesh->GetComponentSpaceTransforms(); const FReferenceSkeleton& Ref = Mesh->GetSkeletalMeshAsset()->GetRefSkeleton(); if (CS.Num() != Ref.GetNum()) return;
	OutLocal.SetNum(CS.Num()); for (int32 I = 0; I < CS.Num(); ++I) { const int32 P = Ref.GetParentIndex(I); OutLocal[I] = P == INDEX_NONE ? CS[I] : CS[I].GetRelativeTransform(CS[P]); }
	const int32 Pelvis = Ref.FindBoneIndex("pelvis"); OutPelvisWorld = Pelvis >= 0 ? CS[Pelvis] * Mesh->GetComponentTransform() : Mesh->GetComponentTransform();
}

void USunsetAnimInstance::BlendFromPose(const TArray<FTransform>& Local, const FTransform& PelvisWorld, float Seconds)
{
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent(); if (!Mesh || !Mesh->GetSkeletalMeshAsset() || !Local.Num()) return;
	FSunsetAnimProxy& P = GetProxyOnGameThread<FSunsetAnimProxy>(); P.Snap = Local; const FReferenceSkeleton& Ref = Mesh->GetSkeletalMeshAsset()->GetRefSkeleton(); const int32 Pelvis = Ref.FindBoneIndex("pelvis");
	if (P.Snap.IsValidIndex(0)) P.Snap[0] = Ref.GetRefBonePose()[0]; if (P.Snap.IsValidIndex(Pelvis)) P.Snap[Pelvis] = PelvisWorld.GetRelativeTransform(P.Snap[0] * Mesh->GetComponentTransform());
	SnapWeight = 1.f; SnapTime = FMath::Max(0.05f, Seconds); bResetFeet = true;
}

void USunsetAnimInstance::BlendFromCurrentPose(float Seconds) { TArray<FTransform> L; FTransform W; CapturePose(L, W); BlendFromPose(L, W, Seconds); }
float USunsetAnimInstance::GetFootSlide(int32 Foot) { return GetProxyOnGameThread<FSunsetAnimProxy>().Feet[Foot & 1].Slide; }
FVector USunsetAnimInstance::GetFootWorld(int32 Foot) { return GetProxyOnGameThread<FSunsetAnimProxy>().Feet[Foot & 1].World; }
FVector USunsetAnimInstance::GetHeadWorld() { return GetProxyOnGameThread<FSunsetAnimProxy>().HeadWorld; }
FVector USunsetAnimInstance::GetHandWorld(int32 Hand) { return GetProxyOnGameThread<FSunsetAnimProxy>().HandWorld[Hand & 1]; }
