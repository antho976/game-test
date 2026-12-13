#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GTCharacter.h"
#include "GTTypes.h"
#include "GTWorld.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UTextRenderComponent;

/** Anything used with the interact key. */
UCLASS(Abstract)
class AGTInteractable : public AActor
{
	GENERATED_BODY()
public:
	AGTInteractable();
	/** Seconds the key has to be held. Zero is a press. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float HoldSeconds = 0.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Mesh;

	virtual FString Prompt(const AGTCharacter* Player) const { return TEXT("USE"); }
	virtual bool CanUse(const AGTCharacter* Player) const { return true; }
	virtual void Use(AGTCharacter* Player) {}
	/** Where the eye and the hand go. */
	virtual FVector FocusPoint() const;
	/** Struck by a bullet or a blow at Speed cm/s. */
	virtual void Shot(const FVector& At, const FVector& Direction, float Speed) {}
	virtual void SaveCheckpoint() {}
	virtual void RestoreCheckpoint() {}
};

UENUM(BlueprintType)
enum class EGTPickupKind : uint8 { Pistol, Ammo, Pipe, Knife, Medkit };

UCLASS()
class AGTPickup : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTPickup();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") EGTPickupKind Kind = EGTPickupKind::Ammo;
	/** Rounds, or swings for a melee weapon, or health. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") int32 Amount = 4;

	virtual FString Prompt(const AGTCharacter* Player) const override;
	virtual bool CanUse(const AGTCharacter* Player) const override;
	virtual void Use(AGTCharacter* Player) override;
	virtual void SaveCheckpoint() override { bTakenAtCheckpoint = bTaken; }
	virtual void RestoreCheckpoint() override { SetTaken(bTakenAtCheckpoint); }
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	void SetTaken(bool bNew);
	bool bTaken = false;
	bool bTakenAtCheckpoint = false;
};

/** A locker. Safe, unless something sees him get in. */
UCLASS()
class AGTHideSpot : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTHideSpot();
	virtual FString Prompt(const AGTCharacter* Player) const override { return TEXT("HIDE"); }
	virtual void Use(AGTCharacter* Player) override;
};

UCLASS()
class AGTDoor : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTDoor();
	virtual FString Prompt(const AGTCharacter* Player) const override { return HoldSeconds > 0.f ? TEXT("FORCE OPEN") : TEXT("OPEN"); }
	virtual bool CanUse(const AGTCharacter* Player) const override { return !bOpen; }
	virtual void Use(AGTCharacter* Player) override;
	virtual void SaveCheckpoint() override { bOpenAtCheckpoint = bOpen; }
	virtual void RestoreCheckpoint() override;
	virtual void Tick(float DeltaTime) override;

private:
	bool bOpen = false;
	bool bOpenAtCheckpoint = false;
	float Slide = 0.f;
};

/** Darkness: he is much harder to see inside. */
UCLASS()
class AGTShadow : public AActor
{
	GENERATED_BODY()
public:
	AGTShadow();
	UPROPERTY(VisibleAnywhere, Category = "GameTest") TObjectPtr<UBoxComponent> Box;
protected:
	virtual void NotifyActorBeginOverlap(AActor* Other) override;
	virtual void NotifyActorEndOverlap(AActor* Other) override;
};

/** Fires once when he walks in: checkpoint, objective, hijack, or waking something. */
UCLASS()
class AGTTrigger : public AActor
{
	GENERATED_BODY()
public:
	AGTTrigger();
	UPROPERTY(VisibleAnywhere, Category = "GameTest") TObjectPtr<UBoxComponent> Box;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bCheckpoint = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Objective;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest", meta = (Bitmask, BitmaskEnum = "/Script/GameTest.EGTHijack")) int32 HijackFlags = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float HijackSeconds = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName WakeTag;
	/** Ends a chase: enemies with this tag vanish again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName SleepTag;

	void SaveCheckpoint() { bFiredAtCheckpoint = bFired; }
	void RestoreCheckpoint() { bFired = bFiredAtCheckpoint; }
protected:
	virtual void BeginPlay() override;
	virtual void NotifyActorBeginOverlap(AActor* Other) override;
private:
	bool bFired = false;
	bool bFiredAtCheckpoint = false;
};

UCLASS()
class AGTGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AGTGameMode();
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") int32 Deaths = 0;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") int32 Checkpoints = 0;

	UFUNCTION(BlueprintCallable, Category = "GameTest") void SaveCheckpoint();
	UFUNCTION(BlueprintCallable, Category = "GameTest") void RestoreCheckpoint();
	void PlayerDied();
	virtual void StartPlay() override;

private:
	FGTPlayerSnapshot Snapshot;
	FString ObjectiveAtCheckpoint;
	FTimerHandle RespawnTimer;
};
