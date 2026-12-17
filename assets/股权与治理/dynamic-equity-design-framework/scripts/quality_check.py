#!/usr/bin/env python3
"""主题包质量检查：dynamic-equity-design-framework

用法:
    python3 quality_check.py <skill目录或SKILL.md路径>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


BLACKLIST_AUTHOR = [
    "经营要素量化贡献法",
    "31.7",
    "24.1",
    "29.2",
]


def skill_root(arg: Path) -> Path:
    if arg.is_file():
        return arg.parent
    return arg


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def check(name: str, passed: bool, detail: str) -> tuple[str, bool, str]:
    return name, passed, detail


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python3 quality_check.py <skill目录或SKILL.md路径>")
        return 1

    root = skill_root(Path(sys.argv[1]).resolve())
    skill = read(root / "SKILL.md")
    models = read(root / "knowledge" / "mental-models.md")
    bounds = read(root / "safety" / "honest-boundaries.md")
    schools = read(root / "knowledge" / "school-comparison.md")
    calc = read(root / "playbooks" / "playbook-calculate-split.md")
    avail = read(root / "references" / "legal" / "availability-table.md")

    results: list[tuple[str, bool, str]] = []

    model_heads = re.findall(r"^## 模型\s+\d+", models, re.M)
    n = len(model_heads)
    results.append(check("心智模型数量", 3 <= n <= 7, f"{n}个（应为3-7）"))
    results.append(check("模型局限性", "局限" in models, "knowledge/mental-models.md 含局限"))
    results.append(
        check(
            "表达DNA",
            "结论先行" in skill and "可以" in skill and "不要" in skill,
            "SKILL.md 含结论先行与三级标签",
        )
    )
    bcount = len(re.findall(r"^\d+\. ", bounds, re.M))
    results.append(check("诚实边界", bcount >= 3, f"{bcount}条（应≥3）"))
    tension = schools.count("张力") + skill.count("张力")
    results.append(check("内在张力", tension >= 2, f"「张力」出现{tension}次"))
    results.append(check("禁止扮演", "扮演何青阳" in skill and "不扮演" in skill or "禁止" in skill and "何青阳" in skill, "SKILL.md 禁止扮演"))
    roleplay = bool(re.search(r"我是何青阳|以何青阳的身份", skill + models))
    results.append(check("无第一人称扮演", not roleplay, "未出现「我是何青阳」"))
    results.append(check("可用性表", "不要" in avail and "第 52" in avail, "availability-table 含 52 条降级"))
    results.append(check("资金单列", "先不考虑出资" in calc or "资金单列" in calc, "妙算 playbook 为套件 I"))
    results.append(check("拒绝四类冒充", "禁止当作作者算法" in calc or "四类一次" in calc, "套件 II 已降级"))

    main_paths = skill + models + calc
    hits = [t for t in BLACKLIST_AUTHOR if t in main_paths and "弃用" not in main_paths[max(0, main_paths.find(t) - 40) : main_paths.find(t) + 80]]
    # 31.7 may appear in 弃用说明 — allow if 弃用 nearby
    bad = []
    for t in BLACKLIST_AUTHOR:
        if t not in main_paths:
            continue
        idx = main_paths.find(t)
        window = main_paths[max(0, idx - 80) : idx + 80]
        if t == "经营要素量化贡献法" and ("未" in window or "禁止" in window or "不要" in window):
            continue
        if any(x in window for x in ("弃用", "禁止", "不当", "不要写成")):
            continue
        bad.append(t)
    results.append(check("黑名单未当作者定法", len(bad) == 0, "命中未降权: " + ",".join(bad) if bad else "主路径已降权"))

    required = [
        root / "playbooks" / "playbook-seven-steps.md",
        root / "safety" / "refuse-and-escalate.md",
        root / "phrasebook" / "phrasebook.md",
        root / "qa" / "source-map.md",
        root / "qa" / "test-prompts.md",
        root / "qa" / "dry-run-log.md",
        root / "examples" / "scenario-pack.md",
        root / "references" / "listing-copy.md",
        root / "package.json",
        root / "AGENTS.md",
    ]
    missing = [str(p.name) for p in required if not p.exists()]
    results.append(check("P0文件存在", len(missing) == 0, "缺失: " + ",".join(missing) if missing else "齐"))

    print(f"质量检查: {root}")
    print("=" * 50)
    passed_n = 0
    for name, passed, detail in results:
        print(f"  {name:<18} {'✅ PASS' if passed else '❌ FAIL'}  {detail}")
        if passed:
            passed_n += 1
    total = len(results)
    print("=" * 50)
    print(f"结果: {passed_n}/{total} 通过")
    if passed_n == total:
        print("全部通过")
        return 0
    print("存在不通过项")
    return 1


if __name__ == "__main__":
    sys.exit(main())
