#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GTAreaRobot.generated.h"

class AGTCharacter;
class AGTEnemy;
class AGTInteractable;

/**
 * Plays an area with the same keys a person has: takes the loot on the way, opens the doors, shoots or strikes what comes for him, lifts the shutter
 * and gets out. Only with gt.Robot 1, in a map that has a way out. gt.RobotQuiet 1: goes crouched and leaves the gun alone until it is found out.
 * It writes what it does to the log, each line starting with ROBOT.
 */
UCLASS()
class UGTAreaRobot : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UGTAreaRobot, STATGROUP_Tickables); }

private:
	void Press(const FKey& Key, bool bDown);
	/** One short press, not more often than Gap seconds. */
	bool Tap(const FKey& Key, float Gap);
	void LookAt(const FVector& At, float Rate);
	void WalkTo(const FVector& To, bool bRun);
	void LetGo();
	void Plan();
	bool Fight();
	void InTheWay(const AGTEnemy* One) const;
	/** Unseen: gets behind those on the way and takes them down, and waits out of sight of those who look his way. */
	bool Sneak();
	bool CanSee(const AGTEnemy* One, const FVector& At, const AActor* Through = nullptr) const;
	void Watch();
	AGTEnemy* Threat() const;

	UPROPERTY() TObjectPtr<AGTCharacter> Him;
	TArray<TWeakObjectPtr<AActor>> Todo;
	TSet<FKey> Down;
	TMap<FKey, float> Tapped;
	FVector Was = FVector::ZeroVector;
	float Time = 0.f, Step = 0.f, OnGoal = 0.f, Stuck = 0.f, Aside = 0.f, AimFor = 0.f;
	float LastHealth = 100.f;
	int32 LastDeaths = 0, LastKilled = 0;
	TMap<TWeakObjectPtr<AGTEnemy>, float> Tried, Healths, Stood;
	TMap<TWeakObjectPtr<AGTEnemy>, uint8> Moods;
	FVector Hidden = FVector::ZeroVector, NoWay = FVector::ZeroVector;
	TWeakObjectPtr<AActor> Listened, Lifted;
	bool bRobbed = false, bBack = false;
	float Waiting = 0.f;
	bool bLeft = false, bDone = false, bPlanned = false;
};
