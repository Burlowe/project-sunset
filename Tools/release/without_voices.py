"""Runs a command while Content/Data/voices.json holds only the lines spoken by a person (Benny), then puts the whole table back.  python without_voices.py <voices.json> -- command args..."""
import json, os, subprocess, sys
f = sys.argv[1]; full = open(f, "rb").read(); d = json.loads(full); n = len(d["lines"]); d["lines"] = {k: v for k, v in d["lines"].items() if k.startswith("Benny|")}; d["_comment"] = "Benny: spoken by a person."
if not d["lines"] or len(d["lines"]) == n: sys.exit(f"{f} is already without computer voices, or without Benny: restore it from Git first")
try: open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n"); print(f"voices: {len(d['lines'])} of {n} lines stay", flush=True); rc = subprocess.call(sys.argv[3:])
finally: open(f, "wb").write(full)
sys.exit(rc)
