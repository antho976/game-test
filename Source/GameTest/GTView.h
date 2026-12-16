#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GTView.generated.h"

class UAnimSequence;
class UCameraComponent;
class UGTClothes;
class UGTGun;
class UStaticMeshComponent;

/** What moves a gun in front of an eye, besides the clip that plays. Places are in eye space: x ahead, y right, z up. */
struct FGTViewNow
{
	TObjectPtr<UAnimSequence> Rest = nullptr, Old = nullptr, Now = nullptr;
	float OldAt = 0.f, OldMuch = 0.f, NowAt = 0.f, NowMuch = 0.f;
	/** 0 at the hip, 1 with the sights in front of the eye; and running with the gun out of the way. */
	float Aim = 0.f, Run = 0.f;
	FVector Shift = FVector::ZeroVector;
	/** Around the hand that holds the gun: yaw to the right, pitch up, roll to the right. */
	FRotator Tilt = FRotator::ZeroRotator;
	float Squeeze = 0.f;
};

/** Plays the clip, carries the gun to where it belongs now, and solves both arms to it last: the hands never leave the gun. */
struct FGTViewProxy : public FAnimInstanceProxy
{
	FGTViewProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	virtual void CacheBones() override;
	FGTViewNow N;
	FCompactPoseBoneIndex Arm[2][3] = { { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) } };
	FCompactPoseBoneIndex Index2 = FCompactPoseBoneIndex(INDEX_NONE), Index3 = FCompactPoseBoneIndex(INDEX_NONE);
};

UCLASS()
class UGTViewInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	FGTViewNow N;
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGTViewProxy(this); }
};

/** Seen through his own eyes, with a pistol: to find out how guns should move. Not part of the story. */
UCLASS()
class AGTGunner : public ACharacter
{
	GENERATED_BODY()
public:
	AGTGunner();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	int32 Loaded = 8;
	float Aim = 0.f;
	float LastHit = -10.f;
	bool Busy() const { return Now != nullptr; }

private:
	struct FSpring { FVector X = FVector::ZeroVector, V = FVector::ZeroVector; void Step(float Stiff, float Damp, const FVector& To, float Dt); };
	UPROPERTY() TObjectPtr<UCameraComponent> Eye;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Arms;
	UPROPERTY() TObjectPtr<UGTClothes> Sleeves;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Frame;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Trigger;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Hammer;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Home;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Fresh;
	UPROPERTY() TObjectPtr<UGTGun> Gun;
	UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY() TObjectPtr<UAnimSequence> Now;
	UPROPERTY() TObjectPtr<UAnimSequence> Old;
	float NowAt = 0.f, NowMuch = 0.f, OldAt = 0.f, OldMuch = 0.f, Run = 0.f, Squeeze = 0.f, Since = 10.f, Walked = 0.f, Breath = 0.f, Told = 0.f;
	int32 Event = 0;
	bool bMagHome = true, bPulled = false;
	FSpring KickBack, KickTurn, Lag, Bump, View;
	FRotator LookWas = FRotator::ZeroRotator;

	// What the player, or the robot, wants.
	FVector2D WantMove = FVector2D::ZeroVector, WantLook = FVector2D::ZeroVector;
	bool bWantAim = false, bWantFire = false, bWantRun = false, bWantReload = false;
	void ReadKeys();
	void Robot(float DeltaTime);
	void PressKeys(float DeltaTime);
	float RobotAt = 0.f;
	int32 RobotStep = 0;

	void Play(int32 Clip);
	void Shoot();
	void Happens(int32 What);
	void MoveParts();
	/** Where something in front of the eye seems to be in the world: the gun is drawn with a narrower lens than the place. */
	FVector Seen(const FVector& At) const;
};

/** Crosshair and rounds. */
UCLASS()
class AGTRangeHud : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
};

UCLASS()
class AGTRangeMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AGTRangeMode();
};
