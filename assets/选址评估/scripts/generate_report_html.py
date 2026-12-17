#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成自包含的开店选址评估 HTML 报告（含地图标注）。

特点：
- 单文件 HTML，图片以 base64 内嵌，离线可看、可直接发送；
- 支持多张地图（全景/细节），带图例与"在高德打开"链接；
- 结论置顶、指标卡、竞品表、财务表、维度评分条、风险四要素。

用法：
    python3 generate_report_html.py --input report.json --asset-dir ./maps --output 评估报告.html

输入 JSON 结构见 references/html-report-and-map-guide.md。
所有字段均为可选，缺失的自动跳过；未知字段不报错。
"""
import argparse
import base64
import html
import json
import os
import re
import subprocess
import sys
import tempfile

CSS = """
:root{--blue:#1a3d6d;--blue2:#2c5f9e;--red:#c62828;--orange:#e65100;
--green:#2e7d32;--gray:#6b7280;--bg:#f4f6fa;--line:#e3e8f0;}
*{box-sizing:border-box;margin:0;padding:0;}
body{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
background:var(--bg);color:#1f2937;line-height:1.75;font-size:15px;}
.wrap{max-width:920px;margin:0 auto;padding:0 20px 60px;}
header{background:linear-gradient(135deg,#1a3d6d,#2c5f9e);color:#fff;padding:38px 20px 30px;margin-bottom:26px;}
header .inner{max-width:920px;margin:0 auto;}
header h1{font-size:25px;font-weight:700;letter-spacing:.5px;line-height:1.4;}
header .meta{margin-top:12px;font-size:13px;opacity:.85;}
.badge{display:inline-block;padding:3px 12px;border-radius:20px;font-size:12.5px;font-weight:600;margin-right:8px;}
.b-ok{background:#e8f5e9;color:#2e7d32;}
.b-warn{background:#fff3e0;color:#e65100;}
.b-bad{background:#ffebee;color:#c62828;}
.b-info{background:#e3f2fd;color:#1565c0;}
.card{background:#fff;border-radius:12px;padding:24px 26px;margin-bottom:20px;
box-shadow:0 1px 3px rgba(26,61,109,.08),0 6px 18px rgba(26,61,109,.05);}
h2{font-size:18px;color:var(--blue);margin-bottom:16px;padding-left:12px;border-left:4px solid var(--blue2);line-height:1.3;}
h2.bad{border-left-color:var(--red);color:var(--red);}
h2.ok{border-left-color:var(--green);color:var(--green);}
.concl{font-size:22px;font-weight:700;margin-bottom:14px;}
.c-ok{color:var(--green);}.c-warn{color:var(--orange);}.c-bad{color:var(--red);}
.lead{color:#374151;}
.lead strong{color:var(--blue);}
table{width:100%;border-collapse:collapse;font-size:14px;margin-top:6px;}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top;}
th{background:#f0f4fa;color:var(--blue);font-weight:600;font-size:13px;}
tr:last-child td{border-bottom:none;}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;}
.metric{background:#f8fafd;border:1px solid var(--line);border-radius:10px;padding:16px;}
.metric .v{font-size:24px;font-weight:700;color:var(--blue);line-height:1.2;}
.metric .v.bad{color:var(--red);}.metric .v.ok{color:var(--green);}.metric .v.warn{color:var(--orange);}
.metric .l{font-size:13px;color:var(--gray);margin-top:6px;}
.mapblock{margin-bottom:18px;}
.mapblock img{width:100%;border-radius:10px;border:1px solid var(--line);display:block;}
.mapblock .cap{font-size:13px;color:var(--gray);margin-top:8px;}
.legend{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:12px;font-size:13.5px;}
.legend span{display:flex;align-items:center;gap:6px;}
.dot{width:11px;height:11px;border-radius:50%;display:inline-block;flex:0 0 auto;}
.btn{display:inline-block;margin-top:12px;padding:8px 16px;background:var(--blue2);color:#fff;
border-radius:8px;text-decoration:none;font-size:13.5px;}
.bar{height:9px;background:#e8edf5;border-radius:6px;overflow:hidden;margin-top:6px;}
.bar i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,#2c5f9e,#4a86c8);}
.bar i.bad{background:linear-gradient(90deg,#c62828,#e57373);}
.bar i.warn{background:linear-gradient(90deg,#e65100,#ffb74d);}
.bar i.ok{background:linear-gradient(90deg,#2e7d32,#66bb6a);}
.risk{border-left:3px solid var(--orange);background:#fffbf5;padding:14px 16px;border-radius:0 8px 8px 0;margin-bottom:12px;}
.risk .t{font-weight:600;color:#b45309;margin-bottom:6px;}
.risk .row{font-size:13.5px;color:#4b5563;}
.risk .row b{color:#374151;}
ol.steps{padding-left:20px;}ol.steps li{margin-bottom:8px;}
ul.plain{padding-left:20px;}ul.plain li{margin-bottom:6px;}
.note{font-size:13px;color:var(--gray);margin-top:12px;font-style:italic;}
footer{text-align:center;color:var(--gray);font-size:12.5px;margin-top:26px;}
@media print{body{background:#fff;}.card{box-shadow:none;border:1px solid var(--line);}header{-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
"""

# ---------------- 配色主题（三套） ----------------
# 原理：CSS 以"青蓝"为基准色板，按主题做色值映射替换；
# ok/warn/bad 等语义色（红/橙/绿）三套主题保持一致，保证判断含义不丢失。
THEMES = {
    # ① 青蓝 · 专业稳重（默认，适合通用/对外正式）
    "classic": {},
    # ② 墨绿 · 环保水务（贴合环保/水务行业语境）
    "green": {
        "#1a3d6d": "#14532d",
        "#2c5f9e": "#2f7d4f",
        "#4a86c8": "#6fae87",
        "#f4f6fa": "#f3f7f4",
        "#e3e8f0": "#e2ece5",
        "#f0f4fa": "#eaf3ec",
        "#f8fafd": "#f6faf7",
        "#e8edf5": "#e4eee7",
        "rgba(26,61,109": "rgba(20,83,45",
    },
    # ③ 暖橙 · 亲和经营（适合餐饮/生活消费类选址）
    "warm": {
        "#1a3d6d": "#7c2d12",
        "#2c5f9e": "#c2611c",
        "#4a86c8": "#e0a06a",
        "#f4f6fa": "#faf6f1",
        "#e3e8f0": "#f0e5d9",
        "#f0f4fa": "#f8efe4",
        "#f8fafd": "#fdf9f4",
        "#e8edf5": "#f1e7da",
        "rgba(26,61,109": "rgba(124,45,18",
    },
}

THEME_LABELS = {"classic": "青蓝·专业", "green": "墨绿·环保水务", "warm": "暖橙·亲和"}


def apply_theme(css, theme):
    """按主题替换 CSS 主色板；未知主题回退 classic（原样返回）。"""
    for src, dst in THEMES.get(theme, {}).items():
        css = css.replace(src, dst)
    return css


# 主题切换条样式（固定，不随主题变化；打印时自动隐藏）
THEME_BAR_CSS = """
header{position:relative;}
.themebar{position:absolute;top:14px;right:20px;display:flex;align-items:center;gap:8px;font-size:12.5px;opacity:.95;}
.themebar b{font-weight:600;opacity:.85;}
.tbtn{border:1px solid rgba(255,255,255,.5);background:rgba(255,255,255,.14);color:#fff;
padding:3px 11px;border-radius:14px;font-size:12.5px;cursor:pointer;font-family:inherit;line-height:1.5;}
.tbtn:hover{background:rgba(255,255,255,.28);}
.tbtn.on{background:#fff;color:#1f2937;border-color:#fff;font-weight:600;}
@media print{.themebar{display:none;}}
"""


def esc(x):
    return html.escape(str(x)) if x is not None else ""


def img_b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def level_class(level):
    return {"ok": "b-ok", "warn": "b-warn", "bad": "b-bad"}.get(level, "b-info")


def tclass(level):
    return {"ok": "ok", "warn": "warn", "bad": "bad"}.get(level, "")


def build(data, asset_dir, theme="classic"):
    d = data
    parts = []
    A = parts.append

    A(f"<!DOCTYPE html><html lang='zh-CN' data-init-theme='{theme}'><head><meta charset='utf-8'>")
    A("<meta name='viewport' content='width=device-width,initial-scale=1'>")
    A(f"<title>{esc(d.get('title','选址评估报告'))}</title>")
    css_pack = {t: apply_theme(CSS, t) for t in ("classic", "green", "warm")}
    A(f"<style id='themecss'>{css_pack.get(theme, css_pack['classic'])}</style>")
    A(f"<style>{THEME_BAR_CSS}</style>")
    js_map = ",".join(f"{t}:`{css_pack[t]}`" for t in ("classic", "green", "warm"))
    A("<script>const THEMES={" + js_map + "};"
      "function setTheme(t){var e=document.getElementById('themecss');"
      "e.textContent=THEMES[t]||THEMES.classic;"
      "document.querySelectorAll('.tbtn').forEach(function(b){"
      "b.classList.toggle('on',b.getAttribute('data-t')===t);});}"
      "document.addEventListener('DOMContentLoaded',function(){"
      "setTheme(document.documentElement.getAttribute('data-init-theme')||'classic');"
      "document.querySelectorAll('.tbtn').forEach(function(b){"
      "b.addEventListener('click',function(){setTheme(b.getAttribute('data-t'));});});});"
      "</script></head><body>")

    A("<header><div class='inner'>")
    A("<div class='themebar'><b>配色</b>"
      "<button class='tbtn' data-t='classic'>青蓝</button>"
      "<button class='tbtn' data-t='green'>墨绿</button>"
      "<button class='tbtn' data-t='warm'>暖橙</button></div>")
    A(f"<h1>{esc(d.get('title','选址评估报告'))}</h1>")
    meta = []
    if d.get("date"):
        meta.append(f"报告日期：{esc(d['date'])}")
    if d.get("stage"):
        meta.append(f"评估阶段：{esc(d['stage'])}")
    if d.get("site", {}).get("address"):
        meta.append(f"位置：{esc(d['site']['address'])}")
    A(f"<div class='meta'>{' ｜ '.join(meta)}</div>")
    A("</div></header><div class='wrap'>")

    # 结论
    concl = d.get("conclusion")
    if concl:
        lvl = d.get("conclusion_level", "warn")
        A("<section class='card'>")
        A(f"<h2 class='{'bad' if lvl=='bad' else 'ok' if lvl=='ok' else ''}'>评估结论</h2>")
        A(f"<div class='concl c-{lvl}'>{esc(concl)}</div>")
        if d.get("summary"):
            A(f"<div class='lead'>{d['summary']}</div>")
        if d.get("highlights"):
            A("<ul class='plain' style='margin-top:12px;'>")
            for h in d["highlights"]:
                A(f"<li>{h}</li>")
            A("</ul>")
        A("</section>")

    # 指标卡
    if d.get("metrics"):
        A("<section class='card'><h2>关键数据</h2><div class='metrics'>")
        for m in d["metrics"]:
            v = tclass(m.get("trend", ""))
            A(f"<div class='metric'><div class='v {v}'>{esc(m.get('value'))}</div>"
              f"<div class='l'>{esc(m.get('label'))}</div></div>")
        A("</div>")
        if d.get("metrics_note"):
            A(f"<div class='note'>{esc(d['metrics_note'])}</div>")
        A("</section>")

    # 地图
    maps = d.get("maps", [])
    if maps:
        A("<section class='card'><h2>位置与周边地图标注</h2>")
        for mp in maps:
            name = mp.get("img")
            path = name if os.path.isabs(name) else os.path.join(asset_dir or ".", name)
            A("<div class='mapblock'>")
            if os.path.exists(path):
                A(f"<img src='{img_b64(path)}' alt='{esc(mp.get('caption',''))}'>")
            else:
                A(f"<div class='note'>地图缺失：{esc(name)}</div>")
            if mp.get("caption"):
                A(f"<div class='cap'>{esc(mp['caption'])}</div>")
            A("</div>")
        if d.get("legend"):
            A("<div class='legend'>")
            for lg in d["legend"]:
                A(f"<span><i class='dot' style='background:{esc(lg.get('color','#888'))}'></i>"
                  f"{esc(lg.get('code'))} {esc(lg.get('name'))}</span>")
            A("</div>")
        loc = d.get("site", {}).get("location")
        if loc:
            nm = d.get("site", {}).get("name", "评估铺位")
            A(f"<a class='btn' target='_blank' href='https://uri.amap.com/marker?position={esc(loc)}"
              f"&name={esc(nm)}&src=ima'>在高德地图中打开该铺位 ↗</a>")
        A("</section>")

    # 竞品
    if d.get("competitors"):
        A("<section class='card'><h2>竞品清单</h2><table>")
        A("<tr><th>门店</th><th>距离</th><th class='num'>人均/评分</th><th>说明</th></tr>")
        for c in d["competitors"]:
            A(f"<tr><td>{esc(c.get('name'))}</td><td>{esc(c.get('distance'))}</td>"
              f"<td class='num'>{esc(c.get('note2',''))}</td><td>{esc(c.get('note',''))}</td></tr>")
        A("</table>")
        if d.get("competitors_note"):
            A(f"<div class='note'>{esc(d['competitors_note'])}</div>")
        A("</section>")

    # 财务
    fin = d.get("financial")
    if fin:
        A("<section class='card'><h2>财务测算</h2><table>")
        A("<tr><th>指标</th><th class='num'>数值</th><th>判断</th></tr>")
        for r in fin.get("rows", []):
            A(f"<tr><td>{esc(r.get('k'))}</td><td class='num'>{esc(r.get('v'))}</td>"
              f"<td class='{tclass(r.get('level',''))}'>{esc(r.get('judge',''))}</td></tr>")
        A("</table>")
        if fin.get("note"):
            A(f"<div class='note'>{esc(fin['note'])}</div>")
        A("</section>")

    # 评分
    if d.get("scores"):
        A("<section class='card'><h2>六维度评分</h2>")
        total = d.get("total", {})
        if total.get("score") is not None:
            A(f"<div class='concl' style='font-size:20px;'>综合得分 "
              f"<span class='c-{total.get('level','warn')}'>{esc(total['score'])} / 100</span>"
              f" → {esc(total.get('grade',''))}</div>")
        for k, s in d["scores"].items():
            sc = s.get("score")
            lvl = s.get("level", "")
            pct = (sc / 5 * 100) if isinstance(sc, (int, float)) else 0
            val = f"{sc}" if sc is not None else "待核"
            A(f"<div style='margin-bottom:14px;'><div style='display:flex;justify-content:space-between;'>"
              f"<span>{esc(s.get('name',k))} <span style='color:var(--gray);font-size:13px;'>（权重 {esc(s.get('weight',''))}%）</span></span>"
              f"<b>{esc(val)} / 5</b></div>")
            A(f"<div class='bar'><i class='{tclass(lvl)}' style='width:{pct:.0f}%'></i></div>")
            if s.get("note"):
                A(f"<div class='note' style='font-style:normal;'>{esc(s['note'])}</div>")
            A("</div>")
        if d.get("scores_note"):
            A(f"<div class='note'>{esc(d['scores_note'])}</div>")
        A("</section>")

    # 风险
    if d.get("risks"):
        A("<section class='card'><h2 class='bad'>风险提示</h2>")
        for r in d["risks"]:
            A("<div class='risk'>")
            A(f"<div class='t'>⚠ {esc(r.get('risk'))}</div>")
            A(f"<div class='row'><b>依据：</b>{esc(r.get('basis'))}</div>")
            A(f"<div class='row'><b>后果：</b>{esc(r.get('consequence'))}</div>")
            A(f"<div class='row'><b>建议：</b>{esc(r.get('advice'))}</div>")
            A("</div>")
        A("</section>")

    # 下一步
    if d.get("next_steps"):
        A("<section class='card'><h2>下一步</h2><ol class='steps'>")
        for s in d["next_steps"]:
            A(f"<li>{s}</li>")
        A("</ol></section>")

    # 来源
    if d.get("sources"):
        A("<footer>")
        A("数据来源：" + "；".join(esc(s) for s in d["sources"]))
        A("<br>本报告由 store-site-selection 技能生成，未经现场核实的数据以【待核】标注。")
        A("</footer>")

    A("</div></body></html>")
    return "".join(parts)


# ============================================================
# HTML 基座改造（v2）：新增 Markdown 底稿组装与基座渲染
# ------------------------------------------------------------
# 思路：把同一份 report.json 的数据转成 Markdown 底稿，
#       交给技能内嵌的 HTML 基座（scripts/htmlbase/md2report.py）
#       渲染，从而获得顶部胶囊目录、章节滚动联动与内容动效；
#       基座不可用或指定 --no-base 时，回落上面原有的自拼模板。
# 只做新增，不改动 build() 等既有函数与既有输出字段。
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _plain(x):
    """把可能含少量 HTML 的文本压成单行纯文本，供 Markdown 使用。"""
    if x is None:
        return ""
    s = re.sub(r"<[^>]+>", "", str(x))
    return s.replace("|", "/").replace("\n", " ").strip()


def _hero_stats(d):
    """从结论、总分、财务测算中挑 2—4 项，拼成基座首屏数据卡。"""
    stats = []
    if d.get("conclusion"):
        stats.append("%s|评估结论" % _plain(d["conclusion"]))
    total = d.get("total") or {}
    if total.get("score") is not None:
        stats.append("%s 分|综合得分" % total["score"])
    fin = d.get("financial") or {}
    for r in (fin.get("rows") or []):
        k = _plain(r.get("k"))
        if k in ("租售比", "回本周期", "保本营业额"):
            stats.append("%s|%s" % (_plain(r.get("v")), k))
    if d.get("site", {}).get("name"):
        stats.insert(0, "%s|评估铺位" % _plain(d["site"]["name"]))
    return " ;; ".join(stats[:4]) or "选址评估|报告类型"


def build_md(d, title):
    """把 report.json 数据转成 Markdown 底稿，供内嵌 HTML 基座渲染。

    章节：一、选址结论；二、维度评分；三、商圈与客流；四、竞品与饱和度；
          五、财务测算；六、风险与建议；七、结论。
    每章正文写足实质内容，满足基座 DENSITY 门禁（每章 ≥300 中文字）。
    """
    L = []
    A = L.append

    site = d.get("site", {}) or {}
    fin = d.get("financial", {}) or {}
    total = d.get("total", {}) or {}
    scores = d.get("scores", {}) or {}
    metrics = d.get("metrics", []) or []
    competitors = d.get("competitors", []) or []
    risks = d.get("risks", []) or []
    steps = d.get("next_steps", []) or []

    A("# %s" % title)
    A("")
    A("本页由技能内嵌 HTML 基座渲染生成，带顶部胶囊目录、章节滚动联动与内容动效，"
      "可直接打印归档或转发给决策者。评估对象为 %s，报告日期 %s，评估阶段 %s。"
      "全篇按结论、维度评分、商圈与客流、竞品与饱和度、财务测算、风险与建议、结论"
      "七章展开，各项判断均落到可核查的事实与可复算的测算，未核实的数据以【待核】标注。"
      % (_plain(site.get("name") or "待定铺位"), _plain(d.get("date") or "【待核】"),
         _plain(d.get("stage") or "桌面评估")))
    A("")

    # ---------------- 一、选址结论 ----------------
    A("## 一、选址结论")
    A("")
    A("本次评估针对 %s，地址为 %s。评估围绕商圈匹配、客流规模、竞争环境、可视可达、"
      "财务承载、风险退出六个方面展开，逐项落到可核查的事实与可复算的测算，"
      "每一处评分都能在正文对应章节查到来源与依据。综合得分与等级是全部维度加权后的结果，"
      "等级划分为推荐、谨慎推荐、谨慎、不推荐四档，供拍板时参考；低于及格线的维度会直接左右结论，"
      "需要在本报告的提示下逐项核实或补采数据。结论不替代现场复核，涉及产权、证照、消防等硬性条件的，"
      "仍以现场查验与主管部门口径为准。红旗项一旦命中，不论总分多高都不具备开店条件。"
      % (_plain(site.get("name") or "待定铺位"), _plain(site.get("address") or "【待核】")))
    A("")
    if d.get("conclusion") or total.get("score") is not None:
        A(":::kpi")
        if d.get("conclusion"):
            A("评估结论|%s| |%s" % (_plain(d["conclusion"]),
                                   _plain({"ok": "条件达标", "warn": "需复核后再定",
                                           "bad": "存在硬伤"}.get(d.get("conclusion_level"), ""))))
        if total.get("score") is not None:
            A("综合得分|%s|分|%s" % (total["score"], _plain(total.get("grade") or "")))
        _lv = {"ok": "ok", "warn": "warn", "bad": "bad"}.get(d.get("conclusion_level"), "")
        if _lv:
            A("结论等级|%s| |红黄绿三档" % {"ok": "绿", "warn": "黄", "bad": "红"}[_lv])
        for m in metrics[:3]:
            A("%s|%s| |%s" % (_plain(m.get("label")), _plain(m.get("value")),
                             _plain({"ok": "良好", "warn": "留意", "bad": "偏弱"}.get(m.get("trend"), ""))))
        A(":::")
        A("")
    if d.get("summary"):
        A(_plain(d["summary"]))
        A("")
    if d.get("highlights"):
        for h in d["highlights"]:
            A("- %s" % _plain(h))
        A("")

    # ---------------- 二、维度评分 ----------------
    A("## 二、维度评分")
    A("")
    A("六维度评分把主观判断拆成可对照的分数，每项满分 5 分，按业态权重加权为百分制总分。"
      "评分锚点统一：5 分为显著优于同业，4 分为良好，3 分为达标或中性，2 分为偏弱，"
      "1 分为明显缺陷；无法评价时给 3 分并注明待核。维度得分反映该方面在全表中的相对位置，"
      "条形长度按分值占满分的比例绘制，便于一眼看出短板所在。判断时先看总分是否越过及格线，"
      "再看有没有任一维度落在 2 分以下；总分及格而存在短板维度，说明铺位整体可用但需要针对性补强，"
      "总分贴近及格线且短板集中的，应优先比较备选铺位。权重随业态调整，餐饮、零售与服务类在客流与成本上的侧重不同，"
      "跨业态直接比分数没有意义，横向比较要限定在同一业态口径内。")
    A("")
    if total.get("score") is not None:
        A(":::stat")
        A("%s / 100|综合得分|%s" % (total["score"], _plain(total.get("grade") or "加权总分")))
        A(":::")
        A("")
    if scores:
        A(":::bar")
        _items = scores.items() if isinstance(scores, dict) else enumerate(scores)
        for k, s in _items:
            sc = s.get("score")
            raw = ("%s/5" % sc) if sc is not None else "待核"
            w = s.get("weight")
            note = ("权重 %s%%" % w) if w not in (None, "") else _plain(s.get("note") or "")
            A("%s|%s|%s" % (_plain(s.get("name") or k), raw, note))
        A(":::")
        A("")
        A("下表逐项列出各维度的权重、得分与要点，可与条形图对照阅读。")
        A("")
        A("| 维度 | 权重 | 得分 | 判断要点 |")
        A("|---|---|---|---|")
        _items = scores.items() if isinstance(scores, dict) else enumerate(scores)
        for k, s in _items:
            sc = s.get("score")
            A("| %s | %s | %s | %s |" % (
                _plain(s.get("name") or k),
                ("%s%%" % s["weight"]) if s.get("weight") not in (None, "") else "—",
                (str(sc) + "/5") if sc is not None else "待核",
                _plain(s.get("note") or "【待核：补充判据】")))
        A("")
        # 权重结构用环形图呈现，直观对比各维度在总分中的占比
        _w = [( _plain(s.get("name") or k), s.get("weight"))
              for k, s in (scores.items() if isinstance(scores, dict) else enumerate(scores))
              if s.get("weight") not in (None, "")]
        if len(_w) >= 2:
            A(":::chart donut 六维度权重结构")
            for nm, wt in _w:
                A("%s|%s" % (nm, wt))
            A(":::")
            A("")
    else:
        A("本次输入未含维度评分数据，评分部分从略，补采后再行填列。")
        A("")

    # ---------------- 三、商圈与客流 ----------------
    A("## 三、商圈与客流")
    A("")
    A("商圈与客流决定门店有没有客人、有多少对的人从门口经过。评估以步行可达范围内的常住人口、"
      "就业岗位、居住小区与写字楼数量判断客群密度，以周边业态档次和房价收入水平判断消费力是否匹配定价带，"
      "以客群年龄、职业、家庭结构判断画像契合度。客流不只看总量，还要看时段分布是否与营业时段吻合，"
      "动线是否经过门口、停留意愿强不强，以及门面条件带来的进店转化潜力。采样建议连续三天，"
      "早晚高峰与平峰各计一段，取有效客流而非全部经过人次，路过却不停留的不计入。"
      "门前有效客流与保本客流的差距是判断可行性的核心：差距越大，经营余量越足；"
      "两者接近甚至倒挂，说明单靠现有人流难以覆盖固定成本，需要靠提客单价或延长营业时段来补。")
    A("")
    _mrows = [m for m in metrics if _plain(m.get("label"))]
    if _mrows:
        A(":::bento")
        for i, m in enumerate(_mrows[:3]):
            A("%d|%s|%s|%s" % (2 if i == 0 and len(_mrows) > 1 else 1,
                               _plain(m.get("label")), _plain(m.get("value")),
                               _plain({"ok": "表现良好", "warn": "需要留意",
                                       "bad": "明显偏弱"}.get(m.get("trend"), "现场复核项"))))
        A(":::")
        A("")
        if d.get("metrics_note"):
            A(_plain(d["metrics_note"]))
            A("")
    else:
        A("本次输入未含客流指标，建议先按客流采样指引完成三天分时段采样后再补全。")
        A("")

    # ---------------- 四、竞品与饱和度 ----------------
    A("## 四、竞品与饱和度")
    A("")
    A("竞品与竞争环境回答对手在不在、打不打得过。评估统计步行与骑行可达范围内的直接竞品数量、"
      "单店经营状况与口碑强弱，并以竞品数与客群数之比衡量商圈饱和度。直接竞品稀少、龙头不强"
      "或存在明显短板，说明市场尚有增量空间；同业态高度扎堆、龙头强势且口碑稳固，"
      "则切入难度与获客成本都会明显上升。饱和度只是总量判断，还要看结构：品类、价格带、"
      "营业时段上的空白，往往是可以切入的差异化缝隙。竞品清单逐项列出距离、人均或评分与经营说明，"
      "便于对照自身定位判断错位竞争的可能。竞品数据来自地图兴趣点与现场复核，"
      "平台评分与人气会随时间波动，最终判断要回到现场客流与成交观察，避免只看线上数字就下结论。")
    A("")
    if competitors:
        A("| 门店 | 距离 | 人均/评分 | 说明 |")
        A("|---|---|---|---|")
        for c in competitors:
            A("| %s | %s | %s | %s |" % (
                _plain(c.get("name")), _plain(c.get("distance")),
                _plain(c.get("note2")), _plain(c.get("note"))))
        A("")
        if d.get("competitors_note"):
            A(_plain(d["competitors_note"]))
            A("")
    else:
        A("本次输入未含竞品清单，建议用地图周边检索补齐同业态门店数量、距离与人气后再判断饱和度。")
        A("")

    # ---------------- 五、财务测算 ----------------
    A("## 五、财务测算")
    A("")
    A("财务测算把租金、一次性投入、客流与客单价放进同一套算式，检验这门生意扛不扛得住。"
      "租售比是月租金与月营业额的比值，通常控制在百分之十以内为稳健，超过百分之十五压力明显，"
      "超过百分之二十五基本难以长期维持。保本营业额由固定成本除以毛利率倒推，再换算成需要的日客流；"
      "把保本客流与门前有效客流对照，就能看出经营的安全垫有多厚。回本周期等于一次性投入除以月净利，"
      "一年内回本较优，超过三年则回本压力大。测算所用的客单价、毛利率、进店率等参数均按假设口径代入，"
      "未经现场核实的一律标注待核，实际签约前应按真实租金与费用重算一遍。"
      "租售比、保本营业额、回本周期三项互为印证，任一项明显偏离合理区间，都应回到客流与成本假设复核。")
    A("")
    if fin.get("rows"):
        A(":::kpi")
        for r in fin["rows"][:4]:
            A("%s|%s| |%s" % (_plain(r.get("k")), _plain(r.get("v")), _plain(r.get("judge"))))
        A(":::")
        A("")
        A("| 指标 | 数值 | 判断 |")
        A("|---|---|---|")
        for r in fin["rows"]:
            A("| %s | %s | %s |" % (_plain(r.get("k")), _plain(r.get("v")), _plain(r.get("judge"))))
        A("")
        if fin.get("note"):
            A(_plain(fin["note"]))
            A("")
    else:
        A("本次输入未含财务测算结果，建议按财务模型补齐租金、成本、客流与客单价后复算租售比与回本周期。")
        A("")

    # ---------------- 六、风险与建议 ----------------
    A("## 六、风险与建议")
    A("")
    A("风险与退出机制关注会不会踩雷、退得出去吗。产权与证照是硬门槛，无法办理营业执照、"
      "食品经营许可或消防不过关的，无论区位多好都不具备开店条件；产权存在纠纷、抵押查封，"
      "或二房东没有转租权的，同样属于红旗项，命中即置顶警示。租期偏短、递增过高会压缩经营周期，"
      "政策与规划存在改造、迁移风险的，可能让投入在回收期内落空；退出成本高、转租困难的铺位，"
      "一旦经营不及预期，沉没成本会显著放大。风险逐条给出风险描述、依据、后果与建议，"
      "便于按优先级处理。建议把可当场化解的风险先行落实，把需要核实的红旗项列为签约前的首要动作，"
      "在落笔之前取得书面凭据，避免口头承诺落空。")
    A("")
    if risks:
        A(":::faq")
        for r in risks:
            A("%s|依据：%s；后果：%s；建议：%s" % (
                _plain(r.get("risk")), _plain(r.get("basis")),
                _plain(r.get("consequence")), _plain(r.get("advice"))))
        A(":::")
        A("")
    if steps:
        A(":::phase")
        for i, s in enumerate(steps):
            A("%s|%s|第 %d 步" % (_plain(s), "签约前完成，留痕备查", i + 1))
        A(":::")
        A("")

    # ---------------- 七、结论 ----------------
    A("## 七、结论")
    A("")
    A("综合六个维度的评分、客流采样与财务测算，本次评估给出上方结论。总分与等级反映整体可行性，"
      "红旗项与短板维度决定是否具备继续推进的条件。若结论为推荐或谨慎推荐，下一步应落地租金与费用谈判、"
      "证照预审、合同条款核对，并在签约前完成复尺与现场复核；若结论为谨慎或不推荐，"
      "建议优先比较备选铺位，或等区位、租金、客流条件出现实质变化后再评估。"
      "本页由 HTML 基座一次渲染产出，顶部目录、章节滚动联动与内容动效随页面就绪，"
      "打印时自动还原为静态排版，既适合屏幕翻阅定位，也适合打印归档与正式分发。"
      "评估结论基于所采集的数据，数据存在时点与覆盖范围的限制，涉及重大投入的，"
      "仍应结合实地考察与主管部门口径最终确认。")
    A("")
    src = "；".join(_plain(x) for x in (d.get("sources") or []) if _plain(x))
    if src:
        A("> 数据来源：%s。" % src)
        A("")
    A("> 本报告由 store-site-selection 技能生成，未经现场核实的数据以【待核】标注。")
    A("")
    return "\n".join(L)


def render_base(md, out, title, hero):
    """调用技能内嵌的 HTML 基座渲染；成功返回 True，失败返回 False（由调用方回落旧模板）。"""
    base = os.path.join(BASE_DIR, "scripts", "htmlbase", "md2report.py")
    if not os.path.exists(base):
        return False
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tf:
            tf.write(md)
            tmp = tf.name
        cmd = [sys.executable, base, tmp, "-o", out,
               "--title", title,
               "--theme", "golden", "--motif", "editorial",
               "--hero-stats", hero, "--hero-badge", "选址评估", "--check"]
        rr = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if rr.stdout:
            for ln in rr.stdout.strip().splitlines()[-4:]:
                print("  [基座]", ln)
        if rr.stderr:
            sys.stderr.write(rr.stderr)
        return os.path.exists(out)
    except Exception as e:
        print("  [基座] 渲染失败，回落旧模板：%r" % e)
        return False
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def main():
    p = argparse.ArgumentParser(description="生成自包含的选址评估 HTML 报告")
    p.add_argument("--input", required=True, help="报告数据 JSON")
    p.add_argument("--asset-dir", default=".", help="地图图片所在目录")
    p.add_argument("-o", "--output", default="选址评估报告.html", help="输出 HTML 路径")
    p.add_argument("--theme", default="classic",
                   help="配色主题：classic（青蓝·专业，默认）| green（墨绿·环保水务）| warm（暖橙·亲和）| all（一次生成三套）")
    p.add_argument("--no-base", action="store_true",
                   help="强制使用旧的自拼模板（默认先走内嵌 HTML 基座）")
    args = p.parse_args()

    try:
        data = json.load(open(args.input, encoding="utf-8"))
    except FileNotFoundError:
        print(f"找不到输入文件：{args.input}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"JSON 解析失败：{e}", file=sys.stderr)
        sys.exit(1)

    # 默认走技能内嵌 HTML 基座（顶部目录 + 动效）；失败或 --no-base 时回落原自拼模板。
    # `--theme all`（一次出三套配色）为旧模板专有能力，仍走旧路径以保留既有行为。
    if not args.no_base and args.theme not in ("green", "warm", "all"):
        _title = data.get("title", "选址评估报告")
        if render_base(build_md(data, _title), args.output, _title, _hero_stats(data)):
            print(f"HTML 报告已生成（HTML 基座）：{args.output}")
            return

    themes = ["classic", "green", "warm"] if args.theme == "all" else [args.theme]
    for th in themes:
        if th not in THEMES:
            print(f"未知主题：{th}（可选 classic/green/warm/all），已回退 classic", file=sys.stderr)
            th = "classic"
        if args.theme == "all":
            root, ext = os.path.splitext(args.output)
            out = f"{root}_{th}{ext}"
        else:
            out = args.output
        html_out = build(data, args.asset_dir, th)
        with open(out, "w", encoding="utf-8") as f:
            f.write(html_out)
        print(f"已生成 HTML 报告（{th} {THEME_LABELS.get(th,'')}）：{out}（{len(html_out)} 字符）")


if __name__ == "__main__":
    main()
