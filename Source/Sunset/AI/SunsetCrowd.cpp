#include "AI/SunsetCrowd.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficLights.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Player/SunsetCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetCrowd"

// ------------------------------------------------------------------ numbers that shape the feel (cm, seconds)
namespace Mob
{
	constexpr int32 Normal = 58;				// people around the player at Density 1 by day
	constexpr float SpawnNear = 3200, SpawnFar = 10500, SeenOk = 9000, RemoveAt = 13000;
	constexpr float PostNear = 9500, PostRemove = 12000, PostShare = 0.5f;
	constexpr float Tier0 = 2200, Tier1 = 5200, Tier2 = 9000;
	constexpr float BodyStays = 25;				// seconds a body stays at least
	constexpr float BumpSpeed = 240, KnockSpeed = 560;	// the player running into somebody: he stumbles, he falls
	constexpr float DeadlyKmh = 62;				// a hit at this speed always kills; about half of it is survived
}

// ------------------------------------------------------------------ what people say
static FText PickLine(ESunsetBark What, FRandomStream& Rng)
{
	static const TArray<FText> Lines[] = {
		/* Angry */		{ LOCTEXT("A1", "Önüne baksana be!"), LOCTEXT("A2", "Ehliyeti nereden aldın sen?"), LOCTEXT("A3", "Arabamın haline bak!"), LOCTEXT("A4", "Bunu sen ödeyeceksin!"), LOCTEXT("A5", "Hop hop hop! Nereye?"), LOCTEXT("A6", "Kör müsün kardeşim?"), LOCTEXT("A7", "Daha yeni yıkatmıştım!") },
		/* Scared */	{ LOCTEXT("S1", "İmdat!"), LOCTEXT("S2", "Kaçın, kaçın!"), LOCTEXT("S3", "Polisi arayın!"), LOCTEXT("S4", "Aman Tanrım!"), LOCTEXT("S5", "Uzak dur benden!"), LOCTEXT("S6", "Delirmiş bu!") },
		/* Bumped */	{ LOCTEXT("B1", "Yavaş ol!"), LOCTEXT("B2", "Pardon da, burada insan var."), LOCTEXT("B3", "Acelen ne?"), LOCTEXT("B4", "Kahvemi dökeceksin!"), LOCTEXT("B5", "Hey, dikkat etsene!") },
		/* Hurt */		{ LOCTEXT("H1", "Ah! Bacağım!"), LOCTEXT("H2", "Biri ambulans çağırsın!"), LOCTEXT("H3", "Off, belim..."), LOCTEXT("H4", "Ne vuruyorsun ya!") },
		/* Film */		{ LOCTEXT("F1", "Çekiyorum, çekiyorum!"), LOCTEXT("F2", "Bunu kimse inanmaz."), LOCTEXT("F3", "Canlı yayındayım!"), LOCTEXT("F4", "Kesin izlenme rekoru kırar.") },
		/* Robbed */	{ LOCTEXT("R1", "Arabam! Hırsız var!"), LOCTEXT("R2", "İn arabamdan!"), LOCTEXT("R3", "Taksitleri bitmedi daha!"), LOCTEXT("R4", "Polis! Arabamı çaldılar!") },
		/* Fight */		{ LOCTEXT("K1", "Gel bakalım buraya!"), LOCTEXT("K2", "Yanlış adama çattın."), LOCTEXT("K3", "Sen bittin!"), LOCTEXT("K4", "Bir daha vursana hadi!") },
		/* NearMiss */	{ LOCTEXT("N1", "Az kalsın eziyordu!"), LOCTEXT("N2", "Kaldırım burası, kaldırım!"), LOCTEXT("N3", "Manyak mısın?"), LOCTEXT("N4", "Yola çık, yola!") },
		/* Greet */		{ LOCTEXT("G1", "Selam."), LOCTEXT("G2", "Güzel akşam, değil mi?"), LOCTEXT("G3", "Naber?") } };
	const TArray<FText>& L = Lines[int32(What)]; return L[Rng.RandHelper(L.Num())];
}

void USunsetCrowd::Bark(AActor* Speaker, const FText& Text, float Seconds)
{
	if (!Speaker) return; Barks.RemoveAll([Speaker](const FSunsetBark& B) { return B.Speaker == Speaker; }); if (Barks.Num() > 7) Barks.RemoveAt(0);
	FSunsetBark B; B.Speaker = Speaker; B.Text = Text; B.Left = Seconds; B.Head = Speaker->GetActorLocation() + FVector(0, 0, 110); Barks.Add(B); OnBark.Broadcast(Speaker, Text);
}
void USunsetCrowd::Shout(AActor* Speaker, ESunsetBark What)
{
	if (!Speaker || !Cars.IsValid() || FVector::DistSquared(Speaker->GetActorLocation(), Cars->GetObserver().Body) > FMath::Square(4500.f)) return;
	if (What != ESunsetBark::Robbed && Barks.ContainsByPredicate([Speaker](const FSunsetBark& B) { return B.Speaker == Speaker && B.Age < 1.2f; })) return; Bark(Speaker, PickLine(What, Rng));
}

// ------------------------------------------------------------------ data
USunsetCrowd* USunsetCrowd::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetCrowd>() : nullptr;
}

void USunsetCrowd::LoadAnimSets()
{
	FString Text; TSharedPtr<FJsonObject> O; if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/anim_sets.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O) return;
	const auto Short = [](const FString& S) { return FName(*(S.StartsWith(TEXT("A_")) ? S.Mid(2) : S)); };
	for (const auto& V : O->Values)
	{
		const TArray<TSharedPtr<FJsonValue>>* L; if (!V.Value->TryGetArray(L) || !L->Num()) continue; TArray<FName> Names;
		for (const auto& N : *L) if (const FName S = Short(N->AsString()); FindAnim(S)) Names.Add(S);
		if (Names.Num()) { AnimSets.Add(Names[0], Names); AnimSets.Add(FName(*FString(V.Key)), MoveTemp(Names)); }
	}
	const TSharedPtr<FJsonObject>* Info; if (O->TryGetObjectField(TEXT("info"), Info)) for (const auto& V : (*Info)->Values) if (double S = 0; V.Value->AsObject()->TryGetNumberField(TEXT("speed"), S) && S > 1) AnimSpeeds.Add(Short(FString(V.Key)), S);
}
FName USunsetCrowd::Variant(FName Name, uint32 Seed) const { const TArray<FName>* L = AnimSets.Find(Name); return L ? (*L)[HashCombineFast(Seed, 77) % L->Num()] : Name; }

UAnimSequence* USunsetCrowd::FindAnim(FName Name)
{
	if (const TObjectPtr<UAnimSequence>* A = Anims.Find(Name)) return *A;
	const FString N = Name.ToString(), Base = TEXT("/Game/Characters/Mannequins/Anims/"); UAnimSequence* Out = nullptr;
	for (const FString& P : { FString(TEXT("/Game/Sunset/Characters/Anims/A_")) + N, FString(TEXT("/Game/Sunset/Characters/Anims/")) + N, Base + TEXT("Unarmed/") + N, Base + TEXT("Unarmed/Walk/") + N, Base + TEXT("Unarmed/Jog/") + N, Base + TEXT("Unarmed/Attack/") + N, Base + TEXT("Unarmed/Jump/") + N, Base + TEXT("Rifle/HitReact/") + N, Base + TEXT("Death/") + N })
		if (!Out && FPackageName::DoesPackageExist(P)) Out = LoadObject<UAnimSequence>(nullptr, *(P + TEXT(".") + FPackageName::GetShortName(P)));
	Anims.Add(Name, Out); return Out;
}

void USunsetCrowd::LoadLooks()
{
	FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/people.json");
	if (FFileHelper::LoadFileToString(Text, *Path) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root) for (const auto& Pair : Root->Values)
	{
		const TSharedPtr<FJsonObject>* O; if (!Pair.Value->TryGetObject(O)) continue; FSunsetLook L; L.Id = FName(*FString(Pair.Key)); (*O)->TryGetStringField(TEXT("mesh"), L.Mesh); double S = 1; if ((*O)->TryGetNumberField(TEXT("scale"), S)) L.Scale = S;
		TArray<FString> T; (*O)->TryGetStringArrayField(TEXT("tags"), T); for (const FString& X : T) L.Tags.Add(FName(*X));
		const TSharedPtr<FJsonObject>* Tints; if ((*O)->TryGetObjectField(TEXT("tints"), Tints)) for (const auto& P : (*Tints)->Values) { TArray<FLinearColor>& C = L.Tints.Add(FName(*FString(P.Key))); for (const auto& V : P.Value->AsArray()) C.Add(FLinearColor(FColor::FromHex(V->AsString()))); }
		Looks.Add(L.Id, L);
	}
	else UE_LOG(LogSunset, Warning, TEXT("People data missing or broken: %s"), *Path);
	auto There = [](const FSunsetLook& L) { return FPackageName::DoesPackageExist(L.Mesh); };
	int32 Real = 0; for (const auto& P : Looks) Real += Fits(P.Value, TEXT("any")) && There(P.Value);
	if (Real < 4)		// not enough townspeople yet: Epic's two mannequins in many colours
	{
		static const TCHAR* Shirts[] = { TEXT("F2F2EE"), TEXT("2E6F8E"), TEXT("D9483B"), TEXT("E8B04A"), TEXT("3B3F46"), TEXT("7FB7A3"), TEXT("E86A8A"), TEXT("C9B79C"), TEXT("5DA9E9"), TEXT("F08A5D"), TEXT("8E44AD") };
		for (int32 I = 0; I < 6; ++I) { FSunsetLook L; L.Id = FName(*FString::Printf(TEXT("mannequin_%d"), I)); L.Mesh = I % 2 ? TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple") : TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"); L.Tags.Add(I % 2 ? TEXT("female") : TEXT("male")); L.Tags.Add(I < 4 ? TEXT("tourist") : TEXT("beach")); L.Scale = 0.97f + 0.015f * I; TArray<FLinearColor>& C = L.Tints.Add(TEXT("Paint Tint")); for (const TCHAR* X : Shirts) C.Add(FLinearColor(FColor::FromHex(X))); Looks.Add(L.Id, L); }
	}
	// the same dress twice in a street is less obvious with another tint over the cloth
	for (auto& P : Looks) if (!P.Value.Tints.Num() && !P.Value.Has(TEXT("named")) && !P.Value.Has(TEXT("police"))) P.Value.Tints.Add(TEXT("Tint"), TArray<FLinearColor>{ FLinearColor(1, 1, 1), FLinearColor(0.82f, 0.92f, 1.08f), FLinearColor(1.08f, 0.9f, 0.8f), FLinearColor(0.8f, 1.02f, 0.88f), FLinearColor(0.62f, 0.62f, 0.68f), FLinearColor(1.05f, 0.82f, 0.95f), FLinearColor(1.02f, 0.98f, 0.76f) });
	auto Load = [this](const FString& P) { if (P.IsEmpty() || Meshes.Contains(P)) return; USkeletalMesh* M = FPackageName::DoesPackageExist(P) ? LoadObject<USkeletalMesh>(nullptr, *(P + TEXT(".") + FPackageName::GetShortName(P))) : nullptr; if (M) Meshes.Add(P, M); else UE_LOG(LogSunset, Display, TEXT("Crowd: no mesh %s yet, using a mannequin"), *P); };
	Load(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")); Load(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")); for (const auto& L : Looks) Load(L.Value.Mesh);
}

/** Named people, police, thugs and waiters never walk about by chance; swimwear stays at the sea. */
bool USunsetCrowd::Fits(const FSunsetLook& L, FName Wanted)
{
	static const FName Reserved[] = { TEXT("police"), TEXT("player"), TEXT("named"), TEXT("outfit"), TEXT("thug"), TEXT("waiter") };
	if (L.Id == Wanted) return true; for (FName R : Reserved) if (R != Wanted && L.Has(R)) return false;
	if (Wanted == TEXT("any")) return !L.Has(TEXT("beach")); if (Wanted == TEXT("seaside")) return L.Has(TEXT("beach")) || L.Has(TEXT("tourist")) || L.Has(TEXT("sport")); if (Wanted == TEXT("swim")) return L.Has(TEXT("beach")); return L.Has(Wanted) && (Wanted == TEXT("beach") || !L.Has(TEXT("beach")));
}
FName USunsetCrowd::LookFor(const FVector& P) { return P.Y < -20900 ? TEXT("swim") : P.Y < -19000 ? TEXT("seaside") : TEXT("any"); }

const FSunsetLook* USunsetCrowd::ChooseLook(FName Wanted, int32 Seed) const
{
	if (Wanted.IsNone()) Wanted = TEXT("any"); if (const FSunsetLook* L = Looks.Find(Wanted)) return L;
	TArray<const FSunsetLook*, TInlineAllocator<48>> Fit; for (const auto& P : Looks) if (Fits(P.Value, Wanted)) Fit.Add(&P.Value); if (Fit.Num()) return Fit[FMath::Abs(Seed) % Fit.Num()];
	if (Wanted == TEXT("any")) { for (const auto& P : Looks) if (Fits(P.Value, TEXT("seaside"))) return &P.Value; return nullptr; }
	if (Wanted != TEXT("seaside") && Wanted != TEXT("swim")) { static TSet<FName> Told; bool bOld; Told.Add(Wanted, &bOld); if (!bOld) UE_LOG(LogSunset, Warning, TEXT("Crowd: nobody looks like '%s' in people.json"), *Wanted.ToString()); }
	return ChooseLook(TEXT("any"), Seed);
}

void USunsetCrowd::BuildEdges()
{
	const USunsetCity& C = *City; TArray<FVector> Node; for (const FSunsetWalkNode& N : C.WalkNodes) Node.Add(N.Pos);
	for (int32 I = 0; I < Node.Num(); ++I)		// pavement corners: a little away from the rounded kerb
	{
		TArray<FVector, TInlineAllocator<4>> D; for (int32 E : C.WalkNodes[I].Edges) { const FSunsetWalkEdge& W = C.WalkEdges[E]; if (W.Kind == TEXT("sidewalk")) D.Add((C.WalkNodes[W.A == I ? W.B : W.A].Pos - C.WalkNodes[I].Pos).GetSafeNormal2D()); }
		if (D.Num() == 2 && FMath::Abs(D[0] | D[1]) < 0.5) Node[I] += (D[0] + D[1]) * 40;
	}
	for (const FSunsetWalkEdge& W : C.WalkEdges)
	{
		FEdgeInfo I; const FVector A = Node[W.A], B = Node[W.B]; I.A = FVector2D(A); I.Dir = FVector2D(B - A).GetSafeNormal(); I.Len = float(FVector::Dist2D(A, B)); I.ZA = A.Z; I.ZB = B.Z; I.Max = W.Width * 0.5f - 30; I.Min = -I.Max;
		if (W.bCrossing) { I.Max = 105; I.Min = -105; }
		else if (W.Kind == TEXT("sidewalk"))
		{
			float S; const FVector M = (A + B) * 0.5; const int32 L = C.NearestLane(M, S, FVector::ZeroVector, 1500); const float Half = W.Width * 0.5f + 40, Kerb = Half - 108, Wall = Half - 45;		// lamps stand 70 cm from the kerb
			if (L != INDEX_NONE) { const bool bRight = FVector2D::CrossProduct(I.Dir, FVector2D(C.Lanes[L].At(S) - M)) > 0; I.Max = bRight ? Kerb : Wall; I.Min = bRight ? -Wall : -Kerb; }
		}
		Edges.Add(I);
	}
	auto Pole = [this](const FVector& P) { Poles.FindOrAdd(FIntPoint(FMath::FloorToInt(P.X / 400), FMath::FloorToInt(P.Y / 400))).Add(FVector2D(P)); };
	for (const FSunsetSpot& L : C.StreetLights) Pole(L.Transform.GetLocation()); for (const FSunsetSignalHead& H : ASunsetTrafficLights::LoadHeads()) Pole(H.Pos);
}

FVector USunsetCrowd::EdgePoint(int32 E, float Along, float Lateral) const { const FEdgeInfo& I = Edges[E]; const FVector2D P = I.A + I.Dir * Along + FVector2D(-I.Dir.Y, I.Dir.X) * Lateral; return FVector(P, FMath::Lerp(I.ZA, I.ZB, Along / FMath::Max(1.f, I.Len))); }

float USunsetCrowd::NearestEdge(const FVector& P, int32& OutEdge, float& OutAlong, bool bNoCrossing) const
{
	float Best = 1e9f; OutEdge = INDEX_NONE; const FVector2D Q(P);
	for (int32 E = 0; E < Edges.Num(); ++E) { if (bNoCrossing && City->WalkEdges[E].bCrossing) continue; const FEdgeInfo& I = Edges[E]; const float A = FMath::Clamp(float((Q - I.A) | I.Dir), 0.f, I.Len), D = float(FVector2D::Distance(Q, I.A + I.Dir * A)); if (D < Best) { Best = D; OutEdge = E; OutAlong = A; } }
	return Best;
}

/** Places where people sit, talk, lean, look at the sea or queue. Who is there is decided by a fixed number per place, so the town stays the same. */
void USunsetCrowd::BuildPosts()
{
	FRandomStream R(314); int32 Group = 0;
	auto Circle = [&](const FVector& P, float Yaw0, int32 N, float Chance, uint8 When) { const float Rad = N == 2 ? 48 : 62; for (int32 I = 0; I < N; ++I) { const float A = Yaw0 + 360.f * I / N; const FVector O = FRotator(0, A, 0).Vector() * Rad; Posts.Add({ FTransform(FRotator(0, A + 180, 0), P + O), TEXT("talk"), Group, Chance, When, LookFor(P) }); } ++Group; };
	auto One = [&](const FVector& P, float Yaw, FName Kind, float Chance, uint8 When) { Posts.Add({ FTransform(FRotator(0, Yaw, 0), P), Kind, -1, Chance, When, LookFor(P) }); };
	for (const FSunsetSpot& S : City->Seats) Posts.Add({ S.Transform, S.Kind, -1, S.Kind == TEXT("beach_chair") ? 0.5f : 0.4f, uint8(S.Kind == TEXT("beach_chair") ? 1 : 0), LookFor(S.Transform.GetLocation()) });
	for (int32 E = 0; E < Edges.Num(); ++E)
	{
		const FSunsetWalkEdge& W = City->WalkEdges[E]; const FEdgeInfo& I = Edges[E]; if (W.bCrossing || I.Len < 600) continue; const float X = R.FRand(), At = R.FRandRange(0.25f, 0.75f) * I.Len, Dir = FMath::RadiansToDegrees(FMath::Atan2(float(I.Dir.Y), float(I.Dir.X)));
		const bool bWallRight = I.Max > -I.Min; const float Wall = bWallRight ? I.Max : I.Min, Out = Dir + (bWallRight ? -90 : 90);		// looks away from the house
		if (W.Kind == TEXT("sidewalk"))
		{
			if (X < 0.2f && W.Width > 250) Circle(EdgePoint(E, At, Wall * 0.72f), R.FRand() * 360, R.FRand() < 0.6f ? 2 : 3, 0.62f, 0);
			else if (X < 0.36f) One(EdgePoint(E, At, Wall + (bWallRight ? 12 : -12)), Out + R.FRandRange(-25, 25), TEXT("phone"), 0.5f, 0);
			else if (X < 0.44f) One(EdgePoint(E, At, Wall + (bWallRight ? 10 : -10)), Out + R.FRandRange(-40, 40), TEXT("look"), 0.45f, 0);
		}
		else if (W.Kind == TEXT("boardwalk") || W.Kind == TEXT("park"))
		{
			if (X < 0.3f) Circle(EdgePoint(E, At, W.Width > 500 ? R.FRandRange(-250, 250) : I.Max * 0.8f), R.FRand() * 360, R.FRand() < 0.5f ? 2 : 3, 0.6f, 0);
			else if (X < 0.6f && W.Width > 500) One(EdgePoint(E, At, City->WalkNodes[W.A].Pos.Y < 0 ? 340.f * (I.Dir.X > 0 ? -1 : 1) : 0.f), City->WalkNodes[W.A].Pos.Y < 0 ? -90 : 90, R.FRand() < 0.5f ? TEXT("look") : TEXT("phone"), 0.6f, 0);
		}
	}
	for (const FSunsetSpot& S : City->Seats) if (S.Kind == TEXT("beach_chair") && R.FRand() < 0.6f) { const FVector P = S.Transform.GetLocation() + FVector(R.FRandRange(-350, 350), -R.FRandRange(450, 1100), 0); if (R.FRand() < 0.4f) Circle(P, R.FRand() * 360, 2, 0.55f, 1); else One(P, -90 + R.FRandRange(-35, 35), TEXT("look"), 0.5f, 1); }
	for (const FSunsetPoi& P : City->Pois)
	{
		const FTransform& T = P.Transform; const FVector F = T.GetRotation().GetForwardVector(), S = T.GetRotation().GetRightVector(); const float Yaw = T.Rotator().Yaw;		// F points at the door
		if (P.Type == TEXT("club")) { for (int32 I = 0; I < 6; ++I) One(T.GetLocation() + F * 60 + S * (170 + I * 82), Yaw - 90 + R.FRandRange(-14, 14), I % 3 == 1 ? TEXT("phone") : TEXT("queue"), 0.92f, 2); Circle(T.GetLocation() - F * 130 - S * 260, 20, 3, 0.9f, 2); for (int32 I = 0; I < 3; ++I) One(T.GetLocation() - F * (60 + I % 2 * 90) - S * (440 + I * 95), Yaw + 180 + R.FRandRange(-60, 60), TEXT("dance"), 0.85f, 2); One(T.GetLocation() + F * 90 - S * 95, Yaw + 180, TEXT("look"), 1.f, 2); }
		else if (P.Type == TEXT("food") || P.Type == TEXT("market") || P.Type == TEXT("clothes")) { Circle(T.GetLocation() - F * 40 + S * 330, 40, 2, 0.7f, 0); One(T.GetLocation() + F * 90 - S * 280, Yaw + 180, TEXT("phone"), 0.6f, 0); if (P.Type == TEXT("food")) { One(T.GetLocation() + F * 40 + S * 150, Yaw + 160, TEXT("look"), 1.f, 0); Posts.Last().Look = TEXT("waiter"); } }
		else if (P.Id == TEXT("pier_start") || P.Id == TEXT("marina") || P.Id == TEXT("theater") || P.Id == TEXT("hotel_flamenca") || P.Id == TEXT("lighthouse")) Circle(T.GetLocation() - F * 60 + S * 260, 70, 3, 0.75f, 0);
	}
}

void USunsetCrowd::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); if (!InWorld.IsGameWorld()) return; const USunsetCity* C = USunsetCity::Get(this); City = C; Cars = USunsetTraffic::Get(this); LoadLooks();
	for (const TCHAR* A : { TEXT("MM_Idle"), TEXT("Idle_Look"), TEXT("Walk_Relaxed"), TEXT("Walk_Woman"), TEXT("Jog_Relaxed"), TEXT("Flee_Run"), TEXT("MF_Unarmed_Walk_Fwd"), TEXT("MF_Unarmed_Jog_Fwd"), TEXT("Sit_Drive"), TEXT("Sit_Bench"), TEXT("Sit_Passenger"), TEXT("Sit_Lounger"), TEXT("Cower"), TEXT("Phone_Idle"), TEXT("Film_Phone"), TEXT("Lean_Wall"), TEXT("HandsUp"), TEXT("Talk_01"), TEXT("Talk_02"), TEXT("Dance_01"), TEXT("Dance_02"), TEXT("Point"), TEXT("Hit_Stumble"), TEXT("GetUp_Back"), TEXT("GetUp_Front"), TEXT("Car_Enter_L"), TEXT("Car_Exit_L"), TEXT("MM_HitReact_Front_Med_01"), TEXT("MM_HitReact_Back_Med_01"), TEXT("MM_Attack_01"), TEXT("MM_Attack_02") }) FindAnim(A);
	LoadAnimSets();
	if (!C || !C->bLoaded) return; BuildEdges(); if (InWorld.GetMapName().Contains(TEXT("TestMap"))) return;		// missions may still place people on the test map
	BuildPosts();
	if (USunsetEvents* E = USunsetEvents::Get(this)) { E->OnPanic.AddUObject(this, &USunsetCrowd::OnPanic); E->OnCrime.AddUObject(this, &USunsetCrowd::OnCrime); }
}

// ------------------------------------------------------------------ people come and go
ASunsetPerson* USunsetCrowd::Take(FName Look, int32 Seed)
{
	ASunsetPerson* P = nullptr; if (Look.IsNone()) Look = TEXT("any"); const FSunsetLook* Best = ChooseLook(Look, Seed);
	for (int32 Pass = 0; Pass < 2 && !P; ++Pass) for (int32 I = Pool.Num() - 1; I >= 0 && !P; --I)		// the wished one, else anybody who fits when many wait
	{
		if (!IsValid(Pool[I])) { Pool.RemoveAtSwap(I); continue; } const FSunsetLook* L = Looks.Find(Pool[I]->Look); if (L && (L == Best || (Pass == 1 && Pool.Num() > 14 && Fits(*L, Look)))) { P = Pool[I]; Pool.RemoveAtSwap(I); }
	}
	if (!P)
	{
		FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; S.ObjectFlags |= RF_Transient; P = GetWorld()->SpawnActor<ASunsetPerson>(ASunsetPerson::StaticClass(), FTransform::Identity, S); if (!P) return nullptr; P->Crowd = this; P->SetLook(Look, Seed);
	}
	P->bPooled = false; P->SetActorHiddenInGame(false); P->Mesh->SetComponentTickEnabled(true); P->Health = 100; P->bScripted = P->bRider = P->bLeft = false; P->Post = INDEX_NONE; P->Threat = nullptr; P->Friend = nullptr; P->Kind = NAME_None; P->HitsTaken = 0; P->LastTier = -1; P->UnseenFor = 0; P->ScareIn = -1; P->Edge = INDEX_NONE; P->Way.Reset(); P->Then = nullptr; P->TalkIn = P->Rng.FRand() * 4; P->Owed = 0; P->NextBlow = 0; P->BlowIn = -1; P->State = ESunsetPersonState::Walk; P->StopAnim(0); return P;
}

void USunsetCrowd::Retire(ASunsetPerson* P)
{
	if (!IsValid(P) || P->bPooled) return; UE_LOG(LogSunset, Verbose, TEXT("Crowd: retires %s"), *P->Describe()); People.Remove(P); Riders.Remove(P);
	if (P->State == ESunsetPersonState::Ragdoll) --Dolls;
	if (P->State == ESunsetPersonState::InCar) { if (ASunsetVehicle* V = P->Vehicle.Get(); V && V->GetDriver() == P) V->SetDriver(nullptr); P->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); P->Vehicle = nullptr; }
	if (P->Mesh->IsSimulatingPhysics() || P->Mesh->GetAttachParent() != P->Capsule) { P->Mesh->SetSimulatePhysics(false); P->Mesh->bComponentUseFixedSkelBounds = true; P->Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); P->Mesh->AttachToComponent(P->Capsule, FAttachmentTransformRules::KeepWorldTransform); P->Mesh->SetRelativeLocationAndRotation(FVector(0, 0, -90), FRotator(0, -90, 0)); P->Mesh->SetRelativeScale3D(FVector(P->Scale)); P->Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered; }
	if (P->Post != INDEX_NONE) PostUser.Remove(P->Post);
	P->State = ESunsetPersonState::Stand; P->SetActorHiddenInGame(true); P->Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); P->Mesh->SetComponentTickEnabled(false); P->bPooled = true; if (Pool.Num() < 40) Pool.Add(P); else P->Destroy();
}

APawn* USunsetCrowd::SpawnActorPerson(FName Look, const FTransform& Ground)
{
	if (!Looks.Num()) LoadLooks(); ASunsetPerson* P = Take(Look, Rng.RandHelper(10000)); if (!P) return nullptr;
	P->bScripted = true; P->Feet = Ground.GetLocation(); P->Yaw = Ground.Rotator().Yaw; P->Home = FTransform(FRotator(0, P->Yaw, 0), P->Feet); P->SetState(ESunsetPersonState::Stand); P->Place(true); People.Add(P); return P;
}

ASunsetPerson* USunsetCrowd::MakeRider(ASunsetVehicle* Vehicle, int32 Seat)
{
	if (!Vehicle || !Vehicle->GetRootComponent() || Riders.Num() > 46) return nullptr; ASunsetPerson* P = Take(TEXT("any"), Rng.RandHelper(10000)); if (!P) return nullptr;
	P->bRider = true; P->EnterVehicle(Vehicle, Seat, true); Riders.Add(P); return P;
}

bool USunsetCrowd::IsQuiet(const FVector& P) const { for (const FQuiet& Q : Quiet) if (FVector::DistSquared2D(P, Q.P) < Q.R * Q.R) return true; return false; }
bool USunsetCrowd::Hidden(const FVector& P, float NearOk) const { const FSunsetObserver& O = Cars->GetObserver(); return FVector::DistSquared2D(P, O.Body) > NearOk * NearOk || !O.CanSee(GetWorld(), P, 80); }

void USunsetCrowd::ClearArea(const FVector& Where, float Radius)
{
	Quiet.Add({ Where, Radius, 25.f }); for (int32 I = People.Num() - 1; I >= 0; --I) if (!People[I]->bScripted && FVector::DistSquared2D(People[I]->Feet, Where) < Radius * Radius) Retire(People[I]);
}

void USunsetCrowd::Populate(float Dt)
{
	const FSunsetObserver& O = Cars->GetObserver(); const USunsetSky* Sky = USunsetSky::Get(this); const float Hour = Sky ? Sky->GetHour() : 14; const bool bDark = Hour > 19.5f || Hour < 6; const float Rain = Sky ? Sky->GetRain() : 0;
	const int32 Want = FMath::RoundToInt(Mob::Normal * Density * (Hour > 1.5f && Hour < 6 ? 0.5f : Hour > 22.5f || Hour < 1.5f ? 0.85f : 1.f) * (1 - 0.35f * Rain)); int32 Free = 0; for (const ASunsetPerson* P : People) Free += !P->bScripted && !P->IsDead();
	const bool bJump = StartFill > 0; StartFill = FMath::Max(0.f, StartFill - Dt); if (FVector::DistSquared2D(O.Body, LastBody) > FMath::Square(6000.f)) StartFill = 1.5f; LastBody = O.Body;
	for (int32 I = People.Num() - 1, Looked = 0; I >= 0 && Looked < 14; --I, ++Looked)		// a few per frame
	{
		const int32 K = int32((Frame * 14 + I) % People.Num()); ASunsetPerson* P = People[K]; if (!IsValid(P)) { People.RemoveAtSwap(K); break; } if (P->bScripted) continue; const float D = float(FVector::Dist2D(P->Feet, O.Body));
		const bool bBody = P->IsDead(), bSeen = O.CanSee(GetWorld(), P->Feet, 100); P->UnseenFor = bSeen ? 0 : P->UnseenFor + Dt * FMath::Max(1.f, People.Num() / 14.f);
		if (D > (P->Post != INDEX_NONE ? Mob::PostRemove : Mob::RemoveAt) || (bBody && P->StateAge > Mob::BodyStays && P->UnseenFor > 3 && D > 1500) || (!bBody && Free > Want + 1 && !bSeen && (Density <= 0 || D > 2500)) || (D > 7000 && P->UnseenFor > 5 && O.Velocity.Size2D() > 900 && Free >= Want)) { Retire(P); break; }
	}
	// places first: the same people sit and stand there every time
	for (int32 N = 0; N < (bJump ? Posts.Num() : 10) && Posts.Num(); ++N)
	{
		PostScan = (PostScan + 1) % Posts.Num(); const FPost& Q = Posts[PostScan]; const FVector P = Q.T.GetLocation(); const float D = float(FVector::Dist2D(P, O.Body)); if (D > Mob::PostNear || PostUser.Contains(PostScan) || PostUser.Num() >= Want * Mob::PostShare || Free >= Want || IsQuiet(P)) continue;
		if ((Q.When == 1 && bDark) || (Q.When == 2 && !bDark && Hour < 18.5f) || (Rain > 0.3f && Q.When == 1)) continue;
		FRandomStream H((Q.Group >= 0 ? Q.Group * 977 + 5 : PostScan * 131 + 77)); if (H.FRand() > Q.Chance) continue; if (float* C = PostClosed.Find(PostScan)) { if ((*C -= Dt * Posts.Num() / 10.f) > 0) continue; PostClosed.Remove(PostScan); }
		if (!bJump && !Hidden(P, Mob::SeenOk)) continue; ASunsetPerson* A = Take(Q.Look, PostScan * 37 + 11); if (!A) return;
		A->Post = PostScan; A->Feet = P; A->Yaw = Q.T.Rotator().Yaw; A->Home = Q.T; A->Kind = Q.Kind; PostUser.Add(PostScan, A); People.Add(A); ++Free;
		if (Q.Kind == TEXT("bench") || Q.Kind == TEXT("beach_chair") || Q.Kind == TEXT("cafe")) A->SitAt(Q.T, Q.Kind);
		else
		{
			A->SetState(ESunsetPersonState::Stand); A->Kind = Q.Kind; if (Q.Kind == TEXT("phone")) A->SetPose(ESunsetPose::Phone); else if (Q.Kind == TEXT("dance")) A->PlayAnim(Variant(TEXT("dance"), PostScan), true); A->Place(true);
			if (Q.Group >= 0) for (int32 K = FMath::Max(0, PostScan - 3); K < FMath::Min(Posts.Num(), PostScan + 4); ++K) if (K != PostScan && Posts[K].Group == Q.Group) if (const auto* F = PostUser.Find(K); F && F->IsValid()) { A->Friend = F->Get(); if (!(*F)->Friend.IsValid()) (*F)->Friend = A; }
		}
	}
	// walkers
	SpawnIn -= Dt; if (Free >= Want || (SpawnIn > 0 && !bJump)) return; const bool bFew = Free < Want * 0.85f; SpawnIn = bFew ? 0.02f : 0.18f; int32 Made = 0; const bool bFast = O.Velocity.Size2D() > 700;
	for (int32 Try = 0; Try < (bJump ? 80 : bFew ? 45 : 12) && Free < Want && Made < (bJump ? 8 : bFew ? 2 : 1); ++Try)
	{
		const int32 E = Rng.RandHelper(Edges.Num()); const FEdgeInfo& I = Edges[E]; if (City->WalkEdges[E].bCrossing || Rng.FRand() * 3000 > I.Len) continue; const float A = Rng.FRand() * I.Len; const FVector P = EdgePoint(E, A, 0); const float D = float(FVector::Dist2D(P, O.Body));
		if (D > Mob::SpawnFar || D < (bJump ? 500 : Mob::SpawnNear) || IsQuiet(P) || (!bJump && !Hidden(P, Mob::SeenOk))) continue; if (bFast && !bJump && ((P - O.Body) | O.Velocity) < 0 && Rng.FRand() < 0.8f) continue;
		ASunsetPerson* W = Take(LookFor(P), Rng.RandHelper(100000)); if (!W) return; const bool bFwd = ((FVector2D(O.Body - P) | I.Dir) > 0) == (Rng.FRand() < 0.62f);
		W->Edge = E; W->SetState(ESunsetPersonState::Walk); W->JoinNet(E, bFwd, A); W->Feet = EdgePoint(E, A, bFwd ? W->Lat : -W->Lat); W->Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(I.Dir.Y), float(I.Dir.X))) + (bFwd ? 0 : 180); W->Place(true); W->Speed = W->WalkSpeed; People.Add(W); ++Free; ++Made;
	}
}

// ------------------------------------------------------------------ every frame
void USunsetCrowd::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Crowd");
	Super::Tick(DeltaTime); const double T0 = FPlatformTime::Seconds(); if (DeltaTime <= 0 || !City.IsValid() || !Cars.IsValid() || !Edges.Num()) return;
	++Frame; for (int32 I = Quiet.Num() - 1; I >= 0; --I) if ((Quiet[I].Left -= DeltaTime) <= 0) Quiet.RemoveAtSwap(I);
	if (Posts.Num()) { Contacts(DeltaTime); Populate(DeltaTime); }
	const FSunsetObserver& O = Cars->GetObserver(); const bool bTown = Posts.Num() > 0; static const int32 Every[] = { 1, 2, 4, 8, 8 };
	for (int32 I = 0; I < People.Num(); ++I)
	{
		ASunsetPerson* P = People[I]; if (!IsValid(P)) continue; P->Owed += DeltaTime; const float D = bTown ? float(FVector::Dist2D(P->Feet, O.Body)) : 0.f; int32 Tier = D < Mob::Tier0 ? 0 : D < Mob::Tier1 ? 1 : D < Mob::Tier2 ? 2 : 3; if (bTown && D > 2500 && !O.InView(P->Feet)) Tier = 4;
		if (P->IsAlarmed() || P->State == ESunsetPersonState::Ragdoll || P->State == ESunsetPersonState::GetUp || P->State == ESunsetPersonState::CarClip) Tier = FMath::Min(Tier, 1);
		if ((Frame + I) % Every[Tier] && P->Owed < 0.2f) continue; float Dt = P->Owed; P->Owed = 0; for (; Dt > 0; Dt -= 0.12f) P->Think(FMath::Min(Dt, 0.12f), Tier, D < Mob::Tier1);
	}
	for (int32 I = Riders.Num() - 1; I >= 0; --I) if (ASunsetPerson* P = Riders[I]) { P->Think(DeltaTime, 0); if (P->bLeft) { P->bLeft = P->bRider = false; Riders.RemoveAtSwap(I); People.AddUnique(P); React(P, ASunsetCharacter::Get(this), ESunsetReaction::Robbed); } }
	Crossers.Reset();
	for (const ASunsetPerson* P : People)
	{
		if (P->State == ESunsetPersonState::Walk || P->State == ESunsetPersonState::Flee) { if (P->Edge == INDEX_NONE || !City->WalkEdges[P->Edge].bCrossing) continue; const float T = P->bForward ? P->Along : Edges[P->Edge].Len - P->Along; Crossers.Add({ P->Edge, T, P->bForward ? 1.f : -1.f, P->Speed, false }); }
		else if (P->State == ESunsetPersonState::Wait && P->WaitTime > 1.f && City->WalkEdges[P->NextEdge].SignalNode == INDEX_NONE) Crossers.Add({ P->NextEdge, P->bNextForward ? 0.f : Edges[P->NextEdge].Len, P->bNextForward ? 1.f : -1.f, 0, true });
	}
	for (int32 I = Barks.Num() - 1; I >= 0; --I) { FSunsetBark& B = Barks[I]; B.Age += DeltaTime; if ((B.Left -= DeltaTime) <= 0) { Barks.RemoveAt(I); continue; } if (const AActor* A = B.Speaker.Get()) { const ASunsetPerson* P = Cast<ASunsetPerson>(A); B.Head = P && P->GetState() != ESunsetPersonState::InCar ? P->Feet + FVector(0, 0, P->State == ESunsetPersonState::Ragdoll ? 60 : 200) : A->GetActorLocation() + FVector(0, 0, 90); } }
	LastMs = float(FPlatformTime::Seconds() - T0) * 1000;
}

void USunsetCrowd::AddRoadBodies(TArray<FSunsetRoadBody>& Out) const
{
	for (const ASunsetPerson* P : People)
	{
		const ESunsetPersonState S = P->State; if (S == ESunsetPersonState::Walk || S == ESunsetPersonState::Wait || S == ESunsetPersonState::Stand || S == ESunsetPersonState::Sit || S == ESunsetPersonState::InCar || (S == ESunsetPersonState::Flee && !City->WalkEdges[P->Edge].bCrossing)) { if (!(S == ESunsetPersonState::Stand && P->Post == INDEX_NONE)) continue; }
		const bool bLies = S == ESunsetPersonState::Dead || S == ESunsetPersonState::Ragdoll; Out.Add({ FVector2D(P->Feet), FVector2D(P->Velocity), FVector2D(1, 0), bLies ? 70.f : 35.f, bLies ? 70.f : 35.f, const_cast<ASunsetPerson*>(P), true, false });
	}
}

/** Cars and the running player against people: pushing, jumping aside, shoving. */
void USunsetCrowd::Contacts(float Dt)
{
	ASunsetCharacter* Me = ASunsetCharacter::Get(this); struct FMover { FVector2D P, V, Ax; float L, W, Speed; ASunsetVehicle* Car; bool bLane; }; TArray<FMover, TInlineAllocator<64>> Movers;
	for (const FSunsetTrafficCar& C : Cars->GetCars()) if (C.V > 110) Movers.Add({ FVector2D(C.Pos), FVector2D(C.Dir * C.V), FVector2D(C.Dir), C.Length * 0.5f, C.Width * 0.5f, C.V, C.Vehicle.Get(), true });
	for (const FSunsetRoadBody& B : Cars->GetBodies()) if (!B.bPerson && B.V.SizeSquared() > 110 * 110) Movers.Add({ B.P, B.V, B.Ax, B.HalfL, B.HalfW, float(B.V.Size()), Cast<ASunsetVehicle>(B.Who), false });
	const bool bFoot = Me && !Me->IsDriving() && !Me->IsDead(); const FVector MyV = bFoot ? Me->GetVelocity() : FVector::ZeroVector; const float MySpeed = float(MyV.Size2D());
	auto Damage = [&](const FMover& M, const FVector2D& Side) { FSunsetDamageEvent E; const float Kmh = M.Speed * 0.036f; E.Type = ESunsetDamage::Vehicle; E.Amount = Kmh < 14 ? 6 : 100 * FMath::Pow(Kmh / Mob::DeadlyKmh, 1.7f) * Rng.FRandRange(0.85f, 1.15f); E.Impulse = FVector(M.V * 0.82 + Side * 130, 90 + M.Speed * 0.24f); E.Causer = M.Car; E.Responsible = Me && M.Car && Me->GetVehicle() == M.Car ? static_cast<APawn*>(Me) : M.Car ? M.Car->GetDriver() : nullptr; return E; };
	for (int32 I = People.Num() - 1; I >= 0; --I)
	{
		ASunsetPerson* P = People[I]; const ESunsetPersonState S = P->State; if (S == ESunsetPersonState::InCar || S == ESunsetPersonState::Dead || S == ESunsetPersonState::Ragdoll) continue; const FVector2D Q(P->Feet); P->DodgeIn -= Dt;
		for (const FMover& M : Movers)
		{
			const FVector2D D = Q - M.P; if (D.SizeSquared() > FMath::Square(M.L + 80 + M.Speed)) continue; const float A = float(D | M.Ax), B = float(FVector2D::CrossProduct(M.Ax, D)), Go = float(M.V | M.Ax); const FVector2D Side = FVector2D(-M.Ax.Y, M.Ax.X) * (B >= 0 ? 1 : -1);
			if (FMath::Abs(B) < M.W + 24 && FMath::Abs(A) < M.L + 26 + M.Speed * Dt && A * Go > -M.L * 60)
			{
				if (M.Speed < 280) { P->Feet += FVector(Side * FMath::Min(30.f, M.W + 26 - FMath::Abs(B)), 0); if (S != ESunsetPersonState::Stumble && P->DodgeIn <= 0) { P->DodgeIn = 2; P->Bump(FVector(Side * 170 + M.V * 0.5, 0), false); if (!P->bScripted) Shout(P, ESunsetBark::NearMiss); } }
				else if (!M.Car || !Cast<UPrimitiveComponent>(M.Car->GetRootComponent()))		// real cars report their hits themselves (USunsetVehicleManager); this is for cars without a body
				{
					FSunsetDamageEvent E = Damage(M, Side); E.Location = P->Feet; P->TakeSunsetDamage(E); if (USunsetEvents* Ev = USunsetEvents::Get(this)) { Ev->Panic(P->Feet, 2500, M.Car); if (E.Responsible == Me && Me) Ev->ReportCrime(P->IsDead() || P->Health <= 0 ? ESunsetCrime::KilledPedestrian : ESunsetCrime::HitPedestrian, P->Feet, Me, P); }
				}
				break;
			}
			// somebody drives at him: jump aside
			if (!M.bLane && M.Speed > 380 && P->DodgeIn <= 0 && !P->bScripted && S != ESunsetPersonState::Dodge && S != ESunsetPersonState::Stumble && S != ESunsetPersonState::GetUp && A * Go > 0 && FMath::Abs(B) < M.W + 75)
			{
				const float T = (FMath::Abs(A) - M.L) / M.Speed; if (T > 0.85f || T < 0.12f) continue; P->DodgeIn = 2.5f; if (P->Rng.FRand() > (S == ESunsetPersonState::Sit ? 0.35f : 0.72f)) continue;
				P->Threat = M.Car; P->ThreatAt = P->Feet - FVector(M.V, 0); P->SetState(ESunsetPersonState::Dodge, 0.55f); P->Velocity = FVector(Side * 560 + M.V * 0.1, 0); Shout(P, ESunsetBark::NearMiss); if (P->Post != INDEX_NONE) { PostUser.Remove(P->Post); PostClosed.Add(P->Post, 60); P->Post = INDEX_NONE; } break;
			}
		}
		if (bFoot && MySpeed > Mob::BumpSpeed && S != ESunsetPersonState::Stumble && S != ESunsetPersonState::Fight && S != ESunsetPersonState::GetUp && FVector::DistSquared2D(P->Feet, Me->GetActorLocation()) < 62 * 62 && ((P->Feet - Me->GetActorLocation()) | MyV) > 0)
		{
			const FVector Push = MyV.GetSafeNormal2D() * FMath::Min(330.f, MySpeed * 0.65f); if (S == ESunsetPersonState::Sit) continue; P->Threat = Me; P->ThreatAt = Me->GetActorLocation(); const bool bHard = MySpeed > Mob::KnockSpeed; P->Bump(Push, bHard); if (!P->bScripted) Shout(P, ESunsetBark::Bumped);
		}
	}

}

// ------------------------------------------------------------------ reactions
void USunsetCrowd::OnPanic(const FVector& Where, float Radius, AActor* Cause)
{
	for (ASunsetPerson* P : People)
	{
		if (P->bScripted || P->IsAlarmed() || P->ScareIn > 0 || P->bPolice || P->State == ESunsetPersonState::InCar || P->State == ESunsetPersonState::Ragdoll || P->State == ESunsetPersonState::GetUp || P->IsDead() || P->State == ESunsetPersonState::Stumble) continue;
		const float D = float(FVector::Dist2D(P->Feet, Where)); if (D > Radius) continue; P->Threat = Cause; P->ThreatAt = Where; P->ScareIn = 0.08f + P->Rng.FRand() * (0.25f + 0.6f * D / Radius);
	}
}

void USunsetCrowd::Decide(ASunsetPerson* P)
{
	if (P->IsAlarmed() || P->State == ESunsetPersonState::Ragdoll || P->IsDead()) return; const float D = float(FVector::Dist2D(P->Feet, P->ThreatAt)), X = P->Rng.FRand();
	if (P->Post != INDEX_NONE) { PostUser.Remove(P->Post); PostClosed.Add(P->Post, 45); P->Post = INDEX_NONE; }
	if (D < 900 && X < 0.17f) { P->SetState(ESunsetPersonState::Cower, P->Rng.FRandRange(4, 9)); if (P->Rng.FRand() < 0.4f) Shout(P, ESunsetBark::Scared); }
	else if (D > 1100 && X < 0.24f) { P->SetState(ESunsetPersonState::Film, P->Rng.FRandRange(8, 20)); if (P->Rng.FRand() < 0.5f) Shout(P, ESunsetBark::Film); }
	else { P->RunFrom(P->Threat.Get(), P->ThreatAt, P->Rng.FRandRange(7, 15)); if (P->Rng.FRand() < 0.3f) Shout(P, ESunsetBark::Scared); }
}

void USunsetCrowd::OnCrime(ESunsetCrime Crime, const FVector& Where, APawn* Offender, AActor* Victim)
{
	if (Crime != ESunsetCrime::VehicleTheft && Crime != ESunsetCrime::HitVehicle) return;
	for (ASunsetPerson* P : People) if (P != Victim && !P->bScripted && P->State != ESunsetPersonState::InCar && !P->IsAlarmed() && P->ScareIn <= 0 && FVector::DistSquared2D(P->Feet, Where) < FMath::Square(1600.f) && P->Rng.FRand() < 0.5f) { P->Threat = Offender; P->ThreatAt = Where; P->ScareIn = P->Rng.FRandRange(0.2f, 1.f); }
}

void USunsetCrowd::React(ASunsetPerson* P, AActor* Because, ESunsetReaction What)
{
	if (!P || P->IsDead() || P->bScripted) return; if (Because) { P->Threat = Because; P->ThreatAt = Because->GetActorLocation(); }
	if (P->Post != INDEX_NONE && What != ESunsetReaction::Bumped) { PostUser.Remove(P->Post); PostClosed.Add(P->Post, 60); P->Post = INDEX_NONE; }
	const bool bPlayer = Because && Because == ASunsetCharacter::Get(this); auto Fight = [&]() { P->SetState(ESunsetPersonState::Fight, 22); P->NextBlow = 0.7f; Shout(P, ESunsetBark::Fight); };
	switch (What)
	{
	case ESunsetReaction::Scared: P->RunFrom(Because, P->ThreatAt, P->Rng.FRandRange(8, 16)); Shout(P, ESunsetBark::Scared); break;
	case ESunsetReaction::Punched: if (bPlayer && P->Brave > 0.5f) Fight(); else { P->RunFrom(Because, P->ThreatAt, 14); Shout(P, ESunsetBark::Hurt); } break;
	case ESunsetReaction::Robbed: Shout(P, ESunsetBark::Robbed); if (bPlayer && P->Brave > 0.72f) P->SetState(ESunsetPersonState::Fight, 12); else if (P->Brave < 0.35f) P->RunFrom(Because, P->ThreatAt, 10); else { P->Home = FTransform(FRotator(0, P->Yaw, 0), P->Feet); P->SetState(ESunsetPersonState::Stand, 9); P->SetPose(ESunsetPose::Phone); } break;
	case ESunsetReaction::CarHit: Shout(P, ESunsetBark::Angry); if (bPlayer && P->Brave > 0.68f) P->SetState(ESunsetPersonState::Fight, 18); else { P->Friend = Because; P->Home = FTransform(FRotator(0, P->Yaw, 0), P->Feet); P->SetState(ESunsetPersonState::Stand, P->Rng.FRandRange(7, 13)); P->PlayAnim(TEXT("Point"), false); } break;
	default: if (P->Post != INDEX_NONE) { P->SetState(ESunsetPersonState::Stand); Shout(P, ESunsetBark::Bumped); break; } if (bPlayer && P->Brave > 0.94f) Fight(); else { Shout(P, What == ESunsetReaction::Bumped ? ESunsetBark::Bumped : ESunsetBark::NearMiss); P->RejoinNet(); } break;
	}
}

TArray<FVector> USunsetCrowd::FindWalk(const FVector& From, const FVector& To) const
{
	TArray<FVector> Out; int32 EA, EB; float A, B; if (!Edges.Num() || NearestEdge(From, EA, A, true) > 6000 || NearestEdge(To, EB, B, true) > 6000 || EA == INDEX_NONE || EB == INDEX_NONE) return { To };
	if (EA != EB)
	{
		const int32 N = City->WalkNodes.Num(); TArray<float> Cost; Cost.Init(1e12f, N); TArray<int32> Prev; Prev.Init(INDEX_NONE, N); TArray<bool> Done; Done.Init(false, N); const FSunsetWalkEdge &X = City->WalkEdges[EA], &Y = City->WalkEdges[EB]; Cost[X.A] = A; Cost[X.B] = Edges[EA].Len - A;
		for (;;) { int32 Best = INDEX_NONE; for (int32 I = 0; I < N; ++I) if (!Done[I] && Cost[I] < 1e11f && (Best == INDEX_NONE || Cost[I] < Cost[Best])) Best = I; if (Best == INDEX_NONE) break; Done[Best] = true; for (int32 E : City->WalkNodes[Best].Edges) { const int32 O = City->WalkEdges[E].A == Best ? City->WalkEdges[E].B : City->WalkEdges[E].A; const float C = Cost[Best] + Edges[E].Len + (City->WalkEdges[E].bCrossing ? 500 : 0); if (C < Cost[O]) { Cost[O] = C; Prev[O] = Best; } } }
		TArray<FVector> Mid; for (int32 I = Cost[Y.A] + B < Cost[Y.B] + Edges[EB].Len - B ? Y.A : Y.B; I != INDEX_NONE; I = Prev[I]) Mid.Insert(City->WalkNodes[I].Pos, 0); Out.Add(EdgePoint(EA, A, 0)); Out.Append(Mid); Out.Add(EdgePoint(EB, B, 0));
	}
	Out.Add(To); return Out;
}

#undef LOCTEXT_NAMESPACE
