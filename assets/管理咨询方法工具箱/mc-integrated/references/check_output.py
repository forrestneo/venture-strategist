#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mc-integrated 交付闸门 check_output：扫描最终交付文本是否遵守反幻觉纪律。

对应 SKILL.md 铁律：
  #9  判定依据标签（每条结论须带 ✓/△/⚠）
  #10 事实 vs 研判分离（严禁把推导出的伪装成观测到的）
  #3  不伪精确（数字须有来源/年份，不编造）

扫描维度:
  [FAIL · 不得交付 · exit=1]
    1. 残留占位符: 待补 / TODO / TBD / ??? / 待填 / 〔待补〕/ 【待补】/ 占位符 / 未填
    2. 全文无任何判定依据标签 (✓△⚠ 一次都没出现) → 违反铁律#9
    3. ⚠当✓伪装: 标 ✓(证据充分) 的块内含假设/概率/估计表述 → 应降级为 ⚠
  [WARN · 可交付须人工复核 · exit=0]
    4. 事实层(观测到的)混入绝对化研判词: 必然/必定/一定/肯定/注定/势必/必将/毫无疑问
    5. 研判层(推导出的)未带 ⚠ 或 △ 标签
    6. [--check-precision] 数字+单位缺数据年份 → 伪精确风险

用法:
  python3 check_output.py <交付.md|.txt> [--check-precision] [--report-year 2026]
  cat 交付.md | python3 check_output.py - [--check-precision]
退出码: 0=通过(含WARN) · 1=有FAIL(不得交付) · 2=用法/文件错误
"""
import sys, re, argparse

PLACEHOLDERS = [
    r"待补", r"待填", r"未填", r"占位符", r"占位", r"\bTODO\b", r"\bTBD\b",
    r"\?{2,}", r"〔待补〕", r"【待补】", r"\[待补\]", r"此处插入", r"插入表格", r"插入图表",
]
ABSOLUTE = [r"必然", r"必定", r"一定", r"肯定", r"毫无疑问", r"注定", r"势必", r"必将", r"铁定", r"无疑"]
HYPO = [r"假设", r"若", r"如果", r"估计", r"推测", r"可能", r"大概", r"预计", r"倘若", r"假使", r"也许", r"或许", r"左右"]
UNIT = r"(万亿|亿元|亿美元|万元|亿美金|万辆|万台|万吨|％|%|个百分点|美元|元)"
ASSERT = r"(规模|增速|达到?|约|占|份额|市场|营收|产能|出货|GMV|增长|同比|环比|复合|CAGR|TAM|SAM|SOM|产值|销售额)"
YEAR = r"(?:19|20)\d{2}"

# Windows GBK 兼容
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass


def main():
    ap = argparse.ArgumentParser(description="mc-integrated 交付闸门：反幻觉纪律校验")
    ap.add_argument("file", help="交付文本路径，或 '-' 从 stdin 读取")
    ap.add_argument("--check-precision", action="store_true", help="启用数字+单位缺年份的伪精确检查(WARN)")
    ap.add_argument("--report-year", type=int, default=2026)
    a = ap.parse_args()

    if a.file == "-":
        text = sys.stdin.read()
    else:
        try:
            text = open(a.file, encoding="utf-8", errors="replace").read()
        except OSError as e:
            print(f"❌ 无法读取文件: {e}"); sys.exit(2)
    lines = text.splitlines()
    fails, warns = [], []

    # 1) 占位符 → FAIL
    for i, ln in enumerate(lines, 1):
        for p in PLACEHOLDERS:
            if re.search(p, ln):
                fails.append(f"L{i} 残留占位符「{ln.strip()[:50]}」"); break

    # 块级标签追踪
    current_label = None
    in_fact = False
    in_judge = False
    has_any_label = False

    for i, line in enumerate(lines, 1):
        s = line.strip()
        # 事实/研判层切换
        if "观测到的（事实层）" in s or "观测到的(事实层)" in s:
            in_fact, in_judge = True, False
        elif "推导出的（研判层）" in s or "推导出的(研判层)" in s:
            in_fact, in_judge = False, True
        # 标签检测（行内出现符号或文字）
        if "✓" in s or "证据充分" in s:
            current_label, has_any_label = "✓", True
        elif "⚠" in s or "假设推演" in s:
            current_label, has_any_label = "⚠", True
        elif "△" in s or "需补数据" in s:
            current_label, has_any_label = "△", True

        # 3) ⚠当✓伪装: ✓块内含假设性表述 → FAIL
        if current_label == "✓":
            for p in HYPO:
                if re.search(p, s):
                    fails.append(f"L{i} ⚠当✓伪装: 标『证据充分』却含假设/概率表述「{s[:40]}」"); break

        # 4) 事实层混入绝对化研判词 → WARN
        if in_fact:
            for p in ABSOLUTE:
                if re.search(p, s):
                    warns.append(f"L{i} 事实层疑含绝对化研判词「{s[:40]}」→ 研判不应伪装成事实(铁律#10)"); break

        # 6) 伪精确 → WARN
        if a.check_precision and re.search(UNIT, s) and re.search(ASSERT, s):
            yrs = re.findall(YEAR, s)
            if not yrs:
                warns.append(f"L{i} 数字疑缺数据年份「{s[:40]}」→ 伪精确风险(铁律#3)")

    # 2) 全文无标签 → FAIL
    if not has_any_label:
        fails.append("全文未出现任何判定依据标签(✓/△/⚠) → 违反铁律#9：每条结论须带标签")

    # 5) 研判层未带标签 → WARN（局部窗口检测）
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if "推导出的（研判层）" in s or "推导出的(研判层)" in s:
            window = "\n".join(lines[i-1:i+4])
            if not re.search(r"[⚠△]", window) and "假设推演" not in window and "需补数据" not in window:
                warns.append(f"L{i} 研判层(推导出的)未带 ⚠/△ 标签 → 研判结论须标注可信度(铁律#9/#10)")

    print(f"=== 交付闸门 check_output · 反幻觉纪律校验 · 报告年 {a.report_year}"
          f"{' · 伪精确ON' if a.check_precision else ''} ===")
    print(f"FAIL {len(fails)} · WARN {len(warns)}")
    for f in fails: print("  [FAIL]", f)
    for w in warns: print("  [WARN]", w)
    if fails:
        print("\n结论: 🔴 不得交付 —— 先清掉全部 FAIL（填占位符 / 补判定依据标签 / 把含假设的✓块降级为⚠）。"); sys.exit(1)
    if warns:
        print("\n结论: 🟡 可交付但须人工复核 WARN（事实层绝对词 / 研判层缺标签 / 数字缺年份）。"); sys.exit(0)
    print("\n结论: 🟢 通过。"); sys.exit(0)


if __name__ == "__main__":
    main()
