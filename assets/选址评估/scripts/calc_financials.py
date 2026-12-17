#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选址财务测算：租售比、保本营业额、保本客流、回本周期、悲观情形。

用法（命令行参数）：
    python3 calc_financials.py --daily-traffic 3000 --entry-rate 0.03 --avg-price 28 \\
        --rent 18000 --labor 12000 --utilities 3000 --other-fixed 2000 \\
        --gross-margin 0.6 --total-investment 300000 --rent-increase 0.05 --lease-years 3

用法（JSON 输入，便于批量/比选）：
    python3 calc_financials.py --input sites.json --output 财务测算.xlsx

JSON 结构：
    {"business":"餐饮—快餐/小吃",
     "sites":[{"name":"铺位A","daily_traffic":3000,"entry_rate":0.03,"avg_price":28,
               "rent":18000,"labor":12000,"utilities":3000,"other_fixed":2000,
               "gross_margin":0.6,"total_investment":300000,
               "rent_increase":0.05,"lease_years":3}, ...]}
"""
import argparse
import json
import sys

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    Workbook = None


def rent_ratio_level(rr):
    if rr <= 0.10:
        return "健康（≤10%）"
    if rr <= 0.15:
        return "合理（10%-15%）"
    if rr <= 0.20:
        return "偏高（15%-20%）"
    if rr <= 0.25:
        return "危险（20%-25%）"
    return "一票否决（>25%）"


def payback_level(m):
    if m <= 12:
        return "优秀"
    if m <= 24:
        return "良好"
    if m <= 36:
        return "偏长，需谨慎"
    return "不建议"


def compute(site):
    s = dict(site)
    traffic = float(s["daily_traffic"])
    entry = float(s["entry_rate"])
    price = float(s["avg_price"])
    rent = float(s.get("rent", 0))
    labor = float(s.get("labor", 0))
    utilities = float(s.get("utilities", 0))
    other_fixed = float(s.get("other_fixed", 0))
    gm = float(s.get("gross_margin", 0.6))
    invest = float(s.get("total_investment", 0))
    inc = float(s.get("rent_increase", 0.0))
    years = int(s.get("lease_years", 3))
    revisit = float(s.get("revisit_factor", 1.0))

    daily_visit = traffic * entry
    month_rev = daily_visit * price * 30 * revisit
    fixed = rent + labor + utilities + other_fixed
    rent_ratio = (rent / month_rev) if month_rev else 0.0
    be_rev = fixed / gm if gm else 0.0
    be_daily_visit = be_rev / (price * 30) if price else 0.0
    month_profit = month_rev * gm - fixed
    payback = (invest / month_profit) if month_profit > 0 else float("inf")
    # 安全边际：预估日进店 / 保本日进店
    margin = (daily_visit / be_daily_visit) if be_daily_visit else 0.0

    # 逐年（含租金递增）
    yearly = []
    cum = -invest
    for y in range(1, years + 1):
        y_rent = rent * (1 + inc) ** (y - 1)
        y_fixed = y_rent + labor + utilities + other_fixed
        y_rev = month_rev * 12 * (1.0 ** (y - 1))  # 营收不变假设，保守
        y_profit = y_rev * gm - y_fixed * 12
        cum += y_profit
        yearly.append({"year": y, "rent": round(y_rent, 2), "rev": round(y_rev, 2),
                       "profit": round(y_profit, 2), "cum": round(cum, 2)})

    # 悲观情形：客流 ×0.8，租金 ×1.1
    p_traffic = traffic * 0.8
    p_month_rev = p_traffic * entry * price * 30 * revisit
    p_rent = rent * 1.1
    p_fixed = p_rent + labor + utilities + other_fixed
    p_rent_ratio = (p_rent / p_month_rev) if p_month_rev else 0.0
    p_profit = p_month_rev * gm - p_fixed
    p_payback = (invest / p_profit) if p_profit > 0 else float("inf")

    return {
        "name": s.get("name", "铺位"),
        "daily_visit": round(daily_visit, 1),
        "month_rev": round(month_rev, 2),
        "month_rent_cost": round(rent, 2),
        "rent_ratio": round(rent_ratio, 4),
        "rent_ratio_level": rent_ratio_level(rent_ratio),
        "be_month_rev": round(be_rev, 2),
        "be_daily_visit": round(be_daily_visit, 1),
        "margin": round(margin, 2),
        "month_profit": round(month_profit, 2),
        "payback_month": (round(payback, 1) if payback != float("inf") else None),
        "payback_level": payback_level(payback),
        "yearly": yearly,
        "pessimistic": {
            "month_rev": round(p_month_rev, 2),
            "rent_ratio": round(p_rent_ratio, 4),
            "rent_ratio_level": rent_ratio_level(p_rent_ratio),
            "month_profit": round(p_profit, 2),
            "payback_month": (round(p_payback, 1) if p_payback != float("inf") else None),
        },
    }


def fmt(res):
    lines = [f"■ {res['name']}"]
    lines.append(f"  预估日进店人数：{res['daily_visit']:,.1f} 人/日")
    lines.append(f"  预估月营收：{res['month_rev']:,.2f} 元")
    lines.append(f"  月租金支出：{res['month_rent_cost']:,.2f} 元")
    lines.append(f"  租售比：{res['rent_ratio']*100:.2f}%  → {res['rent_ratio_level']}")
    lines.append(f"  保本月营业额：{res['be_month_rev']:,.2f} 元（保本日客流 {res['be_daily_visit']:,.1f}）")
    safety = "充足" if res["margin"] >= 1.3 else ("偏紧" if res["margin"] >= 1.0 else "不足")
    lines.append(f"  安全边际：预估客流/保本客流 = {res['margin']:.2f}（{safety}，建议≥1.3）")
    lines.append(f"  月净利：{res['month_profit']:,.2f} 元")
    pb = res["payback_month"]
    lines.append(f"  回本周期：{pb if pb is not None else '月净利为负，无法回本'} 个月  → {res['payback_level']}")
    p = res["pessimistic"]
    pb2 = p["payback_month"]
    lines.append(f"  ［悲观情形：客流×0.8 租金×1.1］租售比 {p['rent_ratio']*100:.2f}%（{p['rent_ratio_level']}），"
                 f"月净利 {p['month_profit']:,.2f}，回本 {pb2 if pb2 is not None else '负毛利无法回本'} 个月")
    return "\n".join(lines)


def to_excel(results, output):
    if Workbook is None:
        print("未安装 openpyxl，跳过 Excel 输出。", file=sys.stderr)
        return
    wb = Workbook()
    ws = wb.active
    ws.title = "财务测算"
    head = ["铺位", "日进店人数", "月营收", "月租金", "租售比", "租售比判断",
            "保本月营收", "保本日客流", "安全边际", "月净利", "回本周期(月)", "回本判断",
            "悲观月营收", "悲观租售比", "悲观月净利", "悲观回本(月)"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in results:
        p = r["pessimistic"]
        ws.append([r["name"], r["daily_visit"], r["month_rev"], r["month_rent_cost"],
                   r["rent_ratio"], r["rent_ratio_level"], r["be_month_rev"], r["be_daily_visit"],
                   r["margin"], r["month_profit"],
                   r["payback_month"] if r["payback_month"] is not None else "无法回本",
                   r["payback_level"], p["month_rev"], p["rent_ratio"], p["month_profit"],
                   p["payback_month"] if p["payback_month"] is not None else "无法回本"])
    ws2 = wb.create_sheet("逐年现金流")
    ws2.append(["铺位", "年份", "年租金", "年营收", "年净利", "累计净利(含初始投资)"])
    for r in results:
        for y in r["yearly"]:
            ws2.append([r["name"], y["year"], y["rent"], y["rev"], y["profit"], y["cum"]])
    for sheet in (ws, ws2):
        for col in sheet.columns:
            width = max(len(str(c.value or "")) for c in col) * 1.6 + 4
            sheet.column_dimensions[col[0].column_letter].width = min(max(width, 8), 22)
    wb.save(output)
    print(f"已生成财务测算表：{output}")


def main():
    p = argparse.ArgumentParser(description="选址财务测算：租售比/保本/回本")
    p.add_argument("--input", help="JSON 输入文件（批量/比选）")
    p.add_argument("-o", "--output", help="输出 xlsx 路径")
    p.add_argument("--daily-traffic", type=float, help="门前日有效客流")
    p.add_argument("--entry-rate", type=float, help="进店率，如 0.03 表示 3%%")
    p.add_argument("--avg-price", type=float, help="客单价（元）")
    p.add_argument("--rent", type=float, default=0, help="月租金（元）")
    p.add_argument("--labor", type=float, default=0, help="月人工（元）")
    p.add_argument("--utilities", type=float, default=0, help="月水电物业（元）")
    p.add_argument("--other-fixed", type=float, default=0, help="其他月固定成本（元）")
    p.add_argument("--gross-margin", type=float, default=0.6, help="毛利率，如 0.6")
    p.add_argument("--total-investment", type=float, default=0, help="总投资（元）")
    p.add_argument("--rent-increase", type=float, default=0.0, help="年租金递增率，如 0.05")
    p.add_argument("--lease-years", type=int, default=3, help="租期年数")
    p.add_argument("--revisit-factor", type=float, default=1.0, help="复购修正系数")
    args = p.parse_args()

    if args.input:
        data = json.load(open(args.input, encoding="utf-8"))
        sites = data.get("sites", [])
    else:
        if args.daily_traffic is None or args.entry_rate is None or args.avg_price is None:
            p.error("命令行模式需要 --daily-traffic --entry-rate --avg-price（或使用 --input JSON）")
        sites = [{
            "name": "铺位",
            "daily_traffic": args.daily_traffic, "entry_rate": args.entry_rate,
            "avg_price": args.avg_price, "rent": args.rent, "labor": args.labor,
            "utilities": args.utilities, "other_fixed": args.other_fixed,
            "gross_margin": args.gross_margin, "total_investment": args.total_investment,
            "rent_increase": args.rent_increase, "lease_years": args.lease_years,
            "revisit_factor": args.revisit_factor,
        }]
    if not sites:
        p.error("没有可测算的铺位数据")

    results = [compute(s) for s in sites]
    for r in results:
        print(fmt(r))
        print()

    # 红旗提示
    for r in results:
        if r["rent_ratio"] > 0.25:
            print(f"⚠️ 红旗：{r['name']} 租售比 {r['rent_ratio']*100:.2f}% > 25%，一票否决。")
        if r["margin"] < 0.7:
            print(f"⚠️ 红旗：{r['name']} 预估客流不足保本客流的 70%，一票否决。")

    if args.output:
        to_excel(results, args.output)


if __name__ == "__main__":
    main()
