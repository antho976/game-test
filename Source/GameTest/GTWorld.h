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

/**
 * A door that swings away from whoever opens it. With HoldSeconds it is a roller shutter: it climbs while the key is held, loudly, and comes down
 * again when he lets go before it is up.
 */
UCLASS()
class AGTDoor : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTDoor();
	/** Barred on the far side: opens only for someone on the side its +X points to. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bOneSide = false;
	/** Which edge the hinges are on, seen along +X: the left, or the right. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bHingesRight = false;
	/** Lifting the shutter wakes everything that waits with this tag. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName WakeTag;
	virtual FString Prompt(const AGTCharacter* Player) const override { return IsShutter() ? TEXT("LIFT") : IsBarredFor(Player) ? TEXT("BARRED ON THE OTHER SIDE") : bOneSide ? TEXT("LIFT THE BAR") : TEXT("OPEN"); }
	virtual bool CanUse(const AGTCharacter* Player) const override { return !bOpen; }
	virtual void Use(AGTCharacter* Player) override;
	/** One of them goes through it: slowly, or thrown open when it is after him. False when it is barred or a shutter. */
	bool Shove(const AActor* Who, bool bHard);
	virtual FVector FocusPoint() const override;
	virtual void Shot(const FVector& At, const FVector& Direction, float Hard) override {}
	virtual void SaveCheckpoint() override { bOpenAtCheckpoint = bOpen; SideAtCheckpoint = Side; }
	virtual void RestoreCheckpoint() override;
	virtual void Tick(float DeltaTime) override;
	UFUNCTION(BlueprintCallable, Category = "GameTest") bool IsOpen() const { return bOpen; }
	void Block();
	void GiveWay(const class ACharacter* Who, float DeltaTime);
	bool IsShutter() const { return HoldSeconds > 0.f; }
	bool IsBarredFor(const AActor* Who) const;

protected:
	virtual void BeginPlay() override;

private:
	void Place();
	FTransform Shut;
	FVector Hinge = FVector::ZeroVector;
	float Tall = 200.f;
	bool bOpen = false;
	bool bOpenAtCheckpoint = false;
	/** Which way it goes, 1 or -1, and how far it is: degrees for a door, 0 to 1 for a shutter. */
	float Side = 1.f, SideAtCheckpoint = 1.f, Swing = 0.f, Speed = 0.f, Force = 1.f;
	/** Where it has come to stand open. */
	float Rest = 96.f;
	bool bLifting = false;
	void Open(const AActor* Who, float Hard);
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

	/** He got away: the area is over. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bFinish = false;
	/** He has had his pistol all along: handed to him here, with this many rounds in it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") int32 PistolRounds = 0;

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
	/** The end of the area: everything stops, and the display says how it went. */
	void Finish();
	/** From the very start again. */
	void Again();
	/** When he got out, and how many rounds he fired. Below zero: still in it. */
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float FinishedAt = -1.f;
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") int32 Fired = 0;
	int32 Killed() const;
	virtual void StartPlay() override;

private:
	FGTPlayerSnapshot Snapshot;
	FString ObjectiveAtCheckpoint;
	/** How often he died since the last checkpoint. */
	int32 DiedHere = 0;
	FTimerHandle RespawnTimer;
};
