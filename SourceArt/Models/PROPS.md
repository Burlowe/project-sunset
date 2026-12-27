# Props

Written by `Tools/art/props/props_md.py`, do not edit. Every id is `SourceArt/Models/props/<id>.glb` with `<id>.json` (points, lights, sizes, material names, collision, instances). Metres, front +X, Y left, Z up, origin on the ground in the middle unless the text says otherwise. Pictures: `SourceArt/Models/_preview/props`.

## How to use them

- **Leaves are real geometry**, cut to the outline of the leaf and textured from the `leaf_*` atlases, fully opaque. No alpha cut-outs: they look right from 2 m, and Nanite draws opaque leaves much faster than masked cards. In Unreal switch on Nanite and set *Shape Preservation* to *Preserve Area* (or Voxelize) for everything in Vegetation and for `fence_chain`, `grass_*`, `seaweed_line`, otherwise crowns thin out with distance.
- **Vertex colour** (vegetation only, `wind: true`): R = wind weight (0 root, 1 tips), G = random phase per frond or branch, B = ambient occlusion, multiply it into the colour. The numbers are stored so that the VertexColor node in Unreal reads them unchanged after the usual GLB import (no gamma needed). Leaf normals are bent outwards on purpose: import normals, do not recompute them.
- Give vegetation a random yaw and a scale of 0.9 to 1.12. Coconut palms lean to +X: turn +X towards the sea or the street. `palm_coco_b` needs 4 m free space on its +X side.
- **Wires between power poles**: poles stand with X along the line. For each of the points `wire_1` .. `wire_4` put one `wire_unit` at the point of pole A, turn it so that +X shows to the same point of pole B, scale it (distance, 1, sag). Sag 0.35 m for 25 m, 0.7 m for 40 m. The pitch of the turn covers height differences.
- **Traffic lights**: `signal_pole` + `signal_arm` at its point `arm` (arm along +X, turn it over the road; scale X by length / 7 for other lengths) + one `signal_head` at `head_1` (and `head_2`), turned so that its +X looks at the arriving cars, + one at the pole point `head`, + `signal_ped` at `ped`. Switch the lights by the material slots `Signal_Red`, `Signal_Yellow`, `Signal_Green`, `Signal_Walk`, `Signal_DontWalk`.
- **Street names**: `sign_street_pole` with two `street_plate_<street id>` at the points `plate_a`, `plate_b`; the plate sticks out along +Y, turn +Y along its street.
- Fences, walls and hedges run along Y, 2.5 m (hedge 2 m, rope 2.5 m), front to +X. Panels meet post on post: place them every 2.5 m. `fence_wall` and `rope_posts` have one post at -Y only: close the last one with a `bollard`, a corner piece or a wall.
- `kerb_ramp`: origin on the kerb line (kerb 15 cm), the ramp falls to +X into the road, the yellow plate lies on the pavement. `storm_drain`: lies in the gutter, kerb at -X.
- Wall plants (`ivy_patch`, `vine_bougainvillea`), `garden_hose`: the wall is the plane x = 0. `pool_ladder`: origin on the pool edge, water at +X.
- Lawn: scatter `grass_lawn_a` (dense, about 9 per square metre), some `grass_lawn_b`, few `grass_lawn_c`, only near the player (cull at 25 to 40 m); the ground material does the rest.
- Signs, billboards and posters use finished pictures `SourceArt/ComfyUI/signs/pr_*.png`; please do not redraw them.

## Vegetation

| id | size x, y, z (m) | triangles | what | collision | breakable | instances |
|---|---|---|---|---|---|---|
| `agave` | 1.78 x 1.81 x 0.85 | 10,640 | blue agave with spines, 1.7 m wide | none | no | 140 |
| `bush_bougainvillea` | 3.18 x 3.48 x 2.16 | 103,268 | bougainvillea mound, magenta, 2 m | none | no | 90 |
| `bush_hibiscus` | 2.15 x 1.92 x 1.75 | 37,696 | hibiscus bush in bloom, 1.5 m | none | no | 160 |
| `bush_seagrape` | 4.12 x 3.77 x 2.62 | 40,088 | sea grape, 2.3 m high, 3.5 m wide (dunes, beach edge) | hull | no | 110 |
| `flowers_lantana` | 0.8 x 0.82 x 0.41 | 19,674 | lantana, orange and yellow flower heads, bed of 80 cm | none | no | 200 |
| `flowers_pink` | 0.7 x 0.71 x 0.29 | 7,892 | periwinkle, pink and white, bed of 70 cm | none | no | 260 |
| `flowers_yellow` | 0.78 x 0.79 x 0.32 | 10,380 | beach sunflowers, bed of 70 cm | none | no | 260 |
| `grass_beach` | 1.71 x 1.76 x 1.29 | 2,184 | sea oats on the dune, 1.2 m | none | no | 700 |
| `grass_lawn_a` | 0.49 x 0.5 x 0.07 | 1,380 | lawn clump 45 cm, 7 cm high, for dense scattering near the player (scale 0.8 to 1.2, random yaw) | none | no | 30000 |
| `grass_lawn_b` | 0.49 x 0.5 x 0.12 | 1,140 | lawn clump 45 cm, longer blades, 11 cm | none | no | 12000 |
| `grass_lawn_c` | 0.47 x 0.46 x 0.09 | 1,746 | lawn clump with clover and small white flowers, 45 cm | none | no | 5000 |
| `grass_muhly` | 1.89 x 1.97 x 1.38 | 20,710 | pink muhly grass, 1.1 m, cloud of fine flowers | none | no | 220 |
| `hedge_corner` | 0.97 x 0.99 x 1.36 | 19,880 | hedge corner 0.8 x 0.8; hedges join at its -Y side and at its -X side | box | no | 50 |
| `hedge_end` | 1.06 x 1.16 x 1.37 | 31,080 | hedge end, 1 m along Y; closed end at +Y, joins at y = -0.5 | box | no | 90 |
| `hedge_straight` | 1.05 x 2.1 x 1.36 | 46,760 | clipped hedge, 2 m along Y, 0.8 deep, 1.2 high; both ends open so pieces join | box | no | 260 |
| `ivy_patch` | 0.17 x 2.57 x 2.57 | 31,174 | ivy for walls, 2.4 x 2.6 m; the wall is the plane x = 0, leaves look to +X | none | no | 90 |
| `palm_cluster` | 4.19 x 4.4 x 3.97 | 98,236 | clump of areca palms, 3.4 m | hull | no | 90 |
| `palm_cluster_s` | 2.9 x 2.79 x 2.03 | 39,220 | low clump of young areca palms for beds and planters, 1.8 m | none | no | 120 |
| `palm_coco_a` | 8.7 x 8.91 x 13.34 | 89,604 | coconut palm, 10 m, gentle lean (promenade, beach edge) | hull | no | 70 |
| `palm_coco_b` | 8.13 x 8.15 x 11.19 | 77,340 | coconut palm, 8 m, strong bow over the beach | hull | no | 45 |
| `palm_coco_c` | 8.51 x 9.06 x 15.93 | 98,508 | coconut palm, 12 m, tall and nearly straight | hull | no | 45 |
| `palm_fan_l` | 4.28 x 4.25 x 8.69 | 37,100 | cabbage fan palm, 7 m, old leaf bases on the trunk | hull | no | 45 |
| `palm_fan_s` | 3.87 x 3.94 x 4.07 | 25,128 | cabbage fan palm, young, 3.5 m | hull | no | 40 |
| `palm_royal_l` | 8.3 x 7.98 x 16.77 | 69,772 | royal palm, tall (avenues, hotels) | hull | no | 60 |
| `palm_royal_m` | 6.81 x 7.4 x 13.07 | 58,278 | royal palm, medium (medians, promenade) | hull | no | 70 |
| `palm_royal_s` | 5.6 x 5.95 x 8.67 | 43,222 | royal palm, young (gardens, plazas) | hull | no | 40 |
| `tree_ficus` | 10.57 x 11.17 x 9.99 | 213,762 | banyan fig street tree, 9 m, air roots | hull | no | 70 |
| `tree_ficus_s` | 6.2 x 6.12 x 6.6 | 91,370 | fig tree, clipped, 6 m (streets, squares) | hull | no | 80 |
| `tree_poinciana` | 11.84 x 10.54 x 7.57 | 236,506 | flame tree (poinciana) in bloom, 6.5 m, wide umbrella crown | hull | no | 45 |
| `vine_bougainvillea` | 0.24 x 3.13 x 3.11 | 53,024 | bougainvillea climbing a wall, 3 x 3.4 m; the wall is the plane x = 0 | none | no | 60 |

## Street

| id | size x, y, z (m) | triangles | what | collision | breakable | instances |
|---|---|---|---|---|---|---|
| `bike_aqua` | 1.79 x 0.67 x 1.03 | 4,640 | beach cruiser bicycle, aqua | box | yes | 14 |
| `bike_pink` | 1.79 x 0.67 x 1.03 | 5,080 | beach cruiser bicycle, pink, stands upright | box | yes | 14 |
| `bike_rack` | 1.79 x 2.7 x 1.05 | 16,448 | rack of four hoops with three bikes, 3 m along Y | mesh | no | 16 |
| `billboard_club` | 2.55 x 8.28 x 8.72 | 2,994 | billboard 8 x 4 m on two columns, 8.7 m high, ad: Club Pulsar | box | no | 3 |
| `billboard_coco` | 2.55 x 8.28 x 8.72 | 2,994 | billboard 8 x 4 m on two columns, 8.7 m high, ad: Coco Fresca drink | box | no | 3 |
| `billboard_fuel` | 2.55 x 8.28 x 8.72 | 2,994 | billboard 8 x 4 m on two columns, 8.7 m high, ad: Tidal Fuel | box | no | 3 |
| `billboard_motors` | 2.55 x 8.28 x 8.72 | 2,994 | billboard 8 x 4 m on two columns, 8.7 m high, ad: Halcyon Motors | box | no | 3 |
| `bollard` | 0.31 x 0.31 x 0.91 | 1,152 | concrete bollard with a domed top, 0.9 m | box | no | 170 |
| `bollard_lamp` | 0.23 x 0.23 x 0.93 | 1,368 | steel bollard with a ring of light, 0.95 m (gardens, marina) | box | yes | 110 |
| `bus_stop_pole` | 0.26 x 0.74 x 2.95 | 476 | bus stop pole with flag and timetable, 2.9 m; flag points to +Y | box | yes | 14 |
| `fence_chain` | 0.2 x 2.69 x 2.1 | 2,264 | chain-link fence panel 2.5 x 2.0 m, real wire mesh | box | yes | 160 |
| `fence_iron` | 0.09 x 2.59 x 1.81 | 5,400 | black iron fence panel 2.5 x 1.7 m | box | no | 130 |
| `fence_picket` | 0.13 x 2.63 x 1.18 | 2,040 | white picket fence panel 2.5 x 1.05 m | box | yes | 180 |
| `fence_wall` | 0.38 x 2.69 x 1.43 | 5,022 | garden wall panel 2.5 x 1.25 m: stucco with a field of breeze blocks, one pier at -Y | box | no | 170 |
| `gate_iron` | 0.58 x 4.7 x 2.49 | 7,144 | double drive gate 3.6 m, closed, iron with a curved top, between two stucco piers | mesh | no | 14 |
| `gate_picket` | 0.15 x 1.36 x 1.43 | 864 | white garden gate 1.1 m with an arch, closed | box | no | 36 |
| `kerb_ramp` | 1.67 x 2.5 x 0.16 | 9,662 | kerb ramp: origin on the kerb line, falls 15 cm to +X over 1 m, 1.6 m wide with flares; yellow knob plate on the pavement side | none | no | 90 |
| `lamp_banner` | 0.15 x 1.49 x 1.61 | 1,528 | pair of cloth banners for the road lamps, fixed at the lamp's point 'banner' (origin: pole axis, middle) | none | no | 30 |
| `lamp_park` | 0.44 x 0.53 x 3.93 | 2,288 | lantern on a fluted post, 3.9 m (promenade, park, piers) | box | yes | 75 |
| `lamp_road` | 2.6 x 0.48 x 6.93 | 2,666 | street lamp with one arm to +X, 7 m | box | yes | 140 |
| `lamp_road_double` | 4.32 x 0.48 x 8.13 | 3,726 | street lamp with two arms along +-X, 8 m (coast road median) | box | yes | 45 |
| `manhole` | 0.75 x 0.75 x 0.01 | 4,328 | manhole cover 0.75 m, stands 1 cm out of the asphalt | none | no | 60 |
| `news_stand` | 2.34 x 2.72 x 2.65 | 1,118 | newspaper kiosk 2.4 x 1.4 m, 2.75 m high, open to +X, magazines, awning | mesh | no | 6 |
| `poster_column` | 1.52 x 1.52 x 3.6 | 4,032 | advertising column, 3.6 m, four posters | box | no | 12 |
| `power_pole` | 0.4 x 2.5 x 10.72 | 1,976 | wooden power pole 10.6 m, wires run along X; points wire_1..wire_4 | box | no | 30 |
| `power_pole_trafo` | 1.05 x 2.5 x 10.72 | 4,056 | the same pole with a transformer | box | no | 12 |
| `sign_beach` | 0.26 x 0.6 x 2.55 | 518 | beach access | box | yes | 10 |
| `sign_noparking` | 0.26 x 0.45 x 2.62 | 518 | no parking | box | yes | 26 |
| `sign_oneway_l` | 0.26 x 0.9 x 2.62 | 518 | one way, arrow to the left of the reader | box | yes | 10 |
| `sign_oneway_r` | 0.26 x 0.9 x 2.62 | 518 | one way, arrow to the right of the reader | box | yes | 10 |
| `sign_parking` | 0.26 x 0.45 x 2.62 | 518 | parking 2 hours | box | yes | 26 |
| `sign_speed40` | 0.26 x 0.6 x 2.86 | 518 | speed limit 40 | box | yes | 14 |
| `sign_speed50` | 0.26 x 0.6 x 2.86 | 518 | speed limit 50 | box | yes | 14 |
| `sign_stop` | 0.26 x 0.75 x 2.86 | 454 | stop sign | box | yes | 40 |
| `sign_street_pole` | 0.26 x 0.26 x 3.15 | 762 | holder for two street name plates; points plate_a (upper) and plate_b (lower): put street_plate_<street> there, turned so that its long side runs along its street | box | yes | 50 |
| `signal_arm` | 7.17 x 0.25 x 0.73 | 624 | mast arm, 7 m along +X, origin on the pole axis; points head_1 (6.5 m), head_2 (3.3 m), plate (street name) | none | no | 33 |
| `signal_head` | 0.63 x 0.62 x 1.36 | 2,292 | traffic light, front to +X; origin on the axis of the arm or pole behind it. Lens materials Signal_Red, Signal_Yellow, Signal_Green | none | yes | 66 |
| `signal_ped` | 0.54 x 0.4 x 0.78 | 472 | pedestrian signal, front to +X, origin on the pole axis; faces Signal_DontWalk (upper) and Signal_Walk (lower) | none | yes | 60 |
| `signal_pole` | 0.46 x 0.46 x 6.4 | 582 | traffic light mast 6.4 m, octagonal; points: arm (z 5.75), head (side head), ped (pedestrian head) | box | no | 33 |
| `storm_drain` | 0.5 x 1.0 x 0.01 | 1,022 | kerb drain: iron grate in the gutter, 1.0 x 0.5 m, long side along Y, the kerb is at -X | none | no | 110 |
| `street_plate_bayline` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'bayline', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_calleluna` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'calleluna', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_coralline` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'coralline', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_flamboyan` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'flamboyan', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_lighthouse` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'lighthouse', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_luna` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'luna', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_marlin` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'marlin', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_northshore` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'northshore', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_palmetto` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'palmetto', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_solstice` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'solstice', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `street_plate_sunset` | 0.08 x 1.19 x 0.22 | 216 | double-sided street name plate 'sunset', 1.1 m, sticks out along +Y from the pole axis (origin) | none | no | 8 |
| `tree_grate` | 1.5 x 1.5 x 0.02 | 1,618 | cast iron tree grate 1.5 x 1.5 m with a 70 cm hole | none | no | 150 |
| `wire_unit` | 1.02 x 0.02 x 1.01 | 200 | hanging wire of length 1 along +X with sag 1: scale it (distance, 1, sag) and turn it from pole to pole | none | no | 260 |

## Garden, park, beach, roofs

| id | size x, y, z (m) | triangles | what | collision | breakable | instances |
|---|---|---|---|---|---|---|
| `bandstand` | 10.55 x 9.26 x 9.25 | 78,838 | bandstand for the park, 9 m, eight columns, steps to +X, strings of lights | mesh | no | 1 |
| `basketball_hoop` | 2.03 x 1.8 x 3.95 | 2,476 | basketball hoop, rim 3.05 m, board looks to +X; origin at the pole | box | no | 4 |
| `beach_ball` | 0.42 x 0.42 x 0.42 | 2,380 | beach ball, 42 cm, origin on the ground | hull | no | 30 |
| `bench_wood` | 0.66 x 1.8 x 0.87 | 2,964 | bench with wooden slats and cast iron ends, 1.8 m along Y, looks to +X; points seat_1, seat_2 | box | no | 60 |
| `bin_wheelie_blue` | 0.72 x 0.62 x 1.1 | 1,058 | wheelie bin, blue | box | yes | 35 |
| `bin_wheelie_green` | 0.72 x 0.62 x 1.1 | 1,058 | wheelie bin, green | box | yes | 50 |
| `chalk_sign` | 0.51 x 0.66 x 1.05 | 504 | folding chalkboard of the cafe, 1.05 m, two sides (+X and -X) | box | yes | 18 |
| `driftwood_1` | 2.66 x 0.81 x 0.81 | 1,334 | bleached driftwood trunk, 2.6 m | hull | no | 30 |
| `driftwood_2` | 1.32 x 0.37 x 0.34 | 1,212 | driftwood branch, 1.3 m | none | no | 50 |
| `garden_hose` | 0.93 x 0.84 x 1.05 | 6,980 | garden hose on a wall reel (wall = plane x = 0), end lies on the ground | none | no | 30 |
| `laundry_line` | 0.93 x 4.26 x 2.0 | 7,934 | washing line 4.2 m along Y with shirts, sheet and towels | none | yes | 16 |
| `letter_box` | 0.54 x 0.19 x 1.41 | 404 | letter box with a round top on a wooden post, red flag, door to +X | box | yes | 40 |
| `patio_chair` | 0.6 x 0.52 x 0.94 | 936 | single white garden chair, front to +X | box | yes | 60 |
| `patio_set` | 2.3 x 2.3 x 0.94 | 5,126 | round table with four chairs, 2.2 m | mesh | yes | 40 |
| `patio_table` | 0.8 x 0.8 x 0.74 | 1,184 | small round metal table, 80 cm | box | yes | 30 |
| `picnic_table` | 1.75 x 1.9 x 0.79 | 1,060 | wooden picnic table with two benches, 1.9 m along Y | box | yes | 18 |
| `planter_long` | 1.2 x 2.49 x 1.13 | 83,960 | long concrete planter 2.2 x 0.6 m along Y, planted with agave, muhly grass and periwinkle | box | no | 70 |
| `playground` | 7.04 x 6.0 x 4.08 | 11,508 | playground: tower with roof, slide, climbing wall, bridge, second tower, swings; 9.4 x 6.3 m | mesh | no | 2 |
| `pool_chair` | 1.87 x 0.7 x 0.96 | 1,432 | sun lounger with a white frame and thick cushion, back raised, head at -X, 2.0 m | box | no | 90 |
| `pool_ladder` | 0.64 x 0.6 x 2.05 | 1,376 | pool ladder: origin on the pool edge, water to +X, three steps below | none | no | 16 |
| `rock_1` | 0.58 x 0.61 x 0.48 | 1,280 | weathered limestone rock, about 0.6 m | hull | no | 160 |
| `rock_2` | 1.16 x 1.18 x 0.72 | 5,120 | weathered limestone rock, about 1.2 m | hull | no | 110 |
| `rock_3` | 2.08 x 1.29 x 1.64 | 5,120 | weathered limestone rock, about 2.1 m | hull | no | 70 |
| `rock_4` | 3.6 x 2.99 x 1.74 | 5,120 | weathered limestone rock, about 3.1 m | hull | no | 40 |
| `rock_5` | 3.03 x 2.18 x 1.88 | 5,120 | weathered limestone rock, about 2.5 m | hull | no | 30 |
| `roof_antenna` | 1.7 x 1.04 x 3.4 | 554 | old roof antenna on a tripod, 3.4 m | none | yes | 45 |
| `roof_duct` | 3.52 x 1.32 x 1.45 | 856 | run of roof ducts with a bend and a hood, 3.4 x 1.8 m | box | no | 40 |
| `roof_hatch` | 1.19 x 1.48 x 1.02 | 392 | roof hatch with a ladder rail, 1.2 m | box | no | 30 |
| `roof_pipes` | 2.7 x 1.03 x 0.66 | 1,460 | roof pipes and vents on blocks, 2.8 m along X | none | no | 60 |
| `roof_turbine` | 0.6 x 0.6 x 0.86 | 744 | roof fan, spinning ball type, 0.9 m | box | no | 60 |
| `roof_unit` | 3.08 x 2.03 x 1.6 | 4,546 | large roof air conditioner 2.4 x 1.5 m with a duct | box | no | 45 |
| `rope_posts` | 0.15 x 2.58 x 1.14 | 5,838 | wooden posts with a hanging rope, 2.5 m along Y (one post at -Y, next piece brings the other): beach paths, pier | none | no | 260 |
| `sandcastle` | 1.66 x 1.39 x 0.74 | 7,056 | sandcastle with four towers, shells and a paper flag, 1.1 m | none | yes | 14 |
| `sat_dish` | 0.68 x 0.81 x 1.08 | 1,166 | satellite dish 80 cm, looks to +X and up; origin on the roof or balcony floor | none | no | 90 |
| `seaweed_line` | 1.46 x 4.24 x 0.16 | 29,160 | line of washed-up seaweed, 4 m along Y | none | no | 90 |
| `shells` | 0.73 x 0.65 x 0.06 | 10,840 | handful of shells and a starfish on 80 cm | none | no | 130 |
| `towel_striped` | 1.97 x 1.02 x 0.05 | 5,208 | beach towel, coral and aqua stripes, 1.9 m along X | none | no | 70 |
| `towel_sunset` | 1.97 x 1.02 x 0.05 | 5,208 | beach towel with a sunset picture, 1.9 m along X | none | no | 60 |
| `umbrella_coral` | 2.82 x 2.82 x 2.72 | 3,318 | cafe umbrella 2.8 m, coral, wooden pole, stone foot | box | no | 24 |
| `umbrella_teal` | 2.82 x 2.82 x 2.72 | 3,318 | cafe umbrella 2.8 m, teal, wooden pole, stone foot | box | no | 24 |
| `umbrella_white` | 2.82 x 2.82 x 2.72 | 3,318 | cafe umbrella 2.8 m, white, wooden pole, stone foot | box | no | 60 |

## AI generated objects (Pixal3D), cleaned

| id | size x, y, z (m) | triangles | what | collision | breakable | instances |
|---|---|---|---|---|---|---|
| `atm` | 0.69 x 0.67 x 1.9 | 10,000 | cash machine | box | no | 10 |
| `barrier` | 0.81 x 1.5 x 1.22 | 8,000 | plastic road barrier | box | yes | 60 |
| `bbq` | 0.75 x 0.69 x 1.05 | 9,996 | kettle barbecue | hull | yes | 30 |
| `beach_umbrella` | 2.37 x 2.35 x 2.3 | 9,998 | beach umbrella in a mound of sand | box | yes | 80 |
| `bench_deco` | 0.83 x 1.9 x 0.91 | 7,994 | Deco concrete bench | box | no | 60 |
| `bus_shelter` | 1.6 x 3.3 x 2.62 | 13,982 | bus shelter | mesh | no | 10 |
| `cafe_table` | 0.75 x 1.47 x 0.95 | 18,998 | bistro table with two chairs | box | yes | 80 |
| `cone` | 0.43 x 0.43 x 0.72 | 3,772 | traffic cone | hull | yes | 90 |
| `cooler` | 0.4 x 0.6 x 0.45 | 4,995 | beach cool box | box | yes | 50 |
| `crab_traps` | 0.88 x 1.01 x 1.36 | 15,894 | crab traps with a buoy | box | yes | 20 |
| `dumpster` | 1.35 x 1.95 x 1.38 | 10,997 | dumpster | box | no | 40 |
| `flamingo` | 0.79 x 1.25 x 2.4 | 10,000 | large pink flamingo sculpture | box | no | 6 |
| `hydrant` | 0.45 x 0.47 x 0.79 | 8,998 | fire hydrant | hull | yes | 60 |
| `icecream_cart` | 1.03 x 1.65 x 2.05 | 15,994 | ice cream cart | box | yes | 5 |
| `kayak` | 3.3 x 0.82 x 0.72 | 9,998 | sea kayak | box | no | 12 |
| `mailbox` | 0.62 x 0.58 x 1.3 | 7,998 | street post box | box | yes | 20 |
| `newspaper_box` | 0.55 x 0.57 x 1.15 | 4,998 | newspaper box | box | yes | 40 |
| `oil_drum` | 0.61 x 0.6 x 0.89 | 7,000 | oil drum | hull | yes | 40 |
| `parcel` | 0.48 x 0.62 x 0.55 | 5,000 | parcels | box | yes | 24 |
| `parking_meter` | 0.29 x 0.35 x 1.6 | 5,998 | parking pay station | box | yes | 50 |
| `planter_agave` | 0.7 x 0.71 x 1.05 | 12,000 | terracotta pot with agave | box | yes | 60 |
| `planter_big` | 1.24 x 1.17 x 1.55 | 19,203 | square planter with monstera and bromeliads | box | no | 70 |
| `statue_marlin` | 1.43 x 2.44 x 3.4 | 13,998 | bronze marlin statue | box | no | 2 |
| `sunlounger` | 2.0 x 0.87 x 0.98 | 11,990 | wooden sun lounger | box | no | 80 |
| `surfboards` | 1.16 x 1.01 x 2.45 | 9,992 | rack with four surfboards | box | yes | 12 |
| `trash_beach` | 0.6 x 0.59 x 0.95 | 7,998 | beach bin, steel drum | hull | yes | 60 |
| `trash_bin` | 0.6 x 0.6 x 1.05 | 8,628 | street bin | box | yes | 110 |
| `tyre_stack` | 0.74 x 0.73 x 0.84 | 10,998 | four tyres | hull | yes | 24 |
| `vending_snack` | 0.8 x 0.95 x 1.83 | 9,937 | snack machine | box | no | 14 |
| `vending_soda` | 0.78 x 0.99 x 1.85 | 8,994 | soft drink machine | box | no | 24 |

## AI objects that have not arrived yet

Planned size and use, so that places can be kept free. They come with `Tools/art/props/ai_watch.sh` as soon as the raw file exists.

| id | planned size | what | collision | breakable | instances |
|---|---|---|---|---|---|
| `patio_heater` | height 2.55 m | cafe parasol on a round foot | hull | yes | 40 |
| `gas_pump` | height 2.05 m | fuel pump | box | yes | 8 |
| `hotdog_cart` | height 2.3 m | hot dog cart | box | yes | 5 |
| `fountain` | height 2.6 m | stone fountain | mesh | no | 3 |
| `tool_chest` | height 1.45 m | tool chest | box | no | 6 |
| `engine_stand` | height 1.25 m | engine on a stand | box | no | 4 |
| `jukebox` | height 1.52 m | jukebox | box | no | 4 |
| `arcade` | height 1.78 m | arcade machine | box | no | 12 |
| `dj_booth` | length 2.0 m | DJ table | box | no | 2 |
| `sofa_club` | length 2.7 m | club sofa | mesh | no | 12 |
| `cash_register` | height 1.35 m | shop counter with cash register | box | no | 10 |
| `shopping_cart` | height 1.02 m | shopping trolley | box | yes | 24 |
| `fridge_shop` | height 2.0 m | drinks fridge | box | no | 14 |
| `shelf_shop` | height 1.75 m | supermarket shelf | box | no | 24 |
| `clothes_rack` | height 1.55 m | clothes rack | box | yes | 14 |
| `mannequin` | height 1.88 m | shop mannequin | hull | yes | 12 |
| `boat_engine` | height 1.45 m | outboard engine on a stand | hull | no | 12 |
| `ac_unit` | length 0.95 m | air conditioner | box | yes | 160 |
| `roof_vent` | length 1.9 m | roof vents and ducts | box | no | 50 |
| `garden_set` | height 0.95 m | garden flamingo and bird bath | hull | yes | 16 |
| `suitcase` | length 0.66 m | old suitcase | box | yes | 6 |

## Rejected AI objects

- `fountain`: stand-in has water and jets, this one is dry
