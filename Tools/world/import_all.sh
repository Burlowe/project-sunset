#!/usr/bin/env bash
# Imports new or changed models of the art teams in small portions, so that the light queue stays free for others.  bash Tools/world/import_all.sh [folder ...] (default: built props buildings)
cd "$(dirname "$0")/../.."; . Tools/env.sh; N=${N:-14}
for round in $(seq 1 ${ROUNDS:-30}); do
  L=$($PY - "$N" ${@:-built props buildings} <<'P'
import json, os, sys
done = json.load(open("Saved/tech/models.json")) if os.path.exists("Saved/tech/models.json") else {}; out = []
for d in sys.argv[2:]:
    for f in sorted(os.listdir("SourceArt/Models/" + d)):
        if f.endswith(".glb") and f[0] != "_":
            k = f"/Game/Sunset/{d[0].upper() + d[1:]}/SM_{f[:-4]}"; m = round(os.path.getmtime(f"SourceArt/Models/{d}/{f}"), 1)
            if (done.get(k) or [0])[0] != m: out.append(f[:-4])
print(" ".join(out[:int(sys.argv[1])]), end=""); print("pending", len(out), file=sys.stderr)
P
)
  [ -z "$L" ] && { echo "all imported"; break; }
  T_MAX=900 LINES_MAX=4 bash Tools/world/py.sh Tools/art/tech/import_models.py $L 2>&1 | grep -E "finished|Error|MISSING" | cut -c1-220
done
