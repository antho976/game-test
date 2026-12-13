#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GTScreensDraw.h"
#include "GTScene.generated.h"

class AGTCharacter;
class AGTProp;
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
	/** Lily's pencil is on the floor, not in her hand. */
	bool bDropped = false;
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
enum class EGTBeat : uint8 { Off, Intro, Plates, Pencil, Book, Broadcast, Nine, End };

/** Runs the opening: the cinematic, the evening and the moment the update lands. See planning/opening-script.md. */
UCLASS()
class AGTScene : public AActor
{
	GENERATED_BODY()
public:
	AGTScene();
	static AGTScene* Get(const UObject* Context);

	UPROPERTY(BlueprintReadOnly, Category = "GameTest") EGTBeat Beat = EGTBeat::Off;
	/** Seconds into the beat. */
	UPROPERTY(BlueprintReadOnly, Category = "GameTest") float Time = 0.f;
	/** Jumps to a beat, for tests and for skipping the cinematic. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Go(EGTBeat Next);
	UFUNCTION(BlueprintCallable, Category = "GameTest") AGTPerson* Person(EGTWho Who) const;
	/** Jumps ahead inside a beat, for tests. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Seek(float To);

	/** Drawn over the game. True hides the rest of the display. */
	bool DrawOver(UCanvas* Canvas);
	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;

private:
	struct FCue { float At; TFunction<void()> Do; };
	struct FShot { float From, To; FVector EyeA, EyeB, LookA, LookB; float FovA, FovB; float Ease; float Hand; float Stops = 0.f; };

	void Cue(float At, TFunction<void()> Do) { Cues.Add({ At, MoveTemp(Do) }); }
	/** Says a line at a moment in this beat. Returns when it is over. */
	float Line(float At, const TCHAR* Id);
	void Say(const TCHAR* Id);
	void Objective(const TCHAR* Text);
	void StartIntro();
	void StartNine();
	void TickShots();
	void TickVoice();
	void Idle(float DeltaTime);
	void SetDown(AGTProp* Prop);
	void Read(AGTProp* Prop, bool bOpen);
	bool OnTable(const FVector& At) const;
	/** Stands the nearest free chair at a place at the table, whatever the player did with it. */
	void Chair(const FVector& At, float Yaw);
	void Address(float At, int32 Speech, const TCHAR* Id);
	AGTCharacter* Player() const;

	UPROPERTY() TArray<TObjectPtr<AGTPerson>> People;
	UPROPERTY() TObjectPtr<UAudioComponent> Voice;
	TArray<FCue> Cues;
	TArray<FShot> Shots;
	float ShotFrom = -1.f;
	bool bLilySits = false;
	/** Where he is walking in a scene. */
	TOptional<FVector> WalkTo;
	const FGTLine* Speaking = nullptr;
	float SpeakingFor = 0.f;
	float Quiet = 0.f;
	float Black = 0.f, BlackWant = 0.f, BlackRate = 1.f;
	float SkipHeld = 0.f;
	/** Lily's recording and the voice in his chip, on the clock of what the chip shows. */
	FGTVoice Memory, Intruder;
	/** When the chip fights back, when the notice shows, and when the last word fell: seconds into the beat, or never. */
	float BreachAt = -1.f, NoticeAt = -1.f, IntroEnd = 74.f;
	int32 Small = 0;
	TArray<TWeakObjectPtr<AGTProp>> Served, Already;
	bool bFound = false, bBookOpened = false;
};
