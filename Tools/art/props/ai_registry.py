"""Writes the AI made props into ASSET_REGISTRY.md (own section between two marks) and the ids that are ready into Saved/ai_props_ready.txt.   $PY Tools/art/props/ai_registry.py
Ready = cleaned (props/<id>.json with "ai"), not rejected in ai_fix.json, and in Unreal (Content/Sunset/Props/SM_<id>.uasset exists)."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); rd = lambda p: json.load(open(R + "/" + p, encoding="utf-8")); A, B = "<!-- ai-props -->", "<!-- /ai-props -->"
S, D = rd("Tools/art/jobs/objects.json"), rd("Tools/art/jobs/objects3d.json"); eng = {j["id"]: {**D["defaults"], **j}.get("engine", "pixal3d") for j in D["jobs"]}; fix = rd("Tools/art/props/ai_fix.json") if os.path.exists(R + "/Tools/art/props/ai_fix.json") else {}; rows, ready = [], []
MODEL = dict(krea2="Krea 2 Turbo", moss="MOSS Image SFT")
for j in S["jobs"]:
    i = j["id"]; p = f"SourceArt/Models/props/{i}.json"; pic = MODEL[{**S["defaults"], **j}.get("model", "moss")]
    if fix.get(i, {}).get("reject"): rows.append(f"| `{i}` | {pic} + {eng[i]} | elendi: {fix[i]['reject']} | | {j['prompt']} |"); continue
    if not os.path.exists(R + "/" + p): continue
    d = rd(p); u = f"{R}/Content/Sunset/Props/SM_{i}.uasset"
    if "ai" not in d: continue
    os.path.exists(u) and ready.append(i); os.path.exists(u) and os.path.getmtime(u) < os.path.getmtime(f"{R}/SourceArt/Models/props/{i}.glb") and print("newer file waits for the next import:", i)
    rows.append(f"| `{i}` | {pic} + {dict(pixal3d='Pixal3D', trellis2='TRELLIS.2')[eng[i]]} | {d['tris']:,} | {' x '.join(str(v) for v in d['size'])} m | {j['prompt']} |")
T = open(R + "/ASSET_REGISTRY.md", encoding="utf-8").read(); T = T.split(A)[0].rstrip() + "\n"
T += f"\n{A}\n## Yapay zekâ ile yapılan sokak nesneleri\n\nResim (ComfyUI, yerel) -> 3B model -> `Tools/art/props/clean_ai.py` (Blender) -> Unreal. İstemin ortak başı ve sonu `Tools/art/jobs/objects.json` içinde (`prefix`, `suffix`).\n\n| Nesne | Modeller | Üçgen | Ölçü | İstem |\n|---|---|---|---|---|\n" + "\n".join(rows) + f"\n{B}\n"
open(R + "/ASSET_REGISTRY.md", "w", encoding="utf-8", newline="\n").write(T); open(R + "/Saved/ai_props_ready.txt", "w").write("\n".join(ready) + "\n"); print(len(rows), "rows,", len(ready), "ready:", *ready)
