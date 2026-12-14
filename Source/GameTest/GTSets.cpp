#include "GTSets.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GTClothes.h"
#include "GTCharacter.h"
#include "GTHome.h"
#include "GTScene.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	template <class T> T* Load(const FString& Path) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPaths::GetBaseFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn); }
	UStaticMesh* Plane() { return Load<UStaticMesh>(TEXT("/Engine/BasicShapes/Plane")); }
	void Quiet(UPrimitiveComponent* C) { C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; }
	/** Turns a plane towards the eye, the same side up. */
	FQuat Facing(const FVector& At, const FVector& Eye) { return FRotationMatrix::MakeFromZY((Eye - At).GetSafeNormal(), FVector::UpVector).ToQuat(); }
	const TCHAR* MapOf(int32 i) { return i == 1 ? TEXT("/Game/Maps/Lvl_War") : TEXT("/Game/Maps/Lvl_After"); }
}

// ---------------------------------------------------------------- places

FVector FGTPlaces::Origin(EGTPlace Place) { return Place == EGTPlace::War ? FVector(0, 400000.0, 0) : Place == EGTPlace::After ? FVector(0, -400000.0, 0) : FVector::ZeroVector; }

bool FGTPlaces::Has(EGTPlace Place) const { return Place == EGTPlace::Home || (Level[int32(Place)].IsValid() && Level[int32(Place)]->GetLoadedLevel()); }

void FGTPlaces::Load(UWorld* World)
{
	for (int32 i = 1; i < 3; ++i)
	{
		const FString Map = MapOf(i);
		if (!FPackageName::DoesPackageExist(Map)) continue;
		bool bWorked = false;
		Level[i] = ULevelStreamingDynamic::LoadLevelInstanceBySoftObjectPtr(World, TSoftObjectPtr<UWorld>(FSoftObjectPath(FString::Printf(TEXT("%s.%s"), *Map, *FPaths::GetBaseFilename(Map)))), Origin(EGTPlace(i)), FRotator::ZeroRotator, bWorked);
		if (Level[i].IsValid()) { Level[i]->bShouldBlockOnLoad = true; Level[i]->SetShouldBeLoaded(true); Level[i]->SetShouldBeVisible(true); }
	}
	World->FlushLevelStreaming(EFlushLevelStreamingType::Full);
	// These maps arrive while the game is still starting, and the engine then forgets to start what is in them.
	for (int32 i = 1; i < 3; ++i)
		if (const ULevel* One = Level[i].IsValid() ? Level[i]->GetLoadedLevel() : nullptr)
			for (int32 k = 0; k < One->Actors.Num(); ++k)
				if (AActor* A = One->Actors[k]; IsValid(A) && !A->HasActorBegunPlay() && !A->IsActorBeginningPlay()) A->DispatchBeginPlay(true);
}

void FGTPlaces::Show(UWorld* World, EGTPlace Place)
{
	Now = Place;
	const ULevel* Seen = Place == EGTPlace::Home ? World->PersistentLevel.Get() : Level[int32(Place)].IsValid() ? Level[int32(Place)]->GetLoadedLevel() : nullptr;
	for (const ULevel* One : World->GetLevels())
	{
		if (!One) continue;
		const bool bOff = One != Seen;
		for (AActor* A : One->Actors)
		{
			if (!IsValid(A) || (A->IsA<APawn>() && Cast<APawn>(A)->IsPlayerControlled()) || A->IsA<AController>() || A->IsA<AHUD>() || A->IsA<APlayerCameraManager>() || A->IsA<AGTScene>() || A->IsA<AGTBlast>()) continue;
			// People the scene brings in itself are in the map's own level wherever they stand: where they stand decides.
			if (A->IsA<AGTExtra>()) { A->SetActorHiddenInGame(FVector::Dist(A->GetActorLocation(), Origin(Place)) > 150000.f); continue; }
			if (APostProcessVolume* Look = Cast<APostProcessVolume>(A)) { Look->bEnabled = !bOff; continue; }
			if (bOff) { if (!A->IsHidden()) { A->SetActorHiddenInGame(true); Hid.Add(A); } }
			else if (Hid.Contains(A)) { A->SetActorHiddenInGame(false); Hid.Remove(A); }
			for (UActorComponent* C : A->GetComponents()) if (UAudioComponent* S = Cast<UAudioComponent>(C)) S->SetPaused(bOff);
		}
	}
}

// ---------------------------------------------------------------- a thing to use

AGTSpot::AGTSpot() { HoldSeconds = 0.f; }
void AGTSpot::Use(AGTCharacter* Player) { if (AGTScene* Scene = AGTScene::Get(this)) Scene->Used(SpotName); }

// ---------------------------------------------------------------- people in the smoke

AGTExtra::AGTExtra()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetRelativeRotation(FRotator(0, -90.f, 0));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void AGTExtra::Dress(bool bSoldier, bool bPack)
{
	// Elias's own finished clothes, and a face nobody can see, until these people have models of their own.
	const TCHAR* Root = TEXT("/Game/Characters/Elias/");
	Body->SetSkeletalMeshAsset(Load<USkeletalMesh>(FString(Root) + TEXT("Outfit/SKM_Elias_Hands")));
	Body->SetForcedLOD(1);
	auto Worn = [this](USkeletalMeshComponent* One)
	{
		One->SetupAttachment(Body);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetLeaderPoseComponent(Body);
		One->bUseAttachParentBound = true;
		One->SetForcedLOD(1);
		One->RegisterComponent();
	};
	UGTClothes* Clothes = NewObject<UGTClothes>(this);
	Clothes->Wear(TEXT("Elias"));
	Worn(Clothes);
	// Of the face only what is round the eyes shows, through the opening of a knitted balaclava (Tools/Editor/make_balaclava.py).
	USkeletalMeshComponent* Face = NewObject<USkeletalMeshComponent>(this);
	Face->SetSkeletalMeshAsset(Load<USkeletalMesh>(TEXT("/Game/Characters/Extras/SKM_Eyes")));
	Worn(Face);
	USkeletalMeshComponent* Hood = NewObject<USkeletalMeshComponent>(this);
	Hood->SetSkeletalMeshAsset(Load<USkeletalMesh>(TEXT("/Game/Characters/Extras/SKM_Balaclava")));
	Worn(Hood);
	static int32 Nth = 0;
	static const TCHAR* Wools[] = { TEXT("MI_BalaclavaA"), TEXT("MI_BalaclavaB"), TEXT("MI_BalaclavaC") };
	if (UMaterialInterface* Wool = Load<UMaterialInterface>(FString(TEXT("/Game/Characters/Extras/Materials/")) + Wools[bSoldier ? 1 : Nth % 3])) Hood->SetMaterial(0, Wool);
	static const TCHAR* Coats[] = { TEXT("MI_CoatA"), TEXT("MI_CoatB"), TEXT("MI_CoatC") };
	if (!bSoldier) if (UMaterialInterface* Coat = Load<UMaterialInterface>(FString(TEXT("/Game/Characters/Clothes/Elias/")) + Coats[Nth++ % 3])) Clothes->SetMaterial(0, Coat);
	auto Put = [this](const TCHAR* Mesh, const TCHAR* Bone, const FVector& At, const FRotator& Turn, float Scale = 1.f)
	{
		UStaticMesh* What = Load<UStaticMesh>(Mesh);
		if (!What) return;
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		One->SetStaticMesh(What);
		One->SetupAttachment(Body, Bone);
		One->SetRelativeLocationAndRotation(At, Turn);
		One->SetRelativeScale3D(FVector(Scale));
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->RegisterComponent();
		Gear.Add(One);
	};
	if (bSoldier)
	{
		// As it sits on a man standing straight, said in the space of the bone that carries it.
		const FTransform Head(Body->GetSkeletalMeshAsset() ? Body->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(FName(TEXT("head"))) : FMatrix::Identity);
		const FTransform On = FTransform(FRotator(0, 90.f, -4.f), Head.GetLocation() + FVector(0, 1.2f, 10.9f)).GetRelativeTransform(Head);
		Put(TEXT("/Game/War/Meshes/SM_WarHelmet"), TEXT("head"), On.GetLocation(), On.Rotator(), 1.06f);
		Put(TEXT("/Game/War/Meshes/SM_WarRifle"), TEXT("hand_r"), FVector(-21.9f, 5.f, 4.3f), FRotator(-15.8f, 168.5f, -1.9f));		// worked out from where both hands are when he aims: muzzle ahead, left hand under the wood
	}
	if (bPack && Body->GetSkeletalMeshAsset())
	{
		const FTransform Back(Body->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(FName(TEXT("spine_04"))));
		const FTransform On = FTransform(FRotator(0, -90.f, 0), FVector(0, Back.GetLocation().Y - 27.f, 98.f)).GetRelativeTransform(Back);
		Put(TEXT("/Game/After/Meshes/SM_HideBackpack"), TEXT("spine_04"), On.GetLocation(), On.Rotator(), 0.92f);
	}
	Stay();
}

static bool OwnMotion() { return IConsoleManager::Get().FindConsoleVariable(TEXT("gt.Motion"))->GetInt() != 0; }

void AGTExtra::Stay(bool bAtEase)
{
	static int32 Given = 0;
	if (OwnStand == INDEX_NONE) OwnStand = Given++ % 3;
	static const TCHAR* const Stands[] = { TEXT("KIdleA"), TEXT("KIdleB"), TEXT("KIdleC") };
	Play(Gear.Num() > 1 && !bAtEase ? TEXT("Rifle/MF_Rifle_Idle_ADS") : OwnMotion() ? Stands[OwnStand] : TEXT("Unarmed/MM_Idle"));
}

void AGTExtra::Play(const TCHAR* Clip, bool bLoop, float Rate)
{
	if (Doing == Clip && bLoop) { Body->SetPlayRate(Rate); return; }
	Doing = Clip;
	if (UAnimSequence* Move = Load<UAnimSequence>((*Clip == TEXT('K') ? FString(TEXT("/Game/Characters/Elias/Anims/Acts/")) : FString(TEXT("/Game/Characters/Extras/Anims/"))) + Clip))
	{
		Body->PlayAnimation(Move, bLoop);
		Body->SetPlayRate(Rate);
		if (bLoop) Body->SetPosition(FMath::FRand() * Move->GetPlayLength());
	}
}

void AGTExtra::Follow(const TArray<FVector>& Points, float Speed)
{
	Way = Points;
	Next = 0;
	Pace = Speed;
	Ground = GetActorLocation().Z;
	const bool bGun = !Gear.IsEmpty() && Gear.Num() > 1;
	if (!OwnGait.IsEmpty()) { Play(*OwnGait, true, Speed / GaitSpeed); return; }
	// Not with a rifle: those clips don't know what is in the hands, and the rifle ends up in the back.
	if (!bGun && Speed <= 260.f && OwnMotion())
	{
		static int32 Given = 0;
		if (OwnWalk == INDEX_NONE) OwnWalk = Given++ % 3;
		static const TCHAR* const Walks[] = { TEXT("KWalkA"), TEXT("KWalkB"), TEXT("KWalkC") };
		Play(Walks[OwnWalk], true, Speed / 130.f);
		return;
	}
	if (!bGun && Speed > 320.f && OwnMotion()) { Play(TEXT("KSprint"), true, Speed / 500.f); return; }
	if (Speed > 260.f) Play(bGun ? TEXT("Rifle/Jog/MF_Rifle_Jog_Fwd") : TEXT("Unarmed/Jog/MF_Unarmed_Jog_Fwd"), true, Speed / 500.f);
	else Play(bGun ? TEXT("Rifle/Walk/MF_Rifle_Walk_Fwd") : TEXT("Unarmed/Walk/MF_Unarmed_Walk_Fwd"), true, Speed / 250.f);
}

void AGTExtra::LoseRifle()
{
	if (Gear.Num() < 2) return;
	Gear.Last()->DestroyComponent();
	Gear.Pop();
	Stay();
}

void AGTExtra::Fall()
{
	if (bDown) return;
	bDown = true;
	// His legs carry him on a little.
	Slide = Arrived() ? 0.f : Pace;
	Next = Way.Num();
	Play(OwnMotion() ? TEXT("KShot") : TEXT("Death/MM_Death_Front_01"), false);
	if (OwnMotion()) Body->SetPosition(0.3f);
}

FVector AGTExtra::Mouth() const { return Body->GetSocketLocation(TEXT("head")); }

void AGTExtra::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	FVector At = GetActorLocation();
	if (Slide > 5.f) { SetActorLocation(At += FRotator(0, Want, 0).Vector() * Slide * DeltaTime); Slide *= FMath::Exp(-4.5f * DeltaTime); }
	if (!Arrived())
	{
		const FVector To = (Way[Next] - At) * FVector(1, 1, 0);
		const float Step = Pace * DeltaTime;
		Want = To.Rotation().Yaw;
		if (To.Size() <= Step + 2.f) { if (++Next >= Way.Num()) { if (After.IsEmpty()) Stay(); else { Want -= 25.f; Play(*After, true, AfterRate); } } }   // His clips have his chest 25 degrees to the right of him.
		else At += To.GetSafeNormal() * Step;
		// The feet follow the ground, but never far from the path: step by step he would climb the sandbags.
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTExtra), false, this);
		Params.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this, 0));
		if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 60.f), At - FVector(0, 0, 160.f), ECC_Visibility, Params) && FMath::Abs(Hit.ImpactPoint.Z - Way[FMath::Min(Next, Way.Num() - 1)].Z) < 35.f) Ground = Hit.ImpactPoint.Z;
		At.Z = FMath::FInterpTo(At.Z, Ground, DeltaTime, 12.f);
		SetActorLocation(At);
	}
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Want, 0), DeltaTime, 8.f));
}

// ---------------------------------------------------------------- a shell

AGTBlast::AGTBlast()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetRelativeLocation(FVector(0, 0, 120.f));
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(4500.f);
	Light->SetLightColor(FLinearColor(1.f, 0.52f, 0.20f));
	Light->SetVolumetricScatteringIntensity(2.5f);
	Earth = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Earth"));
	Earth->SetupAttachment(RootComponent);
	Earth->SetUsingAbsoluteLocation(true);
}

AGTBlast* AGTBlast::Land(UWorld* World, const FVector& At, float Size, bool bSound)
{
	AGTBlast* One = World->SpawnActor<AGTBlast>(At, FRotator::ZeroRotator);
	if (!One) return nullptr;
	One->Size = Size;
	One->bSound = bSound;
	One->Start();
	return One;
}

void AGTBlast::Start()
{
	const FVector At = GetActorLocation();
	UStaticMesh* Clod = Load<UStaticMesh>(TEXT("/Game/War/Meshes/SM_WarChunkC"));
	const float Unit = Clod ? 30.f / FMath::Max(1.f, float(Clod->GetBounds().SphereRadius)) : 1.f;
	Earth->SetStaticMesh(Clod ? Clod : Load<UStaticMesh>(TEXT("/Engine/BasicShapes/Cube")));
	if (UMaterialInterface* Mud = Load<UMaterialInterface>(TEXT("/Game/War/Materials/MI_WarMud"))) Earth->SetMaterial(0, Mud);
	Quiet(Earth);
	Earth->SetWorldLocation(FVector::ZeroVector);
	TArray<FTransform> Where;
	for (int32 i = 0; i < 90; ++i)
	{
		const float A = FMath::FRand() * UE_TWO_PI, Out = FMath::FRand() * 620.f * Size, Up = FMath::FRandRange(350.f, 1500.f) * Size;
		Bits.Add({ At + FVector(FMath::Cos(A), FMath::Sin(A), 0.2f) * 40.f, FVector(FMath::Cos(A) * Out, FMath::Sin(A) * Out, Up), FQuat(FMath::VRand(), FMath::FRand() * 6.f), FMath::VRand() * FMath::FRandRange(2.f, 14.f), FMath::FRandRange(0.03f, 0.14f) * Size * Unit * (i % 9 ? 1.f : 2.f) });
		Where.Add(FTransform(Bits.Last().Turn, Bits.Last().At, FVector(Bits.Last().Size)));
	}
	Earth->AddInstances(Where, false, true);
	UMaterialInterface* Dirt = Load<UMaterialInterface>(TEXT("/Game/War/Materials/MI_WarSmoke"));
	if (!Dirt) Dirt = Load<UMaterialInterface>(TEXT("/Game/Home/Materials/MI_Steam"));
	for (int32 i = 0; Dirt && i < 16; ++i)
	{
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		Quiet(One);
		One->SetStaticMesh(Plane());
		One->SetUsingAbsoluteLocation(true);
		One->SetUsingAbsoluteRotation(true);
		One->SetupAttachment(RootComponent);
		One->RegisterComponent();
		UMaterialInstanceDynamic* Look = One->CreateDynamicMaterialInstance(0, Dirt);
		Look->SetScalarParameterValue(TEXT("Seed"), FMath::FRand() * 9.f);
		Look->SetScalarParameterValue(TEXT("Amount"), 0.f);
		Clouds.Add(One);
		Looks.Add(Look);
		// The first ones shoot up as a column, the rest roll out along the ground.
		const bool bColumn = i < 8;
		const float A = FMath::FRand() * UE_TWO_PI, Out = bColumn ? FMath::FRand() * 90.f : FMath::FRandRange(250.f, 480.f);
		Puffs.Add({ FVector(FMath::Cos(A) * Out, FMath::Sin(A) * Out, bColumn ? 260.f + i * 170.f : 60.f) * Size, (bColumn ? 260.f : 340.f) * Size, FMath::FRandRange(2.6f, 5.0f), 0.f, At + FVector(0, 0, 40.f) });
	}
	if (!bSound) return;
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const float Far = Eye ? FVector::Dist(Eye->GetCameraLocation(), At) : 0.f;
	if (USoundBase* Bang = GTSound::Find(FString::Printf(TEXT("ShellNear_%d"), FMath::RandRange(0, 2)))) UGameplayStatics::PlaySound2D(this, Bang, FMath::GetMappedRangeValueClamped(FVector2D(400.f, 4000.f), FVector2D(1.f, 0.35f), Far), FMath::FRandRange(0.9f, 1.05f));
	if (AGTScene* Scene = AGTScene::Get(this)) Scene->Shake(FMath::GetMappedRangeValueClamped(FVector2D(500.f, 3500.f), FVector2D(1.f, 0.1f), Far) * Size);
}

void AGTBlast::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	Light->SetIntensity(Age < 0.05f ? 2.2e5f * Size : 2.2e5f * Size * FMath::Exp(-(Age - 0.05f) * 9.f));
	// Long dark by then, but a light that is on still pays for its shadows, and several shells overlap.
	if (Age > 1.5f && Light->IsVisible()) Light->SetVisibility(false);
	const float Floor = GetActorLocation().Z - 30.f;
	bool bFlying = false;
	for (int32 i = 0; i < Bits.Num(); ++i)
	{
		FBit& B = Bits[i];
		if (B.At.Z < Floor && B.Speed.Z < 0.f) continue;
		bFlying = true;
		B.Speed.Z -= 980.f * DeltaTime;
		B.Speed *= 1.f - 0.25f * DeltaTime;
		B.At += B.Speed * DeltaTime;
		B.Turn = FQuat(B.Spin.GetSafeNormal(), B.Spin.Size() * DeltaTime) * B.Turn;
		Earth->UpdateInstanceTransform(i, FTransform(B.Turn, B.At, FVector(B.Size)), true, false, true);
	}
	if (bFlying) Earth->MarkRenderInstancesDirty();
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector From = Eye ? Eye->GetCameraLocation() : FVector::ZeroVector;
	for (int32 i = 0; i < Clouds.Num(); ++i)
	{
		FPuff& P = Puffs[i];
		P.At += P.Speed * DeltaTime;
		P.Speed *= FMath::Max(0.f, 1.f - 2.2f * DeltaTime);
		P.Speed.Z += 18.f * DeltaTime;
		const float K = FMath::Clamp(Age / P.Life, 0.f, 1.f), Wide = P.Wide * FMath::Lerp(0.35f, 1.7f, FMath::Pow(K, 0.45f));
		Clouds[i]->SetWorldTransform(FTransform(Facing(P.At, From), P.At, FVector(Wide / 100.f)));
		Looks[i]->SetScalarParameterValue(TEXT("Amount"), 1.6f * FMath::SmoothStep(0.f, 0.03f, K) * FMath::Square(1.f - K) * FMath::SmoothStep(60.f, 260.f, float(FVector::Dist(From, P.At))));
	}
	if (Age > 6.f) Destroy();
}

// ---------------------------------------------------------------- weather

AGTWeather::AGTWeather()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(RootComponent);
	Flash->SetIntensityUnits(ELightUnits::Lumens);
	Flash->SetIntensity(0.f);
	Flash->SetAttenuationRadius(16000.f);
	Flash->SetLightColor(FLinearColor(1.f, 0.60f, 0.30f));
	Flash->SetVolumetricScatteringIntensity(1.5f);
	// Without shadows it shines through his hair and turns it white.
	Flash->SetCastShadows(true);
}

void AGTWeather::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; Rain > 0.f && i < 3; ++i)
		if (UMaterialInterface* Look = Load<UMaterialInterface>(FString::Printf(TEXT("/Game/Home/Materials/MI_Rain%d"), i)))
		{
			UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
			Quiet(One);
			One->SetStaticMesh(Plane());
			One->SetMaterial(0, Look);
			One->SetupAttachment(RootComponent);
			One->RegisterComponent();
			Sheets.Add(One);
		}
	if (Embers > 0)
	{
		Sparks = NewObject<UInstancedStaticMeshComponent>(this);
		Quiet(Sparks);
		Sparks->SetStaticMesh(Plane());
		if (UMaterialInterface* Hot = Load<UMaterialInterface>(TEXT("/Game/War/Materials/MI_WarEmber"))) Sparks->SetMaterial(0, Hot);
		Sparks->SetupAttachment(RootComponent);
		Sparks->SetUsingAbsoluteLocation(true);
		Sparks->RegisterComponent();
		TArray<FTransform> Where;
		for (int32 i = 0; i < Embers; ++i) { Drift.Add(FVector4f(FMath::FRand(), FMath::FRand(), FMath::FRand(), FMath::FRand())); Where.Add(FTransform::Identity); }
		Sparks->AddInstances(Where, false, true);
	}
}

void AGTWeather::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam || IsHidden()) return;
	Time += DeltaTime;
	const FVector Eye = Cam->GetCameraLocation();
	const FRotator Look(0, Cam->GetCameraRotation().Yaw, 0);
	// Three curtains in front of the eye, so there is rain near, further and far.
	const float Far[3] = { 110.f, 420.f, 1500.f }, Wide[3] = { 4.6f, 12.f, 40.f };
	for (int32 i = 0; i < Sheets.Num(); ++i)
	{
		const FVector At = Eye + Look.Vector() * Far[i];
		Sheets[i]->SetWorldTransform(FTransform(Facing(At, FVector(Eye.X, Eye.Y, At.Z)), At, FVector(Wide[i], Wide[i], 1.f)));
		// No rain under a roof. One beam overhead is not a roof.
		const FVector Side = FVector(-Look.Vector().Y, Look.Vector().X, 0.f) * 45.f, Along = Look.Vector() * 45.f;
		int32 Dry = 0;
		FCollisionQueryParams Any(SCENE_QUERY_STAT(GTRain), true, UGameplayStatics::GetPlayerPawn(this, 0));
		for (const FVector& Off : { FVector::ZeroVector, Side, -Side, Along, -Along })
			if (FHitResult Hit; GetWorld()->LineTraceSingleByChannel(Hit, At + Off, At + Off + FVector(0, 0, 900.f), ECC_Visibility, Any)) ++Dry;
		Sheets[i]->SetVisibility(Dry < 4 && (Cover == 0 || (Cover == 1 && i == 2)));
	}
	if (Sparks) Sparks->SetVisibility(Cover < 2);
	if (Sparks && Cover < 2)
	{
		// A box of air that stays around him: what leaves on one side comes in on the other.
		constexpr float Box = 1600.f;
		for (int32 i = 0; i < Drift.Num(); ++i)
		{
			const FVector4f& D = Drift[i];
			FVector P(D.X * Box + Time * (70.f + 60.f * D.W), D.Y * Box + 60.f * FMath::Sin(Time * 0.7f + D.W * 20.f), D.Z * Box + Time * (25.f + 50.f * D.X) + 25.f * FMath::Sin(Time * 1.9f + D.Y * 30.f));
			const FVector Low = Eye - FVector(Box * 0.5f);
			for (int32 k = 0; k < 3; ++k) P[k] = Low[k] + FMath::Fmod(FMath::Fmod(P[k] - Low[k], double(Box)) + Box, double(Box));
			// Right in front of the lens a spark is a bright square, so it fades out there.
			const float Size = (0.006f + 0.014f * D.W * D.W) * FMath::SmoothStep(150.f, 320.f, float(FVector::Dist(P, Eye)));
			Sparks->UpdateInstanceTransform(i, FTransform(Facing(P, Eye), P, FVector(Size, Size * (1.f + D.X), 1.f)), true, i == Drift.Num() - 1, true);
		}
		Sparks->MarkRenderInstancesDirty();
	}
	if (FarShells <= 0.f) return;
	SinceShell += DeltaTime;
	if ((NextShell -= DeltaTime) < 0.f)
	{
		NextShell = FarShells * FMath::FRandRange(0.4f, 1.6f);
		SinceShell = 0.f;
		Boom = FMath::FRandRange(0.15f, 0.8f);
		Power = FMath::FRandRange(0.4f, 1.f);
		const float A = FMath::DegreesToRadians(Look.Yaw + FMath::FRandRange(-60.f, 60.f));
		Flash->SetWorldLocation(GetActorLocation() + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * FMath::FRandRange(6000.f, 9000.f) + FVector(0, 0, 900.f));
	}
	Flash->SetIntensity((Cover == 0 ? 4.0e6f : Cover == 1 ? 1.5e6f : 0.f) * Power * (FMath::Exp(-SinceShell * 11.f) + 0.5f * FMath::Exp(-FMath::Square((SinceShell - 0.16f) * 24.f))));
	if (Boom > 0.f && SinceShell > Boom)
	{
		Boom = -1.f;
		if (USoundBase* S = GTSound::Find(FString::Printf(TEXT("ShellFar_%d"), FMath::RandRange(0, 2)))) UGameplayStatics::PlaySound2D(this, S, 0.35f * Power, FMath::FRandRange(0.85f, 1.1f));
	}
}
