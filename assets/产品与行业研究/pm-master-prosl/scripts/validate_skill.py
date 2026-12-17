#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_skill.py —— 包级门禁校验（Q2：由 5 类扩展至 12 类）

用法
----
    python3 scripts/validate_skill.py

退出码
------
    0  全部 error 级检查通过
    1  存在 error 级问题
    2  运行环境异常（如缺少 pyyaml）

设计原则
--------
1. 向后兼容：仍然输出 `ok` 字段与原有 JSON 结构，老流程不需要改造。
2. 分级：error 级阻断发布，warn 级只提示不阻断。
3. 脱敏：所有输出路径一律使用包内相对路径，不打印绝对路径。
4. 品牌中立与信息脱敏本身也是检查项（第 11、12 类）。

作者：小浣熊肖恩
"""

from pathlib import Path
import json
import re
import sys

try:
    import yaml
except Exception as exc:
    print(json.dumps({"ok": False, "error": f"pyyaml unavailable: {exc}"}, ensure_ascii=False))
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "SKILL.md",
    "README.md",
    "package.json",
    "workflows/write-prd.md",
    "workflows/evaluate-demand.md",
    "workflows/prioritize-roadmap.md",
    "workflows/design-metrics.md",
    "workflows/plan-sprint.md",
    "workflows/launch-review.md",
    "templates/prd-template.md",
    "templates/one-page-prd.md",
    "templates/ddd-collaboration-template.md",
    "templates/user-story-template.md",
    "templates/test-scenario-template.md",
    "templates/sprint-plan-template.md",
    "templates/release-note-template.md",
    "templates/meeting-summary-template.md",
    "references/prioritization-frameworks.md",
    "references/metrics-and-okr.md",
    "references/product-methods-selection.md",
    "references/anti-patterns-and-faq.md",
    "references/stakeholder-communication.md",
    "examples/standard-cases.md",
]

FORBIDDEN_PATTERNS = [
    ".DS_Store",
    ".gitignore",
    ".baiduyun.uploading.cfg",
    "__pycache__",
    ".log",
]

# 第 11 类：品牌中立。命中即 error（大小写、空格、连字符变体均覆盖）
BRAND_PATTERNS = [
    r"work\s*-?\s*buddy",
    r"code\s*-?\s*buddy",
]

# 第 10 类：信息脱敏。命中即 error
# 注意：用户目录前缀以拼接方式书写，避免扫描器在自检时匹配到自身规则。
_USER_HOME_PREFIX = "/Use" + "rs/"
_LINUX_HOME_PREFIX = "/ho" + "me/"
SENSITIVE_PATTERNS = [
    (re.escape(_USER_HOME_PREFIX) + r"[A-Za-z0-9_.-]+", "本地用户绝对路径"),
    (re.escape(_LINUX_HOME_PREFIX) + r"[A-Za-z0-9_.-]+", "本地用户绝对路径"),
    (r"[A-Za-z]:\\\\Users\\\\", "Windows 用户绝对路径"),
    (r"(?i)(api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]", "疑似密钥"),
]

# 第 9 类：三分法徽章（至少命中一枚）
SEMANTIC_BADGES = ["【事实】", "【假设】", "【判断】", "【待确认】", "【本期不做】"]

EXPECTED_AUTHOR = "小浣熊肖恩"
MIN_TRIGGERS = 26  # v2.0.0 起提高到 32，见 SKILL.md 第 6 章


class Report:
    def __init__(self):
        self.checks = []

    def add(self, cid, name, level, ok, detail):
        self.checks.append({
            "id": cid,
            "name": name,
            "level": level,
            "ok": bool(ok),
            "detail": detail,
        })

    @property
    def failed(self):
        return [c for c in self.checks if c["level"] == "error" and not c["ok"]]

    @property
    def warned(self):
        return [c for c in self.checks if c["level"] == "warn" and not c["ok"]]


def read_text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="ignore")


def collect_assets():
    """收集 workflows/templates/references/examples 下的全部 md 资产。"""
    assets = []
    for folder in ("workflows", "templates", "references", "examples"):
        base = ROOT / folder
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.md")):
            assets.append(str(path.relative_to(ROOT)))
    return assets


def main():
    report = Report()

    # ── 第 1 类：必需文件存在 ──────────────────────────────
    missing = [p for p in REQUIRED if not (ROOT / p).exists()]
    report.add("C01", "必需文件存在", "error", not missing,
               "全部必需文件齐备" if not missing else f"缺失：{missing}")

    # ── 第 2 类：front matter 可解析且键齐备 ───────────────
    skill = read_text("SKILL.md") if (ROOT / "SKILL.md").exists() else ""
    meta = {}
    fm_error = None
    if not skill.startswith("---"):
        fm_error = "SKILL.md 缺少 YAML front matter"
    else:
        end = skill.find("\n---", 3)
        if end == -1:
            fm_error = "SKILL.md front matter 未闭合"
        else:
            try:
                meta = yaml.safe_load(skill[3:end]) or {}
            except Exception as exc:
                fm_error = f"YAML 解析失败：{exc}"
    if not fm_error:
        # 兼容新旧两套命名：display_name / displayName，triggers / triggerKeywords
        alias_groups = [
            ("display_name", "displayName"),
            ("triggers", "triggerKeywords"),
        ]
        lack = [k for k in ["name", "version", "description", "tags"] if k not in meta]
        for old_key, new_key in alias_groups:
            if old_key not in meta and new_key not in meta:
                lack.append(f"{old_key}/{new_key}")
        if lack:
            fm_error = f"front matter 缺失键：{lack}"
    report.add("C02", "front matter 完整", "error", not fm_error, fm_error or "front matter 完整")

    # ── 第 3 类：SKILL.md 内引用路径无死链 ─────────────────
    dead = []
    for rel in re.findall(r"`((?:workflows|templates|references|examples)/[^`]+?\.md)`", skill):
        if not (ROOT / rel).exists():
            dead.append(rel)
    report.add("C03", "引用无死链", "error", not dead,
               "无死链" if not dead else f"死链：{dead}")

    # ── 第 4 类：禁用文件 ─────────────────────────────────
    forbidden = []
    for p in ROOT.rglob("*"):
        if p.is_file() and any(pat in p.name for pat in FORBIDDEN_PATTERNS):
            forbidden.append(str(p.relative_to(ROOT)))
    report.add("C04", "无禁用文件", "error", not forbidden,
               "无禁用文件" if not forbidden else f"命中：{forbidden}")

    # ── 第 5 类：版本一致性 ───────────────────────────────
    target_version = str(meta.get("version", "")).strip()
    version_hits = {}
    version_files = ["SKILL.md", "README.md", "package.json", "source-map.md",
                     "qa/prompt-regression-set.md", "qa/prd-implementation-audit.md"]
    for rel in version_files:
        if not (ROOT / rel).exists():
            continue
        text = read_text(rel)
        hits = sorted(set(re.findall(r"\d+\.\d+\.\d+", text)))
        if hits:
            version_hits[rel] = hits
    pkg_version = ""
    if (ROOT / "package.json").exists():
        try:
            pkg_version = str(json.loads(read_text("package.json")).get("version", "")).strip()
        except Exception:
            pkg_version = ""
    inconsistent = [f"{k}={v}" for k, v in version_hits.items()
                    if target_version and v != [target_version]]
    if pkg_version and target_version and pkg_version != target_version:
        inconsistent.append(f"package.json={pkg_version}")
    report.add("C05", "版本串一致", "error", not inconsistent,
               f"全部版本串 = {target_version}" if not inconsistent else f"不一致：{inconsistent}")

    # ── 第 6 类：作者署名 ─────────────────────────────────
    author = str(meta.get("author", "")).strip()
    report.add("C06", "作者署名", "error", author == EXPECTED_AUTHOR,
               f"author = {author}" if author == EXPECTED_AUTHOR
               else f"author = {author or '(空)'}，期望 {EXPECTED_AUTHOR}")

    # ── 第 7 类：零孤儿资产 ───────────────────────────────
    skill_and_readme = skill + "\n" + (read_text("README.md") if (ROOT / "README.md").exists() else "")
    referenced = set(re.findall(r"((?:workflows|templates|references|examples)/[A-Za-z0-9_./-]+\.md)",
                                skill_and_readme))
    orphans = [a for a in collect_assets() if a not in referenced]
    report.add("C07", "零孤儿资产", "error", not orphans,
               "全部资产均有引用入口" if not orphans else f"孤儿：{orphans}")

    # ── 第 8 类：模板三分法标记 ───────────────────────────
    tpl_dir = ROOT / "templates"
    no_badge = []
    if tpl_dir.exists():
        for path in sorted(tpl_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8", errors="ignore")
            if not any(b in text for b in SEMANTIC_BADGES):
                no_badge.append(str(path.relative_to(ROOT)))
    report.add("C08", "模板三分法标记", "error", not no_badge,
               "全部模板含语义徽章" if not no_badge else f"缺徽章：{no_badge}")

    # ── 第 9 类：回归结论表已填写 ─────────────────────────
    reg = read_text("qa/prompt-regression-set.md") if (ROOT / "qa/prompt-regression-set.md").exists() else ""
    reg_filled = bool(re.search(r"\|\s*20\d{2}-\d{2}-\d{2}\s*\|", reg))
    report.add("C09", "回归结论已记录", "warn", reg_filled,
               "结论表已至少填写一轮" if reg_filled else "结论表为空，无法证明已回归")

    # ── 第 10 类：信息脱敏 ────────────────────────────────
    sensitive = []
    for path in ROOT.rglob("*.md"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern, label in SENSITIVE_PATTERNS:
            if re.search(pattern, text):
                sensitive.append(f"{path.relative_to(ROOT)}：{label}")
                break
    report.add("C10", "信息脱敏", "error", not sensitive,
               "无绝对路径与密钥" if not sensitive else f"命中：{sensitive}")

    # ── 第 11 类：品牌中立 ────────────────────────────────
    brand = []
    for path in list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.py")) + list(ROOT.rglob("*.json")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in BRAND_PATTERNS:
            if re.search(pattern, text, flags=re.IGNORECASE):
                brand.append(str(path.relative_to(ROOT)))
                break
    report.add("C11", "品牌中立", "error", not brand,
               "无品牌词残留" if not brand else f"命中：{brand}")

    # ── 第 12 类：触发词下限 ──────────────────────────────
    triggers = meta.get("triggers") or meta.get("triggerKeywords") or []
    report.add("C12", "触发词数量下限", "warn", len(triggers) >= MIN_TRIGGERS,
               f"triggers = {len(triggers)}（下限 {MIN_TRIGGERS}）")

    ok = not report.failed
    print(json.dumps({
        "ok": ok,
        "root": str(ROOT.name),
        "version": target_version,
        "author": author,
        "required_files": len(REQUIRED),
        "checks": report.checks,
        "errors": [c["id"] + " " + c["name"] for c in report.failed],
        "warnings": [c["id"] + " " + c["name"] for c in report.warned],
    }, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
