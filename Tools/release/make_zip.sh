#!/usr/bin/env bash
SUNSET_ROOT="${SUNSET_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -W)}"
# Packs a finished public build into zip files below 1.9 GB that Windows itself can unpack, all into the same folder, with a list of checksums.
# usage: Tools/release/make_zip.sh <name of the build in Builds/> [version]      -> Builds/<name>/zip/
# It refuses a build that was played (any folder named Saved), that is not Shipping, that holds a file which was not there at packaging time
# (Builds/<name>/files.txt), or in which Tools/release/audit.py finds something.
HERE="$(cd "$(dirname "$0")" && pwd -W)"; ROOT="${SUNSET_ROOT}"; B="${1:?name of the build}"; D="$ROOT/Builds/$B/Windows"; A="$HERE/audit.py"; [ -f "$A" ] || A="$ROOT/Tools/release/audit.py"
[ -f "$D/Sunset.exe" ] || { echo "no build in $D"; exit 2; }
S="$(find "$D" -type d -iname Saved | head -3)"; [ -n "$S" ] && { echo "REFUSED, this build was played, there is private data in: $S"; exit 3; }
grep -q "^Shipping " "$ROOT/Builds/$B/build_info.txt" 2>/dev/null || { echo "REFUSED, not a public build: $(cat "$ROOT/Builds/$B/build_info.txt" 2>/dev/null || echo 'no build_info.txt')"; exit 3; }
python - "$D" "$ROOT/Builds/$B/files.txt" <<'P' || exit 3
import os, sys
d, l = sys.argv[1:3]
if not os.path.exists(l): sys.exit("REFUSED, files.txt of the packaging step is missing")
want = {r: int(s) for s, r in (x.rstrip("\n").split("\t") for x in open(l, encoding="utf-8"))}; have = {os.path.relpath(os.path.join(a, f), d).replace("\\", "/"): os.path.getsize(os.path.join(a, f)) for a, _, F in os.walk(d) for f in F}
bad = [f"not from the packaging: {r}" for r in have if r not in want] + [f"missing: {r}" for r in want if r not in have] + [f"size changed: {r}" for r in want if r in have and have[r] != want[r]]
if bad: sys.exit("REFUSED, " + "; ".join(bad[:12]))
P
[ -f "$A" ] || { echo "REFUSED, Tools/release/audit.py is missing"; exit 3; }
python "$A" "$D" --json "$ROOT/Builds/$B/audit.json" || { echo "REFUSED, the audit found something: $ROOT/Builds/$B/audit.json"; exit 3; }
python - "$D" "$ROOT/Builds/$B/zip" "${2:-0.1}" <<'P'
import hashlib, os, sys, time, zipfile
src, out, ver = sys.argv[1:4]; LIMIT = 1_892_000_000; TOP = "Project Sunset"; os.makedirs(out, exist_ok=True)
if os.listdir(out): sys.exit(f"{out} is not empty: move the old files away first")
F = sorted(((os.path.getsize(os.path.join(d, f)), os.path.relpath(os.path.join(d, f), src).replace("\\", "/")) for d, _, fs in os.walk(src) for f in fs), reverse=True)
if F[0][0] > LIMIT: sys.exit(f"{F[0][1]} alone is {F[0][0] / 1e9:.2f} GB: set MaxIoStorePartitionSizeMB in Config/DefaultGame.ini")
# the program and the small files go into part 1, the big containers fill it up and then the next parts
big = [x for x in F if x[0] > 50_000_000 and x[1].endswith((".ucas", ".pak"))]; parts = [[x for x in F if x not in big]]
for x in big:                                     # largest first, each into the first part with room
    p = next((p for p in parts if sum(s for s, _ in p) + x[0] <= LIMIT), None)
    if p is None: p = []; parts.append(p)
    p.append(x)
n = len(parts); sums = []; t0 = time.time()
for i, P in enumerate(parts, 1):
    z = f"{out}/ProjectSunset-{ver}" + (f"-parca{i}" if n > 1 else "") + ".zip"
    with zipfile.ZipFile(z, "w", allowZip64=False, compresslevel=6) as Z:
        if i > 1: Z.writestr(f"{TOP}/OKU_parca{i}.txt", f"\ufeffBu, {n} parçanın {i}. parçasıdır ve tek başına çalışmaz.\r\nBütün parçaları aynı klasöre çıkar. Nasıl başlatılır: 1. parçadaki BENIOKU.txt\r\n".encode("utf-8"))
        for s, r in sorted(P, key=lambda x: x[1]): Z.write(f"{src}/{r}", f"{TOP}/{r}", zipfile.ZIP_STORED if r.endswith((".ucas", ".pak")) else zipfile.ZIP_DEFLATED)
    h = hashlib.sha256()
    with open(z, "rb") as f:
        while b := f.read(1 << 24): h.update(b)
    sums.append(f"{h.hexdigest()}  {os.path.basename(z)}"); print(f"{os.path.basename(z)}: {os.path.getsize(z) / 1e9:.3f} GB, {len(P)} files")
    if os.path.getsize(z) >= 1_900_000_000: sys.exit("a part is too big")
with open(f"{out}/SHA256SUMS.txt", "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(sums) + "\n")
# proof: together the parts hold every file, unchanged
seen = {}
for l in sums:
    with zipfile.ZipFile(f"{out}/{l.split('  ')[1]}") as Z:
        if Z.testzip(): sys.exit("a zip is damaged")
        for e in Z.infolist():
            if e.filename in seen: sys.exit(f"twice: {e.filename}")
            seen[e.filename] = e.file_size
if {r: s for s, r in F} != {k[len(TOP) + 1:]: v for k, v in seen.items() if "/OKU_parca" not in k}: sys.exit("the zips do not hold the whole build")
print(f"{n} part(s), {len(F)} files, all read back, {time.time() - t0:.0f} s -> {out}")
P
