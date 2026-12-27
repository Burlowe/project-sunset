#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Is every lane, path, place and parking bay of the finished map free? Runs the game without a GPU.   bash Tools/world/check.sh   -> Saved/world_check.json
HERE="$(cd "$(dirname "$0")/../.." && pwd -W)"; cd "$HERE"; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; LOG="$HERE/Saved/Logs/world_check.log"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python Tools/heavy.py --name world_check --lane light --wait 3400 --timeout 400 -- "$E" "$HERE/ProjectSunset.uproject" /Game/Maps/SantaVela -game -nullrhi -nosound "-ExecCmds=py $HERE/Tools/world/check_game.py" -unattended -nosplash -NoCrashDialog "-abslog=$LOG" > Saved/Logs/worldout_check.txt 2>&1
RC=$?; grep -a '\[heavy\]' Saved/Logs/worldout_check.txt; grep -aE "WORLD|LogPython: Error|Fatal|Assertion" "$LOG" | cut -c1-1200 | tail -30; exit $RC
