#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AI/SunsetTrafficPath.h"
#include "Core/SunsetTypes.h"
#include "SunsetTraffic.generated.h"

class ASunsetPerson;
class ASunsetVehicle;

/** Where the player looks from. Cars and people appear only where this cannot see them. */
struct SUNSET_API FSunsetObserver
{
	FVector Eye = FVector::ZeroVector, Dir = FVector::ForwardVector;
	FVector Body = FVector::ZeroVector, Velocity = FVector::ZeroVector;	// the player, on foot or in his car
	float HalfFov = 50.f;		// degrees, sideways, with a margin
	bool bFake = false;
	bool InView(const FVector& P, float Radius = 150.f) const;
	/** In view and no wall in between. */
	bool CanSee(const UWorld* World, const FVector& P, float Radius = 150.f) const;
};

/** Why a car does not enter the junction or stands, for tests and tuning. */
enum class ESunsetWhy : uint8 { Free, Light, StopSign, NotFirst, ExitFull, Crossing, RightOfWay, FastCar, People, Queue, Zebra, Obstacle, Num };

/** One car that drives along the lanes. */
struct FSunsetTrafficCar
{
	TWeakObjectPtr<ASunsetVehicle> Vehicle;
	TWeakObjectPtr<ASunsetPerson> Driver, Passenger;	// only while the player is near
	FSunsetLanePath Path;
	float V = 0.f, A = 0.f;								// cm/s, cm/s2
	float Length = 470.f, Width = 190.f, Base = 275.f;
	float Side = 0.f, SideV = 0.f, SideGoal = 0.f;		// sideways offset from the lane, right positive
	// temper
	float Eager = 1.f, Headway = 1.4f, MinGap = 240.f, Accel = 190.f, Brake = 250.f, Temper = 0.5f;
	// what it is doing
	bool bHold = false;				// may enter the junction ahead; others with a touching way wait
	bool bStopped = false;			// stood at the stop sign
	bool bPassing = false;			// drives round something that stands in the lane
	bool bSharp = false;			// changes lanes from a standstill, with full lock
	bool bBehindSignal = false;		// standing because of a light, also as part of the queue
	float Wait = 0.f;				// standing time
	float WaitLine = 0.f;			// time first in line at a junction
	float HoldIdle = 0.f;			// standing although it may go
	float Want = 0.f, ThinkIn = 0.f, ThinkOwed = 0.f, BodyOwed = 0.f; bool bHeld = false;	// what the driver decided last (cm/s2), when he looks again, time since then, time since the body was moved, bHold at that moment
	float Blocked = 0.f;			// time behind something that is not traffic
	float ChangeIn = 8.f, ChangeAt = 0.f, HornIn = 0.f, HornLeft = 0.f, SirenLeft = 0.f, ScaredLeft = 0.f, PassLeft = 0.f;
	int32 ChangeTo = INDEX_NONE, OldLane = INDEX_NONE, Signal = 0;
	bool bHeadlights = false;
	ESunsetWhy Why = ESunsetWhy::Free, Line = ESunsetWhy::Free;		// what holds it now; what the junction ahead said
	TWeakObjectPtr<AActor> PassBody;	// what it drives round
	TWeakObjectPtr<AActor> BlockedBy; float BlockSide = 0.f, BlockHalf = 0.f;	// what stands in the way, where it is sideways, half its width
	FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector; float Steer = 0.f;
	FRandomStream Rng;
};

/** Something on the road that is not a lane car: the player, police, wrecks, people. */
struct FSunsetRoadBody
{
	FVector2D P, V, Ax;		// middle, velocity, nose direction
	float HalfL, HalfW;
	AActor* Who = nullptr;
	bool bPerson = false, bSiren = false;
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetCarSpawnedSignature, ASunsetVehicle*, const FTransform&);

/** Cars on the lanes and parked cars around the player. Owner: AI folder, traffic. */
UCLASS()
class SUNSET_API USunsetTraffic : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetTraffic* Get(const UObject* WorldContext);
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetTraffic, STATGROUP_Tickables); }
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	/** 0..1.5 of the normal amount; missions and tests use it. */
	float Density = 1.f;
	/** The same for parked cars. */
	float ParkedDensity = 1.f;
	/** Turns a traffic car into a normal physics car that nobody steers any more (hit, stolen). Safe to call twice. */
	virtual void Release(class ASunsetVehicle* Vehicle);
	/** Removes traffic cars within the radius, for mission set-ups. No new ones appear there for a while. */
	virtual void ClearArea(const FVector& Where, float Radius);
	virtual int32 NumMoving() const { return Cars.Num(); }
	int32 NumParked() const { return Parked.Num(); }

	// --- for the other AI systems, tests and the map
	const TArray<FSunsetTrafficCar>& GetCars() const { return Cars; }
	/** Cars that nobody manages as traffic, the player on foot, people on the road: this frame's obstacles. */
	const TArray<FSunsetRoadBody>& GetBodies() const { return Bodies; }
	/** Cars in parking spots near the player. Not in GetBodies(): they never stand in a lane, but whoever swings out must know them. */
	const TArray<FSunsetRoadBody>& GetParkedBodies() const { return ParkedBodies; }
	const FSunsetRoads& Roads() const { return RoadTables; }
	const FSunsetObserver& GetObserver() const { return Observer; }
	/** Tests and flying cameras: traffic and crowd gather around this place instead of the player. Null: back to the player. */
	void SetFakeObserver(const FTransform* Where, const FVector& Velocity = FVector::ZeroVector);
	/** The driver of a car that was just taken or left: he gets out and reacts. Null if the car had nobody inside. */
	ASunsetPerson* EjectDriver(ASunsetVehicle* Vehicle, AActor* Because);
	/** Length, width and distance between the axles in cm. */
	static FVector CarSize(const ASunsetVehicle* Vehicle);
	/** True while the junction light behind this lane lets cars go. */
	bool LaneOpen(int32 Lane) const;
	/** Seconds since the light at a junction last changed; the crowd uses it to know if there is time to cross. */
	float SignalAge(int32 Node) const { return Signals.IsValidIndex(Node) ? Signals[Node].Age : 0.f; }
	/** Traffic and crowd game thread cost of the last frame, in ms. */
	float LastMs = 0.f;
	/** Parts of it: obstacles, driving, moving the cars. */
	float PartMs[3] = {}; int32 Moved = 0;		// cars whose bodies were moved in the last frame
	/** For measuring only: false does all the work in every frame. */
	bool bThrift = true;
	FSunsetCarSpawnedSignature OnCarSpawned;

private:
	struct FOcc { int32 Car; float Front, Mid, Rear; };
	struct FLoose { TWeakObjectPtr<ASunsetVehicle> Vehicle; TWeakObjectPtr<ASunsetPerson> Driver, Passenger; float Age = 0.f, DecideIn = -1.f, Hit = 0.f; int32 Plan = 0; bool bCalm = false; };
	struct FSignal { int32 Phase = -2; bool bYellow = false; float Age = 0.f; };
	struct FQuiet { FVector P; float R, Left; };

	void UpdateObserver(float Dt);
	void UpdateSignals(float Dt);
	void GatherBodies();
	void Step(float Dt);
	void FillLanes();
	void Holds(float Dt);
	ESunsetWhy TryHold(int32 I) const;
	bool PeopleOnCrossing(const FSunsetLaneExtra::FCross& X, float CarEta, bool bAsk) const;
	float Drive(int32 I, float Dt);
	void SideMoves(int32 I, float Dt);
	void Manners(int32 I, float Dt);
	void Publish(FSunsetTrafficCar& C, float Dt);
	void SpawnMoving(float Dt);
	void SpawnParked(float Dt);
	void RemoveCars(float Dt);
	void KeepDrivers(float Dt);
	void KeepLoose(float Dt);
	void MakeRoom(float Dt);
	bool SpotFree(const FVector& P, float Radius) const;
	bool IsQuiet(const FVector& P) const;
	void Loosen(int32 I, float HitSpeed);
	bool Rejoin(FLoose& L, ASunsetVehicle* V);
	float RearOn(const FSunsetTrafficCar& C, int32 Lane) const;
	ASunsetVehicle* Make(FName Model, const FTransform& T, ESunsetVehicleMode Mode, const FLinearColor& Paint);
	void OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh);
	void OnEntered(ASunsetVehicle* V);
	void OnPanic(const FVector& Where, float Radius, AActor* Cause);

	FSunsetRoads RoadTables;
	FSunsetObserver Observer;
	TOptional<FTransform> Fake; FVector FakeVelocity = FVector::ZeroVector;
	TArray<FSunsetTrafficCar> Cars;
	TArray<FSunsetRoadBody> Bodies, ParkedBodies;
	TArray<TArray<FOcc>> Occ; TArray<int32> Touched;
	TArray<FSignal> Signals;
	TMap<int32, TWeakObjectPtr<ASunsetVehicle>> Parked;		// by spot
	TSet<int32> TakenSpots;									// cars that were driven or knocked away stay away
	TArray<FLoose> Loose;
	TArray<FQuiet> Quiet;
	FRandomStream Rng = FRandomStream(4711);
	FVector LastBody = FVector::ZeroVector;
	bool bRefill = true;									// new game or teleport: fill at once, also in view
	float SpawnIn = 0.f, ParkIn = 0.f, DriverIn = 0.f, RemoveIn = 0.f, RefillFor = 0.f, PressFor = 0.f;
	uint32 Frame = 0;
	UPROPERTY() TObjectPtr<class ASunsetTrafficLights> Lights;
};
