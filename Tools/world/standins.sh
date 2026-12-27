#!/usr/bin/env bash
# bash Tools/world/built.sh [ids]     env NOPREVIEW=1
cd "$(dirname "$0")/../.."; . Tools/env.sh
python Tools/heavy.py --lane blender --name builder --timeout 560 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/world/standins.py -- "$@" 2>&1 | grep -E "KIT|heavy\]|Error|error|line |Trace|^  " | grep -vE "Info:|Saved" | tail -${LINES_MAX:-30}
