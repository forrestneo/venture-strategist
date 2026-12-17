#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
战略管理大师 · 报告生成器
读取结构化 JSON -> 生成自包含 HTML 战略诊断报告（证据等级着色 + 阶段门区块）。

用法：
    python gen_report.py                 # 生成内置 demo 报告（自检用）
    python gen_report.py data.json       # 由 data.json 生成 report.html
    python gen_report.py data.json out.html

数据 schema 见下方 DEMO。所有字段均可缺省，缺省处渲染为占位提示。
仅用 Python 标准库，无需 pip install。
"""
import json
import sys
import html
import datetime

GRADE = {
    "强证": ("#0d9488", "强证"),
    "中":   ("#1f6feb", "中"),
    "弱":   ("#f59e0b", "弱"),
    "推断": ("#94a3b8", "推断"),
}

def esc(s):
    return html.escape(str(s)) if s is not None else ""

def grade_badge(g):
    key = (g or "").strip()
    color, label = GRADE.get(key, ("#94a3b8", esc(key or "?")))
    return f'<span style="background:{color};color:#fff;padding:1px 7px;border-radius:6px;font-size:12px;font-weight:600">{label}</span>'

def render_item(item):
    if isinstance(item, str):
        text, grade = item, ""
    else:
        text = item.get("text", "")
        grade = item.get("grade", "")
    badge = f' {grade_badge(grade)}' if grade else ''
    return f'<li>{esc(text)}{badge}</li>'

def render_diagnosis(diag):
    if not diag:
        return '<p style="color:#94a3b8">（未提供诊断数据）</p>'
    out = []
    for block in diag:
        title = esc(block.get("title", ""))
        items = "".join(render_item(i) for i in block.get("items", []))
        out.append(f'<div style="margin:10px 0"><b>{title}</b><ul style="margin:6px 0 0 18px">{items}</ul></div>')
    return "\n".join(out)

def render_paths(paths):
    if not paths:
        return '<p style="color:#94a3b8">（未提供路径数据）</p>'
    out = []
    names = {"short": "短期（0-6月）", "mid": "中期（6-18月）", "long": "长期（18-36月）"}
    for k, label in names.items():
        p = paths.get(k, {})
        if not p:
            continue
        actions = "".join(f"<li>{esc(a)}</li>" for a in p.get("actions", []))
        out.append(f'''<div style="border:1px solid #e3e9f2;border-radius:10px;padding:12px 16px;margin:10px 0">
<b>{label}</b> — {esc(p.get('goal',''))}
<div style="font-size:14px;color:#5b6b7e;margin-top:6px">
关键行动：<ul style="margin:4px 0 0 18px">{actions or '<li style="color:#94a3b8">（未提供）</li>'}</ul>
KPI：{esc(p.get('kpi',''))} ｜ 检查点：{esc(p.get('checkpoint',''))}
</div></div>''')
    return "\n".join(out)

def render_risks(risks):
    if not risks:
        return '<p style="color:#94a3b8">（未提供风险数据）</p>'
    rows = []
    for r in risks:
        rows.append(f"<tr><td>{esc(r.get('risk',''))}</td><td>{esc(r.get('prob',''))}</td><td>{esc(r.get('impact',''))}</td><td>{esc(r.get('plan',''))}</td></tr>")
    return f'''<table style="width:100%;border-collapse:collapse;font-size:14px">
<tr style="background:#eef3fb"><th>风险</th><th>概率</th><th>影响</th><th>应对</th></tr>
{''.join(rows)}</table>'''

def render_governance(g):
    if not g:
        return ''
    maturity = g.get("maturity", [])
    checks = "".join(f"<li>{'✅' if m else '⬜'} {esc(t)}</li>" for m, t in maturity)
    return f'''<div style="border-left:3px solid #0d9488;padding:6px 0 6px 16px;margin:10px 0">
<b>所处阶段：</b>{esc(g.get('stage',''))} ｜ <b>能力群权重：</b>{esc(g.get('weights',''))}
<div style="margin-top:6px"><b>最该补的一块：</b>{esc(g.get('gap',''))}</div>
{('<details style="margin-top:8px"><summary>治理成熟度速查</summary><ul style="font-size:13px">'+checks+'</ul></details>') if checks else ''}
</div>'''

def build(data):
    meta = data.get("meta", {})
    assumption = meta.get("assumption", "")
    gate_html = ""
    if assumption:
        gate_html = f'''<div style="background:#fffaf0;border:1px solid #f59e0b;border-radius:8px;padding:10px 14px;margin:12px 0;font-size:14px">
<b>⚠️ 阶段门声明（数据缺口 / 假设）：</b>{esc(assumption)}</div>'''
    now = datetime.date.today().isoformat()
    return f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(meta.get('object','战略诊断报告'))}</title>
<style>body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;max-width:900px;margin:0 auto;padding:28px 22px;color:#1f2a37;line-height:1.6}}
h1{{font-size:24px;border-bottom:3px solid #1f6feb;padding-bottom:10px}}h2{{font-size:19px;margin-top:30px;border-left:4px solid #0d9488;padding-left:10px}}
.meta{{color:#5b6b7e;font-size:13px}}</style></head><body>
<h1>{esc(meta.get('object','战略诊断报告'))}</h1>
<div class="meta">时间：{esc(meta.get('date', now))} ｜ 方法论：{esc(meta.get('methodology','strategy-master 四维框架 + 证据分级'))}</div>
{gate_html}
<h2>一、战略诊断</h2>{render_diagnosis(data.get('diagnosis'))}
<h2>二、战略定位</h2>
<p><b>一句话战略：</b>{esc(data.get('positioning',{}).get('oneliner',''))}</p>
<p>{esc(data.get('positioning',{}).get('canvas',''))}</p>
<h2>三、短中长期战略</h2>{render_paths(data.get('paths'))}
<h2>四、核心风险与应对</h2>{render_risks(data.get('risks'))}
<h2>五、治理视角诊断</h2>{render_governance(data.get('governance'))}
<footer style="margin-top:36px;border-top:1px solid #e3e9f2;padding-top:12px;color:#94a3b8;font-size:12px">
战略不是想出来的，是打出来的。先开枪，再瞄准。 · 由 strategy-master 生成
</footer></body></html>'''

DEMO = {
    "meta": {"object": "示例·某 SaaS 公司战略诊断（Demo）", "date": "2026-08-13",
             "assumption": "本报告基于有限公开信息，结论为方向性参考，需补近 4 季财报与 NPS 数据。",
             "methodology": "strategy-master v2.2.0 四维框架 + 证据分级"},
    "diagnosis": [
        {"title": "资产盘点", "items": [
            {"text": "ARR 年增 40%，现金跑道 18 个月", "grade": "强证"},
            {"text": "品牌在中小客户中有口碑", "grade": "中"},
            {"text": "核心技术团队稳定", "grade": "弱"}]},
        {"title": "第一性原理", "items": [
            {"text": "客户买的不是工具，而是'不被数据淹没的安心'", "grade": "推断"}]}
    ],
    "positioning": {"oneliner": "为成长型团队提供'开箱即稳'的数据分析中枢",
                    "canvas": "以易用性差异化，避开与巨头的深度定制竞争。"},
    "paths": {
        "short": {"goal": "验证 PMF 边界", "actions": ["上线自助试用", "跑 50 个深度访谈"], "kpi": "试用转付费>8%", "checkpoint": "90 天"},
        "mid": {"goal": "建壁垒", "actions": ["生态集成", "客户成功体系"], "kpi": "NRR>110%", "checkpoint": "12 个月"},
        "long": {"goal": "生态杠杆", "actions": ["平台化", "伙伴网络"], "kpi": "生态收入占比>20%", "checkpoint": "30 个月"}
    },
    "risks": [
        {"risk": "巨头下场同质化", "prob": "中", "impact": "高", "plan": "聚焦中小客、强化易用性护城河"},
        {"risk": "现金消耗过快", "prob": "低", "impact": "高", "plan": "18 个月跑道红线，低于 12 月启动降本"}
    ],
    "governance": {"stage": "初创期（A 轮后）", "weights": "认知与决策力 + 意义感优先；体系化韧性低优先级",
                   "gap": "第二序改变能力——从'卖功能'重定义为'卖安心'",
                   "maturity": [(True, "信息残缺时仍能下注"), (False, "存在重新定义问题的第二序机制"),
                                (True, "有清晰公司叙事"), (False, "灰地冲突敢牺牲短期利益")]}
}

def main():
    if len(sys.argv) >= 2:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
        out = sys.argv[2] if len(sys.argv) >= 3 else "report.html"
    else:
        data = DEMO
        out = "strategy_report_demo.html"
    html_out = build(data)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html_out)
    print(f"OK 报告已生成: {out} ({len(html_out)} bytes)")

if __name__ == "__main__":
    main()
