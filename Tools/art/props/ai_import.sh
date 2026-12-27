#!/usr/bin/env bash
# bash Tools/art/props/ai_import.sh <id> ...    cleaned AI props -> Unreal (/Game/Sunset/Props/SM_<id>), box collision, registry, Saved/ai_props_ready.txt
cd "$(dirname "$0")/../../.."; . Tools/env.sh; export W_MAX=${W_MAX:-5000} LINES_MAX=60
for n in 1 2 3 4; do bash Tools/ue.sh py Tools/art/tech/import_models.py "$@" > Saved/ai_props/import.txt 2>&1; grep -E "TECH|Error|heavy" Saved/ai_props/import.txt | tail -12; grep -q "NOT YET DONE" Saved/ai_props/import.txt || break; done
bash Tools/ue.sh py Tools/art/props/ai_ue.py "$@" 2>&1 | grep -E "AIPROP|Error"; $PY Tools/art/props/ai_registry.py
