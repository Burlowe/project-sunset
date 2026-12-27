#!/usr/bin/env bash
SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -W)}"
# The packaged game with the measuring test of this checkout: hard links to a finished package (no disk space) and our own game executable beside its content.
# usage: Tools/build.sh Sunset && Tools/perf/exe.sh [name of the package in Builds]
HERE="$(cd "$(dirname "$0")/../.." && pwd)"; FROM="${SUNSET_ROOT}/Builds/${1:-deneme1}/Windows"; TO="$HERE/Saved/exe/Windows"; B="ProjectSunset/Binaries/Win64"
[ -f "$FROM/ProjectSunset/Content/Paks/global.utoc" ] || { echo "paket yok: $FROM"; exit 1; }; [ -f "$HERE/Binaries/Win64/Sunset.exe" ] || { echo "once Tools/build.sh Sunset"; exit 1; }
rm -rf "$HERE/Saved/exe"; mkdir -p "$HERE/Saved/exe" && cp -rl "$FROM" "$TO" && rm -f "$TO/$B"/Sunset*.exe && cp "$HERE/Binaries/Win64/Sunset.exe" "$TO/$B/Sunset.exe" && ls "$TO/$B"
