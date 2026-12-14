#pragma once

#include "CoreMinimal.h"
#include "GTWorld.h"
#include "GTSets.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class ULevelStreamingDynamic;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;

/** The places of the opening. Home is the map itself; the others are maps of their own, far away from it. */
UENUM(BlueprintType)
enum class EGTPlace : uint8 { Home, War, After };

/** All places are in the world from the start, and only one can be seen, heard and lit: a cut takes one frame. */
struct FGTPlaces
{
	void Load(UWorld* World);
	void Show(UWorld* World, EGTPlace Place);
	EGTPlace Now = EGTPlace::Home;
	bool Has(EGTPlace Place) const;
	/** Where a place is. Positions in it are in metres as in its Blender file. */
	static FVector Origin(EGTPlace Place);
	static FVector At(EGTPlace Place, float X, float Y, float Z) { return Origin(Place) + FVector(X * 100.f, -Y * 100.f, Z * 100.f); }

private:
	TWeakObjectPtr<ULevelStreamingDynamic> Level[3];
	TSet<TWeakObjectPtr<AActor>> Hid;
};

/** Something the scene wants used: a lever, a map on a wall, a door. The scene is told by name. */
UCLASS()
class AGTSpot : public AGTInteractable
{
	GENERATED_BODY()
public:
	AGTSpot();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FName SpotName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") FString Label;
	bool bReady = true;
	virtual FString Prompt(const AGTCharacter* Player) const override { return Label; }
	virtual bool CanUse(const AGTCharacter* Player) const override { return bReady; }
	virtual void Use(AGTCharacter* Player) override;
	virtual FVector FocusPoint() const override { return GetActorLocation(); }
};

/** Someone seen from far away or through smoke: stands or runs along a path. A stand-in until the real people are made. */
UCLASS()
class AGTExtra : public AActor
{
	GENERATED_BODY()
public:
	AGTExtra();
	/** Helmet and rifle for the war, a pack for the street. */
	void Dress(bool bSoldier, bool bPack);
	/** Runs or walks through these points and stops at the last one. */
	void Follow(const TArray<FVector>& Points, float Speed);
	void Face(float Yaw) { Want = Yaw; }
	void Play(const TCHAR* Clip, bool bLoop = true, float Rate = 1.f);
	bool Arrived() const { return Next >= Way.Num(); }
	/** Goes down where it stands. */
	void Fall();
	/** Another speed, on the way he is going. */
	void Hurry(float Speed) { Pace = Speed; }
	/** Waits where he is, each in a way of his own. With a rifle he keeps aiming it, unless he is at ease. */
	void Stay(bool bAtEase = false);
	/** What he does once he is there, instead of standing. */
	void Then(const TCHAR* Clip, float Rate = 1.f) { After = Clip; AfterRate = Rate; }
	/** Moves in a way of his own, with a clip made for Speed cm/s. */
	void Gait(const TCHAR* Clip, float Speed) { OwnGait = Clip; GaitSpeed = Speed; }
	/** He has lost his rifle. */
	void LoseRifle();
	FVector Mouth() const;
	virtual void Tick(float DeltaTime) override;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;

private:
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Gear;
	TArray<FVector> Way;
	int32 Next = 0;
	/** Which of the walks is theirs, so that people in a group don't walk alike. */
	int32 OwnWalk = INDEX_NONE, OwnStand = INDEX_NONE;
	float Slide = 0.f;
	float Pace = 0.f, Want = 0.f, Ground = 0.f;
	FString Doing, After, OwnGait;
	float AfterRate = 1.f;
	float GaitSpeed = 1.f;
	bool bDown = false;
};

/** A shell lands: light, thrown earth, a column of dirt, and the sound. Removes itself. */
UCLASS()
class AGTBlast : public AActor
{
	GENERATED_BODY()
public:
	AGTBlast();
	static AGTBlast* Land(UWorld* World, const FVector& At, float Size = 1.f, bool bSound = true);
	virtual void Tick(float DeltaTime) override;

private:
	void Start();
	struct FBit { FVector At, Speed; FQuat Turn; FVector Spin; float Size; };
	struct FPuff { FVector Speed; float Wide, Life, Delay; FVector At; };
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Earth;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Looks;
	TArray<FBit> Bits;
	TArray<FPuff> Puffs;
	float Size = 1.f, Age = 0.f;
	bool bSound = true;
};

/** Rain or ash around whoever is looking, and fire on the horizon. */
UCLASS()
class AGTWeather : public AActor
{
	GENERATED_BODY()
public:
	AGTWeather();
	/** 0 none, 1 pouring. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float Rain = 1.f;
	/** 0 out in it. 1 looking out from under a roof: only the furthest rain, and less of the flashes. 2 shut in: none of it, only the sound. */
	int32 Cover = 0;
	/** Sparks and ash in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") int32 Embers = 0;
	/** How often something big goes off far away, in seconds. 0 never. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") float FarShells = 0.f;
	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Sheets;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Sparks;
	UPROPERTY() TObjectPtr<UPointLightComponent> Flash;
	TArray<FVector4f> Drift;
	float NextShell = 1.f, SinceShell = 99.f, Boom = -1.f, Time = 0.f, Power = 0.f;
};
