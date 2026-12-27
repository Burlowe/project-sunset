"""Makes a packaged build ready for players: takes out what only developers need, adds licence texts and a Turkish read-me.
usage: python Tools/release/finish.py <Builds/name/Windows> [--shipping]          Tools/package.sh calls it, right after packaging and only on the new build."""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); ENGINE = os.environ.get("UE_ROOT", UE_ROOT) + "/Engine"
OUT = os.path.abspath(sys.argv[1]).replace("\\", "/"); SHIPPING = "--shipping" in sys.argv; GAME = f"{OUT}/ProjectSunset"; BIN = f"{GAME}/Binaries/Win64"
sys.path.insert(0, HERE); import exe_info, notices
HIGGS = "This audio was created with Boson AI's Higgs Audio — https://www.boson.ai/higgs-audio\n"
if not os.path.isfile(f"{OUT}/Sunset.exe") or not os.path.isdir(BIN): sys.exit(f"no packaged game in {OUT}")
files = lambda: [os.path.join(d, f).replace("\\", "/") for d, _, F in os.walk(OUT) for f in F]
exe = next(f"{BIN}/{f}" for f in sorted(os.listdir(BIN)) if re.fullmatch(r"Sunset(-Win64-\w+)?\.exe", f))


def drop(pattern, why):
    """Removes the files of the build whose path inside it matches the whole pattern."""
    for p in files():
        r = p[len(OUT) + 1:]
        if re.fullmatch(pattern, r): print(f"[finish] out: {r} ({os.path.getsize(p) / 1e6:.1f} MB, {why})"); os.remove(p)


# ---- developer files
drop(r"Manifest_\w+\.txt", "build list"); drop(r".*\.(pdb|debug|map)", "debug data"); drop(r"Engine/Binaries/ThirdParty/Vulkan/.*", "Vulkan debug layer"); drop(r".*/d3d12SDKLayers\.dll", "Direct3D debug layer"); drop(r".*/vc_redist\.arm64\.exe", "for ARM computers only")
if SHIPPING: drop(r"Engine/Binaries/ThirdParty/(DbgHelp|Windows/WinPixEventRuntime|NVIDIA/NVaftermath)/.*", "crash and graphics debugging, the Shipping game starts without it")
for d, _, _ in os.walk(OUT, topdown=False):
    if not os.listdir(d): os.rmdir(d)          # only empty folders

# ---- texts. The voices that are really in this build decide about the Higgs line.
table = f"{ROOT}/Content/Data/voices.json"; lines = json.load(open(table, encoding="utf-8"))["lines"] if os.path.exists(table) else {}
voices = any(not k.startswith("Benny|") for k in lines) and os.environ.get("SUNSET_NO_AI_VOICES") != "1"; total = lambda: sum(map(os.path.getsize, files()))


def text(name, extra=""):
    t = open(f"{HERE}/files/{name}", encoding="utf-8").read().replace("@VOICES@", HIGGS if voices else "").replace("@GB@", str(int(total() / 1e9) + 2)) + extra
    open(f"{OUT}/{name}", "w", encoding="utf-8-sig", newline="\r\n").write(t); print(f"[finish] in: {name} ({len(t.encode()) / 1e3:.0f} kB)")


rsp = f"{ROOT}/Intermediate/Build/Win64/x64/Sunset/{'Shipping' if SHIPPING else 'Development'}/{os.path.basename(exe)}.rsp"
full, names, left = notices.collect(rsp if os.path.exists(rsp) else None); print(f"[finish] licence texts: {len(names)}" + (f", LINKED WITHOUT A TEXT: {left}" if left else "") + ("" if os.path.exists(rsp) else " (all: linker list not found)"))
text("LICENSE.txt"); text("BENIOKU.txt"); text("ThirdPartyNotices.txt", full)

# ---- file properties of the starter and of the game, then the list of what belongs to the build: make_zip.sh takes nothing else
for p, what in ((f"{OUT}/Sunset.exe", "Project Sunset"), (exe, "Project Sunset")):
    exe_info.write(p.replace("/", "\\"), dict(CompanyName="Pronalt", ProductName="Project Sunset", FileDescription=what, LegalCopyright="Copyright 2026 Pronalt", FileVersion="0.1.0", ProductVersion="0.1.0", OriginalFilename=os.path.basename(p), InternalName="ProjectSunset"))
with open(f"{os.path.dirname(OUT)}/files.txt", "w", encoding="utf-8", newline="\n") as f: f.writelines(f"{os.path.getsize(p)}\t{p[len(OUT) + 1:]}\n" for p in sorted(files()))
print(f"[finish] {'Shipping' if SHIPPING else 'Development'}, computer voices: {'yes' if voices else 'no'}, {total() / 1e9:.2f} GB in {len(files())} files")
