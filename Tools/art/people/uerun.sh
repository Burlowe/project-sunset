#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Editor Python in the game project with an own log and a long queue wait. usage: uerun.sh py|pygpu <script.py> [args]
ROOT="$(cd "$(dirname "$0")/../../.." && pwd -W)"; HERE="$ROOT"; M="$1"; S="$2"; shift 2; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
mkdir -p "$HERE/Saved/Logs"; LOG="$HERE/Saved/Logs/people_$(basename "$S" .py).log"; C="-unattended -nosplash -nop4 -NoCrashDialog -abslog=$LOG"
P="$(cd "$(dirname "$S")" && pwd -W)/$(basename "$S") $*"; L=()
case "$M" in
  py)    L=(--lane light); A=(-run=pythonscript "-script=$P" -nullrhi -nosound);;
  pygpu) A=(-run=pythonscript "-script=$P" -AllowCommandletRendering -nosound);;
esac
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$ROOT/Tools/heavy.py" --name "people_ue" "${L[@]}" --wait "${W_MAX:-5400}" --timeout "${T_MAX:-900}" -- "$E" "$HERE/ProjectSunset.uproject" "${A[@]}" $C > "$HERE/Saved/Logs/people_out_$$.txt" 2>&1
RC=$?; grep '\[heavy\]' "$HERE/Saved/Logs/people_out_$$.txt"; echo "log: $LOG"
grep -E "PEOPLE|LogPython: Error|LogFbx.*(Error|Warning)|LogSkeletalMesh.*(Error|Warning)|Error:|Fatal|Assertion" "$LOG" | grep -vE "init_unreal|Python Content Module|pip-enabled|ForceEnablePython|Using Python|registering <class|Registered test runner|startup permissions|LogInit: Display|enabled via CVar|externally referenced|unloading" | cut -c1-300 | tail -${LINES_MAX:-60}
exit $RC
