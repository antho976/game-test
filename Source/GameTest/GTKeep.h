#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GTKeep.generated.h"

/** Loads every sound, voice line and movement in the background when the game starts and keeps them, so nothing has to be read from the disk in the middle of a scene or is cleaned away just before it is used. */
UCLASS()
class UGTKeep : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

private:
	UPROPERTY() TArray<TObjectPtr<UObject>> Kept;
};
