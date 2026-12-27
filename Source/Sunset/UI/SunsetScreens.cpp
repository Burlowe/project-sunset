#include "UI/SunsetScreens.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetGame.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Missions/SunsetMissions.h"
#include "Missions/SunsetShops.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "QA/SunsetTest.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetUISettings.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "World/SunsetSky.h"

namespace SunsetUI
{

static FString PlayTime(float Seconds) { const int32 M = int32(Seconds / 60.f); return M < 60 ? FString::Printf(TEXT("%d dk"), M) : FString::Printf(TEXT("%d sa %d dk"), M / 60, M % 60); }

/** The logo: sun and sail, the word, the name of the town. */
static void DrawLogo(FSunsetDraw& D, float X, float Y, float Scale, bool bTown)
{
	D.Image("glow", X - 90 * Scale, Y - 84 * Scale, 330 * Scale, 330 * Scale, Alpha(Coral, 0.34f)); D.Image("logo_mark", X, Y, 152 * Scale, 152 * Scale, Coral);
	const float Wx = X + 184 * Scale, Ww = 494 * Scale; D.Image("logo_project", Wx - 3 * Scale, Y + 9 * Scale, 252 * Scale, 27 * Scale, Cream); D.Image("logo_sunset", Wx - 6 * Scale, Y + 47 * Scale, Ww, Ww * 246.f / 1263.f, Cream);
	if (bTown) { const FSlateFontInfo F = Font(EFace::Medium, 21 * Scale, 560); const float Tw = D.Text(TEXT("SANTA VELA"), Wx, Y + 170 * Scale, F, Gold, 0, 0.6f); D.Fade(Wx + Tw + 4 * Scale, Y + 169 * Scale, FMath::Max(0.f, Ww - Tw - 12 * Scale), 2.f, Alpha(Gold, 0.8f), Alpha(Coral, 0.f)); }
}

// ---- question

class SSunsetConfirm : public SSunsetScreen
{
public:
	FString Title, Text, Yes, No; TFunction<void()> OnYes, OnNo; float Seconds = 0.f; bool bDanger = false, bAnswered = false;
	virtual FName Id() const override { return "confirm"; }
	virtual bool IsDialog() const override { return true; }
	virtual bool PausesGame() const override { return false; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:180|#chevron"), TEXT("Seç") }, { TEXT("Enter"), TEXT("Onayla") }, { TEXT("Esc"), No } }; }
	virtual void Build() override
	{
		TSharedRef<SSunsetButton> A = Add(SSunsetButton::Make(SSunsetButton::Action, Yes, [this] { Answer(true); }), 0, 0), B = Add(SSunsetButton::Make(SSunsetButton::Action, No, [this] { Answer(false); }), 1, 0); A->bDanger = bDanger;
		ChildSlot[SNew(SOverlay) + SOverlay::Slot()[SSunsetArt::Make({ 10, 10 }, [this](FSunsetDraw& D, float W, float H) { D.Box(-400, -400, W + 800, H + 800, Alpha(Night, 0.62f)); })]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SOverlay) + SOverlay::Slot()[SSunsetArt::Make({ 10, 10 }, [this](FSunsetDraw& D, float W, float H) { D.GlassBox(0, 0, W, H, 18.f, 0.86f); D.Fade(40, 0, W - 80, 2, Alpha(Coral, 0.9f), Alpha(Gold, 0.f)); if (Seconds > 0) D.Fade(0, H - 3, W * FMath::Clamp(1.f - Age / Seconds, 0.f, 1.f), 3, Coral, Gold); })]
				+ SOverlay::Slot().Padding(52, 44)[SNew(SBox).WidthOverride(640)[SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[Words(Title, EFace::Thin, 38, Cream, 640)] + SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 36)[Words(Text, EFace::Text, Body, Soft, 640)]
					+ SVerticalBox::Slot().AutoHeight()[SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[A] + SHorizontalBox::Slot().AutoWidth().Padding(20, 0, 0, 0)[B]]]]]];
		Choose(bDanger || Seconds > 0 ? B : A, false);
	}
	void Answer(bool b) { if (bAnswered) return; bAnswered = true; TFunction<void()> F = b ? OnYes : OnNo; if (HUD.IsValid()) HUD->Back(); if (F) F(); }
	virtual void GoBack() override { if (HUD.IsValid()) HUD->UiSound("ui_back"); Answer(false); }
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override { SSunsetScreen::Tick(Geo, Now, Dt); if (Seconds > 0 && Age > Seconds) Answer(false); }
};

// ---- main menu

class SSunsetMain : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "main"; }
	virtual ESunsetBack Behind() const override { return ESunsetBack::City; }
	virtual bool PausesGame() const override { return false; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:-90|#chevron:90"), TEXT("Gez") }, { TEXT("Enter"), TEXT("Seç") } }; }
	virtual void GoBack() override { Quit(); }
	void Quit() { HUD->Open(SunsetScreens::Confirm(TEXT("Oyundan çıkılsın mı?"), TEXT("Santa Vela seni bekliyor olacak."), TEXT("Çık"), TEXT("Kal"), [H = HUD] { if (H.IsValid()) UKismetSystemLibrary::QuitGame(H.Get(), H->PlayerOwner, EQuitPreference::Quit, false); })); }
	virtual void Build() override
	{
		TSharedRef<SVerticalBox> List = SNew(SVerticalBox); int32 Row = 0; const USunsetProfile* P = USunsetProfile::Get(HUD.Get()); const bool bSave = P && P->HasSave();
		auto Line = [&](const TCHAR* Label, TFunction<void()> Use) { TSharedRef<SSunsetButton> B = Add(SSunsetButton::Make(SSunsetButton::Big, Label, MoveTemp(Use), NAME_None, { 620, 60 }), 0, Row++); List->AddSlot().AutoHeight().Padding(0, 2)[B]; return B; };
		if (bSave)
		{
			TSharedRef<SSunsetButton> B = Line(TEXT("Devam Et"), [this] { HUD->StartGame(true); });
			if (const USunsetSave* S = Cast<USunsetSave>(UGameplayStatics::LoadGameFromSlot(P->Slot, 0))) { const USunsetCity* City = USunsetCity::Get(HUD.Get()); const FSunsetDistrict* Dis = City && S->bHasLocation ? City->DistrictAt(S->Location) : nullptr; B->Note = FString::Printf(TEXT("%s%s  ·  %s"), Dis ? *(Dis->Name.ToString() + TEXT("  ·  ")) : TEXT(""), *Clock(S->Hour), *Money(S->Money)); }
		}
		Line(TEXT("Yeni Oyun"), [this, bSave] { auto Go = [H = HUD] { if (H.IsValid()) H->StartGame(false); }; if (!bSave) Go(); else HUD->Open(SunsetScreens::Confirm(TEXT("Yeni oyuna başlansın mı?"), TEXT("Kayıtlı ilerlemen, ilk kayıtta yenisiyle değişecek: para, araçlar ve görevler baştan başlar."), TEXT("Yeni Oyun"), TEXT("Vazgeç"), Go, nullptr, 0, true)); });
		Line(TEXT("Ayarlar"), [this] { HUD->Open(SunsetScreens::Settings()); }); Line(TEXT("Kontroller"), [this] { HUD->Open(SunsetScreens::Controls()); });
		Line(TEXT("Emeği Geçenler"), [this] { HUD->Open(SunsetScreens::Credits()); }); Line(TEXT("Çıkış"), [this] { Quit(); });
		ChildSlot[SNew(SOverlay) + SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(PageLeft - 6, 108, 0, 0)[SSunsetArt::Make({ 760, 230 }, [](FSunsetDraw& D, float W, float H) { DrawLogo(D, 0, 0, 1.f, true); })]
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(PageLeft - 22, 0, 0, 150)[List]
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(PageLeft, 0, 0, Margin - 12)[Words(TEXT("Sürüm 0.1"), EFace::Text, Tiny, Dim)]];
	}
};

// ---- pause

class SSunsetPause : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "pause"; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:-90|#chevron:90"), TEXT("Gez") }, { TEXT("Enter"), TEXT("Seç") }, { TEXT("Esc"), TEXT("Oyuna dön") } }; }
	virtual void GoBack() override { HUD->UiSound("ui_back"); HUD->CloseAll(); }
	virtual void Build() override
	{
		TSharedRef<SVerticalBox> List = SNew(SVerticalBox); int32 Row = 0;
		auto Line = [&](const TCHAR* Label, TFunction<void()> Use) { TSharedRef<SSunsetButton> B = Add(SSunsetButton::Make(SSunsetButton::Big, Label, MoveTemp(Use), NAME_None, { 520, 58 }), 0, Row++); List->AddSlot().AutoHeight().Padding(0, 1)[B]; return B; };
		Line(TEXT("Devam"), [this] { HUD->CloseAll(); }); Line(TEXT("Harita"), [this] { HUD->Open(SunsetScreens::Map()); }); Line(TEXT("Görevler"), [this] { HUD->Open(SunsetScreens::Missions()); });
		SaveLine = Line(TEXT("Kaydet"), [this] { Save(); }); Line(TEXT("Ayarlar"), [this] { HUD->Open(SunsetScreens::Settings()); }); Line(TEXT("Kontroller"), [this] { HUD->Open(SunsetScreens::Controls()); }); Line(TEXT("Emeği Geçenler"), [this] { HUD->Open(SunsetScreens::Credits()); });
		Line(TEXT("Ana Menü"), [this] { HUD->Open(SunsetScreens::Confirm(TEXT("Ana menüye dönülsün mü?"), TEXT("Son kayıttan sonraki ilerlemen kaybolur."), TEXT("Ana Menü"), TEXT("Vazgeç"), [H = HUD] { if (H.IsValid()) H->LeaveToMainMenu(); })); });
		Line(TEXT("Çıkış"), [this] { HUD->Open(SunsetScreens::Confirm(TEXT("Oyundan çıkılsın mı?"), TEXT("Son kayıttan sonraki ilerlemen kaybolur."), TEXT("Çık"), TEXT("Vazgeç"), [H = HUD] { if (H.IsValid()) UKismetSystemLibrary::QuitGame(H.Get(), H->PlayerOwner, EQuitPreference::Quit, false); })); });
		if (const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); M && !M->GetActive().IsNone()) { SaveLine.Pin()->bOn = false; SaveLine.Pin()->Note = TEXT("Görev sürerken kaydedilemez"); SaveLine.Pin()->NoteColor = Soft; }
		ChildSlot[SNew(SOverlay)
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(PageLeft, PageTop, 0, 0)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Heading(TEXT("DURAKLATILDI"), TEXT("SANTA VELA"))] + SVerticalBox::Slot().AutoHeight().Padding(-22, 56, 0, 0)[List]]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(0, 0, PageLeft, 0)[SSunsetArt::Make({ 620, 640 }, [this](FSunsetDraw& D, float W, float H) { Card(D, W, H); })]];
	}
	void Save() { USunsetProfile* P = USunsetProfile::Get(HUD.Get()); if (USunsetShops* Shops = USunsetShops::Get(HUD.Get())) Shops->StoreCars(); const bool bOk = P && P->Save(); if (TSharedPtr<SSunsetButton> B = SaveLine.Pin()) { B->Note = bOk ? TEXT("Kaydedildi") : TEXT("Kaydedilemedi"); B->NoteColor = bOk ? Mint : Red; } HUD->UiSound(bOk ? "ui_save" : "ui_denied"); }
	/** The player's story so far. The glass is as high as its content. */
	void Card(FSunsetDraw& D, float W, float H)
	{
		const USunsetProfile* P = USunsetProfile::Get(HUD.Get()); if (!P || !P->Data) return; const USunsetMissions* M = USunsetMissions::Get(HUD.Get()); const USunsetSky* Sky = USunsetSky::Get(HUD.Get()); const float L = 40.f, R = W - 40.f;
		const TArray<FString> Goal = M && !M->GetObjectiveText().IsEmpty() ? Wrap(M->GetObjectiveText().ToString(), Font(EFace::Medium, Body), W - 80) : TArray<FString>();
		static const TPair<const TCHAR*, const TCHAR*> Known[] = { { TEXT("distance_driven"), TEXT("Direksiyonda") }, { TEXT("distance_walked"), TEXT("Yaya") }, { TEXT("races_won"), TEXT("Kazanılan yarış") }, { TEXT("taxi_fares"), TEXT("Taksi müşterisi") }, { TEXT("parcels"), TEXT("Teslim edilen paket") }, { TEXT("busted"), TEXT("Yakalanma") }, { TEXT("hospital"), TEXT("Hastane ziyareti") }, { TEXT("spent"), TEXT("Harcanan para") } };
		TArray<TPair<FString, FString>> Rows = { { TEXT("Oyun süresi"), PlayTime(P->Data->PlaySeconds) }, { TEXT("Garajdaki araç"), FString::FromInt(P->Data->Vehicles.Num()) } };
		for (const auto& K : Known) if (const float* V = P->Data->Stats.Find(FName(K.Key)); V && *V >= 1.f && Rows.Num() < 8) { const FString Key = K.Key; Rows.Add({ K.Value, Key.StartsWith(TEXT("distance")) ? FString::Printf(TEXT("%.1f km"), *V / 1000.f).Replace(TEXT("."), TEXT(",")) : Key == TEXT("spent") ? Money(int64(*V)) : FString::FromInt(int32(*V)) }); }
		if (!Asked && M) { Asked = true; for (const FSunsetMissionInfo& I : M->GetMissionList()) if (I.bStory) { ++Story; Done += I.State == ESunsetMissionState::Done; } }

		const float Tall = 268.f + (Goal.Num() ? 78.f + Goal.Num() * 29.f : 0.f) + Rows.Num() * 38.f; float Y = FMath::Max(0.f, (H - Tall) / 2); D.GlassBox(0, Y, W, Tall, PanelRadius, 0.5f, false); D.Fade(36, Y, W - 72, 2, Alpha(Coral, 0.9f), Alpha(Gold, 0.f)); Y += 58.f;
		D.Icon("money", L + 14, Y + 2, 28, Mint); D.Text(Money(P->GetMoney()), L + 44, Y, Font(EFace::Caps, 46, 20), Cream); if (Sky) { const float Tw = D.Text(Clock(Sky->GetHour()), R, Y, Font(EFace::Medium, Large), Cream, 1.f); D.Icon("clock", R - Tw - 20, Y, 21, Gold); } Y += 52.f;
		D.Icon("waypoint", L + 14, Y, 22, Coral); D.Text(HUD->StreetName.IsEmpty() ? HUD->DistrictName : HUD->DistrictName + TEXT(", ") + HUD->StreetName, L + 44, Y, Font(EFace::Text, Body), Soft); Y += 44.f; D.Box(L, Y, W - 80, 1, Hair); Y += 34.f;
		if (Goal.Num()) { D.Text(TEXT("ŞİMDİKİ HEDEF"), L, Y, Font(EFace::Bold, Tiny, 60), Gold); Y += 32.f; for (const FString& T : Goal) { D.Text(T, L, Y, Font(EFace::Medium, Body), Cream); Y += 29.f; } Y += 12.f; D.Box(L, Y, W - 80, 1, Hair); Y += 34.f; }
		const float Part = Story ? float(Done) / Story : 0.f; D.Text(TEXT("Hikâye"), L, Y, Font(EFace::Text, Body), Dim); D.Text(FString::Printf(TEXT("%d / %d"), Done, Story), R, Y, Font(EFace::Medium, Body), Cream, 1.f); Y += 24.f; D.Box(L, Y, W - 80, 4, Alpha(Cream, 0.16f), 2); if (Part > 0) D.Fade(L, Y, (W - 80) * Part * Ease(Age / 0.7f), 4, Coral, Gold, false, 2); Y += 34.f;
		for (const auto& Row : Rows) { D.Text(Row.Key, L, Y, Font(EFace::Text, Body), Dim); D.Text(Row.Value, R, Y, Font(EFace::Medium, Body), Cream, 1.f); Y += 38.f; }
	}
	bool Asked = false; int32 Story = 0, Done = 0;
	TWeakPtr<SSunsetButton> SaveLine;
};

// ---- settings

class SSunsetSettingsPage : public SSunsetScreen
{
public:
	int32 Tab = 0;
	virtual FName Id() const override { return "settings"; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("Q|E"), TEXT("Sayfa") }, { TEXT("#chevron:180|#chevron"), TEXT("Değiştir") }, { TEXT("Esc"), TEXT("Geri") } }; }
	virtual bool HandleKey(const FKey& Key, bool bRepeat) override { if (!bRepeat && (Key == EKeys::Q || Key == EKeys::E || Key == EKeys::Tab)) { Show((Tab + (Key == EKeys::Q ? 3 : 1)) % 4); HUD->UiSound("ui_click"); return true; } return SSunsetScreen::HandleKey(Key, bRepeat); }
	virtual void Build() override { Show(Tab); }

	void Show(int32 NewTab)
	{
		Tab = NewTab; Reset(); Current = nullptr; TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox); static const TCHAR* Names[] = { TEXT("Görüntü"), TEXT("Ses"), TEXT("Kontrol"), TEXT("Oyun") };
		for (int32 I = 0; I < 4; ++I) { TSharedRef<SSunsetButton> B = SSunsetButton::Make(SSunsetButton::Tab, Names[I], [this, I] { if (I != Tab) Show(I); }); B->bActive = I == Tab; B->Screen = SharedThis(this); Tabs->AddSlot().AutoWidth()[B]; }
		Page = SNew(SVerticalBox); RowNo = 0; if (Tab == 0) Picture_(); else if (Tab == 1) Sound(); else if (Tab == 2) Control(); else Game();
		ChildSlot.HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(PageLeft, PageTop, 0, 0)[SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Heading(TEXT("AYARLAR"))] + SVerticalBox::Slot().AutoHeight().Padding(-20, 26, 0, 22)[Tabs]
			+ SVerticalBox::Slot().AutoHeight()[SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[GlassPanel(Page.ToSharedRef(), FMargin(20, 16), 0.5f)]
				+ SHorizontalBox::Slot().AutoWidth().Padding(48, 20, 0, 0)[SSunsetArt::Make({ 420, 150 }, [this](FSunsetDraw& D, float W, float H) { if (TSharedPtr<SSunsetItem> I = Chosen(); I && !I->Help.IsEmpty()) { D.Fade(0, 0, 54, 3, Coral, Gold, false, 1.5f); float Y = 32.f; for (const FString& L : Wrap(I->Help, Font(EFace::Text, Body), W)) { D.Text(L, 0, Y, Font(EFace::Text, Body), Soft, 0, 0.5f); Y += 31.f; } } })]]];
		for (auto& I : Items) if (I->bOn) { Choose(I, false); break; }
	}
	template<class T> void Put(TSharedRef<T> Item) { Page->AddSlot().AutoHeight()[Add(Item, 0, RowNo++)]; }

	void Picture_()
	{
		UGameUserSettings* U = GEngine->GetGameUserSettings(); USunsetSettings* S = USunsetSettings::Get(); if (!U) return; const bool bTest = USunsetTestRunner::IsTestRun();
		static const EWindowMode::Type Modes[] = { EWindowMode::Fullscreen, EWindowMode::WindowedFullscreen, EWindowMode::Windowed }; const int32 Mode = U->GetFullscreenMode() == EWindowMode::Fullscreen ? 0 : U->GetFullscreenMode() == EWindowMode::WindowedFullscreen ? 1 : 2;
		TArray<FIntPoint> Sizes; UKismetSystemLibrary::GetSupportedFullscreenResolutions(Sizes); if (Mode == 2) { TArray<FIntPoint> Win; UKismetSystemLibrary::GetConvenientWindowedResolutions(Win); for (const FIntPoint& W : Win) Sizes.AddUnique(W); }
		Sizes.RemoveAll([](const FIntPoint& P) { return P.X < 1280 || P.Y < 720; }); const FIntPoint Now = U->GetScreenResolution(); if (Now.X > 0) Sizes.AddUnique(Now); Sizes.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X == B.X ? A.Y < B.Y : A.X < B.X; }); TArray<FString> Names; for (const FIntPoint& P : Sizes) Names.Add(FString::Printf(TEXT("%d × %d"), P.X, P.Y));
		Put(SSunsetChoice::Make(TEXT("Pencere modu"), { TEXT("Tam ekran"), TEXT("Kenarlıksız"), TEXT("Pencere") }, Mode, [this, U](int32 I) { Video(U->GetScreenResolution(), Modes[I]); }, TEXT("Kenarlıksız pencere, başka programlara geçişi hızlandırır. Tam ekran en akıcı görüntüyü verir.")));
		TSharedRef<SSunsetChoice> Res = SSunsetChoice::Make(TEXT("Çözünürlük"), Names, Sizes.IndexOfByKey(Now), [this, U, Sizes](int32 I) { Video(Sizes[I], U->GetFullscreenMode()); }, TEXT("Görüntünün piksel sayısı. Yüksek değerler daha keskin görünür ama ekran kartını daha çok yorar.")); Res->bOn = Mode != 1 || bTest; if (Mode == 1) Res->Help = TEXT("Kenarlıksız modda masaüstünün çözünürlüğü kullanılır."); Res->bWrap = false; Put(Res);
		Put(SSunsetChoice::Make(TEXT("Grafik kalitesi"), { TEXT("Düşük"), TEXT("Orta"), TEXT("Yüksek"), TEXT("Çok yüksek") }, S->Quality, [S](int32 I) { S->Quality = I; S->Apply(); USunsetUISettings::Get()->Apply(); }, TEXT("Gölge, ışık, yansıma ve ayrıntı seviyesinin tümünü birden ayarlar. Oyun takılıyorsa bir kademe düşür.")));
		Put(SSunsetChoice::Make(TEXT("Dikey eşitleme"), { TEXT("Kapalı"), TEXT("Açık") }, U->IsVSyncEnabled(), [U](int32 I) { U->SetVSyncEnabled(I == 1); U->ApplyNonResolutionSettings(); U->SaveSettings(); }, TEXT("Görüntüdeki yatay yırtılmayı önler. Kapalıyken tepkiler biraz daha hızlıdır.")));
		static const float Limits[] = { 30, 60, 90, 120, 144, 0 }; int32 L = 5; for (int32 I = 0; I < 5; ++I) if (FMath::IsNearlyEqual(U->GetFrameRateLimit(), Limits[I], 1.f)) L = I;
		Put(SSunsetChoice::Make(TEXT("Kare sınırı"), { TEXT("30"), TEXT("60"), TEXT("90"), TEXT("120"), TEXT("144"), TEXT("Sınırsız") }, L, [U](int32 I) { U->SetFrameRateLimit(Limits[I]); U->ApplyNonResolutionSettings(); U->SaveSettings(); }, TEXT("Saniyede en çok kaç kare çizileceği. Bir sınır koymak bilgisayarı daha sessiz ve serin tutar.")));
		Put(SSunsetSlider::Make(TEXT("Görüş alanı"), 65, 110, 1, S->FieldOfView, [](float V) { return FString::Printf(TEXT("%d°"), int32(V)); }, [S](float V, bool bFinal) { S->FieldOfView = V; if (bFinal) S->Apply(); else S->OnChanged().Broadcast(); }, TEXT("Kameranın ne kadar geniş gördüğü. Büyük değerler çevreyi daha çok gösterir, küçük değerler sinema gibi durur.")));
		Put(SSunsetChoice::Make(TEXT("Hareket bulanıklığı"), { TEXT("Kapalı"), TEXT("Az"), TEXT("Normal") }, USunsetUISettings::Get()->MotionBlur, [](int32 I) { USunsetUISettings::Get()->MotionBlur = I; USunsetUISettings::Get()->Save(); }, TEXT("Hızlı giderken ve kamera dönerken görüntüyü yumuşatır.")));
	}
	void Video(FIntPoint Size, EWindowMode::Type Mode)
	{
		UGameUserSettings* U = GEngine->GetGameUserSettings(); const FIntPoint OldSize = U->GetScreenResolution(); const EWindowMode::Type OldMode = U->GetFullscreenMode(); if (Mode == EWindowMode::WindowedFullscreen) Size = U->GetDesktopResolution();
		auto Apply = [U](FIntPoint P, EWindowMode::Type M) { U->SetScreenResolution(P); U->SetFullscreenMode(M); if (!FParse::Param(FCommandLine::Get(), TEXT("RenderOffScreen")) && FApp::CanEverRender()) U->ApplyResolutionSettings(false); };
		Apply(Size, Mode);
		HUD->Open(SunsetScreens::Confirm(TEXT("Bu görüntü kalsın mı?"), TEXT("Yanıt vermezsen birkaç saniye içinde eski ayara dönülür."), TEXT("Kalsın"), TEXT("Geri al"),
			[this, U] { U->ConfirmVideoMode(); U->SaveSettings(); Show(Tab); }, [this, Apply, OldSize, OldMode] { Apply(OldSize, OldMode); Show(Tab); }, 15.f));
	}
	void Sound()
	{
		USunsetSettings* S = USunsetSettings::Get(); auto Percent = [](float V) { return FString::Printf(TEXT("%%%d"), FMath::RoundToInt(V * 100)); };
		auto Vol = [&](const TCHAR* Name, float USunsetSettings::* M, const TCHAR* Help) { Put(SSunsetSlider::Make(Name, 0, 1, 0.05f, S->*M, Percent, [S, M](float V, bool bFinal) { S->*M = V; if (bFinal) S->Apply(); else S->OnChanged().Broadcast(); }, Help)); };
		Vol(TEXT("Ana ses"), &USunsetSettings::MasterVolume, TEXT("Bütün seslerin genel seviyesi.")); Vol(TEXT("Müzik"), &USunsetSettings::MusicVolume, TEXT("Radyo, kulüp ve menü müziği.")); Vol(TEXT("Efektler"), &USunsetSettings::EffectsVolume, TEXT("Motorlar, çarpışmalar, adımlar ve siren.")); Vol(TEXT("Çevre"), &USunsetSettings::AmbienceVolume, TEXT("Okyanus, rüzgâr, martılar ve kalabalığın uğultusu."));
		Put(SSunsetChoice::Make(TEXT("Araç radyosu"), { TEXT("Kapalı"), TEXT("Açık") }, S->bRadioOn, [S](int32 I) { S->bRadioOn = I == 1; S->Apply(); }, TEXT("Araca binince radyo kendiliğinden çalsın.")));
	}
	void Control()
	{
		USunsetSettings* S = USunsetSettings::Get();
		Put(SSunsetSlider::Make(TEXT("Fare hassasiyeti"), 0.2f, 3.f, 0.05f, S->MouseSensitivity, [](float V) { return FString::Printf(TEXT("%.2f"), V).Replace(TEXT("."), TEXT(",")); }, [S](float V, bool bFinal) { S->MouseSensitivity = V; if (bFinal) S->Apply(); else S->OnChanged().Broadcast(); }, TEXT("Fareyi oynattığında kameranın ne kadar döneceği.")));
		Put(SSunsetChoice::Make(TEXT("Dikey ekseni ters çevir"), { TEXT("Kapalı"), TEXT("Açık") }, S->bInvertY, [S](int32 I) { S->bInvertY = I == 1; S->Apply(); }, TEXT("Fareyi ileri itince kamera aşağı bakar.")));
		Put(SSunsetButton::Make(SSunsetButton::Row, TEXT("Tuşları göster"), [this] { HUD->Open(SunsetScreens::Controls()); }, "keyboard", { 960, 58 }));
	}
	void Game()
	{
		USunsetSettings* S = USunsetSettings::Get(); USunsetUISettings* U = USunsetUISettings::Get();
		Put(SSunsetChoice::Make(TEXT("Altyazılar"), { TEXT("Kapalı"), TEXT("Açık") }, S->bSubtitles, [S](int32 I) { S->bSubtitles = I == 1; S->Apply(); }, TEXT("Konuşmaları ekranın altında yazıyla gösterir.")));
		Put(SSunsetChoice::Make(TEXT("Altyazı boyutu"), { TEXT("Küçük"), TEXT("Orta"), TEXT("Büyük") }, U->SubtitleSize, [U](int32 I) { U->SubtitleSize = I; U->Save(); }, TEXT("Altyazıların harf büyüklüğü.")));
		Put(SSunsetChoice::Make(TEXT("Mini harita"), { TEXT("Kuzey yukarıda"), TEXT("Kamerayla döner") }, U->bMapTurns, [U](int32 I) { U->bMapTurns = I == 1; U->Save(); }, TEXT("Mini haritanın yönü. Dönen haritada yukarısı hep baktığın yöndür.")));
		Put(SSunsetSlider::Make(TEXT("Gösterge boyutu"), 80, 120, 5, U->HudScale, [](float V) { return FString::Printf(TEXT("%%%d"), int32(V)); }, [U](float V, bool bFinal) { U->HudScale = int32(V); if (bFinal) U->Save(); }, TEXT("Oyun içindeki yazıların, haritanın ve hız göstergesinin büyüklüğü.")));
	}
	TSharedPtr<SVerticalBox> Page; int32 RowNo = 0;
};

// ---- controls

class SSunsetControls : public SSunsetScreen
{
public:
	virtual FName Id() const override { return "controls"; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("Esc"), TEXT("Geri") } }; }
	virtual void Build() override
	{
		if (const ASunsetPlayerController* PC = Cast<ASunsetPlayerController>(HUD->PlayerOwner)) for (const auto& R : PC->GetControlList()) List.Add({ R.Key.ToString(), R.Value.ToString() });
		if (!List.Num()) List = { { TEXT("Yürü"), TEXT("W A S D") }, { TEXT("Etrafa bak"), TEXT("Fare") }, { TEXT("Koş"), TEXT("Shift") }, { TEXT("Zıpla / tırman"), TEXT("Boşluk") }, { TEXT("Eğil"), TEXT("C") }, { TEXT("Kullan / araca bin"), TEXT("E") }, { TEXT("Vur"), TEXT("Sol tık") }, { TEXT("El freni"), TEXT("Boşluk") }, { TEXT("Korna"), TEXT("H") }, { TEXT("Harita"), TEXT("M") }, { TEXT("Duraklat"), TEXT("Esc") } };
		const int32 Columns = List.Num() > 11 ? 2 : 1; Per = FMath::DivideAndRoundUp(List.Num(), Columns);
		ChildSlot.HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(PageLeft, PageTop, 0, 0)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Heading(TEXT("KONTROLLER"))]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 36, 0, 0)[SSunsetArt::Make(FVector2f(Columns * 760.f - 40.f, Per * 56.f + 34.f), [this](FSunsetDraw& D, float W, float H)
			{
				for (int32 C = 0; C * Per < List.Num(); ++C)
				{
					const float X = C * 760.f, Wide = 720.f; const int32 N = FMath::Min(Per, List.Num() - C * Per); D.GlassBox(X, 0, Wide, Per * 56.f + 28.f, PanelRadius, 0.5f, false);
					for (int32 I = 0; I < N; ++I) { const auto& R = List[C * Per + I]; const float Y = 42.f + I * 56.f; D.Text(R.Key, X + 30, Y, Font(EFace::Text, Body), Soft); DrawKeys(D, R.Value, X + Wide - 28, Y); if (I + 1 < N) D.Box(X + 30, Y + 28, Wide - 60, 1, Alpha(Hair, 0.6f)); }
				}
			})]];
	}
	/** "Shift + W / Ok tuşları" as key caps, from the right end to the left. "(basılı tut)" becomes a small note. */
	static void DrawKeys(FSunsetDraw& D, const FString& Text, float Right, float Y)
	{
		TArray<FString> Parts; FString S = Text.Replace(TEXT(" veya "), TEXT(" / ")), Key, NoteText; if (S.EndsWith(TEXT(")")) && S.Split(TEXT(" ("), &Key, &NoteText)) { S = Key; Right -= D.Text(NoteText.LeftChop(1), Right, Y, Font(EFace::Text, Small - 1), Dim, 1.f) + 12.f; }
		for (const TCHAR* Sep : { TEXT(" + "), TEXT(" / "), TEXT(", ") }) S = S.Replace(Sep, *FString::Printf(TEXT("\n%s\n"), *FString(Sep).TrimStartAndEnd())); S.ParseIntoArrayLines(Parts, true);
		for (int32 I = Parts.Num() - 1; I >= 0; --I)
		{
			const FString P = Parts[I].TrimStartAndEnd(); if (P == TEXT("+") || P == TEXT("/") || P == TEXT(",")) { Right -= D.Text(P, Right - 3, Y, Font(EFace::Text, Small), Dim, 1.f) + 12.f; continue; }
			TArray<FString> Keys; P.ParseIntoArray(Keys, TEXT(" ")); bool bLetters = Keys.Num() > 1; for (const FString& K : Keys) bLetters &= K.Len() == 1; if (!bLetters) Keys = { P };	// W A S D: one cap each
			for (int32 K = Keys.Num() - 1; K >= 0; --K) { const float Wide = FSunsetDraw::KeyWidth(Keys[K], 32.f); D.Key(Keys[K], Right - Wide, Y - 1, 32.f, false); Right -= Wide + 6.f; }
		}
	}
	TArray<TPair<FString, FString>> List; int32 Per = 11;
};

namespace SunsetScreens
{
	TSharedRef<SSunsetScreen> Main() { return SNew(SSunsetMain); }
	TSharedRef<SSunsetScreen> Pause() { return SNew(SSunsetPause); }
	TSharedRef<SSunsetScreen> Settings(int32 Tab) { TSharedRef<SSunsetSettingsPage> S = SNew(SSunsetSettingsPage); S->Tab = Tab; return S; }
	TSharedRef<SSunsetScreen> Controls() { return SNew(SSunsetControls); }
	TSharedRef<SSunsetScreen> Confirm(const FString& Title, const FString& Text, const FString& Yes, const FString& No, TFunction<void()> OnYes, TFunction<void()> OnNo, float Seconds, bool bDanger)
	{
		TSharedRef<SSunsetConfirm> S = SNew(SSunsetConfirm); S->Title = Title; S->Text = Text; S->Yes = Yes; S->No = No; S->OnYes = MoveTemp(OnYes); S->OnNo = MoveTemp(OnNo); S->Seconds = Seconds; S->bDanger = bDanger; return S;
	}
}
}
