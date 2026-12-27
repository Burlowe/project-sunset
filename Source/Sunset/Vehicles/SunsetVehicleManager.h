#pragma once
#include "CoreMinimal.h"
#include "Components/PrimitiveComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "Vehicles/SunsetVehicleSim.h"
#include "SunsetVehicleManager.generated.h"

class ASunsetBreakable;
class ASunsetVehicle;
class ASunsetVehicleFx;
class UBodySetup;
class UMaterialInterface;
class UPhysicalMaterial;
class UStaticMesh;
struct FSunsetVehicleSpec;

/** Collision body of a car: a few rounded primitives, so that it slides along walls and over kerbs instead of catching them. */
UCLASS()
class USunsetChassis : public UPrimitiveComponent
{
	GENERATED_BODY()
public:
	void Use(UBodySetup* InSetup, const FBox& InBounds) { Setup = InSetup; Local = InBounds; }
	virtual UBodySetup* GetBodySetup() override { return Setup; }
	virtual FBoxSphereBounds CalcBounds(const FTransform& T) const override { return FBoxSphereBounds(Local.IsValid ? Local : FBox(FVector(-10), FVector(10))).TransformBy(T); }
private:
	UPROPERTY(Transient) TObjectPtr<UBodySetup> Setup; FBox Local = FBox(ForceInit);
};

/** Everything the cars of one model share. */
struct FSunsetVehicleModel
{
	TSharedPtr<const FSunsetVehicleTuning> Tune;
	TMap<FName, UStaticMesh*> Mesh; TMap<FName, FTransform> Pivot;	// by part name, cm
	TArray<FVector> Seat, Stand, Head, Tail, Exhaust; FVector Bar = FVector::ZeroVector, Scale = FVector::OneVector, DriverEye = FVector(-20, -36, 118), HoodEye = FVector(55, 0, 118); float DoorDeg[4] = { 64, 64, 60, 60 };
	int32 Seats = 4, TrunkKind = 0; float TrunkDeg = 66;	// 0 lifts up, 1 swings to the side (hinge on the left), 2 folds down
	float SteerTilt = -1;							// 0 or more: art mesh, stands upright facing back, turned by roll
	TArray<FLinearColor> Paints; FLinearColor Paint2 = FLinearColor(0, 0, 0, 0); UBodySetup* Body = nullptr; UBodySetup* Skin = nullptr; FBox Bounds = FBox(ForceInit); bool bProto = false;
};

/** Owns the list of cars, runs their physics on the physics thread and their visuals after it, and knows who is about to be hit. */
UCLASS()
class SUNSET_API USunsetVehicleManager : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetVehicleManager* Get(const UObject* WorldContext);
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void OnWorldEndPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetVehicleManager, STATGROUP_Tickables); }

	void Add(ASunsetVehicle* V) { Cars.AddUnique(V); }
	void Remove(ASunsetVehicle* V) { Cars.RemoveSwap(V); }
	void Add(ASunsetBreakable* B);
	void Remove(ASunsetBreakable* B);
	const TArray<ASunsetVehicle*>& All() const { return Cars; }
	/** Bins, signs, fences and so on stand in the town as instances. A car that is fast enough turns the one it reaches into an ASunsetBreakable. */
	struct FLoose { TWeakObjectPtr<class UInstancedStaticMeshComponent> Comp; int32 Index = 0, Rule = -1; FTransform At; bool bGone = false; };		// Rule -1: the glass of the thing beside it
	int32 NumLoose() const { int32 N = 0; for (const auto& L : Loose) N += L.Value.Num(); return N; }
	const TMap<FIntPoint, TArray<FLoose>>& GetLoose() const { return Loose; }
	/** A thing that lay about long enough stands in its place again, as an instance like before. */
	void PutBack(const FIntPoint& Cell, int32 Item);
	TSharedPtr<const FSunsetVehicleModel> Model(const FSunsetVehicleSpec& Spec);
	ASunsetVehicleFx* Fx();
	UPhysicalMaterial* BodyMaterial();
	/** Asphalt, sand or grass, from the ground's component tag ("Surface.Sand") or the name of the material under the wheel. */
	ESunsetSurface SurfaceOf(UPrimitiveComponent* Ground, int32 Face);
	/** Cost of the last frame, ms: game thread update, and car simulation on the physics thread. */
	float LastMs = 0, PhysicsMs = 0;
	/** For measuring only: false looks at every car in every frame. */
	bool bThrift = true;

private:
	TArray<ASunsetVehicle*> Cars; TMap<FIntPoint, TArray<ASunsetBreakable*>> Breakables; TMap<FName, TSharedPtr<const FSunsetVehicleModel>> Models; TMap<TWeakObjectPtr<UMaterialInterface>, ESunsetSurface> Surfaces;
	UPROPERTY() TArray<TObjectPtr<UObject>> Keep; UPROPERTY() TObjectPtr<ASunsetVehicleFx> FxActor; UPROPERTY() TObjectPtr<UPhysicalMaterial> BodyMat;
	class FSunsetVehicleCallback* Callback = nullptr; FDelegateHandle PreTick; bool bEnding = false;
	void PrePhysics(class FPhysScene_Chaos* Scene, float Dt);
	/** Cars and street furniture that a fast car reaches in the next moment wake up before the bodies touch. */
	void WakeAhead(ASunsetVehicle* V, float Dt);
	void HitPeople(ASunsetVehicle* V, float Dt);
	TMap<FIntPoint, TArray<FLoose>> Loose; void FindLoose(UWorld& World); void LoosenAhead(ASunsetVehicle* V, const FVector& Va, float Ahead, float Speed);
	void Stop();
	/** Has the shaders of a dented car ready before the first crash. */
	void WarmUp();
};
