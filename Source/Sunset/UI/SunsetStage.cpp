#include "UI/SunsetStage.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"
#if __has_include("World/SunsetSkyRig.h")
#include "World/SunsetSkyRig.h"
#endif

/** Flights over the city: metres north, east, up. Focus is where people and traffic should be alive. */
namespace SunsetUI::StageSet
{
	struct FShot { FVector From, To, Look, Focus; float Fov, Seconds; };
	const FShot Shots[] = {
		{ { -196, -226, 7 }, { -128, -222, 9 }, { 40, -150, 16 }, { -120, -190, 0 }, 62, 17 },		// along the promenade, hotels on the right
		{ { 150, 190, 74 }, { 96, 150, 66 }, { -60, -330, 0 }, { 0, 50, 0 }, 58, 18 },				// over downtown into the sunset
		{ { -8, -322, 9 }, { -8, -262, 12 }, { 20, -60, 30 }, { -5, -205, 0 }, 55, 16 },			// from the pier to the town
		{ { -236, -178, 4 }, { -170, -178, 13 }, { 20, -186, 9 }, { -120, -182, 0 }, 64, 15 },		// Sunset Drive
		{ { -22, 330, 8 }, { 8, 334, 11 }, { 60, 20, 42 }, { 0, 262, 0 }, 56, 16 },				// marina and towers
	};
	constexpr float FadeTime = 0.7f, MenuHour = 18.85f;
	// ---- the platform over the sea
	const FVector TablePos(4000, -78000, 1800);
	constexpr float TableRadius = 520.f, CarDistance = 1180.f, CarFov = 42.f, CarPitch = -5.5f, FirstYaw = 48.f, SpinIdle = 3.f, PersonDistance = 520.f, PersonFov = 40.f;
	// the car stands right of the middle and high, because the list covers the left side and the card the lower right corner
	constexpr float LookAside = 178.f, LookDrop = -22.f;
	// light on the platform in lumens for an exposure of EV 0; doubles with every EV: key, fill, rim
	constexpr float LumenAtEV0[] = { 120.f, 55.f, 190.f };
	constexpr float LumenPlain[] = { 16000.f, 8000.f, 20000.f };		// for a world without the light of the real sky
	constexpr float RimAtEV0 = 2.2f, RimPlain = 6.f;					// the coral ring around the platform

	/** The exposure the sky aims for now, or -1 if this world has no such sky. */
	template<class T> float SkyEV(const T* Sky)
	{
		if constexpr (requires { Sky->GetRig()->GetTargetEV(); }) if (Sky && Sky->GetRig()) return Sky->GetRig()->GetTargetEV();
		return -1.f;
	}

	/** The camera of a paused world only moves when the controller ticks fully. The engine offers this as a property only. */
	void FullTick(APlayerController* PC, bool bOn) { if (const FBoolProperty* P = FindFProperty<FBoolProperty>(APlayerController::StaticClass(), TEXT("bShouldPerformFullTickWhenPaused"))) P->SetPropertyValue_InContainer(PC, bOn); }
}

ASunsetStage::ASunsetStage()
{
	using namespace SunsetUI::StageSet;
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true; PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent = Root;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera")); Camera->SetupAttachment(Root); Camera->SetUsingAbsoluteLocation(true); Camera->SetUsingAbsoluteRotation(true);
	auto Part = [&](const TCHAR* Name, const FVector& At, const FVector& Scale, bool bSolid) { UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(Name); M->SetupAttachment(Root); M->SetRelativeLocation(At); M->SetRelativeScale3D(Scale); M->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision")); M->SetVisibility(false); return M; };
	Table = Part(TEXT("Table"), FVector(0, 0, -5), FVector(TableRadius / 50.f, TableRadius / 50.f, 0.1f), true); Rim = Part(TEXT("Rim"), FVector(0, 0, -6), FVector(TableRadius / 50.f + 0.14f, TableRadius / 50.f + 0.14f, 0.05f), false);
	const struct { FVector At; FLinearColor Color; float Cone; } L[] = { { { 520, 420, 520 }, { 1.f, 0.86f, 0.72f }, 34 }, { { 380, -560, 430 }, { 0.62f, 0.76f, 1.f }, 36 }, { { -640, 60, 560 }, { 1.f, 0.55f, 0.38f }, 32 } };
	for (int32 I = 0; I < 3; ++I)
	{
		USpotLightComponent* S = CreateDefaultSubobject<USpotLightComponent>(*FString::Printf(TEXT("Light%d"), I)); S->SetupAttachment(Root); S->SetRelativeLocation(L[I].At); S->SetRelativeRotation((FVector(0, 0, 60) - L[I].At).Rotation());
		S->IntensityUnits = ELightUnits::Lumens; S->Intensity = LumenPlain[I]; S->LightColor = L[I].Color.ToFColor(true); S->OuterConeAngle = L[I].Cone; S->InnerConeAngle = L[I].Cone * 0.4f; S->AttenuationRadius = 2600.f; S->SourceRadius = 30.f; S->SetVisibility(false); Lights.Add(S);
	}
}

void ASunsetStage::Take(EMode NewMode)
{
	using namespace SunsetUI::StageSet;
	APlayerController* PC = GetWorld()->GetFirstPlayerController(); ASunsetCharacter* C = ASunsetCharacter::Get(this); const bool bWasOff = Mode == EMode::Off; if (Mode == NewMode) return; Mode = NewMode; StageAge = 0.f;
	const bool bCar = Mode == EMode::Car;
	if (bCar && !Table->GetStaticMesh())
	{
		UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); Table->SetStaticMesh(Cyl); Rim->SetStaticMesh(Cyl);
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/UI/M_UI_Stage.M_UI_Stage"), nullptr, LOAD_NoWarn | LOAD_Quiet)) Table->SetMaterial(0, M);
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/UI/M_UI_Rim.M_UI_Rim"), nullptr, LOAD_NoWarn | LOAD_Quiet)) RimGlow = Rim->CreateDynamicMaterialInstance(0, M);
	}
	if (bCar) SetActorLocation(TablePos); Table->SetVisibility(bCar); Rim->SetVisibility(bCar); for (USpotLightComponent* L : Lights) L->SetVisibility(bCar);
	if (!bCar) { if (Car.IsValid()) Car->Destroy(); Car = nullptr; HaveModel = NAME_None; CarWait = -1.f; }
	// and as a second safety net nothing broken (NaN), endless or far too bright gets as far as the anti-aliasing and the bloom of this camera, see M_Guard in Tools/worldfx/materials_ue.py
	TArray<FWeightedBlendable>& Extra = Camera->PostProcessSettings.WeightedBlendables.Array; if (Extra.IsEmpty()) if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/M_Guard.M_Guard"), nullptr, LOAD_NoWarn | LOAD_Quiet)) Extra.Add(FWeightedBlendable(1.f, M));
	for (FWeightedBlendable& B : Extra) B.Weight = bGuard && Mode != EMode::City ? 1.f : 0.f;
	// In a paused world the renderer keeps the history of the last frame of the game (anti-aliasing, reflections, light) and never writes a new one. Seen from another place it is garbage: broken blocks in the sea, now and then a magenta window.
	GetWorld()->bIsCameraMoveableWhenPaused = bLiveView && Mode != EMode::Off;
	if (!PC) return;
	if (Mode == EMode::Off) { PC->SetViewTarget(PC->GetPawn()); FullTick(PC, false); }
	else { FullTick(PC, true); if (bWasOff && C) OldYaw = float(PC->GetControlRotation().Yaw); PC->SetViewTarget(this); if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.45f, FLinearColor(0.002f, 0.003f, 0.012f)); }
}

void ASunsetStage::ShowCity()
{
	using namespace SunsetUI::StageSet;
	Take(EMode::City); Shot = 0; ShotTime = 0; bFading = false; Camera->SetConstraintAspectRatio(false); PlaceShot(0);
	if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->SetActorHiddenInGame(true);
	if (USunsetSky* Sky = USunsetSky::Get(this)) { Sky->SetHour(MenuHour); Sky->bPaused = true; }
}

void ASunsetStage::SetShot(int32 Index) { Shot = Index % UE_ARRAY_COUNT(SunsetUI::StageSet::Shots); ShotTime = 0; bFading = false; PlaceShot(0); }

void ASunsetStage::PlaceShot(float T)
{
	using namespace SunsetUI::StageSet;
	const FShot& S = Shots[Shot]; const float E = FMath::Clamp(T / S.Seconds, 0.f, 1.f); const FVector P = FMath::Lerp(S.From, S.To, E) * 100.f; Camera->SetFieldOfView(S.Fov);
	Camera->SetWorldLocationAndRotation(P, (S.Look * 100.f - P).Rotation() + FRotator(0.25f * FMath::Sin(T * 0.5f), 0.3f * FMath::Sin(T * 0.37f), 0));
	if (T == 0.f) if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->PlaceAt(S.Focus * 100.f, 0);	// people and traffic live around the player
}

void ASunsetStage::ShowCar(FName Model, const FLinearColor& Paint, float Health)
{
	using namespace SunsetUI::StageSet;
	const bool bNew = Model != WantModel || !Car.IsValid(); WantModel = Model; WantPaint = Paint; WantHealth = Health;
	if (Mode != EMode::Car) { Take(EMode::Car); Yaw = FirstYaw; Spin = 0; CarWait = 0.f; } else if (bNew) CarWait = 0.14f;
	if (!bNew && Car.IsValid()) { Car->SetPaint(Paint); if (Health >= 1.f) Car->Repair(); }
}

void ASunsetStage::SwapCar()
{
	using namespace SunsetUI::StageSet;
	CarWait = -1.f; if (Car.IsValid()) Car->Destroy(); Car = nullptr; if (WantModel.IsNone()) return;
	Car = ASunsetVehicle::Spawn(GetWorld(), WantModel, FTransform(FRotator::ZeroRotator, TablePos + FVector(0, 0, 1)), ESunsetVehicleMode::Parked, &WantPaint); HaveModel = WantModel;
	if (!Car.IsValid()) return; Car->bKeep = true; Car->SetHeadlights(true); if (WantHealth < 1.f) Car->SetHealth01(WantHealth);
	// the paused world lets no spring settle: put the wheels on the platform by hand
	FBox Wheels(ForceInit); Car->ForEachComponent<UStaticMeshComponent>(false, [&Wheels](const UStaticMeshComponent* M) { if (M->GetStaticMesh() && M->GetStaticMesh()->GetName().Contains(TEXT("Wheel"))) Wheels += M->Bounds.GetBox(); });
	if (const float Gap = Wheels.IsValid ? float(Wheels.Min.Z - TablePos.Z) : 0.f; FMath::Abs(Gap) > 0.3f && FMath::Abs(Gap) < 60.f) Car->AddActorWorldOffset(FVector(0, 0, -Gap), false, nullptr, ETeleportType::TeleportPhysics);
}

void ASunsetStage::ShowPlayer()
{
	using namespace SunsetUI::StageSet;
	if (Mode == EMode::Person) return; Take(EMode::Person); Yaw = 0; Spin = 0; ASunsetCharacter* C = ASunsetCharacter::Get(this); APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (!C || !PC) return;
	// look for the side with the most free space, starting behind him: he stands in front of the shop window
	const FVector Eye = C->GetActorLocation() + FVector(0, 0, 20); const float Base = float(C->GetActorRotation().Yaw) + 180.f; float Best = -1.f;
	for (const float A : { 0.f, 40.f, -40.f, 90.f, -90.f, 180.f })
	{
		FHitResult Hit; FCollisionQueryParams Q(NAME_None, false, C); const FVector Dir = FRotator(0, Base + A, 0).Vector(); const float Free = GetWorld()->SweepSingleByChannel(Hit, Eye, Eye + Dir * 420.f, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(18.f), Q) ? Hit.Distance : 420.f;
		if (Free > Best + 40.f) { Best = Free; PersonFace = FRotator(0, Base + A, 0); }
	}
	C->SetActorRotation(PersonFace);
}

void ASunsetStage::Off()
{
	using namespace SunsetUI::StageSet;
	if (Mode == EMode::City) { if (ASunsetCharacter* C = ASunsetCharacter::Get(this)) C->SetActorHiddenInGame(false); if (USunsetSky* Sky = USunsetSky::Get(this)) Sky->bPaused = false; }
	Take(EMode::Off);
}

void ASunsetStage::EndPlay(const EEndPlayReason::Type Reason) { if (GetWorld()) GetWorld()->bIsCameraMoveableWhenPaused = false; if (Car.IsValid()) Car->Destroy(); Super::EndPlay(Reason); }

void ASunsetStage::Tick(float DeltaTime)
{
	using namespace SunsetUI::StageSet;
	Super::Tick(DeltaTime); const float Dt = FMath::Min(DeltaTime, 0.1f); APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (Mode == EMode::Off || !PC) return;
	if (Mode == EMode::City)
	{
		FPostProcessSettings& Free = Camera->PostProcessSettings; Free.bOverride_AutoExposureMethod = Free.bOverride_AutoExposureBias = Free.bOverride_AutoExposureApplyPhysicalCameraExposure = Free.bOverride_AutoExposureMinBrightness = Free.bOverride_AutoExposureMaxBrightness = Free.bOverride_AutoExposureSpeedUp = Free.bOverride_AutoExposureSpeedDown = false; ShotTime += Dt; const FShot& S = Shots[Shot];
		if (!bFading && ShotTime > S.Seconds - FadeTime) { bFading = true; if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0, 1, FadeTime, FLinearColor(0.002f, 0.003f, 0.012f), false, true); }
		if (ShotTime >= S.Seconds) { Shot = (Shot + 1) % UE_ARRAY_COUNT(Shots); ShotTime = 0; bFading = false; if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1, 0, FadeTime, FLinearColor(0.002f, 0.003f, 0.012f)); }
		PlaceShot(ShotTime); return;
	}
	const float Before = StageAge; StageAge += Dt; if (bCleanStart && PC->PlayerCameraManager) for (const float At : { 0.12f, 0.35f }) if (Before < At && StageAge >= At) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
	// a fixed exposure for this hour: the world may be paused, so the automatic one would never settle
	FPostProcessSettings& PP = Camera->PostProcessSettings; const float EV = SkyEV(USunsetSky::Get(this)); PP.bOverride_AutoExposureMethod = PP.bOverride_AutoExposureBias = PP.bOverride_AutoExposureApplyPhysicalCameraExposure = EV >= 0.f;
	if (EV >= 0.f) { PP.AutoExposureMethod = AEM_Manual; PP.AutoExposureApplyPhysicalCameraExposure = false; PP.AutoExposureBias = -EV - 0.263f; for (int32 I = 0; I < Lights.Num(); ++I) Lights[I]->SetIntensity(LumenAtEV0[I] * FMath::Pow(2.f, EV)); }
	// he may stand in the shade of the shop front: the eye opens for him. It settles at each restart of the history above
	const bool bEye = Mode == EMode::Person && EV >= 0.f; PP.bOverride_AutoExposureMinBrightness = PP.bOverride_AutoExposureMaxBrightness = PP.bOverride_AutoExposureSpeedUp = PP.bOverride_AutoExposureSpeedDown = bEye;
	if (bEye) { PP.AutoExposureMethod = AEM_Histogram; PP.AutoExposureBias = 0.f; PP.AutoExposureMinBrightness = EV - (EV > 6.f ? 3.2f : 0.5f); PP.AutoExposureMaxBrightness = EV + 0.4f; PP.AutoExposureSpeedUp = PP.AutoExposureSpeedDown = 20.f; }
	if (RimGlow) RimGlow->SetScalarParameterValue("Glow", EV >= 0.f ? RimAtEV0 * FMath::Pow(2.f, EV) : RimPlain);
	const float Step = Spin * FMath::Min(1.f, Dt * 8.f); Spin -= Step; Yaw += Step;
	if (Mode == EMode::Car)
	{
		if (CarWait >= 0.f && (CarWait -= Dt) < 0.f) SwapCar(); Yaw += SpinIdle * Dt;
		const FVector Look = TablePos + FVector(0, 0, LookDrop), Dir = FRotator(CarPitch, Yaw + 180.f, 0).Vector(); FVector P = Look - Dir * CarDistance; const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal() * -LookAside; Camera->SetFieldOfView(CarFov); Camera->SetWorldLocationAndRotation(P + Side, Dir.Rotation());
	}
	else if (const ASunsetCharacter* C = ASunsetCharacter::Get(this))
	{
		const FVector Look = C->GetActorLocation() + FVector(0, 0, -4), Dir = -FRotator(-3.f, float(PersonFace.Yaw) + 14.f + Yaw, 0).Vector() * FVector(1, 1, -1); const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal() * 5.f; FVector P = Look - Dir * PersonDistance + Side;
		FHitResult Hit; FCollisionQueryParams Q(NAME_None, false, C); if (GetWorld()->SweepSingleByChannel(Hit, Look, P, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(12.f), Q)) P = Hit.Location;
		Camera->SetFieldOfView(PersonFov); Camera->SetWorldLocationAndRotation(P, Dir.Rotation());
	}
}
