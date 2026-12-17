#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GTImpact.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** What something is made of, as far as a bullet or a boot cares. */
enum class EGTStuff : uint8 { Stone, Metal, Wood, Earth, Glass, Cloth, Water, Body };

/** Everything that flies, smokes and stays behind where a round goes in. */
struct FGTImpact
{
	static EGTStuff StuffOf(const struct FHitResult& Hit);
	/** A round lands: chips, dust or sparks, the hole, and the sound. */
	static void Bullet(UWorld* World, const FHitResult& Hit, const FVector& Way);
	/** A blade goes in and along: Way is where it was going, Hard is 1 for a quick cut. True if it bit, false if it was thrown back. */
	static bool Cut(UWorld* World, const FHitResult& Hit, const FVector& Way, float Hard, bool bPoint);
	/** One more bit of a cut that is being drawn along something, from where it ended before. */
	static void Slit(UWorld* World, const FHitResult& Hit, const FVector& From);
	/** Into someone: a short dark mist, and what lands on the wall or the ground behind. */
	static void Blood(UWorld* World, const FVector& At, const FVector& Way, float Size = 1.f);
	/** Under a body that stays where it is. */
	static void Pool(UWorld* World, const FVector& At, const FVector& Normal);
	/** A brass case leaves the gun, falls, rings and stays. */
	static void Casing(UWorld* World, const FVector& At, const FVector& Speed, const FRotator& Turn, float Long = 1.f);
	/** The empty magazine, dropped where it was. */
	static class AGTCasing* Magazine(UWorld* World, const FTransform& At, const FVector& Speed, UStaticMesh* Other = nullptr);
	/** Smoke out of the muzzle. */
	static void Smoke(UWorld* World, const FVector& At, const FVector& Way);
};

/** A handful of small things thrown out of one point. Removes itself. */
UCLASS()
class AGTBurst : public AActor
{
	GENERATED_BODY()
public:
	AGTBurst();
	struct FKind
	{
		const TCHAR* Bit = nullptr;       // material of the pieces; none, no pieces
		int32 Bits = 0;
		float BitSize = 1.f, BitSpeed = 250.f, BitLife = 1.4f;
		bool bSparks = false;             // long and glowing instead of tumbling
		int32 Puffs = 0;
		float PuffSize = 30.f, PuffSpeed = 60.f, PuffLife = 0.8f, PuffAmount = 1.f;
		FLinearColor Tint = FLinearColor(0.5f, 0.48f, 0.45f);
		float Light = 0.f;
	};
	static AGTBurst* Throw(UWorld* World, const FVector& At, const FVector& Out, const FKind& Kind);
	virtual void Tick(float DeltaTime) override;

private:
	struct FBit { FVector At, Speed; FQuat Turn; FVector Spin; float Size; bool bDown; };
	struct FPuff { FVector At, Speed; float Wide, Life, Roll; };
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Pieces;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Looks;
	TArray<FBit> Bits;
	TArray<FPuff> Puffs;
	FKind Kind;
	float Age = 0.f, Floor = 0.f;
};

/** One spent case. */
UCLASS()
class AGTCasing : public AActor
{
	GENERATED_BODY()
public:
	AGTCasing();
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Brass;
	const TCHAR* Sound = TEXT("Casing");
	/** How far its middle lies above the floor, and how much it springs back. */
	float Lies = 0.5f, Spring = 0.36f;
	FRotator Rest = FRotator::ZeroRotator;
	FVector Speed = FVector::ZeroVector, Spin = FVector::ZeroVector;
	virtual void Tick(float DeltaTime) override;
private:
	int32 Bounces = 0;
};
