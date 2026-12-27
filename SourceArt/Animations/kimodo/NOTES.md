## Kimodo clips (column "made by")

Made with NVIDIA's motion model Kimodo-SOMA-RP-v1.2 on this PC (licences: `SourceArt/Animations/kimodo/LICENSES.md`), then retargeted to the mannequin, feet locked to the ground, loops closed. Where a first version existed it is kept as `A_<Name>_Old`.
To go back to an old version: delete `SourceArt/Animations/kimodo/clips/A_<Name>.anim.gz`, take the clip out of `Tools/art/anims2/clips2.py` and run `Tools/ue.sh py Tools/art/anims/import_ue.py <Name>`.

Build again (the model is not needed, the chosen samples are in `kimodo/picked`): `$PY Tools/art/anims2/build.py all` (or names), `Tools/ue.sh py Tools/art/anims2/import_ue2.py [Name ...]`, `$PY Tools/art/anims2/doc2.py` (this file, `anims.json`, `Content/Data/anim_sets.json`). **After** `Tools/art/anims/import_ue.py` always run `import_ue2.py`, otherwise the old versions are back.
New motions: prompts in `prompts.py`, job lists in `make_jobs.py`, `bash run_kimodo.sh encode.py <set>` or `gen.py <set>` (both through the queue), look at samples with `rank.py`, `lookb.py`, then add a line to `clips2.py`.

Rules that all of them follow: same lengths, root path and curves as before for Vault_Low, Climb_High, Car_Enter_L, Car_Exit_L, GetUp_*, Hit_Stumble (the tables below stay true);
walks and runs start when the left foot comes down, have two double steps with evenly spaced `L` markers and are shorter than 3 s (the player's code measures the ground speed only for clips below 3 s); replaced walks and runs keep their old speed within 2 percent.
Dances and cheers have a beat (hips low) every 0.5 s from the first frame, like before. Punches, hits and police gestures are new names (`Punch_*`, `Hit_*`, `Guard_Idle`, `Block`, `Police_Stop`, `Baton_Swing`, `Cuffing`): the game code still plays Epic's attacks and hits until somebody asks for these.
Lean_Wall_02 and _03: wall plane 33.5 cm behind the root, like Lean_Wall. Sit_Bench_02 to _04: seat 45 cm, nothing behind the back rest plane 23 cm behind the root. Phone_Call, Walk_Phone, Phone_Idle: phone in the right hand like before (palm centre = 8 along the fingers, 2 out of the palm). Drink_Coffee: cup in the right hand. Fish_02: rod like Fish.
