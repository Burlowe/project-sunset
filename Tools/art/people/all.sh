#!/usr/bin/env bash
# Everything that is ready: fit (two at a time) and FBX for the given ids, or for all characters whose 3D clothing exists and is newer than their FBX.   all.sh [ids]
cd "$(dirname "$0")/../../.."; . Tools/env.sh; R=SourceArt/Characters/_raw
if [ -n "$1" ]; then L="${1//,/ }"; else L=""; for f in $R/cloth/*_crop.json; do i=$(basename $f _crop.json); [ -f SourceArt/ComfyUI/people/${i}_back.png ] && [ $f -nt SourceArt/Characters/FBX/${i}_LOD3.fbx ] && L="$L $i"; done; fi
[ -z "$L" ] && echo "nothing to do" && exit 0
echo "fit: $L"; echo $L | tr ' ' '\n' | xargs -P 2 -I{} sh -c '"$0" Tools/art/people/fit.py {} > '$R'/fit/{}.log 2>&1 || echo "FAILED {}"' "$PY"
python Tools/heavy.py --lane blender --name people --timeout 900 --wait 5000 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python Tools/art/people/build.py -- $(echo $L | tr ' ' ',') 2>&1 | grep -E "^OK.*LOD 0|Error|heavy|line"
