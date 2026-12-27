# Project Sunset

A free third person open world game in **Santa Vela**, an invented seaside town on a barrier island: drive, walk, work, race, get into trouble and
out of it again, from sunrise to neon night. Unreal Engine 5.9, C++, no Blueprints. All text in the game is Turkish.

Made by **Pronalt**. Large parts of the code, pictures, models, motions, music and sounds were made with AI tools; `CREDITS.md` names them.

To play, download the packaged game from the releases page. This repository is the source. You may change and share it, but not sell it.

*[Türkçe açıklama aşağıda.](#türkçe)*

## What is here

| Folder | Content |
|---|---|
| `Source/Sunset` | the game: player, cars, traffic, people, police, missions, menus, sky and sea, sound, and its automatic play tests (`QA`) |
| `Content/Data` | town plan, missions, cars, shops, credits as JSON |
| `SourceArt` | models (GLB), motions, sound effects and part of the textures from which the Unreal assets are built |
| `Tools` | scripts that make the art, import it, build the map, test and package the game |
| `Docs` | notes on the art, the materials and the import |

## What is left out, and why

Unreal assets (`Content/*.uasset`) are not stored here; the scripts build them. Also missing, because their licences do not allow passing them on
as source: Epic's template characters and animations, the people made with MetaHuman, the computer voices (`Content/Data/voices.json`) and
the recorded voice of one character. The radio songs and most of the generated base textures and advert pictures are missing too; the prompts for
them are in `Tools/art/jobs` and `Tools/audio/compose.py` (they need ComfyUI and the models named in `ASSET_REGISTRY.md`). The game runs without them: people fall back to the engine's mannequin, dialogue has subtitles.
`LICENSE-ASSETS.md` has the details.

## Build it

This way was used on one Windows 11 PC (RTX 4080, 32 GB RAM). It has not been tried on a second one, so expect to adjust paths.

1. Install Unreal Engine 5.9 and Visual Studio 2022 with C++ for games, Git for Windows (the scripts are Bash), Blender 5.3 and Python 3 with
   `numpy pillow scipy opencv-python trimesh`.
2. Tell the scripts where things are, if they are not found: environment variables `UE_ROOT` (folder `UE_5.9`), `BLENDER` (blender.exe), `PY` (python.exe).
3. Copy Epic's template content from your engine into the project:
   `Templates/TemplateResources/High/Characters/Content` to `Content/Characters`, and
   `Templates/TP_ThirdPerson/Content/Variant_Combat` to `Content/Variant_Combat`.
4. Build the editor: `bash Tools/build.sh`
5. Build the assets, in this order. Each script was used on its own while the game was made; the whole chain in one go has not been tried.
   Every script starts with a description of its options. `$PY` is your Python, `ue.sh py` runs a script inside the Unreal editor, `pygpu` the same
   with a graphics card.
   - pictures: `$PY Tools/art/tech/fx_tex.py`, `$PY Tools/worldfx/textures.py`, `$PY Tools/vehicle/make_fx_textures.py`, `$PY Tools/art/cars/textures.py`
   - master materials: `bash Tools/ue.sh pygpu Tools/art/tech/masters_ue.py`
   - textures, signs, materials, models: `bash Tools/art/tech/refresh.sh`
   - cars: `bash Tools/ue.sh py Tools/vehicle/import_proto.py`, `bash Tools/art/cars/ue_import.sh --all`, `bash Tools/ue.sh pygpu Tools/vehicle/dent_masters.py`
   - sky, sea and weather: `bash Tools/ue.sh py Tools/worldfx/all_ue.py`
   - menus and markers: `bash Tools/ue.sh pygpu Tools/ui/import_ui.py`, `bash Tools/ue.sh pygpu Tools/missions/make_materials.py`
   - sounds: `$PY Tools/audio/make.py`, `bash Tools/ue.sh py Tools/audio/import_audio.py`
   - animations: `Tools/art/anims` and `Tools/art/anims2` build and import them; they need Epic's animations from step 3
   - town floor, props and the map: `bash Tools/world/build_all.sh tex ground built models ue level`
6. Play: open `ProjectSunset.uproject` and the map `/Game/Maps/SantaVela`, or package: `bash Tools/package.sh myname Shipping`
7. Tests: `bash Tools/ue.sh test Smoke /Game/Maps/SantaVela`

## Licence

The source is open to read, change and share, **but not for commercial use**.

| | |
|---|---|
| Play it, study it, change it, add to it | yes |
| Share it or your changed version free of charge | yes, with **"Project Sunset by Pronalt"** visible, a changed version with **"Based on Project Sunset by Pronalt"** |
| Videos, streams, reviews, also with advertising | yes, with **"Project Sunset by Pronalt"** visible in the video or its description |
| Sell the game, a changed version or parts of it | **no** |
| Any other commercial use | ask first, for example with an issue in this repository |

Code and scripts: PolyForm Noncommercial 1.0.0 (`LICENSE`). Own art, sound, texts and data: CC BY-NC 4.0, with exceptions (`LICENSE-ASSETS.md`).
This table is a summary; those files decide. The packaged game has its own terms: `LICENSE.txt` in its folder.
Unreal Engine itself is not part of this repository and has its own licence from Epic Games.

---

## Türkçe

**Project Sunset**, Santa Vela adlı hayalî sahil kasabasında geçen ücretsiz bir açık dünya oyunudur. Yapan: **Pronalt**. Oyunun büyük bölümü yapay
zekâ araçlarıyla üretildi; hepsi `CREDITS.md` içinde yazılı. Oynamak için "Releases" sayfasından hazır oyunu indir; burası kaynak kodudur.

- **Burada olmayanlar:** Unreal varlık dosyaları (betikler üretir), Epic'in şablon karakter ve animasyonları, MetaHuman ile yapılmış insanlar,
  bilgisayar sesleri ve Benny'nin gerçek sesi. Lisansları kaynak olarak paylaşmaya izin vermiyor. Oyun bunlarsız da çalışır: konuşmalar altyazılıdır.
- **Derleme:** yukarıdaki "Build it" adımları. Unreal Engine 5.9, Visual Studio 2022, Blender 5.3 ve Python gerekir.
- **Lisans:** kaynak herkese açık, **ticari kullanım yasak**.
  - Oynayabilir, inceleyebilir, değiştirebilir, üstüne ekleme yapabilirsin.
  - Oyunu ücretsiz paylaşabilirsin; **"Project Sunset, Pronalt"** yazısı görünür olmalı.
  - Değiştirdiğin hâlini de ücretsiz paylaşabilirsin; **"Pronalt'ın Project Sunset oyunundan uyarlanmıştır"** yazısı görünür olmalı.
  - Video, yayın ve inceleme serbest, reklam geliri alabilirsin; videoda ya da açıklamasında **"Project Sunset, Pronalt"** görünür olmalı.
  - Oyunu, değiştirilmiş hâlini ya da parçalarını satamazsın. Başka bir ticari kullanım için önce sor (örneğin bu depoda bir "issue" açarak).
  - Kod: PolyForm Noncommercial 1.0.0 (`LICENSE`). Kendi çizim, model, ses ve metinlerimiz: CC BY-NC 4.0, istisnalarıyla `LICENSE-ASSETS.md`.
    Bu bir özettir, geçerli olan o dosyalardır. Hazır oyunun koşulları kendi klasöründeki `LICENSE.txt` dosyasındadır.
