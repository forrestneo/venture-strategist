#!/usr/bin/env python3
"""
库存测算计算器 —— 安全库存 / 再订货点 / EOQ / 周转天数 / 占用资金

纯标准库实现，无需额外依赖。脚本只做计算，解读与决策由专家负责。

用法示例：
    # 基础模式：命令行参数
    python inventory_calc.py --avg-demand 120 --std-demand 35 --lead-time 14 \
        --service-level 0.95 --unit-cost 48 --order-cost 260 --holding-rate 0.25

    # 含提前期波动（推荐）
    python inventory_calc.py --avg-demand 120 --std-demand 35 --lead-time 14 \
        --lead-time-std 4 --service-level 0.95 --unit-cost 48

    # 从 CSV 批量计算（列名：sku,avg_demand,std_demand,lead_time,lead_time_std,unit_cost）
    python inventory_calc.py --input skus.csv --service-level 0.95

输出：纯文本表格，可直接贴入报告。
"""

import argparse
import csv
import math
import sys

# 服务水平 -> Z 值
Z_TABLE = {
    0.80: 0.84, 0.85: 1.04, 0.90: 1.28, 0.93: 1.48, 0.94: 1.56,
    0.95: 1.65, 0.96: 1.75, 0.97: 1.88, 0.98: 2.05, 0.99: 2.33,
}


def get_z(service_level: float) -> float:
    """取服务水平对应的 Z 值，未在表中则线性插值。"""
    if service_level in Z_TABLE:
        return Z_TABLE[service_level]
    keys = sorted(Z_TABLE)
    if service_level < keys[0] or service_level > keys[-1]:
        raise ValueError(f"服务水平需在 {keys[0]} ~ {keys[-1]} 之间，收到 {service_level}")
    for lo, hi in zip(keys, keys[1:]):
        if lo < service_level < hi:
            zl, zh = Z_TABLE[lo], Z_TABLE[hi]
            return zl + (zh - zl) * (service_level - lo) / (hi - lo)
    return Z_TABLE[keys[-1]]


def calc(avg_demand, std_demand, lead_time, lead_time_std=0.0,
         service_level=0.95, unit_cost=0.0, order_cost=0.0,
         holding_rate=0.25, sku="ITEM"):
    """核心测算。返回 dict。"""
    z = get_z(service_level)

    ss_base = z * std_demand * math.sqrt(lead_time)
    if lead_time_std > 0:
        ss_adv = z * math.sqrt(lead_time * std_demand ** 2 + avg_demand ** 2 * lead_time_std ** 2)
    else:
        ss_adv = ss_base
    ss = ss_adv  # 有提前期波动时采用进阶式，更保守

    rop = avg_demand * lead_time + ss

    annual_demand = avg_demand * 365
    holding_cost_per_unit = unit_cost * holding_rate if unit_cost else 0.0
    eoq = None
    if annual_demand > 0 and order_cost > 0 and holding_cost_per_unit > 0:
        eoq = math.sqrt(2 * annual_demand * order_cost / holding_cost_per_unit)

    avg_inventory = ss + (eoq / 2 if eoq else 0)
    capital = avg_inventory * unit_cost

    return {
        "sku": sku,
        "service_level": service_level,
        "z": round(z, 2),
        "ss_base": round(ss_base, 1),
        "ss_adv": round(ss_adv, 1),
        "ss": round(ss, 1),
        "rop": round(rop, 1),
        "eoq": round(eoq, 1) if eoq else None,
        "holding_cost_per_unit": round(holding_cost_per_unit, 2),
        "avg_inventory": round(avg_inventory, 1),
        "capital": round(capital, 2),
        "lead_time_std": lead_time_std,
    }


def turnover_days(avg_inventory_value, annual_cogs):
    """库存周转天数 DIO = (平均库存 ÷ 年销售成本) × 365"""
    if annual_cogs <= 0:
        return None
    return avg_inventory_value / annual_cogs * 365


def freed_capital(dio_before, dio_after, annual_cogs):
    """压降周转天数释放的资金"""
    if annual_cogs <= 0:
        return None
    return (dio_before - dio_after) / 365 * annual_cogs


def print_single(r, args):
    w = 58
    print("=" * w)
    print("库存测算结果".center(w - 8))
    print("=" * w)
    print(f"SKU / 品类        : {r['sku']}")
    print(f"服务水平           : {r['service_level']:.0%}  (Z = {r['z']})")
    print()
    print("【安全库存 SS】")
    print(f"  基础式 SS = Z × σd × √LT")
    print(f"           = {r['z']} × {args.std_demand} × √{args.lead_time} = {r['ss_base']} 件")
    if r["lead_time_std"] > 0:
        print(f"  进阶式 SS = Z × √(LT × σd² + d̄² × σLT²)")
        print(f"           = {r['z']} × √({args.lead_time} × {args.std_demand}² "
              f"+ {args.avg_demand}² × {r['lead_time_std']}²) = {r['ss_adv']} 件")
        print(f"  → 采用进阶式（提前期存在波动）：{r['ss']} 件")
    else:
        print(f"  → 采用值：{r['ss']} 件")
        print("  提示：未提供 --lead-time-std，未计入提前期波动，结果偏乐观。")
    print()
    print("【再订货点 ROP】")
    print(f"  ROP = d̄ × LT + SS = {args.avg_demand} × {args.lead_time} + {r['ss']} = {r['rop']} 件")
    print(f"  → 现有库存 + 在途 ≤ {r['rop']} 时触发补货")
    print()
    print("【经济订货批量 EOQ】")
    if r["eoq"]:
        d = args.avg_demand * 365
        print(f"  H = 单位成本 × 持有成本率 = {args.unit_cost} × {args.holding_rate:.0%} = {r['holding_cost_per_unit']}")
        print(f"  EOQ = √(2DS/H) = √(2 × {d:.0f} × {args.order_cost} ÷ {r['holding_cost_per_unit']}) = {r['eoq']} 件")
        print("  注意：需结合 MOQ、包装规格、车辆装载、价格折扣修正后使用。")
    else:
        print("  参数不足（需 --unit-cost、--order-cost 均大于 0），已跳过。")
    print()
    print("【库存与资金占用】")
    print(f"  平均库存 ≈ SS + EOQ/2 = {r['avg_inventory']} 件")
    print(f"  占用资金 = {r['avg_inventory']} × ¥{args.unit_cost} = ¥{r['capital']:,.2f}")
    print("=" * w)


def print_batch(rows):
    header = f"{'SKU':<16}{'SS':>10}{'ROP':>10}{'EOQ':>10}{'占用资金':>14}"
    print(header)
    print("-" * len(header))
    for r in rows:
        eoq = f"{r['eoq']:.0f}" if r["eoq"] else "-"
        print(f"{r['sku'][:15]:<16}{r['ss']:>10.1f}{r['rop']:>10.1f}{eoq:>10}"
              f"{r['capital']:>14,.0f}")
    print("-" * len(header))
    print(f"{'合计':<16}{'':>10}{'':>10}{'':>10}{sum(r['capital'] for r in rows):>14,.0f}")


def main():
    p = argparse.ArgumentParser(
        description="库存测算：安全库存 / 再订货点 / EOQ / 周转天数 / 资金占用",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：python inventory_calc.py --avg-demand 120 --std-demand 35 "
               "--lead-time 14 --lead-time-std 4 --service-level 0.95 --unit-cost 48 "
               "--order-cost 260",
    )
    p.add_argument("--input", help="CSV 批量计算（列：sku,avg_demand,std_demand,lead_time,lead_time_std,unit_cost）")
    p.add_argument("--avg-demand", type=float, help="日均需求 d̄")
    p.add_argument("--std-demand", type=float, help="日需求标准差 σd")
    p.add_argument("--lead-time", type=float, help="采购提前期 LT（天）")
    p.add_argument("--lead-time-std", type=float, default=0.0, help="提前期标准差 σLT（天，默认 0）")
    p.add_argument("--service-level", type=float, default=0.95, help="服务水平，如 0.95（默认）")
    p.add_argument("--unit-cost", type=float, default=0.0, help="单位成本（元）")
    p.add_argument("--order-cost", type=float, default=0.0, help="单次订货成本 S（元）")
    p.add_argument("--holding-rate", type=float, default=0.25, help="年持有成本率（默认 0.25，经验值）")

    # 周转天数相关（可选）
    p.add_argument("--dio-before", type=float, help="改善前库存周转天数")
    p.add_argument("--dio-after", type=float, help="改善后库存周转天数")
    p.add_argument("--annual-cogs", type=float, help="年销售成本（用于测算释放资金）")

    args = p.parse_args()

    try:
        if args.input:
            rows = []
            with open(args.input, newline="", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    rows.append(calc(
                        avg_demand=float(row["avg_demand"]),
                        std_demand=float(row["std_demand"]),
                        lead_time=float(row["lead_time"]),
                        lead_time_std=float(row.get("lead_time_std") or 0),
                        service_level=args.service_level,
                        unit_cost=float(row.get("unit_cost") or 0),
                        order_cost=args.order_cost,
                        holding_rate=args.holding_rate,
                        sku=row.get("sku", "ITEM"),
                    ))
            print_batch(rows)
        else:
            missing = [n for n in ("avg_demand", "std_demand", "lead_time")
                       if getattr(args, n) is None]
            if missing:
                p.error(f"缺少必填参数：{', '.join('--' + m.replace('_', '-') for m in missing)}"
                        f"（或使用 --input 批量计算）")
            r = calc(args.avg_demand, args.std_demand, args.lead_time, args.lead_time_std,
                     args.service_level, args.unit_cost, args.order_cost, args.holding_rate)
            print_single(r, args)

        if args.dio_before is not None and args.dio_after is not None and args.annual_cogs:
            freed = freed_capital(args.dio_before, args.dio_after, args.annual_cogs)
            print()
            print(f"【周转改善释放资金】")
            print(f"  DIO: {args.dio_before} 天 → {args.dio_after} 天")
            print(f"  释放资金 = ({args.dio_before} - {args.dio_after}) ÷ 365 × {args.annual_cogs:,.0f} "
                  f"= ¥{freed:,.2f}")

    except ValueError as e:
        print(f"❌ 输入错误：{e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"❌ 文件不存在：{args.input}", file=sys.stderr)
        sys.exit(1)
    except KeyError as e:
        print(f"❌ CSV 缺少列：{e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
