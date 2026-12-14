#include "GTWorld.h"
#include "GameFramework/WorldSettings.h"
#include "GameFramework/PlayerController.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/App.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GTEnemy.h"
#include "GTHiveSubsystem.h"
#include "GTHome.h"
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
	static const TCHAR* const Sounds[] = { TEXT("GunSlide"), TEXT("TakeAmmo"), TEXT("TakeMetal"), TEXT("TakeMetal"), TEXT("Bandage") };
	GTSound::Play(this, Sounds[int32(Kind)], Player->GetActorLocation(), 0.8f);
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
	Mesh->SetCanEverAffectNavigation(false);
}

// Nobody stops at a closed door: they push it open. A barred gate and a shutter are in the way until they are open.
void AGTDoor::Block()
{
	Mesh->SetCanEverAffectNavigation(!bOpen && (IsShutter() || bOneSide));
	// Once open it gives way instead, see GiveWay. A fixed one would catch people between itself and the wall.
	if (!IsShutter()) Mesh->SetCollisionResponseToChannel(ECC_Pawn, bOpen ? ECR_Ignore : ECR_Block);
}

/** An open door swings away from whoever walks into it. */
void AGTDoor::GiveWay(const ACharacter* Who, float DeltaTime)
{
	if (!Who || FMath::Abs(Who->GetActorLocation().Z - Hinge.Z - 100.f) > 120.f) return;
	const FVector Leaf = (Mesh->Bounds.Origin - Hinge) * FVector(1, 1, 0), Arm = Leaf.GetSafeNormal(), To = Who->GetActorLocation() - Hinge;
	const float Along = FVector::DotProduct(To, Arm), Off = FVector::DotProduct(To, FVector(-Arm.Y, Arm.X, 0)), Room = Who->GetCapsuleComponent()->GetScaledCapsuleRadius() + 5.f;
	if (Along < 0.f || Along > Leaf.Size() * 2.f + Room * 0.7f || FMath::Abs(Off) >= Room) return;
	const float Turn = FMath::Min(FMath::RadiansToDegrees((Room - FMath::Abs(Off)) / FMath::Max(Along, 30.f)), 300.f * DeltaTime);
	Rest = FMath::Clamp(Swing - FMath::Sign(Off) * Side * Turn, 20.f, 130.f);
	if (Rest == Swing) return;
	Swing = Rest;
	Speed = 0.f;
	Force = 1.f;
	Place();
}

void AGTDoor::BeginPlay()
{
	Super::BeginPlay();
	Shut = GetActorTransform();
	const FBox Size = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBoundingBox() : FBox(FVector(-50), FVector(50));
	Hinge = Shut.TransformPosition(FVector(Size.GetCenter().X, bHingesRight ? Size.Max.Y : Size.Min.Y, Size.Min.Z));
	Tall = Size.GetSize().Z * Shut.GetScale3D().Z;
	Block();
}

FVector AGTDoor::FocusPoint() const { return HasActorBegunPlay() ? FVector(Shut.GetLocation().X, Shut.GetLocation().Y, Hinge.Z + 108.f) : Super::FocusPoint(); }

bool AGTDoor::IsBarredFor(const AActor* Who) const { return bOneSide && FVector::DotProduct(Who->GetActorLocation() - Shut.GetLocation(), Shut.GetUnitAxis(EAxis::X)) < 0.f; }

void AGTDoor::Use(AGTCharacter* Player)
{
	if (IsBarredFor(Player)) { GTSound::Play(this, TEXT("DoorLocked"), FocusPoint(), 0.7f); return; }
	if (IsShutter()) { bOpen = true; Block(); return; }
	Open(Player, 1.f);
	// Pushed open crouched, it makes next to no noise.
	const bool bSoft = Player->IsCrouched();
	Player->MakeNoise(bOneSide ? 700.f : bSoft ? 90.f : 260.f);
	GTSound::Play(this, bOneSide ? TEXT("GateBar") : TEXT("DoorOpen"), FocusPoint(), bSoft ? 0.35f : 0.8f);
}

void AGTDoor::Open(const AActor* Who, float Hard)
{
	bOpen = true;
	Rest = 96.f;
	Block();
	// Away from whoever opens it.
	const bool bAhead = FVector::DotProduct(Who->GetActorLocation() - Shut.GetLocation(), Shut.GetUnitAxis(EAxis::X)) < 0.f;
	Side = (bAhead ? 1.f : -1.f) * (bHingesRight ? 1.f : -1.f);
	Speed = 0.f;
	Force = Hard;
}

bool AGTDoor::Shove(const AActor* Who, bool bHard)
{
	if (bOpen) return true;
	if (IsShutter() || IsBarredFor(Who)) return false;
	Open(Who, bHard ? 3.2f : 0.45f);
	GTSound::Play(this, TEXT("DoorOpen"), FocusPoint(), bHard ? 1.f : 0.4f, bHard ? 1.25f : 0.85f);
	return true;
}

void AGTDoor::RestoreCheckpoint()
{
	bOpen = bOpenAtCheckpoint;
	Side = SideAtCheckpoint;
	Rest = 96.f;
	Swing = bOpen ? (IsShutter() ? 1.f : 96.f) : 0.f;
	Speed = 0.f;
	bLifting = false;
	Place();
	Block();
}

void AGTDoor::Place()
{
	if (IsShutter()) { SetActorLocation(Shut.GetLocation() + FVector(0, 0, (Tall - 12.f) * Swing)); return; }
	const FQuat Turn(FVector::ZAxisVector, FMath::DegreesToRadians(Swing * Side));
	SetActorLocationAndRotation(Hinge + Turn.RotateVector(Shut.GetLocation() - Hinge), Turn * Shut.GetRotation());
}

void AGTDoor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (IsShutter())
	{
		AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
		const float Held = Player ? Player->HoldingOn(this) : 0.f;
		const float Before = Swing;
		if (bOpen) Swing = FMath::FInterpConstantTo(Swing, 1.f, DeltaTime, 0.9f);
		else if (Held > 0.f)
		{
			if (!bLifting)
			{
				// Everything behind him hears it, at once and for as long as it goes on.
				bLifting = true;
				GTSound::Play(this, TEXT("ShutterUp"), FocusPoint(), 1.f);
				Player->MakeNoise(2600.f);
				if (!WakeTag.IsNone()) for (AGTEnemy* Enemy : TArray<TObjectPtr<AGTEnemy>>(GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())) if (IsValid(Enemy) && Enemy->DormantTag == WakeTag) Enemy->Wake();
			}
			// He gets it up in pulls.
			const float Share = FMath::Clamp(Held / HoldSeconds, 0.f, 1.f);
			Swing = FMath::FInterpTo(Swing, 0.62f * (Share + 0.045f * FMath::Sin(Share * 2.f * PI * 4.f)), DeltaTime, 14.f);
			Speed = 0.f;
		}
		else if (Swing > 0.f)
		{
			Speed += 5.f * DeltaTime;
			Swing = FMath::Max(0.f, Swing - Speed * DeltaTime);
			if (Swing <= 0.f) { GTSound::Play(this, TEXT("ShutterDrop"), FocusPoint(), 1.f); if (Player) Player->MakeNoise(2000.f); }
		}
		if (Held <= 0.f) bLifting = false;
		if (Swing != Before) Place();
		return;
	}
	if (bOpen && Swing > 55.f - FMath::Max(0.f, 96.f - Rest))
	{
		GiveWay(Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0)), DeltaTime);
		for (const AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies()) if (IsValid(Enemy) && Enemy->CanSense()) GiveWay(Enemy, DeltaTime);
	}
	const float Want = bOpen ? Rest : 0.f;
	if (FMath::IsNearlyEqual(Swing, Want, 0.05f)) return;
	// Pushed hard at first, then it runs out against its own weight.
	Speed = FMath::Min(Speed + 900.f * Force * Force * DeltaTime, FMath::Max(8.f, FMath::Abs(Want - Swing) * 4.2f * Force));
	Swing = FMath::FInterpConstantTo(Swing, Want, DeltaTime, Speed);
	Place();
}

// ---------------------------------------------------------------- volumes

AGTShadow::AGTShadow()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(150));
	Box->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	// That profile still stops sight lines, bullets and the look for room to climb.
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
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
	// That profile still stops sight lines, bullets and the look for room to climb.
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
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
	const bool bArms = PistolRounds > 0 && !Player->bHasPistol;
	if (bArms) Player->GivePistol(PistolRounds);
	if (!Objective.IsEmpty()) if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(Objective);
	if (!SleepTag.IsNone())
	{
		for (AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
		{
			if (IsValid(Enemy) && Enemy->DormantTag == SleepTag) Enemy->Sleep();
		}
	}
	// What he starts with is there again when he dies before the first checkpoint.
	if (bCheckpoint || bArms) if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) { if (!bCheckpoint) Mode->Checkpoints = 0; Mode->SaveCheckpoint(); }
	if (bFinish) if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) Mode->Finish();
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
	DiedHere = 0;
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->SetBreather(0);
}

void AGTGameMode::PlayerDied()
{
	++Deaths;
	++DiedHere;
	GetWorldTimerManager().SetTimer(RespawnTimer, this, &AGTGameMode::RestoreCheckpoint, 1.9f, false);
}

int32 AGTGameMode::Killed() const
{
	int32 Count = 0;
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It) Count += It->Awareness == EGTAwareness::Dead;
	return Count;
}

void AGTGameMode::Finish()
{
	if (FinishedAt >= 0.f) return;
	FinishedAt = GetWorld()->GetTimeSeconds();
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ClearAlerts();
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It) if (It->Awareness != EGTAwareness::Dead) It->SetActorTickEnabled(false);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetIgnoreMoveInput(true);
}

void AGTGameMode::Again() { UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this))); }

void AGTGameMode::RestoreCheckpoint()
{
	GetWorldTimerManager().ClearTimer(RespawnTimer);
	AGTCharacter* Player = Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || Checkpoints == 0) return;
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ClearAlerts();
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	for (TActorIterator<AGTInteractable> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	for (TActorIterator<AGTTrigger> It(GetWorld()); It; ++It) It->RestoreCheckpoint();
	// A checkpoint reached with nothing left must not be a trap: whoever died gets enough to try again, and from the second time on a little more room. Nothing says so.
	FGTPlayerSnapshot Back = Snapshot;
	if (DiedHere > 0)
	{
		Back.Health = 100.f;
		if (Back.bHasPistol) { const int32 All = FMath::Max(Back.Loaded + Back.Reserve, 6); Back.Loaded = FMath::Min(All, Player->MagazineSize); Back.Reserve = All - Back.Loaded; }
	}
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->SetBreather(DiedHere);
	Player->RestoreSnapshot(Back);
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(ObjectiveAtCheckpoint);
}
