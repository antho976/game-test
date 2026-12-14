#include "GTClothes.h"
#include "Engine/SkeletalMesh.h"

UGTClothes::UGTClothes()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void UGTClothes::Wear(const TCHAR* Who)
{
	SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/Characters/Clothes/%s/SKM_%s_Clothes.SKM_%s_Clothes"), Who, Who, Who)));
	if (FCString::Strcmp(Who, TEXT("Elias")) != 0) Knee = FVector2f(6.f, 92.f);
}

void UGTClothes::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	const USkeletalMeshComponent* Body = Cast<USkeletalMeshComponent>(GetAttachParent());
	if (Body && Body->GetSkeletalMeshAsset())
	{
		static const FName Joints[4][3] = {
			{ TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l") }, { TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r") },
			{ TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l") }, { TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r") } };
		static const FName Shapes[4] = { TEXT("ArmL"), TEXT("ArmR"), TEXT("LegL"), TEXT("LegR") };
		FVector4f Now;
		for (int32 i = 0; i < 4; ++i)
		{
			const FVector A = Body->GetSocketLocation(Joints[i][0]), B = Body->GetSocketLocation(Joints[i][1]), C = Body->GetSocketLocation(Joints[i][2]);
			const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float((B - A).GetSafeNormal() | (C - B).GetSafeNormal()), -1.f, 1.f)));
			Now[i] = i < 2 ? FMath::GetMappedRangeValueClamped(FVector2f(34.f, 95.f), FVector2f(0.f, 1.f), Angle) : FMath::GetMappedRangeValueClamped(Knee, FVector2f(0.f, 1.f), Angle);
		}
		// Cloth takes a moment to settle into new folds. The first time it is simply right.
		const float Catch = Bend.X < 0.f ? 1.f : 1.f - FMath::Exp(-DeltaTime * 14.f);
		Now = Bend + (Now - Bend) * Catch;
		if (!Now.Equals(Bend, 0.002f))
		{
			Bend = Now;
			for (int32 i = 0; i < 4; ++i) SetMorphTarget(Shapes[i], Bend[i]);
			SetCustomPrimitiveDataVector4(0, FVector4(Bend));
		}
	}
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
}
