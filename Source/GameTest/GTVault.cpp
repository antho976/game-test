#include "GTVault.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GTAnimInstance.h"

namespace
{
	constexpr float PlayRate = 1.9f;
	constexpr float LandedAt = 1.52f, StandingOnTopAt = 1.05f;

	/** What the feet do in the animation: how far from start to top to end (0, 1, 2), and how high (0 to 1). */
	struct FPathKey { float Time, Along, Height; };
	constexpr FPathKey Path[] = {
		{ 0.00f, 0.00f, 0.00f }, { 0.10f, 0.09f, 0.00f }, { 0.20f, 0.30f, 0.20f }, { 0.30f, 0.57f, 0.59f }, { 0.41f, 0.82f, 0.93f }, { 0.51f, 1.00f, 1.00f },
		{ 0.71f, 1.12f, 1.00f }, { 0.91f, 1.22f, 1.00f }, { 1.12f, 1.35f, 1.00f }, { 1.22f, 1.45f, 0.97f }, { 1.32f, 1.59f, 0.77f }, { 1.42f, 1.76f, 0.44f }, { 1.52f, 2.00f, 0.00f },
	};

	FPathKey Sample(float Time)
	{
		for (int32 i = 1; i < UE_ARRAY_COUNT(Path); ++i)
		{
			if (Time > Path[i].Time) continue;
			const FPathKey& A = Path[i - 1];
			const FPathKey& B = Path[i];
			const float T = (Time - A.Time) / (B.Time - A.Time);
			return { Time, FMath::Lerp(A.Along, B.Along, T), FMath::Lerp(A.Height, B.Height, T) };
		}
		return Path[UE_ARRAY_COUNT(Path) - 1];
	}
}

bool FGTVault::TryStart(ACharacter* Body, const FVector& Toward, float Reach)
{
	UCharacterMovementComponent* Move = Body->GetCharacterMovement();
	if (bActive || !Move->IsMovingOnGround()) return false;
	const UWorld* World = Body->GetWorld();
	const UCapsuleComponent* Capsule = Body->GetCapsuleComponent();
	const float Radius = Capsule->GetScaledCapsuleRadius();
	const float StandingHalf = Body->GetDefaultHalfHeight();
	const FVector Feet = Body->GetActorLocation() - FVector(0, 0, Capsule->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTVault), false, Body);

	FHitResult Wall, Lip, Floor;
	const FVector Ahead = Toward.GetSafeNormal2D();
	// The nearest edge at the height of his shins, thighs or waist: a counter or a table is open below.
	for (const float Up : { 32.f, 66.f, 92.f })
	{
		FHitResult One;
		const FVector Low = Feet + FVector(0, 0, Up);
		if (World->SweepSingleByChannel(One, Low, Low + Ahead * Reach, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(10.f), Params) && (!Wall.bBlockingHit || One.Time < Wall.Time - 0.05f)) Wall = One;
	}
	if (!Wall.bBlockingHit) return false;
	if (Wall.bStartPenetrating || Cast<APawn>(Wall.GetActor())) return false;
	// Straight over it, however he came at it.
	const FVector Into = -Wall.ImpactNormal.GetSafeNormal2D();
	if (FVector::DotProduct(Into, Ahead) < 0.5f) return false;

	auto Down = [&](FHitResult& Hit, float Past, float FromZ, float ToZ)
	{
		const FVector At = Wall.ImpactPoint + Into * Past;
		return World->LineTraceSingleByChannel(Hit, FVector(At.X, At.Y, FromZ), FVector(At.X, At.Y, ToZ), ECC_WorldStatic, Params) && !Hit.bStartPenetrating;
	};
	auto Fits = [&](const FVector& FeetAt)
	{
		return !World->OverlapBlockingTestByChannel(FeetAt + FVector(0, 0, StandingHalf + 3.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius - 2.f, StandingHalf - 2.f), Params);
	};

	if (!Down(Lip, 10.f, Feet.Z + 190.f, Feet.Z + 20.f)) return false;
	const float Height = Lip.ImpactPoint.Z - Feet.Z;
	if (Height < 35.f || Height > 130.f) return false;
	// Room for a body to pass above the edge.
	if (World->OverlapBlockingTestByChannel(Lip.ImpactPoint + FVector(0, 0, 55.f), FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(40.f), Params)) return false;

	bOver = false;
	for (const float Past : { 85.f, 110.f, 135.f, 160.f, 185.f })
	{
		if (!Down(Floor, Past, Lip.ImpactPoint.Z + 20.f, Feet.Z - 200.f) || Floor.ImpactPoint.Z > Lip.ImpactPoint.Z - 25.f || !Fits(Floor.ImpactPoint)) continue;
		bOver = true;
		To = Floor.ImpactPoint;
		break;
	}
	if (!bOver)
	{
		if (!Down(Floor, Radius + 12.f, Lip.ImpactPoint.Z + 20.f, Lip.ImpactPoint.Z - 15.f) || !Fits(Floor.ImpactPoint)) return false;
		To = Floor.ImpactPoint;
	}

	From = Feet;
	Top = Wall.ImpactPoint + Into * 12.f;
	Top.Z = Lip.ImpactPoint.Z;
	Time = 0.f;
	bActive = true;
	if (Body->IsCrouched()) Body->UnCrouch();
	Body->SetActorRotation(FRotator(0, Into.Rotation().Yaw, 0));
	Move->StopMovementImmediately();
	Move->SetMovementMode(MOVE_Flying);
	Body->SetActorEnableCollision(false);
	static const TSoftObjectPtr<UAnimSequence> Clip(FSoftObjectPath(TEXT("/Game/Characters/Elias/Anims/Moves/VaultOver.VaultOver")));
	if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(Body->GetMesh()->GetAnimInstance())) Anim->PlayMove(Clip.LoadSynchronous(), true, PlayRate, 0.1f, 0.2f);
	return true;
}

void FGTVault::Tick(ACharacter* Body, float DeltaTime)
{
	if (!bActive) return;
	Time += DeltaTime * PlayRate;
	const float End = bOver ? LandedAt : StandingOnTopAt;
	const FPathKey Now = Sample(FMath::Min(Time, End));
	FVector Feet;
	if (Now.Along < 1.f) Feet = FMath::Lerp(From, Top, Now.Along);
	else Feet = FMath::Lerp(Top, To, bOver ? Now.Along - 1.f : (Now.Along - 1.f) / (Sample(End).Along - 1.f));
	const float Base = Now.Along < 1.f ? From.Z : To.Z;
	Feet.Z = FMath::Lerp(Base, Top.Z, Now.Height);
	Body->SetActorLocation(Feet + FVector(0, 0, Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f));
	if (Time < End) return;
	Stop(Body);
	Body->GetCharacterMovement()->Velocity = Body->GetActorForwardVector() * (bOver ? 220.f : 0.f);
	if (UAnimInstance* Anim = Body->GetMesh()->GetAnimInstance()) Anim->StopSlotAnimation(bOver ? 0.25f : 0.3f, TEXT("DefaultSlot"));
}

void FGTVault::Stop(ACharacter* Body)
{
	if (!bActive) return;
	bActive = false;
	Body->SetActorEnableCollision(true);
	Body->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}
