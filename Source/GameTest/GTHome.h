#pragma once

#include "CoreMinimal.h"
#include "GTWorld.h"
#include "GTHome.generated.h"

class ULocalLightComponent;
class UPointLightComponent;
class URectLightComponent;
class USpotLightComponent;
class UAudioComponent;
class USoundBase;

/** What a thing is made of: decides how it sounds. */
UENUM(BlueprintType)
enum class EGTSurface : uint8 { Ceramic, Glass, Metal, Wood, Cloth, Paper, Plastic, Stone };

namespace GTSound
{
	/** Plays one of the variants /Game/Home/Sounds/S_<Name>_0, _1, ... at random. */
	void Play(const UObject* World, const TCHAR* Name, const FVector& At, float Volume = 1.f, float Pitch = 1.f);
	USoundBase* Find(const FString& Name);
	class USoundAttenuation* Room();
	const TCHAR* Name(EGTSurface Surface);
}

USTRUCT(BlueprintType)
struct FGTShard
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FVector At = FVector::ZeroVector;
};

/** A loose object: it falls, rolls, knocks and can be carried, thrown and, if it has shards, broken. */
UCLASS()
class AGTProp : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTProp();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Label = TEXT("PICK UP");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") EGTSurface Surface = EGTSurface::Ceramic;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Mass = 0.4f;
	/** Speed into something hard, cm/s, that breaks it. Zero never breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float BreakSpeed = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TArray<FGTShard> Shards;
	/** Anything attached that should go out when this is knocked hard, such as the bulb of a lamp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName FragileDevice;
	/** Lies open: he leans in and reads it instead of taking it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bReadable = false;
	/** Someone asked him for it: he finds it before other things, and half under the furniture too. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bWanted = false;
	/** The way the top of the page points, in its own space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FVector PageTop = FVector(0, 1, 0);
	/** Passed to the material, for example which book spine to show. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Variant = 0.f;

	virtual FString Prompt(const AGTCharacter* Player) const override { return Label; }
	virtual bool CanUse(const AGTCharacter* Player) const override;
	virtual void Use(AGTCharacter* Player) override;
	virtual void Shot(const FVector& At, const FVector& Direction, float Speed) override;
	virtual void SaveCheckpoint() override;
	virtual void RestoreCheckpoint() override;
	virtual void Tick(float DeltaTime) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable, Category = "GameTest") void Break(FVector Direction);
	UFUNCTION(BlueprintCallable, Category = "GameTest") bool IsBroken() const { return bBroken; }
	FVector SpeedBefore() const { return Before; }
	void SetHeld(bool bNew, APawn* By);

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void OnHit(UPrimitiveComponent* Me, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);

private:
	void Mend();
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Pieces;
	FTransform AtCheckpoint;
	bool bBrokenAtCheckpoint = false;
	bool bBroken = false;
	bool bHeld = false;
public:
	/** Being taken or set down by hand, and until it has settled: touching a table on the way is not a blow. */
	bool bCareful = false;
private:
	float LastSound = -1.f;
	float FreeAt = -1.f, HeldFrom = -1.f;
	TWeakObjectPtr<APawn> Holder;
	FVector Before = FVector::ZeroVector;
};

/** A door, drawer, lid or hatch. Simulated on its one axis, so it has weight but never jitters. */
UCLASS()
class AGTHinge : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTHinge();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Label = TEXT("DOOR");
	/** Slides along Axis instead of turning about it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bSlides = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FVector Axis = FVector::UpVector;
	/** How far it opens: degrees, or centimetres. The sign is the direction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Open = 100.f;
	/** Where a hand takes hold of it, in its own space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FVector Handle = FVector::ZeroVector;
	/** Bigger is heavier: slower to start and to stop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Weight = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bLocked = false;
	/** Switched on while it stands open, like the light in a fridge. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName OpenDevice;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Sound = TEXT("Cupboard");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Noise = 90.f;

	virtual FString Prompt(const AGTCharacter* Player) const override;
	virtual FVector FocusPoint() const override;
	virtual void Use(AGTCharacter* Player) override { Tap(Player); }
	virtual void Shot(const FVector& At, const FVector& Direction, float Speed) override { Push(At, Direction * Speed * 0.06f); }
	virtual void SaveCheckpoint() override { AtCheckpoint = Turned; }
	virtual void RestoreCheckpoint() override;
	virtual void Tick(float DeltaTime) override;
	virtual void NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;

	/** A short press: swing all the way. */
	void Tap(AGTCharacter* Player);
	/** Held by the hand: Amount follows the mouse, in centimetres at the handle. */
	void Drag(float Centimetres, float DeltaTime);
	void Push(const FVector& At, const FVector& Velocity);
	/** The way the handle moves when it opens, unit length. */
	FVector HandleDirection() const;
	UFUNCTION(BlueprintCallable, Category = "GameTest") float Opened() const { return Open != 0.f ? Turned / Open : 0.f; }
	bool bGrabbed = false;

protected:
	virtual void BeginPlay() override;

private:
	FTransform PlaceFor(float Value) const;
	float Radius() const;
	void Rattle();
	FTransform Closed;
	float Turned = 0.f, Rate = 0.f, AtCheckpoint = 0.f;
	float Target = 0.f;
	bool bHasTarget = false;
	bool bLatched = true;
	float Shake = 0.f;
	float Blocked = 0.f;
};

UENUM(BlueprintType)
enum class EGTGlow : uint8 { Led, Filament, Tube, Coil, Screen };

/** Something that runs on power: lamps, strips, the hob, the screen. Switches find it by name. */
UCLASS()
class AGTDevice : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTDevice();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName DeviceName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bOn = true;
	/** Keeps running when the breaker is thrown: the city, the landing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bOwnPower = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") EGTGlow Glow = EGTGlow::Led;
	/** Shown when he can use it directly. Empty is not usable by hand. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Hum;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float HumVolume = 0.3f;
	/** Full brightness of each light; zero leaves that light out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float PointPower = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float SpotPower = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float RectPower = 0.f;
	/** Turned down by a scene. */
	float Dim = 1.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Extra;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UPointLightComponent> Point;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<USpotLightComponent> Spot;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<URectLightComponent> Rect;

	virtual FString Prompt(const AGTCharacter* Player) const override { return Label; }
	virtual bool CanUse(const AGTCharacter* Player) const override { return !Label.IsEmpty(); }
	virtual void Use(AGTCharacter* Player) override;
	virtual void Shot(const FVector& At, const FVector& Direction, float Speed) override;
	virtual void SaveCheckpoint() override { bOnAtCheckpoint = bOn; bDeadAtCheckpoint = bDead; }
	virtual void RestoreCheckpoint() override { bOn = bOnAtCheckpoint; bDead = bDeadAtCheckpoint; }
	virtual void Tick(float DeltaTime) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable, Category = "GameTest") float Level() const { return Shown; }
	/** The bulb goes. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Blow();

	static void Set(const UObject* World, FName Name, bool bNew);
	static void Toggle(const UObject* World, FName Name);
	static bool IsOn(const UObject* World, FName Name);
	static bool MainPower(const UObject* World);

protected:
	virtual void BeginPlay() override;
	void Show();
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Glows;
	UPROPERTY() TObjectPtr<UAudioComponent> Humming;
	float Warm = 0.f, Shown = 0.f, Since = 0.f;
	bool bWasRunning = false, bDead = false;
	bool bOnAtCheckpoint = true, bDeadAtCheckpoint = false;
};

/** The lamp over the table: swings when pushed, hit or bumped, and its light and shadows swing with it. */
UCLASS()
class AGTPendant : public AGTDevice
{
	GENERATED_BODY()
public:
	AGTPendant();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Length = 95.f;
	/** Turns the lamp on its cable, to keep the cord out of a picture. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Turned = 0.f;
	virtual FVector FocusPoint() const override;
	virtual void Use(AGTCharacter* Player) override;
	virtual void Shot(const FVector& At, const FVector& Direction, float Speed) override;
	virtual void Tick(float DeltaTime) override;
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Nudge(FVector Velocity) { Swing += FVector2D(Velocity) / Length; }
protected:
	virtual void BeginPlay() override;
	UFUNCTION() void OnHit(UPrimitiveComponent* Me, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);
private:
	FVector2D Lean = FVector2D::ZeroVector, Swing = FVector2D::ZeroVector;
};

/** A switch, knob, lever or pull: moves, clicks and flips the device it names. */
UCLASS()
class AGTSwitch : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTSwitch();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName DeviceName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Label = TEXT("SWITCH");
	/** Added to its resting place while the device is on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FRotator OnTurn = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Sound = TEXT("Switch");
	virtual FString Prompt(const AGTCharacter* Player) const override { return Label; }
	virtual bool CanUse(const AGTCharacter* Player) const override;
	virtual void Use(AGTCharacter* Player) override;
	virtual void Tick(float DeltaTime) override;
	/** Only reachable while this is open, like a breaker behind its hatch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TObjectPtr<AGTHinge> Behind;
protected:
	virtual void BeginPlay() override;
private:
	FQuat Rest = FQuat::Identity;
	float Thrown = 0.f;
};

/** Running water: the stream under a tap and the pool it makes. A device named "Tap" like any other. */
UCLASS()
class AGTWater : public AGTDevice
{
	GENERATED_BODY()
public:
	AGTWater();
	/** How high the pool can rise above where it is placed, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Rise = 12.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Pool;
	virtual void Tick(float DeltaTime) override;
protected:
	virtual void BeginPlay() override;
private:
	FVector PoolAt = FVector::ZeroVector;
	float Full = 0.f;
};

/** The night train: passes outside every so often and drags its light across the room. */
UCLASS()
class AGTTrain : public AActor
{
	GENERATED_BODY()
public:
	AGTTrain();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<USpotLightComponent> Sweep;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FVector Run = FVector(0, 40000, 0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Seconds = 11.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Every = 48.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float First = 14.f;
	/** Brightness of the light it throws into the room as it goes by. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float SweepPower = 0.f;
	virtual void Tick(float DeltaTime) override;
protected:
	virtual void BeginPlay() override;
private:
	FVector Start = FVector::ZeroVector, SweepAt = FVector::ZeroVector;
	bool bSounded = false;
};

/** A loop that plays somewhere, such as rain against the window. Quiet when the sound is missing. */
UCLASS()
class AGTAmbience : public AActor
{
	GENERATED_BODY()
public:
	AGTAmbience();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Volume = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") bool bEverywhere = false;
protected:
	virtual void BeginPlay() override;
};

/** Steam off something hot. Follows the hob under it, and rattles the lid if there is one. */
UCLASS()
class AGTSteam : public AActor
{
	GENERATED_BODY()
public:
	AGTSteam();
	/** The device that keeps it hot. None: it is hot for as long as we are here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName Needs;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") int32 Puffs = 9;
	/** Its material, if it is not steam: smoke, haze. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Look;
	/** How wide it leaves, how high it gets, in cm, and how long that takes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Mouth = 16.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Height = 62.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Life = 3.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Strength = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Volume = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") TObjectPtr<AActor> Lid;
	/** The lamp it drifts through, and how much of that light it catches. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName Lamp;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Catches = 0.f;
	virtual void Tick(float DeltaTime) override;
protected:
	virtual void BeginPlay() override;
private:
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Looks;
	UPROPERTY() TObjectPtr<UAudioComponent> Boiling;
	FTransform LidAt;
	float Heat = 1.f, Time = 0.f;
};

/** Shows the time of the story, and goes on ticking after nine. */
UCLASS()
class AGTClock : public AActor
{
	GENERATED_BODY()
public:
	AGTClock();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Hour;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Minute;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GameTest") TObjectPtr<UStaticMeshComponent> Second;
	/** 1 or -1: which way round the hands go, as their meshes are made. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Sense = 1.f;
	virtual void Tick(float DeltaTime) override;
private:
	int32 Last = -1;
};
