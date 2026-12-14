#pragma once

#include "CoreMinimal.h"
#include "GTAnimInstance.h"
#include "GTPossessed.generated.h"

/** The last thing that happens to the pose: the body gives where something strikes it, at once and on top of whatever it is doing. */
USTRUCT(BlueprintInternalUseOnly)
struct FAnimNode_GTFlinch : public FAnimNode_Base
{
	GENERATED_BODY()

	UPROPERTY() FPoseLink Source;
	/** Turns in the space of the body, as axis times degrees: the chest, the head, the left and the right arm. */
	FVector Chest = FVector::ZeroVector, Head = FVector::ZeroVector, Arm[2] = { FVector::ZeroVector, FVector::ZeroVector };

	virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override;
	virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override;
	virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override;
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;

private:
	TArray<FCompactPoseBoneIndex> Spine, Neck;
	FCompactPoseBoneIndex Upper[2] = { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) };
};

struct FGTPossessedProxy : public FGTAnimProxy
{
	FGTPossessedProxy(UAnimInstance* Instance);
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Flinch; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& Out) override { FGTAnimProxy::GetCustomNodes(Out); Out.Add(&Flinch); }
	FAnimNode_GTFlinch Flinch;
};

/** How the possessed move. Each stands, walks and runs in one of a few ways of its own. */
UCLASS()
class UGTPossessedAnimInstance : public UGTEliasAnimInstance
{
	GENERATED_BODY()
public:
	/** Something struck it: Push is the way it was going, in the world, 1 is a pistol round. */
	void Flinch(FName Bone, const FVector& Push, float Strength);
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** Where the head is turned, in degrees from the chest, and how quickly it gets there. */
	FRotator HeadWant = FRotator::ZeroRotator;
	float HeadRate = 4.f;
	/** What the ground speed of its own walk and run is, in cm/s. */
	float WalkSpeed = 130.f, RunSpeed = 400.f;

	/** Springs: where they are and how fast they go. Chest, head, left arm, right arm. */
	FVector Give[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
private:
	FVector GiveSpeed[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
};
