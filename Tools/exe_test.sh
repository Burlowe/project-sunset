#!/usr/bin/env bash
SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -W)}"
# Run one automatic test in a packaged game (Development or Shipping), with its own empty save folder. usage: Tools/exe_test.sh <build> test|shot <TestName> [map] [args...]
# The result comes from the file the test writes (<user folder>/Saved/SunsetTests/<TestName>.json) and from the exit code: a Shipping game writes no log.
ROOT="$(cd "$(dirname "$0")/.." && pwd -W)"; [ -d "$ROOT/Builds/$1" ] || ROOT="${SUNSET_ROOT}"; B="$1"; M="$2"; S="$3"; MAP="${4:-/Game/Maps/SantaVela}"; shift 4 2>/dev/null || shift 3
D="$ROOT/Builds/$B/Windows/ProjectSunset/Binaries/Win64"; U="$ROOT/Saved/exe/$B/$S"; J="$U/Saved/SunsetTests/$S.json"; mkdir -p "$U"; rm -f "$U/log.txt" "$J"; L=(); X="$D/Sunset-Win64-Shipping.exe"; [ -f "$X" ] || X="$D/Sunset.exe"
case "$M" in test) L=(--lane light); A=(-nullrhi);; shot) A=(-RenderOffScreen -ResX=${RX:-1600} -ResY=${RY:-900} -windowed);; esac
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" python "$ROOT/Tools/heavy.py" --name "ue_$M" "${L[@]}" --wait ${W_MAX:-5000} --timeout ${T_EXE:-445} -- "$X" "$MAP" "${A[@]}" -nosound "-SunsetTest=$S" "$@" -unattended -nosplash "-userdir=$U" "-abslog=$U/log.txt" > "$U/out.txt" 2>&1
RC=$?; grep '\[heavy\]' "$U/out.txt"; grep -aE "Error:|Fatal|Assertion|Ensure" "$U/log.txt" 2>/dev/null | sed 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-230 | sort | uniq -c | sort -nr | head -${LINES_MAX:-14}
python - "$J" "$S" "$RC" <<'P'
import json, os, sys
f, s, rc = sys.argv[1:4]
if not os.path.exists(f): print(f"EXE {s}: KALDI, sonuc dosyasi yok (kod {rc}): test adi ya da harita yanlis, cokme ya da sure doldu"); sys.exit(3)
j = json.load(open(f, encoding="utf-8")); ok = j["failed"] == 0 and j["passed"] > 0 and rc == "0"
for c in j["checks"]:
    if not c.startswith("OK"): print("  ", c[:230])
print(f"EXE {s}: {'GECTI' if ok else 'KALDI'} ({j['passed']} iyi, {j['failed']} kotu, {j['seconds']} sn, kod {rc})"); sys.exit(0 if ok else 1)
P
