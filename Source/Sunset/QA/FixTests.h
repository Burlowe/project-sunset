#pragma once
#include "CoreMinimal.h"
#include "Audio/SunsetAudioBank.h"
#include "QA/MissionTests.h"
#include "QA/PlayerTests.h"
#include "QA/UITests.h"
#include "QA/VehicleTests.h"
#include "FixTests.generated.h"

/** Findings of the review that no other test covers. TestMap: hospital counter, a respawn timer that comes too late, a save under an awning, the blur option. */
UCLASS() class USunsetTest_FixLife : public USunsetPlayerTest { GENERATED_BODY() public: virtual void Begin() override; };

/** "Kaydet" while he sits in his damaged car: the save has the damage of this moment. TestMap. */
UCLASS() class USunsetTest_FixSave : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; virtual float TimeLimit() const override { return 40.f; } };

/** A light blow and a hard one 30 ms later: both count. TestMap; run it also with -UseFixedTimeStep -FPS=144, where the second one used to be lost. */
UCLASS() class USunsetTest_FixCrash : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override;
	UPROPERTY() TObjectPtr<ASunsetVehicle> V; int32 Crashes = 0; float Hardest = 0.f, First = 0.f, Entry = 0.f, FirstAt = 0.f, HardAt = 0.f, WallAt = 0.f;
};

/** A car is set down on top of another one again and again, as a script may do it: both stay whole. Afterwards a wall still hurts. TestMap. */
UCLASS() class USunsetTest_FixPlace : public USunsetVehicleTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override;
	UPROPERTY() TObjectPtr<ASunsetVehicle> A; UPROPERTY() TObjectPtr<ASunsetVehicle> B; UPROPERTY() TObjectPtr<ASunsetVehicle> C; float Next = 1.f; int32 Drops = 0;
};

/** Loops that fade out remove themselves; the club is heard inside the club, shops are noticed. SantaVela or TestMap, needs a mixer: add -enablesound -DeterministicAudio -Deterministic -FPS=30. */
UCLASS() class USunsetTest_FixSound : public USunsetPlayerTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override;
	int32 Voices() const;
	UPROPERTY() FSunsetLoop Loop;
};

/** Up the kerb from a standstill, jogging and walking, at places all over the town: with the old slope limit (only noted) and with the real one. SantaVela. */
UCLASS() class USunsetTest_FixKerb : public USunsetPlayerTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual float TimeLimit() const override { return 200.f; }
	void Look();
	void Try(float Slope, bool bWalking);
	struct FKerb { FVector At, Dir; }; TArray<FKerb> Kerbs;
	int32 Next = 0, Over = 0, Tries = 0, Frames = 0; float Clock = 0.f; FString Stuck;
};

/** Benny's noises in "Narin Yolcu": which one comes when. The car is carried through the air, so that every bend is the same. SantaVela or Greybox. */
UCLASS() class USunsetTest_FixBenny : public USunsetMissionPlayer
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float DeltaTime, float Time) override; virtual float TimeLimit() const override { return 150.f; }
	/** Bend: sideways, Push: forward acceleration, m/s2. */
	void Carry(float Dt, float Bend, float Push);
	struct FHeard { FName Name; float At; bool bTalking, bAtHim; }; TArray<FHeard> Heard;
	int32 Part = 0; float T = 0.f, Clock = 0.f, Yaw = 0.f, Speed = 15.f;
};
