#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GTHiveSubsystem.generated.h"

class AGTEnemy;

/** Warden: every possessed is one mind. Carries sound to the enemies, and spreads an alert after a delay. */
UCLASS()
class UGTHiveSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	void Register(AGTEnemy* Enemy) { Enemies.AddUnique(Enemy); }
	void Unregister(AGTEnemy* Enemy) { Enemies.Remove(Enemy); }
	const TArray<TObjectPtr<AGTEnemy>>& GetEnemies() const { return Enemies; }

	/** Radius is how far the sound carries in the open. Walls cut it down. */
	UFUNCTION(BlueprintCallable, Category = "GameTest")
	void ReportNoise(FVector Location, float Radius, bool bHole = false);   // bHole: where a round went in. One that already hunts him is not led away by it

	/** Call when an enemy starts hunting. Its neighbours learn of it after its alert delay, unless it dies first. */
	void StartAlert(AGTEnemy* Source, const FVector& PlayerLocation);

	void ClearAlerts();

	/** Asked by one that is about to go for him. Yes means the others wait a moment. */
	bool MayStrike();
	/** The more often he died here, the longer they wait between blows. */
	void SetBreather(int32 TimesDied);

private:
	void SpreadAlert(TWeakObjectPtr<AGTEnemy> Source, FVector PlayerLocation);

	UPROPERTY() TArray<TObjectPtr<AGTEnemy>> Enemies;
	TArray<FTimerHandle> Pending;
	float NextStrike = 0.f, Breather = 0.85f;
};
