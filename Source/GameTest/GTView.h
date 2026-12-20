#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/DamageType.h"
#include "GTView.generated.h"

class UAnimSequence;
class UCameraComponent;
class UGTClothes;
class UGTGun;
class UStaticMeshComponent;

/** What a weapon's moves were made with: written by the scripts that make them. */
struct FGTViewPlaces
{
	FVector EyeInMesh;
	FTransform GunInRight, MagInLeft, HipAt, SightsAt, RunAt;
	FVector WellWay, Squeeze2, Squeeze3;
};
struct FGTViewKind;

/** What moves a gun in front of an eye, besides the clip that plays. Places are in eye space: x ahead, y right, z up. */
struct FGTViewNow
{
	const FGTViewPlaces* Places = nullptr;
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

/** One weapon he carries: its pieces, its clips and what is in it. */
USTRUCT()
struct FGTViewWeapon
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Frame;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Trigger;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Hammer;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Home;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Fresh;
	UPROPERTY() TObjectPtr<UGTGun> Gun;
	UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Clips;
	const FGTViewKind* Kind = nullptr;
	int32 Loaded = 0;
};

/** Seen through his own eyes, with a gun: to find out how guns should move. Not part of the story. */
UCLASS()
class AGTGunner : public ACharacter
{
	GENERATED_BODY()
public:
	AGTGunner();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& Out) override;
	int32 Rounds() const { return Hand().Loaded; }
	int32 Holds() const;
	float Aim = 0.f;
	float LastHit = -10.f;
	bool Busy() const { return Now != nullptr; }
	bool Blade() const;

	// The boss fight (planning/boss-lamplighter.md): health, a dodge, stamina and syringes.
	float Health = 100.f, Stamina = 100.f;
	int32 Syringes = 3;
	float DodgedAt = -10.f, HealedAt = -10.f, SpentAt = -10.f, HurtAt = -10.f;
	FVector DodgeWay = FVector::ZeroVector;
	/** Moving out of the way, 0.35 s; and nothing can be done until 0.6 s. */
	bool IsDodging() const { return Since0() - DodgedAt < DodgeMove; }
	bool DodgeBusy() const { return Since0() - DodgedAt < DodgeWhole; }
	/** Nothing that can be dodged hurts him: from the press for 0.30 s. */
	bool IsProtected() const { return Since0() - DodgedAt < DodgeSafe; }
	bool IsHealing() const { return Since0() - HealedAt < HealTakes; }
	static constexpr float DodgeMove = 0.35f, DodgeWhole = 0.6f, DodgeSafe = 0.30f, DodgeFar = 350.f, DodgeCost = 25.f, HealTakes = 1.2f, HealGives = 40.f;
	/** Back at the start with everything full. */
	void StartAgain(const FTransform& At);
	/** Someone else presses the keys, such as the boss robot. Returns false to let the keys be read. */
	struct FWants { FVector2D Move = FVector2D::ZeroVector; FRotator Look = FRotator::ZeroRotator; bool bLook = false, bFire = false, bAim = false, bDodge = false, bReload = false, bHeal = false; };
	TFunction<bool(float, FWants&)> Driver;
	virtual float TakeDamage(float Amount, struct FDamageEvent const& Event, AController* By, AActor* Causer) override;
	/** What hurt him last, for the log of deaths. */
	FString HurtBy;
	float Since0() const;

private:
	struct FSpring { FVector X = FVector::ZeroVector, V = FVector::ZeroVector; void Step(float Stiff, float Damp, const FVector& To, float Dt); };
	UPROPERTY() TObjectPtr<UCameraComponent> Eye;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Arms;
	UPROPERTY() TObjectPtr<UGTClothes> Sleeves;
	UPROPERTY() TArray<FGTViewWeapon> Weapons;
	UPROPERTY() TObjectPtr<UAnimSequence> Now;
	UPROPERTY() TObjectPtr<UAnimSequence> Old;
	float NowAt = 0.f, NowMuch = 0.f, OldAt = 0.f, OldMuch = 0.f, Run = 0.f, Squeeze = 0.f, Since = 10.f, Walked = 0.f, Breath = 0.f, Told = 0.f;
	int32 Event = 0, Held = 0, WantHeld = 0, Burst = 0;
	/** How far the old one is down before the next one comes up. */
	float Away = 0.f;
	/** A blade in something: time nearly stands still for the hand (Stuck, seconds), then comes back (Eases, 0 to 1). */
	float Stuck = 0.f, Eases = 1.f;
	bool bNext = false, bTipWas = false;
	FVector TipWas = FVector::ZeroVector, RootWas = FVector::ZeroVector;
	UPROPERTY() TArray<TObjectPtr<UPrimitiveComponent>> Struck;
	/** The cut being drawn: where its end is on the thing, and which point of the blade draws it. */
	TWeakObjectPtr<UPrimitiveComponent> Cutting;
	FVector CutEnd = FVector::ZeroVector;
	int32 CutBy = 0;
	void Fight();
	void Sweep();
	/** Firing on, the aim itself climbs (yaw, pitch), and comes home when he stops. What the hand on the mouse takes back, it has taken back. */
	FVector2D Climb = FVector2D::ZeroVector, ClimbTo = FVector2D::ZeroVector, Climbed = FVector2D::ZeroVector;
	const FGTViewWeapon& Hand() const { return Weapons[Held]; }
	FGTViewWeapon& Hand() { return Weapons[Held]; }
	/** Another one in his hands, at once. */
	void Take(int32 Which);
	bool bMagHome = true, bPulled = false;
	FSpring KickBack, KickTurn, Lag, Bump, View;
	FRotator LookWas = FRotator::ZeroRotator;

	// What the player, or the robot, wants.
	FVector2D WantMove = FVector2D::ZeroVector, WantLook = FVector2D::ZeroVector;
	bool bWantAim = false, bWantFire = false, bWantRun = false, bWantReload = false, bWantDodge = false, bWantHeal = false;
	/** A dodge pressed while he could not yet: kept for 0.3 s. */
	float DodgeAskedAt = -10.f;
	bool bHealed = true;
	void DodgeAndHeal(float DeltaTime);
	void ReadKeys();
	void Robot(float DeltaTime);
	void PressKeys(float DeltaTime);
	float RobotAt = 0.f;
	bool bRobotHolds = false;
	int32 RobotStep = 0;

	void Play(int32 Clip);
	void Shoot();
	void Happens(int32 What);
	void MoveParts();
	/** Where something in front of the eye seems to be in the world: the gun is drawn with a narrower lens than the place. */
	FVector Seen(const FVector& At) const;
};

/** Fire on the floor: no dodge saves him from it, only getting out. */
UCLASS()
class UGTFireDamage : public UDamageType
{
	GENERATED_BODY()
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
