#!/usr/bin/env bash
# Measure the speed of the game inside one turn of the queue. usage: Tools/perf/run.sh <tag> <plan.txt> [args] [ + <tag> <plan.txt> [args] ...]
# "Tools/perf/run.sh -" reads the jobs from Tools/perf/next.txt when the turn comes. Results: Saved/perf/<tag>.json; python Tools/perf/table.py <tag> prints them.
HERE="$(cd "$(dirname "$0")/../.." && pwd -W)"; mkdir -p "$HERE/Saved/perf/csv" "$HERE/Saved/perf/pictures" "$HERE/Saved/Logs"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$HERE/Tools/heavy.py" --name "perf" --min-ram 8 --wait ${W_MAX:-9000} --timeout ${T_MAX:-1500} -- python "$HERE/Tools/perf/turn.py" "$@"
