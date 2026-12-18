#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNode_SequencePlayer.h"
#include "AnimNodes/AnimNode_BlendSpacePlayer.h"
#include "AnimNodes/AnimNode_Slot.h"
#include "AnimNodes/AnimNode_TwoWayBlend.h"
#include "GTGrip.h"
#include "GTAnimInstance.generated.h"

class UAnimSequence;
class UBlendSpace;

/** Puts an aiming pose and one-shot moves (swing, reload) on the upper body and leaves the legs walking. */
USTRUCT(BlueprintInternalUseOnly)
struct FAnimNode_GTUpperBody : public FAnimNode_Base
{
	GENERATED_BODY()

	UPROPERTY() FPoseLink Legs;
	UPROPERTY() FPoseLink Aim;
	FName SlotName = TEXT("Upper");
	float AimAlpha = 0.f;
	/** Degrees, up is positive. */
	float AimPitch = 0.f;
	/** How much of a one-shot move the legs join in with. 1 when standing still. */
	float SlotLegs = 1.f;
	/** Where the hands reach, in the space of the body. 0 is left, 1 is right. */
	FVector HandAt[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HandAlpha[2] = { 0.f, 0.f };
	/** HandAt is the middle of the closing right hand, as in the clips for taking things, and not its fingertips. */
	bool bGripPoint = false;
	bool bGripBoth = false;
	/** The right hand closing round a thing, 0 to 1, and the palm turning up under it, in degrees. */
	float HoldClose = 0.f, HoldTurn = 0.f;
	/** Where the clips alone put the middle of the closing right hand, before it is led anywhere. In the space of the body. */
	FVector ClipGrip = FVector::ZeroVector;
	/** Degrees the head turns from the chest. */
	float LookYaw = 0.f, LookPitch = 0.f, LookRoll = 0.f;
	/** For clips in which the head is acted: 1 steers it towards where LookYaw and LookPitch point, on top of what it does by itself, instead of adding them. */
	float SteerHead = 0.f;
	float OwnYaw() const { return HeadOwn.X; }
	float AddYaw() const { return HeadAdd.X; }
	float Leans() const { return HeadLean; }
	/** Degrees by which the last steps were nodded, tilted or shaken: not part of where he looks. */
	FVector3f NodOnly = FVector3f::ZeroVector;
	/** How much more than the others: his coat hides most of it. */
	float LivenMore = 1.f;
	/** Closes the right hand around a weapon. The fingers come from the aiming pose. */
	float GripAlpha = 0.f;
	/** The gun jumps in his hands: 0 at rest, 1 at the top of a shot. Twist turns it sideways with that. */
	float Recoil = 0.f, Twist = 0.f;
	/** Whether it is the pistol he holds, and whether his left hand has a magazine in it. */
	float Pistol = 0.f, Magazine = 0.f;
	/** Reloading: where his left hand belongs, as seen from the pistol, how much that counts, and how far it keeps clear of the grip. */
	FTransform LeftLead = FTransform::Identity;
	float LeftLeadAlpha = 0.f;
	FVector LeftAside = FVector::ZeroVector;

	virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override;
	virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override;
	virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override;
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;

private:
	void BlendUpper(FCompactPose& Base, const FCompactPose& Over, float UpperAlpha, float LegsAlpha) const;
	void Pitch(FCompactPose& Pose, float Degrees) const;
	void LookAround(FCompactPose& Pose);
	void SteerAround(FCompactPose& Pose);
	/** Back, chest and collarbones go along with what the clip, the head and the hands do. The hands stay where they were acted. */
	void LivenTorso(FCompactPose& Pose, const FVector2f& HeadTurned);
	void ArmTo(FCompactPose& Pose, int32 Side, const FTransform& Goal) const;
	FCompactPoseBoneIndex Collar[2] = { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) };
	/** Slow averages of the acted turns, to know what is movement and what is posture. */
	FQuat SlowBack[4], SlowCollar[2];
	FVector SlowHand[2];
	FVector2f ChestAdd = FVector2f::ZeroVector, ChestRate = FVector2f::ZeroVector;
	FVector2f CollarAdd[2] = { FVector2f::ZeroVector, FVector2f::ZeroVector }, CollarRate[2] = { FVector2f::ZeroVector, FVector2f::ZeroVector };
	bool bLivened = false;
	void ReachWith(FCompactPose& Pose, int32 Side) const;
	void HoldGun(FCompactPose& Pose) const;

	FSlotNodeWeightInfo Weight;
	FGTFingers Grasp;
	TArray<bool> IsUpper;
	TArray<FCompactPoseBoneIndex> Fingers;
	FCompactPoseBoneIndex Spine{ INDEX_NONE };
	/** How the head is turned in the body at rest, where the acted head has pointed lately, and what is added to it now. Degrees. */
	FQuat HeadRest = FQuat::Identity;
	FVector2f HeadOwn = FVector2f::ZeroVector, HeadAdd = FVector2f::ZeroVector;
	/** How far the clip tilts the head to one side, averaged over a moment. */
	float HeadLean = 0.f;
	float StepTime = 0.f;
	bool bSteered = false;
	TArray<FCompactPoseBoneIndex> Bend, Neck;
	FCompactPoseBoneIndex Arm[2][3] = { { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) } };
};

struct FGTAnimProxy : public FAnimInstanceProxy
{
	FGTAnimProxy(UAnimInstance* Instance);

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Full; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& Out) override { Out.Append({ &Full, &Upper, &Air, &Stance, &Stride, &Stand, &Own, &OwnGait, &Rest, &Stroll, &Run, &Crouch, &Fall, &AimIdle }); }

	FAnimNode_BlendSpacePlayer_Standalone Stand, Crouch;
	FAnimNode_SequencePlayer_Standalone Fall, AimIdle, Rest, Stroll, Run;
	FAnimNode_TwoWayBlend OwnGait, Own, Stride, Stance, Air;
	FAnimNode_GTUpperBody Upper;
	/** Moves that take the whole body: takedown, vault. */
	FAnimNode_Slot Full;
};

/**
 * How everyone in the game moves. Only the movement code moves a character: any motion baked into
 * an animation is dropped, and the feet are timed to the real speed.
 */
UCLASS()
class UGTAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	UGTAnimInstance();

	/** Plays once, on the upper body or on all of it. */
	void PlayMove(UAnimSequence* Move, bool bWholeBody, float Rate = 1.f, float BlendIn = 0.1f, float BlendOut = 0.2f, float StartAt = 0.f);

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	/** Where the clips alone put the middle of the closing right hand, in the world. */
	FVector ClipGrip();

	UPROPERTY() TObjectPtr<UBlendSpace> StandMoves;
	UPROPERTY() TObjectPtr<UBlendSpace> CrouchMoves;
	UPROPERTY() TObjectPtr<UAnimSequence> FallLoop;
	UPROPERTY() TObjectPtr<UAnimSequence> PistolIdle;
	/** Standing, walking and running flat out with nothing heavy in the hands. Without them Moves does all of it. */
	UPROPERTY() TObjectPtr<UAnimSequence> Idle;
	UPROPERTY() TObjectPtr<UAnimSequence> Walk;
	UPROPERTY() TObjectPtr<UAnimSequence> Sprint;

	// Read by the proxy.
	float Speed = 0.f;
	float Direction = 0.f;
	float MoveAlpha = 0.f;
	float SprintAlpha = 0.f, OwnAlpha = 0.f;
	float CrouchAlpha = 0.f;
	float AirAlpha = 0.f;
	float AimAlpha = 0.f;
	float AimPitch = 0.f;
	FVector HandAt[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HandAlpha[2] = { 0.f, 0.f };
	bool bGripPoint = false;
	bool bGripBoth = false;
	/** The right hand closing round a thing, 0 to 1, and the palm turning up under it, in degrees. */
	float HoldClose = 0.f, HoldTurn = 0.f;
	float LookYaw = 0.f, LookPitch = 0.f;
	/** Degrees a second: a head that turns starts and stops slowly. */
	float LookYawRate = 0.f, LookPitchRate = 0.f;
	/** Added by what the face is saying: yaw, pitch, roll. */
	FVector3f Nod = FVector3f::ZeroVector;
	/** The clip that plays has its own acted head: see FAnimNode_GTUpperBody::SteerHead. */
	bool bActedHead = false;
	/** See gt.Liven. A thick coat needs more. */
	float LivenMore = 1.f;
	float SteerHead = 0.f;
	float GripAlpha = 0.f;
	float Pistol = 0.f, Magazine = 0.f;
	/** Reloading: where his left hand belongs, as seen from the pistol, how much that counts, and how far it keeps clear of the grip. */
	FTransform LeftLead = FTransform::Identity;
	float LeftLeadAlpha = 0.f;
	FVector LeftAside = FVector::ZeroVector;
	float Recoil = 0.f, Twist = 0.f;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGTAnimProxy(this); }
};

/** The same movement, with the clips made for Elias's own body. */
UCLASS()
class UGTEliasAnimInstance : public UGTAnimInstance
{
	GENERATED_BODY()
public:
	UGTEliasAnimInstance();
};
