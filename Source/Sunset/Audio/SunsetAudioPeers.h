#pragma once
#include "CoreMinimal.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"
#include "EngineUtils.h"
#include "Missions/SunsetMissions.h"
#if __has_include("Missions/SunsetMissionActors.h")
#include "Missions/SunsetMissionActors.h"
#define SUNSET_HAS_CAST 1
#else
#define SUNSET_HAS_CAST 0
#endif
#if __has_include("AI/SunsetPerson.h")
#include "AI/SunsetPerson.h"
#define SUNSET_HAS_PERSON 1
#else
#define SUNSET_HAS_PERSON 0
#endif

/** Functions the vehicle and world teams add to their classes while this is written. Each one is used as soon as it exists, with a plain substitute until then. */
namespace SunsetPeers
{
	/** 0 calm .. 1 storm. */
	template <class T> float Wind(const T* Sky)
	{
		if (!Sky) return 0.3f; if constexpr (requires { Sky->GetWind(); }) return Sky->GetWind();
		else { const ESunsetWeather W = Sky->GetWeather(); return W == ESunsetWeather::Storm ? 0.95f : W == ESunsetWeather::Rain ? 0.6f : W == ESunsetWeather::Overcast ? 0.42f : 0.25f; }
	}
	/** Metres from a point to the western or eastern water line, 0 over water. MeanShore: the straight line used without the real one. */
	template <class T = USunsetSky> float ToWater(const FVector& P, float MeanShore) { if constexpr (requires { T::DistanceToShore(P); }) return FMath::Max(0.f, -T::DistanceToShore(P) / 100.f); else return FMath::Max(0.f, float(P.Y) / 100.f - MeanShore); }
	/** Every car, without copying the list when the vehicle manager offers it. */
	template <class T = ASunsetVehicle> decltype(auto) AllCars(const UWorld* World) { if constexpr (requires { T::All(World); }) return (T::All(World)); else return T::GetAll(World); }
	template <class T> bool EngineRuns(const T* Car) { if constexpr (requires { Car->IsEngineOn(); }) return Car->IsEngineOn() || Car->GetMode() == ESunsetVehicleMode::Kinematic; else return !Car->IsWrecked() && (Car->GetDriver() || Car->GetMode() == ESunsetVehicleMode::Kinematic); }
	/** The mission shows this line right now (and not a shop, a policeman or a test). */
	template <class T = USunsetMissions> bool MissionShows(const UObject* World, const FText& Line) { if constexpr (requires(T* M) { M->CurrentLine(); }) { const T* M = T::Get(World); const auto* L = M ? M->CurrentLine() : nullptr; return L && L->Text.EqualTo(Line); } else return false; }
	/** Any line is on screen. */
	template <class T = USunsetMissions> bool MissionTalks(const UObject* World) { if constexpr (requires(T* M) { M->CurrentLine(); }) { const T* M = T::Get(World); return M && M->CurrentLine() != nullptr; } else return true; }
	/** A mission films a conversation right now. */
	inline bool DialogueShot(const UObject* World) { const USunsetMissions* M = USunsetMissions::Get(World); return M && M->bDialogueCamera; }
	/** The nearest person of a mission who looks like this. */
	inline AActor* FindSpeaker(UWorld* World, FName Look, const FVector& Near, float Within)
	{
		AActor* Best = nullptr;
#if SUNSET_HAS_CAST
		double D = FMath::Square(double(Within)); for (TActorIterator<ASunsetMissionPerson> It(World); It; ++It) if (It->Look == Look) if (const double E = FVector::DistSquared(It->GetActorLocation(), Near); E < D) { D = E; Best = *It; }
#endif
		return Best;
	}
	/** Which set of voices somebody has. The player is a man; whoever does not say it counts as one. */
	inline bool IsWoman(const AActor* Who)
	{
#if SUNSET_HAS_PERSON
		if (const ASunsetPerson* P = Cast<ASunsetPerson>(Who)) return !P->IsMale();
#endif
		return false;
	}
}
