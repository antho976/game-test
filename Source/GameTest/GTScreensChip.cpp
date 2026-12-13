#include "GTScreensDraw.h"

// The army chip. One green, one typeface, one character grid, the same page the game's own display uses.
// Its light behaves like phosphor: a letter lands hot and cools, and a slow refresh keeps it alive. When the chip hangs, so does the refresh.

namespace GTChipArt
{
	using namespace GTInk;
	using namespace GTScreens;

	constexpr uint32 Hot = 0xF4FFF1, Lit = 0xB4F5B8, Dim = 0x6FA678, Black = 0x061008, Pane_ = 0x040A06;
	constexpr float PageW = 1920.f, PageH = 1080.f, Left = 384.f, Body = 30.f;
	constexpr float RidgeFront = 800.f;		// where her voice is drawn, and where the pulse line goes to meet it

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

	// ------------------------------------------------------------ light in the glass

	/** Lines that glow. They are kept until the end, so the soft light is laid down once and the sharp lines go on top. */
	struct FWire
	{
		struct FOne { FVector2f A, B; float Width, Alpha, Heat; };
		TArray<FOne> All;
		void Add(FVector2f A, FVector2f B, float Alpha, float Width = 2.f, float Heat = 0.f) { if (Alpha > 0.012f) All.Add({ A, B, Width, Alpha, Heat }); }
		void Draw(FGTPen& Pen)
		{
			// Lines that run on into each other share one band of light.
			TArray<FVector2f> P;
			TArray<float> A;
			for (int32 i = 0; i < All.Num(); ++i)
			{
				const FOne& L = All[i];
				if (P.IsEmpty()) { P.Add(L.A); A.Add(L.Alpha * (1.f + L.Heat)); }
				P.Add(L.B); A.Add(L.Alpha * (1.f + L.Heat));
				if (i + 1 < All.Num() && (All[i + 1].A - L.B).SizeSquared() < 0.01f) continue;
				Pen.Soft(P, A, 8.f + L.Width * 4.f, Hex(Lit, 0.10f));
				P.Reset(); A.Reset();
			}
			for (const FOne& L : All) Pen.Line(L.A, L.B, L.Width, Hex(Lit, L.Alpha));
			for (const FOne& L : All) if (L.Heat > 0.05f) Pen.Line(L.A, L.B, L.Width, Hex(Hot, L.Heat * L.Alpha));
			All.Reset();
		}
	};

	/** Something solid, turning in the dark behind the glass. Near lines are brighter than far ones. */
	struct FView
	{
		FVector2f Mid;
		float Scale, Yaw, Pitch;
		FVector2f Put(FVector3f P, float* Near = nullptr) const
		{
			const float SY = FMath::Sin(Yaw), CY = FMath::Cos(Yaw), SP = FMath::Sin(Pitch), CP = FMath::Cos(Pitch);
			const FVector3f A(P.X * CY + P.Z * SY, P.Y, P.Z * CY - P.X * SY);
			const FVector3f B(A.X, A.Y * CP - A.Z * SP, A.Z * CP + A.Y * SP);
			if (Near) *Near = FMath::Clamp(0.5f + B.Z * 0.42f, 0.f, 1.f);
			return Mid + FVector2f(B.X, B.Y) * (Scale * 5.f / (5.f - B.Z));
		}
	};

	/** A heart at rest, -0.3 to 1, one beat for every whole number. */
	float Heart(float Beat)
	{
		const float P = FMath::Frac(Beat);
		auto Bump = [P](float At, float W, float H) { return H * FMath::Exp(-FMath::Square((P - At) / W)); };
		return Bump(0.18f, 0.028f, 0.12f) - Bump(0.275f, 0.009f, 0.16f) + Bump(0.30f, 0.011f, 1.f) - Bump(0.328f, 0.012f, 0.28f) + Bump(0.50f, 0.045f, 0.20f);
	}
	constexpr float PulseY = 880.f, BeatsPerSecond = 1.04f;

	/** The monitor line along the foot of the glass. Flat 1 stops the heart drawing and leaves the line. */
	void Pulse(FGTPen& Pen, float Time, float From, float Y, float Flat, float Alpha)
	{
		constexpr float X0 = 150.f, X1 = 1770.f, Sweep = 3.1f;
		FWire Wire;
		const float Now = Time - From;
		if (Now <= 0.f) return;
		constexpr int32 Steps = 420;
		const float Head = FMath::Frac(Now / Sweep);
		FVector2f Last;
		for (int32 i = 0; i <= Steps; ++i)
		{
			const float F = float(i) / Steps;
			// How long ago the beam was here.
			float Age = (Head - F) * Sweep;
			if (Age < 0.f) Age += Sweep;
			const float When = Now - Age;
			const FVector2f At(FMath::Lerp(X0, X1, F), Y - 92.f * (1.f - Flat) * Heart(When * BeatsPerSecond));
			if (i > 0 && When > 0.f && (Age < Sweep - 0.06f || Flat > 0.5f)) Wire.Add(Last, At, Alpha * FMath::Lerp(0.16f + 0.74f * FMath::Exp(-Age * 0.9f), 0.8f, Flat), 2.4f, FMath::Exp(-Age * 9.f) * (1.f - Flat));
			Last = At;
		}
		Wire.Draw(Pen);
		if (Flat < 0.5f) { const float X = FMath::Lerp(X0, X1, Head), Dot = Y - 92.f * Heart(Now * BeatsPerSecond); Pen.Glow(X - 2.f, Dot - 2.f, 4.f, 4.f, 34.f, Hex(Lit, 0.22f * Alpha)); Pen.Disc(FVector2f(X, Dot), 4.f, Hex(Hot, Alpha)); }
	}

	// ------------------------------------------------------------ start-up

	// When things happen while it starts. The sound is cut to these: see ChipBoot in make_sounds.py.
	constexpr float Opens = 0.55f, Builds = 1.05f, Named = 1.55f, CellAt = 2.55f, EarsAt = 3.0f, Silent = 3.45f, Again = 4.15f, Answers = 4.75f, BulletAt = 5.1f, OrdersAt = 6.1f, PlayAt = 7.55f, LetsGo = 8.35f;

	/** The chip behind his ear, seen through itself, with what hit it. */
	void Device(FGTPen& Pen, float Time)
	{
		const float Age = Time - Builds, Leave = Step(LetsGo - 0.25f, LetsGo + 0.25f, Time);
		if (Age < 0.f || Leave >= 1.f) return;
		// It turns until the bullet faces us, and we lean in.
		const float Look = Step(BulletAt - 0.9f, BulletAt + 0.4f, Time);
		const FView View{ FVector2f(1120.f, 452.f), 188.f * (1.f + 0.16f * Look + 0.012f * Age), FMath::Lerp(-1.25f + 0.34f * Age, 0.52f, Look) + 0.05f * FMath::Sin(Time * 0.8f), -0.16f + 0.06f * FMath::Sin(Time * 0.5f) };
		const float Scan = FMath::Lerp(-1.9f, 1.9f, FMath::Frac(Age / 2.3f));
		FWire Wire;
		int32 Seed = 0;
		auto Draw = [&](const TArray<FVector3f>& P, float Strong, float Delay, bool bClosed = false, float Width = 1.8f, float Heat = 0.f)
		{
			++Seed;
			const int32 N = P.Num(), Num = bClosed ? N : N - 1;
			for (int32 i = 0; i < Num; ++i)
			{
				const float Come = Settle((Age - Delay - 0.5f * i / FMath::Max(1, Num)) / 0.45f);
				if (Come <= 0.f) continue;
				float Na, Nb;
				const FVector3f A = P[i], B = P[(i + 1) % N];
				const FVector3f Off = FVector3f(Hash(Seed, i) - 0.5f, Hash(Seed, i + 50) - 0.5f, Hash(Seed, i + 90) - 0.5f) * (1.6f * (1.f - Come));
				const FVector2f Pa = View.Put(A + Off, &Na), Pb = View.Put(B + Off, &Nb);
				const float Read = FMath::Exp(-FMath::Square(((A.Y + B.Y) * 0.5f - Scan) / 0.10f));
				Wire.Add(Pa, Pb, Strong * (0.22f + 0.78f * (Na + Nb) * 0.5f) * Come * (1.f + 0.9f * Read) * (1.f - Leave), Width, FMath::Max(Heat, 0.55f * Read));
			}
		};
		using V = FVector3f;
		auto Capsule = [](float HalfW, float HalfH, float Z) { TArray<V> P; for (int32 i = 0; i < 44; ++i) { const float A = UE_TWO_PI * i / 44.f, C = FMath::Cos(A), S = FMath::Sin(A); P.Add(V(C * HalfW, S * HalfW + (S >= 0.f ? 1.f : -1.f) * (HalfH - HalfW), Z)); } return P; };
		auto Ring = [](V At, V U, V W, float R, int32 N) { TArray<V> P; for (int32 i = 0; i < N; ++i) { const float A = UE_TWO_PI * i / N; P.Add(At + U * (R * FMath::Cos(A)) + W * (R * FMath::Sin(A))); } return P; };
		const V X(1.f, 0.f, 0.f), Y(0.f, 1.f, 0.f), Z(0.f, 0.f, 1.f);
		// The case: a pill, two shells and the ribs between them.
		const TArray<V> Front = Capsule(0.62f, 1.55f, 0.17f), Back = Capsule(0.62f, 1.55f, -0.17f);
		Draw(Front, 0.95f, 0.f, true, 2.4f); Draw(Back, 0.6f, 0.15f, true, 2.f);
		Draw(Capsule(0.56f, 1.49f, 0.21f), 0.45f, 0.25f, true);
		for (int32 i = 0; i < 44; i += 4) Draw({ Front[i], Back[i] }, 0.45f, 0.3f);
		// The two posts that hold it to him.
		for (const float S : { -0.62f, 0.62f }) { Draw(Ring(V(0.f, S, -0.17f), X, Y, 0.10f, 14), 0.22f, 0.5f, true); Draw(Ring(V(0.f, S, -0.46f), X, Y, 0.07f, 14), 0.22f, 0.6f, true); for (int32 k = 0; k < 14; k += 7) { const float A = UE_TWO_PI * k / 14.f; Draw({ V(FMath::Cos(A) * 0.10f, S + FMath::Sin(A) * 0.10f, -0.17f), V(FMath::Cos(A) * 0.07f, S + FMath::Sin(A) * 0.07f, -0.46f) }, 0.22f, 0.6f); } }
		// Coil at the top: how it talks to his ears.
		for (int32 k = 0; k < 6; ++k) Draw(Ring(V(0.f, -0.98f, 0.02f), X, Y, 0.16f + k * 0.052f, 30), 0.5f, 0.45f + k * 0.04f, true, 1.4f);
		// The chip proper, its legs and its tracks.
		for (const float S : { 0.02f, 0.08f }) Draw({ V(-0.27f, -0.30f, S), V(0.27f, -0.30f, S), V(0.27f, 0.24f, S), V(-0.27f, 0.24f, S) }, 0.75f, 0.6f, true);
		for (int32 k = 0; k < 6; ++k)
		{
			const float At = -0.24f + k * 0.084f;
			for (const float S : { -1.f, 1.f }) Draw({ V(0.27f * S, At, 0.05f), V(0.36f * S, At, 0.f), V((0.40f + 0.030f * (k < 3 ? 2 - k : k - 3)) * S, At + 0.03f * (k - 2.5f), 0.f), V((0.40f + 0.030f * (k < 3 ? 2 - k : k - 3)) * S, k < 3 ? -0.56f : 0.52f, 0.f) }, 0.38f, 0.7f + k * 0.03f, false, 1.2f);
		}
		// The cell, with what is left in it.
		for (const float H : { 0.62f, 1.30f }) Draw(Ring(V(0.f, H, 0.f), X, Z, 0.15f, 20), 0.6f, 0.6f, true);
		for (int32 k = 0; k < 4; ++k) { const float A = UE_TWO_PI * (k + 0.5f) / 4.f; Draw({ V(FMath::Cos(A) * 0.15f, 0.62f, FMath::Sin(A) * 0.15f), V(FMath::Cos(A) * 0.15f, 1.30f, FMath::Sin(A) * 0.15f) }, 0.5f, 0.7f); }
		for (int32 k = 0; k < 10; ++k) if (k < int32(10.f * 0.71f * Settle((Time - CellAt + 0.3f) / 0.8f))) Draw(Ring(V(0.f, 1.27f - k * 0.066f, 0.f), X, Z, 0.11f, 14), 0.85f, 0.f, true, 1.6f);
		// The bullet. It came in from the front, high on one side, and stopped in the edge of the chip.
		const V Into = V(-0.52f, 0.40f, -0.75f).GetSafeNormal(), Nose(0.20f, -0.10f, 0.06f);
		const V U = V::CrossProduct(Into, Y).GetSafeNormal(), W = V::CrossProduct(Into, U);
		const float Hit = 0.35f + 0.65f * Step(BulletAt - 0.1f, BulletAt + 0.15f, Time), Ping = FMath::Exp(-FMath::Max(0.f, Time - BulletAt) * 2.2f) * (Time > BulletAt ? 1.f : 0.f);
		static const float Along[] = { 0.f, 0.05f, 0.14f, 0.27f, 0.40f, 0.62f, 0.66f, 0.72f }, Round[] = { 0.085f, 0.125f, 0.150f, 0.150f, 0.142f, 0.142f, 0.128f, 0.142f };
		TArray<TArray<V>> Rings;
		for (int32 k = 0; k < 8; ++k) Rings.Add(Ring(Nose - Into * Along[k], U, W, Round[k] * (k < 3 ? 1.f + 0.10f * FMath::Sin(k * 5.f) : 1.f), 18));
		for (int32 k = 0; k < 8; ++k) Draw(Rings[k], 0.85f * Hit, 0.9f + k * 0.03f, true, 2.f, 0.8f * Ping);
		for (int32 i = 0; i < 18; i += 3) { TArray<V> P; for (int32 k = 0; k < 8; ++k) P.Add(Rings[k][i]); Draw(P, 0.6f * Hit, 1.f, false, 1.6f, 0.8f * Ping); }
		// What it did to the lid.
		const V Hole = Nose - Into * ((0.17f - Nose.Z) / -Into.Z);
		Draw(Ring(V(Hole.X, Hole.Y, 0.17f), X, Y, 0.19f, 16), 0.8f * Hit, 1.1f, true, 1.6f, 0.5f * Ping);
		for (int32 k = 0; k < 7; ++k)
		{
			TArray<V> P;
			float A = UE_TWO_PI * (k + 0.6f * Hash(k, 3)) / 7.f, R = 0.19f;
			for (int32 j = 0; j < 5; ++j) { const V At(Hole.X + FMath::Cos(A) * R, Hole.Y + FMath::Sin(A) * R, 0.17f); if (FMath::Abs(At.X) > 0.60f) break; P.Add(At); A += (Hash(k, j + 10) - 0.5f) * 0.7f; R += 0.07f + 0.10f * Hash(k, j + 20); }
			if (P.Num() > 1) Draw(P, 0.7f * Hit, 1.2f, false, 1.4f, 0.6f * Ping);
		}
		Wire.Draw(Pen);

		// What it has to say about each part, on a line to the part.
		struct FNote { float At; V Part; float Y; const TCHAR* Name; };
		static const FNote Notes[] = { { EarsAt, V(0.f, -0.98f, 0.02f), 236.f, TEXT("EARS") }, { BulletAt, V(0.f, 0.f, 0.f), 446.f, TEXT("CASE") }, { CellAt, V(0.f, 0.95f, 0.f), 656.f, TEXT("CELL") } };
		constexpr float NoteX = 1430.f;
		for (int32 i = 0; i < 3; ++i)
		{
			const FNote& N = Notes[i];
			const float In = Step(N.At, N.At + 0.35f, Time) * (1.f - Leave);
			if (In <= 0.f) continue;
			const FVector2f Part = View.Put(i == 1 ? Nose - Into * 0.55f : N.Part), Elbow(NoteX - 70.f, N.Y - 8.f), End(NoteX - 18.f, N.Y - 8.f);
			Pen.Line(Part, FMath::Lerp(Part, Elbow, FMath::Min(1.f, In * 1.6f)), 1.6f, Hex(Dim, 0.8f * In));
			if (In > 0.6f) Pen.Line(Elbow, End, 1.6f, Hex(Dim, 0.8f * In));
			Pen.Disc(Part, 4.f, Hex(Hot, In));
		}
	}

	void Boot(FGTPen& Pen, float Time)
	{
		constexpr float NoteX = 1430.f, Small = 26.f;
		static const FLine Lines[] =
		{
			{ EarsAt, NoteX, 236.f, TEXT("LEFT EAR   OK"), Small, 60.f, Lit, LetsGo },
			{ EarsAt + 0.28f, NoteX, 276.f, TEXT("RIGHT EAR"), Small, 60.f, Lit, LetsGo },
			{ Silent, NoteX + 11 * Small * 0.6f, 276.f, TEXT("NO ANSWER"), Small, 60.f, Lit, Again },
			{ Again, NoteX + 11 * Small * 0.6f, 276.f, TEXT("AGAIN"), Small, 60.f, Hot, Answers },
			{ Answers, NoteX + 11 * Small * 0.6f, 276.f, TEXT("OK"), Small, 60.f, Lit, LetsGo },
			{ BulletAt, NoteX, 446.f, TEXT("1 BULLET"), Small, 50.f, Hot, LetsGo },
			{ BulletAt + 0.42f, NoteX, 486.f, TEXT("HOLDING"), Small, 30.f, Lit, LetsGo },
			{ CellAt, NoteX, 656.f, TEXT("CELL 71%"), Small, 60.f, Lit, LetsGo },
			{ Named, 150.f, 372.f, TEXT("CRADLE M2"), 112.f, 20.f, Lit, LetsGo },
			{ Named + 0.45f, 152.f, 428.f, TEXT("ARMY ISSUE   SGT KANE, E."), Small, 50.f, Dim, LetsGo },
			{ OrdersAt, 152.f, 536.f, TEXT("ORDERS      NONE SINCE DISCHARGE"), Small, 70.f, Lit, LetsGo },
			{ OrdersAt + 0.42f, 152.f, 578.f, TEXT("SIGNATURE   EXPIRED 2,214 DAYS"), Small, 70.f, Lit, LetsGo },
			{ OrdersAt + 0.84f, 152.f, 620.f, TEXT("CITY LINK   LIMITED"), Small, 70.f, Lit, LetsGo },
			{ PlayAt, 152.f, 726.f, TEXT("> PLAY 0417"), 34.f, 18.f, Hot, LetsGo },
		};
		static const FHang Hangs[] = { { Silent + 0.1f, 0.55f }, { Again + 0.1f, 0.4f } };
		if (Time < Opens)
		{
			// The glass wakes: a point, then a line, then a picture.
			const float In = Step(0.10f, 0.22f, Time), Wide = 4.f + 1500.f * FMath::Square(Step(0.24f, 0.50f, Time));
			Pen.Glow(960.f - Wide * 0.5f, 538.f, Wide, 4.f, 60.f, Hex(Lit, 0.30f * In));
			Pen.Rect(960.f - Wide * 0.5f, 538.f, Wide, 4.f, Hex(Hot, In));
			return;
		}
		const float Open = Settle((Time - Opens) / 0.32f), Fade = FMath::Exp(-(Time - Opens) * 6.f);
		if (Fade > 0.01f) { const float Tall = PageH * Open; Pen.Shade(-Pen.Over, 540.f - Tall * 0.5f, PageW + Pen.Over * 2.f, Tall * 0.5f, Hex(Lit, 0.f), Hex(Lit, 0.30f * Fade)); Pen.Shade(-Pen.Over, 540.f, PageW + Pen.Over * 2.f, Tall * 0.5f, Hex(Lit, 0.30f * Fade), Hex(Lit, 0.f)); }
		FScreen Screen{ Pen, Time, Hangs, UE_ARRAY_COUNT(Hangs) };
		Device(Pen, Time);
		if (Time < LetsGo) Screen.Run(Lines, UE_ARRAY_COUNT(Lines));
		// His pulse, under everything. When the memory starts, the same line becomes her voice.
		const float Go = Step(LetsGo, BootSeconds, Time);
		Pulse(Pen, Time, Opens + 0.35f, FMath::Lerp(PulseY, RidgeFront, Go), Go, 1.f);
		if (Time < LetsGo && Time > 1.2f) Pen.Text(TEXT("PULSE 62"), 152.f, PulseY + 46.f, 20.f, EGTFace::Chip, Hex(Dim, Step(1.2f, 1.6f, Time)));
		Pen.Scan(-Pen.Over, 0.f, PageW + Pen.Over * 2.f, PageH, 0.24f);
	}

	// ------------------------------------------------------------ the stored memory

	/**
	 * Her voice as a country. Every row is a moment of it: new ones rise at the front and roll away from us, so what she said last is nearest.
	 * When she is done the rows stand up, square off and light their windows: it was the city all along.
	 */
	void Ridges(FGTPen& Pen, float Time, const FGTVoice& Voice, float City, float Ground)
	{
		constexpr float Rate = 7.f, Life = 5.4f, Horizon = 318.f;
		constexpr int32 Cols = 110;
		const float T0 = Voice.Delay, End = Voice.Delay + Voice.Seconds;
		const int32 Newest = FMath::FloorToInt(Time * Rate), Oldest = FMath::Max(0, Newest - int32(Life * Rate));
		TArray<FVector2f> Row;
		Row.SetNum(Cols + 1);
		TArray<float> Light;
		Light.SetNum(Cols + 1);
		for (int32 k = Oldest; k <= Newest + 1; ++k)
		{
			// The one at the very front is still being drawn, now.
			const bool bLive = k == Newest + 1;
			const float When = bLive ? Time : k / Rate, Age = Time - When, Far = Age / Life;
			const float Z = 1.f + Far * 4.2f, Y = Horizon + (RidgeFront - Horizon + 420.f * City) / Z, Half = FMath::Lerp(1500.f, 2100.f, City) / Z;
			const float Told = (When - T0) / FMath::Max(0.1f, Voice.Seconds);
			const bool bLost = Told > LostFrom && Told < LostTo;
			const float Loud = bLost ? 0.f : 0.65f * Voice.At(When) + 0.35f * Voice.At(When - 0.04f);
			const float Fog = FMath::Pow(1.f - FMath::Clamp(Far, 0.f, 1.f), 0.9f);
			for (int32 c = 0; c <= Cols; ++c)
			{
				const float U = 2.f * c / Cols - 1.f;
				// A voice has a few strong tones. They wander as she speaks, so the hills run on from row to row.
				float H = 0.f;
				for (int32 j = 0; j < 8; ++j)
				{
					const float At = 0.36f * FMath::Sin(j * 2.4f + When * (0.5f + 0.9f * Hash(j, 1))), Wide = 0.022f + 0.035f * Hash(j, 2);
					H += (0.35f + 0.65f * FMath::Abs(FMath::PerlinNoise1D(When * 3.1f + j * 13.7f)) * 1.8f) * FMath::Exp(-FMath::Square((U - At) / Wide)) * (1.f - 0.07f * j);
				}
				H = H * Loud * FMath::Exp(-FMath::Square(U * 1.9f)) + 0.035f * (Hash(c, k & 1023) - 0.5f) * (0.25f + Loud) ;
				if (City > 0.f)
				{
					// Towers: a few columns share a roof.
					const int32 Tower = (c + (k % 3)) / 3;
					const float Roof = (0.10f + 0.95f * FMath::Square(Hash(Tower * 7 + 3, k & 1023))) * (0.35f + 0.65f * FMath::Exp(-FMath::Square(U * 1.5f)));
					const float Up = Settle(City * 1.7f - 0.6f * Hash(Tower, k & 1023) - 0.1f);
					H = FMath::Lerp(H, Roof, Up);
				}
				Row[c] = FVector2f(960.f + U * Half, Y - H * FMath::Lerp(330.f, 560.f, City) / Z);
			}
			// Hills have slopes. Walls don't.
			if (City > 0.f) for (int32 c = Cols; c > 0; --c) if ((c + (k % 3)) % 3 == 0) Row[c].X = FMath::Lerp(Row[c].X, Row[c - 1].X + 0.01f, FMath::Min(1.f, City * 1.6f));
			// Each row hides what is behind it.
			for (int32 c = 0; c < Cols; ++c) if (FMath::Max(Row[c].Y, Row[c + 1].Y) > 0.f) Pen.Shape({ Row[c], Row[c + 1] + FVector2f(0.6f, 0.f), FVector2f(Row[c + 1].X + 0.6f, Y + 60.f / Z), FVector2f(Row[c].X, Y + 60.f / Z) }, Hex(0, Ground));
			const float Heat = FMath::Exp(-Age * 5.f), Bright = (0.13f + 0.80f * Fog * (0.35f + 0.65f * FMath::Exp(-Age * 0.55f))) * Ground;
			const float Wide = FMath::Max(1.1f, 2.6f / FMath::Pow(Z, 0.4f));
			if (Age < 2.4f && !bLost) { for (int32 c = 0; c <= Cols; ++c) Light[c] = 1.f - FMath::Square(2.f * c / Cols - 1.f); Pen.Soft(Row, Light, 30.f / Z, Hex(Lit, 0.20f * Bright * (1.f - Age / 2.4f))); }
			for (int32 c = 0; c < Cols; ++c)
			{
				if (bLost && (Hash(c, k) < 0.6f)) continue;
				const float Edge = 1.f - FMath::Square(2.f * c / Cols - 1.f);
				const FVector2f A = Row[c], B = Row[c + 1];
				if (B.X < -Pen.Over || A.X > PageW + Pen.Over) continue;
				Pen.Line(A, B, Wide, Hex(Lit, Bright * Edge));
				if (Heat > 0.05f) Pen.Line(A, B, Wide, Hex(Hot, Heat * Edge * Ground));
			}
			if (City > 0.25f)
			{
				// Windows.
				const float On = Step(0.25f, 0.9f, City) * Ground;
				for (int32 c = 1; c < Cols; ++c)
				{
					if ((c + (k % 3)) % 3 == 2) continue;		// the wall between two towers
					const float X = (Row[c].X + Row[c + 1].X) * 0.5f, Top = FMath::Max(Row[c].Y, Row[c + 1].Y), Gap = 15.f / Z, S = 5.5f / Z;
					for (int32 r = 1; r < 12; ++r)
					{
						const float Wy = Top + r * Gap;
						if (Wy > Y - 3.f / Z || X < -Pen.Over || X > PageW + Pen.Over) break;
						const float H = Hash(c * 131 + r, k & 1023);
						if (H > 0.40f || H / 0.40f > On * 1.4f) continue;
						Pen.Rect(X - S, Wy - S * 0.5f, S * 2.f, S, Hex(Lit, 0.55f * Fog * On));
					}
				}
			}
		}
	}

	/** Ends above the subtitle rows, so her words can run under it. */
	void Memory(FGTPen& Pen, float Time, const FGTVoice& Voice)
	{
		const float End = MemorySeconds(Voice), Done = Voice.Delay + Voice.Seconds;
		const float City = Step(Done - 0.15f, Done + 1.5f, Time);
		// At the very end the glass clears and the real city is behind it.
		const float Ground = Step(End, End - ClearSeconds, Time);
		Pen.Fill(Hex(0, Ground));
		Ridges(Pen, Time, Voice, City, Ground);
		// One of those windows is warm. It is where his will be when the real city comes through: see the first shot in GTScene.
		const float Warm = Step(0.45f, 0.95f, City) * Step(End + 0.1f, End - 0.5f, Time);
		if (Warm > 0.f)
		{
			const FVector2f At(HomeX, HomeY);
			Pen.Glow(At.X - 12.f, At.Y - 5.f, 24.f, 10.f, 34.f, Hex(0xFFA445, 0.30f * Warm));
			Pen.Rect(At.X - 14.f, At.Y - 6.f, 28.f, 12.f, Hex(0xFFD296, Warm));
		}
		FScreen Screen{ Pen, Time };
		const float Out = Step(Done + 0.7f, Done + 0.1f, Time);
		if (Out > 0.f)
		{
			const float Told = FMath::Clamp((Time - Voice.Delay) / Voice.Seconds, 0.f, 1.f);
			const FLine Lines[] =
			{
				{ 0.10f, 150.f, 128.f, TEXT("STORED MEMORY 0417"), 26.f, 60.f, Dim },
				{ 0.35f, 148.f, 206.f, TEXT("LILY"), 84.f, 16.f },
				{ 0.85f, 152.f, 250.f, TEXT("PLAYED 1,306 TIMES"), 26.f, 60.f, Dim },
			};
			if (Out > 0.5f) for (const FLine& L : Lines) Screen.Type(L);
			const int32 Now = int32(FMath::Clamp(Time - Voice.Delay, 0.f, Voice.Seconds)), All = FMath::RoundToInt(Voice.Seconds);
			const float In = Step(0.6f, 0.9f, Time) * Out;
			Pen.Text(FString::Printf(TEXT("0:%02d"), Now), 1470.f, 128.f, 26.f, EGTFace::Chip, Hex(Lit, In));
			Pen.Text(FString::Printf(TEXT("0:%02d"), All), 1770.f, 128.f, 26.f, EGTFace::Chip, Hex(Dim, In), 1.f);
			Pen.Rect(1470.f, 148.f, 300.f, 2.f, Hex(Dim, 0.5f * In));
			Pen.Rect(1470.f, 146.f, 300.f * Told, 6.f, Hex(Lit, In));
			if (Told > LostFrom)
			{
				// A hole in the recording, and the chip's own words for it.
				const bool bFlag = Told < LostTo + 0.04f;
				Pen.Rect(1470.f + 300.f * LostFrom, 142.f, 300.f * (FMath::Min(Told, LostTo) - LostFrom), 14.f, Hex(0));
				if (bFlag) Pen.Rect(1464.f, 170.f, 184.f, 32.f, Hex(Lit, In));
				Pen.Text(TEXT("SECTOR LOST"), 1470.f, 194.f, 26.f, EGTFace::Chip, bFlag ? Hex(Black, In) : Hex(Dim, In));
			}
		}
		Pen.Scan(-Pen.Over, 0.f, PageW + Pen.Over * 2.f, PageH, 0.24f * Ground);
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
