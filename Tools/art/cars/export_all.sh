#!/usr/bin/env bash
# Builds all cars and writes the GLB files and vehicle_parts JSON (no pictures).
cd "$(dirname "$0")/../../.."; . Tools/env.sh
for L in meridian,strix,ridgeback,police taxi,pico,hauler,drover; do "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/cars/run.py -- $L none 2>&1 | grep -E "CAR|rror|WARN|line " | cut -c1-420 & done; wait
