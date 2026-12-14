#include "GTCharacter.h"
#include "GTClothes.h"
#include "GTFace.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LODSyncComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/LocalPlayer.h"
#include "Engine/OverlapResult.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "GTAnimInstance.h"
#include "GTEnemy.h"
#include "GTHiveSubsystem.h"
#include "GTHome.h"
#include "GTGun.h"
#include "GTHud.h"
#include "GTImpact.h"
#include "GTWorld.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "MetaHumanComponentUE.h"
#include "Misc/ConfigCacheIni.h"
#include "PhysicsEngine/PhysicsHandleComponent.h"

namespace
{
	constexpr float UseRange = 190.f;
	constexpr float SwingHitDelay = 0.22f;
	constexpr float ReloadDuration = 1.6f;
	// His soles are 2.6 cm under his feet.
	const FVector MeshAt(0, 0, -89.4);

	struct FMeleeStats { float Damage, Stagger, Cooldown, Noise, TakedownSeconds; };
	const FMeleeStats& StatsFor(EGTMelee Melee)
	{
		static const FMeleeStats Fists{ 12.f, 0.7f, 0.75f, 350.f, 1.9f }, Pipe{ 40.f, 1.3f, 1.0f, 900.f, 1.3f }, Knife{ 34.f, 0.5f, 0.6f, 300.f, 0.9f };
		return Melee == EGTMelee::Pipe ? Pipe : Melee == EGTMelee::Knife ? Knife : Fists;
	}
}

AGTCharacter::AGTCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationYaw = false;
	BaseEyeHeight = 68.f;

	GetCapsuleComponent()->InitCapsuleSize(36.f, 92.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0, 720, 0);
	Move->MaxAcceleration = 1500.f;
	Move->BrakingDecelerationWalking = 1400.f;
	Move->NavAgentProps.bCanCrouch = true;
	Move->SetCrouchedHalfHeight(58.f);
	Move->bCanWalkOffLedgesWhenCrouching = true;
	// Loose things are nudged aside, not launched.
	Move->bPushForceScaledToMass = true;
	Move->bPushForceUsingZOffset = false;
	Move->InitialPushForceFactor = 25.f;
	Move->PushForceFactor = 900.f;
	Move->bTouchForceScaledToMass = true;
	Move->TouchForceFactor = 0.6f;
	Move->MaxTouchForce = 90.f;
	Move->RepulsionForce = 0.8f;

	BuildBody();

	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(RootComponent);
	Boom->TargetArmLength = 250.f;
	Boom->ProbeSize = 10.f;
	Boom->bUsePawnControlRotation = true;
	Boom->bEnableCameraLag = true;
	Boom->CameraLagSpeed = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(78.f);

	PistolMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PistolMesh"));
	MeleeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MeleeMesh"));
	for (UStaticMeshComponent* InHand : { PistolMesh.Get(), MeleeMesh.Get() })
	{
		InHand->SetupAttachment(Palm);
		// The hand's forward is +Y; our weapons are modelled facing +X.
		InHand->SetRelativeRotation(FRotator(0, 90, 0));
		InHand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		InHand->SetVisibility(false);
	}

	Gun = CreateDefaultSubobject<UGTGun>(TEXT("Gun"));
	Gun->SetupAttachment(PistolMesh);

	Edge = CreateDefaultSubobject<UPointLightComponent>(TEXT("Edge"));
	Edge->SetupAttachment(Boom);
	Edge->SetRelativeLocation(FVector(-110, -130, 130));
	Edge->SetLightColor(FLinearColor(0.62f, 0.80f, 1.f));
	Edge->SetAttenuationRadius(420.f);
	Edge->SetSourceRadius(30.f);
	Edge->SetIntensityUnits(ELightUnits::Candelas);
	Edge->SetIntensity(110.f);
	Edge->SetCastShadows(false);
	Edge->SetAffectReflection(false);
	Edge->SetAffectGlobalIllumination(false);
	Edge->SetVolumetricScatteringIntensity(0.f);
	// Only things on channel 1 receive it.
	Edge->LightingChannels = FLightingChannels();
	Edge->LightingChannels.bChannel0 = false;
	Edge->LightingChannels.bChannel1 = true;
	GetMesh()->LightingChannels.bChannel1 = true;
	// Not his hair: the light casts no shadow, so it would shine through his head and leave blue specks in it.
	for (UPrimitiveComponent* Part : BodyParts) Part->LightingChannels.bChannel1 = !Part->GetClass()->GetName().Contains(TEXT("Groom"));

	Grip = CreateDefaultSubobject<UPhysicsHandleComponent>(TEXT("Grip"));
	Grip->LinearStiffness = 750.f;
	Grip->LinearDamping = 200.f;
	Grip->AngularStiffness = 1100.f;
	Grip->AngularDamping = 90.f;
}

void AGTCharacter::BuildBody()
{
	const FString Root = TEXT("/Game/Characters/Elias/"), Grooms = Root + TEXT("Built/Elias/Grooms/");
	auto Asset = [](const FString& Folder, const TCHAR* Name) { return FString::Printf(TEXT("%s%s.%s"), *Folder, Name, Name); };
	USkeletalMeshComponent* Bones = GetMesh();
	Bones->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *Asset(Root + TEXT("Outfit/"), TEXT("SKM_Elias_Hands"))));
	Bones->SetAnimInstanceClass(UGTEliasAnimInstance::StaticClass());
	Bones->SetRelativeLocationAndRotation(MeshAt, FRotator(0, -90, 0));
	Bones->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);

	// MetaHuman finds these parts by name.
	USkeletalMeshComponent* Face = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Face"));
	Face->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *Asset(Root + TEXT("Built/Elias/Face/"), TEXT("SKM_MHC_Elias_FaceMesh"))));
	Face->SetAnimInstanceClass(UGTFaceInstance::StaticClass());
	UGTClothes* Clothes = CreateDefaultSubobject<UGTClothes>(TEXT("Torso"));
	Clothes->Wear(TEXT("Elias"));
	for (USkeletalMeshComponent* Part : { Face, static_cast<USkeletalMeshComponent*>(Clothes) })
	{
		Part->SetupAttachment(Bones);
		Part->bUseAttachParentBound = true;
		BodyParts.Add(Part);
	}

	struct FHair { const TCHAR* Part; const TCHAR* Groom; const TCHAR* Bone; TArray<const TCHAR*> Materials; };
	static const FHair Hairs[] = {
		{ TEXT("Hair"), TEXT("Hair_S_Messy"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Hair_S_Messy_Hair"), TEXT("MI_WI_Hair_S_Messy_Hair_Cards"), TEXT("MI_WI_Hair_S_Messy_Hair_Helmet") } },
		{ TEXT("Eyebrows"), TEXT("Eyebrows_M_Thick"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyebrows_M_Thick_Hair"), TEXT("MI_WI_Eyebrows_M_Thick_Facial_Hair") } },
		{ TEXT("Eyelashes"), TEXT("Eyelashes_S_Sparse"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyelashes_S_Sparse_None_1_Hair") } },
		{ TEXT("Mustache"), TEXT("Mustache_M_Stubble"), TEXT("FACIAL_C_LipUpper"), { TEXT("MI_WI_Mustache_M_Stubble_Hair") } },
		{ TEXT("Beard"), TEXT("Beard_M_Stubble"), TEXT("Facial_C_JAW"), { TEXT("MI_WI_Beard_M_Stubble_Hair") } },
	};
	ULODSyncComponent* Detail = CreateDefaultSubobject<ULODSyncComponent>(TEXT("LODSync"));
	Detail->NumLODs = 4;
	Detail->ComponentsToSync = { FComponentSync(Bones->GetFName(), ESyncOption::Drive), FComponentSync(TEXT("Face"), ESyncOption::Drive), FComponentSync(TEXT("Torso"), ESyncOption::Passive) };
	for (const FHair& It : Hairs)
	{
		UGroomComponent* Hair = CreateDefaultSubobject<UGroomComponent>(It.Part);
		Hair->SetupAttachment(Face);
		Hair->AttachmentName = It.Bone;
		Hair->GroomAsset = LoadObject<UGroomAsset>(nullptr, *Asset(Grooms, It.Groom));
		Hair->BindingAsset = LoadObject<UGroomBindingAsset>(nullptr, *Asset(Grooms, *(FString(It.Groom) + TEXT("_Binding"))));
		for (const TCHAR* Name : It.Materials) Hair->OverrideMaterials.Add(LoadObject<UMaterialInterface>(nullptr, *Asset(Grooms, Name)));
		BodyParts.Add(Hair);
		Detail->ComponentsToSync.Add(FComponentSync(It.Part, ESyncOption::Passive));
		Detail->CustomLODMapping.Add(It.Part).Mapping = { 1, 3, 5, 7 };
	}
	for (UPrimitiveComponent* Part : BodyParts) Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CreateDefaultSubobject<UMetaHumanComponentUE>(TEXT("MetaHuman"));

	Palm = CreateDefaultSubobject<USceneComponent>(TEXT("Palm"));
	Palm->SetupAttachment(Bones, TEXT("hand_r"));
	Palm->SetRelativeLocationAndRotation(FVector(-7.f, 2.f, 0.f), FRotator(0, 90, 0));
}

void AGTCharacter::BeginPlay()
{
	Super::BeginPlay();
	Gun->Fit(PistolMesh, GetMesh());
	UpdateWeaponMeshes();
	GConfig->GetFloat(TEXT("Cradle"), TEXT("LookSpeed"), LookSpeed, GGameUserSettingsIni);
	LookSpeed = FMath::Clamp(LookSpeed, 0.2f, 3.f);
	// Each map says for itself how dark it is shown. The opening changes it again with every place.
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It) if (It->bEnabled && It->bUnbound && It->Settings.bOverride_AutoExposureBias) PlaceExposure = It->Settings.AutoExposureBias;
}

// ---------------------------------------------------------------- input

void AGTCharacter::BuildInput()
{
	if (Mapping) return;
	Mapping = NewObject<UInputMappingContext>(this);
	auto Make = [this](const TCHAR* Name, EInputActionValueType Type = EInputActionValueType::Boolean)
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = Type;
		Actions.Add(Name, Action);
		return Action;
	};
	auto Key = [this](UInputAction* Action, const FKey& K, bool bSwizzle = false, bool bNegate = false, float Scale = 0.f)
	{
		FEnhancedActionKeyMapping& Map = Mapping->MapKey(Action, K);
		if (bSwizzle) Map.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
		if (bNegate) Map.Modifiers.Add(NewObject<UInputModifierNegate>(this));
		if (Scale > 0.f)
		{
			Map.Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
			UInputModifierScalar* Scalar = NewObject<UInputModifierScalar>(this);
			Scalar->Scalar = FVector(Scale, -Scale, Scale);
			Map.Modifiers.Add(Scalar);
		}
	};

	UInputAction* Move = Make(TEXT("Move"), EInputActionValueType::Axis2D);
	Key(Move, EKeys::W, true); Key(Move, EKeys::S, true, true); Key(Move, EKeys::D); Key(Move, EKeys::A, false, true);
	Key(Move, EKeys::Gamepad_Left2D);
	UInputAction* Look = Make(TEXT("Look"), EInputActionValueType::Axis2D);
	Key(Look, EKeys::Mouse2D); Key(Look, EKeys::Gamepad_Right2D, false, false, 1.6f);

	auto Button = [&](const TCHAR* Name, std::initializer_list<FKey> Keys) { UInputAction* A = Make(Name); for (const FKey& K : Keys) Key(A, K); };
	Button(TEXT("Crouch"), { EKeys::C, EKeys::LeftControl, EKeys::Gamepad_FaceButton_Right });
	Button(TEXT("Sprint"), { EKeys::LeftShift, EKeys::Gamepad_LeftThumbstick });
	Button(TEXT("Vault"), { EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom });
	Button(TEXT("Aim"), { EKeys::RightMouseButton, EKeys::Gamepad_LeftTrigger });
	Button(TEXT("Attack"), { EKeys::LeftMouseButton, EKeys::Gamepad_RightTrigger });
	Button(TEXT("Reload"), { EKeys::R, EKeys::Gamepad_FaceButton_Left });
	Button(TEXT("Interact"), { EKeys::E, EKeys::Gamepad_FaceButton_Top });
	Button(TEXT("Shoulder"), { EKeys::Q, EKeys::Gamepad_RightThumbstick });
	Button(TEXT("Sweep"), { EKeys::X, EKeys::Gamepad_LeftShoulder });
	Button(TEXT("Restart"), { EKeys::F5 });
	// The pause screen's keys. They work while the game stands still, and leave the same keys to walking when it does not.
	auto Paused = [&](const TCHAR* Name, std::initializer_list<FKey> Keys) { Button(Name, Keys); Actions[Name]->bTriggerWhenPaused = true; Actions[Name]->bConsumeInput = false; };
	Paused(TEXT("Pause"), { EKeys::Escape, EKeys::P, EKeys::Gamepad_Special_Right });
	Paused(TEXT("RowUp"), { EKeys::W, EKeys::Up, EKeys::Gamepad_DPad_Up });
	Paused(TEXT("RowDown"), { EKeys::S, EKeys::Down, EKeys::Gamepad_DPad_Down });
	Paused(TEXT("Less"), { EKeys::A, EKeys::Left, EKeys::Gamepad_DPad_Left });
	Paused(TEXT("More"), { EKeys::D, EKeys::Right, EKeys::Gamepad_DPad_Right });
	Paused(TEXT("Pick"), { EKeys::Enter, EKeys::E, EKeys::Gamepad_FaceButton_Bottom });
	Key(Make(TEXT("Spin"), EInputActionValueType::Axis1D), EKeys::MouseWheelAxis);
}

void AGTCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();
	BuildInput();
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (auto* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Input->RemoveMappingContext(Mapping);
			Input->AddMappingContext(Mapping, 0);
		}
	}
}

void AGTCharacter::SetupPlayerInputComponent(UInputComponent* InputComp)
{
	BuildInput();
	UEnhancedInputComponent* In = CastChecked<UEnhancedInputComponent>(InputComp);
	auto A = [this](const TCHAR* Name) { return Actions[Name].Get(); };
	In->BindAction(A(TEXT("Move")), ETriggerEvent::Triggered, this, &AGTCharacter::OnMove);
	In->BindAction(A(TEXT("Look")), ETriggerEvent::Triggered, this, &AGTCharacter::OnLook);
	In->BindAction(A(TEXT("Spin")), ETriggerEvent::Triggered, this, &AGTCharacter::OnSpin);
	In->BindAction(A(TEXT("Crouch")), ETriggerEvent::Started, this, &AGTCharacter::OnCrouch);
	In->BindAction(A(TEXT("Vault")), ETriggerEvent::Started, this, &AGTCharacter::OnVault);
	In->BindAction(A(TEXT("Attack")), ETriggerEvent::Started, this, &AGTCharacter::OnAttack);
	In->BindAction(A(TEXT("Reload")), ETriggerEvent::Started, this, &AGTCharacter::OnReload);
	In->BindAction(A(TEXT("Shoulder")), ETriggerEvent::Started, this, &AGTCharacter::OnSwapShoulder);
	In->BindAction(A(TEXT("Sweep")), ETriggerEvent::Started, this, &AGTCharacter::OnSweep);
	In->BindAction(A(TEXT("Restart")), ETriggerEvent::Started, this, &AGTCharacter::OnRestart);
	In->BindAction(A(TEXT("Pause")), ETriggerEvent::Started, this, &AGTCharacter::OnPause);
	In->BindActionValueLambda(A(TEXT("RowUp")), ETriggerEvent::Started, [this](const FInputActionValue&) { PauseMove(-1, 0); });
	In->BindActionValueLambda(A(TEXT("RowDown")), ETriggerEvent::Started, [this](const FInputActionValue&) { PauseMove(1, 0); });
	In->BindActionValueLambda(A(TEXT("Less")), ETriggerEvent::Started, [this](const FInputActionValue&) { PauseMove(0, -1); });
	In->BindActionValueLambda(A(TEXT("More")), ETriggerEvent::Started, [this](const FInputActionValue&) { PauseMove(0, 1); });
	In->BindAction(A(TEXT("Pick")), ETriggerEvent::Started, this, &AGTCharacter::PausePick);
	In->BindAction(A(TEXT("Interact")), ETriggerEvent::Started, this, &AGTCharacter::OnInteractStart);
	In->BindAction(A(TEXT("Interact")), ETriggerEvent::Completed, this, &AGTCharacter::OnInteractEnd);
	In->BindActionValueLambda(A(TEXT("Sprint")), ETriggerEvent::Started, [this](const FInputActionValue&) { bWantsSprint = true; });
	In->BindActionValueLambda(A(TEXT("Sprint")), ETriggerEvent::Completed, [this](const FInputActionValue&) { bWantsSprint = false; });
	In->BindActionValueLambda(A(TEXT("Aim")), ETriggerEvent::Started, [this](const FInputActionValue&) { bWantsAim = true; });
	In->BindActionValueLambda(A(TEXT("Aim")), ETriggerEvent::Completed, [this](const FInputActionValue&) { bWantsAim = false; });
}

void AGTCharacter::OnMove(const FInputActionValue& Value)
{
	if (bDirected) return;
	if (IsReading()) { StopReading(); return; }
	Act.WantsToGo(this);
	if (IsBusy() || IsHiding()) return;
	const FVector2D V = Value.Get<FVector2D>();
	const FRotator Yaw(0, GetControlRotation().Yaw, 0);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), V.Y);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), V.X);
}

void AGTCharacter::OnLook(const FInputActionValue& Value)
{
	if (IsDead() || (bDirected && !bMayLook) || IsReading()) return;
	FVector2D V = Value.Get<FVector2D>() * (bAiming ? 0.55f : 1.f) * LookSpeed;
	// With a hand on a door the mouse moves the door, and the view only follows a little.
	if (Gripped.IsValid()) { GripLook += V; V *= 0.22f; }
	AddControllerYawInput(V.X);
	AddControllerPitchInput(-V.Y);
}

void AGTCharacter::OnCrouch()
{
	if (IsBusy() || IsHiding()) return;
	if (IsCrouched()) UnCrouch(); else Crouch();
}

void AGTCharacter::OnSwapShoulder() { Shoulder = -Shoulder; }

void AGTCharacter::OnRestart()
{
	if (AGTGameMode* Over = GetWorld()->GetAuthGameMode<AGTGameMode>(); Over && Over->FinishedAt >= 0.f) { Over->Again(); return; }
	if (bInStory) return;
	if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) Mode->RestoreCheckpoint();
}

void AGTCharacter::OnPause()
{
	PauseRow = PauseBack;
	bSureToQuit = false;
	const bool bGoesOn = UGameplayStatics::IsGamePaused(this);
	// The key that closed the screen is still down, and must not also take something or climb.
	if (bGoesOn) ResumedFrame = GFrameCounter;
	UGameplayStatics::SetGamePaused(this, !bGoesOn);
}

void AGTCharacter::PauseMove(int32 Rows, int32 Steps)
{
	if (!UGameplayStatics::IsGamePaused(this)) return;
	PauseRow = (PauseRow + Rows + PauseRows) % PauseRows;
	bSureToQuit = false;
	if (PauseRow != PauseLook || !Steps) return;
	LookSpeed = FMath::Clamp(FMath::RoundToInt(LookSpeed * 10.f) + Steps, 2, 30) / 10.f;
	GConfig->SetFloat(TEXT("Cradle"), TEXT("LookSpeed"), LookSpeed, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void AGTCharacter::PausePick()
{
	if (!UGameplayStatics::IsGamePaused(this)) return;
	if (PauseRow == PauseBack) OnPause();
	// Nothing is saved yet, so it asks.
	else if (PauseRow == PauseQuit && bSureToQuit) UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetController()), EQuitPreference::Quit, false);
	else if (PauseRow == PauseQuit) bSureToQuit = true;
}

// ---------------------------------------------------------------- stealth

float AGTCharacter::GetVisibility() const
{
	if (IsHiding()) return bSeenHiding ? 0.5f : 0.f;
	float V = IsCrouched() ? 0.55f : 1.f;
	if (Shadows > 0) V *= 0.35f;
	if (GetVelocity().SizeSquared2D() < 100.f) V *= 0.8f;
	if (GetWorld()->GetTimeSeconds() - LastShotTime < 1.f) V = 1.f;
	return V;
}

void AGTCharacter::MakeNoise(float Radius)
{
	if (Radius <= 0.f) return;
	const float Now = GetWorld()->GetTimeSeconds();
	if (Radius >= LastNoise || Now - LastNoiseTime > 0.8f) { LastNoise = Radius; LastNoiseTime = Now; }
	GetWorld()->GetSubsystem<UGTHiveSubsystem>()->ReportNoise(GetActorLocation(), Radius);
}

void AGTCharacter::TickFootsteps(float DeltaTime)
{
	const float Speed = GetVelocity().Size2D();
	if (Speed < 20.f || !GetCharacterMovement()->IsMovingOnGround()) { StepDistance = 0.f; return; }
	StepDistance += Speed * DeltaTime;
	if (StepDistance < (bSprinting ? 150.f : 85.f)) return;
	StepDistance = 0.f;
	MakeNoise(IsCrouched() ? CrouchNoise : bSprinting ? SprintNoise : WalkNoise);

	// What he steps on decides how it sounds.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTStep), true, this);
	Params.bReturnFaceIndex = true;
	FHitResult Floor;
	const FVector From = GetActorLocation();
	if (!GetWorld()->LineTraceSingleByChannel(Floor, From, From - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 25.f), ECC_Visibility, Params)) return;
	int32 Section = 0;
	const UMaterialInterface* Under = Floor.GetComponent() ? Floor.GetComponent()->GetMaterialFromCollisionFaceIndex(Floor.FaceIndex, Section) : nullptr;
	const FString On = Under ? Under->GetName() : FString();
	const TCHAR* Step = On.Contains(TEXT("WarMud")) || On.Contains(TEXT("WarEarth")) || On.Contains(TEXT("Duck")) || On.Contains(TEXT("WarGround")) ? TEXT("StepMud") : On.Contains(TEXT("Rug")) ? TEXT("StepRug") : (On.Contains(TEXT("Floor")) && !On.Contains(TEXT("Concrete"))) || On.Contains(TEXT("Wood")) ? TEXT("StepWood") : TEXT("StepStone");
	GTSound::Play(this, Step, Floor.ImpactPoint, IsCrouched() ? 0.16f : bSprinting ? 0.85f : 0.45f, bSprinting ? 1.06f : 1.f);
}

AGTEnemy* AGTCharacter::FindTakedown() const
{
	if (IsBusy() || IsHiding()) return nullptr;
	AGTEnemy* Best = nullptr;
	float BestDistance = 1e9f;
	for (AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
	{
		if (!IsValid(Enemy) || !Enemy->CanBeTakenDown(this)) continue;
		// Only someone in front of the player, not one who happens to stand behind.
		const FVector To = (Enemy->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (FVector::DotProduct(To, FRotator(0, GetControlRotation().Yaw, 0).Vector()) < 0.35f) continue;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTTakedown), false, this);
		if (GetWorld()->LineTraceTestByChannel(GetActorLocation(), Enemy->GetActorLocation(), ECC_Visibility, Params)) continue;
		const float Distance = FVector::DistSquared(GetActorLocation(), Enemy->GetActorLocation());
		if (Distance < BestDistance) { BestDistance = Distance; Best = Enemy; }
	}
	return Best;
}

void AGTCharacter::BeginTakedown(AGTEnemy* Target)
{
	Act.Stop(this);
	TakedownTarget = Target;
	TakedownTime = 0.f;
	bTakedown = true;
	bAiming = false;
	DropHeld(false);
	if (IsCrouched()) UnCrouch();
	Target->Grab();
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->IgnoreActorWhenMoving(Target, true);
	PlayMove(TEXT("/Game/Characters/Elias/Anims/Unarmed/Attack/MM_ChargedAttack"), true, 1.f / StatsFor(Melee).TakedownSeconds);
}

void AGTCharacter::TickTakedown(float DeltaTime)
{
	AGTEnemy* Target = TakedownTarget.Get();
	TakedownTime += DeltaTime;
	if (Target)
	{
		const FVector Forward = Target->GetActorForwardVector();
		FVector Behind = Target->GetActorLocation() - Forward * 58.f;
		Behind.Z = GetActorLocation().Z;
		SetActorLocation(FMath::VInterpTo(GetActorLocation(), Behind, DeltaTime, 12.f));
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Forward.Rotation().Yaw, 0), DeltaTime, 14.f));
	}
	if (TakedownTime < StatsFor(Melee).TakedownSeconds) return;

	bTakedown = false;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	MakeNoise(Melee == EGTMelee::Knife ? 120.f : 200.f);
	if (Target)
	{
		GetCapsuleComponent()->IgnoreActorWhenMoving(Target, false);
		Target->bGrabbed = false;
		FGTBlow Blow;
		Blow.Amount = 10000.f;
		Blow.Bone = TEXT("neck_01");
		Blow.Way = GetActorForwardVector() * 0.3f;
		Blow.At = Target->HeadAt();
		Blow.Stagger = 0.f;
		Blow.bQuiet = true;
		Target->TakeHit(Blow);
		if (Melee == EGTMelee::Knife && --MeleeUses <= 0) GiveMelee(EGTMelee::Fists, 0);
	}
	TakedownTarget.Reset();
}

void AGTCharacter::EnterHiding(AActor* Spot, bool bSeen)
{
	DropHeld(false);
	StandUp();
	BeforeHiding = GetActorTransform();
	HideSpot = Spot;
	bSeenHiding = bSeen;
	bAiming = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const FBox Bounds = Spot->GetComponentsBoundingBox();
	SetActorLocationAndRotation(FVector(Bounds.GetCenter().X, Bounds.GetCenter().Y, Bounds.Min.Z + 95.f), Spot->GetActorRotation());
	GetMesh()->SetVisibility(false, true);
	if (GetController()) GetController()->SetControlRotation(Spot->GetActorRotation());
}

void AGTCharacter::LeaveHiding()
{
	if (!IsHiding()) return;
	HideSpot.Reset();
	bSeenHiding = false;
	SetActorTransform(BeforeHiding, false, nullptr, ETeleportType::TeleportPhysics);
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	GetMesh()->SetVisibility(true, true);
	UpdateWeaponMeshes();
}

// ---------------------------------------------------------------- vault

void AGTCharacter::OnVault()
{
	if (!JustResumed() && !IsBusy() && !IsHiding()) VaultWanted = 0.3f;
}

// ---------------------------------------------------------------- weapons

void AGTCharacter::GivePistol(int32 Rounds)
{
	if (bHasPistol) Reserve += Rounds;
	else { bHasPistol = true; Loaded = FMath::Min(Rounds, MagazineSize); Reserve += Rounds - Loaded; }
	UpdateWeaponMeshes();
}

void AGTCharacter::GiveMelee(EGTMelee New, int32 Uses)
{
	Melee = New;
	MeleeUses = New == EGTMelee::Fists ? 0 : Uses;
	const TCHAR* Path = New == EGTMelee::Pipe ? TEXT("/Game/Weapons/Models/SM_GT_Pipe.SM_GT_Pipe") : TEXT("/Game/Weapons/Models/SM_GT_Knife.SM_GT_Knife");
	MeleeMesh->SetStaticMesh(New == EGTMelee::Fists ? nullptr : LoadObject<UStaticMesh>(nullptr, Path, nullptr, LOAD_Quiet | LOAD_NoWarn));
	UpdateWeaponMeshes();
}

void AGTCharacter::UpdateWeaponMeshes()
{
	const bool bShow = !IsHiding();
	const bool bPistolOut = bHasPistol && (bAiming || IsReloading());
	const bool bHandsFull = Held.IsValid();
	Gun->Show(bShow && bPistolOut);
	MeleeMesh->SetVisibility(bShow && !bPistolOut && !bHandsFull && Melee != EGTMelee::Fists);
}

void AGTCharacter::PlayMove(const TCHAR* Path, bool bWholeBody, float Rate, float BlendOut)
{
	if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(GetMesh()->GetAnimInstance())) Anim->PlayMove(LoadObject<UAnimSequence>(nullptr, Path), bWholeBody, Rate, 0.08f, BlendOut);
}

void AGTCharacter::OnAttack()
{
	if (IsBusy() || IsHiding()) return;
	if (Held.IsValid()) { DropHeld(true); return; }
	if (Gripped.IsValid()) return;
	if (bAiming) Shoot(); else if (!bInStory) Swing();
}

void AGTCharacter::OnReload()
{
	if (!bHasPistol || IsBusy() || IsReloading() || Loaded >= MagazineSize || Reserve <= 0) return;
	ReloadLeft = ReloadDuration;
	Gun->StartReload(ReloadDuration);
	UpdateWeaponMeshes();
	PlayMove(TEXT("/Game/Characters/Elias/Anims/Pistol/MM_Pistol_Reload"), false, 1.25f);
	MakeNoise(250.f);
}

void AGTCharacter::Shoot()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (IsReloading() || Now - LastShotTime < 0.28f) return;
	if (Loaded <= 0)
	{
		MakeNoise(150.f);
		LastShotTime = Now;
		Gun->Dry();
		if (AGTHud* Hud = AGTHud::Get(this)) Hud->Notify(Reserve > 0 ? TEXT("EMPTY - RELOAD [R]") : TEXT("NO ROUNDS"));
		return;
	}
	--Loaded;
	LastShotTime = Now;
	Kick = 1.f;
	// The view climbs over the next few pictures and gives most of it back, so the next shot wants a moment.
	Climb += FVector2D(FMath::FRandRange(-0.45f, 0.6f), FMath::FRandRange(1.9f, 2.4f));
	MakeNoise(ShotNoise);
	if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) ++Mode->Fired;

	const float Spread = FMath::DegreesToRadians(0.35f + GetVelocity().Size2D() * 0.008f);
	const FVector Start = Camera->GetComponentLocation();
	const FVector Direction = FMath::VRandCone(Camera->GetForwardVector(), Spread);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTShot), false, this);
	Params.bReturnFaceIndex = true;
	FHitResult Aim, Hit;
	// Find what the crosshair is on, then shoot at it from the body so cover in front of him counts.
	const FVector Far = Start + Direction * 8000.f;
	const FVector Target = GetWorld()->LineTraceSingleByChannel(Aim, Start + Direction * Boom->TargetArmLength * 0.8f, Far, GT_TRACE_WEAPON, Params) ? Aim.ImpactPoint : Far;
	FVector Muzzle = GetActorLocation() + FRotationMatrix(GetControlRotation()).GetUnitAxis(EAxis::Y) * 22.f * Shoulder;
	Muzzle.Z = PistolMesh->GetComponentLocation().Z + 6.f;
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, Muzzle + (Target - Muzzle) * 1.02f, GT_TRACE_WEAPON, Params);
	Gun->Fire(Loaded <= 0, Shoulder);
	if (!bHit) return;
	if (AGTEnemy* Enemy = Cast<AGTEnemy>(Hit.GetActor()))
	{
		LastHitMarkerTime = Now;
		FGTBlow Blow;
		Blow.Amount = PistolDamage;
		Blow.Bone = Hit.BoneName;
		Blow.Way = Direction;
		Blow.At = Hit.ImpactPoint;
		Blow.bBullet = true;
		Enemy->TakeHit(Blow);
	}
	else if (AGTInteractable* Thing = Cast<AGTInteractable>(Hit.GetActor())) Thing->Shot(Hit.ImpactPoint, Direction, 1400.f);
	if (!Hit.GetActor() || !Hit.GetActor()->IsA<AGTEnemy>()) FGTImpact::Bullet(GetWorld(), Hit, Direction);
}

void AGTCharacter::Swing()
{
	if (SwingLeft > 0.f || IsReloading()) return;
	const FMeleeStats& Stats = StatsFor(Melee);
	SwingLeft = Stats.Cooldown;
	bSwingPending = true;
	SwingWay = FRotator(0, GetControlRotation().Yaw, 0).Vector();
	SetActorRotation(SwingWay.Rotation());
	PlayMove(Melee == EGTMelee::Knife ? TEXT("/Game/Characters/Elias/Anims/Unarmed/Attack/MM_Attack_02") : TEXT("/Game/Characters/Elias/Anims/Unarmed/Attack/MM_Attack_01"), false, 1.5f);
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, this, &AGTCharacter::FinishSwing, SwingHitDelay, false);
}

void AGTCharacter::FinishSwing()
{
	if (!bSwingPending || IsBusy()) return;
	bSwingPending = false;
	const FMeleeStats& Stats = StatsFor(Melee);
	const FVector Forward = SwingWay;
	// A swing sends loose things flying too.
	TArray<FOverlapResult> Near;
	FCollisionQueryParams Sweep(SCENE_QUERY_STAT(GTSwing), false, this);
	GetWorld()->OverlapMultiByObjectType(Near, GetActorLocation() + Forward * 62.f + FVector(0, 0, 22), FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(42.f), Sweep);
	TSet<AGTInteractable*> Struck;
	for (const FOverlapResult& One : Near)
	{
		AGTInteractable* Thing = Cast<AGTInteractable>(One.GetActor());
		if (!Thing || Struck.Contains(Thing)) continue;
		Struck.Add(Thing);
		Thing->Shot(Thing->FocusPoint(), (Forward + FVector(0, 0, 0.25f)).GetSafeNormal(), 130.f + Stats.Damage * 12.f);
	}
	AGTEnemy* Best = nullptr;
	float BestDistance = 190.f;
	for (AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
	{
		if (!IsValid(Enemy) || !Enemy->CanSense()) continue;
		const FVector To = Enemy->GetActorLocation() - GetActorLocation();
		if (To.Size() < BestDistance && FVector::DotProduct(Forward, To.GetSafeNormal2D()) > 0.4f) { BestDistance = To.Size(); Best = Enemy; }
	}
	if (!Best) return;
	LastHitMarkerTime = GetWorld()->GetTimeSeconds();
	MakeNoise(Stats.Noise);
	FGTBlow Blow;
	Blow.Amount = Stats.Damage;
	Blow.Bone = TEXT("spine_04");
	Blow.Way = Forward;
	Blow.At = Best->GetActorLocation() + FVector(0, 0, 42.f) - Forward * 14.f;
	Blow.Stagger = Stats.Stagger;
	Best->TakeHit(Blow);
	if (Melee != EGTMelee::Fists && --MeleeUses <= 0)
	{
		if (AGTHud* Hud = AGTHud::Get(this)) Hud->Notify(Melee == EGTMelee::Pipe ? TEXT("PIPE BROKE") : TEXT("KNIFE BROKE"));
		GiveMelee(EGTMelee::Fists, 0);
	}
}

void AGTCharacter::TakeHit(float Amount, AActor* From)
{
	if (IsDead() || bTakedown) return;
	Health = FMath::Max(0.f, Health - Amount);
	LastHurtTime = GetWorld()->GetTimeSeconds();
	ReloadLeft = 0.f;
	GTSound::Play(this, TEXT("HurtHim"), GetPawnViewLocation(), IsDead() ? 1.f : 0.85f);
	if (From)
	{
		// The blow turns his head and the view with it.
		const FVector Way = GetActorLocation() - From->GetActorLocation();
		Climb += FVector2D(FVector::DotProduct(GetActorRightVector(), Way.GetSafeNormal2D()) * 5.f + FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-3.f, -1.5f));
		Jolt = FMath::Max(Jolt, 0.5f);
		Act.Stop(this, 0.15f);
		FGTImpact::Blood(GetWorld(), GetActorLocation() + FVector(0, 0, 40.f) - Way.GetSafeNormal2D() * 12.f, Way.GetSafeNormal2D(), 0.5f);
		LaunchCharacter((GetActorLocation() - From->GetActorLocation()).GetSafeNormal2D() * 260.f, true, false);
	}
	if (!IsDead()) return;
	Vault.Stop(this);
	Act.Stop(this);
	LetGo();
	StopReading();
	DropHeld(false);
	VaultWanted = 0.f;
	bAiming = false;
	UpdateWeaponMeshes();
	GetCharacterMovement()->DisableMovement();
	GetMesh()->SetCollisionProfileName(TEXT("Ragdoll"));
	GetMesh()->SetSimulatePhysics(true);
	if (AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>()) Mode->PlayerDied();
}

// ---------------------------------------------------------------- chip

void AGTCharacter::OnSweep()
{
	// Not in the opening: it costs health, and there is nothing there for it to find.
	if (!bSweepEnabled || bInStory || bDirected || IsDead() || IsHijacked(EGTHijack::Display)) return;
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - LastSweepTime < 1.2f) return;
	LastSweepTime = Now;
	for (AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
	{
		if (IsValid(Enemy) && Enemy->CanSense() && FVector::Dist(Enemy->GetActorLocation(), GetActorLocation()) < SweepRadius) Enemy->RevealedUntil = Now + 5.f;
	}
	Strain += SweepCost;
	if (Strain >= 100.f) Overload();
}

void AGTCharacter::Overload()
{
	Strain = 70.f;
	Hijack(int32(EGTHijack::Display | EGTHijack::Hearing), 4.f);
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->Notify(TEXT("OVERLOAD"));
	// The chip shouts: everything near turns toward him.
	for (AGTEnemy* Enemy : TArray<TObjectPtr<AGTEnemy>>(GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies()))
	{
		if (IsValid(Enemy) && FVector::Dist(Enemy->GetActorLocation(), GetActorLocation()) < 1600.f) Enemy->Investigate(GetActorLocation());
	}
	TakeHit(25.f, nullptr);
}

void AGTCharacter::Hijack(int32 Flags, float Seconds)
{
	const float Until = GetWorld()->GetTimeSeconds() + Seconds;
	for (EGTHijack One : { EGTHijack::Aim, EGTHijack::Hearing, EGTHijack::Display, EGTHijack::Limb })
	{
		if (Flags & int32(One)) HijackUntil.FindOrAdd(One) = Until;
	}
}

bool AGTCharacter::IsHijacked(EGTHijack What) const
{
	const float* Until = HijackUntil.Find(What);
	return Until && *Until > GetWorld()->GetTimeSeconds();
}

float AGTCharacter::HijackLeft() const
{
	float Left = 0.f;
	for (const TPair<EGTHijack, float>& One : HijackUntil) Left = FMath::Max(Left, One.Value - GetWorld()->GetTimeSeconds());
	return Left;
}

// ---------------------------------------------------------------- interact

AGTInteractable* AGTCharacter::FindInteractable() const
{
	if (IsBusy() || IsHiding()) return nullptr;
	if (FoundFrame == GFrameCounter) return Found.Get();
	FoundFrame = GFrameCounter;
	Found.Reset();
	if (Held.IsValid()) return nullptr;

	// What he is looking at, among what he could touch. A thing is easier to pick the larger it looks.
	const FVector Eye = Camera->GetComponentLocation(), Look = Camera->GetForwardVector(), Head = GetPawnViewLocation();
	struct FOption { AGTInteractable* Item; float Score; };
	TArray<FOption, TInlineAllocator<32>> Options;
	for (TActorIterator<AGTInteractable> It(GetWorld()); It; ++It)
	{
		if (!It->CanUse(this)) continue;
		const FVector At = It->FocusPoint();
		const FVector To = At - GetActorLocation();
		const bool bLarge = It->IsA<AGTDoor>() || It->IsA<AGTHideSpot>() || It->IsA<AGTPickup>();
		if (To.Size2D() > (bLarge ? UseRange : 145.f) || FMath::Abs(To.Z) > 160.f) continue;
		const FVector Seen = At - Eye;
		if (FVector::DotProduct(Seen, Look) < 20.f) continue;
		const float Angle = FMath::Acos(FMath::Clamp(float(FVector::DotProduct(Seen.GetSafeNormal(), Look)), -1.f, 1.f));
		const float Size = FMath::Min(0.16f, float(It->Mesh->Bounds.SphereRadius / Seen.Size()) * 0.5f);
		const AGTProp* Prop = Cast<AGTProp>(*It);
		const bool bWanted = Prop && Prop->bWanted;
		if (Angle - Size > (bLarge || bWanted ? 0.75f : 0.40f)) continue;
		Options.Add({ *It, FMath::Max(0.f, Angle - Size) + Angle + float(To.Size2D()) / 1800.f - (bWanted ? 0.6f : 0.f) });
	}
	Options.Sort([](const FOption& A, const FOption& B) { return A.Score < B.Score; });
	for (int32 i = 0; i < FMath::Min(Options.Num(), 5); ++i)
	{
		AGTInteractable* Item = Options[i].Item;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GTReach), false, this);
		Params.AddIgnoredActor(Item);
		if (AActor* Parent = Item->GetAttachParentActor()) Params.AddIgnoredActor(Parent);
		FHitResult Hit;
		// Nothing solid in between: no reaching through a closed cupboard. What he was asked for may lie under a table.
		const FVector At = Item->FocusPoint();
		const AGTProp* Prop = Cast<AGTProp>(Item);
		if (!(Prop && Prop->bWanted) && GetWorld()->LineTraceSingleByChannel(Hit, Head, At, ECC_Visibility, Params) && FVector::Dist(Hit.ImpactPoint, At) > 9.f) continue;
		Found = Item;
		break;
	}
	return Found.Get();
}

void AGTCharacter::OnInteractStart()
{
	if (JustResumed()) return;
	PressTime = 0.f;
	if (IsReading()) { StopReading(); return; }
	// Once the thing is in his hand the rest of the movement may be cut short, as it is by walking off.
	if (!bDirected) Act.WantsToGo(this);
	if (Act.IsActive() || bDirected) return;
	if (AGTProp* Prop = Held.Get()) { if (OnStow.IsBound() && OnStow.Execute(Prop)) return; if (!Act.Put(this, Prop)) DropHeld(false); return; }
	if (IsHiding()) { LeaveHiding(); return; }
	if (AGTEnemy* Target = FindTakedown()) { BeginTakedown(Target); return; }
	AGTInteractable* Item = FindInteractable();
	if (!Item) return;
	if (AGTHinge* Hinge = Cast<AGTHinge>(Item))
	{
		Gripped = Hinge;
		Hinge->bGrabbed = true;
		GripMoved = 0.f;
		GripLook = FVector2D::ZeroVector;
		return;
	}
	if (AGTProp* Prop = Cast<AGTProp>(Item); Prop && !Prop->FragileDevice.IsNone()) { LampPressed = Prop; return; }
	if (AGTProp* Prop = Cast<AGTProp>(Item); Prop && Prop->bReadable) { Read(Prop); return; }
	if ((Item->IsA<AGTProp>() || Item->IsA<AGTPickup>()) && Act.Take(this, Item)) return;
	if (Item->HoldSeconds <= 0.f) { Reach(Item->FocusPoint(), 0.32f); Item->Use(this); return; }
	Using = Item;
	InteractHeld = 0.f;
}

void AGTCharacter::OnInteractEnd()
{
	if (AGTHinge* Hinge = Gripped.Get())
	{
		Hinge->bGrabbed = false;
		if (PressTime < 0.28f && GripMoved < 4.f) { Hinge->Tap(this); Reach(Hinge->FocusPoint(), 0.3f); }
	}
	Gripped.Reset();
	if (AGTProp* Lamp = LampPressed.Get())
	{
		AGTDevice::Toggle(this, Lamp->FragileDevice);
		GTSound::Play(this, TEXT("Switch"), Lamp->GetActorLocation(), 0.8f);
		Reach(Lamp->FocusPoint(), 0.32f);
	}
	LampPressed.Reset();
	Using.Reset();
	InteractHeld = 0.f;
}

void AGTCharacter::LetGo()
{
	if (AGTHinge* Hinge = Gripped.Get()) Hinge->bGrabbed = false;
	Gripped.Reset();
	LampPressed.Reset();
	Using.Reset();
	InteractHeld = ReachLeft = 0.f;
}

void AGTCharacter::StandUp()
{
	UnCrouch();
	if (!IsCrouched()) return;
	// At once, and with the feet where they are. Left to itself it happens on his next step, and a scene may not give him one.
	const float Low = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	GetCharacterMovement()->UnCrouch(true);
	SetIsCrouched(false);
	AddActorWorldOffset(FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - Low), false, nullptr, ETeleportType::TeleportPhysics);
}

// ---------------------------------------------------------------- hands

void AGTCharacter::OnSpin(const FInputActionValue& Value) { HeldSpin += Value.Get<float>() * 18.f; }

void AGTCharacter::Reach(const FVector& At, float Seconds)
{
	ReachAt = At;
	ReachLeft = Seconds;
}

void AGTCharacter::PickUp(AGTProp* Prop)
{
	if (!Prop || Held.IsValid()) return;
	Held = Prop;
	bInHand = false;
	HeldSpin = HeldLost = 0.f;
	Prop->SetHeld(true, this);
	// It keeps the way it was standing, turned with him.
	HeldTurn = FRotator(0, GetControlRotation().Yaw, 0).Quaternion().Inverse() * Prop->Mesh->GetComponentQuat();
	if (Prop->Mesh->Bounds.SphereRadius <= 24.f && Prop->Mass <= 2.2f)
	{
		TakeInHand(Prop);
		GTSound::Play(this, TEXT("Cloth"), Prop->Mesh->Bounds.Origin, 0.25f, 1.3f);
		UpdateWeaponMeshes();
		return;
	}
	Grip->InterpolationSpeed = FMath::GetMappedRangeValueClamped(FVector2D(0.5f, 6.f), FVector2D(22.f, 8.f), Prop->Mass);
	Grip->GrabComponentAtLocationWithRotation(Prop->Mesh, NAME_None, Prop->Mesh->Bounds.Origin, Prop->Mesh->GetComponentRotation());
	GTSound::Play(this, TEXT("Cloth"), Prop->Mesh->Bounds.Origin, 0.25f, 1.3f);
	UpdateWeaponMeshes();
}

void AGTCharacter::TakeInHand(AGTProp* Prop)
{
	bInHand = true;
	HeldFor = CarryAlpha = 0.f;
	HeldSize = Prop->Mesh->Bounds.BoxExtent;
	HeldWas = Prop->Mesh->Bounds.Origin;
	HeldMiddle = Prop->Mesh->GetComponentTransform().InverseTransformPositionNoScale(HeldWas);
	HeldTurn = FRotator(0, GetActorRotation().Yaw, 0).Quaternion().Inverse() * Prop->Mesh->GetComponentQuat();
	Prop->Mesh->SetSimulatePhysics(false);
	Prop->Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prop->Mesh->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepWorldTransform, TEXT("hand_r"));
}

void AGTCharacter::KeepInHand()
{
	AGTProp* Prop = Held.Get();
	if (!Prop || bInHand) return;
	if (Grip->GetGrabbedComponent()) Grip->ReleaseComponent();
	TakeInHand(Prop);
}

void AGTCharacter::LeaveHand(AGTProp* Prop)
{
	Prop->Mesh->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
	if (Prop->IsBroken()) return;
	// In his hand it passes through walls. It must not become solid inside one: it goes as far as it gets on the way out from his body.
	const FBoxSphereBounds& Box = Prop->Mesh->Bounds;
	const FVector From(GetActorLocation().X, GetActorLocation().Y, Box.Origin.Z);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTLeaveHand), false, this);
	Params.AddIgnoredActor(Prop);
	// Only what would stop it: the areas that set things off are in the way of a trace, but nothing bumps into them.
	FCollisionObjectQueryParams Kinds(ECC_WorldStatic);
	Kinds.AddObjectTypesToQuery(ECC_WorldDynamic);
	TArray<FHitResult> Hits;
	GetWorld()->SweepMultiByObjectType(Hits, From, Box.Origin, FQuat::Identity, Kinds, FCollisionShape::MakeBox(Box.BoxExtent), Params);
	const FHitResult* Wall = Hits.FindByPredicate([](const FHitResult& Hit) { const UPrimitiveComponent* What = Hit.GetComponent(); return What && What->IsPhysicsCollisionEnabled() && What->GetCollisionResponseToChannel(ECC_PhysicsBody) == ECR_Block; });
	if (Wall) Prop->Mesh->AddWorldOffset((Wall->bStartPenetrating ? From : Wall->Location) - Box.Origin, false, nullptr, ETeleportType::TeleportPhysics);
	Prop->Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Prop->Mesh->SetSimulatePhysics(true);
}

void AGTCharacter::TickInHand(AGTProp* Prop, float DeltaTime)
{
	HeldFor += DeltaTime;
	Prop->bCareful = true;
	const FVector Ahead = GetActorForwardVector();
	// A glass is held round its middle. A plate by its rim, level, with the palm turned up under it.
	const float Rim = FGTAct::EdgeOf(HeldSize);
	const bool bFlat = Rim > 5.f && HeldSize.Z < 6.f;
	bGripPoint = bHandRides = true;
	HandFrom = GetActorTransform();
	// Elbow bent, the hand in front of his right hip.
	const FVector Beside = HandFrom.TransformPositionNoScale(bFlat ? FVector(29.f, 14.f, 13.f) : FVector(31.f, 17.f, 11.f)) - FVector(0, 0, IsCrouched() ? 22.f : 0.f);
	if (Act.IsActive())
	{
		CarryAlpha = Act.Carried();
		FVector Shelf;
		if (const float Way = Act.Straight(); Way >= 0.f) { HandAt[1] = FMath::Lerp(Beside, Act.HandPlace(), Way); HandAlpha[1] = 1.f; }
		else if (Act.FromShelf(Shelf)) { HandAt[1] = FMath::Lerp(Shelf - Act.InHand(), Beside, CarryAlpha); HandAlpha[1] = 1.f; }
		else
		{
			// The clip leads the hand between the touch and the place beside him.
			const float Touch = Act.HandAlpha(), Sum = Touch + CarryAlpha;
			if (Sum > 0.001f) HandAt[1] = (Act.HandPlace() * Touch + Beside * CarryAlpha) / Sum;
			HandAlpha[1] = FMath::Min(1.f, Sum);
		}
	}
	else
	{
		// A scene that moves his whole body moves the hand too.
		CarryAlpha = FMath::FInterpConstantTo(CarryAlpha, bDirected ? 0.f : 1.f, DeltaTime, 5.f);
		HandAt[1] = Beside;
		HandAlpha[1] = FMath::SmoothStep(0.f, 1.f, CarryAlpha);
		if (!bDirected && GetVelocity().Size2D() < 20.f) SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, GetControlRotation().Yaw, 0), DeltaTime, 7.f));
	}
	HandAlpha[0] = FMath::FInterpTo(HandAlpha[0], 0.f, DeltaTime, 8.f);
	HoldClose = FMath::FInterpTo(HoldClose, bFlat ? 0.55f : FMath::GetMappedRangeValueClamped(FVector2D(1.5f, 6.f), FVector2D(0.95f, 0.5f), float(FMath::Min(HeldSize.X, HeldSize.Y))), DeltaTime, 14.f);
	HoldTurn = FMath::FInterpTo(HoldTurn, bFlat ? -55.f : 0.f, DeltaTime, 9.f);

	// Fixed to the bone, so it cannot trail behind. It stays upright whatever the wrist does.
	const FTransform Hand = GetMesh()->GetSocketTransform(TEXT("hand_r"));
	const FQuat Turn = FRotator(0, GetActorRotation().Yaw + HeldSpin, 0).Quaternion() * HeldTurn;
	const FVector Middle = FMath::Lerp(HeldWas, Hand.TransformPositionNoScale(FGTAct::Grip) + Ahead * Rim, FMath::SmoothStep(0.f, 0.12f, HeldFor));
	Prop->Mesh->SetWorldLocationAndRotation(Middle - Turn.RotateVector(HeldMiddle), Turn);
}

void AGTCharacter::DropHeld(bool bThrow)
{
	AGTProp* Prop = Held.Get();
	Held.Reset();
	if (Grip->GetGrabbedComponent()) Grip->ReleaseComponent();
	const bool bWasInHand = bInHand;
	bInHand = false;
	if (!Prop) return;
	if (bWasInHand) LeaveHand(Prop);
	Prop->SetHeld(false, this);
	if (bThrow)
	{
		Prop->bCareful = false;
		const FVector Way = (Camera->GetForwardVector() + FVector(0, 0, 0.12f)).GetSafeNormal();
		Prop->Mesh->SetPhysicsLinearVelocity(Way * 860.f / FMath::Sqrt(FMath::Max(1.f, Prop->Mass)) + GetVelocity() * 0.5f);
		Prop->Mesh->AddAngularImpulseInDegrees(FMath::VRand() * 160.f, NAME_None, true);
		SetActorRotation(FRotator(0, GetControlRotation().Yaw, 0));
		Reach(GetPawnViewLocation() + Camera->GetForwardVector() * 85.f, 0.22f);
		GTSound::Play(this, TEXT("Whoosh"), GetActorLocation(), 0.5f);
	}
	else Prop->Mesh->SetPhysicsLinearVelocity(Prop->Mesh->GetPhysicsLinearVelocity().GetClampedToMaxSize(160.f));
	UpdateWeaponMeshes();
}

void AGTCharacter::SetDownAt(const FVector& Centre)
{
	AGTProp* Prop = Held.Get();
	if (!Prop) return;
	// Only if it got there: something may have been in the way.
	const bool bThere = FVector::Dist(Centre, Prop->Mesh->Bounds.Origin) < 45.f;
	DropHeld(false);
	if (!bThere) return;
	// Letting go may have moved it.
	Prop->Mesh->SetWorldLocation(Prop->Mesh->GetComponentLocation() + Centre - Prop->Mesh->Bounds.Origin, false, nullptr, ETeleportType::TeleportPhysics);
	Prop->Mesh->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Prop->Mesh->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	GTSound::Play(this, GTSound::Name(Prop->Surface), Centre, 0.14f, 1.1f);
	OnSetDown.ExecuteIfBound(Prop);
}

// ---------------------------------------------------------------- reading, and being directed

void AGTCharacter::Read(AGTProp* What)
{
	if (!What || IsBusy()) return;
	Book = What;
	const FTransform& Page = What->Mesh->GetComponentTransform();
	// Over the open pages, tilted the way a head is, with the text upright.
	const FVector Up = Page.GetUnitAxis(EAxis::Z), Top = Page.GetRotation().RotateVector(What->PageTop).GetSafeNormal();
	const FVector Centre = What->Mesh->Bounds.Origin;
	ReadFrom = Centre + Up * 31.f - Top * 15.f;
	ReadTurn = FRotationMatrix::MakeFromXZ(Centre + Up * 1.f - ReadFrom, Top).Rotator();
	GTSound::Play(this, TEXT("Paper"), Centre, 0.3f);
	OnRead.ExecuteIfBound(What, true);
}

void AGTCharacter::StopReading()
{
	if (AGTProp* What = Book.Get()) { GTSound::Play(this, TEXT("Paper"), What->Mesh->Bounds.Origin, 0.25f, 0.9f); OnRead.ExecuteIfBound(What, false); }
	Book.Reset();
}

UGTFaceInstance* AGTCharacter::Mien() const { const USkeletalMeshComponent* Face = BodyParts.IsEmpty() ? nullptr : Cast<USkeletalMeshComponent>(BodyParts[0]); return Face ? Cast<UGTFaceInstance>(Face->GetAnimInstance()) : nullptr; }

void AGTCharacter::Direct(bool bOn)
{
	bDirected = bOn;
	if (!bOn) { if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) Anim->StopAllMontages(0.4f); return; }
	// Whatever he was in the middle of would go on moving him, away from where the scene puts him.
	Act.Stop(this);
	Vault.Stop(this);
	bVaulting = false;
	VaultWanted = 0.f;
	LetGo();
	StopReading();
	StandUp();
	bWantsAim = bWantsSprint = bAiming = bSprinting = false;
	GetCharacterMovement()->StopMovementImmediately();
}

void AGTCharacter::Perform(const FString& Clip, bool bLoop, float BlendIn, float BlendOut, bool bLedHands)
{
	// On a cut the new pose has to be there at once, or the old one shows for a frame.
	auto Refresh = [this]
	{
		// The body first: the head takes its place from it.
		TArray<USkeletalMeshComponent*> Parts;
		GetComponents(Parts);
		Parts.Remove(GetMesh());
		Parts.Insert(GetMesh(), 0);
		for (USkeletalMeshComponent* Part : Parts) if (Part->GetSkeletalMeshAsset() && !Part->LeaderPoseComponent.IsValid()) { Part->TickAnimation(0.f, false); Part->RefreshBoneTransforms(); }
	};
	if (Clip.IsEmpty()) { if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) { Anim->StopAllMontages(0.f); Refresh(); } return; }
	const FString Path = FString::Printf(TEXT("/Game/Characters/Elias/Anims/Acts/%s.%s"), *Clip, *Clip);
	UAnimSequence* Move = LoadObject<UAnimSequence>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance(); Anim && Move)
		// Without a blend at the end he holds the last pose until he is told something else.
		if (UAnimMontage* Doing = Anim->PlaySlotAnimationAsDynamicMontage(Move, bLedHands ? TEXT("Upper") : TEXT("DefaultSlot"), BlendIn, BlendOut, 1.f, bLoop ? 10000 : 1); Doing && !bLoop && BlendOut <= 0.f) if (FAnimMontageInstance* Now = Anim->GetActiveInstanceForMontage(Doing)) Now->bEnableAutoBlendOut = false;
	if (BlendIn <= 0.f) Refresh();
}

void AGTCharacter::SetShot(const FVector& At, const FRotator& Turn, float Fov, float Alpha, float Stops) { ShotStops = Stops; ShotAt = At; ShotTurn = Turn; ShotFov = Fov; ShotAlpha = Alpha; }

void AGTCharacter::CalcCamera(float DeltaTime, FMinimalViewInfo& Out)
{
	Super::CalcCamera(DeltaTime, Out);
	ReadAlpha = FMath::FInterpConstantTo(ReadAlpha, IsReading() ? 1.f : 0.f, DeltaTime, 2.2f);
	auto Blend = [&Out](const FVector& At, const FRotator& Turn, float Fov, float Alpha)
	{
		if (Alpha <= 0.f) return;
		const float A = FMath::SmoothStep(0.f, 1.f, Alpha);
		Out.Location = FMath::Lerp(Out.Location, At, A);
		Out.Rotation = FQuat::Slerp(Out.Rotation.Quaternion(), Turn.Quaternion(), A).Rotator();
		Out.FOV = FMath::Lerp(Out.FOV, Fov, A);
	};
	Blend(ReadFrom, ReadTurn, 52.f, ReadAlpha);
	const float Stops = ShotStops * ShotAlpha;
	if (ReadAlpha > 0.f || Stops != 0.f || ShotFocus > 0.f) Out.PostProcessBlendWeight = 1.f;
	if (ShotFocus > 0.f && ShotAlpha > 0.5f)
	{
		Out.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = Out.PostProcessSettings.bOverride_DepthOfFieldFstop = Out.PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
		Out.PostProcessSettings.DepthOfFieldFocalDistance = ShotFocus;
		Out.PostProcessSettings.DepthOfFieldFstop = ShotStop;
		Out.PostProcessSettings.DepthOfFieldSensorWidth = 24.9f;
	}
	if (ReadAlpha > 0.f || Stops != 0.f)
	{
		// His eyes get used to the white page under the lamp. The room itself is at -2.6, see build_home_map.py.
		Out.PostProcessBlendWeight = 1.f;
		Out.PostProcessSettings.bOverride_AutoExposureBias = true;
		Out.PostProcessSettings.AutoExposureBias = PlaceExposure + FMath::Lerp(0.f, -1.5f, FMath::SmoothStep(0.f, 1.f, ReadAlpha)) + Stops;
	}
	Blend(ShotAt, ShotTurn, ShotFov, ShotAlpha);
	if (Jolt > 0.001f)
	{
		const float T = GetWorld()->GetTimeSeconds() * 9.f, J = Jolt * Jolt;
		auto Wave = [T](float Seed) { return FMath::PerlinNoise1D(T + Seed) + 0.5f * FMath::PerlinNoise1D(T * 2.3f + Seed * 3.f); };
		Out.Location += Out.Rotation.RotateVector(FVector(0.f, Wave(1.f), Wave(31.f))) * 9.f * J;
		Out.Rotation += FRotator(Wave(57.f) * 2.2f, Wave(83.f) * 1.6f, Wave(11.f) * 3.f) * J;
		Jolt = FMath::Max(0.f, Jolt - DeltaTime * 0.9f);
	}
}

bool AGTCharacter::HasMagazineInHand() const { return Gun->HasFresh(); }

bool AGTCharacter::IsPressing() const
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	return PC && (PC->IsInputKeyDown(EKeys::E) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Top));
}

void AGTCharacter::TickHands(float DeltaTime)
{
	PressTime += DeltaTime;
	if (LampPressed.IsValid() && PressTime > 0.28f) { AGTProp* Lamp = LampPressed.Get(); LampPressed.Reset(); PickUp(Lamp); }
	const FVector Right = FRotationMatrix(FRotator(0, GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::Y);
	FVector Want[2] = { HandAt[0], HandAt[1] };
	bool bUse[2] = { false, false };
	bGripPoint = bGripBoth = bHandRides = false;
	if (AGTProp* Prop = Held.Get(); Prop && bInHand) { TickInHand(Prop, DeltaTime); return; }
	HoldClose = FMath::FInterpTo(HoldClose, 0.f, DeltaTime, 10.f);
	HoldTurn = FMath::FInterpTo(HoldTurn, 0.f, DeltaTime, 10.f);

	if (HoldFirm[0] > 0.f || HoldFirm[1] > 0.f)
	{
		bGripPoint = bGripBoth = true;
		for (int32 i = 0; i < 2; ++i) { HandAt[i] = HoldAt[i]; HandAlpha[i] = HoldFirm[i]; HoldFirm[i] = 0.f; }
		return;
	}
	if (AGTProp* Prop = Held.Get())
	{
		const FRotator View(FMath::Clamp(FRotator::NormalizeAxis(GetControlRotation().Pitch), -68.f, 45.f), GetControlRotation().Yaw, 0);
		const FBoxSphereBounds& Box = Prop->Mesh->Bounds;
		const float Wide = FMath::Min(float(Box.SphereRadius), 46.f);
		// Further out when he looks down, so a thing can be put back on the floor or a low table.
		const float Far = 46.f + Wide * 0.85f + FMath::Max(0.f, -View.Pitch - 12.f) * 0.75f;
		FVector At = GetActorLocation() + FVector(0, 0, IsCrouched() ? 14.f : 36.f) + View.Vector() * Far + Right * ShoulderNow * (Wide < 16.f ? 16.f : 5.f);
		// Never further than his arm, measured to the side of the thing he holds.
		const FVector ArmFrom = GetActorLocation() + FVector(0, 0, IsCrouched() ? 14.f : 50.f) + Right * (Wide > 24.f ? 0.f : ShoulderNow * 19.f);
		At = ArmFrom + (At - ArmFrom).GetClampedToMaxSize(46.f + FMath::Min(Wide, 24.f));
		const FQuat Turn = FRotator(0, GetControlRotation().Yaw + HeldSpin, 0).Quaternion() * HeldTurn;
		Prop->bCareful = Act.IsActive();
		if (Act.IsActive())
		{
			// While he takes it or sets it down it goes with his hand: where the clip has it, but the exact spot at the touch.
			UGTAnimInstance* Anim = Cast<UGTAnimInstance>(GetMesh()->GetAnimInstance());
			const float Carry = Act.Carried();
			FVector Along;
			if (const float Way = Act.Straight(); Way >= 0.f)
			{
				At = FMath::Lerp(At, Act.HandPlace() + Act.InHand(), Way);
				// It goes no further than his arm until he has leaned in.
				const FVector UpperArm = GetMesh()->GetSocketLocation(TEXT("upperarm_r")), Elbow = GetMesh()->GetSocketLocation(TEXT("lowerarm_r"));
				const float Arm = FVector::Dist(UpperArm, Elbow) + FVector::Dist(Elbow, GetMesh()->GetSocketLocation(TEXT("hand_r"))) + 5.f;
				const FVector Off = At - Act.InHand() - UpperArm;
				At += (Off.GetClampedToMaxSize(Arm) - Off) * (1.f - FMath::SmoothStep(0.85f, 1.f, Way));
			}
			else if (Act.FromShelf(Along)) At = FMath::Lerp(Along, At, Carry);
			else
			{
				if (Anim) At = FMath::Lerp(Anim->ClipGrip() + Act.InHand(), At, Carry);
				At = FMath::Lerp(At, Act.HandPlace() + Act.InHand(), Act.HandAlpha());
			}
			// Put there, not pulled: a spring would trail behind the hand.
			const FTransform& Was = Prop->Mesh->GetComponentTransform();
			Prop->Mesh->SetWorldLocationAndRotation(At - Turn.RotateVector(Was.InverseTransformPositionNoScale(Box.Origin)), Turn, false, nullptr, ETeleportType::TeleportPhysics);
			Prop->Mesh->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Prop->Mesh->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			if (Act.IsPutting()) Prop->Mesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
			Grip->SetTargetLocationAndRotation(At, Turn.Rotator());
			bGripPoint = true;
			HandAt[1] = At - Act.InHand();
			HandAlpha[1] = 1.f;
			HandAt[0] = At - Right * (FMath::Min(Wide, 24.f) + 2.f);
			HandAlpha[0] = Wide > 24.f || Prop->Mass > 2.2f ? Carry : 0.f;
			return;
		}
		Grip->SetTargetLocationAndRotation(At, Turn.Rotator());
		// Snagged on something and left behind.
		HeldLost = FVector::Dist(Box.Origin, At) > 75.f ? HeldLost + DeltaTime : 0.f;
		if (HeldLost > 0.5f) DropHeld(false);

		const FVector Ahead = View.Vector();
		const FVector Span(FMath::Abs(Right.X) * Box.BoxExtent.X + FMath::Abs(Right.Y) * Box.BoxExtent.Y, 0, 0);
		const bool bBoth = Wide > 24.f || Prop->Mass > 2.2f;
		const int32 Near = ShoulderNow >= 0.f ? 1 : 0;
		for (int32 i = 0; i < 2; ++i)
		{
			if (!bBoth && i != Near) continue;
			const float Side = i == 1 ? 1.f : -1.f;
			bUse[i] = true;
			Want[i] = Box.Origin + Right * Side * (FMath::Min(float(Span.X), 24.f) + 2.f) - Ahead * 3.f;
			if (!bBoth && i == 1) { bGripPoint = true; Want[i] = Box.Origin - GetActorForwardVector() * FGTAct::EdgeOf(Box.BoxExtent); }
		}
		// Carrying, he faces where he looks.
		if (GetVelocity().Size2D() < 20.f) SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, GetControlRotation().Yaw, 0), DeltaTime, 7.f));
	}
	else if (Act.IsActive())
	{
		bGripPoint = true;
		HandAt[1] = Act.HandPlace();
		HandAlpha[1] = Act.HandAlpha();
		HandAlpha[0] = FMath::FInterpTo(HandAlpha[0], 0.f, DeltaTime, 8.f);
		return;
	}
	else if (AGTHinge* Hinge = Gripped.Get())
	{
		const FVector At = Hinge->FocusPoint(), Way = Hinge->HandleDirection();
		const FRotationMatrix View(GetControlRotation());
		const FVector Ahead = View.GetUnitAxis(EAxis::X).GetSafeNormal2D();
		// The handle goes the way the mouse goes on screen; up and down also push and pull. Walking drags it along.
		const float ByMouse = (FVector::DotProduct(Way, View.GetUnitAxis(EAxis::Y)) * GripLook.X + (FVector::DotProduct(Way, View.GetUnitAxis(EAxis::Z)) + FVector::DotProduct(Way, Ahead)) * GripLook.Y) * 1.7f;
		const float ByFeet = FVector::DotProduct(Way, GetVelocity()) * DeltaTime;
		GripLook = FVector2D::ZeroVector;
		GripMoved += FMath::Abs(ByMouse) + FMath::Abs(ByFeet);
		if (PressTime > 0.12f || FMath::Abs(ByMouse) > 0.5f) Hinge->Drag(ByMouse + ByFeet, DeltaTime);
		const int32 Hand = FVector::DotProduct(At - GetActorLocation(), GetActorRightVector()) >= 0.f ? 1 : 0;
		bUse[Hand] = true;
		Want[Hand] = At;
		if (GetVelocity().Size2D() < 20.f) SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, (At - GetActorLocation()).Rotation().Yaw, 0), DeltaTime, 7.f));
		if (FVector::Dist2D(At, GetActorLocation()) > 165.f) { GripMoved = 100.f; OnInteractEnd(); }
	}
	else if (ReachLeft > 0.f)
	{
		ReachLeft -= DeltaTime;
		const int32 Hand = FVector::DotProduct(ReachAt - GetActorLocation(), GetActorRightVector()) >= 0.f ? 1 : 0;
		bUse[Hand] = true;
		Want[Hand] = ReachAt;
	}
	for (int32 i = 0; i < 2; ++i)
	{
		// An arm does not stretch after a thing that trails behind, or reach for it through his own back.
		const FVector Off = Want[i] - GetActorLocation() - FVector(0, 0, IsCrouched() ? 14.f : 50.f) - GetActorRightVector() * (i == 1 ? 19.f : -19.f);
		if (bUse[i] && (Off.Size() > 105.f || FVector::DotProduct(Off, GetActorForwardVector()) < -15.f)) bUse[i] = false;
		if (bUse[i]) HandAt[i] = HandAlpha[i] < 0.02f ? Want[i] : FMath::VInterpTo(HandAt[i], Want[i], DeltaTime, 28.f);
		HandAlpha[i] = FMath::FInterpTo(HandAlpha[i], bUse[i] ? 1.f : 0.f, DeltaTime, bUse[i] ? 13.f : 8.f);
	}
}

// ---------------------------------------------------------------- tick

void AGTCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (VaultWanted > 0.f)
	{
		VaultWanted -= DeltaTime;
		const FVector Input = GetLastMovementInputVector().GetSafeNormal2D();
		if (!IsBusy() && !IsHiding() && Vault.TryStart(this, Input.IsNearlyZero() ? GetActorForwardVector() : Input, 115.f))
		{
			VaultWanted = 0.f;
			DropHeld(false);
			bAiming = false;
			UpdateWeaponMeshes();
			MakeNoise(bSprinting ? 700.f : 420.f);
		}
	}
	Act.Tick(this, DeltaTime);
	Vault.Tick(this, DeltaTime);
	bVaulting = Vault.IsActive();
	if (bTakedown) TickTakedown(DeltaTime);

	SwingLeft = FMath::Max(0.f, SwingLeft - DeltaTime);
	Strain = FMath::Max(0.f, Strain - StrainRecovery * DeltaTime);
	if (ReloadLeft > 0.f && (ReloadLeft -= DeltaTime) <= 0.f)
	{
		const int32 Take = FMath::Min(MagazineSize - Loaded, Reserve);
		Loaded += Take;
		Reserve -= Take;
	}

	if (AGTInteractable* Item = Using.Get())
	{
		if (FindInteractable() != Item) OnInteractEnd();
		else if ((InteractHeld += DeltaTime) >= Item->HoldSeconds) { Item->Use(this); OnInteractEnd(); }
	}

	const bool bLimb = IsHijacked(EGTHijack::Limb);
	const bool bCanAct = !IsBusy() && !IsHiding();
	const bool bWasAiming = bAiming;
	bAiming = bWantsAim && bHasPistol && bCanAct && !Held.IsValid() && !Gripped.IsValid() && !IsHijacked(EGTHijack::Aim);
	const float Load = Held.IsValid() ? Held->Mass : 0.f;
	bSprinting = bWantsSprint && bCanAct && !bAiming && Load < 3.f && !Gripped.IsValid() && !bLimb && GetVelocity().Size2D() > 50.f;
	if (bSprinting && IsCrouched()) UnCrouch();

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = (bAiming ? AimSpeed : bSprinting ? SprintSpeed : WalkSpeed) * (bLimb ? 0.55f : 1.f) * (Gripped.IsValid() ? 0.5f : 1.f - FMath::Min(0.4f, Load * 0.05f));
	Move->MaxWalkSpeedCrouched = (bAiming ? AimSpeed * 0.7f : CrouchSpeed) * (bLimb ? 0.6f : 1.f);
	// Whoever strikes while he steps back still faces what he strikes at. Otherwise he turns away first, and hits nothing.
	const bool bStriking = SwingLeft > StatsFor(Melee).Cooldown * 0.35f;
	Move->bOrientRotationToMovement = !bAiming && !bStriking;
	if (bAiming) SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, GetControlRotation().Yaw, 0), DeltaTime, 16.f));
	if (bAiming != bWasAiming) UpdateWeaponMeshes();

	TickHands(DeltaTime);
	TickHeldWeapon(DeltaTime);
	TickFootsteps(DeltaTime);
	TickCamera(DeltaTime);
}

float AGTCharacter::GunKick() const { return Gun->Recoil(); }
float AGTCharacter::GunTwist() const { return Gun->Twist(); }
void AGTCharacter::LeadLeftHand(FTransform& At, float& Much, FVector& Aside) const { Gun->LeadLeft(At, Much, Aside); }

void AGTCharacter::TickHeldWeapon(float DeltaTime)
{
	if (!IsReloading()) Gun->StopReload();
	const FVector2D Up = Climb * FMath::Min(1.f, DeltaTime * 26.f), Down = Settle * FMath::Min(1.f, DeltaTime * 5.f);
	Climb -= Up;
	Settle += Up * 0.72f - Down;
	if (!Controller || (Up - Down).IsNearlyZero(0.0001f)) return;
	FRotator View = GetControlRotation();
	View.Pitch += Up.Y - Down.Y;
	View.Yaw += Up.X - Down.X;
	Controller->SetControlRotation(View);
}

void AGTCharacter::TickCamera(float DeltaTime)
{
	ShoulderNow = FMath::FInterpTo(ShoulderNow, Shoulder, DeltaTime, 9.f);
	Kick = FMath::FInterpTo(Kick, 0.f, DeltaTime, 10.f);
	const bool bClose = bAiming || bTakedown;
	// Looking down at a drawer or a table the camera comes in over his shoulder instead of climbing to the ceiling.
	const float Down = FMath::SmoothStep(12.f, 55.f, float(-FRotator::NormalizeAxis(GetControlRotation().Pitch)));
	const float Arm = bClose ? 150.f : (bSprinting ? 285.f : IsCrouched() ? 215.f : 250.f) * FMath::Lerp(1.f, 0.46f, Down);
	Boom->bDoCollisionTest = !IsHiding();
	Boom->bEnableCameraLag = !IsHiding();
	if (IsHiding())
	{
		// Looking out from just inside the locker door.
		Boom->TargetArmLength = 0.f;
		Boom->SocketOffset = FVector::ZeroVector;
		Boom->TargetOffset = HideSpot->GetActorForwardVector() * 52.f + FVector(0, 0, 60);
		Camera->SetFieldOfView(82.f);
		return;
	}
	Boom->TargetOffset = FVector::ZeroVector;
	Boom->TargetArmLength = FMath::FInterpTo(Boom->TargetArmLength, Arm - Kick * 8.f, DeltaTime, 9.f);
	// Crouched, he sits low when still and rises when he creeps.
	const float Creep = FMath::Clamp(GetVelocity().Size2D() / 100.f, 0.f, 1.f);
	const float Up = !IsCrouched() ? FMath::Lerp(62.f, 30.f, bClose ? 0.f : Down) : bAiming ? FMath::Lerp(50.f, 82.f, Creep) : FMath::Lerp(52.f, 66.f, Creep);
	const FVector Offset(0, ShoulderNow * (bClose ? 62.f : FMath::Lerp(55.f, 26.f, Down)), Up);
	Boom->SocketOffset = FMath::VInterpTo(Boom->SocketOffset, Offset, DeltaTime, 10.f);
	// The edge light hangs on the camera's arm. It stays as far behind him when the camera comes in, or it burns out his hair and back.
	const float Behind = FVector::DotProduct(Boom->GetComponentLocation() - Camera->GetComponentLocation(), Camera->GetForwardVector());
	Edge->SetRelativeLocation(FVector(Behind - 360.f, -130, 130));
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, bAiming ? 62.f : bSprinting ? 84.f : 78.f, DeltaTime, 9.f));
	// Backed against a wall the camera ends up inside his head.
	const bool bInHead = FVector::Dist(Camera->GetComponentLocation(), GetPawnViewLocation()) < 45.f;
	GetMesh()->SetOwnerNoSee(bInHead);
	for (UPrimitiveComponent* Part : BodyParts) Part->SetOwnerNoSee(bInHead);
	if (IsHijacked(EGTHijack::Aim) || IsHijacked(EGTHijack::Limb))
	{
		const float T = GetWorld()->GetTimeSeconds();
		AddControllerYawInput(FMath::PerlinNoise1D(T * 1.7f) * 22.f * DeltaTime);
		AddControllerPitchInput(FMath::PerlinNoise1D(T * 1.3f + 40.f) * 12.f * DeltaTime);
	}
}

// ---------------------------------------------------------------- checkpoints

FGTPlayerSnapshot AGTCharacter::TakeSnapshot() const
{
	FGTPlayerSnapshot Out;
	Out.Transform = IsHiding() ? BeforeHiding : GetActorTransform();
	// He stands when he comes back, so a crouched place would put his feet in the floor.
	Out.Transform.AddToTranslation(FVector(0, 0, GetDefaultHalfHeight() - GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	Out.Control = GetControlRotation();
	Out.Health = FMath::Max(Health, 50.f);
	Out.bHasPistol = bHasPistol;
	Out.Loaded = Loaded;
	Out.Reserve = Reserve;
	Out.Melee = Melee;
	Out.MeleeUses = MeleeUses;
	return Out;
}

void AGTCharacter::RestoreSnapshot(const FGTPlayerSnapshot& In)
{
	LeaveHiding();
	DropHeld(false);
	GetMesh()->SetSimulatePhysics(false);
	GetMesh()->SetCollisionProfileName(TEXT("CharacterMesh"));
	GetMesh()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	GetMesh()->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepRelativeTransform);
	StandUp();
	GetMesh()->SetRelativeLocationAndRotation(MeshAt, FRotator(0, -90, 0));
	GetMesh()->SetRelativeScale3D(FVector::OneVector);
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) Anim->StopAllMontages(0.f);

	Vault.Stop(this);
	Act.Stop(this, 0.f);
	StopReading();
	VaultWanted = 0.f;
	bVaulting = bTakedown = bAiming = bSprinting = bSwingPending = false;
	if (AGTEnemy* Target = TakedownTarget.Get()) GetCapsuleComponent()->IgnoreActorWhenMoving(Target, false);
	TakedownTarget.Reset();
	LetGo();
	HijackUntil.Reset();
	ReloadLeft = SwingLeft = Strain = 0.f;
	SetActorEnableCollision(true);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	GetCharacterMovement()->StopMovementImmediately();

	SetActorTransform(In.Transform, false, nullptr, ETeleportType::ResetPhysics);
	if (GetController()) GetController()->SetControlRotation(In.Control);
	Health = In.Health;
	bHasPistol = In.bHasPistol;
	Loaded = In.Loaded;
	Reserve = In.Reserve;
	GiveMelee(In.Melee, In.MeleeUses);
}
