// Crashes, dents, loose and lost parts, fire, and the effects of tyres and engine.
#include "Vehicles/SunsetVehicle.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Vehicles/SunsetBreakable.h"
#include "Vehicles/SunsetVehicleFx.h"
#include "Vehicles/SunsetVehicleManager.h"
#include "World/SunsetSky.h"

/** Everything about how much a hit hurts. Speeds are velocity changes in km/h. */
namespace SunsetDamage
{
	constexpr float Quiet = 5.5f;			// below: only a scrape
	constexpr float Free = 12.f;			// no loss of health up to here
	constexpr float Fatal = 210.f;			// about this much in one blow wrecks a new car
	constexpr float Curve = 1.3f;
	constexpr float PanelLoose = 34.f, PanelLost = 78.f, GlassOut = 64.f;
	constexpr float SmokeAt = .45f, FireAt = .10f, FireLeft = .07f;	// FireLeft: about 6 s until the bang
}

static ASunsetVehicleFx* FxOf(const UObject* O) { USunsetVehicleManager* M = USunsetVehicleManager::Get(O); return M ? M->Fx() : nullptr; }

bool ASunsetVehicle::Tag(AActor* Who, float Seconds)
{
	const float Now = float(GetWorld()->GetTimeSeconds()); for (int32 I = Recent.Num() - 1; I >= 0; --I) if (Recent[I].Until < Now || !Recent[I].Who.IsValid()) Recent.RemoveAtSwap(I);
	for (const FRecent& R : Recent) if (R.Who == Who) return false; Recent.Add({ Who, Now + Seconds }); return true;
}

void ASunsetVehicle::OnBodyHit(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit)
{
	const float F = float(Impulse.SizeSquared()); if (GFrameCounter - HitFrame < 2 && F < HitForce) return; HitActor = Other; HitAt = Hit.ImpactPoint; HitForce = F; HitFrame = GFrameCounter; HitTime = float(GetWorld()->GetTimeSeconds());
	// scraping along something
	const FVector V = GetVelocity(); const FVector Slide = V - Hit.ImpactNormal * (V | Hit.ImpactNormal); if (Slide.SizeSquared() > 180 * 180 && EyeDist < 90) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("scrape"), HitAt, FMath::Clamp(float(Slide.Size()) / 1800, .15f, 1.f), this);
	if (ScrapeCooldown <= 0 && Slide.SizeSquared() > FMath::Square(450.0) && EyeDist < 70) if (ASunsetVehicleFx* Fx = FxOf(this)) { ScrapeCooldown = .03f; Fx->Sparks(HitAt, Slide.GetSafeNormal() + Hit.ImpactNormal * .3f, 3, float(Slide.Size()) * .7f); }
}

void ASunsetVehicle::Crash(const FVector& Delta, const FVector& Before, AActor* Other, const FVector& At)
{
	// two bodies that were put into each other are thrown apart by the solver: that is no crash. A real one changes the speed by little more than both had
	const float Raw = float(Delta.Size()), Size = FMath::Min(Raw, 1.3f * float(Before.Size() + (Other ? Other->GetVelocity().Size() * .01 : 0.0)) + 2.f); if (Size < .1f) return; const FVector Dir = Delta / Raw; const bool bBelly = (Dir | GetActorUpVector()) > .8f && GetActorUpVector().Z > .5f; const float Kmh = Size * 3.6f * (bBelly ? .3f : 1.f); if (Kmh < SunsetDamage::Quiet) return;
	CrashCooldown = .12f; USunsetEvents* E = USunsetEvents::Get(this); if (E) E->OnVehicleCrash.Broadcast(this, Other, Kmh);
	if (ASunsetVehicleFx* Fx = FxOf(this); Fx && EyeDist < 120)
	{
		const FVector Out = -Dir; Fx->Sparks(At, Out + FVector(0, 0, .4f), FMath::Clamp(int32(Kmh * .5f), 3, 34), 450 + Kmh * 9); if (Kmh > 22) Fx->Chips(At, Out, FMath::Clamp(int32(Kmh * .25f), 3, 20), PaintColor * .8f, 4.5f, 300 + Kmh * 4); if (Kmh > 28) Fx->Chips(At, Out, int32(Kmh * .2f), FLinearColor(.02f, .02f, .02f), 6, 260 + Kmh * 4);
		if (Kmh > 24) for (int32 I = 0; I < FMath::Min(8, int32(Kmh / 9)); ++I) { FSunsetPuff P; P.P = At + FMath::VRand() * 30; P.V = Out * 120 + FMath::VRand() * 130; P.Color = FLinearColor(.42f, .40f, .37f); P.Life = .9f; P.Size0 = 35; P.Size1 = 150; P.Alpha = .15f; Fx->AddPuff(P); }
	}
	Dent(At, Dir, Kmh);
	const float Loss = FMath::Pow(FMath::Max(0.f, Kmh - SunsetDamage::Free) / SunsetDamage::Fatal, SunsetDamage::Curve) / FMath::Max(.2f, Tune->Toughness); const float Dv = Kmh;
	if (E && Kmh > 38) E->Panic(At, 1500 + Kmh * 20, this);
	if (E && Driver.IsValid()) if (Cast<ASunsetVehicle>(Other) && (Before | -Dir) > 2.5f && Tag(Other, 2.f)) E->ReportCrime(ESunsetCrime::HitVehicle, At, Driver.Get(), Other);
	if (Dv > 75) if (ISunsetDamageable* D = Cast<ISunsetDamageable>(Driver.Get())) { FSunsetDamageEvent Ev; Ev.Amount = (Dv - 75) * .45f; Ev.Type = ESunsetDamage::Vehicle; Ev.Location = At; Ev.Causer = this; D->TakeSunsetDamage(Ev); }
	// no car blows up out of the blue: a crash that would finish it sets it on fire first, which leaves the driver a few seconds to jump out
	if (bBurning && BurnAge < 2.5f) return;	// the crash that set it on fire goes on for some frames; the driver keeps his seconds
	if (!IsWrecked()) SetHealth01(Health > SunsetDamage::FireAt ? FMath::Max(Health - Loss, SunsetDamage::FireLeft) : Health - Loss);
}

void ASunsetVehicle::Dent(const FVector& At, const FVector& Direction, float Speed)
{
	if (!bBuilt || Speed < 9) return; const FVector E = GetExtent(); FVector P = FTransform(GetActorQuat(), GetActorLocation()).InverseTransformPosition(At); const FVector D = GetActorQuat().UnrotateVector(Direction).GetSafeNormal();
	P = FVector(FMath::Clamp(P.X, -E.X, E.X), FMath::Clamp(P.Y, -E.Y, E.Y), FMath::Clamp(P.Z, 25.0, E.Z * 1.9)); const float Hard = FMath::Clamp((Speed - 8) * .27f, .4f, 17.f), Wide = FMath::Clamp(30 + Speed * .55f, 34.f, 88.f); const FVector Pm = P / Shared->Scale, Dm = (D + FVector(0, 0, -.12f)).GetSafeNormal();
	int32 Slot = INDEX_NONE; for (int32 I = 0; I < DentCount; ++I) if (FVector::Dist(FVector(DentAt[I]), Pm) < 42) { Slot = I; break; }
	if (Slot != INDEX_NONE) { const FVector Q = FMath::Lerp(FVector(DentAt[Slot]), Pm, .4); DentAt[Slot] = FVector4f(FVector3f(Q), FMath::Min(19.f, FMath::Max(DentAt[Slot].W, Hard) + Hard * .35f)); DentDir[Slot] = FVector4f(FVector3f((FVector(DentDir[Slot]) + Dm).GetSafeNormal()), FMath::Max(DentDir[Slot].W, Wide)); }
	else
	{
		if (DentCount < 6) Slot = DentCount++; else { Slot = 0; for (int32 I = 1; I < 6; ++I) if (DentAt[I].W < DentAt[Slot].W) Slot = I; if (DentAt[Slot].W > Hard) Slot = INDEX_NONE; }
		if (Slot != INDEX_NONE) { DentAt[Slot] = FVector4f(FVector3f(Pm), Hard); DentDir[Slot] = FVector4f(FVector3f(Dm), Wide); }
	}
	UseDentedMaterials(); PushDents();
	if (!bCracked && GlassMesh && Speed > 24)	// glass with cracks
	{
		bCracked = true; if (!Shared->bProto) if (UMaterialInterface* G = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Sunset/Vehicles/_Proto/MI_Glass"))) { UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(G, this); Mid->SetScalarParameterValue(TEXT("Opacity"), .22f); Mids.Add(Mid); MidHeight.Add(0); MidKind.Add(0); for (int32 I = 0; I < GlassMesh->GetNumMaterials(); ++I) GlassMesh->SetMaterial(I, Mid); PushDents(); Lamp[6] = -1; }
	}

	// parts near the hit work loose
	auto Knock = [&](int32 I) { FPanel& X = Panels[I]; if (!X.C || X.bLost || Speed < SunsetDamage::PanelLoose) return; ++X.Hits; X.bLoose = true; X.Speed += FMath::FRandRange(.6f, 1.6f); if (Speed > SunsetDamage::PanelLost || (X.Hits > 2 && Speed > 42)) LosePanel(I, -Direction); };
	if (P.X > E.X * .55 && D.X < .3) Knock(4); if (P.X < -E.X * .6 && D.X > -.3) Knock(5); if (FMath::Abs(P.Y) > E.Y * .6 && FMath::Abs(D.Y) > .35) Knock((P.X < -E.X * .15 && Panels[2].C ? 2 : 0) + (P.Y > 0 ? 1 : 0));
	if (!bGlassGone && GlassMesh && (Speed > SunsetDamage::GlassOut || (Health < .4f && Speed > 36)))
	{
		bGlassGone = true; GlassMesh->SetVisibility(false); if (ASunsetVehicleFx* Fx = FxOf(this)) for (const double S : { -1.0, 1.0 }) Fx->Chips(GetActorTransform().TransformPosition(FVector(E.X * .15, S * E.Y * .7, E.Z * 1.6)), GetVelocity().GetSafeNormal(), 28, FLinearColor(.55f, .7f, .68f), 2.6f, 380);
		if (USunsetEvents* Ev = USunsetEvents::Get(this)) Ev->Sound(TEXT("glass_break"), At, 1.f, this);
	}
}

void ASunsetVehicle::PushDents()
{
	static const FName A[] = { "Dent0", "Dent1", "Dent2", "Dent3", "Dent4", "Dent5" }, B[] = { "DentDir0", "DentDir1", "DentDir2", "DentDir3", "DentDir4", "DentDir5" };
	for (UMaterialInstanceDynamic* M : Mids) for (int32 I = 0; I < 6; ++I) { const FVector4f P = I < DentCount ? DentAt[I] : FVector4f(0, 0, 0, 0), D = I < DentCount ? DentDir[I] : FVector4f(0, 0, 0, 1); M->SetVectorParameterValue(A[I], FLinearColor(P.X, P.Y, P.Z, P.W)); M->SetVectorParameterValue(B[I], FLinearColor(D.X, D.Y, D.Z, D.W)); }
	for (UStaticMeshComponent* C : Meshes) if (C && C->bEvaluateWorldPositionOffset != uint8(DentCount > 0)) C->SetEvaluateWorldPositionOffset(DentCount > 0);	// undamaged cars keep their cached shadows
}

void ASunsetVehicle::LosePanel(int32 I, const FVector& Push)
{
	FPanel& X = Panels[I]; if (!X.C || X.bLost) return; X.bLost = true; X.bLoose = false; const FVector Out = I < 4 ? GetActorRightVector() * (I & 1 ? 1 : -1) : FVector::UpVector;
	ASunsetDebris::Throw(X.C, GetVelocity() * .8f + Out * FMath::FRandRange(180.f, 340.f) + Push * 120 + FVector(0, 0, FMath::FRandRange(160.f, 320.f)), FMath::VRand() * 6, I < 4 ? 22.f : 14.f); X.C->SetVisibility(false);
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("metal_clang"), X.C->GetComponentLocation(), .8f, this);
}

void ASunsetVehicle::UpdatePanels(float Dt)
{
	if (Panels.IsEmpty()) return; const FVector V = GetActorQuat().UnrotateVector(GetVelocity()) * .01; const FVector Acc = Mode == ESunsetVehicleMode::Physics && Dt > 0 ? (V - PanelV).GetClampedToMaxSize(25 * Dt) / Dt : FVector::ZeroVector; PanelV = V; const float Air = float(V.X * FMath::Abs(V.X));
	for (int32 I = 0; I < Panels.Num(); ++I)
	{
		FPanel& X = Panels[I]; if (!X.C || X.bLost) continue;
		if (X.bLoose && Mode == ESunsetVehicleMode::Physics)
		{
			const float Shake = FMath::Clamp(float(V.Size()) / 20, 0.f, 1.f) * FMath::FRandRange(-3.f, 3.f); float A;
			if (I < 4) { const float S = I & 1 ? 1.f : -1.f; A = float(-Acc.Y) * S * .9f + float(-Acc.X) * -.35f * FMath::Max(.1f, X.Open) - Air * .012f * X.Open + Shake * .3f - X.Speed * 1.1f; }
			else if (I == 4) A = FMath::Max(0.f, Air) * .016f * (.25f + X.Open) * (1.15f - X.Open) - 5.f + float(-Acc.Z) * .35f + Shake - X.Speed * 1.4f; else A = -4.f + float(-Acc.Z) * .45f + Shake - Air * .002f - X.Speed * 1.4f;
			X.Speed += A * Dt; X.Open += X.Speed * Dt; const float Low = I < 4 ? .03f : .05f; if (X.Open < Low) { X.Open = Low; X.Speed = FMath::Abs(X.Speed) * .35f; } if (X.Open > 1) { X.Open = 1; X.Speed *= -.3f; }
			if ((I == 4 && X.Open > .8f && Air > 26 * 26) || (I < 4 && X.Open > .95f && X.Hits > 1 && FMath::Abs(Acc.Y) > 9)) { LosePanel(I, -GetActorForwardVector()); continue; }
		}
		if (FMath::IsNearlyEqual(X.Swing, X.Open, .0008f)) continue; X.Swing = X.Open; const float Deg = FMath::DegreesToRadians(I < 4 ? Shared->DoorDeg[I] : I == 4 ? 58.f : Shared->TrunkDeg) * X.Open;
		const FTransform* T = Shared->Pivot.Find(I == 0 ? TEXT("Door_FL") : I == 1 ? TEXT("Door_FR") : I == 2 ? TEXT("Door_RL") : I == 3 ? TEXT("Door_RR") : I == 4 ? TEXT("Hood") : TEXT("Trunk")); const FQuat Base = T ? T->GetRotation() : FQuat::Identity;
		X.C->SetRelativeRotation(Base * (I < 4 ? FQuat(FVector::UpVector, I & 1 ? -Deg : Deg) : I == 5 && Shared->TrunkKind == 1 ? FQuat(FVector::UpVector, Deg) : FQuat(FVector::RightVector, I == 4 || Shared->TrunkKind == 2 ? -Deg : Deg)));
	}
}

// ------------------------------------------------------------------------------------------------ health

void ASunsetVehicle::SetHealth01(float H)
{
	H = FMath::Clamp(H, 0.f, 1.f); if (H <= 0) { if (Health > 0) Explode(); return; }
	if (Health <= 0) Repair(); Health = H; bBurning = Health < SunsetDamage::FireAt; if (!bBurning) BurnAge = 0;
}

void ASunsetVehicle::Repair()
{
	Health = 1; bBurning = bGlassGone = false; DentCount = 0; Soot = WreckAge = BurnAge = 0; if (!bBuilt) return; if (GlassMesh) GlassMesh->SetVisibility(true);
	for (FPanel& X : Panels) { X.bLoose = X.bLost = false; X.Open = X.Want = X.Speed = 0; X.Swing = -1; X.Hits = 0; if (X.C) X.C->SetVisibility(true); }
	Mids.Reset(); MidHeight.Reset(); MidKind.Reset(); bDentedLook = bCracked = false; for (int32 I = 0; I < Meshes.Num(); ++I) { Meshes[I]->EmptyOverrideMaterials(); Dress(Meshes[I], MeshHeight[I]); } PushLook();
}

float ASunsetVehicle::TakeSunsetDamage(const FSunsetDamageEvent& Ev)
{
	if (IsWrecked()) return 0; const bool bFist = Ev.Type == ESunsetDamage::Melee; const float D = FMath::Min(Health, Ev.Amount / 100.f * (bFist ? .12f : 1.f) / FMath::Max(.2f, Tune->Toughness)); if (D <= 0) return 0;
	if (!Ev.Location.IsNearlyZero() && Ev.Amount > 6) { FVector Dir = Ev.Impulse.GetSafeNormal(); if (Dir.IsZero()) Dir = (GetActorLocation() + FVector(0, 0, 60) - Ev.Location).GetSafeNormal(); Dent(Ev.Location, Dir, bFist ? FMath::Min(17.f, 9 + Ev.Amount * .15f) : FMath::Min(70.f, Ev.Amount * .6f)); }
	if (Ev.Type == ESunsetDamage::Explosion && !Ev.Impulse.IsNearlyZero()) { if (Mode != ESunsetVehicleMode::Physics) SetMode(ESunsetVehicleMode::Physics); Chassis->AddImpulse(Ev.Impulse, NAME_None, true); }
	SetHealth01(Health - D); return D * 100.f;
}

void ASunsetVehicle::Drown()
{
	if (Health <= 0) return; Health = 0; bBurning = false; WreckAge = 99; bSiren = bHorn = false; Turn = 0; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound(TEXT("splash"), GetActorLocation(), 1.f, this);
	if (ASunsetVehicleFx* Fx = FxOf(this)) for (int32 I = 0; I < 14; ++I) { FSunsetPuff P; P.P = GetActorLocation() + FMath::VRand() * FVector(150, 90, 20) + FVector(0, 0, 90); P.V = FMath::VRand() * 160 + FVector(0, 0, 260); P.Rise = -420; P.Life = 1.f; P.Size0 = 50; P.Size1 = 190; P.Alpha = .4f; P.Color = FLinearColor(.8f, .87f, .9f); Fx->AddPuff(P); }
}

void ASunsetVehicle::Explode()
{
	if (Health <= 0) return; Health = 0; bBurning = true; WreckAge = 0; Soot = 1; bSiren = bHorn = false; Turn = 0; const FVector At = GetActorLocation() + FVector(0, 0, 60); PushLook();
	if (bBuilt) { if (Mode != ESunsetVehicleMode::Physics) SetMode(ESunsetVehicleMode::Physics); Chassis->AddImpulse(FVector(0, 0, 330), NAME_None, true); Chassis->AddAngularImpulseInRadians(FMath::VRand() * .7f, NAME_None, true); }
	Dent(GetActorTransform().TransformPosition(FVector(GetExtent().X * .75, 0, 80)), FVector::UpVector, 60); for (int32 I = 0; I < Panels.Num(); ++I) if (Panels[I].C && !Panels[I].bLost) { if (I == 4 || FMath::FRand() < .45f) LosePanel(I, FVector::UpVector * 4); else Panels[I].bLoose = true; } if (GlassMesh) GlassMesh->SetVisibility(false); bGlassGone = true;
	if (ASunsetVehicleFx* Fx = FxOf(this)) Fx->Explosion(At);
	USunsetEvents* E = USunsetEvents::Get(this); if (E) { E->Sound(TEXT("explosion"), At, 1.f, this); E->Panic(At, 6500, this); }
	APawn* Who = Driver.Get(); TArray<FOverlapResult> Found; GetWorld()->OverlapMultiByObjectType(Found, At, FQuat::Identity, FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_Pawn) | ECC_TO_BITFIELD(ECC_Vehicle) | ECC_TO_BITFIELD(ECC_WorldDynamic)), FCollisionShape::MakeSphere(720), FCollisionQueryParams(SCENE_QUERY_STAT(SunsetBlast), false, this)); TSet<AActor*> Done;
	auto Hurt = [&](AActor* A, float Amount) { if (ISunsetDamageable* D = Cast<ISunsetDamageable>(A); D && !D->IsDead()) { FSunsetDamageEvent Ev; Ev.Type = ESunsetDamage::Explosion; Ev.Amount = Amount; const FVector Away = (A->GetActorLocation() - At + FVector(0, 0, 90)).GetSafeNormal(); Ev.Impulse = Away * Amount * 9; Ev.Location = A->GetActorLocation() - Away * 40; Ev.Causer = this; Ev.Responsible = Who; D->TakeSunsetDamage(Ev); } };
	if (Who) Hurt(Who, 400); for (const FOverlapResult& F : Found) if (AActor* A = F.GetActor(); A && A != Who && !Done.Contains(A)) { Done.Add(A); const float Near = 1 - FMath::Clamp(float(FVector::Dist(A->GetActorLocation(), At)) / 720, 0.f, 1.f); Hurt(A, Cast<ASunsetVehicle>(A) ? 42 * Near : 130 * Near); }
}

// ------------------------------------------------------------------------------------------------ smoke, dust, spray, fire, skid marks

void ASunsetVehicle::UpdateEffects(float Dt, float Dist)
{
	ASunsetVehicleFx* Fx = FxOf(this); if (!Fx) return; const FTransform T(GetActorQuat(), GetActorLocation()); const FVector V = GetVelocity(); const float Speed = float(V.Size()) * .01f, Far = FMath::Clamp(1.2f - Dist / 160, .15f, 1.f);
	if (Mode == ESunsetVehicleMode::Physics) for (int32 I = 0; I < 4; ++I)
	{
		const FSunsetWheelOut& W = State.Wheel[I]; FTyreTrail& R = Trail[I]; const ESunsetSurface Sf = Input.Surface[I]; const bool bSoft = Sf != ESunsetSurface::Asphalt; const float Slide = W.bGround ? FMath::Clamp((W.SlideSpeed - 1.4f) / 5.5f, 0.f, 1.f) * FMath::Clamp((W.Slip - .95f) / .8f, 0.f, 1.f) : 0, Wet = Input.Wet;
		const float Mark = !W.bGround ? 0 : bSoft ? FMath::Clamp(Speed / 9, 0.f, .55f) + Slide * .45f : Slide * FMath::Lerp(1.f, .25f, Wet); R.Heat = FMath::FInterpTo(R.Heat, bSoft ? 0 : Slide * (1 - Wet), Dt, Slide > R.Heat ? 3.2f : 1.4f);
		if (Dist < 110)
		{
			const int32 Kind = !bSoft ? 0 : Sf == ESunsetSurface::Sand ? 1 : 2; const FVector P = W.Point;
			if (Mark > .06f) { if (!R.bOn || R.Kind != Kind) { R.bOn = true; R.At = P; R.Strength = 0; R.Kind = Kind; } else if (const double L = FVector::DistSquared(P, R.At); L > 32 * 32) { if (L < 400 * 400) Fx->Skid(R.At, P, W.Normal, Tune->WheelWidth * 92, R.Strength, Mark, Kind); R.At = P; R.Strength = Mark; } }
			else if (R.bOn) { if (FVector::DistSquared(P, R.At) < 400 * 400) Fx->Skid(R.At, P, W.Normal, Tune->WheelWidth * 92, R.Strength, 0, R.Kind); R.bOn = false; }
		}
		const FVector Back = -T.GetRotation().GetForwardVector();
		const float Dirt = bSoft && W.bGround ? FMath::Clamp((Speed - 3) / 14, 0.f, 1.f) * (I > 1 ? 1.f : .4f) + Slide * .8f : 0, Spray = !bSoft && W.bGround && Wet > .3f ? Wet * FMath::Clamp((Speed - 7) / 20, 0.f, 1.f) * (I > 1 ? 1.f : .5f) : 0; R.Debt += (R.Heat * 24 + Dirt * 22 + Spray * 26) * Far * Dt;
		for (; R.Debt >= 1; R.Debt -= 1)
		{
			FSunsetPuff P; P.P = W.Point + Back * 18 + FMath::VRand() * 10 + FVector(0, 0, 12) + V * FMath::FRand() * -Dt;
			if (Dirt > R.Heat && Dirt > 0) { P.Color = Sf == ESunsetSurface::Sand ? FLinearColor(.62f, .52f, .38f) : FLinearColor(.36f, .30f, .22f); P.V = V * .22f + Back * 90 + FMath::VRand() * 60 + FVector(0, 0, 70); P.Alpha = .13f + .24f * Dirt; P.Size0 = 38; P.Size1 = 210 + 160 * Dirt; P.Life = 1.5f; P.Rise = 10; }
			else if (Spray > R.Heat) { P.Color = FLinearColor(.72f, .76f, .80f); P.V = V * .45f + Back * 160 + FMath::VRand() * 70 + FVector(0, 0, 140); P.Alpha = .10f + .16f * Spray; P.Size0 = 22; P.Size1 = 150; P.Life = .55f; P.Rise = -130; }
			else { P.Color = FLinearColor(.80f, .80f, .83f) * FMath::FRandRange(.88f, 1.f); P.V = V * .16f + FVector(W.Normal) * 35 + FMath::VRand() * 80; P.Alpha = .05f + .15f * R.Heat; P.Size0 = 30; P.Size1 = 150 + 170 * R.Heat; P.Life = .8f + 1.1f * R.Heat; P.Rise = 34;	/* a veil, the player must see his car and the road through it */ }
			Fx->AddPuff(P);
		}
	}
	if (Health < SunsetDamage::SmokeAt || bBurning)
	{
		const bool bWreck = IsWrecked(); if (bWreck) { WreckAge += Dt; if (WreckAge > 28) bBurning = false; } if (bBurning) BurnAge += Dt; const float Bad = 1 - Health / SunsetDamage::SmokeAt, Calm = bWreck ? FMath::Clamp(1 - (WreckAge - 28) / 40, 0.f, 1.f) : 1; const FVector Hood = T.TransformPosition(FVector(GetExtent().X * .62, 0, GetExtent().Z * 1.12));
		SmokeDebt += Dt * Far * (bWreck ? 16 * Calm : 5 + 16 * Bad + (bBurning ? 14 : 0));
		for (; SmokeDebt >= 1; SmokeDebt -= 1)
		{
			const bool bFlame = bBurning && FMath::FRand() < .62f; FSunsetPuff P; P.P = (bWreck ? T.TransformPosition(FVector(FMath::FRandRange(-.5f, .8f) * GetExtent().X, FMath::FRandRange(-.6f, .6f) * GetExtent().Y, GetExtent().Z * FMath::FRandRange(.7f, 1.3f))) : Hood + FMath::VRand() * 30); P.V = V * .55f + FMath::VRand() * 30 + FVector(0, 0, 60);
			if (bFlame) { P.Heat = 1; P.Color = FLinearColor(.05f, .04f, .03f); P.Alpha = .8f; P.Size0 = 46; P.Size1 = bWreck ? 130 : 95; P.Life = .55f; P.Rise = 420; P.Drag = 2; } else { const float Dark = bBurning ? .05f : FMath::Lerp(.62f, .07f, FMath::Clamp(Bad * 1.5f, 0.f, 1.f)); P.Color = FLinearColor(Dark, Dark, Dark * 1.03f); P.Alpha = .10f + .42f * FMath::Clamp(Bad, 0.f, 1.f) * (bBurning ? 1.f : .7f); P.Size0 = 30; P.Size1 = 190 + 190 * Bad; P.Life = 2.3f; P.Rise = 85; } Fx->AddPuff(P);
		}
	}
}
