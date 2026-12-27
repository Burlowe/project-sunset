#include "Core/SunsetWarmup.h"
#include "Sunset.h"
#include "ContentStreaming.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PipelineStateCache.h"
#include "QA/SunsetTest.h"
#include "Styling/CoreStyle.h"
#include "UI/SunsetStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#include "UI/SunsetMenuKit.h"		// last: a public build must not keep the path of this file (SNew)

#define LOCTEXT_NAMESPACE "SunsetWarmup"

/** Nobody starts a game he cannot see yet. */
struct FSunsetWarmupInput : IInputProcessor
{
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent&) override { return true; }
	virtual bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent&) override { return true; }
};

void USunsetWarmup::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); UGameViewportClient* View = InWorld.GetGameViewport(); if (!View || !FApp::CanEverRender() || !InWorld.IsGameWorld()) return;
	if (USunsetTestRunner::IsTestRun() && !FParse::Param(FCommandLine::Get(), TEXT("SunsetWarmup"))) return;
	Start = LastBusy = FPlatformTime::Seconds(); const FSlateBrush* White = FCoreStyle::Get().GetBrush("GenericWhiteBox");
	const auto Tint = [this](FLinearColor C) { return TAttribute<FSlateColor>::CreateLambda([this, C] { return FSlateColor(FLinearColor(C.R, C.G, C.B, C.A * Alpha)); }); };
	Curtain = SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Image(White).ColorAndOpacity(Tint(FLinearColor(.010f, .007f, .018f, 1.f)))]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 120)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 16)[SNew(STextBlock).Font(SunsetUI::Font(SunsetUI::EFace::Text, 20)).ColorAndOpacity(Tint(SunsetUI::Cream)).Text_Lambda([this] { return FPlatformTime::Seconds() - Start > 4 ? LOCTEXT("First", "Şehir ilk açılışa hazırlanıyor") : LOCTEXT("Load", "Yükleniyor"); })]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(SBox).WidthOverride(420).HeightOverride(3)
				[
					SNew(SOverlay)
					+ SOverlay::Slot()[SNew(SImage).Image(White).ColorAndOpacity(Tint(FLinearColor(1, 1, 1, .15f)))]
					+ SOverlay::Slot().HAlign(HAlign_Left)[SNew(SBox).WidthOverride_Lambda([this] { return FOptionalSize(420.f * Shown); })[SNew(SImage).Image(White).ColorAndOpacity(Tint(SunsetUI::Coral))]]
				]
			]
		];
	Curtain->SetVisibility(EVisibility::HitTestInvisible); View->AddViewportWidgetContent(Curtain.ToSharedRef(), 1000);
	if (FSlateApplication::IsInitialized()) { Eater = MakeShared<FSunsetWarmupInput>(); FSlateApplication::Get().RegisterInputPreProcessor(Eater); }
}

void USunsetWarmup::Tick(float)
{
	const double Now = FPlatformTime::Seconds(); const bool bRough = LastTick <= 0 || (Now - LastTick) * 1000 > SmoothMs; LastTick = Now; const int32 Left = PipelineStateCache::GetNumActivePipelinePrecompileTasks(), Textures = IStreamingManager::Get().GetNumWantingResources(); Peak = FMath::Max(Peak, Left);
	if (bRough || Left > 0 || (Textures > 30 && Now - Start < 12)) LastBusy = Now;
	Shown = FMath::Max(Shown, 1.f - FMath::Exp(-float(Now - Start) / 2.5f)); if (FadeFrom >= 0) Shown = 1.f;		// how much is left is not known: the bar runs fast, then slower
	if (FadeFrom < 0 && ((Now - Start > 1.5 && Now - LastBusy > Quiet) || Now - Start > MaxSeconds)) { FadeFrom = Now; UE_LOG(LogSunset, Display, TEXT("Warm-up: %.1f s, %d pipelines, %d left"), Now - Start, Peak, Left); }
	if (FadeFrom >= 0) { Alpha = FMath::Clamp(1.f - float(Now - FadeFrom) / Fade, 0.f, 1.f); if (Alpha < Seen) GiveKeys(); if (Alpha <= 0) Lift(); }		// from here on he sees the menu: his first key press counts
}

void USunsetWarmup::GiveKeys() { if (Eater && FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(Eater); Eater.Reset(); }
void USunsetWarmup::Lift()
{
	GiveKeys(); if (!Curtain) return; if (UGameViewportClient* View = GetWorld() ? GetWorld()->GetGameViewport() : nullptr) View->RemoveViewportWidgetContent(Curtain.ToSharedRef()); Curtain.Reset();
}
void USunsetWarmup::Deinitialize() { Lift(); Super::Deinitialize(); }

#undef LOCTEXT_NAMESPACE
