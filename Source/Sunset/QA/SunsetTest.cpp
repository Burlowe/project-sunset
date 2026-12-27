#include "QA/SunsetTest.h"
#include "Sunset.h"
#include "Core/SunsetCity.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/SunsetCharacter.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"

#if SUNSET_TESTS
bool USunsetTestRunner::Option(const TCHAR* Name) { return FParse::Param(FCommandLine::Get(), Name); }
bool USunsetTestRunner::Option(const TCHAR* NameAndEquals, FString& Value) { return FParse::Value(FCommandLine::Get(), NameAndEquals, Value); }
static FString WantedTest() { FString T; USunsetTestRunner::Option(TEXT("SunsetTest="), T); return T; }
#else
bool USunsetTestRunner::Option(const TCHAR* Name) { return false; }
bool USunsetTestRunner::Option(const TCHAR* NameAndEquals, FString& Value) { return false; }
static FString WantedTest() { return FString(); }
#endif
bool USunsetTestRunner::IsTestRun() { return !WantedTest().IsEmpty(); }

void USunsetTest::Check(bool bOk, const FString& What)
{
	(bOk ? Passed : Failed)++; Lines.Add((bOk ? TEXT("OK   ") : TEXT("FAIL ")) + What);
	UE_LOG(LogSunset, Display, TEXT("[test] %s %s"), bOk ? TEXT("OK  ") : TEXT("FAIL"), *What);
}
void USunsetTest::Note(const FString& Key, const FString& Value) { Notes.Add(Key, Value); UE_LOG(LogSunset, Display, TEXT("[test] %s = %s"), *Key, *Value); }
void USunsetTest::Shot(const FString& Name) { FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / TEXT("SunsetTests") / TestName + TEXT("_") + Name + TEXT(".png"), true, false); }

void USunsetTestRunner::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld); const FString Name = WantedTest(); if (Name.IsEmpty() || !InWorld.IsGameWorld()) return;
	for (TObjectIterator<UClass> It; It; ++It) if (It->IsChildOf(USunsetTest::StaticClass()) && !It->HasAnyClassFlags(CLASS_Abstract) && It->GetName().Equals(TEXT("SunsetTest_") + Name, ESearchCase::IgnoreCase)) { Test = NewObject<USunsetTest>(this, *It); break; }
	if (!Test) { UE_LOG(LogSunset, Error, TEXT("[test] unknown test: %s"), *Name); FPlatformMisc::RequestExitWithStatus(false, 2); return; }
	Test->World = &InWorld; Test->TestName = Name;
}

void USunsetTestRunner::Tick(float DeltaTime)
{
	SUNSET_MEMORY("Test");
	Super::Tick(DeltaTime); if (!Test || bWritten) return;
	if (Time < 0) { Time += DeltaTime * 0.5f; if (Time < 0) return; Time = 0; Test->Begin(); }	// two seconds for the world to settle
	Time += DeltaTime; if (!Test->bDone) Test->Step(DeltaTime, Time);
	if (!Test->bDone && Time > Test->TimeLimit()) { Test->Check(false, TEXT("time limit reached")); Test->bDone = true; }
	if (Test->bDone) Write();
}

void USunsetTestRunner::Write()
{
	static const TArray<TCHAR> Esc = { TEXT('\\'), TEXT('"'), TEXT('\n'), TEXT('\r'), TEXT('\t') };	// an escaped apostrophe is not JSON
	bWritten = true; FString J = FString::Printf(TEXT("{\n \"test\": \"%s\", \"passed\": %d, \"failed\": %d, \"seconds\": %.1f,\n \"checks\": ["), *Test->TestName, Test->Passed, Test->Failed, Time);
	for (int32 I = 0; I < Test->Lines.Num(); ++I) J += FString::Printf(TEXT("%s\n  \"%s\""), I ? TEXT(",") : TEXT(""), *Test->Lines[I].ReplaceCharWithEscapedChar(&Esc));
	J += TEXT("\n ],\n \"notes\": {"); int32 K = 0; for (auto& N : Test->Notes) J += FString::Printf(TEXT("%s\n  \"%s\": \"%s\""), K++ ? TEXT(",") : TEXT(""), *N.Key.ReplaceCharWithEscapedChar(&Esc), *N.Value.ReplaceCharWithEscapedChar(&Esc));
	J += TEXT("\n }\n}\n"); FFileHelper::SaveStringToFile(J, *(FPaths::ProjectSavedDir() / TEXT("SunsetTests") / Test->TestName + TEXT(".json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogSunset, Display, TEXT("[test] %s: %s (%d ok, %d failed, %.1f s)"), *Test->TestName, Test->Failed ? TEXT("FAILED") : TEXT("PASSED"), Test->Passed, Test->Failed, Time);
	FPlatformMisc::RequestExitWithStatus(false, Test->Failed ? 1 : 0);
}

void USunsetTest_Smoke::Step(float DeltaTime, float T)
{
	if (T < 3.f) return;
	const ASunsetCharacter* C = ASunsetCharacter::Get(this); const USunsetCity* City = USunsetCity::Get(this);
	Check(C != nullptr, TEXT("player character exists")); Check(City && City->bLoaded, TEXT("city data loaded"));
	if (C) { Check(C->GetCharacterMovement()->IsMovingOnGround(), TEXT("player stands on the ground")); Note(TEXT("player"), C->GetActorLocation().ToString()); }
	Finish();
}
