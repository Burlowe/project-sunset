#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Core/SunsetInterfaces.h"
#include "Vehicles/SunsetVehicleSim.h"
#include "SunsetVehicle.generated.h"

class ASunsetCharacter;
class ASunsetVehicle;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USpotLightComponent;
class USunsetChassis;
class UStaticMeshComponent;
struct FSunsetVehicleModel;

/** One row of Content/Data/vehicles.json. */
struct FSunsetVehicleSpec
{
	FName Id;					// "meridian", "strix", "ridgeback", "police", "taxi", ...
	FText Name;					// brand and model shown to the player
	FName Class;				// sedan, sport, suv, van, taxi, police, pickup, hatch
	int32 Price = 0;			// 0: not for sale
	FString MeshFolder;			// /Game/Sunset/Vehicles/<Id>/
	TSharedPtr<class FJsonObject> Raw;	// tuning values, read by the vehicle code
};

/** Every car in the game: driven by the player, by police, by traffic, or parked. Owner: Vehicles folder. */
UCLASS()
class SUNSET_API ASunsetVehicle : public APawn, public ISunsetInteractable, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetVehicle();

	/** The only way to make a car. Feet: the point on the road under the middle of the car. Null if the model is unknown. */
	static ASunsetVehicle* Spawn(UWorld* World, FName Model, const FTransform& OnRoad, ESunsetVehicleMode Mode = ESunsetVehicleMode::Parked, const FLinearColor* Paint = nullptr);
	static const TMap<FName, FSunsetVehicleSpec>& Catalog();
	static const FSunsetVehicleSpec* FindSpec(FName Model);

	const FSunsetVehicleSpec& GetSpec() const { return Spec; }
	/** Every car in this world right now, without a search. */
	static TArray<ASunsetVehicle*> GetAll(const UWorld* World) { return All(World); }
	/** The same without a copy. Do not spawn or destroy cars while walking over it. */
	static const TArray<ASunsetVehicle*>& All(const UWorld* World);

	// --- driving: whoever drives (player, police, traffic) calls this every frame
	/** Throttle -1..1 (negative brakes, then reverses), Steer -1..1 (right positive). */
	virtual void SetDriveInput(float Throttle, float Steer, bool bHandbrake);
	/** Signed speed along the nose. */
	virtual float GetSpeedKmh() const;
	virtual int32 GetGear() const { return State.Gear; }		// -1 reverse, 0 neutral
	virtual float GetRpm01() const;
	virtual float GetThrottle() const { return Input.Throttle; }	// what the driver asks for now, -1..1
	virtual float GetSkid01() const { return Mode == ESunsetVehicleMode::Physics ? State.Skid : 0.f; }		// 0 rolling, 1 all tyres sliding: smoke and squeal
	virtual bool IsHornOn() const { return bHorn; }
	virtual bool IsSirenOn() const { return bSiren; }
	virtual bool AreHeadlightsOn() const { return bHeadOn; }

	virtual void SetMode(ESunsetVehicleMode NewMode);
	ESunsetVehicleMode GetMode() const { return Mode; }
	/** Kinematic mode: the traffic system places the car. Wheels turn and steer by themselves from this. Pos is the road point under the car. */
	virtual void MoveKinematic(const FVector& RoadPos, const FRotator& Rot, const FVector& Velocity, float SteerDeg, bool bBraking);

	// --- people
	virtual void SetDriver(APawn* NewDriver);
	/** The player calls this every frame while he drives: whatever happened to the car, it answers the gas again. */
	void KeepAlive(APawn* By, float Dt);
	APawn* GetDriver() const { return Driver.Get(); }
	virtual int32 NumSeats() const;
	/** Where a person sits: hip point, facing forward. Attach with the seated pose. */
	virtual FTransform GetSeatTransform(int32 Seat) const;
	/** Where to stand to open that seat's door. False if a wall blocks it. */
	virtual bool GetDoorStand(int32 Seat, FTransform& Out) const;
	/** Door swing 0..1, for enter and exit. */
	virtual void SetDoor(int32 Seat, float Open);

	// --- state
	/** 1 new, 0 wrecked. */
	virtual float GetHealth01() const { return Health; }
	virtual void SetHealth01(float H);
	/** Clears dents, broken lights and glass. */
	virtual void Repair();
	virtual bool IsWrecked() const { return Health <= 0.f; }
	virtual void SetPaint(const FLinearColor& Color);
	FLinearColor GetPaint() const { return PaintColor; }
	virtual void SetHeadlights(bool bOn);
	virtual void SetSiren(bool bOn);
	virtual void SetHorn(bool bOn);
	virtual void SetTurnSignal(int32 Side);			// -1 left, 0 off, 1 right, 2 hazard

	/** Belongs to the player: entering is no theft, the garage can fetch it. */
	bool bPlayerOwned = false;
	bool bPolice = false;
	/** A mission holds this car: do not despawn it. */
	bool bKeep = false;

	// --- interfaces
	virtual bool CanInteract(const APawn* By) const override;
	virtual FText GetInteractionText(const APawn* By) const override;
	virtual void Interact(APawn* By) override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation() + FVector(0, 0, 70); }
	virtual float GetInteractionRadius() const override { return 330.f; }
	virtual int32 GetInteractionPriority() const override { return 5; }
	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) override;
	virtual bool IsDead() const override { return IsWrecked(); }
	virtual bool IsPolice() const override { return bPolice; }

	// --- more state for camera, sound, police and tests
	/** Wheels, slip, rpm, drift, contact: the last physics frame. */
	const FSunsetVehicleOut& GetState() const { return State; }
	const FSunsetVehicleTuning& GetTuning() const { return *Tune; }
	/** Chase camera wishes of this model: distance cm, height cm, extra field of view at top speed, side offset cm. */
	FVector4f GetCameraTuning() const { return Tune->Camera; }
	/** Points for a view from the driver's eyes or over the hood, in the car's space, cm. */
	FVector GetDriverEye() const; FVector GetHoodEye() const;
	float GetSteer01() const { return FMath::Clamp(State.SteerDeg / 30.f, -1.f, 1.f); }
	bool IsEngineOn() const { return bEngineOn && !IsWrecked(); }
	bool IsBurning() const { return bBurning; }
	bool IsFlipped() const { return GetActorUpVector().Z < .3f; }
	/** 0..1 for each panel: doors by seat, 4 hood, 5 trunk. */
	float GetPanelOpen(int32 Panel) const { return Panels.IsValidIndex(Panel) ? Panels[Panel].Open : 0.f; }
	bool IsPanelLost(int32 Panel) const { return Panels.IsValidIndex(Panel) && Panels[Panel].bLost; }
	int32 NumDents() const { return DentCount; }
	/** Pushes a dent into the body at a world point. Speed: strength of the hit in km/h. */
	void Dent(const FVector& At, const FVector& Direction, float Speed);
	/** A collision: Delta is the velocity change in m/s that the car felt. */
	void Crash(const FVector& Delta, const FVector& Before, AActor* Other, const FVector& At);
	/** Water in the engine: dead for good, without a bang. */
	void Drown();
	/** Somebody on foot turns the car from its roof or side back onto its wheels, away from himself. */
	void PushUpright(const AActor* By);
	/** The engine blows up now. */
	void Explode();
	/** Half size of the body, cm. */
	FVector GetExtent() const { return Tune->Size * 50.0; }
	virtual FVector GetVelocity() const override;
	virtual void Tick(float DeltaSeconds) override {}	// the vehicle manager updates every car in one pass

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	FSunsetVehicleSpec Spec;
	ESunsetVehicleMode Mode = ESunsetVehicleMode::Parked;
	TWeakObjectPtr<APawn> Driver;
	FLinearColor PaintColor = FLinearColor(0.4f, 0.01f, 0.008f);
	float Health = 1.f;

private:
	friend class USunsetVehicleManager;
	struct FPanel { TObjectPtr<UStaticMeshComponent> C = nullptr; FVector Pivot = FVector::ZeroVector; float Open = 0, Want = 0, Swing = 0, Speed = 0; bool bLoose = false, bLost = false; int32 Hits = 0; };

	UPROPERTY() TObjectPtr<USunsetChassis> Chassis;		// the simulated body
	UPROPERTY() TObjectPtr<USunsetChassis> Hull;		// what people, traces and cameras meet
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Meshes;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Mids; TArray<int32> MidHeight, MeshHeight; TArray<uint8> MidKind; float Dust = .1f; int32 Flash = 0;
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> HeadLamps;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> BarLamps;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> WheelMesh;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> CaliperMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> SteerMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GlassMesh;
	TArray<FPanel> Panels;

	TSharedPtr<const FSunsetVehicleModel> Shared; TSharedPtr<const FSunsetVehicleTuning> Tune = MakeShared<FSunsetVehicleTuning>(); TSharedPtr<FSunsetVehicleSim> Sim;
	FSunsetVehicleControl Input; FSunsetVehicleOut State;
	bool bBuilt = false, bEngineOn = false, bHorn = false, bSiren = false, bHeadOn = false, bHeadManual = false, bHeadWish = false, bBurning = false, bBrakeKin = false, bGlassGone = false, bRestPending = false, bPeopleOdd = false, bDentedLook = false, bCracked = false, bTick = false;
	float DeadFor = 0, HungFor = 0, PressFor = 0;	// gas and no answer; gas on its belly; gas and it stands against something
	void Revive();
	int32 Turn = 0, DentCount = 0; float PushLeft = 0, InputAge = 9, RestTime = 0, CrashCooldown = 0, SmokeDebt = 0, WreckAge = 0, BurnAge = 0, EyeDist = 0, ScrapeCooldown = 0, KinLean = 0, KinLeanV = 0, KinDive = 0, KinDiveV = 0, KinSteer = 0, KinLift = 0;	// EyeDist: metres to the camera
	FVector KinV = FVector::ZeroVector, PanelV = FVector::ZeroVector; FRotator KinRot = FRotator::ZeroRotator; float KinGround[4] = {}, KinTime = -1; int32 KinWheel = 0; uint32 KinCall = 0; FQuat KinTilt = FQuat::Identity;
	float Lamp[8] = { -1, -1, -1, -1, -1, -1, -1, -1 }; FVector4f DentAt[6], DentDir[6]; float Soot = 0;
	struct FTyreTrail { FVector At = FVector::ZeroVector; float Strength = 0, Heat = 0, Debt = 0; int32 Kind = 0; bool bOn = false; };
	FTyreTrail Trail[4];
	struct FGroundKey { TWeakObjectPtr<UPrimitiveComponent> C; int32 Face = -2; };
	FGroundKey GroundKey[4];
	TWeakObjectPtr<AActor> HitActor; FVector HitAt = FVector::ZeroVector; float HitForce = 0, HitTime = -9; uint64 HitFrame = 0;
	FVector PendCrash = FVector::ZeroVector, PendFrom = FVector::ZeroVector; float PendAge = 0, CalmUntil = 0; FVector LastSpot = FVector(1e9);
	struct FRecent { TWeakObjectPtr<AActor> Who; float Until; }; TArray<FRecent, TInlineAllocator<4>> Recent;

	void Build();
	UStaticMeshComponent* AddPart(FName Part, const FTransform& At, USceneComponent* Parent = nullptr);
	/** Gives a part its own material instances, shared between parts at the same height. */
	void Dress(UStaticMeshComponent* C, int32 High);
	void SetBodies(bool bSimulated);
	void ApplyMass();
	/** Game thread, just before physics: the controls for the simulation. */
	void PrePhysics(float Dt, float Wet);
	/** Game thread, after physics: visuals, damage, effects. */
	void Frame(float Dt, const FVector& Eye, float Now);
	/** Seconds until this car needs its next look: 0 every frame, longer for cars that only stand there and for far traffic. */
	float LookGap() const;
	float LookOwed = 0;
	/** bCarried: the whole car moves right after this, so the parts need no update of their own. */
	void PlaceWheels(bool bCarried = false);
	void UpdatePanels(float Dt);
	void UpdateLamps(float Dt, float DistEye, float Now);
	void UpdateEffects(float Dt, float DistEye);
	void SetParam(int32 Slot, float Value);
	void LosePanel(int32 I, const FVector& Push);
	void PushDents();
	/** Paint, dirt, lamps, dents: everything a fresh set of material instances needs. */
	void PushLook();
	void UseDentedMaterials();
	bool Tag(AActor* Who, float Seconds);				// true once per time span: no double reports
	UFUNCTION() void OnBodyHit(UPrimitiveComponent* Me, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);
};
