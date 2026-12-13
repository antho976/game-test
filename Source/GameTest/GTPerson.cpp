#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/LODSyncComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "GTAnimInstance.h"
#include "GTCharacter.h"
#include "GTFace.h"
#include "GTScene.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MetaHumanComponentUE.h"

namespace
{
	struct FHair { const TCHAR* Part; const TCHAR* Groom; const TCHAR* Bone; TArray<const TCHAR*> Materials; };
	struct FLook { const TCHAR* Name; const TCHAR* Body; const TCHAR* Clothes; const TCHAR* Face; float Soles; TArray<FHair> Hairs; };
	/** What each of them is made of, under /Game/Characters/<Name>/. */
	const FLook& LookOf(EGTWho Who)
	{
		static const FLook Mara{ TEXT("Mara"), TEXT("Outfit/SKM_Mara_Hands"), TEXT("Outfit/SKM_Mara_Outfit"), TEXT("Built/Mara/Face/SKM_MHC_Mara_FaceMesh"), 1.f, {
			{ TEXT("Hair"), TEXT("Hair_S_LowPonytail"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Hair_S_LowPonytail_None_2_Hair"), TEXT("MI_WI_Hair_S_LowPonytail_None_2_Hair_Cards"), TEXT("MI_WI_Hair_S_LowPonytail_None_2_Hair_Helmet") } },
			{ TEXT("Eyebrows"), TEXT("Eyebrows_M_Full"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyebrows_M_Full_None_1_Hair"), TEXT("MI_WI_Eyebrows_M_Full_None_1_Facial_Hair") } },
			{ TEXT("Eyelashes"), TEXT("Eyelashes_S_Fine"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyelashes_S_Fine_None_2_Hair") } } } };
		static const FLook Lily{ TEXT("Lily"), TEXT("Outfit/SKM_Lily_Hands"), TEXT("Outfit/SKM_Lily_Outfit"), TEXT("Built/Lily/Face/SKM_MHC_Lily_FaceMesh"), 0.5f, {
			{ TEXT("Hair"), TEXT("Hair_M_BobMessy"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Hair_M_BobMessy_Hair"), TEXT("MI_WI_Hair_M_BobMessy_Hair_Cards"), TEXT("MI_WI_Hair_M_BobMessy_Hair_Helmet") } },
			{ TEXT("Eyebrows"), TEXT("Eyebrows_M_Natural"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyebrows_M_Natural_Hair"), TEXT("MI_WI_Eyebrows_M_Natural_Facial_Hair") } },
			{ TEXT("Eyelashes"), TEXT("Eyelashes_S_Fine"), TEXT("FACIAL_C_FacialRoot"), { TEXT("MI_WI_Eyelashes_S_Fine_Hair") } } } };
		return Who == EGTWho::Mara ? Mara : Lily;
	}
	template <class T> T* Asset(const FString& Path) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPaths::GetBaseFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn); }
}

AGTPerson::AGTPerson()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(24.f, 92.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	// She goes where the scene puts her.
	GetCharacterMovement()->GravityScale = 0.f;
	GetCharacterMovement()->DefaultLandMovementMode = MOVE_None;
	AutoPossessAI = EAutoPossessAI::Disabled;
	Face = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Face"));
	Face->SetupAttachment(GetMesh());
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -92.f), FRotator(0, -90.f, 0));
}

void AGTPerson::BeginPlay()
{
	Build();
	Super::BeginPlay();
}

void AGTPerson::Build()
{
	const FLook& L = LookOf(Who);
	const FString Root = FString::Printf(TEXT("/Game/Characters/%s/"), L.Name);
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetSkeletalMeshAsset(Asset<USkeletalMesh>(Root + L.Body));
	Body->SetAnimInstanceClass(UGTEliasAnimInstance::StaticClass());
	Body->SetRelativeLocation(FVector(0, 0, -92.f + L.Soles));
	Face->SetSkeletalMeshAsset(Asset<USkeletalMesh>(Root + L.Face));
	Face->SetAnimInstanceClass(UGTFaceInstance::StaticClass());
	if (!Body->GetSkeletalMeshAsset())
	{
		// Nobody has been made for this part yet: only the voice is in the room.
		SetActorEnableCollision(false);
		SetActorHiddenInGame(true);
		return;
	}
	// MetaHuman finds the clothes by this name.
	USkeletalMeshComponent* Clothes = NewObject<USkeletalMeshComponent>(this, TEXT("Torso"));
	Clothes->SetSkeletalMeshAsset(Asset<USkeletalMesh>(Root + L.Clothes));
	Clothes->SetupAttachment(Body);
	Clothes->RegisterComponent();
	Parts = { Face, Clothes };
	// Her face, clothes and hair change detail together. Without it her hair goes missing a few steps away.
	ULODSyncComponent* Detail = NewObject<ULODSyncComponent>(this, TEXT("LODSync"));
	Detail->NumLODs = 4;
	Detail->ComponentsToSync = { FComponentSync(Body->GetFName(), ESyncOption::Drive), FComponentSync(Face->GetFName(), ESyncOption::Drive), FComponentSync(Clothes->GetFName(), ESyncOption::Passive) };
	for (const FHair& It : L.Hairs)
	{
		const FString Folder = FString::Printf(TEXT("%sBuilt/%s/Grooms/"), *Root, L.Name);
		UGroomComponent* Hair = NewObject<UGroomComponent>(this, It.Part);
		Hair->SetupAttachment(Face);
		Hair->AttachmentName = It.Bone;
		Hair->GroomAsset = Asset<UGroomAsset>(Folder + It.Groom);
		Hair->BindingAsset = Asset<UGroomBindingAsset>(Folder + It.Groom + TEXT("_Binding"));
		for (const TCHAR* Name : It.Materials) Hair->OverrideMaterials.Add(Asset<UMaterialInterface>(Folder + Name));
		Hair->RegisterComponent();
		Parts.Add(Hair);
		Detail->ComponentsToSync.Add(FComponentSync(It.Part, ESyncOption::Passive));
		Detail->CustomLODMapping.Add(It.Part).Mapping = { 1, 3, 5, 7 };
	}
	Held = NewObject<UStaticMeshComponent>(this, TEXT("Held"));
	Held->SetStaticMesh(Asset<UStaticMesh>(Who == EGTWho::Mara ? TEXT("/Game/Home/Meshes/SM_WoodSpoon") : TEXT("/Game/Home/Meshes/SM_Pencil")));
	Held->SetupAttachment(Body, TEXT("hand_r"));
	// The spoon goes through her closed hand and down into the stew in CookLoop; the pencil from finger and thumb to the paper in TableDraw.
	if (Who == EGTWho::Mara) Held->SetRelativeLocationAndRotation(FVector(-11.43f, 4.64f, -8.84f), FQuat(-0.662f, -0.1601f, -0.6668f, 0.3024f));
	else Held->SetRelativeLocationAndRotation(FVector(-8.59f, 1.38f, 3.98f), FQuat(0.5342f, 0.4633f, -0.6493f, -0.28f));
	Held->SetVisibility(false);
	Held->RegisterComponent();
	Parts.Add(Held);
	for (UPrimitiveComponent* Part : Parts)
	{
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (USkeletalMeshComponent* S = Cast<USkeletalMeshComponent>(Part)) S->bUseAttachParentBound = true;
	}
	Detail->RegisterComponent();
	NewObject<UMetaHumanComponentUE>(this, TEXT("MetaHuman"))->RegisterComponent();
}

void AGTPerson::Act(const FString& Clip, bool bLoop, float BlendIn, float Rate)
{
	if (bLoop) Doing = Clip;
	// The pencil is hers until it rolls off the table.
	if (Clip == TEXT("UnderTablePoint")) bDropped = true;
	if (Held) Held->SetVisibility(Who == EGTWho::Mara ? Clip.StartsWith(TEXT("Cook")) : !bDropped && Clip.StartsWith(TEXT("Table")));
	// The scene can ask before she is there. She starts on it when she is.
	if (!HasActorBegunPlay()) return;
	const FString Folder = FString::Printf(TEXT("/Game/Characters/%s/Anims/Acts/"), LookOf(Who).Name);
	UAnimSequence* Move = Asset<UAnimSequence>(Folder + Clip);
	// On the upper slot, which takes the legs along when she stands still, so her head can still turn on top of it.
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance(); Anim && Move)
	{
		UAnimMontage* Playing = Anim->PlaySlotAnimationAsDynamicMontage(Move, TEXT("Upper"), BlendIn, 0.35f, Rate, bLoop ? 10000 : 1);
		if (FAnimMontageInstance* Now = Anim->GetActiveInstanceForMontage(Playing); Now && !bLoop && Doing.IsEmpty()) Now->bEnableAutoBlendOut = false;
	}
}

void AGTPerson::Freeze(bool bOn)
{
	bFrozen = bOn;
	GetMesh()->bPauseAnims = bOn;
	Face->bPauseAnims = bOn;
}

FVector AGTPerson::Mouth() const { return GetMesh()->GetSkeletalMeshAsset() ? GetMesh()->GetSocketLocation(TEXT("head")) + FVector(0, 0, 2.f) : GetActorLocation() + FVector(0, 0, Who == EGTWho::Lily ? 34.f : 65.f); }

UGTFaceInstance* AGTPerson::Mien() const { return Cast<UGTFaceInstance>(Face->GetAnimInstance()); }

FVector AGTPerson::EyesOf(const AActor* Who)
{
	if (const AGTPerson* P = Cast<AGTPerson>(Who)) return P->Mouth() + FVector(0, 0, 8.f);
	if (const ACharacter* C = Cast<ACharacter>(Who)) return C->GetMesh()->GetSocketLocation(TEXT("head")) + FVector(0, 0, 10.f);
	return Who ? Who->GetActorLocation() : FVector::ZeroVector;
}

FVector2D AGTPerson::HeadTurn() const
{
	if (WrongTurn > 0.f) return FVector2D(FMath::Min(1.f, WrongTurn) * 74.f, -4.f);
	const AActor* At = Look.Get();
	if (!At) return FVector2D::ZeroVector;
	const FVector To = EyesOf(At);
	const FRotator Off = ((To - Mouth()).Rotation() - GetActorRotation()).GetNormalized();
	// Not over her shoulder.
	if (FMath::Abs(Off.Yaw) > 105.f) return FVector2D::ZeroVector;
	return FVector2D(FMath::Clamp(Off.Yaw, -62.0, 62.0), FMath::Clamp(Off.Pitch, -24.0, 20.0));
}

void AGTPerson::SetChip(const FLinearColor& Colour, float Power)
{
	for (UPrimitiveComponent* Part : Parts) for (int32 i = 0; i < Part->GetNumMaterials(); ++i)
	{
		const UMaterialInterface* M = Part->GetMaterial(i);
		if (!M || !M->GetName().Contains(TEXT("Chip"))) continue;
		UMaterialInstanceDynamic* D = Part->CreateDynamicMaterialInstance(i);
		D->SetVectorParameterValue(TEXT("ChipLight"), Colour);
		D->SetScalarParameterValue(TEXT("ChipPower"), Power);
	}
}

void AGTPerson::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// Eyes get there before the head does.
	if (UGTFaceInstance* M = Mien()) { if (const AActor* At = Look.Get(); At && WrongTurn <= 0.f) M->LookAt = EyesOf(At); else M->LookAt.Reset(); }
	// Back to what she was doing, once she has looked up from it.
	const UAnimInstance* Anim = GetMesh()->GetAnimInstance();
	if (Anim && !bFrozen && !Doing.IsEmpty() && !Anim->GetCurrentActiveMontage()) Act(FString(Doing), true, 0.35f);
}
