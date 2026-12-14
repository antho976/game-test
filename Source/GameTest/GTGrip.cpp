#include "GTGrip.h"

#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarGrip(TEXT("gt.Grip"), 1, TEXT("1: his fingers close until they touch the pistol."));

namespace
{
	// Half of how thick a finger is at each joint and at the tip, how long the last bone is, and the line each joint bends around, measured on his hands.
	constexpr float Thick[4] = { 0.95f, 0.88f, 0.80f, 0.70f };
	constexpr float TipLong[4] = { 2.0f, 2.2f, 2.1f, 1.7f };
	constexpr float Most[3] = { 42.f, 62.f, 48.f };
	const FVector Axis[4][3] = {
		{ { -0.04, 0.26, -0.97 }, { -0.10, 0.24, -0.97 }, { -0.11, 0.23, -0.97 } }, { { -0.11, 0.10, -0.99 }, { -0.14, 0.05, -0.99 }, { -0.14, 0.04, -0.99 } },
		{ { -0.28, 0.00, -0.96 }, { -0.25, -0.12, -0.96 }, { -0.24, -0.14, -0.96 } }, { { -0.39, -0.14, -0.91 }, { -0.32, -0.27, -0.91 }, { -0.30, -0.29, -0.91 } } };

	FTransform InMesh(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
	{
		FTransform Out = FTransform::Identity;
		for (; Bone != INDEX_NONE; Bone = Pose.GetParentBoneIndex(Bone)) Out = Out * Pose[Bone];
		return Out;
	}

	/** How far a point in the space of the pistol is from its grip, which leans back and has round edges. */
	float FromGrip(const FVector& P, float Thin)
	{
		const float Z = float(P.Z);
		const float Front = Z > -1.f ? FMath::GetMappedRangeValueClamped(FVector2f(-1.f, 1.8f), FVector2f(-0.4f, 0.3f), Z) : FMath::GetMappedRangeValueClamped(FVector2f(-6.6f, -1.f), FVector2f(-1.4f, -0.4f), Z);
		const float Rear = FMath::GetMappedRangeValueClamped(FVector2f(-6.6f, 1.4f), FVector2f(-6.4f, -5.3f), Z);
		const FVector3f D(FMath::Max(float(P.X) - Front, Rear - float(P.X)) + Thin, FMath::Abs(float(P.Y)) - 1.45f + Thin, FMath::Max(Z - 3.6f, -6.8f - Z));
		constexpr float Round = 0.58f;
		const FVector3f Out(FMath::Max(D.X + Round, 0.f), FMath::Max(D.Y + Round, 0.f), FMath::Max(D.Z + Round, 0.f));
		return Out.Size() + FMath::Min(FMath::Max3(D.X, D.Y, D.Z) + Round, 0.f) - Round;
	}

	struct FBit { FVector A, B; float R; };
}

const FTransform& FGTFingers::GunInHand() { static const FTransform At = FTransform(FRotator(0, 90, 0)) * FTransform(FRotator(0, 90, 0), FVector(-7, 2, 0)); return At; }
// Its foot rests in his palm and it stands straight out of the hand, as it goes in: the fingers close along its front, and never open for it.
const FTransform& FGTFingers::MagazineInHand() { static const FTransform At(FQuat(0.68f, -0.02f, -0.06f, 0.73f).GetNormalized(), FVector(12.6f, -8.8f, 1.15f)); return At; }

void FGTFingers::Cache(const FBoneContainer& Bones)
{
	static const TCHAR* const Names[4] = { TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };
	for (int32 s = 0; s < 2; ++s) for (int32 f = 0; f < 4; ++f) for (int32 j = 0; j < 3; ++j)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(FName(*FString::Printf(TEXT("%s_0%d_%s"), Names[f], j + 1, s ? TEXT("r") : TEXT("l"))));
		Joint[s][f][j] = Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	}
}

void FGTFingers::CloseOne(FCompactPose& Pose, int32 Side, int32 Finger, float Much, TFunctionRef<float(const FVector&)> Away, bool bMayOpen) const
{
	const FCompactPoseBoneIndex* J = Joint[Side][Finger];
	if (Much < 0.01f || J[0] == INDEX_NONE || J[1] == INDEX_NONE || J[2] == INDEX_NONE) return;
	const FTransform Root = InMesh(Pose, Pose.GetParentBoneIndex(J[0]));
	const FTransform Was[3] = { Pose[J[0]], Pose[J[1]], Pose[J[2]] };
	const FVector Tip((Side ? -1.f : 1.f) * TipLong[Finger], 0, 0);
	float Angle[3] = { 0.f, 0.f, 0.f };
	auto Bent = [&](int32 i, float By) { FTransform T = Was[i]; T.SetRotation(T.GetRotation() * FQuat(Axis[Finger][i].GetSafeNormal(), FMath::DegreesToRadians(By))); return T; };
	// The room left between this finger and the thing, from joint i outwards.
	auto Room = [&](int32 i)
	{
		FTransform At = Root;
		FVector Last = FVector::ZeroVector;
		float Least = 100.f;
		for (int32 k = 0; k < 4; ++k)
		{
			FVector Here;
			if (k < 3) { At = Bent(k, Angle[k]) * At; Here = At.GetLocation(); } else Here = At.TransformPosition(Tip);
			if (k > i) for (const float Part : { 0.35f, 0.7f, 1.f }) Least = FMath::Min(Least, Away(FMath::Lerp(Last, Here, Part)) - FMath::Lerp(Thick[k - 1], Thick[k], Part));
			Last = Here;
		}
		return Least;
	};
	for (int32 i = 0; i < 3; ++i)
	{
		const bool bInside = Room(i) < 0.f;
		if (bInside && !bMayOpen) continue;
		const float To = bInside ? -24.f : Most[i], Pace = bInside ? -4.f : 4.f;
		float Free = 0.f, Met = 0.f;
		bool bMet = false;
		for (float A = Pace; FMath::Abs(A) <= FMath::Abs(To) && !bMet; A += Pace)
		{
			Angle[i] = A;
			bMet = (Room(i) < 0.f) != bInside;
			(bMet ? Met : Free) = A;
		}
		// Nothing there to hold: a loose hand, not a fist.
		if (!bMet) { Angle[i] = bInside ? To : To * 0.45f; continue; }
		for (int32 n = 0; n < 4; ++n) { Angle[i] = 0.5f * (Free + Met); ((Room(i) < 0.f) != bInside ? Met : Free) = Angle[i]; }
		Angle[i] = bInside ? Met : Free;
	}
	for (int32 i = 0; i < 3; ++i) Pose[J[i]].SetRotation(Bent(i, Angle[i] * Much).GetRotation().GetNormalized());
}

void FGTFingers::Close(FCompactPose& Pose, FCompactPoseBoneIndex LeftHand, FCompactPoseBoneIndex RightHand, float Right, float Left, float Magazine) const
{
	if (!CVarGrip.GetValueOnAnyThread() || LeftHand == INDEX_NONE || RightHand == INDEX_NONE) return;
	const FTransform RightAt = InMesh(Pose, RightHand), Gun = GunInHand() * RightAt;
	// The forefinger of the right hand stays at the trigger.
	for (int32 f = 1; f < 4; ++f) CloseOne(Pose, 1, f, Right, [&Gun](const FVector& P) { return FromGrip(Gun.InverseTransformPositionNoScale(P), 0.f); });
	if (Magazine > 0.01f)
	{
		const FTransform Held = MagazineInHand() * InMesh(Pose, LeftHand);
		for (int32 f = 0; f < 4; ++f) CloseOne(Pose, 0, f, Magazine, [&Held](const FVector& P) { return FromGrip(Held.InverseTransformPositionNoScale(P), 0.4f); }, false);
		return;
	}
	if (Left < 0.01f) return;
	TArray<FBit, TInlineAllocator<16>> Bits;
	for (int32 f = 0; f < 4; ++f)
	{
		if (Joint[1][f][0] == INDEX_NONE || Joint[1][f][1] == INDEX_NONE || Joint[1][f][2] == INDEX_NONE) return;
		const FTransform C = InMesh(Pose, Joint[1][f][2]);
		const FVector A = InMesh(Pose, Joint[1][f][0]).GetLocation(), B = InMesh(Pose, Joint[1][f][1]).GetLocation();
		Bits.Append({ { RightAt.GetLocation(), A, 1.2f }, { A, B, Thick[0] }, { B, C.GetLocation(), Thick[1] }, { C.GetLocation(), C.TransformPosition(FVector(-TipLong[f], 0, 0)), Thick[2] } });
	}
	for (int32 f = 0; f < 4; ++f) CloseOne(Pose, 0, f, Left, [&](const FVector& P)
	{
		float Least = FromGrip(Gun.InverseTransformPositionNoScale(P), 0.f);
		for (const FBit& One : Bits) Least = FMath::Min(Least, float(FMath::PointDistToSegment(P, One.A, One.B)) - One.R);
		return Least;
	});
}
