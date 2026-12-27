#!/usr/bin/env bash
# Tools/art/services/run.sh <id ...> [nopreview] [views=a,b]   builds buildings of the services team through the light queue
cd "$(dirname "$0")/../../.."; . Tools/env.sh
python Tools/heavy.py --lane blender --name services --timeout 560 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/services/build.py -- "$@" 2>&1 | grep -v -E "Shadow buffer|^(Fra:|Saved:|Time:|Blender |$|Info:|.*INFO|.*glTF|Warning: )" | tail -${TAIL:-25}
