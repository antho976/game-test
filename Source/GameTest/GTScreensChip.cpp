#include "GTScreensDraw.h"

// The army chip. One green, one typeface, one character grid, the same page the game's own display uses.
// Its light behaves like phosphor: a letter lands hot and cools, and a slow refresh keeps it alive. When the chip hangs, so does the refresh.

namespace GTChipArt
{
	using namespace GTInk;
	using namespace GTScreens;

	constexpr uint32 Hot = 0xF4FFF1, Lit = 0xB4F5B8, Dim = 0x6FA678, Black = 0x061008, Pane_ = 0x040A06;
	constexpr float PageW = 1920.f, PageH = 1080.f, Left = 384.f, Body = 30.f, Row = 46.f;

	struct FLine
	{
		float At, X, Y;
		const TCHAR* Words;
		float Size = Body;
		float Rate = 46.f;		// letters a second
		uint32 Color = Lit;
		float Until = 1000.f;
	};
	struct FHang { float At, Seconds; };

	/** A chip screen at one moment. */
	struct FScreen
	{
		FGTPen& Pen;
		float Time;
		const FHang* Hangs = nullptr;
		int32 NumHangs = 0;

		/** Refresh comes down the page every few seconds and stops while the chip is stuck. */
		float Beam(float Y) const
		{
			float Clock = Time, Stuck = 0.f;
			for (int32 i = 0; i < NumHangs; ++i)
			{
				const float In = FMath::Clamp(Time - Hangs[i].At, 0.f, Hangs[i].Seconds);
				Clock -= In;
				if (Time < Hangs[i].At + Hangs[i].Seconds) Stuck = In;
			}
			const float Since = FMath::Frac(Clock / 2.6f - Y / PageH * 0.5f + 1.f) * 2.6f;
			return (0.86f + 0.14f * FMath::Exp(-Since * 1.6f)) * (0.45f + 0.55f * FMath::Exp(-Stuck * 1.1f));
		}

		/** How many letters have landed. The chip is not even: some take longer. */
		static int32 Landed(const FString& Words, float Rate, float Age, int32 Seed, float* LastAge = nullptr)
		{
			for (int32 i = 0; i < Words.Len(); ++i)
			{
				if (LastAge) *LastAge = Age;
				const float H = Hash(i, Seed);
				Age -= (0.6f + 0.8f * H + (H > 0.94f ? 4.f : 0.f)) / Rate;
				if (Age < 0.f) return i;
			}
			if (LastAge) *LastAge = Age;
			return Words.Len();
		}

		/** Returns where the cursor would stand, or a negative number while the line is not there. */
		float Type(const FLine& L)
		{
			if (Time < L.At || Time >= L.Until) return -1.f;
			const FString Words(L.Words);
			float Age = 0.f;
			const int32 N = Landed(Words, L.Rate, Time - L.At, int32(L.Y * 7.f + L.X), &Age);
			const float Cell = L.Size * 0.6f, Light = Beam(L.Y);
			const bool bBig = L.Size > 40.f;
			if (bBig && N > 0) Pen.Glow(L.X, L.Y - L.Size * 0.55f, N * Cell, L.Size * 0.35f, L.Size * 1.1f, Hex(Lit, 0.045f * Light));
			Pen.Text(Words.Left(N), L.X, L.Y, L.Size, EGTFace::Chip, Hex(L.Color, Light));
			// The last few letters are still cooling.
			for (int32 i = FMath::Max(0, N - 4); i < N; ++i)
			{
				const float Heat = FMath::Exp(-(Age + (N - 1 - i) / L.Rate) * 6.f);
				Pen.Text(Words.Mid(i, 1), L.X + i * Cell, L.Y, L.Size, EGTFace::Chip, Hex(Hot, Heat));
			}
			return L.X + N * Cell;
		}

		void Cursor(float X, float Y, float Size, float Since, float Strength = 1.f)
		{
			// Solid while it works, blinking once it waits.
			const float Phase = FMath::Frac(FMath::Max(0.f, Since - 0.25f) / 1.06f);
			const float On = Phase < 0.5f ? 1.f : FMath::Exp(-(Phase - 0.5f) * 26.f);
			const float W = Size * 0.54f, H = Size * 0.80f, A = On * Strength;
			Pen.Glow(X + Size * 0.04f, Y - H + Size * 0.08f, W, H, Size * 1.3f, Hex(Lit, 0.10f * A));
			Pen.Rect(X + Size * 0.04f, Y - H + Size * 0.08f, W, H, Hex(Lit, A));
		}

		/** Runs a list of lines; the cursor waits after the newest. */
		void Run(const FLine* Lines, int32 Num)
		{
			float X = -1.f, Y = 0.f, Size = Body, Since = 0.f;
			for (int32 i = 0; i < Num; ++i)
			{
				const float End = Type(Lines[i]);
				if (End < 0.f) continue;
				X = End; Y = Lines[i].Y; Size = Lines[i].Size;
				Since = FMath::Max(0.f, Time - Lines[i].At - FString(Lines[i].Words).Len() / Lines[i].Rate);
			}
			if (X >= 0.f) Cursor(X, Y, Size, Since, Beam(Y));
		}
	};

	// ------------------------------------------------------------ start-up

	void Boot(FGTPen& Pen, float Time)
	{
		constexpr float V = Left + Body * 0.6f * 16.f;		// the column of answers
		constexpr float R = 418.f;
		static const FLine Lines[] =
		{
			{ 1.30f, Left, 292.f, TEXT("CRADLE M2"), 84.f, 22.f },
			{ 1.95f, Left, 350.f, TEXT("ARMY ISSUE"), Body, 40.f },
			{ 2.35f, V, 350.f, TEXT("SGT KANE, E."), Body, 40.f, Dim },
			{ 2.75f, Left, R + Row * 0, TEXT("CELL"), Body, 60.f, Dim },
			{ 2.95f, V, R + Row * 0, TEXT("71%") },
			{ 3.10f, Left, R + Row * 1, TEXT("LEFT EAR"), Body, 60.f, Dim },
			{ 3.30f, V, R + Row * 1, TEXT("OK") },
			{ 3.42f, Left, R + Row * 2, TEXT("RIGHT EAR"), Body, 60.f, Dim },
			{ 3.62f, V, R + Row * 2, TEXT("NO ANSWER"), Body, 60.f, Lit, 4.75f },
			{ 4.75f, V, R + Row * 2, TEXT("NO ANSWER. AGAIN"), Body, 90.f, Lit, 5.55f },
			{ 5.55f, V, R + Row * 2, TEXT("OK"), Body, 60.f },
			{ 5.70f, Left, R + Row * 3, TEXT("CASE"), Body, 60.f, Dim },
			{ 5.85f, V, R + Row * 3, TEXT("1 BULLET. HOLDING") },
			{ 6.30f, Left, R + Row * 4, TEXT("ORDERS"), Body, 60.f, Dim },
			{ 6.45f, V, R + Row * 4, TEXT("NONE SINCE DISCHARGE") },
			{ 7.15f, Left, R + Row * 5.5f, TEXT("SIGNATURE EXPIRED 2,214 DAYS"), Body, 60.f },
			{ 7.95f, Left, R + Row * 6.5f, TEXT("HALDEN CIVIL LINK: LIMITED"), Body, 60.f },
			{ 8.75f, Left, R + Row * 8.f, TEXT(">"), Body, 60.f },
			{ 9.10f, Left + Body * 1.2f, R + Row * 8.f, TEXT("PLAY 0417"), Body, 17.f },
		};
		static const FHang Hangs[] = { { 3.85f, 0.9f }, { 4.95f, 0.6f }, { 7.55f, 0.3f } };
		FScreen Screen{ Pen, Time, Hangs, UE_ARRAY_COUNT(Hangs) };
		if (Time < 1.30f) Screen.Cursor(Left, 292.f, 84.f, Time + 0.25f, Step(0.f, 0.08f, Time));
		else Screen.Run(Lines, UE_ARRAY_COUNT(Lines));
		Pen.Scan(0.f, 200.f, PageW, 680.f, 0.26f);
	}

	// ------------------------------------------------------------ the stored memory

	/** A pencil stroke through a few points, sampled evenly enough to be dotted. */
	TArray<FVector2f> Curve(const TArray<FVector2f>& P, int32 Between, bool bClosed = false)
	{
		TArray<FVector2f> Out;
		const int32 N = P.Num(), Spans = bClosed ? N : N - 1;
		auto At = [&](int32 i) { return bClosed ? P[(i + N) % N] : P[FMath::Clamp(i, 0, N - 1)]; };
		for (int32 i = 0; i < Spans; ++i)
		{
			const FVector2f A = At(i - 1), B = At(i), C = At(i + 1), D = At(i + 2);
			for (int32 k = 0; k < Between; ++k)
			{
				const float T = float(k) / Between;
				Out.Add((B * 2.f + (C - A) * T + (A * 2.f - B * 5.f + C * 4.f - D) * (T * T) + (B * 3.f - A - C * 3.f + D) * (T * T * T)) * 0.5f);
			}
		}
		Out.Add(bClosed ? P[0] : P[N - 1]);
		return Out;
	}

	/** Lily at seven in her father's helmet, as well as an army chip can picture it: points first, then lines it is nearly sure of. */
	void Lily(FGTPen& Pen, float Time, const FGTVoice& Voice)
	{
		const float Told = FMath::Clamp((Time - Voice.Delay) / Voice.Seconds, 0.f, 1.f);
		const float Loud = Voice.At(Time) * 0.6f + Voice.At(Time - 0.05f) * 0.4f;
		const bool bLost = Told > LostFrom && Told < LostTo;
		const int32 Guess = int32(Time * 7.f);		// it draws her again seven times a second
		const FVector2f Mid(960.f, 330.f);
		constexpr float Unit = 124.f;
		// The salute comes with the order, snaps up, and wobbles.
		const float Since = (Told - OrderFrom) * Voice.Seconds;
		const float Arm = Since > 0.f ? 1.f - FMath::Exp(-Since * 7.f) * FMath::Cos(Since * 10.f) : 0.f;
		const float Tilt = -0.07f + 0.10f * Loud * FMath::Sin(Time * 9.f) - 0.05f * Arm;
		auto Turn = [](FVector2f P, FVector2f About, float A) { const FVector2f D = P - About; return About + FVector2f(D.X * FMath::Cos(A) - D.Y * FMath::Sin(A), D.X * FMath::Sin(A) + D.Y * FMath::Cos(A)); };
		const FVector2f Neck(0.f, 0.9f);

		int32 Stroke = 0;
		auto Draw = [&](TArray<FVector2f> P, float Turned = 0.f, float Weight = 1.f)
		{
			const int32 Seed = ++Stroke * 131;
			const float Begin = 0.45f + Stroke * 0.085f;
			for (int32 i = 0; i < P.Num(); ++i)
			{
				if (Turned != 0.f) P[i] = Turn(P[i], Neck, Turned);
				P[i].Y += Loud * 0.02f;
				const float Wander = bLost ? 0.10f : 0.013f;
				P[i] = P[i] + FVector2f(Hash(Seed + i, Guess) - 0.5f, Hash(Seed + i, Guess + 77) - 0.5f) * Wander;
				// Every point flies in from where it was filed.
				const float Come = Settle((Time - Begin - Hash(Seed, i) * 0.5f) / 0.9f);
				P[i] = P[i] + FVector2f(Hash(i, Seed) - 0.5f, Hash(i, Seed + 9) - 0.5f) * (1.f - Come) * 3.2f;
				P[i] = Mid + P[i] * Unit;
			}
			for (int32 i = 0; i < P.Num(); ++i)
			{
				const float Seen = Step(0.f, 0.4f, Time - Begin - Hash(Seed, i) * 0.3f);
				const float Sure = Step(0.f, 0.35f, Time - Begin - 1.15f - i * 0.018f);
				const bool bGone = bLost && Hash(Seed + i, Guess / 2) < 0.62f;
				if (bGone) continue;
				if (i + 1 < P.Num() && Hash(Seed + i, Guess) > 0.035f) Pen.Line(P[i], P[i + 1], 2.6f * Weight, Hex(Lit, 0.88f * Sure * Weight));
				if (i % 2 == 0) Pen.Rect(P[i].X - 2.f, P[i].Y - 2.f, 4.f, 4.f, Hex(Lit, Seen * FMath::Lerp(0.9f, 0.55f, Sure)));
			}
		};
		using F = FVector2f;
		// Helmet, far too big.
		Draw(Curve({ F(-1.00f, 0.06f), F(-1.02f, -0.42f), F(-0.70f, -0.92f), F(0.f, -1.14f), F(0.70f, -0.92f), F(1.02f, -0.42f), F(1.00f, 0.06f) }, 5), Tilt);
		Draw(Curve({ F(-1.00f, 0.06f), F(-1.22f, 0.20f), F(-0.62f, 0.30f), F(0.f, 0.34f), F(0.62f, 0.30f), F(1.22f, 0.20f), F(1.00f, 0.06f) }, 4), Tilt);
		Draw(Curve({ F(-1.00f, 0.06f), F(-0.5f, 0.17f), F(0.f, 0.20f), F(0.5f, 0.17f), F(1.00f, 0.06f) }, 4), Tilt, 0.7f);
		// Face under it: round, all cheeks, one tooth missing.
		Draw(Curve({ F(-0.66f, 0.30f), F(-0.68f, 0.58f), F(-0.44f, 0.90f), F(0.f, 1.02f), F(0.44f, 0.90f), F(0.68f, 0.58f), F(0.66f, 0.30f) }, 4));
		Draw(Curve({ F(-0.06f, 0.47f), F(0.f, 0.52f), F(0.07f, 0.47f) }, 3), 0.f, 0.8f);
		const float Grin = 0.05f + 0.10f * Loud;
		Draw(Curve({ F(-0.32f, 0.63f), F(-0.14f, 0.71f + Grin * 0.7f), F(0.02f, 0.73f + Grin), F(0.18f, 0.71f + Grin * 0.7f), F(0.34f, 0.61f) }, 3));
		Draw(Curve({ F(-0.32f, 0.63f), F(-0.02f, 0.69f), F(0.34f, 0.61f) }, 4), 0.f, 0.8f);
		Draw({ F(0.02f, 0.69f), F(0.025f, 0.69f + Grin * 0.8f) }, 0.f, 0.8f);
		Draw({ F(0.12f, 0.685f), F(0.12f, 0.69f + Grin * 0.75f) }, 0.f, 0.8f);
		// Two bunches, and a strap nobody did up.
		for (const float D : { -1.f, 1.f })
		{
			const float Fly = Tilt * 1.2f * D + 0.04f * Loud;
			Draw(Curve({ F(0.72f * D, 0.40f), F(0.98f * D, 0.36f - Fly), F(1.26f * D, 0.62f - Fly), F(1.22f * D, 1.00f), F(1.06f * D, 1.16f), F(0.98f * D, 0.86f), F(0.72f * D, 0.48f) }, 3));
			Draw({ F(0.80f * D, 0.34f), F(0.82f * D, 0.54f) });
		}
		Draw(Curve({ F(0.64f, 0.30f), F(0.58f, 0.92f), F(0.30f, 1.24f + Loud * 0.05f) }, 4), Tilt * 0.6f, 0.7f);
		// His jacket, down to her knees.
		Draw(Curve({ F(-0.26f, 1.00f), F(-0.40f, 1.18f), F(-0.74f, 1.34f), F(-0.94f, 1.62f), F(-1.02f, 2.10f), F(-1.10f, 2.62f) }, 4));
		Draw(Curve({ F(0.26f, 1.00f), F(0.40f, 1.18f), F(0.74f, 1.34f), F(0.98f, 1.62f), F(1.10f, 2.10f), F(1.18f, 2.62f) }, 4));
		Draw({ F(-0.40f, 1.18f), F(-0.22f, 1.40f), F(0.f, 1.56f), F(0.22f, 1.40f), F(0.40f, 1.18f) });
		Draw(Curve({ F(0.f, 1.56f), F(0.02f, 2.0f), F(0.f, 2.62f) }, 4), 0.f, 0.7f);
		Draw({ F(0.24f, 1.82f), F(0.48f, 1.82f), F(0.78f, 1.82f), F(0.78f, 2.03f), F(0.48f, 2.03f), F(0.24f, 2.03f), F(0.24f, 1.82f) }, 0.f, 0.8f);
		if (Time > 3.6f && !bLost) Pen.Text(TEXT("KANE"), Mid.X + 0.51f * Unit, Mid.Y + 1.985f * Unit, 19.f, EGTFace::Chip, Hex(Lit, 0.85f * Step(3.6f, 4.f, Time)), 0.5f);
		// The arm that salutes: from hanging to the rim of the helmet. A sleeve is the bone line pushed out on both sides.
		if (Arm > 0.02f)
		{
			const FVector2f Shoulder(-0.78f, 1.52f);
			const FVector2f Elbow = Shoulder + F(FMath::Lerp(-0.30f, -1.02f, Arm), FMath::Lerp(0.85f, 0.10f, Arm));
			const FVector2f Hand(FMath::Lerp(-1.05f, -1.04f, Arm), FMath::Lerp(3.2f, 0.24f, Arm));
			const FVector2f Up = (Elbow - Shoulder).GetSafeNormal(), Along = (Hand - Elbow).GetSafeNormal();
			const FVector2f U(-Up.Y, Up.X), V(-Along.Y, Along.X), Bend = (U + V).GetSafeNormal(), Cuff = Elbow + (Hand - Elbow) * 0.52f;
			for (const float D : { -1.f, 1.f }) Draw(Curve({ Shoulder + U * (0.17f * D), Elbow + Bend * ((D > 0.f ? 0.20f : 0.26f) * D) - Up * 0.10f, Elbow + Bend * ((D > 0.f ? 0.20f : 0.28f) * D) + Along * 0.10f, Cuff + V * (0.19f * D) }, 4));
			Draw({ Cuff - V * 0.22f, Cuff - V * 0.07f, Cuff + V * 0.07f, Cuff + V * 0.22f });
			Draw({ Cuff - V * 0.22f + Along * 0.11f, Cuff - V * 0.07f + Along * 0.11f, Cuff + V * 0.07f + Along * 0.11f, Cuff + V * 0.22f + Along * 0.11f }, 0.f, 0.7f);
			const FVector2f Wrist = Hand - Along * 0.22f;
			Draw(Curve({ Cuff - V * 0.10f + Along * 0.11f, Wrist - V * 0.09f, Hand - V * 0.12f, Hand + Along * 0.26f - V * 0.04f, Hand + Along * 0.24f + V * 0.06f, Hand + V * 0.11f, Wrist + V * 0.09f, Cuff + V * 0.10f + Along * 0.11f }, 3));
		}
	}

	/** Ends above the subtitle rows, so her words can run under it. */
	void Memory(FGTPen& Pen, float Time, const FGTVoice& Voice)
	{
		constexpr float X0 = 384.f, X1 = 1536.f, Base = 750.f;
		const float Told = FMath::Clamp((Time - Voice.Delay) / Voice.Seconds, 0.f, 1.f), Head = FMath::Lerp(X0, X1, Told);
		const bool bLost = Told > LostFrom && Told < LostTo;
		FScreen Screen{ Pen, Time };
		Lily(Pen, Time, Voice);

		// The trace. Real loudness, one bar for every eight pixels; what has not been played is a dotted line.
		constexpr int32 Bars = 144;
		constexpr float Pitch = (X1 - X0) / Bars;
		const float Open = Step(0.3f, 0.9f, Time);
		for (int32 i = 0; i < Bars; ++i)
		{
			const float F = (i + 0.5f) / Bars, X = X0 + (i + 0.5f) * Pitch;
			const bool bHole = F > LostFrom && F < LostTo;
			if (F > Told) { if (i % 2 == 0 && F < Open) Pen.Rect(X - 1.5f, Base - 1.5f, 3.f, 3.f, Hex(Dim, 0.6f)); continue; }
			const float Age = (Told - F) * Voice.Seconds, Heat = FMath::Exp(-Age * 4.f);
			if (bHole) continue;
			const float Tall = FMath::Max(3.f, Voice.At(Voice.Delay + F * Voice.Seconds) * 84.f * (0.8f + 0.2f * Hash(i, 4)));
			Pen.Rect(X - 2.f, Base - Tall, 4.f, Tall * 2.f, Hex(Lit, 0.62f + 0.38f * FMath::Exp(-Age * 0.7f)));
			if (Heat > 0.02f) Pen.Rect(X - 2.f, Base - Tall, 4.f, Tall * 2.f, Hex(Hot, Heat));
		}
		const float H0 = FMath::Lerp(X0, X1, LostFrom), H1 = FMath::Lerp(X0, X1, LostTo);
		if (Told > LostFrom)
		{
			// The hole it leaves: an outline, and the chip's own words for it.
			const float A = bLost ? 1.f : 0.75f, To = FMath::Min(Head, H1);
			for (const float Y : { Base - 46.f, Base + 44.f }) Pen.Rect(H0 + 2.f, Y, To - H0 - 4.f, 2.f, Hex(Dim, A));
			Pen.Rect(H0 + 2.f, Base - 46.f, 2.f, 92.f, Hex(Dim, A));
			if (To >= H1) Pen.Rect(H1 - 4.f, Base - 46.f, 2.f, 92.f, Hex(Dim, A));
		}
		if (Told > 0.f && Told < 1.f) { Pen.Glow(Head - 1.f, Base - 54.f, 2.f, 108.f, 46.f, Hex(Lit, 0.10f)); Pen.Rect(Head - 1.f, Base - 90.f, 2.f, 180.f, Hex(Hot, 0.9f)); }
		if (Told > LostFrom)
		{
			const FString Words(TEXT("SECTOR LOST"));
			const float Size = 22.f, Width = Words.Len() * Size * 0.6f, X = (H0 + H1) * 0.5f - Width * 0.5f, Y = Base + 116.f;
			const bool bFlag = bLost && FMath::Frac((Told - LostFrom) * Voice.Seconds * 4.f) < 0.6f;
			if (bFlag) Pen.Rect(X - 8.f, Y - 21.f, Width + 16.f, 29.f, Hex(Lit));
			Pen.Text(Words, X, Y, Size, EGTFace::Chip, bFlag ? Hex(Black) : Hex(Dim));
		}

		const FLine Lines[] =
		{
			{ 0.15f, Left, 122.f, TEXT("STORED MEMORY 0417 - LILY, AGE 7"), 34.f, 60.f },
			{ 0.95f, Left, 164.f, TEXT("PLAYED 1,306 TIMES"), 22.f, 60.f, Dim },
		};
		for (const FLine& L : Lines) Screen.Type(L);
		const int32 Now = int32(FMath::Clamp(Time - Voice.Delay, 0.f, Voice.Seconds)), All = FMath::RoundToInt(Voice.Seconds);
		if (Time > 0.9f)
		{
			Pen.Text(FString::Printf(TEXT("0:%02d"), Now), X0, Base + 116.f, 22.f, EGTFace::Chip, Hex(Lit));
			Pen.Text(FString::Printf(TEXT("0:%02d"), All), X1, Base + 116.f, 22.f, EGTFace::Chip, Hex(Dim), 1.f);
		}
		Pen.Scan(0.f, 70.f, PageW, 820.f, 0.30f);
		// Cut off the way he shuts it: the picture drops to a line, the line goes out.
		const float End = MemorySeconds(Voice), Shut = Step(End - 0.28f, End - 0.06f, Time);
		if (Shut > 0.f)
		{
			Pen.Rect(-Pen.Over, -Pen.Above, PageW + Pen.Over * 2.f, Pen.Above + PageH * 0.5f * Shut, Hex(0, 1.f));
			Pen.Rect(-Pen.Over, PageH - PageH * 0.5f * Shut, PageW + Pen.Over * 2.f, Pen.Above + PageH * 0.5f * Shut, Hex(0, 1.f));
			Pen.Rect(X0, PageH * 0.5f - 1.5f, X1 - X0, 3.f, Hex(Hot, Shut * Step(End, End - 0.08f, Time)));
		}
	}

	// ------------------------------------------------------------ over the game

	/** A dark pane of raster behind words that lie over a moving picture. */
	void Pane(FGTPen& Pen, float X, float Y, float InW, float InH, float Dark)
	{
		Pen.Rect(X, Y, InW, InH, Hex(Pane_, Dark));
		Pen.Scan(X, Y, InW, InH, 0.25f * Dark);
	}

	void Notice(FGTPen& Pen, float Time)
	{
		// It sits where the game's own objective line will be.
		constexpr float X = 60.f, Y = 78.f, Size = 24.f, Cell = Size * 0.6f;
		const float Out = Step(NoticeSeconds, NoticeSeconds - 0.12f, Time);
		const FString Words(TEXT("UPDATE 9.0 - NOT SUPPORTED ON THIS DEVICE"));
		const float Grow = Settle(Time / 0.25f);
		Pane(Pen, X - 16.f, Y - 32.f, (Words.Len() * Cell + 46.f) * Grow, 104.f, 0.62f * Out);
		FScreen Screen{ Pen, Time };
		const FLine Head{ 0.20f, X, Y, TEXT("UPDATE 9.0 - NOT SUPPORTED ON THIS DEVICE"), Size, 60.f, Lit, NoticeSeconds };
		Screen.Type(Head);
		// The city offers it. It gets a sliver in, and the old chip shuts the door.
		const float Wide = Words.Len() * Cell, Try = Time < 2.2f ? 0.07f * Settle((Time - 1.1f) / 1.0f) : 0.07f * Step(2.42f, 2.2f, Time);
		if (Time > 1.0f)
		{
			Pen.Rect(X, Y + 18.f, Wide, 2.f, Hex(Dim, 0.5f * Out));
			Pen.Rect(X, Y + 16.f, Wide * Try, 6.f, Hex(Lit, Out));
		}
		const FLine Tail{ 2.5f, X, Y + 54.f, TEXT("REFUSED. STANDING BY"), 20.f, 50.f, Lit, NoticeSeconds };
		const float End = Screen.Type(Tail);
		if (End > 0.f) Screen.Cursor(End, Y + 54.f, 20.f, FMath::Max(0.f, Time - 3.f), Out);
	}

	void Breach(FGTPen& Pen, float Time, const FGTVoice& Voice)
	{
		// Every address in the chip. Something tries them all, finds the one he plays at night, and leans on it.
		constexpr int32 Cols = 20, Rows = 27, First = 124, Wanted = 417;
		constexpr float CW = PageW / Cols, CH = 40.f, Size = 22.f;
		constexpr int32 WantCol = (Wanted - First) % Cols, WantRow = (Wanted - First) / Cols;
		constexpr float Found = 3.35f, Held = 4.25f;
		const float Dark = Time < Held ? FMath::Lerp(0.35f, 0.90f, Step(0.f, 1.6f, Time)) : FMath::Lerp(0.90f, 0.22f, Step(Held, Held + 0.5f, Time));
		Pen.Fill(Hex(0x030805, Dark));

		if (Time < Held)
		{
			const int32 Side = FMath::CeilToInt(Pen.Over / CW);
			// Under three changes a second: faster than that, over the whole screen, can trigger a seizure.
			const int32 Frame = int32(Time * 2.5f);
			const float Close = Step(Found - 0.9f, Found, Time);		// the attack draws in round 0417
			struct FCell { float X, Y, Try, On; int32 Name; };
			TArray<FCell> Cells;
			for (int32 r = 0; r < Rows; ++r) for (int32 c = -Side; c < Cols + Side; ++c)
			{
				const float Far = FMath::Sqrt(FMath::Square((c - WantCol) * CW) + FMath::Square((r - WantRow) * CH)) / PageH;
				// Cells light up from the corner where the link comes in.
				const float Reach = FMath::Sqrt(FMath::Square(c * CW / PageW) + FMath::Square(float(r) / Rows));
				const float On = Time - 0.95f * FMath::Pow(Reach, 0.8f) - 0.35f * Hash(c, r);
				if (On < 0.f) continue;
				const bool bWanted = c == WantCol && r == WantRow;
				// Chance of being tried right now: scattered at first, then a crowd with one thing on its mind.
				const float Rate = FMath::Lerp(0.05f + 0.30f * Step(0.8f, 2.4f, Time), 0.95f * FMath::Exp(-Far * Far * 26.f), Close);
				float Try = Hash(c * 31 + r, Frame) < Rate ? 1.f : Hash(c * 31 + r, Frame - 1) < Rate ? 0.45f : 0.f;
				float Alive = FMath::Lerp(1.f, 0.16f + 0.5f * FMath::Exp(-Far * Far * 18.f), Close);
				if (Time > Found) { Try = bWanted ? 1.f : 0.f; Alive *= Step(Found + 0.18f, Found, Time) * 0.8f; if (bWanted) Alive = 1.f; }
				const int32 Name = First + r * Cols + c + (c < 0 || c >= Cols ? 3000 : 0);
				Cells.Add({ c * CW + 21.f, (r + 0.72f) * CH, Try, Alive * FMath::Min(1.f, On * 12.f), Name });
			}
			for (const FCell& C : Cells) if (C.Try > 0.f && C.On > 0.02f) Pen.Rect(C.X - 8.f, C.Y - 23.f, Size * 2.4f + 16.f, 31.f, Hex(Lit, C.Try * C.On));
			for (const FCell& C : Cells) if (C.On > 0.02f) Pen.Text(FString::Printf(TEXT("%04d"), C.Name), C.X, C.Y, Size, EGTFace::Chip, C.Try > 0.7f ? Hex(Black, C.On) : Hex(Dim, C.On * 0.8f));
			if (Time > Found)
			{
				// It does not open.
				const float X = WantCol * CW + 21.f, Y = (WantRow + 0.72f) * CH, Push = 5.f * FMath::Exp(-(Time - Found) * 5.f) * FMath::Sin((Time - Found) * 60.f);
				Pen.Glow(X - 8.f, Y - 23.f, Size * 2.4f + 16.f, 31.f, 90.f, Hex(Lit, 0.16f));
				for (int32 i = 0; i < 2; ++i) { const float G = 16.f + i * 12.f + Push; Pen.Path({ FVector2f(X - 8.f - G, Y - 23.f - G), FVector2f(X + Size * 2.4f + 8.f + G, Y - 23.f - G), FVector2f(X + Size * 2.4f + 8.f + G, Y + 8.f + G), FVector2f(X - 8.f - G, Y + 8.f + G) }, 2.f, Hex(Lit, 0.8f - i * 0.4f), true); }
			}
			Pen.Scan(-Pen.Over, 0.f, PageW + Pen.Over * 2.f, PageH, 0.30f);

			// The chip's own words for it, over the top, until it has no time for words.
			static const FLine Errors[] =
			{
				{ 0.00f, 0.f, 0.f, TEXT("LINK: UNKNOWN SENDER") }, { 0.16f, 0.f, 0.f, TEXT("LINK: CLOSE") }, { 0.30f, 0.f, 0.f, TEXT("LINK: WILL NOT CLOSE") },
				{ 0.46f, 0.f, 0.f, TEXT("SIGNATURE DOES NOT MATCH") }, { 0.58f, 0.f, 0.f, TEXT("SIGNATURE DOES NOT MATCH") }, { 0.68f, 0.f, 0.f, TEXT("WRITE TO EAR REFUSED") },
				{ 0.76f, 0.f, 0.f, TEXT("WRITE TO EYE REFUSED") }, { 0.83f, 0.f, 0.f, TEXT("WRITE TO HAND REFUSED") }, { 0.89f, 0.f, 0.f, TEXT("TOO MANY TO LIST") },
			};
			const float Gone = Step(2.0f, 1.7f, Time);
			int32 Count = 0;
			for (const FLine& E : Errors) if (Time >= E.At) ++Count;
			if (Gone > 0.f)
			{
				Pen.Rect(Left - 24.f, 340.f - 34.f, 520.f, Count * 36.f + 16.f, Hex(0x030805, 0.94f * Gone));
				for (int32 i = 0; i < Count; ++i)
				{
					const FString Words(Errors[i].Words);
					const float Y = 340.f + i * 36.f, Fresh = FMath::Exp(-(Time - Errors[i].At) * 9.f);
					if (Fresh > 0.2f) Pen.Rect(Left - 6.f, Y - 25.f, Words.Len() * Body * 0.6f + 12.f, 34.f, Hex(Lit, Fresh * Gone));
					Pen.Text(Words, Left, Y, Body, EGTFace::Chip, Fresh > 0.45f ? Hex(Black, Gone) : Hex(Lit, Gone));
				}
			}
			return;
		}

		// Quiet. The middle of the picture stays clear: Mara is in it.
		constexpr float Y = 720.f;
		const float In = Step(Held + 0.3f, Held + 0.6f, Time);
		FScreen Screen{ Pen, Time };
		Pane(Pen, Left - 24.f, Y - 46.f, 22.f * 34.f * 0.6f + 48.f, 64.f * Step(FirstRefusal - 0.15f, FirstRefusal, Time) + 46.f * Step(SecondRefusal - 0.1f, SecondRefusal, Time), 0.66f * In);
		Screen.Type({ FirstRefusal, Left, Y, TEXT("REMOTE WRITE - REFUSED"), 34.f, 200.f });
		Screen.Type({ SecondRefusal, Left, Y + 46.f, TEXT("REMOTE WRITE - REFUSED"), 34.f, 200.f });
		// His own prompt. Somebody else is at it: even strokes, a little brighter than the chip can manage, and no raster.
		const float Ask = FMath::Max(Voice.Delay, SecondRefusal + 1.2f);
		if (Time > SecondRefusal + 0.9f)
		{
			constexpr float Q = Y + 152.f, Big = 64.f, Cell = Big * 0.6f;
			const FString Words(TEXT("WHO ARE YOU"));
			const float Per = Voice.Seconds * 0.92f / Words.Len(), Since = Time - Ask;
			const int32 N = FMath::Clamp(FMath::FloorToInt(Since / Per) + 1, 0, Words.Len());
			const float Width = (2 + FMath::Max(N, 1)) * Cell;
			Pen.Rect(Left - 24.f, Q - 70.f, Width + 80.f, 92.f, Hex(Pane_, 0.55f));
			Pen.Text(TEXT(">"), Left, Q, Big, EGTFace::Chip, Hex(Dim));
			if (N > 0)
			{
				Pen.Glow(Left + Cell * 2.f, Q - Big * 0.55f, N * Cell, Big * 0.35f, 90.f, Hex(Lit, 0.07f));
				Pen.Text(Words.Left(N), Left + Cell * 2.f, Q, Big, EGTFace::Chip, Hex(Hot));
			}
			const float Idle = N == 0 ? Since + 10.f : N == Words.Len() ? Since - N * Per : 0.f;
			Screen.Cursor(Left + Cell * (2 + N), Q, Big, FMath::Max(0.f, Idle));
		}
	}
}

void GTScreens::DrawChip(FGTPen& Pen, EGTChip Part, float Time, const FGTVoice& Voice)
{
	using namespace GTChipArt;
	Pen.Page(PageW, PageH);
	FGTVoice Said = Voice;
	switch (Part)
	{
	case EGTChip::Boot:
		Pen.Fill(Hex(0));
		Boot(Pen, Time);
		break;
	case EGTChip::Memory:
		if (Said.Seconds <= 0.f) Said.Seconds = 11.95f;
		if (Said.Delay <= 0.f) Said.Delay = 1.2f;
		Pen.Fill(Hex(0));
		Memory(Pen, Time, Said);
		break;
	case EGTChip::Notice:
		if (Time < NoticeSeconds) Notice(Pen, Time);
		break;
	case EGTChip::Breach:
		if (Said.Seconds <= 0.f) Said.Seconds = 4.74f;
		if (Said.Delay <= 0.f) Said.Delay = QuestionFrom;
		Breach(Pen, Time, Said);
		break;
	}
	Pen.Flush();
}

void GTScreens::DrawSubtitle(FGTPen& Pen, const FString& Who, const FString& Line, float Time, float Seconds)
{
	using namespace GTChipArt;
	const float Alpha = FMath::Min(Step(0.f, 0.12f, Time), Step(Seconds, Seconds - 0.25f, Time));
	if (Alpha <= 0.f || Line.IsEmpty()) return;
	Pen.Page(PageW, PageH);
	constexpr float Size = 32.f, Cell = Size * 0.6f, Gap = 44.f, Bottom = 1000.f;
	constexpr int32 Widest = 58;
	// Break into as few rows as will hold it, as even as they can be.
	TArray<FString> Words, Rows;
	Line.ParseIntoArray(Words, TEXT(" "));
	const int32 Need = FMath::CeilToInt(float(Line.Len()) / Widest);
	for (int32 Limit = FMath::Max(1, Line.Len() / Need); ; ++Limit)
	{
		Rows.Reset();
		for (const FString& Word : Words)
		{
			if (Rows.IsEmpty() || Rows.Last().Len() + 1 + Word.Len() > Limit) Rows.Add(Word);
			else Rows.Last() += FString(TEXT(" ")) + Word;
		}
		if (Rows.Num() <= Need || Limit >= Widest) break;
	}
	float Wide = Who.Len() * 20.f * 0.6f;
	for (const FString& Text : Rows) Wide = FMath::Max(Wide, Text.Len() * Cell);
	const float Top = Bottom - (Rows.Num() - 1) * Gap, Mid = PageW * 0.5f;
	// A pane only as big as the words, so it reads over a lamp or a window without a black bar across the film.
	Pen.Rect(Mid - Wide * 0.5f - 22.f, Top - 74.f, Wide + 44.f, Bottom - Top + 92.f, Hex(Pane_, 0.58f * Alpha));
	Pen.Text(Who, Mid, Top - 44.f, 20.f, EGTFace::Chip, Hex(0x8FC996, Alpha), 0.5f);
	for (int32 i = 0; i < Rows.Num(); ++i) Pen.Text(Rows[i], Mid, Top + i * Gap, Size, EGTFace::Chip, Hex(0xF4FAF0, Alpha), 0.5f);
	Pen.Flush();
}
