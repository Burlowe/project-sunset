#include "World/SunsetLamps.h"
#include "Sunset.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "World/SunsetSky.h"

CSV_DECLARE_CATEGORY_EXTERN(SunsetWorld);

static TAutoConsoleVariable<int32> CVarLampShadows(TEXT("sunset.LampShadows"), 10, TEXT("How many of the nearest lamps cast shadows."));
static TAutoConsoleVariable<float> CVarLampReach(TEXT("sunset.LampDistance"), 170.f, TEXT("Metres around the camera in which lamps are real lights."));

/** The usual lamp of each kind: colour, lumens, reach cm, half cone, halo size and strength. Night exposure is about EV 2, so 0.1 nits is dark and 7 nits is white. */
struct FLampKindLook { FLinearColor Color; float Lumens, Radius, Cone, Glow; };
static const FLampKindLook LampKinds[] =
{
	/* Road    */ { FLinearColor(1.f, .72f, .45f), 16000.f, 3600.f, 69.f, 1.f },
	/* Path    */ { FLinearColor(1.f, .74f, .48f), 3200.f, 1700.f, 180.f, .55f },
	/* Neon    */ { FLinearColor(1.f, .16f, .52f), 900.f, 900.f, 180.f, .25f },
	/* Wall    */ { FLinearColor(1.f, .68f, .38f), 700.f, 750.f, 80.f, .22f },
	/* Flood   */ { FLinearColor(1.f, .90f, .76f), 14000.f, 2600.f, 55.f, 1.1f },
	/* Festoon */ { FLinearColor(1.f, .66f, .32f), 450.f, 650.f, 180.f, .15f },
};
namespace LampRules
{
	// Where the light sits on a street lamp when the plan only gives the foot of the post. The lamp model should match: arm along its yaw
	constexpr float RoadHeight = 652.f, RoadArm = 205.f, PathHeight = 332.f;
	constexpr float DuskSpread = 14.f, DawnSpread = 6.f;		// seconds until the last lamp has switched
	constexpr float ShadowReach = 4500.f;
	constexpr int32 MaxLights = 150;
}

ASunsetNightLight::ASunsetNightLight()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable);
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); Mesh->SetupAttachment(RootComponent); Mesh->SetMobility(EComponentMobility::Movable); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
void ASunsetNightLight::BeginPlay() { Super::BeginPlay(); if (USunsetLamps* L = USunsetLamps::Get(this)) LampId = L->AddLamp(GetActorTransform(), Spec, Mesh->GetStaticMesh() ? Mesh.Get() : nullptr, EmissiveParameter); }
void ASunsetNightLight::EndPlay(const EEndPlayReason::Type Reason) { if (USunsetLamps* L = USunsetLamps::Get(this)) L->RemoveLamp(LampId); Super::EndPlay(Reason); }

ASunsetLampRig::ASunsetLampRig()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable);
	const auto Make = [this](const TCHAR* Name) { auto* C = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name); C->SetupAttachment(RootComponent); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetCanEverAffectNavigation(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; return C; };
	Glow = Make(TEXT("Glow")); Glow->NumCustomDataFloats = 4; Glow->BoundsScale = 3.f; Posts = Make(TEXT("Posts")); Posts->SetCastShadow(true); Insects = Make(TEXT("Insects")); Insects->BoundsScale = 2.f; Insects->SetCullDistances(2000, 2600);
}

USunsetLamps* USunsetLamps::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr; return World ? World->GetSubsystem<USunsetLamps>() : nullptr;
}

void USunsetLamps::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld()) return;
	FActorSpawnParameters S; S.ObjectFlags |= RF_Transient; if (!Rig) Rig = InWorld.SpawnActor<ASunsetLampRig>(S);
	const auto Dress = [](UInstancedStaticMeshComponent* C, const TCHAR* Mesh, const TCHAR* Mat) { UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Mesh); UMaterialInterface* X = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Sunset/World/%s.%s"), Mat, Mat)); if (M && X) { C->SetStaticMesh(M); C->SetMaterial(0, X); } else UE_LOG(LogSunset, Warning, TEXT("Lamps: %s or %s is missing"), Mesh, Mat); };
	Dress(Rig->Glow, TEXT("/Game/Sunset/World/Meshes/SM_Card.SM_Card"), TEXT("M_LampGlow")); Dress(Rig->Posts, TEXT("/Game/Sunset/World/Meshes/SM_Post.SM_Post"), TEXT("M_LampBody")); Dress(Rig->Insects, TEXT("/Game/Sunset/World/Meshes/SM_Insects.SM_Insects"), TEXT("M_Insects"));
	ReadLevel();
	const USunsetSky* Sky = USunsetSky::Get(this); bWereOn = Sky && Sky->LampsOn(); for (FLamp& L : Lamps) { L.bOn = bWereOn || L.Spec.bAlwaysOn; L.Level = L.bOn ? 1.f : 0.f; }
	UE_LOG(LogSunset, Display, TEXT("Lamps: %d"), Lamps.Num());
}

/** "Lumens=900" style words in tags. */
static FSunsetLampSpec LampFromTags(const TArray<FName>& Tags, FVector& OutOffset)
{
	FSunsetLampSpec S; OutOffset = FVector::ZeroVector;
	for (const FName& Tag : Tags)
	{
		FString K, V; if (!Tag.ToString().Split(TEXT("="), &K, &V)) continue;
		if (K == TEXT("Kind")) { const int64 E = StaticEnum<ESunsetLamp>()->GetValueByNameString(V); if (E != INDEX_NONE) S.Kind = ESunsetLamp(E); }
		else if (K == TEXT("Flicker")) { const int64 E = StaticEnum<ESunsetFlicker>()->GetValueByNameString(V); if (E != INDEX_NONE) S.Flicker = ESunsetFlicker(E); }
		else if (K == TEXT("Color")) { S.Color = FLinearColor(FColor::FromHex(V)); S.Color.A = 1; }
		else if (K == TEXT("Lumens")) S.Lumens = FCString::Atof(*V); else if (K == TEXT("Radius")) S.Radius = FCString::Atof(*V); else if (K == TEXT("Cone")) S.Cone = FCString::Atof(*V); else if (K == TEXT("Length")) S.Length = FCString::Atof(*V);
		else if (K == TEXT("Glow")) S.bGlow = V != TEXT("0"); else if (K == TEXT("AlwaysOn")) S.bAlwaysOn = V != TEXT("0");
		else if (K == TEXT("Offset")) { TArray<FString> P; V.ParseIntoArray(P, TEXT(",")); if (P.Num() == 3) OutOffset = FVector(FCString::Atod(*P[0]), FCString::Atod(*P[1]), FCString::Atod(*P[2])); }
	}
	return S;
}

void USunsetLamps::ReadLevel()
{
	UWorld* World = GetWorld(); bool bGreybox = false; const FName Tag(TEXT("NightLight"));
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->GetClass()->IsChildOf(ASunsetNightLight::StaticClass())) continue;
		FVector Off; TInlineComponentArray<UStaticMeshComponent*> Meshes(*It); for (UStaticMeshComponent* C : Meshes) bGreybox |= C->GetStaticMesh() && C->GetStaticMesh()->GetName() == TEXT("GB_Slabs");
		if (It->ActorHasTag(Tag)) { const FSunsetLampSpec S = LampFromTags(It->Tags, Off); AddLamp(FTransform(Off) * It->GetActorTransform(), S, Meshes.Num() ? Meshes[0] : nullptr, TEXT("Glow")); }
		else for (UStaticMeshComponent* C : Meshes) if (C->ComponentHasTag(Tag))
		{
			const FSunsetLampSpec S = LampFromTags(C->ComponentTags, Off);
			if (const UInstancedStaticMeshComponent* I = Cast<UInstancedStaticMeshComponent>(C)) for (int32 N = 0; N < I->GetInstanceCount(); ++N) { FTransform T; I->GetInstanceTransform(N, T, true); T.SetScale3D(FVector::OneVector); AddLamp(FTransform(Off) * T, S); }
			else AddLamp(FTransform(Off) * C->GetComponentTransform(), S, C, TEXT("Glow"));
		}
	}
	// Content/Data/night_lights.json: [{"p":[m,m,m],"yaw":0,"pitch":-90,"kind":"Neon","color":"FF3080","lumens":900,"radius":8,"cone":180,"length":2,"flicker":"Neon"}, ...]
	FString Text; TArray<TSharedPtr<FJsonValue>> Rows;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/night_lights.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Rows)) for (const auto& V : Rows)
	{
		const TSharedPtr<FJsonObject> O = V->AsObject(); const TArray<TSharedPtr<FJsonValue>>* P; if (!O || !O->TryGetArrayField(TEXT("p"), P) || P->Num() < 3) continue;
		const auto Num = [&O](const TCHAR* K, double D = 0) { O->TryGetNumberField(K, D); return D; }; const auto Str = [&O](const TCHAR* K) { FString S; O->TryGetStringField(K, S); return S; };
		TArray<FName> Words; for (const TCHAR* K : { TEXT("Kind"), TEXT("Color"), TEXT("Flicker") }) if (const FString S = Str(*FString(K).ToLower()); !S.IsEmpty()) Words.Add(*FString::Printf(TEXT("%s=%s"), K, *S));
		FVector Off; FSunsetLampSpec S = LampFromTags(Words, Off); S.Lumens = Num(TEXT("lumens")); S.Radius = Num(TEXT("radius")) * 100; S.Cone = Num(TEXT("cone")); S.Length = Num(TEXT("length")) * 100; O->TryGetBoolField(TEXT("glow"), S.bGlow); O->TryGetBoolField(TEXT("always_on"), S.bAlwaysOn);
		AddLamp(FTransform(FRotator(Num(TEXT("pitch"), -90), Num(TEXT("yaw")), 0), FVector((*P)[0]->AsNumber(), (*P)[1]->AsNumber(), (*P)[2]->AsNumber()) * 100), S);
	}
	const USunsetCity* City = USunsetCity::Get(this); if (!City) return; const bool bDress = !World->GetMapName().Contains(TEXT("TestMap")); if (!bDress) return;
	for (const FSunsetSpot& L : City->StreetLights)
	{
		const FVector P = L.Transform.GetLocation(); const bool bFoot = P.Z < 200, bRoad = L.Kind == TEXT("road"), bNeon = L.Kind == TEXT("neon"); FSunsetLampSpec S; S.Kind = bRoad ? ESunsetLamp::Road : bNeon ? ESunsetLamp::Neon : ESunsetLamp::Path;
		const FVector Fwd = L.Transform.GetUnitAxis(EAxis::X), Head = !bFoot ? P : bRoad ? P + Fwd * LampRules::RoadArm + FVector(0, 0, LampRules::RoadHeight) : P + FVector(0, 0, LampRules::PathHeight);
		AddLamp(FTransform((FVector(0, 0, -1) + Fwd * (bRoad ? .16 : 0.)).Rotation(), Head), S);
		if (bGreybox && bFoot) { const float H = bRoad ? LampRules::RoadHeight : LampRules::PathHeight; Rig->Posts->AddInstance(FTransform(FRotator::ZeroRotator, P + FVector(0, 0, H / 2), FVector(bRoad ? .16 : .11, bRoad ? .16 : .11, H / 100)), true); if (bRoad) Rig->Posts->AddInstance(FTransform(FRotationMatrix::MakeFromZ(Fwd).ToQuat(), P + Fwd * LampRules::RoadArm * .5 + FVector(0, 0, H + 8), FVector(.09, .09, LampRules::RoadArm / 100)), true); }
	}
}

int32 USunsetLamps::AddLamp(const FTransform& At, const FSunsetLampSpec& Spec, UMeshComponent* EmissiveMesh, FName EmissiveParameter)
{
	FLamp L; L.At = At; L.At.SetScale3D(FVector::OneVector); L.Spec = Spec; const FLampKindLook& K = LampKinds[int32(Spec.Kind)];
	if (L.Spec.Color.A <= 0 && L.Spec.Color.R + L.Spec.Color.G + L.Spec.Color.B <= 0) L.Spec.Color = K.Color; if (L.Spec.Lumens <= 0) L.Spec.Lumens = K.Lumens; if (L.Spec.Radius <= 0) L.Spec.Radius = K.Radius; if (L.Spec.Cone <= 0) L.Spec.Cone = K.Cone;
	const uint32 H = GetTypeHash(FIntVector(At.GetLocation() / 10)); L.Phase = (H % 9973) / 9973.f; L.Delay = FMath::Square((H / 9973 % 997) / 997.f); L.Mesh = EmissiveMesh; L.Parameter = EmissiveParameter;
	if (!Rig && GetWorld()) { FActorSpawnParameters S; S.ObjectFlags |= RF_Transient; Rig = GetWorld()->SpawnActor<ASunsetLampRig>(S); }
	if (Spec.bGlow && Rig) L.Glow = Rig->Glow->AddInstance(FTransform(FQuat::Identity, At.GetLocation(), FVector(1.2)), true);
	if (Rig && (Spec.Kind == ESunsetLamp::Path || (Spec.Kind == ESunsetLamp::Road && L.Phase < .3f))) Rig->Insects->AddInstance(FTransform(At.GetLocation()), true);
	return Lamps.Add(MoveTemp(L));
}
void USunsetLamps::RemoveLamp(int32 Id) { if (!Lamps.IsValidIndex(Id)) return; FLamp& L = Lamps[Id]; L.bUsed = false; L.Level = 0; L.Mesh = nullptr; Show(L, 0); if (ULocalLightComponent* C = L.Light.Get()) { C->SetVisibility(false); (C->IsA<USpotLightComponent>() ? FreeSpots : FreePoints).Add(C); L.Light = nullptr; } }
void USunsetLamps::SetLampBroken(int32 Id, bool bBroken) { if (Lamps.IsValidIndex(Id)) { Lamps[Id].bBroken = bBroken; Changing.AddUnique(Id); } }
int32 USunsetLamps::NumAlwaysOn() const { int32 N = 0; for (const FLamp& L : Lamps) N += L.bUsed && L.Spec.bAlwaysOn; return N; }
int32 USunsetLamps::NumLit() const { int32 N = 0; for (const FLamp& L : Lamps) N += L.bUsed && L.Level > .5f; return N; }
int32 USunsetLamps::NearestLamp(const FVector& To, float MaxDistance, FVector* OutPosition) const
{
	int32 Best = INDEX_NONE; double D = FMath::Square(double(MaxDistance));
	for (int32 I = 0; I < Lamps.Num(); ++I) if (Lamps[I].bUsed && !Lamps[I].bBroken) if (const double E = FVector::DistSquared(Lamps[I].At.GetLocation(), To); E < D) { D = E; Best = I; }
	if (Best != INDEX_NONE && OutPosition) *OutPosition = Lamps[Best].At.GetLocation(); return Best;
}

ULocalLightComponent* USunsetLamps::MakeLight(const FLamp& L)
{
	const bool bSpot = L.Spec.Cone < 89.f; auto& Free = bSpot ? FreeSpots : FreePoints; ULocalLightComponent* C = nullptr; while (Free.Num() && !C) C = Free.Pop().Get();
	if (!C)
	{
		C = bSpot ? static_cast<ULocalLightComponent*>(NewObject<USpotLightComponent>(Rig)) : NewObject<UPointLightComponent>(Rig); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Rig->GetRootComponent()); C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true);
		C->IntensityUnits = ELightUnits::Lumens; C->CastShadows = false; C->bAffectTranslucentLighting = true; C->VolumetricScatteringIntensity = 1.6f; C->bUseTemperature = false; C->SetVisibility(false); C->RegisterComponent();
	}
	C->SetWorldTransform(L.At); C->SetAttenuationRadius(L.Spec.Radius); C->SetLightColor(L.Spec.Color, false); const float Far = CVarLampReach.GetValueOnGameThread() * 100; C->SetMaxDrawDistance(Far); C->SetMaxDistanceFadeRange(Far * .25f);
	if (USpotLightComponent* S = Cast<USpotLightComponent>(C)) { S->SetOuterConeAngle(L.Spec.Cone); S->SetInnerConeAngle(L.Spec.Cone * .45f); }
	if (UPointLightComponent* P = Cast<UPointLightComponent>(C)) { P->SetSourceRadius(L.Spec.Kind == ESunsetLamp::Road ? 14.f : 9.f); P->SetSourceLength(L.Spec.Length); }
	return C;
}

void USunsetLamps::Show(FLamp& L, float Time)
{
	float V = L.bUsed ? L.Level : 0.f;
	if (V > 0) switch (L.Spec.Flicker)
	{
	case ESunsetFlicker::Neon:   { const float A = FMath::Frac(Time * .083f + L.Phase); if (A > .955f) V *= FMath::Frac(A * 911.f) > .45f ? .15f : 1.f; break; }
	case ESunsetFlicker::Broken: { const float A = FMath::Frac(Time * .061f + L.Phase); V *= A < .55f ? 1.f : A < .7f ? (FMath::Frac(A * 377.f) > .5f ? .9f : .05f) : A < .92f ? .02f : .35f; break; }
	case ESunsetFlicker::Fire:   V *= .8f + .12f * FMath::Sin(Time * 11.f + L.Phase * 50) + .08f * FMath::Sin(Time * 23.7f + L.Phase * 90); break;
	case ESunsetFlicker::Pulse:  V *= .55f + .45f * FMath::Sin(Time * 2.1f + L.Phase * 6.28f); break;
	default: break;
	}
	if (FMath::Abs(V - L.Shown) < .004f) return; L.Shown = V;
	if (ULocalLightComponent* C = L.Light.Get()) { C->SetIntensity(L.Spec.Lumens * V); C->SetVisibility(V > .002f); }
	if (L.Glow != INDEX_NONE && Rig) { const FLinearColor C = L.Spec.Color * LampKinds[int32(L.Spec.Kind)].Glow; const float D[4] = { V, C.R, C.G, C.B }; Rig->Glow->SetCustomData(L.Glow, D, true); }
	if (UMeshComponent* M = L.Mesh.Get()) M->SetScalarParameterValueOnMaterials(L.Parameter, V);
}

void USunsetLamps::SortNear(const FVector& Eye)
{
	struct FNear { int32 I; float D; }; static TArray<FNear> All; All.Reset(); const float Far = CVarLampReach.GetValueOnGameThread() * 100;
	for (int32 I = 0; I < Lamps.Num(); ++I) if (Lamps[I].bUsed && (Lamps[I].Level > 0 || Lamps[I].bOn)) if (const float D = FVector::Dist(Lamps[I].At.GetLocation(), Eye); D < Far) All.Add({ I, D / FMath::Lerp(.45f, 1.f, FMath::Sqrt(FMath::Min(1.f, Lamps[I].Spec.Lumens / 5000.f))) });	// a street lamp far away shows more than a porch lamp near by
	All.Sort([](const FNear& A, const FNear& B) { return A.D < B.D; }); if (All.Num() > LampRules::MaxLights) All.SetNum(LampRules::MaxLights, EAllowShrinking::No);
	static TSet<int32> Keep; Keep.Reset(); for (const FNear& N : All) Keep.Add(N.I);
	for (int32 I : Near) if (!Keep.Contains(I)) { FLamp& L = Lamps[I]; if (ULocalLightComponent* C = L.Light.Get()) { C->SetVisibility(false); if (L.bShadow) C->SetCastShadows(false); (C->IsA<USpotLightComponent>() ? FreeSpots : FreePoints).Add(C); } L.Light = nullptr; L.bShadow = false; }
	Near.Reset(); ActiveShadows = 0; const int32 MaxShadows = FMath::Min(CVarLampShadows.GetValueOnGameThread(), USunsetSettings::Get()->Quality >= 3 ? 1000 : 1 + 2 * USunsetSettings::Get()->Quality); const float Time = GetWorld()->GetTimeSeconds();
	for (const FNear& N : All)
	{
		FLamp& L = Lamps[N.I]; Near.Add(N.I); if (!L.Light.IsValid()) { L.Light = MakeLight(L); L.Shown = -1; Show(L, Time); }
		// a lamp keeps its shadow a little longer than it needs to get one, so none blinks at the border
		const bool bWant = L.Spec.Kind != ESunsetLamp::Festoon && ActiveShadows < MaxShadows && N.D < LampRules::ShadowReach * (L.bShadow ? 1.15f : 1.f); if (bWant) ++ActiveShadows;
		if (bWant != L.bShadow) { L.bShadow = bWant; L.Light->SetCastShadows(bWant); }
	}
	ActiveLights = Near.Num();
}

void USunsetLamps::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Lamps");
	Super::Tick(DeltaTime); CSV_SCOPED_TIMING_STAT(SunsetWorld, Lamps); const USunsetSky* Sky = USunsetSky::Get(this); if (!Sky || !Rig || !Lamps.Num()) return;
	const float Time = GetWorld()->GetTimeSeconds(); const bool bOn = Sky->LampsOn();
	if (bOn != bWereOn) { bWereOn = bOn; OnSince = Time; }
	const float Age = Time - OnSince, Spread = bOn ? LampRules::DuskSpread : LampRules::DawnSpread;
	if (Age < Spread + 4.f) for (int32 I = 0; I < Lamps.Num(); ++I) if (FLamp& L = Lamps[I]; L.bUsed) { const bool bWant = L.Spec.bAlwaysOn || (Age > L.Delay * Spread ? bOn : L.bOn); if (bWant != L.bOn) { L.bOn = bWant; Changing.AddUnique(I); } }
	for (int32 K = Changing.Num() - 1; K >= 0; --K)
	{
		FLamp& L = Lamps[Changing[K]]; const float To = L.bOn && !L.bBroken ? 1.f : 0.f; L.Level = FMath::FInterpConstantTo(L.Level, To, DeltaTime, To > 0 ? .9f : 3.f);
		if (To > 0 && L.Level < .5f && L.Spec.Kind == ESunsetLamp::Road) { const float Real = L.Level; L.Level *= FMath::Frac(Time * 9.f + L.Phase * 7) > .4f ? 1.f : .25f; Show(L, Time); L.Level = Real; } else Show(L, Time);	// old street lamps stutter when they start
		if (L.Level == To) Changing.RemoveAtSwap(K);
	}
	for (int32 I : Near) if (Lamps[I].Spec.Flicker != ESunsetFlicker::None) Show(Lamps[I], Time);
	Rig->Insects->SetVisibility(bOn && Sky->GetRain() < .1f);
	if ((Timer -= DeltaTime) > 0) return; Timer = .25f;
	if (Lamps[0].Shown < 0) for (FLamp& L : Lamps) Show(L, Time);
	if (const APlayerCameraManager* C = UGameplayStatics::GetPlayerCameraManager(this, 0)) SortNear(C->GetCameraLocation());
}
