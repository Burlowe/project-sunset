#include "Vehicles/SunsetVehicleSim.h"
#include "Chaos/ParticleHandle.h"
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "PhysicsProxy/SingleParticlePhysicsProxy.h"

static void ReadNum(const FJsonObject& O, const TCHAR* Key, float& V) { double D; if (O.TryGetNumberField(Key, D)) V = float(D); }

void FSunsetVehicleTuning::Read(const FJsonObject& O)
{
	const TArray<TSharedPtr<FJsonValue>>* A; FString S;
	if (O.TryGetArrayField(TEXT("size"), A) && A->Num() == 3) Size = FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	if (O.TryGetArrayField(TEXT("inertia"), A) && A->Num() == 3) Inertia = FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	if (O.TryGetArrayField(TEXT("camera"), A)) for (int32 I = 0; I < FMath::Min(4, A->Num()); ++I) Camera[I] = float((*A)[I]->AsNumber());
	if (O.TryGetArrayField(TEXT("gears"), A) && A->Num()) { Gears.Reset(); for (auto& V : *A) Gears.Add(float(V->AsNumber())); }
	if (O.TryGetStringField(TEXT("drive"), S)) RearSplit = S == TEXT("rear") ? 1.f : S == TEXT("all") ? .58f : 0.f;
	const TPair<const TCHAR*, float*> Keys[] = {
		{ TEXT("wheel_radius"), &WheelRadius }, { TEXT("wheel_width"), &WheelWidth }, { TEXT("wheelbase"), &Wheelbase }, { TEXT("track"), &Track }, { TEXT("clearance"), &Clearance },
		{ TEXT("mass"), &Mass }, { TEXT("cg_height"), &CgHeight }, { TEXT("cg_front"), &CgFront },
		{ TEXT("spring_f"), &SpringF }, { TEXT("spring_r"), &SpringR }, { TEXT("damp_bump"), &Bump }, { TEXT("damp_rebound"), &Rebound }, { TEXT("roll_bar_f"), &RollBarF }, { TEXT("roll_bar_r"), &RollBarR },
		{ TEXT("travel"), &Travel }, { TEXT("roll_center"), &RollCenter }, { TEXT("pitch_center"), &PitchCenter },
		{ TEXT("grip"), &Grip }, { TEXT("grip_f"), &GripF }, { TEXT("grip_r"), &GripR }, { TEXT("peak_angle"), &PeakAngle }, { TEXT("peak_slip"), &PeakSlip }, { TEXT("slide"), &Slide }, { TEXT("load_sens"), &LoadSens }, { TEXT("offroad"), &Offroad },
		{ TEXT("power_kw"), &PowerKw }, { TEXT("top_kmh"), &TopKmh }, { TEXT("zero_100"), &Zero100 }, { TEXT("rpm_idle"), &RpmIdle }, { TEXT("rpm_peak"), &RpmPeak }, { TEXT("rpm_max"), &RpmMax }, { TEXT("shift_time"), &ShiftTime },
		{ TEXT("engine_brake"), &EngineBrake }, { TEXT("engine_inertia"), &EngineInertia }, { TEXT("launch"), &Launch }, { TEXT("rear_split"), &RearSplit }, { TEXT("diff_lock"), &DiffLock }, { TEXT("reverse_kmh"), &ReverseKmh },
		{ TEXT("brake"), &Brake }, { TEXT("brake_front"), &BrakeFront }, { TEXT("handbrake"), &Handbrake },
		{ TEXT("steer_max"), &SteerMax }, { TEXT("steer_in"), &SteerIn }, { TEXT("steer_out"), &SteerOut }, { TEXT("steer_speed"), &SteerSpeed }, { TEXT("counter_steer"), &CounterSteer },
		{ TEXT("abs"), &Abs }, { TEXT("tcs"), &Tcs }, { TEXT("esc"), &Esc }, { TEXT("drift"), &Drift }, { TEXT("kick"), &Kick }, { TEXT("downforce"), &Downforce }, { TEXT("air_control"), &AirControl }, { TEXT("toughness"), &Toughness } };
	for (const auto& K : Keys) ReadNum(O, K.Key, *K.Value);
	const float X = Wheelbase * 50, Y = Track * 50, Z = WheelRadius * 100;
	Hub[0] = FVector(X, -Y, Z); Hub[1] = FVector(X, Y, Z); Hub[2] = FVector(-X, -Y, Z); Hub[3] = FVector(-X, Y, Z);
}

float FSunsetVehicleTuning::Torque(float X) const
{
	// broad modern curve: strong from low revs, power peak at RpmPeak, falling to the limiter
	const float P = RpmPeak / RpmMax; X = FMath::Clamp(X, 0.f, 1.f);
	const float Shape = X < P ? FMath::Lerp(.62f, 1.12f, FMath::Pow(FMath::Sin(FMath::Clamp(X / (P * .78f), 0.f, 1.f) * UE_HALF_PI), .8f)) - .12f * FMath::Square(FMath::Clamp((X / P - .78f) / .22f, 0.f, 1.f)) : FMath::Lerp(1.f, .80f, (X - P) / FMath::Max(.01f, 1 - P));
	return PeakTorque * Shape;
}

void FSunsetVehicleTuning::Derive()
{
	Wheelbase = float(Hub[0].X - Hub[2].X) * .01f; Track = float(Hub[1].Y - Hub[0].Y) * .01f; ArmR = Wheelbase * CgFront; ArmF = Wheelbase - ArmR;
	Moi = FVector(Mass * (Size.Y * Size.Y + Size.Z * Size.Z) / 12, Mass * (Size.X * Size.X + Size.Z * Size.Z) / 12, Mass * (Size.X * Size.X + Size.Y * Size.Y) / 12) * Inertia;
	PeakTorque = PowerKw * 1000 / (RpmPeak * UE_TWO_PI / 60);	// torque at the power peak; the curve is relative to it
	const float V = TopKmh / 3.6f, Roll = SunsetCar::SurfaceRoll[0] * Mass * 9.81f * (1 + .012f * V);
	Final = RpmPeak * 1.02f * UE_TWO_PI / 60 * WheelRadius / (V * Gears.Last());	// top speed at the power peak in the last gear ...
	DragArea = FMath::Max(.1f, (PowerKw * 1000 * SunsetCar::DriveLoss / V - Roll - .012f * Downforce * V * V) / (.5f * 1.22f * V * V));	// ... and exactly there the air eats all the power
}

/** Grip share over combined slip: rises to 1 at the peak, then falls smoothly to the sliding level. */
/** Smooth approach that gives the same result for any step length. */
static FORCEINLINE float Ease(float X, float To, float Dt, float Rate) { return To + (X - To) * FMath::Exp(-Rate * Dt); }
static FORCEINLINE float TyreCurve(float S, float Slide) { return S < 1 ? S * (1.55f - .55f * S * S) : Slide + (1 - Slide) * FMath::Exp(-(S - 1) * .55f); }

void FSunsetVehicleSim::Reset(float Speed, float SteerRad)
{
	for (FWheel& X : W) { X = FWheel(); X.Omega = Speed / Tune->WheelRadius; X.Load = Tune->Mass * 2.45f; }
	Steer = SteerRad; SteerIn = Counter = Gas = 0; ShiftLeft = 0; SinceShift = 9; DriftHold = AirTime = StuckTime = HandTime = Flood = 0; Rpm = Tune->RpmIdle; bHavePrev = false; Gear = 1;
	while (Speed > 0 && Gear < Tune->Gears.Num() && Speed / Tune->WheelRadius * Tune->Gears[Gear - 1] * Tune->Final * 9.549f > Tune->RpmMax * .6f) ++Gear;
	Out = FSunsetVehicleOut(); Out.Gear = Gear;
}

void FSunsetVehicleSim::Step(UWorld* World, Chaos::FRigidBodyHandle_Internal& Body, const float Dt)
{
	const FSunsetVehicleTuning& T = *Tune; const FSunsetVehicleControl& C = Control; if (Dt < 1e-5f) return;
	const FVector Pos = Body.X(); const FQuat Q(Body.R()); const FVector Com = Pos + Q.RotateVector(FVector(Body.CenterOfMass())), V = FVector(Body.V()) * .01, Omega = Body.W();
	const FVector Fwd = Q.GetAxisX(), Right = Q.GetAxisY(), Up = Q.GetAxisZ(); const float R = T.WheelRadius, G = 9.81f;
	const float Vx = float(V | Fwd), Vy = float(V | Right), Speed = float(V.Size()), Yaw = float(Omega | Up);
	FVector Force = FVector::ZeroVector, Moment = FVector::ZeroVector;		// N, Nm
	auto AddAt = [&](const FVector& F, const FVector& At) { Force += F; Moment += ((At - Com) * .01) ^ F; };
	auto VelAt = [&](const FVector& At) { return V + (Omega ^ ((At - Com) * .01)); };

	// --- collisions: velocity change that our own forces and gravity do not explain
	if (bHavePrev)
	{
		const FVector D = V - PrevV; const float Hit = float(D.Size());
		if (Hit > 1.2f && Hit > Out.Crash.Size()) { Out.Crash = D; Out.CrashFrom = PrevA; Out.CrashSpin = float((Omega - PrevW).Size()); }
	}

	// --- suspension
	struct FContact { bool b = false; FVector P, N; float Force = 0; } K[4]; float X[4]; int32 Grounded = 0;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(SunsetWheel), false); QP.bReturnPhysicalMaterial = false; QP.bReturnFaceIndex = true; if (IgnoreActor) QP.AddIgnoredActor(IgnoreActor);
	FCollisionResponseContainer RC(ECR_Ignore); RC.SetResponse(ECC_WorldStatic, ECR_Block); RC.SetResponse(ECC_WorldDynamic, ECR_Block); const FCollisionResponseParams RP(RC);
	static constexpr float Fan5[] = { 0, .55f, -.55f, .86f, -.86f }, Fan3[] = { 0, .72f, -.72f }; const float* Fan = C.bFine ? Fan5 : Fan3; const int32 NumFan = C.bFine ? 5 : 3;
	for (int32 I = 0; I < 4; ++I)
	{
		const bool bFront = I < 2; const float Stat = T.Mass * G * .5f * (bFront ? T.CgFront : 1 - T.CgFront), Corner = Stat / G, Hz = bFront ? T.SpringF : T.SpringR, Ks = Corner * FMath::Square(UE_TWO_PI * Hz), Droop = FMath::Min(Stat / Ks, T.Travel * 1.35f);
		const FVector H = Pos + Q.RotateVector(T.Hub[I]), Wf = bFront ? Fwd * FMath::Cos(Steer) + Right * FMath::Sin(Steer) : Fwd; const float Rc = R * 100; float Best = -1e9f; FHitResult BestHit; FHitResult Mid;
		for (int32 J = 0; J < NumFan; ++J)
		{
			const float Dx = Fan[J] * Rc, Bow = FMath::Sqrt(Rc * Rc - Dx * Dx), From = W[I].X * 100 + (J ? -.12f * Rc : .45f * Rc), To = -Droop * 100 - Bow - 3; const FVector O = H + Wf * Dx; FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, O + Up * From, O + Up * To, ECC_GameTraceChannel2, QP, RP) || Hit.bStartPenetrating || (Hit.ImpactNormal | Up) < .3f) continue;
			const float Need = float((Hit.ImpactPoint - O) | Up) + Bow; if (!J) Mid = Hit; if (Need > Best) { Best = Need; BestHit = Hit; }
		}
		FSunsetWheelOut& Wo = Out.Wheel[I]; const float Old = W[I].X; float Nx = Best * .01f;
		if (Nx > -Droop)
		{
			++Grounded; K[I].b = true; Nx = FMath::Min(Nx, T.Travel + .06f); const float Rate = FMath::Clamp((Nx - Old) / Dt, -3.5f, 2.2f), Cr = 2 * FMath::Sqrt(Ks * Corner);
			float F = Stat + Ks * Nx + Cr * Rate * (Rate > 0 ? T.Bump : T.Rebound); if (Nx > T.Travel * .75f) F += Ks * 7 * (Nx - T.Travel * .75f);
			K[I].Force = FMath::Clamp(F, 0.f, Stat * 5.5f); K[I].N = Mid.bBlockingHit ? FVector(Mid.ImpactNormal) : FVector(BestHit.ImpactNormal); K[I].P = H - Up * (Rc - Nx * 100);
			Wo.Ground = BestHit.GetComponent(); Wo.Face = BestHit.FaceIndex; Wo.Point = BestHit.ImpactPoint; Wo.Normal = K[I].N; X[I] = Nx;
		}
		else X[I] = FMath::Max(-Droop, Old - 2.5f * Dt);
		Wo.bGround = K[I].b;
	}
	for (int32 A = 0; A < 2; ++A)	// anti-roll bars
	{
		const int32 L = A * 2, Rr = L + 1; const float Stat = T.Mass * G * .5f * (A ? 1 - T.CgFront : T.CgFront), Ks = Stat / G * FMath::Square(UE_TWO_PI * (A ? T.SpringR : T.SpringF)), D = (X[L] - X[Rr]) * Ks * (A ? T.RollBarR : T.RollBarF);
		if (K[L].b) K[L].Force = FMath::Max(0.f, K[L].Force + D); if (K[Rr].b) K[Rr].Force = FMath::Max(0.f, K[Rr].Force - D);
	}
	AirTime = Grounded ? 0 : AirTime + Dt;

	// --- what the driver wants
	const float Ask = C.bEngine ? FMath::Clamp(C.Throttle, -1.f, 1.f) : 0; float Drive = 0, Brake = 0; const bool bHand = C.bHandbrake && C.bEngine;
	if (Ask > .02f) { if (Vx < -1.2f && Grounded) Brake = Ask; else { Drive = Ask; if (Gear < 1) { Gear = 1; SinceShift = 0; } } }
	else if (Ask < -.02f) { if (Vx > 1.5f && Grounded) Brake = -Ask; else { Drive = -Ask; if (Gear > 0) { Gear = -1; SinceShift = 0; } } }
	else if (FMath::Abs(Vx) < 1.2f) Brake = .35f;
	if (!C.bEngine) Brake = C.bBrakeHold || FMath::Abs(Vx) < 2.5f ? .55f : .08f;	// parked with the brake on, or rolling out after the driver jumped
	Gas = FMath::FInterpConstantTo(Gas, Drive, Dt, Drive > Gas ? 7.f : 12.f);
	HandTime = bHand ? HandTime + Dt : 0;

	// --- steering: eased input, narrower with speed, turned into the slide when the tail comes out
	const float RearAngle = FMath::Atan2(Vy - Yaw * T.ArmR, FMath::Max(FMath::Abs(Vx), 2.f)), FastX = FMath::Clamp((Vx - 4) / 5, 0.f, 1.f), Mu0 = SunsetCar::BaseGrip * T.Grip;
	{
		const float In = FMath::Clamp(C.Steer, -1.f, 1.f), Slow = FMath::GetMappedRangeValueClamped(FVector2f(12, 55), FVector2f(1, .55f), Speed); const bool bBack = FMath::Abs(In) < FMath::Abs(SteerIn) || In * SteerIn < 0;
		SteerIn = FMath::FInterpConstantTo(SteerIn, In, Dt, (bBack ? T.SteerOut : T.SteerIn) * Slow * (In * SteerIn < 0 ? 1.5f : 1.f));
		const float Limit = FMath::Min(FMath::DegreesToRadians(T.SteerMax), FMath::Atan(T.Wheelbase * Mu0 * G / FMath::Max(1.f, Vx * Vx)) + FMath::DegreesToRadians(T.PeakAngle) * T.SteerSpeed);
		const float Lim = FMath::Lerp(FMath::DegreesToRadians(T.SteerMax), Limit, FMath::Clamp((FMath::Abs(Vx) - 4) / 5, 0.f, 1.f)), Free = FMath::DegreesToRadians(3.5f);
		const float Want = Grounded >= 2 ? FMath::Sign(RearAngle) * FMath::Max(0.f, FMath::Abs(RearAngle) - Free) * T.CounterSteer * FastX * (bHand ? .35f : 1.f) : 0; Counter = Ease(Counter, Want, Dt, 17.f);
		Steer = FMath::Clamp(SteerIn * Lim + Counter + C.Pull * FastX, -FMath::DegreesToRadians(T.SteerMax + 6), FMath::DegreesToRadians(T.SteerMax + 6));
	}

	// --- drift state: the handbrake (or power in a willing car) opens it, straight driving closes it
	const float Beta = FMath::Abs(RearAngle);
	if (bHand && Speed > 5 && (FMath::Abs(SteerIn) > .2f || Beta > .12f)) { DriftHold = FMath::Lerp(.5f, 1.1f, T.Drift); bBigDrift = true; }
	else if (DriftHold > 0) { const bool bKeep = Beta > .14f && Drive > .3f && Speed > 5; DriftHold = bKeep ? FMath::Max(DriftHold, .25f + .5f * T.Drift) : DriftHold - Dt; }
	else if (T.Drift > .6f && Drive > .7f && Beta > .17f && Speed > 7) { DriftHold = .3f; bBigDrift = false; }
	const bool bDrift = DriftHold > 0;

	// --- engine and gearbox
	const float WheelV = FMath::Max(.1f, FMath::Abs(Vx)); const bool bRear = T.RearSplit > 0, bFrontD = T.RearSplit < 1; float DrivenOmega = 0; int32 NumDriven = 0;
	for (int32 I = 0; I < 4; ++I) if (I < 2 ? bFrontD : bRear) { DrivenOmega += W[I].Omega; ++NumDriven; } DrivenOmega /= FMath::Max(1, NumDriven);
	auto RatioOf = [&](int32 Gr) { return (Gr < 0 ? -T.Gears[0] * .95f : T.Gears[FMath::Clamp(Gr, 1, T.Gears.Num()) - 1]) * T.Final; };
	SinceShift += Dt; ShiftLeft = FMath::Max(0.f, ShiftLeft - Dt);
	if (Gear > 0 && ShiftLeft <= 0 && Grounded >= 2)
	{
		const float RoadRpm = WheelV / R * 9.549f, UpAt = T.RpmMax * FMath::Lerp(.48f, .955f, FMath::Pow(Gas, .7f)), Now = RoadRpm * RatioOf(Gear);
		if (Now > UpAt && Gear < T.Gears.Num() && SinceShift > .35f && !bDrift) { ++Gear; ShiftLeft = T.ShiftTime; SinceShift = 0; }
		else if (Gear > 1 && SinceShift > .28f) { const float Lower = RoadRpm * RatioOf(Gear - 1); if (Lower < T.RpmMax * (Brake > .3f ? .62f : FMath::Lerp(.33f, .80f, Gas))) { --Gear; ShiftLeft = T.ShiftTime * .6f; SinceShift = 0; } }
	}
	const float Ratio = RatioOf(Gear), RpmW = FMath::Abs(DrivenOmega * Ratio) * 9.549f; const bool bLow = FMath::Abs(Gear) == 1;
	const float Clutch = bLow ? FMath::Max(RpmW, FMath::Lerp(T.RpmIdle, T.RpmMax * .46f, Gas)) : RpmW;	// slipping clutch keeps the revs up when pulling away
	const float RpmNow = C.bEngine ? FMath::Clamp(FMath::Max(Clutch, T.RpmIdle), 0.f, T.RpmMax * 1.02f) : 0; Rpm = Ease(Rpm, ShiftLeft > 0 ? RpmNow * .92f : RpmNow, Dt, RpmNow < Rpm ? 9.f : 14.f);
	float Engine = 0;
	if (C.bEngine)
	{
		const float Limiter = RpmW > T.RpmMax ? 0 : 1, Cut = ShiftLeft > 0 ? .12f : 1;
		Engine = T.Torque(RpmNow / T.RpmMax) * Gas * Limiter * Cut * C.Power * (bLow ? T.Launch : 1) * SunsetCar::DriveLoss;
		if (Gear < 0 && Vx < -T.ReverseKmh / 3.6f) Engine = 0;
		if (Gas < .05f && Speed > .8f) Engine = -T.EngineBrake * T.PeakTorque * (RpmW / T.RpmMax + .15f) * FMath::Sign(DrivenOmega * Ratio);
	}

	// --- tyres
	float SkidSum = 0, LoadSum = 0; const float Lock = FMath::Clamp(T.DiffLock, 0.f, 1.f) * .5f; float Fx[4] = {}, Fy[4] = {}, Mu[4] = {}, Vl[4] = {}, Vs[4] = {}, Td[4] = {}, Tb[4] = {}, Iw[4], Lat[4] = {}; FVector Wx[4], Wy[4];
	for (int32 I = 0; I < 4; ++I)
	{
		const bool bFront = I < 2, bDriven = bFront ? bFrontD : bRear; const int32 Sf = int32(C.Surface[I]); const float Stat = T.Mass * G * .5f * (bFront ? T.CgFront : 1 - T.CgFront), Fz = K[I].b ? K[I].Force : 0;
		const float Off = FMath::Lerp(SunsetCar::SurfaceGrip[Sf], 1.f, Sf ? T.Offroad * .75f : 0.f), Load = FMath::Clamp(1 - T.LoadSens * (Fz / Stat - 1), .62f, 1.12f);
		Mu[I] = Mu0 * (bFront ? T.GripF : T.GripR) * Off * FMath::Lerp(1.f, SunsetCar::SurfaceWet[Sf], C.Wet) * Load;
		Iw[I] = 1.3f + (bDriven && !bHand && ShiftLeft <= 0 ? T.EngineInertia * Ratio * Ratio / FMath::Max(1, NumDriven) : 0);
		if (K[I].b)
		{
			const FVector N = K[I].N, H = bFront ? Fwd * FMath::Cos(Steer) + Right * FMath::Sin(Steer) : Fwd; Wx[I] = (H - N * (H | N)).GetSafeNormal(); Wy[I] = N ^ Wx[I];
			const FVector Vc = VelAt(K[I].P); Vl[I] = float(Vc | Wx[I]); Vs[I] = float(Vc | Wy[I]); Lat[I] = Vs[I] / FMath::Max(FMath::Abs(Vl[I]), 3.f) / FMath::Tan(FMath::DegreesToRadians(T.PeakAngle * (bFront ? 1.f : .94f)));
		}
		const float Hold = Mu[I] * Fz * R, Left = FMath::Sqrt(FMath::Max(.12f, 1 - FMath::Square(FMath::Clamp(Lat[I], -1.f, 1.f)) * .8f));		// what the corner leaves for driving and braking
		if (bDriven)
		{
			Td[I] = Engine * Ratio * (bFront ? 1 - T.RearSplit : T.RearSplit) * .5f;
			const float Aid = bDrift ? T.Tcs * .25f : T.Tcs, Max = Hold * FMath::Lerp(4.f, Left * 1.0f, Aid); if (Gas > .05f && Fz > 0) Td[I] = FMath::Clamp(Td[I], -Max, Max);
		}
		const float Want = Brake * T.Brake * T.Mass * G * R * .5f * (bFront ? T.BrakeFront : 1 - T.BrakeFront) * 1.12f, AbsMax = Hold * FMath::Lerp(3.f, .97f * Left, T.Abs); Tb[I] = FMath::Min(Want, FMath::Max(AbsMax, 60.f));
		if (bHand && !bFront) { Tb[I] = FMath::Max(Tb[I], Hold * 2.6f * T.Handbrake); Td[I] = 0; }
	}
	const float h = Dt / SunsetCar::SpinSteps, SlipPeak = T.PeakSlip;
	for (int32 S = 0; S < SunsetCar::SpinSteps; ++S)
	{
		for (int32 I = 0; I < 4; ++I)
		{
			float Om = W[I].Omega + Td[I] * h / Iw[I]; const float Fz = K[I].b ? K[I].Force : 0;
			if (Fz > 0)
			{
				const float Rel = Om * R - Vl[I], Sl = Rel / FMath::Max3(FMath::Abs(Vl[I]), FMath::Abs(Om * R) * .6f, 3.f) / SlipPeak, Comb = FMath::Max(1e-4f, FMath::Sqrt(Sl * Sl + Lat[I] * Lat[I])), Grip = Mu[I] * Fz * TyreCurve(Comb, T.Slide) / Comb;
				float F = Grip * Sl; const float Sync = FMath::Abs(Rel) * Iw[I] / (R * R * h); F = FMath::Clamp(F, -Sync, Sync); Om -= F * R * h / Iw[I]; Fx[I] += F / SunsetCar::SpinSteps; Fy[I] -= Grip * Lat[I] / SunsetCar::SpinSteps;
			}
			const float Db = Tb[I] * h / Iw[I]; Om = FMath::Abs(Om) <= Db ? 0 : Om - FMath::Sign(Om) * Db; W[I].Omega = Om; W[I].Spin += Om * h;
		}
		for (int32 A = 0; A < 2; ++A) if (A ? bRear : bFrontD) { FWheel &L = W[A * 2], &Rr = W[A * 2 + 1]; const float Mid = (L.Omega + Rr.Omega) * .5f; L.Omega = FMath::Lerp(L.Omega, Mid, Lock); Rr.Omega = FMath::Lerp(Rr.Omega, Mid, Lock); }
	}
	for (int32 I = 0; I < 4; ++I)
	{
		FSunsetWheelOut& Wo = Out.Wheel[I]; const float Fz = K[I].b ? K[I].Force : 0; W[I].X = X[I]; W[I].Load = Fz; if (W[I].Spin > 1e4f || W[I].Spin < -1e4f) W[I].Spin = FMath::Fmod(W[I].Spin, UE_TWO_PI);
		Wo.Compress = X[I]; Wo.Omega = W[I].Omega; Wo.Spin = W[I].Spin; Wo.Steer = I < 2 ? Steer : 0; Wo.Load = Fz; Wo.Slip = Wo.SlideSpeed = 0; if (Fz <= 0) continue;
		const float Share = Fz / G, Cap = FMath::Max(Share, T.Mass * .12f) / Dt; Fy[I] = FMath::Clamp(Fy[I], -Cap * .55f * FMath::Abs(Vs[I]), Cap * .55f * FMath::Abs(Vs[I]));	// a tyre can stop a slide, never reverse it
		if (Tb[I] > 0 && W[I].Omega == 0) Fx[I] = FMath::Clamp(Fx[I], -Cap * .8f * FMath::Abs(Vl[I]), Cap * .8f * FMath::Abs(Vl[I]));
		const bool bRoad = C.Surface[I] == ESunsetSurface::Asphalt;	// soft ground: a low car digs in, one made for it floats
		const float Roll = FMath::Min(SunsetCar::SurfaceRoll[int32(C.Surface[I])] * (bRoad ? 1.f : FMath::Lerp(1.55f, .55f, T.Offroad)) * Fz * (1 + FMath::Abs(Vl[I]) * (bRoad ? .012f : .022f)), Cap * .5f * FMath::Abs(Vl[I]));
		const float Hc = T.CgHeight * 100; const FVector N = K[I].N, P = K[I].P;
		AddAt(N * Fz, P); AddAt(Wy[I] * Fy[I], P + Up * (Hc * T.RollCenter)); AddAt(Wx[I] * (Fx[I] - FMath::Sign(Vl[I]) * Roll), P + Up * (Hc * T.PitchCenter));
		const float Rel = W[I].Omega * R - Vl[I], Sl = Rel / FMath::Max3(FMath::Abs(Vl[I]), FMath::Abs(W[I].Omega * R) * .6f, 3.f) / SlipPeak; Wo.Slip = FMath::Sqrt(Sl * Sl + Lat[I] * Lat[I]); Wo.SlideSpeed = FMath::Sqrt(Rel * Rel + Vs[I] * Vs[I]);
		SkidSum += Fz * FMath::Clamp((Wo.Slip - 1.05f) / 1.6f, 0.f, 1.f) * FMath::Clamp(Wo.SlideSpeed / 4, 0.f, 1.f); LoadSum += Fz;
	}

	// --- air
	Force -= V * (.5f * 1.22f * T.DragArea * Speed); if (Grounded) Force -= Up * (T.Downforce * Vx * Vx);

	// --- in the sea: it floats for a moment, then fills and sinks
	if (const float Deep = (C.WaterZ - float(Pos.Z)) * .01f; Deep > .05f)
	{
		const float In = FMath::Clamp(Deep / (T.Size.Z * .75f), 0.f, 1.f); if (Deep > .75f) Flood = FMath::Min(1.f, Flood + Dt / 7); const float Lift = T.Mass * G * In * FMath::Lerp(1.45f, .72f, Flood);
		AddAt(FVector::UpVector * Lift, Com + FVector::UpVector * 25 + Fwd * -30 * Flood); Force -= V * T.Mass * (.35f + .10f * Speed) * In; Moment -= Omega * float(T.Moi.Z) * 1.2f * In;
	}

	// --- aids that act on the whole body
	const float Iz = float(T.Moi.Z);
	if (Grounded >= 2)
	{
		const float Turn = FMath::Clamp(Vx * FMath::Tan(Steer - Counter) / T.Wheelbase, -Mu0 * G / FMath::Max(Speed, 3.f), Mu0 * G / FMath::Max(Speed, 3.f)), Aid = T.Esc * (bDrift ? .12f : 1.f) * FastX;
		float My = -(Yaw - Turn) * Iz * 3.2f * Aid;												// stability: follow the wheel
		// how far the tail may come out: a held handbrake spins the car on purpose, a slide under power stays small
		const float Allow = FMath::DegreesToRadians(bHand ? (HandTime < 1.f ? 50.f : 180.f) : bDrift ? (bBigDrift ? 38 + 10 * T.Drift : 26.f) : FMath::Lerp(20.f, 7.f, T.Esc)), Over = Beta - Allow;
		if (Over > 0) My += FMath::Sign(RearAngle) * Iz * FMath::Min(Over * (bHand ? 40.f : 14.f), bHand ? 14.f : 5.f) * FastX - Yaw * Iz * (bHand ? 3.f : 1.2f) * FastX;
		if (bHand && Speed > 4) My += SteerIn * Iz * 3.4f * T.Kick * FMath::Clamp(Speed / 12, 0.f, 1.f) * FMath::Clamp(1 - HandTime / .9f, 0.f, 1.f) * FMath::Clamp(1 - FMath::Abs(Yaw) / 2.6f, 0.f, 1.f) * FMath::Clamp(1.25f - Beta / .91f, 0.f, 1.f);	// the flick of the tail
		if (bDrift && !bHand && Drive > .3f && Speed > 5)
		{
			// drift help: steering chooses the angle of the slide, the car settles there instead of spinning or snapping back
			const float Into = -FMath::Sign(RearAngle) * SteerIn, Angle = FMath::DegreesToRadians(Into > 0 ? FMath::Lerp(12.f, bBigDrift ? 26 + 14 * T.Drift : 17.f, Into) : FMath::Lerp(12.f, 0.f, -Into));
			const float Want = float(Force | Right) / T.Mass / FMath::Max(Vx, 4.f) + 2.6f * (RearAngle - FMath::Sign(RearAngle) * Angle); My += Iz * FMath::Clamp((Want - Yaw) * 5.5f, -9.f, 9.f) * FMath::Clamp(.35f + .65f * T.Drift, 0.f, 1.f) * FMath::Clamp((Beta - .05f) / .12f, 0.f, 1.f);
		}
		Moment += Up * My;
		if (bDrift && !bHand && Drive > .3f && Beta > .15f) Force += (V - Up * (V | Up)).GetSafeNormal() * T.Mass * T.Drift * 3.3f * Drive;	// keep the speed up while sliding
	}
	else if (!Grounded && AirTime > .08f)
	{
		const FVector Level = Up ^ FVector::UpVector; const FVector Rp = Omega - Up * (Omega | Up);
		Moment += (Level * 5.f - Rp * 2.0f) * T.Moi.Y * .55f * T.AirControl + (Right * (-Ask * .8f) + Up * (SteerIn * .7f - Yaw * .35f)) * T.Moi.Y * .5f * T.AirControl;
	}
	// --- on the roof or the side: turn back onto the wheels
	const bool bStuck = float(Up.Z) < .45f && Grounded < 3 && Speed < 4 && (C.bEngine || C.bPush); StuckTime = bStuck ? StuckTime + Dt : 0;
	if (StuckTime > (C.bPush ? .05f : FMath::Abs(C.Steer) > .3f || FMath::Abs(C.Throttle) > .3f ? .5f : 1.6f))
	{
		const float Side = FMath::Abs(Right.Z) > .15f ? -FMath::Sign(float(Right.Z)) : (C.Steer < 0 ? -1.f : 1.f); const FVector Axis = FVector(Fwd.X, Fwd.Y, 0).GetSafeNormal();
		Moment += (Axis * (Side * 2.6f) - Omega) * T.Moi.X * 14.f; Force += FVector::UpVector * T.Mass * (G * .85f + FMath::Clamp(1.1f - float(V.Z), -2.f, 2.f) * 4.f);
	}

	Body.AddForce(Force * 100.0); Body.AddTorque(Moment * 10000.0);
	PrevV = V + (Force / T.Mass + FVector(0, 0, -G)) * Dt; PrevA = V; PrevW = Omega; bHavePrev = true;

	Out.Flood = Flood; Out.Rpm = Rpm; Out.Gear = Gear; Out.Skid = LoadSum > 0 ? FMath::Clamp(SkidSum / LoadSum * 1.7f, 0.f, 1.f) : 0; Out.SteerDeg = FMath::RadiansToDegrees(Steer); Out.BodySlip = FMath::RadiansToDegrees(RearAngle); Out.Grounded = Grounded; Out.AirTime = AirTime; Out.bDrift = bDrift; Out.Braking = FMath::Max(Brake * (C.bEngine ? 1.f : 0.f), bHand ? .6f : 0.f) * (Speed > .3f || Ask < 0 ? 1.f : 0.f);
}
