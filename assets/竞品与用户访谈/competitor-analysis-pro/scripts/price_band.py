#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""price_band.py —— 价格带分层、带内密度、空档检测、单位价格折算。

纯标准库，无网络。所有结论由数据算出，不做任何主观赋值。

输入 CSV（UTF-8，表头必需）:
  brand,price,size,note
  某品牌,5.5,500,天猫到手价
  某品牌,4.8,480,京东到手价

  price 必填（元/件）；size 选填（ml 或 g，用于单位价格折算）。

用法:
  python3 price_band.py --input prices.csv
  python3 price_band.py --input prices.csv --bands 4 --out tables/price-band.md
  python3 price_band.py --input prices.csv --json

退出码: 0 正常 / 1 样本偏少(结论仅供参考) / 2 输入错误
"""
import argparse
import csv
import json
import os
import sys


def fmt_num(v):
    """整数规格显示为 750 而非 750.0。"""
    return "{:g}".format(v)


def quantile(sorted_vals, q):
    """线性插值分位数，sorted_vals 已升序且非空。"""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def read_rows(path):
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 无表头")
        missing = [c for c in ("brand", "price") if c not in reader.fieldnames]
        if missing:
            raise ValueError("CSV 缺少必需列：{}".format("、".join(missing)))
        for i, r in enumerate(reader, start=2):
            raw = (r.get("price") or "").strip()
            if not raw:
                continue
            try:
                price = float(raw)
            except ValueError:
                print("[警告] 第 {} 行 price 非数字，已跳过：{}".format(i, raw))
                continue
            if price <= 0:
                print("[警告] 第 {} 行 price <= 0，已跳过".format(i))
                continue
            size = None
            sraw = (r.get("size") or "").strip()
            if sraw:
                try:
                    size = float(sraw)
                    if size <= 0:
                        size = None
                except ValueError:
                    size = None
            rows.append({
                "brand": (r.get("brand") or "").strip() or "未命名",
                "price": price,
                "size": size,
                "note": (r.get("note") or "").strip(),
            })
    return rows


def build(rows, n_bands):
    prices = sorted(r["price"] for r in rows)
    n = len(prices)
    stat = {
        "n": n,
        "min": prices[0], "max": prices[-1],
        "mean": sum(prices) / n,
        "p25": quantile(prices, 0.25),
        "p50": quantile(prices, 0.50),
        "p75": quantile(prices, 0.75),
    }
    stat["iqr"] = stat["p75"] - stat["p25"]
    stat["cv"] = (sum((p - stat["mean"]) ** 2 for p in prices) / n) ** 0.5 / stat["mean"] \
        if stat["mean"] else 0.0

    # 分位切带（不用等宽：真实价格分布是聚集的）
    cuts = [stat["min"] - 1e-9]
    for i in range(1, n_bands):
        cuts.append(quantile(prices, i / n_bands))
    cuts.append(stat["max"] + 1e-9)

    bands = []
    for i in range(n_bands):
        lo, hi = cuts[i], cuts[i + 1]
        members = [r for r in rows if lo < r["price"] <= hi]
        bands.append({
            "no": i + 1,
            "lo": round(lo if i else stat["min"], 2),
            "hi": round(hi if i < n_bands - 1 else stat["max"], 2),
            "count": len(members),
            "share": len(members) / n,
            "brands": [m["brand"] for m in members],
            "avg": round(sum(m["price"] for m in members) / len(members), 2) if members else None,
        })

    # 空档：相邻不同价格之间的间距，显著大于中位间距的挑出来
    uniq = sorted(set(prices))
    gaps = []
    for a, b in zip(uniq, uniq[1:]):
        gaps.append({"from": a, "to": b, "width": round(b - a, 2)})
    gap_sizes = sorted(g["width"] for g in gaps) if gaps else []
    med_gap = quantile(gap_sizes, 0.5) if gap_sizes else 0.0
    major = [g for g in gaps if med_gap > 0 and g["width"] >= med_gap * 1.5]
    major.sort(key=lambda g: g["width"], reverse=True)

    # 单位价格（元/100 单位）
    unit_rows = []
    for r in rows:
        if r["size"]:
            unit_rows.append({
                "brand": r["brand"], "price": r["price"], "size": r["size"],
                "unit_price": round(r["price"] / r["size"] * 100, 3),
            })
    unit_rows.sort(key=lambda x: x["unit_price"])

    return {"stat": stat, "bands": bands, "gaps_major": major[:5],
            "median_gap": round(med_gap, 2), "unit_rows": unit_rows}


def to_markdown(res, path_name):
    s, out = res["stat"], []
    out.append("# 价格带分析｜{}".format(path_name))
    out.append("")
    out.append("样本 n = {} 个 SKU；价格单位：元/件".format(s["n"]))
    out.append("")
    out.append("## 1. 分布")
    out.append("")
    out.append("| 指标 | 值（元） |")
    out.append("|---|---:|")
    for k, label in [("min", "最低"), ("p25", "P25"), ("p50", "中位数"),
                     ("mean", "均值"), ("p75", "P75"), ("max", "最高")]:
        out.append("| {} | {:.2f} |".format(label, s[k]))
    out.append("| 四分位距 IQR | {:.2f} |".format(s["iqr"]))
    out.append("| 变异系数 CV | {:.2f} |".format(s["cv"]))
    out.append("")
    out.append("注：CV < 0.15 说明价格高度集中（红海）；CV > 0.35 说明带位分散（存在结构性空间）。")
    out.append("")
    out.append("## 2. 价格带分层（分位切分，非等宽）")
    out.append("")
    out.append("| 带 | 区间（元） | SKU 数 | 占比 | 均价 | 品牌 |")
    out.append("|---|---|---:|---:|---:|---|")
    for b in res["bands"]:
        out.append("| {} | {:.2f}–{:.2f} | {} | {:.0%} | {} | {} |".format(
            b["no"], b["lo"], b["hi"], b["count"], b["share"],
            "{:.2f}".format(b["avg"]) if b["avg"] is not None else "-",
            "、".join(b["brands"]) or "-"))
    out.append("")
    if res["gaps_major"]:
        out.append("## 3. 显著空档（间距 ≥ 中位间距 1.5 倍）")
        out.append("")
        out.append("| 从（元） | 到（元） | 宽度（元） | 倍数 |")
        out.append("|---:|---:|---:|---:|")
        for g in res["gaps_major"]:
            mult = g["width"] / res["median_gap"] if res["median_gap"] else 0
            out.append("| {:.2f} | {:.2f} | {:.2f} | {:.1f}x |".format(
                g["from"], g["to"], g["width"], mult))
        out.append("")
        out.append("注：空档存在不等于机会。须另行验证该带是否有需求（检索量、询价、品类渗透），"
                   "否则空档更可能是成本不经济导致的自然真空。")
    else:
        out.append("## 3. 显著空档")
        out.append("")
        out.append("未检出显著空档：价格分布连续，说明竞争已充分覆盖各带位。")
    out.append("")
    if res["unit_rows"]:
        out.append("## 4. 单位价格排名（元/100 单位）")
        out.append("")
        out.append("| 品牌 | 标价（元） | 规格 | 单位价格 |")
        out.append("|---|---:|---:|---:|")
        for r in res["unit_rows"]:
            out.append("| {} | {:.2f} | {} | {:.3f} |".format(
                r["brand"], r["price"], fmt_num(r["size"]), r["unit_price"]))
        out.append("")
        out.append("注：结论以单位价格为准；标价仅用于价格带分层（消费者按标价决策）。")
    else:
        out.append("## 4. 单位价格")
        out.append("")
        out.append("输入未提供 size 列，无法折算单位价格。跨规格横比结论不可用。")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="价格带分层与空档检测")
    ap.add_argument("--input", required=True, help="价格 CSV")
    ap.add_argument("--bands", type=int, default=3, help="分带数，默认 3（可用 3/4）")
    ap.add_argument("--out", default=None, help="输出 markdown 路径，缺省打印到屏幕")
    ap.add_argument("--json", action="store_true", help="额外输出 JSON")
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        print("[错误] 文件不存在：{}".format(args.input))
        return 2
    if args.bands < 2 or args.bands > 6:
        print("[错误] --bands 取值 2–6")
        return 2
    try:
        rows = read_rows(args.input)
    except (ValueError, OSError) as e:
        print("[错误] 读取失败：{}".format(e))
        return 2
    if not rows:
        print("[错误] 无有效数据行（检查 price 列是否为数字）")
        return 2

    res = build(rows, args.bands)
    md = to_markdown(res, os.path.basename(args.input))
    if args.out:
        d = os.path.dirname(os.path.abspath(args.out))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md + "\n")
        print("已写入：{}".format(args.out))
    else:
        print(md)

    if args.json:
        print("\n--- JSON ---")
        print(json.dumps(res, ensure_ascii=False, indent=2))

    if res["stat"]["n"] < 5:
        print("\n[警告] 样本 {} 个 < 5，分位数不稳定，价格带结论仅供参考".format(res["stat"]["n"]))
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
