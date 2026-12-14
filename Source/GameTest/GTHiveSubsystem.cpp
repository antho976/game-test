#include "GTHiveSubsystem.h"
#include "GTEnemy.h"
#include "Engine/World.h"
#include "TimerManager.h"

void UGTHiveSubsystem::ReportNoise(FVector Location, float Radius, bool bHole)
{
	// Copied: hearing something can change the list.
	for (AGTEnemy* Enemy : TArray<TObjectPtr<AGTEnemy>>(Enemies))
	{
		if (!IsValid(Enemy) || !Enemy->CanSense() || (bHole && Enemy->Awareness == EGTAwareness::Hunting)) continue;
		float Reach = Radius * Enemy->Tuning.Hearing;
		const float Distance = FVector::Dist(Location, Enemy->GetActorLocation());
		if (Distance > Reach) continue;

		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTNoise), false, Enemy);
		const bool bWall = GetWorld()->LineTraceTestByChannel(Location + FVector(0, 0, 40), Enemy->GetPawnViewLocation(), ECC_Visibility, Params);
		if (bWall) Reach *= 0.6f;
		if (Distance <= Reach) Enemy->HearNoise(Location, 1.f - Distance / Reach);
	}
}

void UGTHiveSubsystem::StartAlert(AGTEnemy* Source, const FVector& PlayerLocation)
{
	FTimerHandle& Handle = Pending.AddDefaulted_GetRef();
	GetWorld()->GetTimerManager().SetTimer(Handle,
		FTimerDelegate::CreateUObject(this, &UGTHiveSubsystem::SpreadAlert, TWeakObjectPtr<AGTEnemy>(Source), PlayerLocation),
		FMath::Max(Source->Tuning.AlertDelay, 0.05f), false);
}

void UGTHiveSubsystem::SpreadAlert(TWeakObjectPtr<AGTEnemy> Source, FVector PlayerLocation)
{
	// Killed or grabbed before the delay ran out: the others never learn.
	if (!Source.IsValid() || !Source->CanSense() || Source->Awareness != EGTAwareness::Hunting) return;

	for (AGTEnemy* Enemy : TArray<TObjectPtr<AGTEnemy>>(Enemies))
	{
		if (!IsValid(Enemy) || Enemy == Source.Get() || !Enemy->CanSense() || Enemy->Awareness == EGTAwareness::Hunting) continue;
		if (FVector::Dist(Enemy->GetActorLocation(), Source->GetActorLocation()) <= Source->Tuning.AlertRadius)
		{
			Enemy->BeginHunt(PlayerLocation, true);
		}
	}
}

void UGTHiveSubsystem::ClearAlerts()
{
	for (FTimerHandle& Handle : Pending) GetWorld()->GetTimerManager().ClearTimer(Handle);
	Pending.Reset();
	NextStrike = 0.f;
}

bool UGTHiveSubsystem::MayStrike()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < NextStrike) return false;
	// One at a time: the next waits until the arms of the last have come down.
	for (const AGTEnemy* Enemy : Enemies) if (IsValid(Enemy) && Enemy->IsStriking()) return false;
	NextStrike = Now + Breather;
	return true;
}

void UGTHiveSubsystem::SetBreather(int32 TimesDied) { Breather = TimesDied < 2 ? 0.85f : FMath::Min(1.7f + 0.4f * (TimesDied - 2), 2.5f); }
