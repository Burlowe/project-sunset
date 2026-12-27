#include "Sunset.h"
#include "Modules/ModuleManager.h"

#if WITH_EDITOR
#include "GameDelegates.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

/** What stays out of the packaged game although it lies in a folder that is always cooked: old versions, test pieces, stages for pictures. Whole folders: DirectoriesToNeverCook in DefaultGame.ini. */
static bool IsLeftover(const FString& Package, bool bNoComputerVoices)
{
	const FString Name = FPackageName::GetShortName(Package);
	if (Package.Contains(TEXT("/Characters/Anims/")) && Name.EndsWith(TEXT("_Old"))) return true;
	if (Package.StartsWith(TEXT("/Game/Sunset/Vehicles/_Proto/SM_"))) return true;		// the first test car; its MI_Glass is still the cracked glass of every car
	if (Package.StartsWith(TEXT("/Game/Sunset/Vehicles/")) && Name.StartsWith(TEXT("SM_")) && !Package.Contains(TEXT("/New/")) && FPackageName::DoesPackageExist(FPackageName::GetLongPackagePath(Package) / TEXT("New") / Name)) return true;	// a newer copy of this car part exists
	if (bNoComputerVoices && Package.StartsWith(TEXT("/Game/Sunset/Audio/Voice/")) && !Name.StartsWith(TEXT("V_benny_"))) return true;	// Tools/package.sh --no-ai-voices
	return Name == TEXT("SM_TestPalm") || Name == TEXT("_Stage") || Name.StartsWith(TEXT("Stage")) && Package.Contains(TEXT("/TechTest/"));
}
#endif

class FSunsetModule : public FDefaultGameModuleImpl
{
#if WITH_EDITOR
	virtual void StartupModule() override
	{
		FGameDelegates::Get().GetModifyCookDelegate().AddLambda([](TConstArrayView<const ITargetPlatform*>, TArray<FName>& Cook, TArray<FName>& Never)
		{
			const bool bNoComputerVoices = FPlatformMisc::GetEnvironmentVariable(TEXT("SUNSET_NO_AI_VOICES")) == TEXT("1"); TArray<FString> Files; const FString Root = FPaths::ProjectContentDir() / TEXT("Sunset"); int32 N = 0;
			for (const TCHAR* Mask : { TEXT("*.uasset"), TEXT("*.umap") }) IFileManager::Get().FindFilesRecursive(Files, *Root, Mask, true, false, false);
			for (const FString& F : Files) if (FString Package; FPackageName::TryConvertFilenameToLongPackageName(F, Package) && IsLeftover(Package, bNoComputerVoices)) { Never.AddUnique(FName(*Package)); ++N; }
			UE_LOG(LogSunset, Display, TEXT("[cook] %d leftovers stay out of the game%s"), N, bNoComputerVoices ? TEXT(", with the computer voices") : TEXT(""));
		});
	}
#endif
};

DEFINE_LOG_CATEGORY(LogSunset);
IMPLEMENT_PRIMARY_GAME_MODULE(FSunsetModule, Sunset, "Sunset");
