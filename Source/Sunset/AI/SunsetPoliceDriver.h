#pragma once
#include "CoreMinimal.h"
#include "AI/SunsetTrafficPath.h"

class ASunsetVehicle;

/** Where a police car should be now, and how hard it may try. cm, cm/s. */
struct FSunsetPoliceOrder
{
	FVector At = FVector::ZeroVector;		// the point to reach; for a chase it moves
	FVector Velocity = FVector::ZeroVector;	// of that point: the car arrives with this speed
	float Top = 2700.f, Lateral = 600.f;	// top speed; sideways acceleration in bends
	float StopAt = -1.f;					// 0 or more: stand still this far before the point
	float DirectWithin = 5500.f;			// closer than this it leaves the lanes if the way is clear
	const AActor* Prey = nullptr;			// the hunted car: no obstacle for those who push it
	bool bPush = false;						// contact with the prey is wanted
};

/** Hands and feet of a police driver: follows the lanes to a far goal, drives freely near it, brakes for bends, walls, cars and people, frees itself when stuck. */
struct FSunsetPoliceDriver
{
	void Tick(float Dt, ASunsetVehicle& Car, const FSunsetPoliceOrder& Order) { float Pedal, Steer; bool bHand; Think(Dt, Car, Order, Pedal, Steer, bHand); Send(Car, Pedal, Steer, bHand); }
	/** Only decides about the pedals and the wheel; tests let it press the player's keys. */
	void Think(float Dt, ASunsetVehicle& Car, const FSunsetPoliceOrder& Order, float& OutPedal, float& OutSteer, bool& bOutHand);
	void Reset() { *this = FSunsetPoliceDriver(); }
	/** Seconds without getting away from one spot although it wants to. */
	float GetStuck() const { return StuckTotal; }
	bool HasArrived() const { return bArrived; }
	bool IsDirect() const { return bDirect; }
	/** How often it had to back out so far. */
	int32 GetBacks() const { return AllBacks; }
	/** Tests: writes down why a car got stuck. */
	static bool bTell;

private:
	static void Send(ASunsetVehicle& Car, float Pedal, float Steer, bool bHand);
	void Plan(const FSunsetRoads& R, const FVector& Pos, const FVector& Fwd, float V, const FSunsetPoliceOrder& O);
	float BendSpeed(const FSunsetRoads& R, float V, float Lateral, float Top) const;
	/** Points of the way ahead, already shifted to the side by what it drives round. */
	struct FLine { int32 Num = 0; float Step = 0.f; FVector2D P[10], T[10]; };
	/** Free way ahead in cm; OutSide: how far beside the way the obstacle stands, right positive; OutWide: distance of the middles that clears it; OutLead: its speed. */
	float LookAhead(const ASunsetVehicle& Car, const FVector& Pos, const FVector& Fwd, float V, const FSunsetPoliceOrder& O, const FLine& Line, float& OutSide, float& OutWide, float& OutLead, bool& bOutPerson) const;
	void MeasureRoom(const FSunsetRoads& R);

	FSunsetLanePath Path;
	FRandomStream Rng;
	FVector Anchor = FVector(1e9), LastStuck = FVector(1e9);
	float PlanIn = 0.f, CheckIn = 0.f, WallIn = 0.f, Aside = 0.f, WallAside = 0.f, WallFree = 1e9f, StuckFor = 0.f, StuckTotal = 0.f, BackFor = 0.f, BackSteer = 0.f, YawWas = 0.f, SwingTo = 0.f, SwingFor = 0.f, Blocked = 0.f, RoomL = 240.f, RoomR = 240.f, RoomIn = 0.f, Bias = 0.f, Bend = 1e9f, BendIn = 0.f;
	int32 Backs = 0, AllBacks = 0;
	bool bDirect = false, bArrived = false, bStarted = false, bOffRoad = false, bLaneEnd = false;
};
