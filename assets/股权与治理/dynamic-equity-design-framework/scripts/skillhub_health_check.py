#!/usr/bin/env python3
"""SkillHub 上架健康检查：dynamic-equity-design-framework"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

EXPECTED_NAME = "dynamic-equity-design-framework"
EXPECTED_DISPLAY = "创业公司动态股权设计框架"

REQUIRED = [
    "SKILL.md",
    "README.md",
    "AGENTS.md",
    "package.json",
    "examples/scenario-pack.md",
    "examples/before-after-diff-case.md",
    "examples/evaluation-run-log-sample.md",
    "examples/worked-scheme-s1.md",
    "examples/worked-scheme-incomplete.md",
    "examples/worked-scheme-art52.md",
    "references/listing-copy.md",
    "references/skillhub-listing-review-pack.md",
    "qa/dry-run-log.md",
    "qa/trace-evaluation-report.md",
    "scripts/quality_check.py",
]


def walk(root: Path) -> list[Path]:
    out = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        parts = set(p.relative_to(root).parts)
        if parts & {"output", "dist", "__MACOSX", ".git", "__pycache__"}:
            continue
        out.append(p)
    return out


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    errors: list[str] = []
    warnings: list[str] = []

    skill = root / "SKILL.md"
    if not skill.exists():
        errors.append("Missing SKILL.md")
        print_report(errors, warnings)
        return 1

    text = skill.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append("SKILL.md missing YAML front matter")
    end = text.find("\n---", 4)
    fm = text[4:end] if end > 0 else ""
    if f"name: {EXPECTED_NAME}" not in fm:
        errors.append("SKILL.md name mismatch")
    if f"display_name: {EXPECTED_DISPLAY}" not in fm:
        errors.append("SKILL.md display_name mismatch")
    if "description:" not in fm:
        errors.append("SKILL.md missing description")
    if not re.search(r'^version:\s*["\']?\d+\.\d+\.\d+', fm, re.M):
        errors.append("SKILL.md missing version")

    pkg_path = root / "package.json"
    pkg_ver = None
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        if pkg.get("name") != EXPECTED_NAME:
            errors.append("package.json name mismatch")
        if pkg.get("displayName") != EXPECTED_DISPLAY:
            errors.append("package.json displayName mismatch")
        pkg_ver = str(pkg.get("version", "")).strip()
        if not pkg_ver:
            errors.append("package.json missing version")
        m = re.search(r'version:\s*["\']?([0-9.]+)', fm)
        if m and pkg_ver and m.group(1) != pkg_ver:
            errors.append(f"version drift SKILL={m.group(1)} package={pkg_ver}")
    else:
        errors.append("Missing package.json")

    for rel in REQUIRED:
        if not (root / rel).exists():
            errors.append("Missing required file: " + rel)

    scenario = (root / "examples" / "scenario-pack.md").read_text(encoding="utf-8") if (root / "examples" / "scenario-pack.md").exists() else ""
    for needle in ("标准输入", "边界输入", "不完整输入", "多行业", "高风险"):
        if needle not in scenario:
            errors.append("scenario-pack missing: " + needle)

    for p in walk(root):
        name = p.name
        rel = str(p.relative_to(root))
        if name == ".DS_Store" or name.endswith(".baiduyun.uploading.cfg"):
            errors.append("Temporary file: " + rel)
        if name.endswith(".zip"):
            errors.append("Nested zip should not ship inside skill root: " + rel)

    print_report(errors, warnings)
    if errors:
        print("FAIL")
        return 1
    print("PASS skillhub health check: " + EXPECTED_NAME)
    return 0


def print_report(errors: list[str], warnings: list[str]) -> None:
    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print("- " + w)
    if errors:
        for e in errors:
            print("- " + e)


if __name__ == "__main__":
    sys.exit(main())
