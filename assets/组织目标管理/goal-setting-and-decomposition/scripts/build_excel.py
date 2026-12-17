#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
《目标分解》Excel 增强脚本 —— 目标设定与目标分解 技能包
在原始模板上追加：核心医院 / 标杆医院 / 达标科室 / KU 的可勾选标注列，以及核心医院家数、核心医院指标占比、达标科室家数、KU家数 汇总。

用法:
  python build_excel.py --output 增强版.xlsx [--template 模板.xlsx]
                        [--bench-hospital 1000] [--bench-dept 300] [--ku-std 50]
                        [--demo]   # 注入示例医院/医生，让公式跑出"是/否"

依赖: openpyxl
"""
import argparse
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TMPL = os.path.join(HERE, "..", "assets", "《目标分解》模板-Excel.xlsx")

# 样式
HDR_FILL = PatternFill("solid", fgColor="1F4E79")
HDR_FONT = Font(name="微软雅黑", bold=True, color="FFFFFF", size=10)
STD_FILL = PatternFill("solid", fgColor="FFF2CC")
STD_FONT = Font(name="微软雅黑", bold=True, color="833C00", size=10)
NORM = Font(name="微软雅黑", size=10)
NOTE_FONT = Font(name="微软雅黑", size=9, italic=True, color="808080")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(ws, row, col, value):
    c = ws.cell(row=row, column=col, value=value)
    c.fill = HDR_FILL
    c.font = HDR_FONT
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = BORDER
    return c


def box(ws, row, col, value=None, font=NORM):
    c = ws.cell(row=row, column=col, value=value)
    c.font = font
    c.border = BORDER
    c.alignment = Alignment(horizontal="center", vertical="center")
    return c


def find_data_end(ws, col, start=4):
    r = start
    while ws.cell(row=r, column=col).value is not None:
        r += 1
    return r - 1


# 年份归一：把模板里遗留的 FY22/FY23/2023 等统一为「上一财年 / FY27」，
# 使整套交付物年份一致为 2027（对比口径统一称“上一财年”，不再出现 2026 等旧年份）。
_YEAR_MAP = [
    ("FY23", "FY27"),
    ("FY22", "上一财年"),
    ("FY26", "上一财年"),
    ("2023", "2027"),
    ("2022", "上一财年"),
    ("2026", "上一财年"),
]


def relabel_years(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    new = c.value
                    for old, neww in _YEAR_MAP:
                        if old in new:
                            new = new.replace(old, neww)
                    if new != c.value:
                        c.value = new


def main():
    ap = argparse.ArgumentParser(description="目标分解 Excel 增强")
    ap.add_argument("--template", default=DEFAULT_TMPL)
    ap.add_argument("--output", required=True)
    ap.add_argument("--bench-hospital", type=int, default=1000)
    ap.add_argument("--bench-dept", type=int, default=300)
    ap.add_argument("--ku-std", type=int, default=50)
    ap.add_argument("--demo", action="store_true", help="注入示例数据用于演示")
    args = ap.parse_args()

    if not os.path.exists(args.template):
        raise SystemExit(f"模板不存在: {args.template}")

    wb = openpyxl.load_workbook(args.template)
    relabel_years(wb)  # 年份归一：FY22/FY23/2023 → 上一财年/FY27/2027

    # ---------- 表2: 目标分解-by医院 ----------
    ws = wb["目标分解-by医院"]
    data_end = find_data_end(ws, col=1, start=4)  # A列连续非空末行
    if data_end < 4:
        data_end = 9  # 兜底

    # 新增列 P(16) 是否标杆医院（自动：重点产品月均目标≥标准）
    style_header(ws, 2, 16, "是否标杆医院")
    # 新增列 Q(17) 是否核心医院（供勾选：是/否）
    style_header(ws, 2, 17, "是否核心医院")
    dv_h = DataValidation(type="list", formula1='"是,否"', allow_blank=True)
    ws.add_data_validation(dv_h)
    std_row = data_end + 3
    for r in range(4, data_end + 1):
        box(ws, r, 16, f'=IF(D{r}>=B{std_row+1},"是","否")')   # 标杆医院自动判定
        box(ws, r, 17, None)                                   # 核心医院供勾选
        dv_h.add(ws.cell(row=r, column=17))

    # 标准区
    ws.cell(row=std_row, column=1, value="标杆 / 达标科室 / KU 标准设定").font = Font(
        name="微软雅黑", bold=True, color="1F4E79", size=11)
    rows = [
        ("标杆医院应达指标（月均,盒）", args.bench_hospital),
        ("达标科室应达指标（月均,盒）", args.bench_dept),
        ("KU 应达指标（月均,盒）", args.ku_std),
    ]
    for i, (label, val) in enumerate(rows):
        rr = std_row + 1 + i
        box(ws, rr, 1, label, font=STD_FONT)
        box(ws, rr, 2, val, font=STD_FONT)
        ws.cell(row=rr, column=2).fill = STD_FILL

    # 汇总区：核心医院家数 / 核心医院目标合计 / 区域总 / 占比
    r_cnt = std_row + 4
    box(ws, r_cnt, 1, "核心医院家数（家）", font=STD_FONT)
    box(ws, r_cnt, 2, f'=COUNTIF(Q4:Q{data_end},"是")', font=STD_FONT)
    ws.cell(row=r_cnt, column=2).fill = STD_FILL

    r_sum = std_row + 5
    box(ws, r_sum, 1, "核心医院目标合计（月均,盒）", font=STD_FONT)
    box(ws, r_sum, 2, f'=SUMIF(Q4:Q{data_end},"是",D4:D{data_end})', font=STD_FONT)
    ws.cell(row=r_sum, column=2).fill = STD_FILL

    r_total = std_row + 6
    box(ws, r_total, 1, "区域总目标（月均,盒）", font=STD_FONT)
    box(ws, r_total, 2, None, font=STD_FONT)  # 留空待用户填
    ws.cell(row=r_total, column=2).fill = STD_FILL

    r_ratio = std_row + 7
    box(ws, r_ratio, 1, "核心医院占总指标比例", font=STD_FONT)
    box(ws, r_ratio, 2, f"=B{r_sum}/B{r_total}", font=STD_FONT)
    ws.cell(row=r_ratio, column=2).number_format = "0.0%"
    ws.cell(row=r_ratio, column=2).fill = STD_FILL
    ku_std_cell = f"目标分解-by医院!B{std_row+3}"

    # ---------- 表3: 目标分解-by客户 ----------
    ws2 = wb["目标分解-by客户"]
    style_header(ws2, 2, 46, "是否核心医院")    # AT（供勾选）
    style_header(ws2, 2, 47, "是否达标科室")   # AU（供勾选；即原标杆科室口径）
    style_header(ws2, 2, 48, "是否KU")         # AV（供勾选）
    m_end = find_data_end(ws2, col=7, start=4)  # 医院列(col7)连续非空末行
    if m_end < 4:
        m_end = 30

    dv = DataValidation(type="list", formula1='"是,否"', allow_blank=True)
    ws2.add_data_validation(dv)
    for r in range(4, m_end + 1):
        box(ws2, r, 46, None)  # 是否核心医院（勾选）
        box(ws2, r, 47, None)  # 是否达标科室（勾选）
        box(ws2, r, 48, None)  # 是否KU（勾选）
        dv.add(ws2.cell(row=r, column=46))
        dv.add(ws2.cell(row=r, column=47))
        dv.add(ws2.cell(row=r, column=48))

    # 底部标准注解
    note_r = m_end + 2
    ws2.cell(row=note_r, column=1, value=(
        f"标准：标杆医院=重点产品月均目标≥{args.bench_hospital}盒；"
        f"达标科室(标杆科室)=该科室月均达标≥{args.bench_dept}盒；"
        f"KU(Key User)=某产品医生月均使用≥{args.ku_std}盒。")).font = NOTE_FONT
    ws2.cell(row=note_r + 1, column=1, value=(
        "「是否核心医院 / 是否达标科室 / 是否KU」均由用户据标准勾选「是/否」。")).font = NOTE_FONT

    # 汇总区：达标科室家数（按科室去重）/ KU家数
    s_r = note_r + 3
    box(ws2, s_r, 1, "达标科室家数（家，按科室去重）", font=STD_FONT)
    box(ws2, s_r, 2,
        f'=SUMPRODUCT((AU4:AU{m_end}="是")/COUNTIF(H4:H{m_end},H4:H{m_end}&""))',
        font=STD_FONT)
    ws2.cell(row=s_r, column=2).fill = STD_FILL
    s_r2 = s_r + 1
    box(ws2, s_r2, 1, "KU家数（人）", font=STD_FONT)
    box(ws2, s_r2, 2, f'=COUNTIF(AV4:AV{m_end},"是")', font=STD_FONT)
    ws2.cell(row=s_r2, column=2).fill = STD_FILL

    # ---------- demo 示例数据 ----------
    if args.demo:
        ws_d = wb["目标分解-by医院"]
        # (名称, 上年月均, 本年月均指标, 本年月均目标, 是否核心医院)
        demo_hosp = [
            ("市第一人民医院", 800, 900, 1100, "是"),
            ("市第二人民医院", 600, 700, 950, "是"),
            ("省肿瘤医院", 1200, 1300, 1400, "是"),
            ("市儿童医院", 400, 450, 500, "是"),
            ("市中心医院", 700, 800, 1000, "否"),
            ("市人民医院", 300, 350, 400, "否"),
        ]
        for i, (name, b, c, d, core) in enumerate(demo_hosp):
            r = 4 + i
            box(ws_d, r, 1, name)
            box(ws_d, r, 2, b)
            box(ws_d, r, 3, c)
            box(ws_d, r, 4, d)
            box(ws_d, r, 17, core)  # 是否核心医院（勾选演示）
        # 区域总目标示例（让占比出数）
        ws_d.cell(row=std_row + 6, column=2, value=7000)

        ws_c = wb["目标分解-by客户"]
        # (医院, 科室, 医生, 是否核心医院, 是否达标科室, 是否KU)
        demo_doc = [
            ("示例医院", "肿瘤内科", "张医生", "是", "是", "是"),
            ("示例医院", "肿瘤内科", "李医生", "是", "是", "否"),
            ("示例医院", "放疗科",   "王医生", "是", "是", "是"),
            ("示例医院", "血液科",   "赵医生", "否", "否", "是"),
            ("示例医院", "肿瘤内科", "刘医生", "是", "是", "是"),
        ]
        for i, (hosp, dept, doc, core, dept_ok, ku) in enumerate(demo_doc):
            r = 4 + i
            box(ws_c, r, 1, i + 1)
            box(ws_c, r, 7, hosp)
            box(ws_c, r, 8, dept)
            box(ws_c, r, 9, doc)
            box(ws_c, r, 46, core)     # 是否核心医院
            box(ws_c, r, 47, dept_ok)  # 是否达标科室
            box(ws_c, r, 48, ku)       # 是否KU

    out = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wb.save(out)
    print(f"✅ 增强版已生成: {out}")
    print(f"   标杆医院阈值={args.bench_hospital}盒 | 标杆科室={args.bench_dept}盒 | KU={args.ku_std}盒")
    print(f"   医院数据区 r4–r{data_end} | 客户数据区 r4–r{m_end}")


if __name__ == "__main__":
    main()
