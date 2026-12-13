using UnrealBuildTool;

public class GameTest : ModuleRules
{
	public GameTest(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add("GameTest");
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "AnimGraphRuntime", "AnimationCore", "PhysicsCore", "AIModule", "NavigationSystem" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "HairStrandsCore", "AudioMixer", "MetaHumanSDKRuntime" });
	}
}
