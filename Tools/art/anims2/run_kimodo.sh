#!/usr/bin/env bash
KIMODO_HOME="${KIMODO_HOME:-kimodo}"
# Runs a script of this folder with Kimodo's Python through the queue: run_kimodo.sh <script.py> [args]
# KIMODO_RAM: free memory in GB to wait for; 17 for the original text encoder (KIMODO_BIG=1), 6 is enough for encode_light.py and gen.py.
# Kimodo is installed on its own (KIMODO_HOME, never written to): every cache, temp and config folder points into our own _raw folder; offline; no Hugging Face token (HF_HOME is ours and has none).
HERE="$(cd "$(dirname "$0")" && pwd -W)"; ROOT="$(cd "$HERE/../../.." && pwd -W)"; K="${KIMODO_HOME}"; C="$ROOT/SourceArt/Animations/kimodo/_raw/cache"; mkdir -p "$C/tmp" "$C/hf"
export HF_HOME="$C/hf" HF_HUB_CACHE="$K/hf_cache/hub" HF_TOKEN_PATH="$C/hf/none" HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 LOCAL_CACHE=true HF_MODULES_CACHE="$C/hf/modules" HF_XET_CACHE="$C/hf/xet"
export TEXT_ENCODER_DEVICE=cpu TEXT_ENCODER_MODE=local HF_DEACTIVATE_ASYNC_LOAD=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_SYMLINKS_WARNING=1 GRADIO_ANALYTICS_ENABLED=False
export PYTHONPYCACHEPREFIX="$C/pyc" PYTHONDONTWRITEBYTECODE=1 TMP="$C/tmp" TEMP="$C/tmp" TORCH_HOME="$C/torch" MPLCONFIGDIR="$C/mpl" NUMBA_CACHE_DIR="$C/numba" XDG_CACHE_HOME="$C/xdg" TRITON_CACHE_DIR="$C/triton" WANDB_MODE=disabled PYTHONUTF8=1 PYTHONUNBUFFERED=1
unset HF_TOKEN HUGGING_FACE_HUB_TOKEN PYTHONPATH PYTHONHOME; export PATH="${KIMODO_HOME}/venv/Scripts:$PATH"
S="$1"; shift; cd "$C" && exec python.exe "$ROOT/Tools/heavy.py" --name kimodo --min-ram "${KIMODO_RAM:-17}" --timeout 900 --wait 10000 -- "$K/venv/Scripts/python.exe" "$HERE/$S" "$@"
