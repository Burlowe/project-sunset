"""Lists clips whose numbers need a look (after build.py all)"""
import json, glob, os
R = os.path.dirname(os.path.abspath(__file__)) + "/../../../SourceArt/Animations/kimodo/"; W = 0; n_ = 0
for f in sorted(glob.glob(R + "_raw/rep/*.json")):
    n = os.path.basename(f)[:-5]
    if not os.path.exists(R + f"clips/A_{n}.anim.gz"): continue
    r = json.load(open(f)); w = [*r["wrist_l"], *r["wrist_r"]]; W = max(W, r["slip"]); n_ += 1; why = [k for k, b in (("wrist", max(abs(x) for x in w) > 145), ("slip", r["slip"] > .5), ("reach", max(r["reach"].values()) > 2), ("low", r["low"] < -1.5), ("err", (r.get("loop_err") or 0) > 15)) if b]
    if why: print(n, why, "slip", r["slip"], "low", r["low"], "wrists", w, "reach", r["reach"], "err", r.get("loop_err"))
print(n_, "clips, largest slide of a planted foot", W, "cm")
