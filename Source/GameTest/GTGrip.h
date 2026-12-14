#pragma once

#include "CoreMinimal.h"
#include "BoneContainer.h"
#include "BonePose.h"

/**
 * Closes his fingers until they touch: the right hand around the grip of the pistol, the left one around the right, or around a magazine.
 * The clips were recorded on other hands with another gun, so on his own the fingers stop short of it.
 */
struct FGTFingers
{
	void Cache(const FBoneContainer& Bones);
	/** How far each hand is closed, 0 to 1. Magazine: the left hand holds one, and not the right hand. */
	void Close(FCompactPose& Pose, FCompactPoseBoneIndex LeftHand, FCompactPoseBoneIndex RightHand, float Right, float Left, float Magazine) const;
	/** The pistol as seen from his right hand, and a magazine in his left one, placed where the pistol would be with it home. */
	static const FTransform& GunInHand();
	static const FTransform& MagazineInHand();

private:
	/** Left and right; index, middle, ring and little finger; three joints each. */
	FCompactPoseBoneIndex Joint[2][4][3] = {
		{ { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) } },
		{ { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) }, { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) } } };
	void CloseOne(FCompactPose& Pose, int32 Side, int32 Finger, float Much, TFunctionRef<float(const FVector&)> Away, bool bMayOpen = true) const;
};
