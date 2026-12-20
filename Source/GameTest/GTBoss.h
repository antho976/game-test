#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GTView.h"
#include "GTBoss.generated.h"

class UCapsuleComponent;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

/** One of his moves, as in planning/boss-lamplighter.md and Art/Boss/attacks.json. Times from the start of the tell, in seconds. */
struct FGTBossMove
{
	const TCHAR* Name;
	int32 Phase;                 // 1, 2, or 3 for both
	float HitAt[2];              // when each blow lands; 0 for none
	float HitFor;                // how long each blow hurts
	float Open;                  // after the last blow, until he moves again
	float Damage;
	FLinearColor Flare;          // the colour of the tell
};

/** What he is doing. */
enum class EGTBossState : uint8 { Waiting, Walking, Prowling, Attacking, Staggered, Changing, Dead };

/**
 * The Lamplighter, a grey stand-in for now: boxes and tubes, a lamp on a pole, and the whole table of moves.
 * His tells are light: the lamp (in the second phase his burning arm) flares before every blow.
 */
UCLASS()
class AGTLamplighter : public AActor
{
	GENERATED_BODY()
public:
	AGTLamplighter();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual float TakeDamage(float Amount, struct FDamageEvent const& Event, AController* By, AActor* Causer) override;

	static constexpr float FullHealth = 2400.f;
	float Health = FullHealth;
	int32 Phase = 1;
	EGTBossState State = EGTBossState::Waiting;
	/** The move under way, -1 for none, and how far into it he is. */
	int32 MoveIndex = -1;
	float MoveTime = 0.f;
	static const FGTBossMove Moves[6];

	/** Seconds until the next blow of this move lands, or a large number. What a player can read from the light. */
	float NextHitIn() const;
	/** Seconds since the tell began to show; negative while it has not. */
	float TellShownFor() const;
	bool HasLamp() const { return Phase == 1 && !bThrown; }
	FVector LampAt() const;
	FVector HeadAt() const;
	FVector FireAt = FVector::ZeroVector;
	float FireFrom = -100.f, FireUntil = -100.f;
	bool FireBurns(float At) const { return At >= FireFrom && At < FireUntil; }

	/** Back to the start, whole again. */
	void StartAgain();
	/** Damage done to him in each state: walking, attacking, open, staggered. For the robots' report. */
	float DoneWalking = 0.f, DoneAttacking = 0.f, DoneOpen = 0.f, DoneStaggered = 0.f;
	int32 Staggers = 0, LampHits = 0;
	/** The arena's lights, which the dark move puts out. */
	TArray<TWeakObjectPtr<class ULightComponent>> RoomLights;
	TArray<float> RoomPower;

private:
	UPROPERTY() TObjectPtr<UCapsuleComponent> Body;
	UPROPERTY() TObjectPtr<USceneComponent> Frame;
	UPROPERTY() TObjectPtr<USceneComponent> Arm;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Torso;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Head;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> LegLeft;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> LegRight;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ArmMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Pole;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Lamp;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Fire;
	UPROPERTY() TObjectPtr<UPointLightComponent> LampLight;
	UPROPERTY() TObjectPtr<UPointLightComponent> ArmLight;
	UPROPERTY() TObjectPtr<UPointLightComponent> FireLight;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> LampLook;

	AGTGunner* Foe() const;
	float Clock() const;
	void Choose(float Distance);
	void Begin(int32 Which);
	void RunMove(float DeltaTime, float Distance);
	/** Whether Elias stands where this blow lands. */
	bool Reaches(int32 Which) const;
	void LampBack();
	void Hurt(float Amount, const TCHAR* What, bool bFire);
	void Pose(float DeltaTime);
	void FaceFoe(float DeltaTime, float Rate);
	void Walk(float DeltaTime, float Rate, float Stop);
	void Lights(float DeltaTime);
	void SetRoom(float Much);

	FVector Start = FVector::ZeroVector;
	float StateTime = 0.f, WalkFor = 1.5f, LastDark = -100.f, LastThrow = -100.f, DimUntil = -100.f, Since = 0.f;
	int32 Last[2] = { -1, -1 };
	int32 LampHitsNow = 0;
	bool bStruck[2] = { false, false };
	bool bThrown = false;
	FVector ThrowFrom = FVector::ZeroVector, ThrowTo = FVector::ZeroVector, LungeFrom = FVector::ZeroVector, LungeWay = FVector::ForwardVector;
	float LungeFar = 700.f, RoomNow = 1.f;
	/** Where the pole is held: pitch and yaw of the arm, eased towards what the move wants. */
	FRotator ArmNow = FRotator::ZeroRotator;
	float Bend = 0.f, Flare = 0.f;
	FLinearColor FlareColor = FLinearColor::White;
	float StepClock = 0.f;
	int32 CountSaid = 0;
};

/** The boss bar, and Elias's health, stamina and syringes, over the range's crosshair. */
UCLASS()
class AGTBossHud : public AGTRangeHud
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
};

/**
 * The grey fight: builds the round room at the foot of the stairs in an empty map, puts Elias at the door and the Lamplighter in the middle,
 * brings Elias back after a death, and lets a robot play (gt.BossRobot) for gt.BossFights fights. Open with
 * /Engine/Maps/Entry?game=/Script/GameTest.GTBossMode
 */
UCLASS()
class AGTBossMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AGTBossMode();
	virtual AActor* FindPlayerStart_Implementation(AController* Player, const FString& IncomingName) override;
	virtual void StartPlay() override;
	virtual void Tick(float DeltaTime) override;

	UPROPERTY() TObjectPtr<AGTLamplighter> Boss;
	FTransform Door;
	/** Seconds since he died, or negative while he lives. */
	float DeadFor = -1.f;
	int32 Fight = 0;
	float FightFrom = 0.f;
	FString Ending;

private:
	void Build();
	void Drive(AGTGunner* Him);
	void EndFight(const TCHAR* How);
	UPROPERTY() TObjectPtr<AActor> Start;
	bool bBuilt = false, bDriven = false;
	int32 Won = 0, Died = 0, Lived = 0;
	float AllTime = 0.f;
	TMap<FString, int32> KilledBy;
};
