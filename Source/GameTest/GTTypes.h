#pragma once

#include "CoreMinimal.h"
#include "GTTypes.generated.h"

/** Bullets and melee. World geometry and enemy meshes block it; enemy capsules don't, so hits know which bone they struck. */
#define GT_TRACE_WEAPON ECC_GameTraceChannel1

UENUM(BlueprintType)
enum class EGTEnemyType : uint8
{
	Listener, // stands still, near blind, reacts to sound
	Mimic,    // talks like the person it wears and walks up to him
	Crowd,    // turns together when one notices
	Pursuer   // cannot be killed
};

UENUM(BlueprintType)
enum class EGTAwareness : uint8 { Unaware, Suspicious, Hunting, Dead };

/** What a chip hijack takes away while it lasts. */
UENUM(BlueprintType, meta = (Bitflags, UseEnumValuesAsMaskValuesInEditor = "true"))
enum class EGTHijack : uint8
{
	None = 0 UMETA(Hidden),
	Aim = 1,
	Hearing = 2,
	Display = 4,
	Limb = 8
};
ENUM_CLASS_FLAGS(EGTHijack)
