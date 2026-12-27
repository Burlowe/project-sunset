#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SunsetStage.generated.h"

class ASunsetVehicle;
class UMaterialInstanceDynamic;
class UCameraComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/** The camera behind the menus: slow flights over the city for the main menu, a round platform over the sea for cars, a look at the player for clothes. */
UCLASS()
class SUNSET_API ASunsetStage : public AActor
{
	GENERATED_BODY()
public:
	enum class EMode : uint8 { Off, City, Car, Person };
	ASunsetStage();
	virtual void Tick(float DeltaTime) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	void ShowCity();
	/** The car appears after a short moment, so scrolling through a list stays smooth. */
	void ShowCar(FName Model, const FLinearColor& Paint, float Health = 1.f);
	void ShowPlayer();
	void Off();
	/** Turns the camera around the car or the person, degrees. */
	void Turn(float Degrees) { Spin += Degrees; }
	EMode GetMode() const { return Mode; }
	/** Forget the pictures of the first moment (history of the anti-aliasing, clouds, light): what goes wrong in it would stay for as long as the paused window is open. Off only for comparison, see the test QaStage. */
	static inline bool bCleanStart = true;
	/** The renderer goes on collecting pictures while the game is paused behind the window (see Take). Off only for comparison, see the test Vis. */
	static inline bool bLiveView = true;
	static inline bool bGuard = true;
	/** Jumps to one of the flights over the city. */
	void SetShot(int32 Index);
	ASunsetVehicle* GetCar() const { return Car.Get(); }

private:
	void Take(EMode NewMode);
	void PlaceShot(float T);
	void SwapCar();
	EMode Mode = EMode::Off;
	int32 Shot = 0; float ShotTime = 0.f, Yaw = 0.f, Spin = 0.f, CarWait = -1.f, Settle = 0.f; float StageAge = 0.f; bool bFading = false;
	FName WantModel, HaveModel; FLinearColor WantPaint = FLinearColor::White; float WantHealth = 1.f;
	float OldYaw = 0.f, OldHour = -1.f; FRotator PersonFace = FRotator::ZeroRotator;
	TWeakObjectPtr<ASunsetVehicle> Car;
	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Table;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Rim;
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Lights;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RimGlow;
};
