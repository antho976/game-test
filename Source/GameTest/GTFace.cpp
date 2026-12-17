#include "GTFace.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarFace(TEXT("gt.Face"), 1, TEXT("1: a line moves the brows instead of holding them up, the mouth works less, and eyes leave the other's face now and then. 0: as the speech tool made it."));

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

FAnimNode_GTFace::ETake FAnimNode_GTFace::TakeOf(const FString& Name)
{
	// The head moves with the body's neck, and the eyes are looked after by the instance.
	if (!Name.StartsWith(TEXT("CTRL_expressions_")) || Name.Contains(TEXT("eyeLook")) || Name.Contains(TEXT("eyeBlink"))) return ETake::No;
	for (const TCHAR* Part : { TEXT("_brow"), TEXT("eyeWiden"), TEXT("eyeSquint"), TEXT("eyeCheek"), TEXT("eyeRelax"), TEXT("noseNostril"), TEXT("noseWrinkle") }) if (Name.Contains(Part)) return ETake::Upper;
	for (const TCHAR* Part : { TEXT("mouthStretch"), TEXT("mouthUpperLipRaise"), TEXT("mouthLowerLipDepress") }) if (Name.Contains(Part)) return ETake::Teeth;
	// Not the ones that close the lips: without them there is no b, m or p.
	for (const TCHAR* Part : { TEXT("jawOpen"), TEXT("mouthCorner"), TEXT("mouthSharpCorner"), TEXT("mouthDimple"), TEXT("mouthLipsPull") }) if (Name.Contains(Part)) return ETake::Mouth;
	return ETake::Whole;
}

void FAnimNode_GTFace::Evaluate_AnyThread(FPoseContext& Output)
{
	Body.Evaluate(Output);
	auto Add = [&Output](FName Name, float Value) { if (Value > 0.f) Output.Curve.Set(Name, FMath::Min(1.f, Output.Curve.Get(Name) + Value)); };
	// The resting expression gives way to the line, but not all of it: the mood stays in the brows.
	for (const TPair<FName, float>& One : Rest) Add(One.Key, One.Value * (1.f - 0.8f * LineAlpha));
	if (Line && LineAlpha > ZERO_ANIMWEIGHT_THRESH)
	{
		const bool bPlain = CVarFace.GetValueOnAnyThread() == 0;
		FBlendedCurve Said;
		Said.InitFrom(Output.Curve);
		Line->EvaluateCurveData(Said, FAnimExtractContext(double(LineTime)));
		Said.ForEachElement([&](const UE::Anim::FCurveElement& E)
		{
			const ETake* Known = Takes.Find(E.Name);
			if (!Known) Known = &Takes.Add(E.Name, TakeOf(E.Name.ToString()));
			const ETake How = *Known == ETake::No || !bPlain ? *Known : ETake::Whole;
			if (How == ETake::Whole) Add(E.Name, E.Value * LineAlpha);
			// Wide mouths become less wide, small ones stay.
			else if (How == ETake::Mouth) Add(E.Name, E.Value * (1.f - 0.3f * E.Value) * LineAlpha);
			// Both rows of teeth bared is a threat, not a smile.
			else if (How == ETake::Teeth) Add(E.Name, E.Value * (0.72f - 0.22f * E.Value) * LineAlpha);
			else if (How == ETake::Upper)
			{
				// The speech tool holds the brows at the top for a whole line, which looks startled. Their movement stays, most of the holding goes.
				const float* Held = Level.Find(E.Name);
				const float Mean = Held ? *Held : 0.f;
				Add(E.Name, FMath::Clamp(Mean * 0.22f + (E.Value - Mean) * 1.15f, 0.f, 0.8f) * LineAlpha);
			}
		});
		// A smile that stops below the eyes looks false, and so does one under sad brows. The speech tool gives both.
		if (!bPlain)
		{
			static const FName Pull[2] = { Curve(TEXT("mouthCornerPullL")), Curve(TEXT("mouthCornerPullR")) }, Cheek[2] = { Curve(TEXT("eyeCheekRaiseL")), Curve(TEXT("eyeCheekRaiseR")) };
			static const FName Lid[2] = { Curve(TEXT("eyeSquintInnerL")), Curve(TEXT("eyeSquintInnerR")) }, Sad[2] = { Curve(TEXT("browRaiseInL")), Curve(TEXT("browRaiseInR")) };
			const float Smile = 0.5f * (Output.Curve.Get(Pull[0]) + Output.Curve.Get(Pull[1])) * LineAlpha;
			for (int32 s = 0; s < 2; ++s) { Add(Cheek[s], Smile * 0.42f); Add(Lid[s], Smile * 0.12f); Output.Curve.Set(Sad[s], Output.Curve.Get(Sad[s]) * (1.f - 0.65f * Smile)); }
		}
	}
	static const FName BlinkL = Curve(TEXT("eyeBlinkL")), BlinkR = Curve(TEXT("eyeBlinkR")), DownLidL = Curve(TEXT("eyeLidPressL")), DownLidR = Curve(TEXT("eyeLidPressR"));
	// Upper lids follow the eyes down.
	const float Lid = FMath::Clamp(FMath::Max(Blink, /* a head thrown back with eyes on somebody must not close them */ FMath::Min(0.2f, FMath::Max(0.f, -Eyes.Y) * 0.35f)), 0.f, 1.f);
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
	Face.Level = Owner->Level;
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
	if (!Next) return;
	Line = Next;
	LineTime = 0.f;
	// What the line holds all the way through: ten looks a second are enough.
	Level.Reset();
	NodLevel = FVector3f::ZeroVector;
	{
		const float Long = Line->GetPlayLength();
		const int32 Looks = FMath::Max(2, FMath::CeilToInt(Long * 10.f));
		for (int32 i = 0; i < Looks; ++i)
		{
			FMemMark Mark(FMemStack::Get());
			FBlendedCurve Said;
			Line->EvaluateCurveData(Said, FAnimExtractContext(double(Long * (i + 0.5f) / Looks)));
			Said.ForEachElement([&](const UE::Anim::FCurveElement& E) { if (FAnimNode_GTFace::TakeOf(E.Name.ToString()) == FAnimNode_GTFace::ETake::Upper) Level.FindOrAdd(E.Name) += E.Value / Looks; });
			NodLevel += FVector3f(Said.Get(TEXT("HeadYaw")), Said.Get(TEXT("HeadPitch")), Said.Get(TEXT("HeadRoll"))) / float(Looks);
		}
	}
	// Who starts to speak often looks away first, and back when it matters.
	if (LookAt && FMath::FRand() < 0.6f) { AsideFor = FMath::FRandRange(0.4f, 0.8f); Aside = FVector2f(FMath::RandBool() ? 0.3f : -0.3f, FMath::FRandRange(-0.35f, 0.05f)); BlinkIn = FMath::Min(BlinkIn, 0.02f); }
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
	// A head is not held tilted from the first word to the last.
	const bool bPlain = CVarFace.GetValueOnGameThread() == 0;
	if (!bPlain) Want = (Want - NodLevel * LineAlpha) * 0.8f;
	Nod = Want;
	const bool bTalks = LineWant > 0.f;
	for (int32 m = 0; m < 6; ++m) Wear[m] = FMath::FInterpTo(Wear[m], m == int32(Mood) ? 1.f : 0.f, DeltaSeconds, 3.5f);

	// Blinks come every few seconds, sometimes two in a row, and more often when afraid.
	BlinkAge += DeltaSeconds;
	if (Mood != EGTMood::Blank && (BlinkIn -= DeltaSeconds) < 0.f)
	{
		BlinkAge = 0.f;
		BlinkIn = FMath::FRand() < 0.18f ? 0.28f : FMath::FRandRange(Mood == EGTMood::Afraid ? 1.2f : bTalks && !bPlain ? 1.3f : 2.2f, Mood == EGTMood::Afraid ? 3.f : bTalks && !bPlain ? 3.6f : 5.5f);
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
	// Nobody stares at the other without a break, unless afraid: down to the table or past them, less than a second, with a blink on the way.
	if (bPlain || !LookAt || Mood == EGTMood::Blank || Mood == EGTMood::Afraid || Mood == EGTMood::Tense) AsideFor = 0.f;
	else if (AsideFor > 0.f) { if ((AsideFor -= DeltaSeconds) <= 0.f) AsideIn = FMath::FRandRange(1.8f, 4.2f); }
	else if ((AsideIn -= DeltaSeconds) < 0.f)
	{
		AsideFor = FMath::FRandRange(0.35f, 0.9f);
		Aside = FMath::FRand() < 0.55f ? FVector2f(FMath::FRandRange(-0.12f, 0.12f), FMath::FRandRange(-0.45f, -0.28f)) : FVector2f((FMath::RandBool() ? 1.f : -1.f) * FMath::FRandRange(0.2f, 0.35f), FMath::FRandRange(-0.15f, 0.08f));
		if (FMath::FRand() < 0.6f) BlinkIn = 0.f;
	}
	FVector2f To = Dart;
	if (AsideFor > 0.f) To += Aside;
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
