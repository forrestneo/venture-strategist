#!/usr/bin/env python3
"""Smoke: run demo transcript audit; exit 0 on success."""
from pathlib import Path
import subprocess, sys
root = Path(__file__).resolve().parents[1]
demo = root / "assets" / "demo-transcript.txt"
script = root / "scripts" / "deal_room_audit.py"
r = subprocess.run([sys.executable, str(script), "--input", str(demo), "--format", "markdown"], capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0 or "让步泄漏" not in r.stdout:
    sys.exit(r.returncode or 1)
print("smoke_ok")
