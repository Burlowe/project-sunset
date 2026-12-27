#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AI/SunsetPoliceDriver.h"
#include "AI/SunsetPoliceRules.h"
#include "SunsetPolice.generated.h"

class ASunsetCharacter;
class ASunsetPerson;
class ASunsetTaserBeam;
class ASunsetVehicle;
class USunsetCrowd;
class USunsetTraffic;
class USunsetWanted;

enum class ESunsetUnitTask : uint8 { Patrol, Chase, Block, Leave };
/** Everybody in a chase has his own place, so they do not all hang on his bumper. */
enum class ESunsetUnitRole : uint8 { Tail, FlankLeft, FlankRight, Cut, Ahead, Second };
enum class ESunsetOfficerTask : uint8 { Seated, Beat, Hunt, Return, Guard, Hold, Down };

struct FSunsetPoliceCar
{
	int32 Id = 0;
	TWeakObjectPtr<ASunsetVehicle> Car;
	ESunsetUnitTask Task = ESunsetUnitTask::Patrol;
	ESunsetUnitRole Role = ESunsetUnitRole::Tail;
	FSunsetPoliceDriver Drive;
	FVector Vels[6]; int32 VelAt = 0;		// the last frames, oldest next
	FVector SearchAt = FVector::ZeroVector;
	float Age = 0.f, LookIn = 0.f, UnseenFor = 0.f, CheckIn = 0.f, NudgeIn = 4.f, NudgeLeft = 0.f, Side = 1.f, EmptyFor = 0.f, SearchFor = 0.f, TalkIn = 5.f, CrewWait = 0.f, StillFor = 0.f, BlownFor = 0.f;
	bool bSearchFirst = true, bLook = true, bNear = false;		// bLook: he is on foot, so stop where he was seen and get out; bNear: this place is reached
	int32 CrewDue = 0;					// officers who still have to appear in the car, one per frame
};

struct FSunsetOfficer
{
	TWeakObjectPtr<ASunsetPerson> Who;
	int32 CarId = 0, Seat = 0;			// the car he belongs to; 0: none
	ESunsetOfficerTask Task = ESunsetOfficerTask::Seated;
	FVector Way = FVector(1e9), Post = FVector::ZeroVector;
	float StepIn = 0.f, LookIn = 0.f, NextBlow = 1.f, BlowIn = -1.f, TaserIn = 3.f, AimLeft = -1.f, TalkIn = 0.f, Health = 100.f, Age = 0.f, TurnSide = 0.f, TurnFor = 0.f, Unseen = 0.f, LostFor = 0.f, ClipFor = 0.f, NoWay = 0.f, Nearest = 1e9f;	// NoWay: seconds beside the player's car without getting any closer
	bool bRun = false, bTaserReady = true;
};

/** Police cars and officers: town life, response to stars, chase, foot pursuit, arrest. USunsetWanted decides, this class acts. */
UCLASS()
class SUNSET_API USunsetPolice : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetPolice* Get(const UObject* WorldContext);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetPolice, STATGROUP_Tickables); }

	/** Calm patrol cars and officers on foot around the player. Off in automatic tests unless they ask for it. */
	bool bTownLife = true;
	const TArray<FSunsetPoliceCar>& GetCars() const { return Units; }
	const TArray<FSunsetOfficer>& GetOfficers() const { return Officers; }
	/** Police cars in the world that this class made, also abandoned ones. */
	int32 NumVehicles() const { return Units.Num() + Strays.Num(); }
	int32 NumOnDuty() const;
	/** For missions and tests: a calm patrol car with two officers, or an officer on his beat (bStands: he stays there). */
	ASunsetVehicle* PlacePatrol(const FTransform& OnRoad);
	ASunsetPerson* PlaceOfficer(const FTransform& Ground, bool bStands = true);
	/** Takes every police car and officer away at once. */
	void RemoveAll();
	/** Counters since the start, for tests. */
	int32 Arrested = 0, TaserShots = 0, TaserHits = 0, Blocks = 0, Nudges = 0, Recycled = 0, Spawned = 0;
	float LastMs = 0.f;

	// --- for USunsetWanted
	/** Would any policeman notice something at this place? */
	bool Notices(const FVector& Where, bool bLoud) const;
	/** Seconds since any policeman, calm or not, had the player in sight. */
	float GetEyesAge() const { return EyesAge; }
	void StarsChanged(int32 New, int32 Old);
	/** Everybody stays where he is: the player is arrested. */
	void Hold(ASunsetPerson* By);
	/** The player was put somewhere else behind a black screen. */
	void PlayerMoved();
	bool CanDrive() const;
	bool IsNear(const FVector& P, float Radius) const;
	/** Velocity of a police car a moment ago, before a crash changed it. */
	FVector SpeedBefore(const ASunsetVehicle* Car) const;

private:
	/** What they hunt, as they know it. */
	struct FPrey
	{
		ASunsetCharacter* Me = nullptr; ASunsetVehicle* Car = nullptr; bool bDriving = false, bKnown = false;
		FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Dir = FVector::ForwardVector, Right = FVector::RightVector; float Speed = 0.f, StandsFor = 0.f;
		FVector True = FVector::ZeroVector, TrueVel = FVector::ZeroVector;
	};

	void ReadPrey(float Dt);
	void Dispatch(float Dt);
	void TownLife(float Dt);
	void GiveRoles();
	void PlanAhead(float Dt);
	void TryBlock(float Dt);
	void TickCar(FSunsetPoliceCar& U, float Dt);
	void ChaseCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt);
	void SearchCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt);
	void LeaveCar(FSunsetPoliceCar& U, ASunsetVehicle& V, float Dt);
	void TickOfficer(FSunsetOfficer& O, float Dt);
	void Hunt(FSunsetOfficer& O, ASunsetPerson& P, float Dt);
	void GoBack(FSunsetOfficer& O, ASunsetPerson& P, float Dt);
	bool TaserHim(FSunsetOfficer& O, ASunsetPerson& P, float Dt, float Dist);
	void WalkOfficer(FSunsetOfficer& O, ASunsetPerson& P, const FVector& To, bool bRun, float Every = 0.28f);
	FVector WayRound(const FVector& From, const FVector& To, FSunsetOfficer& O, bool& bOutNet) const;
	void TickArrest(float Dt);
	void LookOut(float Dt);
	bool Sees(const FVector& Eye, const FVector& Dir, float Range, float Cone, const FVector& What, float Up, const AActor* Self) const;
	/** Calls Do(eye, direction, unit, officer) for every policeman who can look around; stops when it returns true. */
	bool ForEyes(TFunctionRef<bool(const FVector&, const FVector&, const FSunsetPoliceCar*, const FSunsetOfficer*)> Do) const;
	void Tidy(float Dt);

	FSunsetPoliceCar* SpawnUnit(const FTransform& At, float Speed, int32 Crew, bool bSiren);
	bool FindSpawn(FTransform& Out, float Near, float Far, bool bStation);
	ASunsetPerson* MakeOfficer(const FTransform& Ground);
	void Enroll(ASunsetPerson* P, int32 CarId, int32 Seat, ESunsetOfficerTask Task);
	void CrewOut(FSunsetPoliceCar& U, int32 Number);
	void ToChase(FSunsetPoliceCar& U);
	void SendAway(FSunsetPoliceCar& U);
	/** Forgets the car as a unit; it goes when nobody looks. */
	void Abandon(int32 Index);
	void Delete(int32 Index);
	void RetirePerson(ASunsetPerson* P);
	void DropOfficer(int32 Index);
	int32 CrewOf(int32 CarId, bool bSeatedOnly) const;
	bool HasDriver(const FSunsetPoliceCar& U) const;
	bool PlayerSees(const FVector& P, float Radius) const;
	void Say(AActor* Who, int32 Kind, float Seconds = 2.6f);
	void OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh);
	void OnEntered(ASunsetVehicle* V);
	FSunsetPoliceCar* FindUnit(int32 Id) { return Units.FindByPredicate([Id](const FSunsetPoliceCar& U) { return U.Id == Id; }); }
	const FSunsetPoliceCar* FindUnit(int32 Id) const { return Units.FindByPredicate([Id](const FSunsetPoliceCar& U) { return U.Id == Id; }); }

	TWeakObjectPtr<USunsetWanted> Wanted; TWeakObjectPtr<USunsetTraffic> Traffic; TWeakObjectPtr<USunsetCrowd> Crowd;
	TArray<FSunsetPoliceCar> Units;
	TArray<FSunsetOfficer> Officers;
	struct FStray { TWeakObjectPtr<ASunsetVehicle> Car; float Age = 0.f, Unseen = 0.f; };
	TArray<FStray> Strays;
	/** Roadblocks are built one car or officer per frame. */
	struct FDue { FTransform At; int32 Seat = -1; int32 Car = 0; };
	TArray<FDue> Due; int32 DueCar[2] = {};
	void BuildBlock();
	struct FBlock { bool bOn = false; FVector At = FVector::ZeroVector, Dir = FVector::ForwardVector; float Age = 0.f; } Block;
	FPrey Prey;
	FSunsetLanePath AheadPath; FVector AheadAt = FVector::ZeroVector, AheadDir = FVector::ForwardVector; bool bAhead = false;
	UPROPERTY() TObjectPtr<ASunsetTaserBeam> Beam;
	FRandomStream Rng = FRandomStream(5150);
	int32 NextId = 1, Stars = 0;
	float SpawnIn = 0.f, RoleIn = 0.f, AheadIn = 0.f, TidyIn = 0.f, LifeIn = 1.f, BlockIn = 20.f, EyesAge = 100.f, Arrest = 0.f, Standoff = 0.f, TaserPause = 0.f, SayIn = 0.f, NightShare = 1.f, SkyIn = 0.f;
	bool bPlay = false, bHold = false, bShook = false;		// bShook: he left a police car behind in this pursuit, the next ones start further away
	TWeakObjectPtr<ASunsetPerson> CuffBy; float CuffIn = -1.f;
	FName LookId;
};
