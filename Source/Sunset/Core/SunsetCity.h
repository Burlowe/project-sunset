#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SunsetCity.generated.h"

/** Data of the city, read from Content/Data/city.json (written by Tools/city/layout.py). Positions are world cm. */

/** One driving lane between two junctions, or a turn through a junction. Points run in driving direction. */
struct FSunsetLane
{
	int32 Id = INDEX_NONE;
	TArray<FVector> Points;
	TArray<float> Distance;			// distance along the lane at each point, cm
	float Length = 0.f;				// cm
	float SpeedLimit = 50.f;		// km/h
	bool bJunction = false;			// a turn or crossing inside a junction
	int32 FromNode = INDEX_NONE, ToNode = INDEX_NONE;
	TArray<int32> Next;				// lanes that can follow this one
	TArray<int32> Side;				// parallel lanes in the same direction, for lane changes
	TArray<int32> Conflicts;		// junction lanes that cross this one
	int32 SignalNode = INDEX_NONE;	// a stop line with a traffic light at the end of this lane
	int32 SignalPhase = 0;			// green while the junction shows this phase
	bool bStopSign = false;
	FName Road;
	FVector At(float Dist, FVector* OutDir = nullptr) const;
	/** Nearest distance along the lane to a world point. */
	float Project(const FVector& P, float* OutSideOffset = nullptr) const;
};

struct FSunsetNode
{
	int32 Id = INDEX_NONE;
	FVector Pos = FVector::ZeroVector;
	bool bLights = false;
	int32 Phases = 2;
	float GreenTime = 14.f, YellowTime = 3.f, AllRedTime = 1.5f, Offset = 0.f;
};

/** The walking network: pavement corners, mid points, park paths, beach boardwalk. */
struct FSunsetWalkNode { FVector Pos; TArray<int32> Edges; };
struct FSunsetWalkEdge
{
	int32 A = INDEX_NONE, B = INDEX_NONE;
	float Width = 250.f, Length = 0.f;
	int32 SignalNode = INDEX_NONE;	// a crossing at a junction with lights
	int32 SignalPhase = 0;			// people may walk while the junction shows this phase
	bool bCrossing = false;
	FName Kind;						// sidewalk, crossing, park, boardwalk, beach
};

struct FSunsetPoi
{
	FName Id;
	FName Type;			// garage, dealer, police, hospital, clothes, market, fuel, club, restaurant, mission, home, ...
	FText Name;			// Turkish or brand name shown on the map
	FTransform Transform = FTransform::Identity;	// where the player stands, looking the way he should look
	float Radius = 200.f;
};

struct FSunsetSpot { FTransform Transform = FTransform::Identity; FName Kind; FName District; };
struct FSunsetDistrict { FName Id; FText Name; TArray<FVector2D> Polygon; };

UCLASS()
class SUNSET_API USunsetCity : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetCity* Get(const UObject* WorldContext);
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	bool bLoaded = false;
	FBox2D Bounds = FBox2D(ForceInit);			// of the whole playable area
	TArray<FSunsetLane> Lanes;					// index == Id
	TArray<FSunsetNode> Nodes;
	TArray<FSunsetWalkNode> WalkNodes;
	TArray<FSunsetWalkEdge> WalkEdges;
	TArray<FSunsetPoi> Pois;
	TArray<FSunsetSpot> Parking;				// Kind: street, lot, garage
	TArray<FSunsetSpot> Seats;					// Kind: bench, beach_chair, cafe
	TArray<FSunsetSpot> StreetLights;			// lamp head position; Kind: road, path, neon
	TArray<FSunsetDistrict> Districts;

	const FSunsetPoi* FindPoi(FName Id) const;
	const FSunsetPoi* NearestPoi(FName Type, const FVector& To) const;
	/** Nearest lane that is not a junction lane; also the distance along it. WantedDir may be zero. */
	int32 NearestLane(const FVector& P, float& OutDist, const FVector& WantedDir = FVector::ZeroVector, float MaxOff = 6000.f) const;
	int32 NearestWalkNode(const FVector& P) const;
	/** Lane ids from one lane to another (A*), empty if there is no way. */
	TArray<int32> FindRoute(int32 FromLane, float FromDist, int32 ToLane) const;
	/** Points of a driving route between two world positions, for the GPS line on the map. */
	TArray<FVector> FindRoutePoints(const FVector& From, const FVector& To, const FVector& FromDir = FVector::ZeroVector) const;
	const FSunsetDistrict* DistrictAt(const FVector& P) const;

	/** The phase a junction shows now. OutYellow: about to change. Phase -1 means all red. */
	int32 SignalPhaseNow(int32 Node, bool& bOutYellow) const;
	bool IsGreen(const FSunsetLane& Lane, bool& bOutYellow) const;

private:
	void Load();
	TMap<FIntPoint, TArray<int32>> LaneGrid;
};
