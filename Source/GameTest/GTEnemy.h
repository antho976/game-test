#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GTTypes.h"
#include "GTVault.h"
#include "GTEnemy.generated.h"

class AGTCharacter;
class UAnimSequence;
class UGTPossessedAnimInstance;
class UPointLightComponent;

/** The way one of them stands, walks and runs. The clips are in Elias/Anims/Acts, the speeds are what they were made at. */
struct FGTManner { const TCHAR* Stand; const TCHAR* Walk; float WalkSpeed; const TCHAR* Run; float RunSpeed; };

/** One hit: how hard, where, and which way it was going. */
struct FGTBlow
{
	float Amount = 0.f;
	FName Bone;
	FVector Way = FVector::ForwardVector, At = FVector::ZeroVector;
	float Stagger = 0.8f;
	bool bBullet = false;
	/** Dies without a sound or a struggle: taken from behind. */
	bool bQuiet = false;
	bool IsHead() const { const FString N = Bone.ToString(); return N == TEXT("head") || N.StartsWith(TEXT("neck")) || N.StartsWith(TEXT("FACIAL")); }
	bool IsLeg() const { const FString N = Bone.ToString(); return N.StartsWith(TEXT("thigh")) || N.StartsWith(TEXT("calf")) || N.StartsWith(TEXT("foot")) || N.StartsWith(TEXT("ball")); }
	bool IsArm() const { const FString N = Bone.ToString(); return N.StartsWith(TEXT("clavicle")) || N.StartsWith(TEXT("upperarm")) || N.StartsWith(TEXT("lowerarm")) || N.StartsWith(TEXT("hand")); }
	bool IsLeft() const { return Bone.ToString().EndsWith(TEXT("_l")); }
};

USTRUCT(BlueprintType)
struct FGTEnemyTuning
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SightRange = 1400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SightHalfAngle = 55.f;
	/** Seconds in plain view, close up, before it is sure. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float NoticeTime = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Hearing = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float WalkSpeed = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float HuntSpeed = 380.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Health = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Damage = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AlertDelay = 1.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AlertRadius = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bUnkillable = false;
};

UCLASS()
class AGTEnemy : public ACharacter
{
	GENERATED_BODY()
public:
	AGTEnemy();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") EGTEnemyType Type = EGTEnemyType::Listener;
	/** Filled from Type when play starts, unless bCustomTuning is set. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FGTEnemyTuning Tuning;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bCustomTuning = false;
	/** Waits, hidden, until a trigger with this tag wakes it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName DormantTag;
	/** Which of the people it is: body, coat and manner. Below zero, where it stands decides. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") int32 Look = -1;

	/** Drags itself from one of these places to the next, standing at each for a while. Empty: it stays where it is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TArray<FVector> Round;

	UPROPERTY(BlueprintReadOnly, Category = "GameTest") EGTAwareness Awareness = EGTAwareness::Unaware;
	/** 0 to 1. Suspicious from 0.35, hunting at 1. */
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Notice = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Health = 100.f;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") bool bGrabbed = false;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") bool bDormant = false;
	/** Shown through walls by the chip sweep until this time. */
	float RevealedUntil = 0.f;

	/** Its arms are on the way to him and have not landed yet. */
	bool IsStriking() const { return Strike && !bStruck && Awareness == EGTAwareness::Hunting; }
	bool CanSense() const { return Awareness != EGTAwareness::Dead && !bGrabbed && !bDormant; }
	bool CanBeTakenDown(const AGTCharacter* Player) const;

	void HearNoise(const FVector& Location, float Strength);
	void Investigate(const FVector& Location);
	void BeginHunt(const FVector& PlayerLocation, bool bTold = false);
	void Wake();
	void Sleep();
	void Grab();
	void TakeHit(const FGTBlow& Blow);
	const FGTManner& Manner() const;
	FVector HeadAt() const;

	void SaveCheckpoint();
	void RestoreCheckpoint();

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void ApplyTypeDefaults();
	void Dress();
	int32 LookIndex() const;
	void SetAwareness(EGTAwareness New);
	void SetDormant(bool bNew);
	float SeePlayer(const AGTCharacter* Player) const;
	/** A closed door in its way does not stop it. */
	void TickDoors(float DeltaTime);
	float NextDoor = 0.f;
	void TickRound(float DeltaTime);
	int32 RoundAt = 0;
	float Waits = 3.f;
	void TickCalm(float DeltaTime);
	void TickHunt(float DeltaTime, AGTCharacter* Player, bool bSees);
	void TickHead(float DeltaTime, const AGTCharacter* Player, bool bSees);
	void TickSounds(float DeltaTime);
	void TickLamp(float DeltaTime);
	/** A move of the whole body that also carries it along. */
	void Perform(const TCHAR* Clip, float Rate = 1.f, float BlendIn = 0.1f, float BlendOut = 0.25f, bool bWholeBody = true);
	/** Carries it as far as the move went this frame. False when the move is over. */
	bool TickMove(float DeltaTime);
	void EndMove(float BlendOut);
	void TickFall(float DeltaTime);
	void GoLimp();
	void GoTo(const FVector& Location, float Speed);
	void Halt();
	void Face(const FVector& Location, float DeltaTime, float Rate = 6.f);
	void Die(const FGTBlow& Blow);
	UGTPossessedAnimInstance* Anim() const;

	UPROPERTY() TArray<TObjectPtr<UPrimitiveComponent>> Worn;
	UPROPERTY() TObjectPtr<UPointLightComponent> Lamp;
	UPROPERTY() TObjectPtr<UAnimSequence> Doing;
	float DoingAt = 0.f, DoingRate = 1.f;
	FGTBlow Last;
	/** Falling: how long, what still carries it, and whether the body has been left to itself. */
	float FallTime = 0.f, LimpAfter = 0.f;
	FVector Carry = FVector::ZeroVector;
	bool bLimp = false, bAsleep = false;
	/** A round in the leg stays there. */
	float Lame = 1.f;
	/** Seconds it stares before it comes. */
	float Startle = 0.f;
	const struct FGTStrike* Strike = nullptr;
	bool bStruck = false;
	int32 Swings = 0;
	float Stride = 0.f, NextBreath = 0.f, NextTic = 0.f, Tic = 0.f, TicSide = 1.f, LampPower = 0.f;

	FTransform Home;
	FVector LastStimulus = FVector::ZeroVector;
	FVector MoveGoal = FVector::ZeroVector;
	float StateTime = 0.f;
	float UnseenTime = 0.f;
	float StaggerLeft = 0.f;
	// Blows by hand it has reeled from in a row, and when the last one was.
	int32 Reeled = 0;
	float ReeledAt = -10.f;
	float AttackCooldown = 0.f;
	/** How long it has wanted to move but couldn't. */
	float StuckTime = 0.f;
	/** Left to walk straight on, where no path leads. */
	float StepDown = 0.f;
	int32 Tries = 0;
	FGTVault Vault;
	bool bReturning = false;
	bool bDeadAtCheckpoint = false;
	bool bDormantAtCheckpoint = false;
	FTransform MeshHome;
};
