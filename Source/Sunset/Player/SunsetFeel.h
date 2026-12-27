#pragma once
#include "CoreMinimal.h"

/** Every number that shapes how the player feels, in one place. cm, seconds, degrees, km/h where the name says so. */
namespace Feel
{
	// --- on foot
	constexpr float WalkSpeed = 155.f, JogSpeed = 450.f, SprintSpeed = 730.f, CrouchSpeed = 165.f, StrafeSpeed = 260.f, WadeSpeed = 210.f;
	constexpr float Accel = 1350.f, SprintAccel = 900.f;			// 0 -> jog in about 0.35 s, jog -> sprint in about 0.4 s
	constexpr float WalkBrake = 460.f, Brake = 1080.f, SprintBrake = 1220.f;			// jog stops within a metre, sprint within about two
	constexpr float Friction = 5.2f, SprintFriction = 3.8f;			// how fast the velocity follows the stick: lower = wider curves
	constexpr float TurnTime = 0.10f, SprintTurnTime = 0.19f;		// smoothing time of the body's yaw
	constexpr float MaxTurnRate = 620.f, SprintMaxTurnRate = 330.f;
	constexpr float JumpSpeed = 430.f, Gravity = 1.35f, AirControl = 0.28f, StepHeight = 36.f;
	constexpr float SlopeMax = 53.f;	// degrees he can walk up. The kerbs of the town have an edge of 51: below that he only gets over it if one frame carries him across, which fails at high frame rates
	constexpr float CapsuleRadius = 34.f, CapsuleHalf = 92.f, CrouchHalf = 60.f;
	constexpr float SprintDrain = 1.f / 14.f, StaminaRest = 1.f / 7.f, JumpStamina = 0.06f, TiredUntil = 0.25f;

	// --- obstacles
	constexpr float VaultMin = 37.f, VaultMax = 112.f, ClimbMax = 214.f, VaultDepth = 150.f;	// thicker things are climbed onto instead of over
	constexpr float VaultTime = 0.72f, StepUpTime = 0.55f, ClimbTime = 1.25f;

	// --- camera on foot
	constexpr float ArmIdle = 285.f, ArmRun = 300.f, ArmSprint = 305.f, ArmCrouch = 240.f, ArmFight = 280.f;
	constexpr float Shoulder = 44.f, PivotUp = 47.f, PivotUpCrouch = 26.f;
	constexpr float PivotLag = 0.09f, PivotLagZ = 0.17f, PivotMaxLag = 46.f;
	constexpr float SprintFov = 7.f, ProbeRadius = 13.f, ZoomOutTime = 0.55f;
	constexpr float FollowDelay = 1.3f, FollowRate = 40.f;			// the camera drifts behind a running player when the mouse rests
	constexpr float MouseDegrees = 0.11f;							// per mouse count at sensitivity 1
	constexpr float StickDegrees = 190.f;							// per second, for test input
	constexpr float PitchMin = -68.f, PitchMax = 52.f;

	// --- camera in a car
	constexpr float CarFar = 230.f;									// added by the far view; distance, height and speed view angle come from vehicles.json
	constexpr float CarSpeedPull = 70.f, CarFullKmh = 210.f;
	constexpr float CarYawTime = 0.34f, CarYawTimeFast = 0.17f, CarFreeLookRest = 1.5f;

	// --- body
	constexpr float RegenDelay = 6.f, RegenRate = 2.6f, RegenUpTo = 50.f;
	constexpr float FallSafe = 600.f, FallDeadly = 1300.f;
	constexpr float WadeDepth = 45.f, SwimFrom = 130.f, StandFrom = 117.f, SwimFloat = 150.f, SwimSpeed = 135.f, SwimFast = 200.f;	// water over the feet, cm
	constexpr int32 HospitalFee = 180;
	constexpr float WedgedSeconds = 2.8f, HangSeconds = 1.4f, PocketSeconds = 8.f;		// so long he may push in vain between two things before the game frees him

	// --- fighting
	constexpr float PunchDamage = 13.f, FinisherDamage = 22.f, HeavyDamage = 36.f, BlockShare = 0.22f;
	constexpr float AimRange = 330.f, AimCone = 75.f, HitStop = 0.075f, HeavyHitStop = 0.13f;

	// --- cars
	constexpr float EnterRange = 480.f, EnterWalkLimit = 4.5f, BailKmh = 24.f;
	constexpr float SunkSeconds = 1.6f;								// after the engine drowned he swims out by himself
}
