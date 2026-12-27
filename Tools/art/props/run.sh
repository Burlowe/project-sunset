#!/usr/bin/env bash
# Tools/art/props/run.sh <veg|street|clean_ai> id* ... [+fast]     builds props in Blender through the light queue
cd "$(dirname "$0")/../../.."; . Tools/env.sh; S=$1; shift
python Tools/heavy.py --lane blender --name props --timeout ${T_MAX:-540} -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/props/$S.py -- "$@" 2>&1 | grep -vE "render  +\| Saved|^(Fra:|Saved:|Time:|INFO|Blender 5|glTF|[0-9:]+ \| INFO|$)" | tail -60
