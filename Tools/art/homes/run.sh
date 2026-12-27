SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -W)}"
# bash Tools/art/homes/run.sh id id ...   (env VIEWS=front,close NIGHT=1 NOPREVIEW=1)
cd "${SUNSET_ROOT}" && . Tools/env.sh
python Tools/heavy.py --lane blender --name homes --timeout 580 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python "Tools/art/homes/build.py" -- "$@" 2>&1 | grep -E "KIT|heavy\]|Error|error|File|line|Trace|^  |Timeout|Thread|most recent" | grep -vE "Info:|Saved" | tail -${LINES_MAX:-25}
