#include "GTWorld.h"
#include "GameFramework/WorldSettings.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/App.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GTEnemy.h"
#include "GTHiveSubsystem.h"
#include "GTHud.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

// ---------------------------------------------------------------- interactables

AGTInteractable::AGTInteractable()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
}

FVector AGTInteractable::FocusPoint() const
{
	return Mesh->Bounds.Origin;
}

AGTPickup::AGTPickup()
{
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
}

void AGTPickup::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	static const TCHAR* const Names[] = { TEXT("SM_GT_Pistol"), TEXT("SM_GT_Ammo"), TEXT("SM_GT_Pipe"), TEXT("SM_GT_Knife"), TEXT("SM_GT_Medkit") };
	const FString Name = Names[int32(Kind)];
	Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Weapons/Models/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn));
}

FString AGTPickup::Prompt(const AGTCharacter* Player) const
{
	switch (Kind)
	{
	case EGTPickupKind::Pistol: return TEXT("TAKE PISTOL");
	case EGTPickupKind::Ammo: return FString::Printf(TEXT("TAKE %d ROUNDS"), Amount);
	case EGTPickupKind::Pipe: return TEXT("TAKE PIPE");
	case EGTPickupKind::Knife: return TEXT("TAKE KNIFE");
	default: return TEXT("USE MEDKIT");
	}
}

bool AGTPickup::CanUse(const AGTCharacter* Player) const
{
	return !bTaken && (Kind != EGTPickupKind::Medkit || Player->Health < 100.f);
}

void AGTPickup::Use(AGTCharacter* Player)
{
	switch (Kind)
	{
	case EGTPickupKind::Pistol: Player->GivePistol(Amount); break;
	case EGTPickupKind::Ammo: Player->Reserve += Amount; break;
	case EGTPickupKind::Pipe: Player->GiveMelee(EGTMelee::Pipe, Amount); break;
	case EGTPickupKind::Knife: Player->GiveMelee(EGTMelee::Knife, Amount); break;
	case EGTPickupKind::Medkit: Player->Health = FMath::Min(100.f, Player->Health + Amount); break;
	}
	SetTaken(true);
}

void AGTPickup::SetTaken(bool bNew)
{
	bTaken = bNew;
	SetActorHiddenInGame(bNew);
}

AGTHideSpot::AGTHideSpot()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Locker(TEXT("/Engine/BasicShapes/Cube"));
	Mesh->SetStaticMesh(Locker.Object);
}

void AGTHideSpot::Use(AGTCharacter* Player)
{
	bool bSeen = false;
	for (const AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
	{
		if (!IsValid(Enemy) || Enemy->Awareness != EGTAwareness::Hunting || !Enemy->CanSense()) continue;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTHide), false, Enemy);
		Params.AddIgnoredActor(Player);
		Params.AddIgnoredActor(this);
		bSeen |= !GetWorld()->LineTraceTestByChannel(Enemy->GetPawnViewLocation(), Player->GetActorLocation(), ECC_Visibility, Params);
	}
	Player->EnterHiding(this, bSeen);
}

AGTDoor::AGTDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Slab(TEXT("/Engine/BasicShapes/Cube"));
	Mesh->SetStaticMesh(Slab.Object);
	Mesh->SetMobility(EComponentMobility::Movable);
}

void AGTDoor::Use(AGTCharacter* Player)
{
	bOpen = true;
	Player->MakeNoise(HoldSeconds > 0.f ? 900.f : 250.f);
}

void AGTDoor::RestoreCheckpoint()
{
	bOpen = bOpenAtCheckpoint;
}

void AGTDoor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Want = bOpen ? 265.f : 0.f;
	if (FMath::IsNearlyEqual(Slide, Want)) return;
	const float Before = Slide;
	Slide = FMath::FInterpConstantTo(Slide, Want, DeltaTime, 420.f);
	AddActorWorldOffset(FVector(0, 0, Slide - Before));
}

// ---------------------------------------------------------------- volumes

AGTShadow::AGTShadow()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(150));
	Box->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	// That profile still stops sight lines.
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Box->SetCanEverAffectNavigation(false);
}

void AGTShadow::NotifyActorBeginOverlap(AActor* Other)
{
	if (AGTCharacter* Player = Cast<AGTCharacter>(Other)) ++Player->Shadows;
}

void AGTShadow::NotifyActorEndOverlap(AActor* Other)
{
	if (AGTCharacter* Player = Cast<AGTCharacter>(Other)) Player->Shadows = FMath::Max(0, Player->Shadows - 1);
}

AGTTrigger::AGTTrigger()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(150));
	Box->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	// That profile still stops sight lines.
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Box->SetCanEverAffectNavigation(false);
}

void AGTTrigger::BeginPlay()
{
	Super::BeginPlay();
	// He may have spawned inside it, before the display existed.
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this]
	{
		APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
		if (Player && IsOverlappingActor(Player)) NotifyActorBeginOverlap(Player);
	}), 0.5f, false);
}

void AGTTrigger::NotifyActorBeginOverlap(AActor* Other)
{
	AGTCharacter* Player = Cast<AGTCharacter>(Other);
	if (!Player || bFired || Player->IsDead()) return;
	if (!AGTHud::Get(this)) return;
	bFired = true;
	if (!Objective.IsEmpty()) if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(Objective);
	if (!SleepTag.IsNone())
	{
		for (AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
		{
			if (IsValid(Enemy) && Enemy->DormantTag == SleepTag) Enemy->Sleep();
		}
	}
	if (bCheckpoint) if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) Mode->SaveCheckpoint();
	if (HijackFlags) Player->Hijack(HijackFlags, HijackSeconds);
	if (WakeTag.IsNone()) return;
	for (AGTEnemy* Enemy : TArray<TObjectPtr<AGTEnemy>>(GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies()))
	{
		if (IsValid(Enemy) && Enemy->DormantTag == WakeTag) Enemy->Wake();
	}
}

// ---------------------------------------------------------------- game mode

AGTGameMode::AGTGameMode()
{
	DefaultPawnClass = AGTCharacter::StaticClass();
	HUDClass = AGTHud::StaticClass();
}

void AGTGameMode::StartPlay()
{
	Super::StartPlay();
	// After a long stall the world goes on from where it was; it does not jump ahead.
	GetWorldSettings()->MaxUndilatedFrameTime = 0.1f;
	// An almost empty picture, like a fade or a white flash, would run at hundreds of frames a second for nothing. -nolimit measures without it.
	if (!FApp::UseFixedTimeStep() && GEngine->GetMaxFPS() <= 0.f) GEngine->SetMaxFPS(FParse::Param(FCommandLine::Get(), TEXT("nolimit")) ? 0.f : 60.f);
	GetWorldTimerManager().SetTimerForNextTick(this, &AGTGameMode::SaveCheckpoint);
}

void AGTGameMode::SaveCheckpoint()
{
	const AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || Player->IsDead()) return;
	Snapshot = Player->TakeSnapshot();
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It) It->SaveCheckpoint();
	for (TActorIterator<AGTInteractable> It(GetWorld()); It; ++It) It->SaveCheckpoint();
	for (TActorIterator<AGTTrigger> It(GetWorld()); It; ++It) It->SaveCheckpoint();
	if (AGTHud* Hud = AGTHud::Get(this))
	{
		ObjectiveAtCheckpoint = Hud->GetObjective();
		if (Checkpoints > 0) Hud->Notify(TEXT("CHECKPOINT"));
	}
	++Checkpoints;
}

void AGTGameMode::PlayerDied()
{
	++Deaths;
	GetWorldTimerManager().SetTimer(RespawnTimer, this, &AGTGameMode::RestoreCheckpoint, 2.6f, false);
}

void AGTGameMode::RestoreCheckpoint()
{
	GetWorldTimerManager().ClearTimer(RespawnTimer);
	AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || Checkpoints == 0) return;
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ClearAlerts();
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	for (TActorIterator<AGTInteractable> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	for (TActorIterator<AGTTrigger> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	Player->RestoreSnapshot(Snapshot);
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(ObjectiveAtCheckpoint);
}
