#include "GTHud.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GTCharacter.h"
#include "GTEnemy.h"
#include "GTHiveSubsystem.h"
#include "GTScene.h"
#include "GTScreens.h"
#include "GTWorld.h"
#include "Engine/Font.h"
#include "Fonts/FontMeasure.h"
#include "Fonts/SlateFontInfo.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/ScopeExit.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	const FLinearColor Ink(0.62f, 0.92f, 0.62f, 0.95f);
	const FLinearColor Dim(0.50f, 0.78f, 0.52f, 0.85f);
	const FLinearColor Alarm(1.f, 0.27f, 0.16f, 1.f);
	constexpr float HudBootSeconds = 2.6f;
	FLinearColor Fade(FLinearColor C, float A) { C.A *= FMath::Clamp(A, 0.f, 1.f); return C; }
}

AGTHud::AGTHud()
{
	static ConstructorHelpers::FObjectFinder<UFont> Font(TEXT("/Engine/EngineFonts/DroidSansMono"));
	Mono = Font.Object;
}

AGTHud* AGTHud::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AGTHud>(PC->GetHUD()) : nullptr;
}

void AGTHud::ShowSubtitle(const FString& Who, const FString& Line, float Seconds)
{
	SubtitleWho = Who;
	SubtitleLine = Line;
	SubtitleFrom = GetWorld()->GetTimeSeconds();
	SubtitleUntil = SubtitleFrom + Seconds;
	SubtitlePages.Reset();
	FString Page, Word;
	for (int32 i = 0; i <= Line.Len(); ++i)
	{
		const bool bEnds = i == Line.Len() || (Line[i] == ' ' && i > 0 && (Line[i - 1] == '.' || Line[i - 1] == '?'));
		if (i < Line.Len()) Word += Line[i];
		if (!bEnds) continue;
		if (!Page.IsEmpty() && Page.Len() + Word.Len() > 92) { SubtitlePages.Add(Page.TrimStartAndEnd()); Page.Reset(); }
		Page += Word;
		Word.Reset();
	}
	SubtitlePages.Add(Page.TrimStartAndEnd());
}

void AGTHud::SetObjective(const FString& New) { Objective = New; ObjectiveSince = GetWorld()->GetTimeSeconds(); }
void AGTHud::Notify(const FString& New) { Notice = New; NoticeUntil = GetWorld()->GetTimeSeconds() + 2.2f; }

void AGTHud::Text(const FString& String, float X, float Y, float Size, const FLinearColor& Color, float AlignX, bool bScramble)
{
	FString Out = String;
	if (bScramble && Glitch > 0.f)
	{
		static const TCHAR Junk[] = TEXT("#%/\\=+*<>01");
		for (TCHAR& C : Out) if (C != ' ' && FMath::FRand() < Glitch * 0.35f) C = Junk[FMath::RandHelper(UE_ARRAY_COUNT(Junk) - 1)];
	}
	const FSlateFontInfo Font(Mono, FMath::Max(6, FMath::RoundToInt(Size * S * 0.85f)));
	FCanvasTextItem Item(FVector2D(X * S, Y * S) + Jitter, FText::FromString(Out), Font, Color);
	Item.EnableShadow(FLinearColor(0, 0, 0, 0.75f * Color.A));
	if (AlignX > 0.f) Item.Position.X -= FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Out, Font).X * AlignX;
	Canvas->DrawItem(Item);
}

void AGTHud::Bar(float X, float Y, float W, float H, float Fraction, const FLinearColor& Color, int32 Segments)
{
	const float Gap = 3.f, Width = (W - Gap * (Segments - 1)) / Segments;
	for (int32 i = 0; i < Segments; ++i)
	{
		const float Fill = FMath::Clamp(Fraction * Segments - i, 0.f, 1.f), At = X + i * (Width + Gap);
		DrawRect(FLinearColor(0, 0, 0, 0.45f), At * S + Jitter.X, Y * S + Jitter.Y, Width * S, H * S);
		DrawRect(Fade(Color, 0.18f), At * S + Jitter.X, Y * S + Jitter.Y, Width * S, H * S);
		if (Fill > 0.f) DrawRect(Color, At * S + Jitter.X, Y * S + Jitter.Y, Width * S * Fill, H * S);
	}
}

void AGTHud::DrawHUD()
{
	Super::DrawHUD();
	const AGTCharacter* Player = Cast<AGTCharacter>(GetOwningPawn());
	if (!Canvas || !Player) return;
	// Laid out on a 1080-high page.
	S = Canvas->SizeY / 1080.f;
	Now = GetWorld()->GetTimeSeconds();

	ON_SCOPE_EXIT { if (GetWorld()->IsPaused()) DrawPause(Player); };
	if (AGTScene* Scene = AGTScene::Get(this); Scene && Scene->DrawOver(Canvas)) { DrawMessages(); return; }

	const bool bDisplayGone = Player->IsHijacked(EGTHijack::Display);
	Glitch = Player->HijackLeft() > 0.f ? 1.f : FMath::Clamp((Player->Strain - 60.f) / 60.f, 0.f, 0.5f);
	if (Now - Player->LastHurtTime < 0.35f) Glitch = FMath::Max(Glitch, 0.6f);
	Jitter = FMath::FRand() < Glitch * 0.4f ? FVector2D(FMath::FRandRange(-9.f, 9.f), FMath::FRandRange(-3.f, 3.f)) * S : FVector2D::ZeroVector;

	const float Hurt = 1.f - FMath::Clamp((Now - Player->LastHurtTime) / 0.6f, 0.f, 1.f);
	if (Hurt > 0.f) DrawRect(FLinearColor(0.5f, 0.02f, 0.f, 0.35f * Hurt), 0, 0, Canvas->SizeX, Canvas->SizeY);
	if (Player->IsHiding())
	{
		// Looking out through the slats.
		for (int32 i = 0; i < 16; ++i) DrawRect(FLinearColor(0, 0, 0, 0.94f), 0, i * 72.f * S, Canvas->SizeX, 34.f * S);
	}
	if (Player->IsDead())
	{
		DrawRect(FLinearColor(0, 0, 0, 0.72f), 0, 0, Canvas->SizeX, Canvas->SizeY);
		Text(TEXT("NO VITAL SIGNS"), Canvas->SizeX / S * 0.5f, 505, 30, Alarm, 0.5f, false);
		return;
	}

	if (const AGTGameMode* Mode = GetWorld()->GetAuthGameMode<AGTGameMode>(); Mode && Mode->FinishedAt >= 0.f) { DrawFinish(Mode); return; }
	DrawMessages();
	// At home, unhurt and with nothing hunting him, the display keeps out of the way.
	const bool bCalm = GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies().IsEmpty() && Player->Health >= 100.f && Player->Strain <= 0.f && !Player->bHasPistol;
	if (bCalm && !bDisplayGone) { DrawPrompt(Player); return; }
	if (Now < HudBootSeconds) { DrawBoot(); return; }
	if (bDisplayGone) { DrawCorruption(Player); return; }
	DrawVitals(Player);
	DrawEnemies(Player);
	DrawReticle(Player);
	DrawPrompt(Player);
	if (Glitch > 0.f) DrawCorruption(Player);
}

void AGTHud::DrawVitals(const AGTCharacter* Player)
{
	const float W = Canvas->SizeX / S;
	const bool bLow = Player->Health <= 35.f;
	const FLinearColor Life = bLow ? Fade(Alarm, 0.6f + 0.4f * FMath::Sin(Now * 7.f)) : Ink;
	Text(TEXT("VITALS"), 60, 954, 16, Dim);
	Bar(60, 984, 260, 12, Player->Health / 100.f, Life, 10);
	if (Player->bSweepEnabled)
	{
		Text(TEXT("CHIP STRAIN"), 60, 1002, 16, Dim);
		Bar(60, 1030, 260, 6, Player->Strain / 100.f, Player->Strain > 66.f ? Alarm : Ink, 1);
	}

	// How visible and how loud he is right now.
	const float Seen = Player->GetVisibility();
	const float Loud = FMath::Clamp(Player->LastNoise / 1100.f, 0.f, 1.f) * FMath::Clamp(1.f - (Now - Player->LastNoiseTime) / 0.7f, 0.f, 1.f);
	Text(TEXT("SEEN"), 350, 954, 16, Dim); Bar(350, 984, 110, 12, Seen, Seen > 0.7f ? Ink : Dim, 4);
	Text(TEXT("HEARD"), 480, 954, 16, Dim); Bar(480, 984, 110, 12, Loud, Loud > 0.7f ? Alarm : Ink, 4);

	if (Player->bHasPistol)
	{
		Text(FString::Printf(TEXT("%d"), Player->Loaded), W - 130, 946, 40, Player->Loaded == 0 ? Alarm : Ink, 1.f);
		Text(FString::Printf(TEXT("/ %d"), Player->Reserve), W - 60, 970, 20, Dim, 1.f);
		if (Player->IsReloading()) Text(TEXT("RELOADING"), W - 60, 922, 14, Ink, 1.f);
	}
	if (Player->Melee != EGTMelee::Fists)
	{
		Text(FString::Printf(TEXT("%s x%d"), Player->Melee == EGTMelee::Pipe ? TEXT("PIPE") : TEXT("KNIFE"), Player->MeleeUses), W - 60, 1014, 18, Ink, 1.f);
	}
}

void AGTHud::DrawReticle(const AGTCharacter* Player)
{
	const float X = Canvas->SizeX * 0.5f, Y = Canvas->SizeY * 0.5f;
	if (Player->bAiming)
	{
		const float Gap = (7.f + Player->GetVelocity().Size2D() * 0.05f + 16.f * FMath::Clamp(1.f - (Now - Player->LastShotTime) / 0.3f, 0.f, 1.f)) * S, L = 9.f * S, T = FMath::Max(1.f, 2.f * S);
		DrawRect(Ink, X - Gap - L, Y - T / 2, L, T); DrawRect(Ink, X + Gap, Y - T / 2, L, T);
		DrawRect(Ink, X - T / 2, Y - Gap - L, T, L); DrawRect(Ink, X - T / 2, Y + Gap, T, L);
	}
	if (Now - Player->LastHitMarkerTime < 0.18f)
	{
		for (int32 i = 0; i < 4; ++i)
		{
			const FVector2D D(i & 1 ? 1 : -1, i & 2 ? 1 : -1);
			DrawLine(X + D.X * 8 * S, Y + D.Y * 8 * S, X + D.X * 17 * S, Y + D.Y * 17 * S, Alarm, 2.f * S);
		}
	}
}

void AGTHud::DrawEnemies(const AGTCharacter* Player)
{
	const APlayerController* PC = GetOwningPlayerController();
	const bool bDeaf = Player->IsHijacked(EGTHijack::Hearing);
	const FVector2D Mid(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.5f);
	for (const AGTEnemy* Enemy : GetWorld()->GetSubsystem<UGTHiveSubsystem>()->GetEnemies())
	{
		if (!IsValid(Enemy) || !Enemy->CanSense()) continue;
		const bool bHunting = Enemy->Awareness == EGTAwareness::Hunting;

		// A mark on a ring around the centre points at anything that is noticing him.
		if (!bDeaf && Enemy->Notice > 0.02f)
		{
			const FVector To = Enemy->GetActorLocation() - Player->GetActorLocation();
			const float Angle = FMath::DegreesToRadians(FRotator::NormalizeAxis(To.Rotation().Yaw - PC->GetControlRotation().Yaw));
			const FLinearColor C = bHunting ? Alarm : Fade(Ink, 0.35f + Enemy->Notice);
			const float R = 190.f * S, Spread = 0.05f + 0.13f * Enemy->Notice;
			FVector2D Last;
			for (int32 i = 0; i <= 8; ++i)
			{
				const float A = Angle + FMath::Lerp(-Spread, Spread, i / 8.f);
				const FVector2D P = Mid + FVector2D(FMath::Sin(A), -FMath::Cos(A)) * R;
				if (i) DrawLine(Last.X, Last.Y, P.X, P.Y, C, (bHunting ? 6.f : 4.f) * S);
				Last = P;
			}
		}

		if (Enemy->RevealedUntil <= Now) continue;
		const FVector At = Enemy->GetActorLocation();
		const FVector Head = Project(At + FVector(0, 0, 95)), Feet = Project(At - FVector(0, 0, 92));
		if (Head.Z <= 0.f || Feet.Z <= 0.f) continue;
		const FLinearColor C = Fade(bHunting ? Alarm : Ink, Enemy->RevealedUntil - Now);
		const float H = Feet.Y - Head.Y, W = H * 0.42f, L = H * 0.16f, X = Head.X - W / 2, Y = Head.Y, T = FMath::Max(1.f, 2.f * S);
		for (int32 i = 0; i < 4; ++i)
		{
			const float CX = i & 1 ? X + W : X, CY = i & 2 ? Y + H : Y, DX = i & 1 ? -L : L, DY = i & 2 ? -L : L;
			DrawLine(CX, CY, CX + DX, CY, C, T); DrawLine(CX, CY, CX, CY + DY, C, T);
		}
		Text(FString::Printf(TEXT("%s %.0fM"), *StaticEnum<EGTEnemyType>()->GetDisplayNameTextByValue(int64(Enemy->Type)).ToString().ToUpper(),
			FVector::Dist(At, Player->GetActorLocation()) / 100.f), Head.X / S, Y / S - 24.f, 12, C, 0.5f);
	}
}

void AGTHud::DrawPrompt(const AGTCharacter* Player)
{
	// The film has nobody to press anything.
	static const IConsoleVariable* Film = IConsoleManager::Get().FindConsoleVariable(TEXT("gt.Film"));
	if (Film && Film->GetInt() > 0) return;
	const float X = Canvas->SizeX / S * 0.5f;
	FString Prompt;
	float Hold = 0.f;
	if (Player->IsReading()) { Text(TEXT("[E] CLOSE"), X, 1040, 15, Fade(Ink, 0.5f), 0.5f); return; }
	if (Player->IsActing() || Player->IsDirected()) return;
	if (Player->IsHiding()) Prompt = TEXT("[E] STEP OUT");
	else if (Player->FindTakedown()) Prompt = TEXT("[E] TAKE DOWN");
	else if (Player->GetHeld())
	{
		Text(TEXT("[E] SET DOWN     [LMB] THROW     [WHEEL] TURN"), X, 1040, 15, Fade(Ink, 0.5f), 0.5f);
		return;
	}
	else if (const AGTInteractable* Item = Player->FindInteractable())
	{
		if (Player->IsGripping()) return;
		Prompt = FString::Printf(TEXT("%s %s"), Item->HoldSeconds > 0.f ? TEXT("HOLD [E]") : TEXT("[E]"), *Item->Prompt(Player));
		if (Item->HoldSeconds > 0.f) Hold = Player->InteractHeld / Item->HoldSeconds;
		// The words sit next to the thing itself.
		FVector2D At;
		if (GetOwningPlayerController()->ProjectWorldLocationToScreen(Item->FocusPoint(), At))
		{
			const float U = FMath::Clamp(float(At.X) / S, 120.f, Canvas->SizeX / S - 360.f), V = FMath::Clamp(float(At.Y) / S, 80.f, Now < SubtitleUntil ? 815.f : 960.f);
			for (const FVector2D& C : { FVector2D(-7, -7), FVector2D(5, -7), FVector2D(-7, 5), FVector2D(5, 5) }) DrawRect(Fade(Ink, 0.8f), (U + C.X) * S, (V + C.Y) * S, 2.5f * S, 2.5f * S);
			Text(Prompt, U + 20.f, V - 11.f, 16, Ink);
			if (Hold > 0.f) Bar(U + 20.f, V + 14.f, 150, 5, Hold, Ink, 1);
			return;
		}
	}
	if (Prompt.IsEmpty()) return;
	Text(Prompt, X, 700, 20, Ink, 0.5f);
	if (Hold > 0.f) Bar(X - 110, 734, 220, 7, Hold, Ink, 1);
}

void AGTHud::DrawPause(const AGTCharacter* Player)
{
	Jitter = FVector2D::ZeroVector;
	DrawRect(FLinearColor(0, 0, 0, 0.66f), 0, 0, Canvas->SizeX, Canvas->SizeY);
	Text(TEXT("PAUSED"), 160, 400, 34, Ink, 0.f, false);
	const FString Rows[AGTCharacter::PauseRows] = { TEXT("CONTINUE"), FString::Printf(TEXT("LOOK SPEED   < %.1f >"), Player->LookSpeed), Player->bSureToQuit ? TEXT("QUIT   NOTHING IS SAVED. AGAIN TO QUIT") : TEXT("QUIT") };
	for (int32 i = 0; i < AGTCharacter::PauseRows; ++i)
	{
		const bool bOn = i == Player->PauseRow;
		Text((bOn ? TEXT("> ") : TEXT("  ")) + Rows[i], 160, 480 + i * 44, 22, bOn ? (Player->bSureToQuit ? Alarm : Ink) : Dim, 0.f, false);
	}
}

void AGTHud::DrawFinish(const AGTGameMode* Mode)
{
	const float T = Now - Mode->FinishedAt;
	DrawRect(FLinearColor(0, 0, 0, 0.94f * FMath::SmoothStep(0.f, 1.6f, T)), 0, 0, Canvas->SizeX, Canvas->SizeY);
	const int32 Took = FMath::RoundToInt(Mode->FinishedAt);
	const FString Rows[] = { TEXT("METRO REACHED"), FString::Printf(TEXT("TIME ........ %d:%02d"), Took / 60, Took % 60), FString::Printf(TEXT("DEATHS ...... %d"), Mode->Deaths), FString::Printf(TEXT("ROUNDS ...... %d"), Mode->Fired), FString::Printf(TEXT("TAKEN DOWN .. %d"), Mode->Killed()), TEXT("[F5] AGAIN") };
	for (int32 i = 0; i < int32(UE_ARRAY_COUNT(Rows)); ++i)
		if (T > 1.4f + i * 0.35f) Text(Rows[i], 160, 400 + i * 44 + (i > 0 ? 24 : 0) + (i == 5 ? 30 : 0), i == 0 ? 34 : 22, i == 5 ? Dim : Ink, 0.f, false);
}

void AGTHud::DrawMessages()
{
	const float X = Canvas->SizeX / S * 0.5f;
	const AGTCharacter* Reader = Cast<AGTCharacter>(GetOwningPawn());
	if (!Objective.IsEmpty() && Now > HudBootSeconds && !(Reader && Reader->IsReading()))
	{
		// Types itself out.
		const int32 Shown = FMath::Clamp(int32((Now - FMath::Max(ObjectiveSince, HudBootSeconds)) * 45.f), 0, Objective.Len());
		if (!Objective.IsEmpty()) Text(TEXT("> ") + Objective.Left(Shown), 60, 56, 18, Ink);
	}
	if (Now < NoticeUntil) Text(Notice, X, 300, 22, Fade(Ink, NoticeUntil - Now), 0.5f);
	if (Now < SubtitleUntil)
	{
		// The half second at the end is silence.
		const float Whole = FMath::Max(1.f, float(SubtitleLine.Len())), Voice = FMath::Max(0.1f, SubtitleUntil - SubtitleFrom - 0.5f);
		float From = SubtitleFrom;
		for (int32 i = 0; i < SubtitlePages.Num(); ++i)
		{
			const float To = i == SubtitlePages.Num() - 1 ? SubtitleUntil : From + Voice * SubtitlePages[i].Len() / Whole;
			if (Now < To) { GTScreens::DrawSubtitle(Canvas, SubtitleWho, SubtitlePages[i], Now - From, To - From); break; }
			From = To;
		}
	}
}

void AGTHud::DrawBoot()
{
	static const TCHAR* const Lines[] = { TEXT("FIELD UNIT  REV 2.1"), TEXT("MEMORY ........ OK"), TEXT("LINK .......... NONE"), TEXT("UPDATE ........ REFUSED"), TEXT("READY") };
	const int32 Count = FMath::Min<int32>(UE_ARRAY_COUNT(Lines), int32(Now / 0.42f));
	for (int32 i = 0; i < Count; ++i) Text(Lines[i], 60, 56 + i * 28, 18, i == UE_ARRAY_COUNT(Lines) - 1 ? Ink : Dim);
}

void AGTHud::DrawCorruption(const AGTCharacter* Player)
{
	const bool bGone = Player->IsHijacked(EGTHijack::Display);
	const int32 Lines = FMath::RoundToInt(Glitch * (bGone ? 26.f : 9.f));
	for (int32 i = 0; i < Lines; ++i)
	{
		const float W = FMath::FRandRange(0.05f, 0.5f) * Canvas->SizeX;
		DrawRect(Fade(FMath::FRand() < 0.2f ? Alarm : Ink, FMath::FRandRange(0.05f, 0.3f)), FMath::FRand() * Canvas->SizeX, FMath::FRand() * Canvas->SizeY, W, FMath::FRandRange(1.f, 7.f) * S);
	}
	if (Player->HijackLeft() <= 0.f) return;
	const float X = Canvas->SizeX / S * 0.5f;
	Text(TEXT("CHIP NOT RESPONDING"), X, 236, 26, Alarm, 0.5f);
	FString Lost;
	if (Player->IsHijacked(EGTHijack::Aim)) Lost += TEXT(" HANDS");
	if (Player->IsHijacked(EGTHijack::Hearing)) Lost += TEXT(" HEARING");
	if (bGone) Lost += TEXT(" DISPLAY");
	if (Player->IsHijacked(EGTHijack::Limb)) Lost += TEXT(" LEGS");
	Text(TEXT("LOST:") + Lost, X, 272, 16, Alarm, 0.5f);
}
