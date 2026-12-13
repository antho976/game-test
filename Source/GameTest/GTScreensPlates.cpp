#include "GTScreensPen.h"
#include "Async/ParallelFor.h"
#include <atomic>

// The official: a head modelled as a few soft solids, lit once, then cut into lines the way a banknote portrait is.
// Head units: the skull is about 2.3 high, x to the right of the picture, y up, z towards us.

namespace GTPlateArt
{
	using FV = FVector3f;
	constexpr uint32 Ink = 0x0B1D20, Bone = 0xE9E1CB, Gold = 0xD8A23F;
	constexpr int32 PlateW = 512, PlateH = 512;
	constexpr float PixelsPerUnit = 136.f, CentreY = 196.f;		// where the middle of the head lands

	float Ball(const FV& P, const FV& C, const FV& R) { const FV Q = (P - C) / R; const float K0 = Q.Size(), K1 = (Q / R).Size(); return K1 > 1e-5f ? K0 * (K0 - 1.f) / K1 : -FMath::Min(R.X, R.Y); }
	float Rod(const FV& P, const FV& A, const FV& B, float Ra, float Rb)
	{
		const FV D = B - A;
		const float T = FMath::Clamp(FV::DotProduct(P - A, D) / FV::DotProduct(D, D), 0.f, 1.f);
		return (P - A - D * T).Size() - FMath::Lerp(Ra, Rb, T);
	}
	float Join(float A, float B, float K) { const float T = FMath::Clamp(0.5f + 0.5f * (B - A) / K, 0.f, 1.f); return FMath::Lerp(B, A, T) - K * T * (1.f - T); }
	float Cut(float A, float B, float K) { return -Join(-A, B, K); }

	enum EPart { Skin, Hair, Brow, Coat, Eye, Metal, Nothing };
	struct FPose { float Open = 0.f; bool bShut = false; };

	/** Where the hair ends: high over the brow, round behind the ears, low on the neck. */
	float HairLine(const FV& P)
	{
		const float Side = GTInk::Step(0.45f, 0.75f, FMath::Abs(P.X));
		const float Front = 0.66f + 0.10f * GTInk::Step(0.35f, 0.10f, FMath::Abs(P.X - 0.30f)) - 0.42f * Side;
		return FMath::Lerp(-0.86f + 0.16f * Side, Front, GTInk::Step(-0.55f, 0.35f, P.Z));
	}

	float Solid(const FV& P, const FPose& Pose, EPart& Part)
	{
		const float Side = FMath::Abs(P.X);
		const FV M(Side, P.Y, P.Z);		// most of a face is the same on both sides
		const float Drop = Pose.Open * 0.13f;
		float D = Ball(P, FV(0, 0.28f, -0.12f), FV(0.79f, 0.86f, 0.97f));
		D = Join(D, Ball(P, FV(0, -0.28f, 0.16f), FV(0.61f, 0.84f, 0.73f)), 0.22f);
		D = Join(D, Ball(M, FV(0.25f, -0.74f - Drop * 0.7f, 0.16f), FV(0.31f, 0.30f, 0.52f)), 0.18f);
		D = Join(D, Ball(P, FV(0, -0.96f - Drop * 0.85f, 0.56f), FV(0.27f, 0.17f, 0.22f)), 0.20f);
		D = Join(D, Ball(M, FV(0.43f, -0.17f, 0.50f), FV(0.18f, 0.12f, 0.20f)), 0.14f);
		D = Join(D, Rod(P, FV(0, -0.55f, -0.34f), FV(0, -1.7f, -0.38f), 0.50f, 0.52f), 0.14f);
		// The skull under the hair, before anything sticks out of it.
		const float Scalp = D;
		// Brow, sockets, the fold from nose to mouth.
		D = Cut(D, Ball(M, FV(0.29f, 0.02f, 0.93f), FV(0.21f, 0.13f, 0.20f)), 0.12f);
		D = Join(D, Rod(M, FV(0.10f, 0.17f, 0.83f), FV(0.46f, 0.20f, 0.64f), 0.065f, 0.05f), 0.10f);
		D = Cut(D, Rod(M, FV(0.17f, -0.36f, 0.95f), FV(0.32f, -0.66f, 0.82f), 0.030f, 0.034f), 0.07f);
		// Nose.
		D = Join(D, Rod(P, FV(0, 0.14f, 0.85f), FV(0, -0.27f, 1.06f), 0.070f, 0.100f), 0.10f);
		D = Join(D, Ball(M, FV(0.095f, -0.33f, 0.97f), FV(0.075f, 0.065f, 0.10f)), 0.05f);
		D = Cut(D, Ball(M, FV(0.065f, -0.40f, 1.02f), FV(0.035f, 0.030f, 0.06f)), 0.02f);
		// Mouth: two lips and the dark between them.
		D = Join(D, Rod(M, FV(0.f, -0.60f, 0.90f), FV(0.22f, -0.615f, 0.82f), 0.026f, 0.014f), 0.05f);
		D = Join(D, Rod(M, FV(0.f, -0.71f - Drop, 0.89f), FV(0.18f, -0.660f - Drop * 0.6f, 0.82f), 0.040f, 0.020f), 0.06f);
		D = Cut(D, Ball(P, FV(0, -0.647f - Drop * 0.5f, 0.92f), FV(0.215f - Pose.Open * 0.03f, 0.012f + Drop * 0.62f, 0.20f)), 0.018f);
		// Ears.
		const FV E(M.X - 0.80f, M.Y + 0.04f, M.Z + 0.10f);
		float Ear = Ball(FV(E.X - E.Z * -0.35f, E.Y - E.Z * 0.1f, E.Z), FV(0, 0, 0), FV(0.085f, 0.25f, 0.16f));
		Ear = Cut(Ear, Ball(E, FV(0.07f, 0.02f, 0.05f), FV(0.06f, 0.16f, 0.09f)), 0.03f);
		D = Join(D, Ear, 0.04f);
		Part = Skin;
		// Heavy brows.
		const float Brows = Rod(M, FV(0.12f, 0.160f, 0.895f), FV(0.46f, 0.222f, 0.700f), 0.056f, 0.034f);
		if (Brows < D) { D = Brows; Part = Brow; }

		// Cut short at the neck, combed back on top, higher on the side away from the parting.
		const float Line = HairLine(P);
		const float Top = 0.10f * GTInk::Step(0.1f, 0.9f, P.Y) + 0.05f * GTInk::Step(0.5f, 1.0f, P.Y) * GTInk::Step(0.6f, -0.3f, P.X);
		const float Cap = Scalp + 0.02f - (0.045f + Top) * GTInk::Step(Line - 0.05f, Line + 0.16f, P.Y);
		if (P.Y > Line - 0.05f && Cap < D) { D = Cap; Part = Hair; }
		// His own chip, behind the ear. Only seen when he turns away.
		const float Chip = Rod(P, FV(0.585f, -0.06f, -0.60f), FV(0.555f, -0.21f, -0.56f), 0.062f, 0.062f);
		if (Chip < D) { D = Chip; Part = Metal; }
		if (Pose.bShut) { D = Join(D, Ball(M, FV(0.29f, 0.005f, 0.70f), FV(0.165f, 0.135f, 0.165f)), 0.03f); }
		else
		{
			const float Orb = Ball(M, FV(0.29f, 0.01f, 0.69f), FV(0.15f, 0.15f, 0.15f));
			// Lids: a thicker shell, open in a slit.
			const float Slit = FMath::Abs(P.Y - 0.005f + FMath::Square(Side - 0.28f) * 1.5f) - 0.046f;
			const float Lid = FMath::Max(Orb - 0.030f, -Slit);
			if (Orb < D) { D = Orb; Part = Eye; }
			if (Lid < D) { D = Lid; Part = Skin; }
		}
		// A high-collared tunic, closed at the throat.
		const float Round = FMath::Sqrt(P.X * P.X + FMath::Square(P.Z + 0.24f));
		const float CollarTop = -1.28f - 0.17f * GTInk::Step(-0.3f, 0.6f, P.Z);
		float Coat_ = FMath::Max(FMath::Abs(Round - (0.60f + (-1.28f - P.Y) * 0.16f)) - 0.045f, FMath::Max(P.Y - CollarTop, -2.1f - P.Y));
		Coat_ = Join(Coat_, Ball(P, FV(0, -2.62f, -0.28f), FV(1.72f, 0.86f, 0.74f)), 0.14f);
		Coat_ = Cut(Coat_, Rod(P, FV(0, -1.3f, 0.45f), FV(0, -3.f, 0.75f), 0.012f, 0.012f), 0.03f);
		if (Coat_ < D) { D = Coat_; Part = Coat; }
		const float Pin = FMath::Min(Ball(M, FV(0.30f, -1.56f, 0.42f), FV(0.05f, 0.05f, 0.05f)), Ball(P, FV(0.f, -1.92f, 0.49f), FV(0.05f, 0.05f, 0.05f)));
		if (Pin < D) { D = Pin; Part = Metal; }
		return D;
	}

	struct FHit { float Tone = 0.f, Phase = 0.f, Z = -9.f; EPart Part = Nothing; FV At; };

	/** One ray, straight into the picture. Turned: he has his back to us. */
	FHit March(float X, float Y, const FPose& Pose, bool bTurned)
	{
		const float T = bTurned ? -1.f : 1.f;
		auto In = [T](const FV& P) { return FV(P.X * T, P.Y, P.Z * T); };
		FHit Hit;
		EPart Part;
		float Z = 1.25f;
		for (int32 i = 0; i < 90 && Z > -1.2f; ++i)
		{
			const float D = Solid(In(FV(X, Y, Z)), Pose, Part);
			if (D < 0.003f) { Hit.Part = Part; break; }
			Z -= FMath::Max(D * 0.8f, 0.003f);
		}
		if (Hit.Part == Nothing) return Hit;
		const FV P(X, Y, Z);
		EPart Any;
		auto Field = [&](float DX, float DY, float DZ) { return Solid(In(FV(X + DX, Y + DY, Z + DZ)), Pose, Any); };
		constexpr float E = 0.006f;
		const FV N = FV(Field(E, 0, 0) - Field(-E, 0, 0), Field(0, E, 0) - Field(0, -E, 0), Field(0, 0, E) - Field(0, 0, -E)).GetSafeNormal();
		// One high lamp from the left, a weak one from the right, and the dark where surfaces meet.
		const FV Key = FV(-0.62f, 0.58f, 0.58f).GetSafeNormal(), Rim = FV(0.92f, 0.10f, -0.12f).GetSafeNormal();
		float Near = 0.f;
		for (const float R : { 0.06f, 0.14f, 0.28f }) Near += FMath::Clamp((R - Field(N.X * R, N.Y * R, N.Z * R)) / R, 0.f, 1.f);
		float Shadow = 1.f;
		for (float R = 0.05f; R < 1.1f; R += 0.07f) Shadow = FMath::Min(Shadow, FMath::Clamp(9.f * Field(Key.X * R, Key.Y * R, Key.Z * R) / R + 0.35f, 0.f, 1.f));
		const float Lit = FMath::Max(0.f, FV::DotProduct(N, Key)) * Shadow;
		const float Edge = FMath::Pow(FMath::Max(0.f, FV::DotProduct(N, Rim)), 1.6f);
		const FV Half = (Key + FV(0, 0, 1)).GetSafeNormal();
		const float Shine = FMath::Pow(FMath::Max(0.f, FV::DotProduct(N, Half)), Hit.Part == Hair ? 14.f : 22.f) * Shadow;
		const float Close = 1.f - 0.30f * Near;
		const FV L = In(P);
		Hit.Z = Z; Hit.At = L;
		switch (Hit.Part)
		{
		case Skin: Hit.Tone = (0.05f + 0.92f * Lit + 0.30f * Edge + 0.20f * Shine) * Close; break;
		case Brow: Hit.Tone = 0.16f + 0.2f * Edge; break;
		case Hair: Hit.Tone = (0.10f + 0.50f * Lit + 0.34f * Edge + 0.45f * Shine) * Close; break;
		case Coat: Hit.Tone = (0.02f + 0.20f * Lit + 0.20f * Edge) * Close; break;
		case Eye:
		{
			const float Pupil = FMath::Sqrt(FMath::Square(FMath::Abs(L.X) - 0.285f) + FMath::Square(L.Y - 0.012f));
			const float Glint = FMath::Sqrt(FMath::Square(X + FMath::Sign(-X) * 0.285f + 0.022f) + FMath::Square(L.Y - 0.034f));
			Hit.Tone = Glint < 0.016f ? 1.f : Pupil < 0.064f ? 0.f : 0.92f - 0.5f * GTInk::Step(0.02f, 0.06f, L.Y);
			break;
		}
		default: Hit.Tone = 1.f;
		}
		// The cut of the lines: level around the form on skin and cloth, combed out from the crown on hair.
		if (Hit.Part == Hair)
		{
			const FV Crown = FV(0.10f, 0.62f, -0.78f).GetSafeNormal(), Right = FV(1, 0, 0.13f).GetSafeNormal(), Up = FV::CrossProduct(Crown, Right);
			const FV Q = (L - FV(0, 0.28f, -0.12f)).GetSafeNormal();
			const float Out = FMath::Acos(FMath::Clamp(FV::DotProduct(Q, Crown), -1.f, 1.f));
			Hit.Phase = (FMath::Atan2(FV::DotProduct(Q, Up), FV::DotProduct(Q, Right)) / UE_TWO_PI + 0.30f * FMath::Exp(-Out * 1.1f)) * 86.f;
		}
		else Hit.Phase = (Y + 0.20f * Z) * (Hit.Part == Coat ? 21.f : 24.f);
		return Hit;
	}

	void Engrave(FGTImage& Out, const FPose& Pose, bool bTurned)
	{
		Out.Size(PlateW, PlateH);
		TArray<FHit> Hits;
		Hits.SetNum(PlateW * PlateH);
		ParallelFor(PlateH, [&](int32 Y)
		{
			for (int32 X = 0; X < PlateW; ++X) Hits[Y * PlateW + X] = March((X + 0.5f - PlateW * 0.5f) / PixelsPerUnit, (CentreY - Y - 0.5f) / PixelsPerUnit, Pose, bTurned);
		});
		const FColor Dark(Ink), Light(Bone), Bright(Gold);
		const float Wrap = 86.f;
		ParallelFor(PlateH, [&](int32 Y)
		{
			for (int32 X = 0; X < PlateW; ++X)
			{
				auto Get = [&](int32 DX, int32 DY) -> const FHit& { return Hits[FMath::Clamp(Y + DY, 0, PlateH - 1) * PlateW + FMath::Clamp(X + DX, 0, PlateW - 1)]; };
				const FHit& Hit = Get(0, 0);
				// Soft edge: how much of the neighbourhood he covers.
				float Cover = 0.f;
				for (int32 j = -1; j <= 1; ++j) for (int32 i = -1; i <= 1; ++i) if (Get(i, j).Part != Nothing) Cover += 1.f / 9.f;
				if (Cover <= 0.f) continue;
				float On = 0.f;
				if (Hit.Part != Nothing)
				{
					auto Slope = [&](int32 DX, int32 DY)
					{
						const FHit& A = Get(DX, DY);
						if (A.Part != Hit.Part) return 0.f;
						float D = A.Phase - Hit.Phase;
						if (Hit.Part == Hair) D -= Wrap * FMath::RoundToFloat(D / Wrap);
						return D;
					};
					const float GX = FMath::Max(FMath::Abs(Slope(1, 0)), FMath::Abs(Slope(-1, 0))), GY = FMath::Max(FMath::Abs(Slope(0, 1)), FMath::Abs(Slope(0, -1)));
					const float PerPixel = FMath::Clamp(FMath::Sqrt(GX * GX + GY * GY), 0.02f, 1.f);
					const float Wide = FMath::Clamp(FMath::Pow(FMath::Clamp(Hit.Tone, 0.f, 1.f), 0.80f) * 0.98f, 0.f, 0.96f);
					const float Off = FMath::Abs(FMath::Frac(Hit.Phase) - 0.5f);
					On = FMath::Clamp((Wide * 0.5f - Off) / PerPixel + 0.5f, 0.f, 1.f) * FMath::Clamp(Wide * 12.f, 0.f, 1.f);
					// Too fine to cut: an even tone instead.
					On = FMath::Lerp(On, Wide, GTInk::Step(0.38f, 0.75f, PerPixel));
					if (Hit.Part == Eye || Hit.Part == Metal) On = FMath::Clamp(Hit.Tone, 0.f, 1.f);
				}
				const FColor& Top = Hit.Part == Metal ? Bright : Light;
				auto Mix = [On](uint8 A, uint8 B) { return uint8(FMath::RoundToInt(FMath::Lerp(float(A), float(B), On))); };
				Out.Pixels[Y * PlateW + X] = FColor(Mix(Dark.R, Top.R), Mix(Dark.G, Top.G), Mix(Dark.B, Top.B), uint8(Cover * 255.f));
			}
		});
	}

	/** Lathe work: many waves wound round a circle, each a little behind the last. */
	void Wind(FGTImage& Out)
	{
		constexpr int32 N = 512;
		Out.Size(N, N);
		TArray<float> Sum;
		Sum.SetNumZeroed(N * N);
		for (int32 Ring = 0; Ring < 3; ++Ring)
		{
			const float Mid = Ring == 0 ? 0.80f : Ring == 1 ? 0.62f : 0.93f, Swing = Ring == 0 ? 0.115f : Ring == 1 ? 0.080f : 0.030f;
			const int32 Waves = Ring == 0 ? 12 : Ring == 1 ? 18 : 36, Threads = Ring == 2 ? 4 : 10;
			for (int32 T = 0; T < Threads; ++T)
			{
				const int32 Steps = 9000;
				for (int32 i = 0; i < Steps; ++i)
				{
					const float A = UE_TWO_PI * i / Steps;
					const float R = (Mid + Swing * FMath::Sin(A * Waves + UE_TWO_PI * T / Threads)) * N * 0.5f;
					const float X = N * 0.5f + R * FMath::Cos(A) - 0.5f, Y = N * 0.5f + R * FMath::Sin(A) - 0.5f;
					const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y);
					for (int32 k = 0; k < 4; ++k)
					{
						const int32 U = X0 + (k & 1), V = Y0 + (k >> 1);
						if (U >= 0 && V >= 0 && U < N && V < N) { float& At = Sum[V * N + U]; At = FMath::Max(At, (1.f - FMath::Abs(X - U)) * (1.f - FMath::Abs(Y - V))); }
					}
				}
			}
		}
		for (int32 i = 0; i < N * N; ++i) Out.Pixels[i] = FColor(255, 255, 255, uint8(FMath::Clamp(Sum[i] * 1.15f, 0.f, 1.f) * 255.f));
	}
}

static std::atomic<bool> PlatesMade{ false };
bool GTPlatesReady() { return PlatesMade; }

const FGTPlates& GTPlates()
{
	using namespace GTPlateArt;
	static const FGTPlates* const Made = []
	{
		FGTPlates* P = new FGTPlates;
		for (int32 i = 0; i < FGTPlates::Mouths; ++i) Engrave(P->Talk[i], { float(i) / (FGTPlates::Mouths - 1), false }, false);
		Engrave(P->Blink, { 0.f, true }, false);
		Engrave(P->Away, {}, true);
		Wind(P->Rosette);
		PlatesMade = true;
		return P;
	}();
	return *Made;
}
