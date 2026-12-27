#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Editor Python without a GPU like "Tools/ue.sh py", but it waits longer for its turn and keeps its own output files.  bash Tools/world/py.sh <script.py> [args]
HERE="$(cd "$(dirname "$0")/../.." && pwd -W)"; cd "$HERE"; S="$1"; shift; N=$(basename "$S" .py); E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; LOG="$HERE/Saved/Logs/world_$N.log"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python Tools/heavy.py --name "${JOB:-world_$N}" ${LANE_ARGS---lane light} --wait 3400 --timeout "${T_MAX:-900}" -- "$E" "$HERE/ProjectSunset.uproject" -run=pythonscript "-script=$HERE/$S $*" -nullrhi -nosound -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$LOG" > "Saved/Logs/worldout_$N.txt" 2>&1
RC=$?; grep -a '\[heavy\]' "Saved/Logs/worldout_$N.txt"; grep -aE "WORLD|LogPython: (Error|Warning)|Fatal|Assertion|TECH.*(finished|Error|MISSING)" "$LOG" | cut -c1-${WIDE:-260} | tail -${LINES_MAX:-25}; exit $RC
