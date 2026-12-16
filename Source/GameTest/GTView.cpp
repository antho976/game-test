#include "GTView.h"
#include "AnimationRuntime.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GTClothes.h"
#include "GTGun.h"
#include "GTHome.h"
#include "GTImpact.h"
#include "GTTypes.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "TwoBoneIK.h"
#include "GTViewPistol.inl"
#include "GTViewRifle.inl"

static TAutoConsoleVariable<int32> CVarRangeRobot(TEXT("gt.Range"), 0, TEXT("1: nobody plays, the gun is shown: draw, shots, both reloads, aiming, running. Then both reloads slowly. 2: the keys a player would press, pressed for him, to test that they work. 3: the rifle is shown."));
static constexpr float Lens = 64.f;
enum { ClipRest, ClipDraw, ClipReload, ClipReloadEmpty };

/** Everything that makes one gun feel unlike another. Pushes are speeds given to the springs: cm/s and degrees/s. */
struct FGTViewKind
{
	const TCHAR* Name;
	const FGTViewPlaces& Places;
	const TCHAR* Frame; const TCHAR* Trigger; const TCHAR* Hammer; const TCHAR* Magazine; const TCHAR* Slide; const TCHAR* Clips;
	int32 Rounds;
	float Every;                              // seconds from shot to shot
	bool bOn;                                 // fires on while the trigger is held
	bool bStaysOpen;                          // after the last round
	FVector Back, BackLoose;                  // ahead, right, up
	FVector Turn, TurnLoose;                  // yaw, pitch, roll
	float View, Heavy, Lens, Hard;            // the head's nod, how much it lags behind a look, the lens in the sights, what it does to what it hits
	FVector TriggerAt, Muzzle, Port;
	float Travel, CaseLong, Tail, Bright;
	const TCHAR* Shot;
};
static const FGTViewKind Kinds[] = {
	{ TEXT("Pistol"), PistolPlaces, TEXT("/Game/Weapons/View/SM_GT_ViewFrame.SM_GT_ViewFrame"), TEXT("/Game/Weapons/View/SM_GT_ViewTrigger.SM_GT_ViewTrigger"), TEXT("/Game/Weapons/View/SM_GT_ViewHammer.SM_GT_ViewHammer"),
		TEXT("/Game/Weapons/Models/SM_GT_PistolMag.SM_GT_PistolMag"), TEXT("/Game/Weapons/Models/SM_GT_PistolSlide.SM_GT_PistolSlide"), TEXT(""),
		8, 0.14f, false, true, FVector(-62.f, 0.f, 62.f), FVector(0.f, 8.f, 0.f), FVector(8.f, 440.f, 10.f), FVector(52.f, 0.f, 80.f), 26.f, 1.f, 68.f, 260.f,
		FVector(2.3f, 0, 3.4f), FVector(13.4f, 0.f, 6.6f), FVector(3.4f, 1.6f, 7.8f), 3.3f, 1.f, 0.8f, 1.f, TEXT("GunShot") },
	{ TEXT("Rifle"), RiflePlaces, TEXT("/Game/Weapons/View/SM_GT_RifleFrame.SM_GT_RifleFrame"), TEXT("/Game/Weapons/View/SM_GT_RifleTrigger.SM_GT_RifleTrigger"), nullptr,
		TEXT("/Game/Weapons/View/SM_GT_RifleMag.SM_GT_RifleMag"), TEXT("/Game/Weapons/View/SM_GT_RifleBolt.SM_GT_RifleBolt"), TEXT("rifle_"),
		30, 0.1f, true, false, FVector(-82.f, 0.f, 10.f), FVector(14.f, 14.f, 8.f), FVector(6.f, 118.f, -14.f), FVector(48.f, 34.f, 95.f), 15.f, 1.3f, 60.f, 330.f,
		FVector(2.2f, 0, 3.7f), FVector(55.f, 0.f, 9.25f), FVector(7.8f, 2.2f, 9.9f), 7.2f, 1.9f, 0.22f, 1.35f, TEXT("RifleShot") } };

/** Where the aim goes while he holds the trigger down: degrees per shot, right and up. Fast at first, then he has it. The same every time, so that a hand can learn it. */
static FVector2D Climbs(int32 Shot)
{
	static const float Right[] = { 0.f, 0.05f, -0.08f, 0.12f, 0.26f, 0.32f, 0.24f, -0.05f, -0.30f, -0.40f, -0.34f, -0.10f, 0.20f, 0.34f, 0.30f, 0.10f };
	return FVector2D(Right[Shot % UE_ARRAY_COUNT(Right)], Shot < 2 ? 0.75f : Shot < 7 ? 0.62f : Shot < 13 ? 0.30f : 0.12f);
}

// ---------------------------------------------------------------- arms

void FGTViewProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	N = CastChecked<UGTViewInstance>(Instance)->N;
}

void FGTViewProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();
	const FBoneContainer& Bones = GetRequiredBones();
	auto Find = [&](const TCHAR* Name) { const int32 I = Bones.GetPoseBoneIndexForBoneName(Name); return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(I)); };
	static const TCHAR* const Names[2][3] = { { TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l") }, { TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r") } };
	for (int32 s = 0; s < 2; ++s) for (int32 i = 0; i < 3; ++i) Arm[s][i] = Find(Names[s][i]);
	Index2 = Find(TEXT("index_02_r"));
	Index3 = Find(TEXT("index_03_r"));
}

static FTransform PlaceOf(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
{
	FTransform Out = FTransform::Identity;
	for (; Bone != INDEX_NONE; Bone = Pose.GetParentBoneIndex(Bone)) Out = Out * Pose[Bone];
	return Out;
}

/** The same way off from where it rests, starting at another place. Much: how much of it. */
static FTransform Moved(const FTransform& Clip, const FTransform& HipAt, const FTransform& To, float Much)
{
	const FQuat Turn = FQuat::Slerp(FQuat::Identity, HipAt.GetRotation().Inverse() * Clip.GetRotation(), Much);
	return FTransform(To.GetRotation() * Turn, To.GetLocation() + (Clip.GetLocation() - HipAt.GetLocation()) * Much);
}

bool FGTViewProxy::Evaluate(FPoseContext& Output)
{
	if (!N.Rest || !N.Places) { Output.ResetToRefPose(); return true; }
	FAnimationPoseData Out(Output);
	N.Rest->GetAnimationPose(Out, FAnimExtractContext(0.0));
	auto Add = [&](const TObjectPtr<UAnimSequence>& Clip, float At, float Much)
	{
		if (!Clip || Much < 0.001f) return;
		FPoseContext One(Output), Both(Output);
		FAnimationPoseData A(One), B(Both);
		Clip->GetAnimationPose(A, FAnimExtractContext(double(At)));
		if (Much > 0.999f) { Output.Pose.CopyBonesFrom(One.Pose); return; }
		FAnimationRuntime::BlendTwoPosesTogether(A, Out, Much, B);
		Output.Pose.CopyBonesFrom(Both.Pose);
	};
	Add(N.Old, N.OldAt, N.OldMuch);
	Add(N.Now, N.NowAt, N.NowMuch);
	if (Arm[0][2] == INDEX_NONE || Arm[1][2] == INDEX_NONE) return true;
	if (Index2 != INDEX_NONE) Output.Pose[Index2].SetRotation(Output.Pose[Index2].GetRotation() * FQuat(N.Places->Squeeze2.GetSafeNormal(), FMath::DegreesToRadians(9.f * N.Squeeze)));
	if (Index3 != INDEX_NONE) Output.Pose[Index3].SetRotation(Output.Pose[Index3].GetRotation() * FQuat(N.Places->Squeeze3.GetSafeNormal(), FMath::DegreesToRadians(7.f * N.Squeeze)));

	// Where the clip has the gun, as the eye sees it, and where it belongs now.
	const FTransform EyeAt(FRotator(0, 90, 0), N.Places->EyeInMesh);
	const FTransform Was = N.Places->GunInRight * PlaceOf(Output.Pose, Arm[1][2]);
	const FTransform Clip = Was.GetRelativeTransform(EyeAt);
	FTransform Want = Clip;
	if (N.Aim > 0.001f) Want.BlendWith(Moved(Clip, N.Places->HipAt, N.Places->SightsAt, 0.55f), N.Aim);
	if (N.Run > 0.001f) Want.BlendWith(Moved(Clip, N.Places->HipAt, N.Places->RunAt, 0.7f), N.Run);
	Want.SetRotation((Want.GetRotation() * N.Tilt.Quaternion()).GetNormalized());
	Want.AddToTranslation(N.Shift);
	// Everything that holds it goes the same way, and the arms follow.
	const FTransform Go = Was.Inverse() * (Want * EyeAt);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FCompactPoseBoneIndex Upper = Arm[Side][0], Lower = Arm[Side][1], Hand = Arm[Side][2];
		const FTransform Shoulder = PlaceOf(Output.Pose, Upper), Elbow = PlaceOf(Output.Pose, Lower), Wrist = PlaceOf(Output.Pose, Hand), Goal = Wrist * Go;
		FVector NewElbow, NewWrist;
		const FVector Pole = Elbow.GetLocation() + (Goal.GetLocation() - Wrist.GetLocation()) * 0.5f;
		AnimationCore::SolveTwoBoneIK(Shoulder.GetLocation(), Elbow.GetLocation(), Wrist.GetLocation(), Pole, Goal.GetLocation(), NewElbow, NewWrist, false, 1.0, 1.0);
		const FQuat Swing = FQuat::FindBetweenVectors(Elbow.GetLocation() - Shoulder.GetLocation(), NewElbow - Shoulder.GetLocation());
		const FQuat UpperNow = Swing * Shoulder.GetRotation();
		const FQuat LowerNow = FQuat::FindBetweenVectors(Swing.RotateVector(Wrist.GetLocation() - Elbow.GetLocation()), NewWrist - NewElbow) * Swing * Elbow.GetRotation();
		const FQuat Above = PlaceOf(Output.Pose, Output.Pose.GetParentBoneIndex(Upper)).GetRotation();
		Output.Pose[Upper].SetRotation((Above.Inverse() * UpperNow).GetNormalized());
		Output.Pose[Lower].SetRotation((UpperNow.Inverse() * LowerNow).GetNormalized());
		Output.Pose[Hand].SetRotation((LowerNow.Inverse() * Goal.GetRotation()).GetNormalized());
	}
	return true;
}

// ---------------------------------------------------------------- him

void AGTGunner::FSpring::Step(float Stiff, float Damp, const FVector& To, float Dt)
{
	for (float Left = FMath::Min(Dt, 0.1f); Left > 0.f; Left -= 1.f / 240.f)
	{
		const float S = FMath::Min(Left, 1.f / 240.f);
		V += ((To - X) * Stiff - V * Damp) * S;
		X += V * S;
	}
}

AGTGunner::AGTGunner()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(GT_TRACE_WEAPON, ECR_Ignore);
	bUseControllerRotationYaw = true;
	GetCharacterMovement()->MaxAcceleration = 2600.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2200.f;

	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(RootComponent);
	Eye->SetRelativeLocation(FVector(0, 0, 76));
	Eye->bUsePawnControlRotation = true;
	Eye->SetFieldOfView(88.f);
	Eye->bEnableFirstPersonFieldOfView = true;
	Eye->FirstPersonFieldOfView = Lens;
	Eye->bEnableFirstPersonScale = true;
	Eye->FirstPersonScale = 0.6f;

	Arms = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Arms"));
	Arms->SetupAttachment(Eye);
	Arms->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Elias/Outfit/SKM_Elias_Hands.SKM_Elias_Hands")));
	Arms->SetAnimInstanceClass(UGTViewInstance::StaticClass());
	Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms->SetBoundsScale(3.f);
	Sleeves = CreateDefaultSubobject<UGTClothes>(TEXT("Sleeves"));
	Sleeves->Wear(TEXT("Elias"));
	Sleeves->SetupAttachment(Arms);
	Sleeves->bUseAttachParentBound = true;
	Sleeves->SetLeaderPoseComponent(Arms);

	auto Piece = [this](const FString& Name, USceneComponent* On, const TCHAR* Mesh, FName Socket = NAME_None)
	{
		UStaticMeshComponent* One = CreateDefaultSubobject<UStaticMeshComponent>(*Name);
		One->SetupAttachment(On, Socket);
		if (Mesh) One->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return One;
	};
	for (const FGTViewKind& Kind : Kinds)
	{
		const FString Name = Kind.Name;
		FGTViewWeapon W;
		W.Kind = &Kind;
		W.Loaded = Kind.Rounds;
		W.Frame = Piece(Name + TEXT("Frame"), Arms, nullptr, TEXT("hand_r"));
		W.Frame->SetRelativeTransform(Kind.Places.GunInRight);
		W.Trigger = Piece(Name + TEXT("Trigger"), W.Frame, Kind.Trigger);
		if (Kind.Hammer) W.Hammer = Piece(Name + TEXT("Hammer"), W.Frame, Kind.Hammer);
		W.Home = Piece(Name + TEXT("MagazineHome"), W.Frame, Kind.Magazine);
		W.Fresh = Piece(Name + TEXT("MagazineInHand"), Arms, Kind.Magazine, TEXT("hand_l"));
		W.Fresh->SetRelativeTransform(Kind.Places.MagInLeft);
		W.Fresh->SetVisibility(false);
		W.Gun = CreateDefaultSubobject<UGTGun>(*(Name + TEXT("Gun")));
		W.Gun->SetupAttachment(W.Frame);
		W.Gun->MuzzleAt = Kind.Muzzle; W.Gun->PortAt = Kind.Port; W.Gun->Travel = Kind.Travel; W.Gun->CaseLong = Kind.CaseLong; W.Gun->Tail = Kind.Tail; W.Gun->Bright = Kind.Bright; W.Gun->Shot = Kind.Shot; W.Gun->SlideMesh = Kind.Slide;
		for (const TCHAR* Clip : { TEXT("idle"), TEXT("draw"), TEXT("reload"), TEXT("reload_empty") }) W.Clips.Add(LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Weapons/View/Anims/V_%s%s.V_%s%s"), Kind.Clips, Clip, Kind.Clips, Clip)));
		Weapons.Add(W);
	}
}

void AGTGunner::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; i < Weapons.Num(); ++i)
	{
		FGTViewWeapon& W = Weapons[i];
		W.Kind = &Kinds[i];
		W.Gun->Fit(W.Frame, Arms);
		W.Gun->bLed = true;
		W.Gun->Map = [this](const FVector& At) { return Seen(At); };
		W.Frame->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, W.Kind->Frame));
	}
	TInlineComponentArray<UPrimitiveComponent*> All(this);
	for (UPrimitiveComponent* One : All) if (One != GetCapsuleComponent() && One != GetMesh()) One->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// A soft light of its own for what he holds, from above his left shoulder: in a dark place it would be a black patch. Nothing else is lit by it.
	for (UPrimitiveComponent* One : All) if (One != GetCapsuleComponent() && One != GetMesh()) One->SetLightingChannels(true, true, false);
	UPointLightComponent* Soft = NewObject<UPointLightComponent>(this);
	Soft->SetMobility(EComponentMobility::Movable);
	Soft->SetupAttachment(Eye);
	Soft->SetRelativeLocation(FVector(-8, -38, 34));
	Soft->SetIntensityUnits(ELightUnits::Candelas);
	Soft->SetIntensity(1.5f);
	Soft->SetLightColor(FLinearColor(0.86f, 0.92f, 1.f));
	Soft->SetAttenuationRadius(190.f);
	Soft->SetSourceRadius(22.f);
	Soft->SetCastShadows(false);
	Soft->SetLightingChannels(false, true, false);
	Soft->RegisterComponent();
	LookWas = GetControlRotation();
	// The gun and the hands throw shadows on each other, which the engine leaves out for things in front of the eye unless told.
	if (IConsoleVariable* Shade = IConsoleManager::Get().FindConsoleVariable(TEXT("r.FirstPerson.SelfShadow"))) Shade->Set(1, ECVF_SetByGameSetting);
	const int32 Show = CVarRangeRobot.GetValueOnGameThread();
	Take(WantHeld = Show == 3 ? 1 : 0);
	if (Show != 1 && Show != 3) Play(ClipDraw);
	else if (APlayerController* PC = Cast<APlayerController>(GetController())) PC->SetIgnoreLookInput(false);
}

void AGTGunner::Take(int32 Which)
{
	Held = Which;
	Now = Old = nullptr;
	NowMuch = OldMuch = 0.f;
	for (int32 i = 0; i < Weapons.Num(); ++i)
	{
		FGTViewWeapon& W = Weapons[i];
		W.Gun->Show(i == Held);
		for (UStaticMeshComponent* One : { W.Trigger.Get(), W.Hammer.Get(), W.Home.Get() }) if (One) One->SetVisibility(i == Held);
		W.Fresh->SetVisibility(false);
	}
	Arms->SetRelativeTransform(FTransform(FRotator(0, 90, 0), Hand().Kind->Places.EyeInMesh).Inverse());
}

int32 AGTGunner::Holds() const { return Hand().Kind->Rounds; }

void AGTGunner::CalcCamera(float DeltaTime, FMinimalViewInfo& Out)
{
	Super::CalcCamera(DeltaTime, Out);
	// Things in front of the eye are drawn at 0.6 of their distance: with the usual 10 cm, whatever is nearer than 17 would be cut open.
	Out.PerspectiveNearClipPlane = 2.5f;
}

FVector AGTGunner::Seen(const FVector& At) const
{
	const FVector In = Eye->GetComponentTransform().InverseTransformPositionNoScale(At);
	const float Wider = FMath::Tan(FMath::DegreesToRadians(Eye->FieldOfView * 0.5f)) / FMath::Tan(FMath::DegreesToRadians(Lens * 0.5f));
	return Eye->GetComponentTransform().TransformPositionNoScale(FVector(In.X, In.Y * Wider, In.Z * Wider));
}

void AGTGunner::ReadKeys()
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;
	auto Down = [PC](const FKey& K) { return PC->IsInputKeyDown(K); };
	WantMove = FVector2D(float(Down(EKeys::W)) - float(Down(EKeys::S)) + PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY), float(Down(EKeys::D)) - float(Down(EKeys::A)) + PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX));
	float X = 0.f, Y = 0.f;
	PC->GetInputMouseDelta(X, Y);
	const float Pad = 150.f * GetWorld()->GetDeltaSeconds();
	auto Stick = [PC](const FKey& K) { const float V = PC->GetInputAnalogKeyState(K); return FMath::Abs(V) < 0.12f ? 0.f : V * FMath::Abs(V); };
	WantLook = (FVector2D(X, Y) * 1.4f + FVector2D(Stick(EKeys::Gamepad_RightX), Stick(EKeys::Gamepad_RightY)) * Pad) * FMath::Lerp(1.f, 0.6f, Aim);
	bWantAim = Down(EKeys::RightMouseButton) || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) > 0.4f;
	bWantFire = Down(EKeys::LeftMouseButton) || PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) > 0.4f;
	bWantRun = Down(EKeys::LeftShift) || Down(EKeys::Gamepad_LeftThumbstick);
	bWantReload = Down(EKeys::R) || Down(EKeys::Gamepad_FaceButton_Left);
	if (PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)) Jump();
	if (PC->WasInputKeyJustPressed(EKeys::F) && !Busy()) Play(ClipDraw);
	if (PC->WasInputKeyJustPressed(EKeys::One)) WantHeld = 0;
	if (PC->WasInputKeyJustPressed(EKeys::Two)) WantHeld = 1;
	if (PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top) || PC->WasInputKeyJustPressed(EKeys::MouseScrollUp) || PC->WasInputKeyJustPressed(EKeys::MouseScrollDown)) WantHeld = (WantHeld + 1) % Weapons.Num();
	if (PC->WasInputKeyJustPressed(EKeys::T)) UGameplayStatics::SetGlobalTimeDilation(this, UGameplayStatics::GetGlobalTimeDilation(this) < 0.9f ? 1.f : 0.3f);
	if (PC->WasInputKeyJustPressed(EKeys::Escape)) const_cast<APlayerController*>(PC)->ConsoleCommand(TEXT("quit"));
}

/** Second, what: d draw, f fire, r reload, A aim, a not, W walk, w stop, R run, S slow, s as fast as ever. Then where he looks: yaw, pitch. */
struct FGTRobotStep { float At; TCHAR Do; };
static const FGTRobotStep Steps[] = {
	{ 0.02f, 'd' }, { 2.4f, 'f' }, { 3.0f, 'f' }, { 3.22f, 'f' }, { 3.44f, 'f' }, { 4.5f, 'r' }, { 7.0f, 'W' }, { 8.5f, 'w' }, { 8.7f, 'A' }, { 9.5f, 'f' }, { 10.1f, 'f' }, { 10.7f, 'f' }, { 11.4f, 'a' },
	{ 11.9f, 'R' }, { 13.5f, 'w' }, { 14.2f, 'f' }, { 14.40f, 'f' }, { 14.60f, 'f' }, { 14.80f, 'f' }, { 15.0f, 'f' }, { 15.6f, 'f' }, { 16.1f, 'r' }, { 18.9f, 'f' },
	{ 19.8f, 'S' }, { 19.85f, 'r' }, { 21.9f, 's' }, { 22.2f, 'e' }, { 22.5f, 'S' }, { 22.55f, 'r' }, { 24.9f, 's' } };
static const FGTRobotStep RifleSteps[] = {
	{ 0.02f, 'd' }, { 2.1f, 'F' }, { 2.35f, 'x' }, { 2.9f, 'F' }, { 3.25f, 'x' }, { 4.0f, 'F' }, { 4.95f, 'x' }, { 5.8f, 'r' }, { 8.5f, 'W' }, { 9.4f, 'w' }, { 9.6f, 'A' }, { 10.5f, 'F' }, { 10.75f, 'x' }, { 11.5f, 'F' }, { 12.2f, 'x' }, { 12.9f, 'a' },
	{ 13.3f, 'R' }, { 14.6f, 'w' }, { 15.2f, 'F' }, { 17.6f, 'x' }, { 18.0f, 'f' }, { 18.4f, 'r' }, { 21.5f, 'F' }, { 21.85f, 'x' }, { 22.6f, 'e' }, { 22.8f, 'S' }, { 22.85f, 'r' }, { 25.7f, 's' } };
static const FVector3f RifleLooks[] = { { 0.f, 0.f, 0.f }, { 1.4f, 0.f, 0.f }, { 1.9f, -11.7f, -2.9f }, { 2.6f, -11.7f, -2.9f }, { 2.85f, -2.f, -2.1f }, { 3.5f, -2.f, -2.1f }, { 3.95f, 6.6f, -2.5f }, { 5.1f, 6.6f, -2.5f }, { 5.8f, 1.f, 0.f }, { 7.9f, 1.f, 0.f }, { 8.6f, -6.f, -1.f }, { 9.5f, -2.8f, -2.6f },
	{ 10.9f, -2.8f, -2.6f }, { 11.4f, 13.1f, -2.4f }, { 12.4f, 13.1f, -2.4f }, { 13.3f, 0.f, -1.f }, { 14.5f, 2.f, -3.f }, { 15.1f, 3.4f, -3.4f }, { 18.2f, 3.4f, -3.4f }, { 19.f, 0.f, -1.f }, { 21.f, 0.f, -1.f }, { 21.4f, -5.8f, -6.f }, { 22.2f, -5.8f, -6.f }, { 22.8f, 0.f, -1.f }, { 60.f, 0.f, -1.f } };
static const FVector3f Looks[] = { { 0.f, 0.f, 0.f }, { 1.7f, 0.f, 0.f }, { 2.2f, 4.f, -1.f }, { 2.8f, 4.f, -1.f }, { 3.4f, 5.f, -1.f }, { 4.4f, 1.f, 0.f }, { 6.4f, 1.f, 0.f }, { 7.0f, -14.f, 1.f }, { 7.8f, -14.f, 1.f }, { 8.8f, -5.f, -1.f }, { 10.2f, -5.f, -1.f }, { 10.6f, 7.f, -1.f },
	{ 11.5f, 7.f, -1.f }, { 12.4f, 0.f, 0.f }, { 13.6f, 2.f, -2.f }, { 14.4f, -3.f, -1.f }, { 15.1f, 5.f, -1.f }, { 16.2f, 0.f, 0.f }, { 18.2f, 0.f, 0.f }, { 18.8f, 3.f, -1.f }, { 19.8f, 0.f, 0.f }, { 60.f, 0.f, 0.f } };

void AGTGunner::Robot(float DeltaTime)
{
	const bool bRifle = CVarRangeRobot.GetValueOnGameThread() == 3;
	const TConstArrayView<FGTRobotStep> Does = bRifle ? MakeArrayView(RifleSteps) : MakeArrayView(Steps);
	const TConstArrayView<FVector3f> Sees = bRifle ? MakeArrayView(RifleLooks) : MakeArrayView(Looks);
	RobotAt += DeltaTime;
	bool bOnce = false;
	bWantReload = false;
	while (RobotStep < Does.Num() && Does[RobotStep].At <= RobotAt)
	{
		switch (Does[RobotStep++].Do)
		{
		case 'd': Play(ClipDraw); break;
		case 'f': bOnce = true; bPulled = false; break;
		case 'r': bWantReload = true; break;
		case 'A': bWantAim = true; break;
		case 'a': bWantAim = false; break;
		case 'W': WantMove = FVector2D(1, 0); break;
		case 'R': WantMove = FVector2D(1, 0); bWantRun = true; break;
		case 'w': WantMove = FVector2D::ZeroVector; bWantRun = false; break;
		case 'F': bRobotHolds = true; break;
		case 'x': bRobotHolds = false; break;
		case 'e': Hand().Loaded = 0; if (Hand().Kind->bStaysOpen) Hand().Gun->Empty(true); break;
		case 'S': UGameplayStatics::SetGlobalTimeDilation(this, 0.4f); break;
		case 's': UGameplayStatics::SetGlobalTimeDilation(this, 1.f); break;
		}
	}
	bWantFire = bOnce || bRobotHolds;
	for (int32 i = 1; i < Sees.Num(); ++i) if (RobotAt < Sees[i].X)
	{
		const float U = FMath::SmoothStep(0.f, 1.f, (RobotAt - Sees[i - 1].X) / (Sees[i].X - Sees[i - 1].X));
		if (AController* C = GetController()) C->SetControlRotation(FRotator(FMath::Lerp(Sees[i - 1].Z, Sees[i].Z, U) + Climbed.Y, FMath::Lerp(Sees[i - 1].Y, Sees[i].Y, U) + Climbed.X, 0));
		break;
	}
	WantLook = FVector2D::ZeroVector;
}

void AGTGunner::PressKeys(float DeltaTime)
{
	const float Was = RobotAt;
	RobotAt += DeltaTime;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;
	struct FPress { float At, To; FKey Key; };
	static const FPress Presses[] = { { 1.2f, 1.3f, EKeys::LeftMouseButton }, { 1.6f, 1.7f, EKeys::LeftMouseButton }, { 2.f, 2.1f, EKeys::R }, { 4.2f, 5.2f, EKeys::W }, { 5.4f, 7.f, EKeys::RightMouseButton }, { 6.2f, 6.3f, EKeys::LeftMouseButton }, { 7.2f, 8.2f, EKeys::LeftShift }, { 7.2f, 8.2f, EKeys::W }, { 8.5f, 8.6f, EKeys::SpaceBar }, { 9.5f, 9.6f, EKeys::Two }, { 11.2f, 11.9f, EKeys::LeftMouseButton }, { 12.4f, 12.5f, EKeys::R }, { 15.2f, 16.f, EKeys::RightMouseButton }, { 15.6f, 15.8f, EKeys::LeftMouseButton }, { 16.4f, 16.5f, EKeys::One }, { 18.f, 18.1f, EKeys::LeftMouseButton } };
	for (const FPress& One : Presses) for (const bool bDown : { true, false })
	{
		const float At = bDown ? One.At : One.To;
		if (Was < At && RobotAt >= At)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(One.Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			UE_LOG(LogTemp, Display, TEXT("Range key %s %s: %s, rounds %d, speed %.0f, aim %.2f, run %.2f, busy %d, look %s, at %s"), *One.Key.ToString(), bDown ? TEXT("down") : TEXT("up"), Hand().Kind->Name, Hand().Loaded, GetVelocity().Size2D(), Aim, Run, Busy() ? 1 : 0, *GetControlRotation().ToCompactString(), *GetActorLocation().ToCompactString());
		}
	}
	if (RobotAt > 3.9f && RobotAt < 4.1f) PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, 12.f));
}

void AGTGunner::Play(int32 Clip)
{
	const TArray<TObjectPtr<UAnimSequence>>& Clips = Hand().Clips;
	if (!Clips.IsValidIndex(Clip) || !Clips[Clip]) return;
	Old = Now; OldAt = NowAt; OldMuch = NowMuch;
	Now = Clips[Clip]; NowAt = 0.f; NowMuch = Clip == ClipDraw ? 1.f : 0.f; Event = 0;
}

void AGTGunner::Shoot()
{
	FGTViewWeapon& W = Hand();
	const FGTViewKind& K = *W.Kind;
	if (W.Loaded <= 0) { W.Gun->Dry(); KickTurn.V += FVector(0, -18.f, 0); Squeeze = 1.f; Since = 0.f; return; }
	--W.Loaded;
	Since = 0.f;
	Squeeze = 1.f;
	W.Gun->Fire(W.Loaded == 0 && K.bStaysOpen, 1.f);
	// Straight back into the hands first; the muzzle goes up a moment later and comes down slower. No two shots are the same.
	const float Hard = FMath::FRandRange(0.9f, 1.1f) * FMath::Lerp(1.f, 0.5f, Aim);
	auto Loose = [] { return FMath::FRandRange(-1.f, 1.f); };
	KickBack.V += (K.Back + K.BackLoose * FVector(Loose(), Loose(), Loose())) * Hard;
	KickTurn.V += (K.Turn + K.TurnLoose * FVector(Loose(), Loose(), Loose())) * Hard;
	View.V += FVector(FMath::FRandRange(-6.f, 8.f), K.View, FMath::FRandRange(-8.f, 8.f)) * FMath::Lerp(1.f, 0.75f, Aim);
	if (K.bOn) ClimbTo += Climbs(Burst++) * FMath::Lerp(1.f, 0.62f, Aim);

	const FVector From = Eye->GetComponentLocation(), Way = FMath::VRandCone(Eye->GetForwardVector(), FMath::DegreesToRadians(FMath::Lerp(0.8f, 0.1f, Aim)));
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTViewShot), false, this);
	Params.bReturnFaceIndex = true;
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, From, From + Way * 8000.f, GT_TRACE_WEAPON, Params)) return;
	FGTImpact::Bullet(GetWorld(), Hit, Way);
	if (Hit.GetComponent() && Hit.GetComponent()->IsSimulatingPhysics()) { Hit.GetComponent()->AddImpulseAtLocation(Way * K.Hard * Hit.GetComponent()->GetMass(), Hit.ImpactPoint); LastHit = GetWorld()->GetTimeSeconds(); }
}

/** A clip says what happens and when; the sounds, the parts and the push on the view hang on it. */
void AGTGunner::Happens(int32 What)
{
	const FVector At = Hand().Frame->GetComponentLocation();
	UStaticMeshComponent* Home = Hand().Home;
	switch (What)
	{
	case 1: GTSound::Play(this, TEXT("Cloth"), At, 0.45f); break;
	case 8: GTSound::Play(this, TEXT("RifleBack"), At, 0.9f); View.V += FVector(-2.f, -5.f, -3.f); break;
	case 2:
	{
		GTSound::Play(this, TEXT("MagOut"), At, 0.8f);
		// It falls in front of the eye as part of the gun, and belongs to the place once it is out of sight.
		if (AGTCasing* Fell = FGTImpact::Magazine(GetWorld(), Home->GetComponentTransform(), -Home->GetUpVector() * 130.f + GetVelocity(), Home->GetStaticMesh()))
		{
			Fell->Brass->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			TWeakObjectPtr<AGTCasing> Weak = Fell;
			FTimerHandle Handle;
			GetWorldTimerManager().SetTimer(Handle, [Weak] { if (Weak.IsValid()) Weak->Brass->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None); }, 0.3f, false);
		}
		break;
	}
	case 3: GTSound::Play(this, TEXT("GunRaise"), At, 0.3f, 1.25f); break;
	case 4: GTSound::Play(this, TEXT("MagIn"), At, 0.95f); Hand().Loaded = Hand().Kind->Rounds; View.V += FVector(-3.f, 9.f, -7.f); break;
	case 5: GTSound::Play(this, Held == 0 ? TEXT("GunSlide") : TEXT("RifleHome"), At, 0.9f); Hand().Gun->Empty(false); View.V += FVector(2.f, -8.f, 4.f); break;
	case 6: GTSound::Play(this, TEXT("Cloth"), At, 0.3f, 1.2f); break;
	case 7: Hand().Gun->Raise(); break;
	}
}

void AGTGunner::MoveParts()
{
	// The gun's own pieces, as the clip has them now.
	FGTViewWeapon& W = Hand();
	float Slide = -1.f, InHome = 1.f, New = 0.f, Depth = 0.f;
	if (Now)
	{
		const FAnimExtractContext At(double(FMath::Min(NowAt, Now->GetPlayLength())));
		auto Curve = [&](const TCHAR* Name) { return Now->EvaluateCurveData(FName(Name), At); };
		if (Now == W.Clips[ClipReloadEmpty] && NowAt < Now->GetPlayLength()) Slide = Curve(TEXT("Slide")) / W.Kind->Travel;
		InHome = Curve(TEXT("MagHome")); New = Curve(TEXT("MagNew")); Depth = Curve(TEXT("MagDepth"));
		const int32 Said = FMath::RoundToInt(Curve(TEXT("Event")));
		if (Said != Event) { Event = Said; Happens(Said); }
	}
	W.Gun->Slid = Slide;
	const bool bSliding = New > 1.5f;
	W.Home->SetVisibility(InHome > 0.5f || bSliding);
	W.Home->SetRelativeLocation(bSliding && InHome < 0.5f ? -W.Kind->Places.WellWay * Depth : FVector::ZeroVector);
	W.Fresh->SetVisibility(New > 0.5f && !bSliding);
	W.Trigger->SetRelativeLocationAndRotation(W.Kind->TriggerAt - FRotator(-13.f * Squeeze, 0, 0).RotateVector(W.Kind->TriggerAt), FRotator(-13.f * Squeeze, 0, 0));
}

void AGTGunner::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (CVarRangeRobot.GetValueOnGameThread() == 1 || CVarRangeRobot.GetValueOnGameThread() == 3) Robot(DeltaTime); else { if (CVarRangeRobot.GetValueOnGameThread() == 2) PressKeys(DeltaTime); ReadKeys(); }
	AddControllerYawInput(WantLook.X / 2.5f);
	AddControllerPitchInput(-WantLook.Y / 2.5f);
	const FGTViewKind& K = *Hand().Kind;
	const bool bReloading = Now && Now != Hand().Clips[ClipDraw];
	const bool bRunning = bWantRun && WantMove.X > 0.1f && !bWantAim && !bReloading && Since > 0.25f;
	GetCharacterMovement()->MaxWalkSpeed = bRunning ? 620.f : bWantAim ? 220.f : 400.f;
	AddMovementInput(GetActorForwardVector(), WantMove.X);
	AddMovementInput(GetActorRightVector(), WantMove.Y);

	// What he does.
	Since += DeltaTime;
	if (!bWantFire) { bPulled = false; Burst = 0; }
	if (bWantFire && (!bPulled || (K.bOn && Hand().Loaded > 0)) && !Busy() && Away <= 0.f && Run < 0.5f && Since > K.Every - 0.004f) { bPulled = true; Shoot(); }
	if (bWantReload && !Busy() && Away <= 0.f && Hand().Loaded < K.Rounds) Play(Hand().Loaded > 0 ? ClipReload : ClipReloadEmpty);
	// Another gun: this one goes down out of sight, and the other comes up by its own clip.
	if (WantHeld != Held && Weapons.IsValidIndex(WantHeld) && !bReloading) { Away += DeltaTime / 0.2f; if (Away >= 1.f) { Take(WantHeld); Play(ClipDraw); Away = 0.f; } }
	else Away = FMath::Max(0.f, Away - DeltaTime / 0.2f);

	// The climb: quickly up with each shot, slowly home once he lets go. Pulling down against it counts as having brought it home.
	if (ClimbTo.Y > 0.f && WantLook.Y < 0.f) { const float Less = FMath::Min(ClimbTo.Y, -WantLook.Y / 2.5f); ClimbTo.Y -= Less; Climb.Y -= Less; Climbed.Y -= Less; }
	if (Since > 0.16f) ClimbTo = FMath::Vector2DInterpTo(ClimbTo, FVector2D::ZeroVector, DeltaTime, 5.5f);
	Climb = FMath::Vector2DInterpTo(Climb, ClimbTo, DeltaTime, 26.f);
	if (AController* C = GetController(); C && CVarRangeRobot.GetValueOnGameThread() != 3 && CVarRangeRobot.GetValueOnGameThread() != 1) C->SetControlRotation(C->GetControlRotation() + FRotator(Climb.Y - Climbed.Y, Climb.X - Climbed.X, 0));
	Climbed = Climb;
	if (Now)
	{
		NowAt += DeltaTime;
		const float End = Now->GetPlayLength();
		NowMuch = NowAt < End ? FMath::Min(1.f, NowMuch + DeltaTime / 0.06f) : NowMuch - DeltaTime / 0.08f;
		if (NowAt >= End && NowMuch <= 0.f) { Now = nullptr; NowMuch = 0.f; }
	}
	if (NowMuch >= 1.f || !Now) { Old = nullptr; OldMuch = 0.f; }
	MoveParts();

	// Springs: what the shot, the look, the steps and the breath do to a gun that is held, not bolted on.
	const FRotator Look = GetControlRotation(), Turned = (Look - LookWas).GetNormalized();
	LookWas = Look;
	const float Dt = FMath::Max(DeltaTime, 0.001f), Speed = float(GetVelocity().Size2D()), Calm = FMath::Lerp(1.f, 0.22f, Aim);
	Aim = FMath::FInterpConstantTo(Aim, bWantAim && !bReloading && !bRunning ? 1.f : 0.f, DeltaTime, bWantAim ? 5.5f : 6.5f);
	Run = FMath::FInterpConstantTo(Run, bRunning && Speed > 300.f ? 1.f : 0.f, DeltaTime, 4.5f);
	Squeeze = FMath::FInterpConstantTo(Squeeze, 0.f, DeltaTime, 8.f);
	KickBack.Step(900.f, 30.f, FVector::ZeroVector, DeltaTime);
	KickTurn.Step(420.f, 20.f, FVector::ZeroVector, DeltaTime);
	View.Step(240.f, 24.f, FVector::ZeroVector, DeltaTime);
	const FVector Side = GetActorRotation().UnrotateVector(GetVelocity());
	Lag.Step(150.f, 15.f, FVector(FMath::Clamp(-Turned.Yaw / Dt * 0.028f, -6.f, 6.f), FMath::Clamp(-Turned.Pitch / Dt * 0.028f, -5.f, 5.f), FMath::Clamp(float(Side.Y) * 0.008f, -4.f, 4.f)) * K.Heavy, DeltaTime);
	Bump.Step(220.f, 17.f, FVector(-Side.X * 0.0022f, -Side.Y * 0.0022f, FMath::Clamp(-GetVelocity().Z * 0.006f, -3.f, 3.f)), DeltaTime);
	const bool bGround = !GetCharacterMovement()->IsFalling();
	const float StepLong = FMath::Lerp(150.f, 215.f, Run);
	if (bGround) Walked += Speed * DeltaTime / StepLong;
	if (bGround && Speed > 60.f && Walked - Told > 1.f) { Told = Walked; GTSound::Play(this, TEXT("StepStone"), GetActorLocation() - FVector(0, 0, 88), Run > 0.5f ? 0.55f : 0.32f); }
	const float Going = FMath::Clamp(Speed / 400.f, 0.f, 1.5f), Ph = Walked * PI;
	Breath += DeltaTime;
	const FVector Walks = FVector(0.25f * FMath::Sin(Ph * 2.f), 0.75f * FMath::Sin(Ph), -0.5f * FMath::Abs(FMath::Cos(Ph)) + 0.25f) * Going * (1.f + 1.6f * Run);
	const FRotator WalkTurn = FRotator(0.8f * FMath::Cos(Ph * 2.f), 0.9f * FMath::Sin(Ph), 1.3f * FMath::Sin(Ph)) * (Going * (1.f + 1.5f * Run));
	// Two clocks that never meet, so that no breath looks like the last one.
	const FVector Breathes(0.06f * FMath::Sin(Breath * 1.1f), 0.10f * FMath::Sin(Breath * 0.83f + 1.f), 0.20f * FMath::Sin(Breath * 1.63f));
	const FRotator BreathTurn(0.28f * FMath::Sin(Breath * 1.63f - 0.6f), 0.22f * FMath::Sin(Breath * 0.71f), 0.25f * FMath::Sin(Breath * 0.97f));

	// Between hip and sights he starts and stops gently, with a little tilt on the way.
	const float Aims = FMath::SmoothStep(0.f, 1.f, Aim), Runs = FMath::SmoothStep(0.f, 1.f, Run), Way = FMath::Sin(PI * Aims);
	FGTViewNow N;
	N.Places = &K.Places; N.Rest = Hand().Clips[ClipRest]; N.Old = Old; N.OldAt = OldAt; N.OldMuch = FMath::SmoothStep(0.f, 1.f, OldMuch); N.Now = Now; N.NowAt = Now ? FMath::Min(NowAt, Now->GetPlayLength()) : 0.f; N.NowMuch = FMath::SmoothStep(0.f, 1.f, NowMuch);
	N.Aim = Aims; N.Run = Runs; N.Squeeze = Squeeze;
	N.Shift = KickBack.X + (Walks + Bump.X + Breathes) * Calm + FVector(0, 0, -0.5f * Way) + FVector(0, Lag.X.X * 0.12f, Lag.X.Y * 0.10f) * Calm + FVector(-4.f, 3.f, -30.f) * FMath::Square(Away);
	N.Tilt = FRotator(KickTurn.X.Y, KickTurn.X.X, KickTurn.X.Z - 5.f * Way) + (WalkTurn + BreathTurn + FRotator(Lag.X.Y, Lag.X.X, Lag.X.Z + Lag.X.X * 0.5f)) * Calm;
	if (UGTViewInstance* Body = Cast<UGTViewInstance>(Arms->GetAnimInstance())) Body->N = N;

	// The head: a little of the steps, the shot and the reload. The lens closes in when he aims.
	Eye->SetRelativeLocation(FVector(0, 0.35f * FMath::Sin(Ph) * Going, 76.f - 0.9f * FMath::Abs(FMath::Cos(Ph)) * Going));
	Eye->SetFieldOfView(FMath::Lerp(FMath::Lerp(88.f, 94.f, Runs), K.Lens, Aims));
	Eye->ClearAdditiveOffset();
	Eye->AddAdditiveOffset(FTransform(FRotator(View.X.Y, View.X.X, View.X.Z)), 0.f);
}

// ---------------------------------------------------------------- the range

AGTRangeMode::AGTRangeMode()
{
	DefaultPawnClass = AGTGunner::StaticClass();
	HUDClass = AGTRangeHud::StaticClass();
}

void AGTRangeHud::DrawHUD()
{
	Super::DrawHUD();
	const AGTGunner* Him = Cast<AGTGunner>(GetOwningPawn());
	if (!Him || !Canvas) return;
	const float S = Canvas->ClipY / 1080.f, X = Canvas->ClipX * 0.5f, Y = Canvas->ClipY * 0.5f, Shown = 1.f - Him->Aim;
	if (Shown > 0.02f && !Him->Busy())
	{
		const FLinearColor Ink(0.92f, 0.90f, 0.85f, 0.75f * Shown);
		for (const FVector2D Way : { FVector2D(1, 0), FVector2D(-1, 0), FVector2D(0, 1), FVector2D(0, -1) }) DrawLine(X + Way.X * 9 * S, Y + Way.Y * 9 * S, X + Way.X * 16 * S, Y + Way.Y * 16 * S, Ink, 2.f * S);
	}
	if (GetWorld()->GetTimeSeconds() - Him->LastHit < 0.12f) for (const FVector2D Way : { FVector2D(1, 1), FVector2D(-1, 1), FVector2D(1, -1), FVector2D(-1, -1) }) DrawLine(X + Way.X * 7 * S, Y + Way.Y * 7 * S, X + Way.X * 13 * S, Y + Way.Y * 13 * S, FLinearColor::White, 2.f * S);
	if (CVarRangeRobot.GetValueOnGameThread() == 0) DrawText(TEXT("1 pistol    2 rifle    R reload    T slow    Esc quit"), FLinearColor(0.92f, 0.88f, 0.78f, 0.5f), 48.f * S, Canvas->ClipY - 70.f * S, nullptr, 1.3f * S);
	const int32 All = Him->Holds();
	const float Step = All > 12 ? 6.f : 13.f;
	for (int32 i = 0; i < All; ++i) DrawRect(i < Him->Rounds() ? FLinearColor(0.92f, 0.88f, 0.78f, 0.85f) : FLinearColor(0.92f, 0.88f, 0.78f, 0.16f), Canvas->ClipX - (64.f + (All - 1 - i) * Step) * S, Canvas->ClipY - 70.f * S, FMath::Min(6.f, Step * 0.55f) * S, 22.f * S);
}
