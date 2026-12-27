#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Core/SunsetInterfaces.h"
#include "Missions/SunsetMissions.h"
#include "SunsetMissionActors.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** A ring on the ground and, for places to go to, a soft column of light above it that grows with distance. */
UCLASS()
class SUNSET_API ASunsetMarker : public AActor
{
	GENERATED_BODY()
public:
	ASunsetMarker();
	static ASunsetMarker* Spawn(UWorld* World, const FVector& Pos, ESunsetMarker Kind, float Radius, bool bColumn = true);
	static FLinearColor ColorOf(ESunsetMarker Kind);
	void Setup(ESunsetMarker InKind, float InRadius, bool bInColumn);
	virtual void Tick(float DeltaTime) override;
	/** Follows a car or a person. */
	void Follow(AActor* A) { Leader = A; }
	void Move(const FVector& Pos) { SetActorLocation(Pos); }
	void SetOn(bool bIn) { bOn = bIn; SetActorHiddenInGame(!bIn); }
	/** 1 normal, less for the checkpoint after the next one. */
	float Strength = 1.f;
	bool bOn = true;
	ESunsetMarker Kind = ESunsetMarker::Target;
protected:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ring;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Column;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RingMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ColumnMat;
	TWeakObjectPtr<AActor> Leader;
	float Radius = 100.f; bool bColumn = true;
};

/** Something to use with the interact key: a mission giver, a clue, a shop door, a parcel to hand over. */
UCLASS()
class SUNSET_API ASunsetMissionSpot : public ASunsetMarker, public ISunsetInteractable
{
	GENERATED_BODY()
public:
	ASunsetMissionSpot();
	static ASunsetMissionSpot* Spawn(UWorld* World, const FVector& Pos, const FText& Text, ESunsetMarker Kind, float RingRadius, bool bColumn, TFunction<void(APawn*)> OnUse);
	virtual bool CanInteract(const APawn* By) const override;
	virtual FText GetInteractionText(const APawn* By) const override { return Text; }
	virtual void Interact(APawn* By) override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation() + FVector(0, 0, 90); }
	virtual float GetInteractionRadius() const override { return Reach; }
	virtual int32 GetInteractionPriority() const override { return Priority; }
	FText Text; float Reach = 230.f; int32 Priority = 10;
	TFunction<void(APawn*)> OnUse;
	TFunction<bool()> OnCheck;		// may refuse; empty: always usable
protected:
	UPROPERTY() TObjectPtr<class USphereComponent> Touch;
};

/** People of the missions: they talk, walk, sit in cars and, if they must, fight with their fists. */
UCLASS()
class SUNSET_API ASunsetMissionPerson : public ACharacter, public ISunsetDamageable
{
	GENERATED_BODY()
public:
	ASunsetMissionPerson();
	/** Look: an id or a tag of people.json. Without that file it becomes Manny or Quinn. */
	static ASunsetMissionPerson* Spawn(UWorld* World, FName Look, const FSunsetPlace& At, bool bFemale = false);
	virtual void Tick(float DeltaTime) override;

	/** Plays an animation of ours or Epic's in the body slot. False if it is not there yet. */
	bool Play(const FString& Anim, bool bLoop = false, float Blend = 0.25f, float Rate = 1.f);
	void StopAnim(float Blend = 0.25f);
	void Talk();
	void LookAt(AActor* A) { Watch = A; }
	void WalkTo(const FVector& P, float Speed = 170.f);
	bool IsWalking() const { return bWalking; }
	/** Walks to the door and sits down. */
	void Board(ASunsetVehicle* V, int32 Seat = 1, bool bInstant = false);
	void Leave();
	bool IsSeated() const { return bSeated; }
	ASunsetVehicle* GetSeatCar() const { return RideIn.Get(); }
	int32 GetSeat() const { return RideSeat; }

	void Fight(float InHealth, float InDamage);
	bool IsFighting() const { return bFight && !bDown; }
	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) override;
	virtual bool IsDead() const override { return bDown; }
	FName Look;
	float Health = 60.f;

private:
	void TickFight(float Dt);
	void GoDown(const FVector& Impulse);
	void SitNow();
	void HoldSeat();
	void FaceTo(const FVector& P, float Dt, float Speed = 8.f);
	TWeakObjectPtr<AActor> Watch; TWeakObjectPtr<ASunsetVehicle> RideIn;
	FVector Goal = FVector::ZeroVector; int32 RideSeat = 1;
	bool bWalking = false, bBoarding = false, bSeated = false, bFight = false, bDown = false;
	float WalkTime = 0.f, Damage = 8.f, AttackIn = 1.f, HitIn = -1.f, Stagger = 0.f, Side = 1.f, SeatWait = 0.f;
	int32 AttackIndex = 0;
};
