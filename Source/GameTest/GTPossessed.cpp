#include "GTPossessed.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "GTEnemy.h"

// ---------------------------------------------------------------- giving way

void FAnimNode_GTFlinch::Initialize_AnyThread(const FAnimationInitializeContext& Context)
{
	FAnimNode_Base::Initialize_AnyThread(Context);
	Source.Initialize(Context);
}

void FAnimNode_GTFlinch::CacheBones_AnyThread(const FAnimationCacheBonesContext& Context)
{
	Source.CacheBones(Context);
	const FBoneContainer& Bones = Context.AnimInstanceProxy->GetRequiredBones();
	auto Find = [&Bones](const TCHAR* Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(Name);
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	};
	Spine.Reset();
	Neck.Reset();
	for (const TCHAR* Name : { TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05") }) if (const FCompactPoseBoneIndex Bone = Find(Name); Bone != INDEX_NONE) Spine.Add(Bone);
	for (const TCHAR* Name : { TEXT("neck_01"), TEXT("neck_02"), TEXT("head") }) if (const FCompactPoseBoneIndex Bone = Find(Name); Bone != INDEX_NONE) Neck.Add(Bone);
	Upper[0] = Find(TEXT("clavicle_l"));
	Upper[1] = Find(TEXT("clavicle_r"));
}

void FAnimNode_GTFlinch::Update_AnyThread(const FAnimationUpdateContext& Context) { Source.Update(Context); }

void FAnimNode_GTFlinch::Evaluate_AnyThread(FPoseContext& Output)
{
	Source.Evaluate(Output);
	FCompactPose& Pose = Output.Pose;
	auto Turn = [&Pose](FCompactPoseBoneIndex Bone, const FVector& By)
	{
		const float Angle = By.Size();
		if (Bone == INDEX_NONE || Angle < 0.05f) return;
		FQuat Parent = FQuat::Identity;
		for (FCompactPoseBoneIndex Up = Pose.GetParentBoneIndex(Bone); Up != INDEX_NONE; Up = Pose.GetParentBoneIndex(Up)) Parent = Pose[Up].GetRotation() * Parent;
		const FQuat World(By / Angle, FMath::DegreesToRadians(Angle));
		Pose[Bone].SetRotation((Parent.Inverse() * World * Parent * Pose[Bone].GetRotation()).GetNormalized());
	};
	for (const FCompactPoseBoneIndex Bone : Spine) Turn(Bone, Chest / Spine.Num());
	for (const FCompactPoseBoneIndex Bone : Neck) Turn(Bone, Head / Neck.Num());
	for (int32 i = 0; i < 2; ++i) Turn(Upper[i], Arm[i]);
}

// ---------------------------------------------------------------- proxy

FGTPossessedProxy::FGTPossessedProxy(UAnimInstance* Instance) : FGTAnimProxy(Instance) { Flinch.Source.SetLinkNode(&Full); }

void FGTPossessedProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FGTAnimProxy::PreUpdate(Instance, DeltaSeconds);
	const UGTPossessedAnimInstance* Owner = CastChecked<UGTPossessedAnimInstance>(Instance);
	// Its clips were made at other speeds than Elias's.
	Stroll.SetPlayRate(FMath::Clamp(Owner->Speed / Owner->WalkSpeed, 0.5f, 1.6f));
	Run.SetPlayRate(FMath::Clamp(Owner->Speed / Owner->RunSpeed, 0.6f, 1.3f));
	Flinch.Chest = Owner->Give[0];
	Flinch.Head = Owner->Give[1];
	Flinch.Arm[0] = Owner->Give[2];
	Flinch.Arm[1] = Owner->Give[3];
}

// ---------------------------------------------------------------- instance

FAnimInstanceProxy* UGTPossessedAnimInstance::CreateAnimInstanceProxy()
{
	auto Clip = [](const TCHAR* Name) { return LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Characters/Elias/Anims/Acts/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn); };
	const USkeletalMeshComponent* Mesh = Cast<USkeletalMeshComponent>(GetOuter());
	if (const AGTEnemy* Who = Mesh ? Cast<AGTEnemy>(Mesh->GetOwner()) : nullptr)
	{
		const FGTManner& M = Who->Manner();
		if (UAnimSequence* One = Clip(M.Stand)) Idle = One;
		if (UAnimSequence* One = Clip(M.Walk)) { Walk = One; WalkSpeed = M.WalkSpeed; } else WalkSpeed = 185.f;
		if (UAnimSequence* One = Clip(M.Run)) { Sprint = One; RunSpeed = M.RunSpeed; } else RunSpeed = 500.f;
	}
	return new FGTPossessedProxy(this);
}

void UGTPossessedAnimInstance::Flinch(FName Bone, const FVector& Push, float Strength)
{
	// Into the space of the body: forward is +Y, up is +Z, its left is +X.
	const FVector Way = GetSkelMeshComponent()->GetComponentTransform().InverseTransformVectorNoScale(Push.GetSafeNormal2D());
	// Being pushed along Way tips the body over the axis at right angles to it.
	const FVector Tip = FVector::UpVector ^ Way;
	const FString Name = Bone.ToString();
	const bool bHead = Name.StartsWith(TEXT("head")) || Name.StartsWith(TEXT("neck")) || Name.StartsWith(TEXT("FACIAL"));
	const bool bArm = Name.StartsWith(TEXT("clavicle")) || Name.StartsWith(TEXT("upperarm")) || Name.StartsWith(TEXT("lowerarm")) || Name.StartsWith(TEXT("hand"));
	const bool bLeft = Name.EndsWith(TEXT("_l"));
	// Struck on one side, that shoulder is driven round.
	const float Side = bArm ? (bLeft ? 1.f : -1.f) : 0.f;
	const FVector Twist = FVector::UpVector * (FVector(Side, 0, 0) ^ Way).Z;
	GiveSpeed[0] += (Tip * (bHead ? 120.f : 330.f) + Twist * 520.f) * Strength;
	// The head whips against the chest, or goes with the round that hits it.
	GiveSpeed[1] += Tip * (bHead ? 900.f : -260.f) * Strength;
	if (bArm) GiveSpeed[bLeft ? 2 : 3] += (Tip * 420.f + Twist * 300.f) * Strength;
}

void UGTPossessedAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	LookYaw = FMath::FInterpTo(LookYaw, float(HeadWant.Yaw), DeltaSeconds, HeadRate);
	LookPitch = FMath::FInterpTo(LookPitch, float(HeadWant.Pitch), DeltaSeconds, HeadRate);
	Nod.Z = FMath::FInterpTo(Nod.Z, float(HeadWant.Roll), DeltaSeconds, HeadRate * 0.6f);
	// Stiff, and damped enough to come back once without swinging. In small steps, or a slow frame throws it.
	for (float Left = FMath::Min(DeltaSeconds, 0.1f); Left > 0.f; Left -= 0.008f)
	{
		const float Step = FMath::Min(Left, 0.008f);
		for (int32 i = 0; i < 4; ++i)
		{
			GiveSpeed[i] += (Give[i] * -170.f - GiveSpeed[i] * 17.f) * Step;
			Give[i] = (Give[i] + GiveSpeed[i] * Step).GetClampedToMaxSize(i == 1 ? 55.f : 38.f);
		}
	}
}
