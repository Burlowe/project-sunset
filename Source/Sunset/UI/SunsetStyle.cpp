#include "UI/SunsetStyle.h"
#include "Sunset.h"
#include "Brushes/SlateColorBrush.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontCache.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Rendering/RenderingCommon.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"

namespace SunsetUI
{
	FSlateFontInfo Font(EFace Face, float Size, int32 Spacing)
	{
		static const TCHAR* Files[] = { TEXT("Light"), TEXT("Regular"), TEXT("Medium"), TEXT("Bold"), TEXT("Black"), TEXT("BoldCondensed") };
		static TSharedPtr<const FCompositeFont> Fonts[UE_ARRAY_COUNT(Files)];
		TSharedPtr<const FCompositeFont>& F = Fonts[int32(Face)];
		if (!F) F = MakeShared<FStandaloneCompositeFont>(NAME_None, FPaths::EngineContentDir() / FString::Printf(TEXT("Slate/Fonts/Roboto-%s.ttf"), Files[int32(Face)]), EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		FSlateFontInfo Info(F, Size * 0.75f); Info.LetterSpacing = Spacing; return Info;		// Slate counts in points of 96 dpi
	}

	/** Plain text drawing knows no letter spacing; shaped text does. */
	static FShapedGlyphSequenceRef Shape(const FString& Text, const FSlateFontInfo& F, float Scale)
	{
		return FSlateApplication::Get().GetRenderer()->GetFontCache()->ShapeUnidirectionalText(Text, F, Scale, TextBiDi::ETextDirection::LeftToRight, ETextShapingMethod::KerningOnly);
	}

	FVector2f Measure(const FString& Text, const FSlateFontInfo& F)
	{
		if (F.LetterSpacing != 0 && !Text.IsEmpty()) { const FShapedGlyphSequenceRef S = Shape(Text, F, 1.f); return FVector2f(S->GetMeasuredWidth(), S->GetMaxTextHeight()); }
		return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, F));
	}

	TArray<FString> Wrap(const FString& Text, const FSlateFontInfo& F, float Width)
	{
		TArray<FString> Out, Paras; Text.ParseIntoArrayLines(Paras, false);
		for (const FString& Para : Paras)
		{
			TArray<FString> Pieces; Para.ParseIntoArray(Pieces, TEXT(" ")); FString Row;
			for (const FString& Word : Pieces)
			{
				const FString Try = Row.IsEmpty() ? Word : Row + TEXT(" ") + Word;
				if (!Row.IsEmpty() && Measure(Try, F).X > Width) { Out.Add(Row); Row = Word; } else Row = Try;
			}
			Out.Add(Row);
		}
		return Out;
	}

	FString Upper(const FString& Text)
	{
		FString R = Text;
		for (TCHAR& C : R) { if (C == TEXT('i')) C = TEXT('İ'); else if (C == TEXT('ı')) C = TEXT('I'); else if (C == TEXT('ş')) C = TEXT('Ş'); else if (C == TEXT('ğ')) C = TEXT('Ğ'); else C = FChar::ToUpper(C); }
		return R;
	}

	FString Money(int64 Amount, bool bSign)
	{
		FString D = FString::Printf(TEXT("%lld"), FMath::Abs(Amount)); for (int32 I = D.Len() - 3; I > 0; I -= 3) D.InsertAt(I, TEXT('.'));
		return (bSign ? Amount < 0 ? TEXT("−$") : TEXT("+$") : TEXT("$")) + D;
	}
	FString Clock(float Hour) { const int32 M = int32(Hour * 60.f) % 1440; return FString::Printf(TEXT("%02d:%02d"), M / 60, M % 60); }
	FString Timer(float Seconds) { const int32 S = FMath::Max(0, FMath::CeilToInt(Seconds)); return FString::Printf(TEXT("%d:%02d"), S / 60, S % 60); }
	FString Metres(float Cm) { const float M = Cm / 100.f; return M < 1000.f ? FString::Printf(TEXT("%d m"), M < 100.f ? FMath::RoundToInt(M) : FMath::RoundToInt(M / 10.f) * 10) : FString::Printf(TEXT("%.1f km"), M / 1000.f).Replace(TEXT("."), TEXT(",")); }

	const FSlateBrush* Picture(FName Name)
	{
		struct FEntry { TStrongObjectPtr<UTexture2D> Texture; FSlateBrush Brush; };
		static TMap<FName, TSharedPtr<FEntry>>& Map = *new TMap<FName, TSharedPtr<FEntry>>();	// lives as long as the process: brushes may still be drawn while a level goes away
		TSharedPtr<FEntry>* Found = Map.Find(Name);
		if (!Found)
		{
			TSharedPtr<FEntry> E = MakeShared<FEntry>(); const FString Path = FString::Printf(TEXT("/Game/Sunset/UI/T_UI_%s.T_UI_%s"), *Name.ToString(), *Name.ToString());
			E->Texture.Reset(LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet));
			if (UTexture2D* T = E->Texture.Get()) { E->Brush.SetResourceObject(T); E->Brush.ImageSize = FVector2f(T->GetSurfaceWidth(), T->GetSurfaceHeight()); E->Brush.DrawAs = ESlateBrushDrawType::Image; }
			else UE_LOG(LogSunset, Warning, TEXT("UI picture missing: %s"), *Path);
			Found = &Map.Add(Name, E);
		}
		return (*Found)->Texture.IsValid() ? &(*Found)->Brush : nullptr;
	}

	const FSlateBrush* Solid() { static const FSlateColorBrush* B = new FSlateColorBrush(FLinearColor::White); return B; }

static FPaintGeometry At(const FGeometry& G, float X, float Y, float W, float H) { return G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))); }

void FSunsetDraw::Box(float X, float Y, float W, float H, const FLinearColor& Color, float Radius, const FLinearColor& Edge, float EdgeWidth)
{
	const FLinearColor C = Alpha(Color, Opacity), E = Alpha(Edge, Opacity); if ((C.A <= 0.002f && E.A <= 0.002f) || W <= 0 || H <= 0) return;
	if (Radius <= 0.f && E.A <= 0.002f) { FSlateDrawElement::MakeBox(Out, ++Layer, At(Geo, X, Y, W, H), Solid(), ESlateDrawEffect::None, C); return; }
	FSlateBrush B; B.DrawAs = ESlateBrushDrawType::RoundedBox; B.ImageType = ESlateBrushImageType::NoImage; B.TintColor = FLinearColor::White;
	B.OutlineSettings = FSlateBrushOutlineSettings(FVector4(Radius, Radius, Radius, Radius), E, E.A > 0.002f ? EdgeWidth : 0.f); B.OutlineSettings.RoundingType = ESlateBrushRoundingType::FixedRadius;
	FSlateDrawElement::MakeBox(Out, ++Layer, At(Geo, X, Y, W, H), &B, ESlateDrawEffect::None, C);
}

void FSunsetDraw::Fade(float X, float Y, float W, float H, const FLinearColor& A, const FLinearColor& B, bool bDown, float Radius)
{
	const FLinearColor CA = Alpha(A, Opacity), CB = Alpha(B, Opacity); if ((CA.A <= 0.002f && CB.A <= 0.002f) || W <= 0 || H <= 0) return;
	if (Radius > 0.f)
	{
		TArray<FSlateGradientStop> S; S.Emplace(FVector2f::ZeroVector, CA); S.Emplace(FVector2f(W, H), CB);
		FSlateDrawElement::MakeGradient(Out, ++Layer, At(Geo, X, Y, W, H), MoveTemp(S), bDown ? Orient_Horizontal : Orient_Vertical, ESlateDrawEffect::None, FVector4f(Radius, Radius, Radius, Radius)); return;
	}
	TArray<FSlateVertex> V; V.Reserve(4);
	V.Add(Vertex({ X, Y }, { 0, 0 }, CA)); V.Add(Vertex({ X + W, Y }, { 1, 0 }, bDown ? CA : CB)); V.Add(Vertex({ X + W, Y + H }, { 1, 1 }, CB)); V.Add(Vertex({ X, Y + H }, { 0, 1 }, bDown ? CB : CA));
	Mesh(nullptr, V, { 0, 1, 2, 0, 2, 3 });
}

void FSunsetDraw::Blur(float X, float Y, float W, float H, float Strength)
{
	if (Strength * Opacity < 0.3f || W < 2 || H < 2) return;
	// the corner radius must be given: its default value (0, 0, 0, 1) counts as round and hides the blur. The same numbers as SBackgroundBlur: a wide blur works on a smaller copy of the picture
	const float S = FMath::Max(0.5f, Strength * Opacity * Geo.Scale); int32 Kernel = FMath::RoundToInt(S * 3.f), Down = 1; if (Kernel > 9) { Down = Kernel >= 64 ? Kernel >= 96 ? 4 : 3 : 2; Kernel /= Down; } Kernel = FMath::Clamp(Kernel | 1, 3, 255);
	const FSlateRect R = Geo.MakeChild(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))).GetRenderBoundingRect(); const FVector2f Size(R.GetSize()); if (Size.X < 4 || Size.Y < 4) return; const FPaintGeometry P(R.GetTopLeft(), R.GetSize(), Geo.Scale);
	Out.PushClip(FSlateClippingZone(R)); FSlateDrawElement::MakePostProcessBlur(Out, ++Layer, P, FVector4f(Kernel, S / Down, FMath::DivideAndRoundUp(FMath::RoundToInt(Size.X), Down), FMath::DivideAndRoundUp(FMath::RoundToInt(Size.Y), Down)), Down > 1 ? Down : 0, FVector4f::Zero()); Out.PopClip();
}

void FSunsetDraw::GlassBox(float X, float Y, float W, float H, float Radius, float Tint, bool bBlur)
{
	// the engine's blur with round corners depends on the alpha of the game picture and stays invisible; a square one that fits inside the round box does not
	if (const float In = Radius * 0.29f; bBlur) Blur(X + In, Y + In, W - 2 * In, H - 2 * In, 14.f);
	Box(X, Y, W, H, Alpha(Glass, Tint), Radius, Hair, 1.f);
}

void FSunsetDraw::Image(FName Name, float X, float Y, float W, float H, const FLinearColor& Color, float Angle)
{
	const FLinearColor C = Alpha(Color, Opacity); if (C.A <= 0.002f || W <= 0 || H <= 0) return;
	const FSlateBrush* B = Picture(Name);
	if (!B) { if (W < 100.f) Box(X + W * 0.2f, Y + H * 0.2f, W * 0.6f, H * 0.6f, Color, W * 0.15f); return; }
	if (Angle == 0.f) FSlateDrawElement::MakeBox(Out, ++Layer, At(Geo, X, Y, W, H), B, ESlateDrawEffect::None, C);
	else FSlateDrawElement::MakeRotatedBox(Out, ++Layer, At(Geo, X, Y, W, H), B, ESlateDrawEffect::None, FMath::DegreesToRadians(Angle), TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, C);
}

void FSunsetDraw::Icon(FName Name, float CX, float CY, float Size, const FLinearColor& Color, float Angle, bool bShadow)
{
	if (bShadow) Image(Name, CX - Size / 2, CY - Size / 2 + 1.5f, Size, Size, FLinearColor(0, 0, 0, 0.45f * Color.A), Angle);
	Image(Name, CX - Size / 2, CY - Size / 2, Size, Size, Color, Angle);
}

float FSunsetDraw::Text(const FString& S, float X, float Y, const FSlateFontInfo& Face, const FLinearColor& Color, float Align, float Shadow, float Angle)
{
	const FVector2f Size = Measure(S, Face); const FLinearColor C = Alpha(Color, Opacity); if (C.A <= 0.004f || S.IsEmpty()) return Size.X;
	X -= Size.X * Align; Y -= Size.Y * 0.5f;
	FShapedGlyphSequencePtr Shaped; if (Face.LetterSpacing != 0) Shaped = Shape(S, Face, Geo.Scale);
	auto Draw = [&](float DX, float DY, const FLinearColor& Tint)
	{
		FPaintGeometry P = At(Geo, FMath::RoundToFloat((X + DX) * Geo.Scale) / Geo.Scale, FMath::RoundToFloat((Y + DY) * Geo.Scale) / Geo.Scale, Size.X + 4, Size.Y);
		if (Angle != 0.f) P = Geo.ToPaintGeometry(Size, FSlateLayoutTransform(FVector2f(X + DX, Y + DY)), FSlateRenderTransform(FQuat2f(FMath::DegreesToRadians(Angle))), FVector2f(0.5f, 0.5f));
		if (Shaped) FSlateDrawElement::MakeShapedText(Out, ++Layer, P, Shaped.ToSharedRef(), ESlateDrawEffect::None, Tint, FLinearColor::Transparent); else FSlateDrawElement::MakeText(Out, ++Layer, P, S, Face, ESlateDrawEffect::None, Tint);
	};
	if (Shadow > 0.f) { Draw(0, 1.f, FLinearColor(0, 0, 0.01f, C.A * 0.55f * Shadow)); Draw(0, 2.5f, FLinearColor(0, 0, 0.01f, C.A * 0.35f * Shadow)); }
	Draw(0, 0, C); return Size.X;
}

FSlateVertex FSunsetDraw::Vertex(const FVector2f& P, const FVector2f& UV, const FLinearColor& Color) const
{
	return FSlateVertex::Make<ESlateVertexRounding::Disabled>(Geo.GetAccumulatedRenderTransform(), P, UV, FVector2f(1, 1), Color.ToFColor(true));
}

void FSunsetDraw::Mesh(const FSlateBrush* Brush, TArray<FSlateVertex>& Verts, const TArray<uint32>& Index)
{
	const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(Brush ? *Brush : *Solid());
	FSlateDrawElement::MakeCustomVerts(Out, ++Layer, Handle, Verts, Index, nullptr, 0, 0);
}

void FSunsetDraw::Arc(float CX, float CY, float Radius, float Thick, float From, float To, const FLinearColor& A, const FLinearColor& B, bool bRound)
{
	const FLinearColor CA = Alpha(A, Opacity), CB = Alpha(B, Opacity); if ((CA.A <= 0.002f && CB.A <= 0.002f) || FMath::Abs(To - From) < 0.05f) return;
	const float F = 0.75f / FMath::Max(0.1f, Geo.Scale); const float R[4] = { Radius - Thick / 2 - F, Radius - Thick / 2 + F, Radius + Thick / 2 - F, Radius + Thick / 2 + F };
	const int32 N = FMath::Clamp(FMath::CeilToInt(FMath::Abs(To - From) / 360.f * FMath::Max(24.f, Radius * Geo.Scale * 0.9f)), 2, 180);
	TArray<FSlateVertex> V; V.Reserve((N + 1) * 4); TArray<uint32> I; I.Reserve(N * 18);
	for (int32 S = 0; S <= N; ++S)
	{
		const float T = float(S) / N; float Sin, Cos; FMath::SinCos(&Sin, &Cos, FMath::DegreesToRadians(FMath::Lerp(From, To, T))); const FLinearColor C = FMath::Lerp(CA, CB, T), Clear = Alpha(C, 0.f);
		for (int32 K = 0; K < 4; ++K) V.Add(Vertex({ CX + Sin * R[K], CY - Cos * R[K] }, { 0.5f, 0.5f }, K == 0 || K == 3 ? Clear : C));
		if (S < N) for (uint32 K = 0; K < 3; ++K) { const uint32 P = S * 4 + K; I.Append({ P, P + 1, P + 5, P, P + 5, P + 4 }); }
	}
	Mesh(nullptr, V, I);
	if (bRound && Thick > 2.5f) for (const TPair<float, FLinearColor>& E : { TPair<float, FLinearColor>(From, A), TPair<float, FLinearColor>(To, B) })
	{
		// half discs at the ends, so a transparent colour does not show the overlap
		float Sin, Cos; FMath::SinCos(&Sin, &Cos, FMath::DegreesToRadians(E.Key)); const FVector2f M(CX + Sin * Radius, CY - Cos * Radius), Side(Sin, -Cos); const FVector2f Fwd = FVector2f(Cos, Sin) * ((E.Key == From) == (To > From) ? -1.f : 1.f);
		TArray<FSlateVertex> H; TArray<uint32> J; const FLinearColor C = Alpha(E.Value, Opacity); H.Add(Vertex(M, { 0.5f, 0.5f }, C));
		for (int32 K = 0; K <= 10; ++K) { float S2, C2; FMath::SinCos(&S2, &C2, PI * K / 10.f); const FVector2f D = Side * C2 + Fwd * S2; H.Add(Vertex(M + D * (Thick / 2 - F), { 0.5f, 0.5f }, C)); H.Add(Vertex(M + D * (Thick / 2 + F), { 0.5f, 0.5f }, Alpha(C, 0.f))); }
		for (uint32 K = 0; K < 10; ++K) { const uint32 P = 1 + K * 2; J.Append({ 0, P, P + 2, P, P + 1, P + 3, P, P + 3, P + 2 }); }
		Mesh(nullptr, H, J);
	}
}

void FSunsetDraw::Disc(float CX, float CY, float Radius, const FLinearColor& Color) { Box(CX - Radius, CY - Radius, Radius * 2, Radius * 2, Color, Radius); }

void FSunsetDraw::Lines(const TArray<FVector2f>& Points, const FLinearColor& Color, float Thick)
{
	const FLinearColor C = Alpha(Color, Opacity); if (C.A <= 0.002f || Points.Num() < 2) return;
	FSlateDrawElement::MakeLines(Out, ++Layer, Geo.ToPaintGeometry(), Points, ESlateDrawEffect::None, C, true, Thick * Geo.Scale);
}

void FSunsetDraw::Quad(const FVector2f (&P)[4], const FLinearColor& Color)
{
	const FLinearColor C = Alpha(Color, Opacity); if (C.A <= 0.002f) return; TArray<FSlateVertex> V; for (const FVector2f& Q : P) V.Add(Vertex(Q, { 0.5f, 0.5f }, C)); Mesh(nullptr, V, { 0, 1, 2, 0, 2, 3 });
}

float FSunsetDraw::KeyWidth(const FString& Name, float Height)
{
	return Name.StartsWith(TEXT("#")) ? Height : FMath::Max(Height, Measure(Name, Font(EFace::Bold, Height * 0.52f)).X + Height * 0.62f);
}

float FSunsetDraw::Key(const FString& Name, float X, float CY, float Height, bool bLight)
{
	const float W = KeyWidth(Name, Height), Y = CY - Height / 2; const FLinearColor Ink = bLight ? Night : Cream;
	Box(X, Y + Height * 0.09f, W, Height, bLight ? Hex(0xB99C8C) : Hex(0x05081A, 0.7f), Height * 0.24f);
	if (bLight) Box(X, Y, W, Height, Cream, Height * 0.24f); else Box(X, Y, W, Height, Hex(0x2A3563), Height * 0.24f, Hex(0xFFE9D2, 0.28f), 1.f);
	if (Name.StartsWith(TEXT("#")))
	{
		FString Pic = Name.Mid(1), Turn; float Angle = 0.f; if (Pic.Split(TEXT(":"), &Pic, &Turn)) Angle = FCString::Atof(*Turn);
		Icon(FName(*Pic), X + W / 2, CY, Height * 0.6f, Ink, Angle);
	}
	else Text(Name, X + W / 2, CY, Font(EFace::Bold, Height * 0.52f), Ink, 0.5f);
	return W;
}
}
