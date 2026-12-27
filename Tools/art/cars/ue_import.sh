#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Imports the cars into Unreal with a long wait in the light queue. usage: ue_import.sh [car ...] [--all] [--check]
cd "$(dirname "$0")/../../.."; R="$(pwd -W)"; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; L="$R/Saved/Logs/cars_import.log"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$R/Tools/heavy.py" --name cars_import --lane light --wait 5000 --timeout 900 -- "$E" "$R/ProjectSunset.uproject" -run=pythonscript "-script=$R/Tools/art/cars/${S:-import_cars.py} $*" -nullrhi -nosound -unattended -nosplash -nop4 -NoCrashDialog "-abslog=$L" > "$R/Saved/Logs/out_cars_import.txt" 2>&1; echo "kod $?"
grep -E "CARS|Error:|Fatal|Traceback" "$L" | grep -v "CARS pipeline" | cut -c1-300 | tail -40
