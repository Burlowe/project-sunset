#!/usr/bin/env bash
# Tools/art/downtown/run.sh <script.py> [ids] [--views=a,b] [--nopic]
cd "$(dirname "$0")/../../.."; . Tools/env.sh; F=$1; shift
$PY -m py_compile Tools/art/downtown/dt.py Tools/art/downtown/$F || exit 1
python Tools/heavy.py --lane blender --name downtown --timeout 300 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/downtown/$F -- "$@" 2>&1 | grep -v "^Fra:\|^Saved\|^ Time\|^$\|Fra:1\|INFO\|glTF\|render " | tail -${LINES_MAX:-25}
