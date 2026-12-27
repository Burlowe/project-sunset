#pragma once
#include "CoreMinimal.h"

class FJsonObject;
class UPrimitiveComponent;
class UWorld;
namespace Chaos { class FRigidBodyHandle_Internal; }

enum class ESunsetSurface : uint8 { Asphalt, Dirt, Grass, Sand, Count };

/** All numbers that shape the feel of one model. Read from Content/Data/vehicles.json; the key list with meanings and units is its "_doc" entry. SI units unless noted. */
struct FSunsetVehicleTuning
{
	FVector Size = FVector(4.36, 1.80, 1.44);
	FVector Hub[4];										// wheel centres at rest in the car's space, cm: FL FR RL RR
	float WheelRadius = .335f, WheelWidth = .225f, Clearance = .20f;
	float Mass = 1480, CgHeight = .52f, CgFront = .55f; FVector Inertia = FVector(1.25, 1.1, 1.05);
	float SpringF = 1.45f, SpringR = 1.5f, Bump = .32f, Rebound = .48f, RollBarF = .45f, RollBarR = .30f, Travel = .10f, RollCenter = .55f, PitchCenter = .45f;
	float Grip = 1, GripF = 1, GripR = 1, PeakAngle = 8.5f, PeakSlip = .11f, Slide = .84f, LoadSens = .12f, Offroad = .25f;
	float PowerKw = 145, TopKmh = 205, Zero100 = 8, RpmIdle = 850, RpmPeak = 5600, RpmMax = 6500, ShiftTime = .24f, EngineBrake = .16f, EngineInertia = .10f, Launch = 1, RearSplit = 0, DiffLock = .3f, ReverseKmh = 42;
	TArray<float> Gears = { 3.6f, 2.1f, 1.45f, 1.1f, .86f, .70f };
	float Brake = 1.15f, BrakeFront = .62f, Handbrake = 1;
	float SteerMax = 37, SteerIn = 4.2f, SteerOut = 6.5f, SteerSpeed = .92f, CounterSteer = .75f;
	float Abs = 1, Tcs = .9f, Esc = .8f, Drift = .5f, Kick = 1;
	float Downforce = .35f, AirControl = 1;
	float Toughness = 1;
	FVector4f Camera = FVector4f(520, 165, 10, 0);		// distance cm, height cm, extra field of view at top speed, side offset cm

	// worked out from the above
	float Wheelbase = 2.6f, Track = 1.57f, Final = 4, DragArea = .7f, PeakTorque = 200, ArmF = 1.2f, ArmR = 1.4f; FVector Moi = FVector(600, 2400, 2600);

	void Read(const FJsonObject& O);
	/** Call after Hub, WheelRadius and Size are final. */
	void Derive();
	/** Engine torque at full throttle, Nm. X: rpm / RpmMax. */
	float Torque(float X) const;
};

/** What the game wants from the car; written on the game thread before each physics frame. */
struct FSunsetVehicleControl
{
	float Throttle = 0, Steer = 0, Wet = 0, Power = 1, Pull = 0, WaterZ = -1e9f;	// damage: Power falls, Pull (rad) bends the steering; WaterZ: sea level here, cm
	bool bHandbrake = false, bEngine = false, bBrakeHold = true, bFine = false, bPush = false;	// bPush: somebody outside pushes the car over from its roof; bFine: the player's car, more rays per wheel
	ESunsetSurface Surface[4] = {};
};

struct FSunsetWheelOut
{
	float Compress = 0, Spin = 0, Omega = 0, Steer = 0;	// m, rad, rad/s, rad
	float Load = 0, Slip = 0, SlideSpeed = 0;			// N, 1 = at the grip limit, m/s of rubber over ground
	bool bGround = false; FVector Point = FVector::ZeroVector, Normal = FVector::UpVector;
	TWeakObjectPtr<UPrimitiveComponent> Ground; int32 Face = INDEX_NONE;
};

/** What the physics tells the game; read on the game thread after each physics frame. */
struct FSunsetVehicleOut
{
	FSunsetWheelOut Wheel[4];
	float Rpm = 0, Skid = 0, SteerDeg = 0, BodySlip = 0, AirTime = 0, Braking = 0, Flood = 0; int32 Gear = 1, Grounded = 0; bool bDrift = false;
	FVector Crash = FVector::ZeroVector;				// strongest velocity change by a collision since the last read, m/s, world
	FVector CrashFrom = FVector::ZeroVector;			// velocity just before it
	float CrashSpin = 0;
};

/**
 * The car model: four suspension rays bundles, tyres with a combined slip curve, engine, gearbox and driving aids, acting on one rigid body.
 * Step runs on the physics thread once per physics sub-step (at most 8.4 ms); wheel spin is integrated in finer steps inside. World axes, SI inside.
 */
class FSunsetVehicleSim
{
public:
	TSharedPtr<const FSunsetVehicleTuning> Tune;
	FSunsetVehicleControl Control; FSunsetVehicleOut Out;
	uint32 IgnoreActor = 0;

	void Reset(float ForwardSpeed, float SteerRad = 0);
	void Step(UWorld* World, Chaos::FRigidBodyHandle_Internal& Body, float Dt);

private:
	struct FWheel { float X = 0, Omega = 0, Spin = 0, Load = 0; };
	FWheel W[4];
	float SteerIn = 0, Steer = 0, Counter = 0, Gas = 0, Rpm = 0, ShiftLeft = 0, SinceShift = 9, DriftHold = 0, AirTime = 0, StuckTime = 0, HandTime = 0, Flood = 0;
	int32 Gear = 1; bool bHavePrev = false, bBigDrift = false; FVector PrevV = FVector::ZeroVector, PrevA = FVector::ZeroVector, PrevW = FVector::ZeroVector;
};

/** Constants shared by all models. */
namespace SunsetCar
{
	constexpr float BaseGrip = 1.12f;									// tyre friction of a car with grip 1 on dry asphalt
	inline constexpr float SurfaceGrip[] = { 1.f, .80f, .70f, .62f };	// asphalt, dirt, grass, sand
	inline constexpr float SurfaceWet[] = { .80f, .72f, .74f, 1.04f };	// multiplier when soaked
	inline constexpr float SurfaceRoll[] = { .012f, .030f, .055f, .115f };	// rolling resistance, share of the load
	constexpr float DriveLoss = .90f;									// engine power that reaches the road
	constexpr int32 SpinSteps = 5;										// wheel spin steps inside one physics step
}
