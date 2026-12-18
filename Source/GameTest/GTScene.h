#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GTScreensDraw.h"
#include "GTSets.h"
#include "GTScene.generated.h"

class AGTCharacter;
class AGTProp;
class AGTExtra;
class UAudioComponent;
class UCanvas;
class UGroomComponent;

/** One spoken line: what is said, how long it lasts, and how loud it is 30 times a second. */
struct FGTLine
{
	const TCHAR* Id;
	const TCHAR* Who;
	const TCHAR* Name;
	const TCHAR* Text;
	float Seconds;
	const char* Curve;
	/** 0 to 1 at a time into the line. */
	float Loudness(float Time) const;
	static const FGTLine* Find(const TCHAR* Id);
};

UENUM(BlueprintType)
enum class EGTWho : uint8 { Mara, Lily };

/** Someone who acts in a scene: stands or sits where she is put, plays clips, looks at things and talks. */
UCLASS()
class AGTPerson : public ACharacter
{
	GENERATED_BODY()
public:
	AGTPerson();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GameTest") EGTWho Who = EGTWho::Mara;

	/** A clip from her Acts folder. Loops until the next one. StartAt is in seconds. */
	/** A loop is what she goes back to after the clips that play once. With nothing to go back to, she holds the last pose. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Act(const FString& Clip, bool bLoop = true, float BlendIn = 0.35f, float Rate = 1.f);
	void StopDoing() { Doing.Reset(); }
	/** Looks at a thing with her head only. Null goes back to the clip. */
	void LookAt(AActor* What) { Look = What; }
	/** Nothing moves any more: not her chest, not her eyes. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Freeze(bool bOn);
	/** Where her voice comes from. */
	FVector Mouth() const;
	/** Opens the mouth, 0 to 1. Set every frame by whoever plays the line. */
	float Talk = 0.f;
	/** The light on her chip. */
	void SetChip(const FLinearColor& Colour, float Power);
	/** Read by the animation: degrees the head turns. */
	FVector2D HeadTurn() const;
	/** Her face: what it says and how she feels. */
	class UGTFaceInstance* Mien() const;
	/** Between someone's eyes, for others to look at. */
	static FVector EyesOf(const AActor* Who);
	/** Further than a neck should go. */
	float WrongTurn = 0.f;

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	void Build();
	UPROPERTY() TArray<TObjectPtr<UPrimitiveComponent>> Parts;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Face;
	/** In her right hand while she works: Mara's spoon, Lily's pencil. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Held;
	TWeakObjectPtr<AActor> Look;
	bool bFrozen = false;
	FString Doing;
};

UENUM(BlueprintType)
enum class EGTBeat : uint8 { Off, Boot, Window, Trench, Breath, Dugout, Gate, Kitchen, Table, Dinner, Nine, Wake, Pack, Street, End };

/** Runs the opening, from the window to the title. See planning/opening-script-2.md. */
UCLASS()
class AGTScene : public AActor
{
	GENERATED_BODY()
	friend class UGTRobot;
public:
	AGTScene();
	static AGTScene* Get(const UObject* Context);

	UPROPERTY(BlueprintReadOnly, Category = "GameTest") EGTBeat Beat = EGTBeat::Off;
	/** Seconds into the beat. */
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Time = 0.f;
	/** Jumps to a beat, for tests and for skipping. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Go(EGTBeat Next);
	UFUNCTION(BlueprintCallable, Category = "GameTest") AGTPerson* Person(EGTWho Who) const;
	/** Jumps ahead inside a beat, for tests. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Seek(float To);
	/** A spot of the scene was used. */
	void Used(FName Spot);
	/** The camera shakes: 1 is a shell beside him. */
	void Shake(float Power);

	/** Drawn over the game. True hides the rest of the display. */
	bool DrawOver(UCanvas* Canvas);
	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	struct FCue { float At; TFunction<void()> Do; };
	/** Positions are in the world, in cm. Stop is how open the lens is: 0 keeps everything sharp. */
	struct FShot { float From, To; FVector EyeA, EyeB, LookA, LookB; float FovA, FovB; float Ease = 1.f; float Hand = 0.35f; float Stops = 0.f; float Blur = 0.f; TFunction<void(FVector&, FVector&)> Follow; /** In the same frame as the cut to it: a light that moves a frame earlier darkens the last picture. */ TFunction<void()> OnCut; };
	/** gt.PoseLog: a line per person and frame, with the places of the bones that people look at. */
	void LogPoses();
	/** Bodies stand as much higher as their soles are thick. At the table that lifts the hands off the wood, so they are let down while they sit. */
	void LetDown();
	TArray<TPair<TWeakObjectPtr<USceneComponent>, double>> Lowered;
	TUniquePtr<FArchive> PoseFile;

	void Cue(float At, TFunction<void()> Do) { Cues.Add({ At, MoveTemp(Do) }); }
	/** Says a line at a moment in this beat. Returns when it is over. */
	float Line(float At, const TCHAR* Id);
	void Say(const TCHAR* Id);
	void Objective(const TCHAR* Text);
	void Sound(float At, const TCHAR* Name, float Volume = 1.f, float Pitch = 1.f);
	/** Plays one of his clips and then goes back to a loop. Length is how long the clip lasts. */
	void HisAct(float At, const TCHAR* Clip, float Length, const TCHAR* Then, float BlendIn = 0.25f);
	/** White or black over everything, gone again after Fade seconds. */
	void Wash(float At, const FLinearColor& Colour, float Fade);
	void Place(EGTPlace Where);
	/** Stands him somewhere, facing Yaw. */
	void Put(const FVector& Feet, float Yaw, bool bDirected);
	void Bolt(float At, float Power);

	void StartWindow();
	void StartTrench();
	void StartBreath();
	void StartDugout();
	void StartGate();
	void PullLever();
	void StartKitchen();
	void StartTable();
	void StartDinner();
	void StartNine();
	void LetGo();
	void StartWake();
	void StartPack();
	void StartStreet();
	void Radio();

	void TickShots();
	void TickVoice();
	void TickTrench();
	void TickGate(float DeltaTime);
	void TickTable();
	void TickDinner();
	void TickNine(float DeltaTime);
	void TickStreet();
	void TickWalk(float DeltaTime);
	void TickHands();
	void WearNecklace();
	/** For a shot that keeps him in the picture: its look points count from this bone of his. */
	TFunction<void(FVector&, FVector&)> OnHim(FName Bone = TEXT("head")) const;
	/** A little soft light on a face, until the place changes. None with 0 candela. */
	void Fill(const FVector& From, const FVector& To, float Candela, float Kelvin = 3000.f);
	/** A last step, so that his hands meet what he works on: Ahead cm in front of his chest, which in his stance looks 25 degrees to the right. */
	void StepTo(const FVector& What, float Ahead, TOptional<float> Facing = {});
	void TickStep();
	void SetDown(AGTProp* Prop);
	bool Stow(AGTProp* Prop);
	void Count();
	void SeatEveryone();
	void ClearTable();
	bool OnTable(const FVector& At) const;
	/** Stands the nearest free chair at a place at the table, whatever the player did with it. */
	void Chair(const FVector& At, float Yaw);
	AGTCharacter* Player() const;
	AGTExtra* Extra(const FVector& Feet, float Yaw, bool bSoldier, bool bPack = false);
	AActor* Named(const TCHAR* Tag, EGTPlace Where) const;
	class AStaticMeshActor* Thing(const TCHAR* Mesh, const FVector& At, float Yaw = 0.f, const TCHAR* Set = TEXT("Home"));
	/** The film records its own sound, in step with its pictures. */
	bool bRecords = false;
	bool bFilm = false;

	UPROPERTY() TArray<TObjectPtr<AGTPerson>> People;
	UPROPERTY() TArray<TObjectPtr<AGTExtra>> Extras;
	/** Things the scene put there itself: gone with the beat. */
	UPROPERTY() TArray<TObjectPtr<AActor>> Set;
	UPROPERTY() TObjectPtr<UAudioComponent> Voice;
	UPROPERTY() TObjectPtr<UAudioComponent> Bed;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Lightning;
	UPROPERTY() TObjectPtr<AActor> Gate;
	UPROPERTY() TObjectPtr<AActor> Lever;
	UPROPERTY() TObjectPtr<AActor> Knife;
	UPROPERTY() TObjectPtr<AActor> Page;
	UPROPERTY() TObjectPtr<AActor> Bottle;
	UPROPERTY() TArray<TObjectPtr<AActor>> Spoons;
	UPROPERTY() TArray<TObjectPtr<AActor>> Bowls;
	UPROPERTY() TArray<TObjectPtr<AActor>> Necklace;
	/** The same one round his neck: chain, locket and lid. */
	UPROPERTY() TArray<TObjectPtr<AActor>> Worn;
	/** On its way from his hand into the bag. */
	UPROPERTY() TObjectPtr<AGTProp> Stowing;
	/** What he is packing is in the bag and out of sight. */
	void Packs();
	UPROPERTY() TObjectPtr<AActor> Map;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Mist;
	/** See Fill. */
	UPROPERTY() TObjectPtr<class URectLightComponent> Bounce;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> MistLook;
	FGTPlaces Places;
	TArray<FCue> Cues;
	TArray<FShot> Shots;
	float ShotFrom = -1.f;
	/** Where he walks or runs in a scene, one point after the other. */
	TArray<FVector> Walk;
	/** What he turns to when he stands still in the film. */
	TOptional<FVector> Gaze;
	bool bRun = false, bTurnView = true;
	const FGTLine* Speaking = nullptr;
	UPROPERTY() TObjectPtr<AActor> Speaker;
	float SpeakingFor = 0.f, SinceLine = 0.f;
	float Black = 0.f, BlackWant = 0.f, BlackRate = 1.f;
	FLinearColor WashColour = FLinearColor::White;
	float WashAlpha = 0.f, WashRate = 1.f;
	float BoltPower = 0.f, SkipHeld = 0.f, Asked = 0.f;
	float BreachAt = -1.f;
	/** The trench: how far he has got. The gate: when the lever came down. Nine: how open the hand is. */
	int32 Reached = 0;
	float PulledAt = -1.f, Force = 0.f, DroppedAt = -1.f, RadioAt = -1.f;
	FTransform GateOpen, LeverUp, MapOnWall;
	FVector StepFrom = FVector::ZeroVector, StepEnd = FVector::ZeroVector;
	float StepYawFrom = 0.f, StepYaw = 0.f, StepAt = -1.f, StowAt = -1.f, MapAt = -1.f;
	int32 Plates = 0, Glasses = 0, Packed = 0;
	int32 NeedPlates = 3, NeedGlasses = 2;
	bool bGlassesAsked = false, bAired = false, bHasMap = false, bHeld = false;
	float AiredUntil = -1.f, BookFrom = -1.f, BookHis = -1.f, LocketShut = -1.f;
	/** The bowls are empty and the spoons stand in them. */
	bool bEaten = false;
	/** After the meal: empty bowls, and the knife within his reach. */
	void AfterMeal();
	FVector KnifeDrop = FVector::ZeroVector, KnifeSpeed = FVector::ZeroVector;
	TSet<TWeakObjectPtr<AGTProp>> Served;
};
