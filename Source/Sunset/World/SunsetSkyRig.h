#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetSkyRig.generated.h"

class UDirectionalLightComponent; class USkyLightComponent; class USkyAtmosphereComponent; class UExponentialHeightFogComponent; class UVolumetricCloudComponent; class UPostProcessComponent; class UMaterialInstanceDynamic; class UTexture2D; class USunsetSky;

/** The lights, air, clouds, rain and colour grading that follow USunsetSky. Takes over the sky actors of the level if there are any (they must be movable) and adds what is missing. */
UCLASS()
class SUNSET_API ASunsetSkyRig : public AActor
{
	GENERATED_BODY()
public:
	ASunsetSkyRig();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override { RenewLight(false); Super::EndPlay(Reason); }
	/** Called by USunsetSky every frame. */
	void Follow(const USunsetSky& Sky, float DeltaTime);
	/** Trying looks without building: a file with lines "key <row> <18 numbers>" "set <number of the field in FSkyTune> <value>" or "cvar <name> <value>"; what it does not name is back at its value in the code. Also: -SkyLook=file. */
	static bool TryLook(const FString& File);
	void ShowBolt(const FVector& Where, int32 Kind, float Yaw);
	/** Exposure (EV100) the grading aims for now; the automatic exposure may leave it by a small range only. */
	float GetTargetEV() const { return TargetEV; }

	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Moon;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> FlashLight;
	UPROPERTY() TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY() TObjectPtr<UPostProcessComponent> UnderWater;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> RainMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> SplashMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> LitterMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GullMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Bolt;
private:
	template <class T> T* Adopt(const TCHAR* Name);
	UStaticMeshComponent* AddMesh(const TCHAR* Mesh, const TCHAR* Material, float Bounds);
	void UpdateRoofs(const FVector& Eye, bool bRaining);
	void Grade(const USunsetSky& Sky);
	void ApplyTune();
	void TickRooms(float DeltaTime);
	void RenewLight(bool bOn);
	bool bRenewing = false; int32 Usual[3] = {};
	UPROPERTY() TArray<TObjectPtr<UPostProcessComponent>> Rooms;

	/** Heights of what lies under the open sky around the camera (64 x 64 cells, wraps like a tile), so rain stops at roofs and splashes sit on the ground. */
	static constexpr int32 RoofN = 64; static constexpr float RoofCell = 75.f;
	UPROPERTY() TObjectPtr<UTexture2D> RoofMap;
	TArray<float> Roofs; TArray<FIntPoint> RoofKeys; int32 RoofCursor = 0; bool bRoofsDirty = false; float RoofUpload = 0.f;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BoltMaterial;
	int32 ShownQuality = -1; float SlowTimer = 0.f, TargetEV = 12.f, BoltAge = 9.f, GradedEV = -100.f, JumpLeft = 0.f;
	FVector SunShown = FVector::ZeroVector, MoonShown = FVector::ZeroVector;
};
