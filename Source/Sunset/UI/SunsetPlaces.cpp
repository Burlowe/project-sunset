#include "UI/SunsetScreens.h"
#include "Audio/SunsetAudio.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetMap.h"
#include "UI/SunsetStage.h"
#include "Vehicles/SunsetVehicle.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace SunsetUI
{

// ---- numbers of the big map, 1080p pixels per metre
static constexpr float ZoomMin = 1.05f, ZoomMax = 6.5f, ZoomStart = 2.1f, PanSpeed = 900.f, PickRadius = 26.f;
static constexpr float LegendWidth = 372.f;

TSharedRef<SScrollBox> ThinScroll()
{
	static FScrollBarStyle Bar; static bool bMade = false;
	if (!bMade) { bMade = true; const FSlateRoundedBoxBrush Thumb(Alpha(Cream, 0.35f), 2.f), None(FLinearColor::Transparent, 2.f); Bar.SetNormalThumbImage(Thumb).SetHoveredThumbImage(Thumb).SetDraggedThumbImage(Thumb).SetVerticalBackgroundImage(None).SetHorizontalBackgroundImage(None).SetVerticalTopSlotImage(None).SetVerticalBottomSlotImage(None).SetThickness(4.f); }
	static FScrollBoxStyle Box = FScrollBoxStyle().SetTopShadowBrush(FSlateNoResource()).SetBottomShadowBrush(FSlateNoResource()).SetLeftShadowBrush(FSlateNoResource()).SetRightShadowBrush(FSlateNoResource());
	return SNew(SScrollBox).Style(&Box).ScrollBarStyle(&Bar).ScrollBarThickness(FVector2D(4, 4)).ScrollBarPadding(FMargin(6, 0, 0, 0)).AnimateWheelScrolling(true).ConsumeMouseWheel(EConsumeMouseWheel::Always);
}

// ==== the big map

class SSunsetMapBoard : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSunsetMapBoard) {} SLATE_END_ARGS()
	void Construct(const FArguments&, ASunsetHUD* InHUD)
	{
		HUD = InHUD; SetCanTick(true); Places = PlaceBlips(USunsetCity::Get(InHUD)); Zoom = WantZoom = ZoomStart; if (const ASunsetCharacter* C = ASunsetCharacter::Get(InHUD)) Center = Want = FVector2D(C->GetActorLocation()) * 0.62;	// the player in view, but no sea without end
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100, 100); }
	virtual bool ComputeVolatility() const override { return true; }

	FSunsetMapView View(const FGeometry& G) const { FSunsetMapView V; V.Center = Center; V.PxPerM = Zoom; V.X = G.GetLocalSize().X / 2 + LegendWidth * 0.25f; V.Y = G.GetLocalSize().Y / 2; return V; }
	virtual void Tick(const FGeometry& G, const double Now, const float RawDt) override
	{
		const float Dt = FMath::Min(RawDt, 0.05f); Time += Dt; WantZoom = FMath::Clamp(WantZoom + Zooming * WantZoom * 1.8f * Dt, ZoomMin, ZoomMax); if (!Pan.IsNearlyZero()) { Want += FVector2D(-Pan.Y, Pan.X) * (PanSpeed / Zoom * 100.f * Dt); bKeys = true; }
		const double LimX = FMath::Max(3000.0, 38000.0 - G.GetLocalSize().Y * 0.36 / Zoom * 100.0), LimY = FMath::Max(3000.0, 38000.0 - G.GetLocalSize().X * 0.3 / Zoom * 100.0); Want.X = FMath::Clamp(Want.X, -LimX, LimX); Want.Y = FMath::Clamp(Want.Y, -LimY, LimY); const float OldZoom = Zoom; Zoom = FMath::FInterpTo(Zoom, WantZoom, Dt, 14.f);
		if (bZoomAt && !FMath::IsNearlyEqual(OldZoom, Zoom, 1e-5f)) { FSunsetMapView A = View(G); A.PxPerM = OldZoom; const FVector2D P = A.ToWorld(ZoomAt); A.PxPerM = Zoom; const FVector2D Slip = P - A.ToWorld(ZoomAt); Center += Slip; Want += Slip; }	// the place under the mouse stays there
		Center = FMath::Vector2DInterpTo(Center, Want, Dt, bDrag ? 40.f : 12.f);
		const FSunsetMapView V = View(G); const FVector2f At = bKeys ? FVector2f(V.X, V.Y) : Cursor; Picked = FSunsetBlip(); float Best = PickRadius; auto Try = [&](const FSunsetBlip& B) { if (B.Group == TEXT("police")) return; const float L = FVector2f::Distance(V.ToScreen(B.Pos), At); if (L < Best) { Best = L; Picked = B; } }; for (const FSunsetBlip& B : Places) Try(B); for (const FSunsetBlip& B : LiveBlips(HUD.Get())) Try(B);
	}
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		FSunsetDraw D(G, Out, Layer, Style.GetColorAndOpacityTint().A); const float W = G.GetLocalSize().X, H = G.GetLocalSize().Y; const FSunsetMapView V = View(G); const ASunsetHUD* U = HUD.Get(); if (!U) return Layer; V.DrawRect(D, 0, 0, W, H);
		// names lie on the map: streets when near, districts when far
		if (const float A = FMath::Clamp((Zoom - 1.7f) / 0.6f, 0.f, 1.f); A > 0) for (const FSunsetStreetLabel& L : StreetLabels()) { const FVector2f P = V.ToScreen(FVector(L.North, L.East, 0) * 100.0); if (P.X > -200 && P.Y > -200 && P.X < W + 200 && P.Y < H + 200) D.Text(L.Name, P.X, P.Y, Font(EFace::Bold, FMath::Clamp(5.6f * Zoom, 12.f, 24.f), 60), Alpha(Hex(0x10183A), 0.9f * A), 0.5f, 0.f, L.Angle); }
		if (const USunsetCity* City = USunsetCity::Get(U)) for (const FSunsetDistrict& Dis : City->Districts)
		{
			// long strips along the shore carry their name upright
			FBox2D B(ForceInit); for (const FVector2D& P : Dis.Polygon) B += P; const FVector2f Q = V.ToScreen(FVector(B.GetCenter(), 0)); const float A = FMath::Clamp((3.4f - Zoom) / 0.8f, 0.f, 1.f); const bool bStrip = B.GetSize().X > B.GetSize().Y * 2.2;
			if (A > 0) D.Text(Dis.Name.ToString(), Q.X, Q.Y, Font(EFace::Medium, 15.f + 4.f * Zoom, 90), Alpha(Cream, 0.72f * A), 0.5f, bStrip ? 0.f : 1.f, bStrip ? -90.f : 0.f);
		}
		if (const TArray<FVector> Ring = SearchRing(U); Ring.Num()) V.DrawRoute(D, Ring, Alpha(Blue, 0.8f), 3.f, false);
		FVector Goal; bool bMission = false; if (U->GetGoal(Goal, &bMission)) V.DrawRoute(D, U->GetRoute(), bMission ? Coral : Gold, 5.5f, false);
		const float S = FMath::Clamp(0.82f + Zoom * 0.11f, 0.95f, 1.35f); auto Draw = [&](const FSunsetBlip& B) { const FVector2f Q = V.ToScreen(B.Pos); if (Q.X < -40 || Q.Y < -40 || Q.X > W + 40 || Q.Y > H + 40) return; const bool bPick = Picked.Icon == B.Icon && Picked.Pos.Equals(B.Pos, 1.f); const float Dimmed = Only.IsNone() || B.Group == Only || !Places.ContainsByPredicate([&](const FSunsetBlip& X) { return X.Group == B.Group; }) ? 1.f : 0.3f; DrawBlip(D, B, Q.X, Q.Y, S * (bPick ? 1.3f : 1.f) * (B.bMinor ? 0.9f : 1.12f), Dimmed); };
		for (const FSunsetBlip& B : Places) if (!B.bMinor || Zoom > 1.5f || B.Group == Only) Draw(B); const TArray<FSunsetBlip> Live = LiveBlips(U); for (int32 I = Live.Num() - 1; I >= 0; --I) Draw(Live[I]);
		if (const ASunsetCharacter* C = ASunsetCharacter::Get(U)) { const FVector2f Q = V.ToScreen(C->GetActorLocation()); const float Yaw = float((C->GetVehicle() ? C->GetVehicle()->GetActorRotation() : C->GetActorRotation()).Yaw), P = FMath::Frac(Time * 0.6f); D.Arc(Q.X, Q.Y, 14.f + P * 26.f, 2.f, 0, 360, Alpha(Cream, 0.6f * (1 - P)), Alpha(Cream, 0.6f * (1 - P)), false); D.Icon("arrow", Q.X, Q.Y, 36.f, Alpha(Night, 0.9f), Yaw); D.Icon("arrow", Q.X, Q.Y, 27.f, Cream, Yaw); }
		if (bKeys) { for (int32 I = 0; I < 4; ++I) { const float A = I * PI / 2, Sx = FMath::Sin(A), Cx = FMath::Cos(A); D.Lines({ FVector2f(V.X + Sx * 9, V.Y - Cx * 9), FVector2f(V.X + Sx * 20, V.Y - Cx * 20) }, Cream, 2.2f); } D.Disc(V.X, V.Y, 2.4f, Coral); }
		if (!Picked.Icon.IsNone())
		{
			const FVector2f Q = V.ToScreen(Picked.Pos); const FString Name = Picked.Label.IsEmpty() ? Picked.Group == TEXT("waypoint") ? TEXT("İşaretin") : TEXT("Hedef") : Picked.Label; const ASunsetCharacter* C = ASunsetCharacter::Get(U); const FString Far = C ? Metres(float(FVector::Dist2D(C->GetActorLocation(), Picked.Pos))) : FString();
			const FSlateFontInfo F = Font(EFace::Medium, Body); const float Wide = FMath::Max(Measure(Name, F).X, 70.f) + 44.f, X = FMath::Clamp(Q.X - Wide / 2, 8.f, W - Wide - 8.f), Y = Q.Y - 92.f; D.Box(X, Y, Wide, 62, Alpha(Night, 0.93f), 10.f, Hair); D.Text(Name, X + Wide / 2, Y + 22, F, Cream, 0.5f); D.Text(Far, X + Wide / 2, Y + 45, Font(EFace::Text, Tiny), Picked.Color, 0.5f);
		}
		D.Image("vignette", 0, 0, W, H, Alpha(Night, 0.75f)); return D.Layer;
	}
	FVector2f Local(const FGeometry& G, const FPointerEvent& E) const { return FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())); }
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override
	{
		Cursor = Local(G, E); bKeys = false; if (E.GetEffectingButton() == EKeys::RightMouseButton) { if (HUD->HasWaypoint()) { HUD->ClearWaypoint(); HUD->UiSound("ui_back"); return FReply::Handled(); } return FReply::Unhandled(); }
		if (E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled(); bDrag = true; Dragged = 0; return FReply::Handled().CaptureMouse(AsShared());
	}
	virtual FReply OnMouseMove(const FGeometry& G, const FPointerEvent& E) override
	{
		const FVector2f P = Local(G, E); if (!E.GetCursorDelta().IsNearlyZero()) bKeys = false; if (bDrag) { const FVector2f Dl = P - Cursor; Dragged += Dl.Size(); if (Dragged > 5.f) Want += FVector2D(Dl.Y, -Dl.X) * (100.0 / Zoom); } Cursor = P; return FReply::Handled();
	}
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override { if (!bDrag) return FReply::Unhandled(); bDrag = false; Cursor = Local(G, E); if (Dragged <= 5.f) Mark(View(G).ToWorld(Cursor)); return FReply::Handled().ReleaseMouseCapture(); }
	virtual FReply OnMouseWheel(const FGeometry& G, const FPointerEvent& E) override { ZoomAt = Local(G, E); bZoomAt = true; WantZoom = FMath::Clamp(WantZoom * FMath::Pow(1.22f, E.GetWheelDelta()), ZoomMin, ZoomMax); return FReply::Handled(); }
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override { return FCursorReply::Cursor(bDrag && Dragged > 5.f ? EMouseCursor::GrabHandClosed : EMouseCursor::Crosshairs); }

	/** Sets the waypoint there, or on the sign under it. The same place again takes it away. */
	void Mark(const FVector2D& Where)
	{
		if (Picked.Group == TEXT("waypoint")) { HUD->ClearWaypoint(); HUD->UiSound("ui_back"); return; }
		const FVector P = Picked.Icon.IsNone() ? FVector(Where, 0) : Picked.Pos; HUD->SetWaypoint(P);
	}
	void GoTo(const FVector& P, float NewZoom = 0.f) { Want = FVector2D(P); bZoomAt = false; if (NewZoom > 0) WantZoom = NewZoom; }
	TWeakObjectPtr<ASunsetHUD> HUD; TArray<FSunsetBlip> Places; FSunsetBlip Picked; FName Only;
	FVector2D Center = FVector2D::ZeroVector, Want = FVector2D::ZeroVector; FVector2f Pan = FVector2f::ZeroVector, Cursor = FVector2f(-999, -999), ZoomAt = FVector2f::ZeroVector; float Zoom = 2, WantZoom = 2, Dragged = 0, Zooming = 0, Time = 0; bool bDrag = false, bKeys = false, bZoomAt = false;
};

class SSunsetMapPage : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "map"; }
	virtual ESunsetBack Behind() const override { return ESunsetBack::Solid; }
	virtual bool ChoosesFirst() const override { return false; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("Sol tık|Enter"), TEXT("İşaretle") }, { TEXT("X"), TEXT("İşareti sil") }, { TEXT("W|A|S|D"), TEXT("Kaydır") }, { TEXT("#minus|#plus"), TEXT("Yakınlık") }, { TEXT("Tab"), TEXT("Yerler") }, { TEXT("Esc"), TEXT("Geri") } }; }
	virtual void Build() override
	{
		TSharedRef<SVerticalBox> List = SNew(SVerticalBox); SAssignNew(Board, SSunsetMapBoard, HUD.Get()); int32 Row = 0;
		static const TPair<const TCHAR*, const TCHAR*> Groups[] = { { TEXT("home"), TEXT("Ev") }, { TEXT("garage"), TEXT("Garaj") }, { TEXT("dealer"), TEXT("Araç galerisi") }, { TEXT("clothes"), TEXT("Kıyafet") }, { TEXT("market"), TEXT("Market") }, { TEXT("food"), TEXT("Yeme içme") }, { TEXT("club"), TEXT("Gece kulübü") }, { TEXT("fuel"), TEXT("Benzinlik") }, { TEXT("hospital"), TEXT("Hastane") }, { TEXT("police"), TEXT("Karakol") }, { TEXT("landmark"), TEXT("Gezilecek yerler") } };
		for (const auto& G : Groups)
		{
			const FName Id(G.Key); int32 N = 0; for (const FSunsetBlip& B : Board->Places) N += B.Group == Id; if (!N) continue; TSharedRef<SSunsetButton> B = Add(SSunsetButton::Make(SSunsetButton::Row, G.Value, [this, Id] { NextPlace(Id); }, PlaceIcon(Id, NAME_None), { LegendWidth - 24, 46 }), 0, Row++);
			B->IconColor = PlaceColor(Id); if (N > 1) B->Note = FString::FromInt(N); B->OnChosen = [this, Id] { if (Age > 0.2f) Board->Only = Id; }; List->AddSlot().AutoHeight()[B];
		}
		ChildSlot[SNew(SOverlay) + SOverlay::Slot()[Board.ToSharedRef()]
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(Margin, Margin, 0, 0)[SNew(SBox).WidthOverride(LegendWidth)[SNew(SOverlay) + SOverlay::Slot()[SSunsetArt::Make({ 10, 10 }, [](FSunsetDraw& D, float W, float H) { D.GlassBox(0, 0, W, H, PanelRadius, 0.86f, false); })]
				+ SOverlay::Slot().Padding(12, 24, 12, 14)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight().Padding(18, 0, 0, 14)[SSunsetArt::Make({ 300, 74 }, [this](FSunsetDraw& D, float W, float H) { D.Text(TEXT("Santa Vela"), 0, 20, Font(EFace::Thin, 38, 20), Cream); D.Fade(1, 50, 64, 3, Coral, Gold, false, 1.5f); })] + SVerticalBox::Slot().AutoHeight()[List]]]]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, Margin, Margin, 0)[SSunsetArt::Make({ 420, 70 }, [this](FSunsetDraw& D, float W, float H) { FVector G; if (!HUD.IsValid() || !HUD->GetGoal(G)) return; const TArray<FVector>& R = HUD->GetRoute(); double L = 0; for (int32 I = 0; I + 1 < R.Num(); ++I) L += FVector::Dist(R[I], R[I + 1]); const ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get()); if (L <= 0 && C) L = FVector::Dist2D(C->GetActorLocation(), G); const FString T = Metres(float(L)); const float Tw = Measure(T, Font(EFace::Caps, 32)).X; D.GlassBox(W - Tw - 88, 0, Tw + 88, 60, 30, 0.86f, false); D.Icon("waypoint", W - Tw - 54, 30, 24, Gold); D.Text(T, W - 26, 30, Font(EFace::Caps, 32), Cream, 1.f); })]];
	}
	void NextPlace(FName Group) { TArray<FSunsetBlip> L = Board->Places.FilterByPredicate([Group](const FSunsetBlip& B) { return B.Group == Group; }); if (!L.Num()) return; if (Group != LastGroup) Turn = 0; LastGroup = Group; Board->GoTo(L[Turn++ % L.Num()].Pos, FMath::Max(Board->WantZoom, 2.8f)); Board->bKeys = true; Board->Pan = FVector2f::ZeroVector; }
	virtual bool HandleKey(const FKey& K, bool bRepeat) override
	{
		if (FVector2f D; Direction(K, D)) { if (!bRepeat) Held.Add(K); return true; } if (K == EKeys::Add || K == EKeys::Equals || K == EKeys::PageUp) { Board->Zooming = 1; Board->bZoomAt = false; return true; } if (K == EKeys::Subtract || K == EKeys::Hyphen || K == EKeys::PageDown) { Board->Zooming = -1; Board->bZoomAt = false; return true; }
		if (bRepeat) return true; if (K == EKeys::Tab) { if (!MoveChoice(0, 1)) return true; if (TSharedPtr<SSunsetItem> I = Chosen()) I->Use(); return true; }
		if (K == EKeys::Enter) { Board->Mark(Board->bKeys ? Board->Center : FVector2D(Board->Picked.Pos)); return true; } if (K == EKeys::X || K == EKeys::Delete) { if (HUD->HasWaypoint()) { HUD->ClearWaypoint(); HUD->UiSound("ui_back"); } return true; }
		if (K == EKeys::SpaceBar) { if (const ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get())) Board->GoTo(C->GetActorLocation()); return true; } if (K == EKeys::M) { GoBack(); return true; } if (K == EKeys::Escape || K == EKeys::BackSpace) { GoBack(); return true; } return true;
	}
	virtual void KeyUp(const FKey& K) override { Held.Remove(K); if (K == EKeys::Add || K == EKeys::Equals || K == EKeys::PageUp || K == EKeys::Subtract || K == EKeys::Hyphen || K == EKeys::PageDown) Board->Zooming = 0; }
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override { SSunsetScreen::Tick(G, Now, Dt); SetRenderTransform(TOptional<FSlateRenderTransform>()); FVector2f P = FVector2f::ZeroVector; for (const FKey& K : Held) { FVector2f D; if (Direction(K, D)) P += D; } Board->Pan = P.GetSafeNormal(); if (Board->bDrag) Board->Only = NAME_None; }
	static bool Direction(const FKey& K, FVector2f& D) { D = K == EKeys::W || K == EKeys::Up ? FVector2f(0, -1) : K == EKeys::S || K == EKeys::Down ? FVector2f(0, 1) : K == EKeys::A || K == EKeys::Left ? FVector2f(-1, 0) : K == EKeys::D || K == EKeys::Right ? FVector2f(1, 0) : FVector2f::ZeroVector; return !D.IsZero(); }
	TSharedPtr<SSunsetMapBoard> Board; TSet<FKey> Held; FName LastGroup; int32 Turn = 0;
};

// ==== missions

class SSunsetMissionsPage : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "missions"; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:-90|#chevron:90"), TEXT("Gez") }, { TEXT("Enter"), TEXT("Haritada işaretle") }, { TEXT("Esc"), TEXT("Geri") } }; }
	virtual void Build() override
	{
		const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); if (M) List = M->GetMissionList(); TSharedRef<SScrollBox> Box = ThinScroll(); int32 Row = 0, First = INDEX_NONE;
		for (const bool bStory : { true, false })
		{
			Box->AddSlot().Padding(20, bStory ? 0 : 22, 0, 8)[Words(bStory ? TEXT("HİKÂYE") : TEXT("YAN İŞLER"), EFace::Bold, Tiny, Gold)];
			for (int32 I = 0; I < List.Num(); ++I)
			{
				if (List[I].bStory != bStory) continue; const FSunsetMissionInfo& Q = List[I]; const bool bLock = Q.State == ESunsetMissionState::Locked; TSharedRef<SSunsetButton> B = Add(SSunsetButton::Make(SSunsetButton::Row, bLock ? TEXT("Kilitli görev") : Q.Title.ToString(), [this] { Go(); }, StateIcon(Q.State), { 540, 54 }), 0, Row++);
				B->IconColor = StateColor(Q.State); B->Note = Q.State == ESunsetMissionState::Active ? TEXT("Sürüyor") : bLock || Q.State == ESunsetMissionState::Done ? TEXT("") : Q.Giver.ToString(); B->NoteColor = Q.State == ESunsetMissionState::Active ? Coral : Dim; B->Scroll = Box; B->OnChosen = [this, I] { Shown = I; SinceShown = 0; }; Box->AddSlot()[B];
				if (Q.State == ESunsetMissionState::Active) First = Items.Num() - 1; else if (First == INDEX_NONE && Q.State == ESunsetMissionState::Available) First = Items.Num() - 1;
			}
		}
		int32 Done = 0, All = 0; for (const FSunsetMissionInfo& Q : List) if (Q.bStory) { ++All; Done += Q.State == ESunsetMissionState::Done; }
		ChildSlot.Padding(PageLeft, PageTop, PageLeft, 128)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Heading(TEXT("GÖREVLER"), All ? FString::Printf(TEXT("HİKÂYE  %d / %d"), Done, All) : TEXT("SANTA VELA"))]
			+ SVerticalBox::Slot().FillHeight(1).Padding(-20, 32, 0, 0)[SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(560)[Box]] + SHorizontalBox::Slot().AutoWidth().Padding(56, 0, 0, 0).VAlign(VAlign_Top)[SSunsetArt::Make({ 860, 700 }, [this](FSunsetDraw& D, float W, float H) { Detail(D, W, H); })]]];
		if (Items.IsValidIndex(First)) Choose(Items[First], false);
	}
	static FName StateIcon(ESunsetMissionState S) { return S == ESunsetMissionState::Locked ? "lock" : S == ESunsetMissionState::Done ? "check" : S == ESunsetMissionState::Active ? "play" : "mission"; }
	static FLinearColor StateColor(ESunsetMissionState S) { return S == ESunsetMissionState::Locked ? Off : S == ESunsetMissionState::Done ? Mint : S == ESunsetMissionState::Active ? Coral : Gold; }
	void Go()
	{
		if (!List.IsValidIndex(Shown)) return; const FSunsetMissionInfo& Q = List[Shown];
		if (Q.State == ESunsetMissionState::Active) { HUD->Open(SunsetScreens::Confirm(TEXT("Görev bırakılsın mı?"), Q.Title.ToString() + TEXT(" yarım kalır. İstediğin zaman baştan başlayabilirsin."), TEXT("Bırak"), TEXT("Devam et"), [H = HUD] { if (H.IsValid()) { if (USunsetMissions* M = USunsetMissions::Get(H.Get())) M->Abort(); H->CloseAll(); } }, nullptr, 0, true)); return; }
		if (Q.State == ESunsetMissionState::Locked || Q.Start.IsNearlyZero() || (Q.State == ESunsetMissionState::Done && !Q.bRepeatable)) { HUD->UiSound("ui_denied"); return; } HUD->SetWaypoint(Q.Start); HUD->Open(SunsetScreens::Map());
	}
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override { SSunsetScreen::Tick(G, Now, Dt); SinceShown += FMath::Min(Dt, 0.05f); }
	void Detail(FSunsetDraw& Base, float W, float H) const
	{
		if (!List.IsValidIndex(Shown)) { Base.Text(TEXT("Henüz görev yok."), 0, 40, Font(EFace::Text, Large), Dim); return; }
		const FSunsetMissionInfo& Q = List[Shown]; const bool bLock = Q.State == ESunsetMissionState::Locked; FSunsetDraw D(Base.Geo, Base.Out, Base.Layer, Base.Opacity); D.GlassBox(0, 0, W, H, PanelRadius, 0.5f, false); const float E = Ease(SinceShown / 0.25f); D.Opacity *= E; const float L = 44.f; float Y = 330.f;
		// a piece of the map around the start
		FSunsetMapView V; V.PxPerM = 3.1f; V.X = W / 2; V.Y = 142; V.Radius = 99999; V.Center = bLock ? FVector2D(-10000, -52000) : FVector2D(Q.Start); V.DrawRect(D, 1, 1, W - 2, 284, PanelRadius - 1);
		if (!bLock) { FSunsetBlip B; B.Icon = "mission"; B.Color = Q.bStory ? Coral : Gold; B.Size = 34; B.bRound = false; for (const FSunsetBlip& P : PlaceBlips(USunsetCity::Get(HUD.Get()))) { const FVector2f S = V.ToScreen(P.Pos); if (S.X > 20 && S.X < W - 20 && S.Y > 20 && S.Y < 264 && !P.Pos.Equals(Q.Start, 2500)) DrawBlip(D, P, S.X, S.Y, 1.f, 0.8f); } DrawBlip(D, B, V.X, V.Y); } else D.Icon("lock", W / 2, 142, 54, Off);
		D.Fade(1, 150, W - 2, 136, Alpha(Glass, 0.f), Alpha(Glass, 0.95f), true); D.Fade(L, 285, W - 2 * L, 2, Alpha(Coral, 0.9f), Alpha(Gold, 0.f));
		if (!bLock) { D.Text(Q.Giver.ToString(), L, Y, Font(EFace::Bold, Small, 20), Gold); const float X = L + Measure(Q.Giver.ToString(), Font(EFace::Bold, Small, 20)).X; D.Text(Q.bStory ? TEXT("  ·  Hikâye") : TEXT("  ·  Yan iş"), X, Y, Font(EFace::Text, Small), Dim); }
		Y += 44; D.Text(bLock ? TEXT("Kilitli görev") : Q.Title.ToString(), L - 2, Y, Font(EFace::Thin, 46), Cream); Y += 52;
		for (const FString& S : Wrap(bLock ? TEXT("Hikâyede ilerledikçe açılır. Önce açık görevleri tamamla.") : Q.Summary.ToString(), Font(EFace::Text, Body + 1), W - 2 * L)) { D.Text(S, L, Y, Font(EFace::Text, Body + 1), Soft); Y += 32; } if (bLock) { Base.Layer = D.Layer; return; }
		Y = H - 128; D.Box(L, Y - 40, W - 2 * L, 1, Hair); float X = L; auto Fact = [&](FName Icon, const FString& Name, const FString& Value, const FLinearColor& C) { D.Icon(Icon, X + 11, Y + 13, 24, C); D.Text(Name, X + 38, Y, Font(EFace::Text, Tiny), Dim); D.Text(Value, X + 38, Y + 26, Font(EFace::Medium, Large - 2), Cream); X += FMath::Max(190.f, Measure(Value, Font(EFace::Medium, Large - 2)).X + 80.f); };
		static const TCHAR* States[] = { TEXT("Kilitli"), TEXT("Seni bekliyor"), TEXT("Sürüyor"), TEXT("Tamamlandı") }; Fact(StateIcon(Q.State), TEXT("Durum"), States[int32(Q.State)], StateColor(Q.State)); if (Q.Reward > 0) Fact("money", TEXT("Ödül"), Money(Q.Reward), Mint); if (Q.BestSeconds > 0) Fact("clock", TEXT("En iyi süre"), Timer(Q.BestSeconds), Gold);
		const FString Do = Q.State == ESunsetMissionState::Active ? TEXT("Görevi bırak") : Q.State == ESunsetMissionState::Done && !Q.bRepeatable ? TEXT("") : TEXT("Haritada işaretle"); if (!Do.IsEmpty()) { const float Tw = Measure(Do, Font(EFace::Medium, Small)).X, Kw = FSunsetDraw::KeyWidth(TEXT("Enter"), 27); D.Key(TEXT("Enter"), W - L - Tw - Kw - 12, H - 34, 27, false); D.Text(Do, W - L, H - 34, Font(EFace::Medium, Small), Soft, 1.f); }
		Base.Layer = D.Layer;
	}
	TArray<FSunsetMissionInfo> List; int32 Shown = INDEX_NONE; float SinceShown = 0;
};

/** After a failure: try again from the last checkpoint, or go. */
class SSunsetFailPage : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "fail"; }
	virtual void GoBack() override { End(false); }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:180|#chevron"), TEXT("Seç") }, { TEXT("Enter"), TEXT("Onayla") } }; }
	void End(bool bRetry) { if (bDone) return; bDone = true; const TWeakObjectPtr<ASunsetHUD> H = HUD; H->CloseAll(); if (USunsetMissions* M = USunsetMissions::Get(H.Get())) { if (bRetry) M->Retry(); else M->GiveUp(); } }
	virtual void Build() override
	{
		const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); const FString Why = M ? M->GetFailReason().ToString() : FString(), Name = M ? M->GetActiveTitle().ToString() : FString();
		TSharedRef<SSunsetButton> A = Add(SSunsetButton::Make(SSunsetButton::Action, TEXT("Tekrar dene"), [this] { End(true); }), 0, 0), B = Add(SSunsetButton::Make(SSunsetButton::Action, TEXT("Görevi bırak"), [this] { End(false); }), 1, 0);
		ChildSlot.VAlign(VAlign_Center).HAlign(HAlign_Center)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[SSunsetArt::Make({ 1300, 300 }, [this, Why, Name](FSunsetDraw& D, float W, float H)
			{
				const float G = Ease(Age / 0.8f), L = 520 * G; D.Image("glow", W * 0.1f, -40, W * 0.8f, 330, Alpha(Red, 0.14f)); D.Text(Name, W / 2, 40, Font(EFace::Bold, Body, 60), Gold, 0.5f); D.Text(TEXT("GÖREV BAŞARISIZ"), W / 2 + 6, 116, Font(EFace::Thin, Display, 160), Cream, 0.5f); D.Fade(W / 2 - L, 176, L, 2, Alpha(Red, 0.f), Red); D.Fade(W / 2, 176, L, 2, Red, Alpha(Red, 0.f)); D.Text(Why, W / 2, 218, Font(EFace::Medium, Large), Soft, 0.5f);
			})] + SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[A] + SHorizontalBox::Slot().AutoWidth().Padding(22, 0, 0, 0)[B]]];
	}
	bool bDone = false;
};

// ==== shops

/** One line of a shop: name, price or state, a paint disc if it has one. */
class SSunsetGoods : public SSunsetItem
{
public:
	FSunsetShopItem Item;
	virtual void Draw(FSunsetDraw& D, float W, float H) const override
	{
		const float Y = H / 2; const bool bLock = Item.State == ESunsetItemState::Locked, bGot = Item.State == ESunsetItemState::Owned || Item.State == ESunsetItemState::Equipped; float X = 22.f + 6.f * Hot;
		Highlight(D, W, H, Hot, Press);
		if (Item.Swatch.A > 0.f) { D.Disc(X + 13, Y, 14.f, Alpha(Cream, 0.35f)); D.Disc(X + 13, Y, 12.5f, FLinearColor(Item.Swatch.R, Item.Swatch.G, Item.Swatch.B, bLock ? 0.4f : 1.f)); X += 44; } else if (bLock) { D.Icon("lock", X + 9, Y, 20, Off); X += 34; }
		D.Text(Item.Name.ToString(), X, Y, Font(EFace::Medium, Body), bLock ? Off : FMath::Lerp(Soft, Cream, Hot));
		if (bGot) { const FString S = Item.StateText.ToString(); const float Tw = D.Text(S, W - 20, Y, Font(EFace::Medium, Small), Mint, 1.f); if (Item.State == ESunsetItemState::Equipped) D.Icon("check", W - Tw - 38, Y, 18, Mint); }
		else if (!bLock) D.Text(Item.Price > 0 ? Money(Item.Price) : TEXT("Ücretsiz"), W - 20, Y, Font(EFace::Caps, 24, 10), Item.State == ESunsetItemState::TooExpensive ? Coral : FMath::Lerp(Soft, Cream, Hot), 1.f);
		D.Box(20, H - 1, W - 40, 1, Alpha(Hair, 0.5f));
	}
};

/** A round paint sample. */
class SSunsetSwatch : public SSunsetItem
{
public:
	FLinearColor Color; bool bPicked = false;
	virtual void Draw(FSunsetDraw& D, float W, float H) const override
	{
		const float R = 16.f + Hot * 2.f; if (bPicked || Hot > 0.01f) D.Arc(W / 2, H / 2, R + 4.5f, 2.2f, 0, 360, Alpha(bPicked ? Cream : Coral, bPicked ? 1.f : Hot), Alpha(bPicked ? Cream : Coral, bPicked ? 1.f : Hot), false); D.Disc(W / 2, H / 2, R, Alpha(Cream, 0.3f)); D.Disc(W / 2, H / 2, R - 1.2f, Color);
	}
};

class SSunsetShopPage : public SSunsetScreen
{
public:
	FName Kind, PoiId; FSunsetShopView View; FName Group, Preview; FString Said; FLinearColor SaidColor = Mint; float SaidAge = 99, Roll = 0; int32 PaintNo = 0; bool bStage = false;
	virtual FName Id() const override { return "shop"; }
	virtual ESunsetBack Behind() const override { return bStage && HUD.IsValid() && HUD->GetStage()->GetMode() != ASunsetStage::EMode::Off ? ESunsetBack::Stage : ESunsetBack::Blur; }
	virtual bool PausesGame() const override { return Kind != TEXT("clothes"); }
	virtual TArray<TPair<FString, FString>> Hints() const override
	{
		TArray<TPair<FString, FString>> H; if (View.Groups.Num() > 1) H.Add({ TEXT("Q|E"), TEXT("Bölüm") }); if (bStage) H.Add({ TEXT("Z|C"), TEXT("Döndür") }); if (View.Paints.Num()) H.Add({ TEXT("#chevron"), TEXT("Renkler") }); if (!(Selected.State == ESunsetItemState::Locked || (Kind == TEXT("dealer") && Selected.State == ESunsetItemState::Owned) || (Selected.State == ESunsetItemState::Equipped && Group != TEXT("accessories")))) H.Add({ TEXT("Enter"), ActionName() }); H.Add({ TEXT("Esc"), TEXT("Çık") }); return H;
	}
	virtual bool HandleKey(const FKey& K, bool bRepeat) override
	{
		if (K == EKeys::Z || K == EKeys::C) { if (ASunsetStage* S = HUD->GetStage()) S->Turn(K == EKeys::Z ? -22.f : 22.f); return true; }
		if (!bRepeat && (K == EKeys::Q || K == EKeys::E || K == EKeys::Tab) && View.Groups.Num() > 1) { const int32 I = View.Groups.IndexOfByPredicate([this](const FSunsetShopGroup& G) { return G.Id == Group; }), N = View.Groups.Num(); SwitchTo(View.Groups[(I + (K == EKeys::Q ? N - 1 : 1)) % N].Id); HUD->UiSound("ui_click"); return true; }
		return SSunsetScreen::HandleKey(K, bRepeat);
	}
	virtual void Build() override { if (USunsetAudio* A = USunsetAudio::Get(HUD.Get())) A->SetInside(Kind == TEXT("club") ? Kind : FName("shop")); Roll = float(USunsetProfile::Get(HUD.Get())->GetMoney()); if (!Read()) { ChildSlot.HAlign(HAlign_Center).VAlign(VAlign_Center)[Words(TEXT("Dükkân şu an kapalı."), EFace::Thin, Head, Cream)]; return; } Group = View.Groups.Num() ? View.Groups[0].Id : NAME_None; Fill(); }
	bool Read()
	{
		const USunsetShops* S = USunsetShops::Get(HUD.Get()); if (!S || !S->GetShop(Kind, PoiId, View)) return false; const ASunsetVehicle* Car = S->GetGarageCar(); bStage = Kind == TEXT("dealer") || Kind == TEXT("clothes") || (Kind == TEXT("garage") && (Car || View.Items.ContainsByPredicate([](const FSunsetShopItem& I) { return !I.Model.IsNone(); }))); return true;
	}
	void SwitchTo(FName NewGroup) { if (NewGroup == Group) return; Undress(); Group = NewGroup; Fill(); }
	void Fill(FName Keep = NAME_None)
	{
		Reset(); Current = nullptr; TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox); if (View.Groups.Num() > 1) for (const FSunsetShopGroup& G : View.Groups) { TSharedRef<SSunsetButton> B = SSunsetButton::Make(SSunsetButton::Tab, G.Name.ToString(), [this, Id = G.Id] { SwitchTo(Id); }, NAME_None, { 170, 50 }); B->bActive = G.Id == Group; B->Screen = SharedThis(this); Tabs->AddSlot().AutoWidth()[B]; }
		TSharedRef<SScrollBox> Box = ThinScroll(); int32 Row = 0; TSharedPtr<SSunsetItem> Start;
		for (const FSunsetShopItem& I : View.Items) { if (I.Group != Group && View.Groups.Num() > 0) continue; TSharedRef<SSunsetGoods> G = SNew(SSunsetGoods); G->Item = I; G->Size = FVector2f(300, 60); G->OnUse = [this] { Buy(); }; G->OnChosen = [this, W = TWeakPtr<SSunsetGoods>(G)] { if (TSharedPtr<SSunsetGoods> P = W.Pin()) { Selected = P->Item; Look(); } }; G->Scroll = Box; Add(G, 0, Row++); Box->AddSlot()[G]; if (I.Id == Keep) Start = G; }
		TSharedRef<SWrapBox> Colours = SNew(SWrapBox).PreferredSize(640); if (Kind == TEXT("dealer")) for (int32 I = 0; I < View.Paints.Num(); ++I) { TSharedRef<SSunsetSwatch> S = SNew(SSunsetSwatch); S->Color = View.Paints[I].Color; S->bPicked = I == PaintNo; S->Size = FVector2f(50, 50); S->OnUse = [this, I] { SetPaint(I); }; S->OnChosen = [this, I] { SetPaint(I); }; Swatches.Add(S); Colours->AddSlot()[Add(S, 1 + I, 0)]; }
		static const TMap<FName, FString> Signs = { { "dealer", TEXT("ARAÇ GALERİSİ") }, { "garage", TEXT("GARAJ") }, { "clothes", TEXT("KIYAFET") }, { "market", TEXT("MARKET") }, { "food", TEXT("YEME İÇME") }, { "club", TEXT("GECE KULÜBÜ") }, { "fuel", TEXT("BENZİNLİK") } }; const FString* Sign = Signs.Find(Kind);
		ChildSlot[SNew(SOverlay)
			+ SOverlay::Slot().HAlign(HAlign_Left)[SSunsetArt::Make({ PageLeft + 612, 100 }, [](FSunsetDraw& D, float W, float H) { D.Blur(0, 0, W, H, 18.f); D.Fade(0, 0, W, H, Alpha(Night, 0.84f), Alpha(Glass, 0.62f)); D.Box(W - 1, 0, 1, H, Hair); })]
			+ SOverlay::Slot().HAlign(HAlign_Left).Padding(PageLeft, PageTop, 0, 128)[SNew(SBox).WidthOverride(572)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Heading(View.Title.ToString(), Sign ? *Sign : FString())]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 18, 0, 20)[Words(View.Greeting.IsEmpty() ? FString() : TEXT("“") + View.Greeting.ToString() + TEXT("”"), EFace::Text, Body, Soft, 560)] + SVerticalBox::Slot().AutoHeight().Padding(-20, 0, 0, 12)[Tabs]
				+ SVerticalBox::Slot().FillHeight(1).Padding(-20, 0, 0, 0)[Box]]]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, Margin + 18, Margin + 20, 0)[SSunsetArt::Make({ 420, 110 }, [this](FSunsetDraw& D, float W, float H) { const float Tw = D.Text(Money(int64(Roll)), W, 24, Font(EFace::Caps, 44, 20), Cream, 1.f, 1.f); D.Icon("money", W - Tw - 32, 24, 30, Mint, 0, true); })]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0, 0, PageLeft, 128)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[SSunsetArt::Make({ 660, 420 }, [this](FSunsetDraw& D, float W, float H) { Detail(D, W, H); })] + SVerticalBox::Slot().AutoHeight().Padding(-9, 6, 0, 0)[Colours]]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, Margin, 0, 0)[SSunsetArt::Make({ 1100, 64 }, [this](FSunsetDraw& D, float W, float H) { const float A = Envelope(SaidAge, 4.2f, 0.25f, 0.5f); if (SaidAge > 4.2f || A < 0.01f) return; const FSlateFontInfo F = Font(EFace::Medium, Body); const float Tw = Measure(Said, F).X; D.Opacity *= A; D.Box(W / 2 - Tw / 2 - 34, 4, Tw + 68, 54, Alpha(Night, 0.9f), 27, Alpha(SaidColor, 0.6f)); D.Text(Said, W / 2, 31, F, Cream, 0.5f); })]];
		if (!Start) for (auto& I : Items) if (I->Nav.X == 0) { Start = I; break; } if (Start) Choose(Start, false);
	}
	FString ActionName() const { return Selected.State == ESunsetItemState::Owned && Kind == TEXT("clothes") ? TEXT("Giy") : Selected.State == ESunsetItemState::Equipped && Group == TEXT("accessories") ? TEXT("Çıkar") : Group == TEXT("fetch") ? TEXT("Getirt") : Group == TEXT("repair") ? TEXT("Onar") : Group == TEXT("paint") ? TEXT("Boya") : TEXT("Satın al"); }

	/** Shows the chosen thing: the car on the platform, the clothes on the player. */
	void Look()
	{
		SinceLook = 0; ASunsetStage* St = HUD->GetStage(); const USunsetShops* S = USunsetShops::Get(HUD.Get()); if (!bStage || !St || !S) return;
		if (Kind == TEXT("dealer")) St->ShowCar(Selected.Model, View.Paints.IsValidIndex(PaintNo) ? View.Paints[PaintNo].Color : FLinearColor::White);
		else if (Kind == TEXT("garage"))
		{
			const ASunsetVehicle* Car = S->GetGarageCar(); const bool bFetch = Group == TEXT("fetch"); const ASunsetVehicle* Own = bFetch ? S->GetOwnedCar(Selected.Model) : nullptr;
			if (bFetch) St->ShowCar(Selected.Model, Selected.Swatch, Own ? Own->GetHealth01() : 1.f); else if (Car) St->ShowCar(Car->GetSpec().Id, Group == TEXT("paint") && Selected.State != ESunsetItemState::Locked ? Selected.Swatch : Car->GetPaint(), Car->GetHealth01()); else St->Off();
		}
		else if (Kind == TEXT("clothes")) { St->ShowPlayer(); Undress(); if (ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get()); C && Selected.State != ESunsetItemState::Equipped) { C->SetOutfit(Selected.Id); Preview = Selected.Id; } }
	}
	/** Takes a tried piece off again: back to what the profile says. */
	void Undress()
	{
		if (Preview.IsNone()) return; ASunsetCharacter* C = ASunsetCharacter::Get(HUD.Get()); const USunsetProfile* P = USunsetProfile::Get(HUD.Get()); if (!C || !P || !P->Data) return;
		const FSunsetShopItem* I = View.Items.FindByPredicate([this](const FSunsetShopItem& X) { return X.Id == Preview; }); if (I && I->Group == TEXT("accessories")) C->SetOutfit(FName(*(Preview.ToString() + TEXT("_off")))); else if (const FSunsetShopItem* Worn = View.Items.FindByPredicate([](const FSunsetShopItem& X) { return X.Group == TEXT("outfits") && X.State == ESunsetItemState::Equipped; })) C->SetOutfit(Worn->Id); Preview = NAME_None;
	}
	virtual void OnClosed() override { if (USunsetAudio* A = USunsetAudio::Get(HUD.Get())) A->SetInside(NAME_None); Undress(); if (HUD.IsValid() && bStage) HUD->GetStage()->Off(); }
	void SetPaint(int32 I) { if (I == PaintNo) return; PaintNo = I; for (int32 K = 0; K < Swatches.Num(); ++K) if (TSharedPtr<SSunsetSwatch> S = Swatches[K].Pin()) S->bPicked = S->Nav.X == 1 + I; Look(); }

	void Buy()
	{
		if (Kind == TEXT("dealer") && Selected.State == ESunsetItemState::Available) { const FString Name = Selected.Name.ToString(); HUD->Open(SunsetScreens::Confirm(Name, FString::Printf(TEXT("%s, %s. Bu aracı satın almak istiyor musun?"), View.Paints.IsValidIndex(PaintNo) ? *View.Paints[PaintNo].Name.ToString() : TEXT(""), *Money(Selected.Price)), TEXT("Satın al"), TEXT("Vazgeç"), [W = TWeakPtr<SSunsetShopPage>(SharedThis(this))] { if (TSharedPtr<SSunsetShopPage> P = W.Pin()) P->Pay(); })); return; }
		Pay();
	}
	void Pay()
	{
		USunsetShops* S = USunsetShops::Get(HUD.Get()); if (!S) return; const FName Id = Selected.Id; const FSunsetBuyResult R = S->Buy(Kind, Id, View.Paints.IsValidIndex(PaintNo) ? View.Paints[PaintNo].Id : NAME_None); if (R.bOk) Preview = NAME_None;
		Said = R.Message.ToString(); SaidColor = R.bOk ? Mint : Coral; SaidAge = Said.IsEmpty() ? 99.f : 0.f; if (Read()) Fill(Id);
	}
	virtual void Tick(const FGeometry& G, const double Now, const float RawDt) override { SSunsetScreen::Tick(G, Now, RawDt); const float Dt = FMath::Min(RawDt, 0.05f); SaidAge += Dt; SinceLook += Dt; if (const USunsetProfile* P = USunsetProfile::Get(HUD.Get())) { const float M = P->GetMoney(); Roll = FMath::Abs(M - Roll) < 1.f ? M : FMath::FInterpTo(Roll, M, Dt, 7.f); } }

	void Detail(FSunsetDraw& D, float W, float H) const
	{
		if (Selected.Id.IsNone()) return; const float L = 36.f, R = W - 36.f, E = Ease(SinceLook / 0.4f); const TArray<FString> About = Wrap(Selected.Description.ToString(), Font(EFace::Text, Body), W - 72); const float Tall = 178.f + About.Num() * 30.f + (Selected.Bars.Num() ? 22.f + FMath::DivideAndRoundUp(Selected.Bars.Num(), 2) * 46.f : 0.f); float Y = H - Tall; D.GlassBox(0, Y, W, Tall, PanelRadius, 0.72f); D.Fade(L, Y, W - 72, 2, Alpha(Coral, 0.9f), Alpha(Gold, 0.f)); Y += 46;
		D.Text(Selected.Name.ToString(), L - 1, Y, Font(EFace::Thin, 38), Cream); Y += 42; for (const FString& S : About) { D.Text(S, L, Y, Font(EFace::Text, Body), Soft); Y += 30; } Y += 8;
		if (Selected.Bars.Num())
		{
			const float Bw = (W - 72 - 40) / 2; for (int32 I = 0; I < Selected.Bars.Num(); ++I) { const float X = L + (I % 2) * (Bw + 40), By = Y + (I / 2) * 46; D.Text(Selected.Bars[I].Key.ToString(), X, By + 6, Font(EFace::Text, Small), Soft); D.Box(X, By + 23, Bw, 4, Alpha(Cream, 0.16f), 2); D.Fade(X, By + 23, FMath::Max(4.f, Bw * FMath::Clamp(Selected.Bars[I].Value, 0.f, 1.f) * E), 4, Coral, Gold, false, 2); } Y += FMath::DivideAndRoundUp(Selected.Bars.Num(), 2) * 46 + 14;
		}
		Y = H - 44; D.Box(L, Y - 32, W - 72, 1, Hair); const bool bGot = Selected.State == ESunsetItemState::Owned || Selected.State == ESunsetItemState::Equipped;
		if (Selected.State != ESunsetItemState::Locked && !(bGot && Selected.Price > 0 && Kind == TEXT("dealer"))) D.Text(Selected.Price > 0 && !bGot ? Money(Selected.Price) : bGot ? Selected.StateText.ToString() : TEXT("Ücretsiz"), L, Y, Font(EFace::Caps, 34, 10), Selected.State == ESunsetItemState::TooExpensive ? Coral : Cream);
		else D.Text(Selected.StateText.ToString(), L, Y, Font(EFace::Medium, Body), bGot ? Mint : Gold);
		if (!bGot && Selected.State != ESunsetItemState::Locked) D.Text(Selected.StateText.ToString(), R, Y, Font(EFace::Medium, Body), Selected.State == ESunsetItemState::TooExpensive ? Coral : Mint, 1.f);
	}
	FSunsetShopItem Selected; float SinceLook = 0; TArray<TWeakPtr<SSunsetSwatch>> Swatches;
};

namespace SunsetScreens
{
	TSharedRef<SSunsetScreen> Missions() { return SNew(SSunsetMissionsPage); }
	TSharedRef<SSunsetScreen> Map() { return SNew(SSunsetMapPage); }
	TSharedRef<SSunsetScreen> Failed() { return SNew(SSunsetFailPage); }
	TSharedRef<SSunsetScreen> Shop(FName Kind, FName PoiId) { TSharedRef<SSunsetShopPage> S = SNew(SSunsetShopPage); S->Kind = Kind; S->PoiId = PoiId; return S; }
}
}
