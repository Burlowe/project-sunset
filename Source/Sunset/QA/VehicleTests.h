#pragma once
#include "CoreMinimal.h"
#include "QA/SunsetTest.h"
#include "Core/SunsetTypes.h"
#include "VehicleTests.generated.h"

class ACameraActor;
class ASunsetVehicle;

/** Shared helpers of the car tests. */
UCLASS(Abstract)
class USunsetVehicleTest : public USunsetTest
{
	GENERATED_BODY()
protected:
	ASunsetVehicle* Car(FName Model, const FVector& At, float Yaw, ESunsetVehicleMode Mode = ESunsetVehicleMode::Physics);
	/** A flat floor of its own, sizes in metres, top at z = 0. */
	AActor* Floor(const FVector& Centre, const FVector2D& Size);
	static float Kmh(const ASunsetVehicle* V);
	/** Holds a speed with the throttle. */
	static float Cruise(const ASunsetVehicle* V, float Want);
	static float LeanDeg(const ASunsetVehicle* V);
};

/** 0-100 km/h, top speed and braking distance of every model, side by side on a long straight. */
UCLASS()
class USunsetTest_VehicleSpeed : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 170; }
private:
	struct FRun { ASunsetVehicle* V = nullptr; FName Id; float T100 = 0, T50 = 0, Top = 0, TopSince = 0, BrakeFrom = 0, BrakeDist = 0; int32 Phase = 0; FVector Mark; }; TArray<FRun> Runs;
};

/** Corners, handbrake turn, jump, bumps, wall, traffic car taken over, people, street furniture, roof. */
UCLASS()
class USunsetTest_VehicleHandling : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 150; }
private:
	struct FScene { const TCHAR* Name; TFunction<void()> Start; TFunction<bool(float, float)> Run; }; TArray<FScene> Scenes; int32 Now = -1; float Began = 0;
	TArray<ASunsetVehicle*> V; TArray<float> A, B; FVector P0; float Yaw0 = 0; int32 Crashes = 0; float Hardest = 0; TArray<ESunsetCrime> Crimes; TWeakObjectPtr<AActor> Thing;
	void Clear();
};

/** Sand, kerbs, wet road, reverse, doors, lamps. */
UCLASS()
class USunsetTest_VehicleSurfaces : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 110; }
private:
	TArray<ASunsetVehicle*> Sand, Kerb; ASunsetVehicle* Rev = nullptr; ASunsetVehicle* Show = nullptr; ASunsetVehicle* Dry = nullptr; ASunsetVehicle* Wet = nullptr; TArray<float> Lean; float Back = 0, Reach = 0, Stop[2] = {}; FVector Mark[2]; int32 Phase[2] = {}; int32 BackGear = 0; bool bTold = false;
	void BrakeRun(ASunsetVehicle* V, int32 I);
};

/** One fixed drive. Run it with -UseFixedTimeStep -fps=30 and then with -fps=120 (or 60, 144): the later run compares itself with the first. */
UCLASS()
class USunsetTest_VehicleStep : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override;
private:
	ASunsetVehicle* V[2] = {}; FString Log; float Next = 1;
};

/** Pictures: standing, driving, braking, drifting, crashed, burning, police at night. Only useful as a "shot" run. */
UCLASS()
class USunsetTest_VehicleShots : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 200; }
private:
	struct FScene { const TCHAR* Name; TFunction<void()> Start; TFunction<void(float)> Run; float Shoot, End; }; TArray<FScene> Scenes; int32 Now = -1; float Began = 0; bool bShot = false; TArray<ASunsetVehicle*> V; UPROPERTY() TObjectPtr<ACameraActor> Cam;
	void Look(const FVector& From, const FVector& At, float Fov = 45);
};

/** Drives through the town along the lanes, corners and junctions included. Run on /Game/Maps/Greybox (or the finished town). */
UCLASS()
class USunsetTest_VehicleCity : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 120; }
private:
	struct FTrip { ASunsetVehicle* V = nullptr; int32 Lane = 0; float Dist = 0, Way = 0, Off = 0, Air = 0, Lean = 0, Slow = 0; FVector Last; int32 Crashes = 0, Turns = 0; float Pace = 1; bool bKeys = false; }; TArray<FTrip> Trips; int32 Took = 0; UPROPERTY() TObjectPtr<ACameraActor> Cam;
};

/** Cost: many traffic cars and a handful of simulated ones. */
UCLASS()
class USunsetTest_VehicleLoad : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override;
private:
	TArray<ASunsetVehicle*> Kin, Sim; double Sum = 0, Worst = 0, MoveSum = 0, PhysSum = 0; int32 N = 0;
};

/** Drives into one thing of each kind that a car can knock over in the finished town: it must give way, and the car must go on. */
UCLASS()
class USunsetTest_VehicleProps : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 400; }
private:
	struct FGoal { FIntPoint Cell; int32 Item = 0; FString Name; FVector At, From, Dir; float Kmh = 0; }; TArray<FGoal> Goals; int32 Now = -1; float Began = 0; UPROPERTY() TObjectPtr<ASunsetVehicle> V;
	/** Behind the last thing: everything goes back to its place once nobody is near. */
	float Back = -1; int32 Shots = 0, Sounds = 0, SoundsWas = 0; double WorstMs = 0; UPROPERTY() TObjectPtr<ACameraActor> Cam; int32 Lying() const;
};

/** Every way we know to make a car deaf while the player sits in it: it must drive off all the same. */
UCLASS()
class USunsetTest_VehicleWake : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 120; }
private:
	int32 Now = -1; float Began = 0; FVector From; UPROPERTY() TObjectPtr<ASunsetVehicle> V; UPROPERTY() TObjectPtr<ASunsetVehicle> Other; bool bBroken = false;
};
