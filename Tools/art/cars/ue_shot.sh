#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# Builds the car stage and takes the pictures in Unreal (GPU queue): SourceArt/Models/vehicles/_preview/ue_*.png
cd "$(dirname "$0")/../../.."; R="$(pwd -W)"; rm -f Content/Sunset/Vehicles/_Stage.umap; S=stage_cars.py bash Tools/art/cars/ue_import.sh build; E="${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$R/Tools/heavy.py" --name cars_stage --wait 5000 --timeout 600 -- "$E" "$R/ProjectSunset.uproject" /Game/Sunset/Vehicles/_Stage -game -RenderOffScreen -nosound -ResX=1600 -ResY=900 -windowed "-ExecCmds=py $R/Tools/art/cars/stage_cars.py" -unattended -nosplash -NoCrashDialog "-abslog=$R/Saved/Logs/cars_stage.log" > "$R/Saved/Logs/out_cars_stage.txt" 2>&1; grep heavy "$R/Saved/Logs/out_cars_stage.txt"; grep -E "CARS|Fatal" "$R/Saved/Logs/cars_stage.log" | tail -5
