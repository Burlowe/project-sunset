#!/usr/bin/env bash
# Builds the whole town from the plan and the art.   bash Tools/world/build_all.sh [tex] [ground] [built] [models] [ue] [level]      without words: ground ue level
#   tex     ground textures from the ComfyUI pictures            SourceArt/Models/ground/tex
#   ground  town floor (Blender's triangulator) and shore         SourceArt/Models/ground/town.glb, shore.glb
#   built   pier, docks, promenade wall, boats, far shore ...     SourceArt/Models/built
#   models  imports new models of all art teams                   /Game/Sunset/{Built,Props,Buildings}
#   ue      ground textures, materials and meshes in Unreal       /Game/Sunset/Ground
#   level   decides where every prop stands and builds the map    /Game/Maps/SantaVela, Content/Data/night_lights.json
cd "$(dirname "$0")/../.."; . Tools/env.sh; DO=" ${*:-ground ue level} "; has() { [[ "$DO" == *" $1 "* ]]; }
if has tex; then $PY Tools/world/textures.py || exit 1; fi
if has ground; then python Tools/heavy.py --lane blender --name builder --wait 3400 --timeout 900 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/world/ground.py -- --debug 2>&1 | grep -E "GROUND|heavy|Error|line"; $PY Tools/world/terrain.py || exit 1; fi
if has built; then bash Tools/world/built.sh; fi
if has models; then bash Tools/world/import_all.sh; fi
if has ue; then python Tools/world/check_hlsl.py && bash Tools/world/py.sh Tools/world/ground_ue.py || exit 1; fi
if has level; then $PY Tools/world/dress.py && bash Tools/world/py.sh Tools/world/build_level.py; fi
