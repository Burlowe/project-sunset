#include "Core/SunsetProfile.h"
#include "Sunset.h"
#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "QA/SunsetTest.h"
#include "World/SunsetSky.h"

USunsetProfile* USunsetProfile::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World && World->GetGameInstance() ? World->GetGameInstance()->GetSubsystem<USunsetProfile>() : nullptr;
}

void USunsetProfile::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (USunsetTestRunner::IsTestRun()) { Slot = TEXT("AutoTest"); FParse::Value(FCommandLine::Get(), TEXT("SunsetSlot="), Slot); }	// tests side by side each keep a save of their own
	NewGame();
}

bool USunsetProfile::HasSave() const { return UGameplayStatics::DoesSaveGameExist(Slot, 0); }
void USunsetProfile::NewGame() { Data = NewObject<USunsetSave>(this); }

bool USunsetProfile::Load()
{
	USunsetSave* S = Cast<USunsetSave>(UGameplayStatics::LoadGameFromSlot(Slot, 0)); if (!S) return false;
	Data = S; return true;
}

bool USunsetProfile::Save()
{
	if (!Data) return false;
	if (const UWorld* World = GetWorld())
	{
		if (const APlayerController* PC = World->GetFirstPlayerController(); PC && PC->GetPawn()) { Data->Location = PC->GetPawn()->GetActorLocation(); Data->Yaw = PC->GetPawn()->GetActorRotation().Yaw; Data->bHasLocation = true; }
		if (const USunsetSky* Sky = USunsetSky::Get(World)) Data->Hour = Sky->GetHour();
	}
	Data->SavedAt = FDateTime::Now();
	const bool bOk = UGameplayStatics::SaveGameToSlot(Data, Slot, 0); if (!bOk) UE_LOG(LogSunset, Error, TEXT("Save failed: %s"), *Slot);
	return bOk;
}

void USunsetProfile::AddMoney(int32 Delta, const FText& Reason)
{
	if (!Data || Delta == 0) return;
	const int32 Old = Data->Money; Data->Money = FMath::Max(0, Old + Delta);
	if (USunsetEvents* E = USunsetEvents::Get(GetWorld())) { E->OnMoneyChanged.Broadcast(Data->Money, Old); if (!Reason.IsEmpty()) E->Notify(Reason, ESunsetNotify::Money); }
}

bool USunsetProfile::Spend(int32 Price, const FText& Reason) { if (GetMoney() < Price) return false; AddMoney(-Price, Reason); return true; }
void USunsetProfile::AddStat(FName Stat, float Delta) { if (Data) Data->Stats.FindOrAdd(Stat) += Delta; }
