#include "QA/TourTests.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetTraffic.h"
#include "Algo/Find.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/SunsetCharacter.h"
#include "UI/SunsetHUD.h"
#include "UObject/UObjectIterator.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

void USunsetTest_Tour::Begin()
{
	float Hour = 18.6f; FParse::Value(FCommandLine::Get(), TEXT("TourHour="), Hour); FString Set = TEXT("tam"); FParse::Value(FCommandLine::Get(), TEXT("TourSet="), Set);
	if (USunsetSky* Sky = USunsetSky::Get(this)) { Sky->SetHour(Hour); Sky->bPaused = true; }
	if (ASunsetHUD* Hud = ASunsetHUD::Get(this)) Hud->bCinematic = true;
	auto Add = [this](const TCHAR* N, double X, double Y, double Z, double TX, double TY, double TZ, float Fov = 75.f) { Views.Add({ N, FVector(X, Y, Z) * 100, FVector(TX, TY, TZ) * 100, Fov }); };
	Add(TEXT("01_sahil_yolu"), -60, -190.5, 1.7, 60, -193, 4); Add(TEXT("02_calle_luna"), -127, -168, 1.7, -127, -100, 3); Add(TEXT("03_merkez_kavsak"), -22, 28, 1.8, 40, 70, 14); Add(TEXT("04_mahalle"), -200, 160, 1.7, -130, 168, 2.5); Add(TEXT("05_havadan"), -330, -330, 130, 0, -40, 5, 70);
	if (Set != TEXT("kisa"))
	{
		Add(TEXT("06_gun_batimi_okyanus"), 20, -196, 2.2, 10, -330, 3); Add(TEXT("07_kumsal"), 70, -238, 1.6, -40, -205, 6); Add(TEXT("08_iskele"), -5, -300, 3, -5, -190, 8); Add(TEXT("09_neon"), 45, -186, 1.7, 80, -165, 5); Add(TEXT("10_garaj"), -205, 38, 1.7, -190, 66, 2.5);
		Add(TEXT("11_park"), 150, -30, 1.7, 186, -4, 3); Add(TEXT("12_marina"), 10, 268, 1.8, 40, 300, 2); Add(TEXT("13_benzinlik"), -160, 40, 1.7, -146, 70, 3); Add(TEXT("14_cati_manzara"), 60, 60, 92, 0, -260, 0, 80);
	}
	Camera = GetWorld()->SpawnActor<ACameraActor>(); Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Camera);
}

void USunsetTest_Tour::Step(float DeltaTime, float Time)
{
	if (Index >= 0) { FrameSum += DeltaTime; ++Frames; }
	if (Time < Next) return;
	if (Index >= 0 && !bShot) { Note(Views[Index].Name + TEXT("_ms"), FrameSum / FMath::Max(1, Frames) * 1000.0); Note(Views[Index].Name + TEXT("_people_cars"), FString::Printf(TEXT("%d, %d"), USunsetCrowd::Get(this)->NumPeople(), USunsetTraffic::Get(this)->NumMoving())); Shot(Views[Index].Name); bShot = true; Next = Time + 0.7f; return; }
	if (++Index >= Views.Num())
	{
		Note(TEXT("moving cars"), double(USunsetTraffic::Get(this)->NumMoving())); Note(TEXT("people"), double(USunsetCrowd::Get(this)->NumPeople())); Check(true, TEXT("all views taken")); Finish(); return;
	}
	const FView& V = Views[Index]; Camera->SetActorLocationAndRotation(V.From, (V.To - V.From).Rotation()); Camera->GetCameraComponent()->SetFieldOfView(V.Fov);
	if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) { C->PlaceAt(FVector(V.From.X, V.From.Y, 50.0) - (V.To - V.From).GetSafeNormal2D() * 400.0, (V.To - V.From).Rotation().Yaw); if (APlayerController* PC = Cast<APlayerController>(C->GetController())) PC->SetViewTarget(Camera); }
	bShot = false; FrameSum = 0; Frames = 0; Next = Time + (Index == 0 ? 14.f : 6.f);
}

void USunsetTest_Names::Begin()
{
	if (USunsetSky* Sky = USunsetSky::Get(this)) { Sky->SetHour(17.2f); Sky->bPaused = true; } if (ASunsetHUD* Hud = ASunsetHUD::Get(this)) Hud->bCinematic = true;
	Camera = GetWorld()->SpawnActor<ACameraActor>(); Camera->GetCameraComponent()->bConstrainAspectRatio = false; if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(Camera);
	const USunsetCity* City = USunsetCity::Get(this); const FSunsetLane* Lane = City ? City->Lanes.FindByPredicate([](const FSunsetLane& L) { return !L.bJunction && L.Length > 7000; }) : nullptr; Check(Lane != nullptr, TEXT("a long lane for the cars"));
	int32 N = 0; if (Lane) for (const FName Id : { FName("ridgeback"), FName("drover"), FName("hauler"), FName("police") })
	{
		FVector Dir; const FVector P = Lane->At(1200.f + 1500.f * N++, &Dir); const float Yaw = float(Dir.Rotation().Yaw); ASunsetVehicle* V = ASunsetVehicle::Spawn(GetWorld(), Id, FTransform(FRotator(0, Yaw, 0), P + FVector(0, 0, 4))); Check(V != nullptr, Id.ToString() + TEXT(" stands on the street")); if (!V) continue;
		TArray<UStaticMeshComponent*> Own; V->GetComponents(Own); Check(Own.ContainsByPredicate([Id](const UStaticMeshComponent* C) { return C->GetStaticMesh() && C->GetStaticMesh()->GetName().StartsWith(TEXT("SM_") + Id.ToString()); }), Id.ToString() + TEXT(" has its own body, not the one of another car"));
		const FTransform T(FRotator(0, Yaw, 0), P); Views.Add({ Id.ToString() + TEXT("_on"), T.TransformPosition(FVector(560, 130, 150)), T.TransformPosition(FVector(100, 0, 95)), 50.f }); Views.Add({ Id.ToString() + TEXT("_arka"), T.TransformPosition(FVector(-560, -130, 150)), T.TransformPosition(FVector(-100, 0, 95)), 50.f });
	}
	TSet<FString> Seen; for (TObjectIterator<UStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->GetStaticMesh())
	{
		static const TCHAR* Ids[] = { TEXT("clinic"), TEXT("clothes_store"), TEXT("dealer_halcyon"), TEXT("diner_pelican"), TEXT("garage_lola"), TEXT("gas_station"), TEXT("market_super"), TEXT("police_hq"), TEXT("shop_row_a"), TEXT("shop_row_b"), TEXT("warehouse") };
		const FString Mesh = It->GetStaticMesh()->GetName(); const TCHAR* const* Id = Algo::FindByPredicate(Ids, [&Mesh](const TCHAR* I) { return Mesh == FString(TEXT("SM_")) + I; }); if (!Id || Seen.Contains(Mesh)) continue; Seen.Add(Mesh);
		FTransform T = It->GetComponentTransform(); if (const UInstancedStaticMeshComponent* I = Cast<UInstancedStaticMeshComponent>(*It); I && I->GetInstanceCount()) I->GetInstanceTransform(0, T, true);
		const FBox B = It->GetStaticMesh()->GetBoundingBox(); Views.Add({ *Id, T.TransformPosition(FVector(B.Max.X + 1500, B.GetCenter().Y - 500, 260)), T.TransformPosition(FVector(B.Max.X, B.GetCenter().Y, 480)), 85.f });
	}
	Check(Seen.Num() == 11, FString::Printf(TEXT("%d of 11 service buildings stand in the town"), Seen.Num()));
}

void USunsetTest_Names::Step(float DeltaTime, float Time)
{
	if (Time < Next) return; if (Index >= 0 && !bShot) { Shot(Views[Index].Name); bShot = true; Next = Time + 0.4f; return; }
	if (++Index >= Views.Num()) { Check(true, TEXT("pictures taken")); Finish(); return; }
	const FView& V = Views[Index]; Camera->SetActorLocationAndRotation(V.From, (V.To - V.From).Rotation()); Camera->GetCameraComponent()->SetFieldOfView(V.Fov); if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->PlaceAt(V.From - (V.To - V.From).GetSafeNormal2D() * 500.0 - FVector(0, 0, 100), (V.To - V.From).Rotation().Yaw);
	bShot = false; Next = Time + (Index == 0 ? 12.f : 5.f);
}
