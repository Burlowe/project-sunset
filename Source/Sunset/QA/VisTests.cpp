#include "QA/VisTests.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetProfile.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissionData.h"
#include "Missions/SunsetMissions.h"
#include "Player/SunsetCharacter.h"
#include "Player/SunsetPlayerController.h"
#include "UI/SunsetHUD.h"
#include "UI/SunsetStage.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"
#include "World/SunsetSkyRig.h"

void USunsetTest_Vis::Photo(const FString& Name) { Do([this, Name] { Shot(Name); }); Wait(0.15f); }
void USunsetTest_Vis::Sky(float Hour, bool bRain, float Wet)
{
	Do([this, Hour, bRain, Wet] { USunsetSky* S = USunsetSky::Get(this); S->bAutoWeather = false; S->bPaused = true; S->SetHour(Hour); S->SetWeather(bRain ? ESunsetWeather::Rain : ESunsetWeather::Clear, 0.1f); S->SetWetness(Wet); });
}
void USunsetTest_Vis::View(float Yaw, float Pitch) { Do([this, Yaw, Pitch] { if (AController* C = Me()->GetController()) C->SetControlRotation(FRotator(Pitch, Yaw, 0)); }); }
void USunsetTest_Vis::Stand(double North, double East, float Yaw, float Pitch, float Settle)
{
	Do([this, North, East, Yaw] { if (Me()->IsDriving()) Me()->ExitVehicle(true); USunsetWanted::Get(this)->Clear(); FVector P(North * 100., East * 100., 500.); FHitResult H; FCollisionQueryParams Q(NAME_None, false, Me()); if (GetWorld()->LineTraceSingleByChannel(H, P, P - FVector(0, 0, 2500), ECC_Visibility, Q)) P = H.ImpactPoint; Go(P, Yaw); });
	View(Yaw, Pitch); Wait(Settle); View(Yaw, Pitch); Wait(0.3f);
}

void USunsetTest_Vis::Stage(int32 N, int32 Only)
{
	// three ways by turns: as it was (the paused renderer), with a live history, with a live history and the guard
	static const float Hours[] = { 18.3f, 18.8f, 17.6f, 19.1f, 13.f, 22.f }; static const TCHAR* Ways[] = { TEXT("old"), TEXT("live"), TEXT("guard") };
	for (int32 I = 0; I < N; ++I)
	{
		const int32 W = Only >= 0 ? Only : I % 3; const float H = Hours[(Only >= 0 ? I : I / 3) % 6];
		Do([this, H] { USunsetSky* S = USunsetSky::Get(this); S->bAutoWeather = false; S->bPaused = true; S->SetHour(H); S->SetWeather(ESunsetWeather::Clear, 0.1f); S->SetWetness(0.f); const FTransform T = USunsetCity::Get(this)->FindPoi("dealer")->Transform; Go(T.TransformPosition(FVector(500, 0, 0)), float(T.Rotator().Yaw)); }); Wait(I ? 0.9f : 5.f);
		Do([this, W] { ASunsetStage::bLiveView = W > 0; ASunsetStage::bGuard = W > 1; HUD()->OpenShop("dealer", "dealer"); }); Wait(1.3f);
		Do([this, I, W, H] { Shot(FString::Printf(TEXT("stage_n%02d_%s_%d"), I, Ways[W], FMath::RoundToInt(H * 10.f))); }); Wait(0.2f); Do([this] { HUD()->CloseAll(); }); Wait(0.35f);
	}
	Do([] { ASunsetStage::bLiveView = ASunsetStage::bGuard = true; });
}

void USunsetTest_Vis::Sea()
{
	for (const float H : { 18.3f, 18.9f, 19.25f })
	{
		const FString T = FString::Printf(TEXT("sea_%d_"), FMath::RoundToInt(H * 100.f)); Sky(H, false, 0.f); float Sun = 0.f; { const FVector D = USunsetSky::SunDirAt(H); Sun = float(D.Rotation().Yaw); }
		Stand(-3.5, -275, Sun, -4.f, H == 18.3f ? 5.f : 2.5f); Photo(T + TEXT("pier")); Stand(-10.9, -338, Sun, -10.f, 2.f); Photo(T + TEXT("pier_end"));
		Stand(40, -262, Sun, -6.f, 2.f); Photo(T + TEXT("beach"));
		Do([this, Sun] { Go(FVector(3000, -31500, -60), Sun); }); View(Sun, -8.f); Wait(2.6f); View(Sun, -8.f); Wait(0.3f); Photo(T + TEXT("swim"));
	}
}

void USunsetTest_Vis::Rooms(float Hour)
{
	struct FRoom { const TCHAR* Id; float Deep; }; static const FRoom List[] = { { TEXT("diner"), 420.f }, { TEXT("garage"), 700.f }, { TEXT("clothes"), 600.f }, { TEXT("police"), 1150.f }, { TEXT("market"), 900.f }, { TEXT("club"), 1100.f }, { TEXT("dealer"), 700.f } };
	Sky(Hour, false, 0.f); bool bFirst = true;
	for (const FRoom& R : List)
	{
		const FString N = R.Id, T = FString::Printf(TEXT("room%d_%s_"), FMath::RoundToInt(Hour), R.Id); const float Deep = R.Deep; const auto Here = [this, N](double X, double Y) { return USunsetCity::Get(this)->FindPoi(*N)->Transform.TransformPosition(FVector(X, Y, 0)); };
		const auto Face = [this, N](float Turn, float Pitch) { Do([this, N, Turn, Pitch] { if (AController* C = Me()->GetController()) C->SetControlRotation(FRotator(Pitch, float(USunsetCity::Get(this)->FindPoi(*N)->Transform.Rotator().Yaw) + Turn, 0)); }); };
		Do([this, Here, N] { if (Me()->IsDead()) Me()->Revive(); USunsetWanted::Get(this)->Clear(); Go(Here(-330, 0), float(USunsetCity::Get(this)->FindPoi(*N)->Transform.Rotator().Yaw)); }); Face(0.f, -2.f); Wait(bFirst ? 5.f : 2.4f); bFirst = false; Photo(T + TEXT("1_door"));
		WalkThere(T + TEXT("in"), [Here] { return Here(230, 0); }, 5.f, 80.f, false, false, false); Photo(T + TEXT("2_entering"));
		WalkThere(T + TEXT("deep"), [Here, Deep] { return Here(Deep, 0); }, 4.f, 90.f, false, false, false); Do([this] { HandsOff(); Keys(FVector2D::ZeroVector); }); Face(0.f, -3.f); Wait(1.8f); Photo(T + TEXT("3_inside"));
		Face(180.f, -2.f); Wait(1.6f); Photo(T + TEXT("4_back"));
		Do([this, Here, N] { Go(Here(-260, 0), float(USunsetCity::Get(this)->FindPoi(*N)->Transform.Rotator().Yaw) + 180.f); }); Face(180.f, -2.f); Wait(0.35f); Photo(T + TEXT("5_out"));
	}
}

void USunsetTest_Vis::Road()
{
	struct FSky { const TCHAR* Name; float Hour; bool bRain; float Wet; }; static const FSky Skies[] = { { TEXT("rain223"), 22.3f, true, 1.f }, { TEXT("dusk207"), 20.7f, false, 0.f }, { TEXT("dusk207rain"), 20.7f, true, 1.f } };
	// 18.6: away from the sun, over the bay and along the streets
	Sky(18.6f, false, 0.f); Stand(-60, -190.5, 90.f, 4.f, 6.f); Photo(TEXT("road_186_east")); Stand(39, 276, 90.f, 6.f, 3.f); Photo(TEXT("road_186_marina")); Stand(20, -230, 60.f, 4.f, 3.f); Photo(TEXT("road_186_beach")); Stand(-60, -190.5, 0.f, 4.f, 2.5f); Photo(TEXT("road_186_north"));
	for (const FSky& S : Skies)
	{
		const FString T = FString(TEXT("road_")) + S.Name; Sky(S.Hour, S.bRain, S.Wet); Stand(-60, -190.5, 0.f, 0.f, 4.f); Photo(T + TEXT("_foot")); Stand(-60, -190.5, 180.f, 0.f, 2.f); Photo(T + TEXT("_foot2"));
		Do([this] { float D = 0; const USunsetCity* C = USunsetCity::Get(this); const int32 L = C->NearestLane(Me()->GetActorLocation(), D); FVector Dir; const FVector P = C->Lanes[L].At(D, &Dir); USunsetTraffic::Get(this)->ClearArea(P, 900.f); if (Car) Car->Destroy(); Car = ASunsetVehicle::Spawn(GetWorld(), "meridian", FTransform(Dir.Rotation(), P + FVector(0, 0, 10))); if (Car) { Car->bPlayerOwned = Car->bKeep = true; const FVector Out = Car->GetActorTransform().TransformPosition(FVector(40, -330, 0)); Go(Out, float((P - Out).Rotation().Yaw)); } }); Wait(0.8f);
		Do([this] { Press("enter"); }); Human(8.f, TEXT("in"), [this](float, float) { return Me()->IsDriving(); }, false); Do([this] { SteerTo(USunsetCity::Get(this)->FindPoi("condo_azure")->Transform.GetLocation(), 60.f); });
		for (int32 I = 0; I < 3; ++I) { Human(6.f, TEXT("drives"), [this](float T2, float Dt) { Drive(Dt); return T2 > 4.f; }, false); Photo(FString::Printf(TEXT("%s_drive%d"), *T, I)); }
		Do([this] { HandsOff(); Keys(FVector2D::ZeroVector); Me()->ExitVehicle(true); if (Car) Car->Destroy(); Car = nullptr; }); Wait(0.3f);
	}
}

void USunsetTest_Vis::Jump()
{
	// a mission by day that begins at night: what the player sees in the first seconds
	Sky(17.f, false, 0.f); Do([this] { USunsetProfile* P = USunsetProfile::Get(this); for (const FName N : { FName("eve_donus"), FName("dort_paket"), FName("taksimetre"), FName("kirmizi_iz"), FName("gun_batimi_kupasi") }) P->Data->CompletedMissions.AddUnique(N); }); Stand(-60, -190.5, 0.f, 0.f, 5.f);
	Do([this] { USunsetMissions* M = USunsetMissions::Get(this); if (!M->GetActive().IsNone()) M->GiveUp(); Check(M->StartMission("golge"), TEXT("the night mission begins")); }); float Was = 0.f;
	for (const float At_ : { 0.4f, 0.9f, 1.4f, 1.9f, 2.3f, 2.7f, 3.2f, 4.5f }) { Wait(At_ - Was - 0.15f); Was = At_; Photo(FString::Printf(TEXT("jump_%02d"), FMath::RoundToInt(At_ * 10.f))); }
	View(180.f, 0.f); for (int32 I = 0; I < 3; ++I) { Wait(0.8f); Photo(FString::Printf(TEXT("jump_turned%d"), I)); }
	Do([this] { USunsetMissions* M = USunsetMissions::Get(this); if (!M->GetActive().IsNone()) M->GiveUp(); HUD()->CloseAll(); }); Wait(0.5f);
}

void USunsetTest_Vis::Clothes()
{
	for (const float H : { 13.f, 18.3f, 21.f })
	{
		Sky(H, false, 0.f); Do([this] { const FTransform T = USunsetCity::Get(this)->FindPoi("clothes")->Transform; Go(T.TransformPosition(FVector(-30, 0, 0)), float(T.Rotator().Yaw)); }); Wait(4.f);
		Do([this] { HUD()->OpenShop("clothes", "clothes"); }); Wait(1.6f); Photo(FString::Printf(TEXT("clothes_%d"), FMath::RoundToInt(H * 10.f))); Do([this] { HUD()->CloseAll(); }); Wait(0.4f);
	}
	// the sea and its ground by day
	Sky(13.f, false, 0.f); Stand(40, -262, -90.f, -14.f, 5.f); Photo(TEXT("noon_beach")); Do([this] { Go(FVector(3000, -30500, -60), -90.f); }); View(-90.f, -16.f); Wait(2.6f); Photo(TEXT("noon_swim")); Stand(20, 268, 90.f, -14.f, 3.f); Photo(TEXT("noon_bay"));
	// the market from inside; the bot of Rooms does not find its door
	for (const float H : { 13.f, 21.f })
	{
		Sky(H, false, 0.f); const auto In = [this](double X, double Y, float Turn) { Do([this, X, Y, Turn] { const FTransform T = USunsetCity::Get(this)->FindPoi("market")->Transform; const float Yaw = float(T.Rotator().Yaw) + Turn; Go(T.TransformPosition(FVector(X, Y, 10)), Yaw); if (AController* C = Me()->GetController()) C->SetControlRotation(FRotator(-3, Yaw, 0)); }); Wait(3.f); };
		In(1500, 300, 0.f); Photo(FString::Printf(TEXT("market%d_in"), FMath::RoundToInt(H))); In(1700, -300, 180.f); Photo(FString::Printf(TEXT("market%d_back"), FMath::RoundToInt(H)));
	}
}

void USunsetTest_Vis::Haze()
{
	// field 18 of FSkyTune: how much ozone the air of the evening holds; it takes green out of long ways through the air
	struct FLook { const TCHAR* Name; const TCHAR* Lines; }; static const FLook Looks[] = { { TEXT("a_now"), TEXT("set 18 0.55") }, { TEXT("b_oz12"), TEXT("set 18 1.2") }, { TEXT("c_oz20"), TEXT("set 18 2.0") }, { TEXT("d_oz30"), TEXT("set 18 3.0") } };
	for (const float H : { 18.6f, 19.1f }) for (const FLook& L : Looks)
	{
		const FString T = FString::Printf(TEXT("haze_%d_%s_"), FMath::RoundToInt(H * 10.f), L.Name), Text = L.Lines; Sky(H, false, 0.f); Do([Text] { const FString F = FPaths::ProjectSavedDir() / TEXT("vis_look.txt"); FFileHelper::SaveStringToFile(Text, *F); ASunsetSkyRig::TryLook(F); });
		Stand(39, 276, 90.f, 6.f, 2.6f); Photo(T + TEXT("bay")); Stand(20, -230, -85.f, 4.f, 2.2f); Photo(T + TEXT("sun"));
	}
	Do([] { const FString F = FPaths::ProjectSavedDir() / TEXT("vis_look.txt"); FFileHelper::SaveStringToFile(FString(TEXT("set 18 1.6")), *F); });
}

void USunsetTest_Vis::Ruiz()
{
	for (const float H : { 16.5f, 18.7f })
	{
		Sky(H, false, 0.f); const int32 K = FMath::RoundToInt(H * 10.f);
		Do([this] { USunsetWanted::Get(this)->Clear(); const FTransform T = USunsetCity::Get(this)->FindPoi("marina")->Transform; Go(T.TransformPosition(FVector(80, -330, 0)), float(T.Rotator().Yaw)); }); Wait(3.f);
		Do([this] { USunsetProfile* P = USunsetProfile::Get(this); for (const FName N : { FName("eve_donus"), FName("dort_paket"), FName("taksimetre") }) P->Data->CompletedMissions.AddUnique(N); USunsetMissions* M = USunsetMissions::Get(this); if (!M->GetActive().IsNone()) M->GiveUp(); Check(M->StartMission("sisedeki_mesajlar"), TEXT("the talk with the captain begins")); });
		for (int32 I = 0; I < 5; ++I) { Wait(1.1f); Do([this, I, K] { const FSunsetLine* L = USunsetMissions::Get(this)->CurrentLine(); Note(FString::Printf(TEXT("ruiz%d_line%d"), K, I), L ? L->Who.ToString() + TEXT(": ") + L->Text.ToString() : TEXT("none")); }); Photo(FString::Printf(TEXT("ruiz%d_%d"), K, I)); Do([this] { USunsetMissions::Get(this)->SkipLine(); }); }
		Wait(0.8f); Do([this] { USunsetMissions* M = USunsetMissions::Get(this); if (!M->GetActive().IsNone()) M->GiveUp(); HUD()->CloseAll(); }); Wait(0.5f);
	}
}

void USunsetTest_Vis::Story()
{
	FString Set = TEXT("stage"); FParse::Value(FCommandLine::Get(), TEXT("VisSet="), Set); int32 N = 24, Only = -1; FParse::Value(FCommandLine::Get(), TEXT("VisN="), N); FParse::Value(FCommandLine::Get(), TEXT("VisWay="), Only);
	StartFromMenu(); DropMission(); TArray<FString> Parts; Set.ParseIntoArray(Parts, TEXT("+"));
	for (const FString& S : Parts) { if (S == TEXT("stage")) Stage(N, Only); else if (S == TEXT("sea")) Sea(); else if (S == TEXT("jump")) { Jump(); Clothes(); } else if (S == TEXT("rooms13")) Rooms(13.f); else if (S == TEXT("rooms21")) Rooms(21.f); else if (S == TEXT("road")) Road(); else if (S == TEXT("ruiz")) Ruiz(); else if (S == TEXT("haze")) Haze(); }
}
