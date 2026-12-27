#include "Player/SunsetPlayerController.h"
#include "Sunset.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetGame.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetFeel.h"
#include "QA/SunsetTest.h"
#include "UI/SunsetHUD.h"
#include "Vehicles/SunsetVehicle.h"

#define LOCTEXT_NAMESPACE "SunsetControls"

namespace
{
	enum class EWhere : uint8 { Foot, Car, Both };
	struct FKeyRow { const TCHAR* Id; EWhere Where; FKey Key; FKey Second; FText Name; FText KeyName; };

	/** Every button of the game. Order is the order on the controls screen. */
	const TArray<FKeyRow>& Rows()
	{
		static const TArray<FKeyRow> R = {
			{ TEXT("sprint"), EWhere::Foot, EKeys::LeftShift, EKeys::Invalid, LOCTEXT("Sprint", "Depar"), LOCTEXT("KShift", "Shift (basılı tut)") },
			{ TEXT("walk"), EWhere::Foot, EKeys::LeftAlt, EKeys::Invalid, LOCTEXT("Walk", "Yürü / koş"), LOCTEXT("KAlt", "Alt") },
			{ TEXT("jump"), EWhere::Foot, EKeys::SpaceBar, EKeys::Invalid, LOCTEXT("Jump", "Zıpla, engelden atla, tırman"), LOCTEXT("KSpace", "Boşluk") },
			{ TEXT("crouch"), EWhere::Foot, EKeys::LeftControl, EKeys::Invalid, LOCTEXT("Crouch", "Çömel"), LOCTEXT("KCtrl", "Ctrl") },
			{ TEXT("attack"), EWhere::Foot, EKeys::LeftMouseButton, EKeys::Invalid, LOCTEXT("Attack", "Vur"), LOCTEXT("KLmb", "Sol fare") },
			{ TEXT("block"), EWhere::Foot, EKeys::RightMouseButton, EKeys::Invalid, LOCTEXT("Block", "Savun (savunurken Vur: ağır darbe)"), LOCTEXT("KRmb", "Sağ fare (basılı tut)") },
			{ TEXT("interact"), EWhere::Foot, EKeys::E, EKeys::Invalid, LOCTEXT("Interact", "Kullan, konuş"), LOCTEXT("KE", "E") },
			{ TEXT("enter"), EWhere::Both, EKeys::F, EKeys::Invalid, LOCTEXT("Enter", "Arabaya bin / in"), LOCTEXT("KF", "F") },
			{ TEXT("handbrake"), EWhere::Car, EKeys::SpaceBar, EKeys::Invalid, LOCTEXT("Handbrake", "El freni"), LOCTEXT("KSpace", "Boşluk") },
			{ TEXT("horn"), EWhere::Car, EKeys::H, EKeys::Invalid, LOCTEXT("Horn", "Korna"), LOCTEXT("KH", "H") },
			{ TEXT("lights"), EWhere::Car, EKeys::L, EKeys::Invalid, LOCTEXT("Lights", "Farlar"), LOCTEXT("KL", "L") },
			{ TEXT("camera"), EWhere::Car, EKeys::C, EKeys::Invalid, LOCTEXT("Camera", "Kamera uzaklığı"), LOCTEXT("KC", "C") },
			{ TEXT("look_back"), EWhere::Car, EKeys::Q, EKeys::Invalid, LOCTEXT("LookBack", "Arkaya bak"), LOCTEXT("KQ", "Q (basılı tut)") },
			{ TEXT("radio"), EWhere::Car, EKeys::R, EKeys::Invalid, LOCTEXT("Radio", "Radyo kanalı"), LOCTEXT("KR", "R") },
			{ TEXT("map"), EWhere::Both, EKeys::M, EKeys::Invalid, LOCTEXT("Map", "Harita"), LOCTEXT("KM", "M") },
			{ TEXT("pause"), EWhere::Both, EKeys::Escape, EKeys::P, LOCTEXT("Pause", "Duraklat"), LOCTEXT("KEsc", "Esc veya P") } };
		return R;
	}
	bool IsHeld(FName Id) { return Id == "sprint" || Id == "block" || Id == "handbrake" || Id == "horn" || Id == "look_back"; }
}

ASunsetPlayerController::ASunsetPlayerController() { bShowMouseCursor = false; }
ASunsetCharacter* ASunsetPlayerController::Me() const { return Cast<ASunsetCharacter>(GetPawn()); }

void ASunsetPlayerController::BeginPlay() { Super::BeginPlay(); if (MenuDepth == 0) SetInputMode(FInputModeGameOnly()); }

void ASunsetPlayerController::PushMenu()
{
	if (++MenuDepth != 1) return;
	SetInputMode(FInputModeGameAndUI()); bShowMouseCursor = true; if (ASunsetCharacter* C = Me()) C->ClearInput();
}

void ASunsetPlayerController::PopMenu()
{
	MenuDepth = FMath::Max(0, MenuDepth - 1); if (MenuDepth) return;
	SetInputMode(FInputModeGameOnly()); bShowMouseCursor = false; FlushPressedKeys();
}

TArray<TPair<FText, FText>> ASunsetPlayerController::GetControlList() const
{
	TArray<TPair<FText, FText>> Out; Out.Emplace(LOCTEXT("Move", "Hareket"), LOCTEXT("KWasd", "W A S D")); Out.Emplace(LOCTEXT("Look", "Etrafa bak"), LOCTEXT("KMouse", "Fare")); Out.Emplace(LOCTEXT("Drive", "Gaz, fren ve geri, direksiyon"), LOCTEXT("KDrive", "W, S, A D"));
	for (const FKeyRow& R : Rows()) Out.Emplace(R.Name, R.KeyName); return Out;
}

void ASunsetPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent(); UEnhancedInputComponent* In = Cast<UEnhancedInputComponent>(InputComponent); if (!In) { UE_LOG(LogSunset, Error, TEXT("Enhanced Input is not active, there are no controls")); return; }
	if (!Shared)
	{
		Shared = NewObject<UInputMappingContext>(this, TEXT("SharedKeys")); OnFoot = NewObject<UInputMappingContext>(this, TEXT("FootKeys")); InCar = NewObject<UInputMappingContext>(this, TEXT("CarKeys"));
		const auto Make = [this](const TCHAR* Name, EInputActionValueType Type) { UInputAction* A = NewObject<UInputAction>(this, Name); A->ValueType = Type; A->bConsumeInput = false; return A; };
		MoveAction = Make(TEXT("Move"), EInputActionValueType::Axis2D); LookAction = Make(TEXT("Look"), EInputActionValueType::Axis2D); MoveAction->AccumulationBehavior = EInputActionAccumulationBehavior::Cumulative;
		const auto Axis = [this](FKey Key, bool bForward, bool bNegative) { FEnhancedActionKeyMapping& M = Shared->MapKey(MoveAction, Key); if (bForward) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Shared)); if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(Shared)); };
		Axis(EKeys::D, false, false); Axis(EKeys::A, false, true); Axis(EKeys::W, true, false); Axis(EKeys::S, true, true); Axis(EKeys::Right, false, false); Axis(EKeys::Left, false, true); Axis(EKeys::Up, true, false); Axis(EKeys::Down, true, true);
		Shared->MapKey(LookAction, EKeys::Mouse2D);
		for (const FKeyRow& R : Rows())
		{
			UInputAction* A = Make(*(FString(TEXT("Key_")) + R.Id), EInputActionValueType::Boolean); if (FCString::Strcmp(R.Id, TEXT("pause")) == 0 || FCString::Strcmp(R.Id, TEXT("map")) == 0) A->bTriggerWhenPaused = true;
			Buttons.Add(R.Id, A); UInputMappingContext* C = R.Where == EWhere::Both ? Shared.Get() : R.Where == EWhere::Foot ? OnFoot.Get() : InCar.Get(); C->MapKey(A, R.Key); if (R.Second.IsValid()) C->MapKey(A, R.Second);
		}
	}
	for (const auto& B : Buttons)
	{
		In->BindAction(B.Value.Get(), ETriggerEvent::Started, this, &ASunsetPlayerController::OnButton, B.Key, true);
		In->BindAction(B.Value.Get(), ETriggerEvent::Completed, this, &ASunsetPlayerController::OnButton, B.Key, false); In->BindAction(B.Value.Get(), ETriggerEvent::Canceled, this, &ASunsetPlayerController::OnButton, B.Key, false);
	}
	In->BindAction(MoveAction.Get(), ETriggerEvent::Triggered, this, &ASunsetPlayerController::OnMove); In->BindAction(MoveAction.Get(), ETriggerEvent::Completed, this, &ASunsetPlayerController::OnMoveEnd); In->BindAction(LookAction.Get(), ETriggerEvent::Triggered, this, &ASunsetPlayerController::OnLook);
	if (UEnhancedInputLocalPlayerSubsystem* S = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) { S->ClearAllMappings(); S->AddMappingContext(Shared, 0); S->AddMappingContext(OnFoot, 1); }
}

void ASunsetPlayerController::OnMove(const FInputActionInstance& I) { if (ASunsetCharacter* C = Me()) C->InputMove(InMenu() ? FVector2D::ZeroVector : I.GetValue().Get<FVector2D>()); }
void ASunsetPlayerController::OnMoveEnd(const FInputActionInstance&) { if (ASunsetCharacter* C = Me()) C->InputMove(FVector2D::ZeroVector); }
void ASunsetPlayerController::OnLook(const FInputActionInstance& I)
{
	if (InMenu()) return; ASunsetCharacter* C = Me(); if (!C) return; const USunsetSettings* S = USunsetSettings::Get();
	const FVector2D V = I.GetValue().Get<FVector2D>() * Feel::MouseDegrees * S->MouseSensitivity; C->InputLook(FVector2D(V.X, S->bInvertY ? -V.Y : V.Y));
}

void ASunsetPlayerController::OnButton(const FInputActionInstance&, FName Id, bool bDown)
{
	ASunsetHUD* H = Cast<ASunsetHUD>(GetHUD());
	if (Id == "pause") { if (bDown && H) H->TogglePause(); return; }
	if (Id == "map") { if (bDown && H) H->ToggleMap(); return; }
	ASunsetCharacter* C = Me(); if (!C || (InMenu() && bDown)) return; if (bDown && Rest > 0.f && (Id == "attack" || Id == "jump" || Id == "interact")) return;
	if (Id == "radio") { if (bDown && C->IsDriving()) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("radio_next", C->GetActorLocation(), 1.f, C->GetVehicle()); return; }
	C->InputAction(Id, bDown);
}

void ASunsetPlayerController::TestInput(const FVector2D& Move, const FVector2D& Look, FName Action, bool bDown)
{
	bTesting = true; TestMove = Move; TestLook = Look; if (Action.IsNone()) return;
	if (!Buttons.Contains(Action)) { if (Action == "heavy") { if (ASunsetCharacter* C = Me()) C->InputAction(Action, bDown); } else UE_LOG(LogSunset, Warning, TEXT("TestInput: unknown action %s"), *Action.ToString()); return; }
	if (!bDown) TestDown.Remove(Action); else if (IsHeld(Action)) TestDown.Add(Action, 1e9f); else TestDown.Add(Action, 0.06f);
}

void ASunsetPlayerController::PlayerTick(float Dt)
{
	SUNSET_MEMORY("Hands");
	if (bTesting) if (UEnhancedInputLocalPlayerSubsystem* S = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		if (!TestMove.IsNearlyZero()) S->InjectInputForAction(MoveAction, FInputActionValue(TestMove), {}, {});
		if (!TestLook.IsNearlyZero()) S->InjectInputForAction(LookAction, FInputActionValue(TestLook * Feel::StickDegrees * Dt / (Feel::MouseDegrees * FMath::Max(0.05f, USunsetSettings::Get()->MouseSensitivity))), {}, {});
		for (auto It = TestDown.CreateIterator(); It; ++It) { S->InjectInputForAction(Buttons[It.Key()], FInputActionValue(true), {}, {}); if (It.Value() < 1e8f && (It.Value() -= Dt) <= 0.f) It.RemoveCurrent(); }
	}
	Super::PlayerTick(Dt); Rest = FMath::Max(0.f, Rest - Dt);
	ASunsetCharacter* C = Me(); if (!C) return;
	if (bCarKeys != C->IsDriving())
	{
		bCarKeys = C->IsDriving(); FModifyContextOptions O; O.bIgnoreAllPressedKeysUntilRelease = false;	// W stays pressed on the way into the car
		if (UEnhancedInputLocalPlayerSubsystem* S = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) { S->RemoveMappingContext(bCarKeys ? OnFoot : InCar, O); S->AddMappingContext(bCarKeys ? InCar : OnFoot, 1, O); }
	}
	C->ApplyInput(Dt);
}

#undef LOCTEXT_NAMESPACE
