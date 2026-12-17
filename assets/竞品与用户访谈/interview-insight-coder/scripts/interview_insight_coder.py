#!/usr/bin/env python3
import argparse
import csv
import html
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

def ensure_out(path):
    out = Path(path)
    out.mkdir(parents=True, exist_ok=True)
    return out

def read_text(path):
    return Path(path).read_text(encoding="utf-8").strip()

def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def rows_from_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fieldnames=None):
    rows = list(rows)
    fieldnames = fieldnames or (list(rows[0].keys()) if rows else [])
    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})

def sentences(text):
    parts = re.split(r"(?<=[。！？!?；;])\s*|\n+", text)
    return [p.strip(" \t\r\n-•") for p in parts if len(p.strip()) >= 4]

def words(text):
    zh = re.findall(r"[\u4e00-\u9fff]{2,8}", text)
    en = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text.lower())
    return zh + en

def to_float(value, default=0.0):
    try:
        raw = str(value).strip().replace(",", "").replace("%", "")
        if raw == "":
            return default
        number = float(raw)
        if "%" in str(value):
            number = number / 100
        return number
    except Exception:
        return default

def md_table(rows, headers):
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(row.get(h, "")).replace("|", "/").replace("\n", " ") for h in headers) + " |")
    return "\n".join(out)

def top_terms(text, limit=12):
    stop = set("一个 这个 那个 以及 并且 但是 因为 所以 我们 他们 用户 产品 内容 需要 可以 进行 通过 相关 问题 方案".split())
    c = Counter(w for w in words(text) if w not in stop and len(w) > 1)
    return [w for w, _ in c.most_common(limit)]

def clip(text, n=80):
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= n else text[: max(1, n - 3)] + "..."

THEMES = {
    "价格敏感": ["贵", "便宜", "价格", "预算", "成本", "收费"],
    "信任顾虑": ["担心", "不敢", "靠谱吗", "风险", "隐私", "安全"],
    "效率诉求": ["太慢", "省时间", "效率", "自动", "重复", "麻烦"],
    "学习门槛": ["不会", "看不懂", "复杂", "教程", "新手", "上手"],
    "功能缺口": ["能不能", "希望", "缺少", "不支持", "如果可以"],
    "服务支持": ["客服", "售后", "回复", "帮助", "沟通"],
}

def code_sentence(s):
    labels = [label for label, keys in THEMES.items() if any(k.lower() in s.lower() for k in keys)]
    sentiment = "negative" if any(k in s for k in ["贵", "慢", "不会", "担心", "麻烦", "复杂", "不支持"]) else "positive" if any(k in s for k in ["喜欢", "方便", "清楚", "省时间"]) else "neutral"
    return labels or ["未分类"], sentiment

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="interview-insight-output")
    args = ap.parse_args()
    text = read_text(args.input)
    out = ensure_out(args.out)
    coded = []
    for s in sentences(text):
        labels, sentiment = code_sentence(s)
        for label in labels:
            coded.append({"theme": label, "sentiment": sentiment, "quote": s, "evidence_len": len(s)})
    by_theme = defaultdict(list)
    for row in coded:
        by_theme[row["theme"]].append(row)
    opportunities = []
    for theme, rows in by_theme.items():
        neg = sum(1 for r in rows if r["sentiment"] == "negative")
        score = len(rows) * 2 + neg * 3
        opportunities.append({
            "theme": theme,
            "quotes": len(rows),
            "negative": neg,
            "opportunity_score": score,
            "jtbd": f"当用户遇到「{theme}」时，希望更快得到清晰可信的解决路径。",
            "next_research": "追问触发场景、替代方案、愿意付出的成本",
        })
    opportunities.sort(key=lambda x: x["opportunity_score"], reverse=True)
    write_json(out / "interview_insights.json", {"opportunities": opportunities, "coded_quotes": coded})
    write_csv(out / "coded_quotes.csv", coded, ["theme", "sentiment", "quote", "evidence_len"])
    md = "# 用户访谈洞察报告\n\n## 机会优先级\n" + md_table(opportunities, ["theme", "quotes", "negative", "opportunity_score", "jtbd", "next_research"])
    md += "\n\n## 代表性原话\n"
    for item in opportunities[:6]:
        quotes = by_theme[item["theme"]][:3]
        md += f"\n### {item['theme']}\n" + "\n".join(f"- {q['quote']}" for q in quotes) + "\n"
    (out / "interview_insights.md").write_text(md, encoding="utf-8")
    print(f"Coded {len(coded)} quote-theme pairs in {out}")

if __name__ == "__main__":
    main()
