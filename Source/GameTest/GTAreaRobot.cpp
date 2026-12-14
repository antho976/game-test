#include "GTAreaRobot.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GTCharacter.h"
#include "GTEnemy.h"
#include "GTWorld.h"
#include "InputKeyEventArgs.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"

static TAutoConsoleVariable<int32> CVarQuiet(TEXT("gt.RobotQuiet"), 0, TEXT("1: the robot goes through the area crouched and fights only when it is found out."));

static TAutoConsoleVariable<int32> CVarRounds(TEXT("gt.RobotRounds"), -1, TEXT("0 or more: the robot comes to the first checkpoint with this many rounds."));

#define ROBOT(Format, ...) UE_LOG(LogTemp, Display, TEXT("ROBOT %5.1f ") TEXT(Format), Time, ##__VA_ARGS__)

bool UGTAreaRobot::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	const IConsoleVariable* On = IConsoleManager::Get().FindConsoleVariable(TEXT("gt.Robot"));
	return World && World->IsGameWorld() && On && On->GetInt() > 0 && Super::ShouldCreateSubsystem(Outer);
}

void UGTAreaRobot::Press(const FKey& Key, bool bDown)
{
	if (Down.Contains(Key) == bDown) return;
	if (bDown) Down.Add(Key); else Down.Remove(Key);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
}

bool UGTAreaRobot::Tap(const FKey& Key, float Gap)
{
	float& Last = Tapped.FindOrAdd(Key, -9.f);
	if (Time - Last < Gap) return false;
	Last = Time;
	Press(Key, true);
	return true;
}

void UGTAreaRobot::LetGo() { for (const FKey& Key : Down.Array()) Press(Key, false); }

void UGTAreaRobot::LookAt(const FVector& At, float Rate)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (AController* C = Him->GetController(); C && PC && PC->PlayerCameraManager) C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), (At - PC->PlayerCameraManager->GetCameraLocation()).Rotation(), Step, Rate));
}

void UGTAreaRobot::WalkTo(const FVector& To, bool bRun)
{
	FVector Next = To;
	const FVector Here = Him->GetActorLocation();
	if (const UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), Here, To); Path && Path->PathPoints.Num() > 1)
	{
		if (Path->IsPartial() && FVector::Dist2D(Path->PathPoints.Last(), Here) < 60.f && !NoWay.Equals(To, 50.f)) { NoWay = To; ROBOT("finds no way from %.0f %.0f %.0f to %.0f %.0f %.0f", Here.X, Here.Y, Here.Z, To.X, To.Y, To.Z); }
		for (int32 i = 1; i < Path->PathPoints.Num(); ++i) { Next = Path->PathPoints[i]; if (FVector::Dist2D(Next, Here) > 45.f) break; }
	}
	const FVector Way = (Next - Here) * FVector(1, 1, 0);
	if (AController* C = Him->GetController()) C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), FRotator(-5.f, Way.Rotation().Yaw, 0), Step, 12.f));
	Press(EKeys::W, true);
	Press(EKeys::LeftShift, bRun);
	if (FVector::Dist2D(Here, Was) < 20.f * Step) Stuck += Step; else Stuck = FMath::Max(0.f, Stuck - Step);
	if (Stuck > 0.9f && Aside <= 0.f) { Aside = 0.7f; Stuck = 0.f; bLeft = !bLeft; ROBOT("stuck at %.0f %.0f", Here.X, Here.Y); }
	Aside -= Step;
	Press(EKeys::A, Aside > 0.f && bLeft);
	Press(EKeys::D, Aside > 0.f && !bLeft);
}

/** Everything there is to take and every checkpoint, in the order the area is walked: from the street southwards. */
void UGTAreaRobot::Plan()
{
	bPlanned = true;
	for (TActorIterator<AGTPickup> It(GetWorld()); It; ++It) Todo.Add(*It);
	for (TActorIterator<AGTTrigger> It(GetWorld()); It; ++It) if (It->bCheckpoint || It->bFinish) Todo.Add(*It);
	for (TActorIterator<AGTDoor> It(GetWorld()); It; ++It) if (It->IsShutter()) Todo.Add(*It);
	Todo.Sort([](const TWeakObjectPtr<AActor>& A, const TWeakObjectPtr<AActor>& B) { return FMath::FloorToInt(A->GetActorLocation().Y / 250.f) != FMath::FloorToInt(B->GetActorLocation().Y / 250.f) ? A->GetActorLocation().Y < B->GetActorLocation().Y : A->GetActorLocation().X < B->GetActorLocation().X; });
	ROBOT("has %d things to do", Todo.Num());
}

AGTEnemy* UGTAreaRobot::Threat() const
{
	AGTEnemy* Best = nullptr;
	float Near = 1400.f;
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It)
	{
		if (It->Awareness != EGTAwareness::Hunting || It->bDormant) continue;
		const float Far = FVector::Dist(It->GetActorLocation(), Him->GetActorLocation());
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTAreaRobot), false, Him);
		Params.AddIgnoredActor(*It);
		if (Far < Near && !GetWorld()->LineTraceSingleByChannel(Hit, Him->GetPawnViewLocation(), It->HeadAt(), ECC_Visibility, Params)) { Near = Far; Best = *It; }
	}
	return Best;
}

/** Says what a round would hit before it gets to the one he shoots at. */
void UGTAreaRobot::InTheWay(const AGTEnemy* One) const
{
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTAreaRobot), false, Him);
	const FVector From = Him->GetPawnViewLocation(), To = One->GetMesh()->GetSocketLocation(TEXT("spine_04"));
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, To, GT_TRACE_WEAPON, Params) && Hit.GetActor() != One)
		ROBOT("  %s is in the way, %s at %.0f %.0f %.0f, shot from %.0f %.0f", *GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()), Hit.ImpactPoint.X, Hit.ImpactPoint.Y, Hit.ImpactPoint.Z, From.X, From.Y);
}

bool UGTAreaRobot::Fight()
{
	AGTEnemy* One = Threat();
	if (!One) { AimFor = 0.f; Press(EKeys::RightMouseButton, false); return false; }
	const float Far = FVector::Dist2D(One->GetActorLocation(), Him->GetActorLocation());
	for (const FKey& Key : { EKeys::W, EKeys::A, EKeys::D, EKeys::LeftShift, EKeys::E }) Press(Key, false);
	const bool bGun = Him->Loaded > 0 && !Him->IsReloading();
	if (Him->Loaded <= 0 && Him->Reserve > 0 && Far > 450.f) Tap(EKeys::R, 1.f);
	Press(EKeys::RightMouseButton, bGun);
	// Shoots like a person who is frightened but knows how: at the chest, after a moment.
	LookAt(One->GetMesh()->GetSocketLocation(bGun ? TEXT("spine_04") : TEXT("spine_03")), 9.f);
	if (bGun) { AimFor += Step; Press(EKeys::S, Far < 350.f); if (AimFor > 0.55f && Far < 1100.f && Tap(EKeys::LeftMouseButton, 0.65f)) { ROBOT("shoots at %.1f m, %d left", Far / 100.f, Him->Loaded - 1); InTheWay(One); } }
	else { AimFor = 0.f; Press(EKeys::S, Far < 120.f); if (Far < 170.f && Tap(EKeys::LeftMouseButton, 0.8f)) ROBOT("swings at %.1f m", Far / 100.f); }
	return true;
}

/** Would it see him there? Through is a closed door that is about to be opened. */
bool UGTAreaRobot::CanSee(const AGTEnemy* One, const FVector& At, const AActor* Through) const
{
	const FVector To = At - One->GetActorLocation();
	if (To.Size() > One->Tuning.SightRange * 0.8f) return false;
	if (FVector::DotProduct(One->GetActorForwardVector(), To.GetSafeNormal2D()) < FMath::Cos(FMath::DegreesToRadians(One->Tuning.SightHalfAngle + 12.f))) return false;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTAreaRobot), false, Him);
	Params.AddIgnoredActor(One);
	if (Through) Params.AddIgnoredActor(Through);
	return !GetWorld()->LineTraceTestByChannel(One->HeadAt(), At, ECC_Visibility, Params);
}

/** Says what the others do: who notices him, and what a hit did. */
void UGTAreaRobot::Watch()
{
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It)
	{
		float& Was1 = Healths.FindOrAdd(*It, It->Health);
		uint8& Mood = Moods.FindOrAdd(*It, uint8(It->Awareness));
		const FString Who = It->GetActorNameOrLabel();
		const float Far = FVector::Dist(It->GetActorLocation(), Him->GetActorLocation()) / 100.f;
		if (It->Health < Was1 - 0.5f) ROBOT("  %s has %.0f left", *Who, It->Health);
		if (Mood != uint8(It->Awareness)) ROBOT("  %s %s at %.1f m", *Who, It->Awareness == EGTAwareness::Hunting ? TEXT("hunts him") : It->Awareness == EGTAwareness::Suspicious ? TEXT("has heard or seen something") : It->Awareness == EGTAwareness::Dead ? TEXT("is dead") : TEXT("has calmed down"), Far);
		float& Still = Stood.FindOrAdd(*It);
		Still = It->Awareness == EGTAwareness::Hunting && Far > 2.5f && It->GetVelocity().Size2D() < 15.f ? Still + Step : 0.f;
		if (Still > 1.5f) { Still = -3.f; ROBOT("  %s hunts him but stands still at %.0f %.0f %.0f, he is at %.0f %.0f", *Who, It->GetActorLocation().X, It->GetActorLocation().Y, It->GetActorLocation().Z, Him->GetActorLocation().X, Him->GetActorLocation().Y); }
		Was1 = It->Health;
		Mood = uint8(It->Awareness);
	}
}

bool UGTAreaRobot::Sneak()
{
	const FVector Here = Him->GetActorLocation();
	AGTEnemy* One = nullptr;
	float Near = 900.f;
	bool bSeen = false;
	for (TActorIterator<AGTEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->CanSense() || It->Awareness == EGTAwareness::Hunting) continue;
		bSeen |= CanSee(*It, Here);
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTAreaRobot), false, Him);
		Params.AddIgnoredActor(*It);
		const float Far = FVector::Dist(It->GetActorLocation(), Here);
		if (Far > Near || Tried.FindRef(*It) > 30.f || GetWorld()->LineTraceSingleByChannel(Hit, Him->GetPawnViewLocation(), It->HeadAt(), ECC_Visibility, Params)) continue;
		Near = Far;
		One = *It;
	}
	if (!bSeen) Hidden = Here;
	if (!One) { Waiting = 0.f; return false; }
	float& Spent = Tried.FindOrAdd(One);
	if (Spent <= 0.f) ROBOT("sneaks up on %s from %.1f m", *One->GetActorNameOrLabel(), Near / 100.f);
	Spent += Step;
	if (Spent > 30.f) { ROBOT("leaves %s alone", *One->GetActorNameOrLabel()); return false; }
	Press(EKeys::S, false);
	if (One->CanBeTakenDown(Him))
	{
		for (const FKey& Key : { EKeys::W, EKeys::A, EKeys::D }) Press(Key, false);
		LookAt(One->GetMesh()->GetSocketLocation(TEXT("spine_04")), 14.f);
		Tap(EKeys::E, 0.7f);
		return true;
	}
	const FVector Ahead = One->GetActorForwardVector().GetSafeNormal2D(), To = (Here - One->GetActorLocation()).GetSafeNormal2D();
	const float Side = FVector::DotProduct(Ahead, To);
	if (bSeen && One->GetVelocity().Size2D() > 10.f)
	{
		// It comes his way: back to where nobody saw him, and still.
		if (FVector::Dist2D(Hidden, Here) > 40.f) WalkTo(Hidden, false); else Press(EKeys::W, false);
		return true;
	}
	// Round it, out of its reach, until he is behind it.
	FVector Goal = One->GetActorLocation() - Ahead * 95.f;
	if (Side > -0.35f)
	{
		const FVector Right = FVector::CrossProduct(FVector::UpVector, Ahead);
		const float Hand = FVector::DotProduct(Right, To) > 0.f ? 1.f : -1.f;
		Goal = One->GetActorLocation() + (Right * Hand * 0.9f - Ahead * 0.5f) * FMath::Clamp(Near, 170.f, 320.f);
	}
	WalkTo(Goal, false);
	return true;
}

void UGTAreaRobot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AGTGameMode* Game = GetWorld()->GetAuthGameMode<AGTGameMode>();
	if (!Him) Him = Cast<AGTCharacter>(GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr);
	if (!Him || !Game || bDone) return;
	Time += DeltaTime;
	Step = DeltaTime;
	if (Time < 1.5f) return;
	if (!bPlanned)
	{
		bool bWayOut = false;
		for (TActorIterator<AGTTrigger> It(GetWorld()); It; ++It) bWayOut |= It->bFinish;
		if (!bWayOut) { bDone = true; return; }
		Plan();
	}
	for (const TPair<FKey, float>& One : Tapped) if (Time - One.Value > 0.1f) Press(One.Key, false);

	const FVector Here = Him->GetActorLocation();
	if (Game->FinishedAt >= 0.f) { LetGo(); bDone = true; ROBOT("FINISHED THE AREA: %d shots, %d killed, %d deaths, health %.0f", Game->Fired, Game->Killed(), Game->Deaths, Him->Health); FPlatformMisc::RequestExit(false); return; }
	if (Time > 420.f) { LetGo(); bDone = true; ROBOT("GAVE UP at %.0f %.0f %.0f", Here.X, Here.Y, Here.Z); FPlatformMisc::RequestExit(false); return; }
	if (Game->Deaths != LastDeaths) { LastDeaths = Game->Deaths; ROBOT("DIED at %.0f %.0f", Here.X, Here.Y); bBack = true; bPlanned = false; Todo.Reset(); LetGo(); }
	if (Him->Health < LastHealth - 1.f) ROBOT("is hit, health %.0f", Him->Health);
	LastHealth = Him->Health;
	if (Game->Killed() != LastKilled) { LastKilled = Game->Killed(); ROBOT("has killed %d", LastKilled); }
	Watch();
	if (bBack && !Him->IsDead()) { bBack = false; ROBOT("is back with %d rounds, health %.0f", Him->Loaded + Him->Reserve, Him->Health); }
	if (Him->IsDead() || !bPlanned) { Tried.Reset(); LetGo(); return; }

	const bool bQuiet = CVarQuiet.GetValueOnGameThread() > 0;
	if (Fight()) { Was = Here; return; }
	if (Him->Loaded < 3 && Him->Reserve > 0 && !Him->IsReloading()) Tap(EKeys::R, 1.f);
	Press(EKeys::S, false);
	if (bQuiet && !Him->IsCrouched()) Tap(EKeys::C, 1.f);
	if (bQuiet && Him->IsBusy()) { for (const FKey& Key : { EKeys::W, EKeys::A, EKeys::D }) Press(Key, false); Was = Here; return; }
	if (bQuiet && Sneak()) { Was = Here; return; }

	while (Todo.Num() && !Todo[0].IsValid()) Todo.RemoveAt(0);
	if (Todo.IsEmpty()) { Was = Here; return; }
	AActor* Goal = Todo[0].Get();
	auto Next = [this, Goal](const TCHAR* Why) { ROBOT("%s %s", Why, *Goal->GetName()); Todo.RemoveAt(0); OnGoal = 0.f; Press(EKeys::E, false); };
	OnGoal += Step;
	const float Far = FVector::Dist2D(Goal->GetActorLocation(), Here);

	// A closed door within reach, on the way.
	for (TActorIterator<AGTDoor> It(GetWorld()); It; ++It)
	{
		const FVector To = (It->FocusPoint() - Here) * FVector(1, 1, 0);
		if (It->IsOpen() || It->IsBarredFor(Him) || (It->IsShutter() && *It != Goal) || To.Size() > 130.f || FVector::DotProduct(To.GetSafeNormal(), Him->GetActorForwardVector()) < 0.3f) continue;
		Press(EKeys::W, false);
		Press(EKeys::LeftShift, false);
		LookAt(It->FocusPoint(), 14.f);
		// Listens first: not while someone comes towards it on the other side.
		bool bWait = false;
		if (bQuiet && Waiting < 25.f) for (TActorIterator<AGTEnemy> Other(GetWorld()); Other; ++Other) bWait |= Other->CanSense() && CanSee(*Other, It->FocusPoint(), *It);
		if (bWait) { if (Listened != *It) { Listened = *It; ROBOT("listens at %s", *It->GetActorNameOrLabel()); } Waiting += Step; Was = Here; return; }
		Waiting = 0.f;
		if (It->IsShutter()) { if (Lifted != *It) { Lifted = *It; ROBOT("lifts the shutter"); } Press(EKeys::E, true); }
		else if (Tap(EKeys::E, 1.f)) ROBOT("opens %s", *It->GetName());
		Was = Here;
		return;
	}
	if (const AGTDoor* Door = Cast<AGTDoor>(Goal); Door && Door->IsOpen()) { Next(TEXT("is through")); return; }
	if (const AGTPickup* Thing = Cast<AGTPickup>(Goal))
	{
		if (Thing->IsHidden()) { Next(TEXT("has taken")); return; }
		if (!Thing->CanUse(Him) || OnGoal > 45.f) { Next(OnGoal > 45.f ? TEXT("cannot get to") : TEXT("does not need")); return; }
		if (Far < 115.f)
		{
			for (const FKey& Key : { EKeys::W, EKeys::A, EKeys::D, EKeys::LeftShift }) Press(Key, false);
			LookAt(Thing->FocusPoint(), 12.f);
			Tap(EKeys::E, 1.f);
			Was = Here;
			return;
		}
	}
	else if (Cast<AGTTrigger>(Goal) && !Cast<AGTTrigger>(Goal)->bFinish && Far < 70.f)
	{
		if (const int32 Rounds = CVarRounds.GetValueOnGameThread(); Rounds >= 0 && !bRobbed)
		{
			bRobbed = true;
			Him->Loaded = FMath::Min(Rounds, Him->MagazineSize);
			Him->Reserve = Rounds - Him->Loaded;
			Game->SaveCheckpoint();
			ROBOT("goes on with %d rounds", Rounds);
		}
		Next(TEXT("reached"));
		return;
	}
	else if (OnGoal > 90.f && !Cast<AGTTrigger>(Goal)) { Next(TEXT("cannot get to")); return; }
	WalkTo(Goal->GetActorLocation(), !bQuiet && Far > 400.f);
	Was = Here;
}
