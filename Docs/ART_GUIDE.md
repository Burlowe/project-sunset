# Art guide — Santa Vela

Target picture: `SourceArt/ComfyUI/konsept/konsept_sahil.png` (look at it first). Realistic, slightly romantic: a sun-bleached Gulf-coast beach town at golden hour. Pastel stucco, white trim, warm lamps,
neon that starts to glow at dusk, wet reflections, royal palms, long shadows. Materials are used and weathered, never plastic. No low-poly look: every silhouette edge that a player can walk up to is bevelled
or rounded, facades have depth (recessed windows, sills, frames, cornices, drip edges, vents, lamps, cables, AC units, awnings, signs), nothing is a flat box with a texture. No real brands, no copies of real landmarks.

- Kit: `Tools/art/kit.py` (read its doc string and code). Material names: `Tools/art/materials.json`; own additions in `Tools/art/materials/<team>.json` (same format).
- Units metres, X forward (front), Y left, Z up, origin on the ground in the middle. In Unreal Y is mirrored: a Blender point (x, y, z) becomes (x, -y, z).
- Everything static is drawn with Nanite, so triangles are cheap (a building may have 40-150 thousand) but separate materials cost draw work: stay below 14 per building. See-through glass goes to `<id>__glass` by itself.
- Windows use `Glass_Window` (Unreal draws a fake room behind it, lit at random in the night), so no interiors are needed behind them. Walk-in rooms need real walls, floors, ceilings, furniture and lights.
- Signs: material rows with `"kind": "sign", "tex": "<sign id>"`; describe each sign you need in `Tools/art/signs/<team>.json`: `{"<sign id>": {"text": "...", "sub": "...", "w": 4.0, "h": 1.0, "style": "neon script pink on dark | painted | lightbox | poster ...", "lit": true}}`.
  The technical artist draws them (same id, aspect w:h). Brand names are English or Spanish; no real brands.
- Work light: `python Tools/heavy.py --lane blender --name <team> --timeout 300 -- "$BLENDER" --background --factory-startup --python-exit-code 3 --python <script> -- <args>` after `. Tools/env.sh`.
  One script per team folder `Tools/art/<team>/`, able to build one or several ids. Look at every preview, compare with the target picture, and iterate: at least two rounds per model.
- Output: `SourceArt/Models/<folder>/<id>.glb` and `.json` (points, lights, props). The world builder imports them.
