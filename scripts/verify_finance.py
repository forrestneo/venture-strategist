#!/usr/bin/env python3
"""Venture Judge 财务双向验算器
纯 stdlib，无网络、无外部依赖。做正推/倒推/悲观情形/关键判据红旗检查。
用法见 --help。所有金额单位：元（可自行解释为该币种）。
"""
import argparse, json, sys

def fnum(x, default=0.0):
    try: return float(x)
    except (TypeError, ValueError): return default

def calc(args):
    price = fnum(args.price)
    var_cost = fnum(args.var_cost)
    fixed = fnum(args.fixed)
    volume = fnum(args.volume, 1)
    rent = fnum(args.rent)
    commission_rate = fnum(args.commission_rate)
    ad_rate = fnum(args.ad_rate)
    refund_rate = fnum(args.refund_rate)
    tax_rate = fnum(args.tax_rate)
    invest = fnum(args.invest)
    target_margin = fnum(args.target_margin)
    quote = fnum(args.quote)
    cac = fnum(args.cac)
    ltv = fnum(args.ltv)
    recurring_ratio = fnum(args.recurring_ratio)
    runway_cash = fnum(args.runway_cash)
    burn = fnum(args.burn)

    gross_margin = (price - var_cost) / price if price else 0
    revenue = price * volume
    ue = price - var_cost - price*commission_rate - price*ad_rate - price*refund_rate
    net = revenue * (1 - commission_rate - ad_rate - refund_rate) - var_cost*volume - fixed
    rent_ratio = rent / revenue if revenue else 0
    breakeven_revenue = fixed / gross_margin if gross_margin > 0 else None
    breakeven_units = breakeven_revenue / price if breakeven_revenue and price else None
    payback = invest / net if net > 0 else None
    ltv_cac = ltv / cac if cac else None
    runway = runway_cash / burn if burn else None

    # 定价倒推：目标净利下的进货价上限（含税口径）
    max_quote = (price/(1+tax_rate))*(1-commission_rate-ad_rate-refund_rate) - fnum(args.freight) - fnum(args.pack) - price*target_margin

    flags = []
    if ue < 0: flags.append("UE为负")
    if net < 0: flags.append("净利为负")
    if rent_ratio > 0.25: flags.append(f"租售比{rent_ratio:.1%}>25%一票否决")
    elif rent_ratio > 0.20: flags.append(f"租售比{rent_ratio:.1%}危险区")
    if ltv_cac is not None and ltv_cac < 1.5: flags.append(f"LTV/CAC={ltv_cac:.2f}<1.5红")
    elif ltv_cac is not None and ltv_cac < 3: flags.append(f"LTV/CAC={ltv_cac:.2f}<3黄")
    if recurring_ratio and recurring_ratio < 0.40: flags.append(f"经常性收入{recurring_ratio:.1%}<40%")
    if runway is not None and runway < 18: flags.append(f"现金跑道{runway:.1f}月<18月高危")
    if quote and quote > max_quote: flags.append(f"报价{quote}超过进货价上限{max_quote:.2f}→不可做")

    # 悲观情形：客流×0.8、租金×1.1、退货率+50%
    p_vol = volume*0.8; p_rent = rent*1.1; p_refund = refund_rate*1.5
    p_revenue = price*p_vol
    p_net = p_revenue*(1-commission_rate-ad_rate-p_refund) - var_cost*p_vol - fixed - (p_rent-rent)
    p_ue = ue - price*(p_refund-refund_rate)
    p_flags = []
    if p_net < 0: p_flags.append("悲观情形净利翻负")
    if p_ue < 0: p_flags.append("悲观情形UE翻负")
    if p_revenue and (p_rent / p_revenue) > 0.20:
        p_flags.append(f"悲观租售比{p_rent/p_revenue:.1%}>20%")

    return {
        "gross_margin": round(gross_margin,4),
        "unit_economics": round(ue,2),
        "revenue": round(revenue,2),
        "net_profit": round(net,2),
        "rent_ratio": round(rent_ratio,4),
        "breakeven_revenue": round(breakeven_revenue,2) if breakeven_revenue else None,
        "breakeven_units": round(breakeven_units,1) if breakeven_units else None,
        "payback_months": round(payback,1) if payback else None,
        "ltv_cac": round(ltv_cac,2) if ltv_cac else None,
        "runway_months": round(runway,1) if runway else None,
        "max_quote_inclusive_tax": round(max_quote,2),
        "quote_check": "PASS" if (not quote or quote<=max_quote) else "FAIL",
        "red_flags": flags,
        "pessimistic": {"net_profit": round(p_net,2), "unit_economics": round(p_ue,2), "flags": p_flags},
        "verdict": "否决" if (ue<0 or any("一票否决" in x for x in flags) or any("红" in x for x in flags)) else ("WOUNDED" if (flags or p_flags) else "通过")
    }

def main():
    ap = argparse.ArgumentParser(description="Venture Judge 财务双向验算器")
    ap.add_argument("--price", help="售价/客单价")
    ap.add_argument("--var-cost", dest="var_cost", help="单笔变动成本")
    ap.add_argument("--fixed", help="月固定成本")
    ap.add_argument("--volume", help="月销量/客流(默认1)")
    ap.add_argument("--rent", help="月租金支出")
    ap.add_argument("--commission-rate", dest="commission_rate", help="佣金率 如0.05")
    ap.add_argument("--ad-rate", dest="ad_rate", help="广告费率")
    ap.add_argument("--refund-rate", dest="refund_rate", help="退货率")
    ap.add_argument("--tax-rate", dest="tax_rate", default="0.13", help="税率 默认0.13")
    ap.add_argument("--freight", help="运费")
    ap.add_argument("--pack", help="包装费")
    ap.add_argument("--invest", help="总投资(算回本)")
    ap.add_argument("--target-margin", dest="target_margin", default="0.20", help="目标净利率 默认0.20")
    ap.add_argument("--quote", help=" Actual 进货报价(校验是否超上限)")
    ap.add_argument("--cac", help="获客成本")
    ap.add_argument("--ltv", help="客户生命周期价值")
    ap.add_argument("--recurring-ratio", dest="recurring_ratio", help="经常性收入占比 如0.4")
    ap.add_argument("--runway-cash", dest="runway_cash", help="现有现金")
    ap.add_argument("--burn", help="月净烧钱")
    ap.add_argument("--json", action="store_true", help="输出JSON")
    a = ap.parse_args()
    r = calc(a)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("=== Venture Judge 财务验算 ===")
        for k, v in r.items():
            if isinstance(v, dict):
                print(f"  {k}: {json.dumps(v, ensure_ascii=False)}")
            else:
                print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
