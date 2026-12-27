"""The longest frames of one CSV and what was special in them.  python Tools/perf/frames.py <file.csv> [n]"""
import csv, sys
rows = [r for r in csv.reader(open(sys.argv[1], encoding="utf-8", errors="replace")) if len(r) > 5]; H = rows[0]; D = [r + ["0"] * (len(H) - len(r)) for r in rows[1:] if r[0] != H[0]]


def g(x):
    try: return float(x)
    except ValueError: return 0.0


k = H.index("FrameTime"); mean = [sum(g(d[i]) for d in D) / len(D) for i in range(len(H))]; skip = ("ActorCount", "Bandwidth", "Memory", "System", "Virtual", "Physical", "CsvProf", "WindowsCPU", "GPUMem", "RHI/", "DrawCall", "RDG", "GPUScene", "View/", "SceneCull", "FileIO", "IoDisp")
for i in sorted(range(len(D)), key=lambda i: -g(D[i][k]))[:int(sys.argv[2]) if len(sys.argv) > 2 else 10]:
    d = D[i]; X = sorted(((g(d[j]) - mean[j], H[j], g(d[j])) for j in range(len(H)) if not H[j].startswith(skip) and j != k), reverse=True)[:12]
    print(f"frame {i}: {g(d[k]):.1f} ms, game {g(d[H.index('GameThreadTime')]):.0f}, render {g(d[H.index('RenderThreadTime')]):.0f}, rhi {g(d[H.index('RHIThreadTime')]):.0f}, gpu {g(d[H.index('GPUTime')]):.0f} | {d[H.index('EVENTS')][:90] if 'EVENTS' in H else ''}\n      " + ", ".join(f"{h.replace('Exclusive/', '')} {v:.1f}" for dv, h, v in X if dv > .8))
