#pragma once
#include "CoreMinimal.h"
#include "Core/SunsetTypes.h"

/** What the police may do at one number of stars. cm, cm/s, seconds unless named. */
struct FSunsetPoliceLevel { int32 Cars = 0, Crew = 1, Fine = 0; float Top = 2700.f, Lateral = 560.f, NudgeSpeed = 0.f, NudgeEvery = 0.f, Search = 18.f, SpawnEvery = 5.f, BlockEvery = 0.f, Sight = 1.f, Near = 10500.f, Again = 1.5f; };

/** Content/Data/police.json. The key list with meanings and units is its "_doc" entry. Distances here are cm. */
struct FSunsetPoliceRules
{
	float StarAt[6] = { 0, 10, 28, 55, 95, 150 };
	TMap<FName, float> Heat, Phone;
	float Cool = 0.35f, Evade = 0.45f, Repeat = 1.8f, RepeatShare = 0.3f, Bump = 13.f; int32 EvadeMax = 2;
	float WitnessRange = 3800, CallMin = 6, CallMax = 10, Forget = 17000;
	float SeeCalm = 5500, SeeChase = 12500, SeeFoot = 6200, Night = 0.66f, Rain = 0.8f, Crouch = 0.55f, Disguise = 0.3f, Near = 900, ConeCalm = 65, ConeAlert = 105, Hear = 2600;
	float IndoorsFaster = 1.8f, DisguiseFaster = 1.6f, Circle0 = 3500, CircleGrow = 700, CircleMax = 17000, TipSeen = 6, TipSet = 16;
	float ArrestSeconds = 2, Slow = 130, Reach = 175, ReachCar = 150;
	float SpeedingKmh = 98, SpeedingSeconds = 1.1f;
	int32 TaserFrom = 4; float TaserMin = 240, TaserMax = 850, TaserAim = 0.75f, TaserEvery = 11, TaserPause = 5.5f, TaserHold = 0.9f, TaserDamage = 6;
	int32 PatrolCars = 2, Walkers = 2; float PatrolKmh = 36;
	FSunsetPoliceLevel Level[6];		// index = stars; 0 is never used
	static const FSunsetPoliceRules& Get();
	float HeatOf(FName Crime) const { const float* H = Heat.Find(Crime); return H ? *H : 0.f; }
	int32 StarsFor(float H) const { int32 S = 0; while (S < 5 && H >= StarAt[S + 1]) ++S; return S; }
	const FSunsetPoliceLevel& At(int32 Stars) const { return Level[FMath::Clamp(Stars, 1, 5)]; }
};
