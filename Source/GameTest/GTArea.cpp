#include "GTArea.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

AGTFlicker::AGTFlicker()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AGTFlicker::BeginPlay()
{
	Super::BeginPlay();
	Chance.Initialize(GetTypeHash(GetName()));
	Wait = Chance.FRandRange(1.f, Every);
	for (AActor* Lamp : Lamps)
	{
		if (!Lamp) continue;
		TArray<ULightComponent*> Found;
		Lamp->GetComponents(Found);
		for (ULightComponent* One : Found) { Lights.Add(One); Full.Add(One->Intensity); }
		TArray<UMeshComponent*> Bodies;
		Lamp->GetComponents(Bodies);
		for (UMeshComponent* Body : Bodies)
			for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
			{
				float Glow = 0.f;
				UMaterialInterface* Look = Body->GetMaterial(i);
				if (Look && Look->GetScalarParameterValue(FName("GlowPower"), Glow) && Glow > 0.f) Glows.Add(Body->CreateDynamicMaterialInstance(i));
			}
	}
}

void AGTFlicker::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if ((Wait -= DeltaTime) <= 0.f)
	{
		// A failure is two or three dips with uneven pauses, then it holds again, or stays out for a moment.
		if (Left <= 0) Left = 2 * Chance.RandRange(1, 3);
		--Left;
		const bool bLow = Left % 2 == 1;
		Now = bLow ? Low : 1.f;
		Wait = Left == 0 ? Every * Chance.FRandRange(0.4f, 1.7f) : bLow ? (Left == 1 && Chance.FRand() < Dark ? Chance.FRandRange(0.5f, 1.6f) : Chance.FRandRange(0.04f, 0.12f)) : Chance.FRandRange(0.15f, 0.45f);
	}
	// A tube goes out at once and comes back a little slower.
	const float Next = Now < Shown ? Now : FMath::FInterpConstantTo(FMath::Max(Shown, 0.f), Now, DeltaTime, 9.f);
	if (FMath::IsNearlyEqual(Next, Shown, 0.001f)) return;
	Shown = Next;
	for (int32 i = 0; i < Lights.Num(); ++i) if (Lights[i]) Lights[i]->SetIntensity(Full[i] * Shown);
	for (UMaterialInstanceDynamic* Glow : Glows) if (Glow) Glow->SetScalarParameterValue(FName("Glow"), Shown);
}

void AGTDrizzle::BeginPlay()
{
	Super::BeginPlay();
	// The sheets are made in order, near to far. The sparks are no plain static mesh and keep theirs.
	TArray<UStaticMeshComponent*> Sheets;
	GetComponents(Sheets);
	int32 i = 0;
	for (UStaticMeshComponent* Sheet : Sheets)
		if (Sheet->GetClass() == UStaticMeshComponent::StaticClass())
			if (UMaterialInterface* Own = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Area1/Materials/MI_%s%d.MI_%s%d"), *Look, i, *Look, i), nullptr, LOAD_Quiet | LOAD_NoWarn)) { Sheet->SetMaterial(0, Own); ++i; }
}
