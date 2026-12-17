#!/usr/bin/env python3
"""门店经营指标计算与健康度诊断。

所有指标由本脚本确定性计算，输出 Markdown 表格与诊断建议。
用法示例：
  python business_metrics.py --revenue 180000 --cost 90000 --traffic 3000 \
      --orders 750 --area 80 --staff 6 --start-inventory 40000 \
      --end-inventory 45000 --purchases 50000 --days 30 --type retail
"""

import argparse

BENCHMARKS = {
    "retail":   {"margin": (0.20, 0.40), "conversion": (0.15, 0.30), "turnover_days": (15, 45), "label": "零售"},
    "catering": {"margin": (0.50, 0.65), "conversion": (0.25, 0.45), "turnover_days": (3, 10),  "label": "餐饮"},
    "service":  {"margin": (0.40, 0.60), "conversion": (0.10, 0.25), "turnover_days": (30, 90), "label": "服务业"},
}


def fmt_pct(x):
    return "-" if x is None else f"{x * 100:.1f}%"


def fmt_num(x, digits=1):
    return "-" if x is None else f"{x:,.{digits}f}"


def band_status(value, low, high, higher_is_better=True):
    """返回相对参考区间的状态标注：低于下限为偏低，高于上限为偏高。"""
    if value is None:
        return "无数据"
    if value < low:
        return "偏低"
    if value > high:
        return "偏高"
    return "正常"


def main():
    parser = argparse.ArgumentParser(description="门店经营指标计算与健康度诊断")
    parser.add_argument("--revenue", type=float, required=True, help="统计期营业额（元）")
    parser.add_argument("--cost", type=float, default=None, help="销售成本（元）；与 --margin 二选一")
    parser.add_argument("--margin", type=float, default=None, help="综合毛利率，如 0.35；与 --cost 二选一")
    parser.add_argument("--traffic", type=float, default=None, help="进店客流人数")
    parser.add_argument("--orders", type=float, default=None, help="交易笔数")
    parser.add_argument("--area", type=float, default=None, help="营业面积（平方米）")
    parser.add_argument("--staff", type=float, default=None, help="平均员工人数")
    parser.add_argument("--start-inventory", type=float, default=None, help="期初库存（成本价，元）")
    parser.add_argument("--end-inventory", type=float, default=None, help="期末库存（成本价，元）")
    parser.add_argument("--purchases", type=float, default=None, help="期间进货额（元）")
    parser.add_argument("--fixed-cost", type=float, default=None, help="期间固定成本（元），用于盈亏平衡测算")
    parser.add_argument("--days", type=float, default=30, help="统计天数，默认 30")
    parser.add_argument("--type", choices=list(BENCHMARKS), default="retail", help="业态，默认 retail")
    args = parser.parse_args()

    if args.cost is None and args.margin is None:
        parser.error("必须提供 --cost 或 --margin 之一")

    days = args.days if args.days > 0 else 30
    revenue = args.revenue
    cost = args.cost if args.cost is not None else revenue * (1 - args.margin)
    gross_profit = revenue - cost
    margin = gross_profit / revenue if revenue > 0 else None

    avg_ticket = revenue / args.orders if args.orders else None
    conversion = args.orders / args.traffic if args.traffic and args.orders else None
    rev_per_sqm = revenue / args.area / days if args.area else None
    rev_per_staff = revenue / args.staff / days if args.staff else None

    avg_inventory = None
    turnover_days = None
    if args.start_inventory is not None and args.end_inventory is not None:
        avg_inventory = (args.start_inventory + args.end_inventory) / 2
        if cost > 0:
            turnover_days = avg_inventory / (cost / days)

    sell_through = cost / args.purchases if args.purchases and args.purchases > 0 else None
    breakeven = args.fixed_cost / margin if args.fixed_cost is not None and margin and margin > 0 else None

    bench = BENCHMARKS[args.type]
    m_status = band_status(margin, *bench["margin"])
    c_status = band_status(conversion, *bench["conversion"])
    t_status = band_status(turnover_days, *bench["turnover_days"], higher_is_better=False)

    lines = []
    lines.append(f"## 经营指标诊断（{bench['label']}业态 · {days:g} 天）\n")
    lines.append("| 指标 | 数值 | 参考区间 | 状态 |")
    lines.append("|---|---|---|---|")
    lines.append(f"| 营业额 | {fmt_num(revenue, 0)} 元 | — | — |")
    lines.append(f"| 销售成本 | {fmt_num(cost, 0)} 元 | — | — |")
    lines.append(f"| 毛利额 | {fmt_num(gross_profit, 0)} 元 | — | — |")
    lines.append(f"| 毛利率 | {fmt_pct(margin)} | {fmt_pct(bench['margin'][0])} - {fmt_pct(bench['margin'][1])} | {m_status} |")
    lines.append(f"| 客单价 | {fmt_num(avg_ticket, 2)} 元 | — | — |")
    if conversion is not None:
        lines.append(f"| 进店转化率 | {fmt_pct(conversion)} | {fmt_pct(bench['conversion'][0])} - {fmt_pct(bench['conversion'][1])} | {c_status} |")
    if rev_per_sqm is not None:
        lines.append(f"| 坪效 | {fmt_num(rev_per_sqm, 1)} 元/㎡/天 | 跨店对比参考 | — |")
    if rev_per_staff is not None:
        lines.append(f"| 人效 | {fmt_num(rev_per_staff, 1)} 元/人/天 | 跨店对比参考 | — |")
    if avg_inventory is not None:
        lines.append(f"| 平均库存 | {fmt_num(avg_inventory, 0)} 元 | — | — |")
    if turnover_days is not None:
        lines.append(f"| 库存周转天数 | {fmt_num(turnover_days, 1)} 天 | {bench['turnover_days'][0]} - {bench['turnover_days'][1]} 天 | {t_status} |")
    if sell_through is not None:
        lines.append(f"| 售罄率（近似） | {fmt_pct(sell_through)} | 60% 以上较健康 | {'偏低' if sell_through < 0.6 else '正常'} |")
    if breakeven is not None:
        lines.append(f"| 盈亏平衡营业额 | {fmt_num(breakeven, 0)} 元/期 | 当前营业额 {fmt_pct(revenue / breakeven)} 达成 | — |")

    lines.append("\n## 诊断建议（最多 3 条，按优先级）\n")
    findings = []

    if margin is not None and m_status in ("偏低", "偏高"):
        if m_status == "偏低":
            findings.append("- **毛利率偏低**：先核查促销折扣是否击穿毛利底线，再核对进价与损耗，最后看低毛利商品占比。动作：收紧满减力度、调整主推商品结构、与供应商重谈进价。")
        else:
            findings.append("- **毛利率高于参考区间**：确认成本口径是否漏计（如人工、损耗未计入销售成本），避免高估盈利。")

    if c_status == "偏低":
        findings.append("- **进店转化率偏低**：按「客流质量 → 陈列与黄金位 → 话术与体验」顺序排查。动作：门口设置低门槛引流钩子、调整动线、做一次店员话术演练。")
    elif c_status == "偏高":
        findings.append("- **进店转化率偏高**：核查客流统计口径是否偏小；若数据无误，说明承接力强，可加大引流投入。")

    if t_status == "偏高":
        findings.append("- **库存周转偏慢**：查滞销 SKU 金额与库龄，判断是否首批进货过量。动作：暂停该品类补货、组合促销清库、谈退换货。")
    elif t_status == "偏低":
        findings.append("- **库存周转过快/库存偏低**：存在断货风险或库存记录不准。动作：复核盘点、为热销品设置补货预警点。")

    if sell_through is not None and sell_through < 0.6:
        findings.append("- **售罄率偏低**：进货结构与销售不匹配，压资金且易临期。动作：按销售 Top 与滞销 Top 调整下一轮进货结构。")

    if breakeven is not None and revenue < breakeven:
        findings.append(f"- **未达盈亏平衡**：当前营业额为平衡点的 {fmt_pct(revenue / breakeven)}，缺口 {fmt_num(breakeven - revenue, 0)} 元。动作：优先提升毛利额而非单纯冲营业额，同时复核固定成本结构。")

    if not findings:
        findings.append("- 各项指标均在参考区间内。维持当前节奏，重点跟踪连续 4 周趋势，并关注客单价与复购率变化。")

    for item in findings[:3]:
        lines.append(item)

    lines.append("\n> 参考区间为通用经验值，需按具体业态、商圈与经营阶段校准；新店爬坡期指标偏低属正常。")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
