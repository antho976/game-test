#include "GTFace.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"

namespace
{
	// Curves of the face rig, by their short names.
	FName Curve(const TCHAR* Short) { return FName(*(FString(TEXT("CTRL_expressions_")) + Short)); }
	struct FWear { const TCHAR* Name; float Amount; bool bBoth; };
	const TArray<FWear>& Written(int32 Mood)
	{
		static const TArray<FWear> All[6] = {
			// Calm: nobody's face is ever quite empty.
			{ { TEXT("browDown"), 0.06f, true }, { TEXT("eyeSquintInner"), 0.08f, true }, { TEXT("mouthLipsPress"), 0.05f, true } },
			{ { TEXT("mouthCornerPull"), 0.26f, true }, { TEXT("eyeCheekRaise"), 0.22f, true }, { TEXT("mouthDimple"), 0.10f, true }, { TEXT("eyeSquintInner"), 0.12f, true }, { TEXT("browRaiseOuter"), 0.08f, true } },
			{ { TEXT("browRaiseIn"), 0.42f, true }, { TEXT("browLateral"), 0.22f, true }, { TEXT("mouthCornerDepress"), 0.22f, true }, { TEXT("eyeRelax"), 0.25f, true }, { TEXT("mouthLipsPress"), 0.10f, true } },
			{ { TEXT("browDown"), 0.42f, true }, { TEXT("browLateral"), 0.35f, true }, { TEXT("eyeSquintInner"), 0.32f, true }, { TEXT("mouthLipsPress"), 0.28f, true }, { TEXT("jawClench"), 0.4f, true }, { TEXT("noseNostrilDilate"), 0.2f, true } },
			{ { TEXT("browRaiseIn"), 0.62f, true }, { TEXT("browRaiseOuter"), 0.30f, true }, { TEXT("browLateral"), 0.35f, true }, { TEXT("eyeWiden"), 0.55f, true }, { TEXT("mouthStretch"), 0.24f, true }, { TEXT("jawOpen"), 0.11f, false }, { TEXT("noseNostrilDilate"), 0.3f, true } },
			// Blank: nobody is holding it up.
			{ { TEXT("eyeWiden"), 0.10f, true }, { TEXT("jawOpen"), 0.02f, false } } };
		return All[Mood];
	}
	/** The same with the full names of the curves, left and right apart. Made once. */
	const TArray<TPair<FName, float>>& Expression(int32 Mood)
	{
		static const TArray<TArray<TPair<FName, float>>> All = []
		{
			TArray<TArray<TPair<FName, float>>> Out;
			Out.SetNum(6);
			for (int32 m = 0; m < 6; ++m) for (const FWear& One : Written(m))
			{
				if (!One.bBoth) { Out[m].Emplace(Curve(One.Name), One.Amount); continue; }
				for (const TCHAR* Side : { TEXT("L"), TEXT("R") }) Out[m].Emplace(Curve(*(FString(One.Name) + Side)), One.Amount);
			}
			return Out;
		}();
		return All[Mood];
	}
}

void FAnimNode_GTFace::Evaluate_AnyThread(FPoseContext& Output)
{
	Body.Evaluate(Output);
	auto Add = [&Output](FName Name, float Value) { if (Value > 0.f) Output.Curve.Set(Name, FMath::Min(1.f, Output.Curve.Get(Name) + Value)); };
	// The resting expression gives way to the line, but not all of it: the mood stays in the brows.
	for (const TPair<FName, float>& One : Rest) Add(One.Key, One.Value * (1.f - 0.8f * LineAlpha));
	if (Line && LineAlpha > ZERO_ANIMWEIGHT_THRESH)
	{
		FBlendedCurve Said;
		Said.InitFrom(Output.Curve);
		Line->EvaluateCurveData(Said, FAnimExtractContext(double(LineTime)));
		Said.ForEachElement([&](const UE::Anim::FCurveElement& E)
		{
			const bool* Known = Takes.Find(E.Name);
			if (!Known)
			{
				// The head moves with the body's neck, and the eyes are looked after below.
				const FString Name = E.Name.ToString();
				Known = &Takes.Add(E.Name, Name.StartsWith(TEXT("CTRL_expressions_")) && !Name.Contains(TEXT("eyeLook")) && !Name.Contains(TEXT("eyeBlink")));
			}
			if (*Known) Add(E.Name, E.Value * LineAlpha);
		});
	}
	static const FName BlinkL = Curve(TEXT("eyeBlinkL")), BlinkR = Curve(TEXT("eyeBlinkR")), DownLidL = Curve(TEXT("eyeLidPressL")), DownLidR = Curve(TEXT("eyeLidPressR"));
	// Upper lids follow the eyes down.
	const float Lid = FMath::Clamp(FMath::Max(Blink, FMath::Max(0.f, -Eyes.Y) * 0.45f), 0.f, 1.f);
	Output.Curve.Set(BlinkL, Lid); Output.Curve.Set(BlinkR, Lid);
	static const FName Looks[4][2] = { { Curve(TEXT("eyeLookLeftL")), Curve(TEXT("eyeLookLeftR")) }, { Curve(TEXT("eyeLookRightL")), Curve(TEXT("eyeLookRightR")) }, { Curve(TEXT("eyeLookUpL")), Curve(TEXT("eyeLookUpR")) }, { Curve(TEXT("eyeLookDownL")), Curve(TEXT("eyeLookDownR")) } };
	const float Amount[4] = { -Eyes.X, Eyes.X, Eyes.Y, -Eyes.Y };
	for (int32 i = 0; i < 4; ++i) for (const FName& Name : Looks[i]) Output.Curve.Set(Name, FMath::Clamp(Amount[i], 0.f, 1.f));
}

FGTFaceProxy::FGTFaceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance)
{
	Copy.bUseAttachedParent = true;
	Copy.bCopyCurves = true;
	Copy.bUseMeshPose = false;
	Face.Body.SetLinkNode(&Copy);
}

void FGTFaceProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	const UGTFaceInstance* Owner = CastChecked<UGTFaceInstance>(Instance);
	Face.Line = Owner->Line;
	Face.LineTime = Owner->LineTime;
	Face.LineAlpha = Owner->LineAlpha;
	Face.Blink = Owner->Blink;
	Face.Eyes = Owner->Eyes;
	Face.Rest.Reset();
	for (int32 m = 0; m < 6; ++m)
	{
		if (Owner->Wear[m] < 0.01f) continue;
		for (const TPair<FName, float>& One : Expression(m)) Face.Rest.Emplace(One.Key, One.Value * Owner->Wear[m]);
	}
}

void UGTFaceInstance::Say(const TCHAR* Id)
{
	const FString Name = FString::Printf(TEXT("F_%s"), Id);
	UAnimSequence* Next = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Voice/Faces/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn);
	LineWant = Next ? 1.f : 0.f;
	if (Next) { Line = Next; LineTime = 0.f; }
}

void UGTFaceInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	// The line.
	if (Line && (LineTime += DeltaSeconds) > Line->GetPlayLength()) LineWant = 0.f;
	LineAlpha = FMath::FInterpConstantTo(LineAlpha, LineWant, DeltaSeconds, LineWant > 0.f ? 9.f : 4.f);
	FVector3f Want = FVector3f::ZeroVector;
	if (Line && LineAlpha > 0.f)
	{
		const FAnimExtractContext At(double(FMath::Min(LineTime, Line->GetPlayLength())));
		static const FName Yaw(TEXT("HeadYaw")), Pitch(TEXT("HeadPitch")), Roll(TEXT("HeadRoll"));
		Want = FVector3f(Line->EvaluateCurveData(Yaw, At), Line->EvaluateCurveData(Pitch, At), Line->EvaluateCurveData(Roll, At)) * LineAlpha;
	}
	Nod = Want;
	for (int32 m = 0; m < 6; ++m) Wear[m] = FMath::FInterpTo(Wear[m], m == int32(Mood) ? 1.f : 0.f, DeltaSeconds, 3.5f);

	// Blinks come every few seconds, sometimes two in a row, and more often when afraid.
	BlinkAge += DeltaSeconds;
	if (Mood != EGTMood::Blank && (BlinkIn -= DeltaSeconds) < 0.f)
	{
		BlinkAge = 0.f;
		BlinkIn = FMath::FRand() < 0.18f ? 0.28f : FMath::FRandRange(Mood == EGTMood::Afraid ? 1.2f : 2.2f, Mood == EGTMood::Afraid ? 3.f : 6.f);
	}
	Blink = BlinkAge < 0.07f ? BlinkAge / 0.07f : FMath::Clamp(1.f - (BlinkAge - 0.10f) / 0.13f, 0.f, 1.f);

	// Eyes jump, they do not glide. Between jumps they hold still.
	if (Mood == EGTMood::Blank) Dart = FVector2f::ZeroVector;
	else if ((DartIn -= DeltaSeconds) < 0.f)
	{
		const float Wide = LookAt ? 0.035f : 0.12f;
		Dart = FVector2f(FMath::FRandRange(-Wide, Wide), FMath::FRandRange(-Wide, Wide) * 0.6f);
		DartIn = FMath::FRandRange(0.35f, LookAt ? 1.4f : 2.6f);
	}
	FVector2f To = Dart;
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	if (LookAt && Mesh && Mesh->DoesSocketExist(TEXT("head")) && Mesh->DoesSocketExist(TEXT("FACIAL_L_Eye")))
	{
		const FVector L = Mesh->GetSocketLocation(TEXT("FACIAL_L_Eye")), R = Mesh->GetSocketLocation(TEXT("FACIAL_R_Eye"));
		const FTransform Head = Mesh->GetSocketTransform(TEXT("head"));
		// The head's own axes, from the eyes: right is from the left eye to the right one, up runs along the head bone.
		const FVector Right = (R - L).GetSafeNormal(), Up = (Head.GetUnitAxis(EAxis::X) - Right * (Head.GetUnitAxis(EAxis::X) | Right)).GetSafeNormal();
		FVector Ahead = Right ^ Up;
		const FVector Way = (*LookAt - (L + R) * 0.5).GetSafeNormal();
		// The eye bones sit in front of the head bone, which says which way is ahead.
		if ((Ahead | ((L + R) * 0.5 - Head.GetLocation())) < 0.f) Ahead = -Ahead;
		const float Side = FMath::RadiansToDegrees(FMath::Atan2(Way | Right, Way | Ahead)), Rise = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(Way | Up), -1.f, 1.f)));
		To += FVector2f(FMath::Clamp(Side / 42.f, -0.8f, 0.8f), FMath::Clamp(Rise / 34.f, -0.7f, 0.6f));
	}
	Eyes = FVector2f(FMath::Vector2DInterpTo(FVector2D(Eyes), FVector2D(To), DeltaSeconds, 26.f));
}
