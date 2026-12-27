// Getting to a car, in, driving pose, and out again.
#include "Player/SunsetCharacter.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/SunsetEvents.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/SunsetAnim.h"
#include "Player/SunsetCamera.h"
#include "Player/SunsetFeel.h"
#include "Player/SunsetMovement.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetPlayer"

namespace
{
	// seconds of the way in and out
	constexpr float InAlign = 0.24f, InOpen = 0.30f, InPull = 0.62f, InMove = 0.72f, InClose = 0.26f, OutOpen = 0.24f, OutMove = 0.62f, OutClose = 0.30f;
	constexpr float SeatDrop = 47.f;	// the feet plane of a sitting body under his hips, as in the clips
	constexpr float InRate = 1.45f, OutRate = 1.4f;	// the clips are calm; the game is not
	FTransform SeatRoot(const ASunsetVehicle& Car, int32 Seat) { FTransform S = Car.GetSeatTransform(Seat).GetRelativeTransform(Car.GetActorTransform()); S.SetScale3D(FVector::OneVector); S.AddToTranslation(S.GetUnitAxis(EAxis::Z) * -SeatDrop); return S; }	// in car space
	/** The enter clip's first place in car space: its last one is the seat. */
	FTransform EnterStart(const ASunsetVehicle& Car, int32 Seat, const UAnimSequence* Seq) { FTransform S = USunsetAnimLibrary::RootAt(Seq, 100.f, Seat % 2 == 1).Inverse() * SeatRoot(Car, Seat); FVector P = S.GetLocation(); P.Z = 0.; S.SetLocation(P); return S; }
	/** The clips were made for a door 75 cm beside the hips. How much closer this car's door is. */
	float Narrow(const ASunsetVehicle& Car, int32 Seat) { return FMath::Clamp(75.f - float(Car.GetExtent().Y - FMath::Abs(SeatRoot(Car, Seat).GetLocation().Y)), -8.f, 30.f); }
	float Outward(int32 Seat) { return Seat % 2 ? 1.f : -1.f; }
	FTransform SeatActor(const ASunsetVehicle& Car, int32 Seat) { FTransform S = Car.GetSeatTransform(Seat); S.SetScale3D(FVector::OneVector); S.AddToTranslation(S.GetUnitAxis(EAxis::Z) * (Feel::CapsuleHalf + 2.f - SeatDrop)); return S; }
	bool Upright(const ASunsetVehicle& Car) { return Car.GetActorUpVector().Z > 0.45; }
	FVector HalfSize(const ASunsetVehicle& Car) { const FVector H = Car.GetExtent(); return H.X > 100. ? H : FVector(225, 92, 72); }
	/** Centre of the steering wheel in car space: its component, else the parts file, else where it usually is. */
	bool FindWheel(const ASunsetVehicle& Car, FVector& Out)
	{
		TArray<UStaticMeshComponent*> Parts; Car.GetComponents(Parts); for (const UStaticMeshComponent* P : Parts) if (P->GetName().Contains(TEXT("SteeringWheel")) || (P->GetStaticMesh() && P->GetStaticMesh()->GetName().Contains(TEXT("SteeringWheel")))) { Out = Car.GetActorTransform().InverseTransformPosition(P->GetComponentLocation()); return true; }
		FString Text; TSharedPtr<FJsonObject> Root; const TSharedPtr<FJsonObject>* Section; if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/vehicle_parts") / Car.GetSpec().Id.ToString() + TEXT(".json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) return false;
		if (!Root->TryGetObjectField(TEXT("parts"), Section)) return false; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; const TSharedPtr<FJsonObject>* W;
		if (!(*Section)->TryGetArrayField(TEXT("SteeringWheel"), A) && (*Section)->TryGetObjectField(TEXT("SteeringWheel"), W)) (*W)->TryGetArrayField(TEXT("pos"), A);
		if (!A || A->Num() < 3) return false; Out = FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) * 100.; return true;
	}
}

// ------------------------------------------------------------------ to the door
bool ASunsetCharacter::PickDoor(ASunsetVehicle& Car, int32& OutSeat, FTransform& OutStand) const
{
	if (!Upright(Car)) return false;
	float Best = 1e9f; const FVector Me = Car.GetActorTransform().InverseTransformPosition(GetActorLocation());
	for (int32 S = 0; S < FMath::Min(2, Car.NumSeats()); ++S)
	{
		FTransform T; if (!DoorSpot(Car, S, T) || !FitsAt(T.GetLocation() + FVector(0, 0, 6), &Car)) continue;
		const FVector P = Car.GetActorTransform().InverseTransformPosition(T.GetLocation()); float Way = float(FVector::Dist2D(P, Me)); if (P.Y * Me.Y < 0.) Way += 190.f; if (S == 1) Way += 210.f;	// climbing over takes time too
		if (Way < Best) { Best = Way; OutSeat = S; OutStand = T; }
	}
	return Best < 1e8f;
}

bool ASunsetCharacter::EnterVehicle(ASunsetVehicle* Car, bool bInstant)
{
	if (!Car || bDead || (Car == Vehicle.Get())) return Car && Car == Vehicle.Get();
	if (Vehicle.IsValid() || Ride.Car.IsValid()) ExitVehicle(true);
	if (!bInstant && (bArrested || Body != ESunsetBody::Foot || Car->IsWrecked() || FMath::Abs(Car->GetSpeedKmh()) > 28.f)) return false;
	Ride = FRide(); Ride.Car = Car; Ride.bWheel = FindWheel(*Car, Ride.Wheel); EndAttack(); bBlocking = bSprinting = false; if (bIsCrouched) { bCrouchKey = false; UnCrouch(); } if (GetMove()) GetMove()->FaceYaw.Reset();
	APawn* Other = Car->GetDriver(); if (Other == this) Other = nullptr; Ride.bTheft = !Car->bPlayerOwned && (!bInstant || Other); Ride.bPulled = Other == nullptr;
	if (bInstant) { EndRagdoll(); if (Other) { Car->SetDriver(nullptr); if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(Car); } if (Ride.bTheft) ReportTheft(); TakeSeat(); if (GetCameraBoom()) GetCameraBoom()->Snap(); return true; }

	FTransform Stand; if (!PickDoor(*Car, Ride.Seat, Stand))
	{
		if (!Upright(*Car)) { Ride = FRide(); HitByCarAgo = -2.2f; Car->PushUpright(this); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("grunt", GetActorLocation(), 0.7f, this); if (USunsetAnimInstance* A = GetAnim()) { FSunsetPlay P; P.BlendIn = 0.12f; P.BlendOut = 0.3f; P.bUpper = true; P.To = 0.7f; A->Play("Climb_High", P); } return false; }		// F turns it back onto its wheels, both arms up and against it
		Ride.bRoof = true; SetBody(ESunsetBody::ToCar); StartGetIn(); return true;	// both doors blocked: slip in from where he is
	}
	// around the bumper if the car is in the way
	const FTransform T = Car->GetActorTransform(); const FVector Half = HalfSize(*Car) + FVector(58, 52, 0), A = T.InverseTransformPosition(GetActorLocation()), B = T.InverseTransformPosition(Stand.GetLocation());
	if (A.Y * B.Y < 0. && FMath::Abs(A.X) < Half.X + 200.)
	{
		const double Front = FMath::Abs(Half.X - A.X) + FMath::Abs(Half.X - B.X), Rear = FMath::Abs(-Half.X - A.X) + FMath::Abs(-Half.X - B.X), X = Front < Rear ? Half.X : -Half.X;
		if (FMath::Abs(A.Y) < Half.Y + 60. || FMath::Abs(A.X) < Half.X) Ride.Path.Add(FVector(X, FMath::Sign(A.Y) * Half.Y, 0)); Ride.Path.Add(FVector(X, FMath::Sign(B.Y) * Half.Y, 0));
	}
	SetBody(ESunsetBody::ToCar); return true;
}

bool ASunsetCharacter::DoorSpot(const ASunsetVehicle& Car, int32 Seat, FTransform& Out) const
{
	if (!Car.GetDoorStand(Seat, Out)) return false; USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this); if (!L || !L->HasOwn("Car_Enter_L")) return true;
	FTransform S = EnterStart(Car, Seat, L->Find("Car_Enter_L")); S.AddToTranslation(FVector(0, -Outward(Seat) * Narrow(Car, Seat), 0)); S *= Car.GetActorTransform(); FVector P = S.GetLocation(); P.Z = Out.GetLocation().Z; if (FitsAt(P + FVector(0, 0, 6), &Car)) { S.SetLocation(P); Out = S; } return true;
}

void ASunsetCharacter::CancelRide()
{
	if (Body == ESunsetBody::ToCar) { SetBody(ESunsetBody::Foot); Ride = FRide(); if (GetMove()) GetMove()->FaceYaw.Reset(); }
}

void ASunsetCharacter::TickToCar(float Dt)
{
	ASunsetVehicle* Car = Ride.Car.Get(); FTransform Stand; if (!Car || Car->IsWrecked()) { CancelRide(); return; }
	const bool bStand = DoorSpot(*Car, Ride.Seat, Stand); const FVector Me = GetActorLocation(); FVector Goal = Ride.Path.Num() ? Car->GetActorTransform().TransformPosition(Ride.Path[0]) : Stand.GetLocation(); double Far = FVector::Dist2D(Goal, Me);
	if (Ride.Path.Num() && Far < 55.) { Ride.Path.RemoveAt(0); return; }
	if (FMath::Abs(Car->GetSpeedKmh()) > 25.f && BodyTime > 0.8f) { CancelRide(); return; }
	if (!Ride.Path.Num() && Far < 34.) { StartGetIn(); return; }
	Ride.Stuck = GetVelocity().Size2D() < 45. ? Ride.Stuck + Dt : 0.f; if (BodyTime > Feel::EnterWalkLimit || Ride.Stuck > 0.9f || !bStand) { StartGetIn(); return; }
	UCharacterMovementComponent* M = GetCharacterMovement(); const bool bLast = !Ride.Path.Num(); M->MaxWalkSpeed = bLast ? FMath::Clamp(float(Far) * 3.2f, 150.f, Feel::JogSpeed) : Feel::JogSpeed; M->MaxAcceleration = 2200.f; M->GroundFriction = 10.f;
	if (GetMove()) { GetMove()->TurnTime = 0.1f; GetMove()->MaxTurnRate = 620.f; } AddMovementInput((Goal - Me).GetSafeNormal2D(), 1.f, true);
}

// ------------------------------------------------------------------ in
void ASunsetCharacter::StartGetIn()
{
	ASunsetVehicle* Car = Ride.Car.Get(); if (!Car) { CancelRide(); return; }
	SetBody(ESunsetBody::GetIn); SetSolid(false); AttachToActor(Car, FAttachmentTransformRules::KeepWorldTransform); Ride.From = GetActorTransform().GetRelativeTransform(Car->GetActorTransform());
	if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(Car); Car->SetDriveInput(0.f, 0.f, true);
	USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this); if (GetAnim() && !Ride.bRoof && L->HasOwn("Car_Enter_L"))
	{
		FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetDoorFloor), false, this); Q.AddIgnoredActor(Car); Ride.Seq = L->Find("Car_Enter_L"); const FVector P = (EnterStart(*Car, Ride.Seat, Ride.Seq) * Car->GetActorTransform()).GetLocation();
		Ride.Floor = GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 90), P - FVector(0, 0, 90), ECC_Pawn, Q) ? float(Car->GetActorTransform().InverseTransformPosition(H.ImpactPoint).Z) : 0.f;
		FSunsetPlay Play; Play.Rate = InRate; Play.BlendIn = 0.2f; Play.bHold = true; Play.bMirror = Ride.Seat == 1; Ride.Anim = GetAnim()->Play("Car_Enter_L", Play);
	}
}

void ASunsetCharacter::ReportTheft()
{
	ASunsetVehicle* Car = Ride.Car.Get(); if (!Car || !Ride.bTheft) return; Ride.bTheft = false;
	static const FName Taken("TakenByPlayer"); if (Car->Tags.Contains(Taken) && !Car->GetDriver()) return; Car->Tags.AddUnique(Taken);		// stepping out and in again is not a second theft
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->ReportCrime(ESunsetCrime::VehicleTheft, Car->GetActorLocation(), this, Car);
}

/** The traffic system hears of the theft and lets its driver climb out and run. Whoever still sits there afterwards is simply put beside the car. */
void ASunsetCharacter::PullDriverOut(ASunsetVehicle& Car)
{
	USunsetEvents* E = USunsetEvents::Get(this); FTransform Stand; if (!Car.GetDoorStand(Ride.Seat, Stand)) Stand = GetActorTransform();
	if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->Release(&Car); if (E && Car.GetDriver() && Car.GetDriver() != this) { E->Panic(Car.GetActorLocation(), 1500.f, this); E->Sound("grunt", Stand.GetLocation(), 0.8f, Car.GetDriver()); } ReportTheft();
	if (APawn* D = Car.GetDriver(); D && D != this)
	{
		Car.SetDriver(nullptr); if (D->GetAttachParentActor() == &Car) { D->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); D->SetActorLocationAndRotation(Stand.GetLocation() - Car.GetActorForwardVector() * 130. + FVector(0, 0, 96), FRotator(0, Car.GetActorRotation().Yaw + 180., 0), false, nullptr, ETeleportType::TeleportPhysics); }
	}
}

/** Follows the root of the enter clip from the door to the seat, over the real floor heights. */
void ASunsetCharacter::TickInClip(ASunsetVehicle& Car, float Dt)
{
	const bool bRight = Ride.Seat == 1; USunsetEvents* E = USunsetEvents::Get(this); USunsetAnimInstance* A = GetAnim(); float Rate = InRate; const float Door = USunsetAnimLibrary::CurveAt(Ride.Seq, "DoorAngle", Ride.Clip);
	if (Ride.bTheft && Door > 40.f) { if (!Ride.bPulled && Ride.Held < InPull) { Ride.Held += Dt; Rate = 0.12f; if (Ride.Held > InPull * 0.4f) { PullDriverOut(Car); } } else PullDriverOut(Car); }
	else if (!Ride.bPulled && Ride.Held > 0.f && Ride.Held < InPull) { Ride.Held += Dt; Rate = 0.12f; }
	if (A) A->SetRate(Ride.Anim, Rate); Ride.Clip = FMath::Min(Ride.Clip + Dt * Rate, Ride.Seq->GetPlayLength());
	const FTransform Start = EnterStart(Car, Ride.Seat, Ride.Seq); FTransform Now = USunsetAnimLibrary::RootAt(Ride.Seq, Ride.Clip, bRight) * Start; FVector P = Now.GetLocation(); P.Z = FMath::Lerp(double(Ride.Floor), SeatRoot(Car, Ride.Seat).GetLocation().Z, FMath::SmoothStep(1.f, 1.85f, Ride.Clip)) + Feel::CapsuleHalf + 2.;
	const float Near = Narrow(Car, Ride.Seat); P.Y -= Outward(Ride.Seat) * Near * (1.f - FMath::SmoothStep(1.05f, 1.75f, Ride.Clip)); if (A) A->ShiftLimb(bRight ? ESunsetLimb::HandR : ESunsetLimb::HandL, Car.GetActorRightVector() * -Outward(Ride.Seat) * Near, Ride.Clip > 1.62f && Ride.Clip < 2.2f ? 1.f : 0.f, 16.f);
	const float In = FMath::SmoothStep(0.f, 0.28f, BodyTime); SetActorRelativeLocation(FMath::Lerp(Ride.From.GetLocation(), P, double(In))); SetActorRelativeRotation(FQuat::Slerp(Ride.From.GetRotation(), Now.GetRotation(), In));
	const float Was = Ride.DoorOpen; Ride.DoorOpen = FMath::Clamp(Door / 60.f, 0.f, 1.f); Car.SetDoor(Ride.Seat, Ride.DoorOpen); if (E && Was < 0.04f && Ride.DoorOpen >= 0.04f && Ride.Clip < 1.f) E->Sound("car_door_open", GetActorLocation(), 0.9f, &Car); if (E && Was >= 0.06f && Ride.DoorOpen < 0.06f && Ride.Clip > 1.5f) E->Sound("car_door", GetActorLocation(), 1.f, &Car);
	if (Ride.Clip > 2.28f) { Ride.DoorOpen = 0.f; Car.SetDoor(Ride.Seat, 0.f); TakeSeat(); }
}

void ASunsetCharacter::TickGetIn(float Dt)
{
	ASunsetVehicle* Car = Ride.Car.Get(); if (!Car) { DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Falling); if (GetAnim()) { GetAnim()->SetHip(FVector::ZeroVector, 0.f); GetAnim()->ReleaseLimbs(); GetAnim()->StopAll(); GetAnim()->bDriving = false; } SetBody(ESunsetBody::Foot); return; }
	if (Ride.Seq) { TickInClip(*Car, Dt); return; }
	const FTransform T = Car->GetActorTransform(); FTransform Stand; if (!Car->GetDoorStand(Ride.Seat, Stand)) Stand = Ride.From * T;
	const float Pull = Ride.bPulled ? 0.f : InPull, Open = InAlign, Move = Open + InOpen + Pull, End = Move + InMove; USunsetEvents* E = USunsetEvents::Get(this); USunsetAnimInstance* A = GetAnim(); const double Side = Ride.Seat % 2 ? 1. : -1.;

	if (BodyTime > Open && !Ride.bRoof) { if (!Ride.bDoorSound) { Ride.bDoorSound = true; if (E) E->Sound("car_door_open", Stand.GetLocation(), 0.9f, Car); } Ride.DoorOpen = FMath::Min(1.f, Ride.DoorOpen + Dt / InOpen); Car->SetDoor(Ride.Seat, FMath::SmoothStep(0.f, 1.f, Ride.DoorOpen)); }
	if (BodyTime > Open + InOpen && Ride.bTheft && (Ride.bPulled || BodyTime > Open + InOpen + Pull * 0.45f))
	{
		PullDriverOut(*Car);
	}
	// stand -> seat in car space, turning from the door to the road
	const float In = FMath::Clamp((BodyTime - Move) / InMove, 0.f, 1.f), S = FMath::SmoothStep(0.f, 1.f, In), AlignA = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(BodyTime / InAlign, 0.f, 1.f));
	FTransform Foot = Stand.GetRelativeTransform(T); Foot.AddToTranslation(FVector(0, 0, Feel::CapsuleHalf + 3.f)); FTransform At; At.Blend(Ride.From, Foot, AlignA); const FTransform Seat = SeatActor(*Car, Ride.Seat).GetRelativeTransform(T);
	FVector P = FMath::Lerp(At.GetLocation(), Seat.GetLocation(), double(S)); P.X += FMath::Sin(In * UE_PI) * 6.; const FQuat Q = FQuat::Slerp(At.GetRotation(), Seat.GetRotation(), FMath::SmoothStep(0.15f, 0.9f, In)); SetActorRelativeLocation(P); SetActorRelativeRotation(Q);
	if (A)
	{
		if (BodyTime > Open * 0.6f && In < 0.3f) { const FVector Handle = T.TransformPosition(Foot.GetLocation() + FVector(-22, -Side * 52, 4)); A->SetLimb(Ride.Seat % 2 ? ESunsetLimb::HandR : ESunsetLimb::HandL, Handle, Ride.bRoof ? 0.f : 0.85f, FVector::ZeroVector, 12.f); }
		SitPose(*Car, Ride.Seat, S, In > 0.62f);
	}
	if (BodyTime >= End) TakeSeat();
}

void ASunsetCharacter::TakeSeat()
{
	ASunsetVehicle* Car = Ride.Car.Get(); if (!Car) return;
	SetSolid(false); if (GetAttachParentActor() != Car) AttachToActor(Car, FAttachmentTransformRules::KeepWorldTransform);
	Vehicle = Car; SetBody(ESunsetBody::Drive); SteerShown = 0.f; bHandbrake = false; Focus = nullptr; if (Car->GetMode() != ESunsetVehicleMode::Physics) Car->SetMode(ESunsetVehicleMode::Physics); Car->SetDriver(this); Car->SetDriveInput(0.f, 0.f, false);
	if (Ride.Seat == 0) { const FTransform S = SeatActor(*Car, 0); SetActorLocationAndRotation(S.GetLocation(), S.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics); }
	Ride.Seq = nullptr; if (USunsetAnimInstance* A = GetAnim()) { A->ResetFeet(); if (Ride.Anim) A->Stop(Ride.Anim, 0.35f); Ride.Anim = 0; SitPose(*Car, Ride.Seat, 1.f, true); }
	if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnPlayerEnteredVehicle.Broadcast(Car);
}

/** Hips on the seat, feet on the pedals, hands on the rim. */
void ASunsetCharacter::SitPose(ASunsetVehicle& Car, int32 Seat, float Alpha, bool bHands)
{
	USunsetAnimInstance* A = GetAnim(); if (!A) return; const FTransform S = Car.GetSeatTransform(Seat); const FVector X = S.GetUnitAxis(EAxis::X), Y = S.GetUnitAxis(EAxis::Y), Z = S.GetUnitAxis(EAxis::Z), Hip = S.GetLocation(); 	if (USunsetAnimLibrary::Get(this)->HasOwn("Sit_Drive") && Body == ESunsetBody::Drive)
	{
		// the clip sits and holds a wheel 38 cm ahead of and 34 cm over the hips; this car's wheel may be elsewhere
		A->bDriving = true; A->Steer = SteerShown; A->SetHip(FVector::ZeroVector, 0.f); if (!Ride.bWheel || Seat != 0) { A->ReleaseLimbs(); return; }
		FVector Off = Car.GetActorTransform().TransformPosition(Ride.Wheel) - (Hip + X * 37.5 + Z * 34.); Off = Off.GetClampedToMaxSize(26.); for (const ESunsetLimb H : { ESunsetLimb::HandL, ESunsetLimb::HandR }) A->ShiftLimb(H, Off, bHands ? 1.f : 0.f, 8.f); return;
	}
	const bool bOwn = false;
	const float Duck = Body == ESunsetBody::Drive ? 0.f : FMath::Sin(Alpha * UE_PI); A->SetHip(Hip + Z * 3., Alpha, bOwn ? 0.f : 15.f * Alpha - 34.f * Duck);
	const double Gas = FMath::Max(0., Stick.Y) * 5., Stop = FMath::Max(0., -Stick.Y) * 5.; const float Legs = bOwn ? 0.f : FMath::SmoothStep(0.45f, 0.95f, Alpha);
	A->SetLimb(ESunsetLimb::FootL, Hip + X * (67. + Stop) - Y * 13. - Z * 25., Legs, X * 0.6 - Y * 0.28 + Z, 12.f); A->SetLimb(ESunsetLimb::FootR, Hip + X * (69. + Gas) + Y * 11. - Z * 25., Legs, X * 0.6 + Y * 0.2 + Z, 12.f);
	const FVector Wheel = Ride.bWheel && Seat == 0 ? Car.GetActorTransform().TransformPosition(Ride.Wheel) : Hip + X * 44. + Z * 29.; const FVector Up = (X * 0.42 + Z * 0.91).GetSafeNormal(); const double Turn = SteerShown * 1.15;
	const auto Rim = [&](double Angle) { return Wheel + (Up * FMath::Cos(Angle) + Y * FMath::Sin(Angle)) * 17.5 - X * 4.5; }; const float Hold = bHands && Seat == 0 ? 1.f : 0.f;
	A->SetLimb(ESunsetLimb::HandL, Rim(-1.32 + Turn), Hold, -Y * 0.55 - Z - X * 0.2, 11.f); A->SetLimb(ESunsetLimb::HandR, Rim(1.32 + Turn), Hold, Y * 0.55 - Z - X * 0.2, 11.f);
}

void ASunsetCharacter::TickDrive(float Dt)
{
	ASunsetVehicle* Car = Vehicle.Get();
	if (!Car) { Vehicle = nullptr; DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); Ride = FRide(); if (USunsetAnimInstance* A = GetAnim()) { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); A->StopAll(); A->bDriving = false; } SetBody(ESunsetBody::Foot); PlaceAt(GetActorLocation() - FVector(0, 0, 90), float(GetActorRotation().Yaw)); return; }
	// fire and water: he is told, and he does not go down with the car
	if (!Car->IsBurning()) bToldFire = false; else if (!bToldFire && !Car->IsWrecked()) { bToldFire = true; if (USunsetEvents* E = USunsetEvents::Get(this)) E->Notify(LOCTEXT("Burns", "Araba yanıyor! F ile in ve uzaklaş"), ESunsetNotify::Warning); }
	const USunsetSky* Sky = USunsetSky::Get(this); const bool bSunk = Car->IsWrecked() && Sky && USunsetSky::DistanceToShore(Car->GetActorLocation()) > 0.f && Sky->GetWaterHeight(Car->GetActorLocation()) > Car->GetActorLocation().Z + 40.; SunkFor = bSunk ? SunkFor + Dt : 0.f; if (SunkFor > Feel::SunkSeconds && Ride.Seat == 0 && !bDead && !bArrested) { SunkFor = 0.f; ExitVehicle(); return; }
	if (Ride.DoorOpen > 0.f) { Ride.DoorOpen = FMath::Max(0.f, Ride.DoorOpen - Dt / InClose); Car->SetDoor(Ride.Seat, Ride.DoorOpen); if (Ride.DoorOpen == 0.f) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("car_door", GetActorLocation(), 1.f, Car); }
	if (Ride.Seat != 0)
	{
		// came in on the other side: slide across
		const float U = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(BodyTime / 0.55f, 0.f, 1.f)); FTransform M; M.Blend(SeatActor(*Car, Ride.Seat), SeatActor(*Car, 0), U); M.AddToTranslation(Car->GetActorUpVector() * FMath::Sin(U * UE_PI) * 7.); SetActorLocationAndRotation(M.GetLocation(), M.GetRotation());
		if (USunsetAnimInstance* A = GetAnim()) { SitPose(*Car, 0, 1.f, U > 0.7f); if (!A->bDriving) A->SetHip(FMath::Lerp(Car->GetSeatTransform(Ride.Seat).GetLocation(), Car->GetSeatTransform(0).GetLocation(), double(U)) + Car->GetActorUpVector() * (3. + FMath::Sin(U * UE_PI) * 7.), 1.f, 15.f); }
		if (U >= 1.f) { const int32 Door = Ride.Seat; Ride.Seat = 0; if (Ride.DoorOpen > 0.f) { Car->SetDoor(Door, 0.f); Ride.DoorOpen = 0.f; } }
		return;
	}
	SteerShown = FMath::FInterpTo(SteerShown, FMath::Clamp(Car->GetSteer01() * 1.2f, -1.f, 1.f), Dt, 14.f); SitPose(*Car, 0, 1.f, true);
	if (USunsetAnimInstance* A = GetAnim())
	{
		const bool bBack = Car->GetSpeedKmh() < -4.f || (GetCameraBoom() && GetCameraBoom()->IsLookingBack()); const FVector Cam = Controller ? Controller->GetControlRotation().Vector() : Car->GetActorForwardVector(), Eye = Car->GetSeatTransform(0).GetLocation() + Car->GetActorUpVector() * 70.;
		const FVector Way = bBack ? Car->GetActorRightVector() * 0.9 + Car->GetActorForwardVector() * 0.12 : FVector::DotProduct(Cam, Car->GetActorForwardVector()) > 0.25 ? FMath::Lerp(Car->GetActorForwardVector() + Car->GetActorRightVector() * SteerShown * 0.35, Cam, 0.5) : Car->GetActorForwardVector(); A->LookAt(Eye + FVector(Way.X, Way.Y, 0.) * 900., 0.9f);
	}
}

/** Only the picture shakes here; the car itself hurts its driver. */
void ASunsetCharacter::OnCrash(ASunsetVehicle* V, AActor*, float Kmh)
{
	if (!V || V != Vehicle.Get() || Kmh < 12.f) return; if (GetCameraBoom()) GetCameraBoom()->AddShake(FMath::GetMappedRangeValueClamped(FVector2f(12, 90), FVector2f(0.22f, 0.9f), Kmh));
}

// ------------------------------------------------------------------ out
bool ASunsetCharacter::FindExit(ASunsetVehicle& Car, int32& OutSeat, FVector& OutFeet, float& OutYaw) const
{
	const FVector Seat = Car.GetSeatTransform(0).GetLocation(); OutYaw = float(Car.GetActorRotation().Yaw);
	const auto Ground = [&](const FVector& P, FVector& Out) { FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SunsetExit), false, this); Q.AddIgnoredActor(&Car); if (!GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 110), P - FVector(0, 0, 260), ECC_Pawn, Q) || H.bStartPenetrating) return false; Out = H.ImpactPoint;
		FHitResult W; return !GetWorld()->LineTraceSingleByChannel(W, Seat + FVector(0, 0, 25), Out + FVector(0, 0, 95), ECC_Pawn, Q); };
	if (Upright(Car)) for (int32 S = 0; S < FMath::Min(2, Car.NumSeats()); ++S) { FTransform T; if (Car.GetDoorStand(S, T) && Ground(T.GetLocation(), OutFeet) && FitsAt(OutFeet + FVector(0, 0, 3), &Car)) { OutSeat = S; return true; } }
	OutSeat = -1; const double R = HalfSize(Car).X * 0.5 + 95.;
	for (int32 Ring = 0; Ring < 3; ++Ring) for (int32 I = 0; I < 12; ++I) { const FVector P = Car.GetActorLocation() + FRotator(0, OutYaw - 90. + I * 30. * (I % 2 ? 1 : -1), 0).Vector() * (R + Ring * 90.); if (Ground(P, OutFeet) && FitsAt(OutFeet + FVector(0, 0, 3))) return true; }
	const FBox B = Car.GetComponentsBoundingBox(); OutFeet = FVector(Car.GetActorLocation().X, Car.GetActorLocation().Y, B.IsValid ? B.Max.Z + 6. : Car.GetActorLocation().Z + 170.); return true;	// the roof
}

void ASunsetCharacter::LeaveSeat()
{
	ASunsetVehicle* Car = Vehicle.IsValid() ? Vehicle.Get() : Ride.Car.Get(); const bool bWas = Vehicle.IsValid(); Vehicle = nullptr;
	if (Car) { Car->SetHorn(false); Car->SetDriveInput(0.f, 0.f, true); if (Car->GetDriver() == this) Car->SetDriver(nullptr); }
	if (USunsetCameraBoom* B = GetCameraBoom()) B->SetLookBack(false); if (USunsetAnimInstance* A = GetAnim()) { if (Ride.Anim) A->Stop(Ride.Anim, 0.25f); Ride.Anim = 0; A->bDriving = false; A->Steer = 0.f; } bHandbrake = false;
	if (bWas && Car) if (USunsetEvents* E = USunsetEvents::Get(this)) E->OnPlayerExitedVehicle.Broadcast(Car);
}

void ASunsetCharacter::ExitVehicle(bool bInstant)
{
	if (Body == ESunsetBody::ToCar) { CancelRide(); return; }
	ASunsetVehicle* Car = Vehicle.IsValid() ? Vehicle.Get() : Ride.Car.Get(); if (!Car) { Vehicle = nullptr; Ride = FRide(); return; } if (!bInstant && Body != ESunsetBody::Drive) return;
	const FVector Vel = Car->GetVelocity(); const float Kmh = float(Vel.Size()) * 0.036f; int32 Seat = 0; FVector Feet; float Yaw; FindExit(*Car, Seat, Feet, Yaw); USunsetAnimInstance* A = GetAnim();
	if (!bInstant && Kmh > Feel::BailKmh)
	{
		// out of the moving car: a throw, then he picks himself up
		LeaveSeat(); if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("car_door_open", GetActorLocation(), 1.f, Car); DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); const double Side = Seat == 1 ? 1. : -1.; const FVector Out = Car->GetActorRightVector() * Side;
		const FVector P = Car->GetActorTransform().TransformPosition(FVector(-15, Side * (HalfSize(*Car).Y + 48.), 0.)) + FVector(0, 0, Feel::CapsuleHalf + 12.f); SetActorLocationAndRotation(P, FRotator(0, Vel.Rotation().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics); Ride = FRide();
		if (A) { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); A->ResetFeet(); } HitByCarAgo = 0.f; Tumble(Vel * 0.8 + Out * 260. + FVector(0, 0, 130), 1.0f);
		FSunsetDamageEvent D; D.Type = ESunsetDamage::Fall; D.Amount = FMath::Min(55.f, (Kmh - Feel::BailKmh) * 0.42f + 3.f); D.Location = P; TakeSunsetDamage(D); return;
	}
	LeaveSeat();
	if (bInstant)
	{
		DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); if (Ride.DoorOpen > 0.f) Car->SetDoor(Ride.Seat, 0.f); Ride = FRide(); if (A) { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); if (!bArrested) A->StopAll(0.05f); A->ResetFeet(); }
		SetActorLocationAndRotation(Feet + FVector(0, 0, Feel::CapsuleHalf + 3.f), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics); SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking); SetBody(ESunsetBody::Foot); bWasFalling = false; return;
	}
	if (Ride.DoorOpen > 0.f) Car->SetDoor(Ride.Seat, 0.f); const FTransform T = Car->GetActorTransform(); Ride.Car = Car; Ride.Seat = FMath::Max(0, Seat); Ride.bRoof = Seat < 0; Ride.DoorOpen = 0.f; Ride.bDoorSound = false; Ride.From = GetActorTransform().GetRelativeTransform(T); Ride.Out = T.InverseTransformPosition(Feet + FVector(0, 0, Feel::CapsuleHalf + 3.f)); Ride.OutYaw = Yaw; SetBody(ESunsetBody::GetOut);
	Ride.Seq = nullptr; Ride.Clip = 0.f; Ride.Floor = float(T.InverseTransformPosition(Feet).Z); USunsetAnimLibrary* L = USunsetAnimLibrary::Get(this);
	if (A && Seat >= 0 && L->HasOwn("Car_Exit_L"))
	{
		const UAnimSequence* Q = L->Find("Car_Exit_L"); FTransform Last = USunsetAnimLibrary::RootAt(Q, 100.f, Seat == 1) * SeatRoot(*Car, Seat); Last.AddToTranslation(FVector(0, -Outward(Seat) * Narrow(*Car, Seat), 0)); FVector End = (Last * T).GetLocation(); End.Z = Feet.Z + 4.;
		if (FitsAt(End, Car)) { Ride.Seq = Q; A->ReleaseLimbs(); FSunsetPlay P; P.Rate = OutRate; P.BlendIn = 0.18f; P.BlendOut = 0.3f; P.bHold = true; P.bMirror = Seat == 1; Ride.Anim = A->Play("Car_Exit_L", P); }
	}
}

/** Follows the root of the exit clip; the player may walk off as soon as he stands outside, the door then falls shut behind him. */
void ASunsetCharacter::TickOutClip(ASunsetVehicle& Car, float Dt)
{
	const bool bRight = Ride.Seat == 1; USunsetEvents* E = USunsetEvents::Get(this); Ride.Clip = FMath::Min(Ride.Clip + Dt * OutRate, Ride.Seq->GetPlayLength()); const FTransform Seat = SeatRoot(Car, Ride.Seat); FTransform Now = USunsetAnimLibrary::RootAt(Ride.Seq, Ride.Clip, bRight) * Seat;
	FVector P = Now.GetLocation(); P.Z = FMath::Lerp(Seat.GetLocation().Z, double(Ride.Floor), FMath::SmoothStep(0.55f, 1.3f, Ride.Clip)) + Feel::CapsuleHalf + 2.; const float Near = Narrow(Car, Ride.Seat); P.Y -= Outward(Ride.Seat) * Near * FMath::SmoothStep(0.5f, 1.2f, Ride.Clip);
	if (USunsetAnimInstance* A = GetAnim()) A->ShiftLimb(bRight ? ESunsetLimb::HandR : ESunsetLimb::HandL, Car.GetActorRightVector() * -Outward(Ride.Seat) * Near, Ride.Clip < 0.6f ? 1.f : 0.f, 16.f);
	const float In = FMath::SmoothStep(0.f, 0.2f, BodyTime); SetActorRelativeLocation(FMath::Lerp(Ride.From.GetLocation(), P, double(In))); SetActorRelativeRotation(FQuat::Slerp(Ride.From.GetRotation(), Now.GetRotation(), In));
	const float Was = Ride.DoorOpen; Ride.DoorOpen = FMath::Clamp(USunsetAnimLibrary::CurveAt(Ride.Seq, "DoorAngle", Ride.Clip) / 60.f, 0.f, 1.f); Car.SetDoor(Ride.Seat, Ride.DoorOpen);
	if (E && Was < 0.04f && Ride.DoorOpen >= 0.04f && Ride.Clip < 1.f) E->Sound("car_door_open", GetActorLocation(), 0.9f, &Car); if (E && Was >= 0.06f && Ride.DoorOpen < 0.06f && Ride.Clip > 1.5f) E->Sound("car_door", GetActorLocation(), 1.f, &Car);
	if (Ride.Clip > 2.2f || (Ride.Clip > 1.42f && !Stick.IsNearlyZero(0.3))) StepOut();
}

void ASunsetCharacter::TickGetOut(float Dt)
{
	ASunsetVehicle* Car = Ride.Car.Get(); USunsetAnimInstance* A = GetAnim(); const float U = FMath::Clamp((BodyTime - OutOpen * 0.8f) / OutMove, 0.f, 1.f), S = FMath::SmoothStep(0.f, 1.f, U);
	if (Car && Ride.Seq) { TickOutClip(*Car, Dt); return; }
	if (Car)
	{
		const FTransform T = Car->GetActorTransform(); USunsetEvents* E = USunsetEvents::Get(this);
		if (!Ride.bRoof) { if (!Ride.bDoorSound) { Ride.bDoorSound = true; if (E) E->Sound("car_door_open", GetActorLocation(), 0.9f, Car); } Ride.DoorOpen = FMath::Clamp(Ride.DoorOpen + (U < 0.8f ? Dt / OutOpen : -Dt / OutClose), 0.f, 1.f); Car->SetDoor(Ride.Seat, FMath::SmoothStep(0.f, 1.f, Ride.DoorOpen)); }
		const FVector P = FMath::Lerp(Ride.From.GetLocation(), Ride.Out, double(S)); const FRotator Out(0, Ride.OutYaw, 0); const FQuat Q = FQuat::Slerp(Ride.From.GetRotation(), T.InverseTransformRotation(Out.Quaternion()), S); SetActorRelativeLocation(P); SetActorRelativeRotation(Q);
		if (A) { if (U < 1.f) SitPose(*Car, Ride.Seat, 1.f - S, false); else { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); } }
	}
	if (!Car || U >= 1.f) StepOut();
}

void ASunsetCharacter::StepOut()
{
	ASunsetVehicle* Car = Ride.Car.Get(); USunsetAnimInstance* A = GetAnim(); if (A && Ride.Anim) A->Stop(Ride.Anim, 0.28f);
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); SetActorRotation(FRotator(0, GetActorRotation().Yaw, 0)); if (A) { A->SetHip(FVector::ZeroVector, 0.f); A->ReleaseLimbs(); A->ResetFeet(); }
	SetSolid(true); GetCharacterMovement()->SetMovementMode(MOVE_Walking); if (GetMove()) GetMove()->StopTurning(); bWasFalling = false; SetBody(ESunsetBody::Foot); if (Car) { ClosingCar = Car; ClosingSeat = Ride.Seat; ClosingDoor = Ride.DoorOpen; } Ride = FRide();
}

void ASunsetCharacter::TickDoorBehind(float Dt)
{
	if (ClosingDoor <= 0.f) return; ASunsetVehicle* Car = ClosingCar.Get(); if (!Car) { ClosingDoor = 0.f; return; }
	ClosingDoor = FMath::Max(0.f, ClosingDoor - Dt / OutClose); Car->SetDoor(ClosingSeat, FMath::SmoothStep(0.f, 1.f, ClosingDoor)); if (ClosingDoor <= 0.f) if (USunsetEvents* E = USunsetEvents::Get(this)) E->Sound("car_door", Car->GetSeatTransform(ClosingSeat).GetLocation(), 1.f, Car);
}

#undef LOCTEXT_NAMESPACE
