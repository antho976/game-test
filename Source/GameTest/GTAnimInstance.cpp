#include "GTAnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GTActs.h"
#include "GTCharacter.h"
#include "GTFace.h"
#include "GTScene.h"
#include "TwoBoneIK.h"
#include "UObject/ConstructorHelpers.h"

// The walk clips cover 300 cm a second at normal speed; the standing blend space goes on to a 600 cm/s jog.
static constexpr float WalkClipSpeed = 300.f;
static constexpr float SprintClipSpeed = 500.f, StrollClipSpeed = 185.f;
static TAutoConsoleVariable<int32> CVarMotion(TEXT("gt.Motion"), 1, TEXT("1: standing, walking and running as made from a description with Kimodo. 0: the older clips, to compare."));

static TAutoConsoleVariable<float> CVarUpright(TEXT("gt.HeadUpright"), 0.75f, TEXT("How much of a lasting sideways tilt is taken out of an acted head. 0: as acted."));
static TAutoConsoleVariable<int32> CVarHeadLog(TEXT("gt.HeadLog"), 0, TEXT("1: writes where his head is told to look."));
static TAutoConsoleVariable<float> CVarSteer(TEXT("gt.SteerHead"), 0.7f, TEXT("How much of the way an acted head is turned to whoever is looked at. 0: only the clip. 1: all the way."));

static TAutoConsoleVariable<float> CVarLiven(TEXT("gt.Liven"), 1.f, TEXT("How much back, chest and collarbones go along in long acted takes. 0: only the clip."));

/** Starts slowly and stops slowly. FInterpTo starts at full speed, and on a cut that looks like a jerk. */
static void EaseTo(float& At, float& Rate, float Want, float DeltaSeconds, float Within) { if (DeltaSeconds > 0.f) FMath::CriticallyDampedSmoothing(At, Rate, Want, 0.f, DeltaSeconds, Within); }

// ---------------------------------------------------------------- upper body

void FAnimNode_GTUpperBody::Initialize_AnyThread(const FAnimationInitializeContext& Context)
{
	FAnimNode_Base::Initialize_AnyThread(Context);
	Legs.Initialize(Context);
	Aim.Initialize(Context);
	Weight.Reset();
	Context.AnimInstanceProxy->RegisterSlotNodeWithAnimInstance(SlotName);
}

void FAnimNode_GTUpperBody::CacheBones_AnyThread(const FAnimationCacheBonesContext& Context)
{
	Legs.CacheBones(Context);
	Aim.CacheBones(Context);

	const FBoneContainer& Bones = Context.AnimInstanceProxy->GetRequiredBones();
	auto Find = [&Bones](const TCHAR* Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(Name);
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	};
	Spine = Find(TEXT("spine_01"));
	Bend.Reset();
	for (const TCHAR* Name : { TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04") })
	{
		if (const FCompactPoseBoneIndex Bone = Find(Name); Bone != INDEX_NONE) Bend.Add(Bone);
	}
	Neck.Reset();
	for (const TCHAR* Name : { TEXT("neck_01"), TEXT("neck_02"), TEXT("head") })
	{
		if (const FCompactPoseBoneIndex Bone = Find(Name); Bone != INDEX_NONE) Neck.Add(Bone);
	}
	Collar[0] = Find(TEXT("clavicle_l"));
	Collar[1] = Find(TEXT("clavicle_r"));
	bLivened = false;
	HeadRest = FQuat::Identity;
	if (!Neck.IsEmpty()) for (FCompactPoseBoneIndex Bone = Neck.Last(); Bone != INDEX_NONE; Bone = Bones.GetParentBoneIndex(Bone)) HeadRest = Bones.GetRefPoseTransform(Bone).GetRotation() * HeadRest;
	static const TCHAR* const ArmNames[2][3] = { { TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l") }, { TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r") } };
	for (int32 s = 0; s < 2; ++s) for (int32 i = 0; i < 3; ++i) Arm[s][i] = Find(ArmNames[s][i]);
	IsUpper.Init(false, Bones.GetCompactPoseNumBones());
	Grasp.Cache(Bones);
	Fingers.Reset();
	if (const FCompactPoseBoneIndex Hand = Arm[1][2]; Hand != INDEX_NONE)
	{
		TArray<bool> InHand;
		InHand.Init(false, IsUpper.Num());
		for (FCompactPoseBoneIndex Bone(Hand.GetInt() + 1); Bone < IsUpper.Num(); ++Bone)
		{
			const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
			if (Parent != Hand && !InHand[Parent.GetInt()]) continue;
			InHand[Bone.GetInt()] = true;
			Fingers.Add(Bone);
		}
	}
	if (Spine == INDEX_NONE) return;
	for (FCompactPoseBoneIndex Bone(Spine.GetInt()); Bone < IsUpper.Num(); ++Bone)
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		IsUpper[Bone.GetInt()] = Bone == Spine || (Parent != INDEX_NONE && IsUpper[Parent.GetInt()]);
	}
}

void FAnimNode_GTUpperBody::Update_AnyThread(const FAnimationUpdateContext& Context)
{
	FAnimInstanceProxy* Proxy = Context.AnimInstanceProxy;
	StepTime = Context.GetDeltaTime();
	Proxy->GetSlotWeight(SlotName, Weight.SlotNodeWeight, Weight.SourceWeight, Weight.TotalNodeWeight);
	Proxy->UpdateSlotNodeWeight(SlotName, Weight.SlotNodeWeight, Context.GetFinalBlendWeight());
	Legs.Update(Context);
	if (const float Used = FMath::Max3(AimAlpha, GripAlpha, HoldClose); Used > ZERO_ANIMWEIGHT_THRESH) Aim.Update(Context.FractionalWeight(Used));
}

static FQuat MeshRotation(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
{
	FQuat Out = FQuat::Identity;
	for (; Bone != INDEX_NONE; Bone = Pose.GetParentBoneIndex(Bone)) Out = Pose[Bone].GetRotation() * Out;
	return Out;
}

void FAnimNode_GTUpperBody::BlendUpper(FCompactPose& Base, const FCompactPose& Over, float UpperAlpha, float LegsAlpha) const
{
	if (Spine == INDEX_NONE || Base.GetNumBones() != IsUpper.Num()) return;
	const FQuat SpineFacing = MeshRotation(Over, Spine);
	for (const FCompactPoseBoneIndex Bone : Base.ForEachBoneIndex())
	{
		const float Alpha = IsUpper[Bone.GetInt()] ? UpperAlpha : LegsAlpha;
		if (Alpha > ZERO_ANIMWEIGHT_THRESH && Bone != Spine) Base[Bone].BlendWith(Over[Bone], Alpha);
	}
	// The chest keeps the direction it has in the move, whatever the hips are doing under it.
	const FQuat Local = MeshRotation(Base, Base.GetParentBoneIndex(Spine)).Inverse() * SpineFacing;
	Base[Spine].SetRotation(FQuat::Slerp(Base[Spine].GetRotation(), Local, UpperAlpha).GetNormalized());
}

void FAnimNode_GTUpperBody::Pitch(FCompactPose& Pose, float Degrees) const
{
	if (Bend.IsEmpty() || FMath::IsNearlyZero(Degrees, 0.1f)) return;
	// In the mesh, forward is +Y.
	const float Angle = FMath::DegreesToRadians(Degrees / Bend.Num());
	const FQuat Tilt = FQuat::FindBetweenNormals(FVector::YAxisVector, FVector(0, FMath::Cos(Angle), FMath::Sin(Angle)));
	for (const FCompactPoseBoneIndex Bone : Bend)
	{
		const FQuat Parent = MeshRotation(Pose, Pose.GetParentBoneIndex(Bone));
		Pose[Bone].SetRotation((Parent.Inverse() * Tilt * Parent * Pose[Bone].GetRotation()).GetNormalized());
	}
}

static FTransform MeshPlace(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
{
	FTransform Out = FTransform::Identity;
	for (; Bone != INDEX_NONE; Bone = Pose.GetParentBoneIndex(Bone)) Out = Out * Pose[Bone];
	return Out;
}

void FAnimNode_GTUpperBody::SteerAround(FCompactPose& Pose)
{
	if (Neck.Num() < 3 || SteerHead < 0.005f) { bSteered = bLivened = false; return; }
	// Where the clip itself points the head. Averaged over a moment, so that its nods and small turns stay.
	const FVector Ahead = (MeshRotation(Pose, Neck.Last()) * HeadRest.Inverse()).RotateVector(FVector::YAxisVector);
	const FVector2f Own(FMath::RadiansToDegrees(FMath::Atan2(-Ahead.X, Ahead.Y)), FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Ahead.Z, -1.0, 1.0))));
	const FVector Aside = (MeshRotation(Pose, Neck.Last()) * HeadRest.Inverse()).RotateVector(FVector::XAxisVector);
	const float Lean = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Aside.Z, -1.0, 1.0)));
	if (!bSteered) { HeadOwn = Own; HeadLean = Lean; HeadAdd = FVector2f::ZeroVector; bSteered = true; }
	else { HeadOwn += (Own - HeadOwn) * (1.f - FMath::Exp(-StepTime / 0.4f)); HeadLean += (Lean - HeadLean) * (1.f - FMath::Exp(-StepTime / 0.6f)); }
	// A head that stays tilted for a whole line looks odd: what lasts is mostly taken out, what comes and goes is acted.
	const float Upright = CVarUpright.GetValueOnAnyThread() * HeadLean;
	// The eyes do the rest of the way.
	const float Hold = CVarSteer.GetValueOnAnyThread();
	const FVector2f Want(FMath::Clamp((LookYaw * 0.75f - HeadOwn.X) * Hold, -35.f, 35.f), FMath::Clamp((LookPitch * 0.6f - HeadOwn.Y) * Hold, -12.f, 12.f));
	HeadAdd = FVector2f(FMath::Vector2DInterpTo(FVector2D(HeadAdd), FVector2D(Want), StepTime, 6.f));
	LivenTorso(Pose, HeadAdd);
	// The top of the neck turns most.
	static constexpr float Share[3] = { 0.2f, 0.3f, 0.5f };
	const FVector2f Left = HeadAdd - ChestAdd;
	for (int32 i = 0; i < 3; ++i)
	{
		const float Part = Share[i] * SteerHead;
		const FQuat Turn(FVector::ZAxisVector, FMath::DegreesToRadians((Left.X + NodOnly.X * 0.5f) * Part));
		const FQuat Tip = FQuat(FVector::XAxisVector, FMath::DegreesToRadians((Left.Y + NodOnly.Y * 0.5f) * Part)) * FQuat(FVector::YAxisVector, FMath::DegreesToRadians((NodOnly.Z * 0.5f + Upright) * Part));
		const FQuat Parent = MeshRotation(Pose, Pose.GetParentBoneIndex(Neck[i]));
		Pose[Neck[i]].SetRotation((Parent.Inverse() * Turn * Tip * Parent * Pose[Neck[i]].GetRotation()).GetNormalized());
	}
}

void FAnimNode_GTUpperBody::ArmTo(FCompactPose& Pose, int32 Side, const FTransform& Goal) const
{
	const FCompactPoseBoneIndex Upper = Arm[Side][0], Lower = Arm[Side][1], Hand = Arm[Side][2];
	const FTransform Shoulder = MeshPlace(Pose, Upper), Elbow = MeshPlace(Pose, Lower), Wrist = MeshPlace(Pose, Hand);
	FVector NewElbow, NewWrist;
	AnimationCore::SolveTwoBoneIK(Shoulder.GetLocation(), Elbow.GetLocation(), Wrist.GetLocation(), Elbow.GetLocation(), Goal.GetLocation(), NewElbow, NewWrist, false, 1.0, 1.0);
	const FQuat Swing = FQuat::FindBetweenVectors(Elbow.GetLocation() - Shoulder.GetLocation(), NewElbow - Shoulder.GetLocation());
	const FQuat UpperNow = Swing * Shoulder.GetRotation();
	const FQuat LowerNow = FQuat::FindBetweenVectors(Swing.RotateVector(Wrist.GetLocation() - Elbow.GetLocation()), NewWrist - NewElbow) * Swing * Elbow.GetRotation();
	Pose[Upper].SetRotation((MeshRotation(Pose, Pose.GetParentBoneIndex(Upper)).Inverse() * UpperNow).GetNormalized());
	Pose[Lower].SetRotation((UpperNow.Inverse() * LowerNow).GetNormalized());
	Pose[Hand].SetRotation((LowerNow.Inverse() * Goal.GetRotation()).GetNormalized());
}

void FAnimNode_GTUpperBody::LivenTorso(FCompactPose& Pose, const FVector2f& HeadTurned)
{
	const float Much = CVarLiven.GetValueOnAnyThread() * SteerHead * LivenMore;
	if (Bend.Num() < 3 || Spine == INDEX_NONE || Collar[0] == INDEX_NONE || Collar[1] == INDEX_NONE || Arm[0][2] == INDEX_NONE || Arm[1][2] == INDEX_NONE) return;
	const FCompactPoseBoneIndex Back[4] = { Spine, Bend[0], Bend[1], Bend[2] };
	const FTransform Hands[2] = { MeshPlace(Pose, Arm[0][2]), MeshPlace(Pose, Arm[1][2]) };
	if (!bLivened)
	{
		for (int32 i = 0; i < 4; ++i) SlowBack[i] = Pose[Back[i]].GetRotation();
		for (int32 s = 0; s < 2; ++s) { SlowCollar[s] = Pose[Collar[s]].GetRotation(); SlowHand[s] = Hands[s].GetLocation(); CollarAdd[s] = CollarRate[s] = FVector2f::ZeroVector; }
		ChestAdd = ChestRate = FVector2f::ZeroVector;
		bLivened = true;
	}
	const float Follow = 1.f - FMath::Exp(-StepTime / 2.5f);
	// The take moves back and shoulders the right way at the right moment, only too little to be seen through a coat.
	auto More = [Follow, Much](FQuat& Slow, const FQuat& Own, float Gain)
	{
		Slow = FQuat::Slerp(Slow, Own, Follow).GetNormalized();
		FQuat Off = Slow.Inverse() * Own;
		Off.EnforceShortestArcWith(FQuat::Identity);
		FVector Axis; double Angle;
		Off.ToAxisAndAngle(Axis, Angle);
		// Soft at the end: a big lean of the take stays what it was.
		const double Most = FMath::DegreesToRadians(5.0);
		return (Own * FQuat(Axis, Most * FMath::Tanh(Angle * Gain * Much / Most))).GetNormalized();
	};
	for (int32 i = 0; i < 4; ++i) Pose[Back[i]].SetRotation(More(SlowBack[i], Pose[Back[i]].GetRotation(), i == 0 ? 0.5f : 1.2f));
	for (int32 s = 0; s < 2; ++s) Pose[Collar[s]].SetRotation(More(SlowCollar[s], Pose[Collar[s]].GetRotation(), 1.f));
	// Nobody turns to someone with the neck alone: a third of it is the chest, and it comes a little later.
	EaseTo(ChestAdd.X, ChestRate.X, HeadTurned.X * 0.34f * Much, StepTime, 0.38f);
	EaseTo(ChestAdd.Y, ChestRate.Y, HeadTurned.Y * 0.2f * Much, StepTime, 0.38f);
	for (const FCompactPoseBoneIndex Bone : Bend)
	{
		const FQuat Parent = MeshRotation(Pose, Pose.GetParentBoneIndex(Bone));
		const FQuat Add = FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(ChestAdd.X / Bend.Num())) * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(ChestAdd.Y / Bend.Num()));
		Pose[Bone].SetRotation((Parent.Inverse() * Add * Parent * Pose[Bone].GetRotation()).GetNormalized());
	}
	// A hand that goes up or out takes its shoulder along.
	for (int32 s = 0; s < 2; ++s)
	{
		const FVector Off = Hands[s].GetLocation() - SlowHand[s];
		SlowHand[s] += Off * Follow;
		EaseTo(CollarAdd[s].X, CollarRate[s].X, FMath::Clamp(float(Off.Z) * 0.55f, -3.f, 9.f) * Much, StepTime, 0.16f);
		EaseTo(CollarAdd[s].Y, CollarRate[s].Y, FMath::Clamp(float(Off.Y) * 0.4f, -5.f, 7.f) * Much, StepTime, 0.16f);
		// In the mesh, forward is +Y and his left is +X. Up for the left one is a turn the other way round than for the right one.
		const float Way = s == 0 ? -1.f : 1.f;
		const FQuat Add = FQuat(FVector::YAxisVector, FMath::DegreesToRadians(CollarAdd[s].X * Way)) * FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(CollarAdd[s].Y * -Way));
		const FQuat Parent = MeshRotation(Pose, Pose.GetParentBoneIndex(Collar[s]));
		Pose[Collar[s]].SetRotation((Parent.Inverse() * Add * Parent * Pose[Collar[s]].GetRotation()).GetNormalized());
	}
	for (int32 s = 0; s < 2; ++s) ArmTo(Pose, s, Hands[s]);
}

void FAnimNode_GTUpperBody::LookAround(FCompactPose& Pose)
{
	SteerAround(Pose);
	if (Neck.IsEmpty() || (FMath::Abs(LookYaw + NodOnly.X) < 0.05f && FMath::Abs(LookPitch + NodOnly.Y) < 0.05f && FMath::Abs(LookRoll) < 0.05f)) return;
	// In the mesh, forward is +Y and up is +Z. The turn is shared along the neck.
	const float Share = (1.f - SteerHead) / Neck.Num();
	const FQuat Turn = FQuat(FVector::ZAxisVector, FMath::DegreesToRadians((LookYaw + NodOnly.X) * Share));
	const FQuat Nod = FQuat(FVector::XAxisVector, FMath::DegreesToRadians((LookPitch + NodOnly.Y) * Share)) * FQuat(FVector::YAxisVector, FMath::DegreesToRadians(LookRoll * Share));
	for (const FCompactPoseBoneIndex Bone : Neck)
	{
		const FQuat Parent = MeshRotation(Pose, Pose.GetParentBoneIndex(Bone));
		Pose[Bone].SetRotation((Parent.Inverse() * Turn * Nod * Parent * Pose[Bone].GetRotation()).GetNormalized());
	}
}

void FAnimNode_GTUpperBody::ReachWith(FCompactPose& Pose, int32 Side) const
{
	const float Alpha = HandAlpha[Side];
	const FCompactPoseBoneIndex Upper = Arm[Side][0], Lower = Arm[Side][1], Hand = Arm[Side][2];
	if (Alpha < 0.01f || Upper == INDEX_NONE || Lower == INDEX_NONE || Hand == INDEX_NONE) return;
	const FTransform Shoulder = MeshPlace(Pose, Upper), Elbow = MeshPlace(Pose, Lower), Wrist = MeshPlace(Pose, Hand);
	const FVector Reach = HandAt[Side] - Shoulder.GetLocation();
	const FVector Pole = Elbow.GetLocation() + FVector(Side == 1 ? -22.f : 22.f, -18.f, -40.f);
	const bool bGrip = bGripPoint && (Side == 1 || bGripBoth);
	const float Turned = HoldTurn * Alpha;
	FQuat UpperNow = Shoulder.GetRotation(), LowerNow = Elbow.GetRotation(), HandNow = Wrist.GetRotation();
	// The hand turns with the arm, which moves the point it closes on, so that is worked out again a few times.
	for (int32 Pass = 0; Pass < (bGrip ? 5 : 1); ++Pass)
	{
		// Otherwise the fingers get there, so the wrist stops a little short.
		const FVector Short = bGrip ? HandNow.RotateVector(Side == 1 ? FGTAct::Grip : -FGTAct::Grip) : Reach.GetSafeNormal() * 9.f;
		const FVector Goal = FMath::Lerp(Wrist.GetLocation(), HandAt[Side] - Short, Alpha);
		FVector NewElbow, NewWrist;
		AnimationCore::SolveTwoBoneIK(Shoulder.GetLocation(), Elbow.GetLocation(), Wrist.GetLocation(), Pole, Goal, NewElbow, NewWrist, false, 1.0, 1.0);
		const FQuat SwingUpper = FQuat::FindBetweenVectors(Elbow.GetLocation() - Shoulder.GetLocation(), NewElbow - Shoulder.GetLocation());
		UpperNow = SwingUpper * Shoulder.GetRotation();
		const FVector Fore = SwingUpper.RotateVector(Wrist.GetLocation() - Elbow.GetLocation());
		LowerNow = FQuat::FindBetweenVectors(Fore, NewWrist - NewElbow) * SwingUpper * Elbow.GetRotation();
		HandNow = LowerNow * Elbow.GetRotation().Inverse() * Wrist.GetRotation();
		if (Side == 1 && Turned != 0.f) HandNow = FQuat((NewWrist - NewElbow).GetSafeNormal(), FMath::DegreesToRadians(Turned)) * HandNow;
	}
	const FQuat AboveShoulder = MeshRotation(Pose, Pose.GetParentBoneIndex(Upper));
	Pose[Upper].SetRotation((AboveShoulder.Inverse() * UpperNow).GetNormalized());
	Pose[Lower].SetRotation((UpperNow.Inverse() * LowerNow).GetNormalized());
	if (Side == 1 && Turned != 0.f) Pose[Hand].SetRotation((LowerNow.Inverse() * HandNow).GetNormalized());
}

// His left hand as seen from the right one at the end of the recorded reload, where both are closed around the pistol. The recorded aim was made on another
// body, and on his the left hand ends up a few centimetres under the grip.
static const FTransform LeftOnGun(FQuat(0.1477f, -0.9153f, 0.3631f, -0.0924f).GetNormalized(), FVector(-0.74f, 3.05f, -1.41f));

static TAutoConsoleVariable<float> CVarClasp(TEXT("gt.Clasp"), 1.f, TEXT("How far his left hand is led from the recorded aim to the recorded reload's hold."));

/** Both hands stay on the gun: the left one is closed around it, a shot throws it back and up around the right wrist, and the elbows give. */
void FAnimNode_GTUpperBody::HoldGun(FCompactPose& Pose) const
{
	const bool bLeads = LeftLeadAlpha > 0.005f || !LeftAside.IsNearlyZero(0.01f);
	if ((AimAlpha < 0.01f && !bLeads) || Arm[0][2] == INDEX_NONE || Arm[1][2] == INDEX_NONE) return;
	const float Much = Recoil * AimAlpha, Clasp = AimAlpha * (1.f - Weight.SlotNodeWeight) * CVarClasp.GetValueOnAnyThread();
	const FTransform Right = MeshPlace(Pose, Arm[1][2]);
	const FVector Pivot = Right.GetLocation();
	const bool bBoth = Clasp > 0.01f || bLeads;
	const FTransform Gun = FGTFingers::GunInHand() * Right;
	// In the mesh, forward is +Y and right is -X.
	const FVector Ahead(0, FMath::Cos(FMath::DegreesToRadians(AimPitch)), FMath::Sin(FMath::DegreesToRadians(AimPitch)));
	const FQuat Up = FQuat(FVector::XAxisVector, FMath::DegreesToRadians(9.5f * Much)) * FQuat(Ahead, FMath::DegreesToRadians(3.5f * Twist * AimAlpha));
	const FVector Shift = -Ahead * 2.6f * Much + FVector(0, 0, 1.3f * Much);
	for (int32 Side = bBoth ? 0 : 1; Side < 2; ++Side)
	{
		const FCompactPoseBoneIndex Upper = Arm[Side][0], Lower = Arm[Side][1], Hand = Arm[Side][2];
		const FTransform Shoulder = MeshPlace(Pose, Upper), Elbow = MeshPlace(Pose, Lower);
		const FTransform Was = MeshPlace(Pose, Hand);
		FTransform Wrist = Was;
		if (Side == 0)
		{
			Wrist.Blend(Was, LeftOnGun * Right, Clasp);
			if (LeftLeadAlpha > 0.005f) Wrist.BlendWith(LeftLead * Gun, LeftLeadAlpha);
			Wrist.AddToTranslation(Gun.TransformVectorNoScale(LeftAside));
		}
		const FVector Goal = Pivot + Up.RotateVector(Wrist.GetLocation() - Pivot) + Shift;
		FVector NewElbow, NewWrist;
		AnimationCore::SolveTwoBoneIK(Shoulder.GetLocation(), Elbow.GetLocation(), Was.GetLocation(), Elbow.GetLocation(), Goal, NewElbow, NewWrist, false, 1.0, 1.0);
		const FQuat Swing = FQuat::FindBetweenVectors(Elbow.GetLocation() - Shoulder.GetLocation(), NewElbow - Shoulder.GetLocation());
		const FQuat UpperNow = Swing * Shoulder.GetRotation();
		const FQuat LowerNow = FQuat::FindBetweenVectors(Swing.RotateVector(Was.GetLocation() - Elbow.GetLocation()), NewWrist - NewElbow) * Swing * Elbow.GetRotation();
		const FQuat Above = MeshRotation(Pose, Pose.GetParentBoneIndex(Upper));
		Pose[Upper].SetRotation((Above.Inverse() * UpperNow).GetNormalized());
		Pose[Lower].SetRotation((UpperNow.Inverse() * LowerNow).GetNormalized());
		Pose[Hand].SetRotation((LowerNow.Inverse() * Up * Wrist.GetRotation()).GetNormalized());
	}
}

void FAnimNode_GTUpperBody::Evaluate_AnyThread(FPoseContext& Output)
{
	Legs.Evaluate(Output);
	if (AimAlpha > ZERO_ANIMWEIGHT_THRESH)
	{
		FPoseContext AimPose(Output);
		Aim.Evaluate(AimPose);
		BlendUpper(Output.Pose, AimPose.Pose, AimAlpha, 0.f);
		Pitch(Output.Pose, AimPitch * AimAlpha);
	}
	if (Weight.SlotNodeWeight > ZERO_ANIMWEIGHT_THRESH)
	{
		FPoseContext Source(Output), Move(Output);
		Source = Output;
		const FAnimationPoseData SourceData(Source);
		FAnimationPoseData MoveData(Move);
		Output.AnimInstanceProxy->SlotEvaluatePose(SlotName, SourceData, Weight.SourceWeight, MoveData, Weight.SlotNodeWeight, Weight.TotalNodeWeight);
		BlendUpper(Output.Pose, Move.Pose, 1.f, SlotLegs);
	}
	if (const float Close = FMath::Max(GripAlpha, HoldClose); Close > ZERO_ANIMWEIGHT_THRESH)
	{
		FPoseContext AimPose(Output);
		Aim.Evaluate(AimPose);
		for (const FCompactPoseBoneIndex Bone : Fingers) Output.Pose[Bone].BlendWith(AimPose.Pose[Bone], Close);
	}
	HoldGun(Output.Pose);
	if (Pistol > 0.01f) Grasp.Close(Output.Pose, Arm[0][2], Arm[1][2], Pistol, AimAlpha * (1.f - Weight.SlotNodeWeight), Magazine);
	LookAround(Output.Pose);
	if (Arm[1][2] != INDEX_NONE)
	{
		const FTransform Hand = MeshPlace(Output.Pose, Arm[1][2]);
		ClipGrip = Hand.GetLocation() + Hand.GetRotation().RotateVector(FGTAct::Grip);
	}
	for (int32 Side = 0; Side < 2; ++Side) ReachWith(Output.Pose, Side);
}

// ---------------------------------------------------------------- proxy

FGTAnimProxy::FGTAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance)
{
	const UGTAnimInstance* Owner = CastChecked<UGTAnimInstance>(Instance);
	Stand.SetBlendSpace(Owner->StandMoves);
	Crouch.SetBlendSpace(Owner->CrouchMoves);
	Fall.SetSequence(Owner->FallLoop);
	AimIdle.SetSequence(Owner->PistolIdle);
	Run.SetSequence(Owner->Sprint);
	Stride.A.SetLinkNode(&Stand);
	Rest.SetSequence(Owner->Idle);
	Stroll.SetSequence(Owner->Walk);
	OwnGait.A.SetLinkNode(&Stroll);
	OwnGait.B.SetLinkNode(&Run);
	Own.A.SetLinkNode(&Rest);
	Own.B.SetLinkNode(&OwnGait);
	Stride.B.SetLinkNode(&Own);
	Stance.A.SetLinkNode(&Stride);
	Stance.B.SetLinkNode(&Crouch);
	Air.A.SetLinkNode(&Stance);
	Air.B.SetLinkNode(&Fall);
	Upper.Legs.SetLinkNode(&Air);
	Upper.Aim.SetLinkNode(&AimIdle);
	Full.SlotName = TEXT("DefaultSlot");
	Full.bAlwaysUpdateSourcePose = true;
	Full.Source.SetLinkNode(&Upper);
}

FVector UGTAnimInstance::ClipGrip() { return GetSkelMeshComponent()->GetComponentTransform().TransformPosition(GetProxyOnGameThread<FGTAnimProxy>().Upper.ClipGrip); }

void FGTAnimProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	const UGTAnimInstance* Owner = CastChecked<UGTAnimInstance>(Instance);
	// Each clip slows down to the real speed instead of blending with a slower one, so the feet don't slide.
	const float Gait = Owner->Speed <= WalkClipSpeed ? WalkClipSpeed : FMath::GetMappedRangeValueClamped(FVector2D(WalkClipSpeed, 400.f), FVector2D(WalkClipSpeed, 600.f), Owner->Speed);
	const float Rate = FMath::Lerp(1.f, FMath::Clamp(Owner->Speed / Gait, 0.3f, 1.2f), Owner->MoveAlpha);
	Stand.SetPosition(FVector(Owner->Direction, Gait * Owner->MoveAlpha, 0));
	Stand.SetPlayRate(Rate);
	Stride.Alpha = Owner->OwnAlpha;
	Own.Alpha = Owner->MoveAlpha;
	OwnGait.Alpha = Owner->SprintAlpha;
	Stroll.SetPlayRate(FMath::Clamp(Owner->Speed / StrollClipSpeed, 0.5f, 1.4f));
	Run.SetPlayRate(FMath::Clamp(Owner->Speed / SprintClipSpeed, 0.6f, 1.2f));
	Crouch.SetPosition(FVector(Owner->Direction, 100.f * Owner->MoveAlpha, 0));
	Crouch.SetPlayRate(FMath::Lerp(1.f, FMath::Clamp(Owner->Speed / WalkClipSpeed, 0.3f, 1.2f), Owner->MoveAlpha));
	Stance.Alpha = Owner->CrouchAlpha;
	Air.Alpha = Owner->AirAlpha;
	Upper.AimAlpha = Owner->AimAlpha;
	Upper.AimPitch = Owner->AimPitch;
	for (int32 i = 0; i < 2; ++i) { Upper.HandAt[i] = Owner->HandAt[i]; Upper.HandAlpha[i] = Owner->HandAlpha[i]; }
	Upper.bGripPoint = Owner->bGripPoint;
	Upper.bGripBoth = Owner->bGripBoth;
	Upper.HoldClose = Owner->HoldClose;
	Upper.HoldTurn = Owner->HoldTurn;
	Upper.LookYaw = Owner->LookYaw;
	Upper.NodOnly = Owner->Nod;
	Upper.SteerHead = Owner->SteerHead;
	Upper.LivenMore = Owner->LivenMore;
	Upper.GripAlpha = Owner->GripAlpha;
	Upper.Recoil = Owner->Recoil;
	Upper.Twist = Owner->Twist;
	Upper.Pistol = Owner->Pistol;
	Upper.Magazine = Owner->Magazine;
	Upper.LeftLead = Owner->LeftLead;
	Upper.LeftLeadAlpha = Owner->LeftLeadAlpha;
	Upper.LeftAside = Owner->LeftAside;
	Upper.LookPitch = Owner->LookPitch;
	Upper.LookRoll = Owner->Nod.Z;
	Upper.SlotLegs = (1.f - Owner->MoveAlpha) * (1.f - Owner->CrouchAlpha);
}

// ---------------------------------------------------------------- instance

UGTAnimInstance::UGTAnimInstance()
{
	static ConstructorHelpers::FObjectFinder<UBlendSpace> StandAsset(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run"));
	static ConstructorHelpers::FObjectFinder<UBlendSpace> CrouchAsset(TEXT("/Game/Characters/Mannequins/Anims/Moves/BS_MM_CrouchStrafe"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> FallAsset(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> PistolAsset(TEXT("/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS"));
	StandMoves = StandAsset.Object;
	CrouchMoves = CrouchAsset.Object;
	FallLoop = FallAsset.Object;
	PistolIdle = PistolAsset.Object;
	RootMotionMode = ERootMotionMode::IgnoreRootMotion;
}

UGTEliasAnimInstance::UGTEliasAnimInstance()
{
	static ConstructorHelpers::FObjectFinder<UBlendSpace> StandAsset(TEXT("/Game/Characters/Elias/Anims/Unarmed/BS_Idle_Walk_Run"));
	static ConstructorHelpers::FObjectFinder<UBlendSpace> CrouchAsset(TEXT("/Game/Characters/Elias/Anims/Moves/BS_MM_CrouchStrafe"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> FallAsset(TEXT("/Game/Characters/Elias/Anims/Unarmed/Jump/MM_Fall_Loop"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> PistolAsset(TEXT("/Game/Characters/Elias/Anims/Pistol/MF_Pistol_Idle_ADS"));
	StandMoves = StandAsset.Object;
	CrouchMoves = CrouchAsset.Object;
	FallLoop = FallAsset.Object;
	static ConstructorHelpers::FObjectFinder<UAnimSequence> SprintAsset(TEXT("/Game/Characters/Elias/Anims/Acts/KSprint"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> IdleAsset(TEXT("/Game/Characters/Elias/Anims/Acts/KIdle"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> WalkAsset(TEXT("/Game/Characters/Elias/Anims/Acts/KWalk"));
	Sprint = SprintAsset.Object;
	Idle = IdleAsset.Object;
	Walk = WalkAsset.Object;
	PistolIdle = PistolAsset.Object;
	LivenMore = 1.5f;
}

void UGTAnimInstance::PlayMove(UAnimSequence* Move, bool bWholeBody, float Rate, float BlendIn, float BlendOut, float StartAt)
{
	if (Move) PlaySlotAnimationAsDynamicMontage(Move, bWholeBody ? TEXT("DefaultSlot") : TEXT("Upper"), BlendIn, BlendOut, Rate, 1, -1.f, StartAt);
}

void UGTAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	const ACharacter* Body = Cast<ACharacter>(TryGetPawnOwner());
	if (!Body) return;
	SteerHead = FMath::FInterpConstantTo(SteerHead, bActedHead ? 1.f : 0.f, DeltaSeconds, 2.8f);
	const AGTCharacter* Player = Cast<AGTCharacter>(Body);
	const bool bAim = Player && Player->bAiming;

	const FVector Velocity = Body->GetVelocity();
	Speed = Velocity.Size2D();
	const bool bMoving = Speed > 12.f;
	MoveAlpha = FMath::FInterpConstantTo(MoveAlpha, bMoving ? 1.f : 0.f, DeltaSeconds, bMoving ? 8.f : 6.f);
	OwnAlpha = FMath::FInterpConstantTo(OwnAlpha, Idle && Walk && Sprint && GripAlpha < 0.5f && !bAim && CVarMotion.GetValueOnGameThread() ? 1.f : 0.f, DeltaSeconds, 5.f);
	SprintAlpha = FMath::FInterpConstantTo(SprintAlpha, Speed > 320.f ? 1.f : 0.f, DeltaSeconds, 4.f);
	CrouchAlpha = FMath::FInterpTo(CrouchAlpha, Body->IsCrouched() ? 1.f : 0.f, DeltaSeconds, 12.f);
	AirAlpha = FMath::FInterpConstantTo(AirAlpha, Body->GetCharacterMovement()->IsFalling() ? 1.f : 0.f, DeltaSeconds, 7.f);
	AimAlpha = FMath::FInterpTo(AimAlpha, bAim ? 1.f : 0.f, DeltaSeconds, 14.f);
	if (bMoving)
	{
		// Only someone aiming walks sideways. Everyone else turns into the direction they go.
		const FVector Local = Body->GetActorRotation().UnrotateVector(Velocity);
		const float Want = bAim ? FMath::RadiansToDegrees(FMath::Atan2(Local.Y, Local.X)) : 0.f;
		Direction = FRotator::NormalizeAxis(Direction + FRotator::NormalizeAxis(Want - Direction) * FMath::Min(1.f, DeltaSeconds * 12.f));
	}
	if (Player)
	{
		const FTransform& Body3D = GetOwningComponent()->GetComponentTransform();
		for (int32 i = 0; i < 2; ++i) { HandAt[i] = Body3D.InverseTransformPosition(Player->bHandRides ? Player->GetActorTransform().TransformPosition(Player->HandFrom.InverseTransformPosition(Player->HandAt[i])) : Player->HandAt[i]); HandAlpha[i] = Player->HandAlpha[i]; }
		bGripPoint = Player->bGripPoint;
		Recoil = Player->GunKick();
		Twist = Player->GunTwist();
		Player->LeadLeftHand(LeftLead, LeftLeadAlpha, LeftAside);
		Pistol = FMath::FInterpTo(Pistol, Player->IsHoldingPistol() ? 1.f : 0.f, DeltaSeconds, 12.f);
		Magazine = FMath::FInterpTo(Magazine, Player->HasMagazineInHand() ? 1.f : 0.f, DeltaSeconds, 16.f);
		bGripBoth = Player->bGripBoth;
		// The graph was filled in just before this, so it gets the hands again: a frame late, a thing slips out of a moving hand.
		FAnimNode_GTUpperBody& Now = GetProxyOnGameThread<FGTAnimProxy>().Upper;
		for (int32 i = 0; i < 2; ++i) { Now.HandAt[i] = HandAt[i]; Now.HandAlpha[i] = HandAlpha[i]; }
		Now.bGripPoint = bGripPoint;
		Now.bGripBoth = bGripBoth;
		Now.HoldClose = HoldClose = Player->HoldClose;
		Now.HoldTurn = HoldTurn = Player->HoldTurn;
		// The head follows the eyes, as far as a neck goes, and rests when he would have to look behind him.
		GripAlpha = FMath::FInterpTo(GripAlpha, Player->IsHoldingWeapon() ? 1.f : 0.f, DeltaSeconds, 12.f);
		const FRotator Off = (Player->GetControlRotation() - Player->GetActorRotation()).GetNormalized();
		const bool bLook = !bAim && !Player->IsBusy() && FMath::Abs(Off.Yaw) < 115.f;
		// One of the two, never both: they pulled against each other, and in a scene he only ever turned a third of the way to whoever spoke.
		const bool bToldWhere = Player->IsDirected() && Player->EyesOn.IsValid();
		if (!bToldWhere) { LookYaw = FMath::FInterpTo(LookYaw, bLook ? FMath::Clamp(float(Off.Yaw), -58.f, 58.f) : 0.f, DeltaSeconds, 6.f); LookYawRate = LookPitchRate = 0.f; }
		if (bToldWhere)
		{
			const bool bGlances = Player->GetWorld()->GetTimeSeconds() < Player->GlanceUntil;
			const FVector To = bGlances ? Player->GlanceSpot : AGTPerson::EyesOf(Player->EyesOn.Get());
			const FRotator Way = ((To - AGTPerson::EyesOf(Player)).Rotation() - Player->GetActorRotation()).GetNormalized();
			EaseTo(LookYaw, LookYawRate, FMath::Clamp(float(Way.Yaw), -58.f, 58.f) * 0.85f, DeltaSeconds, 0.26f);
			EaseTo(LookPitch, LookPitchRate, FMath::Clamp(float(Way.Pitch), -28.f, 22.f) * 0.8f, DeltaSeconds, 0.26f);
			if (CVarHeadLog.GetValueOnGameThread() && GFrameCounter % 8 == 0) UE_LOG(LogTemp, Display, TEXT("HEAD %.2f eyes on %s%s way %.0f look %.0f own %.0f add %.0f lean %.0f steer %.2f"), Player->GetWorld()->GetTimeSeconds(), *Player->EyesOn->GetName(), bGlances ? TEXT(" glance") : TEXT(""), Way.Yaw, LookYaw, Now.OwnYaw(), Now.AddYaw(), Now.Leans(), SteerHead);
			if (UGTFaceInstance* M = Player->Mien()) { M->LookAt = To; Nod = M->Nod; }
			return;
		}
		if (UGTFaceInstance* M = Player->Mien()) { M->LookAt.Reset(); Nod = M->Nod; }
		// Only here: before somebody he was looking at, it pulled his head two thirds of the way back to the front.
		LookYaw = FMath::FInterpTo(LookYaw, bLook ? FMath::Clamp(float(Off.Yaw), -58.f, 58.f) : 0.f, DeltaSeconds, 6.f);
		LookYawRate = LookPitchRate = 0.f;
		// The aiming pose hangs its head, so it is lifted until he looks along the sights.
		LookPitch = FMath::FInterpTo(LookPitch, bAim ? 24.f : bLook ? FMath::Clamp(float(Off.Pitch), -32.f, 26.f) : 0.f, DeltaSeconds, bAim ? 14.f : 6.f);
	}
	else if (const AGTPerson* Person = Cast<AGTPerson>(Body))
	{
		if (const UGTFaceInstance* M = Person->Mien()) Nod = Person->WrongTurn > 0.f ? FVector3f::ZeroVector : M->Nod;
		// Slowly, when something else is turning it.
		const FVector2D Turn = Person->HeadTurn();
		const float Within = Person->WrongTurn > 0.f ? 0.9f : 0.26f;
		EaseTo(LookYaw, LookYawRate, float(Turn.X), DeltaSeconds, Within);
		EaseTo(LookPitch, LookPitchRate, float(Turn.Y), DeltaSeconds, Within);
	}
	// The pistol pose itself points a little high.
	AimPitch = FMath::Clamp(FRotator::NormalizeAxis(Body->GetBaseAimRotation().Pitch), -70.f, 70.f) - 11.f;
}
