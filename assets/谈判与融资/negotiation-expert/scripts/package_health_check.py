#!/usr/bin/env python3
"""Package health check for negotiation-expert (SkillHub pre-listing)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def main() -> int:
    skill = ROOT / "SKILL.md"
    if not skill.exists():
        fail("Missing SKILL.md")
        return _report(1)

    text = skill.read_text(encoding="utf-8")
    if not text.startswith("---"):
        fail("SKILL.md missing YAML front matter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        fail("SKILL.md front matter not closed")
        return _report(1)
    fm = parts[1]
    body = parts[2]

    if not re.search(r"^name:\s*negotiation-expert\s*$", fm, re.M):
        fail("name must be negotiation-expert")
    if "description:" not in fm:
        fail("missing description")
    if not re.search(r'^version:\s*"?1\.', fm, re.M):
        warn("version not starting with 1.x")

    # Trust markers
    for needle in ("禁止编造", "红线", "法律", "自动外发"):
        if needle not in text:
            fail(f"Trust marker missing in SKILL: {needle}")

    # Reliability markers
    for needle in ("模式路由", "输出契约", "异常处理", "deal_room_audit"):
        if needle not in text:
            fail(f"Reliability marker missing: {needle}")

    required = [
        "package.json",
        "_meta.json",
        "README.md",
        "AGENTS.md",
        "references/deal-protocol.md",
        "references/deal-room-examples.md",
        "references/strategy-playbook.md",
        "references/three-layer-framework-full.md",
        "references/negotiation-theories-full.md",
        "references/heuristics-and-tensions.md",
        "references/three-layer-framework.md",
        "references/timeline-refresh.md",
        "references/negotiation-theories.md",
        "references/safety-and-limits.md",
        "assets/talk-scripts.md",
        "assets/prep-checklist.md",
        "assets/strategy-template.md",
        "assets/quick-prep.md",
        "scripts/deal_room_audit.py",
        "scripts/smoke_test.py",
        "qa/source-map.md",
        "qa/playbook.md",
        "qa/phrasebook.md",
        "qa/prompt-regression.md",
        "qa/prd-implementation-audit.md",
        "qa/reference-skills-inheritance.md",
        "examples/before-after-diff-case.md",
        "listing/listing-copy.md",
        "listing/skillhub-listing-review-pack.md",
        "assets/demo-transcript.txt",
    ]
    for rel in required:
        if not (ROOT / rel).exists():
            fail(f"Missing required file: {rel}")

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "_meta.json").read_text(encoding="utf-8"))
    if pkg.get("name") != "negotiation-expert":
        fail("package.json name mismatch")
    if str(pkg.get("version")) != str(meta.get("version")):
        fail("package/_meta version mismatch")
    m = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', fm, re.M)
    if m and str(pkg.get("version")) != m.group(1).strip():
        fail("SKILL.md version mismatch with package.json")

    junk = list(ROOT.rglob(".DS_Store")) + list(ROOT.rglob("*baiduyun*"))
    if junk:
        fail(f"Junk files present: {[str(p.relative_to(ROOT)) for p in junk]}")

    # smoke audit
    smoke = ROOT / "scripts" / "smoke_test.py"
    r = subprocess.run([sys.executable, str(smoke)], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0 or "smoke_ok" not in r.stdout:
        fail("smoke_test.py failed")
    else:
        print("smoke_ok")

    # progressive loading mentions
    if "references/" not in body or "按需" not in body and "渐进" not in body:
        warn("progressive loading guidance weak")

    return _report(1 if errors else 0)


def _report(code: int) -> int:
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(json.dumps({"errors": len(errors), "warnings": len(warnings)}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
