#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetVehicleFx.generated.h"

class UInstancedStaticMeshComponent;

/** One smoke, dust, spray or fire ball. */
struct FSunsetPuff
{
	FVector P = FVector::ZeroVector, V = FVector::ZeroVector; FLinearColor Color = FLinearColor(.7f, .7f, .72f);
	float Age = 0, Life = 1.5f, Size0 = 40, Size1 = 220, Alpha = .4f, Heat = 0, Rise = 40, Drag = 1.6f, Turn = 0, TurnRate = 0; int32 Cell = 0;
};
struct FSunsetBit { FVector P, V; FQuat Q; FVector Spin, Size; FLinearColor Color; float Age = 0, Life = 2, Floor = 0, Power = 1; bool bSpark = false; };

/** All small effects of cars: smoke, dust, fire, sparks, glass and plastic bits, skid marks. One per world, fixed budgets, everything in four instanced meshes. */
UCLASS()
class SUNSET_API ASunsetVehicleFx : public AActor
{
	GENERATED_BODY()
public:
	ASunsetVehicleFx();
	void AddPuff(const FSunsetPuff& P);
	void Sparks(const FVector& At, const FVector& Dir, int32 Count, float Speed = 700);
	void Chips(const FVector& At, const FVector& Dir, int32 Count, const FLinearColor& Color, float Size = 3, float Speed = 450);
	/** A piece of tyre mark between two ground points. Surface: 0 rubber, 1 sand, 2 grass or soil. */
	void Skid(const FVector& A, const FVector& B, const FVector& Normal, float Width, float StrengthA, float StrengthB, int32 Surface);
	void Explosion(const FVector& At);
	void Update(float Dt, const FVector& Eye);
	int32 NumPuffs() const { return Puffs.Num(); }
	int32 NumSkids() const { return SkidTotal; }

	enum { MaxPuffs = 420, MaxBits = 260, MaxSkids = 1800 };
private:
	virtual void BeginPlay() override;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> PuffMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> SparkMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> ChipMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> SkidMesh;
	TArray<FSunsetPuff> Puffs; TArray<FSunsetBit> Bits; int32 SkidNext = 0, SkidTotal = 0, LastPuffs = 0, LastSparks = 0, LastChips = 0;
	TArray<FTransform> Tm; TArray<float> Data; TArray<TPair<float, int32>> Order;
	UInstancedStaticMeshComponent* Make(const TCHAR* Name, const TCHAR* Mesh, const TCHAR* Material, int32 Floats);
	void Push(UInstancedStaticMeshComponent* C, int32 Count, int32& Last, int32 Floats);
};
