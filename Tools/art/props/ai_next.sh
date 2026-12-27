#!/usr/bin/env bash
# bash Tools/art/props/ai_next.sh [least number of new files] [seconds]   waits until raw meshes are there that were not cleaned yet, cleans them, makes one sheet (Saved/ai_props/models_0.jpg)
cd "$(dirname "$0")/../../.."; . Tools/env.sh; T=$(( SECONDS + ${2:-500} ))
while :; do
  NEW=$($PY -c "
import json,os
R='SourceArt/Models/'; O=json.load(open('Saved/ai_props/plan.json'))['all']; m=os.path.getmtime; print(' '.join(i for i in O if os.path.exists(R+'_raw/'+i+'.glb') and (not os.path.exists(R+'props/'+i+'.json') or m(R+'props/'+i+'.json')<m(R+'_raw/'+i+'.glb')) and not os.path.exists(R+'_preview/ai/'+i+'_rejected.json')))" | tr -d '\r')
  [ "$(echo $NEW | wc -w)" -ge "${1:-1}" ] && break; [ $SECONDS -gt $T ] && break; sleep 3
done
tail -2 $(ls -t Saved/ai_props/turn*.log | head -1); [ -z "$NEW" ] && { echo nothing new; exit; }
bash Tools/art/props/run.sh clean_ai $NEW 2>&1 | grep -E "AI |BOX|Error|DONE|line"; $PY Tools/art/props/ai_sheet.py models $NEW
