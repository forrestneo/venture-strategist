#!/usr/bin/env python3
"""generate_lean_canvas.py — 精益画布脚手架生成器 (running-lean 技能)

生成一份空白（或预填）精益画布 Markdown 文件，含九栏表 + 风险假设栏 + 合规护栏栏。

用法:
  python3 generate_lean_canvas.py --name "业务名" [--out 路径.md] [--author 作者]
  python3 generate_lean_canvas.py --name "业务名" --json 答案.json [--out 路径.md]

答案 JSON 可选字段 (键名如下, 缺省留空白占位):
  problem, existing_alternatives, customer_segments, uvp, unfair_advantage,
  solution, channels, cost_structure, key_metrics, revenue_streams,
  risk_hypotheses: [字符串...],
  compliance: [{module, action, risk(low|mid|high), note}]
"""
import argparse
import json
import datetime

BLOCKS = [
    ("问题 Problem", "problem", "客户最痛的 1–3 个问题"),
    ("客户群体 Customer Segments", "customer_segments", "谁有这问题；先锁定早期采用者"),
    ("独特价值主张 UVP", "uvp", "一句话说清为何是你、为何现在（最核心最难）"),
    ("门槛优势 Unfair Advantage", "unfair_advantage", "别人抄不走、砸钱也买不到的护城河"),
    ("解决方案 Solution", "solution", "针对每个问题的最简方案（先别细化）"),
    ("渠道 Channels", "channels", "如何触达并留住客户"),
    ("成本结构 Cost Structure", "cost_structure", "6–9 个月生存所需最低成本"),
    ("关键指标 Key Metrics", "key_metrics", "衡量进展的可行动指标"),
    ("收入来源 Revenue Streams", "revenue_streams", "谁付费、付多少、为何愿意付"),
]

RISK_MAP = {"low": "🟢 低", "mid": "🟡 中", "high": "🔴 高"}


def esc(v):
    return (v or "").replace("|", "\\|").replace("\n", " ")


def main():
    ap = argparse.ArgumentParser(description="生成空白精益画布 Markdown")
    ap.add_argument("--name", required=True, help="业务/点子名称")
    ap.add_argument("--out", default=None, help="输出文件路径（默认 <name>.md）")
    ap.add_argument("--author", default="running-lean 技能脚手架", help="作者/生成方")
    ap.add_argument("--json", default=None, help="可选：填入答案的 JSON 文件")
    args = ap.parse_args()

    data = {}
    if args.json:
        with open(args.json, encoding="utf-8") as f:
            data = json.load(f)

    def get(key, default="（待填）"):
        v = data.get(key)
        return v if v not in (None, "") else default

    out = args.out or (args.name + ".md")
    now = datetime.date.today().isoformat()

    lines = []
    lines.append(f"# 精益画布 · {args.name}\n")
    lines.append("> 基于《精益创业实战》(Ash Maurya, Running Lean) 精益画布方法论生成。")
    lines.append(f"> 生成时间：{now} | 生成方式：{args.author}\n")
    lines.append("## 一、九栏画布\n")
    lines.append("| # | 模块 | 内容 |")
    lines.append("|---|------|------|")

    problem_cell = esc(get("problem")) + "  \n｜ 现有替代：" + esc(get("existing_alternatives"))
    lines.append(f"| 1 | **问题 Problem** | {problem_cell} |")

    for i, (label, key, _) in enumerate(BLOCKS[1:], start=2):
        lines.append(f"| {i} | **{label}** | {esc(get(key))} |")

    lines.append("\n## 二、风险最高的假设（按 running-lean 优先级排序）\n")
    risks = data.get("risk_hypotheses") or []
    if risks:
        for r in risks:
            lines.append(f"1. {esc(r)}")
    else:
        lines.append("1. （请按「若证伪则业务崩塌」的程度排序，标出最冒险的一个）")

    lines.append("\n## 三、合规护栏（监管敏感业务必填：金融/投资/跨境/付费内容分发）\n")
    comp = data.get("compliance") or []
    if comp:
        lines.append("| 画布模块 | 动作 | 风险档 | 说明 |")
        lines.append("|---------|------|--------|------|")
        for c in comp:
            risk = RISK_MAP.get(str(c.get("risk", "")).lower(), "🟡 中")
            lines.append(
                f"| {esc(c.get('module', ''))} | {esc(c.get('action', ''))} | {risk} | {esc(c.get('note', ''))} |"
            )
    else:
        lines.append("（若业务涉及金融/投资/跨境/付费分发，请逐栏标注：动作 / 风险档(🟢低🟡中🔴高) / 依据）")
        lines.append(
            "\n**三条底线**：① 不输出具体证券买卖建议；② 以合规渠道变现，避开具体荐股与未授权分发；③ 衍生内容用正版复核、坦诚标注非官方。"
        )

    content = "\n".join(lines) + "\n"
    with open(out, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ 已生成精益画布：{out}（{len(content)} 字节）")


if __name__ == "__main__":
    main()
