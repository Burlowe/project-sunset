#include "Vehicles/SunsetVehicleManager.h"
#include "Sunset.h"
#include "Algo/IndexOf.h"
#include "Chaos/SimCallbackObject.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "PBDRigidsSolver.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsProxy/SingleParticlePhysicsProxy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Vehicles/SunsetBreakable.h"
#include "Vehicles/SunsetVehicle.h"
#include "Vehicles/SunsetVehicleFx.h"
#include "World/SunsetSky.h"
#include "AI/SunsetTraffic.h"

// ------------------------------------------------------------------------------------------------ physics thread

struct FSunsetVehicleSimInput : public Chaos::FSimCallbackInput
{
	TWeakObjectPtr<UWorld> World; TArray<TPair<Chaos::FSingleParticlePhysicsProxy*, TSharedPtr<FSunsetVehicleSim>>> Cars;
	void Reset() { Cars.Reset(); World.Reset(); }
};

/** Runs before every physics sub-step. The physics of a frame ends inside that frame, so the game thread never touches a simulation while this runs. */
class FSunsetVehicleCallback : public Chaos::TSimCallbackObject<FSunsetVehicleSimInput>
{
public:
	double Ms = 0;	// spent since the game thread last looked
private:
	virtual FName GetFNameForStatId() const override { static const FLazyName N("SunsetVehicles"); return N; }
	virtual void OnPreSimulate_Internal() override
	{
		SUNSET_MEMORY("CarsInStep");
		const FSunsetVehicleSimInput* In = GetConsumerInput_Internal(); UWorld* World = In ? In->World.Get() : nullptr; if (!World) return; const double T0 = FPlatformTime::Seconds();
		for (const auto& Car : In->Cars) if (Chaos::FRigidBodyHandle_Internal* Body = Car.Key ? Car.Key->GetPhysicsThreadAPI() : nullptr)
			if (Body->ObjectState() == Chaos::EObjectStateType::Dynamic || Body->ObjectState() == Chaos::EObjectStateType::Sleeping) Car.Value->Step(World, *Body, float(GetDeltaTime_Internal()));
		Ms += (FPlatformTime::Seconds() - T0) * 1000;
	}
};

// ------------------------------------------------------------------------------------------------ life

USunsetVehicleManager* USunsetVehicleManager::Get(const UObject* Ctx)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(Ctx, EGetWorldErrorMode::ReturnNull) : nullptr; return World ? World->GetSubsystem<USunsetVehicleManager>() : nullptr;
}

void USunsetVehicleManager::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (FPhysScene* Scene = World.GetPhysicsScene()) { PreTick = Scene->OnPhysScenePreTick.AddUObject(this, &USunsetVehicleManager::PrePhysics); Callback = Scene->GetSolver()->CreateAndRegisterSimCallbackObject_External<FSunsetVehicleCallback>(); }
	for (const auto& S : ASunsetVehicle::Catalog()) Model(S.Value);	// no hitch when the first car of a kind appears
	Fx(); WarmUp(); FindLoose(World);
}

void USunsetVehicleManager::WarmUp()
{
	TSharedPtr<const FSunsetVehicleModel> M; for (const auto& X : Models) if (!X.Value->bProto) { M = X.Value; break; } if (!M || !FxActor) return;
	for (const FName Part : { FName("Body"), FName("Interior"), FName("Wheel"), FName("Glass") }) if (UStaticMesh* const* Mesh = M->Mesh.Find(Part))
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(FxActor); C->SetStaticMesh(*Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetHiddenInGame(true); C->SetCanEverAffectNavigation(false); C->SetupAttachment(FxActor->GetRootComponent());
		for (int32 I = 0; I < C->GetNumMaterials(); ++I) if (const UMaterialInterface* Old = C->GetMaterial(I)) { const FString Path = Part == TEXT("Glass") ? FString(TEXT("/Game/Sunset/Vehicles/_Proto/MI_Glass")) : FString::Printf(TEXT("/Game/Sunset/Vehicles/Materials/%s_Dents"), *Old->GetMaterial()->GetName()); if (FPackageName::DoesPackageExist(Path)) if (UMaterialInterface* New = LoadObject<UMaterialInterface>(nullptr, *Path)) { Keep.AddUnique(New); C->SetMaterial(I, New); } }
		C->RegisterComponent();
	}
}

void USunsetVehicleManager::Stop()
{
	bEnding = true; UWorld* World = GetWorld(); FPhysScene* Scene = World ? World->GetPhysicsScene() : nullptr; if (!Scene || !Callback) return;
	Scene->OnPhysScenePreTick.Remove(PreTick); if (Scene->GetSolver()) Scene->GetSolver()->UnregisterAndFreeSimCallbackObject_External(Callback); Callback = nullptr;
}
void USunsetVehicleManager::OnWorldEndPlay(UWorld& World) { Stop(); Super::OnWorldEndPlay(World); }
void USunsetVehicleManager::Deinitialize() { Stop(); Super::Deinitialize(); }

ASunsetVehicleFx* USunsetVehicleManager::Fx()
{
	if (!FxActor && !bEnding) if (UWorld* W = GetWorld()) { FActorSpawnParameters P; P.ObjectFlags |= RF_Transient; FxActor = W->SpawnActor<ASunsetVehicleFx>(P); }
	return FxActor;
}

UPhysicalMaterial* USunsetVehicleManager::BodyMaterial()
{
	if (!BodyMat) { BodyMat = NewObject<UPhysicalMaterial>(this); BodyMat->Friction = BodyMat->StaticFriction = .28f; BodyMat->Restitution = .12f; BodyMat->bOverrideFrictionCombineMode = true; BodyMat->FrictionCombineMode = EFrictionCombineMode::Min; BodyMat->bOverrideRestitutionCombineMode = true; BodyMat->RestitutionCombineMode = EFrictionCombineMode::Min; }
	return BodyMat;
}

// ------------------------------------------------------------------------------------------------ models

static TSharedPtr<FJsonObject> ReadJson(const FString& File)
{
	FString Text; TSharedPtr<FJsonObject> O; const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / File;
	if (FPaths::FileExists(Path) && (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O))) UE_LOG(LogSunset, Warning, TEXT("Vehicle data broken: %s"), *Path);
	return O;
}

static bool ReadVector(const TSharedPtr<FJsonValue>& V, FVector& Out, double Scale)
{
	const TArray<TSharedPtr<FJsonValue>>* A; if (!V || !V->TryGetArray(A) || A->Num() < 3) return false; Out = FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) * Scale; return true;
}

/** A pose is [x,y,z] or {"pos":[..],"rot":[roll,pitch,yaw]}, at the top or inside "parts", "pivots", "positions", "wheels", "doors". */
static bool ReadPose(const FJsonObject& Root, const FString& Name, FTransform& Out)
{
	auto One = [&](const FJsonObject& O)
	{
		TSharedPtr<FJsonValue> V = O.TryGetField(Name); if (!V) return false; FVector P; if (ReadVector(V, P, 100)) { Out = FTransform(P); return true; }
		const TSharedPtr<FJsonObject>* S; if (!V->TryGetObject(S)) return false; bool b = false; for (const TCHAR* K : { TEXT("pos"), TEXT("p"), TEXT("pivot"), TEXT("hinge") }) if (ReadVector((*S)->TryGetField(K), P, 100)) { b = true; break; } if (!b) return false;
		FVector R = FVector::ZeroVector; if (!ReadVector((*S)->TryGetField(TEXT("rot")), R, 1)) ReadVector((*S)->TryGetField(TEXT("rotation")), R, 1); Out = FTransform(FRotator(R.Y, R.Z, R.X), P); return true;
	};
	if (One(Root)) return true; const TSharedPtr<FJsonObject>* S; for (const TCHAR* K : { TEXT("parts"), TEXT("pivots"), TEXT("positions"), TEXT("hinges"), TEXT("wheels"), TEXT("doors") }) if (Root.TryGetObjectField(K, S) && One(**S)) return true; return false;
}

static void ReadPoints(const FJsonObject* O, const TCHAR* Key, TArray<FVector>& Out)
{
	const TArray<TSharedPtr<FJsonValue>>* A; if (!O || !O->TryGetArrayField(Key, A) || A->IsEmpty()) return; TArray<FVector> L; FVector P;
	if ((*A)[0]->Type == EJson::Number) { if (ReadVector(O->TryGetField(Key), P, 100)) L.Add(P); } else for (auto& V : *A) { const TSharedPtr<FJsonObject>* S; if (ReadVector(V, P, 100) || (V->TryGetObject(S) && (ReadVector((*S)->TryGetField(TEXT("p")), P, 100) || ReadVector((*S)->TryGetField(TEXT("pos")), P, 100)))) L.Add(P); }
	if (L.Num()) Out = L;
}

static const FName PartNames[] = { "Body", "Glass", "Interior", "Wheel", "Caliper", "SteeringWheel", "Door_FL", "Door_FR", "Door_RL", "Door_RR", "Hood", "Trunk" };

TSharedPtr<const FSunsetVehicleModel> USunsetVehicleManager::Model(const FSunsetVehicleSpec& Spec)
{
	if (const auto* Have = Models.Find(Spec.Id)) return *Have;
	TSharedPtr<FSunsetVehicleModel> M = MakeShared<FSunsetVehicleModel>(); TSharedPtr<FSunsetVehicleTuning> T = MakeShared<FSunsetVehicleTuning>(); if (Spec.Raw) T->Read(*Spec.Raw);
	// a rebuilt car may lie in <Id>/New while the old files cannot be overwritten (import_cars.py --new); it wins, and the packaged game then has only that one
	auto Newer = [](const FString& Id) { return FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Sunset/Vehicles/%s/New/SM_%s_Body"), *Id, *Id)); };
	auto Exists = [&Newer](const FString& Id) { return Newer(Id) || FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Sunset/Vehicles/%s/SM_%s_Body"), *Id, *Id)); };
	FString Id = Spec.Id.ToString(), From; if (!Exists(Id) && Spec.Raw && Spec.Raw->TryGetStringField(TEXT("mesh_from"), From) && Exists(From)) Id = From;
	M->bProto = !Exists(Id); const FString Dir = M->bProto ? FString(TEXT("/Game/Sunset/Vehicles/_Proto/SM_Proto_")) : FString::Printf(TEXT("/Game/Sunset/Vehicles/%s/%sSM_%s_"), *Id, Newer(Id) ? TEXT("New/") : TEXT(""), *Id);
	auto Load = [&](const FString& Path) -> UStaticMesh* { UStaticMesh* S = FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr, *Path) : nullptr; if (S) Keep.AddUnique(S); return S; };
	for (const FName P : PartNames) if (UStaticMesh* S = Load(Dir + P.ToString())) M->Mesh.Add(P, S);
	if (M->bProto) { if (Spec.Class == TEXT("police")) if (UStaticMesh* S = Load(Dir + TEXT("LightBar"))) M->Mesh.Add(TEXT("LightBar"), S); if (Spec.Class == TEXT("taxi")) if (UStaticMesh* S = Load(Dir + TEXT("TaxiSign"))) M->Mesh.Add(TEXT("LightBar"), S); }
	if (!M->Mesh.Contains(TEXT("Body"))) { UE_LOG(LogSunset, Warning, TEXT("No mesh for vehicle %s, not even the fallback; using a box"), *Spec.Id.ToString()); if (UStaticMesh* S = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube"))) { Keep.AddUnique(S); M->Mesh.Add(TEXT("Box"), S); } }

	const TSharedPtr<FJsonObject> Parts = ReadJson(TEXT("vehicle_parts/") + (M->bProto ? FString(TEXT("_Proto")) : Id) + TEXT(".json")); FVector S0(4.36, 1.80, 1.44);
	if (Parts)
	{
		FVector Sz; const bool bSize = ReadVector(Parts->TryGetField(TEXT("size")), Sz, 1); if (M->bProto) { if (bSize) S0 = Sz; } else if (bSize) T->Size = Sz;
		if (!M->bProto) { double D; if (Parts->TryGetNumberField(TEXT("wheel_radius"), D)) T->WheelRadius = float(D > 2 ? D * .01 : D); if (Parts->TryGetNumberField(TEXT("wheel_width"), D)) T->WheelWidth = float(D > 2 ? D * .01 : D); }
		const TSharedPtr<FJsonObject>* Dm; if (!M->bProto && Parts->TryGetObjectField(TEXT("dims"), Dm)) { double L, W, H, C; if ((*Dm)->TryGetNumberField(TEXT("length"), L) && (*Dm)->TryGetNumberField(TEXT("width"), W) && (*Dm)->TryGetNumberField(TEXT("height"), H)) T->Size = FVector(L, W, H); if ((*Dm)->TryGetNumberField(TEXT("clearance"), C)) T->Clearance = FMath::Clamp(float(C), .12f, .4f); }
	}
	if (M->bProto) M->Scale = T->Size / S0; const FVector Sc = M->Scale, Half = T->Size * 50; T->WheelRadius = FMath::Clamp(T->WheelRadius, .15f, .7f);
	// sensible places when the art data has none
	M->Pivot.Add(TEXT("SteeringWheel"), FTransform(FRotator(66, 0, 0), FVector(38, -34, 94) * Sc)); M->Seat = { FVector(-6, -36, 60) * Sc, FVector(-6, 36, 60) * Sc, FVector(-72, -36, 62) * Sc, FVector(-72, 36, 62) * Sc };
	M->Head = { FVector(Half.X - 14, -Half.Y * .7, 62 * Sc.Z), FVector(Half.X - 14, Half.Y * .7, 62 * Sc.Z) }; M->Tail = { FVector(-Half.X + 5, -Half.Y * .7, 78 * Sc.Z), FVector(-Half.X + 5, Half.Y * .7, 78 * Sc.Z) }; M->Exhaust = { FVector(-Half.X, Half.Y * .55, 33) }; M->Bar = FVector(-10 * Sc.X, 0, Half.Z * 2 - 1);
	if (Parts)
	{
		FTransform X; for (const FName P : PartNames) if (ReadPose(*Parts, P.ToString(), X)) { X.SetLocation(X.GetLocation() * Sc); M->Pivot.Add(P, X); }
		static const TCHAR* Wn[] = { TEXT("Wheel_FL"), TEXT("Wheel_FR"), TEXT("Wheel_RL"), TEXT("Wheel_RR") }; for (int32 I = 0; I < 4; ++I) if (ReadPose(*Parts, Wn[I], X)) { const FVector P = X.GetLocation() * Sc; T->Hub[I] = FVector(P.X, P.Y, T->WheelRadius * 100); }
		const TArray<TSharedPtr<FJsonValue>>* L0; const TSharedPtr<FJsonObject>* Ob; FVector Pt; double N; FString Nm;		// the art team's lists: wheels, doors, steering wheel
		if (!M->bProto && Parts->TryGetArrayField(TEXT("wheels"), L0)) for (auto& V : *L0) if (V->TryGetObject(Ob) && ReadVector((*Ob)->TryGetField(TEXT("p")), Pt, 100)) { if ((*Ob)->TryGetNumberField(TEXT("radius"), N)) T->WheelRadius = float(N); if ((*Ob)->TryGetNumberField(TEXT("width"), N)) T->WheelWidth = float(N); T->Hub[(Pt.X > 0 ? 0 : 2) + (Pt.Y > 0 ? 1 : 0)] = Pt; }
		if (Parts->TryGetArrayField(TEXT("doors"), L0)) for (auto& V : *L0) if (V->TryGetObject(Ob) && (*Ob)->TryGetStringField(TEXT("part"), Nm) && ReadVector((*Ob)->TryGetField(TEXT("hinge")), Pt, 100)) { M->Pivot.Add(FName(*Nm), FTransform(Pt * Sc)); const int32 Di = (Nm.Contains(TEXT("_R")) ? 2 : 0) + (Nm.EndsWith(TEXT("R")) ? 1 : 0); if ((*Ob)->TryGetNumberField(TEXT("open_deg"), N)) M->DoorDeg[Di] = FMath::Abs(float(N)); }
		if (Parts->TryGetObjectField(TEXT("steering_wheel"), Ob) && ReadVector((*Ob)->TryGetField(TEXT("p")), Pt, 100)) { N = 24; (*Ob)->TryGetNumberField(TEXT("tilt"), N); M->SteerTilt = float(N); M->Pivot.Add(TEXT("SteeringWheel"), FTransform(FRotator(-N, 0, 0), Pt * Sc)); }
		if (Parts->TryGetObjectField(TEXT("driver_cam"), Ob)) ReadVector((*Ob)->TryGetField(TEXT("p")), M->DriverEye, 100); if (Parts->TryGetObjectField(TEXT("hood_cam"), Ob)) ReadVector((*Ob)->TryGetField(TEXT("p")), M->HoodEye, 100);
		TArray<FVector> Pts; ReadPoints(Parts.Get(), TEXT("head_lights"), Pts); if (Pts.Num() > 1) { M->Head.Reset(); for (const int32 S : { -1, 1 }) if (const FVector* F = Pts.FindByPredicate([S](const FVector& P) { return P.Y * S > 0; })) M->Head.Add(*F); }
		ReadPoints(Parts.Get(), TEXT("tail_lights"), M->Tail); ReadPoints(Parts.Get(), TEXT("exhausts"), M->Exhaust); Pts.Reset(); ReadPoints(Parts.Get(), TEXT("siren"), Pts); if (Pts.Num()) { M->Bar = FVector::ZeroVector; for (const FVector& P : Pts) M->Bar += P / Pts.Num(); }
		if (Parts->TryGetObjectField(TEXT("trunk"), Ob)) { if ((*Ob)->TryGetStringField(TEXT("axis"), Nm)) M->TrunkKind = Nm == TEXT("z") ? 1 : 2; if ((*Ob)->TryGetNumberField(TEXT("open_deg"), N)) M->TrunkDeg = FMath::Abs(float(N)); }
		ReadPoints(Parts.Get(), TEXT("seats"), M->Seat); if (!M->bProto && Parts->TryGetArrayField(TEXT("seats"), L0) && L0->Num()) M->Seats = L0->Num(); ReadPoints(Parts.Get(), TEXT("stand"), M->Stand); const TSharedPtr<FJsonObject>* Lo = nullptr; const FJsonObject* Lp = Parts->TryGetObjectField(TEXT("lights"), Lo) ? Lo->Get() : Parts.Get(); ReadPoints(Lp, TEXT("head"), M->Head); ReadPoints(Lp, TEXT("tail"), M->Tail); ReadPoints(Lp, TEXT("exhaust"), M->Exhaust);
		if (ReadVector(Lp->TryGetField(TEXT("bar")), Pt, 100)) M->Bar = Pt;
		if (M->bProto) { for (TArray<FVector>* A : { &M->Seat, &M->Stand, &M->Head, &M->Tail, &M->Exhaust }) for (FVector& P : *A) P *= Sc; M->Bar *= Sc; M->DriverEye *= Sc; M->HoodEye *= Sc; }
	}
	for (int32 I = M->Seat.Num(); I < 4; ++I) M->Seat.Add(FVector(-72 * Sc.X, I % 2 ? 36 : -36, 62 * Sc.Z));
	for (int32 I = M->Stand.Num(); I < 4; ++I) M->Stand.Add(FVector(M->Seat[I].X + 14, (I % 2 ? 1 : -1) * (Half.Y + 52), 0));
	const TArray<TSharedPtr<FJsonValue>>* Cs; if (Spec.Raw && Spec.Raw->TryGetArrayField(TEXT("colors"), Cs)) for (auto& C : *Cs) { FVector P; if (ReadVector(C, P, 1)) M->Paints.Add(FLinearColor(float(P.X), float(P.Y), float(P.Z))); }
	if (FVector P; Spec.Raw && ReadVector(Spec.Raw->TryGetField(TEXT("paint2")), P, 1)) M->Paint2 = FLinearColor(float(P.X), float(P.Y), float(P.Z));
	T->Derive(); M->Tune = T;

	// collision: a low box, a cabin and a round bar at each end
	// The body that meets the ground is higher than the one that meets people: a kerb must not stop a car, but somebody hit by a high one was carried along on the bonnet
	FVector Cab(-.04, .50, .97); if (Spec.Raw) ReadVector(Spec.Raw->TryGetField(TEXT("cabin")), Cab, 1);
	const auto Make = [&](double Low)
	{
		UBodySetup* B = NewObject<UBodySetup>(this); Keep.Add(B); B->CollisionTraceFlag = CTF_UseSimpleAsComplex; B->bNeverNeedsCookedCollisionData = true; const double Lx = Half.X * 2, Ly = Half.Y * 2, H = Half.Z * 2,  Mid = H * .60, Rr = FMath::Min(22.0, (Mid - Low) * .5);
		auto Box = [&](const FVector& Sz, const FVector& At) { FKBoxElem E(float(Sz.X), float(Sz.Y), float(Sz.Z)); E.Center = At; B->AggGeom.BoxElems.Add(E); }; Box(FVector(Lx - Rr * 1.7, Ly - 8, Mid - Low), FVector(0, 0, (Mid + Low) / 2)); Box(FVector(Lx * Cab.Y, Ly * .80, H * Cab.Z - Mid + 6), FVector(Lx * Cab.X, 0, (H * Cab.Z + Mid - 6) / 2));
		for (const int32 S : { -1, 1 }) { FKSphylElem E(float(Rr), float(Ly - 8 - Rr * 2)); E.Rotation = FRotator(0, 0, 90); E.Center = FVector(S * (Half.X - Rr), 0, Low + Rr); B->AggGeom.SphylElems.Add(E); }
		B->CreatePhysicsMeshes(); return B;
	};
	M->Body = Make(T->Clearance * 100 + 15); M->Skin = Make(T->Clearance * 100 + 7); M->Bounds = FBox(FVector(-Half.X, -Half.Y, 0), FVector(Half.X, Half.Y, Half.Z * 2)); Models.Add(Spec.Id, M); return M;
}

ESunsetSurface USunsetVehicleManager::SurfaceOf(UPrimitiveComponent* G, int32 Face)
{
	if (!G) return ESunsetSurface::Asphalt; if (G->ComponentTags.Num()) { if (G->ComponentHasTag(TEXT("Surface.Sand"))) return ESunsetSurface::Sand; if (G->ComponentHasTag(TEXT("Surface.Grass"))) return ESunsetSurface::Grass; if (G->ComponentHasTag(TEXT("Surface.Dirt"))) return ESunsetSurface::Dirt; if (G->ComponentHasTag(TEXT("Surface.Asphalt"))) return ESunsetSurface::Asphalt; }
	int32 Section = 0; UMaterialInterface* M = Face >= 0 ? G->GetMaterialFromCollisionFaceIndex(Face, Section) : nullptr; if (!M) M = G->GetMaterial(0); if (!M) return ESunsetSurface::Asphalt; if (const ESunsetSurface* S = Surfaces.Find(M)) return *S;
	const FString N = M->GetName(); auto Has = [&](const TCHAR* K) { return N.Contains(K); }; ESunsetSurface S = ESunsetSurface::Asphalt;
	if (!Has(TEXT("Stucco")) && !Has(TEXT("Wall")) && !Has(TEXT("Roof"))) { if (Has(TEXT("Sand")) || Has(TEXT("Beach")) || Has(TEXT("Dune"))) S = ESunsetSurface::Sand; else if (Has(TEXT("Grass")) || Has(TEXT("Lawn")) || Has(TEXT("Wild")) || Has(TEXT("Park_Green"))) S = ESunsetSurface::Grass; else if (Has(TEXT("Soil")) || Has(TEXT("Dirt")) || Has(TEXT("Mud")) || Has(TEXT("Gravel"))) S = ESunsetSurface::Dirt; }
	Surfaces.Add(M, S); return S;
}

// ------------------------------------------------------------------------------------------------ every frame

void USunsetVehicleManager::PrePhysics(FPhysScene_Chaos* Scene, float Dt)
{
	SUNSET_MEMORY("CarsBefore");
	if (!Callback || bEnding || Dt <= 0) return; const USunsetSky* Sky = GetWorld()->GetSubsystem<USunsetSky>(); const float Wet = Sky ? Sky->GetWetness() : 0;
	for (int32 I = 0; I < Cars.Num(); ++I) if (Cars[I]->Mode == ESunsetVehicleMode::Physics) WakeAhead(Cars[I], Dt);
	FSunsetVehicleSimInput* In = nullptr;
	for (ASunsetVehicle* V : Cars) if (V->Mode == ESunsetVehicleMode::Physics && V->Sim && V->Chassis && V->Chassis->BodyInstance.IsInstanceSimulatingPhysics())
	{
		if (!In) { In = Callback->GetProducerInputData_External(); In->Reset(); In->World = GetWorld(); }
		V->PrePhysics(Dt, Wet); In->Cars.Emplace(V->Chassis->BodyInstance.GetPhysicsActor(), V->Sim);
	}
}

void USunsetVehicleManager::Tick(float Dt)
{
	SUNSET_MEMORY("Cars");
	Super::Tick(Dt); if (bEnding || Dt <= 0) return; const double T0 = FPlatformTime::Seconds();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); FVector Eye = FVector::ZeroVector; if (PC && PC->PlayerCameraManager) Eye = PC->PlayerCameraManager->GetCameraLocation(); const float Now = float(GetWorld()->GetTimeSeconds());
	for (int32 I = Cars.Num() - 1; I >= 0; --I) if (Cars.IsValidIndex(I)) { ASunsetVehicle* V = Cars[I]; V->LookOwed += Dt; if (bThrift && V->LookOwed < V->LookGap()) continue; const float Owed = V->LookOwed; V->LookOwed = 0; V->Frame(Owed, Eye, Now); if (V->Mode != ESunsetVehicleMode::Parked) HitPeople(V, Owed); }
	if (FxActor) FxActor->Update(Dt, Eye); LastMs = float((FPlatformTime::Seconds() - T0) * 1000); if (Callback) { PhysicsMs = float(Callback->Ms); Callback->Ms = 0; }
}

static bool Overlap2D(const FVector& Pa, const FQuat& Qa, const FVector& Ea, const FVector& Pb, const FQuat& Qb, const FVector& Eb)
{
	const FVector2D D(Pb - Pa), A[2] = { FVector2D(Qa.GetAxisX()), FVector2D(Qa.GetAxisY()) }, B[2] = { FVector2D(Qb.GetAxisX()), FVector2D(Qb.GetAxisY()) };
	for (const FVector2D& N : { A[0], A[1], B[0], B[1] }) if (FMath::Abs(D | N) > FMath::Abs(A[0] | N) * Ea.X + FMath::Abs(A[1] | N) * Ea.Y + FMath::Abs(B[0] | N) * Eb.X + FMath::Abs(B[1] | N) * Eb.Y) return false;
	return true;
}

void USunsetVehicleManager::WakeAhead(ASunsetVehicle* V, float Dt)
{
	FVector Va = V->Chassis->GetPhysicsLinearVelocity(); const FVector P = V->GetActorLocation(), Ea = V->GetExtent(); float Speed = float(Va.Size()); const bool bPress = Speed < 40;
	if (bPress) { if (V->PressFor < .1f) return; Speed = 60; Va = V->GetActorForwardVector() * (V->Input.Throttle > 0 ? Speed : -Speed); }		// it stands bumper to bumper and somebody steps on the gas: what stands there gives way too, the stronger the longer he pushes
	const bool bCars = !bPress || (V->Driver.IsValid() && V->Driver->IsPlayerControlled()); const float Shove = Speed * .036f + V->PressFor * 13; const FQuat Q = V->GetActorQuat(); const float Ahead = Dt * 1.6f;
	if (bCars) for (int32 I = 0; I < Cars.Num(); ++I)		// bPress: who only waits behind the traffic must not take its cars off their lanes
	{
		ASunsetVehicle* B = Cars[I]; if (B == V || B->Mode == ESunsetVehicleMode::Physics || (bPress && B->Mode == ESunsetVehicleMode::Kinematic)) continue; const FVector Pb = B->GetActorLocation(); if (FMath::Abs(Pb.Z - P.Z) > 220 || FVector::DistSquared2D(P, Pb) > FMath::Square(700 + (Speed + B->KinV.Size()) * Ahead)) continue;
		if (!Overlap2D(P + Va * Ahead, Q, Ea + FVector(5, 5, 0), Pb + B->KinV * Ahead, B->GetActorQuat(), B->GetExtent())) continue;
		if (B->Mode == ESunsetVehicleMode::Kinematic) if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(B); if (B->Mode != ESunsetVehicleMode::Physics) B->SetMode(ESunsetVehicleMode::Physics);
	}
	LoosenAhead(V, Va, Ahead, Shove); const FIntPoint C(FMath::FloorToInt32(P.X / 1000), FMath::FloorToInt32(P.Y / 1000));
	for (int32 X = -1; X <= 1; ++X) for (int32 Y = -1; Y <= 1; ++Y) if (auto* L = Breakables.Find(C + FIntPoint(X, Y))) for (int32 I = L->Num() - 1; I >= 0; --I)
	{
		ASunsetBreakable* B = (*L)[I]; if (B->IsBroken() || Shove < B->Strength) continue; const FVector Pb = B->GetActorLocation(); if (FMath::Abs(Pb.Z - P.Z) > 250 || !Overlap2D(P + Va * Ahead, Q, Ea + FVector(6, 6, 0), Pb, B->GetActorQuat(), B->GetExtent())) continue;
		const FVector Lp = Q.UnrotateVector(Pb - P), Out = Q.RotateVector(FVector(0, FMath::Clamp(Lp.Y / Ea.Y, -1.0, 1.0), 0)); const float Share = B->Mass / (B->Mass + V->Tune->Mass); const FVector At(FVector(Pb.X, Pb.Y, P.Z + 55) - Va.GetSafeNormal() * B->GetExtent().X);
		B->Break(Va * (1.18f - Share) + Out * Speed * .28f + FVector(0, 0, 90 + Speed * .16f), At, V->GetDriver()); V->Chassis->AddImpulse(-Va * Share * 1.1f, NAME_None, true); V->Dent(At, Va.GetSafeNormal(), FMath::Min(46.f, Speed * .036f * (.18f + Share * 5)));
		if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnVehicleCrash.Broadcast(V, B, Speed * .036f * (.2f + Share * 3));
	}
}

/** What a car can knock over: start of the mesh name, kg, km/h it takes, kind. The first match counts. */
struct FLooseRule { const TCHAR* Name; float Mass, Strength; const TCHAR* Kind; };
static const FLooseRule LooseRules[] =
{
	{ TEXT("trash_bin"), 40, 8, TEXT("bin") }, { TEXT("trash_beach"), 16, 4, TEXT("bin") }, { TEXT("bin_wheelie"), 16, 4, TEXT("bin") }, { TEXT("oil_drum"), 25, 6, TEXT("bin") }, { TEXT("tyre_stack"), 40, 8, TEXT("bin") }, { TEXT("cooler"), 9, 3, TEXT("bin") }, { TEXT("crab_traps"), 12, 4, TEXT("bin") },
	{ TEXT("letter_box"), 14, 3, TEXT("sign") }, { TEXT("newspaper_box"), 40, 8, TEXT("bin") }, { TEXT("mailbox"), 90, 16, TEXT("bin") }, { TEXT("parking_meter"), 35, 10, TEXT("meter") }, { TEXT("hydrant"), 80, 18, TEXT("hydrant") },
	{ TEXT("sign_street"), 0, 0, nullptr }, { TEXT("sign_"), 25, 10, TEXT("sign") }, { TEXT("chalk_sign"), 8, 3, TEXT("sign") }, { TEXT("bus_stop_pole"), 30, 12, TEXT("sign") }, { TEXT("cone"), 4, 2, TEXT("cone") }, { TEXT("barrier"), 22, 5, TEXT("sign") },
	{ TEXT("cafe_table"), 12, 3, TEXT("table") }, { TEXT("table_lamp"), 1, 2, TEXT("table") }, { TEXT("patio_"), 9, 3, TEXT("table") }, { TEXT("pool_chair"), 7, 3, TEXT("table") }, { TEXT("sunlounger"), 12, 3, TEXT("table") }, { TEXT("umbrella_"), 14, 4, TEXT("table") }, { TEXT("beach_umbrella"), 6, 3, TEXT("table") }, { TEXT("picnic_table"), 45, 10, TEXT("table") }, { TEXT("bench_wood"), 40, 12, TEXT("table") },
	{ TEXT("bbq"), 26, 6, TEXT("bin") }, { TEXT("planter_agave"), 40, 9, TEXT("bin") }, { TEXT("parcel"), 5, 2, TEXT("bin") }, { TEXT("surfboards"), 14, 4, TEXT("table") }, { TEXT("bike_"), 15, 4, TEXT("table") }, { TEXT("beach_ball"), 1, 1, TEXT("cone") }, { TEXT("pallets"), 45, 9, TEXT("bin") },
	{ TEXT("fence_picket"), 26, 11, TEXT("fence") }, { TEXT("gate_picket"), 16, 7, TEXT("fence") }, { TEXT("vending_"), 220, 26, TEXT("bin") }, { TEXT("icecream_cart"), 120, 16, TEXT("bin") },
};
static FIntPoint LooseCell(const FVector& P) { return FIntPoint(FMath::FloorToInt32(P.X / 1000), FMath::FloorToInt32(P.Y / 1000)); }

void USunsetVehicleManager::FindLoose(UWorld& World)
{
	int32 N = 0;
	for (TActorIterator<AActor> It(&World); It; ++It)
	{
		TInlineComponentArray<UInstancedStaticMeshComponent*> Comps(*It);
		for (UInstancedStaticMeshComponent* C : Comps)
		{
			const UStaticMesh* M = C->GetStaticMesh(); if (!M) continue; FString Name = M->GetName(); Name.RemoveFromStart(TEXT("SM_")); Name.RemoveFromStart(TEXT("s_")); const bool bGlass = Name.RemoveFromEnd(TEXT("__glass")); const int32 R = Algo::IndexOfByPredicate(LooseRules, [&Name](const FLooseRule& L) { return Name.StartsWith(L.Name); });
			if (R == INDEX_NONE || LooseRules[R].Mass <= 0) continue;
			for (int32 I = 0; I < C->GetInstanceCount(); ++I) { FLoose L; L.Comp = C; L.Index = I; L.Rule = bGlass ? -1 : R; if (!C->GetInstanceTransform(I, L.At, true)) continue; Loose.FindOrAdd(LooseCell(L.At.GetLocation())).Add(MoveTemp(L)); ++N; }
		}
	}
	UE_LOG(LogSunset, Display, TEXT("Things a car can knock over: %d"), N);
}

static void ShowLoose(USunsetVehicleManager::FLoose& L, bool bShow)		// the numbers of the others stay as they are
{
	L.bGone = !bShow; if (UInstancedStaticMeshComponent* C = L.Comp.Get()) { FTransform T = L.At; if (!bShow) T.SetScale3D(FVector::ZeroVector); C->UpdateInstanceTransform(L.Index, T, true, true, true); }
}

void USunsetVehicleManager::PutBack(const FIntPoint& Cell, int32 Item)
{
	auto* List = Loose.Find(Cell); if (!List || !List->IsValidIndex(Item)) return; const FVector P = (*List)[Item].At.GetLocation(); ShowLoose((*List)[Item], true); for (FLoose& G : *List) if (G.bGone && G.Rule < 0 && FVector::DistSquared(G.At.GetLocation(), P) < 4) ShowLoose(G, true);
}

/** Speed: km/h that count for the strength of the things. */
void USunsetVehicleManager::LoosenAhead(ASunsetVehicle* V, const FVector& Va, float Ahead, float Speed)
{
	const FVector P = V->GetActorLocation(), Ea = V->GetExtent(); const FQuat Q = V->GetActorQuat(); const FIntPoint Cell = LooseCell(P);
	for (int32 X = -1; X <= 1; ++X) for (int32 Y = -1; Y <= 1; ++Y) if (auto* List = Loose.Find(Cell + FIntPoint(X, Y))) for (FLoose& L : *List)
	{
		if (L.bGone || L.Rule < 0) continue; const FLooseRule& R = LooseRules[L.Rule]; if (Speed < R.Strength) continue; UInstancedStaticMeshComponent* C = L.Comp.Get(); if (!C || !C->GetStaticMesh()) continue;
		const FBox B = C->GetStaticMesh()->GetBoundingBox(); const FVector Sc = L.At.GetScale3D().GetAbs(), Mid = L.At.TransformPosition(B.GetCenter()), Half = B.GetExtent() * Sc; if (Mid.Z - Half.Z > P.Z + 190 || Mid.Z + Half.Z < P.Z - 40 || !Overlap2D(P + Va * Ahead, Q, Ea + FVector(4, 4, 0), Mid, L.At.GetRotation(), Half)) continue;
		ShowLoose(L, false); for (FLoose& G : *List) if (!G.bGone && G.Rule < 0 && FVector::DistSquared(G.At.GetLocation(), L.At.GetLocation()) < 4) ShowLoose(G, false);
		if (ASunsetBreakable* T = ASunsetBreakable::Spawn(GetWorld(), C->GetStaticMesh(), L.At, R.Mass, R.Kind, Cell + FIntPoint(X, Y), int32(&L - List->GetData()))) { T->Strength = R.Strength; for (int32 I = 0; I < C->GetNumMaterials(); ++I) if (T->Mesh->GetMaterial(I) != C->GetMaterial(I)) T->Mesh->SetMaterial(I, C->GetMaterial(I)); }
	}
}

void USunsetVehicleManager::HitPeople(ASunsetVehicle* V, float Dt)
{
	const FVector Va = V->GetVelocity(); const float Speed = float(Va.Size()); if (Speed < 250) return; if (V->Mode == ESunsetVehicleMode::Kinematic && (V->bPeopleOdd = !V->bPeopleOdd)) return;	// traffic: every other frame
	const FVector E = V->GetExtent(); const FQuat Q = V->GetActorQuat(); const FVector Step = Va * (V->Mode == ESunsetVehicleMode::Kinematic ? FMath::Min(Dt * 2, .07f) : Dt);	// far traffic is looked at less often, but must not reach further ahead for that
	static TArray<FOverlapResult> Found; Found.Reset(); FCollisionQueryParams QP(SCENE_QUERY_STAT(SunsetPeople), false, V);
	if (!GetWorld()->OverlapMultiByObjectType(Found, V->GetActorLocation() + Q.GetUpVector() * E.Z + Step * .5f, Q, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeBox(FVector(E.X + 6 + Step.Size() * .5f, E.Y + 4, E.Z * .85)), QP)) return;
	for (const FOverlapResult& F : Found)
	{
		AActor* A = F.GetActor(); ISunsetDamageable* D = Cast<ISunsetDamageable>(A); if (!D || A == V->GetDriver() || Cast<ASunsetVehicle>(A) || Cast<ASunsetVehicle>(A->GetAttachParentActor()) || A->IsHidden() || D->IsDead()) continue;
		const FVector P = A->GetActorLocation(), Lp = Q.UnrotateVector(P - V->GetActorLocation()), Near(FMath::Clamp(Lp.X, -E.X, E.X), FMath::Clamp(Lp.Y, -E.Y, E.Y), 0); FVector To = Q.RotateVector(FVector(Lp.X, Lp.Y, 0) - Near).GetSafeNormal2D(); if (To.IsZero()) To = Va.GetSafeNormal2D();
		const FVector Rel = Va - A->GetVelocity(); const float Close = float(Rel | To) * .036f; if (Close < 9 || !V->Tag(A, 1.f)) continue;
		if (V->Mode == ESunsetVehicleMode::Kinematic) UE_LOG(LogSunset, Display, TEXT("[traffic] a lane car hits %s at %s with %.0f km/h, %.0f cm from its body"), *A->GetName(), *P.ToCompactString(), Close, FVector::Dist2D(P, V->GetActorLocation() + Q.RotateVector(Near)));
		FSunsetDamageEvent Ev; Ev.Type = ESunsetDamage::Vehicle; Ev.Amount = Close < 14 ? 4.f : 100.f * FMath::Pow((Close - 9) / 48.f, 1.35f); Ev.Location = P - To * 25; Ev.Causer = V; Ev.Responsible = V->GetDriver(); const float Side = FMath::Clamp(float(Lp.Y / E.Y), -1.f, 1.f);
		Ev.Impulse = Rel * .82f + Q.GetAxisY() * Side * Close * 5.f + FVector(0, 0, FMath::Min(140 + Close * 5.5f, 620.f)); D->TakeSunsetDamage(Ev); V->Chassis->BodyInstance.IsInstanceSimulatingPhysics() ? V->Chassis->AddImpulse(-To * Close * 27.8f * 75 / V->Tune->Mass * .7f, NAME_None, true) : void();
		if (Close > 30) V->Dent(P - To * 30 - FVector(0, 0, 20), Va.GetSafeNormal(), FMath::Min(34.f, Close * .45f));
		if (USunsetEvents* Es = USunsetEvents::Get(this))
		{
			Es->Sound(TEXT("body_hit"), P, FMath::Clamp(Close / 60, .25f, 1.f), V); Es->Panic(P, 2500, V); const bool bDead = D->IsDead();
			if (V->GetDriver()) Es->ReportCrime(D->IsPolice() ? (bDead ? ESunsetCrime::KilledPolice : ESunsetCrime::AssaultedPolice) : (bDead ? ESunsetCrime::KilledPedestrian : ESunsetCrime::HitPedestrian), P, V->GetDriver(), A);
		}
	}
}

void USunsetVehicleManager::Add(ASunsetBreakable* B) { const FVector P = B->GetActorLocation(); Breakables.FindOrAdd(FIntPoint(FMath::FloorToInt32(P.X / 1000), FMath::FloorToInt32(P.Y / 1000))).AddUnique(B); }
void USunsetVehicleManager::Remove(ASunsetBreakable* B) { for (auto& C : Breakables) if (C.Value.RemoveSwap(B)) return; }
