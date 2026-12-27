#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/SunsetTypes.h"
#include "SunsetWanted.generated.h"

class ASunsetCharacter;
class ASunsetPerson;
class ASunsetVehicle;
class USunsetPolice;

/** Heat, stars, police spawning and the search. Listens to OnCrime. Owner: AI folder, police.
 *  This class decides what the police know and want; USunsetPolice (AI/SunsetPolice.h) moves their cars and officers. */
UCLASS()
class SUNSET_API USunsetWanted : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetWanted* Get(const UObject* WorldContext);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetWanted, STATGROUP_Tickables); }
	virtual int32 GetStars() const { return Stars; }			// 0..5
	/** 1 while police see the player, falls to 0 while they search; at 0 the stars go. */
	virtual float GetSearch01() const { return Stars > 0 ? Search : 0.f; }
	virtual bool IsSeen() const { return Stars > 0 && SeenAge < 1.2f; }
	/** Missions: the police want him from now on and know where he is. 0 clears. */
	virtual void SetStars(int32 NewStars);
	virtual void Clear();

	// --- for the HUD and the map
	bool IsSearching() const { return Stars > 0 && !IsSeen(); }
	/** Where the police believe the player is: the middle of the search circle. */
	const FVector& GetLastKnown() const { return LastKnown; }
	float GetSearchRadius() const;
	/** 0..1 while an officer holds the player: at 1 he is arrested. Moving away empties it. */
	float GetArrest01() const { return Arrest01; }
	/** A pedestrian is on the phone with the police right now. */
	bool IsBeingReported() const { return Calls.Num() > 0; }
	/** From the arrest until he stands in front of the station. */
	bool IsBusted() const { return bBusted; }
	/** They look for the car he left; on foot or in another one he is harder to recognise. */
	bool IsDisguised() const { return bDisguised; }

	// --- for missions and tests
	/** Off: crimes are not counted and nobody calls (cut scenes, races). Also clears the stars. */
	void SetEnabled(bool bOn) { bEnabled = bOn; if (!bOn) { Calls.Reset(); Clear(); } }
	bool IsEnabled() const { return bEnabled; }
	/** A mission's pursuit may be milder than the town's: 1 as always, less: fewer and slower cars, shorter sight, a shorter search. InMost: what he hits on the way brings no more stars than that. Until the stars are gone. */
	void SetEase(float In, int32 InMost = 5) { Ease = FMath::Clamp(In, 0.15f, 1.f); Most = FMath::Clamp(InMost, 1, 5); }
	float GetEase() const { return bLenient ? FMath::Min(Ease, 0.75f) : Ease; }
	/** The row of the police rules that really acts: below an ease of 0.5 one lower than the stars show, below 0.25 two. */
	int32 ForceFor(int32 InStars) const { return InStars <= 0 ? 0 : FMath::Max(1, InStars - (GetEase() < 0.5f) - (GetEase() < 0.25f)); }
	/** While a mission runs, speeding, bumps and broken bins alone bring no star; people who are hurt and stolen cars still do. The pursuit is a little milder and stops at three stars unless the mission wants more. */
	void SetLenient(bool bOn) { bLenient = bOn; }
	float GetHeat() const { return Heat; }
	/** Adds heat for something the police learned about. Where: the place they drive to. */
	void AddHeat(float Points, const FVector& Where, bool bSeenByPolice);

	// --- for USunsetPolice
	void Spotted(const FVector& Pos, const FVector& Velocity);
	float GetSeenAge() const { return SeenAge; }
	const FVector& GetLastVelocity() const { return LastVelocity; }
	void SetArrest(float A) { Arrest01 = A; }
	/** The officer has him. Small traffic matters end with a ticket, everything else at the station. */
	void Catch(ASunsetPerson* By);
	/** For a moment after an alarm the radio still knows where he drives, although no policeman sees him yet. */
	bool IsTipped() const { return Stars > 0 && Tip > 0.f; }
	/** Seconds since an officer was last attacked. */
	float GetResistAge() const { return ResistAge; }

protected:
	int32 Stars = 0, Most = 5; bool bLenient = false;

private:
	struct FCall { TWeakObjectPtr<ASunsetPerson> Who; FVector Where; float Heat = 0.f, Left = 0.f; bool bSerious = false, bPhone = false; };
	struct FKnock { TWeakObjectPtr<AActor> Other; float Into = 0.f, Kmh = 0.f, At = -10.f; FVector Dir = FVector::ForwardVector; };

	void OnCrime(ESunsetCrime Crime, const FVector& Where, APawn* Offender, AActor* Victim);
	void OnCrash(ASunsetVehicle* V, AActor* Other, float Kmh);
	/** 0 if it does not count. OutName: the row of police.json. */
	float Weigh(ESunsetCrime Crime, AActor* Victim, FName& OutName);
	ASunsetPerson* FindWitness(const FVector& Where, AActor* Victim) const;
	void TickCalls(float Dt, ASunsetCharacter& Me);
	void TickSpeeding(float Dt, ASunsetCharacter& Me);
	void HangUp(FCall& C);
	void Raise(int32 New);
	bool IsIndoors(const FVector& P) const;
	float Now() const;

	TWeakObjectPtr<USunsetPolice> Force;
	bool bPlay = false, bEnabled = true, bBusted = false, bSerious = false, bDisguised = false, bArrived = false, bIndoors = false, bToldLost = false;
	float Ease = 1.f, Heat = 0.f, Search = 0.f, SeenAge = 100.f, StarAge = 0.f, Arrest01 = 0.f, ResistAge = 1000.f, SpeedFor = 0.f, SpeedPause = 0.f, IndoorsIn = 0.f, PushedUntil = -1.f, ToldCall = -100.f, Tip = 0.f;
	FVector LastKnown = FVector::ZeroVector, LastVelocity = FVector::ZeroVector;
	TWeakObjectPtr<ASunsetVehicle> KnownCar;
	TArray<FCall> Calls;
	FKnock Knock;
	TWeakObjectPtr<AActor> LastVictim; float LastVictimAt = -10.f;
	FVector CarVel[8]; int32 CarVelAt = 0;		// the player's car in the last frames: what it did before a crash
	FRandomStream Rng = FRandomStream(1967);
};
