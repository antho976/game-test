#include "GTEnemy.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "AIController.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GTCharacter.h"
#include "GTClothes.h"
#include "GTHiveSubsystem.h"
#include "GTHome.h"
#include "GTImpact.h"
#include "GTPossessed.h"
#include "GTWorld.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Navigation/PathFollowingComponent.h"
#include "UObject/ConstructorHelpers.h"

/** A way of going for him: when the hands are there, from how far it starts, how far they reach then, when they come down a second time if the first
    time missed (0: they don't), and whether the legs keep running under it. */
struct FGTStrike { const TCHAR* Clip; float HitAt, From, Reach, AgainAt; bool bOnTheRun; };

namespace
{
	constexpr float SuspiciousAt = 0.35f;
	constexpr float AttackRange = 135.f;

	const FGTManner Manners[] = {
		{ TEXT("PHang"), TEXT("PDrag"), 110.f, TEXT("PRush"), 400.f },
		{ TEXT("PBowed"), TEXT("PStalk"), 130.f, TEXT("PRushReach"), 400.f },
		{ TEXT("PTwitch"), TEXT("PStalk"), 130.f, TEXT("PRush"), 400.f },
		{ TEXT("PBowed"), TEXT("PDrag"), 110.f, TEXT("PRushReach"), 400.f },
		{ TEXT("PHang"), TEXT("PStalk"), 130.f, TEXT("PRush"), 400.f } };

	const FGTStrike Strikes[] = { { TEXT("PGrab"), 0.35f, 215.f, 120.f, 0.f, true }, { TEXT("PClaw"), 0.42f, 175.f, 125.f, 1.17f, false } };

	template <class T> T* Asset(const FString& Path) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPaths::GetBaseFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn); }
	UAnimSequence* Clip(const TCHAR* Name) { return Asset<UAnimSequence>(FString(TEXT("/Game/Characters/Elias/Anims/Acts/")) + Name); }
}

AGTEnemy::AGTEnemy()
{
	PrimaryActorTick.bCanEverTick = true;
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	bUseControllerRotationYaw = false;
	BaseEyeHeight = 70.f;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 92.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0, 420, 0);
	Move->bUseRVOAvoidance = true;
	Move->AvoidanceConsiderationRadius = 120.f;
	Move->bRequestedMoveUseAcceleration = true;
	Move->MaxAcceleration = 900.f;

	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Characters/Elias/Outfit/SKM_Elias_Hands"));
	GetMesh()->SetSkeletalMeshAsset(Body.Object);
	GetMesh()->SetAnimInstanceClass(UGTPossessedAnimInstance::StaticClass());
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -89.4f), FRotator(0, -90, 0));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Block);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
}

// ---------------------------------------------------------------- who it is

int32 AGTEnemy::LookIndex() const
{
	// The same one every time the game starts.
	const FVector At = HasActorBegunPlay() ? Home.GetLocation() : GetActorLocation();
	return Look >= 0 ? Look : FMath::Abs(FMath::RoundToInt(At.X * 0.37f) + FMath::RoundToInt(At.Y * 0.73f));
}

const FGTManner& AGTEnemy::Manner() const { return Manners[LookIndex() % UE_ARRAY_COUNT(Manners)]; }
UGTPossessedAnimInstance* AGTEnemy::Anim() const { return Cast<UGTPossessedAnimInstance>(GetMesh()->GetAnimInstance()); }
FVector AGTEnemy::HeadAt() const { return GetMesh()->GetSocketLocation(TEXT("head")); }

void AGTEnemy::Dress()
{
	const int32 Which = LookIndex();
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetForcedLOD(1);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	auto Wear = [this, Body](USkeletalMeshComponent* One)
	{
		One->SetupAttachment(Body);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetLeaderPoseComponent(Body);
		One->bUseAttachParentBound = true;
		One->SetForcedLOD(1);
		One->RegisterComponent();
		Worn.Add(One);
	};
	UGTClothes* Clothes = NewObject<UGTClothes>(this);
	Clothes->Wear(TEXT("Elias"));
	Wear(Clothes);
	static const TCHAR* const Coats[] = { TEXT("MI_CoatA"), TEXT("MI_CoatB"), TEXT("MI_CoatC") };
	if (UMaterialInterface* Coat = Asset<UMaterialInterface>(FString(TEXT("/Game/Characters/Clothes/Elias/")) + Coats[Which % 3])) Clothes->SetMaterial(0, Coat);
	// Nobody may know these faces, so they are wrapped.
	USkeletalMeshComponent* Hood = NewObject<USkeletalMeshComponent>(this);
	Hood->SetSkeletalMeshAsset(Asset<USkeletalMesh>(TEXT("/Game/Characters/Elias/Built/Elias/Face/SKM_MHC_Elias_FaceMesh")));
	Wear(Hood);
	static const TCHAR* const Wraps[] = { TEXT("MI_WrapA"), TEXT("MI_WrapB"), TEXT("MI_WrapC") };
	if (UMaterialInterface* Mask = Asset<UMaterialInterface>(FString(TEXT("/Game/Weapons/Fx/")) + Wraps[(Which / 3 + Which) % 3])) for (int32 i = 0; i < Hood->GetNumMaterials(); ++i) Hood->SetMaterial(i, Mask);

	// The chip behind the right ear. It shows which way they face in the dark, and what they know.
	const USkeletalMesh* Bones = Body->GetSkeletalMeshAsset();
	const FTransform Head(Bones ? Bones->GetComposedRefPoseMatrix(FName(TEXT("head"))) : FMatrix::Identity);
	const FTransform On = FTransform(Head.GetLocation() + FVector(-9.5f, -3.5f, 8.f)).GetRelativeTransform(Head);
	Lamp = NewObject<UPointLightComponent>(this, TEXT("Lamp"));
	Lamp->SetupAttachment(Body, TEXT("head"));
	Lamp->SetRelativeLocation(On.GetLocation());
	Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Lamp->SetIntensity(0.f);
	Lamp->SetAttenuationRadius(90.f);
	Lamp->SetSourceRadius(0.6f);
	Lamp->SetCastShadows(false);
	Lamp->RegisterComponent();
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
		T.SightRange = 1300.f; T.SightHalfAngle = 60.f; T.NoticeTime = 0.8f; T.HuntSpeed = 400.f; T.AlertDelay = 0.6f; T.AlertRadius = 1000.f;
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
	GetMesh()->SetRelativeScale3D(FVector(Type == EGTEnemyType::Pursuer ? 1.14f : 0.96f + 0.018f * (LookIndex() % 5)));
	MeshHome = GetMesh()->GetRelativeTransform();
	Dress();
	GetMesh()->InitAnim(true);
	NextBreath = FMath::FRandRange(1.f, 7.f);
	NextTic = FMath::FRandRange(3.f, 12.f);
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
	Strike = nullptr;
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
	if (Awareness == EGTAwareness::Unaware) GTSound::Play(this, TEXT("PClick"), HeadAt(), 0.7f);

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

void AGTEnemy::BeginHunt(const FVector& PlayerLocation, bool bTold)
{
	if (!CanSense()) return;
	LastStimulus = PlayerLocation;
	Notice = 1.f;
	if (Awareness == EGTAwareness::Hunting) return;
	SetAwareness(EGTAwareness::Hunting);
	// Only one who has found him itself calls the others. Passed on and on, one shot would bring everybody there is.
	if (!bTold) GetWorld()->GetSubsystem<UGTHiveSubsystem>()->StartAlert(this, PlayerLocation);
	// It stares at him for a moment before it comes. Not when he is already within its reach, and not while it reels from a hit.
	if (StaggerLeft > 0.f || Doing || FVector::Dist2D(GetActorLocation(), PlayerLocation) < 260.f) return;
	Halt();
	Startle = FMath::FRandRange(0.55f, 0.95f);
	Perform(TEXT("PNotice"), 1.f, 0.08f, 0.2f);
	GTSound::Play(this, TEXT("PNotice"), HeadAt(), 1.f);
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

void AGTEnemy::TakeHit(const FGTBlow& Blow)
{
	if (Awareness == EGTAwareness::Dead || bDormant) return;
	const bool bHead = Blow.IsHead(), bLeg = Blow.IsLeg();
	Last = Blow;
	if (UGTPossessedAnimInstance* A = Anim()) A->Flinch(Blow.Bone, Blow.Way, FMath::Clamp(Blow.Amount / 45.f, 0.35f, 1.5f) * (Tuning.bUnkillable ? 0.4f : 1.f));
	if (!Tuning.bUnkillable)
	{
		Health -= Blow.Amount * (bHead ? 2.5f : bLeg || Blow.IsArm() ? 0.75f : 1.f);
		if (Health <= 0.f) { Die(Blow); return; }
	}
	if (bLeg) Lame = 0.55f;
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);

	// Two blows by hand throw it back. The next ones hurt, but it comes through them and strikes: fists alone hold nobody off.
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - ReeledAt > 3.5f) Reeled = 0;
	if (!Blow.bBullet)
	{
		ReeledAt = Now;
		if (Awareness == EGTAwareness::Hunting && ++Reeled > 2) { GTSound::Play(this, TEXT("PHurt"), HeadAt(), 0.6f); return; }
	}
	Vault.Stop(this);
	Strike = nullptr;
	Startle = 0.f;

	// From which side, seen from the body: into the chest, into the back, or a shoulder driven round.
	const bool bFromBehind = FVector::DotProduct(Blow.Way.GetSafeNormal2D(), GetActorForwardVector()) > 0.35f;
	const TCHAR* Move = bLeg ? TEXT("PHitLeg") : bFromBehind ? TEXT("PHitBack") : Blow.IsArm() ? (Blow.IsLeft() ? TEXT("PHitLeft") : TEXT("PHitRight")) : TEXT("PHitChest");
	StaggerLeft = FMath::Max(Blow.Stagger * (Tuning.bUnkillable ? 0.4f : bLeg ? 1.6f : 1.f), 0.2f);
	Halt();
	GetCharacterMovement()->StopMovementImmediately();
	Perform(Move, Tuning.bUnkillable ? 1.5f : 1.f, 0.07f, 0.3f);
	GTSound::Play(this, TEXT("PHurt"), HeadAt(), 0.8f);
	if (Player) BeginHunt(Player->GetActorLocation());
}

// ---------------------------------------------------------------- moves that carry it along

void AGTEnemy::Perform(const TCHAR* Name, float Rate, float BlendIn, float BlendOut, bool bWholeBody)
{
	Doing = Clip(Name);
	DoingAt = 0.f;
	DoingRate = Rate;
	UGTPossessedAnimInstance* A = Anim();
	if (Doing && A) A->PlayMove(Doing, bWholeBody, Rate, BlendIn, BlendOut);
	else Doing = nullptr;
}

bool AGTEnemy::TickMove(float DeltaTime)
{
	if (!Doing) return false;
	const float Before = DoingAt, Length = Doing->GetPlayLength();
	DoingAt = FMath::Min(Length, DoingAt + DeltaTime * DoingRate);
	const FTransform Step = GetMesh()->ConvertLocalRootMotionToWorld(Doing->ExtractRootMotionFromRange(Before, DoingAt, FAnimExtractContext()));
	FVector By = Step.GetTranslation();
	By.Z = 0.f;
	FHitResult Hit;
	AddActorWorldOffset(By, true, &Hit);
	// Along a wall, not stuck to it.
	if (Hit.bBlockingHit) AddActorWorldOffset(FVector::VectorPlaneProject(By * (1.f - Hit.Time), Hit.Normal) * FVector(1, 1, 0), true);
	AddActorWorldRotation(FRotator(0, Step.Rotator().Yaw, 0));
	if (DoingAt >= Length) Doing = nullptr;
	return Doing != nullptr;
}

void AGTEnemy::EndMove(float BlendOut)
{
	Doing = nullptr;
	if (UGTPossessedAnimInstance* A = Anim()) A->StopAllMontages(BlendOut);
}

// ---------------------------------------------------------------- dying

void AGTEnemy::Die(const FGTBlow& Blow)
{
	const FVector Going = GetVelocity() * FVector(1, 1, 0);
	Halt();
	SetAwareness(EGTAwareness::Dead);
	Notice = Health = 0.f;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	// Walls still stop it while it goes down. People walk over it.
	GetCapsuleComponent()->SetCollisionResponseToAllChannels(ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	FallTime = 0.f;
	bLimp = bAsleep = false;
	Carry = Going;
	const bool bRan = Going.Size() > 220.f, bFromBehind = FVector::DotProduct(Blow.Way.GetSafeNormal2D(), GetActorForwardVector()) > 0.35f;
	LimpAfter = 9.f;
	Doing = nullptr;
	// Through the head there is nobody left to fall: everything lets go at once. Running, its own weight takes it down.
	if (Blow.IsHead() || Blow.bQuiet) LimpAfter = Blow.bQuiet ? 0.f : 0.05f;
	else if (bRan) { LimpAfter = 0.32f; Perform(bFromBehind ? TEXT("PDieForward") : TEXT("PDieDrop"), 1.2f, 0.1f, 0.f); }
	else Perform(Blow.IsLeg() ? TEXT("PDieDrop") : bFromBehind ? TEXT("PDieForward") : Blow.bBullet && FMath::RandBool() ? TEXT("PDieKnees") : TEXT("PDieBack"), 1.1f, 0.08f, 0.f);
	if (!Blow.IsHead()) GTSound::Play(this, TEXT("PDie"), HeadAt(), 0.9f);
}

void AGTEnemy::GoLimp()
{
	bLimp = true;
	Doing = nullptr;
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetCollisionProfileName(TEXT("Ragdoll"));
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	// The shoulders of this body hardly turn, and a man on his back would keep his hands in the air.
	for (FConstraintInstance* Joint : Body->Constraints)
	{
		if (!Joint) continue;
		const FString Child = Joint->ConstraintBone1.ToString() + Joint->ConstraintBone2.ToString();
		if (Child.Contains(TEXT("upperarm")) && Child.Contains(TEXT("clavicle"))) { Joint->SetAngularTwistLimit(ACM_Limited, 80.f); Joint->SetAngularSwing1Limit(ACM_Limited, 80.f); Joint->SetAngularSwing2Limit(ACM_Limited, 80.f); }
		else if (Child.Contains(TEXT("lowerarm")) && Child.Contains(TEXT("hand"))) Joint->SetAngularTwistLimit(ACM_Limited, 45.f);
	}
	Body->SetSimulatePhysics(true);
	// Its joints also have motors that hold against every turn. A dead arm only falls without them.
	Body->SetAllMotorsAngularDriveParams(0.f, 4.f, 0.f);
	// The bodies take over the speed the pose had. On top of that goes what still carried it, and the round itself where it went in.
	Body->SetAllPhysicsLinearVelocity(Carry, true);
	const float Hard = Last.bQuiet ? 0.f : Last.IsHead() ? 260.f : FallTime < 0.5f ? 190.f : 40.f;
	const FName Bone = Body->GetBodyInstance(Last.Bone) ? Last.Bone : Last.IsHead() ? FName(TEXT("head")) : FName(TEXT("spine_03"));
	if (Hard > 0.f) Body->AddImpulse(Last.Way.GetSafeNormal() * Hard, Bone, true);
}

void AGTEnemy::TickFall(float DeltaTime)
{
	const float Before = FallTime;
	FallTime += DeltaTime;
	if (!bLimp)
	{
		TickMove(DeltaTime);
		if (!Carry.IsNearlyZero(5.f)) { AddActorWorldOffset(Carry * DeltaTime, true); Carry *= FMath::Exp(-2.5f * DeltaTime); }
		// The clip buckles the legs. Once the head is on its way down the body is left to fall on whatever is there.
		const float Height = HeadAt().Z - (GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		if (FallTime >= LimpAfter || Height < 105.f || (!Doing && FallTime > 0.05f)) GoLimp();
		return;
	}
	if (bAsleep) return;
	const FVector Chest = GetMesh()->GetSocketLocation(TEXT("spine_03"));
	if (Stride >= 0.f)
	{
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTFall), false, this);
		if (GetWorld()->LineTraceSingleByChannel(Floor, Chest, Chest - FVector(0, 0, 32.f), ECC_Visibility, Params)) { GTSound::Play(this, TEXT("BodyFall"), Floor.ImpactPoint, 0.9f); Stride = -1.f; FGTImpact::Pool(GetWorld(), Floor.ImpactPoint, Floor.ImpactNormal); }
	}
	// It lies still after a while and costs nothing any more.
	if (FallTime > 6.f && Before <= 6.f) GetMesh()->PutAllRigidBodiesToSleep();
	if (FallTime > 9.f) { bAsleep = true; GetMesh()->bPauseAnims = true; }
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
	EndMove(0.f);
	GetMesh()->bPauseAnims = false;
	GetMesh()->SetSimulatePhysics(false);
	GetMesh()->SetCollisionProfileName(TEXT("CharacterMesh"));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Block);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepRelativeTransform);
	GetMesh()->SetRelativeTransform(MeshHome);
	GetCapsuleComponent()->SetCollisionProfileName(TEXT("Pawn"));
	GetCapsuleComponent()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Halt();
	SetActorTransform(Home, false, nullptr, ETeleportType::ResetPhysics);
	Health = Tuning.Health;
	Notice = 0.f;
	bGrabbed = false;
	StepDown = 0.f;
	Tries = 0;
	StaggerLeft = AttackCooldown = RevealedUntil = Startle = Stride = FallTime = 0.f;
	Lame = 1.f;
	RoundAt = 0;
	Waits = 3.f;
	bLimp = bAsleep = false;
	SetAwareness(EGTAwareness::Unaware);
	SetDormant(bDormantAtCheckpoint);
}

void AGTEnemy::GoTo(const FVector& Location, float Speed)
{
	GetCharacterMovement()->MaxWalkSpeed = Speed * Lame;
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

// ---------------------------------------------------------------- every frame

void AGTEnemy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bDormant) return;
	TickLamp(DeltaTime);
	if (Awareness == EGTAwareness::Dead) { TickFall(DeltaTime); return; }
	if (bGrabbed) return;
	AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player) return;
	TickSounds(DeltaTime);
	TickDoors(DeltaTime);
	const float Sight = Player->IsDead() ? 0.f : SeePlayer(Player);
	TickHead(DeltaTime, Player, Sight > 0.f);
	StateTime += DeltaTime;
	AttackCooldown -= DeltaTime;
	if (Vault.IsActive()) { Vault.Tick(this, DeltaTime); return; }
	if (StaggerLeft > 0.f)
	{
		TickMove(DeltaTime);
		// It gets up out of it as soon as it can.
		if ((StaggerLeft -= DeltaTime) <= 0.f) EndMove(0.3f);
		return;
	}
	// He is down. They stand where they are and look.
	if (Player->IsDead()) { Halt(); return; }
	if (Startle > 0.f)
	{
		TickMove(DeltaTime);
		Face(Player->GetActorLocation(), DeltaTime, 3.5f);
		if ((Startle -= DeltaTime) <= 0.f) EndMove(0.25f);
		return;
	}
	if (Awareness == EGTAwareness::Hunting) { TickHunt(DeltaTime, Player, Sight > 0.f); return; }

	if (Sight > 0.f)
	{
		Notice = FMath::Min(1.f, Notice + DeltaTime * Sight / Tuning.NoticeTime);
		if (Notice >= 1.f) { BeginHunt(Player->GetActorLocation()); return; }
		if (Notice >= SuspiciousAt) Investigate(Player->GetActorLocation());
	}
	else Notice = FMath::Max(0.f, Notice - DeltaTime * 0.12f);
	TickCalm(DeltaTime);
}

void AGTEnemy::TickHead(float DeltaTime, const AGTCharacter* Player, bool bSees)
{
	UGTPossessedAnimInstance* A = Anim();
	if (!A) return;
	FRotator Want = FRotator::ZeroRotator;
	float Rate = 3.f;
	if (Awareness != EGTAwareness::Unaware && !bReturning)
	{
		// The head is there before the body has understood, and it goes further than a head should.
		const FVector To = (bSees || Player->IsDead() ? Player->GetPawnViewLocation() : LastStimulus + FVector(0, 0, 40.f)) - HeadAt();
		const FRotator Off = (To.Rotation() - GetActorRotation()).GetNormalized();
		Want = FRotator(FMath::Clamp(Off.Pitch, -30.0, 20.0), FMath::Clamp(Off.Yaw, -88.0, 88.0), TicSide * (Awareness == EGTAwareness::Suspicious ? 16.f : 7.f));
		Rate = Awareness == EGTAwareness::Suspicious ? 11.f : 14.f;
	}
	else if ((NextTic -= DeltaTime) < 0.f)
	{
		// Left alone, something pulls at the neck now and then.
		Tic = 0.28f;
		TicSide = FMath::RandBool() ? 1.f : -1.f;
		NextTic = FMath::FRandRange(5.f, 16.f);
		GTSound::Play(this, TEXT("PClick"), HeadAt(), 0.5f);
	}
	if ((Tic -= DeltaTime) > 0.f) { Want = FRotator(6.f, TicSide * 34.f, TicSide * 22.f); Rate = 26.f; }
	A->HeadWant = Want;
	A->HeadRate = Rate;
}

void AGTEnemy::TickSounds(float DeltaTime)
{
	const float Speed = GetVelocity().Size2D();
	const bool bRuns = Speed > 250.f;
	Stride += Speed * DeltaTime;
	if (Stride > (bRuns ? 125.f : 62.f)) { Stride = 0.f; GTSound::Play(this, bRuns ? TEXT("PStep") : TEXT("PDrag"), GetActorLocation() - FVector(0, 0, 88.f), bRuns ? 0.9f : 0.5f); }
	if ((NextBreath -= DeltaTime) > 0.f) return;
	const bool bHunts = Awareness == EGTAwareness::Hunting;
	NextBreath = bHunts ? FMath::FRandRange(1.8f, 2.8f) : FMath::FRandRange(6.f, 11.f);
	GTSound::Play(this, bHunts ? TEXT("PRush") : TEXT("PBreath"), HeadAt(), bHunts ? 0.8f : 0.6f);
}

void AGTEnemy::TickLamp(float DeltaTime)
{
	if (!Lamp) return;
	const float T = GetWorld()->GetTimeSeconds() + LookIndex();
	float Want = 0.f;
	FLinearColor Colour(1.f, 0.30f, 0.06f);
	switch (Awareness)
	{
	case EGTAwareness::Unaware: Want = 0.2f + 0.25f * FMath::Square(FMath::Max(0.f, FMath::Sin(T * 1.3f))); break;
	case EGTAwareness::Suspicious: Want = FMath::Fmod(T * 3.2f, 1.f) < 0.5f ? 0.6f : 0.12f; break;
	case EGTAwareness::Hunting: Want = 0.7f; Colour = FLinearColor(1.f, 0.05f, 0.02f); break;
	// Burns out: a few last flickers.
	case EGTAwareness::Dead: Want = FallTime < 2.2f && FMath::PerlinNoise1D(T * 11.f) > FallTime * 0.35f - 0.3f ? 0.7f : 0.f; Colour = FLinearColor(1.f, 0.05f, 0.02f); break;
	}
	LampPower = FMath::FInterpTo(LampPower, Want, DeltaTime, 16.f);
	Lamp->SetIntensity(LampPower);
	Lamp->SetLightColor(Colour);
}

void AGTEnemy::TickDoors(float DeltaTime)
{
	const AAIController* AI = Cast<AAIController>(GetController());
	if ((NextDoor -= DeltaTime) > 0.f || !AI || AI->GetMoveStatus() != EPathFollowingStatus::Moving) return;
	NextDoor = 0.12f;
	const bool bHard = Awareness == EGTAwareness::Hunting;
	for (TActorIterator<AGTDoor> It(GetWorld()); It; ++It)
	{
		const FVector To = (It->FocusPoint() - GetActorLocation()) * FVector(1, 1, 0);
		if (!It->IsOpen() && FMath::Abs(It->FocusPoint().Z - GetActorLocation().Z) < 150.f && To.Size() < (bHard ? 115.f : 85.f) && FVector::DotProduct(To.GetSafeNormal(), GetActorForwardVector()) > 0.4f) It->Shove(this, bHard);
	}
}

void AGTEnemy::TickRound(float DeltaTime)
{
	if (Round.IsEmpty() || (Waits -= DeltaTime) > 0.f) return;
	const FVector& To = Round[RoundAt % Round.Num()];
	if (FVector::Dist2D(GetActorLocation(), To) > 85.f) { GoTo(To, Manner().WalkSpeed); return; }
	Halt();
	++RoundAt;
	Waits = FMath::FRandRange(4.f, 7.f);
}

void AGTEnemy::TickCalm(float DeltaTime)
{
	if (Awareness == EGTAwareness::Unaware) TickRound(DeltaTime);
	if (Awareness != EGTAwareness::Suspicious) return;

	if (bReturning)
	{
		if (FVector::Dist2D(GetActorLocation(), Home.GetLocation()) > 80.f) { GoTo(Home.GetLocation(), Tuning.WalkSpeed); return; }
		Halt();
		Face(Home.GetLocation() + Home.GetRotation().GetForwardVector() * 300.f, DeltaTime, 4.f);
		if (Notice <= 0.f) SetAwareness(EGTAwareness::Unaware);
		return;
	}

	// The head is already there. The body follows, goes to look, and gives up.
	if (StateTime < 0.9f) Halt();
	else if (StateTime < 2.f) { Halt(); Face(LastStimulus, DeltaTime, 2.6f); }
	else if (FVector::Dist2D(GetActorLocation(), LastStimulus) > 110.f && StateTime < 14.f) GoTo(LastStimulus, Tuning.WalkSpeed);
	else
	{
		UnseenTime += DeltaTime;
		Halt();
		if (UnseenTime > 4.5f) bReturning = true;
	}
}

void AGTEnemy::TickHunt(float DeltaTime, AGTCharacter* Player, bool bSees)
{
	const float Distance = FVector::Dist2D(GetActorLocation(), Player->GetActorLocation());
	if (bSees) { LastStimulus = Player->GetActorLocation(); UnseenTime = 0.f; }
	else UnseenTime += DeltaTime;

	if (Strike)
	{
		const bool bGoing = TickMove(DeltaTime);
		const float Due = Swings == 0 ? Strike->HitAt : Strike->AgainAt;
		if (Strike->bOnTheRun)
		{
			if (Swings == 0 && Distance > 85.f) GoTo(Player->GetActorLocation(), Tuning.HuntSpeed);
			else Halt();
		}
		// It can be stepped aside from: the last part of the lunge goes where it was aimed.
		if (!bStruck && DoingAt < Due - 0.18f && bGoing) Face(Player->GetActorLocation(), DeltaTime, Swings == 0 ? 9.f : 4.f);
		if (!bStruck && (DoingAt >= Due || !bGoing))
		{
			const FVector To = (Player->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			const bool bLands = Distance < Strike->Reach && FVector::DotProduct(To, GetActorForwardVector()) > 0.55f && !Player->IsHiding();
			if (bLands) Player->TakeHit(Tuning.Damage, this);
			else GTSound::Play(this, TEXT("Whoosh"), HeadAt(), 0.5f);
			bStruck = bLands || ++Swings > 1 || Strike->AgainAt <= 0.f;
		}
		if (!bGoing) { Strike = nullptr; AttackCooldown = FMath::FRandRange(0.5f, 1.1f); }
		return;
	}

	// Saw him climb in: the hiding place doesn't save him.
	if (Player->IsHiding() && Player->WasSeenHiding() && Distance < 200.f) { Player->LeaveHiding(); return; }

	// Out of the run it throws its arms around him, still running. It only stands up to strike when it stands before him.
	const FGTStrike& Next = Strikes[GetVelocity().SizeSquared2D() > FMath::Square(140.f) ? 0 : 1];
	// One at a time, or a crowd would kill him in a blink.
	if (bSees && Distance < Next.From && AttackCooldown <= 0.f && GetWorld()->GetSubsystem<UGTHiveSubsystem>()->MayStrike())
	{
		if (!Next.bOnTheRun) Halt();
		Strike = &Next;
		bStruck = false;
		Swings = 0;
		Perform(Next.Clip, 1.f, Next.bOnTheRun ? 0.15f : 0.2f, 0.3f, !Next.bOnTheRun);
		GTSound::Play(this, TEXT("PStrike"), HeadAt(), 1.f);
		if (!Doing) Strike = nullptr;
		return;
	}

	if (UnseenTime > 6.f && Type != EGTEnemyType::Pursuer)
	{
		Notice = 0.9f;
		SetAwareness(EGTAwareness::Suspicious);
		return;
	}

	float Speed = Tuning.HuntSpeed;
	// Walks up as if nothing is wrong, and is suddenly there.
	if (Type == EGTEnemyType::Mimic && Distance < 380.f) Speed = 500.f;
	const FVector Goal = Type == EGTEnemyType::Pursuer ? Player->GetActorLocation() : LastStimulus;
	if (Distance > AttackRange * 0.8f || !bSees)
	{
		if (StepDown > 0.f)
		{
			// Up on a car or a crate there is no walkable ground: straight towards him, and off the edge.
			StepDown -= DeltaTime;
			GetCharacterMovement()->MaxWalkSpeed = 220.f * Lame;
			AddMovementInput((Goal - GetActorLocation()).GetSafeNormal2D());
			Face(Goal, DeltaTime, 5.f);
			return;
		}
		GoTo(Goal, Speed);
		// The path ends at low walls, so being stopped short of him means there may be one to climb.
		StuckTime = GetVelocity().Size2D() < 40.f && FVector::Dist2D(GetActorLocation(), Goal) > 120.f ? StuckTime + DeltaTime : 0.f;
		if (GetVelocity().Size2D() > 40.f) Tries = 0;
		if (StuckTime > 0.25f)
		{
			Halt();
			const bool bClimbs = Vault.TryStart(this, Goal - GetActorLocation(), 160.f);
			StuckTime = bClimbs ? 0.f : -0.5f;
			Tries = bClimbs ? 0 : Tries + 1;
			if (Tries > 1) StepDown = 0.6f;
		}
	}
	else { Halt(); Face(Player->GetActorLocation(), DeltaTime, 8.f); }
}
