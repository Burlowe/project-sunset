#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AI/SunsetPerson.h"
#include "Core/SunsetTypes.h"
#include "SunsetCrowd.generated.h"

struct FSunsetRoadBody;
class UAnimSequence;
class USunsetTraffic;
class USunsetCity;

/** Somebody on a zebra crossing, or waiting to be let across (bWaiting). T: cm from the A end of the edge; Dir: +1 towards B. */
struct FSunsetCrosser { int32 Edge; float T, Dir, Speed; bool bWaiting; };

/** Something a person says now; the HUD may show it above the head. */
struct FSunsetBark { TWeakObjectPtr<AActor> Speaker; FText Text; FVector Head = FVector::ZeroVector; float Left = 0.f, Age = 0.f; };

enum class ESunsetReaction : uint8 { Scared, CarHit, Robbed, Punched, Bumped, NearMiss };
enum class ESunsetBark : uint8 { Angry, Scared, Bumped, Hurt, Film, Robbed, Fight, NearMiss, Greet };

DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetBarkSignature, AActor* /*Speaker*/, const FText&);

/** Pedestrians around the player. Owner: AI folder, crowd. */
UCLASS()
class SUNSET_API USunsetCrowd : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetCrowd* Get(const UObject* WorldContext);
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetCrowd, STATGROUP_Tickables); }
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	float Density = 1.f;
	/** Removes pedestrians within the radius (scripted people stay). No new ones appear there for a while. */
	virtual void ClearArea(const FVector& Where, float Radius);
	virtual int32 NumPeople() const { return People.Num(); }
	/** A talking or waiting person for a mission or a shop. Look: "any", "male", "female", "police", or a named character of people.json.
	 *  Ground: the floor under his feet. Cast the result to ASunsetPerson for WalkTo, SitAt, PlayAnim, EnterVehicle, SetTalkingTo. */
	virtual class APawn* SpawnActorPerson(FName Look, const FTransform& Ground);

	/** What people say right now, with the place above the head. */
	const TArray<FSunsetBark>& GetBarks() const { return Barks; }
	FSunsetBarkSignature OnBark;
	void Shout(AActor* Speaker, ESunsetBark What);
	void Bark(AActor* Speaker, const FText& Text, float Seconds = 2.6f);

	// --- for the other AI systems and tests
	const TArray<TObjectPtr<ASunsetPerson>>& GetPeople() const { return People; }
	const TArray<FSunsetCrosser>& GetCrossers() const { return Crossers; }
	/** People who are on the road outside a crossing, for drivers. */
	void AddRoadBodies(TArray<FSunsetRoadBody>& Out) const;
	/** Somebody already sitting in the car. Seat 0 is set as its driver. */
	ASunsetPerson* MakeRider(ASunsetVehicle* Vehicle, int32 Seat);
	void React(ASunsetPerson* Person, AActor* Because, ESunsetReaction What);
	/** Back to the pool. */
	void Retire(ASunsetPerson* Person);
	/** Corner points of a way along the pavements. */
	TArray<FVector> FindWalk(const FVector& From, const FVector& To) const;
	UAnimSequence* FindAnim(FName Name);
	/** One of the variants of a clip, always the same one for the same seed. Name: a set of Content/Data/anim_sets.json ("walk_m") or its first clip ("Talk_01"). */
	FName Variant(FName Name, uint32 Seed) const;
	/** Ground speed in cm/s at which the feet of the clip do not slide, or Default. */
	float AnimSpeed(FName Name, float Default) const { const float* S = AnimSpeeds.Find(Name); return S ? *S : Default; }
	const TMap<FName, FSunsetLook>& GetLooks() const { return Looks; }
	/** Wanted: an id, a tag, "any" (people in town), "seaside" (promenade) or "swim" (on the sand). */
	const FSunsetLook* ChooseLook(FName Wanted, int32 Seed) const;
	float LastMs = 0.f;

private:
	TMap<FName, TArray<FName>> AnimSets; TMap<FName, float> AnimSpeeds; void LoadAnimSets();
	friend class ASunsetPerson;
	struct FEdgeInfo { FVector2D A, Dir; float Len, Min, Max, ZA, ZB; };		// lateral room, right of A->B positive
	struct FPost { FTransform T; FName Kind; int32 Group; float Chance; uint8 When; FName Look; };	// When: 0 always, 1 by day, 2 evening and night
	struct FQuiet { FVector P; float R, Left; };

	void LoadLooks();
	void BuildEdges();
	void BuildPosts();
	void Populate(float Dt);
	void Contacts(float Dt);		// cars and the running player that touch people
	void Decide(ASunsetPerson* P);	// after the first fright: run, crouch or film
	ASunsetPerson* Take(FName Look, int32 Seed);
	bool Hidden(const FVector& P, float NearOk) const;
	static bool Fits(const FSunsetLook& L, FName Wanted);
	static FName LookFor(const FVector& P);		// what people wear at this place
	void OnPanic(const FVector& Where, float Radius, AActor* Cause);
	void OnCrime(ESunsetCrime Crime, const FVector& Where, APawn* Offender, AActor* Victim);
	bool IsQuiet(const FVector& P) const;
	FVector EdgePoint(int32 Edge, float Along, float Lateral) const;
	float NearestEdge(const FVector& P, int32& OutEdge, float& OutAlong, bool bNoCrossing) const;

	TWeakObjectPtr<const USunsetCity> City;
	TWeakObjectPtr<USunsetTraffic> Cars;
	UPROPERTY() TArray<TObjectPtr<ASunsetPerson>> People;		// walking, standing, sitting, mission people
	UPROPERTY() TArray<TObjectPtr<ASunsetPerson>> Riders;		// in traffic cars
	UPROPERTY() TArray<TObjectPtr<ASunsetPerson>> Pool;
	UPROPERTY() TMap<FName, TObjectPtr<UAnimSequence>> Anims;
	UPROPERTY() TMap<FString, TObjectPtr<class USkeletalMesh>> Meshes;
	TMap<FName, FSunsetLook> Looks;
	TArray<FEdgeInfo> Edges;
	TArray<FPost> Posts; TMap<int32, TWeakObjectPtr<ASunsetPerson>> PostUser; TMap<int32, float> PostClosed;
	TMap<FIntPoint, TArray<FVector2D>> Poles;					// lamp posts and light masts
	TArray<FSunsetCrosser> Crossers;
	TArray<FSunsetBark> Barks;
	TArray<FQuiet> Quiet;
	FRandomStream Rng = FRandomStream(9011);
	float SpawnIn = 0.f, PostIn = 0.f; uint32 Frame = 0; int32 PostScan = 0; float StartFill = 0.f; FVector LastBody = FVector(1e8);
	int32 Dolls = 0;
};
