#include "World/SunsetSkyRig.h"
#include "Sunset.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Core/SunsetGame.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "QA/SunsetTest.h"
#include "World/SunsetCurve.h"
#include "World/SunsetSky.h"

static TAutoConsoleVariable<int32> CVarJumpWay(TEXT("sunset.JumpWay"), 1, TEXT("What happens when the clock jumps (missions, waiting): 0 nothing, 1 the eye and the bounced light start afresh."));
static TAutoConsoleVariable<int32> CVarMegaLights(TEXT("sunset.MegaLights"), 0, TEXT("1: all lamps through MegaLights (needs hardware ray tracing, r.RayTracing=1 in the project)."));

/**
 * THE LOOK OF THE DAY. Light is in real units (sun 110 000 lux, lamps in lumens), so exposure is in EV100.
 * Hour, EV, exposure play (+-), white balance K, saturation, contrast, haze (Mie), fog, glow strength around the setting sun and its colour, tint of the shadows and of the lights.
 */
struct FSkyKey { float Hour, EV, Play, Kelvin, Saturation, Contrast, Haze, Fog, Glow; FLinearColor GlowColor, Shadows, Lights; };
static FSkyKey SkyKeys[] =
{
	{  0.0f,  1.7f, .45f, 6300, 1.00f, 1.03f, 1.0f, 1.8f, .00f, {1.0f, .45f, .20f}, {.94f, .99f, 1.09f}, {1.02f, 1.00f, .98f} },
	{  4.8f,  1.8f, .45f, 6300, 1.00f, 1.03f, 1.1f, 2.4f, .00f, {1.0f, .45f, .25f}, {.94f, .99f, 1.09f}, {1.02f, 1.00f, .98f} },
	{  5.8f,  5.0f, .50f, 6300, 1.02f, 1.03f, 1.2f, 3.0f, .03f, {1.0f, .42f, .20f}, {.94f, 1.00f, 1.07f}, {1.03f, .98f, .96f} },
	{  6.5f,  8.8f, .50f, 6200, 1.04f, 1.03f, 1.2f, 2.8f, .05f, {1.0f, .46f, .20f}, {.96f, 1.00f, 1.06f}, {1.04f, .97f, .94f} },
	{  7.5f, 11.8f, .50f, 6350, 1.05f, 1.02f, 1.1f, 2.0f, .02f, {1.0f, .60f, .32f}, {.98f, 1.0f, 1.03f}, {1.03f, .99f, .97f} },
	{  9.5f, 13.1f, .50f, 6500, 1.05f, 1.03f, 1.0f, 1.1f, .00f, {1.0f, .70f, .40f}, {.99f, 1.0f, 1.02f}, {1.01f, 1.00f, .99f} },
	{ 13.0f, 13.8f, .50f, 6500, 1.05f, 1.03f, .9f,  1.0f, .00f, {1.0f, .70f, .40f}, {.99f, 1.0f, 1.02f}, {1.01f, 1.00f, .99f} },
	{ 16.0f, 13.6f, .50f, 6450, 1.06f, 1.03f, 1.0f, 1.1f, .00f, {1.0f, .64f, .32f}, {.98f, 1.0f, 1.03f}, {1.02f, 1.00f, .98f} },
	{ 17.5f, 12.9f, .50f, 6300, 1.07f, 1.04f, 1.1f, 1.5f, .02f, {1.0f, .52f, .22f}, {.98f, .99f, 1.04f}, {1.03f, .965f, .955f} },
	{ 18.5f, 12.0f, .50f, 6200, 1.07f, 1.05f, 1.2f, 1.9f, .04f, {1.0f, .42f, .15f}, {.97f, .985f, 1.05f}, {1.05f, .94f, .93f} },
	{ 19.1f, 10.9f, .50f, 6150, 1.07f, 1.06f, 1.2f, 2.0f, .06f, {1.0f, .36f, .12f}, {.96f, .985f, 1.07f}, {1.05f, .925f, .925f} },
	{ 19.5f,  9.6f, .50f, 6150, 1.06f, 1.06f, 1.2f, 2.0f, .08f, {1.0f, .33f, .12f}, {.95f, 1.00f, 1.08f}, {1.05f, .94f, .93f} },
	{ 20.0f,  6.6f, .50f, 6250, 1.05f, 1.05f, 1.1f, 1.9f, .07f, {1.0f, .36f, .15f}, {.93f, 1.00f, 1.09f}, {1.03f, .96f, .96f} },
	{ 20.5f,  3.3f, .50f, 6300, 1.04f, 1.04f, 1.0f, 1.8f, .04f, {1.0f, .42f, .20f}, {.93f, 1.00f, 1.09f}, {1.02f, .99f, .98f} },
	{ 21.2f,  1.9f, .45f, 6300, 1.02f, 1.03f, 1.0f, 1.8f, .01f, {1.0f, .50f, .40f}, {.94f, .99f, 1.09f}, {1.02f, 1.00f, .98f} },
	{ 24.0f,  1.7f, .45f, 6300, 1.00f, 1.03f, 1.0f, 1.8f, .00f, {1.0f, .45f, .20f}, {.94f, .99f, 1.09f}, {1.02f, 1.00f, .98f} },
};
/** The numbers that do not change over the day. */
struct FSkyTune
{
	float SunLux = 110000.f, MoonLux = 3.4f;			// the moon is brighter than the real one (0.25 lux) so streets stay readable
	float SunDisk = .0016f, SunWarm = .15f;				// brightness of the drawn disk; how much a low sun is tinted on top of what the air does
	float NightSky = 1.35f, SkyBright = 1.25f;			// sky light at night; brightness of the blue sky
	float FogDensity = .0009f, FogFalloff = .055f, FogView = 16000.f, FogAmbient = 1.1f, FogNear = 3.f;	// FogNear: thicker air in the first 160 m, where light cones and shafts show
	float Mie = .0036f, MieG = .80f, Aerial = 1.3f;
	float CloudLow = .10f, CloudHigh = .62f;			// how much clouds darken the ground with a low and a high sun
	float CloudInner = .20f;							// brightness of the shaded side of clouds by day (1 = white)
	float Ozone = .55f;									// at dusk; 1 is the real one, less makes the sky bluer and less purple
	float OzoneLow = 1.6f;								// with a low sun: takes the green out of the haze opposite to it
};
static FSkyTune Tune; static bool bTuneDirty = false;
static constexpr float JumpTime = 14.f;				// the light behind the player's back needs longest
static constexpr float SunStep = .04f;					// the light turns in steps of this many degrees, which keeps cached shadows usable

bool ASunsetSkyRig::TryLook(const FString& File)
{
	static const TArray<FSkyKey> Keys0(SkyKeys, UE_ARRAY_COUNT(SkyKeys)); static const FSkyTune Tune0 = Tune; FString Text; if (!FFileHelper::LoadFileToString(Text, *File)) return false;
	for (int32 I = 0; I < Keys0.Num(); ++I) SkyKeys[I] = Keys0[I]; Tune = Tune0; bTuneDirty = true; TArray<FString> Lines; Text.ParseIntoArrayLines(Lines);
	for (const FString& L : Lines)
	{
		TArray<FString> W; L.ParseIntoArrayWS(W); if (W.Num() == 20 && W[0] == TEXT("key")) { FSkyKey& K = SkyKeys[FCString::Atoi(*W[1])]; float* F = &K.Hour; for (int32 I = 0; I < 9; ++I) F[I] = FCString::Atof(*W[2 + I]); FLinearColor* C[] = { &K.GlowColor, &K.Shadows, &K.Lights }; for (int32 I = 0; I < 9; ++I) C[I / 3]->Component(I % 3) = FCString::Atof(*W[11 + I]); }
		else if (W.Num() == 3 && W[0] == TEXT("cvar")) { if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*W[1])) V->Set(*W[2], ECVF_SetByConsole); }
		else if (W.Num() == 3 && W[0] == TEXT("set")) (&Tune.SunLux)[FMath::Clamp(FCString::Atoi(*W[1]), 0, int32(sizeof(FSkyTune) / 4) - 1)] = FCString::Atof(*W[2]);
	}
	UE_LOG(LogSunset, Display, TEXT("Sky: look from %s"), *File); return true;
}

ASunsetSkyRig::ASunsetSkyRig() { PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable); }

template <class T> T* ASunsetSkyRig::Adopt(const TCHAR* Name)
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (*It != this) if (T* C = It->FindComponentByClass<T>())
	{
		if (C->Mobility == EComponentMobility::Movable) { UE_LOG(LogSunset, Display, TEXT("Sky: uses %s of the level"), *C->GetReadableName()); return C; }
		UE_LOG(LogSunset, Warning, TEXT("Sky: %s is not movable and is switched off"), *C->GetReadableName()); C->SetVisibility(false); C->DestroyComponent();
	}
	T* C = NewObject<T>(this, Name); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(RootComponent); C->RegisterComponent(); return C;
}

UStaticMeshComponent* ASunsetSkyRig::AddMesh(const TCHAR* Mesh, const TCHAR* Material, float Bounds)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Mesh); UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Sunset/World/%s.%s"), Material, Material));
	if (!M || !Mat) { UE_LOG(LogSunset, Warning, TEXT("Sky: %s or %s is missing, that effect stays off"), Mesh, Material); return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(RootComponent); C->SetStaticMesh(M); C->SetMaterial(0, Mat); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetCanEverAffectNavigation(false);
	C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; C->SetUsingAbsoluteLocation(true); C->BoundsScale = Bounds; C->RegisterComponent(); return C;
}

void ASunsetSkyRig::BeginPlay()
{
	Super::BeginPlay(); if (FString File; USunsetTestRunner::Option(TEXT("SkyLook="), File)) TryLook(File);
	// the range of light Lumen and the sky capture can store: from EV -3.5 to 16.5 here, night to noon
	if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptation.CachedLightingPreExposure"))) C->Set(8.5f, ECVF_SetByCode);
	// fog on clouds while they are traced: the late way leaves bright seams around everything that stands before a cloudy sky
	if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricCloud.ApplyFogLate"))) C->Set(0, ECVF_SetByCode);
	Atmosphere = Adopt<USkyAtmosphereComponent>(TEXT("Atmosphere")); Fog = Adopt<UExponentialHeightFogComponent>(TEXT("Fog")); SkyLight = Adopt<USkyLightComponent>(TEXT("SkyLight")); Sun = Adopt<UDirectionalLightComponent>(TEXT("Sun")); Clouds = Adopt<UVolumetricCloudComponent>(TEXT("Clouds"));
	const auto Directional = [this](const TCHAR* Name) { auto* C = NewObject<UDirectionalLightComponent>(this, Name); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(RootComponent); C->SetUsingAbsoluteRotation(true); return C; };

	Sun->SetUsingAbsoluteRotation(true); Sun->bUseTemperature = false; Sun->SetLightColor(FLinearColor(1.f, .97f, .93f)); Sun->bAtmosphereSunLight = true; Sun->AtmosphereSunLightIndex = 0; Sun->bPerPixelAtmosphereTransmittance = false; Sun->LightSourceAngle = .7f; Sun->bCastCloudShadows = true; Sun->bCastShadowsOnClouds = false; Sun->bCastShadowsOnAtmosphere = false;
	Sun->CloudShadowExtent = 60.f; Sun->CloudShadowMapResolutionScale = .5f; Sun->CloudShadowRaySampleCountScale = .5f; Sun->CloudShadowOnAtmosphereStrength = 0.f; Sun->DynamicShadowDistanceMovableLight = 60000.f; Sun->DynamicShadowCascades = 4; Sun->ForwardShadingPriority = 1; Sun->ContactShadowLength = .02f; Sun->VolumetricScatteringIntensity = 1.f; Sun->MarkRenderStateDirty();
	Moon = Directional(TEXT("Moon")); Moon->SetLightColor(FLinearColor(.60f, .76f, 1.f)); Moon->bAtmosphereSunLight = true; Moon->AtmosphereSunLightIndex = 1; Moon->AtmosphereSunDiskColorScale = FLinearColor::Black; Moon->LightSourceAngle = 1.2f; Moon->bCastCloudShadows = false; Moon->DynamicShadowDistanceMovableLight = 30000.f; Moon->VolumetricScatteringIntensity = .6f; Moon->RegisterComponent();
	FlashLight = Directional(TEXT("Flash")); FlashLight->SetLightColor(FLinearColor(.78f, .86f, 1.f)); FlashLight->bAtmosphereSunLight = false; FlashLight->SetIntensity(0); FlashLight->SetVisibility(false); FlashLight->DynamicShadowDistanceMovableLight = 15000.f; FlashLight->RegisterComponent();
	SkyLight->bRealTimeCapture = true; SkyLight->bLowerHemisphereIsBlack = false; SkyLight->SetLowerHemisphereColor(FLinearColor(.12f, .12f, .11f)); SkyLight->bCloudAmbientOcclusion = false; SkyLight->SetIntensity(1.f); SkyLight->VolumetricScatteringIntensity = 1.f; SkyLight->MarkRenderStateDirty();
	Atmosphere->SetMultiScatteringFactor(1.f); Atmosphere->SetGroundAlbedo(FColor(60, 78, 90));
	Fog->SetVolumetricFog(true);  Fog->SetVolumetricFogScatteringDistribution(.55f); Fog->SetFogCutoffDistance(1.2e7f); Fog->SetFogInscatteringColor(FLinearColor::Black); Fog->SetDirectionalInscatteringColor(FLinearColor::Black); Fog->SetFogMaxOpacity(.96f); Fog->SetStartDistance(0); ApplyTune();
	Fog->GetOwner() == this ? Fog->SetRelativeLocation(FVector::ZeroVector) : Fog->SetWorldLocation(FVector::ZeroVector);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/M_Clouds.M_Clouds"))) Clouds->SetMaterial(M);
	Clouds->SetLayerBottomAltitude(1.35f); Clouds->SetLayerHeight(5.2f); Clouds->SetTracingStartMaxDistance(100.f); Clouds->SetTracingMaxDistance(60.f); Clouds->SetbUsePerSampleAtmosphericLightTransmittance(true); Clouds->SetSkyLightCloudBottomOcclusion(.75f); Clouds->SetShadowViewSampleCountScale(1.25f); Clouds->SetShadowTracingDistance(8.f); Clouds->SetStopTracingTransmittanceThreshold(.01f);
	Clouds->SetReflectionViewSampleCountScale(.5f);

	Dome = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_Dome.SM_Dome"), TEXT("M_SkyDome"), 1.f); if (Dome) Dome->SetWorldScale3D(FVector(3.0e7 / FMath::Max(1.0, Dome->GetStaticMesh()->GetBounds().BoxExtent.X)));
	RainMesh = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_RainDrops.SM_RainDrops"), TEXT("M_Rain"), 1.5f); SplashMesh = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_RainSplash.SM_RainSplash"), TEXT("M_RainSplash"), 4.f);
	LitterMesh = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_Litter.SM_Litter"), TEXT("M_Litter"), 2.f); GullMesh = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_Gulls.SM_Gulls"), TEXT("M_Gulls"), 7.f); if (GullMesh) { GullMesh->SetWorldLocation(FVector(0, -26000, 1000)); GullMesh->SetCastShadow(true); }
	Bolt = AddMesh(TEXT("/Game/Sunset/World/Meshes/SM_Bolt_0.SM_Bolt_0"), TEXT("M_Bolt"), 1.f); if (Bolt) { BoltMaterial = Bolt->CreateDynamicMaterialInstance(0); Bolt->SetVisibility(false); }

	Roofs.Init(-1e6f, RoofN * RoofN); RoofKeys.Init(FIntPoint(MAX_int32, 0), RoofN * RoofN);
	RoofMap = UTexture2D::CreateTransient(RoofN, RoofN, PF_R32_FLOAT, TEXT("SunsetRoofMap"));
	if (RoofMap) { RoofMap->SRGB = false; RoofMap->Filter = TF_Nearest; RoofMap->NeverStream = true; if (FTexturePlatformData* D = RoofMap->GetPlatformData()) { void* P = D->Mips[0].BulkData.Lock(LOCK_READ_WRITE); FMemory::Memcpy(P, Roofs.GetData(), Roofs.Num() * sizeof(float)); D->Mips[0].BulkData.Unlock(); } RoofMap->UpdateResource(); }
	for (UStaticMeshComponent* C : { RainMesh.Get(), SplashMesh.Get(), LitterMesh.Get() }) if (C && RoofMap) if (UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(0)) M->SetTextureParameterValue(TEXT("RoofMap"), RoofMap);

	Post = NewObject<UPostProcessComponent>(this, TEXT("Post")); Post->SetupAttachment(RootComponent); Post->bUnbound = true; Post->Priority = 0.f; Post->RegisterComponent();
	FPostProcessSettings& S = Post->Settings;
	#define SET(Name, Value) S.bOverride_##Name = true; S.Name = Value
	SET(AutoExposureMethod, AEM_Histogram); SET(AutoExposureLowPercent, 45.f); SET(AutoExposureHighPercent, 92.f); SET(AutoExposureSpeedUp, 2.6f); SET(AutoExposureSpeedDown, 1.6f); SET(AutoExposureBias, 0.f);
	SET(BloomMethod, BM_SOG); SET(BloomIntensity, .50f); SET(BloomThreshold, -1.f); SET(LensFlareIntensity, .12f); SET(LensFlareThreshold, 14.f); SET(VignetteIntensity, .28f); SET(FilmGrainIntensity, .10f); SET(SceneFringeIntensity, .10f); SET(MotionBlurAmount, .32f); SET(MotionBlurMax, 3.f);
	SET(LocalExposureHighlightContrastScale, .72f); SET(LocalExposureShadowContrastScale, .80f); SET(LocalExposureDetailStrength, 1.05f);
	SET(AmbientOcclusionIntensity, .5f);
	#undef SET
	// walk-in rooms (Tools/world/build_level.py): the map gives each a box and the range of its light. They count when the player is inside, not the camera behind him, see TickRooms
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (UPostProcessComponent* Room = It->FindComponentByClass<UPostProcessComponent>(); Room && Room != Post && !Room->bUnbound && Room->Settings.bOverride_AutoExposureMaxBrightness && Cast<UBoxComponent>(Room->GetAttachParent()))
	{
		FPostProcessSettings& R = Room->Settings; R.bOverride_AutoExposureSpeedUp = R.bOverride_AutoExposureSpeedDown = true; R.AutoExposureSpeedUp = 4.f; R.AutoExposureSpeedDown = 5.f;
		if (R.AutoExposureMaxBrightness > 6.f) R.AutoExposureMaxBrightness = FMath::Max(R.AutoExposureMaxBrightness + .7f, 9.f);		// a view full of bright street may close the eye a little
		Room->bUnbound = true; Room->bEnabled = false; Room->BlendWeight = 0.f; Rooms.Add(Room);
	}
	UE_LOG(LogSunset, Display, TEXT("Sky: %d rooms"), Rooms.Num());
	UnderWater = NewObject<UPostProcessComponent>(this, TEXT("UnderWater")); UnderWater->SetupAttachment(RootComponent); UnderWater->bUnbound = true; UnderWater->Priority = 50.f; UnderWater->BlendWeight = 0.f; UnderWater->bEnabled = false; UnderWater->RegisterComponent();
	FPostProcessSettings& U = UnderWater->Settings; U.bOverride_SceneColorTint = true; U.SceneColorTint = FLinearColor(.18f, .62f, .66f); U.bOverride_ColorSaturation = true; U.ColorSaturation = FVector4(.8, .8, .8, 1); U.bOverride_VignetteIntensity = true; U.VignetteIntensity = .8f; U.bOverride_DepthOfFieldFocalDistance = true; U.DepthOfFieldFocalDistance = 120.f; U.bOverride_DepthOfFieldFstop = true; U.DepthOfFieldFstop = .7f;
}

/** From day to night in one step: for the few seconds of black picture (see FadeToHour in SunsetMissions.cpp) Lumen lights everything it has stored anew in each frame instead of a small part of it. */
void ASunsetSkyRig::RenewLight(bool bOn)
{
	if (bRenewing == bOn) return; bRenewing = bOn; static const struct { const TCHAR* Name; int32 Fast; } All[] = { { TEXT("r.LumenScene.DirectLighting.UpdateFactor"), 2 }, { TEXT("r.LumenScene.Radiosity.UpdateFactor"), 4 }, { TEXT("r.Lumen.RadianceCache.ForceFullUpdate"), 1 } };
	for (int32 I = 0; I < 3; ++I) if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(All[I].Name)) { if (bOn) Usual[I] = C->GetInt(); C->SetWithCurrentPriority(bOn ? All[I].Fast : Usual[I]); }
}

void ASunsetSkyRig::TickRooms(float DeltaTime)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); const APawn* Who = PC ? PC->GetPawn() : nullptr;
	for (UPostProcessComponent* Room : Rooms) if (Room) if (const UBoxComponent* Box = Cast<UBoxComponent>(Room->GetAttachParent()))
	{
		const FVector P = Who ? Box->GetComponentTransform().InverseTransformPositionNoScale(Who->GetActorLocation()).GetAbs() : FVector(1e9), Half = Box->GetScaledBoxExtent() + FVector(20, 20, 60); const bool bIn = P.X < Half.X && P.Y < Half.Y && P.Z < Half.Z;
		if (!bIn && Room->BlendWeight <= 0.f) continue; Room->BlendWeight = FMath::FInterpConstantTo(Room->BlendWeight, bIn ? 1.f : 0.f, DeltaTime, 4.f); Room->bEnabled = Room->BlendWeight > 0.f;
	}
}

void ASunsetSkyRig::ApplyTune()
{
	const auto Grey = [](float V) { return FLinearColor(V, V, V); };
	Sun->AtmosphereSunDiskColorScale = Grey(Tune.SunDisk); Sun->MarkRenderStateDirty(); Atmosphere->SetMieAnisotropy(Tune.MieG); Atmosphere->SetAerialPespectiveViewDistanceScale(Tune.Aerial); Atmosphere->SetSkyLuminanceFactor(Grey(Tune.SkyBright));
	Fog->SetVolumetricFogDistance(Tune.FogView); Fog->SetFogHeightFalloff(Tune.FogFalloff); Fog->SetVolumetricFogExtinctionScale(Tune.FogNear);
}

void ASunsetSkyRig::Grade(const USunsetSky& Sky)
{
	if (bTuneDirty) { bTuneDirty = false; ApplyTune(); }
	// half resolution clouds look clean at edges and inside; the two lower settings trace a quarter and rebuild the rest
	if (const int32 Q = USunsetSettings::Get()->Quality; Q != ShownQuality) { ShownQuality = Q; if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricRenderTarget.Mode"))) C->Set(Q >= 2 ? 1 : 0, ECVF_SetByCode); Clouds->SetViewSampleCountScale(Q >= 2 ? 1.25f : .8f); }
	const float H = Sky.GetHour(); const FSunsetAir& A = Sky.GetAir(); constexpr int32 N = UE_ARRAY_COUNT(SkyKeys);
	FVector2f Keys[N]; const auto E = [&](auto Get) { for (int32 I = 0; I < N; ++I) Keys[I] = FVector2f(SkyKeys[I].Hour, Get(SkyKeys[I])); return SunsetCurve::Eval(Keys, H); };
	const auto Color = [&](FLinearColor FSkyKey::* M) { return FLinearColor(E([M](const FSkyKey& K) { return (K.*M).R; }), E([M](const FSkyKey& K) { return (K.*M).G; }), E([M](const FSkyKey& K) { return (K.*M).B; })); };
	const float Day = 1.f - Sky.GetNight(), EV = E([](const FSkyKey& K) { return K.EV; }), Play = E([](const FSkyKey& K) { return K.Play; }); TargetEV = EV + A.Exposure * FMath::Lerp(.25f, 1.f, Day);
	if (GradedEV > -50.f && FMath::Abs(TargetEV - GradedEV) > 1.2f && CVarJumpWay.GetValueOnGameThread() > 0) { JumpLeft = JumpTime; if (FMath::Abs(TargetEV - GradedEV) > 4.f) RenewLight(true); } GradedEV = TargetEV;
	FPostProcessSettings& S = Post->Settings;
	S.bOverride_bMegaLights = S.bMegaLights = CVarMegaLights.GetValueOnGameThread() > 0;
	S.bOverride_AutoExposureMinBrightness = S.bOverride_AutoExposureMaxBrightness = true; S.AutoExposureMinBrightness = TargetEV - Play; S.AutoExposureMaxBrightness = TargetEV + Play;
	const float Sat = E([](const FSkyKey& K) { return K.Saturation; }) * (1.f - A.Grey * .45f), Con = E([](const FSkyKey& K) { return K.Contrast; }) * (1.f + A.Grey * .05f); const FLinearColor Sh = FMath::Lerp(Color(&FSkyKey::Shadows), FLinearColor(.97f, 1.f, 1.03f), A.Grey), Li = FMath::Lerp(Color(&FSkyKey::Lights), FLinearColor(.99f, 1.f, 1.01f), A.Grey);
	S.bOverride_WhiteTemp = S.bOverride_ColorSaturation = S.bOverride_ColorContrast = S.bOverride_ColorGainShadows = S.bOverride_ColorGainHighlights = S.bOverride_ColorSaturationHighlights = true; S.ColorSaturationHighlights = FVector4(1, 1, 1, .88);
	S.WhiteTemp = FMath::Lerp(E([](const FSkyKey& K) { return K.Kelvin; }), 6700.f, A.Grey); S.ColorSaturation = FVector4(Sat, Sat, Sat, 1); S.ColorContrast = FVector4(Con, Con, Con, 1); S.ColorGainShadows = FVector4(Sh.R, Sh.G, Sh.B, 1); S.ColorGainHighlights = FVector4(Li.R, Li.G, Li.B, 1);

	const float Haze = E([](const FSkyKey& K) { return K.Haze; }) * A.Haze, FogD = E([](const FSkyKey& K) { return K.Fog; }) * A.Fog, Elev = FMath::RadiansToDegrees(FMath::Asin(Sky.GetSunDir().Z));
	const auto Changed = [](float Old, float New) { return FMath::Abs(Old - New) > .012f * FMath::Max(FMath::Abs(Old), 1e-6f); };		// component setters rebuild render state, so skip changes nobody can see
	if (const float V = Tune.Mie * Haze; Changed(Atmosphere->MieScatteringScale, V)) { Atmosphere->SetMieScatteringScale(V); Atmosphere->SetMieAbsorptionScale(V * .11f); }
	if (const float V = Tune.FogDensity * FogD; Changed(Fog->FogDensity, V)) Fog->SetFogDensity(V);
	// the air far away has the brightness of the sky above it: a closed cloud cover takes most of the light and all of the sun's glow
	const float Closed = SunsetCurve::Step(.55f, .9f, A.Cover); if (const float V = Tune.FogAmbient * FMath::Lerp(1.f, .8f, Closed); Changed(Fog->SkyAtmosphereAmbientContributionColorScale.R, V)) { Fog->SetSkyAtmosphereAmbientContributionColorScale(FLinearColor(V, V, V)); Atmosphere->SetHeightFogContribution(FMath::Lerp(1.f, .75f, Closed)); }
	if (const float V = .001881f * FMath::Lerp(FMath::Lerp(Tune.Ozone, Tune.OzoneLow, SunsetCurve::Step(-4.f, .5f, Elev)), 1.f, SunsetCurve::Step(8.f, 18.f, Elev)); Changed(Atmosphere->OtherAbsorptionScale, V)) Atmosphere->SetOtherAbsorptionScale(V);
	if (const float V = FMath::Lerp(1.f, Tune.NightSky, Sky.GetNight()); Changed(SkyLight->Intensity, V)) SkyLight->SetIntensity(V);
	// A low sun shines under the clouds: let it reach the streets in fine weather, block it when the sky is closed
	const float Shade = FMath::Lerp(FMath::Lerp(Tune.CloudLow, Tune.CloudHigh, SunsetCurve::Step(4.f, 26.f, Elev)), .97f, Closed);
	if (Changed(Sun->CloudShadowOnSurfaceStrength, Shade)) { Sun->CloudShadowStrength = 1.f; Sun->CloudShadowOnSurfaceStrength = Shade; Sun->MarkRenderStateDirty(); }
	const float Lux = Tune.SunLux * A.Sun * SunsetCurve::Step(-13.f, -7.f, Elev), Moonlight = Tune.MoonLux * SunsetCurve::Step(-2.5f, -10.f, Elev) * SunsetCurve::Step(1.f, 9.f, float(FMath::RadiansToDegrees(FMath::Asin(Sky.GetMoonDir().Z)))) * FMath::Lerp(1.f, .45f, Closed);
	const float Low = Tune.SunWarm * SunsetCurve::Step(16.f, 5.f, Elev) * SunsetCurve::Step(-1.f, 2.5f, Elev); Sun->SetLightColor(FMath::Lerp(FLinearColor(1.f, .97f, .93f), FLinearColor(1.f, .74f, .52f), Low)); Sun->SetIntensity(Lux); Moon->SetIntensity(Moonlight); const bool bSun = Elev > -1.f; if (Sun->CastShadows != bSun) Sun->SetCastShadows(bSun); if (bool(Moon->CastShadows) == bSun) Moon->SetCastShadows(!bSun); Moon->SetVisibility(Moonlight > .005f);
	if (UMaterialParameterCollectionInstance* P = Sky.GetParameters())
	{
		const float White = 1.2f * FMath::Pow(2.f, TargetEV), Up = SunsetCurve::Step(-6.f, 3.f, Elev), Warm = SunsetCurve::Step(18.f, 0.f, Elev); const FLinearColor G = Color(&FSkyKey::GlowColor) * (E([](const FSkyKey& K) { return K.Glow; }) * White * (1.f - .85f * Closed)), C = FMath::Lerp(FLinearColor(1, .96f, .90f), FLinearColor(1, .42f, .13f), Warm) * Up * (1.f - .9f * Closed);
		// light inside the clouds that single scattering misses: grey-white by day, mauve at sunset, a little town glow at night
		const FLinearColor Inner = FMath::Lerp(FLinearColor(.62f, .60f, .72f), FMath::Lerp(FLinearColor(.95f, .68f, .62f), FLinearColor(.93f, .97f, 1.02f), SunsetCurve::Step(4.f, 20.f, Elev)), SunsetCurve::Step(-8.f, 1.f, Elev)) * (White * FMath::Lerp(.028f, Tune.CloudInner, SunsetCurve::Step(-7.f, 12.f, Elev)) * (1.f + .8f * Closed) * FMath::Lerp(1.f, .42f, FMath::Clamp((A.Density - 1.f) / .8f, 0.f, 1.f)));
		P->SetVectorParameterValue(TEXT("CloudGlow"), Inner); P->SetVectorParameterValue(TEXT("HorizonGlow"), G); P->SetVectorParameterValue(TEXT("SunColor"), FLinearColor(C.R, C.G, C.B, 1)); P->SetScalarParameterValue(TEXT("StarLight"), .9f * SunsetCurve::Step(-6.f, -14.f, Elev)); P->SetScalarParameterValue(TEXT("MoonGlow"), SunsetCurve::Step(-1.f, -8.f, Elev) * (1.f - .9f * Closed)); P->SetScalarParameterValue(TEXT("SkyLuminance"), White);
	}
}

void ASunsetSkyRig::Follow(const USunsetSky& Sky, float DeltaTime)
{
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0); const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector; if (!Sun || !Post) return;
	const auto Turn = [](UDirectionalLightComponent* L, const FVector& Dir, FVector& Shown) { if (FVector::DotProduct(Dir, Shown) < FMath::Cos(FMath::DegreesToRadians(SunStep))) { Shown = Dir; L->SetWorldRotation((-Dir).Rotation()); } };
	Turn(Sun, Sky.GetSunDir(), SunShown); Turn(Moon, Sky.GetMoonDir(), MoonShown);
	if ((SlowTimer -= DeltaTime) <= 0) { SlowTimer = .1f; Grade(Sky); }
	// The clock has jumped, mostly from day to night behind a short fade: without this the streets stay white with the light of the day for several seconds
	if (JumpLeft > 0.f)
	{
		const float Was = JumpLeft; JumpLeft -= DeltaTime; FPostProcessSettings& S = Post->Settings; S.bOverride_LumenSceneLightingUpdateSpeed = S.bOverride_LumenFinalGatherLightingUpdateSpeed = JumpLeft > 0.f; S.LumenSceneLightingUpdateSpeed = S.LumenFinalGatherLightingUpdateSpeed = 4.f;
		if (JumpLeft < JumpTime - 2.7f) RenewLight(false);
		if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0)) for (const float Cut : { JumpTime, JumpTime - .35f, JumpTime - .8f, JumpTime - 1.3f }) if (Was >= Cut && JumpLeft < Cut) M->SetGameCameraCutThisFrame();
	}
	const float F = Sky.GetLightning(); if (F > .01f) { FlashLight->SetVisibility(true); FlashLight->SetIntensity(F * FMath::Lerp(2500.f, 90.f, Sky.GetNight())); } else if (FlashLight->IsVisible()) FlashLight->SetVisibility(false);
	if (Bolt && Bolt->IsVisible()) { BoltAge += DeltaTime; BoltMaterial->SetScalarParameterValue(TEXT("Flash"), F * FMath::Lerp(1.f, .02f, Sky.GetNight())); if (BoltAge > .55f) Bolt->SetVisibility(false); }
	if (Dome) Dome->SetWorldLocation(Eye);
	TickRooms(DeltaTime);

	const bool bRain = Sky.GetRain() > .01f, bSoon = bRain || Sky.GetAir().Rain > .01f, bLitter = !bRain && LitterMesh; UpdateRoofs(Eye, bSoon);
	for (UStaticMeshComponent* C : { RainMesh.Get(), SplashMesh.Get() }) if (C) { C->SetVisibility(bRain); if (bRain) C->SetWorldLocation(Eye); }
	if (LitterMesh) { LitterMesh->SetVisibility(bLitter); if (bLitter) LitterMesh->SetWorldLocation(Eye); }
	if (GullMesh) GullMesh->SetVisibility(Sky.GetNight() < .8f && Sky.GetRain() < .4f && Eye.Y < 5000);
	const bool bUnder = USunsetSky::DistanceToShore(Eye) > 0 && Eye.Z < Sky.GetWaterHeight(Eye) - 4.f; if (UnderWater->bEnabled != bUnder) { UnderWater->bEnabled = bUnder; UnderWater->BlendWeight = bUnder ? 1.f : 0.f; }
}

void ASunsetSkyRig::UpdateRoofs(const FVector& Eye, bool bRaining)
{
	if (!RoofMap) return; const FIntPoint C(FMath::FloorToInt(Eye.X / RoofCell), FMath::FloorToInt(Eye.Y / RoofCell)); int32 Traces = bRaining ? 48 : 6; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetRoofs), false);
	const auto Trace = [&](int32 I)
	{
		// the world cell that this texel stands for now: the one nearest to the camera
		const auto Near = [](int32 Slot, int32 Mid) { const int32 D = ((Slot - Mid) % RoofN + RoofN) % RoofN; return Mid + (D >= RoofN / 2 ? D - RoofN : D); };
		const FIntPoint K(Near(I % RoofN, C.X), Near(I / RoofN, C.Y)); const FVector P((K.X + .5) * RoofCell, (K.Y + .5) * RoofCell, 0); FHitResult H;
		const float Z = GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Eye.Z + 12000), FVector(P.X, P.Y, Eye.Z - 2500), ECC_Visibility, Q) ? H.ImpactPoint.Z : -1e6f;
		if (RoofKeys[I] != K || FMath::Abs(Roofs[I] - Z) > 1.f) { Roofs[I] = Z; bRoofsDirty = true; } RoofKeys[I] = K; --Traces;
	};
	for (int32 Look_ = 0; Look_ < 1024 && Traces > 0; ++Look_)		// first the cells that came into range, else refresh one by one
	{
		RoofCursor = (RoofCursor + 1) % (RoofN * RoofN); const auto Off = [](int32 K, int32 Mid) { const int32 D = K - Mid; return D < -RoofN / 2 || D >= RoofN / 2; };
		if (Off(RoofKeys[RoofCursor].X, C.X) || Off(RoofKeys[RoofCursor].Y, C.Y) || Look_ % 256 == 0) Trace(RoofCursor);
	}
	RoofUpload -= GetWorld()->GetDeltaSeconds(); if (!bRoofsDirty || RoofUpload > 0) return; RoofUpload = .1f; bRoofsDirty = false; if (!RoofMap->GetResource()) return;		// without a GPU nobody would take the copy and free it: 160 kB a second
	static const FUpdateTextureRegion2D Region(0, 0, 0, 0, RoofN, RoofN); uint8* Copy = static_cast<uint8*>(FMemory::Malloc(Roofs.Num() * sizeof(float))); FMemory::Memcpy(Copy, Roofs.GetData(), Roofs.Num() * sizeof(float));
	RoofMap->UpdateTextureRegions(0, 1, &Region, RoofN * sizeof(float), sizeof(float), Copy, [](uint8* D, const FUpdateTextureRegion2D*) { FMemory::Free(D); });
	if (const USunsetSky* Sky = USunsetSky::Get(this)) if (UMaterialParameterCollectionInstance* P = Sky->GetParameters()) P->SetVectorParameterValue(TEXT("RainMap"), FLinearColor(RoofCell / 100.f, 0, 0, 0));
}

void ASunsetSkyRig::ShowBolt(const FVector& Where, int32 Kind, float Yaw)
{
	if (!Bolt) return; if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Sunset/World/Meshes/SM_Bolt_%d.SM_Bolt_%d"), Kind, Kind))) Bolt->SetStaticMesh(M);
	Bolt->SetWorldLocationAndRotation(Where, FRotator(0, Yaw, 0)); Bolt->SetVisibility(true); BoltAge = 0;
	FlashLight->SetWorldRotation((GetWorld()->GetFirstPlayerController() ? (GetWorld()->GetFirstPlayerController()->PlayerCameraManager->GetCameraLocation() - (Where + FVector(0, 0, 90000))).Rotation() : FRotator(-50, 0, 0)));
}
