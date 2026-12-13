#include "GTScreensDraw.h"

// An ordinary evening on Halden One, for the set on the wall: an old cartoon, the weather, an advert. Paper cut-outs, few colours.
// The cartoon is the lamplighter from Lily's book, counting his steps. Its sound is S_Tele in Art/Home/make_sounds.py, cut to the same times.

namespace GTTeleArt
{
	using namespace GTInk;
	using namespace GTScreens;
	constexpr float PageW = 1024.f, PageH = 576.f;
	using F = FVector2f;

	// ------------------------------------------------------------ the cartoon
	constexpr uint32 Ink = 0x0B1518, Night = 0x14343C, Dusk = 0xB9702F, Moon = 0xF3DFA8, Flame = 0xFFC65A, Scarf = 0xB2452A, Bone = 0xEDE4CC;
	constexpr float StepW = 46.f, StepH = 25.f, Climb = 4.5f, Round = 7.5f;		// he climbs, then stops at a lamp
	constexpr int32 StepsPerRound = 9;

	/** Steps climbed so far. */
	float Climbed(float T) { const int32 N = int32(T / Round); const float In = T - N * Round; return (N + Step(0.f, 1.f, FMath::Min(1.f, In / Climb)) * 0.15f + 0.85f * FMath::Min(1.f, In / Climb)) * StepsPerRound; }
	float Lit(float T, int32 Lamp) { return Settle((T - ((Lamp - 1) * Round + Climb + 1.2f)) / 0.5f); }

	void Towers(FGTPen& Pen, float Shift, int32 Layer, uint32 Color, float Base, float Tall, float Wide, float T)
	{
		const int32 First = FMath::FloorToInt(Shift / Wide) - 1;
		for (int32 i = First; i < First + int32(PageW / Wide) + 3; ++i)
		{
			const float X = i * Wide - Shift, H = Tall * (0.45f + 0.75f * Hash(i, Layer)), W = Wide * (0.72f + 0.22f * Hash(i, Layer + 5));
			Pen.Rect(X, Base - H, W, PageH - Base + H, Hex(Color));
			if (Hash(i, Layer + 9) > 0.5f) Pen.Rect(X + W * 0.4f, Base - H - 22.f, 3.f, 24.f, Hex(Color)); else Pen.Rect(X + W * 0.15f, Base - H - 9.f, W * 0.3f, 10.f, Hex(Color));
			for (int32 r = 0; r < int32(H / 22.f); ++r) for (int32 c = 0; c < int32(W / 18.f) - 1; ++c)
			{
				const float On = Hash(i * 97 + c, r * 31 + Layer);
				// People light their windows as he goes by.
				const float When = 3.f + On * 55.f;
				if (On < 0.42f && T > When) Pen.Rect(X + 10.f + c * 18.f, Base - H + 14.f + r * 22.f, 8.f, 11.f, Hex(Dusk, 0.85f * Step(When, When + 0.4f, T)));
			}
		}
	}

	void Limb(FGTPen& Pen, F A, F B, float Bend, float Len, float Wide, uint32 Color)
	{
		const F D = B - A;
		const float L = FMath::Min(D.Size(), Len * 1.98f), Up = FMath::Sqrt(FMath::Max(0.f, Len * Len - L * L * 0.25f));
		const F N = D.GetSafeNormal(), Mid = A + D * 0.5f + F(-N.Y, N.X) * (Up * Bend);
		Pen.Path({ A, A + (Mid - A) * 0.6f, Mid, Mid + (B - Mid) * 0.4f, B }, Wide, Hex(Color));
		Pen.Disc(Mid, Wide * 0.5f, Hex(Color));
	}

	void Cartoon(FGTPen& Pen, float Real)
	{
		// Shot on twos, like the old ones.
		const float T = FMath::FloorToFloat(Real * 12.f) / 12.f, S = Climbed(T), In = T - int32(T / Round) * Round;
		const bool bWalks = In < Climb;
		Pen.Shade(0.f, 0.f, PageW, 330.f, Hex(Night), Hex(0x2E5A58));
		Pen.Shade(0.f, 330.f, PageW, 250.f, Hex(0x2E5A58), Hex(0x8C6A3E));
		const F Sky(745.f, 165.f);
		for (int32 k = 4; k > 0; --k) Pen.Disc(Sky, 84.f + k * 26.f, Hex(Moon, 0.045f));
		Pen.Disc(Sky, 84.f, Hex(Moon)); Pen.Disc(Sky + F(-26.f, -18.f), 15.f, Hex(0xE3CB90)); Pen.Disc(Sky + F(22.f, 24.f), 22.f, Hex(0xE3CB90)); Pen.Disc(Sky + F(34.f, -30.f), 9.f, Hex(0xE3CB90));
		for (int32 k = 0; k < 3; ++k) { const float X = FMath::Fmod(k * 430.f + T * (7.f + 3.f * k), 1400.f) - 200.f, Y = 92.f + k * 62.f; for (int32 j = 0; j < 4; ++j) Pen.Rect(X + j * 26.f - k * 8.f, Y + j * 8.f, 190.f - j * 30.f, 9.f, Hex(0x3F6D69, 0.55f)); }
		Towers(Pen, S * 5.f, 1, 0x2A5150, 470.f, 270.f, 92.f, T);
		Towers(Pen, S * 12.f + 300.f, 2, 0x1B3C40, 560.f, 300.f, 128.f, T);

		// The stair of Quay Nine. He stays where he is and the world comes down to meet him.
		const F Foot(440.f, 432.f);
		auto At = [&](float Step_) { return Foot + F((Step_ - S) * StepW, -(Step_ - S) * StepH); };
		const int32 From = FMath::FloorToInt(S) - 13, To = From + 30;
		for (int32 i = From; i < To; ++i)
		{
			const F P = At(float(i));
			Pen.Rect(P.X, P.Y, StepW + 1.f, PageH - P.Y + 60.f, Hex(Ink));
			Pen.Rect(P.X, P.Y, StepW + 1.f, 3.f, Hex(0x35524F));
		}
		// Lamps, every ninth step.
		for (int32 Lamp = FMath::Max(1, FMath::FloorToInt(From / float(StepsPerRound))); Lamp * StepsPerRound < To; ++Lamp)
		{
			const F P = At(Lamp * StepsPerRound + 1.6f) + F(0.f, 6.f), Head = P + F(0.f, -196.f);
			const float On = Lit(T, Lamp);
			if (On > 0.f) for (int32 k = 5; k > 0; --k) Pen.Disc(Head, 22.f + k * 26.f * On, Hex(Flame, 0.060f * On));
			Pen.Rect(P.X - 3.5f, Head.Y + 16.f, 7.f, 190.f, Hex(Ink)); Pen.Rect(P.X - 9.f, P.Y - 20.f, 18.f, 22.f, Hex(Ink)); Pen.Rect(P.X - 16.f, Head.Y + 34.f, 32.f, 4.f, Hex(Ink));
			Pen.Shape({ Head + F(-15.f, -16.f), Head + F(15.f, -16.f), Head + F(10.f, 18.f), Head + F(-10.f, 18.f) }, Hex(Ink));
			Pen.Shape({ Head + F(-11.f, -12.f), Head + F(11.f, -12.f), Head + F(7.f, 14.f), Head + F(-7.f, 14.f) }, On > 0.f ? Hex(Flame, On) : Hex(0x24413F));
			Pen.Shape({ Head + F(-19.f, -15.f), Head + F(0.f, -31.f), Head + F(19.f, -15.f) }, Hex(Ink));
		}

		// Him. Long coat, tall hat, a beard like a broom.
		const float Walk = S, Phase = FMath::Frac(Walk * 0.5f);
		const float Bob = bWalks ? 4.f * FMath::Abs(FMath::Sin(Walk * UE_PI)) : 1.5f * FMath::Sin(T * 2.2f);
		const F Hip = Foot + F(4.f, -78.f - Bob);
		for (int32 L = 0; L < 2; ++L)
		{
			// A foot stays on its step while the stair moves, then swings two steps up.
			const float P = FMath::Frac(Phase + L * 0.5f), Swing = P < 0.6f ? 0.f : Step(0.6f, 1.f, P);
			const float Off = bWalks ? (P < 0.6f ? 0.55f - P * 2.f : FMath::Lerp(-0.65f, 0.55f, Swing)) : (L ? 0.35f : -0.45f);
			const F Shoe = Foot + F(Off * StepW, -Off * StepH * (bWalks ? 1.f : 0.f) - (bWalks ? FMath::Sin(Swing * UE_PI) * 20.f : 0.f) + (bWalks ? 0.f : 2.f));
			Limb(Pen, Hip + F(0.f, 10.f), Shoe + F(-3.f, -6.f), -1.f, 40.f, 12.f, Ink);
			Pen.Shape({ Shoe + F(-12.f, -9.f), Shoe + F(4.f, -10.f), Shoe + F(17.f, -2.f), Shoe + F(17.f, 1.f), Shoe + F(-12.f, 1.f) }, Hex(Ink));
		}
		const float Lean = bWalks ? 9.f : 2.f, Flap = 6.f * FMath::Sin(T * 5.f);
		const F Neck = Hip + F(Lean, -62.f);
		Pen.Shape({ Neck + F(-15.f, 0.f), Neck + F(13.f, 0.f), Hip + F(24.f, 2.f), Hip + F(25.f, 46.f), Hip + F(-30.f - Flap, 44.f), Hip + F(-24.f, 0.f) }, Hex(Ink));
		// The coat catches the light of the last lamp and the moon.
		Pen.Path({ Neck + F(13.f, 2.f), Hip + F(22.f, 4.f), Hip + F(23.f, 42.f) }, 2.5f, Hex(0x4E7A72, 0.8f));
		for (int32 k = 0; k < 2; ++k) { TArray<F> P; for (int32 j = 0; j < 7; ++j) P.Add(Neck + F(-8.f - j * 11.f, 2.f + k * 6.f + j * 2.f + (3.f + j * 1.4f) * FMath::Sin(T * 6.f - j * 0.8f + k))); Pen.Path(P, 8.f, Hex(Scarf)); }
		Pen.Rect(Neck.X - 14.f, Neck.Y - 6.f, 28.f, 11.f, Hex(Scarf));
		const F Head = Neck + F(5.f, -22.f);
		Pen.Disc(Head, 17.f, Hex(0xC98F62));
		Pen.Shape({ Head + F(-12.f, 4.f), Head + F(19.f, 2.f), Head + F(17.f, 22.f), Head + F(6.f, 34.f + 1.5f * FMath::Sin(T * 9.f)), Head + F(-6.f, 22.f) }, Hex(Bone));
		Pen.Shape({ Head + F(14.f, -5.f), Head + F(25.f, 2.f), Head + F(14.f, 4.f) }, Hex(0xC98F62));
		Pen.Disc(Head + F(9.f, -4.f), 2.2f, Hex(Ink));
		Pen.Shape({ Head + F(-25.f, -9.f), Head + F(26.f, -12.f), Head + F(26.f, -16.f), Head + F(-25.f, -13.f) }, Hex(Ink));
		Pen.Shape({ Head + F(-15.f, -12.f), Head + F(16.f, -14.f), Head + F(13.f, -50.f), Head + F(-15.f, -48.f) }, Hex(Ink));
		Pen.Rect(Head.X - 15.f, Head.Y - 21.f, 31.f, 6.f, Hex(Scarf));
		// The pole: over his shoulder while he climbs, up to the lamp when he is there.
		const float Up = bWalks ? Step(0.5f, 0.f, In) * (T > Round ? 1.f : 0.f) : Step(Climb + 0.1f, Climb + 1.1f, In);
		const F Grip = Neck + F(FMath::Lerp(18.f, 30.f, Up), FMath::Lerp(30.f, 8.f, Up));
		const F Lamp = At(StepsPerRound * (int32(T / Round) + 1) + 1.6f) + F(-14.f, -186.f);
		const F Rest = Grip + F(-34.f, -142.f), Tip = FMath::Lerp(Rest, bWalks ? Grip + F(50.f, -132.f) : Lamp, Up), Dir = (Tip - Grip).GetSafeNormal();
		Pen.Line(Grip - Dir * 46.f, Tip, 4.5f, Hex(0x3A2A1C));
		const float Lick = 1.f + 0.25f * Hash(int32(T * 12.f), 4);
		for (int32 k = 3; k > 0; --k) Pen.Disc(Tip + F(0.f, -6.f), 6.f + k * 9.f, Hex(Flame, 0.10f));
		Pen.Shape({ Tip + F(-5.f, -2.f), Tip + F(5.f, -2.f), Tip + F(1.5f, -19.f * Lick) }, Hex(Flame)); Pen.Disc(Tip + F(0.f, -4.f), 5.f, Hex(Flame));
		Limb(Pen, Neck + F(2.f, 12.f), Grip, 1.f, 26.f, 11.f, Ink);
		Pen.Disc(Grip, 6.f, Hex(0xC98F62));

		for (int32 k = 0; k < 46; ++k) { const float V = 620.f + 240.f * Hash(k, 1), Y = FMath::Fmod(Hash(k, 2) * 700.f + T * V, 700.f) - 60.f, X = FMath::Fmod(Hash(k, 3) * 1200.f - Y * 0.18f + 1200.f, 1200.f) - 80.f; Pen.Line(F(X, Y), F(X - 6.f, Y + 32.f), 1.4f, Hex(Bone, 0.20f)); }

		// He counts them aloud, so the dark knows somebody is coming.
		const int32 Count = int32(S) + 1;
		const float Since = S - int32(S), Pop = bWalks ? 1.f + 0.16f * FMath::Exp(-Since * 7.f) : 1.f;
		if (Real > 4.2f) Pen.Text(FString::FromInt(Count), 118.f, 132.f + 20.f * (Pop - 1.f), 96.f * Pop, EGTFace::State, Hex(Bone), 0.5f);

		const float Card = Step(4.1f, 3.7f, Real);
		if (Card > 0.f)
		{
			Pen.Rect(0.f, 0.f, PageW, PageH, Hex(Ink, Card));
			for (const float R : { 206.f, 214.f }) Pen.Arc(F(512.f, 276.f), R, R > 210.f ? 2.f : 5.f, Hex(Dusk, Card));
			Pen.Text(TEXT("THE"), 512.f, 196.f, 30.f, EGTFace::State, Hex(Dusk, Card), 0.5f, 6.f);
			Pen.Text(TEXT("LAMPLIGHTER"), 512.f, 282.f, 88.f, EGTFace::State, Hex(Bone, Card), 0.5f, 3.f);
			Pen.Text(TEXT("OF QUAY NINE"), 512.f, 344.f, 42.f, EGTFace::State, Hex(Bone, Card), 0.5f, 5.f);
			Pen.Text(TEXT("PART FOUR: THE STEPS"), 512.f, 412.f, 24.f, EGTFace::Data, Hex(Dusk, Card), 0.5f, 4.f);
		}
	}

	// ------------------------------------------------------------ the weather

	void Weather(FGTPen& Pen, float T)
	{
		Pen.Shade(0.f, 0.f, PageW, PageH, Hex(0x17444B), Hex(0x0E2A30));
		// Halden from above: the river, the quays, the districts.
		const float In = Settle(T / 0.9f);
		for (int32 r = 0; r < 9; ++r) for (int32 c = 0; c < 12; ++c)
		{
			const float H = Hash(c, r + 60);
			if (H < 0.16f) continue;
			const F P(40.f + c * 58.f + 10.f * Hash(c, r), 92.f + r * 46.f + 8.f * Hash(r, c));
			Pen.Rect(P.X, P.Y, (40.f + 12.f * H) * In, 30.f + 8.f * Hash(r, c + 3), Hex(0x2A6468, 0.75f));
		}
		TArray<F> River;
		for (int32 i = 0; i <= 24; ++i) River.Add(F(-20.f + i * 34.f, 330.f + 70.f * FMath::Sin(i * 0.42f) - i * 3.f));
		Pen.Path(River, 44.f, Hex(0x0C2328)); Pen.Path(River, 34.f, Hex(0x3E8C92, 0.6f));
		// Rain, drifting in from the water in bands.
		for (int32 b = 0; b < 3; ++b)
		{
			const F C(FMath::Fmod(120.f + b * 270.f + T * 26.f, 820.f) - 60.f, 170.f + 110.f * Hash(b, 8) + 60.f * b);
			for (int32 k = 0; k < 3; ++k) Pen.Disc(C + F(k * 52.f - 52.f, k == 1 ? -18.f : 0.f), 44.f, Hex(0xC9D8D2, 0.85f));
			Pen.Rect(C.X - 96.f, C.Y + 8.f, 192.f, 36.f, Hex(0xC9D8D2, 0.85f));
			for (int32 k = 0; k < 8; ++k) { const float D = FMath::Frac(T * 1.5f + Hash(k, b)); Pen.Line(C + F(-78.f + k * 22.f, 52.f + D * 40.f), C + F(-84.f + k * 22.f, 68.f + D * 40.f), 4.f, Hex(0x8FC7CB, 1.f - D)); }
		}
		Pen.Rect(738.f, 0.f, 286.f, PageH, Hex(0x0A2025, 0.92f)); Pen.Rect(738.f, 0.f, 4.f, PageH, Hex(0xD8A23F));
		Pen.Text(TEXT("TONIGHT"), 768.f, 92.f, 34.f, EGTFace::State, Hex(0xD8A23F), 0.f, 3.f);
		Pen.Text(TEXT("9"), 768.f, 250.f, 168.f, EGTFace::State, Hex(Bone)); Pen.Arc(F(868.f, 146.f), 13.f, 5.f, Hex(Bone));
		static const TCHAR* const Rows[] = { TEXT("RAIN UNTIL MORNING"), TEXT("WIND OFF THE QUAYS"), TEXT("MORE RAIN TUESDAY"), TEXT("AND ON WEDNESDAY") };
		for (int32 i = 0; i < 4; ++i) { const float A = Settle((T - 1.2f - i * 1.1f) / 0.6f); Pen.Text(Rows[i], 768.f + 24.f * (1.f - A), 326.f + i * 46.f, 30.f, EGTFace::Data, Hex(Bone, A), 0.f, 0.8f); }
		Pen.Text(TEXT("HALDEN WEATHER"), 40.f, 60.f, 34.f, EGTFace::State, Hex(Bone), 0.f, 3.f);
	}

	// ------------------------------------------------------------ a word from our friends

	void Noodles(FGTPen& Pen, float T)
	{
		Pen.Fill(Hex(0xA93A22));
		// Sunbeams of steam turning behind the bowl.
		for (int32 k = 0; k < 14; ++k) { const float A = UE_TWO_PI * k / 14.f + T * 0.22f; Pen.Shape({ F(512.f, 350.f), F(512.f + FMath::Cos(A) * 800.f, 350.f + FMath::Sin(A) * 800.f), F(512.f + FMath::Cos(A + 0.22f) * 800.f, 350.f + FMath::Sin(A + 0.22f) * 800.f) }, Hex(0xC2502E)); }
		const float Come = Settle(T / 0.7f), Y = 360.f + 260.f * (1.f - Come);
		for (int32 k = 0; k < 5; ++k) { TArray<F> P; for (int32 j = 0; j < 10; ++j) P.Add(F(400.f + k * 56.f + (8.f + j * 1.6f) * FMath::Sin(T * 2.2f + j * 0.7f + k), Y - 24.f - j * 17.f)); Pen.Path(P, 9.f, Hex(0xF4D9A6, 0.55f)); }
		for (int32 k = 0; k < 9; ++k) { TArray<F> P; for (int32 j = 0; j < 12; ++j) P.Add(F(352.f + j * 29.f, Y - 6.f - 16.f * FMath::Abs(FMath::Sin(j * 0.6f + k * 0.9f)))); Pen.Path(P, 7.f, Hex(k % 2 ? 0xF2C877 : 0xE0AC55)); }
		for (int32 k = 0; k < 2; ++k) { const float Dip = 12.f * FMath::Sin(T * 3.f); Pen.Line(F(600.f + k * 26.f, Y - 10.f + Dip), F(790.f + k * 14.f, Y - 210.f + Dip), 9.f, Hex(0x2A1410)); }
		Pen.Shape({ F(330.f, Y), F(694.f, Y), F(668.f, Y + 62.f), F(612.f, Y + 112.f), F(412.f, Y + 112.f), F(356.f, Y + 62.f) }, Hex(0x12343A));
		Pen.Rect(322.f, Y - 6.f, 380.f, 16.f, Hex(Bone)); Pen.Rect(352.f, Y + 34.f, 320.f, 7.f, Hex(0xD8A23F)); Pen.Rect(452.f, Y + 110.f, 120.f, 14.f, Hex(0x12343A));
		const float A = Settle((T - 0.8f) / 0.5f), B = Settle((T - 2.4f) / 0.5f);
		Pen.Text(TEXT("HOT. FAST. OPEN."), 512.f, 100.f - 60.f * (1.f - A), 74.f, EGTFace::State, Hex(Bone, A), 0.5f, 3.f);
		Pen.Text(TEXT("NIGHT NOODLES, UNDER LINE 4"), 512.f, 538.f, 32.f, EGTFace::Data, Hex(0xF4D9A6, B), 0.5f, 3.f);
	}
}

EGTTele GTScreens::TeleShow(float Time, float* In)
{
	const float T = FMath::Fmod(FMath::Max(0.f, Time), TeleSeconds);
	const EGTTele Show = T < CartoonSeconds ? EGTTele::Cartoon : T < CartoonSeconds + WeatherSeconds ? EGTTele::Weather : EGTTele::Advert;
	if (In) *In = T - (Show == EGTTele::Cartoon ? 0.f : Show == EGTTele::Weather ? CartoonSeconds : CartoonSeconds + WeatherSeconds);
	return Show;
}

float GTScreens::LampGlow(float Time)
{
	float In;
	if (TeleShow(Time, &In) != EGTTele::Cartoon) return 0.f;
	return GTTeleArt::Lit(In, int32(In / GTTeleArt::Round) + 1);
}

void GTScreens::DrawTele(FGTPen& Pen, float Time)
{
	using namespace GTTeleArt;
	Pen.Page(PageW, PageH);
	float In;
	switch (TeleShow(Time, &In))
	{
	case EGTTele::Cartoon: Cartoon(Pen, In); break;
	case EGTTele::Weather: Weather(Pen, In); break;
	case EGTTele::Advert: Noodles(Pen, In); break;
	}
	// The channel's mark.
	Pen.Text(TEXT("H1"), 984.f, 60.f, 30.f, EGTFace::State, Hex(Bone, 0.55f), 1.f, 1.f);
	Pen.Flush();
}
