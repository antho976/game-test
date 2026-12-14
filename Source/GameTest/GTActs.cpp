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
const FVector FGTAct::Grip(-11.34, 2.63, 0.96);

const FGTAct::FClip& FGTAct::ClipFor(float Height, bool bPut)
{
	// Name, for things below this height above his feet, when the hand arrives, how long it lasts, and where the hand is then:
	// ahead of his feet, to his right, and up. Seconds and cm at normal speed, the same as GRABS in Art/Animation/acted.py.
	static const FClip Takes[] = { { TEXT("PickFloor"), 26.f, 0.76f, 1.7f, 56.f, 18.f, 6.f }, { TEXT("PickLow"), 62.f, 0.58f, 1.35f, 50.f, 29.f, 45.f }, { TEXT("PickTable"), 130.f, 0.45f, 1.05f, 44.f, 28.f, 80.f }, { TEXT("PickHigh"), 999.f, 0.56f, 1.3f, 53.f, 19.f, 182.f } };
	static const FClip Puts[] = { { TEXT("PutFloor"), 40.f, 0.84f, 1.8f, 55.f, 25.f, 6.f }, { TEXT("PutTable"), 130.f, 0.55f, 1.2f, 44.f, 28.f, 80.f }, { TEXT("PutHigh"), 999.f, 0.66f, 1.45f, 53.f, 19.f, 182.f } };
	for (const FClip& One : bPut ? MakeArrayView(Puts) : MakeArrayView(Takes)) if (Height < One.Below) return One;
	return Takes[2];
}

void FGTAct::Begin(AGTCharacter* Who, const FVector& Where, const FVector& Extent, bool bPut)
{
	const float Feet = Who->GetActorLocation().Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FClip& Clip = ClipFor(Where.Z - Feet, bPut);
	At = Where;
	bHigh = Where.Z - Feet > 130.f;
	bTable = !bHigh && Where.Z - Feet > 55.f;
	From = Who->GetActorLocation();
	const FVector Way = (At - From).GetSafeNormal2D();
	Yaw = Way.IsNearlyZero() ? Who->GetActorRotation().Yaw : Way.Rotation().Yaw;
	Edge = EdgeOf(Extent);
	// The right hand takes it, so he stands a little to the left of it.
	Yaw -= FMath::RadiansToDegrees(FMath::Atan2(Clip.Side, Clip.Ahead));
	// A step towards it or back from it, so the hand lands where the clip puts it.
	const float Off = FMath::Clamp(float(FVector::Dist2D(At, From)) - FMath::Sqrt(FMath::Square(Clip.Ahead) + FMath::Square(Clip.Side)) - Edge, -30.f, 55.f);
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
		Anim->PlayMove(LoadObject<UAnimSequence>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn), false, Quick, 0.14f, 0.25f);
	}
}

bool FGTAct::Take(AGTCharacter* Who, AGTInteractable* What)
{
	if (bActive || !What || Who->IsCrouched() || Who->GetCharacterMovement()->IsFalling()) return false;
	Item = What;
	const AGTProp* Prop = Cast<AGTProp>(What);
	Begin(Who, What->FocusPoint(), Prop ? Prop->Mesh->Bounds.BoxExtent : FVector::ZeroVector, false);
	return true;
}

bool FGTAct::Put(AGTCharacter* Who, AGTProp* Prop, const FVector* Where)
{
	if (bActive || !Prop || Who->IsCrouched() || Who->GetCharacterMovement()->IsFalling()) return false;
	UWorld* World = Who->GetWorld();
	const UCameraComponent* Eye = Who->FindComponentByClass<UCameraComponent>();
	const FBoxSphereBounds& Box = Prop->Mesh->Bounds;
	FCollisionQueryParams Ignore(SCENE_QUERY_STAT(GTPut), false, Who);
	Ignore.AddIgnoredActor(Prop);

	// First where he looks, or the nearest free place around it when something stands there. Then straight ahead of him, lower and lower.
	const FVector Me = Who->GetActorLocation(), Ahead = FRotator(0, Who->GetControlRotation().Yaw, 0).Vector();
	const float Feet = Me.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	TArray<FVector, TInlineAllocator<48>> Tries;
	FHitResult Hit;
	if (Where || World->LineTraceSingleByChannel(Hit, Eye->GetComponentLocation(), Eye->GetComponentLocation() + Eye->GetForwardVector() * 420.f, ECC_Visibility, Ignore))
	{
		const FVector Spot = Where ? *Where : FVector(Hit.ImpactPoint + Hit.ImpactNormal * 2.f);
		Tries.Add(Spot);
		for (const float Away : { 8.f, 16.f, 25.f, 34.f })
			for (int32 k = 0; k < 10; ++k) Tries.Add(Spot + FRotator(0, Who->GetControlRotation().Yaw + 180.f + (k % 2 ? 36.f : -36.f) * ((k + 1) / 2), 0).Vector() * Away);
	}
	const int32 Looked = Tries.Num();
	float Surface = 0.f;
	for (const float Far : { 62.f, 75.f, 48.f }) Tries.Add(Me + Ahead * Far);
	for (int32 i = 0; i < Tries.Num(); ++i)
	{
		const FVector Top = Tries[i] + FVector(0, 0, i < Looked ? 14.f : 22.f);
		if (FVector::Dist2D(Top, Me) > 118.f || Top.Z - Feet > 215.f) continue;
		if (!World->LineTraceSingleByChannel(Hit, Top, FVector(Top.X, Top.Y, Feet - 8.f), ECC_Visibility, Ignore) || Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.8f) continue;
		// The places around it are on the same table, and not on the thing that stands there or the floor beside it.
		if (i == 0) Surface = Hit.ImpactPoint.Z;
		else if (i < Looked && FMath::Abs(Hit.ImpactPoint.Z - Surface) > 4.f) continue;
		const FVector Centre = Hit.ImpactPoint + FVector(0, 0, Box.BoxExtent.Z + 0.6f);
		// Room for it, and nothing solid between his chest and the spot.
		const FVector Half(FMath::Max(1.0, Box.BoxExtent.X * 0.8), FMath::Max(1.0, Box.BoxExtent.Y * 0.8), FMath::Max(0.5, Box.BoxExtent.Z - 0.8));
		if (World->OverlapBlockingTestByChannel(Centre + FVector(0, 0, 0.8f), FQuat::Identity, ECC_PhysicsBody, FCollisionShape::MakeBox(Half), Ignore)) continue;
		FHitResult Between;
		if (World->LineTraceSingleByChannel(Between, Me + FVector(0, 0, 45.f), Centre + FVector(0, 0, Box.BoxExtent.Z), ECC_Visibility, Ignore)) continue;
		Item = Prop;
		Begin(Who, Centre, Box.BoxExtent, true);
		return true;
	}
	return false;
}

float FGTAct::Carried() const
{
	if (!bActive) return 1.f;
	if (bPutting) return 1.f - FMath::SmoothStep(0.f, Contact * 0.5f, Time);
	return bTouched ? FMath::SmoothStep(FMath::Lerp(Contact, Length, 0.12f), Length - 0.08f, Time) : 0.f;
}

bool FGTAct::FromShelf(FVector& Out) const
{
	if (!bActive || bPutting || !bTouched || !bHigh) return false;
	const float Pull = FMath::SmoothStep(Contact, FMath::Lerp(Contact, Length, 0.5f), Time);
	Out = At - Facing() * (2.f * Edge + 9.f) * Pull + FVector(0, 0, 2.5f * FMath::Min(1.f, Pull * 6.f));
	return true;
}

float FGTAct::HandAlpha() const
{
	if (!bActive) return 0.f;
	return FMath::SmoothStep(Contact * (bPutting ? 0.72f : 0.4f), Contact * (bPutting ? 1.f : 0.95f), Time) * (1.f - FMath::SmoothStep(Contact + 0.02f, Contact + 0.2f, Time));
}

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
	if (Time >= Length - 0.06f) { bActive = false; Item.Reset(); }
}
