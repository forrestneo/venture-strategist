#!/usr/bin/env python3
"""本包静态校验入口。深度门禁请用 skill-creator-optimized-pro 的 validate-skill.py。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    qc = root / "scripts" / "quality_check.py"
    r = subprocess.run([sys.executable, str(qc), str(root)])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
