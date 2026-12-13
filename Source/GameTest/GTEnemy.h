#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GTTypes.h"
#include "GTVault.h"
#include "GTEnemy.generated.h"

class AGTCharacter;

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

	UPROPERTY(BlueprintReadOnly, Category = "GameTest") EGTAwareness Awareness = EGTAwareness::Unaware;
	/** 0 to 1. Suspicious from 0.35, hunting at 1. */
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Notice = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Health = 100.f;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") bool bGrabbed = false;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") bool bDormant = false;
	/** Shown through walls by the chip sweep until this time. */
	float RevealedUntil = 0.f;

	bool CanSense() const { return Awareness != EGTAwareness::Dead && !bGrabbed && !bDormant; }
	bool CanBeTakenDown(const AGTCharacter* Player) const;

	void HearNoise(const FVector& Location, float Strength);
	void Investigate(const FVector& Location);
	void BeginHunt(const FVector& PlayerLocation);
	void Wake();
	void Sleep();
	void Grab();
	void TakeHit(float Amount, bool bHead, const FVector& Direction, float StaggerTime);

	void SaveCheckpoint();
	void RestoreCheckpoint();

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void ApplyTypeDefaults();
	void SetAwareness(EGTAwareness New);
	void SetDormant(bool bNew);
	float SeePlayer(const AGTCharacter* Player) const;
	void TickCalm(float DeltaTime);
	void TickHunt(float DeltaTime, AGTCharacter* Player, bool bSees);
	void GoTo(const FVector& Location, float Speed);
	void Halt();
	void Face(const FVector& Location, float DeltaTime, float Rate = 6.f);
	void Die(const FVector& Push);
	void Speak(const TCHAR* Line);

	FTransform Home;
	FVector LastStimulus = FVector::ZeroVector;
	FVector MoveGoal = FVector::ZeroVector;
	float StateTime = 0.f;
	float UnseenTime = 0.f;
	float StaggerLeft = 0.f;
	float AttackWindup = -1.f;
	float AttackCooldown = 0.f;
	float NextLine = 0.f;
	/** How long it has wanted to move but couldn't. */
	float StuckTime = 0.f;
	FGTVault Vault;
	int32 LineIndex = 0;
	bool bReturning = false;
	bool bDeadAtCheckpoint = false;
	bool bDormantAtCheckpoint = false;
	FTransform MeshHome;
};
