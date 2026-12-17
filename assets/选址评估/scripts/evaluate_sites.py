#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选址评分引擎：输入各指标打分 → 维度均分 → 加权总分 → 档位判定 → 多铺比选排名。

用法：
    python3 evaluate_sites.py --input scores.json
    python3 evaluate_sites.py --input scores.json --output-md 结论.md --output-json 结论.json

输入 JSON：
    {"business": "通用",
     "sites": [
        {"name": "铺位A",
         "scores": {"M1":4,"M2":5,"M3":3,"M4":4,"T1":4,"T2":3,"T3":4,"T4":3,
                    "C1":3,"C2":3,"C3":4,"C4":3,"V1":5,"V2":4,"V3":2,"V4":4,
                    "F1":4,"F2":3,"F3":3,"F4":4,"F5":4,"R1":5,"R2":4,"R3":4,"R4":3},
         "red_flags": []},
        {"name": "铺位B", "scores": {...}, "red_flags": ["无法办理食品经营许可证"]}
     ]}

说明：scores 未提供的指标按 3 分计并列入【待核】清单。
"""
import argparse
import json
import sys

try:
    from generate_scorecard import WEIGHTS, INDICATORS, DIM_NAME
except ImportError:
    print("无法导入 generate_scorecard.py，请确保两脚本在同一目录。", file=sys.stderr)
    sys.exit(1)

GRADES = [
    (85, "强烈推荐", "尽快锁定，可谈条件"),
    (70, "推荐", "可签约，就短板项谈判优化"),
    (60, "谨慎", "有硬伤，补齐或压价后再定"),
    (0, "不推荐", "放弃，继续看铺"),
]
GRADE_ORDER = ["强烈推荐", "推荐", "谨慎", "不推荐"]


def grade_of(total):
    for cut, g, act in GRADES:
        if total >= cut:
            return g, act
    return "不推荐", "放弃"


def evaluate(site, w):
    scores = site.get("scores", {})
    dim_avg, dim_missing = {}, []
    for dim, inds in INDICATORS.items():
        vals = []
        for code, _, _ in inds:
            if code in scores:
                try:
                    v = float(scores[code])
                except (TypeError, ValueError):
                    v = 3.0
                    dim_missing.append(code)
                if not (1 <= v <= 5):
                    v = 3.0
                    dim_missing.append(code)
            else:
                v = 3.0
                dim_missing.append(code)
            vals.append(v)
        dim_avg[dim] = round(sum(vals) / len(vals), 3)

    total = round(sum(dim_avg[d] * w[d] for d in dim_avg) / 100 * 20, 1)
    g, act = grade_of(total)

    # 维度最低线：T 或 F < 2.5 降一档
    downgraded = False
    if dim_avg["T"] < 2.5 or dim_avg["F"] < 2.5:
        idx = GRADE_ORDER.index(g)
        if idx < len(GRADE_ORDER) - 1:
            g = GRADE_ORDER[idx + 1]
            downgraded = True

    red_flags = site.get("red_flags", []) or []
    if red_flags:
        g, act = "不推荐", "命中红旗项，无论分数高低均不建议"

    return {
        "name": site.get("name", "铺位"),
        "dim_avg": dim_avg,
        "total": total,
        "grade": g,
        "action": act,
        "downgraded_by_floor": downgraded,
        "red_flags": red_flags,
        "missing": sorted(set(dim_missing)),
    }


def render_md(business, results):
    lines = [f"# 选址评估结论（业态：{business}）", ""]
    results_sorted = sorted(results, key=lambda x: (-x["total"], x["red_flags"]))
    if len(results) > 1:
        lines.append("## 一、比选排名")
        lines.append("")
        lines.append("| 排名 | 铺位 | 综合得分 | 结论 | 说明 |")
        lines.append("|:---:|:---|:---:|:---|:---|")
        for i, r in enumerate(results_sorted, 1):
            tag = "首选" if i == 1 and r["grade"] in ("强烈推荐", "推荐") else (
                "备选" if i < len(results_sorted) else "放弃")
            note = "命中红旗" if r["red_flags"] else ("维度降档" if r["downgraded_by_floor"] else "")
            lines.append(f"| {i} | {r['name']} | {r['total']} | {r['grade']} | {tag} {note} |")
        lines.append("")

    for r in results:
        lines.append(f"## {r['name']}")
        lines.append(f"- 综合得分：**{r['total']} / 100** → **{r['grade']}**")
        lines.append(f"- 建议：{r['action']}")
        if r["red_flags"]:
            lines.append(f"- ⚠️ 红旗项：{'；'.join(r['red_flags'])}")
        if r["downgraded_by_floor"]:
            lines.append("- 触发维度最低线（T 或 F 均分 < 2.5），已降一档")
        lines.append("")
        lines.append("| 维度 | 权重% | 维度均分 | 加权分 |")
        lines.append("|:---|:---:|:---:|:---:|")
        w = WEIGHTS.get(business, WEIGHTS["通用"])
        for dim in INDICATORS:
            wd = r["dim_avg"][dim] * w[dim]
            lines.append(f"| {DIM_NAME[dim]}({dim}) | {w[dim]} | {r['dim_avg'][dim]} | {wd:.1f} |")
        if r["missing"]:
            lines.append("")
            lines.append(f"- 【待核】未评分项（按 3 分计）：{', '.join(r['missing'])}")
        lines.append("")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="选址评分与多铺比选引擎")
    p.add_argument("--input", required=True, help="打分 JSON 输入")
    p.add_argument("--output-md", help="输出 Markdown 结论")
    p.add_argument("--output-json", help="输出 JSON 结论")
    args = p.parse_args()

    data = json.load(open(args.input, encoding="utf-8"))
    business = data.get("business", "通用")
    w = WEIGHTS.get(business, WEIGHTS["通用"])
    if business not in WEIGHTS:
        print(f"未收录业态「{business}」，使用通用权重。", file=sys.stderr)

    sites = data.get("sites", [])
    if not sites:
        p.error("输入中无 sites 数据")

    results = [evaluate(s, w) for s in sites]
    md = render_md(business, results)
    print(md)

    if args.output_md:
        open(args.output_md, "w", encoding="utf-8").write(md)
        print(f"\n已输出 Markdown：{args.output_md}")
    if args.output_json:
        json.dump({"business": business, "results": results},
                  open(args.output_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"已输出 JSON：{args.output_json}")


if __name__ == "__main__":
    main()
