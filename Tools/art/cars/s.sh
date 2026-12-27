#!/usr/bin/env bash
# s.sh out cols width names...: contact sheet of previews (names without .png)
. "$(dirname "$0")/../../env.sh"; P="$(cd "$(dirname "$0")/../../.." && pwd -W)/SourceArt/Models/vehicles/_preview"; o=$1; c=$2; w=$3; shift 3; L=(); for n in "$@"; do L+=("$P/$n.png"); done; "$PY" "$(cd "$(dirname "$0")" && pwd -W)/sheet.py" "$P/$o.png" $c $w "${L[@]}"
