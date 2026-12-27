#!/usr/bin/env bash
SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -W)}"
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
UE_WIN="${UE_ROOT//\//\\}"
# Windows EXE of the checkout this script is in -> <main folder>/Builds/<name>. The name must be new: a build is never overwritten or deleted here.
# usage: Tools/package.sh <name> [Development|Shipping] [--no-tests] [--no-ai-voices]
#   Shipping is the build for the public: no console, no log, no network port. The start option -SunsetTest=<name> still works in it, so that the very files that go out can be tested
#   (Tools/exe_test.sh, Tools/release/check_exe.sh); --no-tests switches it off.
#   --no-ai-voices leaves out the lines spoken by Higgs TTS 3; the game then runs with subtitles. Default: with voices.
# The editor tool plugins (MCP) are switched off while cooking: their assets cannot go into a game and made the cook fail.
HERE="$(cd "$(dirname "$0")/.." && pwd -W)"; ROOT="${SUNSET_ROOT}"; N=deneme; CONF=Development; TESTS=1; VOICES=1; n=0
for a in "$@"; do case "$a" in Development|Shipping) CONF=$a;; --no-tests) TESTS=0;; --no-ai-voices) VOICES=0;; -*) echo "unknown option $a"; exit 2;; *) N="$a"; n=$((n+1));; esac; done; [ $n -gt 1 ] && { echo "one name, please"; exit 2; }
OUT="$ROOT/Builds/$N"; LOG="$HERE/Saved/paket_$N.txt"; mkdir -p "$HERE/Saved"
[ -e "$OUT/Windows" ] && { echo "$OUT/Windows exists: choose a new name, or remove the old build yourself"; exit 2; }
UBT="-ProjectDefine:SUNSET_TESTS=$TESTS"; COOK="-DisablePlugins=ToolsetRegistry,ModelContextProtocol,EditorToolset,SceneCaptureToolset,NiagaraToolsets,PerfToolset"
W=(); [ $VOICES = 0 ] && { export SUNSET_NO_AI_VOICES=1; W=(python "$HERE/Tools/release/without_voices.py" "$HERE/Content/Data/voices.json" --); }
mkdir -p "$OUT"
MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name "build_paket" --wait 14000 --timeout 7200 -- "${W[@]}" cmd /c "${UE_WIN}\\Engine\\Build\\BatchFiles\\RunUAT.bat" BuildCookRun "-project=$HERE/ProjectSunset.uproject" -noP4 -utf8output -unattended -nocompileuat -platform=Win64 -clientconfig=$CONF -target=Sunset "-ubtargs=$UBT" -build -cook -stage -pak -iostore -prereqs -nodebuginfo "-AdditionalCookerOptions=$COOK" -archive "-archivedirectory=$OUT" > "$LOG" 2>&1
RC=$?; grep -aE "BUILD SUCCESSFUL|BUILD FAILED|AutomationTool exiting|\[heavy\]|command time|Cook.*(error|warning)\(s\)|\[cook\]" "$LOG" | tail -14 | cut -c1-200; grep -aE "Error:|error C|LNK[0-9]+" "$LOG" | sed 's/^.*\(Log[A-Za-z]*: Error\)/\1/' | cut -c1-230 | sort | uniq -c | sort -nr | head -25
[ $RC = 0 ] && { python "$HERE/Tools/release/finish.py" "$OUT/Windows" $([ $CONF = Shipping ] && echo --shipping); RC=$?; echo "$CONF tests=$TESTS voices=$VOICES $(git -C "$HERE" log -1 --format='%h %cd' --date=iso-strict)" > "$OUT/build_info.txt"; }
du -sh "$OUT" 2>/dev/null; exit $RC
