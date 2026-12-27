#!/usr/bin/env bash
# Tools/art/queue.sh <image|model3d> <jobs.json> <per turn>   runs a job list in small turns so that builds get their share
cd "$(dirname "$0")/../.."; . Tools/env.sh
$PY -c "
import json,sys; ids=[j['id'] for j in json.load(open(sys.argv[1]))['jobs']]; n=int(sys.argv[2])
for i in range(0,len(ids),n): print(','.join(ids[i:i+n]))" "$2" "$3" | tr -d '\r' > "Saved/comfy/turns_$(basename $2 .json).txt"
while read -r T; do
  NEED=$($PY -c "
import json,os,sys
k=sys.argv[1]; S=json.load(open(sys.argv[2])); d=S.get('defaults',{}); f=lambda i: f\"SourceArt/ComfyUI/{d.get('out','')}/{i}.png\" if k=='image' else f'SourceArt/Models/_raw/{i}.glb'
print(','.join(i for i in sys.argv[3].split(',') if not os.path.exists(f(i))))" $1 $2 "$T" | tr -d '\r')
  [ -z "$NEED" ] && continue
  python Tools/heavy.py --name "comfy_$1" --timeout 900 --wait 3000 -- $PY Tools/art/comfy.py $1 $2 "$NEED" < /dev/null
done < "Saved/comfy/turns_$(basename $2 .json).txt"
echo "KUYRUK BITTI $1 $2"
