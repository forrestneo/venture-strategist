#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
目标设定 PPT 生成脚本 —— 目标设定与目标分解 技能包
产出 2 页 PPT：① 4 维度总览  ② 四维度 × 本财年要点 × 对比上一财年 × 关键衡量指标 对比表。

用法:
  python build_ppt.py --year 2027 --prev-year 2026 --output 目标设定.pptx
                      [--data 目标设定数据.json]   # 可选，覆盖默认占位数据

依赖: python-pptx
"""
import argparse
import json
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml

# 配色（医疗商务蓝）
DARK = RGBColor(0x1F, 0x4E, 0x79)
ACCENT = RGBColor(0x2E, 0x75, 0xB6)
LIGHT = RGBColor(0xD6, 0xE4, 0xF0)
GOLD = RGBColor(0xC8, 0xA9, 0x5B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x59, 0x59, 0x59)
LGREY = RGBColor(0xF2, 0xF2, 0xF2)

FONT = "微软雅黑"
EMU_PER_PT = 12700


def default_data(year, prev_year):
    return {
        "title": "本财年绩效目标设定",
        "subtitle": f"FY{year} · 基于平衡记分卡 4 维度 · 全部对照上一财年",
        "year": year, "prev_year": prev_year,
        "dims": [
            {"name": "销售目标", "desc": "总指标 / 增长率 / 人均生产率 / 新产品指标",
             "this": f"总指标 +15%；人均生产率 +10%；新产品占比 20%",
             "prev": "上一财年 总指标为基准，人均生产率偏低",
             "metric": "总指标 / 人均 / 达成率"},
            {"name": "市场目标", "desc": "重点品牌贡献率 / MS% / GR% / 区域覆盖率",
             "this": f"MS% +2pt；GR% +8%；核心医院覆盖 +12 家",
             "prev": "上一财年 市场份额与覆盖率待提升",
             "metric": "MS% / GR% / 覆盖率"},
            {"name": "人员发展目标", "desc": "能力发展目标 / 关键岗位继任 / 人才梯队",
             "this": "能力认证通过率 85%；关键岗位继任者 +3 人",
             "prev": "上一财年 人才梯队薄弱",
             "metric": "认证通过率 / 继任数"},
            {"name": "合规与行为目标", "desc": "合规事件 / 合规培训 / 拜访行为达标率",
             "this": "合规事件 < 1 例；拜访行为达标率 95%",
             "prev": "上一财年 合规事件 2 例",
             "metric": "事件数 / 行为达标率"},
        ],
    }


def add_rect(slide, x, y, w, h, fill, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    sp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
    sp.shadow.inherit = False
    return sp


def add_text(slide, x, y, w, h, text, size=18, color=DARK, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT, italic=False):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Pt(4); tf.margin_right = Pt(4)
    tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.name = font
        r.font.color.rgb = color
    return tb


def set_cell_borders(cell, color="BFBFBF", width=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ("L", "R", "T", "B"):
        existing = tcPr.find(qn(f"a:ln{edge}"))
        if existing is not None:
            tcPr.remove(existing)
        ln = parse_xml(
            f'<a:ln{edge} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            f'w="{int(width*EMU_PER_PT)}" cap="flat">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln{edge}>')
        tcPr.append(ln)


def style_cell(cell, text, size=11, color=DARK, bold=False, fill=None,
               align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
    cell.text = ""
    cell.vertical_anchor = anchor
    cell.margin_left = Pt(4); cell.margin_right = Pt(4)
    cell.margin_top = Pt(2); cell.margin_bottom = Pt(2)
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = FONT
    r.font.color.rgb = color
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    else:
        cell.fill.solid()
        cell.fill.fore_color.rgb = WHITE
    set_cell_borders(cell)


def build(data, output):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ===== 页 1：总览 =====
    s1 = prs.slides.add_slide(blank)
    add_rect(s1, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    # 左侧主色块
    add_rect(s1, 0, 0, Inches(5.0), prs.slide_height, DARK)
    add_rect(s1, 0, 0, Inches(0.18), prs.slide_height, GOLD)
    add_text(s1, Inches(0.5), Inches(1.4), Inches(4.2), Inches(1.2),
             data["title"], size=36, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s1, Inches(0.5), Inches(2.9), Inches(4.2), Inches(1.0),
             data["subtitle"], size=15, color=LIGHT, anchor=MSO_ANCHOR.TOP)
    add_text(s1, Inches(0.5), Inches(6.4), Inches(4.2), Inches(0.6),
             "金老师《绩效管理之目标设定与目标拆解》", size=11, color=GOLD, italic=True)

    # 右侧 4 维度卡片
    card_x = Inches(5.5)
    card_w = Inches(7.3)
    card_h = Inches(1.25)
    gap = Inches(0.18)
    top = Inches(0.7)
    accents = [ACCENT, RGBColor(0x3A, 0x8E, 0xC4), RGBColor(0x4F, 0xA3, 0xD6), GOLD]
    for i, d in enumerate(data["dims"]):
        y = top + i * (card_h + gap)
        add_rect(s1, card_x, y, card_w, card_h, LGREY)
        add_rect(s1, card_x, y, Inches(0.16), card_h, accents[i])
        add_text(s1, card_x + Inches(0.35), y + Inches(0.12), Inches(1.0), Inches(1.0),
                 f"{i+1}", size=40, color=accents[i], bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s1, card_x + Inches(1.3), y + Inches(0.16), Inches(5.8), Inches(0.5),
                 d["name"], size=20, color=DARK, bold=True)
        add_text(s1, card_x + Inches(1.3), y + Inches(0.66), Inches(5.8), Inches(0.5),
                 d["desc"], size=12, color=GREY)

    # ===== 页 2：对比表 =====
    s2 = prs.slides.add_slide(blank)
    add_rect(s2, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    add_rect(s2, 0, 0, prs.slide_width, Inches(1.0), DARK)
    add_rect(s2, 0, 0, Inches(0.18), Inches(1.0), GOLD)
    add_text(s2, Inches(0.5), 0, Inches(12.3), Inches(1.0),
             f"本财年目标设定 · 四维度与上一财年对比",
             size=24, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)

    rows = len(data["dims"]) + 1
    cols = 4
    gx, gy = Inches(0.5), Inches(1.25)
    gw, gh = Inches(12.33), Inches(4.2)
    tbl = s2.shapes.add_table(rows, cols, gx, gy, gw, gh).table
    tbl.columns[0].width = Inches(2.2)
    tbl.columns[1].width = Inches(4.5)
    tbl.columns[2].width = Inches(3.4)
    tbl.columns[3].width = Inches(2.23)

    headers = ["维度", "本财年目标要点", "对比上一财年", "关键衡量指标"]
    for c, h in enumerate(headers):
        style_cell(tbl.cell(0, c), h, size=13, color=WHITE, bold=True, fill=DARK)

    for i, d in enumerate(data["dims"], start=1):
        fill = LGREY if i % 2 == 0 else WHITE
        style_cell(tbl.cell(i, 0), d["name"], size=13, color=DARK, bold=True, fill=fill, align=PP_ALIGN.LEFT)
        style_cell(tbl.cell(i, 1), d["this"], size=11, color=GREY, fill=fill, align=PP_ALIGN.LEFT)
        style_cell(tbl.cell(i, 2), d["prev"], size=11, color=GREY, fill=fill, align=PP_ALIGN.LEFT)
        style_cell(tbl.cell(i, 3), d["metric"], size=11, color=ACCENT, bold=True, fill=fill, align=PP_ALIGN.LEFT)

    # 底部 4 原则 + KPI 落地
    add_rect(s2, gx, Inches(5.7), gw, Inches(1.5), LIGHT)
    add_text(s2, gx + Inches(0.2), Inches(5.8), gw - Inches(0.4), Inches(0.5),
             "目标设定 4 原则：对齐战略 · 可衡量 · 有挑战 · 可达成", size=13, color=DARK, bold=True)
    add_text(s2, gx + Inches(0.2), Inches(6.3), gw - Inches(0.4), Inches(0.8),
             "考核落地：每维度拆 1–5 条 KPI + 权重 + 评分标准（详见 references/目标设定方法论.md）。",
             size=11, color=GREY)

    out = os.path.abspath(output)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    prs.save(out)
    print(f"✅ 目标设定 PPT 已生成: {out}（共 {len(prs.slides._sldIdLst)} 页）")


def main():
    ap = argparse.ArgumentParser(description="目标设定 PPT 生成")
    ap.add_argument("--year", type=int, default=2027)
    ap.add_argument("--prev-year", type=int, default=2026)
    ap.add_argument("--output", required=True)
    ap.add_argument("--data", default=None, help="可选 JSON 数据文件覆盖默认占位")
    args = ap.parse_args()

    if args.data and os.path.exists(args.data):
        with open(args.data, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = default_data(args.year, args.prev_year)
    build(data, args.output)


if __name__ == "__main__":
    main()
