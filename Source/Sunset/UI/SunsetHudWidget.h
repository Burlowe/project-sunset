#pragma once
#include "UI/SunsetMap.h"
#include "Widgets/SLeafWidget.h"

class ASunsetHUD;
class ASunsetCharacter;

namespace SunsetUI
{
/** Everything on screen while playing. Drawn by hand in one widget; positions are pixels of a 1080p screen. */
class SSunsetHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetHud) {} SLATE_END_ARGS()
	void Construct(const FArguments&, ASunsetHUD* InHUD);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override;
	virtual bool ComputeVolatility() const override { return true; }
	mutable float CostMs = 0.f;		// smoothed time of one drawing, for the performance test

private:
	// each part draws itself; W and H are the size of the screen in our pixels
	void Vignette(FSunsetDraw& D) const;
	void Marks(FSunsetDraw& D) const;			// targets in the world, words above heads
	void Minimap(FSunsetDraw& D) const;
	void Speedo(FSunsetDraw& D) const;
	void Corner(FSunsetDraw& D) const;			// stars, money, notifications
	void Objective(FSunsetDraw& D) const;
	void Hint(FSunsetDraw& D) const;
	void Choices(FSunsetDraw& D) const;			// answers of a talk, countdown of a race
	void Subtitle(FSunsetDraw& D) const;
	void BigTitle(FSunsetDraw& D) const;
	void Saving(FSunsetDraw& D) const;
	bool Project(const FVector& P, FVector2f& Out) const;		// false: behind the camera; Out then points to the side it is on
	void Mark(FSunsetDraw& D, const FVector& P, FName Icon, const FLinearColor& Color, float NearFade) const;

	TWeakObjectPtr<ASunsetHUD> HUD;
	TArray<FSunsetBlip> Places;
	mutable float W = 1920, H = 1080; float Time = 0;
	// smoothed values, all 0..1 unless noted
	float Show = 0, InCar = 0, CarAge = 99, Health = 1, HealthLag = 1, HealthShow = 0, Stamina = 1, StaminaShow = 0, Rpm = 0, Speed = 0, Stars = 0, StarsPop = 0, MoneyShow = 0, NotesY = 0, HintShow = 0, GoalShow = 0, GoalFlash = 99, MapRange = 105, Heading = 0, CarHealth = 1;
	FVector2D MapCenter = FVector2D::ZeroVector; FVector MapPos = FVector::ZeroVector; int32 LastStars = 0; float PlayerYaw = 0;
	bool bHintCar = false;		// the sign names the key of the car door
	FString HintText, GoalText, GoalTitle, CarName; float Meter = 1, ChoiceShow = 0; TArray<FString> GoalLines;
	TWeakObjectPtr<const AActor> LastCar;
};
}
