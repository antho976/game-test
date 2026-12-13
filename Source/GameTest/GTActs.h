#pragma once

#include "CoreMinimal.h"

class AGTCharacter;
class AGTInteractable;
class AGTProp;

/**
 * Taking a thing and setting it down with the whole body: down on one knee for the floor, bent for a low table,
 * a lean for a worktop, up on his toes for a high shelf. His feet shift to where his hand can reach, the hand meets
 * the thing on the frame the clip says, and once he has it the player can walk off without waiting for the rest.
 */
struct FGTAct
{
	/** Starts taking Item. False when there is no room to do it properly, and the caller just grabs it. */
	bool Take(AGTCharacter* Who, AGTInteractable* Item);
	/** Starts setting Prop down where he is looking. False when nothing there can hold it. */
	bool Put(AGTCharacter* Who, AGTProp* Prop);
	void Tick(AGTCharacter* Who, float DeltaTime);
	void Stop(AGTCharacter* Who, float BlendOut = 0.2f);
	/** The player pushes the stick: he leaves as soon as the hand has done its job. */
	void WantsToGo(AGTCharacter* Who);

	bool IsActive() const { return bActive; }
	bool IsPutting() const { return bActive && bPutting; }
	/** 0 is where the thing lies, 1 is where he carries it. */
	float Carried() const;
	/** How far the hand has got to the thing, 0 to 1. Only meant before he has it. */
	float HandAlpha() const;
	bool HasTouched() const { return bTouched; }
	FVector Place() const { return At; }

private:
	void Begin(AGTCharacter* Who, const FVector& Where, bool bPut);
	struct FClip { const TCHAR* Name; float Below; float Contact; float Length; float Distance; };
	static const FClip& ClipFor(float Height, bool bPut);

	TWeakObjectPtr<AGTInteractable> Item;
	FVector At = FVector::ZeroVector, Stand = FVector::ZeroVector, From = FVector::ZeroVector;
	float Yaw = 0.f, Time = 0.f, Contact = 0.f, Length = 0.f;
	bool bActive = false, bPutting = false, bTouched = false;
};
