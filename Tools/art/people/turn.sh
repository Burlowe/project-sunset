#!/usr/bin/env bash
# One ComfyUI turn (run through heavy.py): turn.sh "<front ids>" "<back ids>" "<3d ids>"   ("-" = none). Late wishes: ids in _raw/extra_front.txt, extra_back.txt, extra_3d.txt (used once)
cd "$(dirname "$0")/../../.."; . Tools/env.sh; X=SourceArt/Characters/_raw
f() { local e="$(cat $X/extra_$1.txt 2>/dev/null)"; rm -f $X/extra_$1.txt; local a="$2"; [ "$a" = "-" ] && a=""; [ -n "$e" ] && a="$a${a:+,}$e"; echo "$a"; }
A="$(f front "$1")"; [ -n "$A" ] && $PY Tools/art/people/dress.py Tools/art/jobs/people.json "$A"
A="$(f back "$2")"; [ -n "$A" ] && $PY Tools/art/people/dress.py Tools/art/jobs/people_back.json "$A"
A="$(f 3d "$3")"; [ -n "$A" ] && $PY Tools/art/people/people3d.py "$A"
exit 0
