#pragma once
#include "UI/SunsetStyle.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

#if UE_BUILD_SHIPPING
// Slate writes the path of the source file into every widget, in Shipping too. The public EXE must not carry folders of the PC it was built on.
#undef SNew
#undef SAssignNew
#define SNew(WidgetType, ...) MakeTDecl<WidgetType>(#WidgetType, "", 0, RequiredArgs::MakeRequiredArgs(__VA_ARGS__)) <<= TYPENAME_OUTSIDE_TEMPLATE WidgetType::FArguments()
#define SAssignNew(ExposeAs, WidgetType, ...) MakeTDecl<WidgetType>(#WidgetType, "", 0, RequiredArgs::MakeRequiredArgs(__VA_ARGS__)) . Expose(ExposeAs) <<= TYPENAME_OUTSIDE_TEMPLATE WidgetType::FArguments()
#endif

class ASunsetHUD;
class SScrollBox;
class SOverlay;

namespace SunsetUI
{
class SSunsetScreen;

/** One thing in a menu that can be chosen with the mouse or the keys. Draws itself; the screen moves the choice. */
class SSunsetItem : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetItem) {} SLATE_END_ARGS()
	void Construct(const FArguments&) { SetCanTick(true); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override;
	virtual bool ComputeVolatility() const override { return true; }
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& Geo, const FPointerEvent& E) override { return OnMouseButtonDown(Geo, E); }
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override { return FCursorReply::Cursor(bOn ? EMouseCursor::Hand : EMouseCursor::Default); }

	virtual void Use() { if (OnUse) OnUse(); }
	/** Left and right keys. False: the choice moves to the next column instead. */
	virtual bool Adjust(int32 Dir) { return false; }
	virtual void Draw(FSunsetDraw& D, float W, float H) const = 0;

	TSharedRef<SSunsetItem> At(float Column, float Row) { Nav = FVector2f(Column, Row); return StaticCastSharedRef<SSunsetItem>(AsShared()); }
	TFunction<void()> OnUse, OnChosen;
	FString Help;
	FVector2f Nav = FVector2f::ZeroVector, Size = FVector2f(400, 56);
	bool bOn = true, bChosen = false;
	float Hot = 0.f, Press = 0.f;			// eased 0..1
	TWeakPtr<SSunsetScreen> Screen; TWeakPtr<SScrollBox> Scroll;
};

/** Text button. Big: main menu line. Row: line of a list with an icon and a note at the right. Action: filled button. Tab: head of a page. */
class SSunsetButton : public SSunsetItem
{
public:
	enum EKind { Big, Row, Action, Tab };
	static TSharedRef<SSunsetButton> Make(EKind Kind, const FString& Label, TFunction<void()> OnUse, FName Icon = NAME_None, FVector2f Size = FVector2f::ZeroVector);
	virtual void Draw(FSunsetDraw& D, float W, float H) const override;
	EKind Kind = Big; FString Label, Note; FName Icon; FLinearColor NoteColor = SunsetUI::Soft, IconColor = SunsetUI::Soft; bool bActive = false, bDanger = false;
};

/** Name on the left, one of several values on the right: < Yüksek > */
class SSunsetChoice : public SSunsetItem
{
public:
	static TSharedRef<SSunsetChoice> Make(const FString& Label, const TArray<FString>& Options, int32 Index, TFunction<void(int32)> OnChange, const FString& Help = FString());
	virtual void Draw(FSunsetDraw& D, float W, float H) const override;
	virtual bool Adjust(int32 Dir) override;
	virtual void Use() override { Adjust(1); }
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override;
	FString Label; TArray<FString> Options; int32 Index = 0; TFunction<void(int32)> OnChange; float Nudge = 0; bool bWrap = true;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override { SSunsetItem::Tick(Geo, Now, Dt); Nudge = FMath::FInterpTo(Nudge, 0.f, Dt, 14.f); }
};

class SSunsetSlider : public SSunsetItem
{
public:
	static TSharedRef<SSunsetSlider> Make(const FString& Label, float Min, float Max, float Step, float Value, TFunction<FString(float)> Format, TFunction<void(float, bool /*bFinal*/)> OnChange, const FString& Help = FString());
	virtual void Draw(FSunsetDraw& D, float W, float H) const override;
	virtual bool Adjust(int32 Dir) override { Set(Value + Dir * Step, true); return true; }
	virtual void Use() override {}
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) override;
	void Set(float V, bool bFinal);
	void FromMouse(const FGeometry& Geo, const FPointerEvent& E, bool bFinal);
	FString Label; float Min = 0, Max = 1, Step = 0.05f, Value = 0, Shown = 0; TFunction<FString(float)> Format; TFunction<void(float, bool)> OnChange;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override { SSunsetItem::Tick(Geo, Now, Dt); Shown = FMath::FInterpTo(Shown, Value, Dt, 24.f); }
};

/** Free drawing inside a menu, not selectable. */
class SSunsetArt : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetArt) {} SLATE_END_ARGS()
	void Construct(const FArguments&) { SetVisibility(EVisibility::HitTestInvisible); }
	static TSharedRef<SSunsetArt> Make(FVector2f Size, TFunction<void(FSunsetDraw&, float, float)> Draw) { TSharedRef<SSunsetArt> A = SNew(SSunsetArt); A->Size = Size; A->Draw = MoveTemp(Draw); return A; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size); }
	virtual bool ComputeVolatility() const override { return true; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		FSunsetDraw D(Geo, Out, Layer, Style.GetColorAndOpacityTint().A); if (Draw) Draw(D, Geo.GetLocalSize().X, Geo.GetLocalSize().Y); return D.Layer;
	}
	FVector2f Size = FVector2f(100, 100); TFunction<void(FSunsetDraw&, float, float)> Draw;
};

/** What lies behind a screen. */
enum class ESunsetBack : uint8 { City, Blur, Stage, Solid };

/** A page of the menu. Subclasses fill it in Build. */
class SSunsetScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetScreen) {} SLATE_END_ARGS()
	void Construct(const FArguments&) { SetCanTick(true); }
	virtual void Build() = 0;
	/** Called when it becomes the top screen, first or again. */
	virtual void OnShown() {}
	virtual void OnClosed() {}
	virtual FName Id() const = 0;
	virtual ESunsetBack Behind() const { return ESunsetBack::Blur; }
	virtual bool PausesGame() const { return true; }
	virtual bool IsDialog() const { return false; }
	virtual bool ChoosesFirst() const { return true; }
	/** Key hints at the bottom: key cap text ("#chevron:90" is an icon) and what it does. */
	virtual TArray<TPair<FString, FString>> Hints() const { return { { TEXT("Enter"), TEXT("Seç") }, { TEXT("Esc"), TEXT("Geri") } }; }
	/** Returns true if used. The basic version moves the choice, activates and goes back. */
	virtual bool HandleKey(const FKey& Key, bool bRepeat);
	virtual void KeyUp(const FKey& Key) {}
	virtual void GoBack();
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override;

	void Choose(TSharedPtr<SSunsetItem> Item, bool bSound = true);
	TSharedPtr<SSunsetItem> Chosen() const { return Current.Pin(); }
	void Reset() { Items.Reset(); }
	template<class T> TSharedRef<T> Add(TSharedRef<T> Item, float Column, float Row) { Item->At(Column, Row); Item->Screen = SharedThis(this); Items.Add(Item); return Item; }
	bool MoveChoice(int32 DX, int32 DY);

	TWeakObjectPtr<ASunsetHUD> HUD;
	TArray<TSharedRef<SSunsetItem>> Items;
	TWeakPtr<SSunsetItem> Current;
	float Age = 0.f; bool bLeaving = false;
};

/** The full screen widget below all menus: holds the stack, the background, the hints and the keyboard focus. */
class SSunsetMenuRoot : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetMenuRoot) {} SLATE_END_ARGS()
	void Construct(const FArguments&, ASunsetHUD* InHUD);
	virtual bool SupportsKeyboardFocus() const override { return Stack.Num() > 0; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& E) override;
	virtual FReply OnKeyUp(const FGeometry& Geo, const FKeyEvent& E) override { if (TSharedPtr<SSunsetScreen> S = Top()) S->KeyUp(E.GetKey()); return FReply::Handled(); }
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) override { return FReply::Handled(); }
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& E) override { return FReply::Handled(); }
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override { return FCursorReply::Cursor(EMouseCursor::Default); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override;
	virtual bool ComputeVolatility() const override { return true; }

	void Push(TSharedRef<SSunsetScreen> S);
	void Pop();
	void Clear();
	TSharedPtr<SSunsetScreen> Top() const { return Stack.Num() ? Stack.Last() : TSharedPtr<SSunsetScreen>(); }
	int32 Num() const { return Stack.Num(); }
	bool Contains(FName Id) const { return Stack.ContainsByPredicate([Id](const TSharedPtr<SSunsetScreen>& S) { return S->Id() == Id; }); }

private:
	void Arrange();
	TWeakObjectPtr<ASunsetHUD> HUD;
	TArray<TSharedPtr<SSunsetScreen>> Stack;
	TSharedPtr<SOverlay> Holder;
	float Shown = 0.f, Blur = 0.f, City = 0.f, Solid = 0.f, StageDark = 0.f, HintsAge = 0.f; FName LastTop;
};

	/** The light behind the chosen line: a coral edge at the left that fades out to the right. */
	void Highlight(FSunsetDraw& D, float W, float H, float Hot, float Press, float Radius = ItemRadius);
	/** Page title: thin capitals with a short coral line. */
	TSharedRef<SWidget> Heading(const FString& Text, const FString& Little = FString());
	TSharedRef<SWidget> Words(const FString& Text, EFace Face, float Size, const FLinearColor& Color, float WrapAt = 0.f);
	/** A glass panel around content. */
	TSharedRef<SWidget> GlassPanel(TSharedRef<SWidget> Content, FMargin Padding = FMargin(28), float Tint = 0.62f);
	TSharedRef<SWidget> Gap(float H);
	/** An empty list that scrolls, with a thin bar. */
	TSharedRef<SScrollBox> ThinScroll();
}
