#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
UE_WIN="${UE_ROOT//\//\\}"
# Build the C++ of the checkout this script is in. usage: Tools/build.sh [SunsetEditor|Sunset] ; prints errors only.
HERE="$(cd "$(dirname "$0")/.." && pwd -W)"; T="${1:-SunsetEditor}"; mkdir -p "$HERE/Saved"
python "$HERE/Tools/heavy.py" --name "build" --wait ${W_MAX:-420} --timeout 1200 -- cmd //c "${UE_WIN}\\Engine\\Build\\BatchFiles\\Build.bat" $T Win64 Development "-Project=$HERE/ProjectSunset.uproject" -WaitMutex -MaxParallelActions=8 "-Log=$HERE/Saved/ubt_$T.log" > "$HERE/Saved/build_$T.txt" 2>&1
RC=$?; grep -E "error|Error:|fatal|Result:|\[heavy\]|Live Coding" "$HERE/Saved/build_$T.txt" | grep -viE "0 error" | sort -u | head -${LINES_MAX:-40}; exit $RC
