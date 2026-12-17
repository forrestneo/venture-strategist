#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人效诊断与增长分解专家 · 计算脚本

回答四个问题：
  1) 现在人效高不高？（人均营收/人均利润/人力成本占比/人力杠杆）
  2) 营收增长里，多少来自"人多干了"，多少来自"每人干得更多"？（拉氏分解）
  3) 规模效应是正还是负？（人数扩张时人均营收的边际变化）
  4) 要达成明年目标，该靠增员还是靠提效？（两条路径所需的人数/人效）

口径：
  人均营收   = 营收 / 平均在岗人数（用期初期末均值）
  人力成本占比 = 人力总成本 / 营收
  人力杠杆   = (营收 − 人力成本) / 人力成本     每投 1 元人力带来多少毛利
  增长分解（拉氏，用基期人数加权）：
      营收增长 = Δ人数 × 基期人均营收 [规模贡献]
               + Δ人均营收 × 报告期人数 [效率贡献]
  规模效应边际 = (R2−R1)/(H2−H1)  即每多一人带来的增量营收，与现人均营收比

纯标准库，无第三方依赖。
用法: python workforce_productivity.py <输入.json>
"""
import json
import sys


def avg(xs):
    return sum(xs) / float(len(xs)) if xs else 0.0


def main():
    if len(sys.argv) < 2:
        print("用法: python workforce_productivity.py <输入.json>", file=sys.stderr)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        cfg = json.load(f)

    cur = cfg["current"]
    r1, h1 = float(cur["revenue"]), float(cur["headcount"])
    labor1 = float(cur["labor_cost"])
    profit1 = float(cur.get("operating_profit", r1 - labor1))
    h1_begin = float(cur.get("headcount_begin", h1))
    h_avg1 = (h1_begin + h1) / 2.0

    rev_pc1 = r1 / h_avg1
    labor_pc1 = labor1 / h_avg1
    labor_ratio1 = labor1 / r1 if r1 else 0.0
    leverage1 = (r1 - labor1) / labor1 if labor1 else 0.0
    profit_pc1 = profit1 / h_avg1

    # 增长分解（与上一期比）
    decomp = None
    if cfg.get("prior"):
        p = cfg["prior"]
        r0, h0 = float(p["revenue"]), float(p["headcount"])
        h0_begin = float(p.get("headcount_begin", h0))
        h_avg0 = (h0_begin + h0) / 2.0
        rev_pc0 = r0 / h_avg0
        d_rev = r1 - r0
        d_h = h_avg1 - h_avg0
        d_pc = rev_pc1 - rev_pc0
        # 拉氏分解：规模用基期人效，效率用报告期人数（交叉项归入效率）
        scale_contrib = d_h * rev_pc0
        eff_contrib = d_pc * h_avg1
        decomp = {
            "revenue_growth": round(d_rev, 2),
            "growth_rate": round(d_rev / r0, 4) if r0 else None,
            "headcount_delta": round(d_h, 2),
            "rev_per_capita_prior": round(rev_pc0, 2),
            "rev_per_capita_current": round(rev_pc1, 2),
            "scale_contribution": round(scale_contrib, 2),
            "efficiency_contribution": round(eff_contrib, 2),
            "scale_share": round(scale_contrib / d_rev, 4) if d_rev else None,
            "efficiency_share": round(eff_contrib / d_rev, 4) if d_rev else None,
            "reconcile": round(scale_contrib + eff_contrib - d_rev, 4),
        }

    # 规模效应（多个观测点，找每多一人的边际营收）
    scale = []
    pts = cfg.get("scale_points", [])
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        dh = float(b["headcount"]) - float(a["headcount"])
        dr = float(b["revenue"]) - float(a["revenue"])
        if dh != 0:
            scale.append({
                "from_h": a["headcount"], "to_h": b["headcount"],
                "marginal_rev_per_head": round(dr / dh, 2),
                "avg_rev_per_head_at_to": round(float(b["revenue"]) / float(b["headcount"]), 2),
                "marginal_vs_avg": round((dr / dh) / (float(b["revenue"]) / float(b["headcount"])), 4),
            })

    # 明年的两条路径
    target = cfg.get("target", {})
    path = None
    if target:
        r_target = float(target["revenue_next"])
        # 路径A：人效维持当前，靠增员
        h_needed = r_target / rev_pc1 if rev_pc1 else 0
        # 路径B：人数不变，靠提效
        pc_needed = r_target / h_avg1 if h_avg1 else 0
        labor_budget_A = h_needed * labor_pc1
        path = {
            "target_revenue": r_target,
            "current_revenue": r1,
            "path_A_grow_headcount": {
                "headcount_needed": round(h_needed, 1),
                "extra_headcount": round(h_needed - h_avg1, 1),
                "labor_budget": round(labor_budget_A, 2),
                "extra_labor_cost": round(labor_budget_A - labor1, 2),
            },
            "path_B_grow_efficiency": {
                "headcount": round(h_avg1, 1),
                "rev_per_capita_needed": round(pc_needed, 2),
                "efficiency_uplift": round(pc_needed / rev_pc1 - 1, 4) if rev_pc1 else None,
            },
        }

    # 行业对标
    bench = cfg.get("benchmark", {})
    bench_rev_pc = float(bench.get("revenue_per_capita", 0)) or None
    bench_labor_ratio = float(bench.get("labor_cost_ratio", 0)) or None

    warnings = []
    if bench_rev_pc and rev_pc1 < bench_rev_pc * 0.8:
        warnings.append("人均营收 %.0f 仅为行业基准 %.0f 的 %.0f%%：人效显著落后，优先查人均产出而非急着增员" % (
            rev_pc1, bench_rev_pc, 100 * rev_pc1 / bench_rev_pc))
    if bench_labor_ratio and labor_ratio1 > bench_labor_ratio * 1.15:
        warnings.append("人力成本占比 %.1f%% 高于行业基准 %.1f%%：人力杠杆偏低，每元人力产出不足" % (
            labor_ratio1 * 100, bench_labor_ratio * 100))
    if decomp and decomp["efficiency_share"] is not None and decomp["efficiency_share"] < 0.2 and decomp["revenue_growth"] > 0:
        warnings.append("营收增长中效率贡献仅 %.1f%%：几乎全靠堆人，这种增长不可持续，规模上去后人效会被稀释" % (
            decomp["efficiency_share"] * 100))
    neg_scale = [s for s in scale if s["marginal_vs_avg"] < 1]
    if neg_scale:
        warnings.append("有 %d 个区间的边际人均营收低于平均：新增的人没有达到现有水平，规模效应为负——先补管理产能再扩张" % len(neg_scale))
    if labor1 and leverage1 < 2:
        warnings.append("人力杠杆仅 %.2f：每投 1 元人力只带来 %.2f 元毛利，低于 2 的健康线" % (leverage1, leverage1))

    verdict = "WARN" if warnings else "PASS"
    out = {
        "meta": {"title": "人效诊断与增长分解", "model": "人均指标 + 拉氏增长分解 + 规模效应边际 + 双路径目标测算"},
        "current": {
            "avg_headcount": round(h_avg1, 2),
            "revenue": r1,
            "revenue_per_capita": round(rev_pc1, 2),
            "labor_cost": labor1,
            "labor_cost_per_capita": round(labor_pc1, 2),
            "labor_cost_ratio": round(labor_ratio1, 4),
            "labor_leverage": round(leverage1, 4),
            "operating_profit": profit1,
            "profit_per_capita": round(profit_pc1, 2),
        },
        "growth_decomposition": decomp,
        "scale_effect": scale,
        "target_paths": path,
        "benchmark": {"revenue_per_capita": bench_rev_pc, "labor_cost_ratio": bench_labor_ratio},
        "decision": {"verdict": verdict, "warning_count": len(warnings)},
        "warnings": warnings,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
