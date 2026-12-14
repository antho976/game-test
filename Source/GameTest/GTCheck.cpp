// Things about the player that broke once and must not break again, tried in the running game. Run with Tools/check.sh.
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GTCharacter.h"
#include "GTHome.h"
#include "GTWorld.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	struct FCheck
	{
		TWeakObjectPtr<UWorld> World;
		TArray<TPair<float, TFunction<void()>>> Steps;
		int32 Next = 0, Failed = 0;
		float Wait = 2.f;

		AGTCharacter* Him() const { return Cast<AGTCharacter>(UGameplayStatics::GetPlayerPawn(World.Get(), 0)); }
		void Key(const FKey& Which, bool bDown) const { if (APlayerController* PC = World->GetFirstPlayerController()) PC->InputKey(FInputKeyEventArgs::CreateSimulated(Which, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f)); }
		void Say(const TCHAR* What, bool bGood, const FString& Seen)
		{
			Failed += bGood ? 0 : 1;
			UE_LOG(LogTemp, Display, TEXT("CHECK %s: %s (%s)"), bGood ? TEXT("ok  ") : TEXT("FAIL"), What, *Seen);
		}
		/** After this many seconds, do that. */
		void Then(float Seconds, TFunction<void()> Do) { Steps.Emplace(Seconds, MoveTemp(Do)); }
		void Tap(const FKey& Which) { Then(0.1f, [this, Which] { Key(Which, true); }); Then(0.1f, [this, Which] { Key(Which, false); }); }
	};

	float Feet(const AGTCharacter* Him) { return float(Him->GetActorLocation().Z) - Him->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); }

	void Plan(FCheck& C)
	{
		struct FSeen { float Floor = 0.f; FVector At; FGTPlayerSnapshot Shot; TWeakObjectPtr<AGTPickup> Thing; TWeakObjectPtr<AGTProp> Plate; TWeakObjectPtr<AActor> Wall; float Face = 0.f; };
		TSharedRef<FSeen> S = MakeShared<FSeen>();
		FCheck* K = &C;
		auto ToThing = [K, S]
		{
			for (TActorIterator<AGTPickup> It(K->World.Get()); It && !S->Thing.IsValid(); ++It) if (!It->IsHidden()) S->Thing = *It;
			const AGTPickup* Thing = S->Thing.Get();
			if (!Thing) return;
			K->Him()->SetActorLocation(FVector(Thing->GetActorLocation().X - 90.f, Thing->GetActorLocation().Y, S->Floor + 94.f), false, nullptr, ETeleportType::TeleportPhysics);
		};

		// A checkpoint reached while crouching.
		C.Then(0.f, [K, S] { S->Floor = Feet(K->Him()); });
		C.Tap(EKeys::C);
		C.Then(0.5f, [K, S] { K->Say(TEXT("C makes him crouch"), K->Him()->IsCrouched(), TEXT("")); S->Shot = K->Him()->TakeSnapshot(); });
		C.Tap(EKeys::C);
		C.Then(0.5f, [K, S] { K->Him()->RestoreSnapshot(S->Shot); const float Off = Feet(K->Him()) - S->Floor; K->Say(TEXT("back from a checkpoint taken crouching, his feet are on the floor"), FMath::Abs(Off) < 4.f, FString::Printf(TEXT("%.1f cm off"), Off)); });

		// A scene starts while he crouches, or while he is taking something.
		C.Tap(EKeys::C);
		C.Then(0.5f, [K] { K->Him()->Direct(true); });
		C.Then(0.3f, [K, S] { const float Off = Feet(K->Him()) - S->Floor; K->Say(TEXT("a scene finds him standing, on the floor"), !K->Him()->IsCrouched() && FMath::Abs(Off) < 4.f, FString::Printf(TEXT("%s, %.1f cm off"), K->Him()->IsCrouched() ? TEXT("crouched") : TEXT("standing"), Off)); K->Him()->Direct(false); if (K->Him()->IsCrouched()) K->Him()->UnCrouch(); });
		C.Then(0.5f, ToThing);
		C.Then(0.3f, [K, S]
		{
			const bool bTaking = S->Thing.IsValid() && K->Him()->TakeNow(S->Thing.Get());
			K->Say(TEXT("he starts to take something"), bTaking, GetNameSafe(S->Thing.Get()));
		});
		C.Then(0.15f, [K, S] { S->At = K->Him()->GetActorLocation() + FVector(-60.f, 0, 0); K->Him()->Direct(true); K->Him()->SetActorLocation(S->At, false, nullptr, ETeleportType::TeleportPhysics); });
		C.Then(0.6f, [K, S] { const float Off = FVector::Dist2D(K->Him()->GetActorLocation(), S->At); K->Say(TEXT("a scene that starts meanwhile can put him where it wants"), Off < 5.f, FString::Printf(TEXT("%.0f cm away"), Off)); K->Him()->Direct(false); });

		// The chip's sweep.
		C.Then(0.5f, [K] { K->Him()->Strain = 0.f; K->Him()->bInStory = true; });
		C.Tap(EKeys::X);
		C.Then(0.2f, [K] { K->Say(TEXT("no sweep in the opening"), K->Him()->Strain < 1.f, FString::Printf(TEXT("strain %.0f"), K->Him()->Strain)); K->Him()->bInStory = false; });
		C.Then(1.3f, [] {});
		C.Tap(EKeys::X);
		C.Then(0.2f, [K] { K->Say(TEXT("a sweep everywhere else"), K->Him()->Strain > 1.f, FString::Printf(TEXT("strain %.0f"), K->Him()->Strain)); });

		// The key that closes the pause screen.
		C.Then(0.2f, [K, S, ToThing] { ToThing(); if (const AGTPickup* Thing = S->Thing.Get()) if (AController* P = K->Him()->GetController()) P->SetControlRotation((Thing->GetActorLocation() - K->Him()->GetActorLocation()).Rotation()); });
		C.Then(0.5f, [K, S] { K->Say(TEXT("something to take in front of him"), K->Him()->GetLookedAt() != nullptr, GetNameSafe(K->Him()->GetLookedAt())); });
		C.Tap(EKeys::Escape);
		C.Then(0.2f, [K] { K->Say(TEXT("Escape stops the game"), UGameplayStatics::IsGamePaused(K->World.Get()), TEXT("")); K->Key(EKeys::E, true); });
		C.Then(0.4f, [K] { K->Say(TEXT("E goes on with the game and takes nothing"), !UGameplayStatics::IsGamePaused(K->World.Get()) && !K->Him()->IsActing(), K->Him()->IsActing() ? TEXT("he is taking it") : TEXT("hands still")); K->Key(EKeys::E, false); });
		C.Then(1.8f, [K] { K->Key(EKeys::E, true); });
		C.Then(0.2f, [K] { K->Say(TEXT("pressed again, E takes it"), K->Him()->IsActing() || !K->Him()->GetLookedAt(), TEXT("")); K->Key(EKeys::E, false); });

		// A plate in his hand, which has no collision there, when he stands right against a thin wall.
		C.Then(1.5f, [K, S]
		{
			K->Him()->RestoreSnapshot(S->Shot);
			K->Him()->SetActorRotation(FRotator::ZeroRotator);
			if (AController* P = K->Him()->GetController()) P->SetControlRotation(FRotator::ZeroRotator);
			const FVector At = K->Him()->GetActorLocation();
			S->Face = At.X + 38.f;
			AStaticMeshActor* Wall = K->World->SpawnActor<AStaticMeshActor>(FVector(S->Face + 5.f, At.Y, At.Z), FRotator::ZeroRotator);
			Wall->SetMobility(EComponentMobility::Movable);
			Wall->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Wall->SetActorScale3D(FVector(0.1f, 4.f, 4.f));
			S->Wall = Wall;
			const FTransform Behind(FVector(At.X - 70.f, At.Y, S->Floor + 4.f));
			AGTProp* Plate = K->World->SpawnActorDeferred<AGTProp>(AGTProp::StaticClass(), Behind);
			Plate->Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Home/Meshes/SM_Plate.SM_Plate")));
			UGameplayStatics::FinishSpawningActor(Plate, Behind);
			S->Plate = Plate;
		});
		auto Where = [S] { return S->Plate.IsValid() ? float(S->Plate->Mesh->Bounds.Origin.X) - S->Face : 999.f; };
		// As it is, and as wide as a thing for one hand may be.
		for (const float Big : { 1.f, 1.6f }) for (const bool bThrow : { false, true })
		{
			C.Then(0.1f, [K, S, Big]
			{
				K->Him()->RestoreSnapshot(S->Shot);
				K->Him()->SetActorRotation(FRotator::ZeroRotator);
				if (AController* P = K->Him()->GetController()) P->SetControlRotation(FRotator::ZeroRotator);
				if (!S->Plate.IsValid()) return;
				S->Plate->SetActorLocation(FVector(S->Face - 110.f, K->Him()->GetActorLocation().Y, S->Floor + 4.f), false, nullptr, ETeleportType::ResetPhysics);
				S->Plate->SetActorScale3D(FVector(Big, Big, 1.f));
			});
			C.Then(0.5f, [K, S] { if (S->Plate.IsValid()) K->Him()->PickUp(S->Plate.Get()); });
			C.Then(1.f, [K, S, Where, bThrow] { K->Say(TEXT("he holds a plate at the wall"), K->Him()->GetHeld() == S->Plate.Get() && S->Plate.IsValid(), FString::Printf(TEXT("its middle %.0f cm past the face of the wall"), Where())); K->Him()->DropHeld(bThrow); });
			C.Then(0.8f, [K, Where, bThrow] { K->Say(bThrow ? TEXT("thrown at the wall it stays on his side") : TEXT("dropped at the wall it lands between him and the wall"), Where() < 0.f && (bThrow || Where() > -35.f), FString::Printf(TEXT("%.0f cm past the face"), Where())); });
		}
		// Back to a checkpoint with it in his hand. The things go back first, then he does.
		C.Then(0.1f, [K, S] { if (S->Wall.IsValid()) S->Wall->Destroy(); if (S->Plate.IsValid()) { S->Plate->SetActorLocation(FVector(S->Face - 110.f, K->Him()->GetActorLocation().Y, S->Floor + 4.f), false, nullptr, ETeleportType::ResetPhysics); } });
		C.Then(1.f, [K, S] { if (!S->Plate.IsValid()) return; S->Plate->SaveCheckpoint(); S->At = S->Plate->Mesh->Bounds.Origin; K->Him()->PickUp(S->Plate.Get()); });
		C.Then(0.8f, [K, S] { if (!S->Plate.IsValid()) return; K->Him()->SetActorLocation(K->Him()->GetActorLocation() + FVector(0, 150.f, 0)); S->Plate->RestoreCheckpoint(); K->Him()->RestoreSnapshot(S->Shot); });
		C.Then(1.f, [K, S] { const float Off = S->Plate.IsValid() ? FVector::Dist(S->Plate->Mesh->Bounds.Origin, S->At) : 999.f; K->Say(TEXT("back from a checkpoint the plate is in its place, and can be taken"), Off < 8.f && !K->Him()->GetHeld() && S->Plate->CanUse(K->Him()), FString::Printf(TEXT("%.0f cm off"), Off)); });
	}
}

static FAutoConsoleCommandWithWorld CmdCheck(TEXT("gt.Check"), TEXT("Tries what broke before in the running game and writes CHECK lines to the log. Use Tools/check.sh."), FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
{
	TSharedRef<FCheck> C = MakeShared<FCheck>();
	C->World = World;
	Plan(*C);
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([C](float DeltaTime)
	{
		if (!C->World.IsValid() || !C->Him()) return C->World.IsValid();
		if ((C->Wait -= DeltaTime) > 0.f) return true;
		if (C->Next > 0) C->Steps[C->Next - 1].Value();
		if (C->Next < C->Steps.Num()) { C->Wait = C->Steps[C->Next++].Key; return true; }
		UE_LOG(LogTemp, Display, TEXT("CHECK DONE, %d failed"), C->Failed);
		FPlatformMisc::RequestExit(false);
		return false;
	}));
}));
#endif
