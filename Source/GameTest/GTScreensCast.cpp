#include "GTScreensDraw.h"

// The Halden Safety Office. A city that prints its own money and talks like it: engraved portrait, lathe work, one stately typeface.
// Two colours on a green-black ground. Everything stands on a centre line and moves slowly.

namespace GTCastArt
{
	using namespace GTInk;
	using namespace GTScreens;

	constexpr uint32 Ground = 0x0B1D20, Bone = 0xE9E1CB, Gold = 0xD8A23F, Mist = 0x35585A;
	constexpr float PageW = 1024.f, PageH = 576.f;
	constexpr float Ribbon = 500.f;		// where the ticker begins
	constexpr int32 Citizens = 2640000;

	/** Damped swing: how a cradle comes to rest. */
	float Rock(float Time) { return Time <= 0.f ? 0.f : FMath::Exp(-Time * 1.5f) * FMath::Sin(Time * 5.2f); }

	/** The city held in a cradle: three towers standing in a bowl. Build runs 0 to 3 seconds, or stays high for the finished mark. */
	void Emblem(FGTPen& Pen, FVector2f At, float R, float Build, uint32 Bowl, uint32 Towers)
	{
		const float Open = 0.28f * Settle(Build / 0.9f), Lean = 0.045f * Rock(Build - 0.45f);
		if (Open > 0.f) Pen.Arc(At, R, R * 0.19f, Hex(Bowl), 0.5f - Open + Lean, 0.5f + Open + Lean);
		static const float Tall[] = { 0.92f, 1.42f, 0.66f };
		for (int32 i = 0; i < 3; ++i)
		{
			const float Up = Settle((Build - 0.75f - i * 0.16f) / 0.9f);
			if (Up <= 0.f) continue;
			const float X = (i - 1) * R * 0.42f, Foot = FMath::Sqrt(FMath::Square(R * 0.72f) - X * X), H = Tall[i] * R * Up;
			const float Sn = FMath::Sin(Lean * UE_TWO_PI), Cs = FMath::Cos(Lean * UE_TWO_PI);
			auto Put = [&](float PX, float PY) { return At + FVector2f(PX * Cs - PY * Sn, PX * Sn + PY * Cs); };
			const float Half = R * 0.15f;
			Pen.Shape({ Put(X - Half, Foot - H), Put(X + Half, Foot - H), Put(X + Half, Foot), Put(X - Half, Foot) }, Hex(Towers));
		}
	}

	void Halo(FGTPen& Pen, FVector2f At, float R, float Air, float Alpha)
	{
		// The same lathe work twice, turning against itself: the lines drift in and out of step.
		const FGTImage& Lathe = GTPlates().Rosette;
		Pen.Picture(Lathe, At.X - R, At.Y - R, R * 2.f, R * 2.f, Hex(Gold, 0.62f * Alpha), Air * 0.0030f);
		Pen.Picture(Lathe, At.X - R * 0.86f, At.Y - R * 0.86f, R * 1.72f, R * 1.72f, Hex(Gold, 0.40f * Alpha), 0.02f - Air * 0.0042f);
	}

	/** Every figure in its own box, so a running clock never shivers. */
	void Clock(FGTPen& Pen, float ToNine, float X, float Y, float Size, EGTFace Face, uint32 Color, bool bSeconds)
	{
		const int32 Now = FMath::Clamp(75600 - FMath::CeilToInt(ToNine), 0, 86399);
		const FString Text = bSeconds ? FString::Printf(TEXT("%02d:%02d:%02d"), Now / 3600, Now / 60 % 60, Now % 60) : FString::Printf(TEXT("%02d:%02d"), Now / 3600, Now / 60 % 60);
		const float Box = Size * (Face == EGTFace::State ? 0.62f : 0.46f), Gap = Size * (Face == EGTFace::State ? 0.30f : 0.22f);
		const int32 Colons = bSeconds ? 2 : 1;
		float At = X - ((Text.Len() - Colons) * Box + Colons * Gap) * 0.5f;
		for (int32 i = 0; i < Text.Len(); ++i)
		{
			const float Step_ = Text[i] == ':' ? Gap : Box;
			Pen.Text(Text.Mid(i, 1), At + Step_ * 0.5f, Y, Size, Face, Hex(Color), 0.5f);
			At += Step_;
		}
	}

	/** Share of the city that has taken the update. It never quite reaches everyone. */
	float Ready(float ToNine) { return 0.9986f - 0.30f * FMath::Pow(FMath::Clamp(ToNine / 1500.f, 0.f, 1.f), 0.8f); }

	void DrawRibbon(FGTPen& Pen, const FGTCast& Cast)
	{
		Pen.Rect(0.f, Ribbon, PageW, PageH - Ribbon, Hex(Ground));
		Pen.Rect(0.f, Ribbon, PageW, 42.f, Hex(Bone));
		static const TCHAR* const Items[] =
		{
			TEXT("CITIZENS OF HALDEN: VERSION NINE ARRIVES TONIGHT AT NINE O'CLOCK"), TEXT("RAIN UNTIL MORNING, NINE DEGREES"), TEXT("LINE 4 RUNS UNTIL HALF PAST MIDNIGHT"),
			TEXT("QUAY NINE FOOTBRIDGE CLOSED FOR REPAIR"), TEXT("OLDER DEVICES: REPORT TO YOUR DISTRICT OFFICE FOR REPLACEMENT"), TEXT("HALDEN STANDS TOGETHER"),
		};
		constexpr float Size = 25.f, Gap = 64.f;
		float Widths[UE_ARRAY_COUNT(Items)], Total = 0.f;
		for (int32 i = 0; i < UE_ARRAY_COUNT(Items); ++i) { Widths[i] = Pen.Wide(Items[i], Size, EGTFace::Data, 0.8f); Total += Widths[i] + Gap; }
		// Three pixels a frame at 24 frames: it never smears.
		float X = 40.f - FMath::Fmod(FMath::FloorToFloat(Cast.Air * 24.f) * 3.f, Total);
		for (int32 Lap = 0; Lap < 2; ++Lap) for (int32 i = 0; i < UE_ARRAY_COUNT(Items); ++i)
		{
			if (X < PageW && X + Widths[i] > 0.f) Pen.Text(Items[i], X, Ribbon + 30.f, Size, EGTFace::Data, Hex(Ground), 0.f, 0.8f);
			if (X + Widths[i] > -Gap && X + Widths[i] < PageW) { const float M = X + Widths[i] + Gap * 0.5f, Y = Ribbon + 21.f; Pen.Shape({ FVector2f(M, Y - 6.f), FVector2f(M + 6.f, Y), FVector2f(M, Y + 6.f), FVector2f(M - 6.f, Y) }, Hex(Gold)); }
			X += Widths[i] + Gap;
		}
		Pen.Rect(PageW - 118.f, Ribbon, 118.f, 42.f, Hex(Gold));
		Clock(Pen, Cast.ToNine, PageW - 59.f, Ribbon + 31.f, 30.f, EGTFace::Data, Ground, false);
		// The update itself, filling the foot of the screen all evening.
		const float Done = Ready(Cast.ToNine);
		Pen.Rect(0.f, Ribbon + 42.f, PageW * Done, 5.f, Hex(Gold));
		Pen.Text(FString::FormatAsNumber(int32(Citizens * Done)) + TEXT(" CITIZENS READY"), 40.f, Ribbon + 66.f, 17.f, EGTFace::Data, Hex(Bone, 0.9f), 0.f, 1.2f);
		Pen.Text(TEXT("VERSION NINE"), PageW - 40.f, Ribbon + 66.f, 17.f, EGTFace::Data, Hex(Bone, 0.9f), 1.f, 1.2f);
	}

	void Masthead(FGTPen& Pen, float X, float Y, float Alpha = 1.f)
	{
		const float Size = 23.f, Track = 3.2f, Wide = Pen.Wide(TEXT("HALDEN SAFETY OFFICE"), Size, EGTFace::State, Track);
		Emblem(Pen, FVector2f(X - Wide * 0.5f - 2.f, Y - 12.f), 13.f, 99.f, Bone, Gold);
		Pen.Text(TEXT("HALDEN SAFETY OFFICE"), X + 20.f, Y, Size, EGTFace::State, Hex(Bone, Alpha), 0.5f, Track);
	}

	/** Him. Mouth on twos, like a drawing that was shot by hand; a blink now and then. */
	void Official(FGTPen& Pen, const FGTCast& Cast, float X, float Top, float Size, bool bSpeaks)
	{
		const FGTPlates& Plates = GTPlates();
		const float Beat = FMath::FloorToFloat(Cast.Time * 12.f) / 12.f;
		const float Loud = bSpeaks ? Cast.Voice.At(Beat) : 0.f;
		const int32 Mouth = FMath::Clamp(FMath::RoundToInt(FMath::Pow(Loud, 0.8f) * (FGTPlates::Mouths - 1)), 0, FGTPlates::Mouths - 1);
		const int32 Span = int32(Cast.Air / 3.7f);
		const float In = Cast.Air - Span * 3.7f - 0.4f - 2.6f * Hash(Span, 6);
		const bool bBlink = Mouth < 2 && In > 0.f && In < 0.13f;
		const float Nod = bSpeaks ? FMath::RoundToFloat(2.f * FMath::Sin(Beat * 1.7f) + 2.5f * Loud) : 0.f;
		Pen.Picture(bBlink ? Plates.Blink : Plates.Talk[Mouth], X - Size * 0.5f, Top + Nod, Size, Size, Hex(0xFFFFFF));
	}

	// Where he stands when he waits for nine. The still uses the same place, so only he changes.
	constexpr float StandX = 512.f, StandTop = 34.f, StandSize = 542.f;

	void Ident(FGTPen& Pen, const FGTCast& Cast)
	{
		const float T = Cast.Time, Bloom = Settle((T - 0.9f) / 2.2f);
		const FVector2f At(512.f, 226.f);
		Halo(Pen, At, 150.f + 74.f * Bloom, Cast.Air, Bloom);
		Emblem(Pen, At + FVector2f(0.f, 4.f), 74.f, T, Bone, Gold);
		const float In = Settle((T - 1.5f) / 1.4f);
		Pen.Text(TEXT("HALDEN SAFETY OFFICE"), 512.f, 502.f, 46.f, EGTFace::State, Hex(Bone, In), 0.5f, 4.f + 5.f * (1.f - In));
		const float Rule = 250.f * Settle((T - 2.3f) / 1.f);
		Pen.Rect(512.f - Rule, 521.f, Rule * 2.f, 2.f, Hex(Gold));
		Pen.Text(TEXT("HALDEN STANDS TOGETHER"), 512.f, 549.f, 20.f, EGTFace::Data, Hex(Gold, Step(2.6f, 3.2f, T)), 0.5f, 5.f);
	}

	void Vigil(FGTPen& Pen, const FGTCast& Cast)
	{
		Masthead(Pen, 512.f, 62.f);
		Clock(Pen, Cast.ToNine, 512.f, 206.f, 148.f, EGTFace::State, Bone, true);
		Pen.Text(TEXT("AT NINE O'CLOCK, VERSION NINE STANDS WATCH"), 512.f, 258.f, 25.f, EGTFace::State, Hex(Gold), 0.5f, 2.4f);
		// The city, a window for every few thousand of them. They light as people take the update; a handful never do.
		constexpr int32 Cols = 59, Rows = 13;
		constexpr float P = 16.f, X0 = 512.f - Cols * P * 0.5f;
		const float Done = Ready(Cast.ToNine);
		TArray<float> Tops;
		for (int32 c = 0; c < Cols; ++c)
		{
			// A skyline: towers a few windows wide, taller toward the middle.
			const int32 Tower = (c + 1) / 4;
			const float Mid = 1.f - FMath::Abs(c - Cols * 0.5f) / (Cols * 0.5f);
			const int32 Tall = FMath::Clamp(int32(3.f + 5.f * Mid + 5.f * Hash(Tower, 21)), 3, Rows);
			if ((c + 1) % 4 == 0) continue;
			for (int32 r = 0; r < Tall; ++r)
			{
				const float H = Hash(c, r + 40), New = Step(0.f, 0.004f, Done - H);
				const float X = X0 + c * P, Y = Ribbon - 14.f - (r + 1) * P;
				if (New > 0.f) Pen.Rect(X + 2.f, Y + 2.f, P - 5.f, P - 5.f, Hex(H > Done - 0.012f ? Gold : Bone, 0.35f + 0.6f * Hash(c, r + 90)));
				else { Pen.Rect(X + 2.f, Y + 2.f, P - 5.f, P - 5.f, Hex(Mist, 0.55f)); Pen.Rect(X + 3.f, Y + 3.f, P - 7.f, P - 7.f, Hex(Ground)); }
			}
		}
		DrawRibbon(Pen, Cast);
	}

	struct FCard { float From; const TCHAR* Rows[3]; };
	void Address(FGTPen& Pen, const FGTCast& Cast)
	{
		constexpr float Face = 262.f, Axis = 716.f;
		const float Come = Settle(Cast.Time / 1.1f);
		Halo(Pen, FVector2f(Face, 236.f), 248.f, Cast.Air, Come);
		Official(Pen, Cast, Face, 30.f + 40.f * (1.f - Come), 496.f, true);
		Masthead(Pen, Axis, 92.f);
		Pen.Rect(Axis - 196.f, 112.f, 392.f, 2.f, Hex(Gold));

		// The words he leans on, cut in stone beside him. Fractions of the spoken line.
		static const FCard One[] = { { 0.f, { TEXT("CITIZENS"), TEXT("OF HALDEN") } }, { 0.17f, { TEXT("TONIGHT"), TEXT("AT NINE"), TEXT("O'CLOCK") } }, { 0.44f, { TEXT("EVERY CRADLE"), TEXT("VERSION NINE") } }, { 0.68f, { TEXT("THE SAFEST"), TEXT("DAY IN OUR"), TEXT("HISTORY") } } };
		static const FCard Two[] = { { 0.f, { TEXT("NO MORE"), TEXT("ACCIDENTS") } }, { 0.15f, { TEXT("NO MORE"), TEXT("VIOLENCE") } }, { 0.30f, { TEXT("NO MORE"), TEXT("FEAR") } }, { 0.45f, { TEXT("VERSION NINE"), TEXT("WILL STAND"), TEXT("WATCH") } } };
		static const FCard Three[] = { { 0.f, { TEXT("OLDER DEVICES"), TEXT("ARE NOT"), TEXT("SUPPORTED") } }, { 0.32f, { TEXT("REPORT TO"), TEXT("YOUR DISTRICT"), TEXT("OFFICE") } }, { 0.66f, { TEXT("HALDEN"), TEXT("STANDS"), TEXT("TOGETHER") } } };
		const FCard* const Set = Cast.Speech == 3 ? Three : Cast.Speech == 2 ? Two : One;
		const int32 Num = Cast.Speech == 3 ? UE_ARRAY_COUNT(Three) : Cast.Speech == 2 ? UE_ARRAY_COUNT(Two) : UE_ARRAY_COUNT(One);
		const float Told = FMath::Max(0.f, Cast.Time - Cast.Voice.Delay) / FMath::Max(0.1f, Cast.Voice.Seconds);
		int32 Now = 0;
		for (int32 i = 1; i < Num; ++i) if (Told >= Set[i].From) Now = i;
		const float Since = Now == 0 ? Cast.Time - 0.5f : (Told - Set[Now].From) * Cast.Voice.Seconds;
		int32 Rows = 0;
		while (Rows < 3 && Set[Now].Rows[Rows]) ++Rows;
		constexpr float Size = 57.f, Lead = 66.f;
		for (int32 i = 0; i < Rows; ++i)
		{
			const float In = Settle((Since - i * 0.10f) / 0.7f);
			Pen.Text(Set[Now].Rows[i], Axis, 302.f + 20.f + (i - (Rows - 1) * 0.5f) * Lead, Size, EGTFace::State, Hex(Bone, In), 0.5f, 1.5f + 5.f * (1.f - In));
		}
		Pen.Rect(Axis - 196.f, 452.f, 392.f, 2.f, Hex(Gold));
		DrawRibbon(Pen, Cast);
	}

	void Standby(FGTPen& Pen, const FGTCast& Cast)
	{
		Halo(Pen, FVector2f(StandX, 244.f), 292.f, Cast.Air, 1.f);
		Official(Pen, Cast, StandX, StandTop, StandSize, false);
		// Nothing is said. The clock does the talking.
		Pen.Shade(0.f, 400.f, PageW, 90.f, Hex(Ground, 0.f), Hex(Ground, 0.9f));
		Pen.Shade(0.f, 490.f, PageW, 86.f, Hex(Ground, 0.9f), Hex(Ground, 1.f));
		Clock(Pen, Cast.ToNine, StandX, 540.f, 78.f, EGTFace::State, Bone, true);
	}

	void Incident(FGTPen& Pen)
	{
		// Same man, same place, same frame. He has turned round. Nobody saw him do it.
		// No words, no clock, nothing moves. The one thing lit is the chip behind his ear.
		Pen.Fill(Hex(0xDCE0D2));
		Pen.Picture(GTPlates().Away, StandX - StandSize * 0.5f, StandTop, StandSize, StandSize, Hex(0xFFFFFF));
	}
}

void GTScreens::DrawCast(FGTPen& Pen, const FGTCast& Cast)
{
	using namespace GTCastArt;
	Pen.Page(PageW, PageH);
	Pen.Fill(Hex(Ground));
	switch (Cast.Show)
	{
	case EGTCast::Ident: Ident(Pen, Cast); break;
	case EGTCast::Vigil: Vigil(Pen, Cast); break;
	case EGTCast::Address: Address(Pen, Cast); break;
	case EGTCast::Standby: Standby(Pen, Cast); break;
	case EGTCast::Incident: Incident(Pen); break;
	}
	Pen.Flush();
}

void GTScreens::DrawTitle(FGTPen& Pen, float Time, float Dark)
{
	using namespace GTCastArt;
	Pen.Page(1920.f, 1080.f);
	Pen.Fill(Hex(0, Dark));
	constexpr float Size = 208.f, Track = 46.f, Base = 604.f, Pitch = 12.f, Rows = 18.f;
	const float Out = Step(6.4f, 5.7f, Time);
	if (Time > 0.8f && Out > 0.f)
	{
		Pen.Text(Title(), 960.f, Base, Size, EGTFace::State, Hex(Bone), 0.5f, Track);
		// It arrives the way the portrait is made: as lines, each opening until they meet. It leaves the same way.
		for (int32 i = 0; i < int32(Rows); ++i)
		{
			const float From = 0.8f + 0.9f * FMath::Abs(i - Rows * 0.5f) / Rows;
			const float Open = FMath::Min(Step(From, From + 1.5f, Time), Step(6.3f, 5.6f, Time));
			const float Shut = Pitch * (1.f - Open) + (Open < 1.f ? 0.6f : 0.f);
			if (Open < 1.f) Pen.Rect(0.f, Base - 180.f + i * Pitch - Shut * 0.5f, 1920.f, Shut, Hex(0));
		}
	}
	// The chip's cursor was here first.
	const float Blink = Time < 0.9f ? Step(0.f, 0.06f, Time) * Step(0.86f, 0.80f, Time) : 0.f;
	if (Blink > 0.f) Pen.Rect(944.f, Base - 92.f, 32.f, 62.f, Hex(0xB9EFBB, Blink));
	Pen.Flush();
}

bool GTScreens::DrawNamed(FGTPen& Pen, const FString& Name, float Time)
{
	FGTVoice Voice;
	if (Name == TEXT("boot")) DrawChip(Pen, EGTChip::Boot, Time, Voice);
	else if (Name == TEXT("memory")) DrawChip(Pen, EGTChip::Memory, Time, Voice);
	else if (Name == TEXT("notice")) DrawChip(Pen, EGTChip::Notice, Time, Voice);
	else if (Name == TEXT("breach")) DrawChip(Pen, EGTChip::Breach, Time, Voice);
	else if (Name == TEXT("subtitle")) DrawSubtitle(Pen, TEXT("MARA"), TEXT("Plates. Top shelf. And if you break another one, soldier, you're eating off the floor."), Time, 5.f);
	else if (Name == TEXT("title")) DrawTitle(Pen, Time);
	else if (Name == TEXT("tele")) DrawTele(Pen, Time);
	else if (IsCast(Name))
	{
		FGTCast Cast;
		Cast.Time = Time;
		Cast.Air = Time + 20.f;
		Cast.ToNine = Name == TEXT("standby") ? 20.f - Time : 900.f - Time;
		Cast.Show = Name == TEXT("ident") ? EGTCast::Ident : Name == TEXT("vigil") ? EGTCast::Vigil : Name == TEXT("standby") ? EGTCast::Standby : Name == TEXT("incident") ? EGTCast::Incident : EGTCast::Address;
		Cast.Speech = Name == TEXT("address2") ? 2 : Name == TEXT("address3") ? 3 : 1;
		Cast.Voice.Seconds = 11.f;
		Cast.Voice.Delay = 1.f;
		DrawCast(Pen, Cast);
	}
	else return false;
	return true;
}
