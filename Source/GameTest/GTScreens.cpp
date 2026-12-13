#include "GTScreens.h"
#include "Async/Async.h"
#include "BatchedElements.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Components/MeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/FontFace.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineFontServices.h"
#include "Fonts/FontMeasure.h"
#include "Fonts/SlateFontInfo.h"
#include "HAL/IConsoleManager.h"
#include "ImageUtils.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "TextureResource.h"
#include "UObject/Package.h"

// ---------------------------------------------------------------- the pen on the engine's canvas

namespace GTScreensArt
{
	/** A font asset for each face. Imported faces win; until then the files in Art/Fonts are read as they are. Never freed. */
	const UFont* Font(EGTFace Face)
	{
		static UFont* Made[3] = {};
		UFont*& One = Made[int32(Face)];
		if (One) return One;
		if (Face == EGTFace::Chip) One = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/DroidSansMono.DroidSansMono"));
		else
		{
			const TCHAR* const Name = Face == EGTFace::State ? TEXT("Federo-Regular") : TEXT("BarlowCondensed-Medium");
			const FString Asset = FString::Printf(TEXT("/Game/Screens/Fonts/%s.%s"), Name, Name), File = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Art/Fonts") / Name + TEXT(".ttf"));
			FTypefaceEntry Entry(TEXT("Default"));
			if (const UFontFace* Imported = LoadObject<UFontFace>(nullptr, *Asset, nullptr, LOAD_Quiet | LOAD_NoWarn)) Entry.Font = FFontData(Imported);
			else if (FPaths::FileExists(File)) Entry.Font = FFontData(File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
			if (Entry.Font.HasFont())
			{
				One = NewObject<UFont>(GetTransientPackage());
				One->FontCacheType = EFontCacheType::Runtime;
				One->GetMutableInternalCompositeFont().DefaultTypeface.Fonts.Add(Entry);
			}
			else One = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		}
		if (One) One->AddToRoot();
		return One;
	}

	/** The engraved plates as textures, made the first time each is drawn. */
	UTexture2D* Texture(const FGTImage& Image)
	{
		static TMap<const FGTImage*, UTexture2D*> Made;
		UTexture2D*& One = Made.FindOrAdd(&Image);
		if (!One)
		{
			One = UTexture2D::CreateTransient(Image.W, Image.H, PF_B8G8R8A8, NAME_None, TConstArrayView64<uint8>(reinterpret_cast<const uint8*>(Image.Pixels.GetData()), int64(Image.Pixels.Num()) * sizeof(FColor)));
			One->SRGB = true;
			One->NeverStream = true;
			One->AddressX = One->AddressY = TA_Clamp;
			One->UpdateResource();
			One->AddToRoot();
		}
		return One;
	}

	class FCanvasPen : public FGTPen
	{
	public:
		explicit FCanvasPen(UCanvas* InTarget) : Target(InTarget) { Canvas = FVector2f(InTarget->SizeX, InTarget->SizeY); }

	protected:
		virtual void DrawMesh(const TArray<FGTVert>& Verts, const TArray<int32>& Index, const FGTImage* Image, bool bAdd) override
		{
			static const FGTImage White = [] { FGTImage One; One.Size(2, 2); for (FColor& Each : One.Pixels) Each = FColor::White; return One; }();
			const FTexture* Source = Texture(Image ? *Image : White)->GetResource();
			if (!Source) return;
			const ESimpleElementBlendMode Blend = bAdd ? SE_BLEND_Additive : SE_BLEND_Translucent;
			FBatchedElements* Batch = Target->Canvas->GetBatchedElements(FCanvas::ET_Triangle, nullptr, Source, Blend);
			Batch->AddReserveVertices(Verts.Num());
			Batch->AddReserveTriangles(Index.Num() / 3, Source, Blend);
			const FHitProxyId None;
			int32 First = 0;
			for (int32 i = 0; i < Verts.Num(); ++i)
			{
				// The engine's additive mode adds the whole colour and ignores alpha.
				FLinearColor Tint = Verts[i].Color;
				if (bAdd) Tint = FLinearColor(Tint.R * Tint.A, Tint.G * Tint.A, Tint.B * Tint.A, 0.f);
				const int32 At = Batch->AddVertexf(FVector4f(Verts[i].At.X, Verts[i].At.Y, 0.f, 1.f), Verts[i].UV, Tint, None);
				if (i == 0) First = At;
			}
			for (int32 i = 0; i + 2 < Index.Num(); i += 3) Batch->AddTriangle(First + Index[i], First + Index[i + 1], First + Index[i + 2], Source, Blend);
		}

		/** Slate sizes are points at 96 dots to the inch. */
		static FSlateFontInfo Info(float Pixels, EGTFace Face) { return FSlateFontInfo(Font(Face), FMath::Max(Pixels, 5.f) * 0.75f); }

		virtual void DrawString(const FString& String, FVector2f At, float Pixels, EGTFace Face, float Track, const FLinearColor& Color) override
		{
			const FSlateFontInfo Type = Info(Pixels, Face);
			const TSharedPtr<FSlateFontMeasure> Ruler = FEngineFontServices::Get().GetFontMeasure();
			const float Top = At.Y - Ruler->GetMaxCharacterHeight(Type) - Ruler->GetBaseline(Type);
			FCanvasTextStringViewItem Item(FVector2D(At.X, Top), FStringView(String), Type, Color);
			Item.HorizSpacingAdjust = Track;
			Target->DrawItem(Item);
		}

		virtual float Measure(const FString& String, float Pixels, EGTFace Face) override { return FEngineFontServices::Get().GetFontMeasure()->Measure(String, Info(Pixels, Face)).X; }

	private:
		UCanvas* Target;
	};

	/** Colours are stored the way a screen shows them, so canvas, picture and saved file all match. */
	UTextureRenderTarget2D* NewTarget(UObject* Outer, int32 Width, int32 Height, bool bMips)
	{
		UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(Outer);
		Target->RenderTargetFormat = RTF_RGBA8;
		Target->TargetGamma = 2.2f;
		Target->ClearColor = FLinearColor::Black;
		Target->bAutoGenerateMips = bMips;
		Target->InitAutoFormat(Width, Height);
		Target->UpdateResourceImmediate(true);
		return Target;
	}

	void Render(UObject* Context, UTextureRenderTarget2D* Target, TFunctionRef<void(FGTPen&)> Draw)
	{
		UCanvas* Canvas = nullptr;
		FVector2D Size;
		FDrawToRenderTargetContext Open;
		UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(Context, Target, Canvas, Size, Open);
		if (!Canvas) return;
		{
			FCanvasPen Pen(Canvas);
			Draw(Pen);
			Pen.Flush();
		}
		UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(Context, Open);
		// Towers are far away: without smaller copies the fine lines would crawl.
		if (Target->bAutoGenerateMips) Target->UpdateResourceImmediate(false);
	}
}

void GTScreens::DrawChip(UCanvas* Canvas, EGTChip Part, float Time, const FGTVoice& Voice) { if (!Canvas || !Canvas->Canvas) return; GTScreensArt::FCanvasPen Pen(Canvas); DrawChip(Pen, Part, Time, Voice); }
void GTScreens::DrawSubtitle(UCanvas* Canvas, const FString& Who, const FString& Line, float Time, float Seconds) { if (!Canvas || !Canvas->Canvas) return; GTScreensArt::FCanvasPen Pen(Canvas); DrawSubtitle(Pen, Who, Line, Time, Seconds); }
void GTScreens::DrawTitle(UCanvas* Canvas, float Time, float Ground) { if (!Canvas || !Canvas->Canvas) return; GTScreensArt::FCanvasPen Pen(Canvas); DrawTitle(Pen, Time, Ground); }

// ---------------------------------------------------------------- the channel

static const FName PictureName(TEXT("Picture"));

UGTBroadcast* UGTBroadcast::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UGTBroadcast>() : nullptr;
}

void UGTBroadcast::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	// Cutting the plates takes about a third of a second of every core. Off the game thread, while the map is still loading.
	if (GetWorld()->IsGameWorld() && !GTPlatesReady()) Async(EAsyncExecution::ThreadPool, [] { GTPlates(); });
}

UTextureRenderTarget2D* UGTBroadcast::GetPicture()
{
	if (!Picture) Picture = GTScreensArt::NewTarget(this, 1024, 576, true);
	return Picture;
}

UMaterialInstanceDynamic* UGTBroadcast::ShowOn(UMeshComponent* Mesh, int32 Slot)
{
	if (!Mesh) return nullptr;
	UTexture* Old = nullptr;
	for (int32 i = 0; i < Mesh->GetNumMaterials() && Slot < 0; ++i) if (Mesh->GetMaterial(i) && Mesh->GetMaterial(i)->GetTextureParameterValue(FMaterialParameterInfo(PictureName), Old)) Slot = i;
	for (int32 i = 0; i < Mesh->GetNumMaterials() && Slot < 0; ++i) if (Mesh->GetMaterial(i) && Mesh->GetMaterial(i)->GetName().Contains(TEXT("Screen"))) Slot = i;
	if (Slot < 0 || Slot >= Mesh->GetNumMaterials()) return nullptr;
	UMaterialInterface* Now = Mesh->GetMaterial(Slot);
	if (!Now || !Now->GetTextureParameterValue(FMaterialParameterInfo(PictureName), Old))
	{
		Now = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Screens/MI_BroadcastFlat.MI_BroadcastFlat"), nullptr, LOAD_Quiet | LOAD_NoWarn);
		if (!Now) return nullptr;
	}
	UMaterialInstanceDynamic* Own = Cast<UMaterialInstanceDynamic>(Now);
	if (!Own) Own = Mesh->CreateDynamicMaterialInstance(Slot, Now);
	if (Own) Own->SetTextureParameterValue(PictureName, GetPicture());
	Screens.AddUnique(Mesh);
	return Own;
}

void UGTBroadcast::ShowAtHome(UMeshComponent* Mesh)
{
	HomeGlass = ShowOn(Mesh);
	Home = Mesh;
	TelePicture = GTScreensArt::NewTarget(this, 1024, 576, true);
}

void UGTBroadcast::Speak(int32 Speech, const FGTVoice& Voice, bool bStay)
{
	Cut(EGTCast::Address);
	Airing.Speech = Speech;
	Airing.Voice = Voice;
	bStaying = bStay;
}

void UGTBroadcast::Cut(EGTCast Show)
{
	Airing.Show = Show;
	Airing.Time = 0.f;
	Airing.Voice = FGTVoice();
	bStaying = Show != EGTCast::Address;
	bStale = true;
	// The one cut that has to land on this very frame.
	if (Show == EGTCast::Incident) Paint();
}

void UGTBroadcast::SetClock(float SecondsToNine, float NewRate) { Airing.ToNine = SecondsToNine; Rate = NewRate; }

FLinearColor UGTBroadcast::Light() const
{
	// Averages of the finished pictures: bone, gold and green-black against the pale still.
	switch (Airing.Show)
	{
	case EGTCast::Incident: return FLinearColor(0.80f, 0.86f, 0.74f, 1.f);
	case EGTCast::Ident: return FLinearColor(1.f, 0.78f, 0.46f, 0.10f);
	case EGTCast::Address: case EGTCast::Standby: return FLinearColor(1.f, 0.86f, 0.64f, 0.22f);
	default: break;
	}
	// The programme, with the small unrest of a moving picture.
	const float Stir = 1.f + 0.10f * FMath::PerlinNoise1D(Tele * 2.7f) + 0.05f * FMath::PerlinNoise1D(Tele * 9.f + 7.f);
	float In;
	switch (GTScreens::TeleShow(Tele, &In))
	{
	case EGTTele::Cartoon: return In < 3.9f ? FLinearColor(1.f, 0.72f, 0.45f, 0.10f * Stir) : FLinearColor(0.80f, 0.86f, 0.72f, 0.30f * Stir) + FLinearColor(0.20f, -0.06f, -0.22f, 0.16f) * GTScreens::LampGlow(Tele);
	case EGTTele::Weather: return FLinearColor(0.52f, 0.86f, 0.90f, 0.28f * Stir);
	default: return FLinearColor(1.f, 0.42f, 0.22f, 0.42f * Stir);
	}
}

bool UGTBroadcast::Watched() const
{
	for (const TWeakObjectPtr<UMeshComponent>& One : Screens) if (One.IsValid() && One->WasRecentlyRendered(0.3f)) return true;
	return false;
}

void UGTBroadcast::Paint()
{
	GTScreensArt::Render(this, GetPicture(), [this](FGTPen& Pen) { GTScreens::DrawCast(Pen, Airing); });
	bStale = false;
}

void UGTBroadcast::Tick(float DeltaTime)
{
	Tele += DeltaTime;
	if (HomeGlass)
	{
		// The whole city changes in one frame, and so does this.
		const bool bOwn = TeleShown();
		if (bOwn != bHomeOwn) { bHomeOwn = bOwn; HomeGlass->SetTextureParameterValue(PictureName, bOwn ? TelePicture.Get() : GetPicture()); TeleSince = 1.f; }
		TeleSince += DeltaTime;
		if (bOwn && TeleSince >= 1.f / 24.f && Home.IsValid() && Home->WasRecentlyRendered(0.3f))
		{
			TeleSince = FMath::Fmod(TeleSince, 1.f / 24.f);
			GTScreensArt::Render(this, TelePicture, [this](FGTPen& Pen) { GTScreens::DrawTele(Pen, Tele); });
		}
	}
	if (Airing.Show == EGTCast::Incident) { Airing.Time += DeltaTime; if (bStale) Paint(); return; }
	Airing.Time += DeltaTime;
	Airing.Air += DeltaTime;
	Airing.ToNine = FMath::Max(0.6f, Airing.ToNine - DeltaTime * Rate);

	// What is on when nobody has asked for anything.
	EGTCast Next = Airing.Show;
	if (Airing.Show == EGTCast::Address) { if (!bStaying && Airing.Time > Airing.Voice.Delay + Airing.Voice.Seconds + 1.6f) Next = EGTCast::Vigil; }
	else if (Airing.ToNine < 20.f) Next = EGTCast::Standby;
	else if (Airing.Show == EGTCast::Vigil && Airing.Time > 40.f) Next = EGTCast::Ident;
	else if (Airing.Show == EGTCast::Ident && Airing.Time > 6.f) Next = EGTCast::Vigil;
	if (Next != Airing.Show) Cut(Next);

	Since += DeltaTime;
	// A face that speaks needs the frames. The clock and the emblem don't.
	const float Every = Airing.Show == EGTCast::Address ? 1.f / 24.f : 1.f / 12.f;
	if (Since < Every || Screens.IsEmpty() || !GTPlatesReady() || !Watched()) return;
	Since = FMath::Fmod(Since, Every);
	Paint();
}

// ---------------------------------------------------------------- checking frames

FString UGTBroadcast::SaveFrame(UObject* Context, const FString& Name, float Time, int32 Width, int32 Height)
{
	const bool bCast = GTScreens::IsCast(Name);
	if (Width <= 0 || Height <= 0) { Width = bCast ? 1024 : 1920; Height = bCast ? 576 : 1080; }
	UTextureRenderTarget2D* Target = GTScreensArt::NewTarget(GetTransientPackage(), Width, Height, false);
	bool bKnown = false;
	GTScreensArt::Render(Context, Target, [&](FGTPen& Pen) { bKnown = GTScreens::DrawNamed(Pen, Name, Time); });
	TArray<FColor> Pixels;
	FTextureRenderTargetResource* Resource = Target->GameThread_GetRenderTargetResource();
	if (!bKnown || !Resource || !Resource->ReadPixels(Pixels)) return FString();
	for (FColor& One : Pixels) One.A = 255;
	const FString File = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots") / FString::Printf(TEXT("Screen_%s_%05.2f.png"), *Name, Time));
	const bool bSaved = FImageUtils::SaveImageByExtension(*File, FImageView(Pixels.GetData(), Width, Height));
	UE_LOG(LogTemp, Display, TEXT("gt.Shot %s: %s"), bSaved ? TEXT("saved") : TEXT("could not save"), *File);
	return bSaved ? File : FString();
}

static FAutoConsoleCommandWithWorldAndArgs CmdShot(TEXT("gt.Shot"), TEXT("gt.Shot <name> <seconds> [width height]: one frame of a drawn sequence to Saved/Shots."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (Args.Num() >= 2) UGTBroadcast::SaveFrame(World, Args[0], FCString::Atof(*Args[1]), Args.Num() > 3 ? FCString::Atoi(*Args[2]) : 0, Args.Num() > 3 ? FCString::Atoi(*Args[3]) : 0);
	}));

static FAutoConsoleCommandWithWorldAndArgs CmdShotAll(TEXT("gt.ShotAll"), TEXT("The frames worth looking at from every drawn sequence, to Saved/Shots."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		static const TPair<const TCHAR*, float> Frames[] = { { TEXT("boot"), 0.4f }, { TEXT("boot"), 4.4f }, { TEXT("boot"), 9.9f }, { TEXT("memory"), 1.4f }, { TEXT("memory"), 4.f }, { TEXT("memory"), 6.7f }, { TEXT("memory"), 12.f },
			{ TEXT("notice"), 3.6f }, { TEXT("breach"), 0.8f }, { TEXT("breach"), 2.2f }, { TEXT("breach"), 3.1f }, { TEXT("breach"), 3.8f }, { TEXT("breach"), 8.f }, { TEXT("breach"), 15.f }, { TEXT("subtitle"), 2.f }, { TEXT("title"), 1.6f }, { TEXT("title"), 4.f },
			{ TEXT("ident"), 5.f }, { TEXT("vigil"), 4.f }, { TEXT("address1"), 9.5f }, { TEXT("address2"), 4.f }, { TEXT("address3"), 10.f }, { TEXT("standby"), 12.f }, { TEXT("incident"), 0.f } };
		for (const TPair<const TCHAR*, float>& One : Frames) UGTBroadcast::SaveFrame(World, One.Key, One.Value);
	}));
