#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# The 14 fixed views of the QA test "Tour" with traffic and people, played from the merged checkout .wt/integ (it must be built).
#   bash Tools/world/tour.sh <name> [hour=18.6] [clear|rain|...] [tam|kisa]      -> Saved/env/<name>/*.png
HERE="$(cd "$(dirname "$0")/../.." && pwd -W)"; P="$HERE/.wt/integ"; N="$1"; H="${2:-18.6}"; W="${3:-clear}"; S="${4:-tam}"; O="$HERE/Saved/env/$N"; mkdir -p "$O"; LOG="$HERE/Saved/Logs/tour_$N.log"; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name ue_shot --wait ${W_MAX:-5000} --timeout 330 -- "$E" "$P/ProjectSunset.uproject" /Game/Maps/SantaVela -game -RenderOffScreen -nosound -ResX=1600 -ResY=900 -windowed -SunsetTest=Tour "-TourHour=$H" "-TourSet=$S" "-ExecCmds=sunset.Weather $W, r.Shadow.Virtual.AllowScreenOverflowMessages 0" -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$LOG" > "$HERE/Saved/Logs/tour_$N.txt" 2>&1
RC=$?; cp -p "$P"/Saved/SunsetTests/Tour_*.png "$P"/Saved/SunsetTests/Tour.json "$O/" 2>/dev/null; grep '\[heavy\]' "$HERE/Saved/Logs/tour_$N.txt"; grep -aE "LogSunsetTest|SONUC|Fatal|Overflow|overflow" "$LOG" | cut -c1-200 | tail -12; ls "$O" | wc -l; exit $RC
