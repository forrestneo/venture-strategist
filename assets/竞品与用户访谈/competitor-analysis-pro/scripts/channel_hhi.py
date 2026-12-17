#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""channel_hhi.py —— 渠道结构与集中度（HHI）。

纯标准库，无网络。回答两个问题：各竞品靠哪些渠道？是否过度依赖单一渠道？

输入 CSV（UTF-8）:
  brand,channel,share
  品牌A,天猫,45
  品牌A,抖音,30
  品牌A,线下,25

  share 可为百分比（如 45）或绝对量（如 1200 万元），同一品牌内会被归一化。

用法:
  python3 scripts/channel_hhi.py --input channels.csv
  python3 scripts/channel_hhi.py --input channels.csv --json

退出码: 0 正常 / 2 输入错误
"""
import argparse
import csv
import json
import os
import sys


def classify(hhi):
    if hhi < 1500:
        return "分散", "多渠道均衡，单渠道风险低"
    if hhi < 2500:
        return "中等集中", "有主力渠道，但仍有多点支撑"
    return "高度集中", "依赖单一渠道，政策或流量变动会直接冲击收入"


def read_rows(path):
    data = {}
    order = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for col in ("brand", "channel", "share"):
            if col not in (reader.fieldnames or []):
                raise ValueError("缺少必需列：{}".format(col))
        for i, r in enumerate(reader, start=2):
            brand = (r.get("brand") or "").strip()
            ch = (r.get("channel") or "").strip()
            raw = (r.get("share") or "").strip()
            if not brand or not ch:
                continue
            try:
                v = float(raw)
            except ValueError:
                raise ValueError("第 {} 行 share 非数字：{}".format(i, raw))
            if v < 0:
                raise ValueError("第 {} 行 share 为负".format(i))
            if brand not in data:
                data[brand] = {}
                order.append(brand)
            data[brand][ch] = data[brand].get(ch, 0.0) + v
    if not data:
        raise ValueError("无有效数据")
    return order, data


def analyze(order, data):
    res = []
    for brand in order:
        chs = data[brand]
        total = sum(chs.values())
        if total <= 0:
            raise ValueError("「{}」的 share 合计为 0".format(brand))
        shares = {c: v / total for c, v in chs.items()}
        hhi = round(sum((s * 100) ** 2 for s in shares.values()), 0)
        top_ch = max(shares, key=shares.get)
        level, note = classify(hhi)
        res.append({
            "brand": brand,
            "channels": {c: round(s, 3) for c, s in sorted(shares.items(), key=lambda x: -x[1])},
            "hhi": int(hhi),
            "level": level,
            "note": note,
            "top_channel": top_ch,
            "top_share": round(shares[top_ch], 3),
            "effective_channels": round(1 / sum(s * s for s in shares.values()), 1),
        })
    return res


def to_markdown(res):
    out = ["# 渠道结构分析", ""]
    out.append("| 品牌 | HHI | 集中度 | 第一大渠道 | 占比 | 有效渠道数 | 判定 |")
    out.append("|---|---:|---|---|---:|---:|---|")
    for r in res:
        out.append("| {} | {} | {} | {} | {:.0%} | {} | {} |".format(
            r["brand"], r["hhi"], r["level"], r["top_channel"],
            r["top_share"], r["effective_channels"], r["note"]))
    out.append("")
    out.append("## 渠道明细")
    out.append("")
    for r in res:
        detail = "、".join("{} {:.0%}".format(c, s) for c, s in r["channels"].items())
        out.append("- **{}**：{}".format(r["brand"], detail))
    out.append("")
    out.append("## 判定口径")
    out.append("")
    out.append("| HHI | 判定 | 含义 |")
    out.append("|---|---|---|")
    out.append("| < 1500 | 分散 | 多渠道均衡，单渠道风险低 |")
    out.append("| 1500–2500 | 中等集中 | 有主力渠道，但仍有多点支撑 |")
    out.append("| > 2500 | 高度集中 | 依赖单一渠道，政策或流量变动直接冲击收入 |")
    out.append("")
    out.append("注：HHI = Σ(渠道份额×100)²，取值 0–10000。有效渠道数 = 1/Σs²，"
               "可理解为「等效于几个势均力敌的渠道」。")
    out.append("数据来源须为台账中的渠道占比或平台销量结构，不得凭印象分配份额。")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="渠道集中度 HHI")
    ap.add_argument("--input", required=True, help="渠道 CSV")
    ap.add_argument("--out", default=None, help="输出 markdown 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        print("[错误] 文件不存在：{}".format(args.input))
        return 2
    try:
        order, data = read_rows(args.input)
        res = analyze(order, data)
    except (ValueError, OSError) as e:
        print("[错误] {}".format(e))
        return 2

    md = to_markdown(res)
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

    high = [r["brand"] for r in res if r["hhi"] > 2500]
    if high:
        print("\n[提示] 高度集中：{} —— 报告中须写依赖预警与对冲建议".format("、".join(high)))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
