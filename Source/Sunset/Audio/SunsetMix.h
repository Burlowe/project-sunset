#pragma once
#include "CoreMinimal.h"

/**
 * Every number that shapes how the game sounds as a whole. Loudness, reach and random spread of single sounds: Tools/audio/bank.py
 * (written to Content/Data/sounds.json). Volumes are linear, distances in cm unless the name says metres.
 */
namespace SunsetMix
{
	// --- what the engine takes away on the way to the speaker, given back so that the loudness in the table is what arrives (test AudioLevels)
	constexpr float Headroom = 1.4125f;				// PlatformHeadroomDB=-3 in Engine/Config/Windows/BaseWindowsEngine.ini
	constexpr float MonoSplit = 1.4125f;			// a mono voice goes half and half to two speakers

	// --- buses
	constexpr float FadeInSeconds = 1.5f;			// the whole mix after a level start
	constexpr float DuckMusic = 0.30f, DuckAmbience = 0.65f, DuckEffects = 0.70f;	// while somebody speaks
	constexpr float PauseMusic = 0.45f, PauseAmbience = 0.35f;
	constexpr float MenuEffects = 0.25f;			// the running city behind the main menu
	constexpr float CarAmbience = 0.72f, CarMuffle = 0.55f;	// the world seen from the own car: quieter, windows closed

	// --- cars
	constexpr int32 NumCars = 9;					// cars with their own voices, the own one included
	constexpr float CarReach = 9500.f;				// farther cars are part of the city bed
	constexpr float SirenReach = 34000.f;
	constexpr float SpeedOfSound = 34300.f;
	constexpr float EngineIdle = 0.42f, EngineFull = 1.0f;	// loudness of the engine by load and speed
	constexpr float OtherEngine = 0.75f;			// somebody else's engine at the same distance
	constexpr float OwnTyres = 0.55f, OtherTyres = 0.8f;
	constexpr float LoadUp = 14.f, LoadDown = 9.f;	// how fast the sound follows the foot, 1/s
	constexpr float RpmUp = 14.f, RpmDown = 10.f;
	constexpr float WindFull = 175.f;				// km/h at which the wind is at full level
	constexpr float KerbPush = 45.f;				// cm/s of sudden upward speed that is heard as a thump
	constexpr float CrashFrom = 7.f, CrashMedium = 32.f, CrashLarge = 68.f;	// km/h of impact

	// --- voices without words in fights: how often a blow is answered, and the rest between two of one person in seconds
	constexpr float VoiceHit = 0.45f, VoiceHeavy = 0.85f, VoiceEffort = 0.4f;
	constexpr double VoiceGap = 1.3;

	// --- spoken dialogue: files are levelled to -20 LUFS
	constexpr float VoiceGain = 1.35f;
	constexpr float VoiceNear = 600.f, VoiceReach = 3000.f;	// cm: full loudness up to here, silent this much farther
	constexpr float VoiceFind = 4000.f;				// a speaker farther away than this is heard like somebody beside the player

	// --- places (metres, city plan)
	constexpr float ShoreY = -268.f;				// mean water line in the west
	constexpr float SandY = -200.f;
	constexpr float BayY = 318.f;					// water line in the east
	constexpr float SeaFade = 430.f;				// the surf is gone at this distance from the water
	constexpr float BedSpeed = 0.35f;				// beds change slowly, 1/s

	// --- music
	constexpr float RadioFade = 1.6f;
	constexpr int32 PursuitStars = 2;				// from here the pursuit music takes over from the radio
	constexpr int32 PursuitHighStars = 3;
}
