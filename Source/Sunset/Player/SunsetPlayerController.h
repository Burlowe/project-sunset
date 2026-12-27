#pragma once
#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SunsetPlayerController.generated.h"

class ASunsetCharacter;
class UInputAction;
class UInputMappingContext;
struct FInputActionInstance;

/** Reads keyboard and mouse. Input actions are made in code, no assets. Owner: Player folder. */
UCLASS()
class SUNSET_API ASunsetPlayerController : public APlayerController
{
	GENERATED_BODY()
public:
	ASunsetPlayerController();
	/** A menu or dialogue is open: the mouse is free and the character stands still. Counts, so nested menus work. */
	virtual void PushMenu();
	virtual void PopMenu();
	bool InMenu() const { return MenuDepth > 0; }
	/** After a conversation: whoever clicks once too often to skip the last line shall not punch his friend. */
	void RestButtons(float Seconds) { Rest = Seconds; }

	/** One row per action for the controls screen: Turkish name and key name. */
	virtual TArray<TPair<FText, FText>> GetControlList() const;

	/**
	 * Automatic tests press virtual keys through this. Move and Look in -1..1, Action: "jump", "interact", "sprint", "attack", "crouch", "handbrake", "horn", ...
	 * Move (X right, Y forward; in a car X steers and Y is gas or brake) and Look (X right, Y up) stay as they are until the next call.
	 * "sprint", "block", "handbrake", "horn", "look_back" stay down until bDown is false. Every other action is a tap: one call presses it once; calling it every frame counts as holding.
	 */
	virtual void TestInput(const FVector2D& Move, const FVector2D& Look, FName Action = NAME_None, bool bDown = true);

	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float Dt) override;

protected:
	int32 MenuDepth = 0; float Rest = 0.f;

private:
	UPROPERTY() TObjectPtr<UInputMappingContext> Shared;
	UPROPERTY() TObjectPtr<UInputMappingContext> OnFoot;
	UPROPERTY() TObjectPtr<UInputMappingContext> InCar;
	UPROPERTY() TObjectPtr<UInputAction> MoveAction;
	UPROPERTY() TObjectPtr<UInputAction> LookAction;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Buttons;
	FVector2D TestMove = FVector2D::ZeroVector, TestLook = FVector2D::ZeroVector;
	TMap<FName, float> TestDown;	// seconds left, or a huge number while held
	bool bCarKeys = false, bTesting = false;
	void OnButton(const FInputActionInstance& I, FName Id, bool bDown);
	void OnMove(const FInputActionInstance& I);
	void OnMoveEnd(const FInputActionInstance& I);
	void OnLook(const FInputActionInstance& I);
	ASunsetCharacter* Me() const;
};
