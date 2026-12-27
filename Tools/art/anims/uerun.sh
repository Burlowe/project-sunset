#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# like Tools/ue.sh pygpu, but waits longer for its turn: uerun.sh <script.py> [args]
HERE="$(cd "$(dirname "$0")/../../.." && pwd -W)"; S="$1"; shift; LOG="$HERE/Saved/Logs/anims_$(basename "$S" .py).log"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name anims_ue --wait 5400 --timeout 1200 -- "${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$HERE/ProjectSunset.uproject" -run=pythonscript "-script=$HERE/$S $*" -AllowCommandletRendering -nosound -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$LOG" > "$HERE/Saved/Logs/out_anims.txt" 2>&1
RC=$?; grep '\[heavy\]' "$HERE/Saved/Logs/out_anims.txt"; grep -E "ANIMS|Traceback|Error:" "$LOG" | cut -c1-260 | tail -80; exit $RC
