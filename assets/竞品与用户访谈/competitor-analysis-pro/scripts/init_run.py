#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""init_run.py —— 为一次竞品分析生成工作目录与空台账。

纯标准库，无网络，无第三方依赖。

用法:
  python3 init_run.py --product 无糖气泡水
  python3 init_run.py --product 铝瓶包装 --preset full --out ./runs
  python3 init_run.py --product X --preset lite     # 轻量模式，只建最小文件集

退出码: 0 成功 / 2 参数或写入错误
"""
import argparse
import os
import sys
from datetime import date

LEDGER_HEADER = ["id", "dim", "claim", "value", "unit",
                 "source_type", "source_url", "publish_date", "grade"]

FILES = {
    "evidence-ledger.csv": LEDGER_HEADER,
    "competitors.csv": ["brand", "type", "price", "positioning",
                        "why_included", "evidence_id"],
    "prices.csv": ["brand", "price", "size", "note"],
    "scores.csv": ["criterion", "weight", "brand_a", "brand_b", "brand_c"],
    "channels.csv": ["brand", "channel", "share"],
    "swot.csv": ["type", "item", "evidence", "impact", "feasibility"],
}

SCOPE_TMPL = """# 分析定标

- 分析对象：{product}
- 市场 / 时间窗：{market} / 价格近 30 天，份额近 90 天
- 决策问题：（一句话，须能用是/否或 A/B 回答。未填则本报告不具决策效力）
- 比价口径：元/{unit}，含税，不含运
- 竞品结构：头部 2 / 同价位 2 / 替代 1
- 分析模式：B（检索）
- 本次默认假设：
  1. 用户未指定竞品，由技能按「头部 + 同价位 + 替代」规则自选
  2. 用户未指定决策问题，按「找差异化切入点」执行

## 口径确认（全文以此为准）

| 项 | 取值 |
|---|---|
| 价格单位 | 元/{unit} |
| 税运 | 含税，不含运 |
| 销量单位 | 件/月（不跨平台合并） |
| 份额分母 | 品类线上整体 |
"""


def main():
    ap = argparse.ArgumentParser(description="生成一次竞品分析的工作目录与空台账")
    ap.add_argument("--product", required=True, help="分析对象，作为目录名的一部分")
    ap.add_argument("--preset", choices=["full", "lite"], default="full",
                    help="full=完整台账集(默认) / lite=轻量模式(仅定标+竞品集+台账)")
    ap.add_argument("--out", default="runs", help="输出根目录，默认 ./runs")
    ap.add_argument("--market", default="中国大陆", help="市场范围")
    ap.add_argument("--unit", default="500ml", help="比价单位，如 500ml / 100g / 只")
    ap.add_argument("--date", default=None, help="目录日期 YYYYMMDD，默认今天")
    args = ap.parse_args()

    stamp = args.date or date.today().strftime("%Y%m%d")
    safe = "".join(c for c in args.product if c not in '\\/:*?"<>|').strip() or "analysis"
    run_dir = os.path.join(args.out, "{}-{}".format(stamp, safe))

    if os.path.exists(run_dir) and os.listdir(run_dir):
        print("[跳过] 目录已存在且非空：{}".format(run_dir))
        print("       如需重建，先手动移走旧目录（本脚本不删除任何文件）")
        return 0

    try:
        os.makedirs(os.path.join(run_dir, "tables"), exist_ok=True)
    except OSError as e:
        print("[错误] 无法创建目录：{} ({})".format(run_dir, e))
        return 2

    names = list(FILES) if args.preset == "full" else \
        ["evidence-ledger.csv", "competitors.csv", "prices.csv"]

    for name in names:
        path = os.path.join(run_dir, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(",".join(FILES[name]) + "\n")

    with open(os.path.join(run_dir, "scope.md"), "w", encoding="utf-8") as f:
        f.write(SCOPE_TMPL.format(product=args.product, market=args.market, unit=args.unit))

    print("已创建：{}".format(run_dir))
    for n in sorted(os.listdir(run_dir)):
        print("  - {}{}".format(n, "/" if os.path.isdir(os.path.join(run_dir, n)) else ""))
    print("\n下一步：")
    print("  1. 填 scope.md 的决策问题（必填，否则报告不具决策效力）")
    print("  2. 按 references/data-sources.md 检索，逐条写入 evidence-ledger.csv")
    print("  3. 从台账导出 prices.csv，跑 price_band.py")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
