"""cast.json -> Tools/art/jobs/people.json (front pictures: the green body dressed in the same pose and camera) and people_back.json (the same outfit from behind)."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); C = json.load(open(R + "/Tools/art/people/cast.json", encoding="utf-8")); J, B = [], []
for i, c in C.items():
    if "copy_of" in c: continue
    if i[0] == "_": continue
    if "like" in c: c = {**C[c["like"]], **c}
    s = {"seed": c["seed"]} if "seed" in c else {}; J.append({"id": i, "image": f"SourceArt/ComfyUI/people/body/{c['preset']}_front.png", "prompt": c["fit"], "size": [1536, 1536], **s})
    B.append({"id": i + "_back", "image": [f"SourceArt/ComfyUI/people/body/{c['preset']}_back.png", f"SourceArt/ComfyUI/people/{i}.png"], "prompt": c.get("back", c["fit"]), "size": [1536, 1536], **({"seed": c["seed_back"]} if "seed_back" in c else {})})
w = lambda n, d: json.dump(d, open(f"{R}/Tools/art/jobs/{n}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
w("people", {"prefix": "Dress this bright green mannequin in ", "suffix": ". Photorealistic real clothing with natural fabric folds, seams and stitching, sharp detail, fitted to the body. Every uncovered part of the mannequin (face, bald head, neck, hands, bare skin) "
  "stays the same uniform bright green plastic, no hair. Clothes without any brand, logo, emblem or text. Keep exactly the same pose, body shape, size, position, arms, camera and plain light grey background. Even soft studio light, no cast shadow, front view, full body.", "jobs": J})
w("people_back", {"prefix": "Image 1 is a bright green mannequin seen from behind. Image 2 shows the same mannequin from the front, wearing an outfit. Dress the mannequin of image 1 in exactly the outfit of image 2, seen from behind: ", "suffix": ". Same garments, same colours, "
  "same fabric pattern, same lengths of sleeves, hems and trousers, same shoes seen from the heels, with the real back side of the garments: back seams, yoke, back pockets, no buttons and no opening on the back. Photorealistic matte fabric with soft folds, sharp detail, no shine. Back of the bald head, neck, "
  "hands and all bare skin stay uniform bright green plastic, no hair, no face. Keep exactly the pose, size, position and camera of image 1 and the plain light grey background, completely even diffuse light, no highlights, no cast shadow.", "jobs": B}); print(len(J), len(B))
