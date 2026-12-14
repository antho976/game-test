#include "GTHome.h"
#include "GTScreens.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GTHiveSubsystem.h"
#include "GTHud.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/StrongObjectPtr.h"

// ---------------------------------------------------------------- sound

namespace GTSound
{
	USoundBase* Find(const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/Home/Sounds/S_%s.S_%s"), *Name, *Name);
		return LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	}

	USoundAttenuation* Room()
	{
		static TStrongObjectPtr<USoundAttenuation> Shared;
		if (!Shared.IsValid())
		{
			Shared.Reset(NewObject<USoundAttenuation>());
			FSoundAttenuationSettings& A = Shared->Attenuation;
			A.AttenuationShapeExtents = FVector(90.f);
			A.FalloffDistance = 1400.f;
			A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
			A.dBAttenuationAtMax = -42.f;
			A.bEnableReverbSend = true;
		}
		return Shared.Get();
	}

	static const TArray<TWeakObjectPtr<USoundBase>>& Variants(const FString& Name)
	{
		static TMap<FString, TArray<TWeakObjectPtr<USoundBase>>> Cache;
		TArray<TWeakObjectPtr<USoundBase>>* Have = Cache.Find(Name);
		if (!Have || Have->ContainsByPredicate([](const TWeakObjectPtr<USoundBase>& One) { return !One.IsValid(); }))
		{
			TArray<TWeakObjectPtr<USoundBase>> Found;
			for (int32 i = 0; i < 6; ++i) if (USoundBase* One = Find(FString::Printf(TEXT("%s_%d"), *Name, i))) Found.Add(One); else break;
			Have = &Cache.Add(Name, MoveTemp(Found));
		}
		return *Have;
	}

	void Play(const UObject* World, const TCHAR* Name, const FVector& At, float Volume, float Pitch)
	{
		const TArray<TWeakObjectPtr<USoundBase>>& All = Variants(Name);
		if (All.IsEmpty() || Volume < 0.01f) return;
		if (USoundBase* One = All[FMath::RandHelper(All.Num())].Get()) UGameplayStatics::PlaySoundAtLocation(World, One, At, FMath::Min(Volume, 1.6f), Pitch * FMath::FRandRange(0.95f, 1.05f), 0.f, Room());
	}

	const TCHAR* Name(EGTSurface Surface)
	{
		static const TCHAR* const Names[] = { TEXT("Ceramic"), TEXT("Glass"), TEXT("Metal"), TEXT("Wood"), TEXT("Cloth"), TEXT("Paper"), TEXT("Plastic"), TEXT("Stone") };
		return Names[int32(Surface)];
	}
}

static const FName SoftTag(TEXT("Soft"));

// ---------------------------------------------------------------- loose objects

AGTProp::AGTProp()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("PhysicsActor"));
	Mesh->SetSimulatePhysics(true);
	Mesh->SetNotifyRigidBodyCollision(true);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->BodyInstance.bUseCCD = true;
	Mesh->BodyInstance.bStartAwake = false;
	Mesh->BodyInstance.AngularDamping = 0.6f;
	Mesh->BodyInstance.LinearDamping = 0.05f;
	Mesh->CanCharacterStepUpOn = ECB_No;
}

void AGTProp::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Mesh->SetMassOverrideInKg(NAME_None, Mass, true);
	Mesh->SetCustomPrimitiveDataFloat(0, Variant);
}

void AGTProp::BeginPlay()
{
	Super::BeginPlay();
	Mesh->SetMassOverrideInKg(NAME_None, Mass, true);
	Mesh->SetCustomPrimitiveDataFloat(0, Variant);
	Mesh->OnComponentHit.AddDynamic(this, &AGTProp::OnHit);
	AtCheckpoint = GetActorTransform();
}

bool AGTProp::CanUse(const AGTCharacter* Player) const { return !bBroken && !bHeld; }

void AGTProp::Use(AGTCharacter* Player) { Player->PickUp(this); }

void AGTProp::SetHeld(bool bNew, APawn* By)
{
	bHeld = bNew;
	Holder = By;
	if (bNew)
	{
		Mesh->WakeRigidBody();
		Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		// Otherwise the view jumps forward when the thing he carries comes between him and the camera.
		Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		// The plate he takes must not drag the pile along: it passes other loose things until it is clear of them.
		Mesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
		HeldFrom = GetWorld()->GetTimeSeconds();
		FreeAt = -1.f;
	}
	else
	{
		Mesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
		HeldFrom = -1.f;
		FreeAt = GetWorld()->GetTimeSeconds() + 0.35f;
	}
}

void AGTProp::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bBroken) return;
	if (Mesh->IsSimulatingPhysics()) Before = Mesh->GetPhysicsLinearVelocity();
	if (HeldFrom > 0.f && GetWorld()->GetTimeSeconds() > HeldFrom + 0.3f)
	{
		FCollisionQueryParams Self(SCENE_QUERY_STAT(GTClear), false, this);
		if (!GetWorld()->OverlapAnyTestByObjectType(Mesh->Bounds.Origin, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeBox(Mesh->Bounds.BoxExtent + FVector(1.f)), Self))
		{
			Mesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
			HeldFrom = -1.f;
		}
	}
	if (FreeAt > 0.f && GetWorld()->GetTimeSeconds() > FreeAt)
	{
		bCareful = false;
		// Solid to him again once it is clear of his body.
		const APawn* Body = Holder.Get();
		if (!Body || FVector::Dist2D(Body->GetActorLocation(), Mesh->Bounds.Origin) > 40.f + Mesh->Bounds.SphereRadius * 0.7f)
		{
			Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
			FreeAt = -1.f;
			Holder.Reset();
		}
	}
}

void AGTProp::OnHit(UPrimitiveComponent* Me, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit)
{
	if (bBroken || bCareful || Cast<APawn>(Other)) return;
	const AGTProp* Loose = Cast<AGTProp>(Other);
	const FVector Closing = Before - (Loose ? Loose->SpeedBefore() : FVector::ZeroVector);
	const float Into = FMath::Abs(FVector::DotProduct(Closing, Hit.ImpactNormal));
	const bool bSoft = (Other && Other->ActorHasTag(SoftTag)) || (Loose && Loose->Surface == EGTSurface::Cloth);
	const float Hard = Into * (bSoft ? 0.4f : 1.f);
	const float Now = GetWorld()->GetTimeSeconds();

	// Two things of the same weight share the blow; something heavier takes none of it.
	// What he carries is safe: brushing a chair on the way must not cost him a plate.
	if (!bHeld && BreakSpeed > 0.f && Hard * (Loose ? FMath::Clamp(Loose->Mass / Mass, 0.2f, 1.f) : 1.f) > BreakSpeed) { Break(Before * 0.35f); return; }
	if (!FragileDevice.IsNone() && Hard > 330.f)
	{
		for (TActorIterator<AGTDevice> It(GetWorld()); It; ++It) if (It->DeviceName == FragileDevice) It->Blow();
	}
	if (Into < 22.f || Now - LastSound < 0.07f) return;
	LastSound = Now;
	const float Loud = FMath::Clamp(Into / 420.f, 0.06f, 1.f);
	GTSound::Play(this, bSoft ? TEXT("Cloth") : GTSound::Name(Surface), Hit.ImpactPoint, Loud, FMath::GetMappedRangeValueClamped(FVector2D(0.1f, 6.f), FVector2D(1.1f, 0.8f), Mass));
	if (!bSoft && Into > 180.f) GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(Hit.ImpactPoint, 700.f * Loud);
}

void AGTProp::Shot(const FVector& At, const FVector& Direction, float Speed)
{
	if (bBroken) return;
	if (BreakSpeed > 0.f && Speed > BreakSpeed) { Break(Direction * Speed * 0.3f); return; }
	Mesh->AddImpulseAtLocation(Direction * FMath::Min(Speed * 0.5f, 600.f) * Mass, At);
}

void AGTProp::Break(FVector Direction)
{
	if (bBroken || Shards.IsEmpty()) return;
	bBroken = true;
	if (bHeld) if (AGTCharacter* Player = Cast<AGTCharacter>(Holder.Get())) Player->DropHeld(false);
	const FTransform At = Mesh->GetComponentTransform();
	const FVector Spin = Mesh->GetPhysicsAngularVelocityInRadians();
	Mesh->SetSimulatePhysics(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetVisibility(false);
	// What was in it goes with it.
	TArray<AActor*> Inside;
	GetAttachedActors(Inside);
	for (AActor* One : Inside) One->SetActorHiddenInGame(true);
	const FVector Middle = Mesh->Bounds.Origin;
	for (const FGTShard& One : Shards)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
		Piece->LightingChannels = Mesh->LightingChannels;
		Piece->SetStaticMesh(One.Mesh);
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetWorldTransform(FTransform(At.GetRotation(), At.TransformPosition(One.At)));
		Piece->SetCollisionProfileName(TEXT("PhysicsActor"));
		Piece->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Piece->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Piece->SetCanEverAffectNavigation(false);
		Piece->BodyInstance.bUseCCD = true;
		Piece->BodyInstance.AngularDamping = 1.2f;
		Piece->RegisterComponent();
		Piece->SetMassOverrideInKg(NAME_None, FMath::Max(0.015f, Mass / Shards.Num()), true);
		Piece->SetSimulatePhysics(true);
		const FVector Out = (Piece->GetComponentLocation() - Middle).GetSafeNormal();
		Piece->SetPhysicsLinearVelocity(Direction + Out * FMath::FRandRange(40.f, 130.f) + FVector(0, 0, FMath::FRandRange(0.f, 70.f)) + FVector::CrossProduct(Spin, Piece->GetComponentLocation() - Middle));
		Piece->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * FMath::FRandRange(100.f, 700.f));
		Pieces.Add(Piece);
	}
	GTSound::Play(this, Surface == EGTSurface::Glass ? TEXT("GlassBreak") : TEXT("CeramicBreak"), Middle, 1.f);
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(Middle, 1100.f);
}

void AGTProp::Mend()
{
	for (UStaticMeshComponent* Piece : Pieces) if (Piece) Piece->DestroyComponent();
	Pieces.Reset();
	bBroken = false;
	TArray<AActor*> Inside;
	GetAttachedActors(Inside);
	for (AActor* One : Inside) One->SetActorHiddenInGame(false);
	Mesh->SetVisibility(true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetSimulatePhysics(true);
}

void AGTProp::SaveCheckpoint()
{
	AtCheckpoint = GetActorTransform();
	bBrokenAtCheckpoint = bBroken;
}

void AGTProp::RestoreCheckpoint()
{
	if (bBrokenAtCheckpoint) return;
	// Out of his hand first, or it is let go of later, far from where he is.
	if (bHeld) if (AGTCharacter* Player = Cast<AGTCharacter>(Holder.Get())) Player->DropHeld(false);
	if (bBroken) Mend();
	SetActorTransform(AtCheckpoint, false, nullptr, ETeleportType::ResetPhysics);
	Mesh->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Mesh->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
}

// ---------------------------------------------------------------- doors and drawers

AGTHinge::AGTHinge()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->CanCharacterStepUpOn = ECB_No;
}

void AGTHinge::BeginPlay()
{
	Super::BeginPlay();
	Closed = GetActorTransform();
}

FString AGTHinge::Prompt(const AGTCharacter* Player) const
{
	return FString::Printf(TEXT("%s %s"), Opened() > 0.5f ? TEXT("CLOSE") : TEXT("OPEN"), *Label);
}

FVector AGTHinge::FocusPoint() const { return GetActorTransform().TransformPosition(Handle); }
float AGTHinge::Radius() const { return FMath::Max(8.f, FVector::VectorPlaneProject(Handle, Axis.GetSafeNormal()).Size()); }

FTransform AGTHinge::PlaceFor(float Value) const
{
	const FVector Along = Closed.GetRotation().RotateVector(Axis.GetSafeNormal());
	if (bSlides) return FTransform(Closed.GetRotation(), Closed.GetLocation() + Along * Value, Closed.GetScale3D());
	return FTransform(FQuat(Along, FMath::DegreesToRadians(Value)) * Closed.GetRotation(), Closed.GetLocation(), Closed.GetScale3D());
}

FVector AGTHinge::HandleDirection() const
{
	const FVector Along = Closed.GetRotation().RotateVector(Axis.GetSafeNormal());
	const FVector Way = bSlides ? Along : FVector::CrossProduct(Along, FocusPoint() - GetActorLocation()).GetSafeNormal();
	return Way * FMath::Sign(Open);
}

void AGTHinge::Rattle()
{
	Shake = 0.4f;
	GTSound::Play(this, TEXT("DoorLocked"), FocusPoint());
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->Notify(TEXT("LOCKED"));
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(FocusPoint(), 220.f);
}

void AGTHinge::Tap(AGTCharacter* Player)
{
	if (bLocked) { Rattle(); return; }
	Target = Opened() > 0.5f ? 0.f : Open;
	bHasTarget = true;
	Blocked = 0.f;
}

void AGTHinge::Drag(float Centimetres, float DeltaTime)
{
	if (bLocked) { if (FMath::Abs(Centimetres) > 1.f && Shake <= 0.f) Rattle(); return; }
	bHasTarget = false;
	const float Units = bSlides ? Centimetres : FMath::RadiansToDegrees(Centimetres / Radius());
	const float Want = FMath::Clamp(Units / FMath::Max(DeltaTime, 0.001f), -260.f, 260.f) * FMath::Sign(Open);
	Rate = FMath::FInterpTo(Rate, Want, DeltaTime, 13.f / Weight);
}

void AGTHinge::Push(const FVector& At, const FVector& Velocity)
{
	if (bLocked || (bLatched && Turned == 0.f)) return;
	const FVector Along = Closed.GetRotation().RotateVector(Axis.GetSafeNormal());
	const FVector Arm = At - GetActorLocation();
	const FVector Way = bSlides ? Along : FVector::CrossProduct(Along, Arm);
	const float Far = FMath::Max(12.f, Way.Size());
	const float Give = bSlides ? FVector::DotProduct(Along, Velocity) : FMath::RadiansToDegrees(FVector::DotProduct(Way / Far, Velocity) / Far);
	if (FMath::Abs(Give) < 4.f) return;
	bHasTarget = false;
	if (Give * Rate < 0.f || FMath::Abs(Give) > FMath::Abs(Rate)) Rate = FMath::Lerp(Rate, FMath::Clamp(Give, -240.f, 240.f), 1.f / (1.f + Weight * 0.6f));
}

void AGTHinge::NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
	if (const ACharacter* Body = Cast<ACharacter>(Other)) Push(HitLocation, Body->GetVelocity().GetClampedToMaxSize2D(320.f));
}

void AGTHinge::RestoreCheckpoint()
{
	Turned = AtCheckpoint;
	Rate = 0.f;
	bHasTarget = false;
	bLatched = Turned == 0.f;
	SetActorTransform(PlaceFor(Turned), false, nullptr, ETeleportType::TeleportPhysics);
}

void AGTHinge::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Shake > 0.f)
	{
		Shake = FMath::Max(0.f, Shake - DeltaTime);
		SetActorTransform(PlaceFor(FMath::Sin(Shake * 70.f) * Shake * (bSlides ? 0.5f : 1.1f)));
		return;
	}
	if (Turned == 0.f && Rate == 0.f && !bHasTarget) return;

	const float Full = FMath::Abs(Open);
	if (bHasTarget && !bGrabbed)
	{
		// A hand's push: quick to start, easing into the stop.
		const float Stiff = 34.f / Weight, Damp = 2.f * FMath::Sqrt(Stiff) * 0.95f;
		Rate += (Stiff * (Target - Turned) - Damp * Rate) * DeltaTime;
		Rate = FMath::Clamp(Rate, -Full * 1.9f, Full * 1.9f);
		if (FMath::Abs(Target - Turned) < Full * 0.012f && FMath::Abs(Rate) < Full * 0.1f) bHasTarget = false;
	}
	else Rate *= FMath::Exp(-(bGrabbed ? 7.f : 1.5f / Weight) * DeltaTime);

	const float Was = Turned;
	float New = Turned + Rate * DeltaTime;
	const float Low = FMath::Min(0.f, Open), High = FMath::Max(0.f, Open);
	if (New <= Low || New >= High)
	{
		New = FMath::Clamp(New, Low, High);
		const bool bShut = New == 0.f;
		const float Hard = FMath::Abs(Rate) / Full;
		if (bShut && !bLatched)
		{
			bLatched = true;
			GTSound::Play(this, *(Sound + TEXT("Close")), FocusPoint(), FMath::Clamp(0.35f + Hard * 0.5f, 0.35f, 1.3f));
			if (Hard > 1.f) GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(FocusPoint(), Noise * 4.f);
		}
		else if (!bShut && Hard > 0.35f) GTSound::Play(this, TEXT("Wood"), FocusPoint(), Hard * 0.25f, 0.8f);
		Rate = bShut ? 0.f : -Rate * 0.16f;
	}

	// Close enough, and not being moved: the catch pulls it in.
	if (!bHasTarget && !bGrabbed && New != 0.f && FMath::Abs(New) < Full * 0.03f && Rate * Open <= 0.f) { Target = 0.f; bHasTarget = true; }

	if (New != Turned)
	{
		const FTransform Next = PlaceFor(New);
		TArray<FOverlapResult> Bodies;
		FComponentQueryParams Params(SCENE_QUERY_STAT(GTHinge), this);
		if (GetWorld()->ComponentOverlapMulti(Bodies, Mesh, Next.GetLocation(), Next.GetRotation(), Params, FCollisionObjectQueryParams(ECC_Pawn)))
		{
			// Someone is standing in the way. It stops against them, and gives up if they stay.
			Blocked += DeltaTime;
			Rate *= -0.1f;
			if (Blocked > 0.6f) bHasTarget = false;
		}
		else
		{
			if (bLatched && New != 0.f)
			{
				bLatched = false;
				GTSound::Play(this, *(Sound + TEXT("Open")), FocusPoint(), 0.8f);
				GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(FocusPoint(), Noise);
			}
			Turned = New;
			SetActorTransform(Next);
		}
	}
	if (FMath::Abs(Rate) < 0.05f && !bHasTarget) Rate = 0.f;

	if (!OpenDevice.IsNone())
	{
		const float Crack = Full * 0.05f;
		if ((FMath::Abs(Was) > Crack) != (FMath::Abs(Turned) > Crack)) AGTDevice::Set(this, OpenDevice, FMath::Abs(Turned) > Crack);
	}
}

// ---------------------------------------------------------------- power

AGTDevice::AGTDevice()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCanEverAffectNavigation(false);
	Extra = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Extra"));
	Extra->SetupAttachment(Mesh);
	Extra->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Extra->SetCanEverAffectNavigation(false);
	Extra->SetCastShadow(false);
	Point = CreateDefaultSubobject<UPointLightComponent>(TEXT("Point"));
	Spot = CreateDefaultSubobject<USpotLightComponent>(TEXT("Spot"));
	Rect = CreateDefaultSubobject<URectLightComponent>(TEXT("Rect"));
	for (ULocalLightComponent* Light : { static_cast<ULocalLightComponent*>(Point.Get()), static_cast<ULocalLightComponent*>(Spot.Get()), static_cast<ULocalLightComponent*>(Rect.Get()) })
	{
		Light->SetupAttachment(Mesh);
		Light->SetVisibility(false);
		Light->IntensityUnits = ELightUnits::Lumens;
		Light->bUseTemperature = true;
	}
}

void AGTDevice::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Shown = bOn ? 1.f : 0.f;
	Show();
}

void AGTDevice::BeginPlay()
{
	Super::BeginPlay();
	// Every material with a Glow setting, on this and on what it is part of, follows the power.
	TArray<UStaticMeshComponent*> All;
	GetComponents(All);
	if (const AActor* Parent = GetAttachParentActor()) { TArray<UStaticMeshComponent*> More; Parent->GetComponents(More); All.Append(More); }
	for (UStaticMeshComponent* One : All)
	{
		for (int32 i = 0; i < One->GetNumMaterials(); ++i)
		{
			UMaterialInterface* Material = One->GetMaterial(i);
			float Value = 0.f;
			if (Material && Material->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Glow")), Value)) Glows.Add(One->CreateDynamicMaterialInstance(i, Material));
		}
	}
	if (!Hum.IsEmpty())
	{
		if (USoundBase* Loop = GTSound::Find(Hum))
		{
			Humming = UGameplayStatics::SpawnSoundAttached(Loop, RootComponent, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.001f, 1.f, 0.f, GTSound::Room(), nullptr, false);
		}
	}
	const bool bRun = bOn && (bOwnPower || MainPower(this));
	bWasRunning = bRun;
	Warm = Shown = bRun ? 1.f : 0.f;
	Since = 100.f;
	Show();
}

bool AGTDevice::MainPower(const UObject* World)
{
	// Every device asks this every frame, so the one that has the answer is remembered.
	static TWeakObjectPtr<AGTDevice> Main;
	if (const AGTDevice* Known = Main.Get(); Known && Known->GetWorld() == World->GetWorld()) return Known->bOn;
	for (TActorIterator<AGTDevice> It(World->GetWorld()); It; ++It) if (It->DeviceName == TEXT("MAIN")) { Main = *It; return It->bOn; }
	return true;
}

void AGTDevice::Set(const UObject* World, FName Name, bool bNew)
{
	for (TActorIterator<AGTDevice> It(World->GetWorld()); It; ++It) if (It->DeviceName == Name) It->bOn = bNew;
}

bool AGTDevice::IsOn(const UObject* World, FName Name)
{
	for (TActorIterator<AGTDevice> It(World->GetWorld()); It; ++It) if (It->DeviceName == Name) return It->bOn;
	return false;
}

void AGTDevice::Toggle(const UObject* World, FName Name) { Set(World, Name, !IsOn(World, Name)); }

void AGTDevice::Use(AGTCharacter* Player)
{
	bOn = !bOn;
	GTSound::Play(this, TEXT("Switch"), FocusPoint(), 0.7f);
}

void AGTDevice::Shot(const FVector& At, const FVector& Direction, float Speed) { if (Speed > 400.f) Blow(); }

void AGTDevice::Blow()
{
	if (bDead || Glow == EGTGlow::Coil) return;
	bDead = true;
	GTSound::Play(this, TEXT("BulbPop"), Extra->Bounds.Origin);
}

void AGTDevice::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const bool bRun = bOn && !bDead && (bOwnPower || DeviceName == TEXT("MAIN") || MainPower(this));
	if (bRun != bWasRunning) { bWasRunning = bRun; Since = 0.f; }
	Since += DeltaTime;
	const float Want = bRun ? 1.f : 0.f;
	float Level = Want;
	switch (Glow)
	{
	case EGTGlow::Led: Warm = FMath::FInterpConstantTo(Warm, Want, DeltaTime, 14.f); Level = Warm; break;
	case EGTGlow::Filament: Warm = FMath::FInterpTo(Warm, Want, DeltaTime, bRun ? 16.f : 9.f); Level = Warm * Warm; break;
	case EGTGlow::Coil: Warm = FMath::FInterpTo(Warm, Want, DeltaTime, bRun ? 0.45f : 0.3f); Level = Warm * Warm; break;
	case EGTGlow::Screen: Warm = FMath::FInterpTo(Warm, Want, DeltaTime, bRun ? 4.f : 22.f); Level = Warm; break;
	case EGTGlow::Tube:
		Warm = FMath::FInterpTo(Warm, Want, DeltaTime, bRun ? 5.f : 20.f);
		// Strikes a few times before it catches, and stutters now and then when it is old.
		Level = Warm;
		if (bRun && Since < 1.1f) Level *= FMath::PerlinNoise1D(Since * 19.f) > 0.05f ? 1.f : 0.06f;
		else if (bRun) { const float T = GetWorld()->GetTimeSeconds(); if (FMath::PerlinNoise1D(T * 0.37f + 5.f) > 0.42f && FMath::PerlinNoise1D(T * 23.f) > 0.1f) Level *= 0.35f; }
		break;
	}
	Level *= Dim;
	if (Humming)
	{
		const bool bPlay = bRun || Level > 0.02f;
		// The set plays the programme, from wherever it has got to, and nothing while the city has the screen.
		const UGTBroadcast* Air = Glow == EGTGlow::Screen ? UGTBroadcast::Get(this) : nullptr;
		if (bPlay && !Humming->IsPlaying()) Humming->Play(Air ? FMath::Fmod(Air->TeleTime(), GTScreens::TeleSeconds) : FMath::FRand() * 2.f);
		const float Volume = Air && !Air->TeleShown() ? 0.f : HumVolume;
		if (bPlay) Humming->SetVolumeMultiplier(FMath::Max(0.001f, Volume * FMath::Max(Level, Glow == EGTGlow::Coil ? Want * 0.25f : 0.f)));
		else if (Humming->IsPlaying()) Humming->FadeOut(0.15f, 0.f);
	}
	if (Glow == EGTGlow::Screen && Level > 0.002f)
	{
		// What is on the screen is what falls into the room.
		if (const UGTBroadcast* Air = UGTBroadcast::Get(this))
		{
			const FLinearColor Now = Air->Light();
			Rect->SetUseTemperature(false);
			Rect->SetLightColor(FLinearColor(Now.R, Now.G, Now.B));
			Shown = Level;
			Show();
			Rect->SetIntensity(RectPower * Level * Now.A * 4.f);
			return;
		}
	}
	if (FMath::IsNearlyEqual(Level, Shown, 0.0004f)) return;
	Shown = Level;
	Show();
}

void AGTDevice::Show()
{
	auto Put = [this](ULocalLightComponent* Light, float Power)
	{
		const bool bLit = Power > 0.f && Shown > 0.002f;
		if (Light->GetVisibleFlag() != bLit) Light->SetVisibility(bLit);
		if (bLit) Light->SetIntensity(Power * Shown);
	};
	Put(Point, PointPower); Put(Spot, SpotPower); Put(Rect, RectPower);
	for (UMaterialInstanceDynamic* One : Glows) if (One) One->SetScalarParameterValue(TEXT("Glow"), Shown);
}

// ---------------------------------------------------------------- the lamp over the table

AGTPendant::AGTPendant()
{
	Glow = EGTGlow::Filament;
	Label = TEXT("PULL CORD");
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Mesh->SetNotifyRigidBodyCollision(true);
	Spot->SetRelativeRotation(FRotator(-90, 0, 0));
}

void AGTPendant::BeginPlay()
{
	Super::BeginPlay();
	Mesh->OnComponentHit.AddDynamic(this, &AGTPendant::OnHit);
}

FVector AGTPendant::FocusPoint() const { return GetActorTransform().TransformPosition(FVector(10, -6, -Length - 23.f)); }

void AGTPendant::Use(AGTCharacter* Player)
{
	Super::Use(Player);
	Nudge((Player->GetActorLocation() - FocusPoint()).GetSafeNormal2D() * 16.f);
}

void AGTPendant::OnHit(UPrimitiveComponent* Me, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit)
{
	if (const AGTProp* Loose = Cast<AGTProp>(Other))
	{
		const FVector V = Loose->SpeedBefore();
		if (V.Size() < 30.f) return;
		Nudge(V * FMath::Clamp(Loose->Mass / 1.4f, 0.05f, 0.8f));
		GTSound::Play(this, TEXT("Metal"), Hit.ImpactPoint, V.Size() / 700.f, 1.2f);
		if (V.Size() > 520.f) Blow();
	}
}

void AGTPendant::Shot(const FVector& At, const FVector& Direction, float Speed)
{
	Nudge(Direction * FMath::Min(Speed * 0.35f, 260.f));
	GTSound::Play(this, TEXT("Metal"), At, 0.8f, 1.2f);
	if (Speed > 900.f) Blow();
}

void AGTPendant::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// His head and shoulders move it out of the way.
	const FVector Bob = GetActorTransform().TransformPosition(FVector(0, 0, -Length));
	if (const ACharacter* Body = UGameplayStatics::GetPlayerCharacter(this, 0))
	{
		const FVector From = Bob - Body->GetActorLocation();
		const float Top = Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const float Gap = From.Size2D() - 19.f - 24.f;
		if (Gap < 0.f && From.Z - 16.f < Top && From.Z > -Top) Swing += FVector2D(From.GetSafeNormal2D()) * (-Gap * 1.4f + FMath::Max(0.f, float(FVector::DotProduct(Body->GetVelocity(), From.GetSafeNormal2D()))) * 0.5f) / Length * DeltaTime * 14.f;
	}
	const float T = GetWorld()->GetTimeSeconds(), G = 980.f / Length;
	const FVector2D Draught(FMath::PerlinNoise1D(T * 0.6f) * 0.028f, FMath::PerlinNoise1D(T * 0.5f + 30.f) * 0.028f);
	for (int32 i = 0; i < 2; ++i)
	{
		const float H = DeltaTime * 0.5f;
		Swing += (-G * FVector2D(FMath::Sin(Lean.X), FMath::Sin(Lean.Y)) - Swing * 0.42f + Draught) * H;
		Lean += Swing * H;
	}
	const float Most = 0.95f;
	if (Lean.Size() > Most) { Lean = Lean.GetSafeNormal() * Most; Swing *= 0.4f; }
	const float Angle = Lean.Size();
	SetActorRotation((Angle < 1e-5f ? FQuat::Identity : FQuat(FVector(Lean.Y, -Lean.X, 0) / Angle, Angle)) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Turned)));
}

// ---------------------------------------------------------------- switches

AGTSwitch::AGTSwitch()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Mesh->SetCanEverAffectNavigation(false);
}

void AGTSwitch::BeginPlay()
{
	Super::BeginPlay();
	Rest = GetActorQuat();
	Thrown = AGTDevice::IsOn(this, DeviceName) ? 1.f : 0.f;
}

bool AGTSwitch::CanUse(const AGTCharacter* Player) const { return !Behind || Behind->Opened() > 0.35f; }

void AGTSwitch::Use(AGTCharacter* Player)
{
	AGTDevice::Toggle(this, DeviceName);
	GTSound::Play(this, *Sound, GetActorLocation(), 0.8f);
}

void AGTSwitch::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Want = AGTDevice::IsOn(this, DeviceName) ? 1.f : 0.f;
	if (Thrown == Want && GetGameTimeSinceCreation() > 0.5f) return;
	Thrown = FMath::FInterpConstantTo(Thrown, Want, DeltaTime, 9.f);
	SetActorRotation(Rest * FQuat::Slerp(FQuat::Identity, OnTurn.Quaternion(), Thrown));
}

// ---------------------------------------------------------------- water

AGTWater::AGTWater()
{
	bOn = false;
	bOwnPower = true;
	Pool = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pool"));
	Pool->SetupAttachment(Mesh);
	Pool->SetUsingAbsoluteScale(true);
	Pool->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pool->SetCastShadow(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
}

void AGTWater::BeginPlay()
{
	Super::BeginPlay();
	PoolAt = Pool->GetComponentLocation();
	Mesh->SetVisibility(false);
	Pool->SetVisibility(false);
}

void AGTWater::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// The stream thickens as it opens, and the bowl fills faster than it drains.
	const float Flow = Level();
	const bool bRuns = Flow > 0.03f;
	if (Mesh->GetVisibleFlag() != bRuns) Mesh->SetVisibility(bRuns);
	if (bRuns) SetActorScale3D(FVector(0.35f + 0.65f * Flow, 0.35f + 0.65f * Flow, FMath::Min(1.f, Since * 5.f + 0.1f)));
	Full = FMath::Clamp(Full + (bOn ? DeltaTime / 26.f : -DeltaTime / 14.f), 0.f, 1.f);
	const bool bWet = Full > 0.015f;
	if (Pool->GetVisibleFlag() != bWet) Pool->SetVisibility(bWet);
	if (bWet) Pool->SetWorldLocation(PoolAt + FVector(0, 0, Rise * FMath::Pow(Full, 0.8f)));
}

// ---------------------------------------------------------------- outside

AGTTrain::AGTTrain()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Sweep = CreateDefaultSubobject<USpotLightComponent>(TEXT("Sweep"));
	Sweep->SetupAttachment(Mesh);
	Sweep->SetUsingAbsoluteLocation(true);
	Sweep->SetUsingAbsoluteRotation(true);
	Sweep->SetMobility(EComponentMobility::Movable);
	Sweep->SetVisibility(false);
}

void AGTTrain::BeginPlay()
{
	Super::BeginPlay();
	Start = GetActorLocation();
	SweepAt = Sweep->GetComponentLocation();
	SetActorHiddenInGame(true);
}

void AGTTrain::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float T = GetWorld()->GetTimeSeconds() - First;
	const float K = T < 0.f ? 2.f : FMath::Fmod(T, Every) / Seconds;
	const bool bHere = K <= 1.f;
	if (IsHidden() == bHere) SetActorHiddenInGame(!bHere);
	const bool bLit = bHere && SweepPower > 0.f && K > 0.3f && K < 0.7f;
	if (Sweep->GetVisibleFlag() != bLit) Sweep->SetVisibility(bLit);
	if (!bHere) { bSounded = false; return; }
	SetActorLocation(Start + Run * K);
	if (!bSounded) { bSounded = true; GTSound::Play(this, TEXT("Train"), SweepAt, 1.f); }
	if (!bLit) return;
	// Window after window passes, so the light stutters as it slides along the wall.
	const float P = (K - 0.3f) / 0.4f;
	Sweep->SetWorldLocation(SweepAt + Run.GetSafeNormal() * FMath::Lerp(-430.f, 430.f, P));
	const FVector Into = SweepAt + FVector(-750, 0, 215) - Sweep->GetComponentLocation();
	Sweep->SetWorldRotation(Into.Rotation());
	const float Cars = 0.55f + 0.45f * FMath::Clamp(FMath::Sin(P * 88.f) * 2.5f, -1.f, 1.f);
	Sweep->SetIntensity(SweepPower * FMath::Sin(P * PI) * Cars);
}

AGTAmbience::AGTAmbience()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AGTAmbience::BeginPlay()
{
	Super::BeginPlay();
	USoundBase* Loop = GTSound::Find(Sound);
	if (!Loop) return;
	// Its own part, so that it stops and goes on with the place it belongs to.
	if (bEverywhere)
	{
		UAudioComponent* Bed = NewObject<UAudioComponent>(this);
		Bed->SetupAttachment(RootComponent);
		Bed->bAllowSpatialization = false;
		Bed->bIsUISound = false;
		Bed->SetSound(Loop);
		Bed->SetVolumeMultiplier(Volume);
		Bed->RegisterComponent();
		Bed->Play();
	}
	else UGameplayStatics::SpawnSoundAttached(Loop, RootComponent, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Volume, 1.f, 0.f, GTSound::Room());
}

// ---------------------------------------------------------------- steam

AGTSteam::AGTSteam()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the camera has moved, or it faces the last picture's camera for one picture after a cut.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AGTSteam::BeginPlay()
{
	Super::BeginPlay();
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	const FString Path = Look.IsEmpty() ? FString(TEXT("/Game/Home/Materials/MI_Steam.MI_Steam")) : FString::Printf(TEXT("/Game/%s/Materials/%s.%s"), Look.StartsWith(TEXT("MI_War")) ? TEXT("War") : TEXT("After"), *Look, *Look);
	UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (Mat) for (int32 i = 0; i < Puffs; ++i)
	{
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		One->SetMobility(EComponentMobility::Movable);
		One->SetupAttachment(RootComponent);
		One->RegisterComponent();
		One->SetStaticMesh(Plane);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetCastShadow(false);
		One->bAffectDistanceFieldLighting = false;
		UMaterialInstanceDynamic* Own = One->CreateDynamicMaterialInstance(0, Mat);
		Own->SetScalarParameterValue(TEXT("Seed"), i * 0.37f + FMath::FRand());
		Clouds.Add(One);
		Looks.Add(Own);
	}
	if (Lid) LidAt = Lid->GetActorTransform();
	if (!Sound.IsEmpty()) if (USoundBase* Loop = GTSound::Find(Sound)) Boiling = UGameplayStatics::SpawnSoundAttached(Loop, RootComponent, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.001f, 1.f, 0.f, GTSound::Room(), nullptr, false);
	Heat = Needs.IsNone() || AGTDevice::IsOn(this, Needs) ? 1.f : 0.f;
}

void AGTSteam::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// A full pot takes its time, both ways.
	const bool bHot = Needs.IsNone() || AGTDevice::IsOn(this, Needs);
	Heat = FMath::FInterpConstantTo(Heat, bHot ? 1.f : 0.f, DeltaTime, 1.f / 14.f);
	Time += DeltaTime;
	if (Boiling) Boiling->SetVolumeMultiplier(FMath::Max(0.001f, Volume * Heat));
	if (Lid)
	{
		// It lifts a little on the steam and drops again, in fits.
		const float Fit = FMath::Max(0.f, FMath::PerlinNoise1D(Time * 0.55f) + 0.15f) * Heat, Tap = FMath::Abs(FMath::Sin(Time * 21.f + 3.f * FMath::PerlinNoise1D(Time * 4.f)));
		Lid->SetActorLocationAndRotation(LidAt.GetLocation() + FVector(0, 0, 0.22f * Fit * Tap), (FQuat(FVector(0.8f, 0.6f, 0.f), FMath::DegreesToRadians(1.1f * Fit * Tap)) * LidAt.GetRotation()));
	}
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	// Nothing to turn towards the eye while he is in another place: the war alone has 17 of these.
	if (!Eye || Clouds.IsEmpty() || IsHidden()) return;
	const FVector From = Eye->GetCameraLocation();
	const bool bLit = Lamp.IsNone() || AGTDevice::IsOn(this, Lamp);
	for (int32 i = 0; i < Clouds.Num(); ++i)
	{
		const float Turn = Time / Life + float(i) / Clouds.Num(), K = FMath::Frac(Turn);
		const int32 Lap = FMath::FloorToInt(Turn);
		const float A = FMath::Frac(Lap * 0.618f + i * 0.37f) * UE_TWO_PI, Out = Mouth * 0.55f * FMath::Frac(Lap * 0.37f + i * 0.71f);
		// Up, slower and wider as it goes, and the air of the room bends it.
		const FVector Drift(FMath::PerlinNoise1D(Time * 0.31f + i * 0.4f) * 9.f * K, FMath::PerlinNoise1D(Time * 0.27f + i * 0.4f + 40.f) * 9.f * K + 3.f * K * K, 0.f);
		const FVector At = GetActorLocation() + (FVector(FMath::Cos(A) * Out, FMath::Sin(A) * Out, Height * (1.f - FMath::Square(1.f - K) * 0.55f - 0.45f * (1.f - K))) + Drift);
		const float Wide = Mouth * FMath::Lerp(0.9f, 2.9f, FMath::Pow(K, 0.7f));
		const FVector To = (From - At).GetSafeNormal();
		// The plane lies flat, so its up has to point at the eye; it keeps the same side up while he walks round it.
		const FQuat Face = FRotationMatrix::MakeFromZY(To, FVector::UpVector).ToQuat();
		Clouds[i]->SetWorldTransform(FTransform(Face, At, FVector(Wide / 100.f, Wide * 1.25f / 100.f, 1.f)));
		// Not in his face: it thins out when he leans in.
		const float Near = FMath::SmoothStep(FMath::Max(12.f, Wide * 0.25f), FMath::Max(45.f, Wide * 0.9f), float(FVector::Dist(From, At)));
		Looks[i]->SetScalarParameterValue(TEXT("Lift"), bLit ? Catches : 0.f);
		Looks[i]->SetScalarParameterValue(TEXT("Amount"), Strength * Heat * Near * FMath::SmoothStep(0.f, 0.18f, K) * FMath::Square(1.f - K));
	}
}

// ---------------------------------------------------------------- the clock on the wall

AGTClock::AGTClock()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	for (TObjectPtr<UStaticMeshComponent>* One : { &Hour, &Minute, &Second })
	{
		*One = CreateDefaultSubobject<UStaticMeshComponent>(One == &Hour ? TEXT("Hour") : One == &Minute ? TEXT("Minute") : TEXT("Second"));
		(*One)->SetupAttachment(RootComponent);
		(*One)->SetMobility(EComponentMobility::Movable);
		(*One)->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void AGTClock::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UGTBroadcast* Air = UGTBroadcast::Get(this);
	if (!Air) return;
	const double Now = 21.0 * 3600.0 - Air->ToNine();
	const int32 Whole = FMath::FloorToInt(Now);
	// The second hand jumps, and shivers where it lands.
	const float Since = float(Now - Whole), Shiver = 1.6f * FMath::Exp(-Since * 16.f) * FMath::Cos(Since * 70.f);
	Second->SetRelativeRotation(FRotator(Sense * ((Whole % 60) * 6.f + Shiver), 0, 0));
	Minute->SetRelativeRotation(FRotator(Sense * float(FMath::Fmod(Now / 60.0, 60.0) * 6.0), 0, 0));
	Hour->SetRelativeRotation(FRotator(Sense * float(FMath::Fmod(Now / 3600.0, 12.0) * 30.0), 0, 0));
	if (Whole != Last) { if (Last >= 0) GTSound::Play(this, TEXT("Tick"), GetActorLocation(), 0.16f); Last = Whole; }
}
