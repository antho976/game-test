#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GTSets.h"
#include "GTArea.generated.h"

class ULightComponent;
class UMaterialInstanceDynamic;

/** Makes lamps fail: the lights and the glowing part of the fitting dim and come back together. */
UCLASS()
class AGTFlicker : public AActor
{
	GENERATED_BODY()
public:
	AGTFlicker();
	/** The lights and the models that belong to this lamp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TArray<TObjectPtr<AActor>> Lamps;
	/** Seconds between two failures, on average. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Every = 6.f;
	/** How dark it gets in between: 0 goes out, 0.7 only dips. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Low = 0.f;
	/** Chance that a failure ends with a second or so of darkness. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Dark = 0.3f;
	virtual void Tick(float DeltaTime) override;
protected:
	virtual void BeginPlay() override;
private:
	UPROPERTY() TArray<TObjectPtr<ULightComponent>> Lights;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Glows;
	TArray<float> Full;
	FRandomStream Chance;
	float Wait = 2.f, Now = 1.f, Shown = -1.f;
	int32 Left = 0;
};

/** The weather with its own rain: fine drizzle instead of the downpour of the opening. Looks for MI_<Look>0 to 2 in /Game/Area1/Materials. */
UCLASS()
class AGTDrizzle : public AGTWeather
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Look = TEXT("Drizzle");
protected:
	virtual void BeginPlay() override;
};
