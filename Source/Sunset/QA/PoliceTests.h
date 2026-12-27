#pragma once
#include "CoreMinimal.h"
#include "AI/SunsetPoliceDriver.h"
#include "QA/PlayerTests.h"
#include "PoliceTests.generated.h"

class ASunsetPerson;
class USunsetCrowd;
class USunsetPolice;
class USunsetTraffic;
class USunsetWanted;

/** Shared help: an empty or a living town, a scripted driver who uses the real keys, counters. Maps: SantaVela or Greybox. */
UCLASS(Abstract)
class USunsetPoliceTest : public USunsetPlayerTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Watch(float Dt) override;
	virtual float TimeLimit() const override { return 300.f; }
protected:
	USunsetWanted* W() const; USunsetPolice* F() const; USunsetTraffic* T() const; USunsetCrowd* C() const;
	void Report(ESunsetCrime Crime, AActor* Victim = nullptr);
	/** Nobody on the streets, no cars. */
	void Empty();
	/** Puts the player into a new car on the lane nearest to a place, looking along the lane. */
	ASunsetVehicle* Ride(FName Model, const FVector& Near, float Kmh = 0.f);
	/** Drives round the town through these places (metres) with real keys until StopDriving. */
	void DriveRound(const TArray<FVector>& Places, float TopKmh, float Lateral);
	/** One line about everybody, every TellEvery seconds while there are stars. */
	void Tell(); float TellEvery = 4.f, TellIn = 0.f; bool bWasPaused = false;
	void StopDriving() { bDrive = false; Keys(FVector2D::ZeroVector); }
	void Hour(float H);
	FVector Spot(double X, double Y) const { return FVector(X * 100, Y * 100, 20); }
	/** Fixed places in the town. */
	static TArray<FVector> Loop();

	TArray<FVector> Round; int32 NextPlace = 0; FSunsetPoliceDriver Pilot; FSunsetPoliceOrder Course; bool bDrive = false; float Driven = 0.f; int32 Resets = 0; float DriveStuck = 0.f; FVector DriveAnchor = FVector(1e9);
	int32 Busted = 0, Back = 0, PoliceHits = 0, PoliceKills = 0, Crimes = 0; double Ms = 0., MsMax = 0., MsAll = 0.; int32 Frames = 0, MostCars = 0, MostOfficers = 0;
	TWeakObjectPtr<ASunsetPerson> Who, Other; TWeakObjectPtr<ASunsetVehicle> Car;
};

/** Who counts what: no witness, witness, silenced witness, police in view, small things, escalation. */
UCLASS() class USunsetTest_PoliceCrime : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; };
/** The timer of the search, without any police in the way. Works on every map; meant for TestMap. */
UCLASS() class USunsetTest_PoliceSearch : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; };
/** Standing still: arrest on foot and in the car, fine, station, ticket. */
UCLASS() class USunsetTest_PoliceArrest : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; };
/** Officers on foot: running away, knocking out, taser. */
UCLASS() class USunsetTest_PoliceFoot : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; float Best = 0.f; };
/** A good driver loses one star and does not lose four. */
UCLASS() class USunsetTest_PoliceChase : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; virtual float TimeLimit() const override { return 480.f; } double Gap = 0., Seen = 0.; float Nearest = 1e9f; int32 N = 0; };
/** Police drivers alone: across the town and back in normal traffic, average speed and how often they get stuck. */
UCLASS() class USunsetTest_PoliceDrive : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual float TimeLimit() const override { return 200.f; } struct FRun { TWeakObjectPtr<ASunsetVehicle> V; FSunsetPoliceDriver D; int32 Goal = 0, Done = 0; float Way = 0.f, Slow = 0.f; FVector Last; }; TArray<FRun> Runs; };
/** Ten minutes at three stars in the living town. Run with -UseFixedTimeStep -FPS=30. */
UCLASS() class USunsetTest_PoliceLong : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; virtual float TimeLimit() const override { return 720.f; } TMap<int32, float> Pile; float WorstStuck = 0.f, WorstPile = 0.f; int32 Piles = 0, Again = 0, Lost = 0; double Near = 0., Seen = 0.; int32 N = 0; bool bOn = false; };
/** Five stars, then none: everything goes away. */
UCLASS() class USunsetTest_PoliceClean : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; };
/** Calm patrols and officers in the town, and what they do when they see something. */
UCLASS() class USunsetTest_PoliceTown : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; int32 Pops = 0, Seen0 = 0; TSet<TWeakObjectPtr<ASunsetVehicle>> Known; float Moved = 0.f; };
/** One star, reported by a passer-by, and the player just stands there, at five places of the living town: they must come and take him. Then a normal driver, three times: one star must be gone in 30 to 60 s or so. */
UCLASS() class USunsetTest_PoliceStand : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual float TimeLimit() const override { return 900.f; } bool Taken() const; float Tickets = 0.f, Sum = 0.f; int32 Caught = 0, Free = 0; };
/** Pictures of a chase by day, at sunset and at night, an arrest and the taser. Run with "shot". */
UCLASS() class USunsetTest_PoliceShots : public USunsetPoliceTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Watch(float Dt) override; virtual float TimeLimit() const override { return 420.f; } UPROPERTY() TObjectPtr<class ACameraActor> Cam; int32 View = 0; void Snap(const TCHAR* Name); void Camera(const FVector& Eye, const FVector& At, float Fov = 70.f); };

/** Several police tests in one process, because the queue is long: -SunsetTest=PoliceSet -PoliceSet=Arrest+Foot+Chase */
UCLASS() class USunsetTest_PoliceSet : public USunsetTest { GENERATED_BODY() public: virtual void Begin() override; virtual void Step(float Dt, float Time) override; virtual float TimeLimit() const override { return 5000.f; } UPROPERTY() TObjectPtr<USunsetTest> Now; TArray<FString> Names; float SubTime = 0.f, Rest = 0.f; };
