#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Run Unreal for this checkout. usage:
#   Tools/ue.sh py <script.py> [args...]        editor Python without a GPU (imports, level building)
#   Tools/ue.sh pygpu <script.py> [args...]     same, with rendering (needed for captures, some bakes)
#   Tools/ue.sh test <TestName> [map] [args...]  play the game without a GPU and run one automatic test
#   Tools/ue.sh shot <TestName> [map] [args...]  the same with rendering, off screen (for screenshots)
HERE="$(cd "$(dirname "$0")/.." && pwd -W)"; M="$1"; S="$2"; shift 2; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
mkdir -p "$HERE/Saved/Logs"; LOG="$HERE/Saved/Logs/run_${M}_$(basename "$S" .py).log"; C="-unattended -nosplash -nop4 -NoCrashDialog -abslog=$LOG"
case "$M" in
  py)    A=(-run=pythonscript "-script=$(cd "$(dirname "$S")" && pwd -W)/$(basename "$S") $*" -nullrhi -nosound);;
  pygpu) A=(-run=pythonscript "-script=$(cd "$(dirname "$S")" && pwd -W)/$(basename "$S") $*" -AllowCommandletRendering -nosound);;
  test)  MAP="${1:-/Game/Maps/TestMap}"; shift; A=("$MAP" -game -nullrhi -nosound "-SunsetTest=$S" "$@");;
  shot)  MAP="${1:-/Game/Maps/TestMap}"; shift; A=("$MAP" -game -RenderOffScreen -nosound -ResX=1600 -ResY=900 -windowed "-SunsetTest=$S" "$@");;
esac
L=(); case "$M" in py|test) [ "$LANE" = main ] || L=(--lane light);; esac		# LANE=main: the main agent runs urgent tests where no GPU job waits
J="$HERE/Saved/SunsetTests/$S.json"; case "$M" in test|shot) rm -f "$J";; esac
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name "${JOB:-ue_$M}" "${L[@]}" --wait ${W_MAX:-420} --timeout "${T_MAX:-600}" -- "$E" "$HERE/ProjectSunset.uproject" "${A[@]}" $C > "$HERE/Saved/Logs/out_$M.txt" 2>&1
RC=$?; grep '\[heavy\]' "$HERE/Saved/Logs/out_$M.txt"; echo "log: $LOG"
grep -E "LogSunset|LogPython|Error:|Fatal|Assertion|Traceback" "$LOG" | grep -vE "LogInit: Display|LogAutomationTest|init_unreal|Python Content Module|Registered test runner|pip-enabled|startup permissions|ForceEnablePython|registering <class|unittest_runner|Using Python" | cut -c1-260 | tail -${LINES_MAX:-40}
case "$M" in test|shot) if [ -f "$J" ]; then grep -q '"failed": 0,' "$J" || RC=1; else echo "SONUC YOK: test calismadi (harita ya da test adi yanlis, ya da cokme)"; RC=3; fi;; esac
exit $RC
