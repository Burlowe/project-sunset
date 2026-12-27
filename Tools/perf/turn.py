"""Runs several measuring plans one after the other inside ONE turn of the queue, so nothing else uses the GPU meanwhile.
Start it through Tools/perf/run.sh. usage: turn.py <tag> <plan.txt> [extra Unreal args]  [ + <tag> <plan.txt> ... ]
"@file" (in Tools/perf) can replace the arguments, "-" means @next.txt: the plan may then change while the job waits in the queue."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))).replace("\\", "/")
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
UE = UE_ROOT + "/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
args = sys.argv[1:]
if args == ["-"]: args = ["@next.txt"]
if args and args[0].startswith("@"): args = [w for line in open(f"{HERE}/Tools/perf/{args[0][1:]}", encoding="utf-8") if not line.startswith("#") for w in line.split()]
jobs, cur = [], []
for w in args + ["+"]:
    if w == "+":
        if cur: jobs.append(cur)
        cur = []
    else: cur.append(w)
rc = 0; old = False; package = lambda name: print(subprocess.run(["C:/Program Files/Git/bin/bash.exe", f"{HERE}/Tools/perf/exe.sh", name], capture_output=True, text=True).stdout, flush=True)


def play(tag, cmd):
    """Runs the game and returns its exit code, 99 when it hangs."""
    try: r = subprocess.run(cmd, timeout=600, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    except subprocess.TimeoutExpired: r = 99
    return r


for tag, plan, *extra in jobs:
    if tag == "package": package(plan); continue                             # "package release_check1": the content the next runs use
    if tag == "flags":                                                       # "flags apply_ue.py": writes the level flags into the map (no GPU, about 40 s)
        r = subprocess.run([UE, SUNSET_ROOT + "/ProjectSunset.uproject", "-run=pythonscript", f"-script={HERE}/Tools/perf/{plan} {' '.join(extra)}", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-NoCrashDialog",
                            f"-abslog={HERE}/Saved/Logs/{plan}.log"], timeout=400, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        print("[perf] flags, code", r, flush=True); [print("   ", l.split("PERF", 1)[1].strip()) for l in open(f"{HERE}/Saved/Logs/{plan}.log", encoding="utf-8", errors="replace") if "PERF" in l and "LogPython" in l]; continue
    exe = next((e[5:] for e in extra if e.startswith("-exe=")), None); extra = [e for e in extra if not e.startswith("-exe=")]
    res = [] if any(e.startswith("-ResX") for e in extra) else ["-ResX=2560", "-ResY=1440"]
    if exe and exe.startswith("cold"):                                    # a copy under a new name: the graphics driver compiles everything again, like on the first start (measured: 314 stalls against 315 on the real first start)
        own = f"{HERE}/Saved/exe/Windows/ProjectSunset/Binaries/Win64"; new = f"{own}/Sunset_{exe}_{int(time.time())}.exe"; shutil.copy(f"{own}/Sunset.exe", new); exe = new
    if exe == "game": exe = f"{HERE}/Saved/exe/Windows/ProjectSunset/Binaries/Win64/Sunset.exe"      # made by Tools/perf/exe.sh
    head = [exe] if exe else [UE, f"{HERE}/ProjectSunset.uproject", "/Game/Maps/SantaVela", "-game"]
    cmd = head + ["-RenderOffScreen", "-windowed", "-ForceRes", *res, "-nosound", "-SunsetTest=Perf", "-SunsetHUD", f"-PerfPlan={HERE}/Tools/perf/plans/{plan}", f"-PerfTag={tag}",
                  "-unattended", "-nosplash", "-nop4", "-NoCrashDialog", f"-abslog={HERE}/Saved/Logs/perf_{tag}.log", *extra]
    t = time.time(); print("[perf]", tag, plan, " ".join(extra), flush=True)
    for again in (False, True):
        r = play(tag, cmd)
        if not exe: break
        own = exe.split("/Binaries/")[0] + "/Saved/perf"                     # the packaged game writes into its own folder
        for d, _, fs in os.walk(own):
            for f in fs: to = f"{HERE}/Saved/perf/{os.path.relpath(d, own)}"; os.makedirs(to, exist_ok=True); shutil.move(os.path.join(d, f), os.path.join(to, f))
        if again or os.path.exists(f"{HERE}/Saved/perf/{tag}.json") or old: break
        print("[perf] no result, trying the older package", flush=True); old = True; package("deneme1")       # that package does not work with this executable
        if not os.path.exists(exe): shutil.copy(f"{HERE}/Binaries/Win64/Sunset.exe", exe)
    print(f"[perf] {tag}: {time.time() - t:.0f} s, code {r}", flush=True); rc = rc or r
sys.exit(rc)
