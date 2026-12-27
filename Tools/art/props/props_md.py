"""Writes SourceArt/Models/PROPS.md from the .json files beside the models. Run: $PY Tools/art/props/props_md.py"""
import glob, json, os
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")); D = R + "/SourceArt/Models"; A = {}
for f in sorted(glob.glob(D + "/props/*.json")):
    j = json.load(open(f, encoding="utf-8"))
    if j.get("team") == "props": A[j["id"]] = j
VEG = ("palm", "tree_f", "tree_p", "bush", "ivy", "vine", "hedge", "agave", "grass", "flowers"); RD = ("lamp", "bollard", "signal", "sign_", "street_", "billboard", "poster", "power", "wire", "manhole", "storm", "kerb", "tree_grate", "bike", "news_", "bus_stop", "fence", "gate")
G = [("Vegetation", lambda i, j: not j.get("ai") and i.startswith(VEG)), ("Street", lambda i, j: not j.get("ai") and i.startswith(RD)), ("Garden, park, beach, roofs", lambda i, j: not j.get("ai") and not i.startswith(VEG + RD)), ("AI generated objects (Pixal3D), cleaned", lambda i, j: bool(j.get("ai")))]
o = ["# Props", "", "Written by `Tools/art/props/props_md.py`, do not edit. Every id is `SourceArt/Models/props/<id>.glb` with `<id>.json` (points, lights, sizes, material names, collision, instances). Metres, front +X, Y left, Z up, origin on the ground in the middle unless the text says otherwise. Pictures: `SourceArt/Models/_preview/props`.", "",
"## How to use them", "",
"- **Leaves are real geometry**, cut to the outline of the leaf and textured from the `leaf_*` atlases, fully opaque. No alpha cut-outs: they look right from 2 m, and Nanite draws opaque leaves much faster than masked cards. In Unreal switch on Nanite and set *Shape Preservation* to *Preserve Area* (or Voxelize) for everything in Vegetation and for `fence_chain`, `grass_*`, `seaweed_line`, otherwise crowns thin out with distance.",
"- **Vertex colour** (vegetation only, `wind: true`): R = wind weight (0 root, 1 tips), G = random phase per frond or branch, B = ambient occlusion, multiply it into the colour. The numbers are stored so that the VertexColor node in Unreal reads them unchanged after the usual GLB import (no gamma needed). Leaf normals are bent outwards on purpose: import normals, do not recompute them.",
"- Give vegetation a random yaw and a scale of 0.9 to 1.12. Coconut palms lean to +X: turn +X towards the sea or the street. `palm_coco_b` needs 4 m free space on its +X side.",
"- **Wires between power poles**: poles stand with X along the line. For each of the points `wire_1` .. `wire_4` put one `wire_unit` at the point of pole A, turn it so that +X shows to the same point of pole B, scale it (distance, 1, sag). Sag 0.35 m for 25 m, 0.7 m for 40 m. The pitch of the turn covers height differences.",
"- **Traffic lights**: `signal_pole` + `signal_arm` at its point `arm` (arm along +X, turn it over the road; scale X by length / 7 for other lengths) + one `signal_head` at `head_1` (and `head_2`), turned so that its +X looks at the arriving cars, + one at the pole point `head`, + `signal_ped` at `ped`. Switch the lights by the material slots `Signal_Red`, `Signal_Yellow`, `Signal_Green`, `Signal_Walk`, `Signal_DontWalk`.",
"- **Street names**: `sign_street_pole` with two `street_plate_<street id>` at the points `plate_a`, `plate_b`; the plate sticks out along +Y, turn +Y along its street.",
"- Fences, walls and hedges run along Y, 2.5 m (hedge 2 m, rope 2.5 m), front to +X. Panels meet post on post: place them every 2.5 m. `fence_wall` and `rope_posts` have one post at -Y only: close the last one with a `bollard`, a corner piece or a wall.",
"- `kerb_ramp`: origin on the kerb line (kerb 15 cm), the ramp falls to +X into the road, the yellow plate lies on the pavement. `storm_drain`: lies in the gutter, kerb at -X.",
"- Wall plants (`ivy_patch`, `vine_bougainvillea`), `garden_hose`: the wall is the plane x = 0. `pool_ladder`: origin on the pool edge, water at +X.",
"- Lawn: scatter `grass_lawn_a` (dense, about 9 per square metre), some `grass_lawn_b`, few `grass_lawn_c`, only near the player (cull at 25 to 40 m); the ground material does the rest.",
"- Signs, billboards and posters use finished pictures `SourceArt/ComfyUI/signs/pr_*.png`; please do not redraw them.", ""]
n = t = 0
for name, sel in G:
    L = [(i, j) for i, j in A.items() if sel(i, j)]
    if not L: continue
    o += [f"## {name}", "", "| id | size x, y, z (m) | triangles | what | collision | breakable | instances |", "|---|---|---|---|---|---|---|"]
    for i, j in L: o.append(f"| `{i}` | {j['size'][0]} x {j['size'][1]} x {j['size'][2]} | {j['tris']:,} | {j.get('what', '')} | {j.get('collision', 'none')} | {'yes' if j.get('breakable') else 'no'} | {j.get('instances', '')} |"); n += 1; t += j["tris"]
    o.append("")
src = open(R + "/Tools/art/props/clean_ai.py", encoding="utf-8").read(); ns = {}; exec(src[src.index("T = dict("):src.index("ROUND = {")], ns); W = [(i, v) for i, v in ns["T"].items() if i not in A]
if W: o += ["## AI objects that have not arrived yet", "", "Planned size and use, so that places can be kept free. They come with `Tools/art/props/ai_watch.sh` as soon as the raw file exists.", "", "| id | planned size | what | collision | breakable | instances |", "|---|---|---|---|---|---|"] + [f"| `{i}` | {'height' if v[0] == 'h' else 'length'} {v[1]} m | {v[7]} | {v[3]} | {'yes' if v[4] else 'no'} | {v[5]} |" for i, v in W] + [""]
rj = sorted(glob.glob(D + "/_preview/ai/*_rejected.json"))
if rj: o += ["## Rejected AI objects", ""] + [f"- `{json.load(open(f))['id']}`: {json.load(open(f))['problems'][0]}" for f in rj if json.load(open(f))["id"] not in A] + [""]
open(D + "/PROPS.md", "w", encoding="utf-8").write("\n".join(o)); print(n, "props", t, "triangles;", "problems:", [(i, j["problems"]) for i, j in A.items() if j["problems"]])
