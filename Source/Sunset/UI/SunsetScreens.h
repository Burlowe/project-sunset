#pragma once
#include "UI/SunsetMenuKit.h"

/** Makes the pages of the menu. */
namespace SunsetUI::SunsetScreens
{
	TSharedRef<SSunsetScreen> Main();
	TSharedRef<SSunsetScreen> Pause();
	TSharedRef<SSunsetScreen> Settings(int32 Tab = 0);
	TSharedRef<SSunsetScreen> Controls();
	/** Who and what made the game, from Content/Data/credits.json. */
	TSharedRef<SSunsetScreen> Credits();
	float CreditsOffset(const TSharedRef<SSunsetScreen>& Page);
	TSharedRef<SSunsetScreen> Missions();
	TSharedRef<SSunsetScreen> Map();
	/** The mission failed: try again or leave it. */
	TSharedRef<SSunsetScreen> Failed();
	TSharedRef<SSunsetScreen> Shop(FName Kind, FName PoiId);
	/** A question with two answers. Seconds > 0: answers No by itself (for a new resolution). */
	TSharedRef<SSunsetScreen> Confirm(const FString& Title, const FString& Text, const FString& Yes, const FString& No, TFunction<void()> OnYes, TFunction<void()> OnNo = nullptr, float Seconds = 0.f, bool bDanger = false);
}
