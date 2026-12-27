#pragma once
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

/** A JSON object that never crashes on a missing field. */
struct SUNSET_API FSunsetJson
{
	TSharedPtr<FJsonObject> O;
	FSunsetJson() {}
	FSunsetJson(const TSharedPtr<FJsonObject>& In) : O(In) {}
	static FSunsetJson File(const TCHAR* Name);			// Content/Data/<Name>
	explicit operator bool() const { return O.IsValid(); }
	bool Has(const TCHAR* K) const { return O && O->HasField(K); }
	double Num(const TCHAR* K, double Default = 0) const;
	bool Flag(const TCHAR* K, bool Default = false) const;
	FString Str(const TCHAR* K) const;
	FName Name(const TCHAR* K) const { return FName(*Str(K)); }
	FText Text(const TCHAR* K) const { return FText::FromString(Str(K)); }
	FSunsetJson Obj(const TCHAR* K) const;
	TArray<FSunsetJson> List(const TCHAR* K) const;
	TArray<FString> Strings(const TCHAR* K) const;		// one string also counts as a list
	FLinearColor Color(const TCHAR* K, const FLinearColor& Default) const;	// "#E8553A"
	TArray<struct FSunsetLine> Lines(const TCHAR* K) const;	// [["Lola", "Text"], ...]
};

/** One dialogue line. Seconds follow from the length of the text. */
struct FSunsetLine { FText Who, Text; float Seconds = 0.f; };

/** A spot on the ground, written in the data files as a short string:
 *   "garage"            the POI                      "park:garage:1"      the second nearest parking spot to it
 *   "road:garage:-20"   the lane beside it, 20 m back "x:sunset/luna"      the junction of two roads
 *   "-120,45,90"        metres and yaw
 *  Any of them may end with "@forward,right,turn" in metres and degrees. */
struct SUNSET_API FSunsetPlace
{
	FVector Pos = FVector::ZeroVector; float Yaw = 0.f; bool bOk = false;
	FTransform Transform() const { return FTransform(FRotator(0, Yaw, 0), Pos); }
	static FSunsetPlace Resolve(const UWorld* World, const FString& Spec);
	/** The same place, or the nearest free one when a wall, a plant or a bench stands there now. */
	FSunsetPlace Clear(const UWorld* World, bool bCar = false) const;
	/** Moves the point onto the ground under it. */
	static FVector Ground(const UWorld* World, const FVector& P);
};

/** Points of a drive through junctions, each written as "x:road/road" or any place. bLoop closes it. 3 m apart, corners rounded. */
SUNSET_API TArray<FVector> SunsetRoadPath(const UWorld* World, const TArray<FString>& Through, bool bLoop);
SUNSET_API FText SunsetMoney(int32 Amount);				// $1.250
SUNSET_API FText SunsetClock(float Seconds);				// 1:07
