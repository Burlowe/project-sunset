#include "AI/SunsetTrafficLights.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

const TArray<FSunsetSignalHead>& ASunsetTrafficLights::LoadHeads()
{
	static TArray<FSunsetSignalHead> Heads; static bool bRead = false; if (bRead) return Heads; bRead = true;
	FString Text; TSharedPtr<FJsonObject> Root; const TArray<TSharedPtr<FJsonValue>>* List = nullptr; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/city.json");
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root || !Root->TryGetArrayField(TEXT("signals"), List)) { UE_LOG(LogSunset, Warning, TEXT("No traffic lights in %s"), *Path); return Heads; }
	for (const auto& V : *List) { const TSharedPtr<FJsonObject> O = V->AsObject(); const auto& P = O->GetArrayField(TEXT("p")); Heads.Add({ int32(O->GetNumberField(TEXT("node"))), int32(O->GetNumberField(TEXT("phase"))), FVector(P[0]->AsNumber(), P[1]->AsNumber(), 0.15) * 100, float(O->GetNumberField(TEXT("yaw"))), float(O->GetNumberField(TEXT("arm"))) * 100 }); }
	return Heads;
}

ASunsetTrafficLights::ASunsetTrafficLights()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickInterval = 0.08f; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Movable);
}

UInstancedStaticMeshComponent* ASunsetTrafficLights::Add(UStaticMesh* Mesh, bool bSolid, bool bShadow, const FLinearColor* Plain, bool bLit)
{
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetStaticMesh(Mesh); C->SetCastShadow(bShadow); C->SetCanEverAffectNavigation(false); C->SetGenerateOverlapEvents(false);
	C->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); C->SetCollisionObjectType(ECC_WorldStatic); C->SetCollisionResponseToAllChannels(ECR_Block); C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	if (Plain) if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, bLit ? TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial") : TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"))) { UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(M, this); D->SetVectorParameterValue(TEXT("Color"), *Plain); C->SetMaterial(0, D); }
	C->RegisterComponent(); return C;
}

static const FVector Hidden3(0.0001f);

void ASunsetTrafficLights::BeginPlay()
{
	Super::BeginPlay(); const USunsetCity* City = USunsetCity::Get(this); const TArray<FSunsetSignalHead>& Heads = LoadHeads(); if (!City || !City->bLoaded || !Heads.Num()) { SetActorTickEnabled(false); return; }
	auto Asset = [](const FString& P) { return FPackageName::DoesPackageExist(P) ? LoadObject<UStaticMesh>(nullptr, *(P + TEXT(".") + FPackageName::GetShortName(P))) : nullptr; };
	UStaticMesh *Cube = Asset(TEXT("/Engine/BasicShapes/Cube")), *Pipe = Asset(TEXT("/Engine/BasicShapes/Cylinder")), *Pole = Asset(TEXT("/Game/Sunset/Props/SM_signal_pole")), *Arm = Asset(TEXT("/Game/Sunset/Props/SM_signal_arm")), *Head = Asset(TEXT("/Game/Sunset/Props/SM_signal_head")), *Ped = Asset(TEXT("/Game/Sunset/Props/SM_signal_ped"));
	const FLinearColor Steel(0.16f, 0.17f, 0.18f), Dark(0.012f, 0.013f, 0.014f), Lit[] = { FLinearColor(30, 0.9f, 0.5f), FLinearColor(26, 11, 0.4f), FLinearColor(0.7f, 24, 8) }, LitWalk[] = { FLinearColor(13, 15, 16), FLinearColor(24, 5, 0.3f), FLinearColor(0.01f, 0.01f, 0.01f) };
	bHeadMesh = Head != nullptr; bWalkMesh = Ped != nullptr;
	// one copy of the head per state: its lamp glows, the others are dark
	auto States = [&](UStaticMesh* Mesh, TArray<TObjectPtr<UInstancedStaticMeshComponent>>& Out, TArray<const TCHAR*> Slots, const FLinearColor* Colors)
	{
		for (int32 S = 0; S < 3; ++S)
		{
			if (!Mesh) { Out.Add(Add(S < 3 && Slots.Num() == 3 ? Pipe : Cube, false, false, &Colors[S], true)); continue; }
			UInstancedStaticMeshComponent* C = Add(Mesh, false, S == 0); Out.Add(C); C->SetCastShadow(true);
			for (int32 K = 0; K < Slots.Num(); ++K) { const int32 I = C->GetMaterialIndex(Slots[K]); if (I == INDEX_NONE || !C->GetMaterial(I)) continue; UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(C->GetMaterial(I), this); D->SetScalarParameterValue(TEXT("Glow"), K == S ? 1.f : 0.f); if (K != S) { FLinearColor Tint = FLinearColor::White; D->GetVectorParameterValue(FName(TEXT("Tint")), Tint); D->SetVectorParameterValue(TEXT("Tint"), Tint * 0.12f); } C->SetMaterial(I, D); }		// a lamp that is off is a dark lens, also in the sun
		}
	};
	States(Head, HeadBy, { TEXT("Signal_Red"), TEXT("Signal_Yellow"), TEXT("Signal_Green") }, Lit); States(Ped, WalkBy, { TEXT("Signal_Walk"), TEXT("Signal_DontWalk") }, LitWalk);
	UInstancedStaticMeshComponent *Poles = Pole ? Add(Pole, true, true) : nullptr, *Arms = Arm ? Add(Arm, false, true) : nullptr, *Pipes = !Pole || !Arm ? Add(Pipe, !Pole, true, &Steel) : nullptr, *Boxes = !Head || !Ped ? Add(Cube, false, true, &Dark) : nullptr;
	for (const FSunsetSignalHead& S : Heads)
	{
		const FTransform T(FRotator(0, S.Yaw, 0), S.Pos); const float Long = S.Arm / 700; FLamp L; L.Node = S.Node; L.Phase = S.Phase;
		if (Poles) Poles->AddInstance(FTransform(FRotator(0, 180, 0)) * T, true); else Pipes->AddInstance(FTransform(FQuat::Identity, FVector(0, 0, 300), FVector(0.2f, 0.2f, 6)) * T, true);		// the push button looks at the pavement
		if (Arms) Arms->AddInstance(FTransform(FRotator(0, 90, 0), FVector(0, 0, 575), FVector(Long, 1, 1)) * T, true); else Pipes->AddInstance(FTransform(FRotator(0, 0, 90), FVector(0, S.Arm * 0.5f, 590), FVector(0.13f, 0.13f, S.Arm / 100)) * T, true);
		for (const FVector& P : { FVector(0, 650 * Long, 604.8f), FVector(0, 330 * Long, 596.6f), FVector(0, 0, 335) }) { L.At.Add(FTransform(P) * T); if (!Head) Boxes->AddInstance(FTransform(FQuat::Identity, P + FVector(14, 0, 0), FVector(0.2f, 0.36f, 1.1f)) * T, true); }
		Masts.Add(MoveTemp(L));
	}
	for (const FSunsetWalkEdge& W : City->WalkEdges)
	{
		if (!W.bCrossing || W.SignalNode == INDEX_NONE) continue;
		for (int32 E = 0; E < 2; ++E)		// on the mast at that corner, looking over the street
		{
			const FVector A = City->WalkNodes[E ? W.B : W.A].Pos, B = City->WalkNodes[E ? W.A : W.B].Pos, D = (B - A).GetSafeNormal2D(); FVector P = A + D * 60; float Best = 400;
			for (const FSunsetSignalHead& S : Heads) if (const float Q = float(FVector::Dist2D(S.Pos, A)); Q < Best) { Best = Q; P = S.Pos; }
			if (Best >= 400) { P.Z = 15; if (Pipes) Pipes->AddInstance(FTransform(FQuat::Identity, P + FVector(0, 0, 130), FVector(0.09f, 0.09f, 2.6f)), true); else Poles->AddInstance(FTransform(D.Rotation(), P, FVector(0.7f, 0.7f, 0.5f)), true); }
			FLamp L; L.Node = W.SignalNode; L.Phase = W.SignalPhase; const FTransform T(D.Rotation(), P + FVector(0, 0, 222)); L.At.Add(T); if (!Ped) Boxes->AddInstance(FTransform(FQuat::Identity, FVector(20, 0, 0), FVector(0.18f, 0.36f, 0.72f)) * T, true); Walks.Add(MoveTemp(L));
		}
	}
	auto Fill = [](TArray<FLamp>& Of, TArray<TObjectPtr<UInstancedStaticMeshComponent>>& By) { for (FLamp& L : Of) { L.First = By[0]->GetInstanceCount(); for (const FTransform& T : L.At) for (auto& C : By) C->AddInstance(FTransform(T.GetRotation(), T.GetLocation(), Hidden3), true); } };
	Fill(Masts, HeadBy); Fill(Walks, WalkBy); Tick(0.f);
}

void ASunsetTrafficLights::Show(FLamp& L, int32 State, TArray<TObjectPtr<UInstancedStaticMeshComponent>>& Of, const FVector* Offsets)
{
	L.State = State; static const FQuat Flat = FRotator(90, 0, 0).Quaternion();
	for (int32 S = 0; S < Of.Num(); ++S) for (int32 K = 0; K < L.At.Num(); ++K)
	{
		FTransform T = L.At[K]; if (Offsets) T = FTransform(&Of == &HeadBy ? Flat : FQuat::Identity, Offsets[S], &Of == &HeadBy ? FVector(0.24f, 0.24f, 0.02f) : FVector(0.02f, 0.28f, 0.28f)) * T;
		if (S != State) T.SetScale3D(Hidden3); Of[S]->UpdateInstanceTransform(L.First + K, T, true, K + 1 == L.At.Num(), true);
	}
}

void ASunsetTrafficLights::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Signals");
	static const FVector HeadLens[] = { FVector(26, 0, 36), FVector(26, 0, 0), FVector(26, 0, -36) }, WalkLens[] = { FVector(30, 0, -18), FVector(30, 0, 18), FVector(30, 0, 18) };		// only for the simple shapes
	Super::Tick(DeltaTime); Clock += DeltaTime; const USunsetCity* City = USunsetCity::Get(this); const USunsetTraffic* Traffic = USunsetTraffic::Get(this); bool bYellow;
	for (FLamp& L : Masts) { const int32 P = City->SignalPhaseNow(L.Node, bYellow), S = P != L.Phase ? 0 : bYellow ? 1 : 2; if (S != L.State) Show(L, S, HeadBy, bHeadMesh ? nullptr : HeadLens); }
	for (FLamp& L : Walks)
	{
		const int32 P = City->SignalPhaseNow(L.Node, bYellow); int32 S = P == L.Phase && !bYellow ? 0 : 1; const float Age = Traffic ? Traffic->SignalAge(L.Node) : 0.f;		// 0 walk, 1 wait, 2 dark
		if (S == 0 && Age > City->Nodes[L.Node].GreenTime * 0.5f && Age < 90) S = 1 + (FMath::Frac(Clock * 1.1f) < 0.45f);		// blinking: do not start any more
		if (S != L.State) Show(L, S, WalkBy, bWalkMesh ? nullptr : WalkLens);
	}
}
