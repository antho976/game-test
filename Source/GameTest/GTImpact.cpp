#include "GTImpact.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GTEnemy.h"
#include "GTHiveSubsystem.h"
#include "GTHome.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	template <class T> T* Asset(const FString& Path) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPaths::GetBaseFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn); }
	UMaterialInterface* Fx(const TCHAR* Name) { return Asset<UMaterialInterface>(FString(TEXT("/Game/Weapons/Fx/")) + Name); }
	void Light0(UPrimitiveComponent* C) { C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; }

	/** A mark on a surface, one of the four or so drawn side by side in its picture. The oldest go first. */
	void Mark(UWorld* World, const TCHAR* Material, const FVector& At, const FVector& Normal, float Size, float Spin, USceneComponent* On, float Life = 120.f, float Grow = 0.f, const FVector& Along = FVector::ZeroVector, float Thin = 1.f)
	{
		UMaterialInterface* Look = Fx(Material);
		if (!Look) return;
		static TArray<TWeakObjectPtr<UDecalComponent>> Made;
		Made.RemoveAll([](const TWeakObjectPtr<UDecalComponent>& One) { return !One.IsValid(); });
		if (Made.Num() > 160) { if (UDecalComponent* Old = Made[0].Get()) Old->DestroyComponent(); Made.RemoveAt(0); }
		FRotator Turn = (-Normal).Rotation();
		Turn.Roll = Spin;
		if (!Along.IsNearlyZero()) Turn = FRotationMatrix::MakeFromXZ(-Normal, Along).Rotator();
		const FVector Box(FMath::Min(Size * 0.6f, 14.f), Size * Thin, Size);
		UDecalComponent* One = On && On->Mobility == EComponentMobility::Movable ? UGameplayStatics::SpawnDecalAttached(Look, Box, On, NAME_None, At, Turn, EAttachLocation::KeepWorldPosition, Life) : UGameplayStatics::SpawnDecalAtLocation(World, Look, Box, At, Turn, Life);
		if (!One) return;
		One->SetFadeScreenSize(0.0015f);
		if (UMaterialInstanceDynamic* D = One->CreateDynamicMaterialInstance())
		{
			D->SetScalarParameterValue(TEXT("Cell"), float(FMath::RandHelper(4)));
			D->SetScalarParameterValue(TEXT("Born"), World->GetTimeSeconds());
			D->SetScalarParameterValue(TEXT("Grow"), Grow);
		}
		Made.Add(One);
	}
}

// ---------------------------------------------------------------- what it is made of

EGTStuff FGTImpact::StuffOf(const FHitResult& Hit)
{
	if (Cast<AGTEnemy>(Hit.GetActor())) return EGTStuff::Body;
	if (const AGTProp* Prop = Cast<AGTProp>(Hit.GetActor()))
	{
		switch (Prop->Surface)
		{
		case EGTSurface::Metal: return EGTStuff::Metal;
		case EGTSurface::Wood: return EGTStuff::Wood;
		case EGTSurface::Glass: case EGTSurface::Ceramic: return EGTStuff::Glass;
		case EGTSurface::Cloth: case EGTSurface::Paper: return EGTStuff::Cloth;
		default: return EGTStuff::Stone;
		}
	}
	const UPrimitiveComponent* What = Hit.GetComponent();
	if (!What) return EGTStuff::Stone;
	int32 Section = 0;
	const UMaterialInterface* Under = Hit.FaceIndex != INDEX_NONE ? What->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex, Section) : nullptr;
	if (!Under) Under = What->GetMaterial(0);
	const FString On = Under ? Under->GetName() : FString();
	// The first word that fits decides. Names without any of them are walls and floors.
	static const TPair<const TCHAR*, EGTStuff> Words[] = {
		{ TEXT("Rope"), EGTStuff::Cloth }, { TEXT("Concrete"), EGTStuff::Stone }, { TEXT("Glass"), EGTStuff::Glass }, { TEXT("Lens"), EGTStuff::Glass }, { TEXT("Water"), EGTStuff::Water }, { TEXT("Puddle"), EGTStuff::Water },
		{ TEXT("Mud"), EGTStuff::Earth }, { TEXT("Earth"), EGTStuff::Earth }, { TEXT("Leaf"), EGTStuff::Earth }, { TEXT("Weed"), EGTStuff::Earth }, { TEXT("Duck"), EGTStuff::Wood }, { TEXT("Straw"), EGTStuff::Earth },
		{ TEXT("Plastic"), EGTStuff::Cloth }, { TEXT("Curtain"), EGTStuff::Cloth }, { TEXT("Seat"), EGTStuff::Cloth }, { TEXT("Leather"), EGTStuff::Cloth }, { TEXT("Paper"), EGTStuff::Cloth }, { TEXT("Ceiling"), EGTStuff::Stone }, { TEXT("Wood"), EGTStuff::Wood }, { TEXT("Walnut"), EGTStuff::Wood },
		{ TEXT("Metal"), EGTStuff::Metal }, { TEXT("Steel"), EGTStuff::Metal }, { TEXT("Rust"), EGTStuff::Metal }, { TEXT("Iron"), EGTStuff::Metal }, { TEXT("Chrome"), EGTStuff::Metal }, { TEXT("Alu"), EGTStuff::Metal },
		{ TEXT("Car"), EGTStuff::Metal }, { TEXT("Truck"), EGTStuff::Metal }, { TEXT("Bus"), EGTStuff::Metal }, { TEXT("Shutter"), EGTStuff::Metal }, { TEXT("Frame"), EGTStuff::Metal }, { TEXT("Rail"), EGTStuff::Metal }, { TEXT("Trim"), EGTStuff::Metal }, { TEXT("Locker"), EGTStuff::Metal }, { TEXT("Door"), EGTStuff::Metal }, { TEXT("Paint"), EGTStuff::Metal }, { TEXT("Enamel"), EGTStuff::Metal }, { TEXT("Brass"), EGTStuff::Metal }, { TEXT("Copper"), EGTStuff::Metal }, { TEXT("Zinc"), EGTStuff::Metal },
		{ TEXT("Board"), EGTStuff::Wood }, { TEXT("Ply"), EGTStuff::Wood }, { TEXT("Cover"), EGTStuff::Wood }, { TEXT("Cloth"), EGTStuff::Cloth }, { TEXT("Canvas"), EGTStuff::Cloth }, { TEXT("Rug"), EGTStuff::Cloth } };
	// "MI_CarPaint" is a car, "MI_HideCard" is not.
	for (const auto& One : Words) if (On.Contains(One.Key, ESearchCase::CaseSensitive) && !(FCString::Strcmp(One.Key, TEXT("Car")) == 0 && On.Contains(TEXT("Card")))) return One.Value;
	return EGTStuff::Stone;
}

// ---------------------------------------------------------------- a round goes in

void FGTImpact::Bullet(UWorld* World, const FHitResult& Hit, const FVector& Way)
{
	const EGTStuff Stuff = StuffOf(Hit);
	const FVector At = Hit.ImpactPoint, Out = Hit.ImpactNormal, Bounce = (Out + FMath::GetReflectionVector(Way, Out) * 0.5f).GetSafeNormal();
	AGTBurst::FKind K;
	const TCHAR* Sound = TEXT("HitStone"), *Hole = TEXT("MI_HoleStone");
	float Size = 5.5f;
	switch (Stuff)
	{
	case EGTStuff::Metal:
		Sound = TEXT("HitMetal"); Hole = TEXT("MI_HoleMetal"); Size = 2.6f;
		K.Bit = TEXT("MI_Spark"); K.Bits = 16; K.BitSize = 0.5f; K.BitSpeed = 620.f; K.BitLife = 0.38f; K.bSparks = true; K.Puffs = 1; K.PuffSize = 14.f; K.PuffLife = 0.4f; K.PuffAmount = 0.35f; K.Light = 60.f;
		break;
	case EGTStuff::Wood:
		Sound = TEXT("HitWood"); Hole = TEXT("MI_HoleWood"); Size = 3.6f;
		K.Bit = TEXT("MI_BitWood"); K.Bits = 12; K.BitSize = 1.2f; K.BitSpeed = 300.f; K.Puffs = 2; K.PuffSize = 20.f; K.PuffAmount = 0.5f; K.Tint = FLinearColor(0.42f, 0.33f, 0.22f);
		break;
	case EGTStuff::Earth:
		Sound = TEXT("HitEarth"); Hole = TEXT("MI_HoleEarth"); Size = 6.f;
		K.Bit = TEXT("MI_BitEarth"); K.Bits = 18; K.BitSize = 1.3f; K.BitSpeed = 340.f; K.Puffs = 3; K.PuffSize = 30.f; K.PuffAmount = 0.8f; K.Tint = FLinearColor(0.16f, 0.12f, 0.08f);
		break;
	case EGTStuff::Glass:
		Sound = TEXT("GlassBreak"); Hole = TEXT("MI_HoleGlass"); Size = 9.f;
		K.Bit = TEXT("MI_BitGlass"); K.Bits = 16; K.BitSize = 0.9f; K.BitSpeed = 260.f; K.Puffs = 1; K.PuffSize = 14.f; K.PuffAmount = 0.3f; K.Tint = FLinearColor(0.8f, 0.85f, 0.9f);
		break;
	case EGTStuff::Cloth: Sound = TEXT("Cloth"); Hole = TEXT("MI_HoleEarth"); Size = 2.f; K.Puffs = 2; K.PuffSize = 16.f; K.PuffAmount = 0.5f; break;
	case EGTStuff::Water: Sound = TEXT("HitEarth"); Hole = nullptr; K.Bit = TEXT("MI_BitGlass"); K.Bits = 22; K.BitSize = 0.5f; K.BitSpeed = 360.f; K.BitLife = 0.7f; K.Puffs = 2; K.PuffSize = 22.f; K.PuffAmount = 0.5f; K.Tint = FLinearColor(0.6f, 0.65f, 0.7f); break;
	default:
		K.Bit = TEXT("MI_BitStone"); K.Bits = 14; K.BitSize = 0.9f; K.BitSpeed = 320.f; K.Puffs = 4; K.PuffSize = 34.f; K.PuffSpeed = 90.f; K.PuffLife = 1.3f; K.PuffAmount = 0.9f;
		break;
	}
	AGTBurst::Throw(World, At + Out * 1.5f, Bounce, K);
	if (Hole) Mark(World, Hole, At, Out, Size * FMath::FRandRange(0.85f, 1.2f), FMath::FRand() * 360.f, Hit.GetComponent());
	GTSound::Play(World, Sound, At, 1.f);
	// They hear where it lands too, not only where it came from.
	World->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(At + Out * 20.f, Stuff == EGTStuff::Earth || Stuff == EGTStuff::Cloth ? 350.f : 900.f, true);
}

bool FGTImpact::Cut(UWorld* World, const FHitResult& Hit, const FVector& Way, float Hard, bool bPoint)
{
	const EGTStuff Stuff = StuffOf(Hit);
	const FVector At = Hit.ImpactPoint, Out = Hit.ImpactNormal, Off = (Out + Way * 0.9f).GetSafeNormal();
	const bool bBites = Stuff != EGTStuff::Stone && Stuff != EGTStuff::Metal && Stuff != EGTStuff::Glass;
	AGTBurst::FKind K;
	const TCHAR* Hole = TEXT("MI_HoleEarth");
	const float Long = (bPoint ? 2.6f : 8.5f) * (0.7f + 0.3f * Hard);
	if (!bBites)
	{
		K.Bit = TEXT("MI_Spark"); K.Bits = 14; K.BitSize = 0.4f; K.BitSpeed = 420.f; K.BitLife = 0.3f; K.bSparks = true; K.Puffs = 1; K.PuffSize = 10.f; K.PuffAmount = 0.3f; K.Light = 24.f; Hole = TEXT("MI_HoleMetal");
		GTSound::Play(World, TEXT("HitMetal"), At, 0.7f, 1.25f);
	}
	else if (Stuff == EGTStuff::Wood)
	{
		K.Bit = TEXT("MI_BitWood"); K.Bits = FMath::RoundToInt(9 * Hard); K.BitSize = 1.1f; K.BitSpeed = 210.f; K.Puffs = 1; K.PuffSize = 14.f; K.PuffAmount = 0.35f; K.Tint = FLinearColor(0.42f, 0.33f, 0.22f); Hole = TEXT("MI_HoleWood");
		GTSound::Play(World, TEXT("HitWood"), At, 0.8f, 1.1f / FMath::Sqrt(Hard));
	}
	else
	{
		K.Bit = TEXT("MI_BitWood"); K.Bits = FMath::RoundToInt(16 * Hard); K.BitSize = 1.5f; K.BitSpeed = 170.f; K.BitLife = 2.2f; K.Puffs = 2; K.PuffSize = 15.f; K.PuffAmount = 0.4f; K.PuffLife = 0.6f; K.Tint = FLinearColor(0.46f, 0.38f, 0.25f);
		GTSound::Play(World, TEXT("Stab"), At, 1.f, 1.f / FMath::Sqrt(Hard));
		GTSound::Play(World, TEXT("HitBody"), At, 0.55f * Hard, 0.95f);
	}
	AGTBurst::Throw(World, At + Out * 1.5f, Off, K);
	if (bPoint || !bBites) Mark(World, Hole, At, Out, Long, 0.f, Hit.GetComponent(), 120.f, 0.f, bPoint ? FVector::UpVector : Way, bPoint ? 0.5f : 0.11f);
	return bBites;
}

void FGTImpact::Slit(UWorld* World, const FHitResult& Hit, const FVector& From)
{
	const FVector Along = Hit.ImpactPoint - From;
	const float Long = Along.Size();
	UMaterialInterface* Look = Fx(StuffOf(Hit) == EGTStuff::Wood ? TEXT("MI_SlitWood") : TEXT("MI_SlitCloth"));
	if (!Look || Long < 0.5f || Long > 30.f || Hit.ImpactNormal.Z > 0.7f) return;
	static TArray<TWeakObjectPtr<UDecalComponent>> Drawn;
	Drawn.RemoveAll([](const TWeakObjectPtr<UDecalComponent>& One) { return !One.IsValid(); });
	if (Drawn.Num() > 200) { if (UDecalComponent* Old = Drawn[0].Get()) Old->DestroyComponent(); Drawn.RemoveAt(0); }
	UDecalComponent* One = UGameplayStatics::SpawnDecalAttached(Look, FVector(5.f, 0.55f, Long * 0.5f + 0.25f), Hit.GetComponent(), NAME_None, From + Along * 0.5f, FRotationMatrix::MakeFromXZ(-Hit.ImpactNormal, Along).Rotator(), EAttachLocation::KeepWorldPosition, 120.f);
	if (!One) return;
	One->SetFadeScreenSize(0.0003f);
	Drawn.Add(One);
}

void FGTImpact::Blood(UWorld* World, const FVector& At, const FVector& Way, float Size)
{
	AGTBurst::FKind K;
	K.Bit = TEXT("MI_Blood"); K.Bits = FMath::RoundToInt(12 * Size); K.BitSize = 0.55f; K.BitSpeed = 260.f * Size; K.BitLife = 0.9f;
	K.Puffs = 3; K.PuffSize = 17.f * Size; K.PuffSpeed = 120.f; K.PuffLife = 0.42f; K.PuffAmount = 1.1f; K.Tint = FLinearColor(0.09f, 0.004f, 0.003f);
	AGTBurst::Throw(World, At, (Way + FVector(0, 0, 0.15f)).GetSafeNormal(), K);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTBlood), false);
	FHitResult Behind;
	if (World->LineTraceSingleByObjectType(Behind, At, At + Way * 260.f, FCollisionObjectQueryParams(ECC_WorldStatic), Params)) Mark(World, TEXT("MI_BloodSplat"), Behind.ImpactPoint, Behind.ImpactNormal, FMath::FRandRange(18.f, 30.f) * Size, FMath::FRand() * 360.f, nullptr, 300.f);
	const FVector Along = At + Way * FMath::FRandRange(25.f, 90.f);
	if (World->LineTraceSingleByObjectType(Behind, Along, Along - FVector(0, 0, 240.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params)) Mark(World, TEXT("MI_BloodSplat"), Behind.ImpactPoint, Behind.ImpactNormal, FMath::FRandRange(14.f, 24.f) * Size, FMath::FRand() * 360.f, nullptr, 300.f);
}

void FGTImpact::Pool(UWorld* World, const FVector& At, const FVector& Normal) { Mark(World, TEXT("MI_BloodPool"), At, Normal, 52.f, FMath::FRand() * 360.f, nullptr, 600.f, 14.f); }

void FGTImpact::Smoke(UWorld* World, const FVector& At, const FVector& Way)
{
	AGTBurst::FKind K;
	K.Puffs = 3; K.PuffSize = 15.f; K.PuffSpeed = 130.f; K.PuffLife = 0.75f; K.PuffAmount = 0.28f; K.Tint = FLinearColor(0.55f, 0.55f, 0.56f);
	AGTBurst::Throw(World, At, Way, K);
}

// ---------------------------------------------------------------- small things in the air

AGTBurst::AGTBurst()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Pieces = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Pieces"));
	Pieces->SetupAttachment(RootComponent);
	Pieces->SetUsingAbsoluteLocation(true);
	Pieces->SetUsingAbsoluteRotation(true);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(260.f);
	Light->SetLightColor(FLinearColor(1.f, 0.6f, 0.25f));
	Light->SetCastShadows(false);
}

AGTBurst* AGTBurst::Throw(UWorld* World, const FVector& At, const FVector& Out, const FKind& Kind)
{
	AGTBurst* One = World->SpawnActor<AGTBurst>(At, FRotator::ZeroRotator);
	if (!One) return nullptr;
	One->Kind = Kind;
	FHitResult Below;
	One->Floor = World->LineTraceSingleByObjectType(Below, At, At - FVector(0, 0, 400.f), FCollisionObjectQueryParams(ECC_WorldStatic)) ? Below.ImpactPoint.Z + 0.4f : At.Z - 400.f;
	if (UMaterialInterface* Look = Kind.Bit ? Fx(Kind.Bit) : nullptr)
	{
		Light0(One->Pieces);
		One->Pieces->SetStaticMesh(Asset<UStaticMesh>(TEXT("/Engine/BasicShapes/Cube")));
		One->Pieces->SetMaterial(0, Look);
		One->Pieces->SetWorldLocation(FVector::ZeroVector);
		TArray<FTransform> Where;
		for (int32 i = 0; i < Kind.Bits; ++i)
		{
			const FVector Way = FMath::VRandCone(Out, Kind.bSparks ? 0.9f : 0.75f);
			One->Bits.Add({ At, Way * Kind.BitSpeed * FMath::FRandRange(0.25f, 1.25f), FQuat(FMath::VRand(), FMath::FRand() * 6.f), FMath::VRand() * FMath::FRandRange(5.f, 30.f), Kind.BitSize * FMath::FRandRange(0.4f, 1.3f), false });
			Where.Add(FTransform(FQuat::Identity, At, FVector::ZeroVector));
		}
		One->Pieces->AddInstances(Where, false, true);
	}
	UMaterialInterface* Cloud = Kind.Puffs ? Fx(TEXT("MI_Puff")) : nullptr;
	for (int32 i = 0; Cloud && i < Kind.Puffs; ++i)
	{
		UStaticMeshComponent* Card = NewObject<UStaticMeshComponent>(One);
		Light0(Card);
		Card->SetStaticMesh(Asset<UStaticMesh>(TEXT("/Engine/BasicShapes/Plane")));
		Card->SetUsingAbsoluteLocation(true);
		Card->SetUsingAbsoluteRotation(true);
		Card->SetUsingAbsoluteScale(true);
		Card->SetupAttachment(One->RootComponent);
		Card->RegisterComponent();
		UMaterialInstanceDynamic* Look = Card->CreateDynamicMaterialInstance(0, Cloud);
		Look->SetScalarParameterValue(TEXT("Cell"), float(FMath::RandHelper(4)));
		Look->SetVectorParameterValue(TEXT("Tint"), Kind.Tint);
		Look->SetScalarParameterValue(TEXT("Amount"), 0.f);
		One->Clouds.Add(Card);
		One->Looks.Add(Look);
		One->Puffs.Add({ At + Out * 2.f, FMath::VRandCone(Out, 0.5f) * Kind.PuffSpeed * FMath::FRandRange(0.4f, 1.2f), Kind.PuffSize * FMath::FRandRange(0.7f, 1.25f), Kind.PuffLife * FMath::FRandRange(0.7f, 1.2f), FMath::FRand() * 360.f });
	}
	One->Tick(0.f);
	return One;
}

void AGTBurst::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	Light->SetIntensity(Kind.Light * FMath::Exp(-Age * 26.f));
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector From = Eye ? Eye->GetCameraLocation() : FVector::ZeroVector;
	float Longest = Kind.Bits ? Kind.BitLife : 0.f;
	for (int32 i = 0; i < Bits.Num(); ++i)
	{
		FBit& B = Bits[i];
		if (!B.bDown)
		{
			B.Speed.Z -= 980.f * DeltaTime;
			B.Speed *= FMath::Max(0.f, 1.f - (Kind.bSparks ? 2.5f : 0.8f) * DeltaTime);
			B.At += B.Speed * DeltaTime;
			if (B.At.Z < Floor && B.Speed.Z < 0.f)
			{
				B.At.Z = Floor;
				B.Speed = FVector(B.Speed.X * 0.35f, B.Speed.Y * 0.35f, -B.Speed.Z * 0.28f);
				if (B.Speed.Size() < 25.f) B.bDown = true;
			}
			if (!Kind.bSparks) B.Turn = FQuat(B.Spin.GetSafeNormal(), B.Spin.Size() * DeltaTime) * B.Turn;
		}
		const float Left = FMath::Clamp((Kind.BitLife - Age) / (Kind.BitLife * 0.3f), 0.f, 1.f);
		// The cube is a metre. A spark is drawn out along the way it goes.
		const FVector Scale = Kind.bSparks ? FVector(FMath::Max(0.6f, float(B.Speed.Size()) * 0.012f), 0.14f, 0.14f) * (B.Size * 2.f * Left / 100.f) : FVector(1.f, 0.62f, 0.4f) * (B.Size * Left / 100.f);
		Pieces->UpdateInstanceTransform(i, FTransform(Kind.bSparks ? B.Speed.ToOrientationQuat() : B.Turn, B.At, Scale), true, i == Bits.Num() - 1, true);
	}
	for (int32 i = 0; i < Clouds.Num(); ++i)
	{
		FPuff& P = Puffs[i];
		Longest = FMath::Max(Longest, P.Life);
		P.At += P.Speed * DeltaTime;
		P.Speed *= FMath::Max(0.f, 1.f - 4.5f * DeltaTime);
		P.Speed.Z += 14.f * DeltaTime;
		const float K = FMath::Clamp(Age / P.Life, 0.f, 1.f), Wide = P.Wide * FMath::Lerp(0.3f, 1.8f, FMath::Pow(K, 0.4f));
		const FQuat Turn = FRotationMatrix::MakeFromZY((From - P.At).GetSafeNormal(), FVector::UpVector.RotateAngleAxis(P.Roll, (From - P.At).GetSafeNormal())).ToQuat();
		Clouds[i]->SetWorldTransform(FTransform(Turn, P.At, FVector(Wide / 100.f)));
		// Not a grey sheet across the picture when it goes off right at the camera.
		Looks[i]->SetScalarParameterValue(TEXT("Amount"), Kind.PuffAmount * FMath::SmoothStep(0.f, 0.06f, K) * FMath::Square(1.f - K) * FMath::SmoothStep(25.f, 110.f, float(FVector::Dist(From, P.At))));
	}
	if (Age > Longest) Destroy();
}

// ---------------------------------------------------------------- brass

AGTCasing::AGTCasing()
{
	PrimaryActorTick.bCanEverTick = true;
	Brass = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Brass"));
	RootComponent = Brass;
	Brass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Brass->SetCastShadow(false);
}

void FGTImpact::Casing(UWorld* World, const FVector& At, const FVector& Speed, const FRotator& Turn, float Long)
{
	AGTCasing* One = World->SpawnActor<AGTCasing>(At, Turn);
	if (!One) return;
	One->Brass->SetMobility(EComponentMobility::Movable);
	One->Brass->SetStaticMesh(Asset<UStaticMesh>(TEXT("/Game/Weapons/Fx/SM_Casing")));
	if (Long > 1.f && One->Brass->GetStaticMesh())
	{
		const FVector Size = One->Brass->GetStaticMesh()->GetBoundingBox().GetSize();
		One->Brass->SetRelativeScale3D(FVector(Size.X > Size.Y && Size.X > Size.Z ? Long : 1.1f, Size.Y > Size.X && Size.Y > Size.Z ? Long : 1.1f, Size.Z > Size.X && Size.Z > Size.Y ? Long : 1.1f));
	}
	One->Speed = Speed;
	One->Spin = FMath::VRand() * FMath::FRandRange(14.f, 30.f);
	One->SetLifeSpan(60.f);
}

AGTCasing* FGTImpact::Magazine(UWorld* World, const FTransform& At, const FVector& Speed, UStaticMesh* Other)
{
	AGTCasing* One = World->SpawnActor<AGTCasing>(At.GetLocation(), At.Rotator());
	if (!One) return nullptr;
	One->Brass->SetMobility(EComponentMobility::Movable);
	One->Brass->SetStaticMesh(Other ? Other : Asset<UStaticMesh>(TEXT("/Game/Weapons/Models/SM_GT_PistolMag")));
	One->Brass->SetCastShadow(true);
	One->Sound = TEXT("MagFall");
	One->Lies = 1.5f;
	One->Spring = 0.18f;
	One->Rest = FRotator(0, 0, 90);
	One->Speed = Speed;
	One->Spin = One->GetActorRightVector() * FMath::FRandRange(2.f, 5.f);
	One->SetLifeSpan(120.f);
	return One;
}

void AGTCasing::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Speed.Z -= 980.f * DeltaTime;
	const FVector From = GetActorLocation(), To = From + Speed * DeltaTime;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTCasing), false, this);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		SetActorLocation(Hit.ImpactPoint + Hit.ImpactNormal * Lies);
		Speed = FMath::GetReflectionVector(Speed, Hit.ImpactNormal) * Spring;
		Spin *= 0.55f;
		if (Bounces++ == 0) GTSound::Play(this, Sound, Hit.ImpactPoint, 0.8f);
		if (Bounces > 4 || Speed.Size() < 30.f)
		{
			// Lies on its side.
			SetActorRotation(FRotator(0, GetActorRotation().Yaw, Rest.Roll));
			SetActorTickEnabled(false);
		}
		return;
	}
	SetActorLocation(To);
	AddActorWorldRotation(FQuat(Spin.GetSafeNormal(), Spin.Size() * DeltaTime));
}
