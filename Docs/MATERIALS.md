# Materials, textures, signs, import (technical artist)

One command makes everything new since the last time: `bash Tools/art/tech/refresh.sh [ids]` (texture sets, signs, Unreal textures, material instances, models). It uses the light queue; no GPU needed.

| Step | Script | Result |
|---|---|---|
| Texture sets | `$PY Tools/art/tech/pbr.py [names] [--all]` | `SourceArt/Textures/<tex>_D/_N/_ORM.png` (2048, seamless), `_sheets/<tex>.jpg` to judge them, `sets.json` |
| Noise, rooms, decals | `$PY Tools/art/tech/fx_tex.py [names]`; rooms: `rooms.py` in Blender | `SourceArt/Textures/_fx` |
| Signs | `$PY Tools/art/tech/signs.py [ids]` | `SourceArt/ComfyUI/signs/<id>.png` (alpha = how much a part glows) |
| Unreal textures | `Tools/ue.sh py Tools/art/tech/textures_ue.py` | `/Game/Sunset/Textures/{Sets,Signs,FX,Decals,Files,Generic}` |
| Master materials | `Tools/ue.sh pygpu Tools/art/tech/masters_ue.py [M_...]` (needs the GPU to show shader errors; with `py` it saves without compiling) | `/Game/Sunset/Materials/M_*` |
| Instances | `Tools/ue.sh py Tools/art/tech/instances_ue.py [names]` | `/Game/Sunset/Materials/MI/<row name>` |
| Models | `Tools/ue.sh py Tools/art/tech/import_models.py [folder or id] [--all] [--slots]` | `/Game/Sunset/<Folder>/SM_<id>`, `SM_<id>__glass` |
| Test pictures | `HOURS=golden,wet,night $PY Tools/art/tech/stage.py balls walls ground windows cars signs model:<id>,<id>` | `Saved/tech/shots/*.png` |

The pictures and assets are not in git: they are rebuilt from `SourceArt` and these scripts.

## Rows (`Tools/art/materials.json`, `Tools/art/materials/<team>.json`)

`"Name": {"kind": "...", "tex": "<texture>", "color": "rrggbb", "tile": metres, "rough": 0.6 or [min, max], ...}`. The slot name in the model is the row name. New row: add it, run `instances_ue.py`.

| kind | master | keys |
|---|---|---|
| surface (default) | M_Surface | `metal`, and optional wishes: `grime` 0..1 dirt at the foot of walls, `streaks` 0..1 dirt running down, `macro` 0..1 large colour variation, `normal` strength, `puddles` 0..1, `porosity` 0..1 (how dark it gets when wet), `indoor` true (never wet, no dirt), `break` false (no second layer against tiling), `atlas` true (picture with own 0..1 UVs: nothing is added) |
| road | M_Road | world metres, `repairs`, `tracks`, `paint` 1 + `color2` + `wear` for road marking on the same asphalt. UV1 = (metres beside the middle of the lane, metres along it) gives wheel tracks and the oil line; UV1 = 0 means nobody drives there |
| stripe | M_Stripe | `color`, `color2`, `tile` = width of one pair of stripes. They always run down the slope |
| glass_window | M_GlassWindow | `lit` share of lit rooms in the evening, `office` true, `room_w`, `room_h` metres, `mirror` 0..1 |
| glass_tower | M_GlassWindow | same, coated: `mirror` .62, dark band at the floor slabs, offices |
| glass_clear, car_glass | M_GlassClear | `alpha`, `dirt` 0..1 (0.25 for shop glass, clear glass and railings, 1 for the rest); the kit puts them into `<id>__glass` |
| emissive | M_Emissive | `emit` (neon 14, lamps 6-10), `night` false = always on, `signal` true = always on, brighter |
| sign | M_Sign | `tex` = sign id, or `tex_file` = path of a picture; `emit` 2-6, `lit` false = painted only, `night` false = always on, `wear` 0..1 |
| water | M_Water | pools and ponds: `color`. Its UVs do not matter |
| foliage | M_Foliage, `bark` true: M_Bark | `sss` colour of light through the leaf. Vertex colour R wind, G phase, B occlusion |
| car_paint, car, car_light, car_screen | M_CarPaint, M_CarPart, M_CarLight, M_Sign | see below |
| decal | M_Decal | deferred decals `Decal_*`; sizes in metres (width, height): `SIZE` in `Tools/art/tech/decals.py`. Decal actor: size = (20, height x 50, width x 50); on the ground pitch -90, roll turns it; on a wall yaw looks at the wall, roll 90 |

- **Colour**: the pictures of paintable materials (stucco, painted metal and wood, plaster, canvas) are nearly white, so the tint is the final colour. Tile sizes of bricks, planks and pavers were corrected to real sizes (table `SETS` in `pbr.py`); a row with its own different `tile` keeps it.
- **Maps**: D = colour, alpha = height; N = DirectX normal; ORM = occlusion, place inside the row's roughness range (not absolute!), bare mask (metal).
- **Light units**: real units like the sky (night is about EV 2). Glowing materials ask for a brightness on the screen (`emit` x 0.3 for neon and lamps, x 0.42 for signs, 1 = white) with a limit in nits. So they glow at dusk and are pale at noon.

## Parameters for code

All materials follow `/Game/Sunset/World/MPC_World`: Hour, Night, LampsOn, Wetness, Rain, WindStrength, WindDir.

- `Glow` (0..1) on M_Emissive and M_Sign: a lamp or sign that code switches (traffic lights, broken neon). Multiplies; the evening rule still counts unless the row has `night: false` or `signal: true`.
- Car paint: `PaintColor`, `Color2` (colour at flat angles), `Dirt` 0..1, `Damage` 0..1. The same Dirt and Damage work on M_CarPart. Set them on every material of the car.
- Car lights: set `Head`, `Brake`, `Reverse`, `TurnL`, `TurnR`, `Siren` (0..1) on every material of the car; each lamp material listens only to its own (rear lamps to Head and Brake). `Siren` drives red and blue together: for alternating flashes set it on the slots `Car_Siren_R` and `Car_Siren_B` separately.

## Windows

The import writes for every pane its size and position (UV1, UV2, UV3), so floors never cut through a window: small windows sit in a room of at least 3.4 m, wide ones get several rooms, high ones several floors. 16 furnished rooms (`rooms.py`), mirrored at random, curtains, roller blinds or slats, a few televisions. Lights go on between 17:50 and 20:20 and off from 22:20 to 5:00, a few people get up early.

## Models

- `<id>.glb` with `<id>.json` beside it. Folders `buildings`, `props`, `vehicles`, any new one; `ground` belongs to the world builder. `vehicles/<Id>/<Id>_<Part>.glb` becomes `/Game/Sunset/Vehicles/<Id>/SM_<Id>_<Part>`.
- Nanite on, off for `__glass`. No lightmap UVs. Vegetation keeps its area in the distance.
- Collision: buildings use their coarse Nanite copy (error 0.15 %) as it is (complex as simple). Props by `"collision"` in their JSON: `none`, `box` (tall things with something wide on top get two boxes, so nobody bumps into a lamp arm or a parasol), `hull` (trees: only the trunk, in slices), `mesh`.
- AI made props with pictures inside the GLB get their own instance `MI_<id>` and `T_<id>_D/N/ORM` beside the mesh.
- Report: `Saved/tech/import_report.json`; slots without a row get grey plastic and are listed there.

## Signs

`Tools/art/signs/<team>.json`: `"<id>": {"text", "sub", "w", "h" (metres), "style", "lit"}`. `"drawn": true` = the team made the picture itself. Rows without an own layout in `signs.py` are composed from the words in `style`: a colour before "background", "panel" or "board", then the letter colour, and `neon`, `lightbox`, `painted`, `script`, `deco`, `condensed`. Fonts: Roboto (Apache 2.0, from the engine) and our own stroke alphabets; no Windows fonts in these signs.

Billboards 8 x 4 m (`Sign_Ad_*`): Velapop, Nubesol, Aerovela, Marea, Lawyer, Rayo, Crane, Burger, Halcyon. Posters 1 x 1.5 m (`Poster_*`): Boxing, Surf, Film, Pulsar, Boat, Heladeria. Mural 8 x 4 m: `Mural_Wave`. All brands are invented.

The same six posters exist as glued paper (`Decal_PaperBoxing` ...) and the mural as paint (`Decal_Mural`). Boards for the map: `ad_wall`, `ad_roof`, `poster_case` in `Tools/world/built.py`; `Tools/world/dress_ads.py` writes a prop as `ad_roof@Sign_Ad_Marea`, and `build_level.py` puts that material on the slot with the picture. `Tools/world/walls.py` finds the empty walls.
