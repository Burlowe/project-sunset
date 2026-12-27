# Son Işık — story and missions of Project Sunset

Team notes in English; everything the player reads is Turkish and lives in `Content/Data/missions.json` and `shops.json`.

## Tone

Warm, witty, a little neo-noir. People speak in short lines and answer sideways. The joke never stops the scene, nobody swears, nobody explains the plot twice.
A line is at most about 110 characters, because it has to be read while driving. The villain is polite; the friends are not.

## People

| Id | Name | Who | Voice |
|---|---|---|---|
| (player) | Teo Varga, 29 | left Santa Vela eight years ago without a goodbye, comes back by bus | dry, few words |
| lola | Lola Quintero | mechanic, owns Lola'nın Garajı, his oldest friend; Crane bought her debt from the bank | sharp, tender only by accident |
| nina | Nina Sol | runs Club Pulsar, pays "protection" to Crane | calm, precise |
| dex | Dex Monroe | sells cars at Halcyon Motors, organises the Gün Batımı Kupası | salesman, sentimental about paint |
| ruiz | Kaptan Ruiz | sees everything at the marina, never sleeps | sea stories with a point |
| benny | Benny Ortega | Crane's accountant, lives on a boat, afraid of the sea; keeps two ledgers | counts things to stay calm |
| hale | Komiser Hale | the one cop with one salary | flat, honest |
| sorel | Sorel | races and guards for Crane | loud |
| (phone) | Viktor Crane | buys the coast piece by piece; his smile is on every billboard | courteous threat |

## Arc

Crane needs four plots to own the whole coast: the garage, the club, the marina office and the car showroom. What he cannot buy he takes. The proof is the second
ledger, "the real one". Teo comes home to a debt that is not his and ends up carrying the ledger to the lighthouse while the sun goes down.

| # | Id | Title | Giver, place | What makes it its own | Pays |
|---|---|---|---|---|---|
| 1 | `eve_donus` | Eve Dönüş | starts by itself at home | first steps, first car, the town seen through the windscreen | 350 |
| 2 | `dort_paket` | Dört Paket | Lola, garage | four addresses, one clock, the player picks the order; walks the last metres | 900 + 4 per second left |
| 3 | `taksimetre` | Taksimetre | Lola, garage | three passengers with moods; the last one is Nina | 500 + fares, **the Pico** |
| 4 | `kirmizi_iz` | Kırmızı İz | Dex, showroom | clues, a witness, a fist fight, two stars, then drive gently | 2 200 |
| 5 | `gun_batimi_kupasi` | Gün Batımı Kupası | Dex, Café Palmera | two laps against Mako, Perla and Sorel | 5 000, dealer discount |
| 6 | `golge` | Gölge | Nina, club, night | follow the courier without being seen | 2 600 |
| 7 | `narin_yolcu` | Narin Yolcu | Benny, Miramar Grand | against the clock with a passenger whose stomach is the health bar | 3 800 |
| 8 | `son_isik` | Son Işık | Lola, garage | fight, ledger, a choice on the phone, police, lighthouse, pier at sunset | 18 000 (+15 000) |

Side jobs: `sisedeki_mesajlar` (after 1, six bottles on the beach), `kurye_turu` (after 2, repeatable, four random addresses), `taksi_vardiyasi` (after 3, repeatable),
`gece_yarisi` (after 5, repeatable, the other way round at night).

The choice in the finale: refuse Crane (three stars) or take his 15 000 $ and not burn anything (four stars). Both end at the lighthouse; Hale has one line more for the second.

## Economy

Start 250 $. The story alone pays about 34 000 $ (49 000 with Crane's generosity). The first car (Pico) comes with mission 3, a bought Meridian (9 500, after the cup 8 075) fits
after the cup, the Strix (42 000, after the cup 35 700) after the finale or with a few side jobs. A taxi shift brings about 250 to 400 $, a courier round 300 to 700 $, the night race 1 500 $.
Repairs cost 60 $ + 11 % of the car's price for a total wreck, paint 300 to 450 $.

## How a mission is written

A mission is a list of steps in `missions.json`. Each step has a `type`, a HUD `text`, actions on entry (`do`) and lines (`say`, spoken while playing).

| type | fields | done when |
|---|---|---|
| `goto` | `place`, `radius` m, `car`, `foot`, `stop` | there (in that car / on foot / standing) |
| `enter` | `car` | the player sits in it |
| `talk` | `person`, `lines`, `auto` (0 at once, or metres), `extra_if` + `extra` | the lines are over; the camera cuts between the two |
| `aboard` | `person`, `car`, `seat` | the passenger sits, the player drives |
| `deliver` | `car`, `stops`, `pick`, `range`, `time_bonus` | every parcel is handed over |
| `collect` | `items`, `need`, `touch`, `label` | enough was taken or looked at |
| `taxi` | `car`, `fares`, `script` | the shift is over |
| `race` | `through`, `laps`, `rivals`, `need`, `grid` | finished at least `need`-th |
| `follow` | `target`, `through`, `from`, `min`, `max`, `speed` | the courier arrived and the player is near |
| `beat` | `people`, `health`, `damage`, `wake` | all are down |
| `lose` | `stars` | no stars |
| `choose` | `options` with `flag`, `lines`, `do` | one was picked |
| `wait` | `seconds` | time and lines are over |

Any step: `checkpoint` (retry starts here), `if` / `unless` (a flag from a choice), `do` and `then` (actions on entry and exit).
Actions: `car`, `person`, `remove`, `board`/`in`/`seat`, `leave`, `walk`/`to`, `play`/`anim`, `stars`, `nopolice`, `keep`/`min`/`label` (damage limit), `timer` (0 stops it), `comfort`/`sense`,
`hour`, `weather`, `traffic`, `heal`, `money`/`reason`, `flag`, `hint`, `sound`.
Places: `garage`, `park:garage:1`, `road:garage:-20`, `x:sunset/marlin`, `-120,45,90`, `car:van`, `person:lola`, each with an optional `@forward,right,turn` in metres and degrees.

If something stands on the spot now (a plant, a bench), people and rings move to the nearest free place by themselves.

## Where the numbers are

| What | Where |
|---|---|
| waiting times, retry, passenger comfort | `SunsetFlow` in `Missions/SunsetMissions.cpp` |
| fist fights | `SunsetBrawl` in `Missions/SunsetMissionActors.cpp` |
| race, rubber band, tailing, taxi fares | `SunsetDrive` in `Missions/SunsetObjectiveDrive.cpp` |
| how rivals steer and brake | `SunsetDriver` in `Missions/SunsetPathDriver.cpp` |
| repair and tow prices | `SunsetPrices` in `Missions/SunsetShops.cpp`; everything else in `shops.json` |
| ring sizes, dialogue light | `SunsetRing`, `DialogueFill` in `Missions/SunsetObjective.cpp` |

## Tests

`Missions` and `MissionsLate` play all twelve missions (teleporting, with the real interact calls), `MissionFail` fails and retries, `MissionDrive` plays the first mission and
"Narin Yolcu" with virtual keys and real driving, `MissionRace` watches the rivals, `Shops`, `MissionSave` then `MissionLoad` (two processes), `MissionPlaces` (run it on the real map
after the town or the props change). `MissionLook` and `MissionLookLate` take pictures. All on `/Game/Maps/Greybox` or `/Game/Maps/SantaVela`.
