#include "GTScene.h"
#include "AudioMixerBlueprintLibrary.h"
#include "Misc/Paths.h"
#include "Animation/AnimSequence.h"
#include "CanvasItem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GTAnimInstance.h"
#include "GTCharacter.h"
#include "GTFace.h"
#include "GTHome.h"
#include "GTHud.h"
#include "GTScreens.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

static TAutoConsoleVariable<int32> CVarScene(TEXT("gt.Scene"), 1, TEXT("Where the game starts. 0: the empty flat, 1: the opening, 2: setting the table, 3: dinner, 4: nine o'clock, 5: three years later, 6: the street, 7: the trench, 8: the dugout, 9: the gate."));
static TAutoConsoleVariable<int32> CVarLongTakes(TEXT("gt.LongTakes"), 1, TEXT("0: the dinner is put together from short clips all the way. 1: where there is one, each person plays one long take."));
static TAutoConsoleVariable<int32> CVarPoseLog(TEXT("gt.PoseLog"), 0, TEXT("1: writes where everyone's joints are in every frame to Saved/poses.csv, to measure what is really seen. Art/Animation/seen.py reads it."));
static TAutoConsoleVariable<int32> CVarFilm(TEXT("gt.Film"), 0, TEXT("1: the opening plays itself from start to end, to be filmed."));

namespace
{
	const FGTLine Lines[] = {
#include "GTLines.inl"
	};

	const TCHAR* AtWindow() { return IConsoleManager::Get().FindConsoleVariable(TEXT("gt.Motion"))->GetInt() ? TEXT("KWindow") : TEXT("WindowStand"); }

	// Places in the flat are written as in Art/Home/room.py: metres, x to the window, y to the sofa wall.
	FVector In(float X, float Y, float Z) { return FVector(X * 100.f, -Y * 100.f, Z * 100.f); }
	float Facing(float X, float Y) { return FMath::RadiansToDegrees(FMath::Atan2(-Y, X)); }

	// The tabletop, with a little margin.
	const FVector TableAt = In(2.55f, 2.35f, 0.75f);
	constexpr float TableX = 72.f, TableY = 44.f;
	// Where they sit: under the middle of each seat. Elias's clips start from where he would stand, in front of it.
	const FVector MaraSeat = In(3.52f, 2.35f, 0.92f), LilySeat = In(2.47f, 3.04f, 0.92f), HisSeat = In(1.58f, 2.35f, 0.94f);
	constexpr float HisSeatBack = 36.f;

	FVector InWar(float X, float Y, float Z) { return FGTPlaces::At(EGTPlace::War, X, Y, Z); }
	FVector InAfter(float X, float Y, float Z) { return FGTPlaces::At(EGTPlace::After, X, Y, Z); }
	/** A point as the clips write it: to his left, ahead and up from between his feet. */
	FVector From(const ACharacter* Who, float Left, float Ahead, float Up)
	{
		const FVector Feet = Who->GetActorLocation() - FVector(0, 0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		const FRotationMatrix Way(FRotator(0, Who->GetActorRotation().Yaw, 0));
		return Feet + Way.GetUnitAxis(EAxis::X) * Ahead - Way.GetUnitAxis(EAxis::Y) * Left + FVector(0, 0, Up);
	}
	FVector JointAt(const ACharacter* Who, const TCHAR* Name) { return Who->GetMesh()->GetSocketLocation(Name); }
	FVector Between(const ACharacter* Who, const TCHAR* A, const TCHAR* B) { return (JointAt(Who, A) + JointAt(Who, B)) * 0.5f; }

	/** From the locket to his face, before the hand starts to move away. */
	constexpr float LocketCut = 4.94f;

	/** The talk at dinner: who it is said to, how long after the line before, and who is in the picture. */
	struct FTalk { const TCHAR* Id; TCHAR To; float Gap; TCHAR See; };
	const FTalk Talk[] = {
		{ TEXT("D06"), 'l', 0.0f, 'w' }, { TEXT("D07"), 'm', 0.35f, 'l' }, { TEXT("D08"), 'e', 0.35f, 'm' }, { TEXT("D09"), 'm', 0.7f, 'e' }, { TEXT("D10"), 'e', 0.5f, 'm' }, { TEXT("D11"), 'm', 0.3f, 'l' }, { TEXT("D12"), 'l', 0.2f, 'm' },
		{ TEXT("D13"), 'm', 1.6f, 'l' }, { TEXT("D14"), 'l', 0.3f, 'm' }, { TEXT("D15"), 'm', 0.1f, 'l' }, { TEXT("D16"), 'l', 0.15f, 'm' }, { TEXT("D17"), 'e', 0.3f, 'l' },
		{ TEXT("D18"), 'l', 3.4f, 'e' }, { TEXT("D19"), 'e', 0.5f, 'l' }, { TEXT("D20"), 'e', 2.4f, 'l' }, { TEXT("D21"), 'l', 0.6f, 'e' }, { TEXT("D22"), 'e', 0.2f, 'l' }, { TEXT("D23"), 'l', 0.3f, 'e' }, { TEXT("D24"), 'e', 0.1f, 'm' },
		{ TEXT("D25"), 'm', 2.6f, 'e' }, { TEXT("D26"), 'e', 0.5f, 'm' } };
}

// ---------------------------------------------------------------- lines

float FGTLine::Loudness(float Time) const
{
	const int32 Count = FCStringAnsi::Strlen(Curve), i = int32(Time * 30.f);
	if (Time < 0.f || i >= Count - 1) return 0.f;
	return FMath::Lerp(float(Curve[i] - 'a'), float(Curve[i + 1] - 'a'), Time * 30.f - i) / 25.f;
}

const FGTLine* FGTLine::Find(const TCHAR* Id)
{
	for (const FGTLine& One : Lines) if (!FCString::Strcmp(One.Id, Id)) return &One;
	return nullptr;
}

// ---------------------------------------------------------------- scene

AGTScene::AGTScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Voice = CreateDefaultSubobject<UAudioComponent>(TEXT("Voice"));
	Voice->SetupAttachment(RootComponent);
	Voice->bAutoActivate = false;
	Bed = CreateDefaultSubobject<UAudioComponent>(TEXT("Bed"));
	Bed->SetupAttachment(RootComponent);
	Bed->bAutoActivate = false;
	Bed->bAllowSpatialization = false;
	Lightning = CreateDefaultSubobject<UPointLightComponent>(TEXT("Lightning"));
	Lightning->SetupAttachment(RootComponent);
	Lightning->SetUsingAbsoluteLocation(true);
	Lightning->SetIntensityUnits(ELightUnits::Lumens);
	Lightning->SetIntensity(0.f);
	Lightning->SetAttenuationRadius(3000.f);
	Lightning->SetSourceRadius(40.f);
	Lightning->SetLightColor(FLinearColor(0.72f, 0.84f, 1.f));
	Mist = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mist"));
	Mist->SetupAttachment(RootComponent);
	Mist->SetUsingAbsoluteLocation(true);
	Mist->SetUsingAbsoluteRotation(true);
	Mist->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mist->SetCastShadow(false);
	Bounce = CreateDefaultSubobject<URectLightComponent>(TEXT("Bounce"));
	Bounce->SetupAttachment(RootComponent);
	Bounce->SetUsingAbsoluteLocation(true);
	Bounce->SetUsingAbsoluteRotation(true);
	Bounce->SetMobility(EComponentMobility::Movable);
	Bounce->SetIntensityUnits(ELightUnits::Candelas);
	Bounce->SetAttenuationRadius(150.f);
	Bounce->SetSourceWidth(45.f);
	Bounce->SetSourceHeight(30.f);
	Bounce->SetBarnDoorAngle(88.f);
	Bounce->SetUseTemperature(true);
	// With shadows: a light without them shines right through hair and turns it white.
	Bounce->SetCastShadows(true);
	Bounce->SetVisibility(false);
	Mist->SetVisibility(false);
}

AGTScene* AGTScene::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World) return nullptr;
	TActorIterator<AGTScene> It(World);
	return It ? *It : nullptr;
}

AGTCharacter* AGTScene::Player() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC ? Cast<AGTCharacter>(PC->GetPawn()) : nullptr;
}

AGTPerson* AGTScene::Person(EGTWho Who) const
{
	for (AGTPerson* One : People) if (One && One->Who == Who) return One;
	return nullptr;
}

void AGTScene::BeginPlay()
{
	Super::BeginPlay();
	bFilm = CVarFilm.GetValueOnGameThread() != 0;
	bRecords = bFilm && FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"));
	if (bRecords) UAudioMixerBlueprintLibrary::StartRecordingOutput(this, 400.f);
	for (TActorIterator<AGTPerson> It(GetWorld()); It; ++It) People.Add(*It);
	// The city's screens and the one on the wall carry the same picture.
	if (UGTBroadcast* Air = UGTBroadcast::Get(this))
	{
		Air->SetClock(1200.f);
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			for (UActorComponent* C : It->GetComponents())
				if (UStaticMeshComponent* M = Cast<UStaticMeshComponent>(C))
					for (UMaterialInterface* Mat : M->GetMaterials()) if (Mat && Mat->GetName().Contains(TEXT("MI_Broadcast"))) { if (It->IsA<AGTDevice>()) Air->ShowAtHome(M); else Air->ShowOn(M); break; }
	}
	// Dinner is on and so is the television.
	AGTDevice::Set(this, TEXT("Hob3"), true);
	AGTDevice::Set(this, TEXT("Screen"), true);
	// A light without shadows shines right through a head and turns the hair on the other side white.
	for (TActorIterator<AGTDevice> It(GetWorld()); It; ++It) for (UActorComponent* C : It->GetComponents()) if (ULocalLightComponent* L = Cast<ULocalLightComponent>(C); L && L->AttenuationRadius > 200.f) L->SetCastShadows(true);
	// The glasses are still on the shelf, and nothing lies on the floor.
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
		if (It->Label == TEXT("PENCIL") || (It->Label == TEXT("GLASS") && OnTable(It->Mesh->Bounds.Origin))) { It->SetActorHiddenInGame(true); It->SetActorEnableCollision(false); It->Mesh->SetSimulatePhysics(false); }
	const int32 How = CVarScene.GetValueOnGameThread();
	if (How == 0) { for (AGTPerson* One : People) One->SetActorHiddenInGame(true); return; }
	Places.Load(GetWorld());
	Places.Show(GetWorld(), EGTPlace::Home);
	if (AGTPerson* Lily = Person(EGTWho::Lily)) Lily->Act(TEXT("TableDraw"), true, 0.f);
	if (AGTPerson* Maria = Person(EGTWho::Mara)) Maria->Act(TEXT("CookLoop"), true, 0.f);
	const EGTBeat First[] = { EGTBeat::Off, bFilm ? EGTBeat::Window : EGTBeat::Boot, EGTBeat::Table, EGTBeat::Dinner, EGTBeat::Nine, EGTBeat::Wake, EGTBeat::Street, EGTBeat::Trench, EGTBeat::Dugout, EGTBeat::Gate };
	Black = BlackWant = 1.f;
	Go(First[FMath::Clamp(How, 1, 9)]);
}

void AGTScene::Objective(const TCHAR* Text) { if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(Text); }

float AGTScene::Line(float At, const TCHAR* Id)
{
	const FGTLine* One = FGTLine::Find(Id);
	if (!One) return At;
	Cue(At, [this, One] { Say(One->Id); });
	return At + One->Seconds;
}

void AGTScene::Sound(float At, const TCHAR* Name, float Volume, float Pitch)
{
	const FString What = Name;
	Cue(At, [this, What, Volume, Pitch] { if (USoundBase* S = GTSound::Find(What)) UGameplayStatics::PlaySound2D(this, S, Volume, Pitch); });
}

void AGTScene::Wash(float At, const FLinearColor& Colour, float Fade) { Cue(At, [this, Colour, Fade] { WashColour = Colour; WashAlpha = 1.f; WashRate = 1.f / Fade; }); }

void AGTScene::Shake(float Power) { if (AGTCharacter* Him = Player()) Him->Jolt = FMath::Max(Him->Jolt, FMath::Min(1.2f, Power)); }

void AGTScene::Bolt(float At, float Power) { Cue(At, [this, Power] { BoltPower = Power; }); }

void AGTScene::HisAct(float At, const TCHAR* Clip, float Length, const TCHAR* Then, float BlendIn)
{
	const FString A = Clip, B = Then;
	Cue(At, [this, A, BlendIn] { if (AGTCharacter* Him = Player()) Him->Perform(A, false, BlendIn, 0.f); });
	if (!B.IsEmpty()) Cue(At + Length - 0.2f, [this, B] { if (AGTCharacter* Him = Player()) Him->Perform(B, true, 0.2f); });
}

void AGTScene::Place(EGTPlace Where)
{
	if (!Places.Has(Where)) return;
	Places.Show(GetWorld(), Where);
	Bounce->SetVisibility(false);
	AGTCharacter* Him = Player();
	for (TActorIterator<APostProcessVolume> It(GetWorld()); Him && It; ++It) if (It->bEnabled && It->Settings.bOverride_AutoExposureBias) Him->PlaceExposure = It->Settings.AutoExposureBias;
}

void AGTScene::Put(const FVector& Feet, float Yaw, bool bDirected)
{
	AGTCharacter* Him = Player();
	if (!Him) return;
	Him->Direct(bDirected);
	Him->SetActorEnableCollision(true);
	Him->GetCharacterMovement()->StopMovementImmediately();
	Him->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Him->SetActorLocationAndRotation(Feet + FVector(0, 0, Him->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 1.5f), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* C = Him->GetController()) C->SetControlRotation(FRotator(-6.f, Yaw, 0));
}

AGTExtra* AGTScene::Extra(const FVector& Feet, float Yaw, bool bSoldier, bool bPack)
{
	AGTExtra* One = GetWorld()->SpawnActor<AGTExtra>(Feet, FRotator(0, Yaw, 0));
	One->Dress(bSoldier, bPack);
	One->Face(Yaw);
	Extras.Add(One);
	return One;
}

AActor* AGTScene::Named(const TCHAR* Tag, EGTPlace Where) const
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->ActorHasTag(Tag) && FVector::Dist(It->GetActorLocation(), FGTPlaces::Origin(Where)) < 150000.f) return *It;
	return nullptr;
}

AStaticMeshActor* AGTScene::Thing(const TCHAR* Mesh, const FVector& At, float Yaw, const TCHAR* Kit)
{
	const FString Path = FString::Printf(TEXT("/Game/%s/Meshes/%s.%s"), Kit, Mesh, Mesh);
	AStaticMeshActor* One = GetWorld()->SpawnActor<AStaticMeshActor>(At, FRotator(0, Yaw, 0));
	One->SetMobility(EComponentMobility::Movable);
	One->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn));
	One->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Set.Add(One);
	return One;
}

void AGTScene::Say(const TCHAR* Id)
{
	const FGTLine* One = FGTLine::Find(Id);
	if (!One) return;
	for (AGTPerson* P : People) P->Talk = 0.f;
	Speaking = One;
	SpeakingFor = 0.f;
	// A voice in the room comes from a mouth. A voice on the air does not.
	const FString Who = One->Who;
	const bool bAir = Beat == EGTBeat::Street || Beat == EGTBeat::Pack;
	AGTPerson* From = bAir ? nullptr : Who == TEXT("maria") ? Person(EGTWho::Mara) : Who == TEXT("lily") ? Person(EGTWho::Lily) : nullptr;
	AGTCharacter* Him = Player();
	Speaker = From ? static_cast<AActor*>(From) : Who == TEXT("elias") ? static_cast<AActor*>(Him) : nullptr;
	Voice->Stop();
	Voice->SetSound(LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Voice/V_%s.V_%s"), Id, Id), nullptr, LOAD_Quiet | LOAD_NoWarn));
	// In a film shot the voice is where the microphone is.
	Voice->bAllowSpatialization = From && (Beat == EGTBeat::Table || Beat == EGTBeat::Dinner) && !bFilm;
	Voice->AttenuationSettings = Voice->bAllowSpatialization ? GTSound::Room() : nullptr;
	if (From) Voice->SetWorldLocation(From->Mouth());
	Voice->Play();
	for (const AGTPerson* P : People) if (UGTFaceInstance* M = P->Mien()) { if (P == From) M->Say(Id); else M->Hush(); }
	if (Him) if (UGTFaceInstance* M = Him->Mien()) { if (Who == TEXT("elias")) M->Say(Id); else M->Hush(); }
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->ShowSubtitle(One->Name, One->Text, One->Seconds + 0.5f);
}

void AGTScene::TickVoice()
{
	if (!Speaking) return;
	SpeakingFor += GetWorld()->GetDeltaSeconds();
	for (AGTPerson* P : People)
	{
		P->Talk = P == Speaker ? Speaking->Loudness(SpeakingFor) : 0.f;
		if (P == Speaker) Voice->SetWorldLocation(P->Mouth());
	}
	if (SpeakingFor > Speaking->Seconds) { Speaking = nullptr; Speaker = nullptr; }
}

void AGTScene::Go(EGTBeat Next)
{
	const EGTBeat Was = Beat;
	Beat = Next;
	Time = 0.f;
	Cues.Reset();
	Shots.Reset();
	Walk.Reset();
	Gaze.Reset();
	if (Next != EGTBeat::Dinner && Next != EGTBeat::Nine)
	{
		for (const TPair<TWeakObjectPtr<USceneComponent>, double>& One : Lowered) if (USceneComponent* Body = One.Key.Get()) { FVector At = Body->GetRelativeLocation(); At.Z = One.Value; Body->SetRelativeLocation(At); }
		Lowered.Reset();
	}
	ShotFrom = -1.f;
	BreachAt = PulledAt = DroppedAt = RadioAt = BookFrom = BookHis = LocketShut = -1.f;
	bRun = false;
	bTurnView = true;
	StepAt = StowAt = MapAt = -1.f;
	Packs();
	Mist->SetVisibility(false);
	Bed->Stop();
	AGTCharacter* Him = Player();
	if (!(Was == EGTBeat::Dinner && Next == EGTBeat::Nine))
	{
		for (AActor* One : Set) if (One) One->Destroy();
		for (AGTExtra* One : Extras) if (One) One->Destroy();
		Set.Reset(); Extras.Reset(); Spoons.Reset(); Bowls.Reset(); Necklace.Reset(); Worn.Reset();
		Knife = Page = Bottle = nullptr;
	}
	if (Him)
	{
		Him->Hurry(false);
		Him->bMayLook = false;
		Him->bInStory = true;
		Him->EyesOn.Reset();
		Him->SetShot(FVector::ZeroVector, FRotator::ZeroRotator, 60.f, 0.f);
		Him->ShotFocus = 0.f;
		if (!Him->OnSetDown.IsBound()) Him->OnSetDown.BindUObject(this, &AGTScene::SetDown);
		if (!Him->OnStow.IsBound()) Him->OnStow.BindUObject(this, &AGTScene::Stow);
	}
	Objective(TEXT(""));
	// Her chair is under her from the start. On the first frame nothing in the room has its weight yet.
	if (Next <= EGTBeat::Table && !bHeld) { bHeld = true; Cue(0.1f, [this]
	{
		Chair(LilySeat, 90.f);
		// Hers waits at its end of the table: by the stove it could be shoved across the way, and past her there is no room for it.
		// His stays loose beside the table. At his end it would close the way along the wall.
		Chair(MaraSeat, 180.f);
	}); }
	switch (Next)
	{
	case EGTBeat::Boot:
		if (USoundBase* Start = GTSound::Find(TEXT("ChipBoot"))) UGameplayStatics::PlaySound2D(this, Start, 0.5f);
		if (Him) Him->Direct(true);
		Black = BlackWant = 1.f;
		Cue(GTScreens::BootSeconds, [this] { Go(EGTBeat::Window); });
		break;
	case EGTBeat::Window: StartWindow(); break;
	case EGTBeat::Trench: StartTrench(); break;
	case EGTBeat::Breath: StartBreath(); break;
	case EGTBeat::Dugout: StartDugout(); break;
	case EGTBeat::Gate: StartGate(); break;
	case EGTBeat::Kitchen: StartKitchen(); break;
	case EGTBeat::Table: StartTable(); break;
	case EGTBeat::Dinner: StartDinner(); break;
	case EGTBeat::Nine: StartNine(); break;
	case EGTBeat::Wake: StartWake(); break;
	case EGTBeat::Pack: StartPack(); break;
	case EGTBeat::Street: StartStreet(); break;
	case EGTBeat::End:
		if (Him) Him->Direct(true);
		Black = BlackWant = 1.f;
		if (bRecords) Cue(5.5f, [this] { UAudioMixerBlueprintLibrary::StopRecordingOutputToAnyPath(this, EAudioRecordingExportType::WavFile, TEXT("film"), FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Film"))); UE_LOG(LogTemp, Display, TEXT("FILM DONE")); });
		break;
	default: break;
	}
	TickShots();
}

void AGTScene::Seek(float To)
{
	// Everything that should have happened by then happens now, except what was said.
	Time = To;
	TArray<FCue> Due;
	for (int32 i = Cues.Num() - 1; i >= 0; --i) if (Cues[i].At <= To) { Due.Insert(Cues[i], 0); Cues.RemoveAt(i); }
	for (const FCue& One : Due) One.Do();
	if (Speaking) { Speaking = nullptr; Voice->Stop(); }
}

void AGTScene::TickShots()
{
	AGTCharacter* Him = Player();
	if (!Him) return;
	const FShot* Now = Shots.FindByPredicate([this](const FShot& S) { return Time >= S.From && Time < S.To; });
	if (!Now) { if (ShotFrom >= 0.f) { ShotFrom = -1.f; Him->SetShot(FVector::ZeroVector, FRotator::ZeroRotator, 60.f, 0.f); Him->ShotFocus = 0.f; if (const APlayerController* C = Cast<APlayerController>(Him->GetController()); C && C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame(); } return; }
	// A cut is not a very fast move: without this its first frame is smeared across the screen.
	if (Now->From != ShotFrom)
	{
		ShotFrom = Now->From;
		if (const APlayerController* C = Cast<APlayerController>(Him->GetController()); C && C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame();
		if (Now->OnCut) Now->OnCut();
	}
	const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp((Time - Now->From) / (Now->To - Now->From), 0.f, 1.f), Now->Ease);
	FVector Eye = FMath::Lerp(Now->EyeA, Now->EyeB, A), To = FMath::Lerp(Now->LookA, Now->LookB, A);
	if (Now->Follow) Now->Follow(Eye, To);
	// Someone is holding the camera.
	const float Far = FVector::Dist(Eye, To) / 100.f;
	To += FVector(0.5f * FMath::PerlinNoise1D(Time * 0.5f + 17.f), FMath::PerlinNoise1D(Time * 0.45f + 3.f), FMath::PerlinNoise1D(Time * 0.55f + 9.f)) * Now->Hand * Far * 2.2f;
	// Out of the kitchen the last shot becomes the player's own view, with no cut.
	const bool bInto = !bFilm && Beat == EGTBeat::Kitchen && Now == &Shots.Last();
	const float Alpha = bInto ? 1.f - FMath::SmoothStep(Now->To - 1.9f, Now->To - 0.1f, Time) : 1.f;
	Him->ShotFocus = Now->Blur > 0.f ? FVector::Dist(Eye, FMath::Lerp(Now->LookA, Now->LookB, A)) : 0.f;
	if (Now->Follow && Now->Blur > 0.f) Him->ShotFocus = FVector::Dist(Eye, To);
	Him->ShotStop = Now->Blur;
	Him->SetShot(Eye, (To - Eye).Rotation(), FMath::Lerp(Now->FovA, Now->FovB, A), Alpha, Now->Stops);
}

void AGTScene::TickWalk(float DeltaTime)
{
	AGTCharacter* Him = Player();
	if (!Him) return;
	if (Walk.IsEmpty())
	{
		// Standing, he turns to what he is about to do.
		if (AController* C = Him->GetController(); C && Gaze.IsSet()) C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), (Gaze.GetValue() - Him->GetPawnViewLocation()).Rotation(), DeltaTime, 6.f));
		return;
	}
	const FVector Way = (Walk[0] - Him->GetActorLocation()) * FVector(1, 1, 0);
	// A long frame must not carry him past the spot, or he turns around for it.
	if (Way.Size() < FMath::Max(bRun ? 45.f : 14.f, Him->GetVelocity().Size2D() * DeltaTime * 1.5f)) { Walk.RemoveAt(0); return; }
	Him->AddMovementInput(Way.GetSafeNormal(), bRun ? 1.f : Walk.Num() == 1 ? FMath::Clamp(Way.Size() / 60.f, 0.35f, 0.75f) : 0.75f);
	if (AController* C = Him->GetController(); C && bTurnView) C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), FRotator(-6.f, Way.Rotation().Yaw, 0), DeltaTime, 3.5f));
}

void AGTScene::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Black = FMath::FInterpConstantTo(Black, BlackWant, DeltaTime, BlackRate);
	WashAlpha = FMath::Max(0.f, WashAlpha - DeltaTime * WashRate);
	BoltPower = FMath::Max(0.f, BoltPower - DeltaTime * 3.5f);
	// Lightning is never one flash: it stutters.
	// In its place before the cut to it, or the first picture is black.
	if (Beat == EGTBeat::Dugout && Necklace.Num()) Lightning->SetWorldLocation(Necklace[0]->GetActorLocation() + Necklace[0]->GetActorRightVector() * 17.f + Necklace[0]->GetActorUpVector() * 13.f + Necklace[0]->GetActorForwardVector() * 16.f);
	if (Beat == EGTBeat::Dugout) { Lightning->SetLightColor(FLinearColor(1.f, 0.72f, 0.42f)); /* as late as the picture: a frame more and it flashes in his face after the cut */ Lightning->SetIntensity(Time > 2.38f && Time + DeltaTime < LocketCut ? 105.f : 0.f); }
	else { Lightning->SetLightColor(FLinearColor(0.72f, 0.84f, 1.f)); Lightning->SetWorldLocation(In(8.6f, 1.6f, 3.2f)); }
	if (Beat != EGTBeat::Dugout) Lightning->SetIntensity(BoltPower > 0.f ? 260000.f * BoltPower * (0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 47.f)) : 0.f);
	if (Beat == EGTBeat::Off) return;
	Time += DeltaTime;
	TickWalk(DeltaTime);
	// Holding space skips to the next place the player has something to do.
	if (!bFilm && Beat < EGTBeat::Table)
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const AGTCharacter* Him = Player();
		SkipHeld = PC && Him && Him->IsDirected() && (PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom)) ? SkipHeld + DeltaTime : 0.f;
		if (SkipHeld > 0.8f)
		{
			SkipHeld = 0.f;
			Speaking = nullptr;
			Voice->Stop();
			Go(Beat == EGTBeat::Boot ? EGTBeat::Window : Beat == EGTBeat::Window ? EGTBeat::Trench : Beat < EGTBeat::Gate ? EGTBeat::Gate : EGTBeat::Table);
			return;
		}
	}
	for (int32 i = 0; i < Cues.Num(); ++i)
	{
		if (Cues[i].At > Time) continue;
		const TFunction<void()> Do = Cues[i].Do;
		const EGTBeat Was = Beat;
		const float At = Time;
		Cues.RemoveAt(i--);
		Do();
		if (Beat != Was || Time < At) return;
	}
	TickVoice();
	if (Beat == EGTBeat::Trench) TickTrench();
	if (Beat == EGTBeat::Gate) TickGate(DeltaTime);
	if (Beat == EGTBeat::Table) TickTable();
	if (Beat == EGTBeat::Nine) TickNine(DeltaTime);
	if (Beat == EGTBeat::Street) TickStreet();
	TickStep();
	TickHands();
	TickShots();
	LogPoses();
	if (Beat == EGTBeat::Dinner) TickDinner();
}

bool AGTScene::DrawOver(UCanvas* Canvas)
{
	if (Beat == EGTBeat::Off) return false;
	auto Cover = [Canvas](const FLinearColor& Colour)
	{
		if (Colour.A <= 0.f) return;
		FCanvasTileItem Sheet(FVector2D::ZeroVector, FVector2D(Canvas->SizeX, Canvas->SizeY), Colour);
		Sheet.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Sheet);
	};
	Cover(FLinearColor(WashColour.R, WashColour.G, WashColour.B, WashAlpha * WashAlpha));
	Cover(FLinearColor(0, 0, 0, Black));
	if (Beat == EGTBeat::Boot) GTScreens::DrawChip(Canvas, EGTChip::Boot, Time);
	if (Beat == EGTBeat::Nine && BreachAt > 0.f && Time > BreachAt && Time < BreachAt + GTScreens::SecondRefusal + 0.85f) GTScreens::DrawChip(Canvas, EGTChip::Breach, Time - BreachAt);
	if (Beat == EGTBeat::End && Time > 1.5f) GTScreens::DrawTitle(Canvas, Time - 1.5f);
	// While he fights his own hand.
	if (Beat == EGTBeat::Nine && Asked > 0.f && DroppedAt < 0.f && Time > Asked)
	{
		const float S = Canvas->SizeY / 1080.f, X = Canvas->SizeX * 0.5f, Y = 820.f * S, W = 300.f * S;
		const FLinearColor Pale(0.80f, 0.92f, 0.84f, 0.9f);
		auto Box = [Canvas](float BX, float BY, float BW, float BH, const FLinearColor& C) { FCanvasTileItem T(FVector2D(BX, BY), FVector2D(BW, BH), C); T.BlendMode = SE_BLEND_Translucent; Canvas->DrawItem(T); };
		Box(X - W * 0.5f, Y, W, 8.f * S, FLinearColor(0, 0, 0, 0.5f));
		Box(X - W * 0.5f, Y, W * FMath::Clamp(Force, 0.f, 1.f), 8.f * S, Pale);
		if (AGTHud* Hud = AGTHud::Get(this)) Hud->DrawWords(TEXT("HOLD [E]  OPEN YOUR HAND"), X / S, 780.f, 20.f);
	}
	const AGTCharacter* Him = Player();
	return Him && (Him->IsDirected() || ShotFrom >= 0.f || Beat == EGTBeat::End || Beat == EGTBeat::Boot) && !(Beat == EGTBeat::Table && bFilm);
}

// ---------------------------------------------------------------- the window and the war

void AGTScene::StartWindow()
{
	Place(EGTPlace::Home);
	Put(In(6.54f, 2.90f, 0.f), 0.f, true);
	if (AGTCharacter* Him = Player()) { Him->Perform(AtWindow(), true, 0.f); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Sad; }
	if (AGTPerson* Maria = Person(EGTWho::Mara)) Maria->Act(TEXT("CookLoop"), true, 0.f);
	if (AGTPerson* Lily = Person(EGTWho::Lily)) Lily->Act(TEXT("TableDraw"), true, 0.f);
	Lightning->SetWorldLocation(In(8.6f, 1.6f, 3.2f));
	Black = 1.f;
	BlackWant = 0.f;
	BlackRate = 0.6f;
	Bolt(3.2f, 0.35f);
	Sound(4.4f, TEXT("Thunder_1"), 0.35f);
	Bolt(9.25f, 0.5f);
	Bolt(9.55f, 1.f);
	Wash(9.62f, FLinearColor(0.85f, 0.92f, 1.f), 0.5f);
	Cue(9.66f, [this] { Go(EGTBeat::Trench); });
	Shots = {
		{ 0.f, 5.6f, In(46.f, -8.5f, 5.6f), In(11.4f, 1.9f, 2.1f), In(14.f, 1.5f, 1.4f), In(6.9f, 2.78f, 1.52f), 34.f, 31.f, 1.5f, 0.2f },
		{ 5.6f, 99.f, In(7.00f, 1.99f, 1.69f), In(6.98f, 2.12f, 1.69f), In(6.62f, 2.87f, 1.74f), In(6.62f, 2.86f, 1.74f), 36.f, 30.f, 1.f, 0.3f, 0.f, 2.8f },
	};
}

void AGTScene::StartTrench()
{
	Place(EGTPlace::War);
	for (TActorIterator<AGTWeather> It(GetWorld()); It; ++It) It->Cover = 0;
	Black = BlackWant = 0.f;
	WashColour = FLinearColor(1.f, 0.86f, 0.66f); WashAlpha = 1.f; WashRate = 2.2f;
	Reached = 0;
	Put(InWar(3.4f, 0.f, 0.f), 0.f, true);
	AGTCharacter* Him = Player();
	if (Him) if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Tense;
	AGTBlast::Land(GetWorld(), InWar(8.5f, -2.8f, 2.4f), 1.f);
	Sound(0.2f, TEXT("CrowdRun_0"), 0.6f);
	Sound(0.9f, TEXT("Burst_1"), 0.5f);
	Sound(1.4f, TEXT("Whizz_0"), 0.6f);
	Sound(1.6f, TEXT("Burst_0"), 0.7f);
	Sound(3.1f, TEXT("Whizz_2"), 0.5f);
	// They are already running, on his left; on his right is the camera. One stays close in front of him all the way.
	AGTExtra* Near = Extra(InWar(-1.6f, 0.45f, 0.f), 0.f, true);
	Cue(1.9f, [Near] { Near->Follow({ InWar(10.f, 0.35f, 0), InWar(13.f, 1.9f, 0), InWar(22.f, 1.9f, 0), InWar(25.f, 0.66f, 0), InWar(37.f, 0.66f, 0), InWar(46.f, 0.6f, 0) }, 480.f); });
	for (int32 i = 0; i < 3; ++i)
	{
		AGTExtra* Runs = Extra(InWar(-4.4f + i * 2.6f, 0.46f + 0.07f * i, 0.f), 0.f, true);
		const float Y = i % 2 ? 0.4f : -0.45f;
		Cue(0.6f + i * 0.15f, [Runs, Y, i] { Runs->Follow({ InWar(4.8f, 0.46f + 0.07f * i, 0), InWar(10.f, Y, 0), InWar(13.f, 1.6f + Y, 0), InWar(22.f, 1.6f + Y, 0), InWar(25.f, Y, 0), InWar(37.f, Y, 0), InWar(46.f, Y, 0) }, 460.f); });
	}
	// The line is broken: light and fire from where they come.
	Cue(1.5f, [this] { AGTBlast::Land(GetWorld(), InWar(-5.5f, 1.2f, 2.0f), 1.1f); });
	Cue(1.9f, [this] { Fill(InWar(4.35f, -0.75f, 1.95f), InWar(3.5f, -0.1f, 1.58f), 1.6f, 2600.f); });
	if (Him) Him->Perform(TEXT("TrenchShout"), false, 0.f, 0.f);
	const float Told = Line(1.95f, TEXT("W02"));
	const float Start = Told + 0.35f;
	Cue(Start, [this, Him]
	{
		if (!Him) return;
		Him->Perform(TEXT(""), false, 0.f);
		Him->Direct(false);
		Him->EyesOn.Reset();
		Fill(FVector::ZeroVector, FVector::ForwardVector, 0.f);
		Objective(TEXT("RUN TO THE GATE"));
		if (bFilm) { bRun = true; Him->Hurry(true); Walk = { InWar(10.f, 0, 0), InWar(13.2f, 1.6f, 0), InWar(22.f, 1.6f, 0), InWar(25.2f, 0, 0), InWar(39.f, 0, 0) }; }
	});
	Shots = {
		// Behind him, low, as the shell lands: he looks round to them and they run past. Then his face, with the fire coming down the trench behind him.
		{ 0.f, 1.9f, InWar(1.0f, -0.42f, 0.95f), InWar(1.45f, -0.40f, 1.10f), InWar(7.f, 0.25f, 1.70f), InWar(6.f, 0.15f, 1.62f), 56.f, 50.f, 1.f, 1.1f },
		{ 1.9f, Start, InWar(4.60f, -0.60f, 1.52f), InWar(4.45f, -0.56f, 1.54f), FVector(0, 0, 2.f), FVector(0, 0, 1.f), 46.f, 42.f, 1.f, 0.9f, 0.f, 2.8f, OnHim() },
	};
}

void AGTScene::TickTrench()
{
	const AGTCharacter* Him = Player();
	if (!Him || Him->IsDirected()) return;
	// The shells follow him home. Each one lands once, a little ahead and to the side.
	struct FHit { float When, X, Y; float Size; };
	static const FHit Hits[] = { { 6.5f, 13.f, -2.6f, 0.9f }, { 12.f, 19.f, 5.0f, 1.f }, { 18.f, 25.5f, -2.9f, 1.f }, { 24.f, 31.f, 3.6f, 1.1f }, { 31.f, 36.5f, -4.6f, 1.f } };
	const float X = float(Him->GetActorLocation().X - FGTPlaces::Origin(EGTPlace::War).X) / 100.f;
	while (Reached < UE_ARRAY_COUNT(Hits) && X > Hits[Reached].When)
	{
		const FHit H = Hits[Reached++];
		AGTBlast::Land(GetWorld(), InWar(H.X, H.Y, H.X > 34.f ? 0.1f : 2.4f), H.Size);
		// One of them doesn't make it.
		if (Reached == 4 && Extras.Num()) Extras[0]->Fall();
	}
	// It is the one who asked. He stays a few steps ahead until then, close enough to be seen.
	if (Reached < 4 && Extras.Num()) Extras[0]->Hurry(FMath::Clamp(500.f - 1.2f * (float(Extras[0]->GetActorLocation().X - Him->GetActorLocation().X) - 680.f), 200.f, 580.f));
	if (X < 37.2f || Reached > 90) return;
	Reached = 99;
	AGTBlast::Land(GetWorld(), InWar(39.5f, 2.6f, 0.3f), 1.2f);
	Wash(Time + 0.12f, FLinearColor(1.f, 0.88f, 0.70f), 1.4f);
	Cue(Time + 0.2f, [this] { Go(EGTBeat::Breath); });
}

void AGTScene::StartBreath()
{
	Place(EGTPlace::Home);
	Objective(TEXT(""));
	Put(In(6.54f, 2.90f, 0.f), 0.f, true);
	AGTCharacter* Him = Player();
	// He was running a moment ago: nothing of that may carry him along here.
	if (Him) { Him->GetCharacterMovement()->DisableMovement(); Him->Perform(AtWindow(), true, 0.f); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Sad; }
	HisAct(1.7f, TEXT("WindowNecklace"), 99.f, TEXT(""), 0.3f);
	WearNecklace();
	// His breath on the cold glass.
	if (UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Home/Materials/MI_Steam.MI_Steam"), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		Mist->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
		MistLook = Mist->CreateDynamicMaterialInstance(0, Look);
		MistLook->SetScalarParameterValue(TEXT("Seed"), 3.3f);
		Mist->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZY(FVector(-1, 0, 0), FVector::UpVector).ToQuat(), In(7.02f, 2.90f, 1.60f), FVector(0.30f, 0.24f, 1.f)));
		Mist->SetVisibility(true);
	}
	Sound(0.4f, TEXT("Thunder_0"), 0.5f);
	Sound(3.2f, TEXT("ChainClick_0"), 0.5f, 0.9f);
	Wash(5.45f, FLinearColor(0, 0, 0), 0.5f);
	Cue(5.5f, [this] { Go(EGTBeat::Dugout); });
	Shots = {
		{ 0.f, 1.75f, In(6.93f, 2.22f, 1.63f), In(6.94f, 2.27f, 1.63f), FVector(6.f, 0.f, 3.f), FVector(6.f, 0.f, 3.f), 44.f, 41.f, 1.f, 0.35f, 0.f, 2.8f, OnHim() },
		{ 1.75f, 99.f, In(6.96f, 1.78f, 1.54f), In(6.96f, 1.86f, 1.54f), FVector(9.f, 0.f, -15.f), FVector(8.f, 0.f, -14.f), 54.f, 52.f, 1.f, 0.35f, 0.f, 2.8f, OnHim() },
	};
}

void AGTScene::StartDugout()
{
	Place(EGTPlace::War);
	Black = BlackWant = 0.f;
	for (TActorIterator<AGTWeather> It(GetWorld()); It; ++It) It->Cover = 2;
	// On the edge of the bed along the wall, his back to the earth.
	Put(InWar(0.78f - HisSeatBack * 0.01f, 30.f, 0.f), 180.f, true);
	AGTCharacter* Him = Player();
	if (!Him) return;
	Him->SetActorEnableCollision(false);
	Him->GetCharacterMovement()->DisableMovement();
	Him->Perform(TEXT("LocketSit"), false, 0.f, 0.f);
	if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Warm;
	for (const TCHAR* What : { TEXT("SM_Locket"), TEXT("SM_LocketLid"), TEXT("SM_LocketChainHand") }) Necklace.Add(Thing(What, Him->GetActorLocation(), 0.f, TEXT("War")));
	LocketShut = 4.7f;
	Fill(InWar(-0.6f, 30.75f, 1.15f), InWar(0.5f, 30.f, 1.25f), 0.9f, 2600.f);
	Sound(0.8f, TEXT("ShellFar_1"), 0.25f, 0.8f);
	Line(2.7f, TEXT("W03"));
	Sound(4.72f, TEXT("ChainClick_1"), 0.8f);
	Sound(6.2f, TEXT("ShellFall_0"), 0.5f);
	Wash(7.15f, FLinearColor(1.f, 0.84f, 0.62f), 0.8f);
	Cue(7.2f, [this] { Go(EGTBeat::Gate); });
	auto OnLocket = [this](float Away) { return [this, Away](FVector& Eye, FVector& To)
	{
		if (Necklace.IsEmpty()) return;
		const FVector Face = Necklace[0]->GetActorRightVector(), Top = Necklace[0]->GetActorUpVector(), Side = Necklace[0]->GetActorForwardVector();
		To = Necklace[0]->GetActorLocation() - Top * 0.8f;
		Eye = To + (Face + Top * 0.20f + Side * 0.12f).GetSafeNormal() * Away;
		Lightning->SetWorldLocation(Eye + Top * 14.f + Side * 16.f);
	}; };
	Shots = {
		{ 0.f, 2.4f, InWar(-1.15f, 31.15f, 1.35f), InWar(-1.05f, 31.0f, 1.30f), InWar(0.75f, 29.95f, 0.93f), InWar(0.75f, 29.95f, 0.96f), 46.f, 43.f, 1.f, 0.4f },
		{ 2.4f, LocketCut, InWar(0, 30, 1.2f), InWar(0, 30, 1.2f), InWar(0, 30, 1), InWar(0, 30, 1), 30.f, 28.f, 1.f, 0.10f, 0.f, 5.6f, OnLocket(17.f) },
		{ LocketCut, 99.f, InWar(-0.45f, 29.45f, 1.02f), InWar(-0.38f, 29.50f, 1.03f), InWar(0.42f, 30.f, 1.16f), InWar(0.42f, 30.f, 1.17f), 37.f, 34.f, 1.f, 0.35f, 0.f, 2.8f },
	};
}

/** Standing still, his right shoulder is back: his chest looks this many degrees to the right of where he faces. */
static constexpr float Stance = 25.f;
/** From the pull of the lever to the moment the gate is shut. */
static constexpr float GateTakes = 7.6f;

void AGTScene::StartGate()
{
	Place(EGTPlace::War);
	Black = BlackWant = 0.f;
	if (!Gate) { Gate = Named(TEXT("WarGate"), EGTPlace::War); if (Gate) GateOpen = Gate->GetActorTransform(); }
	if (!Lever) { Lever = Named(TEXT("WarLever"), EGTPlace::War); if (Lever) LeverUp = Lever->GetActorTransform(); }
	if (Gate) Gate->SetActorTransform(GateOpen);
	if (Lever)
	{
		Lever->SetActorTransform(LeverUp);
		// He stands right up against it: it must not push him away when it comes down.
		Lever->SetActorEnableCollision(false);
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It) if (FVector::Dist(It->GetActorLocation(), LeverUp.GetLocation()) < 2.f) It->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	}
	for (TActorIterator<AGTWeather> It(GetWorld()); It; ++It) It->Cover = 1;
	Put(InWar(42.0f, -1.25f, 0.f), 180.f, true);
	AGTCharacter* Him = Player();
	if (Him) { Him->Perform(TEXT("GateRadio"), false, 0.f, 0.f); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Tense; }
	AGTBlast::Land(GetWorld(), InWar(31.f, -5.5f, 0.6f), 1.2f);
	AGTExtra* Briggs = Extra(InWar(42.15f, 1.05f, 0.f), 180.f, true);
	Briggs->Play(TEXT("Rifle/MF_Rifle_Idle_ADS"));
	AGTExtra* Other = Extra(InWar(43.6f, 1.75f, 0.f), 180.f, true);
	Other->Play(TEXT("Rifle/MF_Rifle_Idle_ADS"));
	for (float At : { 0.9f, 2.9f, 5.3f, 7.1f, 9.2f, 11.f }) Sound(At, At > 5.f ? TEXT("Burst_0") : TEXT("Burst_2"), 0.4f);
	for (float At : { 1.9f, 6.1f, 10.4f }) Sound(At, TEXT("Whizz_1"), 0.45f);
	Line(0.6f, TEXT("W04"));
	Sound(4.25f, TEXT("RadioOn_0"), 0.5f);
	const float Heard = Line(4.4f, TEXT("W05"));
	Cue(5.2f, [this] { AGTBlast::Land(GetWorld(), InWar(26.f, 4.f, 2.4f), 1.1f); });
	Cue(Heard + 0.1f, [Briggs] { Briggs->Face(150.f); });
	const float Told = Line(Heard + 0.3f, TEXT("W06"));
	AActor* Spot = Named(TEXT("LeverSpot"), EGTPlace::War);
	Cue(Told + 0.2f, [this, Him, Spot] { if (Him) Him->EyesOn = Spot; AGTBlast::Land(GetWorld(), InWar(35.5f, 3.5f, 0.1f), 0.9f); });
	const float Mine = Told + 2.4f;
	if (AGTSpot* S = Cast<AGTSpot>(Spot)) { S->bReady = true; S->HoldSeconds = 0.9f; }
	if (bFilm) Cue(Mine, [this] { PullLever(); });
	else Cue(Mine, [this, Him] { if (Him && PulledAt < 0.f) { Him->Perform(TEXT(""), false, 0.f); Him->Direct(false); Him->EyesOn.Reset(); Objective(TEXT("SHUT THE GATE")); } });
	Shots = {
		{ 0.f, 4.25f, InWar(45.6f, 0.15f, 1.55f), InWar(45.0f, 0.05f, 1.55f), InWar(37.f, -0.2f, 1.45f), InWar(37.f, -0.2f, 1.45f), 48.f, 45.f, 1.f, 0.6f },
		{ 4.25f, Heard + 0.2f, InWar(41.05f, -0.72f, 1.60f), InWar(41.10f, -0.74f, 1.60f), FVector(0, 0, 1.f), FVector(0, 0, 1.f), 38.f, 35.f, 1.f, 0.6f, 0.f, 2.8f, OnHim() },
		{ Heard + 0.2f, Told + 0.15f, InWar(43.15f, -0.35f, 1.52f), InWar(43.1f, -0.32f, 1.52f), InWar(41.9f, 1.02f, 1.56f), InWar(41.9f, 1.02f, 1.56f), 42.f, 40.f, 1.f, 0.6f, 0.f, 2.8f },
		{ Told + 0.15f, Mine, InWar(43.0f, -1.02f, 1.58f), InWar(42.9f, -1.05f, 1.56f), InWar(41.75f, -1.95f, 1.45f), InWar(41.72f, -2.0f, 1.42f), 46.f, 42.f, 1.f, 0.4f, 0.f, 2.8f },
	};
}

void AGTScene::PullLever()
{
	AGTCharacter* Him = Player();
	if (PulledAt >= 0.f || !Him) return;
	PulledAt = Time;
	const float T = Time;
	Objective(TEXT(""));
	if (AGTSpot* S = Cast<AGTSpot>(Named(TEXT("LeverSpot"), EGTPlace::War))) S->bReady = false;
	Him->EyesOn.Reset();
	// Far enough away to hang his weight on it: 80 cm, and his chest to it.
	Put(InWar(41.6f, -2.42f + 0.80f, 0.f), 90.f - Stance, true);
	Him->Perform(TEXT("LeverPull"), false, 0.15f, 0.f, true);
	// The handle moves first, then his hands.
	Him->AddTickPrerequisiteActor(this);
	Sound(T + 1.15f, TEXT("LeverBig_0"), 1.f);
	Sound(T + 1.9f, TEXT("GateRun_0"), 0.85f);
	Cue(T + 1.7f, [this] { AGTBlast::Land(GetWorld(), InWar(27.f, -3.6f, 2.4f), 1.f); });
	if (Extras.Num()) { AGTExtra* Briggs = Extras[0]; Cue(T + 2.f, [Briggs] { Briggs->LoseRifle(); Briggs->Face(65.f); Briggs->Play(TEXT("KBriggsPoint"), false); }); Cue(T + 5.5f, [Briggs] { Briggs->Face(180.f); Briggs->Stay(true); }); }
	Line(T + 2.2f, TEXT("W07"));
	// Only now, with the gate already moving, they come out of the smoke. They have thrown away their rifles. The last one can't run.
	const float Out = T + 3.1f, Shut = T + GateTakes;
	struct FLate { float X, Y, Speed, At; const TCHAR* Then; float Rate, Tall; };
	static const FLate Late[] = { { 27.5f, 0.55f, 430.f, 0.72f, TEXT("KPoundA"), 1.12f, 1.f }, { 25.9f, -0.45f, 415.f, -0.60f, TEXT("KPoundB"), 0.94f, 1.035f }, { 29.5f, 0.05f, 185.f, 0.05f, TEXT("KPoundA"), 0.78f, 0.96f } };
	for (const FLate& One : Late)
		Cue(Out, [this, One]
		{
			AGTExtra* Man = Extra(InWar(One.X, One.Y, 0.f), 0.f, true);
			Man->LoseRifle();
			if (One.Speed < 300.f) Man->Gait(TEXT("KLimp"), 127.f);
			Man->Then(One.Then, One.Rate);
			Man->SetActorScale3D(FVector(One.Tall));
			Man->Follow({ InWar(34.f, One.Y * 0.8f, 0), InWar(40.12f, One.At, 0) }, One.Speed);
		});
	Cue(Out + 1.6f, [this] { AGTBlast::Land(GetWorld(), InWar(29.5f, 2.8f, 1.8f), 1.1f); });
	// He has turned round to them, and stays where he is.
	Cue(T + 5.6f, [this, Him] { if (!Him) return; Put(InWar(42.45f, -0.35f, 0.f), 180.f, true); Him->Perform(TEXT("GateAfter"), false, 0.f, 0.f); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Sad; });
	// Only as much light as it takes to see their faces.
	Fill(InWar(42.55f, -2.55f, 1.95f), InWar(41.6f, -1.75f, 1.55f), 1.5f, 2700.f);
	Cue(T + 2.05f, [this] { Fill(InWar(42.55f, 0.32f, 1.46f), InWar(42.13f, 1.05f, 1.68f), 2.4f, 3600.f); });
	Cue(T + 5.6f, [this] { Fill(InWar(41.62f, -0.52f, 1.50f), InWar(42.42f, -0.35f, 1.68f), 5.5f, 4200.f); });
	Sound(Shut, TEXT("GateShut_0"), 1.f);
	Cue(Shut, [this] { Shake(0.8f); });
	// Outside: all of them at once. Inside: what is left of it through the steel.
	for (const float At : { 0.75f, 1.05f, 1.4f, 1.62f, 1.95f, 2.3f, 2.5f }) { Sound(Shut + At, At > 1.5f ? TEXT("Fist_3") : TEXT("Fist_0"), 0.75f, 1.12f); Cue(Shut + At, [this] { Shake(0.12f); }); }
	Sound(Shut + 0.6f, TEXT("MenBehind_0"), 0.6f);
	for (const float At : { 3.3f, 3.75f, 4.5f }) Sound(Shut + At, At > 4.f ? TEXT("Fist_1") : TEXT("Fist_3"), 0.55f, 0.92f);
	const float Last = Shut + 5.9f;
	for (int32 i = 0; i < 2; ++i) { Sound(Last + i * 0.95f, i ? TEXT("Fist_1") : TEXT("Fist_0"), 1.f); Cue(Last + i * 0.95f, [this] { Shake(0.28f); }); }
	// The third one is a spoon.
	Cue(Last + 2 * 0.95f - 0.28f, [this] { Go(EGTBeat::Kitchen); });
	Shots.RemoveAll([T](const FShot& S) { return S.From >= T; });
	for (FShot& S : Shots) S.To = FMath::Min(S.To, T);
	Shots.Append({
		// The lever. The door begins to move and Briggs sees what he has done.
		{ T, T + 2.05f, InWar(42.85f, -1.95f, 1.50f), InWar(42.72f, -2.0f, 1.38f), InWar(41.6f, -2.08f, 1.48f), InWar(41.6f, -2.12f, 1.22f), 50.f, 47.f, 1.f, 0.5f },
		{ T + 2.05f, T + 3.75f, InWar(43.45f, -0.75f, 1.52f), InWar(43.35f, -0.65f, 1.54f), InWar(41.85f, 1.05f, 1.55f), InWar(41.75f, 1.0f, 1.57f), 52.f, 49.f, 1.f, 0.7f, 0.f, 2.8f },
		// Through what is left of the gap.
		{ T + 3.75f, T + 5.6f, InWar(43.6f, -0.75f, 1.45f), InWar(43.0f, -0.72f, 1.45f), InWar(30.f, -0.2f, 1.15f), InWar(31.f, -0.35f, 1.20f), 24.f, 22.f, 1.f, 0.7f },
		// With them, running at the light. He stands in it.
		{ T + 5.6f, Shut + 0.35f, InWar(33.6f, -0.35f, 1.35f), InWar(36.2f, -0.75f, 1.45f), InWar(42.f, -0.45f, 1.40f), InWar(42.f, -0.55f, 1.45f), 40.f, 38.f, 1.f, 1.3f },
		{ Shut + 0.35f, Shut + 2.75f, InWar(38.75f, -1.75f, 1.62f), InWar(38.95f, -1.60f, 1.60f), InWar(40.35f, 0.15f, 1.50f), InWar(40.35f, 0.1f, 1.48f), 50.f, 47.f, 1.f, 1.1f },
		{ Shut + 2.75f, Last - 0.55f, InWar(41.45f, -0.05f, 1.63f), InWar(41.52f, -0.08f, 1.64f), FVector(0, 0, 1.f), FVector(0, 0, 1.f), 38.f, 33.f, 1.f, 0.4f, 0.f, 2.8f, OnHim() },
		{ Last - 0.55f, 999.f, InWar(44.4f, 0.35f, 1.50f), InWar(43.6f, 0.30f, 1.50f), InWar(40.7f, 0.05f, 1.45f), InWar(40.7f, 0.05f, 1.45f), 42.f, 36.f, 1.4f, 0.3f },
	});
}

void AGTScene::TickGate(float DeltaTime)
{
	if (PulledAt < 0.f) return;
	const float T = Time - PulledAt;
	// The same curve as lever_at() in Art/Animation/acted.py, where his hands follow it. The scene runs before his body does, so it looks one frame ahead.
	const float Down = FMath::SmoothStep(0.95f, 1.85f, T + DeltaTime), Shut = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp((T - 1.9f) / (GateTakes - 1.9f), 0.f, 1.f), 1.25f);
	if (Lever) Lever->SetActorRotation(FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(110.f * Down)) * LeverUp.GetRotation());
	// Both hands stay on the rubber of the handle, which leans 35 degrees out from the wall when it is up.
	if (AGTCharacter* Him = Player(); Him && Lever && T > 0.45f && T < 5.5f)
	{
		auto On = [this](float Along) { return Lever->GetActorTransform().TransformPositionNoScale(FVector(0, -Along * FMath::Sin(FMath::DegreesToRadians(35.f)), Along * FMath::Cos(FMath::DegreesToRadians(35.f)))); };
		const float Firm = FMath::SmoothStep(0.6f, 0.8f, T);
		Him->Hold(On(40.f), On(50.f), Firm, Firm);
	}
	if (Gate) Gate->SetActorLocation(GateOpen.GetLocation() + FVector(0, 355.f * Shut + (Shut < 1.f ? 0.4f * FMath::Sin(T * 60.f) : 0.f), 0));
}

// ---------------------------------------------------------------- home

void AGTScene::StartKitchen()
{
	Place(EGTPlace::Home);
	Black = BlackWant = 0.f;
	Put(In(6.54f, 2.90f, 0.f), 0.f, true);
	AGTPerson* Maria = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	if (Him) { Him->Perform(TEXT("WindowNecklace"), false, 0.f, 0.f); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Sad; }
	WearNecklace();
	if (Maria) { Maria->Act(TEXT("CookLoop"), true, 0.f); Maria->Act(TEXT("CookKnock"), false, 0.f); if (UGTFaceInstance* M = Maria->Mien()) M->Mood = EGTMood::Warm; }
	if (Lily) { Lily->Act(TEXT("TableDraw"), true, 0.f); if (UGTFaceInstance* M = Lily->Mien()) M->Mood = EGTMood::Calm; }
	Sound(0.27f, TEXT("SpoonPot_0"), 1.f, 0.8f);
	Sound(0.53f, TEXT("SpoonPot_1"), 0.8f);
	Sound(0.81f, TEXT("SpoonPot_1"), 0.7f, 1.05f);
	Cue(2.1f, [Maria, Him] { if (Maria) { Maria->Act(TEXT("CookGlance"), false); } });
	const float A = Line(2.6f, TEXT("D01"));
	const float B = Line(A + 1.9f, TEXT("D02"));
	// He lets go of it.
	HisAct(B + 0.5f, AtWindow(), 99.f, TEXT(""), 0.9f);
	Sound(B + 0.8f, TEXT("ChainClick_0"), 0.4f);
	const float C = B + 2.3f;
	Cue(C - 0.2f, [Maria] { if (Maria) Maria->Act(TEXT("CookGlance"), false); });
	const float D = Line(C, TEXT("D03"));
	constexpr float TurnLasts = 2.3f;
	const float Turn = C + 1.3f;
	Cue(Turn, [Him] { if (Him) Him->Perform(TEXT("WindowTurn"), false, 0.25f, 0.f); });
	Cue(Turn + TurnLasts - 0.03f, [this, Him] { if (Him) { Him->Perform(TEXT(""), false, 0.f); Him->SetActorRotation(FRotator(0, 180.f, 0)); bTurnView = false; if (AController* C = Him->GetController()) C->SetControlRotation(FRotator(-7.f, 160.f, 0)); Walk = { In(5.62f, 2.50f, 0) }; } });
	const float End = D + 0.6f;
	Cue(End, [this] { Go(EGTBeat::Table); });
	Shots = {
		{ 0.f, 1.9f, In(3.90f, 0.30f, 1.30f), In(3.92f, 0.29f, 1.34f), In(3.34f, 0.50f, 1.10f), In(3.34f, 0.49f, 1.12f), 34.f, 36.f, 1.f, 0.3f, 0.f, 2.8f },
		// Past him to her: she has been watching him for a while.
		{ 1.9f, A + 0.75f, In(6.97f, 2.70f, 1.62f), In(6.90f, 2.66f, 1.62f), In(3.45f, 0.95f, 1.36f), In(3.45f, 0.95f, 1.38f), 33.f, 30.f, 1.f, 0.35f, 0.f, 4.f },
		{ A + 0.75f, B + 1.2f, In(6.98f, 2.02f, 1.69f), In(6.98f, 2.08f, 1.69f), In(6.62f, 2.87f, 1.73f), In(6.62f, 2.87f, 1.73f), 37.f, 34.f, 1.f, 0.3f, 0.f, 2.8f },
		{ B + 1.2f, C - 0.1f, In(6.96f, 1.96f, 1.56f), In(6.96f, 2.00f, 1.56f), FVector(9.f, 0.f, -15.f), FVector(9.f, 0.f, -14.f), 40.f, 39.f, 1.f, 0.3f, 0.f, 2.8f, OnHim() },
		{ C - 0.1f, C + 2.0f, In(4.75f, 1.75f, 1.52f), In(4.65f, 1.72f, 1.52f), In(3.38f, 0.92f, 1.47f), In(3.38f, 0.92f, 1.47f), 34.f, 32.f, 1.f, 0.35f, 0.f, 2.8f },
	};
	// He turns to the room and comes in. In the game this shot becomes the player's own view.
	if (bFilm) Shots.Add({ C + 2.0f, End, In(4.45f, 2.05f, 1.46f), In(4.10f, 1.95f, 1.44f), In(6.45f, 2.88f, 1.42f), In(5.75f, 2.55f, 1.42f), 42.f, 44.f, 1.f, 0.4f });
	else Shots.Add({ C + 2.0f, End, In(6.75f, 3.70f, 1.66f), In(6.30f, 3.90f, 1.66f), In(5.6f, 2.5f, 1.35f), In(4.9f, 2.1f, 1.25f), 56.f, 66.f, 2.f, 0.4f });
}

void AGTScene::StartTable()
{
	Place(EGTPlace::Home);
	Black = FMath::Min(Black, 0.6f);
	BlackWant = 0.f;
	BlackRate = 1.5f;
	AGTCharacter* Him = Player();
	// Straight here, or skipped before he had turned and walked in.
	if (Him && (FVector::Dist(Him->GetActorLocation(), In(5.62f, 2.50f, 0.94f)) > 90.f)) Put(In(5.62f, 2.50f, 0.f), 160.f, false);
	if (Him) { Him->Direct(false); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Calm; }
	AGTPerson* Maria = Person(EGTWho::Mara);
	if (Maria) Maria->Act(TEXT("CookLoop"));
	if (AGTPerson* Lily = Person(EGTWho::Lily)) Lily->Act(TEXT("TableDraw"));
	Plates = Glasses = 0;
	bGlassesAsked = bAired = false;
	AiredUntil = -1.f;
	Count();
	if (!bFilm) return;

	// For the film: a plate from the shelf, the glasses, and the broadcast over it.
	auto Find = [this](const TCHAR* Label, const FVector& Near) { AGTProp* Best = nullptr; for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == Label && !It->IsHidden() && !OnTable(It->Mesh->Bounds.Origin) && (!Best || FVector::Dist(It->Mesh->Bounds.Origin, Near) < FVector::Dist(Best->Mesh->Bounds.Origin, Near))) Best = *It; return Best; };
	auto Look = [this, Him](const FVector& At) { if (Him) if (AController* C = Him->GetController()) C->SetControlRotation((At - Him->GetPawnViewLocation()).Rotation()); };
	bTurnView = true;
	Put(In(2.02f, 0.98f, 0.f), 90.f, false);
	Cue(0.25f, [this, Him, Find, Look] { if (AGTProp* Plate = Find(TEXT("PLATE"), In(1.98f, 0.12f, 1.6f))) { Look(Plate->Mesh->Bounds.Origin); if (Him) Him->TakeNow(Plate); } });
	Cue(1.35f, [this] { Walk = { In(1.35f, 1.35f, 0), In(1.38f, 2.22f, 0) }; });
	Line(1.6f, TEXT("D04"));
	Cue(2.95f, [this] { Walk.Empty(); Gaze = In(2.02f, 2.36f, 0.76f); });
	Cue(3.85f, [this, Him] { if (Him) Him->PutNow(In(2.02f, 2.36f, 0.77f)); });
	Cue(5.4f, [this] { Count(); });
	// The lamp hangs low. A little of what it throws back off the table, or his face is black above it.
	Cue(0.05f, [this] { Fill(In(2.95f, 1.15f, 1.85f), In(2.02f, 1.0f, 1.6f), 1.7f, 3000.f); });
	Cue(1.55f, [this] { Fill(In(2.55f, 1.75f, 1.40f), In(1.38f, 2.15f, 1.55f), 1.5f, 2700.f); });
	Cue(9.9f, [this] { Fill(In(1.75f, 0.55f, 1.75f), In(2.5f, 1.0f, 1.65f), 0.8f, 3400.f); });
	Cue(11.2f, [this] { Fill(In(2.55f, 1.75f, 1.40f), In(1.6f, 1.50f, 1.6f), 3.2f, 2700.f); });
	// The broadcast on his face.
	Cue(18.65f, [this] { Fill(In(2.45f, 1.30f, 1.52f), In(1.62f, 1.56f, 1.66f), 2.6f, 5600.f); });
	Cue(16.7f, [this] { Gaze = In(5.05f, 0.f, 1.36f); });
	// The glasses, with a cut in between.
	Cue(9.9f, [this] { Gaze.Reset(); Put(In(2.50f, 0.98f, 0.f), 90.f, false); });
	Cue(10.f, [this, Him, Find, Look] { if (AGTProp* Glass = Find(TEXT("GLASS"), In(2.5f, 0.12f, 1.6f))) { Look(Glass->Mesh->Bounds.Origin); if (Him) Him->TakeNow(Glass); } });
	// The cut takes him round the chairs to the free corner: on foot he would walk into the camera.
	Cue(11.2f, [this] { Put(In(1.62f, 1.02f, 0.f), -90.f, false); Walk = { In(1.60f, 1.58f, 0) }; });
	Cue(12.2f, [this] { Walk.Empty(); Gaze = In(2.02f, 2.08f, 0.76f); });
	Cue(12.95f, [this, Him] { if (Him) Him->PutNow(In(2.02f, 2.08f, 0.77f)); });
	Shots = {
		{ 0.f, 1.55f, In(3.35f, 1.78f, 1.52f), In(3.26f, 1.80f, 1.52f), FVector(2.f, 16.f, -15.f), FVector(0.f, 10.f, -17.f), 50.f, 48.f, 1.f, 0.35f, 0.f, 0.f, OnHim() },
		// The table and the two of them, from the kitchen side: the lamp hangs clear of his face there.
		{ 1.55f, 5.2f, In(3.02f, 1.38f, 1.42f), In(2.98f, 1.44f, 1.41f), In(1.93f, 2.50f, 1.34f), In(1.91f, 2.53f, 1.32f), 72.f, 69.f, 1.f, 0.3f },
		{ 5.2f, 7.6f, In(4.05f, 2.75f, 1.42f), In(4.18f, 2.55f, 1.40f), In(5.05f, 0.f, 1.36f), In(5.05f, 0.f, 1.36f), 50.f, 45.f, 1.f, 0.3f },
		// She stops stirring to watch it.
		{ 7.6f, 9.9f, In(2.35f, 1.25f, 1.50f), In(2.40f, 1.24f, 1.50f), In(3.40f, 0.90f, 1.47f), In(3.40f, 0.90f, 1.47f), 36.f, 35.f, 1.f, 0.35f, 0.f, 2.8f },
		// "Some older models are no longer supported." That is him.
		{ 9.9f, 11.2f, In(1.36f, 1.22f, 1.66f), In(1.40f, 1.20f, 1.66f), FVector(0.f, 13.f, -5.f), FVector(0.f, 9.f, -7.f), 47.f, 44.f, 1.f, 0.35f, 0.f, 4.f, OnHim() },
		{ 11.2f, 14.4f, In(3.05f, 1.40f, 1.42f), In(3.00f, 1.46f, 1.41f), FVector(18.f, -16.f, -33.f), FVector(16.f, -15.f, -33.f), 76.f, 73.f, 1.f, 0.35f, 0.f, 0.f, OnHim() },
		{ 14.4f, 16.6f, In(3.10f, 2.05f, 1.06f), In(3.05f, 2.10f, 1.05f), In(2.47f, 2.98f, 1.10f), In(2.47f, 2.98f, 1.10f), 38.f, 36.f, 1.f, 0.3f, 0.f, 2.8f },
		{ 16.6f, 18.7f, In(5.35f, 3.35f, 1.50f), In(5.75f, 3.15f, 1.52f), In(8.2f, 2.4f, 1.75f), In(12.f, 2.1f, 2.0f), 44.f, 40.f, 1.f, 0.25f },
		// The last of it is for him.
		{ 18.7f, 99.f, In(2.62f, 1.44f, 1.60f), In(2.56f, 1.44f, 1.60f), FVector(0.f, 0.f, 0.f), FVector(0.f, 0.f, 0.f), 37.f, 35.f, 1.f, 0.3f, 0.4f, 2.8f, OnHim() },
	};
}

void AGTScene::Count()
{
	if (Beat != EGTBeat::Table) return;
	int32 P = 0, G = 0, MoreP = 0, MoreG = 0;
	const AGTCharacter* Him = Player();
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
	{
		// What is asked for and not there yet is easy to take, also from the back of a full shelf.
		const bool bPlate = It->Label == TEXT("PLATE"), bGlass = It->Label == TEXT("GLASS");
		if (bPlate || bGlass) It->bWanted = !OnTable(It->Mesh->Bounds.Origin) && (bPlate ? Plates < 3 : bGlassesAsked && Glasses < 2);
		if (!It->IsHidden() && !It->IsBroken() && !OnTable(It->Mesh->Bounds.Origin)) { MoreP += bPlate; MoreG += bGlass; }
		if (It->IsHidden() || It->IsBroken() || (Him && Him->GetHeld() == *It) || !OnTable(It->Mesh->Bounds.Origin)) continue;
		if (It->Label == TEXT("PLATE") || It->Label == TEXT("BOWL")) ++P;
		if (It->Label == TEXT("GLASS")) ++G;
	}
	// With too many of them broken, what is left has to do.
	NeedPlates = FMath::Min(3, P + MoreP); NeedGlasses = FMath::Min(2, G + MoreG);
	if (P == Plates && G == Glasses && P + G > 0) return;
	Plates = P; Glasses = G;
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if ((It->Label == TEXT("PLATE") && P > 2) || (It->Label == TEXT("GLASS") && G > 1)) It->bWanted = false;
	const FString Words = bGlassesAsked || G > 0 ? FString::Printf(TEXT("SET THE TABLE    PLATES %d/%d    GLASSES %d/%d"), FMath::Min(P, NeedPlates), NeedPlates, FMath::Min(G, NeedGlasses), NeedGlasses) : FString::Printf(TEXT("SET THE TABLE    PLATES %d/%d"), FMath::Min(P, NeedPlates), NeedPlates);
	Objective(*Words);
}

void AGTScene::TickTable()
{
	const bool bLate = Time > 14.f;
	if (!bGlassesAsked && !bFilm && !Speaking && (Plates > 1 || bLate) && Time > 2.f) { bGlassesAsked = true; Say(TEXT("D04")); Plates = -1; Count(); }
	if (!bAired && !Speaking && (bFilm ? Time > 5.f : bGlassesAsked && (Plates + Glasses > 2 || Time > 32.f)))
	{
		// It takes over whatever was on.
		bAired = true;
		AiredUntil = Time + 1.2f;
		const FGTLine* One = FGTLine::Find(TEXT("D05"));
		if (UGTBroadcast* Air = UGTBroadcast::Get(this); Air && One)
		{
			AGTDevice::Set(this, TEXT("Screen"), true);
			FGTVoice Words;
			Words.Add(One->Curve, One->Seconds);
			Words.Delay = 0.5f;
			Air->Speak(2, Words);
			AiredUntil = Line(Time + 0.5f, TEXT("D05"));
		}
	}
	if (AiredUntil > 0.f && Time > AiredUntil + 1.f && (bFilm || (Plates >= NeedPlates && Glasses >= NeedGlasses && !(Player() && Player()->GetHeld())))) { AiredUntil = -1.f; Go(EGTBeat::Dinner); }
}

void AGTScene::SetDown(AGTProp* Prop) { Plates = -1; Count(); }

bool AGTScene::OnTable(const FVector& At) const { const FVector Off = At - TableAt; return FMath::Abs(Off.X) < TableX && FMath::Abs(Off.Y) < TableY && Off.Z > -3.f && Off.Z < 40.f; }

void AGTScene::Chair(const FVector& At, float Yaw)
{
	const FVector Floor(At.X, At.Y, 0.1f);
	AGTProp* Best = nullptr;
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
		if (It->Label == TEXT("CHAIR") && !It->ActorHasTag(TEXT("Seated")) && (!Best || FVector::DistSquared(It->Mesh->GetComponentLocation(), Floor) < FVector::DistSquared(Best->Mesh->GetComponentLocation(), Floor))) Best = *It;
	if (!Best) return;
	// It stays put from here on.
	Best->Tags.Add(TEXT("Seated"));
	Best->Mesh->SetSimulatePhysics(false);
	Best->Mesh->SetWorldLocationAndRotation(Floor, FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
}

// ---------------------------------------------------------------- dinner

void AGTScene::ClearTable()
{
	// What stood there is put away. Dinner has its own things, where the hands will look for them.
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
		if (OnTable(It->Mesh->Bounds.Origin)) { It->SetActorHiddenInGame(true); It->SetActorEnableCollision(false); It->Mesh->SetSimulatePhysics(false); TArray<AActor*> On; It->GetAttachedActors(On); for (AActor* One : On) One->SetActorHiddenInGame(true); }
}

void AGTScene::SeatEveryone()
{
	AGTPerson* Maria = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	Place(EGTPlace::Home);
	if (Him) Him->DropHeld(false);
	ClearTable();
	// He may have carried one off.
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) It->Tags.Remove(TEXT("Seated"));
	Chair(LilySeat, 90.f);
	Chair(HisSeat, 0.f);
	Chair(MaraSeat, 180.f);
	bHeld = true;
	if (Him)
	{
		Him->Direct(true);
		// Half under the table: nothing may push him out of there.
		Him->SetActorEnableCollision(false);
		Him->GetCharacterMovement()->DisableMovement();
		Him->SetActorLocationAndRotation(HisSeat + FVector(HisSeatBack, 0, 0), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
		Him->Perform(TEXT("DinnerListen"), true, 0.f);
		if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Calm;
	}
	if (Maria) { Maria->SetActorLocationAndRotation(MaraSeat, FRotator(0, 180.f, 0), false, nullptr, ETeleportType::TeleportPhysics); Maria->Act(TEXT("DinnerListen"), true, 0.f); if (UGTFaceInstance* M = Maria->Mien()) M->Mood = EGTMood::Warm; }
	if (Lily) { Lily->SetActorLocationAndRotation(LilySeat, FRotator(0, 90.f, 0), false, nullptr, ETeleportType::TeleportPhysics); Lily->Act(TEXT("DinnerListen"), true, 0.f); if (UGTFaceInstance* M = Lily->Mien()) M->Mood = EGTMood::Warm; }
	LetDown();
	// On the wood itself. Measured from somebody's feet it was 2 cm off: his capsule does not touch the floor.
	auto OnTop = [](const FVector& At) { return FVector(At.X, At.Y, TableAt.Z + 0.02f); };
	bEaten = false;
	for (const ACharacter* Who : { static_cast<const ACharacter*>(Him), static_cast<const ACharacter*>(Maria), static_cast<const ACharacter*>(Lily) })
	{
		if (!Who) continue;
		UE_LOG(LogTemp, Display, TEXT("SEATED %s feet at %.2f"), *Who->GetName(), From(Who, 0.f, 0.f, 0.f).Z);
		const float Back = Who == Him ? -HisSeatBack : 0.f;
		const FVector At = OnTop(From(Who, -4.f, Back + 43.f, 0.f));
		Thing(TEXT("SM_Bowl"), At, 40.f * Set.Num());
		Bowls.Add(Thing(TEXT("SM_BowlFull"), At, 70.f * Set.Num()));
		Spoons.Add(Thing(TEXT("SM_Spoon"), At));
		// The takes are checked against these places (Art/Animation/dinner.py, GLASS): no hand comes within 5 cm.
		if (Who != Him) Thing(TEXT("SM_Tumbler"), OnTop(Who == Lily ? From(Who, 27.f, 59.f, 0.f) : From(Who, 15.f, 62.f, 0.f)));
	}
	if (Him)
	{
		Bottle = Thing(TEXT("SM_Bottle"), OnTop(From(Him, -3.f, -HisSeatBack + 64.f, 0.f)), 200.f);
		// Clear of his right hand while they talk. AfterMeal puts it where he reaches for it at nine.
		Knife = Thing(TEXT("SM_Knife"), OnTop(From(Him, -30.f, -HisSeatBack + 70.f, 0.f)), 8.f);
	}
	// He sits with his back to the dark half of the room: the light the table throws back at him.
	Fill(In(2.28f, 2.02f, 1.02f), In(1.72f, 2.35f, 1.30f), 1.6f, 3000.f);
	// A lamp this close is too much for white wool.
	for (TActorIterator<AGTDevice> It(GetWorld()); It; ++It) if (It->DeviceName == TEXT("Pendant")) { It->Dim = 0.36f; if (AGTPendant* Lamp = Cast<AGTPendant>(*It)) Lamp->Turned = 180.f; }
	const FVector Middle = In(2.62f, 2.20f, 0.751f);
	Thing(TEXT("SM_Board"), Middle, 14.f);
	Thing(TEXT("SM_BreadLoaf"), Middle + FVector(0, 0, 2.05f), 20.f);
	Thing(TEXT("SM_SaltJar"), In(2.86f, 2.55f, 0.751f), 30.f);
}

void AGTScene::LetDown()
{
	if (Lowered.Num()) return;
	// The height of the body the takes were made with: UP in Art/Animation/dinner.py.
	const TPair<ACharacter*, double> Everyone[] = { { Player(), 2.0 }, { Person(EGTWho::Mara), 0.0 }, { Person(EGTWho::Lily), 0.0 } };
	for (const TPair<ACharacter*, double>& One : Everyone)
	{
		USkeletalMeshComponent* Body = One.Key ? One.Key->GetMesh() : nullptr;
		if (!Body) continue;
		Lowered.Add({ Body, Body->GetRelativeLocation().Z });
		const double Down = One.Value - Body->GetComponentLocation().Z;
		Body->AddWorldOffset(FVector(0, 0, Down));
		UE_LOG(LogTemp, Display, TEXT("SEATED %s let down by %.2f"), *One.Key->GetName(), Down);
	}
}

void AGTScene::AfterMeal()
{
	bEaten = true;
	UStaticMesh* Low = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Home/Meshes/SM_BowlLow.SM_BowlLow"));
	for (AActor* Bowl : Bowls) if (AStaticMeshActor* S = Cast<AStaticMeshActor>(Bowl)) S->GetStaticMeshComponent()->SetStaticMesh(Low);
	// Out of the picture in which he takes the knife.
	if (const AGTCharacter* Him = Player(); Him && Bottle) Bottle->SetActorLocation(FVector(FVector2D(From(Him, 30.f, -HisSeatBack + 62.f, 0.f)), Bottle->GetActorLocation().Z));
	// KnifeTake reaches for it here.
	if (const AGTCharacter* Him = Player(); Him && Knife) Knife->SetActorLocation(FVector(FVector2D(From(Him, -20.f, -HisSeatBack + 43.f, 0.f)), Knife->GetActorLocation().Z));
}

void AGTScene::StartDinner()
{
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == TEXT("PLATE") || It->Label == TEXT("GLASS")) It->bWanted = false;
	BlackWant = 1.f;
	BlackRate = 1.6f;
	if (Person(EGTWho::Mara)) Cue(0.1f, [this] { if (UGTBroadcast* Air = UGTBroadcast::Get(this)) Air->SetClock(600.f); });
	Cue(0.9f, [this] { Wash(0, FLinearColor::Black, 0.1f); SeatEveryone(); BlackWant = 0.f; if (AGTCharacter* Him = Player()) { Him->bMayLook = !bFilm; } });
	// The film stays on his face until it is dark.
	if (bFilm) Shots.Add({ 0.f, 0.9f, In(2.56f, 1.44f, 1.60f), In(2.56f, 1.44f, 1.60f), FVector::ZeroVector, FVector::ZeroVector, 35.f, 35.f, 1.f, 0.3f, 0.f, 2.8f, OnHim() });
	// One take per person for each stretch of the talk (Art/Animation/dinner.py): nothing else may start on them.
	struct FStretch { const TCHAR* Clip; float From, To; };
	TArray<FStretch> Long;
	if (CVarLongTakes.GetValueOnGameThread() != 0)
		for (const FStretch& One : { FStretch{ TEXT("DinnerOpen"), 0.92f, 29.1f }, FStretch{ TEXT("DinnerLong"), 29.1f, 41.4f }, FStretch{ TEXT("DinnerAsk"), 41.4f, 65.f }, FStretch{ TEXT("DinnerAfter"), 65.4f, 72.f } })
			if (LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Characters/Lily/Anims/Acts/%s.%s"), One.Clip, One.Clip), nullptr, LOAD_Quiet | LOAD_NoWarn)) Long.Add(One);
	auto InLong = [&Long](float A, float B) { return Long.ContainsByPredicate([=](const FStretch& S) { return A < S.To && B > S.From; }); };
	struct FTime { float A, B; TCHAR Who; };
	TArray<FTime> Said;
	float T = 3.0f, Paper = 0.f;
	TCHAR Last = 'w';
	float ShotAt = 0.9f;
	int32 Turn = 0;
	auto Show = [this, &Last, &ShotAt, &Turn](float At, TCHAR Next)
	{
		if (Next == Last && At - ShotAt < 7.f) return;
		const float k = (Turn % 3) * 0.06f, g = (Turn % 2) ? 1.f : -1.f;
		FShot S = Last == 'm' ? FShot{ ShotAt, At, /* clear of Lily's hands, which are right beside it */ In(2.14f + k, 2.45f, 1.27f), In(2.22f + k, 2.44f, 1.26f), In(3.42f, 2.34f, 1.19f), In(3.42f, 2.34f, 1.19f), 36.f, 34.f }
			: Last == 'l' ? FShot{ ShotAt, At, In(2.86f - k, 1.92f, 1.25f), In(2.80f - k, 1.98f, 1.24f), In(2.47f, 2.94f, 1.21f), In(2.47f, 2.94f, 1.21f), 39.f, 37.f }
			: Last == 'e' ? FShot{ ShotAt, At, /* wide enough for his elbows and hands: a man seen only from the collar up seems not to move at all */ In(3.10f, 2.67f, 1.33f), In(3.05f, 2.66f, 1.32f), In(1.72f, 2.36f, 1.11f), In(1.72f, 2.36f, 1.12f), 57.f, 55.f }
			: Last == 'b' ? FShot{ ShotAt, At, In(1.30f, 2.12f, 1.46f), In(1.34f, 2.14f, 1.44f), In(2.04f, 2.38f, 0.90f), In(2.04f, 2.38f, 0.90f), 40.f, 36.f }
			: /* from this side the cord of the lamp hangs beside Lily, not across her face, and all three heads are in the picture */ FShot{ ShotAt, At, In(2.88f + 0.05f * g, 0.50f, 1.52f), In(2.81f + 0.05f * g, 0.60f, 1.48f), In(2.60f, 2.45f, 1.13f), In(2.60f, 2.45f, 1.12f), 58.f, 56.f };
		// After the meal she leans back, away from the lamp and the camera.
		const bool bLeansBack = Last == 'm' && ShotAt > 64.5f;
		if (bLeansBack) { S.EyeA += In(0.30f, -0.02f, -0.05f); S.EyeB += In(0.30f, -0.02f, -0.05f); S.LookA = S.LookB = In(3.64f, 2.35f, 1.10f); }
		S.Blur = Last == 'w' ? 0.f : 2.8f;
		S.Hand = 0.3f;
		// The lamp hangs right over the two of them: at the room's exposure the red in their skin runs out and it looks like wax.
		S.Stops = Last == 'l' ? -0.7f : bLeansBack ? 0.f : Last == 'm' ? -0.5f : Last == 'w' ? -0.35f : 0.f;
		// What the table throws back goes to the face that is seen, and puts a light in the eyes.
		if (Last != 'b') S.OnCut = [this, Last]
		{
			if (Last == 'm') Fill(In(2.72f, 2.66f, 1.05f), In(3.42f, 2.34f, 1.22f), 1.5f, 3300.f);
			else if (Last == 'l') Fill(In(2.78f, 2.28f, 1.05f), In(2.47f, 2.94f, 1.24f), 1.4f, 3300.f);
			else Fill(In(2.28f, 2.02f, 1.02f), In(1.72f, 2.35f, 1.30f), 1.6f, 3000.f);
		};
		Shots.Add(S);
		Last = Next;
		ShotAt = At;
		++Turn;
	};
	struct FGlance { const TCHAR* Line; float At, Lasts; FVector Where; };
	for (const FTalk& One : Talk)
	{
		const FGTLine* L = FGTLine::Find(One.Id);
		if (!L) continue;
		T += One.Gap;
		const FString Id = One.Id;
		const TCHAR By = !FCString::Strcmp(L->Who, TEXT("maria")) ? 'm' : !FCString::Strcmp(L->Who, TEXT("lily")) ? 'l' : 'e', To = One.To;
		// She gives him the drawing before he asks.
		if (Id == TEXT("D18"))
		{
			// Lily reaches down for it in her own picture. Then over his shoulder: she holds it out, he takes it, and "Is that me?" is said over the drawing.
			Paper = T - 3.4f + 0.25f;
			Show(Paper + 1.75f, 'x');
			const float End = T + L->Seconds + 0.28f;
			Shots.Add({ Paper + 1.75f, End, In(1.36f, 2.02f, 1.50f), In(1.38f, 2.04f, 1.49f), In(2.02f, 2.40f, 0.95f), In(1.98f, 2.36f, 0.92f), 46.f, 37.f, 1.f, 0.3f, 0.f, 4.f });
			Last = 'l';
			ShotAt = End;
		}
		else Show(T - 0.22f, One.See);
		Said.Add({ T, T + L->Seconds, By });
		const bool bLate = InLong(T, T + 0.1f);
		// Before the cut to them, or every picture starts with a head that swings round.
		Cue(FMath::Max(T - 0.7f, 1.f), [this, By, To, bLate]
		{
			AGTPerson* Maria = Person(EGTWho::Mara); AGTPerson* Lily = Person(EGTWho::Lily); AGTCharacter* Him = Player();
			auto Who = [&](TCHAR C) -> AActor* { return C == 'm' ? static_cast<AActor*>(Maria) : C == 'l' ? static_cast<AActor*>(Lily) : static_cast<AActor*>(Him); };
			if (Maria && (!bLate || By == 'm')) Maria->LookAt(Who(By == 'm' ? To : By));
			if (Lily && (!bLate || By == 'l')) Lily->LookAt(Who(By == 'l' ? To : By));
			if (Him && (!bLate || By == 'e')) Him->EyesOn = Who(By == 'e' ? To : By);
		});
		// Whoever listens looks up a moment after the first word, and not both at once.
		if (bLate) for (const TCHAR Hears : { 'm', 'l', 'e' }) if (Hears != By) Cue(T + (Hears == 'm' ? 0.18f : Hears == 'l' ? 0.25f : 0.42f), [this, By, Hears]
		{
			AActor* Speaks = By == 'm' ? static_cast<AActor*>(Person(EGTWho::Mara)) : By == 'l' ? static_cast<AActor*>(Person(EGTWho::Lily)) : static_cast<AActor*>(Player());
			if (Hears == 'e') { if (AGTCharacter* Him = Player()) Him->EyesOn = Speaks; }
			else if (AGTPerson* P = Person(Hears == 'm' ? EGTWho::Mara : EGTWho::Lily)) P->LookAt(Speaks);
		});
		// His eyes leave the others now and then: down to his bowl while he says what is hard to say or only listens, to the girl while her mother talks, and up again on his name.
		for (const FGlance& G : { FGlance{ TEXT("D06"), 1.7f, 1.0f, In(2.47f, 3.02f, 1.18f) }, FGlance{ TEXT("D06"), 4.2f, 0.8f, In(2.01f, 2.33f, 0.80f) }, FGlance{ TEXT("D08"), 0.25f, 1.15f, In(2.01f, 2.33f, 0.80f) }, FGlance{ TEXT("D09"), 0.95f, 0.55f, In(2.03f, 2.31f, 0.78f) } })
			if (Id == G.Line) Cue(T + G.At, [this, G] { if (AGTCharacter* Him = Player()) { Him->GlanceSpot = G.Where; Him->GlanceUntil = GetWorld()->GetTimeSeconds() + G.Lasts; } });
		if (L->Seconds > 1.5f && By != 'e' && !InLong(T, T + 0.1f)) Cue(T - 0.1f, [this, By] { if (AGTPerson* P = Person(By == 'm' ? EGTWho::Mara : EGTWho::Lily)) P->Act(TEXT("DinnerTalk"), false, 0.25f); });
		if (By == 'e' && L->Seconds > 1.5f && !InLong(T, T + 0.1f)) HisAct(T - 0.1f, TEXT("DinnerTalk"), 3.6f, TEXT("DinnerListen"));
		T = Line(T, One.Id);
		if (Id == TEXT("D19")) Cue(T + 0.2f, [this] { if (AGTCharacter* Him = Player()) if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Warm; });
		if (Id == TEXT("D19")) { Show(T + 0.15f, 'e'); BookHis = T + 2.2f; Cue(BookHis, [this, bTaken = InLong(BookHis, BookHis + 0.1f)] { if (Page) Page->SetActorHiddenInGame(true); if (bTaken) return; if (AGTCharacter* Him = Player()) Him->Perform(TEXT("DinnerListen"), true, 0.f); }); }
		if (Id == TEXT("D12")) { Show(T + 0.2f, 'w'); }
		// Nobody is seen eating: the food has just been served. Then it goes dark for a moment, and the bowls are empty.
		if (Id == TEXT("D24"))
		{
			// Dark on her smile, and the next picture is the table afterwards.
			Cue(T + 0.3f, [this] { BlackRate = 4.f; BlackWant = 1.f; });
			Show(T + 0.75f, 'w');
			Cue(T + 0.75f, [this]
			{
				AfterMeal();
				if (UGTBroadcast* Air = UGTBroadcast::Get(this)) Air->SetClock(6.6f);
			});
			Cue(T + 1.45f, [this] { BlackRate = 2.5f; BlackWant = 0.f; });
			Sound(T + 1.65f, TEXT("Cutlery_1"), 0.2f);
		}
	}
	// The drawing: from beside her chair into his hands.
	BookFrom = Paper;
	const bool bActedPass = InLong(Paper, Paper + 3.f);
	Cue(Paper, [this, bActedPass] { if (AGTPerson* Lily = Person(EGTWho::Lily)) { Lily->LookAt(Player()); if (!bActedPass) Lily->Act(TEXT("PassBook"), false, 0.2f); } Page = Thing(TEXT("SM_Sketchbook"), FVector(0, 0, -500.f)); });
	Sound(Paper + 0.7f, TEXT("Paper_1"), 0.4f);
	Cue(Paper + 0.95f, [this] { if (AGTCharacter* Him = Player()) { Him->EyesOn.Reset(); } });
	if (!bActedPass) HisAct(Paper + 0.95f, TEXT("TakeBook"), 2.2f, TEXT("LookBook"));
	Sound(Paper + 2.0f, TEXT("Paper_2"), 0.35f);
	auto ActedHeads = [this](bool bOn)
	{
		for (const ACharacter* Who : { static_cast<const ACharacter*>(Player()), static_cast<const ACharacter*>(Person(EGTWho::Mara)), static_cast<const ACharacter*>(Person(EGTWho::Lily)) })
			if (Who) if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(Who->GetMesh()->GetAnimInstance())) Anim->bActedHead = bOn;
	};
	for (int32 i = 0; i < Long.Num(); ++i)
	{
		const FString Clip = Long[i].Clip;
		// The first starts on the cut, the last behind the black picture.
		float Into = Long[i].From < 1.f || Long[i].From > 65.f ? 0.f : 0.35f;
		// A cut inside the blend showed the old pose on its first frame and the new one right after: Lily's head and hair jumped 5 cm at 29.4 s.
		// The blend ends two frames before such a cut instead.
		for (const FShot& S : Shots) if (S.From > Long[i].From && S.From < Long[i].From + Into + 0.07f) Into = FMath::Max(0.f, S.From - Long[i].From - 0.07f);
		Cue(Long[i].From, [this, ActedHeads, Clip, Into]
		{
			for (const EGTWho Who : { EGTWho::Mara, EGTWho::Lily }) if (AGTPerson* P = Person(Who)) P->Act(Clip, false, Into);
			// Under the layer that turns his head, so that it can.
			if (AGTCharacter* Him = Player()) Him->Perform(Clip, false, Into, 0.25f, true);
			ActedHeads(true);
		});
		if (Long[i].From < 65.f && !(Long.IsValidIndex(i + 1) && Long[i + 1].From < Long[i].To + 0.2f))
			Cue(Long[i].To - 0.1f, [this, ActedHeads] { if (AGTCharacter* Him = Player()) Him->Perform(TEXT("DinnerListen"), true, 0.35f); ActedHeads(false); });
	}
	// Not the whole word.
	const float Stop = T - 0.1f;
	Show(Stop + 1.f, 'x');
	if (!bFilm) Shots.Reset();
	Cue(Stop, [this] { Go(EGTBeat::Nine); });
}

void AGTScene::TickDinner()
{
	AGTCharacter* Him = Player();
	if (bFilm || !Him || Time < 0.9f) return;
	// From his place at the table, a little behind his shoulder. The mouse looks at whoever he likes.
	AController* C = Him->GetController();
	if (!C) return;
	FRotator Turn = C->GetControlRotation();
	Turn.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Turn.Pitch), -38.0, 16.0);
	Turn.Yaw = FMath::Clamp(FRotator::NormalizeAxis(Turn.Yaw), -80.0, 80.0);
	C->SetControlRotation(Turn);
	const FVector Neck = HisSeat * FVector(1, 1, 0) + FVector(0, 0, 124.f);
	Him->SetShot(Neck - FRotator(0, Turn.Yaw, 0).Vector() * 46.f + FRotator(0, Turn.Yaw + 90.f, 0).Vector() * 27.f + FVector(0, 0, 10.f), Turn, 62.f, 1.f);
	ShotFrom = 0.f;
}

// ---------------------------------------------------------------- nine o'clock

void AGTScene::StartNine()
{
	AGTPerson* Maria = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	if (Bowls.IsEmpty()) { SeatEveryone(); AfterMeal(); Black = BlackWant = 0.f; }
	Force = 0.f;
	Asked = 0.f;
	// Everything changes in one frame.
	Voice->Stop();
	Speaking = nullptr;
	if (UGTBroadcast* Air = UGTBroadcast::Get(this)) Air->Incident();
	AGTDevice::Set(this, TEXT("Screen"), true);
	if (Maria) { Maria->LookAt(Him); Maria->Freeze(true); Maria->SetChip(FLinearColor(1.f, 0.16f, 0.08f), 12.f); }
	if (Lily) { Lily->LookAt(Maria); Lily->Act(TEXT("DinnerListen")); if (UGTFaceInstance* M = Lily->Mien()) M->Mood = EGTMood::Tense; }
	// The long takes of the dinner end here.
	for (const ACharacter* Who : { static_cast<const ACharacter*>(Him), static_cast<const ACharacter*>(Maria), static_cast<const ACharacter*>(Lily) })
		if (Who) if (UGTAnimInstance* Anim = Cast<UGTAnimInstance>(Who->GetMesh()->GetAnimInstance())) Anim->bActedHead = false;
	if (Him) Him->Perform(TEXT("DinnerListen"), true, 0.5f);
	if (Him) { Him->bMayLook = false; Him->EyesOn = Maria; if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Tense; }
	Line(1.7f, TEXT("N01"));
	BreachAt = 3.3f;
	Sound(BreachAt, TEXT("Strain_0"), 0.75f);
	const float Takes = BreachAt + 4.55f;
	Cue(BreachAt, [Him] { if (Him) { Him->EyesOn.Reset(); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Afraid; } });
	HisAct(Takes, TEXT("KnifeTake"), 1.3f, TEXT("KnifeFight"), 0.2f);
	Cue(Takes + 0.42f, [this] { if (AGTCharacter* Him = Player(); Him && Knife) Knife->AttachToComponent(Him->GetMesh(), FAttachmentTransformRules::KeepWorldTransform, TEXT("hand_r")); });
	Sound(Takes + 0.3f, TEXT("KnifeGrab_0"), 0.8f);
	Asked = Takes + 1.25f;
	Shots = {
		{ 0.f, 1.45f, In(2.40f, 2.58f, 1.22f), In(2.54f, 2.55f, 1.21f), In(3.64f, 2.35f, 1.09f), In(3.64f, 2.35f, 1.09f), 34.f, 30.f, 1.f, 0.2f, 0.f, 2.8f },
		{ 1.45f, 3.1f, In(2.86f, 1.92f, 1.25f), In(2.78f, 2.02f, 1.24f), In(2.47f, 2.94f, 1.16f), In(2.47f, 2.94f, 1.16f), 35.f, 33.f, 1.f, 0.4f, 0.f, 2.8f },
		{ 3.1f, Takes - 0.1f, In(2.80f, 2.52f, 1.25f), In(2.56f, 2.46f, 1.24f), In(1.70f, 2.35f, 1.28f), In(1.68f, 2.35f, 1.28f), 37.f, 35.f, 1.f, 0.5f, 0.f, 2.8f },
		{ Takes - 0.1f, Takes + 1.1f, In(2.50f, 2.02f, 1.12f), In(2.46f, 2.05f, 1.14f), In(1.98f, 2.24f, 0.82f), In(1.90f, 2.30f, 0.98f), 44.f, 42.f, 1.f, 0.5f },
		{ Takes + 1.1f, 999.f, In(2.72f, 2.12f, 1.28f), In(2.68f, 2.14f, 1.28f), In(1.75f, 2.36f, 1.12f), In(1.75f, 2.36f, 1.14f), 46.f, 43.f, 1.f, 0.6f, 0.f, 4.f },
	};
}

void AGTScene::TickNine(float DeltaTime)
{
	const AGTCharacter* Him = Player();
	if (DroppedAt >= 0.f)
	{
		// The knife: off the edge of the table and on to the floor.
		if (Knife && KnifeSpeed.SizeSquared() > 1.f)
		{
			KnifeSpeed.Z -= 980.f * DeltaTime;
			FVector At = Knife->GetActorLocation() + KnifeSpeed * DeltaTime;
			const bool bOver = OnTable(FVector(At.X, At.Y, TableAt.Z + 5.f));
			const float Floor = bOver ? TableAt.Z + 1.f : 1.2f;
			if (At.Z < Floor) { At.Z = Floor; KnifeSpeed = bOver ? FVector(KnifeSpeed.X * 0.6f, KnifeSpeed.Y * 0.8f, -KnifeSpeed.Z * 0.22f) : FVector::ZeroVector; }
			Knife->SetActorLocationAndRotation(At, FMath::RInterpTo(Knife->GetActorRotation(), FRotator(0, 35.f, 0), DeltaTime, 9.f));
		}
		return;
	}
	if (!Him || Time < Asked || Asked <= 0.f) return;
	const bool bHolds = bFilm ? Time > Asked + 0.8f : Him->IsPressing();
	Force = FMath::Clamp(Force + DeltaTime * (bHolds ? 0.42f : -0.22f), 0.f, 1.f);
	if (bHolds) Shake(0.18f + 0.12f * Force);
	if (Force >= 1.f) LetGo();
}

void AGTScene::LetGo()
{
	AGTPerson* Maria = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	const float X = DroppedAt = Time;
	HisAct(X, TEXT("KnifeDrop"), 1.6f, TEXT("DinnerListen"), 0.12f);
	Cue(X + 0.34f, [this] { if (!Knife) return; Knife->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); KnifeSpeed = FVector(60.f, 45.f, -20.f); });
	Cue(X + 1.4f, [this] { if (AGTCharacter* Him = Player()) { Him->EyesOn = Person(EGTWho::Mara); } });
	Sound(X + 0.55f, TEXT("KnifeFall_0"), 0.9f);
	const float A = Line(X + 1.1f, TEXT("N02"));
	Cue(A + 0.3f, [Maria] { if (Maria) { Maria->Freeze(false); if (UGTFaceInstance* M = Maria->Mien()) M->Mood = EGTMood::Blank; Maria->LookAt(nullptr); Maria->StopDoing(); Maria->Act(TEXT("TableFreeze"), false, 0.4f); Maria->WrongTurn = 0.55f; } });
	const float B = Line(A + 1.1f, TEXT("N03"));
	const float C = Line(B + 0.7f, TEXT("N04"));
	// She looks at him.
	Cue(C + 0.3f, [Maria, Him] { if (Maria) { Maria->WrongTurn = 0.f; Maria->LookAt(Him); } });
	const float D = Line(C + 1.6f, TEXT("N05"));
	const float Up = D + 0.7f;
	Cue(Up, [Maria] { if (Maria) Maria->Act(TEXT("Rise"), false, 0.3f); });
	const float Out = Up + 1.75f;
	Cue(Out, [this] { for (const TCHAR* One : { TEXT("Pendant"), TEXT("KitchenStrip"), TEXT("SmallLamp"), TEXT("Screen"), TEXT("Hob3") }) AGTDevice::Set(this, One, false); Bounce->SetVisibility(false); });
	Sound(Out, TEXT("BulbPop_0"), 0.9f);
	const float E = Line(Out + 0.35f, TEXT("N06"));
	Cue(E - 0.15f, [this] { Black = BlackWant = 1.f; });
	for (int32 i = 0; i < 3; ++i) Sound(E + 0.9f + i * 0.95f, i == 0 ? TEXT("Fist_0") : i == 1 ? TEXT("Fist_1") : TEXT("Fist_3"), 1.f);
	Cue(E + 0.9f + 2 * 0.95f + 0.7f, [this] { Go(EGTBeat::Wake); });
	for (FShot& S : Shots) S.To = FMath::Min(S.To, X);
	Shots.Append({
		{ X, X + 1.0f, In(2.44f, 2.04f, 1.12f), In(2.44f, 2.04f, 1.10f), In(1.92f, 2.44f, 0.98f), In(1.98f, 2.48f, 0.82f), 42.f, 42.f, 1.f, 0.4f },
		{ X + 1.0f, A + 0.35f, In(2.86f, 1.94f, 1.25f), In(2.82f, 1.98f, 1.24f), In(2.47f, 2.94f, 1.16f), In(2.47f, 2.94f, 1.16f), 36.f, 34.f, 1.f, 0.5f, 0.f, 2.8f },
		{ A + 0.35f, B + 0.35f, In(2.10f, 2.62f, 1.28f), In(2.30f, 2.56f, 1.26f), In(3.40f, 2.34f, 1.17f), In(3.40f, 2.34f, 1.17f), 36.f, 32.f, 1.f, 0.2f, 0.f, 2.8f },
		{ B + 0.35f, C + 0.15f, In(2.90f, 2.56f, 1.25f), In(2.84f, 2.54f, 1.25f), In(1.70f, 2.35f, 1.28f), In(1.70f, 2.35f, 1.28f), 37.f, 35.f, 1.f, 0.4f, 0.f, 2.8f },
		{ C + 0.15f, Up - 0.1f, In(2.36f, 2.46f, 1.24f), In(2.62f, 2.42f, 1.22f), In(3.42f, 2.34f, 1.18f), In(3.42f, 2.34f, 1.18f), 32.f, 28.f, 1.f, 0.2f, 0.f, 2.8f },
		{ Up - 0.1f, 999.f, In(1.52f, 1.96f, 0.98f), In(1.62f, 1.98f, 0.95f), In(3.35f, 2.36f, 1.14f), In(3.35f, 2.34f, 1.42f), 46.f, 42.f, 1.f, 0.3f },
	});
}

// ---------------------------------------------------------------- what is in their hands

void AGTScene::WearNecklace()
{
	const AGTCharacter* Him = Player();
	if (Him) for (const TCHAR* What : { TEXT("SM_LocketChain"), TEXT("SM_Locket"), TEXT("SM_LocketLid") }) Worn.Add(Thing(What, Him->GetActorLocation(), 0.f, TEXT("War")));
}

TFunction<void(FVector&, FVector&)> AGTScene::OnHim(FName Bone) const
{
	// The look points of such a shot count from the bone. The camera is a moment behind him, as with someone holding it.
	TSharedRef<TPair<float, FVector>> Was = MakeShared<TPair<float, FVector>>(-1.f, FVector::ZeroVector);
	return [this, Bone, Was](FVector& Eye, FVector& To)
	{
		const AGTCharacter* Him = Player();
		if (!Him) return;
		const FVector Now = Him->GetMesh()->GetBoneLocation(Bone);
		Was->Value = Was->Key < 0.f || Time < Was->Key ? Now : FMath::VInterpTo(Was->Value, Now, Time - Was->Key, 3.5f);
		Was->Key = Time;
		To += Was->Value;
	};
}

void AGTScene::LogPoses()
{
	if (!CVarPoseLog.GetValueOnGameThread()) return;
	static const TCHAR* const Names[] = { TEXT("pelvis"), TEXT("spine_03"), TEXT("spine_05"), TEXT("clavicle_l"), TEXT("clavicle_r"), TEXT("upperarm_l"), TEXT("upperarm_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("hand_l"), TEXT("hand_r"), TEXT("head"),
		TEXT("thumb_03_l"), TEXT("index_03_l"), TEXT("middle_03_l"), TEXT("ring_03_l"), TEXT("pinky_03_l"), TEXT("middle_01_l"), TEXT("thumb_03_r"), TEXT("index_03_r"), TEXT("middle_03_r"), TEXT("ring_03_r"), TEXT("pinky_03_r"), TEXT("middle_01_r") };
	auto Put = [this](const FString& Row) { const FTCHARToUTF8 Text(*(Row + TEXT("\n"))); PoseFile->Serialize(const_cast<ANSICHAR*>(reinterpret_cast<const ANSICHAR*>(Text.Get())), Text.Length()); };
	if (!PoseFile)
	{
		PoseFile.Reset(IFileManager::Get().CreateFileWriter(*(FPaths::ProjectSavedDir() / TEXT("poses.csv"))));
		if (!PoseFile) return;
		FString Head = TEXT("beat,time,shot,who");
		for (const TCHAR* Name : Names) Head += FString::Printf(TEXT(",%s x,y,z,qx,qy,qz,qw"), Name);
		Put(Head);
	}
	auto Row = [&](const TCHAR* Who, const TArray<FTransform>& At)
	{
		FString Out = FString::Printf(TEXT("%d,%.4f,%.3f,%s"), int32(Beat), Time, ShotFrom, Who);
		for (const FTransform& X : At) { const FVector P = X.GetLocation(); const FQuat Q = X.GetRotation(); Out += FString::Printf(TEXT(",%.3f,%.3f,%.3f,%.5f,%.5f,%.5f,%.5f"), P.X, P.Y, P.Z, Q.X, Q.Y, Q.Z, Q.W); }
		Put(Out);
	};
	const ACharacter* Everyone[3] = { Player(), Person(EGTWho::Mara), Person(EGTWho::Lily) };
	static const TCHAR* const Called[3] = { TEXT("Elias"), TEXT("Mara"), TEXT("Lily") };
	for (int32 i = 0; i < 3; ++i) if (Everyone[i])
	{
		TArray<FTransform> At;
		for (const TCHAR* Name : Names) At.Add(Everyone[i]->GetMesh()->GetSocketTransform(Name));
		Row(Called[i], At);
	}
	if (Page && !Page->IsHidden()) Row(TEXT("Page"), { Page->GetActorTransform() });
	PoseFile->Flush();
}

void AGTScene::Fill(const FVector& From, const FVector& To, float Candela, float Kelvin)
{
	Bounce->SetWorldLocationAndRotation(From, (To - From).Rotation());
	Bounce->SetIntensity(Candela);
	Bounce->SetTemperature(Kelvin);
	Bounce->SetVisibility(Candela > 0.f);
}

void AGTScene::StepTo(const FVector& What, float Ahead, TOptional<float> Facing)
{
	const AGTCharacter* Him = Player();
	if (!Him) return;
	StepFrom = Him->GetActorLocation();
	StepYawFrom = Him->GetActorRotation().Yaw;
	const FVector Way = Facing ? FRotator(0, *Facing, 0).Vector() : (What - StepFrom).GetSafeNormal2D();
	StepEnd = FVector(What.X, What.Y, StepFrom.Z) - Way * Ahead;
	StepYaw = Way.Rotation().Yaw - Stance;
	StepAt = Time;
}

void AGTScene::TickStep()
{
	AGTCharacter* Him = Player();
	if (StepAt < 0.f || !Him) return;
	const float A = FMath::SmoothStep(0.f, 0.4f, Time - StepAt);
	Him->SetActorLocationAndRotation(FMath::Lerp(StepFrom, StepEnd, A), FRotator(0, StepYawFrom + FMath::FindDeltaAngleDegrees(StepYawFrom, StepYaw) * A, 0));
	if (A >= 1.f) StepAt = -1.f;
}

void AGTScene::Packs()
{
	StowAt = -1.f;
	AGTProp* In = Stowing;
	Stowing = nullptr;
	if (!In) return;
	if (AGTCharacter* Him = Player(); Him && Him->GetHeld() == In) Him->DropHeld(false);
	In->SetActorEnableCollision(false);
	In->Mesh->SetSimulatePhysics(false);
	In->SetActorHiddenInGame(true);
}

void AGTScene::TickHands()
{
	AGTCharacter* Him = Player();
	const ACharacter* Who[3] = { Him, Person(EGTWho::Mara), Person(EGTWho::Lily) };
	for (int32 i = 0; i < Spoons.Num() && i < 3; ++i)
	{
		const ACharacter* P = Who[i];
		if (!P || !Spoons[i]) continue;
		const FVector Ahead3D = P->GetActorForwardVector(), Right3D = P->GetActorRightVector();
		const FVector Bowl = Bowls[i]->GetActorLocation();
		// Before they eat it lies across, behind the bowl, where no hand goes. Afterwards it stands in the empty bowl.
		if (!bEaten) Spoons[i]->SetActorLocationAndRotation(Bowl + Ahead3D * 12.5f + FVector(0, 0, 0.05f), FRotationMatrix::MakeFromXZ(-Right3D, FVector::UpVector).ToQuat());
		else
		{
			const FVector Out = (Ahead3D * 0.6f + Right3D * 0.8f).GetSafeNormal();
			Spoons[i]->SetActorLocationAndRotation(Bowl + Out * 6.f + FVector(0, 0, 5.4f), FRotationMatrix::MakeFromXZ(-Out - FVector(0, 0, 0.42f), FVector::UpVector).ToQuat());
		}
	}
	if (Page && Him && BookFrom > 0.f && Who[2])
	{
		const float T = Time - BookFrom;
		const FVector Hers = Between(Who[2], TEXT("thumb_03_r"), TEXT("middle_02_r"));
		// In his hands it lies as hold_page() in Art/Animation/dinner.py laid the hands on it: fingers under it and pointing inwards and up, thumbs on top.
		const FVector WristL = JointAt(Him, TEXT("hand_l")), WristR = JointAt(Him, TEXT("hand_r")), Across = (WristR - WristL).GetSafeNormal();
		const FVector Fingers = (JointAt(Him, TEXT("middle_01_l")) - WristL).GetSafeNormal() + (JointAt(Him, TEXT("middle_01_r")) - WristR).GetSafeNormal();
		const FVector Head = (Fingers - Across * (Fingers | Across)).GetSafeNormal();
		FVector Face = Across ^ Head;
		if (Face.Z < 0.f) Face = -Face;
		const FVector His = (WristL + WristR) * 0.5f + Head * 4.f + Face * 2.9f;
		const FVector Ahead = Him->GetActorForwardVector();
		const float K = FMath::SmoothStep(2.35f, 3.35f, T);
		const FQuat Up = FRotationMatrix::MakeFromZY(Face, -Head).ToQuat();
		const FQuat Low = FRotationMatrix::MakeFromZY((Who[2]->GetActorForwardVector() * -0.25f + FVector(0, 0, 0.96f)).GetSafeNormal(), -Ahead).ToQuat();
		Page->SetActorHiddenInGame(T < 1.3f || (BookHis > 0.f && Time >= BookHis));
		Page->SetActorLocationAndRotation(FMath::Lerp(Hers + Who[2]->GetActorForwardVector() * 9.f + FVector(0, 0, 1.5f), His, K), FQuat::Slerp(Low, Up, FMath::SmoothStep(2.3f, 3.3f, T)));
	}
	if (Worn.Num() == 3 && Him)
	{
		// It hangs on his chest until his fingers are round it. The chain goes up to the nape of his neck.
		const FVector Ahead = (JointAt(Him, TEXT("clavicle_l")) - JointAt(Him, TEXT("clavicle_r"))).GetSafeNormal() ^ FVector::UpVector;
		const FVector Front = (Ahead | Him->GetActorForwardVector()) < 0.f ? -Ahead : Ahead;
		const FVector Rest = FMath::Lerp(JointAt(Him, TEXT("spine_04")), JointAt(Him, TEXT("spine_05")), 0.55f) + Front * 13.6f, Pinch = Between(Him, TEXT("thumb_03_r"), TEXT("index_03_r"));
		const FVector Bail = FMath::Lerp(Rest, Pinch, FMath::SmoothStep(8.f, 3.f, float(FVector::Dist(Rest, Pinch))));
		const FVector Nape = JointAt(Him, TEXT("neck_01")) - Front * 5.f + FVector(0, 0, 3.f), Up = Nape - Bail;
		const FQuat Turn = FRotationMatrix::MakeFromYZ(Front, FVector::UpVector).ToQuat();
		Worn[0]->SetActorTransform(FTransform(Turn, Bail, FVector(1.f, FMath::Max(0.3, -(Up | Front) / 12.6), FMath::Max(0.3, Up.Z / 16.1))));
		for (int32 i = 1; i < 3; ++i) Worn[i]->SetActorTransform(FTransform(Turn, Bail - FVector(0, 0, 0.6f)));
	}
	if (Stowing && Him && StowAt >= 0.f)
	{
		// In his hand down into the bag, and out of it without the thing.
		const float T = Time - StowAt;
		if (T >= 1.45f) { Packs(); GTSound::Play(this, TEXT("PackItem"), Him->GetActorLocation(), 0.8f); }
	}
	if (Map && Him && MapAt >= 0.f)
	{
		// Off the wall at 1.15 s with TakeMap, then as wide as his hands are apart, and folded over at 2.2.
		const float T = Time - MapAt;
		if (T > 1.1f)
		{
			const FVector L = JointAt(Him, TEXT("index_02_l")), R = JointAt(Him, TEXT("index_02_r")), Side = (R - L).GetSafeNormal();
			const float Wide = FMath::Max(8.f, float(FVector::Dist(L, R)) + 5.f), Tall = FMath::Lerp(105.f * 0.6f, 15.f, FMath::SmoothStep(1.75f, 2.5f, T)), Tip = FMath::DegreesToRadians(35.f * FMath::SmoothStep(1.3f, 2.2f, T));
			const FQuat Turn = FQuat(Side, Tip) * MapOnWall.GetRotation();
			Map->SetActorTransform(FTransform(Turn, (L + R) * 0.5f - Turn.GetUpVector() * (Tall * 0.5f - 2.f), FVector(Wide / 150.f, 1.f, Tall / 105.f)));
		}
		if (T > 3.25f) { Map->SetActorHiddenInGame(true); MapAt = -1.f; }
	}
	if (Necklace.Num() == 3 && Him)
	{
		// It lies on the fingers of his left hand.
		const FVector Fingers = (JointAt(Him, TEXT("index_02_l")) + JointAt(Him, TEXT("middle_02_l")) + JointAt(Him, TEXT("index_03_l")) + JointAt(Him, TEXT("middle_03_l"))) * 0.25f;
		const FVector Out = (JointAt(Him, TEXT("middle_03_l")) - JointAt(Him, TEXT("middle_01_l"))).GetSafeNormal(), Across = (JointAt(Him, TEXT("index_01_l")) - JointAt(Him, TEXT("pinky_01_l"))).GetSafeNormal();
		// Out of the palm: the side the thumb closes over.
		FVector Face = FVector::CrossProduct(Out, Across).GetSafeNormal();
		if (FVector::DotProduct(Face, JointAt(Him, TEXT("thumb_03_l")) - JointAt(Him, TEXT("index_01_l"))) < 0.f) Face = -Face;
		const FVector Top = FVector::VectorPlaneProject(FVector::UpVector, Face).GetSafeNormal();
		// The locket hangs from its hinge: front along its y, up along its z.
		const FQuat Turn = FRotationMatrix::MakeFromYZ(Face, Top).ToQuat();
		const FVector At = (JointAt(Him, TEXT("middle_03_l")) * 0.6f + JointAt(Him, TEXT("index_03_l")) * 0.4f) + Face * 2.3f + Top * 0.9f;
		Necklace[0]->SetActorLocationAndRotation(At, Turn);
		const float Closed = FMath::SmoothStep(LocketShut - 0.35f, LocketShut, Time);
		Necklace[1]->SetActorLocationAndRotation(At, Turn * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(FMath::Lerp(158.f, 0.f, Closed))));
		// The chain runs down across the hand.
		Necklace[2]->SetActorLocationAndRotation(At - Face * 0.2f, FRotationMatrix::MakeFromZY(Face, -Top).ToQuat());
	}
	if (Mist->IsVisible() && MistLook)
	{
		const float Breath = FMath::Fmod(Time + 0.4f, 3.4f);
		MistLook->SetScalarParameterValue(TEXT("Amount"), 1.2f * FMath::SmoothStep(0.f, 1.1f, Breath) * FMath::Exp(-FMath::Max(0.f, Breath - 1.1f) * 1.3f));
	}
}

// ---------------------------------------------------------------- three years later

void AGTScene::StartWake()
{
	Place(EGTPlace::After);
	for (AGTPerson* One : People) One->Freeze(false);
	Black = 1.f;
	BlackWant = 0.f;
	BlackRate = 1.4f;
	// On the edge of the camp bed, its long side along y.
	Put(InAfter(1.30f + HisSeatBack * 0.01f, 1.40f, 0.f), 0.f, true);
	AGTCharacter* Him = Player();
	if (!Him) return;
	Him->SetActorEnableCollision(false);
	Him->GetCharacterMovement()->DisableMovement();
	Him->Perform(TEXT("WakeSit"), false, 0.f, 0.f);
	if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Tense;
	AGTExtra* Briggs = Extra(InAfter(3.1f, 2.35f, 0.f), 0.f, false, true);
	AGTExtra* Second = Extra(InAfter(4.4f, 4.6f, 0.f), -90.f, false);
	AGTExtra* Third = Extra(InAfter(6.9f, 4.6f, 0.f), 0.f, false);
	Third->Stay();
	Cue(0.4f, [Briggs] { Briggs->Follow({ InAfter(2.55f, 2.05f, 0) }, 120.f); });
	Cue(1.3f, [Briggs] { Briggs->Face(150.f); });
	for (float At : { 0.5f, 2.6f, 5.1f, 7.4f }) Sound(At, At > 4.f ? TEXT("PackItem_2") : TEXT("PackItem_0"), 0.35f);
	Sound(3.9f, TEXT("BagZip_0"), 0.35f);
	const float A = Line(1.5f, TEXT("A01"));
	const float B = Line(A + 0.7f, TEXT("A02"));
	const float C = Line(FMath::Max(A + 2.0f, B - 0.9f), TEXT("A03"));
	Cue(C + 0.5f, [this] { Go(EGTBeat::Pack); });
	Shots = {
		{ 0.f, 2.9f, InAfter(2.36f, 0.86f, 0.84f), InAfter(2.28f, 0.90f, 0.88f), FVector(0.f, 0.f, -1.f), FVector(0.f, 0.f, 0.f), 38.f, 34.f, 1.f, 0.35f, -0.6f, 2.8f, OnHim() },
		{ 2.9f, B - 1.0f, InAfter(1.10f, 0.45f, 1.28f), InAfter(1.15f, 0.50f, 1.28f), InAfter(2.2f, 1.95f, 1.36f), InAfter(2.2f, 1.95f, 1.38f), 58.f, 55.f, 1.f, 0.35f },
		{ B - 1.0f, C - 2.1f, InAfter(7.4f, 0.75f, 1.65f), InAfter(7.1f, 0.9f, 1.62f), InAfter(2.6f, 3.1f, 0.95f), InAfter(2.6f, 3.0f, 0.98f), 60.f, 57.f, 1.f, 0.3f },
		// Ten minutes. His face while he takes that in.
		{ C - 2.1f, 99.f, InAfter(2.30f, 1.62f, 1.22f), InAfter(2.26f, 1.60f, 1.20f), FVector(0.f, 0.f, 0.f), FVector(0.f, 0.f, 0.f), 36.f, 33.f, 1.f, 0.3f, -0.4f, 2.8f, OnHim() },
	};
}

bool AGTScene::Stow(AGTProp* Prop)
{
	const AGTCharacter* Him = Player();
	if (Beat != EGTBeat::Pack || !Him || FVector::Dist2D(Him->GetActorLocation(), InAfter(3.5f, 5.15f, 0)) > 130.f) return false;
	if (Packed >= 5) { if (AGTHud* Hud = AGTHud::Get(this)) Hud->Notify(TEXT("IT'S FULL")); return false; }
	if (Stowing) return true;
	AGTCharacter* Me = Player();
	// Down to the bag with it, still in his hand.
	Stowing = Prop;
	StowAt = Time;
	Me->KeepInHand();
	Me->Direct(true);
	StepTo(InAfter(3.5f, 5.15f, 0), 50.f);
	Me->Perform(TEXT("PackBag"), false, 0.2f, 0.25f);
	Cue(Time + 2.5f, [this, Me] { if (Beat == EGTBeat::Pack && !bFilm) Me->Direct(false); });
	++Packed;
	Objective(*(Packed < 5 ? FString::Printf(TEXT("PACK WHAT YOU CAN CARRY    %d/5"), Packed) : FString(TEXT("TAKE THE MAP"))));
	if (Packed >= 5) if (AGTSpot* S = Cast<AGTSpot>(Named(TEXT("MapSpot"), EGTPlace::After))) S->bReady = true;
	return true;
}

void AGTScene::Used(FName Spot)
{
	if (Spot == TEXT("Lever") && Beat == EGTBeat::Gate) PullLever();
	if (Spot == TEXT("Map") && Beat == EGTBeat::Pack && !bHasMap)
	{
		// The last thing he takes.
		bHasMap = true;
		if (AGTSpot* S = Cast<AGTSpot>(Named(TEXT("MapSpot"), EGTPlace::After))) S->bReady = false;
		MapAt = Time;
		if (AGTCharacter* Him = Player())
		{
			Him->Direct(true);
			StepTo(InAfter(6.2f, 5.985f, 0), 46.f, -90.f);
			Him->Perform(TEXT("TakeMap"), false, 0.2f, 0.3f);
			Cue(Time + 3.2f, [this, Him] { if (Beat == EGTBeat::Pack && !bFilm) Him->Direct(false); });
		}
		Cue(Time + 1.1f, [this] { GTSound::Play(this, TEXT("Paper"), InAfter(6.2f, 5.9f, 1.5f), 1.f); });
		Cue(Time + 2.1f, [this] { GTSound::Play(this, TEXT("Paper"), InAfter(6.2f, 5.6f, 1.3f), 0.6f); });
		Objective(TEXT(""));
		AGTExtra* Briggs = Extras.Num() ? Extras[0].Get() : nullptr;
		if (Briggs) Cue(Time + 1.2f, [Briggs] { Briggs->Follow({ InAfter(7.15f, 3.0f, 0) }, 150.f); });
		const float T = Line(Time + 2.5f, TEXT("A04"));
		Cue(T + 1.1f, [this] { GTSound::Play(this, TEXT("DoorSteel"), InAfter(8.f, 3.f, 1.f), 0.9f); if (AActor* Door = Named(TEXT("HideDoor"), EGTPlace::After)) Door->AddActorWorldRotation(FRotator(0, -100.f, 0)); });
		Wash(T + 2.2f, FLinearColor::Black, 0.8f);
		Cue(T + 2.25f, [this] { Go(EGTBeat::Street); });
	}
}

void AGTScene::StartPack()
{
	Black = BlackWant = 0.f;
	Packed = 0;
	bHasMap = false;
	AGTCharacter* Him = Player();
	if (!Him) return;
	Him->Perform(TEXT(""), false, 0.f);
	if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Calm;
	Put(InAfter(2.3f, 2.9f, 0.f), -50.f, false);
	if (!Map) { Map = Named(TEXT("HideMap"), EGTPlace::After); if (Map) { MapOnWall = Map->GetActorTransform(); MapOnWall.SetScale3D(FVector(0.6f, 1.f, 0.6f)); if (UPrimitiveComponent* Sheet = Cast<UPrimitiveComponent>(Map->GetRootComponent())) Sheet->SetMobility(EComponentMobility::Movable); } }
	if (Map) { Map->SetActorTransform(MapOnWall); Map->SetActorHiddenInGame(false); }
	if (AGTSpot* Spot = Cast<AGTSpot>(Named(TEXT("MapSpot"), EGTPlace::After))) Spot->bReady = false;
	AGTExtra* Briggs = Extra(InAfter(6.6f, 2.2f, 0.f), 0.f, false, true);
	Briggs->Face(-120.f);
	AGTExtra* Second = Extra(bFilm ? InAfter(5.6f, 1.6f, 0.f) : InAfter(7.2f, 4.9f, 0.f), 180.f, false, true);
	Second->Stay();
	Objective(TEXT("PACK WHAT YOU CAN CARRY    0/5"));
	if (!bFilm) return;
	auto Take = [this, Him](const TCHAR* Label) { for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == Label && !It->IsHidden()) { if (AController* C = Him->GetController()) C->SetControlRotation((It->Mesh->Bounds.Origin - Him->GetPawnViewLocation()).Rotation()); Him->TakeNow(*It); return; } };
	Put(InAfter(4.35f, 4.40f, 0.f), -90.f, false);
	Cue(0.2f, [Take] { Take(TEXT("WATER")); });
	Cue(1.35f, [this] { bTurnView = false; Walk = { InAfter(3.75f, 4.55f, 0) }; });
	Cue(2.2f, [this, Him] { Walk.Reset(); if (AGTProp* Prop = Him->GetHeld()) Stow(Prop); });
	Cue(4.6f, [this, Him] { Him->Direct(false); Objective(TEXT("TAKE THE MAP")); Put(InAfter(6.2f, 4.55f, 0.f), -90.f, false); Walk = { InAfter(6.2f, 5.35f, 0) }; });
	Cue(6.2f, [this] { Walk.Reset(); Used(TEXT("Map")); });
	// The work lamp stands behind him in all of these.
	Fill(InAfter(4.95f, 5.15f, 1.80f), InAfter(4.2f, 4.45f, 1.50f), 2.6f, 4000.f);
	Cue(2.2f, [this] { Fill(InAfter(2.85f, 5.05f, 1.45f), InAfter(3.65f, 4.75f, 1.10f), 4.f, 4000.f); });
	Cue(4.6f, [this] { Fill(InAfter(5.25f, 4.7f, 1.95f), InAfter(6.25f, 5.6f, 1.45f), 2.4f, 3600.f); });
	Cue(9.3f, [this] { Fill(InAfter(6.35f, 3.55f, 1.90f), InAfter(7.2f, 2.95f, 1.5f), 5.f, 4400.f); });
	Shots = {
		// From lower down than his eyes: glass is seen against the pale wall, not against the dark floor.
		{ 0.f, 2.2f, InAfter(5.80f, 5.72f, 1.14f), InAfter(5.65f, 5.74f, 1.14f), InAfter(4.40f, 4.60f, 1.27f), InAfter(4.05f, 4.66f, 1.26f), 60.f, 58.f, 1.f, 0.35f },
		// Up from behind the bag: his hands and his face come down to it.
		{ 2.2f, 4.6f, InAfter(3.02f, 5.66f, 0.62f), InAfter(3.06f, 5.62f, 0.66f), InAfter(3.64f, 4.80f, 1.42f), InAfter(3.62f, 4.84f, 0.86f), 78.f, 70.f, 1.f, 0.35f },
		{ 4.6f, 6.3f, InAfter(5.35f, 3.95f, 1.62f), InAfter(5.75f, 4.35f, 1.60f), InAfter(6.25f, 5.95f, 1.50f), InAfter(6.25f, 5.95f, 1.50f), 50.f, 46.f, 1.f, 0.3f },
		// From the side, along the wall: the map comes off it and he folds it.
		{ 6.3f, 9.3f, InAfter(5.00f, 5.20f, 1.58f), InAfter(5.06f, 5.34f, 1.52f), InAfter(6.20f, 5.66f, 1.50f), InAfter(6.20f, 5.52f, 1.46f), 62.f, 60.f, 1.f, 0.35f },
		{ 9.3f, 99.f, InAfter(4.9f, 5.2f, 1.55f), InAfter(5.0f, 5.0f, 1.55f), InAfter(7.6f, 3.1f, 1.25f), InAfter(7.8f, 3.0f, 1.25f), 50.f, 47.f, 1.f, 0.3f, 0.8f },
	};
}

void AGTScene::StartStreet()
{
	Place(EGTPlace::After);
	Black = FMath::Max(Black, 0.f);
	BlackWant = 0.f;
	BlackRate = 1.2f;
	RadioAt = -1.f;
	if (AActor* Door = Named(TEXT("HideDoor"), EGTPlace::After); Door) Door->SetActorHiddenInGame(true);
	AGTCharacter* Him = Player();
	if (!Him) return;
	Put(InAfter(12.75f, 3.0f, 2.4f), 0.f, true);
	if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Sad;
	const TArray<FVector> Road = { InAfter(25.f, 4.5f, 2.4f), InAfter(40.f, 6.f, 2.4f), InAfter(60.f, 3.5f, 2.4f), InAfter(76.f, 3.f, 2.4f) };
	AGTExtra* Briggs = Extra(InAfter(17.2f, 3.1f, 2.4f), 0.f, false, true);
	AGTExtra* Second = Extra(InAfter(19.5f, 4.6f, 2.4f), 0.f, false, true);
	AGTExtra* Third = Extra(InAfter(21.5f, 2.9f, 2.4f), 0.f, false, true);
	int32 k = 0;
	for (AGTExtra* One : { Briggs, Second, Third }) { TArray<FVector> Mine = Road; for (FVector& P : Mine) P += FVector(k * 130.f, (k - 1) * 110.f, 0); Cue(0.6f + k * 0.2f, [One, Mine] { One->Follow(Mine, 128.f); }); ++k; }
	Sound(1.2f, TEXT("MetalFar_0"), 0.45f);
	Sound(5.4f, TEXT("Crows_0"), 0.35f);
	Sound(11.5f, TEXT("MetalFar_1"), 0.4f);
	const float Free = 7.2f;
	Cue(1.4f, [this, Him] { bTurnView = false; Walk = { InAfter(16.5f, 3.2f, 0) }; });
	Cue(Free, [this, Him, Road]
	{
		Him->Direct(false);
		Objective(TEXT("STAY WITH BRIGGS"));
		if (AController* C = Him->GetController()) C->SetControlRotation(FRotator(-2.f, -6.f, 0));
		if (bFilm) { bTurnView = true; Walk = { Road[0], Road[1], Road[2] }; }
	});
	Shots = {
		{ 0.f, Free, InAfter(10.3f, 3.15f, 3.05f), InAfter(11.1f, 3.0f, 5.1f), InAfter(60.f, 5.f, 11.f), InAfter(60.f, 5.f, 13.f), 62.f, 56.f, 1.5f, 0.12f },
	};
	if (bFilm) Shots.Append({
		{ 11.0f, 15.2f, InAfter(33.5f, 1.0f, 3.1f), InAfter(34.2f, 1.1f, 3.1f), InAfter(22.f, 3.9f, 3.7f), InAfter(27.6f, 4.9f, 3.7f), 36.f, 34.f, 1.f, 0.2f },
		{ 15.2f, 18.0f, InAfter(21.f, 4.6f, 4.0f), InAfter(22.f, 4.7f, 4.0f), InAfter(230.f, 10.f, 66.f), InAfter(230.f, 10.f, 70.f), 24.f, 22.f, 1.f, 0.08f },
	});
}

void AGTScene::TickStreet()
{
	const AGTCharacter* Him = Player();
	if (!Him || RadioAt >= 0.f) return;
	const float X = float(Him->GetActorLocation().X - FGTPlaces::Origin(EGTPlace::After).X) / 100.f;
	if (bFilm ? Time > 19.f : X > 36.f) Radio();
}

void AGTScene::Radio()
{
	AGTCharacter* Him = Player();
	const float T = RadioAt = Time;
	AGTExtra* Briggs = Extras.Num() ? Extras[0].Get() : nullptr;
	Sound(T, TEXT("RadioOn_1"), 0.7f);
	Cue(T + 0.5f, [this] { Bed->SetSound(GTSound::Find(TEXT("RadioNoise"))); Bed->SetVolumeMultiplier(0.22f); Bed->Play(); });
	const float A = Line(T + 1.3f, TEXT("A05"));
	// He stops at the first word, and they turn round to him.
	Cue(T + 1.9f, [this, Him] { Walk.Reset(); Objective(TEXT("")); if (Him) { Him->Direct(true); if (UGTFaceInstance* M = Him->Mien()) M->Mood = EGTMood::Tense; } });
	const FVector Here = Him ? Him->GetActorLocation() - FVector(0, 0, Him->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) : InAfter(36, 5, 2.4f);
	// The scene from here on is laid out around where he stands.
	const FVector Mine = Here + FVector(70.f, 0, 0), Theirs = Mine + FVector(260.f, 60.f, 0);
	for (AGTExtra* One : Extras) if (One == Briggs) { One->SetActorLocation(FVector(Mine.X + 190.f, Mine.Y + 40.f, One->GetActorLocation().Z)); One->Follow({ Theirs }, 110.f); }
	Cue(T + 3.4f, [Briggs, Him] { if (Briggs && Him) Briggs->Face((Him->GetActorLocation() - Briggs->GetActorLocation()).Rotation().Yaw); });
	for (int32 i = 1; i < Extras.Num(); ++i) { AGTExtra* One = Extras[i]; Cue(T + 3.2f + i * 0.5f, [One] { One->Follow({ One->GetActorLocation() + One->GetActorForwardVector() * 20.f }, 60.f); One->Face(One->GetActorRotation().Yaw + 170.f); }); }
	Cue(T + 4.4f, [this, Him, Briggs] { if (Him) Him->EyesOn = Briggs; });
	Cue(A + 0.1f, [this] { Bed->SetVolumeMultiplier(0.45f); });
	const float B = Line(A + 1.6f, TEXT("A06"));
	const float C = Line(B + 0.7f, TEXT("A07"));
	const float D = Line(C + 0.9f, TEXT("A08"));
	Cue(D + 1.1f, [this] { Go(EGTBeat::End); });
	auto Around = [Mine](float X, float Y, float Z) { return Mine + FVector(X * 100.f, -Y * 100.f, Z * 100.f); };
	auto His = [this](float Side, float Ahead, float Up) { return [this, Side, Ahead, Up](FVector& Eye, FVector& To)
	{
		if (const AGTCharacter* Him = Player()) { To = AGTPerson::EyesOf(Him) - FVector(0, 0, 4.f); Eye = To + FVector(Ahead, Side, Up); }
	}; };
	for (FShot& S : Shots) S.To = FMath::Min(S.To, T + 0.8f);
	Shots.Append({
		{ T + 0.8f, T + 3.3f, Around(1.2f, 0.9f, 1.35f), Around(1.35f, 0.8f, 1.35f), Around(2.4f, -0.5f, 1.35f), Around(2.6f, -0.6f, 1.35f), 40.f, 38.f, 1.f, 0.3f, 0.f, 2.8f },
		{ T + 3.3f, A + 1.4f, Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), 36.f, 31.f, 1.f, 0.25f, 0.f, 2.8f, His(-38.f, 112.f, -3.f) },
		{ A + 1.4f, B + 0.25f, Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), 34.f, 33.f, 1.f, 0.3f, 0.f, 2.8f, His(52.f, 100.f, -2.f) },
		{ B + 0.25f, C + 0.3f, Around(-0.75f, -0.42f, 1.72f), Around(-0.72f, -0.42f, 1.72f), Around(2.6f, -0.6f, 1.40f), Around(2.6f, -0.6f, 1.40f), 42.f, 40.f, 1.f, 0.3f },
		{ C + 0.3f, 9999.f, Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), Around(0, 0, 1.6f), 30.f, 27.f, 1.f, 0.25f, 0.f, 2.8f, His(-30.f, 108.f, -2.f) },
	});
}
