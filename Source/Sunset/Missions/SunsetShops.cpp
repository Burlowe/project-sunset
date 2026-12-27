#include "Missions/SunsetShops.h"
#include "Sunset.h"
#include "AI/SunsetTraffic.h"
#include "AI/SunsetWanted.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/SunsetCity.h"
#include "Core/SunsetEvents.h"
#include "Core/SunsetProfile.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Missions/SunsetMissionActors.h"
#include "Missions/SunsetMissions.h"
#include "Player/SunsetCharacter.h"
#include "QA/SunsetTest.h"
#include "UI/SunsetHUD.h"
#include "Vehicles/SunsetVehicle.h"
#include "World/SunsetSky.h"

#define LOCTEXT_NAMESPACE "SunsetShops"

/** Prices that are not in shops.json. */
namespace SunsetPrices
{
	constexpr float RepairShare = 0.11f;	// a full repair costs this part of the car's price
	constexpr int32 RepairBase = 60, StreetCar = 9000, Tow = 150;
	constexpr float GarageReach = 4500.f;	// how near to the door the car must stand, cm
}

/** Clothes whose mesh is not in the game yet stay out of the shop: nobody should pay for something invisible. */
static bool HasMesh(const FSunsetJson& J)
{
	const FString M = J.Str(TEXT("mesh")); return M.IsEmpty() || FPackageName::DoesPackageExist(TEXT("/Game/Sunset/Characters/") + (M.Contains(TEXT("/")) ? M : M / TEXT("SKM_") + M)) || J.Num(TEXT("price")) == 0;
}
static FName Key(const TCHAR* Prefix, FName Id) { return FName(*(Prefix + Id.ToString())); }

USunsetShops* USunsetShops::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetShops>() : nullptr;
}

void USunsetShops::Initialize(FSubsystemCollectionBase& Collection) { Super::Initialize(Collection); Root = FSunsetJson::File(TEXT("shops.json")); }

void USunsetShops::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); USunsetEvents* E = USunsetEvents::Get(this); if (!E) return;
	E->OnPlayerEnteredVehicle.AddWeakLambda(this, [this](ASunsetVehicle* V) { if (V) LastDriven = V; });
	E->OnPlayerExitedVehicle.AddWeakLambda(this, [this](ASunsetVehicle* V) { if (V) LastDriven = V; StoreCars(); });
}

void USunsetShops::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Shops");
	Super::Tick(DeltaTime); const USunsetMissions* M = USunsetMissions::Get(this); const USunsetProfile* P = USunsetProfile::Get(this); if (!M || !M->IsLive() || !P || !P->Data) return;
	if (!bDoors) OpenDoors();
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); if (C && C->GetVehicle()) LastDriven = C->GetVehicle(); if ((StoreIn -= DeltaTime) <= 0.f) { StoreIn = 1.f; if (SeenSave.Get() == P->Data.Get()) StoreCars(); }	// so that saving at any moment has the true state
	if (SeenSave.Get() != P->Data.Get() && C)
	{
		SeenSave = P->Data.Get(); for (auto& O : Owned) if (O.Value.IsValid()) O.Value->Destroy(); Owned.Reset(); LastDriven = nullptr; Wear();
		if (P->Data->Vehicles.Num()) FetchCar(P->Data->Vehicles.Last().Model, C->GetActorLocation());	// the last car he drove waits nearby
	}
}

/** A small ring at each shop door. */
void USunsetShops::OpenDoors()
{
	bDoors = true; const USunsetCity* City = USunsetCity::Get(this); if (!City) return;
	for (const FSunsetPoi& Poi : City->Pois)
	{
		const FSunsetJson S = Root.Obj(TEXT("shops")).Obj(*Poi.Type.ToString()); if (!S) continue; const FName Kind = Poi.Type, Id = Poi.Id;
		if (ASunsetMissionSpot* Spot = ASunsetMissionSpot::Spawn(GetWorld(), FSunsetPlace::Ground(GetWorld(), Poi.Transform.GetLocation()), S.Text(TEXT("door")), ESunsetMarker::Shop, 95.f, false, [this, Kind, Id](APawn*) { if (ASunsetHUD* H = ASunsetHUD::Get(this)) H->OpenShop(Kind, Id); })) { Spot->Priority = 8; Spot->Strength = 0.7f; Spot->Reach = 190.f; }
	}
}

// --- the player's cars

ASunsetVehicle* USunsetShops::GetOwnedCar(FName Model) const { const TWeakObjectPtr<ASunsetVehicle>* V = Owned.Find(Model); return V ? V->Get() : nullptr; }

ASunsetVehicle* USunsetShops::GetGarageCar() const
{
	ASunsetVehicle* V = LastDriven.Get(); const USunsetCity* City = USunsetCity::Get(this); const FSunsetPoi* G = City ? City->FindPoi(TEXT("garage")) : nullptr;
	return V && G && !V->bPolice && FVector::Dist2D(V->GetActorLocation(), G->Transform.GetLocation()) < SunsetPrices::GarageReach ? V : nullptr;
}

bool USunsetShops::FreeSpot(const FVector& Near, FTransform& Out) const
{
	const USunsetCity* City = USunsetCity::Get(this); if (!City) return false; TArray<const FSunsetSpot*> S;
	FCollisionObjectQueryParams O; O.AddObjectTypesToQuery(ECC_Vehicle); O.AddObjectTypesToQuery(ECC_PhysicsBody); O.AddObjectTypesToQuery(ECC_Pawn); O.AddObjectTypesToQuery(ECC_WorldDynamic); TArray<FOverlapResult> Hits;
	const auto Free = [&](const FTransform& T) { return !GetWorld()->OverlapMultiByObjectType(Hits, T.GetLocation() + FVector(0, 0, 110), T.GetRotation(), O, FCollisionShape::MakeBox(FVector(240, 95, 60))); };
	for (const TCHAR* Shop : { TEXT("garage"), TEXT("dealer") }) if (const FSunsetPoi* Poi = City->FindPoi(Shop); Poi && FVector::Dist2D(Poi->Transform.GetLocation(), Near) < 4000.f)	// these two have their own bays beside the door
		for (const FString& B : Root.Obj(TEXT("shops")).Obj(Shop).Strings(TEXT("bays"))) if (const FSunsetPlace P = FSunsetPlace::Resolve(GetWorld(), B); P.bOk && Free(P.Transform())) { Out = P.Transform(); return true; }
	 for (const FSunsetSpot& X : City->Parking) if (FVector::DistSquared2D(X.Transform.GetLocation(), Near) < FMath::Square(9000.f)) S.Add(&X);
	S.Sort([&Near](const FSunsetSpot& A, const FSunsetSpot& B) { return FVector::DistSquared2D(A.Transform.GetLocation(), Near) < FVector::DistSquared2D(B.Transform.GetLocation(), Near); });
	for (int32 I = 0; I < FMath::Min(S.Num(), 16); ++I) { Out = S[I]->Transform; Out.SetLocation(FSunsetPlace::Ground(GetWorld(), Out.GetLocation())); if (Free(Out)) return true; }
	if (S.Num()) { Out = S[0]->Transform; Out.SetLocation(FSunsetPlace::Ground(GetWorld(), Out.GetLocation())); if (USunsetTraffic* T = USunsetTraffic::Get(this)) T->ClearArea(Out.GetLocation(), 300.f); return true; }
	float D = 0; const int32 L = City->NearestLane(Near, D); if (L == INDEX_NONE) return false; FVector Dir; const FVector P = City->Lanes[L].At(D, &Dir); Out = FTransform(Dir.Rotation(), P); return true;
}

ASunsetVehicle* USunsetShops::FetchCar(FName Model, const FVector& Near)
{
	const USunsetProfile* P = USunsetProfile::Get(this); const FSunsetOwnedVehicle* O = P && P->Data ? P->Data->Vehicles.FindByPredicate([Model](const FSunsetOwnedVehicle& V) { return V.Model == Model; }) : nullptr; if (!O) return nullptr;
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); ASunsetVehicle* V = GetOwnedCar(Model); if (V && C && C->GetVehicle() == V) return V;
	FTransform T; if (V) V->Destroy(); if (!FreeSpot(Near, T)) return nullptr;
	V = ASunsetVehicle::Spawn(GetWorld(), Model, T, ESunsetVehicleMode::Parked, &O->Paint); if (!V) return nullptr;
	V->bPlayerOwned = V->bKeep = true; V->SetHealth01(FMath::Max(O->Health, 0.25f)); Owned.Add(Model, V); return V;
}

void USunsetShops::GiveCar(FName Model, const FLinearColor& Paint, ASunsetVehicle* Vehicle)
{
	USunsetProfile* P = USunsetProfile::Get(this); if (!P || !P->Data) return; FSunsetOwnedVehicle O; O.Model = Model; O.Paint = Paint; O.Health = Vehicle ? Vehicle->GetHealth01() : 1.f;
	if (ASunsetVehicle* Old = GetOwnedCar(Model); Old && Old != Vehicle) Old->Destroy(); P->Data->Vehicles.Remove(O); P->Data->Vehicles.Add(O); if (Vehicle) { Vehicle->bPlayerOwned = Vehicle->bKeep = true; Owned.Add(Model, Vehicle); }
	else Owned.Remove(Model);
}

void USunsetShops::StoreCars()
{
	USunsetProfile* P = USunsetProfile::Get(this); if (!P || !P->Data) return; TArray<FSunsetOwnedVehicle>& All = P->Data->Vehicles;
	for (FSunsetOwnedVehicle& O : All) if (const ASunsetVehicle* V = GetOwnedCar(O.Model)) { O.Paint = V->GetPaint(); O.Health = V->GetHealth01(); }
	// the car driven last goes to the end of the list
	if (const ASunsetVehicle* V = LastDriven.Get()) if (V->bPlayerOwned && GetOwnedCar(V->GetSpec().Id) == V) { const int32 I = All.IndexOfByPredicate([V](const FSunsetOwnedVehicle& O) { return O.Model == V->GetSpec().Id; }); if (I != INDEX_NONE && I != All.Num() - 1) { const FSunsetOwnedVehicle O = All[I]; All.RemoveAt(I); All.Add(O); } }
}

/** Puts on what the save says. */
void USunsetShops::Wear()
{
	ASunsetCharacter* C = ASunsetCharacter::Get(this); const USunsetProfile* P = USunsetProfile::Get(this); if (!C || !P || !P->Data) return;
	for (const FSunsetJson& J : Root.List(TEXT("accessories"))) if (P->IsUnlocked(Key(TEXT("wear_"), J.Name(TEXT("id"))))) C->SetOutfit(J.Name(TEXT("id")));
	const TArray<FSunsetJson> L = Root.List(TEXT("outfits")); if (!P->Data->Outfit.IsNone()) C->SetOutfit(P->Data->Outfit); else if (L.Num()) C->SetOutfit(L[0].Name(TEXT("id")));
}

// --- the counter

int32 USunsetShops::RepairPrice(const ASunsetVehicle& V) const { const int32 Worth = V.GetSpec().Price > 0 ? V.GetSpec().Price : SunsetPrices::StreetCar; const float Broken = 1.f - V.GetHealth01(); return Broken < 0.01f ? 0 : SunsetPrices::RepairBase + FMath::RoundToInt(Broken * Worth * SunsetPrices::RepairShare / 10.f) * 10; }

int32 USunsetShops::CarPrice(FName Model) const
{
	const FSunsetVehicleSpec* S = ASunsetVehicle::FindSpec(Model); const USunsetProfile* P = USunsetProfile::Get(this); const FSunsetJson D = Root.Obj(TEXT("shops")).Obj(TEXT("dealer")).Obj(TEXT("discount")); if (!S) return 0;
	return D && P && P->IsMissionDone(D.Name(TEXT("after"))) ? FMath::RoundToInt(S->Price * float(D.Num(TEXT("factor"), 1)) / 50.f) * 50 : S->Price;
}

bool USunsetShops::GetShop(FName Kind, FName PoiId, FSunsetShopView& Out) const
{
	const FSunsetJson S = Root.Obj(TEXT("shops")).Obj(*Kind.ToString()); const USunsetProfile* P = USunsetProfile::Get(this); if (!S || !P || !P->Data) return false;
	const USunsetCity* City = USunsetCity::Get(this); const FSunsetPoi* Poi = City ? City->FindPoi(PoiId) : nullptr; const int32 Money = P->GetMoney(); const USunsetMissions* M = USunsetMissions::Get(this); const bool bBusy = M && M->GetPhase() != ESunsetMissionPhase::Free;
	Out = FSunsetShopView(); Out.Kind = Kind; Out.PoiId = PoiId; Out.Title = Poi ? Poi->Name : S.Text(TEXT("title")); const TArray<FString> Hello = S.Strings(TEXT("greetings")); if (Hello.Num()) Out.Greeting = FText::FromString(Hello[int32(P->Data->CompletedMissions.Num() + P->Data->Money / 100) % Hello.Num()]);
	const auto Tab = [&](const TCHAR* Id, const FText& Name) { Out.Groups.Add({FName(Id), Name}); };
	const auto Price = [&](FSunsetShopItem& I) { if (I.State == ESunsetItemState::Available && I.Price > Money) { I.State = ESunsetItemState::TooExpensive; I.StateText = FText::Format(LOCTEXT("Missing", "{0} eksik"), SunsetMoney(I.Price - Money)); } };
	const auto Lock = [&](FSunsetShopItem& I, const FText& Why) { I.State = ESunsetItemState::Locked; I.StateText = Why; };

	if (Kind == TEXT("dealer"))
	{
		Tab(TEXT("cars"), LOCTEXT("Cars", "Araçlar")); TArray<const FSunsetVehicleSpec*> L; for (const auto& C : ASunsetVehicle::Catalog()) if (C.Value.Price > 0) L.Add(&C.Value); L.Sort([](const FSunsetVehicleSpec& A, const FSunsetVehicleSpec& B) { return A.Price < B.Price; });
		for (const FSunsetVehicleSpec* C : L)
		{
			const FSunsetJson J = S.Obj(TEXT("cars")).Obj(*C->Id.ToString()), R(C->Raw); FSunsetShopItem I; I.Id = I.Model = C->Id; I.Group = TEXT("cars"); I.Name = C->Name; I.Description = J.Text(TEXT("about")); I.Price = CarPrice(C->Id);
			I.Bars = { {LOCTEXT("Top", "Hız"), float(R.Num(TEXT("top_kmh")) / 300)}, {LOCTEXT("Power", "Hızlanma"), FMath::Clamp(float(R.Num(TEXT("power_kw")) / FMath::Max(1.0, R.Num(TEXT("mass"))) / 0.29), 0.f, 1.f)}, {LOCTEXT("Grip", "Yol tutuş"), FMath::Clamp(float((R.Num(TEXT("grip")) - 0.7) / 0.6), 0.f, 1.f)}, {LOCTEXT("Tough", "Sağlamlık"), FMath::Clamp(float(R.Num(TEXT("mass")) / 2200), 0.f, 1.f)} };
			if (P->Data->Vehicles.ContainsByPredicate([C](const FSunsetOwnedVehicle& V) { return V.Model == C->Id; })) { I.State = ESunsetItemState::Owned; I.StateText = LOCTEXT("InGarage", "Garajında"); }
			else if (J.Has(TEXT("after")) && !P->IsMissionDone(J.Name(TEXT("after")))) Lock(I, J.Text(TEXT("locked"))); Price(I); Out.Items.Add(I);
		}
		for (const FSunsetJson& J : Root.List(TEXT("paints"))) if (!J.Flag(TEXT("special"))) Out.Paints.Add({J.Name(TEXT("id")), J.Text(TEXT("name")), J.Color(TEXT("color"), FLinearColor::White)});
	}
	else if (Kind == TEXT("garage"))
	{
		const ASunsetVehicle* V = GetGarageCar(); Tab(TEXT("repair"), LOCTEXT("Repair", "Onarım")); Tab(TEXT("paint"), LOCTEXT("Paint", "Boya")); if (P->Data->Vehicles.Num()) Tab(TEXT("fetch"), LOCTEXT("Fetch", "Arabalarım")); const FText Bring = LOCTEXT("Bring", "Arabanı kapıya getir");
		FSunsetShopItem I; I.Id = TEXT("repair"); I.Group = TEXT("repair"); I.Model = V ? V->GetSpec().Id : FName(); I.Name = V ? FText::Format(LOCTEXT("RepairCar", "Onar: {0}"), V->GetSpec().Name) : LOCTEXT("RepairAny", "Arabanı onar"); I.Description = S.Text(TEXT("repair")); I.Price = V ? RepairPrice(*V) : 0;
		if (!V) Lock(I, Bring); else if (I.Price == 0) { I.State = ESunsetItemState::Equipped; I.StateText = LOCTEXT("Fine", "Sapasağlam"); } else I.StateText = FText::Format(LOCTEXT("State", "Durumu %{0}"), FMath::RoundToInt(V->GetHealth01() * 100)); Price(I); Out.Items.Add(I);
		for (const FSunsetJson& J : Root.List(TEXT("paints")))
		{
			I = FSunsetShopItem(); I.Id = Key(TEXT("paint_"), J.Name(TEXT("id"))); I.Group = TEXT("paint"); I.Name = J.Text(TEXT("name")); I.Swatch = J.Color(TEXT("color"), FLinearColor::White); I.Price = int32(J.Num(TEXT("price"), 350)); I.Description = J.Text(TEXT("about"));
			if (!V) Lock(I, Bring); else if (J.Has(TEXT("after")) && !P->IsMissionDone(J.Name(TEXT("after")))) Lock(I, J.Text(TEXT("locked"))); else if (V->GetPaint().Equals(I.Swatch, 0.01f)) { I.State = ESunsetItemState::Equipped; I.StateText = LOCTEXT("ThisPaint", "Şu anki renk"); } Price(I); Out.Items.Add(I);
		}
		for (const FSunsetOwnedVehicle& O : P->Data->Vehicles) if (const FSunsetVehicleSpec* C = ASunsetVehicle::FindSpec(O.Model))
		{
			const ASunsetVehicle* Here = GetOwnedCar(O.Model); const float H = Here ? Here->GetHealth01() : O.Health; I = FSunsetShopItem(); I.Id = Key(TEXT("fetch_"), O.Model); I.Group = TEXT("fetch"); I.Model = O.Model; I.Name = C->Name; I.Swatch = Here ? Here->GetPaint() : O.Paint; I.Price = H <= 0.01f ? SunsetPrices::Tow : 0;
			I.Description = H <= 0.01f ? LOCTEXT("TowAbout", "Hurdaya dönmüş. Çekici getirir, yürür hâle sokarız; gerisi onarım.") : LOCTEXT("FetchAbout", "Şehrin neresinde bıraktıysan bırak, kapıya gelir."); if (Here && Here == V) { I.State = ESunsetItemState::Equipped; I.StateText = LOCTEXT("IsHere", "Kapıda"); } Price(I); Out.Items.Add(I);
		}
	}
	else if (Kind == TEXT("clothes"))
	{
		Tab(TEXT("outfits"), LOCTEXT("Outfits", "Kıyafet")); if (Root.List(TEXT("accessories")).ContainsByPredicate(&HasMesh)) Tab(TEXT("accessories"), LOCTEXT("Accessories", "Aksesuar")); const FName Worn = P->Data->Outfit; bool bFirst = true;
		for (const TCHAR* G : { TEXT("outfits"), TEXT("accessories") }) for (const FSunsetJson& J : Root.List(G)) if (HasMesh(J))
		{
			FSunsetShopItem I; I.Id = J.Name(TEXT("id")); I.Group = G; I.Name = J.Text(TEXT("name")); I.Description = J.Text(TEXT("about")); I.Price = int32(J.Num(TEXT("price"))); const bool bOutfit = I.Group == TEXT("outfits"), bOwn = I.Price == 0 || P->IsUnlocked(Key(TEXT("own_"), I.Id)), bOn = bOutfit ? Worn == I.Id || (Worn.IsNone() && bFirst) : P->IsUnlocked(Key(TEXT("wear_"), I.Id)); bFirst = false;
			if (bOn) { I.State = ESunsetItemState::Equipped; I.StateText = LOCTEXT("Wearing", "Üzerinde"); } else if (bOwn) { I.State = ESunsetItemState::Owned; I.StateText = LOCTEXT("PutOn", "Giy"); } else if (J.Has(TEXT("after")) && !P->IsMissionDone(J.Name(TEXT("after")))) Lock(I, J.Text(TEXT("locked"))); Price(I); Out.Items.Add(I);
		}
	}
	else
	{
		Tab(*Kind.ToString(), S.Text(TEXT("tab")));
		for (const FSunsetJson& J : S.List(TEXT("items")))
		{
			if (J.Has(TEXT("only")) && !J.Strings(TEXT("only")).Contains(PoiId.ToString())) continue; FSunsetShopItem I; I.Id = J.Name(TEXT("id")); I.Group = Kind; I.Name = J.Text(TEXT("name")); I.Description = J.Text(TEXT("about")); I.Price = int32(J.Num(TEXT("price")));
			if (J.Has(TEXT("hours")) && bBusy) Lock(I, LOCTEXT("Busy", "Görev sırasında olmaz")); else if (J.Has(TEXT("after")) && !P->IsMissionDone(J.Name(TEXT("after")))) Lock(I, J.Text(TEXT("locked"))); else if (J.Num(TEXT("heal")) > 0) I.StateText = FText::Format(LOCTEXT("Heals", "+{0} sağlık"), int32(J.Num(TEXT("heal")))); Price(I); Out.Items.Add(I);
		}
	}
	return true;
}

FSunsetBuyResult USunsetShops::Buy(FName Kind, FName ItemId, FName Paint)
{
	FSunsetBuyResult R; USunsetProfile* P = USunsetProfile::Get(this); ASunsetCharacter* C = ASunsetCharacter::Get(this); USunsetEvents* E = USunsetEvents::Get(this); const USunsetCity* City = USunsetCity::Get(this); if (!P || !P->Data || !C || !City) return R;
	const FSunsetPoi* Poi = City->NearestPoi(Kind, C->GetActorLocation()); FSunsetShopView View; if (!GetShop(Kind, Poi ? Poi->Id : NAME_None, View)) return R;
	const FSunsetShopItem* I = View.Items.FindByPredicate([ItemId](const FSunsetShopItem& X) { return X.Id == ItemId; }); if (!I) return R;
	const bool bWear = Kind == TEXT("clothes") && (I->State == ESunsetItemState::Owned || (I->State == ESunsetItemState::Equipped && I->Group == TEXT("accessories")));
	if (I->State != ESunsetItemState::Available && !bWear) { R.Message = I->StateText; if (E) E->Sound(TEXT("ui_denied"), C->GetActorLocation(), 0.7f); return R; }
	const FVector Door = Poi ? Poi->Transform.GetLocation() : C->GetActorLocation(); const FString Id = ItemId.ToString(); const auto PaintOf = [&](FName N, FLinearColor& Out) { for (const FSunsetJson& J : Root.List(TEXT("paints"))) if (J.Name(TEXT("id")) == N) { Out = J.Color(TEXT("color"), FLinearColor::White); return true; } return false; };
	if (I->Price > 0 && !bWear && !P->Spend(I->Price)) { R.Message = LOCTEXT("NoMoney", "Paran yetmiyor"); return R; }
	R.bOk = true;

	if (Kind == TEXT("dealer"))
	{
		FLinearColor Color(0.8f, 0.8f, 0.8f); if (!PaintOf(Paint, Color) && View.Paints.Num()) Color = View.Paints[0].Color; GiveCar(ItemId, Color); FetchCar(ItemId, Door); P->AddStat(TEXT("cars_bought"), 1); R.Message = FText::Format(LOCTEXT("CarBought", "{0} artık senin. Kapının önünde."), I->Name);
	}
	else if (ItemId == TEXT("repair")) { if (ASunsetVehicle* V = GetGarageCar()) V->Repair(); R.Message = LOCTEXT("Repaired", "Yeni gibi oldu."); P->AddStat(TEXT("repairs"), 1); if (E) E->Sound(TEXT("garage_repair"), Door); }
	else if (Id.StartsWith(TEXT("paint_")))
	{
		FLinearColor Color; ASunsetVehicle* V = GetGarageCar(); if (V && PaintOf(FName(*Id.RightChop(6)), Color)) V->SetPaint(Color); R.Message = LOCTEXT("Painted", "Boya kurudu, yola hazır."); P->AddStat(TEXT("repaints"), 1); if (E) E->Sound(TEXT("garage_paint"), Door);
		if (USunsetWanted* W = USunsetWanted::Get(this); W && W->GetStars() > 0 && !W->IsSeen()) { W->Clear(); R.Message = LOCTEXT("PaintedClean", "Yeni renk. Polis eskisini arıyor."); }
	}
	else if (Id.StartsWith(TEXT("fetch_")))
	{
		const FName Model(*Id.RightChop(6)); if (FSunsetOwnedVehicle* O = P->Data->Vehicles.FindByPredicate([Model](const FSunsetOwnedVehicle& V) { return V.Model == Model; })) { if (const ASunsetVehicle* V = GetOwnedCar(Model)) { O->Health = V->GetHealth01(); O->Paint = V->GetPaint(); } O->Health = FMath::Max(O->Health, 0.45f); }
		if (ASunsetVehicle* V = FetchCar(Model, Door)) LastDriven = V; R.Message = FText::Format(LOCTEXT("Fetched", "{0} kapıda."), I->Name);
	}
	else if (Kind == TEXT("clothes"))
	{
		P->Unlock(Key(TEXT("own_"), ItemId)); R.Message = bWear ? LOCTEXT("Worn", "Yakıştı.") : FText::Format(LOCTEXT("ClothesBought", "{0} artık senin."), I->Name);
		if (I->Group == TEXT("outfits")) { P->Data->Outfit = ItemId; C->SetOutfit(ItemId); }
		else if (const FName W = Key(TEXT("wear_"), ItemId); P->IsUnlocked(W)) { P->Data->Unlocks.Remove(W); C->SetOutfit(FName(*(Id + TEXT("_off")))); Wear(); R.Message = LOCTEXT("TakenOff", "Çıkardın."); } else { P->Unlock(W); Wear(); }
	}
	else for (const FSunsetJson& J : Root.Obj(TEXT("shops")).Obj(*Kind.ToString()).List(TEXT("items"))) if (J.Name(TEXT("id")) == ItemId)
	{
		C->Heal(float(J.Num(TEXT("heal")))); R.Message = J.Has(TEXT("done")) ? J.Text(TEXT("done")) : FText::Format(LOCTEXT("Had", "{0}: afiyet olsun."), I->Name); if (J.Has(TEXT("stat"))) P->AddStat(J.Name(TEXT("stat")), 1);
		if (const float Hours = float(J.Num(TEXT("hours")))) { if (USunsetSky* Sky = USunsetSky::Get(this)) Sky->SetHour(Sky->GetHour() + Hours); if (APlayerController* PC = Cast<APlayerController>(C->GetController()); PC && PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(3.4f, 0.f, 3.8f, FLinearColor::Black); }
		if (USunsetMissions* M = USunsetMissions::Get(this)) M->Say(J.Lines(TEXT("lines")));
	}
	if (I->Price > 0 && !bWear) P->AddStat(TEXT("spent"), float(I->Price)); if (E) E->Sound(I->Price > 0 && !bWear ? TEXT("cash") : TEXT("ui_click"), C->GetActorLocation()); OnBought.Broadcast(Kind, ItemId); StoreCars(); if (!USunsetTestRunner::IsTestRun()) P->Save(); return R;
}

#undef LOCTEXT_NAMESPACE
