#pragma once
#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Core/SunsetTypes.h"
#include "SunsetInterfaces.generated.h"

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class USunsetInteractable : public UInterface { GENERATED_BODY() };

/** Anything the player can use with the interact key: car doors, shop counters, mission givers, vending machines. */
class SUNSET_API ISunsetInteractable
{
	GENERATED_BODY()
public:
	virtual bool CanInteract(const APawn* By) const { return true; }
	/** Turkish, short, without the key name: "Araca bin", "Alışveriş yap". */
	virtual FText GetInteractionText(const APawn* By) const = 0;
	virtual void Interact(APawn* By) = 0;
	virtual FVector GetInteractionLocation() const = 0;
	virtual float GetInteractionRadius() const { return 220.f; }
	/** The highest priority in range wins; ties go to the nearest. */
	virtual int32 GetInteractionPriority() const { return 0; }
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class USunsetDamageable : public UInterface { GENERATED_BODY() };

class SUNSET_API ISunsetDamageable
{
	GENERATED_BODY()
public:
	/** Returns the damage really taken. */
	virtual float TakeSunsetDamage(const FSunsetDamageEvent& Event) = 0;
	virtual bool IsDead() const { return false; }
	virtual bool IsPolice() const { return false; }
};
