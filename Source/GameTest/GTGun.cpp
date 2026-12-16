#include "GTGun.h"
#include "GTGrip.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GTHome.h"
#include "GTImpact.h"
#include "Materials/MaterialInstanceDynamic.h"

// Measured on the model, in cm from the middle of the grip: where the fire comes out, and where the brass does.
static const FVector MuzzleAt(13.4f, 0.f, 6.6f), PortAt(3.4f, 1.6f, 7.8f);
static constexpr float SlideTravel = 3.3f;
// Measured on the reload clip, as parts of its length: the magazine drops, he has the new one in his hand, it starts into the grip and is home, and
// he takes the slide back and lets it go.
static constexpr float MagOutAt = 0.13f, MagSeenAt = 0.34f, MagLinedAt = 0.465f, MagInAt = 0.505f, PullAt = 0.685f, PulledAt = 0.722f, SlideAt = 0.735f;

UGTGun::UGTGun() { PrimaryComponentTick.bCanEverTick = true; }

UStaticMeshComponent* UGTGun::Part(const TCHAR* Mesh, USceneComponent* On)
{
	UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(GetOwner());
	One->SetMobility(EComponentMobility::Movable);
	One->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh, nullptr, LOAD_Quiet | LOAD_NoWarn));
	One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	One->SetupAttachment(On);
	One->SetVisibility(false);
	One->RegisterComponent();
	return One;
}

void UGTGun::Fit(UStaticMeshComponent* InFrame, USkeletalMeshComponent* InHands)
{
	Frame = InFrame;
	Hands = InHands;
	Frame->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Weapons/Models/SM_GT_PistolFrame.SM_GT_PistolFrame")));
	Slide = Part(TEXT("/Game/Weapons/Models/SM_GT_PistolSlide.SM_GT_PistolSlide"), Frame);
	Magazine = Part(TEXT("/Game/Weapons/Models/SM_GT_PistolMag.SM_GT_PistolMag"), Frame);
	Fresh = Part(TEXT("/Game/Weapons/Models/SM_GT_PistolMag.SM_GT_PistolMag"), Frame);
	Light = NewObject<UPointLightComponent>(GetOwner());
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetupAttachment(Frame);
	Light->SetRelativeLocation(MuzzleAt + FVector(34, 0, 10));
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetLightColor(FLinearColor(1.f, 0.66f, 0.32f));
	Light->SetAttenuationRadius(1100.f);
	Light->SetSourceRadius(5.f);
	Light->SetIntensity(0.f);
	Light->RegisterComponent();
	// Two cards along the barrel, crossed, and a star across it.
	for (int32 i = 0; i < 3; ++i)
	{
		UStaticMeshComponent* Card = Part(TEXT("/Engine/BasicShapes/Plane.Plane"), Frame);
		Card->SetCastShadow(false);
		Card->SetRelativeTransform(FTransform(FQuat::Identity, MuzzleAt, FVector(0.0005f)));
		if (UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, i < 2 ? TEXT("/Game/Weapons/Fx/MI_Flash.MI_Flash") : TEXT("/Game/Weapons/Fx/MI_FlashStar.MI_FlashStar"), nullptr, LOAD_Quiet | LOAD_NoWarn)) FireLook.Add(Card->CreateDynamicMaterialInstance(0, Look));
		Fire3.Add(Card);
	}
}

FVector UGTGun::Muzzle() const { const FVector At = Frame->GetComponentTransform().TransformPosition(MuzzleAt); return Map ? Map(At) : At; }
FVector UGTGun::Along() const { return Frame->GetForwardVector(); }

void UGTGun::Show(bool bOn)
{
	if (!Slide) return;
	if (bOn && !bShown) Raise();
	bShown = bOn;
	Frame->SetVisibility(bOn);
	Slide->SetVisibility(bOn);
	Magazine->SetVisibility(bOn && !bLed && (Reload < 0.f || Step == 0 || Step >= 3));
	if (!bOn) { Fresh->SetVisibility(false); for (UStaticMeshComponent* Card : Fire3) Card->SetVisibility(false); Light->SetIntensity(0.f); }
}

void UGTGun::LeadLeft(FTransform& At, float& Much, FVector& Aside) const
{
	const float K = Reload < 0.f ? 0.f : Reload / ReloadSeconds;
	const float In = FMath::Clamp((K - MagLinedAt) / (MagInAt - MagLinedAt), 0.f, 1.f);
	// The recorded hand is under the grip only as the magazine is home. Before that it comes from the side, and after that it goes through the grip.
	At = FGTFingers::MagazineInHand().Inverse() * FTransform(FVector(-2.2f, 0.f, -9.f) * (1.f - In));
	Much = FMath::SmoothStep(MagLinedAt - 0.09f, MagLinedAt, K) * (1.f - FMath::SmoothStep(MagInAt, MagInAt + 0.03f, K));
	Aside = FVector(0.f, -3.8f, 0.f) * FMath::SmoothStep(MagInAt, MagInAt + 0.035f, K) * (1.f - FMath::SmoothStep(0.62f, PullAt, K));
}

bool UGTGun::HasFresh() const { return Fresh && Fresh->IsVisible(); }

void UGTGun::Raise() { GTSound::Play(this, TEXT("GunRaise"), Frame->GetComponentLocation(), 0.55f, FMath::FRandRange(0.96f, 1.04f)); }

void UGTGun::Dry()
{
	GTSound::Play(this, TEXT("GunDry"), Frame->GetComponentLocation(), 0.8f);
	KickSpeed += 1.2f;
}

void UGTGun::Fire(bool bLast, float Side)
{
	Since = 0.f;
	Frames = 0;
	bLocked = bLast;
	bCase = true;
	KickSpeed += 34.f * FMath::FRandRange(0.92f, 1.08f);
	RollTo = FMath::FRandRange(-1.f, 1.f);
	GTSound::Play(this, TEXT("GunShot"), Muzzle(), 1.f, FMath::FRandRange(0.97f, 1.03f));
	GTSound::Play(this, TEXT("GunTail"), Muzzle(), 0.8f);
	const float Big = FMath::FRandRange(0.8f, 1.2f), Turn = FMath::FRand() * 180.f;
	for (int32 i = 0; i < Fire3.Num(); ++i)
	{
		UStaticMeshComponent* Card = Fire3[i];
		const float Long = 24.f * Big, Wide = 13.f * Big, Star = 17.f * Big;
		// The engine's plane is a metre, lies flat and shows its picture left to right along +X.
		if (i < 2) Card->SetRelativeTransform(FTransform(FRotator(0, 0, Turn + i * 90.f), MuzzleAt + FVector(Long * 0.5f, 0, 0), FVector(Long, Wide, 1.f) / 100.f));
		else Card->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZX(FVector::XAxisVector, FVector(0, FMath::Cos(Turn), FMath::Sin(Turn))).Rotator(), MuzzleAt + FVector(2.f, 0, 0), FVector(Star, Star, 1.f) / 100.f));
		if (FireLook.IsValidIndex(i)) FireLook[i]->SetScalarParameterValue(TEXT("Cell"), float(FMath::RandHelper(4)));
	}
	FGTImpact::Smoke(GetWorld(), Muzzle() + Along() * 6.f, Along());
}

void UGTGun::StartReload(float Seconds)
{
	Reload = 0.f;
	ReloadSeconds = Seconds;
	Step = 0;
}

void UGTGun::StopReload()
{
	if (Reload < 0.f) return;
	Reload = -1.f;
	Step = 0;
	Fresh->SetVisibility(false);
	Magazine->SetVisibility(bShown);
}

void UGTGun::TickComponent(float DeltaTime, ELevelTick Type, FActorComponentTickFunction* This)
{
	Super::TickComponent(DeltaTime, Type, This);
	if (!Slide) return;
	// The wrist gives way at once and comes back slower, past where it was and home.
	for (float Left = FMath::Min(DeltaTime, 0.1f); Left > 0.f; Left -= 1.f / 240.f)
	{
		const float S = FMath::Min(Left, 1.f / 240.f);
		KickSpeed += (-260.f * Kick - 21.f * KickSpeed) * S;
		Kick += KickSpeed * S;
	}
	Roll = FMath::FInterpTo(Roll, RollTo * FMath::Max(0.f, Kick), DeltaTime, 30.f);

	// Back in a fiftieth of a second, home in a little more. After the last round it stays open. Reloading, he pulls it.
	const float Out = Since < 0.018f ? Since / 0.018f : 1.f - FMath::Clamp((Since - 0.030f) / 0.045f, 0.f, 1.f);
	float Want = Since < 1.f ? Out : 0.f;
	if (bLocked && Since > 0.018f) Want = 1.f;
	if (Frames == 0 && Since < 0.1f) Want = 1.f;                       // at 30 pictures a second it would never be seen
	Since += DeltaTime;

	// Seen for at least one picture, however slow the game runs.
	const bool bFire = bShown && (Frames == 0 ? Since < 0.2f : Since < 0.026f);
	// Far too small to see for the first second: without it the very first shot has no fire, because its material is not ready.
	if (Warm > 0) --Warm;
	for (UStaticMeshComponent* Card : Fire3) Card->SetVisibility(bFire || Warm > 0);
	Light->SetIntensity(bShown && Since < 0.2f ? (bLed ? 34.f : 8.f) * (bFire ? 1.f : FMath::Exp(-(Since - 0.026f) * 60.f) * 0.5f) : 0.f);
	if (bCase)
	{
		bCase = false;
		const FTransform At = Frame->GetComponentTransform();
		const FVector Throw = At.TransformVector(FVector(FMath::FRandRange(-70.f, -10.f), FMath::FRandRange(170.f, 250.f), FMath::FRandRange(150.f, 230.f)));
		const FVector Port = At.TransformPosition(PortAt);
		FGTImpact::Casing(GetWorld(), Map ? Map(Port) : Port, Throw + (GetOwner() ? GetOwner()->GetVelocity() : FVector::ZeroVector), At.Rotator());
	}
	++Frames;

	if (Reload >= 0.f)
	{
		Reload += DeltaTime;
		const float K = Reload / ReloadSeconds;
		if (Step == 0 && K > MagOutAt)
		{
			Step = 1;
			Magazine->SetVisibility(false);
			FGTImpact::Magazine(GetWorld(), Magazine->GetComponentTransform(), -Magazine->GetUpVector() * 120.f);
			GTSound::Play(this, TEXT("MagOut"), Frame->GetComponentLocation(), 0.8f);
		}
		if (Step == 1 && K > MagSeenAt) { Step = 2; Fresh->SetVisibility(bShown); }
		if (Step == 2)
		{
			const FTransform Well = Frame->GetComponentTransform(), Held = FGTFingers::MagazineInHand() * Hands->GetSocketTransform(TEXT("hand_l"));
			const float In = FMath::Clamp((K - MagLinedAt) / (MagInAt - MagLinedAt), 0.f, 1.f);
			// The last of the way goes up the grip, not wherever the hand happens to be.
			const FTransform Lined(Well.GetRotation(), Well.TransformPosition(FVector(-2.2f, 0.f, -9.f) * (1.f - In)));
			FTransform At;
			At.Blend(Held, Lined, FMath::SmoothStep(0.f, 0.5f, In));
			At.SetScale3D(FVector::OneVector);
			Fresh->SetWorldTransform(At);
			if (K > MagInAt)
			{
				Step = 3;
				Fresh->SetVisibility(false);
				Magazine->SetVisibility(bShown);
				GTSound::Play(this, TEXT("MagIn"), Frame->GetComponentLocation(), 0.9f);
				KickSpeed += 3.f;
			}
		}
		if (Step == 3 && K > SlideAt)
		{
			Step = 4;
			GTSound::Play(this, TEXT("GunSlide"), Frame->GetComponentLocation(), 0.8f);
			KickSpeed -= 3.f;
			bLocked = false;
		}
		if (K >= 1.f) { Reload = -1.f; Step = 0; }
	}
	if (Reload >= 0.f && Step == 3 && !bLocked) Want = FMath::SmoothStep(PullAt, PulledAt, Reload / ReloadSeconds);
	if (Slid >= 0.f) Back = Want = Slid;
	Back = FMath::FInterpConstantTo(Back, Want, DeltaTime, Want > Back ? 80.f : 24.f);
	Slide->SetRelativeLocation(FVector(-SlideTravel * Back, 0, 0));
}
