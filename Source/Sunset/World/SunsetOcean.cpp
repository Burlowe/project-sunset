#include "World/SunsetOcean.h"
#include "Sunset.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Kismet/GameplayStatics.h"

namespace SunsetWater
{
	static float Hash(float N) { N = FMath::Frac(N * 0.1031f); N *= N + 33.33f; N *= N + N; return FMath::Frac(N); }
	static float Smooth(float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3 - 2 * T); }
	float Open(const FVector2f& W) { return 1 - Smooth(-200, 60, W.Y); }

	float Shore(const FVector2f& W)
	{
		const float X = W.X + 4.1f, C = FMath::Cos(PI * FMath::Clamp(X, -400.f, 400.f) / 540);
		const float A = FMath::Max(-268 + 5 * FMath::Sin(X / 47) + 3 * FMath::Sin(X / 19) - 17 * C - W.Y, W.Y - (279 - 6.2f * C)), N = FMath::Abs(W.X) - 352 - 6 * FMath::Sin(W.Y / 41);
		return A > 0 && N > 0 ? FMath::Sqrt(A * A + N * N) : FMath::Max(A, N);
	}

	FVector3f Waves(const FVector2f& W, float S, float T, float Sea)
	{
		struct FSwell { float X, Y, Z, W; }; static constexpr FSwell Q[6] = { {.10f, 41, .150f, 0}, {-.34f, 29, .110f, 2.1f}, {.42f, 19.7f, .075f, 4.4f}, {-.12f, 12.9f, .050f, 1.2f}, {.71f, 8.3f, .030f, 5.1f}, {-.62f, 5.7f, .020f, 3.3f} };	// angle from east, length, height, phase
		const float Shelter = Smooth(3, 95, S) * FMath::Lerp(.14f, 1.f, Open(W)) * Sea; FVector3f D(0);
		for (const FSwell& E : Q)
		{
			const float SX = FMath::Sin(E.X), SY = FMath::Cos(E.X), K = 2 * PI / E.Y, H = K * (SX * W.X + SY * W.Y) - FMath::Sqrt(9.81f * K) * T + E.W, A = E.Z * Shelter * FMath::Min(1.f, E.Y / 4 - .6f);
			D += FVector3f(SX * A * .8f * FMath::Cos(H), SY * A * .8f * FMath::Cos(H), A * FMath::Sin(H));
		}
		return D;
	}

	float Surf(const FVector2f& W, float S, float T, float Sea, float* OutFoam)
	{
		constexpr float P = 7.5f; if (OutFoam) *OutFoam = 0; const float O = FMath::Clamp(Open(W) * 1.6f - .5f, 0.f, 1.f); if (O <= 0 || S > 110 || S < -30) return 0;
		const float Wob = .24f * FMath::Sin(W.X / 61 + 1.3f) + .13f * FMath::Sin(W.X / 23 + 4) + .04f * FMath::Sin(W.X / 7.3f), F = T / P + 3 * (FMath::Sqrt(FMath::Max(S, 0.f) + 4) - 2) / P + Wob, N = FMath::FloorToFloat(F), X = F - N - .5f, R = Hash(N);
		const auto Along = [&](float H) { return FMath::Lerp(.5f, 1.f, H) * FMath::Lerp(.4f, 1.f, .5f + .5f * FMath::Sin(W.X / (31 + 30 * H) + H * 40)); };
		const float H = Along(R) * FMath::Lerp(.8f, 1.35f, FMath::Clamp(Sea - 1, 0.f, 1.f)), Broken = 1 - Smooth(13, 13 + 16 * H, S);
		const float Hump = X < 0 ? FMath::Exp(-X * X / .0022f) : FMath::Exp(-X * X / .014f), Env = (1 - Smooth(30, 95, S)) * FMath::Lerp(.22f, 1.f, Smooth(0, 21, S)) * Smooth(-6, 3, S);
		if (OutFoam) *OutFoam = O * Broken * Smooth(.22f, .5f, H) * Smooth(-2, 4, S) * FMath::Clamp(1.3f * FMath::Exp(-FMath::Square((X + .012f) / .045f)) + (X > 0 ? .85f * FMath::Exp(-X * 3.6f) : 0.f), 0.f, 1.f);
		const float G = T / P + Wob - .5f, M = FMath::FloorToFloat(G), E = G - M, Run = E < .26f ? FMath::Sin(E / .26f * HALF_PI) : FMath::Pow(FMath::Cos((E - .26f) / .74f * HALF_PI), 1.4f);
		return (.62f * H * Hump * Env + .20f * Along(Hash(M)) * Run * (1 - Smooth(0, 10, S))) * O;
	}

	float Height(const FVector& P, float Time, float Sea)
	{
		const FVector2f W(P.X / 100, P.Y / 100); FVector2f Q = W; FVector3f D(0);
		for (int32 I = 0; I < 3; ++I) { D = Waves(Q, Shore(Q), Time, Sea); Q = W - FVector2f(D.X, D.Y); }		// find the water that was pushed to this place
		return (Level + D.Z + Surf(Q, Shore(Q), Time, Sea)) * 100;
	}
}

ASunsetOcean::ASunsetOcean()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Surface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Surface")); RootComponent = Surface;
	Surface->SetMobility(EComponentMobility::Movable); Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision); Surface->SetCastShadow(false); Surface->bAffectDistanceFieldLighting = false; Surface->bAffectDynamicIndirectLighting = false; Surface->SetCanEverAffectNavigation(false); Surface->BoundsScale = 1.05f;
}

void ASunsetOcean::BeginPlay()
{
	Super::BeginPlay(); SetActorLocation(FVector(0, 0, SunsetWater::Level * 100));
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Sunset/World/Meshes/SM_OceanClip.SM_OceanClip")); UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/M_Ocean2.M_Ocean2"), nullptr, LOAD_NoWarn | LOAD_Quiet); if (!Mat) Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/M_Ocean.M_Ocean"));
	if (!M || !Mat) { UE_LOG(LogSunset, Warning, TEXT("Ocean assets are missing: run Tools/worldfx/assets_ue.py and materials_ue.py. A flat blue plane is used.")); M = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")); Surface->SetWorldScale3D(FVector(20000)); }
	Surface->SetStaticMesh(M); if (Mat) Surface->SetMaterial(0, Mat);
	bool bHasShore = false;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->ActorHasTag(TEXT("SunsetShore")) || (It->IsA<AStaticMeshActor>() && CastChecked<AStaticMeshActor>(*It)->GetStaticMeshComponent()->GetStaticMesh() && CastChecked<AStaticMeshActor>(*It)->GetStaticMeshComponent()->GetStaticMesh()->GetName() == TEXT("GB_Ground"))) { bHasShore = true; break; }
	if (!bHasShore && !GetWorld()->GetMapName().Contains(TEXT("TestMap"))) AddShore();
}

void ASunsetOcean::AddShore()
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Sunset/World/Meshes/SM_Shore.SM_Shore")); if (!M || Shore) return;
	Shore = NewObject<UStaticMeshComponent>(this, TEXT("Shore")); Shore->SetUsingAbsoluteLocation(true); Shore->SetStaticMesh(M); Shore->SetupAttachment(RootComponent); Shore->RegisterComponent();
	if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/World/M_Shore.M_Shore"))) Shore->SetMaterial(0, Mat);
}

void ASunsetOcean::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Ocean");
	Super::Tick(DeltaTime); const APlayerCameraManager* C = UGameplayStatics::GetPlayerCameraManager(this, 0); if (!C) return;
	// Steps of 16 m: the vertices of all near grids stay on the same world points, so the waves do not swim
	const FVector E = C->GetCameraLocation(), To(FMath::GridSnap(E.X, 1600.0), FMath::GridSnap(E.Y, 1600.0), SunsetWater::Level * 100);
	if (!To.Equals(GetActorLocation(), 1.0)) { SetActorLocation(To); Surface->ResetSceneVelocity(); }
}
