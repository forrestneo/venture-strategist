#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""swot_tows.py —— SWOT 条目转 TOWS 交叉策略，并给优先级。

纯标准库，无网络。存在的意义：SWOT 只是清单，不产生策略。
本脚本强制把清单交叉成 SO/ST/WO/WT 四类策略，并按影响度排序，
同时检查每条 SWOT 是否挂了证据（挂不上的必须降级为假设）。

输入 CSV（UTF-8）:
  type,item,evidence,impact,feasibility
  S,单位价格低 15%,E03,4,5
  W,线下覆盖仅 3 个省,—,3,2
  O,6.5 元以上带无供给,E11,5,3
  T,头部品牌开始降价,E15,4,2

  type 只认 S/W/O/T；evidence 填台账编号（如 E03）或留空；
  impact 1–5（影响度），feasibility 1–5（可行动性）。

用法:
  python3 scripts/swot_tows.py --input swot.csv
  python3 scripts/swot_tows.py --input swot.csv --top 3 --json

退出码: 0 正常 / 1 存在无证据条目 / 2 输入错误
"""
import argparse
import csv
import json
import os
import sys

QUADRANT = {
    ("S", "O"): ("SO", "进攻：用优势抓机会"),
    ("S", "T"): ("ST", "防守：用优势挡威胁"),
    ("W", "O"): ("WO", "补强：借机会补短板"),
    ("W", "T"): ("WT", "规避：避开正面冲突"),
}

# 每个象限的表述方式不同：WO 是「借机会补短板」，不能写成「用短板应对机会」
PHRASE = {
    "SO": "以优势「{a}」抓机会「{b}」",
    "ST": "以优势「{a}」挡威胁「{b}」",
    "WO": "借机会「{b}」补短板「{a}」",
    "WT": "避威胁「{b}」，收缩短板「{a}」",
}


def read_items(path):
    items = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for col in ("type", "item"):
            if col not in (reader.fieldnames or []):
                raise ValueError("缺少必需列：{}".format(col))
        for i, r in enumerate(reader, start=2):
            t = (r.get("type") or "").strip().upper()
            text = (r.get("item") or "").strip()
            if not t or not text:
                continue
            if t not in "SWOT":
                raise ValueError("第 {} 行 type 只能是 S/W/O/T，实际：{}".format(i, t))
            ev = (r.get("evidence") or "").strip()
            if ev and not ev.upper().startswith("E"):
                raise ValueError("第 {} 行 evidence 应为 E## 形式：{}".format(i, ev))

            def num(col, default):
                raw = (r.get(col) or "").strip()
                if not raw:
                    return default
                try:
                    v = float(raw)
                except ValueError:
                    raise ValueError("第 {} 行 {} 非数字：{}".format(i, col, raw))
                if not 1 <= v <= 5:
                    raise ValueError("第 {} 行 {} 超出 1–5".format(i, col))
                return v

            items.append({
                "type": t, "item": text, "evidence": ev,
                "impact": num("impact", 3.0), "feasibility": num("feasibility", 3.0),
            })
    if not items:
        raise ValueError("无有效条目")
    return items


def pair_score(a, b):
    """两因素影响度的几何平均：任一项影响低，策略价值都不高。"""
    return round((a["impact"] * b["impact"]) ** 0.5, 2)


def build(items, top):
    groups = {k: [i for i in items if i["type"] == k] for k in "SWOT"}
    strategies = []
    for (lt, rt), (code, label) in QUADRANT.items():
        pairs = []
        for a in groups[lt]:
            for b in groups[rt]:
                pairs.append({
                    "code": code, "label": label,
                    "left": a, "right": b,
                    "score": pair_score(a, b),
                    "actionability": round((a["feasibility"] + b["feasibility"]) / 2, 1),
                })
        pairs.sort(key=lambda p: (p["score"], p["actionability"]), reverse=True)
        strategies.extend(pairs[:top])
    return groups, strategies


def to_markdown(groups, strategies):
    out = ["# SWOT → TOWS", ""]
    out.append("## 一、SWOT 清单")
    out.append("")
    name = {"S": "优势 (S)", "W": "劣势 (W)", "O": "机会 (O)", "T": "威胁 (T)"}
    out.append("| 类型 | 条目 | 证据 | 影响 | 可行动性 |")
    out.append("|---|---|---|---:|---:|")
    for k in "SWOT":
        if not groups[k]:
            out.append("| {} | （未填写） | - | - | - |".format(name[k]))
            continue
        for i in groups[k]:
            out.append("| {} | {} | {} | {:g} | {:g} |".format(
                name[k], i["item"], i["evidence"] or "**缺**", i["impact"], i["feasibility"]))
    out.append("")
    out.append("## 二、TOWS 交叉策略（按影响度排序）")
    out.append("")
    cur, idx = None, 0
    for s in strategies:
        if s["code"] != cur:
            cur, idx = s["code"], 0
            out.append("")
            out.append("### {} · {}".format(s["code"], s["label"]))
            out.append("")
            out.append("| # | 策略表述 | 交叉来源 | 得分 | 可行动性 |")
            out.append("|---:|---|---|---:|---:|")
        idx += 1
        phrase = PHRASE[s["code"]].format(a=s["left"]["item"], b=s["right"]["item"])
        out.append("| {} | {} | {} × {} | {} | {} |".format(
            idx, phrase, s["left"]["item"], s["right"]["item"],
            s["score"], s["actionability"]))
    out.append("")
    out.append("## 三、判定口径")
    out.append("")
    out.append("得分 = √(左项影响 × 右项影响)，满分 5。得分高但可行动性 < 2.5 的策略，"
               "属于「重要但当前做不了」，须写明前置条件后再排期。")
    out.append("")
    out.append("注：交叉出来的策略仍需在报告中补「规模估算 + 最小验证实验 + 证伪条件」，"
               "否则只是策略标题，不是可执行方案。")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="SWOT 转 TOWS 交叉策略")
    ap.add_argument("--input", required=True, help="SWOT CSV")
    ap.add_argument("--top", type=int, default=3, help="每个象限保留几条，默认 3")
    ap.add_argument("--out", default=None, help="输出 markdown 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        print("[错误] 文件不存在：{}".format(args.input))
        return 2
    if args.top < 1:
        print("[错误] --top 必须 ≥1")
        return 2
    try:
        items = read_items(args.input)
    except (ValueError, OSError) as e:
        print("[错误] {}".format(e))
        return 2

    groups, strategies = build(items, args.top)
    md = to_markdown(groups, strategies)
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
        print(json.dumps({"groups": groups, "strategies": strategies},
                         ensure_ascii=False, indent=2))

    missing = [i for i in items if not i["evidence"]]
    empty = [k for k in "SWOT" if not groups[k]]
    if empty:
        print("\n[警告] 象限为空：{} —— TOWS 交叉不完整，报告须说明原因".format("、".join(empty)))
    if missing:
        print("\n[警告] {} 条 SWOT 无证据编号，须降级为「待验证假设」".format(len(missing)))
        for i in missing:
            print("  - [{}] {}".format(i["type"], i["item"]))
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
