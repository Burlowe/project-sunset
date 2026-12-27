"""Runs one automatic test in a packaged game, also in Shipping (which writes no log), and watches what the game does to the PC: network ports, files.
usage: bash Tools/release/check_exe.sh <build> test|shot|none <TestName> [map] [start options...]      (goes through the queue)
"none": starts the game for 60 s like a player, without a test; <TestName> is then only the name of the folder."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))).replace("\\", "/")
import ctypes, json, os, re, subprocess, sys, time
ROOT = SUNSET_ROOT; B, MODE, TEST = sys.argv[1:4]; MAP = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4][0] == "/" else "/Game/Maps/SantaVela"; ARGS = [a for a in sys.argv[4:] if a[0] == "-"]
D = f"{ROOT}/Builds/{B}/Windows"; BIN = f"{D}/ProjectSunset/Binaries/Win64"; exe = next(f"{BIN}/{f}" for f in sorted(os.listdir(BIN)) if re.fullmatch(r"Sunset(-Win64-\w+)?\.exe", f))
U = f"{ROOT}/Saved/exe/{B}/{TEST}_{time.strftime('%H%M%S')}"; os.makedirs(U); LOCAL = os.environ["LOCALAPPDATA"].replace("\\", "/") + "/ProjectSunset"
snap = lambda p: {os.path.join(d, f).replace("\\", "/"): (os.path.getsize(os.path.join(d, f)), os.path.getmtime(os.path.join(d, f))) for d, _, F in os.walk(p) for f in F}
before = {**snap(D), **snap(LOCAL)}; hadlocal = os.path.isdir(LOCAL)
cmd = [exe] + ([MAP] if MODE != "none" else []) + {"test": ["-nullrhi"], "shot": ["-RenderOffScreen", "-ResX=1600", "-ResY=900", "-windowed"], "none": ["-RenderOffScreen", "-ResX=1600", "-ResY=900", "-windowed"]}[MODE] + (["-nosound", f"-SunsetTest={TEST}"] if MODE != "none" else ["-nosound"]) + [*ARGS, "-unattended", "-nosplash", f"-userdir={U}"]
t0 = time.time(); p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); ports = set(); peak = 0


class PMC(ctypes.Structure): _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(k, ctypes.c_size_t) for k in ("peak", "ws", "a", "b", "c", "d", "page", "peakpage")]


while p.poll() is None and time.time() - t0 < (60 if MODE == "none" else 310):
    time.sleep(2); out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, errors="replace").stdout
    ports |= {" ".join(l.split()[:4]) for l in out.splitlines() if l.split()[-1:] == [str(p.pid)]}          # only lines of our own process
    m = PMC(); m.cb = ctypes.sizeof(m); h = ctypes.windll.kernel32.OpenProcess(0x1000, False, p.pid); ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(h), ctypes.byref(m), m.cb); ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(h)); peak = max(peak, m.peak)
alive = p.poll() is None
if alive: p.kill(); p.wait()                                                                                 # our own child
print(f"{os.path.basename(exe)}: {'still running, stopped' if alive else 'ended with code ' + str(p.returncode)} after {time.time() - t0:.0f} s, most memory {peak / 1e9:.1f} GB")
print("network:", sorted(ports) or "no port open, no connection")
J = [f for f in snap(U) if f.endswith(f"/SunsetTests/{TEST}.json")]
if J:
    j = json.load(open(J[0], encoding="utf-8")); print(f"test {TEST}: {j['passed']} ok, {j['failed']} failed, {j['seconds']} s"); [print("  ", c) for c in j["checks"] if not c.startswith("OK") or len(j["checks"]) < 25]; [print("   note", k, "=", v) for k, v in list(j["notes"].items())[:20]]
else: print(f"test {TEST}: no result file" + (" (none was asked for)" if MODE == "none" else ""))
new = {k: v for k, v in {**snap(D), **snap(LOCAL)}.items() if before.get(k) != v}; print("files changed in the build or in LocalAppData:", sorted(new) or "none"); print("LocalAppData folder made by this run:", not hadlocal and os.path.isdir(LOCAL))
print("files in the user folder:"); [print("  ", k[len(U) + 1:], v[0]) for k, v in sorted(snap(U).items())]; print("folder:", U)
sys.exit(0 if MODE == "none" and alive or J and j["failed"] == 0 and p.returncode == 0 else 1)
