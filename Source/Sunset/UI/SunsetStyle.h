#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Layout/Geometry.h"
#include "Rendering/DrawElements.h"

struct FSlateBrush;
struct FSlateVertex;

/** Everything of the interface that is not an actor lives in this namespace, so its short names stay out of other teams' files.
    The look: Santa Vela at sunset. Night blue glass, coral and gold light, thin lines. All sizes are in pixels of a 1080p screen. */
namespace SunsetUI
{
	// ---- colours (sRGB hex)
	inline FLinearColor Hex(uint32 RGB, float A = 1.f) { FLinearColor C = FLinearColor::FromSRGBColor(FColor(RGB >> 16 & 255, RGB >> 8 & 255, RGB & 255)); C.A = A; return C; }
	const FLinearColor Night = Hex(0x080D20), Glass = Hex(0x0D1530), Panel = Hex(0x1A2347), Hair = Hex(0xFFE9D2, 0.14f);
	const FLinearColor Coral = Hex(0xFF6B4A), Gold = Hex(0xFFC670), Cream = Hex(0xFFF5E9), Soft = Hex(0xD8CCD0), Dim = Hex(0x9C98B4), Off = Hex(0x7D799B);
	const FLinearColor Mint = Hex(0x7FE3B4), Red = Hex(0xFF4358), Blue = Hex(0x5CA8FF);
	inline FLinearColor Alpha(FLinearColor C, float A) { C.A *= A; return C; }

	// ---- type scale
	constexpr float Tiny = 16.f, Small = 18.f, Body = 21.f, Large = 26.f, Head = 34.f, TitlePx = 54.f, Display = 76.f;
	constexpr float Margin = 52.f;				// free space at the edges of the screen
	constexpr float PageLeft = 118.f, PageTop = 92.f, PageBottom = 128.f;	// where the menu pages begin and end
	constexpr float PanelRadius = 14.f, ItemRadius = 8.f;

	// ---- motion: how fast things follow, 1/s
	constexpr float Quick = 16.f, Easy = 9.f, Slow = 4.f;
	inline float Ease(float T) { T = FMath::Clamp(T, 0.f, 1.f); return 1.f - FMath::Pow(1.f - T, 3.f); }
	/** 0 at the ends, 1 in between: rises in In seconds, falls in Out seconds before the end. */
	inline float Envelope(float T, float Length, float In, float Out) { return FMath::Min(Ease(T / In), Ease((Length - T) / Out)); }

	// ---- map picture: half side of the square world, must equal HALF in Tools/ui/draw_map.py
	constexpr float MapHalf = 440.f * 100.f;
	const FLinearColor Sea = Hex(0x0B1330);

	enum class EFace : uint8 { Thin, Text, Medium, Bold, Heavy, Caps };	// Caps: bold condensed, for short labels and numbers
	/** Size in 1080p pixels (em height). Spacing in 1/1000 em. */
	FSlateFontInfo Font(EFace Face, float Size, int32 Spacing = 0);
	FVector2f Measure(const FString& Text, const FSlateFontInfo& Face);
	TArray<FString> Wrap(const FString& Text, const FSlateFontInfo& Face, float Width);
	/** Capitals by Turkish rules (i -> İ). Only for Turkish words, not for foreign names. */
	FString Upper(const FString& Text);
	/** "$12.450" */
	FString Money(int64 Amount, bool bSign = false);
	FString Clock(float Hour);
	FString Timer(float Seconds);
	FString Metres(float Cm);

	/** A picture /Game/Sunset/UI/T_UI_<Name>. Null if the asset is not there (logged once). */
	const FSlateBrush* Picture(FName Name);
	const FSlateBrush* Solid();

/** Draws simple shapes in the local space of a widget. Every call goes on top of the one before. */
struct FSunsetDraw
{
	FSunsetDraw(const FGeometry& InGeo, FSlateWindowElementList& InOut, int32 InLayer, float InAlpha = 1.f) : Geo(InGeo), Out(InOut), Layer(InLayer), Opacity(InAlpha) {}

	void Box(float X, float Y, float W, float H, const FLinearColor& Color, float Radius = 0.f, const FLinearColor& Edge = FLinearColor::Transparent, float EdgeWidth = 1.f);
	/** Colour A to colour B, left to right or top to bottom. */
	void Fade(float X, float Y, float W, float H, const FLinearColor& A, const FLinearColor& B, bool bDown = false, float Radius = 0.f);
	void Blur(float X, float Y, float W, float H, float Strength);
	/** Dark glass: blurred background, night blue tint, thin light edge. */
	void GlassBox(float X, float Y, float W, float H, float Radius = SunsetUI::PanelRadius, float Tint = 0.66f, bool bBlur = true);
	void Image(FName Name, float X, float Y, float W, float H, const FLinearColor& Color, float Angle = 0.f);
	void Icon(FName Name, float CX, float CY, float Size, const FLinearColor& Color, float Angle = 0.f, bool bShadow = false);
	/** X is the left end, the middle (Align 0.5) or the right end (Align 1). Y is the middle of the line. Returns the width. */
	float Text(const FString& S, float X, float Y, const FSlateFontInfo& Face, const FLinearColor& Color, float Align = 0.f, float Shadow = 0.f, float Angle = 0.f);
	/** Degrees, 0 is up, clockwise. Colour runs from A to B; soft edges, round ends. */
	void Arc(float CX, float CY, float Radius, float Thick, float From, float To, const FLinearColor& A, const FLinearColor& B, bool bRound = true);
	void Disc(float CX, float CY, float Radius, const FLinearColor& Color);
	void Lines(const TArray<FVector2f>& Points, const FLinearColor& Color, float Thick);
	void Quad(const FVector2f (&P)[4], const FLinearColor& Color);
	/** A key cap with a letter, or with an icon if the text starts with '#' ("#chevron:90" turns it). Returns the width. */
	float Key(const FString& Name, float X, float CY, float Height, bool bLight = true);
	static float KeyWidth(const FString& Name, float Height);
	void Mesh(const FSlateBrush* Brush, TArray<FSlateVertex>& Verts, const TArray<uint32>& Index);
	FSlateVertex Vertex(const FVector2f& P, const FVector2f& UV, const FLinearColor& Color) const;

	const FGeometry& Geo; FSlateWindowElementList& Out; int32 Layer; float Opacity;
};
}
