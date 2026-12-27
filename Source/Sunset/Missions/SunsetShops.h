#pragma once
#include "CoreMinimal.h"
#include "Missions/SunsetMissionData.h"
#include "Subsystems/WorldSubsystem.h"
#include "SunsetShops.generated.h"

class ASunsetVehicle;

UENUM()
enum class ESunsetItemState : uint8
{
	Available,	// Buy works now
	TooExpensive,
	Owned,		// clothes: Buy puts it on; cars: already in the garage list
	Equipped,	// clothes being worn, the paint the car has now
	Locked		// StateText says what is missing
};

struct FSunsetShopItem
{
	FName Id;
	FName Group;					// tab: "cars", "repair", "paint", "fetch", "outfits", "accessories", "food", "club"
	FText Name, Description;		// Turkish
	FText StateText;				// Turkish, short: "Sahipsin", "$1.200 eksik", "Yarışı kazan"
	int32 Price = 0;
	ESunsetItemState State = ESunsetItemState::Available;
	FName Model;					// a car: the id in vehicles.json, for a turntable or its picture
	FLinearColor Swatch = FLinearColor::Transparent;	// a paint: its colour
	/** Small facts with bars 0..1 for cars: {"Hız", 0.8}. */
	TArray<TPair<FText, float>> Bars;
};

struct FSunsetPaint { FName Id; FText Name; FLinearColor Color = FLinearColor::White; };
struct FSunsetShopGroup { FName Id; FText Name; };

/** Everything a shop window shows. Ask again after each purchase. */
struct FSunsetShopView
{
	FName Kind, PoiId;				// "dealer", "garage", "clothes", "market", "food", "club", "fuel"
	FText Title;					// "Halcyon Motors"
	FText Greeting;					// what the person behind the counter says
	TArray<FSunsetShopGroup> Groups;
	TArray<FSunsetShopItem> Items;
	/** Not empty at the dealer: let the player pick one, and give its id to Buy. */
	TArray<FSunsetPaint> Paints;
};

struct FSunsetBuyResult { bool bOk = false; FText Message; };

DECLARE_MULTICAST_DELEGATE_TwoParams(FSunsetShopSignature, FName /*Kind*/, FName /*Item*/);

/**
 * Shops, the garage and the player's own cars. Data: Content/Data/shops.json. Owner: Missions folder.
 * The door of each shop calls ASunsetHUD::OpenShop(Kind, PoiId); the window then uses GetShop and Buy:
 *   FSunsetShopView View; if (USunsetShops::Get(this)->GetShop(Kind, PoiId, View)) ...
 *   const FSunsetBuyResult R = USunsetShops::Get(this)->Buy(View.Kind, Item.Id, PaintId);
 */
UCLASS()
class SUNSET_API USunsetShops : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static USunsetShops* Get(const UObject* WorldContext);
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USunsetShops, STATGROUP_Tickables); }

	bool GetShop(FName Kind, FName PoiId, FSunsetShopView& Out) const;
	/** Pays and does it: cars appear at the shop, food heals, clothes are put on. Paint is only read for cars. */
	FSunsetBuyResult Buy(FName Kind, FName Item, FName Paint = NAME_None);

	/** The car the garage works on: the last one the player drove, if it stands near the garage. */
	ASunsetVehicle* GetGarageCar() const;
	/** The player's car of that model in the world, or null while it is in the garage. */
	ASunsetVehicle* GetOwnedCar(FName Model) const;
	/** Puts an owned car on the nearest free parking spot. */
	ASunsetVehicle* FetchCar(FName Model, const FVector& Near);
	/** A car becomes the player's (bought, or a mission's reward). Vehicle: an existing car to keep, may be null. */
	void GiveCar(FName Model, const FLinearColor& Paint, ASunsetVehicle* Vehicle = nullptr);
	/** Copies paint and damage of the player's cars in the world into the profile. Call before saving. */
	void StoreCars();

	FSunsetShopSignature OnBought;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

private:
	void OpenDoors();
	void Wear();
	int32 RepairPrice(const ASunsetVehicle& V) const;
	int32 CarPrice(FName Model) const;
	bool FreeSpot(const FVector& Near, FTransform& Out) const;
	FSunsetJson Root;
	TMap<FName, TWeakObjectPtr<ASunsetVehicle>> Owned;		// the player's cars that stand in the world
	TWeakObjectPtr<ASunsetVehicle> LastDriven;
	TWeakObjectPtr<class USunsetSave> SeenSave;
	bool bDoors = false; float StoreIn = 1.f;
};
