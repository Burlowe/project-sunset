#include "Core/SunsetGame.h"
#include "Sunset.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "TimerManager.h"
#include "UI/SunsetHUD.h"
#include "World/SunsetSky.h"

USunsetSettings* USunsetSettings::Get() { return GetMutableDefault<USunsetSettings>(); }

void USunsetSettings::Apply()
{
	if (GEngine) if (UGameUserSettings* U = GEngine->GetGameUserSettings()) { U->SetOverallScalabilityLevel(FMath::Clamp(Quality, 0, 3)); U->ApplyNonResolutionSettings(); U->SaveSettings(); }
	SaveConfig(); Changed.Broadcast();
}

void USunsetGameInstance::Init() { Super::Init(); }

void USunsetGameInstance::StartGame(bool bContinue)
{
	USunsetProfile* P = GetSubsystem<USunsetProfile>(); UWorld* World = GetWorld(); if (!P || !World) return;
	if (!bContinue || !P->Load()) { P->NewGame(); bContinue = false; }
	bInGame = true;
	if (USunsetSky* Sky = USunsetSky::Get(World)) Sky->SetHour(P->Data->Hour);
	if (ASunsetCharacter* C = ASunsetCharacter::Get(World))
	{
		C->ExitVehicle(true);
		if (bContinue && P->Data->bHasLocation) C->PlaceAt(P->Data->Location - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), P->Data->Yaw);	// the save has the middle of the body, PlaceAt wants the ground: else he lands on the awning above him
		else if (const USunsetCity* City = USunsetCity::Get(World)) if (const FSunsetPoi* Home = City->FindPoi(TEXT("player_start"))) C->PlaceAt(Home->Transform.GetLocation(), Home->Transform.Rotator().Yaw);
	}
	if (USunsetEvents* E = USunsetEvents::Get(World)) { E->OnMoneyChanged.Broadcast(P->Data->Money, P->Data->Money); E->OnPlayerRespawned.Broadcast(); }
}

ASunsetGameMode::ASunsetGameMode()
{
	DefaultPawnClass = ASunsetCharacter::StaticClass();
	PlayerControllerClass = ASunsetPlayerController::StaticClass();
	HUDClass = ASunsetHUD::StaticClass();
}

void ASunsetGameMode::StartPlay() { Super::StartPlay(); }

AActor* ASunsetGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It) return *It;	// test maps bring their own
	if (const USunsetCity* City = USunsetCity::Get(this)) if (const FSunsetPoi* P = City->FindPoi(TEXT("player_start")))
	{
		FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return GetWorld()->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), P->Transform.GetLocation() + FVector(0, 0, 110), P->Transform.Rotator(), S);
	}
	return Super::ChoosePlayerStart_Implementation(Player);
}

void ASunsetGameMode::RespawnPlayer(FName PoiType, float Delay, int32 Fee)
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0, 1, FMath::Max(0.1f, Delay * 0.8f), FLinearColor::Black, false, true);
	FTimerHandle H;
	GetWorldTimerManager().SetTimer(H, FTimerDelegate::CreateWeakLambda(this, [this, PoiType, Fee]()
	{
		ASunsetCharacter* C = ASunsetCharacter::Get(this); if (!C) return; APlayerController* PC = GetWorld()->GetFirstPlayerController(); APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
		if (!C->IsDead() && !C->IsArrested()) { if (Cam && Cam->bEnableFading && Cam->FadeAmount > 0.f) Cam->StartCameraFade(Cam->FadeAmount, 0, 0.6f, FLinearColor::Black); return; }	// somebody helped him up already, a mission's retry for example
		C->ExitVehicle(true);
		const USunsetCity* City = USunsetCity::Get(this); const FSunsetPoi* P = City ? City->NearestPoi(PoiType, C->GetActorLocation()) : nullptr;
		C->Revive();
		if (P)	// he comes out of the door and looks at the street: the place itself looks at the building
		{
			const float Out = float(P->Transform.Rotator().Yaw) + 180.f; const FVector Door = P->Transform.GetLocation(), Step = Door + FRotator(0, Out, 0).Vector() * 170.; FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetRespawn), false, C);
			const bool bBlocked = GetWorld()->SweepSingleByChannel(H, Door + FVector(0, 0, 100), Step + FVector(0, 0, 100), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(40.f), Q); C->PlaceAt(bBlocked ? Door : Step, Out);
		}
		if (USunsetProfile* Pr = USunsetProfile::Get(this)) Pr->AddMoney(-FMath::Min(Fee, Pr->GetMoney()));
		// black for a moment longer: traffic and people are set up around the new place. A mission's retry may have started its own fade by then
		if (Cam) { FTimerHandle Lift; GetWorldTimerManager().SetTimer(Lift, FTimerDelegate::CreateWeakLambda(Cam, [Cam] { if (Cam->bEnableFading && Cam->FadeAmount > 0.95f) Cam->StartCameraFade(1, 0, 1.2f, FLinearColor::Black); }), 0.5f, false); }
		if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnPlayerRespawned.Broadcast();
	}), FMath::Max(0.05f, Delay), false);
}
