#pragma once

#include "CoreMinimal.h"
#include "GTScreensDraw.h"
#include "Subsystems/WorldSubsystem.h"
#include "GTScreens.generated.h"

class UCanvas;
class UMaterialInstanceDynamic;
class UMeshComponent;
class UTextureRenderTarget2D;

/** The same pictures on the engine's canvas. Call these from DrawHUD. */
namespace GTScreens
{
	void DrawChip(UCanvas* Canvas, EGTChip Part, float Time, const FGTVoice& Voice = FGTVoice());
	void DrawSubtitle(UCanvas* Canvas, const FString& Who, const FString& Line, float Time, float Seconds);
	void DrawTitle(UCanvas* Canvas, float Time, float Ground = 1.f);
}

/**
 * The Safety Office's channel. One picture for the whole city, so every screen that carries it changes in the same frame.
 * Left alone it holds the clock and the count of citizens, with the emblem now and then.
 */
UCLASS()
class UGTBroadcast : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static UGTBroadcast* Get(const UObject* Context);

	/** Carries the channel on a mesh. Without a slot it takes the one whose material has a Picture, or is called Screen. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") UMaterialInstanceDynamic* ShowOn(UMeshComponent* Mesh, int32 Slot = -1);
	UFUNCTION(BlueprintCallable, Category = "GameTest") UTextureRenderTarget2D* GetPicture();

	/** The set at home: Halden One, until the Safety Office wants every screen. */
	void ShowAtHome(UMeshComponent* Mesh);
	/** Where the programme is, in seconds. It runs on whether or not it is shown. */
	float TeleTime() const { return Tele; }
	bool TeleShown() const { return Airing.Show == EGTCast::Vigil || Airing.Show == EGTCast::Ident; }
	/** Seconds until 21:00 as the clocks have it. Past nine it goes on below zero: a clock on a wall has no chip. */
	float ToNine() const { return Airing.Show == EGTCast::Incident ? -Airing.Time : Airing.ToNine; }

	/** He speaks: 1 to 3 for O01 to O03. Voice.Delay is how long he is on screen first. Afterwards the clock comes back. */
	void Speak(int32 Speech, const FGTVoice& Voice, bool bStay = false);
	/** Cuts to a picture now. Incident is drawn at once and then costs nothing. */
	void Cut(EGTCast Show);
	/** Seconds until 21:00 and how fast they go. It waits at 20:59:59 for the Incident, however long the evening takes. */
	UFUNCTION(BlueprintCallable, Category = "GameTest") void SetClock(float SecondsToNine, float Rate = 1.f);
	UFUNCTION(BlueprintCallable, Category = "GameTest") void Incident() { Cut(EGTCast::Incident); }
	/** Colour and strength, 0 to 1, of the light a screen throws into a room right now. */
	FLinearColor Light() const;

	/**
	 * Draws one frame of anything to Saved/Shots/Screen_<Name>_<Time>.png and returns the path. The same arguments give the same picture.
	 * Names are listed at GTScreens::DrawNamed. From the console: gt.Shot boot 4.5 [width height], or gt.ShotAll.
	 */
	UFUNCTION(BlueprintCallable, Category = "GameTest", meta = (WorldContext = "Context"))
	static FString SaveFrame(UObject* Context, const FString& Name, float Time, int32 Width = 0, int32 Height = 0);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UGTBroadcast, STATGROUP_Tickables); }

private:
	void Paint();
	bool Watched() const;
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Picture;
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> TelePicture;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HomeGlass;
	TWeakObjectPtr<UMeshComponent> Home;
	/** The evening starts in the middle of the programme, so that the lamplighter is on when the opening comes inside. */
	float Tele = 34.f, TeleSince = 1.f;
	bool bHomeOwn = false;
	TArray<TWeakObjectPtr<UMeshComponent>> Screens;
	FGTCast Airing;
	float Rate = 1.f, Since = 1.f;
	bool bStaying = false, bStale = true;
};
