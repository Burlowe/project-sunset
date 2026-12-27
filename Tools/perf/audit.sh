#!/usr/bin/env bash
SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -W)}"
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Lists what the map consists of (Saved/perf/audit.json). Runs with the main folder's editor build, because a fresh worktree has none. No GPU.
P="$(cd "$(dirname "$0")/../.." && pwd -W)"; R="${SUNSET_ROOT}"; mkdir -p "$P/Saved/perf" "$P/Saved/Logs"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$P/Tools/heavy.py" --name ue_py --lane light --wait 5000 --timeout 900 -- "${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$R/ProjectSunset.uproject" -run=pythonscript "-script=$P/Tools/perf/${1:-audit_ue.py} ${*:2}" -nullrhi -nosound -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$P/Saved/Logs/${1:-audit_ue.py}.log" > "$P/Saved/audit_out.txt" 2>&1
RC=$?; grep '\[heavy\]' "$P/Saved/audit_out.txt"; grep -E "PERF|LogPython: Error|Traceback|Error:" "$P/Saved/Logs/${1:-audit_ue.py}.log" | cut -c1-220 | tail -30; exit $RC
