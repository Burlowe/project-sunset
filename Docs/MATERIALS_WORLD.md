# World materials: what the art teams can use

Everything lives in `/Game/Sunset/World` (owner: world engineer; do not edit those assets, use them). Rebuild with
`$PY Tools/worldfx/textures.py` (numpy, only when a texture changes) and `Tools/ue.sh py Tools/worldfx/all_ue.py`.

## MPC_World (Material Parameter Collection), written every frame by the game

| Scalar | Meaning |
|---|---|
| `Hour` | 0..24 |
| `Night` | 0 by day .. 1 in full night (19.2 → 20.6 dusk, 5.4 → 6.8 dawn). Use it for lit windows and signs |
| `LampsOn` | 0 or 1, switches with the street lamps (also in heavy rain by day) |
| `Wetness` | 0 dry .. 1 soaked; dries slowly after rain. Prefer `MF_Wetness` |
| `Rain` | 0 .. 1, rain falling now |
| `WindStrength` | 0 calm .. 1 storm, with gusts. Never multiply it with Time (the motion would jump); use `WindTravel` |
| `WindTravel` | metres the wind has moved so far, for scrolling things |

Vectors: `WindDir` (x north, y east), `SunDir` and `MoonDir` (towards the light), `SunColor` (0..1, colour and strength of the direct sun: white at noon, orange when low, black at night).
Other parameters in the collection belong to the sky and sea and may change.

## Light levels: how bright should something glow?

The game uses real units: sun 110 000 lux, lamps in **lumens**, exposure in EV100: noon 14.2, golden hour 12.6 → 9, dusk 6.4, night 1.7 to 2.3.
A surface with emissive value `E` (cd/m²) looks white at `1.2 * 2^EV`: about 4 at night, 90 at dusk (20 h), 500 at sunset, 20 000 at noon. So by day only the sun lights things, and by night:

| Thing | Emissive value |
|---|---|
| dim lit window, curtain | 1 – 3 |
| bright shop window, TV | 5 – 10 |
| painted light box, billboard | 6 – 15 |
| neon tube | 40 – 120 (saturated colour, it blooms) |
| bulb, headlight glass, traffic light | 100 – 400 |

Multiply windows with `Night` and lamps or signs with `LampsOn`. Signs that should also read by day need about 1500 while `Night` is 0.

## MF_Wetness: rain on any outdoor surface (roads, pavements, walls, roofs, cars)

Put it last, right before the material outputs. The **material needs "Tangent Space Normal" off** because the function works with the world normal
(convert your normal map with `TransformVector` tangent → world).

| Input | Default | Meaning |
|---|---|---|
| `BaseColor` (3) | .5 | dry colour |
| `Roughness` (1) | .8 | dry roughness |
| `NormalWS` (3) | up | dry normal in world space |
| `Porosity` (1) | .6 | how dark it gets: 0 metal, glass, paint; .5 concrete, asphalt; 1 sand, soil, cloth |
| `Puddles` (1) | .5 | 0 none .. 1 many puddles; only on flat ground |
| `Height` (1) | .5 | height map 0..1; low parts fill first |

Outputs: `BaseColor`, `Roughness`, `NormalWS` (with rain rings near the camera), `PuddleMask`.

## MF_Wind: palms, bushes, flags, awnings → World Position Offset

| Input | Default | Meaning |
|---|---|---|
| `Stiffness` (1) | 0 | bend of the whole plant: height above the pivot / total height (0 foot .. 1 top). From vertex colour, or `(WorldPosition.z − ObjectPosition.z) / height` |
| `Flutter` (1) | 0 | 0 at the stem .. 1 at the leaf tip or the free edge of cloth |
| `BendCm` (1) | 60 | how far the top moves in a storm |
| `FlutterCm` (1) | 6 | how far tips move |
| `FlutterSpeed` (1) | 1 | 1 leaves, .6 heavy cloth |

Give moved meshes a bounds scale of about 1.2. For Nanite foliage set *Max World Position Offset Displacement* in the material (about 100).

## MF_Shore: sand near the waterline

No inputs. Outputs: `Wet` (sand the sea has reached lately: multiply the colour by about .5, roughness .55), `Shine` (a film of water right now: roughness .1),
`Foam` (thin foam left behind: blend to white .8). It follows the same waves as the ocean. `M_Shore` shows how it is used.

## The beach shape

`Tools/worldfx/shore.py` describes sand and sea floor: `ground(x, y)` gives the height in metres that the breakers and the water running up the beach are made for
(land 0, slope 4 % at the waterline, sea level −0.6), `distance(x, y)` the distance to the waterline. `/Game/Sunset/World/Meshes/SM_Shore` is that surface as a mesh at the world
origin (with collision, UV0 = position / 4 m): 46 m of beach, the sea floor out to 700 m, the bay floor. The game adds it by itself **unless the level has an actor with the tag `SunsetShore`**;
put that tag on your own beach if you build one, and keep the shape. The water surface comes from the game too; do not put water into the level.

## Lamps and night lights

- Street lamps come from the city plan. The game puts the light at 8.0 m height and 1.9 m out along the lamp's yaw (`road`), or at 3.85 m above the foot (`path`); build the lamp models to match.
- Other night lights: place `ASunsetNightLight` actors (kind, colour, lumens, radius, cone, length, flicker; optional glowing mesh with a material parameter `Glow` 0..1), **or** tag any actor, static mesh
  component or instanced component `NightLight` with more tags such as `Kind=Neon`, `Color=FF3080`, `Lumens=900`, `Radius=800`, `Cone=60`, `Offset=0,0,120`, `Flicker=Neon` (cones point along +X), **or** list them in
  `Content/Data/night_lights.json`: `[{"p":[x,y,z],"yaw":0,"pitch":-90,"kind":"Neon","color":"FF3080","lumens":900,"radius":8,"cone":180,"length":2,"flicker":"Neon"}]` (metres, degrees).
- Kinds: Road, Path, Neon, Wall, Flood, Festoon. Flicker: None, Neon, Broken, Fire, Pulse. All switch at dusk by themselves; hundreds are fine, only near ones become real lights.

## For code and tests

- Console: `sunset.Hour 18.8`, `sunset.Weather clear|partly|overcast|rain|storm|auto`, `sunset.TimeScale 0` (sun stands still; 60 = one hour in 1.5 s), `sunset.LampShadows 10`, `sunset.LampDistance 170`.
  From the command line: `-ExecCmds="sunset.Hour 18.8, sunset.Weather partly"`.
- `USunsetSky`: `GetWaterHeight(P)` (waves included), `DistanceToShore(P)`, `GetWind()`, `GetWindDir()`, `GetSunDir()`, `SetWetness()`, `Lightning()`, `OnLightning`; the thunder arrives as the sound event `thunder` after the right delay.
- `USunsetLamps`: `AddLamp`, `RemoveLamp`, `SetLampBroken`, `NearestLamp`.
- Tests: `World` (numbers, no GPU), `WorldLook` (pictures; `-Shots=188,23_drive` picks some), `WorldCost` (csv profiles at 1440p, printed by `Tools/worldfx/cost.py`).
  `python Tools/worldfx/check_hlsl.py` compiles all custom nodes in seconds without Unreal; `cloud_preview.py` draws the clouds without Unreal.
- The day's look is one table at the top of `SunsetSkyRig.cpp`; the five weathers are one table at the top of `SunsetSky.cpp`; lamp kinds are one table in `SunsetLamps.cpp`.
