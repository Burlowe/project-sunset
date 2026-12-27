# Varlık kaydı

| Varlık | Araç | Kaynak |
|---|---|---|
| Mannequin iskeleti ve temel animasyonlar | Epic Games, UE 5.9 şablon içeriği | `Content/Characters` |
| `konsept_sahil` | MOSS Image SFT | `SourceArt/ComfyUI/konsept` |
| Dikişsiz dokular (43) | MOSS Image SFT + SeamlessTiling | `Tools/art/jobs/textures.json` |
| Nesne görselleri (36 yapıldı, 51 planlı) | Krea 2 Turbo (`krea2_turbo`, 8 adım) | `Tools/art/jobs/objects.json`, resimler `SourceArt/ComfyUI/models` |
| 3D nesneler | Pixal3D (ComfyUI), sonra Blender | `Tools/art/jobs/objects3d.json` |
| Binalar, arabalar, sokak ve dükkân nesneleri | Blender, koddan (`Tools/art`) | `SourceArt/Models` |
| Hizmet binalarının 3B tabela harfleri | Roboto (Apache 2.0) ve kodla çizilmiş kendi el yazımız | `Tools/art/services/svc.py`, `script.py` |
| Evlerdeki ve arabalardaki 3B harfler | Blender'ın kendi yazı tipi (SIL OFL) | `Tools/art/homes/common.py`, `Tools/art/cars` |
| Paket, afiş, menü ve gösterge resimlerindeki yazılar | Windows ile gelen yazı tipleriyle çizilmiş **resim**; yazı tipi dosyası yok | `Tools/art/services/atlas.py`, `Tools/art/cars/textures.py` |
| `_proto/otomobil`, `_proto/proto_parts` | Blender, koddan; projenin ilk deneme arabası, bu proje için yapıldı | `SourceArt/Models/_proto` |
| Karakterler (34) | MetaHuman (Epic Games) + Blender; kıyafet resimleri FLUX.2 klein 9B | kaynak kopyasında yok, `Tools/art/people` |
| Yeni hareketler (87) | NVIDIA Kimodo | `SourceArt/Animations/kimodo/picked` |
| `soma30_rest.npy` (30 eklemin duruşu) | NVIDIA Kimodo kaynağından, Apache 2.0 | `SourceArt/Animations/kimodo`, metin `LICENSE-APACHE-2.0.txt` |
| Radyo şarkıları (9), menü, takip ve kulüp müziği | ACE Music v1 Flash | kayıtlar kaynak kopyasında yok; istemler `Tools/audio/compose.py` |
| Ses efektleri | OpenAI Codex Sound; kalanı kodla | `SourceArt/Audio/SOUNDS.md` |
| Bilgisayar sesleri (188 replik) | Boson AI Higgs Audio (Higgs TTS 3) | kaynak kopyasında yok |
| Benny Ortega'nın sesi | Pronalt'ın kendi kaydı | kaynak kopyasında yok, kopyası üretilemez |

<!-- ai-props -->
## Yapay zekâ ile yapılan sokak nesneleri

Resim (ComfyUI, yerel) -> 3B model -> `Tools/art/props/clean_ai.py` (Blender) -> Unreal. İstemin ortak başı ve sonu `Tools/art/jobs/objects.json` içinde (`prefix`, `suffix`).

| Nesne | Modeller | Üçgen | Ölçü | İstem |
|---|---|---|---|---|
| `vending_soda` | Krea 2 Turbo + Pixal3D | 8,994 | 0.78 x 0.99 x 1.85 m | tall soft drink vending machine for the street, painted steel housing with a turquoise and coral wave design, front window with six neat rows of plain solid coloured cans, coin panel with keypad on the right side of the front, pick-up flap at the bottom, sun faded paint, light scratches. |
| `vending_snack` | Krea 2 Turbo + Pixal3D | 9,937 | 0.8 x 0.95 x 1.83 m | snack vending machine, dark blue painted steel housing, front window with rows of plain colourful bags and bars, keypad panel on the right, pick-up flap at the bottom, lightly scratched. |
| `trash_bin` | Krea 2 Turbo + Pixal3D | 8,628 | 0.6 x 0.6 x 1.05 m | round municipal street rubbish bin, vertical dark green painted steel slats around a closed dark inner bin, domed steel lid with one wide opening at the side, solid round base ring, worn paint with small rust spots. |
| `trash_beach` | Krea 2 Turbo + Pixal3D | 7,998 | 0.6 x 0.59 x 0.95 m | beach rubbish barrel, blue painted steel oil drum with a yellow domed lid with a round opening, paint sun faded and chipped, a little rust along the rims. |
| `dumpster` | Krea 2 Turbo + Pixal3D | 10,997 | 1.35 x 1.95 x 1.38 m | large dark green steel waste container with vertical ribs and two closed black plastic lids, side pockets for the truck forks, small wheels, dents, scratches and rust streaks. |
| `bench_deco` | Krea 2 Turbo + Pixal3D | 7,994 | 0.83 x 1.9 x 0.91 m | park bench with two massive cast concrete Art Deco end pieces with rounded streamlined steps, thick pastel pink painted wooden slats for seat and backrest, weathered. |
| `hydrant` | Krea 2 Turbo + Pixal3D | 8,998 | 0.45 x 0.47 x 0.79 m | fire hydrant, chunky cast iron, weathered yellow body, red domed cap and red side caps with bolts, flange with bolts at the bottom, chipped paint, short stout shape. |
| `parking_meter` | Krea 2 Turbo + Pixal3D | 5,998 | 0.29 x 0.35 x 1.6 m | parking pay station, slim square grey-blue painted steel pillar with a small tilted solar panel on top, small dark screen, buttons and card slot at chest height, foot plate with bolts, lightly weathered. |
| `newspaper_box` | Krea 2 Turbo + Pixal3D | 4,998 | 0.55 x 0.57 x 1.15 m | free newspaper dispenser box, faded red painted sheet metal cabinet with a front door with a large dark window and a pull handle, sloped top, standing on a thick short pedestal with a square foot plate, chipped paint. |
| `mailbox` | Krea 2 Turbo + Pixal3D | 7,998 | 0.62 x 0.58 x 1.3 m | street post box, deep teal painted cast steel with a rounded barrel top, pull-down hatch at the front, rivets, four short thick legs, chipped paint. |
| `cooler` | Krea 2 Turbo + Pixal3D | 4,995 | 0.4 x 0.6 x 0.45 m | beach cool box, blue plastic body with a white lid, closed, thick white carrying handle folded down, lightly scuffed. |
| `cafe_table` | Krea 2 Turbo + Pixal3D | 18,998 | 0.75 x 1.47 x 0.95 m | round bistro cafe table with a white marble top on a black cast iron column foot, with exactly two wicker bistro chairs facing each other on opposite sides, chairs with thick dark wooden frames and closed woven seats and closed woven backs. |
| `planter_big` | Krea 2 Turbo + Pixal3D | 19,203 | 1.24 x 1.17 x 1.55 m | big square light concrete street planter with a lush dense tropical plant arrangement, large monstera leaves and red bromeliads, dark soil. |
| `planter_agave` | Krea 2 Turbo + Pixal3D | 12,000 | 0.7 x 0.71 x 1.05 m | round weathered terracotta pot with one big blue-green agave with thick pointed leaves. |
| `atm` | Krea 2 Turbo + Pixal3D | 10,000 | 0.69 x 0.67 x 1.9 m | free standing street cash machine kiosk, dark blue housing with a gold band, dark screen, keypad, card slot and cash slot, small hood above the screen. |
| `icecream_cart` | Krea 2 Turbo + Pixal3D | 15,994 | 1.03 x 1.65 x 2.05 m | vintage ice cream cart, pastel pink and mint painted wooden body, round steel lids on the top, two big thick spoked wheels, small scalloped striped awning on four posts. |
| `fountain` | Krea 2 Turbo + pixal3d | elendi: stand-in has water and jets, this one is dry | | round three-tier stone park fountain with Art Deco shell ornaments and a wide low round basin, weathered light limestone, completely dry, without water. |
| `statue_marlin` | Krea 2 Turbo + Pixal3D | 13,998 | 1.43 x 2.44 x 3.4 m | public bronze sculpture of a leaping marlin fish with a raised sail fin and a long pointed bill, green-brown patina, on a square light stone pedestal. |
| `flamingo` | Krea 2 Turbo + Pixal3D | 10,000 | 0.79 x 1.25 x 2.4 m | large flamingo sculpture, painted glossy pink fibreglass, stylised and smooth, two thick legs close together, standing on a round white base, black beak tip. |
| `tyre_stack` | Krea 2 Turbo + Pixal3D | 10,998 | 0.74 x 0.73 x 0.84 m | stack of four used black car tyres lying flat on top of each other, slightly shifted, dusty rubber with worn tread. |
| `oil_drum` | Krea 2 Turbo + Pixal3D | 7,000 | 0.61 x 0.6 x 0.89 m | blue painted steel oil drum with two rolled ribs, closed top with two bungs, dents, scratches and rust. |
| `sunlounger` | Krea 2 Turbo + Pixal3D | 11,990 | 2.0 x 0.87 x 0.98 m | wooden sun lounger with a raised backrest, thick white cushion and a rolled striped towel at the foot end, solid teak frame. |
| `beach_umbrella` | Krea 2 Turbo + Pixal3D | 9,998 | 2.37 x 2.35 x 2.3 m | open beach umbrella with wide coral and white stripes, short hanging edge, thick wooden pole, standing in a small mound of sand. |
| `surfboards` | Krea 2 Turbo + Pixal3D | 9,992 | 1.16 x 1.01 x 2.45 m | sturdy wooden rack with four colourful surfboards standing upright side by side, tips up, each in one or two plain colours with a stripe. |
| `kayak` | Krea 2 Turbo + Pixal3D | 9,998 | 3.3 x 0.82 x 0.72 m | orange plastic sea kayak with a black cockpit rim and black deck lines, lying on two low wooden blocks. |
| `crab_traps` | Krea 2 Turbo + Pixal3D | 15,894 | 0.88 x 1.01 x 1.36 m | stack of three weathered wooden lobster traps made of thick slats, with a coil of thick rope and one red and white buoy on top. |
| `bus_shelter` | Krea 2 Turbo + Pixal3D | 13,982 | 1.6 x 3.3 x 2.62 m | small bus shelter with a curved white roof, closed light grey back wall, wooden bench inside and a solid poster box with a plain turquoise picture at one side, Art Deco influence. |
| `barrier` | Krea 2 Turbo + Pixal3D | 8,000 | 0.81 x 1.5 x 1.22 m | orange plastic road barrier with a white stripe, chunky water filled type with a wide foot, scratched and dirty. |
| `cone` | Krea 2 Turbo + Pixal3D | 3,772 | 0.43 x 0.43 x 0.72 m | orange traffic cone with two white reflective bands and a square black rubber foot, dirty and scuffed. |
| `bbq` | Krea 2 Turbo + Pixal3D | 9,996 | 0.75 x 0.69 x 1.05 m | black kettle barbecue grill with a closed round lid with a wooden handle, three sturdy legs, two wheels, ash tray below. |
| `parcel` | Krea 2 Turbo + Pixal3D | 5,000 | 0.48 x 0.62 x 0.55 m | stack of three brown cardboard parcels of different size with brown tape and small blank white labels, slightly dented corners. |
<!-- /ai-props -->
