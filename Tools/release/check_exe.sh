#!/usr/bin/env bash
# See check_exe.py. usage: bash Tools/release/check_exe.sh <build> test|shot|none <TestName> [map] [start options...]
HERE="$(cd "$(dirname "$0")" && pwd -W)"; L=(); [ "$2" = test ] && L=(--lane light)
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/../heavy.py" --name "ue_$([ "$2" = test ] && echo test || echo shot)" "${L[@]}" --wait ${W_MAX:-5000} --timeout 330 -- python "$HERE/check_exe.py" "$@"
