#include "GTActs.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GTAnimInstance.h"
#include "GTCharacter.h"
#include "GTHome.h"

namespace { constexpr float Quick = 1.2f; }

const FGTAct::FClip& FGTAct::ClipFor(float Height, bool bPut)
{
	// Name, for things below this height above his feet, when the hand arrives, how long it lasts, how far away he stands. At normal speed.
	static const FClip Takes[] = { { TEXT("PickFloor"), 26.f, 0.70f, 1.5f, 48.f }, { TEXT("PickLow"), 62.f, 0.55f, 1.2f, 46.f }, { TEXT("PickTable"), 135.f, 0.36f, 0.8f, 46.f }, { TEXT("PickHigh"), 999.f, 0.48f, 1.0f, 40.f } };
	static const FClip Puts[] = { { TEXT("PutFloor"), 26.f, 0.70f, 1.5f, 48.f }, { TEXT("PutFloor"), 62.f, 0.70f, 1.5f, 46.f }, { TEXT("PutTable"), 135.f, 0.36f, 0.8f, 46.f }, { TEXT("PutHigh"), 999.f, 0.48f, 1.0f, 40.f } };
	for (const FClip& One : bPut ? Puts : Takes) if (Height < One.Below) return One;
	return Takes[2];
}

void FGTAct::Begin(AGTCharacter* Who, const FVector& Where, bool bPut)
{
	const float Feet = Who->GetActorLocation().Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FClip& Clip = ClipFor(Where.Z - Feet, bPut);
	At = Where;
	From = Who->GetActorLocation();
	const FVector Way = (At - From).GetSafeNormal2D();
	Yaw = Way.IsNearlyZero() ? Who->GetActorRotation().Yaw : Way.Rotation().Yaw;
	// A step towards it or back from it, so the hand lands where the clip puts it.
	const float Off = FMath::Clamp(float(FVector::Dist2D(At, From)) - Clip.Distance, -30.f, 55.f);
	Stand = From + Way * Off;
	Time = 0.f;
	Contact = Clip.Contact / Quick;
	Length = Clip.Length / Quick;
	bActive = true;
	bPutting = bPut;
	bTouched = false;
	Who->GetCharacterMovement()->StopMovementImmediately();
	if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(Who->GetMesh()->GetAnimInstance()))
	{
		const FString Path = FString::Printf(TEXT("/Game/Characters/Elias/Anims/Acts/%s.%s"), Clip.Name, Clip.Name);
		Anim->PlayMove(LoadObject<UAnimSequence>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn), true, Quick, 0.14f, 0.25f);
	}
}

bool FGTAct::Take(AGTCharacter* Who, AGTInteractable* What)
{
	if (bActive || !What || Who->IsCrouched() || Who->GetCharacterMovement()->IsFalling()) return false;
	Item = What;
	Begin(Who, What->FocusPoint(), false);
	return true;
}

bool FGTAct::Put(AGTCharacter* Who, AGTProp* Prop)
{
	if (bActive || !Prop || Who->IsCrouched() || Who->GetCharacterMovement()->IsFalling()) return false;
	UWorld* World = Who->GetWorld();
	const UCameraComponent* Eye = Who->FindComponentByClass<UCameraComponent>();
	const FBoxSphereBounds& Box = Prop->Mesh->Bounds;
	FCollisionQueryParams Ignore(SCENE_QUERY_STAT(GTPut), false, Who);
	Ignore.AddIgnoredActor(Prop);

	// First where he looks, then straight ahead of him, lower and lower.
	const FVector Me = Who->GetActorLocation(), Ahead = FRotator(0, Who->GetControlRotation().Yaw, 0).Vector();
	const float Feet = Me.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	TArray<FVector, TInlineAllocator<5>> Tries;
	FHitResult Hit;
	if (World->LineTraceSingleByChannel(Hit, Eye->GetComponentLocation(), Eye->GetComponentLocation() + Eye->GetForwardVector() * 420.f, ECC_Visibility, Ignore)) Tries.Add(Hit.ImpactPoint + Hit.ImpactNormal * 2.f);
	for (const float Far : { 62.f, 48.f, 75.f }) Tries.Add(Me + Ahead * Far);
	for (int32 i = 0; i < Tries.Num(); ++i)
	{
		const FVector Top = Tries[i] + FVector(0, 0, i == 0 ? 14.f : 22.f);
		if (FVector::Dist2D(Top, Me) > 118.f || Top.Z - Feet > 215.f) continue;
		if (!World->LineTraceSingleByChannel(Hit, Top, FVector(Top.X, Top.Y, Feet - 8.f), ECC_Visibility, Ignore) || Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.8f) continue;
		const FVector Centre = Hit.ImpactPoint + FVector(0, 0, Box.BoxExtent.Z + 0.6f);
		// Room for it, and nothing solid between his chest and the spot.
		const FVector Half(FMath::Max(1.0, Box.BoxExtent.X * 0.8), FMath::Max(1.0, Box.BoxExtent.Y * 0.8), FMath::Max(0.5, Box.BoxExtent.Z - 0.8));
		if (World->OverlapBlockingTestByChannel(Centre + FVector(0, 0, 0.8f), FQuat::Identity, ECC_PhysicsBody, FCollisionShape::MakeBox(Half), Ignore)) continue;
		FHitResult Between;
		if (World->LineTraceSingleByChannel(Between, Me + FVector(0, 0, 45.f), Centre + FVector(0, 0, Box.BoxExtent.Z), ECC_Visibility, Ignore)) continue;
		Item = Prop;
		Begin(Who, Centre, true);
		return true;
	}
	return false;
}

float FGTAct::Carried() const
{
	if (!bActive) return 1.f;
	if (bPutting) return 1.f - FMath::SmoothStep(0.f, Contact, Time);
	return bTouched ? FMath::SmoothStep(Contact, FMath::Max(Contact + 0.1f, Length * 0.9f), Time) : 0.f;
}

float FGTAct::HandAlpha() const { return bActive ? FMath::SmoothStep(Contact * 0.35f, Contact * 0.95f, Time) * (bPutting && bTouched ? 0.f : 1.f) : 0.f; }

void FGTAct::WantsToGo(AGTCharacter* Who) { if (bActive && bTouched && Time > Contact + 0.12f) Stop(Who, 0.22f); }

void FGTAct::Stop(AGTCharacter* Who, float BlendOut)
{
	if (!bActive) return;
	bActive = false;
	Item.Reset();
	if (UAnimInstance* Anim = Who->GetMesh()->GetAnimInstance()) Anim->StopAllMontages(BlendOut);
}

void FGTAct::Tick(AGTCharacter* Who, float DeltaTime)
{
	if (!bActive) return;
	Time += DeltaTime;
	if (!bTouched)
	{
		// The feet settle before the hand arrives.
		const float A = FMath::SmoothStep(0.f, Contact * 0.8f, Time);
		const FVector Now = Who->GetActorLocation();
		const FVector Goal = FMath::Lerp(From, Stand, A);
		Who->SetActorLocation(FVector(Goal.X, Goal.Y, Now.Z), true);
		Who->SetActorRotation(FMath::RInterpTo(Who->GetActorRotation(), FRotator(0, Yaw, 0), DeltaTime, 14.f));
		// It may have been knocked or rolled meanwhile.
		if (!bPutting) { if (const AGTInteractable* What = Item.Get()) At = What->FocusPoint(); else { Stop(Who); return; } }
	}
	if (!bTouched && Time >= Contact)
	{
		bTouched = true;
		if (bPutting) Who->SetDownAt(At);
		else if (AGTInteractable* What = Item.Get()) { if (What->CanUse(Who)) What->Use(Who); }
	}
	if (Time >= Length - 0.2f) { bActive = false; Item.Reset(); }
}
