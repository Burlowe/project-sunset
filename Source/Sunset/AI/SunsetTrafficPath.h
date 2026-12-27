#pragma once
#include "CoreMinimal.h"
#include "Core/SunsetCity.h"

/** What a driver must know about a lane beyond USunsetCity. Worked out once at the start. */
struct FSunsetLaneExtra
{
	/** Stretch [A0,A1] of this junction lane where a car would touch a car standing on [B0,B1] of the lane Other. */
	struct FZone { int32 Other; float A0, A1, B0, B1; bool bSameStart; };
	/** A zebra crossing: its middle and half depth along the lane, and where the lane meets the walking edge (cm from its A end). */
	struct FCross { int32 Edge; float S, Half, T; };
	TArray<FZone> Zones;
	TArray<FCross> Crossings;
	TArray<float> Cap;				// cm/s at each point: speed limit and bends, already braking for the next bend
	int32 Turn = 0;					// -1 left, 0 straight on, 1 right
	int32 Opposite = INDEX_NONE;	// the oncoming lane beside it, on roads with one lane per direction
	int32 From = INDEX_NONE;		// junction lanes: the lane that leads here
};

/** Tables shared by every driver (traffic, police, scared drivers). Owned by USunsetTraffic. */
class SUNSET_API FSunsetRoads
{
public:
	void Build(const USunsetCity& InCity);
	bool IsReady() const { return City != nullptr; }
	const FSunsetLane& Lane(int32 Id) const { return City->Lanes[Id]; }
	float CapAt(int32 Id, float S) const;

	const USunsetCity* City = nullptr;
	TArray<FSunsetLaneExtra> Extra;			// index == lane id
	TArray<int32> RoadLanes;				// lanes that are not inside a junction
	struct FEdgeLane { int32 Lane; float S, T; };
	TMap<int32, TArray<FEdgeLane>> EdgeLanes;	// lanes that cross each walking edge
};

/** A way along lanes, with the middle of the car on Lanes[0]. Works for kinematic and for physics cars. */
struct SUNSET_API FSunsetLanePath
{
	int32 Prev = INDEX_NONE;
	TArray<int32, TInlineAllocator<8>> Lanes;
	float S = 0.f;		// cm along Lanes[0]

	bool IsValid() const { return Lanes.Num() > 0; }
	void Start(int32 Lane, float AtS) { Prev = INDEX_NONE; Lanes.Reset(); Lanes.Add(Lane); S = AtS; }
	void Advance(const FSunsetRoads& R, float Ds);
	/** Adds random turns until the path reaches Ahead cm in front. Toward: prefer ways that lead there (may be null). */
	void Extend(const FSunsetRoads& R, float Ahead, FRandomStream& Rng, const FVector* Toward = nullptr);
	/** Follows a given list of lanes (USunsetCity::FindRoute); lane changes in it become jumps to the lane beside. */
	void Follow(const FSunsetRoads& R, const TArray<int32>& Route, const FVector& Pos);
	/** Point at Offset cm in front of (or behind) the middle of the car. */
	FVector Sample(const FSunsetRoads& R, float Offset, FVector* OutDir = nullptr) const;
	/** Highest speed now so that every bend ahead can be taken. Brake in cm/s2; Scale: how much faster than normal drivers bends are taken. */
	float SpeedCap(const FSunsetRoads& R, float Brake, float Scale = 1.f) const;
	float Length(const FSunsetRoads& R) const;
};
