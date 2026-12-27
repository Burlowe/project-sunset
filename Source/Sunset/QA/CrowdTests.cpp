#include "QA/CrowdTests.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetTrafficDriver.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Engine/World.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"

// ------------------------------------------------------------------ four quiet minutes
void USunsetTest_Crowd::Step(float Dt, float Time)
{
	Observe(FVector(-500, 5000, 15), 30); if (Time < 5) return; const auto& People = Crowd->GetPeople(); ++Samples; SumMs += Crowd->LastMs; Min = FMath::Min(Min, People.Num()); Max = FMath::Max(Max, People.Num());
	for (int32 I = 0; I < People.Num(); ++I)
	{
		ASunsetPerson* P = People[I]; const ESunsetPersonState S = P->GetState(); if (S == ESunsetPersonState::Dead || S == ESunsetPersonState::Ragdoll) { if (!Told.Contains(P->GetUniqueID())) { Told.Add(P->GetUniqueID()); ++Hits; UE_LOG(LogSunset, Display, TEXT("[crowd] %.0f somebody was hit at %s"), Time, *P->GetFeet().ToCompactString()); } continue; }
		const FVector F = P->GetFeet(); bool bZebra = false;
		for (const FSunsetCrosser& C : Crowd->GetCrossers()) if (!C.bWaiting) { const FSunsetWalkEdge& W = City->WalkEdges[C.Edge]; const FVector A = City->WalkNodes[W.A].Pos, D = (City->WalkNodes[W.B].Pos - A).GetSafeNormal2D(); if (FMath::Abs(float((F - A) | D) - C.T) < 200 && FMath::Abs(float(FVector::CrossProduct(D, F - A).Z)) < 230) bZebra = true; }
		float S0; const int32 L = City->NearestLane(F, S0, FVector::ZeroVector, 900); float Side = 1e9f; if (L != INDEX_NONE && S0 > 5 && S0 < City->Lanes[L].Length - 5) City->Lanes[L].Project(F, &Side);
		if (!bZebra && FMath::Abs(Side) < 165) { ++Off; if (!Told.Contains(P->GetUniqueID())) { Told.Add(P->GetUniqueID()); UE_LOG(LogSunset, Display, TEXT("[crowd] %.0f on the road: state %d at %s, lane %d side %.0f"), Time, int32(S), *F.ToCompactString(), L, Side); } }
		if (S != ESunsetPersonState::Walk) Still.Remove(P); else { float& T = Still.FindOrAdd(P); T = P->GetSpeed() < 15 ? T + Dt : 0; WorstStill = FMath::Max(WorstStill, T); if (T > 12 && T - Dt <= 12) UE_LOG(LogSunset, Display, TEXT("[crowd] walks but stands 12 s at %s: %s"), *F.ToCompactString(), *P->Describe()); }
	}
	// who steps on a crossing at red?
	for (const FSunsetCrosser& C : Crowd->GetCrossers()) if (!C.bWaiting && C.Speed > 20) { const FSunsetWalkEdge& W = City->WalkEdges[C.Edge]; const float Len = float(FVector::Dist2D(City->WalkNodes[W.A].Pos, City->WalkNodes[W.B].Pos)), From = C.Dir > 0 ? C.T : Len - C.T; if (W.SignalNode != INDEX_NONE && From > 150 && From < 150 + C.Speed * Dt * 1.01f) { ++Starts; bool bY; if (City->SignalPhaseNow(W.SignalNode, bY) != W.SignalPhase) { ++RedStarts; UE_LOG(LogSunset, Display, TEXT("[crowd] %.1f crosses at red: edge %d, light since %.1f s"), Time, C.Edge, Traffic->SignalAge(W.SignalNode)); for (const ASunsetPerson* P : People) if (FVector::Dist2D(P->GetFeet(), City->WalkNodes[C.Dir > 0 ? W.A : W.B].Pos) < 450) UE_LOG(LogSunset, Display, TEXT("    %s"), *P->Describe()); } } }
	if (int32(Time * 2) != int32((Time - Dt) * 2)) for (int32 I = 0; I < People.Num(); ++I) for (int32 J = I + 1; J < People.Num(); ++J) { ++Pairs; if (FVector::Dist2D(People[I]->GetFeet(), People[J]->GetFeet()) < 28) ++Overlaps; }
	if (Time < 245) return;
	Note(TEXT("people min"), Min); Note(TEXT("people max"), Max); Note(TEXT("crowd ms per frame"), SumMs / Samples); Note(TEXT("people inside each other, share of pairs"), double(Overlaps) / FMath::Max(1, Pairs)); Note(TEXT("crossings started"), Starts); Note(TEXT("longest pause while walking s"), WorstStill); Note(TEXT("people hit by traffic"), Hits);
	Check(Min >= 40 && Max <= 70, FString::Printf(TEXT("40 to 70 people (%d to %d)"), Min, Max)); Check(Off == 0, FString::Printf(TEXT("nobody walks on the road outside a crossing (%d samples)"), Off)); Check(Starts > 10 && RedStarts == 0, FString::Printf(TEXT("nobody starts to cross at red (%d of %d)"), RedStarts, Starts)); Check(Hits == 0, FString::Printf(TEXT("traffic hits nobody (%d)"), Hits)); Check(WorstStill < 25, FString::Printf(TEXT("walkers do not get stuck (%.0f s)"), WorstStill)); Finish();
}

// ------------------------------------------------------------------ reactions
void USunsetTest_CrowdReact::Begin()
{
	Super::Begin(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnCrime.AddWeakLambda(this, [this](ESunsetCrime C, const FVector&, APawn*, AActor*) { ++Crimes; if (C == ESunsetCrime::KilledPedestrian) ++Killed; });
}

void USunsetTest_CrowdReact::Step(float Dt, float Time)
{
	At += Dt; ASunsetCharacter* Me = ASunsetCharacter::Get(this); USunsetEvents* E = USunsetEvents::Get(this); auto Next = [&]() { ++Stage; At = 0; bDown = bFought = false; };
	auto Nearest = [&](const FVector& P) { ASunsetPerson* Best = nullptr; double D = 1e18; for (ASunsetPerson* X : Crowd->GetPeople()) { const double Q = FVector::DistSquared2D(X->GetFeet(), P); if (Q < D && !X->IsScripted() && (X->GetState() == ESunsetPersonState::Walk || X->GetState() == ESunsetPersonState::Stand)) { D = Q; Best = X; } } return Best; };
	switch (Stage)
	{
	case 0: Observe(FVector(-500, 5000, 15), 30); if (At > 6) { A = Nearest(FVector(-500, 5000, 0)); Where = A->GetFeet(); Before.Reset(); for (ASunsetPerson* P : Crowd->GetPeople()) if (FVector::Dist2D(P->GetFeet(), Where) < 3000 && P->GetState() != ESunsetPersonState::Sit) Before.Add(P, float(FVector::Dist2D(P->GetFeet(), Where))); E->Panic(Where, 3000, nullptr); Next(); } break;
	case 1: if (At > 5) { int32 Alarmed = 0, Away = 0; for (auto& P : Before) if (P.Key.IsValid()) { UE_LOG(LogSunset, Display, TEXT("[panic] was %.0f now %.0f: %s"), P.Value, FVector::Dist2D(P.Key->GetFeet(), Where), *P.Key->Describe()); Alarmed += P.Key->IsAlarmed(); Away += FVector::Dist2D(P.Key->GetFeet(), Where) > P.Value + 400; } Note(TEXT("people near the panic"), Before.Num()); Note(TEXT("alarmed after 5 s"), Alarmed); Note(TEXT("ran more than 4 m away"), Away); Check(Before.Num() >= 3 && Alarmed + Away >= Before.Num() * 0.6f && Away >= Before.Num() * 0.4f, TEXT("panic makes people flee")); Next(); } break;
	case 2:		// punches by the player
		if (At < 25) break; A = Nearest(FVector(-500, 5000, 0)); if (!A.IsValid() || !Me) { Check(false, TEXT("somebody to punch")); Finish(); return; } Me->PlaceAt(A->GetFeet() + FVector(110, 0, 0), 180); Traffic->SetFakeObserver(nullptr); Crimes = 0; { FSunsetDamageEvent D; D.Amount = 15; D.Type = ESunsetDamage::Melee; D.Impulse = FVector(-250, 0, 0); D.Responsible = Me; D.Causer = Me; A->TakeSunsetDamage(D); } Next(); break;
	case 3: if (A.IsValid()) { bFought |= A->GetState() == ESunsetPersonState::Fight; bDown |= A->GetState() == ESunsetPersonState::Flee; } if (At > 1.6f) { Check(bFought || bDown, FString::Printf(TEXT("a punched person fights back or runs (%s)"), bFought ? TEXT("fights") : TEXT("runs"))); if (A.IsValid() && A->GetState() != ESunsetPersonState::Fight) Crowd->React(A.Get(), Me, ESunsetReaction::Punched); Next(); } break;
	case 4: if (At > 5 && Me) { Note(TEXT("player health after the fight"), Me->GetHealth01()); Next(); } break;
	case 5:		// a car at 35 km/h: falls, gets up again
	{
		if (At < 12) break; B = Nearest(Me->GetActorLocation()); if (!B.IsValid()) { Check(false, TEXT("somebody on the street")); Next(); break; } FSunsetDamageEvent D; D.Amount = 40; D.Type = ESunsetDamage::Vehicle; D.Impulse = FVector(700, 0, 260); D.Responsible = Me; Crimes = 0; Where = B->GetFeet(); Me->PlaceAt(Where + FVector(-900, 0, 0), 0); B->TakeSunsetDamage(D); Next(); break;
	}
	case 6: if (!B.IsValid()) { Check(false, TEXT("the hit person is still there")); Next(); break; } if (int32(At * 5) != int32((At - Dt) * 5)) UE_LOG(LogSunset, Display, TEXT("[fall] %.1f at %s hips %s v %.0f: %s"), At, *B->GetFeet().ToCompactString(), *B->Mesh->GetSocketLocation(TEXT("pelvis")).ToCompactString(), B->GetVelocity().Size(), *B->Describe()); if (B->GetState() == ESunsetPersonState::Ragdoll) bDown = true; if (bDown && B->GetState() != ESunsetPersonState::Ragdoll) { Check(!B->IsDead(), FString::Printf(TEXT("a slow hit: ragdoll, then up again after %.1f s"), At)); Note(TEXT("thrown cm"), FVector::Dist2D(Where, B->GetFeet())); Next(); } else if (At > 25) { Check(false, TEXT("gets up after a slow hit")); Next(); } break;
	case 7:		// a real drive over a person at 80 km/h with the driver component
	{
		if (At < 3) break; Killed = 0; Traffic->Density = Crowd->Density = 0; const FSunsetLane& L = City->Lanes[Traffic->Roads().RoadLanes[20]]; FVector D; const FVector P = L.At(3000, &D); const FTransform T(D.Rotation(), P); Observe(P + FVector(0, 0, 15), float(D.Rotation().Yaw)); Traffic->ClearArea(P, 9000); Crowd->ClearArea(P, 9000); A = Cast<ASunsetPerson>(Crowd->SpawnActorPerson(TEXT("male"), FTransform(P + D * 3500))); Car = ASunsetVehicle::Spawn(GetWorld(), TEXT("strix"), T, ESunsetVehicleMode::Physics); if (!Car->GetRootComponent()) Car->SetMode(ESunsetVehicleMode::Kinematic); GiveBody(Car.Get(), T);
		if (USunsetTrafficDriver* X = USunsetTrafficDriver::Attach(Car.Get())) X->Chase(A.Get(), 120); Next(); break;
	}
	case 8: if (A.IsValid() && Car.IsValid() && int32(At * 4) != int32((At - Dt) * 4) && At < 5) UE_LOG(LogSunset, Display, TEXT("[run over] %.2f s: %.0f km/h, %.0f cm away, health %.0f"), At, Car->GetSpeedKmh(), FVector::Dist2D(Car->GetActorLocation(), A->GetFeet()), A->GetHealth());
		if (A.IsValid() && A->IsDead()) { Check(true, FString::Printf(TEXT("a fast car kills (after %.1f s)"), At)); if (Car.IsValid()) Car->Destroy(); Next(); } else if (At > 20) { Check(false, FString::Printf(TEXT("a fast car kills: state %d health %.0f"), A.IsValid() ? int32(A->GetState()) : -1, A.IsValid() ? A->GetHealth() : -1.f)); if (Car.IsValid()) Car->Destroy(); Next(); } break;
	case 9: Crowd->ClearArea(Traffic->GetObserver().Body, 5000); { int32 N = 0; for (ASunsetPerson* P : Crowd->GetPeople()) N += !P->IsScripted() && FVector::Dist2D(P->GetFeet(), Traffic->GetObserver().Body) < 5000; Check(N == 0, TEXT("ClearArea empties the place")); } Finish(); break;
	}
}

// ------------------------------------------------------------------ mission people
void USunsetTest_Person::Step(float Dt, float Time)
{
	At += Dt; auto Next = [&]() { ++Stage; At = 0; }; const FVector O(-22400, 25000, 15);
	switch (Stage)
	{
	case 0: Observe(O, 90); if (At > 2) { A = Cast<ASunsetPerson>(Crowd->SpawnActorPerson(TEXT("female"), FTransform(FRotator(0, 90, 0), O))); B = Cast<ASunsetPerson>(Crowd->SpawnActorPerson(TEXT("police"), FTransform(FRotator(0, 0, 0), O + FVector(300, 0, 0)))); Check(A.IsValid() && B.IsValid() && !A->IsMale() && B->IsPolice(), TEXT("people by look: female and police")); A->WalkTo(O + FVector(0, 700, 0), false, 180); Next(); } break;
	case 1: if (A->HasArrived() && At > 0.5f) { Check(FVector::Dist2D(A->GetFeet(), O + FVector(0, 700, 0)) < 40, FString::Printf(TEXT("WalkTo arrives (%.1f s for 7 m)"), At)); Next(); } else if (At > 15) { Check(false, TEXT("WalkTo arrives")); Next(); } break;
	case 2: if (At > 1.5f) { Check(FMath::Abs(FMath::FindDeltaAngleDegrees(float(A->GetActorRotation().Yaw), 180.f)) < 12, TEXT("and looks where he should")); A->SetTalkingTo(B.Get()); Next(); } break;
	case 3: if (At > 2.5f) { const FVector D = B->GetFeet() - A->GetFeet(); Check(FMath::Abs(FMath::FindDeltaAngleDegrees(float(A->GetActorRotation().Yaw), float(D.Rotation().Yaw))) < 15, TEXT("SetTalkingTo turns to the other")); A->SetTalkingTo(nullptr); A->SitAt(City->Seats[0].Transform, City->Seats[0].Kind); Check(A->GetState() == ESunsetPersonState::Sit, TEXT("SitAt sits")); Next(); } break;
	case 4: if (At > 1) { const FTransform T(FRotator(0, 90, 0), O + FVector(500, 500, -15)); A->StopWalking(); Car = ASunsetVehicle::Spawn(GetWorld(), TEXT("meridian"), T, ESunsetVehicleMode::Parked); GiveBody(Car.Get(), T); B->EnterVehicle(Car.Get(), 0); Next(); } break;
	case 5: if (B->GetState() == ESunsetPersonState::InCar) { Check(Car->GetDriver() == B.Get() && B->GetAttachParentActor() == Car.Get(), FString::Printf(TEXT("EnterVehicle walks to the door and becomes the driver (%.1f s)"), At)); B->LeaveVehicle(); Check(B->GetState() != ESunsetPersonState::InCar && !Car->GetDriver() && FVector::Dist2D(B->GetFeet(), Car->GetActorLocation()) > 90, TEXT("LeaveVehicle stands beside the car")); Next(); } else if (At > 20) { Check(false, TEXT("EnterVehicle")); Next(); } break;
	case 6: { const FVector Far = City->FindPoi(TEXT("market"))->Transform.GetLocation(); const TArray<FVector> W = Crowd->FindWalk(O, Far); float L = 0; for (int32 I = 0; I + 1 < W.Num(); ++I) L += float(FVector::Dist(W[I], W[I + 1])); Check(W.Num() > 5 && L < FVector::Dist2D(O, Far) * 1.8f, FString::Printf(TEXT("a way on foot across town: %d points, %.0f m"), W.Num(), L / 100)); A->SitAt(FTransform(FRotator(0, 90, 0), O + FVector(-300, 0, 0)), TEXT("chair")); A->SetScripted(false); A->JoinCrowd(); Next(); break; }
	case 7: if (At > 3) { Check(A->GetState() == ESunsetPersonState::Walk || A->GetState() == ESunsetPersonState::Go || A->GetState() == ESunsetPersonState::Wait, FString::Printf(TEXT("an unscripted person joins the crowd: %s"), *A->Describe())); Finish(); } break;
	}
}

// ------------------------------------------------------------------ pictures
void USunsetTest_CrowdShots::Step(float Dt, float Time)
{
	struct FView { const TCHAR* Name; FVector Eye, At; }; static const FView Views[] = {
		{ TEXT("corner"), FVector(-2100, 6900, 175), FVector(-1300, 5600, 110) }, { TEXT("promenade"), FVector(5200, -20250, 190), FVector(9000, -20450, 100) }, { TEXT("crossing"), FVector(1500, 3300, 420), FVector(-200, 5000, 40) }, { TEXT("above"), FVector(-3300, 3000, 1900), FVector(-300, 5200, 0) } };
	const FVector O(-1000, 25200, 0); static const TCHAR* Poses[] = { TEXT("stand"), TEXT("Phone_Idle"), TEXT("Sit_Drive"), TEXT("Sit_Bench"), TEXT("Sit_Lounger"), TEXT("Cower"), TEXT("HandsUp"), TEXT("Lean_Wall") };
	if (Shots == 0)
	{
		const FSunsetLane& L = City->Lanes[Traffic->Roads().RoadLanes[60]]; FVector D; const FVector P = L.At(L.Length * 0.5f, &D), R(-D.Y, D.X, 0); Film(P - R * 520 + FVector(0, 0, 150), P + FVector(0, 0, 80));
		if (!bAimed) { bAimed = true; Next = Time + 5; Traffic->Density = 0; Traffic->ClearArea(P, 5000); for (int32 I = 0; I < 8; ++I) { ASunsetPerson* X = Cast<ASunsetPerson>(Crowd->SpawnActorPerson(I % 2 ? TEXT("female") : TEXT("male"), FTransform((-R).RotateAngleAxis(25, FVector::UpVector).Rotation(), P + D * (I - 3.5f) * 105))); if (I) X->PlayAnim(Poses[I], true); Row.Add(X); } }
		if (Time > Next) { Shot(TEXT("poses")); ++Shots; bAimed = false; Next = Time + 0.6f; } return;
	}
	if (Shots == 1) { if (Time < Next) return; if (!bAimed) { bAimed = true; for (int32 I = 0; I < Row.Num(); ++I) if (Row[I].IsValid()) { Row[I]->StopAnim(); Row[I]->Knock(FVector(0, 0, 150) + Row[I]->GetActorForwardVector() * 380, I < 4); } Next = Time + 1.1f; return; } Shot(TEXT("ragdolls")); ++Shots; bAimed = false; Next = Time + 0.6f; return; }
	if (Shots == 2) { if (Time < Next) return; Traffic->Density = 1; ++Shots; return; }
	const int32 V = Shots - 3; if (V >= UE_ARRAY_COUNT(Views)) { if (Time > Next) { Check(Crowd->NumPeople() > 35, TEXT("people in the town")); Finish(); } return; }
	Film(Views[V].Eye, Views[V].At); if (!bAimed) { bAimed = true; Next = Time + 9; } if (Time > Next) { Shot(Views[V].Name); ++Shots; bAimed = false; if (V + 1 >= UE_ARRAY_COUNT(Views)) Next = Time + 1.5f; }
}
