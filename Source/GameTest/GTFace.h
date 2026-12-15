#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNodes/AnimNode_CopyPoseFromMesh.h"
#include "GTFace.generated.h"

class UAnimSequence;

/** A face rides on the body's neck and adds its own expression: what it says, where it looks, when it blinks. */
USTRUCT(BlueprintInternalUseOnly)
struct FAnimNode_GTFace : public FAnimNode_Base
{
	GENERATED_BODY()

	UPROPERTY() FPoseLink Body;
	UPROPERTY() TObjectPtr<UAnimSequence> Line;
	float LineTime = 0.f, LineAlpha = 0.f, Blink = 0.f;
	/** -1 to 1: right and up are positive. */
	FVector2f Eyes = FVector2f::ZeroVector;
	/** The expression it wears when it is not talking. */
	TArray<TPair<FName, float>> Rest;
	/** Which curves of a line the face takes from it, and how. Worked out once for each name: there are some 200, and every face goes through them every frame. */
	enum class ETake : uint8 { No, Whole, Mouth, Teeth, Upper };
	TMap<FName, ETake> Takes;
	/** Where the upper face stands on average during this line. */
	TMap<FName, float> Level;
	static ETake TakeOf(const FString& Name);

	virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override { Body.Initialize(Context); }
	virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override { Body.CacheBones(Context); }
	virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override { Body.Update(Context); }
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;
};

struct FGTFaceProxy : public FAnimInstanceProxy
{
	FGTFaceProxy(UAnimInstance* Instance);
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Face; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& Out) override { Out.Append({ &Face, &Copy }); }
	FAnimNode_CopyPoseFromMesh Copy;
	FAnimNode_GTFace Face;
};

UENUM(BlueprintType)
enum class EGTMood : uint8 { Calm, Warm, Sad, Tense, Afraid, Blank };

UCLASS()
class UGTFaceInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Says a recorded line: /Game/Voice/Faces/F_<Id>. */
	void Say(const TCHAR* Id);
	void Hush() { LineWant = 0.f; }
	UPROPERTY(BlueprintReadWrite, Category = "GameTest") EGTMood Mood = EGTMood::Calm;
	/** What the eyes are on, in the world. Unset looks straight ahead and around a little. */
	TOptional<FVector> LookAt;
	/** How the line moves the head: yaw, pitch and roll in degrees. The body's neck does the moving. */
	FVector3f Nod = FVector3f::ZeroVector;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY() TObjectPtr<UAnimSequence> Line;
	float LineTime = 0.f, LineAlpha = 0.f, LineWant = 0.f, Blink = 0.f;
	TMap<FName, float> Level;
	FVector2f Eyes = FVector2f::ZeroVector;
	float Wear[6] = { 1.f, 0.f, 0.f, 0.f, 0.f, 0.f };

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGTFaceProxy(this); }

private:
	float BlinkIn = 1.5f, BlinkAge = 9.f, DartIn = 0.f;
	FVector2f Dart = FVector2f::ZeroVector;
	/** Eyes that leave the other's face for a moment, and how the head is held on average in this line. */
	FVector2f Aside = FVector2f::ZeroVector;
	float AsideFor = 0.f, AsideIn = 2.f;
	FVector3f NodLevel = FVector3f::ZeroVector;
};
