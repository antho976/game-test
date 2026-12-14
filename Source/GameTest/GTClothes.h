#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "GTClothes.generated.h"

/** An outfit whose folds follow the body: cloth bunches inside an elbow or behind a knee as it bends, and hangs when it is straight.
 *  Both states were simulated (Tools/Clothes); this only says how far each limb is between them. */
UCLASS()
class UGTClothes : public USkeletalMeshComponent
{
	GENERATED_BODY()
public:
	UGTClothes();
	/** Puts on the outfit of Elias, Mara or Lily. */
	void Wear(const TCHAR* Who);
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** How bent each limb is: left arm, right arm, left leg, right leg. */
	FVector4f Bend = FVector4f(-1.f, -1.f, -1.f, -1.f);
	/** Degrees at the knee when standing and when sitting. */
	FVector2f Knee = FVector2f(20.f, 74.f);
};
