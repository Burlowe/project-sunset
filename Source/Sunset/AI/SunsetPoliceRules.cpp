#include "AI/SunsetPoliceRules.h"
#include "Sunset.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace SunsetPoliceRead
{
	using FObj = TSharedPtr<FJsonObject>;
	void Num(const FObj& O, const TCHAR* Key, float& Out, float Scale = 1.f) { double V; if (O && O->TryGetNumberField(Key, V)) Out = float(V) * Scale; }
	void Int(const FObj& O, const TCHAR* Key, int32& Out) { double V; if (O && O->TryGetNumberField(Key, V)) Out = FMath::RoundToInt32(V); }
	FObj Sub(const FObj& O, const TCHAR* Key) { const FObj* S; return O && O->TryGetObjectField(Key, S) ? *S : FObj(); }

	FSunsetPoliceRules Read()
	{
		FSunsetPoliceRules R; FString Text; FObj J; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/police.json");
		if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) || !J) UE_LOG(LogSunset, Warning, TEXT("Police rules missing or broken: %s"), *Path);
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (J && J->TryGetArrayField(TEXT("star_at"), A)) for (int32 I = 0; I < FMath::Min(5, A->Num()); ++I) R.StarAt[I + 1] = float((*A)[I]->AsNumber());
		for (const auto& P : { TPair<const TCHAR*, TMap<FName, float>*>(TEXT("heat"), &R.Heat), TPair<const TCHAR*, TMap<FName, float>*>(TEXT("phone"), &R.Phone) }) if (const FObj O = Sub(J, P.Key)) for (const auto& V : O->Values) P.Value->Add(FName(*FString(V.Key)), float(V.Value->AsNumber()));
		Num(J, TEXT("cool"), R.Cool); Num(J, TEXT("evade"), R.Evade); Int(J, TEXT("evade_max"), R.EvadeMax); Num(J, TEXT("repeat"), R.Repeat); Num(J, TEXT("repeat_share"), R.RepeatShare); Num(J, TEXT("bump"), R.Bump);
		FObj O = Sub(J, TEXT("witness")); Num(O, TEXT("range"), R.WitnessRange, 100); Num(O, TEXT("call_min"), R.CallMin); Num(O, TEXT("call_max"), R.CallMax); Num(O, TEXT("forget"), R.Forget, 100);
		O = Sub(J, TEXT("sight")); Num(O, TEXT("calm"), R.SeeCalm, 100); Num(O, TEXT("chase"), R.SeeChase, 100); Num(O, TEXT("foot"), R.SeeFoot, 100); Num(O, TEXT("night"), R.Night); Num(O, TEXT("rain"), R.Rain); Num(O, TEXT("crouch"), R.Crouch); Num(O, TEXT("disguise"), R.Disguise); Num(O, TEXT("near"), R.Near, 100); Num(O, TEXT("cone_calm"), R.ConeCalm); Num(O, TEXT("cone_alert"), R.ConeAlert); Num(O, TEXT("hear"), R.Hear, 100);
		O = Sub(J, TEXT("search")); Num(O, TEXT("indoors"), R.IndoorsFaster); Num(O, TEXT("disguise"), R.DisguiseFaster); Num(O, TEXT("tip_seen"), R.TipSeen); Num(O, TEXT("tip_mission"), R.TipSet); if (O && O->TryGetArrayField(TEXT("circle"), A) && A->Num() == 3) { R.Circle0 = float((*A)[0]->AsNumber()) * 100; R.CircleGrow = float((*A)[1]->AsNumber()) * 100; R.CircleMax = float((*A)[2]->AsNumber()) * 100; }
		O = Sub(J, TEXT("arrest")); Num(O, TEXT("seconds"), R.ArrestSeconds); Num(O, TEXT("slow"), R.Slow, 100); Num(O, TEXT("reach"), R.Reach, 100); Num(O, TEXT("reach_car"), R.ReachCar, 100);
		O = Sub(J, TEXT("speeding")); Num(O, TEXT("kmh"), R.SpeedingKmh); Num(O, TEXT("seconds"), R.SpeedingSeconds);
		O = Sub(J, TEXT("taser")); Int(O, TEXT("from"), R.TaserFrom); Num(O, TEXT("min"), R.TaserMin, 100); Num(O, TEXT("max"), R.TaserMax, 100); Num(O, TEXT("aim"), R.TaserAim); Num(O, TEXT("every"), R.TaserEvery); Num(O, TEXT("pause"), R.TaserPause); Num(O, TEXT("hold"), R.TaserHold); Num(O, TEXT("damage"), R.TaserDamage);
		O = Sub(J, TEXT("patrol")); Int(O, TEXT("cars"), R.PatrolCars); Int(O, TEXT("walkers"), R.Walkers); Num(O, TEXT("kmh"), R.PatrolKmh);
		for (int32 S = 1; S <= 5; ++S) { R.Level[S].Cars = FMath::Min(S + 1, 6); R.Level[S].Fine = 100 * S; }
		if (J && J->TryGetArrayField(TEXT("levels"), A)) for (int32 I = 0; I < FMath::Min(5, A->Num()); ++I)
		{
			const FObj L = (*A)[I]->AsObject(); FSunsetPoliceLevel& X = R.Level[I + 1]; Int(L, TEXT("cars"), X.Cars); Int(L, TEXT("crew"), X.Crew); Int(L, TEXT("fine"), X.Fine); Num(L, TEXT("kmh"), X.Top, 1 / 0.036f); Num(L, TEXT("lateral"), X.Lateral, 100);
			Num(L, TEXT("nudge_kmh"), X.NudgeSpeed, 1 / 0.036f); Num(L, TEXT("nudge_every"), X.NudgeEvery); Num(L, TEXT("search"), X.Search); Num(L, TEXT("spawn_every"), X.SpawnEvery); Num(L, TEXT("block_every"), X.BlockEvery); Num(L, TEXT("sight"), X.Sight); Num(L, TEXT("near"), X.Near, 100); Num(L, TEXT("again"), X.Again);
		}
		return R;
	}
}

const FSunsetPoliceRules& FSunsetPoliceRules::Get() { static const FSunsetPoliceRules R = SunsetPoliceRead::Read(); return R; }
