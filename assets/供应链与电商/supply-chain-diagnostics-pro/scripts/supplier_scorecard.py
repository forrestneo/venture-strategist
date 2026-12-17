#!/usr/bin/env python3
"""
供应商 QCDS 加权评分与分级工具

纯标准库实现。默认权重：质量 30% / 成本 30% / 交付 25% / 服务 15%，可通过参数调整。
脚本只做计算，解读与决策由专家负责。

用法示例：
    python supplier_scorecard.py --input suppliers.csv
    python supplier_scorecard.py --input suppliers.csv --weights 0.3,0.3,0.25,0.15
    python supplier_scorecard.py --input suppliers.csv --export result.csv

CSV 列要求：
    supplier          供应商名称（必填）
    quality           质量分 0-100（必填）
    cost              成本分 0-100（必填）
    delivery          交付分 0-100（必填）
    service           服务分 0-100（必填）
    amount            年采购额（可选，用于集中度分析）
    exclusive         是否独家供应关键物料 yes/no（可选，用于风险标记）

输出：评分明细 + 分级结果 + 集中度与风险提示。
"""

import argparse
import csv
import sys
from collections import OrderedDict

DEFAULT_WEIGHTS = (0.30, 0.30, 0.25, 0.15)  # Q, C, D, S
DIMS = ("quality", "cost", "delivery", "service")
DIM_LABELS = {"quality": "质量 Q", "cost": "成本 C", "delivery": "交付 D", "service": "服务 S"}

GRADES = [
    (85, "A", "战略供应商", "长期协议、联合创新、优先配额 60%-80%"),
    (70, "B", "核心供应商", "稳定合作、年度议价、季度复盘"),
    (55, "C", "观察供应商", "限制新增配额、限期 3 个月整改、月度过审"),
    (0, "D", "淘汰候选", "不新增业务、启动备选开发与 6 个月切换计划"),
]


def grade_of(score):
    for threshold, letter, name, action in GRADES:
        if score >= threshold:
            return letter, name, action
    return "D", "淘汰候选", "启动切换"


def score_row(row, weights):
    total = 0.0
    parts = OrderedDict()
    for dim, w in zip(DIMS, weights):
        v = float(row[dim])
        if not 0 <= v <= 100:
            raise ValueError(f"{row['supplier']} 的 {dim} 分数 {v} 超出 0-100 范围")
        parts[dim] = v
        total += v * w
    return round(total, 1), parts


def concentration(rows):
    """按年采购额计算集中度。"""
    amounts = []
    for r in rows:
        try:
            amounts.append((r["supplier"], float(r.get("amount") or 0)))
        except ValueError:
            continue
    total = sum(a for _, a in amounts)
    if total <= 0:
        return None
    amounts.sort(key=lambda x: -x[1])
    top1 = amounts[0][1] / total * 100
    top5 = sum(a for _, a in amounts[:5]) / total * 100
    return {"total": total, "top1": top1, "top5": top5, "top1_name": amounts[0][0], "n": len(amounts)}


def main():
    p = argparse.ArgumentParser(description="供应商 QCDS 加权评分与分级")
    p.add_argument("--input", required=True, help="供应商数据 CSV 路径")
    p.add_argument("--weights", default="0.30,0.30,0.25,0.15",
                   help="Q,C,D,S 权重，逗号分隔，需和为 1（默认 0.30,0.30,0.25,0.15）")
    p.add_argument("--export", help="导出结果 CSV 路径（可选）")
    args = p.parse_args()

    try:
        weights = tuple(float(x) for x in args.weights.split(","))
    except ValueError:
        print("❌ --weights 格式错误，应形如 0.3,0.3,0.25,0.15", file=sys.stderr)
        sys.exit(1)
    if len(weights) != 4 or abs(sum(weights) - 1.0) > 0.001:
        print(f"❌ 权重必须为 4 项且和为 1，当前和为 {sum(weights)}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(args.input, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        print(f"❌ 文件不存在：{args.input}", file=sys.stderr)
        sys.exit(1)

    if not rows:
        print("❌ CSV 无数据", file=sys.stderr)
        sys.exit(1)

    results = []
    for r in rows:
        try:
            total, parts = score_row(r, weights)
        except KeyError as e:
            print(f"❌ CSV 缺少列：{e}", file=sys.stderr)
            sys.exit(1)
        except ValueError as e:
            print(f"❌ {e}", file=sys.stderr)
            sys.exit(1)
        letter, gname, action = grade_of(total)
        results.append({
            "supplier": r["supplier"], "parts": parts, "total": total,
            "grade": letter, "gname": gname, "action": action,
            "exclusive": str(r.get("exclusive", "")).strip().lower() in ("yes", "y", "true", "1", "是"),
        })

    results.sort(key=lambda x: -x["total"])

    # 输出评分明细
    w = 78
    print("=" * w)
    print("供应商 QCDS 评分明细".center(w - 10))
    print("=" * w)
    print(f"权重：质量 {weights[0]:.0%} ｜ 成本 {weights[1]:.0%} ｜ "
          f"交付 {weights[2]:.0%} ｜ 服务 {weights[3]:.0%}")
    print()
    header = f"{'供应商':<18}{'质量':>7}{'成本':>7}{'交付':>7}{'服务':>7}{'总分':>8}{'等级':>7}"
    print(header)
    print("-" * w)
    for x in results:
        print(f"{x['supplier'][:17]:<18}{x['parts']['quality']:>7.0f}{x['parts']['cost']:>7.0f}"
              f"{x['parts']['delivery']:>7.0f}{x['parts']['service']:>7.0f}"
              f"{x['total']:>8.1f}{x['grade']:>7}")
    print("-" * w)
    print(f"公式：总分 = Q×{weights[0]:.0%} + C×{weights[1]:.0%} + D×{weights[2]:.0%} + S×{weights[3]:.0%}")

    # 分级汇总
    print()
    print("【分级结果与配额策略】")
    for threshold, letter, name, action in GRADES:
        members = [x["supplier"] for x in results if x["grade"] == letter]
        print(f"  {letter} 级（{name}）{len(members)} 家：{('、'.join(members)) if members else '—'}")
        print(f"      策略：{action}")

    # 风险提示
    print()
    print("【集中度与风险检查】")
    conc = concentration(rows)
    if conc:
        print(f"  年采购总额：¥{conc['total']:,.0f}（{conc['n']} 家）")
        flag1 = "⚠️ 偏高" if conc["top1"] > 40 else "✅ 正常"
        flag5 = "⚠️ 偏高" if conc["top5"] > 70 else "✅ 正常"
        print(f"  Top1 占比：{conc['top1']:.1f}%（{conc['top1_name']}） {flag1}  健康区间 < 40%")
        print(f"  Top5 占比：{conc['top5']:.1f}%  {flag5}  健康区间 < 70%")
    else:
        print("  未提供 amount 列，跳过集中度分析。")

    low = [x for x in results if x["grade"] in ("C", "D")]
    if low:
        print()
        print("  ⚠️ 需整改/切换的供应商：")
        for x in low:
            print(f"     - {x['supplier']}（{x['total']} 分，{x['grade']} 级）：{x['action']}")

    excl = [x for x in results if x["exclusive"]]
    if excl:
        print()
        print("  ⚠️ 独家供应关键物料的供应商（断供高风险，须开发备选）：")
        for x in excl:
            print(f"     - {x['supplier']}（{x['grade']} 级，{x['total']} 分）")

    print("=" * w)

    if args.export:
        with open(args.export, "w", newline="", encoding="utf-8-sig") as f:
            wr = csv.writer(f)
            wr.writerow(["supplier", "quality", "cost", "delivery", "service",
                         "total", "grade", "grade_name", "action"])
            for x in results:
                wr.writerow([x["supplier"], x["parts"]["quality"], x["parts"]["cost"],
                             x["parts"]["delivery"], x["parts"]["service"],
                             x["total"], x["grade"], x["gname"], x["action"]])
        print(f"✅ 已导出：{args.export}")


if __name__ == "__main__":
    main()
