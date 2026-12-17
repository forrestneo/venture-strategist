#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""score_matrix.py —— 加权评分、排序与权重敏感性分析。

纯标准库，无网络。存在的意义：把「哪个竞品更强」从印象变成可复算的数字，
并回答一个模型通常不问的问题 —— 权重改一点，排名会不会翻？

输入 CSV（UTF-8，宽表）:
  criterion,weight,品牌A,品牌B,品牌C
  价格竞争力,0.25,4,3,5
  渠道覆盖,0.20,3,5,2
  ...

  criterion 必填；weight 可选（缺省用预设或均权）；
  其后每列为一个竞品，分值 1–5（5 最好），留空视为缺失并报错。

用法:
  python3 score_matrix.py --input scores.csv --weights pricing --sens
  python3 score_matrix.py --input scores.csv --out tables/score.md

退出码: 0 正常 / 2 输入错误
"""
import argparse
import csv
import json
import os
import sys

PRESETS = {
    "pricing": {
        "价格": 0.30, "成本": 0.20, "渠道": 0.15, "规格": 0.10,
        "品牌": 0.10, "供应": 0.10, "复购": 0.05,
    },
    "entry": {
        "差异": 0.30, "价格": 0.20, "渠道": 0.20, "品牌": 0.15, "供应": 0.15,
    },
    "overall": {
        "价格": 0.20, "渠道": 0.20, "品牌": 0.20, "产品": 0.20, "供应": 0.20,
    },
}


def preset_weight(criterion, preset):
    for key, w in PRESETS[preset].items():
        if key in criterion:
            return w
    return None


def read_matrix(path, preset):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("空文件")
        header = [h.strip() for h in header]
        if len(header) < 3:
            raise ValueError("至少需要 criterion + 2 个竞品列")
        if header[0].lower() != "criterion":
            raise ValueError("第一列必须是 criterion")
        has_weight = header[1].lower() == "weight"
        brands = header[2:] if has_weight else header[1:]
        if len(set(brands)) != len(brands):
            raise ValueError("竞品列名重复：{}".format(brands))

        rows, warnings = [], []
        for line_no, raw in enumerate(reader, start=2):
            if not raw or not "".join(raw).strip():
                continue
            crit = raw[0].strip()
            if not crit:
                continue
            idx = 1
            if has_weight:
                wraw = raw[1].strip() if len(raw) > 1 else ""
                if wraw:
                    try:
                        w = float(wraw)
                    except ValueError:
                        raise ValueError("第 {} 行 weight 非数字：{}".format(line_no, wraw))
                else:
                    w = None
                idx = 2
            else:
                w = None
            if w is None:
                w = preset_weight(crit, preset) if preset else None
                if w is None:
                    w = 1.0
                    warnings.append("「{}」无权重，按 1.0 处理".format(crit))
            if w <= 0:
                raise ValueError("第 {} 行 weight 必须 > 0".format(line_no))

            scores = {}
            for j, brand in enumerate(brands):
                pos = idx + j
                sraw = raw[pos].strip() if len(raw) > pos else ""
                if not sraw:
                    raise ValueError("第 {} 行「{}」列缺分值".format(line_no, brand))
                try:
                    v = float(sraw)
                except ValueError:
                    raise ValueError("第 {} 行「{}」非数字：{}".format(line_no, brand, sraw))
                if not 1 <= v <= 5:
                    raise ValueError("第 {} 行「{}」分值 {} 超出 1–5".format(line_no, brand, v))
                scores[brand] = v
            rows.append({"criterion": crit, "weight": w, "scores": scores})
    if not rows:
        raise ValueError("无有效行")
    return brands, rows, warnings


def evaluate(brands, rows):
    wsum = sum(r["weight"] for r in rows)
    total = {b: 0.0 for b in brands}
    for r in rows:
        wn = r["weight"] / wsum
        for b in brands:
            total[b] += wn * (r["scores"][b] / 5.0)
    ranked = sorted(brands, key=lambda b: total[b], reverse=True)
    return {b: round(total[b] * 100, 1) for b in brands}, ranked


def sensitivity(brands, rows, base_rank):
    """权重 ±20% 逐项扰动，看第一名是否变化。扰动是确定性的，不用随机。"""
    flips, checks = 0, 0
    for i in range(len(rows)):
        for factor in (1.2, 0.8):
            clone = [dict(r) for r in rows]
            clone[i]["weight"] = clone[i]["weight"] * factor
            _, ranked = evaluate(brands, clone)
            checks += 1
            if ranked[0] != base_rank[0]:
                flips += 1
    return {"checks": checks, "flips": flips,
            "stable": flips == 0,
            "stability": round(1 - flips / checks, 2) if checks else 1.0}


def to_markdown(brands, rows, totals, ranked, sens):
    out = ["# 加权评分矩阵", ""]
    wsum = sum(r["weight"] for r in rows)
    out.append("权重合计 {:.2f}（已归一化）；分值 1–5，5 为最优。".format(wsum))
    out.append("")
    head = "| 维度 | 权重 | " + " | ".join(brands) + " | 该项领先 |"
    sep = "|---|---:|" + "---:|" * len(brands) + "---|"
    out += [head, sep]
    for r in rows:
        best = max(brands, key=lambda b: r["scores"][b])
        tie = sum(1 for b in brands if r["scores"][b] == r["scores"][best]) > 1
        lead = "并列" if tie else best
        out.append("| {} | {:.0%} | {} | {} |".format(
            r["criterion"], r["weight"] / wsum,
            " | ".join("{:g}".format(r["scores"][b]) for b in brands), lead))
    out.append("")
    out.append("## 加权总分")
    out.append("")
    out.append("| 排名 | 竞品 | 得分（0–100） |")
    out.append("|---:|---|---:|")
    for i, b in enumerate(ranked, 1):
        out.append("| {} | {} | {:.1f} |".format(i, b, totals[b]))
    out.append("")
    out.append("## 敏感性（权重逐项 ±20%）")
    out.append("")
    out.append("扰动 {} 次，第一名变化 {} 次，稳定性 {:.0%}。{}".format(
        sens["checks"], sens["flips"], sens["stability"],
        "结论稳健：权重小幅调整不改变排序。" if sens["stable"]
        else "结论不稳健：权重小幅调整即改变第一名 —— 说明两者差距在误差内，"
             "不应据此断言谁更强，须补充区分度更高的维度。"))
    out.append("")
    out.append("注：分值须来自台账中的可观测事实（价格分位、SKU 数、门店数等），"
               "不得凭印象打分。打分依据写在 scores.csv 的 criterion 命名里，如「价格竞争力(元/100ml)」。")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="加权评分与敏感性分析")
    ap.add_argument("--input", required=True, help="评分 CSV")
    ap.add_argument("--weights", choices=sorted(PRESETS), default=None,
                    help="预设权重：pricing / entry / overall（仅当 CSV 无 weight 列时生效）")
    ap.add_argument("--sens", action="store_true", help="输出敏感性分析")
    ap.add_argument("--out", default=None, help="输出 markdown 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        print("[错误] 文件不存在：{}".format(args.input))
        return 2
    try:
        brands, rows, warns = read_matrix(args.input, args.weights)
        totals, ranked = evaluate(brands, rows)
    except (ValueError, OSError) as e:
        print("[错误] {}".format(e))
        return 2

    for w in warns:
        print("[提示] {}".format(w))

    sens = sensitivity(brands, rows, ranked) if args.sens else None
    md = to_markdown(brands, rows, totals, ranked, sens or
                     {"checks": 0, "flips": 0, "stable": True, "stability": 1.0})
    if not args.sens:
        md = md.split("## 敏感性")[0].rstrip()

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
        print(json.dumps({"totals": totals, "rank": ranked, "sensitivity": sens,
                          "weights_used": {r["criterion"]: round(r["weight"], 3) for r in rows}},
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
