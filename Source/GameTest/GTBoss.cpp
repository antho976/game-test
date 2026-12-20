#include "GTBoss.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "GTHome.h"
#include "GTTypes.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

static TAutoConsoleVariable<int32> CVarBossRobot(TEXT("gt.BossRobot"), 0, TEXT("Who plays the boss fight. 0: the player. 1: a robot that only dodges, at the tell. 2: one that dodges and shoots in the openings. 3: one that only shoots."));
static TAutoConsoleVariable<int32> CVarBossFights(TEXT("gt.BossFights"), 0, TEXT("After this many fights the game says how they went and quits. 0: never."));

// Times from the start of the tell. The same numbers as Art/Boss/attacks.json, which dodge_check.py reads.
const FGTBossMove AGTLamplighter::Moves[6] = {
	{ TEXT("sweep"), 3, { 1.0f, 0.f }, 0.12f, 1.2f, 30.f, FLinearColor(1.f, 0.45f, 0.12f) },
	{ TEXT("slam"), 1, { 1.1f, 0.f }, 0.10f, 1.6f, 40.f, FLinearColor(1.f, 0.96f, 0.9f) },
	{ TEXT("thrown lamp"), 1, { 1.2f, 0.f }, 0.10f, 2.0f, 15.f, FLinearColor(1.f, 0.7f, 0.35f) },
	{ TEXT("two sweeps"), 2, { 1.0f, 1.8f }, 0.12f, 1.4f, 30.f, FLinearColor(1.f, 0.4f, 0.1f) },
	{ TEXT("lunge"), 2, { 0.9f, 0.f }, 0.15f, 1.5f, 35.f, FLinearColor(1.f, 0.5f, 0.15f) },
	{ TEXT("lunge out of the dark"), 2, { 1.3f, 0.f }, 0.15f, 2.0f, 35.f, FLinearColor(1.f, 0.5f, 0.15f) },
};

namespace
{
	const FVector LampHome(500.f, 0.f, -22.f);
	constexpr float SweepReach = 550.f, SlamLong = 500.f, SlamWide = 50.f, Splash = 150.f, FireRound = 150.f, LungeReach = 150.f, EliasRound = 35.f;
	constexpr float PhaseTwoAt = AGTLamplighter::FullHealth * 0.5f;

	UStaticMesh* Shape(const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"), Name, Name)); }
	UMaterialInterface* Grey() { return LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")); }
	UMaterialInstanceDynamic* Tint(UObject* Outer, const FLinearColor& Color)
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Grey(), Outer);
		M->SetVectorParameterValue(TEXT("Color"), Color);
		return M;
	}
	/** Shots and blades find it; bodies walk through it, the capsule stops them. */
	void Hittable(UPrimitiveComponent* C, bool bYes)
	{
		C->SetCollisionEnabled(bYes ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		if (bYes) { C->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Block); C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block); }
		C->SetCanEverAffectNavigation(false);
	}
	float Smooth(float A, float B, float X) { return FMath::SmoothStep(A, B, X); }
}

// ---------------------------------------------------------------- the Lamplighter

AGTLamplighter::AGTLamplighter()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->InitCapsuleSize(55.f, 150.f);
	Body->SetCollisionProfileName(TEXT("Pawn"));
	Body->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Body;
	Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetupAttachment(Body);
	Frame->SetRelativeLocation(FVector(0, 0, -40));
	auto Part = [this](const TCHAR* Name, const TCHAR* Kind, USceneComponent* On, const FVector& At, const FVector& Size, const FRotator& Turned, bool bHit)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(On);
		C->SetStaticMesh(Shape(Kind));
		C->SetRelativeLocation(At);
		C->SetRelativeRotation(Turned);
		C->SetRelativeScale3D(Size);
		Hittable(C, bHit);
		return C;
	};
	// About 3.2 m: legs to 1.1 m, a narrow chest to 2.7 m, the head above. A grey stand-in until the body is grown.
	LegLeft = Part(TEXT("LegLeft"), TEXT("Cylinder"), Body, FVector(0, -18, -95), FVector(0.22f, 0.22f, 1.1f), FRotator::ZeroRotator, true);
	LegRight = Part(TEXT("LegRight"), TEXT("Cylinder"), Body, FVector(0, 18, -95), FVector(0.22f, 0.22f, 1.1f), FRotator::ZeroRotator, true);
	Torso = Part(TEXT("Torso"), TEXT("Cylinder"), Frame, FVector(0, 0, 80), FVector(0.5f, 0.7f, 1.6f), FRotator::ZeroRotator, true);
	Head = Part(TEXT("Head"), TEXT("Sphere"), Frame, FVector(10, 0, 195), FVector(0.42f), FRotator::ZeroRotator, true);
	Arm = CreateDefaultSubobject<USceneComponent>(TEXT("Arm"));
	Arm->SetupAttachment(Frame);
	Arm->SetRelativeLocation(FVector(0, 42, 140));
	ArmMesh = Part(TEXT("ArmMesh"), TEXT("Cylinder"), Arm, FVector(50, 0, 0), FVector(0.14f, 0.14f, 1.f), FRotator(90, 0, 0), true);
	// The pole is 4 m in the stand-in, so that the reach on the screen is the reach that hurts.
	Pole = Part(TEXT("Pole"), TEXT("Cylinder"), Arm, FVector(300, 0, 0), FVector(0.07f, 0.07f, 4.f), FRotator(90, 0, 0), false);
	Lamp = Part(TEXT("Lamp"), TEXT("Sphere"), Arm, LampHome, FVector(0.44f), FRotator::ZeroRotator, true);
	Fire = Part(TEXT("Fire"), TEXT("Cylinder"), Body, FVector::ZeroVector, FVector(3.f, 3.f, 0.02f), FRotator::ZeroRotator, false);
	Fire->SetUsingAbsoluteLocation(true);
	Fire->SetUsingAbsoluteRotation(true);
	Fire->SetUsingAbsoluteScale(true);
	Fire->SetVisibility(false);
	auto Light = [this](const TCHAR* Name, USceneComponent* On, const FVector& At, bool bShadows)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(Name);
		L->SetupAttachment(On);
		L->SetRelativeLocation(At);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetAttenuationRadius(1800.f);
		L->SetSourceRadius(8.f);
		L->SetCastShadows(bShadows);
		L->SetLightColor(FLinearColor(1.f, 0.62f, 0.3f));
		return L;
	};
	LampLight = Light(TEXT("LampLight"), Lamp, FVector::ZeroVector, true);
	ArmLight = Light(TEXT("ArmLight"), ArmMesh, FVector(0, 0, -40), true);
	FireLight = Light(TEXT("FireLight"), Fire, FVector(0, 0, 3000), false);
}

void AGTLamplighter::BeginPlay()
{
	Super::BeginPlay();
	Start = GetActorLocation();
	UMaterialInstanceDynamic* Soot = Tint(this, FLinearColor(0.025f, 0.022f, 0.02f));
	for (UStaticMeshComponent* C : { Torso.Get(), Head.Get(), LegLeft.Get(), LegRight.Get(), ArmMesh.Get() }) C->SetMaterial(0, Soot);
	Pole->SetMaterial(0, Tint(this, FLinearColor(0.06f, 0.05f, 0.045f)));
	LampLook = Tint(this, FLinearColor(1.f, 0.75f, 0.35f));
	Lamp->SetMaterial(0, LampLook);
	Fire->SetMaterial(0, Tint(this, FLinearColor(1.f, 0.35f, 0.05f)));
	StartAgain();
}

AGTGunner* AGTLamplighter::Foe() const { return Cast<AGTGunner>(UGameplayStatics::GetPlayerPawn(this, 0)); }
float AGTLamplighter::Clock() const { return Since; }
FVector AGTLamplighter::LampAt() const { return Lamp->GetComponentLocation(); }
FVector AGTLamplighter::HeadAt() const { return Head->GetComponentLocation(); }

void AGTLamplighter::StartAgain()
{
	LampBack();
	Health = FullHealth; Phase = 1; State = EGTBossState::Waiting; StateTime = 0.f; MoveIndex = -1; MoveTime = 0.f;
	Last[0] = Last[1] = -1; LampHitsNow = 0; DimUntil = FireFrom = FireUntil = LastDark = LastThrow = -100.f;
	DoneWalking = DoneAttacking = DoneOpen = DoneStaggered = 0.f; Staggers = LampHits = 0;
	Bend = Flare = 0.f; ArmNow = FRotator(-20, 15, 0); RoomNow = 1.f;
	SetRoom(1.f);
	Lamp->SetVisibility(true, true);
	Fire->SetVisibility(false, true);
	SetActorLocationAndRotation(Start, FRotator(0, 180, 0), false, nullptr, ETeleportType::TeleportPhysics);
}

void AGTLamplighter::LampBack()
{
	if (!bThrown) return;
	bThrown = false;
	Lamp->AttachToComponent(Arm, FAttachmentTransformRules::KeepWorldTransform);
	Lamp->SetRelativeLocation(LampHome);
}

float AGTLamplighter::NextHitIn() const
{
	if (State != EGTBossState::Attacking || MoveIndex < 0) return 1000.f;
	const FGTBossMove& M = Moves[MoveIndex];
	for (float At : M.HitAt) if (At > 0.f && MoveTime < At + M.HitFor) return At - MoveTime;
	return 1000.f;
}

float AGTLamplighter::TellShownFor() const { return State == EGTBossState::Attacking ? MoveTime : -1.f; }

void AGTLamplighter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Since += DeltaTime;
	StateTime += DeltaTime;
	AGTGunner* Him = Foe();
	const float Distance = Him ? float(FVector::Dist2D(Him->GetActorLocation(), GetActorLocation())) : 1e5f;
	const bool bHeLives = Him && Him->Health > 0.f;
	switch (State)
	{
	case EGTBossState::Waiting:
		if (StateTime > 1.5f && bHeLives) { State = EGTBossState::Walking; StateTime = 0.f; WalkFor = 1.f; }
		break;
	case EGTBossState::Walking:
		if (!bHeLives) break;
		FaceFoe(DeltaTime, 120.f);
		Walk(DeltaTime, Phase == 1 ? 170.f : 260.f, 380.f);
		if (StateTime >= WalkFor) Choose(Distance);
		break;
	case EGTBossState::Prowling:
	case EGTBossState::Attacking:
		RunMove(DeltaTime, Distance);
		break;
	case EGTBossState::Staggered:
		if (StateTime >= 2.5f) { State = EGTBossState::Walking; StateTime = 0.f; WalkFor = 0.6f; }
		break;
	case EGTBossState::Changing:
		// He breaks the lamp on the floor himself, the oil catches his arm, he goes down on all fours.
		if (Phase == 1 && StateTime >= 1.0f)
		{
			Phase = 2;
			Lamp->SetVisibility(false, true);
			GTSound::Play(this, TEXT("GlassBreak"), LampAt(), 1.f, 0.7f);
			GTSound::Play(this, TEXT("Burst"), LampAt(), 0.8f, 0.6f);
			UE_LOG(LogTemp, Display, TEXT("BOSS %.1f: the lamp breaks, his arm burns: phase 2"), Since);
		}
		if (StateTime >= 3.f) { State = EGTBossState::Walking; StateTime = 0.f; WalkFor = 0.8f; }
		break;
	case EGTBossState::Dead:
		break;
	}
	if (Him && FireBurns(Since) && FVector::Dist2D(Him->GetActorLocation(), FireAt) < FireRound + EliasRound) Hurt(15.f * DeltaTime, TEXT("fire on the floor"), true);
	Pose(DeltaTime);
	Lights(DeltaTime);
}

void AGTLamplighter::FaceFoe(float DeltaTime, float Rate)
{
	const AGTGunner* Him = Foe();
	if (!Him) return;
	const float Want = float((Him->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
	SetActorRotation(FRotator(0, FMath::FixedTurn(float(GetActorRotation().Yaw), Want, Rate * DeltaTime), 0));
}

void AGTLamplighter::Walk(float DeltaTime, float Rate, float Stop)
{
	const AGTGunner* Him = Foe();
	if (!Him || FVector::Dist2D(Him->GetActorLocation(), GetActorLocation()) < Stop) return;
	AddActorWorldOffset(GetActorForwardVector().GetSafeNormal2D() * Rate * DeltaTime, true);
	StepClock += DeltaTime;
	if (StepClock > (Phase == 1 ? 0.9f : 0.45f)) { StepClock = 0.f; GTSound::Play(this, TEXT("StepStone"), GetActorLocation() - FVector(0, 0, 150), 0.9f, 0.5f); }
}

void AGTLamplighter::Choose(float Distance)
{
	TArray<TPair<int32, float>> Can;
	auto Add = [&](int32 Which, float Weight) { if (!(Last[0] == Which && Last[1] == Which)) Can.Add({ Which, Weight }); };
	if (Phase == 1)
	{
		if (Distance <= SweepReach + 10.f) { Add(0, 0.55f); if (Distance <= SlamLong + 20.f) Add(1, 0.45f); }
		else if (Distance >= 800.f && (Since - LastThrow > 6.f || StateTime > 6.f)) Add(2, 1.f);
	}
	else
	{
		if (Distance <= SweepReach + 10.f) { Add(3, 0.5f); Add(0, 0.25f); }
		else { Add(4, 0.7f); if (Since - LastDark > 15.f) Add(5, Distance >= 900.f ? 0.7f : 0.3f); }
	}
	if (Can.IsEmpty()) return;
	float All = 0.f;
	for (const auto& One : Can) All += One.Value;
	float Pick = FMath::FRand() * All;
	for (const auto& One : Can) { Pick -= One.Value; if (Pick <= 0.f) { Begin(One.Key); return; } }
	Begin(Can.Last().Key);
}

void AGTLamplighter::Begin(int32 Which)
{
	MoveIndex = Which; MoveTime = 0.f; StateTime = 0.f;
	bStruck[0] = bStruck[1] = false;
	Last[1] = Last[0]; Last[0] = Which;
	State = Which == 5 ? EGTBossState::Prowling : EGTBossState::Attacking;
	if (Which == 2) LastThrow = Since;
	if (Which == 5) LastDark = Since;
	FlareColor = Moves[Which].Flare;
	LungeFar = 700.f;
	++CountSaid;
	if (Which != 5) GTSound::Play(this, TEXT("Strain"), GetActorLocation() + FVector(0, 0, 130), 0.8f, 0.55f);
	UE_LOG(LogTemp, Display, TEXT("BOSS %.1f: %s (phase %d, %.0f health)"), Since, Moves[Which].Name, Phase, Health);
}

bool AGTLamplighter::Reaches(int32 Which) const
{
	const AGTGunner* Him = Foe();
	if (!Him) return false;
	const FVector P = Him->GetActorLocation(), B = GetActorLocation(), Off = FVector(P - B) * FVector(1, 1, 0);
	const FVector Ahead = GetActorForwardVector().GetSafeNormal2D(), Side = GetActorRightVector().GetSafeNormal2D();
	switch (Which)
	{
	case 0: case 3:
		// Round in front of him and to both sides; right behind him the pole does not come.
		return Off.Size() < SweepReach + EliasRound && FVector::DotProduct(Off.GetSafeNormal(), Ahead) > FMath::Cos(FMath::DegreesToRadians(120.f));
	case 1:
	{
		const float Along = float(FVector::DotProduct(Off, Ahead)), Across = float(FMath::Abs(FVector::DotProduct(Off, Side)));
		return Along > -EliasRound && Along < SlamLong + EliasRound && Across < SlamWide + EliasRound;
	}
	case 2:
		return FVector::Dist2D(P, ThrowTo) < Splash + EliasRound;
	case 4: case 5:
		return FMath::PointDistToSegment(FVector(P.X, P.Y, 0), FVector(LungeFrom.X, LungeFrom.Y, 0), FVector(B.X, B.Y, 0)) < LungeReach;
	}
	return false;
}

void AGTLamplighter::RunMove(float DeltaTime, float Distance)
{
	AGTGunner* Him = Foe();
	if (State == EGTBossState::Prowling)
	{
		// Every light dies. He goes round him in the dark, about 8 m off, counting.
		if (Him)
		{
			const FVector P = Him->GetActorLocation(), From = FVector(GetActorLocation() - P).GetSafeNormal2D();
			FVector Go = (P + From * 800.f - GetActorLocation()) * FVector(1.5f, 1.5f, 0) + FVector::CrossProduct(FVector::UpVector, From) * 300.f;
			if (GetActorLocation().Size2D() > 900.f) Go -= GetActorLocation().GetSafeNormal2D() * 300.f;
			AddActorWorldOffset(Go.GetClampedToMaxSize(340.f) * DeltaTime, true);
			FaceFoe(DeltaTime, 240.f);
		}
		if (StateTime >= 3.f) { State = EGTBossState::Attacking; StateTime = MoveTime = 0.f; LungeFar = FMath::Clamp(Distance + 100.f, 400.f, 1000.f); }
		return;
	}
	const FGTBossMove& M = Moves[MoveIndex];
	MoveTime += DeltaTime;
	const float First = M.HitAt[0], Final = M.HitAt[1] > 0.f ? M.HitAt[1] : M.HitAt[0], End = Final + M.HitFor + M.Open;
	// He stops turning after you 0.25 s before the blow, and does not turn again until it is over.
	if (MoveTime < First - 0.25f) FaceFoe(DeltaTime, 120.f);

	if (MoveIndex == 4 || MoveIndex == 5)
	{
		if (MoveTime < First) LungeFrom = GetActorLocation();
		else if (MoveTime < First + M.HitFor + DeltaTime) AddActorWorldOffset(GetActorForwardVector().GetSafeNormal2D() * FMath::Min(LungeFar / M.HitFor * DeltaTime, LungeFar), true);
	}
	if (MoveIndex == 2)
	{
		const float Release = First - 0.25f;
		if (!bThrown && MoveTime >= Release)
		{
			bThrown = true;
			ThrowFrom = LampAt();
			ThrowTo = Him ? Him->GetActorLocation() * FVector(1, 1, 0) + FVector(0, 0, 22) : GetActorLocation();
			Lamp->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
			GTSound::Play(this, TEXT("Whoosh"), ThrowFrom, 0.9f, 0.6f);
		}
		if (bThrown)
		{
			if (MoveTime < First) { const float A = (MoveTime - Release) / (First - Release); Lamp->SetWorldLocation(FMath::Lerp(ThrowFrom, ThrowTo, A) + FVector(0, 0, 250.f * 4.f * A * (1.f - A))); }
			else if (MoveTime < End - 0.6f) Lamp->SetWorldLocation(ThrowTo);
			else Lamp->SetWorldLocation(FMath::Lerp(ThrowTo, Arm->GetComponentTransform().TransformPosition(LampHome), Smooth(End - 0.6f, End, MoveTime)));
			if (MoveTime >= First && MoveTime - DeltaTime < First)
			{
				// The oil runs out and catches. It is seen burning 0.7 s before it hurts.
				FireAt = ThrowTo; FireFrom = Since + 0.7f; FireUntil = FireFrom + 3.f;
				GTSound::Play(this, TEXT("Metal"), ThrowTo, 1.f, 0.6f);
				GTSound::Play(this, TEXT("Burst"), ThrowTo, 0.7f, 0.8f);
			}
		}
	}
	for (int32 b = 0; b < 2; ++b)
	{
		const float At = M.HitAt[b];
		if (At <= 0.f || bStruck[b] || MoveTime < At) continue;
		if (MoveTime - DeltaTime < At)
		{
			if (MoveIndex == 1) GTSound::Play(this, TEXT("HitStone"), GetActorLocation() + GetActorForwardVector() * 430.f, 1.f, 0.6f);
			else if (MoveIndex != 2) GTSound::Play(this, TEXT("Whoosh"), GetActorLocation() + FVector(0, 0, 100), 1.f, 0.5f);
		}
		if (MoveTime >= At + M.HitFor) { bStruck[b] = true; continue; }
		if (Reaches(MoveIndex)) { bStruck[b] = true; Hurt(M.Damage, M.Name, false); }
	}
	if (MoveTime >= End)
	{
		LampBack();
		State = EGTBossState::Walking; StateTime = 0.f; MoveIndex = -1;
		WalkFor = FMath::FRandRange(1.f, 2.5f);
	}
}

void AGTLamplighter::Hurt(float Amount, const TCHAR* What, bool bFire)
{
	AGTGunner* Him = Foe();
	if (!Him || Him->Health <= 0.f) return;
	const float Was = Him->Health;
	const float Done = UGameplayStatics::ApplyDamage(Him, Amount, nullptr, this, bFire ? UGTFireDamage::StaticClass() : UDamageType::StaticClass());
	if (Done > 0.f) Him->HurtBy = What;
	if (bFire) return;
	if (Done > 0.f) GTSound::Play(this, TEXT("HitBody"), Him->GetActorLocation(), 1.f, 0.8f);
	const float Dodged = Him->Since0() - Him->DodgedAt;
	UE_LOG(LogTemp, Display, TEXT("BOSS %.1f: %s %s Elias (%.0f to %.0f), tell %.2f s, his last dodge %.2f s before, stamina %.0f"),
		Since, What, Done > 0.f ? TEXT("hit") : TEXT("missed, dodged through:"), Was, Him->Health, MoveTime, Dodged, Him->Stamina);
}

float AGTLamplighter::TakeDamage(float Amount, FDamageEvent const& Event, AController* By, AActor* Causer)
{
	if (Amount <= 0.f || State == EGTBossState::Dead || State == EGTBossState::Changing) return 0.f;
	const UPrimitiveComponent* Part = nullptr;
	if (Event.IsOfType(FPointDamageEvent::ClassID)) Part = static_cast<const FPointDamageEvent&>(Event).HitInfo.GetComponent();
	float Times = 1.f;
	float* Book = &DoneAttacking;
	if (State == EGTBossState::Walking || State == EGTBossState::Waiting) { Times = 0.5f; Book = &DoneWalking; }
	else if (State == EGTBossState::Staggered) { Times = 2.f; Book = &DoneStaggered; }
	else if (State == EGTBossState::Attacking && NextHitIn() > 100.f) Book = &DoneOpen;
	if (Part == Head && Phase == 2) Times *= 2.f;
	if (Part == Lamp && HasLamp())
	{
		GTSound::Play(this, TEXT("HitMetal"), LampAt(), 0.9f, 1.2f);
		// It counts only while he strikes, when the lamp is up and flaring: the shot into a tell is the risk that pays.
		if (Since >= DimUntil && State == EGTBossState::Attacking)
		{
			++LampHits;
			if (++LampHitsNow >= 3)
			{
				// Three on the lamp: it gutters, he reels and is open, and the lamp stays dim for a while.
				LampHitsNow = 0; ++Staggers;
				State = EGTBossState::Staggered; StateTime = 0.f; MoveIndex = -1;
				DimUntil = Since + 10.f;
				GTSound::Play(this, TEXT("HurtHim"), GetActorLocation() + FVector(0, 0, 150), 1.f, 0.6f);
				UE_LOG(LogTemp, Display, TEXT("BOSS %.1f: staggered by the lamp (%.0f health)"), Since, Health);
			}
		}
	}
	const float Done = FMath::Min(Health, Amount * Times);
	Health -= Done;
	*Book += Done;
	if (Phase == 1 && Health <= PhaseTwoAt)
	{
		Health = PhaseTwoAt;
		LampBack();
		State = EGTBossState::Changing; StateTime = 0.f; MoveIndex = -1;
		GTSound::Play(this, TEXT("HurtHim"), GetActorLocation() + FVector(0, 0, 150), 1.f, 0.5f);
	}
	if (Health <= 0.f)
	{
		State = EGTBossState::Dead; StateTime = 0.f; MoveIndex = -1;
		GTSound::Play(this, TEXT("BodyFall"), GetActorLocation(), 1.f, 0.5f);
		UE_LOG(LogTemp, Display, TEXT("BOSS %.1f: he falls"), Since);
	}
	return Done;
}

void AGTLamplighter::Pose(float DeltaTime)
{
	FRotator Want(Phase == 1 ? -20.f : -5.f, 15.f, 0.f);
	float BendWant = Phase == 1 ? 0.f : 55.f, Ease = 5.f;
	bool bSnap = false;
	const float T = MoveTime;
	if (State == EGTBossState::Attacking && MoveIndex >= 0)
	{
		const FGTBossMove& M = Moves[MoveIndex];
		const float A = M.HitAt[0], B = M.HitAt[1], F = M.HitFor;
		switch (MoveIndex)
		{
		case 0: case 3:
			// Drawn back to his right, then round in front of him to his left; the second blow comes back the other way.
			if (T < A) { Want = FRotator(0, 110, 0); Ease = 4.f; }
			else if (T < A + F) { Want = FRotator(0, FMath::Lerp(110.f, -110.f, (T - A) / F), 0); bSnap = true; }
			else if (MoveIndex == 3 && T < B) { Want = FRotator(0, -110, 0); bSnap = true; }
			else if (MoveIndex == 3 && T < B + F) { Want = FRotator(0, FMath::Lerp(-110.f, 110.f, (T - B) / F), 0); bSnap = true; }
			else if (T < (MoveIndex == 3 ? B : A) + F + 0.3f) { Want = FRotator(0, MoveIndex == 3 ? 110 : -110, 0); bSnap = true; }
			break;
		case 1:
			// Lifted high over his head, then straight down; it sticks in the floor for most of the opening.
			if (T < A) { Want = FRotator(75, 0, 0); Ease = 4.f; }
			else if (T < A + F) { Want = FRotator(FMath::Lerp(75.f, -32.f, (T - A) / F), 0, 0); bSnap = true; }
			else if (T < A + F + M.Open - 0.5f) { Want = FRotator(-32, 0, 0); bSnap = true; }
			break;
		case 2:
			if (T < A - 0.25f) { Want = FRotator(35, 70, 0); Ease = 4.f; }
			else if (T < A + 0.4f) { Want = FRotator(0, -20, 0); Ease = 20.f; }
			break;
		case 4: case 5:
			BendWant = T < A ? 80.f : 70.f;
			Want = FRotator(-30, 0, 0);
			break;
		}
	}
	else if (State == EGTBossState::Staggered) { Want = FRotator(-15, 40, 0); BendWant = Phase == 1 ? 25.f : 70.f; Ease = 6.f; }
	else if (State == EGTBossState::Changing)
	{
		if (StateTime < 0.8f) Want = FRotator(70, 0, 0);
		else if (StateTime < 1.0f) { Want = FRotator(FMath::Lerp(70.f, -40.f, (StateTime - 0.8f) / 0.2f), 0, 0); bSnap = true; }
		else Want = FRotator(-40, 0, 0);
		BendWant = 55.f * Smooth(1.f, 3.f, StateTime);
	}
	else if (State == EGTBossState::Prowling) { Want = FRotator(-10, 30, 0); BendWant = 65.f; }
	else if (State == EGTBossState::Dead) { Want = FRotator(-60, 0, 0); BendWant = 90.f; Ease = 2.f; }
	ArmNow = bSnap ? Want : FMath::RInterpTo(ArmNow, Want, DeltaTime, Ease);
	Bend = FMath::FInterpTo(Bend, BendWant, DeltaTime, State == EGTBossState::Dead ? 1.5f : 3.f);
	Frame->SetRelativeRotation(FRotator(-Bend, 0, 0));
	Arm->SetRelativeRotation(FRotator(ArmNow.Pitch + Bend, ArmNow.Yaw, 0));
}

void AGTLamplighter::SetRoom(float Much)
{
	for (int32 i = 0; i < RoomLights.Num(); ++i) if (ULightComponent* L = RoomLights[i].Get()) L->SetIntensity(RoomPower[i] * Much);
}

void AGTLamplighter::Lights(float DeltaTime)
{
	// The tell: the light grows from a sixth of the way in until the blow, and holds through it.
	float FlareWant = 0.f, RoomWant = 1.f;
	if (State == EGTBossState::Attacking && MoveIndex >= 0)
	{
		const FGTBossMove& M = Moves[MoveIndex];
		const float First = M.HitAt[0], Final = FMath::Max(M.HitAt[0], M.HitAt[1]);
		if (MoveTime < First) FlareWant = Smooth(First * 0.15f, First, MoveTime);
		else if (MoveTime < Final + M.HitFor) FlareWant = 1.f;
		if (MoveIndex == 5 && MoveTime < Final + M.HitFor) RoomWant = 0.04f;
	}
	if (State == EGTBossState::Prowling) RoomWant = 0.04f;
	Flare = FlareWant > Flare ? FlareWant : FMath::FInterpTo(Flare, FlareWant, DeltaTime, 5.f);
	RoomNow = FMath::FInterpTo(RoomNow, RoomWant, DeltaTime, RoomWant < RoomNow ? 4.f : 1.5f);
	SetRoom(RoomNow);
	const float Dim = Since < DimUntil ? 0.25f : 1.f, Dying = State == EGTBossState::Dead ? FMath::Max(0.f, 1.f - StateTime / 2.f) : 1.f;
	const FLinearColor Warm(1.f, 0.62f, 0.3f), Lit = FMath::Lerp(Warm, FlareColor, Flare);
	LampLight->SetIntensity(Phase == 1 ? 60.f * Dim * (1.f + 9.f * Flare) * Dying : 0.f);
	LampLight->SetLightColor(Lit);
	LampLook->SetVectorParameterValue(TEXT("Color"), Lit * (0.4f + 0.6f * Dim));
	const bool bArmLit = Phase == 2 && State != EGTBossState::Prowling;
	ArmLight->SetIntensity(bArmLit ? 50.f * (1.f + 9.f * Flare) * Dying * FMath::FRandRange(0.85f, 1.15f) : 0.f);
	ArmLight->SetLightColor(Lit);
	const bool bFireSeen = Since >= FireFrom - 0.7f && Since < FireUntil;
	Fire->SetVisibility(bFireSeen);
	if (bFireSeen)
	{
		Fire->SetWorldLocation(FireAt * FVector(1, 1, 0) + FVector(0, 0, 1));
		Fire->SetWorldScale3D(FVector(3.f * FMath::Lerp(0.3f, 1.f, Smooth(FireFrom - 0.7f, FireFrom, Since)), 3.f * FMath::Lerp(0.3f, 1.f, Smooth(FireFrom - 0.7f, FireFrom, Since)), 0.02f));
		FireLight->SetIntensity(150.f * FMath::FRandRange(0.8f, 1.2f) * Smooth(FireUntil, FireUntil - 0.5f, Since));
	}
	else FireLight->SetIntensity(0.f);
}

// ---------------------------------------------------------------- the HUD

void AGTBossHud::DrawHUD()
{
	Super::DrawHUD();
	const AGTGunner* Him = Cast<AGTGunner>(GetOwningPawn());
	const AGTBossMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AGTBossMode>() : nullptr;
	if (!Him || !Canvas || !Mode || !Mode->Boss) return;
	const AGTLamplighter* L = Mode->Boss;
	const float S = Canvas->ClipY / 1080.f;
	const FLinearColor Ink(0.92f, 0.88f, 0.78f, 0.85f), Shade(0.f, 0.f, 0.f, 0.45f);
	{
		const float W = 900.f * S, X = (Canvas->ClipX - W) * 0.5f, Y = 72.f * S;
		DrawText(TEXT("THE LAMPLIGHTER"), Ink, X, Y - 30.f * S, nullptr, 1.3f * S);
		DrawRect(Shade, X, Y, W, 9.f * S);
		DrawRect(FLinearColor(0.62f, 0.18f, 0.08f, 0.9f), X, Y, W * L->Health / AGTLamplighter::FullHealth, 9.f * S);
	}
	const float X = 48.f * S, Y = Canvas->ClipY - 150.f * S;
	DrawRect(Shade, X, Y, 320.f * S, 9.f * S);
	DrawRect(FLinearColor(0.75f, 0.12f, 0.1f, 0.9f), X, Y, 320.f * S * FMath::Max(0.f, Him->Health) / 100.f, 9.f * S);
	DrawRect(Shade, X, Y + 16.f * S, 240.f * S, 5.f * S);
	DrawRect(FLinearColor(0.85f, 0.8f, 0.6f, 0.8f), X, Y + 16.f * S, 240.f * S * FMath::Max(0.f, Him->Stamina) / 100.f, 5.f * S);
	for (int32 i = 0; i < 3; ++i) DrawRect(i < Him->Syringes ? Ink : FLinearColor(0.92f, 0.88f, 0.78f, 0.15f), X + i * 18.f * S, Y + 30.f * S, 10.f * S, 22.f * S);
	if (CVarBossRobot.GetValueOnGameThread() == 0) DrawText(TEXT("Space dodge    H syringe"), FLinearColor(0.92f, 0.88f, 0.78f, 0.5f), 48.f * S, Canvas->ClipY - 100.f * S, nullptr, 1.3f * S);
	if (Mode->DeadFor >= 0.f)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, FMath::Clamp(Mode->DeadFor / 1.5f, 0.f, 1.f)), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
		float W = 0.f, H = 0.f;
		const FString Said = Mode->Ending == TEXT("WON") ? TEXT("HE IS DOWN") : TEXT("BACK TO THE DOOR");
		GetTextSize(Said, W, H, nullptr, 1.6f * S);
		DrawText(Said, Ink, (Canvas->ClipX - W) * 0.5f, Canvas->ClipY * 0.5f, nullptr, 1.6f * S);
	}
}

// ---------------------------------------------------------------- the room and the robots

AGTBossMode::AGTBossMode()
{
	DefaultPawnClass = AGTGunner::StaticClass();
	HUDClass = AGTBossHud::StaticClass();
	PrimaryActorTick.bCanEverTick = true;
}

void AGTBossMode::Build()
{
	if (bBuilt) return;
	bBuilt = true;
	UWorld* World = GetWorld();
	FActorSpawnParameters Always;
	Always.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Room = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Always);
	USceneComponent* Root = NewObject<USceneComponent>(Room, TEXT("Root"));
	Room->SetRootComponent(Root);
	Root->RegisterComponent();
	UMaterialInstanceDynamic* Floor = Tint(Room, FLinearColor(0.16f, 0.15f, 0.14f)), *Stone = Tint(Room, FLinearColor(0.1f, 0.095f, 0.09f));
	auto Piece = [&](const TCHAR* Kind, const FVector& At, const FVector& Size, float Yaw, UMaterialInterface* Look)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Room);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Shape(Kind));
		C->SetMaterial(0, Look);
		C->SetupAttachment(Root);
		C->SetRelativeTransform(FTransform(FRotator(0, Yaw, 0), At, Size));
		C->RegisterComponent();
		Room->AddInstanceComponent(C);
		return C;
	};
	// A round room 22 m across at the foot of a stairwell, six pillars 7 m from the middle, a door to the west.
	Piece(TEXT("Cylinder"), FVector(0, 0, -10), FVector(22.4f, 22.4f, 0.2f), 0.f, Floor);
	for (int32 i = 0; i < 40; ++i)
	{
		const float Yaw = 360.f * i / 40.f;
		if (FMath::Abs(FRotator::NormalizeAxis(Yaw - 180.f)) < 5.f) continue;   // the door
		Piece(TEXT("Cube"), FRotator(0, Yaw, 0).Vector() * 1130.f + FVector(0, 0, 400), FVector(0.4f, 1.8f, 8.f), Yaw, Stone);
	}
	Piece(TEXT("Cube"), FVector(-1190, 0, 400), FVector(0.4f, 3.f, 8.f), 0.f, Stone);
	for (int32 i = 0; i < 6; ++i) Piece(TEXT("Cylinder"), FRotator(0, 30.f + 60.f * i, 0).Vector() * 700.f + FVector(0, 0, 400), FVector(0.8f, 0.8f, 8.f), 0.f, Stone);
	// Light from far above, down the stairwell, and a little that the stone gives back.
	USpotLightComponent* High = NewObject<USpotLightComponent>(Room);
	High->SetMobility(EComponentMobility::Movable);
	High->SetupAttachment(Root);
	High->SetRelativeLocationAndRotation(FVector(0, 0, 2500), FRotator(-90, 0, 0));
	High->SetIntensityUnits(ELightUnits::Candelas);
	High->SetAttenuationRadius(5000.f);
	High->SetOuterConeAngle(28.f);
	High->SetInnerConeAngle(10.f);
	High->SetLightColor(FLinearColor(0.75f, 0.82f, 1.f));
	High->RegisterComponent();
	UPointLightComponent* Back = NewObject<UPointLightComponent>(Room);
	Back->SetMobility(EComponentMobility::Movable);
	Back->SetupAttachment(Root);
	Back->SetRelativeLocation(FVector(0, 0, 900));
	Back->SetIntensityUnits(ELightUnits::Candelas);
	Back->SetAttenuationRadius(2500.f);
	Back->SetCastShadows(false);
	Back->RegisterComponent();

	Door = FTransform(FRotator::ZeroRotator, FVector(-950, 0, 100));
	Start = World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), Door, Always);
	Boss = World->SpawnActor<AGTLamplighter>(AGTLamplighter::StaticClass(), FTransform(FRotator(0, 180, 0), FVector(250, 0, 152)), Always);
	Boss->RoomLights = { High, Back };
	Boss->RoomPower = { 6000.f, 60.f };
	High->SetIntensity(6000.f);
	Back->SetIntensity(60.f);
}

AActor* AGTBossMode::FindPlayerStart_Implementation(AController* Player, const FString& IncomingName)
{
	Build();
	return Start;
}

void AGTBossMode::StartPlay()
{
	Build();
	Super::StartPlay();
	Fight = 1;
	FightFrom = GetWorld()->GetTimeSeconds();
	UE_LOG(LogTemp, Display, TEXT("BOSS fight 1 begins, robot %d"), CVarBossRobot.GetValueOnGameThread());
}

void AGTBossMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AGTGunner* Him = Cast<AGTGunner>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Him || !Boss) return;
	if (!bDriven) { bDriven = true; Drive(Him); }
	const float T = GetWorld()->GetTimeSeconds(), Long = T - FightFrom;
	if (DeadFor >= 0.f)
	{
		// Back at the door in 4 s, the boss whole again; the intro is not shown again.
		DeadFor += DeltaTime;
		if (DeadFor >= 4.f)
		{
			DeadFor = -1.f;
			Him->StartAgain(Door);
			Boss->StartAgain();
			FightFrom = T;
			++Fight;
			UE_LOG(LogTemp, Display, TEXT("BOSS fight %d begins"), Fight);
		}
		return;
	}
	const int32 Robot = CVarBossRobot.GetValueOnGameThread();
	if (Him->Health <= 0.f) EndFight(TEXT("DIED"));
	else if (Boss->State == EGTBossState::Dead) EndFight(TEXT("WON"));
	else if (Robot == 1 && Long >= 180.f) EndFight(TEXT("LIVED"));
	else if (Robot >= 2 && Long >= 480.f) EndFight(TEXT("TIMED OUT"));
}

void AGTBossMode::EndFight(const TCHAR* How)
{
	AGTGunner* Him = Cast<AGTGunner>(UGameplayStatics::GetPlayerPawn(this, 0));
	const float Long = GetWorld()->GetTimeSeconds() - FightFrom;
	Ending = How;
	DeadFor = 0.f;
	AllTime += Long;
	if (Ending == TEXT("WON")) ++Won; else if (Ending == TEXT("DIED")) ++Died; else ++Lived;
	if (Ending == TEXT("DIED") && Him) KilledBy.FindOrAdd(Him->HurtBy)++;
	UE_LOG(LogTemp, Display, TEXT("BOSS fight %d %s after %.0f s: boss %.0f of %.0f in phase %d, Elias %.0f with %d syringes, %d staggers from %d lamp hits, his damage walking %.0f, in the tell %.0f, open %.0f, staggered %.0f%s%s"),
		Fight, How, Long, Boss->Health, AGTLamplighter::FullHealth, Boss->Phase, Him ? Him->Health : 0.f, Him ? Him->Syringes : 0, Boss->Staggers, Boss->LampHits,
		Boss->DoneWalking, Boss->DoneAttacking, Boss->DoneOpen, Boss->DoneStaggered, Ending == TEXT("DIED") ? TEXT(", killed by ") : TEXT(""), Ending == TEXT("DIED") && Him ? *Him->HurtBy : TEXT(""));
	const int32 Fights = CVarBossFights.GetValueOnGameThread();
	if (Fights > 0 && Fight >= Fights)
	{
		FString By;
		for (const auto& One : KilledBy) By += FString::Printf(TEXT(" %s %d,"), *One.Key, One.Value);
		UE_LOG(LogTemp, Display, TEXT("BOSS SUMMARY robot %d: %d fights, won %d, died %d, lived or timed out %d, %.0f s a fight on average. Deaths by:%s"),
			CVarBossRobot.GetValueOnGameThread(), Fight, Won, Died, Lived, AllTime / Fight, By.IsEmpty() ? TEXT(" none") : *By);
		FPlatformMisc::RequestExit(false);
	}
}

namespace
{
	/** What a robot remembers between frames. */
	struct FBossBrain
	{
		float NoiseAt = -10.f, SideAt = -10.f, BlowAt = -100.f, Lead = 0.12f;
		FRotator Noise = FRotator::ZeroRotator;
		float Side = 1.f;
		bool bTrigger = false, bPressed = true;
	};
}

void AGTBossMode::Drive(AGTGunner* Him)
{
	const int32 Kind = CVarBossRobot.GetValueOnGameThread();
	if (Kind <= 0) return;
	TSharedRef<FBossBrain> Mind = MakeShared<FBossBrain>();
	TWeakObjectPtr<AGTLamplighter> WeakBoss = Boss;
	TWeakObjectPtr<AGTGunner> WeakHim = Him;
	// 1 only dodges, 2 dodges at the tell and shoots in the openings, 3 only shoots. They see what a player sees: the tell, 0.4 s after it begins.
	Him->Driver = [Mind, Kind, WeakBoss, WeakHim](float DeltaTime, AGTGunner::FWants& W) -> bool
	{
		AGTLamplighter* L = WeakBoss.Get();
		AGTGunner* G = WeakHim.Get();
		if (!L || !G) return false;
		FBossBrain& B = *Mind;
		const float T = G->Since0();
		const FVector Me = G->GetActorLocation(), Eye = Me + FVector(0, 0, 76), There = L->GetActorLocation();
		const FVector Away = FVector(Me - There).GetSafeNormal2D(), Across = FVector::CrossProduct(FVector::UpVector, Away);
		const float D = float(FVector::Dist2D(Me, There));

		if (T - B.NoiseAt > 0.5f) { B.NoiseAt = T; const float E = Kind == 3 ? 1.0f : 0.5f; B.Noise = FRotator(FMath::FRandRange(-E, E), FMath::FRandRange(-E, E), 0); }
		const FVector Aim = L->Phase == 1 && L->HasLamp() ? L->LampAt() : L->Phase == 2 ? L->HeadAt() : There + FVector(0, 0, 60);
		W.bLook = true;
		W.Look = (Aim - Eye).Rotation() + B.Noise;
		W.Look.Roll = 0.f;
		const FVector Ahead = W.Look.Vector().GetSafeNormal2D(), Right = FVector::CrossProduct(FVector::UpVector, Ahead);
		auto Toward = [&](const FVector& Way) { return FVector2D(FVector::DotProduct(Way, Ahead), FVector::DotProduct(Way, Right)); };

		// Out of the way of the blow that is coming.
		const int32 Move = L->MoveIndex;
		const float In = L->NextHitIn(), Shown = L->TellShownFor();
		// A person's timing, decided once for each blow when its tell is seen: about 0.15 s before it lands, give or take 0.1 s,
		// and one tell in ten not reacted to at all.
		if (Kind != 3 && Move >= 0 && Shown >= 0.4f && In < 50.f && FMath::Abs(T + In - B.BlowAt) > 0.3f)
		{
			B.BlowAt = T + In;
			B.bPressed = FMath::FRand() < 0.1f;
			const float Normal = float(FMath::Sqrt(-2.f * FMath::Loge(FMath::Max(FMath::FRand(), 1e-4f))) * FMath::Cos(2.f * PI * FMath::FRand()));
			B.Lead = FMath::Clamp(0.15f + 0.1f * Normal, -0.1f, 0.5f);
			if (B.bPressed) UE_LOG(LogTemp, Display, TEXT("BOSS robot does not react to the %s"), AGTLamplighter::Moves[Move].Name);
		}
		if (Kind != 3 && Move >= 0 && !B.bPressed && T >= B.BlowAt - B.Lead && T < B.BlowAt + 0.2f)
		{
			B.bPressed = true;
			FVector Way = Across * B.Side;
			if (Move == 0 || Move == 3) Way = Me.Size2D() > 750.f && FVector::DotProduct(Away, Me.GetSafeNormal2D()) > 0.3f ? Across * B.Side : Away;
			if (FVector::DotProduct(Way, Me.GetSafeNormal2D()) > 0.f && Me.Size2D() > 700.f) Way = -Way;
			W.Move = Toward(Way);
			W.bDodge = true;
			return true;
		}
		// Keep 6 to 8 m off, go round him, stay off the wall and out of the fire.
		FVector Go = FVector::ZeroVector;
		if (Kind != 3)
		{
			const float Keep = 650.f;
			if (D < Keep - 150.f) Go += Away; else if (D > Keep + 250.f) Go -= Away;
			if (T - B.SideAt > 7.f) { B.SideAt = T + FMath::FRandRange(0.f, 4.f); B.Side = FMath::RandBool() ? 1.f : -1.f; }
			Go += Across * B.Side * 0.8f;
			if (Me.Size2D() > 800.f) Go -= Me.GetSafeNormal2D() * float((Me.Size2D() - 800.f) / 150.f);
			if (T >= L->FireFrom - 0.7f && T < L->FireUntil + 0.2f && FVector::Dist2D(Me, L->FireAt) < 260.f) Go += FVector(Me - L->FireAt).GetSafeNormal2D() * 2.f;
		}
		W.Move = Toward(Go.GetClampedToMaxSize(1.f));
		// A syringe when there is time for it.
		if (Kind != 3 && G->Health < 55.f && G->Syringes > 0 && !G->IsHealing() && In > 1.6f && (D > 450.f || L->State == EGTBossState::Staggered)) W.bHeal = true;
		// Shoot while nothing is coming.
		const bool bWontHurt = L->State == EGTBossState::Changing || L->State == EGTBossState::Dead;
		const bool bShoot = !bWontHurt && (Kind == 3 || (Kind == 2 && In > 0.7f && !G->IsHealing()));
		W.bAim = bShoot;
		B.bTrigger = bShoot && !B.bTrigger;
		W.bFire = B.bTrigger;
		W.bReload = (Kind == 3 || In > 2.f) && G->Rounds() == 0;
		return true;
	};
}
