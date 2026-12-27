using UnrealBuildTool;

public class SunsetTarget : TargetRules
{
	public SunsetTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Sunset");
		if (Platform == UnrealTargetPlatform.Win64) WindowsPlatform.PdbAlternatePath = "Sunset.pdb";	// not the whole path of this PC in the EXE
	}
}
