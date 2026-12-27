#pragma once
#include "CoreMinimal.h"
#include "SunsetTypes.generated.h"

/** What the player can be wanted for. Heat values live in the wanted system. */
UENUM(BlueprintType)
enum class ESunsetCrime : uint8 { None, RecklessDriving, HitVehicle, PropertyDamage, HitPedestrian, Assault, VehicleTheft, KilledPedestrian, AssaultedPolice, KilledPolice };

UENUM(BlueprintType)
enum class ESunsetNotify : uint8 { Info, Success, Warning, Money, Police, Mission };

UENUM(BlueprintType)
enum class ESunsetDamage : uint8 { Melee, Vehicle, Fall, Explosion, Water, Taser, Script };

UENUM(BlueprintType)
enum class ESunsetWeather : uint8 { Clear, PartlyCloudy, Overcast, Rain, Storm };

UENUM(BlueprintType)
enum class ESunsetVehicleMode : uint8
{
	Physics,	// full simulation: player, police in pursuit, cars that were hit
	Kinematic,	// moved by the traffic system along lanes, cheap
	Parked		// asleep until touched or entered
};

USTRUCT(BlueprintType)
struct FSunsetDamageEvent
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadWrite) float Amount = 0.f;
	UPROPERTY(BlueprintReadWrite) ESunsetDamage Type = ESunsetDamage::Script;
	/** Velocity change in cm/s that the hit should give the victim. */
	UPROPERTY(BlueprintReadWrite) FVector Impulse = FVector::ZeroVector;
	UPROPERTY(BlueprintReadWrite) FVector Location = FVector::ZeroVector;
	/** The thing that hit (a car, a fist's owner). */
	UPROPERTY() TWeakObjectPtr<AActor> Causer;
	/** The pawn responsible for it, for crime reports. */
	UPROPERTY() TWeakObjectPtr<APawn> Responsible;
};

/** Metres in layout data, centimetres in the engine. World axes: +X north, +Y east, the ocean is to the west (-Y). */
namespace Sunset
{
	constexpr float M = 100.f;
	/** Small clear thickness between stacked flat surfaces, in cm. */
	constexpr float CurbHeight = 15.f;
}
