#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "GTGun.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** The pistol in his hand: what moves on it, the fire and smoke, the brass, its sounds, and how hard it kicks. */
UCLASS()
class UGTGun : public USceneComponent
{
	GENERATED_BODY()
public:
	UGTGun();
	/** Frame is what he holds; Hands is the body whose left hand changes the magazine. */
	void Fit(UStaticMeshComponent* Frame, USkeletalMeshComponent* Hands);
	void Fire(bool bLast, float Side);
	void Dry();
	void Raise();
	void StartReload(float Seconds);
	void StopReload();
	/** Every weapon part on or off. */
	void Show(bool bOn);
	void Empty(bool bIs) { bLocked = bIs; }
	/** The full magazine is in his left hand. */
	bool HasFresh() const;
	FVector Muzzle() const;
	/** Along the barrel. */
	FVector Along() const;
	/** 0 at rest, about 1 at the top of a shot. A little below 0 as it settles. */
	float Recoil() const { return Kick; }
	/** Sideways, for the wrist: not every shot goes up the same way. */
	float Twist() const { return Roll; }

	/** Where his left hand has to be while it brings the magazine, as seen from the pistol, how much that counts, and how far it keeps clear of the grip after. */
	void LeadLeft(FTransform& At, float& Much, FVector& Aside) const;

	/** Somebody else moves the magazine and, where Slid is 0 to 1, the slide: the gun in front of his own eyes. */
	bool bLed = false;
	/** Measured on the model, in cm from the middle of the grip: where the fire comes out, where the brass does, and how far the slide or bolt goes. */
	FVector MuzzleAt = FVector(13.4f, 0.f, 6.6f), PortAt = FVector(3.4f, 1.6f, 7.8f);
	float Travel = 3.3f, CaseLong = 1.f, Tail = 0.8f, Bright = 1.f;
	const TCHAR* Shot = TEXT("GunShot");
	const TCHAR* SlideMesh = TEXT("/Game/Weapons/Models/SM_GT_PistolSlide.SM_GT_PistolSlide");
	float Slid = -1.f;
	int32 Warm = 40;
	/** Where a point on the gun seems to be in the world, when it is drawn with a lens of its own. */
	TFunction<FVector(const FVector&)> Map;

	virtual void TickComponent(float DeltaTime, ELevelTick Type, FActorComponentTickFunction* This) override;

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Frame;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Hands;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Slide;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Magazine;
	/** The full one, in his left hand. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Fresh;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Fire3;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> FireLook;
	float Kick = 0.f, KickSpeed = 0.f, Roll = 0.f, RollTo = 0.f;
	float Since = 10.f, Back = 0.f;
	int32 Frames = 0;
	bool bLocked = false, bShown = false, bCase = false;
	float Reload = -1.f, ReloadSeconds = 1.f;
	int32 Step = 0;
	UStaticMeshComponent* Part(const TCHAR* Mesh, USceneComponent* On);
};
