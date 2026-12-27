#pragma once
#include "UI/SunsetStyle.h"

class ASunsetHUD;
class USunsetCity;
struct FSunsetPoi;

namespace SunsetUI
{
struct FSunsetStreetLabel { const TCHAR* Name; float North, East, Angle; };

/** One sign on the map. Pos is a world position; Size in pixels at 1080p. */
struct FSunsetBlip
{
	FVector Pos = FVector::ZeroVector; FName Icon; FLinearColor Color = FLinearColor::White; FString Label; float Size = 15.f;
	bool bRound = true;			// inside a dark disc
	bool bClamp = false;		// stays at the edge of the minimap when far away
	bool bMinor = false;		// only on the big map
	FName Group;				// for the legend
};

	/** Fixed places of the town. */
	TArray<FSunsetBlip> PlaceBlips(const USunsetCity* City);
	/** Missions, targets, police, own cars, waypoint: everything that moves or changes. */
	TArray<FSunsetBlip> LiveBlips(const ASunsetHUD* HUD);
	/** Edge of the area the police search, closed; empty while they see the player or there are no stars. */
	TArray<FVector> SearchRing(const ASunsetHUD* HUD);
	FName PlaceIcon(FName Type, FName Id);
	FLinearColor PlaceColor(FName Type);
	/** "sunset" -> "Sunset Drive" */
	FString StreetName(FName Road);
	TConstArrayView<FSunsetStreetLabel> StreetLabels();
	inline FVector2f MapUV(const FVector2D& World) { return FVector2f(float((World.Y + MapHalf) / (2 * MapHalf)), float((MapHalf - World.X) / (2 * MapHalf))); }
	void DrawBlip(FSunsetDraw& D, const FSunsetBlip& B, float X, float Y, float Scale = 1.f, float Fade = 1.f);

/** A round or rectangular window onto the map: turns world positions into widget positions. */
struct FSunsetMapView
{
	FVector2D Center = FVector2D::ZeroVector;	// world cm in the middle of the window
	float PxPerM = 1.f, Heading = 0.f;			// degrees; the direction that is up
	float X = 0, Y = 0, Radius = 100.f;			// middle and radius in the widget
	FVector2f ToScreen(const FVector& P) const
	{
		const FVector2D D = (FVector2D(P) - Center) / 100.0; double S, C; FMath::SinCos(&S, &C, FMath::DegreesToRadians(double(Heading)));
		return FVector2f(X + float(D.X * -S + D.Y * C) * PxPerM, Y - float(D.X * C + D.Y * S) * PxPerM);
	}
	FVector2D ToWorld(const FVector2f& Q) const
	{
		const double R = (Q.X - X) / PxPerM * 100.0, U = (Y - Q.Y) / PxPerM * 100.0; double S, C; FMath::SinCos(&S, &C, FMath::DegreesToRadians(double(Heading)));
		return Center + FVector2D(U * C - R * S, U * S + R * C);
	}
	/** The picture inside the circle, with a soft edge. */
	void DrawRound(FSunsetDraw& D, float Opacity = 1.f) const;
	/** The picture in a rectangle; the sea goes on outside of it. Round: radius of the two upper corners. */
	void DrawRect(FSunsetDraw& D, float X0, float Y0, float W, float H, float Round = 0.f) const;
	/** The GPS line. Round: cut at the circle. */
	void DrawRoute(FSunsetDraw& D, const TArray<FVector>& Points, const FLinearColor& Color, float Thick, bool bRound) const;
};
}
