"""Prints Saved/perf/<tag>.json and the passes of its CSV files.  python Tools/perf/table.py <tag> [scene] [--passes N] [--hitches]"""
import csv, glob, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); a = [x for x in sys.argv[1:] if not x.startswith("--")]; tag = a[0]; scene = a[1] if len(a) > 1 else ""
N = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 45
if "--passes" in sys.argv: a.remove(str(N)) if str(N) in a else None; scene = a[1] if len(a) > 1 else ""
J = json.load(open(f"{R}/Saved/perf/{tag}.json", encoding="utf-8")); print(J["when"], {k: v for k, v in J.items() if k.startswith(("sg.", "r."))}); [print("  ", k, "=", v) for k, v in J["notes"].items()]
print(f"{'':28}{'fps':>7}{'frame':>8}{'p95':>7}{'p99':>7}{'max':>7}{'game':>7}{'render':>7}{'rhi':>7}{'gpu':>7}{'>33':>5}{'>50':>5}{'ram':>7}{'cars':>5}{'ppl':>5}{'light':>6}{'shad':>5}")
for r in J["runs"]:
    if not r["label"].startswith(scene): continue
    f = r["frame"]; print(f"{r['label'][:27]:28}{r['fps']:7.1f}{f['mean']:8.2f}{f['p95']:7.2f}{f['p99']:7.2f}{f['max']:7.1f}{r['game']['mean']:7.2f}{r['render']['mean']:7.2f}{r['rhi']['mean']:7.2f}{r['gpu']['mean']:7.2f}{r['over_33ms']:5}{r['over_50ms']:5}{r['ram_mb']:7.0f}{r['cars']:5}{r['people']:5}{r['lights']:6}{r['shadow_lights']:5}")
    if "--hitches" in sys.argv: [print("      t %6.2f  frame %6.1f  game %6.1f  render %6.1f  rhi %6.1f  gpu %6.1f  pso %d  at %.0f, %.0f" % tuple(h)) for h in r["hitches"]]


def load(f):
    rows = [r for r in csv.reader(open(f, encoding="utf-8", errors="replace")) if len(r) > 5]; H = rows[0]; D = [r for r in rows[1:] if r[0] != H[0] and not r[0].startswith("[")]; return H, D


T = {}; cols = []
for r in J["runs"]:
    f = f"{R}/Saved/perf/csv/{tag}_{r['label']}.csv"
    if not r["label"].startswith(scene) or not os.path.exists(f) or N <= 0: continue
    H, D = load(f); n = r["label"]; cols.append(n)
    for i, h in enumerate(H):
        v = []
        for d in D[3:-3]:
            try: v.append(float(d[i]))
            except (ValueError, IndexError): pass
        if v and i < len(H): T.setdefault(h, {})[n] = sum(v) / len(v)
if cols:
    for title, want in (("GPU ms", lambda h: h.startswith("GPU/")), ("CPU ms and counts", lambda h: not h.startswith("GPU/") and h != "EVENTS")):
        print(f"\n{title:52}" + "".join(f"{c.split('_', 1)[-1][:11]:>12}" for c in cols))
        for h, v in sorted(((h, v) for h, v in T.items() if want(h)), key=lambda q: -max(q[1].values()))[:N]: print(f"{h[:51]:52}" + "".join(f"{v.get(c, 0):12.2f}" for c in cols))
if "--worst" in sys.argv:                                              # which columns grew in the longest frames
    for r in J["runs"]:
        f = f"{R}/Saved/perf/csv/{tag}_{r['label']}.csv"
        if not r["label"].startswith(scene) or not os.path.exists(f): continue
        H, D = load(f); D = [d for d in D[3:-3] if len(d) >= len(H) - 2]; k = H.index("FrameTime"); num = lambda x: float(x) if x.replace(".", "", 1).replace("-", "", 1).replace("e", "", 1).isdigit() else 0.0
        mean = {i: sum(num(d[i]) for d in D if i < len(d)) / max(1, len(D)) for i in range(len(H))}; print(f"\nlongest frames of {r['label']} (mean {mean[k]:.2f} ms)")
        for n, d in sorted(enumerate(D), key=lambda q: -num(q[1][k]))[:8]:
            ev = d[H.index("EVENTS")][:200] if "EVENTS" in H else ""; big = sorted(((num(d[i]) - mean[i], H[i]) for i in range(len(H)) if i < len(d) and i != k and not H[i].startswith(("ActorCount", "BandwidthA", "Memory", "SystemMax", "Virtual", "Physical", "CsvProf", "WindowsCPU", "GPUMem", "RHI/", "DrawCall", "RDG", "GPUScene"))), reverse=True)[:9]
            print(f"  frame {n:5} {num(d[k]):7.1f} ms: " + ", ".join(f"{h.replace('Exclusive/', '')} +{v:.1f}" for v, h in big if v > .5), ("| " + ev) if ev else "")
