#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "SunsetLamps.generated.h"

class ULocalLightComponent; class UInstancedStaticMeshComponent; class UMaterialInstanceDynamic;

UENUM(BlueprintType)
enum class ESunsetLamp : uint8
{
	Road,		// street lamp: warm cone from the end of its arm
	Path,		// promenade and park lamp: soft light in all directions
	Neon,		// coloured glow of a sign on wall and pavement
	Wall,		// lamp at a door or shop front
	Flood,		// strong cone: petrol station roof, sports field, facade
	Festoon		// string of small bulbs
};
UENUM(BlueprintType)
enum class ESunsetFlicker : uint8 { None, Neon /*short drop-outs now and then*/, Broken /*dies and comes back*/, Fire, Pulse /*slow breathing, club signs*/ };

/** What one night light is. Zero means: the usual value of its kind (table in SunsetLamps.cpp). */
USTRUCT(BlueprintType)
struct FSunsetLampSpec
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") ESunsetLamp Kind = ESunsetLamp::Wall;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") FLinearColor Color = FLinearColor(0, 0, 0, 0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") float Lumens = 0.f;
	/** Reach in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") float Radius = 0.f;
	/** Half angle in degrees; 0 kind default, 180 shines everywhere. The cone points along the actor's X axis. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") float Cone = 0.f;
	/** Length of a neon tube or light strip along the Y axis, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") float Length = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") ESunsetFlicker Flicker = ESunsetFlicker::None;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") bool bGlow = true;		// a small halo that stays visible from far away
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") bool bAlwaysOn = false;	// also by day (tunnels, garages)
};

/** A night light the level builder places. It only describes the light; USunsetLamps switches and draws it. */
UCLASS()
class SUNSET_API ASunsetNightLight : public AActor
{
	GENERATED_BODY()
public:
	ASunsetNightLight();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") FSunsetLampSpec Spec;
	/** Optional glowing mesh (sign, bulb). Its material gets EmissiveParameter: 0 off, 1 on, with the flicker. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp") FName EmissiveParameter = TEXT("Glow");
	int32 LampId = INDEX_NONE;
};

/** Holds the components of the lamps. */
UCLASS()
class ASunsetLampRig : public AActor
{
	GENERATED_BODY()
public:
	ASunsetLampRig();
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Glow;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Posts;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Insects;
};

/**
 * All lamps of the town: the street lights of USunsetCity, ASunsetNightLight actors, Content/Data/night_lights.json and everything tagged NightLight.
 * Real lights exist only near the camera, shadows only at the nearest few; far lamps are glowing dots.
 */
UCLASS()
class SUNSET_API USunsetLamps : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetLamps* Get(const UObject* WorldContext);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetLamps, STATGROUP_Tickables); }

	/** At: light position, X axis = where a cone points. Returns an id for RemoveLamp and SetLampBroken. */
	int32 AddLamp(const FTransform& At, const FSunsetLampSpec& Spec, UMeshComponent* EmissiveMesh = nullptr, FName EmissiveParameter = NAME_None);
	void RemoveLamp(int32 Id);
	/** A lamp a car knocked over, for example. */
	void SetLampBroken(int32 Id, bool bBroken);
	/** Nearest working lamp, or INDEX_NONE. */
	int32 NearestLamp(const FVector& To, float MaxDistance, FVector* OutPosition = nullptr) const;
	int32 NumLamps() const { return Lamps.Num(); }
	int32 NumLit() const;
	/** Lamps inside buildings that never switch off. */
	int32 NumAlwaysOn() const;
	int32 NumLightsNear() const { return ActiveLights; }
	int32 NumShadows() const { return ActiveShadows; }

private:
	struct FLamp
	{
		FTransform At; FSunsetLampSpec Spec; float Delay = 0.f, Level = 0.f, Shown = -1.f, Phase = 0.f; bool bOn = false, bBroken = false, bUsed = true, bShadow = false; int32 Glow = INDEX_NONE;
		TWeakObjectPtr<ULocalLightComponent> Light; TWeakObjectPtr<UMeshComponent> Mesh; FName Parameter;
	};
	void ReadLevel();
	void SortNear(const FVector& Eye);
	ULocalLightComponent* MakeLight(const FLamp& L);
	void Show(FLamp& L, float Time);
	TArray<FLamp> Lamps; TArray<int32> Near; TArray<int32> Changing; float Timer = 0.f, OnSince = 0.f; bool bWereOn = false; int32 ActiveLights = 0, ActiveShadows = 0;
	TArray<TWeakObjectPtr<ULocalLightComponent>> FreeSpots, FreePoints;
	UPROPERTY() TObjectPtr<ASunsetLampRig> Rig;
};
