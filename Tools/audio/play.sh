#!/usr/bin/env bash
# Sound tests with a running mixer, without a speaker. usage: Tools/audio/play.sh All|Levels|Assets|Logic|Places|Cost
#   All but Assets: the mixer renders offline, a fixed amount per frame, so recordings are exact (Saved/BouncedWavFiles; look at them with listen.py)
#   Cost: the same, with all mixing on the game thread, so that the frame time shows what the sound costs
cd "$(dirname "$0")/../.."
case "$1" in
  All)    rm -f Saved/BouncedWavFiles/audio_*.wav; exec Tools/ue.sh test Audio /Game/Maps/Greybox -enablesound -DeterministicAudio -Deterministic -FPS=30;;
  Levels) rm -f Saved/BouncedWavFiles/audio_level_*.wav; exec Tools/ue.sh test AudioLevels /Game/Maps/TestMap -enablesound -DeterministicAudio -Deterministic -FPS=30;;
  Assets) exec Tools/ue.sh test AudioAssets;;
  Logic)  exec Tools/ue.sh test AudioLogic /Game/Maps/TestMap -enablesound -DeterministicAudio -Deterministic -FPS=30;;
  Places) rm -f Saved/BouncedWavFiles/audio_*.wav; exec Tools/ue.sh test AudioPlaces /Game/Maps/Greybox -enablesound -DeterministicAudio -Deterministic -FPS=30;;
  Cost)   exec Tools/ue.sh test AudioCost /Game/Maps/Greybox -enablesound -DeterministicAudio -Deterministic -FPS=30 "-ini:Engine:[/Script/WindowsTargetPlatform.WindowsTargetSettings]:AudioNumSourceWorkers=0";;
  *) echo "usage: Tools/audio/play.sh All|Levels|Assets|Logic|Places|Cost"; exit 2;;
esac
