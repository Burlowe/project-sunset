#include "Core/SunsetCity.h"
#include "Sunset.h"
#include "Algo/BinarySearch.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static constexpr float GridCell = 3000.f;

FVector FSunsetLane::At(float Dist, FVector* OutDir) const
{
	if (Points.Num() < 2) { if (OutDir) *OutDir = FVector::ForwardVector; return Points.Num() ? Points[0] : FVector::ZeroVector; }
	Dist = FMath::Clamp(Dist, 0.f, Length);
	int32 I = FMath::Clamp(Algo::UpperBound(Distance, Dist) - 1, 0, Points.Num() - 2);
	const FVector D = Points[I + 1] - Points[I];
	if (OutDir)
	{
		// blend the direction over the bend so cars do not snap at each point
		const FVector Prev = (Points[I] - Points[FMath::Max(0, I - 1)]).GetSafeNormal(), Cur = D.GetSafeNormal(), Nxt = (Points[FMath::Min(Points.Num() - 1, I + 2)] - Points[I + 1]).GetSafeNormal();
		const float T = (Dist - Distance[I]) / FMath::Max(1.f, Distance[I + 1] - Distance[I]);
		const FVector A = Prev.IsNearlyZero() ? Cur : (Prev + Cur).GetSafeNormal(), B = Nxt.IsNearlyZero() ? Cur : (Cur + Nxt).GetSafeNormal();
		*OutDir = FMath::Lerp(A, B, T).GetSafeNormal(UE_SMALL_NUMBER, Cur);
	}
	return Points[I] + D * ((Dist - Distance[I]) / FMath::Max(1.f, Distance[I + 1] - Distance[I]));
}

float FSunsetLane::Project(const FVector& P, float* OutSideOffset) const
{
	float Best = TNumericLimits<float>::Max(), Out = 0.f, Off = 0.f;
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		const FVector2D A(Points[I]), B(Points[I + 1]), Q(P); const FVector2D AB = B - A;
		const float T = FMath::Clamp(float(FVector2D::DotProduct(Q - A, AB) / FMath::Max(1.0, AB.SizeSquared())), 0.f, 1.f);
		const FVector2D C = A + AB * T; const float D2 = float(FVector2D::DistSquared(Q, C));
		if (D2 < Best) { Best = D2; Out = Distance[I] + T * (Distance[I + 1] - Distance[I]); Off = FMath::Sign(float(FVector2D::CrossProduct(AB, Q - A))) * FMath::Sqrt(D2); }
	}
	if (OutSideOffset) *OutSideOffset = Off;
	return Out;
}

USunsetCity* USunsetCity::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetCity>() : nullptr;
}

void USunsetCity::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (const UWorld* World = GetWorld(); World && World->IsGameWorld()) Load();
}

namespace
{
	using FObj = TSharedPtr<FJsonObject>; using FArr = TArray<TSharedPtr<FJsonValue>>;
	FVector Vec(const TSharedPtr<FJsonValue>& V) { const FArr& A = V->AsArray(); return FVector(A[0]->AsNumber(), A[1]->AsNumber(), A.Num() > 2 ? A[2]->AsNumber() : 0.0) * 100.0; }
	double Num(const FObj& O, const TCHAR* K, double D = 0) { double V = D; O->TryGetNumberField(K, V); return V; }
	bool Flag(const FObj& O, const TCHAR* K) { bool V = false; O->TryGetBoolField(K, V); return V; }
	FString Str(const FObj& O, const TCHAR* K) { FString V; O->TryGetStringField(K, V); return V; }
	TArray<int32> Ints(const FObj& O, const TCHAR* K) { TArray<int32> R; const FArr* A; if (O->TryGetArrayField(K, A)) for (auto& V : *A) R.Add(int32(V->AsNumber())); return R; }
	const FArr& Arr(const FObj& O, const TCHAR* K) { static const FArr None; const FArr* A = nullptr; return O->TryGetArrayField(K, A) ? *A : None; }
	void Spots(const FObj& Root, const TCHAR* K, TArray<FSunsetSpot>& Out)
	{
		for (auto& V : Arr(Root, K)) { const FObj O = V->AsObject(); FSunsetSpot S; S.Transform = FTransform(FRotator(0, Num(O, TEXT("yaw")), 0), Vec(O->TryGetField(TEXT("p")))); S.Kind = FName(*Str(O, TEXT("kind"))); S.District = FName(*Str(O, TEXT("district"))); Out.Add(S); }
	}
}

void USunsetCity::Load()
{
	FString Text; const FString Path = FPaths::ProjectContentDir() / TEXT("Data/city.json");
	FObj Root;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) { UE_LOG(LogSunset, Warning, TEXT("City data missing or broken: %s"), *Path); return; }
	for (auto& V : Arr(Root, TEXT("nodes")))
	{
		const FObj O = V->AsObject(); FSunsetNode N; N.Id = Nodes.Num(); N.Pos = Vec(O->TryGetField(TEXT("p"))); N.bLights = Flag(O, TEXT("lights")); N.Phases = int32(Num(O, TEXT("phases"), 2));
		N.GreenTime = Num(O, TEXT("green"), 14); N.Offset = Num(O, TEXT("offset")); Nodes.Add(N);
	}
	for (auto& V : Arr(Root, TEXT("lanes")))
	{
		const FObj O = V->AsObject(); FSunsetLane L; L.Id = Lanes.Num();
		for (auto& P : Arr(O, TEXT("pts"))) L.Points.Add(Vec(P));
		L.Distance.Add(0); for (int32 I = 1; I < L.Points.Num(); ++I) L.Distance.Add(L.Distance.Last() + FVector::Dist(L.Points[I - 1], L.Points[I]));
		L.Length = L.Distance.Last(); L.SpeedLimit = Num(O, TEXT("speed"), 50); L.bJunction = Flag(O, TEXT("junction")); L.FromNode = int32(Num(O, TEXT("from"), -1)); L.ToNode = int32(Num(O, TEXT("to"), -1));
		L.Next = Ints(O, TEXT("next")); L.Side = Ints(O, TEXT("side")); L.Conflicts = Ints(O, TEXT("conflicts")); L.SignalNode = int32(Num(O, TEXT("signal"), -1)); L.SignalPhase = int32(Num(O, TEXT("phase"))); L.bStopSign = Flag(O, TEXT("stop")); L.Road = FName(*Str(O, TEXT("road")));
		if (!L.bJunction) for (const FVector& P : L.Points) LaneGrid.FindOrAdd(FIntPoint(FMath::FloorToInt(P.X / GridCell), FMath::FloorToInt(P.Y / GridCell))).AddUnique(L.Id);
		Lanes.Add(MoveTemp(L));
	}
	for (auto& V : Arr(Root, TEXT("walk_nodes"))) { FSunsetWalkNode N; N.Pos = Vec(V); WalkNodes.Add(N); }
	for (auto& V : Arr(Root, TEXT("walk_edges")))
	{
		const FObj O = V->AsObject(); FSunsetWalkEdge E; E.A = int32(Num(O, TEXT("a"))); E.B = int32(Num(O, TEXT("b"))); E.Width = Num(O, TEXT("w"), 2.5) * 100; E.Length = FVector::Dist(WalkNodes[E.A].Pos, WalkNodes[E.B].Pos);
		E.SignalNode = int32(Num(O, TEXT("signal"), -1)); E.SignalPhase = int32(Num(O, TEXT("phase"))); E.bCrossing = Flag(O, TEXT("crossing")); E.Kind = FName(*Str(O, TEXT("kind")));
		const int32 Id = WalkEdges.Add(E); WalkNodes[E.A].Edges.Add(Id); WalkNodes[E.B].Edges.Add(Id);
	}
	for (auto& V : Arr(Root, TEXT("pois")))
	{
		const FObj O = V->AsObject(); FSunsetPoi P; P.Id = FName(*Str(O, TEXT("id"))); P.Type = FName(*Str(O, TEXT("type"))); P.Name = FText::FromString(Str(O, TEXT("name")));
		P.Transform = FTransform(FRotator(0, Num(O, TEXT("yaw")), 0), Vec(O->TryGetField(TEXT("p")))); P.Radius = Num(O, TEXT("r"), 2) * 100; Pois.Add(P);
	}
	Spots(Root, TEXT("parking"), Parking); Spots(Root, TEXT("seats"), Seats); Spots(Root, TEXT("street_lights"), StreetLights);
	for (auto& V : Arr(Root, TEXT("districts")))
	{
		const FObj O = V->AsObject(); FSunsetDistrict D; D.Id = FName(*Str(O, TEXT("id"))); D.Name = FText::FromString(Str(O, TEXT("name"))); for (auto& P : Arr(O, TEXT("poly"))) D.Polygon.Add(FVector2D(Vec(P))); Districts.Add(D);
	}
	for (auto& V : Arr(Root, TEXT("bounds"))) Bounds += FVector2D(Vec(V));
	bLoaded = true;
	UE_LOG(LogSunset, Display, TEXT("City: %d lanes, %d junctions, %d walk nodes, %d places, %d parking spots"), Lanes.Num(), Nodes.Num(), WalkNodes.Num(), Pois.Num(), Parking.Num());
}

const FSunsetPoi* USunsetCity::FindPoi(FName Id) const { return Pois.FindByPredicate([Id](const FSunsetPoi& P) { return P.Id == Id; }); }

const FSunsetPoi* USunsetCity::NearestPoi(FName Type, const FVector& To) const
{
	const FSunsetPoi* Best = nullptr; double BD = TNumericLimits<double>::Max();
	for (const FSunsetPoi& P : Pois) if (P.Type == Type) { const double D = FVector::DistSquared2D(P.Transform.GetLocation(), To); if (D < BD) { BD = D; Best = &P; } }
	return Best;
}

int32 USunsetCity::NearestLane(const FVector& P, float& OutDist, const FVector& WantedDir, float MaxOff) const
{
	int32 Best = INDEX_NONE; float BestCost = MaxOff; const int32 R = FMath::CeilToInt(MaxOff / GridCell);
	const FIntPoint C(FMath::FloorToInt(P.X / GridCell), FMath::FloorToInt(P.Y / GridCell)); TSet<int32> Seen;
	for (int32 X = -R; X <= R; ++X) for (int32 Y = -R; Y <= R; ++Y)
		if (const TArray<int32>* Cell = LaneGrid.Find(C + FIntPoint(X, Y))) for (int32 Id : *Cell)
		{
			bool bDup = false; Seen.Add(Id, &bDup); if (bDup) continue;
			float Off; const float D = Lanes[Id].Project(P, &Off); float Cost = FMath::Abs(Off);
			if (!WantedDir.IsNearlyZero()) { FVector Dir; Lanes[Id].At(D, &Dir); Cost += (1.f - float(Dir | WantedDir.GetSafeNormal2D())) * 600.f; }
			if (Cost < BestCost) { BestCost = Cost; Best = Id; OutDist = D; }
		}
	return Best;
}

int32 USunsetCity::NearestWalkNode(const FVector& P) const
{
	int32 Best = INDEX_NONE; double BD = TNumericLimits<double>::Max();
	for (int32 I = 0; I < WalkNodes.Num(); ++I) { const double D = FVector::DistSquared2D(WalkNodes[I].Pos, P); if (D < BD) { BD = D; Best = I; } }
	return Best;
}

TArray<int32> USunsetCity::FindRoute(int32 FromLane, float FromDist, int32 ToLane) const
{
	TArray<int32> Path; if (!Lanes.IsValidIndex(FromLane) || !Lanes.IsValidIndex(ToLane)) return Path;
	TArray<float> Cost; Cost.Init(TNumericLimits<float>::Max(), Lanes.Num()); TArray<int32> Prev; Prev.Init(INDEX_NONE, Lanes.Num());
	using FItem = TPair<float, int32>; auto Less = [](const FItem& A, const FItem& B) { return A.Key < B.Key; };
	TArray<FItem> Open; const FVector Goal = Lanes[ToLane].Points[0];
	auto Expand = [&](int32 L, float Base)
	{
		auto Visit = [&](int32 N, float Extra) { const float C = Base + Extra; if (C < Cost[N]) { Cost[N] = C; Prev[N] = L; Open.HeapPush(FItem(C + float(FVector::Dist(Lanes[N].Points.Last(), Goal)) * 0.9f, N), Less); } };
		for (int32 N : Lanes[L].Next) Visit(N, Lanes[N].Length / FMath::Max(20.f, Lanes[N].SpeedLimit) * 50.f + (Lanes[N].bJunction ? 800.f : 0.f));
		for (int32 N : Lanes[L].Side) Visit(N, 1500.f);
	};
	Expand(FromLane, Lanes[FromLane].Length - FromDist);	// the start lane itself may be reached again by driving round the block
	while (Open.Num())
	{
		FItem It; Open.HeapPop(It, Less); const int32 L = It.Value;
		if (L == ToLane) { int32 I = L; do { Path.Insert(I, 0); I = Prev[I]; } while (I != FromLane && I != INDEX_NONE && Path.Num() < Lanes.Num()); Path.Insert(FromLane, 0); return Path; }
		Expand(L, Cost[L]);
	}
	return Path;
}

TArray<FVector> USunsetCity::FindRoutePoints(const FVector& From, const FVector& To, const FVector& FromDir) const
{
	TArray<FVector> Out; float A = 0, B = 0; const int32 LA = NearestLane(From, A, FromDir), LB = NearestLane(To, B); if (LA == INDEX_NONE || LB == INDEX_NONE) return Out;
	if (LA == LB && B >= A) { Out = { Lanes[LA].At(A), Lanes[LA].At(B) }; return Out; }
	const TArray<int32> R = FindRoute(LA, A, LB);
	for (int32 I = 0; I < R.Num(); ++I)
	{
		const FSunsetLane& L = Lanes[R[I]]; const float S = I == 0 ? A : 0.f, E = I == R.Num() - 1 ? B : L.Length; if (I + 1 < R.Num() && L.Side.Contains(R[I + 1])) continue;
		Out.Add(L.At(S)); for (int32 P = 0; P < L.Points.Num(); ++P) if (L.Distance[P] > S && L.Distance[P] < E) Out.Add(L.Points[P]); Out.Add(L.At(E));
	}
	return Out;
}

const FSunsetDistrict* USunsetCity::DistrictAt(const FVector& P) const
{
	const FVector2D Q(P);
	for (const FSunsetDistrict& D : Districts)
	{
		bool bIn = false; for (int32 I = 0, J = D.Polygon.Num() - 1; I < D.Polygon.Num(); J = I++) { const FVector2D &A = D.Polygon[I], &B = D.Polygon[J]; if ((A.Y > Q.Y) != (B.Y > Q.Y) && Q.X < (B.X - A.X) * (Q.Y - A.Y) / (B.Y - A.Y) + A.X) bIn = !bIn; }
		if (bIn) return &D;
	}
	return nullptr;
}

int32 USunsetCity::SignalPhaseNow(int32 Node, bool& bOutYellow) const
{
	bOutYellow = false; if (!Nodes.IsValidIndex(Node) || !Nodes[Node].bLights) return INDEX_NONE;
	const FSunsetNode& N = Nodes[Node]; const float Step = N.GreenTime + N.YellowTime + N.AllRedTime; const float T = FMath::Fmod(GetWorld()->GetTimeSeconds() + N.Offset, Step * N.Phases);
	const int32 Phase = FMath::Min(int32(T / Step), N.Phases - 1); const float In = T - Phase * Step;
	if (In > N.GreenTime + N.YellowTime) return INDEX_NONE;
	bOutYellow = In > N.GreenTime; return Phase;
}

bool USunsetCity::IsGreen(const FSunsetLane& Lane, bool& bOutYellow) const
{
	bOutYellow = false; if (Lane.SignalNode == INDEX_NONE) return true;
	const bool b = SignalPhaseNow(Lane.SignalNode, bOutYellow) == Lane.SignalPhase; if (!b) bOutYellow = false; return b;
}
