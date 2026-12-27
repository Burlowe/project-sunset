#pragma once
#include "QA/SunsetTest.h"
#include "UITests.generated.h"

class ASunsetHUD;

/** Runs a list of timed steps: wait, act, take a picture, check. */
UCLASS(Abstract)
class USunsetUITest : public USunsetTest
{
	GENERATED_BODY()
public:
	/** Extra argument -UIRes=1600x900,2560x1440 runs the plan once in each window size; the pictures get it in their names. */
	virtual void Begin() override;
	virtual void Plan() {}
	virtual void Step(float DeltaTime, float Time) override;
	virtual float TimeLimit() const override { return 240.f; }
	TArray<TPair<float, TFunction<void()>>> Steps; FString Suffix;
protected:
	void Then(float Wait, TFunction<void()> Do) { Steps.Add({ Wait, MoveTemp(Do) }); }
	/** Waits, saves the picture, waits until it is written. */
	void Photo(float Wait, const FString& Name);
	void Key(const FKey& K);
	void Mouse(const FVector2D& Screen01, bool bClick);
	void SkipTo(FName ObjectiveType);
	/** Goes down the page with the arrow key until that line is chosen. */
	bool DownTo(const TCHAR* Label);
	ASunsetHUD* HUD() const;
	FName Page() const;
	int32 Next = 0; float Waited = 0.f; double Started = 0;
	UPROPERTY() TArray<TObjectPtr<USunsetUITest>> Parts;
};

/** All pages in one start of the game: Tools/ue.sh shot UIAll /Game/Maps/Greybox -UIRes=1600x900,2560x1440,1280x720 */
UCLASS() class USunsetTest_UIAll : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; virtual float TimeLimit() const override { return 900.f; } };
/** The HUD on foot, with everything it can show. */
UCLASS() class USunsetTest_UIHud : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; TWeakObjectPtr<class ASunsetVehicle> Car; };
/** Main menu, pause, settings, controls, dialogs with keyboard and mouse. */
UCLASS() class USunsetTest_UIMenus : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; };
/** The big map: pan, zoom, legend, waypoint, route. */
UCLASS() class USunsetTest_UIMap : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; };
/** Dealer, garage, clothes and market: look, buy, refuse. */
UCLASS() class USunsetTest_UIShops : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; int32 Money = 0; FName ShopKind, ShopId; };
/** Missions: objective, list, result, failure page; long texts and every Turkish letter. */
UCLASS() class USunsetTest_UIMissions : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; };
/** The credits: open from the main menu and the pause menu, roll, answer to the keys, show the notices of this build. */
UCLASS() class USunsetTest_UICredits : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; float At = 0.f; };
/** The way of a real player: main menu, new game, save, back to the main menu (a fresh world), continue. Needs the argument -SunsetMenuStart. */
UCLASS() class USunsetTest_UIStart : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; };
/** The very first seconds of an impatient player: keys are pressed while the curtain is still there, then once when the menu shows through; that press must start the game, and W must walk at once.
 *  Needs a GPU: Tools/ue.sh shot UIFirst /Game/Maps/SantaVela -SunsetMenuStart -SunsetWarmup [-UIMouse: a click instead of Enter] */
UCLASS() class USunsetTest_UIFirst : public USunsetTest
{
	GENERATED_BODY()
public:
	virtual void Begin() override; virtual void Step(float Dt, float T) override; virtual float TimeLimit() const override { return 60.f; }
private:
	void Use(); FName Page() const; int32 Phase = 0; float Since = 0.f, Early = 0.f; int32 Pressed = 0; FVector From; bool bMouse = false;
};
/** Run it twice: the first process changes and saves settings, the second one finds them after its start and puts the old ones back. */
UCLASS() class USunsetTest_UIRestart : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; };
/** Settings change with the keys, apply at once and are read back from the file. */
UCLASS() class USunsetTest_UISettings : public USunsetUITest { GENERATED_BODY() public: virtual void Plan() override; float OldFov = 85, OldMusic = 0.6f; bool OldInvert = false; int32 OldBlur = 2; };
