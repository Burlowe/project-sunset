"""One heavy job at a time on this PC (32 GB RAM, one GPU).

usage: python Tools/heavy.py --name <who> [--timeout SEC] [--min-ram GB] [--wait SEC] -- command args...

Everything heavy goes through here: UnrealBuildTool, UnrealEditor(-Cmd), Cycles or EEVEE renders, ComfyUI batches,
packaging. "--lane light": a third queue for Unreal runs without GPU (-nullrhi); Tools/ue.sh chooses it. Jobs queue first come, first served. "--lane blender" is a second, lighter queue only for
Blender modelling with EEVEE previews (needs 6 GB free); Cycles renders belong in the normal queue. The child's output is passed through; its exit code is returned.
Exit 97: not started, the queue wait ran out (try again later). Exit 98: too little free memory. Exit 99: timed out.
"""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))).replace("\\", "/")
import argparse, ctypes, msvcrt, os, subprocess, sys, time, uuid

ROOT = os.environ.get("SUNSET_ROOT", SUNSET_ROOT)
LOCKS = os.path.join(ROOT, ".locks"); QUEUE = os.path.join(LOCKS, "queue")


class MEM(ctypes.Structure):
    _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in
                ("total", "avail", "ptotal", "pavail", "vtotal", "vavail", "x")]


def free_gb():
    m = MEM(); m.n = ctypes.sizeof(MEM); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail / 2**30, m.pavail / 2**30


def alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h: return False
    code = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code)); ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259


def rank(ticket):
    """First come, first served, but art checks in Unreal count as 40 minutes younger than C++ builds and play tests, and ComfyUI, MetaHuman and Cycles as 90 minutes younger."""
    t, name = int(ticket.split("_")[0]), "_".join(ticket.split("_")[2:])
    code = "build" in name and "builder" not in name and "world_build" not in name or name.startswith(("ue_shot", "ue_test", "kit"))
    return t + (90 if any(w in name for w in ("comfy", "mh_", "cycles")) else 0 if code else 40) * 60 * 10**9


def main():
    if "--" not in sys.argv: sys.exit(__doc__)
    cut = sys.argv.index("--"); cmd = sys.argv[cut + 1:]
    a = argparse.ArgumentParser(); a.add_argument("--name", default="job"); a.add_argument("--timeout", type=float, default=900)
    a.add_argument("--min-ram", type=float, default=3.0); a.add_argument("--lane", default="", choices=["", "blender", "light"]); a.add_argument("--wait", type=float, default=1500)
    a = a.parse_args(sys.argv[1:cut]); QUEUE = os.path.join(LOCKS, "queue" + a.lane); os.makedirs(QUEUE, exist_ok=True); a.min_ram = max(a.min_ram, 5.0 if a.lane == "blender" else 6.0) if a.lane else a.min_ram
    ticket = os.path.join(QUEUE, f"{time.time_ns():020d}_{os.getpid()}_{a.name}_{uuid.uuid4().hex[:4]}")
    open(ticket, "w").close(); t0 = time.time(); lock = None
    try:
        while True:
            for q in sorted(os.listdir(QUEUE)):
                if not alive(int(q.split("_")[1])):
                    try: os.remove(os.path.join(QUEUE, q))
                    except OSError: pass
            q = sorted(os.listdir(QUEUE), key=rank)
            slots = 2 if a.lane == "blender" or a.lane == "light" and free_gb()[0] >= 12 else 1     # two Blender jobs may overlap, two Unreal runs without GPU only while enough memory is free; everything else runs alone
            if os.path.basename(ticket) in q[:slots]:
                for i in range(slots):
                    f = open(os.path.join(LOCKS, f"heavy{a.lane}{i or ''}.lock"), "a+")
                    try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); lock = f; break
                    except OSError: f.close()
                if lock: break
            if time.time() - t0 > a.wait:
                print(f"[heavy] {a.name}: sira bekleme suresi doldu"); return 97
            time.sleep(0.5)
        for _ in range(400 if a.lane else 60):
            ram, commit = free_gb()
            if ram >= a.min_ram and commit >= 6: break
            time.sleep(1)
        else:
            print(f"[heavy] {a.name}: bos bellek az ({ram:.1f} GB)"); return 98
        cap = 450 if a.lane == "light" else 330                 # two light tests side by side start more slowly
        if (a.name.startswith(("ue_shot", "ue_test", "builder_shoot")) or a.name.endswith("_stage")) and a.timeout > cap:
            a.timeout = cap; print(f"[heavy] test sureleri {cap} sn ile sinirli (kilitlenen bir test herkesi bekletiyordu); golgelendiriciler onbellekte kalir, gerekirse yeniden calistir")
        if not a.lane and a.timeout > 480 and any(w in a.name for w in ("comfy", "mh_", "cycles")):
            a.timeout = 480; print("[heavy] ComfyUI, MetaHuman ve Cycles turlari 480 sn ile sinirli; isi parcalara bol, biten dosyalari atla")
        if "kimodo" in a.name and a.timeout > 900: a.timeout = 900
        t1 = time.time(); print(f"[heavy] {a.name}: basladi, bekleme {t1 - t0:.0f} sn, bos RAM {ram:.1f} GB", flush=True)
        p = subprocess.Popen(cmd)
        try: rc = p.wait(a.timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); rc = 99
        if "comfy" in a.name:                                        # leave no model behind for the next job
            try:                                                     # stop our own unfinished picture, never somebody else's
                import json, urllib.request
                run = json.load(urllib.request.urlopen("http://127.0.0.1:8188/api/queue", timeout=10))["queue_running"]
                if run and '"client_id": "sunset' in json.dumps(run[0]): urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8188/api/interrupt", b"{}", {"Content-Type": "application/json"}), timeout=10)
                urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8188/api/free", b'{"unload_models": true, "free_memory": true}', {"Content-Type": "application/json"}), timeout=10)
            except Exception as e: print("[heavy] ComfyUI bosaltilamadi:", e)
        with open(os.path.join(LOCKS, "heavy_log.csv"), "a", encoding="utf-8") as h:
            h.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{a.lane + ':' if a.lane else ''}{a.name},{t1 - t0:.0f},{time.time() - t1:.0f},{rc}\n")
        print(f"[heavy] {a.name}: bitti, {time.time() - t1:.0f} sn, kod {rc}", flush=True); return rc
    finally:
        if lock: lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1); lock.close()
        try: os.remove(ticket)
        except OSError: pass


if __name__ == "__main__": sys.exit(main())
