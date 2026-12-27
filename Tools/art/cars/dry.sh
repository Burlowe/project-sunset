#!/usr/bin/env bash
# dry.sh <cars>: builds the geometry without a picture and without files (seconds, no GPU)
cd "$(dirname "$0")/../../.."; . Tools/env.sh; NOEXPORT=1 "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/cars/run.py -- "$1" none 2>&1 | grep -vE "^Blender|^\s*$" | tail -${LINES_MAX:-25}
