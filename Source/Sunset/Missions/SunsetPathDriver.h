#pragma once
#include "CoreMinimal.h"

class ASunsetVehicle;

/** A drive through town as points 3 m apart, each with the speed a good driver has there. */
struct FSunsetTrack
{
	TArray<FVector> Points; TArray<float> Speed;	// m/s
	bool bLoop = false;
	static constexpr float Gap = 300.f;
	float Length() const { return FMath::Max(1, bLoop ? Points.Num() : Points.Num() - 1) * Gap; }
	/** LateralG and BrakeG in m/s2. */
	void Set(const TArray<FVector>& InPoints, bool bInLoop, float TopMs, float Lateral = 7.5f, float Brake = 6.5f, bool bStopAtEnd = false);
	/** Points of any spacing, such as a GPS route, to points 3 m apart. */
	static TArray<FVector> Even(const TArray<FVector>& In, bool bLoop = false);
	FVector At(float D, FVector* OutDir = nullptr) const;
	float SpeedAt(float D) const;
	/** Distance along the track of the nearest point, searched around a guess. */
	float Nearest(const FVector& P, float Guess, float Window = 6000.f) const;
	int32 Index(float D) const;
};

/** Drives a physics car along a track: race rivals, a courier to follow. */
struct FSunsetPathDriver
{
	TWeakObjectPtr<ASunsetVehicle> Car;
	const FSunsetTrack* Track = nullptr;
	float Along = 0.f;			// cm, keeps growing over laps
	float Lane = 0.f;			// own line beside the ideal one, cm to the right
	float Skill = 1.f;			// of the ideal speed
	float Scale = 1.f;			// rubber band
	float TopKmh = 400.f;
	bool bGo = false;
	/** The car never answered the pedals (no physics yet, or stuck for good): it slides along the track instead. */
	bool bGhost = false;
	void Start(ASunsetVehicle* InCar, const FSunsetTrack* InTrack, float InAlong, float InLane);
	void Tick(float Dt);
	/** Only decides about the pedals and the wheel. */
	void Think(float Dt, float& OutThrottle, float& OutSteer);
	float Remaining() const { return Track->Length() - Along; }

private:
	float Shift = 0.f, StuckTime = 0.f, BackTime = 0.f, LookIn = 0.f, GhostSpeed = 0.f, Blocked = 1.f, Wanted = 0.f; int32 Tries = 0;
	void PutBack();
};
