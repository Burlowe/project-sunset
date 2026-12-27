#!/usr/bin/env bash
# Everything new since the last time: texture sets, signs, Unreal textures, material instances, models.   Tools/art/tech/refresh.sh [words for import_models.py]
cd "$(dirname "$0")/../../.."; . Tools/env.sh; $PY Tools/art/tech/pbr.py 2>&1 | grep -E "PBR|HATA"; $PY Tools/art/tech/signs.py 2>&1 | grep -E "HATA|signs:"
run() { for i in 1 2 3 4 5 6; do bash Tools/ue.sh py "$@"; R=$?; [ $R -ne 97 ] && return $R; done; }
export LINES_MAX=${LINES_MAX:-12}; run Tools/art/tech/textures_ue.py; run Tools/art/tech/instances_ue.py
for n in 1 2 3 4 5 6 7 8; do run Tools/art/tech/import_models.py "$@" | tee Saved/tech/refresh_last.txt; grep -q "NOT YET DONE" Saved/tech/refresh_last.txt || break; [ "${1:0:5}" = "--all" ] && shift; done
