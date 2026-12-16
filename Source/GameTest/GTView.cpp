#include "GTView.h"
#include "AnimationRuntime.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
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
#include "GTViewPlaces.inl"

static TAutoConsoleVariable<int32> CVarRangeRobot(TEXT("gt.Range"), 0, TEXT("1: nobody plays, the gun is shown: draw, shots, both reloads, aiming, running. Then both reloads slowly. 2: the keys a player would press, pressed for him, to test that they work."));
static constexpr float Lens = 64.f;
enum { ClipRest, ClipDraw, ClipReload, ClipReloadEmpty };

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
static FTransform Moved(const FTransform& Clip, const FTransform& To, float Much)
{
	const FQuat Turn = FQuat::Slerp(FQuat::Identity, HipAt.GetRotation().Inverse() * Clip.GetRotation(), Much);
	return FTransform(To.GetRotation() * Turn, To.GetLocation() + (Clip.GetLocation() - HipAt.GetLocation()) * Much);
}

bool FGTViewProxy::Evaluate(FPoseContext& Output)
{
	if (!N.Rest) { Output.ResetToRefPose(); return true; }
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
	if (Index2 != INDEX_NONE) Output.Pose[Index2].SetRotation(Output.Pose[Index2].GetRotation() * FQuat(Squeeze2.GetSafeNormal(), FMath::DegreesToRadians(9.f * N.Squeeze)));
	if (Index3 != INDEX_NONE) Output.Pose[Index3].SetRotation(Output.Pose[Index3].GetRotation() * FQuat(Squeeze3.GetSafeNormal(), FMath::DegreesToRadians(7.f * N.Squeeze)));

	// Where the clip has the gun, as the eye sees it, and where it belongs now.
	const FTransform EyeAt(FRotator(0, 90, 0), EyeInMesh);
	const FTransform Was = GunInRight * PlaceOf(Output.Pose, Arm[1][2]);
	const FTransform Clip = Was.GetRelativeTransform(EyeAt);
	FTransform Want = Clip;
	if (N.Aim > 0.001f) Want.BlendWith(Moved(Clip, SightsAt, 0.55f), N.Aim);
	if (N.Run > 0.001f) Want.BlendWith(Moved(Clip, RunAt, 0.7f), N.Run);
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
	Arms->SetRelativeLocationAndRotation(FVector(-EyeInMesh.Y, 0, -EyeInMesh.Z), FRotator(0, -90, 0));
	Arms->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Elias/Outfit/SKM_Elias_Hands.SKM_Elias_Hands")));
	Arms->SetAnimInstanceClass(UGTViewInstance::StaticClass());
	Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms->SetBoundsScale(3.f);
	Sleeves = CreateDefaultSubobject<UGTClothes>(TEXT("Sleeves"));
	Sleeves->Wear(TEXT("Elias"));
	Sleeves->SetupAttachment(Arms);
	Sleeves->bUseAttachParentBound = true;
	Sleeves->SetLeaderPoseComponent(Arms);

	auto Piece = [this](const TCHAR* Name, USceneComponent* On, const TCHAR* Mesh, FName Socket = NAME_None)
	{
		UStaticMeshComponent* One = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		One->SetupAttachment(On, Socket);
		if (Mesh) One->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return One;
	};
	Frame = Piece(TEXT("Frame"), Arms, nullptr, TEXT("hand_r"));
	Frame->SetRelativeTransform(GunInRight);
	Trigger = Piece(TEXT("Trigger"), Frame, TEXT("/Game/Weapons/View/SM_GT_ViewTrigger.SM_GT_ViewTrigger"));
	Hammer = Piece(TEXT("Hammer"), Frame, TEXT("/Game/Weapons/View/SM_GT_ViewHammer.SM_GT_ViewHammer"));
	Home = Piece(TEXT("MagazineHome"), Frame, TEXT("/Game/Weapons/Models/SM_GT_PistolMag.SM_GT_PistolMag"));
	Fresh = Piece(TEXT("MagazineInHand"), Arms, TEXT("/Game/Weapons/Models/SM_GT_PistolMag.SM_GT_PistolMag"), TEXT("hand_l"));
	Fresh->SetRelativeTransform(MagInLeft);
	Fresh->SetVisibility(false);
	Gun = CreateDefaultSubobject<UGTGun>(TEXT("Gun"));
	Gun->SetupAttachment(Frame);
	for (const TCHAR* Name : { TEXT("idle"), TEXT("draw"), TEXT("reload"), TEXT("reload_empty") }) Clips.Add(LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Weapons/View/Anims/V_%s.V_%s"), Name, Name)));
}

void AGTGunner::BeginPlay()
{
	Super::BeginPlay();
	Gun->Fit(Frame, Arms);
	Gun->bLed = true;
	Gun->Map = [this](const FVector& At) { return Seen(At); };
	Frame->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Weapons/View/SM_GT_ViewFrame.SM_GT_ViewFrame")));
	Gun->Show(true);
	TInlineComponentArray<UPrimitiveComponent*> All(this);
	for (UPrimitiveComponent* One : All) if (One != GetCapsuleComponent() && One != GetMesh()) One->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	LookWas = GetControlRotation();
	// The gun and the hands throw shadows on each other, which the engine leaves out for things in front of the eye unless told.
	if (IConsoleVariable* Shade = IConsoleManager::Get().FindConsoleVariable(TEXT("r.FirstPerson.SelfShadow"))) Shade->Set(1, ECVF_SetByGameSetting);
	if (CVarRangeRobot.GetValueOnGameThread() != 1) Play(ClipDraw);
	else if (APlayerController* PC = Cast<APlayerController>(GetController())) PC->SetIgnoreLookInput(false);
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
	if (PC->WasInputKeyJustPressed(EKeys::T)) UGameplayStatics::SetGlobalTimeDilation(this, UGameplayStatics::GetGlobalTimeDilation(this) < 0.9f ? 1.f : 0.3f);
	if (PC->WasInputKeyJustPressed(EKeys::Escape)) const_cast<APlayerController*>(PC)->ConsoleCommand(TEXT("quit"));
}

/** Second, what: d draw, f fire, r reload, A aim, a not, W walk, w stop, R run, S slow, s as fast as ever. Then where he looks: yaw, pitch. */
struct FGTRobotStep { float At; TCHAR Do; };
static const FGTRobotStep Steps[] = {
	{ 0.02f, 'd' }, { 2.4f, 'f' }, { 3.0f, 'f' }, { 3.22f, 'f' }, { 3.44f, 'f' }, { 4.5f, 'r' }, { 7.0f, 'W' }, { 8.5f, 'w' }, { 8.7f, 'A' }, { 9.5f, 'f' }, { 10.1f, 'f' }, { 10.7f, 'f' }, { 11.4f, 'a' },
	{ 11.9f, 'R' }, { 13.5f, 'w' }, { 14.2f, 'f' }, { 14.40f, 'f' }, { 14.60f, 'f' }, { 14.80f, 'f' }, { 15.0f, 'f' }, { 15.6f, 'f' }, { 16.1f, 'r' }, { 18.9f, 'f' },
	{ 19.8f, 'S' }, { 19.85f, 'r' }, { 21.9f, 's' }, { 22.2f, 'e' }, { 22.5f, 'S' }, { 22.55f, 'r' }, { 24.9f, 's' } };
static const FVector3f Looks[] = { { 0.f, 0.f, 0.f }, { 1.7f, 0.f, 0.f }, { 2.2f, 4.f, -1.f }, { 2.8f, 4.f, -1.f }, { 3.4f, 5.f, -1.f }, { 4.4f, 1.f, 0.f }, { 6.4f, 1.f, 0.f }, { 7.0f, -14.f, 1.f }, { 7.8f, -14.f, 1.f }, { 8.8f, -5.f, -1.f }, { 10.2f, -5.f, -1.f }, { 10.6f, 7.f, -1.f },
	{ 11.5f, 7.f, -1.f }, { 12.4f, 0.f, 0.f }, { 13.6f, 2.f, -2.f }, { 14.4f, -3.f, -1.f }, { 15.1f, 5.f, -1.f }, { 16.2f, 0.f, 0.f }, { 18.2f, 0.f, 0.f }, { 18.8f, 3.f, -1.f }, { 19.8f, 0.f, 0.f }, { 60.f, 0.f, 0.f } };

void AGTGunner::Robot(float DeltaTime)
{
	RobotAt += DeltaTime;
	bWantFire = bWantReload = false;
	while (RobotStep < UE_ARRAY_COUNT(Steps) && Steps[RobotStep].At <= RobotAt)
	{
		switch (Steps[RobotStep++].Do)
		{
		case 'd': Play(ClipDraw); break;
		case 'f': bWantFire = true; bPulled = false; break;
		case 'r': bWantReload = true; break;
		case 'A': bWantAim = true; break;
		case 'a': bWantAim = false; break;
		case 'W': WantMove = FVector2D(1, 0); break;
		case 'R': WantMove = FVector2D(1, 0); bWantRun = true; break;
		case 'w': WantMove = FVector2D::ZeroVector; bWantRun = false; break;
		case 'e': Loaded = 0; Gun->Empty(true); break;
		case 'S': UGameplayStatics::SetGlobalTimeDilation(this, 0.4f); break;
		case 's': UGameplayStatics::SetGlobalTimeDilation(this, 1.f); break;
		}
	}
	for (int32 i = 1; i < UE_ARRAY_COUNT(Looks); ++i) if (RobotAt < Looks[i].X)
	{
		const float U = FMath::SmoothStep(0.f, 1.f, (RobotAt - Looks[i - 1].X) / (Looks[i].X - Looks[i - 1].X));
		if (AController* C = GetController()) C->SetControlRotation(FRotator(FMath::Lerp(Looks[i - 1].Z, Looks[i].Z, U), FMath::Lerp(Looks[i - 1].Y, Looks[i].Y, U), 0));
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
	static const FPress Presses[] = { { 1.2f, 1.3f, EKeys::LeftMouseButton }, { 1.6f, 1.7f, EKeys::LeftMouseButton }, { 2.f, 2.1f, EKeys::R }, { 4.2f, 5.2f, EKeys::W }, { 5.4f, 7.f, EKeys::RightMouseButton }, { 6.2f, 6.3f, EKeys::LeftMouseButton }, { 7.2f, 8.2f, EKeys::LeftShift }, { 7.2f, 8.2f, EKeys::W }, { 8.5f, 8.6f, EKeys::SpaceBar } };
	for (const FPress& One : Presses) for (const bool bDown : { true, false })
	{
		const float At = bDown ? One.At : One.To;
		if (Was < At && RobotAt >= At)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(One.Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			UE_LOG(LogTemp, Display, TEXT("Range key %s %s: rounds %d, speed %.0f, aim %.2f, run %.2f, busy %d, look %s, at %s"), *One.Key.ToString(), bDown ? TEXT("down") : TEXT("up"), Loaded, GetVelocity().Size2D(), Aim, Run, Busy() ? 1 : 0, *GetControlRotation().ToCompactString(), *GetActorLocation().ToCompactString());
		}
	}
	if (RobotAt > 3.9f && RobotAt < 4.1f) PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, 12.f));
}

void AGTGunner::Play(int32 Clip)
{
	if (!Clips.IsValidIndex(Clip) || !Clips[Clip]) return;
	Old = Now; OldAt = NowAt; OldMuch = NowMuch;
	Now = Clips[Clip]; NowAt = 0.f; NowMuch = Clip == ClipDraw ? 1.f : 0.f; Event = 0;
}

void AGTGunner::Shoot()
{
	if (Loaded <= 0) { Gun->Dry(); KickTurn.V += FVector(0, -18.f, 0); Squeeze = 1.f; return; }
	--Loaded;
	Since = 0.f;
	Squeeze = 1.f;
	Gun->Fire(Loaded == 0, 1.f);
	// Straight back into the hands first; the muzzle goes up a moment later and comes down slower. No two shots are the same.
	const float Hard = FMath::FRandRange(0.9f, 1.1f) * FMath::Lerp(1.f, 0.5f, Aim);
	KickBack.V += FVector(-62.f, FMath::FRandRange(-8.f, 8.f), 62.f) * Hard;
	KickTurn.V += FVector(FMath::FRandRange(-45.f, 60.f), 440.f, FMath::FRandRange(-70.f, 90.f)) * Hard;
	View.V += FVector(FMath::FRandRange(-6.f, 8.f), 26.f, FMath::FRandRange(-8.f, 8.f)) * FMath::Lerp(1.f, 0.75f, Aim);

	const FVector From = Eye->GetComponentLocation(), Way = FMath::VRandCone(Eye->GetForwardVector(), FMath::DegreesToRadians(FMath::Lerp(0.8f, 0.1f, Aim)));
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GTViewShot), false, this);
	Params.bReturnFaceIndex = true;
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, From, From + Way * 8000.f, GT_TRACE_WEAPON, Params)) return;
	FGTImpact::Bullet(GetWorld(), Hit, Way);
	if (Hit.GetComponent() && Hit.GetComponent()->IsSimulatingPhysics()) { Hit.GetComponent()->AddImpulseAtLocation(Way * 260.f * Hit.GetComponent()->GetMass(), Hit.ImpactPoint); LastHit = GetWorld()->GetTimeSeconds(); }
}

/** A clip says what happens and when; the sounds, the parts and the push on the view hang on it. */
void AGTGunner::Happens(int32 What)
{
	const FVector At = Frame->GetComponentLocation();
	switch (What)
	{
	case 1: GTSound::Play(this, TEXT("Cloth"), At, 0.45f); break;
	case 2:
	{
		GTSound::Play(this, TEXT("MagOut"), At, 0.8f);
		// It falls in front of the eye as part of the gun, and belongs to the place once it is out of sight.
		if (AGTCasing* Fell = FGTImpact::Magazine(GetWorld(), Home->GetComponentTransform(), -Home->GetUpVector() * 130.f + GetVelocity()))
		{
			Fell->Brass->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			TWeakObjectPtr<AGTCasing> Weak = Fell;
			FTimerHandle Handle;
			GetWorldTimerManager().SetTimer(Handle, [Weak] { if (Weak.IsValid()) Weak->Brass->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None); }, 0.3f, false);
		}
		break;
	}
	case 3: GTSound::Play(this, TEXT("GunRaise"), At, 0.3f, 1.25f); break;
	case 4: GTSound::Play(this, TEXT("MagIn"), At, 0.95f); Loaded = 8; View.V += FVector(-3.f, 9.f, -7.f); break;
	case 5: GTSound::Play(this, TEXT("GunSlide"), At, 0.9f); Gun->Empty(false); View.V += FVector(2.f, -8.f, 4.f); break;
	case 6: GTSound::Play(this, TEXT("Cloth"), At, 0.3f, 1.2f); break;
	case 7: Gun->Raise(); break;
	}
}

void AGTGunner::MoveParts()
{
	// The gun's own pieces, as the clip has them now.
	float Slide = -1.f, InHome = 1.f, New = 0.f, Depth = 0.f;
	if (Now)
	{
		const FAnimExtractContext At(double(FMath::Min(NowAt, Now->GetPlayLength())));
		auto Curve = [&](const TCHAR* Name) { return Now->EvaluateCurveData(FName(Name), At); };
		if (Now == Clips[ClipReloadEmpty] && NowAt < Now->GetPlayLength()) Slide = Curve(TEXT("Slide")) / 3.3f;
		InHome = Curve(TEXT("MagHome")); New = Curve(TEXT("MagNew")); Depth = Curve(TEXT("MagDepth"));
		const int32 Said = FMath::RoundToInt(Curve(TEXT("Event")));
		if (Said != Event) { Event = Said; Happens(Said); }
	}
	Gun->Slid = Slide;
	const bool bSliding = New > 1.5f;
	Home->SetVisibility(InHome > 0.5f || bSliding);
	Home->SetRelativeLocation(bSliding && InHome < 0.5f ? -WellWay * Depth : FVector::ZeroVector);
	Fresh->SetVisibility(New > 0.5f && !bSliding);
	Trigger->SetRelativeLocationAndRotation(FVector(2.3f, 0, 3.4f) - FRotator(-13.f * Squeeze, 0, 0).RotateVector(FVector(2.3f, 0, 3.4f)), FRotator(-13.f * Squeeze, 0, 0));
}

void AGTGunner::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (CVarRangeRobot.GetValueOnGameThread() == 1) Robot(DeltaTime); else { if (CVarRangeRobot.GetValueOnGameThread() == 2) PressKeys(DeltaTime); ReadKeys(); }
	AddControllerYawInput(WantLook.X / 2.5f);
	AddControllerPitchInput(-WantLook.Y / 2.5f);
	const bool bReloading = Now && Now != Clips[ClipDraw];
	const bool bRunning = bWantRun && WantMove.X > 0.1f && !bWantAim && !bReloading && Since > 0.25f;
	GetCharacterMovement()->MaxWalkSpeed = bRunning ? 620.f : bWantAim ? 220.f : 400.f;
	AddMovementInput(GetActorForwardVector(), WantMove.X);
	AddMovementInput(GetActorRightVector(), WantMove.Y);

	// What he does.
	Since += DeltaTime;
	if (!bWantFire) bPulled = false;
	if (bWantFire && !bPulled && !Busy() && Run < 0.5f && Since > 0.14f) { bPulled = true; Shoot(); }
	if (bWantReload && !Busy() && Loaded < 8) Play(Loaded > 0 ? ClipReload : ClipReloadEmpty);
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
	Lag.Step(150.f, 15.f, FVector(FMath::Clamp(-Turned.Yaw / Dt * 0.028f, -6.f, 6.f), FMath::Clamp(-Turned.Pitch / Dt * 0.028f, -5.f, 5.f), FMath::Clamp(float(Side.Y) * 0.008f, -4.f, 4.f)), DeltaTime);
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
	N.Rest = Clips[ClipRest]; N.Old = Old; N.OldAt = OldAt; N.OldMuch = FMath::SmoothStep(0.f, 1.f, OldMuch); N.Now = Now; N.NowAt = Now ? FMath::Min(NowAt, Now->GetPlayLength()) : 0.f; N.NowMuch = FMath::SmoothStep(0.f, 1.f, NowMuch);
	N.Aim = Aims; N.Run = Runs; N.Squeeze = Squeeze;
	N.Shift = KickBack.X + (Walks + Bump.X + Breathes) * Calm + FVector(0, 0, -0.5f * Way) + FVector(0, Lag.X.X * 0.12f, Lag.X.Y * 0.10f) * Calm;
	N.Tilt = FRotator(KickTurn.X.Y, KickTurn.X.X, KickTurn.X.Z - 5.f * Way) + (WalkTurn + BreathTurn + FRotator(Lag.X.Y, Lag.X.X, Lag.X.Z + Lag.X.X * 0.5f)) * Calm;
	if (UGTViewInstance* Body = Cast<UGTViewInstance>(Arms->GetAnimInstance())) Body->N = N;

	// The head: a little of the steps, the shot and the reload. The lens closes in when he aims.
	Eye->SetRelativeLocation(FVector(0, 0.35f * FMath::Sin(Ph) * Going, 76.f - 0.9f * FMath::Abs(FMath::Cos(Ph)) * Going));
	Eye->SetFieldOfView(FMath::Lerp(FMath::Lerp(88.f, 94.f, Runs), 68.f, Aims));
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
	for (int32 i = 0; i < 8; ++i) DrawRect(i < Him->Loaded ? FLinearColor(0.92f, 0.88f, 0.78f, 0.85f) : FLinearColor(0.92f, 0.88f, 0.78f, 0.16f), Canvas->ClipX - (64.f + (7 - i) * 13.f) * S, Canvas->ClipY - 70.f * S, 6.f * S, 22.f * S);
}
