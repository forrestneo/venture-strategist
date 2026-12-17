#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_report.py —— 交付前质量门。

纯标准库，无网络。把「看起来完整的报告」和「可交付的报告」区分开。

检查项:
  G1 章节完整    八章 + 结论反转条件（## 级标题）
  G2 占位残留    待补充 / 待分析 / 自动生成 / XXX / TODO（ERROR）
                 品牌A / 竞品1 这类疑似占位名（WARN，匿名化处理属正常用法）
  G3 禁用词      空话开头、互联网黑话、无源断言（ERROR）
  G4 引用可追    每个 [E##] 必须在台账中真实存在（ERROR）
  G5 数字有源    正文数字须带引用；表格须带引用或表注（WARN）
                 决策摘要 / 证据缺口 / 反转条件 三节豁免（它们复述结论或描述缺失，不产生新数据）
  G6 首屏信息    市场 / 数据截止 / 分析模式；篇幅下限（WARN）

用法:
  python3 scripts/validate_report.py --report report.md --ledger evidence-ledger.csv
  python3 scripts/validate_report.py --report report.md --ledger e.csv --strict

  --strict  把 WARN 也判不通过
  行尾加 `noqa: validate` 可豁免该行

退出码: 0 通过 / 1 有警告 / 2 不通过
"""
import argparse
import csv
import os
import re
import sys

REQUIRED_SECTIONS = [
    ("决策摘要", ["决策摘要"]),
    ("证据缺口表", ["证据缺口"]),
    ("竞品集", ["竞品集", "竞品列表", "竞品清单"]),
    ("价格带", ["价格带"]),
    ("渠道结构", ["渠道"]),
    ("营销与用户", ["营销"]),
    ("SWOT/TOWS", ["SWOT", "TOWS"]),
    ("机会点", ["机会点", "机会"]),
    ("结论反转条件", ["反转"]),
]

ERR_PLACEHOLDER = re.compile(r"待补充|待分析|待定|自动生成|占位|XXX|xxx|TODO|TBD")
WARN_PLACEHOLDER = re.compile(r"品牌\s*[A-FＡ-Ｆ](?![a-zA-Z\u4e00-\u9fa5])|竞品\s*\d")

BANNED = [
    (r"随着.{0,12}的(发展|不断)", "空话开头"),
    (r"众所周知|显而易见|不难看出", "空话开头"),
    (r"赋能|抓手|闭环|组合拳|生态化反|颗粒度", "互联网黑话"),
    (r"行业普遍认为|据测算|业内人士指出", "无源断言"),
]

CITE = re.compile(r"\[E(\d+)\]")
NUM_UNIT = re.compile(r"\d+(?:\.\d+)?\s*(?:万元|亿元|亿|万件|元|%|个百分点)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
SEC2 = re.compile(r"^\s{0,3}##\s+(.*)$")

# 这三节允许出现无引用的数字：它们复述结论或描述缺失项，不产生新数据
EXEMPT_SECTIONS = ("决策摘要", "缺口", "反转")
# 计划类参数不是市场数据
EXEMPT_LINE = ("假设", "公式", "验证实验", "实验：", "预算")


def read_ledger_ids(path):
    ids = set()
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row and row[0].strip():
                m = re.fullmatch(r"E0*(\d+)", row[0].strip())
                if m:
                    ids.add(int(m.group(1)))
    return ids


def main():
    ap = argparse.ArgumentParser(description="报告质量门")
    ap.add_argument("--report", required=True, help="报告 markdown")
    ap.add_argument("--ledger", required=True, help="证据台账 CSV")
    ap.add_argument("--strict", action="store_true", help="WARN 也判不通过")
    args = ap.parse_args()

    for p in (args.report, args.ledger):
        if not os.path.isfile(p):
            print("[错误] 文件不存在：{}".format(p))
            return 2

    try:
        with open(args.report, "r", encoding="utf-8") as f:
            text = f.read()
        ledger = read_ledger_ids(args.ledger)
    except (OSError, UnicodeDecodeError) as e:
        print("[错误] 读取失败：{}".format(e))
        return 2

    errors, warns = [], []
    lines = text.split("\n")

    # G1 章节
    heads = "\n".join(ln for ln in lines if HEADING.match(ln))
    for label, keys in REQUIRED_SECTIONS:
        if not any(k in heads for k in keys):
            errors.append("G1 缺章节：{}（须为 ## 级标题）".format(label))

    # 逐行扫描，同时跟踪当前二级章节
    section = ""
    in_code = False
    in_table = False
    table_buf = []      # 当前表格块的行号与内容
    table_section = ""

    def flush_table():
        """表格块结束时判定：无引用且无表注则告警（豁免章节除外）。"""
        if not table_buf:
            return
        block = "\n".join(t[1] for t in table_buf)
        if any(k in table_section for k in EXEMPT_SECTIONS):
            return
        if CITE.search(block):
            return
        last = table_buf[-1][0]
        tail = "\n".join(lines[last:last + 3])
        if "注：" in tail or "假设" in block:
            return
        warns.append("G5 第 {}-{} 行表格无引用且无表注".format(table_buf[0][0], last))

    for no, ln in enumerate(lines, 1):
        s = ln.strip()

        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        m2 = SEC2.match(ln)
        if m2 and not s.startswith("|"):
            flush_table()
            table_buf = []
            section = m2.group(1).strip()
            continue

        is_table = s.startswith("|")
        if is_table and not in_table:
            in_table = True
            table_section = section
        elif not is_table and in_table:
            in_table = False
            flush_table()
            table_buf = []
        if is_table:
            table_buf.append((no, ln))

        if "noqa: validate" in ln:
            continue

        # G2
        mp = ERR_PLACEHOLDER.search(ln)
        if mp:
            errors.append("G2 第 {} 行占位残留：{}".format(no, mp.group(0)))
        else:
            mw = WARN_PLACEHOLDER.search(ln)
            if mw:
                warns.append("G2 第 {} 行疑似占位名：{}（匿名化处理正常，可加 noqa 消除）"
                             .format(no, mw.group(0)))

        # G3
        for pat, tag in BANNED:
            if re.search(pat, ln):
                errors.append("G3 第 {} 行禁用词（{}）：{}".format(no, tag, s[:40]))
                break

        # G5 正文
        if not is_table and s and not HEADING.match(ln) and not s.startswith(">"):
            if not any(k in section for k in EXEMPT_SECTIONS) \
                    and not any(k in s for k in EXEMPT_LINE):
                if NUM_UNIT.search(s) and not CITE.search(s):
                    warns.append("G5 第 {} 行数字无引用：{}".format(no, s[:44]))

    flush_table()

    # G4 引用存在性
    seen = set()
    for no, ln in enumerate(lines, 1):
        for m in CITE.finditer(ln):
            n = int(m.group(1))
            seen.add(n)
            if n not in ledger:
                errors.append("G4 第 {} 行悬空引用 [E{:02d}]：台账中不存在".format(no, n))
    if not ledger:
        warns.append("G4 台账无有效证据行（id 列应为 E01、E02…）")
    elif not seen:
        warns.append("G4 正文未出现任何 [E##] 引用")

    # G6
    head12 = "\n".join(lines[:12])
    for key in ("数据截止", "分析模式"):
        if key not in head12:
            warns.append("G6 首屏缺「{}」".format(key))
    if len(text) < 800:
        warns.append("G6 报告仅 {} 字，疑似未完成".format(len(text)))

    # 输出
    print("质量门 · {}".format(os.path.basename(args.report)))
    print("=" * 62)
    for e in errors[:30]:
        print("  ✗ {}".format(e))
    if len(errors) > 30:
        print("  ✗ …另有 {} 条错误".format(len(errors) - 30))
    for w in warns[:20]:
        print("  ! {}".format(w))
    if len(warns) > 20:
        print("  ! …另有 {} 条警告".format(len(warns) - 20))
    if not errors and not warns:
        print("  ✓ 全部通过")
    print("=" * 62)
    print("错误 {} 条 / 警告 {} 条 / 引用 {} 个（台账 {} 行）".format(
        len(errors), len(warns), len(seen), len(ledger)))

    if errors:
        print("结论：不通过 —— 修完 ERROR 后重跑")
        return 2
    if warns and args.strict:
        print("结论：不通过（--strict 把警告视为错误）")
        return 2
    if warns:
        print("结论：有条件通过 —— 建议逐条处理警告后交付")
        return 1
    print("结论：通过")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
