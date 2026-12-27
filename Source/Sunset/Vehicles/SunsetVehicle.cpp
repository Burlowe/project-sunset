#include "Vehicles/SunsetVehicle.h"
#include "Sunset.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Physics/PhysicsInterfaceCore.h"
#include "Player/SunsetCharacter.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficDriver.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Vehicles/SunsetVehicleFx.h"
#include "Vehicles/SunsetVehicleManager.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetVehicle"

// ------------------------------------------------------------------------------------------------ catalog

const TMap<FName, FSunsetVehicleSpec>& ASunsetVehicle::Catalog()
{
	static TMap<FName, FSunsetVehicleSpec> Map; static bool bRead = false;
	if (!bRead)
	{
		bRead = true; FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/vehicles.json");
		if (FFileHelper::LoadFileToString(Text, *Path) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root)
		{
			const TSharedPtr<FJsonObject>* Base = nullptr; Root->TryGetObjectField(TEXT("_default"), Base);
			for (const auto& Pair : Root->Values)
			{
				const FString Key(Pair.Key); const TSharedPtr<FJsonObject>* O; if (Key.StartsWith(TEXT("_")) || !Pair.Value->TryGetObject(O)) continue;
				TSharedPtr<FJsonObject> Row = MakeShared<FJsonObject>(); if (Base) for (const auto& V : (*Base)->Values) Row->Values.Add(V.Key, V.Value); for (const auto& V : (*O)->Values) Row->Values.Add(V.Key, V.Value);
				FSunsetVehicleSpec S; S.Id = FName(*Key); S.Raw = Row; FString V;
				if (Row->TryGetStringField(TEXT("name"), V)) S.Name = FText::FromString(V);
				if (Row->TryGetStringField(TEXT("class"), V)) S.Class = FName(*V);
				Row->TryGetNumberField(TEXT("price"), S.Price); S.MeshFolder = FString::Printf(TEXT("/Game/Sunset/Vehicles/%s/"), *S.Id.ToString()); Map.Add(S.Id, S);
			}
		}
		else UE_LOG(LogSunset, Warning, TEXT("Vehicle data missing or broken: %s"), *Path);
	}
	return Map;
}

const FSunsetVehicleSpec* ASunsetVehicle::FindSpec(FName Model) { return Catalog().Find(Model); }

const TArray<ASunsetVehicle*>& ASunsetVehicle::All(const UWorld* World)
{
	static const TArray<ASunsetVehicle*> None; const USunsetVehicleManager* M = World ? World->GetSubsystem<USunsetVehicleManager>() : nullptr; return M ? M->All() : None;
}

ASunsetVehicle* ASunsetVehicle::Spawn(UWorld* World, FName ModelId, const FTransform& OnRoad, ESunsetVehicleMode InMode, const FLinearColor* Paint)
{
	const FSunsetVehicleSpec* S = FindSpec(ModelId); if (!World || !S) return nullptr;
	const FTransform At(OnRoad.GetRotation(), OnRoad.GetLocation());
	ASunsetVehicle* V = World->SpawnActorDeferred<ASunsetVehicle>(StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn); if (!V) return nullptr;
	V->Spec = *S; V->Mode = InMode; V->bPolice = S->Class == TEXT("police");
	const bool bLivery = V->bPolice || S->Class == TEXT("taxi");	// their doors carry a painted livery: the rest must match
	if (Paint && !bLivery) V->PaintColor = *Paint; else if (USunsetVehicleManager* M = USunsetVehicleManager::Get(World)) if (const auto Md = M->Model(*S); Md->Paints.Num()) V->PaintColor = Md->Paints[FMath::RandHelper(Md->Paints.Num())];
	V->FinishSpawning(At); return V;
}

// ------------------------------------------------------------------------------------------------ construction

ASunsetVehicle::ASunsetVehicle()
{
	PrimaryActorTick.bCanEverTick = false; AutoPossessAI = EAutoPossessAI::Disabled; bUseControllerRotationYaw = false; SetCanBeDamaged(false);
	Chassis = CreateDefaultSubobject<USunsetChassis>(TEXT("Chassis")); RootComponent = Chassis; Chassis->SetMobility(EComponentMobility::Movable); Chassis->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly); Chassis->SetCollisionObjectType(ECC_Vehicle);
	Chassis->SetCollisionResponseToAllChannels(ECR_Ignore); for (const ECollisionChannel C : { ECC_WorldStatic, ECC_WorldDynamic, ECC_Vehicle, ECC_PhysicsBody, ECC_Destructible }) Chassis->SetCollisionResponseToChannel(C, ECR_Block);
	Chassis->SetGenerateOverlapEvents(false); Chassis->SetCanEverAffectNavigation(false); Chassis->BodyInstance.bNotifyRigidBodyCollision = true; Chassis->BodyInstance.LinearDamping = 0; Chassis->BodyInstance.AngularDamping = 0; Chassis->bApplyImpulseOnDamage = false;
	Hull = CreateDefaultSubobject<USunsetChassis>(TEXT("Hull")); Hull->SetupAttachment(Chassis); Hull->SetCollisionEnabled(ECollisionEnabled::QueryOnly); Hull->SetCollisionObjectType(ECC_Vehicle); Hull->SetCollisionResponseToAllChannels(ECR_Ignore);
	for (const ECollisionChannel C : { ECC_Pawn, ECC_Visibility, ECC_Vehicle, ECC_GameTraceChannel1 }) Hull->SetCollisionResponseToChannel(C, ECR_Block); Hull->SetGenerateOverlapEvents(false); Hull->SetCanEverAffectNavigation(false); Hull->CanCharacterStepUpOn = Chassis->CanCharacterStepUpOn = ECB_No;
}

void ASunsetVehicle::BeginPlay()
{
	Super::BeginPlay(); if (Spec.Id.IsNone()) if (const FSunsetVehicleSpec* S = FindSpec(TEXT("meridian"))) Spec = *S;
	Build(); if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->Add(this);
}
void ASunsetVehicle::EndPlay(const EEndPlayReason::Type Reason) { if (USunsetVehicleManager* M = USunsetVehicleManager::Get(this)) M->Remove(this); Super::EndPlay(Reason); }

UStaticMeshComponent* ASunsetVehicle::AddPart(FName Part, const FTransform& At, USceneComponent* Parent)
{
	UStaticMesh* const* Mesh = Shared->Mesh.Find(Part); if (!Mesh) return nullptr;
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, MakeUniqueObjectName(this, UStaticMeshComponent::StaticClass(), Part)); C->SetStaticMesh(*Mesh); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetGenerateOverlapEvents(false); C->SetCanEverAffectNavigation(false); C->bAffectDistanceFieldLighting = false;
	C->SetupAttachment(Parent ? Parent : Chassis.Get()); C->SetRelativeTransform(At); C->SetCustomPrimitiveDataVector3(0, At.GetLocation() / Shared->Scale); C->bEvaluateWorldPositionOffset = false; C->bUseAttachParentBound = true; C->RegisterComponent(); Meshes.Add(C);
	MeshHeight.Add(FMath::RoundToInt32(At.GetLocation().Z / Shared->Scale.Z)); Dress(C, MeshHeight.Last());
	return C;
}

/** Parts at another height need their own instance: the art shader fades dust with the height above the road. */
void ASunsetVehicle::Dress(UStaticMeshComponent* C, int32 High)
{
	for (int32 I = 0; I < C->GetNumMaterials(); ++I)
	{
		UMaterialInterface* Base = C->GetMaterial(I); if (!Base) continue; UMaterialInstanceDynamic* Mid = nullptr; for (int32 K = 0; K < Mids.Num(); ++K) if (Mids[K]->Parent == Base && MidHeight[K] == High) { Mid = Mids[K]; break; }
		if (!Mid) { Mid = UMaterialInstanceDynamic::Create(Base, this); Mid->SetScalarParameterValue(TEXT("PartZ"), High * .01f); Mids.Add(Mid); MidHeight.Add(High); const FString N = Base->GetName(); MidKind.Add(N.Contains(TEXT("Siren_R")) ? 1 : N.Contains(TEXT("Siren_B")) ? 2 : N == TEXT("Car_Paint") || N == TEXT("MI_Paint") ? 4 : N == TEXT("Car_Paint2") ? 8 : 0); } C->SetMaterial(I, Mid);
	}
}

void ASunsetVehicle::Build()
{
	USunsetVehicleManager* M = USunsetVehicleManager::Get(this); if (!M || bBuilt) return; Shared = M->Model(Spec); Tune = Shared->Tune; bBuilt = true;
	Sim = MakeShared<FSunsetVehicleSim>(); Sim->Tune = Tune; Sim->IgnoreActor = GetUniqueID(); Sim->Reset(0);
	for (USunsetChassis* C : { Chassis.Get(), Hull.Get() }) { C->Use(C == Hull ? Shared->Skin : Shared->Body, Shared->Bounds); C->SetPhysMaterialOverride(M->BodyMaterial()); C->RecreatePhysicsState(); C->UpdateBounds(); } Chassis->OnComponentHit.AddDynamic(this, &ASunsetVehicle::OnBodyHit);
	const FVector Sc = Shared->Scale; auto At = [&](FName P) { const FTransform* T = Shared->Pivot.Find(P); FTransform X = T ? *T : FTransform::Identity; X.SetScale3D(Sc); return X; };
	AddPart(TEXT("Body"), FTransform(FQuat::Identity, FVector::ZeroVector, Sc)); if (UStaticMeshComponent* Bx = AddPart(TEXT("Box"), FTransform(FQuat::Identity, FVector(0, 0, Tune->Size.Z * 60), Tune->Size * FVector(1, 1, .8)))) Bx->SetVisibility(true);
	GlassMesh = AddPart(TEXT("Glass"), FTransform(FQuat::Identity, FVector::ZeroVector, Sc)); if (GlassMesh) GlassMesh->SetCastShadow(false);
	if (UStaticMeshComponent* I = AddPart(TEXT("Interior"), FTransform(FQuat::Identity, FVector::ZeroVector, Sc))) { I->SetCastShadow(false); I->SetCullDistance(7000); }
	SteerMesh = AddPart(TEXT("SteeringWheel"), At(TEXT("SteeringWheel"))); if (SteerMesh) { SteerMesh->SetCastShadow(false); SteerMesh->SetCullDistance(4000); }
	static const FName PanelNames[] = { "Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Trunk" }; Panels.SetNum(6); for (int32 I = 0; I < 6; ++I) { Panels[I].C = AddPart(PanelNames[I], At(PanelNames[I])); Panels[I].Pivot = At(PanelNames[I]).GetLocation(); }
	AddPart(TEXT("LightBar"), FTransform(FQuat::Identity, Shared->Bar, FVector(1)));
	const float Wr = Tune->WheelRadius; FVector Ws(1); if (Shared->bProto) Ws = FVector(Wr / .335f, Tune->WheelWidth / .225f, Wr / .335f);
	WheelMesh.SetNum(4); for (int32 I = 0; I < 4; ++I) { WheelMesh[I] = AddPart(TEXT("Wheel"), FTransform(FQuat::Identity, Tune->Hub[I], Ws)); if (WheelMesh[I]) WheelMesh[I]->SetCustomPrimitiveDataVector3(0, FVector(0, 0, 3000)); }
	CaliperMesh.SetNum(4); for (int32 I = 0; I < 4; ++I) CaliperMesh[I] = AddPart(TEXT("Caliper"), FTransform(FQuat::Identity, Tune->Hub[I]));
	Dust = .09f * FMath::Square(FMath::FRand()); PushLook(); PlaceWheels();
	SetBodies(false); const ESunsetVehicleMode Want = Mode; Mode = ESunsetVehicleMode::Parked; if (Want != Mode) SetMode(Want);
}

/** Mass, centre of gravity and inertia come from the data, not from the collision shapes. */
void ASunsetVehicle::ApplyMass()
{
	Chassis->SetMassOverrideInKg(NAME_None, Tune->Mass); const FVector Com(Tune->Hub[2].X + Tune->ArmR * 100, 0, Tune->CgHeight * 100), I = Tune->Moi * 10000;
	FPhysicsCommand::ExecuteWrite(Chassis->BodyInstance.GetPhysicsActor(), [&](const FPhysicsActorHandle& A) { FPhysicsInterface::SetMassSpaceInertiaTensor_AssumesLocked(A, I); FPhysicsInterface::SetComLocalPose_AssumesLocked(A, FTransform(Com)); });
}

// ------------------------------------------------------------------------------------------------ modes and motion

FVector ASunsetVehicle::GetVelocity() const { return Mode == ESunsetVehicleMode::Physics && bBuilt ? Chassis->GetPhysicsLinearVelocity() : KinV; }
float ASunsetVehicle::GetSpeedKmh() const { return float(GetVelocity() | GetActorForwardVector()) * 0.036f; }
float ASunsetVehicle::GetRpm01() const
{
	if (!IsEngineOn()) return 0; if (Mode == ESunsetVehicleMode::Physics) return FMath::Clamp(State.Rpm / Tune->RpmMax, 0.f, 1.f);
	const float V = FMath::Abs(GetSpeedKmh()) / Tune->TopKmh * 5; return .13f + (V < .02f ? 0 : .16f + .24f * FMath::Frac(V));	// traffic: a plausible hum
}

/** A simulated body must not feel people (it would stop at them like at a pole), so a second, query-only hull stands in for it. Cars that are only moved need one body. */
void ASunsetVehicle::SetBodies(bool bSimulated)
{
	Hull->SetAbsolute(!bSimulated, !bSimulated, !bSimulated);	// without a job it does not travel along either
	const ECollisionResponse R = bSimulated ? ECR_Ignore : ECR_Block; for (const ECollisionChannel C : { ECC_Pawn, ECC_Visibility, ECC_GameTraceChannel1 }) Chassis->SetCollisionResponseToChannel(C, R);
	Chassis->SetCollisionEnabled(bSimulated ? ECollisionEnabled::PhysicsOnly : ECollisionEnabled::QueryAndPhysics); Hull->SetCollisionEnabled(bSimulated ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
}

void ASunsetVehicle::SetMode(ESunsetVehicleMode NewMode)
{
	if (!bBuilt) { Mode = NewMode; return; } if (NewMode == Mode) return;
	PressFor = 0; const FVector V = GetVelocity(); const ESunsetVehicleMode Old = Mode; const float YawRate = Old == ESunsetVehicleMode::Kinematic ? KinSteer : 0; Mode = NewMode; RestTime = 0; bBrakeKin = false;
	if (NewMode == ESunsetVehicleMode::Physics)
	{
		Sim->Reset(float(V | GetActorForwardVector()) * .01f, FMath::DegreesToRadians(State.SteerDeg)); State = Sim->Out; for (auto& K : GroundKey) K = FGroundKey();
		SetBodies(true); Chassis->SetSimulatePhysics(true); ApplyMass(); Chassis->SetPhysicsLinearVelocity(V); Chassis->SetPhysicsAngularVelocityInRadians(FVector(0, 0, YawRate)); Chassis->WakeRigidBody(); CrashCooldown = 0; Input.bBrakeHold = Old == ESunsetVehicleMode::Parked;
	}
	else
	{
		if (Old == ESunsetVehicleMode::Physics) { Chassis->SetSimulatePhysics(false); SetBodies(false); }
		KinV = NewMode == ESunsetVehicleMode::Kinematic ? V : FVector::ZeroVector; KinTime = -1; KinRot = GetActorRotation(); KinLean = KinLeanV = KinDive = KinDiveV = KinSteer = KinLift = 0; KinTilt = FQuat::Identity; FMemory::Memzero(KinGround); State.Skid = 0; for (auto& T : Trail) T.bOn = false;
	}
}

void ASunsetVehicle::MoveKinematic(const FVector& RoadPos, const FRotator& Rot, const FVector& Velocity, float SteerDeg, bool bBraking)
{
	if (!bBuilt) { SetActorLocationAndRotation(RoadPos, Rot); return; } if (Mode == ESunsetVehicleMode::Physics) return; if (Mode == ESunsetVehicleMode::Parked) SetMode(ESunsetVehicleMode::Kinematic);
	const float Now = float(GetWorld()->GetTimeSeconds()), Dt = KinTime < 0 ? 0 : FMath::Clamp(Now - KinTime, 0.f, .1f); const FQuat Qr = Rot.Quaternion(); const float V = float(Velocity | Qr.GetForwardVector()) * .01f; KinTime = Now;
	if (Dt > 1e-4f)
	{
		const float Ax = FMath::Clamp((V - float(KinV | Qr.GetForwardVector()) * .01f) / Dt, -12.f, 8.f), Yr = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(float(KinRot.Yaw), float(Rot.Yaw))) / Dt, Ay = FMath::Clamp(V * Yr, -9.f, 9.f); KinSteer = FMath::Clamp(Yr, -2.f, 2.f);
		KinDiveV += ((-Ax * .0042f - KinDive) * 70 - KinDiveV * 8) * Dt; KinDive = FMath::Clamp(KinDive + KinDiveV * Dt, -.04f, .05f); KinLeanV += ((Ay * .0075f - KinLean) * 60 - KinLeanV * 7) * Dt; KinLean = FMath::Clamp(KinLean + KinLeanV * Dt, -.07f, .07f);
		const float R = Tune->WheelRadius; for (FSunsetWheelOut& W : State.Wheel) { W.Omega = V / R; W.Spin = FMath::Fmod(W.Spin + W.Omega * Dt, UE_TWO_PI); }
	}
	KinV = Velocity; KinRot = Rot; bBrakeKin = bBraking; State.SteerDeg = FMath::FInterpTo(State.SteerDeg, SteerDeg, Dt, 10.f); State.Wheel[0].Steer = State.Wheel[1].Steer = FMath::DegreesToRadians(State.SteerDeg);
	const bool bNear = EyeDist < 90;
	++KinCall; const bool bWheels = EyeDist < 35 || (bNear && KinCall % 3 == 0);
	if (EyeDist < 30 || (EyeDist < 60 && (KinCall & 1)))		// feel the road: one wheel per call
	{
		const int32 I = KinWheel = (KinWheel + 1) & 3; const FVector P = RoadPos + Qr.RotateVector(FVector(Tune->Hub[I].X, Tune->Hub[I].Y, 0)); FHitResult H; FCollisionQueryParams QP(SCENE_QUERY_STAT(SunsetKinWheel), false, this); FCollisionResponseContainer RC(ECR_Ignore); RC.SetResponse(ECC_WorldStatic, ECR_Block);
		KinGround[I] = GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 70), P - FVector(0, 0, 70), ECC_GameTraceChannel2, QP, FCollisionResponseParams(RC)) && !H.bStartPenetrating ? float(H.ImpactPoint.Z - P.Z) : 0;
	}
	else if (!bNear) FMemory::Memzero(KinGround);
	const float* G = KinGround; const float Lift = (G[0] + G[1] + G[2] + G[3]) * .25f, Pt = FMath::Clamp((G[0] + G[1] - G[2] - G[3]) * .5f / (Tune->Wheelbase * 100), -.3f, .3f), Rl = FMath::Clamp((G[1] + G[3] - G[0] - G[2]) * .5f / (Tune->Track * 100), -.3f, .3f);
	KinTilt = Dt > 0 ? FMath::QInterpTo(KinTilt, FQuat(FVector::RightVector, -Pt) * FQuat(FVector::ForwardVector, Rl), Dt, 11.f) : KinTilt; KinLift = FMath::FInterpTo(KinLift, Lift, Dt, 13.f);
	if (bWheels) { for (int32 I = 0; I < 4; ++I) State.Wheel[I].Compress = float(Tune->Hub[I].X * KinDive - Tune->Hub[I].Y * KinLean) * .01f; PlaceWheels(true); }	// the move below carries them along
	SetActorLocationAndRotation(RoadPos + FVector(0, 0, KinLift), Qr * KinTilt * FQuat(FVector::RightVector, KinDive) * FQuat(FVector::ForwardVector, KinLean)); Chassis->ComponentVelocity = Velocity;
}

void ASunsetVehicle::PlaceWheels(bool bCarried)
{
	const FQuat Flip(FVector::UpVector, UE_PI); auto Put = [bCarried](USceneComponent* C, const FVector& P, const FQuat& Q) { if (bCarried) { C->SetRelativeLocation_Direct(P); C->SetRelativeRotation_Direct(Q.Rotator()); } else C->SetRelativeLocationAndRotation(P, Q); };
	for (int32 I = 0; I < WheelMesh.Num(); ++I) if (UStaticMeshComponent* C = WheelMesh[I])
	{
		const FSunsetWheelOut& W = State.Wheel[I]; const FQuat Turned(FVector::UpVector, W.Steer), Side = I & 1 ? Flip : FQuat::Identity; const FVector P = Tune->Hub[I] + FVector(0, 0, W.Compress * 100);
		Put(C, P, Turned * FQuat(FVector::RightVector, FMath::Fmod(W.Spin, UE_TWO_PI)) * Side); if (CaliperMesh[I] && EyeDist < 40) Put(CaliperMesh[I], P, Turned * Side);
	}
	if (SteerMesh && EyeDist < 40) if (const FTransform* T = Shared->Pivot.Find(TEXT("SteeringWheel"))) Put(SteerMesh, T->GetLocation(), T->GetRotation() * (Shared->SteerTilt >= 0 ? FRotator(0, 0, State.SteerDeg * 7.5f).Quaternion() : FQuat(FVector::UpVector, FMath::DegreesToRadians(State.SteerDeg * 7.5f))));
}

void ASunsetVehicle::SetDriveInput(float Throttle, float Steer, bool bHandbrake) { Input.Throttle = FMath::Clamp(Throttle, -1.f, 1.f); Input.Steer = FMath::Clamp(Steer, -1.f, 1.f); if (bHandbrake && !Input.bHandbrake && Driver.IsValid() && Driver->IsPlayerControlled()) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("handbrake"), GetActorLocation(), .8f, this); Input.bHandbrake = bHandbrake; InputAge = 0; if (Mode == ESunsetVehicleMode::Parked && FMath::Abs(Throttle) > .02f && !IsWrecked()) SetMode(ESunsetVehicleMode::Physics); }

/** The world team's sea height as soon as it exists; no water until then. */
template <class T> static float WaterAt(const T* Sky, const FVector& P) { if constexpr (requires { Sky->GetWaterHeight(P); }) return Sky ? float(Sky->GetWaterHeight(P)) : -1e9f; else return -1e9f; }

void ASunsetVehicle::PrePhysics(float Dt, float Wet)
{
	InputAge += Dt; bEngineOn = !IsWrecked() && (Driver.IsValid() || InputAge < 1.f); if (InputAge > 1.f && !Driver.IsValid()) { Input.Throttle = Input.Steer = 0; Input.bHandbrake = false; }
	Input.bPush = (PushLeft -= Dt) > 0; Input.bEngine = bEngineOn; Input.Wet = Wet; Input.WaterZ = WaterAt(USunsetSky::Get(this), GetActorLocation()); if (State.Flood > .35f && !IsWrecked()) Drown(); Input.Power = Health > .5f ? 1.f : FMath::Lerp(.55f, 1.f, Health * 2); Input.Pull = Health < .5f ? (.5f - Health) * (GetUniqueID() & 1 ? .035f : -.035f) : 0; Input.bFine = EyeDist < 35; Sim->Control = Input;
}

float ASunsetVehicle::LookGap() const
{
	if (Mode == ESunsetVehicleMode::Physics || EyeDist < 40 || bBurning || bSiren || Health < .5f) return 0;
	return Mode == ESunsetVehicleMode::Kinematic ? (EyeDist > 110 ? .06f : EyeDist > 60 ? .03f : 0) : Driver.IsValid() || Turn ? 0 : .12f;
}

void ASunsetVehicle::Frame(float Dt, const FVector& Eye, float Now)
{
	const float Dist = float(FVector::Dist(Eye, GetActorLocation())) * .01f; EyeDist = Dist; CrashCooldown -= Dt; ScrapeCooldown -= Dt;
	// set down somewhere (spawn, retry, a script): two bodies that overlap are pushed apart hard, and that is no accident
	const FVector Spot = GetActorLocation(); if (FVector::DistSquared(Spot, LastSpot) > FMath::Square(200 + GetVelocity().Size() * Dt * 2)) CalmUntil = Now + .6f; LastSpot = Spot;
	if (Mode == ESunsetVehicleMode::Physics)
	{
		State = Sim->Out; Sim->Out.Crash = FVector::ZeroVector; USunsetVehicleManager* M = USunsetVehicleManager::Get(this);
		for (int32 I = 0; I < 4; ++I) if (const FSunsetWheelOut& W = State.Wheel[I]; W.bGround && (GroundKey[I].Face != W.Face || GroundKey[I].C != W.Ground)) { GroundKey[I].C = W.Ground; GroundKey[I].Face = W.Face; Input.Surface[I] = M->SurfaceOf(W.Ground.Get(), W.Face); }
		// a jump in speed counts as a crash once the engine confirms a contact (somebody may also have set the speed by script)
		if (State.Crash.SizeSquared() > FMath::Max(1.7, PendCrash.SizeSquared())) { PendCrash = State.Crash; PendFrom = State.CrashFrom; PendAge = 0; }
		if (Now < CalmUntil) PendCrash = FVector::ZeroVector;
		if (!PendCrash.IsZero())
		{
			if (Now - HitTime < .15f && CrashCooldown <= 0)		// seconds, not frames: a second blow must count at 144 fps as it does at 30
			{
				AActor* Other = HitActor.Get(); if (!Other) for (ASunsetVehicle* V : All(GetWorld())) if (V != this && FVector::DistSquared(V->GetActorLocation(), HitAt) < FMath::Square(300.0)) { Other = V; break; }
				const FVector D = PendCrash, Before = PendFrom; PendCrash = FVector::ZeroVector; Crash(D, Before, Other, HitAt);
			}
			else if ((PendAge += Dt) > .16f) PendCrash = FVector::ZeroVector;
		}
		HitForce = 0; if (Dist < 160) PlaceWheels(); PressFor = FMath::Abs(Input.Throttle) > .3f && InputAge < .5f && !Input.bHandbrake && GetVelocity().SizeSquared() < 40 * 40 ? PressFor + Dt : 0;
		// nobody drives and it stands: sleep
		const bool bStill = !Driver.IsValid() && FMath::Abs(Input.Throttle) < .02f && (InputAge > 1 || Input.bHandbrake) && GetVelocity().SizeSquared() < 60 && Chassis->GetPhysicsAngularVelocityInRadians().SizeSquared() < .004f; RestTime = bStill ? RestTime + Dt : 0; if (RestTime > 1.6f) SetMode(ESunsetVehicleMode::Parked);
	}
	else if (Mode == ESunsetVehicleMode::Kinematic) bEngineOn = !IsWrecked(); else bEngineOn = Driver.IsValid() && !IsWrecked();
	UpdatePanels(Dt); UpdateLamps(Dt, Dist, Now); if (Dist < 220) UpdateEffects(Dt, Dist);
	if (bBurning && !IsWrecked()) { Health -= Dt * .011f; if (Health <= 0) { Health = .001f; Explode(); } }
}

// ------------------------------------------------------------------------------------------------ people

void ASunsetVehicle::SetDriver(APawn* NewDriver)
{
	if (Driver == NewDriver) return; Driver = NewDriver; bHeadManual = false; bHorn = false; Input.Throttle = Input.Steer = 0; Input.bHandbrake = false; if (!NewDriver) { InputAge = 9; return; }
	if (Mode == ESunsetVehicleMode::Kinematic && NewDriver->IsPlayerControlled()) if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(this);
	if (Mode == ESunsetVehicleMode::Parked || (Mode == ESunsetVehicleMode::Kinematic && NewDriver->IsPlayerControlled())) SetMode(ESunsetVehicleMode::Physics); Input.bBrakeHold = false; DeadFor = HungFor = PressFor = 0;
	if (NewDriver->IsPlayerControlled()) if (USunsetTrafficDriver* D = FindComponentByClass<USunsetTrafficDriver>()) D->DestroyComponent();		// the one before him no longer steers
}

void ASunsetVehicle::KeepAlive(APawn* By, float Dt)
{
	if (!bBuilt || IsWrecked() || !By || Dt <= 0) return; const float Gas = Input.Throttle; if (Driver.Get() != By) { SetDriver(By); Input.Throttle = Gas; }
	if (Mode != ESunsetVehicleMode::Physics) { if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(this); if (Mode != ESunsetVehicleMode::Physics) SetMode(ESunsetVehicleMode::Physics); Input.bBrakeHold = false; }
	if (USunsetTrafficDriver* D = FindComponentByClass<USunsetTrafficDriver>()) D->DestroyComponent();
	if (FMath::Abs(Gas) < .3f || Input.bHandbrake || GetVelocity().SizeSquared() > 30 * 30) { DeadFor = HungFor = 0; return; }
	float Spin = 0; for (const FSunsetWheelOut& W : State.Wheel) Spin = FMath::Max(Spin, FMath::Abs(W.Omega));
	DeadFor = Spin < .25f ? DeadFor + Dt : 0; if (DeadFor > .9f) { Revive(); DeadFor = -1.5f; return; }
	HungFor = State.Grounded < 2 && !IsFlipped() ? HungFor + Dt : 0; if (HungFor > 1.6f) { HungFor = -1; Chassis->AddImpulse(FVector(0, 0, 230) + GetActorForwardVector() * (Gas > 0 ? 160 : -160), NAME_None, true); }		// it sits on something with its wheels in the air
}

/** Seen once: gas for 70 s, no wheel turned. The body gets a new physics state, and whatever stands in it lets go. */
void ASunsetVehicle::Revive()
{
	USunsetVehicleManager* M = USunsetVehicleManager::Get(this); UE_LOG(LogSunset, Display, TEXT("[car] %s at %s did not answer the gas: mode %d, simulating %d, awake %d, collision %d, known %d, grounded %d, gear %d, engine %d, brake hold %d, health %.2f; made anew"), *Spec.Id.ToString(), *GetActorLocation().ToCompactString(), int32(Mode), Chassis->IsSimulatingPhysics(), Chassis->IsAnyRigidBodyAwake(), int32(Chassis->GetCollisionEnabled()), M && M->All().Contains(this), State.Grounded, State.Gear, bEngineOn, Input.bBrakeHold, Health);
	if (M) M->Add(this); Chassis->SetSimulatePhysics(false); SetBodies(false); Mode = ESunsetVehicleMode::Parked; KinV = FVector::ZeroVector; for (USunsetChassis* C : { Chassis.Get(), Hull.Get() }) C->RecreatePhysicsState();
	SetActorLocation(GetActorLocation() + FVector(0, 0, 4), false, nullptr, ETeleportType::TeleportPhysics); SetMode(ESunsetVehicleMode::Physics); Input.bBrakeHold = false;
}

int32 ASunsetVehicle::NumSeats() const { return Shared ? Shared->Seats : 4; }
FTransform ASunsetVehicle::GetSeatTransform(int32 Seat) const { const FVector P = Shared && Shared->Seat.IsValidIndex(Seat) ? Shared->Seat[Seat] : FVector(0, Seat % 2 ? 36 : -36, 55); return FTransform(P) * FTransform(GetActorQuat(), GetActorLocation()); }

FVector ASunsetVehicle::GetDriverEye() const { return Shared ? Shared->DriverEye : FVector(-20, -36, 118); }
FVector ASunsetVehicle::GetHoodEye() const { return Shared ? Shared->HoodEye : FVector(55, 0, 118); }

bool ASunsetVehicle::GetDoorStand(int32 Seat, FTransform& Out) const
{
	const FVector L = Shared && Shared->Stand.IsValidIndex(Seat) ? Shared->Stand[Seat] : FVector(20, Seat % 2 ? 150 : -150, 0); FVector P = GetActorTransform().TransformPosition(L); const float Yaw = float(GetActorRotation().Yaw) + (Seat % 2 ? -90 : 90); FCollisionQueryParams QP(SCENE_QUERY_STAT(SunsetDoor), false, this); if (Driver.IsValid()) QP.AddIgnoredActor(Driver.Get());
	FHitResult H; const FCollisionObjectQueryParams World = FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_WorldStatic) | ECC_TO_BITFIELD(ECC_WorldDynamic)); const bool bFloor = GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0, 0, 110), P - FVector(0, 0, 160), World, QP); if (bFloor && !H.bStartPenetrating) P = H.ImpactPoint;
	Out = FTransform(FRotator(0, Yaw, 0), P); FCollisionObjectQueryParams Solid = World; Solid.AddObjectTypesToQuery(ECC_Vehicle);
	const FVector Door = GetActorTransform().TransformPosition(FVector(L.X, L.Y * .72, 95)); FHitResult Way; const bool bWall = GetWorld()->LineTraceSingleByObjectType(Way, Door, P + FVector(0, 0, 95), Solid, QP);
	return bFloor && !bWall && !GetWorld()->OverlapAnyTestByObjectType(P + FVector(0, 0, 102), FQuat::Identity, Solid, FCollisionShape::MakeCapsule(28, 82), QP);
}

void ASunsetVehicle::SetDoor(int32 Seat, float Open)
{
	if (!Panels.IsValidIndex(Seat) || Seat > 3) return; if (Seat > 1 && !Panels[Seat].C) Seat -= 2;	// two doors for four seats
	FPanel& P = Panels[Seat]; Open = FMath::Clamp(Open, 0.f, 1.f); const float Old = P.Open; P.Want = P.Open = Open; P.Speed = 0;
	if ((Old <= .01f) != (Open <= .01f)) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(Open > .01f ? TEXT("car_door_open") : TEXT("car_door"), GetActorTransform().TransformPosition(P.Pivot), .8f, this);
}

bool ASunsetVehicle::CanInteract(const APawn* By) const { return !IsWrecked() && !bBurning && Driver.Get() != By && FMath::Abs(GetSpeedKmh()) < 25; }
FText ASunsetVehicle::GetInteractionText(const APawn* By) const
{
	if (IsFlipped()) return LOCTEXT("Upright", "Arabayı çevir"); if (bPlayerOwned) return LOCTEXT("EnterOwn", "Aracına bin"); if (Driver.IsValid() || Mode == ESunsetVehicleMode::Kinematic) return LOCTEXT("Steal", "Aracı ele geçir"); if (bPolice) return LOCTEXT("EnterPolice", "Polis aracına bin"); return LOCTEXT("Enter", "Araca bin");
}
void ASunsetVehicle::Interact(APawn* By) { if (ASunsetCharacter* C = Cast<ASunsetCharacter>(By)) C->EnterVehicle(this); }

// ------------------------------------------------------------------------------------------------ switches and lamps

void ASunsetVehicle::SetHeadlights(bool bOn) { bHeadManual = true; bHeadWish = bOn; }
void ASunsetVehicle::SetSiren(bool bOn) { bSiren = bOn; }
void ASunsetVehicle::SetHorn(bool bOn) { bHorn = bOn && !IsWrecked(); }
void ASunsetVehicle::SetTurnSignal(int32 Side) { Turn = Side; }

void ASunsetVehicle::PushUpright(const AActor* By)
{
	if (IsWrecked() || GetActorUpVector().Z > .45f) return; if (Mode != ESunsetVehicleMode::Physics) SetMode(ESunsetVehicleMode::Physics); PushLeft = 2.6f; RestTime = 0; InputAge = 0;
	Input.Steer = By && ((By->GetActorLocation() - GetActorLocation()) | FVector(GetActorForwardVector().Y, -GetActorForwardVector().X, 0)) > 0 ? -1.f : 1.f; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("metal_clang"), GetActorLocation(), .5f, this);
}
void ASunsetVehicle::SetPaint(const FLinearColor& Color)
{
	PaintColor = Color; const bool bBurnt = Soot > .5f; const FLinearColor Black(.012f, .011f, .010f);
	for (int32 I = 0; I < Mids.Num(); ++I)		// liveries and second colours keep their own
	{
		UMaterialInstanceDynamic* M = Mids[I]; const bool bSecond = MidKind[I] == 8 && Shared && Shared->Paint2.A > 0; if (!bBurnt && MidKind[I] != 4 && !bSecond) continue; const FLinearColor C = bBurnt ? Black : bSecond ? Shared->Paint2 : Color;
		M->SetVectorParameterValue(TEXT("Paint"), C); M->SetVectorParameterValue(TEXT("PaintColor"), C); M->SetVectorParameterValue(TEXT("Color2"), C * .28f); if (bBurnt) { M->SetScalarParameterValue(TEXT("Coat"), 0); M->SetScalarParameterValue(TEXT("Rough"), .9f); M->SetVectorParameterValue(TEXT("Tint"), FLinearColor(.015f, .013f, .012f)); }
	}
}

void ASunsetVehicle::PushLook()
{
	for (UMaterialInstanceDynamic* M : Mids) M->SetScalarParameterValue(TEXT("Dirt"), Soot > .5f ? .12f : Dust); SetPaint(PaintColor); for (float& L : Lamp) L = -1; PushDents();
}

/** The art team's masters have no dents (and stay cheap). A car that is hit changes to copies that do: Tools/vehicle/dent_masters.py makes them. */
void ASunsetVehicle::UseDentedMaterials()
{
	if (bDentedLook) return; bDentedLook = true; TMap<UMaterialInterface*, UMaterialInstanceDynamic*> New;
	for (TObjectPtr<UMaterialInstanceDynamic>& Mid : Mids)
	{
		const UMaterial* Master = Mid->GetMaterial(); const FString Path = Master ? FString::Printf(TEXT("/Game/Sunset/Vehicles/Materials/%s_Dents"), *Master->GetName()) : FString(); if (Path.IsEmpty() || !FPackageName::DoesPackageExist(Path)) continue;
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *Path)) { UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(M, this); D->K2_CopyMaterialInstanceParameters(Mid); New.Add(Mid, D); Mid = D; }
	}
	if (New.Num()) for (UStaticMeshComponent* C : Meshes) if (C) for (int32 I = 0; I < C->GetNumMaterials(); ++I) if (UMaterialInstanceDynamic** D = New.Find(C->GetMaterial(I))) C->SetMaterial(I, *D);
}

void ASunsetVehicle::SetParam(int32 Slot, float Value)
{
	static const FName Names[] = { "Head", "Brake", "Reverse", "TurnL", "TurnR", "Siren", "Damage", "Burn" }; if (FMath::Abs(Lamp[Slot] - Value) < .004f) return;
	Lamp[Slot] = Value; for (UMaterialInstanceDynamic* M : Mids) M->SetScalarParameterValue(Names[Slot], Value);
}

void ASunsetVehicle::UpdateLamps(float Dt, float Dist, float Now)
{
	const bool bWreck = IsWrecked(), bLive = bEngineOn && !bWreck; const USunsetSky* Sky = USunsetSky::Get(this);
	bHeadOn = bLive && (bHeadManual ? bHeadWish : Sky && Sky->LampsOn()); const bool bBrakeLamp = bLive && (Mode == ESunsetVehicleMode::Kinematic ? bBrakeKin : State.Braking > .04f), bBlink = FMath::Fmod(Now + float(GetUniqueID() % 7) * .1f, .72f) < .38f;
	SetParam(0, bHeadOn ? 1 : 0); SetParam(1, bBrakeLamp ? 1 : 0); SetParam(2, bLive && Mode == ESunsetVehicleMode::Physics && State.Gear < 0 ? 1 : 0); SetParam(3, !bWreck && bBlink && (Turn == -1 || Turn == 2) ? 1 : 0); SetParam(4, !bWreck && bBlink && Turn > 0 ? 1 : 0); SetParam(5, bSiren && !bWreck ? 1 : 0); SetParam(6, Soot > .5f ? .35f : FMath::RoundToFloat((1 - Health) * 40) / 40); SetParam(7, Soot);

	const bool bMine = Driver.IsValid() && Driver->IsPlayerControlled(); if (bMine && Turn && bBlink != bTick) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(bBlink ? TEXT("indicator_on") : TEXT("indicator_off"), GetActorLocation(), 1.f, this); bTick = bBlink;

	// real light only near the camera
	const bool bSpot = bHeadOn && (bMine || Dist < 48);
	if (bSpot && HeadLamps.IsEmpty()) for (const FVector& P : Shared->Head)
	{
		USpotLightComponent* L = NewObject<USpotLightComponent>(this); L->SetupAttachment(Chassis); L->SetMobility(EComponentMobility::Movable); L->SetRelativeLocationAndRotation(P + FVector(14, 0, 2), FRotator(-5.5f, P.Y > 0 ? 2.5f : -2.5f, 0)); L->bUseInverseSquaredFalloff = false; L->LightFalloffExponent = 2.6f; L->IntensityUnits = ELightUnits::Unitless; L->Intensity = 16; L->AttenuationRadius = 6500;	// lux, nearly even over the distance: a real lamp's cut-off keeps the road close to the car from glaring
		L->InnerConeAngle = 3; L->OuterConeAngle = 29; L->bUseTemperature = true; L->Temperature = 5400; L->SourceRadius = 5; L->SetCastShadows(false); L->VolumetricScatteringIntensity = .5f; L->RegisterComponent(); HeadLamps.Add(L);
	}
	for (int32 I = 0; I < HeadLamps.Num(); ++I)
	{
		bool bBroken = false; for (int32 D = 0; D < DentCount; ++D) if (DentAt[D].W > 3.2f && FVector::Dist(FVector(DentAt[D]) * Shared->Scale, Shared->Head[I]) < DentDir[D].W * .8f) bBroken = true;
		const bool bShow = bSpot && !bBroken && (bMine || I == 0 || Dist < 22); if (HeadLamps[I]->IsVisible() != bShow) HeadLamps[I]->SetVisibility(bShow); if (const float Lux = bMine ? 34.f : 16.f; HeadLamps[I]->Intensity != Lux) HeadLamps[I]->SetIntensity(Lux); if (bShow && HeadLamps[I]->CastShadows != uint32(bMine)) HeadLamps[I]->SetCastShadows(bMine);
	}
	const bool bBar = bSiren && !bWreck && Dist < 110;
	if (bBar && BarLamps.IsEmpty()) for (int32 I = 0; I < 2; ++I)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(Chassis); L->SetMobility(EComponentMobility::Movable); L->IntensityUnits = ELightUnits::Candelas; L->Intensity = 0; L->AttenuationRadius = 1900; L->LightColor = I ? FColor(20, 70, 255) : FColor(255, 14, 8); L->SetCastShadows(false); L->SourceRadius = 8; L->RegisterComponent(); BarLamps.Add(L);
	}
	auto Beat = [Now](int32 I) { const float A = FMath::Frac(Now * 2.1f + I * .5f); return A < .5f && FMath::Frac(A * 6) >= .25f; };	// three quick flashes left, three right
	if (const int32 Want = bSiren && !bWreck ? int32(Beat(0)) + 2 * int32(Beat(1)) : 0; Want != Flash && Dist < 400) { Flash = Want; for (int32 I = 0; I < Mids.Num(); ++I) if (MidKind[I] & 3) Mids[I]->SetScalarParameterValue(TEXT("Siren"), Flash & MidKind[I] ? 1 : 0); }
	for (int32 I = 0; I < BarLamps.Num(); ++I)
	{
		if (BarLamps[I]->IsVisible() != bBar) BarLamps[I]->SetVisibility(bBar); if (!bBar) continue;
		const bool bFlash = Beat(I); const float Sweep = Now * 6.5f + I * UE_PI;	// the same beat as the lenses, wandering round the bar
		BarLamps[I]->SetRelativeLocation(Shared->Bar + FVector(FMath::Cos(Sweep) * 55, (I ? -45 : 45) + FMath::Sin(Sweep) * 50, 34)); BarLamps[I]->SetIntensity(bFlash ? 260 : 8);
	}
}

#undef LOCTEXT_NAMESPACE
