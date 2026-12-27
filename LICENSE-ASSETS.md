# Licence of the art, sound, texts and data

Code and scripts (`Source`, `Tools`, `Config`, the project file) are under the PolyForm Noncommercial License 1.0.0, see `LICENSE`. This file is about everything else.

## Free to use, not for sale: CC BY-NC 4.0

Pictures, textures, models, motions, the plan of the town, music written in code, sound effects, story texts and game data in `SourceArt` and
`Content/Data`, and the texts in `Docs` and the app icon in `Build`, are published under [Creative Commons Attribution-NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/legalcode),
as far as there are rights in them. Full text: `LICENSE-CC-BY-NC-4.0.txt`.

- You may use, change and share them, but **not for commercial purposes**: no selling, alone, in a game or in an asset pack.
- The name must stay visible: **"Project Sunset by Pronalt"**, or for a changed version **"Based on Project Sunset by Pronalt"**. Please put it in
  the main menu or the credits of a game, and on the page where the game is offered. The same words in another language are fine. CC BY-NC also asks for
  a link to the licence and a note if you changed something.
- For commercial use, ask Pronalt first.

### Additional permission by Pronalt: videos and pictures

You may record, stream and publish videos and pictures of Project Sunset and of changed versions of it: gameplay, reviews, guides, stories,
making-of. This also holds when the video or the channel earns advertising money, for example on YouTube or Twitch.
Condition: "Project Sunset by Pronalt" (or the same in another language) is named where viewers can see it, in the video, in its description or next to
the picture.
This permission is for videos and pictures only. It does not allow selling the game, a changed version, parts of them, or goods with pictures of them.
It covers what belongs to Pronalt; material of others in the packaged game keeps its own terms.

Large parts were made with generative AI (see `CREDITS.md`). Whether such output is protected by copyright differs from country to country;
these terms apply as far as it is.

## In this repository, but made by others

| What | Whose | Licence |
|---|---|---|
| `SourceArt/Animations/kimodo/soma30_rest.npy` (rest position of 30 joints) | Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES, from the source of Kimodo | Apache 2.0: `LICENSE-APACHE-2.0.txt`. **Not** CC BY-NC |
| Letter shapes of Roboto in the sign models | Google | Apache 2.0, same text |
| Letter shapes of Blender's built-in font on some houses and cars | Blender Foundation and the authors of the font | SIL Open Font License |

Some labels, posters and gauges are pictures drawn with fonts that come with Windows. No font file is in this repository.

## Tools whose output is in this repository

What their terms say about output, as read in December 2026. This is a summary, not legal advice. It is about the tools and gives you no rights in our
files: for those the terms at the top of this file apply.

| Tool | Used for | Terms for output |
|---|---|---|
| MOSS Image SFT | textures, signs, concept picture | Apache 2.0, no condition for output |
| Krea 2 Turbo | pictures of street objects (`SourceArt/ComfyUI/models`) | output belongs to the user; commercial use free below a yearly revenue limit |
| Pixal3D, BiRefNet | street objects in 3D | MIT, no condition for output |
| NVIDIA Kimodo | motions | NVIDIA claims no ownership of output, see `SourceArt/Animations/kimodo/LICENSES.md` |
| OpenAI Codex (Sound) | sound effects (`SourceArt/Audio/takes`) | output belongs to the user; do not claim that a person made it |

## Not in this repository, not covered by the licences above

These are in the packaged game or were used to make it, but they are not ours to pass on as source:

| What | Why | How to get it |
|---|---|---|
| Unreal Engine, its template characters and animations (`Content/Characters`, `Content/Variant_Combat`), animations laid on Epic's skeleton | Epic Games' licence for Unreal Engine | from your own Unreal Engine installation, see `README.md` |
| The people of the town, built on MetaHuman bodies, and pictures painted over them | Epic Games' MetaHuman licence; it also forbids training AI with them | rebuild with `Tools/art/people` and your own MetaHuman installation |
| Radio songs, menu, pursuit and club music made with ACE Music | left out on purpose; the output may not be used to train AI | the prompts are in `Tools/audio/compose.py` |
| Computer voices made with Boson AI's Higgs Audio, and their table `Content/Data/voices.json` | non-commercial licence of the model | the game runs with subtitles without them |
| The voice of Benny Ortega, spoken by Pronalt | recording of a real person. **No voice cloning, no AI training** | not available |
| Fonts | Roboto (Apache 2.0, Google) comes with Unreal Engine | from your own Unreal Engine installation |

If you play or share the packaged game, its own `LICENSE.txt` and `ThirdPartyNotices.txt` apply.

## Names

"Project Sunset", the logo and the name "Pronalt" are not licensed as a brand: please give a changed version another name.
