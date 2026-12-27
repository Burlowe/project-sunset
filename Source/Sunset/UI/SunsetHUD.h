#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Core/SunsetTypes.h"
#include "SunsetHUD.generated.h"

namespace SunsetUI { class SSunsetHud; class SSunsetMenuRoot; class SSunsetScreen; }
class ASunsetStage;
class ASunsetVehicle;

struct FSunsetHudNote { FString Text; ESunsetNotify Kind = ESunsetNotify::Info; float Age = 0.f, Life = 5.5f, Height = 0.f, Y = -1.f; TArray<FString> Lines; int32 Count = 1; };
struct FSunsetHudSpeech { FString Who, Line; float Age = 0.f, Life = 0.f; };
struct FSunsetHudBark { TWeakObjectPtr<const AActor> Over; FString Text; float Age = 0.f, Life = 3.f; FVector Offset = FVector(0, 0, 118); };
/** A big quiet title in the middle of the screen. */
struct FSunsetHudTitle { FString Main, Sub, Extra; FLinearColor Color = FLinearColor::White; float Age = 0.f, Life = 4.f; bool bBig = true; TArray<TPair<FString, FString>> Rows; };

/** Owns every widget. Nothing outside the UI folder needs to know which. Owner: UI folder. */
UCLASS()
class SUNSET_API ASunsetHUD : public AHUD
{
	GENERATED_BODY()
public:
	ASunsetHUD();
	static ASunsetHUD* Get(const UObject* WorldContext);
	virtual void ShowMainMenu();
	virtual void TogglePause();
	virtual void ToggleMap();
	/** A shop or garage window: "dealer", "garage", "clothes", "market". */
	virtual void OpenShop(FName Kind, FName PoiId);
	virtual bool IsMenuOpen() const;
	/** Hides everything, for screenshots and cutscenes. */
	bool bCinematic = false;

	// --- for everyone who wants to show something
	/** A few words above somebody's head. A new one replaces the old one of the same actor. */
	void Bark(const AActor* Over, const FText& Text, float Seconds = 3.f);
	/** A big title in the middle: mission results, arrivals. Color: the line and the glow. */
	void ShowTitle(const FText& Main, const FText& Sub, const FLinearColor& Color, float Seconds = 4.5f);
	/** The turning sun with "Kaydediliyor". Comes by itself whenever the profile was written. */
	void ShowSaving() { SavingAge = 0.f; }
	/** The place the player marked on the map. */
	void SetWaypoint(const FVector& Where);
	void ClearWaypoint() { bWaypoint = false; Route.Reset(); RouteAge = 99.f; }
	bool HasWaypoint() const { return bWaypoint; }
	FVector GetWaypoint() const { return Waypoint; }
	/** Test runs of other teams show no interface until this is called (or the process has -SunsetHUD). */
	void ShowInTest(bool bOn = true);

	// --- for the widgets
	void Open(TSharedRef<SunsetUI::SSunsetScreen> Screen);
	/** Closes the top screen; the one below comes back. */
	void Back();
	void CloseAll();
	void StartGame(bool bContinue);
	void LeaveToMainMenu();
	void UiSound(FName Name, float Volume = 1.f);
	ASunsetStage* GetStage();
	bool IsMainMenu() const { return bMainMenu; }
	float GetHudCostMs() const;
	bool HudVisible() const { return bShown && bShowHUD && !bCinematic && !bMainMenu; }
	TSharedPtr<SunsetUI::SSunsetScreen> TopScreen() const;
	/** The target of the mission, else the waypoint. */
	bool GetGoal(FVector& Out, bool* bOutMission = nullptr) const;
	const TArray<FVector>& GetRoute() const { return Route; }

	TArray<FSunsetHudNote> Notes;
	FSunsetHudSpeech Speech;
	TArray<FSunsetHudBark> Barks;
	TArray<FSunsetHudTitle> Titles;		// the first one is on screen
	TArray<TWeakObjectPtr<const AActor>> Police;	// for the blips, refreshed a few times a second while wanted
	float MoneyShown = 0.f, MoneyAge = 99.f, SavingAge = 99.f, FailAge = 99.f, HurtAge = 99.f, Hurt = 0.f; int32 MoneyDelta = 0;
	FString DistrictName, StreetName, DistrictTitle; float DistrictAge = 99.f;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

private:
	void Listen();
	void TickState(float Dt);
	void TickRoute(float Dt);
	void TickFailure(float Dt);
	void SetPaused(bool bOn);
	void OnMenuClosed();

	TSharedPtr<SunsetUI::SSunsetHud> Hud;
	TSharedPtr<SunsetUI::SSunsetMenuRoot> Menu;
	TSharedPtr<SWidget> HudHost, MenuHost;
	UPROPERTY() TObjectPtr<ASunsetStage> Stage;
	bool bShown = true, bMainMenu = false, bPausedByMenu = false, bInMenu = false;
	bool bWaypoint = false; FVector Waypoint = FVector::ZeroVector;
	TArray<FVector> Route; float RouteAge = 99.f; FVector RouteGoal = FVector::ZeroVector;
	float PoliceAge = 0.f, PlaceAge = 0.f, LastHealth = 1.f; FDateTime SeenSave; FName LastDistrict;
};
