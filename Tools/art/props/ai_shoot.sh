#!/usr/bin/env bash
UE_ROOT="${UE_ROOT:-C:/Program Files/Epic Games/UE_5.9}"
# bash Tools/art/props/ai_shoot.sh   takes the pictures of the stage level that was built before with
#   STAGE=aip HOURS=day,golden $PY Tools/art/tech/stage.py model:<id>,<id> [model:...] --dry      (light lane; "--dry" leaves the level and its list, because STAGE is set)
# Run it as: python Tools/heavy.py --name ai_props_stage --timeout 330 --wait 9000 -- bash Tools/art/props/ai_shoot.sh      It does nothing when there is no new level, so it may wait in the queue early.
cd "$(dirname "$0")/../../.."; R="$(pwd -W)"; J="$R/Saved/tech/stage_aip.json"; D="$R/Saved/ai_props/last_shot"
[ -f "$J" ] && { [ ! -f "$D" ] || [ "$J" -nt "$D" ]; } || { echo "no new stage level"; exit 0; }
touch "$D"; MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" "${UE_ROOT}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$R/ProjectSunset.uproject" /Game/Sunset/TechTest/Stage_aip -SunsetStage=aip -game -RenderOffScreen -nosound -ResX=1600 -ResY=900 -windowed "-ExecCmds=py $R/Tools/art/tech/stage_ue.py" -unattended -nosplash -NoCrashDialog "-abslog=$R/Saved/Logs/tech_stage_aip.log" > /dev/null 2>&1
echo "code $?"; ls -t "$R"/Saved/tech/shots/model_* | head -8
