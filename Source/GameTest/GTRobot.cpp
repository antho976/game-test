#include "GTRobot.h"

#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GTCharacter.h"
#include "GTScene.h"
#include "GTWorld.h"
#include "GTHome.h"
#include "HAL/PlatformMisc.h"
#include "InputKeyEventArgs.h"

static TAutoConsoleVariable<int32> CVarRobot(TEXT("gt.Robot"), 0, TEXT("1: the opening is played by itself with real key presses, to check that it can be finished."));

#define ROBOT(Format, ...) UE_LOG(LogTemp, Display, TEXT("ROBOT %5.1f ") TEXT(Format), InBeat, ##__VA_ARGS__)

namespace { FVector InHome(float X, float Y, float Z) { return FVector(X * 100.f, -Y * 100.f, Z * 100.f); } }

bool UGTRobot::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && CVarRobot.GetValueOnGameThread() > 0 && Super::ShouldCreateSubsystem(Outer);
}

void UGTRobot::Press(const FKey& Key, bool bDown)
{
	if (Down.Contains(Key) == bDown) return;
	if (bDown) Down.Add(Key); else Down.Remove(Key);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
}

void UGTRobot::LookAt(const FVector& At)
{
	// With the dot in the middle of the picture, as a person would.
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager) if (AController* C = Him->GetController()) C->SetControlRotation((At - PC->PlayerCameraManager->GetCameraLocation()).Rotation());
}

void UGTRobot::Use(const TCHAR* Why)
{
	if (SinceUse < 1.f) return;
	SinceUse = 0.f;
	ROBOT("uses: %s", Why);
	Press(EKeys::E, true);
}

bool UGTRobot::WalkTo(const FVector& To, float Near, bool bRun)
{
	const FVector Way = (To - Him->GetActorLocation()) * FVector(1, 1, 0);
	if (Way.Size() < Near) { Press(EKeys::W, false); Press(EKeys::LeftShift, false); Press(EKeys::A, false); Press(EKeys::D, false); return true; }
	if (AController* C = Him->GetController()) C->SetControlRotation(FRotator(-5.f, Way.Rotation().Yaw, 0));
	Press(EKeys::W, true);
	Press(EKeys::LeftShift, bRun);
	// Against something: a step to the side, the other side the next time.
	if (FVector::Dist2D(Him->GetActorLocation(), Was) < 20.f * Step) Stuck += Step; else Stuck = 0.f;
	if (Stuck > 0.6f && Aside <= 0.f) { Aside = 0.8f; Stuck = 0.f; bLeft = !bLeft; const FVector At = Him->GetActorLocation();
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTRobot), false, Him);
		const UCapsuleComponent* Body = Him->GetCapsuleComponent();
		GetWorld()->SweepSingleByProfile(Hit, At, At + Way.GetSafeNormal() * 30.f, FQuat::Identity, Body->GetCollisionProfileName(), Body->GetCollisionShape(), Params);
		const UStaticMeshComponent* What = Cast<UStaticMeshComponent>(Hit.GetComponent());
		ROBOT("stuck at %.0f %.0f against %s %s, hit at height %.0f", At.X, At.Y, *GetNameSafe(Hit.GetActor()), What ? *GetNameSafe(What->GetStaticMesh()) : TEXT(""), Hit.ImpactPoint.Z); }
	Aside -= Step;
	Press(EKeys::A, Aside > 0.f && bLeft);
	Press(EKeys::D, Aside > 0.f && !bLeft);
	return false;
}

AGTProp* UGTRobot::Nearest(TFunctionRef<bool(const AGTProp*)> Wanted) const
{
	AGTProp* Best = nullptr;
	const FVector Here = Him->GetActorLocation();
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
		if (!It->IsHidden() && !It->IsBroken() && !GaveUp.Contains(*It) && FVector::Dist(It->Mesh->Bounds.Origin, Here) < 1500.f && Wanted(*It) && (!Best || FVector::DistSquared(It->Mesh->Bounds.Origin, Here) < FVector::DistSquared(Best->Mesh->Bounds.Origin, Here))) Best = *It;
	return Best;
}

void UGTRobot::PlayTable()
{
	// Where he stands at the table, and where on it he looks.
	static const FVector Spots[][2] = {
		{ InHome(1.38f, 2.22f, 0), InHome(2.02f, 2.36f, 0.76f) }, { InHome(2.62f, 1.40f, 0), InHome(2.62f, 2.05f, 0.76f) }, { InHome(2.10f, 1.40f, 0), InHome(2.15f, 2.02f, 0.76f) },
		{ InHome(1.38f, 2.60f, 0), InHome(1.95f, 2.65f, 0.76f) }, { InHome(3.05f, 1.45f, 0), InHome(3.00f, 2.05f, 0.76f) } };
	if (const AGTProp* Held = Him->GetHeld())
	{
		// The first place where nothing stands yet.
		int32 Free = 0;
		for (; Free < int32(UE_ARRAY_COUNT(Spots)) - 1; ++Free)
		{
			bool bTaken = false;
			for (TActorIterator<AGTProp> It(GetWorld()); It && !bTaken; ++It) bTaken = *It != Held && !It->IsHidden() && Scene->OnTable(It->Mesh->Bounds.Origin) && FVector::Dist2D(It->Mesh->Bounds.Origin, Spots[Free][1]) < 24.f && (It->Label == TEXT("PLATE") || It->Label == TEXT("GLASS"));
			if (!bTaken) break;
		}
		const auto& Spot = Spots[Free];
		if (WalkTo(Spot[0], 22.f)) { LookAt(Spot[1]); if (OnGoal += Step; OnGoal > 0.5f) { OnGoal = 0.f; Use(*FString::Printf(TEXT("puts %s at spot %d"), *Held->Label, Free)); } }
		return;
	}
	if (Him->GetHeld() == nullptr && SinceUse > 3.f) Tries = 0;
	const bool bGlass = Scene->Plates >= Scene->NeedPlates;
	if (bGlass && Scene->Glasses >= Scene->NeedGlasses) { WalkTo(InHome(3.6f, 1.6f, 0), 40.f); return; }
	AGTProp* Next = Nearest([this, bGlass](const AGTProp* P) { return P->Label == (bGlass ? TEXT("GLASS") : TEXT("PLATE")) && !Scene->OnTable(P->Mesh->Bounds.Origin); });
	if (!Next)
	{
		if (SinceUse < 10.f) return;
		SinceUse = 0.f;
		ROBOT("finds no %s, counted %d and %d", bGlass ? TEXT("glass") : TEXT("plate"), Scene->Plates, Scene->Glasses);
		for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == TEXT("PLATE") || It->Label == TEXT("BOWL") || It->Label == TEXT("GLASS")) ROBOT("  %s at %s, hidden %d, broken %d, on the table %d", *It->Label, *It->Mesh->Bounds.Origin.ToCompactString(), It->IsHidden(), It->IsBroken(), Scene->OnTable(It->Mesh->Bounds.Origin));
		return;
	}
	const FVector At = Next->Mesh->Bounds.Origin;
	if (Goal != Next) { Goal = Next; Tries = 0; OnGoal = 0.f; }
	if (WalkTo(At, 88.f)) { LookAt(At); if (OnGoal += Step; OnGoal > 0.4f && SinceUse > 2.f) { Use(*FString::Printf(TEXT("takes %s"), *Next->Label)); if (++Tries > 3) { GaveUp.Add(Next); ROBOT("gives up on one %s", *Next->Label); } } }
}

void UGTRobot::PlayPack()
{
	if (Scene->bHasMap) return;
	if (const AGTProp* Held = Him->GetHeld())
	{
		if (WalkTo(FGTPlaces::At(EGTPlace::After, 3.5f, 5.15f, 0), 110.f)) Use(*FString::Printf(TEXT("packs %s"), *Held->Label));
		return;
	}
	if (Scene->Packed >= 5)
	{
		// Between the pillar and the long table.
		static const FVector2f Way[] = { { 3.8f, 4.2f }, { 5.9f, 4.2f } };
		if (Point < 2) { if (WalkTo(FGTPlaces::At(EGTPlace::After, Way[Point].X, Way[Point].Y, 0), 35.f)) ++Point; return; }
		const AActor* Map = Scene->Named(TEXT("MapSpot"), EGTPlace::After);
		if (Map && WalkTo(Map->GetActorLocation(), 95.f)) { LookAt(Map->GetActorLocation()); if (OnGoal += Step; OnGoal > 0.4f) Use(TEXT("takes the map")); }
		return;
	}
	AGTProp* Next = Nearest([](const AGTProp* P) { return P->Mass < 3.f && !P->bReadable; });
	if (!Next) { if (SinceUse > 5.f) { SinceUse = 0.f; ROBOT("finds nothing to pack"); } return; }
	const FVector At = Next->Mesh->Bounds.Origin;
	if (Goal != Next) { Goal = Next; Tries = 0; OnGoal = 0.f; Stuck = 0.f; }
	OnGoal += Step;
	if (OnGoal > 14.f) { GaveUp.Add(Next); ROBOT("cannot get to %s", *Next->Label); return; }
	if (WalkTo(At, 92.f)) { LookAt(At); if (SinceUse > 2.f) { Use(*FString::Printf(TEXT("takes %s"), *Next->Label)); if (++Tries > 3) { GaveUp.Add(Next); ROBOT("gives up on one %s", *Next->Label); } } }
}

void UGTRobot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Scene) Scene = AGTScene::Get(GetWorld());
	if (!Him) Him = Cast<AGTCharacter>(GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr);
	if (!Scene || !Him || bDone) return;
	Step = DeltaTime;
	if (Scene->Beat != Beat)
	{
		ROBOT("%s is over", *UEnum::GetValueAsString(Beat));
		for (const FKey& Key : Down.Array()) Press(Key, false);
		Beat = Scene->Beat;
		InBeat = OnGoal = Stuck = Aside = 0.f;
		Point = Tries = 0;
		if (Beat == EGTBeat::End) { bDone = true; ROBOT("FINISHED THE OPENING"); FPlatformMisc::RequestExit(false); return; }
	}
	InBeat += Step;
	SinceUse += Step;
	if (InBeat > 150.f) { bDone = true; const FVector At = Him->GetActorLocation(); ROBOT("GAVE UP in %s at %.0f %.0f %.0f", *UEnum::GetValueAsString(Beat), At.X, At.Y, At.Z); FPlatformMisc::RequestExit(false); return; }
	// Let go of a short press, but hold on where it has to be held.
	const bool bHolds = Beat == EGTBeat::Gate || Beat == EGTBeat::Nine;
	if (!bHolds && SinceUse > 0.12f) Press(EKeys::E, false);
	if (Beat == EGTBeat::Nine) { const bool bAsk = Scene->Asked > 0.f && Scene->Time > Scene->Asked + 1.f && Scene->DroppedAt < 0.f; if (bAsk != Down.Contains(EKeys::E)) ROBOT("%s", bAsk ? TEXT("holds the key") : TEXT("lets go of the key")); Press(EKeys::E, bAsk); }
	else if (Him->IsDirected()) { for (const FKey& Key : Down.Array()) Press(Key, false); }
	else if (Beat == EGTBeat::Trench)
	{
		static const FVector2f Way[] = { { 10.f, 0.f }, { 13.2f, 1.6f }, { 22.f, 1.6f }, { 25.2f, 0.f }, { 41.f, 0.f } };
		if (Point < int32(UE_ARRAY_COUNT(Way)) && WalkTo(FGTPlaces::At(EGTPlace::War, Way[Point].X, Way[Point].Y, 0), 60.f, true)) ++Point;
	}
	else if (Beat == EGTBeat::Gate)
	{
		const AActor* Spot = Scene->Named(TEXT("LeverSpot"), EGTPlace::War);
		if (Spot && Scene->PulledAt < 0.f && WalkTo(Spot->GetActorLocation(), 85.f)) { LookAt(Spot->GetActorLocation()); if (OnGoal += Step; OnGoal > 0.4f) { if (!Down.Contains(EKeys::E)) ROBOT("holds the lever"); Press(EKeys::E, true); } }
	}
	else if (Beat == EGTBeat::Table) PlayTable();
	else if (Beat == EGTBeat::Pack) PlayPack();
	else if (Beat == EGTBeat::Street)
	{
		static const FVector2f Way[] = { { 25.f, 4.5f }, { 40.f, 6.f }, { 60.f, 3.5f } };
		if (Point < int32(UE_ARRAY_COUNT(Way)) && WalkTo(FGTPlaces::At(EGTPlace::After, Way[Point].X, Way[Point].Y, 0), 80.f)) ++Point;
	}
	Was = Him->GetActorLocation();
}
