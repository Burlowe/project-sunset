#pragma once
#include "CoreMinimal.h"
#include "QA/HumanBot.h"
#include "VisTests.generated.h"

/**
 * Pictures of the places that looked wrong once. shot Vis /Game/Maps/SantaVela -SunsetMenuStart -VisSet=stage+sea+rooms13+rooms21+road+haze+ruiz+jump (any of them)
 * stage: opens the dealer's window again and again from inside the shop (-VisN=24), by turns the old way, with a live history, and with the guard as well (-VisWay=0..2: only one of them).
 */
UCLASS() class USunsetTest_Vis : public USunsetHuman
{
	GENERATED_BODY()
public:
	virtual void Story() override; virtual float TimeLimit() const override { return 300.f; }
private:
	void Photo(const FString& Name);
	/** Hour, rain (0 clear, 1 rain) and wet streets, at once. */
	void Sky(float Hour, bool bRain, float Wet);
	/** The view of the player: yaw and pitch in degrees. */
	void View(float Yaw, float Pitch);
	/** At a place in metres, looking to a compass direction in degrees (0 north, -90 west over the sea). */
	void Stand(double North, double East, float Yaw, float Pitch, float Settle);
	void Stage(int32 N, int32 Only); void Sea(); void Rooms(float Hour); void Road(); void Ruiz(); void Haze(); void Jump(); void Clothes();
	UPROPERTY() TObjectPtr<ASunsetVehicle> Car;
};
