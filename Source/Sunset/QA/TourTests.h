#pragma once
#include "CoreMinimal.h"
#include "QA/SunsetTest.h"
#include "TourTests.generated.h"

/** The same camera positions at every stage of the project, for comparison pictures. -TourHour=18.6 -TourSet=kisa|tam */
UCLASS()
class USunsetTest_Tour : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 280.f; }
private:
	struct FView { FString Name; FVector From, To; float Fov; };
	TArray<FView> Views; int32 Index = -1; float Next = 0.f; bool bShot = false; double FrameSum = 0; int32 Frames = 0;
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
};

/** Pictures of everything that carries a name: cars, the police car, the signs of the service buildings. Map: SantaVela. */
UCLASS()
class USunsetTest_Names : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 200.f; }
private:
	struct FView { FString Name; FVector From, To; float Fov; };
	TArray<FView> Views; int32 Index = -1; float Next = 0.f; bool bShot = false;
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
};
