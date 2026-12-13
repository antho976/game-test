#pragma once

#include "CoreMinimal.h"

/** Pixels worked out in code, in display colour. Resource belongs to whoever puts them on screen. */
struct FGTImage
{
	int32 W = 0, H = 0;
	TArray<FColor> Pixels;
	void Size(int32 InW, int32 InH) { W = InW; H = InH; Pixels.SetNumZeroed(W * H); }
};

enum class EGTFace : uint8
{
	Chip,		// Droid Sans Mono: the army chip, always on its own character grid
	State,		// Federo: the voice of the city
	Data		// Barlow Condensed: numbers and the ticker
};

struct FGTVert { FVector2f At, UV; FLinearColor Color; };

/**
 * What the pictures are drawn with: soft-edged shapes and text on a page of fixed height, so a frame looks the same at any size.
 * The page sits in the middle; anything wider than it is reached with negative X. Nothing here knows about the engine's canvas.
 */
class FGTPen
{
public:
	virtual ~FGTPen() {}

	/** Fits a page of this size into the canvas. */
	void Page(float InW, float InH);
	float W = 0.f, H = 0.f;
	/** How far the canvas reaches past the page on the left and the top, in page units. */
	float Over = 0.f, Above = 0.f;
	float S = 1.f;

	void Fill(const FLinearColor& Color) { Rect(-Over, -Above, W + Over * 2.f, H + Above * 2.f, Color); }
	void Rect(float X, float Y, float InW, float InH, const FLinearColor& Color, bool bAdd = false);
	void Line(FVector2f A, FVector2f B, float Width, const FLinearColor& Color, bool bAdd = false);
	/** Light round a line, gone at Reach on either side. One strength per point. */
	void Soft(const TArray<FVector2f>& Points, const TArray<float>& Alpha, float Reach, const FLinearColor& Color);
	void Path(const TArray<FVector2f>& Points, float Width, const FLinearColor& Color, bool bClosed = false);
	/** Any convex shape. */
	void Shape(const TArray<FVector2f>& Points, const FLinearColor& Color);
	void Disc(FVector2f At, float Radius, const FLinearColor& Color);
	/** Angles in turns, clockwise from the top. */
	void Arc(FVector2f At, float Radius, float Width, const FLinearColor& Color, float From = 0.f, float To = 1.f);
	/** Light spilling out of a box: full inside, gone at Reach. */
	void Glow(float X, float Y, float InW, float InH, float Reach, const FLinearColor& Color);
	/** Fades from one colour at the top to another at the bottom. */
	void Shade(float X, float Y, float InW, float InH, const FLinearColor& Top, const FLinearColor& Bottom);
	void Picture(const FGTImage& Image, float X, float Y, float InW, float InH, const FLinearColor& Tint, float Turns = 0.f);
	/** Dark gaps between raster lines, whole pixels wide so they never crawl. */
	void Scan(float X, float Y, float InW, float InH, float Dark);
	/** Y is the baseline and Size the em, both in page units. Returns the width. Align 0 left, 0.5 centre, 1 right. */
	float Text(const FString& String, float X, float Y, float Size, EGTFace Face, const FLinearColor& Color, float Align = 0.f, float Track = 0.f);
	float Wide(const FString& String, float Size, EGTFace Face, float Track = 0.f);
	void Flush();

protected:
	FVector2f Canvas;	// in pixels
	virtual void DrawMesh(const TArray<FGTVert>& Verts, const TArray<int32>& Index, const FGTImage* Image, bool bAdd) = 0;
	/** At is the baseline in pixels. Track is added after every letter. */
	virtual void DrawString(const FString& String, FVector2f At, float Pixels, EGTFace Face, float Track, const FLinearColor& Color) = 0;
	virtual float Measure(const FString& String, float Pixels, EGTFace Face) = 0;

private:
	FVector2f Px(FVector2f P) const { return FVector2f((P.X + Over) * S, (P.Y + Above) * S); }
	void Begin(const FGTImage* Image, bool bAdd);
	int32 Vert(FVector2f Pixel, const FLinearColor& Color, FVector2f UV = FVector2f(0.5f, 0.5f));
	void Quad(int32 A, int32 B, int32 C, int32 D);
	TArray<FGTVert> Verts;
	TArray<int32> Index;
	const FGTImage* Bound = nullptr;
	bool bAdding = false;
};

/** One spoken line: how loud it is over its length. With no measured loudness, a believable one is made up. */
struct FGTVoice
{
	TArray<float> Envelope;		// evenly spaced, 0 to 1
	float Seconds = 0.f;
	float Delay = 0.f;			// when it starts, on the clock of the picture it belongs to
	/** Joins on a line measured as letters, a quiet to z loud, 30 a second. Gap is the silence before it, in seconds. */
	void Add(const char* Curve, float Length, float Gap = 0.f);
	float At(float Time) const;
	bool Speaking(float Time) const { return Time >= Delay && Time < Delay + Seconds; }
};

/** The engraved plates of the broadcast. Worked out once, on first use or by GTPlates() on a background thread. */
struct FGTPlates
{
	static constexpr int32 Mouths = 6;
	FGTImage Talk[Mouths];		// facing us, mouth shut to open
	FGTImage Blink;
	FGTImage Away;				// the same man from behind
	FGTImage Rosette;			// banknote lathe work
};
const FGTPlates& GTPlates();
bool GTPlatesReady();

namespace GTInk
{
	inline FLinearColor Hex(uint32 RGB, float A = 1.f) { FLinearColor C{ FColor(uint8(RGB >> 16), uint8(RGB >> 8), uint8(RGB)) }; C.A = A; return C; }
	inline FLinearColor Fade(FLinearColor C, float A) { C.A *= FMath::Clamp(A, 0.f, 1.f); return C; }
	/** The same number every time for the same place. */
	inline float Hash(int32 A, int32 B = 0) { uint32 N = uint32(A) * 374761393u + uint32(B) * 668265263u; N = (N ^ (N >> 13)) * 1274126177u; return float((N ^ (N >> 16)) & 0xffffff) / 16777216.f; }
	/** Also falls, when From is the larger. FMath::SmoothStep doesn't. */
	inline float Step(float From, float To, float X) { const float A = FMath::Clamp((X - From) / (To - From), 0.f, 1.f); return A * A * (3.f - 2.f * A); }
	/** Leaves fast, arrives slowly. */
	inline float Settle(float X) { X = 1.f - FMath::Clamp(X, 0.f, 1.f); return 1.f - X * X * X * X; }
}
