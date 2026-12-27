#pragma once
#include "CoreMinimal.h"
#include "HAL/LowLevelMemTracker.h"

DECLARE_LOG_CATEGORY_EXTERN(LogSunset, Log, All);

/** Start options for automatic tests (-SunsetTest=... and the like). Tools/package.sh --no-tests sets this to 0: then they do nothing. */
#ifndef SUNSET_TESTS
#define SUNSET_TESTS 1
#endif

/** Names what a part of the game allocates, for runs with -llm -llmcsv (Saved/Profiling/LLM). Costs nothing without them and is not in the shipping game. */
#define SUNSET_MEMORY(Part) LLM_SCOPE_BYNAME(TEXT("Sunset/" Part))
