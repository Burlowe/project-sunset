#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Plays automatic tests of the integration worktree (.wt/integ) with the new clips, without writing into that worktree: Saved goes to kimodo/_raw/uetest. usage: playtest.sh <Test> [map]
HERE="$(cd "$(dirname "$0")/../../.." && pwd -W)"; T="$1"; MAP="${2:-/Game/Maps/TestMap}"; U="$HERE/SourceArt/Animations/kimodo/_raw/uetest"; mkdir -p "$U/log"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name ue_test --lane light --wait ${W_MAX:-3000} --timeout 330 -- "${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$HERE/.wt/integ/ProjectSunset.uproject" "$MAP" -game -nullrhi -nosound "-SunsetTest=$T" "-UserDir=$U/" -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$U/log/$T.log" > "$U/log/$T.out" 2>&1; echo "rc $?"
find "$U" -name "$T.json" | head -2
