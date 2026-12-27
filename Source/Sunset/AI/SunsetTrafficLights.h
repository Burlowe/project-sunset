#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetTrafficLights.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;

/** One mast from the "signals" list of city.json. Looks (yaw) at the cars it is for; the arm reaches to its right. */
struct FSunsetSignalHead { int32 Node, Phase; FVector Pos; float Yaw, Arm; };

/** Every traffic light and walk signal of the town in one actor. Phases come only from USunsetCity::SignalPhaseNow.
 *  Uses /Game/Sunset/Props/SM_signal_pole, _arm, _head and _ped. Lamps: one instanced mesh per light state, where the slot
 *  Signal_Red, Signal_Yellow, ... has Glow = 1; a change of light moves the instance. Simple shapes stand in for missing meshes. */
UCLASS(NotPlaceable)
class SUNSET_API ASunsetTrafficLights : public AActor
{
	GENERATED_BODY()
public:
	ASunsetTrafficLights();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	static const TArray<FSunsetSignalHead>& LoadHeads();
	/** What the cars see: 0 red, 1 yellow, 2 green. */
	int32 Shown(int32 Mast) const { return Masts.IsValidIndex(Mast) ? Masts[Mast].State : 0; }
	int32 NumMasts() const { return Masts.Num(); }
	int32 NumWalkSignals() const { return Walks.Num(); }
private:
	struct FLamp { int32 Node = 0, Phase = 0, State = -1; TArray<FTransform> At; int32 First = 0; };	// all heads that show the same
	UInstancedStaticMeshComponent* Add(UStaticMesh* Mesh, bool bSolid, bool bShadow, const FLinearColor* Plain = nullptr, bool bLit = false);
	void Show(FLamp& L, int32 State, TArray<TObjectPtr<UInstancedStaticMeshComponent>>& Of, const FVector* Offsets);
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> HeadBy;	// red, yellow, green
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> WalkBy;	// walk, wait, dark
	TArray<FLamp> Masts, Walks;
	bool bHeadMesh = false, bWalkMesh = false;
	float Clock = 0.f;
};
