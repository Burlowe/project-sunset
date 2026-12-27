#!/usr/bin/env bash
# Tools/art/props/ai_watch.sh [minutes]   cleans every AI object as soon as it lies in SourceArt/Models/_raw, then refreshes the sheets and PROPS.md. Stops when all of objects3d.json are done or the time is over.
# The front (yaw) must be judged by eye afterwards: look at SourceArt/Models/_preview/ai/_turn_*.png (first column = seen from +X, must show the front). Wrong ones go into Tools/art/props/ai_fix.json:
# {"atm": {"yaw": 90}, "cooler": {"reject": "why"}} (also: "tilt": [x, y] degrees, "level": false, "square": false, "size": metres, "tris": n, "keep": true), then: run.sh clean_ai atm; $PY clean_sheet.py; $PY props_md.py
cd "$(dirname "$0")/../../.."; . Tools/env.sh; END=$(( $(date +%s) + 60 * ${1:-60} ))
while [ "$(date +%s)" -lt "$END" ]; do
  NEW=$($PY -c "
import json,os
D='SourceArt/Models/'; J=[j['id'] for j in json.load(open('Tools/art/jobs/objects3d.json'))['jobs']]; F=lambda i: D+'_raw/'+i+'.glb'; R=lambda i: D+'props/'+i+'.json' if os.path.exists(D+'props/'+i+'.json') else D+'_preview/ai/'+i+'_rejected.json'
print(' '.join(i for i in J if os.path.exists(F(i)) and (not os.path.exists(R(i)) or os.path.getmtime(R(i))<os.path.getmtime(F(i)))))" | tr -d '\r')
  if [ -n "$NEW" ]; then echo "yeni: $NEW"; bash Tools/art/props/run.sh clean_ai $NEW; $PY Tools/art/props/clean_sheet.py; $PY Tools/art/props/props_md.py; fi
  LEFT=$($PY -c "
import json,os; print(sum(not os.path.exists('SourceArt/Models/_raw/'+j['id']+'.glb') for j in json.load(open('Tools/art/jobs/objects3d.json'))['jobs']))" | tr -d '\r'); [ "$LEFT" = 0 ] && [ -z "$NEW" ] && break; sleep 45
done; echo "kalan ham dosya: $LEFT"
