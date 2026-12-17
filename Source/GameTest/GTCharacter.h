#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "GTTypes.h"
#include "GTActs.h"
#include "GTVault.h"
#include "GTCharacter.generated.h"

class AGTEnemy;
class AGTHinge;
class AGTInteractable;
class AGTProp;
class UPhysicsHandleComponent;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UPointLightComponent;
class USpringArmComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
struct FInputActionValue;

UENUM(BlueprintType)
enum class EGTMelee : uint8 { Fists, Pipe, Knife };

/** What a checkpoint gives back. */
USTRUCT()
struct FGTPlayerSnapshot
{
	GENERATED_BODY()
	FTransform Transform;
	FRotator Control = FRotator::ZeroRotator;
	float Health = 100.f;
	bool bHasPistol = false;
	int32 Loaded = 0;
	int32 Reserve = 0;
	EGTMelee Melee = EGTMelee::Fists;
	int32 MeleeUses = 0;
};

UCLASS()
class AGTCharacter : public ACharacter
{
	GENERATED_BODY()
public:
	AGTCharacter();

	// --- Tuning. Change these in the editor's details panel while playing.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Move") float CrouchSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Move") float WalkSpeed = 230.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Move") float AimSpeed = 170.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Move") float SprintSpeed = 500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Noise") float CrouchNoise = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Noise") float WalkNoise = 380.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Noise") float SprintNoise = 1100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Noise") float ShotNoise = 3200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Weapons") float PistolDamage = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Weapons") int32 MagazineSize = 7;
	/** The undecided chip ability. Turn it off here to play without it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Chip") bool bSweepEnabled = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Chip") float SweepCost = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Chip") float SweepRadius = 2200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GT|Chip") float StrainRecovery = 4.f;

	// --- State, read by the interface and by tests.
	UPROPERTY(BlueprintReadOnly, Category = "GT") float Health = 100.f;
	UPROPERTY(BlueprintReadOnly, Category = "GT") float Strain = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "GT") bool bHasPistol = false;
	UPROPERTY(BlueprintReadOnly, Category = "GT") int32 Loaded = 0;
	UPROPERTY(BlueprintReadOnly, Category = "GT") int32 Reserve = 0;
	UPROPERTY(BlueprintReadOnly, Category = "GT") EGTMelee Melee = EGTMelee::Fists;
	UPROPERTY(BlueprintReadOnly, Category = "GT") int32 MeleeUses = 0;
	UPROPERTY(BlueprintReadOnly, Category = "GT") bool bAiming = false;
	UPROPERTY(BlueprintReadOnly, Category = "GT") bool bSprinting = false;
	UPROPERTY(BlueprintReadOnly, Category = "GT") bool bVaulting = false;
	UPROPERTY(BlueprintReadOnly, Category = "GT") bool bTakedown = false;
	UPROPERTY(BlueprintReadOnly, Category = "GT") float LastNoise = 0.f;
	/** Counted up by shadow volumes. */
	int32 Shadows = 0;
	float LastHurtTime = -10.f;
	float LastShotTime = -10.f;
	float LastNoiseTime = -10.f;
	float LastSweepTime = -10.f;
	float LastHitMarkerTime = -10.f;
	float InteractHeld = 0.f;

	UFUNCTION(BlueprintCallable, Category = "GT") bool IsDead() const { return Health <= 0.f; }
	UFUNCTION(BlueprintCallable, Category = "GT") bool IsHiding() const { return HideSpot.IsValid(); }
	/** 0 is invisible, 1 is standing in the open. */
	UFUNCTION(BlueprintCallable, Category = "GT") float GetVisibility() const;
	UFUNCTION(BlueprintCallable, Category = "GT") void Hijack(UPARAM(meta = (Bitmask, BitmaskEnum = "/Script/GameTest.EGTHijack")) int32 Flags, float Seconds);
	bool IsHijacked(EGTHijack What) const;
	float HijackLeft() const;
	bool WasSeenHiding() const { return bSeenHiding; }
	bool IsReloading() const { return ReloadLeft > 0.f; }
	bool IsBusy() const { return bVaulting || bTakedown || IsDead() || Act.IsActive() || IsReading() || bDirected; }
	/** Bending, reaching up or kneeling to take something or put it down. */
	UFUNCTION(BlueprintCallable, Category = "GT") bool IsActing() const { return Act.IsActive(); }

	void GivePistol(int32 Rounds);
	void GiveMelee(EGTMelee New, int32 Uses);
	void EnterHiding(AActor* Spot, bool bSeen);
	void LeaveHiding();
	void TakeHit(float Amount, AActor* From);
	void MakeNoise(float Radius);
	/** How far the gun has jumped in his hands right now. */
	float GunKick() const;
	float GunTwist() const;
	void LeadLeftHand(FTransform& At, float& Much, FVector& Aside) const;

	/** Leans in over an open book until he moves or presses the key again. */
	void Read(AGTProp* Book);
	UFUNCTION(BlueprintCallable, Category = "GT") void StopReading();
	UFUNCTION(BlueprintCallable, Category = "GT") bool IsReading() const { return Book.IsValid(); }
	/** A cinematic has him: no input, and it says what the camera sees. Alpha 0 gives the view back. */
	void Direct(bool bOn);
	bool IsDirected() const { return bDirected; }
	/** His face: what it says and how he feels. */
	class UGTFaceInstance* Mien() const;
	/** In a scene: who or what he looks at. */
	TWeakObjectPtr<AActor> EyesOn;
	/** In a scene: until this time (seconds of the world) he looks at GlanceSpot instead. Nobody looks at the other all the time. */
	FVector GlanceSpot = FVector::ZeroVector;
	double GlanceUntil = 0.0;
	/** Plays one of his clips with the whole body, for a scene. No name stops at once. Without a blend out, the clip holds to its last frame. */
	UFUNCTION(BlueprintCallable, Category = "GT") void Perform(const FString& Clip, bool bLoop, float BlendIn, float BlendOut = 0.3f, bool bLedHands = false);
	/** Stops: darker or lighter than the room is usually seen. */
	void SetShot(const FVector& At, const FRotator& Turn, float Fov, float Alpha, float Stops = 0.f);
	/** How dark or light the place he is in is shown. Set with the place. */
	float PlaceExposure = -2.6f;
	/** The ground shakes: 1 is a shell beside him. Dies away by itself. */
	float Jolt = 0.f;
	/** What the lens is sharp on in a shot, in cm, and how open it is. 0 keeps everything sharp. */
	float ShotFocus = 0.f, ShotStop = 2.8f;
	/** In a scene he may still look around with the mouse. */
	bool bMayLook = false;
	/** The opening is playing: no punches, and no jump back to the checkpoint, which would be in another place. */
	bool bInStory = false;
	/** The pause screen: what is picked on it, how fast he looks around, and whether he was asked once if he wants to quit. */
	enum { PauseBack, PauseLook, PauseQuit, PauseRows };
	int32 PauseRow = PauseBack;
	float LookSpeed = 1.f;
	bool bSureToQuit = false;
	/** For a scene that moves him: run, take this, put down what he holds. */
	void Hurry(bool bOn) { bWantsSprint = bOn; }
	bool TakeNow(AGTInteractable* Item) { return Act.Take(this, Item); }
	bool PutNow(const FVector& Where) { AGTProp* Prop = Held.Get(); return Prop && Act.Put(this, Prop, &Where); }
	/** Asked before he sets something down. True: somebody else has taken it from him. */
	DECLARE_DELEGATE_RetVal_OneParam(bool, FGTStow, AGTProp*);
	FGTStow OnStow;
	/** Interact is held down, whatever else is going on. */
	bool IsPressing() const;
	/** Seconds he has been holding the key on this thing. 0: he is not. */
	float HoldingOn(const AGTInteractable* Item) const { return Using.Get() == Item ? FMath::Max(0.001f, InteractHeld) : 0.f; }
	/** Lets go of what he carries, standing exactly here. */
	void SetDownAt(const FVector& Centre);
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& Out) override;

	AGTEnemy* FindTakedown() const;
	AGTInteractable* FindInteractable() const;
	void PickUp(AGTProp* Prop);
	/** Sets down what he carries, or throws it. */
	UFUNCTION(BlueprintCallable, Category = "GT") void DropHeld(bool bThrow);
	/** Also what needs two hands goes with the right one, for a move that a scene plays. */
	void KeepInHand();
	UFUNCTION(BlueprintCallable, Category = "GT") AGTProp* GetHeld() const { return Held.Get(); }
	/** What the prompt is on right now. */
	UFUNCTION(BlueprintCallable, Category = "GT") AGTInteractable* GetLookedAt() const { return FindInteractable(); }
	/** Something is in his right hand that the fingers should close around. */
	bool IsHoldingPistol() const { return PistolMesh->IsVisible(); }
	bool HasMagazineInHand() const;
	bool IsHoldingWeapon() const { return PistolMesh->IsVisible() || MeleeMesh->IsVisible(); }
	bool IsGripping() const { return Gripped.IsValid(); }

	/** Where each hand should be and how strongly: 0 is left, 1 is right. Read by the animation. */
	FVector HandAt[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HandAlpha[2] = { 0.f, 0.f };
	bool bGripPoint = false;
	/** Where he stood when HandAt was worked out. With bHandRides the hand keeps its place beside him while he moves on. */
	FTransform HandFrom;
	bool bHandRides = false;
	/** How far the fingers of the right hand close round what it holds, and how far the palm turns up under it, in degrees. */
	float HoldClose = 0.f, HoldTurn = 0.f;
	/** The left hand closes on its point too, as on the lever. */
	bool bGripBoth = false;
	/** For this frame: the hands hold something the scene moves, at these points and this firmly. 0 is left, 1 is right. */
	void Hold(const FVector& Left, const FVector& Right, float LeftFirm, float RightFirm) { HoldAt[0] = Left; HoldAt[1] = Right; HoldFirm[0] = LeftFirm; HoldFirm[1] = RightFirm; }
	FVector HoldAt[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HoldFirm[2] = { 0.f, 0.f };

	FGTPlayerSnapshot TakeSnapshot() const;
	void RestoreSnapshot(const FGTPlayerSnapshot& Snapshot);

	/** For the scene: he set something down, or opened and closed a book. */
	DECLARE_DELEGATE_OneParam(FGTSetDown, AGTProp*);
	DECLARE_DELEGATE_TwoParams(FGTRead, AGTProp*, bool);
	FGTSetDown OnSetDown;
	FGTRead OnRead;

	virtual void Tick(float DeltaTime) override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
	virtual void PawnClientRestart() override;

protected:
	virtual void BeginPlay() override;

private:
	void BuildBody();
	void BuildInput();
	void OnMove(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnCrouch();
	void OnVault();
	void OnAttack();
	void OnReload();
	void OnSwapShoulder();
	void OnSweep();
	void OnInteractStart();
	void OnInteractEnd();
	void OnPause();
	void PauseMove(int32 Rows, int32 Steps);
	void PausePick();
	void OnRestart();
	void OnSpin(const FInputActionValue& Value);
	void TickHands(float DeltaTime);
	void Reach(const FVector& At, float Seconds);
	/** Takes his hands off everything, without finishing what they were doing. */
	void LetGo();
	/** Out of a crouch right now, wherever he is. */
	void StandUp();
	/** The pause screen closed a moment ago, by a key that is still down. */
	bool JustResumed() const { return ResumedFrame && GFrameCounter <= ResumedFrame + 2; }
	uint64 ResumedFrame = 0;

	void Shoot();
	void Swing();
	void FinishSwing();
	void BeginTakedown(AGTEnemy* Target);
	void TickTakedown(float DeltaTime);
	void TickCamera(float DeltaTime);
	void TickFootsteps(float DeltaTime);
	void TickHeldWeapon(float DeltaTime);
	void UpdateWeaponMeshes();
	void PlayMove(const TCHAR* Path, bool bWholeBody, float Rate = 1.f, float BlendOut = 0.2f);
	void Overload();

	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Boom;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	/** Face, clothes and hair. They follow the mesh, which holds the skeleton and his hands. */
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UPrimitiveComponent>> BodyParts;
	/** Where a weapon sits in his right palm. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Palm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> PistolMesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> MeleeMesh;

	UPROPERTY(VisibleAnywhere) TObjectPtr<class UGTGun> Gun;
	/** A faint light on him alone, so he doesn't turn into a black shape in dark rooms. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Edge;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPhysicsHandleComponent> Grip;

	/** One hand is enough for it: it sits in that hand, and the hand has its own place beside him. */
	void TakeInHand(AGTProp* Prop);
	void LeaveHand(AGTProp* Prop);
	void TickInHand(AGTProp* Prop, float DeltaTime);

	TWeakObjectPtr<AGTProp> Held;
	bool bInHand = false;
	/** Its size as it stood when he took it, its middle in its own space, and where that was. */
	FVector HeldSize = FVector::ZeroVector, HeldMiddle = FVector::ZeroVector, HeldWas = FVector::ZeroVector;
	float HeldFor = 0.f, CarryAlpha = 0.f;
	FGTAct Act;
	TWeakObjectPtr<AGTProp> Book;
	float ReadAlpha = 0.f;
	FVector ReadFrom = FVector::ZeroVector;
	FRotator ReadTurn = FRotator::ZeroRotator;
	bool bDirected = false;
	FVector ShotAt = FVector::ZeroVector;
	FRotator ShotTurn = FRotator::ZeroRotator;
	float ShotFov = 60.f, ShotAlpha = 0.f, ShotStops = 0.f;
	TWeakObjectPtr<AGTProp> LampPressed;
	TWeakObjectPtr<AGTHinge> Gripped;
	FQuat HeldTurn = FQuat::Identity;
	float HeldSpin = 0.f, HeldLost = 0.f;
	float PressTime = 0.f, GripMoved = 0.f;
	FVector2D GripLook = FVector2D::ZeroVector;
	FVector ReachAt = FVector::ZeroVector;
	float ReachLeft = 0.f;
	mutable uint64 FoundFrame = 0;
	mutable TWeakObjectPtr<AGTInteractable> Found;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;

	TWeakObjectPtr<AActor> HideSpot;
	FTransform BeforeHiding;
	bool bSeenHiding = false;

	TWeakObjectPtr<AGTEnemy> TakedownTarget;
	float TakedownTime = 0.f;

	FGTVault Vault;
	/** Space was pressed a moment ago: climb as soon as there is something in reach. */
	float VaultWanted = 0.f;

	TMap<EGTHijack, float> HijackUntil;
	TWeakObjectPtr<AGTInteractable> Using;
	float ReloadLeft = 0.f;
	float SwingLeft = 0.f;
	/** Where the blow goes: where he looked when he struck, however he steps meanwhile. */
	FVector SwingWay = FVector::ForwardVector;
	bool bSwingPending = false;
	float StepDistance = 0.f;
	float Shoulder = 1.f;
	float ShoulderNow = 1.f;
	float Kick = 0.f;
	/** What a shot still has to add to the view, and give back: up and to the side, in degrees. */
	FVector2D Climb = FVector2D::ZeroVector, Settle = FVector2D::ZeroVector;
	bool bWantsAim = false;
	bool bWantsSprint = false;
};
