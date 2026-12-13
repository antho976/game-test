#pragma once

#include "CoreMinimal.h"

class ACharacter;

/** Going over, or onto, something waist high. Shared by the player and whoever is chasing. */
struct FGTVault
{
	/** Looks for something to climb in this direction and starts if there is. */
	bool TryStart(ACharacter* Body, const FVector& Toward, float Reach);
	void Tick(ACharacter* Body, float DeltaTime);
	/** Safe to call at any time. */
	void Stop(ACharacter* Body);
	bool IsActive() const { return bActive; }

private:
	bool bActive = false;
	bool bOver = false;
	/** Position in the animation, in seconds. */
	float Time = 0.f;
	// Where the feet are: at the start, on top, and after.
	FVector From, Top, To;
};
