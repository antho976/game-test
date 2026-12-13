#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GTRobot.generated.h"

class AGTCharacter;
class AGTProp;
class AGTScene;
enum class EGTBeat : uint8;

/**
 * Plays the opening with the same keys a person has, to check that it can be finished. Only with gt.Robot 1.
 * It writes what it does to the log, each line starting with ROBOT.
 */
UCLASS()
class UGTRobot : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UGTRobot, STATGROUP_Tickables); }

private:
	void Press(const FKey& Key, bool bDown);
	/** Walks there. True once he is closer than Near. */
	bool WalkTo(const FVector& To, float Near, bool bRun = false);
	void LookAt(const FVector& At);
	/** One short press of the use key, not more often than every second. */
	void Use(const TCHAR* Why);
	void PlayTable();
	void PlayPack();
	AGTProp* Nearest(TFunctionRef<bool(const AGTProp*)> Wanted) const;

	UPROPERTY() TObjectPtr<AGTScene> Scene;
	UPROPERTY() TObjectPtr<AGTCharacter> Him;
	TSet<FKey> Down;
	TSet<TWeakObjectPtr<AActor>> GaveUp;
	TWeakObjectPtr<AActor> Goal;
	FVector Was = FVector::ZeroVector;
	EGTBeat Beat{};
	float InBeat = 0.f, Step = 0.f, Stuck = 0.f, Aside = 0.f, SinceUse = 9.f, OnGoal = 0.f;
	int32 Tries = 0, Point = 0;
	bool bLeft = false, bDone = false;
};
