#include "UI/SunsetMenuKit.h"
#include "Core/SunsetEvents.h"
#include "Framework/Application/SlateApplication.h"
#include "UI/SunsetHUD.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace SunsetUI
{

// ---- item

int32 SSunsetItem::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	FSunsetDraw D(Geo, Out, Layer, Style.GetColorAndOpacityTint().A); Draw(D, Geo.GetLocalSize().X, Geo.GetLocalSize().Y); return D.Layer;
}

void SSunsetItem::Tick(const FGeometry& Geo, const double Now, const float Dt)
{
	Hot = FMath::FInterpTo(Hot, bChosen && bOn ? 1.f : 0.f, FMath::Min(Dt, 0.05f), Quick); Press = FMath::FInterpTo(Press, 0.f, FMath::Min(Dt, 0.05f), 10.f);
}

FReply SSunsetItem::OnMouseMove(const FGeometry& Geo, const FPointerEvent& E)
{
	if (!E.GetCursorDelta().IsNearlyZero() && !bChosen) if (TSharedPtr<SSunsetScreen> S = Screen.Pin()) S->Choose(StaticCastSharedRef<SSunsetItem>(AsShared()));
	return FReply::Unhandled();
}

FReply SSunsetItem::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E)
{
	if (E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled();
	TSharedPtr<SSunsetScreen> S = Screen.Pin(); if (S) S->Choose(StaticCastSharedRef<SSunsetItem>(AsShared()), false);
	if (S && S->HUD.IsValid()) S->HUD->UiSound(bOn ? "ui_click" : "ui_denied"); if (bOn) { Press = 1.f; Use(); }
	return FReply::Handled();
}

void Highlight(FSunsetDraw& D, float W, float H, float Hot, float Press, float Radius)
{
	if (Hot < 0.01f) return;
	D.Fade(0, 0, W, H, Alpha(Coral, 0.30f * Hot + 0.25f * Press), Alpha(Coral, 0.f), false, 0.f); const float Bar = H * 0.52f * Ease(Hot); D.Box(0, H / 2 - Bar / 2, 3.5f, Bar, Alpha(Coral, Hot), 1.75f);
}

// ---- button

TSharedRef<SSunsetButton> SSunsetButton::Make(EKind Kind, const FString& Label, TFunction<void()> OnUse, FName Icon, FVector2f Size)
{
	TSharedRef<SSunsetButton> B = SNew(SSunsetButton); B->Kind = Kind; B->Label = Label; B->OnUse = MoveTemp(OnUse); B->Icon = Icon;
	static const FVector2f Sizes[] = { { 470, 60 }, { 470, 56 }, { 300, 58 }, { 190, 52 } }; B->Size = Sizes[Kind]; if (Size.X > 0) B->Size.X = Size.X; if (Size.Y > 0) B->Size.Y = Size.Y;
	if (Kind == Tab) B->Size.X = FMath::Max(B->Size.X, Measure(Label, Font(EFace::Medium, Body)).X + 56.f);
	return B;
}

void SSunsetButton::Draw(FSunsetDraw& D, float W, float H) const
{
	const float Y = H / 2; const FLinearColor Ink = bOn ? FMath::Lerp(Kind == Big ? Alpha(Cream, 0.86f) : Soft, Cream, Hot) : Off;
	if (Kind == Big)
	{
		Highlight(D, W, H, Hot, Press); const float X = 22.f + 10.f * Hot; D.Text(Label, X, Y, Font(EFace::Medium, 30.f), Ink, 0, 0.8f);
		if (!Note.IsEmpty()) D.Text(Note, W - 18.f, Y + 1.f, Font(EFace::Medium, Small), Alpha(NoteColor, 0.8f + 0.2f * Hot), 1.f, 1.f);
	}
	else if (Kind == Row)
	{
		Highlight(D, W, H, Hot, Press); float X = 20.f + 6.f * Hot; if (!Icon.IsNone()) { D.Icon(Icon, X + 11.f, Y, 22.f, bOn ? FMath::Lerp(IconColor, Gold, Hot) : Off); X += 38.f; }
		D.Text(Label, X, Y, Font(EFace::Medium, Body), Ink); if (!Note.IsEmpty()) D.Text(Note, W - 18.f, Y, Font(EFace::Bold, Small), bOn ? NoteColor : Off, 1.f);
	}
	else if (Kind == Action)
	{
		const FLinearColor C = !bOn ? Alpha(Panel, 0.9f) : bDanger ? Red : Coral; const float G = Hot * 7.f; if (bOn && Hot > 0.01f) D.Image("glow", -W * 0.12f, -H * 0.8f, W * 1.24f, H * 2.6f, Alpha(C, 0.42f * Hot));
		D.Box(0, 0, W, H, bOn ? Alpha(Panel, 0.92f) : Alpha(Panel, 0.5f), ItemRadius + 2.f, Alpha(Cream, bOn ? 0.26f : 0.1f));
		if (bOn && Hot > 0.01f) D.Fade(-G / 2, -G / 4, W + G, H + G / 2, Alpha(C, Hot), Alpha(bDanger ? Coral : Gold, Hot), false, ItemRadius + 2.f);
		const FSlateFontInfo F = Font(EFace::Bold, Body, 20); const float Tw = Measure(Label, F).X, Iw = Icon.IsNone() ? 0.f : 32.f; const FLinearColor T = bOn ? Hot > 0.5f ? Night : Cream : Dim; const float X = W / 2 - (Tw + Iw) / 2;
		if (Iw > 0) D.Icon(Icon, X + 10.f, Y, 22.f, T); D.Text(Label, X + Iw, Y, F, T);
	}
	else
	{
		const float On = bActive ? 1.f : 0.f; D.Text(Label, W / 2, Y - 2.f, Font(EFace::Medium, Body), bActive ? Cream : FMath::Lerp(Dim, Cream, Hot), 0.5f);
		D.Box(W / 2 - (W / 2 - 20.f), H - 3.f, W - 40.f, 1.f, Hair); const float L = (W - 40.f) * FMath::Max(On, Hot * 0.4f); D.Box(W / 2 - L / 2, H - 4.f, L, 3.f, bActive ? Coral : Alpha(Coral, 0.5f), 1.5f);
	}
}

// ---- choice

TSharedRef<SSunsetChoice> SSunsetChoice::Make(const FString& Label, const TArray<FString>& Options, int32 Index, TFunction<void(int32)> OnChange, const FString& Help)
{
	TSharedRef<SSunsetChoice> C = SNew(SSunsetChoice); C->Label = Label; C->Options = Options; C->Index = FMath::Clamp(Index, 0, FMath::Max(0, Options.Num() - 1)); C->OnChange = MoveTemp(OnChange); C->Help = Help; C->Size = FVector2f(960, 58); return C;
}

bool SSunsetChoice::Adjust(int32 Dir)
{
	if (!bOn || Options.Num() < 2) return true; const int32 Old = Index; Index = bWrap ? (Index + Dir + Options.Num()) % Options.Num() : FMath::Clamp(Index + Dir, 0, Options.Num() - 1);
	if (Index != Old) { Nudge = Dir; if (OnChange) OnChange(Index); } if (TSharedPtr<SSunsetScreen> S = Screen.Pin(); S && S->HUD.IsValid()) S->HUD->UiSound("ui_move"); return true;
}

FReply SSunsetChoice::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E)
{
	if (E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled(); if (TSharedPtr<SSunsetScreen> S = Screen.Pin()) S->Choose(StaticCastSharedRef<SSunsetItem>(AsShared()), false);
	const FVector2f P = FVector2f(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())); if (bOn) Adjust(P.X > Geo.GetLocalSize().X - 380.f && P.X < Geo.GetLocalSize().X - 190.f ? -1 : 1); return FReply::Handled();
}

void SSunsetChoice::Draw(FSunsetDraw& D, float W, float H) const
{
	Highlight(D, W, H, Hot, 0); const float Y = H / 2, L = W - 380.f, R = W - 24.f; D.Text(Label, 24.f + 6.f * Hot, Y, Font(EFace::Medium, Body), bOn ? FMath::Lerp(Soft, Cream, Hot) : Off);
	const FLinearColor A = bOn ? FMath::Lerp(Dim, Gold, Hot) : Off; D.Icon("chevron", L + 12.f - (Nudge < 0 ? -Nudge * 6.f : 0.f), Y, 17.f, A, 180.f); D.Icon("chevron", R - 12.f + (Nudge > 0 ? Nudge * 6.f : 0.f), Y, 17.f, A);
	if (Options.IsValidIndex(Index)) D.Text(Options[Index], (L + R) / 2 + Nudge * 10.f, Y, Font(EFace::Medium, Body), bOn ? Cream : Off, 0.5f);
	if (Options.Num() > 1 && Options.Num() <= 8) { const float Dw = FMath::Min(20.f, 200.f / Options.Num()), X0 = (L + R) / 2 - Dw * Options.Num() / 2; for (int32 I = 0; I < Options.Num(); ++I) D.Box(X0 + I * Dw + 2.f, H - 9.f, Dw - 4.f, 2.f, I == Index ? Alpha(Coral, 0.5f + 0.5f * Hot) : Alpha(Cream, 0.12f), 1.f); }
	D.Box(24.f, H - 1.f, W - 48.f, 1.f, Alpha(Hair, 0.5f));
}

// ---- slider

TSharedRef<SSunsetSlider> SSunsetSlider::Make(const FString& Label, float Min, float Max, float Step, float Value, TFunction<FString(float)> Format, TFunction<void(float, bool)> OnChange, const FString& Help)
{
	TSharedRef<SSunsetSlider> S = SNew(SSunsetSlider); S->Label = Label; S->Min = Min; S->Max = Max; S->Step = Step; S->Value = S->Shown = Value; S->Format = MoveTemp(Format); S->OnChange = MoveTemp(OnChange); S->Help = Help; S->Size = FVector2f(960, 58); return S;
}

void SSunsetSlider::Set(float V, bool bFinal) { V = FMath::Clamp(FMath::GridSnap(V, Step), Min, Max); const bool bNew = !FMath::IsNearlyEqual(V, Value); Value = V; if ((bNew || bFinal) && OnChange) OnChange(Value, bFinal); if (bNew) if (TSharedPtr<SSunsetScreen> S = Screen.Pin(); S && S->HUD.IsValid()) S->HUD->UiSound("ui_move", 0.6f); }
void SSunsetSlider::FromMouse(const FGeometry& Geo, const FPointerEvent& E, bool bFinal) { const FVector2f P = FVector2f(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())); const float W = Geo.GetLocalSize().X, L = W - 380.f, R = W - 110.f; Set(Min + (Max - Min) * FMath::Clamp((P.X - L) / (R - L), 0.f, 1.f), bFinal); }
FReply SSunsetSlider::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E)
{
	if (E.GetEffectingButton() != EKeys::LeftMouseButton || !bOn) return FReply::Unhandled(); if (TSharedPtr<SSunsetScreen> S = Screen.Pin()) S->Choose(StaticCastSharedRef<SSunsetItem>(AsShared()), false);
	FromMouse(Geo, E, false); return FReply::Handled().CaptureMouse(AsShared());
}
FReply SSunsetSlider::OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) { if (HasMouseCapture()) { FromMouse(Geo, E, false); return FReply::Handled(); } return SSunsetItem::OnMouseMove(Geo, E); }
FReply SSunsetSlider::OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) { if (!HasMouseCapture()) return FReply::Unhandled(); FromMouse(Geo, E, true); return FReply::Handled().ReleaseMouseCapture(); }

void SSunsetSlider::Draw(FSunsetDraw& D, float W, float H) const
{
	Highlight(D, W, H, Hot, 0); const float Y = H / 2, L = W - 380.f, R = W - 110.f, T = FMath::Clamp((Shown - Min) / FMath::Max(1e-4f, Max - Min), 0.f, 1.f), X = FMath::Lerp(L, R, T);
	D.Text(Label, 24.f + 6.f * Hot, Y, Font(EFace::Medium, Body), bOn ? FMath::Lerp(Soft, Cream, Hot) : Off); D.Box(L, Y - 2.f, R - L, 4.f, Alpha(Cream, 0.16f), 2.f); D.Fade(L, Y - 2.f, FMath::Max(4.f, X - L), 4.f, Alpha(Coral, 0.75f), FMath::Lerp(Coral, Gold, T), false, 2.f);
	D.Disc(X, Y, 7.f + 3.f * Hot, Alpha(Night, 0.8f)); D.Disc(X, Y, 5.f + 3.f * Hot, FMath::Lerp(Soft, Cream, Hot)); D.Text(Format ? Format(Value) : FString::FromInt(int32(Value)), W - 24.f, Y, Font(EFace::Medium, Body), Cream, 1.f);
	D.Box(24.f, H - 1.f, W - 48.f, 1.f, Alpha(Hair, 0.5f));
}

// ---- screen

void SSunsetScreen::Choose(TSharedPtr<SSunsetItem> Item, bool bSound)
{
	TSharedPtr<SSunsetItem> Old = Current.Pin(); if (Old == Item) return; if (Old) Old->bChosen = false; Current = Item; if (!Item) return;
	Item->bChosen = true; if (Item->OnChosen) Item->OnChosen(); if (bSound && Age > 0.1f && HUD.IsValid()) HUD->UiSound("ui_move", 0.7f);
}

bool SSunsetScreen::MoveChoice(int32 DX, int32 DY)
{
	TSharedPtr<SSunsetItem> Now = Current.Pin(); if (!Now) { for (auto& I : Items) if (I->bOn) { Choose(I); break; } return true; }
	TSharedPtr<SSunsetItem> Best; float BestCost = 1e9f; const FVector2f P = Now->Nav;
	for (int32 Pass = 0; Pass < 2 && !Best; ++Pass) for (auto& I : Items)		// second pass: past the end, back to the other end
	{
		if (I == Now || I->GetVisibility() != EVisibility::Visible) continue; const FVector2f Q = I->Nav - P; float Cost = 1e9f;
		if (DY) { if (FMath::Abs(Q.X) > 0.01f) continue; const float Along = Q.Y * DY; if (Pass == 0) { if (Along <= 0) continue; Cost = Along; } else Cost = 1e6f + Along; }
		else { const float Along = Q.X * DX; if (Pass == 1 || Along <= 0.01f) continue; Cost = Along * 1000.f + FMath::Abs(Q.Y); }
		if (Cost < BestCost) { BestCost = Cost; Best = I; }
	}
	if (!Best) return false; Choose(Best); if (TSharedPtr<SScrollBox> S = Best->Scroll.Pin()) S->ScrollDescendantIntoView(Best.ToSharedRef(), true, EDescendantScrollDestination::IntoView, 30.f); return true;
}

bool SSunsetScreen::HandleKey(const FKey& Key, bool bRepeat)
{
	if (Key == EKeys::Up || Key == EKeys::W) return MoveChoice(0, -1);
	if (Key == EKeys::Down || Key == EKeys::S) return MoveChoice(0, 1);
	if (Key == EKeys::Left || Key == EKeys::A || Key == EKeys::Right || Key == EKeys::D) { const int32 Dir = Key == EKeys::Left || Key == EKeys::A ? -1 : 1; TSharedPtr<SSunsetItem> I = Current.Pin(); if (I && I->Adjust(Dir)) return true; return MoveChoice(Dir, 0); }
	if (bRepeat) return false;
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar) { if (TSharedPtr<SSunsetItem> I = Current.Pin()) { if (HUD.IsValid()) HUD->UiSound(I->bOn ? "ui_click" : "ui_denied"); if (I->bOn) { I->Press = 1.f; I->Use(); } } return true; }
	if (Key == EKeys::Escape || Key == EKeys::BackSpace) { GoBack(); return true; }
	return false;
}

void SSunsetScreen::GoBack() { if (HUD.IsValid()) { HUD->UiSound("ui_back"); HUD->Back(); } }

void SSunsetScreen::Tick(const FGeometry& Geo, const double Now, const float Dt)
{
	Age += FMath::Min(Dt, 0.05f); const float E = Ease(Age / 0.28f); SetRenderOpacity(E); SetRenderTransform(FSlateRenderTransform(FVector2f(IsDialog() ? 0.f : (1.f - E) * 26.f, IsDialog() ? (1.f - E) * 18.f : 0.f)));
}

// ---- root

void SSunsetMenuRoot::Construct(const FArguments&, ASunsetHUD* InHUD)
{
	HUD = InHUD; SetCanTick(true); SetVisibility(EVisibility::Collapsed); ChildSlot[SAssignNew(Holder, SOverlay)];
}

void SSunsetMenuRoot::Push(TSharedRef<SSunsetScreen> S)
{
	S->HUD = HUD; Stack.Add(S); S->Build(); if (!S->Chosen() && S->ChoosesFirst()) for (auto& I : S->Items) if (I->bOn) { S->Choose(I, false); break; }
	Holder->AddSlot()[S]; Arrange(); S->OnShown(); FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly);
}

void SSunsetMenuRoot::Pop()
{
	if (!Stack.Num()) return; TSharedPtr<SSunsetScreen> S = Stack.Pop(); S->OnClosed(); Holder->RemoveSlot(S.ToSharedRef()); Arrange(); if (Top()) { Top()->Age = FMath::Min(Top()->Age, 0.06f); Top()->OnShown(); }
}

void SSunsetMenuRoot::Clear() { while (Stack.Num()) { TSharedPtr<SSunsetScreen> S = Stack.Pop(); S->OnClosed(); Holder->RemoveSlot(S.ToSharedRef()); } Arrange(); }

void SSunsetMenuRoot::Arrange()
{
	SetVisibility(Stack.Num() ? EVisibility::Visible : Shown > 0.01f ? EVisibility::HitTestInvisible : EVisibility::Collapsed); bool bOver = true;
	for (int32 I = Stack.Num() - 1; I >= 0; --I) { const bool bTop = I == Stack.Num() - 1; Stack[I]->SetVisibility(bTop ? EVisibility::SelfHitTestInvisible : bOver ? EVisibility::HitTestInvisible : EVisibility::Collapsed); bOver = bOver && Stack[I]->IsDialog(); }
}

FReply SSunsetMenuRoot::OnKeyDown(const FGeometry& Geo, const FKeyEvent& E)
{
	const FKey K = E.GetKey(); if (K == EKeys::F1) return FReply::Unhandled();
	if (TSharedPtr<SSunsetScreen> S = Top()) S->HandleKey(K, E.IsRepeat()); return FReply::Handled();
}

FReply SSunsetMenuRoot::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E)
{
	if (E.GetEffectingButton() == EKeys::RightMouseButton || E.GetEffectingButton() == EKeys::ThumbMouseButton) if (TSharedPtr<SSunsetScreen> S = Top()) S->GoBack(); return FReply::Handled();
}

void SSunsetMenuRoot::Tick(const FGeometry& Geo, const double Now, const float RawDt)
{
	const float Dt = FMath::Min(RawDt, 0.05f); TSharedPtr<SSunsetScreen> S; for (int32 I = Stack.Num() - 1; I >= 0; --I) if (!Stack[I]->IsDialog()) { S = Stack[I]; break; }
	auto To = [Dt](float& V, bool b) { V = FMath::FInterpConstantTo(V, b ? 1.f : 0.f, Dt, 4.5f); }; const ESunsetBack B = S ? S->Behind() : ESunsetBack::Blur;
	To(Shown, Stack.Num() > 0); To(Blur, S && B == ESunsetBack::Blur); To(City, S && B == ESunsetBack::City); To(Solid, S && B == ESunsetBack::Solid); To(StageDark, S && B == ESunsetBack::Stage);
	const FName T = Top() ? Top()->Id() : NAME_None; HintsAge = T == LastTop ? HintsAge + Dt : 0.f; LastTop = T; if (!Stack.Num() && Shown <= 0.01f && GetVisibility() != EVisibility::Collapsed) SetVisibility(EVisibility::Collapsed);
	// the keyboard belongs to the menu while one is open, whatever was clicked or told in between
	if (Stack.Num() && !HasAnyUserFocusOrFocusedDescendants()) FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly);
}

int32 SSunsetMenuRoot::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const float W = Geo.GetLocalSize().X, H = Geo.GetLocalSize().Y; FSunsetDraw D(Geo, Out, Layer);
	if (Blur > 0.01f) { D.Blur(0, 0, W, H, 16.f * Ease(Blur)); D.Box(0, 0, W, H, Alpha(Night, 0.56f * Ease(Blur))); D.Fade(0, 0, W * 0.7f, H, Alpha(Night, 0.5f * Blur), Alpha(Night, 0.f)); D.Image("glow", -W * 0.25f, H * 0.45f, W * 0.9f, H * 1.1f, Alpha(Coral, 0.10f * Blur)); }
	if (City > 0.01f) { D.Fade(0, 0, W * 0.62f, H, Alpha(Night, 0.86f * City), Alpha(Night, 0.f)); D.Fade(0, H * 0.72f, W, H * 0.28f, Alpha(Night, 0.f), Alpha(Night, 0.62f * City), true); D.Image("vignette", 0, 0, W, H, Alpha(Night, 0.5f * City)); }
	if (StageDark > 0.01f) { D.Fade(0, H * 0.78f, W, H * 0.22f, Alpha(Night, 0.f), Alpha(Night, 0.6f * StageDark), true); D.Image("vignette", 0, 0, W, H, Alpha(Night, 0.55f * StageDark)); }
	if (Solid > 0.01f) D.Box(0, 0, W, H, Alpha(Sea, Solid));
	int32 L = SCompoundWidget::OnPaint(Args, Geo, Cull, Out, D.Layer + 1, Style, bEnabled);
	if (TSharedPtr<SSunsetScreen> S = Top())
	{
		FSunsetDraw F(Geo, Out, L, Ease(HintsAge / 0.4f)); float X = W - Margin - 20.f; const float Y = H - Margin + 4.f; const TArray<TPair<FString, FString>> Rows = S->Hints();
		for (int32 I = Rows.Num() - 1; I >= 0; --I)
		{
			X -= F.Text(Rows[I].Value, X, Y, Font(EFace::Medium, Small), Alpha(Soft, 0.9f), 1.f, 0.7f) + 10.f; TArray<FString> Keys; Rows[I].Key.ParseIntoArray(Keys, TEXT("|"));
			for (int32 K = Keys.Num() - 1; K >= 0; --K) { X -= FSunsetDraw::KeyWidth(Keys[K], 27.f); F.Key(Keys[K], X, Y, 27.f, false); X -= 5.f; } X -= 23.f;
		}
		L = F.Layer;
	}
	return L;
}

// ---- small builders

	TSharedRef<SWidget> Heading(const FString& Text, const FString& Little)
	{
		return SSunsetArt::Make(FVector2f(900, Little.IsEmpty() ? 84.f : 112.f), [Text, Little](FSunsetDraw& D, float W, float H)
		{
			float Y = 30.f; if (!Little.IsEmpty()) { D.Text(Little, 2, 12, Font(EFace::Bold, Small, 60), Gold); Y = 58.f; }
			D.Text(Text, 0, Y, Font(EFace::Thin, TitlePx, 90), Cream); D.Fade(2, Y + 40.f, 96, 3, Coral, Gold, false, 1.5f);
		});
	}

	TSharedRef<SWidget> Words(const FString& Text, EFace Face, float Size, const FLinearColor& Color, float WrapAt)
	{
		return SNew(STextBlock).Text(FText::FromString(Text)).Font(Font(Face, Size)).ColorAndOpacity(Color).WrapTextAt(WrapAt).LineHeightPercentage(1.12f);
	}

	TSharedRef<SWidget> GlassPanel(TSharedRef<SWidget> Content, FMargin Padding, float Tint)
	{
		return SNew(SOverlay) + SOverlay::Slot()[SSunsetArt::Make(FVector2f(10, 10), [Tint](FSunsetDraw& D, float W, float H) { D.GlassBox(0, 0, W, H, PanelRadius, Tint, false); })] + SOverlay::Slot().Padding(Padding)[Content];
	}

	TSharedRef<SWidget> Gap(float H) { return SNew(SSpacer).Size(FVector2D(1, H)); }
}
