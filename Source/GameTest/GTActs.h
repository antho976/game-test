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
	bool Put(AGTCharacter* Who, AGTProp* Prop, const FVector* Where = nullptr);
	void Tick(AGTCharacter* Who, float DeltaTime);
	void Stop(AGTCharacter* Who, float BlendOut = 0.2f);
	/** The player pushes the stick: he leaves as soon as the hand has done its job. */
	void WantsToGo(AGTCharacter* Who);

	bool IsActive() const { return bActive; }
	bool IsPutting() const { return bActive && bPutting; }
	/** Onto a table he sets it straight down from where he carries it: how far along, 0 to 1. Below 0 when the clip leads the hand there. */
	float Straight() const { return bActive && bPutting && bTable ? FMath::SmoothStep(0.f, Contact, Time) : -1.f; }
	/** The middle of the closing right hand, in the space of its bone. */
	static const FVector Grip;
	/** 0 while the thing goes with the hand of the clip, 1 where he carries it. */
	float Carried() const;
	/** How much the hand is corrected to meet the thing exactly: up to 1 at the touch, and gone soon after. */
	float HandAlpha() const;
	bool HasTouched() const { return bTouched; }
	/** Taking from a high shelf: where the thing is on its way out, level over the edge, before it comes down to where he carries it. */
	bool FromShelf(FVector& Out) const;
	/** How far from the middle of a thing the hand holds it. A mug fits in the hand; a plate is held by the edge. */
	static float EdgeOf(const FVector& Extent) { return FMath::Clamp(float(FMath::Min(Extent.X, Extent.Y)) - 4.f, 0.f, 22.f); }
	/** Where the hand takes it: in the middle, or by the near edge of a wide thing. */
	FVector HandPlace() const { return At - Facing() * Edge; }
	/** From the hand to the middle of the thing. */
	FVector InHand() const { return Facing() * Edge; }

private:
	void Begin(AGTCharacter* Who, const FVector& Where, const FVector& Extent, bool bPut);
	FVector Facing() const { return FRotator(0, Yaw, 0).Vector(); }
	struct FClip { const TCHAR* Name; float Below; float Contact; float Length; float Ahead; float Side; float High; };
	static const FClip& ClipFor(float Height, bool bPut);

	TWeakObjectPtr<AGTInteractable> Item;
	FVector At = FVector::ZeroVector, Stand = FVector::ZeroVector, From = FVector::ZeroVector;
	float Edge = 0.f, Yaw = 0.f, Time = 0.f, Contact = 0.f, Length = 0.f;
	bool bHigh = false, bTable = false, bActive = false, bPutting = false, bTouched = false;
};
