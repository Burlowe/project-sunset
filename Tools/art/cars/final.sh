#!/usr/bin/env bash
# Final studio pictures with Cycles (GPU queue): SourceArt/Models/vehicles/_preview/<car>_<view>_final.png
cd "$(dirname "$0")/../../.."; . Tools/env.sh
NOEXPORT=1 python Tools/heavy.py --name cars_cycles --wait 14000 --timeout 1700 -- "$BLENDER" --background --factory-startup --python Tools/art/cars/run.py -- ${1:-meridian,strix,police,ridgeback,drover,taxi,pico,hauler} ${2:-f34,r34,side,front,rear,inside} CYCLES studio ${3:-96} 2>&1 | grep -E "heavy|CAR|rror|line " | cut -c1-200
