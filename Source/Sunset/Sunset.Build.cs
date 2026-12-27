using UnrealBuildTool;

public class Sunset : ModuleRules
{
	public Sunset(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		// Include paths are rooted at the module folder: #include "Core/SunsetTypes.h"
		PublicIncludePaths.Add(ModuleDirectory);

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "UMG", "Slate", "SlateCore",
			"PhysicsCore", "Chaos", "AIModule", "NavigationSystem", "Json", "JsonUtilities", "Niagara",
			"RenderCore", "RHI", "AudioMixer", "ApplicationCore", "AnimGraphRuntime", "DeveloperSettings",
			"MotionWarping", "ImageWrapper"
		});
	}
}
