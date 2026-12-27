#!/usr/bin/env bash
# b.sh <script.py> args...: runs a car script in Blender through the light lane
cd "$(dirname "$0")/../../.."; . Tools/env.sh; S=$1; shift
python Tools/heavy.py --lane blender --name cars --timeout ${T_MAX:-300} -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/cars/$S -- "$@" 2>&1 | grep -vE "^(Fra:|Saved:|Time:|Blender |\s*$|.*\| (Remaining|Mem|Sync|Rendering|Path|Sample))|Color management" | tail -${LINES_MAX:-30}
