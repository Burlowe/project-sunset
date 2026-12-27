#include "Missions/SunsetMissionData.h"
#include "Sunset.h"
#include "Core/SunsetCity.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Missions/SunsetPathDriver.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

FSunsetJson FSunsetJson::File(const TCHAR* Name)
{
	FString Text; TSharedPtr<FJsonObject> Root; const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / Name;
	if (!FFileHelper::LoadFileToString(Text, *Path)) { UE_LOG(LogSunset, Warning, TEXT("Data file missing: %s"), *Path); return FSunsetJson(); }
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root) UE_LOG(LogSunset, Error, TEXT("%s: %s"), *Path, *Reader->GetErrorMessage());
	return FSunsetJson(Root);
}
double FSunsetJson::Num(const TCHAR* K, double Default) const { double V = Default; if (O) O->TryGetNumberField(K, V); return V; }
bool FSunsetJson::Flag(const TCHAR* K, bool Default) const { bool V = Default; if (O) O->TryGetBoolField(K, V); return V; }
FString FSunsetJson::Str(const TCHAR* K) const { FString V; if (O) O->TryGetStringField(K, V); return V; }
FSunsetJson FSunsetJson::Obj(const TCHAR* K) const { const TSharedPtr<FJsonObject>* V = nullptr; return O && O->TryGetObjectField(K, V) ? FSunsetJson(*V) : FSunsetJson(); }
TArray<FSunsetJson> FSunsetJson::List(const TCHAR* K) const
{
	TArray<FSunsetJson> Out; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; const TSharedPtr<FJsonObject>* V = nullptr;
	if (O && O->TryGetArrayField(K, A)) for (const auto& E : *A) if (E->TryGetObject(V)) Out.Add(FSunsetJson(*V));
	return Out;
}
TArray<FString> FSunsetJson::Strings(const TCHAR* K) const
{
	TArray<FString> Out; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; FString S;
	if (O && O->TryGetArrayField(K, A)) { for (const auto& E : *A) if (E->TryGetString(S)) Out.Add(S); } else if (O && O->TryGetStringField(K, S)) Out.Add(S);
	return Out;
}
FLinearColor FSunsetJson::Color(const TCHAR* K, const FLinearColor& Default) const { const FString S = Str(K); return S.IsEmpty() ? Default : FLinearColor(FColor::FromHex(S)); }
TArray<FSunsetLine> FSunsetJson::Lines(const TCHAR* K) const
{
	TArray<FSunsetLine> Out; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; const TArray<TSharedPtr<FJsonValue>>* L = nullptr;
	if (O && O->TryGetArrayField(K, A)) for (const auto& E : *A) if (E->TryGetArray(L) && L->Num() >= 2)
	{
		const FString Text = (*L)[1]->AsString(); FSunsetLine N; N.Who = FText::FromString((*L)[0]->AsString()); N.Text = FText::FromString(Text);
		N.Seconds = L->Num() > 2 ? float((*L)[2]->AsNumber()) : FMath::Clamp(0.9f + Text.Len() * 0.058f, 1.7f, 6.5f); Out.Add(N);
	}
	return Out;
}

// --- places

static int32 JunctionOf(const USunsetCity& City, FName A, FName B)
{
	TSet<int32> OnA; for (const FSunsetLane& L : City.Lanes) if (L.Road == A) { OnA.Add(L.FromNode); OnA.Add(L.ToNode); }
	for (const FSunsetLane& L : City.Lanes) if (L.Road == B) { if (OnA.Contains(L.FromNode)) return L.FromNode; if (OnA.Contains(L.ToNode)) return L.ToNode; }
	return INDEX_NONE;
}
static int32 JunctionOf(const USunsetCity& City, const FString& Spec)
{
	FString A, B; return Spec.StartsWith(TEXT("x:")) && Spec.RightChop(2).Split(TEXT("/"), &A, &B) ? JunctionOf(City, FName(*A), FName(*B)) : INDEX_NONE;
}

FVector FSunsetPlace::Ground(const UWorld* World, const FVector& P)
{
	FHitResult Hit; FCollisionObjectQueryParams Q(ECC_WorldStatic);
	return World && World->LineTraceSingleByObjectType(Hit, P + FVector(0, 0, 250), P - FVector(0, 0, 900), Q) ? FVector(P.X, P.Y, Hit.ImpactPoint.Z) : P;
}

FSunsetPlace FSunsetPlace::Clear(const UWorld* World, bool bCar) const
{
	if (!World || !bOk) return *this; FCollisionResponseParams R; R.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore); R.CollisionResponse.SetResponse(ECC_Vehicle, ECR_Ignore); R.CollisionResponse.SetResponse(ECC_PhysicsBody, ECR_Ignore);
	const FCollisionShape Shape = bCar ? FCollisionShape::MakeBox(FVector(235, 95, 45)) : FCollisionShape::MakeCapsule(38.f, 72.f); const FQuat Q = Transform().GetRotation();
	const auto Free = [&](const FVector& P) { return !World->OverlapBlockingTestByChannel(P + FVector(0, 0, 100), Q, ECC_Pawn, Shape, FCollisionQueryParams::DefaultQueryParam, R); };
	if (Free(Pos)) return *this;
	for (const float Far : { 60.f, 110.f, 170.f, 240.f, 320.f, 420.f }) for (int32 I = 0; I < 12; ++I)
	{
		const FVector P = Ground(World, Pos + FRotator(0, Yaw + I * 30.f, 0).Vector() * Far); if (FMath::Abs(P.Z - Pos.Z) < 35.f && Free(P)) { FSunsetPlace N = *this; N.Pos = P; return N; }
	}
	return *this;
}

FSunsetPlace FSunsetPlace::Resolve(const UWorld* World, const FString& Spec)
{
	FSunsetPlace R; const USunsetCity* City = USunsetCity::Get(World); FString Base = Spec, Off; Spec.Split(TEXT("@"), &Base, &Off);
	TArray<FString> P; Base.ParseIntoArray(P, TEXT(":"));
	const auto Near = [&](int32 I) -> const FSunsetPoi* { return City && P.IsValidIndex(I) ? City->FindPoi(FName(*P[I])) : nullptr; };
	if (P.Num() && P[0] == TEXT("park"))
	{
		if (const FSunsetPoi* Poi = Near(1))
		{
			const FVector C = Poi->Transform.GetLocation(); TArray<const FSunsetSpot*> S; for (const FSunsetSpot& X : City->Parking) S.Add(&X);
			S.Sort([&C](const FSunsetSpot& A, const FSunsetSpot& B) { return FVector::DistSquared2D(A.Transform.GetLocation(), C) < FVector::DistSquared2D(B.Transform.GetLocation(), C); });
			const int32 N = P.IsValidIndex(2) ? FCString::Atoi(*P[2]) : 0; if (S.IsValidIndex(N)) { R.Pos = S[N]->Transform.GetLocation(); R.Yaw = S[N]->Transform.Rotator().Yaw; R.bOk = true; }
		}
	}
	else if (P.Num() && P[0] == TEXT("road"))
	{
		float D = 0; if (const FSunsetPoi* Poi = Near(1)) if (const int32 L = City->NearestLane(Poi->Transform.GetLocation(), D); L != INDEX_NONE)
		{
			FVector Dir; R.Pos = City->Lanes[L].At(D + (P.IsValidIndex(2) ? FCString::Atof(*P[2]) * 100.f : 0.f), &Dir); R.Yaw = Dir.Rotation().Yaw; R.bOk = true;
		}
	}
	else if (P.Num() && P[0] == TEXT("x")) { if (City) if (const int32 N = JunctionOf(*City, Base); N != INDEX_NONE) { R.Pos = City->Nodes[N].Pos; R.bOk = true; } }
	else if (Base.Contains(TEXT(","))) { TArray<FString> N; Base.ParseIntoArray(N, TEXT(",")); R.Pos = FVector(FCString::Atod(*N[0]), FCString::Atod(*N[1]), 0.2) * 100; R.Yaw = N.IsValidIndex(2) ? FCString::Atof(*N[2]) : 0.f; R.bOk = true; }
	else if (const FSunsetPoi* Poi = Near(0)) { R.Pos = Poi->Transform.GetLocation(); R.Yaw = Poi->Transform.Rotator().Yaw; R.bOk = true; }
	if (!R.bOk) { UE_LOG(LogSunset, Warning, TEXT("Missions: unknown place \"%s\""), *Spec); return R; }
	if (!Off.IsEmpty())
	{
		TArray<FString> N; Off.ParseIntoArray(N, TEXT(","));
		R.Pos += FRotator(0, R.Yaw, 0).RotateVector(FVector(FCString::Atof(*N[0]), N.IsValidIndex(1) ? FCString::Atof(*N[1]) : 0.f, 0) * 100.f); if (N.IsValidIndex(2)) R.Yaw += FCString::Atof(*N[2]);
	}
	R.Pos = Ground(World, R.Pos); return R;
}

// --- roads

/** One piece of a drive: a street entered on lane A and left on lane B, or a turn, where both are the same. */
struct FSunsetPiece { int32 A, B; };

/** Lanes that lead through the junctions, chosen so that each really continues into the next; changes the lane on the way where a turn needs it. */
static bool ChainLanes(const USunsetCity& City, const TArray<int32>& Nodes, int32 I, int32 From, TArray<FSunsetPiece>& Out)
{
	if (I + 1 >= Nodes.Num()) return true;
	for (const FSunsetLane& L : City.Lanes) if (!L.bJunction && L.FromNode == Nodes[I] && L.ToNode == Nodes[I + 1])
	{
		TArray<int32> Enter = { L.Id }; if (From != INDEX_NONE) Enter.Append(L.Side);
		for (const int32 E : Enter)
		{
			if (City.Lanes[E].FromNode != L.FromNode || City.Lanes[E].ToNode != L.ToNode) continue; int32 Turn = INDEX_NONE;
			if (From != INDEX_NONE) { for (const int32 J : City.Lanes[From].Next) if (City.Lanes[J].Next.Contains(E)) { Turn = J; break; } if (Turn == INDEX_NONE) continue; }
			const int32 Keep = Out.Num(); if (Turn != INDEX_NONE) Out.Add({Turn, Turn}); Out.Add({E, L.Id});
			if (ChainLanes(City, Nodes, I + 1, L.Id, Out)) return true;
			Out.SetNum(Keep);
		}
	}
	return false;
}

/** Adds the junctions on the shortest way from A to B, without A. */
static void Between(const USunsetCity& City, int32 A, int32 B, TArray<int32>& Out)
{
	TMap<int32, float> Cost; TMap<int32, int32> Prev; TSet<int32> Closed; Cost.Add(A, 0.f);
	while (true)
	{
		int32 N = INDEX_NONE; float C = MAX_flt; for (const auto& X : Cost) if (!Closed.Contains(X.Key) && X.Value < C) { C = X.Value; N = X.Key; }
		if (N == INDEX_NONE || N == B) break; Closed.Add(N);
		for (const FSunsetLane& L : City.Lanes) if (!L.bJunction && L.FromNode == N && L.ToNode != INDEX_NONE) if (const float X = C + L.Length + 1500.f; X < (Cost.Contains(L.ToNode) ? Cost[L.ToNode] : MAX_flt)) { Cost.Add(L.ToNode, X); Prev.Add(L.ToNode, N); }
	}
	TArray<int32> Way; for (int32 N = B; N != A; N = Prev[N]) { Way.Insert(N, 0); if (!Prev.Contains(N)) break; }
	Out.Append(Way);
}

TArray<FVector> SunsetRoadPath(const UWorld* World, const TArray<FString>& Through, bool bLoop)
{
	TArray<FVector> P; const USunsetCity* City = USunsetCity::Get(World); if (!City || Through.Num() < 2) return P;
	TArray<int32> Nodes;
	for (const FString& S : Through)
	{
		const int32 N = JunctionOf(*City, S); if (N == INDEX_NONE) { UE_LOG(LogSunset, Warning, TEXT("Missions: no junction \"%s\""), *S); continue; }
		if (Nodes.Num()) Between(*City, Nodes.Last(), N, Nodes); else Nodes.Add(N);
	}
	if (bLoop && Nodes.Num() > 1) { const int32 Second = Nodes[1]; Between(*City, Nodes.Last(), Nodes[0], Nodes); Nodes.Add(Second); }	// one more street, so the closing turn is a real lane too
	TArray<FSunsetPiece> Way;
	if (ChainLanes(*City, Nodes, 0, INDEX_NONE, Way))
	{
		if (bLoop) Way[0] = Way.Pop();
		for (const FSunsetPiece& X : Way)
		{
			const FSunsetLane &A = City->Lanes[X.A], &B = City->Lanes[X.B]; if (X.A == X.B) { P.Append(A.Points); continue; }
			const int32 N = FMath::Max(2, FMath::CeilToInt(A.Length / 600.f)); for (int32 I = 0; I <= N; ++I) { const float T = float(I) / N; P.Add(FMath::Lerp(A.At(T * A.Length), B.At(T * B.Length), FMath::SmoothStep(0.1f, 0.9f, T))); }
		}
	}
	else for (const FString& S : Through)
	{
		const FSunsetPlace To = FSunsetPlace::Resolve(World, S);
		if (P.Num()) P.Append(City->FindRoutePoints(P.Last(), To.Pos, P.Num() > 1 ? P.Last() - P[P.Num() - 2] : FVector::ZeroVector)); else P.Add(To.Pos);
	}
	if (!Way.Num()) UE_LOG(LogSunset, Warning, TEXT("Missions: no unbroken lane route through %s"), *FString::Join(Through, TEXT(" ")));
	P = FSunsetTrack::Even(P, bLoop); const int32 N = P.Num();
	const auto At = [&](int32 I) { return bLoop ? (I % N + N) % N : FMath::Clamp(I, 0, N - 1); };
	for (int32 Pass = 0; Pass < 2 && N > 4; ++Pass) { const TArray<FVector> Q = P; for (int32 I = bLoop ? 0 : 1; I < (bLoop ? N : N - 1); ++I) P[I] = Q[At(I - 1)] * 0.25 + Q[I] * 0.5 + Q[At(I + 1)] * 0.25; }
	// tight right turns pass close to the lamp and signal posts on the corner: swing out there
	constexpr float Swing = 130.f, SwingLeft = 25.f; TArray<float> Out; Out.SetNum(N);
	for (int32 I = 0; I < N; ++I) { const FVector A = (P[I] - P[At(I - 2)]).GetSafeNormal2D(), B = (P[At(I + 2)] - P[I]).GetSafeNormal2D(); const float K = float(A.X * B.Y - A.Y * B.X); Out[I] = K > 0.f ? -Swing * FMath::Clamp(K / 0.5f, 0.f, 1.f) : SwingLeft * FMath::Clamp(-K / 0.5f, 0.f, 1.f); }
	for (int32 Pass = 0; Pass < 5 && N > 4; ++Pass) { const TArray<float> Q = Out; for (int32 I = 0; I < N; ++I) Out[I] = Pass < 2 ? (FMath::Abs(Q[At(I - 1)]) > FMath::Abs(Q[I]) ? Q[At(I - 1)] : FMath::Abs(Q[At(I + 1)]) > FMath::Abs(Q[I]) ? Q[At(I + 1)] : Q[I]) : Q[At(I - 1)] * 0.25f + Q[I] * 0.5f + Q[At(I + 1)] * 0.25f; }
	const TArray<FVector> Line = P; for (int32 I = 0; I < N; ++I) { const FVector D = (Line[At(I + 1)] - Line[At(I - 1)]).GetSafeNormal2D(); P[I] += FVector(-D.Y, D.X, 0) * Out[I]; }
	return P;
}

FText SunsetMoney(int32 Amount)
{
	FString S = FString::FromInt(FMath::Abs(Amount)); for (int32 I = S.Len() - 3; I > 0; I -= 3) S.InsertAt(I, TEXT("."));
	return FText::FromString((Amount < 0 ? TEXT("-$") : TEXT("$")) + S);
}
FText SunsetClock(float Seconds) { const int32 S = FMath::Max(0, FMath::CeilToInt(Seconds)); return FText::FromString(FString::Printf(TEXT("%d:%02d"), S / 60, S % 60)); }
