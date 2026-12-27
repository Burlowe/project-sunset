#include "Vehicles/SunsetVehicleFx.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

ASunsetVehicleFx::ASunsetVehicleFx()
{
	PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable);
}

UInstancedStaticMeshComponent* ASunsetVehicleFx::Make(const TCHAR* Name, const TCHAR* Mesh, const TCHAR* Material, int32 Floats)
{
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, Name); C->SetupAttachment(RootComponent); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(false); C->SetCanEverAffectNavigation(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh)); C->SetNumCustomDataFloats(Floats);
	const FString Path = FString(TEXT("/Game/Sunset/Vehicles/FX/")) + Material; if (FPackageName::DoesPackageExist(Path)) if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *Path)) C->SetMaterial(0, M); else C->SetVisibility(false); else C->SetVisibility(false);
	C->SetCullDistances(0, 22000); C->RegisterComponent(); return C;
}

void ASunsetVehicleFx::BeginPlay()
{
	Super::BeginPlay();
	PuffMesh = Make(TEXT("Puffs"), TEXT("/Engine/BasicShapes/Plane"), TEXT("M_SV_Puff"), 7); SparkMesh = Make(TEXT("Sparks"), TEXT("/Engine/BasicShapes/Plane"), TEXT("M_SV_Spark"), 1);
	ChipMesh = Make(TEXT("Chips"), TEXT("/Engine/BasicShapes/Cube"), TEXT("M_SV_Chip"), 4); SkidMesh = Make(TEXT("Skids"), TEXT("/Engine/BasicShapes/Plane"), TEXT("M_SV_Skid"), 4); PuffMesh->SetTranslucentSortPriority(5);
	Puffs.Reserve(MaxPuffs); Bits.Reserve(MaxBits); Tm.Reserve(MaxPuffs); Data.Reserve(MaxPuffs * 7); Order.Reserve(MaxPuffs);
	auto Fill = [](UInstancedStaticMeshComponent* C, int32 N) { TArray<FTransform> A; A.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), N); C->AddInstances(A, false, true); };
	Fill(PuffMesh, MaxPuffs); Fill(SparkMesh, MaxBits); Fill(ChipMesh, MaxBits);
}

void ASunsetVehicleFx::AddPuff(const FSunsetPuff& In)
{
	if (Puffs.Num() >= MaxPuffs) Puffs.RemoveAtSwap(FMath::RandHelper(Puffs.Num()), EAllowShrinking::No);
	FSunsetPuff P = In; P.Cell = FMath::RandHelper(4); P.Turn = FMath::FRand() * 360; P.TurnRate = FMath::FRandRange(-35.f, 35.f); P.Life *= FMath::FRandRange(.8f, 1.2f); Puffs.Add(P);
}

void ASunsetVehicleFx::Sparks(const FVector& At, const FVector& Dir, int32 Count, float Speed)
{
	for (int32 I = 0; I < Count && Bits.Num() < MaxBits; ++I)
	{
		FSunsetBit& B = Bits.AddDefaulted_GetRef(); B.bSpark = true; B.P = At; B.V = (Dir + FMath::VRand() * .7f + FVector(0, 0, .3f)) * Speed * FMath::FRandRange(.35f, 1.f); B.Life = FMath::FRandRange(.25f, .7f); B.Size = FVector(1.6f, 1, 1); B.Floor = At.Z - 60; B.Q = FQuat::Identity; B.Spin = FVector::ZeroVector;
	}
}

void ASunsetVehicleFx::Chips(const FVector& At, const FVector& Dir, int32 Count, const FLinearColor& Color, float Size, float Speed)
{
	FHitResult H; const float Floor = GetWorld()->LineTraceSingleByObjectType(H, At, At - FVector(0, 0, 400), FCollisionObjectQueryParams(ECC_WorldStatic)) ? H.ImpactPoint.Z : At.Z - 60;
	for (int32 I = 0; I < Count && Bits.Num() < MaxBits; ++I)
	{
		FSunsetBit& B = Bits.AddDefaulted_GetRef(); B.P = At + FMath::VRand() * 18; B.V = (Dir * .7f + FMath::VRand() * .7f + FVector(0, 0, .45f)) * Speed * FMath::FRandRange(.3f, 1.f); B.Life = FMath::FRandRange(3.f, 7.f); B.Size = FVector(FMath::FRandRange(.5f, 1.4f), FMath::FRandRange(.4f, 1.f), FMath::FRandRange(.08f, .25f)) * Size; B.Q = FQuat(FMath::VRand(), FMath::FRand() * 6); B.Spin = FMath::VRand() * 14; B.Floor = Floor + .6f; B.Color = Color;
	}
}

void ASunsetVehicleFx::Skid(const FVector& A, const FVector& B, const FVector& Normal, float Width, float S0, float S1, int32 Surface)
{
	const FVector D = B - A; const float Len = float(D.Size()); if (Len < 2 || !SkidMesh) return;
	const FVector Along = D / Len, N = (Normal - Along * (Normal | Along)).GetSafeNormal(); const FQuat Q = FRotationMatrix::MakeFromZY(N, Along).ToQuat();
	const FTransform T(Q, (A + B) * .5f + N * 1.1f, FVector(Width * .01f, (Len + 1.5f) * .01f, 1)); const float F[4] = { float(GetWorld()->GetTimeSeconds()), S0, S1, float(Surface) };
	int32 I = SkidNext; if (SkidMesh->GetInstanceCount() < MaxSkids) I = SkidMesh->AddInstance(T, true); else SkidMesh->UpdateInstanceTransform(I, T, true, false, true);
	SkidMesh->SetCustomData(I, MakeArrayView(F, 4), true); SkidNext = (I + 1) % MaxSkids; ++SkidTotal;
}

void ASunsetVehicleFx::Explosion(const FVector& At)
{
	for (int32 I = 0; I < 26; ++I) { FSunsetPuff P; P.P = At + FMath::VRand() * 80 + FVector(0, 0, 40); P.V = FMath::VRand() * FVector(620, 620, 420) + FVector(0, 0, 420); P.Life = FMath::FRandRange(.5f, 1.1f); P.Size0 = 130; P.Size1 = FMath::FRandRange(380.f, 620.f); P.Alpha = .95f; P.Heat = 1; P.Drag = 3.2f; P.Rise = 260; P.Color = FLinearColor(.05f, .045f, .04f); AddPuff(P); }
	for (int32 I = 0; I < 30; ++I) { FSunsetPuff P; P.P = At + FMath::VRand() * 130 + FVector(0, 0, 90); P.V = FMath::VRand() * 330 + FVector(0, 0, 330); P.Life = FMath::FRandRange(2.2f, 4.5f); P.Size0 = 160; P.Size1 = FMath::FRandRange(500.f, 850.f); P.Alpha = .8f; P.Heat = .35f; P.Drag = 1.8f; P.Rise = 190; P.Color = FLinearColor(.03f, .03f, .032f); AddPuff(P); }
	Sparks(At + FVector(0, 0, 60), FVector::UpVector, 60, 1500); Chips(At + FVector(0, 0, 60), FVector::UpVector, 40, FLinearColor(.02f, .02f, .02f), 9, 1100);
}

void ASunsetVehicleFx::Push(UInstancedStaticMeshComponent* C, int32 Count, int32& Last, int32 Floats)
{
	const int32 N = FMath::Max(Count, Last); if (!N || !C) return;		// also hides the ones that just ended
	const FVector Where = Count ? Tm[0].GetLocation() : FVector::ZeroVector; for (int32 I = Count; I < N; ++I) { Tm.Add(FTransform(FQuat::Identity, Where, FVector::ZeroVector)); Data.AddZeroed(Floats); }
	C->BatchUpdateInstancesTransforms(0, Tm, true, false, true); C->SetCustomData(0, N - 1, MakeArrayView(Data), true); Last = Count;
}

void ASunsetVehicleFx::Update(float Dt, const FVector& Eye)
{
	if (!PuffMesh) return;
	for (int32 I = Puffs.Num() - 1; I >= 0; --I)
	{
		FSunsetPuff& P = Puffs[I]; P.Age += Dt; if (P.Age >= P.Life) { Puffs.RemoveAtSwap(I, EAllowShrinking::No); continue; }
		P.V *= FMath::Exp(-P.Drag * Dt); P.V.Z += P.Rise * Dt; P.P += (P.V + FVector(-18, 32, 0)) * Dt; P.Turn += P.TurnRate * Dt; P.TurnRate *= FMath::Exp(-.6f * Dt);	// a light sea breeze
	}
	Order.Reset(); for (int32 I = 0; I < Puffs.Num(); ++I) Order.Emplace(-float(FVector::DistSquared(Puffs[I].P, Eye)), I); Order.Sort();	// far ones first
	Tm.Reset(); Data.Reset();
	for (const auto& O : Order)
	{
		const FSunsetPuff& P = Puffs[O.Value]; const float A = P.Age / P.Life, Size = FMath::Lerp(P.Size0, P.Size1, 1 - FMath::Square(1 - A)), Near = FMath::Clamp((FMath::Sqrt(-O.Key) - 60) / 160, 0.f, 1.f);
		const FVector N = (Eye - P.P).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector); FVector Upv = FVector::UpVector - N * N.Z; Upv = Upv.GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		// smoke must keep its lit side up: only a small tilt, fire turns freely
		const FQuat Q = FQuat(N, FMath::DegreesToRadians(P.Heat > .5f ? P.Turn : FMath::Sin(P.Turn * .0175f) * 28)) * FRotationMatrix::MakeFromZY(N, -Upv).ToQuat(); Tm.Add(FTransform(Q, P.P, FVector(Size * .01f)));
		const float Alpha = P.Alpha * FMath::Min(1.f, A * 9) * FMath::Square(1 - FMath::Max(0.f, (A - .25f) / .75f)) * Near; const float V[7] = { Alpha, P.Color.R, P.Color.G, P.Color.B, A * .8f, P.Heat * FMath::Pow(1 - A, 1.3f), (P.Cell + .1f) * .25f }; Data.Append(V, 7);
	}
	Push(PuffMesh, Order.Num(), LastPuffs, 7);

	for (int32 I = Bits.Num() - 1; I >= 0; --I)
	{
		FSunsetBit& B = Bits[I]; B.Age += Dt; if (B.Age >= B.Life) { Bits.RemoveAtSwap(I, EAllowShrinking::No); continue; }
		B.V.Z -= 980 * Dt; B.P += B.V * Dt; if (B.P.Z < B.Floor) { B.P.Z = B.Floor; B.V = FVector(B.V.X * .55f, B.V.Y * .55f, FMath::Abs(B.V.Z) > 60 ? FMath::Abs(B.V.Z) * .3f : 0); B.Spin *= .5f; }
		if (!B.Spin.IsNearlyZero(.1)) B.Q = FQuat(B.Spin.GetSafeNormal(), B.Spin.Size() * Dt) * B.Q;
	}
	for (int32 Kind = 0; Kind < 2; ++Kind)
	{
		Tm.Reset(); Data.Reset(); int32 N = 0;
		for (const FSunsetBit& B : Bits) if (B.bSpark == (Kind == 0))
		{
			++N; const float A = 1 - B.Age / B.Life;
			if (B.bSpark) { const FVector Dir = B.V.GetSafeNormal(), Face = (Eye - B.P).GetSafeNormal(), Z = (Face - Dir * (Face | Dir)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector); Tm.Add(FTransform(FRotationMatrix::MakeFromZY(Z, Dir).ToQuat(), B.P, FVector(.022f, FMath::Clamp(B.V.Size() * .00035f, .04f, .5f), 1))); Data.Add(A); }
			else { Tm.Add(FTransform(B.Q, B.P, B.Size * .01f * FMath::Min(1.f, A * 6))); const float V[4] = { 1, B.Color.R, B.Color.G, B.Color.B }; Data.Append(V, 4); }
		}
		if (Kind == 0) Push(SparkMesh, N, LastSparks, 1); else Push(ChipMesh, N, LastChips, 4);
	}
}
