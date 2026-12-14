#include "GTKeep.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "UObject/UObjectGlobals.h"

void UGTKeep::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (IsRunningCommandlet()) return;
	static const TCHAR* const Folders[] = { TEXT("/Game/Home/Sounds"), TEXT("/Game/Voice"), TEXT("/Game/Characters/Elias/Anims"), TEXT("/Game/Characters/Lily/Anims"), TEXT("/Game/Characters/Mara/Anims"),
		TEXT("/Game/Characters/Extras"), TEXT("/Game/Weapons/Models") };
	// What the scenes bring in while they play.
	static const TCHAR* const Things[] = { TEXT("/Game/Home/Meshes/SM_Bowl"), TEXT("/Game/Home/Meshes/SM_BowlFull"), TEXT("/Game/Home/Meshes/SM_BowlLow"), TEXT("/Game/Home/Meshes/SM_Spoon"), TEXT("/Game/Home/Meshes/SM_Tumbler"),
		TEXT("/Game/Home/Meshes/SM_Bottle"), TEXT("/Game/Home/Meshes/SM_Knife"), TEXT("/Game/Home/Meshes/SM_Board"), TEXT("/Game/Home/Meshes/SM_BreadLoaf"), TEXT("/Game/Home/Meshes/SM_SaltJar"), TEXT("/Game/Home/Meshes/SM_Sketchbook"),
		TEXT("/Game/Characters/Clothes/Elias/MI_CoatA"), TEXT("/Game/Characters/Clothes/Elias/MI_CoatB"), TEXT("/Game/Characters/Clothes/Elias/MI_CoatC") };
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	TArray<FString> Paths;
	for (const TCHAR* One : Folders) Paths.Add(One);
	// Run from the editor's files, the list of assets is still being made at this point.
	Registry.ScanPathsSynchronous(Paths);
	TArray<FAssetData> Found;
	for (const FString& One : Paths) Registry.GetAssetsByPath(FName(*One), Found, true);
	TArray<FString> All;
	for (const FAssetData& One : Found) All.Add(One.GetObjectPathString());
	for (const TCHAR* One : Things) All.Add(FString(One) + TEXT(".") + FPaths::GetBaseFilename(One));
	TWeakObjectPtr<UGTKeep> Self(this);
	for (const FString& Path : All)
		LoadPackageAsync(FPackageName::ObjectPathToPackageName(Path), FLoadPackageAsyncDelegate::CreateLambda([Self, Path](const FName&, UPackage* Package, EAsyncLoadingResult::Type Result)
		{
			if (UGTKeep* Keep = Self.Get(); Keep && Result == EAsyncLoadingResult::Succeeded) if (UObject* Asset = FindObject<UObject>(nullptr, *Path)) Keep->Kept.Add(Asset);
		}));
	UE_LOG(LogTemp, Display, TEXT("KEEP %d sounds, voices, movements and things"), All.Num());
}
