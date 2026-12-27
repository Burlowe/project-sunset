#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# What stands in a car's way at these places of the finished town?   Tools/vehicle/what_blocks.sh "-18450,-18140 405,-14150"   (cm; places as VehicleCity logs them)
HERE="$(cd "$(dirname "$0")/../.." && pwd -W)"; cd "$HERE"; mkdir -p Saved/Logs; LOG="$HERE/Saved/Logs/what_blocks.log"; export SUNSET_POINTS="$1"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python Tools/heavy.py --name ue_test --lane light --wait 3400 --timeout 200 -- "${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$HERE/ProjectSunset.uproject" /Game/Maps/SantaVela -game -nullrhi -nosound "-ExecCmds=py $HERE/Tools/vehicle/what_blocks.py" -unattended -nosplash -NoCrashDialog "-abslog=$LOG" > Saved/Logs/out_blocks.txt 2>&1
grep -aE "BLOCK|LogPython: Error" "$LOG" | sed 's/^\[[^]]*\]\[[ 0-9]*\]LogPython: //' | sort -u | cut -c1-260 | head -80
