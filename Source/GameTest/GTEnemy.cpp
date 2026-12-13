#include "GTEnemy.h"
#include "AIController.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GTAnimInstance.h"
#include "GTCharacter.h"
#include "GTHiveSubsystem.h"
#include "GTHud.h"
#include "Kismet/GameplayStatics.h"
#include "Navigation/PathFollowingComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr float SuspiciousAt = 0.35f;
	constexpr float AttackRange = 135.f;
	constexpr float WindupTime = 0.45f;

	// Placeholders until the script is written.
	const TCHAR* const MimicLines[] = {
		TEXT("[calm, friendly line]"),
		TEXT("[asks him to come closer]"),
		TEXT("[repeats itself, slightly wrong]"),
	};
}

AGTEnemy::AGTEnemy()
{
	PrimaryActorTick.bCanEverTick = true;
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	bUseControllerRotationYaw = false;
	BaseEyeHeight = 70.f;

	GetCapsuleComponent()->InitCapsuleSize(38.f, 92.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0, 420, 0);
	Move->bUseRVOAvoidance = true;
	Move->AvoidanceConsiderationRadius = 120.f;
	Move->bRequestedMoveUseAcceleration = true;

	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"));
	GetMesh()->SetSkeletalMeshAsset(Body.Object);
	GetMesh()->SetAnimInstanceClass(UGTAnimInstance::StaticClass());
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -92), FRotator(0, -90, 0));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Block);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
}

void AGTEnemy::ApplyTypeDefaults()
{
	if (bCustomTuning) return;
	FGTEnemyTuning T;
	switch (Type)
	{
	case EGTEnemyType::Listener:
		T.SightRange = 260.f; T.SightHalfAngle = 40.f; T.NoticeTime = 0.5f; T.Hearing = 1.5f; T.HuntSpeed = 420.f;
		break;
	case EGTEnemyType::Mimic:
		T.SightRange = 1500.f; T.SightHalfAngle = 50.f; T.NoticeTime = 1.1f; T.Hearing = 0.8f; T.WalkSpeed = 150.f; T.HuntSpeed = 190.f;
		break;
	case EGTEnemyType::Crowd:
		T.SightRange = 1300.f; T.SightHalfAngle = 60.f; T.NoticeTime = 0.8f; T.HuntSpeed = 400.f; T.AlertDelay = 0.6f; T.AlertRadius = 1800.f;
		break;
	case EGTEnemyType::Pursuer:
		T.SightRange = 3000.f; T.SightHalfAngle = 80.f; T.NoticeTime = 0.2f; T.Hearing = 2.f; T.HuntSpeed = 440.f;
		T.Damage = 100.f; T.bUnkillable = true; T.AlertRadius = 0.f;
		break;
	}
	Tuning = T;
}

void AGTEnemy::BeginPlay()
{
	Super::BeginPlay();
	ApplyTypeDefaults();
	Health = Tuning.Health;
	Home = GetActorTransform();
	if (Type == EGTEnemyType::Pursuer) GetMesh()->SetRelativeScale3D(FVector(1.18f));
	MeshHome = GetMesh()->GetRelativeTransform();
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->Register(this);
	if (!DormantTag.IsNone()) SetDormant(true);
	SaveCheckpoint();
}

void AGTEnemy::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UGTHiveSubsystem* Hive = GetWorld()->GetSubsystem<UGTHiveSubsystem>()) Hive->Unregister(this);
	Super::EndPlay(Reason);
}

void AGTEnemy::SetDormant(bool bNew)
{
	bDormant = bNew;
	SetActorHiddenInGame(bNew);
	SetActorEnableCollision(!bNew);
	if (bNew) Halt();
}

void AGTEnemy::Wake()
{
	if (!bDormant) return;
	SetDormant(false);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) BeginHunt(Player->GetActorLocation());
}

void AGTEnemy::Sleep()
{
	if (bDormant || Awareness == EGTAwareness::Dead) return;
	Vault.Stop(this);
	SetAwareness(EGTAwareness::Unaware);
	Notice = 0.f;
	SetDormant(true);
	SetActorTransform(Home, false, nullptr, ETeleportType::ResetPhysics);
}

void AGTEnemy::SetAwareness(EGTAwareness New)
{
	if (Awareness == New) return;
	Awareness = New;
	StateTime = 0.f;
	UnseenTime = 0.f;
	bReturning = false;
	AttackWindup = -1.f;
}

/** How clearly it sees him: 0 is not at all, 1 is close, straight ahead and in the open. */
float AGTEnemy::SeePlayer(const AGTCharacter* Player) const
{
	const float Visibility = Player->GetVisibility();
	if (Visibility <= 0.f) return 0.f;

	const FVector Eye = GetPawnViewLocation();
	const FVector Chest = Player->GetActorLocation() + FVector(0, 0, 20);
	const FVector To = Chest - Eye;
	const float Distance = To.Size();
	const bool bHunting = Awareness == EGTAwareness::Hunting;
	const float Range = Tuning.SightRange * (bHunting ? 1.3f : FMath::Lerp(0.45f, 1.f, Visibility));
	if (Distance > Range) return 0.f;

	const float Angle = FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(GetActorForwardVector(), To.GetSafeNormal2D())));
	if (Angle > (bHunting ? 110.f : Tuning.SightHalfAngle)) return 0.f;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTSight), false, this);
	Params.AddIgnoredActor(Player);
	const FVector Head = Player->GetPawnViewLocation();
	if (GetWorld()->LineTraceTestByChannel(Eye, Chest, ECC_Visibility, Params) && GetWorld()->LineTraceTestByChannel(Eye, Head, ECC_Visibility, Params)) return 0.f;

	return FMath::Clamp((1.f - 0.75f * Distance / Range) * Visibility, 0.05f, 1.f);
}

void AGTEnemy::HearNoise(const FVector& Location, float Strength)
{
	if (!CanSense()) return;
	LastStimulus = Location;
	if (Awareness == EGTAwareness::Hunting) { UnseenTime = 0.f; return; }

	// A listener that is already suspicious and hears him again, close, is sure.
	const bool bSure = Type == EGTEnemyType::Listener && Awareness == EGTAwareness::Suspicious && StateTime > 0.8f && Strength > 0.45f;
	if (bSure || Type == EGTEnemyType::Pursuer) { BeginHunt(Location); return; }

	Notice = FMath::Max(Notice, FMath::Min(SuspiciousAt + Strength * 0.4f, 0.95f));
	Investigate(Location);
}

void AGTEnemy::Investigate(const FVector& Location)
{
	if (!CanSense() || Awareness == EGTAwareness::Hunting) return;
	LastStimulus = Location;
	Notice = FMath::Max(Notice, SuspiciousAt + 0.05f);
	SetAwareness(EGTAwareness::Suspicious);
	bReturning = false;
	StateTime = FMath::Min(StateTime, 1.f);
}

void AGTEnemy::BeginHunt(const FVector& PlayerLocation)
{
	if (!CanSense()) return;
	LastStimulus = PlayerLocation;
	Notice = 1.f;
	if (Awareness == EGTAwareness::Hunting) return;
	SetAwareness(EGTAwareness::Hunting);
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->StartAlert(this, PlayerLocation);
}

bool AGTEnemy::CanBeTakenDown(const AGTCharacter* Player) const
{
	if (!CanSense() || Awareness == EGTAwareness::Hunting || Tuning.bUnkillable) return false;
	const FVector To = (Player->GetActorLocation() - GetActorLocation());
	return To.Size() < 170.f && FVector::DotProduct(GetActorForwardVector(), To.GetSafeNormal2D()) < -0.25f;
}

void AGTEnemy::Grab()
{
	Vault.Stop(this);
	bGrabbed = true;
	Halt();
}

void AGTEnemy::TakeHit(float Amount, bool bHead, const FVector& Direction, float StaggerTime)
{
	if (Awareness == EGTAwareness::Dead || bDormant) return;
	StaggerLeft = FMath::Max(StaggerLeft, StaggerTime * (Tuning.bUnkillable ? 0.5f : 1.f));
	AttackWindup = -1.f;
	Halt();
	LaunchCharacter(Direction.GetSafeNormal2D() * (Tuning.bUnkillable ? 120.f : 320.f), true, false);
	if (Tuning.bUnkillable) return;

	Health -= Amount * (bHead ? 2.5f : 1.f);
	if (Health <= 0.f) { Die(Direction); return; }
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) BeginHunt(Player->GetActorLocation());
}

void AGTEnemy::Die(const FVector& Push)
{
	Vault.Stop(this);
	Halt();
	SetAwareness(EGTAwareness::Dead);
	Notice = 0.f;
	Health = 0.f;
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->DisableMovement();
	GetMesh()->SetCollisionProfileName(TEXT("Ragdoll"));
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetMesh()->SetSimulatePhysics(true);
	GetMesh()->AddImpulse(Push.GetSafeNormal() * 180.f, TEXT("spine_03"), true);
}

void AGTEnemy::SaveCheckpoint()
{
	bDeadAtCheckpoint = Awareness == EGTAwareness::Dead;
	bDormantAtCheckpoint = bDormant;
}

void AGTEnemy::RestoreCheckpoint()
{
	if (bDeadAtCheckpoint) return;
	Vault.Stop(this);
	GetMesh()->SetSimulatePhysics(false);
	GetMesh()->SetCollisionProfileName(TEXT("CharacterMesh"));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Block);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepRelativeTransform);
	GetMesh()->SetRelativeTransform(MeshHome);
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Halt();
	SetActorTransform(Home, false, nullptr, ETeleportType::ResetPhysics);
	Health = Tuning.Health;
	Notice = 0.f;
	bGrabbed = false;
	StaggerLeft = AttackCooldown = RevealedUntil = 0.f;
	SetAwareness(EGTAwareness::Unaware);
	SetDormant(bDormantAtCheckpoint);
}

void AGTEnemy::GoTo(const FVector& Location, float Speed)
{
	GetCharacterMovement()->MaxWalkSpeed = Speed;
	AAIController* AI = Cast<AAIController>(GetController());
	if (!AI) return;
	if (AI->GetMoveStatus() == EPathFollowingStatus::Moving && FVector::DistSquared(Location, MoveGoal) < FMath::Square(40.f)) return;
	MoveGoal = Location;
	AI->MoveToLocation(Location, 60.f, false, true, true, true);
}

void AGTEnemy::Halt()
{
	if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
}

void AGTEnemy::Face(const FVector& Location, float DeltaTime, float Rate)
{
	const FRotator Want((Location - GetActorLocation()).GetSafeNormal2D().Rotation());
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Want.Yaw, 0), DeltaTime, Rate));
}

void AGTEnemy::Speak(const TCHAR* Line)
{
	const AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || Player->IsHijacked(EGTHijack::Hearing)) return;
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->ShowSubtitle(TEXT("MIMIC"), Line, 3.2f);
}

void AGTEnemy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!CanSense()) return;
	AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || Player->IsDead()) return;

	StateTime += DeltaTime;
	AttackCooldown -= DeltaTime;
	if (Vault.IsActive()) { Vault.Tick(this, DeltaTime); return; }
	if (StaggerLeft > 0.f) { StaggerLeft -= DeltaTime; return; }

	const float Sight = SeePlayer(Player);
	if (Awareness == EGTAwareness::Hunting) { TickHunt(DeltaTime, Player, Sight > 0.f); return; }

	if (Sight > 0.f)
	{
		Notice = FMath::Min(1.f, Notice + DeltaTime * Sight / Tuning.NoticeTime);
		if (Notice >= 1.f) { BeginHunt(Player->GetActorLocation()); return; }
		if (Notice >= SuspiciousAt) Investigate(Player->GetActorLocation());
	}
	else
	{
		Notice = FMath::Max(0.f, Notice - DeltaTime * 0.12f);
	}
	TickCalm(DeltaTime);
}

void AGTEnemy::TickCalm(float DeltaTime)
{
	if (Awareness != EGTAwareness::Suspicious) return;

	if (bReturning)
	{
		if (FVector::Dist2D(GetActorLocation(), Home.GetLocation()) > 80.f) { GoTo(Home.GetLocation(), Tuning.WalkSpeed); return; }
		Halt();
		Face(Home.GetLocation() + Home.GetRotation().GetForwardVector() * 300.f, DeltaTime, 4.f);
		if (Notice <= 0.f) SetAwareness(EGTAwareness::Unaware);
		return;
	}

	// Turn and listen, then go and look, then give up.
	if (StateTime < 1.1f) { Halt(); Face(LastStimulus, DeltaTime); }
	else if (FVector::Dist2D(GetActorLocation(), LastStimulus) > 110.f && StateTime < 12.f) GoTo(LastStimulus, Tuning.WalkSpeed);
	else
	{
		UnseenTime += DeltaTime;
		Halt();
		AddActorWorldRotation(FRotator(0, FMath::Sin(UnseenTime * 1.6f) * 55.f * DeltaTime, 0));
		if (UnseenTime > 4.f) bReturning = true;
	}
}

void AGTEnemy::TickHunt(float DeltaTime, AGTCharacter* Player, bool bSees)
{
	const float Distance = FVector::Dist2D(GetActorLocation(), Player->GetActorLocation());
	if (bSees) { LastStimulus = Player->GetActorLocation(); UnseenTime = 0.f; }
	else UnseenTime += DeltaTime;

	if (AttackWindup >= 0.f)
	{
		Face(Player->GetActorLocation(), DeltaTime, 8.f);
		AttackWindup += DeltaTime;
		if (AttackWindup >= WindupTime)
		{
			AttackWindup = -1.f;
			AttackCooldown = 1.1f;
			if (Distance < AttackRange + 35.f && !Player->IsHiding()) Player->TakeHit(Tuning.Damage, this);
		}
		return;
	}

	// Saw him climb in: the hiding place doesn't save him.
	if (Player->IsHiding() && Player->WasSeenHiding() && Distance < 200.f) { Player->LeaveHiding(); return; }

	if (bSees && Distance < AttackRange && AttackCooldown <= 0.f)
	{
		Halt();
		AttackWindup = 0.f;
		static const TSoftObjectPtr<UAnimSequence> Swing(FSoftObjectPath(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01")));
		if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(GetMesh()->GetAnimInstance())) Anim->PlayMove(Swing.LoadSynchronous(), false, 1.2f);
		return;
	}

	if (UnseenTime > 6.f && Type != EGTEnemyType::Pursuer)
	{
		Notice = 0.9f;
		SetAwareness(EGTAwareness::Suspicious);
		return;
	}

	float Speed = Tuning.HuntSpeed;
	if (Type == EGTEnemyType::Mimic)
	{
		// Walks up as if nothing is wrong, then lunges.
		if (Distance < 380.f) Speed = 500.f;
		else if (GetWorld()->GetTimeSeconds() > NextLine)
		{
			NextLine = GetWorld()->GetTimeSeconds() + 4.5f;
			Speak(MimicLines[LineIndex++ % UE_ARRAY_COUNT(MimicLines)]);
		}
	}
	const FVector Goal = Type == EGTEnemyType::Pursuer ? Player->GetActorLocation() : LastStimulus;
	if (Distance > AttackRange * 0.8f || !bSees)
	{
		GoTo(Goal, Speed);
		// The path ends at low walls, so being stopped short of him means there may be one to climb.
		StuckTime = GetVelocity().Size2D() < 40.f && FVector::Dist2D(GetActorLocation(), Goal) > 120.f ? StuckTime + DeltaTime : 0.f;
		if (StuckTime > 0.25f)
		{
			Halt();
			StuckTime = Vault.TryStart(this, Goal - GetActorLocation(), 160.f) ? 0.f : -0.5f;
		}
	}
	else { Halt(); Face(Player->GetActorLocation(), DeltaTime, 8.f); }
}
