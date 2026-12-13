#include "GTScreensPen.h"

void FGTPen::Page(float InW, float InH)
{
	W = InW; H = InH;
	S = FMath::Min(Canvas.X / W, Canvas.Y / H);
	Over = (Canvas.X / S - W) * 0.5f;
	Above = (Canvas.Y / S - H) * 0.5f;
}

void FGTPen::Begin(const FGTImage* Image, bool bAdd)
{
	if (Image != Bound || bAdd != bAdding || Verts.Num() > 24000) Flush();
	Bound = Image;
	bAdding = bAdd;
}

void FGTPen::Flush()
{
	if (Index.Num()) DrawMesh(Verts, Index, Bound, bAdding);
	Verts.Reset();
	Index.Reset();
}

int32 FGTPen::Vert(FVector2f Pixel, const FLinearColor& Color, FVector2f UV)
{
	FGTVert V;
	V.At = Pixel; V.UV = UV; V.Color = Color;
	return Verts.Add(V);
}

void FGTPen::Quad(int32 A, int32 B, int32 C, int32 D) { for (const int32 i : { A, B, C, A, C, D }) Index.Add(i); }

void FGTPen::Rect(float X, float Y, float InW, float InH, const FLinearColor& Color, bool bAdd)
{
	Begin(nullptr, bAdd);
	const FVector2f A = Px(FVector2f(X, Y)), B = Px(FVector2f(X + InW, Y + InH));
	const int32 V = Vert(A, Color);
	Vert(FVector2f(B.X, A.Y), Color); Vert(B, Color); Vert(FVector2f(A.X, B.Y), Color);
	Quad(V, V + 1, V + 2, V + 3);
}

void FGTPen::Shade(float X, float Y, float InW, float InH, const FLinearColor& Top, const FLinearColor& Bottom)
{
	Begin(nullptr, false);
	const FVector2f A = Px(FVector2f(X, Y)), B = Px(FVector2f(X + InW, Y + InH));
	const int32 V = Vert(A, Top);
	Vert(FVector2f(B.X, A.Y), Top); Vert(B, Bottom); Vert(FVector2f(A.X, B.Y), Bottom);
	Quad(V, V + 1, V + 2, V + 3);
}

void FGTPen::Line(FVector2f A, FVector2f B, float Width, const FLinearColor& Color, bool bAdd)
{
	Begin(nullptr, bAdd);
	// Four rows of points: the outer two are clear, which softens the edge by one pixel. Thinner than a pixel means fainter.
	const FVector2f P = Px(A), Q = Px(B), D = (Q - P).GetSafeNormal(), N(-D.Y, D.X);
	const float Wide = Width * S, Core = FMath::Max(0.f, Wide - 1.f) * 0.5f, Rim = Core + 1.f;
	FLinearColor Full = Color, Clear = Color;
	Full.A *= FMath::Min(1.f, Wide);
	Clear.A = 0.f;
	const int32 V = Verts.Num();
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector2f At = i ? Q : P;
		Vert(At - N * Rim, Clear); Vert(At - N * Core, Full); Vert(At + N * Core, Full); Vert(At + N * Rim, Clear);
	}
	Quad(V, V + 1, V + 5, V + 4); Quad(V + 1, V + 2, V + 6, V + 5); Quad(V + 2, V + 3, V + 7, V + 6);
}

void FGTPen::Soft(const TArray<FVector2f>& Points, const TArray<float>& Alpha, float Reach, const FLinearColor& Color)
{
	const int32 N = Points.Num();
	if (N < 2) return;
	Begin(nullptr, true);
	// One band for the whole line, so the light has no seams where it bends. It falls off steeply and then slowly.
	static const float Across[] = { -1.f, -0.62f, -0.34f, -0.14f, 0.f, 0.14f, 0.34f, 0.62f, 1.f }, Strong[] = { 0.f, 0.09f, 0.30f, 0.66f, 1.f, 0.66f, 0.30f, 0.09f, 0.f };
	const int32 V = Verts.Num();
	const float R = Reach * S;
	for (int32 i = 0; i < N; ++i)
	{
		const FVector2f At = Px(Points[i]);
		const FVector2f In = (At - Px(Points[FMath::Max(0, i - 1)])).GetSafeNormal(), Out = (Px(Points[FMath::Min(N - 1, i + 1)]) - At).GetSafeNormal();
		const FVector2f D = (In + Out).GetSafeNormal(), Side(-D.Y, D.X);
		for (int32 k = 0; k < 9; ++k) { FLinearColor Tint = Color; Tint.A *= Alpha[i] * Strong[k]; Vert(At + Side * (R * Across[k]), Tint); }
	}
	for (int32 i = 0; i + 1 < N; ++i) for (int32 k = 0; k < 8; ++k) Quad(V + i * 9 + k, V + i * 9 + k + 1, V + i * 9 + k + 10, V + i * 9 + k + 9);
}

void FGTPen::Path(const TArray<FVector2f>& Points, float Width, const FLinearColor& Color, bool bClosed)
{
	const int32 N = Points.Num();
	if (N < 2) return;
	Begin(nullptr, false);
	const float Wide = Width * S, Core = FMath::Max(0.f, Wide - 1.f) * 0.5f, Rim = Core + 1.f;
	FLinearColor Full = Color, Clear = Color;
	Full.A *= FMath::Min(1.f, Wide);
	Clear.A = 0.f;
	const int32 V = Verts.Num(), Last = bClosed ? N : N - 1;
	for (int32 i = 0; i < N; ++i)
	{
		const FVector2f At = Px(Points[i]);
		const FVector2f In = (At - Px(Points[i > 0 ? i - 1 : bClosed ? N - 1 : 0])).GetSafeNormal(), Out = (Px(Points[i < N - 1 ? i + 1 : bClosed ? 0 : N - 1]) - At).GetSafeNormal();
		const FVector2f D = (In + Out).GetSafeNormal(), Side(-D.Y, D.X);
		// Corners are mitred, but never into a spike.
		const FVector2f One = In.Size() > 0.5f ? In : Out;
		const float Miter = 1.f / FMath::Max(0.5f, Side.X * -One.Y + Side.Y * One.X);
		Vert(At - Side * (Rim * Miter), Clear); Vert(At - Side * (Core * Miter), Full); Vert(At + Side * (Core * Miter), Full); Vert(At + Side * (Rim * Miter), Clear);
	}
	for (int32 i = 0; i < Last; ++i)
	{
		const int32 A = V + i * 4, B = V + ((i + 1) % N) * 4;
		for (int32 k = 0; k < 3; ++k) Quad(A + k, A + k + 1, B + k + 1, B + k);
	}
}

void FGTPen::Shape(const TArray<FVector2f>& Points, const FLinearColor& Color)
{
	const int32 N = Points.Num();
	if (N < 3) return;
	Begin(nullptr, false);
	FVector2f Mid(0.f, 0.f);
	for (const FVector2f& P : Points) Mid = Mid + P * (1.f / N);
	const int32 V = Vert(Px(Mid), Color);
	FLinearColor Clear = Color;
	Clear.A = 0.f;
	for (const FVector2f& P : Points)
	{
		const FVector2f At = Px(P), Away = (At - Px(Mid)).GetSafeNormal() * 0.5f;
		Vert(At - Away, Color); Vert(At + Away, Clear);
	}
	for (int32 i = 0; i < N; ++i)
	{
		const int32 A = V + 1 + i * 2, B = V + 1 + ((i + 1) % N) * 2;
		Index.Add(V); Index.Add(A); Index.Add(B);
		Quad(A, A + 1, B + 1, B);
	}
}

void FGTPen::Disc(FVector2f At, float Radius, const FLinearColor& Color)
{
	const int32 N = FMath::Clamp(int32(Radius * S * 0.8f), 12, 160);
	TArray<FVector2f> P;
	for (int32 i = 0; i < N; ++i) P.Add(At + FVector2f(FMath::Sin(UE_TWO_PI * i / N), -FMath::Cos(UE_TWO_PI * i / N)) * Radius);
	Shape(P, Color);
}

void FGTPen::Arc(FVector2f At, float Radius, float Width, const FLinearColor& Color, float From, float To)
{
	const int32 N = FMath::Clamp(int32(Radius * S * FMath::Abs(To - From) * 0.9f), 8, 200);
	TArray<FVector2f> P;
	const bool bClosed = To - From >= 1.f;
	for (int32 i = 0; i < N + (bClosed ? 0 : 1); ++i)
	{
		const float A = UE_TWO_PI * FMath::Lerp(From, To, float(i) / N);
		P.Add(At + FVector2f(FMath::Sin(A), -FMath::Cos(A)) * Radius);
	}
	Path(P, Width, Color, bClosed);
}

void FGTPen::Glow(float X, float Y, float InW, float InH, float Reach, const FLinearColor& Color)
{
	Begin(nullptr, true);
	// Rings of falling light round a box, close to what a bright patch does in an eye or on glass.
	constexpr int32 Rings = 6, Corner = 4, Around = (Corner + 1) * 4;
	const int32 V = Verts.Num();
	const FVector2f C[4] = { FVector2f(X + InW, Y), FVector2f(X + InW, Y + InH), FVector2f(X, Y + InH), FVector2f(X, Y) };
	for (int32 r = 0; r <= Rings; ++r)
	{
		const float F = float(r) / Rings;
		FLinearColor Tint = Color;
		Tint.A *= (1.f - F) * (1.f - F) * (1.f - F);
		for (int32 i = 0; i < Around; ++i)
		{
			const float A = UE_TWO_PI * (i / (Corner + 1) + float(i % (Corner + 1)) / Corner) * 0.25f;
			Vert(Px(C[i / (Corner + 1)] + FVector2f(FMath::Sin(A), -FMath::Cos(A)) * (Reach * F)), Tint);
		}
	}
	Quad(V + 0, V + Corner + 1, V + (Corner + 1) * 2, V + (Corner + 1) * 3);
	for (int32 r = 0; r < Rings; ++r) for (int32 i = 0; i < Around; ++i)
	{
		const int32 A = V + r * Around, J = (i + 1) % Around;
		Quad(A + i, A + J, A + Around + J, A + Around + i);
	}
}

void FGTPen::Picture(const FGTImage& Image, float X, float Y, float InW, float InH, const FLinearColor& Tint, float Turns)
{
	Begin(&Image, false);
	const FVector2f Mid = Px(FVector2f(X + InW * 0.5f, Y + InH * 0.5f)), Half(InW * S * 0.5f, InH * S * 0.5f);
	const float C = FMath::Cos(Turns * UE_TWO_PI), N = FMath::Sin(Turns * UE_TWO_PI);
	const int32 V = Verts.Num();
	for (const FVector2f& U : { FVector2f(0, 0), FVector2f(1, 0), FVector2f(1, 1), FVector2f(0, 1) })
	{
		const FVector2f P((U.X * 2.f - 1.f) * Half.X, (U.Y * 2.f - 1.f) * Half.Y);
		Vert(Mid + FVector2f(P.X * C - P.Y * N, P.X * N + P.Y * C), Tint, U);
	}
	Quad(V, V + 1, V + 2, V + 3);
}

void FGTPen::Scan(float X, float Y, float InW, float InH, float Dark)
{
	Begin(nullptr, false);
	const int32 Pitch = FMath::Max(2, FMath::RoundToInt(3.f * S)), Gap = FMath::Max(1, Pitch / 3);
	const FVector2f A = Px(FVector2f(X, Y)), B = Px(FVector2f(X + InW, Y + InH));
	const FLinearColor Color(0.f, 0.f, 0.f, Dark);
	for (int32 Row = FMath::CeilToInt(A.Y / Pitch) * Pitch; Row < B.Y; Row += Pitch)
	{
		const int32 V = Vert(FVector2f(A.X, Row), Color);
		Vert(FVector2f(B.X, Row), Color); Vert(FVector2f(B.X, Row + Gap), Color); Vert(FVector2f(A.X, Row + Gap), Color);
		Quad(V, V + 1, V + 2, V + 3);
	}
}

float FGTPen::Wide(const FString& String, float Size, EGTFace Face, float Track)
{
	// The chip's letters all sit in cells of 0.6 em, whatever the font renderer rounds them to.
	if (Face == EGTFace::Chip) return String.Len() * (Size * 0.6f + Track);
	return Measure(String, FMath::RoundToFloat(Size * S), Face) / S + Track * FMath::Max(0, String.Len() - 1);
}

float FGTPen::Text(const FString& String, float X, float Y, float Size, EGTFace Face, const FLinearColor& Color, float Align, float Track)
{
	if (String.IsEmpty() || Color.A <= 0.003f) return 0.f;
	Flush();
	const float Width = Wide(String, Size, Face, Track), Pixels = FMath::RoundToFloat(Size * S);
	FVector2f At = Px(FVector2f(X - Width * Align, Y));
	At = FVector2f(FMath::RoundToFloat(At.X), FMath::RoundToFloat(At.Y));
	float Extra = Track * S;
	if (Face == EGTFace::Chip) Extra += Size * 0.6f * S - Measure(TEXT("0"), Pixels, Face);
	DrawString(String, At, Pixels, Face, Extra, Color);
	return Width;
}

void FGTVoice::Add(const char* Curve, float Length, float Gap)
{
	constexpr float Rate = 30.f;
	const int32 From = FMath::RoundToInt((Seconds + Gap) * Rate);
	Seconds += Gap + Length;
	Envelope.SetNumZeroed(FMath::RoundToInt(Seconds * Rate) + 1);
	for (int32 i = 0; Curve && Curve[i] && From + i < Envelope.Num(); ++i) Envelope[From + i] = (Curve[i] - 'a') / 25.f;
}

float FGTVoice::At(float Time) const
{
	const float T = Time - Delay;
	if (T < 0.f || T >= Seconds) return 0.f;
	if (Envelope.Num() > 1)
	{
		const float F = T / Seconds * (Envelope.Num() - 1);
		const int32 i = FMath::Min(int32(F), Envelope.Num() - 2);
		return FMath::Clamp(FMath::Lerp(Envelope[i], Envelope[i + 1], F - i), 0.f, 1.f);
	}
	// Four and a bit syllables a second, a breath after every few words.
	const float Beat = T * 4.6f;
	const int32 i = int32(Beat);
	if (i % 9 == 8 || (i % 9 == 4 && GTInk::Hash(i, 5) < 0.4f)) return 0.02f;
	const float F = Beat - i, Loud = 0.42f + 0.58f * GTInk::Hash(i, 3);
	return Loud * FMath::Pow(FMath::Sin(UE_PI * FMath::Pow(F, 0.7f)), 0.8f) * FMath::Min(1.f, (Seconds - T) * 5.f);
}
