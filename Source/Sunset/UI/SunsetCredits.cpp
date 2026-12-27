#include "UI/SunsetScreens.h"
#include "Sunset.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/SunsetHUD.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace SunsetUI
{

static TSharedPtr<FJsonObject> ReadData(const TCHAR* Name)
{
	FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / Name; if (!FFileHelper::LoadFileToString(Text, *Path)) return nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)) UE_LOG(LogSunset, Warning, TEXT("[ui] broken file: %s"), *Path); return Root;
}

/** Whether lines spoken by a computer voice are in this build: every voice except Benny's, who is a person. */
static bool HasComputerVoices()
{
	const TSharedPtr<FJsonObject> Root = ReadData(TEXT("voices.json")); const TSharedPtr<FJsonObject>* Lines = nullptr;
	if (Root && Root->TryGetObjectField(TEXT("lines"), Lines)) for (const auto& P : (*Lines)->Values) if (!FString(P.Key).StartsWith(TEXT("Benny|"))) return true; return false;
}

/** The credits. They begin to roll by themselves; the wheel and the keys take over. */
class SSunsetCredits : public SSunsetScreen
{
public:
	static constexpr float Left = 330.f, Right = 830.f, RollAfter = 2.2f, RollSpeed = 42.f, KeyStep = 120.f;
	virtual FName Id() const override { return "credits"; }
	virtual TArray<TPair<FString, FString>> Hints() const override { return { { TEXT("#chevron:-90|#chevron:90"), TEXT("Kaydır") }, { TEXT("Esc"), TEXT("Geri") } }; }

	virtual void Build() override
	{
		TSharedRef<SScrollBox> Box = ThinScroll(); Scroll = Box; const TSharedPtr<FJsonObject> Root = ReadData(TEXT("credits.json")); const TArray<TSharedPtr<FJsonValue>>* Sections = nullptr; const bool bVoices = HasComputerVoices();
		auto Put = [&Box](TSharedRef<SWidget> W, float Above) { Box->AddSlot().Padding(0, Above, 0, 0)[W]; };
		if (Root && Root->TryGetArrayField(TEXT("sections"), Sections)) for (const TSharedPtr<FJsonValue>& V : *Sections)
		{
			const TSharedPtr<FJsonObject> S = V->AsObject(); const TArray<TSharedPtr<FJsonValue>>* Lines = nullptr; FString Title; if (!S || !S->TryGetArrayField(TEXT("lines"), Lines)) continue;
			if (S->TryGetStringField(TEXT("title"), Title)) Put(SSunsetArt::Make({ Left + Right, 42 }, [Title](FSunsetDraw& D, float W, float H) { const float Tw = D.Text(Title, 0, 16, Font(EFace::Bold, Small, 60), Gold); D.Fade(Tw + 18, 15, FMath::Max(0.f, W - Tw - 18), 1.5f, Alpha(Gold, 0.45f), Alpha(Coral, 0.f)); }), 34);
			for (const TSharedPtr<FJsonValue>& L : *Lines)
			{
				const TSharedPtr<FJsonObject> O = L->AsObject(); FString Role, Name, Text, Needs; if (!O || O->TryGetStringField(TEXT("needs"), Needs) && Needs == TEXT("computer_voices") && !bVoices) continue;
				if (O->TryGetStringField(TEXT("text"), Text)) { Put(Words(Text, EFace::Text, Body, Soft, Left + Right), 10); continue; }
				O->TryGetStringField(TEXT("role"), Role); O->TryGetStringField(TEXT("name"), Name);
				Put(SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(Left)[Words(Role, EFace::Text, Body, Dim, Left - 24)]] + SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(Right)[Words(Name, EFace::Medium, Body, Cream, Right)]], 10);
			}
		}
		else Put(Words(TEXT("Project Sunset  ·  Pronalt"), EFace::Medium, Body, Cream), 20);
		Box->AddSlot()[Gap(120)];
		ChildSlot.HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(PageLeft, PageTop, 0, PageBottom)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Heading(TEXT("EMEĞİ GEÇENLER"))]
			+ SVerticalBox::Slot().FillHeight(1.f).Padding(0, 14, 0, 0)[SNew(SBox).WidthOverride(Left + Right + 30)[Box]]];
	}
	virtual bool HandleKey(const FKey& Key, bool bRepeat) override
	{
		const float Step = Key == EKeys::Up || Key == EKeys::W ? -KeyStep : Key == EKeys::Down || Key == EKeys::S ? KeyStep : Key == EKeys::PageUp ? -520.f : Key == EKeys::PageDown || Key == EKeys::SpaceBar ? 520.f : 0.f;
		if (Step == 0.f || !Scroll) return SSunsetScreen::HandleKey(Key, bRepeat);
		Goal = FMath::Clamp((Goal < 0.f ? Scroll->GetScrollOffset() : Goal) + Step, 0.f, Scroll->GetScrollOffsetOfEnd()); bRolls = false; return true;
	}
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override
	{
		SSunsetScreen::Tick(Geo, Now, Dt); if (!Scroll) return; const float End = Scroll->GetScrollOffsetOfEnd(), At = Scroll->GetScrollOffset(), T = FMath::Min(Dt, 0.05f);
		if (bRolls && FMath::Abs(At - Rolled) > 3.f) bRolls = false;		// the wheel or the bar moved it
		if (bRolls) { if (Age > RollAfter && At < End) { Rolled = FMath::Min(Rolled + RollSpeed * T, End); Scroll->SetScrollOffset(Rolled); } }
		else if (Goal >= 0.f) { const float Next = FMath::FInterpTo(At, Goal, T, Quick); Scroll->SetScrollOffset(FMath::Abs(Next - Goal) < 0.5f ? Goal : Next); if (FMath::Abs(Next - Goal) < 0.5f) Goal = -1.f; }
	}
	TSharedPtr<SScrollBox> Scroll; bool bRolls = true; float Rolled = 0.f, Goal = -1.f;
};

namespace SunsetScreens
{
	TSharedRef<SSunsetScreen> Credits() { return SNew(SSunsetCredits); }
	float CreditsOffset(const TSharedRef<SSunsetScreen>& Page) { return StaticCastSharedRef<SSunsetCredits>(Page)->Scroll->GetScrollOffset(); }
}
}
