#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "GTHud.generated.h"

class AGTCharacter;
class UFont;

/** The old army chip's display. One colour, drawn in code, and it is the whole interface. */
UCLASS()
class AGTHud : public AHUD
{
	GENERATED_BODY()
public:
	AGTHud();
	static AGTHud* Get(const UObject* Context);
	void ShowSubtitle(const FString& Who, const FString& Line, float Seconds);
	void SetObjective(const FString& Text);
	const FString& GetObjective() const { return Objective; }
	void Notify(const FString& Text);
	virtual void DrawHUD() override;

private:
	void Text(const FString& String, float X, float Y, float Size, const FLinearColor& Color, float AlignX = 0.f, bool bScramble = true);
	void Bar(float X, float Y, float W, float H, float Fraction, const FLinearColor& Color, int32 Segments);
	void DrawVitals(const AGTCharacter* Player);
	void DrawReticle(const AGTCharacter* Player);
	void DrawEnemies(const AGTCharacter* Player);
	void DrawPrompt(const AGTCharacter* Player);
	void DrawMessages();
	void DrawCorruption(const AGTCharacter* Player);
	void DrawBoot();

	/** The canvas only draws text that has a font asset behind it. */
	UPROPERTY() TObjectPtr<UFont> Mono;

	FString Objective, SubtitleWho, SubtitleLine, Notice;
	float SubtitleFrom = 0.f, SubtitleUntil = 0.f, NoticeUntil = 0.f, ObjectiveSince = 0.f;
	float S = 1.f, Now = 0.f, Glitch = 0.f;
	FVector2D Jitter = FVector2D::ZeroVector;
};
