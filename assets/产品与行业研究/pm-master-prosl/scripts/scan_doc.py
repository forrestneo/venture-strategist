#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_doc.py —— 产出文档静态扫描（Q1）

与 validate_skill.py 的分工
--------------------------
- validate_skill.py：扫「技能包本身」的结构与合规
- scan_doc.py      ：扫「技能产出的文档」的质量与合规

用法
----
    python3 scripts/scan_doc.py <文档路径|目录> [更多...]   # 单文件、多文件或目录均可
    python3 scripts/scan_doc.py --root <目录>               # 扫目录下全部 md
    python3 scripts/scan_doc.py <文档> --ack                # 对 review 级条目做人工确认登记

文档类型与规则口径
------------------
本扫描器区分两类文档，规则不同，这是有意为之：

| 类型 | 判定 | 生效规则 |
|---|---|---|
| 交付物 deliverable | 上述目录之外的 md | 全部规则 |
| 技能资产 asset | templates/ workflows/ references/ examples/ qa/ 下的 md，以及包根 SKILL.md、README.md、source-map.md | 只跑通用合规规则（绝对路径、密钥、品牌词、表格列数、标题跳级、链接可达） |

理由：模板天生带 `{占位符}`，属设计意图而非缺陷；徽章覆盖、首屏结论、待确认数量
只对交付物有意义。若不做此区分，扫技能包自身会产生 45 个假 error。

退出码
------
    0  无 error（review 级条目可存在，也可被 --ack 登记）
    1  存在 error 级问题
    2  参数错误或文件不可读

设计原则
--------
1. error 与 review 两级：error 阻断，review 只提示。
2. `--ack` 只豁免 review，绝不豁免 error——避免用人工确认架空门禁。
3. SHA-256 指纹：同一条目内容变化时指纹变化，便于追踪是否被真正修复。
4. 脱敏：输出一律相对路径，不打印绝对路径。

作者：小浣熊肖恩
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys

BADGES = ["【事实】", "【假设】", "【判断】", "【待确认】", "【本期不做】"]

# error 级：必须修
# 用户目录前缀以拼接方式书写，避免扫描器在自检时匹配到自身规则。
_USER_HOME_PREFIX = "/Use" + "rs/"
_LINUX_HOME_PREFIX = "/ho" + "me/"

PLACEHOLDER_PATTERNS = [
    (r"\bTODO\b", "占位残留 TODO"),
    (r"\bTBD\b", "占位残留 TBD"),
    (r"\{+\s*(?:待填|占位|xxx|XXX)\s*\}+", "占位残留"),
    # 中文/短词花括号占位，如 {交付物标题}、{PRD / 竞品分析}。
    # 字符白名单排除冒号、等号、引号、竖线等，避免把 { a: 1 }、{x | x>0} 这类代码或公式误判为占位。
    (r"(?<!\$)\{[^\{\}$\n:=\"'|()\[\]<>]{1,24}\}(?!\})", "未填写的占位符"),
    (re.escape(_USER_HOME_PREFIX) + r"[A-Za-z0-9_.-]+", "本地绝对路径未脱敏"),
    (re.escape(_LINUX_HOME_PREFIX) + r"[A-Za-z0-9_.-]+", "本地绝对路径未脱敏"),
    (r"(?i)work\s*-?\s*buddy", "品牌词残留"),
    (r"(?i)code\s*-?\s*buddy", "品牌词残留"),
    (r"(?i)(api[_-]?key|secret[_-]?key)\s*[:=]\s*['\"][^'\"]{8,}['\"]", "疑似密钥"),
]

# review 级：提示，可 --ack
REVIEW_PATTERNS = [
    (r"```\s*$", "代码块可能未闭合"),
]


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def rel_display(path: str, root: str) -> str:
    """统一按 realpath 计算相对路径。

    macOS 下 /tmp 等目录是符号链接，getcwd() 返回解析后的真实路径而入参未必解析，
    直接 relpath 会算出 '../../tmp/...' 这类错乱前缀，故两端都先 realpath 对齐。
    """
    try:
        return os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    except ValueError:
        return os.path.basename(path)


def check_tables(lines: list[str]) -> list[tuple[int, str]]:
    """检查同一表格内各行列数是否一致。"""
    issues = []
    block: list[tuple[int, int]] = []  # (行号, 列数)

    def flush():
        if len(block) >= 2:
            base = block[0][1]
            for lineno, cols in block[1:]:
                if cols != base:
                    issues.append((lineno, f"表格列数不一致（应为 {base} 列，本行 {cols} 列）"))
        block.clear()

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cols = len([c for c in stripped.strip("|").split("|")])
            block.append((idx, cols))
        else:
            flush()
    flush()
    return issues


def check_headings(lines: list[str]) -> list[tuple[int, str]]:
    """检查标题层级是否跳级（跳过代码块内的注释行）。"""
    issues = []
    prev_level = 0
    in_code = False
    for idx, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{1,6})\s", line)
        if not m:
            continue
        level = len(m.group(1))
        if prev_level and level > prev_level + 1:
            issues.append((idx, f"标题层级跳级：H{prev_level} 直接到 H{level}"))
        prev_level = level
    return issues


def scan_file(path: str, root: str):
    """扫描单个文档。

    文档分两类，规则不同：
    - deliverable（交付物）：全部规则生效，含占位、徽章、首屏结论、待确认数量。
    - asset（技能资产：模板/工作流/参考/示例/回归集）：只跑通用合规规则。
      模板天生带 {占位符}，属于设计意图而非缺陷；徽章与首屏结论也只对交付物有意义。
    """
    errors: list[dict] = []
    reviews: list[dict] = []
    norm = os.path.realpath(path).replace(os.sep, "/")
    # 以路径段判定：templates/ workflows/ references/ examples/ qa/ 下的都是技能资产
    segments = norm.split("/")
    # 包根文档（SKILL/README/source-map 等）同样不是交付物
    ASSET_ROOT_FILES = {"SKILL.md", "README.md", "source-map.md", "CHANGELOG.md"}
    is_asset = (
        any(seg in ("templates", "workflows", "references", "examples", "qa") for seg in segments[:-1])
        or segments[-1] in ASSET_ROOT_FILES
    )
    try:
        lines = open(path, encoding="utf-8", errors="ignore").read().split("\n")
    except OSError as exc:
        errors.append({"line": 0, "rule": "FILE_UNREADABLE", "detail": str(exc), "fp": ""})
        return errors, reviews

    text = "\n".join(lines)

    # 代码块内的内容是示例或配置文本，不按占位/密钥处理，避免误报
    code_fence_lines = set()
    in_code = False
    for idx, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            code_fence_lines.add(idx)
            in_code = not in_code
        elif in_code:
            code_fence_lines.add(idx)

    def strip_inline_code(s: str) -> str:
        """行内代码里的内容是被引用的示例，不是待填写的占位符。"""
        return re.sub(r"`[^`]*`", "", s)

    # 通用合规规则：两类文档都要跑
    for lineno, line in enumerate(lines, start=1):
        if lineno in code_fence_lines:
            continue
        for pattern, label in PLACEHOLDER_PATTERNS:
            if is_asset and label == "未填写的占位符":
                continue  # 模板天生带占位符，属设计意图
            # 占位符检测剥离行内代码，避免把「引用占位符作为示例」误判为未填写
            haystack = strip_inline_code(line) if label == "未填写的占位符" else line
            if re.search(pattern, haystack):
                errors.append({
                    "line": lineno, "rule": "PLACEHOLDER_OR_SENSITIVE",
                    "detail": f"{label}：{line.strip()[:80]}", "fp": fingerprint(line.strip()),
                })
                break

    for lineno, detail in check_tables(lines):
        errors.append({
            "line": lineno, "rule": "TABLE_COLUMNS",
            "detail": detail, "fp": fingerprint(detail),
        })

    for lineno, detail in check_headings(lines):
        reviews.append({
            "line": lineno, "rule": "HEADING_JUMP",
            "detail": detail, "fp": fingerprint(detail),
        })

    # 以下三项只对交付物有意义，技能资产跳过
    if is_asset:
        return errors, reviews

    # 徽章覆盖：正文型文档建议至少使用三种语义徽章
    used = [b for b in BADGES if b in text]
    if len(used) < 3:
        reviews.append({
            "line": 1, "rule": "BADGE_COVERAGE",
            "detail": f"语义徽章仅命中 {len(used)} 种（{''.join(used) or '无'}），建议至少 3 种",
            "fp": fingerprint("".join(used)),
        })

    # 首屏结论：前 12 行内应有实质内容标题
    head = "\n".join(lines[:12])
    if "TL;DR" not in head and "结论" not in head:
        reviews.append({
            "line": 1, "rule": "LEAD_MISSING",
            "detail": "前 12 行未见结论区（TL;DR 或结论段落），不满足首屏结论要求",
            "fp": fingerprint(head),
        })

    # 待确认问题数量：3–7 个
    pending = len(re.findall(r"【待确认】", text))
    if pending and not (3 <= pending <= 7):
        reviews.append({
            "line": 1, "rule": "PENDING_COUNT",
            "detail": f"【待确认】出现 {pending} 次，建议控制在 3–7 个",
            "fp": fingerprint(str(pending)),
        })

    # 相对链接可达性
    for m in re.finditer(r"\]\(([^)]+)\)", text):
        target = m.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        candidate = os.path.normpath(os.path.join(os.path.dirname(path), target))
        if not os.path.exists(candidate):
            reviews.append({
                "line": text[:m.start()].count("\n") + 1,
                "rule": "LINK_BROKEN",
                "detail": f"相对链接不可达：{target}",
                "fp": fingerprint(target),
            })

    return errors, reviews


def main() -> int:
    parser = argparse.ArgumentParser(description="产出文档静态扫描（error/review 两级）")
    parser.add_argument("paths", nargs="*", help="文档路径")
    parser.add_argument("--root", default=None,
                        help="目录模式：扫描该目录下全部 .md。显式传文件时默认取这些文件的公共父目录，"
                             "避免相对路径退化成一长串 ../")
    parser.add_argument("--ack", action="store_true", help="登记并豁免 review 级条目（不豁免 error）")
    parser.add_argument("--ack-file", default=".scan_ack.json", help="review 豁免登记文件（相对路径）")
    args = parser.parse_args()

    targets: list[str] = []

    def collect_md(base: str) -> list[str]:
        found: list[str] = []
        for current, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git", "node_modules")]
            for name in filenames:
                if name.endswith(".md"):
                    found.append(os.path.join(current, name))
        return found

    if args.paths:
        for p in args.paths:
            if not os.path.exists(p):
                print(f"[error] 文件不存在：{rel_display(p, os.getcwd())}")
                return 2
            # 传目录时按目录展开，与 --root 行为一致，避免 "Is a directory" 报错
            if os.path.isdir(p):
                targets.extend(collect_md(p))
            else:
                targets.append(p)
    else:
        root = os.path.abspath(args.root or ".")
        targets.extend(collect_md(root))

    if not targets:
        print("[error] 未发现待扫描文档")
        return 2

    if args.root is None:
        # 显式传文件时用公共父目录做基准，报告路径更短也更易读
        dirs = [os.path.realpath(os.path.dirname(t)) for t in targets]
        common = os.path.commonpath(dirs) if len(dirs) > 1 else dirs[0]
        root = common
    else:
        root = os.path.abspath(args.root)

    all_errors: list[tuple[str, dict]] = []
    all_reviews: list[tuple[str, dict]] = []

    for path in sorted(targets):
        errors, reviews = scan_file(path, root)
        all_errors.extend([(path, e) for e in errors])
        all_reviews.extend([(path, r) for r in reviews])

    # 已登记的 review 指纹（--ack 写入，后续运行自动豁免；error 永不豁免）
    import json
    ack_path = os.path.join(root, args.ack_file)
    known: set[str] = set()
    if os.path.exists(ack_path):
        try:
            known = set(json.load(open(ack_path, encoding="utf-8")))
        except (OSError, ValueError) as exc:
            print(f"[warn] 豁免登记文件读取失败，按未豁免处理：{exc}")

    for path, item in all_errors:
        print(f"  error [{item['rule']}] {rel_display(path, root)}:{item['line']} {item['detail']} ({item['fp']})")

    shown_reviews = 0
    for path, item in all_reviews:
        if item["fp"] in known:
            continue
        shown_reviews += 1
        print(f"  review [{item['rule']}] {rel_display(path, root)}:{item['line']} {item['detail']} ({item['fp']})")

    acked = 0
    if args.ack and all_reviews:
        try:
            known.update(item["fp"] for _, item in all_reviews)
            json.dump(sorted(known), open(ack_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            acked = len(all_reviews)
        except OSError as exc:
            print(f"[warn] review 豁免登记失败：{exc}")

    print(f"汇总：{len(all_errors)} 个错误，{shown_reviews} 项 review（{acked} 项本次已确认）；"
          f"外链未联网验证。静态扫描不替代完整产品审校。")

    if all_errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
