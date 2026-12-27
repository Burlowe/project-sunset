#!/bin/bash
# Tools/art/deco/run.sh <id> [...] [--nopics] [--shots=a,b]   builds and renders through the light Blender lane
cd "$(dirname "$0")/../../.."; . Tools/env.sh
"$PY" Tools/heavy.py --lane blender --name deco --timeout 420 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/deco/build.py -- "$@" 2>&1 | grep -v -E "^(Fra:|Saved:|Time:|Blender 5|\s*$|Blender quit|INFO|Error: Shadow|Shadow buffer|[0-9:]+ \| INFO)" | tail -160
