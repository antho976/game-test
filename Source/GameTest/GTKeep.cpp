#include "GTKeep.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "UObject/UObjectGlobals.h"

void UGTKeep::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (IsRunningCommandlet()) return;
	static const TCHAR* const Folders[] = { TEXT("/Game/Home/Sounds"), TEXT("/Game/Voice"), TEXT("/Game/Characters/Elias/Anims"), TEXT("/Game/Characters/Lily/Anims"), TEXT("/Game/Characters/Mara/Anims") };
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	TArray<FString> Paths;
	for (const TCHAR* One : Folders) Paths.Add(One);
	// Run from the editor's files, the list of assets is still being made at this point.
	Registry.ScanPathsSynchronous(Paths);
	TArray<FAssetData> Found;
	for (const FString& One : Paths) Registry.GetAssetsByPath(FName(*One), Found, true);
	TWeakObjectPtr<UGTKeep> Self(this);
	for (const FAssetData& One : Found)
		LoadPackageAsync(One.PackageName.ToString(), FLoadPackageAsyncDelegate::CreateLambda([Self, Path = One.GetObjectPathString()](const FName&, UPackage* Package, EAsyncLoadingResult::Type Result)
		{
			if (UGTKeep* Keep = Self.Get(); Keep && Result == EAsyncLoadingResult::Succeeded) if (UObject* Asset = FindObject<UObject>(nullptr, *Path)) Keep->Kept.Add(Asset);
		}));
	UE_LOG(LogTemp, Display, TEXT("KEEP %d sounds, voices and movements"), Found.Num());
}
