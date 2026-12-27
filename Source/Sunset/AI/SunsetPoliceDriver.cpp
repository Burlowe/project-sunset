#include "AI/SunsetPoliceDriver.h"
#include "Sunset.h"
#include "AI/SunsetCrowd.h"
#include "AI/SunsetPerson.h"
#include "AI/SunsetTraffic.h"
#include "Core/SunsetCity.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Player/SunsetCharacter.h"
#include "Vehicles/SunsetVehicle.h"

namespace Cop
{
	constexpr float LookBase = 480, LookPerSpeed = 0.46f, LookMax = 2300;	// how far ahead he aims
	constexpr float Brake = 700;			// cm/s2 planned before bends and obstacles
	constexpr float StopBrake = 430;		// cm/s2 for a neat stop
	constexpr float OffRoadTop = 1500;		// grass, pavements, beach
	constexpr float CornerStep = 450;		// spacing of the points that measure a bend
}

bool FSunsetPoliceDriver::bTell = false;

void FSunsetPoliceDriver::Plan(const FSunsetRoads& R, const FVector& Pos, const FVector& Fwd, float V, const FSunsetPoliceOrder& O)
{
	const USunsetCity& City = *R.City; float A = 0, B = 0; bLaneEnd = false; const int32 LA = City.NearestLane(Pos, A, Fwd), LB = City.NearestLane(O.At, B, O.Velocity); if (LA == INDEX_NONE || LB == INDEX_NONE) { Path = FSunsetLanePath(); return; }
	auto Way = [&](int32 From, float S, float& Cost) { if (From == LB && B >= S - 300) { Cost = FMath::Max(0.f, B - S); return TArray<int32>{ From }; } const TArray<int32> W = City.FindRoute(From, S, LB); Cost = W.Num() ? -S + B : 1e9f; for (int32 I = 0; I + 1 < W.Num(); ++I) if (!R.Lane(W[I]).Side.Contains(W[I + 1])) Cost += R.Lane(W[I]).Length; return W; };
	float Cost, Cost2 = 1e9f, A2 = 0;
	if (Path.Lanes.Num() > 1)		// inside a junction or about to enter one: finish that turn, a change of mind there ends at the light mast
	{
		float Off; const FSunsetLane& L0 = R.Lane(Path.Lanes[0]); const float S0 = L0.Project(Pos, &Off); FVector D; L0.At(S0, &D); int32 Keep = 0;
		if (FMath::Abs(Off) < 380 && (D | Fwd) > 0.2) { if (L0.bJunction) Keep = 1; else if (Path.Lanes.Num() > 2 && R.Lane(Path.Lanes[1]).bJunction && L0.Length - S0 < 450 + FMath::Max(0.f, V) * 0.9f) Keep = 2; }
		if (Keep) if (const TArray<int32> K = Way(Path.Lanes[Keep], 0, Cost); K.Num() && Cost < FVector::Dist2D(Pos, O.At) * 2.f + 7000)
		{
			FSunsetLanePath Rest; Rest.Follow(R, K, R.Lane(Path.Lanes[Keep]).Points[0]); Path.Lanes.SetNum(Keep); for (int32 I : Rest.Lanes) if (Path.Lanes.Num() < 8) Path.Lanes.Add(I); Path.S = S0; Path.Extend(R, 9000, Rng, &O.At); return;
		}
	}
	TArray<int32> W = Way(LA, A, Cost);
	if (Cost > FVector::Dist2D(Pos, O.At) * 1.8f + 4000)		// long way round: is turning on the spot shorter?
	{
		const int32 L2 = City.NearestLane(Pos, A2, -Fwd, 2000); bool bOpen = false; for (const FSunsetNode& N : City.Nodes) bOpen |= FVector::DistSquared2D(N.Pos, Pos) < 1150.f * 1150.f;
		if (!bOpen && L2 != INDEX_NONE && L2 != LA)		// not across a planted median: wait for the next junction
		{
			FVector D; const FVector P = R.Lane(LA).At(A, &D), Rt(-D.Y, D.X, 0); float Inner = 0; for (int32 I : R.Lane(LA).Side) { const FSunsetLane& M = R.Lane(I); Inner = FMath::Min(Inner, float((M.At(M.Project(P)) - P) | Rt)); } bOpen = Inner - float((R.Lane(L2).At(A2) - P) | Rt) < 520;
		}
		if (bOpen && L2 != INDEX_NONE && L2 != LA) { const TArray<int32> W2 = Way(L2, A2, Cost2); if (Cost2 + 5000 < Cost) { W = W2; Cost = Cost2; } }
	}
	if (!W.Num()) { Path.Start(LA, A); Path.Extend(R, 9000, Rng, &O.At); return; }
	Path.Follow(R, W, Pos); const int32 N = Path.Lanes.Num(); if (N == 1 && Path.Lanes[0] == LB) { bLaneEnd = B - Path.S < 700; } Path.Extend(R, 9000, Rng, &O.At);
}

/** How far it may leave the middle of its lane: over lanes beside it and the oncoming one, but not into a planted median or the kerb. */
void FSunsetPoliceDriver::MeasureRoom(const FSunsetRoads& R)
{
	const FSunsetLane& L = R.Lane(Path.Lanes[0]); RoomL = RoomR = 240; if (L.bJunction) return; FVector D; const FVector P = L.At(FMath::Clamp(Path.S, 100.f, L.Length), &D), Rt(-D.Y, D.X, 0); RoomL = 175; RoomR = 155; bool bInner = true;
	for (int32 I : L.Side) { const FSunsetLane& M = R.Lane(I); const float X = float((M.At(M.Project(P)) - P) | Rt); if (X < 0) { RoomL = FMath::Max(RoomL, 130 - X); bInner = false; } else RoomR = FMath::Max(RoomR, 130 + X); }
	float S; const int32 Opp = bInner ? R.City->NearestLane(P, S, -D, 1700) : INDEX_NONE; if (Opp == INDEX_NONE || Opp == L.Id) return; FVector Do; const FVector Q = R.Lane(Opp).At(S, &Do); const float Gap = -float((Q - P) | Rt); if ((Do | D) < -0.8 && Gap > 0) RoomL = Gap < 480 ? Gap + 90 : FMath::Max(175.f, Gap * 0.5f - 290);
}

/** Highest speed now so that every bend in the next seconds can be taken. */
float FSunsetPoliceDriver::BendSpeed(const FSunsetRoads& R, float V, float Lateral, float Top) const
{
	const float Reach = FMath::Clamp(V * V / (2 * Cop::Brake) + 1500, 2000.f, 11000.f); FVector2D P0(Path.Sample(R, -Cop::CornerStep)), P1(Path.Sample(R, 0)); float Best = Top;
	for (float D = Cop::CornerStep; D < Reach; D += Cop::CornerStep)
	{
		const FVector2D P2(Path.Sample(R, D)); const double Area = FMath::Abs(FVector2D::CrossProduct(P1 - P0, P2 - P0)), Curve = 2 * Area / FMath::Max(1.0, FVector2D::Distance(P0, P1) * FVector2D::Distance(P1, P2) * FVector2D::Distance(P0, P2));
		const float Cap = FMath::Clamp(FMath::Sqrt(Lateral / FMath::Max(float(Curve), 1e-7f)), 480.f, Top); Best = FMath::Min(Best, FMath::Sqrt(Cap * Cap + 2 * Cop::Brake * FMath::Max(0.f, D - Cop::CornerStep * 1.6f))); P0 = P1; P1 = P2;
	}
	return Best;
}

float FSunsetPoliceDriver::LookAhead(const ASunsetVehicle& Car, const FVector& Pos, const FVector& Fwd, float V, const FSunsetPoliceOrder& O, const FLine& Line, float& OutSide, float& OutWide, float& OutLead, bool& bOutPerson) const
{
	bOutPerson = false;
	const UWorld* W = Car.GetWorld(); const USunsetCrowd* Crowd = USunsetCrowd::Get(W); const FVector E = Car.GetExtent(); const FVector2D P(Pos), F(Fwd), Rt(-F.Y, F.X); const float Look = 650 + V * 1.35f; float Free = 1e9f; OutSide = OutWide = OutLead = 0;
	auto See = [&](const FVector2D& Q, const FVector2D& Vel, float HalfL, float HalfW, bool bPerson)
	{
		const FVector2D D = Q - P; const float Wide = HalfW + float(E.Y) + (bPerson ? 90.f : 40.f);
		if (Line.Num)		// along the road, also round the corner
		{
			if (D.SizeSquared() > FMath::Square(Look + 700)) return; for (int32 I = 0; I < Line.Num; ++I)
			{
				const FVector2D R = Q - Line.P[I]; const float Along = float(R | Line.T[I]), S = float(FVector2D::CrossProduct(Line.T[I], R)); if (FMath::Abs(Along) > Line.Step * 0.5f + HalfL || FMath::Abs(S) > Wide) continue; const float Ahead = FMath::Max(0.f, I * Line.Step + Along - HalfL - float(E.X)), Lead = float(Vel | Line.T[I]);
				if (I * Line.Step + Along < 0 || (V - Lead < 40 && Ahead > 250)) return; if (Ahead < Free) { Free = Ahead; bOutPerson = bPerson; OutLead = FMath::Max(0.f, Lead); OutSide = S; OutWide = Wide + 40; } return;
			}
			return;
		}
		const float A = float(D | F), S0 = float(D | Rt); if (A < 0 || A > Look + HalfL) return; const float Lead = float(Vel | F), Eta = FMath::Clamp((A - HalfL - float(E.X)) / FMath::Max(300.f, V - Lead), 0.f, 1.5f);
		const float S = S0 + float(Vel | Rt) * Eta, Need = Wide; if (FMath::Abs(S) > Need && FMath::Abs(S0) > Need - 20) return; const float Ahead = FMath::Max(0.f, A - HalfL - float(E.X)); if (V - Lead < 40 && Ahead > 250) return;
		if (Ahead < Free) { Free = Ahead; bOutPerson = bPerson; OutLead = FMath::Max(0.f, Lead); OutSide = S; OutWide = Need + 40; }
	};
	const float Reach = Look + 700; for (const ASunsetVehicle* X : ASunsetVehicle::All(W))
	{
		if (!X || X == &Car || (X == O.Prey && O.bPush)) continue; const FVector Q = X->GetActorLocation(); if (FMath::Abs(Q.X - Pos.X) > Reach || FMath::Abs(Q.Y - Pos.Y) > Reach || FMath::Abs(Q.Z - Pos.Z) > 300) continue;
		const FVector Ex = X->GetExtent(); const FVector2D Ax = FVector2D(X->GetActorForwardVector()).GetSafeNormal(); const float C = FMath::Abs(float(Ax | F)), S = FMath::Abs(float(FVector2D::CrossProduct(Ax, F))); See(FVector2D(Q), FVector2D(X->GetVelocity()), float(Ex.X) * C + float(Ex.Y) * S, float(Ex.X) * S + float(Ex.Y) * C, false);
	}
	if (const ASunsetCharacter* Me = ASunsetCharacter::Get(W); Me && !Me->IsDriving() && FMath::Abs(Me->GetActorLocation().Z - Pos.Z) < 300) See(FVector2D(Me->GetActorLocation()), FVector2D(Me->GetVelocity()), 40, 40, true);
	if (Crowd) for (const ASunsetPerson* X : Crowd->GetPeople()) if (X && X->GetState() != ESunsetPersonState::InCar && FMath::Abs(X->GetFeet().X - Pos.X) < 4000 && FMath::Abs(X->GetFeet().Y - Pos.Y) < 4000 && FMath::Abs(X->GetFeet().Z - Pos.Z) < 300) See(FVector2D(X->GetFeet()), FVector2D(X->GetVelocity()), 35, 35, true);
	return Free;
}

void FSunsetPoliceDriver::Send(ASunsetVehicle& Car, float Pedal, float Steer, bool bHand) { Car.SetDriveInput(Pedal, Steer, bHand); }

void FSunsetPoliceDriver::Think(float Dt, ASunsetVehicle& Car, const FSunsetPoliceOrder& O, float& OutPedal, float& OutSteer, bool& bOutHand)
{
	OutPedal = OutSteer = 0; bOutHand = false; if (Dt <= 0) return; if (!bStarted) { bStarted = true; Rng.Initialize(int32(Car.GetUniqueID())); CheckIn = Rng.FRand() * 0.2f; }
	if (Car.IsWrecked()) { bOutHand = true; return; }
	const UWorld* W = Car.GetWorld(); const USunsetTraffic* T = USunsetTraffic::Get(W); const FSunsetRoads* R = T && T->Roads().IsReady() ? &T->Roads() : nullptr; const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
	const FVector Pos = Car.GetActorLocation(), Fwd = Car.GetActorForwardVector().GetSafeNormal2D(), Right(-Fwd.Y, Fwd.X, 0); const float V = float(Car.GetVelocity() | Fwd), Dist = float(FVector::Dist2D(Pos, O.At)), Goal = float(O.Velocity.Size2D());

	// --- on the lanes or straight at it?
	if ((CheckIn -= Dt) <= 0)
	{
		CheckIn = 0.2f; bool bFree = !R || Dist < 700; FHitResult H;
		if (!bFree && Dist < O.DirectWithin) { const FVector A = Pos + FVector(0, 0, 115), B = FVector(O.At.X, O.At.Y, FMath::Max(O.At.Z, Pos.Z - 200) + 115); bFree = !W->SweepSingleByObjectType(H, A, B, FQuat::Identity, Walls, FCollisionShape::MakeSphere(85.f)); }
		if (bDirect && !bFree) PlanIn = 0; bDirect = bFree;
		if (R) { float S, Off = 0; const int32 L = R->City->NearestLane(Pos, S, FVector::ZeroVector, 1200); if (L != INDEX_NONE) R->Lane(L).Project(Pos, &Off); bOffRoad = L == INDEX_NONE || FMath::Abs(Off) > 480; if (bOffRoad) for (const FSunsetNode& N : R->City->Nodes) if (FVector::DistSquared2D(N.Pos, Pos) < 1150.f * 1150.f) { bOffRoad = false; break; } }
	}
	if (R && !bDirect && ((PlanIn -= Dt) <= 0 || !Path.IsValid())) { PlanIn = 0.9f + Rng.FRand() * 0.25f; Plan(*R, Pos, Fwd, V, O); BendIn = 0; }
	const bool bFreely = bDirect || !Path.IsValid();

	// --- where to, how fast
	FVector Aim; float Want = O.Top, Lat = 0, Heading = 0; bool bLine = false; const float Ahead = FMath::Min(Cop::LookBase + FMath::Max(0.f, V) * Cop::LookPerSpeed, Cop::LookMax); bArrived = false;
	const FVector ToGoal = (O.At - Pos).GetSafeNormal2D(); const bool bBehind = (ToGoal | Fwd) < -0.2;
	if (O.StopAt >= 0) { Want = FMath::Min(Want, FMath::Sqrt(2 * Cop::StopBrake * FMath::Max(0.f, Dist - O.StopAt))); bArrived = Dist < O.StopAt + 170; }
	if (bFreely)
	{
		const float Lead = FMath::Clamp(Dist / FMath::Max(900.f, V + 300), 0.f, 0.9f); Aim = O.At + O.Velocity * Lead;
		if (O.StopAt < 0)
		{
			const FVector Dir = Goal > 200 ? O.Velocity.GetSafeNormal2D() : ToGoal; const float Gap = float((O.At - Pos) | Dir); Want = FMath::Clamp(Goal + Gap * 0.95f, 0.f, O.Top);
			if (Goal > 350 && Gap < 500 && (Fwd | Dir) > 0.3) { Aim = Pos + Dir * Ahead + (O.At - Pos - Dir * Gap) * 0.75; if (Gap < -200) Want = FMath::Min(Want, Goal * 0.8f); }		// beside or past the point: hold the line, do not turn round
		}
		if (bOffRoad) Want = FMath::Min(Want, FMath::Max(Cop::OffRoadTop, Goal * 1.05f));
	}
	else
	{
		float Best = 1e9f, Off; int32 K = 0; for (int32 I = 0; I < FMath::Min(3, Path.Lanes.Num()); ++I) { const float S = R->Lane(Path.Lanes[I]).Project(Pos, &Off); if (FMath::Abs(Off) + I * 20 < Best) { Best = FMath::Abs(Off) + I * 20; K = I; Path.S = S; } }
		while (K-- > 0) { Path.Prev = Path.Lanes[0]; Path.Lanes.RemoveAt(0); }
		Aim = Path.Sample(*R, Ahead); if ((BendIn -= Dt) <= 0) { BendIn = 0.06f; Bend = BendSpeed(*R, V, O.Lateral, O.Top); } Want = FMath::Min(Want, Bend); if (bLaneEnd && O.StopAt >= 0) { Want = 0; bArrived = true; }
		bOffRoad = Best > 480; if (Best > 700) Want = FMath::Min(Want, 1400.f);
		else		// hold the line with the front axle: a point far ahead would cut the corners, and there stand the lamp posts
		{
			FVector D0, D1; const float Half = Car.GetTuning().Wheelbase * 50; const FVector Front = Pos + Fwd * Half, On = Path.Sample(*R, Half, &D0); Path.Sample(*R, Half + 120 + FMath::Max(0.f, V) * 0.24f, &D1); bLine = (D0 | Fwd) > 0.1; FVector D2; Path.Sample(*R, 1100, &D2); Bias = FMath::Clamp(FMath::Atan2(float(D0.X * D2.Y - D0.Y * D2.X), float(D0 | D2)) * -75.f, -75.f, 40.f);		// a car cuts the inside of a bend, and the light mast stands there
			Lat = float((Front - On) | FVector(-D0.Y, D0.X, 0)); Heading = float(FMath::Atan2(Fwd.X * D1.Y - Fwd.Y * D1.X, Fwd | D1));
		}
	}
	if (!bLine) Bias = 0; else if ((RoomIn -= Dt) <= 0) { RoomIn = 0.25f; MeasureRoom(*R); }
	if (bArrived || (O.StopAt >= 0 && Dist < O.StopAt)) { Anchor = Pos; StuckTotal = StuckFor = 0; BackFor = 0; OutPedal = V > 60 ? -0.9f : V < -60 ? 0.5f : 0.f; bOutHand = FMath::Abs(V) < 150; return; }

	// --- what is in the way
	FLine Line; if (bLine) { Line.Num = 10; Line.Step = FMath::Max(280.f, (650 + FMath::Max(0.f, V) * 1.35f) / 9); for (int32 I = 0; I < 10; ++I) { FVector D; const FVector Q = Path.Sample(*R, I * Line.Step, &D); Line.T[I] = FVector2D(D); Line.P[I] = FVector2D(Q) + FVector2D(-D.Y, D.X) * Aside; } }
	float Side, Wide, LeadV; bool bPerson, bShut = false; const float Free = LookAhead(Car, Pos, Fwd, FMath::Max(0.f, V), O, Line, Side, Wide, LeadV, bPerson); const float Was = bLine ? Aside : 0.f;
	if (Free < 1e8f)
	{
		const float More = Blocked > 2.5f ? 130.f : 0.f, L = Was + Side - Wide, Rr = Was + Side + Wide; const bool bL = !bLine || L >= -RoomL - More, bR = !bLine || Rr <= RoomR + More; bShut = !bL && !bR && !bPerson;		// both ways past it, as far as the road allows; in doubt over the middle of the road
		SwingTo = bShut ? FMath::Clamp(Side > 0 ? L : Rr, -RoomL, RoomR) : bL && (!bR || Side > -60) ? L : Rr; SwingTo = FMath::Clamp(SwingTo, -480.f, 480.f); SwingFor = bPerson ? 0.25f : 0.8f;
	}
	else if ((SwingFor -= Dt) <= 0) SwingTo = Bias;
	Blocked = bShut && V < 400 ? Blocked + Dt : FMath::Max(0.f, Blocked - Dt); Aside = FMath::FInterpTo(Aside, SwingTo, Dt, Free < 1e8f ? 5.f : 2.2f); if (!bLine) Aim += Right * Aside * 1.35f;
	if (Free < 1e8f) Want = FMath::Min(Want, FMath::Max(LeadV * 0.95f + (bPerson || bShut ? 0.f : 270.f), FMath::Sqrt(LeadV * LeadV + 2 * Cop::Brake * 0.75f * FMath::Max(0.f, Free - 160))));
	if ((WallIn -= Dt) <= 0)
	{
		WallIn = 0.09f; WallFree = 1e9f; WallAside = 0; const float L = 420 + FMath::Max(0.f, V) * 0.75f; const FVector From = Pos + FVector(0, 0, 70), To = (Aim - Pos).GetSafeNormal2D();
		if (bFreely || bOffRoad || FMath::Abs(Aside) > 200) if ((To | Fwd) > 0.2)
		{
			auto Feel = [&](float Deg, float Len) { FHitResult H; return W->LineTraceSingleByObjectType(H, From, From + To.RotateAngleAxis(Deg, FVector::UpVector) * Len, Walls) && H.ImpactNormal.Z < 0.6f ? float(H.Distance) : 1e9f; };
			const float M = FMath::Min3(Feel(0, FMath::Min(L, Dist)), Feel(7, L * 0.8f), Feel(-7, L * 0.8f)); if (M < 1e8f) { const float RightFree = FMath::Min(Feel(28, L), L), LeftFree = FMath::Min(Feel(-28, L), L); WallFree = M; WallAside = (RightFree > LeftFree ? 1.f : -1.f) * FMath::GetMappedRangeValueClamped(FVector2f(300, L), FVector2f(650, 180), M); }
		}
	}
	if (WallFree < 1e8f) { Want = FMath::Min(Want, FMath::Max(330.f, FMath::Sqrt(2 * Cop::Brake * FMath::Max(0.f, WallFree - 330)))); Aim += Right * WallAside; }

	// --- wheel and pedals
	const FVector To = Aim - Pos; const float X = float(To | Fwd), Y = float(To | Right), L2 = FMath::Max(1.f, X * X + Y * Y); const FSunsetVehicleTuning& Tn = Car.GetTuning(); const float Vm = FMath::Abs(V) * 0.01f, Base = Tn.Wheelbase * 100;
	const float Angle = FMath::Atan(2 * Base * Y / L2), Full = FMath::DegreesToRadians(Tn.SteerMax), Slip = FMath::DegreesToRadians(Tn.PeakAngle) * Tn.SteerSpeed, Lim = FMath::Lerp(Full, FMath::Min(Full, FMath::Atan(Tn.Wheelbase * Tn.Grip * 10.8f / FMath::Max(1.f, Vm * Vm)) + Slip), FMath::Clamp((Vm - 4) / 5, 0.f, 1.f));
	const float Yaw = float(Car.GetActorRotation().Yaw), Turn = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(YawWas, Yaw)) / Dt; YawWas = Yaw;
	float Steer = Angle / FMath::Max(0.05f, Lim) * 1.12f; const float Need = 2 * FMath::Max(0.f, V) * Y / L2; Steer += FMath::Clamp((Need - FMath::Clamp(Turn, -2.5f, 2.5f)) * 0.10f * FMath::Clamp(Vm / 12, 0.f, 1.f), -0.25f, 0.25f);
	if (bLine && WallFree > 1e8f) Steer = (Heading + FMath::Atan(1.7f * (Aside - Lat) / (FMath::Abs(V) + 300))) * 1.9f;
	else if (X < 0 || bBehind) { if (X < 0) Steer = Y >= 0 ? 1.f : -1.f; Want = FMath::Min(Want, 650.f); }
	Steer = FMath::Clamp(Steer, -1.f, 1.f); float Pedal = FMath::Clamp((Want - V) / 260.f, -1.f, 1.f); if (Pedal > 0 && FMath::Abs(Steer) > 0.7f && V > 900) Pedal *= 0.45f; if (Pedal < 0 && V < 60 && Want > 20) Pedal = 0;

	// --- stuck: back out with the wheel the other way, longer each time
	if (FVector::DistSquared2D(Pos, Anchor) > FMath::Square(550.f)) { Anchor = Pos; StuckTotal = 0; Backs = 0; } else if (Want > 150) StuckTotal += Dt;
	if (BackFor > 0) { BackFor -= Dt; OutPedal = V > 100 ? -1.f : -0.75f; OutSteer = BackSteer; return; }
	StuckFor = Want > 180 && FMath::Abs(V) < 70 ? StuckFor + Dt : FMath::Max(0.f, StuckFor - Dt * 2);
	if (StuckFor > 1.1f)
	{
		if (bTell) UE_LOG(LogSunset, Display, TEXT("[police] %s backs out at %s: want %.0f v %.0f free %.0f lead %.0f person %d wall %.0f direct %d offroad %d aim %.0f %.0f lane %d goal %.0f m, aside %.0f"), *Car.GetName(), *Pos.ToCompactString(), Want, V, FMath::Min(Free, 9999.f), LeadV, bPerson, FMath::Min(WallFree, 9999.f), bDirect, bOffRoad, X, Y, Path.IsValid() ? Path.Lanes[0] : -1, Dist / 100, Aside);
		if (bTell)
		{
			TArray<FOverlapResult> Near; FCollisionQueryParams Q(NAME_None, false, &Car); W->OverlapMultiByObjectType(Near, Pos + FVector(0, 0, 85), Car.GetActorQuat(), FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeBox(Car.GetExtent() + FVector(30, 25, -15)), Q); FString N;
			for (const FOverlapResult& H : Near) if (const UPrimitiveComponent* C = H.GetComponent()) if (C->GetCollisionResponseToChannel(ECC_Vehicle) == ECR_Block) N += FString::Printf(TEXT(" %s/%s#%d"), *GetNameSafe(H.GetActor()), *C->GetName(), H.ItemIndex); UE_LOG(LogSunset, Display, TEXT("[police]   touching:%s; path offset %.0f, heading off %.0f deg, health %.2f"), *N.Left(300), Lat, FMath::RadiansToDegrees(Heading), Car.GetHealth01());
		}
		StuckFor = 0; ++AllBacks; SwingTo = FMath::Clamp(Steer > 0 ? -190.f : 190.f, -RoomL, RoomR); if (FVector::DistSquared2D(Pos, LastStuck) < 900.f * 900.f && Rng.FRand() < 0.4f) SwingTo = -SwingTo; LastStuck = Pos; SwingFor = 4.5f;		// it caught something on the inside: take the bend wider
		BackFor = FMath::Min(2.6f, 1.0f + 0.4f * Backs) + Rng.FRand() * 0.4f; ++Backs; BackSteer = Backs % 3 == 2 ? 0.f : FMath::Abs(Steer) > 0.15f ? -FMath::Sign(Steer) : Rng.FRand() < 0.5f ? -0.8f : 0.8f;
	}
	OutPedal = Pedal; OutSteer = Steer;
}
