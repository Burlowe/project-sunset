#include "Core/SunsetEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

USunsetEvents* USunsetEvents::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<USunsetEvents>() : nullptr;
}
