#include "GTScene.h"
#include "Animation/AnimSequence.h"
#include "CanvasItem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GTAnimInstance.h"
#include "GTCharacter.h"
#include "GTFace.h"
#include "GTHome.h"
#include "GTHud.h"
#include "GTScreens.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

static TAutoConsoleVariable<int32> CVarScene(TEXT("gt.Scene"), 1, TEXT("How the flat starts. 0: empty, 1: the opening cinematic, 2: the evening, 3: nine o'clock."));

namespace
{
	const FGTLine Lines[] = {
#include "GTLines.inl"
	};

	// Places in the flat are written as in Art/Home/room.py: metres, x to the window, y to the sofa wall.
	FVector In(float X, float Y, float Z) { return FVector(X * 100.f, -Y * 100.f, Z * 100.f); }
	float Facing(float X, float Y) { return FMath::RadiansToDegrees(FMath::Atan2(-Y, X)); }

	// The tabletop, with a little margin.
	const FVector TableAt = In(2.55f, 2.35f, 0.75f);
	constexpr float TableX = 72.f, TableY = 44.f;
	// Where they sit: under the middle of each seat. Elias's clips start from where he would stand, in front of it.
	const FVector MaraSeat = In(3.52f, 2.35f, 0.92f), LilySeat = In(2.47f, 3.04f, 0.92f), HisSeat = In(1.58f, 2.35f, 0.94f);
	constexpr float MemoryFrom = GTScreens::BootSeconds, MemoryGap = 0.32f, MemoryDelay = 1.2f;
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
	for (const TCHAR* Id : { TEXT("L01"), TEXT("L02") }) if (const FGTLine* One = FGTLine::Find(Id)) Memory.Add(One->Curve, One->Seconds, Memory.Seconds > 0.f ? MemoryGap : 0.f);
	Memory.Delay = MemoryDelay;
	if (const FGTLine* One = FGTLine::Find(TEXT("W01"))) Intruder.Add(One->Curve, One->Seconds);
	Intruder.Delay = GTScreens::QuestionFrom;
	// Dinner is on and so is the television.
	AGTDevice::Set(this, TEXT("Hob3"), true);
	AGTDevice::Set(this, TEXT("Screen"), true);
	const int32 How = CVarScene.GetValueOnGameThread();
	if (How == 0) { for (AGTPerson* One : People) One->SetActorHiddenInGame(true); return; }
	if (How == 1) { Black = BlackWant = 1.f; Go(EGTBeat::Intro); }
	else Go(How == 3 ? EGTBeat::Nine : EGTBeat::Plates);
}

void AGTScene::Objective(const TCHAR* Text) { if (AGTHud* Hud = AGTHud::Get(this)) Hud->SetObjective(Text); }

float AGTScene::Line(float At, const TCHAR* Id)
{
	const FGTLine* One = FGTLine::Find(Id);
	if (!One) return At;
	Cue(At, [this, One] { Say(One->Id); });
	return At + One->Seconds;
}

void AGTScene::Say(const TCHAR* Id)
{
	const FGTLine* One = FGTLine::Find(Id);
	if (!One) return;
	if (Speaking) for (AGTPerson* P : People) P->Talk = 0.f;
	Speaking = One;
	SpeakingFor = 0.f;
	Quiet = 0.f;
	// A voice in the room comes from a mouth. A voice on the air, or in his head, does not.
	const FString Who = One->Who;
	const bool bRoom = Who == TEXT("mara") || Who == TEXT("lily");
	const AGTPerson* From = Who == TEXT("mara") ? Person(EGTWho::Mara) : Who == TEXT("lily") ? Person(EGTWho::Lily) : nullptr;
	Voice->Stop();
	Voice->SetSound(LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Voice/V_%s.V_%s"), Id, Id), nullptr, LOAD_Quiet | LOAD_NoWarn));
	Voice->bAllowSpatialization = bRoom && From && Beat != EGTBeat::Intro;
	Voice->AttenuationSettings = Voice->bAllowSpatialization ? GTSound::Room() : nullptr;
	if (From) Voice->SetWorldLocation(From->Mouth());
	Voice->Play();
	for (const AGTPerson* P : People) if (UGTFaceInstance* M = P->Mien()) { if (P == From) M->Say(Id); else M->Hush(); }
	if (AGTCharacter* Him = Player()) if (UGTFaceInstance* M = Him->Mien()) { if (Who == TEXT("elias")) M->Say(Id); else M->Hush(); }
	if (AGTHud* Hud = AGTHud::Get(this)) Hud->ShowSubtitle(One->Name, One->Text, One->Seconds + 0.5f);
}

void AGTScene::Address(float At, int32 Speech, const TCHAR* Id)
{
	const FGTLine* One = FGTLine::Find(Id);
	UGTBroadcast* Air = UGTBroadcast::Get(this);
	if (!One || !Air) return;
	FGTVoice Words;
	Words.Add(One->Curve, One->Seconds);
	Words.Delay = FMath::Min(1.2f, At);
	// He is on the screen a moment before he speaks.
	Cue(At - Words.Delay, [Air, Speech, Words] { Air->Speak(Speech, Words); });
}

void AGTScene::TickVoice()
{
	if (!Speaking) return;
	SpeakingFor += GetWorld()->GetDeltaSeconds();
	// The chip has lost a piece of the recording.
	if (Beat == EGTBeat::Intro)
	{
		const float At = (Time - MemoryFrom - Memory.Delay) / FMath::Max(Memory.Seconds, 0.1f);
		Voice->SetVolumeMultiplier(At > GTScreens::LostFrom && At < GTScreens::LostTo ? 0.001f : 1.f);
	}
	const FString Who = Speaking->Who;
	for (AGTPerson* P : People)
	{
		const bool bHer = P->Who == EGTWho::Mara ? Who == TEXT("mara") : Who == TEXT("lily");
		P->Talk = bHer ? Speaking->Loudness(SpeakingFor) : 0.f;
		if (bHer) Voice->SetWorldLocation(P->Mouth());
	}
	if (SpeakingFor > Speaking->Seconds) Speaking = nullptr;
}

void AGTScene::Go(EGTBeat Next)
{
	const EGTBeat Was = Beat;
	Beat = Next;
	Time = 0.f;
	Quiet = 0.f;
	Cues.Reset();
	Shots.Reset();
	BreachAt = NoticeAt = -1.f;
	Voice->SetVolumeMultiplier(1.f);
	AGTPerson* Mara = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();

	if (Him && Was == EGTBeat::Nine && Next != EGTBeat::End)
	{
		Him->SetActorEnableCollision(true);
		Him->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		Him->Direct(false);
		Him->SetShot(FVector::ZeroVector, FRotator::ZeroRotator, 60.f, 0.f);
	}
	if (Was == EGTBeat::Intro && Him)
	{
		// Skipped before he had turned and walked in.
		if (Him->GetActorLocation().X > 620.f) Him->SetActorLocationAndRotation(In(5.62f, 2.50f, 0.94f), FRotator(0, 160.f, 0), false, nullptr, ETeleportType::TeleportPhysics);
		WalkTo.Reset();
		Speaking = nullptr;
		Voice->Stop();
		BlackWant = 0.f;
		BlackRate = 1.5f;
		Him->Direct(false);
		Him->SetShot(FVector::ZeroVector, FRotator::ZeroRotator, 60.f, 0.f);
	}
	if (Him)
	{
		if (!Him->OnSetDown.IsBound()) Him->OnSetDown.BindUObject(this, &AGTScene::SetDown);
		if (!Him->OnRead.IsBound()) Him->OnRead.BindUObject(this, &AGTScene::Read);
	}
	// Her chair is under her from the start. On the first frame nothing in the room has its weight yet.
	if (Lily && !bLilySits && Next != EGTBeat::Nine) Cue(0.1f, [this] { if (!bLilySits) Chair(LilySeat, 90.f); bLilySits = true; });
	switch (Next)
	{
	case EGTBeat::Intro: StartIntro(); break;
	case EGTBeat::Plates:
	{
		// The one already on the table is not one he brought.
		for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if ((It->Label == TEXT("PLATE") || It->Label == TEXT("BOWL")) && OnTable(It->Mesh->Bounds.Origin)) Already.Add(*It);
		if (Mara) Mara->Act(TEXT("CookLoop"));
		if (Lily) Lily->Act(TEXT("TableDraw"));
		Cue(0.8f, [Mara] { if (Mara) Mara->Act(TEXT("CookGlance"), false); });
		const float T = Line(1.f, TEXT("M02"));
		Cue(T, [this, Mara] { Objective(TEXT("PUT TWO PLATES ON THE TABLE")); if (Mara) Mara->Act(TEXT("CookLoop")); });
		break;
	}
	case EGTBeat::Pencil:
	{
		const float T = Line(1.6f, TEXT("L03"));
		Cue(1.6f, [this, Lily] { if (Lily) Lily->Act(TEXT("UnderTablePoint"), false); for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == TEXT("PENCIL")) { It->SetActorHiddenInGame(false); It->bWanted = true; } });
		Cue(T, [this, Lily] { Objective(TEXT("GET LILY'S PENCIL")); if (Lily) Lily->Act(TEXT("TableLookUp")); });
		break;
	}
	case EGTBeat::Book:
	{
		// Now the book is what he finds first.
		for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) It->bWanted = It->bReadable;
		Cue(0.8f, [Lily] { if (Lily) Lily->Act(TEXT("TableLookUp")); });
		const float T = Line(1.f, TEXT("L05"));
		Cue(T, [this] { Objective(TEXT("READ THE PAGE ALOUD")); });
		break;
	}
	case EGTBeat::Broadcast:
	{
		for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) It->bWanted = false;
		Objective(TEXT(""));
		float T = 1.2f;
		Cue(T, [this] { AGTDevice::Set(this, TEXT("Screen"), true); });
		Address(T + 1.4f, 2, TEXT("O02"));
		T = Line(T + 1.4f, TEXT("O02")) + 0.8f;
		Address(T, 3, TEXT("O03"));
		T = Line(T, TEXT("O03")) + 0.5f;
		Cue(T, [Mara] { if (Mara) Mara->Act(TEXT("CookGlance"), false); });
		T = Line(T, TEXT("M03")) + 0.3f;
		T = Line(T, TEXT("E02")) + 0.4f;
		T = Line(T, TEXT("L10")) + 0.6f;
		T = Line(T, TEXT("M04")) + 2.f;
		Cue(T, [this] { Go(EGTBeat::Nine); });
		break;
	}
	case EGTBeat::Nine: StartNine(); break;
	case EGTBeat::End: if (Him) Him->Direct(true); Black = BlackWant = 1.f; Objective(TEXT("")); break;
	default: break;
	}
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

// ---------------------------------------------------------------- the opening cinematic

void AGTScene::StartIntro()
{
	AGTPerson* Mara = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	if (Him)
	{
		// At the window, looking out.
		Him->SetActorLocationAndRotation(In(6.54f, 2.90f, 0.94f), FRotator(0, 0, 0), false, nullptr, ETeleportType::TeleportPhysics);
		if (AController* C = Him->GetController()) C->SetControlRotation(FRotator(-7.f, 160.f, 0));
		Him->Direct(true);
		Him->Perform(TEXT("WindowStand"), true, 0.f);
	}
	if (Mara) Mara->Act(TEXT("CookLoop"), true, 0.f);
	if (Lily) Lily->Act(TEXT("TableDraw"), true, 0.f);
	if (USoundBase* Start = LoadObject<USoundBase>(nullptr, TEXT("/Game/Home/Sounds/S_ChipBoot.S_ChipBoot"), nullptr, LOAD_Quiet | LOAD_NoWarn)) Cue(0.02f, [this, Start] { UGameplayStatics::PlaySound2D(this, Start, 0.5f); });
	if (USoundBase* Tape = LoadObject<USoundBase>(nullptr, TEXT("/Game/Home/Sounds/S_ChipMemory.S_ChipMemory"), nullptr, LOAD_Quiet | LOAD_NoWarn)) Cue(MemoryFrom, [this, Tape] { UGameplayStatics::PlaySound2D(this, Tape, 0.35f); });

	// The chip plays its memory in the dark.
	const FGTLine* First = FGTLine::Find(TEXT("L01"));
	Line(MemoryFrom + Memory.Delay, TEXT("L01"));
	Line(MemoryFrom + Memory.Delay + (First ? First->Seconds : 0.f) + MemoryGap, TEXT("L02"));
	const float Out = MemoryFrom + GTScreens::MemorySeconds(Memory);
	// The picture on the glass clears by itself, so the black behind it has to be gone before that.
	Cue(Out - GTScreens::ClearSeconds - 0.1f, [this] { Black = BlackWant = 0.f; });
	// Over the city, then into the flat.
	Address(Out + 1.8f, 1, TEXT("O01"));
	const float Inside = Line(Out + 1.8f, TEXT("O01")) + 0.8f;
	const float Him1 = Inside + 11.f;
	NoticeAt = Him1 + 1.2f;
	const float Call = Him1 + 7.5f;
	const float T = Line(Call, TEXT("M01"));
	// She looks round at him as the camera gets to her.
	Cue(T - 1.3f, [Mara] { if (Mara) Mara->Act(TEXT("CookGlance"), false); });
	// He turns round where he stands, then walks in. The clip ends facing the other way, so the body takes over there.
	constexpr float TurnLasts = 2.3f;
	Cue(T - 2.f, [Him] { if (Him) Him->Perform(TEXT("WindowTurn"), false, 0.25f, 0.f); });
	Cue(T - 2.f + TurnLasts - 0.03f, [this, Him] { if (Him) { Him->Perform(TEXT(""), false, 0.f); Him->SetActorRotation(FRotator(0, 180.f, 0)); WalkTo = In(5.62f, 2.50f, 0.94f); } });
	Line(T + 0.2f, TEXT("E01"));
	IntroEnd = T + 3.2f;

	// From, to, eye at the start and end, what it looks at, lens, easing, hand-held sway.
	Shots = {
		{ Out - GTScreens::ClearSeconds - 0.2f, Inside, In(74.f, -13.f, 9.f), In(13.5f, 1.55f, 2.3f), In(20.f, 2.f, 1.f), In(7.2f, 2.65f, 1.45f), 34.f, 30.f, 1.6f, 0.2f },
		{ Inside, Inside + 3.6f, In(3.96f, 0.26f, 1.42f), In(3.86f, 0.31f, 1.35f), In(3.34f, 0.50f, 1.12f), In(3.34f, 0.49f, 1.11f), 38.f, 36.f, 1.f, 0.35f },
		{ Inside + 3.6f, Inside + 7.f, In(2.96f, 2.98f, 1.34f), In(3.08f, 2.80f, 1.20f), In(2.42f, 2.60f, 0.77f), In(2.43f, 2.64f, 0.80f), 42.f, 40.f, 1.f, 0.35f, -0.7f },
		{ Inside + 7.f, Him1, In(0.42f, 2.66f, 1.27f), In(0.64f, 2.63f, 1.26f), In(4.6f, 1.94f, 1.20f), In(4.7f, 1.92f, 1.20f), 64.f, 63.f, 1.f, 0.35f },
		{ Him1, Call, In(6.96f, 1.81f, 1.68f), In(7.00f, 1.95f, 1.69f), In(6.62f, 2.87f, 1.74f), In(6.62f, 2.85f, 1.74f), 37.f, 34.f, 1.f, 0.3f },
		{ Call, IntroEnd, In(4.35f, 3.75f, 1.50f), In(6.30f, 3.90f, 1.66f), In(6.6f, 2.80f, 1.54f), In(4.9f, 2.1f, 1.25f), 42.f, 66.f, 2.f, 0.4f },
	};
	Cue(IntroEnd, [this] { Go(EGTBeat::Plates); });
}

void AGTScene::TickShots()
{
	AGTCharacter* Him = Player();
	if (!Him || Shots.IsEmpty()) return;
	const FShot* Now = Shots.FindByPredicate([this](const FShot& S) { return Time >= S.From && Time < S.To; });
	// The film opens on its first shot. At nine the player keeps his own view until it is black.
	if (!Now) { if (Time < Shots[0].From && Beat == EGTBeat::Intro) Now = &Shots[0]; else return; }
	// A cut is not a very fast move: without this its first frame is smeared across the screen.
	if (Now->From != ShotFrom)
	{
		ShotFrom = Now->From;
		if (const APlayerController* C = Cast<APlayerController>(Him->GetController()); C && C->PlayerCameraManager) C->PlayerCameraManager->SetGameCameraCutThisFrame();
	}
	const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp((Time - Now->From) / (Now->To - Now->From), 0.f, 1.f), Now->Ease);
	FVector Eye = FMath::Lerp(Now->EyeA, Now->EyeB, A), To = FMath::Lerp(Now->LookA, Now->LookB, A);
	// Someone is holding the camera.
	const float Far = FVector::Dist(Eye, To) / 100.f;
	To += FVector(0, FMath::PerlinNoise1D(Time * 0.45f + 3.f), FMath::PerlinNoise1D(Time * 0.55f + 9.f)) * Now->Hand * Far * 2.2f;
	// The last shot becomes the player's own view, with no cut.
	const bool bLast = Now == &Shots.Last() && Beat == EGTBeat::Intro;
	const float Alpha = bLast ? 1.f - FMath::SmoothStep(IntroEnd - 4.f, IntroEnd, Time) : 1.f;
	Him->SetShot(Eye, (To - Eye).Rotation(), FMath::Lerp(Now->FovA, Now->FovB, A), Alpha, Now->Stops);
}

// ---------------------------------------------------------------- nine o'clock

void AGTScene::StartNine()
{
	AGTPerson* Mara = Person(EGTWho::Mara);
	AGTPerson* Lily = Person(EGTWho::Lily);
	AGTCharacter* Him = Player();
	Objective(TEXT(""));
	// A breath of black between the broadcast and dinner.
	BlackWant = 1.f;
	BlackRate = 1.1f;
	if (UGTBroadcast* Air = UGTBroadcast::Get(this)) Air->SetClock(19.f);
	Cue(1.2f, [this, Mara, Lily, Him]
	{
		Chair(HisSeat, 0.f);
		Chair(MaraSeat, 180.f);
		if (!bLilySits) Chair(LilySeat, 90.f);
		if (Him)
		{
			Him->DropHeld(false);
			Him->Direct(true);
			// Half under the table: nothing may push him out of there.
			Him->SetActorEnableCollision(false);
			Him->GetCharacterMovement()->DisableMovement();
			Him->SetActorLocationAndRotation(HisSeat + FVector(36.f, 0, 0), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
			Him->Perform(TEXT("SitIdle"), true, 0.f);
		}
		if (Mara) { Mara->SetActorLocationAndRotation(MaraSeat, FRotator(0, 180.f, 0), false, nullptr, ETeleportType::TeleportPhysics); Mara->StopDoing(); Mara->Act(TEXT("TableTalk"), false, 0.f, 0.72f); Mara->LookAt(Him); }
		if (Lily) { Lily->SetActorLocationAndRotation(LilySeat, FRotator(0, 90.f, 0), false, nullptr, ETeleportType::TeleportPhysics); Lily->LookAt(Mara);
			// She has her pencil back, and draws while she listens.
			for (TActorIterator<AGTProp> It(GetWorld()); It; ++It) if (It->Label == TEXT("PENCIL")) { It->SetActorHiddenInGame(true); It->SetActorEnableCollision(false); }
			Lily->bDropped = false;
			Lily->Act(TEXT("TableDraw"), true, 0.f);
		}
		BlackWant = 0.f;
	});
	Shots = {
		{ 1.2f, 6.2f, In(4.25f, 3.05f, 1.46f), In(4.10f, 3.00f, 1.42f), In(1.85f, 2.30f, 1.00f), In(1.85f, 2.32f, 1.02f), 40.f, 37.f, 1.f, 0.35f },
		{ 6.2f, 999.f, In(1.12f, 2.86f, 1.42f), In(1.30f, 2.80f, 1.36f), In(4.05f, 1.62f, 1.16f), In(4.00f, 1.72f, 1.14f), 46.f, 40.f, 1.f, 0.3f },
	};
	const float Stop = Line(1.9f, TEXT("M07")) - 0.12f;
	// Everything changes in one frame.
	Cue(Stop, [this, Mara, Lily]
	{
		Voice->Stop();
		if (UGTBroadcast* Air = UGTBroadcast::Get(this)) Air->Incident();
		AGTDevice::Set(this, TEXT("Screen"), true);
		if (Mara) { Mara->Freeze(true); Mara->SetChip(FLinearColor(1.f, 0.16f, 0.08f), 12.f); }
		if (Lily) { Lily->StopDoing(); Lily->Act(TEXT("LaughThenFear"), false); }
	});
	float T = Line(Stop + 1.6f, TEXT("L08")) + 1.2f;
	T = Line(T, TEXT("L09"));
	const float Back = T + 0.3f;
	T += 0.8f;
	// His own chip is next. It holds, and then whatever is out there asks who he is.
	BreachAt = Line(T, TEXT("E03")) + 0.5f;
	T = Line(BreachAt + Intruder.Delay, TEXT("W01")) + 1.2f;
	Cue(T, [Mara] { if (Mara) { Mara->Freeze(false); Mara->Act(TEXT("TableFreeze"), false, 0.f); Mara->WrongTurn = 1.f; } });
	T = Line(T + 2.2f, TEXT("M08"));
	Cue(T + 0.15f, [this] { Go(EGTBeat::End); });
	// The camera closes in for as long as it lasts.
	Shots[1].To = T;
	// Lily laughs, and then she does not. Her mother is in the same place when the picture comes back to her.
	const FShot OnMara = Shots[1];
	auto At = [](const FShot& S, float Time) { return FMath::Clamp((Time - S.From) / (S.To - S.From), 0.f, 1.f); };
	const float Away = Stop + 1.1f, A = At(OnMara, Away), B = At(OnMara, Back);
	Shots[1].To = Away;
	Shots[1].EyeB = FMath::Lerp(OnMara.EyeA, OnMara.EyeB, A);
	Shots[1].LookB = FMath::Lerp(OnMara.LookA, OnMara.LookB, A);
	Shots[1].FovB = FMath::Lerp(OnMara.FovA, OnMara.FovB, A);
	Shots.Add({ Away, Back, In(3.06f, 1.72f, 1.22f), In(2.98f, 1.86f, 1.22f), In(2.44f, 2.95f, 1.20f), In(2.44f, 3.00f, 1.19f), 32.f, 28.f, 1.f, 0.4f, -1.5f });
	FShot Again = OnMara;
	Again.From = Back;
	Again.EyeA = FMath::Lerp(OnMara.EyeA, OnMara.EyeB, B);
	Again.LookA = FMath::Lerp(OnMara.LookA, OnMara.LookB, B);
	Again.FovA = FMath::Lerp(OnMara.FovA, OnMara.FovB, B);
	Shots.Add(Again);
}

// ---------------------------------------------------------------- the evening

void AGTScene::Chair(const FVector& At, float Yaw)
{
	const FVector Floor(At.X, At.Y, 0.1f);
	AGTProp* Best = nullptr;
	for (TActorIterator<AGTProp> It(GetWorld()); It; ++It)
		if (It->Label == TEXT("CHAIR") && It->Mesh->IsSimulatingPhysics() && (!Best || FVector::DistSquared(It->Mesh->GetComponentLocation(), Floor) < FVector::DistSquared(Best->Mesh->GetComponentLocation(), Floor))) Best = *It;
	if (!Best) return;
	// It stays put from here on.
	Best->Mesh->SetSimulatePhysics(false);
	Best->Mesh->SetWorldLocationAndRotation(Floor, FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
}

bool AGTScene::OnTable(const FVector& At) const { const FVector Off = At - TableAt; return FMath::Abs(Off.X) < TableX && FMath::Abs(Off.Y) < TableY && Off.Z > -3.f && Off.Z < 40.f; }

void AGTScene::SetDown(AGTProp* Prop)
{
	if (!Prop || !OnTable(Prop->Mesh->Bounds.Origin)) return;
	if (Beat == EGTBeat::Plates && (Prop->Label == TEXT("PLATE") || Prop->Label == TEXT("BOWL")) && !Served.Contains(Prop) && !Already.Contains(Prop))
	{
		Served.Add(Prop);
		if (Served.Num() == 1) { Say(TEXT("M02b")); Objective(TEXT("ONE MORE PLATE")); }
		else Go(EGTBeat::Pencil);
	}
	if (Beat == EGTBeat::Pencil && Prop->Label == TEXT("PENCIL"))
	{
		Prop->bWanted = false;
		Say(TEXT("L04"));
		if (AGTPerson* Lily = Person(EGTWho::Lily)) Lily->Act(TEXT("TableDraw"));
		Objective(TEXT(""));
		Cue(Time + 4.f, [this] { Go(EGTBeat::Book); });
	}
}

void AGTScene::Read(AGTProp* Prop, bool bOpen)
{
	if (Beat != EGTBeat::Book) return;
	if (bOpen) { bBookOpened = true; Quiet = 0.f; return; }
	if (!bBookOpened) return;
	const float T = Line(Time + 0.5f, TEXT("L06"));
	Cue(T + 1.5f, [this] { Go(EGTBeat::Broadcast); });
}

void AGTScene::Idle(float DeltaTime)
{
	// When nothing has been said for a while, someone says something.
	if (Speaking || Beat < EGTBeat::Plates || Beat > EGTBeat::Book) { Quiet = 0.f; return; }
	if ((Quiet += DeltaTime) < 17.f || Small > 2) return;
	const AGTCharacter* Him = Player();
	if (Him && Him->IsReading()) return;
	const int32 Which = Small++;
	if (Which == 0) Line(Time, TEXT("M05"));
	else if (Which == 1) Line(Line(Time, TEXT("L07")) + 0.7f, TEXT("E05"));
	else Line(Time, TEXT("M06"));
}

void AGTScene::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Black = FMath::FInterpConstantTo(Black, BlackWant, DeltaTime, BlackRate);
	if (Beat == EGTBeat::Off) return;
	Time += DeltaTime;
	// He took the pencil back from the floor.
	if (Beat == EGTBeat::Pencil && !bFound)
	{
		const AGTCharacter* Him = Player();
		const AGTProp* Has = Him ? Him->GetHeld() : nullptr;
		if (Has && Has->Label == TEXT("PENCIL")) { bFound = true; Say(TEXT("E04")); Objective(TEXT("PUT IT ON THE TABLE")); }
	}
	if (WalkTo)
	{
		AGTCharacter* Him = Player();
		const FVector Way = Him ? (*WalkTo - Him->GetActorLocation()) * FVector(1, 1, 0) : FVector::ZeroVector;
		if (Way.Size() < 12.f) WalkTo.Reset();
		else Him->AddMovementInput(Way.GetSafeNormal(), FMath::Clamp(Way.Size() / 60.f, 0.35f, 0.6f));
	}
	// Holding space skips the cinematic.
	if (Beat == EGTBeat::Intro)
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		SkipHeld = PC && PC->IsInputKeyDown(EKeys::SpaceBar) ? SkipHeld + DeltaTime : 0.f;
		if (SkipHeld > 0.8f) { Black = 1.f; Go(EGTBeat::Plates); return; }
	}
	for (int32 i = 0; i < Cues.Num(); ++i)
	{
		if (Cues[i].At > Time) continue;
		const TFunction<void()> Do = Cues[i].Do;
		const EGTBeat Was = Beat;
		Cues.RemoveAt(i--);
		Do();
		if (Beat != Was) break;
	}
	TickVoice();
	TickShots();
	Idle(DeltaTime);
}

bool AGTScene::DrawOver(UCanvas* Canvas)
{
	if (Beat == EGTBeat::Off) return false;
	if (Black > 0.f)
	{
		FCanvasTileItem Dark(FVector2D::ZeroVector, FVector2D(Canvas->SizeX, Canvas->SizeY), FLinearColor(0, 0, 0, Black));
		Dark.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Dark);
	}
	if (Beat == EGTBeat::Intro)
	{
		if (Time < MemoryFrom) GTScreens::DrawChip(Canvas, EGTChip::Boot, Time);
		else if (Time < MemoryFrom + GTScreens::MemorySeconds(Memory)) GTScreens::DrawChip(Canvas, EGTChip::Memory, Time - MemoryFrom, Memory);
		else if (NoticeAt > 0.f && Time > NoticeAt && Time < NoticeAt + GTScreens::NoticeSeconds) GTScreens::DrawChip(Canvas, EGTChip::Notice, Time - NoticeAt);
	}
	if (Beat == EGTBeat::Nine && BreachAt > 0.f && Time > BreachAt) GTScreens::DrawChip(Canvas, EGTChip::Breach, Time - BreachAt, Intruder);
	if (Beat == EGTBeat::End && Time > 1.5f) GTScreens::DrawTitle(Canvas, Time - 1.5f);
	return Beat == EGTBeat::Intro || Beat == EGTBeat::Nine || Beat == EGTBeat::End;
}
