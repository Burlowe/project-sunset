"""Prints the costly things of Saved/perf/audit.json: what is not Nanite, masked, moves its vertices, draws far away; texture memory; people."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); J = json.load(open(f"{R}/Saved/perf/audit.json")); M, X = J["meshes"], J["mats"]; agg = {}
for c in J["comps"]:
    if not c["visible"]: continue
    a = agg.setdefault(c["mesh"], dict(n=0, comps=0, shadow=0, cull=set(), wpo=set(), folder=c["folder"], over=set())); a["n"] += c["n"]; a["comps"] += 1; a["shadow"] += c["shadow"]; a["cull"].add(tuple(c["cull"])); a["wpo"].add(c["wpo_off"]); [a["over"].add(o) for o in c["over"] if o]
def kind(m, a): ms = [X[x] for x in (a["over"] or M[m]["mats"]) if x]; return "".join(("W" if any(x.get("wpo") is True for x in ms) else "-", "M" if any("MASKED" in x.get("blend_mode", "") for x in ms) else "-", "T" if any("TRANSL" in x.get("blend_mode", "") or "ADDIT" in x.get("blend_mode", "") for x in ms) else "-", "2" if any(x.get("two_sided") for x in ms) else "-"))
print(len(J["comps"]), "components,", len(M), "meshes,", sum(a["n"] for a in agg.values()), "instances;", J["other"])
for t, f in (("NOT NANITE", lambda m: not M[m]["nanite"]), ("NANITE", lambda m: M[m]["nanite"])):
    L = [(m, a) for m, a in agg.items() if f(m)]; print(f"\n{t}: {len(L)} meshes, {sum(a['comps'] for _, a in L)} components, {sum(a['n'] for _, a in L)} instances, {sum(a['n'] * M[m]['tris'][0] for m, a in L) / 1e6:.1f} M triangles")
    for m, a in sorted(L, key=lambda q: -q[1]["n"] * M[q[0]]["tris"][0])[:45]: print(f"  {m.rsplit('/', 1)[-1][:34]:35}{kind(m, a)} tris {M[m]['tris']} x {a['n']} in {a['comps']} comps, {len(M[m]['mats'])} mats, shadow {a['shadow']}, cull {sorted(a['cull'])}, wpo off {sorted(a['wpo'])}, size {M[m]['size']}")
tx = J["tex"]; bpp = lambda k: {"DEFAULT": .5}.get(k, 1.0); mb = lambda t: t[0] * t[1] * 1.33 * bpp(t[2]) / 1048576
print(f"\nTEXTURES {len(tx)}, about {sum(mb(t) for t in tx.values()):.0f} MB with all mips; never streamed {sum(mb(t) for t in tx.values() if t[3]):.0f} MB"); d = {}
for p, t in tx.items(): k = "/".join(p.split("/")[:5]); e = d.setdefault(k, [0, 0]); e[0] += 1; e[1] += mb(t)
for k, e in sorted(d.items(), key=lambda q: -q[1][1])[:14]: print(f"  {k:60} {e[0]:5} {e[1]:8.0f} MB")
for p, t in sorted(tx.items(), key=lambda q: -mb(q[1]))[:14]: print(f"  {p:80} {t}")
print("\nPEOPLE"); [print(f"  {p.rsplit('/', 1)[-1]:28} {s}") for p, s in list(J["skel"].items())[:6]]
print("\nCARS"); [print(f"  {p.rsplit('/', 1)[-1]:34} nanite {M[p]['nanite']} tris {M[p]['tris']}") for p in J["cars"] if "strix" in p.lower() or "taxi" in p.lower()]
